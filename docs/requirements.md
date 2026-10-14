# System Requirements

## 1. Purpose

This document defines the initial requirements for the
Domain-Extensible AI Lifecycle Management Framework.

The requirements focus on the capabilities required to manage
an AI/CV lifecycle while maintaining clear separation between
the Core Framework and domain-specific implementations.

The initial requirements use the following P0 lifecycle
principles:

- one Workflow represents one end-to-end lifecycle attempt;
- exact lifecycle versions are pinned before execution;
- domain validation evidence is explicit;
- preprocessing is optional and traceable when used;
- training and evaluation attempts remain explicit;
- Quality Gate evidence is separate from Human Review;
- terminal Workflow outcomes are not reopened.

---

## 2. Actors and Roles

The framework defines permissions and workflow responsibilities
by role rather than by individual user.

A single user may hold multiple roles.

### 2.1 ML Engineer

The ML Engineer is responsible for preparing and executing
AI/CV lifecycle activities.

Responsibilities include:

- Registering datasets.
- Creating and managing dataset versions.
- Starting lifecycle workflows.
- Providing required lifecycle configuration.
- Monitoring workflow execution.
- Viewing validation, preprocessing and training results.
- Viewing model versions and evaluation results.
- Inspecting Quality Gate outcomes.

### 2.2 Reviewer

The Reviewer is responsible for human decisions after a model
has passed the required Quality Gate and a pending Review Task
has been created.

Responsibilities include:

- Viewing pending Review Tasks.
- Inspecting model information and evaluation evidence.
- Approving a model.
- Rejecting a model.
- Recording the review decision.

### 2.3 Administrator

The Administrator is responsible for framework-level
administrative operations.

Responsibilities include:

- Registering and managing Domain Plugins.
- Managing framework-level configuration where required.
- Inspecting audit and provenance information.
- Managing role assignments where required.

---

## 3. Business Rules

### BR-001 — Quality Gate Before Human Review

Only a model version whose Evaluation Result successfully
produces a PASS Quality Gate Result may become eligible for
Human Review.

A PASS gate decision shall create at most one Review Task in P0.

A FAIL Quality Gate Result shall not create a Review Task.

### BR-002 — Quality Gate Does Not Imply Approval

Passing the Quality Gate only indicates that the model evidence
satisfies the configured technical evaluation criteria in the
exact Quality Gate Policy version used by the Workflow.

It does not mean that the model has been approved.

### BR-003 — Human Decision Required for Approval

A Workflow shall not reach the APPROVED state without an
explicit persisted Human Review decision.

A Reviewer may approve or reject a model that has an eligible
pending Review Task.

### BR-004 — Role-Based Responsibilities

Permissions and workflow responsibilities shall be defined
by role rather than by individual user.

A single user may hold multiple roles.

### BR-005 — Dataset-to-Model Traceability

Every trained Model Version shall be traceable to the exact
Dataset Version and Training Run that produced it.

If preprocessing was used, the Model Version shall also be
traceable through the Training Run to the exact Prepared Data
Artifact and its source Dataset Version.

### BR-006 — Evaluation and Gate Traceability

Every Quality Gate Result shall be traceable to:
- the Evaluation Result on which the decision was based;
- the Evaluation Run that produced that result;
- the exact Quality Gate Policy version applied.

### BR-007 — Review Traceability

Every Human Review decision shall preserve sufficient
relationships to identify:

- the associated Review Task;
- the reviewed model through the Review Task provenance chain;
- the decision;
- the reviewer;
- the decision time.

### BR-008 — Domain Validation Outcome Semantics

A successful Domain Validation execution shall produce a
Validation Result.

If `ValidationResult.valid = false`, the Workflow shall reach
`VALIDATION_FAILED`.

This outcome shall not be treated as a technical `FAILED`
Workflow.

If Domain Validation cannot execute successfully, no successful
Validation Result shall be produced and the Workflow shall reach
`FAILED`.

### BR-009 — One Workflow per Lifecycle Attempt

One Workflow represents one end-to-end lifecycle attempt in P0.

A terminal Workflow shall not be reopened.

If another lifecycle attempt is required after
`VALIDATION_FAILED`, `GATE_FAILED`, `REJECTED` or `FAILED`, the
system shall create a new Workflow.

