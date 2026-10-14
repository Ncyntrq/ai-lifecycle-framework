# Checkpoint 4.1B — Workflow Context & State

## Persistent context

`Workflow` owns one lifecycle attempt. The `workflows` table stores UUID identity,
four required UUID references (`source_dataset_version_id`,
`evaluation_dataset_version_id`, `plugin_registration_id`,
`quality_gate_policy_id`), JSONB lifecycle configuration, initiating actor, state,
timezone-aware creation/start/completion timestamps, optional JSONB failure
reason, and JSONB metadata. All four foreign keys use `ON DELETE RESTRICT`.
Source and evaluation versions may be equal or different. No latest-version
lookup or attempt reuse is provided.

Creation derives `initiated_by` from `actor.actor_id`, sets `CREATED`, and leaves
start/completion timestamps and failure reason null. Missing references are
rejected through public queries before insertion because the database cannot
persist dangling foreign keys. Existing but ineligible plugins/policies may be
pinned in `CREATED`; eligibility is checked at start.

## Public API

The `ai_lifecycle.workflow` package exports:

- `CreateWorkflowCommand`, `LifecycleConfig`, and `WorkflowSnapshot`;
- `WorkflowState`, `WorkflowFailureReason`, and `PreExecutionFailureCode`;
- `WorkflowCommandService.create_workflow(command, actor)`;
- `WorkflowCommandService.start_workflow(workflow_id, actor)`;
- `WorkflowQueryService.get_workflow(workflow_id)`;
- `WorkflowQueryService.require_workflow(workflow_id)`;
- `WorkflowNotFoundError`, `WorkflowOwnershipError`, and
  `InvalidWorkflowTransitionError`.

Commands and snapshots have frozen fields and recursively immutable JSON values.
Serialization returns ordinary JSON objects/arrays. Create commands are
revalidated from their serialized contents at the service boundary, including
commands/configuration modified through unvalidated Pydantic copies.

## Lifecycle configuration assumption

The documents specify required stages and optional preprocessing without exact
configuration field names. The minimal P0 interface requires JSON objects for
`validation_config`, `training_config`, and `evaluation_config`. Empty objects
are valid; Core does not invent plugin-specific parameter schemas.

`preprocessing_config` is optional and defaults to null. Null/omission disables
preprocessing; a present object, including `{}`, enables it. Unknown stage or
pipeline fields are rejected. All nested values must be finite JSON-compatible
data and are detached from caller inputs.

`WorkflowSnapshot.lifecycle_config` retains immutable historical JSON rather
than requiring a valid `LifecycleConfig` instance. This lets malformed persisted
configuration, including an invalid JSON root shape, remain queryable after the
attempt fails. Creation still requires the typed configuration.

## State and failure semantics

The centralized structural guard in `workflow/state.py` permits only:

- `CREATED -> IN_PROGRESS | FAILED`;
- `IN_PROGRESS -> VALIDATION_FAILED | GATE_FAILED | WAITING_FOR_REVIEW | FAILED`;
- `WAITING_FOR_REVIEW -> APPROVED | REJECTED`.

All remaining transitions, including repeated starts and terminal reopening,
are rejected. The structural guard validates a pair of states without mutating
or persisting anything. This checkpoint exposes no public generic state mutation
command and no production path for downstream business outcomes.

An authorized start that satisfies preconditions returns `IN_PROGRESS` with
`started_at` set. An expected unsatisfied precondition returns `FAILED`, with
`completed_at` set, `started_at` still null, and a typed failure reason containing
a code, `PRE_EXECUTION` stage, message, and optional required capability.
Neither outcome changes the pinned context or creates downstream entities.

Expected failures are **returned, not raised**, so callers can commit the failed
attempt before mapping it to an external error response. Services only flush:
the caller must commit both successful and FAILED outcomes. A caller rollback
intentionally undoes either outcome. Unexpected database/transaction failures
propagate; they are not converted into false precondition evidence. A failure
to flush the terminal state cannot guarantee a persisted FAILED record, and the
caller must recover its transaction.

## Authorization ambiguity and security assumption

Module Interface Design section 101 requires `ML_ENGINEER` for create/start.
Workflow State Model section 27 says persisted authorization/precondition
failures result in `CREATED -> FAILED`, but applying that rule to every external
request would let an unauthorized actor irreversibly fail another attempt.

For this slice, role authorization precedes lookup/locking, and only the
initiating actor may start their Workflow. Missing-role requests raise
`AuthorizationError`; another engineer's request raises `WorkflowOwnershipError`.
Neither changes the Workflow. There is no implicit ADMIN override or persisted
failure caused by an unauthorized request. This is an explicit security-focused
interpretation of the ambiguous authorization text, not a change to downstream
state invariants. Delegated start authorization remains future policy work.

## Exact capability resolution

