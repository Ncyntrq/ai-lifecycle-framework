"""Add current integration evidence without changing historical plan/handoff bytes."""

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKET = Path(__file__).resolve().parent
operations = json.loads((PACKET / "edits.json").read_text(encoding="utf-8"))
marker = "gov-ce-wp-integration-20261105"


def add(rel, body):
    raw = (ROOT / rel).read_bytes()
    assert marker.encode() not in raw, (rel, "Do not replay handoff")
    pos = raw.index(b"\n") + 1
    newline = b"\r\n" if raw[:pos].endswith(b"\r\n") else b"\n"
    text = ("\n<!-- " + marker + ":start -->\n" + body.strip()
            + "\n<!-- " + marker + ":end -->\n")
    addition = text.encode("utf-8").replace(b"\n", newline)
    # Include the unique title in the replacement for an unambiguous inverse.
    old = raw[:pos]
    new = old + addition
    operations.append({"path": rel, "old_base64": base64.b64encode(old).decode(),
                       "new_base64": base64.b64encode(new).decode()})
    (PACKET / "edits.json").write_text(json.dumps(operations, indent=2) + "\n", encoding="utf-8")
    (ROOT / rel).write_bytes(new + raw[pos:])


add("docs/plans/gov-ce-001-work-package-amendment.md", """
## Current P1–P6 integration package — 2026-11-05 (Asia/Bangkok)

**IMPLEMENTED; READY_FOR_REVIEW only after the required offline checks below PASS.**
The amendment specification remains ACCEPTED. The current human grant separately
authorizes the entire P1–P6 integration Work Package and in-scope self-check/fixes:

> Tôi ủy quyền triển khai toàn bộ P1–P6 của GOV-CE-001 Work Package Amendment đã ACCEPTED.
>
> Tích hợp vào canonical repository governance, thực hiện liên tục cả Work Package, tự kiểm thử và khắc phục trong phạm vi được duyệt.
>
> Kiểm tra tương thích, preservation và khả năng resume. Dừng tại READY_FOR_REVIEW cho toàn bộ Work Package, không review từng task nhỏ.
>
> Chưa runtime pilot ngoài phạm vi, M2/M3, Git recording, Gate 5 hoặc publication. SECURITY HOLD ACTIVE.

This current disposition supersedes older inactive/pending-integration-grant prose
below and in historical handoffs. Those bytes remain intact as accepted proposal
and historical operation evidence. [The protocol](../agent/continuous_execution.md)
is the single active P1–P5 process definition. This block implements P6's separate
adoption/integration sequence; it does not change the accepted proposal clauses.
Integration review and human completion acceptance remain pending for new contents.

### Integration envelope and Definition of Ready

| Element | Current evidence / boundary |
| --- | --- |
| Outcome | Integrate accepted P1–P6 coherently into canonical governance; one whole-package READY_FOR_REVIEW stop. |
| Requirements | Accepted amendment clauses/adoption map below; independent proposal review and recorded human acceptance; current implementation grant quoted above; AGENTS/PLANS and linked task/review contracts. |
| Boundary | The 13 documents in the [baseline](../verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json), plus this new offline evidence packet. Protocol, contracts, routing, bounded summaries and additive canonical/derived handoffs only. |
| Invariants | Existing task ownership/statuses, eight-element readiness, exact operations/resources/retries, mandatory gates, review independence/current v2 schema, historical evidence and SECURITY HOLD. |
| Preconditions | Accepted proposal/review/acceptance inspected; separate integration authority above; startup Git/canonical inspection and governance integrity PASS (exit 0). No missing implementation specification or interim child acceptance dependency. |
| Acceptance | Complete P1–P6 mapping below, coherent active routing, positive/negative static cases and protected bytes/index/HEAD/branch preserved. No runtime capability claims from static checks. |
| Verification | Offline document/link/anchor/whitespace/scenario/navigation checks; full baseline raw-byte preservation and final governance checker. Required failure prevents verified handoff. No application runner/tests, DB, S1 retry or external rehearsal/pilot. |
| Completion | P1 -> P2 -> P3 -> P4 -> P5 -> P6, with concise impact deltas and one permitted shared review subject. Stop READY_FOR_REVIEW for distinct independent review; separate recording/acceptance/Git gates remain. |

No independent parallel lane is selected; there is one serial writer. Each clause
is ready through the accepted specification and shared contracts. P1–P5 policy
integration needs no intermediate independent acceptance before P6 handoff; the
current grant names the entire package and its common review boundary. No existing
task review gate is relocated. Supporting evidence recipes verify documentation
only; they introduce no production checker, permission engine, adapter or schema.

### Integration Impact & Conflict Analysis and coverage / gate map

| Child / source | Result, paths and transition delta | Required verification / gate |
| --- | --- | --- |
| P1 admission | Protocol adds bounded package/child mapping, gate map and per-child readiness; task contract, workflow, AGENTS/PLANS/project navigation link it. Default one milestone survives. | Offline source/anchor/scenario QA; common integration review, then human completion. |
| P2 failures/dependencies | Protocol preserves ordinary in-scope correction, expected RED, strict integrity stops and permitted independent-lane conditions; workflow/contract align. No retry/resource expansion. | Positive/negative failure/dependency scenarios; common boundary. |
| P3 shared review | Protocol defines all grouping conditions; review contract/loop link complete constituent coverage and no moved mandatory gates. Correct only the two active new-record v1 references to v2; historical pilot/report v1 text stays exact. | Coverage/gate/independence cases and existing archived bindings; common boundary. |
| P4 resume | Canonical grant/identity and additive current/stage/setup pointers identify this exact package and next independent review. Protocol/routing specify partial effects, spent retries and short prompts. | Fresh on-disk file reconstruction and interruption cases; static only; common boundary. |
| P5 orchestration | Protocol uses serial baseline, host-dependent capability/authority limits and separately granted runtime-pilot requirements. Session-specific slot observations remain historical proposal evidence, not portable policy. | Capability/delegation/Goal/thread/pilot negative cases; no actual runtime pilot; common boundary. |
| P6 integration | Accepted clause bytes, finalized reviews/archives, retention M1/tools/packages/references and the original fixed GOV-CE bundle remain protected. New packet, explicit current grant, canonical-first handoff and full package review subject. | Final governance integrity, baseline/reversible-edit inventory, Git identity, content hashes; READY_FOR_REVIEW ends this operation. |

Compatibility: no product/domain/module/state/transaction/schema/dependency or
taskboard change. No migration/recovery operation is applicable. Canonical M1
ACCEPTED controls over older BLOCKED prose; no M1 rerun/rebind is claimed. The
accepted proposal's three non-blocking notes remain respected: separate integration
authority now exists; runtime pilots remain excluded; recording stays separate.
Old review PASS covers archived historical bytes only; changed integration paths
require this new package review. No frozen subject, evidence manifest or retention
membership is expanded to include this packet.

### Integration Progress

- [x] Reconstruct accepted proposal, actual grant, readiness and common gate map.
- [x] Capture 2,088-file pre-edit baseline and 13 raw subject originals; index has no staged changes.
- [x] Integrate P1–P5 into the single protocol and align active consumers/record version references.
- [x] P6: add canonical integration evidence before derived pointers; preserve historical text.
- [ ] Complete final offline QA/governance and record the evidence-backed READY_FOR_REVIEW disposition.
- [ ] Distinct independent review of the entire integration package (not requested/executed here).
- [ ] Separately authorized review recording and human completion acceptance.

### Integration Surprises & Discoveries / Decision Log

2026-11-05: Startup checker PASS completed after canonical inspection; derived
state was not used as authority while it ran. Two active operational v1 references
lagged the current v2 contract; historical pilot occurrences are intentionally
preserved. Use exact byte-span edits plus additive handoffs and a separate packet,
so accepted proposal/archive/M1 evidence stays recoverable without rebinding.
No delegation, new Goal/chat, background automation or cross-tool dispatch occurs.

### Integration verification and durable outcome

Commands, native exits, actual counts, subject hashes and limitations are retained
once in the [integration evidence README](../verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md)
and its QA reports. Baseline: `main`, full HEAD
`d5f1df91570438b9b79e654d3ddabf8ff8c2637f`, raw index SHA-256
`d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73`.
The packet records the complete uncommitted subject separately from HEAD.
No retry-limited product/resource check was attempted or consumed; no uncertain
external effects exist. In an interruption, compare current bytes with baseline,
edit spans and retained QA before replaying anything; recipes are one-use evidence.

Next safe operation after verified READY_FOR_REVIEW: a distinct reviewer performs
one read-only review of this entire P1–P6 integration subject and evidence. A short
“Tiếp tục Work Package GOV-CE-001.” at that stop reports the review gate; it does
not resume authoring, self-review, migrate M2/M3 or renew any retry. Review recording
and human acceptance require their own actual instructions. Git recording, Gate 5,
canonical S1/DB and publication remain unexecuted and unauthorized. Accepted setup,
accepted amendment specification and retention M1 remain ACCEPTED for historical
scopes. **SECURITY HOLD ACTIVE.**
""")

