"""Coordinate local governance evidence operations under a separate human grant."""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import wintypes
from dataclasses import asdict, dataclass
from pathlib import Path

import check_agent_state as checker
import prepare_exact_candidate as exact
from check_git_whitespace import (
    MAX_ARCHIVE_BYTES,
    GateError,
    Git,
    digest,
    lexical_path,
    ordinary_bytes,
)


@contextmanager
def index_lease(index: Path) -> Iterator[None]:
    """Deny write-capable and delete-sharing opens for this index on Windows."""
    if os.name != "nt":
        raise GateError("protected inspection requires a Windows share-read index lease")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_file = kernel.CreateFileW
    open_file.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    open_file.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    generic_read, share_read, open_existing, attribute_normal = 0x80000000, 1, 3, 0x80
    handle = open_file(
        str(index), generic_read, share_read, None, open_existing, attribute_normal, None
    )
    if handle in (None, ctypes.c_void_p(-1).value):
        raise GateError(f"cannot acquire index lease: Windows error {ctypes.get_last_error()}")
    try:
        yield
    finally:
        if not kernel.CloseHandle(handle):
            raise GateError("cannot release index lease")


@dataclass(frozen=True)
class GitPaths:
    root: Path
    index: Path
    config: Path


def git_paths(git: Git) -> GitPaths:
    root = git.root
    git_dir = root / ".git"
    index, config = git_dir / "index", git_dir / "config"
    if any(p.is_symlink() or p.is_junction() for p in (root, git_dir, index, config)):
        raise GateError("linked root or Git metadata")
    if not git_dir.is_dir():
        raise GateError("operation requires standalone Git metadata")
    response = (
        git.read(
            "rev-parse",
            "--path-format=absolute",
            "--show-toplevel",
            "--absolute-git-dir",
            "--git-common-dir",
            "--git-path",
            "index",
            "--git-path",
            "config",
        )
        .decode("utf-8")
        .splitlines()
    )
    if [Path(value) for value in response] != [root, git_dir, git_dir, index, config]:
        raise GateError("redirected Git metadata or different repository root")
    if any(
        os.path.lexists(git_dir / name)
        for name in ("commondir", "config.worktree", "objects/info/alternates")
    ):
        raise GateError("shared or redirected Git metadata")
    config_keys = git.read("config", "--local", "--no-includes", "--null", "--list")
    for entry in config_keys.lower().split(b"\0"):
        key = entry.partition(b"\n")[0]
        if key.startswith((b"include.", b"includeif.", b"extensions.")) or key == b"core.worktree":
            raise GateError("Git config redirects are unsupported")
    return GitPaths(root, index, config)


@dataclass(frozen=True)
class GitPin:
    root: str
    head: str
    index_sha256: str
    config_sha256: str


