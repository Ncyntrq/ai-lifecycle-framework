# Lifecycle Data Model Design

## 1. Purpose

This document defines the conceptual lifecycle data model for the Domain-Extensible AI Lifecycle Management Framework.

The model focuses on lifecycle identity, provenance, versioning, historical integrity, and module ownership. It does not define the final database schema.

Its purpose is to establish:
- core lifecycle entities;
- relationships and cardinalities;
- versioning and immutability rules;
- status semantics;
- provenance paths;
- constraints that must remain true during implementation.

Implementation-specific database details such as SQL column types, indexes, ORM annotations, migrations, and physical storage layout are intentionally deferred.

## 2. Design Principles

1. Lifecycle entities must preserve provenance.
2. Historical lifecycle records must not be silently rewritten.
3. Exact versions must be pinned before execution begins.
4. Versioned lifecycle artifacts become immutable once registered and used.
5. Derived relationships should not be duplicated unnecessarily.
6. Core lifecycle entities are created and managed by Core modules.
7. Domain Plugins return structured outputs but do not directly persist Core lifecycle entities.
8. Evaluation execution and Evaluation evidence are separate concepts.
9. Evaluation evidence and Quality Gate decisions are separate concepts.
10. Human Review evidence and Workflow lifecycle state are separate concepts.
11. Failed executions remain traceable even when they do not produce successful downstream artifacts.
12. Not every short deterministic Core operation requires its own execution entity.
13. Direct execution entities orchestrated by a Workflow reference the exact `workflow_id`; derived artifacts avoid duplicating Workflow identity when it can be derived through their producer.
14. Domain validation produces explicit validation evidence; an invalid input outcome is distinct from a technical execution failure.

## 3. High-Level Lifecycle Chain

```text
Dataset
    ↓
DatasetVersion(s)

Workflow
├── source DatasetVersion
├── evaluation DatasetVersion
│
├── ValidationResult [source dataset]
├── PreprocessingOperation [optional, source dataset]
│   └── PreparedDataArtifact
├── TrainingRun
│   └── ModelVersion
│       └── EvaluationRun
│           └── EvaluationResult
│               └── QualityGateResult
│                   └── ReviewTask
│                       └── ReviewDecision
├── PluginRegistration
└── QualityGatePolicy
```

Workflow association:

```text
Workflow ───────────────→ ValidationResult
         ├──────────────→ PreprocessingOperation
         ├──────────────→ TrainingRun
         └──────────────→ EvaluationRun
```

`ValidationResult` is lifecycle evidence produced by domain validation, not a long-running execution entity. `PreprocessingOperation`, `TrainingRun`, and `EvaluationRun` are direct execution entities.

Supporting versioned context:

```text
QualityGatePolicy ───────→ QualityGateResult

PluginRegistration ─────→ PreprocessingOperation
                   ├────→ TrainingRun
                   ├────→ EvaluationRun
                   └────→ QualityGatePolicy source
```

Audit and provenance span the lifecycle rather than replacing these entities.

## 4. Core Entities

```text
Workflow
Dataset
DatasetVersion
ValidationResult
PreprocessingOperation
PreparedDataArtifact
TrainingRun
ModelVersion
EvaluationRun
EvaluationResult
QualityGatePolicy
QualityGateResult
ReviewTask
ReviewDecision
PluginRegistration
AuditEvent
```

There is no `ValidationRun` or `QualityGateRun` entity in P0.

`Workflow` is the orchestration parent for direct execution entities. Its detailed state machine and transition semantics are defined separately in the Workflow state model.

The exact physical persistence model is deferred.


# Part I — Workflow Context

## 5. Workflow

`Workflow` represents one end-to-end lifecycle attempt in P0.

It is the orchestration parent for lifecycle execution, while detailed operation status remains owned by the corresponding execution entities.

Conceptually:

```text
Workflow
├── id
├── source_dataset_version_id
├── evaluation_dataset_version_id
├── plugin_registration_id
├── quality_gate_policy_id
├── lifecycle_config
├── initiated_by
├── state
├── created_at
├── started_at
├── completed_at
├── failure_reason
└── metadata
```

Before a Workflow is allowed to begin lifecycle execution, it pins the exact:
- source DatasetVersion;
- evaluation DatasetVersion;
- PluginRegistration version;
- QualityGatePolicy version;
- lifecycle configuration required by the attempt.

`evaluation_dataset_version_id` is mandatory P0 Workflow context. It may equal
`source_dataset_version_id`, but it is still persisted explicitly so evaluation
input never depends on an implicit "same as training" or "latest" rule.

The detailed Workflow state machine is defined separately in the Workflow state model.

## 6. One Workflow Equals One Lifecycle Attempt

P0 uses the rule:

> One Workflow represents one end-to-end lifecycle attempt.

A Workflow does not contain repeated retries of the same lifecycle stage.

Within one Workflow, there may be at most:
- one ValidationResult;
- one PreprocessingOperation;
- one TrainingRun;
- one EvaluationRun.

Downstream output entities are consequently also limited by the successful path of those operations.

For example:

```text
Workflow WF-10
→ TrainingRun TR-10
→ ModelVersion MV-10
→ EvaluationRun ERUN-10
→ EvaluationResult ER-10
→ QualityGateResult QG-10 = FAIL
→ Workflow state = GATE_FAILED
```

If configuration is changed and the ML Engineer wants to try again, P0 creates a new Workflow:

```text
Workflow WF-11
→ new lifecycle attempt
```

