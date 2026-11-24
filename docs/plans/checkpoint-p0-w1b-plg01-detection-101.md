# Checkpoint ExecPlan — P0 Post-Freeze Remediation W1-B: `secondary-bbox-detector` v1.0.1 Release & Deterministic Policy Seeding

- **Checkpoint Identifier:** `checkpoint-p0-w1b-plg01-detection-101`
- **Baseline Commit:** `35292cfe1f767bd6219e8a5613d60deedad7d9d3` (`35292cf` on `main`, sole parent `ed88a2249cfcbe486bb068441f64052263a6949d`)
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`), [ADR 0005](../adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03`), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), and Maintainer Design Decisions `Q1` & `Q2` (`2026-11-24`)
- **Active Scope (This Turn):** **REMEDIATED (`2026-11-24-r02`) / VERIFIED (OFFLINE) / `READY_FOR_RE_REVIEW`** — remediated both `BLOCKING` findings (`W1B-IR-01` in `detector.py` and `W1B-IR-02` in `seed.py`) with regression tests under authorized finding-remediation scope from baseline `35292cf`; executed all offline static, architecture, contract, P0 product unit, `1.0.0` immutability, `1.0.1` hash-coverage, and preservation checks; stopped awaiting independent implementation re-review (`CODE FREEZE EXCEPTION = M2–M5 + r02 REMEDIATION ONLY`; `SECURITY HOLD = ACTIVE`)
- **Status:** `READY_FOR_RE_REVIEW` (`REMEDIATED (r02) / VERIFIED (OFFLINE)` on baseline `35292cf`; zero PostgreSQL DB connections; PostgreSQL suites explicitly `SKIPPED`; `.git/index` clean with `0` staged; `SECURITY HOLD = ACTIVE`)

---

## Definition of Ready Resolution (8 Elements per `docs/agent/task_execution_contract.md`)

