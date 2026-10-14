# Checkpoint 4.2A — Domain Validation execution and remediation

This is a living ExecPlan maintained under [.agent/PLANS.md](../../.agent/PLANS.md).
It records the staged implementation, review findings and evidenced remediation;
it does not reconstruct a fictional original plan. The earlier Agent Workflow
Foundation setup tasks excluded application remediation. The current user request
on 2026-10-08 authorizes M2/M3/M4 after the Foundation commit.

Execution status: **IMPLEMENTED**. Remediation: **IMPLEMENTED** (M2/M3). Historical verification:
**VERIFIED** for the prior implementation run and fresh foundation verification;
final post-remediation verification: **VERIFIED**; agent architecture review **PASS**. Human
approval: **PENDING**. Commit: **PENDING**, with no commit authorization.

## Objective and motivation

Execute Domain Validation for an IN_PROGRESS Workflow using its exact pinned
source DatasetVersion, plugin registration/version, and validation configuration.
Preserve one official ValidationResult, distinguish domain invalidity from technical
failure, and keep plugin computation outside ordinary database transactions.
M2/M3 now make plugin exception handling meet review expectations and keep tests
compatible with later checkpoint tables. Final human architectural acceptance remains pending.

## Baseline and initial repository state

Last completed feature checkpoint is 4.1B at **801b2bb**, `feat: implement workflow
context and state foundation`. This was the historical HEAD observed during
foundation startup, not a prediction of HEAD after foundation is committed.
Foundation startup observed 13 4.2A paths staged,
uncommitted, and no uncached diff; staged diff was 1608 insertions/11 deletions.
The existing implementation, tests, migration, and checkpoint report are protected
throughout foundation setup. Do not reset, stash, unstage, discard, switch branches,
create worktrees, commit, push, or perform application remediation during setup.

Current authorized remediation startup: HEAD **2b2bbef**, `chore: establish agent
workflow foundation`; all ten Foundation files are committed. The same 13
checkpoint paths remain staged/uncommitted, with no initial unstaged diff.
Preserve those exact index entries; record remediation as unstaged changes only.

The user reports a completed architecture review with two implementation findings
and a required report/verification update. Code inspection confirms those findings.
The report's earlier statement that no blockers remain was superseded by that
review; the current authorized remediation corrects it with executed evidence.

Migration file head is **e72a9c418b06**, following **ca6f9e2b3104**. The implementation
report records that development was upgraded to this head. During prior foundation
setup, `alembic current` could not connect to localhost:55432 (WinError 10061).
During targeted foundation remediation, a fresh permitted run verified live current
and file head at e72a9c418b06 and all 301 tests passed. Historical availability
limitations and fresh results are distinguished below. Post-remediation verification
is recorded below; human approval remains required.

## Sources and architectural constraints

Read the relevant sections of [Implementation Plan](../implementation-plan.md)
(10–13 transactions, 16–21 plugins/execution, 30 duplicates, 46–47 verification,
53 validation/preprocessing), [Architecture](../architecture.md),
[Domain Contract](../domain-contract.md), [Module Interface Design](../module-interface-design.md)
(70–71 validation, 85/88 transactions, 93–94 guarding, 101–103 errors/authorization),
[Workflow State Model](../workflow-state-model.md),
[Lifecycle Data Model](../lifecycle-data-model.md), and [Requirements](../requirements.md).

Use [4.1A](../checkpoint-4.1a.md), [4.1B](../checkpoint-4.1b.md), and the existing
[4.2A report](../checkpoint-4.2a.md) as implementation evidence. Accepted concurrency
is recorded in [ADR 0001](../adr/0001-validation-invocation-concurrency.md); the
existing [modular-monolith ADR](../decisions/ADR-001-modular-monolith.md) remains intact.
Core owns entities/transitions, plugins own domain rules, and cross-module access
uses public queries/resolution. Exact versions, guarded states, provenance, and
atomic invalid evidence/VALIDATION_FAILED must remain unchanged during remediation.

## Scope and explicit exclusions