The terminal Workflow is not reopened and does not receive a second TrainingRun or EvaluationRun.

This rule keeps provenance linear and prevents retry history from being mixed into a single lifecycle attempt.

# Part II — Dataset Lifecycle

## 7. Dataset

`Dataset` represents the logical identity of a dataset. It does not represent the exact immutable snapshot used by a lifecycle execution.

Conceptually:

```text
Dataset
├── id
├── name
├── description
├── created_at
├── created_by
└── metadata
```

## 8. Dataset to DatasetVersion

Cardinality:

```text
Dataset 1 ─── 1..N DatasetVersion
```

Lifecycle execution must never rely on logical `Dataset` identity alone. It must reference an exact `DatasetVersion`.

Example:

```text
Dataset: chest-xray
├── v1
├── v2
└── v3
```

A Training Run must reference `chest-xray:v2`, not only `chest-xray`.

## 9. DatasetVersion

`DatasetVersion` represents an exact lifecycle-relevant snapshot.

```text
DatasetVersion
├── id
├── dataset_id
├── version
├── manifest_ref
├── manifest_hash / content_identity
├── created_at
├── created_by
└── metadata
```

The exact mechanism for dataset content identity is deferred. A manifest, snapshot description, content hash, stable object references, or another controlled mechanism may be used.

## 10. DatasetVersion Immutability

A registered DatasetVersion is immutable with respect to lifecycle-relevant content.

The following must not silently change inside the same version:
- dataset file set;
- manifest or stable source references;
- label schema;
- preprocessing-relevant structure;
- other metadata that changes the meaning of the version.

If such information changes, a new DatasetVersion must be created.

> A registered `DatasetVersion` is immutable. Any change to lifecycle-relevant dataset contents or metadata creates a new DatasetVersion.

## 11. Exact DatasetVersion Pinning

Lifecycle execution must not resolve a Dataset to an implicit “latest version”.

> The exact DatasetVersion must be selected and pinned before execution begins, and execution must not silently switch to another version.


# Part III — Domain Validation Lifecycle

## 12. Domain Validation

Domain validation evaluates whether the Workflow's pinned source DatasetVersion satisfies domain-specific constraints required by the selected plugin and lifecycle.

The separately pinned evaluation DatasetVersion is not represented by a second
ValidationResult in P0. The P0 ValidationResult remains evidence for source
DatasetVersion validation. Evaluation-input eligibility is checked through Core
pre-execution/reference checks and the Evaluation stage contracts.

Generic Core pre-execution checks remain separate. Core checks concerns such as:
- authorization;
- exact version references;
- plugin availability;
- required capability availability;
- required configuration structure;
- pinned QualityGatePolicy availability.

Domain Validation uses the plugin's `ValidationCapability` after the Workflow has entered lifecycle execution.

Conceptually:

```text
Workflow
    ↓
Domain Validation Capability
    ↓
ValidationResult
```

P0 does not introduce a separate `ValidationRun` entity because domain validation is treated as a short operation that either:
- completes and produces ValidationResult; or
- fails technically, producing no ValidationResult.

## 13. ValidationResult

`ValidationResult` stores the evidence returned by successful domain validation.

Conceptually:

```text
ValidationResult
├── id
├── workflow_id
├── valid
├── violations[]
├── warnings[]
├── summary
├── created_at
└── metadata
```

The source DatasetVersion is derived through:

```text
ValidationResult
→ Workflow
→ source DatasetVersion
```

Therefore the conceptual ValidationResult does not duplicate `dataset_version_id`.

The exact plugin implementation used for domain validation is derived through the Workflow's pinned `plugin_registration_id`.

The provenance path is:

```text
ValidationResult
→ Workflow
→ PluginRegistration
```

## 14. Validation Outcome Semantics

A successful validation execution may return either:

```text
valid = true
```

or:

```text
valid = false
```

These are valid domain outcomes, not technical execution statuses.

If `valid = true`, the Workflow may continue. Warnings may be present and do not by themselves block the lifecycle.

If `valid = false`, the ValidationResult records blocking `violations[]`, optional `warnings[]`, and a summary. The Workflow transitions to:

```text
VALIDATION_FAILED
```

`VALIDATION_FAILED` is a business/input-validity outcome and is distinct from technical `FAILED`.

## 15. Validation Technical Failure

If the Validation Capability cannot execute successfully because of a technical problem, for example:
- plugin invocation error;
- required artifact cannot be read;
- internal validation execution error;

then:

```text
no ValidationResult
→ Workflow = FAILED
→ failure reason recorded
→ AuditEvent recorded
```

This differs from:

```text
ValidationResult.valid = false
→ Workflow = VALIDATION_FAILED
```

> `VALIDATION_FAILED` means validation executed successfully and concluded that the input is not domain-valid.

> `FAILED` means the validation operation or another required lifecycle operation could not execute successfully.

# Part IV — Preprocessing Lifecycle

## 16. PreprocessingOperation

`PreprocessingOperation` represents one explicit domain-specific data transformation execution.

```text
PreprocessingOperation
├── id
├── workflow_id
├── source_dataset_version_id
├── plugin_registration_id
├── preprocessing_config
├── status
├── started_at
├── completed_at
├── error_info
└── metadata
```

## 17. PreprocessingOperation Status

P0 states:

```text
CREATED
RUNNING
SUCCEEDED
FAILED
```

- `CREATED`: exact source DatasetVersion, plugin version, and config are pinned; execution has not started.
- `RUNNING`: preprocessing capability has begun.
- `SUCCEEDED`: preprocessing completed and produced one primary PreparedDataArtifact.
- `FAILED`: preprocessing did not complete successfully.