### BR-010 — Exact Lifecycle Version Pinning

Before a Workflow enters `IN_PROGRESS`, the framework shall pin
the exact required lifecycle context, including:

- source Dataset Version;
- evaluation Dataset Version;
- Plugin Registration version;
- Quality Gate Policy version;
- required lifecycle configuration.

The running Workflow shall not silently switch to another
version.

### BR-011 — Review Task Before Waiting State

Quality Gate PASS alone is insufficient for the Workflow to
enter `WAITING_FOR_REVIEW`.

The Workflow may enter `WAITING_FOR_REVIEW` only after a
Review Task has been successfully created with status `PENDING`.

---

## 4. Functional Requirements

### 4.1 Dataset Management

**FR-001 — Dataset Registration**

The system shall allow an authorized ML Engineer to register
a dataset.

**FR-002 — Dataset Versioning**

The system shall allow Dataset Versions to be created and
identified independently.

A registered Dataset Version that participates in lifecycle
history shall not be silently modified.

**FR-003 — Dataset Version Traceability**

The system shall preserve sufficient metadata and relationships
to identify the exact source Dataset Version and exact evaluation
Dataset Version pinned by a lifecycle Workflow.

The Training Run shall remain traceable to the source Dataset
Version used for training.

---

### 4.2 Training and Model Lifecycle

**FR-004 — Lifecycle Training Workflow**

The system shall allow an authorized ML Engineer to start a
lifecycle Workflow using an exact source Dataset Version, an
exact evaluation Dataset Version, a compatible registered Domain
Plugin and the required lifecycle configuration.

The evaluation Dataset Version may be the same as the source
Dataset Version.

The Workflow shall execute required lifecycle stages in the
controlled order defined by the Workflow state model.

**FR-005 — Training Run Tracking**

The system shall create and maintain a distinct Training Run
record when a Workflow reaches the training stage.

A P0 Workflow shall have at most one Training Run.

A failed Training Run shall remain traceable.

**FR-006 — Model Version Registration**

The system shall register a Model Version only from a successful
Training Run.

The registered Model Version shall reference the Training Run
that produced it.

A failed Training Run shall not register a successful Model
Version.

---

### 4.3 Evaluation and Quality Gate

**FR-007 — Model Evaluation**

The system shall create a distinct Evaluation Run when a
Workflow reaches the evaluation stage.

The system shall evaluate the Model Version using the evaluation
capability provided for the exact Plugin Registration pinned by
the Workflow.

The Evaluation Run shall reference the exact evaluation Dataset
Version pinned by the Workflow. It shall not resolve a different
or implicit latest evaluation Dataset Version.

A P0 Workflow shall have at most one Evaluation Run.

**FR-008 — Evaluation Result Recording**

The system shall persist exactly one official Evaluation Result
for a successful Evaluation Run in P0.

A failed Evaluation Run shall remain traceable and shall not
produce an official Evaluation Result.

The Evaluation Result shall derive its execution context through
its Evaluation Run.

**FR-009 — Quality Gate Evaluation**

The system shall evaluate a persisted Evaluation Result against
the exact Quality Gate Policy version pinned by the Workflow.

A Quality Gate Result shall be created only when the policy can
be evaluated successfully.

If the policy cannot be validly evaluated, no Quality Gate
Result shall be created and the Workflow shall be treated as a
technical failure.

**FR-010 — Quality Gate Enforcement**

If `QualityGateResult = FAIL`, the system shall transition the
Workflow to `GATE_FAILED`.

A FAIL Quality Gate Result shall not create a Human Review Task.

`GATE_FAILED` shall be treated as a valid model-quality outcome,
not a technical `FAILED` outcome.

---

### 4.4 Human-in-the-Loop Review

**FR-011 — Review Task Creation**

The system shall create a Human Review Task only after a PASS
Quality Gate Result.

The created Review Task shall initially be `PENDING`.

The Workflow shall enter `WAITING_FOR_REVIEW` only after the
PENDING Review Task has been created successfully.

If Review Task creation fails technically after gate PASS, the
Workflow shall not enter `WAITING_FOR_REVIEW`.

**FR-012 — Review Evidence**

