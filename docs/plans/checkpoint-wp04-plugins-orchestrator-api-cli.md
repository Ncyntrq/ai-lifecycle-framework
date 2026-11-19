# Checkpoint ExecPlan — WP-04: Primary Stdlib CV Plugin, Secondary 2D Detection Plugin, WorkflowOrchestrator, FastAPI, CLI, and E2E Suite

- **Work Package:** [WP-04](../work-packages/product-p0/WP-04.md)
- **Canonical Roadmap Coverage:** [Implementation Plan](../implementation-plan.md) §58 (Phase XI), §59 (Phase XII), & §§20–23, 31–40, 60 (Phase XIII Part A)
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`)
- **Status:** `READY_FOR_REVIEW` (Wave 4 implementation and E2E qualification complete across slices `WP04-A..D`; sealed for Wave 4 Independent Implementation Review)

---

## 1. Objective and Motivation

`WP-04` completes all functional and architectural deliverables of P0 before final hardening:

1. **Phase XI (`src/ai_lifecycle_plugins/primary_cv/`):** Prove real Computer Vision lifecycle execution without external ML wheels or network downloads by implementing binary `PGM`/`PNG` decoding/encoding (`struct` + `zlib`), deterministic resize & normalization preprocessing, supervised regularized linear / nearest-centroid classifier weight fitting persisted in `LocalArtifactStore`, `accuracy`/`precision`/`recall`/`macro_f1` evaluation, and declarative `QualityGatePolicyProvider`.
2. **Phase XII (`src/ai_lifecycle_plugins/secondary_detection/`):** Prove genuine domain extensibility by integrating a second, structurally distinct 2D Object/Region Bounding-Box Detection domain (`mean_iou`, `precision`, `recall`, `detection_f1`) through the **exact same `Domain Contract`** with zero Core code modifications or `if domain == ...` branches.
3. **Phase XIII Part A (`WorkflowOrchestrator`, Derived Stage, FastAPI, CLI, 11+ E2E):** Assemble the end-to-end sequential `WorkflowOrchestrator`, derived stage projection, thin HTTP API routers, `python -m ai_lifecycle.cli`, and all 11 mandatory lifecycle E2E scenarios plus evaluation dataset split tests.

## 2. Baseline and Initial State

- **Git HEAD:** `1b8c384494cf043421315e8a7e1de50e6f033283` on `main` (`staged_diff_count = 0`).
- **Database schema baseline entering Wave 4:** Final P0 Alembic head `d83e5a17c402` (all 16 tables from Checkpoints 1–4.2B, `WP-02`, and `WP-03`; zero schema changes in `WP-04`).
- **Existing module state:**
  - `src/ai_lifecycle/api/main.py` exposes `/health` only.
  - `src/ai_lifecycle/cli/__init__.py` is an empty placeholder.
  - `src/ai_lifecycle_plugins/` contains `fake_demo`, `validation_only_demo`, and `preprocessing_demo`.
- **Protected work:** All paths listed in [WP-04 excluded_files](../work-packages/product-p0/WP-04.md#3-change-boundary-and-exclusions) and [ADR 0004 §4](../adr/0004-hd02-continuous-swarm-execution.md#4-protected-baselines--bounded-additive-extension-rule), including byte-unchanged `pyproject.toml` and `uv.lock`.

## 3. Sources and Constraints

- [Scope](../scope.md) §§1–3.
- [Implementation Plan](../implementation-plan.md) §§16–26, 31–40, 58–62, 71–73.
- [Architecture](../architecture.md) §§8, 12–14, 16, 19.
- [Domain Contract](../domain-contract.md) §§2–11.
- [Module Interface Design](../module-interface-design.md) §§57–79, 100–115, 121–123.
- [Workflow State Model](../workflow-state-model.md) §§61–62 (`WSM-24`).

## 4. Scope & Detailed Technical Design

### 4.1 Phase XI — Primary Real CV Plugin (`src/ai_lifecycle_plugins/primary_cv/`)

- **Entrypoint & Metadata:** `python://ai_lifecycle_plugins.primary_cv:plugin`, `plugin_id="primary-cv-classifier"`, `version="1.0.0"`, `domain_type="computer_vision_classification"`, capabilities `{VALIDATION, PREPROCESSING, TRAINING, EVALUATION, QUALITY_GATE_POLICY}`.
- **Binary Image Codec (`image_io.py`, 100% Python 3.12 stdlib `struct` + `zlib`):**
  - `read_pgm` / `write_pgm`: Binary `P5` PGM header parser (supporting `#` comments, positive width/height, `maxval` `1..255`) and exact `width * height` byte raster verification.
  - `read_png` / `write_png`: Full 8-bit grayscale (`color_type=0`) and 8-bit RGB (`color_type=2`) non-interlaced PNG parser/writer verifying `\x89PNG\r\n\x1a\n` magic, `IHDR`, `IDAT` `zlib` decompression, scanline reconstruction across PNG filters `0` (None), `1` (Sub), `2` (Up), `3` (Average), and `4` (Paeth), per-chunk `zlib.crc32` checksums, and `IEND`.
