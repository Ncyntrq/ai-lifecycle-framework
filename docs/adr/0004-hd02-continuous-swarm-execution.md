# ADR 0004 — Maintainer Decision `HD-02`: Continuous Swarm Execution (`WP-01 -> WP-05`), Test DB Targets, and 100% Stdlib P0 Domain Plugins

- **Status:** Accepted by Maintainer Decision `HD-02` (2026-11-18, Asia/Bangkok)
- **Date:** 2026-11-18
- **Scope:** P0 / Đồ án 1 continuous execution across `WP-01 -> WP-05` to a single P3 Terminal `READY_FOR_REVIEW` stop at the end of `WP-05`, targeting early code-freeze `2026-12-08`, hard code-freeze `<= 2026-12-15`, and final defense `2026-12-20`
- **Governing authorities:** [AGENTS.md](../../AGENTS.md), [PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), [Continuous Execution Governance](../agent/continuous_execution.md), [Review Contract](../agent/review_contract.md), [Scope](../scope.md), [Implementation Plan](../implementation-plan.md), [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Lifecycle Data Model](../lifecycle-data-model.md), [Workflow State Model](../workflow-state-model.md), [ADR 0001 — Modular Monolith](../decisions/ADR-001-modular-monolith.md), [ADR 0003 — P0 Deadline Rebaseline](0003-p0-local-artifactstore-rebaseline.md)

## Context

Under Maintainer Decision `HD-01` ([ADR 0003](0003-p0-local-artifactstore-rebaseline.md)), `LocalArtifactStore` (`src/ai_lifecycle/infrastructure/local_artifact_store.py`) was established as the official P0 artifact storage engine, `WP-01` ([WP-01](../work-packages/product-4.2b/WP-01.md)) completed its offline implementation and static/unit/contract/architecture verification, and the remaining P0 critical path was consolidated into `WP-02` through `WP-05` ahead of the mandatory `2026-12-20` defense deadline.

Three operational and architectural gates remained before continuous execution could complete `WP-01 -> WP-05`:

1. **Continuous multi-package execution and review boundary:** `WP-01` stopped at the `Database target safety` trust boundary, and `WP-02..WP-05` required explicit P1–P3 admission, full 8-element Definition-of-Ready specifications and ExecPlans, per-package independent review rules, and a single terminal `READY_FOR_REVIEW` stop without self-approval or Git mutations.
2. **Database target and migration authority:** Live PostgreSQL verification for `WP-01..WP-05` and the two remaining schema migrations (`WP-02` for Phases VII–VIII and `WP-03` for Phases IX–X) required explicit authorization naming the dedicated loopback test databases while keeping the main development database `ai_lifecycle` strictly untouched.
3. **Offline dependency-free real Computer Vision plugins:** Under `SECURITY HOLD ACTIVE` and locked `pyproject.toml`/`uv.lock` constraints (`0` new packages, `0` network downloads), Phases XI and XII required concrete, deterministic, real image-processing and 2D detection plugins implemented purely in Python 3.12 standard library + the existing repository stack.

## Decision

Under Maintainer Decision `HD-02` (2026-11-18):

### 1. Continuous `/swarm` Execution & P3 Terminal Gate Map (`WP-01 -> WP-05`)

