# Workflow State Model

## 1. Purpose

This document defines the P0 Workflow state model for the Domain-Extensible AI Lifecycle Management Framework.

The Workflow is the orchestration-level lifecycle aggregate for one end-to-end attempt. It coordinates validation, optional preprocessing, training, model registration, evaluation, Quality Gate execution, Human Review, and final lifecycle outcome without duplicating the detailed execution status owned by individual lifecycle entities.

This document establishes:
- Workflow states and their semantics;
- allowed state transitions;
- transition guards and required evidence;
- failure classification;
- interaction with ValidationResult, execution entities, Quality Gate, and Human Review;
- retry and terminal-state rules;
- consistency invariants required during implementation.

The Workflow state model is intentionally coarse-grained. Detailed operation states remain owned by:
- PreprocessingOperation;
- TrainingRun;
- EvaluationRun;
- ReviewTask.

Implementation-specific orchestration technology, queueing, transaction APIs, background workers, and persistence framework details are deferred.

## 2. Relationship to Other Design Documents

This state model depends on the existing architecture and lifecycle decisions defined in:
- `architecture.md`;
- `domain-contract.md`;
- `plugin-registry.md`;
- `lifecycle-data-model.md`;
- `requirements.md`;
- `use-cases.md`.

The state model does not replace those documents.

In particular:
- the Domain Contract defines plugin capabilities and structured inputs/outputs;
- the Plugin Registry resolves exact plugin releases;
- the Lifecycle Data Model defines lifecycle entities and provenance;
- the Workflow state model defines orchestration-level progression and terminal outcomes.

## 3. Core Workflow Principle

P0 uses the rule:

> One Workflow represents one end-to-end lifecycle attempt.

A Workflow is not reopened after reaching a terminal state.

If a lifecycle attempt must be repeated because configuration changes, data changes, a previous attempt failed, or the model did not pass Quality Gate, a new Workflow is created.

Example:

```text
WF-10
→ TrainingRun TR-10
→ ModelVersion MV-10
→ EvaluationRun ERUN-10
→ QualityGateResult = FAIL
→ GATE_FAILED
```

A later attempt is:

```text
WF-11
→ new pinned configuration
→ new lifecycle attempt
```

It is not:

```text
WF-10
├── TrainingRun TR-10
├── TrainingRun TR-11
└── TrainingRun TR-12
```

This keeps the P0 provenance path linear and prevents retry semantics from being mixed into a single Workflow.

## 4. Workflow Does Not Duplicate Detailed Execution State

The Workflow state is intentionally coarse.

For example, the Workflow does not introduce states such as:

```text
PREPROCESSING
TRAINING
MODEL_REGISTERED
EVALUATING
```

Those details are represented through the lifecycle entities themselves.

Examples:

```text
Workflow = IN_PROGRESS
PreprocessingOperation = RUNNING
```

```text
Workflow = IN_PROGRESS
TrainingRun = RUNNING
```

```text
Workflow = IN_PROGRESS
EvaluationRun = RUNNING
```

The detailed current stage can therefore be derived from Workflow state plus lifecycle records.

This avoids maintaining two competing state machines for the same execution.

# Part I — P0 Workflow States

## 5. WorkflowState

The P0 Workflow states are:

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

There is no generic `COMPLETED` state in P0.

The final states already communicate the meaningful lifecycle outcome.

## 6. CREATED

`CREATED` means a Workflow record exists but lifecycle execution has not yet been authorized to start.

At this stage, the framework performs pre-execution checks and pins required lifecycle context.

The Workflow must not enter `IN_PROGRESS` until required preconditions are satisfied.

Typical checks include:
- requesting user is authorized to start the lifecycle;
- exact source DatasetVersion exists and is selectable;
- exact evaluation DatasetVersion exists and is selectable;
- exact PluginRegistration exists;
- plugin is eligible for new execution;
- required capabilities are available;
- lifecycle configuration is structurally valid;
- exact QualityGatePolicy version exists and is eligible for the attempt;
- required references can be resolved;
- required configuration is pinned.

No downstream lifecycle execution entity should begin while the Workflow is still `CREATED`.

## 7. IN_PROGRESS

`IN_PROGRESS` means pre-execution checks succeeded and the lifecycle attempt is authorized to execute.

The Workflow remains `IN_PROGRESS` while the framework performs any of the following required stages:

```text
Domain Validation
→ optional Preprocessing
→ Training
→ Model Version registration
→ Evaluation
→ Quality Gate execution
```

`IN_PROGRESS` does not identify which stage is currently active.

That stage is determined from the lifecycle entities and evidence associated with the Workflow.

A Workflow may transition from `IN_PROGRESS` to:
- `VALIDATION_FAILED`;
- `GATE_FAILED`;
- `WAITING_FOR_REVIEW`;
- `FAILED`.

It does not transition directly from `IN_PROGRESS` to `APPROVED` or `REJECTED`.

## 8. WAITING_FOR_REVIEW

