# Checkpoint 4.2A — Domain Validation Lifecycle

Domain Validation runs after a separately committed `IN_PROGRESS` Workflow.
Core adapts pinned source context, resolves the Domain Contract capability,
invokes the plugin, validates its output, and persists official evidence.
Core pre-execution validation from Checkpoint 4.1B remains separate.

Status: **IMPLEMENTED**; M2/M3 remediation implemented and verified, final
verification **VERIFIED**, agent architecture review **PASS**; human architectural
approval and commit **PENDING**. Foundation's ten files are
committed at **2b2bbef** (`chore: establish agent workflow foundation`). The original
13 checkpoint files remain staged/uncommitted; this task's corrections are unstaged.

## Public API and authorization

```python
from ai_lifecycle.infrastructure.database import get_session_factory
from ai_lifecycle.workflow import DomainValidationCoordinator

outcome = DomainValidationCoordinator(get_session_factory()).execute_validation(
    workflow_id, actor
)
```

The narrow addition to the conceptual `execute_validation(workflow_id)` API is
an explicit `ActorContext`. The actor must be an `ML_ENGINEER` and the initiating
actor. This continues the 4.1B security assumption. Trusted internal orchestration
must supply the same initiating actor context; there is no implicit ADMIN override
or unauthenticated internal bypass. External actor identities/roles must come from
trusted authentication, as for existing command services.

Role failure, ownership failure, missing Workflow, wrong state, duplicate evidence,
execution overlap, and capacity exhaustion raise typed errors without failing a
Workflow. CREATED and terminal Workflows cannot invoke validation. The coordinator
returns a frozen `ValidationExecutionOutcome` with `workflow` and optional
`validation_result`, only after its transaction commits successfully.

`WorkflowQueryService` adds `get_validation_result(result_id)`,
`require_validation_result(result_id)`, and
`find_validation_result_by_workflow(workflow_id)`. These use the caller's Session
and return detached, recursively immutable `ValidationResultSnapshot` values.
There is no public evidence update command or unrestricted state mutation API.

## Evidence schema and provenance

`ValidationResult` belongs to Workflow and is stored in `validation_results`:

| Column | Representation / constraint |
| --- | --- |
| id | UUID primary key |
| workflow_id | Required UUID; UNIQUE; Workflow FK with ON DELETE RESTRICT |
| valid | Required boolean |
| violations | Required JSONB array of strings |
| warnings | Required JSONB array of strings |
| summary | Required text |
| created_at | Required timestamp with time zone, database now() default |
| metadata | Required JSONB object |

Source DatasetVersion, evaluation DatasetVersion, plugin registration, and policy
provenance remain on the owning Workflow. They are not duplicated on the result.
UNIQUE(workflow_id) permits at most one official result. Evidence is append-only
through the module API: the repository provides insertion and queries, with no
update operation. Snapshots freeze nested JSON objects/arrays and expose violation
and warning tuples. Privileged direct SQL/ORM writes are outside this immutability
boundary; no new database trigger or administrative write policy is introduced.

## Exact input and plugin pinning

The Dataset public query loads only `source_dataset_version_id`. The evaluation
DatasetVersion is not loaded or validated as a second operation. The source's
`manifest_ref` becomes `ValidationInput.dataset_ref.artifact_ref`, and its metadata
is detached into the descriptor. `validation_context` contains the exact Workflow,
source version, Dataset, content identity, plugin registration/logical identity/
version, and pinned `validation_config`. Workflow metadata is detached into input
metadata. Plugin changes to nested input objects cannot mutate persisted context.

`content_identity` is contextual identity, not a verified artifact hash. The
descriptor therefore does not invent `artifact_hash`, paths, or materialized data.
There is no ArtifactStore implementation in this baseline. Core detects an absent
source version or empty manifest; access to referenced content belongs to the
plugin, whose expected I/O failure produces a technical execution failure.

Plugin Management's public query loads `plugin_registration_id`. Its exact
`(plugin_id, version)` is resolved for `PluginCapability.VALIDATION`. Core checks
registration UUID, logical plugin ID, version, capability type, and the typed
ValidationCapability interface. The resolver rechecks ACTIVE/VALID status,
declared/implemented capability, artifact hash, and plugin metadata during the
immediately preceding preflight. No latest-version fallback or concrete plugin
import exists in production Core.

The final preflight commit necessarily creates a small eligibility-check-to-call
window. Disabling a registration after authorization does not revoke an already
resolved in-flight invocation. There is no cancellation protocol or lock held
through plugin computation. Plugin code is trusted in-process P0 code, not a
sandboxed third-party execution environment.

## Outcomes and error taxonomy

| Execution outcome | Official evidence | Workflow outcome |
| --- | --- | --- |
| valid=true, including warnings | One result preserving all contract fields | Remains IN_PROGRESS; no completion timestamp |
| valid=false | One result with violations/warnings/summary/metadata | VALIDATION_FAILED with completed_at |
| Expected technical failure | No result | FAILED with completed_at and VALIDATION reason |
| SQLAlchemy infrastructure failure, termination, or programming error outside invocation | No claimed durable outcome | Exception propagates; failed transactions roll back |

