# Checkpoint ExecPlan — P0 Post-Freeze Remediation W2-E (`W2-E1 + W2-E2`: `API-01..10`, `CLI-01..06`, `QA-02`, `QA-04..06`, `QA-08`, `QA-10`, `QA-11`; `W2-E3` Deferred): FastAPI Boundary/Error Hardening, CLI Reliability, Test/AST Coverage & Marker Lane

- **Checkpoint Identifier:** `checkpoint-p0-w2e-api-cli-qa-tooling`
- **Baseline Commit:** `f717123dc62a1cc0f9c11298b6e6b22e28dbcb9f` (`f717123` on `main`, sole parent `58a5a74d0f689a409de3582b7c4d84e317aea391`; incorporates committed W2-A `ADR 0011`, W2-C `ADR 0012`, W2-B `ADR 0013`, and W2-D1 `ADR 0014`)
- **Predecessor Design Reviews:**
  - `r01` (`2026-11-26`, `FAIL` — `4` blocking `W2E-DR-01`–`W2E-DR-04`, `1` non-blocking `W2E-DR-05`).
  - `r02` (`2026-11-26`, `PASS WITH NON-BLOCKING NOTES` — `0` blocking findings; `W2E-DR-01`–`W2E-DR-05` closed; `1` non-blocking observation `W2E-DR-06`).
  - `r03` (`2026-11-26`, **`PASS`** — `0` blocking findings, `0` notes; `W2E-DR-06` closed).
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`), [ADR 0005](../adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03`), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md) (P0 Early Code Freeze), [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md), [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md), [ADR 0013](../adr/0013-p0-w2b-plugin-security-hardening-acceptance.md), and [ADR 0014](../adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md)
- **Maintainer Authorization (`2026-11-27T00:01:13+07:00`):** Code Freeze Exception **GRANTED for `W2-E1 + W2-E2` ONLY** with approved decisions **`W2E-D1` (Option A)**, **`W2E-D2` (Option A)**, **`W2E-D3` (Option A)**, and **`W2E-D4` (Option A)**. **`W2-E3` (`W2E-D5`/`W2E-D6`) is EXPLICITLY DEFERRED** (zero edits to `pyproject.toml`, `scripts/verify.ps1`, `tests/unit/test_git_whitespace.py`, `.gitignore`, `.github/workflows/*`, `alembic.ini`).
- **Authorized Implemented Sub-Slices:**
  - **`W2-E1` (Clean-Overlay-Free Code Hardening — IMPLEMENTED & OFFLINE-VERIFIED):** `API-01..10`, `CLI-01..06`, narrow additive Core query methods (`dataset`, `plugin_management`, `evaluation`, `workflow`), and infrastructure readiness/root helpers (`infrastructure/{database,local_artifact_store}.py`).
  - **`W2-E2` (Clean-Overlay-Free QA, AST Guards & Test Coverage Hardening — IMPLEMENTED & OFFLINE-VERIFIED):** `QA-02`, `QA-04`, `QA-05`, `QA-06`, `QA-08`, `QA-10` (marker registration via `pytest_configure` + auto-tagging via `pytest_collection_modifyitems` in repository-root `conftest.py` per Coordinator Option 1 ruling), `QA-11`, `tests/_asgi_client.py`, `tests/unit/test_seed_demo.py`, `W2E-D4` Option A updates in `tests/unit/test_seed_secondary_detection.py` and `tests/unit/test_seed_primary_cv.py` (`CW-GAP-04`), and `tests/e2e/*` isolation & bound SQL.
  - **`W2-E3` (Dirty-Overlay-Gated Packaging, Runner, Hygiene & Offline CI YAML — EXPLICITLY DEFERRED):** `QA-01`, `QA-07`, `QA-10` (`pyproject.toml` marker mirrors), `REPO-04`, `REPO-05`, `REPO-08` (CI YAML & `alembic.ini:89`). Zero edits made to any `W2-E3` file.
- **Status:** **`READY_FOR_REVIEW`** (`W2-E1 + W2-E2` implementation and full offline verification completed atop `f717123`; zero PostgreSQL connections; zero Git staging/commit/push mutations; `SECURITY HOLD = ACTIVE`)

---

## Design Review Finding Remediation Tracker (`r01`–`r03` & Cross-Wave Closure)

| Finding ID | Origin & Severity | Remediation Status | Summary of Resolution |
| --- | :---: | :---: | --- |
| **`W2E-DR-01`** | `r01` (`BLOCKER`) | **CLOSED (`r02`/`r03`)** | Mandatory `pytest_configure(config)` registers `product`, `governance`, `slow`, and `deferred` via `config.addinivalue_line("markers", ...)`, making `W2-E2` 100% warning-free under `-W error` independently of deferred `W2-E3`. Placed at repository-root `conftest.py` per Coordinator Option 1 ruling (`2026-11-27`) to avoid `mypy src migrations tests` bare `"conftest"` collision with `tests/integration/conftest.py`. |
| **`W2E-DR-02`** | `r01` (`MAJOR`) | **CLOSED (`r02`/`r03`)** | Explicit cross-wave sequencing atop committed W2-B (`58a5a74`, `ADR 0013`) preserved active plugin refs (`primary_cv_v1_0_1`, `secondary_detection_v1_0_2`), legacy refs, isolated demo dataset dirs, and W2-B pre-write checks across `cli/seed.py`, `test_cli.py`, `test_seed_primary_cv.py`, `test_seed_secondary_detection.py`, and `test_primary_cv_plugin.py`. |
| **`W2E-DR-03`** | `r01` (`MAJOR`) | **CLOSED (`r02`/`r03`)** | Implemented all 3 hardening specs: (1) `check_database_readiness()` runs `SET TRANSACTION READ ONLY` + `SELECT 1` strictly before `alembic_version` (preventing PostgreSQL `InFailedSqlTransaction`) with injectable `session_factory` and guaranteed rollback/close; (2) `QualityGateConditionSchema.threshold` rejects `bool` via `mode="before"` validator + `allow_inf_nan=False` -> HTTP `422`; (3) `_atomic_write_bytes()` validates ancestor dirs and `target_path` via direct `os.lstat()`, opens `.tmp.<hex>` with `O_WRONLY \| O_CREAT \| O_EXCL \| _O_NOFOLLOW \| _O_BINARY` + `os.fstat()` `S_ISREG` + pre-`try:` cleanup. |
| **`W2E-DR-04`** | `r01` (`MAJOR`) | **CLOSED (`r02`/`r03`)** | Verified mandatory offline `python -B -m mypy --no-incremental` PASS (`0` errors across `src migrations tests` and `conftest.py`) without using blocked `.venv\Scripts\mypy.exe`; `W2-E3` `verify.ps1`/`test_git_whitespace.py` alignment remains explicitly deferred. |
| **`W2E-DR-05`** | `r01` (`NON-BLOCKING`) | **CLOSED (`r02`/`r03`)** | Layered `LocalArtifactStore.verify_root_accessible()` and `test_local_artifact_store.py` tests strictly additively atop committed W2-A (`ADR 0011`) and W2-D1 (`ADR 0014`). |
| **`W2E-DR-06`** | `r02` (`NON-BLOCKING`) | **CLOSED (`r03`)** | Zero literal host paths; additive layering atop committed W2-D1 (`f717123`, `ADR 0014`) across all shared Core repositories/services/store and `tests/unit/test_domain_validation_coordinator.py` / `test_workflow_orchestrator_and_stage.py` / `test_local_artifact_store.py`. |
| **`CW-GAP-02`** | Cross-Wave (`W2-D1` / `W2-E2`) | **CLOSED (`W2-E2`)** | Layered `AR-05` `domain_contract/` import purity guard (`sys.stdlib_module_names \| {"__future__", "pydantic"}`) cleanly atop committed W2-D1 updates in `tests/architecture/test_import_boundaries.py` without weakening any W2-D1 assertion. |
| **`CW-GAP-04`** | Cross-Wave (`W2-B` / `W2-E2`) | **CLOSED (`W2-E2`)** | Updated `tests/unit/test_seed_primary_cv.py` alongside `tests/unit/test_seed_secondary_detection.py` for `W2E-D4` Option A default `CREATED` workflow reuse + added `create_new_workflow=True` coverage while preserving all W2-B `1.0.1`/`1.0.2` assertions. |
| **`W2E-R01-01`** | Impl Review `r01` (`MAJOR`) | **CLOSED (`r02`)** | Added recursive finite-JSON sanitizer `_sanitize_validation_value()` in `src/ai_lifecycle/api/error_handlers.py` converting non-finite `float`s (`NaN`/`Infinity`/`-Infinity`) to strings so `handle_validation_error` returns strict RFC-8259 HTTP `422` `ErrorResponse` (never `500`); added 5-probe raw non-finite float ASGI test in `tests/unit/test_api_routes.py`. |
| **`W2E-R01-02`** | Impl Review `r01` (`MAJOR`) | **CLOSED (`r02`)** | Replaced `include_relative=False` bypass in `tests/architecture/test_import_boundaries.py` and `tests/architecture/test_p0_full_boundaries.py` with full dotted package resolution of relative `ast.ImportFrom` (`node.level > 0`, both `node.module is not None` and `node.module is None`, plus `<relative-escape>` marker) and added synthetic escape self-tests in both files. |
| **`W2E-R01-03`** | Impl Review `r01` (`MINOR`) | **CLOSED (`r02`)** | Updated ExecPlan lines `64`, `126`, and `201` to accurately cite `http.HTTPStatus.UNPROCESSABLE_ENTITY` (matching live `api/main.py:36`, `api/dependencies.py`, and `api/error_handlers.py`), refreshed `§14.1` outputs and `§14.2` SHA-256 manifest. |

