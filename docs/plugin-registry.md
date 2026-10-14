# Plugin Registry Design

## 1. Purpose

This document defines the conceptual design of the Plugin Registry within the
AI Lifecycle Management Framework.

The Plugin Registry is responsible for maintaining the identity, version,
availability, validation state, capability declarations, and integrity
information of Domain Plugin releases.

Its purpose is to allow Workflow and other Core components to resolve an exact
plugin version safely and reproducibly without depending on concrete plugin
implementations.

The registry is part of the Core Framework.

It is not a plugin marketplace, package manager, or remote distribution
platform.

---

## 2. Scope

The initial Plugin Registry design covers:

- plugin registration;
- plugin metadata validation;
- capability validation;
- compatibility validation;
- exact plugin version resolution;
- plugin lifecycle status;
- immutable plugin release identity;
- duplicate version rejection;
- artifact reference and integrity hash;
- provenance and historical lookup;
- execution-time availability checks.

The initial design does not require:

- remote plugin marketplaces;
- dynamic internet-based plugin discovery;
- digital signatures;
- certificate chains;
- software supply-chain attestation;
- distributed registry replication;
- Kubernetes-based plugin deployment;
- automatic semantic version negotiation;
- automatic upgrade to newer plugin versions;
- forced termination of already-running plugin executions.

---

## 3. Architectural Position

Conceptually:

```text
Workflow / Core Module
        |
        | exact plugin id + version + required capability
        v
Plugin Registry
        |
        +-- validate registration
        +-- check status
        +-- verify capability
        +-- verify compatibility
        +-- verify artifact identity/integrity
        |
        v
Resolved Capability
        |
        v
Concrete Domain Plugin
```

The registry acts as the controlled resolution point between Core lifecycle
execution and concrete Domain Plugin implementations.

Core modules must not locate plugin implementations through domain-specific
conditionals such as:

```text
if domain == "medical":
    use MedicalPlugin
```

Instead, resolution is performed using explicit plugin identity, version, and
capability requirements.

---

## 4. Core Responsibilities of the Plugin Registry

The Plugin Registry is responsible for:

- recording plugin registrations;
- preserving exact plugin version identity;
- validating plugin metadata;
- validating declared capabilities;
- validating that declared capabilities have compatible implementations;
- rejecting invalid registrations;
- preventing duplicate immutable release identities from being overwritten;
- storing or referencing plugin artifacts;
- storing artifact integrity hashes;
- tracking whether a plugin version is usable for new executions;
- resolving an exact plugin version;
- verifying required capability availability before execution;
- supporting provenance and historical lookup.

The Plugin Registry does not:

- own domain-specific computation;
- execute training logic itself;
- execute evaluation logic itself;
- decide Workflow transitions;
- approve models;
- replace Human Review;
- select a newer version automatically during lifecycle execution.

---

## 5. Conceptual Plugin Registration Model

A conceptual registration may contain:

```text
PluginRegistration
+-- plugin_id
+-- version
+-- name
+-- domain_type
+-- capabilities
+-- artifact_ref
+-- artifact_hash
+-- validation_status
+-- status
+-- registered_at
+-- registered_by
```

The exact persistence schema is intentionally deferred.

The important requirement is that the registry can uniquely and historically
identify an exact plugin release.

---

## 6. Plugin Release Identity

The pair:

```text
(plugin_id, version)
```

forms the immutable logical identity of a registered plugin release.

Example:

```text
medical-xray:1.0.0
medical-xray:1.1.0
```

represent distinct plugin releases.

A registered release must not later be overwritten by a different
implementation using the same `plugin_id + version`.

If implementation behavior changes, a new plugin version must be created.

For example:

```text
medical-xray:1.0.0
medical-xray:1.0.1
```

or:

```text
medical-xray:1.1.0
```

depending on the project's versioning policy.

The Registry must reject a conflicting registration that attempts to reuse an
existing immutable release identity.

---

## 7. Registration Flow

Conceptually:

```text
Admin Registration Request
        |
        v
Metadata Validation
        |
        v
Duplicate Identity Check
        |
        v
Artifact Integrity Preparation
        |
        v
Capability Declaration Validation
        |
        v
Capability Implementation Validation
        |
        v
Contract Compatibility Validation
        |
        +-- failure --> INVALID / rejected for use
        |
        v
Successful Registration
        |
        v
ACTIVE
```