```text
CREATED
   ↓
RUNNING
 ├──→ SUCCEEDED
 └──→ FAILED
```

## 18. PreparedDataArtifact

`PreparedDataArtifact` represents the concrete prepared dataset artifact produced by successful preprocessing.

```text
PreparedDataArtifact
├── id
├── preprocessing_operation_id
├── artifact_ref
├── artifact_hash
├── created_at
└── metadata
```

Its source DatasetVersion is derived through:

```text
PreparedDataArtifact
→ PreprocessingOperation
→ DatasetVersion
```

Therefore the conceptual model does not duplicate `source_dataset_version_id` inside PreparedDataArtifact.

## 19. Preprocessing Cardinality

```text
PreprocessingOperation 1 ─── 0..1 PreparedDataArtifact
```

Rules:
- CREATED → 0 artifact
- RUNNING → 0 artifact
- FAILED → 0 official artifact
- SUCCEEDED → exactly 1 primary PreparedDataArtifact

> A successful PreprocessingOperation produces exactly one primary PreparedDataArtifact in P0.

Temporary or partial files may exist operationally but are not official lifecycle artifacts.

## 20. PreparedDataArtifact Integrity

The artifact should retain:

```text
artifact_ref
artifact_hash
```

The hash verifies concrete artifact integrity; it does not replace lifecycle identity.


# Part V — Training and Model Lifecycle

## 21. TrainingRun

`TrainingRun` represents one training execution attempt.

```text
TrainingRun
├── id
├── workflow_id
├── source_dataset_version_id
├── prepared_data_artifact_id [nullable]
├── plugin_registration_id
├── training_config
├── status
├── started_at
├── completed_at
├── error_info
└── metadata
```

## 22. Training Input Modes

Without preprocessing:

```text
DatasetVersion
    ↓
TrainingRun
```

With preprocessing:

```text
DatasetVersion
    ↓
PreprocessingOperation
    ↓
PreparedDataArtifact
    ↓
TrainingRun
```

If `prepared_data_artifact_id` is present, the TrainingRun must actually consume that artifact as its effective training input.

The PreparedDataArtifact must trace back to the same `source_dataset_version_id`.

Invalid provenance:

```text
TrainingRun.source_dataset_version_id = ds-v2
PreparedDataArtifact → ... → DatasetVersion = ds-v5
```

This must be rejected.

## 23. TrainingRun Status

P0 states:

```text
CREATED
RUNNING
SUCCEEDED
FAILED
```

- `CREATED`: exact lifecycle inputs are pinned.
- `RUNNING`: training capability started.
- `SUCCEEDED`: training completed and produced a valid model artifact eligible for registration.
- `FAILED`: training did not complete successfully.

```text
CREATED
   ↓
RUNNING
 ├──→ SUCCEEDED
 └──→ FAILED
```

A failed TrainingRun remains traceable and may retain logs, errors, temporary artifacts, and checkpoints, but these do not become successful ModelVersions.

## 24. ModelVersion

`ModelVersion` represents a successful registered model lifecycle artifact.

```text
ModelVersion
├── id
├── training_run_id
├── model_artifact_ref
├── model_artifact_hash
├── created_at
└── metadata
```

Dataset provenance is derived through:

```text
ModelVersion
→ TrainingRun
→ DatasetVersion
```

The conceptual ModelVersion therefore does not duplicate `dataset_version_id`.

## 25. TrainingRun to ModelVersion

P0 cardinality:

```text
TrainingRun 1 ─── 0..1 ModelVersion
```

Rules:
- CREATED/RUNNING/FAILED → 0 ModelVersion
- SUCCEEDED → at most 1 registered ModelVersion

> A successful ModelVersion may be registered only from a `TrainingRun` in `SUCCEEDED` state.

> Every ModelVersion references exactly one producing TrainingRun.

Intermediate checkpoints are not separate ModelVersions in P0.


# Part VI — Evaluation Lifecycle

## 26. EvaluationRun

`EvaluationRun` represents one model evaluation execution attempt.

It records the execution context even when evaluation fails and therefore no EvaluationResult is produced.

Conceptually:

```text
EvaluationRun
├── id
├── workflow_id
├── model_version_id
├── evaluation_dataset_version_id
├── prepared_data_artifact_id [nullable]
├── plugin_registration_id
├── evaluation_config
├── status
├── started_at
├── completed_at
├── error_info
└── metadata
```

`EvaluationRun` is the direct execution entity for model evaluation.

## 27. EvaluationRun Status

P0 states:

```text
CREATED
RUNNING
SUCCEEDED
FAILED
```

- `CREATED`: exact model, evaluation data, plugin version, and evaluation config are pinned.
- `RUNNING`: Evaluation Capability has begun execution.
- `SUCCEEDED`: evaluation completed successfully and produced one official EvaluationResult.
- `FAILED`: evaluation did not complete successfully.

```text
CREATED
   ↓
RUNNING
 ├──→ SUCCEEDED
 └──→ FAILED
```

A failed EvaluationRun remains traceable and may retain error information, logs, and temporary artifacts, but it produces no official EvaluationResult.

## 28. Evaluation Input Modes

Without prepared evaluation data:

```text
DatasetVersion
    ↓
EvaluationRun
```

With preprocessing:

```text
DatasetVersion
    ↓
PreprocessingOperation
    ↓
PreparedDataArtifact
    ↓
EvaluationRun
```