`WAITING_FOR_REVIEW` means:
- evaluation completed successfully;
- a valid QualityGateResult exists;
- the QualityGateResult is `PASS`;
- a ReviewTask was successfully created;
- the ReviewTask is `PENDING`;
- no ReviewDecision has yet been successfully persisted.

This state is the only state in which P0 accepts a normal Human Review decision for the Workflow.

The Workflow remains `WAITING_FOR_REVIEW` until an `APPROVE` or `REJECT` ReviewDecision is successfully recorded.

## 9. VALIDATION_FAILED

`VALIDATION_FAILED` is a terminal business/input-validity outcome.

It means:
- Domain Validation executed successfully;
- a ValidationResult exists;
- `ValidationResult.valid = false`.

Typical causes may include domain-specific blocking violations such as unsupported input structure or missing required domain information.

`VALIDATION_FAILED` does not mean the validation mechanism failed technically.

It is therefore distinct from `FAILED`.

No preprocessing, training, evaluation, Quality Gate decision, or ReviewTask may be created after the Workflow enters `VALIDATION_FAILED`.

A new attempt requires a new Workflow.

## 10. GATE_FAILED

`GATE_FAILED` is a terminal model-quality outcome.

It means:
- required lifecycle execution completed far enough to produce an EvaluationResult;
- Quality Gate execution completed successfully;
- a QualityGateResult exists;
- `QualityGateResult.decision = FAIL`.

This state means the model evidence did not satisfy the pinned QualityGatePolicy.

It does not mean the Quality Gate mechanism failed technically.

No ReviewTask is created for a `FAIL` gate result.

A new training or lifecycle attempt requires a new Workflow.

## 11. APPROVED

`APPROVED` is a terminal Human Review outcome.

It requires:
- Workflow was previously `WAITING_FOR_REVIEW`;
- the associated ReviewTask existed and was `PENDING`;
- an explicit ReviewDecision with `decision = APPROVE` was successfully persisted;
- the ReviewTask became `COMPLETED`.

Quality Gate PASS alone is never sufficient for `APPROVED`.

The framework must not infer Human Approval from model metrics, Quality Gate PASS, or absence of rejection.

## 12. REJECTED

`REJECTED` is a terminal Human Review outcome.

It requires:
- Workflow was previously `WAITING_FOR_REVIEW`;
- an explicit ReviewDecision with `decision = REJECT` was successfully persisted;
- the ReviewTask became `COMPLETED`.

A rejected model is not automatically retrained in P0.

A later attempt requires a new Workflow.

## 13. FAILED

`FAILED` is a terminal technical/execution failure.

It means a required lifecycle operation could not complete correctly or a required consistency-preserving Core action failed.

Examples include:
- pre-execution validation failed after the Workflow record was persisted;
- plugin capability execution failed technically;
- preprocessing execution failed;
- required artifact registration failed;
- training execution failed;
- ModelVersion registration failed;
- evaluation execution failed;
- required EvaluationResult persistence failed;
- Quality Gate could not validly evaluate its pinned policy;
- required ReviewTask creation failed after gate PASS;
- required pinned dependency became unavailable before its operation could begin.

`FAILED` must not be used for:
- `ValidationResult.valid = false`;
- `QualityGateResult.decision = FAIL`;
- explicit human rejection.

Those outcomes have dedicated states.

# Part II — State Classification

## 14. Non-Terminal States

The non-terminal states are:

```text
CREATED
IN_PROGRESS
WAITING_FOR_REVIEW
```

They represent a Workflow that may still progress without creating a new Workflow.

## 15. Terminal States

The terminal states are:

```text
VALIDATION_FAILED
GATE_FAILED
APPROVED
REJECTED
FAILED
```

Once a Workflow reaches one of these states, P0 does not reopen it.

Any new lifecycle attempt is represented by a new Workflow.

## 16. Business Outcome vs Technical Failure

P0 distinguishes valid business outcomes from technical failures.

```text
Validation executes successfully
but input is not domain-valid
→ VALIDATION_FAILED
```

```text
Quality Gate executes successfully
but model evidence misses policy threshold
→ GATE_FAILED
```

```text
Human reviewer explicitly rejects
→ REJECTED
```

```text
Required operation cannot execute correctly
→ FAILED
```

This distinction is important for auditability, debugging, reporting, and future lifecycle analytics.

# Part III — High-Level State Machine

## 17. Main State Diagram

```text
                           ┌──────────────────────┐
                           │       CREATED        │
                           └──────────┬───────────┘
                                      │
                                      │ pre-execution checks
                                      │ and pinning succeed
                                      ▼
                           ┌──────────────────────┐
                           │     IN_PROGRESS      │
                           └───┬────────┬────┬────┘
                               │        │    │
              validation valid│        │    │ technical failure
                               │        │    └──────────────────────► FAILED
                               │        │
              valid = false   │        │ gate successfully evaluates FAIL
                 ┌─────────────┘        └───────────────────────────► GATE_FAILED
                 ▼
        VALIDATION_FAILED

IN_PROGRESS
    │
    │ gate successfully evaluates PASS
    │ and ReviewTask is created PENDING
    ▼
WAITING_FOR_REVIEW
    ├── persisted APPROVE decision ───────────────► APPROVED
    └── persisted REJECT decision ────────────────► REJECTED
```