Already implemented: ValidationResult ORM/repository/migration/snapshots/queries,
DomainValidationCoordinator, typed VALIDATION failures, authorization/pinning,
short transactions, bounded guard, unit/PostgreSQL/architecture coverage, and report.

Current remediation scope: invocation exception classification, affected tests,
replacement of the brittle downstream-table assertion, checkpoint report update,
full verification, and review evidence. Preserve the accepted transaction/concurrency
design and avoid broader refactoring. The setup task creates workflow guidance,
skills, runner, status, this plan, and ADR only.

Excluded: preprocessing/training/evaluation/gate/review execution, complete
orchestrator, API/CLI features, workers/queues, dependencies, ValidationRun,
new Workflow states, general retry engine, distributed exactly-once claims,
automatic staging/commit/push, and destructive development database operations.

## Relevant modules and public interfaces

- `src/ai_lifecycle/workflow/validation.py`:
  `DomainValidationCoordinator(session_factory, resolver_factory=PluginResolver)`;
  `execute_validation(workflow_id, actor)` returns `ValidationExecutionOutcome`.
  It owns independent preflight/completion Sessions. `_INVOCATIONS` is the shared
  bounded process guard; `_complete` atomically records evidence/state.
- Workflow models/repository/schemas/service/state own ValidationResult, frozen
  snapshots, public WorkflowQueryService evidence queries, and `require_transition`.
- DatasetQueryService loads only the source DatasetVersion by pinned UUID.
- PluginRegistryQueryService loads the pinned registration; PluginResolver resolves
  its exact `(plugin_id, version)` for VALIDATION and verifies eligibility/integrity.
- Domain Contract exposes ValidationInput, ValidationOutput and ValidationCapability;
  the fake implementation is `src/ai_lifecycle_plugins/fake_demo/__init__.py`.
- Public lower-level commands flush only; the coordinator owns its own transactions.
  Only the initiating ML_ENGINEER may execute validation; no generic state mutator.

## Milestones and Progress

### M1 — Implementation and prior verification (retrospective)

Implementation exists in the staged diff. The existing report and earlier executed
output supply historical evidence, including migration preservation and 301 tests.

- [x] Implement ValidationResult persistence and immutable query snapshots.
- [x] Resolve exact source/plugin/config context and invoke the real fake capability.
- [x] Persist true evidence/IN_PROGRESS and atomic false evidence/VALIDATION_FAILED.
- [x] Persist expected technical FAILED outcomes without evidence; propagate DB errors.
- [x] Keep plugin invocation outside transactions and guard same-process overlap.
- [x] Run the prior full suite: 301 passed before remediation.
- [x] Verify prior disposable migration roundtrip and metadata comparison.
- [x] Record the accepted P0 concurrency decision without distributed guarantees.

### M2 — Authorized plugin exception remediation (IMPLEMENTED / VERIFIED)

The invocation-only try/except in `validation.py` now re-raises SQLAlchemyError
and classifies all other Exception subclasses as sanitized technical execution
failures. BaseException termination propagates. Preserve
database/infrastructure exception propagation, safe failure messages, no fabricated
evidence, and rollback on failure to record FAILED. Keep lookup, Core programming,
output validation, and persistence boundaries separate; do not turn every exception
in the coordinator into a terminal Workflow failure.

- [x] Define the invocation-boundary classification/exclusions from actual exception
  types and review expectations; record the rationale without changing architecture.
- [x] Update only the necessary exception handler and affected tests.
- [x] Verify representative ordinary plugin errors (including TypeError/AttributeError
  and the existing AssertionError scenario) produce durable VALIDATION-stage FAILED,
  no result, sanitized details, and released invocation guard.
- [x] Verify SQLAlchemy/database/infrastructure errors still propagate, with no false
  durable FAILED claim; preserve flush/commit rollback tests.
- [x] Verify errors outside the plugin boundary retain their appropriate propagation.

### M3 — Future-compatible downstream test remediation (IMPLEMENTED / VERIFIED)

`test_warnings_and_domain_invalid_outcomes` now checks forbidden downstream calls,
VALIDATION-only resolution and coordinator writes only to Workflow/ValidationResult.
The previous future-table-absence assertion was removed; later checkpoints can
introduce tables without invalidating this behavioral coverage.
Use existing invocation spies/forbidden doubles and module-owned evidence queries
where those entities exist; do not add future entities merely to test their absence.

