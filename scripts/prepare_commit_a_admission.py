"""A3-STAT-01: one disposable-index prime, then strict, retained command guards.

The CLI admits only the frozen COMMIT-A subject. Synthetic callers can supply a
different Policy to exercise the same proof without touching that subject.
No operation supplies execution, database, Git recording or publication authority.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

LIMIT = 64 * 1024 * 1024
TOOL_ROOT = Path(__file__).absolute().parent
HELPER = TOOL_ROOT / "prepare_exact_candidate.py"
TRANSPORT = TOOL_ROOT / "check_git_whitespace.py"
PINS = {
    str(HELPER): "cb665741e90cd606736897b5ce754049b8bcc59f0e5c652f96b6b09df0d57c77",
    str(TRANSPORT): "8ba955f4953e1aef78669010e3df13de43056a11c29549ca886364caf1a9794e",
}
STAT_FIELDS = (
    (0, 4, "ctime_seconds"),
    (4, 8, "ctime_nanoseconds"),
    (8, 12, "mtime_seconds"),
    (12, 16, "mtime_nanoseconds"),
    (16, 20, "device"),
    (20, 24, "inode"),
    (28, 32, "uid"),
    (32, 36, "gid"),
    (36, 40, "size"),
)


class Rejected(ValueError):
    """Incomplete or changed admission proof; never a policy success."""


def need(condition: object, message: str) -> None:
    if not condition:
        raise Rejected(message)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def oid(kind: str, raw: bytes) -> str:
    return hashlib.sha1(f"{kind} {len(raw)}\0".encode() + raw).hexdigest()


def no_links(path: Path) -> None:
    need(path.is_absolute(), "absolute path required")
    need(".." not in path.parts, "parent traversal rejected")
    for part in (path, *path.parents):
        need(not part.is_symlink() and not part.is_junction(), "linked path rejected")


def read(path: Path, limit: int = LIMIT) -> bytes:
    no_links(path)
    before = path.stat()
    need(stat.S_ISREG(before.st_mode) and before.st_size <= limit, "ordinary bounded file required")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    # Windows fstat's ctime interpretation differs from path stat. Access time
    # can change merely by reading. Compare identity/size/mtime across APIs and
    # ctime only within each API, retaining nanosecond precision.
    final = path.stat()

    def identity(info: os.stat_result) -> tuple[int, ...]:
        return (
            info.st_dev,
            info.st_ino,
            stat.S_IFMT(info.st_mode),
            info.st_nlink,
            info.st_size,
            info.st_mtime_ns,
        )

    need(
        identity(before) == identity(opened) == identity(after) == identity(final)
        and before.st_ctime_ns == final.st_ctime_ns
        and opened.st_ctime_ns == after.st_ctime_ns
        and before.st_mode == final.st_mode
        and opened.st_mode == after.st_mode,
        "concurrent input change",
    )
    need(len(raw) == before.st_size and len(raw) <= limit, "truncated or oversized input")
    return raw


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode("ascii")


def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def decode(raw: bytes) -> dict[str, Any]:
    result = json.loads(raw, object_pairs_hook=pairs)
    need(isinstance(result, dict), "JSON object required")
    return dict(result)


def save(path: Path, raw: bytes) -> None:
    no_links(path)
    with path.open("xb") as stream:
        stream.write(raw)


def path_name(name: str) -> None:
    parts = name.split("/")
    devices = {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(10)),
        *(f"lpt{i}" for i in range(10)),
    }
    need(bool(name) and len(name) <= 4096 and name == name.strip(), "unsafe path")
    need(not any(ord(c) < 32 or ord(c) == 127 or c in '\\:<>"|?*' for c in name), "unsafe path")
    need(
        all(
            p not in {"", ".", ".."}
            and p.casefold() != ".git"
            and not p.endswith((".", " "))
            and p.split(".")[0].casefold() not in devices
            for p in parts
        ),
        "unsafe path",
    )


@dataclass(frozen=True)
class Policy:
    count: int = 194
    delta_count: int = 65
    head: str = "d6733f42456e218a2ef92ae0b1a8d8aa12e0d395"
    tree: str = "174191f1021616395c3ae12b545c8c4c870d39d1"
    source_index: str = "304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a"
    entries: str = "eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0"


FROZEN = Policy()


@dataclass(frozen=True)
class Entry:
    path: str
    blob: str
    offset: int
    end: int


def trees(files: dict[str, Any]) -> dict[str, tuple[int, int, str]]:
    """Compute Git tree objects directly; never consult cache-tree/write-tree."""
    nodes: dict[str, Any] = {}
    for path, item in files.items():
        current = nodes
        parts = path.split("/")
        for part in parts[:-1]:
            need(not isinstance(current.get(part), str), "file/directory collision")
            current = current.setdefault(part, {})
        need(parts[-1] not in current, "file/directory collision")
        current[parts[-1]] = item["blob"]
    result: dict[str, tuple[int, int, str]] = {}

    def visit(node: dict[str, Any], prefix: str) -> tuple[int, int, str]:
        raw = bytearray()
        count = 0
        directories = 0
        for name in sorted(
            node, key=lambda n: (n + ("/" if isinstance(node[n], dict) else "")).encode()
        ):
            value = node[name]
            if isinstance(value, dict):
                n, _, tree = visit(value, prefix + name + "/")
                mode, object_id = b"40000", tree
                count += n
                directories += 1
            else:
                mode, object_id = b"100644", value
                count += 1
            raw.extend(mode + b" " + name.encode("utf-8") + b"\0" + bytes.fromhex(object_id))
        item = (count, directories, oid("tree", bytes(raw)))
        result[prefix.rstrip("/")] = item
        return item

    visit(nodes, "")
    return result


def validate_tree(raw: bytes, computed: dict[str, tuple[int, int, str]]) -> None:
    offset = 0
    seen: set[str] = set()

    def visit(prefix: str, root: bool = False) -> None:
        nonlocal offset
        end = raw.index(b"\0", offset)
        name = raw[offset:end].decode("utf-8")
        need((root and name == "") or (not root and name and "/" not in name), "TREE path")
        path = prefix + name
        need(path not in seen and path in computed, "TREE duplicate/unknown node")
        seen.add(path)
        offset = end + 1
        end = raw.index(b"\n", offset)
        fields = raw[offset:end]
        need(re.fullmatch(rb"(?:0|[1-9][0-9]*) (?:0|[1-9][0-9]*)", fields), "TREE counts")
        count, children = map(int, fields.split())
        offset = end + 1
        need(offset + 20 <= len(raw), "TREE truncated OID")
        tree = raw[offset : offset + 20].hex()
        offset += 20
        need((count, children, tree) == computed[path], "TREE structure/hash mismatch")
        for _ in range(children):
            visit(path + "/" if path else "")

    visit("", True)
    need(offset == len(raw) and seen == set(computed), "TREE incomplete/trailing nodes")


def parse_index(raw: bytes, files: dict[str, Any], count: int) -> tuple[list[Entry], bytes]:
    need(32 <= len(raw) <= LIMIT, "index size")
    need(hashlib.sha1(raw[:-20]).digest() == raw[-20:], "index trailer checksum")
    need(raw[:12] == b"DIRC" + struct.pack(">II", 2, count), "DIRC v2/count required")
    need(len(files) == count and 0 < count <= 10000, "expected inventory count")
    computed = trees(files)
    entries: list[Entry] = []
    aliases: dict[str, str] = {}
    previous = b""
    offset = 12
    for _ in range(count):
        need(offset + 64 <= len(raw) - 20, "truncated entry")
        flags = int.from_bytes(raw[offset + 60 : offset + 62], "big")
        need(flags & 0xF000 == 0, "unsupported stage/assume-valid/extended flags")
        end = raw.index(b"\0", offset + 62, len(raw) - 20)
        name = raw[offset + 62 : end]
        need(len(name) == flags & 0xFFF and len(name) < 0xFFF, "name-length flags")
        need(name > previous, "duplicate/unordered path")
        previous = name
        path = name.decode("utf-8")
        path_name(path)
        parts = path.split("/")
        for i in range(1, len(parts) + 1):
            prefix = "/".join(parts[:i])
            need(aliases.setdefault(prefix.casefold(), prefix) == prefix, "case-aliased path")
        need(path in files and files[path]["mode"] == "100644", "unexpected path/mode")
        need(raw[offset + 24 : offset + 28] == struct.pack(">I", 0o100644), "index mode")
        blob = raw[offset + 40 : offset + 60].hex()
        need(blob == files[path]["blob"], "index blob")
        boundary = offset + ((end - offset + 1 + 7) // 8) * 8
        need(boundary <= len(raw) - 20 and not any(raw[end:boundary]), "NUL padding")
        entries.append(Entry(path, blob, offset, boundary))
        offset = boundary
    extension = raw[offset:-20]
    if extension:
        need(len(extension) >= 8 and extension[:4] == b"TREE", "unknown index extension")
        size = int.from_bytes(extension[4:8], "big")
        need(size == len(extension) - 8, "extension length/trailing garbage")
        validate_tree(extension[8:], computed)
    return entries, extension


def classify(before: bytes, after: bytes, files: dict[str, Any], count: int) -> dict[str, Any]:
    entries, extension = parse_index(before, files, count)
    other, next_extension = parse_index(after, files, count)
    need(entries == other and extension == next_extension, "entry boundaries/TREE changed")
    mask = bytearray(len(before))
    changes = []
    for entry in entries:
        for start, end, field in STAT_FIELDS:
            a, b = entry.offset + start, entry.offset + end
            mask[a:b] = b"\1" * (b - a)
            if before[a:b] != after[a:b]:
                changes.append(
                    {
                        "path": entry.path,
                        "field": field,
                        "offset": a,
                        "end": b,
                        "before": before[a:b].hex(),
                        "after": after[a:b].hex(),
                    }
                )
    need(len(before) == len(after), "index length changed")
    need(
        all(
            a == b or mask[i]
            for i, (a, b) in enumerate(zip(before[:-20], after[:-20], strict=True))
        ),
        "non-stat index byte changed",
    )
    return {
        "i0": sha(before),
        "i1": sha(after),
        "noop": before == after,
        "changes": changes,
        "tree": trees(files)[""][2],
        "extension": sha(extension),
    }


def git_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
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
    return env


def git(root: Path, *args: str) -> bytes:
    binary = shutil.which("git")
    need(binary, "Git binary unavailable")
    result = subprocess.run(
        [
            str(binary),
            "--no-pager",
            "-c",
            "protocol.allow=never",
            "-c",
            "core.fsmonitor=false",
            "-C",
            str(root),
            *args,
        ],
        env=git_env(),
        capture_output=True,
        timeout=120,
        check=False,
    )
    need(result.returncode == 0, f"Git {args[0]} failed: {result.returncode}")
    return result.stdout


def disk_inventory(root: Path) -> dict[str, Any]:
    no_links(root)
    result = {}
    aliases: set[str] = set()
    for folder, dirs, names in os.walk(root, followlinks=False):
        for name in dirs + names:
            no_links(Path(folder) / name)
        for name in names:
            file = Path(folder) / name
            need(file.stat().st_nlink == 1, "hardlinked input rejected")
            relative = file.relative_to(root).as_posix()
            need(relative.casefold() not in aliases, "case-aliased filesystem inventory")
            aliases.add(relative.casefold())
            raw = read(file)
            result[relative] = {
                "sha256": sha(raw),
                "size": len(raw),
                "mode": stat.S_IMODE(file.stat().st_mode),
            }
    return result


def source_snapshot(root: Path) -> dict[str, Any]:
    """Read-only preservation baseline, including raw .git/index and all overlays."""
    names = git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    files = {}
    for name in sorted(set(names.rstrip(b"\0").split(b"\0")) - {b""}):
        relative = name.decode("utf-8")
        path_name(relative)
        raw = read(root / relative)
        files[relative] = {"sha256": sha(raw), "size": len(raw)}
    return {
        "root": str(root),
        "head": git(root, "rev-parse", "HEAD").decode().strip(),
        "branch": git(root, "symbolic-ref", "HEAD").decode().strip(),
        "index": sha(read(root / ".git/index")),
        "entries": sha(git(root, "ls-files", "--stage", "-z")),
        "patch": sha(
            git(
                root,
                "diff",
                "--cached",
                "--binary",
                "--full-index",
                "--no-ext-diff",
                "--no-textconv",
            )
        ),
        "files": files,
        "git_metadata": disk_inventory(root / ".git"),
    }


def environment(root: Path) -> dict[str, Any]:
    prefix = os.environ.get("PYTHONPYCACHEPREFIX", "")
    need(
        prefix
        and sys.pycache_prefix == prefix
        and sys.dont_write_bytecode
        and os.environ.get("PYTHONDONTWRITEBYTECODE") == "1",
        "startup bytecode isolation required",
    )
    cache = Path(prefix)
    no_links(cache)
    need(
        cache.is_dir() and not any(cache.iterdir()) and not cache.is_relative_to(root),
        "empty external bytecode prefix required",
    )
    pythonpath = os.environ.get("PYTHONPATH", "").split(os.pathsep)
    need(
        pythonpath and Path(pythonpath[0]).absolute() == root / "src",
        "candidate src first required",
    )
    safe = (
        "PATH",
        "PYTHONPATH",
        "PYTHONPYCACHEPREFIX",
        "PYTHONDONTWRITEBYTECODE",
        "TEMP",
        "TMP",
        "TMPDIR",
        "UV_CACHE_DIR",
        "RUFF_CACHE_DIR",
        "MYPY_CACHE_DIR",
        "PSModulePath",
        "APP_ENV",
        "AI_LIFECYCLE_TEST_DATABASE_TARGET",
    )
    for name in ("TEMP", "TMP", "TMPDIR", "UV_CACHE_DIR", "RUFF_CACHE_DIR", "MYPY_CACHE_DIR"):
        value = os.environ.get(name)
        if value:
            path = Path(value).absolute()
            no_links(path)
            need(not path.is_relative_to(root), "scratch/cache must be external")
    # Other environment values (possibly secrets) are bound without disclosure.
    return {
        "safe": {k: os.environ[k] for k in safe if k in os.environ},
        "all_sha256": sha(encoded(dict(os.environ))),
    }


def tool_inventory() -> dict[str, Any]:
    for pinned_path, expected in PINS.items():
        need(sha(read(Path(pinned_path))) == expected, "pinned tool/import mismatch")
    binary = shutil.which("git")
    need(binary, "Git binary unavailable")
    paths = {
        Path(__file__).absolute(),
        HELPER,
        TRANSPORT,
        Path(sys.executable).absolute(),
        Path(str(binary)).absolute(),
    }
    # Bind loaded standard-library sources/extensions and runtime binaries.
    # Each isolated helper also reports every loaded runtime file, checked below
    # and retained in the chain, including modules absent from this process.
    runtime = Path(sys.base_prefix).absolute()
    git_home = Path(str(binary)).absolute().parent.parent
    for module in tuple(sys.modules.values()):
        filename = getattr(module, "__file__", None)
        if filename:
            path = Path(filename).absolute()
            if path.is_relative_to(runtime) and "site-packages" not in path.parts:
                paths.add(path)
    dlls = git_home / "mingw64/bin"
    if dlls.is_dir():
        paths.update(dlls.glob("*.dll"))
    # These commands are Git builtins, executed by this binary. Uninvoked Git
    # subprograms (many hardlink aliases of git.exe on Windows) are not runtimes
    # of the prime/preflight. Arbitrary run executables are pinned separately.
    for executable in (git_home / "mingw64/bin/git.exe", git_home / "bin/git.exe"):
        if executable.is_file():
            paths.add(executable)
    for path in runtime.iterdir():
        if path.suffix.lower() in {".exe", ".dll", ".zip"}:
            paths.add(path)
    return {str(path): sha(read(path)) for path in sorted(paths)}


BOOTSTRAP = r"""
import hashlib, sys, types
from pathlib import Path
helper, transport, h0, h1 = sys.argv[1:5]
loaded = []
inputs = [('check_git_whitespace', transport, h1), ('admission_helper', helper, h0)]
for name, path, expected in inputs:
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('pinned tool/import mismatch')
    module = types.ModuleType(name)
    module.__file__ = path
    sys.modules[name] = module
    exec(compile(raw, path, 'exec'), module.__dict__)
    loaded.append((path, raw))
