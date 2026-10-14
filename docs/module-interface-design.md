# Module Interface Design

## 1. Purpose

This document translates the existing architecture, Domain Contract, Plugin
Registry, Lifecycle Data Model, and Workflow State Model into implementation-
ready module interfaces for the P0 framework.

Its purpose is to define:

- public responsibilities of each Core module;
- command and query boundaries between modules;
- conceptual input and output DTOs;
- lifecycle-operation ownership;
- dependency direction;
- orchestration responsibilities;
- transaction boundaries required to preserve lifecycle invariants;
- error and outcome semantics;
- idempotency and concurrency expectations;
- mapping between interfaces and lifecycle entities.

This document is intentionally language- and framework-neutral.

It does not select:

- programming language;
- web framework;
- ORM;
- database;
- queueing technology;
- background-job framework;
- dependency-injection framework;
- transport protocol;
- REST/GraphQL/gRPC API shape;
- physical package names.

Those choices belong to implementation planning after the module contracts are
accepted.

---

## 2. Source-of-Truth Relationship

This design refines, but does not replace, the following documents:

```text
architecture.md
domain-contract.md
plugin-registry.md
lifecycle-data-model.md
workflow-state-model.md
requirements.md
use-cases.md
```

When a conflict is discovered during implementation, the lifecycle invariants
and explicit architectural ownership rules in those documents must be reviewed
before code is changed.

The most important P0 rules carried into this interface design are:

```text
one Workflow = one end-to-end lifecycle attempt
```

```text
Core owns lifecycle mechanism, persistence, orchestration and enforcement.
Domain Plugins own domain-specific computation and domain policy semantics.
```

```text
Workflow state is coarse-grained.
Detailed execution state belongs to lifecycle execution entities.
```

```text
VALIDATION_FAILED != FAILED
GATE_FAILED       != FAILED
REJECTED          != FAILED
```

```text
Quality Gate PASS != APPROVED
```

```text
terminal Workflow != reopen
```

---

## 3. P0 Module Set

The implementation preserves the following logical Core modules:

```text
Dataset
Model Lifecycle
Workflow
Evaluation
Human Review
Audit / Provenance
Plugin Management
```

The framework also contains the stable:

```text
Domain Contract
```

and one or more concrete:

```text
Domain Plugins
```

The initial implementation remains a modular monolith.

A shared deployment process and even a shared physical database are allowed,
but they do not remove logical module ownership.

---

## 4. Interface Design Principles

### 4.1 Module Ownership Is Authoritative

A module is the only module allowed to modify lifecycle entities that it owns.

Other modules request behavior through public module interfaces.

For example:

```text
Workflow
→ Model Lifecycle interface
→ create TrainingRun
```

is allowed.

This is not allowed:

```text
Workflow
→ Model Lifecycle table
→ INSERT TrainingRun directly
```

### 4.2 Public Interfaces Expose Capabilities, Not Internal Repositories

Internal repositories are private implementation details.

A module may internally use repositories such as:

```text
WorkflowRepository
TrainingRunRepository
EvaluationRunRepository
```

but another module must not depend on them.

Cross-module dependencies target public services/interfaces.

### 4.3 Commands and Queries Are Separated Conceptually

This document distinguishes:

```text
Command
→ requests a state change

Query
→ reads state without changing lifecycle state
```

This is a conceptual API discipline.

It does not require CQRS infrastructure, separate databases, event sourcing, or
separate deployments.

### 4.4 IDs Are Passed Across Boundaries

Modules exchange stable identifiers and immutable/read-only DTOs.

They do not exchange mutable ORM entities or mutable persistence objects.

### 4.5 Domain Plugins Receive Structured Inputs

Core builds Domain Contract DTOs and passes them explicitly to plugins.

Plugins must not discover Core state by querying Core persistence.

### 4.6 Negative Business Outcomes Are Not Technical Exceptions

The following are successful executions with negative business outcomes:

```text
ValidationOutput.valid = false
QualityGateResult.decision = FAIL
ReviewDecision.decision = REJECT
```

They must not be represented as technical execution exceptions.

### 4.7 Long-Running Plugin Execution Does Not Hold a Database Transaction Open

Validation, preprocessing, training, and evaluation may invoke ML/CV runtime
work that is longer than a normal persistence transaction.

The implementation should therefore use short persistence transactions around
state changes and artifact/result registration, while plugin computation occurs
outside an open database transaction.

### 4.8 Historical Evidence Is Append-Oriented

Historical lifecycle evidence is not silently overwritten.

Examples include:

```text
DatasetVersion
PluginRegistration release
ValidationResult
PreparedDataArtifact
ModelVersion
EvaluationResult
QualityGatePolicy version
QualityGateResult
ReviewDecision
```

Status changes may occur where the lifecycle model explicitly allows them, but
the historical meaning of already-used versions and results must remain stable.

---

# Part I — Common Boundary Types

## 5. Identifier Types

Conceptually, implementation should distinguish identifier types even if the
physical representation is the same.

```text
WorkflowId
DatasetId
DatasetVersionId
ValidationResultId
PreprocessingOperationId
PreparedDataArtifactId
TrainingRunId
ModelVersionId
EvaluationRunId
EvaluationResultId
QualityGatePolicyId
QualityGateResultId
ReviewTaskId
ReviewDecisionId
PluginRegistrationId
AuditEventId
UserId
```

Using typed or clearly named IDs reduces accidental cross-entity misuse.

The physical primary-key type remains deferred.

---

## 6. Actor Context

Protected commands should receive an authorization context conceptually similar
to:

```text
ActorContext
├── actor_id
└── roles[]
```

P0 roles include:

```text
ML_ENGINEER
REVIEWER
ADMIN
```

Authorization is enforced by Core.

Domain Plugins do not receive role authority to perform Core persistence or
Workflow transitions.

---

## 7. Artifact Reference

Where a lifecycle operation consumes or produces external data/model artifacts,
Core should use a stable descriptor conceptually similar to:

```text
ArtifactDescriptor
├── artifact_ref
├── artifact_hash [when available / required]
└── metadata
```

The exact artifact-storage technology is deferred.

An artifact reference is not itself a lifecycle entity.

For example:

```text
TrainingOutput.produced_model_artifact
```

does not become a `ModelVersion` until Core registers it.

---

## 8. Technical Failure

Module commands that can fail technically should expose structured failure
information conceptually similar to:

```text
TechnicalFailure
├── code
├── stage
├── message
├── retryable [optional implementation hint]
├── details
└── cause_reference [optional]
```

The exact code taxonomy is deferred.

However, the failure must preserve enough information to distinguish at least:

```text
PRE_EXECUTION
DOMAIN_VALIDATION
PREPROCESSING
TRAINING
MODEL_REGISTRATION
EVALUATION
EVALUATION_RESULT_PERSISTENCE
QUALITY_GATE
REVIEW_TASK_CREATION
REVIEW_DECISION_PERSISTENCE
PLUGIN_RESOLUTION
```

---

## 9. Command Result Convention

Conceptually, module commands may return:

```text
Success<T>
```

or:

```text
TechnicalFailure
```

A business result such as:

```text
ValidationResult.valid = false
```

is still a successful command result containing lifecycle evidence.

Similarly:

```text
QualityGateResult.decision = FAIL
```

is a successful Quality Gate evaluation result.

The implementation language may represent this convention using return types,
result objects, exceptions for technical failures, or another disciplined
mechanism.

The important rule is semantic separation, not a specific syntax.

---

# Part II — Dependency Direction

## 10. Allowed High-Level Dependencies

The intended dependency direction is:

```text
Human / API / UI
        |
        v
Workflow orchestration / application use-case layer
        |
        +--------> Dataset
        |
        +--------> Model Lifecycle
        |
        +--------> Evaluation
        |
        +--------> Human Review
        |
        +--------> Plugin Management
        |
        +--------> Audit / Provenance
        |
        +--------> Domain Contract
```

Specialized Core modules may also depend on:

```text
Plugin Management resolution interface
Domain Contract capability interfaces
Audit write interface
```

when they execute domain-specific capabilities under Workflow orchestration.

### 10.1 Forbidden Reverse Dependency

The following dependencies are forbidden:

