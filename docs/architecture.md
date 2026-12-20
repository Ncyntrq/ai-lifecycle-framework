# Architecture

## 1. Purpose

This document describes the initial software architecture of the
Domain-Extensible AI Lifecycle Management Framework.

The architecture is designed to support the lifecycle of
Computer Vision applications while maintaining clear separation
between reusable lifecycle capabilities and domain-specific
implementation.

The initial implementation follows a modular monolith approach.

The architecture prioritizes:

- clear module boundaries;
- domain extensibility;
- lifecycle orchestration;
- human oversight;
- evaluation and quality control;
- provenance and auditability;
- testability;
- maintainability;
- reproducibility.

This document describes the logical architecture of the initial
framework. Detailed class design, persistence schema and concrete
technology choices may be refined in later design and
implementation phases.

---

## 2. Architectural Goals

The architecture shall support the following goals.

### 2.1 Lifecycle Management

The framework shall manage an AI/CV lifecycle that includes
explicit source and evaluation Dataset Version selection, domain
validation, optional data preparation, training, model
registration, evaluation, Quality Gate enforcement, Human Review
and final lifecycle decisions.

One Workflow represents one end-to-end lifecycle attempt in P0.

### 2.2 Domain Extensibility

The Core Framework shall not contain logic that is specific to a
particular Computer Vision domain.

Domain-specific behavior shall be provided through Domain Plugins
that satisfy explicit framework contracts.

Adding a compatible Domain Plugin shall not require rewriting the
Core lifecycle logic.

### 2.3 Explicit Module Boundaries

Major framework capabilities shall have explicit responsibilities
and controlled dependencies.

A module shall not directly manipulate another module's internal
persistence or internal state.

### 2.4 Traceability

The framework shall preserve the relationships required to trace
a lifecycle attempt, its model artifacts, technical evidence,
Quality Gate decision and Human Review outcome.

The primary provenance structure is conceptually:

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

Derived entities do not need to duplicate upstream identifiers
when the same provenance can be obtained through their producing
entity.

Historical lifecycle evidence shall remain traceable to the exact
source Dataset Version, evaluation Dataset Version, Plugin
Registration and Quality Gate Policy used by the Workflow.

### 2.5 Human Oversight

Technical evaluation shall not automatically imply model
approval.

A model that passes its required Quality Gate shall proceed to
Human Review before it can reach an APPROVED lifecycle state.

### 2.6 Reproducibility

Important lifecycle artifacts shall use stable identifiers and
preserve sufficient metadata and relationships to support
reproducibility and historical inspection.

---

## 3. Architectural Style

The initial implementation uses a modular monolith.

The framework is deployed as one application while maintaining
explicit logical boundaries between major modules.

The modular monolith is selected to reduce infrastructure and
operational complexity during the initial project while still
allowing architectural boundaries to be designed, implemented
and tested.

The initial architecture does not require:

- distributed microservices;
- message queues;
- Kubernetes orchestration;
- independent deployment of Core modules;
- distributed transaction management.

These capabilities may be introduced later only when supported
by concrete technical requirements.

---

## 4. High-Level System Architecture

The framework is divided into two major architectural areas:

1. Core Framework
2. Domain Plugins

The Core Framework contains reusable lifecycle capabilities.

Domain Plugins provide domain-specific Computer Vision behavior
through explicit contracts.

Conceptually:

Human / API / UI
        |
        v
+-----------------------+
| Workflow Orchestration|
+-----------+-----------+
            |
            |
   +--------+--------+-------------------+
   |                 |                   |
   v                 v                   v
Dataset         Model Lifecycle      Evaluation
                                      |
                                      v
                                 Quality Gate
   |                 |                   |
   +-----------------+-------------------+
                     |
                     v
               Human Review

        Audit / Provenance

            |
            v
     Plugin Management
            |
            v
       Domain Contract
          ^       ^
          |       |
     Medical    Future
      Plugin     Plugin

The diagram represents logical responsibilities and dependency
direction rather than deployment units.

---

## 5. Core Modules

The initial Core Framework contains the following logical
modules:

- Dataset
- Model Lifecycle
- Workflow
- Evaluation
- Human Review
- Audit / Provenance
- Plugin Management

Each module owns a specific lifecycle responsibility.

---

## 6. Dataset Module

### 6.1 Responsibility

The Dataset module manages dataset identity, dataset versions and
generic dataset metadata required by the framework.

### 6.2 Owned Concepts

The Dataset module owns:

- Dataset
- Dataset Version
- generic dataset metadata
- Preprocessing Operation lifecycle metadata
- Prepared Data Artifact lifecycle metadata
- relationships between a Dataset and its Dataset Versions

