# ADR 0003 — P0 Deadline Rebaseline, Official `LocalArtifactStore`, and 5-WP Critical Path

- **Status:** Accepted by Maintainer Decision `HD-01 — P0 Deadline Rebaseline` (2026-11-18, Asia/Bangkok)
- **Date:** 2026-11-18
- **Scope:** P0 / Đồ án 1 completion through defense deadline **2026-12-20** (hard code-freeze **<= 2026-12-15**, early target code-freeze **2026-12-08**)
- **Governing authorities:** [Scope](../scope.md), [Implementation Plan](../implementation-plan.md), [ADR 0001 — Modular Monolith](../decisions/ADR-001-modular-monolith.md), [ADR 0002 — Cloud ArtifactStore MVP](0002-artifactstore-cloud-mvp.md), [Continuous Execution Governance](../agent/continuous_execution.md)

## Context

As of `2026-11-18`, checkpoints 1 through 4.2A and Checkpoint 4.2B milestones M1 and M2 are complete, while `M3` remained blocked on `M3-005` (Linux-native `ext4` primitives) and Cloud Gates B/C (`ADR 0002`). Meanwhile, the remaining P0 end-to-end lifecycle capabilities in `docs/scope.md` §3—TrainingRun & ModelVersion (Phase VII), EvaluationRun & QualityGateResult (Phase VIII), Human Review (Phase IX), Audit & Provenance DAG (Phase X), Primary CV & Secondary Extensibility Plugins (Phases XI–XII), and sequential `WorkflowOrchestrator` + CLI/API + 11 E2E scenarios (Phase XIII)—remain unimplemented with 32 calendar days before the mandatory `2026-12-20` deadline.

Implementation Plan §§14–15 already designates `LocalArtifactStore` rooted at `var/artifacts/` as the P0 artifact storage baseline, and §66 explicitly lists cloud storage (S3/MinIO) and production cloud deployment as P0 non-goals.

## Decision

Under Maintainer Decision `HD-01 — P0 Deadline Rebaseline` (2026-11-18):

1. **`LocalArtifactStore` is the official P0 `ArtifactStore`.**
   - Implemented in additive sibling module `src/ai_lifecycle/infrastructure/local_artifact_store.py` (exported from `src/ai_lifecycle/infrastructure/__init__.py`) without altering the byte-pinned S1 module `src/ai_lifecycle/infrastructure/artifact_store.py` or `tests/unit/test_artifact_store_references.py`.
   - Implements **both** the conceptual P0 `ArtifactStore` interface (`put`, `get`, `exists`, `verify` across `datasets`, `prepared`, `models`, `evaluations`, `plugins`) and 4.2B's Q1/D1 controlled preprocessing staging & exclusive sealed publication (`allocate_preprocessing_staging`, `publish_prepared_artifact`).
   - Enforces path confinement, segment-by-segment symlink/junction rejection, `.seal.<uuid>.bin` exclusive staging + pre/post `stat` stability checks, actual-byte `sha256:` verification, `os.fsync` durability barriers, exclusive no-overwrite publication (`os.rename` on Windows, `os.link`/`os.unlink` on POSIX), and post-publication reopen/rehash verification.

2. **Explicit Deferrals (`DEFERRED / Future Work`).**
   - `M3-005` (S3 private Linux-native primitives), Linux-native `ext4` qualification (`Gates B/C`), and Cloud `Gates B/C` (live GCS/S3 provisioning, credentials, token relay) are formally moved to `DEFERRED / Future Work` (post-P0).
   - Accepted offline deliverables (`M3-003` S1, `M3-004` S2, `M3-006` O1, `M3-007` O2, `M3-008` B05 fixture, `M3-009` B04 prototype, `M3-010` F-B04-05 Windows offline candidate, and `ADR 0002`) remain preserved byte-for-byte as historical R&D evidence.
   - `SECURITY HOLD` remains **ACTIVE** (no remote push, cloud access, or publication).

