# Implementation Plan

## 1. Purpose

This document defines the concrete P0 implementation plan for the Domain-Extensible AI Lifecycle Management Framework.

It converts the accepted architecture and module-interface design into concrete choices for technology stack, repository structure, persistence, transactions, artifact storage, plugin loading, workflow execution, testing, development commands, and implementation order.

It does not replace the existing design documents. Lifecycle semantics, module ownership, provenance, and state invariants remain defined by:

```text
project-charter.md
scope.md
requirements.md
use-cases.md
architecture.md
domain-contract.md
plugin-registry.md
lifecycle-data-model.md
workflow-state-model.md
module-interface-design.md
```

The implementation question answered here is:

> Given the accepted design, how will P0 be built concretely?

---

# Part I — Locked P0 Stack

## 2. Technology Choices

P0 uses:

```text
Language                 Python 3.12
API                      FastAPI
Boundary validation      Pydantic v2
ORM                      SQLAlchemy 2.x
Database                 PostgreSQL
Migration                Alembic
Dependency manager       uv + pyproject.toml
Testing                  pytest + pytest-cov
Lint / format            Ruff
Static typing            mypy
Local infrastructure     Docker Compose
Artifact storage         LocalArtifactStore
Artifact integrity       SHA-256
Plugin runtime           in-process Python
Plugin loading           controlled LocalPythonPluginLoader
Workflow execution       in-process WorkflowOrchestrator
Primary execution entry  CLI + thin API
Concurrency control      PostgreSQL transaction + row locks/guards
```

Python is selected because the Domain Plugin boundary naturally connects to ML/CV tooling such as PyTorch, OpenCV, NumPy, torchvision, and scikit-learn. This avoids introducing a Java-to-Python IPC layer during P0.

FastAPI is a thin delivery layer. It must not contain lifecycle orchestration, Quality Gate logic, direct repository access, or direct concrete-plugin invocation.

P0 explicitly does **not** require:

```text
microservices
Celery
RabbitMQ
Kafka
Redis as workflow infrastructure
Kubernetes
distributed workers
production cloud deployment
```

---

# Part II — Repository Structure

## 3. Target Layout

