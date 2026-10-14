# Use Cases

## 1. Purpose

This document defines the primary use cases of the
Domain-Extensible AI Lifecycle Management Framework.

The use cases describe interactions between system roles and
the framework while preserving lifecycle state, evaluation,
human oversight and provenance.

The P0 use cases follow these lifecycle rules:

- one Workflow represents one end-to-end lifecycle attempt;
- exact source Dataset Version, evaluation Dataset Version,
  Plugin Registration and Quality Gate Policy versions are pinned
  before execution;
- Domain Validation occurs before downstream model execution;
- preprocessing is optional and traceable when used;
- Quality Gate PASS does not imply approval;
- a PENDING Review Task must exist before
  `WAITING_FOR_REVIEW`;
- terminal Workflows are not reopened.

---

## 2. Actors

### ML Engineer

Responsible for dataset preparation, starting lifecycle
Workflows and inspecting validation, preprocessing, training and
evaluation results.

### Reviewer

Responsible for reviewing model versions that have passed the
required Quality Gate, have an eligible PENDING Review Task, and
making an explicit approval or rejection decision.

### Administrator

Responsible for Domain Plugin management and framework-level
administrative operations.

### Authorized User

A generic role reference used when an operation may be
performed by more than one authorized role.

A single user may hold multiple roles.

---

# UC-01 — Manage Dataset

## Primary Actor

ML Engineer

## Goal

Register a dataset and create an identifiable Dataset Version
that can later be pinned by a lifecycle Workflow.

## Preconditions

- The user has the ML_ENGINEER role.
- The framework is available.

## Trigger

The ML Engineer requests to register a dataset or create a
new version of an existing dataset.

## Main Flow

1. The ML Engineer provides the dataset information and
   required input.
2. The system validates the required generic dataset metadata.
3. The system registers the Dataset if it does not already
   exist.
4. The system creates an identifiable Dataset Version.
5. The system stores the metadata required to identify the
   Dataset Version.
6. The registered Dataset Version becomes immutable with
   respect to lifecycle-relevant content.
7. The system records the relevant audit information.
8. The system returns the registered Dataset Version.

## Alternative / Exception Flows

### A1 — Invalid Dataset Information

1. The system detects missing or invalid required information.
2. The system rejects the operation.
3. No valid Dataset Version is created.
4. The system reports the validation failure.

This is generic Dataset registration validation and is distinct
from Domain Validation performed inside a lifecycle Workflow.

### A2 — Dataset Processing Failure

1. An error occurs while processing or registering the
   Dataset Version.
2. The system records the failure.
3. The incomplete operation shall not be presented as a
   successfully registered Dataset Version.

## Postconditions

### Success

- A Dataset Version exists with a stable identifier.
- The Dataset Version can be referenced by future lifecycle
  Workflows.
- Historical Dataset Version contents are not silently changed.

### Failure

- No invalid Dataset Version is exposed as successfully
  registered.
- Relevant failure information is preserved.

## Related Requirements

FR-001, FR-002, FR-003, FR-023, FR-025

---

# UC-02 — Run Training Workflow

## Primary Actor

ML Engineer

## Goal

Start one end-to-end lifecycle Workflow using an exact source
Dataset Version, an exact evaluation Dataset Version and a
compatible Domain Plugin, progressing through Domain Validation,
optional preprocessing and training until a Model Version is
produced or the Workflow reaches a terminal outcome.

## Preconditions

- The user has the ML_ENGINEER role.
- The selected source Dataset Version exists.
- The selected evaluation Dataset Version exists. It may be the
  same exact version as the source Dataset Version.
- The selected Domain Plugin release is registered and eligible
  for new execution.
- Required lifecycle and training configuration is available.
- An applicable Quality Gate Policy version can be resolved.
- Required plugin capabilities are available for the configured
  lifecycle path.

## Trigger

The ML Engineer requests a new lifecycle training attempt.

## Main Flow

1. The ML Engineer selects an exact source Dataset Version.
2. The ML Engineer selects an exact evaluation Dataset Version.
   It may be the same exact version as the source Dataset Version.
3. The ML Engineer selects a compatible Domain Plugin release.
4. The ML Engineer provides the required lifecycle and training
   configuration.
5. The system creates a new Workflow in `CREATED`.
6. The system validates authorization and framework-level
   pre-execution requirements.
