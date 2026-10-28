"""Bounded M3 checks with complete native output and protected-state evidence.

Uses the trusted existing environment, never the full runner or DB/Docker.
Runtime outputs stay external until all inventory-sensitive checks finish.
"""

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
    ep.need(record["raw_index_sha256"] == PIN, "raw index drift")
    return record


def compressed_record(record: dict) -> bytes:
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, compresslevel=9, mtime=0) as stream:
        stream.write(ep.json_bytes(record))
    return buffer.getvalue()


def main(destination: pathlib.Path) -> int:
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    before = measure("M3_BEFORE")
    reports = BASE / "verification/m3-r01"
    ep.need(
        destination.is_absolute() and not destination.is_relative_to(ROOT),
        "external absolute output required",
    )
    ep.need(
        not destination.exists() and not reports.exists(), "new qualification destinations required"
    )
    destination.mkdir()
    (destination / "runtime-temp").mkdir()
    environment = dict(os.environ)
    environment.update(
        {
            "TEMP": str(destination / "runtime-temp"),
            "TMP": str(destination / "runtime-temp"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_OPTIONAL_LOCKS": "0",
        }
    )
    subjects = [
        "scripts/check_wp_pub_evidence_package.py",
        "tests/unit/test_wp_pub_evidence_package.py",
        ep.EVIDENCE + "/build-retention.py",
        ep.EVIDENCE + "/journaled-replacement.py",
        ep.EVIDENCE + "/prove-selected-tree.py",
        ep.EVIDENCE + "/qualify-m3.py",
        "docs/plans/wp-pub-01-evidence-provenance-remediation.md",
        "docs/work-packages/README.md",
        ep.PACKAGE,
        ep.MANIFEST,
    ]
    subject_pins = {path: ep.sha((ROOT / path).read_bytes()) for path in subjects}
    python = str(ROOT / ".venv/Scripts/python.exe")
    code = subjects[:6]
    jobs = [
        ("ruff-lint", [python, "-B", "-m", "ruff", "check", "--no-cache", *code]),
        ("ruff-format", [python, "-B", "-m", "ruff", "format", "--check", "--no-cache", *code]),
        (
            "mypy",
            [python, "-B", "-m", "mypy", "--cache-dir", str(destination / "mypy-cache"), *code[:2]],
        ),
        (
            "validator-final",
            [python, "-B", "scripts/check_wp_pub_evidence_package.py", "--manifest", ep.MANIFEST],
        ),
        (
            "validator-final-extract",
            [
                python,
                "-B",
                "scripts/check_wp_pub_evidence_package.py",
                "--manifest",
                ep.MANIFEST,
                "--extract",
                str(destination / "final-extract"),
            ],
        ),
        ("governance", [python, "-B", "scripts/check_agent_state.py", "--json"]),
        (
            "worktree-whitespace",
            [python, "-B", "scripts/check_git_whitespace.py", "--worktree", "--json"],
        ),
    ]
    records, statuses = {}, {}
    for name, command in jobs:
        # These measurements immediately surround each checker, without wrapping
        # or imposing a new requirement on its internal Git subprocesses.
        check_before = measure(name + "_IMMEDIATELY_BEFORE")
        process = subprocess.run(
            command, cwd=ROOT, capture_output=True, env=environment, check=False
        )
        check_after = measure(name + "_IMMEDIATELY_AFTER")
        parsed = None
        parse_error = None
        if name in {
            "validator-final",
            "validator-final-extract",
            "governance",
            "worktree-whitespace",
        }:
            try:
                parsed = json.loads(process.stdout)
            except (ValueError, UnicodeError) as error:
                parse_error = str(error)
        success = process.returncode == 0 and parse_error is None
        if parsed is not None:
            success = success and parsed["status"] == "PASS"
        if name == "worktree-whitespace" and parsed is not None:
            success = (
                success
                and not parsed["errors"]
                and not any(item["classification"] == "ineligible" for item in parsed["findings"])
            )
        statuses[name] = "PASS" if success else "FAIL"
        records[name] = {
            "name": name,
            "command": command,
            "native_exit": process.returncode,
            "status": statuses[name],
            "before": check_before,
            "after": check_after,
            "stdout_base64": base64.b64encode(process.stdout).decode(),
            "stderr_base64": base64.b64encode(process.stderr).decode(),
            "stdout_sha256": ep.sha(process.stdout),
            "stderr_sha256": ep.sha(process.stderr),
            "subject_hashes": subject_pins,
            "parse_error": parse_error,
        }
        if parsed is not None:
            records[name]["parsed"] = parsed
        with (destination / (name + ".json.gz")).open("xb") as stream:
            stream.write(compressed_record(records[name]))
        print(
            json.dumps({"check": name, "status": statuses[name], "exit": process.returncode}),
            flush=True,
        )
    unit = pathlib.Path(r"C:\Users\Nguyen\AppData\Local\Temp\gov-ep-004-tests-20261028-r03")
    unit_command = json.loads((unit / "command.json").read_bytes())
    ep.need(unit_command["exit"] == 0, "latest unit evidence failed")
    ep.need(
        unit_command["subjects"] == {path: subject_pins[path] for path in code[:2]},
        "unit source binding differs",
    )
    unit_stdout = (unit / "stdout.raw").read_bytes()
    ep.need(b"71 passed, 1 skipped" in unit_stdout, "unexpected unit summary")
    records["unit-r03-reused"] = {
        "status": "PASS",
        "source": str(unit),
        "command_record": unit_command,
        "stdout_base64": base64.b64encode(unit_stdout).decode(),
        "stderr_base64": base64.b64encode((unit / "stderr.raw").read_bytes()).decode(),
        "execution": "reused valid run from this attempt; not rerun",
        "mandatory_windows_junction_and_swap_cases": "PASS",
        "disclosed_skip": "native symlink privilege unavailable, Windows error 1314",
    }
    statuses["unit-r03-reused"] = "PASS"
    ep.need(
        subject_pins == {path: ep.sha((ROOT / path).read_bytes()) for path in subjects},
        "qualified contents changed during checks",
    )
    payloads = ep.validate(ROOT, ROOT / ep.MANIFEST)
    if statuses["validator-final-extract"] == "PASS":
        with ep.SafeReads() as reader:
            extracted = destination / "final-extract"
            ep.need(
                reader.inventory(extracted) == set(payloads), "final extraction inventory differs"
            )
            for path, raw in payloads.items():
                ep.need(
                    reader.read(extracted / path, len(raw)) == raw,
                    "final extraction roundtrip differs",
                )
    admission = json.loads((ROOT / ep.ADMISSION).read_bytes())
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
                "protected state changed: " + path,
            )
    after = measure("M3_AFTER")
    summary = {
        "status": "PASS" if all(value == "PASS" for value in statuses.values()) else "FAIL",
        "scope": (
            "bounded working-tree qualification; selected-tree proof "
            "and independent review remain separate"
        ),
        "checks": statuses,
        "checkpoints": [before, after],
        "subject_hashes": subject_pins,
        "protected_existing_files_unchanged": len(protected),
        "protected_hashes": protected,
        "source_admission_sha256": ep.ADMISSION_SHA256,
        "package_sha256": subject_pins[ep.PACKAGE],
        "provenance_sha256": subject_pins[ep.MANIFEST],
        "final_extraction": str(destination / "final-extract"),
        "unit_tests": {"passed": 71, "skipped": 1, "reason": "native symlink privilege 1314"},
        "canonical_cached_state": "Unchanged M1 subject; known FAIL, not rerun or relabeled PASS.",
        "full_runner_database_docker": "NOT RUN; outside the bounded offline route",
        "independent_review": "PENDING",
        "human_implementation_acceptance": "PENDING",
        "git_recording": "NOT AUTHORIZED",
        "security_hold": "ACTIVE",
    }
    reports.mkdir()
    for name, record in records.items():
        with (reports / (name + ".json.gz")).open("xb") as stream:
            stream.write(compressed_record(record))
    with (reports / "summary.json").open("xb") as stream:
        stream.write(ep.json_bytes(summary))
    with (destination / "summary.json").open("xb") as stream:
        stream.write(ep.json_bytes(summary))
    print(
        json.dumps(
            {
                "status": summary["status"],
                "checks": statuses,
                "summary": str(reports / "summary.json"),
            }
        ),
        flush=True,
    )
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=pathlib.Path, required=True)
    raise SystemExit(main(parser.parse_args().destination))