```text
ai-lifecycle-framework/
├── src/
│   ├── ai_lifecycle/
│   │   ├── common/
│   │   ├── dataset/
│   │   ├── model_lifecycle/
│   │   ├── workflow/
│   │   ├── evaluation/
│   │   ├── human_review/
│   │   ├── audit_provenance/
│   │   ├── plugin_management/
│   │   ├── domain_contract/
│   │   ├── infrastructure/
│   │   ├── api/
│   │   └── cli/
│   └── ai_lifecycle_plugins/
│       ├── primary_demo/
│       └── secondary_demo/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── architecture/
│   └── e2e/
├── migrations/
├── docs/
├── scripts/
├── var/
│   └── artifacts/
├── docker-compose.yml
├── alembic.ini
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

`ai_lifecycle` is the reusable Core Framework.

`ai_lifecycle_plugins` contains concrete domain implementations used for extensibility validation.

Core must not import concrete plugin modules. Concrete plugins may import `ai_lifecycle.domain_contract` but must not import Core repositories or persistence internals.

## 4. Per-Module Shape

A module may initially use a compact shape:

```text
module/
├── models.py
├── schemas.py
├── repository.py
├── service.py
└── errors.py
```

P0 does not require heavy layering for its own sake. The important constraint is module ownership and controlled dependencies.

`ai_lifecycle/common/` contains only genuinely shared framework primitives such as IDs, common errors, time helpers, and Unit-of-Work abstractions. It must not become a dumping ground.

---

# Part III — Persistence Plan

## 5. Database and ORM

Use PostgreSQL with SQLAlchemy 2.x Declarative mappings and explicit Sessions.

Use Alembic for every schema change.

`pyproject.toml` is the dependency source of truth.

## 6. Primary Keys and Time

P0 uses:

```text
uuid.UUID / PostgreSQL UUID
```

UUID v4 is sufficient.

Persist timestamps as timezone-aware PostgreSQL `TIMESTAMPTZ`, using UTC in application code.

## 7. JSONB Usage

PostgreSQL JSONB may store:

- lifecycle metadata;
- configuration snapshots;
- evaluation metrics;
- evaluated Quality Gate conditions;
- audit details;
- controlled domain extension metadata.

JSONB must not hide Core identity fields.

These remain explicit columns/relationships:

```text
workflow.source_dataset_version_id
workflow.evaluation_dataset_version_id
workflow.plugin_registration_id
workflow.quality_gate_policy_id
```

## 8. Important Uniqueness Constraints

Recommended uniqueness constraints include:

```text
UNIQUE(dataset_id, version)
UNIQUE(plugin_id, version)
UNIQUE(policy_key, version)
UNIQUE(validation_result.workflow_id)
UNIQUE(preprocessing_operation.workflow_id)
UNIQUE(training_run.workflow_id)
UNIQUE(evaluation_run.workflow_id)
UNIQUE(prepared_data_artifact.preprocessing_operation_id)
UNIQUE(model_version.training_run_id)
UNIQUE(evaluation_result.evaluation_run_id)
UNIQUE(review_task.quality_gate_result_id)
UNIQUE(review_decision.review_task_id)
```

These database constraints complement application-level guards.

## 9. Provenance and Foreign Keys

Persist direct lifecycle relationships defined by the conceptual data model.

Do not duplicate provenance fields only for convenience.

For example:

```text
ModelVersion
→ training_run_id
```

but do not automatically add:

```text
ModelVersion.dataset_version_id
```

because the dataset is derivable through TrainingRun.

P0 avoids physical deletion of lifecycle evidence after it participates in provenance. Prefer immutable historical records or explicit statuses such as `DISABLED`.

---

# Part IV — Transaction and Concurrency Strategy

## 10. Unit of Work

Use a command/request-scoped SQLAlchemy Session as the local Unit of Work.

Conceptually:

```text
begin transaction
→ invoke module services
→ commit
```

or:

```text
begin transaction
→ failure
→ rollback
```

Repositories are internal to their owning module. A shared Session does not authorize cross-module direct repository access.

## 11. Long-Running Plugin Calls

Do not keep a normal database transaction open during:

```text
ValidationCapability.validate(...)
PreprocessingCapability.preprocess(...)
TrainingCapability.train(...)
EvaluationCapability.evaluate(...)
```

Use short transactions before and after plugin computation:

```text
short transaction:
    create operation / mark RUNNING
commit

invoke plugin outside DB transaction

short transaction:
    persist result / final operation state
commit
```

## 12. Workflow Transition Guarding

For critical Workflow transitions, use:

```text
transaction
+
SELECT ... FOR UPDATE
+
expected-state validation
```

The transition service:

1. locks the Workflow row;
2. verifies the current state;
3. verifies required evidence;
4. performs the allowed transition;
5. commits.

## 13. Critical Atomic Boundaries

These should commit atomically where applicable:

### Preprocessing completion

```text
PreparedDataArtifact insert
+
PreprocessingOperation → SUCCEEDED
```

### Evaluation completion

```text
EvaluationResult insert
+
EvaluationRun → SUCCEEDED
```

### Validation rejection

```text
ValidationResult(valid=false) insert
+
Workflow → VALIDATION_FAILED
```

### Gate FAIL

```text
QualityGateResult(FAIL) insert
+
Workflow → GATE_FAILED
```

### Review readiness

```text
ReviewTask(PENDING) insert
+
Workflow → WAITING_FOR_REVIEW
```

### Human review completion

```text
ReviewDecision insert
+
ReviewTask → COMPLETED
+
Workflow → APPROVED / REJECTED
```

If the Human Review transaction fails:

```text
no ReviewDecision committed
ReviewTask remains PENDING
Workflow remains WAITING_FOR_REVIEW
```

The reviewer may retry.

---

# Part V — Artifact Storage

## 14. ArtifactStore Interface

Core depends on an abstraction:

```text
ArtifactStore
```

Conceptual API:

```text
put(source, logical_key)
    -> ArtifactDescriptor

get(artifact_ref)
    -> readable/materialized resource

exists(artifact_ref)
    -> bool

verify(artifact_ref, expected_hash)
    -> bool