The system shall provide the Reviewer with the Model Version
information, Evaluation Result, Quality Gate evidence and other
available lifecycle evidence required for review.

**FR-013 — Model Approval**

The system shall allow an authorized Reviewer to submit an
APPROVE decision for an eligible PENDING Review Task.

The Workflow shall reach `APPROVED` only after the APPROVE
Review Decision is successfully persisted and the Review Task is
completed.

**FR-014 — Model Rejection**

The system shall allow an authorized Reviewer to submit a REJECT
decision for an eligible PENDING Review Task.

The Workflow shall reach `REJECTED` only after the REJECT Review
Decision is successfully persisted and the Review Task is
completed.

**FR-015 — Review Decision Recording**

The system shall persist at most one Review Decision for a
Review Task in P0.

A completed Review Task shall have exactly one Review Decision.

If persistence of a submitted Review Decision fails technically:
- no Review Decision shall be considered recorded;
- the Review Task shall remain `PENDING`;
- the Workflow shall remain `WAITING_FOR_REVIEW`;
- the reviewer may retry the submission.

---

### 4.5 Domain Plugin Management

**FR-016 — Domain Plugin Registration**

The system shall allow an authorized Administrator to register a
Domain Plugin release that satisfies the framework's Domain
Contract.

A `(plugin_id, version)` release identity shall not be silently
overwritten.

**FR-017 — Domain Plugin Validation**

The system shall validate that a Domain Plugin satisfies the
required Domain Contract before the plugin release can
participate in new lifecycle execution.

Declared required capabilities shall have compatible
implementations.

**FR-018 — Domain Plugin Selection**

The system shall allow a compatible registered Domain Plugin
release to be selected for a lifecycle Workflow.

The exact Plugin Registration version used by the Workflow shall
be pinned before execution and shall not silently switch to a
different version.

---

### 4.6 Workflow Management

**FR-019 — Workflow State**

The system shall maintain the current orchestration-level state
of each Workflow.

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

Detailed operation states such as Training Run or Evaluation Run
status shall remain owned by their corresponding lifecycle
entities rather than duplicated as Workflow states.

**FR-020 — Controlled State Transition**

The system shall allow Workflow state transitions only when
their required conditions and lifecycle evidence are satisfied.

In particular:
- `VALIDATION_FAILED` requires a successful Validation Result
  with `valid = false`;
- `GATE_FAILED` requires a valid FAIL Quality Gate Result;
- `WAITING_FOR_REVIEW` requires a PASS Quality Gate Result and a
  successfully created PENDING Review Task;
- `APPROVED` requires a persisted APPROVE Review Decision;
- `REJECTED` requires a persisted REJECT Review Decision.

**FR-021 — Workflow Failure Recording**

The system shall record technical Workflow failures with
sufficient information to identify the failed lifecycle stage
and associated execution context.

Technical `FAILED` shall remain distinct from:
- `VALIDATION_FAILED`;
- `GATE_FAILED`;
- `REJECTED`.

---

### 4.7 Audit and Provenance

**FR-022 — Lifecycle Provenance**

The system shall preserve traceable lifecycle relationships
sufficient to reconstruct the relevant provenance of a
Workflow.

The conceptual provenance includes:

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

The implementation need not duplicate every upstream identifier
inside every downstream entity when the provenance can be
derived consistently.

**FR-023 — Audit Events**

The system shall record significant lifecycle actions, state
changes, administrative changes and technical failures as audit
events.

**FR-024 — Provenance Query**

The system shall allow an authorized user to inspect available
provenance for a Model Version and its associated Workflow.

The query shall support partial lifecycle provenance when the
Workflow has not produced all downstream artifacts.

**FR-025 — Role-Based Authorization**

The system shall authorize protected operations according
to the roles assigned to the requesting user.

Operations restricted to ML Engineer, Reviewer or
Administrator responsibilities shall be rejected when the
requesting user does not hold the required role.

---

### 4.8 Domain Validation and Data Preparation

**FR-026 — Domain Validation Execution**

After a Workflow enters `IN_PROGRESS`, the system shall invoke
the selected plugin's Validation Capability when that capability
is required by the lifecycle.

Domain Validation shall use the exact source Dataset Version and
Plugin Registration pinned by the Workflow.

