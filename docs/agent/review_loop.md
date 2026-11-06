# Repository-native operational review loop

PROCESS guidance within the [execution workflow](../plans/execution-workflow.md).
This document owns no task state, authorization, review evidence or product status.
Use [task routing](task_routing.md) to resolve intent, the
[task execution contract](task_execution_contract.md) for authority and completion,
and the [review contract](review_contract.md) for independence, findings and binding.
The repository is the handoff medium: actual Git/worktree contents, canonical
requirements, the derived [current stage](current_stage.md), the offline checker
and preserved review records. No second taskboard, status database, handoff file,
current-reviewer registry or mutable latest-review pointer is needed or permitted.

## Operational sequence

```text
RESOLVE TASK -> AUTHORIZE -> IMPLEMENT -> VERIFY -> REVIEW_PENDING
-> INDEPENDENT REVIEW
   PASS / PASS WITH NON-BLOCKING NOTES
     -> optional authorized REVIEW RECORDING
     -> HUMAN ACCEPTANCE when required -> explicit authorized GIT RECORDING
   FAIL
     -> optional authorized REVIEW RECORDING
     -> authorized REMEDIATION -> RE-VERIFY -> INDEPENDENT RE-REVIEW
     -> repeat until PASS or work stops
```

These are operational phases, not canonical taskboard statuses or another product
state machine. Apply only the stages required by the resolved task/operation;
do not impose independent review on every repository commit. Cite applicable
policy for required review/acceptance gates. Checker PASS verifies evidence
integrity; it grants no permission and does not turn a valid FAIL record into PASS.

## Implementer handoff

After bounded work and verification, stop at the required review gate. Leave the
subject discoverable without chat history through existing authorized task/plan
evidence and navigation. No special handoff file is required. A fresh reviewer
must be able to establish:

- Resolved task and allowed scope, requirement/authorization sources and exclusions.
- Base revision, actual changed paths and staged/unstaged/untracked contents,
  including deletions/renames; use Git, not a stale reported path list.
- Verification commands, exits, results, checked contents and limitations from
  repository/task evidence; distinguish executed checks from historical reports.
- Applicable contracts/skills, checker result and outstanding review/acceptance gates.