```

## 15. LocalArtifactStore

P0 uses:

```text
LocalArtifactStore
```

Root:

```text
var/artifacts/
```

Suggested areas:

```text
var/artifacts/
├── datasets/
├── prepared/
├── models/
├── evaluations/
└── plugins/
```

Runtime artifact files are ignored by Git.

Prefer logical references such as:

```text
local://models/<key>/model.pt
```

rather than machine-specific absolute paths.

P0 uses SHA-256 for artifact integrity where the lifecycle model requires a hash.

---

# Part VI — Domain Plugin Runtime

## 16. In-Process Plugin Model

P0 executes Domain Plugins in-process through typed Python interfaces.

Use `typing.Protocol` or equivalent typed interfaces for:

```text
ValidationCapability
PreprocessingCapability
TrainingCapability
EvaluationCapability
QualityGatePolicyProvider
```

Conceptual example:

```python
class TrainingCapability(Protocol):
    def train(self, input: TrainingInput) -> TrainingOutput:
        ...
```

Every plugin exposes stable metadata:

```text
plugin_id
name
version
domain_type
capabilities
```

Declared capabilities must match actual implementations.

## 17. LocalPythonPluginLoader

P0 implements a controlled loader:

```text
LocalPythonPluginLoader
```

A registered plugin artifact identifies a local Python implementation through a controlled module/class reference or local package descriptor.

Conceptual reference:

```text
python://ai_lifecycle_plugins.primary_demo:plugin
```

The loader must:

1. resolve only allowed local plugin namespaces/locations;
2. load the registered implementation;
3. verify metadata identity;
4. verify declared capabilities;
5. verify Domain Contract compatibility;
6. expose the requested capability through PluginResolver.

Do not use unrestricted user-provided `eval()`.

## 18. Plugin Artifact Integrity

Plugin registration preserves:

```text
artifact_ref
artifact_hash
```

P0 may hash the registered local plugin package through deterministic sorted file traversal with SHA-256.

Generated caches such as `__pycache__` and `*.pyc` must not affect the hash.

## 19. Exact Resolution

PluginResolver receives:

```text
exact PluginRegistration
+
required capability
```

and verifies:

```text
registration exists
validation acceptable
status ACTIVE
capability declared
compatible implementation exists
artifact integrity acceptable
```

No fallback to a newer/latest version is allowed.

Plugin status is rechecked before each new capability begins.

If a plugin is disabled after Workflow creation but before a later capability starts:

```text
capability does not start
→ technical Workflow failure
```

P0 does not forcibly terminate a capability that had already started before the disable action.

---

# Part VII — Workflow Execution

## 20. WorkflowOrchestrator

P0 uses an in-process:

```text
WorkflowOrchestrator
```

No distributed worker infrastructure is introduced.

The orchestrator calls module interfaces according to the accepted Workflow state model.

## 21. Execution Entry

Preferred first execution entry:

```powershell
uv run python -m ai_lifecycle.cli run-workflow <workflow-id>
```

FastAPI handles lifecycle creation, queries, review operations, and other thin API concerns.

A blocking development/demo API endpoint may be added later if useful, but long model training should not depend exclusively on one HTTP request.

"In-process" means one process executes stages sequentially. It does not mean one transaction spans the entire lifecycle.

## 22. Retry Semantics

There is no business-level in-Workflow retry.

A terminal Workflow remains terminal.

If another attempt is needed:

```text
create new Workflow
```

Low-level retry is allowed only when the call is safely idempotent and cannot create duplicate official lifecycle records.

## 23. Derived Current Stage

Do not persist detailed Workflow states such as:

```text
TRAINING
EVALUATING
PREPROCESSING
```

They are derived query/presentation stages while Workflow is `IN_PROGRESS`.

---

# Part VIII — Explicit Evaluation Dataset Handling

## 24. Workflow Fields

Workflow persistence explicitly stores:

```text
source_dataset_version_id
evaluation_dataset_version_id
plugin_registration_id
quality_gate_policy_id
lifecycle_config
```

Both Dataset Version IDs are required before `IN_PROGRESS`.

They may point to the same exact DatasetVersion.

## 25. EvaluationRun Consistency

Every P0 EvaluationRun must satisfy:

```text
evaluation_run.evaluation_dataset_version_id
==
workflow.evaluation_dataset_version_id
```

The Evaluation stage never silently resolves another dataset version.

## 26. Preprocessing Limitation

P0 permits at most one `PreprocessingOperation` per Workflow and that operation belongs to the source/training-data path.

Therefore, when:

```text
source_dataset_version_id
!=
evaluation_dataset_version_id
```

P0 evaluates directly against the exact evaluation DatasetVersion and does not reuse a PreparedDataArtifact produced from the source DatasetVersion.

Independent evaluation-data preprocessing is future scope.

---

# Part IX — Quality Gate

## 27. Policy Representation

P0 Quality Gate policy uses declarative conditions:

```text
metric
operator
threshold
```

Initial operators:

```text
GREATER_THAN_OR_EQUAL
GREATER_THAN
LESS_THAN_OR_EQUAL
LESS_THAN
EQUAL
```

P0 starts with:

```text
combination_rule = ALL
```

Do not add a general-purpose rule DSL.

## 28. Deterministic Evaluator

Quality Gate evaluation is a deterministic Core service:

```text
evaluate(evaluation_result.metrics, quality_gate_policy)
→ evaluated_conditions
→ PASS / FAIL
```

No Domain Plugin call determines the lifecycle PASS/FAIL result.

If a required metric is missing:

```text
technical gate failure
→ no QualityGateResult
→ Workflow FAILED
```

Do not convert missing evidence to `QualityGateResult = FAIL`.

---

# Part X — Human Review

## 29. Review API

P0 provides API operations to:

```text
list pending ReviewTasks
inspect one ReviewTask with evidence
submit APPROVE
submit REJECT
```

A rich dashboard is P1.

Only actors with `REVIEWER` may submit review decisions.

One physical user may hold multiple P0 roles.

## 30. Duplicate Protection

Use:

```text
UNIQUE(review_task_id)
```

plus transactional state checks.

Concurrent APPROVE and REJECT submissions must not both succeed.

The first valid committed decision becomes historical truth. A later conflicting submission is rejected.

---

# Part XI — API and CLI

## 31. API Resource Groups

Initial FastAPI resource groups:

```text
/datasets
/dataset-versions
/plugins
/quality-gate-policies
/workflows
/review-tasks
/provenance
```

Exact endpoint URLs can be refined during implementation.

A route follows:

```text
validate request
→ construct command/query
→ invoke application/module service
→ map result/error
→ return response
```

Routes must not manipulate repositories or Workflow state directly.

## 32. Error Mapping

Conceptual HTTP mapping:

```text
Authorization failure      → 403
Not found                  → 404
Invalid lifecycle state    → 409
Duplicate/conflict         → 409
Invalid request structure  → 422
Invariant violation        → 409
Technical internal failure → 500
```

`VALIDATION_FAILED`, `GATE_FAILED`, and `REJECTED` are lifecycle outcomes, not HTTP 500 errors.

## 33. CLI

P0 CLI supports local development and reproducible demos.

Conceptual commands:

```text
ai-lifecycle run-workflow <workflow-id>
ai-lifecycle seed-demo
ai-lifecycle verify
```

Python `argparse` is sufficient initially.

---

# Part XII — Testing Strategy

## 34. Test Pyramid

```text
many unit tests
+
focused integration tests
+
Domain Contract tests
+
architecture boundary tests
+
small number of E2E tests
```

## 35. Unit Tests

Cover pure/isolated logic such as:

- Workflow transition guards;
- Quality Gate evaluator;
- capability metadata validation;
- configuration validation;
- artifact hashing;
- error classification;
- current-stage projection.

## 36. Integration Tests

Use PostgreSQL for lifecycle-persistence behavior.

Cover:

- repositories;
- migrations;
- uniqueness constraints;
- transaction boundaries;
- row-lock/state-transition behavior;
- module persistence services.

## 37. Contract Tests

Every demo plugin uses the same Domain Contract test suite.

Verify:

```text
metadata exists
capability declarations match implementations
structured inputs/outputs satisfy contract
QualityGatePolicyProvider returns declarative policy data
```

The second plugin/domain scenario reuses the same contract tests.

## 38. Architecture Tests

At minimum verify:

```text
ai_lifecycle Core modules
must not import
ai_lifecycle_plugins concrete modules
```

and concrete plugins may import Domain Contract but not Core repositories.

A small custom AST/import test is sufficient; no extra dependency is required initially.

## 39. E2E Scenarios

Minimum suite:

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
plugin disabled before capability start → FAILED
terminal outcome → new Workflow for next attempt
```