| # | Element | Resolved Authoritative Evidence |
| --- | --- | --- |
| 1 | **Objective / expected outcome** | Release an immutable version `1.0.1` of `secondary-bbox-detector` (`python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin`) that routes missing, truncated, or size-mismatched model artifacts and missing `output_target` staging targets strictly through Core's technical-failure flow (eliminating `1.0.0`'s silent synthetic-metric fallback, silent `template=[]` truncation fallback, silent `fallback://` stubs, and any check-then-use TOCTOU window), guarantees 100% `LocalPluginArtifactHasher` coverage over all executed plugin implementation code without changing Core, preserves `1.0.0` (`src/ai_lifecycle_plugins/secondary_detection/`) and all pinned `1.0.0` workflows byte-for-byte and hash-for-hash, makes `seed_secondary_detection()` select `QualityGatePolicy` deterministically on both fresh databases and databases already containing `1.0.0` rows, and minimally synchronizes `README.md` and `docs/demo-guide.md` to the `1.0.1` `seed-demo`/`verify` default while preserving historical `1.0.0` entrypoint documentation. |
| 2 | **Authoritative requirements** | [Domain Contract](../domain-contract.md) (§§1–6, separation of technical failures vs negative business outcomes, exact plugin version traceability), [Plugin Registry Design](../plugin-registry.md) (§§4, 6, 13–16, 19–22: immutable `(plugin_id, version)` release identity, exact version resolution, `artifact_hash` integrity, no silent artifact mutation), [Workflow State Model](../workflow-state-model.md) (evaluation technical failure `FAILED` vs business-negative `GATE_FAILED`), [Architecture](../architecture.md), [Lifecycle Data Model](../lifecycle-data-model.md), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), the three Maintainer hold conditions in [the Wave 1 ExecPlan](checkpoint-p0-wave1-core01-doc-reconciliation.md#5-exclusions-held-and-deferred-items), Design Review findings `W1B-DR-01`, `W1B-DR-02` & `W1B-DR-03`, and Maintainer Decisions `Q1` & `Q2` (`2026-11-24`). |
| 3 | **Change boundary and exclusions** | **Bounded future implementation scope (requires separate grant after design re-review):** new self-contained sibling plugin package `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/` (`__init__.py`, `boxes.py`, `detector.py`, `image_io.py`, `plugin.py`), `src/ai_lifecycle/cli/seed.py`, `src/ai_lifecycle/cli/main.py`, minimal version/entrypoint sync in `README.md` (`L364-L369`, `L463`) and `docs/demo-guide.md` (`L19`, `L206`) per `Q1`, and targeted offline tests (`tests/unit/test_secondary_detection_plugin.py`, `tests/unit/test_seed_secondary_detection.py`, `tests/unit/test_model_evaluation_coordinator.py`, `tests/unit/test_cli.py`, `tests/contract/test_real_domain_plugins_contract.py`). **Strict exclusions:** zero changes to `src/ai_lifecycle_plugins/secondary_detection/*` (`1.0.0`), zero changes to Core modules (`plugin_management`, `workflow`, `evaluation`, `dataset`, `model_lifecycle`, `human_review`, `audit_provenance`, `infrastructure`, `api`), zero Alembic migrations, zero changes to `CORE-02` / `PLG-02` / `docs/technical-report.md` / `docs/testing.md` / `docs/current.md` / `docs/agent/current_stage.md` / protected dirty tracked files, zero DB connections, and zero Git/publication actions. |
| 4 | **Behavioral invariants / functional requirements** | (1) `1.0.1` `evaluate()` reads detector weights directly via EAFP (`BBoxDetector.load(...)`) with zero `exists()` fallback branch and zero `super().evaluate()` delegation; model path resolution distinguishes an absent key from an explicitly provided blank or wrong-type value (`"model_local_path" in evaluation_context` -> `"weights_path" in model_ref.metadata` -> `model_ref.artifact_ref`), consulting the next source ONLY when the higher-priority key is absent and failing closed with `ValueError` before any model read when an explicit key is blank or non-string (`W1B-DR-03`); `BBoxDetector.load()` strictly validates manifest length, schema, `template_blob_len`, per-class `template_len` vs `template_width * template_height`, exact byte bounds (never falling back to `template=[]`), finite floats, and exact payload consumption (`blob_offset == len(template_blob)`). Missing, 1-byte truncated, or size-mismatched weights raise `FileNotFoundError`/`OSError`/`ValueError`, causing `ModelEvaluationCoordinator` to record `EvaluationRunStatus.FAILED` + `WorkflowState.FAILED` (`EVALUATION_MODEL_UNAVAILABLE` pre-admission or `EVALUATION_EXECUTION_FAILED` post-admission) with zero `EvaluationResult`/`QualityGateResult`/`ReviewTask`. (2) Per `Q2`, `1.0.1` `preprocess()` and `train()` remove both `fallback://` branches and raise `ValueError` when `output_target` is missing. (3) On valid inputs, `1.0.1` produces predictions, metrics, and Quality Gate decisions equivalent to `1.0.0` (while `weights.bin` bytes/SHA-256 reflect `version="1.0.1"`), and repeated `1.0.1` runs on the same input produce byte-for-byte identical artifacts and identical SHA-256 digests. (4) `secondary_detection_v1_0_1/` imports only Python 3.12 stdlib, `ai_lifecycle.domain_contract`, and intra-package relative modules so `LocalPluginArtifactHasher` hashes 100% of executed `1.0.1` code. (5) `src/ai_lifecycle_plugins/secondary_detection/` (`1.0.0`) retains exact hash `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`. (6) `1.0.1` `get_policy()` returns `("secondary-detection-default-gate", "1.0.1")` with unchanged thresholds (`mean_iou >= 0.65`, `detection_f1 >= 0.75`, `CombinationRule.ALL`); `seed_secondary_detection()` deterministically selects/registers `(reg_101, policy_101)` with `source_plugin_registration_id == reg_101.id` and `ACTIVE` fail-closed guards on both fresh and existing-`1.0.0` DBs. (7) Per `Q1`, `README.md` and `docs/demo-guide.md` document `1.0.1` as the `seed-demo`/`verify` default while preserving historical `1.0.0` entrypoint references and all ADR 0008/0009 hardening. |
| 5 | **Preconditions, dependencies and authorization boundary** | Baseline `35292cf` (Wave 1 accepted under [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md)) is committed locally and verified. Maintainer locked `Q1` and `Q2` on `2026-11-24`. **Implementation is NOT yet authorized:** this revised ExecPlan stops at `READY_FOR_DESIGN_RE_REVIEW` pending independent design re-review confirming `W1B-DR-01`/`W1B-DR-02` remain closed and `W1B-DR-03` is closed, plus a separate explicit Maintainer Code Freeze Exception grant for implementation. |
| 6 | **Acceptance criteria** | All 8 offline verification criteria (`AC-W1B-01` through `AC-W1B-08`) pass with zero DB connections: missing/truncated/size-mismatched weights technical-failure routing (direct & post-admission via `ModelEvaluationCoordinator`), key-presence model path precedence rejecting explicit blank/wrong-type keys before model read (`W1B-DR-03`), fail-fast `preprocess()`/`train()` + `1.0.0`-vs-`1.0.1` prediction/metric/gate equivalence + intra-`1.0.1` byte/SHA-256 determinism, 100% hash coverage + tamper rejection + AST zero-cross-import proof, `1.0.0` byte/hash immutability + dual-version `verify_capability_snapshot()` coexistence, deterministic `seed_secondary_detection()` across all 6 DB states, minimal `README.md`/`docs/demo-guide.md` doc sync preserving ADR 0008/0009 invariants, Ruff/mypy/Alembic heads/architecture/contract/unit green, byte hygiene `PASS`, and `check_agent_state.py --json` `PASS/0`. |
| 7 | **Verification route** | Offline, database-free route (`DATABASE_URL` unset, `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider -W error`): Ruff lint & format, strict `mypy`, `alembic heads`, `tests/architecture`, `tests/contract`, targeted + P0 product unit suites, explicit hash-immutability, hash-tamper & doc-invariant checks, `git diff --check`, and `scripts/check_agent_state.py --json`. Live PostgreSQL suites (`tests/integration/*`, `tests/e2e/*`, `alembic current`/`check`) remain `SKIPPED` unless separately authorized for an explicit test DB target. |
| 8 | **Review / completion requirements** | Two distinct independent review gates: (1) **Design Re-Review Gate (current stop):** independent read-only re-review of this revised ExecPlan verifying `W1B-DR-01`, `W1B-DR-02`, `W1B-DR-03`, `Q1`, and `Q2` before any implementation grant. (2) **Post-Implementation Independent Review Gate:** after authorized implementation and offline verification, stop at `READY_FOR_REVIEW` for independent read-only review, separate review recording, separate Human Acceptance, and separate local Git recording (`SECURITY HOLD = ACTIVE`). |

---

## 1. Objective and Motivation

In `secondary-bbox-detector` version `1.0.0` (`src/ai_lifecycle_plugins/secondary_detection/`), four silent fallback behaviors violate the Domain Contract separation between technical failures and valid domain outputs:

1. **Missing-model metric fabrication in `evaluate()` (`plugin.py:549-560`):** When `weights_path` does not exist, `1.0.0` returns synthetic passing metrics (`mean_iou=0.80, precision=0.85, recall=0.80, detection_f1=0.824`, `output_metadata={"fallback": True}`) that exceed the default Quality Gate thresholds (`mean_iou >= 0.65`, `detection_f1 >= 0.75`). If a model artifact disappears between `ModelEvaluationCoordinator` detached preparation and `handle.evaluate()` invocation (or during direct plugin invocation), the system fabricates passing evaluation evidence instead of failing technically (`EvaluationRunStatus.FAILED` / `WorkflowState.FAILED`).
2. **Silent weights truncation in `BBoxDetector.load()` (`detector.py:471-492`, flagged by `W1B-DR-01`):** `1.0.0`'s decoder does not validate `4 + manifest_len <= len(payload)` or `len(template_blob) == manifest["template_blob_len"]`, and when `len(tpl_bytes) != tpl_len * 4` (for example, a weights file truncated by 1 byte) it silently sets `template = []` and continues degraded scoring instead of raising a technical error. It also ignores trailing leftover bytes in `template_blob`.
3. **Missing-staging fallbacks in `preprocess()` (`plugin.py:302-312`) and `train()` (`plugin.py:433-443`, confirmed by `Q2`):** When `"output_target"` is absent from `execution_context` / `run_context`, `1.0.0` returns `fallback://secondary-prepared` / `fallback://secondary-model` with a zero SHA-256 digest instead of failing fast with `ValueError` (unlike `primary_cv/plugin.py:364-365`).

Per [Plugin Registry Design](../plugin-registry.md) §§6, 21–22, `("secondary-bbox-detector", "1.0.0")` is an **immutable published release** pinned to `artifact_ref = "python://ai_lifecycle_plugins.secondary_detection:plugin"` and `artifact_hash = "sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1"`. Modifying any byte inside `src/ai_lifecycle_plugins/secondary_detection/` would break every existing `PluginRegistration` and pinned `Workflow` referencing `1.0.0`.

Therefore, `W1-B` designs a new immutable release `1.0.1` that resolves all four requirements cleanly:

1. **Direct technical failure without TOCTOU, metric fabrication, or silent truncation** in `1.0.1` `evaluate()`, `BBoxDetector.load()`, `preprocess()`, and `train()`.
2. **100% `LocalPluginArtifactHasher` coverage** over every executed `1.0.1` plugin file while leaving `1.0.0`'s directory and hash untouched.
3. **Deterministic `QualityGatePolicy` selection in `seed.py`** across both fresh databases and databases that already contain `1.0.0` registrations, policies, and pinned workflows.
4. **Minimal documentation sync (`Q1`)** in `README.md` and `docs/demo-guide.md` aligning `seed-demo` and `verify` defaults to `1.0.1` while keeping `1.0.0` entrypoint guidance for historical pinned workflows.

---

## 2. Baseline and Initial State

- **Git Branch & `HEAD`:** `main` at `35292cfe1f767bd6219e8a5613d60deedad7d9d3` (`chore(p0): record accepted Wave 1 CORE-01 and demo doc reconciliation`, sole parent `ed88a2249cfcbe486bb068441f64052263a6949d`).
- **Git Index (`.git/index`):** Clean (`0` staged paths; raw SHA-256 `84c860b7cb0f64bcbcee99906908db05bac614aaa41865c3d17a3d615db240f0`).
- **Remotes:** Empty (`git remote -v` returns empty output; `SECURITY HOLD = ACTIVE`).
- **Baseline Reference File Manifest (Observed at `35292cf`):**

| Path | Bytes | SHA-256 (Observed) | W1-B Role |
| --- | ---: | --- | --- |
| `src/ai_lifecycle_plugins/secondary_detection/__init__.py` | 348 | `c68593c5ed3f296f29a42d99cdf1754c811a5ba9be0c44967b12df3059cfad87` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/boxes.py` | 6,741 | `52fd1d2925e0bd658b1762b072cc4ab1b7569684790e40355963f563b4b3b003` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/detector.py` | 20,780 | `7223bf62e9f9dceba0940aff74ce5118e1edce49cd396373a5c0ea8703a09d84` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/image_io.py` | 10,130 | `5c2f8e30e98ffd1813c9f75e0cbe4077344b94867e8cc2f2555e62efba7e37fd` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/plugin.py` | 26,103 | `5eef75045ee172d4bf957a0b2b29015855c09456b43c9451ba0952b93e853e67` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle/cli/seed.py` | 13,332 | `1bce087f5fdfbe1135229abcacb18e394df37d3f6ca5115c4e7dd5c07d4ef8b7` | Planned edit (when authorized) |
| `src/ai_lifecycle/cli/main.py` | 11,649 | `73c8bf52a845668522c572673a0434f74d29dfa398d36bca86bb84f8c9b5fcc9` | Planned edit (when authorized) |
| `README.md` | 29,911 | `511aae81e2f6234f34b5eeefb51f545b3bf53a08f442c753778f7ebca9fc732f` | Minimal Q1 doc sync (when authorized) |
| `docs/demo-guide.md` | 39,214 | `7ae870ea916869a6c478869a8878185b5eebeab2945b614c0fb7e18a507fd394` | Minimal Q1 doc sync (when authorized) |
| `src/ai_lifecycle/plugin_management/artifact_integrity.py` | 3,615 | `705553ac67a93f19995994ead1acc6c32c7c307bc7542b6c322a1eea63889fb3` | **UNTOUCHED CORE** |
| `src/ai_lifecycle/plugin_management/loader.py` | 3,056 | `9363f5ec13740258d5a7f4dd495a7c46f093b35a3b61716601c4273a9cdaab95` | **UNTOUCHED CORE** |

- **Observed `1.0.0` Artifact Hash:** `LocalPluginArtifactHasher().hash_reference("python://ai_lifecycle_plugins.secondary_detection:plugin")` = `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`.
- **Protected Uncommitted Worktree State:** The 13 pre-existing unstaged tracked files (including `docs/current.md` at `357,084` B / `2192a67df7714ece3fd63180b9a70b1aa6af26d788e842c86031a85930693cd9`) and all untracked M3/governance/verification-evidence files remain strictly off-limits.

---

## 3. Sources and Constraints

- [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Plugin Registry Design](../plugin-registry.md), [Workflow State Model](../workflow-state-model.md), [Lifecycle Data Model](../lifecycle-data-model.md).
- [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md) (P0 Code Freeze), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md) (demo hardening), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md) (Wave 1 acceptance).
- [PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), [Review Contract](../agent/review_contract.md).
- **Architecture AST invariants (`tests/architecture/test_p0_full_boundaries.py`, `tests/architecture/test_import_boundaries.py`):**
  - Core (`src/ai_lifecycle/`) must never import `ai_lifecycle_plugins`.
  - Core (outside `cli/seed.py`) must have zero concrete plugin ID or `domain_type` string branching.
  - Plugins (`src/ai_lifecycle_plugins/`) may import ONLY Python 3.12 stdlib and `ai_lifecycle.domain_contract` (plus intra-package relative modules).
  - CLI (`src/ai_lifecycle/cli/`) must never import `.models` or `.repository` from any Core module.
- **Database Schema Invariants (`d83e5a17c402`):**
  - `plugin_registrations`: `UniqueConstraint("plugin_id", "version", name="uq_plugin_registrations_plugin_id_version")` (`src/ai_lifecycle/plugin_management/models.py:27-31`).
  - `quality_gate_policies`: `UniqueConstraint("policy_key", "version", name="uq_quality_gate_policies_policy_key_version")` with provenance FK `source_plugin_registration_id -> plugin_registrations.id` (`src/ai_lifecycle/evaluation/models.py:24-36`).
- **Runtime Hasher Constraint (`src/ai_lifecycle/plugin_management/artifact_integrity.py:12-116`):**
  - `LocalPluginArtifactHasher.hash_reference(artifact_ref)` resolves `importlib.util.find_spec(reference.module_name)` and hashes the single directory in `spec.submodule_search_locations[0]` via `root.rglob("*")` (excluding `__pycache__` and `.pyc`). It does NOT follow imports to external or sibling packages.

---

## 4. Scope

### 4.1 Current Turn (Planning / Design Revision Only)
- Revise **only** `docs/plans/checkpoint-p0-w1b-plg01-detection-101.md` to close `W1B-DR-03` (key-presence model path precedence and direct `model_local_path=""` test) while preserving `Q1`/`Q2`, `W1B-DR-01`, and `W1B-DR-02`, then stop for independent design re-review.

### 4.2 Bounded Implementation Scope (Deferred Pending Design Re-Review & Separate Implementation Grant)

| Slice | Path | Action | Purpose |
| --- | --- | :---: | --- |
| **Plugin `1.0.1` Package** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/__init__.py` | Create | Export `SecondaryDetectionPluginV101` and `plugin = SecondaryDetectionPluginV101()`. |
| **Plugin `1.0.1` Package** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/boxes.py` | Create | Self-contained 2D box geometry, IoU, NMS, and detection metrics module (100% covered by `1.0.1` package hash). |
| **Plugin `1.0.1` Package** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py` | Create | Self-contained `BBoxDetector`, `ClassTemplate`, `DetectorWeights` (`version="1.0.1"`, wire schema `secondary-bbox-detector-v1`) with strict `load()` manifest-length, `template_blob_len`, per-class `template_len`, exact-consumption, and finite-value validation (`W1B-DR-01`). |
| **Plugin `1.0.1` Package** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/image_io.py` | Create | Self-contained PGM/PNG I/O and bilinear/nearest image resizer. |
| **Plugin `1.0.1` Package** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/plugin.py` | Create | Self-contained `SecondaryDetectionPluginV101` (`version="1.0.1"`), key-presence model path resolution + direct EAFP model load in `evaluate()` (`W1B-DR-03`), fail-fast `output_target` in `preprocess()`/`train()` (`Q2`), and version-aligned `get_policy()` (`version="1.0.1"`). |
| **CLI Seed & Verify** | `src/ai_lifecycle/cli/seed.py` | Modify | Set `SECONDARY_DETECTION_REF` to `v1_0_1`, retain `SECONDARY_DETECTION_V1_0_0_REF`, and add deterministic/fail-closed plugin & `QualityGatePolicy` selection guards. |
| **CLI Seed & Verify** | `src/ai_lifecycle/cli/main.py` | Modify | Import `PRIMARY_CV_REF` and `SECONDARY_DETECTION_REF` from `ai_lifecycle.cli.seed` in `handle_verify()` so CLI health check matches `seed-demo`. |
| **Minimal Doc Sync (`Q1`)** | `README.md` | Modify | Minimal sync at `L364-L369` and `L463`: document `secondary-bbox-detector` `v1.0.1` (`secondary_detection_v1_0_1`, `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin`, default policy `v1.0.1`) as the active `seed-demo`/`verify` default while explicitly preserving `v1.0.0` (`secondary_detection`, `python://ai_lifecycle_plugins.secondary_detection:plugin`) for pinned historical workflows. |
| **Minimal Doc Sync (`Q1`)** | `docs/demo-guide.md` | Modify | Minimal sync at `L19` and `L206`: document `secondary_detection_v1_0_1` (`v1.0.1`) as the active `seed-demo`/`verify` default while noting `v1.0.0` (`python://ai_lifecycle_plugins.secondary_detection:plugin`) remains preserved for historical workflows; preserve 100% of ADR 0008/0009 hardening (including 5 `Wait-DemoResource` occurrences). |
| **Offline Verification Tests** | `tests/unit/test_secondary_detection_plugin.py` | Modify | Retain all existing `1.0.0` tests; add `1.0.1` unit tests covering missing model `FileNotFoundError`, explicit blank/wrong-type `model_local_path` (including `model_local_path=""` with valid `weights_path` in `model_ref.metadata`) and explicit blank/wrong-type `weights_path` raising `ValueError` before reading the model (`W1B-DR-03`), 1-byte truncated / manifest-length-invalid / template-size-mismatched / trailing-byte / corrupt weights `ValueError` (`W1B-DR-01`), missing `output_target` `ValueError` (`Q2`), `1.0.0`-vs-`1.0.1` prediction/metric/gate equivalence + intra-`1.0.1` byte & SHA-256 determinism (`W1B-DR-02`), `1.0.0` hash immutability, `1.0.1` 100% hash coverage/tamper sensitivity, and AST zero-cross-import guard. |
| **Offline Verification Tests** | `tests/unit/test_seed_secondary_detection.py` | Create | Offline unit tests for `seed_secondary_detection()` covering fresh DB, existing ACTIVE `1.0.0` DB, existing DISABLED `1.0.0` DB, idempotent re-run, disabled `1.0.1` policy fail-closed, drifted `1.0.1` policy/registration fail-closed. |
| **Offline Verification Tests** | `tests/unit/test_model_evaluation_coordinator.py` | Modify | Add offline coordinator tests with real `SecondaryDetectionPluginV101` proving (a) post-admission missing model (`FileNotFoundError`) and (b) post-admission 1-byte truncated / size-mismatched weights (`ValueError`, `W1B-DR-01`) both atomically transition `EvaluationRun` & `Workflow` to `FAILED` (`EVALUATION_EXECUTION_FAILED`) with zero `EvaluationResult`/`QualityGateResult`/`ReviewTask`; plus dual-version `1.0.0` + `1.0.1` `verify_capability_snapshot()` coexistence test. |
| **Offline Verification Tests** | `tests/contract/test_real_domain_plugins_contract.py` | Modify | Parameterize `SECONDARY_DETECTION_V1_0_1_REF` alongside `PRIMARY_CV_REF` and `SECONDARY_DETECTION_REF` (`1.0.0`); add contract assertions that `1.0.1` and `primary_cv` raise technical exceptions on missing/corrupt model artifacts in `evaluate()`. |
| **Offline Verification Tests** | `tests/unit/test_cli.py` | Modify | Assert `handle_verify` loads `PRIMARY_CV_REF` and `SECONDARY_DETECTION_REF` (`v1_0_1`). |

---

## 5. Exclusions

1. **Zero modification to `1.0.0` plugin package:** All 5 files in `src/ai_lifecycle_plugins/secondary_detection/` (`__init__.py`, `boxes.py`, `detector.py`, `image_io.py`, `plugin.py`) MUST remain 100% untouched byte-for-byte.
2. **Zero modification to Core Framework modules:** `src/ai_lifecycle/plugin_management/*`, `src/ai_lifecycle/workflow/*`, `src/ai_lifecycle/evaluation/*`, `src/ai_lifecycle/dataset/*`, `src/ai_lifecycle/model_lifecycle/*`, `src/ai_lifecycle/human_review/*`, `src/ai_lifecycle/audit_provenance/*`, `src/ai_lifecycle/infrastructure/*`, and `src/ai_lifecycle/api/*` are strictly excluded.
3. **Zero schema / Alembic migrations:** Revision `d83e5a17c402` remains the single head.
4. **Deferred Wave 2 items excluded:** `CORE-02`, `PLG-02` (empty-dataset / path-traversal hardening), `docs/technical-report.md`, `docs/testing.md`, and live E2E script updates (`tests/e2e/test_p0_lifecycle_scenarios.py`, `tests/e2e/test_api_and_cli_e2e.py`).
5. **Protected worktree files excluded:** `docs/current.md`, `docs/agent/current_stage.md`, `scripts/*`, and all 12 other pre-existing dirty tracked files plus untracked M3/governance evidence remain strictly untouched.
6. **Zero database, Git, or publication actions:** `DATABASE_URL` remains unset during offline work; no `git add`, `git commit`, `git push`, or remote setup (`SECURITY HOLD = ACTIVE`).

---

## 6. Modules, Interfaces, and Detailed Design Specification

### 6.1 Package Structure & 100% Artifact Hash Coverage (`src/ai_lifecycle_plugins/secondary_detection_v1_0_1/`)

- **Entrypoint:** `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin`
- **Identity Metadata:**
  ```python
  PluginMetadata(
      plugin_id="secondary-bbox-detector",
      name="Secondary 2D Bounding-Box Detector",
      version="1.0.1",
      domain_type="object_detection_2d",
      capabilities=frozenset(
          {
              PluginCapability.VALIDATION,
              PluginCapability.PREPROCESSING,
              PluginCapability.TRAINING,
              PluginCapability.EVALUATION,
              PluginCapability.QUALITY_GATE_POLICY,
          }
      ),
  )
  ```
- **Why a self-contained sibling package (and why alternatives were rejected):**
  - *Rejected Alternative 1 — Subpackage `src/ai_lifecycle_plugins/secondary_detection/v1_0_1/`:* `LocalPluginArtifactHasher` computes `compute_path_sha256(Path(spec.submodule_search_locations[0]))` via recursive `root.rglob("*")`. Adding any file inside `secondary_detection/` changes `1.0.0`'s `artifact_hash`, invalidating every persisted `1.0.0` `PluginRegistration` and pinned `Workflow`.
  - *Rejected Alternative 2 — Thin sibling subclass in `secondary_detection_v1_0_1/` importing `ai_lifecycle_plugins.secondary_detection`:* `LocalPluginArtifactHasher.hash_reference("python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin")` hashes only `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/`. Any inherited or imported code in `secondary_detection/` would execute **outside** `1.0.1`'s `artifact_hash`, breaking byte-level integrity guarantees.
  - *Adopted Design — Self-contained sibling package `secondary_detection_v1_0_1/`:* Contains its own `boxes.py`, `detector.py`, `image_io.py`, `plugin.py`, and `__init__.py` with **zero imports from `ai_lifecycle_plugins.secondary_detection` or any other sibling plugin**. Every executed plugin byte resides inside `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/` and is hashed deterministically by unmodified `LocalPluginArtifactHasher`. Meanwhile, `src/ai_lifecycle_plugins/secondary_detection/` (`1.0.0`) has zero bytes changed and keeps its exact hash `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`.

### 6.2 Strict Weights Decoder (`W1B-DR-01`) & Technical Failure Flow in `1.0.1` (`evaluate()`, `preprocess()`, `train()`)

#### A. Strict Binary Weights Decoder in `secondary_detection_v1_0_1/detector.py` (`W1B-DR-01`)
`BBoxDetector.save()` writes the binary wire format `>I (manifest_len) + manifest_bytes (UTF-8 JSON, schema="secondary-bbox-detector-v1", version="1.0.1", template_blob_len=len(template_blob)) + template_blob` (packed big-endian `float32` templates).

`BBoxDetector.load(self, source_path: Path) -> None` MUST fail closed with `ValueError` (never silently producing `template = []` or accepting partial/overlong payloads):

1. **Header & manifest bounds:**
   - Read `payload = source_path.read_bytes()`.
   - If `len(payload) < 4`: raise `ValueError("Detector weights file too short")`.
   - Unpack `(manifest_len,) = struct.unpack_from(">I", payload, 0)`.
   - If `manifest_len == 0` or `4 + manifest_len > len(payload)`: raise `ValueError("Detector weights manifest length is invalid or truncated")`.
2. **Manifest JSON & schema validation:**
   - Decode `manifest_bytes = payload[4 : 4 + manifest_len]` as strict UTF-8 and parse with `json.loads(...)` (wrapping `UnicodeDecodeError` / `json.JSONDecodeError` or letting `ValueError` propagate).
   - Require `isinstance(manifest, dict)`, `manifest.get("schema") == "secondary-bbox-detector-v1"`, and `isinstance(manifest.get("classes"), list)` (else raise `ValueError`).
3. **Template payload length validation:**
   - Extract `template_blob = payload[4 + manifest_len :]`.
   - Extract `declared_blob_len = manifest.get("template_blob_len")`; require `isinstance(declared_blob_len, int) and not isinstance(declared_blob_len, bool) and declared_blob_len >= 0` (else raise `ValueError`).
   - Require `len(template_blob) == declared_blob_len` (else raise `ValueError("Detector weights template payload length mismatch")`).
4. **Per-class template bounds, unpacking & finiteness (ZERO `template = []` fallback):**
   - Initialize `blob_offset = 0` and build `loaded_classes: list[ClassTemplate]` before mutating `self.weights` (atomic in-memory load so a failed load leaves no half-mutated detector state).
   - For each `cm` in `manifest["classes"]`:
     - Require `isinstance(cm, dict)`.
     - Require `tpl_len`, `tpl_w`, `tpl_h`, `sample_count` to be non-bool `int` and `>= 0`.
     - If `tpl_len > 0` or `tpl_w > 0` or `tpl_h > 0`: require `tpl_len == tpl_w * tpl_h` (else raise `ValueError`).
     - Compute `byte_len = tpl_len * 4`.
     - Require `blob_offset + byte_len <= len(template_blob)` (else raise `ValueError("Detector weights template payload is truncated")`).
     - If `tpl_len > 0`: unpack `template = list(struct.unpack_from(f">{tpl_len}f", template_blob, blob_offset))`; require `all(math.isfinite(v) for v in template)` (else raise `ValueError`). Else `template = []` only when `tpl_len == 0` was explicitly serialized for a zero-sample class.
     - Advance `blob_offset += byte_len`.
     - Validate numeric class metadata (`mean_intensity`, `mean_contrast`, `aspect_ratio`, `mean_width`, `mean_height`) are non-bool numbers with `math.isfinite(...)` and `class_label` is `str` (else raise `ValueError`).
5. **Exact payload consumption & top-level scalar validation:**
   - After iterating all classes, require `blob_offset == len(template_blob)` (else raise `ValueError("Detector weights template payload has trailing bytes or size mismatch")`).
   - Require `image_width`, `image_height` to be non-bool `int >= 0` and `score_threshold`, `nms_iou_threshold` to be finite non-bool numbers (else raise `ValueError`).
   - Commit the validated fields onto `self.weights`.
   - `BBoxDetector.load()` remains compatible with valid serialized `"1.0.0"` and `"1.0.1"` weights manifests (while `save()` stamps `version="1.0.1"`).

#### B. Direct EAFP Weight Loading & Key-Presence Path Precedence in `SecondaryDetectionPluginV101.evaluate()` (Zero TOCTOU, Zero Fallback, `W1B-DR-03`)
Path resolution MUST distinguish an **absent** key from an **explicitly supplied** blank or wrong-type value (`""`, whitespace, `None`, non-`str`). Never use Python truthiness (`or`) across path sources: consult the next source **only** when the higher-priority key is absent. If an explicitly provided key is empty, whitespace-only, or not a `str`, raise `ValueError` **before** attempting to read any model file:

```python
def _require_non_blank_path(raw: object, label: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"{label} must be a non-empty string.")
    return Path(raw.strip())


def _load_detector_weights(
    model_ref: ArtifactDescriptor,
    evaluation_context: Mapping[str, Any],
) -> BBoxDetector:
    if "model_local_path" in evaluation_context:
        candidate_path = _require_non_blank_path(
            evaluation_context["model_local_path"],
            "evaluation_context['model_local_path']",
        )
    elif "weights_path" in model_ref.metadata:
        candidate_path = _require_non_blank_path(
            model_ref.metadata["weights_path"],
            "model_ref.metadata['weights_path']",
        )
    else:
        if not isinstance(model_ref.artifact_ref, str) or not model_ref.artifact_ref.strip():
            raise ValueError("model_ref.artifact_ref must be a non-empty string.")
        candidate_path = _resolve_local_path(model_ref.artifact_ref, evaluation_context)

    detector = BBoxDetector()
    try:
        detector.load(candidate_path)
    except (IsADirectoryError, PermissionError):
        if candidate_path.is_dir():
            detector.load(candidate_path / "weights.bin")
        else:
            raise
    return detector
```

#### C. End-to-End Failure Matrix (100% Technical Failure Path, Zero Metric Fabrication)

| Failure Scenario | `1.0.1` Behavior | Core `ModelEvaluationCoordinator` Outcome | Business vs Technical Distinction |
| --- | --- | --- | --- |
| Missing/unverifiable model artifact before Tx2 admission | Never invoked (`evaluation.py:560-579` fails first) | `EvaluationRun.status = FAILED`, `Workflow.state = FAILED`, `code = EVALUATION_MODEL_UNAVAILABLE`, zero `EvaluationResult` / `QualityGateResult` / `ReviewTask` | Technical failure (`FAILED`), never `GATE_FAILED` |
| Explicitly supplied blank or wrong-type `model_local_path` (e.g. `""`, `"   "`, `None`, `123`) even when `model_ref.metadata["weights_path"]` is valid, or explicit blank/wrong-type `metadata["weights_path"]` when `model_local_path` is absent (`W1B-DR-03`) | `_load_detector_weights()` checks key presence first and raises `ValueError` **before** any model file read (zero fallback to lower-priority path source) | Same as above: `EvaluationRun.status = FAILED`, `Workflow.state = FAILED`, `code = EVALUATION_EXECUTION_FAILED`, zero `EvaluationResult` / `QualityGateResult` / `ReviewTask` | Technical failure (`FAILED`), never silent fallback to another path |
| Model file deleted/missing between Tx2 admission and `evaluate()` (TOCTOU) or direct plugin call with missing path | Single `read_bytes()` inside `BBoxDetector.load()` raises `FileNotFoundError` | `_execute_and_seal()` (`evaluation.py:886-892`) catches `Exception` -> returns `EvaluationFailureCode.EXECUTION_FAILED` (`required_capability=EVALUATION`) -> Tx3 atomically marks `EvaluationRun.status = FAILED` and `Workflow.state = FAILED` with zero `EvaluationResult` / `QualityGateResult` / `ReviewTask` | Technical failure (`FAILED`), never `GATE_FAILED` or synthetic `PASS` |
| Weights file truncated by 1 byte, invalid `manifest_len`, mismatched `template_blob_len`, trailing bytes, or corrupt template data (`W1B-DR-01`) | `BBoxDetector.load()` raises `ValueError` (never silently sets `template=[]`) | Same as above: `EvaluationRun.status = FAILED`, `Workflow.state = FAILED`, `code = EVALUATION_EXECUTION_FAILED`, zero `EvaluationResult` / `QualityGateResult` / `ReviewTask` | Technical failure (`FAILED`), never degraded `SUCCEEDED` / `GATE_FAILED` |
| Directory passed without `weights.bin` | `detector.load(candidate_path / "weights.bin")` raises `FileNotFoundError` | Same as above (`EVALUATION_EXECUTION_FAILED`) | Technical failure (`FAILED`) |
| Missing `output_target` in `preprocess()` or `train()` (`Q2`) | `_require_local_path(...)` raises `ValueError` (zero `fallback://` fabrication) | Core preprocessing/training coordinator marks technical `FAILED` | Technical failure (`FAILED`) |
| Valid model artifact + low detection accuracy on eval dataset | Returns real `EvaluationOutput(metrics=...)` | `EvaluationRun.status = SUCCEEDED`, `EvaluationResult` persisted, Quality Gate evaluates `QualityGateDecision.FAIL` -> `Workflow.state = GATE_FAILED` | Negative business outcome (`GATE_FAILED`) preserved |

#### D. Behavioral Equivalence (`1.0.0` vs `1.0.1`) and Intra-`1.0.1` Determinism (`W1B-DR-02`)
- **Cross-version equivalence (`1.0.0` vs `1.0.1`):** Because `DetectorWeights.version` changes from `"1.0.0"` to `"1.0.1"`, the serialized JSON manifest inside `weights.bin` intentionally differs in bytes and SHA-256 between `1.0.0` and `1.0.1`. On the same valid dataset and configuration, `1.0.1` MUST produce equivalent bounding-box predictions, identical evaluation metrics (`mean_iou`, `precision`, `recall`, `detection_f1`), and identical Core `QualityGateEvaluator` decisions (`PASS`/`FAIL`) compared to `1.0.0`.
- **Intra-version `1.0.1` determinism:** Repeated runs of `SecondaryDetectionPluginV101` (`preprocess()`, `train()`, `evaluate()`) on the same valid input and config MUST produce **byte-for-byte identical** prepared-data and `weights.bin` payloads and **identical SHA-256 `artifact_hash` values**.

### 6.3 Deterministic `QualityGatePolicy` Selection & Seeding (`src/ai_lifecycle/cli/seed.py`)

- **Version-Aligned Policy Identity on `SecondaryDetectionPluginV101.get_policy()`:**
  - `policy_id = "secondary-detection-default-gate"`
  - `version = "1.0.1"` (bumped from `"1.0.0"` to match the immutable plugin release)
  - `conditions = (mean_iou >= 0.65, detection_f1 >= 0.75)` (unchanged domain thresholds)
  - `combination_rule = CombinationRule.ALL` (unchanged)
- **Constants in `src/ai_lifecycle/cli/seed.py`:**
  - `SECONDARY_DETECTION_V1_0_0_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"` (retained for explicit legacy/coexistence reference)
  - `SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"` (active demo default)
- **Deterministic Registration & Selection Algorithm in `seed_secondary_detection()` (Public Services Only — Zero `.models`/`.repository` Imports):**
  1. Load plugin from `SECONDARY_DETECTION_REF`, verify `isinstance(plug, DomainPlugin)` and `isinstance(plug, QualityGatePolicyProvider)`, and compute `expected_hash = hasher.hash_reference(SECONDARY_DETECTION_REF)`.
  2. **Plugin Registration (`("secondary-bbox-detector", "1.0.1")`):**
     - Query `existing_reg = plugin_queries.find_exact(plug.metadata.plugin_id, plug.metadata.version)`.
     - If `existing_reg is None`: call `plugin_commands.register_plugin(...)` with `artifact_ref=SECONDARY_DETECTION_REF`, `artifact_hash=expected_hash` -> returns `reg` (`ACTIVE`, `VALID`).
     - If `existing_reg is not None`: validate fail-closed without importing `.models`:
       - `existing_reg.status.value == "ACTIVE"` and `existing_reg.validation_status.value == "VALID"` (else raise `ValueError`)
       - `existing_reg.artifact_ref == SECONDARY_DETECTION_REF` and `existing_reg.artifact_hash == expected_hash` (else raise `ValueError`)
       - Use `reg = existing_reg`.
  3. **Quality Gate Policy (`("secondary-detection-default-gate", "1.0.1")`):**
     - Call `policy_spec = plug.get_policy()`.
     - Query `existing_policy = policy_queries.find_exact(policy_spec.policy_id, policy_spec.version)`.
     - If `existing_policy is None`: register via `policy_commands.register_policy(RegisterQualityGatePolicyCommand(policy_key=policy_spec.policy_id, version=policy_spec.version, source_plugin_registration_id=reg.id, conditions=policy_spec.conditions, combination_rule=policy_spec.combination_rule, metadata={"default": True, "plugin_version": plug.metadata.version}), actor)`.
     - If `existing_policy is not None`:
       - Call `policy = policy_queries.require_active_policy(existing_policy.id)` (raises `QualityGatePolicyDisabledError` if an operator explicitly disabled `1.0.1`'s policy — never silently binds a workflow to a disabled policy or falls back to `1.0.0`).
       - Verify provenance & definition consistency: `policy.source_plugin_registration_id == reg.id`, `policy.conditions == policy_spec.conditions`, and `policy.combination_rule == policy_spec.combination_rule` (else raise `ValueError` failing closed on policy drift).
  4. **Workflow Creation:** Create demo `Workflow` pinned to `(plugin_registration_id=reg.id, quality_gate_policy_id=policy.id)`.

- **Behavior Matrix Across Database States:**

| DB Initial State | `1.0.0` Rows & Pinned Workflows | Seeded Plugin (`reg`) | Seeded Policy (`policy`) | Outcome |
| --- | --- | --- | --- | --- |
| **Fresh DB** | None | Registers `("secondary-bbox-detector", "1.0.1")` (`reg_101`) | Registers `("secondary-detection-default-gate", "1.0.1")` (`source=reg_101.id`, `ACTIVE`) | Deterministic `(reg_101, policy_101)` |
| **Existing DB with `1.0.0` (`ACTIVE`)** | `reg_100`, `policy_100`, and all `1.0.0` workflows untouched | Registers new `reg_101` (no conflict on `uq_plugin_registrations_plugin_id_version`) | Registers new `policy_101` (`source=reg_101.id`, `ACTIVE`; no conflict on `uq_quality_gate_policies_policy_key_version`) | Identical to Fresh DB: `(reg_101, policy_101)` |
| **Existing DB with `1.0.0` (`DISABLED`)** | `reg_100` / `policy_100` remain `DISABLED` & historically intact | Registers new `reg_101` (`ACTIVE`) | Registers new `policy_101` (`source=reg_101.id`, `ACTIVE`) | Succeeds cleanly; identical `(reg_101, policy_101)` |
| **Idempotent Re-run (already has `1.0.1` `ACTIVE`)** | Untouched | Reuses verified `ACTIVE` `reg_101` | Reuses verified `ACTIVE` `policy_101` (`source=reg_101.id`) | Idempotent `(reg_101, policy_101)` |
| **Existing `1.0.1` Policy `DISABLED`** | Untouched | Reuses `reg_101` | `require_active_policy()` raises `QualityGatePolicyDisabledError` | Fails closed; zero broken workflow |
| **Existing `1.0.1` Registration `DISABLED` or Hash/Policy Drifted** | Untouched | Raises `ValueError` | Raises `ValueError` | Fails closed; zero silent fallback |

- **CLI Health Check Alignment (`src/ai_lifecycle/cli/main.py`):**
  - Import `PRIMARY_CV_REF` and `SECONDARY_DETECTION_REF` from `ai_lifecycle.cli.seed` inside `handle_verify()` instead of hardcoding `secondary_detection:plugin`, keeping `loader.load` at 2 calls while verifying the exact active demo plugin.

### 6.4 Minimal Documentation Sync (`Q1` — `README.md` & `docs/demo-guide.md`)

- **`README.md` (only `L364-L369` and `L463`):**
  - Update Section 8 item 2 (`L364-L369`) to document `secondary-bbox-detector` `v1.0.1` (`src/ai_lifecycle_plugins/secondary_detection_v1_0_1`, active default entrypoint `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` used by `cli seed-demo` and `cli verify`, default policy `secondary-detection-default-gate` `v1.0.1` with `mean_iou >= 0.65` AND `detection_f1 >= 0.75`), while explicitly documenting that the immutable `v1.0.0` release (`src/ai_lifecycle_plugins/secondary_detection`, entrypoint `python://ai_lifecycle_plugins.secondary_detection:plugin`) remains preserved for historical pinned workflows.
  - Update the repository structure tree (`L463`) to list both `secondary_detection/` (`v1.0.0` immutable historical release) and `secondary_detection_v1_0_1/` (`v1.0.1` active default).
- **`docs/demo-guide.md` (only `L19` and `L206`):**
  - Update Section 1 bullet 2 (`L19`) and Section 4 intro (`L206`) to reference `src/ai_lifecycle_plugins/secondary_detection_v1_0_1` (`v1.0.1`, entrypoint `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin`) as the active `seed-demo` / `verify` default while noting that `v1.0.0` (`python://ai_lifecycle_plugins.secondary_detection:plugin`) remains preserved byte-for-byte for historical pinned workflows.
  - Strictly preserve every [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md) and [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md) safeguard (including 1 `function Wait-DemoResource` definition + 4 calls = 5 occurrences total, isolated compose/port/password setup, `pg_isready` loop, `$corruptCase` check, and Step 4.3's separate `secondary-detection-defense-demo` policy).

---

## 7. Milestones

- [x] **M0 — Initial Design Analysis & ExecPlan Authoring:** Inspected baseline `35292cf` and authored initial `docs/plans/checkpoint-p0-w1b-plg01-detection-101.md`.
- [x] **M0.5 — Design Review r01 Remediation & `Q1`/`Q2` Resolution:** Addressed Design Review `FAIL` findings `W1B-DR-01` (strict weights decoder validation + direct/coordinator truncation tests) and `W1B-DR-02` (revised `AC-W1B-02` separating `1.0.0`-vs-`1.0.1` prediction/metric/gate equivalence from intra-`1.0.1` byte/SHA-256 determinism), locked Maintainer decisions `Q1` (minimal `README.md`/`docs/demo-guide.md` sync) and `Q2` (remove `fallback://` in `preprocess()`/`train()`).
- [x] **M0.6 — Design Re-Review Remediation (`W1B-DR-03`, Current Turn):** Updated `_load_detector_weights()` to enforce strict key-presence precedence (distinguishing absent keys from explicit blank/wrong-type values and forbidding `or` fallthrough), added direct test criteria for `model_local_path=""` with valid `weights_path` in `model_ref.metadata` failing before model read, preserved `Q1`/`Q2` and closed `W1B-DR-01`/`W1B-DR-02`, verified hygiene/links and zero baseline mutations, and stopped for independent design re-review.
- [x] **M1 — Independent Design Re-Review & Maintainer Implementation Grant (BLOCKING GATE):** Independent OpenAI Codex design re-review `PASS` (`01a20bd5-c3bd-7832-8cf1-0bdb802f9d48`, recorded at [2026-11-24-r01.md](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r01.md)); Maintainer accepted design `PASS` and granted narrow Code Freeze Exception for `M2`–`M5` from baseline `35292cf`.
- [x] **M2 — Implement `secondary_detection_v1_0_1` Package (`1.0.1`):** Created the 5 self-contained modules under `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/` (`__init__.py`, `boxes.py`, `detector.py`, `image_io.py`, `plugin.py`) with strict `BBoxDetector.load()` validation (`W1B-DR-01`), key-presence model path precedence (`W1B-DR-03`) + direct EAFP model loading in `evaluate()`, fail-fast `output_target` checks in `preprocess()`/`train()` (`Q2`), and `get_policy()` returning `("secondary-detection-default-gate", "1.0.1")`.
- [x] **M3 — Update CLI Seeding, Health Check & Minimal Docs (`seed.py`, `main.py`, `README.md`, `docs/demo-guide.md`):** Pointed `SECONDARY_DETECTION_REF` to `v1_0_1`, retained `SECONDARY_DETECTION_V1_0_0_REF`, added deterministic fail-closed plugin/policy selection guards in `seed_secondary_detection()`, aligned `cli/main.py` `handle_verify()`, and applied the minimal `Q1` documentation sync.
- [x] **M4 — Offline Unit, Contract, Architecture & Coordinator Tests:** Updated `tests/unit/test_secondary_detection_plugin.py`, created `tests/unit/test_seed_secondary_detection.py`, updated `tests/unit/test_model_evaluation_coordinator.py`, `tests/contract/test_real_domain_plugins_contract.py`, and `tests/unit/test_cli.py`.
- [x] **M5 — Offline Verification & Stop at `READY_FOR_REVIEW`:** Executed the Section 9 offline verification route, recorded observed outputs, immutability evidence, `1.0.1` `artifact_hash`, and 14+1 subject manifest in this ExecPlan, verified governance (`check_agent_state.py`), and stopped for independent implementation review.

---

## 8. Acceptance Criteria / Definition of Done (Offline Qualification)

| Criterion ID | Observable Requirement |
| --- | --- |
| **AC-W1B-01 (Technical Failure Flow, Key-Presence Path Precedence & Strict Weights Decoder — Direct & Coordinator, `W1B-DR-01`, `W1B-DR-03`)** | (1) Calling `SecondaryDetectionPluginV101.evaluate()` or `BBoxDetector.load()` with a missing model file, directory missing `weights.bin`, **1-byte truncated `weights.bin`**, invalid/truncated `manifest_len`, mismatched `template_blob_len`, trailing extra bytes, `tpl_len != template_width * template_height`, or corrupt/non-finite weights raises `FileNotFoundError`/`ValueError` (zero synthetic metrics, zero `fallback=True`, zero silent `template=[]` fallback). (2) Path precedence (`evaluation_context["model_local_path"]` -> `model_ref.metadata["weights_path"]` -> `model_ref.artifact_ref`) consults the next source **only** when the higher-priority key is absent (`W1B-DR-03`): explicitly providing `evaluation_context={"model_local_path": ""}` (or whitespace / `None` / non-`str`) alongside a valid `weights_path` in `model_ref.metadata` — or providing an explicit blank/wrong-type `weights_path` when `model_local_path` is absent — MUST raise `ValueError` **before** `BBoxDetector.load()` reads any model file. (3) Through `ModelEvaluationCoordinator` with real `SecondaryDetectionPluginV101`, **both** post-admission missing model (`FileNotFoundError`) **and** post-admission 1-byte truncated / size-mismatched weights (`ValueError`) are caught in `_execute_and_seal()` and atomically transition `EvaluationRun.status -> FAILED` and `Workflow.state -> FAILED` with `code = EVALUATION_EXECUTION_FAILED`, `stage = "EVALUATION"`, `required_capability = PluginCapability.EVALUATION`, and **zero** persisted `EvaluationResult`, `QualityGateResult`, or `ReviewTask`. |
| **AC-W1B-02 (Fail-Fast `preprocess`/`train`, Cross-Version Equivalence & Intra-`1.0.1` Determinism, `W1B-DR-02` & `Q2`)** | (1) Calling `SecondaryDetectionPluginV101.preprocess()` or `.train()` without `output_target` raises `ValueError` (zero `fallback://` fabrication). (2) On identical valid datasets and configs, `1.0.1` produces equivalent predictions, evaluation metrics (`mean_iou`, `precision`, `recall`, `detection_f1`), and Core `QualityGateEvaluator` decisions (`PASS`/`FAIL`) compared to `1.0.0` (acknowledging that `weights.bin` bytes and `produced_model_artifact.artifact_hash` differ from `1.0.0` solely because the serialized manifest records `version="1.0.1"`). (3) Across repeated `1.0.1` runs on identical valid inputs and configs, `preprocess()` and `train()` produce **byte-for-byte identical** artifacts and **identical SHA-256 `artifact_hash` values**. |
| **AC-W1B-03 (100% Hash Coverage & AST Self-Containment)** | Every `.py` file under `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/` imports ONLY Python 3.12 stdlib, `ai_lifecycle.domain_contract`, and intra-package relative modules (zero imports from `ai_lifecycle_plugins.secondary_detection` or any sibling plugin). `LocalPluginArtifactHasher().hash_reference("python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin")` returns a deterministic `sha256:<64 hex>` hash that changes whenever any `.py` file inside `secondary_detection_v1_0_1/` is modified (verified in a temp copy), and `verify_capability_snapshot()` rejects hash mismatch with `PluginArtifactIntegrityError`. |
| **AC-W1B-04 (`1.0.0` Immutability & Pinned-Workflow Preservation)** | `git diff 35292cf -- src/ai_lifecycle_plugins/secondary_detection/` is empty (`0` bytes changed across all 5 files). `LocalPluginArtifactHasher().hash_reference("python://ai_lifecycle_plugins.secondary_detection:plugin")` equals `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`. Both `("secondary-bbox-detector", "1.0.0")` and `("secondary-bbox-detector", "1.0.1")` pass `verify_capability_snapshot()` simultaneously with distinct hashes and without Core edits. |
| **AC-W1B-05 (Deterministic `QualityGatePolicy` Seeding)** | Offline `seed_secondary_detection()` unit tests prove identical `(reg_101, policy_101)` selection (`policy_key="secondary-detection-default-gate"`, `version="1.0.1"`, `source_plugin_registration_id == reg_101.id`, `status == ACTIVE`) across: (1) fresh DB, (2) existing DB with ACTIVE `1.0.0` + `policy_100` + pinned workflow (all preserved untouched), (3) existing DB with DISABLED `1.0.0` + `policy_100`, and (4) idempotent re-run; and prove fail-closed rejection on (5) DISABLED `policy_101` (`QualityGatePolicyDisabledError`) and (6) drifted/disabled `reg_101` or drifted `policy_101` (`ValueError`). |
| **AC-W1B-06 (Minimal Doc Sync & ADR 0008/0009 Preservation, `Q1`)** | `README.md` (`L364-L369`, `L463`) and `docs/demo-guide.md` (`L19`, `L206`) accurately state `1.0.1` (`python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin`) as the active `seed-demo`/`verify` default while explicitly preserving `1.0.0` (`python://ai_lifecycle_plugins.secondary_detection:plugin`) entrypoint guidance for historical pinned workflows, all relative Markdown links resolve, and `Wait-DemoResource` appears 5 times (1 definition + 4 calls) in `docs/demo-guide.md`. |
| **AC-W1B-07 (Static, Architecture, Contract & Unit Quality)** | `ruff check`, `ruff format --check`, strict `mypy src migrations tests`, `alembic heads` (`d83e5a17c402`), `tests/architecture` (including `test_p0_full_boundaries.py` & `test_import_boundaries.py`), `tests/contract`, and all affected/P0 product unit suites pass offline with `-W error` and zero regressions. |
| **AC-W1B-08 (Hygiene, Preservation & Governance)** | Zero Core/protected file drift, LF-only with zero whitespace findings (`git diff --check`), `scripts/check_agent_state.py --json` returns `PASS` (`0` errors), `.git/index` remains clean (`0` staged), and `SECURITY HOLD = ACTIVE` (zero remotes/push). |

---

## 9. Offline Verification Strategy (Test & Command Route)

All `W1-B` verification executes **100% offline** with `DATABASE_URL` unset, `$env:PYTHONDONTWRITEBYTECODE='1'`, `python -B`, and `pytest -p no:cacheprovider -W error`:

1. **Static Analysis & Schema Head Parity:**
   ```powershell
   $env:PYTHONDONTWRITEBYTECODE='1'
   uv run --no-sync python -B -m ruff check src tests migrations scripts
   uv run --no-sync python -B -m ruff format --check src tests migrations scripts
   uv run --no-sync python -B -m mypy src migrations tests
   uv run --no-sync python -B -m alembic heads
   ```
   - *Expected:* Exit `0` on all 4 commands; `alembic heads` outputs `d83e5a17c402 (head)`.
2. **Architecture & Shared Contract Suites:**
   ```powershell
   uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -q tests/architecture tests/contract
   ```
   - *Expected:* Exit `0`, 0 failures (verifying both `1.0.0` and `1.0.1` against all 5 `DomainPlugin` capabilities and AST module boundaries).
3. **Targeted `W1-B` Unit & Regression Suites + P0 Product Unit Suite:**
   ```powershell
   uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -q `
     tests/unit/test_secondary_detection_plugin.py `
     tests/unit/test_seed_secondary_detection.py `
     tests/unit/test_model_evaluation_coordinator.py `
     tests/unit/test_plugin_artifact_integrity.py `
     tests/unit/test_plugin_snapshot_verification.py `
     tests/unit/test_cli.py
   ```
   - Must explicitly cover:
     - Direct `SecondaryDetectionPluginV101.evaluate()` test with `evaluation_context={"model_local_path": ""}` and a real valid `weights_path` in `model_ref.metadata` (plus wrong-type `model_local_path` such as `None`/`123`, and explicit blank/wrong-type `weights_path` when `model_local_path` is absent), asserting `ValueError` is raised **before** reading/loading any model file (`W1B-DR-03`).
     - Direct `BBoxDetector.load()` and `SecondaryDetectionPluginV101.evaluate()` rejection of 1-byte truncated `weights.bin`, truncated manifest header, mismatched `template_blob_len`, trailing bytes, and invalid `tpl_len` (`W1B-DR-01`).
     - Post-admission `ModelEvaluationCoordinator` technical failure (`EvaluationRunStatus.FAILED` + `WorkflowState.FAILED` + `EVALUATION_EXECUTION_FAILED`, zero `EvaluationResult`/`QualityGateResult`/`ReviewTask`) for both missing file and 1-byte truncated / size-mismatched weights (`W1B-DR-01`).
     - `1.0.0`-vs-`1.0.1` prediction, metric, and Quality Gate decision equivalence on identical valid data, plus intra-`1.0.1` repeated-run byte & SHA-256 determinism (`W1B-DR-02`).
     - Missing `output_target` `ValueError` in `preprocess()` and `train()` (`Q2`).
   - Followed by the full P0 product unit test suite (excluding DB-gated integration/E2E tests and host-dependent Windows GCS deferral tests per [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md)).
4. **Explicit `1.0.0` Immutability, `1.0.1` Hash-Coverage & Doc-Sync Verification:**
   - Assert `git diff 35292cf -- src/ai_lifecycle_plugins/secondary_detection/` is empty.
   - Assert `LocalPluginArtifactHasher().hash_reference("python://ai_lifecycle_plugins.secondary_detection:plugin") == "sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1"`.
   - Record exact deterministic `artifact_hash` of `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` and confirm tamper-sensitivity across all 5 package files.
   - Confirm `README.md` and `docs/demo-guide.md` contain both `1.0.1` default and historical `1.0.0` entrypoint references, valid relative links, and exact `Wait-DemoResource` count (`5` occurrences in `docs/demo-guide.md`).
5. **Byte Hygiene, Protected-File Preservation & Governance:**
   - `git diff --check` on all modified tracked files + LF/whitespace check on new files under `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/` and `tests/unit/test_seed_secondary_detection.py`.
   - Verify preflight vs postflight SHA-256 preservation of all out-of-scope tracked files, `HEAD = 35292cf`, `.git/index` (`0` staged), and empty `git remote -v`.
   - `uv run --no-sync python -B scripts/check_agent_state.py --json` -> `status: PASS`, `0` errors.
6. **Explicitly Skipped Live-DB Coverage:**
   - `tests/integration/test_plugin_registry_service.py`, `tests/integration/test_plugin_resolver.py`, `tests/integration/test_quality_gate_policy_service.py`, `tests/integration/test_evaluation_and_quality_gate.py`, `tests/e2e/test_p0_lifecycle_scenarios.py`, `tests/e2e/test_api_and_cli_e2e.py`, and `alembic current`/`check` are explicitly reported as **`SKIPPED (offline scope; no live DB target authorized)`**. When a dedicated test database (`localhost:55432/ai_lifecycle_m2_test`) is later authorized, live DB verification will additionally exercise `seed-demo --domain secondary-detection` on both an empty DB and a DB pre-populated with `1.0.0` rows.

---

## 10. Migration and Recovery

- **Not applicable (zero schema changes):** `plugin_registrations` already supports multiple versions per `plugin_id` via `UniqueConstraint("plugin_id", "version")`, and `quality_gate_policies` already supports multiple versions per `policy_key` via `UniqueConstraint("policy_key", "version")`. Revision `d83e5a17c402` remains unchanged.
- **Historical Data Preservation:** Existing `1.0.0` registrations, `("secondary-detection-default-gate", "1.0.0")` policies, `EvaluationRun`/`EvaluationResult`/`QualityGateResult` rows, and pinned `Workflow` rows require zero migration and remain 100% intact and resolvable.

---

## 11. Risks and Open Questions

- **Open Questions:** None remaining — `Q1` and `Q2` were resolved by the Maintainer on `2026-11-24` (recorded in Section 12).
- **Risk R1 — Code Duplication Between `1.0.0` and `1.0.1`:** Self-contained sibling packaging intentionally copies `boxes.py`, `detector.py`, `image_io.py` (~38 KB total) into `secondary_detection_v1_0_1/`. *Mitigation:* `1.0.0` is permanently frozen (immutable historical artifact), so there is zero dual-maintenance burden; AST tests enforce zero cross-package imports so `1.0.1`'s integrity hash always covers 100% of its executed code.
- **Risk R2 — Offline Verification Limitation:** Live PostgreSQL persistence tests for `seed_secondary_detection()` against real SQLAlchemy constraints are deferred until explicit DB target authorization is granted; offline unit tests will mirror exact `UniqueConstraint` and `QualityGatePolicyStatus` invariants via public service contracts.
- **Risk R3 — Whole-Repository Whitespace Budget:** As observed in Wave 1, live-repo `scripts/check_git_whitespace.py` exceeds its 256 MiB candidate budget due to pre-existing historical snapshots; future Draft QA and Git recording for `W1-B` will require the same isolated-clone verification evidence or an accepted policy update.

---

## 12. Decisions and Rationale (Decision Log)

| ID | Date | Status | Decision & Rationale |
| --- | --- | --- | --- |
| **W1B-D1** | 2026-11-24 | **ACCEPTED (DESIGN PASS `2026-11-24-r01`) & IMPLEMENTED** | **Self-contained sibling package `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/` (`version="1.0.1"`).** Guarantees 100% `LocalPluginArtifactHasher` coverage of all executed `1.0.1` code with zero Core changes while leaving `src/ai_lifecycle_plugins/secondary_detection/` (`1.0.0`) untouched byte-for-byte (`sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`). |
| **W1B-D2** | 2026-11-24 | **ACCEPTED (DESIGN PASS `2026-11-24-r01`) & IMPLEMENTED** | **Direct EAFP model load + key-presence path precedence + strict weights decoder in `1.0.1`, plus removal of `fallback://` stubs in `preprocess()`/`train()` (`Q2`).** Eliminates TOCTOU check-then-use windows, enforces strict key-presence path precedence (`"model_local_path" in evaluation_context` -> `"weights_path" in model_ref.metadata` -> `model_ref.artifact_ref`) so explicit blank or wrong-type keys raise `ValueError` before any model read instead of falling through via `or` (`W1B-DR-03`), closes silent 1-byte truncation (`template=[]`) by enforcing manifest length, `template_blob_len`, per-class `template_len`, finite float, and exact-consumption checks in `BBoxDetector.load()` (`W1B-DR-01`), routes missing/truncated/corrupt weights to `EVALUATION_MODEL_UNAVAILABLE` / `EVALUATION_EXECUTION_FAILED` with zero fabricated metrics, and defines `1.0.0`-vs-`1.0.1` behavioral equivalence separately from intra-`1.0.1` byte/SHA-256 determinism (`W1B-DR-02`). |
| **W1B-D3** | 2026-11-24 | **ACCEPTED (DESIGN PASS `2026-11-24-r01`) & IMPLEMENTED** | **Version-aligned `QualityGatePolicy` `("secondary-detection-default-gate", "1.0.1")` + fail-closed `ACTIVE`/drift guards in `seed_secondary_detection()`.** Eliminates order-dependent `source_plugin_registration_id` provenance and disabled-`1.0.0`-policy collisions across fresh DBs and existing-`1.0.0` DBs while keeping thresholds (`mean_iou >= 0.65`, `detection_f1 >= 0.75`, `CombinationRule.ALL`) unchanged and obeying CLI's zero-`.models`/`.repository` import boundary via `policy_queries.require_active_policy()`. |
| **W1B-D4** | 2026-11-24 | **ACCEPTED (DESIGN PASS `2026-11-24-r01`) & IMPLEMENTED** | **Align `cli/main.py` `handle_verify()` with `PRIMARY_CV_REF` and `SECONDARY_DETECTION_REF` from `cli/seed.py`.** Ensures `python -m ai_lifecycle.cli verify` checks the exact active demo plugin without changing the 2-call loader interface tested in `test_cli.py`. |
| **W1B-D5** | 2026-11-24 | **ACCEPTED (`Q1` + DESIGN PASS `2026-11-24-r01`) & IMPLEMENTED** | **Include minimal documentation sync (`README.md` `L364-L369`, `L463`; `docs/demo-guide.md` `L19`, `L206`) inside `W1-B`.** Synchronizes `seed-demo` and `verify` default references to `1.0.1` while explicitly retaining `1.0.0` entrypoint documentation for historical pinned workflows and preserving all ADR 0008/0009 safeguards. |

---

## 13. Progress & Surprises / Discoveries

### Progress
- `2026-11-24` — Completed read-only inspection of baseline `35292cf` and authored initial design ExecPlan (`docs/plans/checkpoint-p0-w1b-plg01-detection-101.md`).
- `2026-11-24` — Received Design Review `FAIL` (`W1B-DR-01`, `W1B-DR-02`) and Maintainer decisions locking `Q1` and `Q2`; revised ExecPlan to address both findings and decisions.
- `2026-11-24` — Received Design Re-Review finding `W1B-DR-03`; updated `_load_detector_weights()`, Failure Matrix, `AC-W1B-01`, and Section 9 criteria. Independent OpenAI Codex design re-review (`01a20bd5-c3bd-7832-8cf1-0bdb802f9d48`) returned **`PASS`** (recorded at [2026-11-24-r01.md](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r01.md) with durable snapshot).
- `2026-11-24` — Maintainer accepted design review `PASS` and granted narrow Code Freeze Exception for `M2`–`M5` from baseline `35292cf`. Implemented self-contained `secondary_detection_v1_0_1` (`M2`), deterministic `cli/seed.py` & `cli/main.py` alignment plus minimal `Q1` `README.md`/`docs/demo-guide.md` sync (`M3`), offline unit/contract/coordinator tests (`M4`), and executed full offline verification (`M5`).
- `2026-11-24` — Independent OpenAI Codex implementation review (`01a20c3d-3a6b-7611-b1c7-7d9503642002`) returned **`FAIL`** with `2` `BLOCKING` findings (`W1B-IR-01`, `W1B-IR-02`), recorded at [2026-11-24-r02.md](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r02.md) with durable snapshot `2026-11-24-r02.json`. Under explicit Maintainer remediation grant, fixed `W1B-IR-01` (`detector.py`), `W1B-IR-02` (`seed.py`), and added regression tests in `test_secondary_detection_plugin.py`, `test_model_evaluation_coordinator.py`, and `test_seed_secondary_detection.py`, then re-verified offline and stopped at `READY_FOR_RE_REVIEW`.

### Surprises & Discoveries
1. **Recursive directory hashing in `LocalPluginArtifactHasher`:** `compute_path_sha256()` uses `root.rglob("*")` on `spec.submodule_search_locations[0]` (`artifact_integrity.py:21-32`). Placing `1.0.1` inside `secondary_detection/` would break `1.0.0`'s hash, while a thin sibling subclass importing `secondary_detection` would omit ~95% of executed code from `1.0.1`'s hash. A self-contained sibling package cleanly resolves both without touching Core.
2. **Silent truncation fallback in `1.0.0` `BBoxDetector.load()` (`detector.py:471-492`, surfaced by `W1B-DR-01`):** `if len(tpl_bytes) == tpl_len * 4: ... else: template = []` silently degraded a 1-byte truncated weights file instead of failing, and neither `manifest_len` bounds nor `template_blob_len` nor trailing bytes were validated. Fixed in `1.0.1`'s strict decoder specification (Section 6.2A).
3. **Version bump shifts `weights.bin` bytes/SHA-256 (`W1B-DR-02`):** Because `DetectorWeights.version = "1.0.1"` is serialized into the JSON manifest inside `weights.bin`, cross-version comparison (`1.0.0` vs `1.0.1`) checks prediction/metric/Quality Gate equivalence rather than raw `weights.bin` byte equality, while byte/SHA-256 determinism is verified across repeated `1.0.1` runs on identical inputs.
4. **`WorkflowCommandService.create_workflow()` defers `ACTIVE` policy enforcement until workflow start (`workflow/service.py:159`):** Therefore `seed_secondary_detection()` must explicitly call `policy_queries.require_active_policy(existing_policy.id)` when reusing an existing policy while obeying the AST boundary forbidding `.models` imports in `src/ai_lifecycle/cli/`.
5. **Directory-path edge case on Windows:** Calling `Path.read_bytes()` on a directory raises `PermissionError` on Windows (vs `IsADirectoryError` on POSIX). Handling `except (IsADirectoryError, PermissionError): if candidate_path.is_dir(): detector.load(candidate_path / "weights.bin") else: raise` preserves single-syscall EAFP for missing files while cleanly supporting legacy directory paths across both OSes.
6. **Falsiness fallthrough in path resolution (`W1B-DR-03`):** Using `.get("model_local_path") or metadata.get("weights_path")` silently ignored explicit `model_local_path=""` (or `None`/`0`) and fell back to `model_ref.metadata["weights_path"]`. Switching to explicit key-presence checks (`"model_local_path" in evaluation_context` -> `"weights_path" in model_ref.metadata` -> `model_ref.artifact_ref`) ensures an explicit blank or wrong-type key fails fast with `ValueError` before any model read.

---

## 14. Verification Results

### `2026-11-24-r02` Review Remediation Closure Matrix

| Finding ID | Remediation Code Change | Regression Tests Verified (`PASS`) |
| --- | --- | --- |
| **`W1B-IR-01` (`BLOCKING`)** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py`: `BBoxDetector.load()` rejects `sample_count > 0 and tpl_len == 0` with `ValueError` while preserving valid `sample_count == 0` empty-template classes. | `test_v101_weights_decoder_rejects_truncation_and_corruption` (`sample_count_nonzero_empty_template` direct `load()` + `evaluate()`), `test_v101_weights_decoder_allows_zero_sample_empty_template`, `test_w1b_secondary_detection_101_corrupt_weights_fail_technically[non_zero_sample_empty_template]` |
| **`W1B-IR-02` (`BLOCKING`)** | `src/ai_lifecycle/cli/seed.py`: `seed_secondary_detection()` loads plugin and validates existing `1.0.1` registration + `QualityGatePolicy` (`require_active_policy`, provenance, conditions, rule) BEFORE writing any DB row or disk file, and writes `1.0.1` datasets to isolated `store.root / "datasets" / "secondary_detection_v1_0_1"`. | `test_seed_secondary_detection_rejected_writes_zero_dataset_files` (rejected seed writes zero files/dirs), `test_seed_secondary_detection_preserves_legacy_100_dataset_bytes` (successful `1.0.1` seed keeps historical `1.0.0` dataset bytes untouched) |

### Post-Remediation Offline Verification (`DATABASE_URL` unset, `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider -W error`)

| Check | Result | Observed Evidence |
| --- | :---: | --- |
| `ruff check src tests migrations scripts` | **PASS** | `EXIT=0` (`All checks passed!`) |
| `ruff format --check src tests migrations scripts` | **PASS** | `EXIT=0` (`224 files already formatted`) |
| `mypy src migrations tests` | **PASS** | `EXIT=0` (`Success: no issues found in 213 source files`) |
| `alembic heads` | **PASS** | `EXIT=0` (`d83e5a17c402 (head)`) |
| `tests/architecture tests/contract` | **PASS** | `EXIT=0` (`46 passed in 8.90s`) |
| Targeted W1-B offline unit suite (6 files) | **PASS** | `EXIT=0` (`76 passed in 7.68s`) |
| Full P0 product unit suite (30 files) | **PASS** | `EXIT=0` (`730 passed, 1 skipped in 20.87s`; pre-existing symlink privilege skip at `test_local_artifact_store.py:282`) |
| `1.0.0` immutability (`git diff 35292cf -- src/ai_lifecycle_plugins/secondary_detection/`) | **PASS** | Empty diff; exact `artifact_hash = sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1` |
| `1.0.1` artifact hash & 5-file tamper check | **PASS** | `artifact_hash = sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`; modifying any of the 5 `.py` files changes the directory hash |
| Byte hygiene & preserved files (`git diff --check`) | **PASS** | All 14 implementation/test/doc files LF-only (`crlf=0`) with trailing LF; `git diff --check` exits `0`; `HEAD = 35292cf`, `0` staged (`.git/index` SHA-256 `84c860b7...`), `git remote -v` empty; `2026-11-24-r01.md`/`.json`, `2026-11-24-r02.md`/`.json`, `docs/current.md`, `cli/main.py`, `README.md`, `docs/demo-guide.md`, other 4 `1.0.1` files, and all 5 `1.0.0` files unchanged |
| `tests/integration/*`, `tests/e2e/*`, `alembic current`/`check` | **SKIPPED** | Offline scope; no live PostgreSQL target authorized |

### Remediated Implementation Subject Manifest (14 Code/Doc/Test Files + ExecPlan)

| Path | Bytes | SHA-256 (Observed) |
| --- | ---: | --- |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/__init__.py` | 349 | `aa71b5072de9ed4025817c34d27ef6f58689b3586b0755b67a026ac5f9656095` |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/boxes.py` | 6,741 | `52fd1d2925e0bd658b1762b072cc4ab1b7569684790e40355963f563b4b3b003` |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py` | 25,658 | `eca69225cd28fc60450bd1ff0939d658e7ca7dd8d71f3d794ddaf9b64b765f80` |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/image_io.py` | 10,130 | `5c2f8e30e98ffd1813c9f75e0cbe4077344b94867e8cc2f2555e62efba7e37fd` |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/plugin.py` | 25,338 | `eca2222067eb4c39887b943793901963f7c0a5bfb5a4c8c70327fd7570f6b367` |
| `src/ai_lifecycle/cli/seed.py` | 15,835 | `102de7e5584f6e853328b95f3b006f69df76039f4367ba124ff8be491ddf7646` |
| `src/ai_lifecycle/cli/main.py` | 11,657 | `f791cbf3f2ab6b8d89ec7e458a952ca8e2e869fb1106ebec92c2df9eaed2ae32` |
| `README.md` | 30,407 | `469c93999d70d6c114189cfd6a383b1fc56a7eb1c078819a69365f97059f0d95` |
| `docs/demo-guide.md` | 39,743 | `c60030ecfe449ba5d9dddeb4dafa6c5ac8eb012ccf8ee128f583e6a2d973a876` |
| `tests/unit/test_secondary_detection_plugin.py` | 42,885 | `2650aef851de879d798f3812361320c021bc8cac1abbb4995690fe643ef18fdf` |
| `tests/unit/test_seed_secondary_detection.py` | 22,199 | `3d3931c33fec5c6f57735c20a7ef8694379ebe0464309daa9d2526f56729797f` |
| `tests/unit/test_model_evaluation_coordinator.py` | 73,015 | `772d2a0e098b8fada9daec956519d1d4b9ce579ea1b7567404b1a2cfa485a47a` |
| `tests/contract/test_real_domain_plugins_contract.py` | 12,087 | `a43f7b5714ae091b9e39498ea223b75f5e7bb5da4149b178fe15d31691951cbc` |
| `tests/unit/test_cli.py` | 9,437 | `7d8beb01bbd7205638520ef08a37c3904a5de118c17134251df4c3aa13a1b5b8` |
| `docs/plans/checkpoint-p0-w1b-plg01-detection-101.md` | (this file; verified post-edit via `check_agent_state.py`) | — |

---

## 15. Review and Approval Status

- **Design Review History:**
  - **Design Review r01 (`FAIL`):** `W1B-DR-01`, `W1B-DR-02` remediated; `Q1` and `Q2` locked by Maintainer.
  - **Design Re-Review (`PASS`, [2026-11-24-r01.md](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r01.md)):** Independent OpenAI Codex review (`01a20bd5-c3bd-7832-8cf1-0bdb802f9d48`) confirmed `W1B-DR-01`, `W1B-DR-02`, and `W1B-DR-03` closed and `Q1`/`Q2` preserved; durable snapshot captured at `2026-11-24-r01.json`.
- **Implementation Review History:**
  - **Implementation Review r02 (`FAIL`, [2026-11-24-r02.md](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r02.md)):** Independent OpenAI Codex review (`01a20c3d-3a6b-7611-b1c7-7d9503642002`, durable snapshot `2026-11-24-r02.json`) raised `2` `BLOCKING` findings (`W1B-IR-01`, `W1B-IR-02`); both are now remediated and regression-tested offline.
- **Current Gate:** **`READY_FOR_RE_REVIEW`** — remediation of `W1B-IR-01` and `W1B-IR-02` and offline re-verification complete; awaiting **independent implementation re-review** (separate gates for Review Recording, Human Acceptance, and local Git Recording; `SECURITY HOLD = ACTIVE`).

---

## 16. Outcomes, Retrospective & Next Action

- **Achieved Outcome (`r02` Remediation):** Closed `W1B-IR-01` (`detector.py` rejecting `sample_count > 0` with empty template while allowing valid `sample_count == 0` templates, updating `1.0.1` `artifact_hash` to `sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`) and `W1B-IR-02` (`seed.py` validating `1.0.1` registration & `QualityGatePolicy` before writing any DB/disk state and isolating `1.0.1` datasets under `datasets/secondary_detection_v1_0_1` to keep `1.0.0` dataset bytes intact), with all offline static, architecture, contract, targeted (`76 passed`), and P0 product unit checks (`730 passed, 1 skipped`) green while preserving `1.0.0` (`sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`), `r01`/`r02` records/snapshots, Core modules, PostgreSQL safety, and clean Git index (`HEAD = 35292cf`).
- **Exact Resumption Point:** Conduct **independent implementation re-review** of `W1-B` from `READY_FOR_RE_REVIEW` against [2026-11-24-r02.md](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r02.md) findings `W1B-IR-01` and `W1B-IR-02`. Do not self-approve or stage/commit without separate review recording and Maintainer authorization.