Technical failure during pre-execution checking may also produce:

```text
CREATED
→ FAILED
```

## 18. Normal Happy Path

The normal successful path is:

```text
CREATED
→ IN_PROGRESS
→ WAITING_FOR_REVIEW
→ APPROVED
```

The lifecycle evidence behind this path is:

```text
Workflow CREATED
    ↓
pre-execution checks and pinning succeed
    ↓
Workflow IN_PROGRESS
    ↓
ValidationResult.valid = true
    ↓
optional PreprocessingOperation = SUCCEEDED
    ↓
TrainingRun = SUCCEEDED
    ↓
ModelVersion registered
    ↓
EvaluationRun = SUCCEEDED
    ↓
EvaluationResult persisted
    ↓
QualityGateResult = PASS
    ↓
ReviewTask = PENDING
    ↓
Workflow WAITING_FOR_REVIEW
    ↓
ReviewDecision = APPROVE
    ↓
ReviewTask = COMPLETED
    ↓
Workflow APPROVED
```

## 19. Human Rejection Path

```text
CREATED
→ IN_PROGRESS
→ WAITING_FOR_REVIEW
→ REJECTED
```

The Human Review decision is explicit.

There is no automatic conversion of rejection into retraining inside the same Workflow.

## 20. Domain Validation Failure Path

```text
CREATED
→ IN_PROGRESS
→ Domain Validation succeeds
→ ValidationResult.valid = false
→ VALIDATION_FAILED
```

No TrainingRun is created after this terminal outcome.

## 21. Quality Gate Failure Path

```text
CREATED
→ IN_PROGRESS
→ validation succeeds
→ training succeeds
→ evaluation succeeds
→ Quality Gate evaluates successfully
→ QualityGateResult = FAIL
→ GATE_FAILED
```

No ReviewTask is created.

## 22. Technical Failure Path

A technical failure may occur during a required lifecycle stage.

Examples:

```text
CREATED
→ pre-execution check cannot be satisfied
→ FAILED
```

```text
IN_PROGRESS
→ Validation Capability crashes
→ FAILED
```

```text
IN_PROGRESS
→ TrainingRun = FAILED
→ FAILED
```

```text
IN_PROGRESS
→ EvaluationRun = FAILED
→ FAILED
```

```text
IN_PROGRESS
→ policy cannot be validly evaluated
→ FAILED
```

A failed Workflow is terminal in P0.

# Part IV — Transition Table

## 23. Allowed P0 Transitions

| From | To | Required Trigger / Evidence |
|---|---|---|
| `CREATED` | `IN_PROGRESS` | Pre-execution checks succeed and exact required context is pinned |
| `CREATED` | `FAILED` | Persisted Workflow cannot satisfy required pre-execution conditions |
| `IN_PROGRESS` | `VALIDATION_FAILED` | Validation executes successfully and `ValidationResult.valid = false` |
| `IN_PROGRESS` | `GATE_FAILED` | Quality Gate executes successfully and `QualityGateResult = FAIL` |
| `IN_PROGRESS` | `WAITING_FOR_REVIEW` | `QualityGateResult = PASS` and a `PENDING` ReviewTask is successfully created |
| `IN_PROGRESS` | `FAILED` | Required lifecycle operation fails technically or required Core persistence/registration fails |
| `WAITING_FOR_REVIEW` | `APPROVED` | `APPROVE` ReviewDecision is successfully persisted and ReviewTask becomes `COMPLETED` |
| `WAITING_FOR_REVIEW` | `REJECTED` | `REJECT` ReviewDecision is successfully persisted and ReviewTask becomes `COMPLETED` |

No other P0 transition is valid.

## 24. Explicitly Forbidden Transitions

Examples of forbidden transitions include:

```text
CREATED → APPROVED
CREATED → REJECTED
CREATED → GATE_FAILED
```

```text
IN_PROGRESS → APPROVED
IN_PROGRESS → REJECTED
```

```text
GATE_FAILED → IN_PROGRESS
FAILED → IN_PROGRESS
VALIDATION_FAILED → IN_PROGRESS
REJECTED → IN_PROGRESS
APPROVED → IN_PROGRESS
```

```text
APPROVED → REJECTED
REJECTED → APPROVED
```

A new attempt creates a new Workflow rather than reopening a terminal one.

# Part V — Pre-Execution Validation and Pinning

## 25. Purpose of Pre-Execution Checks

Pre-execution checks protect the lifecycle before domain operations begin.

They are not the same as Domain Validation.

Pre-execution checks are framework-level checks.

Domain Validation is domain-specific validation performed through the selected plugin capability.

## 26. Required Pinned Context

Before `CREATED → IN_PROGRESS`, the Workflow must pin the exact lifecycle context needed by the attempt.

At minimum:

