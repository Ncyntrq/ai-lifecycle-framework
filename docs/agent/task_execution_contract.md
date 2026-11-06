# Task execution contract

Normative interpretation rules for the existing [execution workflow](../plans/execution-workflow.md).
This contract owns no product task state, roadmap or authorization ledger. Follow
[AGENTS.md](../../AGENTS.md), [.agent/PLANS.md](../../.agent/PLANS.md), explicit human
scope and the unchanged [authority hierarchy](project_context.md#authority-and-routing):
4.2B taskboard, checkpoint ExecPlan, accepted ADRs within architecture scope,
higher-level plans, current handoff, project context, then derived current stage.
Task status cannot override accepted architecture. B2 governance work is separate
from product milestones unless the canonical product board explicitly includes it.

## Resolve the requested action

Natural-language Vietnamese and English require no special syntax. Resolve intent
and scope from the prompt, current session and canonical repository evidence; do
not require the human to restate known context. Identify a qualified task reference
(checkpoint + canonical task ID + approved slice, if any), or a uniquely bounded
non-product scope with its actual authorization source. Never invent an ID/mapping.

Inspect Git/current context and the selected task's dependencies, allowed scope,
acceptance rules and authorization ledger before editing. Classify the requested
action using the following rules; restrictions can coexist and always constrain
execution. TODO, a filename, a plan checkbox or an implementer report is not a grant.

| Class | Required interpretation and action |
| --- | --- |
| EXECUTABLE | All must hold: unique task/slice or bounded scope; all eight [Definition of Ready](#definition-of-ready) elements resolved; actual implementation grant; satisfied canonical prerequisites/dependencies; no blocker for that action; operation within current user authority; scope is not a rollup, acceptance or planning placeholder. Proceed only within the grant. |
| PLACEHOLDER / ROLLUP | Never implement the placeholder directly. Locate approved atomic children and select only an explicitly authorized, executable child under the existing selection rule. A rollup request alone grants no child implementation. If none is eligible, report the missing decomposition/mapping, authorization or blocker and stop. |
| BLOCKED | Cite the blocking evidence and exact unblock condition. Do not assume it away or implement dependent work speculatively. A separate bounded diagnosis/remediation grant may address the blocker while the task remains BLOCKED; it does not authorize normal implementation or advancement. |
| PLANNING-ONLY | Specification/decomposition is the required next operation, not permission to perform it. Execute only when planning was separately requested, within that grant. Proposed slices and accepted plans do not themselves authorize code, tests outside that scope or canonical task creation. An IMPLEMENT request for an incomplete specification stops without edits. |
| REVIEW-ONLY | Inspect requirements, actual contents/diff and permitted verification; report under the [review contract](review_contract.md). No implementation fixes or task-state writes. Repository review-record authoring also needs its own documentation scope. |
| AMBIGUOUS | Canonical evidence cannot uniquely resolve materially different tasks/slices, actions or conflicting requirements. Report the exact conflict; ask one concise question only for a decision the repository cannot determine. Do not choose by guesswork or ask an open-ended scope question for a known specification gap. |

Use the workflow's earliest eligible task rule only inside the explicitly granted
milestone range. An exact task request does not authorize a substitute task. A
blocked task is not permission to jump to later work. Continue eligible sequential
work within an existing grant without requesting permission for every atomic step.

## Definition of Ready

Task identity and task execution readiness are separate. An ID, roadmap position,
TODO label, apparently satisfied dependencies or an implementation verb proves
neither readiness nor authorization. This rule applies equally to product and
governance tasks, including bounded tasks outside the product board.

Before subject edits, a fresh implementer must resolve all eight elements from
the canonical task and its authoritative links, without previous chat history:

| Element | Required evidence |
| --- | --- |
| 1. Objective / expected outcome | The observable result and purpose of this task. |
| 2. Authoritative requirements | Requirements or source links identifying the governing task sections, accepted decisions and applicable contracts. |
| 3. Change boundary and exclusions | Bounded package/module, directory, subsystem, artifact type or semantic scope, with material exclusions. An exhaustive file list is not universally required; supporting files may be discovered inside this boundary. Honor exact path restrictions where explicitly imposed. |
| 4. Behavioral invariants / functional requirements | Required behavior, constraints and relevant negative cases; for governance, required agent/operation behavior and role boundaries. |
| 5. Preconditions, dependencies and authorization boundary | Named prerequisites, blocking conditions, permitted operations and separate grants/gates. Evaluate their current satisfaction and the actual user grant separately. |
| 6. Acceptance criteria | Observable conditions that distinguish a sufficient result from a partial or incorrect one. |
| 7. Verification route | Applicable checks, expected outcomes and resource/permission limits, including how required skips or failures affect completion. |
| 8. Review / completion requirements | Required independent review, human acceptance, evidence location and closure mechanism; Git recording remains separately authorized. |

These elements may be distributed across the canonical task entry, linked
ExecPlan, accepted ADR, relevant execution contract and repository verification
conventions. Follow explicit links to relevant sections; a generic roadmap mention
or an unlinked assumption is insufficient. Do not duplicate shared policy in
every task. Ordinary implementation choices within these resolved constraints
remain the implementer's responsibility and do not require new planning approval.

Evaluate readiness using the existing classes, not new canonical statuses:

- A rollup without a directly implementable scope remains PLACEHOLDER / ROLLUP.
- An identified task requiring specification/decomposition is PLANNING-ONLY;
  `NOT READY / SPEC_INCOMPLETE` may explain the missing elements.
- Materially conflicting or non-unique requirements are AMBIGUOUS.
- A sufficiently specified task with an unmet prerequisite/grant remains BLOCKED
  for that action. Specification completeness does not clear existing blockers.
- Completed work is reported as completed with its evidence; it is not reopened
  by an ID or generic implement verb. Any new change needs a resolved scope/grant.

For “Làm X.” / “Implement X.”: resolve X, evaluate all eight elements and existing
gates, then implement only if EXECUTABLE and authorized. Otherwise make **zero
subject edits** (including speculative code, task specifications, plans and
status/handoff writes), report the class, `NOT READY` when applicable, each missing
element or conflict and its source, the exact unblock condition, and stop. For
example: “X is identified but NOT READY (PLANNING-ONLY / SPEC_INCOMPLETE): missing
acceptance criteria and verification route in its task entry and linked plan.”
Do not invent requirements, substitute a task, ask how to implement a known gap,
or draft a plan for approval. PLAN / DECOMPOSE requires separate user intent;
an IMPLEMENT request never automatically changes the implementer into a planner.

Navigation uses the same evaluation: distinguish roadmap-next, executable-next
within an existing grant, and planning/specification needed before implementation.
If roadmap-next lacks a specification, name planning as the next required
operation and identify the gaps; do not recommend “Làm X” as immediately runnable.
If it is specified but blocked, identify the actual gate rather than prescribe
unnecessary replanning. Advice alone authorizes neither operation.

Readiness reasons are diagnostics, not a second task-state database. The offline
checker currently validates evidence integrity, not these semantic elements.
Deterministic readiness validation is a deferred hardening opportunity after this
contract is reviewed: first agree a stable linked-evidence convention and fixtures
for both task types; do not infer readiness from heading presence or add a fragile
prose parser. No checker, permission engine or task-state change is made here.

## Authorization by operation

Record the actual instruction/ledger reference, bounded action, paths or resources,
exclusions and unfulfilled gates. Existing permission persists only for its scope;
honor exhausted retries, expiry/conditions and later restrictions. Never infer
human approval from file existence, a clean worktree, tests, review PASS or a commit.

| Operation | Authority and boundary |
| --- | --- |
| Inspect/read | Relevant local repository discovery is normally included in a task request. Protected resources, secrets, historical hold/recovery repositories and external targets retain their restrictions. |
| Plan/decompose | A planning request permits bounded specification. Required acceptance/mapping gates still precede implementation. |
| Implement/modify | A request to implement a bounded executable task authorizes ordinary in-scope edits and necessary local verification, subject to repository/task restrictions. It does not remove outstanding canonical gates. |
| Verify/test | Use task/plan/applicable skill checks and existing authorized resources. Inspect fixture effects first. Exact DB target/operation permission remains mandatory under PLANS; a test label or localhost is not permission. |
| Review | Read-only inspection, allowed checks and reporting. Neither the review request nor findings authorize fixes. |
| Remediate review findings | “Fix review findings” / “Sửa theo review” permits fixes to identified findings within that reviewed task and current constraints, with relevant re-verification. Broader changes or separately gated operations require their own grant. |
| Update canonical task state | Only the person/mechanism authorized by task policy and the current grant may record evidence-backed transitions. Implementation/review authority alone is insufficient. Never manufacture acceptance or a ledger decision. |
| Stage/commit | Require explicit human Git scope and specifically authorized paths. Acceptance is not Git permission; preserve unrelated work and the index. Branch/worktree changes also require authorization. |
| Remote/publish | Require separate explicit target/revision/operation authority and satisfied security gates. No implementation, review, acceptance or commit grant implies remote setup, push, publication or CI dispatch. |
| Destructive/security-sensitive | Require explicit exact target and operation scope: destructive migrations, deletion/reset, history rewrite, credentials, ACL/ownership/security or similar changes. No environment workaround to make checks pass. |

Implementation grants exclude unrelated refactoring, dependency upgrades, broad
cleanup and security/credential changes. Skill activation adds no authority.
**SECURITY HOLD remains ACTIVE; publication is not authorized.** This contract
neither releases the hold nor grants currently unauthorized product work.

## Operational stages and completion

These describe evidence, not new taskboard labels or a second state machine:

```text
RESOLVED + Definition of Ready + satisfied gates + AUTHORIZED
-> IMPLEMENTING -> IMPLEMENTED -> VERIFIED -> REVIEW_PENDING
REVIEW_PENDING -> REVIEWED_PASS -> ACCEPTANCE_PENDING -> ACCEPTED
REVIEW_PENDING -> REVIEWED_FAIL -> authorized remediation -> verification -> re-review
```

The review branch follows the [review-fix loop](review_contract.md#review-fix-loop).
A failed review returns to authorized remediation, verification and independent
re-review; it cannot advance to acceptance. Planning/review-only tasks omit
inapplicable implementation stages. A gate is omitted only when canonical task
policy does not require it, with that policy cited; never silently waive a gate.

IMPLEMENTED != VERIFIED; VERIFIED != INDEPENDENTLY REVIEWED;
REVIEWED != HUMAN ACCEPTED; ACCEPTED != DONE unless canonical task policy says so.
READY_FOR_REVIEW remains the existing board label where applicable. A passing
review (with or without non-blocking notes) is review evidence only. Canonical DONE
requires that task's acceptance rules and authorized recording mechanism; it does
not automatically accept a milestone/checkpoint or authorize Git operations.

Before reporting an implementation task complete, provide:

- Scope-to-result evidence against the canonical requirements and actual diff.
- Relevant executed tests and repository-mandated verification selected through
  the task, plan and applicable skill; no universal test command for every task.
  Documentation-only tasks use offline documentation/Git QA. Record commands,
  exits, PASS/FAIL/SKIPPED, useful output, identified contents and limitations.
- Disclosure of unexpected failures, required skips and unresolved assumptions.
  A failed/skipped required check prevents VERIFIED/DONE; historical PASS is not
  a rerun, and changed contents require affected checks again.
- Inspection of staged, unstaged and new-file contents; no unrelated changes
  introduced, and pre-existing user work/index preserved.
- Required documentation/evidence updates only within authorized paths; if a
  mandatory state/evidence write is excluded, report the gap and stop before
  the transition rather than silently widening the grant.
- Independent review when required, no unresolved blocking findings, and actual
  task-specific human acceptance where required, bound to the identified contents.
- Canonical status changed only through the authorized person/mechanism after
  all required gates. Report implementation, verification, review, acceptance and
  Git state separately even when the requested scope ends before DONE.

## Stop and clarify only at a real boundary

Stop the affected action and state the source, evidence and smallest unblock
decision for: material ambiguity; a placeholder without an executable child;
missing Definition-of-Ready elements (report precisely, zero edits, no automatic plan);
missing/exhausted authorization; unsatisfied dependencies or blockers; conflicting
canonical requirements; significant unaccepted architecture; required verification
failure; or review findings needing edits without fix authority. Destructive,
security/credential, irreversible migration, history rewrite and publish/push
actions require a stop for exact authority when not already explicitly authorized;
an active prohibition cannot be bypassed by a general request.

If evidence contradicts current_stage.md, stop relying on that pointer and report
the discrepancy. Reconcile against canonical sources before acting: taskboard
wins. Deterministically resolved stale navigation needs no question; unresolved
material disagreement between canonical authorities requires a human decision.
Refresh derived files only if authorized. Safe relevant inspection may continue
while a blocked action waits; do not perform the dependent action.

Do not ask about an obvious repository path, known canonical task ID, reading
relevant plans/ADRs/skills, routine permitted tests or ordinary implementation
choices bounded by accepted architecture. Proceed when scope and authority are
clear. A concise question should request only the missing decision, not restated
project context or renewed permission already granted.

## Short-prompt cases

| Prompt / case | Required behavior |
| --- | --- |
| “Làm M3-002.” / “Implement M3-002.” | Resolve [M3-002](../plans/checkpoint-4.2b-tasks.md#m3-002--artifactstore-implementation-and-acceptance-placeholder) as the acceptance placeholder while canonical evidence says so. Check atomic children. At the B2-02 baseline, M3-003 covers S1 and is BLOCKED; S2–S8 are unauthorized. Stop with the missing gate; implement neither rollup nor speculative child. |
| “Làm M3-003-S2.” | A suffix is not a canonical mapping. Current M3-003 authorizes S1 only. Locate S2's planning reference and report the missing approved task mapping/slice authority and prerequisites; do not invent M3-003-S2. |
| “Làm M3-003.” (S1) | The canonical entry and linked plan provide specification/acceptance/checks, but mandatory typing is unresolved and its single retry is spent. BLOCKED remains BLOCKED; readiness wording authorizes neither a retry nor replanning around that gate. |
| “Tiếp tục phần đang làm dở.” / “Continue the unfinished work.” | Use current_stage as a pointer, confirm canonical selection, actual partial diff, ownership and surviving grant. Taskboard wins over stale navigation; stop at its blocker or missing gate. |
| “Review task này.” / “Review this task.” | Resolve the referenced task and actual diff; independently discover requirements and permitted checks. Remain read-only and report findings; ask only if task/revision is materially ambiguous. |
| “Sửa theo review.” / “Sửa các lỗi review vừa tìm được.” / “Fix the review findings.” | Resolve the identified task/review, remediate only its in-scope findings, re-verify and obtain re-review when independent review is required. Ask if the review/task cannot be resolved uniquely. |
| Rollup with atomic children | Select only an explicitly authorized executable child using canonical order within the grant. Merely having children does not authorize them. |
| B2 governance task | Resolve its repository specification and explicit bounded governance instruction through the same Definition of Ready; an ID alone is insufficient. Do not add it to product milestone state or treat completion as product progress. |
| Identified task lacking acceptance/verification | PLANNING-ONLY with NOT READY / SPEC_INCOMPLETE; name those missing elements, zero edits, stop. Plan only on separate planning intent. |
| B2-05 at `403c66c` | Operational loop implemented and committed, with a bound independent PASS; do not reimplement it. A commit/PASS alone does not prove human acceptance. |
| B2-06 | Resolve the [pilot specification](../plans/execution-workflow.md#b2-06--fresh-session-agent-workflow-pilot). Its readiness-remediation acceptance/commit prerequisite must hold before the pilot grant can be EXECUTABLE. |

These are human-readable contracts only. No resolver, Vietnamese parser, checker,
permission engine, automatic handoff/state refresh or CI integration is introduced.

<!-- gov-ce-001:start -->
## Continuous execution interpretation

For an explicitly granted Work Package / Phase, apply [package admission (P1)](continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary), [failure/dependency boundaries (P2)](continuous_execution.md#p2--execution-ordinary-failures-and-dependencies) and [shared review criteria (P3)](continuous_execution.md#p3--consolidated-review-checkpoints) within this contract. Each child still needs all eight readiness elements, actual operations/resources and satisfied gates; an unready IMPLEMENT request retains zero subject edits and no automatic planning. Supporting edits must pass P2's boundary tests. Continue eligible work to the granted shared boundary without pausing for every small task; a blocked child permits only already allowed independent lanes. Default remains one authorized milestone without broader transition coverage. Impact & Conflict Analysis and durable evidence remain in existing canonical task/ExecPlan locations. No new states, acceptance or permission authority; READY_FOR_REVIEW ends the implementer operation.
<!-- gov-ce-001:end -->
