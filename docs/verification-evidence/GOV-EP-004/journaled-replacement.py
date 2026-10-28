"""One-shot M2 replacement of exactly the independently pinned 144 entry points.

Retention and roundtrip evidence are prerequisites. An interruption preserves
the archive, journal and completed/partial outputs, then stops without retry.
There is no staging, cleanup, rollback, database or network operation.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).absolute().parents[3]
BASE = ROOT / "docs/verification-evidence/GOV-EP-004"
SPEC = importlib.util.spec_from_file_location(
    "ep4", ROOT / "scripts/check_wp_pub_evidence_package.py"
)
assert SPEC is not None and SPEC.loader is not None
ep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ep)
PIN = ep.SOURCE_CANDIDATE["admitted_execution_raw_index_baseline"]
JOURNAL = BASE / "replacement-journal.jsonl"
COMPLETED: list[str] = []
ALLOWED_PROGRESS = {
    "docs/plans/wp-pub-01-evidence-provenance-remediation.md",
    "docs/work-packages/README.md",
}


def observed() -> str:
    return dt.datetime.now(dt.UTC).isoformat()


def append(record: dict) -> None:
    record = {"observed_at": observed(), **record}
    with JOURNAL.open("ab") as stream:
        stream.write((json.dumps(record, sort_keys=True, ensure_ascii=True) + "\n").encode())
        stream.flush()
        os.fsync(stream.fileno())


def raw(label: str) -> dict:
    record = {
        "label": label,
        "observed_at": observed(),
        "raw_index_sha256": ep.sha((ROOT / ".git/index").read_bytes()),
    }
    print(json.dumps(record), flush=True)
    ep.need(record["raw_index_sha256"] == PIN, "canonical raw index drift")
    return record


def git(*args: str) -> bytes:
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    process = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=False)
    ep.need(process.returncode == 0 and not process.stderr, "Git preservation read failed")
    return process.stdout


def preservation(expected: dict[str, str]) -> dict:
    before = raw("PRESERVATION_BEFORE")
    ep.need(git("rev-parse", "HEAD").decode().strip() == ep.SOURCE_CANDIDATE["head"], "HEAD drift")
    for arguments, key in (
        (("ls-files", "--stage", "-z"), "logical_index_sha256"),
        (("diff", "--cached", "--name-only", "-z"), "staged_paths_sha256"),
        (("diff", "--cached", "--binary", "--no-ext-diff"), "staged_patch_sha256"),
    ):
        ep.need(ep.sha(git(*arguments)) == ep.SOURCE_CANDIDATE[key], "selected fingerprint drift")
    names = set(
        git("ls-files", "--cached", "--others", "--exclude-standard", "-z").decode().split("\0")
    ) - {""}
    ep.need(set(expected) <= names, "protected path removed")
    permitted_new = {
        "scripts/check_wp_pub_evidence_package.py",
        "tests/unit/test_wp_pub_evidence_package.py",
    }
    ep.need(
        all(
            path in expected
            or path in ep.AFFECTED
            or path in permitted_new
            or path.startswith(ep.EVIDENCE + "/")
            for path in names
        ),
        "unexplained new path",
    )
    with ep.SafeReads() as reader:
        for path, digest in expected.items():
            ep.need(
                ep.sha(reader.read(ROOT / path, 128 * 1024 * 1024)) == digest,
                "protected worktree drift: " + path,
            )
    after = raw("PRESERVATION_AFTER")
    return {
        "before": before,
        "after": after,
        "protected_files": len(expected),
        "inventory_count": len(names),
    }


def main() -> None:
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    raw("REPLACEMENT_PREPARATION_BEFORE")
    ep.need(
        not JOURNAL.exists() and not (BASE / "replacement-plan.json").exists(),
        "replacement attempt already exists; separate resumption authority required",
    )
    prior = json.loads((BASE / "verification/retention-roundtrip.json").read_bytes())
    ep.need(
        prior["status"] == "PASS" and prior["originals"] == 298, "pre-replacement roundtrip missing"
    )
    # This final retention validation uses the current validator, after all fixes.
    payloads = ep.validate(ROOT, ROOT / ep.MANIFEST, retention_only=True)
    manifest_raw = (ROOT / ep.MANIFEST).read_bytes()
    manifest = ep.load_json(manifest_raw)
    ep.need(ep.sha(manifest_raw) == prior["provenance_sha256"], "roundtrip provenance drift")
    ep.need(
        ep.sha((ROOT / ep.PACKAGE).read_bytes()) == prior["package_sha256"],
        "roundtrip package drift",
    )
    admission = json.loads((ROOT / ep.ADMISSION).read_bytes())
    expected = {
        path: digest
        for path, digest in admission["current_files"].items()
        if path not in ep.AFFECTED
    }
    for path in ALLOWED_PROGRESS:
        expected[path] = ep.sha((ROOT / path).read_bytes())
    for path in (
        "scripts/check_wp_pub_evidence_package.py",
        "tests/unit/test_wp_pub_evidence_package.py",
    ):
        expected[path] = ep.sha((ROOT / path).read_bytes())
    helper_path = pathlib.Path(__file__).absolute().relative_to(ROOT).as_posix()
    expected[helper_path] = ep.sha((ROOT / helper_path).read_bytes())
    expected[ep.PACKAGE] = prior["package_sha256"]
    expected[ep.MANIFEST] = prior["provenance_sha256"]
    successors = {
        path: ep.successor_bytes(path, manifest, manifest_raw) for path in sorted(ep.AFFECTED)
    }
    ep.need(
        len(successors) == 144 and set(successors) == set(admission["affected_paths"]),
        "replacement set differs",
    )
    with ep.SafeReads() as reader:
        for path in successors:
            ep.clean_text(successors[path])
            ep.need(
                reader.read(ROOT / path, len(payloads[path])) == payloads[path], "predecessor drift"
            )
    plan = {
        "task_id": ep.TASK,
        "observed_at": observed(),
        "authority_sha256": ep.AUTHORITY_SHA256,
        "package_sha256": prior["package_sha256"],
        "provenance_sha256": prior["provenance_sha256"],
        "batch_size": 24,
        "source_admission_sha256": ep.ADMISSION_SHA256,
        "paths": [
            {
                "path": path,
                "original_sha256": ep.PINS[path][1],
                "original_size": ep.PINS[path][0],
                "successor_sha256": ep.sha(value),
                "successor_size": len(value),
            }
            for path, value in successors.items()
        ],
        "preservation": preservation(expected),
    }
    with (BASE / "replacement-plan.json").open("xb") as stream:
        stream.write(ep.json_bytes(plan))
    with JOURNAL.open("xb"):
        pass
    append(
        {
            "event": "attempt_start",
            "replacement_count": 144,
            "plan_sha256": ep.sha(ep.json_bytes(plan)),
        }
    )
    for start in range(0, 144, 24):
        batch = list(successors)[start : start + 24]
        append(
            {
                "event": "batch_start",
                "batch": start // 24 + 1,
                "paths": batch,
                "preservation": preservation(expected),
            }
        )
        for path in batch:
            replacement = successors[path]
            append(
                {
                    "event": "replacement_intent",
                    "path": path,
                    "original_sha256": ep.PINS[path][1],
                    "successor_sha256": ep.sha(replacement),
                }
            )
            with ep._WinFS() as writer:
                writer.replace_existing(ROOT / path, payloads[path], replacement)
            with ep.SafeReads() as reader:
                ep.need(
                    reader.read(ROOT / path, len(replacement)) == replacement,
                    "replacement readback differs",
                )
            COMPLETED.append(path)
            append(
                {
                    "event": "replacement_complete",
                    "path": path,
                    "successor_sha256": ep.sha(replacement),
                }
            )
        append(
            {
                "event": "batch_complete",
                "batch": start // 24 + 1,
                "completed": len(COMPLETED),
                "preservation": preservation(expected),
            }
        )
        print(json.dumps({"completed": len(COMPLETED), "total": 144}), flush=True)
    ep.validate(ROOT, ROOT / ep.MANIFEST)
    final = preservation(expected)
    append({"event": "attempt_complete", "completed": len(COMPLETED), "preservation": final})
    with (BASE / "replacement-completion.json").open("xb") as stream:
        stream.write(
            ep.json_bytes(
                {
                    "status": "PASS",
                    "completed": COMPLETED,
                    "retained_originals": 298,
                    "clean_originals": 154,
                    "checksum_relationships": 346,
                    "preservation": final,
                    "journal_sha256": ep.sha(JOURNAL.read_bytes()),
                    "package_sha256": prior["package_sha256"],
                    "provenance_sha256": prior["provenance_sha256"],
                }
            )
        )
    raw("REPLACEMENT_COMPLETE")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        report = {
            "status": "INTERRUPTED",
            "completed": COMPLETED,
            "error_type": type(error).__name__,
            "error": str(error),
            "next": (
                "STOP; preserve partial output. Separate bounded resumption authority required."
            ),
        }
        path = BASE / "replacement-interruption.json"
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(ep.json_bytes(report))
        raw("REPLACEMENT_INTERRUPTED")
        print(json.dumps(report), flush=True)
        raise SystemExit(1) from error
