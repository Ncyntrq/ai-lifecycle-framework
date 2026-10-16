# Publication remediation ExecPlan

Created 2026-10-16 (Asia/Bangkok), from the actual read-only
[audit](../reviews/publication-readiness-audit/2026-10-16-r01.md).
This is a bounded repository-readiness workstream, not a new product checkpoint.
The [publication taskboard](publication-remediation-tasks.md) is its sole canonical
task/state/authorization record. The 4.2B board, product ExecPlan, accepted ADRs,
prior evidence, exhausted S1 typing retry and SECURITY HOLD remain authoritative
and unchanged by this planning delivery.

## Objective and motivation

Persist the completed audit so another session can reproduce its subjects and
resolve each finding without chat history. Specify bounded fixes for lint,
pre-execution diagnostic propagation, stale summaries and public onboarding.
Keep human-owned license/privacy/publication decisions and missing verification
authority explicit. Recording/specification is complete only when the immutable
record binds the original snapshot, every finding has a closure owner/route,
and fresh sessions can find the new board. It fixes none of those findings.

## Baseline and protected work

Recording preflight at 2026-10-16T13:25:41+07:00 observed main /
4e143bb214953c659ecf931aa96f64f20ced80c1, clean worktree/index, no remote.
The original audit inspected 145 tracked files, 9 reachable commits and 180
reachable blobs. A pre-write Python capture compared all 145 files to their
HEAD Git blobs, confirmed strict UTF-8, and computed the record's raw-byte manifest.
Original payload size: 1,865,224 bytes. Index-entry SHA-256:
df450fd0ed429b7c623d1a3d4fae6181c262e01d7c0c9532944aa5734b9861c0.

All original tracked paths are protected except **additive audit pointers only**
in docs/current.md and docs/agent/current_stage.md. Their entire preceding bytes
must remain recoverable by removing just the new pointer blocks. In particular,
the stale prose identified by AUD-04 is not reconciled in this delivery.
Source/tests/migrations/dependencies/configuration/workflow, canonical 4.2B
documents and all existing review records are byte-protected. Preserve index,
branch/HEAD/remotes. No prior user changes were present.

## Sources, authority and exclusions

Actual instruction, received in the audit chat on 2026-10-16:

> Ghi nhận audit này thành durable repository evidence và tạo các remediation task execution-ready cho các finding cần sửa. Không sửa finding, không tạo remote và không push.

This is RECORD + PLAN/DECOMPOSE authority, not IMPLEMENT authority.
The original audit also explicitly excluded file edits/publication/hold changes;
the later instruction permits only evidence/planning and necessary narrow
discoverability handoffs. Shared policy is [AGENTS](../../AGENTS.md),
[PLANS](../../.agent/PLANS.md), [task execution contract](../agent/task_execution_contract.md),
[review contract](../agent/review_contract.md), [review loop](../agent/review_loop.md)
and [record convention](../reviews/README.md). Architecture/safe-failure sources
are linked directly by PUB-002.

Deliverable paths:
- docs/reviews/publication-readiness-audit/2026-10-16-r01.md: new immutable audit
  record with all 145 original subjects and the original FAIL/AUD-01 through AUD-06.
- docs/plans/publication-remediation-tasks.md: new canonical bounded taskboard.
- docs/plans/publication-remediation.md: this living ExecPlan.
- docs/current.md: additive recording/planning handoff only.
- docs/agent/current_stage.md: additive derived navigation pointer only; preserve
  its prior narrative, product section and two-source binding byte-for-byte.

Excluded: fixes, new audit verdict, human acceptance, product state advancement,
changes to immutable/accepted evidence, dependency/CI/checker/source/test/schema
changes, tests/mypy/full runner, database/storage operations, installs/network,
external messages, credentials/security settings, release of hold, Git writes,
remote setup/publication/push/dispatch. No subagent/delegated review is authorized.
No new product task ID or automatic task selector/permission mechanism is added.

## Modules, interfaces and bounded remediation design

The audit identified static quality and documentation issues plus one produced
diagnostic sink. PUB-001 edits only the named tests' formatting/imports. PUB-003
reconciles current summaries from already existing evidence. PUB-004 is conditional
on actual maintainer license/reporting input; it must respect the CI config hash
guard rather than silently changing workflow identity. No schema migration is
needed for these tasks; historical database rows and review records are preserved.

PUB-002's routine fix boundary is Workflow's PRE_EXECUTION failure production,
not Plugin Management internals or a new cross-module error protocol.
Preserve public command/snapshot shapes and fixed failure-code/stage semantics.
Use these exact safe messages for newly produced failures:

| Existing PreExecutionFailureCode | New produced message |
| --- | --- |
| SOURCE_DATASET_UNAVAILABLE | Pinned source DatasetVersion is unavailable. |
| EVALUATION_DATASET_UNAVAILABLE | Pinned evaluation DatasetVersion is unavailable. |
| PLUGIN_UNAVAILABLE | Pinned plugin is unavailable. |
| CAPABILITY_UNAVAILABLE | Pinned plugin capability is unavailable. |
| POLICY_UNAVAILABLE | Pinned QualityGatePolicy is unavailable. |
| CONFIGURATION_INVALID | Pinned lifecycle configuration is invalid. |
| PINNED_CONTEXT_MISMATCH | Pinned lifecycle context identity does not match. |

This table specifies the proposed bounded remediation; it is not implemented or
human-accepted by this planning document. Do not broaden exception handlers.
Role/ownership rejection precedes failure mutation, unexpected infrastructure/
termination exceptions propagate, and the caller still owns commit/rollback.
Existing arbitrary-message historical payloads remain readable. The old stored
configuration remains queryable, including structurally invalid historical JSON:
the regression concerns **failure_reason.message**, not removal of all arbitrary
user content from WorkflowSnapshot. Retain typed required_capability as appropriate.

The unit regression must exercise actual start_workflow with fake repository/
session and failing public adapters. It must distinguish a flushed in-memory row
value from actual durable database persistence. Capture an exception marker and
credential/path-like diagnostic strings in RED, then demonstrate their absence
from produced messages in GREEN; preserve rollback/error/authorization semantics.
Real persistence verification remains separately gated, not simulated by mocks.
No new architectural state/transaction/authorization decision is silently made.

## Milestones and acceptance

1. Record the original audit: exact FAIL, all six IDs/classifications, source
   authority, actual dates/role, complete original byte manifest, actual check
   exits and explicit assurance limits. Do not backdate an unknown completion time.
2. Publish the local specification: every finding maps to a bounded repair,
   human decision or retained external gate. Every repair resolves the eight
   Definition-of-Ready elements through its task and shared sources.
3. Add discoverability pointers without correcting the flagged stale paragraphs.
4. Verify the five-path documentation delivery and stop at independent planning
   review pending. No finding is closed, code repaired or Git operation performed.

For this delivery, acceptance is offline documentary correctness and preservation,
not full application verification or approval of new task execution. Future task
criteria and independent remediation review/human completion gates are in the
board. The original audit remains an immutable FAIL even after future repairs;
a new review provides closure evidence for the remediated candidate.

## Verification strategy and resource boundaries

Recording/planning checks:
- Both governance checker modes; expect the new audit to match the original HEAD
  snapshot after additive handoff writes. Existing historical records must validate.
- git diff --check and git diff --cached --check; inspect untracked docs separately.
- Strict UTF-8, final newlines, balanced fences and local file/fragment links on
  the five delivered files; v1 binding schema/manifest must match the original HEAD.
- Compare all 143 other original tracked paths to their captured hashes; remove
  only new pointer blocks in memory and compare both original handoff documents.
- Compare index-entry digest, HEAD/main/remotes and exact changed/untracked paths.
- Check mapping for all six findings and all eight readiness elements per task.

Application/Ruff/pytest/mypy/full runner, DB/Alembic runtime/migration roundtrips,
network/secret advisory tools/build/install and CI are SKIPPED in this delivery.
The original audit's Ruff FAIL is retained, not rerun/closed. Future code tasks
require affected tests and the mandated standard-runner verification route,
subject to renewed exact mypy authority and explicit DB permissions; the taskboard
cannot waive checks or resurrect old grants. A missing mandatory check leaves
the affected verification/completion gate BLOCKED.

## Risks and open questions

- Specification-complete does not mean EXECUTABLE: implementation is expressly
  excluded now, human decisions and exact verification permissions still apply.
- Fixed pre-execution text is a targeted sink fix, not whole-plugin sandboxing or
  proof that all application data are non-sensitive.
- Source publication as a declared development snapshot is distinct from full
  runtime qualification and storage Q2 Gates B/C. No new universal publish gate
  is invented from those product gaps.
- Maintainer license/ownership/reporting and personal-information exposure choices
  are unknown; do not decide them for the maintainer.
- A future pyproject metadata edit invalidates the fixed CI config guard. PUB-004
  must not edit the workflow under a documentation grant; this is an explicit
  conditional boundary rather than an implicit permission.
- Specialized secret/CVE/build evidence is absent. Pattern matches are not a
  security certificate. The reviewed Git history is the canonical workspace only;
  restricted legacy/H2 repositories remain out of scope.