`ValidationFailureCode` distinguishes input unavailable, plugin unavailable,
invalid pinned context, execution failure, and incompatible output. Failure
reasons have stage `VALIDATION` and required capability `VALIDATION`. Existing
PRE_EXECUTION payloads retain their field names, defaults, and codes. Code/stage
agreement is validated.

Expected resolver/module errors are handled only at their lookup boundaries.
Only around `ValidationCapability.validate()`, ordinary `Exception` subclasses
(including OSError, RuntimeError, ValueError, TypeError, AssertionError,
AttributeError and custom plugin exceptions) produce a structured
`VALIDATION / EXECUTION_FAILED` reason, FAILED and no ValidationResult.
`SQLAlchemyError` is explicitly re-raised before that handler. KeyboardInterrupt,
SystemExit and other BaseException termination are not caught. Preparation,
output adaptation and completion retain their own boundaries; the invocation
handler does not surround coordinator transactions. Failure messages are fixed
safe descriptions; exception strings, credentials and tracebacks are never
persisted. A flush/commit failure propagates and cannot return a durable FAILED
outcome; callers must query durable state after an ambiguous commit.

Core requires an actual `ValidationOutput`, then strictly revalidates its fields
even for instances constructed/copied without validation. Metadata must be finite
JSON-compatible data. Malformed output is FAILED, never fabricated valid=false
evidence. Domain-specific rules remain exclusively in the plugin.

## Transactions and concurrency

The coordinator receives a factory for **new independent Sessions** and owns their
transactions. It does not accept a caller's live Session or implicitly commit an
existing command transaction. Creation/start must be committed before execution.
Existing lower-level command services still flush only and remain caller-owned.

1. Claim the process execution guard. In a short transaction, lock and refresh the
   Workflow, check ownership/IN_PROGRESS/no result, snapshot context, load source,
   and resolve the pinned plugin. Commit and close the Session.
2. Invoke `validate()` and inspect output with no coordinator transaction,
   checked-out connection, or PostgreSQL row lock.
3. In a new short transaction, lock/refresh the Workflow again, recheck ownership,
   state and absent evidence, and compare the pinned snapshot. Insert/flush result;
   for valid=false, use the existing transition guard and flush VALIDATION_FAILED
   in the same transaction. Expected technical failures similarly commit FAILED
   without inserting evidence. Return only after a successful commit.

If context or state changes during computation, completion is rejected; output
is not attached to changed provenance and does not overwrite the newer state.
Evidence insertion and VALIDATION_FAILED are atomic. Flush/commit errors propagate
and undo both. If persistence fails after plugin execution, the Workflow can
remain IN_PROGRESS with no evidence; a subsequent invocation may execute again.
An ambiguous network failure at commit cannot promise whether the database
committed, so callers must query durable evidence before deciding on another call.

Implementation Plan sections 11 and 21 require short transactions and specify
one process executing stages sequentially. A shared, process-local guard rejects
overlapping calls for the same Workflow across coordinator instances. It has a
128-active-Workflow bound, uses a brief threading lock only to claim/release IDs,
and releases claims in finally on all exception paths. It adds no persisted marker,
advisory lock, ValidationRun, or Workflow state.

These guarantees are deliberately separate:

- **One official result:** enforced across processes by short completion row locks,
  rechecks, and the database UNIQUE constraint.
- **No overlapping invocation for one Workflow:** enforced within the single
  supported P0 executor process. Multiple executor processes have independent
  memory guards and can invoke the same plugin concurrently. One completion wins;
  the other is rejected and cannot overwrite official evidence or failure state.
- **Exactly-once invocation across crashes:** not provided. A crash between plugin
  computation and completion can permit re-execution. Future multi-process or
  crash-resilient invocation guarantees require an explicitly accepted execution
  claim/idempotency design. UNIQUE(workflow_id) alone cannot supply those guarantees.

## Files changed

- `src/ai_lifecycle/workflow/models.py`: evidence ORM model.
- `src/ai_lifecycle/workflow/repository.py`: append/read evidence repository.
- `src/ai_lifecycle/workflow/schemas.py`: immutable evidence/outcome and failure typing.
- `src/ai_lifecycle/workflow/service.py`: public evidence queries and snapshots.
- `src/ai_lifecycle/workflow/errors.py`: execution/query errors and ownership wording.
- `src/ai_lifecycle/workflow/__init__.py`: public exports.
- `src/ai_lifecycle/workflow/validation.py`: dedicated execution coordinator.
- `migrations/versions/e72a9c418b06_create_validation_results.py`: one new revision.
- `tests/unit/test_validation_evidence.py`: schema/model/guard tests.
- `tests/integration/test_domain_validation.py`: PostgreSQL lifecycle tests.
- `tests/integration/test_workflow_service.py`: start creates no validation evidence.
- `tests/architecture/test_import_boundaries.py`: public API/contract dependency check.
- `docs/checkpoint-4.2a.md`: this checkpoint report.

`migrations/env.py` already imports `workflow.models`, so the appended model is
registered in Alembic metadata without another module import.

## Verification