def git_pin(git: Git, paths: GitPaths) -> GitPin:
    return GitPin(
        str(paths.root),
        git.read("rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip(),
        digest(ordinary_bytes(paths.index, MAX_ARCHIVE_BYTES)),
        digest(ordinary_bytes(paths.config, MAX_ARCHIVE_BYTES)),
    )


@contextmanager
def protected_git(root: Path) -> Iterator[tuple[Git, GitPin]]:
    root = root.absolute()
    if root.resolve() != root:
        raise GateError("repository root must use its canonical path")
    git = Git(root)
    paths = git_paths(git)
    with index_lease(paths.index):
        if git_paths(git) != paths:
            raise GateError("Git metadata changed while acquiring the index lease")
        pin = git_pin(git, paths)
        try:
            yield git, pin
        finally:
            if git_paths(git) != paths or git_pin(git, paths) != pin:
                raise GateError("protected Git identity changed")


def inspect(root: Path, query: str) -> dict:
    commands = {
        "head": ("rev-parse", "--verify", "HEAD^{commit}"),
        "index": ("ls-files", "--stage", "-z"),
    }
    if query not in commands:
        raise GateError("unsupported inspection query")
    with protected_git(root) as (git, pin):
        result = git.read(*commands[query])
    return {
        "query": query,
        "git": asdict(pin),
        "sha256": digest(result),
        "output": result.decode("utf-8"),
    }


QA_SCRIPT = "scripts/check_git_whitespace.py"
CAPTURE_SCRIPT = "scripts/capture_review_snapshot.py"
GOVERNANCE_SCRIPT = "scripts/check_agent_state.py"


def external_path(root: Path, path: Path) -> Path:
    path = path.absolute()
    if path.resolve() != path or path.is_relative_to(root):
        raise GateError("receipt destination must be canonical and outside the repository")
    return path


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()


def write_receipt(path: Path, value: dict) -> str:
    raw = json_bytes(value)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return digest(raw)


def read_receipt(path: Path, expected: str) -> dict:
    raw = ordinary_bytes(path, MAX_ARCHIVE_BYTES)
    if digest(raw) != expected:
        raise GateError(f"receipt hash mismatch: {path.name}")
    data = json.loads(
        raw, object_pairs_hook=checker.unique_object, parse_constant=checker.reject_constant
    )
    if not isinstance(data, dict):
        raise GateError("receipt must contain an object")
    return data


def draft_identity(root: Path, record: str) -> tuple[checker.Review, str]:
    path = checker.safe_path(root, record)
    raw = checker.ordinary_bytes(path, checker.MAX_ARCHIVE_BYTES)
    review = checker.parse_review(root, record, raw.decode("utf-8"))
    if review.snapshot_path is None:
        raise GateError("recording requires a v2 draft")
    return review, digest(raw)


def tool_pins(root: Path) -> dict[str, str]:
    return {
        script: digest(ordinary_bytes(checker.safe_path(root, script), MAX_ARCHIVE_BYTES))
        for script in (QA_SCRIPT, CAPTURE_SCRIPT, GOVERNANCE_SCRIPT)
    }


def dispatch(root: Path, command: list[str]) -> subprocess.CompletedProcess[bytes]:
    env = {
        key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "PYTHON"))
    }
    env.update(GIT_OPTIONAL_LOCKS="0", PYTHONUTF8="1")
    return subprocess.run(command, cwd=root, env=env, capture_output=True, timeout=900, check=False)


def recording_step(
    root: Path,
    receipt: Path,
    draft_sha: str,
    script: str,
    arguments: list[str],
    previous: str | None = None,
) -> tuple[str, bytes]:
    command = [sys.executable, "-B", script, *arguments]
    if os.path.lexists(receipt):
        raise GateError(f"receipt already exists: {receipt.name}")
    common = {
        "draft_sha256": draft_sha,
        "cwd": str(root),
        "command": command,
        "previous_receipt": previous,
    }
    try:
        result = dispatch(root, command)
    except subprocess.TimeoutExpired as exc:
        write_receipt(
            receipt,
            {
                **common,
                "exit": None,
                "status": "TIMEOUT",
                "stdout_sha256": digest(exc.stdout or b""),
                "stderr_sha256": digest(exc.stderr or b""),
            },
        )
        raise GateError(f"{receipt.name} timed out; partial output hashes retained") from exc
    receipt_sha = write_receipt(
        receipt,
        {
            **common,
            "exit": result.returncode,
            "stdout_sha256": digest(result.stdout),
            "stderr_sha256": digest(result.stderr),
        },
    )
    if result.returncode:
        raise GateError(f"{receipt.name} failed (exit {result.returncode}); receipt retained")
    return receipt_sha, result.stdout


def archive_identity(root: Path, review: checker.Review) -> str:
    retained = checker.retained_archive(root, review)
    if retained is None:
        raise GateError("captured archive is missing")
    return digest(retained[1])


def check_recording_pin(
    git: Git, pin: GitPin, record: str, draft_sha: str, tools: dict[str, str]
) -> None:
    if (
        git_pin(git, git_paths(git)) != pin
        or draft_identity(git.root, record)[1] != draft_sha
        or tool_pins(git.root) != tools
    ):
        raise GateError("recording draft, tool or Git identity changed")