## 40. Evaluation Dataset Tests

Test both:

```text
source_dataset_version_id == evaluation_dataset_version_id
```

and:

```text
source_dataset_version_id != evaluation_dataset_version_id
```

Verify:

```text
EvaluationRun.evaluation_dataset_version_id
==
Workflow.evaluation_dataset_version_id
```

When they differ in the P0 reference path:

```text
EvaluationRun.prepared_data_artifact_id = null
```

---

# Part XIII — Development Configuration and Commands

## 41. Environment Variables

Initial variables:

```text
DATABASE_URL
ARTIFACT_ROOT
APP_ENV
LOG_LEVEL
```

Provide `.env.example` and do not commit real credentials.

## 42. Local PostgreSQL

Docker Compose provides PostgreSQL.

The application initially runs directly in the local Python environment for a fast development loop.

## 43. Logging

Use Python standard logging initially.

Include useful identifiers such as:

```text
workflow_id
training_run_id
evaluation_run_id
plugin_registration_id
```

Application logs are not AuditEvents.

## 44. Setup

```powershell
uv sync --dev
docker compose up -d db
uv run alembic upgrade head
```

## 45. Run API

```powershell
uv run uvicorn ai_lifecycle.api.main:app --reload
```

## 46. Tests and Static Checks

```powershell
uv run pytest
uv run pytest --cov=ai_lifecycle --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

Formatting:

```powershell
uv run ruff format .
```

## 47. Migrations

```powershell
uv run alembic revision --autogenerate -m "..."
uv run alembic upgrade head
```

Generated migrations must be reviewed before commit.

---

# Part XIV — Implementation Sequence

## 48. Phase I — Project Skeleton

Create only:

```text
pyproject.toml
package skeleton
FastAPI app shell
configuration module
PostgreSQL Docker Compose
SQLAlchemy session setup
Alembic baseline
pytest setup
Ruff setup
mypy setup
.gitignore/runtime directories
```

Do not implement lifecycle entities in this checkpoint.

### Definition of Done

```text
uv sync --dev succeeds
PostgreSQL starts
Alembic connects
API imports
pytest runs
Ruff passes
mypy baseline passes
runtime artifacts are ignored
```

## 49. Phase II — Shared Persistence Infrastructure

Implement:

```text
database engine/session factory
UnitOfWork/session dependency
base SQLAlchemy metadata
UUID/time conventions
common errors
```

### Definition of Done

- integration test can commit/rollback;
- migrations work from an empty DB;
- configuration is environment-driven;
- no module accesses another module's repository directly.

## 50. Phase III — Dataset Lifecycle

Implement:

```text
Dataset
DatasetVersion
Dataset commands/queries
DatasetVersion immutability
LocalArtifactStore foundation
```

### Definition of Done

- Dataset can register;
- DatasetVersion can create;
- exact version can query;
- no implicit latest resolution;
- version uniqueness is tested.

## 51. Phase IV — Plugin Management and Domain Contract

Implement:

```text
Domain Contract typed interfaces
PluginMetadata
PluginRegistration
LocalPythonPluginLoader
PluginResolver
registration validation
capability validation
ACTIVE/DISABLED/INVALID behavior
artifact hash
```

Create a deterministic fake/test plugin before any real CV plugin.

### Definition of Done

- plugin registers;
- duplicate `(plugin_id, version)` is rejected;
- exact version resolves;
- declared-but-missing capability is rejected;
- DISABLED cannot start new capability;
- historical registration remains queryable;
- Core has no direct concrete-plugin import.

## 52. Phase V — Workflow Context and State

Implement:

```text
Workflow persistence
WorkflowState
createWorkflow
pre-execution validation
source_dataset_version_id
evaluation_dataset_version_id
plugin pinning
QualityGatePolicy pinning
guarded transitions
terminal-state protection
```

### Definition of Done

- Workflow starts `CREATED`;
- exact context is required;
- source/evaluation DatasetVersions may be equal or different;
- missing required context prevents `IN_PROGRESS`;
- terminal state cannot reopen.

## 53. Phase VI — Domain Validation and Optional Preprocessing

Implement:

```text
ValidationResult
ValidationCapability invocation
VALIDATION_FAILED semantics
PreprocessingOperation
PreparedDataArtifact
PreprocessingCapability invocation
```

### Definition of Done

- `valid=true` continues;
- `valid=false` persists evidence and ends `VALIDATION_FAILED`;
- validation technical failure creates no ValidationResult;
- preprocessing success creates exactly one official PreparedDataArtifact;
- preprocessing failure creates no official PreparedDataArtifact.

## 54. Phase VII — Training and Model Registration

Implement:

```text
TrainingRun
TrainingCapability
TrainingInput/Output adapter
ModelVersion
model artifact registration
```

### Definition of Done

- exact effective training input is used;
- failed TrainingRun produces no ModelVersion;
- successful TrainingRun may register one ModelVersion;
- duplicate ModelVersion is prevented.

## 55. Phase VIII — Evaluation and Quality Gate

Implement:

```text
EvaluationRun
EvaluationCapability
EvaluationResult
QualityGatePolicy
QualityGate evaluator
QualityGateResult
```

### Definition of Done

- EvaluationRun uses Workflow-pinned evaluation DatasetVersion;
- failed EvaluationRun creates no EvaluationResult;
- successful EvaluationRun creates exactly one EvaluationResult;
- exact policy version is used;
- PASS/FAIL is deterministic;
- missing required metric is technical gate failure;
- gate FAIL leads to `GATE_FAILED`;
- technical gate failure leads to `FAILED`.

## 56. Phase IX — Human Review

Implement:

```text
ReviewTask
ReviewDecision
pending review queries
APPROVE
REJECT
atomic review completion
```

### Definition of Done

- ReviewTask only after PASS;
- FAIL creates no ReviewTask;
- `WAITING_FOR_REVIEW` requires PENDING task;
- APPROVE leads to `APPROVED`;
- REJECT leads to `REJECTED`;
- review write failure preserves WAITING/PENDING.

## 57. Phase X — Audit and Provenance

Implement:

```text
AuditEvent
Workflow provenance query
Model provenance query
Review decision provenance query
```

### Definition of Done

The system can reconstruct:

```text
Workflow
├── Source DatasetVersion
├── Evaluation DatasetVersion
├── ValidationResult
├── PreprocessingOperation [optional]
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