---

## Definition of Ready Resolution (8 Elements per `docs/agent/task_execution_contract.md`)

| # | Element | Resolved Authoritative Evidence |
| --- | --- | --- |
| 1 | **Objective / expected outcome** | Implement and offline-verify authorized P0 sub-slices `W2-E1` (`API-01..10`, `CLI-01..06`) and `W2-E2` (`QA-02`, `QA-04..06`, `QA-08`, `QA-10` root `conftest.py` auto-markers, `QA-11`) atop committed `f717123` (`ADR 0011`–`0014`) without modifying any plugin package, database migration, or deferred `W2-E3` / dirty worktree file. |
| 2 | **Authoritative requirements** | [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Workflow State Model](../workflow-state-model.md), [Lifecycle Data Model](../lifecycle-data-model.md), [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md), [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md), [ADR 0013](../adr/0013-p0-w2b-plugin-security-hardening-acceptance.md), [ADR 0014](../adr/0014-p0-w2d1-core-security-concurrency-audit-acceptance.md), [PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), and [Review Contract](../agent/review_contract.md). |
| 3 | **Change boundary and exclusions** | **Implemented scope (`41` code/test files + promoted ExecPlan):** `W2-E1` (`23` modified files across `dataset`, `plugin_management`, `evaluation`, `workflow`, `infrastructure`, `api`, `cli`) and `W2-E2` (`3` created files `conftest.py`, `tests/_asgi_client.py`, `tests/unit/test_seed_demo.py` + `15` modified test files). **Strict exclusions preserved:** zero edits to `src/ai_lifecycle_plugins/*` (`8/8` packages), `migrations/*` (`9/9` revisions), `alembic.ini`, deferred `W2-E3` files (`pyproject.toml`, `scripts/verify.ps1`, `tests/unit/test_git_whitespace.py`, `.gitignore`, `.github/workflows/*`), `infrastructure/artifact_store.py`, `workflow/review.py`, `docs/current.md`, `docs/agent/*`, `docs/reviews/`, `docs/review-snapshots/`, `docs/adr/`, `README.md`, `docs/demo-guide.md`, `docs/technical-report.md`, `docs/testing.md`, `CHANGELOG.md`, `scripts/*`, all `15` pre-existing dirty tracked files, and all `5` untracked M3-010 files. |
| 4 | **Behavioral invariants / functional requirements** | (1) Zero `sqlalchemy` imports in `api/routers/` or `cli/`; all 4 list endpoints delegate to single-query bounded Core `*QueryService` methods (`1 <= limit <= 1000`, `0 <= offset <= 2_147_483_647`). (2) Zero client-input `ValueError` HTTP 500 leaks; all `78` Core exceptions + `StarletteHTTPException` + unhandled `Exception` map deterministically to `ErrorResponse`. (3) Negative outcomes (`VALIDATION_FAILED`, `GATE_FAILED`, `REJECTED`) return HTTP `200` and CLI exit `0`; technical `WorkflowState.FAILED` returns CLI exit `1`. (4) `LifecycleConfigRequest` enforces the 10-case preprocessing truth table. (5) `POST /review-tasks/{id}/decisions` enforces `require_role(actor, Role.REVIEWER)` before DB lookup; all `17` business `GET` routes require `Depends(get_current_actor)` (`W2E-D1` Option A); `/health` and `/ready` stay public; missing/malformed actor headers return HTTP `422` via `ErrorResponse` (`W2E-D3` Option A). (6) Core `*CommandService` owns atomic audit emission (`W2E-D2` Option A; zero duplicate router writes); `get_workflow_command_service` is decoupled from `get_orchestrator()`; read-only `GET`/`HEAD`/`OPTIONS` sessions roll back without commit. (7) `cli list-reviews` uses `json_object_value()`; `cli verify` checks `verify_root_accessible()` + `check_database_readiness()` (`SELECT 1` before `alembic_version == head`); `cli seed-demo` writes atomically/confined via direct `os.lstat()` + `O_CREAT \| O_EXCL \| _O_NOFOLLOW` and reuses `Dataset`/`DatasetVersion`/`CREATED` `Workflow` idempotently (`W2E-D4` Option A, `--new-workflow` opt-out); `cli provenance` emits ASCII-safe JSON (`cp1252`-safe). (8) All 4 AST boundary loopholes closed (`QA-04`, including `AR-05` `domain_contract/` purity and dynamic 5-real-plugin discovery). (9) Repo-root `conftest.py` registers markers in `pytest_configure(config)` so `-m product -W error` passes cleanly without editing `pyproject.toml`. |
| 5 | **Preconditions, dependencies and authorization boundary** | Committed baseline `f717123` (`ADR 0011`–`0014`) confirmed with clean `.git/index` (`0` staged); `r03` design review `PASS`; Maintainer Code Freeze Exception granted (`2026-11-27T00:01:13+07:00`) for `W2-E1 + W2-E2` ONLY (`W2E-D1`–`D4` Option A; `W2-E3` deferred); Coordinator Option 1 ruling (`2026-11-27`) approved repo-root `conftest.py`. |
| 6 | **Acceptance criteria** | Offline acceptance criteria `AC-W2E-01` through `AC-W2E-10` and `AC-W2E-12` all PASS offline (`AC-W2E-11` is explicitly deferred with `W2-E3`); PostgreSQL-dependent criteria `PG-W2E-01` through `PG-W2E-04` are explicitly `SKIPPED` offline pending separate DB target grant. |
| 7 | **Verification route** | Executed offline database-free route (`DATABASE_URL` unset, `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider -W error`): `ruff check --no-cache`, `ruff format --check --no-cache`, `mypy --no-incremental` (`src migrations tests` + `conftest.py`), `alembic heads`, `pytest tests/architecture tests/contract`, targeted 11-file W2-E unit suite, `-m product tests/unit` and `-m product`, subprocess `python -B -m ai_lifecycle.cli` smoke checks, SHA-256 preservation checks, `GOV-WS-001` byte hygiene & `git diff --check`, `graphify update .`, and `scripts/check_agent_state.py --json`. |
| 8 | **Review / completion requirements** | Independent post-implementation review by `@w2e-reviewer` required before review recording, Human Acceptance, `docs/current.md` handoff update, or local Git recording (`SECURITY HOLD = ACTIVE`). |

