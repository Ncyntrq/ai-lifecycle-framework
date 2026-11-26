# Technical Report: Domain-Extensible AI Lifecycle Management Framework

**Project:** AI Lifecycle Framework (`ai-lifecycle-framework`)
**Context:** SE121 Capstone Project (Đồ án 1) Defense
**Report Date:** 2026-11-26 *(Capstone Submission Target: `<= 2026-12-20`)*
**Baseline Revision:** `8bc5c2cea60d5c6e8eee771a97655f2841e45516` (`8bc5c2c` on `main`, sole parent `2e17b02`, Alembic Head `d83e5a17c402`; includes Maintainer-accepted & locally recorded `W2-A` / `CORE-02` evaluation artifact sealing under [ADR 0011](adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md))
**Governing Decisions:** [ADR-001](decisions/ADR-001-modular-monolith.md) (Modular Monolith), [ADR 0001](adr/0001-validation-invocation-concurrency.md) (Validation Invocation Concurrency), [ADR 0002](adr/0002-artifactstore-cloud-mvp.md) (Cloud ArtifactStore Architecture, Deferred), [ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01` P0 Local Rollup), [ADR 0004](adr/0004-hd02-continuous-swarm-execution.md) (`HD-02` Continuous Swarm Execution & Stdlib Plugins), [ADR 0005](adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03` P0 MVP Human Acceptance), [ADR 0006](adr/0006-p0-submission-defense-hardening-acceptance.md) (Defense Hardening & Code Freeze), [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md) (Deferred Windows GCS Lane), [ADR 0008](adr/0008-p0-documentation-freeze-exception-acceptance.md) (Demo Documentation Hardening), [ADR 0009](adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md) (Wave 1 `CORE-01` & Doc Reconciliation), [ADR 0010](adr/0010-p0-w1b-plg01-detection-101-acceptance.md) (`W1-B` `secondary-bbox-detector` `v1.0.1`), and [ADR 0011](adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md) (`W2-A` `CORE-02` Evaluation Artifact Sealing & `W2A-D5`)
**Distribution Notice:** Private unreleased development snapshot (`SECURITY HOLD ACTIVE` — no public distribution or external publication is authorized).

---

## 1. Executive Summary & Problem Statement

### 1.1 The Machine Learning Lifecycle Problem in Applied Computer Vision

Applied machine learning (ML) and computer vision (CV) systems frequently suffer from architectural erosion, non-reproducible audit trails, and tight domain coupling. Three recurring failure modes motivate this project:

1. **State and Provenance Fragmentation:** Data scripts, training jobs, evaluation notebooks, and human sign-off trackers frequently run without durable linkage. Datasets mutate in place, artifacts lack SHA-256 integrity digests, and approval decisions cannot be traced back to the exact dataset version, plugin code release, evaluation metrics, quality gate policy, and reviewer identity.
2. **Domain-Coupled Core Frameworks:** Monolithic pipelines often embed image decoders, spatial transforms, bounding-box geometry, and domain-specific metric thresholds directly inside orchestration logic and database tables. Extending such a system from image classification to 2D object detection forces invasive Core edits and schema migrations.
3. **Transaction and Concurrency Hazards:** Holding open relational database transactions or row locks across long-running ML training or filesystem I/O exhausts connection pools and risks deadlocks. Conversely, omitting transactional guards across state transitions allows phantom model versions, duplicate review decisions, or unverified models to bypass quality gates.

### 1.2 System Mission & The Scope Invariant

The `ai-lifecycle-framework` delivers a **Domain-Extensible AI Lifecycle Management Framework** implemented in Python 3.12 with FastAPI, SQLAlchemy 2.0, PostgreSQL 17, Alembic, and Pydantic v2. It governs the full P0 lifecycle: dataset registration, immutable integer versioning, domain validation, optional preprocessing, model training and registration, evaluation and deterministic quality gating, human-in-the-loop review, append-only audit logging, and 15-field lifecycle provenance reconstruction.

Every execution is governed by one foundational P0 scope invariant ([System Requirements](requirements.md) `BR-009`, `FR-031`, `FR-033`):

> **One Workflow = One End-to-End Lifecycle Attempt**
> A `Workflow` entity pins an exact source `DatasetVersion`, evaluation `DatasetVersion`, `PluginRegistration`, `QualityGatePolicy`, and `LifecycleConfig` before entering `IN_PROGRESS`. It represents strictly *one* lifecycle attempt and is never reused or reopened. Once a `Workflow` enters a terminal state (`VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED`, or `FAILED`), it remains immutable. Any subsequent attempt with updated datasets, configuration, plugins, or policies requires creating a new `Workflow` instance, keeping lineage acyclic and historical evidence intact.

---

## 2. Architectural Design & Boundaries

### 2.1 Modular Monolith Rationale

Per [ADR-001](decisions/ADR-001-modular-monolith.md), the framework is built as a **Modular Monolith** rather than distributed microservices:

- **Direct In-Process Composition:** Both presentation entrypoints — the FastAPI REST API (`26` routes in `src/ai_lifecycle/api/`) and the pure standard-library `argparse` CLI (`6` commands in `src/ai_lifecycle/cli/`) — invoke Core services and `WorkflowOrchestrator` directly in-process without inter-service network serialization or distributed 2PC coordination.
- **Logical Encapsulation Enforced Statically:** Seven Core modules maintain strict persistence ownership, communicating through typed frozen Pydantic DTOs and public `*CommandService`/`*QueryService` interfaces. Five static AST test suites (`tests/architecture/`, `23` tests) guard dependency directions continuously.
- **Single ACID Relational Store:** One PostgreSQL 17 database (`16` tables across `9` linear Alembic revisions) enforces foreign keys (`ON DELETE RESTRICT`), uniqueness invariants, and pessimistic row-level locks (`SELECT ... FOR UPDATE`).

```mermaid
flowchart TD
    CLI["Argparse CLI (python -m ai_lifecycle.cli, 6 commands)"] --> CoreEntry["WorkflowOrchestrator & Core Services"]
    API["FastAPI REST API (src/ai_lifecycle/api/, 26 routes)"] --> CoreEntry

    subgraph Core["Core Framework (src/ai_lifecycle/)"]
        CoreEntry --> WorkflowMod["workflow (Orchestrator, 5 Coordinators, State, Stage)"]
        CoreEntry --> DatasetMod["dataset (Datasets, Versions, Preprocessing Metadata)"]
        CoreEntry --> PluginMgmt["plugin_management (Registry, Loader, SHA-256 Hasher)"]
        CoreEntry --> ModelLife["model_lifecycle (TrainingRun, ModelVersion)"]
        CoreEntry --> EvalMod["evaluation (EvaluationRun, Result, QualityGatePolicy & Evaluator)"]
        CoreEntry --> HumanRev["human_review (ReviewTask, ReviewDecision)"]
        CoreEntry --> AuditProv["audit_provenance (AuditEvent, 15-Field Provenance Views)"]

        WorkflowMod -.->|Staging & SHA-256 Sealing| LocalStore["LocalArtifactStore (ARTIFACT_ROOT, default var/artifacts)"]
        CoreEntry -.->|ACID Short Tx| PG["PostgreSQL 17 (16 Tables, 9 Alembic Revisions)"]
    end

    Contract["ai_lifecycle.domain_contract (Protocols & Frozen DTOs)"]
    PluginMgmt -->|Runtime Load & SHA-256 Verify| Contract

    subgraph Plugins["In-Process Domain Plugins (src/ai_lifecycle_plugins/)"]
        PrimaryCV["primary_cv v1.0.0 (PGM/PNG Softmax Classifier)"]
        SecV101["secondary_detection_v1_0_1 v1.0.1 (Active 2D BBox Detector)"]
        SecV100["secondary_detection v1.0.0 (Immutable Historical Release)"]
    end

    PrimaryCV -.->|Implements| Contract
    SecV101 -.->|Implements| Contract
    SecV100 -.->|Implements| Contract
```

### 2.2 Seven Core Modules & Table Ownership Matrix

