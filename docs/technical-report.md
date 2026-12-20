# Technical Report: Domain-Extensible AI Lifecycle Management Framework

**Project:** AI Lifecycle Framework (`ai-lifecycle-framework`)
**Context:** P0 Core Framework & Packaged Web Application Technical Report
**Report Date:** 2026-11-28 *(Capstone Submission Target: `<= 2026-12-20`)*
**Baseline Revision:** `96db336e628add330ddeb2b04a8374b0750f40d4` (`96db336` on `main`, sole parent `ce45db7`, Alembic Head `d83e5a17c402`; incorporates Maintainer-accepted & locally recorded `W2-A` [ADR 0011], `W2-C` [ADR 0012], `W2-B` [ADR 0013], `W2-D1` [ADR 0014], `W2-E1 + W2-E2` [ADR 0015], and `W2-C Refresh` [ADR 0016]; live PostgreSQL 17.11 qualification executed `2026-11-28`)
**Governing Decisions:** [ADR-001](decisions/ADR-001-modular-monolith.md) (Modular Monolith), [ADR 0001](adr/0001-validation-invocation-concurrency.md) (Validation Invocation Concurrency), [ADR 0002](adr/0002-artifactstore-cloud-mvp.md) (Cloud ArtifactStore Architecture, Deferred), [ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01` P0 Local Rollup), [ADR 0004](adr/0004-hd02-continuous-swarm-execution.md) (`HD-02` Continuous Swarm Execution & Stdlib Plugins), [ADR 0005](adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03` P0 MVP Human Acceptance), [ADR 0006](adr/0006-p0-submission-defense-hardening-acceptance.md) (Defense Hardening & Code Freeze), [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md) (Deferred Windows GCS Lane), [ADR 0008](adr/0008-p0-documentation-freeze-exception-acceptance.md) (Demo Documentation Hardening), [ADR 0009](adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md) (Wave 1 `CORE-01` & Doc Reconciliation), [ADR 0010](adr/0010-p0-w1b-plg01-detection-101-acceptance.md) (`W1-B` `secondary-bbox-detector` `v1.0.1`), [ADR 0011](adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md) (`W2-A` `CORE-02` Evaluation Artifact Sealing & `W2A-D5`), [ADR 0012](adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md) (`W2-C` Defense Technical Report Reconciliation), [ADR 0013](adr/0013-p0-w2b-plugin-security-hardening-acceptance.md) (`W2-B` `PLG-02`–`PLG-06` Hardened Domain Plugins `v1.0.1`/`v1.0.2`), [ADR 0014](adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md) (`W2-D1` Zero-Migration Core Security, Concurrency & Audit Hardening), [ADR 0015](adr/0015-p0-w2e-api-cli-qa-tooling-acceptance.md) (`W2-E1 + W2-E2` API, CLI & QA Hardening), and [ADR 0016](adr/0016-p0-w2c-refresh-documentation-acceptance.md) (`W2-C Refresh` Defense Documentation Acceptance)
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