---

## 1. Objective and Finding Disposition Summary

All `32` Wave 2E audit findings are accounted for below against committed baseline `f717123`:

| Finding ID | Severity | Implemented / Final Disposition |
| --- | :---: | --- |
| **`API-01`** | MAJOR | **IMPLEMENTED (`W2-E1`)** — Removed all `sqlalchemy.text` & N+1 loops from `datasets.py`, `plugins.py`, `quality_gate_policies.py`; added bounded single-query `list_datasets`, `list_registrations`, `list_policies` (`ORDER BY <ts> ASC, id ASC LIMIT/OFFSET`). |
| **`API-02`** | MAJOR | **IMPLEMENTED (`W2-E1`)** — Eliminated all 5 client-input HTTP 500 leaks via typed Pydantic schemas/enums & FastAPI query types (`PluginCapability`, `ComparisonOperator` + bool/NaN guard, `CombinationRule`, `AuditEventType`, `NonBlankStr128` `target_type`). |
| **`API-03`** | MAJOR | **IMPLEMENTED (`W2-E1`)** — Wired `ModelLifecycleError` + all 6 subclasses (`TrainingRunNotFoundError`/`ModelVersionNotFoundError` -> 404; `TrainingConflictError`/`TrainingInputProvenanceError`/`ModelRegistrationNotEligibleError`/`DuplicateModelVersionError` -> 409) and `PluginVersionNotFoundError` -> 404 into `error_handlers.py`. |
| **`API-04`** | MAJOR | **IMPLEMENTED (`W2-E1`)** — Added strict `LifecycleConfigRequest` (`extra="forbid"`, `StrictBool`, 10-case truth table) in `api/schemas.py` and `api/routers/workflows.py`. |
| **`API-05`** | MAJOR | **IMPLEMENTED (`W2-E1`, `W2E-D1` Option A)** — Enforced `require_role(actor, Role.REVIEWER)` strictly before `get_review_task_detail()` in `POST /review-tasks/{id}/decisions` and required `Depends(get_current_actor)` on all `17` business `GET` routes (`/health` & `/ready` public). |
| **`API-06`** | MINOR | **IMPLEMENTED (`W2-E1`)** — Decoupled `get_workflow_command_service` from `get_orchestrator()` in `api/dependencies.py`. |
| **`API-07`** | MINOR | **IMPLEMENTED (`W2-E1`)** — Added `GET /review-tasks/{review_task_id}/detail`, `POST /quality-gate-policies/{policy_id}/disable`, `GET /workflows`, and sanitized public `GET /ready` (`26` -> `30` OpenAPI operations). |
| **`API-08`** | MINOR | **SATISFIED VIA COMMITTED W2-D1 `CORE-05` (`W2E-D2` Option A)** — Core `*CommandService` emits same-transaction `AuditEvent`s; FastAPI routers remain thin adapters with zero duplicate audit writes. |
| **`API-09`** | MINOR | **IMPLEMENTED (`W2-E1`, `W2E-D3` Option A)** — Enforced `NonBlankStr*` trimmed widths matching DB columns, mapped 5 plugin registration/artifact input errors to HTTP `422`, and retained HTTP `422` (`ErrorResponse` `HTTP_422`) for missing/malformed actor headers. |
| **`API-10`** | POLISH | **IMPLEMENTED (`W2-E1`)** — Attached `DEFAULT_ERROR_RESPONSES` (`ErrorResponse` + `int(http.HTTPStatus.UNPROCESSABLE_ENTITY)`) to all 7 routers, formatted `StarletteHTTPException` via `ErrorResponse`, and made `get_db_session(request)` roll back `GET`/`HEAD`/`OPTIONS` without commit. |
| **`CLI-01`** | MAJOR | **IMPLEMENTED (`W2-E1`)** — Replaced shallow `dict(t.metadata)` with `json_object_value(t.metadata)` in `cli/main.py`. |
| **`CLI-02`** | MAJOR | **IMPLEMENTED (`W2-E1`)** — Replaced `store.root.exists() or True` and direct `sqlalchemy.text` in `cli verify` with strictly read-only `LocalArtifactStore.verify_root_accessible()` and `check_database_readiness()` (`SELECT 1` before `alembic_version == head`), enforcing all 5 checks in `all_passed`. |
| **`CLI-03`** | MAJOR | **IMPLEMENTED (`W2-E1`, `W2E-D4` Option A)** — Preserved W2-B active refs (`primary_cv_v1_0_1`, `secondary_detection_v1_0_2`), isolated dirs, and pre-write validation; replaced `Session` with `DatabaseSession`; added direct-`os.lstat()` `_ensure_confined_demo_root`/`_ensure_confined_dir`/`_atomic_write_bytes`; added idempotent `Dataset`/`DatasetVersion`/`CREATED` `Workflow` reuse (`create_new_workflow: bool = False`, `--new-workflow` flag). |
| **`CLI-04`** | MINOR | **IMPLEMENTED (`W2-E1`)** — Replaced `view.model_dump_json(indent=2)` in `handle_provenance` with `json.dumps(view.model_dump(mode="json"), indent=2, ensure_ascii=True)` (immune to Windows `cp1252`/`cp437` `UnicodeEncodeError`). |
| **`CLI-05`** | MINOR | **IMPLEMENTED (`W2-E1`)** — `handle_run_workflow` returns exit `1` on `WorkflowState.FAILED` (exit `0` on negative business outcomes) using least-privilege `Role.ML_ENGINEER`; `handle_submit_review` defaults to distinct `DEFAULT_REVIEWER_ACTOR_ID = 22222222-...`; `list-reviews --limit` validates `1..1000`. |
| **`CLI-06`** | POLISH | **IMPLEMENTED (`W2-E1`)** — `handle_provenance` raises `ValueError` on missing target flags; `seed_primary_cv` tags `"domain": plug.metadata.domain_type`; `seed_demo()` raises `ValueError` on unsupported domain strings. |
| **`QA-02`** | MAJOR | **IMPLEMENTED (`W2-E2`)** — Full `30/30` OpenAPI endpoint coverage and `100%` `error_handlers.py` branch coverage in `tests/unit/test_api_routes.py` and `tests/unit/test_api_app.py`. |
| **`QA-03`** | MAJOR | **COMPLETED IN COMMITTED W2-B (`ADR 0013`)** — Preserved untouched (`src/ai_lifecycle_plugins/*` and `tests/contract/test_real_domain_plugins_contract.py` unchanged). |
| **`QA-04`** | MAJOR | **IMPLEMENTED (`W2-E2`, `CW-GAP-02`)** — Closed all 4 AST loopholes in `test_p0_full_boundaries.py` & `test_import_boundaries.py`: zero `sqlalchemy` in `api/routers/` & `cli/`; dynamic 5-real-plugin discovery (`ast.Compare`/`MatchValue`/`Dict`, excluding demo dirs from `domain_type="test"`); `sys.stdlib_module_names` allowlist for plugins; `AR-05` `domain_contract/` purity allowing only stdlib + `pydantic` + internal `domain_contract`. |
| **`QA-05`** | MAJOR | **IMPLEMENTED (`W2-E2`)** — Added `tests/unit/test_seed_demo.py`, CLI subprocess & `cp1252` tests in `test_cli.py`, and `tmp_path` artifact isolation + subprocess CLI + 409/500/`GATE_FAILED`/`REJECTED` assertions in `tests/e2e/test_api_and_cli_e2e.py`. |
| **`QA-06`** | MAJOR | **IMPLEMENTED (`W2-E2`)** — Expanded `tests/unit/test_database_target_guard.py` to `100%` of `tests/integration/` (`16/16`) and `tests/e2e/` (`2/2` + `conftest.py`), and hardened `tests/e2e/conftest.py` with `configured_test_target()` + cache clearing. |
| **`QA-08`** | MINOR | **IMPLEMENTED (`W2-E2`)** — Additively extended `tests/unit/test_domain_validation_coordinator.py` (atop W2-D1), added unpatched real `_step_start` & bounded query tests in `tests/unit/test_workflow_orchestrator_and_stage.py`, and added `verify_root_accessible()` + 8-thread `ThreadPoolExecutor` collision tests in `tests/unit/test_local_artifact_store.py`. |
| **`QA-09`** | MINOR | **ISOLATED NON-DESTRUCTIVELY (`W2-E2`)** — Deferred cloud/GCS test files remain untouched and tagged `@pytest.mark.deferred` via repository-root `conftest.py`, keeping `-m product` clean without deleting files. |
| **`QA-10`** | MINOR | **IMPLEMENTED FOR `W2-E2` (Markers); `W2-E3` Mirrors Deferred** — Repository-root `conftest.py` registers `product`, `governance`, `slow`, and `deferred` via `pytest_configure(config)` and auto-tags via `pytest_collection_modifyitems`; `pyproject.toml` and `scripts/verify.ps1` edits remain deferred in `W2-E3`. |
| **`QA-11`** | POLISH | **IMPLEMENTED (`W2-E2`)** — Consolidated shared `tests/_asgi_client.py`, expanded `tests/unit/test_api_app.py` (`30/30` ops + OpenAPI `ErrorResponse`), removed dead line `tests/unit/test_primary_cv_plugin.py:192`, and converted `tests/e2e/test_p0_lifecycle_scenarios.py:503,769,792` SQL to bound parameters. |
| **`QA-01`, `QA-07`, `REPO-04`, `REPO-05`, `REPO-08`** | MAJOR–POLISH | **EXPLICITLY DEFERRED (`W2-E3`: `W2E-D5`/`W2E-D6`)** — Zero edits to `pyproject.toml`, `scripts/verify.ps1`, `tests/unit/test_git_whitespace.py`, `.gitignore`, `.github/workflows/*`, `alembic.ini`; docs reconciled separately in W2-C (`ADR 0012`). |
| **`REPO-06`, `REPO-07`** | MINOR | **NON-MUTATING / DEFERRED GOVERNANCE BACKLOG** — Immutable review records/snapshots and `scripts/check_agent_state.py` remain untouched. |

