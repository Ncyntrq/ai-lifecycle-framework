# ADR 0011 — P0 Post-Freeze Remediation `W2-A` / `CORE-02` (Evaluation Artifact Sealing, `M2`–`M4`) Human Acceptance

## Maintainer decision

On `2026-11-26` (Asia/Bangkok, Decision `A1`), the Maintainer issued explicit **Human Acceptance** and local Git recording authorization for **P0 `W2-A` / `CORE-02` (`M2`–`M4`)**, strictly bounded to the `7` reviewed commit subjects recorded in [Independent Implementation Re-Review Transcription 2026-11-26-r01](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-26-r01.md) (`15,690` bytes, SHA-256 `a3d9b7603e661c227c253a42a4f10c3017a9871954c6959ab51bf5fcd3b867d9`), with verdict **`PASS`** (`0` blocking findings, `0` open non-blocking findings).

That record faithfully transcribes the completed independent post-implementation adversarial re-audit `W2A-QA-R02-20261126` (Swarm Worker `w2a-auditor`, strictly read-only, completed `2026-11-26T02:06:15+07:00`). The [v2 binding and durable snapshot](../review-snapshots/p0-w2a-core02-evaluation-artifact-sealing/2026-11-26-r01.json) (`558,947` bytes, SHA-256 `b7c74d669a773b1cf213b8c5e6a6e804232a2a834366dee99292225d87da87a0`) pins the exact `7` accepted subjects against baseline commit `2e17b02e195729d3ff23b7c624d6584c0ffa5691` (`2e17b02` on `main`).

| Reviewed subject (`7` files total) | Bytes | SHA-256 |
| --- | ---: | --- |
| [docs/plans/checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md](../plans/checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md) | 126,875 | `6cc6da83d7170fc851d9f8b110efb5df90e26b927294e1ffa7761864aa47ab6e` |
| [src/ai_lifecycle/infrastructure/\_\_init\_\_.py](../../src/ai_lifecycle/infrastructure/__init__.py) | 801 | `c2f48a45da1264e76923ae6ff480cb2edd094e435c2fa9f55eb22314c229ef40` |
| [src/ai_lifecycle/infrastructure/local_artifact_store.py](../../src/ai_lifecycle/infrastructure/local_artifact_store.py) | 65,552 | `59a0384efe9d2863ed5855b32e3def9cbeb8eca517555d19649db52b48505d91` |
| [src/ai_lifecycle/workflow/evaluation.py](../../src/ai_lifecycle/workflow/evaluation.py) | 46,678 | `ad47871aff2638ad8a8216fba3822a03d5d6ef091d32ae508d64d2711d115b56` |
| [tests/integration/test_evaluation_and_quality_gate.py](../../tests/integration/test_evaluation_and_quality_gate.py) | 29,595 | `4a8d898662bdba705255b8732cc2ea9e156b1d72350e1ac634f4e0a44886d868` |
| [tests/unit/test_local_artifact_store.py](../../tests/unit/test_local_artifact_store.py) | 45,257 | `fe3dc5be8cf8d65b21e6aa1dcaa343769702704e2969f90e86a4defc5e0041c4` |
| [tests/unit/test_model_evaluation_coordinator.py](../../tests/unit/test_model_evaluation_coordinator.py) | 102,763 | `7de82b7df70a074895a7df620588219c7cddd1bd0db00d36b1cecfd9187b8138` |

