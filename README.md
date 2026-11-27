# Domain-Extensible AI Lifecycle Management Framework

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![SQLAlchemy 2.0](https://img.shields.io/badge/SQLAlchemy-2.0-red.svg)](https://www.sqlalchemy.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791.svg)](https://www.postgresql.org/)
[![Alembic](https://img.shields.io/badge/Alembic-1.14+-orange.svg)](https://alembic.sqlalchemy.org/)
[![Pydantic v2](https://img.shields.io/badge/Pydantic-v2-e92063.svg)](https://docs.pydantic.dev/)

> **Graduation Project SE121 (Đồ án 1 - Software Engineering)**
> **Topic:** Domain-Extensible AI Lifecycle Management Framework for Computer Vision & Beyond
> **Status:** Unreleased development snapshot — Core & P0 Features Complete, Defense Ready
> **Notice:** Private repository. Individual copyright ownership. `SECURITY HOLD ACTIVE` — No public distribution or external publication is authorized.

---

## 1. Project Overview

The **Domain-Extensible AI Lifecycle Management Framework** is a modular, audit-focused AI lifecycle management platform built for SE121 defense to bring rigor, immutability, auditability, and domain extensibility to artificial intelligence systems.

### The Core Problem in Machine Learning Lifecycle Management
Traditional machine learning workflows suffer from pervasive fragmentation:
- **Ad-hoc glue code:** Scripts arbitrarily interleave data download, ad-hoc transformations, model training, and unversioned file dumps.
- **Silent quality regressions:** Models are promoted to downstream use without deterministic quality gates, verifiable evaluation metrics, or mandatory human governance.
- **Lost provenance:** When a production model misbehaves, organizations frequently cannot reconstruct the exact dataset version, preprocessing parameters, training code snapshot, and human approval chain that yielded that model artifact.
- **Coupled domain logic:** Frameworks often hardcode domain-specific assumptions (e.g., assuming tabular data or specific deep learning libraries), preventing clean architectural reuse across disparate modalities.

### The Architectural Solution
This framework resolves these challenges through a strict **Modular Monolith** architecture governed by one non-negotiable lifecycle invariant:

> **"One Workflow = One End-to-End Lifecycle Attempt"**
> Every lifecycle attempt is modeled as an immutable `Workflow` entity. If validation fails, if a quality gate misses its threshold, or if a human reviewer rejects a model candidate, that workflow terminates in an explicit, immutable negative business state (`VALIDATION_FAILED`, `GATE_FAILED`, or `REJECTED`). Retries require creating a *new* workflow instance, preserving 100% of the historical audit trail and provenance graph.

---

## 2. System Architecture

The repository enforces strict architectural separation between **Core Framework Engine** and **Domain Plugins**. Core contains zero domain-specific branching, zero machine learning framework dependencies, and zero knowledge of image formats or bounding boxes. All domain-specific intelligence resides exclusively in isolated plugins communicating via typed protocols.

```
+-----------------------------------------------------------------------------------+
|                                 Presentation Layer                                 |
|          FastAPI REST API (src/ai_lifecycle/api)        Argparse CLI (src/ai_lifecycle/cli)       |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                           Workflow Orchestrator & Services                         |
|     Workflow State Machine (8 States)  *  Short Transactions (Tx1..Tx4)            |
+-----------------------------------------------------------------------------------+
       |                  |                  |                  |                  |
       v                  v                  v                  v                  v
+--------------+   +--------------+   +--------------+   +--------------+   +---------------+
|   Dataset    |   |    Plugin    |   |    Model     |   |  Evaluation  |   | Human Review  |
|  Management  |   |  Management  |   |  Lifecycle   |   | & Qual. Gate |   | & Governance  |
+--------------+   +--------------+   +--------------+   +--------------+   +---------------+
       |                  |                  |                  |                  |
       +------------------+------------------+------------------+------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                        Domain Contract Protocol Boundary                          |
|      DomainPlugin * Validation * Preprocessing * Training * Evaluation * Policy     |
+-----------------------------------------------------------------------------------+
       |                                                                   |
       v                                                                   v
+------------------------------------+             +------------------------------------+
|  Primary CV Plugin (Classification)|             | Secondary Detection Plugin (2D BBox)
|  * PGM/PNG binary image parsing    |             | * 2D bounding-box spatial parsing  |
|  * Pixel normalization & features  |             | * IoU computation & NMS algorithms |
|  * Linear classifier training      |             | * Template detector training       |
|  * Accuracy / Macro-F1 evaluation  |             | * Mean IoU & Detection-F1 gate     |
+------------------------------------+             +------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                           Infrastructure & Persistence                            |
|    SQLAlchemy 2.0 (16 Relational Tables)  *  PostgreSQL 17  *  LocalArtifactStore (SHA-256) |
+-----------------------------------------------------------------------------------+
```

### The 7 Core Lifecycle Modules
1. **`dataset`** ([src/ai_lifecycle/dataset](src/ai_lifecycle/dataset)): Registers datasets, creates immutable `DatasetVersion` records identified by SHA-256 content hashes, and persists `PreprocessingOperation` and `PreparedDataArtifact` metadata.
2. **`plugin_management`** ([src/ai_lifecycle/plugin_management](src/ai_lifecycle/plugin_management)): Handles plugin registration, exact release version pinning, runtime dynamic loading, and artifact integrity hashing (`LocalPluginArtifactHasher`).
3. **`workflow`** ([src/ai_lifecycle/workflow](src/ai_lifecycle/workflow)): 8-state coarse-grained state machine (`WorkflowOrchestrator` and 6 coordinators: `WorkflowStartCoordinator` plus 5 stage coordinators) orchestrating end-to-end execution across validation, preprocessing, training, evaluation, quality gate, and human review using short database transactions (`Tx1`..`Tx4`).
4. **`model_lifecycle`** ([src/ai_lifecycle/model_lifecycle](src/ai_lifecycle/model_lifecycle)): Records `TrainingRun` executions and registers immutable `ModelVersion` records referencing sealed binary artifacts.
5. **`evaluation`** ([src/ai_lifecycle/evaluation](src/ai_lifecycle/evaluation)): Manages `EvaluationRun` executions, records evaluation metric dictionaries, registers declarative `QualityGatePolicy` specifications, and deterministically computes `QualityGateResult`.
6. **`human_review`** ([src/ai_lifecycle/human_review](src/ai_lifecycle/human_review)): Generates pending `ReviewTask` records upon quality gate passage and atomically records human reviewer decisions (`APPROVE` or `REJECT`) under pessimistic row-level locking (`SELECT ... FOR UPDATE`) and `UNIQUE(review_task_id)`.
7. **`audit_provenance`** ([src/ai_lifecycle/audit_provenance](src/ai_lifecycle/audit_provenance)): Maintains an append-only `AuditEvent` log and reconstructs 15-field provenance views from a workflow, model version, or review decision.

Supporting and boundary layers:
- **`domain_contract`** ([src/ai_lifecycle/domain_contract](src/ai_lifecycle/domain_contract)): Defines `@runtime_checkable` Python protocols (`DomainPlugin`, `ValidationCapability`, `PreprocessingCapability`, `TrainingCapability`, `EvaluationCapability`, `QualityGatePolicyProvider`) and frozen Pydantic DTOs (`ValidationInput`/`Output`, `PreprocessingInput`/`Output`, `TrainingInput`/`Output`, `EvaluationInput`/`Output`, `QualityGatePolicySpec`).
- **`common`** ([src/ai_lifecycle/common](src/ai_lifecycle/common)): Shared authorization context (`ActorContext`, `Role`), typed errors, and immutable JSON helpers.
- **`infrastructure`** ([src/ai_lifecycle/infrastructure](src/ai_lifecycle/infrastructure)): Application configuration, database connection pooling, and `LocalArtifactStore` exclusive `.seal.<hex>.bin` write/publish and evaluation artifact sealing pipeline.
- **`api`** ([src/ai_lifecycle/api](src/ai_lifecycle/api)): Thin FastAPI presentation layer with centralized error handlers and typed schemas.
- **`cli`** ([src/ai_lifecycle/cli](src/ai_lifecycle/cli)): Pure Python standard-library CLI entrypoint for administration, seeding, workflow orchestration, review submission, provenance inspection, and system diagnostics.

---

## 3. Technology Stack

| Component | Technology | Rationale & Invariants |
| :--- | :--- | :--- |
| **Language** | Python 3.12 | Modern type hinting, `StrEnum`, strict static typing with `mypy`. |
| **Web API** | FastAPI 0.115+ | High-performance ASGI interface, auto-generated OpenAPI/Swagger documentation, dependency injection. |
| **ORM / Core** | SQLAlchemy 2.0 | Explicit session scopes, typed mappings, 16 relational tables, strict boundary separation. |
| **Database** | PostgreSQL 17 | Relational ACID transactions, foreign key integrity, row-level locking (`SELECT ... FOR UPDATE`). |
| **Schema Migrations** | Alembic 1.14+ | 9 sequential linear revisions (`base -> d83e5a17c402`), verified clean-DB zero drift. |
| **Validation / DTOs** | Pydantic v2 | Frozen immutable data transfer objects (`extra="forbid"`), strict validation. |
| **Artifact Storage** | `LocalArtifactStore` | Two-phase `.seal.<uuid>.bin` write, `fstat`/`lstat` stability checks, `os.fsync`, SHA-256 verification. |
| **Package Management**| uv | Deterministic, locked environment resolution via `uv.lock`. |
| **Quality & QA** | pytest, Ruff, mypy | 5-layer test pyramid, AST import boundary enforcement, strict Ruff linting and formatting. |

---

## 4. Environment Variables & Configuration

Configuration is managed via Pydantic `BaseSettings` reading from the environment or `.env` file ([src/ai_lifecycle/infrastructure/config.py](src/ai_lifecycle/infrastructure/config.py)).

| Variable | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | String | *(Required)* | PostgreSQL connection URL using the `postgresql+pg8000` driver. |
| `ARTIFACT_ROOT` | Path | `var/artifacts` | Directory root where sealed binary artifacts and manifests are stored. |
| `APP_ENV` | String | `development` | Runtime environment: `development`, `test`, or `production`. |
| `LOG_LEVEL` | String | `INFO` | Logging verbosity: `DEBUG`, `INFO`, `WARNING`, or `ERROR`. |
| `APP_NAME` | String | `AI Lifecycle Framework` | Service title exposed in health and OpenAPI documentation. |

### Test-Specific Target Guard Variables
When executing integration, migration, or E2E tests, the fail-closed database guard ([tests/integration/database_target_guard.py](tests/integration/database_target_guard.py)) requires explicit process-local authorization:
- `AI_LIFECYCLE_TEST_DATABASE_TARGET`: Must match `localhost:55432/ai_lifecycle_m2_test` (or `ai_lifecycle_m2_migration_test`).
- `AI_LIFECYCLE_M2_SERVER_ADDRESS`: Must match the database-side address
  returned by `SELECT host(inet_server_addr());` over the authorized connection.
  A Compose container can report a bridge address even if the host port uses
  loopback.
- `AI_LIFECYCLE_M2_MIGRATION_OPT_IN`: Set to `ai_lifecycle_m2_migration_test` for destructive migration qualification.

---

## 5. Getting Started & Setup

### Prerequisites
- Python 3.12 installed on your system.
- [uv](https://github.com/astral-sh/uv) fast Python package installer.
- Docker with Compose v2 for the PostgreSQL 17 service in `docker-compose.yml`.
- PowerShell 5.1 or 7. Run the setup commands from the repository root.

### 1. Installation
Clone the repository and synchronize locked virtual environment dependencies:

```powershell
$ErrorActionPreference = 'Stop'
uv sync --locked --group dev
if ($LASTEXITCODE -ne 0) { throw 'Locked dependency setup failed.' }
```

### 2. Configure a fresh demo database

Use a checkout without a local `.env`. If port 55433 is occupied, set
`$demoPort` to a free loopback port. Run setup and the guide in one
PowerShell session so the Compose project name and workflow IDs stay available.
The shell should have no process overrides for `DATABASE_URL`, `APP_ENV`,
`ARTIFACT_ROOT`, or `POSTGRES_*`.

```powershell
if (Test-Path -LiteralPath .env) { throw "Use a clean checkout without an existing .env for this demo." }
$composeProject = "ailf-demo-$([Guid]::NewGuid().ToString('N').Substring(0,8))"
$demoPort = 55433
$demoPassword = [Guid]::NewGuid().ToString('N')
Copy-Item .env.example .env
@"
APP_ENV=test
POSTGRES_USER=ai_lifecycle
POSTGRES_PASSWORD=$demoPassword
POSTGRES_PORT=$demoPort
POSTGRES_DB=ai_lifecycle_demo
DATABASE_URL=postgresql+pg8000://ai_lifecycle:$demoPassword@127.0.0.1:$demoPort/ai_lifecycle_demo
ARTIFACT_ROOT=var/artifacts
LOG_LEVEL=INFO
"@ | Set-Content -LiteralPath .env -Encoding ASCII
Remove-Variable demoPassword
```

Compose and the application use the same ignored `.env`. The unique
Compose project creates a new, empty database volume. Database-backed pytest
suites use a separate target guard requiring host `localhost`, port `55432`,
and database `ai_lifecycle_m2_test` (see [docs/testing.md](docs/testing.md)).

### 3. Start PostgreSQL and migrate

```powershell
docker compose -p $composeProject up -d --wait --wait-timeout 60
if ($LASTEXITCODE -ne 0) { throw "The demo database did not become healthy." }

for ($attempt = 0; $attempt -lt 30; $attempt++) {
    docker compose -p $composeProject exec -T db pg_isready -q -h 127.0.0.1 -t 1 -U ai_lifecycle -d ai_lifecycle_demo
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Milliseconds 500
}
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL did not accept TCP connections for the demo database." }
```

Apply all nine Alembic revisions and verify schema parity.

```powershell
uv run --no-sync python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw "Demo database migration failed." }
uv run --no-sync python -m alembic current
if ($LASTEXITCODE -ne 0) { throw "Could not read the demo database revision." }
uv run --no-sync python -m alembic check
if ($LASTEXITCODE -ne 0) { throw "The demo schema check failed." }
```

Expect `d83e5a17c402 (head)` and `No new upgrade operations detected.`

### 4. Verify System Readiness
Run the built-in diagnostic health check to confirm database connectivity, schema revision, and domain plugin loading:

```powershell
uv run --no-sync python -m ai_lifecycle.cli verify
```

Expected output (read-only `os.lstat()` `ARTIFACT_ROOT` check, `SELECT 1` + Alembic head parity, and active `primary_cv_v1_0_1` / `secondary_detection_v1_0_2` loading):
```json
{
  "status": "PASS",
  "diagnostics": {
    "artifact_root": "var\\artifacts",
    "artifact_root_accessible": true,
    "database_connected": true,
    "alembic_current": [
      "d83e5a17c402"
    ],
    "alembic_expected_heads": [
      "d83e5a17c402"
    ],
    "alembic_head": "d83e5a17c402",
    "schema_current": true,
    "primary_cv_loaded": true,
    "secondary_detection_loaded": true
  }
}
```

Continue with the [demo guide](docs/demo-guide.md#2-prerequisites--environment-setup).

---

## 6. Command Line Interface (CLI)

The framework exposes a unified, stdlib-based command-line interface ([src/ai_lifecycle/cli/main.py](src/ai_lifecycle/cli/main.py)):

### 1. `seed-demo`
Generates real binary PGM datasets atomically via confined writes, validates plugins and policies fail-closed before disk/DB writes, registers datasets/versions/plugins/policies, and initializes workflow attempts. Under `W2E-D4` (Option A), rerunning `seed-demo` is idempotent and reuses an existing matching `CREATED` `Workflow` by default; pass `--new-workflow` to create a fresh `CREATED` attempt while still reusing the seeded dataset, version, plugin, and policy. Supports optional `--actor-id <uuid>`.

```powershell
# Seed both Primary CV and Secondary Detection demo environments
uv run --no-sync python -m ai_lifecycle.cli seed-demo --domain both

# Or seed a specific domain (optionally specifying --actor-id <uuid> or --new-workflow):
uv run --no-sync python -m ai_lifecycle.cli seed-demo --domain primary-cv
uv run --no-sync python -m ai_lifecycle.cli seed-demo --domain secondary-detection --new-workflow
```

### 2. `run-workflow`
Executes the coarse-grained `WorkflowOrchestrator` sequentially under least-privilege `Role.ML_ENGINEER` (`--actor-id <uuid>` must match the workflow's initiating actor). Exits `0` on `WAITING_FOR_REVIEW` and negative business outcomes (`VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED`), and exits **`1`** on technical `WorkflowState.FAILED` while still printing structured JSON to stdout.

```powershell
uv run --no-sync python -m ai_lifecycle.cli run-workflow <workflow-uuid> [--actor-id <uuid>]
```

Output:
```json
{
  "workflow_id": "c1f7b53a-4e2a-43f1-b92c-63b72c9182a4",
  "final_state": "WAITING_FOR_REVIEW",
  "stage_reached": "WAITING_FOR_REVIEW",
  "error_info": null
}
```

### 3. `list-reviews`
Lists pending human review tasks currently awaiting governance evaluation, safely serializing nested metadata. Supports optional `--limit <1..1000>` (default `100`; rejects out-of-range limits).

```powershell
uv run --no-sync python -m ai_lifecycle.cli list-reviews [--limit 100]
```

### 4. `submit-review`
Submits an atomic human review decision (`APPROVE` or `REJECT`) to finalize the workflow attempt. Defaults `--reviewer-id` to dedicated reviewer UUID `22222222-2222-2222-2222-222222222222` (distinct from workflow initiator `11111111-1111-1111-1111-111111111111`) and supports optional `--comment <text>`.

```powershell
uv run --no-sync python -m ai_lifecycle.cli submit-review <review-task-uuid> --decision APPROVE --comment "Validation accuracy verified for staging deployment." [--reviewer-id <uuid>]
```

### 5. `provenance`
Reconstructs 15-field lifecycle provenance from one of the three supported roots (emitting ASCII-safe JSON immune to Windows console encoding errors).

```powershell
# Query complete lifecycle graph by Workflow UUID:
uv run --no-sync python -m ai_lifecycle.cli provenance --workflow-id <workflow-uuid>

# Query by ModelVersion UUID:
uv run --no-sync python -m ai_lifecycle.cli provenance --model-version-id <model-version-uuid>

# Query by ReviewDecision UUID:
uv run --no-sync python -m ai_lifecycle.cli provenance --review-decision-id <review-decision-uuid>
```

### 6. `verify`
Runs strictly read-only system readiness diagnostics verifying `ARTIFACT_ROOT` via direct `os.lstat()`, PostgreSQL `SELECT 1` connectivity, Alembic revision parity (`alembic_current == alembic_expected_heads == ["d83e5a17c402"]`, `schema_current: true`), and active domain plugin loading (`primary-cv-classifier` `v1.0.1` and `secondary-bbox-detector` `v1.0.2`).

```powershell
uv run --no-sync python -m ai_lifecycle.cli verify
```

---

## 7. HTTP REST API

The FastAPI service exposes a `30`-route RESTful interface ([src/ai_lifecycle/api](src/ai_lifecycle/api)):

### Starting the Server
```powershell
uv run --no-sync python -m uvicorn ai_lifecycle.api.main:app --host 127.0.0.1 --port 8000
```
Interactive OpenAPI documentation (with `DEFAULT_ERROR_RESPONSES` `ErrorResponse` schemas) is available at `http://127.0.0.1:8000/docs`.

### Authentication & Authorization Headers
Routes that require an actor read identity and roles from headers supplied by a trusted gateway.

- `X-Actor-Id` holds the authenticated actor UUID.
- `X-Actor-Roles` holds a comma-separated list of case-sensitive roles (`ML_ENGINEER`, `ADMIN`, `REVIEWER`).

The loopback demo sets these headers directly. Missing or malformed headers return HTTP `422 Unprocessable Entity` (`ErrorResponse`). See the [gateway trust boundary and Core authorization](docs/technical-report.md#24-gateway-authentication-offloading-and-domain-rbac).

### API Routes Catalog

Under `W2E-D1` (Option A), all **`28` business endpoints** (`11` `POST` routes and all `17` business `GET` routes) enforce `Depends(get_current_actor)` in FastAPI; only `GET /health` and `GET /ready` remain unauthenticated probes. `POST /review-tasks/{id}/decisions` enforces `Role.REVIEWER` strictly before any DB lookup (closing the 404 existence oracle), and read-only `GET` sessions roll back without unnecessary commits.

| Method | Endpoint | Description | Actor Headers | Status Code |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Diagnostic system liveness and active environment | Public probe (none) | `200 OK` |
| `GET` | `/ready` | Read-only DB `SELECT 1` + Alembic head readiness probe | Public probe (none) | `200 Ready` / `503` |
| `POST` | `/datasets` | Register a new dataset resource | Required (`X-Actor-Id`, `X-Actor-Roles`) | `201 Created` |
| `GET` | `/datasets` | List registered datasets (`?limit=1..1000&offset=0..`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/datasets/{id}` | Get dataset details by ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/dataset-versions` | Create an immutable version for a dataset | Required (`X-Actor-Id`, `X-Actor-Roles`) | `201 Created` |
| `GET` | `/dataset-versions/{id}` | Get dataset version details by ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/plugins` | Register a new domain plugin artifact | Required (`X-Actor-Id`, `X-Actor-Roles`) | `201 Created` |
| `GET` | `/plugins` | List registered plugins (`?limit=1..1000&offset=0..`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/plugins/{id}` | Get plugin registration by ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/plugins/{id}/enable` | Enable a disabled plugin | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/plugins/{id}/disable` | Disable an active plugin | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/quality-gate-policies` | Register a declarative quality gate policy | Required (`X-Actor-Id`, `X-Actor-Roles`) | `201 Created` |
| `GET` | `/quality-gate-policies` | List quality gate policies (`?limit=1..1000&offset=0..`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/quality-gate-policies/{id}` | Get quality gate policy by ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/quality-gate-policies/{id}/disable` | Disable a quality gate policy (`ADMIN` only) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/workflows` | Create a new workflow instance (`LifecycleConfigRequest`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `201 Created` |
| `GET` | `/workflows` | List workflows (`?limit=1..1000&offset=0..&state=`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/workflows/{id}` | Get workflow state and snapshots | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/workflows/{id}/start` | Transition workflow from `CREATED` to `IN_PROGRESS` | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/workflows/{id}/run` | Execute orchestrator until review or terminal | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/workflows/{id}/stage` | Derive observable display stage projection | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/review-tasks` | List pending review tasks (`?limit=1..1000`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/review-tasks/{id}` | Get review task details by ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/review-tasks/{id}/detail` | Get assembled `ReviewTaskEvidenceView` projection | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `POST` | `/review-tasks/{id}/decisions` | Submit human review decision (`APPROVE`/`REJECT`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/provenance/workflows/{id}` | Reconstruct 15-field provenance by workflow ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/provenance/models/{id}` | Reconstruct producing provenance by model version ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/provenance/review-decisions/{id}` | Reconstruct provenance by review decision ID | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |
| `GET` | `/provenance/audit-events` | List append-only audit trail (`?limit=1..1000&target_type=&event_type=&actor_id=`) | Required (`X-Actor-Id`, `X-Actor-Roles`) | `200 OK` |

---

## 8. Domain Plugins Catalog

The repository ships with two reference, zero-dependency domain plugin families (five registered packages: active hardened `v1.0.1`/`v1.0.2` defaults alongside preserved immutable `v1.0.0`/`v1.0.1` historical releases) implementing the `DomainPlugin` and `QualityGatePolicyProvider` protocols:

### 1. Primary CV Plugin (`primary-cv-classifier` v1.0.1)
- **Domain:** `computer_vision_classification` ([src/ai_lifecycle_plugins/primary_cv_v1_0_1](src/ai_lifecycle_plugins/primary_cv_v1_0_1))
- **Active Default Entrypoint (`cli seed-demo` / `cli verify`):** `python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin`
- **Historical Pinned Release (`v1.0.0`):** `python://ai_lifecycle_plugins.primary_cv:plugin` ([src/ai_lifecycle_plugins/primary_cv](src/ai_lifecycle_plugins/primary_cv)) remains immutable for historical pinned workflows.
- **Capabilities:** Hardened binary PGM (with `maxval < 255` scaling) and PNG (flush-free bounded streaming `zlib`) image decoding, direct `os.lstat()` dataset `image_ref` confinement, blocking empty-dataset and malformed-manifest validation, 40-element spatial grid and gradient feature extraction, L2-regularized multinomial softmax linear classifier training (`primary-cv-linear-v1` persisting `target_height`/`target_width`), and macro-averaged precision/recall/F1 evaluation.
- **Quality Gate Policy:** `primary-cv-default-gate` `v1.0.1` — requires `accuracy >= 0.80` AND `macro_f1 >= 0.80` under `CombinationRule.ALL`.

### 2. Secondary Detection Plugin (`secondary-bbox-detector` v1.0.2)
- **Domain:** `object_detection_2d` ([src/ai_lifecycle_plugins/secondary_detection_v1_0_2](src/ai_lifecycle_plugins/secondary_detection_v1_0_2))
- **Active Default Entrypoint (`cli seed-demo` / `cli verify`):** `python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin`
- **Historical Pinned Releases (`v1.0.0`, `v1.0.1`):** `python://ai_lifecycle_plugins.secondary_detection:plugin` ([src/ai_lifecycle_plugins/secondary_detection](src/ai_lifecycle_plugins/secondary_detection)) and `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` ([src/ai_lifecycle_plugins/secondary_detection_v1_0_1](src/ai_lifecycle_plugins/secondary_detection_v1_0_1)) remain immutable for historical pinned workflows.
- **Capabilities:** Hardened PGM/PNG decoding (iterative comments, `0x0` guard, flush-free bounded streaming `zlib`), direct `os.lstat()` dataset `image_ref` confinement, strict 2D bounding-box geometry and annotation validation, IoU computation, per-class Non-Maximum Suppression (NMS), exact-integer integral-image (`O(1)` window mean) template detector training, and strict bounding-box precision/recall/mean-IoU evaluation.
- **Quality Gate Policy:** `secondary-detection-default-gate` `v1.0.2` — requires `mean_iou >= 0.65` AND `detection_f1 >= 0.75` under `CombinationRule.ALL`.

---

## 9. Testing & Quality Assurance

The codebase enforces a rigorous **5-Layer Test Pyramid** ([docs/testing.md](docs/testing.md)):

```
          / \
         / E2E \          Layer 5: End-to-End Scenarios (CLI & FastAPI)
        /-------\
       /  Integ  \        Layer 4: PostgreSQL Integration & Migrations
      /-----------\
     / Architecture\      Layer 3: AST Import Boundary Enforcement
    /---------------\
   /    Contract     \    Layer 2: Domain Plugin Protocol Conformance
  /-------------------\
 /        Unit         \  Layer 1: Pure Functions, State Machine, ArtifactStore
/-----------------------\
```

### Running Test Suites
At committed baseline `ce45db7`, the repo-root [conftest.py](conftest.py) registers `product`, `governance`, `slow`, and `deferred` pytest markers for warning-free offline execution under `-W error`. Latest verified offline `r02` execution: **`1,370` product tests passed, `1` skipped, `956` deselected** (`1,308` product unit + `35` contract + `27` architecture; sole skip: unprivileged Windows symlink creation), while live PostgreSQL suites remain deferred awaiting explicit DB target permission.

```powershell
# 1a. Recommended fast P0 offline product suite (unit + contract + architecture, -W error, zero DB)
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product -q

# 1b. P0 product unit tests only
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product tests/unit -q

# 2. Contract Tests (Domain plugin protocol validation, 35 tests across all 5 real + 3 demo plugins)
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/contract -q --tb=short

# 3. Architecture Boundary Tests (AST import hierarchy, 27 tests across 5 suites)
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture -q --tb=short
```

For integration and E2E, first configure the explicitly authorized dedicated
test connection and guard variables using the [testing guide](docs/testing.md).

```powershell
uv run --no-sync python -m pytest tests/integration -q --tb=short
uv run --no-sync python -m pytest tests/e2e -q --tb=short
```

### Standard PowerShell Verification Runner & Windows Host Notes
To run static analysis, typing, migrations, full pytest suite, and whitespace checks through the official runner (`W2-E3` runner/packaging updates remain separately deferred):

```powershell
& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'
```
On Windows hosts with Smart App Control / PowerShell Execution Policy enabled, run checks directly via PSF-signed Python (`uv run --no-sync python -B -m mypy --no-incremental src migrations tests` and `uv run --no-sync python -B -m mypy --no-incremental conftest.py`).

---

## 10. Repository Structure

```
ai-lifecycle-framework/
├── .agent/                             # Agent planning rules and verification standards
├── .agents/skills/                     # Project skills (checkpoint-implementation, verification, etc.)
├── docs/
│   ├── adr/                            # Architectural Decision Records (ADR 0001 - 0015)
│   ├── decisions/                      # Foundational architecture decisions (ADR-001 Modular Monolith)
│   ├── plans/                          # Execution plans and roadmap
│   ├── work-packages/                  # Work packages (governance/, product-4.2b/, product-p0/, publication/)
│   ├── architecture.md                 # System architecture specification
│   ├── demo-guide.md                   # Step-by-step reproducible demonstration guide
│   ├── domain-contract.md              # Domain Plugin Protocol interface design
│   ├── implementation-plan.md          # 13-phase master implementation roadmap
│   ├── lifecycle-data-model.md         # PostgreSQL 16-table relational schema specification
│   ├── technical-report.md             # Defense-ready academic and engineering technical report
│   ├── testing.md                      # Comprehensive 5-layer testing strategy guide
│   └── workflow-state-model.md         # 8-state Workflow state machine and transitions
├── migrations/                         # Alembic database migrations (9 revisions: base -> d83e5a17c402)
│   ├── versions/                       # Migration scripts
│   └── env.py                          # Migration environment with reflection & offline --sql safety
├── qualification/                      # Deferred Windows GCS qualification test (ADR 0007)
├── scripts/
│   ├── check_agent_state.py            # Governance and phase-binding integrity checker
│   ├── check_git_whitespace.py         # GOV-WS-001 whitespace policy gate
│   └── verify.ps1                      # Windows PowerShell 5.1 verification pipeline runner
├── src/
│   ├── ai_lifecycle/                   # Core Framework Engine (7 Core modules + boundary layers + API + CLI)
│   │   ├── api/                        # FastAPI presentation layer, 30 routes, error handlers, schemas
│   │   ├── audit_provenance/           # Atomic 28/28 audit logging & 15-field provenance queries
│   │   ├── cli/                        # Pure stdlib argparse CLI commands (6 commands)
│   │   ├── common/                     # Authorization context, roles, and immutable JSON
│   │   ├── dataset/                    # Dataset, DatasetVersion & preprocessing metadata
│   │   ├── domain_contract/            # Typed protocols, DTOs, and policy specifications
│   │   ├── evaluation/                 # Evaluation runs, metrics, and quality gate evaluator
│   │   ├── human_review/               # Review tasks, decisions, and pessimistic row-level locking
│   │   ├── infrastructure/             # Configuration, DB readiness/sessions, and LocalArtifactStore
│   │   ├── model_lifecycle/            # Training runs and immutable ModelVersion records
│   │   ├── plugin_management/          # Zero-exec SHA-256 hasher, origin-pinned loader, single-pass resolver
│   │   └── workflow/                   # 8-state orchestrator, 6 coordinators, and stage projection
│   └── ai_lifecycle_plugins/           # Zero-dependency reference domain plugins
│       ├── primary_cv/                 # Image classification plugin v1.0.0 (immutable historical release)
│       ├── primary_cv_v1_0_1/          # Image classification plugin v1.0.1 (active seed-demo/verify default)
│       ├── secondary_detection/        # 2D object detection plugin v1.0.0 (immutable historical release)
│       ├── secondary_detection_v1_0_1/ # 2D object detection plugin v1.0.1 (immutable historical release)
│       └── secondary_detection_v1_0_2/ # 2D object detection plugin v1.0.2 (active seed-demo/verify default)
├── tests/
│   ├── _asgi_client.py                 # Shared offline ASGI HTTP client helper for unit & E2E suites
│   ├── architecture/                   # Layer 3: AST import boundary tests (5 suites, 27 tests)
│   ├── contract/                       # Layer 2: Plugin protocol contract conformance tests (3 suites, 35 tests)
│   ├── e2e/                            # Layer 5: End-to-end CLI & FastAPI scenarios (2 suites, 18 tests)
│   ├── integration/                    # Layer 4: PostgreSQL integration & migration tests (16 suites, 234 tests)
│   └── unit/                           # Layer 1: Unit tests for state, schemas, and components
├── conftest.py                         # Repo-root pytest marker hook (product/governance/slow/deferred)
├── .env.example                        # Template environment configuration
├── alembic.ini                         # Alembic migration configuration
├── docker-compose.yml                  # Local PostgreSQL 17 service definition
├── pyproject.toml                      # Project metadata and tool configurations
├── uv.lock                             # Locked dependency graph
├── CONTRIBUTING.md                     # Collaborator guidelines
├── SECURITY.md                         # Security reporting limits
└── CHANGELOG.md                        # Project milestone history
```

---

## 11. Authoritative Documentation References

- [Architecture Design](docs/architecture.md): Deep dive into the Modular Monolith, module boundaries, and dependency invariants.
- [Workflow State Model](docs/workflow-state-model.md): Detailed specification of the 8 workflow states, valid transitions, and short transaction boundaries.
- [Domain Contract Interface](docs/domain-contract.md): Specifications for `DomainPlugin`, `QualityGatePolicyProvider`, and capability protocols.
- [Lifecycle Data Model](docs/lifecycle-data-model.md): Detailed schema of all 16 PostgreSQL tables, foreign key constraints, and indices.
- [Reproducible Demo Guide](docs/demo-guide.md): Copy-pasteable step-by-step PowerShell guide demonstrating CLI and REST API workflows.
- [Testing Strategy Guide](docs/testing.md): Guide to the 5-layer test pyramid, database target safety guards, and verification runner.
- [Technical Report](docs/technical-report.md): Complete graduation project defense report detailing engineering achievements and empirical results.

---

## 12. Security Notice & Access Limits

This repository is maintained as a private graduation project under individual copyright ownership.

> **`SECURITY HOLD ACTIVE`**
> Public distribution, external packaging, or remote pushing is strictly prohibited without explicit written authorization from the project maintainer. Consult [SECURITY.md](SECURITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md) for details.