- **Capabilities (`features.py`, `classifier.py`, `plugin.py`):**
  - `validate(ValidationInput) -> ValidationOutput`: Loads dataset JSON manifest (`samples: [{sample_id, image_ref, label}]`, `classes: [...]`), decodes every binary PGM/PNG file, checks image dimensions, non-corrupt pixel rasters, declared label vocabulary, and minimum samples per class; returns `valid=False` with structured `violations` on corrupt headers, missing images, or invalid labels without raising technical exceptions.
  - `preprocess(PreprocessingInput) -> PreprocessingOutput`: Converts RGB->luminance (`0.299 R + 0.587 G + 0.114 B`), deterministically resizes images to configured `(target_height, target_width)` (default `16x16`), normalizes pixels to `[0.0, 1.0]`, extracts deterministic spatial grid mean/variance + horizontal/vertical Sobel-like gradient histogram features, writes prepared bundle via `.part` + `os.fsync` + `os.replace` to `execution_context["output_target"]["local_path"]`, and returns `PreprocessingOutput` with exact SHA-256.
  - `train(TrainingInput) -> TrainingOutput`: Consumes `prepared_data_ref` (or extracts features from `dataset_ref` when preprocessing is disabled), fits deterministic class centroids + L2-regularized linear weights via fixed-step batch gradient descent (`epochs`, `learning_rate`, `l2_penalty` from `training_config`), writes model JSON/binary weights atomically to `run_context["output_target"]["local_path"]`, and returns `TrainingOutput` (`training_metrics={"loss": ..., "train_accuracy": ...}`).
  - `evaluate(EvaluationInput) -> EvaluationOutput`: Loads persisted model weights from `model_ref` and evaluation dataset from `evaluation_data_ref`, predicts labels deterministically, and returns exact `{"accuracy": ..., "precision": ..., "recall": ..., "macro_f1": ...}`.
  - `get_policy() -> QualityGatePolicySpec`: Returns `policy_id="primary-cv-default-gate"`, `version="1.0.0"`, `conditions=(accuracy >= 0.80, macro_f1 >= 0.80)`, `combination_rule=CombinationRule.ALL`.

### 4.2 Phase XII — Secondary Extensibility Plugin (`src/ai_lifecycle_plugins/secondary_detection/`)