```text
source DatasetVersion
evaluation DatasetVersion
exact PluginRegistration
exact QualityGatePolicy version
lifecycle configuration
initiating user / actor context
```

The source and evaluation Dataset Versions may be the same exact
DatasetVersion, but both roles are explicit in Workflow context.

If the workflow configuration includes additional exact references, those must also be pinned before execution where required.

The Workflow must not silently resolve a different:
- source DatasetVersion;
- evaluation DatasetVersion;
- plugin version;
- policy version;

after execution begins.

## 27. Authorization

The initiating actor must have the required role for starting the lifecycle.

Authorization failure prevents lifecycle execution.

If a Workflow record has already been persisted, failure of required authorization/precondition checking results in:

```text
CREATED → FAILED
```

No downstream execution entity is created.

## 28. Plugin Eligibility and Capabilities

Before execution begins, the exact PluginRegistration must be resolvable and compatible with the required lifecycle capabilities.

A capability declaration without a valid implementation is insufficient.

Required P0 capabilities depend on the configured path.

Examples may include:
- ValidationCapability;
- PreprocessingCapability when preprocessing is enabled;
- TrainingCapability;
- EvaluationCapability.

Plugin resolution must not silently switch to another plugin version.

## 29. QualityGatePolicy Pinning

The exact QualityGatePolicy version used by the Workflow is pinned before execution begins.

The Workflow must not silently switch to a newer or different policy version during the attempt.

The historical gate decision must therefore remain traceable to the exact policy used by that Workflow.

# Part VI — Domain Validation Semantics

## 30. Domain Validation Entry Condition

Domain Validation begins only after:

```text
Workflow = IN_PROGRESS
```

The Validation Capability receives the exact context required by the Domain Contract.

## 31. Valid Input

When validation executes successfully and returns:

```text
valid = true
```

the ValidationResult is persisted and the lifecycle continues.

Warnings may be retained:

```text
valid = true
warnings = [...]
```

Warnings alone do not change Workflow state.

The Workflow remains:

```text
IN_PROGRESS
```

## 32. Invalid Input

When validation executes successfully and returns:

```text
valid = false
```

the framework persists ValidationResult and transitions:

```text
IN_PROGRESS
→ VALIDATION_FAILED
```

The result may contain:
- violations;
- warnings;
- summary;
- metadata.

No downstream required lifecycle execution is started after this transition.

## 33. Validation Technical Failure

If Validation Capability execution fails technically:

```text
no successful ValidationResult
→ Workflow FAILED
```

The framework records appropriate failure evidence and audit information.

This is not represented as `VALIDATION_FAILED`.

# Part VII — Preprocessing Semantics

## 34. Optional Preprocessing

Preprocessing is optional in P0.

If lifecycle configuration does not require preprocessing:

```text
ValidationResult.valid = true
→ TrainingRun may use source DatasetVersion directly
```

If preprocessing is required:

```text
ValidationResult.valid = true
→ PreprocessingOperation
→ PreparedDataArtifact
→ TrainingRun
```

## 35. Preprocessing Success

While preprocessing runs:

```text
Workflow = IN_PROGRESS
PreprocessingOperation = CREATED / RUNNING
```

On successful completion:

```text
PreprocessingOperation = SUCCEEDED
→ exactly one official PreparedDataArtifact in P0
→ Workflow remains IN_PROGRESS
```

The lifecycle then proceeds to Training.

## 36. Preprocessing Failure

If:

```text
PreprocessingOperation = FAILED
```

then:

```text
Workflow
→ FAILED
```

No official PreparedDataArtifact is registered from the failed operation.

# Part VIII — Training and Model Registration Semantics

## 37. Training Entry Condition

Training may begin only after:
- Workflow is `IN_PROGRESS`;
- Domain Validation succeeded with `valid = true`;
- preprocessing either was not required or completed successfully;
- effective training input is known and provenance-consistent.

## 38. Training Success

During execution:

```text
Workflow = IN_PROGRESS
TrainingRun = CREATED / RUNNING
```

Successful training and successful lifecycle registration produce:

```text
TrainingRun = SUCCEEDED
→ ModelVersion
→ Workflow remains IN_PROGRESS
```

The ModelVersion is the stable lifecycle artifact used by Evaluation.

## 39. Training Failure

If TrainingRun does not complete successfully:

```text
TrainingRun = FAILED
→ Workflow = FAILED
```

No official ModelVersion is registered from that failed TrainingRun.

## 40. Model Registration Failure

If training computation produces output but the framework cannot complete required ModelVersion registration consistently, the lifecycle attempt cannot continue.

P0 treats this as:

```text
Workflow = FAILED
```

The framework must not continue to Evaluation using an unregistered model artifact as though a valid ModelVersion existed.

# Part IX — Evaluation Semantics

## 41. Evaluation Entry Condition

Evaluation begins only when:
- Workflow is `IN_PROGRESS`;
- a valid ModelVersion exists;
- the exact evaluation DatasetVersion pinned by the Workflow is
  known and selectable;
- EvaluationRun will reference that same exact
  `evaluation_dataset_version_id`;