```text
Domain Plugin → Core repository
Domain Plugin → Workflow state mutator
Human Review  → Workflow repository
Evaluation    → Workflow repository
Dataset       → Workflow repository
Model Lifecycle → Workflow repository
```

Modules may carry `workflow_id` for provenance without depending on Workflow's
internal persistence.

---

## 11. No Concrete Plugin Dependency

No Core module may depend on a concrete plugin class such as:

```text
MedicalXRayPlugin
UAVDetectionPlugin
```

Core depends only on:

```text
ValidationCapability
PreprocessingCapability
TrainingCapability
EvaluationCapability
QualityGatePolicyProvider
```

through Plugin Management / Registry resolution.

---

# Part III — Dataset Module

## 12. Dataset Module Ownership

The Dataset module owns:

```text
Dataset
DatasetVersion
PreprocessingOperation
PreparedDataArtifact
```

It also owns generic dataset metadata and Dataset-to-DatasetVersion
relationships.

It does not own:

```text
Workflow state
TrainingRun
ModelVersion
EvaluationRun
EvaluationResult
QualityGateResult
ReviewTask
ReviewDecision
domain-specific validation logic
domain-specific preprocessing logic
```

---

## 13. Dataset Public Command Interface

A conceptual command interface is:

```text
DatasetCommandService

registerDataset(command, actor)
    -> DatasetSnapshot

createDatasetVersion(command, actor)
    -> DatasetVersionSnapshot

createPreprocessingOperation(command)
    -> PreprocessingOperationSnapshot

markPreprocessingRunning(operation_id)
    -> PreprocessingOperationSnapshot

completePreprocessing(command)
    -> PreprocessingCompletion

failPreprocessing(command)
    -> PreprocessingOperationSnapshot
```

Exact method names are implementation-level details.

The behavioral contract is normative.

---

## 14. Register Dataset

Conceptual command:

```text
RegisterDatasetCommand
├── name
├── description
└── metadata
```

Result:

```text
DatasetSnapshot
├── id
├── name
├── description
├── created_at
├── created_by
└── metadata
```

Authorization:

```text
ML_ENGINEER
```

The Dataset module validates generic framework metadata only.

Domain-specific validation belongs to `ValidationCapability` during lifecycle
execution.

---

## 15. Create Dataset Version

Conceptual command:

```text
CreateDatasetVersionCommand
├── dataset_id
├── manifest_ref
├── content_identity / manifest_hash
└── metadata
```

Result:

```text
DatasetVersionSnapshot
├── id
├── dataset_id
├── version
├── manifest_ref
├── content_identity
├── created_at
├── created_by
└── metadata
```

Once registered for lifecycle use, lifecycle-relevant content is immutable.

Changing content or meaning creates a new DatasetVersion.

---

## 16. Dataset Query Interface

Conceptually:

```text
DatasetQueryService

getDataset(dataset_id)
    -> DatasetSnapshot

getDatasetVersion(dataset_version_id)
    -> DatasetVersionSnapshot

requireDatasetVersion(dataset_version_id)
    -> DatasetVersionSnapshot

getPreprocessingOperation(operation_id)
    -> PreprocessingOperationSnapshot

getPreparedDataArtifact(artifact_id)
    -> PreparedDataArtifactSnapshot
```

`requireDatasetVersion` represents a query that fails if the exact version does
not exist or is not selectable.

It must not silently resolve an implicit latest version.

---

## 17. Preprocessing Operation Creation

Conceptual command:

```text
CreatePreprocessingOperationCommand
├── workflow_id
├── source_dataset_version_id
├── plugin_registration_id
├── preprocessing_config
└── metadata
```

Result:

```text
PreprocessingOperation
status = CREATED
```

P0 allows at most one PreprocessingOperation per Workflow.

The operation records exact lifecycle context before capability execution.

---

## 18. Preprocessing Execution Contract

Domain-specific transformation uses:

```text
PreprocessingCapability
```

from the Domain Contract.

The lifecycle sequence is conceptually:

```text
Workflow
→ Dataset module creates PreprocessingOperation
→ exact plugin capability rechecked/resolved
→ PreprocessingOperation RUNNING
→ plugin preprocess(...)
→ PreprocessingOutput
→ Core registers PreparedDataArtifact
→ PreprocessingOperation SUCCEEDED
```

If plugin execution fails technically:

```text
PreprocessingOperation FAILED
→ no official PreparedDataArtifact
→ Workflow eventually FAILED
```

The Dataset module does not implement the transformation itself.

---

## 19. Complete Preprocessing

Conceptual command:

```text
CompletePreprocessingCommand
├── preprocessing_operation_id
├── prepared_data_ref
├── artifact_hash
├── preprocessing_summary
├── applied_config
└── output_metadata
```

Result:

```text
PreprocessingCompletion
├── operation
│   └── status = SUCCEEDED
└── prepared_data_artifact
```

The following invariant must be atomic from an observable lifecycle
perspective:

```text
PreprocessingOperation = SUCCEEDED
⇔ one official primary PreparedDataArtifact exists
```

Therefore the operation should not become `SUCCEEDED` in a committed state
before the official PreparedDataArtifact is registered.

---

## 20. Fail Preprocessing

Conceptual command:

```text
FailPreprocessingCommand
├── preprocessing_operation_id
└── error_info
```

Result:

```text
PreprocessingOperation
status = FAILED
```

A FAILED PreprocessingOperation produces no official PreparedDataArtifact.

Temporary files may exist operationally, but they are not lifecycle artifacts.

---

## 21. Dataset Module Invariants

The public interface must enforce:

```text
DatasetVersion is exact and immutable
```

```text
Workflow 1 → 0..1 PreprocessingOperation
```

```text
PreprocessingOperation SUCCEEDED → exactly 1 primary PreparedDataArtifact
```

```text
PreprocessingOperation FAILED → 0 official PreparedDataArtifact
```

```text
PreparedDataArtifact → exactly one producing PreprocessingOperation
```

The PreparedDataArtifact does not duplicate source DatasetVersion provenance.

It derives it through the operation.

---

# Part IV — Model Lifecycle Module

## 22. Model Lifecycle Ownership

The Model Lifecycle module owns:

```text
TrainingRun
ModelVersion
model artifact registration
TrainingRun → ModelVersion relationship
```

It does not own:

```text
DatasetVersion
Workflow state
domain-specific training algorithm
EvaluationResult
Quality Gate
Human Review
```

---

## 23. Model Lifecycle Public Interface

Conceptually:

```text
ModelLifecycleCommandService

createTrainingRun(command)
    -> TrainingRunSnapshot

markTrainingRunning(training_run_id)
    -> TrainingRunSnapshot

completeTrainingRun(command)
    -> TrainingRunSnapshot

failTrainingRun(command)
    -> TrainingRunSnapshot

registerModelVersion(command)
    -> ModelVersionSnapshot
```

Queries:

```text
ModelLifecycleQueryService

getTrainingRun(training_run_id)
getModelVersion(model_version_id)
findModelVersionByTrainingRun(training_run_id)
```

---

## 24. Create Training Run

Conceptual command:

```text
CreateTrainingRunCommand
├── workflow_id
├── source_dataset_version_id
├── prepared_data_artifact_id [nullable]
├── plugin_registration_id
├── training_config
└── metadata
```

The command validates training-input provenance.

Without preprocessing:

```text
prepared_data_artifact_id = null
→ effective input = source DatasetVersion
```

With preprocessing:

```text
prepared_data_artifact_id != null
→ PreparedDataArtifact must trace to same source_dataset_version_id
```

A mismatch is rejected before training begins.

P0 allows at most one TrainingRun per Workflow.

---

## 25. Training Capability Invocation

Domain-specific model training uses:

```text
TrainingCapability.train(TrainingInput)
    -> TrainingOutput
```

The lifecycle sequence is conceptually:

```text
TrainingRun CREATED
→ exact plugin capability rechecked/resolved
→ TrainingRun RUNNING
→ TrainingCapability.train(...)
→ TrainingOutput
```

Plugin status must be rechecked immediately before a new capability execution
begins.

If the pinned plugin release became `DISABLED` before the training capability
starts:

```text
training capability does not start
→ Workflow cannot continue normally
```

An already-running capability is not forcibly terminated by P0 merely because
the plugin is disabled later.

---

## 26. Complete Training Run

Conceptual command:

```text
CompleteTrainingRunCommand
├── training_run_id
├── training_summary
├── training_metrics
├── output_metadata
└── produced_model_artifact
```

Successful domain computation moves the TrainingRun to:

```text
SUCCEEDED
```

The produced artifact is still not a ModelVersion.

The TrainingRun and ModelVersion are deliberately separate lifecycle concepts.

---

## 27. Register Model Version

Conceptual command:

```text
RegisterModelVersionCommand
├── training_run_id
├── model_artifact_ref
├── model_artifact_hash
└── metadata
```

Precondition:

```text
TrainingRun.status = SUCCEEDED
```

Result:

```text
ModelVersion
├── id
├── training_run_id
├── model_artifact_ref
├── model_artifact_hash
├── created_at
└── metadata
```

P0 cardinality:

```text
TrainingRun 1 → 0..1 ModelVersion
```

A failed ModelVersion registration does not rewrite the TrainingRun into a
different historical training outcome.

Instead, Workflow handles the required Core registration failure as a technical
failure.

---

## 28. Fail Training Run

Conceptual command:

```text
FailTrainingRunCommand
├── training_run_id
└── error_info
```

Result:

```text
TrainingRun.status = FAILED
```

A FAILED TrainingRun:

- remains traceable;
- may retain logs and temporary checkpoints;
- produces no registered ModelVersion.

Intermediate checkpoints are not ModelVersions in P0.

---

## 29. Model Lifecycle Invariants

The public interface must enforce:

```text
Workflow 1 → 0..1 TrainingRun
```

```text
TrainingRun FAILED → 0 ModelVersion
```

```text
TrainingRun SUCCEEDED → 0..1 registered ModelVersion
```

```text
ModelVersion → exactly one TrainingRun
```

```text
ModelVersion does not duplicate DatasetVersion provenance
```

---

# Part V — Evaluation Module

## 30. Evaluation Module Ownership

The Evaluation module owns:

```text
EvaluationRun
EvaluationResult
QualityGatePolicy
QualityGateResult
```

It owns Core Quality Gate evaluation and enforcement mechanism.

It does not own:

```text
domain-specific metric implementation
Workflow state
Human Review decision
```

Domain-specific metric computation belongs to `EvaluationCapability`.

---

## 31. Evaluation Public Interface

Conceptually:

```text
EvaluationCommandService

createEvaluationRun(command)
    -> EvaluationRunSnapshot

markEvaluationRunning(evaluation_run_id)
    -> EvaluationRunSnapshot

completeEvaluation(command)
    -> EvaluationCompletion

failEvaluation(command)
    -> EvaluationRunSnapshot

registerQualityGatePolicy(command)
    -> QualityGatePolicySnapshot

disableQualityGatePolicy(policy_id)
    -> QualityGatePolicySnapshot

evaluateQualityGate(command)
    -> QualityGateEvaluation
```

Queries:

```text
EvaluationQueryService

getEvaluationRun(evaluation_run_id)
getEvaluationResult(evaluation_result_id)
getQualityGatePolicy(policy_id)
getQualityGateResult(quality_gate_result_id)
findEvaluationResultByRun(evaluation_run_id)
```

---

## 32. Create Evaluation Run

Conceptual command:

```text
CreateEvaluationRunCommand
├── workflow_id
├── model_version_id
├── evaluation_dataset_version_id
├── prepared_data_artifact_id [nullable]
├── plugin_registration_id
├── evaluation_config
└── metadata
```

P0 allows at most one EvaluationRun in the normal Workflow path.

Global history may still contain multiple EvaluationRuns for one ModelVersion
across multiple lifecycle attempts or other future use.

---

## 33. Evaluation Input Provenance

If:

```text
prepared_data_artifact_id = null
```

the effective evaluation input is the exact evaluation DatasetVersion.

If:

```text
prepared_data_artifact_id != null
```

the PreparedDataArtifact must trace to the same:

```text
evaluation_dataset_version_id
```

In addition:

```text
EvaluationRun.evaluation_dataset_version_id
=
Workflow.evaluation_dataset_version_id
```

The evaluation dataset may differ from the training/source dataset.

P0 has at most one PreprocessingOperation and that operation belongs to the
source/training-data path. Therefore, when:

```text
Workflow.evaluation_dataset_version_id
!=
Workflow.source_dataset_version_id
```

the P0 EvaluationRun uses the exact evaluation DatasetVersion directly and:

```text
prepared_data_artifact_id = null
```

Independent preprocessing of a separate evaluation DatasetVersion is deferred.

These relationships must be validated before evaluation begins.

---

## 34. Evaluation Capability Invocation

Domain-specific evaluation uses:

```text
EvaluationCapability.evaluate(EvaluationInput)
    -> EvaluationOutput
```

Core constructs:

```text
EvaluationInput
├── model_ref
├── evaluation_data_ref
├── evaluation_config
└── evaluation_context
```

The plugin returns:

```text
EvaluationOutput
├── metrics
├── summary
├── artifacts
└── output_metadata
```

The plugin does not return lifecycle PASS/FAIL.

---

## 35. Complete Evaluation

Conceptual command:

```text
CompleteEvaluationCommand
├── evaluation_run_id
├── metrics
├── summary
├── artifact_refs
└── output_metadata
```

Result:

```text
EvaluationCompletion
├── evaluation_run
│   └── status = SUCCEEDED
└── evaluation_result
```

The following invariant must be observable atomically:

```text
EvaluationRun = SUCCEEDED
⇔ exactly one official EvaluationResult exists
```

A committed `SUCCEEDED` EvaluationRun without its official EvaluationResult is
not valid P0 state.

---

## 36. Fail Evaluation

Conceptual command:

```text
FailEvaluationCommand
├── evaluation_run_id
└── error_info
```

Result:

```text
EvaluationRun.status = FAILED
```

A FAILED EvaluationRun produces no official EvaluationResult.

---

## 37. Quality Gate Policy Registration

A plugin or domain configuration may provide a declarative policy definition.

Core Evaluation owns the lifecycle of the registered policy.

Conceptual command:

```text
RegisterQualityGatePolicyCommand
├── policy_key
├── version
├── source_plugin_registration_id [nullable]
├── conditions[]
├── combination_rule
├── created_by
└── metadata
```

Result:

```text
QualityGatePolicy
├── id
├── policy_key
├── version
├── source_plugin_registration_id
├── conditions
├── combination_rule
├── status
├── created_at
├── created_by
└── metadata
```

Once registered or used, lifecycle-relevant policy definition is immutable.

Changing thresholds or rule structure creates a new policy version.

Policy version and plugin version remain independent.

---

## 38. Policy Eligibility Query

Before Workflow enters `IN_PROGRESS`, the exact policy must be resolved and
pinned.

Conceptually:

```text
requireActivePolicy(policy_id)
    -> QualityGatePolicySnapshot
```

The query must not silently select a different policy version.

A disabled policy remains available for historical provenance but is not
eligible for new gate execution.

---

## 39. Quality Gate Evaluation

Conceptual command:

```text
EvaluateQualityGateCommand
├── evaluation_result_id
└── quality_gate_policy_id
```

The Core mechanism:

1. loads the immutable EvaluationResult;
2. loads the exact pinned QualityGatePolicy;
3. verifies required metrics/evidence are available;
4. applies declarative conditions;
5. applies the combination rule;
6. persists an immutable QualityGateResult.

Success result:

```text
QualityGateEvaluation
└── quality_gate_result
    ├── decision = PASS | FAIL
    └── evaluated_conditions
```

Both PASS and FAIL are successful gate evaluations.

---

## 40. Quality Gate Technical Failure

If the policy cannot be validly evaluated, for example because a required
metric is absent:

```text
no QualityGateResult
```

The Evaluation module returns a technical Quality Gate failure to Workflow.

It must not manufacture:

```text
QualityGateResult = FAIL
```

because FAIL means policy execution succeeded.

---

## 41. Quality Gate Policy Provider Boundary

A Domain Plugin may expose:

```text
QualityGatePolicyProvider
```

which returns declarative policy data.

The provider does not execute lifecycle PASS/FAIL.

The preferred lifecycle sequence is:

```text
plugin/domain config supplies policy definition
→ Core registers/version-controls QualityGatePolicy
→ Workflow pins exact Core policy version
→ EvaluationResult produced
→ Core evaluates pinned policy
```

