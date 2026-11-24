# Checkpoint ExecPlan — P0 Post-Freeze Remediation Wave 1: CORE-01 Review Task Creation Guard Hardening & Demo/Testing Documentation Reconciliation

- **Checkpoint Identifier:** `checkpoint-p0-wave1-core01-doc-reconciliation`
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`), [ADR 0005](../adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03`), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), and Maintainer Wave 1 Narrow Code Freeze Exception Grant (`2026-11-23`)
- **Active Scope:** `W1-A` (`CORE-01`) + `W1-C` (`DOC-01` / `GOV-02` hunk-by-hunk reconciliation of `README.md`, `docs/demo-guide.md`, and `docs/testing.md`)
- **Status:** `READY_FOR_RE_REVIEW` (`W1-A` and `W1-C` implemented and verified offline; Independent Review `2026-11-23-r01` `FAIL` findings `W1-IR-01` and `W1-IR-02` remediated and re-verified offline; awaiting fresh independent re-review; `W1-B` held for design revision; live-DB checks `SKIPPED`; human acceptance pending; Git staging/commit unauthorized; `SECURITY HOLD = ACTIVE`)

---

## Definition of Ready Resolution (8 Elements per `docs/agent/task_execution_contract.md`)

| # | Element | Resolved Authoritative Evidence |
| --- | --- | --- |
| 1 | **Objective / expected outcome** | (1) Close `CORE-01` in `src/ai_lifecycle/workflow/review.py` so pre-check / prerequisite query exceptions in `HumanReviewCoordinator.create_review_task_after_pass()` never enter failure-recovery `Tx2` (`_record_task_creation_failure()`), and harden `_record_task_creation_failure()` with defense-in-depth initiating-owner and `QualityGateResult(decision=PASS)` / duplicate-`ReviewTask` checks plus offline unit tests in `tests/unit/test_human_review_coordinator.py`. (2) Reconcile `README.md`, `docs/demo-guide.md`, and `docs/testing.md` between `HEAD` (`ed88a2249cfcbe486bb068441f64052263a6949d`) and the working tree so 100% of [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md) setup/demo reliability fixes (including `Wait-DemoResource`) and [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md) Windows GCS deferral documentation are preserved while porting factually verified code-accuracy corrections from the working tree. |
| 2 | **Authoritative requirements** | [Workflow State Model](../workflow-state-model.md) §§6.2, 8.2 (`WSM-15`: atomic `ReviewTask` creation + `WAITING_FOR_REVIEW`, or recovery `FAILED` only on actual `ReviewTask` creation failure after `QualityGateDecision.PASS`), [Module Interface Design](../module-interface-design.md) §§8–11, [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), and the Maintainer Wave 1 Narrow Code Freeze Exception Grant (`2026-11-23`). |
| 3 | **Change boundary and exclusions** | **Strictly limited to 6 repository files:** `docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md` (new), `src/ai_lifecycle/workflow/review.py`, `tests/unit/test_human_review_coordinator.py`, `README.md`, `docs/demo-guide.md`, and `docs/testing.md`. **Exclusions:** `W1-B` (`PLG-01` versioned release `1.0.1` of `secondary_detection`) is held pending design revision; `CORE-02` and `PLG-02` are deferred to Wave 2; all other 13 dirty tracked files and all untracked M3/governance files remain untouched; zero DB connections; zero Git index/commit mutations. |
| 4 | **Behavioral invariants / functional requirements** | `HumanReviewCoordinator.create_review_task_after_pass()` must enforce `Role.ML_ENGINEER`, `workflow.initiated_by == actor.actor_id`, `workflow.state == WorkflowState.IN_PROGRESS`, `EvaluationRunStatus.SUCCEEDED`, committed `EvaluationResult`, committed `QualityGateResult` with `decision == QualityGateDecision.PASS`, and absence of an existing `ReviewTask` **before** arming `prereqs_verified = True`; both `Tx1` and `Tx2` lock `Workflow` first via `get_for_update()`; `Tx2` (`_record_task_creation_failure`) re-verifies ownership, `IN_PROGRESS`, `PASS` `QualityGateResult`, and absence of `ReviewTask` before transitioning to `WorkflowState.FAILED` (`stage="REVIEW_TASK_CREATION"`, `code=ReviewTaskFailureCode.CREATION_FAILED`). Documentation must retain `secondary-bbox-detector` at version `1.0.0` and preserve 1 `function Wait-DemoResource` definition + 4 calls (`5` occurrences total) in `docs/demo-guide.md`. |
| 5 | **Preconditions, dependencies and authorization boundary** | Phase 1 and Phase 1b read-only audits completed; pre-Wave-1 working-tree backups of `README.md`, `docs/demo-guide.md`, and `docs/testing.md` plus a 24-file SHA-256 preflight manifest are captured in an external scratch directory prior to any repository file write; Maintainer explicitly granted the narrow Code Freeze Exception on `2026-11-23` for `W1-A` and `W1-C` only. |
| 6 | **Acceptance criteria** | All existing 11 unit tests + 3 new regression unit tests in `tests/unit/test_human_review_coordinator.py` and all orchestrator unit tests in `tests/unit/test_workflow_orchestrator_and_stage.py` pass offline; Ruff lint, Ruff format, and `mypy` pass on `W1-A` files; all 26 `README.md` hunks, 28 `docs/demo-guide.md` hunks, and 11 `docs/testing.md` hunks are reconciled per the verified hunk matrix; `Wait-DemoResource` appears 5 times (1 definition + 4 calls) in `docs/demo-guide.md`; `git diff --check` and `GOV-WS-001` byte hygiene pass on all 6 Wave 1 files; non-Wave-1 file SHA-256 digests and `.git/index` (`0` staged) remain unchanged. |
| 7 | **Verification route** | Offline, database-free verification (`DATABASE_URL` unset, `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider -W error`): targeted `ruff check`, `ruff format --check`, `mypy`, offline `pytest` unit/contract/architecture suites, `git diff --check`, and preflight vs postflight SHA-256 invariant check. Database-backed integration/E2E checks are explicitly reported as `SKIPPED (no live DB target authorized)`. |
| 8 | **Review / completion requirements** | Independent verification by Wave 1 verifier (`@verifier-w1`) confirming code, tests, hunk reconciliation, byte hygiene, and untouched-file SHA-256 preservation before reporting `IMPLEMENTED` + `VERIFIED (offline)` / `READY_FOR_REVIEW` to the Maintainer. Human acceptance and Git staging/commit remain separate gates (`SECURITY HOLD = ACTIVE`). |

---

## 1. Objective and Motivation

Following the Phase 1 and Phase 1b offline audit of the repository at `HEAD` (`ed88a2249cfcbe486bb068441f64052263a6949d`), two bounded defects were authorized by the Maintainer (`2026-11-23`) for immediate remediation under a narrow Code Freeze Exception (`Wave 1`):