- exact PluginRegistration for the attempt remains the pinned plugin identity;
- evaluation configuration is available.

Evaluation data may differ from training data.

The source and evaluation Dataset Versions may also be equal. P0 never resolves
an implicit latest evaluation DatasetVersion after execution begins.

## 42. Evaluation Success

During execution:

```text
Workflow = IN_PROGRESS
EvaluationRun = CREATED / RUNNING
```

Successful evaluation produces:

```text
EvaluationRun = SUCCEEDED
→ exactly one EvaluationResult in P0
→ Workflow remains IN_PROGRESS
```

EvaluationResult is evidence and does not itself decide lifecycle approval.

## 43. Evaluation Failure

If:

```text
EvaluationRun = FAILED
```

then:

```text
Workflow = FAILED
```

No official EvaluationResult is created from the failed EvaluationRun.

## 44. Evaluation Result Persistence Failure

If evaluation computation completes but required EvaluationResult persistence cannot be completed consistently, the Workflow cannot proceed to Quality Gate.

P0 treats the lifecycle attempt as:

```text
FAILED
```

A QualityGateResult must not be created without valid persisted EvaluationResult evidence.

# Part X — Quality Gate Semantics

## 45. Quality Gate Entry Condition

Quality Gate begins only after:
- Workflow is `IN_PROGRESS`;
- an EvaluationResult exists;
- the exact QualityGatePolicy version pinned by the Workflow is available for the decision.

Quality Gate is a deterministic Core operation in P0.

There is no QualityGateRun entity.

## 46. Gate PASS

If policy evaluation completes successfully and all required conditions are satisfied:

```text
QualityGateResult = PASS
```

This does not transition the Workflow directly to `APPROVED`.

The framework must create a ReviewTask.

Only after successful ReviewTask creation with:

```text
ReviewTask.status = PENDING
```

may the Workflow transition:

```text
IN_PROGRESS
→ WAITING_FOR_REVIEW
```

## 47. Gate FAIL

If policy evaluation completes successfully but the evidence does not satisfy the policy:

```text
QualityGateResult = FAIL
```

then:

```text
IN_PROGRESS
→ GATE_FAILED
```

No ReviewTask is created.

This is a valid quality outcome, not a technical failure.

## 48. Quality Gate Technical Failure

If the policy cannot be validly evaluated, for example because required evidence is missing:

```text
no QualityGateResult
→ Workflow = FAILED
```

A technical gate failure must not be represented as:

```text
QualityGateResult = FAIL
```

because that would incorrectly imply that policy evaluation completed successfully.

# Part XI — ReviewTask Creation

## 49. PASS Is Necessary but Not Sufficient for WAITING_FOR_REVIEW

The following is insufficient:

```text
QualityGateResult = PASS
→ Workflow WAITING_FOR_REVIEW
```

The required sequence is:

```text
QualityGateResult = PASS
→ create ReviewTask
→ ReviewTask = PENDING
→ Workflow = WAITING_FOR_REVIEW
```

The Workflow therefore transitions only after the review work item exists successfully.

## 50. ReviewTask Creation Failure

If Quality Gate produced PASS but ReviewTask creation fails technically:

```text
QualityGateResult = PASS
ReviewTask creation = failed
→ Workflow = FAILED
```

The Workflow must not enter `WAITING_FOR_REVIEW` without a valid PENDING ReviewTask.

This preserves the invariant that every `WAITING_FOR_REVIEW` Workflow has an actionable review task.

# Part XII — Human Review Semantics

## 51. Review Entry Condition

A normal P0 Human Review decision is accepted only when:

```text
Workflow = WAITING_FOR_REVIEW
ReviewTask = PENDING
```

and the requesting user is authorized for Reviewer responsibilities.

## 52. Approve

The required sequence is:

```text
Reviewer submits APPROVE
→ persist ReviewDecision(APPROVE)
→ mark ReviewTask COMPLETED
→ Workflow APPROVED
```

The Workflow must not become `APPROVED` before the explicit ReviewDecision is successfully persisted.

## 53. Reject

The required sequence is:

```text
Reviewer submits REJECT
→ persist ReviewDecision(REJECT)
→ mark ReviewTask COMPLETED
→ Workflow REJECTED
```

The Workflow must not infer rejection from timeout, inactivity, or gate failure.

## 54. Review Decision Persistence Failure

If a Reviewer submits APPROVE or REJECT but the ReviewDecision cannot be persisted successfully because of a technical error:

```text
Workflow remains WAITING_FOR_REVIEW
ReviewTask remains PENDING
no ReviewDecision committed
error / AuditEvent recorded
reviewer may retry
```

The Workflow does not transition to terminal `FAILED` merely because persistence of the human decision failed temporarily.

This rule prevents successful training, evaluation, and gate evidence from being discarded due to a transient review-write failure.

## 55. Review Decision Atomicity Invariant

The implementation must prevent an observable state in which:
- Workflow is `APPROVED` or `REJECTED`;
- but the corresponding ReviewDecision does not exist.

