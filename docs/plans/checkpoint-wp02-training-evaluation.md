# Checkpoint ExecPlan — WP-02: Training, Model Registration, Evaluation, and Deterministic Quality Gate

- **Work Package:** [WP-02](../work-packages/product-p0/WP-02.md)
- **Canonical Roadmap Coverage:** [Implementation Plan](../implementation-plan.md) §54 (Phase VII) & §55 (Phase VIII)
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`)
- **Status:** `READY_FOR_REVIEW` (`VERIFIED` across offline, disposable migration, and live PostgreSQL suites; awaiting Wave 2 Independent Implementation Review by `@reviewer`)

---

## 1. Objective and Motivation

`WP-02` implements the core ML/CV execution and quality-enforcement heart of the P0 lifecycle:

1. **Phase VII (`ai_lifecycle.model_lifecycle` + `ModelTrainingCoordinator`):** Persist traceable `TrainingRun` attempts (`CREATED -> RUNNING -> SUCCEEDED | FAILED`), invoke `TrainingCapability.train(...)` outside database transactions using exact effective input (`PreparedDataArtifact` if source preprocessing ran and succeeded, else `source_dataset_version_id`), seal and publish trained model bytes via `LocalArtifactStore` (`local://models/<workflow_id>/<training_run_id>/<artifact_id>/model.bin`), and register at most one `ModelVersion` per `SUCCEEDED` `TrainingRun` while ensuring failed training creates zero `ModelVersion`.
2. **Phase VIII (`ai_lifecycle.evaluation` + `ModelEvaluationCoordinator`):** Extend the existing `evaluation` module additively without breaking `QualityGatePolicy`, persist `EvaluationRun` and atomic `EvaluationResult` against `workflow.evaluation_dataset_version_id` (enforcing `prepared_data_artifact_id = None` whenever `source != evaluation`), run the deterministic Core `QualityGateEvaluator` across all 5 `ComparisonOperator` variants and `CombinationRule.ALL`, distinguish missing-metric technical gate failure (`Workflow -> FAILED`, zero `QualityGateResult`) from valid quality failure (`QualityGateResult(FAIL)` + `Workflow -> GATE_FAILED`), and persist `QualityGateResult(PASS)` while keeping `Workflow` in `IN_PROGRESS` for `WP-03` Human Review task creation.

## 2. Baseline and Initial State

- **Git HEAD:** `1b8c384494cf043421315e8a7e1de50e6f033283` on `main` (`staged_diff_count = 0`).
- **Database schema baseline:** Revision `b62f4e9a730c` (`datasets`, `dataset_versions`, `plugin_registrations`, `quality_gate_policies`, `workflows`, `validation_results`, `preprocessing_operations`, `prepared_data_artifacts`).
- **Existing module state:**
  - `src/ai_lifecycle/model_lifecycle/__init__.py` is an empty placeholder.
  - `src/ai_lifecycle/evaluation/` contains `QualityGatePolicy`, `QualityGatePolicyStatus`, `RegisterQualityGatePolicyCommand`, `QualityGatePolicySnapshot`, `QualityGatePolicyRepository`, `QualityGatePolicyCommandService`, `QualityGatePolicyQueryService`, and policy errors (`DuplicateQualityGatePolicyError`, `QualityGatePolicyDisabledError`, `QualityGatePolicyNotFoundError`).
  - `src/ai_lifecycle/infrastructure/local_artifact_store.py` (`WP-01`) provides `LocalArtifactStore` (`put`, `get`, `exists`, `verify`, `ALLOWED_AREAS = {"datasets", "prepared", "models", "evaluations", "plugins"}`).
  - `src/ai_lifecycle/plugin_management/resolver.py` (`WP-01`) provides Session-free `verify_capability_snapshot`.