add("docs/plans/continuous-execution-governance.md", """
## Current P1–P6 Work Package integration — 2026-11-05

Historical setup remains ACCEPTED. The separate accepted amendment now has an
explicit whole-package integration grant; its [canonical integration envelope](gov-ce-001-work-package-amendment.md#current-p1p6-integration-package--2026-11-05-asiabangkok)
owns new contents, verification and the single READY_FOR_REVIEW stop.
[Active protocol](../agent/continuous_execution.md) contains P1–P5; P6 adoption,
preservation and handoff are in the amendment plan. Older inactive/pending-grant
prose below describes earlier operations. No historical PASS extends to new bytes.
Independent integration review and human completion acceptance remain pending.
Retention M1 remains ACCEPTED; no M2/M3, canonical migration, Git recording,
Gate 5, S1/DB or publication. SECURITY HOLD ACTIVE.
""")

for rel, plan, protocol, evidence in [
    ("docs/current.md", "plans/", "agent/continuous_execution.md", "verification-evidence/"),
    ("docs/agent/current_stage.md", "../plans/", "continuous_execution.md", "../verification-evidence/"),
]:
    add(rel, f"""
## Current GOV-CE-001 P1–P6 integration — 2026-11-05 (Asia/Bangkok)

DERIVED NAVIGATION ONLY: [canonical amendment integration]({plan}gov-ce-001-work-package-amendment.md#current-p1p6-integration-package--2026-11-05-asiabangkok)
records the human's entire-package implementation/self-verification grant and
one common READY_FOR_REVIEW stop. P1–P5 are integrated into the [protocol]({protocol});
P6 records adoption, preservation and canonical-first handoff. See [evidence]({evidence}GOV-CE-001-WP-INTEGRATION-20261105/README.md)
for actual final checks and content identity. Integration implementation exists;
READY_FOR_REVIEW requires those checks PASS. Older inactive/pending-grant entries
below are historical; accepted setup/amendment and retention M1 remain ACCEPTED.

Next operation at READY_FOR_REVIEW: one distinct reviewer reviews the whole P1–P6
package read-only. Short resume prompts report that gate; they do not authorize
self-review, recording or human acceptance. No runtime pilot, M2/M3, canonical
migration, Git recording, Gate 5, S1/DB or publication. SECURITY HOLD ACTIVE.
""")
print(json.dumps({"handoffs_added": 4, "edit_operations_total": len(operations)}))
