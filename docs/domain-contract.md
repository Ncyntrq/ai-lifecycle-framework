# Domain Contract Design

## 1. Purpose

This document defines the architectural contract between the Core Framework
and Domain Plugins.

The Domain Contract allows domain-specific Computer Vision behavior to be
integrated into the framework without introducing domain-specific logic into
Core modules.

The contract is designed around the following principles:

- Core Framework owns lifecycle orchestration and lifecycle persistence.
- Domain Plugins own domain-specific computation and domain policy.
- Core modules depend on explicit contracts rather than concrete plugin
  implementations.
- Plugins expose only the capabilities they actually support.
- Plugin execution must not directly manipulate Core persistence or Workflow
  state.
- Plugin identity and exact version must remain traceable throughout lifecycle
  execution.

This document defines conceptual contracts. Concrete programming-language
interfaces, classes, serialization formats, and persistence schemas will be
defined during implementation design.

---

## 2. Architectural Boundary

The Domain Contract is the stable boundary between the Core Framework and
domain-specific implementations.

Conceptually:

```text
Core Framework
    |
    | Domain Contract
    v
Domain Plugin
```

Core Framework modules must not depend directly on concrete domain
implementations such as:

```text
MedicalXRayPlugin
UAVDetectionPlugin
MedicalSegmentationPlugin
```

Instead, Core interacts with plugins through explicit capability contracts.

For example:

```text
Workflow
    |
    v
Plugin Registry
    |
    v
TrainingCapability
    |
    v
Concrete Domain Plugin
```

The Core therefore reasons about required capabilities rather than concrete
domain types.

Incorrect:

```text
if domain == "medical":
    use MedicalPlugin
else if domain == "uav":
    use UAVPlugin
```

Preferred:

```text
resolve plugin
verify required capability
invoke capability through Domain Contract
```

---

## 3. Core and Plugin Responsibilities

### 3.1 Core Framework Responsibilities

The Core Framework is responsible for:

- lifecycle orchestration;
- workflow state and controlled state transitions;
- Dataset and Dataset Version lifecycle records;
- Training Run lifecycle records;
- Model Version registration;
- Evaluation Result persistence;
- Quality Gate execution and enforcement;
- Human Review lifecycle;
- Audit and provenance recording;
- plugin registration, validation, and resolution;
- authorization of protected framework operations.

Core owns lifecycle mechanisms.

---

### 3.2 Domain Plugin Responsibilities

A Domain Plugin is responsible only for domain-specific capabilities that it
declares and implements.

Depending on the plugin, these may include:

- domain-specific validation;
- domain-specific preprocessing;
- model training;
- model evaluation;
- domain-specific evaluation metrics;
- Quality Gate policy provision.

Plugins own domain-specific computation and domain policy.

A plugin must not:

- directly modify Core persistence;
- directly modify Dataset Version records;
- create Model Version records;
- create Evaluation Result records directly in Core storage;
- create Human Review decisions;
- directly transition Workflow state;
- bypass Quality Gate enforcement;
- assume access to another Core module's internal persistence model.

The architectural rule is:

> Domain owns policy and domain computation; Core owns lifecycle mechanism,
> persistence, orchestration, and enforcement.

---

## 4. Capability-Oriented Plugin Model

The Domain Contract uses a capability-oriented design rather than one
monolithic plugin interface.

A plugin exposes only the capabilities that it actually supports.

Conceptually:

```text
DomainPlugin
|
+-- PluginMetadata
|
+-- TrainingCapability              [optional]
+-- EvaluationCapability            [optional]
+-- PreprocessingCapability         [optional]
+-- ValidationCapability            [optional]
+-- QualityGatePolicyProvider       [optional]
```

This avoids requiring every plugin to implement operations that are irrelevant
to that plugin.

For example:

```text
MedicalPlugin
+-- TRAINING
+-- EVALUATION
+-- PREPROCESSING
+-- VALIDATION
+-- QUALITY_GATE_POLICY

EvaluationOnlyPlugin
+-- EVALUATION
+-- VALIDATION
+-- QUALITY_GATE_POLICY
```

A plugin that does not support training must not be required to provide a
dummy `train()` operation.

Capability declaration and capability implementation must remain consistent.

If a plugin declares:

```text
TRAINING
```

then Plugin Management must be able to verify that the plugin actually
provides the corresponding Training Capability contract.

A capability declaration alone is not sufficient.