Likewise, a ReviewTask must not be marked `COMPLETED` without exactly one persisted ReviewDecision.

Where implementation uses a common transactional persistence boundary, these changes should be committed consistently within that boundary.

The exact transaction implementation is deferred.

# Part XIII — Failure Classification

## 56. Failure Decision Table

| Situation | Evidence Created | Workflow Outcome |
|---|---|---|
| Core pre-execution requirement cannot be satisfied | No downstream lifecycle execution | `FAILED` |
| Validation executes and returns `valid = false` | ValidationResult | `VALIDATION_FAILED` |
| Validation invocation fails technically | No successful ValidationResult | `FAILED` |
| Preprocessing fails | Failed PreprocessingOperation | `FAILED` |
| Training fails | Failed TrainingRun | `FAILED` |
| ModelVersion registration fails | Failure evidence / audit | `FAILED` |
| Evaluation fails | Failed EvaluationRun | `FAILED` |
| EvaluationResult persistence fails | Failure evidence / audit | `FAILED` |
| Gate evaluates successfully and returns FAIL | QualityGateResult = FAIL | `GATE_FAILED` |
| Gate cannot validly evaluate policy | No QualityGateResult | `FAILED` |
| Gate PASS but ReviewTask creation fails | QualityGateResult = PASS | `FAILED` |
| Reviewer persists APPROVE successfully | ReviewDecision = APPROVE | `APPROVED` |
| Reviewer persists REJECT successfully | ReviewDecision = REJECT | `REJECTED` |
| ReviewDecision write fails temporarily | No ReviewDecision | remain `WAITING_FOR_REVIEW` |

## 57. FAILED Is Not a Catch-All Business Outcome

`FAILED` is reserved for technical or required execution failure.

The framework must not collapse all negative outcomes into `FAILED`.

Specifically:

```text
invalid domain input
≠ technical failure
```

```text
model misses quality threshold
≠ technical failure
```

```text
human rejects model
≠ technical failure
```

Their states remain:
- `VALIDATION_FAILED`;
- `GATE_FAILED`;
- `REJECTED`.

# Part XIV — Retry and Re-Execution Rules

## 58. No In-Workflow Retry in P0

P0 does not model repeated lifecycle attempts inside one Workflow.

A terminal Workflow is immutable with respect to its lifecycle outcome.

Examples:

```text
FAILED
→ new Workflow for retry
```

```text
VALIDATION_FAILED
→ correct data/config
→ new Workflow
```

```text
GATE_FAILED
→ change training/config/data
→ new Workflow
```

```text
REJECTED
→ new attempt if desired
→ new Workflow
```

## 59. Operation-Level Infrastructure Retry

Low-level infrastructure may internally retry an idempotent call where implementation safely supports it, but such technical retry must not create multiple official lifecycle executions or outputs inside one P0 Workflow.

For example, a transport retry must not accidentally create:
- two TrainingRuns;
- two EvaluationRuns;
- two ReviewTasks;
- two ReviewDecisions.

The exact infrastructure retry strategy is deferred.

## 60. No Terminal-State Reopen

The following pattern is forbidden in P0:

```text
GATE_FAILED
→ IN_PROGRESS
```

or:

```text
FAILED
→ IN_PROGRESS
```

or:

```text
REJECTED
→ WAITING_FOR_REVIEW
```

A new business attempt always receives a new Workflow identity.

# Part XV — Derived Current Stage

## 61. Current Stage Is Derived, Not Duplicated

When Workflow is `IN_PROGRESS`, UI/API reporting may derive a more detailed display stage from associated lifecycle records.

Conceptually:

```text
Workflow = IN_PROGRESS
and no ValidationResult
→ display stage: VALIDATING
```

```text
ValidationResult.valid = true
and PreprocessingOperation = RUNNING
→ display stage: PREPROCESSING
```

```text
TrainingRun = RUNNING
→ display stage: TRAINING
```

```text
ModelVersion exists
and EvaluationRun = RUNNING
→ display stage: EVALUATING
```

```text
EvaluationResult exists
and no QualityGateResult yet
→ display stage: QUALITY_GATE
```

These display stages are projections.

They are not additional persisted WorkflowState values in P0.

## 62. Why Stage Projection Is Preferred

Persisting both:

```text
Workflow = TRAINING
TrainingRun = RUNNING
```

would duplicate lifecycle state.

If one changes without the other, the system becomes inconsistent.

Using coarse Workflow state plus owned execution state provides a clearer source of truth.

# Part XVI — Concurrency and Idempotency Constraints

## 63. Transition Guarding

Every state transition must verify the current Workflow state and required evidence.

For example, an approval operation must reject a request when:

```text
Workflow != WAITING_FOR_REVIEW
```

Likewise, a second attempt to create a ReviewTask for the same PASS gate result must not create a duplicate task.

## 64. Duplicate Review Submission

P0 allows at most one ReviewDecision per ReviewTask.

Concurrent or repeated Review submissions must not create multiple decisions.

The first valid persisted decision determines the terminal outcome.

