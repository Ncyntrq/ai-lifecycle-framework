# ADR 0010 — P0 Post-Freeze Remediation `W1-B` / `PLG-01` (`secondary-bbox-detector` v1.0.1, `M2`–`M5`) Human Acceptance

## Maintainer decision

On `2026-11-24` (Asia/Bangkok), the Maintainer issued explicit **Human Acceptance** for **W1-B / PLG-01 (`M2`–`M5`)**, strictly bounded to the `15` reviewed files recorded in [Independent Implementation Re-Review Transcription 2026-11-24-r03](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r03.md) (`11,904` bytes, SHA-256 `1b44356eb18633d96ad0263503e18a1418d4918e7176677f9a26987842844249`), and accepted **`PASS WITH NON-BLOCKING NOTES`**.

That record faithfully transcribes the completed external independent OpenAI Codex re-review (session `01a20858-6206-7cf1-9ab8-fe3bb92e6cf8`, turn `01a20c95-a4df-7c22-aa7e-15e08fdf8c7a`, response `msg_08b3d853cb812ba3016b0546dccb3887d0824cfdc8095b9d7c`, completed `2026-11-24T15:12:19+07:00`). The [v2 binding and durable snapshot](../review-snapshots/p0-w1b-plg01-detection-101/2026-11-24-r03.json) (`539,329` bytes, SHA-256 `7b5d555883d12a9c6d92ee665f0bb4d2a92684cbd8b7f277b6a28b68e5bf1d5d`) pins the exact `15` accepted subjects against baseline commit `35292cfe1f767bd6219e8a5613d60deedad7d9d3` (`35292cf` on `main`).

| Reviewed subject (`15` files total) | Bytes | SHA-256 |
| --- | ---: | --- |
| [README.md](../../README.md) | 30,407 | `469c93999d70d6c114189cfd6a383b1fc56a7eb1c078819a69365f97059f0d95` |
| [docs/demo-guide.md](../demo-guide.md) | 39,743 | `c60030ecfe449ba5d9dddeb4dafa6c5ac8eb012ccf8ee128f583e6a2d973a876` |
| [docs/plans/checkpoint-p0-w1b-plg01-detection-101.md](../plans/checkpoint-p0-w1b-plg01-detection-101.md) | 75,967 | `6746b559d3c1884b8cf9ce0bdb4208c5cb12fcad688f6053cae876a8f6af506f` |
| [src/ai_lifecycle/cli/main.py](../../src/ai_lifecycle/cli/main.py) | 11,657 | `f791cbf3f2ab6b8d89ec7e458a952ca8e2e869fb1106ebec92c2df9eaed2ae32` |
| [src/ai_lifecycle/cli/seed.py](../../src/ai_lifecycle/cli/seed.py) | 15,835 | `102de7e5584f6e853328b95f3b006f69df76039f4367ba124ff8be491ddf7646` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_1/__init__.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_1/__init__.py) | 349 | `aa71b5072de9ed4025817c34d27ef6f58689b3586b0755b67a026ac5f9656095` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_1/boxes.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_1/boxes.py) | 6,741 | `52fd1d2925e0bd658b1762b072cc4ab1b7569684790e40355963f563b4b3b003` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py) | 25,658 | `eca69225cd28fc60450bd1ff0939d658e7ca7dd8d71f3d794ddaf9b64b765f80` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_1/image_io.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_1/image_io.py) | 10,130 | `5c2f8e30e98ffd1813c9f75e0cbe4077344b94867e8cc2f2555e62efba7e37fd` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_1/plugin.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_1/plugin.py) | 25,338 | `eca2222067eb4c39887b943793901963f7c0a5bfb5a4c8c70327fd7570f6b367` |
| [tests/contract/test_real_domain_plugins_contract.py](../../tests/contract/test_real_domain_plugins_contract.py) | 12,087 | `a43f7b5714ae091b9e39498ea223b75f5e7bb5da4149b178fe15d31691951cbc` |
| [tests/unit/test_cli.py](../../tests/unit/test_cli.py) | 9,437 | `7d8beb01bbd7205638520ef08a37c3904a5de118c17134251df4c3aa13a1b5b8` |
| [tests/unit/test_model_evaluation_coordinator.py](../../tests/unit/test_model_evaluation_coordinator.py) | 73,015 | `772d2a0e098b8fada9daec956519d1d4b9ce579ea1b7567404b1a2cfa485a47a` |
| [tests/unit/test_secondary_detection_plugin.py](../../tests/unit/test_secondary_detection_plugin.py) | 42,885 | `2650aef851de879d798f3812361320c021bc8cac1abbb4995690fe643ef18fdf` |
| [tests/unit/test_seed_secondary_detection.py](../../tests/unit/test_seed_secondary_detection.py) | 22,199 | `3d3931c33fec5c6f57735c20a7ef8694379ebe0464309daa9d2526f56729797f` |