Owning preprocessing lifecycle metadata does not mean that the
Dataset module implements domain-specific preprocessing
computation. Such computation remains delegated through the
Domain Contract.

### 6.3 Main Capabilities

The Dataset module provides capabilities to:

- register a Dataset;
- create a Dataset Version;
- retrieve a Dataset Version;
- validate generic dataset metadata;
- preserve Dataset Version history;
- expose stable Dataset Version references to other modules;
- create and maintain Preprocessing Operation lifecycle records;
- register Prepared Data Artifact references after successful
  preprocessing;
- preserve failed preprocessing attempts for traceability.

### 6.4 Dataset Version Invariant

A registered Dataset Version that participates in lifecycle
history shall be treated as immutable.

If the dataset content changes, a new Dataset Version shall be
created instead of modifying the historical version.

For example:

Dataset A
├── Version 1
│   └── Training Run 1
├── Version 2
│   └── Training Run 2
└── Version 3
    └── Training Run 3

The implementation does not necessarily need to physically copy
all dataset files for every version.

Logical version immutability may later be implemented through
mechanisms such as manifests, snapshots, content hashes or
stable object references.

### 6.5 Excluded Responsibilities

The Dataset module does not own:

- model training;
- Model Versions;
- evaluation;
- Quality Gate decisions;
- Human Review;
- workflow orchestration;
- domain-specific preprocessing;
- domain-specific dataset validation rules.

---

## 7. Model Lifecycle Module

### 7.1 Responsibility

The Model Lifecycle module manages Training Runs, Model Versions
and the lifecycle metadata associated with trained model
artifacts.

### 7.2 Owned Concepts

The Model Lifecycle module owns:

- Training Run
- Model Version
- model artifact reference
- Training Run to Model Version relationship

### 7.3 Main Capabilities

The Model Lifecycle module provides capabilities to:

- create a Training Run;
- maintain Training Run status;
- record training execution metadata;
- preserve failed Training Runs;
- register a Model Version after successful training;
- associate a Model Version with its producing Training Run;
- retrieve Model Version lifecycle information.

### 7.4 Training and Model Registration

The Model Lifecycle module does not implement the
domain-specific training algorithm.

Training computation is delegated to the selected Domain Plugin
through the Domain Contract.

Conceptually:

Workflow
    |
    v
Model Lifecycle
    |
    | create Training Run
    v
Domain Contract
    |
    v
Domain Plugin
    |
    | training output
    v
Model Lifecycle
    |
    | register
    v
Model Version

### 7.5 Training Run Invariants

Every successful Model Version shall originate from a
successfully completed Training Run.

Every Model Version shall reference the Training Run that
produced it.

A failed Training Run shall remain identifiable for audit and
troubleshooting.

Artifacts produced by a failed Training Run, such as temporary
checkpoints, shall not automatically become successful Model
Versions.

### 7.6 Excluded Responsibilities

The Model Lifecycle module does not own:

- Dataset Version;
- domain-specific training algorithms;
- evaluation metrics;
- Quality Gate policy;
- Human Review;
- workflow state transitions.

---

## 8. Workflow Module

### 8.1 Responsibility

The Workflow module owns lifecycle orchestration.

It determines:

- the current workflow state;
- valid state transitions;
- the next lifecycle capability that must be invoked;
- the conditions required for a transition;
- the path taken when lifecycle results cause branching.

### 8.2 Orchestration Principle

The Workflow module coordinates work but does not implement
domain-specific computation.

The primary principle is:

Workflow owns orchestration, not domain computation.

For example, the Workflow module may coordinate:

Training
→ Model Registration
→ Evaluation
→ Quality Gate
→ Human Review

but it shall not directly calculate medical metrics, execute
domain-specific preprocessing or manipulate another module's
database tables.

### 8.3 Workflow State

A Workflow shall maintain an identifiable orchestration-level
state.

The P0 Workflow states are:

- CREATED
- IN_PROGRESS
- WAITING_FOR_REVIEW
- VALIDATION_FAILED
- GATE_FAILED
- APPROVED
- REJECTED
- FAILED

The Workflow state is intentionally coarse-grained.

Detailed operation progress such as preprocessing, training and
evaluation is owned by the corresponding lifecycle entities
rather than duplicated as Workflow states.

For example:

```text
Workflow = IN_PROGRESS
TrainingRun = RUNNING
```

or:

```text
Workflow = IN_PROGRESS
EvaluationRun = RUNNING
```

UI/API stage labels such as TRAINING or EVALUATING may be derived
from lifecycle records, but they are not additional persisted
Workflow states in P0.