Historical implementation verification: migration `e72a9c418b06` follows exactly
`ca6f9e2b3104`. Upgrade creates only
`validation_results`; downgrade drops only that new evidence table. Migration
roundtrip verification uses an owned disposable PostgreSQL database. Dataset,
DatasetVersion, PluginRegistration, QualityGatePolicy, and Workflow sentinel
records created at the prior revision are compared field-for-field after upgrade,
downgrade, and re-upgrade. Metadata comparison runs after each upgrade. Sentinels
are removed from the scratch database before the full suite; development records
are never deleted, reset, or downgraded.

Tests cover real deterministic fake invocation, exact source/config/registration,
evaluation exclusion, input mutation isolation, recursively immutable evidence,
warning success, domain-invalid atomic completion, technical/plugin/input/output
failures, all ineligible states, authorization, duplicate execution, actual
PostgreSQL FK/UNIQUE constraints, no transaction/row lock during plugin invocation,
flush/commit rollback, guard overlap/release/capacity, completion races emulating
separate process guards, and altered pinned context rejection. Existing command
commit/rollback and pre-execution/state tests remain in the full suite. Tests do
not assume a fixed total number of database tables.

Historical pre-remediation verification on Python 3.12.10 and PostgreSQL 17:

- `uv run ruff check .`: passed.
- `uv run ruff format --check .`: 76 files already formatted.
- `uv run mypy src migrations tests`: no issues in 75 source files.
- `uv run pytest -q --tb=short`: **301 passed** in the disposable PostgreSQL
  database, including all prior checkpoint tests.
- Upgrade/downgrade/re-upgrade: passed; every field of all five prior-module
  sentinel records remained unchanged.
- `uv run alembic check`: no new upgrade operations after upgrade and re-upgrade.
- `git diff --check`: passed.

The configured development database was initially verified at `ca6f9e2b3104`.
After isolated verification, it was upgraded only forward to `e72a9c418b06`.
All existing rows in the five prior-module tables were compared before/after and
preserved. `alembic current` confirmed **e72a9c418b06 (head)**, and `alembic check`
reported no new operations. The development database was never reset or downgraded.
Owned disposable databases and local verification helpers were removed afterward.

Sandbox temp-directory permissions initially prevented four existing artifact
unit-test fixtures from creating temporary directories. The final complete run
used approved local execution and passed all tests. Local PostgreSQL access also
required approved execution; uv used an ignored workspace-local cache. No
application dependency or repository permission configuration was changed.

The prior assertion of no remaining implementation blockers was superseded by
review findings for invocation exception classification and future-table absence.
M2 now classifies ordinary plugin errors at the invocation boundary; M3 replaces
table-absence assumptions with forbidden capability spies, exact VALIDATION-only
resolution and coordinator Session write observations restricted to
Workflow/ValidationResult. True/false state, atomic persisted evidence, warnings,
immutability and repeated-execution assertions remain. No future entities exist
merely for these tests. Focused post-remediation regression: **54 passed**.
Post-remediation verification on 2026-10-08:

- Fresh configuration-only safety: PASS for the previously confirmed development
  target `localhost:55432/ai_lifecycle`; no identity/configuration change observed.
- Focused `uv run --no-sync pytest tests/integration/test_domain_validation.py
  -q --tb=short`: **54 passed** (13.89s).
- Windows PowerShell 5.1 standard runner:
  `& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle'`:
  **Overall PASS, exit 0**; Ruff lint/format (82 files), mypy (75 source files),
  database safety, Alembic heads/current/agreement at **e72a9c418b06**, full pytest
  **312 passed** (22.85s), metadata (no new upgrade operations), and both Git
  whitespace checks PASS. No required check failed or was skipped.
- No migration/reset/stamp/downgrade, dependency change or Git mutation. Existing
  original index entries and HEAD **2b2bbef** preserved; five scoped corrections
  remain unstaged. Historical migration roundtrips above were not repeated.

Final scoped agent architecture review: **PASS**. The MAJOR invocation-classification
finding and MINOR future-table-absence finding are resolved by the narrow handler
and behavioral tests. Rechecked exact pinning/ownership, valid/invalid/technical
outcomes, sanitized reasons, atomic evidence/state, infrastructure/termination
propagation, successful commit before outcome return, short transactions, process
guard and cross-process official-result uniqueness. No remaining BLOCKER/MAJOR/MINOR
finding in this scope. OBSERVATION: accepted process-local invocation and ambiguous
commit/crash limits remain; neither exactly-once across processes/crashes nor
eligibility revocation after preflight is guaranteed. Human architectural approval
is **PENDING**, separately from this agent review and verification.

## Deferred work

Audit is currently an empty module. AuditEvent integration is deferred; this
checkpoint does not invent another audit store. Checkpoint 4.2B remains responsible
for optional source preprocessing, its operation/artifact evidence, and consumption
of successful ValidationResult as prerequisite evidence.

No preprocessing, training, evaluation, Quality Gate execution, review,
orchestrator, endpoint, CLI, dependency, worker, retry engine, persistent execution
marker, or new Workflow state was added. The 4.2A implementation and remediation
remain uncommitted for review; the Foundation is committed at 2b2bbef.