7. The system pins the exact source Dataset Version, evaluation
   Dataset Version, Plugin Registration version, Quality Gate
   Policy version and lifecycle configuration.
8. The Workflow transitions to `IN_PROGRESS`.
9. The system invokes the plugin's Domain Validation capability
   for the source Dataset Version.
10. Domain Validation completes successfully with `valid = true`.
11. The system persists the Validation Result.
12. If preprocessing is configured, the system creates one
    Preprocessing Operation for the source-data path.
13. The system executes the plugin's Preprocessing Capability.
14. Successful preprocessing registers one Prepared Data
    Artifact.
15. If preprocessing is not configured, the source Dataset
    Version is used directly as training input.
16. The system creates one Training Run for the Workflow.
17. The system records the effective training input and
    provenance relationships.
18. The system executes training through the selected plugin
    capability.
19. Training completes successfully.
20. The system registers the produced Model Version.
21. The Model Version is linked to its producing Training Run.
22. The Workflow remains `IN_PROGRESS` and proceeds to model
    evaluation using the exact evaluation Dataset Version pinned
    by the Workflow.
23. The system records relevant state transitions and audit
    events.

## Alternative / Exception Flows

### A1 — Pre-Execution Requirement Failure

1. Authorization, required references, required configuration,
   plugin eligibility or required capability validation fails.
2. If the Workflow has already been persisted, it remains
   historical and transitions from `CREATED` to `FAILED`.
3. No downstream lifecycle execution is started.
4. The system records the reason.

### A2 — Domain Validation Rejects the Input

1. Domain Validation executes successfully.
2. The system persists a Validation Result with
   `valid = false`.
3. Blocking violations and available warnings are recorded.
4. The Workflow transitions to `VALIDATION_FAILED`.
5. No Preprocessing Operation, Training Run or Evaluation Run
   is started.
6. The Workflow is terminal.

### A3 — Domain Validation Technical Failure

1. The Domain Validation capability cannot execute
   successfully.
2. No successful Validation Result is produced.
3. The Workflow transitions to `FAILED`.
4. The technical failure is recorded.

### A4 — Preprocessing Failure

1. Preprocessing is configured and a Preprocessing Operation
   exists.
2. The Preprocessing Operation fails.
3. The failed operation remains traceable.
4. No official Prepared Data Artifact is registered from the
   failed operation.
5. The Workflow transitions to `FAILED`.

### A5 — Training Failure

1. An error occurs during training.
2. The system records the failed lifecycle stage.
3. The Training Run is marked `FAILED`.
4. No successful Model Version is registered from the failed
   Training Run.
5. The Workflow transitions to `FAILED`.

### A6 — Model Version Registration Failure

1. Training computation produces output but Core cannot
   complete required Model Version registration consistently.
2. The Workflow transitions to `FAILED`.
3. The unregistered output is not treated as an official Model
   Version.
4. The failure is recorded.

## Postconditions

### Successful Training Stage

- One Workflow exists for the lifecycle attempt.
- A successful Validation Result exists.
- If preprocessing was required, one successful Preprocessing
  Operation and one Prepared Data Artifact exist.
- One Training Run is recorded.
- One Model Version is registered.
- The Model Version is traceable to the Training Run.
- The Training Run is traceable to its exact effective data
  input and source Dataset Version.
- The Workflow may proceed to evaluation.

### Terminal Failure or Validation Rejection

- The terminal Workflow remains historical.
- Failed execution records remain traceable where they exist.
- No incomplete operation is represented as a successful
  lifecycle artifact.
- Another lifecycle attempt requires a new Workflow.

## Related Requirements

FR-003, FR-004, FR-005, FR-006, FR-016, FR-017, FR-018,
FR-019, FR-020, FR-021, FR-022, FR-023, FR-025, FR-026,
FR-027, FR-028, FR-029, FR-030, FR-031, FR-032, FR-033

## Related Business Rules

BR-004, BR-005, BR-008, BR-009, BR-010

---

# UC-03 — Evaluate Model

## Initiating Actor

ML Engineer

## Execution Responsibility

The Evaluation and Quality Gate process is executed
automatically by the framework as part of the active lifecycle
Workflow.

The ML Engineer initiates the containing lifecycle attempt
through UC-02; P0 does not require an independent user action to
start a second Evaluation Run inside the same Workflow.

## Goal

