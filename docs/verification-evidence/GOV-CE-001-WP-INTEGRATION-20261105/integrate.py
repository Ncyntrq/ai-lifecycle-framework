"""One-use, baseline-bound documentation integration recipe; not runtime tooling."""

import base64
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKET = Path(__file__).resolve().parent
baseline = json.loads((PACKET / "baseline.json").read_text(encoding="utf-8"))
originals = {
    rel: (PACKET / saved).read_bytes()
    for rel, saved in baseline["subjects"].items()
}
pending = dict(originals)
operations = []


def replace(rel, old, new):
    # Respect mixed historical line endings: replace exact UTF-8 byte spans only.
    raw = pending[rel]
    old = old.encode("utf-8")
    new = new.encode("utf-8")
    if raw.count(old) != 1 and b"\n" in old:
        old = old.replace(b"\n", b"\r\n")
        new = new.replace(b"\n", b"\r\n")
    assert raw.count(old) == 1, (rel, old[:100])
    pending[rel] = raw.replace(old, new, 1)
    operations.append({
        "path": rel,
        "old_base64": base64.b64encode(old).decode(),
        "new_base64": base64.b64encode(new).decode(),
    })


def insert_before(rel, anchor, content):
    replace(rel, anchor, content.rstrip() + "\n\n" + anchor)


def block(rel, title, content):
    raw = pending[rel]
    match = re.search(rb"<!-- gov-ce-001:start -->.*?<!-- gov-ce-001:end -->", raw, re.S)
    assert match, rel
    old = match.group().decode("utf-8")
    newline = "\r\n" if "\r\n" in old else "\n"
    new = "\n".join([
        "<!-- gov-ce-001:start -->", "## " + title, "", content.strip(),
        "<!-- gov-ce-001:end -->",
    ]).replace("\n", newline)
    replace(rel, old, new)


amendment = originals["docs/plans/gov-ce-001-work-package-amendment.md"].decode("utf-8")


def clause(number):
    text = amendment.replace("\r\n", "\n")
    return text.split(f"### P{number} — ", 1)[1].split("\n### P", 1)[0].strip()


protocol = "docs/agent/continuous_execution.md"
insert_before(protocol, "## Phase and milestone execution envelope", """
The accepted [Work Package amendment](../plans/gov-ce-001-work-package-amendment.md)
is integrated here under its separate P1–P6 implementation grant. P1–P5 below
define the active process; P6 integration evidence and the package's pending
independent review remain in that canonical plan. Historical setup acceptance
does not accept changed integration contents or authorize a future operation.
""")
insert_before(protocol, "## Impact & Conflict Analysis", "### P1 — " + clause(1))
insert_before(protocol, "## Independent Review and Human Gates", "## P2 — " + clause(2))
insert_before(protocol, "## Durable Handoff and short-prompt resume", "### P3 — " + clause(3))
insert_before(protocol, "The setup subject, actual grant, compatibility analysis, checks and pending review", """
### P4 — Compact package resume

Use the handoff fields above for the whole package, including spent retries,
completed and partial effects, full HEAD/index/subject identity and the exact
next safe operation. A task transition needs only a concise Impact & Conflict
Analysis delta unless requirements, effects, resources or authority change.
Do not rewrite frozen subjects to update navigation; identify new coverage.

| Short prompt | Required package route |
| --- | --- |
| “Tiếp tục Work Package X.” / “Continue Work Package X.” | Resolve X, Git/partial effects, canonical grant/gate map, then ready eligible work until the next required stop. Missing transition/resource authority is reported. |
| “Tiếp tục phần đang làm.” | Confirm the unique canonical operation/role. At READY_FOR_REVIEW report independent review pending; do not resume authoring or self-review. |
| “Review amendment GOV-CE-001.” | A distinct reviewer resolves the exact current subject and performs read-only review; the author cannot become independent by changing roles. |
| “Sửa theo review.” | Resolve bound findings, execute only authorized remediation and affected checks, then stop for independent re-review. |
| “Tiếp tục M2.” after accepted retention M1 | Report the missing separate M2 grant; neither M1 acceptance nor package policy authorizes migration. |

If instructions were not loaded, explicitly bootstrap: “Đọc AGENTS.md, làm theo
startup và tiếp tục Work Package X trong quyền hiện hành.” Ask once only if
several materially different targets remain. Inspect actual effects and ownership
before replaying any interrupted command; uncertain DB/external writes stop for
reconciliation. Resume renews no spent retry and reverses no explicit stop.

## P5 — Practical orchestration contract

Distinguish policy permission, exposed capability and demonstrated execution.
The portable baseline is one active agent executing serially inside its granted
package, with durable handoff at interruption. Markdown is neither a scheduler
nor an installed adapter; a final response promises no unattended execution.

| Surface | Authority and evidence limit |
| --- | --- |
| Active turn and local tools | Use only currently exposed capabilities within actual grants. Session, context and time limits may interrupt work; persist the next safe action. |
| Subagents | Availability and slot counts depend on the host/session. Explicit delegation authority is required; coordinate shared-file ownership. An author/fixer cannot supply independent review of its changes. |
| Desktop chats/threads | Creation, messaging, handoff and checkout effects retain their own explicit authority and host restrictions. Tool availability supplies none. |
| Optional persistent Goals | Create only under explicit user intent and exposed tool contracts. Goal support creates no repository permission beyond the gate map. |
| Codex and Antigravity | Use the same repository bootstrap/resume contracts. File presence proves neither automatic discovery nor native cross-tool or unattended handoff. |
| Offline checker | Integrity only; it proves neither task readiness, authority, gate scheduling, reviewer independence nor orchestration. |

A future runtime pilot requires a separate bounded grant: named tool/version,
fresh session and instruction-discovery mode, disposable local subject/resource
limits, interruption point, before/after identities, resumed next action,
expected gate and observed transcript/command evidence. Exercise ordinary resume,
missing grant, reviewer independence and spent retries separately. No ungranted
product, retention M2/M3, DB or publication action may serve as a pilot. Static
scenario checks do not establish fresh-session or cross-tool execution.
""")

