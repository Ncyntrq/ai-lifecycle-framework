# ADR 0013 — P0 Post-Freeze Remediation `W2-B` (`PLG-02`–`PLG-06` Domain Plugin Security, Validation, Decoder & Performance Hardening) Human Acceptance

## Maintainer decision

On `2026-11-26` (Asia/Bangkok, explicit Maintainer authorization `2026-11-26T21:07:47+07:00`), the Maintainer issued explicit **Offline Human Acceptance** and local Git recording authorization for **P0 `W2-B` (`PLG-02` through `PLG-06`)**, strictly bounded to the `21` reviewed commit subjects recorded in [Independent Implementation Re-Review Transcription 2026-11-26-r01](../reviews/p0-w2b-plugin-security-hardening/2026-11-26-r01.md) (`24,004` bytes, SHA-256 `995153c610e26f775ffa298f8caea7734fc3854ba28d3c2d5072da65646cb280`), with verdict **`PASS`** (`0` blocking findings, `0` open non-blocking findings, `10/10` offline acceptance criteria `AC-W2B-01`..`AC-W2B-10` verified).

That record faithfully transcribes the completed independent strictly read-only post-implementation adversarial re-review `r02` (`p0-w2b-plugin-security-hardening-impl-2026-11-26-r02`, Swarm Worker `w2b-reviewer`, completed `2026-11-26T18:19:00+07:00`). The [v2 binding and durable snapshot](../review-snapshots/p0-w2b-plugin-security-hardening/2026-11-26-r01.json) (`961,010` bytes, SHA-256 `048e1fba6ecd4e2644a490d2aee82b4924ebc23c284ea7633d411e11c38af1ff`) pins the exact `21` accepted subjects against baseline commit `2c7079587ab8fff88a6e20507a171f5a23c75749` (`2c70795` on `main`).

| Reviewed subject (`21` files total) | Bytes | SHA-256 |
| --- | ---: | --- |
| [README.md](../../README.md) | 34,822 | `36547ef7ca6cd8f7134f8da5643bcc881ebb9722fd5a6441d5e3158565507bc2` |
| [docs/demo-guide.md](../demo-guide.md) | 40,684 | `4ed8a305ff001ba1ae05d1edff6f9da952b578ecfada871d99bae80f3d4f64c6` |
| [docs/plans/checkpoint-p0-w2b-plugin-security-hardening.md](../plans/checkpoint-p0-w2b-plugin-security-hardening.md) | 166,323 | `9a249a34673129c932248e9abc9bfa069cc36ceecc3085b4a03fd9c673499f18` |
| [src/ai_lifecycle/cli/seed.py](../../src/ai_lifecycle/cli/seed.py) | 15,336 | `f33048479fa2f2883badad5064ee8551a5cf4429401bc0314860b24dd98ca2b4` |
| [src/ai_lifecycle_plugins/primary_cv_v1_0_1/\_\_init\_\_.py](../../src/ai_lifecycle_plugins/primary_cv_v1_0_1/__init__.py) | 329 | `8e9db923d785d0949e8883dc722148617dcc07d7cad8f875ac52c308c695eb2f` |
| [src/ai_lifecycle_plugins/primary_cv_v1_0_1/classifier.py](../../src/ai_lifecycle_plugins/primary_cv_v1_0_1/classifier.py) | 18,657 | `768fd2e39516327ebf97d0d271ca89777b96dd47373c480e858ecc2b6ca0afa6` |
| [src/ai_lifecycle_plugins/primary_cv_v1_0_1/features.py](../../src/ai_lifecycle_plugins/primary_cv_v1_0_1/features.py) | 7,353 | `e4db161dcd6ce791554b665520a1ad67db7c76e4987fd1fc479ebcf34d6f1426` |
| [src/ai_lifecycle_plugins/primary_cv_v1_0_1/image_io.py](../../src/ai_lifecycle_plugins/primary_cv_v1_0_1/image_io.py) | 15,397 | `15c73f2379c994ab14302f9b738482b83dcac4d8fe715e0e9ca33232cfd27a5b` |
| [src/ai_lifecycle_plugins/primary_cv_v1_0_1/plugin.py](../../src/ai_lifecycle_plugins/primary_cv_v1_0_1/plugin.py) | 45,238 | `0faefc2b597714c6477ee04bf9f7d92cba4f600c9c8b4a3270900b413020101f` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_2/\_\_init\_\_.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_2/__init__.py) | 349 | `7c20aab08bd81fd525b4fb398418644a31d81958749520082639c76668b3f971` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_2/boxes.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_2/boxes.py) | 7,301 | `81d27d547c3082069564660df198c9a955f6d0af690109bc6d5023747b2782fc` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_2/detector.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_2/detector.py) | 35,368 | `84c99e2a5185234d91d349cab3c0a21ddcf57a5913ac2da489f359f6ab627e56` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_2/image_io.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_2/image_io.py) | 16,454 | `a52d5ca403a2655fe2ef2f171edfe7785143a9f9d9deced8703a872630da6407` |
| [src/ai_lifecycle_plugins/secondary_detection_v1_0_2/plugin.py](../../src/ai_lifecycle_plugins/secondary_detection_v1_0_2/plugin.py) | 46,033 | `eaf4aa6f4e543a05defdc4755461650ca87cadf748ab7c9887735f1c6f0322e0` |
| [tests/contract/test_real_domain_plugins_contract.py](../../tests/contract/test_real_domain_plugins_contract.py) | 14,898 | `85f21cbbac18173437230d91558fbb66106b18d0e030c12f9b0a2b09a2c4250b` |
| [tests/unit/test_cli.py](../../tests/unit/test_cli.py) | 9,523 | `60b455a68c2febf1d742ea6cf6d04566907f0fb5160f5c6e249be62788e4fd40` |
| [tests/unit/test_primary_cv_plugin.py](../../tests/unit/test_primary_cv_plugin.py) | 69,895 | `38aabe747bc71393a1f6d540506cd306176c58a4650e47825dc7a07625b11c69` |
| [tests/unit/test_secondary_detection_plugin.py](../../tests/unit/test_secondary_detection_plugin.py) | 89,254 | `e21c40d421aff197ff53d7612e72e9c94e38bb04dea05fdcda36abadf065684f` |
| [tests/unit/test_seed_primary_cv.py](../../tests/unit/test_seed_primary_cv.py) | 21,388 | `7ff040c5d4e6606e9ea6bb8caf238e2361eb7d92eacf36a172635361d1f89208` |
| [tests/unit/test_seed_secondary_detection.py](../../tests/unit/test_seed_secondary_detection.py) | 25,916 | `c8735f137ac4d7c6da9bc72af96392ce0eba5d93de5f88e8bfc274869dd9ed9a` |
| [tests/unit/test_w2b_plugin_coexistence_and_coordinators.py](../../tests/unit/test_w2b_plugin_coexistence_and_coordinators.py) | 36,064 | `4b96d2afc6f58859d49e446cad72f270c8c5d25d00e28e63dd5af9b03ed60317` |