---

## 5. Plugin Identity and Metadata

Every Domain Plugin must have stable identity metadata.

Minimum conceptual metadata:

```text
PluginMetadata
+-- plugin_id
+-- name
+-- version
+-- domain_type
+-- capabilities
```

### 5.1 plugin_id

`plugin_id` identifies the logical plugin.

Example:

```text
medical-xray
```

The identifier should remain stable across versions of the same logical
plugin.

---

### 5.2 name

`name` is a human-readable plugin name.

Example:

```text
Medical X-Ray Plugin
```

---

### 5.3 version

`version` identifies the exact plugin implementation version.

Example:

```text
1.0.0
```

A new plugin version must not change the historical identity of a previously
used plugin version.

For example:

```text
medical-xray:1.0.0
medical-xray:1.1.0
```

are distinct executable plugin versions even though they belong to the same
logical plugin.

---

### 5.4 domain_type

`domain_type` provides a high-level domain classification.

Examples:

```text
medical
uav
```

`domain_type` must not be used as a replacement for capability discovery.

Two plugins belonging to the same domain may expose different capabilities.

---

### 5.5 capabilities

`capabilities` declares which Domain Contract capabilities the plugin intends
to provide.

Example:

```text
[
    TRAINING,
    EVALUATION,
    PREPROCESSING,
    VALIDATION,
    QUALITY_GATE_POLICY
]
```

Plugin Management must validate that declared capabilities correspond to
actual compatible implementations.

---

## 6. Plugin Version Traceability

Every lifecycle execution that depends on a Domain Plugin must be traceable
to the exact plugin version used.

At minimum, provenance must be able to resolve:

```text
plugin_id
plugin_version
```

For example:

```text
Training Run #15
+-- plugin_id      = medical-xray
+-- plugin_version = 1.0.0
```

Registering:

```text
medical-xray:1.1.0
```

later must not cause historical executions performed with:

```text
medical-xray:1.0.0
```

to appear as if they used the newer version.

The exact persistence representation is intentionally not fixed by this
document.

For example, implementation may store the values directly or reference a
stable Plugin Registration record.

What matters architecturally is that the exact plugin identity and version are
recoverable for provenance and reproducibility.

---

## 7. Training Capability

The Training Capability performs domain-specific model training.

Conceptually:

```text
TrainingCapability

train(TrainingInput)
    -> TrainingOutput
```

### 7.1 Training Input

Conceptual input:

```text
TrainingInput
+-- dataset_ref / prepared_data_ref
+-- training_config
+-- run_context
+-- domain_parameters
```

#### dataset_ref / prepared_data_ref

A stable Core-provided reference to the input data required for training.

The reference may represent, for example:

- dataset manifest URI;
- object storage URI;
- local execution workspace path;
- prepared dataset artifact reference.

The plugin must not query Core Dataset persistence directly to discover the
dataset.

---

#### training_config

Contains configuration required to execute training.

The concrete schema will be defined during implementation design.

---

#### run_context

Contains lifecycle execution context supplied by Core.

The context may include identifiers or trace information required to associate
plugin execution with the current lifecycle operation.

It must not expose mutable Core persistence objects to the plugin.

---

#### domain_parameters

Contains controlled domain-specific extension parameters that cannot be
reasonably standardized by Core.

Core lifecycle fields should remain explicitly structured.

Domain-specific extension fields may use a controlled extensible structure.

The Domain Contract must not reduce all lifecycle inputs to an unrestricted
generic map.

---

### 7.2 Training Output

Conceptual output:

```text
TrainingOutput
+-- produced_model_artifact
+-- training_summary
+-- training_metrics
+-- output_metadata
```

#### produced_model_artifact

A reference or descriptor for the model artifact produced by training.

The artifact itself is not a Model Version.

Core Model Lifecycle remains responsible for registering the successful
artifact as a Model Version.

---

#### training_summary

Provides structured or human-readable information describing the training
execution.

---

#### training_metrics

Contains metrics produced during training where appropriate.

These metrics are not automatically equivalent to formal model evaluation
results.

Formal lifecycle evaluation remains the responsibility of the Evaluation
stage.

---

#### output_metadata

Contains additional structured output metadata required for traceability or
downstream lifecycle operations.

---

### 7.3 Training Restrictions

Training Capability must not:

- create a Core Model Version directly;
- modify Dataset Version state;
- modify Workflow state;
- write directly into Core lifecycle persistence;
- approve or reject a trained model.