The persistence schema consists of **16 PostgreSQL tables** partitioned strictly across **7 Core modules** matching [Architecture §15](architecture.md#15-data-ownership) and live SQLAlchemy models (`src/ai_lifecycle/*/models.py`). Supporting layers (`domain_contract`, `common`, `infrastructure`, `api`, `cli`) own zero lifecycle tables:

| Core Module | Owned PostgreSQL Tables (16 Total) | Public Services & Coordinators | Key Public DTOs & Contracts |
| :--- | :--- | :--- | :--- |
| **`dataset`** | `datasets`, `dataset_versions`, `preprocessing_operations`, `prepared_data_artifacts` *(4)* | `DatasetCommandService`, `DatasetQueryService` | `RegisterDatasetCommand`, `CreateDatasetVersionCommand`, `DatasetSnapshot`, `DatasetVersionSnapshot`, `PreprocessingOperationSnapshot`, `PreparedDataArtifactSnapshot` |
| **`plugin_management`** | `plugin_registrations` *(1)* | `PluginRegistryCommandService`, `PluginRegistryQueryService`, `PluginResolver`, `LocalPythonPluginLoader`, `LocalPluginArtifactHasher`, `verify_capability_snapshot` | `RegisterPluginCommand`, `ResolvePluginCapabilityCommand`, `PluginRegistrationSnapshot`, `PluginCapabilityVerificationInput`, `ResolvedCapability` |
| **`workflow`** | `workflows`, `validation_results` *(2)* | `WorkflowCommandService`, `WorkflowQueryService`, `WorkflowOrchestrator`, `DomainValidationCoordinator`, `SourcePreprocessingCoordinator`, `ModelTrainingCoordinator`, `ModelEvaluationCoordinator`, `HumanReviewCoordinator` | `CreateWorkflowCommand`, `LifecycleConfig`, `WorkflowSnapshot`, `ValidationResultSnapshot`, `WorkflowFailureReason`, `WorkflowStageView`, `WorkflowDisplayStage`, `WorkflowOrchestrationOutcome` |
| **`model_lifecycle`** | `training_runs`, `model_versions` *(2)* | `ModelLifecycleCommandService`, `ModelLifecycleQueryService` | `CreateTrainingRunCommand`, `CompleteTrainingRunCommand`, `RegisterModelVersionCommand`, `TrainingRunSnapshot`, `ModelVersionSnapshot` |
| **`evaluation`** | `quality_gate_policies`, `evaluation_runs`, `evaluation_results`, `quality_gate_results` *(4)* | `QualityGatePolicyCommandService`, `QualityGatePolicyQueryService`, `EvaluationCommandService`, `EvaluationQueryService`, `QualityGateEvaluator` | `RegisterQualityGatePolicyCommand`, `QualityGatePolicySnapshot`, `EvaluationRunSnapshot`, `EvaluationResultSnapshot`, `QualityGateResultSnapshot`, `EvaluatedCondition` |
| **`human_review`** | `review_tasks`, `review_decisions` *(2)* | `HumanReviewCommandService`, `HumanReviewQueryService` | `CreateReviewTaskCommand`, `RecordReviewDecisionCommand`, `ReviewTaskSnapshot`, `ReviewDecisionSnapshot`, `ReviewTaskEvidenceView`, `ReviewCompletion` |
| **`audit_provenance`** | `audit_events` *(1)* | `AuditCommandService`, `AuditQueryService`, `ProvenanceQueryService` | `AuditEventType`, `RecordAuditEventCommand`, `AuditEventSnapshot`, `WorkflowProvenanceView`, `ModelProvenanceView`, `ReviewDecisionProvenanceView` |

### 2.3 Canonical Dependency Rules (`AR-01` through `AR-07`) & Enforcement

The framework adheres to the seven canonical dependency rules defined in [Architecture §14](architecture.md#14-dependency-rules):

| Rule | Canonical Invariant (`docs/architecture.md:1069-1114`) | Enforcement Mechanism in Live Codebase |
| :--- | :--- | :--- |
| **`AR-01`** | **Workflow Owns Orchestration:** Workflow owns lifecycle orchestration and state transitions, not domain-specific computation. | `WorkflowOrchestrator` & 5 coordinators in `src/ai_lifecycle/workflow/`; static AST check `test_dataset_does_not_depend_on_workflow` (`tests/architecture/test_import_boundaries.py`). |
| **`AR-02`** | **Core Depends on Domain Contract:** Core modules depend on `ai_lifecycle.domain_contract`, never concrete plugin implementations. | Static AST checks `test_core_never_imports_plugins`, `test_core_does_not_import_concrete_plugins`, and `test_plugins_import_only_stdlib_and_domain_contract` (`tests/architecture/test_p0_full_boundaries.py`, `test_import_boundaries.py`). |
| **`AR-03`** | **Domain Policy Remains Domain-Specific:** Policies, metrics, thresholds, and domain-varying behavior are not hard-coded into generic Core lifecycle logic. | Static AST check `test_core_has_zero_domain_or_concrete_plugin_branching` (`tests/architecture/test_p0_full_boundaries.py`, excluding `cli/seed.py` demo fixture setup); declarative `QualityGatePolicy` evaluated generically by `QualityGateEvaluator`. |
| **`AR-04`** | **Explicit Module Interaction:** Core modules interact through public interfaces and never directly manipulate another module's internal persistence. | Static AST checks across all 5 suites (`tests/architecture/test_p0_full_boundaries.py`, `test_import_boundaries.py`, `test_preprocessing_boundaries.py`, `test_training_evaluation_boundaries.py`, `test_review_provenance_boundaries.py`) forbidding cross-module `.models`/`.repository` imports and forbidding `.models`/`.repository` imports in `api/` and `cli/`. *Transparency disclosure:* three FastAPI list handlers (`datasets.py:60`, `plugins.py:72`, `quality_gate_policies.py:102`) currently issue thin raw `session.execute(text("SELECT id FROM ..."))` ID listings before hydrating each snapshot through the module's public `*QueryService` (deferred for dedicated API service-listing refactoring in post-P0 work). |
| **`AR-05`** | **Plugin Boundary (Static Plugin Import Isolation — Logical Boundary):** Domain Plugins interact with Core exclusively through `ai_lifecycle.domain_contract` and never access Core persistence or workflow state. | Static AST checks `test_plugins_import_only_stdlib_and_domain_contract` and `test_plugins_do_not_import_core_internals`. Per [Architecture §13.4](architecture.md#134-core-protection), this modular monolith separation is a **logical module boundary**, not an OS process-level security sandbox. |
| **`AR-06`** | **Historical Lifecycle Integrity:** Lifecycle artifacts and records participating in provenance are versioned or immutable to preserve reproducibility. | Unique version constraints, `ON DELETE RESTRICT` foreign keys across all 16 tables, immutable plugin releases (`1.0.0` preserved beside `1.0.1`), append-only `LocalArtifactStore` (`ArtifactCollisionError`), and terminal `WorkflowState` immutability verified by unit, integration, and migration preservation suites. |
| **`AR-07`** | **Plugin Registry:** Concrete Domain Plugin implementations are registered, validated, and resolved via Plugin Management rather than hard-coded into Core. | `PluginRegistryCommandService`, `PluginResolver`, `LocalPythonPluginLoader`, `LocalPluginArtifactHasher`, and `verify_capability_snapshot` verified by contract, unit, and integration tests. |

### 2.4 Gateway Authentication Offloading and Domain RBAC

With **Gateway Authentication Offloading**, a trusted gateway authenticates the caller against an identity provider, strips and replaces any caller-supplied actor headers, and forwards the verified identity and roles via `X-Actor-Id` (UUID) and `X-Actor-Roles` (comma-separated case-sensitive `Role` enum values). In deployment, the FastAPI service must be reachable only behind that trusted gateway; gateway and identity-provider integration are deployment prerequisites outside P0 scope.

The FastAPI actor dependency ([dependencies.py](../src/ai_lifecycle/api/dependencies.py)) parses `X-Actor-Id` and `X-Actor-Roles` into an immutable `ActorContext`, returning HTTP `422 Unprocessable Entity` when required headers are absent or syntactically invalid. **Scope disclosure:** at the P0 FastAPI layer, only the **10 mutating `POST` routes** declare `Depends(get_current_actor)`; all **16 read-only `GET` routes** (`15` business `GET` routes — `/datasets`, `/dataset-versions/{id}`, `/plugins`, `/quality-gate-policies`, `/workflows/{id}`, `/workflows/{id}/stage`, `/review-tasks`, and `/provenance/*` — relying on the external gateway for read access control, plus the `GET /health` liveness probe) do not require actor headers inside FastAPI. The loopback demo supplies test headers directly.

**Domain RBAC** is enforced inside Core services and coordinators ([Architecture §23](architecture.md#23-authorization-boundary), [Module Interface Design §§100–101](module-interface-design.md#100-authorization-location)):

- **`ML_ENGINEER`:** Registers datasets and immutable dataset versions; creates, starts, and executes authorized lifecycle workflows (with initiating-owner checks `workflow.initiated_by == actor.actor_id` enforced on workflow start, validation, preprocessing, training, evaluation, quality gate, and review-task creation).
- **`REVIEWER`:** Submits authoritative human review decisions (`APPROVE` or `REJECT`) on `PENDING` review tasks (with `reviewer_id == actor.actor_id` enforcement).
- **`ADMIN`:** Registers, enables, and disables domain plugins, and registers declarative quality gate policies.

A single actor may hold multiple roles (`frozenset[Role]`), and P0 does not enforce segregation-of-duties between `ML_ENGINEER` and `REVIEWER`. Core role denials (`AuthorizationError`) and workflow ownership denials (`WorkflowOwnershipError`) map centrally to HTTP `403 Forbidden` ([error_handlers.py](../src/ai_lifecycle/api/error_handlers.py)).

---

## 3. Capability-Oriented Domain Contract & In-Process Plugin Runtime

### 3.1 Six Standard `@runtime_checkable` Protocol Interfaces

Domain-specific computation is isolated behind `DomainPlugin` plus five capability protocols defined in `src/ai_lifecycle/domain_contract/capabilities.py` and immutable Pydantic v2 DTOs (`ConfigDict(frozen=True)`) in `src/ai_lifecycle/domain_contract/schemas.py`:

1. **`DomainPlugin`:** Exposes read-only `@property def metadata(self) -> PluginMetadata` declaring `plugin_id`, `name`, `version`, `domain_type`, and `capabilities: frozenset[PluginCapability]`.
2. **`ValidationCapability`:** `validate(self, input: ValidationInput) -> ValidationOutput` returns structured `valid: bool`, `violations: tuple[str, ...]`, `warnings: tuple[str, ...]`, `summary: str`, and `output_metadata: dict[str, Any]` without raising technical exceptions for expected data defects.
3. **`PreprocessingCapability`:** `preprocess(self, input: PreprocessingInput) -> PreprocessingOutput` transforms `source_data_ref` into a Core-assigned staging target (`execution_context["output_target"]`) and returns `prepared_data_ref: ArtifactDescriptor`, `preprocessing_summary`, `applied_config`, and `output_metadata`.
4. **`TrainingCapability`:** `train(self, input: TrainingInput) -> TrainingOutput` consumes exactly one of `dataset_ref` or `prepared_data_ref`, writes model weights to `run_context["output_target"]`, and returns `produced_model_artifact: ArtifactDescriptor`, `training_summary`, `training_metrics`, and `output_metadata`.
5. **`EvaluationCapability`:** `evaluate(self, input: EvaluationInput) -> EvaluationOutput` evaluates `model_ref` against `evaluation_data_ref`, optionally staging evaluation artifacts inside Core's confined `evaluation_context["staging_dir"]`, and returns `metrics: dict[str, float]`, `summary`, `artifacts: tuple[ArtifactDescriptor, ...]`, and `output_metadata`.
6. **`QualityGatePolicyProvider`:** `get_policy(self) -> QualityGatePolicySpec` supplies declarative conditions (`metric`, `ComparisonOperator`, `threshold`) combined strictly under `CombinationRule.ALL`.

```python
# Exact Protocol Signatures (src/ai_lifecycle/domain_contract/capabilities.py)
@runtime_checkable
class DomainPlugin(Protocol):
    @property
    def metadata(self) -> PluginMetadata: ...

@runtime_checkable
class ValidationCapability(Protocol):
    def validate(self, input: ValidationInput) -> ValidationOutput: ...

@runtime_checkable
class PreprocessingCapability(Protocol):
    def preprocess(self, input: PreprocessingInput) -> PreprocessingOutput: ...

@runtime_checkable
class TrainingCapability(Protocol):
    def train(self, input: TrainingInput) -> TrainingOutput: ...

@runtime_checkable
class EvaluationCapability(Protocol):
    def evaluate(self, input: EvaluationInput) -> EvaluationOutput: ...

@runtime_checkable
class QualityGatePolicyProvider(Protocol):
    def get_policy(self) -> QualityGatePolicySpec: ...
```

### 3.2 Dynamic Plugin Loading & SHA-256 Package Integrity

Plugin discovery, integrity hashing, and registration live under `src/ai_lifecycle/plugin_management/`:

- **Namespace-Restricted Loader (`loader.py`):** `LocalPythonPluginLoader` accepts strictly `python://module:attribute` references under the `ai_lifecycle_plugins` namespace, validating Python identifier syntax before importing via `importlib.import_module`.
- **Deterministic Package Hashing (`artifact_integrity.py`):** `LocalPluginArtifactHasher` resolves the package directory (or module file) via `importlib.util.find_spec` and calls `compute_path_sha256()`, hashing **every non-`.pyc` regular file outside `__pycache__`** in sorted POSIX-path order with format prefix `b"ai-lifecycle-plugin-artifact-v1\x00"` plus big-endian 8-byte path and content length framing, producing `sha256:<64-hex>`.
- **Registration & Status Lifecycle (`models.py`, `service.py`):** `PluginRegistryCommandService.register_plugin()` validates declared capabilities via `PluginRegistrationValidator`, enforces uniqueness on `(plugin_id, version)`, and persists `validation_status` (`PluginValidationStatus`: `VALID`, `INVALID`) and operational `status` (`PluginStatus`: `ACTIVE`, `DISABLED`, `INVALID`). Only registrations that are both `status == ACTIVE` and `validation_status == VALID` are eligible for workflow execution.

### 3.3 Session-Free Capability Verification

To guarantee that zero SQLAlchemy sessions or row locks are held during plugin loading and filesystem SHA-256 verification, `verify_capability_snapshot(command: PluginCapabilityVerificationInput)` (`src/ai_lifecycle/plugin_management/resolver.py:108-143`) accepts **no database `Session`**. Stage coordinators read and pin the `PluginRegistrationSnapshot` during `Tx1`, commit `Tx1`, and then invoke `verify_capability_snapshot()` completely detached from PostgreSQL to re-hash the package on disk, validate the protocol handle, and return a `ResolvedCapability` before admitting the run in `Tx2`.

---

## 4. Coarse-Grained Workflow State Machine & Short-Transaction Concurrency

### 4.1 The 8-State Lifecycle Machine & Exact 8 Transitions

`WorkflowState` and `_ALLOWED_TRANSITIONS` (`src/ai_lifecycle/workflow/state.py:5-41`, matching [Workflow State Model §§5, 23](workflow-state-model.md)) define **8 states** (3 active + 5 terminal) and **8 allowed transitions**:

```mermaid
stateDiagram-v2
    [*] --> CREATED: Create Workflow
    CREATED --> IN_PROGRESS: Pre-Execution Checks Pass & Context Pinned
    CREATED --> FAILED: Pre-Execution Check Failed

    IN_PROGRESS --> VALIDATION_FAILED: ValidationResult.valid == false
    IN_PROGRESS --> GATE_FAILED: QualityGateResult.decision == FAIL
    IN_PROGRESS --> WAITING_FOR_REVIEW: QualityGate PASS & PENDING ReviewTask Created
    IN_PROGRESS --> FAILED: Technical Failure (Validation/Prep/Train/Reg/Eval/Gate/Task)

    WAITING_FOR_REVIEW --> APPROVED: Human Reviewer APPROVE Decision Committed
    WAITING_FOR_REVIEW --> REJECTED: Human Reviewer REJECT Decision Committed

    VALIDATION_FAILED --> [*]
    GATE_FAILED --> [*]
    APPROVED --> [*]
    REJECTED --> [*]
    FAILED --> [*]
```

Every terminal state (`VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED`, `FAILED`) has zero outgoing transitions (`InvalidWorkflowTransitionError`). Critically, **`WAITING_FOR_REVIEW -> FAILED` is structurally forbidden**: `_ALLOWED_TRANSITIONS[WAITING_FOR_REVIEW]` permits strictly `{APPROVED, REJECTED}`. If persisting a human review decision fails technically, the database transaction rolls back so `ReviewTask` remains `PENDING` and `Workflow` remains `WAITING_FOR_REVIEW`, permitting a safe retry.

### 4.2 Derived Display Stages vs Coarse-Grained States

To expose fine-grained progress to operators without maintaining a second persisted state machine, `src/ai_lifecycle/workflow/stage_projection.py` defines the pure, side-effect-free projection function `derive_stage_from_workflow_snapshots()` returning a `WorkflowDisplayStage` wrapped in the frozen `WorkflowStageView(workflow_id, state, display_stage)` DTO (served via `WorkflowQueryService.derive_current_stage()` and `GET /workflows/{id}/stage`):

| `WorkflowDisplayStage` (9 Values) | Underlying `WorkflowState` | Exact Snapshot Derivation Rule (`stage_projection.py:98-144`) |
| :--- | :--- | :--- |
| `PRE_EXECUTION` | `CREATED` | Workflow created; execution not yet started. |
| `VALIDATING` | `IN_PROGRESS` | `validation_result is None`. |
| `PREPROCESSING` | `IN_PROGRESS` | `validation_result` present, `training_run is None`, and either a `preprocessing_operation` exists without `prepared_data_artifact` (status != `SUCCEEDED`) or `lifecycle_config.preprocessing_enabled is True`. |
| `TRAINING` | `IN_PROGRESS` | `validation_result` present and either (a) `training_run is None` with preprocessing disabled or `SUCCEEDED`/`prepared_data_artifact` present, or (b) `training_run` present with `model_version is None` and `training_run.status != "SUCCEEDED"`. |
| `MODEL_REGISTRATION` | `IN_PROGRESS` | `training_run` has `status == "SUCCEEDED"` and `model_version is None`. |
| `EVALUATING` | `IN_PROGRESS` | `model_version` present and either `evaluation_run is None` or `evaluation_result is None`. |
| `QUALITY_GATE` | `IN_PROGRESS` | `evaluation_result` present (Workflow still `IN_PROGRESS` awaiting gate completion or review task creation). |
| `WAITING_FOR_REVIEW` | `WAITING_FOR_REVIEW` | Quality gate passed and `PENDING` `ReviewTask` committed. |
| `TERMINAL` | Any state in `TERMINAL_STATES` | `VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED`, or `FAILED`. |

### 4.3 Negative Business Outcomes vs Technical Failures

The framework enforces a strict operational boundary between expected domain outcomes and system/contract failures:

- **Negative Business Outcomes (`VALIDATION_FAILED`, `GATE_FAILED`, `REJECTED`):** Expected domain verdicts persisted with complete evidence (`ValidationResult(valid=False, violations=...)`, `QualityGateResult(decision=FAIL, evaluated_conditions=...)`, or `ReviewDecision(decision=REJECT)`), `failure_reason = None`, and zero fabricated downstream records. Both `POST /workflows/{id}/run` and `POST /review-tasks/{id}/decisions` return **HTTP `200 OK`** with structured outcome DTOs.
- **Technical Failures (`FAILED`):** Persisted with a validated `WorkflowFailureReason(code, stage, message, required_capability)` (`src/ai_lifecycle/workflow/schemas.py:150-208`) whose stage and sanitized failure-code enum must strictly agree (`PreExecutionFailureCode`, `ValidationFailureCode` such as `VALIDATION_EXECUTION_FAILED`, `PreprocessingFailureCode` such as `PREPROCESSING_EXECUTION_FAILED`, `TrainingFailureCode` such as `TRAINING_EXECUTION_FAILED`, `ModelRegistrationFailureCode`, `EvaluationFailureCode` such as `EVALUATION_EXECUTION_FAILED` / `EVALUATION_ARTIFACT_INVALID`, `QualityGateFailureCode`, or `ReviewTaskFailureCode.CREATION_FAILED`).
- **HTTP Error Contract (`api/routers/workflows.py:104-119`, `api/error_handlers.py`):** Orchestrated lifecycle outcomes returned by `WorkflowOrchestrator.run_until_review_or_terminal()` — including `WAITING_FOR_REVIEW`, `VALIDATION_FAILED`, `GATE_FAILED`, and recorded technical `FAILED` states — return **HTTP `200 OK`** with `WorkflowOrchestrationOutcome(workflow_id, final_state, stage_reached, error_info)`. Centralized FastAPI exception handlers map authorization/ownership errors to `403`, `*NotFoundError` to `404`, state/conflict/uniqueness errors to `409`, validation/header errors to `422`, and unhandled infrastructure exceptions (e.g., database outages) to `500`.

### 4.4 Short `Tx1`–`Tx4` Transactions, Lock Ordering & Zero-Lock I/O

Every stage coordinator splits database writes into short independent transactions and releases all SQLAlchemy sessions and PostgreSQL row locks before invoking any plugin capability or filesystem sealing operation (bounded in-process overlap guards reject concurrent runs for the same workflow):

- **`DomainValidationCoordinator` (`Tx1`–`Tx2`):** Lock `Workflow` and pin inputs (`Tx1`) -> detached `validate()` -> lock `Workflow` and persist `ValidationResult` + transition if rejected/failed (`Tx2`).
- **`SourcePreprocessingCoordinator` (`Tx1`–`Tx3`):** Create `PreprocessingOperation(CREATED)` (`Tx1`) -> detached staging + snapshot verify -> mark `RUNNING` (`Tx2`) -> detached `preprocess()` + `publish_prepared_artifact()` -> mark `SUCCEEDED` + persist `PreparedDataArtifact` (`Tx3`).
- **`ModelTrainingCoordinator` (`Tx1`–`Tx4`):** Shown in the sequence diagram below.
- **`ModelEvaluationCoordinator` (`Tx1`–`Tx4`):** Create `EvaluationRun(CREATED)` (`Tx1`) -> detached model/input verification + W2-A confined `allocate_evaluation_staging()` + `verify_capability_snapshot()` -> lock `Workflow` before `EvaluationRun` and mark `RUNNING` (`Tx2`) -> detached `evaluate()` + W2-A three-phase `publish_evaluation_artifacts()` -> lock `Workflow` before `EvaluationRun` and persist `EvaluationResult` + mark `SUCCEEDED` (`Tx3`) -> lock `Workflow` and run deterministic `QualityGateEvaluator` + persist `QualityGateResult` / `GATE_FAILED` (`Tx4`).
- **`HumanReviewCoordinator`:** `create_review_task_after_pass()` locks `Workflow` (`Tx1`), verifies role, ownership, `IN_PROGRESS`, `SUCCEEDED` `EvaluationRun`, `EvaluationResult`, `QualityGateResult(decision=PASS)`, and zero existing `ReviewTask` **before** arming `prereqs_verified = True` (Wave 1 `CORE-01` hardening), then atomically inserts `ReviewTask(PENDING)`, transitions `Workflow -> WAITING_FOR_REVIEW`, and records `REVIEW_TASK_CREATED`. Only failures during task creation after `prereqs_verified = True` enter recovery `Tx2` (`_record_task_creation_failure`), which re-verifies ownership and `PASS` gate before recording `FAILED` (`REVIEW_TASK_CREATION_FAILED`). `submit_review_decision()` executes in one atomic transaction locking `Workflow` before `ReviewTask`.

```mermaid
sequenceDiagram
    participant Coord as ModelTrainingCoordinator
    participant DB as PostgreSQL
    participant Store as LocalArtifactStore
    participant Plugin as TrainingCapability

    Note over Coord, DB: Tx1 (Short Tx - Lock Workflow First)
    Coord->>DB: SELECT ... FROM workflows WHERE id = :wf FOR UPDATE
    Coord->>DB: Verify IN_PROGRESS, ValidationResult, optional PreparedDataArtifact
    Coord->>DB: INSERT INTO training_runs (status = 'CREATED')
    Coord->>DB: COMMIT (Session Closed - 0 Locks Held)

    Note over Coord, Store: Detached Preparation (0 DB Sessions / Locks)
    Coord->>Store: allocate_training_staging() -> staging/{wf}/{run}/{cid}/model.bin
    Coord->>Store: verify input artifact & session-free verify_capability_snapshot()

    Note over Coord, DB: Tx2 (Short Tx - Admission)
    Coord->>DB: SELECT ... FROM workflows FOR UPDATE, then training_runs FOR UPDATE
    Coord->>DB: Re-verify pinned context; UPDATE training_runs SET status = 'RUNNING'
    Coord->>DB: COMMIT (Session Closed - 0 Locks Held)

    Note over Coord, Plugin: Detached ML Training (0 DB Sessions / Locks)
    Coord->>Plugin: train(TrainingInput) -> TrainingOutput (writes staged model.bin)

    Note over Coord, DB: Tx3 (Short Tx - Training Completion)
    Coord->>DB: SELECT ... FROM workflows FOR UPDATE, then training_runs FOR UPDATE
    Coord->>DB: UPDATE training_runs SET status = 'SUCCEEDED' (or FAILED + Workflow FAILED)
    Coord->>DB: COMMIT (Session Closed - 0 Locks Held)

    Note over Coord, Store: Detached Model Sealing (0 DB Sessions / Locks)
    Coord->>Store: put(staged_path, "models/{wf}/{run}/{pub}/model.bin")
    Store->>Store: .seal.{hex}.bin -> os.fsync -> atomic publish -> full-file SHA-256 readback

    Note over Coord, DB: Tx4 (Short Tx - Model Registration)
    Coord->>DB: SELECT ... FROM workflows FOR UPDATE, then training_runs FOR UPDATE
    Coord->>DB: INSERT INTO model_versions (ref='local://models/...', hash='sha256:...')
    Coord->>DB: COMMIT (Tx4 Closed)
```

- **Strict Lock Ordering:** Every multi-row transaction acquires `SELECT ... FOR UPDATE` on `workflows` **before** locking any child row (`preprocessing_operations`, `training_runs`, `evaluation_runs`, or `review_tasks`), eliminating lock-inversion deadlocks.

---

## 5. Artifact Integrity & Persistence Model

### 5.1 Relational Persistence (16 Tables, 9 Linear Alembic Revisions, 0 Triggers)

The schema evolves linearly across **9 Alembic revisions** (`migrations/versions/`) with **zero PostgreSQL triggers**:

| # | Revision ID | Down Revision | Tables Created (16 Total) |
| :-: | :--- | :--- | :--- |
| 1 | `2c8c464e7661` | `None` | *(baseline revision)* |
| 2 | `f633438c4c6e` | `2c8c464e7661` | `datasets`, `dataset_versions` |
| 3 | `41ca12d774db` | `f633438c4c6e` | `plugin_registrations` |
| 4 | `8bd742c93e10` | `41ca12d774db` | `quality_gate_policies` |
| 5 | `ca6f9e2b3104` | `8bd742c93e10` | `workflows` |
| 6 | `e72a9c418b06` | `ca6f9e2b3104` | `validation_results` |
| 7 | `b62f4e9a730c` | `e72a9c418b06` | `preprocessing_operations`, `prepared_data_artifacts` |
| 8 | `c41d8f20a91b` | `b62f4e9a730c` | `training_runs`, `model_versions`, `evaluation_runs`, `evaluation_results`, `quality_gate_results` |
| 9 | `d83e5a17c402` | `c41d8f20a91b` | `review_tasks`, `review_decisions`, `audit_events` |

Database-level constraints vs service/Pydantic invariants (`LDM-01`..`LDM-48`) are cleanly separated:

- **Enforced by PostgreSQL DDL:** `UUID` primary keys; `NOT NULL` columns; `ForeignKey(..., ondelete="RESTRICT")` across every lifecycle foreign key (preventing cascading deletion of provenance records); SQLAlchemy non-native `Enum(..., create_constraint=True)` check constraints; `dataset_versions.version` typed as **`Integer`** (`1, 2, 3, ...`) with `UNIQUE(dataset_id, version)`; unique release/policy identities (`UNIQUE(plugin_id, version)`, `UNIQUE(policy_key, version)`); and 1-to-1 per-workflow/parent uniqueness constraints (`UNIQUE(workflow_id)` on `validation_results`, `preprocessing_operations`, `training_runs`, `evaluation_runs`; `UNIQUE(preprocessing_operation_id)` on `prepared_data_artifacts`; `UNIQUE(training_run_id)` on `model_versions`; `UNIQUE(evaluation_run_id)` on `evaluation_results`; `UNIQUE(evaluation_result_id)` on `quality_gate_results`; `UNIQUE(quality_gate_result_id)` on `review_tasks`; `UNIQUE(review_task_id)` on `review_decisions`).
- **Enforced by Core Services & Frozen Pydantic Contracts:** Monotonic `DatasetVersion` integer allocation and immutability (no update command exposed); `SUCCEEDED`-only `TrainingRun` eligibility for `ModelVersion` registration (`ModelLifecycleCommandService.register_model_version`); logical URI spelling (`local://models/<wf>/<run>/<pub>/model.bin` in `model_artifact_ref`) and canonical `sha256:<64-hex>` digest validation (`model_artifact_hash`); `PASS`-only `QualityGateResult` eligibility for `ReviewTask` creation; and exact workflow/parent provenance cross-checks.

### 5.2 `LocalArtifactStore` & The Staging-to-Sealing Pipeline

Under [ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md), `LocalArtifactStore` (`src/ai_lifecycle/infrastructure/local_artifact_store.py`) implements the `ArtifactStore` Protocol (`put`, `get`, `exists`, `verify`) rooted under `ARTIFACT_ROOT` (default `var/artifacts`, configured in `src/ai_lifecycle/infrastructure/config.py:17`):

1. **Logical-Key Addressing & Confinement (module-level `ALLOWED_AREAS`):** Published artifacts use logical `local://<area>/...` URIs across five allowed areas (`datasets`, `prepared`, `models`, `evaluations`, `plugins`). Logical keys reject non-ASCII characters, `..` traversal, Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`), `.seal.*` prefixes, and `.part` suffixes.
2. **Stage-Specific Staging & Publication Layouts:**
   - **Preprocessing:** `allocate_preprocessing_staging()` allocates `staging/<workflow_id>/<operation_id>/<candidate_id>/output.bin`; `publish_prepared_artifact()` seals to `local://prepared/<workflow_id>/<operation_id>/<publication_id>/artifact.bin`.
   - **Training:** `ModelTrainingCoordinator.allocate_training_staging()` allocates `staging/<workflow_id>/<training_run_id>/<candidate_id>/model.bin`; `LocalArtifactStore.put()` seals to `local://models/<workflow_id>/<training_run_id>/<publication_id>/model.bin`.
   - **Evaluation (`W2-A` / `CORE-02`, accepted offline & locally recorded at `8bc5c2c` under [ADR 0011](adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md)):** `allocate_evaluation_staging()` allocates an exclusive `0o700` `staging/<workflow_id>/<evaluation_run_id>/<candidate_id>/` directory with pre-write and post-write direct `os.lstat()` symlink/NTFS junction checks (`stat.S_ISLNK` + `st_reparse_tag`). `publish_evaluation_artifacts()` enforces **strict staging-only ingestion** (unconditionally rejecting `fake://` and direct `local://evaluations/...` references with `ArtifactReferenceError` -> `EvaluationFailureCode.ARTIFACT_INVALID`) across three phases: Phase 0 read-only verification (`_verify_existing_root` / `_resolve_existing_confined_path`, zero `mkdir`), Phase 1 single-pass streaming into exclusive `0o700` `evaluations/<wf>/<run>/<pub_id>/.seal.<uuid4().hex>.bin` with exact-bytes SHA-256 verification before any destination publication, and Phase 2 atomic publication to `local://evaluations/<wf>/<run>/<pub_id>/<leaf>` with immediate ownership tracking (`owned_pub_dirs`, `owned_seal_files`, `published_entries`) and owned-resource-only rollback.
3. **Exclusive `.seal.<hex>.bin` Write, Stability Checks & Durability:** Seal files are created inside **`final_path.parent`** (not under `staging/`) using `os.open(..., O_WRONLY | O_CREAT | O_EXCL | _O_BINARY, 0o600)`. Source file streaming inspects pre-open `os.lstat`, open `os.fstat`, and post-read `os.fstat`/`os.lstat` (`_stat_identity` tuple of mode, size, mtime_ns, ino, dev) to detect concurrent file mutation, then calls `os.fsync(seal_fd)` before closing.
4. **Fail-Closed Collision Handling & Full-File Readback Verification:** Destination publication uses `os.rename` on Windows and `os.link` + `os.unlink` + directory fsync (`_sync_directory` / W2-A `_sync_directory_required`) on POSIX (directory fsync is an explicit documented platform no-op on Windows where CRT `os.open(dir, O_RDONLY)` raises `PermissionError`). Existing destinations raise **`ArtifactCollisionError`** (strict no-overwrite; collisions are never silently unlinked). Immediately after publication, `_verify_published_file()` / `_verify_published_evaluation_file()` reopens the published file (`O_RDONLY | _O_BINARY | _O_NOFOLLOW`) and reads and SHA-256 hashes the **entire file** (`_read_and_hash_fd`) to verify byte length and digest equality.
5. **Explicit Host Trust Assumption (`W2A-D5`, accepted `2026-11-26`, [ADR 0011](adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md)):** Because Windows Python 3.12 lacks `os.O_NOFOLLOW` (`0`) and `dir_fd` handle-relative APIs, path-based local confinement assumes host OS permissions protect `ARTIFACT_ROOT` and Core-owned parent directories against external processes/users, while preserving the architectural reality that P0 domain plugins run **in-process** with Core ([Implementation Plan §16](implementation-plan.md#16-in-process-plugin-model)).

---

## 6. Domain Extensibility Validation: Empirical Proof

### 6.1 Real Standard-Library Computer Vision Plugins (Zero External ML Dependencies)

Per [ADR 0004](adr/0004-hd02-continuous-swarm-execution.md), the framework ships two distinct CV domain plugin families implemented purely with Python 3.12 standard-library modules (`collections.abc`, `dataclasses`, `hashlib`, `json`, `math`, `os`, `pathlib`, `struct`, `typing`, `zlib`) plus `ai_lifecycle.domain_contract` — **zero third-party ML/image wheels, zero network downloads, and zero `random` imports anywhere under `src/ai_lifecycle_plugins/`**:

1. **`PrimaryCVPlugin` (`primary-cv-classifier` `v1.0.0`, `src/ai_lifecycle_plugins/primary_cv/`):**
   - **Entrypoint & Integrity Hash:** `python://ai_lifecycle_plugins.primary_cv:plugin` (`sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b`), domain `computer_vision_classification`.
   - **Validation:** Verifies manifest JSON structure, non-empty `classes` list, sample labels against declared classes, image file presence, and binary PGM (`P5`) or 8-bit grayscale/RGB PNG decoding (returns `ValidationOutput(valid=False, violations=...)` on corrupt data without crashing).
   - **Preprocessing (`features.py`):** Converts RGB PNGs to BT.601 grayscale luminance, applies deterministic bilinear resize to `16x16`, normalizes pixel intensities to `[0.0, 1.0]`, and extracts a deterministic **`40`-element feature vector**: `16` spatial grid cell means (`4x4`) + `16` spatial grid cell variances (`4x4`) + `8` normalized Sobel-like gradient orientation histogram bins.
   - **Training (`classifier.py`):** Initializes class weights from per-class feature centroids and trains an **L2-regularized multinomial softmax linear classifier** via deterministic batch gradient descent (`epochs=50`, `learning_rate=0.1`, `l2_penalty=1e-3`), serializing a big-endian JSON header + packed `float64` weights/centroids binary artifact.
   - **Evaluation & Default Quality Gate (`plugin.py:503-540`):** Outputs `accuracy`, `precision`, `recall`, and `macro_f1`. Default `QualityGatePolicySpec` (`primary-cv-default-gate` `1.0.0`): **`accuracy >= 0.80` AND `macro_f1 >= 0.80`** (`CombinationRule.ALL`).

2. **`SecondaryDetectionPluginV101` (`secondary-bbox-detector` `v1.0.1`, active default, `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/`) & Immutable Historical `SecondaryDetectionPlugin` (`v1.0.0`, `src/ai_lifecycle_plugins/secondary_detection/`):**
   - **Active Default (`v1.0.1`, [ADR 0010](adr/0010-p0-w1b-plg01-detection-101-acceptance.md)):** `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` (`sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`), domain `object_detection_2d`. Removes synthetic fallback paths from `preprocess`/`train`/`evaluate` and uses strict fail-closed EAFP detector weights loading (`_load_detector_weights`).
   - **Historical Pinned Release (`v1.0.0`):** `python://ai_lifecycle_plugins.secondary_detection:plugin` (`sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`), preserved byte-for-byte for historical pinned workflows (`AR-06`).
   - **Validation:** Validates manifest readability, PGM/PNG image decoding, strict bounding-box geometry (`0 <= x_min < x_max <= img_w`, `0 <= y_min < y_max <= img_h`), and declared class labels.
   - **Preprocessing (`plugin.py:335-445`, `boxes.py:104-123`):** Resizes images to target canvas dimensions (default **`64x64`**) and scales bounding boxes proportionally to **resized pixel coordinates** via `scale_boxes(original_boxes, result.scale_x, result.scale_y)`, persisting a prepared JSON bundle (`secondary-detection-prepared-v1`).
   - **Training (`detector.py`):** Fits deterministic per-class foreground intensity/contrast `8x8` spatial templates and canonical box-size/aspect-ratio priors (`BBoxDetector`), serializing a JSON manifest + packed binary template weights file (`secondary-bbox-detector-v1`).
   - **Evaluation & Default Quality Gate (`plugin.py:538-628`):** Runs coarse sliding-window template scoring, greedy class-agnostic Non-Maximum Suppression (`nms_threshold=0.4`), and greedy per-class IoU matching (`iou_threshold=0.5`), reporting `mean_iou`, `precision`, `recall`, and `detection_f1`. Default `QualityGatePolicySpec` (`secondary-detection-default-gate` `1.0.1` / `1.0.0`): **`mean_iou >= 0.65` AND `detection_f1 >= 0.75`** (`CombinationRule.ALL`).

### 6.2 Empirical Proof: Zero Core Code Modification

Onboarding 2D bounding-box detection — and subsequently releasing version `1.0.1` alongside immutable `1.0.0` — empirically validates Core/Plugin decoupling:

- **`0` Lines of Core Lifecycle Logic Modified:** Neither `src/ai_lifecycle/workflow/`, `dataset/`, `model_lifecycle/`, `evaluation/`, `human_review/`, nor `audit_provenance/` required any domain branch or schema change to support 2D object detection or versioned plugin coexistence.
- **`0` Database Schema Migrations Added:** All 16 relational tables accommodated bounding-box datasets, prepared image/box bundles, template detector weights, and `mean_iou`/`detection_f1` gate policies with zero DDL changes.
- **Shared Parameterized Contract Suite:** `tests/contract/test_real_domain_plugins_contract.py` (`14` test cases) verifies all three registered real plugin entrypoints (`PRIMARY_CV_REF`, `SECONDARY_DETECTION_REF`, `SECONDARY_DETECTION_V1_0_1_REF`) through `LocalPythonPluginLoader` and the identical Domain Contract protocols.

| Dimension | `primary-cv-classifier` (`v1.0.0`) | `secondary-bbox-detector` (`v1.0.1` active / `v1.0.0` historical) |
| :--- | :--- | :--- |
| **Domain Type** | `computer_vision_classification` | `object_detection_2d` |
| **Image Formats** | Binary PGM (`P5`) & 8-bit Grayscale/RGB PNG | Binary PGM (`P5`) & 8-bit Grayscale/RGB PNG |
| **Preprocessing Output** | `40`-dim feature vector (16x16 resize, 4x4 grid mean/var + 8 Sobel bins) | Resized images + proportionally scaled pixel bounding boxes (default `64x64`) |
| **Model Algorithm** | L2-regularized multinomial softmax linear classifier (centroid-initialized BGD) | Foreground `8x8` contrast template + box-size/aspect priors (`BBoxDetector`) |
| **Evaluation Metrics** | `accuracy`, `precision`, `recall`, `macro_f1` | `mean_iou`, `precision`, `recall`, `detection_f1` |
| **Default Quality Gate (`ALL`)** | `accuracy >= 0.80` AND `macro_f1 >= 0.80` | `mean_iou >= 0.65` AND `detection_f1 >= 0.75` |
| **Stdlib `random` Imports** | `0` | `0` |
| **Core Code / Migrations Changed** | `0` lines / `0` revisions | `0` lines / `0` revisions |
| **Shared Contract Suite** | PASS (`REAL_PLUGIN_REFS` + fail-closed eval check) | PASS (`REAL_PLUGIN_REFS` for `1.0.0` & `1.0.1` + fail-closed eval check for `1.0.1`) |

---

## 7. Auditability & 15-Field Lifecycle Provenance Reconstruction

### 7.1 Complete 15-Field Provenance Structure vs Append-Only Audit Log

In `src/ai_lifecycle/audit_provenance/schemas.py:145-370` (matching [Architecture §11.3](architecture.md#113-provenance)), `WorkflowProvenanceView` assembles **15 frozen snapshot fields** spanning **14 distinct lifecycle entity types** (`DatasetVersion` fills both `source_dataset_version` and `evaluation_dataset_version`) and validates every foreign-key and provenance invariant inside `validate_dag_consistency()`.

Separately, `audit_events` (`src/ai_lifecycle/audit_provenance/models.py:15-60`) is an **append-only relational PostgreSQL table** (`id`, `event_type`, `actor_id`, `occurred_at`, `target_type`, `target_id`, `details`, `metadata`) recording `28` canonical `AuditEventType` events. It is **not** embedded inside `WorkflowProvenanceView` and does **not** use cryptographic hash-chaining (`prev_hash`/`event_hash` columns do not exist in P0); operators query it via `AuditQueryService` or `GET /provenance/audit-events`.

```mermaid
flowchart LR
    subgraph ProvenanceView["WorkflowProvenanceView (15 Frozen Fields / 14 Entity Types)"]
        WF["1. workflow (WorkflowSnapshot)"]
        SrcDS["2. source_dataset_version (DatasetVersionSnapshot)"]
        EvalDS["3. evaluation_dataset_version (DatasetVersionSnapshot)"]
        Plug["4. plugin_registration (PluginRegistrationSnapshot)"]
        Pol["5. quality_gate_policy (QualityGatePolicySnapshot)"]

        Val["6. validation_result (Optional)"]
        PrepOp["7. preprocessing_operation (Optional)"]
        PrepArt["8. prepared_data_artifact (Optional)"]
        TrainRun["9. training_run (Optional)"]
        ModelVer["10. model_version (Optional)"]
        EvalRun["11. evaluation_run (Optional)"]
        EvalRes["12. evaluation_result (Optional)"]
        QGRes["13. quality_gate_result (Optional)"]
        RevTask["14. review_task (Optional)"]
        RevDec["15. review_decision (Optional)"]

        WF --> SrcDS
        WF --> EvalDS
        WF --> Plug
        WF --> Pol
        WF --> Val
        WF --> PrepOp
        PrepOp --> PrepArt
        WF --> TrainRun
        SrcDS -.->|Source Input| TrainRun
        PrepArt -.->|Optional Prepared Input| TrainRun
        TrainRun --> ModelVer
        WF --> EvalRun
        ModelVer --> EvalRun
        EvalDS -.->|Eval Input| EvalRun
        EvalRun --> EvalRes
        EvalRes --> QGRes
        Pol -.->|Evaluated Policy| QGRes
        QGRes --> RevTask
        RevTask --> RevDec
    end

    subgraph AuditLog["Separate Append-Only Relational Audit Trail"]
        AuditEvt["audit_events (28 AuditEventType values, GET /provenance/audit-events)"]
    end

    WF -.->|target_id / lifecycle events| AuditEvt
```

### 7.2 Multi-Perspective Lineage Traversal & Audit Queries

`ProvenanceQueryService` (`src/ai_lifecycle/audit_provenance/provenance.py`) and `AuditQueryService` (`src/ai_lifecycle/audit_provenance/service.py`) expose four read endpoints under `/provenance` (and three CLI `--*-id` selectors on `python -m ai_lifecycle.cli provenance`):

1. **Workflow Perspective (`GET /provenance/workflows/{workflow_id}` -> `WorkflowProvenanceView`):** Reconstructs all 15 fields starting from a `Workflow` root (required: `workflow`, `source_dataset_version`, `evaluation_dataset_version`, `plugin_registration`, `quality_gate_policy`; optional downstream execution fields).
2. **Model Perspective (`GET /provenance/models/{model_version_id}` -> `ModelProvenanceView`):** Starts from a registered `ModelVersion`, resolving upstream `training_run`, `workflow`, pinned datasets/plugin/policy, optional validation/preprocessing evidence, and any downstream evaluation/gate/review evidence.
3. **Review Decision Perspective (`GET /provenance/review-decisions/{review_decision_id}` -> `ReviewDecisionProvenanceView`):** Starts from a persisted `ReviewDecision`, requiring the complete upstream chain (`review_task`, `quality_gate_result`, `quality_gate_policy`, `evaluation_result`, `evaluation_run`, `model_version`, `training_run`, `workflow`, datasets, plugin) plus optional validation/preprocessing records.
4. **Append-Only Audit Trail (`GET /provenance/audit-events` -> `list[AuditEventSnapshot]`):** Filters append-only audit records by `limit` (`1..1000`), `target_type`, `event_type`, and `actor_id`.

### 7.3 Non-Fabrication Invariant on Early Termination

When a workflow terminates early — for example at `VALIDATION_FAILED` on corrupted input images, `GATE_FAILED` on sub-threshold metrics, or `FAILED` on a technical error — `ProvenanceQueryService` populates strictly the entities that were committed in PostgreSQL and returns `None` for all unexecuted downstream slots. It never synthesizes placeholder `TrainingRun`, `ModelVersion`, `QualityGateResult`, or `ReviewTask` records.

---

## 8. Verification Evidence Matrix, Traceability, Honest Limitations & Future Work

### 8.1 5-Layer Verification Evidence Matrix (Exact Live Inventory `2026-11-26`)

All five layers required by [Implementation Plan §§71–73](implementation-plan.md#71-functional-completion) exist in `tests/` (`1,969` collected tests across `73` `test_*.py` files, verified via offline `pytest --collect-only` with `DATABASE_URL` unset):

| Layer / Gate | Target / Command | Live Collected Inventory | Latest Verified Execution Status & Scope |
| :--- | :--- | :--- | :--- |
| **Layer 1: Unit Tests** | `tests/unit/` (`47` files) | **`1,674`** total (`970` in `33` P0 product unit files + `704` in `14` governance, evidence-retention & deferred-cloud files) | **Offline PASS (`2026-11-26`, `W2-A r02`):** `969 passed, 1 skipped` across all `33` P0 product unit files (`-W error`; sole skip is pre-existing unprivileged Windows symlink creation at `test_local_artifact_store.py:288`). |
| **Layer 2: Contract Tests** | `tests/contract/` (`3` files) | **`23`** (`test_domain_plugin_contract.py`: `8`; `test_local_preprocessing_demo.py`: `1`; `test_real_domain_plugins_contract.py`: `14`) | **Offline PASS (`2026-11-26`):** `23 passed, 0 skipped` (`-W error`, run combined with `tests/architecture` = `46 passed`). |
| **Layer 3: Architecture AST Tests** | `tests/architecture/` (`5` files) | **`23`** (`test_import_boundaries.py`: `7`; `test_p0_full_boundaries.py`: `4`; `test_preprocessing_boundaries.py`: `2`; `test_review_provenance_boundaries.py`: `5`; `test_training_evaluation_boundaries.py`: `5`) | **Offline PASS (`2026-11-26`):** `23 passed, 0 skipped` (`-W error`). |
| **Layer 4: PostgreSQL Integration** | `tests/integration/` (`16` files) | **`232`** (`228` ordinary persistence/concurrency cases + `4` disposable-target migration tests) | **Historical Live-DB PASS (`2026-11-21`, [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md)):** `228/228` ordinary cases passed on authorized `localhost:55432/ai_lifecycle_m2_test`, plus clean `base -> d83e5a17c402` upgrade & historical row preservation on `ai_lifecycle_m2_migration_test` (`WP-05`). **Offline `SKIPPED`** for post-freeze offline waves (`Wave 1`, `W1-B`, `W2-A`) pending explicit DB target grant. |
| **Layer 5: End-to-End Scenarios** | `tests/e2e/` (`2` files) | **`17`** (`test_api_and_cli_e2e.py`: `3`; `test_p0_lifecycle_scenarios.py`: `14`, including Scenario 13 split eval & Scenario 14 secondary detection) | **Historical Live-DB PASS (`2026-11-21`, [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md)):** `17/17` passed. **Offline `SKIPPED`** for post-freeze offline waves pending explicit DB target grant. |
| **Static Lint, Format & Alembic Heads** | `ruff check`, `ruff format --check`, `alembic heads` | `224` `.py` files across `src` (`123`), `migrations` (`10`), `tests` (`80`), `scripts` (`11`) *(note: `src+migrations+tests` = `208` tracked + `5` untracked deferred/GCS files = `213`)* | **Offline PASS (`2026-11-26`):** `ruff check` `All checks passed!`, `ruff format --check` `224 files already formatted`, `alembic heads` single head `d83e5a17c402 (head)`. |
| **Strict Static Typing (`mypy`)** | `uv run --no-sync python -B -m mypy --no-incremental src migrations tests` | `208` tracked + `5` untracked deferred/GCS = `213` `.py` files on disk | **Offline PASS (`2026-11-26`, `W2-A r02`):** `Success: no issues found in 213 source files` (exit `0`; historical PASS `2026-11-21` [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md) & Wave 1 `2026-11-23`). Note on Windows host: direct `.venv/Scripts/mypy.exe` is blocked by Windows Application Control (`os error 4551`), whereas module invocation `python -B -m mypy --no-incremental src migrations tests` runs cleanly. |
| **Standard Runner (`scripts/verify.ps1`)** | `& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget ...` | `11` PASS checks (plus fail-fast tool prerequisites) | **Host Limitation Disclosed:** Windows PowerShell execution policy blocks direct launch of `scripts/verify.ps1` on this host, and whole-workspace `check_git_whitespace.py` hits the pre-existing `256 MiB` candidate budget; individual `python -B -m ...` commands and isolated scoped whitespace checks supply offline evidence (`ADR 0009`, `ADR 0010`, `ADR 0011`). |

### 8.2 P0 Requirement-to-Evidence Traceability Matrix

| Requirement / Decision | Governing Authority | Implementing Modules | Primary Verification Evidence |
| :--- | :--- | :--- | :--- |
| **`BR-009`, `FR-019`–`FR-021`, `FR-031`–`FR-033`** (8 states, 1 attempt/workflow, pinning, terminal immutability) | [requirements.md](requirements.md), [workflow-state-model.md](workflow-state-model.md) | `workflow/state.py`, `workflow/service.py`, `workflow/orchestrator.py`, `workflow/stage_projection.py` | `tests/unit/test_workflow_state.py` (`65`), `test_workflow_orchestrator_and_stage.py` (`35`), `test_preexecution_diagnostics.py` (`40`), `tests/integration/test_workflow_service.py` |
| **`FR-001`–`FR-003`, `FR-026`–`FR-030`, `BR-008`** (Datasets, integer versions, validation, optional preprocessing) | [requirements.md](requirements.md), [lifecycle-data-model.md](lifecycle-data-model.md) | `dataset/models.py`, `dataset/service.py`, `workflow/validation.py`, `workflow/preprocessing.py` | `tests/unit/test_validation_evidence.py`, `test_preprocessing_contracts.py` (`90`), `tests/integration/test_dataset_service.py`, `test_source_preprocessing.py` |
| **`FR-004`–`FR-010`, `BR-001`–`BR-002`, `BR-005`–`BR-006`** (Training, ModelVersion, Evaluation, deterministic Quality Gate) | [requirements.md](requirements.md), [ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md), [ADR 0011](adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md) | `model_lifecycle/*`, `evaluation/*`, `workflow/training.py`, `workflow/evaluation.py`, `infrastructure/local_artifact_store.py` | `tests/unit/test_model_training_coordinator.py`, `test_model_evaluation_coordinator.py` (`32`), `test_quality_gate_evaluator.py` (`24`), `test_local_artifact_store.py` (`39`), `tests/integration/test_model_lifecycle_and_training.py`, `test_evaluation_and_quality_gate.py` |
| **`FR-011`–`FR-015`, `BR-003`, `BR-007`, `BR-011`** (Human Review task, decision, retry safety, `CORE-01` hardening) | [requirements.md](requirements.md), [ADR 0009](adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md) | `human_review/*`, `workflow/review.py` | `tests/unit/test_human_review_contracts.py`, `test_human_review_coordinator.py` (`14`), `tests/integration/test_human_review.py` |
| **`FR-016`–`FR-018`, `NFR-001`–`NFR-002`** (Plugin registry, SHA-256 integrity, zero-Core-change extensibility, `v1.0.1`) | [requirements.md](requirements.md), [ADR-001](decisions/ADR-001-modular-monolith.md), [ADR 0004](adr/0004-hd02-continuous-swarm-execution.md), [ADR 0010](adr/0010-p0-w1b-plg01-detection-101-acceptance.md) | `domain_contract/*`, `plugin_management/*`, `ai_lifecycle_plugins/{primary_cv,secondary_detection,secondary_detection_v1_0_1}` | `tests/contract/*` (`23`), `tests/architecture/*` (`23`), `tests/unit/test_primary_cv_plugin.py` (`75`), `test_secondary_detection_plugin.py` (`36`), `test_seed_secondary_detection.py` (`13`), `tests/e2e/test_p0_lifecycle_scenarios.py` Scenario 14 |
| **`FR-022`–`FR-025`, `BR-004`, `NFR-003`–`NFR-006`** (15-field provenance, append-only audit, RBAC, clean migration & reproducible demo) | [requirements.md](requirements.md), [ADR 0005](adr/0005-hd03-p0-mvp-human-acceptance.md)–[ADR 0008](adr/0008-p0-documentation-freeze-exception-acceptance.md) | `audit_provenance/*`, `common/authorization.py`, `api/*`, `cli/*`, `migrations/versions/*` | `tests/unit/test_audit_and_provenance.py` (`17`), `test_api_routes.py` (`19`), `test_cli.py` (`9`), `tests/integration/test_audit_and_provenance_integration.py`, `test_wp05_clean_migration_qualification.py`, `tests/e2e/*` (`17`) |

### 8.3 Honest Boundary Disclosures & Architectural Limitations

In accordance with academic rigor and engineering transparency, seven P0 operational boundaries are explicitly disclosed:

1. **In-Process Plugins & Logical Module Boundary (Not an OS Sandbox):** Per [Architecture §13.4](architecture.md#134-core-protection) and [Implementation Plan §16](implementation-plan.md#16-in-process-plugin-model), domain plugins run in-process inside the same Python interpreter as Core. AST import checks (`AR-02`, `AR-05`) prevent accidental coupling and enforce a logical module boundary, and `W2A-D5` OS directory ACLs protect `ARTIFACT_ROOT` against external local users/processes, but neither creates a process-level security sandbox against malicious in-process plugin code.
2. **Gateway-Only Read Protection on `GET` Routes:** Only the `10` mutating `POST` routes enforce `get_current_actor` inside FastAPI; all `16` `GET` routes (`15` business `GET` endpoints plus `GET /health`) omit FastAPI actor enforcement and rely on the external trusted gateway for read authentication and authorization. Direct unproxied exposure of FastAPI is unsupported.
3. **In-Sample `seed-demo` vs Separate Split-Dataset Evaluation Proof:** The quick-start `cli seed-demo` walkthrough assigns `source_dataset_version_id == evaluation_dataset_version_id` on 2 synthetic samples (`accuracy = 1.0` for `primary-cv`; `mean_iou = 0.597173`, `detection_f1 = 0.105263` triggering `GATE_FAILED` against default `0.65`/`0.75` for `secondary-detection`) solely to exercise lifecycle mechanics quickly. Distinct split-dataset evaluation (`source_dataset_version_id != evaluation_dataset_version_id`, confirming `EvaluationRun.prepared_data_artifact_id is None`) is verified separately in E2E Scenario 13 (`tests/e2e/test_p0_lifecycle_scenarios.py:780-799`).
4. **Local Filesystem vs Deferred Cloud Object Storage (Gates B/C):** P0 uses `LocalArtifactStore` on local NTFS/POSIX storage ([ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md)). Live GCS/S3 object storage transports, Linux `ext4` power-loss barrier qualification (Gate B), and cloud qualification (Gate C) are formally deferred (`qualification/deferred/windows_gcs/`, [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md)).
5. **Single-Process Synchronous Orchestration:** `WorkflowOrchestrator` executes stages sequentially inside one Python process, using bounded per-process invocation guards and PostgreSQL `SELECT ... FOR UPDATE` row locks for concurrency safety. Distributed task queues (Celery, Temporal, Kafka) are out of P0 scope.
6. **Deterministic Stdlib CV Reference Models:** The built-in plugins (`LinearClassifier` softmax model and `BBoxDetector` 8×8 template detector) exist to prove domain extensibility, binary image/bbox handling, and lifecycle governance deterministically with zero external ML wheels, not to benchmark against deep neural networks (ResNet, YOLO).
7. **Thin Raw-ID Listing Queries in Three API Routers:** `GET /datasets` (`datasets.py:60`), `GET /plugins` (`plugins.py:72`), and `GET /quality-gate-policies` (`quality_gate_policies.py:102`) currently issue `SELECT id` via `sqlalchemy.text` before hydrating snapshots through public `*QueryService`s. Replacing those three queries with public query-service list methods is tracked in post-P0 API hardening.

### 8.4 Future Work

- **Phase XIV — Cloud `ArtifactStore` Qualification (Gates B/C):** Complete live cloud object storage adapters (GCS/S3) and Linux `ext4` power-loss crash qualification conforming to the `ArtifactStore` Protocol.
- **Phase XV — Process Isolation & Asynchronous Distributed Workers:** Decouple plugin execution into OS-isolated subprocesses/containers and move long-running training/evaluation stages onto durable worker queues while preserving short `Tx1`–`Tx4` transactional boundaries.
- **Phase XVI — Active Learning & Domain Adaptation:** Add post-approval monitoring, uncertainty-based sample selection, and dataset-version feedback loops without violating the immutable "One Workflow = One Attempt" invariant.

---

## 9. Conclusion

The `ai-lifecycle-framework` demonstrates that disciplined software engineering — modular monolith encapsulation, `@runtime_checkable` Domain Contract protocols, exact release pinning with SHA-256 package verification, an 8-state coarse-grained workflow state machine separated from 9 derived display stages, short `Tx1`–`Tx4` transactions with pessimistic `Workflow`-first row locking, fail-closed artifact sealing, append-only relational auditing, and 15-field provenance reconstruction — addresses the reproducibility, governance, and extensibility challenges of applied computer vision pipelines.

By supporting both binary PGM/PNG image classification (`primary-cv-classifier` `v1.0.0`) and 2D bounding-box object detection (`secondary-bbox-detector` `v1.0.1` alongside immutable historical `v1.0.0`) with **zero Core lifecycle code modifications** and **zero database schema migrations**, the repository delivers a verifiable, honest, defense-ready SE121 Đồ án 1 capstone system (`SECURITY HOLD ACTIVE`).