- [x] Remove the table-absence assertion while retaining all true/false evidence,
  warnings, terminal-state, immutability, and repeated-execution coverage.
- [x] Add or retain behavioral coverage independent of future table existence.
- [x] Run the focused Domain Validation tests against reachable PostgreSQL: 54 passed.

### M4 — Final verification and documentation (VERIFIED)

The configured PostgreSQL service must be reachable before full verification;
do not reset/create a replacement database under this plan without authorization.
Remediation is expected to need no new migration. Inspect both staged and unstaged
contents so review sees the complete final implementation.

- [x] Update `docs/checkpoint-4.2a.md` with final exception policy, future-compatible
  tests, review resolution, and actual executed results.
- [x] Run `& .\scripts\verify.ps1` under Windows PowerShell 5.1 with explicit
  `-DevelopmentTestDatabaseTarget` permission for the confirmed development/test
  target; require every check PASS. Follow `.agent/PLANS.md` for target safety.
- [x] Confirm live Alembic current equals file head and metadata comparison is clean.
- [x] Review pinning, authorization, transitions, atomicity, invocation overlap,
  official-result uniqueness, and crash/cross-process limitations.
- [x] Update this plan and `docs/current.md` with exact results and remaining findings.

### M5 — Human approval and commit (PENDING)

- [ ] Obtain explicit human approval of the reviewed final implementation.
- [ ] Obtain explicit commit authorization; inspect/stage only approved paths.
- [ ] Commit only when authorized and record the actual resulting commit.
- [ ] Mark checkpoint completed only after its acceptance/review gates are satisfied;
  advance to 4.2B only under a subsequent authorized task.

## Acceptance criteria / Definition of Done

The three lifecycle outcomes remain correct: true persists one result and leaves
IN_PROGRESS; false persists one result atomically with VALIDATION_FAILED; genuine
technical failure persists FAILED without business evidence when durable recording
succeeds. Authorization cannot fail another actor's Workflow. Exact provenance,
output structure/immutability, and state guards are preserved. No ordinary DB
transaction/row lock spans plugin execution. Same-process overlap is rejected,
official results remain unique, and no crash/distributed invocation guarantee is
claimed. Plugin-origin exception remediation and future-compatible test coverage
must meet review expectations. Final full verification and architecture review
must pass, with explicit human approval separately recorded before completion.

## Test strategy

Use `tests/integration/test_domain_validation.py` for real fake invocation,
exact context, true/false/warnings, technical output/execution failure, eligibility,
authorization, database constraints/rollback, transaction boundary, overlap, and
completion races. Remediated tests classify plugin TypeError and AssertionError as
technical failures, retaining infrastructure/termination propagation. Keep the
prior Workflow state/pre-execution/caller-transaction tests unchanged unless a
demonstrated remediation defect requires a narrowly authorized change.

Use `tests/unit/test_validation_evidence.py` for strict/recursive evidence and guard
behavior; `tests/contract/` and `tests/architecture/` for typed plugin/public module
boundaries. Full verification is the runner plus review, not a fixed expected test
count. After remediation, report the actual collected/passed count.

## Migration and recovery

The existing new revision is `e72a9c418b06 -> ca6f9e2b3104` (down_revision), and
creates only validation_results with UNIQUE(workflow_id) and RESTRICT Workflow FK.
`migrations/env.py` already loads the owning models. Earlier disposable roundtrips
preserved five prior-module sentinel records; the development upgrade preserved
existing rows. These are historical results recorded in the report.

No migration/schema change is intended for remediation or foundation setup. Read
heads/current/check once infrastructure is reachable. Never downgrade/reset/stamp/
drop development to test the chain. A rollback of this migration drops validation
evidence and is destructive; disposable roundtrip testing needs an explicitly
owned target and authorized creation/cleanup. Preserve history and transaction
recovery; database exceptions must not be reported as successfully recorded FAILED.

## Risks and open questions