sys.argv = [helper] + sys.argv[5:]
code = sys.modules['admission_helper'].main()
runtime = {}
for module in tuple(sys.modules.values()):
    filename = getattr(module, '__file__', None)
    if filename:
        path = Path(filename).absolute()
        runtime[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
report = sys.argv[sys.argv.index('--report') + 1] + '.runtime.json'
with open(report, 'x', encoding='ascii') as stream:
    stream.write(sys.modules['json'].dumps(runtime, sort_keys=True, indent=2) + '\n')
for path, raw in loaded:
    if Path(path).read_bytes() != raw:
        raise ValueError('concurrent tool/import change')
raise SystemExit(code)
"""


def native(
    argv: list[str], cwd: Path, output: Path, name: str, env: dict[str, str] | None = None
) -> dict[str, Any]:
    """Retain native output/exit separately; exceptions are explicit failures."""
    executable = shutil.which(argv[0])
    need(executable, "native executable unavailable")
    argv = [str(Path(str(executable)).absolute()), *argv[1:]]
    record: dict[str, Any] = {
        "argv": argv,
        "cwd": str(cwd),
        "started": datetime.now(UTC).isoformat(),
        "binary_sha256": sha(read(Path(argv[0]))),
        "exit_code": 2,
        "environment_sha256": sha(encoded(dict(os.environ) if env is None else env)),
    }
    try:
        response = subprocess.run(
            argv, cwd=cwd, env=env, capture_output=True, timeout=3600, check=False
        )
        stdout, stderr = response.stdout, response.stderr
        record["exit_code"] = response.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        stdout, stderr = b"", str(exc).encode("utf-8")
        record["exception"] = type(exc).__name__
    save(output / (name + ".stdout"), stdout)
    save(output / (name + ".stderr"), stderr)
    record.update(
        finished=datetime.now(UTC).isoformat(), stdout_sha256=sha(stdout), stderr_sha256=sha(stderr)
    )
    need(sha(read(Path(argv[0]))) == record["binary_sha256"], "native executable changed")
    save(output / (name + ".json"), encoded(record))
    return record


def helper_check(
    root: Path,
    manifest: Path,
    digest: str,
    output: Path,
    name: str,
    expected_runtime: dict[str, Any] | None = None,
) -> None:
    for filename, expected in PINS.items():
        need(sha(read(Path(filename))) == expected, "pinned tool/import mismatch")
    command = [
        sys.executable,
        "-I",
        "-S",
        "-B",
        "-X",
        "pycache_prefix=" + str(sys.pycache_prefix),
        "-c",
        BOOTSTRAP,
        str(HELPER),
        str(TRANSPORT),
        PINS[str(HELPER)],
        PINS[str(TRANSPORT)],
        "preflight",
        "--root",
        str(root),
        "--manifest",
        str(manifest),
        "--manifest-sha256",
        digest,
        "--report",
        str(output / (name + "-report.json")),
    ]
    result = native(command, root, output, name)
    need(result["exit_code"] == 0, "unchanged helper preflight failed")
    report = decode(read(output / (name + "-report.json")))
    need(
        report.get("exit_code") == 0 and report.get("status") == "PASS", "incomplete helper result"
    )
    runtime = decode(read(output / (name + "-report.json.runtime.json")))
    for filename, digest in runtime.items():
        if expected_runtime is not None:
            need(
                expected_runtime.get(filename) == digest, "helper runtime differs from frozen chain"
            )
        need(sha(read(Path(filename))) == digest, "executed helper runtime changed")


def isolation(root: Path, source: Path, manifest: Path, output: Path) -> None:
    for path in (root, source, manifest, output):
        no_links(path)
        need(path == path.resolve(), "noncanonical path/alias rejected")
    need(
        root != source and not root.is_relative_to(source) and not source.is_relative_to(root),
        "canonical/overlapping candidate rejected",
    )
    need(
        root.name == "repo" and manifest == root.parent / "manifest.json",
        "owned materializer envelope required",
    )
    need((root / ".git").is_dir(), "independent repository required")
    for name in (
        "commondir",
        "objects/info/alternates",
        "objects/info/http-alternates",
        "index.lock",
    ):
        need(not (root / ".git" / name).exists(), "linked/shared/busy Git repository rejected")
    for name in ("hooks", "info/grafts", "info/attributes", "shallow", "refs/replace"):
        path = root / ".git" / name
        need(
            not path.exists() or (path.is_dir() and not any(path.iterdir())),
            "unsupported hook/attribute/history input",
        )
    need(
        not output.is_relative_to(root) and not output.is_relative_to(source),
        "external output required",
    )
    need(not output.exists(), "output reuse rejected")
    need(
        git(root, "rev-parse", "--show-object-format").strip() == b"sha1",
        "SHA-1 repository required",
    )
    config = git(root, "config", "--local", "--null", "--no-includes", "--list")
    allowed = {
        b"core.repositoryformatversion": b"0",
        b"core.filemode": None,
        b"core.bare": b"false",
        b"core.logallrefupdates": b"true",
        b"core.symlinks": b"false",
        b"core.ignorecase": b"true",
    }
    for row in config.rstrip(b"\0").split(b"\0"):
        key, sep, value = row.partition(b"\n")
        need(
            sep and key in allowed and (allowed[key] is None or allowed[key] == value),
            "unsupported effective candidate configuration",
        )
    need(not (root / ".git/a3-stat-prime.claim").exists(), "repeated/failed prime rejected")


def manifest_contract(seed: dict[str, Any], source: dict[str, Any], policy: Policy) -> None:
    need(source["branch"] == "refs/heads/main", "canonical branch changed")
    need(
        seed["head"] == source["head"] == policy.head and seed["tree"] == policy.tree,
        "frozen HEAD/tree",
    )
    need(
        source["index"] == policy.source_index and source["entries"] == policy.entries,
        "frozen source index",
    )
    need(
        seed["source"]["index_sha256"] == source["index"]
        and seed["source"]["index_entries_sha256"] == source["entries"],
        "M0 source binding",
    )
    need(seed["tool_sha256"] == PINS[str(HELPER)], "M0 materializer pin")
    need(
        seed["candidate_entries_sha256"] == policy.entries and len(seed["files"]) == policy.count,
        "frozen files/logical entries",
    )
    need(trees(seed["files"])[""][2] == policy.tree, "independently computed tree")


def prime(
    root: Path, manifest: Path, h0: str, baseline: Path, output: Path, policy: Policy = FROZEN
) -> dict[str, Any]:
    raw0, baseline_raw = read(manifest), read(baseline)
    need(sha(raw0) == h0, "wrong H0")
    seed, source = decode(raw0), decode(baseline_raw)
    canonical = Path(source["root"])
    isolation(root, canonical, manifest, output)
    need(source_snapshot(canonical) == source, "canonical preservation baseline mismatch")
    manifest_contract(seed, source, policy)
    need(
        len(
            git(
                root,
                "diff-tree",
                "--no-commit-id",
                "--name-only",
                "-r",
                "-z",
                policy.head,
                policy.tree,
            )
            .rstrip(b"\0")
            .split(b"\0")
        )
        == policy.delta_count,
        "frozen delta count",
    )
    env, tools = environment(root), tool_inventory()
    prep_raw = read(root.parent / "preparation.json")
    preparation = decode(prep_raw)
    need(
        preparation.get("exit_code") == 0 and preparation.get("manifest_sha256") == h0,
        "successful fresh materializer evidence required",
    )
    output.mkdir()
    try:
        save(output / "M0.json", raw0)
        save(output / "source-baseline.json", baseline_raw)
        save(output / "preparation.json", prep_raw)
        helper_check(root, manifest, h0, output, "seed-preflight")
        i0 = read(root / ".git/index")
        stat0 = (root / ".git/index").stat()
        parse_index(i0, seed["files"], policy.count)
        save(output / "I0.bin", i0)
        entries = git(root, "ls-files", "--stage", "-z")
        save(output / "entries0.bin", entries)
        before = disk_inventory(root)
        save(output / "before.json", encoded(before))
        # Exclusive claim is never removed, including on a failed attempt.
        save(root / ".git/a3-stat-prime.claim", encoded({"output": str(output), "h0": h0}))
        binary = str(shutil.which("git"))
        command = [
            binary,
            "--no-pager",
            "-c",
            "protocol.allow=never",
            "-c",
            "core.fsmonitor=false",
            "-C",
            str(root),
            "update-index",
            "--refresh",
        ]
        result = native(command, root, output, "prime", git_env())
        i1 = read(root / ".git/index")
        stat1 = (root / ".git/index").stat()
        save(output / "I1.bin", i1)
        save(
            output / "pair.json",
            encoded(
                {
                    "I0": {
                        "sha256": sha(i0),
                        "size": len(i0),
                        "mtime_ns": stat0.st_mtime_ns,
                        "ctime_ns": stat0.st_ctime_ns,
                    },
                    "I1": {
                        "sha256": sha(i1),
                        "size": len(i1),
                        "mtime_ns": stat1.st_mtime_ns,
                        "ctime_ns": stat1.st_ctime_ns,
                    },
                }
            ),
        )
        save(output / "entries1.bin", git(root, "ls-files", "--stage", "-z"))
        need(result["exit_code"] == 0, "native prime failed; no retry")
        proof = classify(i0, i1, seed["files"], policy.count)
        need(read(output / "entries1.bin") == entries, "logical entries changed")
        save(output / "proof.json", encoded(proof))
        after = disk_inventory(root)
        reduced = {
            k: v for k, v in after.items() if k not in {".git/index", ".git/a3-stat-prime.claim"}
        }
        need(
            reduced == {k: v for k, v in before.items() if k != ".git/index"},
            "non-index candidate drift",
        )
        derived = dict(seed, candidate_index_sha256=sha(i1))
        save(output / "M1.json", encoded(derived))
        h1 = sha(read(output / "M1.json"))
        helper_check(root, output / "M1.json", h1, output, "admitted-preflight")
        need(source_snapshot(canonical) == source, "canonical changed during prime")
        need(
            environment(root) == env and tool_inventory() == tools, "runtime/tool/environment drift"
        )
        need(
            read(manifest) == raw0
            and read(baseline) == baseline_raw
            and read(root.parent / "preparation.json") == prep_raw,
            "proof input changed",
        )
        need(disk_inventory(root) == after, "concurrent candidate drift")
        artifacts = {p.name: sha(read(p)) for p in output.iterdir()}
        chain = {
            "schema": 1,
            "admission": str(output),
            "root": str(root),
            "seed_manifest": str(manifest),
            "h0": h0,
            "h1": h1,
            "source": source,
            "candidate": after,
            "environment": env,
            "tools": tools,
            "policy": policy.__dict__,
            "artifacts": artifacts,
            "created_at": datetime.now(UTC).isoformat(),
        }
        save(output / "chain.json", encoded(chain))
        hchain = sha(read(output / "chain.json"))
        save(output / "chain.sha256", (hchain + "\n").encode())
        return {"status": "PASS", "exit_code": 0, "chain_sha256": hchain, "manifest_sha256": h1}
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        save(output / "FAILED.json", encoded({"status": "FAIL", "error": str(exc)}))
        raise


def verify(admission: Path, hchain: str, policy: Policy = FROZEN) -> dict[str, Any]:
    raw = read(admission / "chain.json")
    need(sha(raw) == hchain, "wrong Hchain")
    chain = decode(raw)
    need(admission == Path(chain["admission"]), "admission directory identity changed")
    need(chain["schema"] == 1 and chain["policy"] == policy.__dict__, "chain identity/policy")
    need(not (admission / "FAILED.json").exists(), "failed admission")
    for name, digest in chain["artifacts"].items():
        need(
            Path(name).name == name and sha(read(admission / name)) == digest,
            "missing/tampered proof artifact",
        )
    required = {
        "M0.json",
        "M1.json",
        "I0.bin",
        "I1.bin",
        "pair.json",
        "proof.json",
        "source-baseline.json",
        "preparation.json",
        "before.json",
        "entries0.bin",
        "entries1.bin",
    }
    for prefix in ("seed-preflight", "prime", "admitted-preflight"):
        required.update({prefix + ".json", prefix + ".stdout", prefix + ".stderr"})
        record = decode(read(admission / (prefix + ".json")))
        need(
            record.get("exit_code") == 0
            and record.get("finished")
            and record.get("started")
            and record.get("argv")
            and record.get("binary_sha256"),
            "incomplete command result",
        )
        for stream in ("stdout", "stderr"):
            need(
                sha(read(admission / (prefix + "." + stream))) == record[stream + "_sha256"],
                "command log mismatch",
            )
    required.update(
        {
            "seed-preflight-report.json",
            "admitted-preflight-report.json",
            "seed-preflight-report.json.runtime.json",
            "admitted-preflight-report.json.runtime.json",
        }
    )
    observed_tools = tool_inventory()
    expected_runtime = dict(chain["tools"])
    for prefix in ("seed-preflight", "admitted-preflight"):
        runtime = decode(read(admission / (prefix + "-report.json.runtime.json")))
        for filename, digest in runtime.items():
            need(
                expected_runtime.setdefault(filename, digest) == digest,
                "conflicting helper runtime pins",
            )
            if filename not in observed_tools:
                observed_tools[filename] = sha(read(Path(filename)))
    need(observed_tools == expected_runtime, "tool/runtime import pin changed")
    need(required <= set(chain["artifacts"]), "incomplete proof chain")
    chain["executed_runtime"] = expected_runtime
    root = Path(chain["root"])
    need(environment(root) == chain["environment"], "environment changed")
    need(
        source_snapshot(Path(chain["source"]["root"])) == chain["source"],
        "canonical preservation failed",
    )
    need(
        decode(read(admission / "source-baseline.json")) == chain["source"], "source proof binding"
    )
    need(disk_inventory(root) == chain["candidate"], "post-M1 candidate/index/runtime drift")
    raw0, raw1 = read(admission / "M0.json"), read(admission / "M1.json")
    need(sha(raw0) == chain["h0"] and sha(raw1) == chain["h1"], "wrong H0/H1")
    need(read(Path(chain["seed_manifest"])) == raw0, "original M0 changed")
    seed, derived = decode(raw0), decode(raw1)
    manifest_contract(seed, chain["source"], policy)
    i0, i1 = read(admission / "I0.bin"), read(admission / "I1.bin")
    need(
        derived == dict(seed, candidate_index_sha256=sha(i1)),
        "M1 changed more than raw index field",
    )
    need(seed["candidate_index_sha256"] == sha(i0), "I0 binding")
    pair = decode(read(admission / "pair.json"))
    for name, contents in (("I0", i0), ("I1", i1)):
        need(
            pair[name]["sha256"] == sha(contents)
            and pair[name]["size"] == len(contents)
            and isinstance(pair[name]["mtime_ns"], int)
            and isinstance(pair[name]["ctime_ns"], int),
            "incomplete raw-pair timestamp/checksum evidence",
        )
    need(
        classify(i0, i1, seed["files"], policy.count) == decode(read(admission / "proof.json")),
        "delta proof mismatch",
    )
    need(read(root / ".git/index") == i1, "strict I1 equality")
    need(
        read(admission / "entries0.bin")
        == read(admission / "entries1.bin")
        == git(root, "ls-files", "--stage", "-z"),
        "raw logical entries drift",
    )
    need(read(admission / "chain.json") == raw, "chain changed during guard")
    for name, digest in chain["artifacts"].items():
        need(sha(read(admission / name)) == digest, "concurrent proof artifact change")
    return chain


def previous_runs(admission: Path) -> None:
    runs = admission / "runs"
    if runs.exists():
        no_links(runs)
        hchain = sha(read(admission / "chain.json"))
        for folder in runs.iterdir():
            record = decode(read(folder / "result.json"))
            need(
                record.get("exit_code") == 0
                and record.get("post_guard") == 0
                and record.get("pre_guard") == 0
                and record.get("native_exit") == 0,
                "previous failed/incomplete command blocks dispatch",
            )
            need(
                record.get("chain_sha256") == hchain and record.get("name") == folder.name,
                "previous command chain/name mismatch",
            )
            required = {"native.json", "native.stdout", "native.stderr"}
            for prefix in ("preflight", "postflight"):
                required.update(
                    {
                        prefix + suffix
                        for suffix in (
                            ".json",
                            ".stdout",
                            ".stderr",
                            "-report.json",
                            "-report.json.runtime.json",
                        )
                    }
                )
            need(required <= set(record["artifacts"]), "incomplete previous command proof")
            for name, digest in record["artifacts"].items():
                need(
                    Path(name).name == name and sha(read(folder / name)) == digest,
                    "run evidence changed",
                )
            for prefix in ("native", "preflight", "postflight"):
                command = decode(read(folder / (prefix + ".json")))
                need(
                    command.get("exit_code") == 0
                    and command.get("argv")
                    and command.get("cwd")
                    and command.get("started")
                    and command.get("finished")
                    and command.get("binary_sha256")
                    and command.get("environment_sha256"),
                    "incomplete previous native result",
                )
                for stream in ("stdout", "stderr"):
                    need(
                        command.get(stream + "_sha256")
                        == sha(read(folder / (prefix + "." + stream))),
                        "previous native log binding mismatch",
                    )
            for prefix in ("preflight", "postflight"):
                report = decode(read(folder / (prefix + "-report.json")))
                need(
                    report.get("exit_code") == 0 and report.get("status") == "PASS",
                    "incomplete previous helper result",
                )


def guard(admission: Path, hchain: str, report: Path, policy: Policy = FROZEN) -> dict[str, Any]:
    no_links(report)
    need(report == report.resolve(), "noncanonical report path rejected")
    need(not report.exists(), "report reuse")
    chain = verify(admission, hchain, policy)
    previous_runs(admission)
    root = Path(chain["root"])
    need(
        not report.is_relative_to(root)
        and not report.is_relative_to(Path(chain["source"]["root"])),
        "external guard report required",
    )
    # Helper artifacts live in a new sibling directory; no repair or refresh.
    output = report.with_name(report.name + ".proof")
    output.mkdir()
    helper_check(
        root, admission / "M1.json", chain["h1"], output, "preflight", chain["executed_runtime"]
    )
    result = {"status": "PASS", "exit_code": 0, "chain_sha256": hchain}
    save(report, encoded(result))
    return result


def run(
    admission: Path, hchain: str, name: str, argv: list[str], policy: Policy = FROZEN
) -> dict[str, Any]:
    need(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name), "unsafe command name")
    raw_chain = read(admission / "chain.json")
    need(sha(raw_chain) == hchain, "wrong Hchain")
    chain = decode(raw_chain)
    need(admission == Path(chain["admission"]), "admission directory identity changed")
    root, source = Path(chain["root"]), Path(chain["source"]["root"])
    no_links(admission)
    need(
        not admission.is_relative_to(root) and not admission.is_relative_to(source),
        "external admission output required",
    )
    previous_runs(admission)
    runs = admission / "runs"
    runs.mkdir(exist_ok=True)
    output = runs / name
    output.mkdir()  # No overwrite or retry, including failed pre-guards.
    result: dict[str, Any] = {"exit_code": 2, "pre_guard": 2, "native_exit": None, "post_guard": 2}
    result.update(chain_sha256=hchain, name=name)
    try:
        checked = verify(admission, hchain, policy)
        helper_check(
            root,
            admission / "M1.json",
            chain["h1"],
            output,
            "preflight",
            checked["executed_runtime"],
        )
        result["pre_guard"] = 0
        need(bool(argv), "native argv required")
        command = native(argv, root, output, "native")
        result["native_exit"] = command["exit_code"]
        try:
            checked = verify(admission, hchain, policy)
            helper_check(
                root,
                admission / "M1.json",
                chain["h1"],
                output,
                "postflight",
                checked["executed_runtime"],
            )
            result["post_guard"] = 0
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            result["post_error"] = str(exc)
        result["exit_code"] = command["exit_code"] or result["post_guard"]
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        result["error"] = str(exc)
    result["artifacts"] = {p.name: sha(read(p)) for p in output.iterdir()}
    save(output / "result.json", encoded(result))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    p = commands.add_parser("prime")
    for name in ("root", "seed-manifest", "source-baseline", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--seed-sha256", required=True)
    for name in ("guard", "run"):
        p = commands.add_parser(name)
        p.add_argument("--admission", type=Path, required=True)
        p.add_argument("--chain-sha256", required=True)
        if name == "guard":
            p.add_argument("--report", type=Path, required=True)
        else:
            p.add_argument("--name", required=True)
            p.add_argument("argv", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        if args.operation == "prime":
            result = prime(
                args.root, args.seed_manifest, args.seed_sha256, args.source_baseline, args.output
            )
        elif args.operation == "guard":
            result = guard(args.admission, args.chain_sha256, args.report)
        else:
            result = run(
                args.admission,
                args.chain_sha256,
                args.name,
                args.argv[1:] if args.argv[:1] == ["--"] else args.argv,
            )
        print(json.dumps(result, ensure_ascii=True))
        return int(result["exit_code"])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "FAIL", "exit_code": 2, "error": str(exc)}, ensure_ascii=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