No missing downstream entity is fabricated after an earlier failure.

## 58. Phase XI — Primary Real Domain Plugin

Replace the fake plugin in the main demo with the selected real Computer Vision domain plugin.

Do not turn this phase into new-model research.

### Definition of Done

- real domain data can register;
- plugin passes contract tests;
- real plugin can complete P0 lifecycle;
- Core requires no domain-specific branch.

## 59. Phase XII — Secondary Extensibility Scenario

Add a second plugin or sufficiently distinct domain scenario.

### Definition of Done

- same Domain Contract;
- no invasive Core rewrite;
- no `if domain == ...` branch;
- existing contract tests pass unchanged.

## 60. Phase XIII — Hardening and Demo

Complete:

```text
E2E scenarios
architecture tests
failure-path tests
README
demo instructions
migration verification
fresh-machine setup verification
technical report evidence
```

A clean clone must be able to install dependencies, start PostgreSQL, apply migrations, run tests, seed demo data, run the lifecycle demo, and inspect provenance using documented commands.

---

# Part XV — Fake Plugin and Demo Data

## 61. Deterministic Fake Plugin First

Before real ML/CV integration, use a deterministic fake plugin:

```text
ValidationCapability
→ configurable valid/invalid

TrainingCapability
→ tiny fake model artifact

EvaluationCapability
→ deterministic metrics
```