- PostgreSQL refused connections during prior setup but is reachable in the fresh
  foundation run; reconfirm availability and explicit target permission on resumption.
- Ordinary plugin errors are now classified only at invocation, excluding
  SQLAlchemyError and BaseException; keep the boundary narrow in future changes.
- Prior green tests encode the policy now flagged by review and cannot prove the
  revised behavior. Future table absence is not an invariant.
- Concurrency is intentionally one executor process; stronger invocation guarantees
  require a separately accepted execution claim/idempotency design.
- Foundation skill discovery must be observed in a fresh session, not inferred
  from the files' existence. No dependency installation or tool integration is needed.

## Decision Log

The user-supplied accepted decisions are bounded process-local guard, no DB
transaction over invocation, one official result, no cross-process/crash exactly-once,
and no ValidationRun/distributed infrastructure. [ADR 0001](../adr/0001-validation-invocation-concurrency.md)
owns their rationale and revisit conditions. Their original approval date is unknown;
recording them now does not approve the implementation.

Foundation scope is documentation/instructions/skills/verification runner only.
During setup remediation was recorded but not executed, as explicitly required
then. The current user request authorizes M2/M3/M4. No conflicting concurrency decision was
found; the broad interface scheduling allowance is future flexibility, not a
requirement to deploy multiple executors in this checkpoint.

## Surprises & Discoveries

- Historical Foundation startup matched the user's Git description: 13 staged files,
  HEAD 801b2bb, no uncached diff.
- The migration file head matches the expected e72a9c418b06, but current database
  connectivity differs from the prior successful session (WinError 10061).
- A modular-monolith ADR already exists in `docs/decisions/`; the requested ADR
  starts `docs/adr/` without replacing or renumbering that earlier record.
- Current remediation startup confirmed Foundation commit 2b2bbef with the same
  protected index; PostgreSQL was reachable and passed fresh target/revision checks.

## Progress log

2026-10-08, foundation setup: inspected Git, architecture/implementation documents,
actual validation/test boundaries, and official Codex conventions. Recorded staged
implementation and review findings without modifying 4.2A. Created planning/status/
skill/runner/ADR foundation files. Fresh foundation checks and preservation evidence
are recorded below. Historical implementation dates are not inferred.

2026-10-08, targeted foundation remediation: corrected only six existing foundation
files for Windows PowerShell 5.1, explicit database-target permission, and factual
handoff status. Source UTF-8 was already valid; no encoding repair was needed.
Preserved the accepted ADR, other three skills, exact staged index and HEAD.
No application remediation, new agents/skills/dependencies, staging or commit.

2026-10-08, final foundation correction: require successful target safety,
heads/current reads and migration agreement before schema-dependent checks.
Tested the actual runner control flow with in-memory command fixtures under
Windows PowerShell 5.1; no actual database was accessed or modified.

2026-10-08, authorized M2/M3/M4 application remediation after Foundation commit
2b2bbef: implemented invocation-only Exception classification excluding
SQLAlchemyError/BaseException, replaced future-table absence with behavior/write
observations, and passed 54 focused PostgreSQL regressions. Standard Windows
PowerShell 5.1 verification passed with 312 tests and current/head e72a9c418b06.
Scoped agent architecture review PASS; human review/approval and commit pending.
Original 13 index entries preserved; five scoped files have unstaged corrections.

## Verification Results

Historical evidence: `docs/checkpoint-4.2a.md` records Ruff/format/mypy PASS,
**301 passed**, metadata PASS, disposable roundtrip preservation, and development
upgrade to e72a9c418b06. This is prior implementation verification only.

Prior foundation setup session: Git/HEAD/staged scope and file head inspected; live Alembic
current **FAIL**, connection refused at localhost:55432. At that point, fresh full
verification was blocked. Historical foundation run from outside the repository:

| Check | Result / evidence |
| --- | --- |
| Ruff lint | PASS, all checks passed |
| Ruff format check | PASS, 82 files already formatted |
| Mypy src migrations tests | PASS, no issues in 75 source files |
| Alembic heads | PASS, e72a9c418b06 (head) |
| Alembic current | FAIL, exit 1; localhost:55432 refused connection, WinError 10061 |
| Current/head agreement | SKIPPED, live revision unavailable |
| Full pytest / Alembic metadata | SKIPPED, unavailable database; no setup/migration attempted |
| Git uncached/cached whitespace | PASS |
| Runner overall | FAIL, native exit 1 preserved; no false overall PASS |
| Partial unit/contract/architecture tests | PASS, 167 passed; explicitly not the full suite |
| PowerShell parse | PASS |
| Four skill-creator frontmatter validators | PASS for all four skills |
| Skill names/descriptions/links | PASS, names match directories; distinct triggers; local links exist |
| Controlled runner checks | PASS, exit 7 preserved; exit-zero stderr diagnostics accepted; revision parsing correct |
| Git preservation | PASS, full index entries and HEAD identical to startup; uncached tracked diff empty |

Only the ten requested foundation files were created, unstaged/uncommitted. No
existing application, test, migration, or checkpoint report was edited. No commit,
dependency installation, database schema mutation, or destructive setup occurred.
Skill automatic discovery/invocation was not observed; check the selector in a fresh
session before claiming it. These checks establish foundation structure/runner
behavior, not final 4.2A verification or human approval.

### Targeted foundation remediation verification (2026-10-08)

Before the final revision-gate correction, the runner executed in **Windows PowerShell 5.1.26100.9549** from outside the
repository, with explicit permission for `localhost:55432/ai_lifecycle`. This is
fresh verification of the existing staged implementation and corrected foundation,
not completion of M2/M3 or final acceptance. PostgreSQL was now reachable; no
schema or infrastructure setup was used to obtain these results.

| Check | Result / evidence |
| --- | --- |
| Ruff lint / format / mypy | PASS; 82 formatted files, 75 source files without typing issues |
| Full pytest | PASS, 301 passed |
| Alembic heads / current / agreement | PASS, e72a9c418b06 |
| Alembic metadata | PASS, no new upgrade operations detected |
| Git whitespace / overall runner | PASS; actual child exit 0; caller directory restored |
| Database-independent subset | PASS, 167 passed; separate partial evidence |
| Default database rejection | PASS behavior: runner FAIL/exit 2; current, agreement, full pytest, metadata SKIPPED; no connection |
| Configuration-only target policy | PASS, 15 cases; explicit permission/APP_ENV, production/remote/query/driver/identity/port rejection, no credential output; no connections |
| Actual PowerShell 5.1 controlled checks | PASS; parser, exit 7 preservation, zero-exit stdout/stderr, missing native/tool exit 127, first failure, preference/location restoration |
| Overall reporting paths | PASS behavior: all PASS exits 0; required SKIPPED forces FAIL/exit 1; native FAIL/exit 7 preserved |
| Source encoding | PASS; three source documents strict UTF-8, no BOM/mojibake; no encoding repair; runner ASCII |
| Four skills / local references | PASS, valid frontmatter, names/directories and local references |
| Git and foundation scope | PASS; full index/HEAD identical to remediation startup, 13 staged 4.2A paths unchanged, uncached tracked diff empty; only six existing foundation files modified |

No PowerShell 7 installation/dependence or persistent execution-policy change.
Local-script runtime tests used child-process RemoteSigned. Target permission is
an explicit operator designation, not proof that localhost cannot forward to
production or that the server contains only test data. Configuration must remain
stable through the run; uncertain targets must be denied. Foundation files were
untracked/unstaged/uncommitted at that earlier observation; they are now committed
at 2b2bbef.

### Final revision-gate correction verification (2026-10-08)

Nine controlled cases executed the corrected runner's actual gating/reporting in
Windows PowerShell 5.1.26100.9549, replacing only command execution and the source
of the repository path in memory. No native Alembic/pytest command or database
connection ran in these cases. Matching single/multiple-head sets allowed both
schema checks and exited 0. Mismatch, partial multi-head sets, unparseable current
or empty heads recorded agreement FAIL, skipped pytest/metadata and exited 1.
Failed heads/current reads and unsafe targets skipped both checks and preserved
exit 9/7/2 respectively. Caller-directory restoration passed for every case.
Separate native helper checks passed: exit 7, harmless zero-exit stderr/stdout,
first failure and preference restoration. PowerShell parsing, Ruff lint/format,
mypy and both Git whitespace checks passed. Exact index/HEAD preservation passed;
all 13 staged paths remain unchanged. This correction did not rerun full pytest
or live metadata; the preceding 301-test evidence is historical for this change.
Human review remains pending. No schema/Git mutation, application edit or commit.