- **Accepted Design & Track 1 Decisions (`W2B-D1`–`W2B-D5`, `2026-11-26`):**
  - `W2B-D1` (**Option A**): Advanced `PRIMARY_CV_REF` -> `1.0.1` (`datasets/primary_cv_v1_0_1`) and `SECONDARY_DETECTION_REF` -> `1.0.2` (`datasets/secondary_detection_v1_0_2`) in `src/ai_lifecycle/cli/seed.py` with fail-closed pre-disk validation, paired with minimal surgical sync in `README.md` (`L303`, `L366-380`, `L475-480`) and `docs/demo-guide.md` (`L18-19`, `L65`, `L182-183`, `L206`, `L674` -> `datasets\primary_cv_v1_0_1\manifest.json`) while preserving all ADR 0008/0009 safeguards (`5` `Wait-DemoResource` occurrences).
  - `W2B-D2`: Enforced strict `primary_cv_v1_0_1` `LinearClassifier` wire schema (`primary-cv-linear-v1`), `target_height`/`target_width` persistence and parity validation, non-finite/trailing-byte rejection, and out-of-vocabulary ground-truth label rejection, while keeping historical `1.0.0` models executing under immutable `primary_cv` `1.0.0`.
  - `W2B-D3`: Enforced blocking `secondary_detection_v1_0_2` validation against empty datasets (`samples: []`, `classes: []`, missing/blank/non-string `class_label`, or zero total boxes across all samples) while permitting background images alongside annotated samples, and switched `nms()` to per-class NMS preserving identical single-class metrics.
  - `W2B-D4`: Standardized direct `os.lstat()` dataset `image_ref` confinement, bounded regular-file reads, and hardened `O_CREAT|O_EXCL|O_NOFOLLOW` atomic writes across all four plugin methods (zero `Path.is_symlink()`/`Path.is_junction()`/`Path.is_dir()` calls), aligned with [ADR 0011](0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md) (`W2A-D5`) platform trust boundaries on Windows Python 3.12 (`O_NOFOLLOW == 0`) and P0 in-process plugin execution.
  - `W2B-D5`: Placed W2-B coordinator and 5-version coexistence tests in dedicated `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py`, maintaining zero file overlap with committed `W2-A` subjects (`tests/unit/test_model_evaluation_coordinator.py`) and Core modules outside `cli/seed.py`.