Evaluate the Model Version produced by the active Workflow,
persist evaluation evidence and determine the Quality Gate
outcome under the exact policy version pinned by that Workflow.

## Preconditions

- Workflow is `IN_PROGRESS`.
- A valid Model Version exists for the Workflow.
- The Model Version is associated with its successful Training
  Run.
- The exact Plugin Registration pinned by the Workflow remains
  available for the evaluation operation.
- The exact evaluation Dataset Version is pinned by the
  Workflow and remains available.
- Exact evaluation configuration is available.
- The exact Quality Gate Policy version is pinned by the
  Workflow.

## Trigger

The active Workflow reaches the evaluation stage after
successful Model Version registration.

## Main Flow

1. The system creates one Evaluation Run for the Workflow.
2. The Evaluation Run references the same exact evaluation
   Dataset Version pinned by the Workflow.
3. The system pins the Model Version and remaining exact
   evaluation execution context for that Evaluation Run.
4. The system invokes the applicable Evaluation Capability
   through the selected plugin.
5. The evaluation completes successfully.
6. The Evaluation Run becomes `SUCCEEDED`.
7. The system persists exactly one official Evaluation Result
   for that Evaluation Run.
8. The system evaluates the Evaluation Result against the exact
   Quality Gate Policy version pinned by the Workflow.
9. Quality Gate evaluation completes successfully.
10. The model evidence satisfies the policy.
11. The system persists `QualityGateResult = PASS`.
12. The system creates one Human Review Task with status
    `PENDING`.
13. Only after successful Review Task creation does the Workflow
    transition to `WAITING_FOR_REVIEW`.
14. The system records relevant provenance and audit events.

## Alternative / Exception Flows

### A1 — Quality Gate FAIL

1. The Evaluation Result exists.
2. Quality Gate evaluation completes successfully.
3. The evidence does not satisfy the exact pinned Quality Gate
   Policy.
4. The system persists `QualityGateResult = FAIL`.
5. The Workflow transitions to `GATE_FAILED`.
6. The system does not create a Human Review Task.
7. The current Workflow does not automatically retrain the
   model.
8. The ML Engineer may inspect the Evaluation Result and gate
   evidence.
9. If another lifecycle attempt is required, the ML Engineer
   starts a new Workflow with the desired exact Dataset Version,
   Plugin Registration and configuration.

### A2 — Evaluation Technical Failure

1. The Evaluation Run cannot complete successfully.
2. The Evaluation Run becomes `FAILED`.
3. No official Evaluation Result is produced from that
   Evaluation Run.
4. No Quality Gate Result is produced.
5. No Human Review Task is created.
6. The Workflow transitions to `FAILED`.

### A3 — Evaluation Result Persistence Failure

1. Evaluation computation completes but Core cannot persist the
   required Evaluation Result consistently.
2. No Quality Gate execution is allowed without persisted
   Evaluation Result evidence.
3. The Workflow transitions to `FAILED`.
4. The failure is recorded.

### A4 — Quality Gate Technical Failure

1. The Evaluation Result exists.
2. The exact pinned policy cannot be validly evaluated, for
   example because required evidence is missing.
3. No Quality Gate Result is created.
4. No Human Review Task is created.
5. The Workflow transitions to `FAILED`.
6. The technical failure is recorded.

### A5 — Review Task Creation Failure After PASS

1. A valid PASS Quality Gate Result exists.
2. The system cannot create the required Review Task
   successfully.
3. The Workflow does not enter `WAITING_FOR_REVIEW`.
4. The Workflow transitions to `FAILED`.
5. The PASS Quality Gate Result remains traceable.

## Postconditions

### Quality Gate Passed and Review Task Created

- One successful Evaluation Run exists.
- One Evaluation Result exists.
- One PASS Quality Gate Result exists.
- One PENDING Human Review Task exists.
- The Workflow is `WAITING_FOR_REVIEW`.
- Quality Gate PASS has not approved the model.

### Quality Gate Failed

- The successful Evaluation Run and Evaluation Result remain
  traceable.
- A FAIL Quality Gate Result remains traceable to the exact
  Quality Gate Policy version.
- The Workflow is `GATE_FAILED`.
- No Human Review Task exists for that FAIL gate result.
- No automatic retraining occurs.

### Technical Failure

- The Workflow is `FAILED`.
- Available execution and failure evidence remains traceable.
- No missing downstream artifact is fabricated.

## Related Requirements

