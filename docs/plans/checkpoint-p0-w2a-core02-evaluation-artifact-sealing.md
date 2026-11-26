# Checkpoint ExecPlan — P0 Post-Freeze Remediation W2-A (`CORE-02`): Evaluation Staging Confinement, Single-Pass Batch Sealing & Canonical Evaluation Artifact Provenance

- **Checkpoint Identifier:** `checkpoint-p0-w2a-core02-evaluation-artifact-sealing`
- **Baseline Commit:** `2e17b02e195729d3ff23b7c624d6584c0ffa5691` (`2e17b02` on `main`, sole parent `35292cfe1f767bd6219e8a5613d60deedad7d9d3`)
- **Predecessor Design Reviews:**
  - [2026-11-24-r01.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.md) (`FAIL` — `W2A-DR-01`, `W2A-DR-02`, `W2A-DR-03`, `W2A-DR-04`; durable snapshot [2026-11-24-r01.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.json) preserved byte-for-byte)
  - [2026-11-24-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.md) (`FAIL` — `W2A-DR-01` `CLOSED`, `W2A-DR-02` clarified with `W2A-D5` `PENDING`, `W2A-DR-03` & `W2A-DR-04` open, `W2A-DR-05` new; durable snapshot [2026-11-24-r02.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.json) preserved byte-for-byte)
  - [2026-11-24-r03.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.md) (`FAIL` — `W2A-DR-03` & `W2A-DR-05` `CLOSED`, `W2A-DR-01` remains `CLOSED`, `W2A-DR-02` clarified with `W2A-D5` `PENDING`, `W2A-DR-04` remains open, `W2A-DR-06` new; durable snapshot [2026-11-24-r03.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.json) preserved byte-for-byte)
  - [2026-11-25-r01.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.md) (`r04`, `FAIL` — `W2A-DR-04` `CLOSED`, `W2A-DR-06` sole remaining blocker, `W2A-D5` `PENDING`; durable snapshot [2026-11-25-r01.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.json) preserved byte-for-byte)
  - [2026-11-25-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md) (`r05`, **`PASS`** — `W2A-DR-06` **`CLOSED`**, `0` blocking findings, `0` new findings; durable snapshot [2026-11-25-r02.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.json) preserved byte-for-byte)
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`), [ADR 0005](../adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03`), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), and [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md)
- **Active Scope (This Turn):** **IMPLEMENTED, REMEDIATED (`r01` AUDIT `W2A-QA-01`..`W2A-QA-05`), & VERIFIED OFFLINE (`M2`–`M4`) UNDER EXPLICIT MAINTAINER CODE FREEZE EXCEPTION (`2026-11-26`)** — `r05` `PASS`, `W2A-D5` **`ACCEPTED BY MAINTAINER`**, `M2`–`M4` implemented, remediated for all 5 `r01` audit findings, and verified offline (`DATABASE_URL` unset; `uv run --no-sync python -B -m mypy` **`PASS`** across `213` source files, exit `0`; only direct `.venv\Scripts\mypy.exe` trampoline remains blocked by Windows Smart App Control `os error 4551`), stopped at **`READY_FOR_REVIEW`** (`SECURITY HOLD = ACTIVE`)
- **Status:** **`READY_FOR_REVIEW`** (Design review `r05` **`PASS`**; `W2A-DR-01`, `W2A-DR-03`, `W2A-DR-04`, `W2A-DR-05`, `W2A-DR-06` all **`CLOSED`**; `W2A-D5` **`ACCEPTED BY MAINTAINER` (`2026-11-26`)** with P0 host qualification `VERIFY_W2A_D5_SUCCESS=True` and explicit P0 in-process plugin caveat; Code Freeze Exception granted for `M2`–`M4`; `M2`–`M4` implemented, remediated per `r01` audit, and verified offline including strict `mypy` **`PASS`**; awaiting independent post-implementation re-review `r02` and formal review recording; zero PostgreSQL connections; `.git/index` clean with `0` staged; `SECURITY HOLD = ACTIVE`)

---

## Design Review `r01`–`r05` Finding Remediation Tracker

*(All technical design findings `W2A-DR-01`, `W2A-DR-03`, `W2A-DR-04`, `W2A-DR-05`, `W2A-DR-06` are confirmed `CLOSED` through independent design re-review `r05` (`2026-11-25-r02.md`, `PASS`); `W2A-D5` was accepted by the Maintainer on `2026-11-26` after live P0 host qualification.)*