A later conflicting request must be rejected rather than rewriting history.

## 65. Duplicate Lifecycle Output Prevention

Implementation must prevent accidental duplicate official outputs for one P0 Workflow.

Relevant P0 limits include:
- at most one ValidationResult;
- at most one PreprocessingOperation;
- at most one PreparedDataArtifact from that operation;
- at most one TrainingRun;
- at most one ModelVersion;
- at most one EvaluationRun;
- at most one EvaluationResult;
- at most one gate decision in the normal Workflow path;
- at most one ReviewTask;
- at most one ReviewDecision.

These constraints may be enforced through domain logic, persistence constraints, idempotency keys, or a combination.

Exact implementation is deferred.

# Part XVII — Audit and Provenance Expectations

## 66. State Transition Audit

Meaningful Workflow state transitions should be auditable.

A transition record or AuditEvent should be able to answer:
- which Workflow changed;
- previous state;
- new state;
- when the change occurred;
- actor when applicable;
- triggering lifecycle entity or failure context when applicable.

Examples:

```text
CREATED → IN_PROGRESS
IN_PROGRESS → VALIDATION_FAILED
IN_PROGRESS → GATE_FAILED
IN_PROGRESS → WAITING_FOR_REVIEW
WAITING_FOR_REVIEW → APPROVED
WAITING_FOR_REVIEW → REJECTED
IN_PROGRESS → FAILED
```

## 67. Failure Reason

When Workflow reaches `FAILED`, failure information should distinguish the failing stage.

Examples:

```text
PRE_EXECUTION_VALIDATION_FAILED
DOMAIN_VALIDATION_EXECUTION_FAILED
PREPROCESSING_EXECUTION_FAILED
TRAINING_EXECUTION_FAILED
MODEL_REGISTRATION_FAILED
EVALUATION_EXECUTION_FAILED
EVALUATION_RESULT_PERSISTENCE_FAILED
QUALITY_GATE_EXECUTION_FAILED
REVIEW_TASK_CREATION_FAILED
```

The exact taxonomy is deferred.

A failure reason is diagnostic context and does not replace detailed lifecycle evidence.

## 68. Provenance Is Still Entity-Based

Workflow state alone is insufficient provenance.

For example:

```text
Workflow = APPROVED
```

does not explain why approval occurred.

The provenance path must remain available:

```text
Workflow
├── source DatasetVersion
├── evaluation DatasetVersion
├── ValidationResult [source dataset]
├── TrainingRun
│   └── ModelVersion
│       └── EvaluationRun
│           └── EvaluationResult
│               └── QualityGateResult(PASS)
│                   └── ReviewTask
│                       └── ReviewDecision(APPROVE)
├── QualityGatePolicy
└── exact PluginRegistration
```

Where applicable, the same Workflow also traces:
- PreprocessingOperation;
- PreparedDataArtifact.

# Part XVIII — Architectural Invariants

## 69. Workflow State Invariants

### WSM-01 — One Workflow Represents One Attempt
A Workflow represents one P0 end-to-end lifecycle attempt.

### WSM-02 — Terminal Workflows Are Not Reopened
`VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED`, and `FAILED` are terminal.

### WSM-03 — CREATED Cannot Execute Domain Operations
No domain lifecycle operation begins before `CREATED → IN_PROGRESS`.

### WSM-04 — IN_PROGRESS Requires Pinned Context
The exact required source DatasetVersion, evaluation DatasetVersion,
PluginRegistration, QualityGatePolicy, and lifecycle configuration are pinned
before entering `IN_PROGRESS`.

### WSM-05 — No Silent Version Switching
A running Workflow does not silently switch source DatasetVersion, evaluation
DatasetVersion, PluginRegistration version, or QualityGatePolicy version.

### WSM-06 — Workflow State Is Coarse-Grained
Preprocessing, training, and evaluation progress remain owned by their execution entities rather than new WorkflowState values.

### WSM-07 — Invalid Domain Input Has Dedicated Outcome
`ValidationResult.valid = false` produces `VALIDATION_FAILED`, not `FAILED`.

### WSM-08 — Validation Technical Failure Produces FAILED
A technical Validation Capability failure produces `FAILED`, not `VALIDATION_FAILED`.

### WSM-09 — Preprocessing Failure Produces FAILED
A failed required PreprocessingOperation produces `FAILED`.

### WSM-10 — Training Failure Produces FAILED
A failed TrainingRun produces `FAILED`.

### WSM-11 — Evaluation Failure Produces FAILED
A failed EvaluationRun produces `FAILED`.

### WSM-12 — Gate FAIL Is a Valid Quality Outcome
`QualityGateResult = FAIL` produces `GATE_FAILED`, not `FAILED`.

### WSM-13 — Gate Technical Failure Produces No QualityGateResult
If the policy cannot be validly evaluated, no QualityGateResult is created and Workflow becomes `FAILED`.

### WSM-14 — PASS Does Not Mean APPROVED
Quality Gate PASS cannot directly produce `APPROVED`.