block("docs/agent/task_execution_contract.md", "Continuous execution interpretation", """
For an explicitly granted Work Package / Phase, apply [package admission (P1)](continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary), [failure/dependency boundaries (P2)](continuous_execution.md#p2--execution-ordinary-failures-and-dependencies) and [shared review criteria (P3)](continuous_execution.md#p3--consolidated-review-checkpoints) within this contract. Each child still needs all eight readiness elements, actual operations/resources and satisfied gates; an unready IMPLEMENT request retains zero subject edits and no automatic planning. Supporting edits must pass P2's boundary tests. Continue eligible work to the granted shared boundary without pausing for every small task; a blocked child permits only already allowed independent lanes. Default remains one authorized milestone without broader transition coverage. Impact & Conflict Analysis and durable evidence remain in existing canonical task/ExecPlan locations. No new states, acceptance or permission authority; READY_FOR_REVIEW ends the implementer operation.
""")

workflow = "docs/plans/execution-workflow.md"
replace(workflow,
    '6. Select the earliest unfinished task in the **explicitly authorized milestone\n   scope**, in taskboard order, whose dependencies and approval gates are satisfied.',
    '6. Select the earliest eligible unfinished task in the **explicitly authorized\n   scope**, in canonical order, whose dependencies and approval gates are satisfied.\n   For a broader Work Package / Phase, first apply [P1 admission and gate mapping](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary); otherwise the scope remains one authorized milestone.')
replace(workflow, "## Execution loop within one authorized milestone", "## Execution loop within one authorized milestone\n\nThis remains the default scope. A broader explicit Work Package / Phase grant\nuses the same loop under [P1–P3](../agent/continuous_execution.md), including\nper-child readiness, canonical order, affected checks and a permitted shared\nreview boundary. No existing mandatory review/acceptance dependency is moved.")
replace(workflow,
    '   absent DB/destructive-operation authority or the authorized milestone boundary.\n   Do not automatically start another milestone. A task list is not blanket consent.',
    '   absent DB/destructive-operation authority or the granted stop boundary.\n   Crossing a milestone requires explicit surviving transition coverage and all\n   intervening gates satisfied. Handle ordinary failures and independent blocked\n   lanes under [P2](../agent/continuous_execution.md#p2--execution-ordinary-failures-and-dependencies); never bypass a dependency. A task list is not blanket consent.')
replace(workflow, "only a new bound v1 record and checker validation.", "only a new bound v2 record/durable archive and checker validation.")
block(workflow, "Continuous execution extension", """
Use the [single P1–P5 process definition](../agent/continuous_execution.md) for bounded Work Package / Phase execution within this workflow. The default remains one authorized milestone. A shared review checkpoint requires P3's canonical gate map, complete constituent coverage and stable reviewable contents; an unresolved blocking constituent prevents shared PASS. The author stops READY_FOR_REVIEW for a distinct reviewer. [The amendment plan](gov-ce-001-work-package-amendment.md) records P6 integration separately from accepted historical setup and retention M1. No product work, delegation, Git recording, DB execution or PUB-V01 Gate 5 is granted by this process.
""")