1. **`W1-A` (`CORE-01` — `HumanReviewCoordinator` failure-recovery guard hardening in `src/ai_lifecycle/workflow/review.py`):**
   - In `HumanReviewCoordinator.create_review_task_after_pass()`, the broad `try ... except (HumanReviewError, SQLAlchemyError, Exception):` block wraps the initial `Tx1` session/lock acquisition and prerequisite queries (`lines 157–196`) in addition to `HumanReviewCommandService(session).create_review_task(...)` (`lines 198–223`).
   - Furthermore, recovery `Tx2` (`_record_task_creation_failure()`, `lines 235–277`) checks only `workflow is None` and `workflow.state is not WorkflowState.IN_PROGRESS`, omitting both `workflow.initiated_by != actor.actor_id` (`WorkflowOwnershipError`) and verification that the workflow actually holds a committed `QualityGateResult` with `decision == QualityGateDecision.PASS` (and no existing `ReviewTask`).
   - Consequently, if a direct caller invokes `create_review_task_after_pass()` and a transient `SQLAlchemyError` (or unexpected query exception) occurs during `get_for_update()` or prerequisite reads in `Tx1`, control enters `_record_task_creation_failure()` (`Tx2`) and transitions an `IN_PROGRESS` workflow to `WorkflowState.FAILED` (`code=REVIEW_TASK_CREATION_FAILED`) even when the caller is not the initiating owner or the workflow never passed the quality gate.
2. **`W1-C` (`DOC-01` / `GOV-02` — Hunk-by-hunk reconciliation of `README.md`, `docs/demo-guide.md`, and `docs/testing.md`):**
   - The working tree contains unstaged edits to `README.md` (`29,482` bytes), `docs/demo-guide.md` (`36,957` bytes), and `docs/testing.md` (`22,438` bytes) with older timestamps (`2026-11-20 23:18–23:20`) that predate the committed `ed88a22` (`2026-11-21`) hardening accepted in [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md).
   - Simply checking out `HEAD` would discard factually verified code-accuracy corrections in the working tree (such as 15-field `WorkflowProvenanceView`/`ModelProvenanceView`/`ReviewDecisionProvenanceView` descriptions, accurate `ValidationResult(valid=true)`, `PreprocessingStatus.SUCCEEDED`, `TrainingRunStatus.SUCCEEDED`, `QualityGateDecision.PASS`, `ReviewTaskStatus.COMPLETED` field labels, portable `python -m uvicorn` invocation, and removal of hardcoded `postgres:postgres` / `127.0.0.1` server-address claims in `docs/testing.md`).
   - Conversely, keeping the raw working tree would overwrite `ed88a22`'s accepted [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md) fixes, including the isolated `$composeProject` / `$demoPort = 55433` / random password setup in `README.md`, the `pg_isready` TCP readiness loop, the `$corruptCase` JSON + non-fabrication provenance check in `docs/demo-guide.md` §5.3, `docker compose -p $composeProject stop db` in §6.3, and **`function Wait-DemoResource` plus its 4 readiness calls** in `docs/demo-guide.md` §6.2 (which prevent the live HTTP 404 `DatasetVersionNotFoundError` race condition).
   - Wave 1 (`W1-C`) deterministically merges both sets of improvements across all 26 `README.md` hunks, 28 `docs/demo-guide.md` hunks, and 11 `docs/testing.md` hunks.

---

## 2. Baseline and Initial State

- **Git HEAD:** `ed88a2249cfcbe486bb068441f64052263a6949d` on `main`.
- **Git Index (`.git/index`):** Clean (`git diff --cached` is empty; `0` staged paths).
- **Pre-Wave-1 Unstaged Modified Tracked Files (16 total):**
  1. `README.md` (`HEAD`: `29,518` B, SHA-256 `fda5c69c0d2c2b600f3fdcf69098c9dfa0f553356315caac3df60c7e932044e3`; Worktree before Wave 1: `29,482` B, SHA-256 `5d465df4f963cceaafdb3b2468010b024cc4b3ef2c889c4b6749b7a3321f8b9c`)
  2. `docs/demo-guide.md` (`HEAD`: `39,722` B, SHA-256 `9e67eb16f29fc2ff8b5d66eac241bfc6a930d98cae81a73d120bf43b50dac2c0`; Worktree before Wave 1: `36,957` B, SHA-256 `64483aadf527924b9f73ba392ad0a1da60993aca7d3ae2497a30fc1142fe29f2`)
  3. `docs/testing.md` (`HEAD`: `22,042` B, SHA-256 `af91d81686214b1d4e74d037259020ed6fbfac645f066c1acd8c0dc78fab0317`; Worktree before Wave 1: `22,438` B, SHA-256 `95085df99c14e6d5ead12d4d2164ba3431d3929e98b8d5bbf8d4d3b3c9a676bd`)
  4. `docs/agent/continuous_execution.md` (`27,709` B, SHA-256 `72ac6fcab5cea1c587164695cfe2e1ae2c23a5babb8c398c3e4ab04608fdb341` — protected/untouched)
  5. `docs/agent/review_loop.md` (`15,221` B, SHA-256 `78b13b7162ca58a043e5e0aa9efa9b54f944e4c5efcc83b962829b70420bebce` — protected/untouched)
  6. `docs/current.md` (`353,228` B, SHA-256 `1effd74121296f11d0a8a5bc48cebb15e5bea369723431dcd66df4d8831e36be` — protected/untouched)
  7. `docs/plans/checkpoint-4.2b-cloud-artifactstore.md` (`45,408` B, SHA-256 `c0d05523a6e31a0e1fe03fcd423a58ecc5c4f543e3a154c44a51ce97eb303273` — protected/untouched)
  8. `docs/plans/checkpoint-wp05-hardening-demo-report.md` (`21,519` B, SHA-256 `60e611b39d3dbbcca4810acd58be586c9a1f9772d60471cf7c037dc6492771df` — protected/untouched)
  9. `docs/plans/git-recording-evidence-retention.md` (`62,580` B, SHA-256 `926b8072c551ec3aa19a13a42633d06d31be403893edc7d177a0c9bf0591adba` — protected/untouched)
  10. `pyproject.toml` (`1,371` B, SHA-256 `7b6adb41e43ccc00fadcb0a2a5f4db1abb4ca7f8d4b57a5a7884d14d6353bb5b` — protected/untouched)
  11. `scripts/check_agent_state.py` (`33,378` B, SHA-256 `2b8faf558bbf8cb414ca8245b37c44b9cb324bc623a9f1e8ad379e3acefc3fd1` — protected/untouched)
  12. `scripts/verify.ps1` (`14,265` B, SHA-256 `6cd7f5af9d4bbe42eee50e9276871976868ef1895e377b15ae8a0a626665499a` — protected/untouched)
  13. `tests/unit/test_agent_state.py` (`20,938` B, SHA-256 `76a0b01ee9cfd16f565737c9ce25daa6186e388c8f299c1dfdfbc970c73eb329` — protected/untouched)
  14. `tests/unit/test_cloud_artifact_restart_fixture.py` (`13,999` B, SHA-256 `04c0bcabdf23fbc427d77eedaa5c6f6df67b1254b4633052808e48c23df362cc` — protected/untouched)
  15. `tests/unit/test_exact_candidate.py` (`17,784` B, SHA-256 `73acc40f963132e3f6bd0e3bfcaa7a987fee655f0ab808635f92585e7a518795` — protected/untouched)
  16. `uv.lock` (`103,560` B, SHA-256 `42e27fb9b3fd8cd4582be5faec653aa44a5ee08f9a846cbf0f3d4bb3cb629fbc` — protected/untouched)
