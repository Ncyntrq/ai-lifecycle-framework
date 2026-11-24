# Testing Strategy & 5-Layer Test Pyramid Guide — AI Lifecycle Management Framework

[![Testing Strategy](https://img.shields.io/badge/Testing-5--Layer%20Pyramid-blue.svg)](#)
[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-336791.svg)](https://www.postgresql.org/)
[![pytest](https://img.shields.io/badge/pytest-9.1+-green.svg)](https://docs.pytest.org/)
[![Coverage Target](https://img.shields.io/badge/Coverage-Defense--Grade-success.svg)](#)

> **SE121 Graduation Project (Đồ án 1 - Software Engineering)**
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
| `test_workflow_schemas.py` | `workflow.schemas` | Pydantic v2 validation, frozen immutability, `extra="forbid"`, valid and invalid `LifecycleConfig` payloads. |
| `test_workflow_orchestrator_and_stage.py` | `workflow.stage_projection` | Observable display stage derivation (`PRE_EXECUTION`, `VALIDATING`, `PREPROCESSING`, `TRAINING`, `MODEL_REGISTRATION`, `EVALUATING`, `QUALITY_GATE`, `WAITING_FOR_REVIEW`, `TERMINAL`) purely from entity snapshots. |
| `test_local_artifact_store.py` | `infrastructure.local_artifact_store` | Two-phase atomic `.seal.<uuid>.bin` publication, `fstat`/`lstat` file descriptor identity checks, `os.fsync`, SHA-256 content verification, tamper detection, read-only post-seal permissions, and concurrent collision handling. |
| `test_quality_gate_evaluator.py` | `evaluation.evaluator` | Deterministic metric comparisons (`>=`, `>`, `<=`, `<`, `==`), combination rules (`ALL`, `ANY`), floating-point tolerance, and missing metric error handling. |
| `test_human_review_contracts.py` & `test_human_review_coordinator.py` | `human_review` | Review task creation, atomic review decisions (`APPROVE`, `REJECT`), reviewer identity recording, and optimistic concurrency checks. |
| `test_primary_cv_plugin.py` | `ai_lifecycle_plugins.primary_cv` | Binary PGM/PNG decoding, resolution checks, pixel normalization `[0.0, 1.0]`, spatial grid feature extraction, linear classifier forward/loss/fit, and accuracy/macro-F1 calculation. |
| `test_secondary_detection_plugin.py` | `ai_lifecycle_plugins.secondary_detection` | 2D bounding-box parsing, geometry validation, spatial resizing, Intersection-over-Union (IoU) calculation, Non-Maximum Suppression (NMS), template detector fitting, and mean IoU/detection-F1 evaluation. |
| `test_audit_and_provenance.py` | `audit_provenance` | Canonical event taxonomy (`AuditEventType`), immutable append commands, and 13-node DAG view construction. |
| `test_cli.py` | `ai_lifecycle.cli` | Argument parsing for all 6 CLI commands (`seed-demo`, `run-workflow`, `list-reviews`, `submit-review`, `provenance`, `verify`), handler dispatching, and JSON error formatting. |
| `test_api_routes.py` | `ai_lifecycle.api` | FastAPI route definitions, request/response schema serialization, and exception mapping. |

### Running Unit Tests
```powershell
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

### Key Test Suites
- **`tests/contract/test_domain_plugin_contract.py`:** A reusable, parameterized test harness that accepts any plugin instance and programmatically verifies:
  1. `metadata`: Valid `PluginMetadata` with non-blank `plugin_id`, semantic `version`, non-empty `capabilities`, and valid `domain_type`.
  2. `validate_dataset(input)`: Emits valid `ValidationOutput` with `is_valid: bool` and tuple of string errors.
  3. `preprocess_source(input)`: Emits valid `PreprocessingOutput` with artifact descriptors and execution summary.
  4. `train_model(input)`: Accepts preprocessed data and emits `TrainingOutput` with model artifact descriptor.
  5. `evaluate_model(input)`: Evaluates model against test dataset and emits `EvaluationOutput` containing metric dictionary.
  6. `get_policy()`: Returns `QualityGatePolicySpec` with declarative conditions and combination rule.
- **`tests/contract/test_real_domain_plugins_contract.py`:** Instantiates `PrimaryCVPlugin` and `SecondaryDetectionPlugin` and verifies that both reference plugins pass 100% of the generic protocol contract test cases.
- **`tests/contract/test_local_preprocessing_demo.py`:** Verifies preprocessing contracts against the reference preprocessing demo plugin.

### How to Onboard & Verify a New Domain Plugin
To onboard a new domain (e.g. Audio, Tabular, or NLP) into the framework:
1. Create a new package under `src/ai_lifecycle_plugins/<your_domain>/`.
2. Implement the `DomainPlugin` protocol methods using standard library only.
3. Add your plugin to `tests/contract/test_real_domain_plugins_contract.py`:
   ```python
   @pytest.mark.parametrize("plugin_instance", [
       PrimaryCVPlugin(),
       SecondaryDetectionPlugin(),
       YourNewDomainPlugin(), # Automatically verified against all protocols!
   ])
   def test_plugin_conforms_to_contract(plugin_instance):
       ...
   ```
4. Run `pytest tests/contract` to verify full protocol compliance!

---

## 4. Layer 3: Architecture AST Boundary Tests (`tests/architecture/`)

Layer 3 uses Python's `ast` (Abstract Syntax Tree) module to statically parse all source files in the repository and verify that architectural boundaries and dependency directions are strictly respected. This catches illegal cross-module imports during development and CI before code is ever merged.

### Architectural Invariants Enforced

| Rule ID | Invariant Enforced | Enforcing Test Suite |
| :--- | :--- | :--- |
| **`AR-01`** | **Core Never Imports Plugins:** `src/ai_lifecycle/` must NEVER import anything from `src/ai_lifecycle_plugins/`. | `test_p0_full_boundaries.py` |
| **`AR-02`** | **Plugins Never Import Core Infrastructure:** `src/ai_lifecycle_plugins/` must NEVER import `infrastructure`, `workflow`, or `SQLAlchemy`. | `test_p0_full_boundaries.py` |
| **`AR-03`** | **API & CLI Never Import Internal Models/Repositories:** `src/ai_lifecycle/api/` and `src/ai_lifecycle/cli/` must NEVER import `*.models` or `*.repository`. They communicate exclusively through public `*CommandService` and `*QueryService` interfaces. | `test_p0_full_boundaries.py` |
| **`AR-04`** | **Cross-Module Boundary Isolation:** Module A must not import Module B's internal models or repositories. Cross-module communication occurs strictly via public service contracts. | `test_p0_full_boundaries.py` |
| **`AR-05`** | **Protocol Neutrality:** `src/ai_lifecycle/domain_contract/` must contain zero imports of Core infrastructure or third-party libraries. | `test_import_boundaries.py` |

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
| `test_human_review.py` | Review task generation upon gate pass, atomic review decision recording, and optimistic locking concurrency tests. |
| `test_audit_and_provenance_integration.py` | Append-only `AuditEvent` logging, multi-entity transaction audits, and complete 13-node DAG reconstruction against PostgreSQL. |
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

### Key Test Suites
- **`tests/e2e/test_p0_lifecycle_scenarios.py`:**
  - Multi-domain happy paths (`primary_cv` and `secondary_detection`) from raw datasets to `APPROVED` workflows.
  - Negative business outcomes: quality gate failure (`GATE_FAILED`), retry attempt creation, human rejection (`REJECTED`), and input data corruption (`VALIDATION_FAILED`).
  - Provenance DAG completeness: Verifies all 13 nodes are present and correctly linked for approved workflows.
- **`tests/e2e/test_api_and_cli_e2e.py`:**
  - CLI subprocess execution: Runs `python -m ai_lifecycle.cli ...` as separate child processes, verifying stdout JSON structure and exit codes.
  - FastAPI HTTP tests: Exercises FastAPI endpoints using HTTP ASGI test clients, verifying status codes (`200`, `201`, `403`, `404`, `422`), authentication header enforcement, and response DTO schemas.

### Running E2E Tests

Reuse the explicitly authorized configuration from
[Running Integration Tests](#running-integration-tests).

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

### Checks Executed by `verify.ps1`
1. **Tool Prerequisites:** Confirms `uv`, `git`, and `.venv` are available.
2. **Ruff Lint:** `uv run --no-sync ruff check .`
3. **Ruff Format:** `uv run --no-sync ruff format --check .`
4. **Mypy Static Typing:** `uv run --no-sync mypy src migrations tests` (strict type checking).
5. **Alembic Heads:** `uv run --no-sync alembic heads` (verifies single head `d83e5a17c402`).
6. **Database Target Safety:** Configuration-only target safety check.
7. **Alembic Current & Migration Agreement:** Confirms database schema revision matches migration heads.
8. **Full Pytest Suite:** `uv run --no-sync python -m pytest -q --tb=short` across unit, contract, architecture, integration, and E2E suites.
9. **Alembic Metadata Check:** `uv run --no-sync alembic check` (detects zero unmapped schema drift against SQLAlchemy models).
10. **Working-Tree Whitespace Gate:** `python -B scripts/check_git_whitespace.py --worktree` (`GOV-WS-001`).
11. **Index Whitespace Gate:** `python -B scripts/check_git_whitespace.py --cached` (`GOV-WS-001`).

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
# 1. Quick Static Checks (Run before committing)
# -------------------------------------------------------------
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy src migrations tests

# -------------------------------------------------------------
# 2. Fast Unit & Contract Suites (Zero database required)
# -------------------------------------------------------------
uv run --no-sync python -m pytest tests/unit tests/contract tests/architecture -q --tb=short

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
