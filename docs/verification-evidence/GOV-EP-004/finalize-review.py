"""Finalize M3 evidence after the index-free proof; never stages or commits."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import importlib.util
import io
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


def measure(label: str) -> dict:
    record = {
        "label": label,
        "observed_at": dt.datetime.now(dt.UTC).isoformat(),
        "raw_index_sha256": ep.sha((ROOT / ".git/index").read_bytes()),
    }
    print(json.dumps(record), flush=True)
    ep.need(record["raw_index_sha256"] == PIN, "canonical raw index drift")
    return record


def git(*args: str, allow_addition: bool = False) -> dict:
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    command = [
        "git",
        "--no-pager",
        "-c",
        "protocol.allow=never",
        "-c",
        "core.fsmonitor=false",
        *args,
    ]
    process = subprocess.run(command, cwd=ROOT, capture_output=True, check=False)
    ep.need(
        process.returncode in ({0, 1} if allow_addition else {0}), "Git verification read failed"
    )
    ep.need(not process.stderr, "unexpected Git stderr")
    if allow_addition:
        ep.need(not process.stdout, "self-evidence raw whitespace diagnostics")
    return {
        "command": command,
        "native_exit": process.returncode,
        "stdout_sha256": ep.sha(process.stdout),
        "stderr_sha256": ep.sha(process.stderr),
        "stdout": process.stdout,
    }


def main(proof_path: pathlib.Path) -> None:
    before = measure("FINAL_REVIEW_READINESS_BEFORE")
    proof_copy = BASE / "verification/selected-tree-proof.json.gz"
    readiness = BASE / "verification/review-readiness.json"
    finalization = proof_path.parent / "finalization.json"
    ep.need(
        not proof_copy.exists() and not readiness.exists() and not finalization.exists(),
        "new finalization outputs required",
    )
    proof_raw = proof_path.read_bytes()
    proof = ep.load_json(proof_raw)
    ep.need(
        proof["status"] == "PASS" and proof["policy_proof_exit"] == 0, "selected proof did not pass"
    )
    ep.need(
        proof["governance"]["status"] == "PASS"
        and proof["unchanged_whitespace_integrity"]["status"] == "PASS"
        and not proof["findings"],
        "selected integrity proof failed",
    )
    ep.need(
        proof["index_created"] is False and proof["commits_created"] == 0,
        "unexpected proof Git mutation",
    )
    ep.need(
        proof["source_head"] == ep.SOURCE_CANDIDATE["head"]
        and proof["source_raw_index_sha256"] == PIN,
        "proof source differs",
    )
    ep.need(
        len(proof["raw_proofs"]) == 2
        and all(
            row["native_exit"] == 0 and not row["stdout"] and not row["stderr"]
            for row in proof["raw_proofs"]
        ),
        "raw tree proof failed",
    )
    ep.need(
        not (pathlib.Path(proof["candidate_root"]) / ".git/index").exists(),
        "proof is not index-free",
    )
    for path, digest in proof["tool_hashes"].items():
        ep.need(ep.sha((ROOT / path).read_bytes()) == digest, "policy/checker changed after proof")
    summary_raw = (BASE / "verification/m3-r01/summary.json").read_bytes()
    summary = ep.load_json(summary_raw)
    ep.need(
        summary["status"] == "PASS"
        and all(value == "PASS" for value in summary["checks"].values()),
        "bounded qualification failed",
    )
    for path in (
        "scripts/check_wp_pub_evidence_package.py",
        "tests/unit/test_wp_pub_evidence_package.py",
        ep.PACKAGE,
        ep.MANIFEST,
    ):
        ep.need(
            ep.sha((ROOT / path).read_bytes()) == summary["subject_hashes"][path],
            "qualified primary subject changed",
        )
    ep.validate(ROOT, ROOT / ep.MANIFEST)
    admission_raw = (ROOT / ep.ADMISSION).read_bytes()
    ep.need(ep.sha(admission_raw) == ep.ADMISSION_SHA256, "M1 report changed")
    admission = json.loads(admission_raw)
    protected = {
        path: digest
        for path, digest in admission["current_files"].items()
        if path not in ep.AFFECTED
        and path
        not in {
            "docs/plans/wp-pub-01-evidence-provenance-remediation.md",
            "docs/work-packages/README.md",
        }
    }
    with ep.SafeReads() as reader:
        for path, digest in protected.items():
            ep.need(
                ep.sha(reader.read(ROOT / path, 128 * 1024 * 1024)) == digest,
                "protected state drift: " + path,
            )
        for path in proof["proposed_gov_paths"]:
            ep.need(
                ep.sha(reader.read(ROOT / path, 128 * 1024 * 1024))
                == proof["candidate_files"][path]["sha256"],
                "projected subject changed after proof",
            )
        own = reader.inventory(BASE)
        expected_own = {
            path.removeprefix(ep.EVIDENCE + "/")
            for path in proof["proposed_gov_paths"]
            if path.startswith(ep.EVIDENCE + "/")
        }
        ep.need(own == expected_own, "task inventory changed after proof")
    fingerprints = {}
    for arguments, key in (
        (("ls-files", "--stage", "-z"), "logical_index_sha256"),
        (("diff", "--cached", "--name-only", "-z"), "staged_paths_sha256"),
        (("diff", "--cached", "--binary", "--no-ext-diff"), "staged_patch_sha256"),
    ):
        result = git(*arguments)
        ep.need(
            result["stdout_sha256"] == ep.SOURCE_CANDIDATE[key], "frozen staged fingerprint drift"
        )
        fingerprints[key] = result["stdout_sha256"]
    ep.need(
        git("rev-parse", "HEAD")["stdout"].decode().strip() == ep.SOURCE_CANDIDATE["head"],
        "HEAD drift",
    )
    names = set(
        git("ls-files", "--cached", "--others", "--exclude-standard", "-z")["stdout"]
        .decode()
        .split("\0")
    ) - {""}
    expected_names = (
        set(admission["current_files"])
        | {ep.EVIDENCE + "/" + path for path in own}
        | {"scripts/check_wp_pub_evidence_package.py", "tests/unit/test_wp_pub_evidence_package.py"}
    )
    ep.need(names == expected_names, "unexplained final repository paths")
    old_registry = gzip.decompress((BASE / "registry-before-m2.md.gz").read_bytes())
    registry = (ROOT / "docs/work-packages/README.md").read_bytes()
    old_rows = [
        row for row in old_registry.splitlines(keepends=True) if row.startswith(b"| WP-GOV-02 |")
    ]
    new_rows = [
        row for row in registry.splitlines(keepends=True) if row.startswith(b"| WP-GOV-02 |")
    ]
    ep.need(len(old_rows) == len(new_rows) == 1, "registry alias count differs")
    ep.need(
        old_registry.replace(old_rows[0], b"") == registry.replace(new_rows[0], b""),
        "unrelated registry bytes changed",
    )
    ep.clean_text(new_rows[0])
    text_qa = []
    for path in sorted(own):
        if pathlib.PurePosixPath(path).suffix in {".json", ".jsonl", ".md", ".py"}:
            ep.clean_text((BASE / path).read_bytes())
            text_qa.append(ep.EVIDENCE + "/" + path)
    for path in (
        "scripts/check_wp_pub_evidence_package.py",
        "tests/unit/test_wp_pub_evidence_package.py",
        "docs/plans/wp-pub-01-evidence-provenance-remediation.md",
    ):
        ep.clean_text((ROOT / path).read_bytes())
        text_qa.append(path)
    static_records = []
    for options in (("check", "--no-cache"), ("format", "--check", "--no-cache")):
        command = [
            str(ROOT / ".venv/Scripts/python.exe"),
            "-B",
            "-m",
            "ruff",
            *options,
            str(pathlib.Path(__file__).absolute()),
        ]
        process = subprocess.run(command, cwd=ROOT, capture_output=True, check=False)
        ep.need(process.returncode == 0, "finalization helper static check failed")
        static_records.append(
            {
                "command": command,
                "exit": process.returncode,
                "stdout_base64": base64.b64encode(process.stdout).decode(),
                "stderr_base64": base64.b64encode(process.stderr).decode(),
            }
        )
    after = measure("FINAL_REVIEW_READINESS_VERIFICATION_AFTER")
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0, compresslevel=9) as stream:
        stream.write(proof_raw)
    proof_copy_raw = buffer.getvalue()
    ep.need(gzip.decompress(proof_copy_raw) == proof_raw, "proof copy roundtrip differs")
    record = {
        "status": "READY_FOR_REVIEW",
        "task_id": ep.TASK,
        "work_package_id": ep.WORK_PACKAGE,
        "implementation": "IMPLEMENTED",
        "verification": "VERIFIED; bounded offline route",
        "observed_at": dt.datetime.now(dt.UTC).isoformat(),
        "raw_checkpoints": [before, after],
        "source_head": ep.SOURCE_CANDIDATE["head"],
        "frozen_staged_paths": 306,
        "source_raw_index_sha256": PIN,
        "frozen_fingerprints": fingerprints,
        "originals_retained": 298,
        "affected_successors": 144,
        "clean_originals_preserved": 154,
        "checksum_relationships": 346,
        "affected_checksum_pinned_files": 137,
        "protected_existing_files_unchanged": len(protected),
        "unit_tests": summary["unit_tests"],
        "bounded_checks": summary["checks"],
        "bounded_summary_sha256": ep.sha(summary_raw),
        "full_selected_tree": proof["full_selected_tree"],
        "gov_only_tree": proof["gov_only_tree"],
        "proof_sha256": ep.sha(proof_raw),
        "proof_copy_sha256": ep.sha(proof_copy_raw),
        "proof_root": proof["candidate_root"],
        "index_free_proof": True,
        "canonical_cached_gate": "Known frozen FAIL; not rerun or relabeled PASS.",
        "package_sha256": ep.sha((ROOT / ep.PACKAGE).read_bytes()),
        "provenance_sha256": ep.sha((ROOT / ep.MANIFEST).read_bytes()),
        "proposed_gov_paths": proof["proposed_gov_paths"],
        "self_evidence_additions": [
            proof_copy.relative_to(ROOT).as_posix(),
            readiness.relative_to(ROOT).as_posix(),
        ],
        "self_hash_exclusion": readiness.relative_to(ROOT).as_posix(),
        "text_qa": text_qa,
        "finalizer_static_records": static_records,
        "finalization_report": str(finalization),
        "historical_raw_transition_status": "unproven",
        "prior_M1_BLOCKED_attempts": "unchanged historical evidence",
        "independent_implementation_review": "PENDING",
        "human_implementation_acceptance": "PENDING",
        "review_record_creation": "NOT PERFORMED; separate recording authority required",
        "canonical_staging_commit_publication": "NOT PERFORMED / NOT AUTHORIZED",
        "docker_database_full_runner": "NOT RUN; outside scope",
        "security_hold": "ACTIVE",
        "next": (
            "Fresh independent implementation review of the exact current subject; "
            "preserve the frozen index. No M4 operation without separate exact authorization."
        ),
    }
    raw = ep.json_bytes(record)
    ep.clean_text(raw)
    qa = []
    drafts = (
        (proof_path.parent / "proof-copy-draft.json.gz", proof_copy_raw),
        (proof_path.parent / "readiness-draft.json", raw),
    )
    for path, content in drafts:
        with path.open("xb") as stream:
            stream.write(content)
        result = git(
            "diff",
            "--no-index",
            "--check",
            "--no-ext-diff",
            "--no-textconv",
            "--",
            "NUL",
            str(path),
            allow_addition=True,
        )
        result.pop("stdout")
        result["bytes_sha256"] = ep.sha(content)
        qa.append(result)
    # Publish READY only after all required checks, including exact-byte QA.
    with proof_copy.open("xb") as stream:
        stream.write(proof_copy_raw)
    with readiness.open("xb") as stream:
        stream.write(raw)
    ep.need(
        proof_copy.read_bytes() == proof_copy_raw and readiness.read_bytes() == raw,
        "published evidence readback differs",
    )
    final = measure("FINAL_REVIEW_READINESS_AFTER_SELF_EVIDENCE")
    with finalization.open("xb") as stream:
        stream.write(
            ep.json_bytes(
                {
                    "status": "READY_FOR_REVIEW",
                    "readiness_sha256": ep.sha(raw),
                    "proof_copy_sha256": ep.sha(proof_copy.read_bytes()),
                    "self_evidence_raw_qa": qa,
                    "final_raw_checkpoint": final,
                }
            )
        )
    print(
        json.dumps(
            {
                "status": "READY_FOR_REVIEW",
                "readiness": str(readiness),
                "readiness_sha256": ep.sha(raw),
                "protected_files": len(protected),
                "canonical_index_sha256": PIN,
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof", type=pathlib.Path, required=True)
    main(parser.parse_args().proof)
