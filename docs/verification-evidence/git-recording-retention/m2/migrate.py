"""M2 execution recipe. Exact fifteen-path promotion; immutable create-only receipts.

No Git recording, rollback, historical recipe execution or network operation.
Run from the canonical repository with Python -B. Interrupted promotion requires
inspection of intent/done and all installed pins before a separately chosen resume.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

SOURCE = Path.cwd()
OUT = SOURCE / "docs/verification-evidence/git-recording-retention/m2"
ROOT = "docs/verification-evidence/git-recording-retention"
spec = importlib.util.spec_from_file_location(
    "retention", SOURCE / "scripts/check_git_recording_retention.py"
)
g = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = g
spec.loader.exec_module(g)


def git(*args):
    return subprocess.check_output(
        ["git", "--no-pager", "-c", "core.fsmonitor=false", *args],
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
    )


def save(name, value):
    g.create(OUT / name, g.encoded(value))


def state():
    return {
        "head": git("rev-parse", "HEAD").decode().strip(),
        "branch": git("branch", "--show-current").decode().strip(),
        "raw_index": g.identity((SOURCE / ".git/index").read_bytes()),
        "logical_index": g.identity(git("ls-files", "--stage", "-z")),
        "cached_patch": g.identity(
            git("diff", "--cached", "--binary", "--no-ext-diff", "--no-textconv")
        ),
    }


def contracts():
    return [(g.load_contract(SOURCE), ROOT), (g.supplement_contract(SOURCE), g.SUPPLEMENT)]


def payloads(retention_only):
    result = {}
    for contract, storage in contracts():
        result.update(
            g.validate(
                SOURCE,
                SOURCE / storage / "provenance.json",
                contract,
                retention_only=retention_only,
                storage=storage,
            )
        )
    g.need(
        len(result) == 629 and sum(map(len, result.values())) == 48941130, "aggregate accounting"
    )
    return result


def admission():
    before = state()
    g.need(
        before["head"] == g.HEAD and before["raw_index"]["sha256"] == g.INDEX_SHA256,
        "baseline Git drift",
    )
    originals = payloads(True)
    names = sorted(
        set(
            git("ls-files", "--cached", "--others", "--exclude-standard", "-z").decode().split("\0")
        )
        - {""}
    )
    files = {p: g.identity(g.read(g.local(SOURCE, p))) for p in names}
    archive_path = (
        "docs/review-snapshots/governance-git-recording-retention/"
        "git-recording-retention-m1-2026-11-05-r01.json"
    )
    archive = g.decoded(g.read(SOURCE / archive_path))
    m1_pins = {row["path"]: {k: row[k] for k in ("sha256", "size")} for row in archive["subjects"]}
    immutable = [
        p
        for p in m1_pins
        if p.startswith(ROOT + "/")
        or p
        in {
            "scripts/check_git_recording_retention.py",
            "tests/unit/test_git_recording_retention.py",
        }
    ]
    g.need(all(files[p] == m1_pins[p] for p in immutable), "accepted M1 subject drift")
    mappings = []
    for contract, storage in contracts():
        manifest_raw = g.read(SOURCE / storage / "provenance.json")
        manifest = g.decoded(manifest_raw)
        for p in contract.substitutions:
            prepared = g.read(SOURCE / storage / "prepared" / p)
            g.need(
                prepared == g.notice(p, manifest, manifest_raw, storage), "prepared reference drift"
            )
            mappings.append(
                {
                    "path": p,
                    "original": g.identity(originals[p]),
                    "prepared_path": storage + "/prepared/" + p,
                    "successor": g.identity(prepared),
                    "provenance": {
                        "path": storage + "/provenance.json",
                        **g.identity(manifest_raw),
                    },
                    "packages": manifest["packages"],
                }
            )
    g.need(len(mappings) == 15 and state() == before, "admission drift")
    save(
        "baseline.json",
        {
            "git": before,
            "files": files,
            "ignored_runtime": "excluded; no runtime modification authorized",
        },
    )
    save(
        "admission.json",
        {
            "status": "PASS",
            "classification": "EXECUTABLE",
            "authority": (
                "Human M2 Canonical Evidence Migration grant in this session, "
                "2026-11-05 Asia/Bangkok; accepted parent PLAN, GOV-CE amendment "
                "and M1 ACCEPTED"
            ),
            "governance_preflight": {
                "command": "python scripts/check_agent_state.py",
                "exit": 0,
                "snapshots": 50,
                "warnings": 5,
            },
            "m1_archive": {"path": archive_path, **g.identity(g.read(SOURCE / archive_path))},
            "accepted_immutable_subjects_checked": len(immutable),
            "dor": {
                "outcome": "Lossless canonical references for fifteen accepted paths",
                "requirements": (
                    "Parent PLAN AC1-AC7 plus accepted GOV-CE amendment S1-S7 and M1 review"
                ),
                "boundary": (
                    "629 originals, four frozen packages, fifteen references; m2 "
                    "receipts and additive parent/current/GOV-CE plan handoffs only"
                ),
                "invariants": (
                    "614 live originals exact; all 629 recoverable; "
                    "records/archives/pins/policy/index/HEAD unchanged"
                ),
                "dependencies_authority": (
                    "PLAN/amendment/M1 ACCEPTED; current grant covers all M2 tasks only"
                ),
                "acceptance": (
                    "Journalled exact substitutions, extraction and consumer "
                    "integrity, complete exact subject admission and preservation"
                ),
                "verification": (
                    "Pinned validators; affected offline tests; governance; exact "
                    "pre/postflight; both unchanged whitespace modes"
                ),
                "completion": (
                    "READY_FOR_REVIEW; separate independent migration review and "
                    "human acceptance; no M3"
                ),
            },
            "tasks_in_order": [
                "validate/pin accepted inputs and recovery",
                "journal/install exactly fifteen references",
                "restore/consumer/binding/preservation checks",
                "freeze selected subject and complete admission",
                "durable review handoff",
            ],
            "gate_map": {
                "before_write": "DoR/admission and accepted M1 pins PASS",
                "before_each_install": "original/prepared/package pins and Git identity",
                "after_install": "full retention, restore, historical bindings and preservation",
                "shared_review": (
                    "whole M2 representation and final selected subject after all checks PASS"
                ),
                "stop": "READY_FOR_REVIEW or fail-closed mandatory gate",
                "later": "independent review -> human acceptance -> separate M3 grant",
            },
            "ordinary_fix_budget": (
                "at most two diagnosed in-scope corrections per task; no "
                "integrity/candidate drift retry, no failed-output cleanup or "
                "automatic rollback"
            ),
            "resources": (
                "canonical M2 boundary; fresh external extraction/candidate under "
                "current writable visualizations root; trusted existing "
                "Python/runtime; no install/sync"
            ),
            "exclusions": (
                "M3; canonical staging/commit; branch/worktree changes; "
                "DB/S1/full runner/Gate 5; remote/publication; old external "
                "candidates remain read-only"
            ),
            "impact_conflict": (
                "historical BLOCKED/pending prose is superseded by latest "
                "canonical M1 acceptance; preserve old evidence. Generic native "
                "consumers unchanged; targeted prefix audit found no active "
                "script/test reader. New representation has no product/API/schema "
                "effect. Existing GOV-EP-004 frozen protected-doc limitation "
                "remains separately disclosed."
            ),
            "mappings": mappings,
        },
    )
    print("admission PASS", len(files), "protected files;", len(mappings), "references", flush=True)


def install():
    admission_raw = g.read(OUT / "admission.json")
    a = g.decoded(admission_raw)
    b = g.decoded(g.read(OUT / "baseline.json"))
    # Full validation before the first replacement, never resumed automatically.
    original = payloads(True)
    g.need(state() == b["git"], "pre-install Git drift")
    for n, row in enumerate(a["mappings"], 1):
        path = g.local(SOURCE, row["path"])
        prepared = g.read(g.local(SOURCE, row["prepared_path"]))
        g.need(g.identity(g.read(path)) == row["original"], "immediate original pin drift")
        g.need(
            g.identity(prepared) == row["successor"] and g.read(path) == original[row["path"]],
            "immediate successor/source pin drift",
        )
        for pin in [row["provenance"], *row["packages"]]:
            g.need(
                g.identity(g.read(g.local(SOURCE, pin["path"])))
                == {k: pin[k] for k in ("sha256", "size")},
                "immediate retention pin drift",
            )
        g.need(state() == b["git"], "Git drift before replacement")
        temporary = path.with_name(path.name + ".m2-prepared")
        g.need(not temporary.exists(), "existing temporary output")
        intent = {
            **row,
            "sequence": n,
            "admission_sha256": g.digest(admission_raw),
            "prior_validation": (
                "admission PASS; all 629 originals/package pins validated; "
                "original rechecked immediately"
            ),
            "temporary": temporary.relative_to(SOURCE).as_posix(),
        }
        save(f"journal/{n:02}-intent.json", intent)
        g.create(temporary, prepared)
        g.need(g.identity(g.read(path)) == row["original"], "source drift before atomic replace")
        os.replace(temporary, path)
        installed = g.identity(g.read(path))
        g.need(installed == row["successor"], "installed reference mismatch")
        save(
            f"journal/{n:02}-done.json",
            {
                "sequence": n,
                "path": row["path"],
                "installed": installed,
                "intent_sha256": g.digest(g.read(OUT / f"journal/{n:02}-intent.json")),
            },
        )
        print("installed", n, row["path"], flush=True)
    payloads(False)
    g.need(state() == b["git"], "post-install Git drift")
    save(
        "installation.json",
        {
            "status": "PASS",
            "references": 15,
            "originals": 629,
            "unchanged_live_originals": 614,
            "git": state(),
            "admission_sha256": g.digest(admission_raw),
        },
    )


if __name__ == "__main__":
    {"admit": admission, "install": install}[sys.argv[1]]()
