"""One-shot authorized M2 retention build from the frozen selected Git blobs.

New implementation helper, never a historical evidence program. No replacement,
Git write, package overwrite, database or network operation is implemented here.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).absolute().parents[3]
BASE = ROOT / "docs/verification-evidence/GOV-EP-004"
SPEC = importlib.util.spec_from_file_location(
    "ep4", ROOT / "scripts/check_wp_pub_evidence_package.py"
)
assert SPEC is not None and SPEC.loader is not None
ep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ep)
PIN = ep.SOURCE_CANDIDATE["admitted_execution_raw_index_baseline"]
COMMANDS = []


def checkpoint(name: str) -> dict:
    result = {
        "name": name,
        "observed_at": dt.datetime.now(dt.UTC).isoformat(),
        "raw_index_sha256": ep.sha((ROOT / ".git/index").read_bytes()),
    }
    print(json.dumps(result), flush=True)
    ep.need(result["raw_index_sha256"] == PIN, "raw index drift")
    return result


def git(*args: str, data: bytes | None = None) -> bytes:
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    process = subprocess.run(["git", *args], cwd=ROOT, input=data, capture_output=True, check=False)
    COMMANDS.append(
        {
            "argv": ["git", *args],
            "exit": process.returncode,
            "stdin_sha256": ep.sha(data) if data is not None else None,
            "stdout_sha256": ep.sha(process.stdout),
            "stderr_sha256": ep.sha(process.stderr),
        }
    )
    ep.need(process.returncode == 0 and not process.stderr, "Git source read failed")
    return process.stdout


def collect() -> dict[str, bytes]:
    ep.need(git("rev-parse", "HEAD").decode().strip() == ep.SOURCE_CANDIDATE["head"], "HEAD drift")
    logical = git("ls-files", "--stage", "-z")
    paths = git("diff", "--cached", "--name-only", "-z")
    patch = git("diff", "--cached", "--binary", "--no-ext-diff")
    ep.need(ep.sha(logical) == ep.SOURCE_CANDIDATE["logical_index_sha256"], "logical index drift")
    ep.need(ep.sha(paths) == ep.SOURCE_CANDIDATE["staged_paths_sha256"], "staged path drift")
    ep.need(ep.sha(patch) == ep.SOURCE_CANDIDATE["staged_patch_sha256"], "staged patch drift")
    selected = paths.decode().split("\0")[:-1]
    admission_raw = (ROOT / ep.ADMISSION).read_bytes()
    ep.need(ep.sha(admission_raw) == ep.ADMISSION_SHA256, "M1 admission drift")
    admission = json.loads(admission_raw)
    ep.need(selected == admission["selected_paths"], "selected source differs")
    entries = {}
    for row in logical.split(b"\0")[:-1]:
        metadata, path = row.split(b"\t", 1)
        mode, oid, stage = metadata.split()
        ep.need(stage == b"0", "unmerged source")
        entries[path.decode()] = (mode.decode(), oid.decode())
    request = b"".join((ep.PINS[path][3] + "\n").encode() for path in sorted(ep.PINS))
    batch = git("cat-file", "--batch", data=request)
    offset, payloads = 0, {}
    with ep.SafeReads() as reader:
        for path, (size, _digest, mode, oid) in sorted(ep.PINS.items()):
            ep.need(entries[path] == (mode, oid), "source entry identity differs")
            end = batch.index(b"\n", offset)
            actual_oid, kind, actual_size = batch[offset:end].split()
            ep.need(
                actual_oid.decode() == oid and kind == b"blob" and int(actual_size) == size,
                "blob header differs",
            )
            offset = end + 1
            raw = batch[offset : offset + size]
            offset += size
            ep.need(batch[offset : offset + 1] == b"\n", "invalid batch boundary")
            offset += 1
            ep.need(reader.read(ROOT / path, size) == raw, "worktree does not equal frozen blob")
            payloads[path] = raw
        for path, digest in admission["current_files"].items():
            ep.need(
                ep.sha(reader.read(ROOT / path, 128 * 1024 * 1024)) == digest,
                "pre-replacement protected drift: " + path,
            )
    ep.need(offset == len(batch), "extra blob output")
    ep.validate_payloads(payloads)
    return payloads


def main() -> None:
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    before = checkpoint("RETENTION_BUILD_BEFORE")
    for path in (ROOT / ep.PACKAGE, ROOT / ep.MANIFEST, BASE / "build-verification.json"):
        ep.need(not path.exists(), "retention destination already exists: " + str(path))
    first = collect()
    package_a = ep.package_bytes(first)
    middle = checkpoint("RETENTION_FIRST_READ_BUILD_AFTER")
    second = collect()
    package_b = ep.package_bytes(second)
    ep.need(package_a == package_b and first == second, "independent builds differ")
    ep.need(ep.unpack(package_a) == first, "in-memory retention roundtrip differs")
    created = dt.datetime.now(dt.UTC).isoformat()
    manifest = ep.build_manifest(first, package_a, created)
    report = {
        "status": "PASS",
        "scope": "pre-replacement retention build only",
        "observed_at": created,
        "checkpoints": [before, middle],
        "runtime": ep.actual_runtime(),
        "python_build": sys.version,
        "interpreter_sha256": hashlib.sha256(pathlib.Path(sys.executable).read_bytes()).hexdigest(),
        "build_1_sha256": ep.sha(package_a),
        "build_2_sha256": ep.sha(package_b),
        "stored_size": len(package_a),
        "uncompressed_tar_size": ep.tar_limit(),
        "original_bytes": sum(map(len, first.values())),
        "original_count": len(first),
        "original_aggregate": ep.SOURCE_CANDIDATE["evidence_aggregate"],
        "checksum_relationships": len(ep.checksum_relationships(first)),
        "ustar_profile": ep.RUNTIME,
        "commands": COMMANDS,
        "source_admission_sha256": ep.ADMISSION_SHA256,
        "canonical_index_mutations": 0,
        "replacements_performed": 0,
    }
    with ep._WinFS() as writer:
        writer.directory(BASE)
        writer.mkdir((ROOT / ep.PACKAGE).parent)
        writer.write_new(ROOT / ep.PACKAGE, package_a)
        writer.write_new(ROOT / ep.MANIFEST, ep.json_bytes(manifest))
        writer.write_new(BASE / "build-verification.json", ep.json_bytes(report))
    ep.validate(ROOT, ROOT / ep.MANIFEST, retention_only=True)
    after = checkpoint("RETENTION_BUILD_AND_VALIDATION_AFTER")
    with (BASE / "retention-only-verification.json").open("xb") as stream:
        stream.write(
            ep.json_bytes(
                {
                    "status": "PASS",
                    "mode": "retention-only API",
                    "checkpoint": after,
                    "originals": len(first),
                    "relationships": len(ep.checksum_relationships(first)),
                    "package_sha256": ep.sha(package_a),
                    "manifest_sha256": ep.sha(ep.json_bytes(manifest)),
                    "successor_qualification": "NOT PERFORMED",
                    "extraction": "PENDING",
                }
            )
        )
    print(
        json.dumps(
            {
                "status": "RETENTION_ONLY_PASS",
                "originals": len(first),
                "package_sha256": ep.sha(package_a),
                "stored_size": len(package_a),
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
