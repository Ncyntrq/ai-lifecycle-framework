"""Immutable-evidence whitespace gate; never grants policy adoption."""

from __future__ import annotations

import argparse
import base64
import codecs
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import types
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

# Transport bounds match the retained-evidence convention. Semantic validation
# is loaded exclusively from the selected checker below, never from a live import.
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_SUBJECT_BYTES = 8 * 1024 * 1024
MAX_PATH = 4096
MAX_CANDIDATE_BYTES = 256 * 1024 * 1024
CHECKER = "scripts/check_agent_state.py"
RECOVERY = "docs/review-snapshot-recovery/"


class GateError(ValueError):
    """Candidate, Git, parser or integrity failure (exit 2)."""


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def ordinary_bytes(file: Path, limit: int) -> bytes:
    info = file.stat()
    if not stat.S_ISREG(info.st_mode):
        raise GateError(f"expected ordinary file: {file.name}")
    if info.st_size > limit:
        raise GateError(f"file byte size exceeds limit: {file.name}")
    with file.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise GateError(f"file byte size exceeds limit: {file.name}")
    return raw


def safe_path(root: Path, value: str) -> Path:
    lexical_path(value)
    current = root
    for part in value.split("/"):
        current /= part
        if current.is_symlink() or current.is_junction():
            raise GateError(f"symlink/junction not supported: {value}")
    if not current.resolve().is_relative_to(root):
        raise GateError(f"path escapes repository: {value}")
    return current


class Git:
    """Local plumbing, no filters, optional locks, replacement objects or lazy fetch."""

    def __init__(self, root: Path):
        self.root = root
        self.objects: dict[str, bytes] = {}
        self.trees: dict[str, dict[str, str]] = {}
        self.tree_inputs: dict[str, bytes] = {}
        self.object_directory: str | None = None
        self.alternate_objects: str | None = None
        self.isolated_index: str | None = None

    def run(self, *args: str, data: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_NO_REPLACE_OBJECTS="1",
            GIT_NO_LAZY_FETCH="1",
            GIT_OPTIONAL_LOCKS="0",
            GIT_TERMINAL_PROMPT="0",
            GIT_LITERAL_PATHSPECS="1",
            GIT_ATTR_NOSYSTEM="1",
            LC_ALL="C",
            LANG="C",
        )
        if self.object_directory is not None:
            env["GIT_OBJECT_DIRECTORY"] = self.object_directory
            env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(self.alternate_objects)
        if self.isolated_index is not None:
            env["GIT_INDEX_FILE"] = self.isolated_index
        return subprocess.run(
            [
                "git",
                "--no-pager",
                "--no-optional-locks",
                "-c",
                "protocol.allow=never",
                "-c",
                "core.fsmonitor=false",
                # Config/attribute admission below rejects repository overrides.
                # Suppress the implicit user attributes file as well: it is not
                # controlled by GIT_CONFIG_GLOBAL and is outside either candidate.
                *(["-c", "core.attributesfile=" + os.devnull] if args[0] == "diff" else []),
                "-C",
                str(self.root),
                *args,
            ],
            input=data,
            capture_output=True,
            env=env,
            timeout=30,
            check=False,
        )

    def read(self, *args: str, data: bytes | None = None) -> bytes:
        result = self.run(*args, data=data)
        if result.returncode:
            raise GateError(
                f"Git {args[0]} failed (exit {result.returncode}); local objects required"
            )
        return result.stdout

    def load(self, oids: set[str]) -> None:
        missing = sorted(oids - self.objects.keys())
        if not missing:
            return
        request = ("\n".join(missing) + "\n").encode("ascii")
        headers = self.read("cat-file", "--batch-check", data=request).splitlines()
        if len(headers) != len(missing):
            raise GateError("incomplete object size response")
        sizes = []
        for oid, header in zip(missing, headers, strict=True):
            fields = header.split()
            if len(fields) != 3 or fields[:2] != [oid.encode(), b"blob"]:
                raise GateError("unavailable or non-blob local object")
            count = int(fields[2])
            if count > MAX_ARCHIVE_BYTES:
                raise GateError("object byte size exceeds limit")
            sizes.append(count)
        if sum(sizes) + sum(map(len, self.objects.values())) > MAX_CANDIDATE_BYTES:
            raise GateError("candidate object budget exceeded")
        raw = self.read("cat-file", "--batch", data=request)
        offset = 0
        for oid, count in zip(missing, sizes, strict=True):
            end = raw.index(b"\n", offset)
            if raw[offset:end] != f"{oid} blob {count}".encode():
                raise GateError("object batch identity mismatch")
            offset = end + 1
            self.objects[oid] = raw[offset : offset + count]
            offset += count
            if raw[offset : offset + 1] != b"\n":
                raise GateError("truncated object batch")
            offset += 1
        if offset != len(raw):
            raise GateError("unexpected object batch suffix")

    def blob(self, commit: str, path: str) -> bytes | None:
        if commit not in self.trees:
            tree = {}
            self.tree_inputs[commit] = self.read("ls-tree", "-r", "-z", commit)
            for row in self.tree_inputs[commit].split(b"\0"):
                if not row:
                    continue
                meta, name = row.split(b"\t", 1)
                mode, kind, oid = meta.split()
                tree[name.decode("utf-8")] = (
                    oid.decode() if mode in {b"100644", b"100755"} and kind == b"blob" else ""
                )
            self.trees[commit] = tree
        oid = self.trees[commit].get(path)
        if oid is None:
            return None
        if not oid:
            raise GateError("historical subject is not an ordinary file")
        self.load({oid})
        return self.objects[oid]