- **Pre-Wave-1 Clean Tracked Files Relevant to Wave 1 / Held Scope:**
  - `src/ai_lifecycle/workflow/review.py` (`12,725` B, SHA-256 `84caded1384343e74b3a6947017f5c328c85f0ed14e88c50c4902e13e4286b21` — modified by `W1-A`)
  - `tests/unit/test_human_review_coordinator.py` (`25,455` B, SHA-256 `89c5d028c165430313d1abed5d07af93695a2af5eb37641228807f842fe32054` — modified by `W1-A`)
  - `src/ai_lifecycle/infrastructure/artifact_store.py` (`2,296` B, SHA-256 `a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573` — untouched in Wave 1)
  - `src/ai_lifecycle_plugins/secondary_detection/__init__.py` (`348` B, SHA-256 `c68593c5ed3f296f29a42d99cdf1754c811a5ba9be0c44967b12df3059cfad87` — untouched in Wave 1)
  - `src/ai_lifecycle_plugins/secondary_detection/boxes.py` (`6,741` B, SHA-256 `52fd1d2925e0bd658b1762b072cc4ab1b7569684790e40355963f563b4b3b003` — untouched in Wave 1)
  - `src/ai_lifecycle_plugins/secondary_detection/detector.py` (`20,780` B, SHA-256 `7223bf62e9f9dceba0940aff74ce5118e1edce49cd396373a5c0ea8703a09d84` — untouched in Wave 1)
  - `src/ai_lifecycle_plugins/secondary_detection/image_io.py` (`10,130` B, SHA-256 `5c2f8e30e98ffd1813c9f75e0cbe4077344b94867e8cc2f2555e62efba7e37fd` — untouched in Wave 1)
  - `src/ai_lifecycle_plugins/secondary_detection/plugin.py` (`26,103` B, SHA-256 `5eef75045ee172d4bf957a0b2b29015855c09456b43c9451ba0952b93e853e67` — untouched in Wave 1)

---

## 3. Sources and Constraints

- [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md) §§8–11, [Domain Contract](../domain-contract.md), [Workflow State Model](../workflow-state-model.md) §§6.2, 8.2 (`WSM-15`), [Lifecycle Data Model](../lifecycle-data-model.md).
- [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md) (P0 MVP code freeze baseline), [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md) (Windows GCS qualification deferral), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md) (P0 rehearsal documentation freeze exception acceptance at `ed88a22`).
- [PLANS.md](../../.agent/PLANS.md) and [Task Execution Contract](../agent/task_execution_contract.md).
- **Maintainer Wave 1 Narrow Code Freeze Exception Grant (`2026-11-23`):**
  - Authorizes `W1-A` (`CORE-01`) and `W1-C` (`README.md`, `docs/demo-guide.md`, `docs/testing.md` reconciliation) only.
  - Holds `W1-B` (`PLG-01` versioned release `1.0.1`) for design revision; defers `CORE-02` and `PLG-02` to Wave 2; prohibits PostgreSQL connections and Git staging/commits (`SECURITY HOLD = ACTIVE`).

---

## 4. Scope

Wave 1 is strictly bounded to the following 6 repository paths across two non-overlapping implementation slices:

1. **Plan & Handoff Slice (`W1-C` first step):**
   - `docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md` (this ExecPlan, created on disk prior to any code or documentation edits).
2. **Core Workflow Security Slice (`W1-A` — `fixer-w1a`):**
   - `src/ai_lifecycle/workflow/review.py`
   - `tests/unit/test_human_review_coordinator.py`
3. **Demo & Testing Documentation Reconciliation Slice (`W1-C` — `fixer-w1c`):**
   - `README.md`
   - `docs/demo-guide.md`
   - `docs/testing.md`

---

## 5. Exclusions (Held and Deferred Items)

1. **`W1-B` (`PLG-01` — `SecondaryDetectionPlugin` versioned release `1.0.1`) is HELD pending design revision:**
   - The Maintainer held `W1-B` out of Wave 1 so that its design can first resolve three mandatory requirements:
     - **(a) Zero TOCTOU / zero delegation to fallback `evaluate()`:** Version `1.0.1` `evaluate()` must read and validate the detector weights file directly without delegating to `1.0.0`'s fallback-containing `evaluate()`, eliminating any time-of-check/time-of-use window between a pre-check and `super().evaluate()`.
     - **(b) Complete `LocalPluginArtifactHasher` coverage:** `LocalPluginArtifactHasher` hashes only the directory containing the registered class's module (`Path(inspect.getsourcefile(target)).parent`). A thin `v1_0_1` subpackage subclassing `1.0.0` in the parent package would leave the parent implementation outside the hashed directory; the design must ensure 100% of executed implementation code is covered by the computed `artifact_hash`.
     - **(c) Deterministic `QualityGatePolicy` seeding (`src/ai_lifecycle/cli/seed.py:304`):** `QualityGatePolicy` has uniqueness constraint `(policy_id, version)` without `plugin_version`. Seeding both `1.0.0` and `1.0.1` in `_SEED_PLUGINS` must deterministically select the active `QualityGatePolicy` regardless of whether the target database is fresh or already contains `1.0.0` rows.
   - Accordingly, all 5 files under `src/ai_lifecycle_plugins/secondary_detection/` (`__init__.py`, `boxes.py`, `detector.py`, `image_io.py`, `plugin.py`), `src/ai_lifecycle/cli/seed.py`, and all plugin tests remain **100% untouched** in Wave 1, and `README.md` / `docs/demo-guide.md` continue referencing `secondary-bbox-detector` version `1.0.0`.
2. **`CORE-02` and `PLG-02` are deferred to Wave 2:**
   - `CORE-02` (`ArtifactStoreError` exception hierarchy alignment for `LocalArtifactStore` and residual documentation polish across shared sections) and `PLG-02` (`SecondaryDetectionPlugin` multi-box training and class-aware NMS refinements) are excluded from Wave 1.
3. **Protected Dirty Worktree & Untracked Files:**
   - The remaining 13 modified tracked files (`docs/agent/continuous_execution.md`, `docs/agent/review_loop.md`, `docs/current.md`, `docs/plans/checkpoint-4.2b-cloud-artifactstore.md`, `docs/plans/checkpoint-wp05-hardening-demo-report.md`, `docs/plans/git-recording-evidence-retention.md`, `pyproject.toml`, `scripts/check_agent_state.py`, `scripts/verify.ps1`, `tests/unit/test_agent_state.py`, `tests/unit/test_cloud_artifact_restart_fixture.py`, `tests/unit/test_exact_candidate.py`, `uv.lock`) and all untracked files (`src/ai_lifecycle/infrastructure/_artifact_store_gcs_*.py`, `tests/unit/*gcs*`, `docs/reviews/**`, `docs/review-snapshots/**`, `docs/verification-evidence/**`, etc.) are strictly off-limits.
4. **Database & Git Operations:**
   - Zero PostgreSQL connections (`DATABASE_URL` remains unset).
   - Zero Git staging, committing, resetting, restoring, stashing, or remote operations (`SECURITY HOLD = ACTIVE`).