## Progress

- [x] Preflight Git/governance and resolve RECORD + PLAN scope.
- [x] Capture and recheck the original 145-file snapshot and index identity.
- [x] Specify immutable audit evidence, four repair tasks, two human decision gates
  and one final-verification task; preserve the original verdict/finding map.
- [x] Write the five permitted documentation deliverables and validate preservation.
- [ ] Independent review of this recording/planning delivery, human acceptance and
  any separately authorized local commit.
- [ ] Future remediation/verification/decisions; no execution grant recorded.

## Surprises & Discoveries

The record convention requires a structured v1 binding and treats every Markdown
file under docs/reviews (other than convention files) as evidence. The audit must
therefore bind the **pre-edit** snapshot; recording pointers cannot be attributed
to the original review. The preflight confirmed all 145 subjects still match
4e143bb, so the actual audit is reproducible without reconstructing changed bytes.

The original audit helper's cp1252 failure is retained as FAIL followed by an
explicit UTF-8 PASS; it is not concealed. The original S1 mypy retry remains
exhausted. Actual correction of AUD-04 and future license/CI guard decisions are
deliberately deferred to named tasks.

## Decision Log

- 2026-10-16: direct human RECORD + PLAN instruction authorizes only this evidence/
  task-specification delivery. It expressly excludes fixing findings and GitHub
  remote/push. No interpretation expands it to hold changes or Git writes.
- 2026-10-16: use a separate bounded publication taskboard so remediation state
  does not alter 4.2B product state. This is planning structure, not an architectural
  change or accepted product decision.
- 2026-10-16: classify license/privacy as actual human decision gates and keep
  final verification subject to explicit resource/retry authority. Do not label
  them immediately executable or manufacture a maintainer choice.

## Verification results

Pre-edit recording checks (this turn):
- Git status/diff stats/recent log: PASS / exit 0; same clean audited HEAD/main.
- python scripts/check_agent_state.py: PASS / exit 0; six existing bindings,
  one LEGACY_FORMAT and four SUPPLEMENTAL_PATCH warnings.
- python -B stdin snapshot capture: PASS / exit 0; all 145 raw files equal
  reviewed Git blobs and decode strictly as UTF-8; index identity captured above.
- Post-write checker in text and JSON modes: PASS / exit 0 each; seven records
  validated, including the new audit at historical snapshot 4e143bb. The same one
  LEGACY_FORMAT and four SUPPLEMENTAL_PATCH warnings remain; no new warning.
- git diff --check and git diff --cached --check: PASS / exit 0 each. The first
  command inspects tracked diffs only; separate stdin QA covered new documents.
- Final Python -B stdin documentary/preservation QA: PASS / exit 0; 145 original
  subjects preserved (143 other files unchanged and two additive-only pointers),
  exact five-path delivery, 90 recognized local links/anchors, strict UTF-8,
  final newlines/whitespace/fences, six-finding coverage and the four repair
  specifications' readiness fields. These field checks supplement manual
  specification review; they do not establish semantic permission or acceptance.
- Index-entry digest, HEAD/main and zero remotes: unchanged. Existing records,
  all product source/tests/config/lock/workflow/migrations and canonical 4.2B
  taskboard/ExecPlan are byte-identical to the original manifest. The audit record
  SHA-256 is 132d2f7e8cafe28c4a68be2c18e5991733593449e9b45ec82077ba575e8e83d9.
- Initial recording QA helper FAIL / exit 1: an over-escaped regex failed to
  locate the binding; a follow-up orchestration attempt also had a JavaScript
  template syntax error before tool execution. Corrected the in-memory helpers
  only; the completed QA above passed. Neither failure changed a subject or
  supplied a false PASS. The immutable audit record was not edited to fix QA.
- Application/full runner/Ruff/pytest/mypy/DB/network/CI: SKIPPED by current
  recording/planning scope; original audit results remain historical.

## Outcomes & Retrospective

Recording/specification and offline validation are complete. No finding
has been remediated or marked closed. The new task entries are sufficient to
resolve bounded future work from repository evidence, while actual execution
requires its grant and named gates. This author is the planner/recorder and cannot
supply independent review of this planning delivery.

## Final handoff / next action

After offline QA, stop at documentation delivery / independent review pending.
Review the new record, taskboard, ExecPlan and additive handoffs if requested;
then obtain only the exact task/decision/verification authority needed for future
work. Do not execute PUB-001 or any other task during this recording request.
**SECURITY HOLD remains ACTIVE; no publication is authorized.**