def lexical_path(value: str) -> None:
    # Cross-platform canonical path grammar; no live filesystem consultation.
    # Worktree link/containment checks are performed separately in safe_path.
    parts = value.split("/") if isinstance(value, str) else []
    devices = {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
    if (
        not isinstance(value, str)
        or not value
        or len(value) > MAX_PATH
        or value != value.strip()
        or any(c in value for c in '\\:\x00\r\n<>"|?*')
        or any(ord(c) < 32 or ord(c) == 127 for c in value)
        or any(p in {"", ".", ".."} or p.casefold() == ".git" for p in parts)
        or any(p.endswith((".", " ")) for p in parts)
        or any(p.split(".")[0].casefold() in devices for p in parts)
    ):
        raise GateError(f"unsafe or ambiguous path: {value!r}")


class DiffEnvironment:
    """Fail closed before raw diff on unsupported attributes or executable filters.

    Attribute semantics are deliberately unsupported, including index fallback,
    ignored ancestor files and info/attributes. No repository config is written.
    Effective config and the complete consulted attribute-path inventory are
    rechecked around execution; fingerprints never disclose configuration values.
    """

    def __init__(self, git: Git):
        self.git = git
        self.snapshot = self.inspect()

    def inspect(self) -> dict:
        config = self.git.read("config", "--null", "--no-includes", "--list")
        if len(config) > MAX_SUBJECT_BYTES:
            raise GateError("raw diff configuration exceeds byte limit")
        effective = {}
        for row in config.split(b"\0"):
            if not row:
                continue
            key, _, value = row.partition(b"\n")
            name = key.decode("utf-8").lower()
            if (
                name == "include.path"
                or name.startswith("includeif.")
                or name in {"core.attributesfile", "core.whitespace", "core.eol"}
                or (name.startswith("filter.") and name.endswith((".clean", ".process")))
            ):
                raise GateError(
                    "raw diff refused: unsupported attributes/filter/config key " + name
                )
            effective[name] = value
        if effective.get("core.autocrlf", b"false").lower() not in {b"false", b"no", b"off", b"0"}:
            raise GateError("raw diff refused: core.autocrlf conversion is unsupported")

        names = self.git.read("ls-files", "--cached", "--others", "--exclude-standard", "-z")
        attributes = {".gitattributes"}
        for raw in names.split(b"\0"):
            if not raw:
                continue
            path = raw.decode("utf-8")
            lexical_path(path)
            if Path(path).name.casefold() == ".gitattributes":
                raise GateError("raw diff refused: candidate/index attributes are unsupported")
            for parent in Path(path).parents:
                attributes.add((parent / ".gitattributes").as_posix())
        for path in sorted(attributes):
            # Even ignored and unstaged files affect Git's cached diagnostics.
            if safe_path(self.git.root, path).exists():
                raise GateError("raw diff refused: working attributes are unsupported: " + path)
        info_path = Path(
            self.git.read("rev-parse", "--git-path", "info/attributes").decode().strip()
        )
        if not info_path.is_absolute():
            info_path = self.git.root / info_path
        if info_path.exists() or info_path.is_symlink() or info_path.is_junction():
            raise GateError("raw diff refused: info/attributes is unsupported")
        return {
            "config_sha256": digest(config),
            "attribute_paths": sorted(attributes),
            "info_attributes_path": str(info_path),
            "user_attributes": "disabled for raw diff",
            "system_attributes": "disabled",
        }

    def recheck(self) -> None:
        if self.inspect() != self.snapshot:
            raise GateError("concurrent raw diff configuration/attribute inventory drift")


class Candidate:
    def __init__(self, root: Path, mode: str):
        if mode not in {"cached", "worktree"}:
            raise GateError("exactly one candidate mode required")
        self.root, self.mode = root.resolve(), mode
        self.git = Git(self.root)
        if (
            Path(self.git.read("rev-parse", "--show-toplevel").decode().strip()).resolve()
            != self.root
        ):
            raise GateError("candidate root must be the repository top-level")
        self.head = self.git.read("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
        self.index_path = Path(self.git.read("rev-parse", "--git-path", "index").decode().strip())
        if not self.index_path.is_absolute():
            self.index_path = self.root / self.index_path
        if self.index_path.is_symlink() or self.index_path.is_junction():
            raise GateError("unsupported index link")
        self.index_raw = ordinary_bytes(self.index_path, MAX_ARCHIVE_BYTES)
        self.entries_raw = self.git.read("ls-files", "--stage", "-z")
        self.entries: dict[str, str] = {}
        self.modes: dict[str, str] = {}
        for row in self.entries_raw.split(b"\0"):
            if not row:
                continue
            meta, name = row.split(b"\t", 1)
            permission, oid, stage = meta.split()
            if stage != b"0" or permission not in {b"100644", b"100755"}:
                raise GateError("unmerged index or unsupported file mode")
            path = name.decode("utf-8")
            self.entries[path] = oid.decode("ascii")
            self.modes[path] = permission.decode("ascii")
        self.names_raw = self.list_names()
        self.names = set(self.names_raw.decode("utf-8").rstrip("\0").split("\0")) - {""}
        self.aliases: dict[str, str] = {}
        for name in sorted(self.names):
            self.path(self.root, name)
        self.inputs: dict[str, bytes | None] = {}
        if mode == "cached":
            self.git.load(set(self.entries.values()))
        else:
            # Snapshot all diff inputs before invoking Git; an ordinary file may
            # gain a defect while review evidence stays unchanged.
            for path in sorted(self.names):
                self.read(path)

    def list_names(self) -> bytes:
        if self.mode == "cached":
            return "\0".join(sorted(self.entries)).encode("utf-8")
        return self.git.read("ls-files", "--cached", "--others", "--exclude-standard", "-z")

    def path(self, root: Path, value: str) -> Path:
        lexical_path(value)
        parts = value.split("/")
        for i in range(1, len(parts) + 1):
            prefix = "/".join(parts[:i])
            existing = self.aliases.setdefault(prefix.casefold(), prefix)
            if existing != prefix:
                raise GateError(f"case-aliased candidate path: {value}")
        if self.mode == "worktree":
            return safe_path(self.root, value)
        return self.root / value

    def read(self, path: str, limit: int = MAX_ARCHIVE_BYTES) -> bytes | None:
        file = self.path(self.root, path)
        if path not in self.inputs:
            if self.mode == "cached":
                oid = self.entries.get(path)
                raw = None if oid is None else self.git.objects[oid]
            else:
                try:
                    raw = ordinary_bytes(file, limit)
                except FileNotFoundError:
                    raw = None
            self.inputs[path] = raw
            if sum(len(b) for b in self.inputs.values() if b is not None) > MAX_CANDIDATE_BYTES:
                raise GateError("candidate input budget exceeded")
        raw = self.inputs[path]
        if raw is not None and len(raw) > limit:
            raise GateError(f"candidate input exceeds byte limit: {path}")
        return raw

    def required(self, path: str, limit: int = MAX_ARCHIVE_BYTES) -> bytes:
        raw = self.read(path, limit)
        if raw is None:
            raise GateError(f"missing candidate input: {path}")
        return raw

    def recheck(self) -> None:
        if (
            self.git.read("rev-parse", "HEAD").decode().strip() != self.head
            or ordinary_bytes(self.index_path, MAX_ARCHIVE_BYTES) != self.index_raw
            or self.git.read("ls-files", "--stage", "-z") != self.entries_raw
            or self.list_names() != self.names_raw
        ):
            raise GateError("concurrent HEAD/index/path inventory drift")
        for path, before in self.inputs.items():
            if self.mode == "worktree":
                file = self.path(self.root, path)
                try:
                    after = ordinary_bytes(file, MAX_ARCHIVE_BYTES)
                except FileNotFoundError:
                    after = None
                if before != after:
                    raise GateError(f"concurrent input drift: {path}")
        # Recheck every local object read, including legacy historical proof in
        # either mode. Deleted/corrupt objects cannot hide behind the read cache.
        fresh = Git(self.root)
        fresh.load(set(self.git.objects))
        if fresh.objects != self.git.objects:
            raise GateError("concurrent object drift")
        for commit, before in self.git.tree_inputs.items():
            if fresh.read("ls-tree", "-r", "-z", commit) != before:
                raise GateError("concurrent historical tree drift")

    def fingerprints(self) -> dict:
        return {
            "head": self.head,
            "index_sha256": digest(self.index_raw),
            "index_entries_sha256": digest(self.entries_raw),
            "inputs": {
                p: None if b is None else {"sha256": digest(b), "size": len(b)}
                for p, b in sorted(self.inputs.items())
            },
            "objects": {
                oid: {"sha256": digest(raw), "size": len(raw)}
                for oid, raw in sorted(self.git.objects.items())
            },
            "historical_trees": {
                commit: digest(raw) for commit, raw in sorted(self.git.tree_inputs.items())
            },
        }


@contextmanager
def selected_tree(candidate: Candidate) -> Iterator[str]:
    """Build only temporary tree objects; never write/refresh the source index.

    Object-to-object diff cannot reuse stat-matching converted worktree bytes.
    The alternate object store is read-only; all new trees go to our owned temp.
    """
    git = candidate.git
    objects = Path(git.read("rev-parse", "--git-path", "objects").decode().strip())
    if not objects.is_absolute():
        objects = candidate.root / objects
    with tempfile.TemporaryDirectory(prefix="gov-iso-objects-") as directory:
        object_dir = Path(directory) / "objects"
        object_dir.mkdir()
        git.object_directory = str(object_dir)
        # Git accepts a C-quoted alternate path, including Windows drive colons.
        # Git C quoting supports literal UTF-8, not JSON's \uXXXX escape form.
        git.alternate_objects = json.dumps(str(objects.resolve()), ensure_ascii=False)
        git.isolated_index = str(Path(directory) / "index")
        try:
            git.read("update-index", "-z", "--index-info", data=candidate.entries_raw)
            tree = git.read("write-tree").decode().strip()
            # Diff/pack need the object store, but must observe the real source
            # index for drift checks. The temporary index has served its purpose.
            git.isolated_index = None
            yield tree
        finally:
            git.object_directory = None
            git.alternate_objects = None
            git.isolated_index = None


def load_checker(candidate: Candidate) -> Any:
    raw = candidate.required(CHECKER, MAX_SUBJECT_BYTES)
    module = types.ModuleType("_whitespace_candidate_checker")
    module.__file__ = str(candidate.root / CHECKER)
    sys.modules[module.__name__] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    # Parsers are exactly the selected candidate's implementation. Their path
    # checks consult the same candidate, never the other filesystem view.
    module.safe_path = candidate.path
    return module


def working_tree(candidate: Candidate) -> str:
    """Snapshot tracked working bytes into the already isolated object store.

    Git's stat shortcut can also hide worktree changes after conversion-policy
    changes. Compare index objects to these raw bytes, retaining git diff's
    tracked-file semantics; untracked evidence is still validated by Integrity.
    """
    git = candidate.git
    if git.object_directory is None:
        raise GateError("working snapshot requires an isolated object store")
    rows = []
    for path in sorted(candidate.entries):
        raw = candidate.read(path)
        if raw is None:
            continue
        oid = git.read("hash-object", "-w", "--stdin", "--no-filters", data=raw).decode().strip()
        rows.append(f"{candidate.modes[path]} {oid} 0\t{path}".encode() + b"\0")
    git.isolated_index = str(Path(git.object_directory).parent / "worktree-index")
    try:
        git.read("update-index", "-z", "--index-info", data=b"".join(rows))
        return git.read("write-tree").decode().strip()
    finally:
        git.isolated_index = None


def is_record(path: str) -> bool:
    return (
        path.startswith("docs/reviews/")
        and path.lower().endswith(".md")
        and Path(path).name.lower() not in {"readme.md", "conventions.md"}
    )


class Integrity:
    def __init__(self, candidate: Candidate):
        self.candidate = candidate
        self.checker = load_checker(candidate)
        self.records: dict[str, dict] = {}
        self.archives: dict[str, dict] = {}
        self.anchors: dict[str, list[tuple[bytes, dict]]] = {}
        self.recoveries: dict[str, dict] = {}
        self.snapshots: list[dict] = []

    def validate(self) -> None:
        c, checker = self.candidate, self.checker
        for path in sorted(p for p in c.names if is_record(p)):
            raw = c.read(path)
            if raw is None:  # An actually deleted record is outside this candidate.
                continue
            review = checker.parse_review(c.root, path, raw.decode("utf-8"))
            resolved = (
                c.git.read(
                    "rev-parse", "--verify", "--end-of-options", review.base_revision + "^{commit}"
                )
                .decode()
                .strip()
            )
            if resolved != review.base_revision:
                raise GateError("review base must be a commit")
            c.git.read("merge-base", "--is-ancestor", resolved, c.head)
            archive_path = checker.archive_location(c.root, path)
            archive = c.read(archive_path)
            if archive is not None:
                payloads = checker.validate_archive(c.root, review, raw, archive)
                proof = {
                    "record": path,
                    "archive": archive_path,
                    "record_sha256": digest(raw),
                    "archive_sha256": digest(archive),
                }
                self.records[path] = proof
                self.archives[archive_path] = proof
                for subject, payload in payloads.items():
                    c.path(c.root, subject)
                    if payload is not None:
                        self.anchors.setdefault(subject, []).append((payload, proof))
                kind = "archived"
            elif review.snapshot_path is not None:
                raise GateError(f"missing required retained archive: {archive_path}")
            else:
                # Preserve v1/legacy integrity compatibility; no whitespace waiver.
                subjects = review.subjects
                live_match = True
                for subject in subjects:
                    value = c.read(subject.path)
                    if value is not None and len(value) > checker.MAX_SUBJECT_BYTES:
                        live_match = False
                    elif not checker.matches(subject, value):
                        live_match = False
                kind = "candidate"
                if not live_match:
                    history = (
                        c.git.read(
                            "rev-list",
                            "--ancestry-path",
                            f"--max-count={checker.HISTORY_LIMIT + 1}",
                            f"{resolved}..{c.head}",
                        )
                        .decode()
                        .splitlines()
                    )
                    found = False
                    for commit in sorted({resolved, *history[: checker.HISTORY_LIMIT]}):
                        if all(checker.matches(s, c.git.blob(commit, s.path)) for s in subjects):
                            found = True
                            break
                    if not found:
                        raise GateError(f"no complete candidate/history snapshot: {path}")
                    kind = "historical"
            self.snapshots.append({"record": path, "kind": kind})
        for path in sorted(c.names):
            if path.startswith("docs/review-snapshots/") and c.read(path) is not None:
                if path not in self.archives:
                    raise GateError(f"unbound or unexpected retained archive: {path}")

    def anchor(self, path: str, raw: bytes) -> dict | None:
        for payload, proof in self.anchors.get(path, []):
            if payload == raw:
                return proof
        return None

    def recovery(self, path: str, raw: bytes) -> dict | None:
        c, checker = self.candidate, self.checker
        parts = path.split("/")
        if len(parts) < 5 or "/".join(parts[:2]) + "/" != RECOVERY:
            return None
        base = "/".join(parts[:4])
        suffix = "/".join(parts[4:])
        if suffix not in {
            "inventory.json",
            "inventory.sha256",
            "index-entries.bin",
        } and not suffix.startswith("files/"):
            return None
        proof = self.anchor(path, raw)
        if proof is None:
            return None
        if base not in self.recoveries:
            inventory_path = base + "/inventory.json"
            inventory = c.required(inventory_path, checker.MAX_SUBJECT_BYTES)
            checksum = c.required(base + "/inventory.sha256", 66)
            if checksum not in {(digest(inventory) + ending).encode() for ending in ("\n", "\r\n")}:
                raise GateError("recovery inventory digest mismatch")
            data = json.loads(
                inventory,
                object_pairs_hook=checker.unique_object,
                parse_constant=checker.reject_constant,
            )
            checker.object_fields(data, {"branch", "files", "head", "index_sha256", "observed_at"})
            checker.nonempty(data["branch"], "branch")
            checker.nonempty(data["observed_at"], "observed_at")
            if not isinstance(data["head"], str) or not re.fullmatch(
                r"[0-9a-f]{40}|[0-9a-f]{64}", data["head"]
            ):
                raise GateError("invalid recovery HEAD")
            index = c.required(base + "/index-entries.bin", checker.MAX_SUBJECT_BYTES)
            if checker.sha(data["index_sha256"]) != digest(index):
                raise GateError("recovery index digest mismatch")
            if not isinstance(data["files"], list) or len(data["files"]) > checker.MAX_SUBJECTS:
                raise GateError("invalid recovery inventory files")
            seen: set[str] = set()
            copies = set()
            for item in data["files"]:
                checker.object_fields(item, {"path", "sha256", "size"}, {"copy"})
                name = item["path"]
                c.path(c.root, name)
                if name.casefold() in seen:
                    raise GateError("duplicate/case-aliased recovery mapping")
                seen.add(name.casefold())
                checker.sha(item["sha256"])
                if checker.size(item["size"]) > checker.MAX_SUBJECT_BYTES:
                    raise GateError("recovery copy exceeds byte limit")
                if "copy" in item:
                    if item["copy"] != "files/" + name:
                        raise GateError("unsafe or mismatched recovery copy mapping")
                    copy_path = base + "/" + item["copy"]
                    copy_raw = c.required(copy_path, checker.MAX_SUBJECT_BYTES)
                    if len(copy_raw) != item["size"] or digest(copy_raw) != item["sha256"]:
                        raise GateError("recovery copy hash/size mismatch")
                    copies.add(copy_path)
            actual = {
                p for p in c.names if p.startswith(base + "/files/") and c.read(p) is not None
            }
            if actual != copies:
                raise GateError("recovery inventory does not map every copy")
            self.recoveries[base] = {
                "inventory": inventory_path,
                "inventory_sha256": digest(inventory),
            }
        return {**proof, **self.recoveries[base]}

    def proof(self, path: str, raw: bytes) -> dict | None:
        if path in self.records:
            return self.records[path]
        if path in self.archives:
            anchor = self.anchor(path, raw)
            if anchor is not None:
                return {**self.archives[path], "anchor": anchor}
            # Exact raw archive bytes need a separate retained/historical anchor.
            commits = (
                self.candidate.git.read(
                    "rev-list", f"--max-count={self.checker.HISTORY_LIMIT}", self.candidate.head
                )
                .decode()
                .splitlines()
            )
            for commit in commits:
                if self.candidate.git.blob(commit, path) == raw:
                    return {**self.archives[path], "historical_commit": commit}
            return None
        return self.recovery(path, raw)


def parse_diagnostics(candidate: Candidate, raw: bytes) -> list[dict]:
    lines = raw.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    findings = []
    position = 0
    while position < len(lines):
        header = lines[position].decode("utf-8")
        match = re.fullmatch(r"(.+):([1-9][0-9]*): (.+)\.", header)
        if not match:
            raise GateError("unknown/unparseable Git whitespace diagnostic")
        path, number, kind = match.groups()
        if path.startswith('"'):
            if not path.endswith('"'):
                raise GateError("malformed quoted diagnostic path")
            path = codecs.escape_decode(path[1:-1].encode("ascii"))[0].decode("utf-8")
        candidate.path(candidate.root, path)
        if path not in candidate.names:
            raise GateError("diagnostic path absent from selected candidate")
        payload = candidate.required(path)
        source_lines = payload.split(b"\n")
        line = int(number)
        if line > len(source_lines):
            raise GateError("diagnostic line outside candidate")
        position += 1
        eligible_type = False
        if kind == "new blank line at EOF":
            eligible_type = line < len(source_lines) and all(
                x in {b"", b"\r"} for x in source_lines[line - 1 :]
            )
        elif kind in {
            "trailing whitespace",
            "space before tab in indent",
            "indent with spaces",
            "tab in indent",
            "trailing whitespace, space before tab in indent",
        }:
            if position >= len(lines) or lines[position] != b"+" + source_lines[line - 1]:
                raise GateError("diagnostic content differs from selected candidate")
            position += 1
            value = source_lines[line - 1]
            eligible_type = (
                kind == "trailing whitespace"
                and line < len(source_lines)
                and value.endswith(b"\r")
                and not value[:-1].endswith((b" ", b"\t", b"\r"))
            )
        else:
            raise GateError(f"unknown Git whitespace diagnostic type: {kind}")
        findings.append({"path": path, "line": line, "type": kind, "eligible_type": eligible_type})
    if len({(f["path"], f["line"], f["type"]) for f in findings}) != len(findings):
        raise GateError("duplicate Git diagnostic")
    return sorted(findings, key=lambda f: (f["path"], f["line"], f["type"]))


def check(root: Path, mode: str) -> dict:
    report: dict[str, Any] = {
        "schema_version": 1,
        "candidate_mode": mode,
        "policy": "IMMUTABLE EVIDENCE / NOT AUTHORIZATION",
        "status": "ERROR",
        "exit_code": 2,
        "raw": None,
        "findings": [],
        "errors": [],
    }
    candidate = None
    environment = None
    raw_attempted = False
    command = [
        "diff",
        "--check",
        "--no-ext-diff",
        "--no-textconv",
        "--no-color",
        "--no-renames",
    ]
    try:
        environment = DiffEnvironment(Git(root.resolve()))
        candidate = Candidate(root, mode)
        environment.recheck()
        raw_attempted = True
        with selected_tree(candidate) as tree:
            if mode == "cached":
                command.extend([candidate.head, tree])
            else:
                command.extend([tree, working_tree(candidate)])
            raw = candidate.git.run(*command)
        report["raw"] = {
            "command": ["git", *command],
            "exit_code": raw.returncode,
            "stdout": raw.stdout.decode("utf-8", errors="backslashreplace"),
            "stderr": raw.stderr.decode("utf-8", errors="backslashreplace"),
            "stdout_base64": base64.b64encode(raw.stdout).decode(),
            "stderr_base64": base64.b64encode(raw.stderr).decode(),
        }
        environment.recheck()
        if raw.returncode not in {0, 2} or raw.stderr:
            raise GateError("Git whitespace command failed or emitted unexpected stderr")
        report["findings"] = parse_diagnostics(candidate, raw.stdout)
        if bool(report["findings"]) != (raw.returncode == 2):
            raise GateError("Git exit/diagnostic mismatch")
        integrity = Integrity(candidate)
        integrity.validate()
        report["integrity"] = {"status": "PASS", "snapshots": integrity.snapshots}
        for finding in report["findings"]:
            eligible_type = finding.pop("eligible_type")
            proof = (
                integrity.proof(finding["path"], candidate.required(finding["path"]))
                if eligible_type
                else None
            )
            finding.update(
                classification="eligible" if proof else "ineligible",
                proof=proof,
                reason="exact immutable evidence with retained proof"
                if proof
                else "ordinary/unproven artifact or non-eligible whitespace",
            )
        candidate.recheck()
        environment.recheck()
        code = 1 if any(f["classification"] == "ineligible" for f in report["findings"]) else 0
        report.update(exit_code=code, status="FAIL" if code else "PASS")
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        SyntaxError,
        AttributeError,
        ImportError,
        RecursionError,
        subprocess.TimeoutExpired,
    ) as exc:
        report["errors"].append(str(exc))
    finally:
        if not raw_attempted and environment is not None and mode == "worktree":
            # Candidate failures do not bypass raw-command admission. Preserve
            # diagnostics only when this same environment is still safe/stable.
            try:
                environment.recheck()
                raw_attempted = True
                raw = environment.git.run(*command)
                report["raw"] = {
                    "command": ["git", *command],
                    "exit_code": raw.returncode,
                    "stdout": raw.stdout.decode("utf-8", errors="backslashreplace"),
                    "stderr": raw.stderr.decode("utf-8", errors="backslashreplace"),
                    "stdout_base64": base64.b64encode(raw.stdout).decode(),
                    "stderr_base64": base64.b64encode(raw.stderr).decode(),
                }
                environment.recheck()
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                report["errors"].append(f"raw Git diagnostics unavailable: {exc}")
        if report["raw"] is None:
            report["raw_unavailable_reason"] = (
                "raw Git invocation failed to return a result; not retried"
                if raw_attempted
                else "raw Git not executed: environment/candidate admission failed"
            )
        if environment is not None:
            report["execution_environment"] = environment.snapshot
        if candidate is not None:
            report["fingerprints"] = candidate.fingerprints()
        for finding in report["findings"]:
            finding.pop("eligible_type", None)
            finding.setdefault("classification", "error")
            finding.setdefault("reason", "validation incomplete; no admission")
            finding.setdefault("proof", None)
    return report


def render(report: dict, json_mode: bool = False) -> str:
    if json_mode:
        return json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True)
    lines = [
        f"{report['status']}: immutable-evidence whitespace gate ({report['candidate_mode']}); "
        "not policy adoption"
    ]
    if report.get("purpose"):
        lines.append(report["purpose"])
    if report["raw"] is not None:
        raw = report["raw"]
        lines.extend([f"Raw Git exit: {raw['exit_code']}", raw["stdout"], raw["stderr"]])
    elif report.get("raw_unavailable_reason"):
        lines.append(report["raw_unavailable_reason"])
    lines.extend(
        f"{f['classification']}: {f['path']}:{f['line']}: {f['reason']}" for f in report["findings"]
    )
    lines.extend(report["errors"])
    return "\n".join(lines)