- **Verified Plugin Artifact Hashes (`LocalPluginArtifactHasher`):**
  - Immutable `1.0.0` (`python://ai_lifecycle_plugins.secondary_detection:plugin`): `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1` (preserved byte-for-byte).
  - Accepted `1.0.1` (`python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin`): `sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`.

## Preserved predecessors, closed findings, and accepted offline limits

- Both predecessor review records and their durable v2 snapshots remain preserved byte-for-byte:
  - [2026-11-24-r01](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r01.md) (independent design re-review **`PASS`** on the pre-implementation ExecPlan; durable snapshot `2026-11-24-r01.json`).
  - [2026-11-24-r02](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r02.md) (independent implementation review **`FAIL`** raising `W1B-IR-01` and `W1B-IR-02`; durable snapshot `2026-11-24-r02.json`).
- **Closed findings confirmed:** Both `W1B-IR-01` (rejecting `sample_count > 0` with empty template while preserving valid `sample_count == 0` classes in `detector.py`) and `W1B-IR-02` (validating `1.0.1` registration and `QualityGatePolicy` before writing any dataset files and isolating `1.0.1` datasets from `1.0.0` in `seed.py`) are verified **`CLOSED`** in [2026-11-24-r03.md](../reviews/p0-w1b-plg01-detection-101/2026-11-24-r03.md).
- **Accepted offline verification limitations:** The Maintainer explicitly accepts both non-blocking offline limitations noted in `2026-11-24-r03`:
  1. Live PostgreSQL integration/E2E suites (`tests/integration/*`, `tests/e2e/*`, `alembic current`/`check`) remain `SKIPPED` under the authorized offline verification scope (`DATABASE_URL` unset).
  2. Host PowerShell execution policy continues to block launching `scripts/verify.ps1` directly on startup.

## Exclusions, handoff, and Git recording boundary

- **Explicit exclusions:** `CORE-02`, `PLG-02`, live PostgreSQL execution, handoff updates in [docs/current.md](../current.md), and any Core/migration/protected-file edits are excluded from this acceptance. Earlier acceptances under [ADR 0007](0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](0008-p0-documentation-freeze-exception-acceptance.md), and [ADR 0009](0009-p0-wave1-core01-doc-reconciliation-acceptance.md) remain intact.
- **Stopped before handoff update and Git recording:** This ADR records Human Acceptance only. Updating `docs/current.md` and performing any local Git staging or commit remain separate explicit Maintainer grants (`HEAD = 35292cf`, `.git/index` clean with `0` staged).
- **Governance status:**
  - **P0 `W1-B` / `PLG-01` (`M2`–`M5`) = HUMAN ACCEPTED (STOPPED BEFORE HANDOFF & GIT RECORDING)**
  - **CODE FREEZE = ACTIVE**
  - **SECURITY HOLD ACTIVE; no publication authorized.**