| Finding ID | Origin & Severity | Current Status | Summary of Design Resolution | Updated Sections |
| --- | :---: | :---: | --- | --- |
| **`W2A-DR-01`** | `r01` (`BLOCKING`) | **`CLOSED` (`r02`)** | Phase 2 records destination ownership (`published_entries.append(entry)`) immediately after `os.rename` (Windows) or `os.link` (POSIX) succeeds, strictly *before* `os.unlink`, `_sync_directory_required`, or readback verification, and separates Phase 0/1 whole-batch verification from Phase 2 bounded rollback. | §6.4, §8.1 (`AC-W2A-04`), §9.1, §11, §12 (`W2A-D3`) |
| **`W2A-DR-02`** | `r01` (`BLOCKING`) | **Clarified; `W2A-D5` `ACCEPTED BY MAINTAINER` (`2026-11-26`)** | Removed overstated "zero TOCTOU" claims, added pre-write + post-write confinement checks, documented POSIX `O_NOFOLLOW` vs Windows Python 3.12 (`getattr(os, "O_NOFOLLOW", 0) == 0`), completed live P0 host qualification (`C:\Program Files\Python312`, `DESKTOP-KA3IVC3\AILifecycleCore`, protected `C:\ProgramData\ai-lifecycle-framework`, `AuthzAccessCheck` + 2-account disposable probe `VERIFY_W2A_D5_SUCCESS=True`), and recorded explicit Maintainer acceptance of **`W2A-D5`** while keeping the architectural limit explicit that P0 plugins run **in-process** with Core ([implementation-plan.md](../implementation-plan.md#L437)). | DoR, §6.1, §8.1 (`AC-W2A-01`, `AC-W2A-03`), §11, §12 (`W2A-D5`) |
| **`W2A-DR-03`** | `r01`/`r02` (`BLOCKING`) | **`CLOSED` (`r03`)** | Enforced strict staging-only ingestion (`staging.staging_prefix + "/<leaf>"`) and unconditional rejection of direct `local://evaluations/...` references (`ArtifactReferenceError` -> `ARTIFACT_INVALID`), removing RAM ledger and silent re-sealing completely. | DoR, §1, §4.2, §6.3, §6.4, §8.1 (`AC-W2A-05`), §9.1, §12 (`W2A-D4`) |
| **`W2A-DR-04`** | `r01`–`r03` (`BLOCKING`) | **`CLOSED` (`r04` / `2026-11-25-r01`)** | Replaced `Path.is_symlink()`/`Path.is_junction()` calls with direct `os.lstat()` classification (`_require_not_link_or_junction`), explicit `allow_missing` contract per path type, strict POSIX `_sync_directory_required()`, and isolated private W2-A helpers preserving all non-W2-A callers. | DoR, §4.2, §6.1, §6.4, §6.6, §8.1 (`AC-W2A-01`, `AC-W2A-04`), §9.1, §11, §12 (`W2A-D6`) |
| **`W2A-DR-05`** | `r02` new (`BLOCKING`) | **`CLOSED` (`r03`)** | Separated strictly read-only existing-root verification (`_verify_existing_root()` & `_resolve_existing_confined_path()`, never calling `mkdir`) in Phase 0 from write-path root preparation (`_prepare_evaluation_root()`). | DoR, §4.2, §6.1, §6.4, §6.6, §8.1 (`AC-W2A-05`), §9.1, §12 (`W2A-D6`) |
| **`W2A-DR-06`** | `r03`/`r04` (`BLOCKING`) | **`CLOSED` (`r05` / `2026-11-25-r02`)** | Initialized `seal_fd: int | None = None` and all rollback-read state (`eval_root`, `owned_pub_dirs`, `owned_seal_files`, `prepared_seals`, `published_entries`, `published_descriptors`) strictly BEFORE `try:`, removed unowned `run_eval_dir` deletion completely, and added first-item pre-seal directory-sync failure and `O_EXCL` seal-collision preservation tests. | DoR, §4.2, §6.4, §6.6, §8.1 (`AC-W2A-04`), §9.1, §11, §12 (`W2A-D3`) |

---

## Definition of Ready Resolution (8 Elements per `docs/agent/task_execution_contract.md`)

| # | Element | Resolved Authoritative Evidence |
| --- | --- | --- |
| 1 | **Objective / expected outcome** | Close `CORE-02` in Core evaluation artifact handling: (a) confine evaluation staging allocation inside `LocalArtifactStore.root` with strict pre-write and post-write direct `os.lstat()` confinement checks (`_require_not_link_or_junction`), immediate candidate-dir ownership tracking, and mandatory directory sync under explicit platform trust assumptions (`W2A-D5`); (b) eliminate unconditional `fake://` acceptance in `ModelEvaluationCoordinator._execute_and_seal()`; (c) enforce strict **staging-only ingestion** (`staging.staging_prefix + "/<leaf>"`) and **reject all direct `local://evaluations/...` references** (`LDM-18`) so 100% of persisted evaluation artifacts pass through Core's exclusive `0o700` `.seal.<hex>.bin` single-pass hashing pipeline with canonical `sha256:<64-hex>`; (d) verify staging & missing `ARTIFACT_ROOT` strictly read-only in Phase 0 without calling `mkdir`; (e) classify symlinks/junctions directly from `os.lstat()` with explicit `FileNotFoundError` contract while keeping non-W2-A callers unchanged; and (f) initialize all rollback state (`seal_fd`, `eval_root`, ownership lists) before `try:`, track immediate ownership of `<publication_id>` dirs (`owned_pub_dirs`), `.seal` files (`owned_seal_files`), and Phase 2 destinations (`published_entries`), and clean up **strictly only** batch-owned resources without ever removing `run_eval_dir` (`W2A-DR-06`). |
| 2 | **Authoritative requirements** | [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Workflow State Model](../workflow-state-model.md) (evaluation technical failure `FAILED` vs negative business outcome `GATE_FAILED`), [Lifecycle Data Model](../lifecycle-data-model.md) (including `LDM-18`: *EvaluationResult Is Immutable Evidence*), [Implementation Plan §16](../implementation-plan.md#L437) (in-process P0 plugins), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`LocalArtifactStore` Q1/D1 sealing & confinement), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md) (P0 Code Freeze), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [Design Review r01](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.md), [Design Review r02](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.md), [Design Review r03](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.md), [Design Review r04](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.md), [Design Review r05](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md), and [PLANS.md](../../.agent/PLANS.md). |
| 3 | **Change boundary and exclusions** | **Authorized `M2`–`M4` implementation & `r01` audit remediation scope (under `2026-11-26` Maintainer Code Freeze Exception):** `src/ai_lifecycle/infrastructure/local_artifact_store.py`, `src/ai_lifecycle/infrastructure/__init__.py`, `src/ai_lifecycle/workflow/evaluation.py`, `tests/unit/test_local_artifact_store.py`, `tests/unit/test_model_evaluation_coordinator.py`, narrow lock-free spy alignment in `tests/integration/test_evaluation_and_quality_gate.py`, this ExecPlan (`docs/plans/checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md`), plus the top W2-A working-tree handoff section of `docs/current.md` (`L1-71` per `AGENTS.md` State Handoff Policy; historical content below preserved verbatim and excluded from any future code commit per Wave 1 / W1-B convention). **Strict exclusions:** zero edits to immutable `r01`–`r05` (`2026-11-24-r01..r03` & `2026-11-25-r01..r02`) records or snapshots, legacy non-W2-A store callers (`put`/`get`/`exists`/`verify`/`_ensure_safe_root`/`_resolve_confined_path`/`_is_link_or_junction`/`_sync_directory`/`_stream_file`/`_verify_published_file`), `src/ai_lifecycle/infrastructure/artifact_store.py`, `training.py`, `preprocessing.py`, `evaluation/` models/contracts/services, all plugin packages (`primary_cv`, `secondary_detection`, `secondary_detection_v1_0_1`, `fake_demo`, `preprocessing_demo`), `migrations/`, `docs/technical-report.md`, the `12` non-handoff pre-existing dirty tracked worktree files, historical lines of `docs/current.md`, zero DB connections in offline lane, zero Git/publication actions. |
| 4 | **Behavioral invariants / functional requirements** | (1) `LocalArtifactStore.allocate_evaluation_staging()` enforces exact `UUID` types, runs direct-`os.lstat` `_require_not_link_or_junction` + `is_relative_to(resolved_root)` **before and after** every directory creation, creates `<candidate_id>` exclusively with `0o700`, tracks `created_candidate = True` immediately upon `os.mkdir` before `_sync_directory_required()`, cleans up `candidate_path` if post-`mkdir` sync/check fails, and preserves `evaluation_context["staging_prefix"]` and `["staging_dir"]` under documented platform assumption `W2A-D5`. (2) `fake://`, direct `local://evaluations/...`, foreign `local://...`, and all non-staging schemes are unconditionally rejected in Phase 0 with `ArtifactReferenceError` -> `EvaluationFailureCode.ARTIFACT_INVALID`. (3) Phase 0 uses strictly read-only `_verify_existing_root()` and `_resolve_existing_confined_path()` (zero `mkdir`). (4) Phase 1 initializes `seal_fd = None` and all rollback state before `try:`, tracks `owned_pub_dirs` immediately after `os.mkdir(pub_dir, 0o700)` and `owned_seal_files` immediately after `os.open(..., O_CREAT \| O_EXCL)` succeeds, verifies claimed `expected_hash` on exact sealed bytes before entering Phase 2; Phase 2 tracks `published_entries` immediately after `os.rename`/`os.link` before `os.unlink`/`_sync_directory_required`/readback. Rollback cleans **strictly only** recorded batch-owned resources (never removing pre-existing `run_eval_dir` or colliding files) while preserving the original exception. (5) W2-A private helpers classify links/junctions solely from `os.lstat()` with explicit `allow_missing` rules while legacy non-W2-A methods remain untouched. (6) `LocalArtifactStore.put()` signature and `ArtifactStore` Protocol remain unchanged; zero DB sessions/locks are held during staging, plugin execution, or batch publication. |
| 5 | **Preconditions, dependencies and authorization boundary** | Baseline `2e17b02` and immutable `r01`–`r05` review/snapshot pairs are verified. Pre-implementation gates are **COMPLETE**: (a) independent read-only design re-review `r05` (`2026-11-25-r02.md`) returned **`PASS`** (`W2A-DR-06` `CLOSED`), (b) Maintainer accepted **`W2A-D5`** (`2026-11-26`, preserving the P0 in-process plugin caveat), and (c) Maintainer granted a bounded **Code Freeze Exception** for `M2`–`M4` offline implementation, `r01` audit remediation, and offline verification. Current stop is **`READY_FOR_REVIEW`**; further code edits beyond this remediation pass, Human Acceptance, DB testing, and Git recording require separate authorization (`SECURITY HOLD = ACTIVE`). |
| 6 | **Acceptance criteria** | All 8 offline acceptance criteria (`AC-W2A-01` through `AC-W2A-08`, updated for `W2A-DR-06` and `r01` audit remediation) pass with zero PostgreSQL connections, plus explicit PostgreSQL follow-up criteria (`PG-W2A-01` through `PG-W2A-03`) documented for any separately authorized live-DB qualification run. |
| 7 | **Verification route** | Offline, database-free route (`DATABASE_URL` unset, `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider -W error`): Ruff lint & format, strict `mypy` (`uv run --no-sync python -B -m mypy`), `alembic heads`, `tests/architecture`, `tests/contract`, targeted + full P0 product unit tests (including `W2A-DR-01`–`W2A-DR-06` and `W2A-QA-01`–`W2A-QA-05` regression tests), preservation hash checks, `git diff --check`, and `scripts/check_agent_state.py --json`. Live PostgreSQL suites remain `SKIPPED` until explicit DB target permission is granted. |
| 8 | **Review / completion requirements** | Two distinct independent gates: (1) **Independent Design Re-Review (`r05` — COMPLETE / `PASS`)** confirming `W2A-DR-06` `CLOSED`, plus Maintainer acceptance of `W2A-D5` (`2026-11-26`) and bounded Code Freeze Exception (`2026-11-26`); (2) **Post-Implementation Independent Review (`READY_FOR_REVIEW`, current stop)** verifying `M2`–`M4` implementation + `r01` audit remediation (`W2A-QA-01`..`W2A-QA-05`), followed by separate review recording, separate Human Acceptance, and separate local Git recording (`SECURITY HOLD = ACTIVE`). |

---

## 1. Objective and Motivation

Four concrete integrity and confinement defects remain open in `ModelEvaluationCoordinator` (`src/ai_lifecycle/workflow/evaluation.py`) at baseline `2e17b02` (`CORE-02`):

1. **Unconfined staging directory allocation (`evaluation.py:233-248`):** `_allocate_evaluation_staging()` constructs `base / "staging" / str(workflow_id) / str(evaluation_run_id) / str(candidate_id)` directly and calls `staging_dir.mkdir(parents=True, exist_ok=False)` without routing through `LocalArtifactStore` confinement. It does not walk ancestor segments for symlinks or Windows junctions via strict `os.lstat()` checks, does not enforce `is_relative_to(resolved_root)` before and after creation, does not validate `uuid.UUID` types strictly, does not enforce `0o700` exclusive leaf creation, and does not translate `OSError`/`PermissionError` via strict non-swallowing confinement/sync helpers.
2. **Unconditional production acceptance of `fake://` evaluation artifacts (`evaluation.py:972-979`):** `_execute_and_seal()` accepts any `ref.startswith("fake://") and len(ref) > len("fake://")` verbatim, including with `artifact_hash=None`, allowing a plugin in production to record unverifiable synthetic artifact references on a `SUCCEEDED` `EvaluationRun`.
3. **Publish-before-hash-verify and partial-batch orphan publication (`evaluation.py:907-950`):**
   - For `staging_prefix + "/"` items, `_execute_and_seal()` calls `self._artifact_store.put(staged_path, logical_key, ...)` **before** checking `if item.artifact_hash is not None and sealed.artifact_hash != item.artifact_hash:`. If the claimed hash mismatches, the corrupt artifact has already been published permanently under `evaluations/<workflow_id>/<evaluation_run_id>/<pub_id>/<leaf>`.
   - Reading a staged file once to pre-hash and a second time to publish would create an application-level check-then-use gap where bytes could change between verification and publication; single-pass sealing hashes the exact byte stream written into `.seal.<hex>.bin` before publishing it.
   - Across a multi-artifact batch `(item_1, item_2, ...)`, publishing `item_1` immediately inside the loop leaves `item_1` permanently orphaned under `evaluations/...` if `item_2` fails validation, hashing, confinement, or I/O.
4. **Weak `local://evaluations/...` provenance bypass and missing canonical SHA-256 (`evaluation.py:951-971`):**
   - Ownership is checked only via string prefix (`ref.startswith(expected_eval_prefix)`) followed by three separate store calls (`exists()`, `verify()`, `get()`), without proving the file passed through Core's evaluation staging and sealing pipeline (`LDM-18`).
   - When `item.artifact_hash is None`, `_execute_and_seal()` persists `artifact_hash=None` instead of recording the canonical `sha256:<64-hex>` digest of a store-sealed artifact.
   - Baseline `2e17b02` confirms zero callers/plugins/tests emit pre-existing `local://evaluations/...` references, allowing Core to require strict staging-only ingestion and reject direct `local://evaluations/...` references unconditionally.

`W2-A` closes all four defects cleanly inside dedicated W2-A helpers in `LocalArtifactStore` + `ModelEvaluationCoordinator` without altering non-W2-A callers, database schema, plugin hashes, or the conceptual `ArtifactStore` Protocol.

---

## 2. Baseline and Initial State

- **Git Branch & `HEAD`:** `main` at `2e17b02e195729d3ff23b7c624d6584c0ffa5691` (`feat(p0): record accepted W1-B PLG-01 secondary detection 1.0.1`, sole parent `35292cfe1f767bd6219e8a5613d60deedad7d9d3`).
- **Git Index (`.git/index`):** Clean (`0` staged paths; raw SHA-256 `f429492b64deccfd4a4e63f3e4349328873e5839779485caad0ecc56bd2e7bb4`).
- **Remotes:** Empty (`git remote -v` returns empty output; `SECURITY HOLD = ACTIVE`).
- **Baseline Reference File Manifest (Observed at `2e17b02` + immutable `r01`–`r05` design review artifacts):**

| Path | Bytes | SHA-256 (Observed at Baseline) | W2-A Role |
| --- | ---: | --- | --- |
| `src/ai_lifecycle/workflow/evaluation.py` | 51,138 | `ff13fccf847f8ff202a3a32a7b20a53aca1a9abf96b27df67b23a6346c7792a8` | Implemented W2-A edit (see §14.2) |
| `src/ai_lifecycle/infrastructure/local_artifact_store.py` | 28,042 | `db78f83d2b9ce62b6a7be6ab6f12150343e20c0d6d0b167bc7c18735cdd5ce21` | Implemented W2-A edit (see §14.2) |
| `src/ai_lifecycle/infrastructure/__init__.py` | 737 | `92079cd289ae36b2a09ea2a347aa40cc8767fca1957da515665bd8d34e71fd52` | Implemented W2-A edit (see §14.2) |
| `src/ai_lifecycle/infrastructure/artifact_store.py` | 2,296 | `a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573` | **UNTOUCHED / PROTECTED** |
| `src/ai_lifecycle/evaluation/schemas.py` | 4,974 | `ea086ab347828bdd6b55f2d530eb87cb1eb199d264889c02e330b0c604299c0e` | **UNTOUCHED CORE** |
| `tests/unit/test_model_evaluation_coordinator.py` | 73,015 | `772d2a0e098b8fada9daec956519d1d4b9ce579ea1b7567404b1a2cfa485a47a` | Implemented W2-A edit (see §14.2) |
| `tests/unit/test_local_artifact_store.py` | 10,862 | `7a516f41c087b84e4789dfc23e73ff5a5d8e00c4439bc68ee6b283629faaafcc` | Implemented W2-A edit (see §14.2) |
| `tests/integration/test_evaluation_and_quality_gate.py` | 28,521 | `eecef830f6179f3d7d05f790a719183a5390dacd8aa1d400bde0c3b148fd27cd` | Implemented narrow spy alignment (see §14.2; DB execution skipped offline) |
| `docs/current.md` | 360,838 | `33e9d2650a2b60ea4c18085fd9ffaf337b6a979ffb469c5ac0aa2da810cf320b` | **Pre-`M2` baseline** (top W2-A handoff section `L1-71` updated per `AGENTS.md` handoff policy; all historical content below preserved verbatim; excluded from future W2-A code commit per Wave 1 / W1-B convention) |
| `docs/reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.md` | 8,887 | `9b36d1e80cac572d7575ed458987b8bd41fdfe31326f88e1730bb5c975836e53` | **IMMUTABLE PREDECESSOR REVIEW (`r01`)** |
| `docs/review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.json` | 74,058 | `0b0390db5854b56fb7e6cfb7ee56c73fc7e2a86462b1dbc2c5aaebef3bdebbe7` | **IMMUTABLE PREDECESSOR SNAPSHOT (`r01`)** |
| `docs/reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.md` | 9,458 | `73e2451839dadf83107f5d541f6a819f724061d1b68b647ae0a9db268a83dad4` | **IMMUTABLE PREDECESSOR REVIEW (`r02`)** |
| `docs/review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.json` | 107,158 | `8da63f19a443e308703ea00ffcf44760397e0cd0d7e7236767eb31d2fee71ce6` | **IMMUTABLE PREDECESSOR SNAPSHOT (`r02`)** |
| `docs/reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.md` | 8,995 | `4afac6ddb54a352a4baf30200a91b162c99ddabcc6b423faa22340f6eb1f6cd0` | **IMMUTABLE PREDECESSOR REVIEW (`r03`)** |
| `docs/review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.json` | 126,750 | `a3792d06cbf829931fcfff700c0a1fc2dfb68d6a30a35055aab5c3ca91817bab` | **IMMUTABLE PREDECESSOR SNAPSHOT (`r03`)** |
| `docs/reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.md` | 8,647 | `4c6b4b145c4e684b09dcf7d7c78e70c516e0cd6c84f3dc5cd05a4afa354566aa` | **IMMUTABLE PREDECESSOR REVIEW (`r04`)** |
| `docs/review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.json` | 139,891 | `d4ed21d104d8857319dd509c7d445663d5604cf4afe352bbbf5efc4eeb5ec920` | **IMMUTABLE PREDECESSOR SNAPSHOT (`r04`)** |
| `docs/reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md` | 7,109 | `6535bbe98ee2e072ba52ca4eb7e0c942f5b5702b1876e0aaa8532a1960196bc1` | **IMMUTABLE PREDECESSOR REVIEW (`r05`, `PASS`)** |
| `docs/review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.json` | 144,627 | `d791c58fac1d8c8da650bfce06a7703c27f9c4240f5523c0aaecf44de82dcb52` | **IMMUTABLE PREDECESSOR SNAPSHOT (`r05`, `PASS`)** |

- **Protected Uncommitted Worktree State:** Out of the `13` pre-existing unstaged tracked files at `2e17b02`, the `12` non-handoff files (`docs/agent/continuous_execution.md`, `docs/agent/review_loop.md`, `docs/plans/checkpoint-4.2b-cloud-artifactstore.md`, `docs/plans/checkpoint-wp05-hardening-demo-report.md`, `docs/plans/git-recording-evidence-retention.md`, `pyproject.toml`, `scripts/check_agent_state.py`, `scripts/verify.ps1`, `tests/unit/test_agent_state.py`, `tests/unit/test_cloud_artifact_restart_fixture.py`, `tests/unit/test_exact_candidate.py`, `uv.lock`) and all pre-existing untracked files remain strictly untouched byte-for-byte; `docs/current.md` carries ONLY the top W2-A working-tree state handoff section (`L1-71`) with all pre-existing historical lines preserved verbatim.

---

## 3. Sources and Constraints

- **Authoritative Documents:** [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Workflow State Model](../workflow-state-model.md), [Lifecycle Data Model](../lifecycle-data-model.md) (`LDM-16`, `LDM-17`, `LDM-18`), [Implementation Plan §16](../implementation-plan.md#L437), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [Design Review r01](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.md), [Design Review r02](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.md), [Design Review r03](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.md), [Design Review r04](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.md), [Design Review r05](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md), [PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), [Review Contract](../agent/review_contract.md).
- **Module Ownership & AST Boundary Invariants (`tests/architecture/test_training_evaluation_boundaries.py`, `tests/architecture/test_p0_full_boundaries.py`):**
  - `src/ai_lifecycle/infrastructure/local_artifact_store.py` owns local filesystem confinement, exclusive sealing, and SHA-256 integrity verification under `ARTIFACT_ROOT`.
  - `src/ai_lifecycle/workflow/evaluation.py` owns `ModelEvaluationCoordinator` orchestration across short `Tx1`–`Tx4` transactions and detached plugin/artifact I/O. It may import `ai_lifecycle.infrastructure`, but must never import foreign persistence models/repositories or `ai_lifecycle_plugins`.
  - `src/ai_lifecycle/evaluation/` remains pure of `workflow` and `infrastructure` imports; `EvaluationFailureCode` enum values remain unchanged (`PREPARATION_FAILED`, `OUTPUT_INVALID`, `ARTIFACT_INVALID`, `RESULT_PERSISTENCE_FAILED`, etc.).
- **No-Lock-Across-I/O Invariant:** Zero database sessions or row locks may be held during `allocate_evaluation_staging`, `handle.evaluate()`, or `publish_evaluation_artifacts`.
- **Protocol & Historical Preservation Invariant:**
  - The conceptual `ArtifactStore` Protocol (`put`, `get`, `exists`, `verify`), `LocalArtifactStore.put(self, source, logical_key, *, metadata=None)` signature, and behavior of all non-W2-A callers (`put`, `get`, `exists`, `verify`) remain unchanged.
  - All plugin packages (`primary_cv`, `secondary_detection` `1.0.0`, `secondary_detection_v1_0_1` `1.0.1`, `fake_demo`, `preprocessing_demo`) and their artifact hashes remain byte-for-byte unchanged.

---

## 4. Scope

### 4.1 Completed Design Phase (`M1`–`M1-R4`) & Authorized Implementation + Remediation Scope (`M2`–`M4`)
- Design phase (`M1`–`M1-R4`) concluded with independent design re-review `r05` **`PASS`** ([2026-11-25-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md), closing `W2A-DR-06`), Maintainer acceptance of **`W2A-D5`** (`2026-11-26`, preserving the P0 in-process plugin caveat), and a bounded **Code Freeze Exception** for `M2`–`M4` offline implementation, `r01` adversarial audit remediation (`W2A-QA-01`..`W2A-QA-05`), and offline verification.
- Authorized changes are strictly confined to the `6` code/test files in `§4.2`, this ExecPlan, and the top W2-A working-tree handoff section of `docs/current.md` (`L1-71`), stopping at **`READY_FOR_REVIEW`**.

### 4.2 Implemented W2-A Code, Test & Documentation Scope (Authorized Under `2026-11-26` Code Freeze Exception)

| Slice | Path | Action | Purpose |
| --- | --- | :---: | --- |
| **Store Primitives** | `src/ai_lifecycle/infrastructure/local_artifact_store.py` | Modified | Added W2-A private helpers leaving non-W2-A callers untouched: `_is_link_or_junction_stat()`, `_require_not_link_or_junction()` (direct `os.lstat()` classification, zero `Path.is_symlink()`/`Path.is_junction()`, explicit `allow_missing` contract), `_sync_directory_required()` (with non-masking `os.close(dir_fd)` handling and normal-path close error translation per `W2A-QA-03`), `_verify_existing_root()` (with per-segment `stat.S_ISDIR()` check per `W2A-QA-04`) & `_resolve_existing_confined_path()` (strictly read-only, zero `mkdir`), `_prepare_evaluation_root()` & `_prepare_evaluation_dir_chain()`, `_stream_evaluation_file()`, `_verify_published_evaluation_file()`, `AssignedEvaluationStaging`, `_validate_evaluation_leaf()`, `allocate_evaluation_staging()` (with immediate candidate-dir ownership tracking), and `publish_evaluation_artifacts()` (strict `str`/`bytes`/`bytearray` & non-`Sequence` rejection per `W2A-QA-05`, staging-only ingestion, immediate Phase 1 `owned_pub_dirs` + `owned_seal_files` tracking, no-double-close `seal_fd` handling per `W2A-QA-03`, immediate Phase 2 `published_entries` tracking, and strict owned-resource-only rollback). |
| **Store Exports** | `src/ai_lifecycle/infrastructure/__init__.py` | Modified | Exported `AssignedEvaluationStaging` in `__all__`. |
| **Coordinator Integration** | `src/ai_lifecycle/workflow/evaluation.py` | Modified | Removed bypassed `_allocate_evaluation_staging()`; routed allocation through `self._artifact_store.allocate_evaluation_staging()`; removed `fake://` and direct `local://evaluations/...` acceptance branches in `_execute_and_seal()`; routed all artifact validation/sealing through full structural pre-check + `self._artifact_store.publish_evaluation_artifacts()`. |
| **Unit Tests (Store)** | `tests/unit/test_local_artifact_store.py` | Modified | Added unit tests for: `allocate_evaluation_staging` (pre-`mkdir` confinement, `os.lstat` error injection, post-`mkdir` sync failure removing `candidate_path`); `_sync_directory_required` (Windows no-op, POSIX open/fsync/close errors including non-masking close failure during fsync error and normal-path close translation); `publish_evaluation_artifacts` (staging-only acceptance, unconditional rejection of direct `local://evaluations/...` across 1 or 2 `LocalArtifactStore` instances, positive cross-instance `store2.exists`/`verify`, missing `ARTIFACT_ROOT` before Phase 0 with `not store.root.exists()`, direct `os.lstat` symlink/NTFS junction classification + `os.lstat` `PermissionError`/`OSError` injection across Phase 0, Phase 1, and Phase 2, Phase 1 post-`mkdir` sync failure removing empty `<pub_id>` dir, Phase 1 `O_EXCL` seal collision preserving pre-existing colliding sentinel file intact, Phase 1 `os.close(seal_fd)` no-double-close rollback, exact-bytes hash verification, mid-batch rollback, post-link/post-rename Phase 2 rollback preserving pre-existing sibling artifacts, concurrent mutation detection, plus 0-byte empty file, multi-chunk `131,077`-byte file, duplicate staged descriptors in a batch, regular-file ancestor in `_verify_existing_root()`, and `str`/`bytes`/`bytearray` descriptor rejection). Kept all existing non-W2-A tests untouched and passing. |
| **Unit Tests (Coordinator)** | `tests/unit/test_model_evaluation_coordinator.py` | Modified | Updated detached-session spy to cover `allocate_evaluation_staging` / `publish_evaluation_artifacts`; added strictly typed regression tests (including `W2A-QA-01` `artifacts: tuple[ArtifactDescriptor, ...]` annotation) for staging confinement + `os.lstat` / post-`mkdir` sync errors (`PREPARATION_FAILED`), `fake://` rejection (`ARTIFACT_INVALID`), direct `local://evaluations/...` rejection across 1/2 instances (`ARTIFACT_INVALID`), missing `ARTIFACT_ROOT` before Phase 0 (`ARTIFACT_INVALID` with `not root.exists()`), staged hash mismatch, multi-artifact batch atomicity (`OUTPUT_INVALID` vs `ARTIFACT_INVALID` ordering, mid-batch failures, post-`mkdir` sync failure, `O_EXCL` seal collision preserving colliding file, Phase 2 rollback preserving sibling artifacts, `os.lstat`/`_sync_directory_required` errors -> `ARTIFACT_INVALID` with `EvaluationRun`/`Workflow` `FAILED`). |
| **Integration Test Spy Alignment** | `tests/integration/test_evaluation_and_quality_gate.py` | Modified (narrow) | Kept existing `LocalArtifactStore.put` spy intact and additionally wrapped both `LocalArtifactStore.allocate_evaluation_staging` and `LocalArtifactStore.publish_evaluation_artifacts` with `assert_no_db_locks()` so live PostgreSQL lock-free verification covers evaluation staging and publication when DB tests are later authorized. |
| **ExecPlan & Working-Tree Handoff** | `docs/plans/checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md`, `docs/current.md` (`L1-71` only) | Updated | Recorded `r05` `PASS`, `W2A-D5` acceptance, `M2`–`M4` implementation, `r01` audit remediation (`W2A-QA-01`..`W2A-QA-05`), and offline verification evidence. `docs/current.md` top W2-A section is a working-tree state handoff only (historical content below preserved verbatim; excluded from future W2-A code commits per Wave 1 / W1-B convention). |

---

## 5. Exclusions

- **Out-of-scope repository surfaces untouched:** Zero edits to `migrations/`, `scripts/`, `README.md`, `docs/demo-guide.md`, `docs/testing.md`, `docs/technical-report.md`, immutable `r01`–`r05` (`2026-11-24-r01..r03` & `2026-11-25-r01..r02`) review records & snapshots, the `12` non-handoff pre-existing dirty tracked files, or historical sections of `docs/current.md` below the top W2-A handoff section.
- **Excluded Core/Plugin/Governance items:**
  - Legacy non-W2-A store helpers & methods (`_is_link_or_junction()`, `_sync_directory()`, `_ensure_safe_root()`, `_resolve_confined_path()`, `_stream_file()`, `_verify_published_file()`, `put()`, `get()`, `exists()`, `verify()`) — preserved unchanged for all callers outside W2-A (`W2A-DR-04`).
  - `src/ai_lifecycle/infrastructure/artifact_store.py` (frozen Q1 lexical helper for preprocessing/cloud boundary — untouched).
  - `src/ai_lifecycle/workflow/training.py` (`allow_synthetic_fake_artifacts` flag in training — tracked separately under `CORE-16`, out of W2-A scope).
  - `src/ai_lifecycle/workflow/preprocessing.py` and `src/ai_lifecycle/evaluation/*` (untouched).
  - `PLG-02`, `PLG-03`, `PLG-04`, `DOC-02..DOC-06`, `CORE-03..08`, `API-01..05`, `CLI-01..03`, `MIG-01`, `QA-01..06`, `REPO-03..04` (all deferred to separate Wave 2+ packages).
  - No Alembic revisions or database schema changes.
  - No live PostgreSQL connections or DB test runs without explicit operator DB-target authorization.
  - No `git add`, `git commit`, `git push`, branch switch, or publication (`SECURITY HOLD = ACTIVE`).

---

## 6. Modules, Interfaces, and Detailed Technical Design

### 6.1 Confined Evaluation Staging, Read-Only vs Write-Path Root Helpers & Platform Trust Boundary (`W2A-DR-02`, `W2A-DR-04`, `W2A-DR-05`, `W2A-DR-06`)

Add a frozen dataclass in `src/ai_lifecycle/infrastructure/local_artifact_store.py` (exported from `ai_lifecycle.infrastructure`):

```python
@dataclass(frozen=True, slots=True)
class AssignedEvaluationStaging:
    """Core-assigned confined staging directory handed to EvaluationCapability."""

    workflow_id: UUID
    evaluation_run_id: UUID
    candidate_id: UUID
    staging_prefix: str
    staging_dir: Path
```

#### Separation of W2-A Root/Directory Helpers & Preservation of Out-of-W2-A Behavior (`W2A-DR-04`, `W2A-DR-05`)

W2-A introduces dedicated private methods on `LocalArtifactStore` while leaving `_ensure_safe_root()`, `_resolve_confined_path()`, `_is_link_or_junction()`, `_sync_directory()`, `_stream_file()`, `_verify_published_file()`, `put()`, `get()`, `exists()`, and `verify()` **untouched** for all non-W2-A callers (including `test_local_artifact_store.py:76-78` where `store.exists()` checks an uncreated root):

1. **`_verify_existing_root(self) -> Path` (**STRICTLY READ-ONLY — NEVER calls `mkdir`**):**
   - Used exclusively by W2-A Phase 0 staging & artifact verification via `_resolve_existing_confined_path()`.
   - Normalizes `base = self._configured_root if self._configured_root.is_absolute() else Path.cwd() / self._configured_root` and rejects `".." in base.parts` with `ArtifactConfinementError`.
   - Walks every segment of `base` calling **`_require_not_link_or_junction(current, "Artifact root path must not contain symlinks or junctions", allow_missing=False, missing_error=ArtifactNotFoundError)`** (using direct `os.lstat()`, so missing root raises `ArtifactNotFoundError`, link/junction raises `ArtifactConfinementError`, and any other `os.lstat` `OSError`/`PermissionError` raises `ArtifactStorageIOError`) and checking `if not stat.S_ISDIR(base_info.st_mode): raise ArtifactConfinementError("Artifact root path collides with non-directory")` on every segment for uniform cross-platform behavior with `_prepare_evaluation_root()` (`W2A-QA-04`).
   - Checks `stat.S_ISDIR(base_info.st_mode)` (else `ArtifactConfinementError`) and returns `base.resolve(strict=True)` (mapping `FileNotFoundError` -> `ArtifactNotFoundError` and other `OSError` -> `ArtifactStorageIOError`).

2. **`_resolve_existing_confined_path(self, parts: tuple[str, ...]) -> tuple[Path, Path]` (**STRICTLY READ-ONLY — NEVER calls `mkdir`**):**
   - Calls `resolved_root = self._verify_existing_root()`.
   - Walks `parent_parts = parts[:-1]` starting from `current = resolved_root`:
     - Calls `_require_not_link_or_junction(current, "Artifact directory path must not traverse symlinks or junctions", allow_missing=False, missing_error=ArtifactNotFoundError)`.
     - Computes `current = current / segment`, calls `seg_info = _require_not_link_or_junction(current, ..., allow_missing=False, missing_error=ArtifactNotFoundError)`, checks `stat.S_ISDIR(seg_info.st_mode)` (else `ArtifactConfinementError`), and checks `current.resolve(strict=True).is_relative_to(resolved_root)` (other `OSError` -> `ArtifactStorageIOError`).
   - Builds `leaf = current / parts[-1]`, calls `_require_not_link_or_junction(leaf, "Artifact file path must not be a symlink or junction", allow_missing=False, missing_error=ArtifactNotFoundError)`, and checks `leaf.resolve(strict=False).is_relative_to(resolved_root)` (`OSError` -> `ArtifactStorageIOError`).
   - Returns `(resolved_root, leaf)`.

3. **`_prepare_evaluation_root(self) -> Path` (**WRITE / ALLOCATION PATH ONLY**):**
   - Used only by `allocate_evaluation_staging()` and Phase 1 (`publish_evaluation_artifacts()`).
   - Normalizes `base` and rejects `".." in base.parts` with `ArtifactConfinementError`.
   - Walks every ancestor segment of `base` calling `_require_not_link_or_junction(current, ..., allow_missing=True)` BEFORE `base.mkdir(parents=True, exist_ok=True)` (mapping `FileExistsError` -> `ArtifactConfinementError`, any other `OSError` -> `ArtifactStorageIOError`).
   - Post-create verification calls `base_info = _require_not_link_or_junction(base, ..., allow_missing=False, missing_error=ArtifactStorageIOError)` (note: explicit post-creation contract — missing immediately after `mkdir` is an I/O failure, `ArtifactStorageIOError`), verifies `stat.S_ISDIR(base_info.st_mode)` (else `ArtifactConfinementError`), and returns `base.resolve(strict=True)` (`OSError` -> `ArtifactStorageIOError`).

4. **`_prepare_evaluation_dir_chain(self, resolved_root: Path, segments: tuple[str, ...]) -> Path` (**WRITE / ALLOCATION PATH ONLY**):**
   - Walks `current = resolved_root` across intermediate parent segments (`("staging", str(workflow_id), str(evaluation_run_id))` or `("evaluations", str(workflow_id), str(evaluation_run_id))`):
     - Pre-write: `_require_not_link_or_junction(current, ..., allow_missing=False, missing_error=ArtifactStorageIOError)` and `current.resolve(strict=True).is_relative_to(resolved_root)`. Compute `next_path = current / segment`, check `_require_not_link_or_junction(next_path, ..., allow_missing=True)` and `next_path.resolve(strict=False).is_relative_to(resolved_root)`.
     - Create: `next_path.mkdir(exist_ok=True)` (`FileExistsError` -> `ArtifactConfinementError`, other `OSError` -> `ArtifactStorageIOError`).
     - Post-write: `next_info = _require_not_link_or_junction(next_path, ..., allow_missing=False, missing_error=ArtifactStorageIOError)`, `stat.S_ISDIR(next_info.st_mode)` (else `ArtifactConfinementError`), and `next_path.resolve(strict=True).is_relative_to(resolved_root)`. Advance `current = next_path`.
   - Returns `current`.

#### Confined Staging Allocation (`allocate_evaluation_staging`) (`W2A-DR-04`, `W2A-DR-06`)

```python
def allocate_evaluation_staging(
    self,
    workflow_id: UUID,
    evaluation_run_id: UUID,
    *,
    candidate_id: UUID | None = None,
) -> AssignedEvaluationStaging:
```

Exact execution rules:
1. Require exact `UUID` instances: `type(workflow_id) is UUID`, `type(evaluation_run_id) is UUID`, and `type(cid) is UUID` (`cid = uuid4() if candidate_id is None else candidate_id`); otherwise raise `ArtifactReferenceError`.
2. Prepare root and intermediate parent chain:
   - `resolved_root = self._prepare_evaluation_root()`
   - `run_staging_dir = self._prepare_evaluation_dir_chain(resolved_root, ("staging", str(workflow_id), str(evaluation_run_id)))`
3. Create final candidate directory `candidate_path = run_staging_dir / str(cid)` exclusively with immediate ownership tracking (`W2A-DR-06`):
   - **Pre-write check (BEFORE `os.mkdir`):**
     - `_require_not_link_or_junction(run_staging_dir, ..., allow_missing=False, missing_error=ArtifactStorageIOError)`
     - `run_staging_dir.resolve(strict=True).is_relative_to(resolved_root)`
     - `existing = _require_not_link_or_junction(candidate_path, ..., allow_missing=True)` (if `existing is not None`, raise `ArtifactCollisionError`; also verify `candidate_path.resolve(strict=False).is_relative_to(resolved_root)`).
   - **Create + Immediate Ownership + Sync + Post-Write Check:**
     ```python
     created_candidate = False
     try:
         try:
             os.mkdir(candidate_path, 0o700)
         except FileExistsError as exc:
             raise ArtifactCollisionError("Staging candidate directory already exists") from exc
         except OSError as exc:
             raise ArtifactStorageIOError("Failed to create exclusive staging directory") from exc
         created_candidate = True  # recorded BEFORE _sync_directory_required / post-write checks!
         _sync_directory_required(run_staging_dir)
         cand_info = _require_not_link_or_junction(
             candidate_path,
             "Staging candidate path must not be a symlink or junction",
             allow_missing=False,
             missing_error=ArtifactStorageIOError,
         )
         if not stat.S_ISDIR(cand_info.st_mode) or not candidate_path.resolve(strict=True).is_relative_to(resolved_root):
             raise ArtifactConfinementError("Staging candidate directory escaped root")
     except BaseException:
         if created_candidate:
             self._best_effort_rmdir_owned_dir(candidate_path, resolved_root)
         raise
     ```
     *(Any non-`ArtifactStoreError` `OSError` from `resolve()` is translated to `ArtifactStorageIOError` per §6.6; `created_candidate` ensures post-`mkdir` sync or check failure cleans up the empty directory just created while leaving pre-existing collisions untouched.)*
4. Return `AssignedEvaluationStaging(workflow_id=workflow_id, evaluation_run_id=evaluation_run_id, candidate_id=cid, staging_prefix=f"local://staging/{workflow_id}/{evaluation_run_id}/{cid}", staging_dir=candidate_path)`.

#### Platform-Specific Confinement Guarantees & Explicit Trust Assumption (`W2A-DR-02` / **`W2A-D5`**)
- **Honest scope (no unconditional "zero TOCTOU" claim):** `LocalArtifactStore` uses Python 3.12 stdlib filesystem calls across POSIX and Windows. It eliminates **application-level** check-then-use gaps (by hashing the exact byte stream written into `.seal.<hex>.bin` in a single pass before publishing it, and checking containment *before and after* directory creation), but does **not** claim OS-kernel-atomic confinement against a privileged/same-user local attacker concurrently swapping parent directories:
  - **POSIX (Linux/macOS):** Leaf file reads pass `os.O_NOFOLLOW` to `os.open()` (`_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)` is non-zero), so the kernel atomically refuses to follow a symlink at the leaf filename; `os.lstat()`/`os.fstat()` identity checks before and after reading detect concurrent file replacement/mutation; `_sync_directory_required()` requires `os.open(directory, O_RDONLY)` + `os.fsync(dir_fd)` without swallowing errors. Intermediate directory walks use path-based pre- and post-write checks rather than `dir_fd` handle traversal.
  - **Windows Python 3.12 (observed host runtime):** `getattr(os, "O_NOFOLLOW", 0) == 0` — POSIX `O_NOFOLLOW` and `dir_fd` directory-descriptor operations are unavailable in Windows CPython 3.12 stdlib `os`, and Windows CRT `os.open(dir, os.O_RDONLY)` unconditionally raises `PermissionError [Errno 13]`. Confinement in W2-A therefore relies on direct `os.lstat()` link/reparse-point classification (`stat.S_ISLNK` + `st_reparse_tag` for `IO_REPARSE_TAG_SYMLINK` / `IO_REPARSE_TAG_MOUNT_POINT` — zero calls to `Path.is_symlink()` or `Path.is_junction()`), `resolve().is_relative_to(resolved_root)` before and after operations, and pre-open `os.lstat()` + open `os.fstat()` + post-read `os.fstat()`/`os.lstat()` `_stat_identity` checks; `_sync_directory_required()` is an explicit documented platform no-op on `os.name == "nt"`.
- **Explicit Parent-Directory Trust Assumption (`W2A-D5 — ACCEPTED BY MAINTAINER ON 2026-11-26`):**
  - P0 local filesystem confinement assumes that **`ARTIFACT_ROOT` and Core-owned parent directories (`staging/`, `evaluations/`, `<workflow_id>/`, `<evaluation_run_id>/`) are protected by host OS permissions against concurrent symlink/junction substitution by external users or processes**.
  - **Verified P0 Host Qualification Evidence (`2026-11-25`–`2026-11-26`):** Machine-wide Python 3.12.10 x64 deployed to `C:\Program Files\Python312` (`1,322` files, PSF Authenticode `Valid`, Thumbprint `DE01DAAE82D04F466A576E178F6B07A839238953`), dedicated non-admin Core account `DESKTOP-KA3IVC3\AILifecycleCore` (`SID S-1-5-21-3904380608-979587575-4079246462-1010`, `BUILTIN\Users` only, zero admin / zero `SeCreateSymbolicLinkPrivilege`), protected runtime tree `C:\ProgramData\ai-lifecycle-framework\{venv,runtime,artifacts}` (`SETUP_SUCCESS=True`), and `AuthzAccessCheck` + 2-account disposable probe (`VERIFY_W2A_D5_SUCCESS=True`) confirming `AILifecycleCore` `RX` on `container`/`venv`/`runtime`, `RX+WD+AD+WEA+WA` (no `Delete`/`DeleteChild`/`WRITE_DAC`/`WRITE_OWNER`) on `artifacts`, and `0x00000000` (100% denied) for external accounts.
  - **Important P0 In-Process Plugin Clarification (preserved verbatim from `r02`–`r05`):** Because P0 domain plugins run **in-process** inside the same Python process as Core ([implementation-plan.md](../implementation-plan.md#L437)), host OS directory permissions support only an environmental trust assumption against external processes/users — they do **not** create an OS privilege isolation boundary against in-process plugin code itself.

In `src/ai_lifecycle/workflow/evaluation.py`:
- Remove the bypassed module-level `_allocate_evaluation_staging()` helper (`L233-248`).
- In `_run_evaluation_unlocked()` (`L607-618`), call `staging = self._artifact_store.allocate_evaluation_staging(workflow_id, created_run.id)`. Keep `ArtifactStoreError -> _record_preparation_failure(..., EvaluationFailureCode.PREPARATION_FAILED)`.
- Keep `_build_evaluation_input()` populating `"staging_prefix": staging.staging_prefix` and `"staging_dir": str(staging.staging_dir)` identically.

---

### 6.2 `fake://` Caller & Fixture Audit and Complete Removal in Evaluation

Complete repository-wide audit of every `fake://` reference at baseline `2e17b02`:

| File | Observed Lines | Context / Usage | Impact of Removing `fake://` in `evaluation.py` |
| --- | --- | --- | --- |
| `src/ai_lifecycle/workflow/evaluation.py` | `L972-979` | **Defect:** Unconditionally accepts `fake://<non-empty>` with `artifact_hash=None` in `_execute_and_seal()`. | **Removed**; falls through to `EvaluationFailureCode.ARTIFACT_INVALID`. |
| `src/ai_lifecycle/workflow/training.py` | `L1046` | Opt-in flag `allow_synthetic_fake_artifacts=False` in `ModelTrainingCoordinator`. | None (out of W2-A scope). |
| `src/ai_lifecycle_plugins/fake_demo/__init__.py` | `L58`, `L77` | `preprocess()` & `train()` only; `evaluate()` (`L92-105`) returns `artifacts=()`. | None. |
| `src/ai_lifecycle_plugins/preprocessing_demo/__init__.py` | `L114` | `train()` only; `evaluate()` (`L123-129`) returns `artifacts=()`. | None. |
| `src/ai_lifecycle_plugins/primary_cv/plugin.py`, `secondary_detection/plugin.py`, `secondary_detection_v1_0_1/plugin.py` | `0` hits | Real plugins never emit `fake://` in `evaluate()`. | None. |
| `tests/contract/test_domain_plugin_contract.py` | `L97,109,125,141,142` | Direct plugin DTO calls (`FakeDemoPlugin.evaluate()` returns `artifacts=()`). | None. |
| `tests/integration/test_domain_validation.py`, `test_workflow_service.py` | `L88,97,216`; `L85,91` | Dataset `manifest_ref="fake://..."` only; never runs evaluation sealing. | None. |
| `tests/unit/test_local_artifact_store.py`, `test_model_lifecycle_contracts.py`, `test_preprocessing_contracts.py`, `test_source_preprocessing_coordinator.py` | `L199`, `L256`, `L302`, `L781` | Negative tests asserting `fake://` is **rejected**. | None (aligned). |
| `tests/unit/test_model_training_coordinator.py` | `L510` | Training dataset `manifest_ref="fake://..."`. | None. |
| All evaluation unit/integration/E2E tests (`test_model_evaluation_coordinator.py`, `test_evaluation_contracts.py`, `test_quality_gate_evaluator.py`, `test_evaluation_and_quality_gate.py`, `test_p0_lifecycle_scenarios.py`, `test_api_and_cli_e2e.py`) | **`0` hits** | Every test returns `artifacts=()` or staged `f"{staging_prefix}/..."`. | **Zero breakage.** |

**Design Decision (`W2A-D2` — Accepted `r05` `PASS`; Implemented `2026-11-26`):** Remove `elif ref.startswith("fake://") and len(ref) > len("fake://"):` completely from `ModelEvaluationCoordinator._execute_and_seal()` with **no opt-in compatibility flag**. Any `fake://...` artifact reference (alone or inside a batch, with or without `artifact_hash`) fails with `EvaluationFailureCode.ARTIFACT_INVALID` and publishes zero files.

---

### 6.3 Strict Staging-Only Ingestion & Unconditional Rejection of Direct `local://evaluations/...` References (`W2A-DR-03` Closed in `r03`, `LDM-18`)

To uphold **`LDM-18` (*EvaluationResult Is Immutable Evidence*)** cleanly across restarts and multiple `LocalArtifactStore` instances, W2-A enforces **strict staging-only ingestion**.

#### Complete Repository-Wide `EvaluationOutput(artifacts=...)` Caller Audit at Baseline `2e17b02`

| File | Observed Line(s) | `artifacts=` Argument | Compatible with Staging-Only Rule? |
| --- | --- | --- | :---: |
| `src/ai_lifecycle_plugins/primary_cv/plugin.py` | `evaluate()` | `artifacts=()` | **Yes** |
| `src/ai_lifecycle_plugins/secondary_detection/plugin.py` | `evaluate()` | `artifacts=()` | **Yes** |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/plugin.py` | `evaluate()` | `artifacts=()` | **Yes** |
| `src/ai_lifecycle_plugins/fake_demo/__init__.py` | `L92-105` | `artifacts=()` | **Yes** |
| `src/ai_lifecycle_plugins/preprocessing_demo/__init__.py` | `L123-129` | `artifacts=()` | **Yes** |
| `tests/integration/test_evaluation_and_quality_gate.py` | `L416` | Staged `f"{staging_prefix}/report.json"` | **Yes** |
| `tests/unit/test_model_evaluation_coordinator.py` | `L796` | Staged `f"{staging_prefix}/metrics.json"` | **Yes** |
| `tests/unit/test_model_evaluation_coordinator.py` | `L1135` | Negative test `"local://models/foreign/model.bin"` (expects `ARTIFACT_INVALID`) | **Yes** |
| All other `tests/` (`test_evaluation_contracts.py`, `test_quality_gate_evaluator.py`, `test_p0_lifecycle_scenarios.py`, `test_api_and_cli_e2e.py`, `test_domain_plugin_contract.py`) | Various | `artifacts=()` or non-artifact metrics tests | **Yes (`0` `local://evaluations/...` callers)** |

#### Design Rule (`W2A-D4` / `W2A-DR-03`)
1. **Staging-Only Ingestion:** In `LocalArtifactStore.publish_evaluation_artifacts()`, every `ArtifactDescriptor` returned by `EvaluationCapability.evaluate()` **MUST** reference a file written inside the run's assigned staging directory (`ref.startswith(staging.staging_prefix + "/")`), where Core single-pass seals it into a fresh exclusive `0o700` target `local://evaluations/<workflow_id>/<evaluation_run_id>/<publication_id>/<leaf>` and records canonical `sha256:<64-hex>`.
2. **Unconditional Rejection of Direct `local://evaluations/...` References:** Any direct `local://evaluations/...` reference returned by a plugin (whether raw on disk, pre-populated via `store1.put(...)`, or from another `LocalArtifactStore` instance / restart) is **rejected unconditionally in Phase 0** with `ArtifactReferenceError("Evaluation artifacts must be staged inside the assigned staging directory")` -> `EvaluationFailureCode.ARTIFACT_INVALID` and **zero** files created or re-sealed.
3. **Durable Cross-Instance Verification of Sealed Outputs:** Once `store1 = LocalArtifactStore(root)` seals and publishes staged outputs via `publish_evaluation_artifacts()`, the resulting `local://evaluations/...` reference and canonical `sha256:<64-hex>` digest remain durably verifiable across restarts or by a separate `store2 = LocalArtifactStore(root)` instance via `store2.exists(ref)` and `store2.verify(ref, sealed_hash)`.

---

### 6.4 Single-Pass Batch Sealing, Immediate Resource Ownership Tracking & Bounded Rollback (`W2A-DR-01`, `W2A-DR-04`, `W2A-DR-06`)

Add strict leaf validator `_validate_evaluation_leaf(leaf: str) -> str` and batch publisher on `LocalArtifactStore`:

```python
def publish_evaluation_artifacts(
    self,
    staging: AssignedEvaluationStaging,
    descriptors: Sequence[ArtifactDescriptor],
) -> tuple[ArtifactDescriptor, ...]:
```

#### Separation of Batch Atomicity Guarantees & Ownership-Tracked Cleanup (`W2A-DR-01`, `W2A-DR-06`)
The three-phase algorithm provides **two explicitly distinct guarantees** with **strict owned-resource-only cleanup**:
1. **Whole-Batch Verification Before Any Publication (Phase 0 + Phase 1 — Strict Guarantee):** Every structural, confinement, staging-only ownership, `fake://`/direct-`evaluations://`/foreign, missing/non-regular, symlink/junction (`os.lstat()`), concurrent-mutation, and claimed-hash check runs **before a single destination file (`final_path`) is created anywhere under `evaluations/`**. In Phase 1, batch ownership of each exclusive `<publication_id>` directory (**`owned_pub_dirs`**) and each temporary `.seal.<hex>.bin` file (**`owned_seal_files`**) is recorded **immediately after the corresponding creation syscall (`os.mkdir` or `os.open(..., O_CREAT | O_EXCL)`) succeeds**, strictly *before* `_sync_directory_required()` or post-write verification. If Phase 1 fails at any point (including post-`mkdir` sync failure or `O_EXCL` seal collision), rollback deletes **strictly only** resources recorded in `owned_seal_files` and empty directories in `owned_pub_dirs` — **never** deleting an unrecorded colliding `seal_path` or a non-empty colliding directory.
2. **Bounded Best-Effort Rollback on Mid-Publish I/O Failure (Phase 2 — Explicit Limit):** Once Phase 2 begins publishing verified seals, ownership of each destination file (**`published_entries`**) is recorded **immediately after the publication syscall (`os.rename` on Windows, `os.link` on POSIX) succeeds** — strictly *before* `os.unlink(entry.seal_path)`, `_sync_directory_required(pub_dir)`, or `_verify_published_evaluation_file()`. Any failure after a publication syscall triggers rollback of **only** `owned_seal_files`, `published_entries`, and `owned_pub_dirs` owned by the current batch (never touching pre-existing sibling artifacts). If the underlying OS/filesystem refuses `unlink`/`rmdir` during rollback itself, cleanup is necessarily best-effort due to non-transactional POSIX/NTFS filesystem semantics.

#### Leaf Validation Rule (`_validate_evaluation_leaf`)
- Non-empty ASCII string with **zero** `/` or `\`, zero forbidden chars `\:?#"<>|*`, zero control chars (`ord(ch) < 32` or `ord(ch) == 0x7f`), not `.` or `..`, not ending with `.` or space, base name before first `.` (casefolded) not in `_WINDOWS_DEVICES`, not starting with `.seal.`, and not ending with `.part`. Violation raises `ArtifactReferenceError`.

#### Exact Three-Phase Execution Rules

Validate `staging` metadata first:
- Require `isinstance(staging, AssignedEvaluationStaging)`, exact `UUID` types for `workflow_id`, `evaluation_run_id`, `candidate_id`, and `staging.staging_prefix == f"local://staging/{staging.workflow_id}/{staging.evaluation_run_id}/{staging.candidate_id}"` (else `ArtifactReferenceError`).
- Reject `isinstance(descriptors, (str, bytes, bytearray))` or non-`Sequence` with `ArtifactReferenceError("Expected a sequence of ArtifactDescriptor instances")` before checking emptiness (`W2A-QA-05`).
- If `not descriptors`: return `()` immediately (zero filesystem writes).

**Phase 0 — Strictly Read-Only Staging Re-Verification & Full Batch Pre-Validation (`W2A-DR-04`, `W2A-DR-05` — ZERO `mkdir`, ZERO `.seal` files):**
1. Call `resolved_root, reverified_dir = self._resolve_existing_confined_path(("staging", str(workflow_id), str(evaluation_run_id), str(candidate_id)))`.
   - Uses `_verify_existing_root()` + `_resolve_existing_confined_path()` (strictly direct `os.lstat()`, `allow_missing=False, missing_error=ArtifactNotFoundError`; zero `mkdir`).
   - Verify `reverified_info = _require_not_link_or_junction(reverified_dir, "Evaluation staging path must not be a symlink or junction", allow_missing=False, missing_error=ArtifactNotFoundError)`, `stat.S_ISDIR(reverified_info.st_mode)` (else `ArtifactConfinementError`), `reverified_resolved = reverified_dir.resolve(strict=True)`, `staging_resolved = staging.staging_dir.resolve(strict=True)`, `reverified_resolved == staging_resolved`, and `reverified_resolved.is_relative_to(resolved_root)` (other `OSError` -> `ArtifactStorageIOError`).
   - If `ARTIFACT_ROOT` or `staging/` disappeared before Phase 0 -> raises `ArtifactNotFoundError` and leaves filesystem untouched (**never recreates `ARTIFACT_ROOT`**).
2. For every `(index, item)` in `enumerate(descriptors)`:
   - Detach & validate strict finite JSON metadata via `_detach_strict_metadata(item.metadata, error_cls=ArtifactIntegrityError)`.
   - Require `isinstance(item.artifact_ref, str)` with non-empty, unpadded whitespace (`ref.strip() == ref`, else `ArtifactReferenceError`).
   - If `item.artifact_hash is not None`, validate `_validate_sha256_spelling(item.artifact_hash, error_cls=ArtifactIntegrityError)`.
   - Require `ref.startswith(staging.staging_prefix + "/")`; **ALL other references (including `fake://...`, direct `local://evaluations/...`, foreign `local://...`, relative paths, `file://...`) immediately raise `ArtifactReferenceError`**.
   - Validate `leaf = _validate_evaluation_leaf(ref.removeprefix(staging.staging_prefix + "/"))`.
   - Resolve via strictly read-only `_, candidate_path = self._resolve_existing_confined_path(("staging", str(workflow_id), str(evaluation_run_id), str(candidate_id), leaf))`.
   - Verify `candidate_path.parent.resolve(strict=True) == reverified_resolved` (`OSError` -> `ArtifactStorageIOError`).
   - Call `pre_info = _require_not_link_or_junction(candidate_path, "Evaluation artifact source path must not be a symlink or junction", allow_missing=False, missing_error=ArtifactNotFoundError)`; require `stat.S_ISREG(pre_info.st_mode)` (else `ArtifactIntegrityError`).
   - Enqueue seal work item `(index, candidate_path, leaf, item.artifact_hash, detached_meta)`.

**Phase 1 — Pre-Initialized Rollback State, Immediate Ownership Tracking (`owned_pub_dirs`, `owned_seal_files`), Single-Pass Sealing & Exact-Bytes Hash Verification (`W2A-DR-06` — ZERO destination files created):**
Initialize **every** state variable read by the rollback handler **strictly BEFORE entering `try:`** (`seal_fd: int | None = None`, `eval_root: Path = resolved_root`, and all batch ownership lists), so any early failure inside `_prepare_evaluation_root()`, `_prepare_evaluation_dir_chain()`, `os.mkdir(pub_dir, 0o700)`, or the **first** `_sync_directory_required(run_eval_dir)` — strictly before any seal file is opened — runs cleanup cleanly without `UnboundLocalError` and preserves the original exception (Phase 1 never delegates exclusive `<publication_id>` creation to `_resolve_confined_path()`):

```python
eval_root: Path = resolved_root
seal_fd: int | None = None
owned_pub_dirs: list[Path] = []
owned_seal_files: list[Path] = []
prepared_seals: list[_PreparedEvaluationSeal] = []
published_entries: list[_PreparedEvaluationSeal] = []
published_descriptors: list[ArtifactDescriptor] = []
```

Inside `try:`:
1. Prepare root and run evaluation parent chain:
   - `eval_root = self._prepare_evaluation_root()`
   - `run_eval_dir = self._prepare_evaluation_dir_chain(eval_root, ("evaluations", str(workflow_id), str(evaluation_run_id)))`
2. For each work item `(index, source_path, leaf, expected_hash, detached_meta)`:
   - Allocate fresh `publication_id = uuid4()`, `logical_key = f"evaluations/{workflow_id}/{evaluation_run_id}/{publication_id}/{leaf}"`, and `parts = _validate_logical_key(logical_key)` (confirming `parts[-1] == leaf`).
   - Compute `pub_dir = run_eval_dir / str(publication_id)` and `final_path = pub_dir / leaf`.
   - **Pre-creation confinement checks (BEFORE `os.mkdir`):**
     - `run_dir_info = _require_not_link_or_junction(run_eval_dir, "Evaluation parent path must not be a symlink or junction", allow_missing=False, missing_error=ArtifactStorageIOError)` and confirm `stat.S_ISDIR(run_dir_info.st_mode)` and `run_eval_dir.resolve(strict=True).is_relative_to(eval_root)`.
     - Confirm `_require_not_link_or_junction(pub_dir, "Evaluation publication directory must not be a symlink or junction", allow_missing=True)` returns `None` (if non-`None` -> `ArtifactCollisionError`), and confirm `pub_dir.resolve(strict=False).is_relative_to(eval_root)`.
   - **Create exclusive `<publication_id>` directory and IMMEDIATELY record `owned_pub_dirs` BEFORE `_sync_directory_required` (`W2A-DR-06`):**
     ```python
     try:
         os.mkdir(pub_dir, 0o700)
     except FileExistsError as exc:
         raise ArtifactCollisionError("Evaluation publication directory already exists") from exc
     except OSError as exc:
         raise ArtifactStorageIOError("Failed to create exclusive evaluation publication directory") from exc
     owned_pub_dirs.append(pub_dir)  # recorded BEFORE _sync_directory_required & post-write check!

     _sync_directory_required(run_eval_dir)
     pub_info = _require_not_link_or_junction(
         pub_dir,
         "Evaluation publication directory must remain an ordinary directory",
         allow_missing=False,
         missing_error=ArtifactStorageIOError,
     )
     if not stat.S_ISDIR(pub_info.st_mode) or not pub_dir.resolve(strict=True).is_relative_to(eval_root):
         raise ArtifactConfinementError("Evaluation publication directory escaped root")
     if _require_not_link_or_junction(final_path, "Artifact file path must not be a symlink or junction", allow_missing=True) is not None:
         raise ArtifactCollisionError("Target evaluation artifact already exists")
     if not final_path.resolve(strict=False).is_relative_to(eval_root):
         raise ArtifactConfinementError("Evaluation artifact destination escaped root")
     ```
   - **Create `.seal.<hex>.bin` via `O_EXCL` and record `owned_seal_files` ONLY AFTER `os.open` succeeds (`W2A-DR-06`):**
     ```python
     seal_path = pub_dir / f".seal.{uuid4().hex}.bin"
     try:
         seal_fd = os.open(
             seal_path,
             os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_BINARY,
             0o600,
         )
     except FileExistsError as exc:
         # NEVER appended to owned_seal_files: pre-existing colliding file is NOT batch-owned!
         raise ArtifactCollisionError("Seal file already exists at collision target") from exc
     except OSError as exc:
         raise ArtifactStorageIOError("Failed to create exclusive seal file") from exc
     owned_seal_files.append(seal_path)  # recorded ONLY after O_EXCL creation succeeds!
     ```
   - Stream `source_path` via `self._stream_evaluation_file(source_path, write_chunk)` (`_require_not_link_or_junction(..., allow_missing=False, missing_error=ArtifactIntegrityError)`, `O_NOFOLLOW` on POSIX, `os.lstat()`/`os.fstat()` stability checks before & after read; writes exact bytes into `seal_fd` and feeds the exact same bytes into `hashlib.sha256()`), then `os.fsync(seal_fd)`, `fd_to_close = seal_fd; seal_fd = None; os.close(fd_to_close)` (clearing `seal_fd` before `os.close` prevents double-close if `os.close` raises `OSError`, per `W2A-QA-03`).
   - Compute `computed_hash = f"sha256:{digest.hexdigest()}"`.
   - **Exact-bytes hash check BEFORE any publication:** if `expected_hash is not None and computed_hash != expected_hash`, raise `ArtifactIntegrityError("Claimed SHA-256 digest does not match actual artifact bytes")`.
   - Append `_PreparedEvaluationSeal(index, logical_key, seal_path, final_path, computed_hash, byte_count, detached_meta)` to `prepared_seals`.

**Phase 2 — Publish ALL Verified Seals with Immediate Ownership Recording (`W2A-DR-01`, `W2A-DR-04`):**
Only entered after 100% of enqueued items are sealed, fsynced, and hash-verified:
Inside the same guarded `try:` block, for each `entry` in `prepared_seals`:
1. Call `_require_not_link_or_junction(entry.final_path.parent, "Artifact parent must remain an ordinary directory", allow_missing=False, missing_error=ArtifactStorageIOError)`.
2. Call `existing_final = _require_not_link_or_junction(entry.final_path, "Published path must not be a symlink or junction", allow_missing=True)`; if `existing_final is not None`, raise `ArtifactCollisionError("Destination artifact already exists")`.
3. Publish destination and **immediately record ownership** (`W2A-DR-01`):
   ```python
   if os.name == "nt":
       os.rename(entry.seal_path, entry.final_path)
       published_entries.append(entry)  # recorded immediately once destination exists
   else:
       os.link(entry.seal_path, entry.final_path)
       published_entries.append(entry)  # recorded BEFORE os.unlink / _sync_directory_required!
       os.unlink(entry.seal_path)
       _sync_directory_required(entry.final_path.parent)
   ```
4. Call `self._verify_published_evaluation_file(entry.final_path, entry.computed_hash, entry.byte_count)` (uses `_require_not_link_or_junction(..., allow_missing=False, missing_error=ArtifactIntegrityError)` and `os.O_NOFOLLOW`).
5. Append `ArtifactDescriptor(artifact_ref=f"local://{entry.logical_key}", artifact_hash=entry.computed_hash, metadata=entry.detached_meta)` to `published_descriptors` in input order.

**Unified Strict Owned-Resource-Only Rollback (`except:` of Phase 1 + Phase 2 — `W2A-DR-01`, `W2A-DR-06`):**
On **any** `ArtifactStoreError` or `OSError` across Phase 1 or Phase 2 (including early first-item post-`mkdir` `_sync_directory_required(run_eval_dir)` failure before any seal is opened, `O_EXCL` seal collision, hash mismatch, POSIX post-link `os.unlink`/`_sync_directory_required` failure, or readback failure):
- If `seal_fd is not None`: close `seal_fd` (`try: os.close(seal_fd) except OSError: pass`) and set `seal_fd = None` (`seal_fd` is always bound to `int | None` from pre-`try:` initialization, so rollback can never raise `UnboundLocalError` and always preserves the original error).
- **Best-effort cleanup of STRICTLY OWNED resources ONLY** (never calls `_sync_directory_required`, wraps OS calls in `try ... except OSError: pass`):
  1. For each `seal` in `reversed(owned_seal_files)`: verify via `os.lstat(seal)` that it is not a link/junction, is a regular file, and resolves inside `eval_root`, then `os.unlink(seal)`. (**Never touches an unrecorded colliding `seal_path`!**)
  2. For each `entry` in `reversed(published_entries)`: verify via `os.lstat(entry.final_path)` that it is not a link/junction, is a regular file, and resolves inside `eval_root`, then `os.unlink(entry.final_path)`. (**Never touches pre-existing sibling artifacts!**)
  3. For each `pub_dir` in `reversed(owned_pub_dirs)`: verify via `os.lstat(pub_dir)` that it is not a link/junction, is a directory, and resolves inside `eval_root`, then **non-recursive `os.rmdir(pub_dir)`** (deletes empty dirs created and recorded by this batch — including one whose first-item post-`mkdir` sync failed — while refusing to delete any unowned colliding content). **Rollback NEVER deletes `run_eval_dir` (or any parent directory such as `evaluations/` or `evaluations/<wf>/`), even when empty.**
- Re-raise `ArtifactStoreError`, or translate `FileExistsError` -> `ArtifactCollisionError` and any other `OSError` -> `ArtifactStorageIOError`.

Return `tuple(published_descriptors)`, preserving exact input descriptor order and canonical `sha256:<64-hex>` on every persisted artifact.

---

### 6.5 Coordinator Integration (`ModelEvaluationCoordinator._execute_and_seal`)

In `src/ai_lifecycle/workflow/evaluation.py`:
1. Update `_execute_and_seal()` to accept `staging: AssignedEvaluationStaging` (instead of raw `(staging_prefix, staging_dir)`), deriving `workflow_id = staging.workflow_id` and `evaluation_run_id = staging.evaluation_run_id` directly from `staging`.
2. Keep existing structural output validation (`isinstance(output, EvaluationOutput)`, `isinstance(output.summary, str)`, `isinstance(output.artifacts, (tuple, list))`, `_validate_metrics_map(output.metrics)`, `detached_output_meta`).
3. **Full structural type check over `output.artifacts` FIRST (preserving `OUTPUT_INVALID` vs `ARTIFACT_INVALID` boundary):**
   ```python
   if not all(isinstance(item, ArtifactDescriptor) for item in output.artifacts):
       return None, EvaluationFailureCode.OUTPUT_INVALID, None
   ```
4. Delegate sealing and verification to `self._artifact_store.publish_evaluation_artifacts(staging, output.artifacts)`:
   ```python
   try:
       sealed_descriptors = self._artifact_store.publish_evaluation_artifacts(
           staging, output.artifacts
       )
   except ArtifactStoreError:
       return None, EvaluationFailureCode.ARTIFACT_INVALID, None
   ```
5. Preserve `Tx1`–`Tx4` transaction boundaries, lock order (`Workflow` before `EvaluationRun`), and sanitized `EvaluationErrorInfo.for_code(...)` diagnostics without change.

---

### 6.6 Direct `os.lstat()` Classification, Explicit `FileNotFoundError` Contract & Exception Translation (`W2A-DR-04`, `W2A-DR-05`)

#### Direct `os.lstat()` Symlink & Junction Classifier (`W2A-DR-04` — Zero `Path.is_symlink()` / `Path.is_junction()` Calls)

In `src/ai_lifecycle/infrastructure/local_artifact_store.py`, W2-A confinement checks **MUST NOT** call `Path.is_symlink()`, `Path.is_junction()`, legacy `_is_link_or_junction()` (`L110`), or legacy `_sync_directory()` (`L193`). On Windows Python 3.12, `Path.is_junction()` delegates to `ntpath.isjunction()`, which catches `OSError` from `os.lstat()` internally and returns `False`, silently hiding `PermissionError` or other I/O errors. Therefore, W2-A inspects **`os.lstat(path)` directly**:

```python
def _is_link_or_junction_stat(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_tag = getattr(info, "st_reparse_tag", 0)
    return reparse_tag in (
        getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
        getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
    )


def _require_not_link_or_junction(
    path: Path,
    message: str,
    *,
    allow_missing: bool,
    missing_error: type[ArtifactStoreError] = ArtifactNotFoundError,
) -> os.stat_result | None:
    try:
        info = os.lstat(path)
    except FileNotFoundError as exc:
        if allow_missing:
            return None
        raise missing_error("Required artifact path does not exist") from exc
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to inspect artifact path via lstat") from exc
    if _is_link_or_junction_stat(info):
        raise ArtifactConfinementError(message)
    return info
```

#### Explicit `FileNotFoundError` (`allow_missing`) Contract per Path Category (`W2A-DR-04`)

| Path Category & Operation | `allow_missing` | `missing_error` | Other `os.lstat` `OSError` | Link / Reparse Tag Result |
| --- | :---: | :---: | :---: | :---: |
| **Pre-creation check before `mkdir`/`os.mkdir`** (ancestor segments & target dir in `_prepare_evaluation_root`, `_prepare_evaluation_dir_chain`, `allocate_evaluation_staging`, Phase 1 `pub_dir`; and pre-publish `final_path` in Phase 1/2) | `True` (returns `None` when absent; target dir/file presence checks raise `ArtifactCollisionError` if non-`None`) | — | `ArtifactStorageIOError` | `ArtifactConfinementError` |
| **Post-creation & existing-parent check on write paths** (newly created dir after `mkdir`/`os.mkdir`, existing `run_staging_dir` / `run_eval_dir` before `os.mkdir`, existing `pub_dir` before Phase 2 publish) | `False` | `ArtifactStorageIOError` | `ArtifactStorageIOError` | `ArtifactConfinementError` |
| **Phase 0 read-only verification** (`_verify_existing_root` segments & `root`, `_resolve_existing_confined_path` segments & staged leaf, staging re-verify dir) | `False` | `ArtifactNotFoundError` | `ArtifactStorageIOError` | `ArtifactConfinementError` |
| **Phase 1 source streaming & Phase 2 published readback** (`_stream_evaluation_file`, `_verify_published_evaluation_file`) | `False` | `ArtifactIntegrityError` | `ArtifactStorageIOError` | `ArtifactConfinementError` |

*(Out-of-W2-A scope: legacy `_is_link_or_junction`, `_sync_directory`, `_ensure_safe_root`, `_resolve_confined_path`, `_stream_file`, `_verify_published_file`, `put`, `get`, `exists`, and `verify` are NOT modified by W2-A, keeping all non-W2-A callers 100% unchanged.)*

#### Mandatory Directory Sync vs Best-Effort Rollback Cleanup (`W2A-DR-04`)

1. **`_sync_directory_required(directory: Path) -> None` (MANDATORY for W2-A durability points):**
   ```python
   def _sync_directory_required(directory: Path) -> None:
       if _is_windows_platform():
           # Windows CRT os.open(dir, os.O_RDONLY) unconditionally raises PermissionError (Errno 13).
           return
       o_rdonly = getattr(os, "O_RDONLY", 0)
       try:
           dir_fd = os.open(directory, o_rdonly)
       except OSError as exc:
           raise ArtifactStorageIOError("Failed to open directory for required sync") from exc
       fsync_failed = False
       try:
           os.fsync(dir_fd)
       except OSError as exc:
           fsync_failed = True
           raise ArtifactStorageIOError("Failed required directory fsync") from exc
       except BaseException:
           fsync_failed = True
           raise
       finally:
           try:
               os.close(dir_fd)
           except OSError as exc:
               if not fsync_failed:
                   raise ArtifactStorageIOError(
                       "Failed to close directory after required sync"
                   ) from exc
   ```
   - Used strictly at mandatory durability points: after `os.mkdir(candidate_path, 0o700)` in `allocate_evaluation_staging()`, after `os.mkdir(pub_dir, 0o700)` in Phase 1, and after POSIX `os.link`/`os.unlink` in Phase 2. Any POSIX `OSError` raises `ArtifactStorageIOError` without letting a `finally:` close error mask a preceding `fsync` failure (`W2A-QA-03`), triggering owned-resource rollback when applicable and mapping to `PREPARATION_FAILED` or `ARTIFACT_INVALID`.
2. **Best-Effort Rollback Cleanup (STRICTLY SEPARATED):**
   - Staging allocation rollback (`created_candidate`), Phase 1/2 rollback (`owned_seal_files`, `published_entries`, `owned_pub_dirs`) verify non-link status via `os.lstat` inside `try ... except OSError: pass`, never call `_sync_directory_required()`, and never touch resources absent from the batch's recorded ownership lists (`W2A-DR-06`).

#### End-to-End Exception Translation Table

| Store Operation / Phase | Syscalls & Helpers Covered | Exception Translation Rule | Coordinator Outcome |
| --- | --- | --- | --- |
| `allocate_evaluation_staging()` | `_prepare_evaluation_root`, `_prepare_evaluation_dir_chain`, `_require_not_link_or_junction` (`os.lstat`), `resolve()`, `mkdir()`, `os.mkdir(..., 0o700)`, `_sync_directory_required` | Non-UUID -> `ArtifactReferenceError`; link/junction/escape/`..`/non-dir collision -> `ArtifactConfinementError`; duplicate `<cid>` -> `ArtifactCollisionError`; **all other `OSError` (`PermissionError`, `NotADirectoryError`, `ENOSPC`, `EIO`) in `os.lstat`/`mkdir`/sync -> `ArtifactStorageIOError`** (rolling back `created_candidate` if created) | `EvaluationRun`: `CREATED -> FAILED`, `Workflow`: `IN_PROGRESS -> FAILED`, `EvaluationFailureCode.PREPARATION_FAILED`, zero plugin call |
| `publish_evaluation_artifacts()` — Staging re-verify & Phase 0 (**read-only, zero `mkdir`**) | `_verify_existing_root`, `_resolve_existing_confined_path`, `_require_not_link_or_junction` (`os.lstat`), `resolve()` | Non-staging ref (`fake://`, direct `local://evaluations/...`, foreign `local://`) / invalid leaf -> `ArtifactReferenceError`; link/junction/escape/`..`/non-dir -> `ArtifactConfinementError`; missing root/staging/staged file -> `ArtifactNotFoundError`; non-regular/bad hash -> `ArtifactIntegrityError`; **`PermissionError` / any other `OSError` in `os.lstat`/`resolve` -> `ArtifactStorageIOError`** (zero writes, never recreates missing root) | `EvaluationRun`: `RUNNING -> FAILED`, `Workflow`: `IN_PROGRESS -> FAILED`, `EvaluationFailureCode.ARTIFACT_INVALID`, zero `EvaluationResult` |
| `publish_evaluation_artifacts()` — Phase 1 & Phase 2 | `_prepare_evaluation_root`, `_prepare_evaluation_dir_chain`, `os.mkdir(pub_dir, 0o700)`, `_sync_directory_required`, `os.open(O_EXCL)`, `_stream_evaluation_file`, `os.fsync`, `os.close`, `_require_not_link_or_junction` (`os.lstat`), `os.rename`, `os.link`, `os.unlink`, `_verify_published_evaluation_file` | Owned-resource-only rollback first, then: `ArtifactStoreError` re-raised; `FileExistsError` -> `ArtifactCollisionError`; **all other `OSError` (`PermissionError`, `ENOSPC`, `EIO`) in `os.lstat`, confinement, sync, or I/O -> `ArtifactStorageIOError`** | `EvaluationRun`: `RUNNING -> FAILED`, `Workflow`: `IN_PROGRESS -> FAILED`, `EvaluationFailureCode.ARTIFACT_INVALID`, zero `EvaluationResult` |

*(Note: `SQLAlchemyError` inside plugin execution remains untouched and propagates as before.)*

---

## 7. Milestones

- [x] **`M1` — Initial Design & Independent Review (`r01`):** Authored initial ExecPlan against baseline `2e17b02`; recorded independent OpenAI Codex review `r01` (`FAIL`, `W2A-DR-01`–`W2A-DR-04`) and captured durable v2 snapshot (`2026-11-24-r01.json`).
- [x] **`M1-R1` — Design Revision Addressing `r01` & Independent Re-Review (`r02`):** Revised ExecPlan addressing `r01`; recorded independent OpenAI Codex re-review `r02` (`FAIL` — `W2A-DR-01` `CLOSED`, `W2A-DR-02` clarified with `W2A-D5` `PENDING`, `W2A-DR-03` & `W2A-DR-04` open, `W2A-DR-05` new) and captured durable v2 snapshot (`2026-11-24-r02.json`).
- [x] **`M1-R2` — Design Revision Addressing `r02` & Independent Re-Review (`r03`):** Revised ExecPlan; recorded independent OpenAI Codex re-review `r03` (`FAIL` — `W2A-DR-03` & `W2A-DR-05` `CLOSED`, `W2A-DR-01` remains `CLOSED`, `W2A-DR-02` clarified with `W2A-D5` `PENDING`, `W2A-DR-04` remains open, `W2A-DR-06` new) and captured durable v2 snapshot (`2026-11-24-r03.json`).
- [x] **`M1-R3` — Design Revision Addressing `r03` & Independent Re-Review (`r04` / `2026-11-25-r01`):** Revised ExecPlan; recorded independent OpenAI Codex re-review `r04` (`FAIL` — `W2A-DR-04` **`CLOSED`**, `W2A-DR-06` sole remaining blocker, `W2A-D5` `PENDING`) and captured durable v2 snapshot (`2026-11-25-r01.json`).
- [x] **`M1-R4` — Design Revision Addressing `r04` & Independent Re-Review (`r05` / `2026-11-25-r02`):** Initialized `seal_fd: int | None = None` and all rollback state strictly before `try:`, removed unowned `run_eval_dir` deletion from rollback, added first-item pre-seal directory-sync failure and `O_EXCL` seal-collision preservation tests; independent OpenAI Codex design re-review `r05` ([2026-11-25-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md), durable snapshot [2026-11-25-r02.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.json)) returned **`PASS`** (`W2A-DR-06` **`CLOSED`**, `0` blocking findings).
- [x] **`W2A-D5` Qualification & Maintainer Decision (`2026-11-25`–`2026-11-26`):** Deployed machine-wide Python 3.12.10 (`C:\Program Files\Python312`), dedicated non-admin Core account `DESKTOP-KA3IVC3\AILifecycleCore`, protected runtime tree `C:\ProgramData\ai-lifecycle-framework\{venv,runtime,artifacts}` (`SETUP_SUCCESS=True`), and completed `AuthzAccessCheck` + 2-account disposable probe (`VERIFY_W2A_D5_SUCCESS=True`). Maintainer explicitly accepted **`W2A-D5`** (preserving the P0 in-process plugin architectural caveat) and granted a bounded **Code Freeze Exception** for `M2`–`M4` offline implementation & verification (`2026-11-26`).
- [x] **`M2` — `LocalArtifactStore` Evaluation Primitives & Unit Tests (`2026-11-26`):** Implemented W2-A private helpers (`_is_link_or_junction_stat`, `_require_not_link_or_junction`, `_is_windows_platform`, `_sync_directory_required`, `_verify_existing_root`, `_resolve_existing_confined_path`, `_prepare_evaluation_root`, `_prepare_evaluation_dir_chain`, `_best_effort_unlink_owned_file`, `_best_effort_rmdir_owned_dir`, `_stream_evaluation_file`, `_verify_published_evaluation_file`, `_seal_source_to_fd`), `AssignedEvaluationStaging`, `_PreparedEvaluationSeal`, `_validate_evaluation_leaf()`, `allocate_evaluation_staging()`, and `publish_evaluation_artifacts()` in `src/ai_lifecycle/infrastructure/local_artifact_store.py` (exported `AssignedEvaluationStaging` in `src/ai_lifecycle/infrastructure/__init__.py`) without altering any non-W2-A callers, and added complete `W2A-DR-01`–`W2A-DR-06` unit tests in `tests/unit/test_local_artifact_store.py`.
- [x] **`M3` — `ModelEvaluationCoordinator` Integration & Tests (`2026-11-26`):** Removed bypassed `_allocate_evaluation_staging()` and legacy `fake://` / direct `local://evaluations/...` branches in `src/ai_lifecycle/workflow/evaluation.py`, routed staging & sealing through `allocate_evaluation_staging()` and `publish_evaluation_artifacts()` with full `isinstance(..., ArtifactDescriptor)` pre-check (`OUTPUT_INVALID` preceding `ARTIFACT_INVALID`), updated detached-session spy and added full regression tests in `tests/unit/test_model_evaluation_coordinator.py`, and added the narrow `publish_evaluation_artifacts` `assert_no_db_locks()` spy in `tests/integration/test_evaluation_and_quality_gate.py`.
- [x] **`M4` — Offline Verification, `r01` Adversarial Audit Remediation (`W2A-QA-01`..`W2A-QA-05`), & Stop at `READY_FOR_REVIEW` (`2026-11-26`):** Remediated all `5` findings from the `r01` adversarial post-implementation audit (`W2A-QA-01` strict `mypy` annotation in `tests/unit/test_model_evaluation_coordinator.py`; `W2A-QA-02` full ExecPlan & `docs/current.md` reconciliation; `W2A-QA-03` no-double-close `seal_fd` & non-masking `_sync_directory_required` close handling; `W2A-QA-04` per-segment `S_ISDIR` check in `_verify_existing_root`; `W2A-QA-05` `str`/`bytes`/`bytearray` descriptor rejection, dedicated Phase 1 `os.lstat` `PermissionError` + edge-case unit tests, and `allocate_evaluation_staging` lock-free spy); executed complete offline verification including Ruff lint & format, live strict `mypy src migrations tests` (`213` source files, exit `0`, **`PASS`**), `alembic heads`, `46` architecture/contract tests, `133` targeted W2-A unit tests, `969` full P0 product unit tests, `git diff --check` across all `8` W2-A paths, preservation SHA-256 checks, `graphify update .`, and `scripts/check_agent_state.py --json`; stopped at **`READY_FOR_REVIEW`** for independent `r02` re-audit (`SECURITY HOLD = ACTIVE`).

---

## 8. Acceptance Criteria / Definition of Done

### 8.1 Offline Acceptance Criteria (Mandatory Before Post-Implementation Review)

| ID | Criterion & Observable Proof |
| --- | --- |
| **`AC-W2A-01`** | **Confined evaluation staging, direct `os.lstat()` error propagation, post-`mkdir` sync ownership & allocation translation (`W2A-DR-02`, `W2A-DR-04`, `W2A-DR-06`):** `LocalArtifactStore.allocate_evaluation_staging()` rejects non-UUID arguments (`ArtifactReferenceError`), `".."` segments, and symlinks/junctions classified directly from `os.lstat()` anywhere in `root`, `staging/`, `<workflow_id>/`, or `<evaluation_run_id>/` **before** calling `mkdir`/`os.mkdir` (`ArtifactConfinementError`, zero directory created outside `root`), creates `<candidate_id>` exclusively with `0o700` (`ArtifactCollisionError` on duplicate `candidate_id`), records `created_candidate = True` immediately after `os.mkdir` before `_sync_directory_required()`, cleans up `candidate_path` if post-`mkdir` sync/check fails (`assert not candidate_path.exists()`), and propagates `PermissionError`/`OSError` injected **at `os.lstat()`** or inside `_sync_directory_required()` cleanly as `ArtifactStorageIOError` (zero calls to `Path.is_symlink()`/`Path.is_junction()`). In `ModelEvaluationCoordinator`, confinement failure or `os.lstat`/sync error during staging allocation records `EvaluationFailureCode.PREPARATION_FAILED` (`EvaluationRunStatus.FAILED`, `WorkflowState.FAILED`, zero plugin invocation). |
| **`AC-W2A-02`** | **Removal of `fake://` in evaluation:** Returning `ArtifactDescriptor(artifact_ref="fake://anything")` (with `artifact_hash=None` or valid `sha256:...`, alone or inside a multi-artifact batch) causes `ModelEvaluationCoordinator` to fail with `EvaluationFailureCode.ARTIFACT_INVALID`, `EvaluationRunStatus.FAILED`, `WorkflowState.FAILED`, zero `EvaluationResult`, and zero files created under `evaluations/`. |
| **`AC-W2A-03`** | **Single-pass exact-bytes hash verification before publish (`W2A-DR-02`):** Returning a staged artifact whose `artifact_hash` mismatches the bytes written into `.seal.<hex>.bin` fails in Phase 1 with `EvaluationFailureCode.ARTIFACT_INVALID` and leaves **zero** published files and **zero** `.seal.*.bin` files under `evaluations/<workflow_id>/<evaluation_run_id>/`. Concurrent file mutation during `_stream_evaluation_file` read raises `ArtifactIntegrityError` (`ARTIFACT_INVALID`) and leaves zero published files. |
| **`AC-W2A-04`** | **Multi-artifact batch atomicity, owned-resource-only Phase 1/2 rollback & pre-initialized state (`W2A-DR-01`, `W2A-DR-04`, `W2A-DR-06`):** (a) Batch `(valid_staged_1, non_descriptor)` returns `EvaluationFailureCode.OUTPUT_INVALID` with zero files published under `evaluations/`. (b) Batch `(valid_staged_1, invalid_item_2)` where `invalid_item_2` fails Phase 0 or Phase 1 (hash mismatch, missing file, symlink/NTFS junction from `os.lstat()`, `fake://...`, direct `local://evaluations/...`, foreign `local://...`, invalid leaf `../x`/`CON`/`.seal.x`/`x.part`, or `PermissionError`/`OSError` injected directly **at `os.lstat`** or inside `_sync_directory_required` across Phase 0/1/2) returns `EvaluationFailureCode.ARTIFACT_INVALID`, transitions `EvaluationRun` & `Workflow` to `FAILED`, and leaves **zero** published files (including `valid_staged_1`) and zero `.seal.*.bin` files under `evaluations/`. (c) **First-item Phase 1 post-`mkdir` sync failure before seal open with pre-existing empty `run_eval_dir` (`W2A-DR-06`):** With an empty `run_eval_dir` (`evaluations/<wf>/<run>`) already present on disk, injecting failure in `_sync_directory_required` on the **first item** right after `os.mkdir(pub_dir, 0o700)` succeeds (strictly *before* any `seal_fd` is opened) preserves the original `ArtifactStorageIOError` without `UnboundLocalError`, transitions `EvaluationRun` & `Workflow` to `FAILED` with `EvaluationFailureCode.ARTIFACT_INVALID` (zero `EvaluationResult`), removes the newly created `pub_dir` (`assert not pub_dir.exists()`), AND **keeps the pre-existing empty `run_eval_dir` intact (`assert run_eval_dir.is_dir()`)**. (d) **Phase 1 `O_EXCL` seal collision (`W2A-DR-06`):** Collision (`FileExistsError`) at `os.open(seal_path, O_CREAT \| O_EXCL)` raises `ArtifactCollisionError` (`ARTIFACT_INVALID`), rolls back earlier batch-owned seals/empty dirs, and **preserves the pre-existing colliding sentinel file at `seal_path` intact** with original bytes. (e) **Post-publish Phase 2 rollback (`W2A-DR-01`, `W2A-DR-04`):** Failure immediately after destination publication succeeds (POSIX `os.unlink(seal_path)` or `_sync_directory_required` raising right after `os.link`, or `_verify_published_evaluation_file` failing right after `os.rename`/`os.link`, or item #2 failing Phase 2) rolls back **only** `owned_seal_files`, `published_entries`, and empty `owned_pub_dirs` while preserving any pre-existing sibling artifact under `evaluations/<wf>/<run>/<prior_pub_id>/prior.json` byte-for-byte, and records `EvaluationFailureCode.ARTIFACT_INVALID`. (f) Valid multi-artifact staged batch `(staged_1, staged_2)` preserves exact descriptor order and records canonical `sha256:` for every item. |
| **`AC-W2A-05`** | **Staging-only ingestion, cross-instance verification (`W2A-DR-03`) & read-only missing-root verification (`W2A-DR-05`):** (a) Direct `local://evaluations/<wf>/<run>/report.json` (raw on disk or via `store1.put()`, tested on `store1` or second `store2 = LocalArtifactStore(root)` instance) is rejected in Phase 0 with `ArtifactReferenceError` (`ARTIFACT_INVALID`, `EvaluationRun` & `Workflow` `FAILED`, zero files written). (b) Artifact sealed via `store1.publish_evaluation_artifacts()` verifies across restarts / second instance `store2` (`store2.exists(ref) is True`, `store2.verify(ref, sealed_hash) is True`, and `False` after tamper). (c) Removing `store.root` before Phase 0 raises `ArtifactNotFoundError` (`ARTIFACT_INVALID`, `EvaluationRun` & `Workflow` `FAILED`, zero `EvaluationResult`) and leaves the filesystem untouched (**`assert not store.root.exists()`**). (d) Wrong workflow/run, traversal (`..`), missing staged file, directory, symlink/junction, non-evaluation area, or `PermissionError` at `os.lstat`/`os.open` fail cleanly with `ARTIFACT_INVALID`. |
| **`AC-W2A-06`** | **Zero-lock detached execution, Protocol parity & non-W2-A preservation (`W2A-DR-04`):** Unit test confirms `0` active DB sessions during `allocate_evaluation_staging`, `verify_capability_snapshot`, `plugin.evaluate`, and `publish_evaluation_artifacts`. `LocalArtifactStore` satisfies `isinstance(store, ArtifactStore)` with unchanged `put()` signature, and all non-W2-A store callers (`put`, `get`, `exists`, `verify` — including `store.exists(missing_ref)` on an uncreated root) preserve exact baseline behavior. |
| **`AC-W2A-07`** | **Static, architecture, contract, and unit verification:** `ruff check`, `ruff format --check`, strict `mypy src migrations tests`, `alembic heads` (`d83e5a17c402`), `tests/architecture` + `tests/contract` (`-W error`), targeted W2-A unit tests, and full P0 product unit suite (`-W error`) all `PASS` offline. |
| **`AC-W2A-08`** | **Preservation & governance hygiene:** Zero edits outside authorized `8`-path W2-A scope (`6` code/test files + this ExecPlan + top W2-A handoff section `L1-71` of `docs/current.md` per `AGENTS.md` State Handoff Policy, with all historical lines of `docs/current.md` below preserved verbatim and `docs/current.md` excluded from future W2-A code commits per Wave 1 / W1-B convention); all legacy non-W2-A `LocalArtifactStore` methods preserve exact AST (`MODIFIED_LEGACY_DEFS: []`); all plugin packages (`primary_cv`, `secondary_detection` `1.0.0`, `secondary_detection_v1_0_1` `1.0.1`, `fake_demo`, `preprocessing_demo`), `artifact_store.py`, `evaluation/schemas.py`, all immutable `r01`–`r05` (`2026-11-24-r01..r03` & `2026-11-25-r01..r02`) review records & snapshots, and the `12` non-handoff pre-existing dirty tracked worktree files preserve exact SHA-256; `git diff --check` on all `8` W2-A paths exits `0`; `python -B scripts/check_agent_state.py --json` returns `PASS` (`0` errors); `.git/index` remains clean (`0` staged, `f429492b...`). |

### 8.2 PostgreSQL-Dependent Verification Criteria (Deferred Until Explicit DB Target Grant)

| ID | Suite / Check | What It Verifies Beyond Offline Unit Tests |
| --- | --- | --- |
| **`PG-W2A-01`** | `tests/integration/test_evaluation_and_quality_gate.py` | Real PostgreSQL `pg_locks` verification (`assert_no_db_locks()`) during `allocate_evaluation_staging`, `publish_evaluation_artifacts`, and `put`, real `SELECT ... FOR UPDATE` lock ordering (`Workflow` -> `EvaluationRun`), real JSONB persistence & round-trip of canonical `sha256:` `artifact_refs` in `evaluation_results`, and concurrent evaluation race constraints. |
| **`PG-W2A-02`** | `tests/integration/test_audit_and_provenance_integration.py`, `tests/integration/test_human_review.py` | End-to-end PostgreSQL persistence of `EvaluationResult` sealed artifacts into `WorkflowProvenanceView`, `AuditEvent`, and downstream `HumanReviewCoordinator` approval/rejection flows. |
| **`PG-W2A-03`** | `tests/e2e/test_p0_lifecycle_scenarios.py`, `tests/e2e/test_api_and_cli_e2e.py`, `alembic current`/`check` | Full API/CLI/DB lifecycle rehearsal and schema-parity check against an explicitly authorized test database target (`d83e5a17c402`). |

---

## 9. Test Strategy

### 9.1 Offline Verification Route & Required Regression Test Cases (Mandatory Before Implementation Review)
Run with `$env:PYTHONDONTWRITEBYTECODE='1'`, `DATABASE_URL` unset, `python -B`, and `pytest -p no:cacheprovider -W error`:

1. `uv run --no-sync python -B -m ruff check src tests migrations scripts`
2. `uv run --no-sync python -B -m ruff format --check src tests migrations scripts`
3. `uv run --no-sync python -B -m mypy src migrations tests`
4. `uv run --no-sync python -B -m alembic heads` (must output single head `d83e5a17c402 (head)`)
5. `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture tests/contract -q`
6. `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/unit/test_local_artifact_store.py tests/unit/test_model_evaluation_coordinator.py tests/unit/test_evaluation_contracts.py tests/unit/test_quality_gate_evaluator.py -q`
   - **Required new/updated unit test matrix for `r01`–`r05` design findings & `r01` post-implementation hardening:**
     - `W2A-DR-01`: (a) Phase 2 failure immediately after destination creation (monkeypatched post-link `os.unlink` error on POSIX path / monkeypatched `_verify_published_evaluation_file` error cross-platform, plus 2-item batch where item #2 fails Phase 2) verifies rollback deletes current-batch target(s) & `.seal` files and **preserves a pre-existing sibling artifact** under `evaluations/<wf>/<run>/<prior_pub_id>/prior.json`; (b) Phase 0/1 failure on item #2 never creates any destination file for item #1.
     - `W2A-DR-02`: Pre-`mkdir` confinement test confirming symlink/junction in `root` or `staging/` fails **before** any directory is created outside `root`; direct `os.lstat` fake stat_result tests (`S_IFLNK` / `IO_REPARSE_TAG_SYMLINK` / `IO_REPARSE_TAG_MOUNT_POINT`) on every segment (`root`, `staging/`, `<wf>/`, `<run>/`, `<cid>/`, staged leaf) so Windows runs exercise all confinement branches without relying on `Path.is_symlink()`/`Path.is_junction()`.
     - `W2A-DR-03` (**two-instance store regression matrix**): (a) pre-existing `local://evaluations/<wf>/<run>/report.json` created by `store1.put(...)` or written raw to disk is **rejected** in `ModelEvaluationCoordinator` using either `store1` or a second `store2 = LocalArtifactStore(root)` instance (`EvaluationFailureCode.ARTIFACT_INVALID`, `EvaluationRun` & `Workflow` `FAILED`, zero files published or re-sealed); (b) positive cross-instance test confirming an artifact staged under `staging_prefix` and published via `store1.publish_evaluation_artifacts()` verifies cleanly under `store2.exists(ref)` / `store2.verify(ref, sealed_hash)` (and fails `verify` if tampered on disk).
     - `W2A-DR-04` (**error injection directly at `os.lstat` & `_sync_directory_required` + non-W2-A regression guard**): (a) inject `PermissionError`/`OSError` **directly at `os.lstat`** (not only helper stubs!) during `allocate_evaluation_staging()` -> verify `ArtifactStorageIOError` is raised (never swallowed, even when Windows NTFS junction checks run) and `ModelEvaluationCoordinator` records `EvaluationFailureCode.PREPARATION_FAILED` (`EvaluationRun` & `Workflow` `FAILED`); (b) inject `PermissionError`/`OSError` **directly at `os.lstat`** and inside `_sync_directory_required` during Phase 0, Phase 1, and Phase 2 of `publish_evaluation_artifacts()` -> verify Phase 2 rollback preserves sibling artifacts, `ArtifactStorageIOError` escapes cleanly, and `ModelEvaluationCoordinator` records `EvaluationFailureCode.ARTIFACT_INVALID` (`EvaluationRun` & `Workflow` `FAILED`, zero `EvaluationResult`); (c) assert existing non-W2-A `LocalArtifactStore` tests (`put`, `get`, `exists`, `verify`) remain unchanged and passing.
     - `W2A-DR-05` (**missing root before Phase 0**): allocate valid `staging`, remove `store.root` via `shutil.rmtree(store.root)` before Phase 0 -> assert `ArtifactNotFoundError`, coordinator records `EvaluationFailureCode.ARTIFACT_INVALID` (`EvaluationRun` & `Workflow` `FAILED`, zero `EvaluationResult`), AND **`assert not store.root.exists()`**.
     - `W2A-DR-06` (**first-item pre-seal post-`mkdir` sync failure with pre-existing empty `run_eval_dir` + `O_EXCL` seal collision**): (a) pre-create empty `run_eval_dir = store.root / "evaluations" / str(wf_id) / str(run_id)`, then inject `ArtifactStorageIOError` / `OSError` in `_sync_directory_required` on the **first item** immediately after `os.mkdir(pub_dir, 0o700)` succeeds (strictly *before* any `seal_fd` is opened; also test post-`mkdir` sync failure after `os.mkdir(candidate_path, 0o700)` in `allocate_evaluation_staging`) -> verify original `ArtifactStorageIOError` is preserved (never masked by `UnboundLocalError`), rollback removes the newly created exclusive directory (`assert not pub_dir.exists()` / `assert not candidate_path.exists()`), **pre-existing empty `run_eval_dir` remains intact (`assert run_eval_dir.is_dir()`)** (and sibling dirs stay untouched when present), and coordinator records `ARTIFACT_INVALID` (`PREPARATION_FAILED` for allocation); (b) trigger `FileExistsError` collision at `os.open(seal_path, O_WRONLY | O_CREAT | O_EXCL | _O_BINARY, 0o600)` with a pre-existing sentinel file at `seal_path` -> verify `ArtifactCollisionError` (`ARTIFACT_INVALID`), any earlier batch-owned seals/empty dirs are rolled back, AND **the pre-existing sentinel file at `seal_path` is preserved untouched with exact original bytes**.
7. Full P0 product unit suite offline (`-p no:cacheprovider -W error`, noting any pre-existing Windows unprivileged symlink skip at `test_local_artifact_store.py:282`).
8. `git diff --check -- src/ai_lifecycle/infrastructure/local_artifact_store.py src/ai_lifecycle/infrastructure/__init__.py src/ai_lifecycle/workflow/evaluation.py tests/unit/test_local_artifact_store.py tests/unit/test_model_evaluation_coordinator.py tests/integration/test_evaluation_and_quality_gate.py docs/plans/checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md docs/current.md`
9. `python -B scripts/check_agent_state.py --json` (`status == "PASS"`, `0` errors) + SHA-256 preservation verification of untouched/protected files and `.git/index`.

### 9.2 Live PostgreSQL Verification (Explicitly `SKIPPED` Offline)
- `tests/integration/test_evaluation_and_quality_gate.py`, `tests/integration/test_audit_and_provenance_integration.py`, `tests/integration/test_human_review.py`, `tests/e2e/test_p0_lifecycle_scenarios.py`, `tests/e2e/test_api_and_cli_e2e.py`, and `alembic current`/`check` MUST remain `SKIPPED` during offline implementation/verification unless the Maintainer separately authorizes an exact PostgreSQL test target per `.agent/PLANS.md`.
- Host limitation: Windows PowerShell execution policy blocks direct launch of `scripts/verify.ps1`, so individual `uv run --no-sync python -B -m ...` commands supply offline evidence.

---

## 10. Migration and Recovery

- **Not applicable (zero schema or migration changes):** `W2-A` adds no Alembic revisions, alters no SQLAlchemy models or constraints, and modifies no plugin package bytes (`1.0.0` and `1.0.1` hashes remain unchanged).
- **Historical Data Preservation:** Any previously persisted `EvaluationResult` rows remain readable and untouched; new evaluation runs record canonical `sha256:<64-hex>` digests for all store-sealed evaluation artifacts.
- **Recovery / Rollback:** Purely code-level revert if ever required; no database downgrade needed.

---

## 11. Risks and Open Questions

1. **Parent-directory write-permission assumption on Windows Python 3.12 / POSIX stdlib (`W2A-DR-02`, Decision `W2A-D5` — ACCEPTED BY MAINTAINER ON `2026-11-26`):** Because Windows Python 3.12 lacks `os.O_NOFOLLOW` (`0`) and `dir_fd` handle-relative APIs in stdlib `os`, path-based confinement relies on host OS permissions protecting `ARTIFACT_ROOT` and Core-owned parent directories (`staging/`, `evaluations/`, `<wf>/`, `<run>/`) against external processes/users. This environmental assumption was qualified on the P0 host (`C:\Program Files\Python312` + `DESKTOP-KA3IVC3\AILifecycleCore` + `C:\ProgramData\ai-lifecycle-framework\{venv,runtime,artifacts}`, `VERIFY_W2A_D5_SUCCESS=True`) and accepted by the Maintainer on `2026-11-26`, explicitly preserving the architectural limit that P0 plugins run **in-process** ([implementation-plan.md](../implementation-plan.md#L437)) so OS directory permissions are NOT an isolation boundary against in-process plugin code.
2. **Mid-Phase 2 rollback boundary (`W2A-DR-01`, `W2A-DR-06`):** Phase 0 and Phase 1 guarantee 100% whole-batch verification before any destination file is created, and strict immediate tracking (`created_candidate`, `owned_pub_dirs`, `owned_seal_files`) guarantees rollback cleans only resources actually created by this batch. Once Phase 2 publishes a file, immediate destination ownership tracking ensures post-link/post-rename failures roll back current-batch files only; if the filesystem itself fails `unlink`/`rmdir` during rollback, cleanup is bounded best-effort.
3. **Windows CRT `os.open(directory, os.O_RDONLY)` constraint (`W2A-DR-04`):** Directly verified on Windows Python 3.12 that `os.open(dir, os.O_RDONLY)` unconditionally raises `PermissionError (Errno 13)`. `_sync_directory_required()` documents Windows (`_is_windows_platform()`) as an explicit platform no-op while strictly raising `ArtifactStorageIOError` on any POSIX `os.open`/`os.fsync` error (covered in unit tests via simulated POSIX sync failures).
4. **Windows symlink creation privilege in tests:** On unprivileged Windows hosts, `os.symlink()` may raise `OSError` (WinError 1314; 1 pre-existing skip at `tests/unit/test_local_artifact_store.py:288`). Deterministic `os.lstat` monkeypatch tests (`S_IFLNK`, `IO_REPARSE_TAG_SYMLINK`, `IO_REPARSE_TAG_MOUNT_POINT`, `PermissionError`) cover every W2-A confinement branch unconditionally on Windows.
5. **Host Windows Smart App Control scope for `mypy` (`2026-11-26`):** On the current host runtime, Windows Smart App Control (`os error 4551`) blocks the locally generated unsigned console-script trampoline `.venv\Scripts\mypy.exe` (hit by `uv run --no-sync mypy` and `scripts/verify.ps1:148`). Although `.venv\Lib\site-packages\mypy\fscache.cp312-win_amd64.pyd` was briefly blocked during the initial `M4` pass (`2026-11-26 00:55:08`), invoking `mypy` via signed `python.exe` (`uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2a_fix_mypy" src migrations tests`) now executes cleanly with zero policy changes or bypasses and **`PASS`**es (`Success: no issues found in 213 source files`, exit `0`).
6. **`Tx3` post-seal DB persistence failure boundary:** If `publish_evaluation_artifacts` succeeds and `Tx3` (`_complete_or_fail_running`) subsequently fails DB persistence (`RESULT_PERSISTENCE_FAILED`), sealed files remain unreferenced on disk just like `ModelTrainingCoordinator` and `SourcePreprocessingCoordinator` (Q1/D1 append-only store semantics).

---

## 12. Decision Log

| ID | Status | Decision & Rationale |
| --- | :---: | --- |
| **`W2A-D1`** | **Accepted (`r05` `PASS`; Implemented `2026-11-26`)** | Own evaluation staging confinement (`AssignedEvaluationStaging`, `allocate_evaluation_staging`) and three-phase batch sealing (`publish_evaluation_artifacts`) inside `LocalArtifactStore` rather than duplicating path/FD/confinement logic in `workflow/evaluation.py`. Keeps `ArtifactStore` Protocol and `LocalArtifactStore.put()` signature unchanged. |
| **`W2A-D2`** | **Accepted (`r05` `PASS`; Implemented `2026-11-26`)** | Remove `fake://` acceptance completely from `ModelEvaluationCoordinator._execute_and_seal()` with **no opt-in flag**, because repository-wide audit at `2e17b02` confirms zero production callers, zero plugins, and zero evaluation tests emit `fake://` evaluation artifacts. |
| **`W2A-D3`** | **Accepted (`W2A-DR-01` `CLOSED` in `r02`; `W2A-DR-06` `CLOSED` in `r05`; Implemented `2026-11-26`)** | Enforce three-phase batch sealing with **pre-`try:` rollback state initialization (`seal_fd: int | None = None`, `eval_root`, ownership lists)** and strict **immediate resource ownership tracking** at every creation step (`created_candidate` after `os.mkdir` in staging allocation; `owned_pub_dirs` after `os.mkdir(pub_dir)` before `_sync_directory_required`; `owned_seal_files` after `os.open(O_EXCL)` succeeds; `published_entries` after `os.rename`/`os.link` before `os.unlink`/`_sync_directory_required`/readback). Rollback cleans **strictly only** recorded batch-owned resources (never removing pre-existing `run_eval_dir` even if empty, and never touching unrecorded colliding files) while preserving the original exception. Check `isinstance(item, ArtifactDescriptor)` across the whole batch before per-item validation so `OUTPUT_INVALID` precedes `ARTIFACT_INVALID`. |
| **`W2A-D4`** | **Accepted (`W2A-DR-03` `CLOSED` in `r03`; Implemented `2026-11-26`)** | Enforce **strict staging-only ingestion** for evaluation artifacts (`LDM-18`): `publish_evaluation_artifacts()` accepts **only** references under `staging.staging_prefix + "/"`, sealing every artifact via Phase 1 + Phase 2 into an exclusive `0o700` `evaluations/<workflow_id>/<evaluation_run_id>/<pub_id>/<leaf>` destination with canonical `sha256:<64-hex>`. All direct `local://evaluations/...` references are rejected with `ArtifactReferenceError` (`ARTIFACT_INVALID`, zero writes). |
| **`W2A-D5`** | **`ACCEPTED BY MAINTAINER` (`2026-11-26`)** | **Parent-directory write-permission trust assumption (`W2A-DR-02`):** Accepted by Maintainer on `2026-11-26` after live P0 host qualification (`C:\Program Files\Python312` NuGet deploy `1,322` files PSF Authenticode `Valid`, dedicated non-admin `DESKTOP-KA3IVC3\AILifecycleCore`, protected `C:\ProgramData\ai-lifecycle-framework\{venv,runtime,artifacts}` `SETUP_SUCCESS=True`, `AuthzAccessCheck` + 2-account disposable probe `VERIFY_W2A_D5_SUCCESS=True`). Explicitly preserves the architectural caveat that P0 plugins execute **in-process** with Core ([implementation-plan.md](../implementation-plan.md#L437)), so host OS directory permissions protect against external processes/users only and do not create an OS isolation boundary against in-process plugin code. |
| **`W2A-D6`** | **Accepted (`W2A-DR-05` `CLOSED` in `r03`; `W2A-DR-04` `CLOSED` in `r04`; Implemented `2026-11-26`)** | Isolate W2-A confinement, mandatory sync, and read-only Phase 0 root verification in dedicated private W2-A helpers without altering any non-W2-A callers: (1) `_require_not_link_or_junction()` classifies symlinks/junctions directly from `os.lstat()` (zero `Path.is_symlink()` / `Path.is_junction()` calls, avoiding `ntpath.isjunction()` `OSError` swallowing), handling `FileNotFoundError` strictly per explicit `allow_missing` contract and raising `ArtifactStorageIOError` on all other `OSError`s; (2) `_sync_directory_required()` runs mandatory POSIX `os.open`/`os.fsync` separated from best-effort rollback cleanup; (3) `_verify_existing_root()` and `_resolve_existing_confined_path()` remain strictly read-only (zero `mkdir`) in Phase 0, while legacy `put`/`get`/`exists`/`verify` paths remain completely untouched. |

---

## 13. Progress Log & Surprises / Discoveries

### Progress
- `2026-11-24` — Completed read-only audit of `evaluation.py`, `local_artifact_store.py`, `evaluation/contracts.py`, demo plugins, and all evaluation/store tests against baseline `2e17b02`; authored initial ExecPlan (`54,924` B, SHA-256 `b4ba9c5569ec6436ed59f779475dce480c6564a1037e3e4dc4a8ad870bfa8aea`).
- `2026-11-24` — Recorded external independent OpenAI Codex design review `r01` (`FAIL`, `W2A-DR-01`–`W2A-DR-04`) at [2026-11-24-r01.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.md) and captured durable v2 snapshot at [2026-11-24-r01.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.json).
- `2026-11-24` — Revised ExecPlan (`M1-R1`, `79,748` B, SHA-256 `81ede13198ecfd831f2bff544185bf45c4778cdf2732ae540e43da757a205893`); recorded external independent OpenAI Codex re-review `r02` (`FAIL` — `W2A-DR-01` `CLOSED`, `W2A-D5` `PENDING`, `W2A-DR-03` & `W2A-DR-04` open, `W2A-DR-05` new) at [2026-11-24-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.md) and captured durable v2 snapshot at [2026-11-24-r02.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.json).
- `2026-11-24` — Revised ExecPlan (`M1-R2`, `94,441` B, SHA-256 `4ef7fba6a03aec45573d09fd6b6cb8884d22f7e116a72084b414228c8b3b1fe1`); recorded external independent OpenAI Codex re-review `r03` (`FAIL` — `W2A-DR-03` & `W2A-DR-05` **`CLOSED`**, `W2A-DR-01` remains `CLOSED`, `W2A-D5` **`PENDING`**, `W2A-DR-04` remains open, `W2A-DR-06` new) at [2026-11-24-r03.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.md) and captured durable v2 snapshot at [2026-11-24-r03.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.json).
- `2026-11-24` — Revised ExecPlan (`M1-R3`, `104,297` B, SHA-256 `74a6586f08043506a8f928315914c02c65a70797807c1f4bd5137b148755a1b8`); recorded external independent OpenAI Codex re-review `r04` (`FAIL` — `W2A-DR-04` **`CLOSED`**, `W2A-DR-06` sole remaining blocker, `W2A-D5` **`PENDING`**) at [2026-11-25-r01.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.md) and captured durable v2 snapshot at [2026-11-25-r01.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.json).
- `2026-11-25` — Revised ExecPlan (`M1-R4`, `107,850` B, SHA-256 `b3ac9126f5098f4add0b3193f984d4057b2b4f124e47756846de4f2b83bb69ea`); recorded external independent OpenAI Codex re-review `r05` (**`PASS`**, `W2A-DR-06` **`CLOSED`**, `0` blocking findings) at [2026-11-25-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md) and durable v2 snapshot at [2026-11-25-r02.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.json).
- `2026-11-25`–`2026-11-26` — Completed P0 host qualification for `W2A-D5` (machine-wide Python 3.12.10 x64 at `C:\Program Files\Python312`, dedicated standard user `DESKTOP-KA3IVC3\AILifecycleCore`, protected `C:\ProgramData\ai-lifecycle-framework\{venv,runtime,artifacts}` `SETUP_SUCCESS=True`, `AuthzAccessCheck` + 2-account disposable probe `VERIFY_W2A_D5_SUCCESS=True`); Maintainer accepted `W2A-D5` and granted a bounded Code Freeze Exception for `M2`–`M4`.
- `2026-11-26` — Implemented `M2` (`LocalArtifactStore` W2-A helpers/primitives & `AssignedEvaluationStaging` export), `M3` (`ModelEvaluationCoordinator` confined staging + batch sealing + `fake://`/direct-`local://evaluations/...` removal + narrow integration lock-free spy), and initial `M4` offline verification.
- `2026-11-26` — Independent adversarial post-implementation audit `r01` identified `2` blocking findings (`W2A-QA-01` `mypy` typing error at `tests/unit/test_model_evaluation_coordinator.py:1918`; `W2A-QA-02` stale `M1-R4` ExecPlan & `mypy` prose) and `3` non-blocking hardening findings (`W2A-QA-03`..`W2A-QA-05`). Remediated all `5` findings cleanly inside the authorized `8`-path W2-A scope, re-ran full offline verification including live strict `mypy` **`PASS`** (`213` source files, exit `0`), `ruff check` / `ruff format --check`, `alembic heads`, `46` architecture/contract tests, `133` targeted W2-A unit tests, `969` full `33`-file P0 product unit tests, `git diff --check`, preservation SHA-256 checks, `graphify update .`, and `scripts/check_agent_state.py --json` (`PASS`, `0` errors), and stopped at **`READY_FOR_REVIEW`** for independent `r02` re-audit.

### Surprises & Discoveries
1. **Zero `local://evaluations/...` or `fake://` callers across baseline `2e17b02`:** Confirmed and accepted in `r03` (`W2A-DR-03` closed).
2. **`Path.is_junction()` swallows `OSError` on Windows Python 3.12 (`r03`/`r04` / `W2A-DR-04` closed):** Resolved via direct `os.lstat(path)` inspection using `stat.S_ISLNK` and `st_reparse_tag` (`IO_REPARSE_TAG_SYMLINK = 0xa000000c`, `IO_REPARSE_TAG_MOUNT_POINT = 0xa0000003`); unit tests guard `Path.is_symlink` and `Path.is_junction` with `AssertionError` to enforce zero calls inside W2-A paths.
3. **Phase 1 early sync-failure `UnboundLocalError` and unowned `run_eval_dir` deletion (`r04`/`r05` / `W2A-DR-06` closed):** Pre-`try:` state initialization and strict owned-resource-only cleanup close both gaps cleanly; verified by unit tests in both `test_local_artifact_store.py` and `test_model_evaluation_coordinator.py`.
4. **Python 3.12 `pathlib.Path` dynamic `os.name` check in Windows unit tests:** Monkeypatching global `os.name = "posix"` on Windows breaks `Path(...)` instantiation (`NotImplementedError: cannot instantiate 'PosixPath' on your system`). Isolating platform branching behind private `_is_windows_platform() -> bool: return os.name == "nt"` keeps runtime behavior 100% identical while allowing Windows unit tests to deterministically cover POSIX `os.link`/`os.unlink`/`_sync_directory_required` paths.
5. **Host Windows Smart App Control behavior for `mypy` (`2026-11-26`):** Smart App Control (`os error 4551`) continues to block only the locally generated unsigned `.venv\Scripts\mypy.exe` trampoline launcher (hit by `uv run --no-sync mypy` and `scripts/verify.ps1:148`). After initial ISG resolution of `fscache.cp312-win_amd64.pyd`, `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2a_fix_mypy" src migrations tests` runs cleanly under signed `python.exe` with zero bypasses and **`PASS`**es (`213` source files, exit `0`).

---

## 14. Verification Results

### 14.1 Executed Offline Checks (`2026-11-26` Post-`r01` Remediation, `PYTHONDONTWRITEBYTECODE=1`, `DATABASE_URL` unset)

| Check | Exact Command | Result | Details |
| --- | --- | :---: | --- |
| **Ruff Lint** | `uv run --no-sync python -B -m ruff check src tests migrations scripts` | **PASS** | Exit `0` (`All checks passed!`) |
| **Ruff Format** | `uv run --no-sync python -B -m ruff format --check src tests migrations scripts` | **PASS** | Exit `0` (`224 files already formatted`) |
| **Strict Mypy (`python -m mypy`)** | `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2a_fix_mypy" src migrations tests` | **PASS** | Exit `0` (`Success: no issues found in 213 source files`; note direct `.venv\Scripts\mypy.exe` trampoline via `uv run --no-sync mypy` remains blocked by Windows Smart App Control `os error 4551`) |
| **Alembic Heads** | `uv run --no-sync python -B -m alembic heads` | **PASS** | Exit `0` (single head `d83e5a17c402 (head)`) |
| **Architecture & Contract** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture tests/contract -q` | **PASS** | Exit `0` (`46 passed`, `0` skipped) |
| **Targeted W2-A Unit** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/unit/test_local_artifact_store.py tests/unit/test_model_evaluation_coordinator.py tests/unit/test_evaluation_contracts.py tests/unit/test_quality_gate_evaluator.py -q` | **PASS** | Exit `0` (`133 passed, 1 skipped` — pre-existing unprivileged Windows symlink skip at `test_local_artifact_store.py:288`) |
| **Full P0 Product Unit Suite (`33` files)** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error <33 P0 unit test files> -q` | **PASS** | Exit `0` (`969 passed, 1 skipped` — same pre-existing unprivileged Windows symlink skip at `test_local_artifact_store.py:288`) |
| **Whitespace / Patch Check** | `git diff --check -- <all 8 W2-A paths>` | **PASS** | Exit `0` (`0` whitespace issues across all `8` W2-A files) |
| **Governance State Checker** | `uv run --no-sync python -B scripts/check_agent_state.py --json` | **PASS** | Exit `0` (`status: "PASS"`, `0` errors, `112` snapshots verified including immutable `r01`–`r05`) |
| **Knowledge Graph Refresh** | `graphify update .` | **PASS** | Exit `0` (AST graph refreshed after final code edits) |
| **Live PostgreSQL Integration / E2E / Alembic DB** | `tests/integration/*`, `tests/e2e/*`, `alembic current`/`check` | **SKIPPED** | Offline scope (`DATABASE_URL` unset; zero PostgreSQL connections attempted) |
| **PowerShell Runner (`verify.ps1`)** | `& .\scripts\verify.ps1` | **SKIPPED / BLOCKED** | Host PowerShell execution policy blocks direct launch of `scripts/verify.ps1` (and `verify.ps1:148` calls blocked `.venv\Scripts\mypy.exe`); all offline commands executed directly via signed `python -B -m ...` above |

### 14.2 Implemented W2-A Subject Manifest (Code & Test Files, Post-`r01` Remediation)

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `src/ai_lifecycle/infrastructure/local_artifact_store.py` | 65,552 | `59a0384efe9d2863ed5855b32e3def9cbeb8eca517555d19649db52b48505d91` |
| `src/ai_lifecycle/infrastructure/__init__.py` | 801 | `c2f48a45da1264e76923ae6ff480cb2edd094e435c2fa9f55eb22314c229ef40` |
| `src/ai_lifecycle/workflow/evaluation.py` | 46,678 | `ad47871aff2638ad8a8216fba3822a03d5d6ef091d32ae508d64d2711d115b56` |
| `tests/unit/test_local_artifact_store.py` | 45,257 | `fe3dc5be8cf8d65b21e6aa1dcaa343769702704e2969f90e86a4defc5e0041c4` |
| `tests/unit/test_model_evaluation_coordinator.py` | 102,763 | `7de82b7df70a074895a7df620588219c7cddd1bd0db00d36b1cecfd9187b8138` |
| `tests/integration/test_evaluation_and_quality_gate.py` | 29,595 | `4a8d898662bdba705255b8732cc2ea9e156b1d72350e1ac634f4e0a44886d868` |

*(Documentation subjects completing the `8`-path W2-A working-tree surface: this ExecPlan `docs/plans/checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md` and the top W2-A handoff section `L1-71` of `docs/current.md`, which is a working-tree state handoff excluded from future W2-A code commits per Wave 1 / W1-B convention.)*

### 14.3 Preservation & Governance Evidence (`2026-11-26`)
- **Zero Legacy AST Modification (`LocalArtifactStore`):** AST comparison against `HEAD:src/ai_lifecycle/infrastructure/local_artifact_store.py` confirms `MODIFIED_LEGACY_DEFS: []` and `REMOVED_LEGACY_DEFS: []` (`put`/`get`/`exists`/`verify`/`_is_link_or_junction`/`_sync_directory`/`_ensure_safe_root`/`_resolve_confined_path`/`_stream_file`/`_verify_published_file`/`_seal_and_publish`/`allocate_preprocessing_staging`/`publish_prepared_artifact` all 100% unchanged).
- **Immutable Design Reviews & Snapshots (`r01`–`r05`):** All `5` review records (`2026-11-24-r01..r03.md`, `2026-11-25-r01..r02.md`) and all `5` durable snapshots (`*.json`) verified `MATCH=True` byte-for-byte (`scripts/check_agent_state.py --json`: `PASS`, `112` snapshots verified, `0` errors).
- **Protected Core & Plugin Packages:** `artifact_store.py` (`a9b270cc...`), `evaluation/schemas.py` (`ea086ab3...`), `primary_cv` (`sha256:43cd33c3...`), `secondary_detection` `1.0.0` (`sha256:818a8d90...`), `secondary_detection_v1_0_1` `1.0.1` (`sha256:1cc77b75...`), `fake_demo` (`sha256:4da1328a...`), `preprocessing_demo` (`sha256:915d2310...`), and the `12` non-handoff pre-existing dirty tracked files all preserved byte-for-byte.
- **Git Boundary:** `HEAD = 2e17b02e195729d3ff23b7c624d6584c0ffa5691`, `.git/index` clean (`0` staged, SHA-256 `f429492b64deccfd4a4e63f3e4349328873e5839779485caad0ecc56bd2e7bb4`), `git remote -v` empty (`SECURITY HOLD = ACTIVE`).

---

## 15. Review and Approval Status

- **Initial Design Review (`r01`):** [2026-11-24-r01.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.md) — **`FAIL`** (`W2A-DR-01`–`W2A-DR-04`; durable snapshot [2026-11-24-r01.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.json) preserved in `archived` state).
- **Design Re-Review (`r02`):** [2026-11-24-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.md) — **`FAIL`** (`W2A-DR-01` `CLOSED`; durable snapshot [2026-11-24-r02.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.json) preserved in `archived` state).
- **Design Re-Review (`r03`):** [2026-11-24-r03.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.md) — **`FAIL`** (`W2A-DR-03` & `W2A-DR-05` `CLOSED`; durable snapshot [2026-11-24-r03.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.json) preserved in `archived` state).
- **Design Re-Review (`r04`):** [2026-11-25-r01.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.md) — **`FAIL`** (`W2A-DR-04` **`CLOSED`**; `W2A-DR-06` sole remaining blocker; durable snapshot [2026-11-25-r01.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.json) preserved in `archived` state).
- **Design Re-Review (`r05`):** [2026-11-25-r02.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md) — **`PASS`** (`W2A-DR-06` **`CLOSED`**, `0` blocking findings; durable snapshot [2026-11-25-r02.json](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.json) preserved byte-for-byte).
- **Maintainer Decision `W2A-D5`:** **`ACCEPTED BY MAINTAINER` (`2026-11-26`)** (with live P0 host qualification `VERIFY_W2A_D5_SUCCESS=True` and explicit P0 in-process plugin caveat).
- **Code Freeze Exception (Implementation `M2`–`M4`):** **`GRANTED BY MAINTAINER` (`2026-11-26`)** (strictly bounded to W2-A `M2`–`M4` offline scope).
- **Post-Implementation Independent Review:** **`PENDING`** (**`READY_FOR_REVIEW`** — all `5` `r01` adversarial audit findings `W2A-QA-01`..`W2A-QA-05` remediated and verified offline with strict `mypy` **`PASS`** across `213` source files; awaiting independent `r02` re-audit and formal review recording).
- **Human Acceptance / Local Git Recording:** **`NOT STARTED`** (`SECURITY HOLD = ACTIVE`; zero staging/commit/push).

---

## 16. Final Handoff / Next Action & Outcomes / Retrospective

- **Achieved (`M2`–`M4` + `r01` Audit Remediation, `2026-11-26`):** Recorded `r05` `PASS`, `W2A-D5` Maintainer acceptance, and Code Freeze Exception; implemented confined evaluation staging (`AssignedEvaluationStaging`, `allocate_evaluation_staging`) and three-phase single-pass batch sealing (`publish_evaluation_artifacts`) in `LocalArtifactStore` without touching any legacy non-W2-A methods; integrated `ModelEvaluationCoordinator` eliminating `fake://` and direct `local://evaluations/...` bypasses; remediated all `5` `r01` audit findings (`W2A-QA-01`..`W2A-QA-05`) including strict `mypy` annotation, `seal_fd` no-double-close, non-masking `_sync_directory_required` close handling, intermediate `S_ISDIR` root verification, explicit `str`/`bytes`/`bytearray` descriptor rejection, expanded store/coordinator unit tests, `allocate_evaluation_staging` lock-free integration spy, and full ExecPlan/`docs/current.md` reconciliation; verified offline (`ruff check`, `ruff format --check`, live strict `mypy` `PASS` across `213` source files, `alembic heads`, `46` architecture/contract tests, `133` targeted unit tests, `969` P0 unit tests, `git diff --check`, preservation SHA-256 checks, `graphify update .`, and `scripts/check_agent_state.py --json`), with live PostgreSQL suites `SKIPPED` offline.
- **Next Action:** Hand off the `7`-file W2-A implementation package (`6` code/test files + this updated ExecPlan, alongside the `docs/current.md` top W2-A working-tree state handoff excluded from future code commits per Wave 1 / W1-B convention) for **independent read-only post-implementation re-review (`r02`)** and subsequent separate formal review recording. Do not self-approve, stage, commit, or publish (`SECURITY HOLD = ACTIVE`).
- **Outcomes & Retrospective:** Strict separation of W2-A direct-`os.lstat()` helpers from legacy store callers, pre-`try:` rollback initialization, owned-resource-only cleanup, and disciplined `r01` adversarial audit remediation produced a clean implementation passing strict `mypy` across all `213` source files, `969` P0 product unit tests, and `46` architecture/contract tests with zero regressions and zero churn in unrelated modules.
