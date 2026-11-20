# Checkpoint ExecPlan — WP-05: Final Hardening, Clean Migration Qualification, Reproducible Demo Rehearsal, Documentation, and Defense-Ready Technical Report

- **Work Package:** [WP-05](../work-packages/product-p0/WP-05.md)
- **Canonical Roadmap Coverage:** [Implementation Plan](../implementation-plan.md) §§60, 71–73 (Phase XIII Part B — Final Hardening, Demo & Technical Report)
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`)
- **Status:** `DONE` under [HD-03](../adr/0005-hd03-p0-mvp-human-acceptance.md) (2026-11-19, Asia/Bangkok).

---

## 1. Objective and Motivation

`WP-05` is the final hardening, qualification, documentation, and defense-readiness package on the P0 critical path (`2026-12-20` deadline):

1. Prove from a genuinely empty disposable PostgreSQL database (`localhost:55432/ai_lifecycle_m2_migration_test`) that the full 9-revision Alembic chain (`base -> d83e5a17c402`) creates all 16 lifecycle tables with exact SQLAlchemy metadata parity and preserves historical records across upgrades.
2. Rehearse and record reproducible end-to-end CLI and FastAPI HTTP API demonstrations across both real domain plugins (`primary_cv` classification and `secondary_detection` 2D bounding-box detection).
3. Deliver complete, accurate, evaluator-ready `README.md`, `docs/demo-guide.md`, `docs/testing.md`, and `docs/technical-report.md`.
4. Execute the complete verification suite (`verify.ps1`, full pytest pyramid, `GOV-WS-001` whitespace checks, `check_agent_state.py`, `.git/index` & `HEAD` check, and protected-baseline SHA-256 preservation audit), obtain `@reviewer`'s Terminal Independent Review verdict, and halt cleanly at the **single P3 Terminal `READY_FOR_REVIEW` stop** for Maintainer Human Acceptance.

## 2. Baseline and Initial State

- **Git HEAD:** `1b8c384494cf043421315e8a7e1de50e6f033283` on `main` (`staged_diff_count = 0`).
- **System baseline entering Wave 5:** All P0 Core modules (`dataset`, `plugin_management`, `domain_contract`, `model_lifecycle`, `evaluation`, `human_review`, `audit_provenance`, `workflow`, `infrastructure/local_artifact_store.py`, `api`, `cli`), both real domain plugins (`primary_cv`, `secondary_detection`), all 9 Alembic migrations (`head = d83e5a17c402`), and all 14+ E2E scenarios are implemented and independently reviewed through `WP-04`.
- **Protected work:** All paths listed in [WP-05 excluded_files](../work-packages/product-p0/WP-05.md#3-change-boundary-and-exclusions) and [ADR 0004 §4](../adr/0004-hd02-continuous-swarm-execution.md#4-protected-baselines--bounded-additive-extension-rule).

## 3. Sources and Constraints

- [Scope](../scope.md) §§1–3, 6.
- [Implementation Plan](../implementation-plan.md) §§44–47, 60, 71–75.
- [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Lifecycle Data Model](../lifecycle-data-model.md), [Workflow State Model](../workflow-state-model.md).
- [Continuous Execution Governance](../agent/continuous_execution.md) §§P3–P4.
- [PLANS.md](../../.agent/PLANS.md).

## 4. Scope & Detailed Deliverable Specification

### 4.1 Clean-DB Migration & Preservation Qualification (`WP05-A`)

- **`tests/integration/test_wp05_clean_migration_qualification.py`** (gated by `AI_LIFECYCLE_WP05_MIGRATION_OPT_IN=ai_lifecycle_m2_migration_test` + standard `database_target_guard` migration proofs):
  - **Phase A (Empty `base -> head`):** Verify `ai_lifecycle_m2_migration_test` starts empty (`0` user tables), upgrade `base -> d83e5a17c402`, verify `alembic current == d83e5a17c402`, `alembic heads == [d83e5a17c402]`, `compare_metadata(..., Base.metadata) == []`, and exact table/FK/unique/check/index reflection across all 16 lifecycle tables.
  - **Phase B (Multi-revision historical preservation):** Downgrade on the disposable DB to `b62f4e9a730c`, seed historical `Dataset`, `DatasetVersion`, `PluginRegistration`, `QualityGatePolicy`, `Workflow`, `ValidationResult`, `PreprocessingOperation`, and `PreparedDataArtifact` rows; upgrade to `c41d8f20a91b` and verify byte-identical preservation + seed `TrainingRun`, `ModelVersion`, `EvaluationRun`, `EvaluationResult`, and `QualityGateResult`; upgrade to `d83e5a17c402` and verify byte-identical preservation across all 13 prior tables + seed `ReviewTask`, `ReviewDecision`, and `AuditEvent` and verify full `ProvenanceQueryService` reconstruction!

### 4.2 Reproducible CLI & HTTP API Demo Rehearsal (`WP05-A`)

Execute against `localhost:55432/ai_lifecycle_m2_test` with an isolated rehearsal `ARTIFACT_ROOT` and capture sanitized JSON/stdout transcripts in `docs/verification-evidence/WP-05/demo-rehearsal.log`:

1. **CLI Rehearsal:**
   - `python -m ai_lifecycle.cli verify`
   - `python -m ai_lifecycle.cli seed-demo --domain both`
   - Primary CV workflow: `run-workflow` -> reaches `WAITING_FOR_REVIEW` -> `list-reviews` -> `submit-review --decision APPROVE` -> `APPROVED` -> `provenance --workflow-id ...` & `--model-version-id ...` & `--review-decision-id ...`.
   - Secondary 2D Bounding-Box Detection workflow: `run-workflow` -> `WAITING_FOR_REVIEW` -> `submit-review --decision APPROVE` -> `APPROVED` -> `provenance --workflow-id ...`.
   - Gate FAIL + New Attempt rehearsal: seed/create workflow with strict threshold -> `run-workflow` -> `GATE_FAILED` (zero `ReviewTask`) -> create new `Workflow` with standard policy -> `WAITING_FOR_REVIEW` -> `submit-review --decision REJECT` -> `REJECTED`.
2. **HTTP API Rehearsal:**
   - Exercise `/health`, `/datasets`, `/dataset-versions`, `/plugins`, `/quality-gate-policies`, `/workflows`, `/workflows/{id}/stage`, `/review-tasks`, and `/provenance/*` over ASGI / loopback HTTP, recording status codes (`200`/`201`/`403`/`404`/`409`/`422`) and sanitized JSON responses.

### 4.3 User, Developer & Testing Documentation (`WP05-B`)

1. **`README.md`:** Concise, accurate entry guide covering project purpose, modular-monolith architecture, locked Python 3.12 + PostgreSQL + FastAPI + `LocalArtifactStore` stack, prerequisites, environment variables (`DATABASE_URL`, `ARTIFACT_ROOT`, `APP_ENV`, `LOG_LEVEL`), setup & migration commands, CLI & API quickstart, test pyramid commands, and repository layout.
2. **`docs/demo-guide.md`:** Step-by-step copy-pasteable PowerShell walkthroughs for CLI and REST API demos across `primary_cv` and `secondary_detection`, including expected states, HTTP status codes, negative business outcomes (`VALIDATION_FAILED`, `GATE_FAILED`, `REJECTED`), terminal-workflow new-attempt flow, and DAG provenance inspection.
3. **`docs/testing.md`:** Comprehensive guide to the 5-layer test strategy (`tests/unit`, `tests/contract`, `tests/architecture`, `tests/integration`, `tests/e2e`), fail-closed `database_target_guard.py` requirements (`ai_lifecycle_m2_test` vs disposable `ai_lifecycle_m2_migration_test`), `scripts/verify.ps1`, `GOV-WS-001` whitespace gates, and how to add contract tests for future plugins.

### 4.4 Defense-Ready Technical Report & Terminal Handoff (`WP05-C`)

1. **`docs/technical-report.md`:** Complete academic/engineering technical report for SE121 Đồ án 1 defense structured around:
   - **Section 1 — Executive Summary & Problem Statement:** Motivation, lifecycle fragmentation challenges in CV projects, and `one Workflow = one end-to-end lifecycle attempt` scope rule.
   - **Section 2 — Architectural Design (`ADR 0001`, `ADR 0003`, `ADR 0004`):** Modular Monolith rationale, 7 Core modules & strict table ownership matrix, dependency direction (`AR-01`..`AR-07`), and AST-enforced boundary invariants.
   - **Section 3 — Capability-Oriented Domain Contract & Plugin Runtime:** Protocol contracts (`Validation`, `Preprocessing`, `Training`, `Evaluation`, `QualityGatePolicyProvider`), `LocalPythonPluginLoader`, SHA-256 package hashing, exact release pinning, and Session-free `verify_capability_snapshot`.
   - **Section 4 — Coarse-Grained Workflow State Machine, Concurrency & Transaction Design:** 8-state `WorkflowState` model, derived display stages, distinction between `VALIDATION_FAILED`/`GATE_FAILED`/`REJECTED` and technical `FAILED`, short `Tx1..Tx4` transactions with zero DB locks across plugin/artifact work, `Workflow`-first `SELECT ... FOR UPDATE` ordering, and `ReviewDecision` write-failure retry preservation.
   - **Section 5 — Artifact Integrity (`LocalArtifactStore`) & Persistence Model:** 16-table PostgreSQL schema, non-duplication provenance rules (`LDM-01`..`LDM-48`), `.seal.<uuid>.bin` staging, `fstat`/`lstat` stability checks, `os.fsync`, exclusive publication, and readback verification.
   - **Section 6 — Domain Extensibility Validation (`PrimaryCVPlugin` vs `SecondaryDetectionPlugin`):** Binary PGM/PNG codec, supervised classification vs 2D bounding-box localization/IoU evaluation, shared contract suite results, and empirical proof of zero Core code modification (`0` Core lines changed to onboard the second domain).
   - **Section 7 — Auditability & Full 13-Node Provenance Reconstruction:** Public-interface DAG reconstruction for `Workflow`, `ModelVersion`, and `ReviewDecision`, including non-fabrication on early termination.
   - **Section 8 — Verification Evidence Matrix, Honest Limitations & Future Work:** Summary of unit, contract, architecture, migration, integration, and 14+ E2E results against [Implementation Plan §§71–73](../implementation-plan.md), plus honest boundaries (single-node local filesystem vs deferred Cloud/Linux power-loss Gates B/C, single-process invocation guard, deferred Active Learning / Domain Adaptation / distributed workers).
2. **Canonical Handoff Updates (`WP05-C`):**
   - Update `docs/work-packages/README.md` (`WP-01..WP-05` registry rows at `READY_FOR_REVIEW`), `docs/plans/project-roadmap.md` (`HD-02` Wave 1–5 execution summary), `docs/current.md` (consolidated P3 Terminal `READY_FOR_REVIEW` handoff), and `docs/agent/current_stage.md` (retaining valid `agent-current-stage-binding:v1` SHA-256 digests).

## 5. Exclusions

- Zero changes to `src/ai_lifecycle/`, `src/ai_lifecycle_plugins/`, or `migrations/` (unless `@reviewer` raises a specific P2 finding).
- Zero self-approval (`APPROVED` / `DONE`), zero access to `localhost:55432/ai_lifecycle`, zero Git stage/commit/push, `SECURITY HOLD ACTIVE`.

## 6. Modules, Interfaces, and Non-Overlapping Parallel Worker Slices

| Worker Slice | Owned Files (100% Disjoint) | Deliverable |
| --- | --- | --- |
| **`WP05-A` (Clean Migration Qualification, Demo Rehearsal & Final Verification Suite)** | `tests/integration/test_wp05_clean_migration_qualification.py`, `docs/verification-evidence/WP-05/` | Empty `base -> head` + 16-table preservation proof, CLI/API demo transcripts, full `verify.ps1`/pytest/whitespace/preservation receipts |
| **`WP05-B` (User, Demo & Testing Guides)** | `README.md`, `docs/demo-guide.md`, `docs/testing.md` | Complete setup, CLI/API demo walkthroughs, and 5-layer testing documentation |
| **`WP05-C` (Technical Report & Terminal Handoff Navigation)** | `docs/technical-report.md`, `docs/work-packages/README.md`, `docs/plans/project-roadmap.md`, `docs/current.md`, `docs/agent/current_stage.md` | Defense-ready SE121 technical report and P3 Terminal `READY_FOR_REVIEW` handoff |

Note: `WP05-B` and `WP05-C` author documentation concurrently while `WP05-A` executes migration and demo rehearsals; `WP05-A` runs final whole-repo whitespace, `check_agent_state.py --json`, `verify.ps1`, and SHA-256 preservation checks **after** `WP05-B` and `WP05-C` finish writing all Markdown files so the final receipts bind the exact terminal bytes!

## 7. Milestones & Operational Checklist

- [ ] **M1 — Clean-DB `base -> head` & 16-Table Historical Preservation (`WP05-A`):** Implement and run `test_wp05_clean_migration_qualification.py` on `localhost:55432/ai_lifecycle_m2_migration_test`.
- [ ] **M2 — Reproducible CLI & HTTP API Demo Rehearsals (`WP05-A`) + Documentation Authoring (`WP05-B`, `WP05-C`):** Rehearse both plugins via CLI and API while authoring `README.md`, `docs/demo-guide.md`, `docs/testing.md`, and `docs/technical-report.md`.
- [ ] **M3 — Canonical Handoff Updates & Final Whole-Repo Gate Execution (`WP05-C` -> `WP05-A`):** Update `docs/work-packages/README.md`, `docs/plans/project-roadmap.md`, `docs/current.md`, and `docs/agent/current_stage.md`; run full Ruff, `mypy`, pytest, `verify.ps1`, `GOV-WS-001` whitespace checks, `check_agent_state.py --json`, `git diff --cached --stat`, and `wp05-preservation.json` SHA-256 comparison against `WP-01/preflight.json`.
- [x] **M4 — Terminal Independent Review and P3 handoff:** The [record of independent review p0-mvp-closure-2026-11-19-r01](../reviews/p0-mvp/p0-mvp-closure-2026-11-19-r01-transcription.md) records the consolidated verdict for WP-01 through WP-05.

## 8. Acceptance Criteria and Definition of Done

1. All [Implementation Plan §§71–73](../implementation-plan.md) Functional, Architectural, and Verification completion criteria are satisfied and evidenced under `docs/verification-evidence/WP-01..WP-05/`.
2. Empty-DB `base -> d83e5a17c402` migration and 16-table historical preservation pass on `ai_lifecycle_m2_migration_test`; full pytest + `verify.ps1` pass on `ai_lifecycle_m2_test`.
3. `README.md`, `docs/demo-guide.md`, `docs/testing.md`, and `docs/technical-report.md` are complete, link-valid, UTF-8/LF clean, and faithful to actual executed commands and architecture.
4. `scripts/check_agent_state.py --json` exits `0`, `.git/index` and `HEAD` match preflight byte-for-byte, and every protected baseline file matches its `WP-01/preflight.json` SHA-256 digest (with only the explicitly authorized `workflow/schemas.py` additive failure-reason extension documented in `ADR 0004`).
5. `@reviewer` issues a qualifying Terminal Independent Review `PASS`, and the swarm stops at `READY_FOR_REVIEW` with zero self-approval.

## 9. Test Strategy

- **Migration Qualification (`tests/integration/test_wp05_clean_migration_qualification.py`):** Full 9-revision `base -> d83e5a17c402` empty-DB build, metadata parity, and multi-stage historical row preservation on `ai_lifecycle_m2_migration_test`.
- **Full Regression Pyramid:** Unit + Contract + Architecture + Integration + E2E suites executed together via pytest and `scripts/verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'`.
- **Documentation, Whitespace & Governance QA:** UTF-8/no-BOM/LF/no-trailing-whitespace/single-EOF-LF byte scan across all new/modified `WP-01..WP-05` files, relative Markdown link check, `check_git_whitespace.py --cached`, `check_agent_state.py --json`, and `wp05-preservation.json` audit.

## 10. Migration and Recovery

- Verifies, without altering, the complete 9-revision P0 migration chain culminating at `d83e5a17c402`.
- Strictly isolated to `localhost:55432/ai_lifecycle_m2_migration_test` (destructive roundtrip) and `localhost:55432/ai_lifecycle_m2_test` (non-destructive persistence/E2E); `localhost:55432/ai_lifecycle` remains untouched.

## 11. Impact & Conflict Analysis, Risks, and Open Questions

| Surface | Assessment & Disposition |
| --- | --- |
| **Requirements & authority** | Governed by `HD-01` ([ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md)) and `HD-02` ([ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md)), terminating at P3 `READY_FOR_REVIEW`. |
| **Governance checker compatibility** | `docs/plans/checkpoint-4.2b-tasks.md` and `docs/plans/checkpoint-4.2b.md` remain untouched during `WP-05` so `docs/agent/current_stage.md`'s `agent-current-stage-binding:v1` SHA-256 digests remain 100% valid. |
| **Protected baseline preservation** | Automated SHA-256 comparison against `docs/verification-evidence/WP-01/preflight.json` proves zero unintended drift across S1, M1, M3 R&D, `pyproject.toml`, `uv.lock`, `.git/index`, and `.git/config`. |

## 12. Decisions and Rationale

- **Dedicated `test_wp05_clean_migration_qualification.py` rather than mutating historical migration tests:** Preserves M2-007 (`test_preprocessing_migrations.py`), `WP-02` (`test_wp02_migrations.py`), and `WP-03` (`test_wp03_migrations.py`) intact while testing the complete 16-table chain end-to-end from empty `base`.
- **Final verification run sequenced after all documentation edits:** Ensures every byte of `README.md`, `docs/demo-guide.md`, `docs/testing.md`, `docs/technical-report.md`, and handoff files is covered by the final whitespace, governance, and review-subject SHA-256 receipts.

## 13. Progress

- [x] `2026-11-18`: Authored complete `WP-05` specification and ExecPlan under `HD-02`.
- [x] Complete Wave 1 Independent Plan Review (`@reviewer`).
- [x] Execute M1–M3 qualification, demo rehearsal, documentation, and verification in Wave 5 after `WP-04` passes review (`2026-11-19`).
- [x] Record the completed terminal review and Maintainer acceptance under [HD-03](../adr/0005-hd03-p0-mvp-human-acceptance.md).

## 14. Surprises & Discoveries

- Keeping `docs/plans/checkpoint-4.2b-tasks.md` and `docs/plans/checkpoint-4.2b.md` untouched in `WP-05` while recording P0 `WP-01..WP-05` status in `docs/work-packages/README.md`, `docs/plans/project-roadmap.md`, `docs/current.md`, and the prose top section of `docs/agent/current_stage.md` satisfies `scripts/check_agent_state.py` without disturbing any frozen 4.2B section fingerprint (`M3-001`, `P0-P16`, `C1-C4`).

## 15. Verification Results & Review Status

- **Verification status:** `PASS`
  - Clean migration qualification: `tests/integration/test_wp05_clean_migration_qualification.py` (Phase A empty-DB migration `base -> d83e5a17c402`, compare_metadata == [], 16 tables; Phase B multi-stage historical data preservation across `b62f4e9a730c` -> `c41d8f20a91b` -> `d83e5a17c402` and 13-node DAG reconstruction; `1 passed in 88.53s`).
  - CLI & FastAPI demo rehearsals: `docs/verification-evidence/WP-05/demo-rehearsal.log` (7 parts completed, 0 leftover rows across all 16 tables).
  - Static & typing checks: `ruff check` (PASS), `ruff format --check` (PASS), `mypy` (PASS, 208 files).
  - Governance postflight: `scripts/check_agent_state.py --json` exits 0 with `"status": "PASS"`.
  - DB postflight: `docs/verification-evidence/WP-05/db-postflight.json` (0 rows across all 16 tables).
  - Baseline preservation: `docs/verification-evidence/WP-05/wp05-preservation.json` (`staged_diff_count = 0`).
  - Byte hygiene: `GOV-WS-001` (zero BOM, LF-only, zero trailing whitespace).
- **Review / approval status:** The [record of independent review p0-mvp-closure-2026-11-19-r01](../reviews/p0-mvp/p0-mvp-closure-2026-11-19-r01-transcription.md) issued **PASS WITH NON-BLOCKING NOTES**. The Maintainer accepted WP-05 under [HD-03](../adr/0005-hd03-p0-mvp-human-acceptance.md).

## 16. Outcomes & Retrospective / Final Handoff

- **Achieved:** Complete end-to-end hardening, clean migration qualification, demo rehearsal, operational documentation, technical report, and sealed verification receipts for `WP-05`.
- **Final handoff:** P0 MVP and WP-01 through WP-05 are DONE. [HD-03](../adr/0005-hd03-p0-mvp-human-acceptance.md) ratifies `ebb1465` ex post and authorizes one local governance-regularization commit. SECURITY HOLD ACTIVE.
- **Git recording boundary:** HD-03 authorizes one local governance follow-up, including the accepted review transcription and snapshot. The [current handoff](../current.md#hd-03-git-recording-boundary) records the scope and source evidence.
- **Verification boundary:** The migration, demo, static and governance receipts support the accepted terminal qualification. The retained evidence does not contain a standalone DB-enabled `verify.ps1` PASS receipt.

## 17. Post-HD-03 Submission/Defense Hardening handoff

The [2026-11-20 Maintainer decision](../adr/0006-p0-submission-defense-hardening-acceptance.md)
accepts the 12 subjects bound by
[Independent Review r02](../reviews/p0-mvp/p0-defense-hardening-2026-11-20-r02.md),
with verdict **PASS WITH NON-BLOCKING NOTES**. The review and the exact
[readiness handoff](../current.md#draft-qa-candidate-retention-migration--2026-11-20)
retain the executed qualification and Draft-QA round-trip evidence.

**P0 MVP = DONE.** **SUBMISSION/DEFENSE HARDENING = ACCEPTED.** The local
hardening commit is the P0 MVP code freeze baseline upon passing final
postflight. **SECURITY HOLD ACTIVE.**