---

## 2. Baseline, Preservation & Cross-Wave Alignment

- **Committed Baseline:** `main` at `f717123dc62a1cc0f9c11298b6e6b22e28dbcb9f` (`f717123`, sole parent `58a5a74d0f689a409de3582b7c4d84e317aea391`).
- **Security & Remote Boundary:** `SECURITY HOLD = ACTIVE`; `git remote -v` empty; `.git/index` clean (`0` staged); zero Git write commands executed.
- **Cross-Wave Alignment Verified Live:**
  - **W2-A (`ADR 0011`) & W2-D1 (`ADR 0014`):** All additive query methods (`dataset`, `plugin_management`, `evaluation`, `workflow`), `LocalArtifactStore.verify_root_accessible()`, `tests/unit/test_domain_validation_coordinator.py`, `tests/unit/test_local_artifact_store.py`, `tests/unit/test_workflow_orchestrator_and_stage.py`, and `tests/architecture/test_import_boundaries.py` (`CW-GAP-02`) layer cleanly atop `f717123` without reverting a single W2-A or W2-D1 fix.
  - **W2-B (`ADR 0013`):** All `8` plugin packages under `src/ai_lifecycle_plugins/*` have zero diffs (`0` hash drift); `cli/seed.py` preserves W2-B active refs (`primary_cv_v1_0_1`, `secondary_detection_v1_0_2`), legacy refs, isolated demo directories, and pre-write validation; `tests/unit/test_seed_primary_cv.py` (`CW-GAP-04`) and `tests/unit/test_seed_secondary_detection.py` align with `W2E-D4` Option A while keeping all W2-B assertions intact.
  - **Pre-Existing Dirty Worktree & Untracked Files Preserved:** All `15` pre-existing dirty tracked files (`.gitignore`, `AGENTS.md`, `docs/agent/continuous_execution.md`, `docs/agent/review_loop.md`, `docs/current.md`, `docs/plans/checkpoint-4.2b-cloud-artifactstore.md`, `docs/plans/checkpoint-wp05-hardening-demo-report.md`, `docs/plans/git-recording-evidence-retention.md`, `pyproject.toml`, `scripts/check_agent_state.py`, `scripts/verify.ps1`, `tests/unit/test_agent_state.py`, `tests/unit/test_cloud_artifact_restart_fixture.py`, `tests/unit/test_exact_candidate.py`, `uv.lock`) are byte-for-byte identical to baseline SHA-256; all `9` Alembic revisions (`migrations/*`, head `d83e5a17c402`) and all `5` untracked M3-010 GCS files remain untouched.

---

## 3. Architectural & Technical Design Summary (`W2-E1 + W2-E2`)

```mermaid
flowchart LR
    HTTP["FastAPI Routers (0 SQLAlchemy)"] --> DI["API Dependencies (Single Session / Request)"]
    CLI["Argparse CLI (0 SQLAlchemy)"] --> QS["Core Query Services (Bounded Single-Query Lists)"]
    HTTP --> QS
    HTTP --> CS["Core Command Services (W2-D1 Atomic Audit/Tx)"]
    CLI --> CS
    HTTP --> ERR["Centralized Error Handlers (All 78 Core Errors + ErrorResponse)"]
    HTTP --> READY["Infrastructure check_database_readiness (READ ONLY + Alembic Head)"]
    CLI --> READY
    CLI --> STORE["LocalArtifactStore.verify_root_accessible (Read-Only Direct os.lstat)"]
    QS --> REPO["Module Repositories (ORDER BY ts ASC, id ASC LIMIT/OFFSET)"]
    CS --> REPO
```

1. **Bounded Single-Query Module List & Lookup Services (`API-01`, `API-07`, `CLI-03`):**
   - `DatasetRepository` / `DatasetQueryService`: `list_datasets(limit, offset)`, `find_dataset_by_name(name)`, `find_dataset_version_by_content(dataset_id, manifest_ref, content_identity)`.
   - `PluginRegistrationRepository` / `PluginRegistryQueryService`: `list_registrations(limit, offset)`.
   - `QualityGatePolicyRepository` / `QualityGatePolicyQueryService`: `list_policies(limit, offset)`.
   - `WorkflowRepository` / `WorkflowQueryService`: `list_workflows(limit, offset, state=None)`, `find_created_matching(...)`.
   - All `list_*` services reject `bool` (`type(...) is not int`) and enforce `1 <= limit <= 1000`, `0 <= offset <= 2_147_483_647`.
2. **Infrastructure Readiness & Root Verification (`CLI-02`, `API-07`):**
   - `src/ai_lifecycle/infrastructure/database.py`: exports `type DatabaseSession = Session`, `clear_database_caches()`, `DatabaseReadinessResult`, `get_expected_alembic_heads()`, and `check_database_readiness()` (runs `SET TRANSACTION READ ONLY` + `SELECT 1` strictly before `SELECT version_num FROM alembic_version`, with guaranteed `rollback()`/`close()` and sanitized errors).
   - `src/ai_lifecycle/infrastructure/local_artifact_store.py`: exports strictly read-only `verify_root_accessible()` delegating to W2-A `_verify_existing_root()` + `os.scandir()` (+ POSIX `os.access(..., os.W_OK)`).