The detailed transition semantics are defined in
`workflow-state-model.md`.

### 8.4 Example Transitions

Conceptually:

```text
CREATED
→ IN_PROGRESS
```

If domain validation executes successfully but the input is not
domain-valid:

```text
IN_PROGRESS
→ VALIDATION_FAILED
```

If a required lifecycle operation fails technically:

```text
IN_PROGRESS
→ FAILED
```

If Quality Gate evaluates successfully and returns FAIL:

```text
IN_PROGRESS
→ GATE_FAILED
```

If Quality Gate returns PASS and a PENDING Review Task is
successfully created:

```text
IN_PROGRESS
→ WAITING_FOR_REVIEW
```

If Human Review approves:

```text
WAITING_FOR_REVIEW
→ APPROVED
```

If Human Review rejects:

```text
WAITING_FOR_REVIEW
→ REJECTED
```

`VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED` and
`FAILED` are terminal in P0.

A terminal Workflow is not reopened. A new lifecycle attempt is
represented by a new Workflow.

### 8.5 Module Interaction

The Workflow module shall request capabilities from other modules
through explicit module interfaces.

For example, the Workflow module may request:

- Dataset module to resolve the exact source Dataset Version and
  exact evaluation Dataset Version;
- Plugin Management to resolve an exact Plugin Registration;
- a Domain Validation capability through the Domain Contract;
- Dataset module to create preprocessing lifecycle records when
  preprocessing is configured;
- Model Lifecycle module to create a Training Run;
- Evaluation module to create and execute an Evaluation Run;
- Evaluation module to apply the pinned Quality Gate Policy;
- Human Review module to create a Review Task.

The Workflow module shall not directly manipulate the internal
persistence of these modules.

The Workflow pins the exact source Dataset Version, exact
evaluation Dataset Version, Plugin Registration, Quality Gate
Policy and required lifecycle configuration before entering
`IN_PROGRESS`.

The source and evaluation Dataset Versions may reference the same
Dataset Version. Even when they are equal, both roles remain
explicit in the Workflow context so execution never depends on an
implicit evaluation-data choice.

### 8.6 Excluded Responsibilities

The Workflow module does not own:

- dataset persistence;
- Model Version registration logic;
- domain-specific training;
- metric computation;
- domain-specific Quality Gate policy;
- review decision persistence;
- plugin implementation logic.

---

## 9. Evaluation Module

### 9.1 Responsibility

The Evaluation module manages model-evaluation execution,
Evaluation Results, versioned Quality Gate Policies and Quality
Gate enforcement.

### 9.2 Owned Concepts

The Evaluation module owns:

- Evaluation Run
- Evaluation Result
- Quality Gate Policy lifecycle records
- Quality Gate Result
- Evaluation Run to Evaluation Result relationship
- relationships required to trace gate decisions to exact
  Evaluation Results and Quality Gate Policy versions

### 9.3 Evaluation Flow

The Evaluation module coordinates with the selected Domain
Plugin to obtain domain-specific evaluation evidence.

Conceptually:

```text
Model Version
    |
    v
Evaluation Run
    |
    v
Domain Contract
    |
    v
Domain Plugin
    |
    | structured evaluation output
    v
Evaluation Module
    |
    | persist immutable evidence
    v
Evaluation Result
    |
    | apply pinned Quality Gate Policy
    v
Quality Gate Result
    |
    v
Workflow Module
```

A failed Evaluation Run remains traceable but produces no
official Evaluation Result.

A Quality Gate Result is created only when policy evaluation
completes successfully.

### 9.4 Domain-Specific Metrics

Metric computation that depends on the domain belongs to the
Domain Plugin.

For example, one domain may produce:

- Dice;
- Sensitivity;
- Specificity.

Another domain may produce:

- mAP;
- Precision;
- Recall.

The Core Evaluation module shall not require all domains to use
the same metrics.

### 9.5 Quality Gate Policy

Domain-specific Quality Gate semantics may be provided by a
Domain Plugin or associated domain configuration.

However, the exact Quality Gate Policy used by a lifecycle
attempt is a Core-managed, versioned lifecycle entity.

The Core owns:
- policy identity;
- policy versioning;
- persistence;
- historical integrity;
- policy status;
- generic evaluation mechanism;
- enforcement.

A Domain Plugin may provide policy definitions or defaults, but
changing a threshold does not require changing plugin version
unless plugin implementation also changes.

Therefore:

Domain owns policy semantics.

Core owns policy lifecycle, mechanism and enforcement.