def record_review(
    root: Path, record: str, receipts: Path, *, resume_sha: str | None = None
) -> dict:
    with protected_git(root) as (git, pin):
        root = git.root
        receipts = external_path(root, receipts)
        review, draft_sha = draft_identity(root, record)
        archive = checker.safe_path(root, review.snapshot_path)
        tools = tool_pins(root)
        admission = {
            "record": record,
            "draft_sha256": draft_sha,
            "git": asdict(pin),
            "tools": tools,
        }
        check_recording_pin(git, pin, record, draft_sha, tools)
        if resume_sha is None:
            if os.path.lexists(archive):
                raise GateError("recording requires a new archive")
            receipts.mkdir()
            write_receipt(receipts / "admission.json", admission)
            qa_sha, _ = recording_step(
                root,
                receipts / "draft-qa.json",
                draft_sha,
                QA_SCRIPT,
                ["--worktree", "--draft-record", record],
            )
            check_recording_pin(git, pin, record, draft_sha, tools)
            if os.path.lexists(archive):
                raise GateError("archive appeared after admission")
            capture_sha, capture_output = recording_step(
                root,
                receipts / "capture.json",
                draft_sha,
                CAPTURE_SCRIPT,
                ["--record", record],
                qa_sha,
            )
            check_recording_pin(git, pin, record, draft_sha, tools)
            if not capture_output.startswith(f"PASS: captured {review.snapshot_path};".encode()):
                raise GateError("capture did not publish a new archive")
            captured = {
                **admission,
                "archive_sha256": archive_identity(root, review),
                "draft_qa_receipt": qa_sha,
                "capture_receipt": capture_sha,
            }
            captured_sha = write_receipt(receipts / "captured.json", captured)
        else:
            captured_sha = checker.sha(resume_sha)
            captured = read_receipt(receipts / "captured.json", captured_sha)
            if any(captured.get(key) != value for key, value in admission.items()) or captured.get(
                "archive_sha256"
            ) != archive_identity(root, review):
                raise GateError("resumed pair does not match captured identity")
            for key, filename in (
                ("draft_qa_receipt", "draft-qa.json"),
                ("capture_receipt", "capture.json"),
            ):
                step = read_receipt(receipts / filename, checker.sha(captured.get(key)))
                if step.get("exit") != 0 or step.get("draft_sha256") != draft_sha:
                    raise GateError("invalid prerequisite receipt")
                previous = None if key == "draft_qa_receipt" else captured["draft_qa_receipt"]
                if step.get("previous_receipt") != previous:
                    raise GateError("invalid prerequisite receipt order")
        if os.path.lexists(receipts / "completed.json"):
            raise GateError("recording has already completed")
        check_recording_pin(git, pin, record, draft_sha, tools)
        if archive_identity(root, review) != captured["archive_sha256"]:
            raise GateError("captured archive changed before governance")
        attempt = "governance.json" if resume_sha is None else f"governance-{uuid.uuid4().hex}.json"
        governance_sha, output = recording_step(
            root, receipts / attempt, draft_sha, GOVERNANCE_SCRIPT, ["--json"], captured_sha
        )
        check_recording_pin(git, pin, record, draft_sha, tools)
        report = json.loads(output)
        snapshots = [s for s in report["snapshots"] if s.get("record") == record]
        if (
            report.get("status") != "PASS"
            or any(f.get("severity") == "FAIL" for f in report["findings"])
            or len(snapshots) != 1
            or snapshots[0].get("kind") not in {"live", "archived", "historical"}
            or archive_identity(root, review) != captured["archive_sha256"]
        ):
            raise GateError("governance did not validate the captured pair")
    complete = {
        **captured,
        "captured_receipt": captured_sha,
        "governance_receipt": governance_sha,
        "governance_file": attempt,
        "binding_kind": snapshots[0]["kind"],
    }
    return {**complete, "completed_receipt": write_receipt(receipts / "completed.json", complete)}