3. **FastAPI Boundary, Auth, DI & Error Hardening (`API-02..10`, `W2E-D1`–`D3`):**
   - `api/schemas.py`: `NonBlankStr*`, `QualityGateConditionSchema` (symbolic aliases + canonical `ComparisonOperator`, `mode="before"` validator rejecting `bool` on `threshold` + `allow_inf_nan=False`), `LifecycleConfigRequest` (`extra="forbid"`, `StrictBool`, 10-case truth table), `ReadinessResponse`, `ErrorResponse`.
   - `api/error_handlers.py`: maps all `78` Core exceptions (`ModelLifecycleError` + 6 subclasses, `PluginVersionNotFoundError`, 5 plugin input 422s, all 7 domain base fallbacks), `StarletteHTTPException` (`HTTP_<code>`), and sanitized `500` to `ErrorResponse`.
   - `api/dependencies.py`: `get_db_session(request: Request)` rolls back `GET`/`HEAD`/`OPTIONS` and commits mutating HTTP methods; `get_workflow_command_service` decoupled from `get_orchestrator()`; added `get_readiness_checker()`.
   - `api/main.py` & 7 routers: `DEFAULT_ERROR_RESPONSES` (using stdlib `http.HTTPStatus.UNPROCESSABLE_ENTITY`, zero Starlette deprecation warnings), public `GET /ready`, all `17` business `GET` routes requiring `Depends(get_current_actor)`, `POST /review-tasks/{id}/decisions` calling `require_role(actor, Role.REVIEWER)` strictly before `get_review_task_detail()`, zero `sqlalchemy` imports, zero duplicate audit writes.
4. **CLI Hardening (`CLI-01..06`, `W2E-D4`):**
   - `cli/main.py`: `json_object_value()` in `list-reviews`, read-only `verify_root_accessible()` + `check_database_readiness()` in `verify` (zero `sqlalchemy`), ASCII-safe `json.dumps(view.model_dump(mode="json"), indent=2, ensure_ascii=True)` in `provenance`, `ValueError` on missing provenance target flags, exit `1` on `WorkflowState.FAILED` (exit `0` on negative business outcomes), least-privilege `Role.ML_ENGINEER`, distinct `DEFAULT_REVIEWER_ACTOR_ID`, `_bounded_limit` (`1..1000`), and `--new-workflow` flag.
   - `cli/seed.py`: `DatabaseSession` typing (zero `sqlalchemy`), direct-`os.lstat()` confined directory/file validation + atomic `O_CREAT | O_EXCL | _O_NOFOLLOW` `_atomic_write_bytes()`, idempotent `Dataset`/`DatasetVersion`/`CREATED` `Workflow` reuse (`create_new_workflow: bool = False`), `"domain": plug.metadata.domain_type`, and `ValueError` on unsupported domain.
5. **QA, AST Guards & Repository-Root `conftest.py` (`QA-02`, `QA-04..06`, `QA-08`, `QA-10`, `QA-11`):**
   - Repository-root `conftest.py` (approved per Coordinator Option 1 ruling `#183`): inserts `tests/` into `sys.path`, registers `product`, `governance`, `slow`, and `deferred` via `pytest_configure(config)`, and auto-tags test modules via `pytest_collection_modifyitems(items)` so `-m product -W error` passes cleanly without editing deferred `pyproject.toml`, while keeping `mypy --no-incremental src migrations tests` free of bare `"conftest"` collision with `tests/integration/conftest.py`.
   - Shared `tests/_asgi_client.py` (supports `raise_server_exceptions: bool = True`); `tests/architecture/{test_p0_full_boundaries,test_import_boundaries}.py` (`QA-04`, `AR-05`, dynamic 5-real-plugin discovery); `tests/unit/test_api_app.py` (`30/30` ops + OpenAPI `ErrorResponse`); `tests/unit/test_api_routes.py` (`30/30` routes + `100%` `error_handlers.py`); `tests/unit/test_cli.py`, `tests/unit/test_seed_demo.py`, `tests/unit/test_seed_primary_cv.py` (`CW-GAP-04`), `tests/unit/test_seed_secondary_detection.py`; `tests/unit/test_database_target_guard.py` (`16/16` integration + `2/2` E2E); `tests/unit/test_domain_validation_coordinator.py`, `tests/unit/test_workflow_orchestrator_and_stage.py`, `tests/unit/test_local_artifact_store.py`, `tests/unit/test_primary_cv_plugin.py`; `tests/e2e/{conftest,test_api_and_cli_e2e,test_p0_lifecycle_scenarios}.py`.

---

## 4. Milestones

- [x] **`M0`–`M0-R3` — Read-Only Audit, Design Reviews `r01`–`r03` (`PASS`) & Maintainer Authorization (`2026-11-26` / `2026-11-27`):** Obtained `r03` zero-note design sign-off, Maintainer decisions `W2E-D1`–`W2E-D4` (Option A), explicit deferral of `W2-E3` (`W2E-D5`/`W2E-D6`), and Code Freeze Exception for `W2-E1 + W2-E2` ONLY.
- [x] **`M1` — `W2-E1` Implementation (`2026-11-27`):** Implemented `API-01..10` and `CLI-01..06` across `23` files atop committed `f717123` (`ADR 0011`–`0014`).
- [x] **`M2` — `W2-E2` Implementation (`2026-11-27`):** Implemented `QA-02`, `QA-04..06`, `QA-08`, `QA-10` (repo-root `conftest.py` per Coordinator Option 1 ruling), and `QA-11` across `18` test/config files (`3` created, `15` modified).
- [ ] **`M3` — `W2-E3` Implementation (EXPLICITLY DEFERRED):** Deferred by Maintainer authorization (`W2E-D5`/`W2E-D6`); zero `W2-E3` files modified.
- [x] **`M4` — Full Offline Verification & Stop at `READY_FOR_REVIEW` (`2026-11-27`):** Executed complete offline static, type, architecture, contract, unit, CLI smoke, preservation, hygiene, `graphify update .`, and `check_agent_state.py --json` verification (`0` PostgreSQL connections, `0` Git mutations).

---

## 5. Acceptance Criteria Status (`W2-E1 + W2-E2`)

### 5.1 Offline Acceptance Criteria

