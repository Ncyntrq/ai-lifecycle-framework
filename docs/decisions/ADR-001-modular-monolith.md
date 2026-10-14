# ADR-001: Use a Modular Monolith for the Initial Framework

- **Status:** Accepted
- **Date:** 2026-09-22

## 1. Context

The project aims to build a domain-extensible AI lifecycle
management framework for Computer Vision applications.

The framework contains multiple logical capabilities, including:

- Dataset management
- Model lifecycle management
- Workflow orchestration
- Evaluation
- Human-in-the-Loop
- Audit and provenance
- Domain plugin management

These capabilities require clear architectural boundaries.
However, the initial SE121 project does not require independent
deployment, independent scaling, or distributed communication
between these modules.

Introducing microservices at this stage would add infrastructure
and operational complexity before there is evidence that such
complexity is required.

## 2. Decision

The initial implementation will use a **modular monolith**.

The framework will run as one deployable application while
maintaining explicit internal module boundaries.

The initial logical modules are expected to include:

- Data / Dataset
- Model Lifecycle
- Workflow
- Evaluation
- Human-in-the-Loop
- Audit / Provenance
- Plugin Management

Domain-specific implementations will remain outside the Core
modules and interact with the framework through explicit
Domain Plugin contracts.

## 3. Rationale

A modular monolith is selected because it:

1. Reduces infrastructure complexity during the initial project.
2. Allows development effort to focus on lifecycle behavior
   and architectural boundaries.
3. Makes local development, testing and debugging simpler.
4. Allows transactions and state management to remain simpler
   during the MVP stage.
5. Does not prevent modules from being extracted into separate
   services later if evidence demonstrates that this is needed.

## 4. Consequences

### Positive

- Simpler development environment.
- Simpler deployment and debugging.
- Lower operational overhead.
- Easier end-to-end testing.
- Architectural boundaries can still be enforced at module level.

### Negative

- Modules share the same deployment unit.
- Independent scaling is not available initially.
- Poorly enforced module boundaries could cause coupling inside
  the monolith.
- Future extraction into services may require refactoring.

## 5. Constraints

The modular monolith must not become an unstructured monolith.

Therefore:

- Core modules must have explicit responsibilities.
- Cross-module dependencies must be controlled.
- Domain-specific code must not be placed directly inside Core.
- Persistence access must not be scattered arbitrarily across
  modules.
- Public contracts between important modules should be explicit.
- Architecture and contract tests should be added where useful.

## 6. Alternatives Considered

### Microservices

Not selected for the initial implementation because the project
does not currently require independent deployment or scaling,
while microservices would introduce additional concerns such as
service communication, distributed failure handling, deployment
coordination and observability.

### Distributed Event-Driven Architecture

Not selected for the initial implementation because asynchronous
messaging and distributed event processing are not required to
demonstrate the core objectives of SE121.

### Unstructured Monolith

Not selected because it would make module boundaries and domain
extensibility difficult to demonstrate and maintain.

## 7. Revisit Conditions

This decision may be revisited if later evidence shows a concrete
need for:

- Independent deployment of a module
- Independent scaling
- Strong process isolation
- Long-running workloads requiring separate workers
- Asynchronous processing that cannot be handled appropriately
  within the current architecture
- Operational requirements that justify distributed services

A future migration must be based on demonstrated requirements,
not only on architectural preference.