The exact policy version is pinned by Workflow before execution
begins and is traceable from every Quality Gate Result.

### 9.6 Evaluation Invariants

Every Evaluation Run shall reference the Model Version being
evaluated and the exact evaluation context required by the
lifecycle.

A successful Evaluation Run produces exactly one official
Evaluation Result in P0.

A failed Evaluation Run produces no official Evaluation Result.

Evaluation Result stores immutable measurement evidence and
derives model and evaluation execution context through its
Evaluation Run.

Every Quality Gate Result shall reference an identifiable
Evaluation Result and one exact Quality Gate Policy version.

Quality Gate execution failure shall not be represented as
`QualityGateResult = FAIL`.

A Quality Gate PASS shall not imply model approval.

A Quality Gate PASS only makes the model eligible for Review Task
creation. Workflow enters `WAITING_FOR_REVIEW` only after a
PENDING Review Task has been successfully created.

### 9.7 Excluded Responsibilities

The Evaluation module does not own:

- domain-specific metric implementation;
- training;
- Model Version registration;
- Human Review decision;
- workflow state transitions.

---

## 10. Human Review Module

### 10.1 Responsibility

The Human Review module manages human review activities after a
Model Version has passed its required Quality Gate.

### 10.2 Owned Concepts

The Human Review module owns:

- Review Task
- Review Decision
- reviewer information associated with a decision
- decision timestamp and review metadata

### 10.3 Main Capabilities

The Human Review module provides capabilities to:

- create a Review Task;
- retrieve pending Review Tasks;
- expose review evidence;
- validate review eligibility;
- accept an APPROVE decision;
- accept a REJECT decision;
- persist the human decision;
- return the review outcome to Workflow.

### 10.4 Review Invariants

A Review Task shall only be created from an identifiable
Quality Gate Result whose decision is PASS.

A Quality Gate Result whose decision is FAIL shall create no
Review Task.

A Review Decision shall be associated with a valid Review Task.

A PENDING Review Task has no Review Decision.

A COMPLETED Review Task has exactly one Review Decision.

A Model Version shall not reach the APPROVED state without an
explicit persisted Human Review decision.

### 10.5 Workflow Interaction

The Human Review module records human review evidence.

The Workflow module owns the lifecycle state transition resulting
from that evidence.

Conceptually:

```text
QualityGateResult = PASS
    |
    v
ReviewTask = PENDING
    |
    v
Workflow = WAITING_FOR_REVIEW
    |
    +-- persisted APPROVE decision → APPROVED
    |
    └-- persisted REJECT decision  → REJECTED
```

If persistence of a submitted Review Decision fails technically,
the Workflow remains `WAITING_FOR_REVIEW`, the Review Task remains
PENDING, and no decision is considered recorded.

The reviewer may retry the submission.

This review-write failure does not by itself convert the
successful lifecycle attempt into terminal `FAILED`.

### 10.6 Excluded Responsibilities

The Human Review module does not own:

- Model Version registration;
- training;
- Evaluation Result computation;
- Quality Gate policy;
- workflow state transitions.

---

## 11. Audit and Provenance Module

### 11.1 Responsibility

The Audit and Provenance module supports lifecycle auditability
and traceability.

### 11.2 Audit

Audit information records significant lifecycle actions and
state changes.

Audit events may contain information such as:

- actor;
- action;
- lifecycle entity;
- timestamp;
- relevant context;
- state transition;
- failure information where applicable.

Audit answers questions such as:

- who performed an operation;
- what operation occurred;
- when it occurred;
- what lifecycle state changed.

### 11.3 Provenance

Provenance describes relationships between lifecycle artifacts,
executions, policies and decisions.

The primary provenance structure is:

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

Provenance answers questions such as:

- which exact source Dataset Version was pinned by the Workflow;
- which exact evaluation Dataset Version was pinned by the
  Workflow;
- which plugin release influenced the lifecycle execution;
- whether domain validation succeeded or rejected the input;
- which Training Run produced the Model Version;
- which Evaluation Run produced the Evaluation Result;
- which exact Quality Gate Policy produced the gate decision;
- whether a Human Review occurred;
- which Review Decision was recorded.

### 11.4 Data Ownership

The Audit and Provenance module does not become the owner of all
lifecycle entities.

Dataset, Dataset Version, Preprocessing Operation, Prepared Data
Artifact, Training Run, Model Version, Evaluation Run,
Evaluation Result, Quality Gate Policy, Quality Gate Result,
Review Task, Review Decision, Workflow and Validation Result
remain owned by their corresponding Core modules.

The Audit and Provenance module may maintain Audit Events and
supporting provenance information required for efficient
inspection, but it shall not duplicate ownership of those
entities.

