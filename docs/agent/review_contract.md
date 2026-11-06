# Independent review contract

Use this contract at the review gate in the [existing workflow](../plans/execution-workflow.md)
and [task execution contract](task_execution_contract.md). It defines review
behavior, not product task state or human acceptance. The
[canonical hierarchy](project_context.md#authority-and-routing) is unchanged.
This is agent-governance review, distinct from the product's Human Review module.
Use the [operational review loop](review_loop.md) for short-prompt sequencing and
handoff; this contract continues to govern review behavior and revision binding.

## Independence and scope

Independent review must be performed by a reviewer distinct from the implementer
(a human or a separately tasked agent/session that did not author the reviewed
changes). An implementer's self-check or role change in the same authoring session
does not satisfy this gate. No automatic agent handoff or delegation is granted.

The reviewer must find canonical requirements itself, inspect actual repository
state and the full relevant diff, and independently evaluate evidence. Codex
implementation reports and prior PASS claims are evidence candidates, not authority.
Verify their revision, command/output, scope and limitations; rerun required checks
where authorized and needed. Do not equate reading a log with executing its command.

Review-only work remains read-only: no fixes, autoformat, canonical state updates
or security/environment changes. Execute verification only within permitted scope
and resource/fixture boundaries; routine check outputs are not permission to edit
deliverables. If review-record authoring is explicitly authorized, write only that
record; otherwise return the report without repository edits. The applicable
review skill's evidence-update guidance cannot expand a read-only grant.

At review start and completion establish:

- Qualified task/slice or bounded governance scope; requested review boundary.
- Branch, full HEAD when applicable, worktree/index state and reviewed diff identity.
- Canonical task/plan/ADR requirements, actual authorization and acceptance gates.
- Implementation paths/behavior, omissions, unexpected changes and protected work.
- Executed versus historical tests/verification, required skips/failures and limits.
- Architecture/policy compliance, security/publication boundaries (including
  SECURITY HOLD), unresolved assumptions and implications for acceptance.

Inspect staged and unstaged changes plus untracked files in scope; HEAD alone does
not identify uncommitted work. Report unexpected out-of-scope changes without
altering them. If the reviewed contents change during review, rebind and inspect
the affected scope before issuing a verdict; do not attest to an unstable snapshot.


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

## Verdicts and findings

Every completed review must use exactly one verdict:

| Verdict | Meaning |
| --- | --- |
| PASS | Required review checks and acceptance evidence for the identified review scope are sufficient; no findings remain. Does not mean human acceptance or canonical DONE. |
| PASS WITH NON-BLOCKING NOTES | Same sufficiency as PASS, with only explicitly non-blocking findings. List them and explain why they do not prevent this scope's acceptance. |
| FAIL | At least one blocking defect, unmet requirement or missing mandatory evidence prevents a passing review. Give actionable blocking findings and required re-review scope. |

Use BLOCKING or NON-BLOCKING for every finding. Include a stable finding ID,
path/section or other concrete evidence, violated requirement, impact and required
action or closure evidence. Separate confirmed defects from unresolved questions.
Missing mandatory verification or an unreviewable diff is BLOCKING, even if no code
defect is proven; identify what evidence/authorization would allow review to finish.
Do not invent findings to fill a template or call an incomplete review “looks good”.

When the [architecture-review skill](../../.agents/skills/architecture-review/SKILL.md)
applies, retain its BLOCKER/MAJOR/MINOR/OBSERVATION labels alongside the required
blocking classification. BLOCKER and unresolved MAJOR findings are BLOCKING;
MINOR is not automatically non-blocking if it violates required acceptance;
OBSERVATION is non-blocking context. Explain any acceptance impact explicitly.

A PASS addresses the named review scope only. It cannot waive a required check,
accept an unapproved architecture change, release SECURITY HOLD, authorize a fix
or publish operation, or change canonical task state. Human acceptance remains
separate, as do task-specific DONE and milestone approval.

## Review-fix loop

1. Implementer completes the bounded work and verification, then supplies actual
   scope/evidence for independent review.
2. Reviewer independently inspects it and issues a revision-bound verdict/findings.
3. On FAIL, keep blocking findings open and preserve the failed record. Request
   only missing remediation authority; use an existing valid fix grant without
   asking again. No speculative fixes in a review-only session.
4. Authorized implementer fixes only the reviewed task's findings, maps each
   finding to changed paths/evidence, reruns affected required checks and identifies
   any remaining failures. Out-of-scope findings need separate authority.
5. Independent reviewer checks the new diff, closure evidence and affected
   regressions, then issues a new bound review. A different independent reviewer
   may do so after reading the prior findings and requirements itself.
6. Only reviewer-confirmed closure can replace FAIL with a passing verdict.
   Implementer assertions or green tests alone cannot do so. Required human
   acceptance and authorized canonical recording follow separately.

If a reviewer is separately authorized to fix, distinguish those edits from the
review. That reviewer becomes an implementer for the changed scope; another
independent reviewer must review it when independence is required. Any later
content change invalidates review coverage of affected content until re-reviewed;
preserve prior verdicts as evidence of their original snapshots.

Writing only the self-excluded review record after a completed read-only review,
under separate recording authority, does not modify the reviewed subject or make
its reviewer an implementer. Re-review records use new files; preserve predecessors.

## Revision and diff binding

Each review must identify the qualified task, reviewer identity/role, branch,
full HEAD (or explain its absence), observed timestamp with timezone and unique
review ID, plus worktree/index state, changed paths and included/excluded diff
scope. Bind it to reproducible contents, including requirement sources when they
differ from HEAD. Record actual observations, never invented identities.

For an uncommitted review, record the base revision and distinguish staged,
unstaged, untracked, deleted and renamed paths. Include a sorted per-path SHA-256
manifest of raw reviewed file bytes (explicit deletion/rename markers), with
separate index blob identities if the index differs from the worktree. New v2
recordings retain every subject in a durable archive; patch hashes are supplemental.
Specify
the capture method and scope; a path list, diff stat or HEAD alone is insufficient.
An aggregate digest must describe its inputs/encoding so it can be reproduced.

This identifies an uncommitted snapshot, not a fictional commit hash. Verify the
binding again at review completion. Store authorized records under the
[review storage convention](../reviews/README.md); explicitly exclude the review
record and its archive from its subject manifest to avoid a hash cycle. Any
changed requirements/evidence used by the review must otherwise be included or
separately identified. Future records use the structured binding below; historical
accepted records are preserved without retrofit.

## Deterministic review binding

Future records must include exactly one strict-JSON `agent-review-binding:v2`
HTML comment as specified in the
[storage schema](../reviews/README.md#binding-schema-v2-and-durable-archives),
including its deterministic `snapshot_path` and complete archive. Finalization
requires authorized record creation, capture and checker success as one operation.
On interruption/drift, report incomplete recording and resume only for the same
verified bytes; never rebind a verdict or rewrite finalized evidence. Read-only
review does not authorize capture. Recovery requires separate bounded authority
and explicit reconstruction provenance, without subject restoration.
The human report remains required. The normative binding is the per-path raw-byte
manifest; v1 patch hashes are optional, explicitly supplemental and not recomputed.
A normative patch-only binding is outside v1 support; an unstated generation
recipe must never be invented. The legacy numbered Markdown/table format used by
the first accepted B2-03 review remains supported without hard-coded task hashes.

The [offline checker](../../scripts/check_agent_state.py) validates schema, safe
paths, related local Git base and one complete live, historical or archived subject
snapshot. V2 always requires a valid archive. A present corrupt archive blocks
even a live/history match; absent archives remain compatible only for earlier
v1/legacy records. There is no adoption inventory, so independent recording review
must reject newly authored v1/legacy records; the checker cannot date their adoption.
A review verdict of FAIL can have valid evidence: checker PASS does not change
that verdict, prove reviewer independence/claim truth or confer acceptance.
Recorded Git-state labels describe the review-time snapshot; historical matching
does not reconstruct or certify the original index. Changed subjects may match a
later committed snapshot descended from the base; a working-tree mismatch alone
does not invalidate a historical record. Preserve required index identities in the
human report when relevant; v1 verifies worktree subject bytes, not separate index
snapshots. Unsupported bindings fail closed and need an explicit convention update.

<a id="proposed-immutable-evidence-whitespace-review-gov-ws-001"></a>
## Immutable-evidence whitespace review (GOV-WS-001)

The [reviewed policy is human-adopted](../plans/immutable-evidence-whitespace.md#human-acceptance-and-policy-adoption--2026-10-17-asiabangkok).
Review raw Git failures and policy-gate results separately. The runner requires
both candidate modes and aggregates policy exits, retaining raw diagnostics.
Policy PASS cannot waive any other required check or establish full verification.
Assess selected-candidate isolation, complete archive/base/provenance validation,
recovery mapping/digest checks, exact bytes, bounded reads, race rejection, strict
diagnostics, environment admission and ordinary-file negative cases. Hash
consistency is not proof of reviewer independence or human approval. No verdict,
acceptance or old binding is changed by the tool. Runner mocks are not full verification.

Authorized new recording requires draft whitespace QA before capture as described
in the [storage convention](../reviews/README.md#draft-whitespace-qa-gov-ws-001).
Correct only the newly authored draft within recording authority; preserve every
finalized predecessor and captured payload exactly. Read-only review never grants
recording, capture, recovery, remediation or policy-adoption authority.
