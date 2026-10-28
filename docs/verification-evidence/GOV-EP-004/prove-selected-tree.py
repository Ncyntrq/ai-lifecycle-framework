"""M3 non-staging tree proofs in a NEW independent, index-free directory.

All Git subprocesses are reads. Python serializes private blob/tree objects;
canonical objects are read-only alternates. No index, commit, ref, branch or
worktree operation is performed against the canonical repository.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import zlib

ROOT = pathlib.Path(__file__).absolute().parents[3]
BASE = ROOT / "docs/verification-evidence/GOV-EP-004"
SPEC = importlib.util.spec_from_file_location(
    "ep4", ROOT / "scripts/check_wp_pub_evidence_package.py"
)
assert SPEC is not None and SPEC.loader is not None
ep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ep)
PIN = ep.SOURCE_CANDIDATE["admitted_execution_raw_index_baseline"]
COMMANDS: list[dict] = []


def checkpoint(label: str) -> dict:
    record = {
        "label": label,
        "observed_at": dt.datetime.now(dt.UTC).isoformat(),
        "raw_index_sha256": ep.sha((ROOT / ".git/index").read_bytes()),
    }
    print(json.dumps(record), flush=True)
    ep.need(record["raw_index_sha256"] == PIN, "canonical raw index drift")
    return record


def git(
    root: pathlib.Path, *args: str, data: bytes | None = None, allow_failure: bool = False
) -> subprocess.CompletedProcess:
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(
        {
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_NO_LAZY_FETCH": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_ATTR_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_LITERAL_PATHSPECS": "1",
        }
    )
    command = [
        "git",
        "--no-pager",
        "-c",
        "protocol.allow=never",
        "-c",
        "core.fsmonitor=false",
        "-C",
        str(root),
        *args,
    ]
    process = subprocess.run(command, input=data, capture_output=True, env=env, check=False)
    COMMANDS.append(
        {
            "argv": command,
            "exit": process.returncode,
            "stdin_sha256": ep.sha(data) if data is not None else None,
            "stdout_sha256": ep.sha(process.stdout),
            "stderr_sha256": ep.sha(process.stderr),
        }
    )
    if not allow_failure:
        ep.need(process.returncode == 0 and not process.stderr, "Git read failed: " + args[0])
    return process


def oid(kind: bytes, payload: bytes) -> str:
    return ep.hashlib.sha1(kind + b" " + str(len(payload)).encode() + b"\0" + payload).hexdigest()


def main(destination: pathlib.Path) -> None:
    before = checkpoint("SELECTED_TREE_PROOF_BEFORE")
    ep.need(
        destination.is_absolute() and not destination.is_relative_to(ROOT),
        "new absolute external destination required",
    )
    ep.need(not destination.exists(), "proof destination already exists")
    ep.need(not (ROOT / ".git/index.lock").exists(), "canonical index lock present")
    admission_raw = (ROOT / ep.ADMISSION).read_bytes()
    ep.need(ep.sha(admission_raw) == ep.ADMISSION_SHA256, "M1 admission differs")
    admission = json.loads(admission_raw)
    ep.validate(ROOT, ROOT / ep.MANIFEST)
    head = git(ROOT, "rev-parse", "HEAD").stdout.decode().strip()
    ep.need(head == ep.SOURCE_CANDIDATE["head"], "HEAD drift")
    logical = git(ROOT, "ls-files", "--stage", "-z").stdout
    selected = git(ROOT, "diff", "--cached", "--name-only", "-z").stdout
    patch = git(ROOT, "diff", "--cached", "--binary", "--no-ext-diff").stdout
    for raw, key in (
        (logical, "logical_index_sha256"),
        (selected, "staged_paths_sha256"),
        (patch, "staged_patch_sha256"),
    ):
        ep.need(ep.sha(raw) == ep.SOURCE_CANDIDATE[key], "source fingerprint differs")
    entries = {}
    for row in logical.split(b"\0")[:-1]:
        metadata, path = row.split(b"\t", 1)
        mode, value, stage = metadata.split()
        ep.need(stage == b"0" and mode in (b"100644", b"100755"), "unsupported source entry")
        entries[path.decode()] = (mode.decode(), value.decode())
    request = b"".join((value[1] + "\n").encode() for _, value in sorted(entries.items()))
    batch = git(ROOT, "cat-file", "--batch", data=request).stdout
    payloads, offset = {}, 0
    for path, (_mode, value) in sorted(entries.items()):
        end = batch.index(b"\n", offset)
        actual, kind, size = batch[offset:end].split()
        size = int(size)
        ep.need(
            actual.decode() == value and kind == b"blob" and size <= 128 * 1024 * 1024,
            "blob header differs",
        )
        offset = end + 1
        payload = batch[offset : offset + size]
        offset += size
        ep.need(
            batch[offset : offset + 1] == b"\n" and oid(b"blob", payload) == value,
            "source blob differs",
        )
        offset += 1
        payloads[path] = payload
    ep.need(offset == len(batch), "extra blob batch bytes")
    with ep.SafeReads() as reader:
        own = reader.inventory(BASE)
        updates = set(ep.AFFECTED) | set(admission["governance_accounting"])
        updates |= {
            "scripts/check_wp_pub_evidence_package.py",
            "tests/unit/test_wp_pub_evidence_package.py",
        }
        updates |= {ep.EVIDENCE + "/" + path for path in own}
        for path in sorted(updates):
            payloads[path] = reader.read(ROOT / path, 128 * 1024 * 1024)
            entries[path] = (entries.get(path, ("100644", ""))[0], oid(b"blob", payloads[path]))
        update_pins = {path: ep.sha(payloads[path]) for path in sorted(updates)}
    head_entries = {}
    for row in git(ROOT, "ls-tree", "-r", "-z", head).stdout.split(b"\0")[:-1]:
        metadata, path = row.split(b"\t", 1)
        mode, kind, value = metadata.split()
        ep.need(kind == b"blob" and mode in (b"100644", b"100755"), "unsupported base entry")
        head_entries[path.decode()] = (mode.decode(), value.decode())
    gov_entries = {**head_entries, **{path: entries[path] for path in updates}}
    protected_staged = sorted(set(admission["selected_paths"]) - set(ep.AFFECTED))
    ep.need(len(protected_staged) == 162, "protected staged remainder differs")
    objects = destination / "repo/.git/objects"
    repo = destination / "repo"
    created = set()
    written_objects = set()

    with ep._WinFS() as writer:
        writer.mkdir(destination)

        def directory(path: pathlib.Path) -> None:
            if path in created or path == destination:
                return
            directory(path.parent)
            writer.mkdir(path)
            created.add(path)

        def write(path: pathlib.Path, raw: bytes) -> None:
            directory(path.parent)
            writer.write_new(path, raw)

        directory(repo / ".git/refs/heads")
        directory(repo / ".git/refs/tags")
        directory(objects / "info")
        write(repo / ".git/HEAD", (head + "\n").encode())
        write(
            repo / ".git/config",
            b"[core]\n\trepositoryformatversion = 0\n\tbare = false\n\tfilemode = false\n",
        )
        write(objects / "info/alternates", ((ROOT / ".git/objects").as_posix() + "\n").encode())

        def object_file(kind: bytes, raw: bytes) -> str:
            value = oid(kind, raw)
            if value not in written_objects:
                body = kind + b" " + str(len(raw)).encode() + b"\0" + raw
                write(objects / value[:2] / value[2:], zlib.compress(body, 9))
                written_objects.add(value)
            return value

        for path in sorted(updates):
            ep.need(
                object_file(b"blob", payloads[path]) == entries[path][1], "private object differs"
            )
        for path, payload in sorted(payloads.items()):
            ep.relative_path(path)
            write(repo / path, payload)

        def tree(mapping: dict) -> str:
            node = {}
            for path, (mode, value) in sorted(mapping.items()):
                current, parts = node, ep.relative_path(path)
                for part in parts[:-1]:
                    current = current.setdefault(part, {})
                ep.need(parts[-1] not in current, "tree path collision")
                current[parts[-1]] = (mode.lstrip("0").encode(), bytes.fromhex(value))

            def emit(current: dict) -> str:
                raw = b""
                for name, value in sorted(
                    current.items(),
                    key=lambda item: (
                        item[0].encode() + (b"/" if isinstance(item[1], dict) else b"")
                    ),
                ):
                    mode, digest = (
                        (b"40000", bytes.fromhex(emit(value))) if isinstance(value, dict) else value
                    )
                    raw += mode + b" " + name.encode() + b"\0" + digest
                return object_file(b"tree", raw)

            return emit(node)

        full_tree = tree(entries)
        gov_tree = tree(gov_entries)
    ep.need(not (repo / ".git/index").exists(), "proof must remain index-free")
    raw_proofs = []
    for label, value in (
        ("full-selected-projection", full_tree),
        ("GOV-EP-004-only-delta", gov_tree),
    ):
        process = git(
            repo,
            "diff",
            "--check",
            "--no-ext-diff",
            "--no-textconv",
            "--no-color",
            "--no-renames",
            head,
            value,
            allow_failure=True,
        )
        raw_proofs.append(
            {
                "subject": label,
                "tree": value,
                "native_exit": process.returncode,
                "stdout": process.stdout.decode(errors="backslashreplace"),
                "stderr": process.stderr.decode(errors="backslashreplace"),
            }
        )
        ep.need(
            process.returncode == 0 and not process.stdout and not process.stderr,
            "prospective whitespace proof failed",
        )
    checker_spec = importlib.util.spec_from_file_location(
        "ep4_proof_governance", ROOT / "scripts/check_agent_state.py"
    )
    assert checker_spec is not None and checker_spec.loader is not None
    checker = importlib.util.module_from_spec(checker_spec)
    sys.modules[checker_spec.name] = checker
    checker_spec.loader.exec_module(checker)
    checker_before = checkpoint("PROSPECTIVE_GOVERNANCE_IMMEDIATELY_BEFORE")
    governance = checker.check(repo)
    checker_after = checkpoint("PROSPECTIVE_GOVERNANCE_IMMEDIATELY_AFTER")
    ep.need(governance["status"] == "PASS", "prospective governance integrity failed")
    policy_spec = importlib.util.spec_from_file_location(
        "ep4_unchanged_whitespace", ROOT / "scripts/check_git_whitespace.py"
    )
    assert policy_spec is not None and policy_spec.loader is not None
    policy = importlib.util.module_from_spec(policy_spec)
    sys.modules[policy_spec.name] = policy
    policy_spec.loader.exec_module(policy)
    with ep.SafeReads() as snapshot_reader:

        class TreeSnapshot:
            """Exact immutable tree view for unchanged Integrity, not an index.

            Each requested byte string is checked against the independently
            materialized projection. No filesystem/live-source fallback exists.
            """

            def __init__(self) -> None:
                self.root = repo
                self.head = head
                self.names = set(payloads)
                self.git = policy.Git(repo)

            def path(self, root: pathlib.Path, value: str) -> pathlib.Path:
                return policy.safe_path(root, value)

            def read(self, path: str, limit: int = policy.MAX_ARCHIVE_BYTES) -> bytes | None:
                if path not in payloads:
                    return None
                value = snapshot_reader.read(repo / path, limit)
                ep.need(value == payloads[path], "tree-view input differs")
                return value

            def required(self, path: str, limit: int = policy.MAX_ARCHIVE_BYTES) -> bytes:
                value = self.read(path, limit)
                ep.need(value is not None, "missing tree-view input")
                assert value is not None
                return value

        snapshot = TreeSnapshot()
        integrity = policy.Integrity(snapshot)
        integrity.validate()
        findings = policy.parse_diagnostics(snapshot, b"")
        ep.need(not findings, "unexpected prospective diagnostics")
    ep.need(not (repo / ".git/index").exists(), "proof created an index")
    ep.need(git(ROOT, "ls-files", "--stage", "-z").stdout == logical, "source entries changed")
    ep.need(
        git(ROOT, "diff", "--cached", "--binary", "--no-ext-diff").stdout == patch,
        "source patch changed",
    )
    ep.need(
        git(ROOT, "diff", "--cached", "--name-only", "-z").stdout == selected,
        "source paths changed",
    )
    with ep.SafeReads() as reader:
        ep.need(reader.inventory(BASE) == own, "task evidence inventory changed during proof")
        for path, digest in update_pins.items():
            ep.need(
                ep.sha(reader.read(ROOT / path, 128 * 1024 * 1024)) == digest,
                "projection source changed",
            )
        for path in payloads:
            ep.need(
                reader.read(repo / path, len(payloads[path])) == payloads[path],
                "materialized candidate differs",
            )
    after = checkpoint("SELECTED_TREE_PROOF_AFTER")
    report = {
        "status": "PASS",
        "scope": "non-staging selected-tree proof; no cached CLI or canonical transition claim",
        "source_head": head,
        "source_complete_selected_tree": ep.SOURCE_CANDIDATE["tree"],
        "full_selected_tree": full_tree,
        "gov_only_tree": gov_tree,
        "candidate_root": str(repo),
        "index_created": False,
        "commits_created": 0,
        "source_raw_index_sha256": PIN,
        "checkpoints": [before, checker_before, checker_after, after],
        "raw_proofs": raw_proofs,
        "governance": governance,
        "unchanged_whitespace_integrity": {"status": "PASS", "snapshots": integrity.snapshots},
        "findings": findings,
        "policy_proof_exit": 0,
        "policy_basis": (
            "Both object comparisons have native exit 0 and empty diagnostics. "
            "The unchanged governance checker and unchanged whitespace Integrity "
            "and diagnostic-parser routines validate the exact full tree view. "
            "This index-free selected-tree proof is not a cached gate CLI run."
        ),
        "tool_hashes": {
            path: ep.sha((ROOT / path).read_bytes())
            for path in ("scripts/check_git_whitespace.py", "scripts/check_agent_state.py")
        },
        "proposed_gov_paths": sorted(updates),
        "preserved_162_staged_paths": {
            path: admission["selected_entries"][path] for path in protected_staged
        },
        "candidate_files": {
            path: {
                "mode": entries[path][0],
                "oid": entries[path][1],
                "sha256": ep.sha(raw),
                "size": len(raw),
            }
            for path, raw in sorted(payloads.items())
        },
        "commands": COMMANDS,
        "canonical_writes": [],
        "canonical_cached_state": (
            "Frozen M1 subject; known 118980 ineligible findings remain, "
            "not rerun or relabeled PASS."
        ),
        "self_exclusion": [
            str(destination / "selected-tree-proof.json"),
            ep.EVIDENCE + "/verification/selected-tree-proof.json.gz",
            ep.EVIDENCE + "/verification/review-readiness.json",
        ],
        "later_git_gate": (
            "Later recording requires a fresh exact manifest/grant and actual cached gate. "
            "The two named new self-evidence outputs receive separate clean-byte QA."
        ),
        "security_hold": "ACTIVE",
    }
    with (destination / "selected-tree-proof.json").open("xb") as stream:
        stream.write(ep.json_bytes(report))
    print(
        json.dumps(
            {
                "status": "PASS",
                "full_selected_tree": full_tree,
                "gov_only_tree": gov_tree,
                "candidate_files": len(payloads),
                "report": str(destination / "selected-tree-proof.json"),
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=pathlib.Path, required=True)
    main(parser.parse_args().destination)