### 11.5 Excluded Responsibilities

The Audit and Provenance module does not own:

- Dataset Version;
- Training Run;
- Model Version;
- Evaluation Result;
- Review Task;
- Review Decision lifecycle behavior.

---

## 12. Plugin Management Module

### 12.1 Responsibility

The Plugin Management module manages registration, validation and
resolution of Domain Plugins.

### 12.2 Owned Concepts

The Plugin Management module owns:

- plugin registration;
- plugin identity;
- plugin metadata;
- plugin validation status;
- plugin registry information.

### 12.3 Main Capabilities

The Plugin Management module provides capabilities to:

- register a Domain Plugin;
- inspect plugin metadata;
- validate a plugin against the Domain Contract;
- reject incompatible plugins;
- expose registered compatible plugins;
- resolve a selected plugin implementation for a workflow.

### 12.4 Plugin Resolution

Core lifecycle logic shall not instantiate or depend directly on
concrete Domain Plugin implementations.

The Workflow or another Core module requests a plugin through
Plugin Management / Registry.

Conceptually:

Workflow
    |
    | resolve selected plugin
    v
Plugin Registry
    |
    v
Domain Contract
   ^        ^
   |        |
Medical   Future
Plugin    Plugin

Adding a new compatible plugin shall not require the Workflow
module to introduce domain-specific conditional branches.

The Core shall therefore avoid logic such as:

if domain == medical:
    use MedicalPlugin
else if domain == uav:
    use UAVPlugin

### 12.5 Excluded Responsibilities

Plugin Management does not own:

- domain-specific training;
- domain-specific metric computation;
- Dataset Versions;
- Model Versions;
- Quality Gate execution;
- Human Review;
- workflow state.

---

## 13. Domain Contract

### 13.1 Purpose

The Domain Contract defines the stable boundary between the Core
Framework and domain-specific implementations.

The Core Framework depends on the Domain Contract rather than on
concrete Domain Plugins.

### 13.2 Architectural Principle

Core depends on abstractions represented by the Domain Contract.

Concrete Domain Plugins implement those contracts.

Conceptually:

Core Framework
      |
      v
Domain Contract
    ^       ^
    |       |
Medical   Future
Plugin    Plugin

### 13.3 Domain Capabilities

The detailed capability-oriented contract is defined in
`domain-contract.md`.

At the architectural level, compatible Domain Plugins may expose
capabilities such as:

- Validation Capability;
- Preprocessing Capability;
- Training Capability;
- Evaluation Capability;
- Quality Gate Policy Provider.

Not every plugin must implement every optional capability.

Plugin metadata declares supported capabilities, and Plugin
Management validates that declared required capabilities have
compatible implementations.

The Core uses structured inputs and outputs defined by the Domain
Contract rather than domain-specific direct calls.

### 13.4 Core Protection

A Domain Plugin shall not directly manipulate Core persistence or
Core internal workflow state.

The Core provides the input/context needed by the plugin.

The plugin performs domain-specific computation.

The plugin returns outputs through explicit contracts.

The Core then manages lifecycle state, persistence and
provenance.

Conceptually:

Core
  |
  | structured input/context
  v
Domain Contract
  |
  v
Domain Plugin
  |
  | structured output
  v
Core

This boundary preserves:

- encapsulation;
- module independence;
- Core invariants;
- plugin replaceability;
- traceability integrity.

The modular monolith architecture provides a logical module
boundary.

It should not be interpreted as a process-level security
isolation boundary.

---

## 14. Dependency Rules

The initial architecture defines the following dependency rules.

### AR-01 — Workflow Owns Orchestration

Workflow owns lifecycle orchestration and state transitions.

Workflow does not own domain-specific computation.

### AR-02 — Core Depends on Domain Contract

Core modules shall depend on Domain Contracts rather than
concrete Domain Plugin implementations.

### AR-03 — Domain Policy Remains Domain-Specific

Policies, metrics, thresholds and behavior that vary by domain
shall not be hard-coded into generic Core lifecycle logic.

The Core provides mechanisms to execute and enforce applicable
policies.

### AR-04 — Explicit Module Interaction

Core modules shall interact through explicit capabilities or
interfaces.

A Core module shall not directly manipulate another module's
internal persistence.

### AR-05 — Plugin Boundary

Domain Plugins shall interact with Core through explicit
contracts.

Domain Plugins shall not directly manipulate Core persistence or
workflow internal state.

### AR-06 — Historical Lifecycle Integrity

Lifecycle artifacts that participate in provenance shall be
versioned or immutable where necessary to preserve historical
traceability and reproducibility.