### WSM-15 — WAITING_FOR_REVIEW Requires a ReviewTask
The Workflow enters `WAITING_FOR_REVIEW` only after a PASS QualityGateResult and successful creation of a PENDING ReviewTask.

### WSM-16 — Gate FAIL Produces No ReviewTask
A QualityGateResult of FAIL must not create a ReviewTask.

### WSM-17 — Approval Requires Persisted Human Evidence
`APPROVED` requires exactly one persisted ReviewDecision with `decision = APPROVE`.

### WSM-18 — Rejection Requires Persisted Human Evidence
`REJECTED` requires exactly one persisted ReviewDecision with `decision = REJECT`.

### WSM-19 — Review Write Failure Does Not Terminate Workflow
If persistence of a submitted ReviewDecision fails technically, Workflow remains `WAITING_FOR_REVIEW`, ReviewTask remains `PENDING`, and no decision is considered recorded.

### WSM-20 — Completed ReviewTask Requires One Decision
A ReviewTask is `COMPLETED` only when exactly one ReviewDecision exists.

### WSM-21 — No Duplicate Official Execution Per Stage in P0
A Workflow has at most one PreprocessingOperation, one TrainingRun, and one EvaluationRun.

### WSM-22 — New Attempt Requires New Workflow
Re-execution after terminal failure, gate failure, validation failure, or rejection creates a new Workflow.

### WSM-23 — Terminal Outcome Is Historical
A terminal Workflow outcome is not rewritten to represent a later attempt.

### WSM-24 — Derived Display Stage Is Not Workflow State
UI/API stage labels such as TRAINING or EVALUATING are projections from lifecycle records, not additional WorkflowState values.

### WSM-25 — Evaluation Uses the Workflow-Pinned Dataset Version
Every P0 EvaluationRun references the exact
`evaluation_dataset_version_id` pinned by its Workflow. The evaluation
DatasetVersion may equal the source DatasetVersion, but it is never resolved
implicitly after the Workflow enters `IN_PROGRESS`.

# Part XIX — Deferred Workflow Features

## 70. Deferred Features

The following are intentionally outside P0 unless later requirements justify them:

```text
CANCELLED state
PAUSED state
automatic retry state
resume from terminal Workflow
manual reopen
multiple TrainingRuns inside one Workflow
multiple EvaluationRuns inside one Workflow
multi-reviewer voting
review escalation
approval expiration
scheduled execution
distributed workflow engine
compensation workflow
automatic rollback workflow
automatic retraining after GATE_FAILED
automatic retraining after REJECTED
```

These features may require extension of both the data model and state machine.

## 71. Cancellation

P0 does not define user cancellation semantics.

If cancellation becomes a requirement, it should be modeled explicitly rather than overloading `FAILED`.

Potential future work may introduce:

```text
CANCELLED
```

with clear rules for partially completed execution entities and artifacts.

## 72. Retry Model

P0 intentionally avoids a complex in-Workflow retry graph.

Future versions may introduce explicit Attempt or StepExecution abstractions if requirements demand multiple retriable operations within one Workflow.

Such an extension should preserve existing provenance rather than mutating historical execution records.

# Part XX — Final Summary

## 73. Final P0 State Model

```text
CREATED
   |
   | pre-execution checks + pinning succeed
   v
IN_PROGRESS
   |
   +-- Domain Validation succeeds, valid=false
   |       → VALIDATION_FAILED
   |
   +-- required technical execution fails
   |       → FAILED
   |
   +-- Quality Gate successfully returns FAIL
   |       → GATE_FAILED
   |
   └-- Quality Gate successfully returns PASS
           |
           | ReviewTask successfully created PENDING
           v
     WAITING_FOR_REVIEW
           |
           +-- persisted APPROVE
           |       → APPROVED
           |
           └-- persisted REJECT
                   → REJECTED
```

Pre-execution technical/precondition failure after Workflow persistence may also produce:

```text
CREATED → FAILED
```

ReviewDecision persistence failure behaves differently:

```text
WAITING_FOR_REVIEW
→ decision write fails
→ remain WAITING_FOR_REVIEW
→ ReviewTask remains PENDING
→ reviewer may retry
```

## 74. Central Rules

> Workflow state is coarse-grained orchestration state, not a duplicate of operation status.

> One Workflow represents one end-to-end lifecycle attempt in P0.

> Exact lifecycle versions are pinned before execution and are not silently changed mid-run.

> Domain-invalid input produces `VALIDATION_FAILED`.

> Technical execution failure produces `FAILED`.

> A valid Quality Gate FAIL produces `GATE_FAILED`.

> Quality Gate PASS creates eligibility for Human Review; it does not mean approval.

> `WAITING_FOR_REVIEW` requires a successfully created PENDING ReviewTask.

> `APPROVED` and `REJECTED` require explicit persisted Human Review evidence.

> A temporary ReviewDecision persistence failure leaves the Workflow waiting for review rather than destroying the successful lifecycle attempt.

> Terminal Workflows are historical and are not reopened in P0.