- **Entrypoint & Metadata:** `python://ai_lifecycle_plugins.secondary_detection:plugin`, `plugin_id="secondary-bbox-detector"`, `version="1.0.0"`, `domain_type="object_detection_2d"`, capabilities `{VALIDATION, PREPROCESSING, TRAINING, EVALUATION, QUALITY_GATE_POLICY}`.
- **2D Bounding-Box Domain (`image_io.py`, `boxes.py`, `detector.py`, `plugin.py`):**
  - Manifest format: `samples: [{sample_id, image_ref, boxes: [{x_min, y_min, x_max, y_max, class_label}]}]`.
  - `validate`: Verifies binary PGM/PNG readability and strict box geometry (`0 <= x_min < x_max <= width`, `0 <= y_min < y_max <= height`, valid `class_label`).
  - `preprocess`: Resizes images to target canvas, normalizes intensities to `[0.0, 1.0]`, and proportionally scales ground-truth bounding boxes to target coordinates, writing prepared bundle to `output_target`.
  - `train`: Computes deterministic class-specific foreground intensity/contrast templates, canonical aspect-ratio/box-size priors, and calibrated detection score threshold from ground-truth regions, persisting detector weights to `output_target`.
  - `evaluate`: Runs sliding-window / connected-component region scoring + greedy Non-Maximum Suppression (`IoU` suppression threshold `0.4`), matches predicted boxes against ground-truth boxes per class using exact 2D Intersection-over-Union (`IoU >= iou_threshold`, default `0.5`), and returns `{"mean_iou": ..., "precision": ..., "recall": ..., "detection_f1": ...}`.
  - `get_policy`: Returns `policy_id="secondary-detection-default-gate"`, `version="1.0.0"`, `conditions=(mean_iou >= 0.65, detection_f1 >= 0.75)`, `combination_rule=CombinationRule.ALL`.

### 4.3 Phase XIII Part A — `WorkflowOrchestrator`, Derived Stage, FastAPI, CLI & 11+ E2E Scenarios

1. **Derived Current Stage (`src/ai_lifecycle/workflow/stage_projection.py` + `WorkflowQueryService.derive_current_stage`):**
   - `WorkflowDisplayStage(StrEnum)`: `PRE_EXECUTION`, `VALIDATING`, `PREPROCESSING`, `TRAINING`, `MODEL_REGISTRATION`, `EVALUATING`, `QUALITY_GATE`, `WAITING_FOR_REVIEW`, `TERMINAL`.
   - `WorkflowStageView` (frozen DTO: `workflow_id`, `state: WorkflowState`, `display_stage: WorkflowDisplayStage`). Pure read projection derived via public `*QueryService`s (`CREATED -> PRE_EXECUTION`, terminal states -> `TERMINAL`, `WAITING_FOR_REVIEW -> WAITING_FOR_REVIEW`, `IN_PROGRESS` inspected from `ValidationResult`, `PreprocessingOperation`/`PreparedDataArtifact`, `TrainingRun`/`ModelVersion`, `EvaluationRun`/`EvaluationResult`, `QualityGateResult`).
2. **`WorkflowOrchestrator` (`src/ai_lifecycle/workflow/orchestrator.py`):**
   - `run_until_review_or_terminal(workflow_id: uuid.UUID, actor: ActorContext) -> WorkflowOrchestrationOutcome`:
     - Step 1: Short Tx `WorkflowCommandService.start_workflow` (if `CREATED`) + `AuditCommandService.record_event` (`WORKFLOW_STARTED` or `WORKFLOW_START_FAILED`). Stop if `FAILED`.
     - Step 2: `DomainValidationCoordinator.execute_validation` + audit event (`DOMAIN_VALIDATION_COMPLETED` / `DOMAIN_VALIDATION_REJECTED` / `DOMAIN_VALIDATION_EXECUTION_FAILED`). Stop if `VALIDATION_FAILED` or `FAILED`.
     - Step 3: `SourcePreprocessingCoordinator.execute_preprocessing_if_required` + audit event (`PREPROCESSING_COMPLETED` / `PREPROCESSING_FAILED` when enabled). Stop if `FAILED`.
     - Step 4: `ModelTrainingCoordinator.execute_training` + audit event (`TRAINING_COMPLETED` + `MODEL_VERSION_REGISTERED`, or `TRAINING_FAILED` / `MODEL_REGISTRATION_FAILED`). Stop if `FAILED`.
     - Step 5: `ModelEvaluationCoordinator.execute_evaluation_and_gate` + audit events (`EVALUATION_COMPLETED` / `EVALUATION_FAILED`, `QUALITY_GATE_EVALUATED` / `QUALITY_GATE_EXECUTION_FAILED`). Stop if `GATE_FAILED` or `FAILED`.
     - Step 6: `HumanReviewCoordinator.create_review_task_after_pass` (commits `ReviewTask(PENDING)` + `Workflow -> WAITING_FOR_REVIEW` + `REVIEW_TASK_CREATED`, or `Workflow -> FAILED` + `REVIEW_TASK_CREATION_FAILED`). Returns structured `WorkflowOrchestrationOutcome`.