A successful Training Output is returned to Core.

Core then decides how that output affects the lifecycle.

---

## 8. Evaluation Capability

The Evaluation Capability performs domain-specific model evaluation and
computes domain-specific metrics.

Conceptually:

```text
EvaluationCapability

evaluate(EvaluationInput)
    -> EvaluationOutput
```

### 8.1 Evaluation Input

Conceptual input:

```text
EvaluationInput
+-- model_ref
+-- evaluation_data_ref
+-- evaluation_config
+-- evaluation_context
```

#### model_ref

A stable reference or descriptor supplied by Core for the model artifact that
must be evaluated.

The plugin must not query Model Lifecycle persistence directly to locate the
model.

---

#### evaluation_data_ref

A Core-provided reference to the evaluation data.

The plugin must not query Dataset module persistence directly to discover the
evaluation dataset.

---

#### evaluation_config

Contains configuration controlling the evaluation process.

---

#### evaluation_context

Contains lifecycle context required for traceability or execution.

It must not provide the plugin with direct mutable access to Core lifecycle
state.

---

### 8.2 Evaluation Output

Conceptual output:

```text
EvaluationOutput
+-- metrics
+-- summary
+-- artifacts
+-- output_metadata
```

#### metrics

Contains domain-specific evaluation metrics.

For example, a medical segmentation plugin might produce:

```text
Dice
Sensitivity
Specificity
```

The generic Core does not need to understand the domain semantics of each
metric.

---

#### summary

Contains a structured or human-readable summary of evaluation.

---

#### artifacts

May contain references to evaluation artifacts such as reports,
visualizations, or other generated evidence.

The exact artifact types are domain-specific.

---

#### output_metadata

Contains additional metadata required for downstream processing or
traceability.

---

### 8.3 Evaluation Restrictions

The Evaluation Capability computes evaluation outputs.

It must not independently determine the lifecycle Quality Gate result.

In particular:

```text
EvaluationCapability
    -> metrics

Quality Gate Core
    -> PASS / FAIL
```

This separation ensures that evaluation computation and lifecycle enforcement
remain distinct responsibilities.

---

## 9. Quality Gate Policy

Quality Gate policy is domain-specific, but Quality Gate execution and
enforcement belong to Core.

The selected design is declarative rather than plugin-executed PASS/FAIL
logic.

Conceptually:

```text
QualityGatePolicy
+-- policy_id
+-- version
+-- conditions[]
+-- combination_rule
```

Example:

```text
policy_id = medical-default-gate
version   = 1.0

conditions:
- metric: Dice
  operator: GREATER_THAN_OR_EQUAL
  threshold: 0.90

- metric: Sensitivity
  operator: GREATER_THAN_OR_EQUAL
  threshold: 0.90

combination_rule = ALL
```

The plugin or domain configuration provides the policy.

Core applies the policy to an Evaluation Result.

Example:

```text
Evaluation Result
+-- Dice        = 0.91
+-- Sensitivity = 0.94

Quality Gate Policy
+-- Dice        >= 0.90
+-- Sensitivity >= 0.90

Quality Gate Core
+-- PASS
```

If:

```text
Dice        = 0.91
Sensitivity = 0.87
```

then:

```text
Quality Gate Core
+-- FAIL
```

The plugin must not return the lifecycle PASS/FAIL decision directly.

---

## 10. Quality Gate Policy Provider

A plugin may expose a Quality Gate Policy Provider capability.

Conceptually:

```text
QualityGatePolicyProvider

getPolicy(...)
    -> QualityGatePolicy
```

The exact method signature and configuration source are intentionally deferred
to implementation design.

The architectural requirements are:

- the policy is domain-specific;
- the policy is represented as data rather than arbitrary lifecycle-changing
  executable behavior;
- Core evaluates and enforces the policy;
- the policy used for a lifecycle decision must be traceable;
- policy changes must not silently rewrite historical Quality Gate decisions.

For the initial implementation, the Quality Gate policy model should remain
simple.

Initial policy support may include:

```text
condition
+-- metric name
+-- comparison operator
+-- threshold
```

and a simple combination rule such as:

```text
ALL
```

A general-purpose rule engine or complex policy DSL is not required for the
initial project scope.

---

## 11. Validation Capability

Validation is divided into two categories:

```text
Generic validation
-> Core responsibility

Domain-specific validation
-> Domain Plugin responsibility
```

Examples of generic Core validation include:

- lifecycle reference exists;
- required generic framework metadata is present;
- required artifact reference is available;
- request structure satisfies Core contract requirements.

Examples of domain-specific validation may include:

- domain-specific input format requirements;
- annotation schema requirements;
- modality requirements;
- domain-specific metadata constraints.

Conceptually:

```text
ValidationCapability

validate(ValidationInput)
    -> ValidationOutput
```

### 11.1 Validation Input

Conceptual structure:

```text
ValidationInput
+-- dataset_ref / artifact_ref
+-- metadata
+-- validation_context
```

The plugin receives explicit input supplied through the contract.

It must not query Core persistence directly to obtain internal Dataset or
Workflow state.

---

### 11.2 Validation Output

Conceptual structure:

```text
ValidationOutput
+-- valid
+-- violations[]
+-- warnings[]
+-- summary
+-- output_metadata
```

#### valid

Provides the overall validation outcome.

---

#### violations

Contains blocking validation problems.

Violations explain why the input does not satisfy domain-specific validation
requirements.

---

#### warnings

Contains non-blocking concerns that should remain visible to Core or the user.

Warnings do not necessarily make the input invalid.

---

#### summary

Provides a concise representation of the validation result.

---

#### output_metadata

Contains additional structured information useful for traceability or
downstream processing.

---

### 11.3 Validation Behavior

Validation should report sufficient context instead of returning only a
Boolean result.

For example:

```text
valid = false

violations:
- unsupported input format
- annotation missing required domain field

warnings:
- image resolution below recommended value

summary:
- 2 blocking violations
- 1 warning
```

Validation detects and describes problems.

It must not silently repair domain data.

Any transformation or repair that changes data must be performed explicitly
through a preprocessing or other lifecycle operation so that the change can
remain traceable.

---

## 12. Preprocessing Capability

Preprocessing performs explicit domain-specific transformations on input data.

Conceptually:

```text
PreprocessingCapability

preprocess(PreprocessingInput)
    -> PreprocessingOutput
```

### 12.1 Preprocessing Input

Conceptual structure:

```text
PreprocessingInput
+-- source_data_ref
+-- preprocessing_config
+-- execution_context
```

#### source_data_ref

A stable reference to the source data supplied by Core.

---

#### preprocessing_config

Contains the configuration describing the transformation to perform.

---

#### execution_context

Contains lifecycle execution context required for traceability.

---

### 12.2 Preprocessing Output

Conceptual structure:

```text
PreprocessingOutput
+-- prepared_data_ref
+-- preprocessing_summary
+-- applied_config
+-- output_metadata
```

#### prepared_data_ref

References the prepared data artifact produced by preprocessing.

The prepared artifact must remain traceable to its source Dataset Version.

---

#### preprocessing_summary

Describes the preprocessing operation and its outcome.

---

#### applied_config

Records or references the effective preprocessing configuration used by the
operation.

---

#### output_metadata

Contains additional information required for traceability or downstream
execution.

---

### 12.3 Preprocessing Provenance

Preprocessed data must not exist only as an opaque temporary plugin artifact
when it participates in a lifecycle execution.

Core must retain sufficient provenance to reconstruct a relationship such as:

```text
Dataset Version
    |
    v
Preprocessing Operation
    |
    v
Prepared Data Artifact
    |
    v
Training Run
    |
    v
Model Version
```

This ensures that two Training Runs based on the same Dataset Version but
different preprocessing configurations can be distinguished.

The initial project does not require a separate standalone Preprocessing
module.

Preprocessing may remain a domain capability invoked through Workflow, while
Core records sufficient lifecycle metadata and provenance.

---

## 13. Separation Between Validation and Preprocessing

Validation and preprocessing are separate responsibilities.

Validation answers:

```text
Does this input satisfy the required domain constraints?
```

Preprocessing answers:

```text
How should this input be transformed into a prepared form?
```

A validation operation must not silently mutate input data.

This separation preserves:

- explicit lifecycle behavior;
- reproducibility;
- auditability;
- provenance;
- easier failure diagnosis.

---

## 14. Plugin Registry Interaction

Plugin Management maintains the registry of available plugin versions.

Conceptually, a registered plugin version includes information such as:

```text
PluginRegistration
+-- plugin_id
+-- version
+-- domain_type
+-- capabilities
+-- validation_status
+-- status
```