This isolates lifecycle correctness from GPU/model-download noise.

The fake plugin is a development/testing aid, not the final domain validation of the project.

## 62. Seed Data

Provide deterministic seed/setup support for:

```text
demo actors/roles
demo Dataset
source DatasetVersion
evaluation DatasetVersion
PluginRegistration
QualityGatePolicy
```

---

# Part XVI — CI Baseline

## 63. Initial CI Checks

Run:

```text
Ruff check
Ruff format --check
mypy
pytest unit
pytest contract
pytest architecture
```

Add PostgreSQL integration/E2E jobs when persistence infrastructure is stable.

Normal local full verification:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

---

# Part XVII — Git and Migration Discipline

## 64. Commit Scope

Prefer small coherent commits, for example:

```text
chore: initialize python project
feat: add dataset version persistence
feat: add plugin registry resolution
feat: add workflow context pinning
feat: add domain validation lifecycle
feat: add training lifecycle
feat: add evaluation and quality gate
feat: add human review lifecycle
feat: add provenance queries
```

## 65. Migration Discipline

A persistence-changing feature normally includes:

```text
model change
migration
tests
```

in the same coherent commit.

Do not commit application code that assumes a missing migration.

---

# Part XVIII — Explicit P0 Non-Goals

## 66. Not Implemented in P0