- **Immutable Legacy Plugin Preservation & New Aggregate Hashes (`LocalPluginArtifactHasher`):**
  - `primary_cv` (`1.0.0`, `5` files, immutable legacy preserved byte-for-byte): `sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b`
  - `primary_cv_v1_0_1` (`1.0.1`, `5` files, new self-contained W2-B release): `sha256:7b99769577a030e2ac1ce599649d495158385d7b5b3104268fafef26bc642f48`
  - `secondary_detection` (`1.0.0`, `5` files, immutable legacy preserved byte-for-byte): `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`
  - `secondary_detection_v1_0_1` (`1.0.1`, `5` files, immutable legacy preserved byte-for-byte): `sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`
  - `secondary_detection_v1_0_2` (`1.0.2`, `5` files, new self-contained W2-B release): `sha256:1ee42029cb4ca8ac1b46be7310b9cac4d091894c0107b2f75ca93f8c2b7d613b`
  - Zero Alembic revisions added (`alembic heads` unchanged at `d83e5a17c402`); zero cross-plugin imports (`tests/architecture` PASS, `5/5` tamper sensitivity PASS on both new releases).

## Closed findings and accepted offline limitations

- **Closed findings confirmed:** Both findings from initial post-implementation review `r01` — blocking `W2B-IR-01` (`README.md:303` stale `cli verify` plugin versions) and non-blocking `W2B-IR-02` (promoted ExecPlan residual draft wording at `L224, L413, L807, L828`) — are verified **`CLOSED`** in [2026-11-26-r01.md](../reviews/p0-w2b-plugin-security-hardening/2026-11-26-r01.md), while all `19` non-remediated W2-B code, test, seed, and `demo-guide` files remained `100%` SHA-256 identical between `r01` and `r02` (`0` code/test defects).
- **Accepted offline verification limitations:** The Maintainer explicitly accepts the offline limitations recorded in `2026-11-26-r01`:
  1. Live PostgreSQL integration/E2E suites (`tests/integration/*`, `tests/e2e/*`, `alembic current`/`check`, `PG-W2B-01`..`PG-W2B-03`) remain `SKIPPED` under the authorized offline scope (`DATABASE_URL` unset; zero DB connections attempted).
  2. Host Windows PowerShell execution policy blocks direct launch of `scripts/verify.ps1`, and Windows Smart App Control blocks `.venv\Scripts\mypy.exe` (`os error 4551`); strict `mypy` passed cleanly via PSF-signed `python.exe` (`uv run --no-sync python -B -m mypy --no-incremental src migrations tests`: `Success: no issues found in 225 source files`), alongside `ruff check`, `ruff format --check` (`236` files), `alembic heads` (`d83e5a17c402`), `58` architecture/contract tests, `292` targeted W2-B unit tests, and `1128 passed, 1 skipped` P0 product unit tests across `35` files (`1` pre-existing unprivileged Windows symlink skip at `tests/unit/test_local_artifact_store.py:288`; all W2-B confinement branches execute unconditionally via direct `os.lstat()` tests).

## Exclusions, handoff, and local Git recording boundary

- **Explicit exclusions:** `docs/current.md` (updated separately post-commit per Wave 1 / `W1-B` / `W2-A` / `W2-C` convention), all `14` out-of-scope modified tracked worktree files, all untracked non-W2-B files (including the `5` deferred `M3-010` GCS files preserved per `GOV-HYG-01`), sibling Track 1 Wave 2 packages (`W2-D1`, `W2-E`), live PostgreSQL execution, and any remote publication are excluded from this acceptance. Earlier acceptances under [ADR 0007](0007-p0-code-freeze-exception-acceptance.md) through [ADR 0012](0012-p0-w2c-technical-report-reconciliation-acceptance.md) remain intact.
- **Authorized local Git recording:** Explicit Maintainer authorization (`2026-11-26T21:07:47+07:00`) authorizes staging and recording strictly the exact `24` W2-B files (`21` reviewed subjects + this `ADR 0013` + review record `2026-11-26-r01.md` + durable v2 snapshot `2026-11-26-r01.json`) in one local commit on `main` (NO push), followed by updating the top handoff section of [docs/current.md](../current.md) with the resulting local commit SHA and handing off Track 1 to authorized `W2-D1`.
- **Governance status:**
  - **P0 `W2-B` (`PLG-02`–`PLG-06`) = HUMAN ACCEPTED (OFFLINE) & AUTHORIZED FOR LOCAL GIT RECORDING**
  - **SECURITY HOLD ACTIVE; no publication authorized.**