- **Accepted Host Trust Assumption (`W2A-D5`, `2026-11-26`):** Following live P0 host qualification (`C:\Program Files\Python312` NuGet Python 3.12.10 x64 `1,322` files PSF Authenticode `Valid`, dedicated non-admin `DESKTOP-KA3IVC3\AILifecycleCore`, protected `C:\ProgramData\ai-lifecycle-framework\{venv,runtime,artifacts}` with `SETUP_SUCCESS=True`, and `AuthzAccessCheck` + 2-account disposable probe `VERIFY_W2A_D5_SUCCESS=True`), the Maintainer accepted `W2A-D5` while explicitly preserving the architectural boundary that P0 plugins run **in-process** with Core ([Implementation Plan §16](../implementation-plan.md#16-in-process-plugin-model), [Architecture §13.4](../architecture.md#134-core-protection)).
- **Preserved Legacy & Plugin Invariants:**
  - `LocalArtifactStore` legacy methods (`put`, `get`, `exists`, `verify`) remain unmodified (`MODIFIED_LEGACY_DEFS: []`, `REMOVED_LEGACY_DEFS: []`).
  - `artifact_store.py`, `evaluation/schemas.py`, Alembic head `d83e5a17c402`, and all three pinned real P0 plugin package digests (`primary-cv-classifier` `1.0.0`, `secondary-bbox-detector` `1.0.0`, `secondary-bbox-detector` `1.0.1`) remain preserved byte-for-byte.

## Preserved predecessors, closed findings, and accepted offline limits

- All five predecessor design review records and their durable v2 snapshots remain preserved byte-for-byte in `archived` state:
  - [2026-11-24-r01](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r01.md) (`2026-11-24-r01.json`)
  - [2026-11-24-r02](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r02.md) (`2026-11-24-r02.json`)
  - [2026-11-24-r03](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-24-r03.md) (`2026-11-24-r03.json`)
  - [2026-11-25-r01](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r01.md) (`2026-11-25-r01.json`)
  - [2026-11-25-r02](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-25-r02.md) (`r05` independent design re-review **`PASS`**; `2026-11-25-r02.json`)
- **Closed findings confirmed:** All `5` findings from initial post-implementation audit `W2A-QA-R01` (`W2A-QA-01`..`W2A-QA-05`) are verified **`CLOSED`** in [2026-11-26-r01.md](../reviews/p0-w2a-core02-evaluation-artifact-sealing/2026-11-26-r01.md) (`0` blocking, `0` open non-blocking).
- **Accepted offline verification limitations:** The Maintainer explicitly accepts the offline limitations recorded in `2026-11-26-r01`:
  1. Live PostgreSQL integration/E2E suites (`tests/integration/*`, `tests/e2e/*`, `alembic current`/`check`, `PG-W2A-01`..`PG-W2A-03`) remain `SKIPPED` under the authorized offline scope (`DATABASE_URL` unset).
  2. Host Windows PowerShell execution policy blocks direct launch of `scripts/verify.ps1`, and Windows Smart App Control blocks `.venv\Scripts\mypy.exe` (`os error 4551`); strict `mypy` passed cleanly via PSF-signed `python.exe` (`uv run --no-sync python -B -m mypy --no-incremental src migrations tests`: `Success: no issues found in 213 source files`), alongside `ruff check`, `ruff format --check`, `alembic heads`, `46` architecture/contract tests, and `969 passed, 1 skipped` P0 product unit tests (`1` pre-existing unprivileged Windows symlink skip at `test_local_artifact_store.py:288`).

## Exclusions, handoff, and local Git recording boundary

- **Explicit exclusions:** `docs/current.md` (updated separately post-commit per Wave 1 / `W1-B` convention), all `14` out-of-scope modified tracked worktree files, all untracked non-W2-A files (including the `5` deferred `M3-010` GCS files preserved per `GOV-HYG-01`), sibling Track 1 Wave 2 packages (`W2-C`, `W2-B`, `W2-D1`, `W2-E`), live PostgreSQL execution, and any remote publication are excluded from this acceptance. Earlier acceptances under [ADR 0007](0007-p0-code-freeze-exception-acceptance.md) through [ADR 0010](0010-p0-w1b-plg01-detection-101-acceptance.md) remain intact.
- **Authorized local Git recording:** Decision `A1` (`2026-11-26`) explicitly authorizes staging and recording strictly the `20` W2-A files (`7` reviewed subjects + this `ADR 0011` + `6` review records `2026-11-24-r01`..`2026-11-26-r01` + `6` durable v2 snapshots) in one local commit on `main`, followed by updating the top handoff section of [docs/current.md](../current.md) with the resulting local commit SHA.
- **Governance status:**
  - **P0 `W2-A` / `CORE-02` (`M2`–`M4`) = HUMAN ACCEPTED (OFFLINE) & AUTHORIZED FOR LOCAL GIT RECORDING**
  - **SECURITY HOLD ACTIVE; no publication authorized.**