---

## 6. Modules, Interfaces, and Detailed Specification

### 6.1 `W1-A`: `HumanReviewCoordinator` (`src/ai_lifecycle/workflow/review.py` & `tests/unit/test_human_review_coordinator.py`)

- **Owner Module:** `workflow` (`src/ai_lifecycle/workflow/review.py`), coordinating across public services `EvaluationQueryService`, `HumanReviewQueryService`, `HumanReviewCommandService`, and `AuditCommandService`.
- **Public Contract Preserved:** `HumanReviewCoordinator.create_review_task_after_pass(self, workflow_id: uuid.UUID, actor: ActorContext) -> ReviewTaskCreationOutcome`.
- **Required Changes in `src/ai_lifecycle/workflow/review.py`:**
  1. In `create_review_task_after_pass()`:
     - Initialize `prereqs_verified = False` before entering `try:`.
     - Inside `with self._sessions() as session, session.begin():` (`Tx1`), keep all existing lock, ownership, state, evaluation run, evaluation result, quality gate result (`QualityGateDecision.PASS`), and duplicate review task checks (`lines 158–196`).
     - Set `prereqs_verified = True` immediately after line 196 (only after every prerequisite has succeeded).
     - In `except (HumanReviewError, SQLAlchemyError, Exception):`, check `if not prereqs_verified: raise` before invoking `self._record_task_creation_failure(workflow_id, actor)`. Thus, any exception thrown during `get_for_update()` or prerequisite verification propagates directly to the caller without entering `Tx2`.
  2. In `_record_task_creation_failure()` (`Tx2` defense-in-depth):
     - After `if workflow is None: raise WorkflowNotFoundError(workflow_id)`, enforce initiating ownership:
       ```python
       if workflow.initiated_by != actor.actor_id:
           raise WorkflowOwnershipError(workflow_id)
       ```
     - After `if workflow.state is not WorkflowState.IN_PROGRESS: raise ReviewTaskCreationNotAllowedError(...)`, verify via `EvaluationQueryService(session)` and `HumanReviewQueryService(session)` that:
       - `eval_run = eval_query.find_evaluation_run_by_workflow(workflow_id)` exists and has `eval_run.status is EvaluationRunStatus.SUCCEEDED` (else raise `ReviewTaskCreationNotAllowedError`),
       - `eval_result = eval_query.find_evaluation_result_by_run(eval_run.id)` exists (else raise `ReviewTaskCreationNotAllowedError`),
       - `gate_result = eval_query.find_quality_gate_result_by_evaluation_result(eval_result.id)` exists and has `gate_result.decision is QualityGateDecision.PASS` (else raise `ReviewTaskCreationNotAllowedError`), and
       - `hr_query.find_review_task_by_quality_gate_result(gate_result.id) is None` (else raise `ReviewTaskAlreadyCreatedError`).
- **Required Unit Tests in `tests/unit/test_human_review_coordinator.py`:**
  1. `test_create_review_task_transient_lock_error_by_non_owner_does_not_fail_workflow`: Non-owner `ML_ENGINEER` triggers `SQLAlchemyError` on `get_for_update` in `Tx1` -> `SQLAlchemyError` propagates, `Tx2` is not entered, workflow stays `IN_PROGRESS`, zero `REVIEW_TASK_CREATION_FAILED` audit events.
  2. `test_create_review_task_prereq_db_error_without_pass_gate_does_not_fail_workflow`: Owner `ML_ENGINEER` triggers `SQLAlchemyError` during prerequisite query (or when `QualityGateResult` is missing/not `PASS`) -> error propagates, workflow stays `IN_PROGRESS`, zero `REVIEW_TASK_CREATION_FAILED` audit events.
  3. `test_record_task_creation_failure_enforces_ownership_and_pass_gate_in_tx2`: Direct invocation of `_record_task_creation_failure()` rejects a non-owner with `WorkflowOwnershipError`, rejects a workflow without a `PASS` `QualityGateResult` with `ReviewTaskCreationNotAllowedError`, and rejects a workflow with an existing `ReviewTask` with `ReviewTaskAlreadyCreatedError`, preserving `workflow.state == WorkflowState.IN_PROGRESS`.

### 6.2 `W1-C`: Hunk-by-Hunk Reconciliation of `README.md`, `docs/demo-guide.md`, and `docs/testing.md`

#### A. `README.md` (26 Hunks vs `ed88a22`)
- **Base:** Start from `git show ed88a22:README.md` (`29,518` bytes) so all 16 `KEEP-HEAD` hunks (`R-03`, `R-04`, `R-05`, `R-06`, `R-07`, `R-08`, `R-09`, `R-11`, `R-12`, `R-13`, `R-14`, `R-15`, `R-16`, `R-17`, `R-18`) are preserved 100%.
- **Apply 8 `PORT-FROM-WORKTREE` hunks:**
  - `R-01`: Replace `"reconstructs the complete 13-node directed acyclic graph (DAG) provenance tree for any workflow, model version, or review decision"` with `"reconstructs provenance from a workflow, model version, or review decision"`.
  - `R-02`: Replace `AI_LIFECYCLE_M2_SERVER_ADDRESS: Must match 127.0.0.1` with the accurate `SELECT host(inet_server_addr());` Docker Compose container bridge IP explanation.
  - `R-19`: Replace `"Reconstructs the full 13-node immutable lifecycle DAG from any entity root"` with `"Reconstructs lifecycle provenance from one of the three supported roots"`.
  - `R-20`: Replace `uv run --no-sync uvicorn ai_lifecycle.api.main:app --host 127.0.0.1 --port 8000 --reload` with `uv run --no-sync python -m uvicorn ai_lifecycle.api.main:app --host 127.0.0.1 --port 8000`.
  - `R-21`: Replace `# Reconstruct full 13-node DAG by workflow ID` with `# Reconstruct lifecycle provenance by workflow ID`.
  - `R-23` & `R-24`: Remove the incomplete inline env block before `pytest tests/integration` and direct the reader to configure authorized dedicated test connection and guard variables via `[testing guide](docs/testing.md)` before running `pytest tests/integration` and `tests/e2e`.
  - `R-25`: Replace `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1 ...` with `& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'`.
  - `R-26`: Replace `# Append-only audit logging & 13-node DAG reconstruction` with `# Append-only audit logging & provenance queries` in the repository layout tree.
- **Apply 2 `CONFLICT` merges:**
  - `R-10`: Retain `HEAD`'s `.env` / unique Compose project note after `.env` generation, and append the 1-sentence clarification: `"Database-backed pytest suites use a separate target guard requiring host localhost, port 55432, and database ai_lifecycle_m2_test (see [docs/testing.md](docs/testing.md))."`
  - `R-22`: In §8 Test Execution Commands, include both `# 1a. Fast P0 unit smoke check (zero DB)` (`uv run --no-sync python -m pytest tests/unit/test_api_app.py tests/unit/test_api_routes.py tests/unit/test_cli.py tests/unit/test_workflow_state.py -q --tb=short`) and `# 1b. Full unit suite (zero DB)` (`uv run --no-sync python -m pytest tests/unit -q --tb=short`).