def check_draft(root: Path, path: str) -> dict:
    """Read-only full-text QA before capture, never a finalized-record exemption."""
    report: dict[str, Any] = {
        "schema_version": 1,
        "candidate_mode": "worktree",
        "purpose": "draft QA only",
        "policy": "IMMUTABLE EVIDENCE / NOT AUTHORIZATION",
        "status": "ERROR",
        "exit_code": 2,
        "raw": None,
        "findings": [],
        "errors": [],
    }
    candidate = None
    try:
        candidate = Candidate(root, "worktree")
        if not is_record(path):
            raise GateError("draft must be a qualified review record")
        checker = load_checker(candidate)
        raw = candidate.required(path, checker.MAX_SUBJECT_BYTES)
        review = checker.parse_review(candidate.root, path, raw.decode("utf-8"))
        if review.snapshot_path is None:
            raise GateError("new draft requires binding v2")
        if (
            path in candidate.entries
            or candidate.git.read("log", "--format=%H", "--max-count=1", candidate.head, "--", path)
            or candidate.read(review.snapshot_path) is not None
        ):
            raise GateError(
                "draft QA refuses staged/historical/retained records; preserve exact bytes"
            )
        lines = raw.split(b"\n")
        bad = [
            i
            for i, line in enumerate(lines, 1)
            if line.endswith((b" ", b"\t", b"\r")) or re.match(rb"^\t* +\t", line)
        ]
        if raw.endswith(b"\n\n"):
            bad.append(len(lines) - 1)
        if not raw.endswith(b"\n"):
            bad.append(len(lines))
        report["findings"] = [
            {
                "path": path,
                "line": i,
                "type": "draft whitespace",
                "classification": "ineligible",
                "reason": "correct authorized draft before capture",
                "proof": None,
            }
            for i in sorted(set(bad))
        ]
        candidate.recheck()
        report.update(status="FAIL" if bad else "PASS", exit_code=1 if bad else 0)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        SyntaxError,
        AttributeError,
        ImportError,
        RecursionError,
        subprocess.TimeoutExpired,
    ) as exc:
        report["errors"].append(str(exc))
    finally:
        if candidate is not None:
            report["fingerprints"] = candidate.fingerprints()
    return report


def print_safe(value: str) -> None:
    """Escape only presentation, keeping raw byte evidence in JSON base64 fields."""
    encoding = sys.stdout.encoding or "ascii"
    print(value.encode(encoding, errors="backslashreplace").decode(encoding))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--cached", action="store_true")
    mode.add_argument("--worktree", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--draft-record", help="worktree-only draft QA before authorized capture")
    args = parser.parse_args(argv)
    if args.draft_record and not args.worktree:
        parser.error("--draft-record requires --worktree")
    root = Path(__file__).resolve().parents[1]
    report = (
        check_draft(root, args.draft_record)
        if args.draft_record
        else check(root, "cached" if args.cached else "worktree")
    )
    print_safe(render(report, args.json))
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