def object_id(value: str) -> str:
    if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value) is None:
        raise GateError("a full Git object ID is required")
    return value


def tree_entries(git: Git, tree: str) -> dict[str, dict[str, str]]:
    rows = git.read("ls-tree", "-r", "-z", object_id(tree))
    entries = {}
    for row in rows.rstrip(b"\0").split(b"\0") if rows else ():
        header, name = row.split(b"\t", 1)
        mode, kind, blob = header.decode("ascii").split()
        path = name.decode("utf-8")
        lexical_path(path)
        if kind != "blob" or mode not in {"100644", "100755"} or path in entries:
            raise GateError("tree contains an unsupported or ambiguous entry")
        entries[path] = {"mode": mode, "blob": object_id(blob)}
    return entries


def git_entries(files: dict[str, dict]) -> dict[str, dict[str, str]]:
    return {path: {"mode": item["mode"], "blob": item["blob"]} for path, item in files.items()}


def exact_delta(
    git: Git, before: dict[str, dict[str, str]], after: dict[str, dict]
) -> dict[str, dict]:
    selected = git_entries(after)
    changed = sorted(
        path for path in before.keys() | selected.keys() if before.get(path) != selected.get(path)
    )
    git.load({before[path]["blob"] for path in changed if path in before})
    delta = {}
    for path in changed:
        entry = before.get(path)
        old = None
        if entry is not None:
            raw = git.objects[entry["blob"]]
            old = {**entry, "sha256": digest(raw), "size": len(raw)}
        delta[path] = {"before": old, "after": after.get(path)}
    return delta


def project_identity(
    git: Git, pin: GitPin, manifest: dict, report: dict, manifest_sha: str, run_id: str
) -> dict:
    head, selected = object_id(manifest["head"]), object_id(manifest["tree"])
    if report.get("status") != "PASS" or pin.head != head:
        raise GateError("exact candidate preflight did not validate the selected base")
    if report.get("head") != head or report.get("tree") != selected:
        raise GateError("exact candidate preflight identity mismatch")
    parent_tree = git.read("rev-parse", "--verify", f"{head}^{{tree}}").decode("ascii").strip()
    files = manifest["files"]
    if tree_entries(git, selected) != git_entries(files):
        raise GateError("selected tree does not match the exact manifest")
    payload = {
        "parent_commit": head,
        "parent_tree": parent_tree,
        "selected_tree": selected,
        "files": files,
        "delta": exact_delta(git, tree_entries(git, parent_tree), files),
    }
    envelope = {
        "run_id": run_id,
        "git": asdict(pin),
        "manifest_sha256": manifest_sha,
        "preflight": {
            "operation": "prepare_exact_candidate.preflight",
            "exit": report["exit_code"],
            "report_sha256": digest(json_bytes(report)),
            "bindings": report["bindings"],
        },
        "payload_sha256": digest(json_bytes(payload)),
    }
    return {
        "schema_version": 1,
        "payload": payload,
        "payload_sha256": envelope["payload_sha256"],
        "envelope": envelope,
        "envelope_sha256": digest(json_bytes(envelope)),
    }


def identify(
    root: Path, manifest_path: Path, manifest_sha: str, run_id: str, destination: Path
) -> dict:
    with protected_git(root) as (git, pin):
        destination = external_path(git.root, destination)
        if os.path.lexists(destination):
            raise GateError("identity receipt already exists")
        manifest_sha = checker.sha(manifest_sha)
        manifest = read_receipt(manifest_path, manifest_sha)
        report = exact.preflight(git.root, manifest_path, manifest_sha)
        if report.get("status") != "PASS":
            raise GateError(f"exact candidate preflight failed: {report.get('errors')}")
        identity = project_identity(
            git, pin, manifest, report, manifest_sha, checker.nonempty(run_id, "run ID")
        )
        if read_receipt(manifest_path, manifest_sha) != manifest:
            raise GateError("exact candidate manifest changed")
    return {
        "path": str(destination),
        "receipt_sha256": write_receipt(destination, identity),
        "payload_sha256": identity["payload_sha256"],
        "envelope_sha256": identity["envelope_sha256"],
    }