If `prepared_data_artifact_id` is present:
1. that artifact must be the effective evaluation input;
2. it must trace to the same `evaluation_dataset_version_id`.

The evaluation dataset may differ from the training dataset.

For every P0 EvaluationRun:

```text
EvaluationRun.evaluation_dataset_version_id
=
Workflow.evaluation_dataset_version_id
```

The Workflow-pinned source and evaluation Dataset Versions may also be equal.

Example:

```text
source_dataset_version_id     = train-v3
evaluation_dataset_version_id = external-test-v1
```

or:

```text
source_dataset_version_id     = dataset-v3
evaluation_dataset_version_id = dataset-v3
```

P0 keeps at most one PreprocessingOperation per Workflow, and that operation is
part of the source/training-data path. Therefore, when the evaluation Dataset
Version differs from the source Dataset Version, the P0 reference lifecycle
uses the exact evaluation DatasetVersion directly and
`EvaluationRun.prepared_data_artifact_id` is null.

Independent preprocessing of a separate evaluation DatasetVersion would require
an additional lifecycle design and is deferred beyond P0.

## 29. ModelVersion to EvaluationRun

Cardinality:

```text
ModelVersion 1 ─── 0..N EvaluationRun
```

A ModelVersion may be evaluated multiple times with different:
- DatasetVersions;
- prepared data variants;
- evaluation configurations;
- execution contexts.

Each evaluation attempt creates a new EvaluationRun.

## 30. EvaluationResult

`EvaluationResult` represents immutable evaluation evidence produced by one successful EvaluationRun.

Conceptually:

```text
EvaluationResult
├── id
├── evaluation_run_id
├── metrics
├── summary
├── artifact_refs
├── created_at
└── metadata
```

The following execution context is derived through EvaluationRun and is not duplicated in the conceptual EvaluationResult:
- model_version_id;
- evaluation_dataset_version_id;
- prepared_data_artifact_id;
- plugin_registration_id;
- evaluation_config.

The provenance path is:

```text
EvaluationResult
→ EvaluationRun
→ ModelVersion
```

and:

```text
EvaluationResult
→ EvaluationRun
→ DatasetVersion
```

## 31. EvaluationRun to EvaluationResult

P0 cardinality:

```text
EvaluationRun 1 ─── 0..1 EvaluationResult
```

Rules:
- CREATED → 0 result
- RUNNING → 0 result
- FAILED → 0 official result
- SUCCEEDED → exactly 1 EvaluationResult

> A `SUCCEEDED` EvaluationRun produces exactly one EvaluationResult in P0.

> A `FAILED` EvaluationRun produces no official EvaluationResult.

## 32. Evaluation Evidence vs Gate Decision

EvaluationResult stores measurement evidence.

Example:

```text
Dice = 0.91
Sensitivity = 0.87
Specificity = 0.95
```

It does not itself represent the lifecycle Quality Gate decision.


# Part VII — Quality Gate Policy Lifecycle

## 33. QualityGatePolicy

`QualityGatePolicy` is a Core-managed versioned entity representing the exact rule used by Quality Gate.

```text
QualityGatePolicy
├── id
├── policy_key
├── version
├── source_plugin_registration_id [nullable / provenance source]
├── conditions
├── combination_rule
├── status
├── created_at
├── created_by
└── metadata
```

Example:

```text
policy_key = medical-default
version = 1.0

conditions:
- Dice >= 0.90
- Sensitivity >= 0.90

combination_rule = ALL
```

## 34. Policy Ownership

A Domain Plugin may provide policy definitions or defaults, but Core owns:
- identity;
- versioning;
- persistence;
- historical integrity;
- status;
- Quality Gate execution and enforcement.

> A QualityGatePolicy may originate from a Domain Plugin, but its lifecycle is owned by Core.

## 35. Plugin Version and Policy Version Are Independent

```text
Plugin version
→ implementation identity

QualityGatePolicy version
→ decision-rule identity
```

Changing policy thresholds does not require a plugin version change unless the plugin implementation also changes.

## 36. Policy Immutability

Once a policy version is registered or used, lifecycle-relevant policy definition is immutable.

Changing metric, threshold, operator, combination rule, or rule structure requires a new policy version.

## 37. Policy Status

P0 states:

```text
ACTIVE
DISABLED
```

- `ACTIVE`: may be used for new gate executions.
- `DISABLED`: may not be used for new gate executions but remains available for historical provenance.

Disabling is not deletion.


# Part VIII — Quality Gate Result Lifecycle

## 38. Quality Gate Execution Model

P0 does not introduce a `QualityGateRun` entity.

Quality Gate is treated as a short deterministic Core operation that applies a pinned QualityGatePolicy to an existing EvaluationResult.

Successful execution:

```text
EvaluationRun = SUCCEEDED
        ↓
EvaluationResult
        +
Pinned QualityGatePolicy
        ↓
Core Quality Gate evaluation
        ↓
QualityGateResult
    ├── PASS
    └── FAIL
```

The absence of a QualityGateRun does not mean Quality Gate errors are ignored.

If Quality Gate cannot validly evaluate the policy, no QualityGateResult is created and Workflow handles the technical failure.

## 39. QualityGateResult

`QualityGateResult` represents the immutable result of successfully applying one exact QualityGatePolicy version to one EvaluationResult.

```text
QualityGateResult
├── id
├── evaluation_result_id
├── quality_gate_policy_id
├── decision
├── evaluated_conditions
├── created_at
└── metadata
```

