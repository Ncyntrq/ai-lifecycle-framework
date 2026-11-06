"""Reproducible M1 rehearsal recipe; writes only new owned external attempt outputs.

Run with the canonical repo as CWD and the explicitly authorized external root.
No checkout, canonical Git mutation, linked worktree, commit or remote operation.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def save(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(
            (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()
        )


def run(
    command: list[str], cwd: Path, outputs: Path, label: str
) -> subprocess.CompletedProcess[bytes]:
    cache = outputs / ("python-cache-" + label)
    cache.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONPYCACHEPREFIX=str(cache),
    )
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True)
    for suffix, raw in (("stdout", result.stdout), ("stderr", result.stderr)):
        with (outputs / f"{label}.{suffix}.gz").open("xb") as stream:
            stream.write(gzip.compress(raw, mtime=0))
    assert not list(cache.iterdir()), "bytecode isolation cache changed"
    save(
        outputs / f"{label}.json",
        {
            "command": command,
            "cwd": str(cwd),
            "exit": result.returncode,
            "stdout_sha256": sha(result.stdout),
            "stderr_sha256": sha(result.stderr),
            "bytecode_prefix": str(cache),
            "bytecode_writes_disabled": True,
        },
    )
    print(label, "exit", result.returncode, flush=True)
    return result


def git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    r = subprocess.run(
        ["git", "--no-pager", "-c", "core.fsmonitor=false", "-C", str(root), *args],
        input=data,
        capture_output=True,
        env=env,
    )
    if r.returncode:
        raise RuntimeError(
            f"git {args[0]} exit {r.returncode}: {r.stderr.decode(errors='replace')}"
        )
    return r.stdout


def build(source: Path, attempt: Path) -> Path:
    seed = attempt / "seed"
    seed.mkdir()
    analysis = json.loads(
        (
            source
            / "docs/verification-evidence/git-recording-retention-plan-20261105/analysis.json"
        ).read_bytes()
    )
    baseline = json.loads(
        (
            source / "docs/verification-evidence/git-recording-retention/"
            "gov-ce-supplement/execution/baseline.json"
        ).read_bytes()
    )
    head = git(source, "rev-parse", "HEAD").decode().strip()
    assert head == baseline["head"]
    assert sha((source / ".git/index").read_bytes()) == baseline["index"]["sha256"]
    git(seed, "init", "--template=")
    pack = git(source, "pack-objects", "--stdout", "--revs", data=(head + "\n").encode())
    git(seed, "index-pack", "--stdin", data=pack)
    git(seed, "update-ref", "HEAD", head)
    selected: dict[str, tuple[str, bytes, str]] = {}
    for line in git(source, "ls-tree", "-r", "-z", head).split(b"\0"):
        if not line:
            continue
        meta, name_raw = line.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        assert kind == "blob" and mode in {"100644", "100755"}
        name = name_raw.decode()
        selected[name] = (mode, git(source, "cat-file", "blob", oid), "unchanged HEAD baseline")
    overlay = {x["path"] for x in analysis["dependencies"]}
    # Full overlay link QA found this additional unchanged dependency. It is already
    # one of the 598 pinned retained originals, has LF-only native JSON, and needs
    # no tenth substitution or canonical change. The 181-path inventory is a floor.
    overlay.add(
        "docs/verification-evidence/GOV-ISO-001/host-admin-runs/"
        "verify-20261023T032645Z-944b943bf665/exact-manifest.json"
    )
    overlay.add("docs/plans/git-recording-gov-ce-evidence-amendment.md")
    # Explicit dependency roots, not a copy of the dirty working tree.
    overlay.update(
        {
            ".agent/PLANS.md",
            "AGENTS.md",
            "docs/agent/current_stage.md",
            "docs/agent/project_context.md",
            "docs/agent/review_loop.md",
            "docs/agent/task_execution_contract.md",
            "docs/agent/task_routing.md",
            "docs/agent/continuous_execution.md",
            "docs/plans/execution-workflow.md",
            "docs/plans/continuous-execution-governance.md",
            "docs/plans/publication-remediation-tasks.md",
            "docs/plans/publication-remediation.md",
            "docs/plans/git-recording-evidence-retention.md",
            "scripts/check_git_whitespace.py",
            "scripts/verify.ps1",
            "tests/unit/test_git_whitespace.py",
            "scripts/check_evidence_package.py",
            "scripts/check_ep002_evidence_package.py",
            "tests/unit/test_evidence_package.py",
            "tests/unit/test_ep002_evidence_package.py",
            "scripts/check_git_recording_retention.py",
            "tests/unit/test_git_recording_retention.py",
        }
    )
    for name in baseline["files"]:
        if name.startswith(
            (
                "docs/reviews/",
                "docs/review-snapshots/",
                "docs/verification-evidence/GOV-CE-001/",
                "docs/verification-evidence/git-recording-retention-plan-20261105/",
            )
        ):
            overlay.add(name)
    for path in (source / "docs/verification-evidence/git-recording-retention").rglob("*"):
        if path.is_file():
            assert not path.is_symlink() and not path.is_junction()
            overlay.add(path.relative_to(source).as_posix())
    for name in sorted(overlay):
        raw = (source / name).read_bytes()
        selected[name] = (
            selected.get(name, ("100644", b"", ""))[0],
            raw,
            "explicit M1/foundation/publication/governance dependency; rehearsal only",
        )
    # Only approved delimited governance/retention additions on the shared handoff.
    # Earlier unrelated uncommitted handoff sections are not copied wholesale.
    current = (source / "docs/current.md").read_bytes()
    blocks = []
    for marker in (
        b"git-recording-retention-m1-20261105",
        b"git-recording-retention-plan-20261105",
        b"gov-ce-001",
    ):
        match = re.search(
            b"<!-- " + marker + b":start -->.*?<!-- " + marker + b":end -->", current, re.S
        )
        if match:
            blocks.append(match.group() + b"\n\n")
    current_base = selected["docs/current.md"][1]
    selected["docs/current.md"] = (
        "100644",
        b"".join(blocks) + current_base,
        "HEAD plus exact delimited M1/accepted retention/GOV-CE overlays",
    )
    substitutions = {x["path"] for x in analysis["proposed_substitutions"]}
    supplement = json.loads(
        (
            source / "docs/verification-evidence/git-recording-retention/"
            "m1-disposition-20261105/proposed-scope.json"
        ).read_bytes()
    )
    supplemental_paths = {v["path"] for v in supplement["proposed_references"]}
    substitutions.update(supplemental_paths)
    for name in substitutions:
        assert name in selected
        raw = (
            source
            / (
                "docs/verification-evidence/git-recording-retention/"
                + ("gov-ce-supplement/" if name in supplemental_paths else "")
                + "prepared/"
                + name
            )
        ).read_bytes()
        selected[name] = (
            "100644",
            raw,
            "one of nine reviewed substitutions; external rehearsal only",
        )
    rows = []
    inclusion: dict[str, Any] = {}
    for name, (mode, raw, reason) in sorted(selected.items()):
        path = seed / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        oid = git(seed, "hash-object", "-w", "--stdin", "--no-filters", data=raw).decode().strip()
        rows.append(f"{mode} {oid}\t{name}".encode() + b"\0")
        inclusion[name] = {
            "mode": mode,
            "blob": oid,
            "size": len(raw),
            "sha256": sha(raw),
            "reason": reason,
        }
    git(seed, "read-tree", "--empty")
    git(seed, "update-index", "-z", "--index-info", data=b"".join(rows))
    original_map = {
        v["path"]: v for group in analysis["retention_bundles"] for v in group["originals"]
    }
    original_map.update({v["path"]: v for v in supplement["originals"]})
    save(
        attempt / "inclusion-map.json",
        {
            "head": head,
            "source_index_sha256": baseline["index"]["sha256"],
            "selected": inclusion,
            "retained_originals": {
                p: {
                    **v,
                    "live_selected": p in selected,
                    "disposition": "external reference"
                    if p in substitutions
                    else "unchanged selected"
                    if p in selected
                    else "retained package member; canonical unchanged",
                }
                for p, v in original_map.items()
            },
            "unselected_baseline": {
                p: v for p, v in baseline["files"].items() if p not in selected
            },
            "claim": "M1 rehearsal selection only; not an accepted recording allowlist",
        },
    )
    print("seed", len(selected), "files; retained", len(original_map), flush=True)
    return seed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    source = Path.cwd()
    root = args.root.absolute()
    assert root == Path("E:/grr01-20261105") and not root.is_relative_to(source)
    assert not root.is_symlink() and not root.is_junction()
    assert re.fullmatch(r"attempt-[0-9]{2}", args.attempt)
    attempt = root / args.attempt
    attempt.mkdir()
    outputs = attempt / "checks"
    outputs.mkdir()
    seed = build(source, attempt)
    result = run(
        [
            sys.executable,
            "-B",
            str(source / "scripts/prepare_exact_candidate.py"),
            "prepare",
            "--source",
            str(seed),
            "--destination",
            str(attempt / "exact"),
        ],
        source,
        outputs,
        "materialize",
    )
    if result.returncode:
        return result.returncode
    candidate = attempt / "exact/repo"
    manifest_path = attempt / "exact/manifest.json"
    pin = sha(manifest_path.read_bytes())
    base_command = [
        sys.executable,
        "-B",
        str(candidate / "scripts/prepare_exact_candidate.py"),
        "preflight",
        "--root",
        str(candidate),
        "--manifest",
        str(manifest_path),
        "--manifest-sha256",
        pin,
    ]
    index_before = sha((candidate / ".git/index").read_bytes())
    commands = [
        ("preflight", [*base_command, "--report", str(outputs / "preflight-report.json")]),
        (
            "retention",
            [
                sys.executable,
                "-B",
                str(candidate / "scripts/check_git_recording_retention.py"),
                "--manifest",
                str(
                    candidate / "docs/verification-evidence/git-recording-retention/provenance.json"
                ),
                "--gov-ce-supplement",
                "--exact-manifest",
                str(manifest_path),
                "--exact-manifest-sha256",
                pin,
            ],
        ),
        (
            "governance",
            [sys.executable, "-B", str(candidate / "scripts/check_agent_state.py"), "--json"],
        ),
        (
            "whitespace-cached",
            [
                sys.executable,
                "-B",
                str(candidate / "scripts/check_git_whitespace.py"),
                "--cached",
                "--json",
            ],
        ),
        (
            "whitespace-worktree",
            [
                sys.executable,
                "-B",
                str(candidate / "scripts/check_git_whitespace.py"),
                "--worktree",
                "--json",
            ],
        ),
        ("postflight", [*base_command, "--report", str(outputs / "postflight-report.json")]),
    ]
    exits = {}
    for label, command in commands:
        result = run(command, candidate, outputs, label)
        exits[label] = result.returncode
        assert sha((candidate / ".git/index").read_bytes()) == index_before, (
            "frozen raw index drift"
        )
    save(
        attempt / "result.json",
        {
            "manifest_sha256": pin,
            "manifest": str(manifest_path),
            "tree": json.loads(manifest_path.read_bytes())["tree"],
            "checks": exits,
            "raw_index_sha256": index_before,
            "canonical_entrypoints": "UNCHANGED",
            "status": "PASS" if not any(exits.values()) else "FAIL",
        },
    )
    return int(any(exits.values()))


if __name__ == "__main__":
    raise SystemExit(main())