The policy used for a decision must already have stable Core identity before
that decision is made.

---

## 42. Evaluation Invariants

The public interface must enforce:

```text
Workflow 1 → 0..1 EvaluationRun in P0
```

```text
EvaluationRun FAILED → 0 EvaluationResult
```

```text
EvaluationRun SUCCEEDED → exactly 1 EvaluationResult
```

```text
EvaluationResult is immutable evidence
```

```text
QualityGateResult exists only after successful gate evaluation
```

```text
QualityGateResult = FAIL is not technical failure
```

```text
QualityGateResult references exact QualityGatePolicy version
```

```text
no QualityGateRun entity in P0
```

---

# Part VI — Human Review Module

## 43. Human Review Ownership

The Human Review module owns:

```text
ReviewTask
ReviewDecision
reviewer identity associated with decision
decision time
review metadata
```

It does not own Workflow state transitions.

---

## 44. Human Review Public Interface

Conceptually:

```text
HumanReviewCommandService

createReviewTask(command)
    -> ReviewTaskSnapshot

recordDecision(command)
    -> ReviewCompletion
```

Queries:

```text
HumanReviewQueryService

getReviewTask(review_task_id)
getReviewDecision(review_decision_id)
findReviewTaskByQualityGateResult(quality_gate_result_id)
listPendingReviewTasks(...)
```

---

## 45. Create Review Task

Conceptual command:

```text
CreateReviewTaskCommand
├── quality_gate_result_id
└── metadata
```

Precondition:

```text
QualityGateResult.decision = PASS
```

Result:

```text
ReviewTask
├── id
├── quality_gate_result_id
├── status = PENDING
├── created_at
└── metadata
```

P0 cardinality:

```text
PASS QualityGateResult 1 → 0..1 ReviewTask
FAIL QualityGateResult 1 → 0 ReviewTask
```

The command must reject duplicate creation for the same PASS gate result.

---

## 46. Record Review Decision

Conceptual command:

```text
RecordReviewDecisionCommand
├── review_task_id
├── decision
├── reviewer_id
├── comment / reason
└── metadata
```

Allowed decisions:

```text
APPROVE
REJECT
```

Preconditions:

```text
ReviewTask.status = PENDING
no ReviewDecision exists
```

Result:

```text
ReviewCompletion
├── review_task
│   └── status = COMPLETED
└── review_decision
```

Within the Human Review module, the following must commit atomically:

```text
persist ReviewDecision
+
ReviewTask PENDING → COMPLETED
```

A COMPLETED task without exactly one decision is invalid.

---

## 47. Review Decision Technical Failure

If the decision cannot be persisted consistently:

```text
no ReviewDecision committed
ReviewTask remains PENDING
```

The command returns a technical persistence failure.

Workflow must remain:

```text
WAITING_FOR_REVIEW
```

The reviewer may retry.

A temporary decision-write failure does not create a new Workflow and does not
convert the existing Workflow to terminal `FAILED`.

---

## 48. Human Review Invariants

The public interface must enforce:

```text
PENDING ReviewTask → no ReviewDecision
```

```text
COMPLETED ReviewTask → exactly one ReviewDecision
```

```text
ReviewTask 1 → 0..1 ReviewDecision
```

```text
later conflicting review submission → reject, do not rewrite history
```

ReviewDecision references ReviewTask and derives upstream ModelVersion,
EvaluationResult, and Quality Gate identity through the provenance chain.

---

# Part VII — Plugin Management Module

## 49. Plugin Management Ownership

Plugin Management / Registry owns:

```text
PluginRegistration
plugin release identity
plugin metadata
capability declarations
validation state
operational status
artifact_ref
artifact_hash
resolution
historical lookup
```

It does not own domain computation.

---

## 50. Plugin Registry Public Interface

Conceptually:

```text
PluginRegistryCommandService

registerPlugin(command, actor)
    -> PluginRegistrationSnapshot

enablePlugin(plugin_registration_id, actor)
    -> PluginRegistrationSnapshot

disablePlugin(plugin_registration_id, actor)
    -> PluginRegistrationSnapshot
```

Queries and resolution:

```text
PluginRegistryQueryService

getRegistration(plugin_registration_id)
findExact(plugin_id, version)
listRegistrations(...)

PluginResolver

resolveExact(command)
    -> ResolvedCapability
```

---

## 51. Register Plugin

Conceptual command:

```text
RegisterPluginCommand
├── plugin_id
├── version
├── name
├── domain_type
├── capabilities[]
├── artifact_ref
├── artifact_hash
└── registration_metadata
```

Registration validates:

1. required metadata;
2. immutable `(plugin_id, version)` uniqueness;
3. artifact identity/integrity information;
4. capability declarations;
5. corresponding capability implementations;
6. Domain Contract compatibility.

Only a valid registration may become usable for new execution.

---

## 52. Immutable Plugin Release Identity

The pair:

```text
(plugin_id, version)
```

is immutable release identity.

A different implementation must not overwrite an existing release identity.

Implementation changes require a new version.

P0 does not require idempotent re-registration of the exact same artifact.

---

## 53. Plugin Status

Minimum conceptual operational states:

```text
ACTIVE
DISABLED
INVALID
```

Rules:

```text
ACTIVE
→ eligible for new capability execution
```

```text
DISABLED
→ historical lookup allowed
→ new capability execution forbidden
```

```text
INVALID
→ execution forbidden
```

Disabling is not deletion.

---

## 54. Exact Capability Resolution

Conceptual request:

```text
ResolvePluginCapabilityCommand
├── plugin_id / plugin_registration_id
├── exact_version
└── required_capability
```

Resolution verifies:

```text
exact registration exists
validation status acceptable
status ACTIVE
required capability declared
compatible implementation exists
artifact identity/integrity available
```

Result:

```text
ResolvedCapability
├── plugin_registration_id
├── plugin_id
├── version
├── capability_type
└── invocable capability handle / adapter
```

The concrete handle representation is implementation-specific.

---

## 55. Execution-Time Status Recheck

Exact plugin identity is pinned before Workflow execution.

Operational status is rechecked immediately before each new plugin capability
begins.

Therefore:

```text
pinned version exists
but becomes DISABLED before next capability starts
→ that capability must not begin
→ Workflow handles technical failure
```

If the capability already started before the disable action, P0 does not force
termination.

---

## 56. No Latest-Version Substitution

Resolver must never silently replace:

```text
plugin 1.0.0
```

with:

```text
plugin 1.1.0
```

after exact lifecycle context is pinned.

A UI may offer "latest recommended" only before Workflow execution, and that
selection must resolve to an exact version before `IN_PROGRESS`.

---

# Part VIII — Domain Contract

## 57. Domain Plugin Metadata

Every plugin exposes conceptual metadata:

```text
PluginMetadata
├── plugin_id
├── name
├── version
├── domain_type
└── capabilities
```

Capability declarations must match actual compatible implementations.

---

## 58. Validation Capability

Conceptual interface:

```text
ValidationCapability

validate(ValidationInput)
    -> ValidationOutput
```

Input:

```text
ValidationInput
├── dataset_ref / artifact_ref
├── metadata
└── validation_context
```

Output:

```text
ValidationOutput
├── valid
├── violations[]
├── warnings[]
├── summary
└── output_metadata
```

Rules:

- validation reports problems;
- validation does not silently repair input;
- `valid = false` is a domain outcome, not a technical failure;
- technical invocation failure produces no ValidationResult.

---

## 59. Preprocessing Capability

Conceptual interface:

```text
PreprocessingCapability

preprocess(PreprocessingInput)
    -> PreprocessingOutput
```

Input:

```text
PreprocessingInput
├── source_data_ref
├── preprocessing_config
└── execution_context
```

Output:

```text
PreprocessingOutput
├── prepared_data_ref
├── preprocessing_summary
├── applied_config
└── output_metadata
```

The plugin returns a prepared artifact reference.

Core creates the official `PreparedDataArtifact`.

---

## 60. Training Capability

Conceptual interface:

```text
TrainingCapability

train(TrainingInput)
    -> TrainingOutput
```

Input:

```text
TrainingInput
├── dataset_ref / prepared_data_ref
├── training_config
├── run_context
└── domain_parameters
```