FR-007, FR-008, FR-009, FR-010, FR-011, FR-019, FR-020,
FR-021, FR-022, FR-023, FR-031, FR-032, FR-033

## Related Business Rules

BR-001, BR-002, BR-006, BR-009, BR-010, BR-011

---

# UC-04 — Review Model

## Primary Actor

Reviewer

## Goal

Make an explicit human decision for the model associated with a
PENDING Review Task after its Quality Gate Result is PASS.

## Preconditions

- The user has the REVIEWER role.
- Workflow is `WAITING_FOR_REVIEW`.
- A Review Task exists with status `PENDING`.
- The Review Task derives from a PASS Quality Gate Result.
- Required review evidence is available.
- No Review Decision has already been persisted for the task.

## Trigger

The Reviewer opens a PENDING Human Review Task.

## Main Flow

1. The system presents the PENDING Review Task.
2. The Reviewer inspects the Model Version information.
3. The Reviewer inspects the associated Evaluation Result,
   Quality Gate Result, policy identity and relevant lifecycle
   evidence.
4. The Reviewer chooses APPROVE.
5. The system verifies that the user is authorized and the
   Review Task is still eligible.
6. The system persists one APPROVE Review Decision.
7. The system records the Reviewer and decision time.
8. The Review Task becomes `COMPLETED`.
9. The Workflow transitions from `WAITING_FOR_REVIEW` to
   `APPROVED`.
10. The system records relevant audit and provenance
    information.

## Alternative / Exception Flows

### A1 — Reviewer Rejects Model

1. The Reviewer chooses REJECT.
2. The system verifies that the Review Task is still eligible.
3. The system persists one REJECT Review Decision.
4. The system records the Reviewer and decision time.
5. The Review Task becomes `COMPLETED`.
6. The Workflow transitions from `WAITING_FOR_REVIEW` to
   `REJECTED`.
7. The system records relevant audit and provenance
   information.

### A2 — Review Task Is Not Eligible

1. The system detects that the Review Task is not PENDING, a
   decision already exists, or the Workflow is no longer
   `WAITING_FOR_REVIEW`.
2. The system rejects the requested decision.
3. No new Review Decision is created.
4. Historical lifecycle state is not rewritten.

### A3 — Unauthorized User

1. A user without the REVIEWER role attempts to submit a review
   decision.
2. The system rejects the operation.
3. No Review Decision is created.

### A4 — Review Decision Persistence Failure

1. The Reviewer submits APPROVE or REJECT.
2. A technical error prevents the Review Decision from being
   persisted consistently.
3. No Review Decision is considered recorded.
4. The Review Task remains `PENDING`.
5. The Workflow remains `WAITING_FOR_REVIEW`.
6. The system records the technical error or relevant Audit
   Event.
7. The Reviewer may retry the submission.

## Postconditions

### Approved

- Exactly one APPROVE Review Decision is persisted.
- The Review Task is `COMPLETED`.
- The Workflow is `APPROVED`.
- The decision is traceable through the Review Task to the
  Quality Gate Result, Evaluation Result and Model Version.

### Rejected

- Exactly one REJECT Review Decision is persisted.
- The Review Task is `COMPLETED`.
- The Workflow is `REJECTED`.
- The rejection remains traceable.

### Persistence Failure

- No Review Decision is persisted.
- The Review Task remains `PENDING`.
- The Workflow remains `WAITING_FOR_REVIEW`.

## Related Requirements

FR-011, FR-012, FR-013, FR-014, FR-015, FR-019, FR-020,
FR-022, FR-023, FR-025, FR-033

## Related Business Rules

BR-001, BR-002, BR-003, BR-004, BR-007, BR-011

---

# UC-05 — Manage Domain Plugin

## Primary Actor

Administrator

## Goal

Register and validate an exact Domain Plugin release so that
compatible lifecycle Workflows can use its declared
domain-specific capabilities through the Domain Contract.

## Preconditions

- The user has the ADMIN role.
- A Domain Plugin implementation is available for
  registration.

## Trigger

The Administrator requests to register a Domain Plugin release.

## Main Flow

1. The Administrator submits the Domain Plugin release for
   registration.
2. The system inspects plugin metadata including `plugin_id`,
   version and declared capabilities.
3. The system validates the plugin against the required Domain
   Contract.
4. The system verifies that declared required capabilities have
   compatible implementations.
