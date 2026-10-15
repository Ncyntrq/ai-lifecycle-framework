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
| EXECUTABLE | All must hold: unique task/slice or bounded scope; actual implementation grant; satisfied canonical prerequisites/dependencies; no blocker for that action; operation within current user authority; scope is not a rollup, acceptance or planning placeholder. Proceed within the grant. |
| PLACEHOLDER / ROLLUP | Never implement the placeholder directly. Locate approved atomic children and select only an explicitly authorized, executable child under the existing selection rule. A rollup request alone grants no child implementation. If none is eligible, report the missing decomposition/mapping, authorization or blocker and stop. |
| BLOCKED | Cite the blocking evidence and exact unblock condition. Do not assume it away or implement dependent work speculatively. A separate bounded diagnosis/remediation grant may address the blocker while the task remains BLOCKED; it does not authorize normal implementation or advancement. |
| PLANNING-ONLY | Authorize only the granted decomposition/specification and document checks. Proposed slices and accepted plans do not themselves authorize code, tests outside that scope or canonical task creation. |
| REVIEW-ONLY | Inspect requirements, actual contents/diff and permitted verification; report under the [review contract](review_contract.md). No implementation fixes or task-state writes. Repository review-record authoring also needs its own documentation scope. |
| AMBIGUOUS | If canonical evidence cannot uniquely resolve materially different tasks/slices or actions, ask one concise clarification question. Do not choose by guesswork. |

Use the workflow's earliest eligible task rule only inside the explicitly granted
milestone range. An exact task request does not authorize a substitute task. A
blocked task is not permission to jump to later work. Continue eligible sequential
work within an existing grant without requesting permission for every atomic step.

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
RESOLVED -> AUTHORIZED -> IMPLEMENTING -> IMPLEMENTED -> VERIFIED -> REVIEW_PENDING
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
| “Tiếp tục phần đang làm dở.” / “Continue the unfinished work.” | Use current_stage as a pointer, confirm canonical selection, actual partial diff, ownership and surviving grant. Taskboard wins over stale navigation; stop at its blocker or missing gate. |
| “Review task này.” / “Review this task.” | Resolve the referenced task and actual diff; independently discover requirements and permitted checks. Remain read-only and report findings; ask only if task/revision is materially ambiguous. |
| “Sửa theo review.” / “Sửa các lỗi review vừa tìm được.” / “Fix the review findings.” | Resolve the identified task/review, remediate only its in-scope findings, re-verify and obtain re-review when independent review is required. Ask if the review/task cannot be resolved uniquely. |
| Rollup with atomic children | Select only an explicitly authorized executable child using canonical order within the grant. Merely having children does not authorize them. |
| B2 governance task | Use the explicit bounded governance instruction; do not add it to product milestone state or treat its completion as product progress. |

These are human-readable contracts only. No resolver, Vietnamese parser, checker,
permission engine, automatic handoff/state refresh or CI integration is introduced.