3. **Thin FastAPI Routers (`src/ai_lifecycle/api/`):**
   - Headers: `X-Actor-Id` (`uuid.UUID`) and `X-Actor-Roles` (comma-separated `Role` names) parsed in `dependencies.py`.
   - Centralized exception handlers in `error_handlers.py`: `403` (`AuthorizationError`, `WorkflowOwnershipError`), `404` (`*NotFoundError`), `409` (`InvalidWorkflowTransitionError`, `*ConflictError`, `Duplicate*Error`, `*NotAllowedError`, `*AlreadyRecordedError`, `*DisabledError`, `*NotEligibleError`, `PluginResolutionError` conflict cases), `422` (`RequestValidationError` / invalid request input), `500` (unhandled technical error).
   - Resource groups: `/datasets`, `/dataset-versions`, `/plugins`, `/quality-gate-policies`, `/workflows` (`POST /workflows`, `POST /workflows/{id}/start`, `POST /workflows/{id}/run`, `GET /workflows/{id}`, `GET /workflows/{id}/stage`), `/review-tasks` (`GET /review-tasks`, `GET /review-tasks/{id}`, `POST /review-tasks/{id}/decisions`), `/provenance` (`/workflows/{id}`, `/models/{id}`, `/review-decisions/{id}`, `/audit-events`).
4. **CLI (`src/ai_lifecycle/cli/__main__.py` & `main.py`):**
   - `python -m ai_lifecycle.cli seed-demo [--domain primary-cv|secondary-detection|both]`
   - `python -m ai_lifecycle.cli run-workflow <workflow-id> [--actor-id <uuid>]`
   - `python -m ai_lifecycle.cli list-reviews`
   - `python -m ai_lifecycle.cli submit-review <review-task-id> --decision APPROVE|REJECT [--comment <text>] [--reviewer-id <uuid>]`
   - `python -m ai_lifecycle.cli provenance (--workflow-id <id> | --model-version-id <id> | --review-decision-id <id>)`
   - `python -m ai_lifecycle.cli verify`
5. **Mandatory E2E & Evaluation Dataset Split Suite (`tests/e2e/`):**
   - `test_p0_lifecycle_scenarios.py`:
     1. Happy path (`PrimaryCVPlugin`, preprocessing enabled, gate `PASS`, `REVIEWER` `APPROVE`) -> `APPROVED` + full 13-node provenance DAG.
     2. Human reject (`REVIEWER` `REJECT`) -> `REJECTED`.
     3. Domain validation `valid=false` (corrupt PGM/PNG / invalid manifest) -> `VALIDATION_FAILED` (zero downstream runs).
     4. Training technical failure -> `FAILED` (`TrainingRun=FAILED`, zero `ModelVersion`).
     5. Evaluation technical failure -> `FAILED` (`EvaluationRun=FAILED`, zero `EvaluationResult`, zero `QualityGateResult`).
     6. Quality Gate `FAIL` (threshold `0.999` not met) -> `GATE_FAILED` (`QualityGateResult=FAIL`, zero `ReviewTask`).
     7. Quality Gate technical failure (policy requires missing metric `nonexistent_metric`) -> `FAILED` (zero `QualityGateResult`).
     8. Quality Gate `PASS` + `ReviewTask` creation failure -> `FAILED` (`QualityGateResult=PASS` preserved, zero `ReviewTask`, never `WAITING_FOR_REVIEW`).
     9. `ReviewDecision` persistence failure -> remains `WAITING_FOR_REVIEW` and `ReviewTask=PENDING` with zero `ReviewDecision`, followed by successful retry -> `APPROVED`.
     10. Plugin disabled after `Workflow` start / validation before `TRAINING` (and before `EVALUATION`) -> capability does not start, `Workflow -> FAILED`.
     11. Terminal outcome (`GATE_FAILED` / `REJECTED` / `FAILED`) cannot reopen -> creating a **new `Workflow`** succeeds independently while historical `Workflow` provenance remains untouched.
     12. Evaluation dataset equal (`source_dataset_version_id == evaluation_dataset_version_id`, preprocessing enabled -> `EvaluationRun` uses `workflow.evaluation_dataset_version_id` and `PreparedDataArtifact`).
     13. Evaluation dataset distinct (`source_dataset_version_id != evaluation_dataset_version_id`, preprocessing enabled on source -> `EvaluationRun.evaluation_dataset_version_id == workflow.evaluation_dataset_version_id` and `EvaluationRun.prepared_data_artifact_id is None`).
     14. Secondary domain extension (`SecondaryDetectionPlugin` end-to-end `CREATED -> IN_PROGRESS -> WAITING_FOR_REVIEW -> APPROVED` + provenance DAG with zero Core changes).
   - `test_api_and_cli_e2e.py`: End-to-end HTTP `TestClient` workflow + CLI subprocess/entrypoint workflow covering `200/201/403/404/409/422` and non-500 negative business outcomes.