The separately pinned evaluation Dataset Version does not create
a second Validation Result in P0.

**FR-027 — Validation Result Recording**

When Domain Validation executes successfully, the system shall
persist a Validation Result containing at least:
- whether the input is valid;
- blocking violations;
- non-blocking warnings;
- summary information required by the lifecycle.

A P0 Workflow shall have at most one Validation Result.

**FR-028 — Domain Validation Enforcement**

If a successful Validation Result has `valid = false`, the
system shall transition the Workflow to `VALIDATION_FAILED` and
shall not start downstream preprocessing, training or
evaluation.

If Domain Validation fails technically, the system shall
transition the Workflow to `FAILED`.

**FR-029 — Optional Preprocessing Tracking**

When lifecycle configuration requires domain-specific
preprocessing, the system shall create and track one
Preprocessing Operation for the P0 Workflow.

A failed Preprocessing Operation shall remain traceable and
shall not produce an official Prepared Data Artifact.

**FR-030 — Prepared Data Artifact Registration**

A successful Preprocessing Operation shall register one official
Prepared Data Artifact in P0.

The Prepared Data Artifact shall remain traceable to:
- its producing Preprocessing Operation;
- the source Dataset Version;
- the Workflow that caused the operation.

---

### 4.9 Workflow Attempt and Context Integrity

**FR-031 — Workflow Attempt Identity**

The system shall represent each P0 end-to-end lifecycle attempt
with one distinct Workflow identity.

A P0 Workflow shall contain at most:
- one Validation Result;
- one Preprocessing Operation;
- one Training Run;
- one Evaluation Run;
- one Review Task;
- one Review Decision.

**FR-032 — Exact Context Pinning**

Before a Workflow transitions from `CREATED` to `IN_PROGRESS`,
the system shall validate and pin the exact required lifecycle
context, including:
- source Dataset Version;
- evaluation Dataset Version;
- Plugin Registration version;
- Quality Gate Policy version;
- lifecycle configuration.

The running Workflow shall not silently resolve a different
source Dataset Version, evaluation Dataset Version, Plugin
Registration version or Quality Gate Policy version.

**FR-033 — Terminal Workflow Immutability**

The following P0 states are terminal:

```text
VALIDATION_FAILED
GATE_FAILED
APPROVED
REJECTED
FAILED
```

A terminal Workflow shall not be reopened.

A later lifecycle attempt shall create a new Workflow.

---

## 5. Non-Functional Requirements

### NFR-001 — Modularity

The system shall maintain explicit boundaries between major
Core Framework modules.

### NFR-002 — Domain Extensibility

Adding a compatible Domain Plugin shall not require rewriting
the Core lifecycle logic.

### NFR-003 — Testability

Core lifecycle behavior and Domain Plugin contracts shall be
testable through automated tests.

Lifecycle tests shall cover both normal transitions and invalid
or forbidden transitions.

### NFR-004 — Reproducibility

The project shall provide sufficient configuration,
version-pinning information and documentation to reproduce the
supported development, testing and demonstration environment.

### NFR-005 — Maintainability

Important public contracts and architectural decisions shall
be explicitly documented.

### NFR-006 — Traceability

Important lifecycle artifacts, execution attempts, policies and
decisions shall use stable identifiers and preserve their
relationships.

---

## 6. Initial Authorization Model

The initial framework shall recognize at least the following
roles:

- ML_ENGINEER
- REVIEWER
- ADMIN

A user may hold more than one role.

The MVP does not require each role to be assigned to a
different physical person.

The MVP also does not require a rule that prevents the same
user from both training and reviewing a model.

Such segregation-of-duties policies may be introduced later
if required by a specific domain or governance policy.

---

## 7. Requirement Scope Notes

The following are intentionally not requirements of the
initial SE121 implementation:

- Active Learning
- Domain Adaptation
- Uncertainty-based sample selection
- Multi-Agent orchestration
- MCP integration
- Distributed microservices
- Kubernetes deployment
- automatic retraining after `GATE_FAILED`
- automatic retraining after `REJECTED`
- multiple Training Runs inside one P0 Workflow
- multiple Evaluation Runs inside one P0 Workflow
- reopening terminal Workflows
- multi-reviewer voting or review escalation

These capabilities may be considered in later project or
research phases.
