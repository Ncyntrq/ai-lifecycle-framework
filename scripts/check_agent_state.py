"""Offline, read-only governance checks. PASS is evidence integrity, not permission."""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import posixpath
import re
import stat
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path, PureWindowsPath
from typing import Any

STAGE = "docs/agent/current_stage.md"
SOURCES = (
    "docs/plans/checkpoint-4.2b-tasks.md",
    "docs/plans/checkpoint-4.2b.md",
)
CORE = (
    "AGENTS.md",
    ".agent/PLANS.md",
    "docs/agent/project_context.md",
    STAGE,
    "docs/agent/task_routing.md",
    "docs/agent/task_execution_contract.md",
    "docs/agent/review_contract.md",
    "docs/reviews/README.md",
    "docs/plans/execution-workflow.md",
    *SOURCES,
)
VERDICTS = frozenset({"PASS", "PASS WITH NON-BLOCKING NOTES", "FAIL"})
STATES = frozenset({"modified", "added", "untracked", "unchanged", "deleted"})
HISTORY_LIMIT = 1000
MAX_SUBJECTS = 10000
MAX_PATH = 4096
MAX_SUBJECT_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 32 * 1024 * 1024
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024


class InvalidEvidence(ValueError):
    """A deterministic, actionable validation failure."""


class SnapshotMismatch(InvalidEvidence):
    """A candidate contains a non-file where a subject file is required."""


class ReadLimitExceeded(InvalidEvidence):
    """A bounded reader rejected bytes exceeding its allocation limit."""


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class Subject:
    path: str
    sha256: str | None
    size: int | None
    state: str | None = None


@dataclass(frozen=True)
class Review:
    review_id: str
    task: str
    verdict: str
    base_revision: str
    reviewer_role: str
    subjects: tuple[Subject, ...]
    supplemental_patch: bool = False
    legacy: bool = False
    record_path: str = ""
    snapshot_path: str | None = None