#### B. `docs/demo-guide.md` (28 Hunks vs `ed88a22`)
- **Base:** Start from `git show ed88a22:docs/demo-guide.md` (`39,722` bytes) so all 19 `KEEP-HEAD` hunks (`D-02`, `D-10`, `D-12..D-27` — including `function Wait-DemoResource` in `D-17`, all 4 `Wait-DemoResource` calls in `D-18`, `D-19`, `D-21`, `D-22`, `$readableVersion.id` in `D-20`, `$corruptCase` JSON + provenance assertion in `D-12..D-15`, `docker compose -p $composeProject stop db` in `D-24`, and `$composeProject`/`$demoPort` troubleshooting in `D-25..D-27`) are preserved 100%.
- **Apply 9 `PORT-FROM-WORKTREE` hunks (`D-01`, `D-03`, `D-04`, `D-05`, `D-06`, `D-07`, `D-08`, `D-09`, `D-11`, `D-28` — 10 numbered hunk entries in the 28-hunk diff):**
  - `D-01`: Replace `4. **Full 13-Node Provenance DAG Reconstruction:** ...` with `4. **Lifecycle Provenance:** ...`.
  - `D-03`: Replace the inaccurate single-4-transaction overview in §3.2 with the accurate per-coordinator short-transaction bullet list (`ValidationResult(valid=true)`, `ARTIFACT_ROOT`, `QualityGateResult(decision=PASS)`).
  - `D-04`: Replace `### Step 3.5: Reconstruct the Complete 13-Node Provenance DAG` with `### Step 3.5: Reconstruct Workflow Provenance`.
  - `D-05`, `D-06`, `D-07`, `D-08`: Update §3.5 provenance description to state that the approved workflow returns 15 populated fields (with source and evaluation slots sharing the seeded dataset version) and use exact contract field/enum values (`` `valid: true`, empty violations ``, `` status `SUCCEEDED` `` for preprocessing and training, `` Decision `PASS` `` for quality gate result, and `` status `COMPLETED` `` for review task).
  - `D-09`: Query both `--model-version-id $primaryDag.model_version.id` and `--review-decision-id $primaryDag.review_decision.id` in §3.5.
  - `D-11`: Promote `#### Submit Approval and Inspect Provenance` to `### Step 4.4: Submit Approval and Inspect Provenance`.
  - `D-28`: In §8 Demo Summary Table, replace `13-Node Provenance DAG` with `Lifecycle provenance` and `HTTP requests over port 8000` with `Loopback HTTP requests`.

#### C. `docs/testing.md` (11 Hunks vs `ed88a22`)
- Retain the working-tree version (`22,438` bytes, SHA-256 `95085df99c14e6d5ead12d4d2164ba3431d3929e98b8d5bbf8d4d3b3c9a676bd`), which preserves `5957d64`'s `### Deferred Windows GCS qualification` section (`L71–90`) and incorporates all 11 `PORT-FROM-WORKTREE` hunks (`T-01..T-11`) removing hardcoded `postgres:postgres` credentials and aligning `database_target_guard.py` host (`localhost`) and server-address (`SELECT host(inet_server_addr());`) documentation.

---

## 7. Milestones & Operational Checklist

- [x] **M1 — Preflight Backup & SHA-256 Snapshot (`W1-C`):** Copy pre-Wave-1 working-tree `README.md`, `docs/demo-guide.md`, and `docs/testing.md` to external scratch backup and record 24-file preflight SHA-256 manifest.
- [x] **M2 — Author Wave 1 ExecPlan (`W1-C`):** Write `docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md` on disk before any other repository file is modified, and notify `@fixer-w1a`.
- [x] **M3 — Implement `CORE-01` Guard Hardening & Unit Tests (`W1-A`):** Patch `src/ai_lifecycle/workflow/review.py` (`14,430` B, SHA-256 `34f06ed3163713c0bdf3973f276a24d58654da7c015ef699443e797ef1c143e8`) and add 3 regression unit tests in `tests/unit/test_human_review_coordinator.py` (`29,851` B, SHA-256 `95446e840ebf5bae496cd28d3a55cf0e7b0066c02bfcd12e9d37abe641d61f76`); pass offline Ruff, `mypy`, and `pytest` (`49 passed in 1.65s`).
- [x] **M4 — Reconcile `README.md`, `docs/demo-guide.md`, and `docs/testing.md` (`W1-C`):** Apply the verified hunk matrix to `README.md` (`29,911` B, SHA-256 `511aae81e2f6234f34b5eeefb51f545b3bf53a08f442c753778f7ebca9fc732f`) and `docs/demo-guide.md` (`39,214` B, SHA-256 `7ae870ea916869a6c478869a8878185b5eebeab2945b614c0fb7e18a507fd394`), retain reconciled `docs/testing.md` (`22,438` B, SHA-256 `95085df99c14e6d5ead12d4d2164ba3431d3929e98b8d5bbf8d4d3b3c9a676bd`), verify 5 occurrences of `Wait-DemoResource` (1 definition + 4 calls) in `docs/demo-guide.md`, and verify UTF-8/LF/whitespace hygiene (`git diff --check` exit `0`).
- [x] **M5 — Independent Offline Wave 1 Verification (`@qa-verifier-2`) & Plan Recording (`W1-C`):** Execute independent offline verification across all 6 Wave 1 files, record verification output and SHA-256 table in Section 15 of this ExecPlan, and stop at `READY_FOR_REVIEW`.

---

## 8. Acceptance Criteria and Definition of Done

1. `src/ai_lifecycle/workflow/review.py` prevents exceptions raised before `prereqs_verified = True` from entering `_record_task_creation_failure()`, and `_record_task_creation_failure()` enforces ownership (`WorkflowOwnershipError`), `WorkflowState.IN_PROGRESS`, `EvaluationRunStatus.SUCCEEDED`, `EvaluationResult`, `QualityGateDecision.PASS` (`ReviewTaskCreationNotAllowedError`), and absence of an existing `ReviewTask` (`ReviewTaskAlreadyCreatedError`).
2. All 14 unit tests in `tests/unit/test_human_review_coordinator.py` (11 existing + 3 new) and all tests in `tests/unit/test_workflow_orchestrator_and_stage.py` pass offline with `-W error`.
3. `README.md`, `docs/demo-guide.md`, and `docs/testing.md` incorporate every `KEEP-HEAD`, `PORT-FROM-WORKTREE`, and `CONFLICT` hunk from the Phase 1b audit matrix while keeping `secondary-bbox-detector` at version `1.0.0` and preserving 1 `function Wait-DemoResource` definition + 4 `Wait-DemoResource` calls (`5` total) in `docs/demo-guide.md`.
4. All 6 Wave 1 files contain valid UTF-8 (no BOM), LF-only (`\n`) line endings, zero trailing whitespace, and zero personal machine paths (`git diff --check` exits `0`).
5. All 13 other modified tracked files, `src/ai_lifecycle/infrastructure/artifact_store.py`, all 5 `src/ai_lifecycle_plugins/secondary_detection/*.py` files, and `.git/index` (`0` staged) match their preflight SHA-256 digests byte-for-byte.

---

## 9. Test Strategy

