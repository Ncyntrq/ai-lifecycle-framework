# Checkpoint 4.2B — Optional Source Preprocessing & `LocalArtifactStore` Foundation

Under Maintainer Decision `HD-01 — P0 Deadline Rebaseline` (2026-11-18,
[ADR 0003](adr/0003-p0-local-artifactstore-rebaseline.md)), Checkpoint 4.2B delivers the
official P0 `LocalArtifactStore`, a Session-free capability snapshot verifier, and the
guarded `SourcePreprocessingCoordinator` across short independent transactions. `M3-005`
(Linux-native S3 primitives), Linux/ext4 qualification (`Gates B/C`), and Cloud
`Gates B/C` are formally `DEFERRED / Future Work`, while accepted offline M3 results are
preserved intact as R&D evidence.

Status: **DONE for P0 local scope** under [HD-03](adr/0005-hd03-p0-mvp-human-acceptance.md). The consolidated independent review and WP-01 live PostgreSQL receipts support the accepted local checkpoint. The [taskboard](plans/checkpoint-4.2b-tasks.md#hd-03--p0-mvp-human-acceptance--2026-11-19) records the standalone runner evidence limitation.

## Public APIs and Authorization

### 1. Official P0 `LocalArtifactStore` (`ai_lifecycle.infrastructure`)

```python
from pathlib import Path
from ai_lifecycle.infrastructure import LocalArtifactStore

store = LocalArtifactStore(Path("var/artifacts"))
descriptor = store.put(b"bytes", "models/run-1/weights.bin", metadata={"epoch": 1})
assert store.verify(descriptor.artifact_ref, descriptor.artifact_hash)
```

Implements both:
- Conceptual `ArtifactStore` protocol (`put`, `get`, `exists`, `verify`) across
  `ALLOWED_AREAS = {"datasets", "prepared", "models", "evaluations", "plugins"}`.
- Controlled 4.2B Q1/D1 preprocessing staging and sealed publication
  (`allocate_preprocessing_staging`, `publish_prepared_artifact`), reusing S1's byte-pinned
  [artifact_store.py](file:///e:/source/repos/ai-lifecycle-framework/src/ai_lifecycle/infrastructure/artifact_store.py)
  lexical reference validator without modifying S1 source or tests.

Honest local durability guarantees:
- Rejects path traversal, non-ASCII/device names, `.part` partial files, symlinks, and Windows junctions at every segment.
- Streams bytes into an exclusive Core-owned `.seal.<uuid>.bin` temporary file, verifying pre/post `os.fstat`/`os.lstat` stability and `sha256:` digests before publication.
- Flushes data via `os.fsync`, publishes exclusively without overwrite (`os.rename` on Windows, `os.link`/`os.unlink` on POSIX), and reopens/rehashes `artifact.bin` before returning `PublishedPreparedDataDescriptor`.
- Hardware power-loss filesystem crash proofs remain deferred with `Gates B/C`.

### 2. Session-Free Capability Verifier (`ai_lifecycle.plugin_management`)

```python
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    verify_capability_snapshot,
)

resolved = verify_capability_snapshot(verification_input)
```

- Preserves `PluginResolver.resolve_exact` untouched.
- Revalidates `PluginCapabilityVerificationInput.model_validate(command)` at entry (`NOTE-M4-PLAN-03`), verifies executable artifact SHA-256 hash and capabilities without any SQLAlchemy `Session`, and supports all `PluginCapability` enum values (`VALIDATION`, `PREPROCESSING`, `TRAINING`, `EVALUATION`, `QUALITY_GATE_POLICY`).

### 3. `SourcePreprocessingCoordinator` & R1 Option 2 (`ai_lifecycle.workflow`)

```python
from ai_lifecycle.infrastructure import LocalArtifactStore
from ai_lifecycle.infrastructure.database import get_session_factory
from ai_lifecycle.workflow import SourcePreprocessingCoordinator

coordinator = SourcePreprocessingCoordinator(get_session_factory(), LocalArtifactStore(...))
outcome = coordinator.execute_preprocessing_if_required(workflow_id, actor)
```

- Requires `Role.ML_ENGINEER` before DB access and enforces initiating `Workflow` ownership, `IN_PROGRESS` state, and committed valid `ValidationResult`.
- **Disabled branch (`preprocessing_config=None`):** Returns `PreprocessingExecutionOutcome(preprocessing_required=False, operation=None, artifact=None)` with zero `PreprocessingOperation` created and zero capability verification.
- **R1 Option 2 (`PreprocessingInvalidConfigurationOutcome`):** When a historical `Workflow` holds malformed `lifecycle_config`, `Tx1` atomically commits `Workflow -> FAILED` (`stage="PREPROCESSING"`, `code="PREPROCESSING_CONTEXT_INVALID"`) with zero `PreprocessingOperation` and returns `PreprocessingInvalidConfigurationOutcome` guarded by an anti-bypass validator confirming `LifecycleConfig.model_validate` fails.
- **Short independent `Tx1`/`Tx2`/`Tx3` transactions:**
  - `Tx1` locks `Workflow` and creates `CREATED` `PreprocessingOperation` (failing cleanly on missing/blank source or disabled/invalid plugin).
  - Outside transactions: allocates staging target and executes `verify_capability_snapshot`.
  - `Tx2` acquires `Workflow` lock before `PreprocessingOperation` lock, rechecks fresh `DatasetVersion` & `PluginRegistration` identities/eligibility, and transitions `CREATED -> RUNNING` only upon clean `Tx2` commit.
  - Outside transactions: executes `handle.preprocess(input)`, revalidates strict `PreprocessingOutput` and `PreprocessingCompletionEnvelope`, and seals/publishes `artifact.bin` via `LocalArtifactStore`.
  - `Tx3` locks `Workflow` before `PreprocessingOperation`, atomically persisting `PreparedDataArtifact` + `SUCCEEDED` (`Workflow` stays `IN_PROGRESS`) or `FAILED` + `Workflow -> FAILED`. A `Tx3` rollback leaves published `artifact.bin` intact as an unreferenced orphan without auto-deletion.

## Evidence & Remaining Gate

- **Static & migration head checks (`static-and-alembic.log`):** `ruff check src migrations tests` PASS, `ruff format --check` PASS (`124` files), strict `mypy src migrations tests` PASS (`124` files), `alembic heads` PASS (`b62f4e9a730c (head)`).
- **Targeted WP-01 unit/contract/architecture suite:** `38 passed, 1 OS-symlink skipped, 0 failed`.
- **Clean product DB-independent suite (`product-offline-pytest.log`):** `685 passed, 19 platform/M3-008/M3-010 skipped, 0 failed` (`13.70s`, exit 0; excludes untracked M3-010 wheel test `test_artifact_store_gcs_windows.py` and repo-history/M2 evidence checks).
- **Repository-wide DB-independent suite (`offline-pytest.log`):** `1,268 passed, 24 skipped, 2 failed` (exit 1; both failures are pre-existing `st_nlink == 5` NTFS hardlinks in untouched `docs/verification-evidence/git-recording-*` M2 retention fixtures outside WP-01 scope).
- **Standard verifier without DB target (`standard-verifier-no-db.log`):** exit 2 (`Ruff lint` PASS, `Ruff format` PASS across 145 files, `Alembic heads` PASS `b62f4e9a730c`, `Index whitespace policy` PASS; `uv run --no-sync mypy` blocked by Application Control `os error 4551`, `Database target safety` failed closed at exit 2, raw-root `--worktree` exceeded 256 MiB candidate cap).
- **Fail-closed DB safety (`db-guard-preflight.log`):** `tests/integration/test_source_preprocessing.py` refused connection without explicit target (`Database-test safety: explicit dedicated test target required`).
- **Final offline sealing receipts:** Whitespace policy (`whitespace-cached.json`, `whitespace-worktree.json`, `scoped-whitespace.json`), preservation audit (`preservation.json`), `check_agent_state.py --json` (`governance-postflight.json`), and offline manifest (`review-subject.json`) are sealed and indexed in [WP-01 Verification Evidence README](verification-evidence/WP-01/README.md).
- **Live PostgreSQL integration (`HD-02`, `localhost:55432/ai_lifecycle_m2_test`):** Recorded in [WP-01 DB Integration Evidence](verification-evidence/WP-01/db-integration/README.md) and resealed in [review-subject-r02.json](verification-evidence/WP-01/db-integration/review-subject-r02.json): `alembic heads` == `alembic current` (`b62f4e9a730c (head)`), `alembic check` PASS (`No new upgrade operations detected.`), existing `tests/integration` modules PASS (`195 passed, 1 skipped`), and remediated `tests/integration/test_source_preprocessing.py` PASS (`6 passed in 9.42s`, zero `src/` edits, read-only postflight verified `0` rows across all 8 fixture tables).
- **Remaining gate before Checkpoint 4.2B closure:** WP-01 Independent Implementation Review, terminal full-repository `verify.ps1` qualification in `WP-05`, and Human Acceptance.