5. The plugin release passes validation.
6. The system registers the immutable `(plugin_id, version)`
   release identity.
7. The plugin release becomes `ACTIVE` and available for
   compatible new Workflows.
8. The system records the registration event.

## Alternative / Exception Flows

### A1 — Plugin Contract Validation Failed

1. The plugin does not satisfy the required Domain Contract.
2. The plugin release is recorded as invalid or the
   registration is rejected according to the registry design.
3. The plugin release is not resolvable for new Workflows.
4. The validation failure is reported and recorded.

### A2 — Declared Capability Missing Implementation

1. Plugin metadata declares a capability required by the
   registration.
2. The corresponding compatible implementation cannot be
   validated.
3. The plugin release is not made available for new Workflow
   execution.
4. The failure is recorded.

### A3 — Duplicate Release Identity

1. The submitted `(plugin_id, version)` already identifies a
   registered release.
2. The system does not silently overwrite the existing release.
3. A changed implementation requires a new plugin version.

### A4 — Plugin Registration Failure

1. A technical error occurs while registering the plugin.
2. The system records the failure.
3. The plugin is not presented as successfully registered.

## Postconditions

### Success

- The Domain Plugin release is registered with an exact
  immutable identity.
- Compatible new Workflows may reference that exact release.

### Failure

- An invalid or failed plugin release cannot participate in new
  lifecycle execution.

## Related Requirements

FR-016, FR-017, FR-018, FR-023, FR-025, FR-032

---

# UC-06 — Inspect Model Provenance

## Primary Actor

Authorized User

## Goal

Inspect the available lifecycle history and relationships
associated with a Model Version and its containing Workflow.

## Preconditions

- The requested Model Version exists.
- The user is authorized to inspect its provenance.

## Trigger

The user requests provenance information for a Model Version.

## Main Flow

1. The user selects a Model Version.
2. The system retrieves the producing Training Run.
3. The system identifies the Workflow associated with that
   Training Run.
4. The system retrieves the exact source Dataset Version pinned
   by the Workflow.
5. The system retrieves the exact evaluation Dataset Version
   pinned by the Workflow.
6. The system retrieves the Validation Result when available.
7. If preprocessing was used, the system retrieves the
   Preprocessing Operation and Prepared Data Artifact.
8. The system retrieves the exact Plugin Registration associated
   with the Workflow.
9. The system retrieves the Evaluation Run when available.
10. The system retrieves the Evaluation Result when available.
11. If a Quality Gate Result exists, the system retrieves it and
    the exact Quality Gate Policy version used.
12. If a Review Task exists, the system retrieves it.
13. If a Review Decision exists, the system retrieves it.
14. The system presents the available lifecycle relationships
    and current Workflow outcome to the user.

The expected conceptual provenance is:

```text
Workflow
├── Source Dataset Version
├── Evaluation Dataset Version
├── Validation Result [source dataset]
├── Preprocessing Operation [optional, source dataset]
│   └── Prepared Data Artifact
├── Training Run
│   └── Model Version
│       └── Evaluation Run
│           └── Evaluation Result
│               └── Quality Gate Result
│                   └── Review Task [PASS only]
│                       └── Review Decision
├── Plugin Registration
└── Quality Gate Policy
```

## Alternative / Exception Flows

### A1 — Quality Gate FAIL

1. The Model Version has a successful Evaluation Run and
   Evaluation Result.
2. A FAIL Quality Gate Result exists.
3. No Review Task exists for that FAIL result.
4. The Workflow is `GATE_FAILED`.
5. The system returns all available provenance without
   fabricating Review Task or Review Decision information.

### A2 — Lifecycle Is Still In Progress

1. Some downstream lifecycle artifacts do not yet exist.
2. The system returns all provenance information currently
   available.
3. Missing future artifacts are represented as not yet
   available.

### A3 — Workflow Failed Before Evaluation

1. A technical failure occurred during validation,
   preprocessing, training or model registration.
2. Some downstream model/evaluation evidence may not exist.
3. The system returns the available Workflow, execution, failure
   and provenance information without fabricating missing
   artifacts.

### A4 — Unauthorized User

1. A user without the required authorization requests
   provenance information.
2. The system rejects the request.
3. No protected provenance information is returned.

## Postconditions

- No lifecycle state is modified.
- The user receives the available provenance information when
  authorized.

## Related Requirements