def completed_recording(path: Path, sha: str) -> dict:
    complete = read_receipt(path, checker.sha(sha))
    directory = path.parent
    captured = read_receipt(directory / "captured.json", checker.sha(complete["captured_receipt"]))
    if any(complete.get(key) != value for key, value in captured.items()):
        raise GateError("completed recording does not match the captured receipt")
    governance = complete["governance_file"]
    if not re.fullmatch(r"governance(?:-[0-9a-f]{32})?\.json", governance):
        raise GateError("invalid governance receipt filename")
    record = complete["record"]
    steps = (
        ("draft-qa.json", "draft_qa_receipt", [QA_SCRIPT, "--worktree", "--draft-record", record]),
        ("capture.json", "capture_receipt", [CAPTURE_SCRIPT, "--record", record]),
        (governance, "governance_receipt", [GOVERNANCE_SCRIPT, "--json"]),
    )
    previous = (None, complete["draft_qa_receipt"], complete["captured_receipt"])
    for (filename, key, command), expected_previous in zip(steps, previous, strict=True):
        step = read_receipt(directory / filename, checker.sha(complete[key]))
        if (
            step["exit"] != 0
            or step["draft_sha256"] != complete["draft_sha256"]
            or step["cwd"] != complete["git"]["root"]
            or step["command"][1:] != ["-B", *command]
            or step["previous_receipt"] != expected_previous
        ):
            raise GateError("recording receipt does not bind the required command and draft")
        checker.sha(step["stdout_sha256"])
        checker.sha(step["stderr_sha256"])
    return complete


def verify_commit(git: Git, target: str, payload: dict) -> None:
    target = object_id(target)
    parent = object_id(payload["parent_commit"])
    resolved = git.read("rev-list", "--parents", "-n", "1", target).decode("ascii").split()
    if resolved != [target, parent]:
        raise GateError("target commit or single parent does not match admission")
    git.read("merge-base", "--is-ancestor", target, "HEAD")
    tree = git.read("rev-parse", "--verify", f"{target}^{{tree}}").decode("ascii").strip()
    parent_tree = git.read("rev-parse", "--verify", f"{parent}^{{tree}}").decode("ascii").strip()
    files = payload["files"]
    if tree != payload["selected_tree"] or parent_tree != payload["parent_tree"]:
        raise GateError("target or parent tree does not match the payload")
    if tree_entries(git, tree) != git_entries(files):
        raise GateError("target entries do not match the payload")
    delta = exact_delta(git, tree_entries(git, parent_tree), files)
    if delta != payload["delta"]:
        raise GateError("target delta does not match the payload")
    changed = [item["after"] for item in delta.values() if item["after"] is not None]
    git.load({item["blob"] for item in changed})
    for item in changed:
        raw = git.objects[item["blob"]]
        if len(raw) != item["size"] or digest(raw) != item["sha256"]:
            raise GateError("target delta bytes do not match the payload")


def verify_review_at_target(
    git: Git, target: str, parent: str, recording: dict, deliverables: set[str]
) -> None:
    record = recording["record"]
    review, draft_sha = draft_identity(git.root, record)
    if review.base_revision != parent or draft_sha != recording["draft_sha256"]:
        raise GateError("record does not bind the admitted parent and draft")
    archive_sha = archive_identity(git.root, review)
    if archive_sha != recording["archive_sha256"]:
        raise GateError("archive does not match the recording receipt")
    binding_git = checker.Git(git.root)
    for subject in review.subjects:
        if not checker.matches(subject, binding_git.blob(target, subject.path)):
            raise GateError(f"target subject does not match the review: {subject.path}")
    for path, sha in ((record, draft_sha), (review.snapshot_path, archive_sha)):
        if path in deliverables:
            raw = git.blob(target, path)
            if raw is None or digest(raw) != sha:
                raise GateError(f"target review artifact does not match: {path}")
    if (
        draft_identity(git.root, record)[1] != draft_sha
        or archive_identity(git.root, review) != archive_sha
    ):
        raise GateError("review evidence changed during postflight")