1. **Admitted P1–P3 Execution Envelope:** Continuous `/swarm` execution (`PLAN + IMPLEMENT + VERIFY + INDEPENDENT SWARM REVIEW`) is authorized across the ordered lane `WP-01 -> WP-02 -> WP-03 -> WP-04 -> WP-05` to a **single P3 Terminal `READY_FOR_REVIEW` stop** at the end of `WP-05` ([Continuous Execution Governance §Terminal review and acceptance](../agent/continuous_execution.md#terminal-review-and-acceptance)).
2. **Per-WP Independent Swarm Review Gate:** Before advancing from `WP-k` to `WP-(k+1)`:
   - Every required offline check, static check, architecture check, and authorized PostgreSQL check for `WP-k` must reach `VERIFIED` with retained sanitized evidence under `docs/verification-evidence/WP-0k/`.
   - A dedicated, strictly **read-only** swarm reviewer (`@reviewer`, who never creates, edits, formats, or deletes repository files, never modifies `.git`, and never runs write-capable database operations) must inspect the actual subject bytes and verification receipts and issue an explicit `PASS` or `PASS WITH NON-BLOCKING NOTES` verdict.
   - Wave 1 additionally requires `@reviewer`'s Independent Plan & Architecture Review `PASS` (or `PASS WITH NON-BLOCKING NOTES`) on this ADR and all 8 `WP-02..WP-05` specification and ExecPlan documents before any `WP-02` implementation edits begin.
   - Any `FAIL` verdict halts forward progression, triggers bounded P2 remediation within the affected WP, reruns all invalidated checks, and requires independent re-review closure by `@reviewer`.
3. **Strict Prohibition on Self-Approval, Git Mutation, and Publication:**
   - Swarm agents must **never** mark any Work Package or canonical task `APPROVED` or `DONE`; human acceptance remains reserved exclusively for the Maintainer after the terminal `WP-05` `READY_FOR_REVIEW` handoff.
   - Swarm agents must perform **zero** `git add`, `git stage`, `git commit`, `git reset`, `git checkout`, branch switches, or remote operations. `.git/index` and `HEAD` (`1b8c384494cf043421315e8a7e1de50e6f033283`) must remain byte-for-byte unchanged.
   - `SECURITY HOLD` remains **ACTIVE** across all waves.

| Wave / Package | Scope & Canonical Phases | Alembic Head | Mandatory Verification Gate | Independent Swarm Review Gate | Advancement Rule |
| --- | --- | --- | --- | --- | --- |
| **Wave 1 (`WP-01` + Planning)** | [WP-01](../work-packages/product-4.2b/WP-01.md) live DB closure (`M4-003`/`M5-001`) + `ADR 0004` + `WP-02..WP-05` specs/ExecPlans | `b62f4e9a730c` | `test_source_preprocessing.py`, `tests/integration`, `verify.ps1` on `ai_lifecycle_m2_test`; byte/link/whitespace QA on 9 planning docs | `@reviewer` WP-01 Implementation Review + `WP-02..WP-05` Plan Review | Both verdicts `PASS` / `PASS WITH NON-BLOCKING NOTES` required before `WP-02` |
| **Wave 2 ([WP-02](../work-packages/product-p0/WP-02.md))** | Phase VII (`model_lifecycle` + `ModelTrainingCoordinator`) + Phase VIII (`evaluation` runs/results/evaluator/gate + `ModelEvaluationCoordinator`) | `c41d8f20a91b` | Ruff, strict `mypy`, unit/contract/arch suites, `test_wp02_migrations.py` on `ai_lifecycle_m2_migration_test`, `verify.ps1` on `ai_lifecycle_m2_test` | `@reviewer` WP-02 Implementation Review ([ExecPlan](../plans/checkpoint-wp02-training-evaluation.md)) | Qualifying `PASS` required before `WP-03` |
| **Wave 3 ([WP-03](../work-packages/product-p0/WP-03.md))** | Phase IX (`human_review` + `HumanReviewCoordinator`) + Phase X (`audit_provenance`: `AuditEvent` + public-API `ProvenanceQueryService`) | `d83e5a17c402` | Ruff, strict `mypy`, unit/contract/arch suites, `test_wp03_migrations.py` on `ai_lifecycle_m2_migration_test`, `verify.ps1` on `ai_lifecycle_m2_test` | `@reviewer` WP-03 Implementation Review ([ExecPlan](../plans/checkpoint-wp03-review-provenance.md)) | Qualifying `PASS` required before `WP-04` |
| **Wave 4 ([WP-04](../work-packages/product-p0/WP-04.md))** | Phase XI (`primary_cv`) + Phase XII (`secondary_detection`) + Phase XIII Part A (`WorkflowOrchestrator`, FastAPI routes, CLI, 11+ E2E suites) | `d83e5a17c402` | Ruff, strict `mypy`, shared `tests/contract/`, AST boundary tests, all 11+ E2E scenarios + split dataset tests, `verify.ps1` on `ai_lifecycle_m2_test` | `@reviewer` WP-04 Implementation Review ([ExecPlan](../plans/checkpoint-wp04-plugins-orchestrator-api-cli.md)) | Qualifying `PASS` required before `WP-05` |
| **Wave 5 ([WP-05](../work-packages/product-p0/WP-05.md))** | Phase XIII Part B: clean `base -> head` migration proof, CLI+API demo rehearsal, `README.md`, `demo-guide.md`, `testing.md`, `technical-report.md` | `d83e5a17c402` | Empty-DB `base -> head` + preservation check, CLI/API rehearsals across both plugins, `verify.ps1`, `GOV-WS-001`, `check_agent_state.py`, baseline SHA-256 audit | `@reviewer` Terminal WP-05 & Whole-Package Review ([ExecPlan](../plans/checkpoint-wp05-hardening-demo-report.md)) | **STOP at P3 Terminal `READY_FOR_REVIEW`** for Maintainer Human Acceptance |

### 2. Dedicated Local PostgreSQL Targets & Cohesive Additive Migrations

1. **Authorized Loopback Targets Only:**
   - Persistence, integration, E2E, and standard verification runner target: `localhost:55432/ai_lifecycle_m2_test` (with `docker compose up -d db` permitted on local `127.0.0.1:55432`).
   - Disposable migration roundtrip, empty-DB `base -> head`, and historical data preservation target: `localhost:55432/ai_lifecycle_m2_migration_test`.
   - **Strict Isolation of Main Database:** `localhost:55432/ai_lifecycle` is **strictly off-limits**—zero connections, queries, schema inspections, stamps, upgrades, or downgrades.
   - **Zero Credential Exposure:** `.env` contents, database passwords, and raw `DATABASE_URL` strings must never be printed to stdout/stderr, written to verification logs, or posted on the swarm board.
2. **Two Cohesive Additive Alembic Revisions & Guard Synchronization:**
   - `WP-02` introduces exactly one cohesive additive revision `c41d8f20a91b` (`down_revision = "b62f4e9a730c"`) creating `training_runs`, `model_versions`, `evaluation_runs`, `evaluation_results`, and `quality_gate_results` with `ondelete="RESTRICT"` foreign keys and P0 uniqueness constraints.
   - `WP-03` introduces exactly one cohesive additive revision `d83e5a17c402` (`down_revision = "c41d8f20a91b"`) creating `review_tasks`, `review_decisions`, and `audit_events`.
   - `WP-04` and `WP-05` introduce **zero** schema changes (`d83e5a17c402` is the final P0 Alembic head).
   - Alongside `c41d8f20a91b` (`WP-02`) and `d83e5a17c402` (`WP-03`), `migrations/env.py`, `tests/integration/database_target_guard.py`, and `tests/unit/test_database_target_guard.py` are updated in lockstep so read-only revision admission and `alembic check` remain fail-closed at the exact current head, while `tests/integration/test_preprocessing_migrations.py` remains untouched as historical M2-007 evidence.

### 3. 100% Python 3.12 Stdlib + Existing Stack Domain Plugin Architecture

1. **Zero New Dependencies & Zero Network Access:** `pyproject.toml` and `uv.lock` remain byte-for-byte unchanged (`0` added runtime or development dependencies; `0` internet/model/dataset downloads).
2. **Primary Computer Vision Plugin (`src/ai_lifecycle_plugins/primary_cv/`, Phase XI):**
   - Implements real binary **PGM (`P5`)** and **PNG** (8-bit grayscale and RGB using stdlib `struct` and `zlib` with scanline filter reconstruction and CRC-32 validation) image parsing and writing.
   - Implements `ValidationCapability` (manifest + binary header/CRC/dimension/label validation), `PreprocessingCapability` (deterministic spatial resize, `[0.0, 1.0]` pixel normalization, and block intensity/gradient feature extraction written to Core-assigned staging and sealed via `LocalArtifactStore`), `TrainingCapability` (deterministic supervised regularized linear / nearest-centroid numerical weight fitting persisted as structured weights via `LocalArtifactStore`), `EvaluationCapability` (exact `accuracy`, `precision`, `recall`, `macro_f1`), and `QualityGatePolicyProvider`.
3. **Secondary Extensibility Plugin (`src/ai_lifecycle_plugins/secondary_detection/`, Phase XII):**
   - Implements a genuinely distinct **2D Object/Region Bounding-Box Detection** domain on binary PGM/PNG images paired with `[x_min, y_min, x_max, y_max, class_label]` annotations.
   - Implements proportional box-aware image preprocessing, deterministic foreground template/contrast & box-prior fitting persisted via `LocalArtifactStore`, greedy NMS bounding-box localization, and exact 2D IoU matching computing `mean_iou`, `precision`, `recall`, and `detection_f1` + `QualityGatePolicyProvider`.
   - Integrates exclusively through `ai_lifecycle.domain_contract` and `PluginResolver`/`verify_capability_snapshot` with **zero `if domain == ...` or plugin-specific branching in `src/ai_lifecycle/`**, reusing the shared `tests/contract/` verification suite.

### 4. Protected Baselines & Bounded Additive Extension Rule

1. **Byte-for-Byte Protected Files Across All Waves (`WP-01..WP-05`):**
   - Byte-pinned S1 & M3 R&D artifacts: `src/ai_lifecycle/infrastructure/artifact_store.py`, `src/ai_lifecycle/infrastructure/_artifact_store_offline.py`, `src/ai_lifecycle/infrastructure/_artifact_store_gcs_offline.py`, `src/ai_lifecycle/infrastructure/_artifact_store_gcs_transport.py`, `src/ai_lifecycle/infrastructure/_artifact_store_gcs_windows.py`, `src/ai_lifecycle/common/artifact_reference.py`, and all `tests/unit/test_artifact_store_*.py` and `tests/unit/test_cloud_artifact_*.py` suites.
   - Lockfiles and governance/historical records: `pyproject.toml`, `uv.lock`, `docs/adr/0001-validation-invocation-concurrency.md`, `docs/adr/0002-artifactstore-cloud-mvp.md`, `docs/adr/0003-p0-local-artifactstore-rebaseline.md`, frozen sections `M3-001` / `P0-P16` / `C1-C4` in `docs/plans/checkpoint-4.2b.md`, all pre-existing `docs/reviews/` and `docs/review-snapshots/` files, `tests/integration/test_preprocessing_migrations.py`, and 7 of the 8 4.2B M1 files (`common/immutable_json.py`, `dataset/errors.py`, `dataset/preprocessing_contracts.py`, `plugin_management/verification_contracts.py`, `workflow/preprocessing_contracts.py`, `tests/architecture/test_import_boundaries.py`, `tests/unit/test_preprocessing_contracts.py`).
2. **Scoped Post-Wave-1 Additive Extension of `workflow/schemas.py`:**
   - During Wave 1, zero existing files are edited by planning so `WP-01` is reviewed against the exact unchanged M1 SHA-256 of `src/ai_lifecycle/workflow/schemas.py`.
   - Starting in Wave 2 (`WP-02`) and Wave 3 (`WP-03`), `WorkflowFailureReason` in `src/ai_lifecycle/workflow/schemas.py` is **additively** extended (following 4.2B M1's exact precedent and `.agent/PLANS.md` review-of-changed-scope rule) to accept `TrainingFailureCode`, `ModelRegistrationFailureCode`, `EvaluationFailureCode`, `QualityGateFailureCode`, and `ReviewTaskFailureCode` alongside `PreExecutionFailureCode`, `ValidationFailureCode`, and `PreprocessingFailureCode`, preserving 100% backward compatibility with all existing `WorkflowSnapshot` payloads and unit tests.

## Consequences & Trade-offs

- **High-integrity velocity under deadline pressure:** Combining per-WP independent read-only review with a single P3 terminal `READY_FOR_REVIEW` stop eliminates chat round-trip stalls across `WP-01..WP-05` while preserving strict module ownership, fail-closed database safety, short transaction boundaries, and independent verification before every milestone transition.
- **Deterministic CPU-only CV models vs deep neural research:** Using stdlib binary PGM/PNG codecs and deterministic supervised numerical classifiers/detectors guarantees sub-second reproducibility, zero GPU/network flakiness, and 100% offline clean-clone execution while honestly framing model accuracy within the project's non-goal rule ([Scope §2](../scope.md): this project is a lifecycle framework contribution, not novel CV model research).