## 5. Exclusions

- Zero new dependencies in `pyproject.toml` or `uv.lock`; zero network/weight downloads; zero schema migrations.
- Final user/defense documentation (`README.md`, `docs/demo-guide.md`, `docs/testing.md`, `docs/technical-report.md`) belongs to `WP-05`.
- Zero access to `localhost:55432/ai_lifecycle`; zero Git stage/commit/push; `SECURITY HOLD ACTIVE`.

## 6. Modules, Interfaces, and Non-Overlapping Parallel Worker Slices

| Worker Slice | Owned Files (100% Disjoint) | Public Exports / Deliverable |
| --- | --- | --- |
| **`WP04-A` (`primary_cv` Plugin)** | `src/ai_lifecycle_plugins/primary_cv/{__init__,image_io,features,classifier,plugin}.py`, `tests/unit/test_primary_cv_plugin.py` | Phase XI binary PGM/PNG CV classification plugin & unit suite |
| **`WP04-B` (`secondary_detection` Plugin & Shared Contract Suite)** | `src/ai_lifecycle_plugins/secondary_detection/{__init__,image_io,boxes,detector,plugin}.py`, `tests/unit/test_secondary_detection_plugin.py`, `tests/contract/test_real_domain_plugins_contract.py` | Phase XII 2D bounding-box detection plugin, unit suite, and shared Domain Contract suite |
| **`WP04-C` (`WorkflowOrchestrator` & Stage Projection)** | `src/ai_lifecycle/workflow/{stage_projection,orchestrator,service,__init__}.py`, `tests/unit/test_workflow_orchestrator_and_stage.py` | Sequential in-process orchestrator, derived stage query, audit emission, and unit suite |
| **`WP04-D` (FastAPI Routers, CLI, AST Boundaries & 11+ E2E Suite)** | `src/ai_lifecycle/api/{__init__,main,dependencies,error_handlers,schemas}.py`, `src/ai_lifecycle/api/routers/*.py`, `src/ai_lifecycle/cli/{__init__,__main__,main,seed}.py`, `tests/unit/{test_api_routes,test_cli}.py`, `tests/architecture/test_p0_full_boundaries.py`, `tests/e2e/{__init__,test_p0_lifecycle_scenarios,test_api_and_cli_e2e}.py`, `docs/verification-evidence/WP-04/` | Thin HTTP API, CLI, full architecture AST boundaries, and live DB E2E qualification |

Note: `WP04-A`, `WP04-B` (plugin + unit tests), and `WP04-C` have 100% disjoint file ownership and run simultaneously at the start of Wave 4; `WP04-D` (and `test_real_domain_plugins_contract.py` across both plugins) integrates and runs full E2E verification once `WP04-A..C` complete.

## 7. Milestones & Operational Checklist