- **Protected work:** All paths listed in [WP-02 excluded_files](../work-packages/product-p0/WP-02.md#3-change-boundary-and-exclusions) and [ADR 0004 §4](../adr/0004-hd02-continuous-swarm-execution.md#4-protected-baselines--bounded-additive-extension-rule).

## 3. Sources and Constraints

- [Architecture](../architecture.md) §§7–9, 14–18, 22.
- [Module Interface Design](../module-interface-design.md) §§22–42, 73–75, 85, 87, 89–90, 95–96.
- [Domain Contract](../domain-contract.md) §§7–10 (`TrainingCapability`, `EvaluationCapability`, `QualityGatePolicySpec`).
- [Lifecycle Data Model](../lifecycle-data-model.md) §§21–42, 52, 54, 56, `LDM-07`..`LDM-28`, `LDM-39`..`LDM-41`, `LDM-47`..`LDM-48`.
- [Workflow State Model](../workflow-state-model.md) §§37–48, 56–57, `WSM-10`..`WSM-14`, `WSM-21`, `WSM-25`.
- [Implementation Plan](../implementation-plan.md) §§8–15, 24–28, 40, 54–55.

## 4. Scope & Exact Schema / Contract Specification

### 4.1 Exact PostgreSQL Tables, Columns, Foreign Keys, and Uniqueness Constraints

Single cohesive Alembic revision `migrations/versions/c41d8f20a91b_create_training_and_evaluation_tables.py` (`revision = "c41d8f20a91b"`, `down_revision = "b62f4e9a730c"`):

1. **`training_runs`** (`ai_lifecycle.model_lifecycle.models.TrainingRun`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `workflow_id`: `UUID(as_uuid=True)`, `ForeignKey("workflows.id", ondelete="RESTRICT")`, `nullable=False`
   - `source_dataset_version_id`: `UUID(as_uuid=True)`, `ForeignKey("dataset_versions.id", ondelete="RESTRICT")`, `nullable=False`
   - `prepared_data_artifact_id`: `UUID(as_uuid=True) | None`, `ForeignKey("prepared_data_artifacts.id", ondelete="RESTRICT")`, `nullable=True`
   - `plugin_registration_id`: `UUID(as_uuid=True)`, `ForeignKey("plugin_registrations.id", ondelete="RESTRICT")`, `nullable=False`
   - `training_config`: `JSONB`, `nullable=False`
   - `status`: `Enum("CREATED", "RUNNING", "SUCCEEDED", "FAILED", name="training_run_status", native_enum=False, create_constraint=True)`, `nullable=False`
   - `started_at`: `DateTime(timezone=True)`, `nullable=True`
   - `completed_at`: `DateTime(timezone=True)`, `nullable=True`
   - `error_info`: `JSONB(none_as_null=True)`, `nullable=True`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict` (on `SUCCEEDED`, stores reserved `"completion"` envelope containing `schema_version=1`, `training_summary`, `training_metrics`, `output_metadata`, and `produced_model_artifact`)
   - Uniqueness: `UniqueConstraint("workflow_id", name="uq_training_runs_workflow_id")`

2. **`model_versions`** (`ai_lifecycle.model_lifecycle.models.ModelVersion`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `training_run_id`: `UUID(as_uuid=True)`, `ForeignKey("training_runs.id", ondelete="RESTRICT")`, `nullable=False`
   - `model_artifact_ref`: `Text`, `nullable=False` (canonical `local://models/<workflow_id>/<training_run_id>/<artifact_id>/model.bin`)
   - `model_artifact_hash`: `Text`, `nullable=False` (`sha256:<64 lowercase hex>`)
   - `created_at`: `DateTime(timezone=True)`, `nullable=False`, `server_default=sa.text("now()")`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict`
   - Non-duplication rule (`LDM-12`, `LDM-39`): no `dataset_version_id` or `workflow_id` column.
   - Uniqueness: `UniqueConstraint("training_run_id", name="uq_model_versions_training_run_id")`

3. **`evaluation_runs`** (`ai_lifecycle.evaluation.models.EvaluationRun`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `workflow_id`: `UUID(as_uuid=True)`, `ForeignKey("workflows.id", ondelete="RESTRICT")`, `nullable=False`
   - `model_version_id`: `UUID(as_uuid=True)`, `ForeignKey("model_versions.id", ondelete="RESTRICT")`, `nullable=False`
   - `evaluation_dataset_version_id`: `UUID(as_uuid=True)`, `ForeignKey("dataset_versions.id", ondelete="RESTRICT")`, `nullable=False`
   - `prepared_data_artifact_id`: `UUID(as_uuid=True) | None`, `ForeignKey("prepared_data_artifacts.id", ondelete="RESTRICT")`, `nullable=True`
   - `plugin_registration_id`: `UUID(as_uuid=True)`, `ForeignKey("plugin_registrations.id", ondelete="RESTRICT")`, `nullable=False`
   - `evaluation_config`: `JSONB`, `nullable=False`
   - `status`: `Enum("CREATED", "RUNNING", "SUCCEEDED", "FAILED", name="evaluation_run_status", native_enum=False, create_constraint=True)`, `nullable=False`
   - `started_at`: `DateTime(timezone=True)`, `nullable=True`
   - `completed_at`: `DateTime(timezone=True)`, `nullable=True`
   - `error_info`: `JSONB(none_as_null=True)`, `nullable=True`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict`
   - Uniqueness: `UniqueConstraint("workflow_id", name="uq_evaluation_runs_workflow_id")`

4. **`evaluation_results`** (`ai_lifecycle.evaluation.models.EvaluationResult`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `evaluation_run_id`: `UUID(as_uuid=True)`, `ForeignKey("evaluation_runs.id", ondelete="RESTRICT")`, `nullable=False`
   - `metrics`: `JSONB`, `nullable=False` (non-empty `dict[str, float]` with finite numeric values)
   - `summary`: `Text`, `nullable=False`
   - `artifact_refs`: `JSONB`, `nullable=False` (list of serialized `ArtifactDescriptor` dicts)
   - `created_at`: `DateTime(timezone=True)`, `nullable=False`, `server_default=sa.text("now()")`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict`
   - Non-duplication rule (`LDM-19`, `LDM-39`): no `model_version_id`, `evaluation_dataset_version_id`, `prepared_data_artifact_id`, `plugin_registration_id`, or `workflow_id` column.
   - Uniqueness: `UniqueConstraint("evaluation_run_id", name="uq_evaluation_results_evaluation_run_id")`

5. **`quality_gate_results`** (`ai_lifecycle.evaluation.models.QualityGateResult`):
   - `id`: `UUID(as_uuid=True)`, PK, `nullable=False`, `default=uuid.uuid4`
   - `evaluation_result_id`: `UUID(as_uuid=True)`, `ForeignKey("evaluation_results.id", ondelete="RESTRICT")`, `nullable=False`
   - `quality_gate_policy_id`: `UUID(as_uuid=True)`, `ForeignKey("quality_gate_policies.id", ondelete="RESTRICT")`, `nullable=False`
   - `decision`: `Enum("PASS", "FAIL", name="quality_gate_decision", native_enum=False, create_constraint=True)`, `nullable=False`
   - `evaluated_conditions`: `JSONB`, `nullable=False` (list of `{metric, operator, threshold, observed_value, passed}`)
   - `created_at`: `DateTime(timezone=True)`, `nullable=False`, `server_default=sa.text("now()")`
   - `metadata`: `JSONB` (ORM attribute `metadata_`), `nullable=False`, `default=dict`
   - Uniqueness: `UniqueConstraint("evaluation_result_id", name="uq_quality_gate_results_evaluation_result_id")`

### 4.2 Exact Python Classes, DTOs, Errors, and Public Services

- **`src/ai_lifecycle/model_lifecycle/`:**
  - Enums & Failure Codes (`contracts.py`): `TrainingRunStatus` (`CREATED`, `RUNNING`, `SUCCEEDED`, `FAILED`), `TrainingFailureCode` (`INPUT_UNAVAILABLE`, `PLUGIN_UNAVAILABLE`, `CONTEXT_INVALID`, `PREPARATION_FAILED`, `EXECUTION_FAILED`, `OUTPUT_INVALID`), `ModelRegistrationFailureCode` (`ARTIFACT_INVALID`, `PUBLICATION_FAILED`, `REGISTRATION_FAILED`), `TrainingErrorInfo`, `ModelRegistrationErrorInfo`, `TrainingCompletionEnvelope`.
  - Frozen DTOs (`contracts.py` / `schemas.py`): `CreateTrainingRunCommand`, `MarkTrainingRunningCommand`, `CompleteTrainingRunCommand`, `FailTrainingRunCommand`, `PublishedModelArtifactDescriptor`, `RegisterModelVersionCommand`, `TrainingRunSnapshot`, `ModelVersionSnapshot`.
  - Errors (`errors.py`): `ModelLifecycleError`, `TrainingRunNotFoundError`, `ModelVersionNotFoundError`, `TrainingConflictError`, `TrainingInputProvenanceError`, `ModelRegistrationNotEligibleError`, `DuplicateModelVersionError`.
  - Services (`service.py`):
    - `ModelLifecycleCommandService(session)` (flush-only; validates `prepared_data_artifact_id` provenance via `DatasetQueryService(session)`): `create_training_run`, `mark_training_running`, `complete_training_run`, `fail_training_run`, `register_model_version`.
    - `ModelLifecycleQueryService(session)`: `get_training_run`, `require_training_run`, `find_training_run_by_workflow`, `get_model_version`, `require_model_version`, `find_model_version_by_training_run`.

- **`src/ai_lifecycle/evaluation/` (additive to existing `QualityGatePolicy` surface):**
  - Enums & Failure Codes (`contracts.py`): `EvaluationRunStatus` (`CREATED`, `RUNNING`, `SUCCEEDED`, `FAILED`), `QualityGateDecision` (`PASS`, `FAIL`), `EvaluationFailureCode` (`INPUT_UNAVAILABLE`, `MODEL_UNAVAILABLE`, `PLUGIN_UNAVAILABLE`, `CONTEXT_INVALID`, `PREPARATION_FAILED`, `EXECUTION_FAILED`, `OUTPUT_INVALID`, `ARTIFACT_INVALID`, `RESULT_PERSISTENCE_FAILED`), `QualityGateFailureCode` (`POLICY_UNAVAILABLE`, `EVIDENCE_UNAVAILABLE`, `METRIC_MISSING`, `EVALUATION_INVALID`), `EvaluationErrorInfo`, `QualityGateErrorInfo`.
  - Frozen DTOs (`contracts.py` / `schemas.py`): `CreateEvaluationRunCommand`, `MarkEvaluationRunningCommand`, `CompleteEvaluationCommand`, `FailEvaluationCommand`, `EvaluationRunSnapshot`, `EvaluationResultSnapshot`, `EvaluationCompletion`, `EvaluatedCondition`, `EvaluateQualityGateCommand`, `QualityGateResultSnapshot`, `QualityGateEvaluation`.
  - Evaluator (`evaluator.py`): `QualityGateEvaluator.evaluate(metrics: Mapping[str, float], policy: QualityGatePolicySnapshot) -> tuple[QualityGateDecision, tuple[EvaluatedCondition, ...]]`.
  - Additive Errors (`errors.py`): `EvaluationRunNotFoundError`, `EvaluationResultNotFoundError`, `QualityGateResultNotFoundError`, `EvaluationConflictError`, `EvaluationInputProvenanceError`, `QualityGateTechnicalError`, `QualityGateMissingMetricError`, `DuplicateQualityGateResultError` (preserving `EvaluationError`, `QualityGatePolicyNotFoundError`, `DuplicateQualityGatePolicyError`, `QualityGatePolicyDisabledError` unchanged).
  - Additive Services (`service.py`):
    - `EvaluationCommandService(session)`: `create_evaluation_run` (validates `model_version_id` via `ModelLifecycleQueryService`, `evaluation_dataset_version_id` and optional `prepared_data_artifact_id` provenance via `DatasetQueryService`, `plugin_registration_id` via `PluginRegistryQueryService`), `mark_evaluation_running`, `complete_evaluation` (atomic `EvaluationResult` + `EvaluationRun -> SUCCEEDED`), `fail_evaluation`, `evaluate_quality_gate`.
    - `EvaluationQueryService(session)`: `get_evaluation_run`, `require_evaluation_run`, `find_evaluation_run_by_workflow`, `get_evaluation_result`, `require_evaluation_result`, `find_evaluation_result_by_run`, `get_quality_gate_result`, `require_quality_gate_result`, `find_quality_gate_result_by_evaluation_result`.

- **`src/ai_lifecycle/workflow/`:**
  - `schemas.py`: Additive extension of `WorkflowFailureReason` union to accept `TrainingFailureCode` (`stage="TRAINING"`), `ModelRegistrationFailureCode` (`stage="MODEL_REGISTRATION"`), `EvaluationFailureCode` (`stage="EVALUATION"`), and `QualityGateFailureCode` (`stage="QUALITY_GATE"`).
  - `errors.py`: Additive `TrainingNotAllowedError`, `TrainingAlreadyRecordedError`, `TrainingInProgressError`, `TrainingCapacityError`, `TrainingContextChangedError`, `EvaluationNotAllowedError`, `EvaluationAlreadyRecordedError`, `EvaluationInProgressError`, `EvaluationCapacityError`, `EvaluationContextChangedError`, `QualityGateNotAllowedError`, `QualityGateAlreadyRecordedError`.
  - `training_contracts.py` & `training.py`: `TrainingExecutionOutcome`, `TrainingInvalidConfigurationOutcome`, `TrainingStageOutcome`, and `ModelTrainingCoordinator`:
    - `Tx1`: Lock `Workflow` (`IN_PROGRESS`), verify `ValidationResult.valid == True`, resolve effective input (`PreparedDataArtifact` when `preprocessing_enabled` else `source_dataset_version`), create `TrainingRun(CREATED)` (or fail `Workflow`/`TrainingRun` on pre-admission errors).
    - Detached: allocate confined staging `<artifact_root>/staging/<workflow_id>/<training_run_id>/<candidate_id>/model.bin`, resolve effective input local path via `LocalArtifactStore.get` when `local://...`, run `verify_capability_snapshot(TRAINING)`.
    - `Tx2`: Lock `Workflow` before `TrainingRun`, recheck pins and `ACTIVE` plugin status, mark `TrainingRun -> RUNNING`.
    - Detached: invoke `plugin.train(TrainingInput)` (supporting plugins that write to `run_context["output_target"]["local_path"]` as well as deterministic contract test plugins returning `fake://` bytes only when staged bytes are not used—note: coordinator requires either staged bytes published via `LocalArtifactStore.put(..., f"models/{workflow_id}/{training_run_id}/{artifact_id}/model.bin")` or serializes verified deterministic payload if configured; specifically, real and local plugins write to `output_target["local_path"]` and coordinator seals via `LocalArtifactStore.put`, rejecting mismatched/missing candidate files as `ModelRegistrationFailureCode.ARTIFACT_INVALID`!).
    - `Tx3` / `Tx4`: On `plugin.train` or `TrainingOutput` failure -> `Tx3` marks `TrainingRun -> FAILED` + `Workflow -> FAILED` (`stage="TRAINING"`, zero `ModelVersion`). On `plugin.train` success -> `Tx3` marks `TrainingRun -> SUCCEEDED`, detached `LocalArtifactStore.put` seals `local://models/<workflow_id>/<training_run_id>/<artifact_id>/model.bin`, and `Tx4` registers `ModelVersion` (or on publication/registration failure transitions `Workflow -> FAILED` with `stage="MODEL_REGISTRATION"`, preserving `TrainingRun=SUCCEEDED` and zero `ModelVersion`).
  - `evaluation_contracts.py` & `evaluation.py`: `EvaluationExecutionOutcome`, `EvaluationInvalidConfigurationOutcome`, `EvaluationStageOutcome`, `QualityGateExecutionOutcome`, and `ModelEvaluationCoordinator`:
    - Enforces `evaluation_dataset_version_id == workflow.evaluation_dataset_version_id` and `prepared_data_artifact_id = None` when `source_dataset_version_id != evaluation_dataset_version_id` (reusing `PreparedDataArtifact` only when `source == evaluation` and `preprocessing_enabled`).
    - `Tx1` (create `EvaluationRun(CREATED)`), Detached (`LocalArtifactStore.get` model & eval data + `verify_capability_snapshot(EVALUATION)`), `Tx2` (`Workflow` before `EvaluationRun`, `CREATED -> RUNNING`), Detached (`plugin.evaluate(EvaluationInput)` + optional evaluation artifact sealing under `evaluations/...`), `Tx3` (atomic `EvaluationResult` + `EvaluationRun -> SUCCEEDED`, or `EvaluationRun -> FAILED` + `Workflow -> FAILED`).
    - `execute_quality_gate` (`Tx4`, also callable via `execute_evaluation_and_gate`): locks `Workflow` (`IN_PROGRESS`), invokes `EvaluationCommandService(session).evaluate_quality_gate`; missing metric -> zero `QualityGateResult` + `Workflow -> FAILED` (`stage="QUALITY_GATE"`); valid `FAIL` -> atomic `QualityGateResult(FAIL)` + `Workflow -> GATE_FAILED`; valid `PASS` -> `QualityGateResult(PASS)` while `Workflow` remains `IN_PROGRESS`.

## 5. Exclusions

- Human Review (`ReviewTask`, `ReviewDecision`, `WAITING_FOR_REVIEW -> APPROVED/REJECTED`) belongs to `WP-03`.
- Audit trail (`AuditEvent`) and `ProvenanceQueryService` belong to `WP-03`.
- Real CV/Detection plugins, `WorkflowOrchestrator`, FastAPI routes, CLI, and 11 E2E scenarios belong to `WP-04`.
- Zero access to `localhost:55432/ai_lifecycle`; zero Git staging/commits/pushes; `SECURITY HOLD ACTIVE`.

## 6. Modules, Interfaces, and Non-Overlapping Parallel Worker Slices

| Worker Slice | Owned Files (100% Disjoint) | Public Exports / Deliverable |
| --- | --- | --- |
| **`WP02-A` (`model_lifecycle` + `ModelTrainingCoordinator`)** | `src/ai_lifecycle/model_lifecycle/{__init__,errors,contracts,models,snapshots,schemas,repository,service}.py`, `src/ai_lifecycle/workflow/{training_contracts,training}.py`, `tests/unit/{test_model_lifecycle_contracts,test_model_training_coordinator}.py` | Complete Phase VII module, training coordinator, and isolated unit suites |
| **`WP02-B` (`evaluation` extension + `ModelEvaluationCoordinator`)** | `src/ai_lifecycle/evaluation/{__init__,errors,contracts,evaluator,models,snapshots,schemas,repository,service}.py`, `src/ai_lifecycle/workflow/{evaluation_contracts,evaluation}.py`, `tests/unit/{test_evaluation_contracts,test_quality_gate_evaluator,test_model_evaluation_coordinator}.py` | Complete Phase VIII additive module, deterministic evaluator, evaluation/gate coordinator, and unit suites |
| **`WP02-C` (Workflow wiring, Alembic `c41d8f20a91b`, Guard & DB Integration)** | `src/ai_lifecycle/workflow/{__init__,errors,schemas}.py`, `migrations/env.py`, `migrations/versions/c41d8f20a91b_create_training_and_evaluation_tables.py`, `tests/integration/database_target_guard.py`, `tests/unit/{test_database_target_guard,test_preprocessing_schema}.py`, `tests/architecture/test_training_evaluation_boundaries.py`, `tests/integration/{test_model_lifecycle_and_training,test_evaluation_and_quality_gate,test_wp02_migrations}.py`, `docs/verification-evidence/WP-02/` | Unified failure codes, cohesive migration, guard sync, boundary tests, and live PostgreSQL verification |

Note: `WP02-A` and `WP02-B` execute in parallel once `WP02-C` (or coordinator pre-step) lands the small shared enum additions in `workflow/schemas.py` and `workflow/errors.py` (or `WP02-C` integrates immediately after `WP02-A` and `WP02-B` finish). No two active workers ever edit the same file concurrently.

## 7. Milestones & Operational Checklist

- [x] **M1 — Shared Workflow Failure Taxonomy (`WP02-C` pre-step):** Add `TrainingFailureCode`, `ModelRegistrationFailureCode`, `EvaluationFailureCode`, and `QualityGateFailureCode` support to `workflow/schemas.py` and `workflow/errors.py` while keeping all existing `PRE_EXECUTION`/`VALIDATION`/`PREPROCESSING` unit tests green.
- [x] **M2 — Phase VII Implementation (`WP02-A`) & Phase VIII Implementation (`WP02-B`) in Parallel:** Implement `model_lifecycle` + `ModelTrainingCoordinator` (`WP02-A`) and additive `evaluation` + `QualityGateEvaluator` + `ModelEvaluationCoordinator` (`WP02-B`) with comprehensive unit tests.
- [x] **M3 — Cohesive Alembic Migration `c41d8f20a91b` & Guard Sync (`WP02-C`):** Author `c41d8f20a91b_create_training_and_evaluation_tables.py`, register `model_lifecycle.models` in `migrations/env.py`, update `database_target_guard.py`, `test_database_target_guard.py`, and `test_preprocessing_schema.py` head check, and add AST boundary tests in `test_training_evaluation_boundaries.py`.
- [x] **M4 — Disposable Migration & Live PostgreSQL Verification (`WP02-C`):** Execute `test_wp02_migrations.py` on `ai_lifecycle_m2_migration_test`, upgrade `ai_lifecycle_m2_test` to `c41d8f20a91b`, run offline + PostgreSQL integration suites, and capture sanitized receipts in `docs/verification-evidence/WP-02/`.
- [ ] **M5 — Independent Swarm Review (`@reviewer`):** Obtain `PASS` / `PASS WITH NON-BLOCKING NOTES` from `@reviewer` before starting `WP-03`.

## 8. Acceptance Criteria and Definition of Done

1. All 5 tables (`training_runs`, `model_versions`, `evaluation_runs`, `evaluation_results`, `quality_gate_results`) match SQLAlchemy metadata (`compare_metadata == []`, `alembic check` PASS) with exact `RESTRICT` FKs and uniqueness constraints.
2. `ModelTrainingCoordinator` and `ModelEvaluationCoordinator` hold zero DB session/transaction across `verify_capability_snapshot`, plugin `train`/`evaluate`, or `LocalArtifactStore` I/O, and enforce `Workflow`-first lock ordering.
3. All negative business vs technical failure distinctions hold: missing metric -> `FAILED` (zero `QualityGateResult`), valid gate `FAIL` -> `GATE_FAILED` (`QualityGateResult(FAIL)`), valid gate `PASS` -> `IN_PROGRESS` (`QualityGateResult(PASS)`), failed training -> `FAILED` (zero `ModelVersion`), registration failure after training -> `FAILED` (`TrainingRun=SUCCEEDED`, zero `ModelVersion`), `source != eval` -> `EvaluationRun.prepared_data_artifact_id is None`.
4. Ruff, strict `mypy`, unit, contract, architecture, disposable migration, and live PostgreSQL integration checks pass; protected baselines and `.git/index` are untouched; `@reviewer` issues a qualifying `PASS`.

## 9. Test Strategy

- **Unit (`tests/unit/`):** DTO immutability & validation, `QualityGateEvaluator` across all 5 `ComparisonOperator` values + boundary floats + missing/NaN metrics, fake-session `Tx1..Tx4` transaction-closure proofs (asserting `active_sessions == 0` inside plugin/store callbacks), lock-order assertions, and `test_database_target_guard.py`.
- **Architecture (`tests/architecture/test_training_evaluation_boundaries.py`):** AST checks proving `model_lifecycle` and `evaluation` never import `workflow`, `workflow/training.py` and `workflow/evaluation.py` never import foreign `.models` or `.repository`, and no Core module imports `ai_lifecycle_plugins`.
- **PostgreSQL Integration (`tests/integration/`):** Real DB persistence, `UNIQUE` & `RESTRICT` FK enforcement, concurrent duplicate-prevention, `LocalArtifactStore` model sealing, `source == eval` vs `source != eval` dataset tests, policy `ACTIVE`/`DISABLED` checks, and `test_wp02_migrations.py` on `ai_lifecycle_m2_migration_test`.

## 10. Migration and Recovery

- **Chain:** `2c8c464e7661 -> f633438c4c6e -> 41ca12d774db -> 8bd742c93e10 -> ca6f9e2b3104 -> e72a9c418b06 -> b62f4e9a730c -> c41d8f20a91b`.
- **Additive safety:** Purely additive `CREATE TABLE` DDL; zero `ALTER` or mutation of the 8 existing tables.
- **Disposable roundtrip (`test_wp02_migrations.py`):** Tests empty `base -> c41d8f20a91b` parity, `c41d8f20a91b -> b62f4e9a730c` downgrade, seeded historical row preservation across all 8 predecessor tables on `b62f4e9a730c -> c41d8f20a91b` upgrade, and synthetic new-table roundtrip exclusively on `localhost:55432/ai_lifecycle_m2_migration_test`.

## 11. Impact & Conflict Analysis, Risks, and Open Questions

| Surface | Assessment & Disposition |
| --- | --- |
| **Requirements & authority** | Governed by `HD-01` ([ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md)) and `HD-02` ([ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md)). Compatible within grant. |
| **Whole-system behavior** | `QualityGatePolicy` surface in `src/ai_lifecycle/evaluation/` is preserved 100% additively; `WorkflowFailureReason` in `workflow/schemas.py` is extended additively after Wave 1 `WP-01` review closes. |
| **Existing work & baselines** | Protected S1/M3 R&D files, 7 M1 contract files, `pyproject.toml`, `uv.lock`, and `test_preprocessing_migrations.py` remain untouched. |
| **Verification & recovery** | `database_target_guard.py` and `test_database_target_guard.py` move together from `b62f4e9a730c` to `c41d8f20a91b`. |

## 12. Decisions and Rationale

- **Separate `Tx3` (`TrainingRun -> SUCCEEDED`) and `Tx4` (`register_model_version`) around detached `LocalArtifactStore` model sealing:** Honors [Module Interface Design §27](../module-interface-design.md) (*"A failed ModelVersion registration does not rewrite the TrainingRun into a different historical training outcome"*) while keeping zero DB transaction open during `LocalArtifactStore.put`.
- **`UNIQUE(evaluation_result_id)` on `quality_gate_results`:** Enforces P0's one-Workflow-one-attempt gate decision invariant at the database level alongside service checks.

## 13. Progress

- [x] `2026-11-18`: Authored complete `WP-02` specification and ExecPlan under `HD-02`.
- [x] `2026-11-18`: Completed Wave 1 Independent Plan Review (`@reviewer` `PASS`).
- [x] `2026-11-18`: Executed M1–M4 implementation and offline + disposable migration + live PostgreSQL verification in Wave 2 (`WP02-A`, `WP02-B`, `WP02-C`).
- [ ] Complete Wave 2 Independent Implementation Review (`@reviewer`).

## 14. Surprises & Discoveries

- `tests/unit/test_database_target_guard.py` (`FakeEngine.revisions`) and `tests/integration/test_preprocessing_migrations.py` (`len(walk_revisions()) == 7`) were identified during Wave 1 source inspection and explicitly accounted for in `WP02-C` so zero regression is introduced.
- During M4 offline verification, `tests/unit/test_preprocessing_schema.py:129` failed on `assert scripts.get_heads() == ["b62f4e9a730c"]`. Under explicit Wave 2 coordinator grant (#29), `tests/unit/test_preprocessing_schema.py` was added to `WP-02` `target_files` and updated to `assert len(scripts.get_heads()) == 1` (retaining `scripts.get_revision("b62f4e9a730c") is not None` and full DDL checks).
- Under `pg8000`, PostgreSQL SQLSTATE `23503` (`RESTRICT` foreign-key violation) raises `sqlalchemy.exc.ProgrammingError`; `test_wp02_migrations.py` retained the initial failure receipt (`initial-migration-test-failure.log`) and checks `(IntegrityError, ProgrammingError)` with `"23503"`.

## 15. Verification Results & Review Status

- **Verification status:** `VERIFIED` (`2026-11-18`; receipts in [docs/verification-evidence/WP-02/README.md](../verification-evidence/WP-02/README.md)):
  - `ruff check src migrations tests`: `PASS` (`exit 0`).
  - `ruff format --check src migrations tests`: `PASS` (`exit 0`, `148 files already formatted`).
  - `mypy src migrations tests`: `PASS` (`exit 0`, `Success: no issues found in 148 source files`).
  - Offline product unit/contract/architecture suites: `PASS` (`exit 0`, `813 passed, 19 skipped in 14.25s`).
  - Disposable migration parity/downgrade/preservation/roundtrip (`test_wp02_migrations.py` on `localhost:55432/ai_lifecycle_m2_migration_test`, OID `42866`): `PASS` (`exit 0`, `1 passed in 116.05s`, Phases A–D PASS, `compare_metadata == []`, `alembic check` PASS, 8-table baseline SHA-256 `d156b509602a3114bd8e518cc98a5d8e687f52c8ee0df24323f722080fdf0003`, disposable DB dropped post-test).
  - Live PostgreSQL upgrade & integration (`localhost:55432/ai_lifecycle_m2_test`, OID `25246`): `PASS` (`exit 0`, `alembic upgrade head` `b62f4e9a730c -> c41d8f20a91b`, `alembic current == heads == c41d8f20a91b (head)`, `alembic check` PASS, `165 passed in 99.42s`, `0` leaked rows across all `13` public tables postflight; full-repository `verify.ps1` scheduled at terminal `WP-05` per `HD-02`).
  - Governance & preservation (`check_agent_state.py --json`, `preservation.json`): `PASS` (`exit 0`, `95` snapshots verified, `0` staged changes, `HEAD` and `.git/index` and all protected M1/M3 R&D files byte-identical).
- **Review / approval status:** Wave 1 Independent Plan Review `PASS` (`@reviewer`); Wave 2 Independent Implementation Review `READY_FOR_REVIEW` (`@reviewer`); Human Acceptance reserved for P3 Terminal `READY_FOR_REVIEW` stop after `WP-05`; Git commit unauthorized (`SECURITY HOLD ACTIVE`).

## 16. Outcomes & Retrospective / Final Handoff

- **Achieved:** Complete Phase VII (`model_lifecycle` + `ModelTrainingCoordinator`) and Phase VIII (`evaluation` runs/results/`QualityGateEvaluator`/gate + `ModelEvaluationCoordinator`) implementation, cohesive Alembic migration `c41d8f20a91b`, AST boundary tests, disposable migration roundtrip proof, and live PostgreSQL integration verification.
- **Resumption point:** Independent Implementation Review of `WP-02` by `@reviewer` against [review-subject.json](../verification-evidence/WP-02/review-subject.json), advancing continuous execution to Wave 3 (`WP-03`) upon qualifying `PASS`.
