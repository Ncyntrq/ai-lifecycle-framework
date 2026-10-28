# WP-PUB-01 — Workflow PRE_EXECUTION diagnostic cleanup

```yaml
work_package_id: "WP-PUB-01"
title: "Preserve safe produced Workflow PRE_EXECUTION diagnostics"
work_stream: "publication"
author_role: "Codex GOV-WP-001 M2 specification author; no code authored in M2"
reviewer_role: "Antigravity independent AI assistant session (wp-pub-01-2026-10-26-r01 PASS)"
baseline_revision: "d6733f42456e218a2ef92ae0b1a8d8aa12e0d395"
target_files:
  - "src/ai_lifecycle/workflow/service.py"
  - "tests/unit/test_preexecution_diagnostics.py"
  - "docs/work-packages/publication/WP-PUB-01.md"
  - "docs/plans/publication-remediation-tasks.md"
  - "docs/plans/publication-remediation.md"
  - "docs/current.md"
excluded_files:
  - "src/ai_lifecycle/workflow/schemas.py"
  - "src/ai_lifecycle/plugin_management/"
  - "src/ai_lifecycle/infrastructure/artifact_store.py"
  - "tests/integration/"
  - "migrations/"
  - "pyproject.toml"
  - "uv.lock"
  - ".github/"
  - ".agent/PLANS.md"
  - "scripts/"
  - "docs/reviews/"
  - "docs/review-snapshots/"
prerequisites:
  - "PUB-002 / AUD-03 canonical repair requirements; existing implementation retained"
  - "M2 specification review r02 PASS and human acceptance recorded on 2026-10-26"
  - "Exact/native-admin/full-run/contract DB verification PASS on 2026-10-26; independent re-review and acceptance pending"
dor_status: "SATISFIED"
lifecycle_state: "ACCEPTED"
```

## Baseline and canonical mapping