P0 decisions:

```text
PASS
FAIL
```

## 40. EvaluationResult and QualityGateResult Stay Separate

```text
EvaluationResult
→ evidence / measurement

QualityGateResult
→ valid policy decision derived from evidence
```

The same EvaluationResult can produce different decisions under different policy versions.

Example:

```text
ER-20
Dice = 0.91
Sensitivity = 0.87

Policy A: Sensitivity >= 0.85 → PASS
Policy B: Sensitivity >= 0.90 → FAIL
```

## 41. Valid FAIL vs Technical Gate Failure

A `QualityGateResult = FAIL` means:
- policy execution completed successfully;
- required evidence was available;
- policy conditions were evaluated;
- model evidence did not satisfy the policy.

It does not mean the Quality Gate mechanism failed technically.

Example:

```text
EvaluationResult
Sensitivity = 0.87

Policy
Sensitivity >= 0.90

→ QualityGateResult = FAIL
```

By contrast, if the policy requires:

```text
Sensitivity
```

but EvaluationResult does not contain that required metric, Quality Gate cannot validly evaluate the policy.

In that case:

```text
Quality Gate technical failure
→ no QualityGateResult
→ Workflow = FAILED
→ failure reason recorded
→ AuditEvent recorded
```

> A `QualityGateResult` exists only when Quality Gate evaluation completes successfully.

> A QualityGateResult of `FAIL` is a valid business-quality outcome, not a technical execution failure.

## 42. Quality Gate Cardinalities

```text
EvaluationResult 1 ─── 0..N QualityGateResult
QualityGatePolicy 1 ─── 0..N QualityGateResult
```

Every QualityGateResult belongs to exactly one EvaluationResult and references exactly one QualityGatePolicy version.

Each successful gate evaluation creates a new immutable QualityGateResult. Historical results are never overwritten.


# Part IX — Human Review Lifecycle

## 43. ReviewTask

`ReviewTask` represents the human review work item created only after a PASS QualityGateResult.

```text
ReviewTask
├── id
├── quality_gate_result_id
├── status
├── created_at
└── metadata
```

The reviewed ModelVersion is derived through:

```text
ReviewTask
→ QualityGateResult
→ EvaluationResult
→ EvaluationRun
→ ModelVersion
```

The conceptual ReviewTask therefore does not duplicate `model_version_id`.

## 44. ReviewTask Creation Rule

```text
QualityGateResult = PASS
→ may create ReviewTask

QualityGateResult = FAIL
→ must not create ReviewTask
```

P0 cardinality:

```text
QualityGateResult PASS 1 ─── 0..1 ReviewTask
QualityGateResult FAIL 1 ─── 0 ReviewTask
```

## 45. ReviewTask Status

P0 states:

```text
PENDING
COMPLETED
```

- `PENDING`: no ReviewDecision exists.
- `COMPLETED`: exactly one ReviewDecision exists.

> A PENDING ReviewTask must not have a ReviewDecision.

> A COMPLETED ReviewTask must have exactly one ReviewDecision.

## 46. ReviewDecision

```text
ReviewDecision
├── id
├── review_task_id
├── decision
├── reviewer_id
├── decided_at
├── comment / reason
└── metadata
```

P0 decisions:

```text
APPROVE
REJECT
```

Cardinality:

```text
ReviewTask 1 ─── 0..1 ReviewDecision
```

ReviewDecision references ReviewTask only; upstream ModelVersion and gate identity are derived through the provenance chain.

## 47. Human Review vs Workflow State

ReviewTask owns review-work status.

ReviewDecision stores explicit human judgment.

Workflow owns lifecycle transitions such as:

```text
APPROVED
REJECTED
```

The Review module must not directly own Workflow state transitions.

Relevant terminal Workflow outcomes in P0 include:

```text
VALIDATION_FAILED
GATE_FAILED
FAILED
APPROVED
REJECTED
```

Their full transition semantics are defined in the Workflow state model.


# Part X — Plugin Registration, Audit, and Provenance

## 48. PluginRegistration

The data model reuses the exact PluginRegistration release identity defined by the Plugin Registry design.

```text
PluginRegistration
├── plugin_id
├── version
├── name
├── domain_type
├── capabilities
├── artifact_ref
├── artifact_hash
├── validation_status
├── status
├── registered_at
└── registered_by
```

Lifecycle entities influenced by plugin behavior must remain traceable to the exact plugin release.

Examples:

```text
PreprocessingOperation → plugin_registration_id
TrainingRun             → plugin_registration_id
EvaluationRun           → plugin_registration_id
QualityGatePolicy       → source_plugin_registration_id
```

New plugin versions or status changes must not rewrite historical lifecycle records.

## 49. AuditEvent

`AuditEvent` records significant administrative or lifecycle actions.

```text
AuditEvent
├── id
├── event_type
├── actor_id
├── occurred_at
├── target_type
├── target_id
├── details
└── metadata
```

Possible event types include:

```text
DATASET_VERSION_REGISTERED
DOMAIN_VALIDATION_COMPLETED
DOMAIN_VALIDATION_REJECTED
DOMAIN_VALIDATION_EXECUTION_FAILED
PLUGIN_REGISTERED
PLUGIN_DISABLED
TRAINING_STARTED
TRAINING_FAILED
EVALUATION_STARTED
EVALUATION_FAILED
MODEL_VERSION_REGISTERED
QUALITY_GATE_EVALUATED
QUALITY_GATE_EXECUTION_FAILED
REVIEW_TASK_CREATED
REVIEW_DECISION_RECORDED
```

