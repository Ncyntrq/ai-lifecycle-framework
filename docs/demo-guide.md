# Reproducible Demonstration Guide — AI Lifecycle Management Framework

![Status](https://img.shields.io/badge/Status-Defense--Ready-success.svg)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791.svg)](https://www.postgresql.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)

> **SE121 Graduation Project (Đồ án 1 - Software Engineering)**
> **Topic:** Domain-Extensible AI Lifecycle Management Framework for Computer Vision & Beyond
> **Purpose:** Step-by-step, copy-pasteable PowerShell demonstration script for evaluators, examiners, and software engineers to verify 100% of framework capabilities across CLI and REST API interfaces.

---

## 1. Demonstration Overview & System Architecture

This guide provides end-to-end, reproducible procedures to demonstrate:

1. **Primary CV Image Classification Pipeline (`primary_cv_v1_0_1`, active `v1.0.1` default):** Hardened binary PGM/PNG ingestion, dataset confinement, pixel luminance normalization, grid spatial feature extraction, linear classifier training, accuracy/macro-F1 quality gate, and human review approval (immutable `v1.0.0` in `primary_cv` remains preserved for historical pinned workflows).
2. **Secondary 2D Object Detection Pipeline (`secondary_detection_v1_0_2`, active `v1.0.2` default):** Hardened binary PGM/PNG images with bounding boxes, dataset confinement, spatial geometry validation, IoU computation, per-class Non-Maximum Suppression (NMS), integral-image template detector training, mean IoU/detection-F1 quality gate, and human review approval (immutable `v1.0.0` in `secondary_detection` and `v1.0.1` in `secondary_detection_v1_0_1` remain preserved for historical pinned workflows).
3. **Negative Business Outcomes & Lifecycle Invariants:**
   - **`GATE_FAILED` & New Attempt Invariant:** Demonstrating deterministic quality gate rejection on strict thresholds, zero review task creation, terminal state sealing, and initiating a new `Workflow` instance to retry.
   - **`REJECTED` Human Review:** Demonstrating explicit human rejection of an otherwise gate-compliant model candidate.
   - **`VALIDATION_FAILED` Corrupt Ingestion:** Demonstrating pre-execution domain validation rejection on malformed inputs, halting execution before preprocessing or training runs are invoked.
4. **Lifecycle Provenance:** Reconstructing the graph linking dataset versions, plugins, preprocessing operations, training runs, model versions, evaluation metrics, quality gates, and reviews.
5. **FastAPI REST API Walkthrough:** Executing full lifecycle operations over HTTP via PowerShell `Invoke-RestMethod`.

---

## 2. Prerequisites & Environment Setup

Open a fresh PowerShell 5.1 or 7 session on Windows at the repository root. Follow
[README setup](../README.md#5-getting-started--setup) through schema parity,
including the isolated Compose project and its new database volume.
Keep this shell open and run sections 2–6 in order. Later steps reuse IDs and
the manifest from the earlier steps. Use the same `.env` for the CLI and API.
Process-local values for `DATABASE_URL`, `APP_ENV`, or `ARTIFACT_ROOT` override
the file. The manual walkthrough does not require pytest target guard variables.

### Check the CLI and configured environment

```powershell
uv run --no-sync python -m ai_lifecycle.cli --help
uv run --no-sync python -m ai_lifecycle.cli verify
```

Expected Output (read-only `os.lstat()` `ARTIFACT_ROOT` check, `SELECT 1` + Alembic head parity, and active `primary_cv_v1_0_1` / `secondary_detection_v1_0_2` loading):
```json
{
  "status": "PASS",
  "diagnostics": {
    "artifact_root": "var\\artifacts",
    "artifact_root_accessible": true,
    "database_connected": true,
    "alembic_current": [
      "d83e5a17c402"
    ],
    "alembic_expected_heads": [
      "d83e5a17c402"
    ],
    "alembic_head": "d83e5a17c402",
    "schema_current": true,
    "primary_cv_loaded": true,
    "secondary_detection_loaded": true
  }
}
```

---

## 3. Walkthrough 1: Primary Computer Vision Classification (CLI)

This walkthrough exercises the Primary CV classification domain plugin ([src/ai_lifecycle_plugins/primary_cv_v1_0_1](../src/ai_lifecycle_plugins/primary_cv_v1_0_1), `v1.0.1`, entrypoint `python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin`, active `seed-demo`/`verify` default; immutable `v1.0.0` remains preserved in [src/ai_lifecycle_plugins/primary_cv](../src/ai_lifecycle_plugins/primary_cv)) from initial dataset seeding through human approval and provenance graph inspection.

### Step 3.1: Seed Demo Dataset, Plugin, Policy & Workflow
Run `seed-demo` for `primary-cv`. Under `W2E-D4` (Option A), `seed-demo` validates the active plugin (`ACTIVE`/`VALID`/hash/ref) and policy fail-closed BEFORE writing demo files atomically under `ARTIFACT_ROOT`. By default, rerunning `seed-demo` is **idempotent**: it reuses the seeded `Dataset`, `DatasetVersion`, `PluginRegistration`, `QualityGatePolicy`, and an existing matching `CREATED` `Workflow` (returning the same `workflow_id`). Pass `--new-workflow` when you want a fresh `CREATED` `Workflow` attempt while still reusing the seeded dataset, version, plugin, and policy:

```powershell
# Default idempotent seed (reuses any matching CREATED Workflow if re-run):
$seedJson = uv run --no-sync python -m ai_lifecycle.cli seed-demo --domain primary-cv
$seed = $seedJson | ConvertFrom-Json
$seed.seeded.primary_cv | Format-List

# Optional: force a fresh CREATED Workflow attempt while reusing dataset/plugin/policy:
# $seedJson = uv run --no-sync python -m ai_lifecycle.cli seed-demo --domain primary-cv --new-workflow
```

Example JSON Output:
```json
{
  "status": "SUCCESS",
  "seeded": {
    "primary_cv": {
      "domain": "primary-cv",
      "dataset_id": "038bfdca-8a91-4cf1-88fc-8f77174dbf7a",
      "dataset_version_id": "848e0fe9-3bfd-429a-bf19-7b3bb2120015",
      "plugin_registration_id": "1dbbe727-4f51-4155-9003-f39b1a2f6dc4",
      "quality_gate_policy_id": "d0442371-2b02-4fc4-9ca5-e55541629853",
      "workflow_id": "9369da89-c4ee-4ce4-82a9-7cff9d443f11"
    }
  }
}
```

Store the workflow ID for the next steps:
```powershell
$primaryWfId = $seed.seeded.primary_cv.workflow_id
Write-Host "Primary CV Workflow ID: $primaryWfId"
```

### Step 3.2: Run the Workflow Orchestrator
Execute the coarse-grained `WorkflowOrchestrator` (runs with least-privilege `Role.ML_ENGINEER`; exits `0` on `WAITING_FOR_REVIEW` and negative business outcomes `VALIDATION_FAILED`/`GATE_FAILED`/`APPROVED`/`REJECTED`, and exits **`1`** on technical `WorkflowState.FAILED` while still printing structured JSON to stdout):

```powershell
uv run --no-sync python -m ai_lifecycle.cli run-workflow $primaryWfId
```

Expected Output:
```json
{
  "workflow_id": "9369da89-c4ee-4ce4-82a9-7cff9d443f11",
  "final_state": "WAITING_FOR_REVIEW",
  "stage_reached": "WAITING_FOR_REVIEW",
  "error_info": null
}
```

#### Under the Hood: The 6-Stage Orchestration Pipeline
Each stage coordinator uses short database transactions, releasing them before
calling a plugin.

1. Validation loads `primary-cv-classifier` and checks the PGM images and sample
   labels. It records a `ValidationResult` with `valid=true`.
2. Preprocessing normalizes pixels and extracts grid luminance features. It
   seals an artifact under `ARTIFACT_ROOT` and records a `PreparedDataArtifact`.
3. Training fits a linear classifier, seals the model weights and registers a
   `ModelVersion`.
4. Evaluation records `accuracy = 1.0` and `macro_f1 = 1.0` for the demo samples.
5. The policy compares both metrics to `0.80` and records
   `QualityGateResult(decision=PASS)`.
6. Human review creation records a pending `ReviewTask` and moves the workflow
   to `WAITING_FOR_REVIEW`.

### Step 3.3: Inspect Pending Review Tasks
Query pending human governance reviews (`--limit` accepts `1..1000`, default `100`, and safely serializes nested metadata):

```powershell
$reviewsJson = uv run --no-sync python -m ai_lifecycle.cli list-reviews
$reviews = $reviewsJson | ConvertFrom-Json
$reviews.reviews | Format-Table id, quality_gate_result_id, status, created_at
```

Find the pending task for this workflow by its provenance ID:
```powershell
$pendingDag = uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $primaryWfId | ConvertFrom-Json
$reviewTaskId = ($reviews.reviews | Where-Object id -eq $pendingDag.review_task.id).id
if (-not $reviewTaskId) { throw "No pending review task for $primaryWfId" }
Write-Host "Review Task ID: $reviewTaskId"
```

### Step 3.4: Submit Human Review Approval
Submit a human review decision with an audit comment (`--reviewer-id` defaults to dedicated reviewer UUID `22222222-2222-2222-2222-222222222222`, distinct from seeded workflow initiator `11111111-1111-1111-1111-111111111111`):

```powershell
uv run --no-sync python -m ai_lifecycle.cli submit-review $reviewTaskId --decision APPROVE --comment "Classifier accuracy and macro F1 validated for production candidate."
```

Expected Output:
```json
{
  "status": "SUCCESS",
  "workflow_id": "9369da89-c4ee-4ce4-82a9-7cff9d443f11",
  "workflow_state": "APPROVED",
  "review_task_id": "f5195b64-8ee1-477d-bbce-13833b9f3944",
  "decision": "APPROVE",
  "decided_at": "2026-11-19T06:55:00+00:00"
}
```

The workflow state has atomically transitioned to terminal **`APPROVED`**.

### Step 3.5: Reconstruct Workflow Provenance
Query the immutable provenance DAG starting from the workflow root (`provenance` emits ASCII-safe JSON via `ensure_ascii=True`, preventing Windows console encoding errors on non-ASCII review comments):

```powershell
uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $primaryWfId
```

The approved workflow returns 15 populated fields. The demo uses the same
dataset version for the source and evaluation slots.
- **`workflow`**: State `APPROVED`, source/eval dataset IDs, lifecycle configuration.
- **`source_dataset_version`**: Manifest URI, SHA-256 content identity.
- **`evaluation_dataset_version`**: Manifest URI, SHA-256 content identity.
- **`plugin_registration`**: Plugin ID `primary-cv-classifier`, version `1.0.1`, capabilities.
- **`quality_gate_policy`**: Policy ID `primary-cv-default-gate`, version `1.0.1`, conditions (`accuracy >= 0.80`, `macro_f1 >= 0.80`).
- **`validation_result`**: `valid: true`, empty violations.
- **`preprocessing_operation`**: Operation parameters, status `SUCCEEDED`.
- **`prepared_data_artifact`**: Sealed artifact storage reference, SHA-256 digest, `metadata.byte_length`.
- **`training_run`**: Algorithm parameters, start/end timestamps, status `SUCCEEDED`.
- **`model_version`**: Sealed model weights artifact URI, SHA-256 digest, metadata.
- **`evaluation_run`**: Evaluation dataset version reference, `started_at` and `completed_at` timestamps.
- **`evaluation_result`**: Evaluated metrics: `{"accuracy": 1.0, "macro_f1": 1.0, "precision": 1.0, "recall": 1.0}`.
- **`quality_gate_result`**: Decision `PASS`, condition results.
- **`review_task`**: Review task status `COMPLETED`.
- **`review_decision`**: Decision `APPROVE`, reviewer actor UUID, timestamp, comment.

You can also reconstruct the provenance DAG starting from the ModelVersion or ReviewDecision:
```powershell
$primaryDag = uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $primaryWfId | ConvertFrom-Json
uv run --no-sync python -m ai_lifecycle.cli provenance --model-version-id $primaryDag.model_version.id
uv run --no-sync python -m ai_lifecycle.cli provenance --review-decision-id $primaryDag.review_decision.id
```

---

## 4. Walkthrough 2: Secondary 2D Object Detection (CLI)

This walkthrough proves the **Domain-Extensible** capability of the framework by onboarding a completely different computer vision modality—2D bounding-box object detection ([src/ai_lifecycle_plugins/secondary_detection_v1_0_2](../src/ai_lifecycle_plugins/secondary_detection_v1_0_2), `v1.0.2`, entrypoint `python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin`, active `seed-demo`/`verify` default)—with zero Core code changes! Note: the immutable `v1.0.0` (`python://ai_lifecycle_plugins.secondary_detection:plugin` in [src/ai_lifecycle_plugins/secondary_detection](../src/ai_lifecycle_plugins/secondary_detection)) and `v1.0.1` (`python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` in [src/ai_lifecycle_plugins/secondary_detection_v1_0_1](../src/ai_lifecycle_plugins/secondary_detection_v1_0_1)) releases remain preserved byte-for-byte for historical pinned workflows.

### Step 4.1: Seed Secondary Detection Environment
As with `primary-cv`, rerunning `seed-demo --domain secondary-detection` reuses an existing matching `CREATED` `Workflow` by default (`--new-workflow` creates a fresh `CREATED` attempt while reusing dataset/version/plugin/policy):
```powershell
$seedDetJson = uv run --no-sync python -m ai_lifecycle.cli seed-demo --domain secondary-detection
$seedDet = $seedDetJson | ConvertFrom-Json
$detWfId = $seedDet.seeded.secondary_detection.workflow_id
Write-Host "Secondary Detection Workflow ID: $detWfId"
```

The seeded dataset contains 32x32 binary PGM images annotated with spatial bounding boxes:
```json
{
  "sample_id": "s-0",
  "image_ref": "images/img_0.pgm",
  "boxes": [
    { "x_min": 4, "y_min": 4, "x_max": 16, "y_max": 16, "class_label": "target" }
  ]
}
```

### Step 4.2: Run Detection With the Default Policy
Run the workflow orchestrator on the object detection workflow:

```powershell
uv run --no-sync python -m ai_lifecycle.cli run-workflow $detWfId
```

Expected Output:
```json
{
  "workflow_id": "b328741e-355a-4e20-80a6-f28ca7b963e7",
  "final_state": "GATE_FAILED",
  "stage_reached": "QUALITY_GATE",
  "error_info": null
}
```

#### Under the Hood: Object Detection Pipeline Execution
1. **Validation:** Checks spatial coordinates (`x_min < x_max`, `y_min < y_max`, bounds within image dimensions), format, and class names.
2. **Preprocessing:** Resizes images to standardized detector dimension and scales bounding-box coordinates proportionally to resized pixel coordinates (default `64x64`). Writes sealed prepared dataset artifact.
3. **Training:** Fits 2D template detector, learns anchor box dimensions and class confidence thresholds. Seals trained detector artifact (`LocalArtifactStore`).
4. **Evaluation:** Computes bounding-box Intersection-over-Union (IoU) across test samples, applies Non-Maximum Suppression (NMS) to eliminate duplicate detections, and calculates `mean_iou` and `detection_f1`.
5. **Quality Gate:** The two seeded samples produce `mean_iou = 0.597173` and
   `detection_f1 = 0.105263` against default thresholds `0.65` and `0.75`.
6. **Governance:** The default attempt ends at `GATE_FAILED` with no review task.

### Step 4.3: Create a New Detection Attempt for the Review Demo

The final clean-checkout rehearsal verified a separate `mean_iou >= 0.50` demo policy. This policy
demonstrates the review mechanics using the two synthetic samples.

```powershell
$defaultDetDag = uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $detWfId | ConvertFrom-Json
if ($defaultDetDag.workflow.state -ne "GATE_FAILED" -or $defaultDetDag.review_task) {
    throw "Expected the default detection attempt to fail the gate with no review task."
}

$detReviewWfId = (@'
import sys
from uuid import UUID

from ai_lifecycle.cli.seed import DEFAULT_SEEDED_ACTOR
from ai_lifecycle.domain_contract import ComparisonOperator, QualityGateCondition
from ai_lifecycle.evaluation.schemas import RegisterQualityGatePolicyCommand
from ai_lifecycle.evaluation.service import QualityGatePolicyCommandService
from ai_lifecycle.infrastructure.database import get_session_factory
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, LifecycleConfig
from ai_lifecycle.workflow.service import WorkflowCommandService

dataset_id, plugin_id, prior_id = map(UUID, sys.argv[1:])
with get_session_factory()() as session, session.begin():
    policy = QualityGatePolicyCommandService(session).register_policy(
        RegisterQualityGatePolicyCommand(
            policy_key="secondary-detection-defense-demo",
            version="1.0.0",
            source_plugin_registration_id=plugin_id,
            conditions=(QualityGateCondition(
                metric="mean_iou",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.50,
            ),),
        ),
        DEFAULT_SEEDED_ACTOR,
    )
    workflow = WorkflowCommandService(session).create_workflow(
        CreateWorkflowCommand(
            source_dataset_version_id=dataset_id,
            evaluation_dataset_version_id=dataset_id,
            plugin_registration_id=plugin_id,
            quality_gate_policy_id=policy.id,
            lifecycle_config=LifecycleConfig(
                validation_config={}, preprocessing_config={},
                training_config={}, evaluation_config={},
            ),
            metadata={"prior_failed_workflow_id": str(prior_id)},
        ),
        DEFAULT_SEEDED_ACTOR,
    )
    workflow_id = workflow.id
print(workflow_id)
'@ | uv run --no-sync python -B - $seedDet.seeded.secondary_detection.dataset_version_id $seedDet.seeded.secondary_detection.plugin_registration_id $detWfId)
if ($LASTEXITCODE -ne 0 -or -not $detReviewWfId) { throw "Could not create the detection demo attempt." }

$detRun = uv run --no-sync python -m ai_lifecycle.cli run-workflow $detReviewWfId | ConvertFrom-Json
$detRun
if ($detRun.final_state -ne "WAITING_FOR_REVIEW") { throw "Detection demo attempt did not reach review." }
```

### Step 4.4: Submit Approval and Inspect Provenance

```powershell
$detPending = uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $detReviewWfId | ConvertFrom-Json
$detReviewTaskId = $detPending.review_task.id
if (-not $detReviewTaskId) { throw "No pending detection review task." }

uv run --no-sync python -m ai_lifecycle.cli submit-review $detReviewTaskId --decision APPROVE --comment "Detector meets the synthetic demo policy."

uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $detReviewWfId
```

Expect `APPROVED` and `review_decision.decision = APPROVE` for `$detReviewWfId`.

---

## 5. Walkthrough 3: Negative Business Outcomes & Invariants

A key architectural strength of this framework is its principled distinction between **technical crashes** (unhandled exceptions leading to `FAILED`) and **negative business outcomes** (`VALIDATION_FAILED`, `GATE_FAILED`, `REJECTED`). Negative outcomes are first-class, expected lifecycle events.

### Case A: Quality Gate Failure (`GATE_FAILED`) & The "New Attempt" Invariant
What happens when a trained model fails the quality gate?
- The model was trained successfully, but its evaluation metrics do not satisfy policy thresholds.
- The workflow transitions directly to terminal **`GATE_FAILED`**.
- **Crucial Invariant:** ZERO `ReviewTask` is created! Human reviewers are never asked to review substandard models.
- **Immutability Invariant:** Once in `GATE_FAILED`, the workflow cannot be restarted or mutated. A *new* workflow instance must be registered.

#### Executing the Rehearsal via Python SDK
Run the following block with the dataset and plugin from step 3.1. The policy
requires `accuracy > 1.0`, so the seeded classifier's perfect score still fails
the gate. The retry pins the standard policy from step 3.1.

```powershell
$caseA = (@'
import json
import sys
import uuid
from ai_lifecycle.infrastructure.database import get_session_factory
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrator
from ai_lifecycle.workflow.validation import DomainValidationCoordinator
from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.review import HumanReviewCoordinator
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
from ai_lifecycle.workflow.service import WorkflowCommandService
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, LifecycleConfig, WorkflowState
from ai_lifecycle.evaluation.service import QualityGatePolicyCommandService
from ai_lifecycle.evaluation.schemas import RegisterQualityGatePolicyCommand
from ai_lifecycle.domain_contract import QualityGateCondition, ComparisonOperator, CombinationRule

settings = get_settings()
store = LocalArtifactStore(settings.artifact_root)
factory = get_session_factory()
actor = ActorContext(actor_id=uuid.UUID('11111111-1111-1111-1111-111111111111'), roles=frozenset({Role.ML_ENGINEER, Role.ADMIN}))

ver_id, reg_id, std_policy_id = map(uuid.UUID, sys.argv[1:])

# Register an impossible threshold for accuracy on a scale from 0 to 1.
with factory() as session, session.begin():
    policy_svc = QualityGatePolicyCommandService(session)
    strict_policy = policy_svc.register_policy(RegisterQualityGatePolicyCommand(
        policy_key='strict-impossible-gate',
        version='1.0.0',
        source_plugin_registration_id=reg_id,
        conditions=(QualityGateCondition(metric='accuracy', operator=ComparisonOperator.GREATER_THAN, threshold=1.0),),
        combination_rule=CombinationRule.ALL,
        metadata={'purpose': 'demo-gate-fail'},
    ), actor)
    strict_policy_id = strict_policy.id

    # 3. Create workflow with strict policy
    wf_svc = WorkflowCommandService(session)
    wf_strict = wf_svc.create_workflow(CreateWorkflowCommand(
        source_dataset_version_id=ver_id,
        evaluation_dataset_version_id=ver_id,
        plugin_registration_id=reg_id,
        quality_gate_policy_id=strict_policy_id,
        lifecycle_config=LifecycleConfig(validation_config={}, training_config={}, evaluation_config={}, preprocessing_config={}),
        metadata={'demo': 'strict-gate-failure'}
    ), actor)
    strict_wf_id = wf_strict.id

# 4. Run strict workflow -> Observe GATE_FAILED
# (`audit_service` kwarg is kept backward-compatible; all 28/28 AuditEventTypes are emitted atomically inside Core services/coordinators with lock-free start)
orchestrator = WorkflowOrchestrator(
    session_factory=factory,
    validation_coordinator=DomainValidationCoordinator(factory),
    preprocessing_coordinator=SourcePreprocessingCoordinator(factory, store),
    training_coordinator=ModelTrainingCoordinator(factory, store),
    evaluation_coordinator=ModelEvaluationCoordinator(factory, store),
    human_review_coordinator=HumanReviewCoordinator(factory),
    audit_service=AuditCommandService,
)

outcome = orchestrator.run_until_review_or_terminal(strict_wf_id, actor)
assert outcome.final_state == WorkflowState.GATE_FAILED, f'Expected GATE_FAILED, got {outcome.final_state}'
with factory() as session:
    assert ProvenanceQueryService(session).get_workflow_provenance(strict_wf_id).review_task is None

# 5. RETRY: Create a NEW Workflow Attempt (One Workflow = One Attempt)
with factory() as session, session.begin():
    wf_svc = WorkflowCommandService(session)
    wf_retry = wf_svc.create_workflow(CreateWorkflowCommand(
        source_dataset_version_id=ver_id,
        evaluation_dataset_version_id=ver_id,
        plugin_registration_id=reg_id,
        quality_gate_policy_id=std_policy_id, # Standard policy (0.80)
        lifecycle_config=LifecycleConfig(validation_config={}, training_config={}, evaluation_config={}, preprocessing_config={}),
        metadata={'demo': 'retry-after-gate-failure', 'prior_failed_workflow_id': str(strict_wf_id)}
    ), actor)
    retry_wf_id = wf_retry.id

outcome_retry = orchestrator.run_until_review_or_terminal(retry_wf_id, actor)
assert outcome_retry.final_state == WorkflowState.WAITING_FOR_REVIEW
assert retry_wf_id != strict_wf_id
print(json.dumps({
    "first_workflow_id": str(strict_wf_id),
    "first_state": outcome.final_state.value,
    "retry_workflow_id": str(retry_wf_id),
    "retry_state": outcome_retry.final_state.value,
}))
'@ | uv run --no-sync python -B - $seed.seeded.primary_cv.dataset_version_id $seed.seeded.primary_cv.plugin_registration_id $seed.seeded.primary_cv.quality_gate_policy_id) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or -not $caseA.retry_workflow_id) { throw "Case A failed." }
$caseA
```

Expect `first_state = GATE_FAILED`, `retry_state = WAITING_FOR_REVIEW`, and
different workflow IDs.

### Case B: Human Review Rejection (`REJECTED`)
When a model passes the quality gate, human reviewers maintain ultimate deployment authority. If the reviewer rejects the model candidate:

```powershell
# Pick the retry workflow created above in WAITING_FOR_REVIEW
$retryDag = uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $caseA.retry_workflow_id | ConvertFrom-Json
$reviewTaskId = $retryDag.review_task.id
if (-not $reviewTaskId) { throw "No pending review task for the retry workflow." }

# Submit REJECT decision
uv run --no-sync python -m ai_lifecycle.cli submit-review $reviewTaskId --decision REJECT --comment "Model rejected due to out-of-distribution distribution shift observed in canary evaluation."
```

Expected Output:
```json
{
  "status": "SUCCESS",
  "workflow_id": "...",
  "workflow_state": "REJECTED",
  "review_task_id": "...",
  "decision": "REJECT",
  "decided_at": "..."
}
```

The workflow transitions to terminal **`REJECTED`**. The rejection is permanently preserved in the `ReviewDecision` table, audit event log, and provenance graph.

### Case C: Dataset Validation Failure (`VALIDATION_FAILED`)
If raw input data violates domain constraints (e.g. malformed PGM header, missing required classes, corrupted raster bytes):

```powershell
$corruptCase = (@'
import uuid, json, hashlib, sys
from ai_lifecycle.infrastructure.database import get_session_factory
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset.service import DatasetCommandService
from ai_lifecycle.dataset.schemas import RegisterDatasetCommand, CreateDatasetVersionCommand
from ai_lifecycle.workflow.service import WorkflowCommandService
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, LifecycleConfig, WorkflowState
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrator
from ai_lifecycle.workflow.validation import DomainValidationCoordinator
from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.review import HumanReviewCoordinator
from ai_lifecycle.audit_provenance.service import AuditCommandService

settings = get_settings()
store = LocalArtifactStore(settings.artifact_root)
factory = get_session_factory()
actor = ActorContext(actor_id=uuid.UUID('11111111-1111-1111-1111-111111111111'), roles=frozenset({Role.ML_ENGINEER, Role.ADMIN}))

plugin_reg_id, policy_id = map(uuid.UUID, sys.argv[1:])

# 2. Write an intentionally corrupted PGM dataset (invalid magic bytes 'XX')
corrupt_dir = store.root / 'datasets' / 'corrupt_demo'
corrupt_dir.mkdir(parents=True, exist_ok=True)
images_dir = corrupt_dir / 'images'
images_dir.mkdir(exist_ok=True)
(images_dir / 'bad.pgm').write_bytes(b'INVALID_HEADER_DATA_NOT_PGM\n')

manifest = {
    'schema': 'primary-cv-v1',
    'classes': ['class_a'],
    'samples': [{'sample_id': 'bad-0', 'label': 'class_a', 'image_ref': 'images/bad.pgm'}]
}
manifest_bytes = json.dumps(manifest).encode('utf-8')
(corrupt_dir / 'manifest.json').write_bytes(manifest_bytes)
content_id = hashlib.sha256(manifest_bytes).hexdigest()

with factory() as session, session.begin():
    ds_svc = DatasetCommandService(session)
    ds = ds_svc.register_dataset(RegisterDatasetCommand(name='corrupt-dataset', description='Corrupted test dataset'), actor)
    ver = ds_svc.create_dataset_version(CreateDatasetVersionCommand(
        dataset_id=ds.id, manifest_ref=str((corrupt_dir / 'manifest.json').resolve()), content_identity=content_id
    ), actor)

    wf_svc = WorkflowCommandService(session)
    wf = wf_svc.create_workflow(CreateWorkflowCommand(
        source_dataset_version_id=ver.id,
        evaluation_dataset_version_id=ver.id,
        plugin_registration_id=plugin_reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config=LifecycleConfig(validation_config={}, training_config={}, evaluation_config={}, preprocessing_config={}),
        metadata={'test': 'corrupt-validation'}
    ), actor)
    corrupt_wf_id = wf.id

orchestrator = WorkflowOrchestrator(
    session_factory=factory,
    validation_coordinator=DomainValidationCoordinator(factory),
    preprocessing_coordinator=SourcePreprocessingCoordinator(factory, store),
    training_coordinator=ModelTrainingCoordinator(factory, store),
    evaluation_coordinator=ModelEvaluationCoordinator(factory, store),
    human_review_coordinator=HumanReviewCoordinator(factory),
    audit_service=AuditCommandService,
)

outcome = orchestrator.run_until_review_or_terminal(corrupt_wf_id, actor)
assert outcome.final_state == WorkflowState.VALIDATION_FAILED
print(json.dumps({'workflow_id': str(corrupt_wf_id), 'state': outcome.final_state.value}))
'@ | uv run --no-sync python -B - $seed.seeded.primary_cv.plugin_registration_id $seed.seeded.primary_cv.quality_gate_policy_id) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $corruptCase.state -ne 'VALIDATION_FAILED') { throw 'Corrupt input did not fail validation.' }
$corruptDag = uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $corruptCase.workflow_id | ConvertFrom-Json
if ($corruptDag.validation_result.valid -ne $false -or -not $corruptDag.validation_result.violations -or $corruptDag.training_run -or $corruptDag.review_task) {
    throw 'Unexpected provenance for corrupt input.'
}
$corruptCase
$corruptDag.validation_result.violations
```

Expect `VALIDATION_FAILED` and at least one recorded validation violation.

The workflow's provenance records the PGM decode failure under
`validation_result.violations`. Training, evaluation, and review are absent.

---

## 6. Walkthrough 4: FastAPI REST API Interactive Walkthrough

In this section, you will start the FastAPI HTTP server and execute the entire lifecycle using standard HTTP requests.

### Step 6.1: Start the FastAPI Server in a Background Process
Use this block in the same shell after the CLI walkthroughs. If port `8000`
is in use, set `$apiPort = 18080` before running the block and use a free port.

```powershell
if (-not $apiPort) { $apiPort = 8000 }
$baseUrl = "http://127.0.0.1:$apiPort"
$artifactRoot = uv run --no-sync python -c "from ai_lifecycle.infrastructure.config import get_settings; print(get_settings().artifact_root.resolve())"
$python = (Resolve-Path ".venv\Scripts\python.exe").Path
$serverLog = Join-Path $artifactRoot "uvicorn.stderr.log"
$serverProcess = Start-Process -FilePath $python -WindowStyle Hidden -PassThru `
    -ArgumentList "-m", "uvicorn", "ai_lifecycle.api.main:app", "--host", "127.0.0.1", "--port", "$apiPort" `
    -RedirectStandardError $serverLog -RedirectStandardOutput (Join-Path $artifactRoot "uvicorn.stdout.log")
$health = $null
for ($attempt = 0; $attempt -lt 30 -and -not $health; $attempt++) {
    if ($serverProcess.HasExited) { throw "Uvicorn exited. See $serverLog" }
    try {
        $health = Invoke-RestMethod -Uri "$baseUrl/health" -TimeoutSec 2 -ErrorAction Stop
    } catch {
        Start-Sleep -Seconds 1
    }
}
if ($serverProcess.HasExited -or $health.status -ne "ok" -or $health.environment -ne "test") {
    throw "The test API is not ready. See $serverLog"
}
$health | ConvertTo-Json
```

Expected Output:
```json
{
  "status": "ok",
  "environment": "test"
}
```

Next, verify database connectivity and Alembic schema parity against the public **`GET /ready`** readiness probe (no actor headers required; executes `SELECT 1` first inside `SET TRANSACTION READ ONLY` before checking `alembic_version`, returning HTTP `200` with `status: "ready"` or HTTP `503` with `status: "not_ready"` when the DB is unavailable or schema has drifted):

```powershell
$ready = Invoke-RestMethod -Uri "$baseUrl/ready" -TimeoutSec 5 -ErrorAction Stop
if ($ready.status -ne "ready" -or -not $ready.schema_current) {
    throw "The API database readiness check failed. See $serverLog"
}
$ready | ConvertTo-Json
```

Expected Output:
```json
{
  "status": "ready",
  "database": "ok",
  "alembic_current": [
    "d83e5a17c402"
  ],
  "alembic_heads": [
    "d83e5a17c402"
  ],
  "schema_current": true
}
```

### Step 6.2: Complete HTTP REST API Lifecycle Script
Run the following PowerShell script to execute registration, dataset versioning, plugin setup, workflow execution, stage derivation, review submission, and provenance retrieval purely via HTTP:

All **28 business routes** (`11` `POST` and all `17` business `GET` endpoints) require `X-Actor-Id` and `X-Actor-Roles` headers (`Depends(get_current_actor)` under `W2E-D1` Option A); only `GET /health` and `GET /ready` are public. Missing or malformed actor headers return HTTP `422 Unprocessable Entity` (`ErrorResponse`). In addition, `POST /review-tasks/{id}/decisions` enforces `Role.REVIEWER` strictly before any DB lookup (closing the 404 existence oracle), and read-only `GET` sessions roll back cleanly without unnecessary commits.

The readiness checks make this walkthrough deterministic on the current
environment. After HTTP 201, a GET must confirm the new resource before
a dependent request runs. The poll window is ten seconds and each GET has
a two-second timeout. The probe retries HTTP 404 and stops on other HTTP errors.

The loopback demo supplies test identities directly. A deployed API receives these
headers from the trusted gateway described in the [technical report](technical-report.md#24-gateway-authentication-offloading-and-domain-rbac).

```powershell
function Wait-DemoResource {
    param(
        [Parameter(Mandatory = $true)][string]$Uri,
        [Parameter(Mandatory = $true)][string]$ExpectedId,
        [Parameter(Mandatory = $true)][hashtable]$Headers,
        [string]$ExpectedState,
        [int]$TimeoutSeconds = 10
    )

    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    while ($timer.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
        try {
            $resource = Invoke-RestMethod -Uri $Uri -Method Get -Headers $Headers -TimeoutSec 2 -ErrorAction Stop
        } catch {
            $response = $_.Exception.Response
            if ($null -eq $response -or [int]$response.StatusCode -ne 404) { throw }
            Start-Sleep -Milliseconds 200
            continue
        }

        if ($resource.id -ne $ExpectedId) { throw "GET $Uri returned an unexpected resource ID." }
        if (-not $ExpectedState -or $resource.state -eq $ExpectedState) { return $resource }
        Start-Sleep -Milliseconds 200
    }

    throw "Timed out after $TimeoutSeconds seconds waiting for $Uri (ID $ExpectedId, state '$ExpectedState')."
}

$headers = @{
    "Content-Type" = "application/json"
    "X-Actor-Id" = "11111111-1111-1111-1111-111111111111"
    "X-Actor-Roles" = "ML_ENGINEER,ADMIN,REVIEWER"
}

# 1. Register Dataset
$datasetBody = @{
    name = "api-demo-dataset-$([Guid]::NewGuid().ToString('N').Substring(0,8))"
    description = "Dataset created via FastAPI REST API"
    metadata = @{ domain = "image_classification" }
} | ConvertTo-Json

$dataset = Invoke-RestMethod -Uri "$baseUrl/datasets" -Method Post -Headers $headers -Body $datasetBody
$null = Wait-DemoResource -Uri "$baseUrl/datasets/$($dataset.id)" -ExpectedId $dataset.id -Headers $headers
Write-Host "Created Dataset ID: $($dataset.id)"

# 2. Query Existing Seeded Plugin and Policy for reuse
$plugins = Invoke-RestMethod -Uri "$baseUrl/plugins" -Method Get -Headers $headers
$plugin = $plugins | Where-Object id -eq $seed.seeded.primary_cv.plugin_registration_id

$policies = Invoke-RestMethod -Uri "$baseUrl/quality-gate-policies" -Method Get -Headers $headers
$policy = $policies | Where-Object id -eq $seed.seeded.primary_cv.quality_gate_policy_id
if (-not $plugin.id -or -not $policy.id) { throw "Complete the primary CV seed in step 3.1 first." }

# 3. Create Dataset Version referencing valid primary-cv manifest
$manifestPath = (Resolve-Path (Join-Path $artifactRoot "datasets\primary_cv_v1_0_1\manifest.json")).Path
$manifestBytes = [System.IO.File]::ReadAllBytes($manifestPath)
$hasher = [System.Security.Cryptography.SHA256]::Create()
$contentId = [BitConverter]::ToString($hasher.ComputeHash($manifestBytes)).Replace("-","").ToLower()

$versionBody = @{
    dataset_id = $dataset.id
    manifest_ref = $manifestPath
    content_identity = $contentId
    metadata = @{ sample_count = 2 }
} | ConvertTo-Json

$version = Invoke-RestMethod -Uri "$baseUrl/dataset-versions" -Method Post -Headers $headers -Body $versionBody
$readableVersion = Wait-DemoResource -Uri "$baseUrl/dataset-versions/$($version.id)" -ExpectedId $version.id -Headers $headers
Write-Host "DatasetVersion is readable: $($readableVersion.id)"

# 4. Create Workflow
$wfBody = @{
    source_dataset_version_id = $readableVersion.id
    evaluation_dataset_version_id = $readableVersion.id
    plugin_registration_id = $plugin.id
    quality_gate_policy_id = $policy.id
    lifecycle_config = @{
        validation_config = @{}
        training_config = @{}
        evaluation_config = @{}
        preprocessing_config = @{}
    }
    metadata = @{ client = "FastAPI-PowerShell-Demo" }
} | ConvertTo-Json -Depth 5

$workflow = Invoke-RestMethod -Uri "$baseUrl/workflows" -Method Post -Headers $headers -Body $wfBody
$null = Wait-DemoResource -Uri "$baseUrl/workflows/$($workflow.id)" -ExpectedId $workflow.id -Headers $headers
Write-Host "Created Workflow ID: $($workflow.id), Initial State: $($workflow.state)"

# 5. Check Display Stage Projection
$stageBefore = Invoke-RestMethod -Uri "$baseUrl/workflows/$($workflow.id)/stage" -Method Get -Headers $headers
Write-Host "Initial Display Stage: $($stageBefore.display_stage)"

# 6. Execute Workflow Orchestrator via POST /workflows/{id}/run
Write-Host "Running workflow orchestrator over HTTP..."
$runOutcome = Invoke-RestMethod -Uri "$baseUrl/workflows/$($workflow.id)/run" -Method Post -Headers $headers
Write-Host "Orchestration Result: State=$($runOutcome.final_state), Stage=$($runOutcome.stage_reached)"
if ($runOutcome.final_state -ne "WAITING_FOR_REVIEW") { throw "API workflow did not reach review." }

# 7. Check Derived Display Stage after run
$stageAfter = Invoke-RestMethod -Uri "$baseUrl/workflows/$($workflow.id)/stage" -Method Get -Headers $headers
Write-Host "Current Display Stage: $($stageAfter.display_stage)"

# 8. List Pending Review Tasks
$pendingReviews = Invoke-RestMethod -Uri "$baseUrl/review-tasks" -Method Get -Headers $headers
$pendingDag = Invoke-RestMethod -Uri "$baseUrl/provenance/workflows/$($workflow.id)" -Method Get -Headers $headers
$targetReview = $pendingReviews | Where-Object id -eq $pendingDag.review_task.id
if (-not $targetReview.id) { throw "No pending review task for the API workflow." }
Write-Host "Pending Review Task ID: $($targetReview.id)"

# 9. Submit Review Decision via POST /review-tasks/{id}/decisions
$decisionBody = @{
    workflow_id = $workflow.id
    decision = "APPROVE"
    comment = "Approved via FastAPI REST endpoint"
    metadata = @{ channel = "rest_api" }
} | ConvertTo-Json

$decisionOutcome = Invoke-RestMethod -Uri "$baseUrl/review-tasks/$($targetReview.id)/decisions" -Method Post -Headers $headers -Body $decisionBody
Write-Host "Review Decision Outcome: Decision=$($decisionOutcome.review_decision.decision), WorkflowState=$($decisionOutcome.workflow.state)"

# 10. Wait for approval to be readable and query the provenance DAG
$null = Wait-DemoResource -Uri "$baseUrl/workflows/$($workflow.id)" -ExpectedId $workflow.id -Headers $headers -ExpectedState "APPROVED"
$dag = Invoke-RestMethod -Uri "$baseUrl/provenance/workflows/$($workflow.id)" -Method Get -Headers $headers
if ($dag.workflow.state -ne "APPROVED" -or $dag.review_decision.decision -ne "APPROVE") {
    throw "Final provenance does not show the expected approval."
}
Write-Host "Reconstructed Provenance DAG Root: Workflow $($dag.workflow.id)"
Write-Host "  * Training Run ID: $($dag.training_run.id)"
Write-Host "  * Model Version ID: $($dag.model_version.id)"
Write-Host "  * Accuracy Metric: $($dag.evaluation_result.metrics.accuracy)"
Write-Host "  * Quality Gate Decision: $($dag.quality_gate_result.decision)"
Write-Host "  * Review Decision: $($dag.review_decision.decision)"

# 10b. Inspect paginated workflows list and rich review-task evidence detail (new W2-E1 GET routes)
$workflowPage = Invoke-RestMethod -Uri "$baseUrl/workflows?limit=1000&offset=0&state=APPROVED" -Method Get -Headers $headers
if (-not ($workflowPage | Where-Object id -eq $workflow.id)) { throw "Expected approved workflow in GET /workflows page." }
$reviewDetail = Invoke-RestMethod -Uri "$baseUrl/review-tasks/$($targetReview.id)/detail" -Method Get -Headers $headers
Write-Host "Review Detail Workflow=$($reviewDetail.workflow_id), GateDecision=$($reviewDetail.quality_gate_result.decision), PolicyKey=$($reviewDetail.quality_gate_policy.policy_key)"
# Note: Admins can also retire policies atomically via POST "$baseUrl/quality-gate-policies/<policy_id>/disable" (requires ADMIN role).

# 11. Query Append-Only Audit Trail via GET /provenance/audit-events
$auditEvents = Invoke-RestMethod -Uri "$baseUrl/provenance/audit-events?limit=10" -Method Get -Headers $headers
Write-Host "Retrieved $($auditEvents.Count) recent audit events from append-only log."
```

### Step 6.3: Clean Up Background Server Process
When done, stop the background server and the Compose service started during README setup.

```powershell
if ($serverProcess -and -not $serverProcess.HasExited) {
    Stop-Process -Id $serverProcess.Id -Force
    Write-Host "Stopped background FastAPI server process."
}
docker compose -p $composeProject stop db
```

---

## 7. Troubleshooting & FAQ

### Issue: `UnsafeTestDatabaseTarget: Database-test safety: explicit dedicated test target required`
This guard applies to pytest's database-backed suites. Set the exact authorized
database target and server address using the [testing guide](testing.md).

### Issue: `Missing required authentication headers: X-Actor-Id, X-Actor-Roles`
**Cause:** All `28` business FastAPI endpoints (`11` `POST` routes and all `17` business `GET` routes) enforce `Depends(get_current_actor)` and return HTTP `422 Unprocessable Entity` (`ErrorResponse`) when headers are missing or malformed (only `GET /health` and `GET /ready` are unauthenticated system probes).
**Resolution:** Add `-Headers @{ "X-Actor-Id" = "..."; "X-Actor-Roles" = "ML_ENGINEER,ADMIN,REVIEWER" }` to your `POST` and business `GET` requests.

### Issue: Cannot connect to the demo database

In the shell used for README setup, check the Compose service and its loopback
port. If the service is stopped, start it with the same project name.

```powershell
docker compose -p $composeProject ps
docker compose -p $composeProject up -d --wait --wait-timeout 60
Test-NetConnection 127.0.0.1 -Port $demoPort
```

---

## 8. Summary of Verifiable Guarantees

| Capability | Demonstration Command | Invariant Verified |
| :--- | :--- | :--- |
| **Primary CV Classifier** | `cli seed-demo --domain primary-cv` & `run-workflow` | End-to-end classification, PGM decoding, feature extraction, linear model. |
| **Secondary 2D Detector** | `cli seed-demo --domain secondary-detection` & `run-workflow` | Multi-domain extensibility, spatial bounding boxes, IoU, NMS, template detector. |
| **Quality Gate Rejection** | Python SDK rehearsal (`strict-impossible-gate`) | Deterministic threshold check, `GATE_FAILED`, zero `ReviewTask` creation. |
| **New-Attempt Retries** | Python SDK rehearsal (`retry-after-gate-failure`) | One Workflow = One Attempt, terminal immutability, immutable history preservation. |
| **Human Review Governance**| `cli submit-review <id> --decision APPROVE/REJECT` | Human in the loop, atomic state transition, pessimistic row-level locking (`SELECT ... FOR UPDATE`) and `UNIQUE(review_task_id)`. |
| **Corrupt Data Validation**| Python SDK corrupt PGM ingestion | Domain pre-validation guard, `VALIDATION_FAILED`, short-circuit before training. |
| **Lifecycle provenance** | `cli provenance --workflow-id <id>` | Lineage through the review decision, with recorded SHA-256 digests for artifacts. |
| **FastAPI REST API** | Loopback HTTP requests (`30` endpoints) | `GET /health` & `GET /ready` (`200`/`503` DB + Alembic parity), `17` authenticated business `GET`s + `11` `POST`s with pre-lookup RBAC and `ErrorResponse` contract. |
| **Idempotent Demo Seeding** | `cli seed-demo [--new-workflow]` & `cli verify` | Reuses matching `CREATED` workflow by default (new attempt via `--new-workflow`), atomic confined writes, read-only `os.lstat()` `ARTIFACT_ROOT` & schema check. |