Output:

```text
TrainingOutput
├── produced_model_artifact
├── training_summary
├── training_metrics
└── output_metadata
```

The plugin output is not a ModelVersion.

Core registers the official ModelVersion.

---

## 61. Evaluation Capability

Conceptual interface:

```text
EvaluationCapability

evaluate(EvaluationInput)
    -> EvaluationOutput
```

Input:

```text
EvaluationInput
├── model_ref
├── evaluation_data_ref
├── evaluation_config
└── evaluation_context
```

Output:

```text
EvaluationOutput
├── metrics
├── summary
├── artifacts
└── output_metadata
```

The plugin computes metrics.

Core applies Quality Gate policy.

---

## 62. Quality Gate Policy Provider

Conceptual interface:

```text
QualityGatePolicyProvider

getPolicy(...)
    -> declarative QualityGatePolicy definition
```

The exact method signature remains implementation-specific.

The returned policy is data, not arbitrary lifecycle-changing executable logic.

Core owns:

```text
policy identity
versioning
persistence
historical integrity
status
evaluation
enforcement
```

---

## 63. Plugin Restrictions

No capability implementation may:

- directly modify Core persistence;
- directly transition Workflow state;
- create Core ModelVersion records;
- create EvaluationResult records in Core storage;
- create ReviewDecision records;
- approve or reject a model;
- bypass Quality Gate enforcement;
- query another Core module's private persistence model.

---

# Part IX — Workflow Module

## 64. Workflow Module Ownership

Workflow owns:

```text
Workflow
WorkflowState
ValidationResult
state-transition rules
lifecycle orchestration
failure outcome
pinned lifecycle context
```

Workflow does not own the detailed statuses of:

```text
PreprocessingOperation
TrainingRun
EvaluationRun
ReviewTask
```

---

## 65. Workflow State

P0 states:

```text
CREATED
IN_PROGRESS
WAITING_FOR_REVIEW
VALIDATION_FAILED
GATE_FAILED
APPROVED
REJECTED
FAILED
```

Non-terminal:

```text
CREATED
IN_PROGRESS
WAITING_FOR_REVIEW
```

Terminal:

```text
VALIDATION_FAILED
GATE_FAILED
APPROVED
REJECTED
FAILED
```

There is no generic `COMPLETED` state.

---

## 66. Workflow Public Interface

External/use-case level:

```text
WorkflowCommandService

createWorkflow(command, actor)
    -> WorkflowSnapshot

startWorkflow(workflow_id, actor)
    -> WorkflowSnapshot

submitReviewDecision(command, actor)
    -> WorkflowSnapshot
```

Internal orchestration:

```text
WorkflowOrchestrator

executeValidation(workflow_id)
executePreprocessingIfRequired(workflow_id)
executeTraining(workflow_id)
registerModelVersion(workflow_id)
executeEvaluation(workflow_id)
executeQualityGate(workflow_id)
createReviewTaskAfterPass(workflow_id)
```

Queries:

```text
WorkflowQueryService

getWorkflow(workflow_id)
getWorkflowContext(workflow_id)
deriveCurrentStage(workflow_id)
```

The exact orchestration execution model may be synchronous or background-driven
later.

The interface semantics remain the same.

---

## 67. Create Workflow

Conceptual command:

```text
CreateWorkflowCommand
├── source_dataset_version_id
├── evaluation_dataset_version_id
├── plugin_registration_id
├── quality_gate_policy_id
├── lifecycle_config
├── initiated_by
└── metadata
```

Initial result:

```text
Workflow.state = CREATED
```

No downstream execution entity may begin while Workflow remains `CREATED`.

---

## 68. Pre-Execution Validation and Pinning

Before:

```text
CREATED → IN_PROGRESS
```

Workflow verifies:

- requesting actor is authorized;
- exact source DatasetVersion exists;
- exact evaluation DatasetVersion exists;
- exact PluginRegistration exists;
- plugin is eligible;
- capabilities required by configured lifecycle path are available;
- lifecycle configuration is structurally valid;
- exact QualityGatePolicy exists and is eligible;
- required references can be resolved.

Once accepted, the Workflow pins exact context.

The source and evaluation Dataset Versions may be equal, but both IDs remain
explicit fields of the Workflow.

There is no silent version substitution after this point.

---

## 69. Required Capabilities for the P0 Reference Training Lifecycle

The capability-oriented plugin model allows plugins with different capability
sets.

For the P0 reference training lifecycle defined by the current requirements:

```text
VALIDATION
TRAINING
EVALUATION
```

are required capabilities.

```text
PREPROCESSING
```

is required only when the selected lifecycle configuration uses preprocessing.

```text
QUALITY_GATE_POLICY
```

provider capability is optional when an eligible Core-managed policy is already
provided through domain/framework configuration.

Therefore a plugin may be validly registered without every capability, but it
is not eligible for a Workflow path that requires a capability it does not
provide.

---

## 70. Validation Orchestration

Conceptual sequence:

```text
Workflow IN_PROGRESS
→ resolve/recheck ValidationCapability
→ build ValidationInput
→ invoke plugin
```

If invocation succeeds:

```text
ValidationOutput
→ persist ValidationResult
```

The ValidationInput in the P0 reference lifecycle targets the Workflow's
`source_dataset_version_id`. The separately pinned evaluation DatasetVersion
does not create a second ValidationResult in P0.

If:

```text
valid = true
```

Workflow remains:

```text
IN_PROGRESS
```

If:

```text
valid = false
```

the persistence of ValidationResult and transition to:

```text
VALIDATION_FAILED
```

must be committed consistently.

No downstream operation starts afterward.

If invocation fails technically:

```text
no ValidationResult
→ Workflow FAILED
```

---

## 71. ValidationResult Interface

Conceptually internal Workflow command:

```text
RecordValidationResultCommand
├── workflow_id
├── valid
├── violations[]
├── warnings[]
├── summary
└── metadata
```

Result:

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

ValidationResult does not duplicate:

```text
dataset_version_id
plugin_registration_id
```

Those are derived through Workflow pinned context.

P0 permits at most one ValidationResult per Workflow.

---

## 72. Preprocessing Orchestration

If lifecycle configuration requires preprocessing:

```text
ValidationResult.valid = true
→ create PreprocessingOperation
→ execute PreprocessingCapability
→ register PreparedDataArtifact
→ operation SUCCEEDED
```

If preprocessing fails:

```text
PreprocessingOperation FAILED
→ Workflow FAILED
```

If preprocessing is not configured, Workflow uses the source DatasetVersion
directly as training input.

---

## 73. Training Orchestration

Conceptual sequence:

```text
create TrainingRun
→ verify exact effective input
→ resolve/recheck TrainingCapability
→ TrainingRun RUNNING
→ invoke plugin
```

On plugin success:

```text
TrainingRun SUCCEEDED
→ register ModelVersion
```

If training fails:

```text
TrainingRun FAILED
→ Workflow FAILED
```

If training succeeds but ModelVersion registration fails:

```text
TrainingRun SUCCEEDED
no official ModelVersion
→ Workflow FAILED
```

Workflow remains `IN_PROGRESS` throughout the successful training and model
registration stages.

---

## 74. Evaluation Orchestration

Conceptual sequence:

```text
ModelVersion exists
→ create EvaluationRun
→ resolve/recheck EvaluationCapability
→ EvaluationRun RUNNING
→ invoke plugin
→ persist EvaluationResult
```

On success:

```text
EvaluationRun SUCCEEDED
EvaluationResult exists
Workflow remains IN_PROGRESS
```

On technical failure:

```text
EvaluationRun FAILED
no EvaluationResult
→ Workflow FAILED
```

---

## 75. Quality Gate Orchestration

Conceptual sequence:

```text
EvaluationResult
+
Workflow.pinned QualityGatePolicy
→ Core Quality Gate evaluation
```

Valid FAIL:

```text
persist QualityGateResult = FAIL
→ Workflow GATE_FAILED
```

Valid PASS:

```text
persist QualityGateResult = PASS
→ continue to ReviewTask creation
```

Technical gate failure:

```text
no QualityGateResult
→ Workflow FAILED
```

---

## 76. Review Task Creation After PASS

PASS is necessary but insufficient for:

```text
WAITING_FOR_REVIEW
```

Required sequence:

```text
QualityGateResult = PASS
→ create ReviewTask
→ ReviewTask = PENDING
→ Workflow WAITING_FOR_REVIEW
```

If ReviewTask creation fails:

```text
QualityGateResult PASS remains historical
no valid ReviewTask
→ Workflow FAILED
```

Workflow must never commit `WAITING_FOR_REVIEW` without an actionable PENDING
ReviewTask.

---

## 77. Human Decision Orchestration

Approval sequence:

```text
Workflow WAITING_FOR_REVIEW
ReviewTask PENDING
→ persist APPROVE ReviewDecision
→ ReviewTask COMPLETED
→ Workflow APPROVED
```

Rejection sequence:

```text
Workflow WAITING_FOR_REVIEW
ReviewTask PENDING
→ persist REJECT ReviewDecision
→ ReviewTask COMPLETED
→ Workflow REJECTED
```

No terminal state transition occurs before the explicit ReviewDecision is
persisted.

---

## 78. Review Persistence Failure

If:

```text
Reviewer submitted APPROVE / REJECT
```

but decision persistence fails:

```text
no ReviewDecision committed
ReviewTask remains PENDING
Workflow remains WAITING_FOR_REVIEW
```

The caller may retry.

The Workflow must not become `FAILED` only because of this temporary
review-write failure.

---

## 79. Terminal Workflow Rule

Once Workflow reaches:

```text
VALIDATION_FAILED
GATE_FAILED
APPROVED
REJECTED
FAILED
```

it cannot return to a non-terminal state in P0.

A later lifecycle attempt creates a new Workflow.

No P0 command such as:

```text
retryWorkflowInPlace(...)
reopenWorkflow(...)
appendSecondTrainingRun(...)
```

should exist.

---

# Part X — Audit and Provenance Module

## 80. Audit Ownership

Audit / Provenance owns:

```text
AuditEvent
supporting provenance/query information when needed
```

It does not become owner of all lifecycle entities.

Audit answers:

```text
who did what, and when?
```

Provenance answers:

```text
where did this artifact or decision come from?
```

---

## 81. Audit Write Interface

Conceptually:

```text
AuditCommandService

recordEvent(command)
    -> AuditEventSnapshot
```

Command:

```text
RecordAuditEventCommand
├── event_type
├── actor_id [nullable for system action]
├── occurred_at
├── target_type
├── target_id
├── details
└── metadata
```

Event taxonomy may be refined later.

Examples include:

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

---

## 82. Provenance Query Interface

Conceptually:

```text
ProvenanceQueryService

getModelProvenance(model_version_id)
    -> ModelProvenanceView

getWorkflowProvenance(workflow_id)
    -> WorkflowProvenanceView

getReviewDecisionProvenance(review_decision_id)
    -> ReviewDecisionProvenanceView
```

The implementation may assemble these views by calling module query interfaces
or by using an explicitly designed read projection.

It must not create duplicate ownership merely for convenience.

---

## 83. Provenance View

A conceptual Workflow provenance view may expose:

```text
Workflow
├── Source DatasetVersion
├── Evaluation DatasetVersion
├── ValidationResult [source dataset]
├── PreprocessingOperation [optional, source dataset]
│   └── PreparedDataArtifact
├── TrainingRun
│   └── ModelVersion
│       └── EvaluationRun
│           └── EvaluationResult
│               └── QualityGateResult
│                   └── ReviewTask [PASS only]
│                       └── ReviewDecision
├── PluginRegistration
└── QualityGatePolicy
```

Missing future/downstream entities are represented as absent, not fabricated.

---

# Part XI — Cross-Module Transaction Boundaries

## 84. Transaction Design Goal

The modular monolith permits local transactions across multiple module
capabilities when required to preserve a lifecycle invariant.

This does not permit one module to bypass another module's interface and write
its tables directly.

A transaction boundary coordinates public module operations while ownership
remains intact.

---

## 85. No Transaction Across Plugin Computation

Do not hold an ordinary database transaction open across:

```text
ValidationCapability.validate(...)
PreprocessingCapability.preprocess(...)
TrainingCapability.train(...)
EvaluationCapability.evaluate(...)
```

Use short transactions before and after execution.

This avoids coupling database lock duration to ML/CV runtime duration.

---

## 86. Preprocessing Completion Boundary

The following should commit together inside Dataset ownership:

```text
create official PreparedDataArtifact
+
PreprocessingOperation → SUCCEEDED
```

If this commit fails:

```text
no committed SUCCEEDED operation without official artifact
```

Workflow then handles the technical failure.

---

## 87. Evaluation Completion Boundary

The following should commit together inside Evaluation ownership:

```text
persist EvaluationResult
+
EvaluationRun → SUCCEEDED
```

If this commit fails:

```text
no committed SUCCEEDED EvaluationRun without EvaluationResult
```

Workflow transitions to technical `FAILED`.

---

## 88. Validation Rejection Boundary

For:

```text
ValidationOutput.valid = false
```

the following should commit consistently at the orchestration/application
transaction boundary:

```text
persist ValidationResult(valid=false)
+
Workflow IN_PROGRESS → VALIDATION_FAILED
```

This prevents a terminal validation outcome without its required evidence.

---

## 89. Quality Gate FAIL Boundary

For a successfully evaluated FAIL gate:

```text
persist QualityGateResult(FAIL)
+
Workflow IN_PROGRESS → GATE_FAILED
```

should commit consistently.

This prevents `GATE_FAILED` without a valid FAIL QualityGateResult.

---

## 90. Quality Gate PASS Boundary

PASS is persisted first as immutable gate evidence:

```text
persist QualityGateResult(PASS)
```

Then ReviewTask creation is attempted.

The next invariant boundary is:

```text
create ReviewTask(PENDING)
+
Workflow IN_PROGRESS → WAITING_FOR_REVIEW
```

If that second boundary fails:

```text
PASS QualityGateResult remains
no valid ReviewTask
Workflow must not be WAITING_FOR_REVIEW
```

Workflow is then recorded as terminal `FAILED` according to the Workflow state
model.

---

## 91. Human Review Completion Boundary

The strongest P0 cross-module consistency requirement is:

```text
persist ReviewDecision
+
ReviewTask PENDING → COMPLETED
+
Workflow WAITING_FOR_REVIEW → APPROVED / REJECTED
```

In the modular monolith, the preferred implementation is one local application
transaction spanning the Human Review public command and Workflow transition.

The transaction must still call module-owned interfaces; it must not directly
write another module's repository.

If the transaction fails:

```text
no ReviewDecision committed
ReviewTask remains PENDING
Workflow remains WAITING_FOR_REVIEW
```

This matches the defined retry semantics.

---

## 92. Audit Within Critical Transactions

Where practical in the modular monolith, the AuditEvent describing a critical
state transition should be recorded as part of the same application
transaction or in a consistency-preserving mechanism tied to that transaction.

The exact audit persistence mechanism remains implementation-specific.

The lifecycle invariant takes priority: a missing or duplicate business
artifact must never be introduced merely to simplify audit handling.

---

# Part XII — Concurrency and Idempotency

## 93. Workflow Transition Guard

Every Workflow transition must compare the current state with the expected
source state.

Conceptually:

```text
transition(
    workflow_id,
    expected_state,
    target_state,
    required_evidence
)
```

If the current state no longer matches:

```text
reject transition
```

Do not overwrite the newer state.

The exact mechanism may use locking, compare-and-set semantics, version columns,
or another persistence technique.

---

## 94. Duplicate Validation Prevention

P0 permits:

```text
Workflow 1 → 0..1 ValidationResult
```

Repeated delivery or duplicated orchestration must not create multiple
ValidationResults for one Workflow.

---

## 95. Duplicate Operation Prevention

P0 permits at most:

```text
one PreprocessingOperation per Workflow
one TrainingRun per Workflow
one EvaluationRun per Workflow
```

Concurrent creation attempts must not produce duplicates.

The enforcement mechanism may include:

- module logic;
- persistence uniqueness;
- idempotency token;
- optimistic locking;
- a combination.

The exact choice is deferred.

---

## 96. Duplicate Artifact Prevention

P0 permits:

```text
PreprocessingOperation → 0..1 PreparedDataArtifact
TrainingRun            → 0..1 ModelVersion
EvaluationRun          → 0..1 EvaluationResult
```

Repeated completion calls must not create multiple official outputs.

---

## 97. Duplicate Review Task Prevention

For one PASS QualityGateResult:

```text
0..1 ReviewTask
```

A repeated or concurrent create request must either:

- return the already-existing task where the implementation defines safe
  idempotent behavior; or
- reject the duplicate.

It must never create a second official ReviewTask.

---

## 98. Duplicate Review Decision Prevention

For one ReviewTask:

```text
0..1 ReviewDecision
```

The first successfully persisted valid decision fixes the Human Review outcome.

A later conflicting request is rejected.

Historical ReviewDecision is never overwritten.

---

## 99. Low-Level Retry

Low-level infrastructure retry is permitted only when the call is safe and
idempotent.

It must not create:

```text
second TrainingRun
second EvaluationRun
second ReviewTask
second ReviewDecision
duplicate official lifecycle artifact
```

P0 does not expose business-level in-Workflow retry.

---

# Part XIII — Authorization

## 100. Authorization Location

Authorization is a Core/framework concern.

It is checked before protected operations execute.

Domain Plugins do not make final authorization decisions for Core lifecycle
operations.

---

## 101. Minimum Command Authorization

Conceptually:

| Operation | Required role |
|---|---|
| Register Dataset | ML_ENGINEER |
| Create Dataset Version | ML_ENGINEER |
| Create/start lifecycle Workflow | ML_ENGINEER |
| Submit Human Review decision | REVIEWER |
| Register/enable/disable Domain Plugin | ADMIN |
| Inspect protected provenance | authorized role according to policy |

One physical user may hold multiple roles.

P0 does not require segregation of duties.

---

# Part XIV — Error and Outcome Semantics

## 102. Error Categories

The implementation should distinguish at least:

### Authorization failure

The actor does not hold the required role.

### Not found

An exact referenced entity/version does not exist.

### Invalid lifecycle state

The requested command is not allowed in the current state.

### Invariant violation

The requested change would violate lifecycle provenance or cardinality.

### Conflict / duplicate

A unique lifecycle output or immutable release already exists.

### Plugin unavailable

The exact pinned plugin release cannot begin a required capability.

### Capability unavailable

The plugin does not provide the capability required by the configured path.

### Domain capability technical failure

Plugin invocation cannot complete technically.

### Persistence technical failure

Core cannot commit required lifecycle evidence consistently.

### Quality Gate technical failure

The exact policy cannot be validly evaluated against the EvaluationResult.

These categories are conceptual.

Exact error codes and exception classes remain implementation-specific.

---

## 103. Outcomes That Are Not Errors

The following must not use technical-error semantics:

```text
ValidationResult.valid = false
```

Outcome:

```text
VALIDATION_FAILED
```

```text
QualityGateResult.decision = FAIL
```

Outcome:

```text
GATE_FAILED
```

```text
ReviewDecision.decision = REJECT
```

Outcome:

```text
REJECTED
```

---

# Part XV — Derived Current Stage

## 104. Workflow State Is Not Detailed Stage

When:

```text
Workflow = IN_PROGRESS
```

a query may derive a display stage from lifecycle records.

Examples:

```text
no ValidationResult
→ VALIDATING
```

```text
ValidationResult.valid = true
PreprocessingOperation RUNNING
→ PREPROCESSING
```

```text
TrainingRun RUNNING
→ TRAINING
```

```text
ModelVersion exists
EvaluationRun RUNNING
→ EVALUATING
```

```text
EvaluationResult exists
no QualityGateResult
→ QUALITY_GATE
```

These labels are read projections only.

They must not become new WorkflowState values.

---

## 105. Current Stage Query

Conceptually:

```text
deriveCurrentStage(workflow_id)
    -> WorkflowStageView
```

Possible view values may include:

```text
PRE_EXECUTION
VALIDATING
PREPROCESSING
TRAINING
MODEL_REGISTRATION
EVALUATING
QUALITY_GATE
WAITING_FOR_REVIEW
TERMINAL
```

These are presentation/query concepts.

The exact display enum is not part of the persisted Workflow state model.

---

# Part XVI — Entity-to-Module Mapping

## 106. Ownership Table

| Entity / Concept | Owning Module | Main Public Interface |
|---|---|---|
| Dataset | Dataset | DatasetCommandService / DatasetQueryService |
| DatasetVersion | Dataset | DatasetCommandService / DatasetQueryService |
| ValidationResult | Workflow | WorkflowOrchestrator / WorkflowQueryService |
| PreprocessingOperation | Dataset | DatasetCommandService |
| PreparedDataArtifact | Dataset | DatasetCommandService / DatasetQueryService |
| TrainingRun | Model Lifecycle | ModelLifecycleCommandService |
| ModelVersion | Model Lifecycle | ModelLifecycleCommandService / QueryService |
| EvaluationRun | Evaluation | EvaluationCommandService |
| EvaluationResult | Evaluation | EvaluationCommandService / QueryService |
| QualityGatePolicy | Evaluation | EvaluationCommandService / QueryService |
| QualityGateResult | Evaluation | EvaluationCommandService / QueryService |
| ReviewTask | Human Review | HumanReviewCommandService / QueryService |
| ReviewDecision | Human Review | HumanReviewCommandService / QueryService |
| PluginRegistration | Plugin Management | PluginRegistryCommandService / Resolver |
| Workflow | Workflow | WorkflowCommandService / WorkflowOrchestrator |
| AuditEvent | Audit / Provenance | AuditCommandService |
| Provenance views | Audit / Provenance | ProvenanceQueryService |

---

## 107. Producer Relationship Table

| Producer / Context | Official Output |
|---|---|
| Successful Domain Validation | ValidationResult |
| Successful PreprocessingOperation | PreparedDataArtifact |
| Successful TrainingRun | eligible model artifact, then optional official ModelVersion registration |
| Successful EvaluationRun | EvaluationResult |
| Successful Quality Gate execution | QualityGateResult |
| PASS QualityGateResult | eligible ReviewTask creation |
| Completed ReviewTask | ReviewDecision |
| Workflow orchestration | Workflow state outcome |

This distinction prevents plugin/runtime outputs from being confused with
official Core lifecycle entities.

---

# Part XVII — Primary End-to-End Interface Flow

## 108. Happy Path

```text
ML Engineer
    |
    v
WorkflowCommandService.createWorkflow(...)
    |
    v
Workflow CREATED
    |
    | validate/pin exact context
    v
Workflow IN_PROGRESS
    |
    | ValidationCapability
    v
ValidationResult.valid = true
    |
    | optional
    v
PreprocessingOperation
    |
    v
PreparedDataArtifact
    |
    v
TrainingRun
    |
    | TrainingCapability
    v
TrainingRun SUCCEEDED
    |
    v
ModelVersion
    |
    v
EvaluationRun
    |
    | EvaluationCapability
    v
EvaluationResult
    |
    | Core Quality Gate
    v
QualityGateResult PASS
    |
    v
ReviewTask PENDING
    |
    v
Workflow WAITING_FOR_REVIEW
    |
    | Reviewer APPROVE
    v
ReviewDecision APPROVE
    |
    v
ReviewTask COMPLETED
    |
    v
Workflow APPROVED
```

---

## 109. Domain Validation Rejection

```text
Workflow IN_PROGRESS
→ ValidationCapability returns valid=false
→ persist ValidationResult
→ Workflow VALIDATION_FAILED
→ stop
```

No preprocessing, training, evaluation, gate decision, or ReviewTask is
created afterward.

---

## 110. Training Technical Failure

```text
TrainingRun RUNNING
→ plugin/runtime failure
→ TrainingRun FAILED
→ Workflow FAILED
```

No ModelVersion is registered.

---

## 111. Evaluation Technical Failure

```text
EvaluationRun RUNNING
→ plugin/runtime failure
→ EvaluationRun FAILED
→ no EvaluationResult
→ no QualityGateResult
→ Workflow FAILED
```

---

## 112. Gate FAIL

```text
EvaluationResult
→ policy evaluates successfully
→ QualityGateResult FAIL
→ Workflow GATE_FAILED
→ no ReviewTask
```

This is a valid quality outcome.

---

## 113. Gate Technical Failure