The exact taxonomy is deferred.

## 50. Audit vs Provenance

Audit asks:

```text
Who did what, and when?
```

Provenance asks:

```text
Where did this artifact or decision come from?
```

AuditEvent does not replace lifecycle relationships.

## 51. Provenance Query Example

Given `ReviewDecision RD-12`, the system should be able to trace:

```text
RD-12
→ ReviewTask RT-8
→ QualityGateResult QG-22
→ QualityGatePolicy medical-default:1.1
→ EvaluationResult ER-19
→ EvaluationRun ERUN-19
→ ModelVersion MV-7
→ TrainingRun TR-15
→ DatasetVersion DS-V3
→ PluginRegistration medical-xray:1.0.0
```

The same lifecycle attempt also exposes its domain-validation evidence:

```text
ValidationResult VR-15
→ Workflow WF-15
    ├── source DatasetVersion DS-V3
    ├── evaluation DatasetVersion EVAL-V2
    └── PluginRegistration medical-xray:1.0.0
```

The ValidationResult still derives its validation target from the Workflow's
`source_dataset_version_id`; the evaluation DatasetVersion is separate pinned
Workflow context.

If preprocessing was used:

```text
TR-15
→ PreparedDataArtifact PDA-4
→ PreprocessingOperation PP-4
→ DatasetVersion DS-V3
```


# Part XI — Cardinality Summary

## 52. Core Cardinalities

```text
Workflow 1
  ├── 0..1 ValidationResult
  ├── 0..1 PreprocessingOperation
  ├── 0..1 TrainingRun
  └── 0..1 EvaluationRun

ValidationResult 1
  └── belongs to exactly 1 Workflow

Dataset 1
  └── 1..N DatasetVersion

DatasetVersion 1
  ├── 0..N PreprocessingOperation
  ├── 0..N TrainingRun
  └── 0..N EvaluationRun

PreprocessingOperation 1
  └── 0..1 PreparedDataArtifact

PreparedDataArtifact 1
  ├── 0..N TrainingRun
  └── 0..N EvaluationRun

TrainingRun 1
  └── 0..1 ModelVersion

ModelVersion 1
  └── 0..N EvaluationRun

EvaluationRun 1
  └── 0..1 EvaluationResult

EvaluationResult 1
  └── 0..N QualityGateResult

QualityGatePolicy 1
  └── 0..N QualityGateResult

QualityGateResult PASS 1
  └── 0..1 ReviewTask

QualityGateResult FAIL 1
  └── 0 ReviewTask

ReviewTask 1
  └── 0..1 ReviewDecision
```

Some relationships are conceptual historical-use relationships; implementation does not have to materialize a direct foreign key for every traversable path.

The global data model may permit multiple historical QualityGateResult records for one EvaluationResult, as defined earlier. However, one P0 Workflow attempt pins one QualityGatePolicy and produces at most one gate decision in its normal end-to-end path.


# Part XII — Non-Duplication Rules

## 53. ValidationResult Does Not Duplicate DatasetVersion

Preferred:

```text
ValidationResult
→ Workflow
→ DatasetVersion
```

The conceptual ValidationResult does not duplicate `dataset_version_id` or `plugin_registration_id` because both the exact source DatasetVersion and exact PluginRegistration are already pinned by Workflow.

## 54. ModelVersion Does Not Duplicate DatasetVersion

Preferred:

```text
ModelVersion
→ TrainingRun
→ DatasetVersion
```

Avoid duplicating `dataset_version_id` in ModelVersion unless later performance requirements intentionally justify denormalization.

## 55. PreparedDataArtifact Does Not Duplicate Source DatasetVersion

Preferred:

```text
PreparedDataArtifact
→ PreprocessingOperation
→ DatasetVersion
```

## 56. EvaluationResult Does Not Duplicate Evaluation Execution Context

Preferred:

```text
EvaluationResult
→ EvaluationRun
→ ModelVersion / DatasetVersion / PreparedDataArtifact / PluginRegistration
```

Do not duplicate the following inside EvaluationResult in the conceptual model:

```text
model_version_id
evaluation_dataset_version_id
prepared_data_artifact_id
plugin_registration_id
evaluation_config
```

unless future implementation requirements intentionally justify denormalization.

## 57. ReviewTask Does Not Duplicate ModelVersion

Preferred:

```text
ReviewTask
→ QualityGateResult
→ EvaluationResult
→ EvaluationRun
→ ModelVersion
```

## 58. ReviewDecision Does Not Duplicate Upstream References

Preferred:

```text
ReviewDecision
→ ReviewTask
→ QualityGateResult
→ EvaluationResult
→ EvaluationRun
→ ModelVersion
```

Avoid duplicate `model_version_id` or `quality_gate_result_id` fields in the conceptual ReviewDecision.


# Part XIII — Architectural Invariants

## 59. Lifecycle Data Model Invariants

### LDM-01 — Exact DatasetVersion Required
Every lifecycle execution involving dataset content must reference an exact DatasetVersion.

### LDM-02 — DatasetVersion Is Immutable
Lifecycle-relevant content of a registered DatasetVersion must not change. Changes create a new version.

### LDM-03 — Preprocessing Is Explicit
Domain data transformation that contributes to lifecycle execution is represented by an explicit PreprocessingOperation.

### LDM-04 — PreparedDataArtifact Has Explicit Provenance
PreparedDataArtifact must trace to exactly one producing PreprocessingOperation.