- [ ] **M1 — Parallel Plugin & Orchestrator Build (`WP04-A`, `WP04-B`, `WP04-C`):** Implement `primary_cv`, `secondary_detection`, and `WorkflowOrchestrator` + `stage_projection` concurrently with isolated unit tests.
- [ ] **M2 — Shared Contract Suite, Thin FastAPI Routers & CLI (`WP04-B` + `WP04-D`):** Verify both plugins through `test_real_domain_plugins_contract.py`, implement all 7 FastAPI router groups + error handlers, and implement `ai_lifecycle.cli` (`seed-demo`, `run-workflow`, `list-reviews`, `submit-review`, `provenance`, `verify`).
- [ ] **M3 — Architecture AST Guards & 14-Scenario E2E Suite (`WP04-D`):** Implement `test_p0_full_boundaries.py`, `test_p0_lifecycle_scenarios.py` (11 mandatory + 2 dataset split + secondary detection), and `test_api_and_cli_e2e.py` on `localhost:55432/ai_lifecycle_m2_test`.
- [ ] **M4 — Full Runner Verification & Early Code Freeze Evidence (`WP04-D`):** Run Ruff, strict `mypy`, full pytest, `verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'`, and `GOV-WS-001` checks; archive receipts in `docs/verification-evidence/WP-04/`.
- [ ] **M5 — Independent Swarm Review (`@reviewer`):** Obtain `PASS` / `PASS WITH NON-BLOCKING NOTES` from `@reviewer` before starting `WP-05`.

## 8. Acceptance Criteria and Definition of Done

1. Both `primary_cv` and `secondary_detection` operate on real binary PGM/PNG files using 100% Python 3.12 stdlib, persist artifacts through `LocalArtifactStore`, and pass the shared Domain Contract test suite.
2. Zero Core module imports `ai_lifecycle_plugins` or branches on `domain_type`/`plugin_id`; FastAPI and CLI layers never import `.models` or `.repository`.
3. All 11 mandatory E2E scenarios, both `source == eval` and `source != eval` scenarios, secondary domain extension E2E, HTTP status-mapping tests (`403`/`404`/`409`/`422`/`500` vs `200`/`201` business outcomes), and CLI commands pass on `localhost:55432/ai_lifecycle_m2_test`.
4. `pyproject.toml`, `uv.lock`, `.git/index`, and protected baselines are 100% unchanged; `@reviewer` issues a qualifying `PASS`.

## 9. Test Strategy

- **Unit (`tests/unit/`):** Binary PGM/PNG roundtrip + corrupt-header/CRC rejection, feature/box scaling determinism, classifier/detector numerical convergence, derived stage projection across all 9 display stages, orchestrator short-circuit stops, FastAPI error handler mappings, and CLI argument/JSON formatting.
- **Contract (`tests/contract/`):** Shared parameterized contract tests across `fake_demo`, `validation_only_demo`, `preprocessing_demo`, `primary_cv`, and `secondary_detection` (including contract-test fallback synthetic descriptors when invoked without staging context, plus real `LocalArtifactStore` staging tests).
- **Architecture (`tests/architecture/test_p0_full_boundaries.py`):** AST checks across all Core modules, `api/`, `cli/`, and `ai_lifecycle_plugins/`, including AST constant/attribute inspection forbidding `domain_type ==` or concrete plugin string branching in `src/ai_lifecycle/`.
- **E2E (`tests/e2e/`):** Live PostgreSQL (`ai_lifecycle_m2_test`) + `LocalArtifactStore` end-to-end execution of all 14 lifecycle, dataset-split, and extensibility scenarios plus HTTP `TestClient` and CLI workflows.

## 10. Migration and Recovery

- **Not applicable (zero schema changes):** `WP-04` operates strictly against `WP-03`'s reviewed Alembic head `d83e5a17c402`; `alembic check` and `verify.ps1` confirm zero model drift.

## 11. Impact & Conflict Analysis, Risks, and Open Questions

| Surface | Assessment & Disposition |
| --- | --- |
| **Requirements & authority** | Governed by `HD-01` ([ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md)) and `HD-02` ([ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md)). Compatible within grant. |
| **Dependency & lockfile stability** | 100% stdlib `struct` + `zlib` PNG/PGM codec eliminates any need for `Pillow`, `numpy`, `opencv`, or `torch`, keeping `pyproject.toml` and `uv.lock` untouched. |
| **Contract test compatibility** | Both new plugins support real `LocalArtifactStore` staging I/O in lifecycle execution and clean deterministic execution in isolated `DomainContract` unit/contract checks. |
| **Verification & recovery** | E2E tests isolate filesystem artifacts in per-test `tmp_path` `LocalArtifactStore` roots and clean up owned DB rows on `ai_lifecycle_m2_test`. |