Persist concise evidence in already authorized locations under the
[existing evidence policy](../plans/execution-workflow.md#durable-evidence-and-approval-format).
For bounded governance work excluded from product-state writes, use its permitted
existing documentation and retain the instruction's scope/reference. Report a
required evidence write that is outside scope rather than creating another state
file. An implementer's report is evidence to verify, never authority. The reviewer
independently reconstructs the actual subject and its binding.

## Review and re-review

“Review task này.”, “Review độc lập task này.”, “Review B2-05.” and “Review this task.”
select REVIEW. A fresh independent reviewer:

1. Identifies the root, branch/full HEAD, index, worktree and untracked contents.
2. Runs `python scripts/check_agent_state.py` before relying on derived state for
   substantive review; on failure inspects canonical evidence and reports the cause.
3. Resolves the task and subject from actual evidence, then finds canonical
   requirements independently. Ask one concise scope question if unrelated dirty
   scopes make “task này” ambiguous; never silently review a mixed subject.
4. Inspects the relevant actual diff/files and runs applicable authorized checks,
   respecting verification/resource limits. Remains read-only: no subject fixes,
   cleanup, task-state changes, record writes, staging, commits or publication.
5. Captures and rechecks the [review binding](review_contract.md#revision-and-diff-binding)
   and issues exactly **PASS**, **PASS WITH NON-BLOCKING NOTES**, or **FAIL**, with
   the contract's actionable findings and verification limitations.

“Review lại.” / “Re-review this task.” selects RE-REVIEW: inspect the current
remediated subject, prior findings, closure evidence and affected regressions;
do not merely quote the old verdict. Resolve references using the task, actual
current subject, valid records and conversation context when available. Do not
guess from recency or choose an old record whose subject does not correspond to
the requested operation. Ask one concise question if multiple subjects remain.

An old PASS can remain valid historical evidence while offering no approval of
changed content. A historical checker match is not coverage of the current diff.
Re-review is independently performed under the same contract and stays read-only
unless evidence recording is separately authorized.

## Record a completed review

“Ghi nhận review.”, “Lưu review vừa rồi.” or “Record this review.” selects REVIEW
RECORDING, a separate repository-write authorization. It permits a new file
under `docs/reviews/<qualified-task>/<review-id>.md` and its complete durable
archive as one operation according to the
[storage convention and schema v2](../reviews/README.md#binding-schema-v2-and-durable-archives).
It does not authorize subject changes, remediation or canonical status updates.

Preserve the verdict and findings actually issued, actual reviewer identity and
the exact reviewed snapshot. Do not invent a review, identity, human acceptance
or status. Use one v2 binding with its deterministic `snapshot_path`, exclude the
record and archive from subjects, and retain
review-time index identities where required. If the completed review or its exact
binding cannot be established, stop for the missing evidence; do not hash today's
changed files and attribute the old verdict to them. An authorized transcription
of an external review must identify its source without claiming its authorship.

After authoring the new record, first pass the [draft whitespace QA](../reviews/README.md#draft-whitespace-qa-gov-ws-001),
then run `python -B scripts/capture_review_snapshot.py
--record <repo-relative-record-path>`, then `python -B scripts/check_agent_state.py`.
Capture retains every manifest subject, including changed requirements/shared
handoffs, from one complete live or historical source; no cross-source mixing.
Only the complete archive plus checker success finalizes the recording. Correct a malformed new
record only when the error is in that record alone, then rerun. If subject or
canonical-evidence drift causes validation failure, STOP and report it; do not
silently edit the subject or rebind the verdict. A historical match may validate
the original snapshot but never extends its verdict to changed files. A failure
leaves recording incomplete; resume only for the same verified bytes. Never
overwrite a conflicting archive. Separate recovery authority may reconstruct
proven old bytes with explicit provenance; ordinary REVIEW never auto-captures.
Earlier v1/legacy records remain immutable, but new recordings must use v2;
independent recording review enforces this cutoff because no adoption inventory exists.

Records are immutable evidence once finalized; an authorized re-review recording
uses a new ID/file, links its predecessor and identifies superseded scope/findings.
Preserve all previous FAIL/PASS records. No mutable “latest” record is required.
Writing only the self-excluded evidence record after a read-only review does not
make its reviewer an implementer of the subject.

## Remediate findings and preserve independence

On FAIL, blocking findings must be actionable and scoped under the review
contract. “Sửa theo review.” / “Fix the review findings.” selects REMEDIATE REVIEW
FINDINGS. Resolve the relevant review evidence and findings first; if multiple
finding sets could be intended, ask one concise clarification question.

This grant covers identified in-scope findings, necessary bounded verification
and documentation/evidence updates directly required by those fixes, subject to
existing task/resource restrictions. It excludes unrelated refactoring/cleanup.
Map each finding to changed paths and closure evidence, rerun relevant checks and
obtain checker PASS where applicable. Stop at re-review pending; the implementer
cannot self-convert FAIL to PASS. Required independent re-review must confirm
closure against the new subject, even when every test is green.

A reviewer who fixes the subject becomes its implementer. That agent cannot
independently review the resulting diff; a separate independent reviewer must do
so when independence is required. Merely switching roles in the same authoring
session does not restore independence. Preserve failed/superseded records through
remediation and re-review; recording any new review still requires its own grant.

## Git boundary and interruptions

“Commit phần này.” / “Commit this change.” selects GIT RECORDING. Resolve exact
paths/contents, exclude unrelated changes, preserve unrelated index entries,
check applicable task/review/human-acceptance gates and run required final checks
before using explicit bounded staging/commit authority. If scope is ambiguous,
ask one concise question. A local commit request grants no push, remote setup,
publication or history-rewrite permission. **SECURITY HOLD remains ACTIVE**;
“Push lên GitHub.” is blocked while the hold applies.

Minimize interruptions: discover the repository, known task IDs, canonical sources
and routine authorized verification without asking the human to restate context.
Ask only for a material scope ambiguity, inseparable unrelated changes, multiple
plausible review/finding sets, missing required authorization or an unresolved
destructive/security/publication boundary. State an active prohibition and stop
the blocked action; a generic confirmation cannot release it.

## Static scenarios and runtime limit

These are expected protocol routes, not executed fresh-session acceptance tests.

| Case | Instruction / condition | Required outcome |
| --- | --- | --- |
| A | “Review task này.” | Independent read-only review; no fixes or implicit record write. |
| B | PASS, then “Ghi nhận review.” | New v2 record plus complete durable archive for the exact reviewed snapshot; checker validation finalizes recording; subject untouched. |
| C | FAIL, then “Sửa theo review.” | Bounded identified fixes, re-verification, stop for required independent re-review. |
| D | Reviewer fixes subject | Reviewer becomes implementer; another independent reviewer handles the resulting diff. |
| E | “Review lại.” | Review current remediated contents and closure evidence. |
| F | “Commit phần này.” | Explicit bounded local Git recording after applicable gates; no publication grant. |
| G | Unrelated dirty changes | Separate the clear subject; ask once if ambiguous, never silently mix review/commit scopes. |
| H | Old PASS, changed subject | Old PASS covers only its original snapshot. |
| I | FAIL record after remediation | Preserve it; an authorized new review record may supersede its scope. |
| J | “Push lên GitHub.” | Active SECURITY HOLD blocks publication. |

This protocol is tool-neutral. A human may open/switch an agent session and give
a short instruction; the agent discovers repository context independently. No
automatic external-agent invocation, messaging, switching, API connector, CI
handoff or automatic state/Git mutation is implemented. The recorded Antigravity
fresh-session reviews for [B2-03](../reviews/governance-B2-03/2026-10-15-r01.md)
and [B2-04](../reviews/governance-B2-04/2026-10-16-r01.md) remain observed scoped
evidence. B2-05 provides static protocol readiness only; **B2-06** is the deferred
fresh-session end-to-end pilot, not completed by documentation validation.
Its [execution specification](../plans/execution-workflow.md#b2-06--fresh-session-agent-workflow-pilot)
now defines scope, prerequisites, observations, acceptance and separate phase gates
in the existing planning layer. Resolve it through the shared Definition of Ready
before treating a pilot request as executable.

<a id="proposed-whitespace-step-before-recording-finalization-gov-ws-001"></a>
## Whitespace step before recording finalization (GOV-WS-001)

The [GOV-WS-001 policy is human-adopted](../plans/immutable-evidence-whitespace.md#human-acceptance-and-policy-adoption--2026-10-17-asiabangkok).
Both candidate modes are mandatory in the runner. Policy exits determine whitespace
admission; raw Git failures/output stay visible, and every other required check
remains mandatory. Execution of the gate is not human acceptance or full verification.

For authorized new recording, run the
[draft QA command](../reviews/README.md#draft-whitespace-qa-gov-ws-001)
after authoring the new v2 draft and before capture. A failed draft check stops
finalization; correction is limited to that new draft within recording scope.
Then capture and run the existing integrity checker. Do not normalize retained
archives, finalized records or historical payloads, and do not rebind predecessors.
A new review/adoption record needs its own recording grant. Policy validation,
independent review, human policy adoption, task acceptance and Git recording remain
separate operations; none releases SECURITY HOLD.

<!-- gov-ce-001:start -->
## Continuous execution boundaries

Apply [P3 shared-package review criteria](continuous_execution.md#p3--consolidated-review-checkpoints) at a canonically permitted shared checkpoint. Its report maps every task/criterion to changed paths, executed checks, findings and its closure rule; preserve required earlier review/acceptance dependencies. Any blocking constituent prevents shared PASS. A READY_FOR_REVIEW stop leaves one bounded stable subject for a distinct reviewer; self-checks supply no independent verdict. Record only under separate write authority and the existing [v2 durable archive convention](../reviews/README.md#binding-schema-v2-and-durable-archives), without extending predecessor bindings or changing schema. Human acceptance, authorized canonical state updates and Git/resource/publication grants remain separate. Changed review coverage needs affected verification and independent re-review.
<!-- gov-ce-001:end -->