3. **Resolution of Open M4 Architecture Questions (R1 & `NOTE-M4-PLAN-03`).**
   - **R1 Reporting Boundary:** Adopts **Option 2 (`PreprocessingInvalidConfigurationOutcome`)** as the additive stage response variant returned after committing `Workflow -> FAILED` (`stage="PREPROCESSING"`, `code=PREPROCESSING_CONTEXT_INVALID`) on malformed historical `lifecycle_config`, paired with the `NOTE-M4-PLAN-02` anti-bypass validator proving `LifecycleConfig.model_validate` rejects the payload and preserving M1's strict `PreprocessingExecutionOutcome` unchanged.
   - **`NOTE-M4-PLAN-03` Closure:**
     - (a) Tx1 lookup failures: missing source `DatasetVersion` or missing `PluginRegistration` records a Workflow-only `FAILED` (`operation=None`); once both FKs exist, a `CREATED` `PreprocessingOperation` is persisted so blank `manifest_ref` or pre-existing `DISABLED`/`INVALID`/missing-capability registrations atomically transition `CREATED -> FAILED` (`started_at=None`) alongside `Workflow -> FAILED`.
     - (b) Detached preparation errors: `ArtifactStoreError` during staging allocation classifies as `PREPARATION_FAILED` (`CREATED -> FAILED` + `Workflow -> FAILED`); `PluginManagementError` classifies as `PLUGIN_UNAVAILABLE`.
     - (c) Session-free plugin verification: `verify_capability_snapshot` is implemented in `src/ai_lifecycle/plugin_management/resolver.py` and exported via `plugin_management/__init__.py`, revalidating `PluginCapabilityVerificationInput.model_validate(command)` at entry and supporting all `PluginCapability` enum values across fresh independent `Session` instances in Tx1, Tx2, and Tx3.

4. **Consolidated 5-WP P0 Critical Path (Early Code-Freeze Target `2026-12-08`, Hard Cap `<= 2026-12-15`).**
   - **`WP-01` (18/11 – 20/11):** Checkpoint 4.2B Closure, Reusable `LocalArtifactStore` (`M3-011`, `M3-002` P0 local rollup), Session-Free Plugin Verifier (`M4-001`, `M4-004`). Zero new Alembic revisions (remains at `b62f4e9a730c`).
   - **`WP-02` (21/11 – 26/11):** Phase VII (`model_lifecycle`: `TrainingRun`, `ModelVersion`) + Phase VIII (`evaluation`: `EvaluationRun`, `EvaluationResult`, deterministic `QualityGateResult`) in one additive migration.
   - **`WP-03` (27/11 – 01/12):** Phase IX (`human_review`: `ReviewTask`, atomic `ReviewDecision` -> `APPROVED`/`REJECTED`) + Phase X (`audit_provenance`: `AuditEvent` & full DAG lineage query) in one additive migration.
   - **`WP-04` (02/12 – 06/12):** Phase XI (CPU-deterministic real local CV plugin, zero internet downloads) + Phase XII (secondary extensibility plugin, zero Core `if domain == ...`) + Phase XIII Part A (`WorkflowOrchestrator`, thin FastAPI delivery routes, CLI `seed-demo`/`run-workflow`/`review`/`provenance`, and all 11 E2E scenarios).
   - **Early Code-Freeze Target `2026-12-08`** (7-day safety buffer before mandatory hard freeze **`2026-12-15`**).
   - **`WP-05` (09/12 – 18/12; final defense `2026-12-20`):** Phase XIII Part B (clean-clone verification, reproducible demo rehearsal, technical report).

## Honest Support Envelope & Trade-offs

- **Local P0 durability vs OS/hardware crash proofs:** `LocalArtifactStore` provides exclusive staging allocation, symlink/junction confinement, independent `.seal.<uuid>.bin` copy with `os.fstat`/`os.lstat` stability checks, SHA-256 verification, `os.fsync` file barriers, no-overwrite rename/link publication, and post-publication reopen/rehash. Cross-power-loss hardware filesystem crash guarantees and host-level `ext4` mount/ancestor qualification remain explicitly deferred with `Gates B/C` and are never misrepresented as proven on Windows development hosts.
- **Unreferenced orphan retention:** If a database commit in `Tx3` fails or rolls back after `artifact.bin` is published, the published file remains intact on disk without automatic garbage collection, while zero `PreparedDataArtifact` row is persisted.