## 12. Decisions and Rationale

- **Binary PGM (`P5`) + PNG (`struct`/`zlib`) stdlib codec:** Provides genuine multi-byte binary image decoding, scanline filtering, CRC-32 integrity checks, and spatial pixel arrays without external compiled wheels or Windows Application Control DLL blocks.
- **Separate `primary_cv` (image classification) and `secondary_detection` (2D bounding-box localization + IoU):** Demonstrates structurally distinct input annotations, model representations, evaluation metrics (`macro_f1` vs `mean_iou`/`detection_f1`), and declarative gate policies with zero Core modifications.

## 13. Progress

- [x] `2026-11-18`: Authored complete `WP-04` specification and ExecPlan under `HD-02`.
- [x] `2026-11-18`: Completed Wave 1 Independent Plan Review (`@reviewer` PASS).
- [x] `2026-11-19`: Executed M1–M4 implementation and E2E verification across disjoint slices `WP04-A..D`.
- [ ] Complete Wave 4 Independent Implementation Review (`@reviewer`).

## 14. Surprises & Discoveries

- FastAPI `TestClient` (bundled via `starlette`/`httpx` in the existing `.venv` or ASGI transport) should be verified at `WP04-D` start; if `httpx` is not installed in `.venv`, `WP04-D` can exercise the real ASGI app directly via pure stdlib ASGI scope/receive/send harness alongside route/dependency tests without adding any package to `pyproject.toml`!
- **Pure ASGI Test Harness & Mypy Strict Alignment:** Built pure stdlib async ASGI test harness in `tests/unit/test_api_routes.py` and `tests/e2e/test_api_and_cli_e2e.py` requiring zero extra dependencies. All test fixtures and functions strictly annotated (`-> None`) complying with `pyproject.toml` strict type-checking.

## 15. Verification Results & Review Status

- **Static Checks:** `PASS (exit 0)` — `ruff check src migrations tests` (0 errors), `ruff format --check src migrations tests` (207 files), `mypy src migrations tests` (0 errors in 207 files), `alembic heads` (`d83e5a17c402 (head)`).
- **Unit / Contract / Architecture Suites:** `PASS (exit 0)` — 209 passed, 1 skipped in 12.13s (`pytest-wp04-unit-contract-arch.log`).
- **Full E2E Qualification Suite:** `PASS (exit 0)` — 17 passed in 37.11s (`pytest-e2e.log`) on `localhost:55432/ai_lifecycle_m2_test`.
- **Database Safety & Postflight State:** 16 public tables at 0 rows (`db-postflight.json`).
- **Governance Postflight:** `PASS (exit 0)` — `scripts/check_agent_state.py --json` (`governance-postflight.json`).
- **Preservation Verification:** Branch `main`, HEAD `1b8c384494cf043421315e8a7e1de50e6f033283`, `staged_diff_count = 0`, `.git/index` and `.git/config` exact SHA-256 match, 100% byte-for-byte preservation (`preservation.json`).
- **Review / approval status:** Wave 4 Independent Implementation Review `READY_FOR_REVIEW` (`@reviewer`); Human Acceptance reserved for P3 Terminal `READY_FOR_REVIEW` stop after `WP-05`; Git commit unauthorized (`SECURITY HOLD ACTIVE`).

## 16. Outcomes & Retrospective / Final Handoff

- **Achieved:** Complete real Computer Vision classification (`primary_cv`), 2D bounding-box detection (`secondary_detection`), `LocalArtifactStore`, `WorkflowOrchestrator`, derived stage projection, thin FastAPI routers, stdlib argparse CLI, AST architecture boundary enforcement, and 14 lifecycle/extensibility E2E scenarios.
- **Handoff:** Handed off to `@reviewer` for Wave 4 Independent Implementation Review. Upon reviewer `PASS`, swarm advances to `WP-05` (Hardening, Full Lifecycle Integration Demonstration & Final Summary Report).
