# Checkpoint ExecPlan — WP-03: Human Review Governance, Audit Trail, and Provenance DAG

- **Work Package:** [WP-03](../work-packages/product-p0/WP-03.md)
- **Canonical Roadmap Coverage:** [Implementation Plan](../implementation-plan.md) §56 (Phase IX) & §57 (Phase X)
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`)
- **Status:** `READY_FOR_REVIEW` (Wave 3 implementation and verification complete across WP03-A, WP03-B, WP03-C)

---

## 1. Objective and Motivation

`WP-03` completes the remaining Core persistence and governance modules of the P0 framework:

1. **Phase IX (`ai_lifecycle.human_review` + `HumanReviewCoordinator`):** Enforce mandatory human oversight after `QualityGateResult(PASS)` so a model never reaches `APPROVED` automatically. Guarantee atomic `ReviewTask(PENDING) + Workflow -> WAITING_FOR_REVIEW` readiness (failing closed to `Workflow -> FAILED` if task creation fails) and atomic `ReviewDecision(APPROVE | REJECT) + ReviewTask -> COMPLETED + Workflow -> APPROVED | REJECTED` completion (preserving `WAITING_FOR_REVIEW`/`PENDING` on transient write failure so the `REVIEWER` can retry without losing training/evaluation/gate evidence).
2. **Phase X (`ai_lifecycle.audit_provenance`):** Provide append-only `AuditEvent` persistence (`who did what, when, and to which target`) and `ProvenanceQueryService` (`where did this Workflow, ModelVersion, or ReviewDecision come from?`) reconstructing the full 13-entity lifecycle DAG strictly through public module query services with zero foreign ORM/repository imports and zero fabricated downstream entities.

## 2. Baseline and Initial State

- **Git HEAD:** `1b8c384494cf043421315e8a7e1de50e6f033283` on `main` (`staged_diff_count = 0`).
- **Database schema baseline entering Wave 3:** `WP-02` Alembic head `c41d8f20a91b` (13 lifecycle tables).
- **Existing module state:**
  - `src/ai_lifecycle/human_review/__init__.py` and `src/ai_lifecycle/audit_provenance/__init__.py` are empty placeholders.
  - After `WP-02`, public query services exist across `dataset`, `plugin_management`, `model_lifecycle`, `evaluation`, and `workflow`.
- **Protected work:** All paths listed in [WP-03 excluded_files](../work-packages/product-p0/WP-03.md#3-change-boundary-and-exclusions) and [ADR 0004 §4](../adr/0004-hd02-continuous-swarm-execution.md#4-protected-baselines--bounded-additive-extension-rule).

## 3. Sources and Constraints

- [Architecture](../architecture.md) §§10–11, 14–18, 22–23.
- [Module Interface Design](../module-interface-design.md) §§43–48, 76–83, 90–92, 97–98, 100–101.
- [Lifecycle Data Model](../lifecycle-data-model.md) §§43–52, 57–58, `LDM-29`..`LDM-38`.
- [Workflow State Model](../workflow-state-model.md) §§8, 11–12, 49–57, 63–68, `WSM-14`..`WSM-20`.
- [Implementation Plan](../implementation-plan.md) §§8–13, 29–30, 56–57.

## 4. Scope & Exact Schema / Contract Specification

### 4.1 Exact PostgreSQL Tables, Columns, Foreign Keys, Indexes, and Uniqueness Constraints

Single cohesive Alembic revision `migrations/versions/d83e5a17c402_create_human_review_and_audit_tables.py` (`revision = "d83e5a17c402"`, `down_revision = "c41d8f20a91b"`):

1. **`review_tasks`** (`ai_lifecycle.human_review.models.ReviewTask`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `quality_gate_result_id`: `UUID(as_uuid=True)`, `ForeignKey("quality_gate_results.id", ondelete="RESTRICT")`, `nullable=False`
   - `status`: `Enum("PENDING", "COMPLETED", name="review_task_status", native_enum=False, create_constraint=True)`, `nullable=False`
   - `created_at`: `DateTime(timezone=True)`, `nullable=False`, `server_default=sa.text("now()")`
   - `completed_at`: `DateTime(timezone=True)`, `nullable=True`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict`
   - Non-duplication rule (`LDM-39`, §57): no `model_version_id` or `workflow_id` column.
   - Uniqueness: `UniqueConstraint("quality_gate_result_id", name="uq_review_tasks_quality_gate_result_id")`