def safe_path(root: Path, value: Any) -> Path:
    """Require canonical Git-style paths; reject symlinks/junction escapes before reads."""
    if not isinstance(value, str) or not value or len(value) > MAX_PATH or value != value.strip():
        raise InvalidEvidence("path must be a nonempty repository-relative string")
    parts = value.split("/")
    devices = {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
    if (
        PureWindowsPath(value).drive
        or value.startswith("/")
        or any(c in value for c in '\\:\x00\r\n<>"|?*')
        or any(ord(c) < 32 for c in value)
        or any(p in {"", ".", ".."} or p.casefold() == ".git" for p in parts)
        or any(p.endswith((".", " ")) for p in parts)
        or any(p.split(".")[0].casefold() in devices for p in parts)
    ):
        raise InvalidEvidence(f"unsafe or noncanonical repository path: {value!r}")
    root = root.resolve()
    candidate = root
    for part in parts:
        candidate /= part
        if candidate.is_symlink() or candidate.is_junction():
            raise InvalidEvidence(f"symlink/junction not supported: {value}")
    if not candidate.resolve().is_relative_to(root):
        raise InvalidEvidence(f"path escapes repository: {value}")
    return candidate


def read_text(root: Path, path: str) -> str:
    return safe_path(root, path).read_bytes().decode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise InvalidEvidence("SHA-256 must be 64 lowercase hexadecimal characters")
    return value


def size(value: Any) -> int:
    if type(value) is not int or value < 0:
        raise InvalidEvidence("byte size must be a non-negative integer")
    return value


def nonempty(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise InvalidEvidence(f"{name} must be a nonempty single-line string")
    return value


def object_fields(value: Any, required: set[str], optional: set[str] | None = None) -> dict:
    if not isinstance(value, dict):
        raise InvalidEvidence("expected a JSON object")
    missing = required - value.keys()
    extra = value.keys() - required - (optional or set())
    if missing or extra:
        raise InvalidEvidence(f"invalid fields: missing={sorted(missing)}, unknown={sorted(extra)}")
    return value


def unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise InvalidEvidence(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise InvalidEvidence(f"non-JSON numeric constant: {value}")


def binding(text: str, name: str, version: int = 1) -> dict:
    prefix = f"<!-- {name}:"
    if text.count(name + ":") != 1:
        raise InvalidEvidence(f"expected exactly one {name}:v{version} block")
    match = re.search(re.escape(prefix) + rf"v{version}\r?\n(.*?)\r?\n-->", text, re.DOTALL)
    if not match:
        raise InvalidEvidence(f"malformed or unsupported {name} block")
    try:
        value = json.loads(
            match[1], object_pairs_hook=unique_object, parse_constant=reject_constant
        )
    except json.JSONDecodeError as exc:
        raise InvalidEvidence(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
    if not isinstance(value, dict):
        raise InvalidEvidence("binding must be a JSON object")
    return value


def validate_stage(root: Path, text: str) -> None:
    data = object_fields(binding(text, "agent-current-stage-binding"), {"sources"})
    if not isinstance(data["sources"], list) or not data["sources"]:
        raise InvalidEvidence("sources must be a nonempty array")
    seen: set[str] = set()
    entries: list[tuple[str, str]] = []
    for item in data["sources"]:
        item = object_fields(item, {"path", "sha256"})
        path = item["path"]
        safe_path(root, path)
        if path in seen:
            raise InvalidEvidence(f"duplicate source path: {path}")
        seen.add(path)
        entries.append((path, sha(item["sha256"])))
    if seen != set(SOURCES):
        raise InvalidEvidence("source set must be exactly the current 4.2B taskboard and ExecPlan")
    for path, expected in sorted(entries):
        if digest(safe_path(root, path).read_bytes()) != expected:
            raise InvalidEvidence(f"source drift: {path}; review canonical evidence before refresh")


def parse_subjects(root: Path, record: str, items: Any) -> tuple[Subject, ...]:
    if not isinstance(items, list) or not items:
        raise InvalidEvidence("subject manifest must be a nonempty array")
    if len(items) > MAX_SUBJECTS:
        raise InvalidEvidence("subject count exceeds limit")
    subjects = []
    seen: set[str] = set()
    for item in items:
        item = object_fields(item, {"path"}, {"sha256", "size", "state"})
        path = item["path"]
        safe_path(root, path)
        if path.casefold() == record.casefold():
            raise InvalidEvidence("review record cannot include itself in its subject manifest")
        if path.casefold() in seen:
            raise InvalidEvidence(f"duplicate subject path (including case aliases): {path}")
        seen.add(path.casefold())
        state = item.get("state")
        if "state" in item and (not isinstance(state, str) or state not in STATES):
            raise InvalidEvidence(f"invalid recorded Git state for {path}")
        if state == "deleted":
            if "sha256" in item or "size" in item:
                raise InvalidEvidence("deleted subject must omit SHA-256 and size")
            subjects.append(Subject(path, None, None, state))
        else:
            if "sha256" not in item or "size" not in item:
                raise InvalidEvidence(f"subject requires SHA-256 and size: {path}")
            subjects.append(Subject(path, sha(item["sha256"]), size(item["size"]), state))
    if any((s.size or 0) > MAX_SUBJECT_BYTES for s in subjects):
        raise InvalidEvidence("subject byte size exceeds limit")
    if sum(s.size or 0 for s in subjects) > MAX_TOTAL_BYTES:
        raise InvalidEvidence("total subject byte size exceeds limit")
    return tuple(sorted(subjects, key=lambda s: s.path))


def parse_review(root: Path, record: str, text: str) -> Review:
    legacy = "agent-review-binding:" not in text
    version = 2 if "<!-- agent-review-binding:v2\n" in text.replace("\r\n", "\n") else 1
    data = parse_legacy(record, text) if legacy else binding(text, "agent-review-binding", version)
    data = object_fields(
        data,
        {"review_id", "task", "verdict", "base_revision", "reviewer_role", "subjects"}
        | ({"snapshot_path"} if version == 2 else set()),
        {"patch"},
    )
    review_id = nonempty(data["review_id"], "review ID")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", review_id):
        raise InvalidEvidence("invalid review ID")
    if Path(record).stem != review_id:
        raise InvalidEvidence("review ID must match the record filename stem")
    task = nonempty(data["task"], "qualified task/scope")
    verdict = nonempty(data["verdict"], "verdict")
    if verdict not in VERDICTS:
        raise InvalidEvidence(f"invalid verdict: {verdict}")
    base = nonempty(data["base_revision"], "base revision")
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", base):
        raise InvalidEvidence("base revision must be a full lowercase Git commit object ID")
    role = nonempty(data["reviewer_role"], "reviewer role")
    if "patch" in data:
        patch = object_fields(data["patch"], {"sha256", "size", "role"})
        sha(patch["sha256"])
        size(patch["size"])
        if patch["role"] != "supplemental":
            raise InvalidEvidence(
                "patch hashes are supplemental only; subject manifest is normative"
            )
    archive = archive_location(root, record)
    if version == 2 and data["snapshot_path"] != archive:
        raise InvalidEvidence("snapshot_path must equal the deterministic archive location")
    subjects = parse_subjects(root, record, data["subjects"])
    if any(s.path.casefold() == archive.casefold() for s in subjects):
        raise InvalidEvidence("archive cannot include itself in its subject manifest")
    return Review(
        review_id,
        task,
        verdict,
        base,
        role,
        subjects,
        "patch" in data,
        legacy,
        record,
        archive if version == 2 else None,
    )


def one(pattern: str, text: str, label: str) -> str:
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise InvalidEvidence(f"legacy record requires exactly one {label}")
    return matches[0]


def legacy_integer(text: str) -> int:
    if not re.fullmatch(r"(?:0|[1-9][0-9]*|[1-9][0-9]{0,2}(?:,[0-9]{3})+)", text):
        raise InvalidEvidence("invalid legacy byte size or manifest count")
    return int(text.replace(",", ""))


def parse_legacy(record: str, text: str) -> dict:
    """Parse the existing numbered Markdown report format, not a particular task/hash."""
    text = text.replace("\r\n", "\n")

    def field(label: str) -> str:
        return one(r"^- \*\*" + re.escape(label) + r":\*\* `([^`\r\n]+)`.*$", text, label)

    data: dict[str, Any] = {
        "review_id": field("Review ID"),
        "task": field("Qualified Task / Scope"),
        "base_revision": field("Base Revision (HEAD)"),
        "reviewer_role": one(r"^- \*\*Reviewer:\*\* (.+)$", text, "reviewer"),
    }
    section = one(r"(?s:^## \d+\. Verdict\r?\n(.*?)(?=^## |\Z))", text, "verdict section")
    data["verdict"] = one(r"^### \*\*([^*\r\n]+)\*\*\r?$", section, "verdict")
    count = legacy_integer(
        one(
            r"^- \*\*Raw Subject File SHA-256 Manifest \(([0-9,]+) files\):\*\*\r?$",
            text,
            "manifest heading",
        )
    )
    table = one(
        r"(?s:^\| SHA-256 Checksum \| File Path \| Byte Size \| Git State \|\r?\n"
        r"\| :--- \| :--- \| :--- \| :--- \|\r?\n((?:\|[^\r\n]*\|\r?\n)+))",
        text,
        "manifest table",
    )
    states = {
        "Tracked modified (unstaged)": "modified",
        "Tracked modified (staged)": "modified",
        "Tracked added (staged)": "added",
        "Tracked unchanged": "unchanged",
        "Untracked (new file)": "untracked",
    }
    items = []
    for row in table.splitlines():
        match = re.fullmatch(
            r"\| `([^`]+)` \| \[`([^`]+)`\]\(([^)]+)\) \| ([0-9,]+) \| ([^|]+) \|", row
        )
        if not match or match[5] not in states:
            raise InvalidEvidence("malformed legacy manifest row or Git state")
        linked_path = posixpath.normpath(posixpath.join(posixpath.dirname(record), match[3]))
        if linked_path != match[2]:
            raise InvalidEvidence("legacy manifest link does not identify its subject path")
        items.append(
            {
                "sha256": match[1],
                "path": match[2],
                "size": legacy_integer(match[4]),
                "state": states[match[5]],
            }
        )
    if count != len(items):
        raise InvalidEvidence("legacy manifest count does not match rows")
    data["subjects"] = items
    if "Tracked Diff Patch SHA-256" in text:
        patch = one(
            r"^- \*\*Tracked Diff Patch SHA-256:\*\* (`[^`]+` \([0-9,]+ bytes\))\r?$",
            text,
            "patch metadata",
        )
        match = re.fullmatch(r"`([^`]+)` \(([0-9,]+) bytes\)", patch)
        assert match is not None
        data["patch"] = {
            "sha256": match[1],
            "size": legacy_integer(match[2]),
            "role": "supplemental",
        }
    return data


class Git:
    """Argument-array plumbing only; no writes, filters, replacement objects or lazy fetch."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def run(self, *args: str, allowed: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(
            {
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_NO_REPLACE_OBJECTS": "1",
                "GIT_NO_LAZY_FETCH": "1",
                "GIT_OPTIONAL_LOCKS": "0",
                "GIT_TERMINAL_PROMPT": "0",
                "GIT_LITERAL_PATHSPECS": "1",
            }
        )
        result = subprocess.run(
            [
                "git",
                "--no-pager",
                "--no-optional-locks",
                "-c",
                "protocol.allow=never",
                "-c",
                "core.fsmonitor=false",
                "-C",
                str(self.root),
                *args,
            ],
            capture_output=True,
            env=env,
            timeout=30,
            check=False,
        )
        if result.returncode not in allowed:
            raise InvalidEvidence(
                f"Git {args[0]} failed (exit {result.returncode}); local objects required"
            )
        return result

    def base(self, revision: str) -> str:
        commit = self.run("rev-parse", "--verify", "--end-of-options", revision + "^{commit}")
        resolved = commit.stdout.decode("ascii").strip()
        if resolved != revision:
            raise InvalidEvidence("base revision must identify a commit, not a tag")
        if self.run("merge-base", "--is-ancestor", resolved, "HEAD", allowed=(0, 1)).returncode:
            raise InvalidEvidence("base revision is not an ancestor of current HEAD")
        return resolved

    def blob(self, commit: str, path: str) -> bytes | None:
        listing = self.run("ls-tree", "-z", commit, "--", path).stdout
        if not listing:
            return None
        entries = listing.rstrip(b"\0").split(b"\0")
        if len(entries) != 1:
            raise InvalidEvidence(f"ambiguous Git path: {path}")
        meta, name = entries[0].split(b"\t", 1)
        mode, kind, oid = meta.split()
        if name.decode("utf-8") != path or mode not in {b"100644", b"100755"} or kind != b"blob":
            raise SnapshotMismatch(f"subject must be an ordinary Git file: {path}")
        if int(self.run("cat-file", "-s", oid.decode("ascii")).stdout) > MAX_SUBJECT_BYTES:
            raise ReadLimitExceeded(f"Git subject byte size exceeds limit: {path}")
        return self.run("cat-file", "blob", oid.decode("ascii")).stdout


def matches(subject: Subject, data: bytes | None) -> bool:
    if subject.state == "deleted":
        return data is None
    return data is not None and len(data) == subject.size and digest(data) == subject.sha256


def live_bytes(root: Path, path: str) -> bytes | None:
    file = safe_path(root, path)
    try:
        return ordinary_bytes(file, MAX_SUBJECT_BYTES)
    except FileNotFoundError:
        return None


def ordinary_bytes(file: Path, limit: int) -> bytes:
    """Bound reads before allocation; never read devices, directories or pipes."""
    if not stat.S_ISREG(file.stat().st_mode):
        raise SnapshotMismatch(f"expected ordinary file: {file.name}")
    if file.stat().st_size > limit:
        raise ReadLimitExceeded(f"file byte size exceeds limit: {file.name}")
    with file.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ReadLimitExceeded(f"file byte size exceeds limit: {file.name}")
    return data


def archive_location(root: Path, record: str) -> str:
    safe_path(root, record)
    parts = record.split("/")
    if len(parts) < 4 or parts[:2] != ["docs", "reviews"] or not record.endswith(".md"):
        raise InvalidEvidence("record must be a qualified Markdown path under docs/reviews")
    location = "docs/review-snapshots/" + "/".join(parts[2:])[:-3] + ".json"
    safe_path(root, location)
    return location


def subject_metadata(subject: Subject) -> dict:
    item: dict[str, Any] = {"path": subject.path}
    if subject.state is not None:
        item["state"] = subject.state
    if subject.state != "deleted":
        item.update(sha256=subject.sha256, size=subject.size)
    return item


def validate_archive(
    root: Path, review: Review, record_bytes: bytes, raw: bytes
) -> dict[str, bytes | None]:
    """Validate a whole retained snapshot, without extracting any subject."""
    if len(raw) > MAX_ARCHIVE_BYTES:
        raise InvalidEvidence("archive JSON byte size exceeds limit")
    try:
        data = json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise InvalidEvidence("malformed archive JSON") from exc
    data = object_fields(
        data, {"schema_version", "record", "base_revision", "provenance", "subjects"}
    )
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise InvalidEvidence("unsupported archive schema version")
    record = object_fields(data["record"], {"path", "sha256", "size"})
    if (
        record["path"] != review.record_path
        or sha(record["sha256"]) != digest(record_bytes)
        or size(record["size"]) != len(record_bytes)
    ):
        raise InvalidEvidence("archive record binding mismatch")
    if data["base_revision"] != review.base_revision:
        raise InvalidEvidence("archive base revision mismatch")
    provenance = object_fields(data["provenance"], {"method", "observed_at", "source"})
    if provenance["method"] not in ("capture", "reconstruction"):
        raise InvalidEvidence("invalid archive provenance method")
    nonempty(provenance["source"], "provenance source")
    try:
        observed = datetime.fromisoformat(nonempty(provenance["observed_at"], "observed_at"))
    except ValueError as exc:
        raise InvalidEvidence("observed_at must be an ISO timestamp with timezone") from exc
    if observed.utcoffset() is None:
        raise InvalidEvidence("observed_at requires a timezone")
    items = data["subjects"]
    if not isinstance(items, list) or len(items) != len(review.subjects):
        raise InvalidEvidence("archive must contain the entire subject manifest")
    payloads: dict[str, bytes | None] = {}
    total = 0
    for subject, item in zip(review.subjects, items, strict=True):
        expected = subject_metadata(subject)
        fields = set(expected) | ({"content_base64"} if subject.state != "deleted" else set())
        item = object_fields(item, fields)
        # Exact metadata AND types matter: JSON bool must never equal a size of 0/1.
        if "size" in item:
            size(item["size"])
        if {k: v for k, v in item.items() if k != "content_base64"} != expected:
            raise InvalidEvidence("archive subject metadata/order mismatch")
        payload = None
        if subject.state != "deleted":
            encoded = item["content_base64"]
            if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_SUBJECT_BYTES + 2) // 3):
                raise InvalidEvidence("invalid or oversized base64 payload")
            try:
                payload = base64.b64decode(encoded, validate=True)
            except (ValueError, binascii.Error) as exc:
                raise InvalidEvidence("invalid base64 payload") from exc
            if base64.b64encode(payload).decode("ascii") != encoded:
                raise InvalidEvidence("noncanonical base64 payload")
            total += len(payload)
            if len(payload) > MAX_SUBJECT_BYTES or total > MAX_TOTAL_BYTES:
                raise InvalidEvidence("decoded payload byte size exceeds limit")
        if not matches(subject, payload):
            raise InvalidEvidence(f"archive payload hash/size mismatch: {subject.path}")
        payloads[subject.path] = payload
    return payloads


def retained_archive(root: Path, review: Review) -> tuple[str, bytes] | None:
    location = archive_location(root, review.record_path)
    try:
        raw = ordinary_bytes(safe_path(root, location), MAX_ARCHIVE_BYTES)
    except FileNotFoundError:
        if review.snapshot_path is not None:
            raise InvalidEvidence(
                "v2 requires a durable archive; recording is incomplete"
            ) from None
        return None
    record_bytes = ordinary_bytes(safe_path(root, review.record_path), MAX_ARCHIVE_BYTES)
    validate_archive(root, review, record_bytes, raw)
    return location, raw


def resolve_snapshot(root: Path, review: Review, git: Git) -> tuple[str, str | None]:
    base = git.base(review.base_revision)  # Even a live match must have a real, related base.
    archive = retained_archive(root, review)  # Corruption must not be hidden by live/history.
    return resolve_subject_snapshot(root, review, git, base, archive is not None)


def resolve_subject_snapshot(
    root: Path, review: Review, git: Git, base: str, archived: bool = False
) -> tuple[str, str | None]:
    try:
        if all(matches(s, live_bytes(root, s.path)) for s in review.subjects):
            return "live", None
    except (IsADirectoryError, SnapshotMismatch, ReadLimitExceeded):
        # Later candidates may exceed the limit while retained reviewed bytes do not.
        # Archive/record validation happens before this candidate-only fallback.
        pass
    history = (
        git.run("rev-list", "--ancestry-path", f"--max-count={HISTORY_LIMIT + 1}", f"{base}..HEAD")
        .stdout.decode("ascii")
        .splitlines()
    )
    # A single commit must match the whole manifest; never combine files across revisions.
    for commit in sorted({base, *history[:HISTORY_LIMIT]}):
        try:
            if all(matches(s, git.blob(commit, s.path)) for s in review.subjects):
                return "historical", commit
        except (SnapshotMismatch, ReadLimitExceeded):
            continue
    if archived:
        return "archived", None
    if len(history) > HISTORY_LIMIT:
        raise InvalidEvidence(
            f"no matching snapshot in bounded search ({HISTORY_LIMIT} descendants)"
        )
    raise InvalidEvidence(
        "subject matches neither live files nor a reachable descendant/base snapshot"
    )


def discover_reviews(root: Path) -> list[str]:
    folder = safe_path(root, "docs/reviews")
    if not folder.is_dir():
        raise InvalidEvidence("docs/reviews directory is missing")
    result = []

    def fail_walk(error: OSError) -> None:
        raise error

    for directory, dirs, files in os.walk(folder, followlinks=False, onerror=fail_walk):
        dirs.sort()
        for name in dirs + sorted(files):
            relative = (Path(directory) / name).relative_to(root).as_posix()
            safe_path(root, relative)
        for name in sorted(files):
            if name.lower().endswith(".md") and name.lower() not in {"readme.md", "conventions.md"}:
                result.append((Path(directory) / name).relative_to(root).as_posix())
    return sorted(result)


def core_invariants(root: Path) -> list[Finding]:
    findings = []
    texts = {}
    for path in CORE:
        try:
            texts[path] = " ".join(read_text(root, path).replace("**", "").split())
        except (OSError, UnicodeError, InvalidEvidence) as exc:
            findings.append(Finding(path, "CORE_FILE", "FAIL", str(exc)))
    statements = (
        (STAGE, "DERIVED / NON-AUTHORITATIVE.", "DERIVED"),
        (
            "docs/agent/task_routing.md",
            "Successful routing does not equal authorization.",
            "ROUTING",
        ),
        (
            "docs/agent/review_contract.md",
            "Review-only work remains read-only: no fixes,",
            "READ_ONLY",
        ),
        (
            "docs/agent/review_contract.md",
            "If a reviewer is separately authorized to fix,",
            "FIX_SCOPE",
        ),
        (
            "docs/reviews/README.md",
            "Review records are evidence, not canonical task status or acceptance authority.",
            "EVIDENCE",
        ),
        (STAGE, "SECURITY HOLD ACTIVE; no publication authorized.", "HOLD"),
        ("AGENTS.md", "SECURITY HOLD remains ACTIVE; no publication is authorized.", "HOLD"),
    )
    for path, statement, code in statements:
        if path in texts and statement not in texts[path]:
            findings.append(
                Finding(path, "INVARIANT_" + code, "FAIL", f"missing statement: {statement}")
            )
    return findings


def check(root: Path) -> dict:
    root = root.resolve()
    findings = core_invariants(root)
    snapshots = []
    try:
        validate_stage(root, read_text(root, STAGE))
    except (OSError, UnicodeError, InvalidEvidence) as exc:
        findings.append(Finding(STAGE, "STAGE_BINDING", "FAIL", str(exc)))
    try:
        records = discover_reviews(root)
    except (OSError, InvalidEvidence) as exc:
        findings.append(Finding("docs/reviews", "REVIEW_DISCOVERY", "FAIL", str(exc)))
        records = []
    git = Git(root)
    try:
        actual = Path(git.run("rev-parse", "--show-toplevel").stdout.decode("utf-8").strip())
        if actual.resolve() != root:
            raise InvalidEvidence("checker root differs from Git repository top-level")
        git.run("rev-parse", "--verify", "HEAD^{commit}")
    except (OSError, UnicodeError, InvalidEvidence, subprocess.TimeoutExpired) as exc:
        findings.append(Finding(".", "GIT_REPOSITORY", "FAIL", str(exc)))
        records = []
    for record in records:
        try:
            review = parse_review(root, record, read_text(root, record))
            kind, commit = resolve_snapshot(root, review, git)
            snapshot = {"record": record, "kind": kind, "commit": commit}
            if kind == "archived":
                archive = retained_archive(root, review)
                assert archive is not None
                snapshot.update(archive_path=archive[0], archive_sha256=digest(archive[1]))
            snapshots.append(snapshot)
            if review.legacy:
                findings.append(
                    Finding(record, "LEGACY_FORMAT", "WARNING", "legacy Markdown binding")
                )
            if review.supplemental_patch:
                findings.append(
                    Finding(
                        record,
                        "SUPPLEMENTAL_PATCH",
                        "WARNING",
                        "patch syntax checked only; raw-byte subject manifest is normative",
                    )
                )
        except (OSError, UnicodeError, InvalidEvidence, subprocess.TimeoutExpired) as exc:
            findings.append(Finding(record, "REVIEW_BINDING", "FAIL", str(exc)))
    return {
        "schema_version": 1,
        "status": "FAIL" if any(f.severity == "FAIL" for f in findings) else "PASS",
        "findings": [asdict(f) for f in sorted(findings)],
        "snapshots": sorted(snapshots, key=lambda s: s["record"]),
    }


def render(result: dict, json_mode: bool = False) -> str:
    if json_mode:
        return json.dumps(result, ensure_ascii=True, sort_keys=True, indent=2)
    lines = [f"{result['status']}: governance integrity (not task authorization)"]
    for snapshot in result["snapshots"]:
        location = snapshot.get("archive_path") or snapshot["commit"] or "working tree"
        lines.append(f"PASS {snapshot['record']}: {snapshot['kind']} snapshot {location}")
    for finding in result["findings"]:
        lines.append(
            f"{finding['severity']} {finding['code']} {finding['path']}: {finding['message']}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit deterministic JSON")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    try:
        result = check(root)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        result = {
            "schema_version": 1,
            "status": "FAIL",
            "snapshots": [],
            "findings": [asdict(Finding(".", "CHECKER_ERROR", "FAIL", str(exc)))],
        }
    print(render(result, args.json))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