- **Unit Tests (Offline, Zero DB):**
  - `tests/unit/test_human_review_coordinator.py` (14 tests covering role, ownership, state, quality gate `PASS`, happy path, `create_review_task` failure recovery, non-owner transient lock error in `Tx1`, prerequisite DB error without `PASS` gate in `Tx1`, and defense-in-depth `Tx2` guards).
  - `tests/unit/test_workflow_orchestrator_and_stage.py` (orchestrator Step 5 / Step 6 integration with `HumanReviewCoordinator`).
  - Full P0 unit, contract, and architecture test suites (`tests/unit`, `tests/contract`, `tests/architecture`) excluding only the pre-existing dirty M3 cloud test file `tests/unit/test_cloud_artifact_restart_fixture.py` if affected by worktree M3 edits.
- **Static & Hygiene Checks (Offline):**
  - `ruff check` and `ruff format --check` on `src/ai_lifecycle/workflow/review.py` and `tests/unit/test_human_review_coordinator.py`.
  - `mypy src/ai_lifecycle/workflow/review.py tests/unit/test_human_review_coordinator.py`.
  - `git diff --check` and byte-level UTF-8/no-BOM/LF/no-trailing-whitespace verification across all 6 Wave 1 files.
- **Database-Backed Integration & E2E Tests:**
  - `SKIPPED` in Wave 1 per Maintainer instruction (`DATABASE_URL` unset; no live PostgreSQL target authorized).

---

## 10. Migration and Recovery

- **Not applicable to database schema:** Wave 1 modifies zero SQLAlchemy ORM models and zero Alembic revisions (`head` remains `d83e5a17c402`).
- **Working-tree recovery:** Pre-Wave-1 copies of `README.md`, `docs/demo-guide.md`, and `docs/testing.md` and the 24-file preflight SHA-256 manifest are stored outside the repository in the conversation scratch directory prior to any edits.

---

## 11. Risks and Open Questions

| Risk / Question | Mitigation / Disposition |
| --- | --- |
| Accidental loss of `ed88a22` (`ADR 0008`) demo reliability fixes when editing `README.md` or `docs/demo-guide.md` | Start both files directly from `git show ed88a22:<path>` and apply only the enumerated `PORT-FROM-WORKTREE` and `CONFLICT` hunks; verify `Wait-DemoResource` count (`5`), `$corruptCase`, and `docker compose -p $composeProject stop db` programmatically. |
| Accidental mutation of held `W1-B` (`secondary_detection`) or pre-existing dirty M3/governance files | Enforce strict 6-file write boundary and verify SHA-256 parity of all other 21 tracked preflight paths after edits. |
| Design gaps in `W1-B` (`PLG-01` versioned release `1.0.1`) | Held out of Wave 1 by Maintainer decision (`2026-11-23`); documented in Section 5 for dedicated design revision before implementation. |

---

## 12. Decisions and Rationale (Decision Log)

1. **Decision (`2026-11-23`, Maintainer Grant): Execute `W1-A` (`CORE-01`) and `W1-C` (Demo/Testing Doc Reconciliation) in Wave 1; Hold `W1-B` (`PLG-01`).**
   - *Rationale:* `W1-A` and `W1-C` are self-contained, zero-schema-change fixes with deterministic offline verification. Holding `W1-B` avoids modifying `secondary_detection` or `seed.py` before resolving the `1.0.1` `evaluate()` TOCTOU delegation gap, `LocalPluginArtifactHasher` directory-scope boundary, and `QualityGatePolicy` seeding determinism. Keeping `secondary-bbox-detector` at `1.0.0` in Wave 1 also avoids any version-reference conflict in `README.md` and `docs/demo-guide.md`.
2. **Decision (`2026-11-23`, `W1-A` Implementation Pattern): Guard `Tx2` entry with `prereqs_verified` boolean AND duplicate ownership + `PASS`-gate checks inside `_record_task_creation_failure()`.**
   - *Rationale:* Prevents any exception thrown before line 196 in `Tx1` from triggering recovery `Tx2`, while providing defense-in-depth inside `_record_task_creation_failure()` if `Tx2` is ever called directly or reached after concurrent state changes.
3. **Decision (`2026-11-23`, `W1-C` Merge Base): Reconstruct `README.md` and `docs/demo-guide.md` from `ed88a22` (`HEAD`) outward.**
   - *Rationale:* `ed88a22` contains the larger multi-line PowerShell structural additions (`Wait-DemoResource`, isolated Compose project/port/password generation, `$corruptCase` JSON provenance assertions). Starting from `ed88a22` and applying the bounded text/heading/snippet ports from the working tree eliminates the risk of omitting any [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md) hardening hunk.

---

## 13. Progress

- [x] `2026-11-23T13:08Z`: Completed Step 1 preflight backup of working-tree `README.md`, `docs/demo-guide.md`, and `docs/testing.md` and recorded 24-file preflight SHA-256 snapshot in external scratch directory.
- [x] `2026-11-23T13:11Z`: Authored `docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md` on disk first and notified `@fixer-w1a` to proceed with `W1-A` edits.
- [x] `2026-11-23T13:15Z`: Completed `W1-C` hunk reconciliation and byte-hygiene verification for `README.md` (`29,911` B, SHA-256 `511aae81e2f6234f34b5eeefb51f545b3bf53a08f442c753778f7ebca9fc732f`), `docs/demo-guide.md` (`39,214` B, SHA-256 `7ae870ea916869a6c478869a8878185b5eebeab2945b614c0fb7e18a507fd394`, `5` occurrences of `Wait-DemoResource`), and `docs/testing.md` (`22,438` B, SHA-256 `95085df99c14e6d5ead12d4d2164ba3431d3929e98b8d5bbf8d4d3b3c9a676bd`); `git diff --check` exited `0`.
- [x] `2026-11-23T13:16Z`: Completed `W1-A` implementation and offline unit test verification (`src/ai_lifecycle/workflow/review.py`, `14,430` B, SHA-256 `34f06ed3163713c0bdf3973f276a24d58654da7c015ef699443e797ef1c143e8`; `tests/unit/test_human_review_coordinator.py`, `29,851` B, SHA-256 `95446e840ebf5bae496cd28d3a55cf0e7b0066c02bfcd12e9d37abe641d61f76`).
- [x] `2026-11-23T13:22Z`: Completed independent offline verification and preflight preservation audit (`@qa-verifier-2`, all checks `PASS` with `0` warnings and `0` protected-file diffs) and recorded full verification results in Section 15.
- [x] `2026-11-23T17:01Z`: Recorded external Independent Review `2026-11-23-r01` (`FAIL`, OpenAI Codex — `W1-IR-01` BLOCKING, `W1-IR-02` NON-BLOCKING) at `docs/reviews/p0-wave1-core01-doc-reconciliation/2026-11-23-r01.md` and captured its v2 snapshot archive at `docs/review-snapshots/p0-wave1-core01-doc-reconciliation/2026-11-23-r01.json`.
- [x] `2026-11-23T17:08Z`: Remediated `W1-IR-01` in `docs/testing.md` (`24,338` B, SHA-256 `e69876004fddcc148aa1ad883d142b31799bd6616828bc7145be86f4102e8df9`) and `W1-IR-02` in this ExecPlan under bounded remediation authorization (`#42`), completed offline re-verification, and stopped at `READY_FOR_RE_REVIEW`.