### LDM-05 — Successful Preprocessing Produces One Primary Prepared Artifact
In P0, a SUCCEEDED PreprocessingOperation produces exactly one primary PreparedDataArtifact.

### LDM-06 — Failed Preprocessing Produces No Official Prepared Artifact
A FAILED PreprocessingOperation must not register an official PreparedDataArtifact.

### LDM-07 — Training Uses Exact Effective Input
A TrainingRun uses either the exact DatasetVersion directly or an exact PreparedDataArtifact traceable to that version.

### LDM-08 — Training Input Provenance Must Be Consistent
If TrainingRun references PreparedDataArtifact, both must resolve to the same source DatasetVersion.

### LDM-09 — Failed Training Produces No ModelVersion
A FAILED TrainingRun must not produce a registered ModelVersion.

### LDM-10 — ModelVersion Has One Producing TrainingRun
Every ModelVersion references exactly one TrainingRun.

### LDM-11 — TrainingRun Produces At Most One ModelVersion in P0
A TrainingRun may produce zero or one registered ModelVersion.

### LDM-12 — ModelVersion Does Not Duplicate Dataset Provenance
Dataset origin is derived through TrainingRun.

### LDM-13 — EvaluationRun Is Explicit
Each evaluation attempt is represented by an EvaluationRun even when the attempt fails.

### LDM-14 — Evaluation Input Provenance Must Be Consistent
If EvaluationRun references PreparedDataArtifact, it must trace to the same evaluation DatasetVersion.

### LDM-15 — ModelVersion Supports Multiple Evaluation Attempts
One ModelVersion may have zero or many EvaluationRun records.

### LDM-16 — Failed Evaluation Produces No EvaluationResult
A FAILED EvaluationRun must not create an official EvaluationResult.

### LDM-17 — Successful Evaluation Produces One EvaluationResult in P0
A SUCCEEDED EvaluationRun produces exactly one EvaluationResult.

### LDM-18 — EvaluationResult Is Immutable Evidence
EvaluationResult stores the evidence produced by one successful EvaluationRun and is not overwritten.

### LDM-19 — EvaluationResult Derives Execution Context Through EvaluationRun
EvaluationResult does not duplicate model, dataset, prepared artifact, plugin, or evaluation config provenance in the conceptual model.

### LDM-20 — Evaluation Evidence and Gate Decision Are Separate
EvaluationResult and QualityGateResult are distinct lifecycle entities.

### LDM-21 — QualityGatePolicy Is Versioned
Every gate decision references one exact immutable QualityGatePolicy version.

### LDM-22 — Policy Version Is Independent of Plugin Version
Changing QualityGatePolicy does not require a new plugin version unless implementation changes.

### LDM-23 — Disabled Policy Remains Historical
A disabled QualityGatePolicy remains available for provenance.

### LDM-24 — No QualityGateRun in P0
Quality Gate is modeled as a deterministic Core operation rather than a separate execution entity.

### LDM-25 — QualityGateResult Exists Only After Successful Gate Evaluation
If the pinned policy cannot be validly evaluated against EvaluationResult, no QualityGateResult is created.

### LDM-26 — Gate FAIL Is Not Technical Failure
`QualityGateResult = FAIL` means policy execution succeeded but model evidence did not satisfy the policy.

### LDM-27 — EvaluationResult Supports Multiple Gate Decisions
One EvaluationResult may have zero or many QualityGateResult records.

### LDM-28 — Historical Gate Results Are Immutable
Each successful gate evaluation creates a new QualityGateResult; prior results are not overwritten.

### LDM-29 — Review Requires PASS
ReviewTask may exist only when its source QualityGateResult is PASS.

### LDM-30 — FAIL Produces No ReviewTask
A FAIL QualityGateResult must not produce a ReviewTask.

### LDM-31 — One ReviewTask per PASS Gate Result in P0
A PASS QualityGateResult may produce at most one ReviewTask.

### LDM-32 — ReviewTask Has At Most One Decision in P0
A ReviewTask has zero or one ReviewDecision.

### LDM-33 — Completed Review Has Exactly One Decision
A COMPLETED ReviewTask must have exactly one ReviewDecision.

### LDM-34 — Pending Review Has No Decision
A PENDING ReviewTask must not have a ReviewDecision.

### LDM-35 — ReviewDecision Uses a Single Provenance Path
ReviewDecision references ReviewTask and derives upstream lifecycle identity through it.

### LDM-36 — Human Decision Does Not Own Workflow State
ReviewDecision records evidence; Workflow owns final lifecycle state transitions.

### LDM-37 — Exact Plugin Version Is Traceable
Lifecycle operations influenced by plugin behavior remain traceable to exact PluginRegistration identity.

### LDM-38 — Historical Records Are Stable
New versions, status changes, and current configuration changes must not rewrite historical meaning.

### LDM-39 — Direct Execution Entities Reference Their Workflow
PreprocessingOperation, TrainingRun, and EvaluationRun reference the exact Workflow that orchestrates them. Derived artifacts such as PreparedDataArtifact, ModelVersion, and EvaluationResult derive Workflow membership through their producing execution entity rather than duplicating `workflow_id` in the conceptual model.

### LDM-40 — One Workflow Is One Lifecycle Attempt in P0
A Workflow does not contain repeated retries of the same lifecycle stage. A retry after a terminal outcome creates a new Workflow.

### LDM-41 — At Most One Direct Operation of Each Type per Workflow in P0
A Workflow has at most one PreprocessingOperation, one TrainingRun, and one EvaluationRun.