| ID | Status | Executed Proof |
| --- | :---: | --- |
| **`AC-W2E-01`** | **PASS** | Zero `sqlalchemy` imports in `api/routers/` & `cli/` verified by `tests/architecture/test_p0_full_boundaries.py`; bounded single-query list services verified in `test_api_routes.py` and `test_workflow_orchestrator_and_stage.py`. |
| **`AC-W2E-02`** | **PASS** | All 5 `API-02` client-input 422 regressions, `bool`/`NaN` threshold rejection, all `78` Core exceptions (`ModelLifecycleError` + 6 subclasses, `PluginVersionNotFoundError`, 5 plugin input 422s, 7 base catch-alls), `StarletteHTTPException`, and sanitized `500` verified in `test_api_routes.py`. |
| **`AC-W2E-03`** | **PASS** | Complete 10-case `LifecycleConfigRequest` truth table verified in `test_api_routes.py`. |
| **`AC-W2E-04`** | **PASS** | Non-`REVIEWER` 403 before DB lookup (`get_review_task_detail.assert_not_called()`) and all `17` business `GET` auth checks (`W2E-D1` Option A, `/health` & `/ready` public) verified in `test_api_routes.py`; 5 E2E GET headers updated in `test_api_and_cli_e2e.py`. |
| **`AC-W2E-05`** | **PASS** | `get_workflow_command_service` DI decoupling (0 `get_orchestrator` calls), read-only `GET` rollback vs `POST` commit, `30/30` OpenAPI operations, `ErrorResponse` in `components.schemas`, and `GET /ready` `200`/`503` verified in `test_api_app.py` and `test_api_routes.py`. |
| **`AC-W2E-06`** | **PASS** | `list-reviews` nested `MappingProxyType`, `cp1252` Vietnamese Unicode `provenance`, `ValueError` on missing flags, `run-workflow` exit `1` on `FAILED` vs `0` on negative outcomes with `Role.ML_ENGINEER`, `DEFAULT_REVIEWER_ACTOR_ID`, and `--limit 1..1000` verified in `test_cli.py` and CLI subprocess smoke. |
| **`AC-W2E-07`** | **PASS** | Strictly read-only `verify_root_accessible()`, `SELECT 1`-first `check_database_readiness()`, pre-write plugin/policy validation, direct-`os.lstat()` + `O_CREAT \| O_EXCL \| _O_NOFOLLOW` `_atomic_write_bytes()`, `W2E-D4` Option A idempotent `Dataset`/`DatasetVersion`/`CREATED` `Workflow` reuse + `--new-workflow`, `"domain": plug.metadata.domain_type`, and invalid-domain `ValueError` verified in `test_cli.py`, `test_seed_demo.py`, `test_seed_primary_cv.py`, `test_seed_secondary_detection.py`, and `test_local_artifact_store.py`. |
| **`AC-W2E-08`** | **PASS** | All 4 AST loopholes + relative-import parent-escape resolution (`W2E-R01-02`) closed and verified (`62 passed` in `tests/architecture tests/contract` under `-W error`, including dynamic 5-real-plugin discovery and `AR-05` `domain_contract/` purity). |
| **`AC-W2E-09`** | **PASS** | `30/30` endpoints, `100%` `error_handlers.py` (including raw non-finite float `NaN`/`Infinity`/`-Infinity` -> `422` strict RFC-8259 JSON per `W2E-R01-01`), CLI subprocess tests, `test_seed_demo.py`, additive `test_domain_validation_coordinator.py`, real `_step_start`, 8-thread `LocalArtifactStore` collision, shared `tests/_asgi_client.py`, dead-line removal, and bound E2E SQL all verified. |
| **`AC-W2E-10`** | **PASS** | `16/16` integration + `2/2` E2E DB target guard coverage verified in `test_database_target_guard.py`; repo-root `conftest.py` enables warning-free `-m product -W error` (`1308 passed, 1 skipped` in `tests/unit`; `1370 passed, 1 skipped` repo-wide) without modifying `pyproject.toml`. |
| **`AC-W2E-11`** | **DEFERRED (`W2-E3`)** | Explicitly deferred per Maintainer decision (`W2E-D5`/`W2E-D6`); zero edits to `pyproject.toml`, `scripts/verify.ps1`, `tests/unit/test_git_whitespace.py`, `.gitignore`, `.github/workflows/*`, `alembic.ini`. |
| **`AC-W2E-12`** | **PASS** | `ruff check`, `ruff format --check`, `mypy --no-incremental` (`src migrations tests` + `conftest.py`), `alembic heads`, `tests/architecture tests/contract`, targeted + `-m product` unit suites (`-W error`), `GOV-WS-001` byte hygiene, `git diff --check` on W2-E paths, `15/15` dirty file + `8/8` plugin + `9/9` migration preservation, `graphify update .`, and `scripts/check_agent_state.py --json` all PASS. |

### 5.2 PostgreSQL-Dependent Verification Criteria (`SKIPPED` Offline)

`PG-W2E-01` (`tests/e2e/test_api_and_cli_e2e.py`), `PG-W2E-02` (`tests/e2e/test_p0_lifecycle_scenarios.py`), `PG-W2E-03` (service pagination/readiness integration), and `PG-W2E-04` (`alembic current`/`check` & DB-gated `verify.ps1`) remain **`SKIPPED`** offline (`DATABASE_URL` unset; zero PostgreSQL connections attempted).

---

## 6. Migration and Recovery

- **Zero schema or Alembic migration changes:** Head remains `d83e5a17c402`; all `9/9` migration revisions and all `8/8` plugin packages are byte-for-byte unchanged.
- **Recovery / Rollback:** Purely code/test-level revert; zero database downgrade required.

---

## 7. Decision Log (Finalized for `W2-E1 + W2-E2`)

| ID | Status | Recorded Decision & Applied Implementation |
| --- | :---: | --- |
| **`W2E-D1`** | **ACCEPTED (Option A)** | Require `Depends(get_current_actor)` on all `17` business `GET` routes (`/health` & `/ready` public), enforce `require_role(actor, Role.REVIEWER)` strictly before DB lookup in `POST /review-tasks/{id}/decisions`, and update the `11` test calls (`test_api_routes.py`: 6; `test_api_and_cli_e2e.py`: 5). |
| **`W2E-D2`** | **ACCEPTED (Option A)** | Core `*CommandService` (committed in W2-D1 `ADR 0014` `CORE-05`) owns atomic same-transaction `AuditEvent` emission; FastAPI routers stay thin adapters with zero duplicate audit writes. |
| **`W2E-D3`** | **ACCEPTED (Option A)** | Retain HTTP `422` for missing/malformed `X-Actor-Id`/`X-Actor-Roles` headers (formatted via `ErrorResponse` with `error_code: "HTTP_422"`). |
| **`W2E-D4`** | **ACCEPTED (Option A)** | `cli seed-demo` idempotently reuses `Dataset`, `DatasetVersion`, `PluginRegistration`, `QualityGatePolicy`, and an existing matching `CREATED` `Workflow` by default (`create_new_workflow: bool = False`, CLI `--new-workflow` flag); updated `test_seed_secondary_detection.py` and `test_seed_primary_cv.py` (`CW-GAP-04`) and added `create_new_workflow=True` tests. |
| **`W2E-D5`** | **DEFERRED (`W2-E3`)** | Deferred with `W2-E3`; zero edits to `scripts/verify.ps1`, `tests/unit/test_git_whitespace.py`, `.github/workflows/*`. |
| **`W2E-D6`** | **DEFERRED (`W2-E3`)** | Deferred with `W2-E3`; zero edits to `pyproject.toml`, `.gitignore`, `alembic.ini`, `uv.lock`. |
| **`W2E-C1`** | **APPROVED (Option 1)** | Coordinator ruling (`2026-11-27`): place `QA-10` root pytest marker registration & auto-tagging hook at repository-root `conftest.py` (deleting `tests/conftest.py`) so `mypy --no-incremental src migrations tests` exits `0` without bare `"conftest"` collision against `tests/integration/conftest.py` while `pyproject.toml` remains untouched under deferred `W2-E3`. |

---

## 8. Progress Log & Surprises / Discoveries

### Progress
- `2026-11-26` — Completed read-only audit and design reviews `r01`–`r03` (`PASS`, `0` blocking, `0` notes).
- `2026-11-27` — Received Maintainer decisions (`W2E-D1`–`D4` Option A; `W2-E3` deferred) and Code Freeze Exception for `W2-E1 + W2-E2` ONLY; waited for `W2-D1` commit `f717123` (`ADR 0014`) before making any edit.
- `2026-11-27` — Implemented all `23` `W2-E1` source files and `18` `W2-E2` test/config files, resolved the `conftest.py` mypy collision cleanly via Coordinator Option 1 ruling (`conftest.py` at repo root), executed full offline verification, ran `graphify update .`, verified `scripts/check_agent_state.py --json`, and promoted this ExecPlan to `READY_FOR_REVIEW`.

- `2026-11-27` — Remediated all `3` `r01` implementation review findings (`W2E-R01-01` finite-JSON validation error sanitizer, `W2E-R01-02` relative-import resolution in AST guards, `W2E-R01-03` ExecPlan factual parity), re-ran complete offline verification (`ruff`, `mypy`, `pytest -W error`, `-m product`, `graphify update .`, standalone `scripts/check_agent_state.py --json`), and re-submitted for independent `r02` review.