The exact persistence schema is deferred.

When Workflow requires a plugin capability, it does not select implementation
logic using domain-specific conditional code.

Conceptually:

```text
Workflow
    |
    | requires capability
    v
Plugin Registry
    |
    +-- resolve requested plugin/version
    +-- verify plugin is registered
    +-- verify plugin is usable
    +-- verify declared capability
    +-- verify compatible capability implementation
    |
    v
Capability Contract
```

For example:

```text
Workflow requires TRAINING
    |
    v
resolve medical-xray:1.0.0
    |
    +-- registered?                  yes
    +-- usable?                      yes
    +-- declares TRAINING?           yes
    +-- TrainingCapability valid?    yes
    |
    v
invoke TrainingCapability
```

Capability incompatibility should be detected during plugin registration or
resolution whenever reasonably possible rather than being discovered only
after a workflow has already progressed to execution.

---

## 15. Lifecycle Interaction Example

A simplified lifecycle using the Domain Contract may operate as follows:

```text
Dataset Version
    |
    v
Domain Validation Capability
    |
    +-- invalid --> Workflow stops according to lifecycle rules
    |
    v
Domain Preprocessing Capability
    |
    v
Prepared Data Artifact
    |
    v
Training Capability
    |
    v
Training Output
    |
    v
Core registers Model Version
    |
    v
Evaluation Capability
    |
    v
Evaluation Output / Metrics
    |
    v
Core stores Evaluation Result
    |
    v
Core evaluates Quality Gate Policy
    |
    +-- FAIL --> no Review Task
    |
    +-- PASS
          |
          v
      Human Review
          |
          +-- APPROVE
          |
          +-- REJECT
```

Quality Gate PASS must not be interpreted as model approval.

Approval requires an explicit Human Review decision.

---

## 16. Data Exchange Principles

Core-to-plugin and plugin-to-Core communication should use explicit,
structured contracts.

The following rule applies:

> Core lifecycle fields should use explicit structured contracts;
> domain-specific extension data may use a controlled extensible section.

The design should avoid using unrestricted structures such as:

```text
Map<String, Object>
```

for all contract data because doing so would weaken:

- type safety;
- contract validation;
- documentation;
- compatibility checks;
- maintainability.

Flexible structures may still be used for clearly isolated domain-specific
extension fields where a fixed generic Core schema would be inappropriate.

---

## 17. Persistence Boundary

Domain Plugins must not depend directly on Core database tables or internal
repositories.

For example, a plugin should not execute behavior equivalent to:

```text
SELECT * FROM dataset_versions ...
```

or:

```text
modelVersionRepository.save(...)
```

Instead:

```text
Core
    |
    | structured input + stable references
    v
Plugin
    |
    | structured output + artifact references
    v
Core
```

Core remains responsible for converting successful plugin outputs into
lifecycle entities.

This preserves module ownership and makes plugin implementations independent
from Core persistence details.

---

## 18. Workflow Boundary

Workflow owns orchestration.

Plugins perform requested domain operations but must not decide lifecycle
transitions.

For example:

```text
Validation Plugin
    -> ValidationOutput(valid = false)
```

does not itself transition the workflow.

Instead:

```text
Validation Plugin
    |
    v
ValidationOutput
    |
    v
Workflow
    |
    v
apply lifecycle transition
```

The same rule applies to:

- training success or failure;
- evaluation completion;
- Quality Gate processing;
- preprocessing completion.

---

## 19. Quality Gate Boundary

Evaluation and Quality Gate are intentionally separated.

```text
Domain Evaluation
    |
    v
Evaluation Metrics
    |
    v
Core Evaluation Result
    |
    v
Quality Gate Core
    |
    +-- PASS
    |
    +-- FAIL
```

The Domain Plugin may define or provide the relevant policy.

Core owns policy execution and enforcement.

This prevents domain plugins from directly controlling lifecycle approval
behavior.

---

## 20. Historical Integrity

Lifecycle records must preserve the information needed to understand how an
artifact or decision was produced.

Where relevant, provenance should be able to identify:

- Dataset Version;
- preprocessing operation/configuration;
- prepared data artifact;
- Training Run;
- exact plugin identity and version;
- Model Version;
- Evaluation Result;
- Quality Gate policy/version;
- Quality Gate result;
- Review Task;
- Review Decision.

Historical records must not silently change because:

- a new plugin version is registered;
- a Quality Gate policy is updated;
- the current domain configuration changes;
- a newer Model Version exists.

---

## 21. Initial Contract Scope

The initial Domain Contract is intentionally limited.

Included:

```text
Plugin Metadata
Plugin Version Traceability
Training Capability
Evaluation Capability
Validation Capability
Preprocessing Capability
Quality Gate Policy Provider
Capability-Based Plugin Resolution
```

Not required in the initial scope:

```text
Active Learning Capability
Domain Adaptation Capability
Uncertainty Sampling Capability
Multi-Agent orchestration
MCP integration
distributed plugin execution
general-purpose rule engine
complex policy DSL
production-scale plugin marketplace
process-level plugin sandboxing
```

These may be introduced later only if justified by future requirements or
research objectives.

---

## 22. Architectural Invariants

The Domain Contract must preserve the following invariants.

### DC-01 — Core Does Not Depend on Concrete Domain Plugins

Core depends on Domain Contract abstractions rather than concrete domain
implementations.

---

### DC-02 — Capability-Oriented Contracts

Plugins expose only the capabilities they support.

A monolithic interface requiring every plugin to implement every domain
operation is not used.

---

### DC-03 — Declared Capabilities Must Be Validated

A capability listed in plugin metadata must correspond to a compatible
implementation of the associated Domain Contract.

---

### DC-04 — No Direct Core Persistence Manipulation

Plugins must not directly manipulate Core lifecycle persistence.

---

### DC-05 — Workflow Owns Lifecycle Transitions

Plugins return operation results.

Workflow determines and performs lifecycle transitions according to framework
rules.

---

### DC-06 — Core Registers Lifecycle Entities

Domain execution output is not itself a Core lifecycle entity.

For example:

```text
TrainingOutput != ModelVersion
EvaluationOutput != EvaluationResult persistence record
```

Core creates or registers lifecycle entities based on successful operation
results.

---

### DC-07 — Domain Owns Policy, Core Owns Enforcement

Domain-specific policy may be supplied by a plugin or domain configuration.

Core evaluates and enforces the policy.

---

### DC-08 — Quality Gate PASS Does Not Mean Approval

A PASS result allows the lifecycle to proceed to Human Review.

It does not automatically approve the model.

---

### DC-09 — Validation Does Not Silently Mutate Data

Validation reports validity, violations, and warnings.

Data transformation must occur through an explicit lifecycle operation.

---

### DC-10 — Preprocessing Remains Traceable

Prepared data used by downstream lifecycle operations must be traceable to
its source Dataset Version and effective preprocessing operation/configuration.

---

### DC-11 — Exact Plugin Version Is Traceable

Every lifecycle operation that depends on plugin behavior must be traceable
to the exact plugin identity and version used.

---

### DC-12 — Historical Decisions Are Stable

Registering a new plugin version or changing current configuration must not
rewrite the historical meaning of previous lifecycle executions or decisions.

---

## 23. Deferred Design Decisions

The following decisions are intentionally deferred until implementation or
detailed design:

- programming language interface syntax;
- exact class hierarchy;
- dependency injection mechanism;
- plugin loading mechanism;
- plugin packaging format;
- serialization format;
- exact artifact reference representation;
- exact Plugin Registry persistence schema;
- exact Quality Gate policy persistence schema;
- compatibility/version negotiation rules;
- concrete exception and error taxonomy;
- synchronous versus asynchronous capability invocation where applicable.

Deferring these decisions prevents the architecture document from coupling the
framework prematurely to implementation details.

---

## 24. Summary

The Domain Contract separates reusable lifecycle infrastructure from
domain-specific Computer Vision behavior.

The resulting architecture follows this model:

```text
Core Framework
    |
    +-- owns lifecycle
    +-- owns orchestration
    +-- owns persistence
    +-- owns Quality Gate enforcement
    +-- owns Human Review lifecycle
    +-- owns provenance
    |
    v
Domain Contract
    |
    +-- explicit structured inputs
    +-- explicit structured outputs
    +-- capability-oriented interfaces
    |
    v
Domain Plugin
    |
    +-- domain validation
    +-- domain preprocessing
    +-- training
    +-- evaluation metrics
    +-- domain Quality Gate policy
```

The central rule remains:

> Domain owns domain-specific computation and policy.
> Core owns lifecycle mechanism, persistence, orchestration, and enforcement.