### LDM-42 — ValidationResult Is Explicit Evidence
A successful domain-validation execution creates at most one ValidationResult for the Workflow.

### LDM-43 — Invalid Domain Input Is Not Technical Failure
`ValidationResult.valid = false` transitions the Workflow to `VALIDATION_FAILED`, not `FAILED`.

### LDM-44 — Validation Technical Failure Produces No ValidationResult
If the Validation Capability cannot execute successfully, no ValidationResult is created and the Workflow transitions to `FAILED`.

### LDM-45 — Validation Warnings Are Non-Blocking
Warnings do not fail the Workflow when `ValidationResult.valid = true`.

### LDM-46 — ValidationResult Derives Pinned Context Through Workflow
ValidationResult references Workflow and derives the exact source DatasetVersion and PluginRegistration through the Workflow's pinned context rather than duplicating those identities.

### LDM-47 — Workflow Pins Source and Evaluation Dataset Versions
Before lifecycle execution begins, every P0 Workflow pins both an exact
`source_dataset_version_id` and an exact `evaluation_dataset_version_id`.
The two identifiers may be equal, but neither role is resolved implicitly after
the Workflow enters `IN_PROGRESS`.

### LDM-48 — EvaluationRun Uses Workflow-Pinned Evaluation Dataset
Every P0 EvaluationRun references the same exact
`evaluation_dataset_version_id` pinned by its Workflow.

When that evaluation DatasetVersion differs from the Workflow's source
DatasetVersion, P0 does not create an independent second PreprocessingOperation
for it. In that case the EvaluationRun consumes the exact evaluation
DatasetVersion directly and has no PreparedDataArtifact reference.


# Part XIV — Deferred Decisions

## 60. Deferred Implementation Details

The following are intentionally deferred:

- exact SQL schema;
- database technology;
- ORM framework;
- primary key type;
- exact timestamp type;
- indexing strategy;
- foreign-key enforcement details;
- JSON vs normalized metric persistence;
- artifact storage technology;
- dataset manifest representation;
- hash calculation strategy for large datasets;
- exact metadata schemas;
- transaction boundaries;
- optimistic locking;
- soft-deletion policy;
- retention and archival policy;
- query projections;
- materialized views;
- event sourcing;
- CQRS;
- caching;
- distributed persistence.

## 61. Deferred Lifecycle Extensions

P0 intentionally excludes:

```text
ActiveLearningRound
AnnotationTask
UncertaintySelection
DomainAdaptationRun
Deployment
ServingEndpoint
MonitoringRun
DriftEvent
Rollback
MultiReviewerVote
ReviewEscalation
CheckpointPromotion
ModelEnsemble
ValidationRun
QualityGateRun
```

These may be added only when later requirements justify them.

# Part XV — Summary

## 62. Final Conceptual Model

```text
Dataset
    ↓
DatasetVersion(s)

Workflow
├── source DatasetVersion
├── evaluation DatasetVersion
│
├── ValidationResult [source dataset]
├── PreprocessingOperation [optional, source dataset]
│   └── PreparedDataArtifact
├── TrainingRun
│   └── ModelVersion
│       └── EvaluationRun
│           └── EvaluationResult
│               └── QualityGateResult
│                   └── ReviewTask
│                       └── ReviewDecision
├── PluginRegistration
└── QualityGatePolicy
```

Workflow association:

```text
Workflow
    ├── ValidationResult
    ├── PreprocessingOperation
    ├── TrainingRun
    └── EvaluationRun
```

Supporting versioned context:

```text
PluginRegistration
    ├── preprocessing
    ├── training
    ├── evaluation
    └── policy source

QualityGatePolicy
    ↓
QualityGateResult
```

Validation outcome behavior:

```text
Domain Validation
    |
    +-- succeeds, valid = true
    |       → ValidationResult
    |       → continue lifecycle
    |
    +-- succeeds, valid = false
    |       → ValidationResult
    |       → Workflow VALIDATION_FAILED
    |
    └-- technical execution failure
            → no ValidationResult
            → Workflow FAILED
            → failure reason + AuditEvent
```

Quality Gate technical behavior:

```text
EvaluationResult + pinned QualityGatePolicy
    |
    +-- gate evaluation succeeds, policy satisfied
    |       → QualityGateResult = PASS
    |
    +-- gate evaluation succeeds, policy not satisfied
    |       → QualityGateResult = FAIL
    |
    └-- policy cannot be evaluated
            → no QualityGateResult
            → Workflow FAILED
            → failure reason + AuditEvent
```

Central rules:

> Dataset execution uses an exact immutable DatasetVersion.

> One Workflow represents one lifecycle attempt in P0.

> Domain validation produces explicit ValidationResult evidence when it executes successfully.

> `valid = false` leads to VALIDATION_FAILED, while validation execution error leads to FAILED.

> Preprocessing, training, and evaluation attempts remain explicit and traceable.

> Failed execution attempts remain historical but do not create successful downstream lifecycle artifacts.

> ModelVersion is created only from successful TrainingRun output.

> EvaluationResult is created only from a successful EvaluationRun.

> EvaluationResult stores evidence.

> QualityGateResult stores the result of a successfully executed policy decision.

> Quality Gate technical failure does not create a QualityGateResult.

> ReviewTask exists only after PASS.

> ReviewDecision stores explicit human judgment.

> Workflow remains responsible for lifecycle state transitions.

> Historical provenance remains stable across future versions and configuration changes.