### AR-07 — Plugin Registry

Concrete Domain Plugin implementations shall be registered,
validated and resolved through Plugin Management / Registry
instead of being hard-coded into Core lifecycle logic.

---

## 15. Data Ownership

The initial logical ownership is:

```text
Dataset Module
├── Dataset
├── Dataset Version
├── Preprocessing Operation
└── Prepared Data Artifact

Model Lifecycle Module
├── Training Run
└── Model Version

Evaluation Module
├── Evaluation Run
├── Evaluation Result
├── Quality Gate Policy
└── Quality Gate Result

Human Review Module
├── Review Task
└── Review Decision

Audit / Provenance Module
└── Audit Event and supporting provenance information

Plugin Management Module
└── Plugin Registration and registry metadata

Workflow Module
├── Workflow
├── Workflow state
└── Validation Result
```

Ownership means that the responsible module controls lifecycle
rules and modification of its internal entities.

Owning an execution record does not imply implementing
domain-specific computation. Domain-specific validation,
preprocessing, training and metric computation remain delegated
through the Domain Contract.

Other modules access required behavior through explicit
capabilities rather than directly manipulating another module's
internal representation.

## 16. Core Lifecycle Interaction

One P0 Workflow represents one end-to-end lifecycle attempt.

The initial training lifecycle is conceptually:

1. ML Engineer selects an exact source Dataset Version, an exact
   evaluation Dataset Version, Domain Plugin release and lifecycle
   configuration. The evaluation Dataset Version may be the same
   as the source Dataset Version.
2. Workflow validates framework-level preconditions and
   authorization.
3. Workflow pins the exact source Dataset Version, exact
   evaluation Dataset Version, Plugin Registration and Quality
   Gate Policy version.
4. Workflow transitions from `CREATED` to `IN_PROGRESS`.
5. Domain Validation executes against the source Dataset Version
   through the selected plugin.
6. Core persists a Validation Result.
7. If `valid = false`, Workflow transitions to
   `VALIDATION_FAILED` and stops.
8. If preprocessing is configured, Core creates a Preprocessing
   Operation and invokes the plugin's Preprocessing Capability.
9. Successful preprocessing registers one Prepared Data Artifact
   in P0.
10. Model Lifecycle creates one Training Run for the Workflow.
11. Domain-specific training executes through the Domain
    Contract.
12. Successful training is registered as one Model Version.
13. Evaluation creates one Evaluation Run using the exact
    evaluation Dataset Version pinned by the Workflow.
14. Domain-specific evaluation executes through the Domain
    Contract.
15. Successful evaluation produces one immutable Evaluation
    Result.
16. Evaluation applies the exact Quality Gate Policy pinned by
    the Workflow.
17. If gate decision is FAIL, Workflow transitions to
    `GATE_FAILED` and no Review Task is created.
18. If gate decision is PASS, Human Review creates one PENDING
    Review Task.
19. Only after the PENDING Review Task exists does Workflow
    transition to `WAITING_FOR_REVIEW`.
20. Reviewer submits APPROVE or REJECT.
21. Human Review persists the Review Decision and completes the
    Review Task.
22. Workflow transitions to `APPROVED` or `REJECTED`.
23. Audit and provenance information remains available for
    inspection.

A technical failure in a required lifecycle operation normally
transitions an active Workflow to `FAILED`.

A terminal Workflow is not reopened in P0. Any later lifecycle
attempt is represented by a new Workflow.

## 17. Quality Gate Interaction

Quality Gate is not modeled as a separate user-facing use case.

It is a deterministic Core operation that applies one exact
versioned Quality Gate Policy to one persisted Evaluation Result.

Conceptually:

```text
Evaluation Result
      +
Pinned Quality Gate Policy
      |
      v
Quality Gate
   /       \
 PASS      FAIL
  |          |
  v          v
Create      GATE_FAILED
ReviewTask  no ReviewTask
  |
  v
ReviewTask = PENDING
  |
  v
WAITING_FOR_REVIEW
```

A Quality Gate Result exists only when the gate evaluation
completes successfully.

`QualityGateResult = FAIL` means policy execution succeeded but
model evidence did not satisfy the policy.

If the gate cannot validly evaluate the pinned policy, for
example because required evidence is missing:

```text
no QualityGateResult
→ Workflow = FAILED
```

A Quality Gate FAIL shall not create a Human Review Task.

A Quality Gate PASS does not directly transition the Workflow to
`WAITING_FOR_REVIEW`; the PENDING Review Task must first be
created successfully.

The initial framework shall not automatically retrain a model
after a Quality Gate failure.

