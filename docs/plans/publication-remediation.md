# Publication remediation ExecPlan

Created 2026-10-16 (Asia/Bangkok), from the actual read-only
[audit](../reviews/publication-readiness-audit/2026-10-16-r01.md).
This is a bounded repository-readiness workstream, not a new product checkpoint.
The [publication taskboard](publication-remediation-tasks.md) is its sole canonical
task/state/authorization record. The 4.2B board, product ExecPlan, accepted ADRs,
prior evidence, exhausted S1 typing retry and SECURITY HOLD remain authoritative
and unchanged by this planning delivery.

## AUD-02 / PUB-001 human acceptance and completion — 2026-10-18 (Asia/Bangkok)

**PUB-001 DONE; AUD-02 closed for its bounded reviewed repair scope.** The
[canonical acceptance ledger](publication-remediation-tasks.md#aud-02--pub-001-human-acceptance-and-completion--2026-10-18-asiabangkok)
records the direct human acceptance of the current **PASS WITH NON-BLOCKING
NOTES**, explicitly including PUB001-N01, and conditional authority to record
DONE. This is acceptance/completion recording, not implementation or a new review.

Completion assessment against the board's shared and PUB-001 requirements:

- Implementation: the nine allowed test files resolve exactly 8 I001, 1 F401,
  5 E501 and the format failure. Independent import/AST inspection confirms
  preserved test bodies, fixtures, aliases and database/migration admission.
  Separately accepted GOV-TYP-001 changes retain their own ownership.
- Verification: the independent review executed full-repository Ruff lint/format
  PASS, 44 offline guard tests PASS, baseline reproduction and preservation
  checks PASS. The supplied shared full runner reports Overall PASS, canonical
  mypy PASS and 980 passed / 4 skipped; its disclosed skip/provenance limits below
  remain in force. No application/full runner, typing or DB rerun occurs here.
- Independent review and durable recording: review
  [`aud02-pub001-2026-10-18-r01`](../reviews/publication-PUB-001/aud02-pub001-2026-10-18-r01.md)
  is PASS WITH NON-BLOCKING NOTES, with no blocking finding. Pre-edit checker
  PASS validates all 17 review bindings; all 25 PUB-001 reviewed subjects match
  live hashes/sizes. The immutable v2 record/archive are preserved.
- Human acceptance and completion authority: received 2026-10-18 for that exact
  review and PUB001-N01. This instruction supplies both remaining gates;
  the canonical policy does not require a commit before DONE.

PUB001-N01 remains an accepted non-blocking limitation: mixed-working-tree shared
verification is not isolated final-candidate certification. At the next separately
authorized full run, retain the raw log durably with execution-time
candidate/HEAD/index manifest. No new run or implementation edit is required now.
The historical pending handoffs below are superseded for PUB-001 only. PUB-V01
and other tasks/findings remain unchanged; the original audit FAIL is immutable.
SECURITY HOLD ACTIVE; no publication authorized. Next action is separately scoped
work, not automatic execution of another task or Git recording.

## AUD-02 / PUB-001 shared full-verification evidence — 2026-10-18 (Asia/Bangkok)

Direct human instruction authorizes recording the current fresh full-verification
PASS as shared evidence for AUD-02, with working-tree provenance and limitations;
implementation, index, staging, commit and push changes are expressly excluded.

**PUB-001 remains IMPLEMENTED; shared full-verification PASS recorded;
independent re-review, human acceptance and completion recording remain pending.**
This supersedes the older missing-full-run blocker for evidence reuse only. It is
not a task-only or index-only candidate verification, independent finding closure,
READY_FOR_REVIEW, DONE or final publication-candidate verification under PUB-V01.
Other publication tasks and the original immutable audit FAIL remain unchanged.

### Provenance and supplied results

Reuse the [existing supplied-run evidence](immutable-evidence-whitespace.md#fresh-full-verification-recorded--2026-10-18-asiabangkok).
Source: `C:\Users\Nguyen\AppData\Local\Temp\gov-ws-001-full-verification-20261018-085424.log`,
48,462 bytes, UTF-16 with BOM; raw SHA-256 rechecked during this recording:
`b7d1f1192ca55947839ba4218392e0aba15967c73e7cd0335ed70b65f35d7f1c`.
The external Temp log is not a durable repository review archive.

The supplied run was on the **current working tree**, including mixed AUD and
governance changes, not an isolated AUD-02 task-only or index-only candidate.
The raw log has no complete execution-time HEAD/index/subject manifest; no exact
candidate binding or proof that each tested byte still matches live is inferred.
This recording adds documentation after the run. Human-reported `VERIFY_EXIT=0`,
`HEAD_PRESERVED=True` and `INDEX_PRESERVED=True` are absent from the raw transcript
and retain human-report provenance. The transcript itself reports Overall PASS
and every runner gate PASS/0. No full runner, mypy, pytest or DB command is rerun
or newly authorized by this recording.

- Ruff lint/format and canonical `uv run --no-sync mypy src migrations tests`:
  PASS/0; mypy reports 93 source files.
- Full pytest: PASS/0, **980 passed, 4 skipped in 368.36s**.
- Target safety, Alembic heads/current, migration agreement and metadata check:
  PASS/0; target `localhost:55432/ai_lifecycle_m2_test`, revision `b62f4e9a730c`.
- Both worktree/index whitespace policy gates: PASS/0. Cached raw Git remains
  **FAIL/2 with 58 eligible immutable-evidence findings**; raw FAIL is preserved.
- Skips: destructive migration scenario lacks explicit new-disposable-target
  opt-in; three actual-symlink cases are unavailable on this platform. Exact
  test locations are in the linked supplied-run evidence. No new destructive
  migration-roundtrip or actual-symlink coverage is claimed.

### Remaining boundary

Shared runner PASS supplements AUD-02's targeted Ruff/guard evidence; it does
not establish behavioral identity of the present mixed changes or close AUD-02.
Next: separately authorized independent AUD-02 re-review against the actual
current diff and this evidence, then its separate recording/acceptance/completion
gates. A stable final candidate and PUB-V01's remaining prerequisites still apply
before any final publication-readiness claim. No AUD-03 review finding, product
state, historical record or security gate is closed here. SECURITY HOLD ACTIVE.

## Objective and motivation

The later AUD-02 / PUB-001 grant and result are in its
[execution handoff](#aud-02--pub-001-execution--2026-10-16). This permits only the
specified test import/format repair and evidence updates; earlier observations
and AUD-03 work remain preserved as dated evidence.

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

AUD-02 execution (2026-10-16): all nine permitted test subjects still matched the
audited revision despite separate uncommitted AUD-03 work. Fresh checks reproduced
the exact finding. The derived current-stage no-implementation summary is stale;
the canonical publication board governs this repair. AUD-04 pointer reconciliation
remains separate, so no derived binding was refreshed.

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

- 2026-10-16: direct **“Làm AUD-02.”** grants PUB-001's bounded import/format
  remediation and offline verification. Preserve AUD-03 work and immutable review
  evidence; stop IMPLEMENTED with full verification BLOCKED at PUB-V01's gates.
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

Later AUD-02 outcome: the bounded repair and targeted checks pass, as recorded
below. This supersedes the original no-remediation observation for PUB-001 only;
independent finding closure, full verification and acceptance remain pending.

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

## AUD-03 / PUB-002 execution — 2026-10-16

### Authority, baseline and implemented outcome

Direct human instruction: **“Làm AUD-03.”** The immutable audit maps this finding
uniquely to PUB-002. All eight readiness elements resolve from its task entry,
shared requirements and this plan's seven-message table. This grant covers only
Workflow failure production, new offline regression tests and bounded progress/
handoff evidence. Baseline: main / d6733f42456e218a2ef92ae0b1a8d8aa12e0d395,
clean worktree/index and no remotes; governance checker PASS. The newer
publication-recording-planning review is present with PASS and no findings;
older pending-review prose is historical, not a reason to redo that review.
No human acceptance is inferred. AUD-04 reconciliation remains a separate task.

Subject paths: src/ai_lifecycle/workflow/service.py and new
tests/unit/test_preexecution_diagnostics.py. Evidence paths: this plan, its board
and an additive docs/current.md handoff. All other tracked files are protected,
including integration tests, schemas, loader/resolver, immutable review records,
product board/plan, artifact_store.py, config/lock, migrations and CI.

The private PRE_EXECUTION exception now accepts only a typed code and optional
capability; it constructs the failure reason using the exact fixed-message table.
Every production branch uses it, including invalid persisted configuration,
unavailable dataset/plugin/policy/capability and exact-pin mismatch. Raw exception
strings and interpolated identities no longer enter the produced message.
Public schemas, code/stage/capability semantics, caller-owned flush-only transaction,
role/owner guards, transition guards and exception catch boundaries are unchanged.
Historical arbitrary messages and invalid stored configuration remain readable.

Forty new offline cases exercise the actual start/query services, a real in-memory
Workflow model and fake repository/session/public adapters. They cover all seven
codes over sixteen failure paths; synthetic credential/path and Pydantic input
markers; authorization rejection; SQLAlchemyError, RuntimeError, KeyboardInterrupt
and SystemExit propagation at lookup/resolution/flush boundaries; success/repeated
start; and historical payload readability. A failed flush may leave Python fields
mutated: the test asserts propagation and caller-owned recovery, not rollback or
durable persistence. No DB connection or persistence claim is made.

### Executed verification and limitations

All commands below used the existing .venv, without dependency installation.

- Pre-edit `python scripts/check_agent_state.py`: PASS / exit 0; eight records
  validate, with the existing one LEGACY_FORMAT/four SUPPLEMENTAL_PATCH warnings.
- RED: `.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_preexecution_diagnostics.py`:
  expected FAIL / exit 1, **16 failed, 24 passed**. The actual resolver failure
  exposed the synthetic marker/path in returned messages; invalid configuration
  exposed raw Pydantic input details. No actual secret was used.
- GREEN: `.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_preexecution_diagnostics.py tests/unit/test_workflow_schemas.py tests/unit/test_workflow_state.py tests/architecture`:
  PASS / exit 0, **140 passed** (final source/test contents, 4.84 seconds).
- `.venv/Scripts/ruff.exe check --no-cache --output-format concise src/ai_lifecycle/workflow/service.py tests/unit/test_preexecution_diagnostics.py`:
  PASS / exit 0, All checks passed.
- `.venv/Scripts/ruff.exe format --check --no-cache src/ai_lifecycle/workflow/service.py tests/unit/test_preexecution_diagnostics.py`:
  PASS / exit 0, two files already formatted. Initial new-test lint/format errors
  were fixed only within that new file before the final checks.
- `.venv/Scripts/ruff.exe check --no-cache --output-format concise .`:
  FAIL / exit 1, the same AUD-02 **8 I001 + 1 F401 + 5 E501**, entirely in
  unchanged integration tests and test_database_target_guard.py. No PUB-001 repair
  is included. The first baseline lint run also reported then-unformatted new-test
  lines; the final changed-file checks above resolved those new issues.
- `.venv/Scripts/ruff.exe format --check --no-cache .`:
  FAIL / exit 1, test_database_target_guard.py needs formatting; 98 files formatted.
- Standard `& .\scripts\verify.ps1`, mypy, DB/integration/Alembic and real persistence:
  SKIPPED / not run. The runner would repeat the exhausted S1 typing attempt and
  includes DB checks; PUB-V01 requires renewed exact verification/resource grants.
  No test-target permission was supplied. No product retry or prerequisite is waived.
- Post-handoff `python scripts/check_agent_state.py` and `--json`: PASS / exit 0
  each, eight records validated. The planning review now correctly matches
  historical d6733f4; the original audit still matches 4e143bb. The same one
  LEGACY_FORMAT/four SUPPLEMENTAL_PATCH warnings remain. These checks preceded
  this evidence-only result addition; source/test contents did not change.
- `git diff --check` and `git diff --cached --check`: PASS / exit 0 each.
  Python `-B` stdin QA: PASS / exit 0 for exact five-path scope, 145 protected
  tracked files byte-identical to HEAD, original current.md historical tail
  preserved, strict UTF-8/final newline/whitespace/fences and 56 local links/anchors.
  Final evidence-only documentation additions receive the same offline QA.
  Branch/main/HEAD and zero remotes are unchanged; index equals HEAD. Raw
  `git ls-files --stage -z` SHA-256:
  `9c883cee09359de2f516159ef00191bb5bb41fc098caf7e9921181fbe2d6ff48`.
- Tested source SHA-256 (service.py):
  `dc039e2cfe67d2e3fe607c5d05890a57d18e5dd58c41c55025340fdc9d557e8d`;
  test_preexecution_diagnostics.py:
  `5049a47e1dbe5d0082c5d4e015eeaece8cc6e2eafd53862dd6e04058afab0e6f`.

### Decisions, discoveries and next boundary

Decision: apply the already specified fixed descriptions at production only;
do not constrain public schema parsing or rewrite historical messages. No new
architectural decision, exception category or logging protocol is introduced.
Discovery: configuration JSON intentionally remains queryable, so sanitization
assertions target failure_reason.message rather than all snapshot user content.

Outcome: **IMPLEMENTED, targeted checks PASS; full verification BLOCKED**.
No full VERIFIED, READY_FOR_REVIEW, DONE or reviewer-confirmed AUD-03 closure is
claimed. Remaining: PUB-V01's exact verification grants and repository-wide
static prerequisites, real persistence regression, independent architecture/security
re-review, separately authorized record creation, actual human acceptance and
canonical completion recording. This implementer cannot independently review its
own fix. Git staging/commit, remote/publication and CI remain unauthorized;
SECURITY HOLD ACTIVE. No other task is started or product state advanced.

## AUD-02 / PUB-001 execution — 2026-10-16

### Authority, baseline and outcome

Direct human instruction **“Làm AUD-02.”** maps to PUB-001; its canonical entry
and shared requirements resolve all eight readiness elements. Started IN_PROGRESS,
then IMPLEMENTED with full verification BLOCKED. Baseline main /
d6733f42456e218a2ef92ae0b1a8d8aa12e0d395, empty index. Existing changes in
Workflow service.py, test_preexecution_diagnostics.py, publication-PUB-002 review
and the three shared evidence documents belong to AUD-03 and were protected.
A pre-edit 151-file hash inventory and index/HEAD fingerprint were captured for
preservation verification, but the sandbox temporary file did not survive across
commands; no successful full-inventory comparison is claimed. All nine PUB-001
subjects matched audit revision 4e143bb.

Only the eight named integration test import blocks and the offline guard test
formatting changed. Ruff sorted imports and removed only unused sqlalchemy.text
from test_preprocessing_service.py; it wrapped the five E501 lines and formatted
test_database_target_guard.py. No rule suppression or configuration change.
Database admission, assertions, autouse fixtures, environment/target requirements,
opt-ins, gateway aliases and migration safety retain their prior behavior.

### Executed verification

- Preflight `python scripts/check_agent_state.py`: PASS / exit 0, nine valid
  records; existing one LEGACY_FORMAT and four SUPPLEMENTAL_PATCH warnings.
  A second `.venv/Scripts/python.exe -B scripts/check_agent_state.py` was launched
  while the first was still pending; it also returned PASS / exit 0.
- Before repair, `.venv/Scripts/ruff.exe check --no-cache .`: FAIL / exit 1,
  exactly 8 I001 + 1 F401 + 5 E501. A concise-output repeat confirmed locations.
  `.venv/Scripts/ruff.exe format --check --no-cache .`: FAIL / exit 1,
  test_database_target_guard.py needs formatting, 98 other files already formatted.
- Bounded repair: `.venv/Scripts/ruff.exe check --no-cache --select I001,F401
  --fix <eight PUB-001 integration paths>`: exit 0, 9 fixed / 0 remaining.
  `.venv/Scripts/ruff.exe format --no-cache tests/unit/test_database_target_guard.py`:
  exit 0, one file reformatted. No repository-wide auto-fix was used.
- After repair, `.venv/Scripts/ruff.exe check --no-cache .`: PASS / exit 0,
  `All checks passed!`; `.venv/Scripts/ruff.exe format --check --no-cache .`:
  PASS / exit 0, `99 files already formatted`.
- `.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider
  tests/unit/test_database_target_guard.py`: PASS / exit 0, **44 passed in 7.14s**.
  The nested pytest admission check intentionally expects TESTS_FAILED on denied
  targets; no integration body or real DB connection is admitted.
- Diff inspection and Python AST comparison against HEAD: PASS / exit 0 for all
  nine files. Unit AST identical; integration bodies identical after excluding
  top-level imports. Import/alias multisets identical except the one authorized
  unused sqlalchemy.text removal. This supplements executed guard regressions;
  it does not claim real database integration coverage.
- Standard runner, mypy, real DB/integration and migrations: SKIPPED. PUB-V01's
  exact renewed typing authority and DB target/resource grants remain absent;
  no exhausted S1 retry was repeated. These omissions block full verification.

### Handoff and remaining gates

- Final governance checker: FAIL / exit 1, REVIEW_BINDING for the existing
  `publication-PUB-002/aud03-pub002-2026-10-16-r01.md`. Its three shared document
  subjects changed under this AUD-02 grant and the old uncommitted snapshot is
  not a reachable Git revision. All eight other records validate. Exact manifest
  checks confirm the PUB-002 source/test hashes still match; the index digest
  matches the pre-existing review. The old FAIL review and binding remain untouched;
  no refreshed binding or independent closure is fabricated. Evidence reconciliation
  needs a separately authorized operation and review of the changed scope.
- `git diff --check` and `git diff --cached --check`: PASS / exit 0 each.
  Git-scope/UTF-8/newline/fence/new-link QA: PASS / exit 0; only the nine permitted
  tests were added to the preflight changed-path set; untracked set, HEAD and
  empty index are unchanged. Existing AUD-03 documentation paragraphs are retained.
- Full-inventory preservation helper: FAIL / exit 1 twice because its temporary
  baseline was unavailable across sandbox commands, including by the original
  absolute path. Replaced by Git scope/index/HEAD checks and the pre-existing
  PUB-002 source/test manifest checks above; no full byte-inventory PASS claimed.

- [x] Reproduce all AUD-02 failures against unchanged audit subjects.
- [x] Apply only the nine permitted import/format repairs.
- [x] Full-repository Ruff and affected offline guard checks pass.
- [ ] Full standard verification under PUB-V01's exact grants.
- [ ] Independent re-review, separately authorized evidence recording, human
  acceptance and canonical completion recording.

Status: **IMPLEMENTED; full verification BLOCKED**, not VERIFIED,
READY_FOR_REVIEW or DONE. AUD-02's original audit FAIL is immutable; this is
implementer evidence, not independent finding closure. Changes remain unstaged;
no commit/publication authority. SECURITY HOLD ACTIVE.