Start uses only public Dataset, Plugin Management, and Evaluation interfaces.
It revalidates configuration, requires both exact DatasetVersions, loads the
pinned PluginRegistration by UUID, checks VALID/ACTIVE status, checks required
capability declarations, and requires the exact ACTIVE QualityGatePolicy.

The loaded plugin's exact `(plugin_id, version)` is passed to
`PluginResolver.resolve_exact(ResolvePluginCapabilityCommand(...))` for
VALIDATION, TRAINING, EVALUATION, and PREPROCESSING only when enabled. Every
resolved registration UUID, logical identity, version, and capability type must
match the pinned request. Artifact integrity and actual capability availability
are verified by the existing resolver. QUALITY_GATE_POLICY provider capability
is not required when the Workflow already pins a Core policy.

No capability handle is invoked or exposed by the Workflow start result.
Start-time eligibility does not permanently authorize future capabilities;
later checkpoints must recheck plugin/policy operational eligibility before
execution.

## Concurrency and integration adjustment

Start locks the Workflow with `SELECT ... FOR UPDATE` and refreshes its ORM state
before checking authorization/state. Competing starts serialize, and after the
first start commits, a competing start observes `IN_PROGRESS` and is rejected.
If the first transaction rolls back, a later start can check the still-CREATED
attempt normally. Execution must not begin on an uncommitted authorization.

One concrete Plugin Management defect required a small integration adjustment:
its repository ID lookup, exact lookup, and locked lookup now refresh cached ORM
instances with `populate_existing=True`. Otherwise a reused Session could miss
a committed disable/status change and authorize an ineligible plugin. Workflow
continues to depend on public services and never imports this repository or
cross-module ORM models. Other completed modules were not refactored.

## Files

Created:

- `src/ai_lifecycle/workflow/models.py`
- `src/ai_lifecycle/workflow/schemas.py`
- `src/ai_lifecycle/workflow/state.py`
- `src/ai_lifecycle/workflow/errors.py`
- `src/ai_lifecycle/workflow/repository.py`
- `src/ai_lifecycle/workflow/service.py`
- `migrations/versions/ca6f9e2b3104_create_workflows.py`
- `tests/unit/test_workflow_state.py`
- `tests/unit/test_workflow_schemas.py`
- `tests/integration/test_workflow_service.py`
- `docs/checkpoint-4.1b.md`

Modified:

- `src/ai_lifecycle/workflow/__init__.py`: public API exports.
- `src/ai_lifecycle/plugin_management/repository.py`: fresh eligibility reads.
- `migrations/env.py`: Workflow model metadata import.
- `tests/architecture/test_import_boundaries.py`: Workflow model/repository
  boundaries and detection of `from package import module` imports.

## Migration and verification

Revision `ca6f9e2b3104` follows exactly `8bd742c93e10`. Upgrade creates only the
Workflow table; downgrade drops only that table. The state check constraint uses
the repository's non-native SQLAlchemy enum convention.

Verification uses an isolated temporary PostgreSQL database with pg8000.
Existing Dataset, DatasetVersion, PluginRegistration, and QualityGatePolicy
sentinel records were inserted at `8bd742c93e10`, then checked unchanged after
upgrade, downgrade, and re-upgrade. Alembic metadata comparison detected no new
upgrade operations. The temporary database is removed after verification; the
configured development database is not migrated, reset, stamped, or dropped.

No Domain Validation, preprocessing, training, evaluation, Quality Gate, Human
Review, orchestrator, endpoint, CLI, dependency, or worker implementation is
included. All changes remain uncommitted for review.

Final executed checks on Python 3.12.10:

- `uv run ruff check .`: passed.
- `uv run ruff format --check .`: 72 files already formatted.
- `uv run mypy src migrations tests`: no issues in 71 source files.
- `uv run pytest`: **244 passed**, including 50 Workflow PostgreSQL integration
  tests, 28 Workflow schema unit tests, and 65 state-model unit tests.
- `uv run alembic check`: passed after upgrade and re-upgrade.
- Migration upgrade/downgrade/re-upgrade: passed with all four prior-module
  sentinel records unchanged.
- `git diff --check`: passed.

The integration suite checks actual PostgreSQL lock waiting between two starts,
caller commit/rollback for success and expected failure, unexpected read and
final-flush errors, fresh plugin status reads across Sessions, all four deletion
restrictions, exact resolver identity, and absence of downstream capability
invocations/entities. The prior Dataset, Plugin Management, and QualityGatePolicy
tests also passed unchanged.

There are no remaining implementation blockers. The configured development
database was subsequently upgraded to `ca6f9e2b3104` and is now at Alembic head. Start outcomes are not durable until the caller commits,
and operational plugin/policy eligibility must be rechecked by future execution
checkpoints. Sandbox restrictions required approved local PostgreSQL access and
a workspace-local uv cache for verification.