```text
microservices
distributed workers
Celery
RabbitMQ
Kafka
Redis as workflow infrastructure
Kubernetes
production cloud deployment
S3 requirement
MinIO requirement
event sourcing
full CQRS
Multi-Agent
MCP
automatic retraining
multiple TrainingRuns in one Workflow
multiple EvaluationRuns in one Workflow
independent evaluation-data preprocessing
multi-reviewer voting
review escalation
general-purpose policy DSL
dynamic internet plugin marketplace
```

---

# Part XIX — First Coding Checkpoints

## 67. Checkpoint 1 — Skeleton

Only:

```text
pyproject.toml
package skeleton
FastAPI app shell
configuration
PostgreSQL Docker Compose
SQLAlchemy session setup
Alembic initialization
pytest
Ruff
mypy
.gitignore/runtime directories
```

Verify:

```powershell
uv sync --dev
docker compose up -d db
uv run alembic upgrade head
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

Do not add lifecycle entities in this checkpoint.

## 68. Checkpoint 2 — Dataset

Implement:

```text
common persistence primitives
Dataset
DatasetVersion
first lifecycle migration
Dataset unit/integration tests
```

## 69. Checkpoint 3 — Plugin Boundary

Implement:

```text
Domain Contract interfaces
PluginRegistration
LocalPythonPluginLoader
PluginResolver
fake deterministic plugin
contract tests
architecture tests
```

## 70. Checkpoint 4 — Workflow Context

Implement exact pinning:

```text
source_dataset_version_id
evaluation_dataset_version_id
plugin_registration_id
quality_gate_policy_id
lifecycle_config
```

Verify `CREATED → IN_PROGRESS` only after all required context passes validation.

---

# Part XX — Definition of P0 Complete

## 71. Functional Completion

P0 is functionally complete when:

- Dataset and DatasetVersion lifecycle works;
- exact source and evaluation versions are pinned;
- plugin registration/resolution works;
- domain validation works;
- optional preprocessing works;
- training creates ModelVersion correctly;
- evaluation creates EvaluationResult correctly;
- Quality Gate creates PASS/FAIL correctly;
- Human Review produces APPROVED/REJECTED correctly;
- terminal states cannot reopen;
- technical failures remain distinct from business outcomes;
- provenance reconstructs lifecycle evidence.

## 72. Architectural Completion

P0 architecture is complete when:

- Core contains no concrete domain branching;
- concrete plugins remain outside Core modules;
- plugin capabilities are contract-tested;
- module persistence ownership is preserved;
- API does not bypass module interfaces;
- exact plugin/policy/dataset versions remain traceable;
- the second plugin/domain scenario does not require Core rewrite.

## 73. Verification Completion

```text
unit tests pass
integration tests pass
contract tests pass
architecture tests pass
E2E tests pass
Ruff passes
mypy passes
migration-from-empty passes
fresh demo setup passes
```

---

# Part XXI — Choices Intentionally Deferred

## 74. Still Flexible During Implementation

These can be decided during the relevant coding phase without changing architecture:

```text
exact FastAPI endpoint URLs
exact SQL table names
exact constraint names
exact Python class names
exact plugin URI syntax
exact logging format
exact primary real domain plugin
exact artifact logical-key naming convention
exact CI provider configuration
```

Any such choice must still respect the accepted lifecycle and module contracts.

---

# Part XXII — Final Principle

## 75. Implementation Rule

```text
Human decides
→ Core orchestrates and enforces lifecycle rules
→ Domain Plugin performs domain computation
→ Core persists evidence
→ tests verify invariants
→ Git records the decision and implementation
```

The P0 implementation should remain deliberately simpler than a production ML platform while being strict about the lifecycle properties that this project is intended to demonstrate.
