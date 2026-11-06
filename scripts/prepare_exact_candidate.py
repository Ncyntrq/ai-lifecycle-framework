"""Materialize the index into a NEW disposable repository; validate raw bytes.

No checkout, source-index writes, shared object store, filters or network. The
output envelope retains manifests/reports outside repo/ even on failure.
"""

from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from check_git_whitespace import (
    MAX_ARCHIVE_BYTES,
    Candidate,
    DiffEnvironment,
    GateError,
    Git,
    Integrity,
    digest,
    ordinary_bytes,
    print_safe,
    safe_path,
    selected_tree,
)

# These are non-source inputs, not Git-ignore based exclusions. A venv is a
# separately provisioned/trusted dependency runtime, never copied by preparation.
ROOT_RUNTIME = {".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def save(path: Path, data: dict) -> None:
    with path.open("x", encoding="ascii", newline="\n") as stream:
        stream.write(json.dumps(data, ensure_ascii=True, indent=2, sort_keys=True) + "\n")


def conversion_policy(git: Git) -> dict:
    """Record only conversion keys/origins; never dump arbitrary config secrets."""
    result = {}
    for key in ("core.autocrlf", "core.eol", "core.attributesfile"):
        # Ambient discovery is read-only, no includes/commands/filters executed.
        response = subprocess.run(
            [
                "git",
                "-C",
                str(git.root),
                "config",
                "--no-includes",
                "--show-origin",
                "--get-all",
                key,
            ],
            capture_output=True,
            check=False,
            timeout=30,
            env={
                k: v
                for k, v in os.environ.items()
                if not k.startswith("GIT_") or k in {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM"}
            }
            | {"GIT_OPTIONAL_LOCKS": "0"},
        )
        if response.returncode not in {0, 1}:
            raise GateError("cannot read conversion policy origins")
        result[key] = response.stdout.decode("utf-8", errors="backslashreplace").splitlines()
    return result


def inventory(candidate: Candidate) -> dict:
    return {
        path: {
            "mode": candidate.modes[path],
            "blob": oid,
            "sha256": digest(candidate.required(path)),
            "size": len(candidate.required(path)),
        }
        for path, oid in sorted(candidate.entries.items())
    }


def filesystem_inventory(root: Path) -> tuple[set[str], list[str]]:
    sources: set[str] = set()
    runtime = []
    for folder, dirs, files in os.walk(root, followlinks=False):
        parent = Path(folder)
        for name in list(dirs):
            path = parent / name
            relative = path.relative_to(root).as_posix()
            if path.is_symlink() or path.is_junction():
                raise GateError("linked directory is not an exact candidate input: " + relative)
            if parent == root and name == ".git":
                dirs.remove(name)
            elif (parent == root and name in ROOT_RUNTIME) or name == "__pycache__":
                runtime.append(relative)
                dirs.remove(name)
        for name in files:
            path = parent / name
            relative = path.relative_to(root).as_posix()
            safe_path(root, relative)
            if not stat.S_ISREG(path.stat().st_mode):
                raise GateError("unsupported filesystem input: " + relative)
            sources.add(relative)
    return sources, sorted(runtime)


def inspect_bytes(root: Path, expected: dict) -> dict:
    actual, runtime = filesystem_inventory(root)
    result: dict[str, Any] = {
        "missing": sorted(set(expected) - actual),
        "extra": sorted(actual - set(expected)),
        "mismatches": [],
        "files": {},
        "non_source_runtime": runtime,
        "mode_validation": "index modes; POSIX executable bits when available",
    }
    for path in sorted(set(expected) & actual):
        file = safe_path(root, path)
        raw = ordinary_bytes(file, MAX_ARCHIVE_BYTES)
        item = {"sha256": digest(raw), "size": len(raw)}
        result["files"][path] = item
        if item != {k: expected[path][k] for k in ("sha256", "size")}:
            result["mismatches"].append(path)
        if os.name != "nt":
            mode = "100755" if file.stat().st_mode & 0o111 else "100644"
            if mode != expected[path]["mode"]:
                result["mismatches"].append(path + " (mode)")
    return result


def require_exact(observed: dict) -> None:
    if observed["missing"] or observed["extra"] or observed["mismatches"]:
        raise GateError("exact byte inventory rejected; see missing/extra/mismatches")


def bytecode_policy(root: Path) -> dict:
    """Require the runner's fresh cache namespace, active since Python startup.

    -B alone prevents writes, not reads. All Python children must inherit an
    empty external prefix as well, so neither adjacent nor ambient caches run.
    This checks effective interpreter state, not just an environment assertion.
    """
    prefix = os.environ.get("PYTHONPYCACHEPREFIX")
    if (
        not prefix
        or sys.pycache_prefix != prefix
        or not sys.dont_write_bytecode
        or os.environ.get("PYTHONDONTWRITEBYTECODE") != "1"
    ):
        raise GateError("exact execution requires isolated bytecode prefix and disabled writes")
    path = Path(prefix)
    if not path.is_absolute() or not path.is_dir() or path.resolve().is_relative_to(root.resolve()):
        raise GateError("bytecode prefix must be an existing external directory")
    if any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise GateError("linked bytecode prefix is unsupported")
    if any(path.iterdir()):
        raise GateError("bytecode prefix must remain empty")
    return {"prefix": prefix, "writes_disabled": True, "empty": True}


def prepare(source: Path, destination: Path) -> dict:
    source = source.resolve()
    destination = destination.absolute()
    # Refuse any existing destination, even an empty directory or dangling link.
    if destination.exists() or destination.is_symlink() or destination.is_junction():
        raise GateError("destination already exists; use a new task-owned directory")
    if destination.resolve().is_relative_to(source):
        raise GateError("destination must be outside the source repository")
    for parent in destination.parents:
        if parent.is_symlink() or parent.is_junction():
            raise GateError("linked destination ancestry is unsupported")
    destination.mkdir()  # Parent must already exist. Never remove a failure artifact.
    report: dict[str, Any] = {"status": "FAIL", "exit_code": 2, "errors": []}
    try:
        c = Candidate(source, "cached")
        environment = DiffEnvironment(c.git)
        ambient = conversion_policy(c.git)
        report["source"] = c.fingerprints()
        files = inventory(c)
        report["selected_files"] = files
        # Runtime exclusions cannot hide any selected source.
        if any(p.split("/")[0] in ROOT_RUNTIME or "__pycache__" in p.split("/") for p in files):
            raise GateError("selected source overlaps non-source runtime directories")
        integrity = Integrity(c)
        integrity.validate()
        root = destination / "repo"
        root.mkdir()
        target = Git(root)
        object_format = c.git.read("rev-parse", "--show-object-format").decode().strip()
        target.read("init", "--template=", "--object-format=" + object_format)
        with selected_tree(c) as tree:
            # Transfer all selected blobs and HEAD ancestry, including historical
            # binding proof. No clone, shared alternates, remote or source writes.
            pack = c.git.read(
                "pack-objects", "--stdout", "--revs", data=f"{c.head}\n{tree}\n".encode()
            )
            patch_sha256 = digest(
                c.git.read(
                    "diff",
                    "--no-ext-diff",
                    "--no-textconv",
                    "--binary",
                    "--full-index",
                    "--no-renames",
                    c.head,
                    tree,
                )
            )
            target.read("index-pack", "--stdin", data=pack)
            target.read("update-ref", "HEAD", c.head)
            target.read("read-tree", tree)
        for path, entry in files.items():
            file = safe_path(root, path)
            file.parent.mkdir(parents=True, exist_ok=True)
            with file.open("xb") as stream:
                stream.write(c.required(path))
            if os.name != "nt":
                file.chmod(0o755 if entry["mode"] == "100755" else 0o644)
        # Validate materialized bytes/bindings, not a Git-clean checkout assertion.
        report["byte_inventory"] = inspect_bytes(root, files)
        require_exact(report["byte_inventory"])
        target_candidate = Candidate(root, "cached")
        if inventory(target_candidate) != files:
            raise GateError("destination index differs from selected source objects")
        target_integrity = Integrity(Candidate(root, "worktree"))
        target_integrity.validate()
        target_integrity.candidate.recheck()
        target_candidate.recheck()
        c.recheck()
        environment.recheck()
        if conversion_policy(c.git) != ambient:
            raise GateError("concurrent ambient conversion configuration drift")
        manifest = {
            "schema_version": 1,
            "created_at": datetime.now(UTC).isoformat(),
            "root": str(root),
            "head": c.head,
            "tree": tree,
            "selected_object_patch_sha256": patch_sha256,
            "source": c.fingerprints(),
            "source_environment": environment.snapshot,
            "ambient_conversion_origins": ambient,
            "candidate_environment": DiffEnvironment(target).snapshot,
            "candidate_index_sha256": digest(target_candidate.index_raw),
            "candidate_entries_sha256": digest(target_candidate.entries_raw),
            "files": files,
            "runtime_policy": sorted(ROOT_RUNTIME) + ["**/__pycache__"],
            "tool_sha256": digest(Path(__file__).read_bytes()),
        }
        save(destination / "manifest.json", manifest)
        report.update(
            status="PASS",
            exit_code=0,
            manifest_sha256=digest((destination / "manifest.json").read_bytes()),
        )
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
    save(destination / "preparation.json", report)
    return report


def preflight(root: Path, manifest_path: Path, manifest_sha256: str) -> dict:
    report: dict[str, Any] = {"status": "FAIL", "exit_code": 2, "errors": []}
    try:
        report["bytecode_policy"] = bytecode_policy(root)
        raw = ordinary_bytes(manifest_path, MAX_ARCHIVE_BYTES)
        if digest(raw) != manifest_sha256:
            raise GateError("manifest checksum mismatch")
        manifest = json.loads(raw)
        if manifest["schema_version"] != 1 or Path(manifest["root"]).resolve() != root.resolve():
            raise GateError("manifest identity/root mismatch")
        c = Candidate(root, "cached")
        environment = DiffEnvironment(c.git)
        # Runtime caches can add consulted attribute paths. Inspect/recheck the
        # complete CURRENT environment (which rejects actual attributes), while
        # comparing the fixed configuration/policy independently of path growth.
        fixed_environment = {
            key: value for key, value in environment.snapshot.items() if key != "attribute_paths"
        }
        expected_environment = {
            key: value
            for key, value in manifest["candidate_environment"].items()
            if key != "attribute_paths"
        }
        if (
            c.head != manifest["head"]
            or digest(c.index_raw) != manifest["candidate_index_sha256"]
            or digest(c.entries_raw) != manifest["candidate_entries_sha256"]
            or inventory(c) != manifest["files"]
            or fixed_environment != expected_environment
        ):
            raise GateError("candidate HEAD/index/objects/environment changed")
        report["byte_inventory"] = inspect_bytes(c.root, manifest["files"])
        require_exact(report["byte_inventory"])
        # Raw bytes have just been proved equal to the selected objects. Validate
        # those bindings without loading a separately trusted venv/cache as source.
        integrity = Integrity(c)
        integrity.validate()
        integrity.candidate.recheck()
        c.recheck()
        environment.recheck()
        if inspect_bytes(c.root, manifest["files"]) != report["byte_inventory"]:
            raise GateError("concurrent filesystem inventory drift")
        if ordinary_bytes(manifest_path, MAX_ARCHIVE_BYTES) != raw:
            raise GateError("concurrent manifest drift")
        if bytecode_policy(root) != report["bytecode_policy"]:
            raise GateError("concurrent bytecode policy drift")
        report.update(
            status="PASS",
            exit_code=0,
            manifest_sha256=manifest_sha256,
            head=c.head,
            tree=manifest["tree"],
            bindings=integrity.snapshots,
            execution_environment=environment.snapshot,
        )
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
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    creation = commands.add_parser("prepare")
    creation.add_argument("--source", type=Path, required=True)
    creation.add_argument("--destination", type=Path, required=True)
    check = commands.add_parser("preflight")
    check.add_argument("--root", type=Path, required=True)
    check.add_argument("--manifest", type=Path, required=True)
    check.add_argument("--manifest-sha256", required=True)
    check.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.operation == "prepare":
            report = prepare(args.source, args.destination)
        else:
            # Refuse overwrite before performing any validation.
            if args.report.exists():
                raise GateError("report already exists")
            report = preflight(args.root, args.manifest, args.manifest_sha256)
            save(args.report, report)
    except (OSError, ValueError) as exc:
        print_safe(str(exc))
        return 2
    print_safe(json.dumps(report, ensure_ascii=True, indent=2))
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