Specification adopted; native full verification completed on 2026-10-26.
**ACCEPTED / COMPLETED**. [Current qualification/evidence](../../plans/publication-remediation.md#wp-pub-01-native-qualification--2026-10-26)
supersedes prior M2/runtime-pending wording for this WP. This WP maps to
[PUB-002 / AUD-03](../../plans/publication-remediation-tasks.md#pub-002--sanitize-produced-pre_execution-failure-messages),
not PUB-001 or the whole publication program. At M2 observation on 2026-10-26
(Asia/Bangkok), branch `main` / baseline above has 65 staged foundation paths and
eight unstaged overlay paths. `service.py` is an unstaged repair;
`test_preexecution_diagnostics.py` is untracked. HEAD does not contain this repair.
Preserve those bytes and all unrelated staged/untracked work. Future execution
must capture fresh subject hashes and index/worktree identity before edits.

Canonical implementation state is IMPLEMENTED, verification VERIFIED; independent
runtime/security re-review and acceptance pending. This is imported work, not a new
unimplemented task. The M2 instruction, "Làm Milestone M2 của GOV-WP-001.", permits
specification authoring and offline documentation QA only. Those constraints
describe historical M2; later verification grants/results are below. See the
[registry](../README.md), whose old M2 execution row is superseded by this ledger.

## 1. Objective / expected outcome

Keep arbitrary plugin/configuration exception text out of newly produced
`failure_reason.message` row values and returned Workflow failure messages at
`WorkflowCommandService.start_workflow`, while preserving existing public behavior.
Resolve the imported repair's verification and review gates under a future bounded
grant, rather than silently including other publication overlays.

## 2. Authoritative requirements

- [Canonical PUB-002 and shared gates](../../plans/publication-remediation-tasks.md#shared-readiness-execution-and-completion-requirements).
- [Exact safe-message table and module boundary](../../plans/publication-remediation.md#modules-interfaces-and-bounded-remediation-design)
  and [historical execution evidence](../../plans/publication-remediation.md#aud-03--pub-002-execution--2026-10-16).
- [Workflow failure semantics](../../checkpoint-4.1b.md#state-and-failure-semantics),
  [transaction boundary](../../checkpoint-4.2a.md#transactions-and-concurrency),
  [module interfaces](../../module-interface-design.md), and
  [accepted validation concurrency ADR](../../adr/0001-validation-invocation-concurrency.md).
- [Task execution contract](../../agent/task_execution_contract.md) and
  [WP + independent review standard](../../plans/work-package-independent-review.md#7-independent-review-ir-protocol).

Workflow owns failure production and lifecycle transitions. Dataset, Plugin
Management and Evaluation remain behind their public services and typed contracts;
do not access their persistence or invoke long plugin computations inside ordinary
database transactions/locks.

## 3. Change boundary and exclusions

Only the two named source/unit subjects and bounded WP/board/ExecPlan/current
evidence are routine future edit targets. Existing architecture tests, Workflow
schemas/state tests, public adapters and design documents are read/execute only.
The metadata describes future scope; M2 edits only this specification and its
parent documentation deliverables.

Preserve staged foundation versions and all other overlays, especially runner,
whitespace tooling/tests and policy. No broad service refactor, transaction redesign,
preprocessing coordinator, public schema/error protocol, migration, dependency/CI
change or historical-row rewrite. Integration tests remain excluded until a separate
exact DB/scenario/path grant is recorded, as allowed by canonical PUB-002.
No environment/security changes, stage/commit/branch/worktree action, remote, push
or CI dispatch. **SECURITY HOLD ACTIVE.**

## 4. Behavioral invariants / required cases

All seven existing `PreExecutionFailureCode` values use the exact fixed text in the
linked safe-message table, including invalid persisted configuration and pinned
context mismatch. Preserve PRE_EXECUTION stage and typed `required_capability`.
Synthetic exception markers, credential-like values, paths and raw Pydantic input
details must be absent from newly produced failure messages.

Owner/role guards precede failure mutation; exact pins and state guards remain.
SQLAlchemy/infrastructure errors, unexpected exceptions and termination exceptions
must propagate rather than become negative business outcomes. Preserve flush-only,
caller-owned commit/rollback. Historical arbitrary-message snapshots remain readable;
the requirement does not remove arbitrary user content from all snapshot fields.
An in-memory fake session proves row assignment/flush behavior, not durable storage.

## 5. Preconditions, dependencies and authority

The 2026-10-16 repair grant and existing implementation are historical evidence.
A new execution request must name the bounded next operation and current subject;
it must not repeat implementation merely because a WP ID now exists. For code ready
for testing/review/delivery, load the checkpoint-verification skill and inspect fixtures.

Full verification remains subject to
[PUB-V01](../../plans/publication-remediation-tasks.md#pub-v01--verify-a-stable-remediated-candidate)
and [exact candidate admission](../../plans/exact-candidate-isolation.md).
Later GOV-TYP/GOV-ISO full-run evidence does not grant this WP a new verification
attempt, DB access, or candidate coverage. Reconcile its actual subject manifest
before relying on shared evidence. Do not renew M3-003's exhausted S1 retry through
this WP. The canonical PUB-002 row still cites AUD-02 failures although PUB-001 is
now DONE; preserve this stale wording as a reported discrepancy, not a current test
failure or permission to edit the board during M2.

M2 specification review/acceptance is recorded in the
[accepted parent plan](../../plans/work-package-independent-review.md#16-review--approval-status-and-next-action).
The instruction "Làm WP-PUB-01." authorizes bounded continuation of the existing
repair and its local verification/evidence, without restarting implementation.
Full delivery still needs stable candidate selection,
applicable verification authority and exact DB target/fixture permissions. If these
are absent, stop at IMPLEMENTED / verification BLOCKED without claiming readiness.

## 6. Acceptance criteria

1. The seven-code safe-message table and required-capability behavior hold at the
   actual start service boundary; pinned mismatches/configuration/plugin failures
   cannot leak exception text through produced messages.
2. Unauthorized, successful/repeated-start, unexpected/infrastructure failure and
   historical-readability behavior is preserved; no new transaction/public API.
3. Actual affected verification passes for identified source/test bytes; required
   full-run and persistence evidence is executed under appropriate admission.
   A skipped/blocked mandatory check prevents VERIFIED/READY_FOR_REVIEW.
4. Independent architecture/security review confirms the changed sink, exception
   boundaries, authorization and transaction invariants; blocking findings close
   through authorized remediation and independent re-review.
5. Explicit human acceptance and authorized canonical completion recording follow
   valid review evidence. Git recording remains a separate grant.

## 7. Verification route

Future bounded local checks, only after execution/test authorization and fixture
inspection, from the repository root using the existing environment:

```powershell
& .\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_preexecution_diagnostics.py tests/unit/test_workflow_schemas.py tests/unit/test_workflow_state.py tests/architecture
& .\.venv\Scripts\python.exe -B -m ruff check src/ai_lifecycle/workflow/service.py tests/unit/test_preexecution_diagnostics.py
& .\.venv\Scripts\python.exe -B -m ruff format --check src/ai_lifecycle/workflow/service.py tests/unit/test_preexecution_diagnostics.py
```

Expect exit 0 and complete collection without required skips. Preserve historical
RED/GREEN evidence (16 failed / 24 passed before repair; targeted 140 passed after)
as historical only. Do not revert source or reintroduce the leak to recreate RED.
Cover actual start-service negative cases with fake repository/session and failing
public adapters; do not assert persistence from mocks.

Full delivery requires `& .\scripts\verify.ps1` in Windows PowerShell 5.1, with
canonical `mypy src migrations tests` and integration checks. Run only after the
[runner/resource policy](../../../.agent/PLANS.md#standard-verification-runner)
and PUB-V01/exact-candidate gates admit the identified candidate and exact DB target.
Real persistence regression is deferred until that DB grant. Do not provision,
reset, migrate or connect merely to obtain a passing result. Record command, exit,
candidate/HEAD/index hashes, raw evidence and limitations. Run offline whitespace
and governance QA for authorized evidence changes; required FAIL/SKIPPED blocks
full verification. None of these application commands runs as part of M2.

## 8. Review and completion

M2 specification review and acceptance are complete under GOV-WP-001. Engineering review must
be independent of both relevant source/test authors and cover the actual WP diff,
tests, transaction/authorization/security invariants and fresh verification evidence.
The 2026-10-16 PUB-002 review contains an unresolved finding; it is not new PASS
or acceptance of this WP. Do not mark AUD-03 closed from this document.

Under a separate recording grant, retain v2 evidence in `docs/reviews/WP-PUB-01/`
and a matching archive in `docs/review-snapshots/WP-PUB-01/`, with record/archive
self-excluded, per [storage conventions](../../reviews/README.md).
Update canonical PUB-002 state only through its authorized completion mechanism;
then record corresponding WP lifecycle evidence. Explicit human acceptance and
separate Git scope remain required. No automatic WP-PUB-02/03 or publication.

## Progress

- [x] M2: map existing PUB-002 repair and populate eight DoR elements.
- [x] Independent M2 specification review r02 PASS and human acceptance.
- [x] WP local continuation grant; fresh source/test hashes and index identity.
- [x] Stable repair-inclusive exact candidate; full-run/mypy/contract DB grant.
- [x] Fresh DB/server/revision admission and seven-code durable persistence.
- [x] Native Windows administrator admission and mandatory full/symlink completion.
- [x] Fresh affected/full verification and real persistence evidence as required.
- [x] Independent code review, recorded closure and human acceptance.

## Surprises & Discoveries

The broad stream label "Service Cleanup" maps to the narrow diagnostic sink repair;
it supplies no general refactoring grant. The proposed
`tests/unit/test_workflow_service.py` command in GOV-WP-001 section 8 does not name
an existing unit file; use the actual canonical suite above. Shared historical
verification and stale PUB-002 prose must be reconciled at execution time.

## Decision Log

- 2026-10-26: Explicit human acceptance received ("Chấp nhận WP-PUB-01."). WP-PUB-01
  and canonical PUB-002 / AUD-03 ACCEPTED and DONE. Bound to independent review
  wp-pub-01-2026-10-26-r01 (verdict PASS; PUB002-R01 confirmed closed). Operational
  execution of WP-PUB-01 complete; Git recording remains a separate grant.
- 2026-10-26: "Làm WP-PUB-01." permits local continuation and evidence updates.
  Existing source/test behavior passes affected checks; preserve implementation.
  Full verification gates and PUB002-R01 remain open; no independent review or
  completion/acceptance is supplied by this session.
- 2026-10-26: M2 instruction authorizes documentation materialization; preserve
  canonical task states, spent retries, historical evidence and existing index.
- Use canonical PUB-002 scope/verification where the earlier stream outline is broad.

## Verification results

### Current qualification

**VERIFIED / READY_FOR_REVIEW**. [Native full-run readiness evidence](../../verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/README.md):
runner/wrapper exit 0, all 12 required commands PASS, **1121 tests passed / one
explicitly excluded destructive-migration skip**. All five native cases and
seven-code durable persistence PASS, with caller commit, separate-session read,
cleanup and historical Workflow preservation. Exact pre/postflight, raw hashes
and preservation PASS. Source/test/index unchanged; no schema/security operation.
Candidate manifest remains
`d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5`.
Independent re-review/PUB002-R01 closure confirmation and human acceptance remain
pending. Earlier results below retain their original scope/verdicts.

### Earlier attempts (retained history)

Resumption: human replied **"Đã xác nhận UAC"**; native-admin verifier launch and
actual full/native/durability outcome are pending. No readiness or review verdict
is inferred from that response; preserve canonical files during the run.

Host/admin and existing-service continuation is now authorized: see the
[active continuation](../../plans/publication-remediation.md#wp-pub-01-host-admin-continuation--2026-10-26).
The original candidate/code pins still match. Existing DB is healthy after
authorized startup; fresh DB identity/revision guard and seven-code durability
PASS, including caller commit, new-session reads, per-case cleanup and historical
Workflow preservation. [Current evidence/admin launcher](../../verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/README.md).
RunAs returned Windows cancellation; no Administrator token/probe was obtained.
Full/native completion is BLOCKED on that consent step. The successor verifier
is prepared but has not run. Existing authority is sufficient; do not request
the same verification/DB permission again. No source/test/schema/security edit,
independent review, finding closure or acceptance is supplied here.

Exact verification continuation authorized on 2026-10-26: see the
[new grant](../../plans/publication-remediation-tasks.md#wp-pub-01-exact-verification-grant--2026-10-26)
and [active attempt](../../plans/publication-remediation.md#wp-pub-01-exact-verification-attempt--2026-10-26).
Full-run/canonical mypy authority is renewed for this bounded scope. The
[retained result](../../verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/README.md)
identifies the 474-file candidate. Preparation, exact pre/postflight, full Ruff,
canonical mypy (96 files), Alembic heads and both whitespace policy gates PASS.
Full runner FAIL / exit 2: DB unavailable and configuration-only admission fails;
current/agreement/full pytest/metadata SKIPPED, with no connection attempted.
Offline run: 916 passed / 5 failed / 5 skipped; focused environment retry outside
sandbox: 8 passed / 3 skipped. PowerShell failures and junction coverage resolve;
three mandatory symlink cases remain SKIPPED. No source/test edit. Full delivery,
real persistence evidence, PUB002-R01, independent re-review and acceptance remain
open; missing runtime capability is the remaining verification blocker.

Fresh WP continuation: **140 passed in 5.84s**, exit 0; changed-file Ruff lint
and format checks PASS, exit 0 (two files already formatted). See the
[command, subject hashes and limitations](../../plans/publication-remediation.md#wp-pub-01-local-continuation--2026-10-26).
No source/test edit was needed. Full runner, canonical mypy and PostgreSQL
persistence regression: SKIPPED / BLOCKED on separate admission. This is partial
verification, not VERIFIED/READY_FOR_REVIEW or closure of PUB002-R01.

M2 documentation QA is recorded in the
[parent M2 evidence](../../plans/work-package-independent-review.md#milestone-m2-materialization--2026-10-26).
Application, full-run, DB and runtime security checks: NOT RUN in M2.
Earlier application results above are historical, not rerun or WP qualification.

## Outcomes & Retrospective

Existing repair is VERIFIED / READY_FOR_REVIEW with complete authorized full,
native and durable persistence evidence. No schema migration or rollback applies.
Preserve previous records/archives and all failed attempts. Next: fresh independent
architecture/security re-review, reviewer-confirmed PUB002-R01 closure, separately
authorized recording and human acceptance. No self-review, acceptance, DONE or
Git/publication authority follows. The registry's M2 row is historical; current
canonical ledger/WP evidence governs and registry edits remain outside this scope.