### Surprises & Discoveries
1. **Mypy `Duplicate module named "conftest"` when `tests/conftest.py` coexists with `tests/integration/conftest.py`:** Because `tests/` and `tests/integration/` intentionally omit `__init__.py` (so `database_target_guard`, `test_agent_state`, `_asgi_client`, etc. remain top-level imports) and `pyproject.toml` is excluded under deferred `W2-E3`, placing `conftest.py` inside `tests/` caused `mypy src migrations tests` to exit `2` (`Duplicate module named "conftest"`), whereas `tests/__init__.py` or `--explicit-package-bases` broke 26–29 untouched test imports. Placing the root marker hook at repository-root `conftest.py` (Coordinator Option 1 ruling) keeps pytest auto-loading identical for all `tests/*`, leaves `pyproject.toml` and `scripts/verify.ps1` untouched, and yields `0` mypy errors across both `src migrations tests` (`232` files) and `conftest.py` (`1` file).
2. **Starlette `HTTP_422_UNPROCESSABLE_ENTITY` deprecation under `-W error`:** Using stdlib `http.HTTPStatus.UNPROCESSABLE_ENTITY` (`int(HTTPStatus.UNPROCESSABLE_ENTITY)` in `api/main.py:36`, `api/dependencies.py`, and `api/error_handlers.py`) avoids `StarletteDeprecationWarning` under strict `-W error`.
3. **Windows unprivileged symlink test:** `tests/unit/test_local_artifact_store.py:301` skips cleanly (`1 skipped`) when the Windows host denies unprivileged symlink creation, while direct-`os.lstat()` junction/symlink confinement logic is also unit-tested via mocked `os.lstat` results across `test_local_artifact_store.py` and `test_seed_demo.py`.

---

## 14. Executed Offline Verification Results & Exact Artifact Manifest

### 14.1 Executed Offline Verification Commands (`2026-11-27`, `DATABASE_URL` Unset, `PYTHONDONTWRITEBYTECODE=1`)