2. **`review_decisions`** (`ai_lifecycle.human_review.models.ReviewDecision`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `review_task_id`: `UUID(as_uuid=True)`, `ForeignKey("review_tasks.id", ondelete="RESTRICT")`, `nullable=False`
   - `decision`: `Enum("APPROVE", "REJECT", name="review_decision_type", native_enum=False, create_constraint=True)`, `nullable=False`
   - `reviewer_id`: `UUID(as_uuid=True)`, `nullable=False`
   - `decided_at`: `DateTime(timezone=True)`, `nullable=False`, `server_default=sa.text("now()")`
   - `comment`: `Text`, `nullable=True`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict`
   - Non-duplication rule (`LDM-35`, §58): no `quality_gate_result_id`, `model_version_id`, or `workflow_id` column.
   - Uniqueness: `UniqueConstraint("review_task_id", name="uq_review_decisions_review_task_id")`

3. **`audit_events`** (`ai_lifecycle.audit_provenance.models.AuditEvent`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `event_type`: `String(128)`, `nullable=False`
   - `actor_id`: `UUID(as_uuid=True) | None`, `nullable=True`
   - `occurred_at`: `DateTime(timezone=True)`, `nullable=False`, `server_default=sa.text("now()")`
   - `target_type`: `String(128)`, `nullable=False`
   - `target_id`: `UUID(as_uuid=True)`, `nullable=False`
   - `details`: `JSONB`, `nullable=False`, `default=dict`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict`
   - Indexes: `Index("ix_audit_events_target_type_target_id", "target_type", "target_id")`, `Index("ix_audit_events_occurred_at", "occurred_at")`

### 4.2 Exact Python Classes, DTOs, Errors, and Public Services

- **`src/ai_lifecycle/human_review/`:**
  - Enums & Failure Codes (`contracts.py`): `ReviewTaskStatus` (`PENDING`, `COMPLETED`), `ReviewDecisionType` (`APPROVE`, `REJECT`), `ReviewTaskFailureCode` (`GATE_RESULT_UNAVAILABLE`, `GATE_NOT_PASSED`, `CONTEXT_INVALID`, `CREATION_FAILED`), `ReviewTaskErrorInfo`.
  - Frozen DTOs (`contracts.py` / `schemas.py`): `CreateReviewTaskCommand`, `RecordReviewDecisionCommand`, `ReviewTaskSnapshot` (enforcing `COMPLETED <=> completed_at is not None`), `ReviewDecisionSnapshot`, `ReviewCompletion` (enforcing `review_task.status == COMPLETED` and `review_decision.review_task_id == review_task.id`), `ReviewTaskEvidenceView` (bundling `review_task`, optional `review_decision`, `workflow_id`, `quality_gate_result`, `quality_gate_policy`, `evaluation_result`, `evaluation_run`, `model_version`, `training_run`, `source_dataset_version`, `evaluation_dataset_version`, and `plugin_registration`).
  - Errors (`errors.py`): `HumanReviewError`, `ReviewTaskNotFoundError`, `ReviewDecisionNotFoundError`, `ReviewTaskNotEligibleError`, `DuplicateReviewTaskError`, `ReviewTaskAlreadyCompletedError`, `DuplicateReviewDecisionError`, `ReviewerMismatchError`.
  - Services (`service.py`):
    - `HumanReviewCommandService(session)` (flush-only):
      - `create_review_task(command)` — verifies `QualityGateResult` exists via `EvaluationQueryService(session)` and `decision == QualityGateDecision.PASS`, rejects duplicates, inserts `ReviewTask(status=PENDING)`.
      - `record_decision(command, actor)` — requires `Role.REVIEWER` (`require_role(actor, Role.REVIEWER)`), verifies `command.reviewer_id == actor.actor_id`, locks `ReviewTask` `FOR UPDATE`, requires `status == PENDING` and zero `ReviewDecision`, inserts `ReviewDecision` + marks `ReviewTask -> COMPLETED` (`completed_at = decided_at`).
    - `HumanReviewQueryService(session)`:
      - `get_review_task`, `require_review_task`, `find_review_task_by_quality_gate_result`, `list_pending_review_tasks` (ordered by `created_at ASC, id ASC`), `get_review_decision`, `require_review_decision`, `find_review_decision_by_task`, `get_review_task_detail` (assembled via public `EvaluationQueryService`, `QualityGatePolicyQueryService`, `ModelLifecycleQueryService`, `DatasetQueryService`, `PluginRegistryQueryService`—zero `workflow` import).

- **`src/ai_lifecycle/audit_provenance/`:**
  - Enums & Frozen DTOs (`schemas.py`): `AuditEventType(StrEnum)` (covering `DATASET_REGISTERED`, `DATASET_VERSION_CREATED`, `PLUGIN_REGISTERED`, `PLUGIN_ENABLED`, `PLUGIN_DISABLED`, `QUALITY_GATE_POLICY_REGISTERED`, `QUALITY_GATE_POLICY_DISABLED`, `WORKFLOW_CREATED`, `WORKFLOW_STARTED`, `WORKFLOW_START_FAILED`, `DOMAIN_VALIDATION_COMPLETED`, `DOMAIN_VALIDATION_REJECTED`, `DOMAIN_VALIDATION_EXECUTION_FAILED`, `PREPROCESSING_COMPLETED`, `PREPROCESSING_FAILED`, `TRAINING_STARTED`, `TRAINING_COMPLETED`, `TRAINING_FAILED`, `MODEL_VERSION_REGISTERED`, `MODEL_REGISTRATION_FAILED`, `EVALUATION_STARTED`, `EVALUATION_COMPLETED`, `EVALUATION_FAILED`, `QUALITY_GATE_EVALUATED`, `QUALITY_GATE_EXECUTION_FAILED`, `REVIEW_TASK_CREATED`, `REVIEW_TASK_CREATION_FAILED`, `REVIEW_DECISION_RECORDED`), `RecordAuditEventCommand`, `AuditEventSnapshot`, `WorkflowProvenanceView`, `ModelProvenanceView`, `ReviewDecisionProvenanceView`.
  - Errors (`errors.py`): `AuditProvenanceError`, `AuditEventNotFoundError`, `ProvenanceTargetNotFoundError`, `ProvenanceIntegrityError`.
  - Services (`service.py` & `provenance.py`):
    - `AuditCommandService(session)` (flush-only): `record_event(command: RecordAuditEventCommand) -> AuditEventSnapshot`.
    - `AuditQueryService(session)`: `get_event`, `list_events_by_target(target_type, target_id)`, `list_events(limit=...)`.
    - `ProvenanceQueryService(session)` (strictly zero `.models`/`.repository` imports from foreign modules!):
      - `get_workflow_provenance(workflow_id: uuid.UUID) -> WorkflowProvenanceView`
      - `get_model_provenance(model_version_id: uuid.UUID) -> ModelProvenanceView`
      - `get_review_decision_provenance(review_decision_id: uuid.UUID) -> ReviewDecisionProvenanceView`

- **`src/ai_lifecycle/workflow/`:**
  - `schemas.py`: Additive `ReviewTaskFailureCode` (`stage="REVIEW_TASK_CREATION"`) in `WorkflowFailureReason`.
  - `errors.py`: Additive `ReviewTaskCreationNotAllowedError`, `ReviewTaskAlreadyCreatedError`, `ReviewDecisionNotAllowedError`, `ReviewTaskWorkflowMismatchError`.
  - `review_contracts.py` & `review.py`: `ReviewTaskCreationOutcome`, `SubmitWorkflowReviewCommand`, `HumanReviewDecisionOutcome`, and `HumanReviewCoordinator`:
    - `create_review_task_after_pass(workflow_id, actor)`: requires `Role.ML_ENGINEER` (initiating owner). In `Tx1`, locks `Workflow` (`IN_PROGRESS`), verifies `QualityGateResult(PASS)` for this Workflow's `EvaluationResult`, flushes `HumanReviewCommandService(session).create_review_task(...)`, transitions `Workflow -> WAITING_FOR_REVIEW`, and records `AuditEvent(REVIEW_TASK_CREATED)`. If `create_review_task` raises `HumanReviewError` or task creation fails, `Tx1` rolls back and recovery `Tx2` locks `Workflow` (`IN_PROGRESS`, zero `ReviewTask`) and commits `Workflow -> FAILED` (`stage="REVIEW_TASK_CREATION"`) + `AuditEvent(REVIEW_TASK_CREATION_FAILED)`.
    - `submit_review_decision(command, actor)` (also exposed as `WorkflowCommandService.submit_review_decision`): requires `Role.REVIEWER` first. In a single atomic transaction, locks `Workflow` (`SELECT ... FOR UPDATE`, requiring `WAITING_FOR_REVIEW`), verifies `command.review_task_id` traces to this `Workflow`'s `QualityGateResult(PASS)`, calls `HumanReviewCommandService(session).record_decision(...)` (locking `ReviewTask` `FOR UPDATE` after `Workflow`), transitions `Workflow -> APPROVED` or `REJECTED` (`completed_at = decision.decided_at`), and flushes `AuditEvent(REVIEW_DECISION_RECORDED)`. Any exception rolls back the entire transaction so `Workflow` stays `WAITING_FOR_REVIEW`, `ReviewTask` stays `PENDING`, and zero `ReviewDecision` is persisted.

## 5. Exclusions

- Concrete CV/Detection plugins, `WorkflowOrchestrator`, FastAPI routes, CLI, and 11 E2E scenarios belong to `WP-04`.
- Zero access to `localhost:55432/ai_lifecycle`; zero Git stage/commit/push; `SECURITY HOLD ACTIVE`.

## 6. Modules, Interfaces, and Non-Overlapping Parallel Worker Slices

| Worker Slice | Owned Files (100% Disjoint) | Public Exports / Deliverable |
| --- | --- | --- |
| **`WP03-A` (`human_review` + `HumanReviewCoordinator`)** | `src/ai_lifecycle/human_review/{__init__,errors,contracts,models,schemas,repository,service}.py`, `src/ai_lifecycle/workflow/{review_contracts,review}.py`, `tests/unit/{test_human_review_contracts,test_human_review_coordinator}.py` | Complete Phase IX module, atomic review readiness/decision coordinator, and unit suites |
| **`WP03-B` (`audit_provenance`: `AuditEvent` + `ProvenanceQueryService`)** | `src/ai_lifecycle/audit_provenance/{__init__,errors,models,schemas,repository,service,provenance}.py`, `tests/unit/test_audit_and_provenance.py` | Complete Phase X audit persistence and public-API provenance DAG query service + unit suites |
| **`WP03-C` (Workflow wiring, Alembic `d83e5a17c402`, Guard & DB Integration)** | `src/ai_lifecycle/workflow/{__init__,errors,schemas,service}.py`, `migrations/env.py`, `migrations/versions/d83e5a17c402_create_human_review_and_audit_tables.py`, `tests/integration/database_target_guard.py`, `tests/unit/test_database_target_guard.py`, `tests/architecture/test_review_provenance_boundaries.py`, `tests/integration/{test_human_review,test_audit_and_provenance,test_wp03_migrations}.py`, `docs/verification-evidence/WP-03/` | Final P0 migration `d83e5a17c402`, guard sync, AST boundary proofs, and live PostgreSQL verification |

## 7. Milestones & Operational Checklist

- [ ] **M1 — Shared Workflow Review Failure Code (`WP03-C` pre-step):** Add `ReviewTaskFailureCode` (`stage="REVIEW_TASK_CREATION"`) and review workflow errors to `workflow/schemas.py` and `workflow/errors.py`.
- [ ] **M2 — Phase IX (`WP03-A`) & Phase X (`WP03-B`) Implementation in Parallel:** Build `human_review` + `HumanReviewCoordinator` and `audit_provenance` (`AuditEvent` + `ProvenanceQueryService`) with unit suites.
- [ ] **M3 — Cohesive Alembic Migration `d83e5a17c402` & Guard Sync (`WP03-C`):** Author `d83e5a17c402_create_human_review_and_audit_tables.py`, register `human_review.models` and `audit_provenance.models` in `migrations/env.py`, update `database_target_guard.py` and `test_database_target_guard.py` to `d83e5a17c402`, and author `test_review_provenance_boundaries.py`.
- [ ] **M4 — Disposable Migration & Live PostgreSQL Verification (`WP03-C`):** Run `test_wp03_migrations.py` on `ai_lifecycle_m2_migration_test`, upgrade `ai_lifecycle_m2_test` to `d83e5a17c402`, run full `tests/integration` and `verify.ps1`, and record sanitized evidence in `docs/verification-evidence/WP-03/`.
- [ ] **M5 — Independent Swarm Review (`@reviewer`):** Obtain `PASS` / `PASS WITH NON-BLOCKING NOTES` from `@reviewer` before starting `WP-04`.

## 8. Acceptance Criteria and Definition of Done

1. All 16 lifecycle tables at `d83e5a17c402` pass `compare_metadata == []`, `alembic check`, and 13-table historical row preservation on `ai_lifecycle_m2_migration_test`.
2. `ReviewTask` is created only from `QualityGateResult(PASS)`; `WAITING_FOR_REVIEW` never commits without a `PENDING` `ReviewTask`; task-creation failure transitions `Workflow -> FAILED`; `APPROVE`/`REJECT` requires `Role.REVIEWER` and commits atomically with `ReviewTask -> COMPLETED` and `Workflow -> APPROVED/REJECTED`; decision-write failure preserves `WAITING_FOR_REVIEW`/`PENDING` for retry.
3. `ProvenanceQueryService` reconstructs full `Workflow`, `ModelVersion`, and `ReviewDecision` lineage using zero foreign `.models`/`.repository` imports, never fabricating downstream records after early termination.
4. Ruff, strict `mypy`, unit, contract, architecture, disposable migration, and PostgreSQL integration suites pass; protected baselines and `.git/index` remain untouched; `@reviewer` issues a qualifying `PASS`.

## 9. Test Strategy

- **Unit (`tests/unit/`):** `ReviewTask`/`ReviewDecision` DTO invariants, `Role.REVIEWER` vs `Role.ML_ENGINEER`/`Role.ADMIN` rejection, simulated DB write failures proving `WAITING_FOR_REVIEW`/`PENDING` preservation vs task-creation `FAILED` recovery, and mock-service `ProvenanceQueryService` DAG reconstruction across all terminal outcomes.
- **Architecture (`tests/architecture/test_review_provenance_boundaries.py`):** AST checks proving `human_review` never imports `workflow`, `audit_provenance` never imports `.models` or `.repository` from any other Core module, and `workflow/review.py` never imports foreign `.models` or `.repository`.
- **PostgreSQL Integration (`tests/integration/`):** Real DB atomic `ReviewTask` + `WAITING_FOR_REVIEW`, atomic `APPROVE`/`REJECT`, concurrent duplicate submission protection (`SELECT ... FOR UPDATE` + `UNIQUE`), injected flush failure rollback + retry to `APPROVED`, end-to-end DB provenance queries across all 3 views, and `test_wp03_migrations.py`.

## 10. Migration and Recovery

- **Chain:** `... -> b62f4e9a730c -> c41d8f20a91b -> d83e5a17c402` (final 9-revision P0 chain).
- **Additive safety:** Purely additive `CREATE TABLE` + `CREATE INDEX` DDL; zero mutation of the 13 existing tables.
- **Disposable roundtrip (`test_wp03_migrations.py`):** Verifies empty `base -> d83e5a17c402` parity, `d83e5a17c402 -> c41d8f20a91b` downgrade, seeded historical row preservation across all 13 predecessor tables on `c41d8f20a91b -> d83e5a17c402` upgrade, and synthetic roundtrip on `localhost:55432/ai_lifecycle_m2_migration_test`.

## 11. Impact & Conflict Analysis, Risks, and Open Questions

| Surface | Assessment & Disposition |
| --- | --- |
| **Requirements & authority** | Governed by `HD-01` ([ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md)) and `HD-02` ([ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md)). Compatible within grant. |
| **Whole-system behavior** | `HumanReviewQueryService` uses `EvaluationRunSnapshot.workflow_id` rather than `workflow` imports; `ProvenanceQueryService` composes public `*QueryService`s exclusively. |
| **Existing work & baselines** | Protected S1/M3 R&D files, 7 M1 contract files, `pyproject.toml`, `uv.lock`, `test_preprocessing_migrations.py`, and `test_wp02_migrations.py` remain untouched. |
| **Verification & recovery** | `database_target_guard.py` and `test_database_target_guard.py` advance together from `c41d8f20a91b` to final P0 head `d83e5a17c402`. |

## 12. Decisions and Rationale

- **Lock order `Workflow` before `ReviewTask` in `submit_review_decision`:** Matches the repository-wide `Workflow`-first pessimistic lock discipline established in `WP-01` and `WP-02`, eliminating deadlock risk under concurrent API/CLI calls.
- **Public-service-only composition in `ProvenanceQueryService`:** Satisfies [Architecture §11.4](../architecture.md) and `AR-04` without duplicating table ownership or creating brittle cross-module SQL joins.

## 13. Progress

- [x] `2026-11-18`: Authored complete `WP-03` specification and ExecPlan under `HD-02`.
- [x] Complete Wave 1 Independent Plan Review (`@reviewer`).
- [x] Execute M1–M4 implementation and verification in Wave 3 after `WP-02` passes review (`WP03-A`, `WP03-B`, `WP03-C`).
- [ ] Complete Wave 3 Independent Implementation Review (`@reviewer`).

## 14. Surprises & Discoveries

- Tracing `ReviewDecision -> ReviewTask -> QualityGateResult -> EvaluationResult -> EvaluationRun -> ModelVersion -> TrainingRun -> Workflow` requires zero extra foreign keys because each upstream link already has an exact public `require_*` query on its owning module's `*QueryService`.
- Resolving mypy namespace collision required renaming integration test file to `tests/integration/test_audit_and_provenance_integration.py` under coordinator authorization (#45).

## 15. Verification Results & Review Status

- **Verification status:** `VERIFIED` (`static-and-alembic.log`, `pytest-wp03-migrations.log`, `pytest-wp03-integration.log`, `db-preflight.json`, `db-postflight.json`, `governance-postflight.json`, `preservation.json`, `product-offline-pytest.log`).
- **Review / approval status:** Wave 1 Independent Plan Review `PASS` (`@reviewer`); Wave 3 Independent Implementation Review `READY_FOR_REVIEW`; Human Acceptance reserved for P3 Terminal `READY_FOR_REVIEW` stop after `WP-05`; Git commit unauthorized (`SECURITY HOLD ACTIVE`).

## 16. Outcomes & Retrospective / Final Handoff

- **Achieved:** Complete implementation and verification of Phases IX and X across disjoint slices `WP03-A`, `WP03-B`, and `WP03-C`. All 178 integration tests pass in PostgreSQL, Alembic head `d83e5a17c402` verified with 0 leaked rows, and 100% historical data preservation confirmed.
- **Resumption point:** `@reviewer` conducts Wave 3 Independent Implementation Review for `WP-03`. Upon qualifying `PASS`, continuous execution advances to Wave 4 (`WP-04`).