def postflight(
    root: Path,
    target: str,
    deliverables: list[str],
    identity_path: Path,
    identity_sha: str,
    recording_path: Path,
    recording_sha: str,
    destination: Path,
) -> dict:
    with protected_git(root) as (git, pin):
        destination = external_path(git.root, destination)
        if os.path.lexists(destination):
            raise GateError("postflight receipt already exists")
        identity = read_receipt(identity_path, checker.sha(identity_sha))
        payload, envelope = identity["payload"], identity["envelope"]
        if (
            identity["schema_version"] != 1
            or digest(json_bytes(payload)) != identity["payload_sha256"]
            or digest(json_bytes(envelope)) != identity["envelope_sha256"]
            or envelope["payload_sha256"] != identity["payload_sha256"]
        ):
            raise GateError("invalid payload or envelope identity")
        declared = set(deliverables)
        if not declared or len(declared) != len(deliverables) or declared != set(payload["delta"]):
            raise GateError("declared deliverables do not match the exact delta")
        recording = completed_recording(recording_path, recording_sha)
        verify_commit(git, target, payload)
        verify_review_at_target(git, target, payload["parent_commit"], recording, declared)
    receipt = {
        "schema_version": 1,
        "target_commit": target,
        "resolution": "historical",
        "previous_resolution": recording["binding_kind"],
        "record": recording["record"],
        "archive_sha256": recording["archive_sha256"],
        "git": asdict(pin),
        "payload_sha256": identity["payload_sha256"],
        "identity_receipt": identity_sha,
        "recording_receipt": recording_sha,
        "deliverables": sorted(declared),
        "receipt_destination": str(destination),
    }
    return {**receipt, "receipt_sha256": write_receipt(destination, receipt)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    inspection = commands.add_parser("inspect")
    inspection.add_argument("--root", type=Path, required=True)
    inspection.add_argument("query", choices=("head", "index"))
    recording = commands.add_parser("record")
    recording.add_argument("--root", type=Path, required=True)
    recording.add_argument("--record", required=True)
    recording.add_argument("--receipts", type=Path, required=True)
    recording.add_argument("--resume-captured-sha256")
    identity = commands.add_parser("identity")
    identity.add_argument("--root", type=Path, required=True)
    identity.add_argument("--manifest", type=Path, required=True)
    identity.add_argument("--manifest-sha256", required=True)
    identity.add_argument("--run-id", required=True)
    identity.add_argument("--receipt", type=Path, required=True)
    closure = commands.add_parser("postflight")
    closure.add_argument("--root", type=Path, required=True)
    closure.add_argument("--target", required=True)
    closure.add_argument("--deliverable", action="append", required=True)
    closure.add_argument("--identity", type=Path, required=True)
    closure.add_argument("--identity-sha256", required=True)
    closure.add_argument("--recording", type=Path, required=True)
    closure.add_argument("--recording-sha256", required=True)
    closure.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.operation == "inspect":
            result = inspect(args.root, args.query)
        elif args.operation == "record":
            result = record_review(
                args.root, args.record, args.receipts, resume_sha=args.resume_captured_sha256
            )
        elif args.operation == "identity":
            result = identify(
                args.root, args.manifest, args.manifest_sha256, args.run_id, args.receipt
            )
        else:
            result = postflight(
                args.root,
                args.target,
                args.deliverable,
                args.identity,
                args.identity_sha256,
                args.recording,
                args.recording_sha256,
                args.receipt,
            )
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}))
        return 1
    print(json.dumps({"status": "PASS", **result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