```text
EvaluationResult
→ pinned policy cannot be validly evaluated
→ no QualityGateResult
→ Workflow FAILED
```

---

## 114. Review Decision Persistence Failure

```text
Workflow WAITING_FOR_REVIEW
ReviewTask PENDING
Reviewer submits decision
→ persistence transaction fails
→ no ReviewDecision
→ ReviewTask PENDING
→ Workflow WAITING_FOR_REVIEW
→ reviewer may retry
```

---

# Part XVIII — P0 Reference Workflow Capability Eligibility

## 115. Plugin Eligibility Matrix

For the reference end-to-end training Workflow:

| Capability | Requirement |
|---|---|
| VALIDATION | Required |
| PREPROCESSING | Required only when configured |
| TRAINING | Required |
| EVALUATION | Required |
| QUALITY_GATE_POLICY provider | Optional if exact Core-managed policy is already supplied |

A plugin may still be registered if it exposes a smaller valid capability set.

Such a plugin simply cannot be selected for a lifecycle path whose required
capabilities it does not satisfy.

---

# Part XIX — Deferred Implementation Decisions

## 116. Explicitly Deferred

This document intentionally does not decide:

- programming language;
- framework;
- SQL vs NoSQL;
- ORM;
- primary-key representation;
- physical table design;
- indexing;
- HTTP endpoint design;
- UI design;
- synchronous vs asynchronous Workflow runner;
- background-worker technology;
- queueing;
- exact optimistic/pessimistic locking mechanism;
- exact idempotency-key storage;
- exact audit persistence mechanism;
- JSON vs normalized metric storage;
- artifact storage technology;
- exact hash implementation for large datasets;
- cache strategy;
- event sourcing;
- CQRS infrastructure;
- distributed transactions;
- microservices extraction.

These choices must not change the lifecycle invariants defined here.

---

## 117. Evaluation Dataset Pinning Decision

P0 explicitly stores both:

```text
Workflow.source_dataset_version_id
Workflow.evaluation_dataset_version_id
```

before the Workflow enters `IN_PROGRESS`.

The two IDs may be equal.

Example using one version for both roles:

```text
source_dataset_version_id     = dataset-v3
evaluation_dataset_version_id = dataset-v3
```

Example using external evaluation data:

```text
source_dataset_version_id     = train-v3
evaluation_dataset_version_id = external-test-v1
```

`EvaluationRun.evaluation_dataset_version_id` must equal the exact evaluation
DatasetVersion pinned by the Workflow.

The evaluation DatasetVersion is a Core lifecycle reference and must not be
hidden inside `lifecycle_config`.

P0 does not introduce a second PreprocessingOperation for a separate external
evaluation DatasetVersion. If source and evaluation Dataset Versions differ,
the EvaluationRun consumes the exact evaluation DatasetVersion directly and
does not reference the source-data PreparedDataArtifact.

Supporting independent evaluation-data preprocessing requires an explicit
future lifecycle extension rather than silently reusing the source-data
preprocessing record.

---

## 118. Policy Source Selection

A QualityGatePolicy may originate from:

- Domain Plugin policy provider; or
- associated domain/framework configuration.

The exact policy-selection UI/API is deferred.

Regardless of source:

```text
exact Core QualityGatePolicy version
```

must exist and be pinned before Workflow enters `IN_PROGRESS`.

---

## 119. Execution Scheduling

The contracts in this document do not require the lifecycle to execute in one
synchronous request.

A later implementation may use:

```text
in-process orchestration
background jobs
worker threads/processes
```

provided that:

- module ownership remains intact;
- state transitions remain guarded;
- exact versions remain pinned;
- duplicate official outputs are prevented;
- terminal Workflow rules remain unchanged.

Distributed workers and message queues are not required for P0.

---

# Part XX — Implementation Readiness Rules

## 120. Before Creating the Code Skeleton

The code skeleton should not be generated until the following package/module
boundaries can be represented directly:

```text
dataset
model_lifecycle
workflow
evaluation
human_review
audit_provenance
plugin_management
domain_contract
```

Concrete naming may follow the selected programming language's conventions.

---

## 121. Minimum Interface Tests

Before adding real ML/CV behavior, automated architecture/contract tests should
be able to prove at least:

1. Core modules do not depend on concrete Domain Plugin classes.
2. Domain Plugins cannot access Core repositories through the public contract.
3. Plugin resolver requires exact version.
4. DISABLED plugin cannot start a new capability execution.
5. Source DatasetVersion is not silently replaced by latest.
6. EvaluationRun uses the exact evaluation DatasetVersion pinned by Workflow.
7. Evaluation DatasetVersion is not silently replaced by latest.
8. One Workflow cannot create a second TrainingRun in P0.
9. One Workflow cannot create a second EvaluationRun in P0.
10. `valid=false` produces `VALIDATION_FAILED`, not `FAILED`.
11. Gate FAIL produces `GATE_FAILED`, not technical `FAILED`.
12. Gate PASS alone cannot create `WAITING_FOR_REVIEW`.
13. `WAITING_FOR_REVIEW` requires PENDING ReviewTask.
14. APPROVED requires persisted APPROVE ReviewDecision.
15. REJECTED requires persisted REJECT ReviewDecision.
16. Review write failure leaves Workflow WAITING_FOR_REVIEW.
17. Terminal Workflow cannot reopen.
18. New lifecycle attempt receives new Workflow identity.
19. Failed EvaluationRun has no official EvaluationResult.
20. Quality Gate technical failure has no QualityGateResult.
21. FAIL QualityGateResult has no ReviewTask.
22. Historical PluginRegistration identity remains resolvable.

---

## 122. Minimum Domain Contract Tests

For every plugin registration, contract tests should validate declared
capabilities.

Examples:

```text
declares TRAINING
→ TrainingCapability implementation exists
```

```text
declares EVALUATION
→ EvaluationCapability implementation exists
```

```text
declares VALIDATION
→ ValidationCapability implementation exists
```

```text
declares PREPROCESSING
→ PreprocessingCapability implementation exists
```

```text
declares QUALITY_GATE_POLICY
→ QualityGatePolicyProvider implementation exists
```

A declared capability with no compatible implementation prevents the plugin
release from becoming resolvable.

---

## 123. Minimum Integration Tests

The first implementation should cover these cross-module scenarios:

```text
happy path → APPROVED
human reject → REJECTED
validation valid=false → VALIDATION_FAILED
training technical failure → FAILED
evaluation technical failure → FAILED
gate FAIL → GATE_FAILED
gate technical failure → FAILED
gate PASS + ReviewTask creation failure → FAILED
review persistence failure → remains WAITING_FOR_REVIEW
plugin disabled before capability start → FAILED / capability not started
terminal outcome → second attempt uses new Workflow
```

---

# Part XXI — Summary

## 124. Core Rule

The implementation boundary is:

```text
Workflow
= orchestration

Dataset / Model Lifecycle / Evaluation / Human Review
= lifecycle entity ownership and module behavior

Plugin Management
= exact plugin release validation and resolution

Domain Contract
= structured Core ↔ Plugin computation boundary

Audit / Provenance
= historical action and traceability views
```

## 125. Lifecycle Rule

```text
one Workflow
= one P0 end-to-end lifecycle attempt
```

No terminal Workflow is reopened.

## 126. Domain Rule

```text
Domain Plugin
= domain-specific computation and policy semantics
```

```text
Core
= lifecycle mechanism, persistence, orchestration and enforcement
```

## 127. Evidence Rule

Every terminal lifecycle outcome must be supported by the evidence required by
its semantics.

Examples:

```text
VALIDATION_FAILED
→ ValidationResult.valid = false
```

```text
GATE_FAILED
→ QualityGateResult.decision = FAIL
```

```text
APPROVED
→ ReviewDecision.decision = APPROVE
```

```text
REJECTED
→ ReviewDecision.decision = REJECT
```

```text
FAILED
→ technical failure information / audit context
```

## 128. Implementation Boundary Rule

Code may choose concrete frameworks and persistence mechanisms later, but it
must not weaken:

- module ownership;
- exact version pinning;
- provenance;
- immutable historical evidence;
- Workflow state guards;
- Human Review requirements;
- plugin isolation through contracts;
- duplicate-output prevention;
- terminal-state rules.