| # | Check / Command | Exit Code | Result | Observed Output Summary |
| :---: | --- | :---: | :---: | --- |
| 1 | `uv run --no-sync python -B -m ruff check --no-cache conftest.py src tests migrations scripts` | `0` | **PASS** | `All checks passed!` |
| 2 | `uv run --no-sync python -B -m ruff format --check --no-cache conftest.py src tests migrations scripts` | `0` | **PASS** | `244 files already formatted` |
| 3 | `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2e_mypy" src migrations tests` | `0` | **PASS** | `Success: no issues found in 232 source files` |
| 4 | `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2e_mypy_root" conftest.py` | `0` | **PASS** | `Success: no issues found in 1 source file` |
| 5 | `uv run --no-sync python -B -m alembic heads` | `0` | **PASS** | `d83e5a17c402 (head)` |
| 6 | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture tests/contract -q` | `0` | **PASS** | `62 passed in 14.76s` |
| 7 | Targeted 11-file W2-E unit suite (`-p no:cacheprovider -W error`) | `0` | **PASS** | `405 passed, 1 skipped in 78.53s` (host unprivileged symlink skip at `test_local_artifact_store.py:301`) |
| 8 | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product tests/unit -q` | `0` | **PASS** | `1308 passed, 1 skipped, 704 deselected in 116.14s` (zero marker warnings without `pyproject.toml`) |
| 9 | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -m product -q` | `0` | **PASS** | `1370 passed, 1 skipped, 956 deselected in 80.05s` |
| 10 | Subprocess CLI smoke (`python -B -m ai_lifecycle.cli --help`, `list-reviews --limit 0`, `provenance`) | `0` / `2` / `2` | **PASS** | `--help` exit `0`; invalid bounds / missing flags cleanly rejected with exit `2` |
| 11 | Preservation & byte hygiene (`GOV-WS-001`, `git diff --check` on W2-E paths, `15/15` dirty files, `8/8` plugins, `9/9` migrations, `.git/index`, `git remote -v`) | `0` | **PASS** | `0` hygiene errors across all `41` W2-E files; `0` preservation mismatches; `0` staged files; `0` remotes; `HEAD == f717123dc62a1cc0f9c11298b6e6b22e28dbcb9f` |
| 12 | `graphify update .` | `0` | **PASS** | Knowledge graph refreshed cleanly |
| 13 | `uv run --no-sync python -B scripts/check_agent_state.py --json` | `0` | **PASS** | Executed standalone after ExecPlan promotion; confirmed `status == "PASS"`, `0` errors |
| 14 | Live PostgreSQL suites (`tests/integration/*`, `tests/e2e/*`, `alembic current`/`check`, DB-gated `scripts/verify.ps1`) | — | **SKIPPED** | Offline boundary enforced (`DATABASE_URL` unset; zero PostgreSQL connections attempted) |

### 14.2 Exact `W2-E1 + W2-E2` File Manifest (`41` Code & Test Files, Excluding This ExecPlan)

| # | Slice | Action | Path | Bytes | SHA-256 |
| :---: | :---: | :---: | --- | ---: | --- |
| 1 | `W2-E1` | Modified | `src/ai_lifecycle/dataset/repository.py` | 6,159 | `76df46ab10a6b4ff975060f5ce4c4fb4ba4fab106bdd4db9df0bfa3e37cb8131` |
| 2 | `W2-E1` | Modified | `src/ai_lifecycle/dataset/service.py` | 18,169 | `b1cd3c5c9a96bf75eb8d7f06ed10d89af3f62be741efb02c53e5f1beffff6ee9` |
| 3 | `W2-E1` | Modified | `src/ai_lifecycle/plugin_management/repository.py` | 2,107 | `ce2958df0aff292bf146e23d5e99d2f7550eedb596acf7e2e4c62b43abcfe14d` |
| 4 | `W2-E1` | Modified | `src/ai_lifecycle/plugin_management/service.py` | 8,641 | `27cf0892e183b4bb509f4d51c925f9da428cbf12d72073ba499b3a7bdcc090d7` |
| 5 | `W2-E1` | Modified | `src/ai_lifecycle/evaluation/repository.py` | 6,363 | `e90bc9ffa4fb70157338049f593ce6592889c48a41bbd512d524a1bb0970a703` |
| 6 | `W2-E1` | Modified | `src/ai_lifecycle/evaluation/service.py` | 22,471 | `0bbb8892c820a331b6b8151a1a6b496f3575ade7504d8a3453b4c7f51ea0c098` |
| 7 | `W2-E1` | Modified | `src/ai_lifecycle/workflow/repository.py` | 3,174 | `c2c5af6160fd22786ce83e5d66e8cf454f1b928ea537af9013a01753fdcf3d91` |
| 8 | `W2-E1` | Modified | `src/ai_lifecycle/workflow/service.py` | 37,814 | `dfee538d494244b4258b32521cba3a8739fb255e80f0dec1c9d453cf1361b3d6` |
| 9 | `W2-E1` | Modified | `src/ai_lifecycle/infrastructure/database.py` | 5,665 | `090a44cbaf11a4b5d7b7ac0e335c45d121c9b048390cfbb1726751f7d6b4a057` |
| 10 | `W2-E1` | Modified | `src/ai_lifecycle/infrastructure/local_artifact_store.py` | 68,585 | `d53dadd6247c3e2366794a380d3fd166097afdab394db71bf8562c894fa0249a` |
| 11 | `W2-E1` | Modified | `src/ai_lifecycle/api/main.py` | 3,682 | `77217a22f3873b5dad8a0d312ba2d08775e2dcf6ce67679f48c99ffdecfbeccc` |
| 12 | `W2-E1` | Modified | `src/ai_lifecycle/api/dependencies.py` | 7,511 | `8693cee7d8270db06f911474537fc9f0a81ca482fc30f929826fbd6b6cf04f84` |
| 13 | `W2-E1` | Modified | `src/ai_lifecycle/api/error_handlers.py` | 11,761 | `5146a2250c1c6aa287a8780f5ff8d2222abe6109bd006a49d9cdf0208c082aac` |
| 14 | `W2-E1` | Modified | `src/ai_lifecycle/api/schemas.py` | 6,286 | `d6ada432e53bde7a4764eaf38041caec0dca5c67c180fa50103ef7b642c25f5e` |
| 15 | `W2-E1` | Modified | `src/ai_lifecycle/api/routers/datasets.py` | 2,456 | `e85cec8790d54d979b2e639477de425fde1644544ea7686c45130544fccdf105` |
| 16 | `W2-E1` | Modified | `src/ai_lifecycle/api/routers/dataset_versions.py` | 1,962 | `b10e605bfc5809faf4c6e7e791913c23d7ee8b5a2febc7c023765e97c85cc847` |
| 17 | `W2-E1` | Modified | `src/ai_lifecycle/api/routers/plugins.py` | 3,803 | `6a511c5be535e40bac55bce8a0fb78b6fb0d1ffdf2b0885594d5d99137e67c86` |
| 18 | `W2-E1` | Modified | `src/ai_lifecycle/api/routers/quality_gate_policies.py` | 3,608 | `8893437aaf54da0a8488e85d6ae4305eb765be5b56309cc3d60f8d860d8b80da` |
| 19 | `W2-E1` | Modified | `src/ai_lifecycle/api/routers/workflows.py` | 4,671 | `ce694b6e4b7f29a72234400739676ca1fbfa85091967ab64f5b00cd25f780bd8` |
| 20 | `W2-E1` | Modified | `src/ai_lifecycle/api/routers/review_tasks.py` | 3,770 | `76a26acf6551b5d07887983bd5eff06b31673bcc5d93f7b87f0d09a5e6e24fb5` |
| 21 | `W2-E1` | Modified | `src/ai_lifecycle/api/routers/provenance.py` | 3,350 | `0f685ed33d06f16eed160867f1572ebb5afc2285cbaf261cc069df45a477cc71` |
| 22 | `W2-E1` | Modified | `src/ai_lifecycle/cli/main.py` | 13,186 | `948ac930f6493392ac3b4cc48dcd73cd059decdb4b64edaa5a29df36a3355b83` |
| 23 | `W2-E1` | Modified | `src/ai_lifecycle/cli/seed.py` | 28,658 | `88b1792abc6ab01d08c613be517a0fbc4ecce8cbfeca36bf70d7f358a8966dda` |
| 24 | `W2-E2` | Created | `conftest.py` | 3,055 | `5ede9d626f1820fc9aebbf2847f3f6125ea7eab01e56497e49933757745276f6` |
| 25 | `W2-E2` | Created | `tests/_asgi_client.py` | 3,764 | `0076168cae9a7793f682fd539ca212687be449d22d1e9e624b85a3fe70a5a3a7` |
| 26 | `W2-E2` | Created | `tests/unit/test_seed_demo.py` | 7,383 | `58cb836822acda798fd6518a003af08f4feeaa73262c795a741411dc7e7afba7` |
| 27 | `W2-E2` | Modified | `tests/architecture/test_p0_full_boundaries.py` | 11,578 | `02b33df0467f0c5c095f76d55624b760390330fa762dffb3979e7d1d8452a102` |
| 28 | `W2-E2` | Modified | `tests/architecture/test_import_boundaries.py` | 9,130 | `9469a05a4631a7eee97792c7a0620d510579b3e35902c2bd249de7c201b5c785` |
| 29 | `W2-E2` | Modified | `tests/unit/test_api_app.py` | 3,156 | `fae0e66ac2a6582c6b760b088c2e70d5a95c6182d6d26f7be338e64afffae753` |
| 30 | `W2-E2` | Modified | `tests/unit/test_api_routes.py` | 54,150 | `ce4c54795e8664f9a795edeecc64632cf92343bd2a720f2d10c2f126b48b83dd` |
| 31 | `W2-E2` | Modified | `tests/unit/test_cli.py` | 21,898 | `a416bb9cd2326c7b425f402b4dd1a755594618f10afafba1573db636d7067bb8` |
| 32 | `W2-E2` | Modified | `tests/unit/test_seed_primary_cv.py` | 24,599 | `2ffd873655dd8d1b1249d37759ace42f20024188eb6a61d546386c3b22894c09` |
| 33 | `W2-E2` | Modified | `tests/unit/test_seed_secondary_detection.py` | 29,039 | `5d6211d48e2b6259b1dc85cea0a3a91b87adf2a8c9dc004f9a1ed74f8b9392c5` |
| 34 | `W2-E2` | Modified | `tests/unit/test_database_target_guard.py` | 16,690 | `560571697f705365f23c362f5ba12a3dfe32e3e8d46a7d8017304ed1c8928ad2` |
| 35 | `W2-E2` | Modified | `tests/unit/test_domain_validation_coordinator.py` | 26,435 | `591ae4f16b71620fdec75687d82b78efdd8c69b04cfe9a810fa852cd70ac0da5` |
| 36 | `W2-E2` | Modified | `tests/unit/test_workflow_orchestrator_and_stage.py` | 61,365 | `955f6e917888d8ebd1a739225eaf94f5d45c0db2607cd68b1ea7db342678dfe3` |
| 37 | `W2-E2` | Modified | `tests/unit/test_local_artifact_store.py` | 53,152 | `296e0e5eda2ab99962f00ccca9ca12899ddc74e894e929872bcf366053ed572d` |
| 38 | `W2-E2` | Modified | `tests/unit/test_primary_cv_plugin.py` | 69,840 | `d3bf98661c8fbdbd9508e817e52f078ef86cc87608753c892610cb147ebbef2f` |
| 39 | `W2-E2` | Modified | `tests/e2e/conftest.py` | 1,422 | `45e861ccd50769cea232bd13808ab8d9f892370c46b5beaa44b479197c2747f7` |
| 40 | `W2-E2` | Modified | `tests/e2e/test_api_and_cli_e2e.py` | 19,134 | `a69424971b38e2dfd1244170b1ea4407d14e3c5e57c2cbc391ab38dc8ded2850` |
| 41 | `W2-E2` | Modified | `tests/e2e/test_p0_lifecycle_scenarios.py` | 33,783 | `2ea4a87056da9b4e7830042d15e412eceaf33bd7e7c6692c5646d0454ced36f1` |

---

## 15. Review and Approval Status

- **Design Review (`r01`–`r03`):** **`PASS`** (`r03`, `2026-11-26`; `0` blocking findings, `0` notes).
- **Maintainer Decisions (`2026-11-27T00:01:13+07:00`):** `W2E-D1`–`W2E-D4` **ACCEPTED (Option A)**; `W2-E3` (`W2E-D5`/`W2E-D6`) **EXPLICITLY DEFERRED**; Code Freeze Exception **GRANTED for `W2-E1 + W2-E2` ONLY**.
- **Implementation & Offline Verification (`W2-E1 + W2-E2`):** **COMPLETE (`READY_FOR_REVIEW`, `r02`)** — remediated all `3` `r01` findings (`W2E-R01-01`–`03`) and handed off directly to independent post-implementation reviewer (`@w2e-reviewer`).
- **Post-Implementation Review / Review Record / Human Acceptance / Local Git Recording:** **AWAITING INDEPENDENT REVIEW** (`SECURITY HOLD = ACTIVE`).

---

## 16. Final Handoff / Next Action

- **Achieved (`2026-11-27`):** Implemented and offline-verified all `41` files across `W2-E1` (`API-01..10`, `CLI-01..06`, narrow additive Core query & infrastructure helpers) and `W2-E2` (`QA-02`, `QA-04..06`, `QA-08`, `QA-10` repo-root `conftest.py` auto-markers, `QA-11`, `CW-GAP-02`/`04`) atop committed `f717123` (`ADR 0011`–`0014`) with zero excluded edits, zero PostgreSQL connections, and zero Git writes.
- **Next Action:** Independent post-implementation adversarial audit by `@w2e-reviewer`. No review recording, `docs/current.md` update, or Git recording is performed until independent review passes and separate Human Acceptance is granted (`SECURITY HOLD = ACTIVE`).
