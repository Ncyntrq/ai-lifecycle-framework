# Testing Strategy & 5-Layer Test Pyramid Guide — AI Lifecycle Management Framework

![Testing Strategy](https://img.shields.io/badge/Testing-5--Layer%20Pyramid-blue.svg)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791.svg)](https://www.postgresql.org/)
[![pytest](https://img.shields.io/badge/pytest-9.1+-green.svg)](https://docs.pytest.org/)
![Coverage Target](https://img.shields.io/badge/Coverage-Defense--Grade-success.svg)

> **AI Lifecycle Management Framework - Testing & Verification Guide**
> **Topic:** Domain-Extensible AI Lifecycle Management Framework for Computer Vision & Beyond
> **Purpose:** Authoritative reference guide to the framework's 5-layer test pyramid, AST boundary enforcement, database target safety guards, and verification runner.

---

## 1. Quality Engineering Principles & Test Pyramid Overview

The AI Lifecycle Management Framework is engineered according to defense-grade software reliability standards. Traditional machine learning codebases often rely on loose scripts with minimal or superficial test coverage. In contrast, this framework enforces a strict **5-Layer Test Pyramid** where every layer has a distinct scope, execution speed, and verification objective:

```
                  / \
                 /   \
                / E2E \              Layer 5: End-to-End System Scenarios (CLI & FastAPI)
               /-------\
              /         \
             /   Integ   \           Layer 4: Real PostgreSQL Integration & Migration Parity
            /-------------\
           /               \
          /  Architecture   \        Layer 3: AST Import Boundary & Layering Enforcement
         /-------------------\
        /                     \
       /       Contract        \     Layer 2: Domain Plugin Protocol Conformance (Zero Mocks)
      /-------------------------\
     /                           \
    /            Unit             \  Layer 1: Pure Functions, State Machine & Artifact Integrity
   /-------------------------------\
```

### Core Testing Invariants
1. **Zero Mocks in Contract & Integration Tests:** Tests verify real components against real PostgreSQL databases and real plugin algorithms. Mocks are restricted solely to isolated unit test error injections.
2. **Compile-Time Architectural Governance via AST:** Layer 3 inspects Python Abstract Syntax Trees to mechanically prevent architectural drift (e.g. Core importing plugins or CLI importing database models).
3. **Fail-Closed Database Target Guards:** No integration test can connect to any database without explicit, multi-variable process-local target permission, preventing accidental execution against non-test targets.
4. **Byte-Level Hygiene Gates (`GOV-WS-001`):** Every source file is verified for UTF-8 encoding (no BOM), LF-only line endings, zero trailing whitespace, and single trailing newline at EOF.

---

## 2. Layer 1: Unit Tests (`tests/unit/`)

Unit tests provide microsecond-level feedback on pure domain logic, state machines, schemas, hashing algorithms, and storage engines with **zero database or external network dependencies**.

### Key Test Suites & Responsibilities

| Suite | Target Module | Invariants Verified |
| :--- | :--- | :--- |
| `test_workflow_state.py` | `workflow.state` | Exhaustive verification of the 8-state transition matrix (`CREATED`, `IN_PROGRESS`, `WAITING_FOR_REVIEW`, `VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED`, `FAILED`). Proves terminal state immutability and rejects all unauthorized transitions. |
| `test_workflow_schemas.py` & `test_preexecution_diagnostics.py` | `workflow.schemas`, `workflow.service` | Pydantic v2 validation, frozen immutability, `extra="forbid"`, `LifecycleConfig`, single-pass capability attribution, and Phase B/Tx2 TOCTOU lock-free start guarantees. |
| `test_workflow_orchestrator_and_stage.py` & `test_domain_validation_coordinator.py` | `workflow.stage_projection`, `workflow.orchestrator`, `workflow.validation` | Observable display stage derivation (`PRE_EXECUTION`..`TERMINAL`), `WorkflowStartCoordinator` real `_step_start` resume from `IN_PROGRESS`, detached `verify_capability_snapshot()`, and gate/validation recovery. |
| `test_local_artifact_store.py` | `infrastructure.local_artifact_store` | Exclusive `.seal.<hex>.bin` publication in `final_path.parent`, direct `os.lstat`/`os.fstat` file descriptor identity & junction checks across legacy and evaluation paths, `os.fsync`, full-file readback SHA-256 verification, multi-threaded collision safety, `verify_root_accessible()`, and W2-A three-phase evaluation sealing. |
| `test_plugin_artifact_integrity.py`, `test_plugin_loader.py` & `test_plugin_snapshot_verification.py` | `plugin_management` | Zero-execution per-entry `PathFinder.find_spec` hashing, submodule full-package hashing (`W2D-D1` Option A2), bare-ref rejection, `sys.modules` cross-plugin spoofing prevention, `os.lstat` symlink/junction blocking, and `8`-plugin zero-drift digests. |
| `test_quality_gate_evaluator.py` | `evaluation.evaluator` | Deterministic metric comparisons (`>=`, `>`, `<=`, `<`, `==`), `CombinationRule.ALL` (rejecting unsupported rules like `ANY` with `QualityGateTechnicalError`), exact float comparisons (zero tolerance), and missing/non-finite metric error handling. |
| `test_human_review_contracts.py`, `test_human_review_coordinator.py` & `test_core_admin_audit_and_validation.py` | `human_review`, `dataset`, `evaluation`, `plugin_management` | Review task creation, atomic review decisions (`APPROVE`, `REJECT`), single-query `LEFT OUTER JOIN` `list_pending_review_tasks()`, `CORE-01` recovery hardening, and atomic `AuditEvent` emission across admin command services. |
| `test_primary_cv_plugin.py` & `test_seed_primary_cv.py` | `ai_lifecycle_plugins.primary_cv` & `primary_cv_v1_0_1` | Binary PGM (`maxval` scaled in `v1.0.1`) & bounded-streaming PNG decoding, `os.lstat()` `image_ref` confinement, `40`-element grid/gradient features, L2-regularized softmax classifier (`target_height`/`target_width` persisted in `v1.0.1`), and idempotent `v1.0.1` seeding. |
| `test_secondary_detection_plugin.py`, `test_seed_secondary_detection.py` & `test_seed_demo.py` | `ai_lifecycle_plugins.secondary_detection` (`v1.0.0`, `v1.0.1`, `v1.0.2`) | 2D bounding-box geometry/clamping checks, `64x64` proportional resizing, `O(1)` integral-image scorer (`v1.0.2`), NMS/IoU evaluation across `v1.0.0`/`v1.0.1`/`v1.0.2`, atomic demo writes, and `W2E-D4` `--new-workflow` reuse semantics. |
| `test_audit_and_provenance.py` | `audit_provenance` | Canonical event taxonomy (`AuditEventType`, `28` values, cycle-free `events.py` + PEP 562 `__init__.py`), immutable append commands, and 15-field provenance DAG cross-edge invariants (`CORE-08`). |
| `test_cli.py` | `ai_lifecycle.cli` | Argument parsing & execution for all 6 CLI commands (`seed-demo --new-workflow`, `run-workflow` exit `1` on `FAILED`, `list-reviews --limit 1..1000`, `submit-review`, `provenance` ASCII-safe, `verify` read-only + schema head). |
| `test_api_app.py`, `test_api_routes.py` & `test_database_target_guard.py` | `ai_lifecycle.api`, `tests/integration/database_target_guard.py` | All `30/30` endpoints (`2` public + `28` actor-authenticated), `100%` `error_handlers.py` branches (including RFC-8259 finite-JSON `422` sanitization and `ModelLifecycleError`), `404` review-oracle closure, and 100% integration/E2E target guard coverage. |

### Running Unit Tests & `-m product` Fast Lane
Repo-root [conftest.py](../conftest.py) registers `product`, `governance`, `slow`, and `deferred` pytest markers cleanly under `-W error`. Latest verified `r02` offline execution ([ADR 0015](adr/0015-p0-w2e-api-cli-qa-tooling-acceptance.md)): **`1,370` product tests passed, `1` skipped, `956` deselected** (`pytest -p no:cacheprovider -W error -m product -q`), including **`1,308` passed, `1` skipped, `704` deselected** in `tests/unit`:

```powershell
# Recommended fast P0 offline product suite (unit + contract + architecture, -W error)
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product -q

# Product unit tests only
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product tests/unit -q

# Full unit directory (includes 704 governance & deferred tests)
uv run --no-sync python -m pytest tests/unit -q --tb=short
```

### Deferred Windows GCS qualification

[ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md) places the Windows GCS
qualification in the deferred lane. Its original test is preserved byte-for-byte
under [`qualification/deferred/windows_gcs/`](../qualification/deferred/windows_gcs/test_artifact_store_gcs_windows.py).
Default pytest collects from `tests/`. The P0 Ruff scope also excludes this
qualification directory. The [original review snapshot](review-snapshots/p0-mvp/p0-defense-hardening-2026-11-20-r02.json)
binds the test at its original path.

Run the explicit qualification from an authorized Windows/NTFS checkout that
contains the approved M3-010 adapter at
`src/ai_lifecycle/infrastructure/_artifact_store_gcs_windows.py`. Place the worker
`_artifact_store_gcs_windows_worker.py` from the same candidate beside the test.
Use that candidate's qualification environment with `pytest`, `cryptography`,
and its declared dependencies installed. Set `M3010_BASE_PYTHON` to the absolute
path of the approved Windows worker interpreter.

```powershell
& .\.venv\Scripts\python.exe -m pytest qualification/deferred/windows_gcs/test_artifact_store_gcs_windows.py -q --tb=short
```

---

## 3. Layer 2: Contract Tests (`tests/contract/`)

Contract tests verify that domain plugins strictly adhere to the typed Python protocols defined in `ai_lifecycle.domain_contract` ([docs/domain-contract.md](domain-contract.md)).

### Protocol Boundary Rules
- **Pure Python Standard Library:** Domain plugins must import ONLY the Python 3.12 stdlib and `ai_lifecycle.domain_contract`.
- **Zero Framework Knowledge:** Plugins must contain zero imports of `ai_lifecycle.infrastructure`, `ai_lifecycle.workflow`, `SQLAlchemy`, `FastAPI`, or any third-party framework.
- **Protocol Conformance:** Every plugin must implement `DomainPlugin` and `QualityGatePolicyProvider`.

### Key Test Suites (`35` Tests Total)
- **`tests/contract/test_domain_plugin_contract.py` (`8` tests):** Loads `fake_demo` and `validation_only_demo` via `LocalPythonPluginLoader` and verifies exact `@runtime_checkable` Domain Contract conformance:
  1. `metadata`: Valid `PluginMetadata` with non-blank `plugin_id`, semantic `version`, non-empty `capabilities`, and valid `domain_type`.
  2. `validate(input: ValidationInput)`: Emits valid `ValidationOutput(valid, violations, warnings, summary, output_metadata)` with `valid: bool` and `violations: tuple[str, ...]`.
  3. `preprocess(input: PreprocessingInput)`: Emits valid `PreprocessingOutput` with `prepared_data_ref: ArtifactDescriptor`, `preprocessing_summary`, `applied_config`, and `output_metadata`.
  4. `train(input: TrainingInput)`: Accepts dataset or prepared data and emits `TrainingOutput` with `produced_model_artifact: ArtifactDescriptor`, `training_summary`, `training_metrics`, and `output_metadata`.
  5. `evaluate(input: EvaluationInput)`: Evaluates model against evaluation data and emits `EvaluationOutput` containing `metrics: dict[str, float]`, `summary`, `artifacts`, and `output_metadata`.
  6. `get_policy()`: Returns `QualityGatePolicySpec` with declarative conditions under `CombinationRule.ALL`.
- **`tests/contract/test_real_domain_plugins_contract.py` (`26` tests):** Loads all `5` registered real plugin releases (`PRIMARY_CV_REF` `v1.0.0`, `PRIMARY_CV_V1_0_1_REF` `v1.0.1`, `SECONDARY_DETECTION_REF` `v1.0.0`, `SECONDARY_DETECTION_V1_0_1_REF` `v1.0.1`, and `SECONDARY_DETECTION_V1_0_2_REF` `v1.0.2`) via `LocalPythonPluginLoader` from `REAL_PLUGIN_REFS` URI strings, verifying full protocol conformance plus fail-closed security/validation/evaluation technical-error checks on the hardened releases.
- **`tests/contract/test_local_preprocessing_demo.py` (`1` test):** Verifies preprocessing contracts against the reference preprocessing demo plugin.

### How to Onboard & Verify a New Domain Plugin
To onboard a new domain (e.g. Audio, Tabular, or NLP) into the framework:
1. Create a new package under `src/ai_lifecycle_plugins/<your_domain>/`.
2. Implement the `DomainPlugin` and capability protocol methods (`validate`, `preprocess`, `train`, `evaluate`, `get_policy`) using standard library only.
3. Add your plugin's `python://` entrypoint URI string to `REAL_PLUGIN_REFS` in `tests/contract/test_real_domain_plugins_contract.py`:
   ```python
   REAL_PLUGIN_REFS = [
       PRIMARY_CV_REF,
       PRIMARY_CV_V1_0_1_REF,
       SECONDARY_DETECTION_REF,
       SECONDARY_DETECTION_V1_0_1_REF,
       SECONDARY_DETECTION_V1_0_2_REF,
       "python://ai_lifecycle_plugins.<your_domain>:plugin",
   ]

   @pytest.mark.parametrize("plugin_ref", REAL_PLUGIN_REFS)
   def test_real_plugin_protocol_conformance(plugin_ref: str) -> None:
       ...
   ```
4. Run `pytest tests/contract` to verify full protocol compliance!

---

## 4. Layer 3: Architecture AST Boundary Tests (`tests/architecture/`)

Layer 3 uses Python's `ast` (Abstract Syntax Tree) module to statically parse source files in the repository (`5` test suites, `27` tests) and verify that canonical dependency boundaries ([docs/architecture.md](architecture.md#14-dependency-rules)) are respected. Both `test_p0_full_boundaries.py` and `test_import_boundaries.py` also resolve relative `ast.ImportFrom` (`node.level > 0`, including `node.module is None`) so parent-escaping relative imports cannot bypass AST guards. Per [docs/architecture.md](architecture.md#134-core-protection), static AST checks enforce a **logical module boundary**, not an OS process-level security sandbox.

### Canonical Dependency Rules (`AR-01` through `AR-07`) & Enforcement

| Rule ID | Canonical Invariant (`docs/architecture.md:1069-1114`) | Enforcement in Live Codebase |
| :--- | :--- | :--- |
| **`AR-01`** | **Workflow Owns Orchestration:** Workflow owns lifecycle orchestration and state transitions, not domain-specific computation. | `WorkflowOrchestrator` & 6 coordinators in `src/ai_lifecycle/workflow/`; static AST check `test_dataset_does_not_depend_on_workflow` (`test_import_boundaries.py`). |
| **`AR-02`** | **Core Depends on Domain Contract:** Core modules depend on `ai_lifecycle.domain_contract`, never concrete plugin implementations. | Static AST checks `test_core_never_imports_plugins`, `test_core_does_not_import_concrete_plugins`, and `test_plugins_import_only_stdlib_and_domain_contract` (`test_p0_full_boundaries.py`, `test_import_boundaries.py`). |
| **`AR-03`** | **Domain Policy Remains Domain-Specific:** Policies, metrics, thresholds, and domain-varying behavior are not hard-coded into generic Core lifecycle logic. | Static AST check `test_core_has_zero_domain_or_concrete_plugin_branching` (`test_p0_full_boundaries.py`, dynamically discovering all `5` real plugin IDs and domain types while excluding `cli/seed.py` & demo `"test"` fixtures); declarative `QualityGatePolicy` evaluated generically by `QualityGateEvaluator`. |
| **`AR-04`** | **Explicit Module Interaction:** Core modules interact through public interfaces and never directly manipulate another module's internal persistence. | Static AST checks across all `5` suites forbidding cross-module `.models`/`.repository` imports, forbidding `.models`/`.repository` imports anywhere in `api/` and `cli/` and forbidding `sqlalchemy` imports in `api/routers/` and `cli/`, and enforcing public `*QueryService` usage (`W2-E1`/`W2-E2` closed all raw `sqlalchemy.text` queries). |
| **`AR-05`** | **Plugin Boundary & Domain Contract Purity (Logical Boundary):** Domain Plugins and `domain_contract/` remain strictly isolated from Core persistence and unapproved libraries. | Static AST checks `test_plugins_import_only_stdlib_and_domain_contract` (strict `sys.stdlib_module_names` allowlist + parent-escape detection), `test_plugins_do_not_import_core_internals`, and `test_domain_contract_imports_only_stdlib_and_pydantic` (`AR-05` `domain_contract/` purity in `test_import_boundaries.py`). |
| **`AR-06`** | **Historical Lifecycle Integrity:** Lifecycle artifacts and records participating in provenance are versioned or immutable to preserve reproducibility. | Runtime/persistence enforcement: `ON DELETE RESTRICT` FKs, unique version constraints, immutable plugin releases (`primary_cv` `1.0.0` preserved beside `1.0.1`; `secondary_detection` `1.0.0`/`1.0.1` preserved beside `1.0.2`), append-only `LocalArtifactStore`, and terminal `WorkflowState` immutability verified in unit, integration, contract, and migration tests. |
| **`AR-07`** | **Plugin Registry:** Concrete Domain Plugin implementations are registered, validated, and resolved via Plugin Management rather than hard-coded into Core. | Runtime enforcement in `PluginRegistryCommandService`, `PluginResolver`, `LocalPythonPluginLoader`, `LocalPluginArtifactHasher`, `verify_capability_snapshot`, and `verify_plugin_capabilities_snapshot` verified in unit, contract, and integration tests. |

### Key Test Suites
- **`tests/architecture/test_p0_full_boundaries.py`:** Comprehensive AST audit covering all 7 Core modules, API, CLI, and plugins.
- **`tests/architecture/test_import_boundaries.py`:** Foundational package import hierarchy tests.
- **`tests/architecture/test_training_evaluation_boundaries.py`:** AST tests verifying model lifecycle and evaluation boundary independence.
- **`tests/architecture/test_review_provenance_boundaries.py`:** AST tests verifying human review and audit provenance boundary independence.
- **`tests/architecture/test_preprocessing_boundaries.py`:** AST tests verifying dataset preprocessing boundary independence.

### Running Architecture Tests
```powershell
uv run --no-sync python -m pytest tests/architecture -q --tb=short
```

---

## 5. Layer 4: Integration Tests (`tests/integration/`)

Integration tests verify that public command and query services interact correctly with a **real PostgreSQL 17 database** across all 16 relational tables, verifying transactional boundaries, foreign keys, unique constraints, and schema migrations.

### Key Integration Test Suites

| Suite | Scope Verified |
| :--- | :--- |
| `test_dataset_service.py` | Dataset registration, immutable version creation, unique name constraints, and content identity resolution. |
| `test_plugin_registry_service.py` & `test_plugin_resolver.py` | Plugin registration, release version pinning, dynamic artifact loading, and enable/disable state transitions. |
| `test_quality_gate_policy_service.py` | Declarative policy registration, condition JSON persistence, and source plugin foreign key integrity. |
| `test_model_lifecycle_and_training.py` | Training run execution recording, model version registration, immutability constraints, and parent-run foreign keys. |
| `test_evaluation_and_quality_gate.py` | Evaluation run recording, metric dictionary persistence, quality gate evaluation against stored policies, and result snapshots. |
| `test_human_review.py` | Review task generation upon gate pass, atomic review decision recording, and pessimistic `SELECT ... FOR UPDATE` locking and `UNIQUE(review_task_id)` concurrency tests. |
| `test_audit_and_provenance_integration.py` | Append-only `AuditEvent` logging, multi-entity transaction audits, and 15-field provenance reconstruction against PostgreSQL. |
| `test_source_preprocessing.py` | Preprocessing operations, prepared data artifact records, and workflow foreign key linking. |
| `test_workflow_service.py` | Workflow entity creation, start command, domain validation coordinator invocation, and validation result persistence. |
| `test_wp02_migrations.py` | Alembic migration verification for training, model lifecycle, evaluation, and quality gate tables. |
| `test_wp03_migrations.py` | Alembic migration verification for human review, review decision, and audit event tables. |
| `test_wp05_clean_migration_qualification.py` | Complete empty-DB `base -> d83e5a17c402` upgrade proof, metadata reflection parity (`compare_metadata == []`), and multi-stage historical row preservation across all 9 revisions. |

### Running Integration Tests

Integration and E2E suites require a dedicated, explicitly authorized PostgreSQL
test database named `ai_lifecycle_m2_test` on `localhost:55432`. This target is
**separate from the README demo database** (`ai_lifecycle_demo` on port `55433`),
which the [database target safety guard](#7-database-target-safety-guard-testsintegrationdatabase_target_guardpy)
rejects.

Keep the database name (`ai_lifecycle_m2_test`), host (`localhost`), and port
(`55432`) consistent across Compose configuration, `DATABASE_URL` (using driver
`postgresql+pg8000` with no URL query parameters), `AI_LIFECYCLE_TEST_DATABASE_TARGET`,
and the readiness check. Never use hardcoded default credentials (such as
`postgres:postgres`). If you store these settings in `.env` instead of
process-local variables, use the same `ai_lifecycle_m2_test`, `localhost`,
`55432`, and non-default password values across both Compose and pytest.

```powershell
$ErrorActionPreference = 'Stop'
$testComposeProject = "ailf-test-$([Guid]::NewGuid().ToString('N').Substring(0,8))"
$testPassword = [Guid]::NewGuid().ToString('N')

$env:APP_ENV = "test"
$env:POSTGRES_USER = "ai_lifecycle"
$env:POSTGRES_PASSWORD = $testPassword
$env:POSTGRES_DB = "ai_lifecycle_m2_test"
$env:POSTGRES_PORT = "55432"
$env:DATABASE_URL = "postgresql+pg8000://ai_lifecycle:$testPassword@localhost:55432/ai_lifecycle_m2_test"
Remove-Variable testPassword

# 1. Start an isolated PostgreSQL container on localhost:55432 for ai_lifecycle_m2_test
docker compose -p $testComposeProject up -d --wait --wait-timeout 60
if ($LASTEXITCODE -ne 0) { throw "The dedicated test database did not become healthy." }

for ($attempt = 0; $attempt -lt 30; $attempt++) {
    docker compose -p $testComposeProject exec -T db pg_isready -q -h 127.0.0.1 -p 5432 -t 1 -U ai_lifecycle -d ai_lifecycle_m2_test
    if ($LASTEXITCODE -eq 0) { break }
    Start-Sleep -Milliseconds 500
}
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL did not accept TCP connections for ai_lifecycle_m2_test." }

# 2. Apply all nine Alembic revisions (d83e5a17c402) and verify schema parity
uv run --no-sync python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw "Test database migration failed." }
uv run --no-sync python -m alembic current
if ($LASTEXITCODE -ne 0) { throw "Could not read the test database revision." }
uv run --no-sync python -m alembic check
if ($LASTEXITCODE -ne 0) { throw "The test database schema check failed." }

# 3. Set fail-closed guard variables (use the IP verified by the read-only probe in section 7)
$env:AI_LIFECYCLE_TEST_DATABASE_TARGET = "localhost:55432/ai_lifecycle_m2_test"
$env:AI_LIFECYCLE_M2_SERVER_ADDRESS = Read-Host "Enter the verified database-side IP"

# 4. Run integration tests
uv run --no-sync python -m pytest tests/integration -q --tb=short
```

---

## 6. Layer 5: End-to-End Scenarios (`tests/e2e/`)

Layer 5 verifies complete, multi-step real-world scenarios through the framework's highest-level presentation entrypoints: the **CLI** and the **FastAPI REST API**.

### Key Test Suites (`18` Tests Total; Guarded by `test_database_target_guard.py`)
- **`tests/e2e/test_p0_lifecycle_scenarios.py` (`14` tests):**
  - Multi-domain happy paths (`primary_cv` and `secondary_detection`) from raw datasets to `APPROVED` workflows with parameterized SQL verification.
  - Negative business outcomes: quality gate failure (`GATE_FAILED`), retry attempt creation, human rejection (`REJECTED`), and input data corruption (`VALIDATION_FAILED`).
  - Provenance completeness: Verifies all 15 provenance fields are populated and consistently linked for approved workflows.
- **`tests/e2e/test_api_and_cli_e2e.py` (`4` tests):**
  - Isolated `ARTIFACT_ROOT` via pytest `tmp_path` (never polluting repo `var/artifacts/`).
  - Subprocess CLI verification (`python -B -m ai_lifecycle.cli`) across CLI commands asserting exit codes and persisted PostgreSQL state.
  - FastAPI HTTP tests via shared `tests/_asgi_client.py` verifying status codes (`200`, `201`, `403`, `404`, `409`, `422`, `500`), actor header enforcement across POST and GET routes, negative outcomes (`GATE_FAILED`, `REJECTED`), and response DTO schemas.

### Running E2E Tests
Live PostgreSQL integration (`234` tests) and E2E (`18` tests) execution awaits an explicit authorized dedicated DB target using the configuration in [Running Integration Tests](#running-integration-tests).

```powershell
uv run --no-sync python -m pytest tests/e2e -q --tb=short
```

---

## 7. Database Target Safety Guard (`tests/integration/database_target_guard.py`)

To prevent accidental modification, migration, or deletion of staging or production databases, the framework incorporates a **fail-closed Database Target Safety Guard**.

### How the Guard Works
1. **Explicit Multi-Variable Permission Required:** Before opening any SQLAlchemy engine or connection, the guard validates that the following environment variables are set explicitly in the current process:
   - `AI_LIFECYCLE_TEST_DATABASE_TARGET`: Must equal `localhost:55432/ai_lifecycle_m2_test` (or `ai_lifecycle_m2_migration_test`).
   - `DATABASE_URL`: Must use driver `postgresql+pg8000`, host `localhost`,
     port `55432`, the matching test database name and no URL query parameters.
   - `APP_ENV`: Must be explicitly set to `test`.
   - `AI_LIFECYCLE_M2_SERVER_ADDRESS`: Must match the server-side address in the
     read-only query below. A Compose container can report a bridge address.
2. **Read-Only Server Identity Probe:** Even after configuration matches, the guard opens an isolated read-only connection, executes `SET TRANSACTION READ ONLY`, and queries:
   ```sql
   SELECT current_database(), host(inet_server_addr()), inet_server_port();
   ```
   The result must match the dedicated database, expected IP and server port
   `5432`. Ordinary persistence tests require revision `d83e5a17c402`.
   A mismatch causes `UnsafeTestDatabaseTarget` before the fixture yields a
   write-capable engine.
3. **Disposable Migration Proofs:** Destructive migration roundtrip tests (such as `test_wp05_clean_migration_qualification.py`) require additional explicit opt-in variables:
   - `AI_LIFECYCLE_M2_MIGRATION_OPT_IN=ai_lifecycle_m2_migration_test`
   - `AI_LIFECYCLE_M2_CREATED_THIS_RUN=ai_lifecycle_m2_migration_test`

---

## 8. Standard Verification Pipeline Runner (`scripts/verify.ps1`)

The repository includes an automated, standardized PowerShell 5.1/7 verification runner ([scripts/verify.ps1](../scripts/verify.ps1)) that executes the complete verification sequence required for milestone reviews and defense qualification.

### Executing the Verification Runner
```powershell
& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'
```

*(Note: on Windows hosts where PowerShell Execution Policy blocks `scripts/verify.ps1` and Smart App Control blocks `.venv\Scripts\mypy.exe`, run static checks directly via PSF-signed `python -B -m ...`, as shown in Section 10; `W2-E3` runner/packaging updates in `scripts/verify.ps1` and `pyproject.toml` remain separately deferred.)*

### Checks Executed by `verify.ps1`
Prerequisite checks (`Tool uv`, `Tool git`, `Existing uv environment`) fail fast before step 1 if missing; on a passing run, `scripts/verify.ps1` emits the following exact 11 `PASS` rows:

1. **Ruff lint:** `uv run --no-sync ruff check .`
2. **Ruff format:** `uv run --no-sync ruff format --check .`
3. **Mypy:** `uv run --no-sync mypy src migrations tests` (strict type checking).
4. **Alembic heads:** `uv run --no-sync alembic heads` (verifies single head `d83e5a17c402`).
5. **Database target safety:** Configuration-only target safety check.
6. **Alembic current:** Reads the authorized test database revision via `uv run --no-sync alembic current`.
7. **Migration agreement:** Confirms database schema revision matches migration heads (`d83e5a17c402`).
8. **Pytest full suite:** `uv run --no-sync python -m pytest -q --tb=short` across unit, contract, architecture, integration, and E2E suites.
9. **Alembic metadata:** `uv run --no-sync alembic check` (detects zero unmapped schema drift against SQLAlchemy models).
10. **Working-tree whitespace policy:** `python -B scripts/check_git_whitespace.py --worktree` (`GOV-WS-001`).
11. **Index whitespace policy:** `python -B scripts/check_git_whitespace.py --cached` (`GOV-WS-001`).

---

## 9. Whitespace Governance Policy (`GOV-WS-001`)

To maintain clean Git diffs and cross-platform compatibility across Windows and Linux, the repository enforces the `GOV-WS-001` whitespace policy gate on all committed and staged files.

### The 4 Byte-Hygiene Rules
1. **Encoding:** Strict UTF-8 encoding with NO Byte Order Mark (no BOM).
2. **Line Endings:** Unix-style Line Feeds only (`\n`). Carriage Returns (`\r` or CRLF `\r\n`) are rejected.
3. **Zero Trailing Whitespace:** No line may end with spaces (`\x20`) or tabs (`\x09`).
4. **Single EOF Newline:** Every file must terminate with exactly one trailing newline character (`\n`).

### Checking Whitespace Locally
```powershell
# Check working tree files:
uv run --no-sync python scripts/check_git_whitespace.py --worktree

# Check staged files:
uv run --no-sync python scripts/check_git_whitespace.py --cached
```

---

## 10. Test Execution Cheatsheet

```powershell
# -------------------------------------------------------------
# 1. Quick Static Checks (Windows AppControl-safe python -B -m)
# -------------------------------------------------------------
uv run --no-sync python -B -m ruff check --no-cache conftest.py src tests migrations scripts
uv run --no-sync python -B -m ruff format --check --no-cache conftest.py src tests migrations scripts
uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2e_mypy" src migrations tests
uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2e_mypy_root" conftest.py

# -------------------------------------------------------------
# 2. Fast Offline P0 Product Suites (-W error, Zero DB Required)
#    (Verified r02 at ce45db7: 1,370 passed, 1 skipped, 956 deselected)
# -------------------------------------------------------------
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product -q
uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/contract tests/architecture -q

# -------------------------------------------------------------
# 3. Specific Module / File Tests
# -------------------------------------------------------------
uv run --no-sync python -m pytest tests/unit/test_workflow_state.py -v
uv run --no-sync python -m pytest tests/contract/test_real_domain_plugins_contract.py -v
uv run --no-sync python -m pytest tests/architecture/test_p0_full_boundaries.py -v

# -------------------------------------------------------------
# 4. Integration & E2E (use the authorized target variables from section 5)
# -------------------------------------------------------------
uv run --no-sync python -m pytest tests/integration tests/e2e -q --tb=short

# -------------------------------------------------------------
# 5. Official Verification Runner
# -------------------------------------------------------------
& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'
```