---

## 14. Surprises & Discoveries

- **Phase 1b Audit Finding on `docs/testing.md`:** Unlike `README.md` and `docs/demo-guide.md` (where the working tree reverted `ed88a22` hunks), the working-tree version of `docs/testing.md` (`22,438` bytes) already preserves `5957d64`'s accepted `### Deferred Windows GCS qualification` section (`L71–90`) while adding 11 purely additive/corrective hunks (`T-01..T-11`) that remove hardcoded `postgres:postgres` credentials and align `database_target_guard.py` documentation with actual code.
- **Caller Mitigation for `CORE-01`:** `WorkflowOrchestrator.run_until_review_or_terminal()` is the sole production caller of `HumanReviewCoordinator.create_review_task_after_pass()` and already enforces `Role.ML_ENGINEER`, initiating ownership, and `QualityGateDecision.PASS` in Steps 1–5. However, `HumanReviewCoordinator` is a public exported Core coordinator class (`src/ai_lifecycle/workflow/__init__.py`) with a direct ownership and prerequisite contract, warranting both the `Tx1` `prereqs_verified` guard and `Tx2` defense-in-depth checks.

---

## 15. Verification Results & Review Status

- **Verification status:** `VERIFIED (offline)` — all offline static, typing, unit, contract, architecture, byte-hygiene, and preflight preservation checks executed by `@qa-verifier-2` (`2026-11-23T13:22Z`) with `DATABASE_URL` unset and `PYTHONDONTWRITEBYTECODE=1` passed with `0` warnings.
- **Database-backed checks:** `SKIPPED` (`DATABASE_URL` unset; no live PostgreSQL target authorized for Wave 1; full integration/E2E rerun remains required when a live dedicated test database target is authorized).
- **Review / approval status:** Independent Review `2026-11-23-r01` (`FAIL`, OpenAI Codex) recorded at [2026-11-23-r01.md](../reviews/p0-wave1-core01-doc-reconciliation/2026-11-23-r01.md) (`8,177` B, SHA-256 `ca65e3e5698acbc95b9cb67952aa97de3aea45141e74889a49c7e27884a4bc65`) with durable v2 archive [2026-11-23-r01.json](../review-snapshots/p0-wave1-core01-doc-reconciliation/2026-11-23-r01.json) (`245,079` B, SHA-256 `61abab1e7dc69d0036411be43ebef0bc0e86405ab07b300f4f8e546931f4e44f`). During recording, `scripts/check_git_whitespace.py --worktree --draft-record` exited `2` (`candidate input budget exceeded` due to the pre-existing >256 MiB workspace/tracked tree), while direct `GOV-WS-001` byte QA, `capture_review_snapshot.py` (exit `0`), and `scripts/check_agent_state.py --json` (exit `0`, `status: PASS`, `0` errors) all passed. Findings `W1-IR-01` (BLOCKING) and `W1-IR-02` (NON-BLOCKING) are now remediated and re-verified offline; stopped at `READY_FOR_RE_REVIEW` awaiting fresh independent re-review and Maintainer human acceptance.
- **Git / commit status:** `NOT AUTHORIZED` (`git diff --cached --name-only` is empty, `0` staged files; `HEAD` remains `ed88a2249cfcbe486bb068441f64052263a6949d`; `SECURITY HOLD = ACTIVE`).

### 15.1 Executed Offline Verification Table

| Check / Suite | Exact Command | Exit Code | Status | Result / Output Summary | Warnings |
| :--- | :--- | :---: | :---: | :--- | :---: |
| Ruff lint | `uv run --no-sync python -B -m ruff check src tests migrations scripts` | `0` | **PASS** | `All checks passed!` | `0` |
| Ruff format | `uv run --no-sync python -B -m ruff format --check src tests migrations scripts` | `0` | **PASS** | `218 files already formatted` | `0` |
| Mypy strict typing | `uv run --no-sync python -B -m mypy src migrations tests` | `0` | **PASS** | `Success: no issues found in 207 source files` | `0` |
| Alembic single head | `uv run --no-sync python -B -m alembic heads` | `0` | **PASS** | `d83e5a17c402 (head)` | `0` |
| Contract + Architecture tests | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -q tests/contract tests/architecture` | `0` | **PASS** | `40 passed in 4.93s` | `0` |
| Targeted `W1-A` unit suites | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -q tests/unit/test_human_review_coordinator.py tests/unit/test_workflow_orchestrator_and_stage.py` | `0` | **PASS** | `49 passed in 1.65s` (`14` in `test_human_review_coordinator.py` incl. 3 new `CORE-01` tests + `35` in `test_workflow_orchestrator_and_stage.py`) | `0` |
| All 34 P0 product unit test files | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error -q <34 P0 product unit files>` | `0` | **PASS** | `982 passed, 1 skipped in 15.43s` (sole skip: `tests/unit/test_local_artifact_store.py:282` non-elevated Windows symlink privilege check) | `0` |
| Scoped Git whitespace check | `git diff --check -- src/ai_lifecycle/workflow/review.py tests/unit/test_human_review_coordinator.py README.md docs/demo-guide.md docs/testing.md docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md` | `0` | **PASS** | Empty output (`0` whitespace/conflict errors) | `0` |
| Live-DB-gated checks (`tests/integration`, `tests/e2e`, `alembic current`, `alembic check`, `scripts/verify.ps1` DB stages) | *(Not executed — offline read-only verification)* | — | **SKIPPED** | `SKIPPED (no live DB target authorized)` — zero PostgreSQL connections or writes attempted | — |

### 15.2 Wave 1 Modified/Created File SHA-256 & Byte-Hygiene Manifest

All 6 Wave 1 files verified UTF-8 no BOM (`bom=False`), LF-only (`cr=0`), zero trailing whitespace (`trailing_ws=0`), single trailing newline (`single_eof_nl=True`), and zero personal filesystem paths:

| Wave 1 File | Slice | Bytes | SHA-256 Checksum | `GOV-WS-001` Hygiene |
| :--- | :---: | ---: | :--- | :---: |
| `src/ai_lifecycle/workflow/review.py` | `W1-A` | `14,430` | `34f06ed3163713c0bdf3973f276a24d58654da7c015ef699443e797ef1c143e8` | **PASS** |
| `tests/unit/test_human_review_coordinator.py` | `W1-A` | `29,851` | `95446e840ebf5bae496cd28d3a55cf0e7b0066c02bfcd12e9d37abe641d61f76` | **PASS** |
| `README.md` | `W1-C` | `29,911` | `511aae81e2f6234f34b5eeefb51f545b3bf53a08f442c753778f7ebca9fc732f` | **PASS** |
| `docs/demo-guide.md` | `W1-C` | `39,214` | `7ae870ea916869a6c478869a8878185b5eebeab2945b614c0fb7e18a507fd394` | **PASS** |
| `docs/testing.md` | `W1-C` | `24,338` | `e69876004fddcc148aa1ad883d142b31799bd6616828bc7145be86f4102e8df9` | **PASS** *(remediated `W1-IR-01`; was `22,438` B in `2026-11-23-r01`)* |
| `docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md` | `W1-C` | *(self-referential; see final postflight receipt)* | *(see final postflight receipt)* | **PASS** |

### 15.3 Untouched-File & Invariant Preservation Audit (`AC-W1-01` .. `AC-W1-05`)

- **`AC-W1-01` (`CORE-01` implementation & tests):** Confirmed `prereqs_verified` stays `False` in `HumanReviewCoordinator.create_review_task_after_pass()` (`src/ai_lifecycle/workflow/review.py:156–198`) until `Tx1` acquires `get_for_update` lock and validates initiating ownership (`workflow.initiated_by == actor.actor_id`), `WorkflowState.IN_PROGRESS`, `EvaluationRunStatus.SUCCEEDED`, committed `EvaluationResult`, committed `QualityGateResult(decision=PASS)`, and no existing `ReviewTask`. Confirmed `if not prereqs_verified: raise` (`review.py:234–235`) and defense-in-depth checks in `_record_task_creation_failure()` (`review.py:244–280`). Confirmed all 14 unit tests in `tests/unit/test_human_review_coordinator.py` pass.
- **`AC-W1-02` / `AC-W1-03` (`W1-C` documentation reconciliation):** Confirmed `README.md`, `docs/demo-guide.md`, and `docs/testing.md` reconcile all 26 `README.md` hunks, 28 `docs/demo-guide.md` hunks, and 11 `docs/testing.md` hunks: `Wait-DemoResource` count = `5` (`1` definition + `4` calls) in `docs/demo-guide.md`, `1.0.1` count = `0` across `README.md` and `docs/demo-guide.md` (Detection kept at `1.0.0`), `postgres:postgres` count = `0` in `docs/testing.md`, `### Deferred Windows GCS qualification` preserved in `docs/testing.md`, `python -m uvicorn` used in `README.md`, and `# 1a.` / `# 1b.` unit test commands split in `README.md`.
- **`AC-W1-04` & `AC-W1-05` (Preflight preservation against `wave1_preflight_hashes.json`):**
  - **19/19 non-Wave-1 tracked files** match their preflight SHA-256 digests and byte lengths 100% (`0` mismatches across the 13 other dirty tracked files, `src/ai_lifecycle/infrastructure/artifact_store.py`, and all 5 `src/ai_lifecycle_plugins/secondary_detection/*.py` files).
  - **`LocalPluginArtifactHasher().hash_reference("python://ai_lifecycle_plugins.secondary_detection:plugin")`:** `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1` (unchanged).
  - **`git rev-parse HEAD`:** `ed88a2249cfcbe486bb068441f64052263a6949d` (unchanged).
  - **`git diff --cached --name-only`:** `0` staged files (`.git/index` untouched).

