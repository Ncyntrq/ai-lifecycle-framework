# Reproducible Demonstration Guide — AI Lifecycle Management Framework

[![Status](https://img.shields.io/badge/Status-Defense--Ready-success.svg)](#)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791.svg)](https://www.postgresql.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)

> **SE121 Graduation Project (Đồ án 1 - Software Engineering)**
> **Topic:** Domain-Extensible AI Lifecycle Management Framework for Computer Vision & Beyond
> **Purpose:** Step-by-step, copy-pasteable PowerShell demonstration script for evaluators, examiners, and software engineers to verify 100% of framework capabilities across CLI and REST API interfaces.

---

## 1. Demonstration Overview & System Architecture

This guide provides end-to-end, reproducible procedures to demonstrate:

1. **Primary CV Image Classification Pipeline (`primary_cv`):** Binary PGM/PNG ingestion, pixel luminance normalization, grid spatial feature extraction, linear classifier training, accuracy/macro-F1 quality gate, and human review approval.
2. **Secondary 2D Object Detection Pipeline (`secondary_detection`):** Binary PGM images with bounding boxes, spatial geometry validation, IoU computation, Non-Maximum Suppression (NMS), template detector training, mean IoU/detection-F1 quality gate, and human review approval.
3. **Negative Business Outcomes & Lifecycle Invariants:**
   - **`GATE_FAILED` & New Attempt Invariant:** Demonstrating deterministic quality gate rejection on strict thresholds, zero review task creation, terminal state sealing, and initiating a new `Workflow` instance to retry.
   - **`REJECTED` Human Review:** Demonstrating explicit human rejection of an otherwise gate-compliant model candidate.
   - **`VALIDATION_FAILED` Corrupt Ingestion:** Demonstrating pre-execution domain validation rejection on malformed inputs, halting execution before preprocessing or training runs are invoked.
4. **Full 13-Node Provenance DAG Reconstruction:** Reconstructing the complete directed acyclic graph linking dataset versions, plugins, preprocessing operations, training runs, model versions, evaluation metrics, quality gate results, review tasks, and review decisions.
5. **FastAPI REST API Walkthrough:** Executing full lifecycle operations over HTTP via PowerShell `Invoke-RestMethod`.

---

## 2. Prerequisites & Environment Setup

Open PowerShell 5.1 or PowerShell 7 at the repository root and complete the
[installation steps](../README.md#1-installation) so `uv run --no-sync` can use the
installed project environment.

### Step 2.1: Configure Environment Variables
Set the required process-local environment variables:

```powershell
# Set application environment to test mode
$env:APP_ENV = "test"

# Dedicated test database URL (PostgreSQL 17 on port 55432)
$env:DATABASE_URL = "postgresql+pg8000://postgres:postgres@localhost:55432/ai_lifecycle_m2_test"

# Dedicated isolated artifact root for demonstration files
$env:ARTIFACT_ROOT = Join-Path $PWD "demo_artifacts"
if (-not (Test-Path $env:ARTIFACT_ROOT)) {
    New-Item -ItemType Directory -Path $env:ARTIFACT_ROOT | Out-Null
}

# Fail-closed test target guard authorization
$env:AI_LIFECYCLE_TEST_DATABASE_TARGET = "localhost:55432/ai_lifecycle_m2_test"
$env:AI_LIFECYCLE_M2_SERVER_ADDRESS = "127.0.0.1"

# Logging verbosity
$env:LOG_LEVEL = "INFO"
```

### Step 2.2: Apply Database Schema Migrations
Verify the database schema is upgraded to the latest Alembic revision (`d83e5a17c402`):

```powershell
uv run --no-sync alembic upgrade head
```

### Step 2.3: Execute CLI Diagnostic Verification
Run the built-in diagnostic health check:

```powershell
uv run --no-sync python -m ai_lifecycle.cli verify
```

Expected Output:
```json
{
  "status": "PASS",
  "diagnostics": {
    "artifact_root": "E:\\source\\repos\\ai-lifecycle-framework\\demo_artifacts",
    "artifact_root_accessible": true,
    "database_connected": true,
    "alembic_head": "d83e5a17c402",
    "primary_cv_loaded": true,
    "secondary_detection_loaded": true
  }
}
```

---

## 3. Walkthrough 1: Primary Computer Vision Classification (CLI)

This walkthrough exercises the Primary CV classification domain plugin ([src/ai_lifecycle_plugins/primary_cv](../src/ai_lifecycle_plugins/primary_cv)) from initial dataset seeding through human approval and provenance graph inspection.

### Step 3.1: Seed Demo Dataset, Plugin, Policy & Workflow
Run the `seed-demo` command for `primary-cv`:

```powershell
$seedJson = uv run --no-sync python -m ai_lifecycle.cli seed-demo --domain primary-cv
$seed = $seedJson | ConvertFrom-Json
$seed.seeded.primary_cv | Format-List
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
Execute the coarse-grained `WorkflowOrchestrator`:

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
During this single execution, the orchestrator performed four short, isolated database transactions (`Tx1`..`Tx4`):
1. **Validation (`Tx1`):** Loads `primary-cv-classifier` plugin. Validates PGM binary magic `P5`, dimensions 16x16, maxval 255, and sample labels. Records `ValidationResult(status=PASSED)`.
2. **Preprocessing (`Tx2`):** Normalizes pixel intensities `[0, 255] -> [0.0, 1.0]`, extracts 4x4 spatial grid luminance features. Writes sealed artifact to `demo_artifacts` via `LocalArtifactStore` (`.seal.<uuid>.bin` -> SHA-256 seal). Records `PreparedDataArtifact`.
3. **Training (`Tx2`):** Trains linear classifier with cross-entropy loss, computes optimal weights and biases. Serializes model weights to a binary artifact sealed in `LocalArtifactStore`. Registers immutable `ModelVersion`.
4. **Evaluation (`Tx3`):** Evaluates model against evaluation dataset samples, yielding `accuracy = 1.0` and `macro_f1 = 1.0`. Records `EvaluationResult`.
5. **Quality Gate (`Tx3`):** Evaluates declarative policy conditions (`accuracy >= 0.80`, `macro_f1 >= 0.80`). All conditions pass. Records `QualityGateResult(status=PASSED)`.
6. **Human Review Generation (`Tx4`):** Automatically creates a pending `ReviewTask`. Transitions `WorkflowState` to `WAITING_FOR_REVIEW`. Zero database locks were held during plugin execution!

### Step 3.3: Inspect Pending Review Tasks
Query pending human governance reviews:

```powershell
$reviewsJson = uv run --no-sync python -m ai_lifecycle.cli list-reviews
$reviews = $reviewsJson | ConvertFrom-Json
$reviews.reviews | Format-Table id, quality_gate_result_id, status, created_at
```

Find the review task associated with our primary CV workflow:
```powershell
$reviewTask = $reviews.reviews | Select-Object -First 1
$reviewTaskId = $reviewTask.id
Write-Host "Review Task ID: $reviewTaskId"
```

### Step 3.4: Submit Human Review Approval
Submit a human review decision with an audit comment:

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

### Step 3.5: Reconstruct the Complete 13-Node Provenance DAG
Query the immutable provenance DAG starting from the workflow root:

```powershell
uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $primaryWfId
```

The output contains the full 13-node graph structure:
- **`workflow`**: State `APPROVED`, source/eval dataset IDs, lifecycle configuration.
- **`source_dataset_version`**: Manifest URI, SHA-256 content identity.
- **`evaluation_dataset_version`**: Manifest URI, SHA-256 content identity.
- **`plugin_registration`**: Plugin ID `primary-cv-classifier`, version `1.0.0`, capabilities.
- **`quality_gate_policy`**: Policy ID `primary-cv-default-gate`, conditions (`accuracy >= 0.80`, `macro_f1 >= 0.80`).
- **`validation_result`**: Status `PASSED`, zero errors.
- **`preprocessing_operation`**: Operation parameters, status `COMPLETED`.
- **`prepared_data_artifact`**: Sealed artifact storage reference, SHA-256 digest, byte size.
- **`training_run`**: Algorithm parameters, start/end timestamps, exit status `COMPLETED`.
- **`model_version`**: Sealed model weights artifact URI, SHA-256 digest, metadata.
- **`evaluation_run`**: Evaluation dataset version reference, timestamp.
- **`evaluation_result`**: Evaluated metrics: `{"accuracy": 1.0, "macro_f1": 1.0, "precision": 1.0, "recall": 1.0}`.
- **`quality_gate_result`**: Status `PASSED`, condition evaluation receipts.
- **`review_task`**: Review task status `DECIDED`.
- **`review_decision`**: Decision `APPROVE`, reviewer actor UUID, timestamp, comment.

You can also reconstruct the provenance DAG starting from the ModelVersion or ReviewDecision:
```powershell
# Reconstruct by Review Decision:
$decisionId = (uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $primaryWfId | ConvertFrom-Json).review_decision.id
uv run --no-sync python -m ai_lifecycle.cli provenance --review-decision-id $decisionId
```

---

## 4. Walkthrough 2: Secondary 2D Object Detection (CLI)

This walkthrough proves the **Domain-Extensible** capability of the framework by onboarding a completely different computer vision modality—2D bounding-box object detection ([src/ai_lifecycle_plugins/secondary_detection](../src/ai_lifecycle_plugins/secondary_detection))—with zero Core code changes!

### Step 4.1: Seed Secondary Detection Environment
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

### Step 4.2: Execute Detection Workflow
Run the workflow orchestrator on the object detection workflow:

```powershell
uv run --no-sync python -m ai_lifecycle.cli run-workflow $detWfId
```

Expected Output:
```json
{
  "workflow_id": "b328741e-355a-4e20-80a6-f28ca7b963e7",
  "final_state": "WAITING_FOR_REVIEW",
  "stage_reached": "WAITING_FOR_REVIEW",
  "error_info": null
}
```

#### Under the Hood: Object Detection Pipeline Execution
1. **Validation:** Checks spatial coordinates (`x_min < x_max`, `y_min < y_max`, bounds within image dimensions), format, and class names.
2. **Preprocessing:** Resizes images to standardized detector dimension, normalizes bounding-box coordinates to relative ratios `[0.0, 1.0]`. Writes sealed prepared dataset artifact.
3. **Training:** Fits 2D template detector, learns anchor box dimensions and class confidence thresholds. Seals trained detector artifact (`LocalArtifactStore`).
4. **Evaluation:** Computes bounding-box Intersection-over-Union (IoU) across test samples, applies Non-Maximum Suppression (NMS) to eliminate duplicate detections, and calculates `mean_iou` and `detection_f1`.
5. **Quality Gate:** Evaluates detection policy conditions (`mean_iou >= 0.65`, `detection_f1 >= 0.75`). Result: `PASSED`.
6. **Governance:** Creates pending review task, workflow reaches `WAITING_FOR_REVIEW`.

### Step 4.3: Submit Approval & Inspect Provenance
```powershell
# List reviews and pick the detection review task
$detReviews = (uv run --no-sync python -m ai_lifecycle.cli list-reviews | ConvertFrom-Json).reviews
$detReviewTaskId = ($detReviews | Select-Object -First 1).id

# Submit approval
uv run --no-sync python -m ai_lifecycle.cli submit-review $detReviewTaskId --decision APPROVE --comment "2D BBox detector Mean IoU meets production requirements."

# Inspect complete DAG
uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id $detWfId
```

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
Run the following PowerShell one-liner to register a strict policy (`accuracy >= 0.999`), create a workflow, run it, observe `GATE_FAILED`, and create a new workflow to retry:

```powershell
@'
import uuid, sys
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
from ai_lifecycle.workflow.service import WorkflowCommandService
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, LifecycleConfig, WorkflowState
from ai_lifecycle.evaluation.service import QualityGatePolicyCommandService
from ai_lifecycle.evaluation.schemas import RegisterQualityGatePolicyCommand
from ai_lifecycle.domain_contract import QualityGateCondition, ComparisonOperator, CombinationRule
from ai_lifecycle.cli.seed import seed_demo

settings = get_settings()
store = LocalArtifactStore(settings.artifact_root)
factory = get_session_factory()
actor = ActorContext(actor_id=uuid.UUID('11111111-1111-1111-1111-111111111111'), roles=frozenset({Role.ML_ENGINEER, Role.ADMIN}))

# 1. Seed base data
with factory() as session, session.begin():
    seed = seed_demo('primary-cv', session, store, actor)['primary_cv']
    reg_id = uuid.UUID(seed['plugin_registration_id'])
    ver_id = uuid.UUID(seed['dataset_version_id'])

# 2. Register strict impossible policy (accuracy >= 0.999 on 2 samples)
with factory() as session, session.begin():
    policy_svc = QualityGatePolicyCommandService(session)
    strict_policy = policy_svc.register_policy(RegisterQualityGatePolicyCommand(
        policy_key='strict-impossible-gate',
        version=f'1.0.{uuid.uuid4().hex[:6]}',
        source_plugin_registration_id=reg_id,
        conditions=(QualityGateCondition(metric='accuracy', operator=ComparisonOperator.GREATER_THAN, threshold=0.999),),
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
print(f'Attempt 1 Final State: {outcome.final_state.value} (Expected: GATE_FAILED)')
assert outcome.final_state == WorkflowState.GATE_FAILED, f'Expected GATE_FAILED, got {outcome.final_state}'

# 5. RETRY: Create a NEW Workflow Attempt (One Workflow = One Attempt)
with factory() as session, session.begin():
    wf_svc = WorkflowCommandService(session)
    std_policy_id = uuid.UUID(seed['quality_gate_policy_id'])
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
print(f'Attempt 2 Final State: {outcome_retry.final_state.value} (Expected: WAITING_FOR_REVIEW)')
assert outcome_retry.final_state == WorkflowState.WAITING_FOR_REVIEW
print('SUCCESS: Demonstrated GATE_FAILED and Immutable New-Attempt Invariant!')
'@ | uv run --no-sync python -B -
```

Expected Output:
```text
Attempt 1 Final State: GATE_FAILED (Expected: GATE_FAILED)
Attempt 2 Final State: WAITING_FOR_REVIEW (Expected: WAITING_FOR_REVIEW)
SUCCESS: Demonstrated GATE_FAILED and Immutable New-Attempt Invariant!
```

### Case B: Human Review Rejection (`REJECTED`)
When a model passes the quality gate, human reviewers maintain ultimate deployment authority. If the reviewer rejects the model candidate:

```powershell
# Pick the retry workflow created above in WAITING_FOR_REVIEW
$reviewJson = uv run --no-sync python -m ai_lifecycle.cli list-reviews
$reviewTaskId = ($reviewJson | ConvertFrom-Json).reviews[0].id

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
@'
import uuid, json, hashlib
from pathlib import Path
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
from ai_lifecycle.cli.seed import seed_demo

settings = get_settings()
store = LocalArtifactStore(settings.artifact_root)
factory = get_session_factory()
actor = ActorContext(actor_id=uuid.UUID('11111111-1111-1111-1111-111111111111'), roles=frozenset({Role.ML_ENGINEER, Role.ADMIN}))

# 1. Seed base plugin and policy
with factory() as session, session.begin():
    base_seed = seed_demo('primary-cv', session, store, actor)['primary_cv']
    plugin_reg_id = uuid.UUID(base_seed['plugin_registration_id'])
    policy_id = uuid.UUID(base_seed['quality_gate_policy_id'])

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
print(f'Corrupt Data Outcome: {outcome.final_state.value} (Expected: VALIDATION_FAILED)')
print(f'Validation Error Details: {outcome.error_info}')
assert outcome.final_state == WorkflowState.VALIDATION_FAILED
print('SUCCESS: Demonstrated VALIDATION_FAILED Invariant!')
'@ | uv run --no-sync python -B -
```

Expected Output:
```text
Corrupt Data Outcome: VALIDATION_FAILED (Expected: VALIDATION_FAILED)
Validation Error Details: {'validation_errors': ['Image bad.pgm has invalid magic header...']}
SUCCESS: Demonstrated VALIDATION_FAILED Invariant!
```

---

## 6. Walkthrough 4: FastAPI REST API Interactive Walkthrough

In this section, you will start the FastAPI HTTP server and execute the entire lifecycle using standard HTTP requests.

### Step 6.1: Start the FastAPI Server in a Background Process
In your terminal, start `uvicorn`:

```powershell
$serverProcess = Start-Process -FilePath "uv" -ArgumentList "run", "--no-sync", "uvicorn", "ai_lifecycle.api.main:app", "--host", "127.0.0.1", "--port", "8000" -PassThru
Start-Sleep -Seconds 3
Write-Host "FastAPI server running with PID: $($serverProcess.Id)"
```

Test the health endpoint:
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -Method Get
```

Expected Output:
```json
{
  "status": "ok",
  "environment": "test"
}
```

### Step 6.2: Complete HTTP REST API Lifecycle Script
Run the following PowerShell script to execute registration, dataset versioning, plugin setup, workflow execution, stage derivation, review submission, and provenance retrieval purely via HTTP:

The loopback demo supplies test identities directly. A deployed API receives these
headers from the trusted gateway described in the [technical report](technical-report.md#24-gateway-authentication-offloading-and-domain-rbac).

```powershell
$baseUrl = "http://127.0.0.1:8000"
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
Write-Host "Created Dataset ID: $($dataset.id)"

# 2. Query Existing Seeded Plugin and Policy for reuse
$plugins = Invoke-RestMethod -Uri "$baseUrl/plugins" -Method Get -Headers $headers
$plugin = $plugins | Where-Object { $_.plugin_id -eq "primary-cv-classifier" } | Select-Object -First 1

$policies = Invoke-RestMethod -Uri "$baseUrl/quality-gate-policies" -Method Get -Headers $headers
$policy = $policies | Where-Object { $_.policy_key -eq "primary-cv-default-gate" } | Select-Object -First 1

# 3. Create Dataset Version referencing valid primary-cv manifest
$manifestPath = (Resolve-Path "$env:ARTIFACT_ROOT\datasets\primary_cv\manifest.json").Path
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
Write-Host "Created DatasetVersion ID: $($version.id)"

# 4. Create Workflow
$wfBody = @{
    source_dataset_version_id = $version.id
    evaluation_dataset_version_id = $version.id
    plugin_registration_id = $plugin.id
    quality_gate_policy_id = $policy.id
    lifecycle_config = @{
        validation_config = @{}
        training_config = @{}
        evaluation_config = @{}
        preprocessing_config = @{}
    }
    metadata = @{ client = "FastAPI-PowerShell-Demo" }
} | ConvertTo-Json

$workflow = Invoke-RestMethod -Uri "$baseUrl/workflows" -Method Post -Headers $headers -Body $wfBody
Write-Host "Created Workflow ID: $($workflow.id), Initial State: $($workflow.state)"

# 5. Check Display Stage Projection
$stageBefore = Invoke-RestMethod -Uri "$baseUrl/workflows/$($workflow.id)/stage" -Method Get -Headers $headers
Write-Host "Initial Display Stage: $($stageBefore.display_stage)"

# 6. Execute Workflow Orchestrator via POST /workflows/{id}/run
Write-Host "Running workflow orchestrator over HTTP..."
$runOutcome = Invoke-RestMethod -Uri "$baseUrl/workflows/$($workflow.id)/run" -Method Post -Headers $headers
Write-Host "Orchestration Result: State=$($runOutcome.final_state), Stage=$($runOutcome.stage_reached)"

# 7. Check Derived Display Stage after run
$stageAfter = Invoke-RestMethod -Uri "$baseUrl/workflows/$($workflow.id)/stage" -Method Get -Headers $headers
Write-Host "Current Display Stage: $($stageAfter.display_stage)"

# 8. List Pending Review Tasks
$pendingReviews = Invoke-RestMethod -Uri "$baseUrl/review-tasks" -Method Get -Headers $headers
$targetReview = $pendingReviews | Where-Object { $_.status -eq "PENDING" } | Select-Object -First 1
Write-Host "Pending Review Task ID: $($targetReview.id)"

# 9. Submit Review Decision via POST /review-tasks/{id}/decisions
$decisionBody = @{
    workflow_id = $workflow.id
    decision = "APPROVE"
    comment = "Approved via FastAPI REST endpoint"
    metadata = @{ channel = "rest_api" }
} | ConvertTo-Json

$decisionOutcome = Invoke-RestMethod -Uri "$baseUrl/review-tasks/$($targetReview.id)/decisions" -Method Post -Headers $headers -Body $decisionBody
Write-Host "Review Decision Outcome: Status=$($decisionOutcome.status), WorkflowState=$($decisionOutcome.workflow.state)"

# 10. Query Provenance DAG via GET /provenance/workflows/{id}
$dag = Invoke-RestMethod -Uri "$baseUrl/provenance/workflows/$($workflow.id)" -Method Get -Headers $headers
Write-Host "Reconstructed Provenance DAG Root: Workflow $($dag.workflow.id)"
Write-Host "  * Training Run ID: $($dag.training_run.id)"
Write-Host "  * Model Version ID: $($dag.model_version.id)"
Write-Host "  * Accuracy Metric: $($dag.evaluation_result.metrics.accuracy)"
Write-Host "  * Quality Gate Status: $($dag.quality_gate_result.status)"
Write-Host "  * Review Decision: $($dag.review_decision.decision)"

# 11. Query Append-Only Audit Trail via GET /provenance/audit-events
$auditEvents = Invoke-RestMethod -Uri "$baseUrl/provenance/audit-events?limit=10" -Method Get -Headers $headers
Write-Host "Retrieved $($auditEvents.Count) recent audit events from append-only log."
```

### Step 6.3: Clean Up Background Server Process
When done, terminate the background server:

```powershell
if ($serverProcess -and -not $serverProcess.HasExited) {
    Stop-Process -Id $serverProcess.Id -Force
    Write-Host "Stopped background FastAPI server process."
}
```

---

## 7. Troubleshooting & FAQ

### Issue: `UnsafeTestDatabaseTarget: Database-test safety: explicit dedicated test target required`
**Cause:** Attempting to execute database-backed operations or tests without setting the safety target guard variables.
**Resolution:** Ensure your PowerShell session has executed:
```powershell
$env:APP_ENV = "test"
$env:AI_LIFECYCLE_TEST_DATABASE_TARGET = "localhost:55432/ai_lifecycle_m2_test"
$env:AI_LIFECYCLE_M2_SERVER_ADDRESS = "127.0.0.1"
```

### Issue: `Missing required authentication headers: X-Actor-Id, X-Actor-Roles`
**Cause:** FastAPI endpoints are protected by the `get_current_actor` dependency.
**Resolution:** Add `-Headers @{ "X-Actor-Id" = "..."; "X-Actor-Roles" = "ML_ENGINEER,ADMIN,REVIEWER" }` to your HTTP requests.

### Issue: `Cannot connect to PostgreSQL at localhost:55432`
**Cause:** Local Docker container or PostgreSQL service is stopped.
**Resolution:** Start the PostgreSQL container:
```powershell
docker compose up -d
```
Verify port connectivity:
```powershell
Test-NetConnection -ComputerName 127.0.0.1 -Port 55432
```

---

## 8. Summary of Verifiable Guarantees

| Capability | Demonstration Command | Invariant Verified |
| :--- | :--- | :--- |
| **Primary CV Classifier** | `cli seed-demo --domain primary-cv` & `run-workflow` | End-to-end classification, PGM decoding, feature extraction, linear model. |
| **Secondary 2D Detector** | `cli seed-demo --domain secondary-detection` & `run-workflow` | Multi-domain extensibility, spatial bounding boxes, IoU, NMS, template detector. |
| **Quality Gate Rejection** | Python SDK rehearsal (`strict-impossible-gate`) | Deterministic threshold check, `GATE_FAILED`, zero `ReviewTask` creation. |
| **New-Attempt Retries** | Python SDK rehearsal (`retry-after-gate-failure`) | One Workflow = One Attempt, terminal immutability, immutable history preservation. |
| **Human Review Governance**| `cli submit-review <id> --decision APPROVE/REJECT` | Human in the loop, atomic state transition, optimistic locking. |
| **Corrupt Data Validation**| Python SDK corrupt PGM ingestion | Domain pre-validation guard, `VALIDATION_FAILED`, short-circuit before training. |
| **13-Node Provenance DAG** | `cli provenance --workflow-id <id>` | Cryptographic SHA-256 artifact verification, complete lineage traceability. |
| **FastAPI REST API** | HTTP requests over port 8000 | OpenAPI compliance, centralized error handling, role-based authorization. |
