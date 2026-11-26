# Checkpoint ExecPlan — P0 Post-Freeze Remediation W2-D (`CORE-03`–`CORE-08`, `CORE-10`–`CORE-16`, `MIG-01`–`MIG-04`): Core Security, Concurrency, Audit Completeness, Provenance DAG & Persistence Hardening

- **Checkpoint Identifier:** `checkpoint-p0-w2d-core-security-concurrency-audit`
- **Baseline Commit:** `58a5a74d0f689a409de3582b7c4d84e317aea391` (`58a5a74` on `main`, incorporating locally recorded W2-A `8bc5c2c` / ADR 0011, W2-C `2c70795` / ADR 0012, and W2-B `58a5a74` / ADR 0013)
- **Sub-Slice Decomposition:**
  - **`W2-D1` (Zero-Migration Core Hardening — EXECUTED):** `CORE-03`, `CORE-04`, `CORE-05`, `CORE-06`, `CORE-07`, `CORE-08`, `CORE-10`, `CORE-11`, `CORE-12`, `CORE-13`, `CORE-14`, `CORE-15`, `CORE-16`, `MIG-01` (ORM `JSONB(none_as_null=True)`), `MIG-03` (`migrations/env.py` offline `--sql` + `alembic.ini`), and `MIG-04` (ORM `ValidationResult.metadata_` `default=dict`). Preserves Alembic head `d83e5a17c402` with **zero** schema/DDL changes.
  - **`W2-D2` (Optional Additive Database Migration Package — DEFERRED PER `W2D-D4`):** Single additive Alembic revision descending from `d83e5a17c402` adding secondary indexes (`MIG-02`), idempotent legacy `'null'::jsonb` -> SQL `NULL` backfill (`MIG-01`), and `CHECK (version >= 1)` on `dataset_versions` (`MIG-04`), plus coordinated test-guard/migration-test updates. Explicitly deferred; zero migrations created or modified in this delivery.
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`), [ADR 0005](../adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03`), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md) (`W2-A` `CORE-02`), [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md) (`W2-C`), [ADR 0013](../adr/0013-p0-w2b-plugin-security-hardening-acceptance.md) (`W2-B`), [W2-A ExecPlan (`CORE-02`)](checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md), and Maintainer Decisions `W2D-D1`–`W2D-D5` + bounded Code Freeze Exception for `W2-D1` ONLY (`2026-11-26T21:08:51+07:00`)
- **Active Scope (This Delivery):** **`W2-D1` (`M1`–`M5`) IMPLEMENTATION & OFFLINE VERIFICATION COMPLETE** (`W2-D2` deferred per `W2D-D4`; zero PostgreSQL connections; zero Git staging/commits/push; `SECURITY HOLD = ACTIVE`)
- **Status:** **`READY_FOR_REVIEW`** (Adversarial design review `r02` `PASS`; Maintainer accepted `W2D-D1` Option A2 and `W2D-D2`–`W2D-D5` and granted a bounded Code Freeze Exception for zero-migration `W2-D1` ONLY on `2026-11-26`; post-implementation review `r01` findings `W2D1-R01-01`, `W2D1-R01-02`, and `W2D1-R01-03` remediated and offline-verified; awaiting independent read-only post-implementation re-review `r02`; `SECURITY HOLD = ACTIVE`)

---

## Design Review Finding Remediation Tracker (`r01` -> `r02`)