block("docs/agent/review_loop.md", "Continuous execution boundaries", """
Apply [P3 shared-package review criteria](continuous_execution.md#p3--consolidated-review-checkpoints) at a canonically permitted shared checkpoint. Its report maps every task/criterion to changed paths, executed checks, findings and its closure rule; preserve required earlier review/acceptance dependencies. Any blocking constituent prevents shared PASS. A READY_FOR_REVIEW stop leaves one bounded stable subject for a distinct reviewer; self-checks supply no independent verdict. Record only under separate write authority and the existing [v2 durable archive convention](../reviews/README.md#binding-schema-v2-and-durable-archives), without extending predecessor bindings or changing schema. Human acceptance, authorized canonical state updates and Git/resource/publication grants remain separate. Changed review coverage needs affected verification and independent re-review.
""")
insert_before("docs/agent/review_contract.md", "## Verdicts and findings", """
### Shared Work Package review scope

Use [P3 consolidated checkpoint criteria](continuous_execution.md#p3--consolidated-review-checkpoints)
only when the canonical gate map or existing policy permits grouping. Map each
constituent task/criterion to paths, executed verification, outstanding findings
and its own closure/acceptance rule. Inspect all relevant diffs and requirements;
do not postpone a mandatory review/acceptance dependency. Split at a genuine risk,
ownership, reviewability or mandatory acceptance boundary. Any blocking constituent
prevents shared PASS; accepted historical scopes retain their identified evidence.
The same independence, three verdicts, separate recording authority and current
v2 schema apply. Grouped review creates no grouped automatic human acceptance.
""")

routing = "docs/agent/task_routing.md"
replace(routing, "separately authorized new v1 evidence record", "separately authorized new v2 evidence record and durable archive")
block(routing, "Work Package, Phase and milestone continuation", """
Named “Tiếp tục Work Package X.” / “Continue Work Package X.” and phase resume use [P1 admission](continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary) and [P4 durable resume](continuous_execution.md#p4--compact-package-resume) after canonical operation/target resolution. Reconstruct the surviving grant, child order, gate map, partial effects, content identity, spent retries and exact next safe action. Apply per-child readiness and P2 failure/dependency limits; continue only eligible covered work. Default remains one authorized milestone unless broader transitions are expressly granted. At READY_FOR_REVIEW report the independent-review gate; do not restart authoring, self-review or acceptance. Tool changes and short prompts add no authority. For P1–P6 integration resolve the [canonical amendment plan](../plans/gov-ce-001-work-package-amendment.md); historical [setup](../plans/continuous-execution-governance.md) remains accepted for its own scope.
""")

block("AGENTS.md", "Continuous execution governance", """
For an explicitly authorized Work Package / Phase, apply [Continuous Execution Governance](docs/agent/continuous_execution.md): admit the package and gate map, preserve per-child readiness and canonical order, handle ordinary in-scope failures/dependencies, and continue eligible work to the permitted shared review boundary. Default remains one authorized milestone without broader transition authority; mandatory review/human gates and explicit stops remain binding. Keep Impact & Conflict Analysis and Durable Handoff in existing canonical task/ExecPlan evidence. Short prompts and switching Codex/Antigravity add no authority. [GOV-CE-001 setup](docs/plans/continuous-execution-governance.md) and its [P1–P6 amendment integration](docs/plans/gov-ce-001-work-package-amendment.md) retain separate historical acceptance and current review scope. No Git recording, Gate 5 or publication; SECURITY HOLD ACTIVE.
""")
block(".agent/PLANS.md", "Continuous execution and durable handoff", """
For explicitly authorized Work Package / Phase execution, use [P1–P5 Continuous Execution Governance](../docs/agent/continuous_execution.md) within existing task/workflow contracts. Record package outcome, child order, actual transition/resource grants, exclusions, gate map/shared review subject, per-child readiness and exact stop in the active canonical plan. Default remains one authorized milestone without broader coverage. Use concise impact deltas, affected verification and bounded ordinary-failure correction; no missing gate, retry or permission is implied. At interruption preserve full Git/subject identity, partial effects, spent retries and next safe operation before updating pointers. Shared review requires P3 coverage and independence. This adds no state store, runtime service or permission and does not open PUB-V01 Gate 5.
""")
block("docs/agent/project_context.md", "Continuous execution navigation", """
[Continuous Execution Governance](continuous_execution.md) is the single process definition for package admission, bounded continuation/failure handling, valid shared review and durable resume (P1–P5). [GOV-CE-001](../plans/continuous-execution-governance.md) preserves accepted setup evidence; the [accepted amendment and P6 integration plan](../plans/gov-ce-001-work-package-amendment.md) owns only this integration package and actual grant/state. Neither changes product/publication boards or retention M1 acceptance. Default remains one authorized milestone unless broader transitions are granted; all mandatory gates hold. Codex/Antigravity share startup/resume contracts; automatic discovery and cross-tool runtime handoff remain unproven without a separately authorized pilot.
""")

# All recipes are prepared before any subject write; interruption is reconciled
# against baseline + operations, never by blindly replaying this recipe.
for rel, raw in originals.items():
    assert (ROOT / rel).read_bytes() == raw, (rel, "baseline drift")
assert not (PACKET / "edits.json").exists(), "Do not replay integration"
(PACKET / "edits.json").write_text(json.dumps(operations, indent=2) + "\n", encoding="utf-8")
for rel, raw in pending.items():
    if raw != originals[rel]:
        (ROOT / rel).write_bytes(raw)
print(json.dumps({"changed": [p for p in pending if pending[p] != originals[p]],
                  "operations": len(operations), "role": "implementer"}, indent=2))