A plugin version becomes usable only after registration validation succeeds.

The registry should fail fast when detectable incompatibilities exist.

---

## 8. Metadata Validation

At registration time, the registry validates required metadata.

At minimum:

```text
plugin_id
version
name
domain_type
capabilities
artifact_ref
```

Validation may include:

- required fields are present;
- identifiers follow expected format;
- version format is valid;
- capability names are recognized;
- artifact reference is resolvable or otherwise acceptable to the configured
  runtime;
- metadata is structurally compatible with the Domain Contract.

Invalid metadata prevents the plugin version from becoming usable.

---

## 9. Capability Validation

Capability declaration is not sufficient by itself.

If a plugin declares:

```text
capabilities = [
    TRAINING,
    EVALUATION
]
```

then the registry must validate that compatible implementations exist for both
declared capabilities.

For example:

```text
Declared:
TRAINING
EVALUATION

Implemented:
EvaluationCapability
```

must fail registration validation because `TRAINING` is declared but no
compatible Training Capability implementation exists.

Conceptually:

```text
for each declared capability:
    verify corresponding contract implementation
```

This prevents the following invalid state:

```text
metadata says TRAINING exists
Workflow accepts TRAINING
runtime invocation fails because train capability is absent
```

The architectural rule is:

> A plugin version shall become resolvable only after its declared
> capabilities have been validated against compatible implementations.

---

## 10. Contract Compatibility Validation

The registry should detect contract incompatibility as early as reasonably
possible.

Examples may include:

- unsupported Domain Contract version;
- missing required operation;
- incompatible structured input type;
- incompatible structured output type;
- unsupported capability contract;
- invalid policy structure.

The exact compatibility mechanism is deferred to implementation design.

The initial project does not require automatic compatibility negotiation
between multiple contract generations.

A simple explicit compatibility check is sufficient.

---

## 11. Validation Status

Validation status and operational status are conceptually different.

Example:

```text
validation_status = VALID
status            = ACTIVE
```

or:

```text
validation_status = INVALID
status            = DISABLED
```

The exact enum model may be simplified during implementation.

The key distinction is:

- validation status describes whether the plugin registration satisfies
  registration requirements;
- operational status describes whether the validated release may currently be
  used for new executions.

---

## 12. Operational Status

For the initial project, a minimal status model may include:

```text
ACTIVE
DISABLED
INVALID
```

### 12.1 ACTIVE

An ACTIVE plugin version:

- passed required validation;
- may be resolved for new capability executions;
- remains eligible for lifecycle use.

### 12.2 DISABLED

A DISABLED plugin version:

- remains registered;
- remains visible for provenance and audit;
- must not begin new capability executions;
- must not be silently deleted from historical identity.

Disabling is not deletion.

### 12.3 INVALID

An INVALID plugin registration:

- failed registration or compatibility validation;
- must not be resolved for lifecycle execution.

The system may still preserve a registration attempt or Audit Event describing
why validation failed.

---

## 13. Historical Retention

A plugin version that has participated in lifecycle execution must remain
historically identifiable even if it is no longer allowed for new executions.

For example:

```text
medical-xray:1.0.0
status = DISABLED
```

must still be discoverable when inspecting an old Training Run that used:

```text
medical-xray:1.0.0
```

The registry therefore serves both:

- current execution resolution;
- historical plugin identity lookup.

A plugin version must not be physically removed merely because it is disabled
for future use when historical provenance depends on it.

---

## 14. Exact Version Resolution

Lifecycle execution must resolve an exact plugin version.

Required resolution input conceptually includes:

```text
plugin_id
plugin_version
required_capability
```

Example:

```text
plugin_id           = medical-xray
plugin_version      = 1.1.0
required_capability = TRAINING
```

Conceptually:

```text
resolve(
    plugin_id,
    plugin_version,
    required_capability
)
```

The Registry must not silently replace the requested version with another
version.

---

## 15. No Automatic Latest-Version Substitution

The registry must not use logic equivalent to:

```text
resolve latest ACTIVE version
```

during an already-defined lifecycle execution.

Otherwise, the same logical request may behave differently depending on when
it is run.

For example:

```text
Day 1:
latest ACTIVE = 1.0.0

Day 30:
latest ACTIVE = 1.1.0
```

If lifecycle execution only stores:

```text
plugin_id = medical-xray
```

then reproducibility becomes ambiguous.

Instead, exact version selection must occur before execution is pinned.

A user interface may provide convenience behavior such as:

```text
Use latest recommended plugin
```

but that convenience must resolve to an exact version before lifecycle
execution begins.

Example:

```text
selection step
    |
    v
medical-xray:1.1.0
    |
    v
Training Run stores exact version
```

From that point onward, the exact version is fixed.

---

## 16. Resolution Algorithm

A simplified conceptual resolution algorithm is:

```text
Input:
- plugin_id
- plugin_version
- required_capability

1. Find exact PluginRegistration
2. Verify registration exists
3. Verify validation_status is acceptable
4. Verify status is ACTIVE
5. Verify required capability is declared
6. Verify compatible implementation exists
7. Verify artifact identity/integrity information is available
8. Return resolved capability
```

If any required check fails, the capability must not begin execution.

---

## 17. Execution-Time Status Recheck

Plugin status must be checked when a new capability execution is about to
begin.

Example:

```text
10:00
Training Run created
plugin = medical-xray:1.0.0

10:02
Admin disables medical-xray:1.0.0

10:05
Workflow reaches TRAINING
```

Because the capability has not yet started, resolution must re-check status.

The result is:

```text
status = DISABLED
-> TRAINING must not start
```

This prevents a newly disabled plugin from starting additional executions.

---

## 18. Already-Running Executions

The initial project does not require forced termination of a capability
execution that has already started.

Example:

```text
10:00
TRAINING starts with medical-xray:1.0.0

10:02
Admin disables medical-xray:1.0.0
```

The already-running execution may continue to completion.

The disable action affects new capability executions beginning after the
status change.

The architectural rule is:

> A plugin version must be ACTIVE when a new capability execution begins.
> Disabling a plugin prevents new capability executions from starting but does
> not forcibly terminate capability executions that have already started.

This keeps the initial scope manageable and avoids introducing cancellation,
rollback, checkpoint cleanup, and distributed termination semantics.

---

## 19. Duplicate Version Handling

If the registry already contains:

```text
medical-xray:1.0.0
```

a second different implementation must not be registered using the same:

```text
plugin_id = medical-xray
version   = 1.0.0
```

The registry should reject the request.

Conceptually:

```text
DUPLICATE_PLUGIN_VERSION
```

or an equivalent domain error.

This protects provenance and reproducibility.

An idempotent re-registration of the exact same artifact may be considered in
future implementation design, but it is not required for P0.

---

## 20. Artifact Reference

Each registered plugin version should be associated with an artifact
reference.

Conceptually:

```text
artifact_ref
```

may point to:

- local package;
- application-managed plugin artifact;
- object storage location;
- build output;
- another controlled artifact location.

The exact representation is deferred.

The artifact reference identifies where the plugin implementation is obtained
or loaded from.

---

## 21. Artifact Integrity Hash

Each registered plugin version should also store an integrity hash for the
registered artifact.

Conceptually:

```text
artifact_hash = sha256:<value>
```

The purpose is to detect whether the artifact associated with:

```text
medical-xray:1.0.0
```

is still the same artifact that was originally registered.

The hash provides byte-level integrity verification.

It does not replace plugin versioning.

The distinction is:

```text
plugin_id + version
-> logical release identity

artifact_hash
-> integrity of the concrete registered artifact
```

The initial project does not require:

- digital signatures;
- public-key verification;
- certificates;
- supply-chain attestation.

A standard cryptographic hash such as SHA-256 is sufficient conceptually for
P0.

---

## 22. Artifact Immutability Expectation

A registered plugin artifact should be treated as immutable.

If implementation bytes change, the correct behavior is to register a new
plugin version rather than silently replace the artifact behind an existing
release identity.

Conceptually:

```text
medical-xray:1.0.0
artifact_hash = H1
```

must not silently become:

```text
medical-xray:1.0.0
artifact_hash = H2
```

because historical runs referencing `1.0.0` would become ambiguous.

---

## 23. Provenance Interaction

Lifecycle records that depend on plugin behavior must be able to resolve the
exact plugin release used.

For example:

```text
Training Run #15
    |
    v
PluginRegistration
    |
    +-- plugin_id      = medical-xray
    +-- version        = 1.0.0
    +-- artifact_hash  = ...
```

The exact database relationship is deferred.

The important architectural property is that historical executions can
identify:

- logical plugin id;
- exact plugin version;
- registered artifact identity;
- artifact integrity hash where applicable.

---

## 24. Audit Interaction

Administrative actions related to plugin registration and status changes
should produce auditable events.

Examples:

```text
PLUGIN_REGISTRATION_REQUESTED
PLUGIN_REGISTRATION_SUCCEEDED
PLUGIN_REGISTRATION_FAILED
PLUGIN_DISABLED
PLUGIN_ENABLED
```

The exact Audit Event taxonomy is deferred.

At minimum, audit information should make it possible to determine:

- who performed the administrative action;
- which plugin version was affected;
- when the action occurred;
- whether registration validation succeeded;
- why validation failed when available;
- when plugin operational status changed.

Audit history must not be replaced by current registry state.

---

## 25. Registration Failure Behavior

Registration failure must not result in a plugin version becoming usable.

Possible failure categories include:

```text
INVALID_METADATA
DUPLICATE_PLUGIN_VERSION
MISSING_CAPABILITY_IMPLEMENTATION
INCOMPATIBLE_CONTRACT
INVALID_ARTIFACT_REFERENCE
ARTIFACT_INTEGRITY_FAILURE
```

The exact error taxonomy is deferred.

The architectural requirement is that failure reasons should be explicit
enough for debugging and audit.

---

## 26. Resolution Failure Behavior

Exact resolution may fail for reasons such as:

```text
PLUGIN_NOT_FOUND
PLUGIN_VERSION_NOT_FOUND
PLUGIN_NOT_ACTIVE
CAPABILITY_NOT_DECLARED
CAPABILITY_IMPLEMENTATION_INVALID
ARTIFACT_UNAVAILABLE
ARTIFACT_INTEGRITY_FAILURE
```

A resolution failure must occur before the requested capability begins
execution.

Workflow may then transition according to its failure-handling rules.

The registry itself does not directly transition Workflow state.

---

## 27. Registry and Workflow Boundary

Plugin Registry answers questions such as:

```text
Does this exact plugin version exist?
Is it ACTIVE?
Does it provide TRAINING?
Is the capability compatible?
Can this capability be resolved?
```

Workflow answers questions such as:

```text
What lifecycle step should execute next?
What state should the workflow move to?
How should a failed resolution affect the run?
```

The registry must not directly change Workflow state.

---

## 28. Registry and Domain Contract Boundary

The Registry does not define domain computation.

It validates and resolves capability implementations defined by the Domain
Contract.

Conceptually:

```text
Plugin Registry
    |
    | resolve TRAINING
    v
TrainingCapability
    |
    v
Concrete Domain Plugin
```

The Registry therefore depends on Domain Contract abstractions rather than on
concrete domain implementation logic.

---

## 29. Registry and Plugin Management Boundary

Plugin Management is the Core module responsible for administrative plugin
lifecycle operations.

The Plugin Registry can be understood as the central registration and
resolution mechanism within that module.

Plugin Management may expose operations such as:

```text
register plugin
validate plugin
enable plugin
disable plugin
inspect plugin metadata
list registered versions
resolve capability
```

Exact APIs are deferred.

---

## 30. Security Boundary

In the initial modular monolith architecture, the Plugin Registry provides a
logical and architectural boundary, not process-level isolation.

A valid registration does not imply that the plugin is sandboxed in a
separate operating-system process.

P0 does not require:

- OS-level sandboxing;
- container-per-plugin isolation;
- remote execution isolation;
- capability-secure runtime enforcement.

The design should still prevent plugins from being intentionally given direct
Core persistence interfaces through the Domain Contract.

---

## 31. Initial Lifecycle Example