| Finding ID | Pass / Severity | Status in `r02` | Resolution Summary & Updated Sections |
| --- | :---: | :---: | --- |
| **`W2D-DR-01`** | `r01` (`BLOCKING — MAJOR`) | **Closed (`r02`)** | Replaced single-call `PathFinder.find_spec("ai_lifecycle_plugins", sys.path)` (which stops at the first match on regular package `src/ai_lifecycle_plugins/__init__.py`) with per-entry `PathFinder.find_spec("ai_lifecycle_plugins", [entry])` scanning across all unique `sys.path` entries + `sys.modules["ai_lifecycle_plugins"].__path__`, active-root shadowing parity check, direct `os.lstat()` validation of every namespace & package root, `sys.modules` cached-module origin consistency verification in both hasher & `LocalPythonPluginLoader.load()`, and explicit empty-package rejection (`ValueError` -> `PluginArtifactIntegrityError`) (`§6.1.3`, `§6.1.4`, `§6.9`, `AC-W2D1-01`, `§9.1` #8, `§14.1`). |
| **`W2D-DR-02`** | `r01` (`BLOCKING — MAJOR`) | **Closed (`r02`)** | Made `DomainValidationCoordinator` `Tx1b` strictly read-only (zero unlocked writes; failure commits delegate exclusively to `Tx2` `_complete()` under `Workflow FOR UPDATE`), explicitly locked `Tx2` to `same_plugin_release_identity()` matching sibling coordinators (`preprocessing.py:187`, `training.py:282`, `evaluation.py:216`), specified exact Phase-A (zero mutation) -> Phase-B (`FOR UPDATE` + ownership + `require_transition` + DB pins + `PINNED_CONTEXT_MISMATCH` without re-hashing) serialization for `WorkflowCommandService.start_workflow()` and `WorkflowStartCoordinator`, and added `tests/unit/test_preexecution_diagnostics.py:74-76` (`repository.get` mock alignment) (`§6.2` diagram, `§6.2.2`, `§6.2.3`, `§6.3.3` #1, `§6.9`, `AC-W2D1-02`, `§9.1` #8). |
| **`W2D-DR-03`** | `r01` (`BLOCKING — MAJOR`) | **Closed (`r02`)** | Added `§3.1 Cross-Wave Ownership & Sequencing Matrix` reconciling all `10` (+`1` conditional `W2-D2`) W2-E shared files (resolving `tests/unit/test_domain_validation_coordinator.py` ownership to `W2-D1` with additive `W2-E2` extension, plus `alembic.ini:89` and shared service/store/test boundaries) and W2-A's `4` shared files; added per-segment `if seg_info is not None and not stat.S_ISDIR(seg_info.st_mode): raise ArtifactConfinementError(...)` inside `_ensure_safe_root(create_root=False)` and direct `os.lstat()` non-dir/missing-parent handling in `_resolve_confined_path`/`exists`/`get`/`verify` + regular-file-ancestor tests (`§3.1`, `§5`, `§6.7` #5, `§6.9`, `AC-W2D1-11`, `§9.1` #8, `§11` #1). |
| **`W2D-DR-04`** | `r01` (`NON-BLOCKING — MINOR`) | **Closed (`r02`)** | Added `--no-cache` to `ruff check` (`DoR #7`, `AC-W2D1-14`, `§9.1` #1); refreshed all 3 dynamic live W2-A hashes (`local_artifact_store.py` `65,552` B `59a0384e...`, `test_local_artifact_store.py` `45,257` B `fe3dc5be...`, `test_model_evaluation_coordinator.py` `102,763` B `7de82b7d...`) (`§2.1`, `§2.2`); added explicit `get_workflow_provenance` dangling `training_run.prepared_data_artifact_id` parity note & test requirement (`§6.6.1`, `AC-W2D1-06`, `§9.1` #8). |
| **`W2D-DR-05`** | `r01` (`NON-BLOCKING — OBS`) | **Closed (`r02`)** | Refreshed post-W2-A `local_artifact_store.py` line offsets (`L165-177`, `L346-430`, `L646-694`, `_prepare_evaluation_root` `L935-970`) in `§6.7` #5 and explicitly noted `ImmutableJSONObject`'s existing `PlainSerializer(json_object_value, return_type=dict[str, Any])` preserving FastAPI JSON response serialization in `§6.7` #3. |

---

## Definition of Ready Resolution (8 Elements per `docs/agent/task_execution_contract.md`)

| # | Element | Resolved Authoritative Evidence |
| --- | --- | --- |
| 1 | **Objective / expected outcome** | Close all 17 assigned Core & Persistence audit findings across two cleanly gated slices: **`W2-D1` (Zero-Migration Core Hardening — Executed)** eliminates pre-hash plugin code execution and submodule/symlink integrity bypasses (`CORE-03`) with proven zero hash drift for all 8 existing plugins (`5` real + `3` demo); removes DB transactions & `FOR UPDATE` row locks across plugin hashing/importing in `start_workflow()` and `DomainValidationCoordinator` while reducing 4x duplicate hashing to 1x (`CORE-04`); wires all `28/28` `AuditEventType` emissions atomically inside their owning DB transactions with circular-import-free `audit_provenance` decoupling and `workflow_id` correlation on `MODEL_VERSION_REGISTERED` (`CORE-05`); fixes the `READ COMMITTED` N+1 split-read crash in `list_pending_review_tasks()` (`CORE-06`); makes `WorkflowOrchestrator` handle already-`IN_PROGRESS` workflows cleanly, accept DI resolver/verifier overrides, and report exact `stage_reached` (`"QUALITY_GATE"`, `"MODEL_REGISTRATION"`) (`CORE-07`); enforces complete cross-edge DAG invariants across all three provenance views and `ProvenanceQueryService` (`CORE-08`); makes `ModelTrainingCoordinator` use a module-level process invocation guard (`CORE-10`), fails missing `local://` evaluation manifests deterministically as `INPUT_UNAVAILABLE` (`CORE-11`), closes mutable snapshot aliasing / blank command strings / non-finite policy metadata / missing `populate_existing=True` (`CORE-12`), rejects disabling `INVALID` plugins and contradictory `valid=True` + non-empty `violations` (`CORE-13`), clamps preprocessing completion timestamps and eliminates read-path `mkdir` side effects & ASCII DEL (`0x7f`) acceptance in `LocalArtifactStore` (`CORE-14`), removes the unused gate query and bare `except Exception:` in stage projection (`CORE-15`), deletes dead `allow_synthetic_fake_artifacts` scaffolding, fixes deep metadata serialization in `ProducedModelArtifactEvidence.to_artifact_descriptor()`, deduplicates `_same_json_value` and snapshot-identity helpers, and documents P0 `UNIQUE(evaluation_result_id)` vs LDM-27 (`CORE-16`), plus zero-DDL ORM/Alembic fixes (`MIG-01` ORM `JSONB(none_as_null=True)`, `MIG-03` offline `--sql` + logger preservation, `MIG-04` ORM `default=dict`). **`W2-D2` (Optional Additive Migration Package — Deferred per `W2D-D4`)** remains unexecuted (`d83e5a17c402` preserved). |
| 2 | **Authoritative requirements** | [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md) (§4.1–4.8, §8, §92), [Domain Contract](../domain-contract.md) (§11.2), [Plugin Registry](../plugin-registry.md) (§6–§11, §24), [Workflow State Model](../workflow-state-model.md) (§3–§11, §65), [Lifecycle Data Model](../lifecycle-data-model.md) (§2–§6, LDM-18, LDM-27), [Implementation Plan §16](../implementation-plan.md#L437), [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`NOTE-M4-PLAN-03(c)`), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md), [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md), [ADR 0013](../adr/0013-p0-w2b-plugin-security-hardening-acceptance.md), [W2-A ExecPlan](checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md), [PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), [Review Contract](../agent/review_contract.md), [architecture-review skill](../../.agents/skills/architecture-review/SKILL.md), and [database-migration-safety skill](../../.agents/skills/database-migration-safety/SKILL.md). |
| 3 | **Change boundary and exclusions** | **`W2-D1` bounded implementation scope (executed under `2026-11-26` Code Freeze Exception):** Core modules under `src/ai_lifecycle/` (`plugin_management/`, `workflow/`, `audit_provenance/`, `human_review/`, `dataset/`, `evaluation/`, `model_lifecycle/contracts.py`, `common/immutable_json.py`, `infrastructure/local_artifact_store.py`), `migrations/env.py`, `alembic.ini`, `tests/architecture/test_import_boundaries.py`, and targeted unit/integration test alignments enumerated in §4.1 & §14.2 (`67` code/config/test files + this promoted ExecPlan = `68` W2-D1 files total). **`W2-D2` (deferred per `W2D-D4`):** Zero Alembic revisions added; head stays `d83e5a17c402`. **Strict exclusions:** All `8` plugin packages under `src/ai_lifecycle_plugins/`, `src/ai_lifecycle/infrastructure/artifact_store.py`, W2-A private evaluation-sealing helpers in `local_artifact_store.py` & `workflow/evaluation.py`, `src/ai_lifecycle/workflow/review.py` (Wave 1 accepted `CORE-01`), `src/ai_lifecycle/api/*` & `src/ai_lifecycle/cli/*` (W2-E scope), `CORE-09` untracked `M3-010` GCS files, repository docs (`README.md`, `docs/demo-guide.md`, `docs/technical-report.md`, `docs/testing.md`, `CHANGELOG.md`, `docs/current.md`, `docs/agent/current_stage.md`, `docs/reviews/`, `docs/review-snapshots/`, `docs/adr/`), all `9` applied migrations `2c8c464e7661`–`d83e5a17c402` (`W2D-D5`), `pyproject.toml`, `scripts/*`, the `15` pre-existing dirty tracked worktree files (`graphify-out/graph.json` is gitignored/untracked and refreshed only via `graphify update .`), zero DB connections offline, zero Git/publication actions (`SECURITY HOLD = ACTIVE`). |
| 4 | **Behavioral invariants / functional requirements** | (1) Zero plugin `__init__.py` or submodule execution before `artifact_hash` verification; direct `os.lstat()` symlink/NTFS junction rejection in `compute_path_sha256()` and `LocalPythonPluginLoader.load()` namespace-root verification; exact SHA-256 preservation (`0` drift) for all `8` existing plugins (`primary_cv`, `primary_cv_v1_0_1`, `secondary_detection`, `secondary_detection_v1_0_1`, `secondary_detection_v1_0_2`, `fake_demo`, `preprocessing_demo`, `validation_only_demo`). (2) Zero DB sessions/transactions/row locks held across plugin hashing or capability invocation in `DomainValidationCoordinator` and `WorkflowStartCoordinator` / `WorkflowOrchestrator._step_start()`, and zero `FOR UPDATE` row lock held across plugin hashing/import (reduced from 4x to 1x) in `WorkflowCommandService.start_workflow()`. (3) All `28/28` `AuditEventType` values emitted atomically inside their owning DB transactions (zero detached post-commit `_emit_audit()` transactions, zero duplicate emissions, rollback discards both entity and audit event, `"workflow_id"` included in `MODEL_VERSION_REGISTERED` details, zero circular imports). (4) Single-statement `LEFT OUTER JOIN` MVCC snapshot read for `list_pending_review_tasks()`. (5) `WorkflowOrchestrator` handles `IN_PROGRESS` entry cleanly without calling `start_workflow()`, forwards injected resolver/verifier, and reports exact `stage_reached` (`"QUALITY_GATE"`, `"MODEL_REGISTRATION"`). (6) Complete cross-edge DAG validation across all 3 provenance views and `ProvenanceQueryService`. (7) All `CORE-10`–`CORE-16` and `MIG-01`/`MIG-03`/`MIG-04` invariants enforced while preserving `ArtifactStore` Protocol, W2-A sealing behavior, and P0 state machine guards (`8` states, `8` transitions, `VALIDATION_FAILED != FAILED`, `GATE_FAILED != FAILED`, `REJECTED != FAILED`, `Quality Gate PASS != APPROVED`). |
| 5 | **Preconditions, dependencies and authorization boundary** | Committed baseline `58a5a74d0f689a409de3582b7c4d84e317aea391` (`main`) settling W2-A (`8bc5c2c`, ADR 0011), W2-C (`2c70795`, ADR 0012), and W2-B (`58a5a74`, ADR 0013). Adversarial design review `r02` returned `PASS` (`0` blocking, `0` non-blocking); Maintainer accepted `W2D-D1` (Option A2) and `W2D-D2`–`W2D-D5` and granted a bounded Code Freeze Exception for zero-migration `W2-D1` ONLY on `2026-11-26T21:08:51+07:00`. `W2-D2` remains deferred/unauthorized; `W2-D1` stops at `READY_FOR_REVIEW` with zero Git/DB/publication writes (`SECURITY HOLD = ACTIVE`). |
| 6 | **Acceptance criteria** | All 14 offline acceptance criteria for `W2-D1` (`AC-W2D1-01` through `AC-W2D1-14`) verified `PASS` with zero PostgreSQL connections, plus explicit live PostgreSQL follow-up criteria (`PG-W2D1-01` through `PG-W2D1-05`) and deferred `W2-D2` criteria (`AC-W2D2-01`–`AC-W2D2-04`, `PG-W2D2-01`–`PG-W2D2-03`). |
| 7 | **Verification route** | Offline, database-free route (`DATABASE_URL` unset, `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider -W error`): `ruff check --no-cache` & `ruff format --check --no-cache`, strict `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2d1_mypy" src migrations tests` (exit `0` across all `230` source files; invoked via `python -B -m mypy` rather than blocked `.venv\Scripts\mypy.exe`), `alembic heads`, `alembic upgrade head --sql` (verifying `MIG-03` offline SQL rendering), fresh-subprocess import-order cycle verification across all `7` Core modules, `tests/architecture`, `tests/contract`, targeted `20`-file W2-D1 unit suites, full `38`-file P0 product unit suite, `8`-plugin SHA-256 zero-drift verification, `9`-migration immutability & `GOV-WS-001` byte hygiene checks, `git diff --check`, `graphify update .`, and `scripts/check_agent_state.py --json`. Live PostgreSQL integration/E2E/migration suites remain `SKIPPED` offline until explicit DB target authorization is granted. |
| 8 | **Review / completion requirements** | Separate sequential gates: (1) Independent Adversarial Design Review `r02` (`PASS`) + Maintainer decisions `W2D-D1`–`W2D-D5` & `W2-D1` Code Freeze Exception (`ACCEPTED / GRANTED 2026-11-26`); (2) **Current gate:** Independent read-only post-implementation review `r01` (`READY_FOR_REVIEW`), formal review recording, Human Acceptance, and optional live PostgreSQL qualification; (3) Separately gated `W2-D2` (currently deferred per `W2D-D4`); (4) Separate local Git recording (`SECURITY HOLD = ACTIVE`, zero push/publication). |

---

## 1. Objective and Motivation

Comprehensive Core and Migration audits against baseline `2e17b02` identified **17 concrete defects** (`CORE-03`–`CORE-08`, `CORE-10`–`CORE-16`, `MIG-01`–`MIG-04`) spanning plugin integrity security, transaction/lock concurrency, audit completeness, provenance DAG soundness, input/snapshot immutability, and persistence hygiene:

1. **`CORE-03` (MAJOR — Security / Plugin Artifact Integrity Bypass):**
   - `LocalPluginArtifactHasher.hash_reference()` (`src/ai_lifecycle/plugin_management/artifact_integrity.py:66`) calls `importlib.util.find_spec(reference.module_name)` *before* verifying `artifact_hash`. In Python, `find_spec("ai_lifecycle_plugins.<pkg>.<submod>")` imports and executes all parent `__init__.py` modules prior to hash verification.
   - `LocalPythonPluginLoader.parse_reference()` (`src/ai_lifecycle/plugin_management/loader.py:58-63, 88-91`) permits bare namespace refs (`python://ai_lifecycle_plugins:<attr>`) and multi-segment submodule refs (`python://ai_lifecycle_plugins.primary_cv.plugin:PrimaryCVPlugin`). For submodule refs, `spec.submodule_search_locations` is `None`, so `_resolve_artifact_path()` (`artifact_integrity.py:94-116`) hashes only the single leaf `.py` file (`plugin.py`), leaving sibling modules (`classifier.py`, `features.py`, `image_io.py`, `__init__.py`) completely unhashed.
   - `compute_path_sha256()` (`artifact_integrity.py:12-35`) calls `path.resolve()` and `root.rglob("*")` with `candidate.is_file()`, failing to reject symlinks, Windows NTFS junctions, or non-regular special files via direct `os.lstat()`.
2. **`CORE-04` (MAJOR — Architecture Invariant: DB Transaction & `FOR UPDATE` Lock Held Across Plugin Hashing/Importing):**
   - `WorkflowCommandService.start_workflow()` (`src/ai_lifecycle/workflow/service.py:185, 277-300`) acquires `Workflow` `FOR UPDATE` first and then loops over all `required_capabilities` (3–4 items), calling `PluginResolver.resolve_exact()` 3–4 separate times while holding the row lock — re-hashing the entire plugin directory and invoking `importlib.import_module()` up to 4x per start.
   - `DomainValidationCoordinator.execute_validation()` (`src/ai_lifecycle/workflow/validation.py:142-148, 232-241`) likewise calls `resolver.resolve_exact()` inside `with self._sessions() as session, session.begin():` while holding `Workflow` `FOR UPDATE`, violating ADR 0003 `NOTE-M4-PLAN-03(c)` and diverging from `preprocessing.py`, `training.py`, and `evaluation.py`.
3. **`CORE-05` (MAJOR — Auditability & Governance Completeness Gaps):**
   - 10 of 28 defined `AuditEventType` values (`src/ai_lifecycle/audit_provenance/schemas.py:29-60`) are never emitted anywhere in `src/`: `DATASET_REGISTERED`, `DATASET_VERSION_CREATED`, `PLUGIN_REGISTERED`, `PLUGIN_ENABLED`, `PLUGIN_DISABLED` (`docs/plugin-registry.md` §24), `QUALITY_GATE_POLICY_REGISTERED`, `QUALITY_GATE_POLICY_DISABLED`, `WORKFLOW_CREATED`, `TRAINING_STARTED`, and `EVALUATION_STARTED`.
   - Direct calls to `WorkflowCommandService.start_workflow()` (e.g., `POST /workflows/{id}/start`) emit zero audit events; `WorkflowOrchestrator` steps 2–5 emit audit events in detached post-commit transactions (`orchestrator.py:245-486`), allowing a DB hiccup or crash after stage commit to silently lose audit records (`docs/module-interface-design.md` §92).
   - `MODEL_VERSION_REGISTERED` (`orchestrator.py:393-403`) omits `"workflow_id"` from `details`, breaking workflow-level audit correlation (unlike `workflow/review.py:124, 216`).
4. **`CORE-06` (MAJOR — Concurrency Defect: Split-Read Crash in `list_pending_review_tasks`):**
   - `HumanReviewQueryService.list_pending_review_tasks()` (`src/ai_lifecycle/human_review/service.py:193-202`) runs `list_pending()` followed by an N+1 loop calling `self._decision_repo.find_by_task(row.id)` in separate statements. Under PostgreSQL `READ COMMITTED`, a concurrent `record_decision()` commit between statements causes `row.status == PENDING` while `find_by_task()` returns the new `ReviewDecision`, crashing `list_pending_review_tasks()` with `ValueError("PENDING ReviewTask must not have a ReviewDecision")`.
5. **`CORE-07` (MAJOR — Workflow Orchestration: `IN_PROGRESS` Crash, Ignored DI Resolver, Mislabelled `stage_reached`):**
   - `WorkflowOrchestrator._step_start()` (`src/ai_lifecycle/workflow/orchestrator.py:215-239`) unconditionally calls `start_workflow()`, crashing with `InvalidWorkflowTransitionError` when called on an already-`IN_PROGRESS` Workflow (e.g., `POST /workflows/{id}/start` then `POST /workflows/{id}/run`), hardcodes `WorkflowCommandService(session)` ignoring DI resolver/verifier overrides, and hardcodes `stage_reached="EVALUATION"` on `GATE_FAILED`/`QUALITY_GATE` failure (`L184-190`) and `stage_reached="TRAINING"` on `MODEL_REGISTRATION` failure (`L169-175`).
6. **`CORE-08` (MAJOR — Provenance DAG Completeness & Cross-Edge Validation Gaps):**
   - All three provenance views (`src/ai_lifecycle/audit_provenance/schemas.py:164-369`) allow `prepared_data_artifact is not None` with `preprocessing_operation is None`, and `ProvenanceQueryService` (`audit_provenance/provenance.py:109-115, 220-232, 388-400`) can populate `prepared_data_artifact` from `training_run.prepared_data_artifact_id` without resolving its producing `preprocessing_operation`.
   - `WorkflowProvenanceView`, `ModelProvenanceView`, and `ReviewDecisionProvenanceView` omit cross-entity edge validations across `Workflow`, `PreprocessingOperation`, `PreparedDataArtifact`, `TrainingRun`, `ModelVersion`, `EvaluationRun`, `DatasetVersion`, `PluginRegistration`, and `QualityGatePolicy`.
7. **`CORE-10` (MINOR — Per-Instance Invocation Guard in Training):** `ModelTrainingCoordinator.__init__` (`src/ai_lifecycle/workflow/training.py:131-154, 368`) allocates a per-instance `_TrainingInvocationGuard`, so per-request orchestrators bypass `TrainingInProgressError` and the process-wide `128` cap (unlike `validation.py:73` and `evaluation.py:132, 327-331`).
8. **`CORE-11` (MINOR — Missing `local://` Evaluation Manifest Silently Ignored):** `ModelEvaluationCoordinator._run_evaluation_unlocked()` (`src/ai_lifecycle/workflow/evaluation.py:575-577` post-W2-A; `L595-597` at `2e17b02`) guards `get()` with `if self._artifact_store.exists(...)`, silently setting `eval_local_path = None` instead of failing with `EvaluationFailureCode.INPUT_UNAVAILABLE` (unlike `training.py:746-747`).
9. **`CORE-12` (MINOR — Mutable Snapshot Aliasing, Missing Command Validation & Missing `populate_existing`):** `DatasetSnapshot.metadata`, `DatasetVersionSnapshot.metadata`, and `PluginRegistrationSnapshot.registration_metadata` use shallow mutable `dict[str, Any]` (`dataset/schemas.py:8-46`, `dataset/service.py:45-68`, `plugin_management/schemas.py:18-43`, `plugin_management/service.py:29-48`); `RegisterDatasetCommand` / `CreateDatasetVersionCommand` do not reject blank `name`/`manifest_ref`/`content_identity` or non-finite floats; `_PolicyDefinition.freeze_metadata()` (`evaluation/schemas.py:48-80`) lacks `math.isfinite` validation; `DatasetRepository.get_dataset()`, `get_dataset_for_update()`, and `get_dataset_version()` (`dataset/repository.py:94-108`) omit `populate_existing=True`.
10. **`CORE-13` (MINOR — Status Transition & Evidence Contradiction Guards):** `PluginRegistryCommandService.disable_plugin()` (`plugin_management/service.py:98-113`) overwrites `PluginStatus.INVALID` with `DISABLED` (unlike `enable_plugin()` at `L133-137`); `_ValidationEvidence` (`workflow/schemas.py:236-251`) allows `valid=True` alongside non-empty blocking `violations` (`docs/domain-contract.md` §11.2).
11. **`CORE-14` (MINOR — Unclamped Preprocessing Timestamp & `LocalArtifactStore` Read-Path Side Effect / DEL Acceptance):** `DatasetCommandService.fail_preprocessing()` and `complete_preprocessing()` (`dataset/service.py:159, 193`) omit `max(now, operation.started_at)` clamping; `LocalArtifactStore._ensure_safe_root()` (`infrastructure/local_artifact_store.py:335-360` post-W2-A) always executes `base.mkdir(parents=True, exist_ok=True)` even during read-only `exists()`/`get()`/`verify()`, and `_validate_logical_key()` (`L170`) omits rejecting ASCII DEL (`0x7f`).
12. **`CORE-15` (MINOR — Unused Query & Broad Exception Swallowing in Stage Projection):** `WorkflowQueryService.derive_current_stage()` (`workflow/service.py:380-390`) executes an unused DB query for `gate_result` and swallows `except Exception: pass` when parsing `lifecycle_config`; `derive_stage_from_workflow_snapshots()` (`workflow/stage_projection.py:51-144`) leaves `workflow_id` and `quality_gate_result` unused.
13. **`CORE-16` (POLISH — Dead Scaffolding, Shallow Serialization, Duplication & LDM-27 Note):** Dead `allow_synthetic_fake_artifacts` flag (`workflow/training.py:363, 369, 1044-1088`, `0` callers); shallow `dict(self.metadata)` in `ProducedModelArtifactEvidence.to_artifact_descriptor()` (`model_lifecycle/contracts.py:183-188`); duplicated `_same_json_value` and snapshot-identity helpers across `workflow/preprocessing_contracts.py`, `evaluation_contracts.py`, `preprocessing.py`, `training.py`, `evaluation.py`; undocumented P0 tightening of `UNIQUE(evaluation_result_id)` (`evaluation/models.py:134-136`) vs conceptual LDM-27.
14. **`MIG-01` (MAJOR — `workflows.failure_reason` Persists `'null'::jsonb`):** `Workflow.failure_reason` (`workflow/models.py:46`) uses `JSONB` (`none_as_null=False` default), persisting Python `None` as `'null'::jsonb` instead of SQL `NULL` (breaking `WHERE failure_reason IS NULL`).
15. **`MIG-02` (MINOR — Missing Secondary Indexes):** Active query filters (`review_tasks(status, created_at, id)`, `audit_events(event_type)`, `audit_events(actor_id)`, `workflows(state, created_at, id)`, `workflows(initiated_by)`) and non-unique `ON DELETE RESTRICT` FK columns lack secondary indexes.
16. **`MIG-03` (MINOR — Offline `--sql` Failure & Logger Silencing in `migrations/env.py`):** `run_migrations_offline()` (`migrations/env.py:33-43`) calls `get_database_url()` and fails when `DATABASE_URL` is unset, blocking `alembic upgrade head --sql`; `fileConfig(config.config_file_name)` (`L18-19`) omits `disable_existing_loggers=False`; `alembic.ini:89` carries an unused placeholder `sqlalchemy.url`.
17. **`MIG-04` (POLISH — ORM/Migration Consistency):** `ValidationResult.metadata_` (`workflow/models.py:67`) omits `default=dict`; earlier revisions (`f633438c4c6e`–`e72a9c418b06`) omit the uniform disposable-downgrade docstring; `dataset_versions.version` lacks DB `CHECK (version >= 1)`.

---

## 2. Baseline and Initial State

- **Git Branch & `HEAD`:** `main` at `58a5a74d0f689a409de3582b7c4d84e317aea391` (`feat(p0): record accepted W2-B PLG-02..06 hardened domain plugins`), which settles committed W2-A (`8bc5c2c`, ADR 0011), W2-C (`2c70795`, ADR 0012), and W2-B (`58a5a74`, ADR 0013).
- **Git Index (`.git/index`):** Clean (`0` staged paths; raw SHA-256 `0abe91c2407c587637e574ffc7d15aeaaee7ee68b90f92df74aafa4a676f40b0`).
- **Alembic Chain:** Single linear 9-revision chain `2c8c464e7661` -> `f633438c4c6e` -> `41ca12d774db` -> `8bd742c93e10` -> `ca6f9e2b3104` -> `e72a9c418b06` -> `b62f4e9a730c` -> `c41d8f20a91b` -> `d83e5a17c402` (`head`, preserved unchanged in `W2-D1`).
- **Settled Predecessor Sequencing:** `W2-A` (`CORE-02`), `W2-C`, and `W2-B` (`PLG-02`–`PLG-06`) were formally accepted and locally recorded before `W2-D1` implementation began. All baseline hashes in §2.1–§2.2 match committed `HEAD = 58a5a74d0f689a409de3582b7c4d84e317aea391`.

### 2.1 Observed Baseline File Manifest (Core Sources, Persistence & Config)

| Path | Bytes | SHA-256 (Observed Live) | W2-D Role |
| --- | ---: | --- | --- |
| `src/ai_lifecycle/plugin_management/__init__.py` | 712 | `fc8abd7d89ba8c80ccb5a79f78a520429405953b86ec65333965cd068e28472e` | `W2-D1` modify (`CORE-04` export `verify_plugin_capabilities_snapshot`) |
| `src/ai_lifecycle/plugin_management/artifact_integrity.py` | 3,615 | `705553ac67a93f19995994ead1acc6c32c7c307bc7542b6c322a1eea63889fb3` | `W2-D1` modify (`CORE-03`) |
| `src/ai_lifecycle/plugin_management/errors.py` | 2,293 | `0e0dcf1824ecc00f6d98cfa1ad397ea8c89c19011d9c5eaf85f5f70dc75f0531` | `W2-D1` modify (`CORE-04` exact capability attribution on `MissingCapabilityImplementationError` & `PluginResolutionError`) |
| `src/ai_lifecycle/plugin_management/loader.py` | 3,056 | `9363f5ec13740258d5a7f4dd495a7c46f093b35a3b61716601c4273a9cdaab95` | `W2-D1` modify (`CORE-03`) |
| `src/ai_lifecycle/plugin_management/resolver.py` | 5,030 | `2cbdbc3cc07c0e4a450292ea6a8cadf49a0ba2b598ce2dfd0f83138d85e7b451` | `W2-D1` modify (`CORE-04`, `CORE-12`) |
| `src/ai_lifecycle/plugin_management/service.py` | 5,720 | `54f113a5acfa86e899a7fa8010ef4f3b3f8bbd7564e6daaee92bafb0ae61ea75` | `W2-D1` modify (`CORE-05`, `CORE-12`, `CORE-13`) |
| `src/ai_lifecycle/plugin_management/schemas.py` | 1,380 | `e456372d08f03c08560fee28715071be220b4d206e9d797fe94e31e66823cc80` | `W2-D1` modify (`CORE-12`) |
| `src/ai_lifecycle/plugin_management/registration_validation.py` | 3,501 | `c2b1dc252eb9eb6647c251ed8fa0ec7a49192d5fd7fd5132d9dda9b9a69307bd` | Untouched |
| `src/ai_lifecycle/plugin_management/verification_contracts.py` | 2,682 | `1b78671f4b1c89e8fb07ce59df66381bda07674e81184907ee262ce5ab1c2cd7` | Untouched |
| `src/ai_lifecycle/workflow/__init__.py` | 5,531 | `fe3613269f8740b7ee12cab7d4502f4be9055c2ed2ebc75aeff590487b589084` | `W2-D1` modify (`CORE-04` export `WorkflowStartCoordinator`) |
| `src/ai_lifecycle/workflow/service.py` | 16,829 | `3cb2d35af885c716d2bd903579de5959359a006164f9bc4a128c046246c32d88` | `W2-D1` modify (`CORE-04`, `CORE-05`, `CORE-15`) |
| `src/ai_lifecycle/workflow/validation.py` | 12,728 | `2352ad1724b0abfcad568df0874659b7f1b0aedab56f77a29359767552210549` | `W2-D1` modify (`CORE-04`, `CORE-05`) |
| `src/ai_lifecycle/workflow/orchestrator.py` | 21,331 | `1b16ed9120b8b96fb4d85f7ccdb5930a9517e2d1d9c64daa6b90622442e036fa` | `W2-D1` modify (`CORE-04`, `CORE-05`, `CORE-07`) |
| `src/ai_lifecycle/workflow/training.py` | 48,424 | `d2a51568d9a7ec39a6126ebf6a855c0ba4a80f1f8b58680195fc01428ff9f985` | `W2-D1` modify (`CORE-05`, `CORE-10`, `CORE-16`) |
| `src/ai_lifecycle/workflow/preprocessing.py` | 27,977 | `6939732f59befb513d43f9ce49b6541c18c9725b5ef72271a093057005a91ce2` | `W2-D1` modify (`CORE-05`, `CORE-16`) |
| `src/ai_lifecycle/workflow/evaluation.py` | 46,678 *(committed W2-A `8bc5c2c`)* | `ad47871aff2638ad8a8216fba3822a03d5d6ef091d32ae508d64d2711d115b56` | `W2-D1` modify atop committed W2-A (`CORE-05`, `CORE-11`, `CORE-16`) |
| `src/ai_lifecycle/workflow/models.py` | 3,106 | `331ba354d855ebc7fa840c103080f9f33dc5e1cd8976410101d13a9d2474d831` | `W2-D1` modify (`MIG-01`, `MIG-04`); `W2-D2` indexes (`MIG-02`) |
| `src/ai_lifecycle/workflow/schemas.py` | 8,981 | `0072ad8fbcc680c097d8d8e25d6b9526527e2c2b7599bbb9dcce926b15749071` | `W2-D1` modify (`CORE-13`) |
| `src/ai_lifecycle/workflow/stage_projection.py` | 5,570 | `27b433a4d0d3b6cae7a9d34997e2fc22c8a4e2fc8a694ef90b6428eb49068f2d` | `W2-D1` modify (`CORE-15`) |
| `src/ai_lifecycle/workflow/preprocessing_contracts.py` | 4,180 | `9db04aed70263d140f03eac6ea6f331f4235a3f5729d2f7b73ca379f69ff5824` | `W2-D1` modify (`CORE-16`) |
| `src/ai_lifecycle/workflow/evaluation_contracts.py` | 10,165 | `e51bbd524813307cb04edd36d1446250f6dcaf7c97fe97ffdfbbeb1a93053a2f` | `W2-D1` modify (`CORE-16`) |
| `src/ai_lifecycle/workflow/training_contracts.py` | 6,286 | `ddd00b747260d87082889581329da4139400b7c618881f8cca9e23a3435f4aac` | `W2-D1` modify (`CORE-16`) |
| `src/ai_lifecycle/workflow/review.py` | 14,430 | `34f06ed3163713c0bdf3973f276a24d58654da7c015ef699443e797ef1c143e8` | **UNTOUCHED / PROTECTED (Wave 1 accepted `CORE-01`)** |
| `src/ai_lifecycle/audit_provenance/__init__.py` | 1,009 | `059a442bf4123278d0a66cfbe5fcc51a7048cb47d5f9a8408bc27ed5a3229a1d` | `W2-D1` modify (`CORE-05` PEP 562 decoupling) |
| `src/ai_lifecycle/audit_provenance/schemas.py` | 18,603 | `f90e76963f73fb7069dfa147a03201797e484600a85f21a066721be7e4dcc18d` | `W2-D1` modify (`CORE-05`, `CORE-08`) |
| `src/ai_lifecycle/audit_provenance/provenance.py` | 19,177 | `fc0eeed9dc160b00737191e6987059916d069cf6d19fa219926acffff333d958` | `W2-D1` modify (`CORE-08`) |
| `src/ai_lifecycle/audit_provenance/service.py` | 4,297 | `fa7663b2a4d851934c60b6f18fe496ce6f4470bb013e684c78a1abcc5d3cc2fb` | `W2-D1` modify (`CORE-05` import from `events.py`) |
| `src/ai_lifecycle/audit_provenance/models.py` | 1,644 | `1612f093596f4a291c50f8df636baf8369308645501cf98bcfb4d9b7201be45c` | Untouched in `W2-D1`; `W2-D2` indexes (`MIG-02`) |
| `src/ai_lifecycle/human_review/service.py` | 11,637 | `5d9c1df780b6c998e2a5f68982e4829fcfe880b4667d76aed5757b4ef7f762f7` | `W2-D1` modify (`CORE-06`) |
| `src/ai_lifecycle/human_review/repository.py` | 4,187 | `2450bc06575f8cf4c4ae87fd9bc13d73e459520013f1148dc53a991584cc11f8` | `W2-D1` modify (`CORE-06`) |
| `src/ai_lifecycle/human_review/models.py` | 2,874 | `20ace70e1d174a32c2b50a8b25766993d984deb9920e10a9ef72c741943b991c` | Untouched in `W2-D1`; `W2-D2` index (`MIG-02`) |
| `src/ai_lifecycle/dataset/schemas.py` | 1,011 | `d23bbe2987513484584c5f4b6620da8805a8a3a7cdf58b04464147cfc0647f56` | `W2-D1` modify (`CORE-12`) |
| `src/ai_lifecycle/dataset/service.py` | 15,019 | `0290d66746e98e6b4f5f32d0b3590b6cc4a4408948f976bd206a663138469975` | `W2-D1` modify (`CORE-05`, `CORE-12`, `CORE-14`) |
| `src/ai_lifecycle/dataset/repository.py` | 4,606 | `e38f980edc352cb78026d879360775fb48b8060209ab25b033bd2899f5e49de0` | `W2-D1` modify (`CORE-12`) |
| `src/ai_lifecycle/dataset/models.py` | 5,499 | `db56326fb997978d29e35fe11bedc73ccd1c337415e7b2e8f27adab724a41147` | Untouched in `W2-D1`; `W2-D2` check/indexes (`MIG-02`, `MIG-04`) |
| `src/ai_lifecycle/evaluation/schemas.py` | 4,974 | `ea086ab347828bdd6b55f2d530eb87cb1eb199d264889c02e330b0c604299c0e` | `W2-D1` modify (`CORE-12`) |
| `src/ai_lifecycle/evaluation/service.py` | 20,584 | `3fd6e6bee30b83cf1fe5b02fba3c39f83656b054ca26cf4a67d8c72f30cb53e0` | `W2-D1` modify (`CORE-05`) |
| `src/ai_lifecycle/evaluation/models.py` | 6,413 | `d4cdf89f49616332be4549325d119491c2d401e1d5be986f000a9b393d40788f` | `W2-D1` docstring (`CORE-16`); `W2-D2` indexes (`MIG-02`) |
| `src/ai_lifecycle/model_lifecycle/contracts.py` | 7,474 | `4f3a890747ac9cf1767f669b4faed1a2f9a5714cf0904cda6279cf6a55827d70` | `W2-D1` modify (`CORE-16`) |
| `src/ai_lifecycle/model_lifecycle/models.py` | 3,175 | `368648d68ffb17ae8c2a6549322a690d7c54050f88ef3fae41a7ef8d199a6b6b` | Untouched in `W2-D1`; `W2-D2` indexes (`MIG-02`) |
| `src/ai_lifecycle/common/immutable_json.py` | 1,562 | `d464c68356d127c17af1df5844064adde6b20043fd6e7bbadfaae25b0ea7fbfd` | `W2-D1` modify (`CORE-16`) |
| `src/ai_lifecycle/infrastructure/local_artifact_store.py` | 65,552 *(committed W2-A `8bc5c2c`)* | `59a0384efe9d2863ed5855b32e3def9cbeb8eca517555d19649db52b48505d91` | `W2-D1` legacy read-path, `_seal_and_publish`/`_stream_file` `os.lstat()` & DEL fix atop committed W2-A (`CORE-14`) |
| `src/ai_lifecycle/infrastructure/artifact_store.py` | 2,296 | `a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573` | **UNTOUCHED / PROTECTED** |
| `migrations/env.py` | 1,944 | `83972f5b5ff80da04cfe5cc6396115ad87c29f949a090313b3c8c4e809fca9b0` | `W2-D1` modify (`MIG-03`) |
| `alembic.ini` | 5,011 | `0f2ce09203f8b1dbc1f02965d85339ad455c22f267e79d79c169e3ec412eb9dc` | `W2-D1` modify (`MIG-03`) |

### 2.2 Observed Baseline Manifest (Affected Tests & Immutable Historical Migrations)

| Path | Bytes | SHA-256 (Observed Live) | Role |
| --- | ---: | --- | --- |
| `tests/architecture/test_import_boundaries.py` | 5,132 | `4116d753c09666b3c7d1c5ca8e0ab1522e6b6476387ff663a93b0850d6af10f8` | `W2-D1` update `L99` (`CORE-04` `verify_capability_snapshot`) |
| `tests/unit/test_plugin_artifact_integrity.py` | 2,037 | `7fef67c4f4dd959ae0ea8e160cff75b97e9f59c7c5b59a21e03adf9561806391` | `W2-D1` expand (`CORE-03`) |
| `tests/unit/test_plugin_loader.py` | 1,169 | `a21d3c722b423cd6785e58bbed6a6b588469a0f7904a262aa27402b2d2db71f9` | `W2-D1` expand (`CORE-03`) |
| `tests/unit/test_plugin_registration_validation.py` | 3,967 | `a9aee1c88565ad1afe38e2935a7f005200df4772db8d103982e07b2dfb41ab82` | `W2-D1` expand (`CORE-03`, `CORE-12`) |
| `tests/unit/test_plugin_snapshot_verification.py` | 4,745 | `83dc2451a64c3c9e984f81abf3c8ff5232585fba785b1523c69ffa00b1fabf26` | `W2-D1` expand (`CORE-04` multi-capability helper) |
| `tests/unit/test_preexecution_diagnostics.py` | 14,487 | `5049a47e1dbe5d0082c5d4e015eeaece8cc6e2eafd53862dd6e04058afab0e6f` | `W2-D1` align mocks/flush & expand (`CORE-04`, `CORE-05`) |
| `tests/unit/test_validation_evidence.py` | 4,461 | `cdf84c47034b0b7fd26f060f77ec3d6e1885721c2b009c19679de88018b3fd54` | `W2-D1` expand (`CORE-13`, `MIG-04`) |
| `tests/unit/test_workflow_orchestrator_and_stage.py` | 41,138 | `a0b9fb47b974eff10525e7653e8075c805c19d32e8cc4d23a885a4f97c447a0b` | `W2-D1` align & expand (`CORE-05`, `CORE-07`, `CORE-15`) |
| `tests/unit/test_audit_and_provenance.py` | 39,222 | `4e7960d1d6c15a12e27c46300f5d37e9659db474ea83978b529723f4d8c89658` | `W2-D1` expand (`CORE-05`, `CORE-08`) |
| `tests/unit/test_human_review_contracts.py` | 26,749 | `035e1b1aeee5c85ece5bbb55b7bf83da50f308b21452efcce07521abc86b8bc0` | `W2-D1` align fake repo & expand (`CORE-06`) |
| `tests/unit/test_local_artifact_store.py` | 45,257 *(committed W2-A `8bc5c2c`)* | `fe3dc5be8cf8d65b21e6aa1dcaa343769702704e2969f90e86a4defc5e0041c4` | `W2-D1` expand atop committed W2-A (`CORE-14`) |
| `tests/unit/test_model_training_coordinator.py` | 45,645 | `20d38614d677a2dc153e7b524167dddbf7950c536c2ab3ae06f9790b6754c398` | `W2-D1` fake audit + expand (`CORE-05`, `CORE-10`, `CORE-16`) |
| `tests/unit/test_model_evaluation_coordinator.py` | 102,763 *(committed W2-A `8bc5c2c`)* | `7de82b7df70a074895a7df620588219c7cddd1bd0db00d36b1cecfd9187b8138` | `W2-D1` fake audit + expand atop committed W2-A (`CORE-05`, `CORE-11`) |
| `tests/unit/test_source_preprocessing_coordinator.py` | 35,626 | `734409e5bcf159538b3e21181c46f955de2ed13700b5596e32493b73179b25d9` | `W2-D1` fake audit + expand (`CORE-05`, `CORE-14`) |
| `tests/unit/test_quality_gate_policy_schemas.py` | 5,631 | `4f6b222f71df9d93bbc7dbb5ab03dd451e87305663e8daecfbc54bccc4dfd056` | `W2-D1` expand (`CORE-12` non-finite metadata) |
| `tests/unit/test_model_lifecycle_contracts.py` | 20,768 | `399656341e3dcec5b474126d761df689137f3c7a9499c687d6eaa7bae7986d6c` | `W2-D1` expand (`CORE-16` deep `to_artifact_descriptor`) |
| `tests/unit/test_preprocessing_contracts.py` | 25,331 | `852c6ae8d2e3863cffa0f419fd4149c2c55405d51d3d33e5a67520ec6c6a6f77` | `W2-D1` align `L611` immutable metadata (`CORE-12`) |
| `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` | 36,064 | `4b96d2afc6f58859d49e446cad72f270c8c5d25d00e28e63dd5af9b03ed60317` | `W2-D1` align fakes & `capability_verifier` (`W2D-D2`, `W2D-D3`) |
| `tests/integration/test_audit_and_provenance_integration.py` | 24,160 | `dea9f83e6a9baccfc2ee117ccd4e46635b7cf76a1650abb237d12ebfc4dd1408` | `W2-D1` extend admin `AuditEvent` cleanup (`CORE-05`) |
| `tests/integration/test_domain_validation.py` | 34,050 | `a500280a15bc58e2aa37ba42fef76229c7e4e950c666d1469f1f3b0b119a1f12` | `W2-D1` align `L241/258/297/302/432` & audit cleanup (`CORE-04`, `CORE-05`, `CORE-12`) |
| `tests/integration/test_evaluation_and_quality_gate.py` | 29,595 | `4a8d898662bdba705255b8732cc2ea9e156b1d72350e1ac634f4e0a44886d868` | `W2-D1` add `AuditEvent` cleanup (`CORE-05`, `CW-GAP-03`) |
| `tests/integration/test_human_review.py` | 28,706 | `9f41981a0abc2021fdb8a7d72b3973b1204933aa2991d170e3a41e8062d4e843` | `W2-D1` concurrent `list_pending_review_tasks` test & audit cleanup (`CORE-05`, `CORE-06`) |
| `tests/integration/test_model_lifecycle_and_training.py` | 24,245 | `2620de3c76608e3527d67fb54cd01669e6552a09e956874f60b6ee23073d2643` | `W2-D1` add `AuditEvent` cleanup (`CORE-05`) |
| `tests/integration/test_source_preprocessing.py` | 16,822 | `76cf26a1f45adf183f70d1531c496167677a6db59fe6bc318a0988fd71977ea9` | `W2-D1` add `AuditEvent` cleanup (`CORE-05`) |
| `tests/integration/test_workflow_service.py` | 31,247 | `023d77955bf7c2791a2081a544e8be2c1f10f98b59869a2d47360bdb48832662` | `W2-D1` expand lock-free/1x-hash/`MIG-01` SQL `NULL` & audit cleanup (`CORE-04`, `CORE-05`, `MIG-01`) |
| `tests/integration/database_target_guard.py` | 5,132 | `42e7a573769a561cc3f2de5b4415aed98b615a604e10e3198fb8a8837fe75e21` | **UNTOUCHED in `W2-D1`** (`W2-D2` deferred) |
| `tests/integration/test_wp03_migrations.py` | 27,734 | `f5fe5219dfb7d7a8b920f834f2ba802c4d41c276b023ee7bf56fb31931df1565` | **UNTOUCHED in `W2-D1`** (`W2-D2` deferred) |
| `tests/integration/test_wp05_clean_migration_qualification.py` | 32,381 | `befc1197e7098e31bdbf198beb92f19b4861152f134a6f46bcf6cdc31c1170b6` | **UNTOUCHED in `W2-D1`** (`W2-D2` deferred) |
| `migrations/versions/2c8c464e7661`–`d83e5a17c402` (9 files) | 26,367 total | All 9 verified (`d83e5a17c402`: `dd618d37...`) | **IMMUTABLE / UNTOUCHED (`W2D-D5`)** |

- **Protected Uncommitted Worktree State:** The `15` pre-existing unstaged tracked files (`.gitignore`, `AGENTS.md`, `docs/agent/continuous_execution.md`, `docs/agent/review_loop.md`, `docs/current.md`, `docs/plans/checkpoint-4.2b-cloud-artifactstore.md`, `docs/plans/checkpoint-wp05-hardening-demo-report.md`, `docs/plans/git-recording-evidence-retention.md`, `pyproject.toml`, `scripts/check_agent_state.py`, `scripts/verify.ps1`, `tests/unit/test_agent_state.py`, `tests/unit/test_cloud_artifact_restart_fixture.py`, `tests/unit/test_exact_candidate.py`, `uv.lock` — matching accepted W2-B review `2026-11-26-r01.md`) and all pre-existing untracked files (including the `5` `M3-010` GCS files) remain strictly untouched; `graphify-out/graph.json` is gitignored (`.gitignore:34`), not tracked, and refreshed only via `graphify update .` after code edits.

---

## 3. Sources and Constraints

- **Authoritative Design Documents:** [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Plugin Registry](../plugin-registry.md), [Workflow State Model](../workflow-state-model.md), [Lifecycle Data Model](../lifecycle-data-model.md), [Implementation Plan §16](../implementation-plan.md#L437), [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [W2-A ExecPlan](checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md).
- **AST Module Boundary Invariants (All 5 Architecture Test Suites Must Pass):**
  1. `tests/architecture/test_p0_full_boundaries.py`: Core never imports `ai_lifecycle_plugins` and contains zero concrete plugin/domain string comparisons.
  2. `tests/architecture/test_import_boundaries.py`: `dataset` never imports `workflow`; `evaluation` never imports other modules' `.repository`; `workflow` never imports foreign `.models`/`.repository`; pure contracts (`dataset/preprocessing_contracts.py`, `workflow/preprocessing_contracts.py`, `plugin_management/verification_contracts.py`) never import `sqlalchemy`, `service`, `repository`, `resolver`, or `ai_lifecycle.infrastructure.*`; `workflow/validation.py` uses public queries, `Domain Contract`, and (updated per `CORE-04`) `verify_capability_snapshot`.
  3. `tests/architecture/test_preprocessing_boundaries.py`: `LocalArtifactStore` never imports `sqlalchemy`, `database`, `config`, `workflow`, or `dataset.{models,repository,service}`; `SourcePreprocessingCoordinator` uses public interfaces only.
  4. `tests/architecture/test_training_evaluation_boundaries.py`: `model_lifecycle` and `evaluation` never import `workflow` or foreign `.models`/`.repository`; pure contracts (`model_lifecycle/contracts.py`, `evaluation/contracts.py`) never import ORM/services; `workflow` never imports foreign `.models`/`.repository`.
  5. `tests/architecture/test_review_provenance_boundaries.py`: `human_review` never imports `workflow` or foreign persistence; `audit_provenance` never imports foreign `.models`/`.repository`.
- **Zero-Drift Existing Plugin Hash Invariant:** Every existing plugin package (`primary_cv`, `primary_cv_v1_0_1`, `secondary_detection`, `secondary_detection_v1_0_1`, `secondary_detection_v1_0_2`, `fake_demo`, `preprocessing_demo`, `validation_only_demo` — `8` plugins total: `5` real + `3` demo) MUST remain byte-for-byte untouched AND produce the **exact same SHA-256** before and after `CORE-03`!
- **W2-A Non-Interference Invariant:** W2-A's dedicated evaluation sealing helpers (`_is_link_or_junction_stat`, `_require_not_link_or_junction`, `_sync_directory_required`, `_verify_existing_root`, `_resolve_existing_confined_path`, `_prepare_evaluation_root`, `_prepare_evaluation_dir_chain`, `allocate_evaluation_staging`, `publish_evaluation_artifacts`) in `local_artifact_store.py` and `_execute_and_seal` in `workflow/evaluation.py` remain strictly intact; W2-D1 applies ONLY its scoped additions (`CORE-05`, `CORE-11`, `CORE-14`, `CORE-16`) cleanly atop committed W2-A (`8bc5c2c`, ADR 0011).
- **Database Migration Safety Invariant (`.agents/skills/database-migration-safety/SKILL.md`):** Zero schema/DDL drift in `W2-D1`; zero mutation of already-applied historical migrations `2c8c464e7661`–`d83e5a17c402`; any additive schema change (`W2-D2`) remains explicitly deferred per `W2D-D4`.

### 3.1 Cross-Wave Ownership & Sequencing Matrix (`W2-A`, `W2-B`, `W2-C`, `W2-E` — `W2D-DR-03` & `CW-GAP-03`)

To eliminate merge collisions, duplicate file creation, and conflicting edits across Wave 2 tracks, W2-D enforces the following explicit cross-wave file-ownership and sequencing contract (with `CW-GAP-03` resolved to include `tests/integration/test_evaluation_and_quality_gate.py` in W2-A's shared file count):

| Sibling Wave | Shared Files (`Count`) | Explicit Ownership & Sequencing Contract with W2-D |
| --- | --- | --- |
| **W2-A (`CORE-02`, committed `8bc5c2c`, ADR 0011)** | **`5` files (`CW-GAP-03` resolved):** `src/ai_lifecycle/infrastructure/local_artifact_store.py`, `src/ai_lifecycle/workflow/evaluation.py`, `tests/unit/test_local_artifact_store.py`, `tests/unit/test_model_evaluation_coordinator.py`, `tests/integration/test_evaluation_and_quality_gate.py` | **Completed ordering (`W2-A` -> `W2-D1`):** W2-A settled and committed (`8bc5c2c`) prior to `W2-D1`. `W2-D1` layers ONLY its scoped additions (`CORE-05` atomic audit & integration `AuditEvent` cleanup, `CORE-11`, `CORE-14` legacy read-path & `_seal_and_publish`/`_stream_file` `os.lstat()` parity, `CORE-16`) cleanly on top while preserving all W2-A evaluation-sealing helpers and `_execute_and_seal` intact. |
| **W2-B (`PLG-02`–`06`, committed `58a5a74`, ADR 0013)** | **`1` test alignment file (`0` plugin package edits):** `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` | W2-D leaves all `5` real plugin packages (`primary_cv`, `primary_cv_v1_0_1`, `secondary_detection`, `secondary_detection_v1_0_1`, `secondary_detection_v1_0_2`) and all `3` demo plugins `100%` byte-for-byte untouched with proven `0` SHA-256 drift. In `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` (added by W2-B `58a5a74`), `W2-D1` aligns the validation/evaluation coordinator fakes to `W2D-D2` (`capability_verifier=verify_capability_snapshot`) and `W2D-D3` (`AuditCommandService` fake) while preserving all `PLG-02`/`03`/`04` coordinator assertions. |
| **W2-C (`DOC-02`–`20`)** | `0` files | W2-D makes zero edits to repository documentation prose (`docs/technical-report.md`, `README.md`, `docs/demo-guide.md`, `docs/testing.md`, `CHANGELOG.md`). |
| **W2-E (`API/CLI/QA/REPO`)** | **`10` files in `W2-D1`** (`+1` conditional in `W2-D2`):<br>1. `tests/unit/test_domain_validation_coordinator.py` *(new)*<br>2. `alembic.ini` (`L89`)<br>3. `src/ai_lifecycle/workflow/service.py`<br>4. `src/ai_lifecycle/dataset/repository.py`<br>5. `src/ai_lifecycle/dataset/service.py`<br>6. `src/ai_lifecycle/plugin_management/service.py`<br>7. `src/ai_lifecycle/evaluation/service.py`<br>8. `src/ai_lifecycle/infrastructure/local_artifact_store.py`<br>9. `tests/unit/test_workflow_orchestrator_and_stage.py`<br>10. `tests/unit/test_local_artifact_store.py`<br>11. *(Conditional `W2-D2` only)* `tests/unit/test_database_target_guard.py` | **Explicit Per-File Coordination (Recommended ordering: `W2-A` -> `W2-D1` -> `W2-E1`/`W2-E2`/`W2-E3`):**<br>- **`tests/unit/test_domain_validation_coordinator.py` (Single Creator Ownership):** **`W2-D1` owns creating this new file** (since `W2-D1` changes `DomainValidationCoordinator.__init__` to `capability_verifier` and introduces `Tx1`/`Tx1b`/`Tx2` + atomic audit). When `W2-E2` (`QA-08`) lands afterward, `W2-E2` extends this file additively rather than creating a duplicate; if `W2-E2` ever lands first against `resolver_factory`, `W2-D1` migrates its fixtures cleanly to `capability_verifier` while preserving all `QA-08` assertions.<br>- **`alembic.ini` (`L89`, `MIG-03` vs `REPO-08`):** Single-owner comment edit; `W2-D1` comments out the placeholder `sqlalchemy.url` alongside `migrations/env.py`, and `W2-E3` skips `alembic.ini` if `W2-D1` lands first (symmetric with W2-E `§3`).<br>- **Audit Ownership (`CORE-05` vs `API-08` / `W2E-D2` Option A):** `W2-D1` owns atomic same-transaction `AuditEvent` writes inside Core `*CommandService` methods; W2-E API routers remain thin HTTP adapters and NEVER duplicate audit writes.<br>- **Disjoint Symbol Ownership in Shared Core Files:** In `workflow/service.py`, `dataset/service.py`, `plugin_management/service.py`, and `evaluation/service.py`, `W2-D1` edits `*CommandService` (+ `WorkflowStartCoordinator` and `WorkflowQueryService.derive_current_stage()`), whereas `W2-E1` adds ONLY new read-only `list_*`/`find_*` methods on `*QueryService`. In `dataset/repository.py`, `W2-D1` adds `populate_existing=True` on existing `get_*` methods while `W2-E1` adds read-only `list_*`/`find_*` methods. In `local_artifact_store.py`, `W2-D1` updates legacy read-path helpers (`_validate_logical_key`, `_ensure_safe_root`, `_resolve_confined_path`, `exists`/`get`/`verify`) while `W2-E1` adds only read-only `verify_root_accessible()` delegating to W2-A's `_verify_existing_root()`.<br>- **Shared Unit Tests:** In `test_workflow_orchestrator_and_stage.py`, `W2-D1` aligns atomic `CORE-05` + `CORE-07` + `CORE-15` assertions first, and `W2-E2` layers any remaining `QA-08` branch tests on top without re-introducing post-commit orchestrator audit assertions. In `test_local_artifact_store.py`, `W2-D1` adds `CORE-14` read-path/ancestor/DEL tests and `W2-E2` adds multi-threaded collision & `verify_root_accessible()` tests. In `test_database_target_guard.py` (untouched in `W2-D1`), `W2-D2` (if approved) updates only the Alembic head pin (`L224`) while preserving all `W2-E2` `QA-06` `tests/e2e` guards. |

---

## 4. Scope & Clean Two-Slice Decomposition

### 4.1 Sub-Slice `W2-D1` — Zero-Migration Core Security, Concurrency, Audit, Provenance & Persistence Hardening

| Slice / Finding(s) | File Path(s) | Action | Summary of Change |
| --- | --- | :---: | --- |
| **`CORE-03` Plugin Integrity** | `src/ai_lifecycle/plugin_management/loader.py`, `src/ai_lifecycle/plugin_management/artifact_integrity.py` | Modify | Reject bare `ai_lifecycle_plugins:<attr>` refs; replace `importlib.util.find_spec()` with zero-execution `importlib.machinery.PathFinder.find_spec()` + `SourceFileLoader` validation; hash full top-level plugin package directory (`W2D-D1`); reject symlinks, NTFS junctions, and non-regular files via direct `os.lstat()` + `os.open(O_NOFOLLOW)`/`fstat` stability checks in `compute_path_sha256()`. |
| **`CORE-04` Lock-Free Start & Validation** | `src/ai_lifecycle/plugin_management/errors.py`, `src/ai_lifecycle/plugin_management/resolver.py`, `src/ai_lifecycle/plugin_management/__init__.py`, `src/ai_lifecycle/workflow/__init__.py`, `src/ai_lifecycle/workflow/validation.py`, `src/ai_lifecycle/workflow/service.py`, `src/ai_lifecycle/workflow/orchestrator.py` | Modify | Add single-pass `verify_plugin_capabilities_snapshot()` and `PluginResolver.resolve_all_exact()` (1x hash instead of 4x) with exact failing-capability attribution on `MissingCapabilityImplementationError.capability` & `PluginResolutionError.required_capability`; migrate `DomainValidationCoordinator` to detached `verify_capability_snapshot()` (Tx1 -> detached verify -> Tx1b check -> detached `validate()` -> Tx2 commit); move `WorkflowCommandService.start_workflow()` plugin verification strictly BEFORE `FOR UPDATE` (1x hash) and re-verify `locked_configuration`, `locked_registration.capabilities`, release identity, and pinned IDs under lock without re-hashing; add lock-free detached `WorkflowStartCoordinator` exported from `workflow/__init__.py` and used by `WorkflowOrchestrator._step_start()`. |
| **`CORE-05` Atomic `28/28` Audit Wiring** | `src/ai_lifecycle/audit_provenance/events.py` (new), `audit_provenance/__init__.py`, `audit_provenance/schemas.py`, `audit_provenance/service.py`, `dataset/service.py`, `plugin_management/service.py`, `evaluation/service.py`, `workflow/service.py`, `workflow/validation.py`, `workflow/preprocessing.py`, `workflow/training.py`, `workflow/evaluation.py`, `workflow/orchestrator.py` | Create + Modify | Extract pure `events.py` + PEP 562 lazy provenance exports in `audit_provenance/__init__.py` (zero circular imports); wire all 10 missing + 15 orchestrator-detached `AuditEventType` emissions inside their owning atomic transactions; add `"workflow_id"` to `MODEL_VERSION_REGISTERED` details; remove detached `_emit_audit*` from `WorkflowOrchestrator`. |
| **`CORE-06` Atomic Pending Reviews** | `src/ai_lifecycle/human_review/repository.py`, `src/ai_lifecycle/human_review/service.py` | Modify | Add `ReviewTaskRepository.list_pending_evidence()` single-query `LEFT OUTER JOIN`; refactor `list_pending_review_tasks()` to validate joined pairs in one MVCC snapshot (zero N+1, zero `READ COMMITTED` split-read crash). |
| **`CORE-07` Orchestrator Hardening** | `src/ai_lifecycle/workflow/orchestrator.py` | Modify | Accept `IN_PROGRESS` in `_step_start()` (verifying `ML_ENGINEER` + ownership, skipping `start_workflow()`); inject optional `resolver_factory` / `capability_verifier`; derive exact `stage_reached` (`"QUALITY_GATE"` on `GATE_FAILED` or `QUALITY_GATE` failure, `"MODEL_REGISTRATION"` on `MODEL_REGISTRATION` failure). |
| **`CORE-08` Provenance DAG Completeness** | `src/ai_lifecycle/audit_provenance/schemas.py`, `src/ai_lifecycle/audit_provenance/provenance.py` | Modify | Resolve `preprocessing_operation` via `prepared_data_artifact.preprocessing_operation_id` when needed in all 3 `ProvenanceQueryService` methods; enforce all missing cross-edge invariants and reject `prepared_data_artifact` without `preprocessing_operation` in all 3 provenance views. |
| **`CORE-10`–`CORE-16` Hardening** | `workflow/training.py`, `workflow/evaluation.py`, `dataset/schemas.py`, `dataset/service.py`, `dataset/repository.py`, `plugin_management/schemas.py`, `plugin_management/service.py`, `evaluation/schemas.py`, `evaluation/models.py`, `workflow/schemas.py`, `workflow/stage_projection.py`, `workflow/service.py`, `workflow/preprocessing_contracts.py`, `workflow/evaluation_contracts.py`, `workflow/training_contracts.py`, `workflow/_snapshot_identity.py` (new), `model_lifecycle/contracts.py`, `common/immutable_json.py`, `infrastructure/local_artifact_store.py` | Create + Modify | Module-level `_INVOCATIONS` in `training.py` (`CORE-10`); remove `exists()` guard in `evaluation.py:575-577` (`CORE-11`); `ImmutableJSONObject` + non-blank constraints + finite policy metadata + `populate_existing=True` (`CORE-12`); reject `disable_plugin` on `INVALID` and `valid=True` + non-empty `violations` (`CORE-13`); clamp `completed_at` in `dataset/service.py` + `create_root=False` read path & DEL (`0x7f`) rejection in `local_artifact_store.py` (`CORE-14`); drop unused gate query & narrow `except` in `workflow/service.py` (`CORE-15`); delete `allow_synthetic_fake_artifacts`, fix `to_artifact_descriptor()` deep copy, deduplicate `same_json_value` & snapshot identity helpers, document LDM-27 (`CORE-16`). |
| **`MIG-01`/`MIG-03`/`MIG-04` (Zero-DDL)** | `src/ai_lifecycle/workflow/models.py`, `migrations/env.py`, `alembic.ini` | Modify | `Workflow.failure_reason` -> `JSONB(none_as_null=True)` (`MIG-01`); `ValidationResult.metadata_` -> `default=dict` (`MIG-04`); `migrations/env.py` offline `dialect_name="postgresql"` fallback + `disable_existing_loggers=False` + comment placeholder URL in `alembic.ini:89` (`MIG-03`). |
| **Tests & AST Alignment** | `tests/architecture/test_import_boundaries.py`, existing unit/integration tests listed in §2.2, plus new `tests/unit/test_domain_validation_coordinator.py`, `tests/unit/test_core_admin_audit_and_validation.py`, `tests/unit/test_migrations_env_offline.py` | Create + Modify | Align affected mocks/fakes (`test_preexecution_diagnostics.py`, `test_workflow_orchestrator_and_stage.py`, `test_human_review_contracts.py`, `test_source_preprocessing_coordinator.py`, `test_model_training_coordinator.py`, `test_model_evaluation_coordinator.py`, `test_domain_validation.py`) and add full regression matrix per §9.1. |

### 4.2 Sub-Slice `W2-D2` — Optional Additive Database Migration Package (Strictly Gated on Maintainer Decision `W2D-D4`)

| Slice / Finding(s) | File Path(s) | Action | Summary of Change |
| --- | --- | :---: | --- |
| **Additive Alembic Revision** | `migrations/versions/<new_rev>_add_w2d_indexes_null_backfill_and_checks.py` | Create | Single additive revision (`down_revision = "d83e5a17c402"`): adds active query-filter indexes (+ optional FK indexes per `W2D-D4`) (`MIG-02`), idempotent `UPDATE workflows SET failure_reason = NULL WHERE failure_reason = 'null'::jsonb` (`MIG-01`), and `ck_dataset_versions_version_positive` (`version >= 1`) (`MIG-04`), with uniform disposable-downgrade warning. |
| **ORM Schema Parity** | `workflow/models.py`, `human_review/models.py`, `audit_provenance/models.py`, `dataset/models.py`, `evaluation/models.py`, `model_lifecycle/models.py` | Modify | Declare matching `Index(...)` and `CheckConstraint(...)` in `__table_args__` so `alembic check` passes with zero diff. |
| **Migration Guard & Qualification** | `tests/integration/database_target_guard.py`, `tests/unit/test_database_target_guard.py`, `tests/integration/test_wp03_migrations.py`, `tests/integration/test_wp05_clean_migration_qualification.py`, `tests/integration/test_w2d2_migrations.py` (new) | Create + Modify | Advance expected head revision pin from `d83e5a17c402` to `<new_rev>` and verify upgrade, historical preservation (`'null'::jsonb` -> `NULL` without touching real failure reasons), `alembic check` parity, and disposable downgrade/re-upgrade. |

---

## 5. Exclusions

- **`W2-D2` additive database migration deferred per `W2D-D4`:** Zero Alembic revisions created or edited; head stays `d83e5a17c402`; `database_target_guard.py`, `test_wp03_migrations.py`, and `test_wp05_clean_migration_qualification.py` remain untouched.
- **Explicitly excluded findings & modules (owned by other waves or separate governance):**
  - `CORE-01` (`src/ai_lifecycle/workflow/review.py` — accepted in Wave 1 / ADR 0009).
  - `CORE-02` (W2-A evaluation staging & sealing in `local_artifact_store.py` & `workflow/evaluation.py` — preserved untouched by W2-D1).
  - `CORE-09` (untracked deferred-cloud `M3-010` GCS files — separate Maintainer repo-hygiene action).
  - `PLG-01` (accepted W1-B / ADR 0010) and `PLG-02`–`PLG-06` (accepted W2-B `58a5a74` / ADR 0013; all `8` plugin packages under `src/ai_lifecycle_plugins/*` remain byte-for-byte untouched in W2-D1).
  - `DOC-02`–`DOC-20` (`docs/technical-report.md`, `README.md`, `docs/demo-guide.md`, `docs/testing.md`, `CHANGELOG.md` — accepted W2-C `2c70795` / ADR 0012 and W2-B `58a5a74` / ADR 0013; zero doc prose edits in W2-D1).
  - `API-01`–`API-10`, `CLI-01`–`CLI-06`, `QA-01`–`QA-11`, `REPO-04`–`REPO-08` (`src/ai_lifecycle/api/*`, `src/ai_lifecycle/cli/*`, CI/verify tooling — W2-E scope; shared Core/test files and `API-08`/`REPO-08`/`QA-08` coordination are governed explicitly by §3.1, and `API-08` is satisfied cleanly at the Core service layer by `W2-D1` `CORE-05` per `W2E-D2` Option A).
  - `src/ai_lifecycle/infrastructure/artifact_store.py` (frozen Q1 lexical helper — untouched).
  - Historical applied migrations `2c8c464e7661` through `d83e5a17c402` (preserved byte-for-byte per `W2D-D5`).
  - `docs/current.md`, `docs/agent/current_stage.md`, `docs/reviews/`, `docs/review-snapshots/`, `docs/adr/`, `pyproject.toml`, `scripts/*`, and the `15` pre-existing dirty tracked worktree files (`graphify-out/graph.json` is gitignored/untracked and updated only by `graphify update .`).
  - Live PostgreSQL connections during offline execution; Git staging, committing, branching, or remote publication (`SECURITY HOLD = ACTIVE`).

---

## 6. Modules, Interfaces, and Detailed Technical Design

### 6.1 `CORE-03` — Zero-Execution Plugin Resolution, Direct `os.lstat()` Hashing & Hash-Compatibility Proof

#### 6.1.1 Complete Repository-Wide `python://` Artifact Reference Audit (64 Hits at `2e17b02`)

| Reference Form | Observed Locations | Count | Top-Level Package Ref (`len(parts) == 2`)? |
| --- | --- | ---: | :---: |
| `python://ai_lifecycle_plugins.primary_cv:plugin` | `cli/seed.py:43`, `primary_cv/plugin.py:6`, `tests/contract/`, `tests/e2e/` | 7 | **Yes (`2` segments)** |
| `python://ai_lifecycle_plugins.secondary_detection:plugin` | `cli/seed.py:44`, `secondary_detection/*.py`, `tests/contract/`, `tests/e2e/`, `tests/unit/` | 10 | **Yes (`2` segments)** |
| `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` | `cli/seed.py:45`, `secondary_detection_v1_0_1/*.py`, `tests/contract/`, `tests/unit/` | 8 | **Yes (`2` segments)** |
| `python://ai_lifecycle_plugins.fake_demo:plugin` | `tests/contract/`, `tests/integration/`, `tests/unit/` | 10 | **Yes (`2` segments)** |
| `python://ai_lifecycle_plugins.preprocessing_demo:plugin` | `tests/contract/`, `tests/integration/`, `tests/unit/` | 10 | **Yes (`2` segments)** |
| `python://ai_lifecycle_plugins.validation_only_demo:plugin` | `tests/contract/`, `tests/integration/` | 2 | **Yes (`2` segments)** |
| Synthetic / negative unit test strings (`primary_demo`, `other`, `test`, `os`, `subprocess`, `bad`, etc.) | `tests/unit/test_plugin_loader.py`, `test_api_routes.py`, `test_seed_secondary_detection.py`, coordinator negative tests | 17 | **Yes (valid synthetic refs have `2` segments)** |
| **Multi-segment submodule refs (`python://ai_lifecycle_plugins.<pkg>.<submod>:<attr>`)** | *None anywhere in `src/` or `tests/`* | **`0`** | — |
| **Bare namespace refs (`python://ai_lifecycle_plugins:<attr>`)** | *None anywhere in `src/` or `tests/`* | **`0`** | — |

#### 6.1.2 Empirical Zero-Drift Hash Compatibility Proof for ALL 8 Existing Plugins (`5` Real + `3` Demo)

Verified post-implementation via `LocalPluginArtifactHasher().hash_reference(...)` vs `compute_path_sha256(<pkg_dir>)`:

| Plugin Package | Package Ref (`python://ai_lifecycle_plugins.<pkg>:plugin`) | Observed Baseline & Post-W2-D1 SHA-256 | Directory Hash (`compute_path_sha256(<pkg_dir>)`) | Drift After `CORE-03` |
| --- | --- | --- | --- | :---: |
| `primary_cv` (`1.0.0`) | `...:plugin` | `sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b` | **Exact match** | **`0` (IDENTICAL)** |
| `primary_cv_v1_0_1` (`1.0.1`, W2-B) | `...:plugin` | `sha256:7b99769577a030e2ac1ce599649d495158385d7b5b3104268fafef26bc642f48` | **Exact match** | **`0` (IDENTICAL)** |
| `secondary_detection` (`1.0.0`) | `...:plugin` | `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1` | **Exact match** | **`0` (IDENTICAL)** |
| `secondary_detection_v1_0_1` (`1.0.1`) | `...:plugin` | `sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7` | **Exact match** | **`0` (IDENTICAL)** |
| `secondary_detection_v1_0_2` (`1.0.2`, W2-B) | `...:plugin` | `sha256:1ee42029cb4ca8ac1b46be7310b9cac4d091894c0107b2f75ca93f8c2b7d613b` | **Exact match** | **`0` (IDENTICAL)** |
| `fake_demo` (`1.0.0`) | `...:plugin` | `sha256:4da1328a80fa43eedf0cd10efe9e3fe1b2467dd71b43a9b9f136edf9454bea75` | **Exact match** | **`0` (IDENTICAL)** |
| `preprocessing_demo` (`1.0.0`) | `...:plugin` | `sha256:915d2310f60500641655212b347101a04eca06530b0696108b3c1e768fd1203d` | **Exact match** | **`0` (IDENTICAL)** |
| `validation_only_demo` (`1.0.0`) | `...:plugin` | `sha256:0fd2b905d6f51e74ede7c5a7c047a5f8b22777b561ddbc38d0ff86fef44b5eee` | **Exact match** | **`0` (IDENTICAL)** |

**Proof of zero drift:** `compute_path_sha256()` preserves the exact digest framing (`_HASH_FORMAT_PREFIX = b"ai-lifecycle-plugin-artifact-v1\x00"`, sorted `relative_path.as_posix()` UTF-8 bytes with 8-byte big-endian lengths, raw file bytes, excluding `__pycache__` and `.pyc`). None of the `8` plugin packages contain symlinks, junctions, or non-regular files, and all `8` resolve to the exact same package directories. Therefore, **all `8/8` existing hashes are 100% unchanged** (enforced directly in `tests/unit/test_plugin_artifact_integrity.py::test_zero_drift_hashes_for_all_real_and_demo_plugins`).

#### 6.1.3 Zero-Execution Resolution Design (`loader.py` & `artifact_integrity.py`) & Decision `W2D-D1`

1. **`LocalPythonPluginLoader.parse_reference()` (`src/ai_lifecycle/plugin_management/loader.py:88-91`):**
   - Tighten `_is_allowed_module(module_name)`: reject bare `module_name == self._ALLOWED_NAMESPACE` (`python://ai_lifecycle_plugins:<attr>` must raise `InvalidPluginArtifactReferenceError`, because the root namespace is not a plugin release!). Require `module_name.startswith(f"{self._ALLOWED_NAMESPACE}.")` (minimum 2 segments: `ai_lifecycle_plugins.<pkg>`).
   - **Submodule Reference Policy (`W2D-D1` — `ACCEPTED BY MAINTAINER`: Option A2):**
     - **Option A2 (Accepted & Implemented):** Permit `python://ai_lifecycle_plugins.<pkg>.<submod...>:<attr>` in `parse_reference()`, verify statically via `PathFinder.find_spec` (zero code execution) that every submodule segment resolves to a real `.py` `SourceFileLoader` inside `ai_lifecycle_plugins/<pkg>/`, AND **always hash the entire top-level plugin package root `ai_lifecycle_plugins/<pkg>/`**. Any hypothetical external DB row previously registered with a submodule ref changes hash intentionally (from single-file hash to full-package hash, closing the bypass), while zero existing repository refs (`0` submodule refs) are affected.
     - *(Option A1 was not selected.)*
2. **Zero-Execution Static Resolution (`LocalPluginArtifactHasher._resolve_artifact_path_without_import()`, updated per `W2D-DR-01`):**
   - **Critical Regular-Package Shadowing Discovery (`W2D-DR-01`):** Live `src/ai_lifecycle_plugins/__init__.py` makes `ai_lifecycle_plugins` a **regular package**, not a PEP 420 namespace package. Empirically verified on Python 3.12: calling `importlib.machinery.PathFinder.find_spec("ai_lifecycle_plugins", sys.path)` in a single call stops at the **first** matching `sys.path` entry and never discovers a shadowed second `ai_lifecycle_plugins` tree later on `sys.path`. By contrast, scanning each unique `sys.path` entry independently via `PathFinder.find_spec("ai_lifecycle_plugins", [entry])` discovers **all** candidate roots (regular OR namespace packages) while executing **ZERO** lines of any `__init__.py` or submodule and adding **ZERO** entries to `sys.modules`!
   - Exact resolution steps (replacing `importlib.util.find_spec` at `artifact_integrity.py:66`):
     1. Parse `reference = self._loader.parse_reference(artifact_ref)` -> `parts = reference.module_name.split(".")` (`parts[0] == "ai_lifecycle_plugins"`, `pkg = parts[1]`).
     2. Discover ALL candidate `ai_lifecycle_plugins` roots **without importing `ai_lifecycle_plugins`**:
        - Iterate over every unique entry in `sys.path` (normalizing `""` to `os.getcwd()`): call `entry_spec = importlib.machinery.PathFinder.find_spec("ai_lifecycle_plugins", [entry])`.
          - If `entry_spec is not None`: if `entry_spec.submodule_search_locations is None` (stray non-package `ai_lifecycle_plugins.py` file on `sys.path`), raise `PluginArtifactIntegrityError(artifact_ref, "plugin namespace resolved to non-package module")`; else collect every location from `entry_spec.submodule_search_locations`.
        - If `"ai_lifecycle_plugins"` is already in `sys.modules`: ALSO collect every location from `getattr(sys.modules["ai_lifecycle_plugins"], "__path__", ())` and record the active loaded namespace locations `active_ns_real_paths`.
        - Else record the active first-match namespace locations `active_ns_real_paths` from `PathFinder.find_spec("ai_lifecycle_plugins", sys.path)` (the exact root(s) Python's `importlib.import_module("ai_lifecycle_plugins")` will bind).
        - Validate EVERY candidate namespace directory `loc_path = Path(loc)` via direct `os.lstat(loc_path)`: reject symlink/NTFS junction (`_is_link_or_junction_stat`) and non-directory (`not stat.S_ISDIR(info.st_mode)`), deduplicating by `os.path.normcase(os.path.realpath(loc_path))`. Require non-empty `ns_locations`.
     3. Locate top-level plugin package `f"ai_lifecycle_plugins.{pkg}"` across **EVERY** entry in `ns_locations` via `importlib.machinery.PathFinder.find_spec(f"ai_lifecycle_plugins.{pkg}", [str(loc)])`:
        - Deduplicate matched specs by normalized real path; if `0` matches -> raise `PluginArtifactIntegrityError(artifact_ref, "module could not be resolved")`.
        - If `> 1` distinct matches across `ns_locations` -> raise `PluginArtifactIntegrityError(artifact_ref, "plugin package resolved ambiguously across multiple sys.path locations")` (catches shadowing regardless of whether `ai_lifecycle_plugins` is a regular package, PEP 420 namespace package, or already imported in `sys.modules`!).
        - Verify the winning `loc` belongs to `active_ns_real_paths` (so a package sitting behind a shadowing first-match `ai_lifecycle_plugins` directory on `sys.path` or outside an already-loaded `sys.modules["ai_lifecycle_plugins"].__path__` is rejected deterministically as shadowed rather than hashed from a different root than `import_module()` would load!).
        - Require `isinstance(pkg_spec.loader, importlib.machinery.SourceFileLoader)` and `pkg_spec.origin` is a non-empty local `.py` path (rejects `.pyc`-only/sourceless/extension/namespace packages!).
        - Inspect `Path(pkg_spec.origin)` with direct `os.lstat()` rejecting symlinks, NTFS junctions, and non-regular files (`not stat.S_ISREG`).
        - If `pkg_spec.submodule_search_locations is not None`:
          - Require `len(list(pkg_spec.submodule_search_locations)) == 1`.
          - Set `artifact_root = Path(locations[0])`; inspect `artifact_root` via direct `os.lstat()` rejecting symlinks/NTFS junctions and non-directories (`not stat.S_ISDIR`), and verify `Path(pkg_spec.origin).parent.resolve(strict=True) == artifact_root.resolve(strict=True)`.
        - Else (standalone `ai_lifecycle_plugins/<pkg>.py`):
          - If `len(parts) > 2`, raise `PluginArtifactIntegrityError(artifact_ref, "submodule reference requires a package directory")`.
          - Set `artifact_root = Path(pkg_spec.origin)`.
     4. If `len(parts) > 2` (Option A2): walk each remaining segment `seg` in `parts[2:]` via `sub_spec = importlib.machinery.PathFinder.find_spec(dotted, [str(cur_dir)])`, requiring `sub_spec is not None`, `isinstance(sub_spec.loader, importlib.machinery.SourceFileLoader)`, direct `os.lstat()` non-link/non-junction + `S_ISREG` on `sub_spec.origin` (and `S_ISDIR` on intermediate package directories), and `Path(sub_spec.origin).resolve(strict=True).is_relative_to(artifact_root.resolve(strict=True))`. For intermediate segments before the leaf, require `sub_spec.submodule_search_locations` of length 1 and advance `cur_dir`.
     5. **`sys.modules` Cache Consistency Check (`W2D-DR-01`):** For `f"ai_lifecycle_plugins.{pkg}"` and (when `len(parts) > 2`) every dotted prefix up to `reference.module_name`: if the module is already present in `sys.modules`, inspect its `__file__` (via direct `os.lstat()` + `resolve(strict=True)`) and any `__path__` entries; if `__file__` is missing/non-regular/link or resolves outside `artifact_root.resolve(strict=True)` (or does not match the statically resolved `origin`), raise `PluginArtifactIntegrityError(artifact_ref, "cached module in sys.modules does not match verified artifact root")`. Likewise, in `LocalPythonPluginLoader.load(artifact_ref)` (`loader.py:69-86`), after `importlib.import_module(reference.module_name)`, verify `module.__spec__` uses `SourceFileLoader`, `module.__file__` is a non-link regular `.py` file via `os.lstat()`, and its resolved path lies inside the top-level plugin package root (raising `PluginArtifactLoadError` on mismatch).
     6. Return `artifact_root` (always the entire top-level `<pkg>` directory or single-file `<pkg>.py`).

#### 6.1.4 Direct `os.lstat()` Symlink/NTFS Junction Rejection & Stable File Reads in `compute_path_sha256(path: Path)`
   - **Zero calls to `Path.is_symlink()`, `Path.is_junction()`, or `Path.rglob()`** (matching `W2A-DR-04` so Windows Python 3.12 `ntpath.isjunction()` never swallows `PermissionError` or `OSError`!).
   - Define `_is_link_or_junction_stat(info: os.stat_result) -> bool` checking `stat.S_ISLNK(info.st_mode)` and `getattr(info, "st_reparse_tag", 0) in (IO_REPARSE_TAG_SYMLINK, IO_REPARSE_TAG_MOUNT_POINT)`.
   - Inspect `path` directly with `root_info = os.lstat(path)` BEFORE calling `resolve()`:
     - If `_is_link_or_junction_stat(root_info)`: raise `ValueError("artifact path must not be a symlink or junction")`.
     - If `stat.S_ISREG(root_info.st_mode)`: reject `.pyc`; read bytes via `_read_regular_file_bytes(path)` (`os.lstat` -> `os.open(path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)` -> `os.fstat(fd)` confirming `S_ISREG` & `_stat_identity` match -> read chunks -> post-read `os.fstat(fd)` + `os.lstat(path)` identity match); hash with `relative_path = path.name`.
     - If `stat.S_ISDIR(root_info.st_mode)`: compute `resolved_root = path.resolve(strict=True)`; walk iteratively using `os.scandir(current_dir)`:
       - For EVERY entry: call `entry_info = os.lstat(entry_path)` directly (do NOT use `entry.is_file(follow_symlinks=True)`).
       - If `_is_link_or_junction_stat(entry_info)`: **immediately raise `ValueError("artifact tree must not contain symlinks or junctions")`** (even for entries named `__pycache__` or `*.pyc`!).
       - If `stat.S_ISDIR(entry_info.st_mode)`: if `entry.name == "__pycache__"`, skip descending; else verify `Path(entry_path).resolve(strict=True).is_relative_to(resolved_root)` and push onto stack.
       - Else if `stat.S_ISREG(entry_info.st_mode)`: if `entry.name.endswith(".pyc")`, skip; else append `(rel_posix, Path(entry_path))`.
       - Else (FIFO/socket/device/etc.): raise `ValueError("artifact tree contains unsupported non-regular entry")`.
       - **Empty-package rejection (preserved from `artifact_integrity.py:36-37`, `W2D-DR-01`):** After scanning, `if not files: raise ValueError(f"artifact path contains no hashable files: {path}")` (translated by `hash_reference()` into `PluginArtifactIntegrityError`).
       - Sort collected entries by `rel_posix`, read every file via `_read_regular_file_bytes()`, and feed exact v1 framing bytes into `hashlib.sha256()`.
     - Otherwise: raise `ValueError(f"artifact path is neither a regular file nor directory: {path}")`.
   - **Honest platform caveat (matching `W2A-D5`):** On Windows Python 3.12 (`getattr(os, "O_NOFOLLOW", 0) == 0`), `compute_path_sha256()` eliminates application-level symlink/junction traversal and detects concurrent leaf replacement via `lstat`/`fstat` stability checks, relying on host OS permissions (`W2A-D5`: read-only `RX` on `runtime` for `AILifecycleCore`) against concurrent external directory swaps; P0 plugins execute in-process with Core ([implementation-plan.md](../implementation-plan.md#L437)).

---

### 6.2 `CORE-04` — Lock-Free Detached Plugin Verification & 1x Hashing (`start_workflow` & `DomainValidationCoordinator`)

```mermaid
sequenceDiagram
    participant Caller as "Caller / Orchestrator"
    participant DB as "PostgreSQL (Short Tx)"
    participant Det as "Detached Verifier (0 DB Locks)"
    participant Plug as "Plugin Capability (0 DB Locks)"

    Note over Caller,DB: DomainValidationCoordinator (Tx1 -> Detached Verify -> Tx1b -> Detached Validate -> Tx2)
    Caller->>DB: "Tx1: SELECT Workflow FOR UPDATE, read source + plugin reg, pin DTOs"
    DB-->>Caller: "Commit & close Tx1 (lock released)"
    Caller->>Det: "verify_capability_snapshot(verification_input) [1x hash + import]"
    Det-->>Caller: "ResolvedCapability(ValidationCapability)"
    Caller->>DB: "Tx1b (read-only): Check Workflow/source/reg still ACTIVE & unchanged (0 writes)"
    DB-->>Caller: "Close Tx1b (if disabled/invalid: jump to Tx2 FOR UPDATE failure commit)"
    Caller->>Plug: "handle.validate(validation_input)"
    Plug-->>Caller: "ValidationOutput"
    Caller->>DB: "Tx2: SELECT Workflow FOR UPDATE, re-check pins & release identity, ValidationResult + AuditEvent, commit"

    Note over Caller,DB: WorkflowStartCoordinator (Tx1 -> Detached 1x Verify -> Tx2)
    Caller->>DB: "Tx1: Read Workflow(CREATED), datasets, reg, policy (0 FOR UPDATE)"
    DB-->>Caller: "Close Tx1"
    Caller->>Det: "verify_plugin_capabilities_snapshot(reg, required_caps) [1x hash for all 3-4 caps]"
    Det-->>Caller: "dict[PluginCapability, ResolvedCapability]"
    Caller->>DB: "Tx2: SELECT Workflow FOR UPDATE, re-check pins & reg identity, IN_PROGRESS/FAILED + AuditEvent, commit"
```

#### 6.2.1 Single-Pass Multi-Capability Verification (`plugin_management/resolver.py`)

Add two public APIs (exported in `plugin_management/__init__.py`) that hash, load, and validate the plugin **EXACTLY ONCE** for all required capabilities:

```python
def verify_plugin_capabilities_snapshot(
    registration: PluginRegistrationSnapshot,
    required_capabilities: Sequence[PluginCapability],
    *,
    validator: PluginRegistrationValidator | None = None,
) -> dict[PluginCapability, ResolvedCapability]:
```

Execution rules:
1. Validate `registration` is `ACTIVE` and `VALID` (else `PluginResolutionError`) and validate every `cap` in `required_capabilities` is declared in `registration.capabilities` (raising `PluginResolutionError` naming the first missing capability, preserving exact `required_capability` diagnostic attribution!).
2. Build ONE `RegisterPluginCommand` (using `json_object_value(registration.registration_metadata)`) and call `plugin = (validator or PluginRegistrationValidator()).validate(validation_command)` **ONCE** (1x `compute_path_sha256`, 1x `importlib.import_module`).
3. For each `cap` in `required_capabilities` (in caller order): call `handle = build_capability_handle(plugin, cap)` and populate `ResolvedCapability(...)`. Return the mapping.

Also add `PluginResolver.resolve_all_exact(self, plugin_id: str, version: str, required_capabilities: Sequence[PluginCapability]) -> dict[PluginCapability, ResolvedCapability]` using the exact same single-pass `self._validator.validate(...)` call (1x DB query, 1x hash, 1x load), while keeping `PluginResolver.resolve_exact()` 100% backward-compatible for single-capability callers!

#### 6.2.2 `DomainValidationCoordinator` Migration (`src/ai_lifecycle/workflow/validation.py`) — Decision `W2D-D2`

1. **Constructor signature (`W2D-D2`):** Align with `SourcePreprocessingCoordinator`, `ModelTrainingCoordinator`, and `ModelEvaluationCoordinator`:
   ```python
   class DomainValidationCoordinator:
       def __init__(
           self,
           session_factory: Callable[[], Session],
           *,
           capability_verifier: Callable[
               [PluginCapabilityVerificationInput], ResolvedCapability
           ] = verify_capability_snapshot,
       ) -> None:
   ```
   - All production callers (`api/dependencies.py:116`, `cli/main.py:51`, `test_p0_lifecycle_scenarios.py:362`, and 5 other integration suites) pass only `(factory)` -> 100% compatible!
   - The 3 legacy test call sites in `tests/integration/test_domain_validation.py` (`L241`, `L297`, `L432`) and 1 AST assertion in `tests/architecture/test_import_boundaries.py:99` (`"ai_lifecycle.plugin_management.resolver.PluginResolver"` -> `"ai_lifecycle.plugin_management.verify_capability_snapshot"`) are updated cleanly in `W2-D1`.
2. **Exact 3-phase lock-free execution (`Tx1` -> detached `verify_capability_snapshot()` -> `Tx1b` fresh check -> detached `handle.validate()` -> `Tx2` atomic completion + audit):**
   - **Tx1 (short, `Workflow FOR UPDATE`, DB-only, ZERO hashing/import):** Lock `Workflow FOR UPDATE`, check ownership (`_check_request`), verify no existing `ValidationResult`, `IN_PROGRESS`, validate `LifecycleConfig`, `source` (`id` match & non-blank `manifest_ref`), `registration` (`id` match, `ACTIVE`, `VALID`, declares `VALIDATION`), build pure DTOs `(pinned_workflow, pinned_source, verification_input, validation_input)`. Any DB-only `_TechnicalFailure` fails `Workflow -> FAILED` atomically + emits `DOMAIN_VALIDATION_EXECUTION_FAILED` inside Tx1. Release lock & close Tx1!
   - **Detached Verification (ZERO DB session/transaction/lock):** Invoke `resolved = self._verifier(verification_input)`. On `PluginManagementError`, delegate to `self._complete(pinned, pinned_source, verification_input, actor, failure_reason=PLUGIN_UNAVAILABLE)` (Tx2 under `Workflow FOR UPDATE`). On identity/capability/handle mismatch (`plugin_registration_id`, `plugin_id`, `version`, `capability_type`, `isinstance(handle, ValidationCapability)`), delegate to `self._complete(..., failure_reason=CONTEXT_INVALID)`.
   - **Tx1b (STRICTLY READ-ONLY, ZERO writes/mutations, closed BEFORE `handle.validate()` — `W2D-DR-02`):** Open a brief read-only session (no `FOR UPDATE`, **NEVER mutates `Workflow` or inserts `AuditEvent`**) to re-check `Workflow`, existing `ValidationResult`, `source`, and `registration`, then **close Tx1b before taking any action**:
     - If `Workflow` moved out of `IN_PROGRESS`, `_to_snapshot(workflow) != pinned`, a `ValidationResult` already exists, `not same_dataset_version_snapshot(source, pinned_source)`, or `not same_plugin_release_identity(reg, verification_input)`: abort before invoking `handle.validate()` and delegate to `self._complete(...)` (or raise `ValidationContextChangedError` / `InvalidWorkflowTransitionError` / `DuplicateValidationResultError` after verifying under `Tx2` `FOR UPDATE`).
     - If `reg` was concurrently disabled/invalidated (`reg.status is not PluginStatus.ACTIVE or reg.validation_status is not PluginValidationStatus.VALID or PluginCapability.VALIDATION not in reg.capabilities`): close Tx1b without writing anything and delegate to `self._complete(pinned, pinned_source, verification_input, actor, failure_reason=PLUGIN_UNAVAILABLE)` (which acquires `Workflow FOR UPDATE`, re-checks ownership + `IN_PROGRESS` + pinned snapshot/source/identity, and atomically commits `FAILED` + `DOMAIN_VALIDATION_EXECUTION_FAILED` — or raises `InvalidWorkflowTransitionError`/`ValidationContextChangedError` if another writer already moved the Workflow!).
   - **Detached Invocation (ZERO DB session/transaction/lock):** Call `output = handle.validate(validation_input)`. `SQLAlchemyError` and `BaseException` propagate cleanly; ordinary `Exception` classifies as `EXECUTION_FAILED`; `_validate_output(output)` validates strict `ValidationOutput` + `_ValidationEvidence` (including `CORE-13` `valid=True` + non-empty `violations` rejection -> `OUTPUT_INVALID`).
   - **Tx2 (`_complete`, `Workflow FOR UPDATE` — `W2D-DR-02`):** Acquire `Workflow FOR UPDATE`, re-check `_check_request(session, pinned.id, actor)`, `_to_snapshot(workflow) == pinned`, `same_dataset_version_snapshot(source, pinned_source)`, and **`same_plugin_release_identity(reg, verification_input)` ONLY** (matching sibling coordinators `preprocessing.py:187`, `training.py:282`, and `evaluation.py:216`: because `ACTIVE`/`VALID` eligibility was already enforced in `Tx1` and re-confirmed in `Tx1b` right before `handle.validate()`, a post-invocation administrative `disable_plugin()` does NOT invalidate already-computed historical `ValidationResult` evidence per `docs/plugin-registry.md` §10–§11 / LDM-38!). Any identity drift raises `ValidationContextChangedError`. Otherwise atomically persist `ValidationResult` + optional `Workflow -> VALIDATION_FAILED` (or `Workflow -> FAILED`) + matching `AuditEvent` (`DOMAIN_VALIDATION_COMPLETED` / `DOMAIN_VALIDATION_REJECTED` / `DOMAIN_VALIDATION_EXECUTION_FAILED`) in ONE transaction!

#### 6.2.3 Lock-Free `WorkflowStartCoordinator` & Zero-Lock-Held-I/O `WorkflowCommandService.start_workflow()` (`workflow/service.py`)

1. **New `WorkflowStartCoordinator` (in `src/ai_lifecycle/workflow/service.py`, exported from `workflow/__init__.py`):**
   - Takes `(session_factory, *, capability_verifier=None, resolver_factory=None)`.
   - **True zero-session, zero-transaction, zero-row-lock detached start** used by `WorkflowOrchestrator._step_start()` (and available for W2-E's `POST /workflows/{id}/start`):
     - **Tx1 (STRICTLY READ-ONLY, ZERO `FOR UPDATE`, ZERO ORM mutations):** Authorize `ML_ENGINEER`, read `Workflow` (`WorkflowNotFoundError` / `WorkflowOwnershipError`), verify `require_transition(workflow.state, WorkflowState.IN_PROGRESS)` (`InvalidWorkflowTransitionError` otherwise). Validate DB-only pins (`LifecycleConfig`, `source_dv`, `eval_dv`, `registration` ACTIVE/VALID + required capabilities declared, `policy` ACTIVE). Capture either `phase_a_failure: WorkflowFailureReason | None` (without mutating `workflow`!) or pinned `(pinned_registration, required_capabilities)`, then close Tx1!
     - **Detached Plugin Verification (ZERO DB session/transaction/lock — skipped if `phase_a_failure is not None`):**
       - Default path (`capability_verifier is None` and `resolver_factory is None`): call `verify_plugin_capabilities_snapshot(pinned_registration, required_capabilities)` **ONCE** (1x plugin hash for all 3–4 capabilities!).
       - Custom `capability_verifier`: call per required capability detached outside any DB session.
       - Verify every `ResolvedCapability` matches exact `(plugin_registration_id, plugin_id, version, capability_type)` (`PINNED_CONTEXT_MISMATCH` on drift; `PluginManagementError` -> `CAPABILITY_UNAVAILABLE` with exact failing capability). Capture any failure as `phase_a_failure` (still **ZERO** DB mutations!).
     - **Tx2 (`SELECT ... FOR UPDATE` atomic commit — DB-only fast re-checks, ZERO re-hashing under lock — `W2D-DR-02`):**
       1. Acquire `Workflow FOR UPDATE` (`WorkflowNotFoundError` if missing).
       2. Re-check ownership (`WorkflowOwnershipError`) AND `require_transition(workflow.state, WorkflowState.IN_PROGRESS)` **FIRST** — so a concurrent winning start that already moved the workflow to `IN_PROGRESS` (or `FAILED`) causes the losing caller to raise `InvalidWorkflowTransitionError` rather than overwriting the winner with a stale Phase-A failure!
       3. Re-verify all DB-only pins under lock (`LifecycleConfig`, `source_dv`, `eval_dv`, `policy` ACTIVE, and `registration` still `ACTIVE`/`VALID` with all required capabilities).
       4. If `phase_a_failure is None` and locked DB checks pass: verify `same_plugin_release_identity(locked_registration, pinned_registration)` (pure DB metadata/hash-column equality — **ZERO filesystem hashing or plugin import inside the row lock!**). If plugin release identity drifted between Tx1 and Tx2 -> classify as `PINNED_CONTEXT_MISMATCH`.
       5. Compute final outcome (`locked_db_failure` or `phase_a_failure` or identity-drift `PINNED_CONTEXT_MISMATCH`): mutate `workflow.state` (`IN_PROGRESS` or `FAILED`), flush `workflow`, emit `WORKFLOW_STARTED` or `WORKFLOW_START_FAILED` atomically in Tx2, commit!
2. **Caller-Owned `Session` Path (`WorkflowCommandService.start_workflow(workflow_id, actor)` — `W2D-DR-02`):**
   - Preserves exact caller-controlled `commit()`/`rollback()` semantics (`tests/integration/test_workflow_service.py:599`) AND `FOR UPDATE` serialization (`L728-775`) while fixing BOTH `CORE-04` defects with identical Phase-A/B race safety:
     - **Phase A (BEFORE acquiring `FOR UPDATE` row lock — STRICTLY READ-ONLY, ZERO ORM mutations/flushes):**
       1. Enforce `require_role(actor, Role.ML_ENGINEER)`, read `workflow = self._repository.get(workflow_id)` (unlocked read!), verify ownership & `require_transition(workflow.state, WorkflowState.IN_PROGRESS)`.
       2. Validate DB-only context (`LifecycleConfig`, `source_dv`, `eval_dv`, `registration` ACTIVE/VALID + required capabilities, `policy` ACTIVE), capturing `phase_a_failure: WorkflowFailureReason | None` without modifying `workflow`.
       3. If DB-only checks pass, verify plugin capabilities **ONCE** outside the `FOR UPDATE` lock (`verify_plugin_capabilities_snapshot()` when default resolver is used; or `resolver.resolve_all_exact()` when a non-overridden `PluginResolver` is passed; or `resolver.resolve_exact()` only when a caller injects a custom test subclass/mock overriding `resolve_exact` — preserving `RecordingResolver`/`WrongIdentityResolver`/`Mock(spec=PluginResolver)` tests!). Validate capability identity (`PINNED_CONTEXT_MISMATCH` / `CAPABILITY_UNAVAILABLE`) into `phase_a_failure`, still performing **ZERO** ORM mutations!
     - **Phase B (`FOR UPDATE` row lock — DB-only fast re-checks, ZERO filesystem hashing or plugin import inside lock):**
       1. Acquire `workflow = self._repository.get_for_update(workflow_id)`, re-check ownership & `require_transition(workflow.state, WorkflowState.IN_PROGRESS)` **FIRST** (losing concurrent start ALWAYS raises `InvalidWorkflowTransitionError`, never clobbering a concurrent winner with a stale Phase-A failure!).
       2. Re-verify DB-only pins (`LifecycleConfig`, `source_dv`, `eval_dv`, `policy` ACTIVE, `registration` still `ACTIVE`/`VALID` with required capabilities) and, when `phase_a_failure is None`, verify `same_plugin_release_identity(locked_registration, pinned_registration)` (on drift: `PINNED_CONTEXT_MISMATCH`, zero re-hashing under lock!).
       3. Apply final `IN_PROGRESS` or `FAILED` transition (`require_transition(...)`), flush `workflow`, emit `WORKFLOW_STARTED` or `WORKFLOW_START_FAILED` via `AuditCommandService(self._session).record_event(...)` in the **same caller transaction**, and return `_to_snapshot(workflow)`!
   - **Honest scope note:** When called with an externally-owned `Session`, `WorkflowCommandService.start_workflow()` eliminates both 4x hashing and `FOR UPDATE` lock-held I/O, though the caller's outer DB session remains open; callers that own a `session_factory` (`WorkflowOrchestrator`, and future `POST /workflows/{id}/start` in W2-E) use `WorkflowStartCoordinator` for true zero-session/zero-connection detached verification.

---

### 6.3 `CORE-05` — Atomic `28/28` `AuditEventType` Wiring & Circular-Import-Free `audit_provenance` Decoupling

#### 6.3.1 Eliminating the `audit_provenance` Circular Import Trap

At baseline `2e17b02`, `audit_provenance/__init__.py:9` eagerly imports `ProvenanceQueryService` (`provenance.py`), which eagerly imports `DatasetQueryService`, `PluginRegistryQueryService`, `QualityGatePolicyQueryService`, `WorkflowQueryService`, `ModelLifecycleQueryService`, and `HumanReviewQueryService`. Meanwhile `audit_provenance/service.py:11` imports `schemas.py`, which imports snapshots from all 6 modules at `L119-142`. Adding top-level `AuditCommandService` imports to `dataset/service.py`, `plugin_management/service.py`, `evaluation/service.py`, or `workflow/service.py` would trigger a circular `ImportError`.

**Clean Decoupling Design:**
1. Create `src/ai_lifecycle/audit_provenance/events.py` containing ONLY `_AuditProvenanceDTO`, `AuditEventType`, `_validate_identifier_label`, `RecordAuditEventCommand`, and `AuditEventSnapshot` (depends solely on stdlib, `pydantic`, and `ai_lifecycle.common.immutable_json` — **zero** domain-module imports!).
2. Update `src/ai_lifecycle/audit_provenance/service.py` to import from `ai_lifecycle.audit_provenance.events` (zero imports from `dataset`, `plugin_management`, `evaluation`, `workflow`, `model_lifecycle`, or `human_review`).
3. Re-export `AuditEventType`, `RecordAuditEventCommand`, and `AuditEventSnapshot` in `src/ai_lifecycle/audit_provenance/schemas.py` (100% backward-compatible for all existing imports!).
4. Update `src/ai_lifecycle/audit_provenance/__init__.py` to eagerly export audit-only symbols (`AuditCommandService`, `AuditQueryService`, `AuditEventType`, `RecordAuditEventCommand`, `AuditEventSnapshot`, errors) and expose provenance symbols (`ProvenanceQueryService`, `WorkflowProvenanceView`, `ModelProvenanceView`, `ReviewDecisionProvenanceView`) via PEP 562 `__getattr__` (paired with `if TYPE_CHECKING:` imports for strict `mypy` parity!).
5. **Verified AST compliance:** Every Core command service imports only `ai_lifecycle.audit_provenance.events` and `ai_lifecycle.audit_provenance.service` — zero foreign `.models`/`.repository` imports, zero `dataset -> workflow` or `evaluation -> workflow` imports, and zero circular imports under ANY import order!

#### 6.3.2 Complete `28 / 28` Atomic `AuditEventType` Emission Matrix

Every event below is recorded via `AuditCommandService(session).record_event(...)` inside the **exact same database transaction** as the entity mutation (if the transaction rolls back, BOTH the entity write AND the `AuditEvent` roll back atomically). **Zero detached post-commit `_emit_audit()` transactions remain in `WorkflowOrchestrator`.**

| # | `AuditEventType` | Atomic Owner & Exact Transaction | `target_type` / `target_id` | `actor_id` | Canonical `details` Payload |
| --- | --- | --- | --- | --- | --- |
| 1 | `DATASET_REGISTERED` | `DatasetCommandService.register_dataset()` (caller Tx) | `"dataset"` / `dataset.id` | `actor.actor_id` | `{"name": dataset.name}` |
| 2 | `DATASET_VERSION_CREATED` | `DatasetCommandService.create_dataset_version()` (caller Tx) | `"dataset_version"` / `dv.id` | `actor.actor_id` | `{"dataset_id": str(dataset.id), "version": dv.version, "content_identity": dv.content_identity}` |
| 3 | `PLUGIN_REGISTERED` | `PluginRegistryCommandService.register_plugin()` (caller Tx) | `"plugin_registration"` / `reg.id` | `actor.actor_id` | `{"plugin_id": reg.plugin_id, "version": reg.version, "domain_type": reg.domain_type, "artifact_hash": reg.artifact_hash}` |
| 4 | `PLUGIN_ENABLED` | `PluginRegistryCommandService.enable_plugin()` (caller Tx) | `"plugin_registration"` / `reg.id` | `actor.actor_id` | `{"plugin_id": reg.plugin_id, "version": reg.version, "previous_status": prev.value, "status": reg.status.value}` |
| 5 | `PLUGIN_DISABLED` | `PluginRegistryCommandService.disable_plugin()` (caller Tx) | `"plugin_registration"` / `reg.id` | `actor.actor_id` | `{"plugin_id": reg.plugin_id, "version": reg.version, "previous_status": prev.value, "status": reg.status.value}` |
| 6 | `QUALITY_GATE_POLICY_REGISTERED` | `QualityGatePolicyCommandService.register_policy()` (caller Tx) | `"quality_gate_policy"` / `pol.id` | `actor.actor_id` | `{"policy_key": pol.policy_key, "version": pol.version, "combination_rule": pol.combination_rule.value}` |
| 7 | `QUALITY_GATE_POLICY_DISABLED` | `QualityGatePolicyCommandService.disable_policy()` (caller Tx) | `"quality_gate_policy"` / `pol.id` | `actor.actor_id` | `{"policy_key": pol.policy_key, "version": pol.version, "previous_status": prev.value, "status": pol.status.value}` |
| 8 | `WORKFLOW_CREATED` | `WorkflowCommandService.create_workflow()` (caller Tx) | `"workflow"` / `wf.id` | `actor.actor_id` | `{"state": wf.state.value, "plugin_registration_id": str(wf.plugin_registration_id), "quality_gate_policy_id": str(wf.quality_gate_policy_id)}` |
| 9 | `WORKFLOW_STARTED` | `WorkflowCommandService.start_workflow()` & `WorkflowStartCoordinator` Tx2 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"state": wf.state.value}` |
| 10 | `WORKFLOW_START_FAILED` | `WorkflowCommandService.start_workflow()` & `WorkflowStartCoordinator` Tx2 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"state": wf.state.value, "failure_reason": reason_dict}` |
| 11 | `DOMAIN_VALIDATION_COMPLETED` | `DomainValidationCoordinator._complete()` Tx2 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "validation_result_id": str(res.id), "valid": True}` |
| 12 | `DOMAIN_VALIDATION_REJECTED` | `DomainValidationCoordinator._complete()` Tx2 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "validation_result_id": str(res.id), "valid": False}` |
| 13 | `DOMAIN_VALIDATION_EXECUTION_FAILED` | `DomainValidationCoordinator` Tx1 / Tx2 `_fail()` (under `Workflow FOR UPDATE`; Tx1b is strictly read-only) | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "failure_reason": reason_dict}` |
| 14 | `PREPROCESSING_COMPLETED` | `SourcePreprocessingCoordinator._complete_or_fail_running()` Tx3 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "preprocessing_operation_id": str(op.id), "prepared_data_artifact_id": str(art.id)}` |
| 15 | `PREPROCESSING_FAILED` | `SourcePreprocessingCoordinator` Tx1/Tx2/Tx3 failure paths | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "preprocessing_operation_id": ... (if created), "failure_reason": reason_dict}` |
| 16 | `TRAINING_STARTED` | `ModelTrainingCoordinator._admit_running()` Tx2 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "training_run_id": str(run.id)}` |
| 17 | `TRAINING_COMPLETED` | `ModelTrainingCoordinator._complete_or_fail_running()` Tx3 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"training_run_id": str(run.id)}` |
| 18 | `TRAINING_FAILED` | `ModelTrainingCoordinator` Tx1/Tx2/Tx3 failure paths | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "training_run_id": ... (if created), "failure_reason": reason_dict}` |
| 19 | `MODEL_VERSION_REGISTERED` | `ModelTrainingCoordinator._register_or_fail_model_version()` Tx4 | `"model_version"` / `mv.id` | `actor.actor_id` | **`{"workflow_id": str(wf.id), "model_version_id": str(mv.id), "training_run_id": str(run.id)}`** |
| 20 | `MODEL_REGISTRATION_FAILED` | `ModelTrainingCoordinator._record_registration_failure()` Tx4 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "training_run_id": str(run.id), "failure_reason": reason_dict}` |
| 21 | `EVALUATION_STARTED` | `ModelEvaluationCoordinator._admit_running()` Tx2 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "evaluation_run_id": str(run.id)}` |
| 22 | `EVALUATION_COMPLETED` | `ModelEvaluationCoordinator._complete_or_fail_running()` Tx3 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"evaluation_run_id": str(run.id), "evaluation_result_id": str(res.id)}` |
| 23 | `EVALUATION_FAILED` | `ModelEvaluationCoordinator` Tx1/Tx2/Tx3/recovery failure paths | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "evaluation_run_id": ... (if created), "failure_reason": reason_dict}` |
| 24 | `QUALITY_GATE_EVALUATED` | `ModelEvaluationCoordinator._run_quality_gate_unlocked()` Tx4 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "quality_gate_result_id": str(gate.id), "decision": gate.decision.value}` |
| 25 | `QUALITY_GATE_EXECUTION_FAILED` | `ModelEvaluationCoordinator._run_quality_gate_unlocked()` Tx4 | `"workflow"` / `wf.id` | `actor.actor_id` | `{"workflow_state": wf.state.value, "failure_reason": reason_dict}` |
| 26 | `REVIEW_TASK_CREATED` | Already atomic in `workflow/review.py:209` | `"review_task"` / `task.id` | `actor.actor_id` | `{"workflow_id": str(wf.id), "quality_gate_result_id": str(gate.id)}` |
| 27 | `REVIEW_TASK_CREATION_FAILED` | Already atomic in `workflow/review.py:293` | `"workflow"` / `wf.id` | `actor.actor_id` | `{"stage": "REVIEW_TASK_CREATION", "failure_code": ...}` |
| 28 | `REVIEW_DECISION_RECORDED` | Already atomic in `workflow/review.py:117` | `"review_decision"` / `dec.id` | `actor.actor_id` | `{"workflow_id": str(wf.id), "review_task_id": str(task.id), "decision": ...}` |

#### 6.3.3 Test-Fake & Integration Cleanup Impact Audit for `CORE-05`

Moving audit writes into owning command services and coordinators affects specific unit/integration test harnesses (identified exhaustively from live source inspection):
1. `tests/unit/test_preexecution_diagnostics.py:74-76, 239, 305, 309` (`W2D-DR-02`): At `L74-76`, `_build_service()` currently mocks only `repository.get_for_update` (not `repository.get`) — configure `repository.get.return_value = workflow` alongside `repository.get_for_update.return_value = workflow` (and verify Phase-A unlocked read + verification occurs strictly before `get_for_update()`!). At `L239, 305, 309`, `session = Mock(spec=Session)` currently asserts `case.session.flush.assert_called_once_with()`. Because `start_workflow()` now flushes `workflow` and records `WORKFLOW_STARTED`/`WORKFLOW_START_FAILED` via `AuditCommandService(self._session)` (which also calls `self._session.add(event)` + `self._session.flush()`), align `test_preexecution_diagnostics.py` to assert `AuditEvent` recording + exact flush behavior (`flush.call_count == 2`, `commit.assert_not_called()`, `rollback.assert_not_called()`), AND preserve `flush.assert_not_called()` on unauthorized/error paths (`L265, L294, L333`)!
2. `tests/unit/test_source_preprocessing_coordinator.py`, `tests/unit/test_model_training_coordinator.py`, `tests/unit/test_model_evaluation_coordinator.py`: Extend `FakeSession` / `_install_*fakes` to monkeypatch `AuditCommandService` with a transactional in-memory `FakeAuditCommands` (matching `tests/unit/test_human_review_coordinator.py:397`), asserting both positive atomic event capture AND rollback discard!
3. `tests/unit/test_workflow_orchestrator_and_stage.py`: Remove assertions expecting `WorkflowOrchestrator` itself to emit duplicate post-commit audit events when coordinators are `MagicMock`s; instead verify `WorkflowOrchestrator` delegates atomically with **zero** post-commit audit transactions (`audit_store.recorded_commands == []` for mocked steps 2–6).
4. `tests/integration/test_domain_validation.py:302`: Update `assert writes == ({ValidationResult} if valid else {Workflow, ValidationResult})` to include `AuditEvent`, and add `delete(AuditEvent)` cleanup to committed integration test fixtures (`test_domain_validation.py`, `test_workflow_service.py`, `test_evaluation_and_quality_gate.py`, `test_model_lifecycle_and_training.py`, `test_source_preprocessing.py`, `test_audit_and_provenance_integration.py`).

---

### 6.4 `CORE-06` — Single-Query MVCC-Atomic `list_pending_review_tasks()` (`human_review/repository.py` & `service.py`)

1. In `src/ai_lifecycle/human_review/repository.py`, add `ReviewTaskRepository.list_pending_evidence()`:
   ```python
   def list_pending_evidence(
       self, *, limit: int | None = None
   ) -> list[tuple[ReviewTask, ReviewDecision | None]]:
       """Read PENDING ReviewTasks and optional ReviewDecisions in one MVCC statement."""
       statement = (
           select(ReviewTask, ReviewDecision)
           .outerjoin(ReviewDecision, ReviewDecision.review_task_id == ReviewTask.id)
           .where(ReviewTask.status == ReviewTaskStatus.PENDING)
           .order_by(ReviewTask.created_at.asc(), ReviewTask.id.asc())
           .execution_options(populate_existing=True)
       )
       if limit is not None:
           statement = statement.limit(limit)
       return [(row[0], row[1]) for row in self._session.execute(statement).all()]
   ```
   Keep existing `list_pending()` intact for repository compatibility.
2. In `src/ai_lifecycle/human_review/service.py:193-202`, replace the N+1 loop with:
   ```python
   def list_pending_review_tasks(self, limit: int | None = None) -> tuple[ReviewTaskSnapshot, ...]:
       if limit is not None and (type(limit) is not int or limit < 1):
           raise ValueError("limit must be a positive integer when provided")
       pairs = self._task_repo.list_pending_evidence(limit=limit)
       return tuple(
           self._validated_pair(task_row, decision_row)[0]
           for task_row, decision_row in pairs
       )
   ```
3. **Guarantee:** PostgreSQL evaluates the single `LEFT OUTER JOIN` under one statement MVCC snapshot, so a concurrent `record_decision()` commit (which updates `review_tasks.status = 'COMPLETED'` and inserts `review_decisions` atomically in one transaction) is observed as either `(PENDING, None)` or excluded (`COMPLETED`), eliminating both N+1 queries and the `READ COMMITTED` split-read crash while still failing fast on genuinely corrupted `(PENDING, decision)` rows via `_validated_pair()`.
4. **Test alignment:** Add `list_pending_evidence()` to `_FakeTaskRepo` in `tests/unit/test_human_review_contracts.py:488` and add unit + live PostgreSQL concurrent completion regression tests.

---

### 6.5 `CORE-07` — `WorkflowOrchestrator` `IN_PROGRESS` Entry, DI Overrides & Exact `stage_reached` (`workflow/orchestrator.py`)

1. **Constructor signature (100% backward-compatible):**
   ```python
   def __init__(
       self,
       session_factory: Callable[[], Session],
       validation_coordinator: DomainValidationCoordinator,
       preprocessing_coordinator: SourcePreprocessingCoordinator,
       training_coordinator: ModelTrainingCoordinator,
       evaluation_coordinator: ModelEvaluationCoordinator,
       human_review_coordinator: HumanReviewCoordinator,
       audit_service: Callable[[Session], AuditCommandService] = AuditCommandService,
       *,
       resolver_factory: Callable[[Session], PluginResolver] | None = None,
       capability_verifier: Callable[
           [PluginCapabilityVerificationInput], ResolvedCapability
       ] | None = None,
   ) -> None:
   ```
2. **Step 1 (`_step_start`) exact behavior:**
   - Enforces `require_role(actor, Role.ML_ENGINEER)`.
   - Inspects `Workflow` in a short read transaction:
     - Missing -> `WorkflowNotFoundError(workflow_id)`.
     - `workflow.initiated_by != actor.actor_id` -> `WorkflowOwnershipError(workflow_id)`.
     - **`workflow.state is WorkflowState.IN_PROGRESS`:** Returns `WorkflowSnapshot` immediately WITHOUT calling `start_workflow()` and WITHOUT emitting a duplicate `WORKFLOW_STARTED` event; orchestration proceeds to Step 2. *(Linear P0 semantics preserved: if downstream stages were already recorded, each coordinator's strict `*AlreadyRecordedError` guard still applies; `WorkflowOrchestrator` never fabricates mid-stage retry/resume semantics.)*
     - **`workflow.state is WorkflowState.CREATED`:** Delegates to `WorkflowStartCoordinator` (forwarding `resolver_factory` / `capability_verifier`, running detached 1x plugin verification and committing `IN_PROGRESS`/`FAILED` + `WORKFLOW_STARTED`/`WORKFLOW_START_FAILED` atomically in Tx2).
     - **Any other state (`WAITING_FOR_REVIEW`, `VALIDATION_FAILED`, `GATE_FAILED`, `APPROVED`, `REJECTED`, `FAILED`):** Raises `InvalidWorkflowTransitionError(workflow.state, WorkflowState.IN_PROGRESS)`.
3. **Exact `stage_reached` mapping table:**

| Orchestrator Stop Condition | `final_state` | Previous `stage_reached` | Corrected `stage_reached` |
| --- | --- | --- | --- |
| Step 1 start pre-execution failure | `FAILED` | `"START"` | `"START"` (unchanged) |
| Step 2 validation rejected (`valid=False`) or technical failure | `VALIDATION_FAILED` / `FAILED` | `"VALIDATION"` | `"VALIDATION"` (unchanged) |
| Step 3 preprocessing technical failure | `FAILED` | `"PREPROCESSING"` | `"PREPROCESSING"` (unchanged) |
| Step 4 training failure (`failure_reason.stage == "TRAINING"`) | `FAILED` | `"TRAINING"` | `"TRAINING"` (unchanged) |
| Step 4 model registration failure (`failure_reason.stage == "MODEL_REGISTRATION"`) | `FAILED` | `"TRAINING"` *(bug)* | **`"MODEL_REGISTRATION"`** |
| Step 5 evaluation failure (`failure_reason.stage == "EVALUATION"`) | `FAILED` | `"EVALUATION"` | `"EVALUATION"` (unchanged) |
| Step 5 Quality Gate FAIL (`WorkflowState.GATE_FAILED`) | `GATE_FAILED` | `"EVALUATION"` *(bug)* | **`"QUALITY_GATE"`** |
| Step 5 Quality Gate technical failure (`failure_reason.stage == "QUALITY_GATE"`) | `FAILED` | `"EVALUATION"` *(bug)* | **`"QUALITY_GATE"`** |
| Step 6 review task created | `WAITING_FOR_REVIEW` | `"WAITING_FOR_REVIEW"` | `"WAITING_FOR_REVIEW"` (unchanged) |
| Step 6 review task creation failed | `FAILED` | `"REVIEW_TASK_CREATION_FAILED"` | `"REVIEW_TASK_CREATION_FAILED"` (unchanged) |

*(Verified caller impact: `tests/unit/test_api_routes.py:447,456` and `tests/unit/test_cli.py:98` ALREADY expect `"QUALITY_GATE"`; `tests/e2e/test_p0_lifecycle_scenarios.py:570,589` ALREADY accepts `("EVALUATION", "QUALITY_GATE")`; `tests/unit/test_workflow_orchestrator_and_stage.py:859` is updated from `"EVALUATION"` to `"QUALITY_GATE"` and `L802` adds `assert outcome.stage_reached == "MODEL_REGISTRATION"`.)*

---

### 6.6 `CORE-08` — Strict Cross-Edge DAG Invariants (`audit_provenance/schemas.py` & `provenance.py`)

#### 6.6.1 `ProvenanceQueryService` Resolution Fixes (`src/ai_lifecycle/audit_provenance/provenance.py`)

In **all three** query methods (`get_workflow_provenance`, `get_model_provenance`, `get_review_decision_provenance`):
1. If `training_run is not None and training_run.prepared_data_artifact_id is not None`:
   - If `prepared_data_artifact is None`: fetch via `self._dataset_query.get_prepared_data_artifact(training_run.prepared_data_artifact_id)`; if `None`, raise `ProvenanceIntegrityError`! *(Closes the existing parity gap in live `provenance.py:109-115` where `get_workflow_provenance` currently omits the `if prepared_data_artifact is None: raise ProvenanceIntegrityError(...)` check already enforced in `get_model_provenance` `L224-228` and `get_review_decision_provenance` `L392-396` — `W2D-DR-04`!)*
   - If `preprocessing_operation is None`: resolve via `self._dataset_query.get_preprocessing_operation(prepared_data_artifact.preprocessing_operation_id)`; if `None`, raise `ProvenanceIntegrityError`!
2. If `evaluation_run is not None and evaluation_run.prepared_data_artifact_id is not None`:
   - If `prepared_data_artifact is None`: fetch via `self._dataset_query.get_prepared_data_artifact(evaluation_run.prepared_data_artifact_id)` (raising `ProvenanceIntegrityError` if `None`) and ensure `preprocessing_operation` is resolved via `prepared_data_artifact.preprocessing_operation_id` (raising `ProvenanceIntegrityError` if `None`).
3. Keep zero foreign `.models`/`.repository` imports (uses exclusively public `DatasetQueryService.get_preprocessing_operation()`!).

#### 6.6.2 Complete Cross-Edge Invariant Matrix Across All 3 Provenance Views (`audit_provenance/schemas.py`)

| Edge Invariant | `WorkflowProvenanceView` | `ModelProvenanceView` | `ReviewDecisionProvenanceView` |
| --- | :---: | :---: | :---: |
| `workflow.source_dataset_version_id == source_dataset_version.id` | Existing | **NEW** | **NEW** |
| `workflow.evaluation_dataset_version_id == evaluation_dataset_version.id` | Existing | Existing | **NEW** |
| `workflow.plugin_registration_id == plugin_registration.id` | Existing | **NEW** | **NEW** |
| `workflow.quality_gate_policy_id == quality_gate_policy.id` | Existing | Existing | **NEW** |
| `prepared_data_artifact is not None` => `preprocessing_operation is not None` AND `prepared_data_artifact.preprocessing_operation_id == preprocessing_operation.id` | **NEW (non-null req)** | **NEW (non-null req)** | **NEW (non-null req)** |
| `preprocessing_operation is not None` => `workflow_id == workflow.id`, `source_dataset_version_id == source_dataset_version.id`, `plugin_registration_id == plugin_registration.id` | **NEW (source + plugin)** | **NEW (source + plugin)** | **NEW (source + plugin)** |
| `training_run is not None` => `workflow_id == workflow.id`, `source_dataset_version_id == source_dataset_version.id`, `plugin_registration_id == plugin_registration.id` | **NEW (source + plugin)** | Existing | Existing |
| `training_run.prepared_data_artifact_id is not None` => `prepared_data_artifact is not None` AND `prepared_data_artifact.id == training_run.prepared_data_artifact_id` | **NEW** | **NEW** | **NEW** |
| `model_version is not None` => `training_run is not None` AND `model_version.training_run_id == training_run.id` | Existing | Existing | Existing |
| `evaluation_run is not None` => `workflow_id == workflow.id`, `model_version is not None` AND `evaluation_run.model_version_id == model_version.id`, `evaluation_dataset_version_id == evaluation_dataset_version.id`, `plugin_registration_id == plugin_registration.id` | **NEW (all 3)** | **NEW (eval_dv + plugin)** | **NEW (plugin)** |
| `evaluation_run.prepared_data_artifact_id is not None` => `prepared_data_artifact is not None` AND `prepared_data_artifact.id == evaluation_run.prepared_data_artifact_id` | **NEW** | **NEW** | **NEW** |
| `evaluation_result` -> `evaluation_run`, `quality_gate_result` -> `evaluation_result` & `quality_gate_policy`, `review_task` -> `quality_gate_result`, `review_decision` -> `review_task` | Existing | Existing | Existing |

---

### 6.7 `CORE-10` through `CORE-16` — Precision Line-by-Line Specifications

1. **`CORE-10` (`src/ai_lifecycle/workflow/training.py:131-154, 368`):**
   - Add module-level `_INVOCATIONS = _TrainingInvocationGuard()` (capacity `128`), matching `validation.py:73` and `evaluation.py:132`.
   - In `ModelTrainingCoordinator.__init__`:
     ```python
     self._invocations = (
         _INVOCATIONS
         if max_concurrent_invocations == 128
         else _TrainingInvocationGuard(capacity=max_concurrent_invocations)
     )
     ```
2. **`CORE-11` (`src/ai_lifecycle/workflow/evaluation.py:575-577` post-W2-A; `L595-597` at `2e17b02`):**
   - Replace `if self._artifact_store.exists(pinned_eval_dataset.manifest_ref): eval_local_path = self._artifact_store.get(...)` with direct `eval_local_path = self._artifact_store.get(pinned_eval_dataset.manifest_ref)`.
   - Missing `local://` evaluation manifest raises `ArtifactNotFoundError` (subclass of `ArtifactStoreError`), caught at `L578` -> `EvaluationFailureCode.INPUT_UNAVAILABLE`. (Verified zero existing tests pass `materialize_eval_manifest=False`!)
3. **`CORE-12` (`dataset/schemas.py`, `dataset/service.py`, `dataset/repository.py`, `plugin_management/schemas.py`, `plugin_management/service.py`, `plugin_management/resolver.py`, `evaluation/schemas.py`):**
   - `dataset/schemas.py`:
     - Add `extra="forbid", validate_default=True` on `RegisterDatasetCommand`, `CreateDatasetVersionCommand`, `DatasetSnapshot`, `DatasetVersionSnapshot`.
     - Enforce `StringConstraints(strip_whitespace=True, min_length=1, max_length=255)` on `RegisterDatasetCommand.name` and `StringConstraints(strip_whitespace=True, min_length=1)` on `CreateDatasetVersionCommand.manifest_ref` and `content_identity`. Keep `description: str` allowing `""` (used by `test_domain_validation.py:83` and `test_workflow_service.py:81`!).
     - Change `metadata` on all 4 models to `ImmutableJSONObject` (default `{}` on commands), rejecting non-finite floats (`NaN`/`Inf`) and recursively freezing nested dicts/lists (`MappingProxyType`/`tuple`).
   - `dataset/service.py`: Revalidate commands (`model_validate(command.model_dump(warnings=False))`), persist `metadata_=json_object_value(command.metadata)` (plain JSON dict for JSONB), and pass `json_object_value(entity.metadata_)` into `_to_dataset_snapshot` / `_to_dataset_version_snapshot`.
   - `dataset/repository.py`: Add `populate_existing=True` to `get_dataset()` (`L95`), `get_dataset_for_update()` (`L98`), and `get_dataset_version()` (`L108`).
   - `plugin_management/schemas.py`, `service.py`, `resolver.py`: Change `RegisterPluginCommand.registration_metadata` and `PluginRegistrationSnapshot.registration_metadata` to `ImmutableJSONObject`; use `json_object_value(...)` in `service.py:43, 87` and `resolver.py:89, 133` so nested `MappingProxyType` is never sent raw to SQLAlchemy JSONB.
   - `evaluation/schemas.py:45-85`: Replace custom `_METADATA_ADAPTER` / `_freeze_metadata` / `_serialize_metadata` on `_PolicyDefinition` with `ImmutableJSONObject` (rejecting `NaN`/`Inf` in policy metadata while keeping 100% compatibility with `tests/unit/test_quality_gate_policy_schemas.py`!).
   - **Verified Caller & FastAPI Serialization Audit (`W2D-DR-05`):** `ImmutableJSONObject` already declares `PlainSerializer(json_object_value, return_type=dict[str, Any])`, preserving FastAPI/Pydantic JSON serialization cleanly with zero response-schema breakage. Only ONE test in the entire repository compares a nested list inside `DatasetVersionSnapshot.metadata` (`tests/integration/test_domain_validation.py:258`: `.metadata == {"source": {"items": ["original"]}}`) — explicitly updated to `.metadata == {"source": {"items": ("original",)}}` (or `.model_dump(mode="json")["metadata"] == ...`).
4. **`CORE-13` (`plugin_management/service.py:98-113`, `workflow/schemas.py:236-251`):**
   - In `PluginRegistryCommandService.disable_plugin()`: reject `registration.status is PluginStatus.INVALID` with `InvalidPluginStatusTransitionError(plugin_registration_id, "an INVALID registration may not be disabled")`.
   - In `_ValidationEvidence` (`workflow/schemas.py:236-251`): add `@model_validator(mode="after")` raising `ValueError("Validation evidence cannot be valid=True with blocking violations")` when `self.valid and self.violations`. Caught in `validation.py:_validate_output()` as `ValidationFailureCode.OUTPUT_INVALID` (`Workflow -> FAILED`, zero `ValidationResult`). (Verified `0` existing tests create `valid=True` with non-empty `violations`.)
5. **`CORE-14` (`dataset/service.py:159, 193`, `infrastructure/local_artifact_store.py:165-177, 346-430, 646-694` post-W2-A — `W2D-DR-03` & `W2D-DR-05`):**
   - In `DatasetCommandService.fail_preprocessing()` (`L159`) and `complete_preprocessing()` (`L193`): compute `now = datetime.now(UTC)` and `completed_at = max(now, operation.started_at) if operation.started_at is not None else now`.
   - In `LocalArtifactStore` (preserving all W2-A private evaluation-sealing helpers at `L852-1589` untouched):
     - `_validate_logical_key()` (`L165-177`, check at `L170`): change `ord(ch) < 32` to `ord(ch) < 32 or ord(ch) == 0x7F` (rejects ASCII DEL `0x7f` with `ArtifactReferenceError`).
     - `_ensure_safe_root(self, *, create_root: bool = True) -> Path` (`L346-371`):
       - Walk every segment of `base` via direct `_require_not_link_or_junction(current, "Artifact root path must not contain symlinks or junctions", allow_missing=True)` (direct `os.lstat()`, zero `Path.is_symlink`/`Path.is_junction`):
         - **Non-directory ancestor guard (`W2D-DR-03`, mirroring W2-A `_prepare_evaluation_root` `L948-954`):** `if seg_info is not None and not stat.S_ISDIR(seg_info.st_mode): raise ArtifactConfinementError("Artifact root path collides with non-directory")` (prevents regular-file ancestors of `ARTIFACT_ROOT` from leaking `NotADirectoryError` or being misclassified as `ArtifactNotFoundError`!).
       - When `create_root=True` (write paths): `base.mkdir(parents=True, exist_ok=True)` (`FileExistsError` -> `ArtifactConfinementError`, `OSError` -> `ArtifactStorageIOError`), then verify `base_info = _require_not_link_or_junction(base, ..., allow_missing=False, missing_error=ArtifactStorageIOError)` and `stat.S_ISDIR(base_info.st_mode)` -> `return base.resolve(strict=True)`.
       - When `create_root=False` (read paths `exists`/`get`/`verify` — **ZERO `mkdir`!**): verify `base_info = _require_not_link_or_junction(base, "Artifact root path must not contain symlinks or junctions", allow_missing=False, missing_error=ArtifactNotFoundError)` and `stat.S_ISDIR(base_info.st_mode)` (else `ArtifactConfinementError("Artifact root must be an ordinary directory")`) -> `return base.resolve(strict=True)` (`FileNotFoundError` -> `ArtifactNotFoundError`, `OSError` -> `ArtifactStorageIOError`).
     - `_resolve_confined_path()` (`L373-430`):
       - Pass `create_root=create_parents` into `self._ensure_safe_root(create_root=create_parents)`.
       - For intermediate segments under `create_parents=False`: replace legacy `_is_link_or_junction(current)` / `current.exists()` / `current.is_dir()` (`L386, L421-422`) with direct `seg_info = _require_not_link_or_junction(current, "Artifact directory path must not traverse symlinks or junctions", allow_missing=True)`: if `seg_info is None`, raise `ArtifactNotFoundError("Artifact does not exist")` immediately; if `not stat.S_ISDIR(seg_info.st_mode)`, raise `ArtifactConfinementError("Artifact parent path is not an ordinary directory")`!
       - For `leaf` (`L425-426`): replace legacy `_is_link_or_junction(leaf)` with `_require_not_link_or_junction(leaf, "Artifact file path must not be a symlink or junction", allow_missing=True)` so symlink/junction leaves raise `ArtifactConfinementError` and `PermissionError` is never silently swallowed.
     - `get()` (`L646-659`), `exists()` (`L661-672`), and `verify()` (`L674-694`):
       - Replace legacy `_is_link_or_junction(path)` (`L649, L664`) with direct `_require_not_link_or_junction(...)` / `os.lstat()`.
       - In `exists()`: catch `ArtifactNotFoundError` from `_resolve_confined_path(..., create_parents=False)` (covering missing root OR missing intermediate parent directory) and return `False` without creating `ARTIFACT_ROOT`, while symlink/junction/non-dir root/ancestor/parent/leaf still raises `ArtifactConfinementError`!
       - In `get()` and `verify()`: propagate `ArtifactNotFoundError` cleanly on missing root or missing intermediate directory with zero directory creation, and propagate `ArtifactConfinementError` on symlink/junction/non-dir root/ancestor/parent/leaf.
6. **`CORE-15` (`workflow/service.py:380-404`, `workflow/stage_projection.py:51-144`):**
   - In `WorkflowQueryService.derive_current_stage()` (`service.py:380-390`): remove the unused `gate_result = eval_query.find_quality_gate_result_by_evaluation_result(...)` query and narrow `except Exception:` (`L389`) to `except (ValidationError, ValueError, TypeError):`.
   - In `derive_stage_from_workflow_snapshots()` (`stage_projection.py:51-144`): retain optional keyword parameters `workflow_id: uuid.UUID | None = None` and `quality_gate_result: object | None = None` for 100% caller compatibility across all 13 existing tests in `test_workflow_orchestrator_and_stage.py`, documenting clearly in the docstring why `IN_PROGRESS` with `EvaluationResult` remains `WorkflowDisplayStage.QUALITY_GATE` until `ReviewTask` creation moves `WorkflowState` to `WAITING_FOR_REVIEW`.
7. **`CORE-16` (`workflow/training.py`, `model_lifecycle/contracts.py`, `common/immutable_json.py`, `workflow/*_contracts.py`, `workflow/_snapshot_identity.py`, `evaluation/models.py`):**
   - Delete dead `allow_synthetic_fake_artifacts` parameter, attribute, and 45-line `fake://` branch (`workflow/training.py:363, 369, 1044-1088`; verified `0` callers in `src/` and `tests/`).
   - Fix `ProducedModelArtifactEvidence.to_artifact_descriptor()` (`model_lifecycle/contracts.py:183-188`) to pass `metadata=json_object_value(self.metadata)` (deep plain `dict`/`list`, zero nested `MappingProxyType`).
   - Add `same_json_value(left: Any, right: Any) -> bool` to `src/ai_lifecycle/common/immutable_json.py`, import it in `preprocessing_contracts.py`, `evaluation_contracts.py`, `training_contracts.py` (keeping `_same_json_value` re-export alias in `preprocessing_contracts.py` so `tests/unit/test_preprocessing_contracts.py:31` stays green!).
   - Extract shared `same_dataset_version_snapshot()` and `same_plugin_release_identity()` into internal `src/ai_lifecycle/workflow/_snapshot_identity.py` used by `validation.py`, `service.py`, `preprocessing.py`, `training.py`, and `evaluation.py`.
   - Document P0's `uq_quality_gate_results_evaluation_result_id` (`UNIQUE(evaluation_result_id)`) tightening against conceptual LDM-27 (`0..N` re-evaluations post-P0) in `QualityGateResult`'s docstring (`src/ai_lifecycle/evaluation/models.py:131-137`).

---

### 6.8 `MIG-01` through `MIG-04` — Zero-DDL ORM/Env Fixes (`W2-D1`) vs Gated Additive Migration (`W2-D2`)

#### 6.8.1 `W2-D1` Zero-Migration Persistence & Alembic Fixes (Zero Schema Diff!)

1. **`MIG-01` ORM Fix (`src/ai_lifecycle/workflow/models.py:46`):**
   - Change `failure_reason: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)` to `mapped_column(JSONB(none_as_null=True), nullable=True)` (matching `preprocessing_operations.error_info`, `training_runs.error_info`, `evaluation_runs.error_info`).
   - **Empirical DDL Parity Proof:** Compiled via SQLAlchemy `postgresql.dialect()` `CreateColumn`: BOTH `JSONB(none_as_null=False)` and `JSONB(none_as_null=True)` emit identical DDL `failure_reason JSONB` (`DDL IDENTICAL: True`). Zero `alembic check` diff!
   - **Backward-Compatibility Proof:** SQLAlchemy + `pg8000` decodes both SQL `NULL` and pre-existing legacy `'null'::jsonb` rows to Python `None`, so all existing ORM reads (`WorkflowQueryService`, `ProvenanceQueryService`) remain 100% compatible. All new/updated rows with `failure_reason=None` persist true SQL `NULL`.
2. **`MIG-03` Offline `--sql` & Logger Fix (`migrations/env.py`, `alembic.ini`):**
   - `migrations/env.py:18-19`: `fileConfig(config.config_file_name, disable_existing_loggers=False)`.
   - `migrations/env.py:33-44`:
     ```python
     def run_migrations_offline() -> None:
         database_url = get_settings().database_url
         configure_kwargs: dict[str, Any] = {
             "target_metadata": target_metadata,
             "literal_binds": True,
             "dialect_opts": {"paramstyle": "named"},
             "compare_type": True,
         }
         if database_url is not None:
             configure_kwargs["url"] = database_url
         else:
             configure_kwargs["dialect_name"] = "postgresql"
         context.configure(**configure_kwargs)

         with context.begin_transaction():
             context.run_migrations()
     ```
     *(Empirically verified Alembic `1.20.0` `MigrationContext.configure` accepts `dialect_name="postgresql"` without `url`; `run_migrations_online()` remains strictly fail-closed via `get_database_url()` raising `RuntimeError` when `DATABASE_URL` is unset!)*
   - `alembic.ini:89`: Comment out unused placeholder `# sqlalchemy.url = driver://user:pass@localhost/dbname` with explanatory comment pointing to `DATABASE_URL` / offline PostgreSQL dialect fallback.
3. **`MIG-04` ORM Default (`src/ai_lifecycle/workflow/models.py:67`):**
   - Add Python-side `default=dict` to `ValidationResult.metadata_` (zero DDL diff; matches all 15 other tables).
   - Keep all 9 applied historical migration files (`2c8c464e7661`–`d83e5a17c402`) **immutable** (`W2D-D5`).

#### 6.8.2 `W2-D2` Optional Additive Migration Design (Deferred Under Accepted `W2D-D4`)

If Maintainer approves `W2D-D4`, create a single additive revision `<new_rev>` with `down_revision = "d83e5a17c402"`:

1. **Active Query-Filter Indexes (`MIG-02` — Minimal Set, 5 Indexes):**
   - `ix_review_tasks_status_created_at` on `review_tasks (status, created_at, id)`
   - `ix_audit_events_event_type` on `audit_events (event_type)`
   - `ix_audit_events_actor_id` on `audit_events (actor_id)`
   - `ix_workflows_state_created_at` on `workflows (state, created_at, id)`
   - `ix_workflows_initiated_by` on `workflows (initiated_by)`
2. **Non-Unique `ON DELETE RESTRICT` Foreign-Key Indexes (`MIG-02` — Optional Extended Set, 15 Indexes, Maintainer Chooses Minimal 5 vs Full 20 under `W2D-D4`):**
   - `workflows`: `source_dataset_version_id`, `evaluation_dataset_version_id`, `plugin_registration_id`, `quality_gate_policy_id`
   - `quality_gate_policies`: `source_plugin_registration_id`
   - `preprocessing_operations`: `source_dataset_version_id`, `plugin_registration_id`
   - `training_runs`: `source_dataset_version_id`, `prepared_data_artifact_id`, `plugin_registration_id`
   - `evaluation_runs`: `model_version_id`, `evaluation_dataset_version_id`, `prepared_data_artifact_id`, `plugin_registration_id`
   - `quality_gate_results`: `quality_gate_policy_id`
   *(Tables with `UNIQUE` constraints on FKs already have unique B-tree indexes; `dataset_versions.dataset_id` already has `ix_dataset_versions_dataset_id`.)*
3. **Legacy `'null'::jsonb` Data Backfill (`MIG-01`):**
   - `op.execute("UPDATE workflows SET failure_reason = NULL WHERE failure_reason = 'null'::jsonb")`
   - Idempotent; preserves 100% of non-null `failure_reason` JSON objects; `downgrade()` drops only the added indexes and check constraint without re-corrupting SQL `NULL` back to `'null'::jsonb`.
4. **Positive Version Check Constraint (`MIG-04`):**
   - `op.create_check_constraint("ck_dataset_versions_version_positive", "dataset_versions", "version >= 1")` + matching `CheckConstraint("version >= 1", name="ck_dataset_versions_version_positive")` in `DatasetVersion.__table_args__`.
5. **Downgrade Docstring (`MIG-04`):** Includes uniform `"""Disposable-only roundtrips: drops W2-D2 indexes/check constraint; SQL NULL backfill is intentionally preserved."""`.

---

### 6.9 End-to-End Error, Concurrency & Transaction Summary Matrix

| Operation / Boundary | Lock / Session Scope | Failure Classification & Translation | Rollback / Atomicity Guarantee |
| --- | --- | --- | --- |
| `LocalPluginArtifactHasher.hash_reference()` (`CORE-03`) | Pure filesystem (`0` DB, `0` `__init__.py` exec) | Bad syntax/namespace -> `InvalidPluginArtifactReferenceError`; missing/shadowed/ambiguous/non-`SourceFileLoader`/empty-pkg/symlink/junction/non-regular/cached-`sys.modules`-origin-mismatch/`os.lstat` `OSError` -> `PluginArtifactIntegrityError` | Pure read-only; zero entries added to `sys.modules` |
| `WorkflowStartCoordinator.start_workflow()` (`CORE-04`, `CORE-05`) | Tx1 read-only (`0` lock, `0` writes) -> Detached 1x verify (`0` DB) -> Tx2 `Workflow FOR UPDATE` | Role/ownership/state/missing -> raises directly (`0` mutation); pre-execution failure -> Tx2 `FOR UPDATE` re-checks ownership + `require_transition` + DB pins + `same_plugin_release_identity` (`PINNED_CONTEXT_MISMATCH`, `0` re-hash under lock) -> `FAILED` + `WORKFLOW_START_FAILED` | Single atomic Tx2 for state + audit; losing concurrent start ALWAYS raises `InvalidWorkflowTransitionError` |
| `WorkflowCommandService.start_workflow()` (`CORE-04`, `CORE-05`) | Caller Session: Phase A read-only (`0` writes) + 1x verify BEFORE Phase B `Workflow FOR UPDATE` | Identical Phase-A/B serialization: Phase B re-checks ownership + `require_transition` + DB pins + `same_plugin_release_identity` (`0` re-hash under lock) before committing `IN_PROGRESS`/`FAILED`; caller owns `commit()`/`rollback()` | Caller rollback discards both state change and `WORKFLOW_STARTED`/`WORKFLOW_START_FAILED`; concurrent loser never overwrites winner |
| `DomainValidationCoordinator.execute_validation()` (`CORE-04`, `CORE-05`, `CORE-13`) | Tx1 `FOR UPDATE` (0 I/O) -> Detached verify (`0` DB) -> Tx1b **strictly read-only** (`0` writes) -> Detached `validate()` (`0` DB) -> Tx2 `FOR UPDATE` | `valid=False` -> `VALIDATION_FAILED` + `DOMAIN_VALIDATION_REJECTED`; `valid=True` + non-empty `violations` -> `OUTPUT_INVALID` (`FAILED` + `DOMAIN_VALIDATION_EXECUTION_FAILED`); Tx1b disabled plugin delegates failure commit to Tx2 `FOR UPDATE`; Tx2 checks `same_plugin_release_identity()` (matching sibling coordinators); `SQLAlchemyError` propagates | All writes happen exclusively under `Workflow FOR UPDATE` (Tx1 or Tx2); atomic Tx2 commits `ValidationResult` + state + `AuditEvent` together; rollback discards all |
| `SourcePreprocessingCoordinator` / `ModelTrainingCoordinator` / `ModelEvaluationCoordinator` (`CORE-05`, `CORE-10`, `CORE-11`) | Short Tx1–Tx4, `0` DB sessions during plugin/store I/O; module-level `_INVOCATIONS` guard | Missing `local://` eval manifest -> `EvaluationFailureCode.INPUT_UNAVAILABLE`; all failures emit stage `*_FAILED` audit atomically | `TRAINING_STARTED`/`EVALUATION_STARTED` atomic in Tx2; completions & `MODEL_VERSION_REGISTERED` (with `workflow_id`) atomic in Tx3/Tx4 |
| `HumanReviewQueryService.list_pending_review_tasks()` (`CORE-06`) | Single `LEFT OUTER JOIN` SQL statement | Bad `limit` -> `ValueError`; genuinely corrupt `(PENDING, decision)` row -> `ValueError` | One MVCC statement snapshot; immune to `READ COMMITTED` concurrent completion crash |
| `LocalArtifactStore` read methods (`CORE-14`) | Read-only filesystem (`0` `mkdir`, direct `os.lstat()`) | Missing root/parent/key -> `exists()` returns `False`, `get()`/`verify()` raise `ArtifactNotFoundError`; link/junction OR non-directory root/ancestor/parent -> `ArtifactConfinementError`; DEL (`0x7f`) -> `ArtifactReferenceError` | Zero filesystem side effects on read paths |

---

## 7. Milestones

### Phase 0 — Design Review & Maintainer Decisions (Completed)
- [x] **`M0` — Codebase Audit, Empirical Proofs & ExecPlan Drafting (`2026-11-26`):** Verified all 17 findings (`CORE-03`–`08`, `CORE-10`–`16`, `MIG-01`–`04`) against live code, proved `0` hash drift across existing plugins, proved `PathFinder.find_spec` zero-execution, proved `JSONB(none_as_null=True)` DDL identity, audited all callers/tests/AST rules, and authored this ExecPlan (`r01` -> `r02`).
- [x] **`M0-R` — Independent Adversarial Design Review & Maintainer Decisions (`2026-11-26`):** Independent adversarial design review `r02` returned **`PASS`** (`0` blocking, `0` non-blocking; `W2D-DR-01`–`W2D-DR-05` all closed); Maintainer accepted `W2D-D1` (Option A2) and `W2D-D2`–`W2D-D5` and granted a bounded Code Freeze Exception for zero-migration `W2-D1` ONLY (`2026-11-26T21:08:51+07:00`) strictly after W2-A (`8bc5c2c`), W2-C (`2c70795`), and W2-B (`58a5a74`) settled.

### Sub-Slice `W2-D1` — Zero-Migration Core Hardening (Implemented & Offline-Verified)
- [x] **`M1` — Plugin Integrity (`CORE-03`) & Shared JSON/Identity Utilities (`CORE-16`):** Implemented zero-execution per-entry `PathFinder.find_spec` resolution, direct `os.lstat()` `compute_path_sha256()`, `LocalPythonPluginLoader.load()` `SourceFileLoader` + namespace-root verification, `same_json_value` in `common/immutable_json.py`, `_snapshot_identity.py`, and unit tests proving zero `__init__.py` execution, symlink/junction/non-regular/empty-package/shadowing rejection, and `8`-plugin zero-drift hashes.
- [x] **`M2` — Circular-Import-Free `audit_provenance/events.py` (`CORE-05`) & Provenance DAG Cross-Edge Invariants (`CORE-08`):** Split `events.py` + PEP 562 `__init__.py`, hardened `ProvenanceQueryService` and all `3` provenance view validators (including dangling `prepared_data_artifact_id` fail-closed parity), verified fresh-subprocess import order across all `7` Core modules (`0` circular imports), and added full cross-edge DAG unit tests.
- [x] **`M3` — Lock-Free Start & Validation (`CORE-04`), Orchestrator (`CORE-07`), and `CORE-10`–`CORE-16` + Zero-DDL `MIG-01`/`03`/`04` Hardening:** Added `verify_plugin_capabilities_snapshot()` / `resolve_all_exact()`, `WorkflowStartCoordinator`, lock-free `DomainValidationCoordinator` (`W2D-D2`), `WorkflowOrchestrator` `IN_PROGRESS`/DI/`stage_reached` fixes, `HumanReviewQueryService` single-query `list_pending_review_tasks()` (`CORE-06`), and all `CORE-10`–`CORE-16` + `MIG-01`/`MIG-03`/`MIG-04` zero-DDL fixes.
- [x] **`M4` — Atomic `28/28` `AuditEventType` Wiring (`CORE-05`, `W2D-D3`):** Wired all administrative command services and stage coordinators to emit all `28/28` `AuditEventType`s atomically inside their owning transactions (including `"workflow_id"` on `MODEL_VERSION_REGISTERED`), removed all detached `_emit_audit*` helpers from `WorkflowOrchestrator`, and aligned all affected unit/architecture/integration tests.
- [x] **`M5` — `W2-D1` Offline Verification & Stop at `READY_FOR_REVIEW` (`2026-11-26`):** Executed full offline verification suite (§14.1), verified `alembic heads` unchanged at `d83e5a17c402`, verified `alembic upgrade head --sql` exits `0` (`303` lines) with `DATABASE_URL` unset, verified `8`-plugin hash zero-drift, `9`-migration immutability, `GOV-WS-001` byte hygiene, `graphify update .`, and `scripts/check_agent_state.py --json` (`PASS`, `0` errors), and stopped for independent post-implementation review (`SECURITY HOLD = ACTIVE`).
- [ ] **`M6` — `W2-D1` Live PostgreSQL Qualification (Deferred Until Separately Authorized):** Run `PG-W2D1-01`–`PG-W2D1-05` against an explicitly authorized dedicated test target.

### Sub-Slice `W2-D2` — Optional Additive Migration Package (Explicitly Deferred Per `W2D-D4`)
- [ ] **`M7`–`M9` (`DEFERRED`):** No additive Alembic revision created in this delivery; Alembic head stays `d83e5a17c402` per Maintainer decision `W2D-D4`.

---

## 8. Acceptance Criteria / Definition of Done

### 8.1 `W2-D1` Offline Acceptance Criteria (Mandatory Before Post-Implementation Review)

| ID | Criterion & Observable Proof |
| --- | --- |
| **`AC-W2D1-01`** | **Zero-execution plugin hashing, regular-package shadowing rejection & zero hash drift (`CORE-03`):** Hashing a temporary plugin package (and submodule ref under `W2D-D1` Option A2) whose `__init__.py` raises `RuntimeError` computes SHA-256 with **zero** code execution and **zero** entries added to `sys.modules`; bare `python://ai_lifecycle_plugins:attr` is rejected with `InvalidPluginArtifactReferenceError`; per-entry `PathFinder.find_spec` rejects shadowed regular packages across two `sys.path` directories (both when `ai_lifecycle_plugins` is unimported and when cached in `sys.modules`), rejects `sys.modules` cached-module origin mismatches (including namespace-root enforcement in `LocalPythonPluginLoader.load()`), and rejects empty plugin packages (`PluginArtifactIntegrityError`); tampering any sibling `.py` file under a submodule ref fails `artifact_hash`; direct `os.lstat()` rejects symlinks, simulated NTFS junctions (`IO_REPARSE_TAG_MOUNT_POINT`/`IO_REPARSE_TAG_SYMLINK`), and non-regular files (zero calls to `Path.is_symlink()`/`Path.is_junction()`, propagating `os.lstat` `PermissionError`); all `8` existing plugins (`5` real + `3` demo) produce exact baseline SHA-256s (`0` drift). |
| **`AC-W2D1-02`** | **Lock-free detached plugin verification & 1x hashing (`CORE-04`):** Unit tests prove: (a) `DomainValidationCoordinator` holds `0` open DB sessions during `verify_capability_snapshot` and `handle.validate()`, keeps `Tx1b` strictly read-only (delegating disabled-during-hashing failure commit to `Tx2` `Workflow FOR UPDATE`), enforces `same_plugin_release_identity()` in `Tx2` (matching sibling coordinators), and passes updated `tests/architecture/test_import_boundaries.py`; (b) `WorkflowStartCoordinator` holds `0` open DB sessions during `verify_plugin_capabilities_snapshot()`, hashes the plugin **1x** (not 3–4x), performs zero writes in Tx1, and re-checks ownership + `require_transition` + DB pins + `same_plugin_release_identity` under `FOR UPDATE` in Tx2 (`0` re-hashing under lock); (c) `WorkflowCommandService.start_workflow()` runs read-only Phase A + 1x plugin verification **strictly before** Phase B `get_for_update()` (zero hashing under row lock; concurrent winning start causes loser to raise `InvalidWorkflowTransitionError`). |
| **`AC-W2D1-03`** | **Atomic `28/28` `AuditEventType` coverage & zero circular imports (`CORE-05`):** Static + unit verification confirms all `28/28` `AuditEventType` enum values are emitted in `src/`; every administrative service and stage coordinator writes its `AuditEvent` inside the **same** transaction (rollback discards both entity and audit event); `MODEL_VERSION_REGISTERED` details contain `"workflow_id"`; `WorkflowOrchestrator` contains zero detached post-commit `_emit_audit()` calls; fresh Python subprocesses importing each of the 7 Core modules in arbitrary first-import order exit `0` with zero circular `ImportError`. |
| **`AC-W2D1-04`** | **Single-query atomic pending review listing (`CORE-06`):** `HumanReviewQueryService.list_pending_review_tasks()` invokes `ReviewTaskRepository.list_pending_evidence()` (one `LEFT OUTER JOIN` statement, zero calls to `ReviewDecisionRepository.find_by_task()`); unit test verifies valid pending tasks return cleanly and corrupted `(PENDING, decision)` pairs still raise `ValueError`. |
| **`AC-W2D1-05`** | **Orchestrator `IN_PROGRESS`, DI & `stage_reached` (`CORE-07`):** Calling `WorkflowOrchestrator.run_until_review_or_terminal()` on an `IN_PROGRESS` Workflow skips `start_workflow()` (no `InvalidWorkflowTransitionError`, no duplicate `WORKFLOW_STARTED`) and proceeds to Step 2 while still enforcing `ML_ENGINEER` + ownership and rejecting `WAITING_FOR_REVIEW`/terminal states; injected `resolver_factory`/`capability_verifier` is honored in Step 1; `GATE_FAILED` and `QUALITY_GATE` technical failure report `stage_reached="QUALITY_GATE"`; `MODEL_REGISTRATION` failure reports `stage_reached="MODEL_REGISTRATION"`. |
| **`AC-W2D1-06`** | **Strict Provenance DAG cross-edges (`CORE-08`):** Unit tests prove all 3 provenance views reject orphan `prepared_data_artifact` without `preprocessing_operation`, mismatched `source_dataset_version_id`/`evaluation_dataset_version_id`/`plugin_registration_id`/`quality_gate_policy_id`/`model_version_id`/`prepared_data_artifact_id` edges; `ProvenanceQueryService` resolves `preprocessing_operation` via `prepared_data_artifact.preprocessing_operation_id` when needed and raises `ProvenanceIntegrityError` when missing — including dangling `training_run.prepared_data_artifact_id` in `get_workflow_provenance()`. |
| **`AC-W2D1-07`** | **Module-level training invocation guard (`CORE-10`):** Two distinct `ModelTrainingCoordinator(factory, store)` instances reject overlapping runs on the same `workflow_id` with `TrainingInProgressError` and share the `128` process cap (`TrainingCapacityError`). |
| **`AC-W2D1-08`** | **Missing `local://` eval manifest fails deterministically (`CORE-11`):** `ModelEvaluationCoordinator` with a non-existent `local://datasets/...` evaluation `manifest_ref` (`materialize_eval_manifest=False`) fails with `EvaluationFailureCode.INPUT_UNAVAILABLE`, `EvaluationRunStatus.FAILED`, `WorkflowState.FAILED`, zero plugin invocation. |
| **`AC-W2D1-09`** | **Snapshot immutability, command validation, finite policy metadata & `populate_existing` (`CORE-12`):** Nested mutation on `DatasetSnapshot.metadata`, `DatasetVersionSnapshot.metadata`, and `PluginRegistrationSnapshot.registration_metadata` raises `TypeError` and cannot mutate ORM state; blank `name`/`manifest_ref`/`content_identity` and `NaN`/`Inf` metadata (including `RegisterQualityGatePolicyCommand`) raise `ValidationError`; `DatasetRepository.get_dataset()`, `get_dataset_for_update()`, and `get_dataset_version()` pass `populate_existing=True`. |
| **`AC-W2D1-10`** | **Status transition & validation contradiction guards (`CORE-13`):** `disable_plugin()` on `PluginStatus.INVALID` raises `InvalidPluginStatusTransitionError`; `ValidationOutput(valid=True, violations=("err",), ...)` fails `_validate_output()` as `ValidationFailureCode.OUTPUT_INVALID` (`Workflow -> FAILED`, zero `ValidationResult`). |
| **`AC-W2D1-11`** | **Timestamp clamping & read-path purity (`CORE-14`):** `DatasetCommandService.fail_preprocessing()` and `complete_preprocessing()` clamp `completed_at = max(now, operation.started_at)` under simulated backward clock step; `LocalArtifactStore.exists()`/`get()`/`verify()` on a missing `ARTIFACT_ROOT` or missing intermediate directory never create `store.root` (`assert not store.root.exists()`), reject regular-file root ancestors and regular-file intermediate key segments with `ArtifactConfinementError`, reject symlink/junction roots/parents/leaves with `ArtifactConfinementError`, and `_validate_logical_key()` rejects ASCII DEL (`\x7f`) with `ArtifactReferenceError`. |
| **`AC-W2D1-12`** | **Stage projection & polish hygiene (`CORE-15`, `CORE-16`):** `WorkflowQueryService.derive_current_stage()` omits the unused `gate_result` query and narrows `except` to `(ValidationError, ValueError, TypeError)`; `allow_synthetic_fake_artifacts` is completely absent from `training.py`; `ProducedModelArtifactEvidence.to_artifact_descriptor()` returns deep plain JSON dicts (zero nested `MappingProxyType`, JSON-serializable); `same_json_value` lives once in `common/immutable_json.py`; `QualityGateResult` documents LDM-27 tightening. |
| **`AC-W2D1-13`** | **Zero-DDL ORM & Alembic offline `--sql` (`MIG-01`, `MIG-03`, `MIG-04`):** `Workflow.failure_reason.type.none_as_null is True`; `ValidationResult.metadata_` has Python `default=dict`; `alembic heads` outputs single head `d83e5a17c402 (head)`; `alembic upgrade head --sql` exits `0` with `DATABASE_URL` unset and renders full PostgreSQL DDL; `migrations/env.py` passes `disable_existing_loggers=False` to `fileConfig`. |
| **`AC-W2D1-14`** | **Static, AST, contract, unit & preservation gates:** `ruff check --no-cache`, `ruff format --check --no-cache`, strict `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2d1_mypy" src migrations tests` (exit `0`, zero errors across all `230` files), all `5` `tests/architecture` suites, `tests/contract`, full `38`-file P0 product unit suite (`-W error`), `git diff --check`, `GOV-WS-001` byte hygiene, `graphify update .`, `scripts/check_agent_state.py --json` (`PASS`, `0` errors), and exact SHA-256 preservation of all `8` plugin packages, `workflow/review.py`, `artifact_store.py`, all `9` applied migrations, W2-A/W2-C/W2-B review/snapshot archives, and the `15` pre-existing dirty tracked files + `5` M3-010 GCS untracked files. |

### 8.2 `W2-D1` PostgreSQL-Dependent Verification Criteria (Deferred Until Explicit DB Target Grant)

| ID | Suite / Check | What It Verifies Beyond Offline Unit Tests |
| --- | --- | --- |
| **`PG-W2D1-01`** | `tests/integration/test_workflow_service.py` & `tests/integration/test_domain_validation.py` | Real PostgreSQL `pg_locks` / `NOWAIT` verification confirming zero row locks during plugin hashing/validation, concurrent start serialization, SQL `NULL` (not `'null'::jsonb`) stored in `workflows.failure_reason` (`SELECT failure_reason IS NULL`), and atomic same-Tx `AuditEvent` rollback on DB flush/commit failure. |
| **`PG-W2D1-02`** | `tests/integration/test_human_review.py` | Real PostgreSQL `READ COMMITTED` concurrency stress test running `list_pending_review_tasks()` concurrently with `record_decision()` confirming zero `ValueError` split-read crashes. |
| **`PG-W2D1-03`** | `tests/integration/test_dataset_service.py`, `test_plugin_registry_service.py`, `test_quality_gate_policy_service.py`, `test_source_preprocessing.py`, `test_model_lifecycle_and_training.py`, `test_evaluation_and_quality_gate.py`, `test_audit_and_provenance_integration.py` | Real PostgreSQL verification of all `28/28` `AuditEventType`s persisted atomically (and rolled back atomically), `populate_existing=True` fresh reads, `JSONB` finite metadata persistence, and full 13-entity provenance DAG queries. |
| **`PG-W2D1-04`** | `tests/e2e/test_p0_lifecycle_scenarios.py`, `tests/e2e/test_api_and_cli_e2e.py` | Full end-to-end API/CLI/Orchestrator lifecycle flows (`POST /start` -> `POST /run`, `GATE_FAILED` -> `stage_reached="QUALITY_GATE"`, zero duplicate audit events, full audit trail correlation via `workflow_id`). |
| **`PG-W2D1-05`** | `uv run --no-sync python -B -m alembic current` & `alembic check` | Confirms live DB at `d83e5a17c402` has **zero** schema/metadata diff after `W2-D1` ORM updates (`MIG-01`, `MIG-04`). |

### 8.3 `W2-D2` Acceptance Criteria (Only If Maintainer Approves `W2D-D4`)

- **`AC-W2D2-01`:** Single linear head `<new_rev>` descending from `d83e5a17c402`; `alembic upgrade head --sql` offline exits `0` and emits all planned `CREATE INDEX`, `UPDATE workflows SET failure_reason = NULL WHERE failure_reason = 'null'::jsonb`, and `ADD CONSTRAINT ck_dataset_versions_version_positive CHECK (version >= 1)` statements.
- **`AC-W2D2-02`:** ORM `__table_args__` matches migration definitions 100%; `tests/unit/test_database_target_guard.py` and `tests/unit/test_audit_and_provenance.py` pass offline.
- **`PG-W2D2-01`–`PG-W2D2-03`:** On an explicitly authorized disposable migration DB (`ai_lifecycle_m2_migration_test`), upgrade `base -> d83e5a17c402`, seed historical rows including synthetic `'null'::jsonb` and real non-null `failure_reason`, upgrade `d83e5a17c402 -> <new_rev>`, verify 100% historical preservation + `'null'::jsonb` converted to SQL `NULL` + `alembic check` exit `0` + `CHECK (version >= 1)` rejects `version=0` (`23514`), then verify disposable `downgrade d83e5a17c402` and re-`upgrade head`.

---

## 9. Test Strategy

### 9.1 `W2-D1` Offline Verification Commands & Required New Regression Matrix

Run with `$env:PYTHONDONTWRITEBYTECODE='1'`, `DATABASE_URL` unset, `python -B`, and `pytest -p no:cacheprovider -W error`:

1. `uv run --no-sync python -B -m ruff check --no-cache src tests migrations scripts`
2. `uv run --no-sync python -B -m ruff format --check --no-cache src tests migrations scripts`
3. `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2d1_mypy" src migrations tests` *(must exit `0` with `Success: no issues found`; invoke via `python -B -m mypy` rather than `.venv\Scripts\mypy.exe` and keep `--cache-dir` outside the repo)*
4. `uv run --no-sync python -B -m alembic heads` *(must output single head `d83e5a17c402 (head)`)*
5. `uv run --no-sync python -B -m alembic upgrade head --sql` *(must exit `0` with `DATABASE_URL` unset and print PostgreSQL DDL for all 16 tables — direct proof of `MIG-03`!)*
6. **Fresh-subprocess circular-import matrix:** Invoke `uv run --no-sync python -B -c "import <mod>"` independently for each of `ai_lifecycle.dataset.service`, `ai_lifecycle.plugin_management.service`, `ai_lifecycle.evaluation.service`, `ai_lifecycle.workflow.service`, `ai_lifecycle.audit_provenance`, `ai_lifecycle.audit_provenance.provenance`, and `ai_lifecycle.workflow.orchestrator` -> all 7 must exit `0`!
7. `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture tests/contract -q`
8. **Targeted W2-D1 unit suites (including required new regression tests):**
   - `CORE-03` (`test_plugin_artifact_integrity.py`, `test_plugin_loader.py`, `test_plugin_registration_validation.py`): (a) temp plugin package & submodule with `raise RuntimeError("executed")` in `__init__.py` -> `hash_reference()` succeeds with zero execution and zero `sys.modules` entry; (b) sibling-file tamper detection on submodule ref; (c) bare `python://ai_lifecycle_plugins:x` rejected; (d) direct `os.lstat` symlink, simulated NTFS junction (`IO_REPARSE_TAG_MOUNT_POINT`), FIFO/non-regular file, empty-package directory (`PluginArtifactIntegrityError`), and `os.lstat` `PermissionError` rejection (with `Path.is_symlink`/`Path.is_junction` forbidden via monkeypatch!); (e) shadowed **regular package** (`ai_lifecycle_plugins/__init__.py` present in two `sys.path` trees, both unimported and cached in `sys.modules`, plus active-root shadowing rejection with zero code execution of either `__init__.py`) rejected deterministically + `sys.modules` cached-module origin mismatch & cross-plugin top-level/submodule `sys.modules` spoofing rejected in both hasher and `LocalPythonPluginLoader.load()`; (f) exact `8`-plugin (`5` real + `3` demo) SHA-256 zero-drift assertions.
   - `CORE-04` (`test_plugin_snapshot_verification.py`, `test_preexecution_diagnostics.py`, new `test_domain_validation_coordinator.py`): (a) `verify_plugin_capabilities_snapshot()` hashes plugin **1x** across all 4 capabilities and attaches exact `required_capability` on `PluginResolutionError`; (b) `WorkflowStartCoordinator` and `WorkflowCommandService` preserve exact failing `required_capability` attribution (`TRAINING`/`EVALUATION`/`PREPROCESSING`) across missing declarations & missing method implementations with `hash_count == 1`, hold `0` active sessions during detached verification, and re-check ownership/`require_transition`/`same_plugin_release_identity`/`locked_registration.capabilities`/`locked_configuration`/pinned IDs under Phase B / Tx2 `FOR UPDATE` (`0` re-hashing under lock; concurrent winner raises `InvalidWorkflowTransitionError`; mid-flight config/capability/ID drift fails closed); (c) `WorkflowCommandService.start_workflow()` runs read-only Phase A + 1x verification strictly *before* Phase B `get_for_update()` (call-order spy + concurrent Phase-A-failure vs winning-start serialization test + identity/config/capability-drift tests); (d) `DomainValidationCoordinator` holds `0` active sessions during `verify_capability_snapshot` and `handle.validate()`, keeps `Tx1b` strictly read-only (delegating disabled-during-hashing failure commit to `Tx2` `Workflow FOR UPDATE`), and accepts post-invocation `disable_plugin()` in `Tx2` via `same_plugin_release_identity()`.
   - `CORE-05` (`test_core_admin_audit_and_validation.py`, `test_domain_validation_coordinator.py`, `test_source_preprocessing_coordinator.py`, `test_model_training_coordinator.py`, `test_model_evaluation_coordinator.py`, `test_preexecution_diagnostics.py`, `test_workflow_orchestrator_and_stage.py`): (a) AST/enum audit confirming all `28/28` `AuditEventType` values are referenced in `src/ai_lifecycle/`; (b) atomic same-Tx emission + rollback discard test for every admin command and stage coordinator; (c) `TRAINING_STARTED` / `EVALUATION_STARTED` emitted in Tx2; (d) `MODEL_VERSION_REGISTERED` contains `"workflow_id"`; (e) `WorkflowOrchestrator` emits zero duplicate post-commit audit events.
   - `CORE-06` (`test_human_review_contracts.py`): verifies `list_pending_review_tasks()` calls `list_pending_evidence()` once (zero `find_by_task` calls) and rejects corrupted `(PENDING, decision)` pairs.
   - `CORE-07` (`test_workflow_orchestrator_and_stage.py`): tests `IN_PROGRESS` entry (skips `start_workflow`, proceeds to Step 2, still enforces `ML_ENGINEER`/ownership), rejects `WAITING_FOR_REVIEW`/terminal states, verifies DI `capability_verifier`/`resolver_factory` forwarding, and verifies `stage_reached == "QUALITY_GATE"` (`GATE_FAILED` + `QUALITY_GATE` failure) and `"MODEL_REGISTRATION"`.
   - `CORE-08` (`test_audit_and_provenance.py`): tests EVERY new cross-edge mismatch in `WorkflowProvenanceView`, `ModelProvenanceView`, and `ReviewDecisionProvenanceView` (including orphan `prepared_data_artifact` without `preprocessing_operation`), `ProvenanceQueryService` resolution of `preprocessing_operation` via `prepared_data_artifact.preprocessing_operation_id`, AND explicit dangling `training_run.prepared_data_artifact_id` -> `ProvenanceIntegrityError` in `get_workflow_provenance()` (`W2D-DR-04`).
   - `CORE-10`–`CORE-16` & `MIG-01`/`MIG-03`/`MIG-04`: cross-instance `TrainingInProgressError` (`CORE-10`); `materialize_eval_manifest=False` -> `INPUT_UNAVAILABLE` (`CORE-11`); nested mutation `TypeError`, blank dataset command strings, `NaN`/`Inf` metadata on dataset/plugin/policy commands, `populate_existing=True` spy (`CORE-12`); `disable_plugin` on `INVALID` -> `InvalidPluginStatusTransitionError` and `ValidationOutput(valid=True, violations=("x",))` -> `OUTPUT_INVALID` (`CORE-13`); backward-clock clamp in `DatasetCommandService` + `exists()`/`get()`/`verify()` leaving missing `ARTIFACT_ROOT` & missing intermediate dirs uncreated + regular-file root ancestor and regular-file intermediate key segment raising `ArtifactConfinementError` (`W2D-DR-03`) + `\x7f` key rejection (`CORE-14`); unused gate query absent & `SQLAlchemyError` propagates in `derive_current_stage()` (`CORE-15`); `allow_synthetic_fake_artifacts` absent, nested `to_artifact_descriptor()` JSON-serializable, `same_json_value` deduplicated (`CORE-16`); `Workflow.failure_reason.type.none_as_null is True`, `ValidationResult.metadata_.default is not None`, and `test_migrations_env_offline.py` (`MIG-01`/`MIG-03`/`MIG-04`).
9. Full P0 product unit suite offline (`-p no:cacheprovider -W error`).
10. `git diff --check`, preservation SHA-256 checks, and `uv run --no-sync python -B scripts/check_agent_state.py --json`.

### 9.2 Live PostgreSQL Verification (`SKIPPED` Offline Until Explicitly Authorized)

All integration/E2E/migration tests under `tests/integration/` and `tests/e2e/`, plus `alembic current`/`alembic check`, remain strictly `SKIPPED` offline (`DATABASE_URL` unset) until the Maintainer grants explicit permission for dedicated target `localhost:55432/ai_lifecycle_m2_test` (and `ai_lifecycle_m2_migration_test` for `W2-D2`) per `.agent/PLANS.md`.

---

## 10. Migration and Recovery

- **`W2-D1` (Zero Schema/Migration Changes):**
  - Alembic head remains `d83e5a17c402`; zero revision files created or altered.
  - `Workflow.failure_reason` (`JSONB(none_as_null=True)`) and `ValidationResult.metadata_` (`default=dict`) produce **zero** PostgreSQL DDL delta (`alembic check` remains `PASS`).
  - Historical data preservation: Pre-existing `workflows` rows containing `'null'::jsonb` remain 100% readable as Python `None` via ORM.
  - Recovery: Purely code-level revert if ever needed; zero DB downgrade required.
- **`W2-D2` (Optional Additive Migration Package — Gated on `W2D-D4`):**
  - Linear extension `d83e5a17c402 -> <new_rev>` (single head, zero branch splits).
  - Historical data preservation: Only adds indexes, `CHECK (version >= 1)` (all existing versions start at `1`), and idempotent normalization of legacy `'null'::jsonb` to SQL `NULL` (preserving 100% of real `failure_reason` JSON objects).
  - Safe testing: Forward upgrade & downgrade/re-upgrade roundtrips run exclusively on an explicitly authorized disposable DB (`ai_lifecycle_m2_migration_test`), never on a development/shared DB.

---

## 11. Risks and Open Questions

1. **Cross-Wave Sequencing with W2-A (`CORE-02`), W2-B (`PLG-02`–`06`), and W2-E (`API/CLI/QA/REPO` — `W2D-DR-03` & `CW-GAP-03`):** W2-D1 shares `5` files with committed W2-A (`local_artifact_store.py`, `workflow/evaluation.py`, `test_local_artifact_store.py`, `test_model_evaluation_coordinator.py`, `tests/integration/test_evaluation_and_quality_gate.py`), `1` test alignment file with committed W2-B (`tests/unit/test_w2b_plugin_coexistence_and_coordinators.py`, `0` plugin package edits), and `10` files (`+1` conditional in deferred `W2-D2`) with upcoming W2-E (including new file `tests/unit/test_domain_validation_coordinator.py` and `alembic.ini:89`). **Mitigation executed:** `W2-D1` landed strictly after W2-A (`8bc5c2c`), W2-C (`2c70795`), and W2-B (`58a5a74`) settled, preserved all W2-A sealing helpers and all `5` real plugin packages intact, created `tests/unit/test_domain_validation_coordinator.py` as sole owner, and kept strictly disjoint method/class boundaries on shared Core services/repositories for W2-E.
2. **Audit-event emission inside direct service tests (`CORE-05`):** Wiring `AuditCommandService(session)` into `DatasetCommandService`, `PluginRegistryCommandService`, `QualityGatePolicyCommandService`, and `WorkflowCommandService` required aligning unit/integration test mocks (`test_preexecution_diagnostics.py`, `test_w2b_plugin_coexistence_and_coordinators.py`, `test_source_preprocessing_coordinator.py`, `test_model_training_coordinator.py`, `test_model_evaluation_coordinator.py`, `test_domain_validation.py:302`, and integration cleanup helpers); all alignments are completed and offline-verified.
3. **Submodule reference hash change (`CORE-03` / `W2D-D1` Option A2 accepted):** Existing repository code has `0` submodule refs (`python://ai_lifecycle_plugins.<pkg>.<submod>:<attr>`) and `0` hash drift across all `8` existing plugins (`5` real + `3` demo). Any hypothetical external registration using a submodule ref intentionally computes the full top-level package hash under accepted Option A2.
4. **Windows Python 3.12 `O_NOFOLLOW` & In-Process Plugin Trust Boundary (`CORE-03`):** Consistent with accepted `W2A-D5` (ADR 0011) and `W2B-D4` (ADR 0013), Windows CPython 3.12 lacks `os.O_NOFOLLOW` (`0`), and P0 plugins run in-process with Core ([implementation-plan.md](../implementation-plan.md#L437)). `compute_path_sha256()` and `LocalPythonPluginLoader.load()` eliminate application-level symlink/junction traversal and detect concurrent leaf replacement or spoofed `sys.modules` origins, while host OS read-only ACLs (`W2A-D5`) protect `runtime` against external directory swaps.
5. **Host Windows Application Control & Cache Hygiene for `mypy`:** On this Windows host, `.venv\Scripts\mypy.exe` is blocked by Windows Application Control (`os error 4551`), whereas `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2d1_mypy" src migrations tests` passes cleanly (`Success: no issues found in 230 source files`, zero `.mypy_cache` inside the repository).
6. **Deferred Optional Migration (`W2-D2` Decision `W2D-D4`):** Per Maintainer decision `W2D-D4`, `W2-D1` executed strictly zero-migration (preserving Alembic head `d83e5a17c402` and all `9` historical revisions byte-for-byte); `W2-D2` remains deferred unless separately authorized later.

---

## 12. Decision Log

| ID | Status | Decision & Rationale |
| --- | :---: | --- |
| **`W2D-D1`** | **`ACCEPTED BY MAINTAINER` (Option A2; `2026-11-26T21:08:51+07:00`)** | **Submodule Reference Policy for `CORE-03`:** Block bare `python://ai_lifecycle_plugins:<attr>` refs (`len(parts) < 2`), allow submodule refs `python://ai_lifecycle_plugins.<pkg>.<submod...>:<attr>` via static zero-execution per-entry `PathFinder.find_spec` across each `sys.path` entry + `sys.modules["ai_lifecycle_plugins"].__path__` with direct `os.lstat()` validation, and always hash the entire top-level `<pkg>/` directory (proven `0` hash drift across all `8` existing plugins). |
| **`W2D-D2`** | **`ACCEPTED BY MAINTAINER` (Implemented `2026-11-26`)** | **`DomainValidationCoordinator` Constructor Migration (`CORE-04`):** Cleanly switched `DomainValidationCoordinator` from `resolver_factory: Callable[[Session], PluginResolver]` to `capability_verifier: Callable[[PluginCapabilityVerificationInput], ResolvedCapability] = verify_capability_snapshot`, updating `tests/integration/test_domain_validation.py`, `tests/architecture/test_import_boundaries.py:99`, and `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py`. |
| **`W2D-D3`** | **`ACCEPTED BY MAINTAINER` (Implemented `2026-11-26`)** | **Atomic `28/28` Audit Centralization (`CORE-05`):** Centralized all `28/28` `AuditEventType` emissions atomically inside owning `*CommandService` methods and stage coordinators (`audit_provenance/events.py` + PEP 562 `__init__.py`), added `"workflow_id"` to `MODEL_VERSION_REGISTERED` details, and removed all detached post-commit `_emit_audit*` methods from `WorkflowOrchestrator`. |
| **`W2D-D4`** | **`ACCEPTED BY MAINTAINER` (`W2-D1` ONLY; `W2-D2` DEFERRED; `2026-11-26`)** | **Zero-Migration `W2-D1` Execution Only:** Executed strictly zero-migration `W2-D1` (preserving Alembic head `d83e5a17c402` untouched while landing `MIG-01` ORM `JSONB(none_as_null=True)`, `MIG-03` offline `--sql` + `disable_existing_loggers=False` + `alembic.ini:89`, and `MIG-04` ORM `default=dict`). Deferred `W2-D2` (no Alembic revision created). |
| **`W2D-D5`** | **`ACCEPTED BY MAINTAINER` (Verified `2026-11-26`)** | **Preservation of Applied Historical Migrations (`MIG-04`):** Kept all `9` existing Alembic migration revisions (`2c8c464e7661`–`d83e5a17c402`) `100%` byte-for-byte immutable. |

---

## 13. Progress Log & Surprises / Discoveries

### Progress
- `2026-11-26` — Completed read-only inspection and empirical probes (`M0`), closed all `5` `r01` design review findings (`W2D-DR-01`–`W2D-DR-05`) in `r02`, and obtained independent adversarial design review `r02` **`PASS`** (`0` blocking, `0` non-blocking).
- `2026-11-26` — Following local recording of W2-A (`8bc5c2c`, ADR 0011), W2-C (`2c70795`, ADR 0012), and W2-B (`58a5a74`, ADR 0013), Maintainer accepted `W2D-D1` (Option A2) and `W2D-D2`–`W2D-D5` (`W2-D1` ONLY; `W2-D2` deferred) and granted a bounded Code Freeze Exception for `W2-D1` (`2026-11-26T21:08:51+07:00`).
- `2026-11-26` — Implemented all `W2-D1` slices (`M1`–`M4`) across `38` Core/Alembic/config files (`36` modified + `2` new: `audit_provenance/events.py`, `workflow/_snapshot_identity.py`) and `28` test files (`25` modified + `3` new: `test_domain_validation_coordinator.py`, `test_core_admin_audit_and_validation.py`, `test_migrations_env_offline.py`), resolving `CW-GAP-03` (`5` W2-A shared files) and aligning W2-B's `test_w2b_plugin_coexistence_and_coordinators.py`.
- `2026-11-26` — Completed initial `M5` offline verification (`1,188` P0 product unit tests), promoted this ExecPlan, and submitted to independent post-implementation review `r01`.
- `2026-11-26` — Independent review `r01` returned `FAIL` (`2` blocking `MAJOR`: `W2D1-R01-01` cross-plugin `sys.modules` spoofing in `loader.py` + missing unimported regular-package/active-root shadowing tests; `W2D1-R01-02` single-pass capability misattribution + Phase B / Tx2 TOCTOU gap in `workflow/service.py`; `1` non-blocking `MINOR`: `W2D1-R01-03` ExecPlan hygiene). Remediated all three findings across `plugin_management/loader.py`, `plugin_management/errors.py`, `plugin_management/resolver.py`, `workflow/service.py`, `tests/unit/test_plugin_loader.py`, `tests/unit/test_plugin_artifact_integrity.py`, `tests/unit/test_plugin_snapshot_verification.py`, `tests/unit/test_preexecution_diagnostics.py`, and this ExecPlan (`67` code/config/test files + promoted ExecPlan = `68` W2-D1 files total), re-ran full offline verification (`ruff check`, `ruff format --check` across `241` files, strict `mypy` across `230` source files, `alembic heads` `d83e5a17c402`, `alembic upgrade head --sql` `303` lines with `DATABASE_URL` unset, `7/7` fresh-subprocess circular-import matrix, `58` architecture/contract tests, `488` targeted W2-D1 unit tests, `1,227` P0 product unit tests across `38` files, `8/8` plugin zero-drift hashes, `9/9` immutable Alembic revisions, `GOV-WS-001` byte hygiene, `git diff --check`, `graphify update .`, and `scripts/check_agent_state.py --json`), and handed back for independent re-review **`r02`** (`SECURITY HOLD = ACTIVE`).

### Surprises & Discoveries
1. **Circular import trap in `audit_provenance` (`CORE-05`):** Extracting pure `audit_provenance/events.py` + PEP 562 `__getattr__` in `audit_provenance/__init__.py` broke all circular imports cleanly across all `7` Core modules (`CIRC_IMPORT_EXIT=0`). Note that `infrastructure/__init__.py` eagerly imports `local_artifact_store.py`, which imports pure DTOs from `dataset/preprocessing_contracts.py` (never `dataset.service`), so `import ai_lifecycle.audit_provenance` loads zero domain service/persistence modules (`dataset.service`, `plugin_management`, `evaluation`, `workflow`, `model_lifecycle`, `human_review`, `audit_provenance.provenance`, `audit_provenance.schemas`).
2. **Additional security tightening caught by W2-D1 unit tests (`CORE-03` & `CORE-14`):**
   - In `LocalPythonPluginLoader._verify_loaded_module_origin()`, verifying a loaded module against only its own top-level package module was tautological for top-level refs (`ai_lifecycle_plugins.<pkg>`) when `sys.modules["ai_lifecycle_plugins.<pkg>"]` was spoofed with a `SourceFileLoader` pointing outside the plugin tree. Tightened `_verify_loaded_module_origin()` to also verify via direct `os.lstat()` + `is_relative_to()` that the top-level plugin source file resides inside `sys.modules["ai_lifecycle_plugins"].__path__`!
   - In `LocalArtifactStore`, legacy `_seal_and_publish`, `_cleanup_seal_file`, `_verify_published_file`, and `_stream_file` still called `_is_link_or_junction()` (`Path.is_symlink`/`Path.is_junction`). Upgraded those pre-W2-A call sites to direct `_require_not_link_or_junction()` / `os.lstat()` while preserving all W2-A `L852+` evaluation-sealing helpers untouched, ensuring zero `Path.is_symlink()`/`Path.is_junction()` calls across `put`/`get`/`exists`/`verify`!
3. **Post-W2-B test alignments (`58a5a74`):**
   - `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` (added in W2-B `58a5a74`) passed `resolver_factory=...` to `DomainValidationCoordinator` and lacked `WorkflowRepository.get`, `DatasetQueryService.get_dataset_version`, `PluginRegistryQueryService.get_registration`, and `AuditCommandService` monkeypatches; aligned cleanly to `W2D-D2` & `W2D-D3`.
   - `tests/unit/test_preprocessing_contracts.py:611` mutated `registration.registration_metadata["nested"][1]["release"]` assuming mutable dict; aligned to verify raw input detachment AND `TypeError` on mutating `registration.registration_metadata` or `basis.registration_metadata` (`CORE-12`).
4. **Zero-DDL verification for `MIG-01` and `MIG-04`:** `JSONB(none_as_null=True)` emits identical PostgreSQL DDL (`failure_reason JSONB`) and `ValidationResult.metadata_` `default=dict` is Python-side only; `alembic heads` stays `d83e5a17c402` and `alembic upgrade head --sql` renders all `9` revisions (`303` lines) cleanly with `DATABASE_URL` unset.

---

## 14. Verification Results

### 14.1 Executed Offline Checks (`2026-11-26`, `PYTHONDONTWRITEBYTECODE=1`, `DATABASE_URL` unset)

| Check | Exact Command | Result | Details |
| --- | --- | :---: | --- |
| **Ruff Lint** | `uv run --no-sync python -B -m ruff check --no-cache src tests migrations scripts` | **PASS** | Exit `0` (`All checks passed!`) |
| **Ruff Format** | `uv run --no-sync python -B -m ruff format --check --no-cache src tests migrations scripts` | **PASS** | Exit `0` (`241 files already formatted`) |
| **Strict Mypy (`python -m mypy`)** | `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2d1_mypy" src migrations tests` | **PASS** | Exit `0` (`Success: no issues found in 230 source files`; direct `.venv\Scripts\mypy.exe` trampoline remains blocked by Windows Smart App Control `os error 4551`) |
| **Alembic Heads** | `uv run --no-sync python -B -m alembic heads` | **PASS** | Exit `0` (single head `d83e5a17c402 (head)`) |
| **Alembic Offline SQL (`MIG-03`)** | `uv run --no-sync python -B -m alembic upgrade head --sql` | **PASS** | Exit `0` with `DATABASE_URL` unset (`303` lines of PostgreSQL DDL rendered across all `9` revisions) |
| **7-Module Circular Import Matrix (`CORE-05`)** | Fresh subprocess `uv run --no-sync python -B -c "import <mod>"` across `dataset.service`, `plugin_management.service`, `evaluation.service`, `workflow.service`, `audit_provenance`, `audit_provenance.provenance`, `workflow.orchestrator` | **PASS** | Exit `0` (`7/7` independent first-imports succeeded with zero circular `ImportError`) |
| **Architecture & Contract Suites** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture tests/contract -q` | **PASS** | Exit `0` (`58 passed in 6.92s`, `0` skipped) |
| **Targeted W2-D1 Unit Suites (`20` files)** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error <20 targeted W2-D1 unit files> -q` | **PASS** | Exit `0` (`488 passed, 1 skipped in 22.19s` — single pre-existing unprivileged Windows symlink skip at `tests/unit/test_local_artifact_store.py:301`) |
| **Full P0 Product Unit Suite (`38` files)** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error <38 P0 product unit files> -q` | **PASS** | Exit `0` (`1227 passed, 1 skipped in 41.66s` — single pre-existing unprivileged Windows symlink skip at `tests/unit/test_local_artifact_store.py:301`) |
| **8-Plugin Zero-Drift & 9-Migration Immutability** | `LocalPluginArtifactHasher` vs `compute_path_sha256` across all `8` plugins + exact SHA-256 verification of all `9` files under `migrations/versions/` | **PASS** | Exit `0` (`8/8` plugin hashes 100% unchanged; `9/9` migration revisions byte-for-byte unchanged; `git status --short migrations/versions src/ai_lifecycle_plugins` empty) |
| **Patch, Byte Hygiene & Doc Links** | `git diff --check -- src/ai_lifecycle migrations/env.py alembic.ini tests/architecture tests/unit tests/integration` + `GOV-WS-001` UTF-8/LF/EOF/no-trailing-whitespace audit across all `68` W2-D1 files + relative Markdown link & stale-prose audit on this ExecPlan | **PASS** | Exit `0` (`DIFF_CHECK_EXIT=0`; `HYGIENE_ERRORS=[]`; `0` broken relative links; `0` literal host workspace paths; `0` stale draft claims) |
| **Knowledge Graph Refresh** | `graphify update .` | **PASS** | Exit `0` (AST knowledge graph refreshed after final W2-D1 code edits) |
| **Governance State Checker** | `uv run --no-sync python -B scripts/check_agent_state.py --json` | **PASS** | Exit `0` (`status: "PASS"`, `0` errors) |
| **Live PostgreSQL Integration / E2E / Alembic DB** | `tests/integration/*`, `tests/e2e/*`, `alembic current`/`check` | **SKIPPED** | Offline scope (`DATABASE_URL` unset; zero PostgreSQL connections attempted; `PG-W2D1-01`–`PG-W2D1-05` deferred) |
| **PowerShell Runner (`verify.ps1`)** | `& .\scripts\verify.ps1` | **SKIPPED / BLOCKED** | Host PowerShell execution policy blocks direct launch of `scripts/verify.ps1` (and `verify.ps1` calls blocked `.venv\Scripts\mypy.exe`); all offline commands executed directly via PSF-signed `python -B -m ...` above |

*(Exact `38`-file P0 product unit list: the `35` P0 product unit files from W2-B plus the `3` new W2-D1 modules `test_core_admin_audit_and_validation.py`, `test_domain_validation_coordinator.py`, and `test_migrations_env_offline.py`.)*

### 14.2 Implemented `W2-D1` Subject Manifest (`67` Code, Config & Test Files)

| Path | Bytes | SHA-256 | Git State |
| --- | ---: | --- | :---: |
| `alembic.ini` | 5,086 | `9f5042d1b3ccf33b24aa54a817de75e09aa75202e8b9027cbe927950b5a18201` | modified |
| `migrations/env.py` | 2,232 | `da691e57124f64a56638909eec798e86e5600554094e7757bcef31322bec5651` | modified |
| `src/ai_lifecycle/audit_provenance/__init__.py` | 1,777 | `1fa6440d2e7c996a8284b5137bba617ae9aa46d7fc8de7276ef409b3924b01e6` | modified |
| `src/ai_lifecycle/audit_provenance/events.py` | 4,067 | `262c4d944b433c51b2f7012f65a5199ec282a99e27b5f8ac7c9e63a536ece8a3` | untracked |
| `src/ai_lifecycle/audit_provenance/provenance.py` | 20,833 | `8ee1ede0686c9f8697bb51120cebf0945a85559e1a39a92175e668b247a34a1f` | modified |
| `src/ai_lifecycle/audit_provenance/schemas.py` | 21,615 | `a0d2a6e0322112625233760a01a77d25add370af61af9332ac0322744e2e9845` | modified |
| `src/ai_lifecycle/audit_provenance/service.py` | 4,296 | `53138d754d812b1d8f87b556383c93d1352e70aeb3fa859c2971955abdce08e6` | modified |
| `src/ai_lifecycle/common/immutable_json.py` | 2,343 | `0feb8796d929e95b0c686b5991cb3c1eb70784fef34d4b197ed55a82a38cdb7b` | modified |
| `src/ai_lifecycle/dataset/repository.py` | 4,759 | `991dd161116887ab52f759429f312122637d726c48db48ce8ade615fc6c4219b` | modified |
| `src/ai_lifecycle/dataset/schemas.py` | 1,497 | `fa7af8626a802996138f9d9f4e4e7286a1f6972c8d9ceeed6b002e5e7da82e2e` | modified |
| `src/ai_lifecycle/dataset/service.py` | 16,490 | `441a9b23a2d4c8ee60fec1c14f2c2b36a40af75b44ed5efbc9d02b23c9d66c79` | modified |
| `src/ai_lifecycle/evaluation/models.py` | 6,962 | `a38197273afd6b316eacaad61143dbd86b4d2b7dd00953acbe864caf4a8efde0` | modified |
| `src/ai_lifecycle/evaluation/schemas.py` | 3,790 | `445c2a999d63b9888a949cc9196d199d3fe36cab181172147f7012c59c323130` | modified |
| `src/ai_lifecycle/evaluation/service.py` | 21,897 | `91f4c5e86c30ffdaf9b9a6c097fc56a660749cf8166f6f82cce1a027300911c7` | modified |
| `src/ai_lifecycle/human_review/repository.py` | 4,929 | `72a31dbee7b3fb4edca57d5576b9decfc22ecefe4a6393ca17c819988694d56d` | modified |
| `src/ai_lifecycle/human_review/service.py` | 11,455 | `fda518446ca81afb105305cb6f5548c39847082d70c043b316500fbda7e16f44` | modified |
| `src/ai_lifecycle/infrastructure/local_artifact_store.py` | 67,969 | `fcc42f897ba653fccd94213b56722a267c327dee4a1b945a000c507fb0f12898` | modified |
| `src/ai_lifecycle/model_lifecycle/contracts.py` | 7,506 | `9becddd255f1700782e6503e6724a914eb46a49dbae2a8304c84292093500592` | modified |
| `src/ai_lifecycle/plugin_management/__init__.py` | 796 | `601c3584b801aaeff6cc58d32a4f5e95a1dcd729b10fdc0fca878d83468c00b9` | modified |
| `src/ai_lifecycle/plugin_management/artifact_integrity.py` | 18,384 | `337aad93eb5e8408f579dc41250c6581c375e34978d897d57ea85ab4ecd57c91` | modified |
| `src/ai_lifecycle/plugin_management/errors.py` | 2,505 | `3819f4d8ceac65c256aad731e8f7906a9d6d4f7abf28205e2a44ad8686d4b640` | modified |
| `src/ai_lifecycle/plugin_management/loader.py` | 16,323 | `5f0c19fbe09e9804b502085e3076720fb2972fa1192d8bc2ec65b54233289a09` | modified |
| `src/ai_lifecycle/plugin_management/resolver.py` | 9,652 | `d7131749795066fb2d72d810dbab86c3467b62262fb02d77af9c7ca49bd359b5` | modified |
| `src/ai_lifecycle/plugin_management/schemas.py` | 1,457 | `6e09fcd6b7ea9672584b1066b5d690dfbea9cb3117d087a3e8da0c5b9bea7525` | modified |
| `src/ai_lifecycle/plugin_management/service.py` | 8,056 | `a4d40075416678441420cb0b6dad96892d2c96271964d80c4ee909c16c50b14f` | modified |
| `src/ai_lifecycle/workflow/__init__.py` | 5,606 | `b5c6f813f5c8f972a2a7778b53de6ba813f0ced209929e699b387bafaaf18469` | modified |
| `src/ai_lifecycle/workflow/_snapshot_identity.py` | 1,907 | `389ed63b1eac1bab391929900b1fba9bc0f330263b3011a0db8ed7752474507c` | untracked |
| `src/ai_lifecycle/workflow/evaluation.py` | 49,123 | `14b631a72458ef8605e09cd0edece6aac9f675ad2d456094a829c38b32ba956b` | modified |
| `src/ai_lifecycle/workflow/evaluation_contracts.py` | 9,390 | `5b8e5fa421c0e2e3bfc9a93a7522d05de16a491a68829bad7b08ad8f9e536b14` | modified |
| `src/ai_lifecycle/workflow/models.py` | 3,167 | `90cc2eeefe30d31ddf02fcf8c424199b38ac186dcfefda981974917b79d25fa7` | modified |
| `src/ai_lifecycle/workflow/orchestrator.py` | 11,748 | `a6093806c88e391f1798d8e801fcdeff748401b3526992b8db82b0e813157da1` | modified |
| `src/ai_lifecycle/workflow/preprocessing.py` | 28,759 | `37662d1a60b8b4b788fef3d85167087d18e24a7a1259b26a41a660eeec65f8e0` | modified |
| `src/ai_lifecycle/workflow/preprocessing_contracts.py` | 3,442 | `589b450931a922a6d7e166d81718979e9aefe8e16591182a6f0d20692515b8fb` | modified |
| `src/ai_lifecycle/workflow/schemas.py` | 9,244 | `7560261fdc86713cdcfe2b5a244eb614b348283d46ca09367775ecbfc4bc75d0` | modified |
| `src/ai_lifecycle/workflow/service.py` | 36,310 | `7b3ab1aa731c77f89b9ad418a1b98d768759239b4f05ab456d02f61ad7fd5179` | modified |
| `src/ai_lifecycle/workflow/stage_projection.py` | 6,023 | `5c5139a7936bd8be685500fd812ad028938014bf7f1112577bac4381a6aba62b` | modified |
| `src/ai_lifecycle/workflow/training.py` | 48,988 | `d467bc433246514acbcbb2da22302e163f4fd7ac3e0b920e4b30dfdcfb12bdda` | modified |
| `src/ai_lifecycle/workflow/training_contracts.py` | 6,273 | `83cba59383862d8b4178a8ab447a89eba7eb68628f1bb0a830d983fe5e1a8d30` | modified |
| `src/ai_lifecycle/workflow/validation.py` | 22,939 | `d8aec699ab798068462bf939cd1ddb4db8102b039a20607a06c6e726317b4662` | modified |
| `tests/architecture/test_import_boundaries.py` | 5,135 | `9a7fe232a936f77180f8faaa3d2464b6cd1426f14d224bc150fd05214a6951b3` | modified |
| `tests/integration/test_audit_and_provenance_integration.py` | 24,275 | `cbf2668748f40cd88db4f31b09c712f6feb687dde69576732654f86359c636fd` | modified |
| `tests/integration/test_domain_validation.py` | 34,718 | `f7016d6e98ea46c2b68b3d762da7edf1c48b97adaf995d07750541d360d6e3f3` | modified |
| `tests/integration/test_evaluation_and_quality_gate.py` | 29,995 | `3f6de1602c354a177d46501fa912d96b1b978911106752314438b0d16ea8d342` | modified |
| `tests/integration/test_human_review.py` | 30,176 | `b608f905dfa471bebce982a850bae960e823382b0b36d642cd8cc85dde0f04e3` | modified |
| `tests/integration/test_model_lifecycle_and_training.py` | 24,645 | `d1ea9f2c70dc063a4568a48fbf660722541f01a5d8d9621b91e8805acf810bd4` | modified |
| `tests/integration/test_source_preprocessing.py` | 17,222 | `f87f81f3794e852328cf214adefc673c48f097b78c8fbc3a1fb10356a168ce34` | modified |
| `tests/integration/test_workflow_service.py` | 32,932 | `ed2be377927d768747104d0b2680b6ad00939ec5c272bf5722aaedf34c36ad16` | modified |
| `tests/unit/test_audit_and_provenance.py` | 43,810 | `c0847af08014583ee23753d2b47a234ede346a308666416c4554fd03faa0a962` | modified |
| `tests/unit/test_core_admin_audit_and_validation.py` | 16,251 | `ff53b5978a0fb9f2713a729359defc61dde5ca46e9ee39ebc41fb84629c56fd8` | untracked |
| `tests/unit/test_domain_validation_coordinator.py` | 22,708 | `5aa16b802a15f76c569ed6c490bbcb72f10743d2d93d72b1bab8ffedd5639900` | untracked |
| `tests/unit/test_human_review_contracts.py` | 28,719 | `51f8e826973ab7ab12052f57c5c39e247d3b7daa4d5b9042024fa827d26e7ca0` | modified |
| `tests/unit/test_local_artifact_store.py` | 47,887 | `4961482f004601a32a3b64d8e82068df24e029e6babf8cccb9e5bca7f5127d74` | modified |
| `tests/unit/test_migrations_env_offline.py` | 3,885 | `854d617d9791eee3096876ffb7d97456c22ffc0ff46133950515fa1bffbe6412` | untracked |
| `tests/unit/test_model_evaluation_coordinator.py` | 106,553 | `d6346cc58a000f79e4e1e1c5e15c3dc10846c7072bdc6df8a545bc03b947cdfd` | modified |
| `tests/unit/test_model_lifecycle_contracts.py` | 21,506 | `4dfa04d5aed3f2cf9f59a8014c46f44afea97146fbf19d39ac3976dff89b3a5a` | modified |
| `tests/unit/test_model_training_coordinator.py` | 48,663 | `b0c7957c584ddbe343b0d2e5ec8bf430cfe16e42e81c3cfcf1e01c4089705d43` | modified |
| `tests/unit/test_plugin_artifact_integrity.py` | 14,165 | `6e06846fcc60eede985ca4bb2d6c510cc09a1afec7a63b9fbd1c54d659864b02` | modified |
| `tests/unit/test_plugin_loader.py` | 11,288 | `6676983e7ee78b5eb8121fd552157c2ab7d3ab7f621d99d719ad8b1a15364d1e` | modified |
| `tests/unit/test_plugin_registration_validation.py` | 5,275 | `f3fa475fdc9d703da27c4205d9606cc56d207d2e58630daebad30b45bd133180` | modified |
| `tests/unit/test_plugin_snapshot_verification.py` | 7,193 | `111aa8aee33bcbb9520323554e54702660721ee68dc6ce460a0995db7bc640e2` | modified |
| `tests/unit/test_preexecution_diagnostics.py` | 39,335 | `a07ed6e41dd14e1cdb9c6164c72cb9277b73084c0e1ed0b0332aeb8aac83e728` | modified |
| `tests/unit/test_preprocessing_contracts.py` | 26,060 | `41c6cc76ae1688551e4edc284a5dfe95916e1ce997974391f4df89c87951b525` | modified |
| `tests/unit/test_quality_gate_policy_schemas.py` | 5,990 | `fb641ed62b832e461c75c2be1d1857681799d1f573414bef56a66c7be54ec99b` | modified |
| `tests/unit/test_source_preprocessing_coordinator.py` | 41,087 | `00a24115d12b51b3f023b25c175bfebcc1b9de98cd34fca3c2cbba114d4fb9cb` | modified |
| `tests/unit/test_validation_evidence.py` | 5,756 | `2cf94ec8afcec1a1214715d2a1ef94996c21df506d6d24a4e83bb8efd63f74d0` | modified |
| `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` | 36,726 | `d68f471f096351540d00b37c117a4ac397d221d54a22aab2628d64e0354d9092` | modified |
| `tests/unit/test_workflow_orchestrator_and_stage.py` | 50,411 | `d5cd8bc114bd2050a00a9081cf81837216f9f8dd44f528cdaea413cfb8d48506` | modified |

*(This promoted ExecPlan `docs/plans/checkpoint-p0-w2d-core-security-concurrency-audit.md` completes the `68`-file W2-D1 subject set and is intentionally excluded from the self-hash table above to avoid circular hash dependencies.)*

### 14.3 Preservation & Governance Evidence (`2026-11-26`)
- **All `8` Plugin Packages (`5` Real + `3` Demo):** Zero file modifications (`git status --short src/ai_lifecycle_plugins` empty) and `0` SHA-256 drift across `primary_cv` (`43cd33c3...`), `primary_cv_v1_0_1` (`7b997695...`), `secondary_detection` (`818a8d90...`), `secondary_detection_v1_0_1` (`1cc77b75...`), `secondary_detection_v1_0_2` (`1ee42029...`), `fake_demo` (`4da1328a...`), `preprocessing_demo` (`915d2310...`), and `validation_only_demo` (`0fd2b905...`).
- **All `9` Applied Alembic Revisions (`W2D-D5`):** Zero modifications under `migrations/versions/` (`2c8c464e7661` through `d83e5a17c402` byte-for-byte identical; head stays `d83e5a17c402`).
- **Protected Surfaces & Git Boundary:** Zero edits to `workflow/review.py`, `infrastructure/artifact_store.py`, `src/ai_lifecycle/api/*`, `src/ai_lifecycle/cli/*`, `docs/current.md`, `docs/agent/current_stage.md`, `docs/reviews/`, `docs/review-snapshots/`, `docs/adr/`, `README.md`, `docs/demo-guide.md`, `docs/technical-report.md`, `docs/testing.md`, `CHANGELOG.md`, `pyproject.toml`, `scripts/*`, the `15` pre-existing dirty tracked files (`graphify-out/graph.json` is gitignored/untracked and refreshed only by `graphify update .`), or the `5` untracked `M3-010` GCS files. `HEAD = 58a5a74d0f689a409de3582b7c4d84e317aea391`, `.git/index` clean (`0` staged, SHA-256 `0abe91c2407c587637e574ffc7d15aeaaee7ee68b90f92df74aafa4a676f40b0`), `git remote -v` empty (`SECURITY HOLD = ACTIVE`).

---

## 15. Review and Approval Status

- **Initial Design Review (`r01`):** `FAIL` (`W2D-DR-01`, `W2D-DR-02`, `W2D-DR-03` blocking; `W2D-DR-04`, `W2D-DR-05` non-blocking).
- **Final Design Sign-Off (`r02`):** **`PASS`** (`0` blocking findings, `0` non-blocking findings; `W2D-DR-01`–`W2D-DR-05` all **`CLOSED`**).
- **Maintainer Decisions (`W2D-D1` Option A2 & `W2D-D2`–`W2D-D5`):** **`ACCEPTED BY MAINTAINER` (`2026-11-26T21:08:51+07:00`)** (`W2-D1` zero-migration ONLY; `W2-D2` deferred).
- **Code Freeze Exception (`W2-D1` Implementation):** **`GRANTED BY MAINTAINER` (`2026-11-26T21:08:51+07:00`)** (strictly bounded to `W2-D1` zero-migration offline scope).
- **Post-Implementation Independent Review (`r01`):** **`FAIL`** (`W2D1-R01-01` & `W2D1-R01-02` blocking `MAJOR`, `W2D1-R01-03` non-blocking `MINOR` — all three remediated and offline-verified).
- **Post-Implementation Independent Re-Review (`r02`):** **`READY_FOR_REVIEW`** (awaiting independent strictly read-only post-implementation re-review `r02` by `@w2d1-reviewer`).
- **Human Acceptance / Local Git Recording:** **Awaiting independent post-implementation review `PASS`** (`SECURITY HOLD = ACTIVE`; zero staging, commit, or push).

---

## 16. Final Handoff / Next Action & Outcomes / Retrospective

- **Achieved (`M0`–`M5` + `r01` remediation, `2026-11-26`):** Completed adversarial design sign-off (`r02` `PASS`), received Maintainer approval for `W2D-D1` (Option A2) and `W2D-D2`–`W2D-D5` plus a bounded Code Freeze Exception for zero-migration `W2-D1` ONLY atop committed W2-B baseline `58a5a74d0f689a409de3582b7c4d84e317aea391`, implemented all `13` Core security/concurrency/audit/DAG/hygiene fixes (`CORE-03`–`CORE-08`, `CORE-10`–`CORE-16`) plus zero-DDL persistence/Alembic fixes (`MIG-01`, `MIG-03`, `MIG-04`), remediated all `r01` review findings (`W2D1-R01-01` exact namespace/package/submodule origin pinning & unimported regular-package/active-root zero-exec tests; `W2D1-R01-02` exact failing-capability attribution & Phase B / Tx2 TOCTOU config/capability/ID verification without re-hashing; `W2D1-R01-03` ExecPlan accuracy & manifest refresh) across `67` code/config/test files (`39` Core/Alembic + `28` test files, preserving `8/8` plugins, `9/9` migrations, and `15` pre-existing dirty tracked files byte-identical), resolved `CW-GAP-03` (`5` W2-A shared files), and completed full offline verification (`ruff check`, `ruff format --check` `241` files, strict `mypy` `230` source files, `alembic heads` `d83e5a17c402`, `alembic upgrade head --sql` `303` lines with `DATABASE_URL` unset, `7/7` circular-import matrix, `58` architecture/contract tests, `488` targeted W2-D1 unit tests, `1,227` P0 product unit tests across `38` files, `GOV-WS-001` byte hygiene across all `68` W2-D1 files, `git diff --check`, `graphify update .`, and `scripts/check_agent_state.py --json` `PASS`).
- **Next Action:** Hand off the `68`-file `W2-D1` implementation package (`67` code/config/test files + this promoted ExecPlan) directly peer-to-peer to `@w2d1-reviewer` for **independent read-only post-implementation re-review (`r02`)**, followed by separate formal review recording, separate Human Acceptance, separate `docs/current.md` handoff update, and separate local Git recording (`SECURITY HOLD = ACTIVE`).
- **Outcomes & Retrospective:** Independent adversarial review `r01` caught two high-impact defense-in-depth defects (cross-plugin `sys.modules` spoofing inside `ai_lifecycle_plugins` and Phase B/Tx2 TOCTOU + single-pass capability attribution in `workflow/service.py`) that were closed cleanly with `39` additional offline regression tests (`1,227` total P0 product unit tests) while preserving zero schema churn, `8/8` plugin zero-drift hashes, and `9/9` immutable Alembic revisions.