A new lifecycle attempt after any terminal Workflow outcome shall
be represented by a new Workflow. If that new attempt reaches
training, it creates its own Training Run.

Previous Workflows, Training Runs, Model Versions, Evaluation
Runs, Evaluation Results and Quality Gate Results shall remain
preserved for traceability.

## 18. Key Architectural Invariants

The following invariants shall be preserved by the architecture.

### Workflow Invariants

One Workflow represents one end-to-end lifecycle attempt in P0.

Terminal states are:

- VALIDATION_FAILED
- GATE_FAILED
- APPROVED
- REJECTED
- FAILED

A terminal Workflow shall not be reopened.

A new lifecycle attempt shall use a new Workflow identity.

Detailed training and evaluation progress shall remain owned by
their corresponding execution entities rather than duplicated as
Workflow states.

### Dataset Invariants

A registered historical Dataset Version shall not be silently
modified.

A new dataset state shall be represented by a new Dataset
Version.

### Validation Invariants

A successful Domain Validation execution produces explicit
Validation Result evidence.

`ValidationResult.valid = false` produces
`VALIDATION_FAILED`, not technical `FAILED`.

A technical validation execution failure produces no successful
Validation Result and results in Workflow `FAILED`.

### Training Invariants

Every successful Model Version shall originate from a successful
Training Run.

A failed Training Run shall not produce a successful Model
Version.

A P0 Workflow has at most one Training Run.

### Provenance Invariants

Every Model Version shall be traceable to its producing Training
Run.

The Training Run shall identify the exact source Dataset Version
used by the run and remain associated with the Workflow that
orchestrated it.

The Evaluation Run shall identify the exact evaluation Dataset
Version pinned by the Workflow. The evaluation Dataset Version
may be the same as or different from the source Dataset Version.

Lifecycle evidence shall remain traceable to the exact source
Dataset Version, evaluation Dataset Version, Plugin Registration
and Quality Gate Policy used by the Workflow.

### Evaluation Invariants

Every Evaluation attempt is represented by an Evaluation Run.

The Evaluation Run shall reference the same exact evaluation
Dataset Version that was pinned by its Workflow.

A successful Evaluation Run produces exactly one official
Evaluation Result in P0.

A failed Evaluation Run produces no official Evaluation Result.

Every Quality Gate Result shall be traceable to its Evaluation
Result and exact Quality Gate Policy version.

Quality Gate technical failure shall create no Quality Gate
Result.

### Human Review Invariants

Quality Gate PASS does not equal model approval.

A Review Task shall only be created from a PASS Quality Gate
Result.

Workflow enters `WAITING_FOR_REVIEW` only after a PENDING Review
Task has been successfully created.

A Model Version shall not reach APPROVED without an explicit
persisted Human Review decision.

A failed Review Decision write shall leave the Workflow
`WAITING_FOR_REVIEW` and the Review Task PENDING.

### Plugin Invariants

A Domain Plugin shall satisfy the Domain Contract before it is
made available to lifecycle workflows.

A Domain Plugin shall not bypass Core lifecycle rules by directly
manipulating Core persistence or workflow state.

An exact Plugin Registration version is pinned for the Workflow
and shall not be silently replaced during execution.

## 19. Extensibility Strategy

The framework shall support domain extension through Domain
Plugins.

Adding a new domain should primarily require:

- implementing the required Domain Contracts;
- providing domain-specific preprocessing or validation;
- providing domain-specific training capability;
- providing domain-specific evaluation capability;
- providing applicable Quality Gate policy or configuration;
- registering the plugin through Plugin Management.

Adding the domain should not require rewriting the generic
Workflow lifecycle.

The project will validate this property through at least one
additional plugin or domain scenario beyond the primary domain.

The extensibility evaluation shall focus on whether the new
domain can be integrated through the established contracts
without invasive changes to Core modules.

---

## 20. Initial Deployment View

The initial framework is deployed as a modular monolith.

Conceptually:

+-----------------------------------------------------+
|              Framework Application                  |
|                                                     |
|  Dataset                                            |
|  Model Lifecycle                                    |
|  Workflow                                           |
|  Evaluation                                         |
|  Human Review                                       |
|  Audit / Provenance                                 |
|  Plugin Management                                  |
|                                                     |
|  Domain Contracts                                   |
|                                                     |
|  Domain Plugins                                     |
+-----------------------------------------------------+
              |
              +------ Database
              |
              +------ Object / Artifact Storage
              |
              +------ ML / CV Runtime

The exact infrastructure and technology stack will be refined
during implementation planning.