Example registration:

```text
Admin
    |
    v
Register medical-xray:1.0.0
    |
    v
Metadata validation
    |
    v
Duplicate identity check
    |
    v
Artifact hash calculation/verification
    |
    v
Capability validation
    |
    v
Contract compatibility validation
    |
    v
ACTIVE
```

Later:

```text
Training Run
    |
    | plugin_id      = medical-xray
    | plugin_version = 1.0.0
    | capability     = TRAINING
    v
Plugin Registry
    |
    +-- exists? yes
    +-- ACTIVE? yes
    +-- TRAINING declared? yes
    +-- implementation valid? yes
    +-- artifact acceptable? yes
    |
    v
TrainingCapability
```

Later still:

```text
Admin disables medical-xray:1.0.0
```

Then:

```text
new capability execution
-> rejected

historical provenance lookup
-> still available
```

---

## 32. Architectural Invariants

### PR-01 — Exact Release Identity

A plugin release is identified by the immutable pair:

```text
(plugin_id, version)
```

### PR-02 — No Overwrite of Registered Release

A different implementation must not replace an already registered
`plugin_id + version`.

Implementation changes require a new version.

### PR-03 — Fail Fast During Registration

Detectable metadata, capability, and compatibility errors must prevent a plugin
version from becoming usable.

### PR-04 — Declared Capabilities Must Exist

Every declared capability must correspond to a compatible implementation.

### PR-05 — Only ACTIVE Versions Start New Executions

A new capability execution may begin only when the exact plugin version is
ACTIVE.

### PR-06 — DISABLED Does Not Mean Deleted

A disabled plugin version remains available for provenance and audit.

### PR-07 — Exact Version Is Required

Lifecycle execution must use an exact plugin version.

The registry must not silently select another version.

### PR-08 — No Silent Upgrade

A newer plugin version must never automatically replace the pinned version of
an existing lifecycle execution.

### PR-09 — Status Is Rechecked Before Execution

Operational status must be checked before a new capability execution begins.

### PR-10 — Running Executions Are Not Force-Terminated in P0

Disabling a plugin version does not forcibly terminate a capability execution
that has already started.

### PR-11 — Artifact Integrity Is Traceable

A registered plugin version should be associated with an artifact reference
and integrity hash.

### PR-12 — Plugin Artifact Is Immutable

The concrete artifact behind a registered plugin release must not silently
change.

### PR-13 — Registry Does Not Own Workflow State

Plugin resolution results are returned to Workflow.

The Registry must not directly perform lifecycle state transitions.

### PR-14 — Historical Identity Must Remain Stable

New plugin versions, status changes, or current configuration changes must not
rewrite the historical identity of prior plugin-based executions.

---

## 33. Deferred Design Decisions

The following decisions are intentionally deferred:

- exact persistence schema;
- exact enum names;
- exact API signatures;
- whether registration is synchronous or staged;
- dependency injection strategy;
- plugin discovery mechanism;
- plugin package format;
- concrete artifact storage technology;
- hash calculation timing;
- hash verification frequency;
- idempotent registration behavior;
- enable/disable authorization details;
- automatic deprecation rules;
- semantic-version compatibility policy;
- contract version negotiation;
- hot-reload behavior;
- plugin unload behavior;
- process isolation;
- runtime sandboxing.

These should be decided only when implementation requirements justify them.

---

## 34. Summary

The Plugin Registry provides controlled, reproducible access to Domain Plugin
releases.

Its central responsibilities are:

```text
register
validate
identify
preserve
resolve
verify
```

The resulting model is:

```text
PluginRegistration
    |
    +-- immutable plugin_id + version
    +-- declared capabilities
    +-- validated implementations
    +-- operational status
    +-- artifact reference
    +-- artifact integrity hash
    |
    v
Exact Capability Resolution
    |
    v
Domain Contract
    |
    v
Concrete Plugin Execution
```

The central rules are:

> A plugin version becomes usable only after successful validation.

> Lifecycle execution uses an exact plugin version.

> Registered plugin releases are immutable.

> Disabled plugin versions remain historically identifiable.

> New capability executions require the plugin version to be ACTIVE.

> Artifact identity and integrity remain traceable.
