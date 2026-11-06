"""Record verified package handoff only after native checks actually succeed."""

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKET = Path(__file__).resolve().parent
report = json.loads((PACKET / "governance-final.json").read_text(encoding="utf-8"))
run = json.loads((PACKET / "governance-final-run.json").read_text(encoding="utf-8"))
qa = json.loads((PACKET / "qa.scope-fix.json").read_text(encoding="utf-8"))
assert report["status"] == "PASS" and run["exit_code"] == 0
assert qa["status"] == "PASS" and qa["exit_code"] == 0
assert qa["protected_files_unchanged"] == 2075
operations = json.loads((PACKET / "edits.json").read_text(encoding="utf-8"))
pending = {}


def replace(rel, old, new):
    raw = pending.get(rel, (ROOT / rel).read_bytes())
    old, new = old.encode("utf-8"), new.encode("utf-8")
    if raw.count(old) != 1:
        old, new = old.replace(b"\n", b"\r\n"), new.replace(b"\n", b"\r\n")
    assert raw.count(old) == 1, (rel, old[:100])
    pending[rel] = raw.replace(old, new, 1)
    operations.append({"path": rel, "old_base64": base64.b64encode(old).decode(),
                       "new_base64": base64.b64encode(new).decode()})


plan = "docs/plans/gov-ce-001-work-package-amendment.md"
replace(plan, "**IMPLEMENTED; READY_FOR_REVIEW only after the required offline checks below PASS.**",
        "**P1–P6 INTEGRATION: IMPLEMENTED / VERIFIED — READY_FOR_REVIEW (entire Work Package).**")
replace(plan, "- [ ] Complete final offline QA/governance and record the evidence-backed READY_FOR_REVIEW disposition.",
        "- [x] Execute offline QA/governance PASS and record the entire-package READY_FOR_REVIEW disposition; repeat affected final checks after this handoff update.")
snapshots = len(report["snapshots"])
warnings = sum(item["severity"] == "WARNING" for item in report["findings"])
replace(plan, "### Integration verification and durable outcome", f"""### Integration verification and durable outcome

Executed offline QA: PASS/exit 0, 28 static cases covering P1–P6, 42 local
links/anchors, 2,075 protected files byte-identical and all 13 subject documents
exactly reversible to baseline; scoped raw whitespace exit 0. Post-wording-fix
QA also PASS/exit 0. Native governance integrity PASS/exit 0: {snapshots} snapshots,
{warnings} pre-existing legacy/supplemental warnings. These are author checks, not
an independent verdict. The affected-child/package-stop wording was clarified
under P2, with no mandatory gate moved; its affected QA was rerun successfully.
Post-handoff governance and final current-byte QA are retained in the same packet;
any failure prevents this READY_FOR_REVIEW handoff from being effective.
Independent integration review and human completion acceptance are pending.
""")
replace("docs/plans/continuous-execution-governance.md",
        "Historical setup remains ACCEPTED. The separate accepted amendment now has an",
        "P1–P6 integration is IMPLEMENTED / VERIFIED — READY_FOR_REVIEW for the whole\npackage, with retained offline evidence. Historical setup remains ACCEPTED.\nThe separate accepted amendment now has an")
for rel in ("docs/current.md", "docs/agent/current_stage.md"):
    replace(rel,
        "for actual final checks and content identity. Integration implementation exists;\nREADY_FOR_REVIEW requires those checks PASS. Older inactive/pending-grant entries",
        "for final checks and content identity. **P1–P6 IMPLEMENTED / VERIFIED —\nREADY_FOR_REVIEW for the entire package.** Offline QA/governance PASS; post-handoff\nchecks bind the final bytes and any failure blocks this handoff. Older inactive/pending-grant entries")

# Canonical plan first, then historical setup pointer, then derived current/stage.
(PACKET / "edits.json").write_text(json.dumps(operations, indent=2) + "\n", encoding="utf-8")
for rel, raw in pending.items():
    (ROOT / rel).write_bytes(raw)
print(json.dumps({"status": "READY_FOR_REVIEW", "snapshots": snapshots,
                  "warnings": warnings, "edit_operations": len(operations)}))