### 15.4 `2026-11-23-r01` Remediation & Offline Re-Verification (`W1-IR-01`, `W1-IR-02`)

- **`W1-IR-01` (`BLOCKING`, P2 — `docs/testing.md` §5):** Replaced the README demo DB pointer (`ai_lifecycle_demo`, port `55433`) with an explicit, self-consistent dedicated integration test database configuration for `localhost:55432/ai_lifecycle_m2_test` across Compose (`POSTGRES_USER=ai_lifecycle`, random non-default `$testPassword`, `POSTGRES_DB=ai_lifecycle_m2_test`, `POSTGRES_PORT=55432`), `pg_isready` TCP readiness loop, Alembic migration (`d83e5a17c402`), `APP_ENV="test"`, `DATABASE_URL` (host `localhost`, port `55432`, database `ai_lifecycle_m2_test`, zero query parameters), `AI_LIFECYCLE_TEST_DATABASE_TARGET="localhost:55432/ai_lifecycle_m2_test"`, and `AI_LIFECYCLE_M2_SERVER_ADDRESS` verified via the §7 read-only probe, cross-checked against `tests/integration/database_target_guard.py:49-64` and `docker-compose.yml`.
- **`W1-IR-02` (`NON-BLOCKING`, P3 — this ExecPlan):** Fixed all 4 broken ADR 0007 links to `../adr/0007-p0-code-freeze-exception-acceptance.md` and corrected `HEAD:docs/testing.md` baseline metadata in Section 2 to `22,042` B and SHA-256 `af91d81686214b1d4e74d037259020ed6fbfac645f066c1acd8c0dc78fab0317`.
- **Offline Re-Verification:** `git diff --check -- docs/testing.md docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md` (exit `0`), direct `GOV-WS-001` byte hygiene (`PASS` on both remediated files), ADR 0007 link + `git cat-file -s ed88a22:docs/testing.md == 22042` (`PASS`), `uv run --no-sync python -B scripts/check_agent_state.py --json` (exit `0`, `status: PASS`, `0` errors, `2026-11-23-r01.md` resolved as `kind: archived`), and SHA-256 preservation of `2026-11-23-r01.md`, `2026-11-23-r01.json`, all 4 untouched Wave 1 subjects (`review.py`, `test_human_review_coordinator.py`, `README.md`, `docs/demo-guide.md`), `.git/index` (`68e1c76cf10b8f7a0c29fd3d29017c9b9d15f95ef4a8b012b356fe33877df870`), and `HEAD` (`ed88a2249cfcbe486bb068441f64052263a6949d`).

---

## 16. Outcomes & Retrospective / Final Handoff

- **Achieved outcome:** Wave 1 (`W1-A` `CORE-01` review task creation guard hardening and `W1-C` hunk-by-hunk reconciliation of `README.md`, `docs/demo-guide.md`, and `docs/testing.md`) is implemented, verified offline, and remediated for both `2026-11-23-r01` findings (`W1-IR-01` and `W1-IR-02`) with zero changes to `2026-11-23-r01.md`/`.json`, zero changes to held `W1-B` (`secondary_detection`), zero changes to the 13 unrelated dirty tracked files, zero database connections, and zero Git index mutations.
- **Remaining / deferred work:**
  1. **Fresh Independent Re-Review (`2026-11-23-r02` or successor) & Maintainer Human Acceptance of Wave 1:** Independently re-review the 6 Wave 1 files against the remediated bytes and authorize live-DB regression verification (`tests/integration/test_human_review.py`, `scripts/verify.ps1`) and/or local Git recording when ready.
  2. **Held `W1-B` (`PLG-01` versioned release `1.0.1`):** Requires design revision resolving (a) direct weights validation in `1.0.1` `evaluate()` without delegating to `1.0.0`'s fallback `evaluate()` (eliminating TOCTOU), (b) complete `LocalPluginArtifactHasher` directory coverage of executed implementation code, and (c) deterministic `QualityGatePolicy` seeding in `src/ai_lifecycle/cli/seed.py:304` on both fresh and pre-seeded databases.
  3. **Wave 2 (`CORE-02`, `PLG-02`):** Deferred pending separate Maintainer authorization.
- **Exact resumption point:** Stopped cleanly at `READY_FOR_RE_REVIEW` with `HEAD = ed88a2249cfcbe486bb068441f64052263a6949d` and `staged_diff_count = 0` (`SECURITY HOLD = ACTIVE`).