At committed `HEAD = 96db336e628add330ddeb2b04a8374b0750f40d4` (`96db336`), the framework is backed by both offline `r02` verification (`1,370 passed, 1 skipped, 956 deselected` under `-m product -W error`; [ADR 0015](adr/0015-p0-w2e-api-cli-qa-tooling-acceptance.md), [ADR 0016](adr/0016-p0-w2c-refresh-documentation-acceptance.md)) and live **`2026-11-28` PostgreSQL 17.11 qualification** on an isolated ephemeral `postgres:17-alpine` instance (`127.0.0.1:55432`): Alembic `PG-W2E-04` parity `PASS` (`base -> d83e5a17c402`, `alembic check` exit `0`), `230/230` ordinary PostgreSQL integration tests `PASS` (`-W error`, `741.99s`), `18/18` E2E tests `PASS` (`-W error`, `122.44s`), live defense demo dry-run `PASS`, and direct disposable-target Alembic roundtrip + SQLAlchemy `compare_metadata(compare_type=True) == []` `PASS` (with the `4` Compose-label-hardcoded legacy disposable-migration pytest wrappers honestly disclosed in [§8.1](#81-5-layer-verification-evidence-matrix-96db336-2026-11-28) and [§8.3](#83-honest-boundary-disclosures--architectural-limitations) -> `248/252` live pytest PASS).

---

## 2. Architectural Design & Boundaries

### 2.1 Modular Monolith Rationale

Per [ADR-001](decisions/ADR-001-modular-monolith.md), the framework is built as a **Modular Monolith** rather than distributed microservices:

- **Direct In-Process Composition:** Both presentation entrypoints — the FastAPI REST API (`30` routes in `src/ai_lifecycle/api/`) and the pure standard-library `argparse` CLI (`6` commands in `src/ai_lifecycle/cli/`) — invoke Core services and `WorkflowOrchestrator` directly in-process without inter-service network serialization or distributed 2PC coordination.
- **Logical Encapsulation Enforced Statically:** Seven Core modules maintain strict persistence ownership, communicating through typed frozen Pydantic DTOs and public `*CommandService`/`*QueryService` interfaces. Five static AST test suites (`tests/architecture/`, `27` tests) guard dependency directions continuously.
- **Single ACID Relational Store:** One PostgreSQL 17 database (`16` tables across `9` linear Alembic revisions) enforces foreign keys (`ON DELETE RESTRICT`), uniqueness invariants, and pessimistic row-level locks (`SELECT ... FOR UPDATE`).

```mermaid
flowchart TD
    CLI["Argparse CLI (python -m ai_lifecycle.cli, 6 commands)"] --> CoreEntry["WorkflowOrchestrator & Core Services"]
    API["FastAPI REST API (src/ai_lifecycle/api/, 30 routes)"] --> CoreEntry

    subgraph Core["Core Framework (src/ai_lifecycle/)"]
        CoreEntry --> WorkflowMod["workflow (Orchestrator, 6 Coordinators, State, Stage)"]
        CoreEntry --> DatasetMod["dataset (Datasets, Versions, Preprocessing Metadata)"]
        CoreEntry --> PluginMgmt["plugin_management (Registry, Zero-Exec Hasher, Origin-Pinned Loader)"]
        CoreEntry --> ModelLife["model_lifecycle (TrainingRun, ModelVersion)"]
        CoreEntry --> EvalMod["evaluation (EvaluationRun, Result, QualityGatePolicy & Evaluator)"]
        CoreEntry --> HumanRev["human_review (ReviewTask, ReviewDecision)"]
        CoreEntry --> AuditProv["audit_provenance (Atomic AuditEvent, 15-Field Provenance Views)"]

        WorkflowMod -.->|Staging & SHA-256 Sealing| LocalStore["LocalArtifactStore (ARTIFACT_ROOT, default var/artifacts)"]
        CoreEntry -.->|ACID Short Tx| PG["PostgreSQL 17 (16 Tables, 9 Alembic Revisions)"]
    end

    Contract["ai_lifecycle.domain_contract (Protocols & Frozen DTOs)"]
    PluginMgmt -->|Zero-Exec PathFinder & Origin Verify| Contract

    subgraph Plugins["In-Process Domain Plugins (src/ai_lifecycle_plugins/)"]
        PrimaryV101["primary_cv_v1_0_1 v1.0.1 (Active Softmax Classifier)"]
        PrimaryV100["primary_cv v1.0.0 (Immutable Historical)"]
        SecV102["secondary_detection_v1_0_2 v1.0.2 (Active 2D BBox Detector)"]
        SecV101["secondary_detection_v1_0_1 v1.0.1 (Immutable Historical)"]
        SecV100["secondary_detection v1.0.0 (Immutable Historical)"]
    end

    PrimaryV101 -.->|Implements| Contract
    PrimaryV100 -.->|Implements| Contract
    SecV102 -.->|Implements| Contract
    SecV101 -.->|Implements| Contract
    SecV100 -.->|Implements| Contract
```

### 2.2 Seven Core Modules & Table Ownership Matrix

The persistence schema consists of **16 PostgreSQL tables** partitioned strictly across **7 Core modules** matching [Architecture §15](architecture.md#15-data-ownership) and live SQLAlchemy models (`src/ai_lifecycle/*/models.py`). Supporting layers (`domain_contract`, `common`, `infrastructure`, `api`, `cli`) own zero lifecycle tables:

| Core Module | Owned PostgreSQL Tables (16 Total) | Public Services & Coordinators | Key Public DTOs & Contracts |
| :--- | :--- | :--- | :--- |
| **`dataset`** | `datasets`, `dataset_versions`, `preprocessing_operations`, `prepared_data_artifacts` *(4)* | `DatasetCommandService`, `DatasetQueryService` | `RegisterDatasetCommand`, `CreateDatasetVersionCommand`, `DatasetSnapshot`, `DatasetVersionSnapshot`, `PreprocessingOperationSnapshot`, `PreparedDataArtifactSnapshot` |
| **`plugin_management`** | `plugin_registrations` *(1)* | `PluginRegistryCommandService`, `PluginRegistryQueryService`, `PluginResolver`, `LocalPythonPluginLoader`, `LocalPluginArtifactHasher`, `verify_capability_snapshot`, `verify_plugin_capabilities_snapshot` | `RegisterPluginCommand`, `ResolvePluginCapabilityCommand`, `PluginRegistrationSnapshot`, `PluginCapabilityVerificationInput`, `ResolvedCapability` |
| **`workflow`** | `workflows`, `validation_results` *(2)* | `WorkflowCommandService`, `WorkflowQueryService`, `WorkflowOrchestrator`, `WorkflowStartCoordinator`, `DomainValidationCoordinator`, `SourcePreprocessingCoordinator`, `ModelTrainingCoordinator`, `ModelEvaluationCoordinator`, `HumanReviewCoordinator` | `CreateWorkflowCommand`, `LifecycleConfig`, `WorkflowSnapshot`, `ValidationResultSnapshot`, `WorkflowFailureReason`, `WorkflowStageView`, `WorkflowDisplayStage`, `WorkflowOrchestrationOutcome` |
| **`model_lifecycle`** | `training_runs`, `model_versions` *(2)* | `ModelLifecycleCommandService`, `ModelLifecycleQueryService` | `CreateTrainingRunCommand`, `CompleteTrainingRunCommand`, `RegisterModelVersionCommand`, `TrainingRunSnapshot`, `ModelVersionSnapshot` |
| **`evaluation`** | `quality_gate_policies`, `evaluation_runs`, `evaluation_results`, `quality_gate_results` *(4)* | `QualityGatePolicyCommandService`, `QualityGatePolicyQueryService`, `EvaluationCommandService`, `EvaluationQueryService`, `QualityGateEvaluator` | `RegisterQualityGatePolicyCommand`, `QualityGatePolicySnapshot`, `EvaluationRunSnapshot`, `EvaluationResultSnapshot`, `QualityGateResultSnapshot`, `EvaluatedCondition` |
| **`human_review`** | `review_tasks`, `review_decisions` *(2)* | `HumanReviewCommandService`, `HumanReviewQueryService` | `CreateReviewTaskCommand`, `RecordReviewDecisionCommand`, `ReviewTaskSnapshot`, `ReviewDecisionSnapshot`, `ReviewTaskEvidenceView`, `ReviewCompletion` |
| **`audit_provenance`** | `audit_events` *(1)* | `AuditCommandService`, `AuditQueryService`, `ProvenanceQueryService` *(with cycle-free `audit_provenance/events.py` + PEP 562 `__init__.py`)* | `AuditEventType`, `RecordAuditEventCommand`, `AuditEventSnapshot`, `WorkflowProvenanceView`, `ModelProvenanceView`, `ReviewDecisionProvenanceView` |

### 2.3 Canonical Dependency Rules (`AR-01` through `AR-07`) & Enforcement

The framework adheres to the seven canonical dependency rules defined in [Architecture §14](architecture.md#14-dependency-rules):

| Rule | Canonical Invariant (`docs/architecture.md:1069-1114`) | Enforcement Mechanism in Live Codebase |
| :--- | :--- | :--- |
| **`AR-01`** | **Workflow Owns Orchestration:** Workflow owns lifecycle orchestration and state transitions, not domain-specific computation. | `WorkflowOrchestrator` & 6 coordinators in `src/ai_lifecycle/workflow/`; static AST check `test_dataset_does_not_depend_on_workflow` (`tests/architecture/test_import_boundaries.py`). |
| **`AR-02`** | **Core Depends on Domain Contract:** Core modules depend on `ai_lifecycle.domain_contract`, never concrete plugin implementations. | Static AST checks `test_core_never_imports_plugins`, `test_core_does_not_import_concrete_plugins`, and `test_plugins_import_only_stdlib_and_domain_contract` (closing parent-escaping relative `ImportFrom` paths; `tests/architecture/test_p0_full_boundaries.py`, `test_import_boundaries.py`). |
| **`AR-03`** | **Domain Policy Remains Domain-Specific:** Policies, metrics, thresholds, and domain-varying behavior are not hard-coded into generic Core lifecycle logic. | Static AST check `test_core_has_zero_domain_or_concrete_plugin_branching` (`tests/architecture/test_p0_full_boundaries.py`, dynamically discovering all 5 real plugin IDs/domain types while excluding `cli/seed.py` & demo `"test"` fixtures); declarative `QualityGatePolicy` evaluated generically by `QualityGateEvaluator`. |
| **`AR-04`** | **Explicit Module Interaction:** Core modules interact through public interfaces and never directly manipulate another module's internal persistence. | Static AST checks across all 5 suites (`tests/architecture/test_p0_full_boundaries.py`, `test_import_boundaries.py`, `test_preprocessing_boundaries.py`, `test_training_evaluation_boundaries.py`, `test_review_provenance_boundaries.py`) forbidding cross-module `.models`/`.repository` imports, forbidding `.models`/`.repository` imports anywhere in `api/` and `cli/` and forbidding `sqlalchemy` imports in `api/routers/` and `cli/`, and enforcing bounded paginated `*QueryService` list routes (`W2-E1`/`W2-E2` closed all raw `sqlalchemy.text` queries). |
| **`AR-05`** | **Plugin Boundary & Domain Contract Purity (Logical Boundary):** Domain Plugins and `domain_contract/` remain strictly isolated from Core internals, persistence, and unapproved libraries. | Static AST checks `test_plugins_import_only_stdlib_and_domain_contract` (strict `sys.stdlib_module_names` allowlist + parent-escape detection), `test_plugins_do_not_import_core_internals`, and `test_domain_contract_imports_only_stdlib_and_pydantic` (`AR-05` `domain_contract/` purity verified in `test_import_boundaries.py`). Per [Architecture §13.4](architecture.md#134-core-protection), this modular monolith separation is a **logical module boundary**, not an OS process-level security sandbox. |
| **`AR-06`** | **Historical Lifecycle Integrity:** Lifecycle artifacts and records participating in provenance are versioned or immutable to preserve reproducibility. | Unique version constraints, `ON DELETE RESTRICT` foreign keys across all 16 tables, immutable plugin releases (`primary_cv` `1.0.0` preserved beside `1.0.1`; `secondary_detection` `1.0.0` & `1.0.1` preserved beside `1.0.2`), append-only `LocalArtifactStore` (`ArtifactCollisionError`), and terminal `WorkflowState` immutability verified by unit, integration, contract, and migration preservation suites. |
| **`AR-07`** | **Plugin Registry:** Concrete Domain Plugin implementations are registered, validated, and resolved via Plugin Management rather than hard-coded into Core. | `PluginRegistryCommandService`, `PluginResolver`, `LocalPythonPluginLoader`, `LocalPluginArtifactHasher`, `verify_capability_snapshot`, and `verify_plugin_capabilities_snapshot` verified by contract, unit, and integration tests. |

### 2.4 Gateway Authentication Offloading and Domain RBAC

With **Gateway Authentication Offloading**, a trusted gateway authenticates the caller against an identity provider, strips and replaces any caller-supplied actor headers, and forwards the verified identity and roles via `X-Actor-Id` (UUID) and `X-Actor-Roles` (comma-separated case-sensitive `Role` enum values). In deployment, the FastAPI service must be reachable only behind that trusted gateway; gateway and identity-provider integration are deployment prerequisites outside P0 scope.

The FastAPI actor dependency ([dependencies.py](../src/ai_lifecycle/api/dependencies.py)) parses `X-Actor-Id` and `X-Actor-Roles` into an immutable `ActorContext`, returning RFC-8259 JSON HTTP `422 Unprocessable Entity` (`ErrorResponse`, per `W2E-D3` Option A) when required headers are absent or syntactically invalid. Under **`W2-E1` (`API-05`, `W2E-D1` Option A)**, **all `28` business FastAPI routes (`11` `POST` routes plus all `17` business `GET` routes)** enforce `Depends(get_current_actor)`; only the `2` system health/readiness probes (`GET /health` and `GET /ready`) remain unauthenticated. Furthermore, `POST /review-tasks/{id}/decisions` executes `require_role(actor, Role.REVIEWER)` strictly before any DB lookup (`get_review_task_detail`), closing the `404` resource-existence oracle. Read-only `GET` sessions roll back cleanly without unnecessary commits (`API-10`). The loopback demo supplies test headers directly.

**Domain RBAC** is enforced inside Core services and coordinators ([Architecture §23](architecture.md#23-authorization-boundary), [Module Interface Design §§100–101](module-interface-design.md#100-authorization-location)):

- **`ML_ENGINEER`:** Registers datasets and immutable dataset versions; creates, starts, and executes authorized lifecycle workflows (with initiating-owner checks `workflow.initiated_by == actor.actor_id` enforced on workflow start, validation, preprocessing, training, evaluation, quality gate, and review-task creation).
- **`REVIEWER`:** Submits authoritative human review decisions (`APPROVE` or `REJECT`) on `PENDING` review tasks (enforced before DB lookup in the REST router and with `reviewer_id == actor.actor_id` enforcement inside Core).
- **`ADMIN`:** Registers, enables, and disables domain plugins, and registers or disables declarative quality gate policies (`POST /quality-gate-policies/{id}/disable`).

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

### 3.2 Dynamic Plugin Loading & Zero-Execution SHA-256 Package Integrity (`W2-D1` `CORE-03`)

Plugin discovery, integrity hashing, and registration live under `src/ai_lifecycle/plugin_management/`:

- **Zero-Execution Static Resolution & Full-Package Hashing (`artifact_integrity.py`):** Under `W2-D1` (`CORE-03`, `W2D-D1` Option A2), `LocalPluginArtifactHasher` resolves entrypoints using static `importlib.machinery.PathFinder.find_spec` across each `sys.path` entry and `sys.modules["ai_lifecycle_plugins"].__path__` — guaranteeing **zero module import and zero `__init__.py` code execution** before integrity checks pass. Bare top-level refs (`python://ai_lifecycle_plugins:attr`) are rejected (`InvalidPluginArtifactReferenceError`), shadowed regular packages and empty packages are rejected, and any submodule ref (`python://ai_lifecycle_plugins.<pkg>.<submod...>:<attr>`) verifies static `SourceFileLoader` resolution inside `<pkg>/` while **always hashing the entire top-level `<pkg>/` directory**. `compute_path_sha256()` validates every directory and file via direct `os.lstat()` (rejecting symlinks, NTFS junctions via `st_reparse_tag`, and non-regular files, propagating `PermissionError` cleanly) and hashes all non-`.pyc` regular files outside `__pycache__` in sorted POSIX order with framing `b"ai-lifecycle-plugin-artifact-v1\x00"` -> `sha256:<64-hex>`.
- **Namespace & Origin-Pinned Loader (`loader.py`):** `LocalPythonPluginLoader.load()` accepts strictly `python://ai_lifecycle_plugins.<pkg>[.<submod...>]:<attribute>`, verifies `SourceFileLoader` specs and namespace containment via `_verify_loaded_module_origin()` (blocking `sys.modules` cross-plugin spoofing or external origin injection), and validates protocol compliance.
- **Registration & Status Lifecycle (`models.py`, `service.py`):** `PluginRegistryCommandService.register_plugin()` validates declared capabilities via `PluginRegistrationValidator`, enforces uniqueness on `(plugin_id, version)`, persists `validation_status` (`VALID`, `INVALID`) and operational `status` (`ACTIVE`, `DISABLED`, `INVALID`), and atomically records `AuditEventType` events (`PLUGIN_REGISTERED`, `PLUGIN_ENABLED`, `PLUGIN_DISABLED`). Only registrations that are both `status == ACTIVE` and `validation_status == VALID` are eligible for workflow execution.

### 3.3 Session-Free Single-Pass Capability Verification (`W2-D1` `CORE-04`)

To guarantee zero SQLAlchemy sessions or row locks are held during plugin loading or filesystem SHA-256 verification, `verify_capability_snapshot(command: PluginCapabilityVerificationInput)` and single-pass `verify_plugin_capabilities_snapshot()` (`src/ai_lifecycle/plugin_management/resolver.py`) accept **no database `Session`**. Both `WorkflowStartCoordinator` (preflight capability checks) and all stage coordinators read and pin the `PluginRegistrationSnapshot` in `Tx1`, close the transaction, execute detached disk SHA-256 verification (`1x` single-pass hash across all required capabilities at start), and re-verify pinned `LifecycleConfig`, IDs, and `capabilities` under `FOR UPDATE` in `Tx2` without re-hashing (`W2D-D2`).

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

| `WorkflowDisplayStage` (9 Values) | Underlying `WorkflowState` | Exact Snapshot Derivation Rule (`stage_projection.py:105-150`) |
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
- **HTTP & CLI Error Contract (`api/routers/workflows.py`, `api/error_handlers.py`, `cli/main.py`):** Orchestrated lifecycle outcomes returned by `WorkflowOrchestrator.run_until_review_or_terminal()` — including `WAITING_FOR_REVIEW`, `VALIDATION_FAILED`, `GATE_FAILED`, and recorded technical `FAILED` states — return **HTTP `200 OK`** with `WorkflowOrchestrationOutcome(workflow_id, final_state, stage_reached, error_info)` (whereas CLI `run-workflow` exits `0` on `WAITING_FOR_REVIEW` and negative business outcomes, and exits **`1`** on technical `WorkflowState.FAILED` while still printing structured JSON to stdout). Centralized FastAPI exception handlers register `DEFAULT_ERROR_RESPONSES` (`ErrorResponse` in OpenAPI), map authorization/ownership errors to `403`, `*NotFoundError` to `404`, state/conflict/uniqueness errors to `409`, validation/header/plugin-input errors and the complete `ModelLifecycleError` hierarchy (`API-02`/`API-03`/`API-09`) plus finite-JSON-sanitized Pydantic validation failures (`_sanitize_validation_value()`, converting raw `NaN`/`Infinity`/`-Infinity` into RFC-8259 HTTP `422` JSON) cleanly without `500` leaks, and sanitize unhandled `500` errors. `POST /workflows` enforces typed `LifecycleConfigRequest` (`API-04`), and `get_workflow_command_service` is decoupled from `get_orchestrator()` (`API-06`).

### 4.4 Short `Tx1`–`Tx4` Transactions, Lock Ordering & Zero-Lock I/O

Every stage coordinator splits database writes into short independent transactions and releases all SQLAlchemy sessions and PostgreSQL row locks before invoking any plugin capability or filesystem sealing operation (bounded module-level per-process overlap guards `_TrainingInvocationGuard` and `_EvaluationInvocationGuard` reject concurrent runs for the same workflow; `W2-D1` `CORE-10` aligned `_TrainingInvocationGuard` to module scope):

- **Lock-Free Start (`WorkflowStartCoordinator` & `WorkflowOrchestrator` `CORE-04`/`CORE-07`):** `WorkflowStartCoordinator` validates workflow ownership, pins config/entities, verifies all required plugin capabilities in one pass via detached `verify_plugin_capabilities_snapshot()`, and re-verifies pinned `LifecycleConfig`, entity IDs, and capabilities under `FOR UPDATE` in `Tx2` with zero re-hashing under lock. `WorkflowOrchestrator` supports resuming cleanly from `IN_PROGRESS` and reports exact `stage_reached`.
- **`DomainValidationCoordinator` (`Tx1`–`Tx2`, `W2D-D2`):** Lock `Workflow` and pin inputs (`Tx1`) -> detached `verify_capability_snapshot()` -> `Tx1b` check -> detached `validate()` -> lock `Workflow` and persist `ValidationResult` + transition if rejected/failed (`Tx2`).
- **`SourcePreprocessingCoordinator` (`Tx1`–`Tx3`):** Create `PreprocessingOperation(CREATED)` (`Tx1`) -> detached staging + snapshot verify -> mark `RUNNING` (`Tx2`) -> detached `preprocess()` + `publish_prepared_artifact()` -> mark `SUCCEEDED` + persist `PreparedDataArtifact` (`Tx3`).
- **`ModelTrainingCoordinator` (`Tx1`–`Tx4`):** Shown in the sequence diagram below.
- **`ModelEvaluationCoordinator` (`Tx1`–`Tx4`):** Create `EvaluationRun(CREATED)` (`Tx1`) -> detached model/input verification + W2-A confined `allocate_evaluation_staging()` + `verify_capability_snapshot()` -> lock `Workflow` before `EvaluationRun` and mark `RUNNING` (`Tx2`) -> detached `evaluate()` + W2-A three-phase `publish_evaluation_artifacts()` -> lock `Workflow` before `EvaluationRun` and persist `EvaluationResult` + mark `SUCCEEDED` (`Tx3`) -> lock `Workflow` and run deterministic `QualityGateEvaluator` + persist `QualityGateResult` / `GATE_FAILED` (`Tx4`).
- **`HumanReviewCoordinator` & Single-Query Pending List (`CORE-01` & `CORE-06`):** `create_review_task_after_pass()` locks `Workflow` (`Tx1`), verifies role, ownership, `IN_PROGRESS`, `SUCCEEDED` `EvaluationRun`, `EvaluationResult`, `QualityGateResult(decision=PASS)`, and zero existing `ReviewTask` **before** arming `prereqs_verified = True` (Wave 1 `CORE-01` hardening), then atomically inserts `ReviewTask(PENDING)`, transitions `Workflow -> WAITING_FOR_REVIEW`, and records `REVIEW_TASK_CREATED`. `HumanReviewQueryService.list_pending_review_tasks()` (`CORE-06`) uses a single `LEFT OUTER JOIN` query eliminating `READ COMMITTED` split-read anomalies. `submit_review_decision()` executes in one atomic transaction locking `Workflow` before `ReviewTask`.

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

- **Enforced by PostgreSQL DDL & Zero-DDL ORM Hardening (`W2-D1` `MIG-01`/`03`/`04`):** `UUID` primary keys; `NOT NULL` columns; `ForeignKey(..., ondelete="RESTRICT")` across every lifecycle foreign key (preventing cascading deletion of provenance records); SQLAlchemy non-native `Enum(..., create_constraint=True)` check constraints; `JSONB(none_as_null=True)` on `Workflow.failure_reason` (`MIG-01`, emitting identical SQL DDL); `default=dict` on `ValidationResult.metadata_` (`MIG-04`); offline `alembic upgrade head --sql` verified cleanly with `DATABASE_URL` unset (`MIG-03`); `dataset_versions.version` typed as **`Integer`** (`1, 2, 3, ...`) with `UNIQUE(dataset_id, version)`; unique release/policy identities (`UNIQUE(plugin_id, version)`, `UNIQUE(policy_key, version)`); and 1-to-1 per-workflow/parent uniqueness constraints (`UNIQUE(workflow_id)` on `validation_results`, `preprocessing_operations`, `training_runs`, `evaluation_runs`; `UNIQUE(preprocessing_operation_id)` on `prepared_data_artifacts`; `UNIQUE(training_run_id)` on `model_versions`; `UNIQUE(evaluation_run_id)` on `evaluation_results`; `UNIQUE(evaluation_result_id)` on `quality_gate_results`; `UNIQUE(quality_gate_result_id)` on `review_tasks`; `UNIQUE(review_task_id)` on `review_decisions`). All `9` applied Alembic revisions remain byte-for-byte immutable (`W2-D2` optional additive secondary indexes/backfill remains deferred).
- **Enforced by Core Services & Frozen Pydantic Contracts:** Monotonic `DatasetVersion` integer allocation and immutability (no update command exposed); `SUCCEEDED`-only `TrainingRun` eligibility for `ModelVersion` registration (`ModelLifecycleCommandService.register_model_version`); logical URI spelling (`local://models/<wf>/<run>/<pub>/model.bin` in `model_artifact_ref`) and canonical `sha256:<64-hex>` digest validation (`model_artifact_hash`); `PASS`-only `QualityGateResult` eligibility for `ReviewTask` creation; and exact workflow/parent provenance cross-checks.

### 5.2 `LocalArtifactStore` & The Staging-to-Sealing Pipeline

Under [ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md), `LocalArtifactStore` (`src/ai_lifecycle/infrastructure/local_artifact_store.py`) implements the `ArtifactStore` Protocol (`put`, `get`, `exists`, `verify`) rooted under `ARTIFACT_ROOT` (default `var/artifacts`, configured in `src/ai_lifecycle/infrastructure/config.py:17`), with strictly read-only `os.lstat()` `verify_root_accessible()` (`CLI-02`) and uniform direct `os.lstat()` link/junction checks across both legacy and evaluation sealing paths (`CORE-14`):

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

Per [ADR 0004](adr/0004-hd02-continuous-swarm-execution.md), [ADR 0010](adr/0010-p0-w1b-plg01-detection-101-acceptance.md), and [ADR 0013](adr/0013-p0-w2b-plugin-security-hardening-acceptance.md), the framework ships **five** real plugin packages across two distinct CV domain families implemented purely with Python 3.12 standard-library modules (`sys.stdlib_module_names` allowlisted) plus `ai_lifecycle.domain_contract` — **zero third-party ML/image wheels, zero network downloads, and zero `random` imports anywhere under `src/ai_lifecycle_plugins/`**:

1. **`PrimaryCVPluginV101` (`primary-cv-classifier` `v1.0.1`, active default, `src/ai_lifecycle_plugins/primary_cv_v1_0_1/`) & Immutable Historical `v1.0.0` (`src/ai_lifecycle_plugins/primary_cv/`):**
   - **Active Default (`v1.0.1`, `W2-B` `PLG-02`–`PLG-04`, [ADR 0013](adr/0013-p0-w2b-plugin-security-hardening-acceptance.md)):** `python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin` (`sha256:7b99769577a030e2ac1ce599649d495158385d7b5b3104268fafef26bc642f48`), domain `computer_vision_classification`. Adds empty-dataset fail-closed validation and direct `os.lstat()` `image_ref` confinement (`PLG-02`), flush-free bounded streaming PNG `zlib` decompression + iterative PGM comment parser + `maxval < 255` luminance scaling (`PLG-03`), and fixes `LinearClassifier` `UnboundLocalError` plus persisted `target_height`/`target_width` metadata (`PLG-04`).
   - **Historical Pinned Release (`v1.0.0`):** `python://ai_lifecycle_plugins.primary_cv:plugin` (`sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b`), preserved byte-for-byte for historical pinned workflows (`AR-06`).
   - **Preprocessing (`features.py`):** Converts RGB PNGs to BT.601 grayscale luminance, applies deterministic bilinear resize to `16x16`, normalizes pixel intensities to `[0.0, 1.0]`, and extracts a deterministic **`40`-element feature vector**: `16` spatial grid cell means (`4x4`) + `16` spatial grid cell variances (`4x4`) + `8` normalized Sobel-like gradient orientation histogram bins.
   - **Training (`classifier.py`):** Initializes class weights from per-class feature centroids and trains an **L2-regularized multinomial softmax linear classifier** via deterministic batch gradient descent (`epochs=50`, `learning_rate=0.1`, `l2_penalty=1e-3`), serializing a big-endian JSON header (`target_height`/`target_width`) + packed `float64` weights/centroids binary artifact.
   - **Evaluation & Default Quality Gate (`plugin.py`):** Outputs `accuracy`, `precision`, `recall`, and `macro_f1`. Default `QualityGatePolicySpec` (`primary-cv-default-gate` `1.0.1` / `1.0.0`): **`accuracy >= 0.80` AND `macro_f1 >= 0.80`** (`CombinationRule.ALL`).

2. **`SecondaryDetectionPluginV102` (`secondary-bbox-detector` `v1.0.2`, active default, `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/`) & Immutable Historical `v1.0.0`/`v1.0.1` (`secondary_detection/`, `secondary_detection_v1_0_1/`):**
   - **Active Default (`v1.0.2`, `W2-B` `PLG-02`–`PLG-06`, [ADR 0013](adr/0013-p0-w2b-plugin-security-hardening-acceptance.md)):** `python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin` (`sha256:1ee42029cb4ca8ac1b46be7310b9cac4d091894c0107b2f75ca93f8c2b7d613b`), domain `object_detection_2d`. Combines `v1.0.1`'s fail-closed EAFP detector loading (`_load_detector_weights`) with direct `os.lstat()` `image_ref` confinement & empty-dataset blocking (`PLG-02`), flush-free bounded streaming PNG `zlib` & `0x0`/iterative-comment PGM guards (`PLG-03`), explicit bbox clamping checks (`PLG-05`), and exact-integer `O(1)` 2D integral-image (`prefix_sums`) window-mean scoring replacing `O(W^2 H^2)` nested loops (`PLG-06`).
   - **Historical Pinned Releases:** `v1.0.0` (`sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`) and `v1.0.1` (`sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`), preserved byte-for-byte for historical pinned workflows (`AR-06`).
   - **Preprocessing (`plugin.py`, `boxes.py`):** Resizes images to target canvas dimensions (default **`64x64`**) and scales bounding boxes proportionally to **resized pixel coordinates** via `scale_boxes(original_boxes, result.scale_x, result.scale_y)`, persisting a prepared JSON bundle (`secondary-detection-prepared-v1`).
   - **Training (`detector.py`):** Fits deterministic per-class foreground intensity/contrast `8x8` spatial templates and canonical box-size/aspect-ratio priors (`BBoxDetector`), serializing a JSON manifest + packed binary template weights file (`secondary-bbox-detector-v1`).
   - **Evaluation & Default Quality Gate (`plugin.py`):** Runs coarse sliding-window integral-image template scoring, greedy per-class Non-Maximum Suppression (`nms_threshold=0.4`; historical `v1.0.0`/`v1.0.1` used class-agnostic NMS), and greedy per-class IoU matching (`iou_threshold=0.5`), reporting `mean_iou`, `precision`, `recall`, and `detection_f1`. Default `QualityGatePolicySpec` (`secondary-detection-default-gate` `1.0.2` / `1.0.1` / `1.0.0`): **`mean_iou >= 0.65` AND `detection_f1 >= 0.75`** (`CombinationRule.ALL`).

### 6.2 Empirical Proof: Zero Core Code Modification

Onboarding 2D bounding-box detection — and subsequently releasing immutable versions `1.0.1` (`secondary_detection_v1_0_1` & `primary_cv_v1_0_1`) and `1.0.2` (`secondary_detection_v1_0_2`) alongside historical `1.0.0` packages — empirically validates Core/Plugin decoupling:

- **`0` Lines of Core Lifecycle Logic Modified:** Neither `src/ai_lifecycle/workflow/`, `dataset/`, `model_lifecycle/`, `evaluation/`, `human_review/`, nor `audit_provenance/` required any domain branch or schema change to support 2D object detection or versioned plugin coexistence.
- **`0` Database Schema Migrations Added:** All 16 relational tables accommodated bounding-box datasets, prepared image/box bundles, template detector weights, and `mean_iou`/`detection_f1` gate policies with zero DDL changes.
- **Shared Parameterized Contract Suite:** `tests/contract/test_real_domain_plugins_contract.py` (`26` test cases) verifies all **five** registered real plugin entrypoints (`PRIMARY_CV_REF`, `PRIMARY_CV_V1_0_1_REF`, `SECONDARY_DETECTION_REF`, `SECONDARY_DETECTION_V1_0_1_REF`, `SECONDARY_DETECTION_V1_0_2_REF`) through `LocalPythonPluginLoader` and the identical Domain Contract protocols.

| Dimension | `primary-cv-classifier` (`v1.0.1` active / `v1.0.0` historical) | `secondary-bbox-detector` (`v1.0.2` active / `v1.0.0`–`v1.0.1` historical) |
| :--- | :--- | :--- |
| **Domain Type** | `computer_vision_classification` | `object_detection_2d` |
| **Image Formats** | Binary PGM (`P5`, `maxval` scaled in `v1.0.1`) & 8-bit Grayscale/RGB PNG (bounded streaming `zlib`) | Binary PGM (`P5`) & 8-bit Grayscale/RGB PNG (bounded streaming `zlib`) |
| **Preprocessing Output** | `40`-dim feature vector (16x16 resize, 4x4 grid mean/var + 8 Sobel bins) | Resized images + proportionally scaled pixel bounding boxes (default `64x64`) |
| **Model Algorithm** | L2-regularized multinomial softmax linear classifier (persisting `target_height`/`target_width` in `v1.0.1`) | Foreground `8x8` contrast template + `O(1)` integral-image scorer in `v1.0.2` (`BBoxDetector`) |
| **Evaluation Metrics** | `accuracy`, `precision`, `recall`, `macro_f1` | `mean_iou`, `precision`, `recall`, `detection_f1` |
| **Default Quality Gate (`ALL`)** | `accuracy >= 0.80` AND `macro_f1 >= 0.80` | `mean_iou >= 0.65` AND `detection_f1 >= 0.75` |
| **Stdlib `random` Imports** | `0` | `0` |
| **Core Code / Migrations Changed** | `0` lines / `0` revisions | `0` lines / `0` revisions |
| **Shared Contract Suite (`26` tests)** | PASS (`v1.0.0` & `v1.0.1` + hardened security/eval checks) | PASS (`v1.0.0`, `v1.0.1` & `v1.0.2` + hardened security/eval checks) |

---

## 7. Auditability & 15-Field Lifecycle Provenance Reconstruction

### 7.1 Complete 15-Field Provenance Structure vs Atomic Append-Only Audit Log (`W2-D1` `CORE-05` & `CORE-08`)

In `src/ai_lifecycle/audit_provenance/schemas.py` (matching [Architecture §11.3](architecture.md#113-provenance)), `WorkflowProvenanceView` assembles **15 frozen snapshot fields** spanning **14 distinct lifecycle entity types** (`DatasetVersion` fills both `source_dataset_version` and `evaluation_dataset_version`) and enforces full cross-edge DAG consistency inside `validate_dag_consistency()` and `ProvenanceQueryService` (`W2-D1` `CORE-08`, including fail-closed detection of dangling `prepared_data_artifact_id` references across all `3` provenance views).

Separately, `audit_events` (`src/ai_lifecycle/audit_provenance/models.py`) is an **append-only relational PostgreSQL table** (`id`, `event_type`, `actor_id`, `occurred_at`, `target_type`, `target_id`, `details`, `metadata`) recording **`28/28` canonical `AuditEventType` events** (`audit_provenance/events.py` + PEP 562 `__init__.py`, `W2-D1` `CORE-05` / `W2D-D3` & `W2E-D2` Option A) atomically inside the owning `*CommandService` and stage coordinator transactions (zero detached post-commit audit writes in `WorkflowOrchestrator`, zero duplicate router audit writes). `audit_events` is **not** embedded inside `WorkflowProvenanceView` and does **not** use cryptographic hash-chaining (`prev_hash`/`event_hash` columns do not exist in P0); operators query it via `AuditQueryService` or `GET /provenance/audit-events`.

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

### 8.1 5-Layer Verification Evidence Matrix (`96db336`, `2026-11-28`)

All five layers required by [Implementation Plan §§71–73](implementation-plan.md#71-functional-completion) exist in `tests/` (`2,327` collected tests across `79` `test_*.py` files, verified offline in `r02` at committed `ce45db7` with `DATABASE_URL` unset and live against PostgreSQL 17.11 at committed `96db336` on `2026-11-28`; repo-root `conftest.py` tags `product`, `governance`, `slow`, and `deferred` markers cleanly under `-W error`):

| Layer / Gate | Target / Command | Collected Inventory (`ce45db7` / `96db336`) | Latest Verified Execution Status & Scope (`r02` Offline [ADR 0015](adr/0015-p0-w2e-api-cli-qa-tooling-acceptance.md) & `2026-11-28` Live PostgreSQL 17.11 at `96db336` [docs/current.md](current.md)) |
| :--- | :--- | :--- | :--- |
| **Combined Offline Product Run (`-m product -W error`)** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product -q` | `1,371` `-m product` tests across `47` files (`39` unit + `3` contract + `5` architecture) out of `2,327` total | **Offline `r02` PASS (`2026-11-27`):** **`1,370` product tests passed, `1` skipped, `956` deselected** (`1,308` product unit + `35` contract + `27` architecture; sole skip: unprivileged Windows symlink creation at `tests/unit/test_local_artifact_store.py:301`; `956` deselected = `704` governance/deferred unit + `234` integration + `18` E2E). |
| **Layer 1: Unit Tests** | `tests/unit/` (`53` files) | **`2,013`** total (`1,309` `-m product` in `39` P0 product unit files + `704` in `14` governance, evidence-retention & deferred-cloud files) | **Offline `r02` PASS (`2026-11-27`):** `1,308 passed, 1 skipped, 704 deselected` (`-m product tests/unit -W error`). |
| **Layer 2: Contract Tests** | `tests/contract/` (`3` files) | **`35`** (`test_domain_plugin_contract.py`: `8`; `test_local_preprocessing_demo.py`: `1`; `test_real_domain_plugins_contract.py`: `26` across all `5` real plugins) | **Offline `r02` PASS (`2026-11-27`):** `35 passed, 0 skipped` (`-W error`, run combined with `tests/architecture` = `62 passed`). |
| **Layer 3: Architecture AST Tests** | `tests/architecture/` (`5` files) | **`27`** (`test_import_boundaries.py`: `9`; `test_p0_full_boundaries.py`: `6`; `test_preprocessing_boundaries.py`: `2`; `test_review_provenance_boundaries.py`: `5`; `test_training_evaluation_boundaries.py`: `5`) | **Offline `r02` PASS (`2026-11-27`):** `27 passed, 0 skipped` (`-W error`). |
| **Layer 4: PostgreSQL Integration & Migrations** | `tests/integration/` (`16` files) + live Alembic (`PG-W2E-04`) on isolated `postgres:17-alpine` (`127.0.0.1:55432`) | **`234`** (`12` ordinary persistence/concurrency files = `230` tests + `4` disposable-target migration wrapper files = `4` tests) | **Live PostgreSQL 17.11 PASS (`2026-11-28` at `96db336`):** (1) **Alembic (`PG-W2E-04`, `localhost:55432/ai_lifecycle_m2_test`):** **`PASS`** (`upgrade head` `base -> d83e5a17c402`, `heads`/`current` = `d83e5a17c402 (head)`, `alembic check` `No new upgrade operations detected.`, exit `0`). (2) **Ordinary Integration (`12` files / `230` tests):** **`PASS`** (`230 passed, 0 failed, 0 skipped` under `-W error`, `741.99s`). (3) **Disposable Migration Target (`localhost:55432/ai_lifecycle_m2_migration_test`):** direct live Alembic roundtrip (`base -> d83e5a17c402 -> b62f4e9a730c -> c41d8f20a91b -> d83e5a17c402`, `alembic check` exit `0`) + SQLAlchemy `compare_metadata(compare_type=True) == []` **`PASS`**. **Honest Limitation:** the `4` legacy disposable-migration pytest wrappers (`test_preprocessing_migrations.py`, `test_wp02_migrations.py`, `test_wp03_migrations.py`, `test_wp05_clean_migration_qualification.py`) fail pre-migration in `DisposableProof.check()` (`4/4` under the non-Compose isolated container; **`248/252`** total live pytest PASS) because they hardcode `docker inspect ai-lifecycle-framework-db-1` and Compose labels (historical Compose-based `WP-05` proof passed `2026-11-21`, [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md)). |
| **Layer 5: End-to-End Scenarios** | `tests/e2e/` (`2` files: `PG-W2E-01`, `PG-W2E-02`) | **`18`** (`test_api_and_cli_e2e.py`: `4`; `test_p0_lifecycle_scenarios.py`: `14`, including Scenario 13 split eval & Scenario 14 secondary detection) | **Live PostgreSQL 17.11 PASS (`2026-11-28` at `96db336`):** **`18 passed, 0 failed, 0 skipped`** under `-W error` (`122.44s`, exit `0`; `test_api_and_cli_e2e.py` `4/4` + `test_p0_lifecycle_scenarios.py` `14/14`). |
| **Live Defense Demo Dry-Run** | [docs/demo-guide.md](demo-guide.md) §§2–5 + live FastAPI probes on `localhost:55432/ai_lifecycle_m2_test` | CLI (`verify`, `seed-demo`, `run-workflow`, `list-reviews`, `submit-review`, `provenance`) + FastAPI (`/health`, `/ready`, `/workflows`, `/provenance/*`, `/stage`, `/detail`) | **Live PostgreSQL 17.11 PASS (`2026-11-28` at `96db336`):** CLI `verify` (`PASS`, `database_connected=true`, `schema_current=true`, `alembic_current=["d83e5a17c402"]`, both active plugins loaded); idempotent `seed-demo` + `--new-workflow`; `primary-cv -> APPROVED` (`provenance` `15/15`, `accuracy=1.0`, `macro_f1=1.0`); `secondary-detection -> GATE_FAILED`/`QUALITY_GATE` (`mean_iou=0.597173`, `detection_f1=0.105263`); FastAPI `/health` `200`, `/ready` `200`, unauthenticated `/workflows` `422`, authenticated `/workflows` `200`. |
| **Static Lint, Format, Alembic & Governance Checker** | `ruff check`, `ruff format --check`, `alembic heads`/`current`/`check`, `scripts/check_agent_state.py --json` | `244` `.py` files (`conftest.py`, `src`, `migrations`, `tests`, `scripts`); `9` Alembic revisions; `118` durable snapshots at `96db336` | **Offline `r02` & Live `96db336` PASS (`2026-11-27`–`2026-11-28`):** `r02` verified `ruff check --no-cache` (`All checks passed!`), `ruff format --check --no-cache` (`244 files already formatted`), `alembic heads` (`d83e5a17c402 (head)`; offline `alembic upgrade head --sql` `303` lines verified in `W2-D1` `f717123`), and governance snapshots **`116` during `r02` -> `117` at `ce45db7` ([ADR 0015](adr/0015-p0-w2e-api-cli-qa-tooling-acceptance.md)) -> `118` at `96db336` ([ADR 0016](adr/0016-p0-w2c-refresh-documentation-acceptance.md); re-verified post-cleanup `2026-11-28`: `0` errors, `5` pre-existing legacy warnings; [docs/current.md](current.md))**; live `2026-11-28` Alembic `upgrade head`/`current`/`check` passed with exit `0`. |
| **Strict Static Typing (`mypy`)** | `uv run --no-sync python -B -m mypy --no-incremental src migrations tests` + `conftest.py` | `232` `.py` files (`src` + `migrations` + `tests`) + `1` repo-root `conftest.py` | **Offline PASS (`2026-11-27`):** `Success: no issues found in 232 source files` + `1` `conftest.py` (exit `0`). Note on Windows host: direct `.venv/Scripts/mypy.exe` is blocked by Windows Application Control (`os error 4551`), whereas module invocation `python -B -m mypy` runs cleanly. |
| **Standard Runner (`scripts/verify.ps1`) & `W2-E3`** | `& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget ...` | `W2-E3` tooling/packaging slice explicitly deferred | **Host Limitation & Deferral Disclosed:** Windows PowerShell execution policy blocks direct launch of `scripts/verify.ps1` on this host, and whole-workspace `check_git_whitespace.py` hits the pre-existing `256 MiB` candidate budget; `W2-E3` (`pyproject.toml`, `scripts/verify.ps1`, `.gitignore`, `.github/workflows/p0-ci.yml`) remains deferred while isolated `python -B -m ...` commands and isolated whitespace checks supply `r02` evidence ([ADR 0015](adr/0015-p0-w2e-api-cli-qa-tooling-acceptance.md)). |

### 8.2 P0 Requirement-to-Evidence Traceability Matrix

| Requirement / Decision | Governing Authority | Implementing Modules | Primary Verification Evidence |
| :--- | :--- | :--- | :--- |
| **`BR-009`, `FR-019`–`FR-021`, `FR-031`–`FR-033`** (8 states, 1 attempt/workflow, pinning, terminal immutability, lock-free start) | [requirements.md](requirements.md), [workflow-state-model.md](workflow-state-model.md), [ADR 0014](adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md) | `workflow/state.py`, `workflow/service.py`, `workflow/orchestrator.py`, `workflow/stage_projection.py`, `workflow/validation.py` | `tests/unit/test_workflow_state.py`, `test_workflow_orchestrator_and_stage.py`, `test_preexecution_diagnostics.py`, `test_domain_validation_coordinator.py`, `tests/integration/test_workflow_service.py` |
| **`FR-001`–`FR-003`, `FR-026`–`FR-030`, `BR-008`** (Datasets, integer versions, validation, optional preprocessing) | [requirements.md](requirements.md), [lifecycle-data-model.md](lifecycle-data-model.md), [ADR 0014](adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md) | `dataset/*`, `workflow/validation.py`, `workflow/preprocessing.py` | `tests/unit/test_validation_evidence.py`, `test_preprocessing_contracts.py`, `test_domain_validation_coordinator.py`, `tests/integration/test_dataset_service.py`, `test_source_preprocessing.py` |
| **`FR-004`–`FR-010`, `BR-001`–`BR-002`, `BR-005`–`BR-006`** (Training, ModelVersion, Evaluation, deterministic Quality Gate) | [requirements.md](requirements.md), [ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md), [ADR 0011](adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md), [ADR 0014](adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md) | `model_lifecycle/*`, `evaluation/*`, `workflow/training.py`, `workflow/evaluation.py`, `infrastructure/local_artifact_store.py` | `tests/unit/test_model_training_coordinator.py`, `test_model_evaluation_coordinator.py`, `test_quality_gate_evaluator.py`, `test_local_artifact_store.py`, `tests/integration/test_model_lifecycle_and_training.py`, `test_evaluation_and_quality_gate.py` |
| **`FR-011`–`FR-015`, `BR-003`, `BR-007`, `BR-011`** (Human Review task, decision, retry safety, `CORE-01` & `CORE-06` hardening) | [requirements.md](requirements.md), [ADR 0009](adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0014](adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md) | `human_review/*`, `workflow/review.py` | `tests/unit/test_human_review_contracts.py`, `test_human_review_coordinator.py`, `test_core_admin_audit_and_validation.py`, `tests/integration/test_human_review.py` |
| **`FR-016`–`FR-018`, `NFR-001`–`NFR-002`** (Plugin registry, zero-exec SHA-256 integrity, zero-Core-change extensibility, `v1.0.1`/`v1.0.2`) | [requirements.md](requirements.md), [ADR-001](decisions/ADR-001-modular-monolith.md), [ADR 0004](adr/0004-hd02-continuous-swarm-execution.md), [ADR 0010](adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [ADR 0013](adr/0013-p0-w2b-plugin-security-hardening-acceptance.md), [ADR 0014](adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md) | `domain_contract/*`, `plugin_management/*`, `ai_lifecycle_plugins/{primary_cv,primary_cv_v1_0_1,secondary_detection,secondary_detection_v1_0_1,secondary_detection_v1_0_2}` | `tests/contract/*` (`35`), `tests/architecture/*` (`27`), `tests/unit/test_plugin_artifact_integrity.py`, `test_plugin_loader.py`, `test_primary_cv_plugin.py`, `test_secondary_detection_plugin.py`, `tests/e2e/test_p0_lifecycle_scenarios.py` Scenario 14 |
| **`FR-022`–`FR-025`, `BR-004`, `NFR-003`–`NFR-006`** (15-field provenance, atomic `28/28` audit, API/CLI RBAC, clean migration & reproducible demo) | [requirements.md](requirements.md), [ADR 0005](adr/0005-hd03-p0-mvp-human-acceptance.md)–[ADR 0008](adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0014](adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md), [ADR 0015](adr/0015-p0-w2e-api-cli-qa-tooling-acceptance.md) | `audit_provenance/*`, `common/authorization.py`, `api/*`, `cli/*`, `migrations/versions/*` | `tests/unit/test_audit_and_provenance.py`, `test_core_admin_audit_and_validation.py`, `test_api_app.py`, `test_api_routes.py`, `test_cli.py`, `test_seed_primary_cv.py`, `test_seed_secondary_detection.py`, `test_seed_demo.py`, `tests/integration/test_audit_and_provenance_integration.py`, `test_wp05_clean_migration_qualification.py`, `tests/e2e/*` (`18`) |

### 8.3 Honest Boundary Disclosures & Architectural Limitations

In accordance with academic rigor and engineering transparency, seven P0 operational boundaries and deferred verification lanes are explicitly disclosed:

1. **In-Process Plugins & Logical Module Boundary (Not an OS Sandbox):** Per [Architecture §13.4](architecture.md#134-core-protection) and [Implementation Plan §16](implementation-plan.md#16-in-process-plugin-model), domain plugins run in-process inside the same Python interpreter as Core. Zero-execution `PathFinder` hashing (`CORE-03`), `LocalPythonPluginLoader` origin pinning, AST import checks (`AR-02`, `AR-05`), and `W2A-D5` OS directory ACLs enforce a logical module boundary and defend against disk/path spoofing, but neither creates an OS process-level security sandbox against malicious in-process plugin code.
2. **Gateway Authentication Offloading Prerequisite:** All `28` business FastAPI routes (`11` `POST` + `17` `GET`) enforce `Depends(get_current_actor)` while `GET /health` and `GET /ready` remain unauthenticated probes; however, P0 FastAPI still trusts gateway-supplied `X-Actor-Id`/`X-Actor-Roles` headers and therefore must never be exposed without the trusted authenticating gateway.
3. **In-Sample `seed-demo` vs Separate Split-Dataset Evaluation Proof:** The quick-start `cli seed-demo` walkthrough assigns `source_dataset_version_id == evaluation_dataset_version_id` on 2 synthetic samples (`accuracy = 1.0` for `primary-cv` `v1.0.1`; `mean_iou = 0.597173`, `detection_f1 = 0.105263` triggering `GATE_FAILED` against default `0.65`/`0.75` for `secondary-detection` `v1.0.2`) solely to exercise lifecycle mechanics quickly. Distinct split-dataset evaluation (`source_dataset_version_id != evaluation_dataset_version_id`, confirming `EvaluationRun.prepared_data_artifact_id is None`) is verified separately in E2E Scenario 13 (`tests/e2e/test_p0_lifecycle_scenarios.py`).
4. **Local Filesystem vs Deferred Cloud Object Storage (Gates B/C):** P0 uses `LocalArtifactStore` on local NTFS/POSIX storage ([ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md)). Live GCS/S3 object storage transports, Linux `ext4` power-loss barrier qualification (Gate B), and cloud qualification (Gate C) are formally deferred (`qualification/deferred/windows_gcs/`, [ADR 0007](adr/0007-p0-code-freeze-exception-acceptance.md)).
5. **Single-Process Synchronous Orchestration:** `WorkflowOrchestrator` executes stages sequentially inside one Python process, using module-level bounded per-process invocation guards (`_TrainingInvocationGuard`, `_EvaluationInvocationGuard`) and PostgreSQL `SELECT ... FOR UPDATE` row locks for concurrency safety. Distributed task queues (Celery, Temporal, Kafka) are out of P0 scope.
6. **Deterministic Stdlib CV Reference Models:** The built-in plugins (`LinearClassifier` softmax model and `BBoxDetector` 8×8 template detector) exist to prove domain extensibility, binary image/bbox handling, and lifecycle governance deterministically with zero external ML wheels, not to benchmark against deep neural networks (ResNet, YOLO).
7. **Live PostgreSQL Qualification Scope (`248/252` Wrapper Caveat), Optional `W2-D2` Indexes & `W2-E3` Tooling Overlay:** All post-freeze remediation waves (`W2-A`, `W2-B`, `W2-D1`, `W2-E1 + W2-E2`, and `W2-C Refresh` [ADR 0016](adr/0016-p0-w2c-refresh-documentation-acceptance.md)) passed independent offline review (`1,370` product tests passed, `1` skipped, `956` deselected), and on `2026-11-28` at committed `96db336`, live PostgreSQL 17.11 qualification on isolated ephemeral `postgres:17-alpine` (`127.0.0.1:55432`) passed Alembic `PG-W2E-04`, ordinary integration (`230/230` under `-W error`), E2E (`18/18` under `-W error`), live defense demo dry-run, and direct disposable-target Alembic roundtrip + `compare_metadata(compare_type=True) == []` on `localhost:55432/ai_lifecycle_m2_migration_test`. Honestly disclosed caveat: the `4` legacy disposable-migration pytest wrappers (`test_preprocessing_migrations.py`, `test_wp02_migrations.py`, `test_wp03_migrations.py`, `test_wp05_clean_migration_qualification.py`) fail pre-migration in `DisposableProof.check()` (`4/4` under the non-Compose isolated container; `248/252` live pytest PASS) because they hardcode `docker inspect ai-lifecycle-framework-db-1` and Compose labels. Separately, optional additive secondary indexes (`W2-D2`) remain deferred with Alembic head preserved at `d83e5a17c402`, and `W2-E3` tooling/packaging changes (`pyproject.toml`, `scripts/verify.ps1`, `.gitignore`, `.github/workflows/p0-ci.yml`) remain separately gated due to pre-existing dirty worktree overlays.

### 8.4 Future Work

- **Phase XIV — Cloud `ArtifactStore` Qualification (Gates B/C):** Complete live cloud object storage adapters (GCS/S3) and Linux `ext4` power-loss crash qualification conforming to the `ArtifactStore` Protocol.
- **Phase XV — Process Isolation & Asynchronous Distributed Workers:** Decouple plugin execution into OS-isolated subprocesses/containers and move long-running training/evaluation stages onto durable worker queues while preserving short `Tx1`–`Tx4` transactional boundaries.
- **Phase XVI — Active Learning & Domain Adaptation:** Add post-approval monitoring, uncertainty-based sample selection, and dataset-version feedback loops without violating the immutable "One Workflow = One Attempt" invariant.

---

## 9. Conclusion

The `ai-lifecycle-framework` demonstrates that disciplined software engineering — modular monolith encapsulation, `@runtime_checkable` Domain Contract protocols, zero-execution plugin SHA-256 verification and exact release pinning, an 8-state coarse-grained workflow state machine separated from 9 derived display stages, lock-free start and short `Tx1`–`Tx4` transactions with pessimistic `Workflow`-first row locking, fail-closed artifact sealing, atomic `28/28` relational auditing, `15`-field provenance reconstruction, and `30` hardened REST API endpoints (`GET /ready`, authenticated business routes) — addresses the reproducibility, governance, and extensibility challenges of applied computer vision pipelines.

By supporting both hardened binary PGM/PNG image classification (`primary-cv-classifier` `v1.0.1` alongside immutable historical `v1.0.0`) and 2D bounding-box object detection (`secondary-bbox-detector` `v1.0.2` alongside immutable historical `v1.0.0` and `v1.0.1`) with **zero Core lifecycle code modifications**, **zero database schema migrations**, **`1,370` passing offline product tests** (`1` skipped, `956` deselected under `-m product -W error`), and **verified `2026-11-28` live PostgreSQL 17.11 qualification at `96db336`** (`230/230` ordinary integration + `18/18` E2E under `-W error`, Alembic parity and direct disposable-target roundtrip `PASS`, live defense demo dry-run `PASS`, with the `4` Compose-label-hardcoded legacy migration pytest wrappers honestly disclosed -> `248/252` live pytest PASS), the repository delivers a verifiable, honest, audit-ready P0 AI lifecycle management system (`SECURITY HOLD ACTIVE`).

---

## Appendix A — Post-P0 Web Application Overlay

> **Scope Boundary Notice:** Sections 1–9 above describe and measure the accepted **P0 framework baseline (`96db336`)** (`16` tables, `9` Alembic revisions ending at `d83e5a17c402`, `30` FastAPI routes, gateway header authentication, synchronous `in-process` orchestration). This appendix documents an optional **post-P0 Web Application overlay** added on top of that baseline to provide an end-user browser workspace, standalone JWT authentication, and background workflow execution without altering P0 lifecycle invariants.

### A.1 Scope Boundary & Backward Compatibility

The Web Application overlay is layered strictly as an operational delivery extension over the P0 Core engine:

- **Preserved P0 Invariants:** The 8-state `Workflow` state machine (`One Workflow = One Attempt`), `@runtime_checkable` Domain Contract protocols, `Tx1`–`Tx4` short transactions, pessimistic row-level locking, `LocalArtifactStore` SHA-256 sealing, atomic audit logging, and 15-field provenance reconstruction remain unchanged.
- **Backward-Compatible Auth Default:** `Settings.auth_mode` in `src/ai_lifecycle/infrastructure/config.py` defaults to `"gateway_headers"`, preserving P0's `X-Actor-Id` / `X-Actor-Roles` contract when running outside the Web App stack, while enabling `"jwt"` mode for standalone Web App deployments.

### A.2 Packaged 4-Container Deployment Architecture

The Web Application is packaged via `Dockerfile`, `docker-compose.webapp.yml`, `deploy/nginx.conf`, and `scripts/start_webapp.ps1` as a 4-service Docker Compose stack:

1. **`proxy` (`nginx:1.27-alpine`):** Bound to loopback (`127.0.0.1:${WEB_PORT:-8088}:80`), serves static SPA assets from `web/` and reverse-proxies `/api/` to `api:8000` (explicitly clearing `X-Actor-Id` and `X-Actor-Roles` headers at the proxy boundary).
2. **`api` (`ai-lifecycle-framework-api`):** Built from `Dockerfile`, executes `alembic upgrade head` at startup and serves FastAPI via `uvicorn ai_lifecycle.api.main:app --host 0.0.0.0 --port 8000 --root-path /api` with `AUTH_MODE=jwt`.
3. **`worker` (`ai-lifecycle-framework-worker`):** Uses the same image to run `python -m ai_lifecycle.worker`, polling PostgreSQL-backed `WorkflowJob` entries (`WORKER_POLL_INTERVAL_SECONDS`, default `1.0s`) and invoking `WorkflowOrchestrator` asynchronously.
4. **`db` (`postgres:17-alpine`) & Shared Volumes:** Persists relational state in `webapp_postgres_data` and shares sealed datasets, prepared data, and model artifacts across `api` and `worker` via the `webapp_artifacts` volume mounted at `/app/var/artifacts`.

### A.3 Added Runtime Modules & Schema Delta

- **JWT Authentication & RBAC User Management:** `src/ai_lifecycle/auth/` (`models.py`, `repository.py`, `schemas.py`, `security.py`, `service.py`, `errors.py`), `src/ai_lifecycle/api/routers/auth.py`, and the `bootstrap-admin` CLI command (`src/ai_lifecycle/cli/main.py`). Supports `AUTH_MODE=jwt` with HttpOnly cookie (`ailf_access_token`) and role-based user accounts (`ADMIN`, `ML_ENGINEER`, `REVIEWER`).
- **Asynchronous Workflow Worker Queue:** `src/ai_lifecycle/worker.py`, `src/ai_lifecycle/workflow/jobs.py`, `WorkflowJob` (`QUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED`) in `src/ai_lifecycle/workflow/models.py`, plus `POST /workflows/{workflow_id}/run-async` and `GET /workflows/{workflow_id}/job` in `src/ai_lifecycle/api/routers/workflows.py`.
- **Dataset ZIP Upload, Plugin Discovery & Browser SPA:** Confined ZIP extraction/SHA-256 sealing in `src/ai_lifecycle/dataset/upload.py` (`POST /datasets/{dataset_id}/versions/upload`), installed plugin discovery and recommended policy lookup in `src/ai_lifecycle/plugin_management/discovery.py` (`GET /plugins/available`, `POST /plugins/inspect`, `GET /plugins/{plugin_registration_id}/recommended-policy`), and zero-build static frontend files in `web/` (`index.html`, `app.js`, `api.js`, `styles.css`).
- **Additive Schema Migration (10th Revision):** `migrations/versions/e94a7b2c1d05_add_users_and_workflow_jobs.py` adds the `users` and `workflow_jobs` tables linearly on top of the P0 Alembic head `d83e5a17c402`.

### A.4 Verification Evidence (`2026-12-18`)

- **Offline Web App Unit Suite (`-W error`):** **`21 passed`** (`47.42s`) across `tests/unit/test_auth_module.py`, `test_dataset_upload.py`, `test_plugin_discovery.py`, `test_recommended_policy_and_dataset_versions.py`, `test_web_frontend_static.py`, and `test_workflow_async_worker.py`.
- **Live 4-Container Docker Compose + Nginx E2E Flow (`http://127.0.0.1:8088`):** Executed end-to-end via HTTP through `proxy -> api -> db -> worker` after `scripts/start_webapp.ps1`:
  - `GET /`, `/app.js`, `/api.js`, `/styles.css` returned `200`; `GET /api/ready` confirmed `database="ok"`, `schema_current=true`, and Alembic head `e94a7b2c1d05`.
  - Unauthenticated `GET /api/workflows` returned `401`; JWT login, `/api/auth/me`, role-separated user provisioning (`ADMIN`, `ML_ENGINEER`, `REVIEWER`), and post-logout `401` passed.
  - Dataset creation + ZIP upload (`POST /api/datasets/{id}/versions/upload`) returned `201` with SHA-256 `content_identity`.
  - Two async workflows queued via `POST /api/workflows/{id}/run-async` completed via `worker` (`SUCCEEDED` -> `WAITING_FOR_REVIEW`), passed review `APPROVE -> APPROVED` (`accuracy=1.0`, `macro_f1=1.0`, gate `PASS`) and `REJECT -> REJECTED`, returned complete `WorkflowProvenanceView` and audit events, with zero container 500s or tracebacks in `api`, `worker`, or `proxy` logs.
  - **Verification Boundary:** Automated live E2E verification exercised the live HTTP/Nginx/Docker stack and static frontend checks; interactive browser DOM/CSS walkthroughs are performed manually.