Logical module boundaries shall be preserved even when modules
share the same deployment process.

---

## 21. Persistence Principles

Persistence design shall preserve module ownership.

A shared physical database may be used by the modular monolith
during the initial implementation.

However, shared infrastructure does not imply unrestricted access
between modules.

A module should access and modify the persistence structures that
belong to its responsibility.

Cross-module behavior should be performed through explicit
module capabilities rather than arbitrary cross-module database
access.

The detailed database schema will be designed later.

---

## 22. Failure Handling Principles

Lifecycle failures shall remain observable and traceable.

A failure shall not cause an incomplete operation to be
represented as a successful lifecycle artifact.

Examples include:

- failed dataset registration shall not expose a valid Dataset
  Version;
- technical Domain Validation failure shall not create a
  successful Validation Result;
- `ValidationResult.valid = false` shall produce
  `VALIDATION_FAILED`, not technical `FAILED`;
- failed preprocessing shall not register an official Prepared
  Data Artifact;
- failed training shall not register a successful Model Version;
- failed evaluation shall not produce an official Evaluation
  Result and therefore shall not produce a Quality Gate Result;
- Quality Gate technical failure shall create no Quality Gate
  Result;
- `QualityGateResult = FAIL` shall produce `GATE_FAILED`, not
  technical `FAILED`;
- failed Review Task creation after gate PASS shall not enter
  `WAITING_FOR_REVIEW`;
- failed Review Decision persistence shall not create a valid
  Decision and shall leave the Workflow waiting for review.

Workflow failure information shall identify the lifecycle stage
where the technical failure occurred when possible.

Automatic in-Workflow retry and advanced recovery strategies are
not required as part of the initial architecture unless
introduced by a specific requirement.

Low-level idempotent transport retry may be implemented later
provided that it does not create duplicate official lifecycle
executions or outputs.

## 23. Authorization Boundary

The initial framework uses role-based authorization.

The minimum roles are:

- ML_ENGINEER
- REVIEWER
- ADMIN

Protected operations shall validate that the requesting user
holds the required role.

Authorization is a framework-level concern that applies to
module operations.

The MVP does not require each role to belong to a different
physical user.

The architecture does not currently enforce
segregation-of-duties between the ML Engineer and Reviewer
roles.

Such governance policies may be introduced later if required by
a domain.

---

## 24. Architectural Constraints

The initial architecture shall avoid adding complexity that is
not required to demonstrate the core P0 objectives.

The following are not required by the initial architecture:

- distributed microservices;
- Kubernetes;
- message queues;
- Multi-Agent architecture;
- MCP-based architecture;
- Active Learning;
- Domain Adaptation;
- uncertainty-based sample selection;
- automatic annotation-budget optimization;
- production-scale cloud infrastructure.

These capabilities may be considered only in later phases when
supported by concrete engineering or research requirements.

---

## 25. Future Evolution

The architecture is designed so that future capabilities may be
introduced without redefining the fundamental Core and Domain
Plugin separation.

Possible future directions include:

- additional Domain Plugins;
- advanced workflow orchestration;
- richer Human-in-the-Loop tooling;
- advanced model monitoring;
- Active Learning;
- Domain Adaptation;
- uncertainty-aware sample selection;
- distributed workers;
- extraction of selected modules into services if justified by
  operational requirements.

Future changes must preserve explicit ownership, provenance and
Core-to-Plugin contract boundaries.

---

## 26. Architecture Summary

The architecture follows the principle:

```text
Core Framework
= reusable lifecycle mechanisms

Domain Plugin
= domain-specific behavior

Workflow
= one end-to-end lifecycle attempt and orchestration state

Dataset
= dataset identity, immutable versions and data-preparation
  lifecycle metadata

Model Lifecycle
= Training Run and Model Version management

Evaluation
= Evaluation Run, Evaluation Result, versioned Quality Gate
  Policy lifecycle and gate enforcement

Human Review
= Review Task and explicit human decision management

Audit / Provenance
= lifecycle history and traceability

Plugin Management
= registration, validation and exact-version resolution of
  Domain Plugins
```

The central dependency principle is:

```text
Core Framework
→ Domain Contract
← Domain Plugin
```

rather than:

```text
Core Framework
→ concrete domain implementation
```

The central lifecycle principle is:

```text
one Workflow
= one P0 end-to-end lifecycle attempt
```

with coarse-grained Workflow states and explicit lifecycle
evidence for validation, preprocessing, training, evaluation,
Quality Gate and Human Review.

This structure is intended to make the initial framework
maintainable, testable and extensible while preserving lifecycle
traceability, reproducibility and human oversight.