### Authorized application remediation verification (2026-10-08)

| Check | Result / evidence |
| --- | --- |
| Configuration-only safety / standard runner safety | PASS; confirmed development identity localhost:55432/ai_lifecycle unchanged |
| Focused PostgreSQL Domain Validation | PASS, 54 tests (13.89s) |
| Windows PowerShell 5.1 standard runner | PASS, every required check; actual child exit 0 |
| Ruff lint / format / mypy | PASS; 82 formatted files, 75 source files without typing issues |
| Alembic heads / current / agreement | PASS, e72a9c418b06 |
| Full pytest | PASS, 312 tests (22.85s), including prior checkpoints |
| Alembic metadata | PASS, no new upgrade operations; no migration applied |
| Git staged / unstaged whitespace | PASS |
| Exact index / HEAD preservation | PASS; original 13 staged paths and full index unchanged; HEAD 2b2bbef |

Invocation regressions cover eight ordinary exception types, SQLAlchemyError and
OperationalError exclusion, KeyboardInterrupt/SystemExit/GeneratorExit propagation,
guard release, preparation/output programming errors, and RuntimeError/TypeError
completion flush/commit rollback. Downstream regressions preserve true/false
evidence, warnings, immutability, atomic state and duplicate rejection, observe only
VALIDATION resolution and Workflow/ValidationResult writes, and forbid downstream
plugin capabilities without table-existence assumptions. No future entities or
migrations were created. Prior disposable migration roundtrips are historical,
not rerun or implied by the metadata check. No tests were skipped in the full run.

## Review and approval status

Prior review required plugin exception classification, future-compatible downstream
coverage and report/full verification. Those findings are now resolved in the
unstaged remediation. Final scoped agent architecture review **PASS**:

- Resolved MAJOR: ordinary plugin invocation errors now become sanitized technical
  FAILED without evidence; SQLAlchemy/BaseException and completion failures retain
  propagation. Invocation handler alone changed in `validation.py:245-254`.
- Resolved MINOR: `test_warnings_and_domain_invalid_outcomes` now observes behavior
  and writes, with no absence-of-future-table assumption.
- PASS: exact source/plugin/config pinning, actor ownership/state guards, valid/
  invalid/technical outcomes, atomic evidence/state, rollback and commit-before-return,
  no transaction/row lock across invocation, shared bounded guard, one official
  result and future-table compatibility; code and 54 focused/312 full tests support it.
- OBSERVATION: accepted process-local guard and cross-process/crash invocation
  limitations remain. UNIQUE and completion locks protect official evidence, not
  exactly-once invocation. Ambiguous commit requires durable queries; plugins remain
  trusted in-process code with the documented eligibility-check-to-call window.

No remaining BLOCKER/MAJOR/MINOR finding in this scope. Human architectural review,
approval and staging/commit authorization are **PENDING**. No human reviewer/date
is invented; agent PASS is not checkpoint APPROVED or completed status.

## Outcomes & Retrospective / final handoff

M2/M3 remediation is implemented and verified; M4 verification and scoped agent
review passed. Checkpoint 4.2A remains IMPLEMENTED, with human approval and commit
pending. Foundation's ten files are committed at actual HEAD 2b2bbef. Original
13 staged implementation paths remain unchanged; five files contain unstaged
remediation/documentation updates. No concurrency redesign, schema change, dependency
installation, 4.2B work, staging, commit or push occurred.

Exact next action: stop for human architectural review of the full staged contents
plus unstaged corrections. Only subsequent explicit human approval and staging/
commit authorization can advance M5. Inspect `docs/current.md`, Git and target
safety afresh before any authorized resumption; do not invent a future commit.