FR-003, FR-005, FR-006, FR-008, FR-015, FR-022, FR-023,
FR-024, FR-025, FR-027, FR-029, FR-030, FR-031, FR-032

## Related Business Rules

BR-005, BR-006, BR-007, BR-008, BR-009, BR-010

---

## 3. Core End-to-End Scenarios

### Scenario 1 — Happy Path

```text
Dataset Registration
→ Dataset Version
→ Workflow 1 CREATED
→ exact context pinned
→ IN_PROGRESS
→ Validation Result valid=true
→ optional Preprocessing
→ Training Run 1
→ Model Version 1
→ Evaluation Run 1
→ Evaluation Result 1
→ Quality Gate PASS
→ Review Task PENDING
→ WAITING_FOR_REVIEW
→ APPROVE
→ Review Task COMPLETED
→ Workflow APPROVED
```

Expected result:

The approved Workflow and its reviewed Model Version can be
traced through Validation Result, optional preprocessing,
Training Run, Evaluation Run, Evaluation Result, Quality Gate
Result, Review Task and Review Decision to the exact pinned
source Dataset Version, evaluation Dataset Version, Plugin
Registration and Quality Gate Policy.

### Scenario 2 — Human Rejection

```text
Dataset Version
→ Workflow 1
→ Validation Result valid=true
→ Training Run
→ Model Version
→ Evaluation Run
→ Evaluation Result
→ Quality Gate PASS
→ Review Task PENDING
→ WAITING_FOR_REVIEW
→ REJECT
→ Review Task COMPLETED
→ Workflow REJECTED
```

Expected result:

Passing the technical Quality Gate does not force approval.

The explicit human rejection is preserved as lifecycle evidence
and the terminal Workflow is not reopened.

### Scenario 3 — Quality Gate Failure and New Attempt

First attempt:

```text
Workflow 1
→ Dataset Version A
→ Validation Result valid=true
→ Training Run 1
→ Model Version 1
→ Evaluation Run 1
→ Evaluation Result 1
→ Quality Gate FAIL
→ Workflow GATE_FAILED
→ Stop
```

The ML Engineer inspects the evidence and starts another
attempt:

```text
Workflow 2
→ Dataset Version A or B
→ new exact pinned context
→ Validation Result
→ Training Run 2
→ Model Version 2
→ Evaluation Run 2
→ Quality Gate ...
```

Expected result:

The framework does not automatically retrain after a failed
Quality Gate.

Workflow 1, Training Run 1, Model Version 1, Evaluation Run 1,
Evaluation Result 1 and Quality Gate Result remain preserved for
traceability.

The new attempt creates a new Workflow rather than adding
another Training Run to Workflow 1.

### Scenario 4 — Domain Validation Failure

```text
Dataset Version
→ Workflow
→ IN_PROGRESS
→ Domain Validation executes successfully
→ Validation Result valid=false
→ VALIDATION_FAILED
→ Stop
```

Expected result:

No preprocessing, Training Run, Model Version, Evaluation Run or
Human Review Task is created after the validation rejection.

The Validation Result remains available with its violations and
warnings.

A corrected later attempt requires a new Workflow.

---

## 4. Use Case to Requirement Mapping

| Use Case | Main Requirements |
|---|---|
| UC-01 Manage Dataset | FR-001, FR-002, FR-003, FR-023, FR-025 |
| UC-02 Run Training Workflow | FR-003, FR-004, FR-005, FR-006, FR-016, FR-017, FR-018, FR-019, FR-020, FR-021, FR-022, FR-023, FR-025, FR-026, FR-027, FR-028, FR-029, FR-030, FR-031, FR-032, FR-033 |
| UC-03 Evaluate Model | FR-007, FR-008, FR-009, FR-010, FR-011, FR-019, FR-020, FR-021, FR-022, FR-023, FR-031, FR-032, FR-033 |
| UC-04 Review Model | FR-011, FR-012, FR-013, FR-014, FR-015, FR-019, FR-020, FR-022, FR-023, FR-025, FR-033 |
| UC-05 Manage Domain Plugin | FR-016, FR-017, FR-018, FR-023, FR-025, FR-032 |
| UC-06 Inspect Model Provenance | FR-003, FR-005, FR-006, FR-008, FR-015, FR-022, FR-023, FR-024, FR-025, FR-027, FR-029, FR-030, FR-031, FR-032 |
