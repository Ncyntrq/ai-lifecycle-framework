# Checkpoint ExecPlan — P0 Post-Freeze Remediation W2-B (`PLG-02`, `PLG-03`, `PLG-04`, `PLG-05`, `PLG-06`): Domain Plugin Security, Validation, Decoder & Performance Hardening via Immutable Releases (`primary-cv-classifier` v1.0.1 & `secondary-bbox-detector` v1.0.2)

- **Checkpoint Identifier:** `checkpoint-p0-w2b-plugin-security-hardening`
- **Baseline Commit:** `2c7079587ab8fff88a6e20507a171f5a23c75749` (`2c70795` on `main`, sole parent `8bc5c2cea60d5c6e8eee771a97655f2841e45516` `W2-A`; `W2-C` committed locally at `2c70795`)
- **Working-Tree Context:** `W2-A` (`CORE-02` Evaluation Artifact Sealing, [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md)) is committed locally at `8bc5c2c`, and `W2-C` (`DOC-02`–`DOC-20` Technical Report & Documentation Reconciliation, [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md)) is committed locally at `2c70795`. `W2-B` maintains **zero file overlap** with Core modules outside `cli/seed.py`, `docs/technical-report.md`, `docs/testing.md`, `CHANGELOG.md`, `docs/current.md`, `docs/agent/current_stage.md`, the `14` pre-existing dirty tracked worktree files, and the `5` untracked deferred `M3-010` GCS files (`W2B-D5`).
- **Governing Decisions:** [ADR 0001](../decisions/ADR-001-modular-monolith.md), [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) (`HD-01`), [ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md) (`HD-02`), [ADR 0005](../adr/0005-hd03-p0-mvp-human-acceptance.md) (`HD-03`), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md) (P0 Code Freeze), [ADR 0007](../adr/0007-p0-code-freeze-exception-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md) (`W1-B` immutable release precedent), [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md) (`W2-A` / `W2A-D5` parent-directory platform trust assumption & P0 in-process plugin caveat), and [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md) (`W2-C` documentation reconciliation).
- **Predecessor Design Reviews:**
  - `checkpoint-p0-w2b-plugin-security-hardening-r01.md` (`2026-11-26`, **`FAIL`** — `3` BLOCKING: `W2B-DR-01`, `W2B-DR-02`, `W2B-DR-03`; `2` NON-BLOCKING: `W2B-DR-04`, `W2B-DR-05`; all `29/29` baseline SHA-256s, `3/3` plugin hashes, line citations, Windows `lstat==fstat` identity, SAT math, and Mermaid diagrams verified clean).
  - `checkpoint-p0-w2b-plugin-security-hardening-r02.md` (`2026-11-26`, **`PASS WITH NON-BLOCKING NOTES`** — `0` blocking findings; `W2B-DR-01`–`W2B-DR-05` **CLOSED**; `1` non-blocking observation: `W2B-DR-06` stripping single literal host workspace path at DoR `#3` and noting 4-file W2-E sequencing).
  - `checkpoint-p0-w2b-plugin-security-hardening-r03.md` (`2026-11-26`, **`PASS`** — `0` blocking findings, `0` non-blocking findings; `W2B-DR-06` **CLOSED**).
- **Active Scope (This Turn):** **IMPLEMENTED & VERIFIED OFFLINE (`M3`–`M6`) UNDER EXPLICIT MAINTAINER CODE FREEZE EXCEPTION (`2026-11-26`)** — Design sign-off `r03` **`PASS`**, Maintainer decisions **`W2B-D1` (Option A)** & **`W2B-D2`–`W2B-D5`** **`ACCEPTED BY MAINTAINER`**, all `21` W2-B files implemented and verified offline (`DATABASE_URL` unset; `0` PostgreSQL connections; `225` mypy files clean; `58` arch/contract tests, `292` targeted W2-B unit tests, and `1,128` P0 product unit tests passing with `-W error`; `.git/index` clean with `0` staged), stopped at **`READY_FOR_REVIEW`** (`SECURITY HOLD = ACTIVE`).
- **Status:** **`READY_FOR_REVIEW`** (Design review `r03` **`PASS`** with `0` blocking & `0` non-blocking findings; `W2B-DR-01`–`W2B-DR-06` all **`CLOSED`**; `W2B-D1` Option A & `W2B-D2`–`W2B-D5` **`ACCEPTED BY MAINTAINER`**; Code Freeze Exception **`GRANTED BY MAINTAINER`** for `M3`–`M6`; `M3`–`M6` implemented and verified offline; `r01` doc/ExecPlan findings `W2B-IR-01` & `W2B-IR-02` remediated; awaiting independent read-only post-implementation re-review `r02`, separate formal review recording, separate Human Acceptance, and separate local Git recording; `SECURITY HOLD = ACTIVE`).

---

## Design Review Finding Remediation Tracker (`r01`–`r03`)

| Finding ID | Origin & Severity | Remediation Status | Summary of Design Resolution | Updated Sections |
| --- | :---: | :---: | --- | --- |
| **`W2B-DR-01`** | `r01` (`BLOCKING`) | **`CLOSED` (`r02`)** | Removed invalid `zlib.decompressobj().flush(max_length=...)` completely; specified empirically verified flush-free `decompress(chunk, remaining)` streaming loop checking `decompressor.eof` *before* completion, rejecting post-`eof` `IDAT`, `unconsumed_tail`, `unused_data`, `struct.error`, duplicate `IHDR`, non-empty `IEND`, `IDAT` after `IEND`, and trailing bytes after `IEND` in both `read_png()` codecs. | DoR `#4`, §6.3.2, §6.4.2, §8.1 (`AC-W2B-05`, `AC-W2B-07`), §9.1 |
| **`W2B-DR-02`** | `r01` (`BLOCKING`) | **`CLOSED` (`r02`)** | Specified shared intra-package `_read_bounded_regular_file(path, max_bytes, label)` (direct `os.lstat` non-link + `S_ISREG` + pre-open size cap + `O_NOFOLLOW` + `os.fstat`/post-`lstat` identity) for manifests, prepared bundles, AND model weights; replaced symlink-following `candidate_path.is_dir()` with direct `os.lstat()` `S_ISDIR` dispatch in `_load_detector_weights()`; specified exact non-`image_ref` path precedence in `secondary_detection_v1_0_2` (removing `_resolve_local_path()` `ARTIFACT_ROOT` escapes while honoring Core `None` sentinels); and hardened atomic writes (`_write_atomic_bytes` / `detector.save`) with direct `os.lstat()` target/parent checks, `O_CREAT \| O_EXCL \| O_NOFOLLOW` `.part` open, and ownership-tracked `except:` `.part` cleanup. | DoR `#4`, §6.2.2a, §6.3.3, §6.3.4, §6.4.4, §8.1 (`AC-W2B-04`, `AC-W2B-05`, `AC-W2B-07`), §9.1 |
| **`W2B-DR-03`** | `r01` (`BLOCKING`) | **`CLOSED` (`r02`)** | Closed all non-`validate()` input/edge-case gaps: `secondary_detection_v1_0_2.evaluate()` rejects empty/non-list `samples`, validates `iou_threshold`/`nms_threshold` in `[0.0, 1.0]`, checks prepared bundle dimensions vs non-zero detector weights, and hardens `_decode_prepared_image()` (`"pgm"`/`"png"` only, hex/size bounds); `preprocess()`/`train()` reject `bool`/non-positive dims, empty `samples`, malformed/out-of-bounds boxes, and prepared-vs-`training_config` dim conflicts, with unified `_decode_image_bytes()` (`P5` or PNG magic only); `primary_cv_v1_0_1` rejects `training_config`-vs-prepared-bundle dim conflicts, specifies raw `train()` `input_local_path` (`None` sentinel) + strict `classes`/`samples`/`label` validation, and requires non-empty `str` `label in clf.classes` in `evaluate()` (fail-closed on out-of-vocabulary GT labels). | DoR `#4`, §6.3.4, §6.4.4, §6.6, §8.1 (`AC-W2B-05`, `AC-W2B-06`, `AC-W2B-07`), §9.1 |
| **`W2B-DR-04`** | `r01` (`NON-BLOCKING`) | **`CLOSED` (`r02`)** | Added `--no-cache` to Ruff commands and `--no-incremental --cache-dir="$env:TEMP\w2b_mypy"` to mypy commands in `§9.1`; annotated `docs/current.md` in `§2.1` as untouched by W2-B. | §2.1, §9.1 |
| **`W2B-DR-05`** | `r01` (`NON-BLOCKING`) | **`CLOSED` (`r02`)** | Added `image_width`/`image_height <= _MAX_IMAGE_DIMENSION` (`> 0` when any class has `sample_count > 0`) and `mean_intensity in [0.0, 1.0]` / `mean_contrast in [-1.0, 1.0]` bounds in `BBoxDetector.load()`; explicitly specified exact PGM raster length rejection (`len(data) - pos != expected` -> `ValueError`) in both `read_pgm()` codecs. | §6.3.2, §6.3.3, §6.4.2, §8.1 (`AC-W2B-05`, `AC-W2B-07`), §9.1 |
| **`W2B-DR-06`** | `r02` (`NON-BLOCKING`) | **`CLOSED` (`r03`)** | Stripped the single remaining literal host workspace path from DoR `#3` (`0` host workspace paths anywhere in the plan); refreshed `§2.1` baseline hashes and added explicit 4-file cross-wave sequencing note with W2-E in `§11` #5 (verified `CLOSED` in `r03` `PASS`). | DoR `#3`, §2, §2.1, §11 |

---

## Definition of Ready Resolution (8 Elements per `docs/agent/task_execution_contract.md`)

| # | Element | Resolved Authoritative Evidence |
| --- | --- | --- |
| 1 | **Objective / expected outcome** | Close **`PLG-02`** (CRITICAL), **`PLG-03`** (MAJOR), **`PLG-04`** (MAJOR), **`PLG-05`**, and **`PLG-06`** across both real computer-vision domain plugins by releasing two new, 100% self-contained, immutable sibling plugin packages — **`primary-cv-classifier` `v1.0.1`** (`src/ai_lifecycle_plugins/primary_cv_v1_0_1/`, entrypoint `python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin`) and **`secondary-bbox-detector` `v1.0.2`** (`src/ai_lifecycle_plugins/secondary_detection_v1_0_2/`, entrypoint `python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin`) — while preserving **`primary_cv` `1.0.0`**, **`secondary_detection` `1.0.0`**, and **`secondary_detection_v1_0_1` `1.0.1`** 100% byte-for-byte and hash-for-hash. Specifically: (a) enforce blocking dataset validation against empty datasets (`samples: []`, `classes: []`, missing/blank `class_label`, zero total boxes), safe manifest type/JSON validation without uncaught `TypeError`/`AttributeError`, and strict `image_ref` confinement inside `manifest_dir.resolve(strict=True)` via direct `os.lstat()` symlink/NTFS-junction rejection (zero `Path.is_symlink()`/`Path.is_junction()` calls) across `validate`, `preprocess`, `train`, and `evaluate` (`PLG-02`); (b) harden `secondary-bbox-detector` `1.0.2` with an iterative PGM comment parser (eliminating `RecursionError`), PNG positive-dimension + `compression`/`filter_method`/IDAT/IEND/zlib guards (eliminating `ZeroDivisionError` and raw `zlib.error`), bounded streaming `zlib.decompressobj()` decompression (preventing zip-bomb OOM), hardened `BBoxDetector.load()` truncation/bounds/positivity/duplicate-class checks, exact integer summed-area-table (integral-image) `O(1)` window mean replacing `O(W^2 H^2)` `_score_region()`, extensionless `train()` target path support, per-class NMS, `zip(..., strict=True)` metric aggregation, and dead `_build_template()` removal (`PLG-03`, `PLG-05`, `PLG-06`); (c) harden `primary-cv-classifier` `1.0.1` by fixing `evaluate()`'s `UnboundLocalError`/`AttributeError` on malformed eval JSON, scaling PGM pixels accurately when `maxval < 255` (and rejecting out-of-range pixels `> maxval`), persisting and strictly validating `target_height`/`target_width` + rejecting NaN/Inf/empty/duplicate classes and trailing payload bytes in `LinearClassifier`, and applying bounded streaming PNG `zlib` decompression (`PLG-04`); and (d) update `cli/seed.py` deterministically (fail-closed pre-disk validation + isolated dataset directories) with minimal doc sync (`W2B-D1`). |
| 2 | **Authoritative requirements** | [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md) (§§1–11: Core/Plugin separation, negative business outcomes vs technical failures, exact plugin version traceability), [Plugin Registry Design](../plugin-registry.md) (§§4, 6, 13–16, 19–22: immutable `(plugin_id, version)` release identity, exact version resolution, `artifact_hash` integrity, no silent artifact mutation), [Workflow State Model](../workflow-state-model.md) (`VALIDATION_FAILED` vs `FAILED`, `GATE_FAILED` vs `FAILED`), [Lifecycle Data Model](../lifecycle-data-model.md), [Implementation Plan §16](../implementation-plan.md#L437) (in-process P0 plugins), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md), [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md), [W1-B ExecPlan](checkpoint-p0-w1b-plg01-detection-101.md), [W2-A ExecPlan](checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md) (`W2A-D5`, `W2A-DR-04` direct `os.lstat()` standard), [PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), and [Review Contract](../agent/review_contract.md). |
| 3 | **Change boundary and exclusions** | **Authorized `M3`–`M6` implementation & offline verification scope (`21` files total under `2026-11-26` Maintainer Code Freeze Exception and accepted `W2B-D1` Option A & `W2B-D2`–`W2B-D5`):** created self-contained `src/ai_lifecycle_plugins/primary_cv_v1_0_1/` (`5` files) and `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/` (`5` files); updated `src/ai_lifecycle/cli/seed.py` (active refs + pre-disk fail-closed `seed_primary_cv()`/`seed_secondary_detection()` + isolated dataset directories); performed minimal surgical doc sync in `README.md` & `docs/demo-guide.md` (`W2B-D1` Option A, preserving exact `5` `Wait-DemoResource` occurrences); updated `tests/contract/test_real_domain_plugins_contract.py`, `tests/unit/test_primary_cv_plugin.py`, `tests/unit/test_secondary_detection_plugin.py`, `tests/unit/test_seed_secondary_detection.py`, `tests/unit/test_cli.py`; created `tests/unit/test_seed_primary_cv.py` + `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py`; and promoted this ExecPlan (`docs/plans/checkpoint-p0-w2b-plugin-security-hardening.md`). **Strict exclusions:** ZERO edits to all `15` immutable legacy plugin files (`primary_cv/*`, `secondary_detection/*`, `secondary_detection_v1_0_1/*`), ANY Core module outside `cli/seed.py`, `tests/architecture/*`, `tests/unit/test_model_evaluation_coordinator.py`, `migrations/`, `docs/technical-report.md`, `docs/testing.md`, `CHANGELOG.md`, `docs/current.md`, `docs/agent/current_stage.md`, `docs/reviews/`, `docs/review-snapshots/`, `docs/adr/`, the `14` pre-existing dirty tracked files + `5` untracked `M3-010` GCS files, zero DB connections offline, and zero Git/publication operations. |
| 4 | **Behavioral invariants / functional requirements** | (1) **Immutable release preservation & 100% hash coverage:** `primary_cv` `1.0.0` (`sha256:43cd33c3...`), `secondary_detection` `1.0.0` (`sha256:818a8d90...`), and `secondary_detection_v1_0_1` `1.0.1` (`sha256:1cc77b75...`) retain exact byte-for-byte identity and SHA-256 digests. Both new packages import **only** Python 3.12 stdlib, `ai_lifecycle.domain_contract`, and intra-package relative modules (zero cross-plugin imports) so `LocalPluginArtifactHasher` hashes 100% of executed bytes. (2) **Strict `PLG-02` validation, direct-`os.lstat()` confinement & bounded file I/O (`W2B-DR-02`):** Both `primary_cv_v1_0_1` and `secondary_detection_v1_0_2` reject empty datasets (`samples: []`, `classes: []`, missing/blank/non-string `label`/`class_label`, zero total boxes in detection) as blocking `violations` (`valid=False`), handle arbitrary malformed JSON/wrong-type manifests in `validate()` without uncaught exceptions (preserving `VALIDATION_FAILED` business evidence vs technical `FAILED`), confine every manifest `image_ref` inside `manifest_dir.resolve(strict=True)` across `validate`, `preprocess`, `train`, and `evaluate` via direct `os.lstat()` symlink/NTFS-junction rejection (zero `Path.is_symlink()`/`Path.is_junction()` calls), route ALL manifest, prepared-bundle, and model-weights reads through `_read_bounded_regular_file()` (`os.lstat` non-link + `S_ISREG` + pre-open size cap + `O_NOFOLLOW` + `fstat`/post-`lstat` identity), and harden atomic writes with direct `os.lstat()` target checks, `O_CREAT \| O_EXCL \| O_NOFOLLOW` `.part` opens, and ownership-tracked `except:` cleanup. (3) **Hardened `PLG-03`/`05`/`06` detection (`1.0.2`, `W2B-DR-01`/`03`/`05`):** iterative PGM comment parser (>= 5,000 comments without `RecursionError`), exact PGM raster length + `maxval < 255` pixel scaling + `> maxval` rejection, PNG positive-dimension + `compression`/`filter_method`/duplicate-`IHDR`/empty-`IEND`/no-trailing-bytes guards + flush-free bounded `zlib.decompressobj().decompress(part, remaining)` streaming loop (`zlib.error`/`struct.error -> ValueError`), strict `BBoxDetector.load()` (preserving `W1B-IR-01` zero-sample compatibility + dimension/intensity/contrast/positivity/unique-label bounds), exact-integer integral-image `O(1)` window mean replacing `O(W^2 H^2)` `_score_region()`, extensionless file target handling in `train()`, per-class `nms()`, `zip(..., strict=True)` in `compute_detection_metrics()`, strict non-`validate()` input/bundle/threshold/dimension-conflict validation, unified `_decode_image_bytes()`, and dead `_build_template()` removal. (4) **Hardened `PLG-04` classification (`1.0.1`, `W2B-DR-01`/`03`/`05`):** `evaluate()` parses JSON once into a validated dict (zero `UnboundLocalError`/`AttributeError`), enforces strict `model_local_path` key-presence precedence + non-empty `str` GT labels in `clf.classes` + prepared/config dimension parity (while honoring Core's `None` sentinel on `evaluation_data_local_path`/`input_local_path`), exact PGM raster + `maxval < 255` scaling, flush-free bounded streaming PNG `zlib` decompression, and `LinearClassifier` persisting & strictly validating `schema`, `target_height`, `target_width`, non-empty unique classes, finite weights/biases/centroids, and exact binary payload length. (5) **Deterministic coexistence & seeding:** Version-aligned policies (`primary-cv-default-gate` `1.0.1`, `secondary-detection-default-gate` `1.0.2`) keep domain thresholds unchanged; `seed_primary_cv()` and `seed_secondary_detection()` both validate existing registrations/policies fail-closed **before** writing disk files or DB rows and write into isolated directories (`datasets/primary_cv_v1_0_1`, `datasets/secondary_detection_v1_0_2`). |
| 5 | **Preconditions, dependencies and authorization boundary** | Baseline `2c7079587ab8fff88a6e20507a171f5a23c75749` (`W2-C` committed locally; `W2-A` committed locally at `8bc5c2c`) and all `15` immutable legacy plugin source files + exact SHA-256 digests are verified directly from disk. Pre-implementation gates are **COMPLETE**: (a) independent adversarial design sign-off `r03` returned **`PASS`** (`0` blocking, `0` non-blocking; `W2B-DR-01`–`W2B-DR-06` all `CLOSED`), (b) Maintainer accepted **`W2B-D1` (Option A)** and **`W2B-D2`–`W2B-D5`**, and (c) Maintainer granted a bounded **Code Freeze Exception** for `M3`–`M6` offline implementation and verification. Current stop is **`READY_FOR_REVIEW`**; Human Acceptance, live PostgreSQL testing, review recording, and local Git recording require separate authorization (`SECURITY HOLD = ACTIVE`). |
| 6 | **Acceptance criteria** | All 10 offline acceptance criteria (`AC-W2B-01` through `AC-W2B-10`) pass with zero PostgreSQL connections, plus 3 deferred PostgreSQL qualification criteria (`PG-W2B-01` through `PG-W2B-03`) documented for any separately authorized live-DB run. |
| 7 | **Verification route** | Offline, database-free route (`DATABASE_URL` unset, `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `pytest -p no:cacheprovider -W error`): `ruff check`, `ruff format --check`, strict `uv run --no-sync python -B -m mypy` (note: invoke via `python -B -m mypy` because Windows Smart App Control blocks `.venv\Scripts\mypy.exe`, targeting `src/ai_lifecycle_plugins/primary_cv_v1_0_1`, `src/ai_lifecycle_plugins/secondary_detection_v1_0_2`, `src/ai_lifecycle/cli/seed.py`, and modified/new tests, plus `mypy src migrations tests`), `alembic heads` (`d83e5a17c402`), `tests/architecture`, `tests/contract`, targeted + full P0 product unit suites, exact SHA-256 preservation proofs for all 15 immutable legacy plugin files and 3 aggregate plugin hashes, 100% tamper-sensitivity & AST zero-cross-import proofs, `git diff --check`, and `scripts/check_agent_state.py --json`. Live PostgreSQL suites remain `SKIPPED` offline. |
| 8 | **Review / completion requirements** | Two distinct independent review gates: (1) **Independent Adversarial Design Review Gate (`r03` — COMPLETE / `PASS`):** `0` blocking and `0` non-blocking findings + Maintainer acceptance of `W2B-D1` (Option A) & `W2B-D2`–`W2B-D5` + bounded Code Freeze Exception grant (`2026-11-26`); (2) **Post-Implementation Independent Review Gate (`READY_FOR_REVIEW`, current stop):** independent read-only audit of all `21` W2-B files and offline verification evidence, followed by separate review recording, separate Human Acceptance, separate `docs/current.md` handoff update, and separate local Git recording (`SECURITY HOLD = ACTIVE`). |

---

## 1. Objective and Motivation

Comprehensive post-freeze security, correctness, and performance auditing of the two shipped real computer-vision domain plugins (`primary-cv-classifier` `1.0.0` and `secondary-bbox-detector` `1.0.0`/`1.0.1`) uncovered five distinct defect clusters (`PLG-02`, `PLG-03`, `PLG-04`, `PLG-05`, `PLG-06`) that directly undermine dataset security boundaries, Domain Contract error-classification invariants (`VALIDATION_FAILED` vs technical `FAILED`), decoder memory/stack safety, inference scalability, and model artifact integrity:

### 1.1 Exact Line-Referenced Defect Inventory (Observed on Immutable `1.0.0`/`1.0.1` Releases Through Baseline `2c70795`)

| Defect ID | Severity | Affected File & Observed Lines | Concrete Defect & Observable Failure Mode |
| --- | :---: | --- | --- |
| **`PLG-02a`** | **CRITICAL** | `src/ai_lifecycle_plugins/primary_cv/plugin.py:149-199` | **Empty dataset passes validation:** `{"classes": ["cat", "dog"], "samples": []}` records only `warnings` (`L195-197`) and zero `violations`, returning `ValidationOutput(valid=True)` — causing downstream `train()` (`L347-348`) and `evaluate()` (`L460-461`) to crash technically. |
| **`PLG-02b`** | **CRITICAL** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/plugin.py:260-329` | **Empty dataset & missing `class_label` pass validation:** `{"samples": [], "classes": []}` and `{"samples": [], "classes": ["target"]}` return `ValidationOutput(valid=True)`. Worse, at `L296` `cls = str(b.get("class_label", ""))` silently defaults missing `class_label` to `""`, and at `L311` `if classes_declared and cls not in classes_declared:` **skips class checking entirely** when `classes` is empty (`[]`), letting unlabelled boxes pass validation and later crash `_boxes_from_manifest()` (`L194`) / `preprocess()` (`L391`) with `KeyError('class_label')`. |
| **`PLG-02c`** | **CRITICAL** | `primary_cv/plugin.py:152-184, 210` & `secondary_detection_v1_0_1/plugin.py:171, 260-328` | **Uncaught `TypeError`/`AttributeError` on malformed JSON manifests in `validate()`:** In `primary_cv`, non-list `samples` (e.g., `samples: 42`) appends a violation at `L153` without resetting `samples`, then crashes at `L210` `len(samples)` (`TypeError`); non-dict sample elements crash at `L165` `sample.get(...)` (`AttributeError`); non-string `image_ref` crashes at `L183` `Path(image_ref)` (`TypeError`); non-string `classes` silently coerces via `str(c)`. In `secondary_detection_v1_0_1`, `_load_manifest()` (`L171`) omits `isinstance(data, dict)`, crashing at `L260` on JSON list/int/null roots (`AttributeError`); non-list `samples`/`classes`/`boxes` or unhashable `classes` entries crash at `L261`/`L263`/`L290`/`L328` (`TypeError`); non-dict sample crashes at `L264` (`AttributeError`); non-string `image_ref` crashes at `L101` `os.path.isabs()` (`TypeError`); boolean box coordinates (`True`/`False`) pass `float()` silently. Uncaught exceptions in `validate()` misclassify malformed datasets as Core technical `WorkflowState.FAILED` (`ValidationFailureCode.EXECUTION_FAILED`, zero `ValidationResult`) instead of negative business evidence `WorkflowState.VALIDATION_FAILED`. |
| **`PLG-02d`** | **CRITICAL** | `primary_cv/plugin.py:182-184, 246-248, 339-341, 452-454` & `secondary_detection_v1_0_1/plugin.py:91-116, 270-274, 357, 494, 580` | **Arbitrary file read / path traversal / symlink & NTFS-junction escape via `image_ref`:** `primary_cv` executes `Path(image_ref) if Path(image_ref).is_absolute() else manifest_dir / image_ref` in all four lifecycle methods; `secondary_detection_v1_0_1` delegates `image_ref` to `_resolve_local_path()` which allows absolute paths (`L101`), URI scheme stripping (`L104-105`), `../` traversal (`L106`), `artifact_root`/`ARTIFACT_ROOT` escapes (`L108-113`), and arbitrary symlinks/NTFS junctions. Neither plugin validates confinement inside `manifest_dir.resolve()`, nor rejects symlinks/junctions via direct `os.lstat()`. |
| **`PLG-03a`** | **MAJOR** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/image_io.py:32-50, 67-75` | **Recursive PGM comment parser (`RecursionError`) & weak raster/maxval handling:** `_read_pgm_token()` calls itself recursively (`L39`) on every `#` comment line (~1,000+ comment lines trigger `RecursionError`). `L70` skips one byte after `maxval` without verifying it is whitespace, does not scale pixels when `maxval < 255` or reject pixel values `> maxval`, and does not bound `width * height` before slicing. |
| **`PLG-03b`** | **MAJOR** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/image_io.py:174-200, 244-269` | **PNG `0x0` guard missing (`ZeroDivisionError`), unchecked header fields, and raw `zlib.error`:** `read_png()` unpacks `width, height, bit_depth, color_type, compression, filter_method, interlace` (`L174`) but **never checks `width <= 0 or height <= 0`**, never checks `compression != 0` or `filter_method != 0`, never checks `idat_parts` non-empty or explicit `IEND`, and never translates `zlib.error` to `ValueError`. A `0x0` PNG decodes to `ImageBuffer(0, 0, ...)` and triggers `ZeroDivisionError` in `resize_image()` (`L267-268`) or `_image_mean()` (`detector.py:124`). |
| **`PLG-03c`** | **MAJOR** | `secondary_detection_v1_0_1/image_io.py:195` & `primary_cv/image_io.py:275` | **Unbounded `zlib.decompress()` (PNG zip-bomb OOM):** Both PNG decoders call unbounded `zlib.decompress(...)` before checking `expected_raw` against a memory ceiling, allowing either a huge `IHDR` or a small `IHDR` with a compressed-zeros `IDAT` stream to exhaust process RAM. |
| **`PLG-03d`** | **MAJOR** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py:481-616` | **Residual `BBoxDetector.load()` bounds & invariants hardening:** While `1.0.1` closed `W1B-DR-01`/`W1B-IR-01` truncation bugs, `load()` still accepts negative/zero `mean_width`/`mean_height`/`aspect_ratio` (`L585-593`), out-of-range `score_threshold`/`nms_iou_threshold`, blank or duplicate `class_label`s (`L536-538`), non-standard JSON `NaN`/`Infinity` at parse time, and unbounded `manifest_len`/`template_blob_len`; `fit()` also lacks empty-input / zero-box guards. |
| **`PLG-03e`** | **MAJOR** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py:347-425` | **`O(W^2 H^2)` sliding-window performance regression:** `_score_region()` calls `_extract_region_pixels()` (`O(win_w * win_h)`) **and** recomputes `_image_mean(img)` (`O(W * H)`) from scratch on **every single candidate window** inside `predict()`'s nested loops (`L406-423`). |
| **`PLG-04a`** | **MAJOR** | `src/ai_lifecycle_plugins/primary_cv/plugin.py:429-445` | **`evaluate()` `UnboundLocalError` & `AttributeError` on malformed eval JSON:** When `json.loads(raw.decode("utf-8"))` raises `JSONDecodeError`/`UnicodeDecodeError` (`L431-434`), `bundle` is never bound, causing `L445` `if isinstance(bundle, dict)` to crash with `UnboundLocalError`. When JSON root is a list/int/null, `L432` `bundle.get("schema", "")` crashes with `AttributeError`. |
| **`PLG-04b`** | **MAJOR** | `src/ai_lifecycle_plugins/primary_cv/image_io.py:78-93` | **PGM `maxval < 255` pixel scaling missing:** Despite its docstring (`L29-30`), `read_pgm()` returns raw unscaled bytes when `1 <= maxval < 255` and does not reject pixel bytes `> maxval`, distorting luminance features (e.g., `maxval=15`, white pixel `15` treated as `15/255 = 5.9%` instead of `100%`). |
| **`PLG-04c`** | **MAJOR** | `primary_cv/classifier.py:59-70, 75-249` & `primary_cv/plugin.py:307-351, 448-456` | **`LinearClassifier` lacks `target_height`/`target_width` persistence, NaN/Inf/empty-class validation, and exact payload length checks:** `__init__` accepts `classes=[]`, duplicates, or `n_features <= 0`; `fit()` accepts NaN/Inf features and negative epochs; `to_bytes()` omits `target_height`/`target_width` (and `train()` ignores prepared-bundle dimensions while `evaluate()` defaults raw manifests to `16x16`, causing silent train/eval resize skew); `from_bytes()` allows `header_len == 0`, raw `KeyError`, non-finite unpacked floats (`NaN`/`Inf`), and trailing garbage bytes (`offset + 2 * size < len(data)`). |
| **`PLG-05`** | **MINOR** | `secondary_detection_v1_0_1/plugin.py:504` & `secondary_detection_v1_0_1/boxes.py:78-96` | **(a) Extensionless target path bug:** `train()` (`L504`) computes `weights_path = target_path / "weights.bin" if target_path.suffix == "" else target_path`, misinterpreting an extensionless regular file path (e.g., `.../staging/model`) as a directory. **(b) Class-agnostic NMS:** `boxes.py:78-96` suppresses overlapping predictions belonging to *different* object classes instead of running per-class NMS. |
| **`PLG-06`** | **MINOR** | `secondary_detection_v1_0_1/boxes.py:186, 208` & `secondary_detection_v1_0_1/detector.py:133-200` | **(a) Silent truncation in metrics:** `compute_detection_metrics()` uses `zip(all_predictions, all_ground_truth, strict=False)` (`L186`), silently hiding length mismatches. **(b) Dead code:** `_build_template()` (`detector.py:133-200`, 68 lines) has zero callers anywhere in `src/` or `tests/`, and `_MATH_PI` (`boxes.py:208`) is dead boilerplate. |

### 1.2 Why Immutable New Sibling Releases Are Mandatory

Per [Plugin Registry Design](../plugin-registry.md) §§6, 21–22 and [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), every published `(plugin_id, version)` release is immutable and pinned by exact `artifact_hash` computed by `LocalPluginArtifactHasher` (`src/ai_lifecycle/plugin_management/artifact_integrity.py:12-116`). Modifying any byte under `primary_cv/`, `secondary_detection/`, or `secondary_detection_v1_0_1/` would invalidate persisted `PluginRegistration` records and pinned workflows. Furthermore, `LocalPluginArtifactHasher` hashes only the single package directory in `spec.submodule_search_locations[0]` via `root.rglob("*")` — it does **not** trace imports into sibling packages.

Therefore, `W2-B` follows the proven `W1-B` pattern:

```mermaid
flowchart TD
    Core["Core Framework (PluginResolver + LocalPluginArtifactHasher)"]

    subgraph ImmutableLegacy["100% Immutable Preserved Releases (Zero Byte Edits)"]
        PCV100["primary_cv v1.0.0 - sha256:43cd33c3..."]
        SD100["secondary_detection v1.0.0 - sha256:818a8d90..."]
        SD101["secondary_detection_v1_0_1 v1.0.1 - sha256:1cc77b75..."]
    end

    subgraph HardenedW2B["New Self-Contained Hardened W2-B Releases (Zero Cross-Imports)"]
        PCV101["primary_cv_v1_0_1 v1.0.1 - PLG-02 + PLG-04 - policy v1.0.1"]
        SD102["secondary_detection_v1_0_2 v1.0.2 - PLG-02 + PLG-03 + PLG-05 + PLG-06 - policy v1.0.2"]
    end

    Core -->|"Historical pinned workflows"| PCV100
    Core -->|"Historical pinned workflows"| SD100
    Core -->|"Historical pinned workflows"| SD101
    Core -->|"New workflows & cli seed-demo/verify default"| PCV101
    Core -->|"New workflows & cli seed-demo/verify default"| SD102
```

---

## 2. Baseline and Initial State

- **Git Branch & `HEAD`:** `main` at `2c7079587ab8fff88a6e20507a171f5a23c75749` (`docs(p0): record accepted W2-C DOC-02..20 defense report and doc reconciliation`, sole parent `8bc5c2cea60d5c6e8eee771a97655f2841e45516` `W2-A`).
- **Active Working-Tree Context:** `W2-A` (`8bc5c2c`, [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md)) and `W2-C` (`2c70795`, [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md)) are committed locally on `main`. `.git/index` is clean (`0` staged, SHA-256 `bfa78a3dafa219f31859577ce5c27fb66d6d77d07f5fbe1a6f9dd1f59c93aff9`), `git remote -v` is empty, and `SECURITY HOLD = ACTIVE`.
- **Observed Baseline Aggregate Plugin Artifact Hashes (`LocalPluginArtifactHasher`):**
  - `python://ai_lifecycle_plugins.primary_cv:plugin` (`1.0.0`): **`sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b`**
  - `python://ai_lifecycle_plugins.secondary_detection:plugin` (`1.0.0`): **`sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`**
  - `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` (`1.0.1`): **`sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`**

### 2.1 Observed Baseline Reference File Manifest (Verified Directly on Disk)

| Path | Bytes | SHA-256 (Observed) | W2-B Role |
| --- | ---: | --- | --- |
| `src/ai_lifecycle_plugins/primary_cv/__init__.py` | 154 | `34770ab5408e091dde50bd2f5a6383688cdc968a22f40b20649e394b82a69b70` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/primary_cv/classifier.py` | 9,776 | `3ab6472dcc6570ffa622b7c87e8cc4806203cd0c55df33f6507e766c060b1308` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/primary_cv/features.py` | 7,439 | `01a0c6d866c280d6fdfa168344909c643e9c843db61005058175444e16a22ed3` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/primary_cv/image_io.py` | 10,607 | `f915246c13ebc6072c62a496a88fbb5a409078f9858a34c83c66d7256d4269bd` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/primary_cv/plugin.py` | 20,842 | `cc339e9f25452120c648cce9170596856b0a0d4928eed53de5ea4692a24566ba` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/__init__.py` | 348 | `c68593c5ed3f296f29a42d99cdf1754c811a5ba9be0c44967b12df3059cfad87` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/boxes.py` | 6,741 | `52fd1d2925e0bd658b1762b072cc4ab1b7569684790e40355963f563b4b3b003` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/detector.py` | 20,780 | `7223bf62e9f9dceba0940aff74ce5118e1edce49cd396373a5c0ea8703a09d84` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/image_io.py` | 10,130 | `5c2f8e30e98ffd1813c9f75e0cbe4077344b94867e8cc2f2555e62efba7e37fd` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection/plugin.py` | 26,103 | `5eef75045ee172d4bf957a0b2b29015855c09456b43c9451ba0952b93e853e67` | **IMMUTABLE (`1.0.0`)** |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/__init__.py` | 349 | `aa71b5072de9ed4025817c34d27ef6f58689b3586b0755b67a026ac5f9656095` | **IMMUTABLE (`1.0.1`)** |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/boxes.py` | 6,741 | `52fd1d2925e0bd658b1762b072cc4ab1b7569684790e40355963f563b4b3b003` | **IMMUTABLE (`1.0.1`)** |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/detector.py` | 25,658 | `eca69225cd28fc60450bd1ff0939d658e7ca7dd8d71f3d794ddaf9b64b765f80` | **IMMUTABLE (`1.0.1`)** |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/image_io.py` | 10,130 | `5c2f8e30e98ffd1813c9f75e0cbe4077344b94867e8cc2f2555e62efba7e37fd` | **IMMUTABLE (`1.0.1`)** |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/plugin.py` | 25,338 | `eca2222067eb4c39887b943793901963f7c0a5bfb5a4c8c70327fd7570f6b367` | **IMMUTABLE (`1.0.1`)** |
| `src/ai_lifecycle/cli/seed.py` | 15,835 | `102de7e5584f6e853328b95f3b006f69df76039f4367ba124ff8be491ddf7646` | Implemented W2-B edit (see §14.2) |
| `src/ai_lifecycle/cli/main.py` | 11,657 | `f791cbf3f2ab6b8d89ec7e458a952ca8e2e869fb1106ebec92c2df9eaed2ae32` | **UNTOUCHED** (`L201` already imports constants from `seed.py`) |
| `src/ai_lifecycle/plugin_management/artifact_integrity.py` | 3,615 | `705553ac67a93f19995994ead1acc6c32c7c307bc7542b6c322a1eea63889fb3` | **UNTOUCHED CORE** |
| `tests/contract/test_real_domain_plugins_contract.py` | 12,087 | `a43f7b5714ae091b9e39498ea223b75f5e7bb5da4149b178fe15d31691951cbc` | Implemented W2-B edit (see §14.2) |
| `tests/architecture/test_p0_full_boundaries.py` | 5,963 | `8942177e4b29c3968bf2c081ac5d0746e4d83e4366b881666b489334d1124b06` | **UNTOUCHED** (automatically covers new plugin packages; W2-E owns `QA-04` tightening) |
| `tests/unit/test_primary_cv_plugin.py` | 34,838 | `a4b96fda7a1b7eb182c37071ae3c9b42d806b8c8b0413c1dbf354f846c59ae8c` | Implemented W2-B edit (see §14.2) |
| `tests/unit/test_secondary_detection_plugin.py` | 42,885 | `2650aef851de879d798f3812361320c021bc8cac1abbb4995690fe643ef18fdf` | Implemented W2-B edit (see §14.2) |
| `tests/unit/test_seed_secondary_detection.py` | 22,199 | `3d3931c33fec5c6f57735c20a7ef8694379ebe0464309daa9d2526f56729797f` | Implemented W2-B edit (see §14.2) |
| `tests/unit/test_cli.py` | 9,437 | `7d8beb01bbd7205638520ef08a37c3904a5de118c17134251df4c3aa13a1b5b8` | Implemented W2-B edit (see §14.2) |
| `README.md` (`HEAD` `2c70795`) | 33,689 | `bdb16793fa61f6a0b72675f8a6a360bd84dde7b1159a69782c234bec4fcc6c62` | Implemented minimal sync per accepted **`W2B-D1` Option A** (see §14.2) |
| `docs/demo-guide.md` (`HEAD` `2c70795`) | 39,965 | `b1a2e53aa9a3533419a5ab606e2dbea310d5a8a87ccc855def65cacdb7b0a32b` | Implemented minimal sync per accepted **`W2B-D1` Option A** (see §14.2) |
| `docs/testing.md` (`HEAD` `2c70795`) | 27,994 | `d81b7b58f4e4e6c6221e54ecf240e6372097a084e6a4c0a33b80e57c53fb28fd` | **UNTOUCHED** (`W2-C` committed at `2c70795`) |
| `docs/current.md` (worktree) | 369,558 | `93298543596d7c6136c12c0af94e21a8f0c0b5fe9ecb5c45a688abb2531a6316` | **UNTOUCHED BY W2-B** *(post-`W2-C` handoff preserved verbatim)* |
| `pyproject.toml` (worktree) | 1,371 | `7b6adb41e43ccc00fadcb0a2a5f4db1abb4ca7f8d4b57a5a7884d14d6353bb5b` | **UNTOUCHED** (already includes `src/ai_lifecycle_plugins` in wheel; W2-E owns mypy/pytest config) |

> **Committed `W2-A` (`8bc5c2c`) Read-Only Reference Hashes (Strictly Untouched by W2-B per `W2B-D5`):**
> `src/ai_lifecycle/infrastructure/local_artifact_store.py` (`65,552` B, `59a0384efe9d2863ed5855b32e3def9cbeb8eca517555d19649db52b48505d91`; `:230-278` reference live-verified) and `tests/unit/test_model_evaluation_coordinator.py` (`102,763` B, `7de82b7df70a074895a7df620588219c7cddd1bd0db00d36b1cecfd9187b8138`).

---

## 3. Sources, Constraints & AST Boundary Audit

- **Authoritative Design & Governance Docs:** [Architecture](../architecture.md), [Module Interface Design](../module-interface-design.md), [Domain Contract](../domain-contract.md), [Plugin Registry Design](../plugin-registry.md), [Workflow State Model](../workflow-state-model.md), [Lifecycle Data Model](../lifecycle-data-model.md), [Implementation Plan §16](../implementation-plan.md#L437), [ADR 0006](../adr/0006-p0-submission-defense-hardening-acceptance.md), [ADR 0008](../adr/0008-p0-documentation-freeze-exception-acceptance.md), [ADR 0009](../adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md), [ADR 0010](../adr/0010-p0-w1b-plg01-detection-101-acceptance.md), [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md), [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md), [W1-B ExecPlan](checkpoint-p0-w1b-plg01-detection-101.md), [W2-A ExecPlan](checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md), [PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), [Review Contract](../agent/review_contract.md).
- **Complete AST Boundary Audit (`tests/architecture/test_p0_full_boundaries.py` & `tests/architecture/test_import_boundaries.py`):**
  1. `test_core_never_imports_plugins()` (`test_p0_full_boundaries.py:57-65`) and `test_core_does_not_import_concrete_plugins()` (`test_import_boundaries.py:35-43`): `src/ai_lifecycle/` never imports `ai_lifecycle_plugins`. `cli/seed.py` continues referencing plugins strictly via `python://ai_lifecycle_plugins.*:plugin` strings loaded through `LocalPythonPluginLoader`.
  2. `test_core_has_zero_domain_or_concrete_plugin_branching()` (`test_p0_full_boundaries.py:68-99`): excludes `cli/seed.py` (`L74-75`); zero other Core files are modified by W2-B.
  3. `test_plugins_import_only_stdlib_and_domain_contract()` (`test_p0_full_boundaries.py:102-133`) and `test_plugins_do_not_import_core_internals()` (`test_import_boundaries.py:46-64`): automatically walk `src/ai_lifecycle_plugins/**/*.py` via `rglob("*.py")`, verifying both `primary_cv_v1_0_1/` and `secondary_detection_v1_0_2/` import ONLY Python 3.12 stdlib and `ai_lifecycle.domain_contract` (zero `ai_lifecycle.infrastructure`, `sqlalchemy`, `cv2`, `PIL`, `numpy`, etc.).
  4. **Self-Contained Package AST Gap Closed in W2-B Unit Tests:** Because `test_p0_full_boundaries.py:107` skips `module.startswith("ai_lifecycle_plugins")`, it does not flag cross-plugin imports (which would break 100% `LocalPluginArtifactHasher` coverage). Following `W1-B` (`test_secondary_detection_plugin.py:1079-1088`), W2-B adds explicit AST tests verifying that **every** `.py` file in `primary_cv_v1_0_1/` and `secondary_detection_v1_0_2/` has **zero** `import ai_lifecycle_plugins...` or absolute `from ai_lifecycle_plugins... import ...` statements (only intra-package relative imports `level >= 1`).
  5. `test_api_and_cli_never_import_models_or_repository()` (`test_p0_full_boundaries.py:136-148`): `seed_primary_cv()` and `seed_secondary_detection()` in `src/ai_lifecycle/cli/seed.py` MUST check status via `.status.value == "ACTIVE"` / `.validation_status.value == "VALID"` and `policy_queries.require_active_policy(...)` using public service snapshots ONLY — NEVER importing `.models` or `.repository`.
- **Database Schema & Wheel Packaging Invariants:**
  - `plugin_registrations`: `UniqueConstraint("plugin_id", "version", name="uq_plugin_registrations_plugin_id_version")` naturally allows `("primary-cv-classifier", "1.0.0")` + `("primary-cv-classifier", "1.0.1")` and `("secondary-bbox-detector", "1.0.0")` + `("secondary-bbox-detector", "1.0.1")` + `("secondary-bbox-detector", "1.0.2")` to coexist simultaneously with zero schema changes (`alembic heads` stays at `d83e5a17c402`).
  - `quality_gate_policies`: `UniqueConstraint("policy_key", "version", name="uq_quality_gate_policies_policy_key_version")` naturally allows `("primary-cv-default-gate", "1.0.0")` + `("primary-cv-default-gate", "1.0.1")` and `("secondary-detection-default-gate", "1.0.0")` + `("1.0.1")` + `("1.0.2")` to coexist simultaneously with distinct `source_plugin_registration_id` provenance links.
  - `pyproject.toml:37` (`packages = ["src/ai_lifecycle", "src/ai_lifecycle_plugins"]`) automatically packages both new plugin sibling directories with zero `pyproject.toml` edits.

---

## 4. Scope

### 4.1 Completed Design Phase (`r01`–`r03` `PASS`) & Authorized Implementation Scope (`M3`–`M6`)
- Design phase (`r01`–`r03`) concluded with independent adversarial design sign-off `r03` **`PASS`** (`0` blocking, `0` non-blocking; `W2B-DR-01`–`W2B-DR-06` all `CLOSED`), Maintainer acceptance of **`W2B-D1` (Option A)** and **`W2B-D2`–`W2B-D5`**, and a bounded **Code Freeze Exception** for `M3`–`M6` offline implementation and verification.
- Authorized implementation is strictly confined to the `21` W2-B files in `§4.2` (`10` new plugin files, `src/ai_lifecycle/cli/seed.py`, `README.md`, `docs/demo-guide.md`, `7` W2-B test files, and this promoted ExecPlan), stopping at **`READY_FOR_REVIEW`** (`SECURITY HOLD = ACTIVE`).

### 4.2 Implemented W2-B Code, Test & Documentation Scope (`21` Files Total, Authorized Under `2026-11-26` Code Freeze Exception)

| Slice | Path | Action | Purpose |
| --- | --- | :---: | --- |
| **`primary_cv_v1_0_1` (`1.0.1`)** | `src/ai_lifecycle_plugins/primary_cv_v1_0_1/__init__.py` | Created | Export `PrimaryCVPluginV101` and `plugin = PrimaryCVPluginV101()`. |
| **`primary_cv_v1_0_1` (`1.0.1`)** | `src/ai_lifecycle_plugins/primary_cv_v1_0_1/image_io.py` | Created | Self-contained PGM/PNG codec: iterative PGM header/comment parser, PGM `maxval < 255` scaling + `> maxval` rejection + raster size cap, PNG positive-dimension + `compression`/`filter_method`/IEND/IDAT guards + bounded streaming `zlib.decompressobj()` zip-bomb defense (`PLG-04`). |
| **`primary_cv_v1_0_1` (`1.0.1`)** | `src/ai_lifecycle_plugins/primary_cv_v1_0_1/features.py` | Created | Self-contained deterministic 40-dim feature extractor with strict positive dimension / `maxval > 0` input guards (`100%` feature-value parity on valid inputs). |
| **`primary_cv_v1_0_1` (`1.0.1`)** | `src/ai_lifecycle_plugins/primary_cv_v1_0_1/classifier.py` | Created | Self-contained `LinearClassifier` persisting & strictly validating `schema="primary-cv-linear-v1"`, `version="1.0.1"`, `target_height`, `target_width`, non-empty unique classes, finite inputs/weights/biases/centroids, and exact binary payload length (zero trailing bytes) (`PLG-04`). |
| **`primary_cv_v1_0_1` (`1.0.1`)** | `src/ai_lifecycle_plugins/primary_cv_v1_0_1/plugin.py` | Created | Self-contained `PrimaryCVPluginV101` (`version="1.0.1"`, policy `version="1.0.1"`): `PLG-02` empty-dataset rejection, safe malformed-manifest validation (no uncaught `TypeError`/`AttributeError`), direct-`os.lstat()` `image_ref` confinement across all 4 methods, `PLG-04` safe `evaluate()` JSON loading (zero `UnboundLocalError`/`AttributeError`), strict `model_local_path` key-presence precedence, and `target_height`/`target_width` consistency across `preprocess`/`train`/`evaluate`. |
| **`secondary_detection_v1_0_2` (`1.0.2`)** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/__init__.py` | Created | Export `SecondaryDetectionPluginV102` and `plugin = SecondaryDetectionPluginV102()`. |
| **`secondary_detection_v1_0_2` (`1.0.2`)** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/boxes.py` | Created | Self-contained 2D box geometry: per-class `nms()` (`PLG-05`), `zip(..., strict=True)` in `compute_detection_metrics()` (`PLG-06`), finite threshold validation, and removal of dead `_MATH_PI`. |
| **`secondary_detection_v1_0_2` (`1.0.2`)** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/image_io.py` | Created | Self-contained PGM/PNG codec + resizer: iterative PGM comment parser (no `RecursionError`), PGM whitespace separator check + `maxval < 255` scaling + `> maxval` rejection, PNG `width > 0 and height > 0` guard (no `ZeroDivisionError`), `compression`/`filter_method`/IDAT/IEND checks, bounded streaming `zlib.decompressobj()` zip-bomb defense, `zlib.error -> ValueError` translation, and `resize_image()` positive-dimension/length guards (`PLG-03`). |
| **`secondary_detection_v1_0_2` (`1.0.2`)** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/detector.py` | Created | Self-contained `BBoxDetector` (`version="1.0.2"`): exact-integer 2D summed-area-table (integral-image) `O(1)` window mean + precomputed luminance plane replacing `O(W^2 H^2)` `_score_region()` (`PLG-03`), hardened `load()` (positivity of `mean_width`/`mean_height`/`aspect_ratio`, threshold range, non-blank unique `class_label`s, strict non-finite JSON rejection, size caps, preserving `W1B-IR-01` zero-sample empty template compatibility), hardened `fit()` (non-empty images & >= 1 GT box), and removal of dead `_build_template()` (`PLG-03`, `PLG-06`). |
| **`secondary_detection_v1_0_2` (`1.0.2`)** | `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/plugin.py` | Created | Self-contained `SecondaryDetectionPluginV102` (`version="1.0.2"`, policy `version="1.0.2"`): `PLG-02` empty-dataset rejection (`samples: []`, `classes: []`, missing/blank `class_label`, 0 total boxes), safe malformed-manifest validation (zero `TypeError`/`AttributeError`), direct-`os.lstat()` `image_ref` confinement across all 4 methods, `PLG-05` extensionless file target handling in `train()`, strict W1-B key-presence model loading in `evaluate()`, and consistent format decoding. |
| **CLI Seeding** | `src/ai_lifecycle/cli/seed.py` | Modified | Keep `PRIMARY_CV_V1_0_0_REF`, `SECONDARY_DETECTION_V1_0_0_REF`, `SECONDARY_DETECTION_V1_0_1_REF`; set `PRIMARY_CV_REF` -> `primary_cv_v1_0_1` and `SECONDARY_DETECTION_REF` -> `secondary_detection_v1_0_2`; upgrade `seed_primary_cv()` to the exact fail-closed pre-disk validation & isolated dir (`datasets/primary_cv_v1_0_1`) pattern of `seed_secondary_detection()` (which uses isolated `datasets/secondary_detection_v1_0_2`). (`cli/main.py` needs zero edits.) |
| **Minimal Doc Sync (`W2B-D1` Option A)** | `README.md`, `docs/demo-guide.md` | Modified | Surgical sync of active `seed-demo`/`verify` default entrypoints & versions (`README.md:L303, L366-L380, L475-L480`; `docs/demo-guide.md:L18-L19, L65, L182-L183, L206, L674` updating `datasets\primary_cv_v1_0_1\manifest.json`) while explicitly documenting preserved immutable `1.0.0` / `1.0.1` releases and preserving 100% of ADR 0008/0009 hardening (exact `5` `Wait-DemoResource` occurrences). |
| **Contract Tests** | `tests/contract/test_real_domain_plugins_contract.py` | Modified | Parameterize all 5 real plugin releases (`primary_cv` `1.0.0`, `primary_cv_v1_0_1` `1.0.1`, `secondary_detection` `1.0.0`, `secondary_detection_v1_0_1` `1.0.1`, `secondary_detection_v1_0_2` `1.0.2`); extend fail-closed technical-error contract test and add `PLG-02` empty-dataset + traversal-rejection contract test for hardened releases (`primary_cv_v1_0_1`, `secondary_detection_v1_0_2`). |
| **Plugin Unit Tests** | `tests/unit/test_primary_cv_plugin.py`, `tests/unit/test_secondary_detection_plugin.py` | Modified | Retain 100% of existing `1.0.0` and `1.0.1` tests unchanged; append comprehensive test classes `TestPrimaryCVPluginV101` and `TestSecondaryDetectionPluginV102` covering every `PLG-02`–`PLG-06` defect, direct `os.lstat()` link/junction/error injection (with `Path.is_symlink`/`Path.is_junction` forbidden), zip bombs, integral-image equivalence & performance, immutability hashes, tamper sensitivity, and self-contained AST checks. |
| **Seed & CLI Unit Tests** | `tests/unit/test_seed_secondary_detection.py`, `tests/unit/test_seed_primary_cv.py`, `tests/unit/test_cli.py` | Modified / Created | Update `test_seed_secondary_detection.py` for `1.0.2` (preserving both `1.0.0` and `1.0.1` legacy DB rows & dataset dirs); create `test_seed_primary_cv.py` testing all 6 DB states + pre-disk fail-closed + `datasets/primary_cv` `1.0.0` preservation; update `test_cli.py:235-237` ref assertions. |
| **Coordinator & Coexistence Tests (`W2B-D5`)** | `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` | Created | Offline tests proving (a) `DomainValidationCoordinator` maps `PLG-02` empty/malformed/traversal manifests on `primary_cv_v1_0_1` and `secondary_detection_v1_0_2` to `ValidationResult(valid=False)` + `WorkflowState.VALIDATION_FAILED` (NEVER technical `FAILED`), (b) `ModelEvaluationCoordinator` maps malformed eval JSON / corrupt `LinearClassifier` / corrupt `BBoxDetector` weights to technical `EvaluationRunStatus.FAILED` + `WorkflowState.FAILED`, and (c) simultaneous `verify_capability_snapshot()` coexistence of `primary_cv` `1.0.0` + `1.0.1` AND `secondary_detection` `1.0.0` + `1.0.1` + `1.0.2` without touching W2-A's `test_model_evaluation_coordinator.py`. |
| **Promoted ExecPlan** | `docs/plans/checkpoint-p0-w2b-plugin-security-hardening.md` | Created | Promoted authoritative W2-B ExecPlan updated to baseline `2c70795`, `ADR 0011` & `ADR 0012`, accepted `W2B-D1`–`W2B-D5`, completed `M1`–`M6`, executed offline verification results, exact 20-file SHA-256 manifest, and `READY_FOR_REVIEW` status. |

---

## 5. Exclusions

1. **Zero edits to immutable legacy plugins:** All 5 files of `src/ai_lifecycle_plugins/primary_cv/` (`1.0.0`), all 5 files of `src/ai_lifecycle_plugins/secondary_detection/` (`1.0.0`), and all 5 files of `src/ai_lifecycle_plugins/secondary_detection_v1_0_1/` (`1.0.1`) MUST remain 100% byte-for-byte unchanged.
2. **Zero edits to Core Framework modules:** `src/ai_lifecycle/plugin_management/*`, `workflow/*`, `evaluation/*`, `dataset/*`, `model_lifecycle/*`, `human_review/*`, `audit_provenance/*`, `infrastructure/*`, `api/*`, and `cli/main.py` are strictly untouched.
3. **Zero overlap with committed W2-A / W2-C or sibling Wave 2 plans:**
   - Zero edits to any W2-A subject (`local_artifact_store.py`, `infrastructure/__init__.py`, `workflow/evaluation.py`, `test_local_artifact_store.py`, `test_model_evaluation_coordinator.py`, `test_evaluation_and_quality_gate.py`, `checkpoint-p0-w2a-core02-evaluation-artifact-sealing.md`).
   - Zero edits to `docs/technical-report.md`, `docs/testing.md`, `CHANGELOG.md` (W2-C), Core security/concurrency/migrations (W2-D), or API/CLI-01..06/`test_p0_full_boundaries.py`/`pyproject.toml`/`scripts/verify.ps1` (W2-E).
4. **Zero edits to protected worktree state:** `docs/current.md`, `docs/agent/current_stage.md`, `docs/reviews/`, `docs/review-snapshots/`, `docs/adr/`, all `14` pre-existing dirty tracked worktree files, and all `5` untracked deferred `M3-010` GCS files remain strictly untouched.
5. **Zero Alembic migrations or DB schema changes:** Revision `d83e5a17c402` remains the single head.
6. **Zero E2E file edits:** `tests/e2e/test_api_and_cli_e2e.py` and `tests/e2e/test_p0_lifecycle_scenarios.py` explicitly pin `1.0.0` refs (`L37-38` and `L91-92`) and `test_cli_e2e_workflow` (`L370-407`) is version-agnostic; both remain untouched and compatible.
7. **Zero database connections, Git staging/commits, or publication:** `DATABASE_URL` remains unset offline; `SECURITY HOLD = ACTIVE`.

---

## 6. Modules, Interfaces, and Detailed Technical Design

### 6.1 Complete Repository-Wide Caller, Test, Seed & Boundary Audit (Baseline `2c70795`)

| File | Observed Lines | Current Reference / Usage | W2-B Impact & Required Action |
| --- | --- | --- | --- |
| `src/ai_lifecycle/cli/seed.py` | `L43-45, L138-392` | Defines `PRIMARY_CV_REF` (`1.0.0`), `SECONDARY_DETECTION_V1_0_0_REF` (`1.0.0`), `SECONDARY_DETECTION_REF` (`1.0.1`); `seed_primary_cv()` writes `datasets/primary_cv` before checking reg/policy; `seed_secondary_detection()` checks reg/policy before writing `datasets/secondary_detection_v1_0_1`. | **Update:** Advance `PRIMARY_CV_REF` -> `1.0.1`, `SECONDARY_DETECTION_REF` -> `1.0.2`; retain all 3 historical constants; harden `seed_primary_cv()` to match `W1B-IR-02` pre-disk fail-closed pattern; isolate `datasets/primary_cv_v1_0_1` and `datasets/secondary_detection_v1_0_2`. |
| `src/ai_lifecycle/cli/main.py` | `L201-225` | `handle_verify()` imports `PRIMARY_CV_REF, SECONDARY_DETECTION_REF` from `ai_lifecycle.cli.seed` and loads both via `LocalPythonPluginLoader`. | **Zero edits needed:** Automatically verifies `primary_cv_v1_0_1` (`1.0.1`) and `secondary_detection_v1_0_2` (`1.0.2`)! |
| `src/ai_lifecycle/plugin_management/artifact_integrity.py` | `L12-116` | `LocalPluginArtifactHasher` hashes single package dir in `spec.submodule_search_locations[0]` via `root.rglob("*")`. | **Zero edits:** Both new packages are 100% self-contained sibling dirs -> 100% hash coverage automatically. |
| `src/ai_lifecycle/workflow/validation.py` | `L170-188, L243-259` | Passes `ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=source.manifest_ref, ...))`. Catches plugin `Exception` as `ValidationFailureCode.EXECUTION_FAILED` (`WorkflowState.FAILED`), while `ValidationOutput(valid=False)` transitions to `WorkflowState.VALIDATION_FAILED`. | **Zero edits:** `PLG-02` catches all manifest/image/confinement violations inside `validate()` and returns `ValidationOutput(valid=False)` -> `VALIDATION_FAILED`! |
| `src/ai_lifecycle/workflow/training.py` | `L340, L448-449` | Sets `run_context["input_local_path"] = str(resolved) if resolved is not None else None` and `output_target.local_path = .../model.bin`. | **Zero edits:** Both new plugins treat `None` in `input_local_path` as absent fallback sentinel (not an error!), while rejecting blank/wrong-type non-`None` strings. |
| `src/ai_lifecycle/workflow/evaluation.py` | `L286-291` | Sets `evaluation_context["model_local_path"] = str(model_local_path)` (always non-None str) and `"evaluation_data_local_path": str(eval_local_path) if eval_local_path is not None else None`. | **Zero edits:** Both new plugins enforce strict key-presence for `model_local_path` (rejecting `None`/blank/non-str) while honoring Core's `None` sentinel on `evaluation_data_local_path`. |
| `tests/architecture/test_p0_full_boundaries.py` | `L22-148` | AST boundary checks across `src/ai_lifecycle/` and `src/ai_lifecycle_plugins/`. | **Zero edits:** Automatically validates both new plugin packages; W2-B adds sibling zero-cross-import AST tests in unit suites. |
| `tests/contract/test_real_domain_plugins_contract.py` | `L48-56, L153-159, L306-340` | Parameterizes `REAL_PLUGIN_REFS` (`3` refs) and `test_real_plugin_fail_closed_evaluation_technical_errors` (`2` refs). | **Update:** Add `PRIMARY_CV_V1_0_1_REF` and `SECONDARY_DETECTION_V1_0_2_REF` (`5` total refs), extend fail-closed evaluation test to `4` refs, add `PLG-02` validation contract test for the `2` W2-B hardened releases. |
| `tests/unit/test_primary_cv_plugin.py` | `L1-982` | Unit tests for `primary_cv` (`1.0.0`). | **Append:** Keep all existing `1.0.0` tests untouched; add `TestPrimaryCVPluginV101` covering `PLG-02`, `PLG-04`, immutability, tamper sensitivity, and AST check. |
| `tests/unit/test_secondary_detection_plugin.py` | `L1-1106` | Unit tests for `secondary_detection` (`1.0.0`) and `v1_0_1` (`1.0.1`). | **Append:** Keep all existing `1.0.0` & `1.0.1` tests untouched; add `TestSecondaryDetectionPluginV102` covering `PLG-02`, `PLG-03`, `PLG-05`, `PLG-06`, immutability, tamper sensitivity, and AST check. |
| `tests/unit/test_seed_secondary_detection.py` | `L1-550` | Asserts `seed_secondary_detection()` registers `1.0.1` and preserves `1.0.0`. | **Update:** Align assertions to `1.0.2`, add preservation proof for BOTH `1.0.0` and `1.0.1` legacy DB rows and `datasets/secondary_detection` + `datasets/secondary_detection_v1_0_1` dirs. |
| `tests/unit/test_cli.py` | `L230-259` | Asserts `SECONDARY_DETECTION_REF == "...secondary_detection_v1_0_1:plugin"`. | **Update:** Assert `PRIMARY_CV_REF == "...primary_cv_v1_0_1:plugin"` and `SECONDARY_DETECTION_REF == "...secondary_detection_v1_0_2:plugin"`. |
| `tests/unit/test_audit_and_provenance.py` | `L359` | Dummy string `artifact_ref="ai_lifecycle_plugins.primary_cv:plugin"` in schema test. | **Zero impact / untouched.** |
| `tests/unit/test_model_evaluation_coordinator.py` | `L1355-1765` | Tests `W1-B` `1.0.0`/`1.0.1` and committed `W2-A` (`8bc5c2c`) sealing. | **Zero edits (`W2B-D5`):** Preserves `1.0.0`/`1.0.1` tests passing and avoids file conflict with committed `W2-A` (`8bc5c2c`). |
| `tests/e2e/test_api_and_cli_e2e.py` | `L37-38, L253-265, L370-407` | API E2E explicitly registers `primary_cv` `1.0.0`; CLI E2E calls `seed-demo --domain primary-cv`, `run-workflow`, `verify` without hardcoding `1.0.0`. | **Zero edits / zero breakage:** `1.0.0` preserved intact; CLI E2E works seamlessly with `1.0.1`. |
| `tests/e2e/test_p0_lifecycle_scenarios.py` | `L91-92, L337, L804` | Explicitly pins `1.0.0` for `primary_cv` and `secondary_detection`. | **Zero edits / zero breakage:** Both `1.0.0` packages preserved byte-for-byte. |
| `README.md` & `docs/demo-guide.md` | `README.md:L303,366-380,475-480`; `docs/demo-guide.md:L18-19,65,182-183,206,674` | Documents active `seed-demo`/`verify` defaults; `docs/demo-guide.md:674` referenced `datasets\primary_cv\manifest.json`. | **Implemented (`W2B-D1` Option A):** Updated active defaults to `primary_cv_v1_0_1` (`1.0.1`) & `secondary_detection_v1_0_2` (`1.0.2`), synced `docs/demo-guide.md:674` to `datasets\primary_cv_v1_0_1\manifest.json`, and preserved immutable `1.0.0`/`1.0.1` notes + all ADR 0008/0009 safeguards (`5` `Wait-DemoResource` occurrences). |

---

### 6.2 CRITICAL `PLG-02` — Dataset Confinement, Direct `os.lstat()` Link/Junction Rejection, Empty-Dataset Rejection & Safe Manifest Validation

*(Implemented identically and self-contained inside BOTH `src/ai_lifecycle_plugins/primary_cv_v1_0_1/plugin.py` and `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/plugin.py` — zero cross-plugin imports!)*

```mermaid
flowchart LR
    Ref["Manifest image_ref"] --> Lex["1. Lexical Guard (str, non-blank, no NUL/ctrl, no colon/backslash/dotdot)"]
    Lex --> Root["2. Dataset Root Check (os.lstat non-link S_ISDIR + resolve strict)"]
    Root --> Walk["3. Segment Walk (os.lstat non-link S_ISDIR + is_relative_to root)"]
    Walk --> Leaf["4. Leaf Check & Bounded Open (os.lstat non-link S_ISREG + O_NOFOLLOW + fstat identity <= 64 MiB)"]
    Leaf --> Decode["5. Hardened Codec (Iterative PGM maxval scaling / Bounded zlib PNG)"]
```

#### 6.2.1 Direct `os.lstat()` Symlink & NTFS Junction Classifier (ZERO `Path.is_symlink()` / `Path.is_junction()` Calls)

Exactly matching the `W2A-DR-04` security standard proven in `LocalArtifactStore` (`src/ai_lifecycle/infrastructure/local_artifact_store.py:230-278`), neither new plugin may call `Path.is_symlink()` or `Path.is_junction()` (because Windows Python 3.12 `ntpath.isjunction()` swallows `OSError` from `os.lstat()` and silently returns `False`). Both plugins implement:

```python
_MAX_MANIFEST_BYTES = 16 * 1024 * 1024  # 16 MiB
_MAX_IMAGE_FILE_BYTES = 64 * 1024 * 1024  # 64 MiB
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_BINARY = getattr(os, "O_BINARY", 0)


def _is_link_or_junction_stat(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_tag = getattr(info, "st_reparse_tag", 0)
    return reparse_tag in (
        getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
        getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
    )


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)


def _lstat_non_link(path: Path, message: str) -> os.stat_result:
    info = os.lstat(path)  # FileNotFoundError / PermissionError / OSError propagate directly!
    if _is_link_or_junction_stat(info):
        raise ValueError(message)
    return info
```

#### 6.2.2 Strict Relative `image_ref` Lexical Validation & Confined Bounded Read

```python
def _validate_relative_image_ref(image_ref: object) -> tuple[str, ...]:
    if not isinstance(image_ref, str):
        raise ValueError(f"image_ref must be a string, got {type(image_ref).__name__}")
    if not image_ref or image_ref != image_ref.strip():
        raise ValueError("image_ref must be a non-empty string without surrounding whitespace")
    if "\x00" in image_ref or any(ord(ch) < 32 or ord(ch) == 0x7F for ch in image_ref):
        raise ValueError("image_ref must not contain control characters or NUL bytes")
    if "://" in image_ref or ":" in image_ref:
        raise ValueError("image_ref must be a relative path without URI scheme or drive prefix")
    if "\\" in image_ref or image_ref.startswith("/") or image_ref.endswith("/"):
        raise ValueError("image_ref must use relative POSIX '/' separators inside dataset root")
    parts = tuple(image_ref.split("/"))
    for part in parts:
        if part in {"", ".", ".."}:
            raise ValueError(f"image_ref contains forbidden path segment {part!r}")
    if Path(image_ref).is_absolute():
        raise ValueError("image_ref must not be an absolute path")
    return parts


def _read_confined_image_bytes(manifest_dir: Path, image_ref: object) -> tuple[Path, bytes]:
    parts = _validate_relative_image_ref(image_ref)

    # 1. Inspect manifest_dir itself via direct os.lstat() (reject symlinked/junctioned dataset root),
    #    then canonicalize OS ancestor symlinks (e.g., /var -> /private/var) via resolve(strict=True).
    root_info = _lstat_non_link(manifest_dir, "Dataset root directory must not be a symlink or junction")
    if not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("Dataset root path is not a directory")
    resolved_root = manifest_dir.resolve(strict=True)

    # 2. Walk every intermediate segment inside dataset root.
    current = resolved_root
    for segment in parts[:-1]:
        current = current / segment
        seg_info = _lstat_non_link(
            current,
            f"Image directory segment {segment!r} must not be a symlink or junction",
        )
        if not stat.S_ISDIR(seg_info.st_mode):
            raise ValueError(f"Image parent path segment {segment!r} is not a directory")
        resolved_seg = current.resolve(strict=True)
        if not resolved_seg.is_relative_to(resolved_root):
            raise ValueError("Image directory path escapes dataset root")

    # 3. Inspect leaf path via direct os.lstat() + containment check.
    leaf = current / parts[-1]
    pre_info = _lstat_non_link(leaf, "Image path must not be a symlink or junction")
    if not stat.S_ISREG(pre_info.st_mode):
        raise ValueError("Image path must reference a regular file")
    resolved_leaf = leaf.resolve(strict=True)
    if not resolved_leaf.is_relative_to(resolved_root):
        raise ValueError("Image path escapes dataset root")
    if pre_info.st_size > _MAX_IMAGE_FILE_BYTES:
        raise ValueError(
            f"Image file size ({pre_info.st_size} bytes) exceeds limit ({_MAX_IMAGE_FILE_BYTES} bytes)"
        )

    # 4. Bounded read with POSIX O_NOFOLLOW + fstat/post-lstat identity stability checks.
    fd = os.open(leaf, os.O_RDONLY | _O_NOFOLLOW | _O_BINARY)
    try:
        fd_info = os.fstat(fd)
        if not stat.S_ISREG(fd_info.st_mode):
            raise ValueError("Opened image descriptor is not a regular file")
        if _stat_identity(fd_info) != _stat_identity(pre_info):
            raise ValueError("Image file changed concurrently during open")
        if fd_info.st_size > _MAX_IMAGE_FILE_BYTES:
            raise ValueError("Image file size exceeds allowed limit")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > _MAX_IMAGE_FILE_BYTES:
                raise ValueError("Image file grew beyond allowed size limit during read")
            chunks.append(chunk)
    finally:
        os.close(fd)

    post_info = _lstat_non_link(leaf, "Image path became a symlink or junction during read")
    if not stat.S_ISREG(post_info.st_mode) or _stat_identity(post_info) != _stat_identity(fd_info):
        raise ValueError("Image file changed concurrently during read")

    return resolved_leaf, b"".join(chunks)
```

- **Honest Platform Confinement Boundary (`W2B-D4`, aligned with accepted `W2A-D5`):** On POSIX, `os.O_NOFOLLOW` enforces kernel-atomic non-follow at leaf open. On Windows Python 3.12, `getattr(os, "O_NOFOLLOW", 0) == 0`, so confinement relies on direct `os.lstat()` symlink/NTFS-junction classification (`S_ISLNK` + `IO_REPARSE_TAG_SYMLINK` / `IO_REPARSE_TAG_MOUNT_POINT`), `resolve(strict=True).is_relative_to(resolved_root)`, and pre-open `os.lstat()` + `os.fstat()` + post-read `os.lstat()` identity verification under host OS directory permissions (and preserving the P0 caveat that plugins execute in-process with Core).
- **Mandatory Confinement Coverage:** `_read_confined_image_bytes(manifest_dir, image_ref)` is invoked in **ALL FOUR** manifest-reading methods of BOTH plugins: `validate()`, `preprocess()`, `train()` (raw dataset branch), and `evaluate()` (raw dataset branch). `secondary_detection_v1_0_2` NEVER calls `_resolve_local_path()` for `image_ref`!

#### 6.2.2a Shared Intra-Package Bounded Regular-File Reader & Hardened Atomic Writer (`W2B-DR-02`)

*(Implemented self-contained inside BOTH `primary_cv_v1_0_1` and `secondary_detection_v1_0_2` — zero cross-plugin imports and zero calls to `Path.is_symlink()`/`Path.is_junction()`/`Path.is_dir()`!)*

1. **Bounded Regular-File Reader (`_read_bounded_regular_file(path: Path, max_bytes: int, label: str) -> bytes`):**
   - Replaces **all** unbounded `path.read_bytes()` calls across manifests (`_MAX_MANIFEST_BYTES = 16 MiB`), prepared bundles (`_MAX_PREPARED_BUNDLE_BYTES = 128 MiB`), AND model weights (`_MAX_MODEL_FILE_BYTES = _MAX_WEIGHTS_FILE_BYTES = 64 MiB` in `primary_cv_v1_0_1/plugin.py` and `secondary_detection_v1_0_2/detector.py`):
     ```python
     def _read_bounded_regular_file(path: Path, max_bytes: int, label: str) -> bytes:
         pre_info = _lstat_non_link(path, f"{label} must not be a symlink or junction")
         if not stat.S_ISREG(pre_info.st_mode):
             raise ValueError(f"{label} must be a regular file")
         if pre_info.st_size > max_bytes:
             raise ValueError(
                 f"{label} size ({pre_info.st_size} bytes) exceeds limit ({max_bytes} bytes)"
             )
         fd = os.open(path, os.O_RDONLY | _O_NOFOLLOW | _O_BINARY)
         try:
             fd_info = os.fstat(fd)
             if not stat.S_ISREG(fd_info.st_mode):
                 raise ValueError(f"{label} descriptor is not a regular file")
             if _stat_identity(fd_info) != _stat_identity(pre_info):
                 raise ValueError(f"{label} changed concurrently during open")
             if fd_info.st_size > max_bytes:
                 raise ValueError(f"{label} size exceeds limit ({max_bytes} bytes)")
             chunks: list[bytes] = []
             total = 0
             while True:
                 chunk = os.read(fd, 65536)
                 if not chunk:
                     break
                 total += len(chunk)
                 if total > max_bytes:
                     raise ValueError(f"{label} grew beyond limit ({max_bytes} bytes) during read")
                 chunks.append(chunk)
         finally:
             os.close(fd)
         post_info = _lstat_non_link(path, f"{label} became a symlink or junction during read")
         if not stat.S_ISREG(post_info.st_mode) or _stat_identity(post_info) != _stat_identity(fd_info):
             raise ValueError(f"{label} changed concurrently during read")
         return b"".join(chunks)
     ```
   - **Strict JSON Object Loader (`_load_strict_json_object(path: Path, *, max_bytes: int, label: str) -> dict[str, Any]`):** Calls `_read_bounded_regular_file(path, max_bytes, label)`, decodes strict UTF-8 (`UnicodeDecodeError -> ValueError`), parses via `json.loads(..., parse_constant=_reject_non_finite_json)` (`json.JSONDecodeError -> ValueError`), and requires `isinstance(data, dict)` (else `ValueError`).
2. **Hardened Atomic File Writer (`_write_atomic_bytes(target_path: Path, payload: bytes, label: str) -> str`):**
   - Used uniformly by `preprocess()`, `train()`, and `BBoxDetector.save()` in BOTH plugins:
     1. Ensure parent dir exists (`os.makedirs(target_path.parent, exist_ok=True)`), then verify `parent_info = _lstat_non_link(target_path.parent, f"{label} parent must not be a symlink or junction")` and `stat.S_ISDIR(parent_info.st_mode)` (else `ValueError`).
     2. Inspect the **final destination** `target_path` (including `<dir>/weights.bin` after directory dispatch!) via direct `os.lstat(target_path)`: if present, reject symlink/junction (`_is_link_or_junction_stat`) OR non-regular target (`not stat.S_ISREG`, e.g., directory/FIFO) with `ValueError`.
     3. Compute `part_path = target_path.with_name(target_path.name + ".part")`; inspect `part_path` via `os.lstat(part_path)` (if present and link/junction or non-regular, raise `ValueError`).
     4. Pre-initialize `fd: int | None = None` and `owned_part = False` strictly before `try:`. Open `part_path` exclusively via `fd = os.open(part_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_BINARY, 0o600)` (if `FileExistsError` -> `raise ValueError(f"{label} temporary part file already exists: {part_path.name}")`), immediately set `owned_part = True`, verify `stat.S_ISREG(os.fstat(fd).st_mode)`, loop `os.write()` until all bytes written, `os.fsync(fd)`, close safely (`fd_to_close = fd; fd = None; os.close(fd_to_close)`), then `os.replace(part_path, target_path)` and immediately set `owned_part = False`.
     5. In `except BaseException:`: if `fd is not None`: best-effort `os.close(fd)`; if `owned_part`: verify `os.lstat(part_path)` is non-link `S_ISREG` and best-effort `os.unlink(part_path)` (never deleting an unowned colliding `.part` file!); re-raise original exception.
     6. Return `hashlib.sha256(payload).hexdigest()`.

#### 6.2.3 Safe Manifest Validation Rules (`validate()` — Zero Uncaught Exceptions)

| Check Category | `primary_cv_v1_0_1.validate()` Rule | `secondary_detection_v1_0_2.validate()` Rule | Outcome When Violated |
| --- | --- | --- | --- |
| **Input ref & manifest load** | `ref = input.dataset_ref or input.artifact_ref`; reject missing/blank/non-str ref, symlinked/missing/unreadable/oversized/non-UTF-8/invalid-JSON/non-object/NaN-Inf manifest. | Same, plus validate optional `dataset_local_path` / `metadata["local_path"]` without crashing on non-string or blank values. | `ValidationOutput(valid=False, violations=(...,))` (immediate return) |
| **`classes` field** | Must be a `list` with `len(classes) >= 1`; every element must be a non-empty `str` (`isinstance(c, str) and c.strip()`); reject duplicate class names. | Identical: must be a `list` with `len(classes) >= 1`; every element non-empty `str`; reject duplicates. | Blocking `violation` (`valid=False`) |
| **`samples` field** | Must be a `list` with `len(samples) >= 1`; `sample_count = len(samples)` if `isinstance(samples, list)` else `0` (prevents `L210` `TypeError`!). | Identical: must be a `list` with `len(samples) >= 1`; safe `sample_count` metadata. | Blocking `violation` (`valid=False`) |
| **Per-sample structure** | Each entry must be a `dict` (else violation + `continue`). `sample_id` safely derived (`str` if valid else `f"[{idx}]"`). | Identical. | Blocking `violation` (`valid=False`), zero `AttributeError` |
| **Per-sample `image_ref` & decode** | Call `_read_confined_image_bytes(manifest_dir, sample.get("image_ref"))` inside `try ... except (OSError, ValueError)` -> then decode via hardened `read_pgm`/`read_png` inside `try ... except ValueError`. | Identical, using unified `_decode_image_bytes(img_bytes, ...)` (supports PGM & PNG with hardened bounds/codec). | Blocking `violation` (`valid=False`), zero `TypeError`/`RecursionError`/`ZeroDivisionError` |
| **Per-sample label / boxes** | `label = sample.get("label")` must be a non-empty `str` in `class_set` (no `str(None)` / `str(123)` coercion). Per-class 0-sample check remains a `warning` only when `samples` is non-empty. | `boxes = sample.get("boxes")` must be present and a `list`. Each `b` in `boxes` must be a `dict`. `x_min, y_min, x_max, y_max` must be present, non-bool finite `int\|float`, satisfying `0 <= x_min < x_max <= img_w` and `0 <= y_min < y_max <= img_h`. `class_label` must be present (`"class_label" in b`), non-empty `str`, AND in `classes_declared` (always checked even if `classes` was invalid/empty!). Track `total_valid_boxes`; if `samples` is non-empty and `total_valid_boxes == 0`, add blocking violation `"Dataset contains no bounding-box annotations."` (`W2B-D3`). Individual negative images (`boxes: []`) remain valid alongside annotated images; declared classes with 0 boxes emit a `warning`. | Blocking `violation` (`valid=False`), zero `KeyError`/`TypeError` |

*(Strict Contract Rule: In `validate()`, NO malformed input, missing file, permission error, symlink/junction, traversal attempt, zip bomb, 0×0 PNG, or deeply commented PGM may raise an uncaught exception — every one MUST return `ValidationOutput(valid=False, violations=(...), ...)` so Core `DomainValidationCoordinator` transitions cleanly to `WorkflowState.VALIDATION_FAILED` and persists immutable `ValidationResult` evidence!)*

---

### 6.3 MAJOR `PLG-03` + `PLG-05` + `PLG-06` — `secondary-bbox-detector` `v1.0.2` (`src/ai_lifecycle_plugins/secondary_detection_v1_0_2/`)

#### 6.3.1 Plugin Identity & Version-Aligned Quality Gate Policy
- **Entrypoint:** `python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin`
- **Metadata:** `plugin_id="secondary-bbox-detector"`, `name="Secondary 2D Bounding-Box Detector"`, `version="1.0.2"`, `domain_type="object_detection_2d"`, all 5 capabilities (`VALIDATION`, `PREPROCESSING`, `TRAINING`, `EVALUATION`, `QUALITY_GATE_POLICY`).
- **Policy (`get_policy()`):** `policy_id="secondary-detection-default-gate"`, `version="1.0.2"`, unchanged domain thresholds (`mean_iou >= 0.65` AND `detection_f1 >= 0.75`, `CombinationRule.ALL`).

#### 6.3.2 Hardened Image Codecs & Resizer (`secondary_detection_v1_0_2/image_io.py`)
1. **Explicit Safety Caps:**
   - `_MAX_IMAGE_DIMENSION = 16_384`
   - `_MAX_DECOMPRESSED_IMAGE_BYTES = 64 * 1024 * 1024` (64 MiB)
   - `_MAX_COMPRESSED_IDAT_BYTES = 64 * 1024 * 1024` (64 MiB)
2. **Iterative PGM Comment Parser & `maxval < 255` Scaling (`read_pgm`):**
   - Replace recursive `_read_pgm_token()` (`1.0.1/image_io.py:32-50`) with a pure iterative loop:
     ```python
     def _read_pgm_token(data: bytes, pos: int) -> tuple[bytes, int]:
         n = len(data)
         while pos < n:
             b = data[pos]
             if b in (0x20, 0x09, 0x0D, 0x0A):  # space, \t, \r, \n
                 pos += 1
             elif b == 0x23:  # '#' comment to end of line
                 nl = data.find(b"\n", pos)
                 pos = n if nl == -1 else nl + 1
             else:
                 break
         start = pos
         while pos < n and data[pos] not in (0x20, 0x09, 0x0D, 0x0A, 0x23):
             pos += 1
         if start == pos:
             raise ValueError("Unexpected end of PGM header")
         return data[start:pos], pos
     ```
   - Handles arbitrarily many comment lines (e.g., `10,000` consecutive `# comment\n` lines) in `O(N)` time and `O(1)` call stack (zero `RecursionError`).
   - Validates `width > 0`, `height > 0`, `width <= _MAX_IMAGE_DIMENSION`, `height <= _MAX_IMAGE_DIMENSION`, `width * height <= _MAX_DECOMPRESSED_IMAGE_BYTES`, `1 <= maxval <= 255`.
   - Verifies the single separator byte immediately after `maxval` exists **and** is whitespace (`data[pos] in (0x20, 0x09, 0x0D, 0x0A)`), then advances `pos += 1`.
   - Enforces **exact raster length** (`W2B-DR-05`): `remaining = len(data) - pos`; if `remaining != expected`, raises `ValueError(f"PGM raster length mismatch: expected {expected}, got {remaining}")` (rejecting BOTH truncated rasters AND trailing garbage bytes!).
   - When `maxval < 255`: rejects any pixel `> maxval` (`ValueError`), then deterministically scales to 8-bit `[0, 255]` via exact integer half-up rounding: `bytes((p * 255 + maxval // 2) // maxval for p in raster)`. When `maxval == 255`, returns `bytes(raster)` directly (zero overhead, exact `1.0.0`/`1.0.1` parity).
3. **Hardened PNG Decoder with 0×0 Guard & Flush-Free Bounded Streaming `zlib` Decompression (`read_png`, `W2B-DR-01`):**
   - Validates PNG magic, first chunk `IHDR` with `len(ihdr_data) == 13`, and CRC-32 on every chunk (translating any `struct.error` during chunk/IHDR unpacking to `ValueError`).
   - Validates **all** IHDR fields:
     - `width > 0 and height > 0` (fixes `0x0` `ZeroDivisionError`!)
     - `width <= _MAX_IMAGE_DIMENSION and height <= _MAX_IMAGE_DIMENSION`
     - `bit_depth == 8`, `color_type in (0, 2)`, `compression == 0`, `filter_method == 0`, `interlace == 0`.
   - Computes `expected_raw = height * (1 + width * channels)` **before** scanning/decompressing `IDAT` and immediately raises `ValueError` if `expected_raw > _MAX_DECOMPRESSED_IMAGE_BYTES` (defeats huge-dimension zip bombs with **0 bytes** decompressed).
   - Strict chunk-sequence validation (`while pos < len(data):`):
     - Reject duplicate `IHDR` chunk (`chunk_type == _PNG_IHDR` -> `ValueError("PNG: duplicate IHDR chunk")`).
     - Accumulate `IDAT` chunks while enforcing cumulative compressed size `<= _MAX_COMPRESSED_IDAT_BYTES`.
     - On `IEND`: require `len(chunk_data) == 0` (else `ValueError`), set `seen_iend = True`, and `break`.
     - After loop: require `seen_iend is True`, `pos == len(data)` (rejecting `IDAT` after `IEND` and any trailing garbage bytes after `IEND`!), and `len(idat_parts) > 0`.
   - **Flush-free bounded streaming `zlib` decompression (empirically verified on Python 3.12 — NEVER calls `decompressor.flush()`!):**
     *(Rationale: Python 3.12 `zlib.Decompress.flush([length])` takes no `max_length` kwarg (`TypeError`) and treats positional `length` only as an initial buffer hint, unboundedly decompressing zip bombs!)*
     ```python
     decompressor = zlib.decompressobj()
     out_chunks: list[bytes] = []
     total_out = 0
     limit = expected_raw + 1
     try:
         for chunk in idat_parts:
             if not chunk:
                 continue
             if decompressor.eof:
                 raise ValueError("PNG: unexpected IDAT data after end of zlib stream")
             buf = chunk
             while buf:
                 remaining = limit - total_out
                 if remaining <= 0:
                     raise ValueError(
                         f"PNG: decompressed data exceeds expected size ({expected_raw} bytes)"
                     )
                 piece = decompressor.decompress(buf, remaining)
                 if piece:
                     out_chunks.append(piece)
                     total_out += len(piece)
                 if total_out > expected_raw:
                     raise ValueError(
                         f"PNG: decompressed data exceeds expected size ({expected_raw} bytes)"
                     )
                 if decompressor.unconsumed_tail:
                     if total_out >= expected_raw:
                         raise ValueError(
                             f"PNG: decompressed data exceeds expected size ({expected_raw} bytes)"
                         )
                     buf = decompressor.unconsumed_tail
                 else:
                     buf = b""
             if decompressor.unused_data:
                 raise ValueError("PNG: unexpected trailing bytes after zlib stream")
     except zlib.error as exc:
         raise ValueError(f"PNG: zlib decompression failed: {exc}") from exc
     if not decompressor.eof:
         raise ValueError("PNG: incomplete/truncated zlib stream")
     if decompressor.unconsumed_tail or decompressor.unused_data:
         raise ValueError("PNG: unexpected trailing bytes after zlib stream")
     if total_out != expected_raw:
         raise ValueError(f"PNG: decompressed {total_out} bytes, expected {expected_raw}")
     raw = b"".join(out_chunks)
     ```
     - Defeats both single-chunk and split-chunk small-`IHDR` zip bombs with at most `expected_raw + 1` bytes allocated, rejects truncated streams lacking Adler-32 trailer (`not decompressor.eof`), rejects post-`eof` `IDAT` chunks and `unused_data`, and translates all `zlib.error` to `ValueError`.
4. **Hardened `resize_image()`, `write_pgm()`, `write_png()`:**
   - Validate `img.width > 0`, `img.height > 0`, `img.channels in (1, 3)`, `len(img.pixels) == img.width * img.height * img.channels`, `target_width > 0`, `target_height > 0`, `target_width <= _MAX_IMAGE_DIMENSION`, `target_height <= _MAX_IMAGE_DIMENSION`, and `target_width * target_height * img.channels <= _MAX_DECOMPRESSED_IMAGE_BYTES`.

#### 6.3.3 `O(1)` Window-Mean Integral Image, Strict `load()`/`fit()`, and Dead-Code Cleanup (`secondary_detection_v1_0_2/detector.py`)

1. **Exact-Integer Summed-Area Table (Integral Image) Replacing `O(W^2 H^2)` `_score_region()`:**
   - Add helper `_build_luminance_and_integral(img: ImageBuffer) -> tuple[list[float], list[int], float, float]`:
     - Validates `img.width > 0`, `img.height > 0`, `img.channels in (1, 3)`, and exact pixel buffer length `img.width * img.height * img.channels`.
     - Builds in a single `O(W * H)` pass:
       - `lum`: flat `list[float]` of length `W * H` in `[0.0, 1.0]` (used for `8x8` template correlation without repeated channel unpacking).
       - `sat`: flat `list[int]` of length `(H + 1) * (W + 1)` with exact Python arbitrary-precision integers:
         - Grayscale (`channels == 1`): pixel value `p in 0..255`, `scale = 255.0`.
         - RGB (`channels == 3`): `299 * r + 587 * g + 114 * b in 0..255000`, `scale = 255000.0`.
       - `global_mean = sat[H * (W + 1) + W] / (W * H * scale)` — computed **once** in `O(1)`!
   - Add `_region_mean_from_sat(sat, width, height, scale, x0, y0, x1, y1) -> float`:
     - Applies identical coordinate clamping (`x0c = max(0, min(x0, width - 1))`, `y0c = max(0, min(y0, height - 1))`, `x1c = max(x0c + 1, min(x1, width))`, `y1c = max(y0c + 1, min(y1, height))`).
     - Computes `area_int = sat[y1c * (width + 1) + x1c] - sat[y0c * (width + 1) + x1c] - sat[y1c * (width + 1) + x0c] + sat[y0c * (width + 1) + x0c]` and returns `area_int / ((x1c - x0c) * (y1c - y0c) * scale)` in **`O(1)`** with **zero floating-point cancellation drift**!
   - Add `_score_region_fast(lum, sat, width, height, scale, global_mean, x0, y0, x1, y1, template) -> float`:
     - Uses `O(1)` `_region_mean_from_sat()` + precomputed `global_mean` + `O(64)` `8x8` template lookup directly from `lum`.
   - `predict(self, img: ImageBuffer, stride_ratio: float = 0.5) -> list[BoundingBox]`:
     - Validates `stride_ratio` is a finite non-bool number `> 0.0`.
     - Calls `_build_luminance_and_integral(img)` **once** per image, then calls `_score_region_fast(...)` across all sliding windows.
     - Total complexity drops from `O(C * W^2 * H^2)` to **`O(W * H + C * n_windows)`**.
     - Preserves `_score_region(self, img, x0, y0, x1, y1, template)` as a thin compatibility wrapper computing luminance/SAT for direct unit-test callers.
   - Numerical accuracy guarantee: matches `1.0.1` scores within `<= 1e-12` on both grayscale and RGB images!
2. **Hardened `BBoxDetector.fit()`, `save()`, and `load()` (`W2B-DR-02`, `W2B-DR-05`):**
   - `DetectorWeights.version` defaults to `"1.0.2"`.
   - `fit()` validates `len(images) > 0`, `len(images) == len(annotations)`, `1 <= image_width <= _MAX_IMAGE_DIMENSION`, `1 <= image_height <= _MAX_IMAGE_DIMENSION`, each `img` has valid positive dimensions/buffer, and `len(sorted_classes) > 0` (at least one GT box), raising `ValueError` otherwise.
   - `save()` validates finiteness of all numeric fields and template floats before `json.dumps(..., allow_nan=False)` and `struct.pack`, and writes via the hardened `_write_atomic_bytes(target_path, payload, "Detector weights")` helper (direct `os.lstat()` target/parent non-link & non-dir check, `O_CREAT | O_EXCL | O_NOFOLLOW` `.part` open, `os.fsync`, ownership-tracked `except:` cleanup).
   - `load()` reads `source_path` via `_read_bounded_regular_file(source_path, _MAX_WEIGHTS_FILE_BYTES, "Detector weights")` (direct `os.lstat()` non-link + `S_ISREG` + pre-open `<= 64 MiB` size check + `O_NOFOLLOW` + `fstat`/post-`lstat` identity — zero unbounded `source_path.read_bytes()`!), preserves full `W1B-DR-01`/`W1B-IR-01` strictness (including `sample_count == 0` with empty template valid, `sample_count > 0` with empty template rejected, compatibility with valid `"1.0.0"`, `"1.0.1"`, and `"1.0.2"` weights), AND adds:
     - Size caps: `manifest_len <= _MAX_MANIFEST_BYTES` (16 MiB), `declared_blob_len <= _MAX_TEMPLATE_BLOB_BYTES` (64 MiB).
     - Strict JSON parsing with `parse_constant=_reject_non_finite_json`.
     - Dimension & range bounds (`W2B-DR-05`): `0 <= image_width <= _MAX_IMAGE_DIMENSION`, `0 <= image_height <= _MAX_IMAGE_DIMENSION` (and `image_width > 0 and image_height > 0` whenever any class has `sample_count > 0`), `0.0 <= score_threshold <= 1.0`, `0.0 <= nms_iou_threshold <= 1.0`.
     - Per-class invariants: non-blank unique `class_label`s (`class_label.strip()` non-empty, duplicates rejected), `0.0 <= mean_intensity <= 1.0`, `-1.0 <= mean_contrast <= 1.0`, `aspect_ratio > 0`, `mean_width > 0`, `mean_height > 0`.
     - Consistent zero-sample invariant: if `sample_count == 0` and `tpl_len > 0`, reject (`ValueError`), paired with existing `sample_count > 0 and tpl_len == 0` rejection.
     - Atomic in-memory commit only after 100% validation succeeds.
3. **Dead Code Removal (`PLG-06`):** Remove the uncalled 68-line `_build_template()` function completely from `secondary_detection_v1_0_2/detector.py`.

#### 6.3.4 Per-Class NMS, `strict=True`, and Extensionless Target Path (`PLG-05`, `PLG-06`)

1. **Per-Class Greedy NMS (`secondary_detection_v1_0_2/boxes.py`):**
   - Validate `iou_threshold` is a finite non-bool number in `[0.0, 1.0]`.
   - Sort descending by `score` (stable Timsort preserving deterministic sliding-window tie order — 100% identical to `1.0.1` on all single-class datasets!).
   - Suppress `sorted_boxes[j]` **only when** `sorted_boxes[j].class_label == box.class_label and iou(box, sorted_boxes[j]) >= iou_threshold`.
   - Result: overlapping detections of distinct classes (e.g., `"person"` and `"vehicle"`) both survive NMS, while overlapping duplicates of the same class are suppressed.
2. **Strict Metric Alignment (`secondary_detection_v1_0_2/boxes.py`):**
   - Change `compute_detection_metrics()` loop from `zip(all_predictions, all_ground_truth, strict=False)` to `zip(all_predictions, all_ground_truth, strict=True)` so prediction/GT count mismatches raise `ValueError` immediately.
   - Remove dead `_MATH_PI = math.pi` line (use `math.isfinite` in `nms`/`iou_threshold` checks).
3. **Extensionless Target Path Fix & Hardened Atomic Write (`secondary_detection_v1_0_2/plugin.py` `train()`, `W2B-DR-02`):**
   - Replace `weights_path = target_path / "weights.bin" if target_path.suffix == "" else target_path` (`1.0.1/plugin.py:504`) with direct `os.lstat()` classification:
     ```python
     try:
         target_info = os.lstat(target_path)
     except FileNotFoundError:
         weights_path = target_path  # non-existent path (with OR without extension) is a file target!
     else:
         if _is_link_or_junction_stat(target_info):
             raise ValueError("train: output_target.local_path must not be a symlink or junction")
         if stat.S_ISDIR(target_info.st_mode):
             weights_path = target_path / "weights.bin"
         elif stat.S_ISREG(target_info.st_mode):
             weights_path = target_path
         else:
             raise ValueError("train: output_target.local_path must be a regular file or directory")
     ```
   - `detector.save(weights_path)` then executes `_write_atomic_bytes(weights_path, payload, "Detector weights")`, which inspects the **final** `weights_path` (including `<dir>/weights.bin` when `target_path` was a directory!) via direct `os.lstat()` rejecting symlinks, junctions, and directories, and opens `.part` exclusively with `O_CREAT | O_EXCL | O_NOFOLLOW` + ownership-tracked `except:` cleanup.
   - `preprocess()` writes directly via `_write_atomic_bytes(target_path, payload, "Prepared dataset")` (rejecting symlink/junction/directory targets).
4. **Direct `os.lstat()` Model Loading & Exact Non-`image_ref` Path Precedence (`secondary_detection_v1_0_2/plugin.py`, `W2B-DR-02`):**
   - **Remove `_resolve_local_path()` completely** from `secondary_detection_v1_0_2/plugin.py` (eliminating `ARTIFACT_ROOT`, `artifact_root`, `artifact_paths`, and scheme-stripping escapes!).
   - **`_load_detector_weights(model_ref, evaluation_context)`** preserves `W1B-DR-03` strict key-presence precedence (`"model_local_path" in evaluation_context` -> `"weights_path" in model_ref.metadata` -> `model_ref.artifact_ref`, rejecting explicit `None`/blank/non-`str` values with `ValueError` BEFORE touching disk), then dispatches via **direct `os.lstat(candidate_path)`** (zero `candidate_path.is_dir()` calls!):
     - `_lstat_non_link(candidate_path, ...)` (`FileNotFoundError`/`OSError` propagate directly).
     - If `stat.S_ISDIR(info.st_mode)`: `detector.load(candidate_path / "weights.bin")` (where `detector.load()` inspects `weights.bin` via `_read_bounded_regular_file`).
     - Elif `stat.S_ISREG(info.st_mode)`: `detector.load(candidate_path)`.
     - Else: `raise ValueError("Model weights path must be a regular file or directory")`.
   - **Exact Non-`image_ref` Dataset/Bundle Path Precedence** (honoring Core's `None` sentinel on optional `*_local_path` keys while rejecting any explicit non-`None` blank or non-`str` value with `ValueError`):
     - `validate()`: `validation_context["dataset_local_path"]` (`allow_none=True`) -> `dataset_ref.metadata["local_path"]` (`allow_none=True`) -> `dataset_ref.artifact_ref`.
     - `preprocess()`: `execution_context["source_data_local_path"]` (`allow_none=True`) -> `source_data_ref.metadata["local_path"]` (`allow_none=True`) -> `source_data_ref.artifact_ref`.
     - `train()` (prepared): `run_context["prepared_data_local_path"]` (`allow_none=True`) -> `run_context["input_local_path"]` (`allow_none=True`) -> `prepared_data_ref.metadata["local_path"]` (`allow_none=True`) -> `prepared_data_ref.artifact_ref`.
     - `train()` (raw): `run_context["input_local_path"]` (`allow_none=True`) -> `dataset_ref.metadata["local_path"]` (`allow_none=True`) -> `dataset_ref.artifact_ref`.
     - `evaluate()` (eval data): `evaluation_context["evaluation_data_local_path"]` (`allow_none=True`) -> `evaluation_context["prepared_data_local_path"]` (`allow_none=True`) -> `evaluation_data_ref.metadata["local_path"]` (`allow_none=True`) -> `evaluation_data_ref.artifact_ref`.
   - All manifest and prepared-bundle loads route through `_load_strict_json_object()` (`_MAX_MANIFEST_BYTES = 16 MiB` for raw manifests; `_MAX_PREPARED_BUNDLE_BYTES = 128 MiB` for prepared bundles).
5. **Unified Image Decoding & Non-`validate()` Input/Bundle/Threshold/Dimension Validation (`W2B-DR-03`):**
   - **Unified `_decode_image_bytes(data: bytes, source_label: str) -> tuple[ImageBuffer, str]`:** Used across ALL 4 methods (`validate`, `preprocess`, `train`, `evaluate`): `if data[:8] == _PNG_MAGIC: return read_png(data), "png"`; `if data[:2] == b"P5": return read_pgm(data), "pgm"`; else `raise ValueError(f"Unsupported image format in {source_label}")` (eliminates `1.0.1`'s silent PGM fallback divergence).
   - **Hardened `_decode_prepared_image(sample: Mapping[str, Any]) -> ImageBuffer`:** Requires `fmt = sample.get("image_format")` to be explicitly `"pgm"` or `"png"` (rejects missing/unknown format with `ValueError` — zero silent PGM fallback!), requires `hex_str = sample.get("image_bytes_b64")` to be a non-empty `str` with `len(hex_str) <= 2 * _MAX_IMAGE_FILE_BYTES`, decodes via `bytes.fromhex(hex_str)` (wrapping non-hex errors as `ValueError`), and calls `read_png(raw)` or `read_pgm(raw)`.
   - **`preprocess()`:** Requires `target_width` and `target_height` to be positive non-bool `int`s (`1 <= v <= _MAX_IMAGE_DIMENSION`), non-empty list of unique non-empty `str` `classes`, non-empty list of `dict` `samples`, confined image reads via `_read_confined_image_bytes()` + `_decode_image_bytes()`, strictly validated `boxes` (`list` of `dict`s, finite non-bool coords `0 <= x_min < x_max <= img.width` and `0 <= y_min < y_max <= img.height`, non-empty `str` `class_label in classes_declared`), and `total_boxes >= 1` across the dataset.
   - **`train()`:** Validates any explicitly provided `training_config` `target_width`/`target_height` as positive non-bool `int`s (`1 <= v <= _MAX_IMAGE_DIMENSION`).
     - *Prepared branch:* Requires `schema == "secondary-detection-prepared-v1"`, valid positive non-bool `int` `target_width`/`target_height` (`<= _MAX_IMAGE_DIMENSION`), **exact equality** with any explicitly provided `training_config` dimensions (else `ValueError`), non-empty `samples`, decoded image dimensions matching `(target_w, target_h)`, and strictly validated boxes (`0 <= x_min < x_max <= target_w`, `0 <= y_min < y_max <= target_h`, non-empty `str` `class_label`).
     - *Raw branch:* Validates non-empty `classes`/`samples`, reads images via `_read_confined_image_bytes()`, validates raw boxes strictly against raw image dimensions before `resize_image()` + `scale_boxes()`.
   - **`evaluate()`:**
     - Validates `iou_threshold` and `nms_threshold` are finite non-bool `int | float` in `[0.0, 1.0]` (else `ValueError`).
     - Requires `detector.weights.image_width > 0` and `detector.weights.image_height > 0` (else `ValueError` — no silent fallback to `_DEFAULT_TARGET_WIDTH`!).
     - Requires `samples = eval_data.get("samples")` to be a **non-empty `list` of `dict`s** (if empty or non-list -> `raise ValueError("evaluate: no evaluation samples found")`, preventing silent `0.0` -> `GATE_FAILED`!).
     - *Prepared branch (`schema == "secondary-detection-prepared-v1"`):* Requires `eval_data["target_width"] == detector.weights.image_width` and `eval_data["target_height"] == detector.weights.image_height`, decodes via hardened `_decode_prepared_image()`, verifies decoded `(img.width, img.height) == (target_w, target_h)`, and strictly validates GT boxes.
     - *Raw branch:* Reads each image via `_read_confined_image_bytes(eval_dir, s.get("image_ref"))` + `_decode_image_bytes()`, strictly validates raw GT boxes (non-bool finite coords within raw image bounds, non-empty `str` `class_label`), resizes to `(target_w, target_h)`, and scales GT boxes.

---

### 6.4 MAJOR `PLG-04` — `primary-cv-classifier` `v1.0.1` (`src/ai_lifecycle_plugins/primary_cv_v1_0_1/`)

#### 6.4.1 Plugin Identity & Version-Aligned Quality Gate Policy
- **Entrypoint:** `python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin`
- **Metadata:** `plugin_id="primary-cv-classifier"`, `name="Primary CV Classifier Plugin"`, `version="1.0.1"`, `domain_type="computer_vision_classification"`, all 5 capabilities.
- **Policy (`get_policy()`):** `policy_id="primary-cv-default-gate"`, `version="1.0.1"`, unchanged domain thresholds (`accuracy >= 0.80` AND `macro_f1 >= 0.80`, `CombinationRule.ALL`).

#### 6.4.2 Hardened `image_io.py` & `features.py` (`primary_cv_v1_0_1/`)
1. **PGM Exact Raster Length, `maxval < 255` Pixel Scaling & Iterative Parser (`image_io.py`, `W2B-DR-05`):**
   - Ensure `_read_token()` stops on `#` comments attached to tokens, handles `>= 5,000` comment lines iteratively in `O(1)` stack, validates `width > 0`, `height > 0`, `width <= _MAX_IMAGE_DIMENSION`, `height <= _MAX_IMAGE_DIMENSION`, `width * height <= _MAX_DECOMPRESSED_IMAGE_BYTES`, `1 <= maxval <= 255`, and whitespace separator after `maxval`.
   - Enforce **exact raster length** (`remaining = len(data) - pos`; if `remaining != expected`: `raise ValueError(...)`), rejecting BOTH truncated rasters AND trailing garbage bytes!
   - When `maxval < 255`: reject any raster byte `> maxval` (`ValueError`), then scale pixels accurately to 8-bit `[0, 255]` via `bytes((p * 255 + maxval // 2) // maxval for p in raster)`. When `maxval == 255`, return `bytes(raster)` identically to `1.0.0`.
2. **Flush-Free Bounded Streaming PNG `zlib` Decompression & Strict Chunk Guards (`image_io.py`, `W2B-DR-01`):**
   - Enforce `_MAX_IMAGE_DIMENSION = 16_384`, `_MAX_DECOMPRESSED_IMAGE_BYTES = 64 * 1024 * 1024`, `_MAX_COMPRESSED_IDAT_BYTES = 64 * 1024 * 1024`; translate all `struct.error` and `zlib.error` to `ValueError`.
   - Pre-check `expected_raw = height * (1 + width * channels) <= _MAX_DECOMPRESSED_IMAGE_BYTES` BEFORE scanning/decompressing `IDAT`.
   - Reject duplicate `IHDR`, non-empty `IEND`, missing `IEND`, missing `IDAT`, `IDAT` after `IEND`, and trailing bytes after `IEND` (`pos != len(data)`).
   - Use the **exact flush-free streaming `zlib.decompressobj().decompress(buf, remaining)` loop specified in `§6.3.2`** (zero `flush()` calls!), checking `decompressor.eof`, `not decompressor.unconsumed_tail`, `not decompressor.unused_data`, and `total_out == expected_raw`.
3. **Positive Dimension Guards (`features.py`):**
   - Validate `width > 0`, `height > 0`, `dst_width > 0`, `dst_height > 0`, `grid_rows > 0`, `grid_cols > 0`, `sobel_bins > 0`, and `maxval > 0` (all non-bool `int`), preserving 100% bit-for-bit identical 40-dim feature outputs on valid inputs.

#### 6.4.3 Hardened `LinearClassifier` (`primary_cv_v1_0_1/classifier.py`)
1. **Constructor Signature & Validation:**
   ```python
   class LinearClassifier:
       def __init__(
           self,
           classes: list[str],
           n_features: int,
           *,
           target_height: int = 16,
           target_width: int = 16,
       ) -> None:
   ```
   - Requires `classes` to be a non-empty list/sequence of non-empty unique `str`s (rejects `[]`, `[""]`, `[123]`, `["cat", "cat"]` with `ValueError`).
   - Requires `n_features`, `target_height`, `target_width` to be positive non-bool `int`s (`>= 1`, else `ValueError`).
2. **Hardened `fit()` and `predict_one()`/`predict()`:**
   - `fit()` validates `epochs` (non-bool `int >= 0`), `learning_rate` (finite non-bool number `> 0.0`), `l2_penalty` (finite non-bool number `>= 0.0`), `len(features) > 0`, `len(features) == len(labels)`, every feature vector has exact length `self.n_features` with all non-bool finite `int | float` elements, and every label is in `self.classes`.
   - Computes gradient descent updates safely and verifies post-fit `last_loss`, all `weights`, all `biases`, and all `centroids` are `math.isfinite(...)` before committing them (if overflow/NaN occurs, raises `ValueError` cleanly without mutating the classifier into a poisoned NaN state).
   - `predict_one()` validates `len(feat) == self.n_features` and every element is a non-bool finite `int | float` (rejecting NaN/Inf inference inputs with `ValueError`).
3. **Hardened `to_bytes()` / `from_bytes()` (`W2B-D2`):**
   - `to_bytes()` validates finiteness of all `biases`, `weights`, `centroids` and emits:
     ```json
     {
       "biases": [...],
       "classes": [...],
       "n_features": 40,
       "schema": "primary-cv-linear-v1",
       "target_height": 16,
       "target_width": 16,
       "version": "1.0.1"
     }
     ```
     serialized via `json.dumps(header, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("utf-8")`, followed by big-endian `float64` `weights` and `centroids`.
   - `from_bytes(data: bytes)` fails closed with `ValueError` on ANY defect:
     - `len(data) < 4` or `header_len == 0` or `header_len > _MAX_HEADER_BYTES` (16 MiB) or `4 + header_len > len(data)`.
     - Invalid UTF-8, invalid JSON, non-finite JSON constants (`NaN`/`Infinity`), or non-dict JSON root.
     - `header.get("schema") != "primary-cv-linear-v1"`.
     - Missing or invalid `classes` (empty, non-list, non-string/blank, duplicates), `n_features` (non-bool `int >= 1`), `target_height` (non-bool `int >= 1`), `target_width` (non-bool `int >= 1`), or `biases` (must be list of length `len(classes)` containing only finite non-bool numbers).
     - `n_classes * n_features > _MAX_MODEL_FLOATS` (`16_777_216`).
     - **Exact payload length:** `4 + header_len + 2 * size != len(data)` (rejects BOTH truncated AND trailing-byte payloads!).
     - Any non-finite float (`NaN`, `+Inf`, `-Inf`) in unpacked `flat_weights` or `flat_centroids`.

#### 6.4.4 Hardened `evaluate()`, `train()`, and `preprocess()` in `primary_cv_v1_0_1/plugin.py` (`W2B-DR-02`, `W2B-DR-03`)
1. **Fix `evaluate()` `UnboundLocalError` / `AttributeError`, Bounded Model Load & Strict GT Label Invariant (`PLG-04`):**
   - Model path resolution uses strict key-presence precedence: if `"model_local_path" in input.evaluation_context`, require non-blank `str` (else raise `ValueError` BEFORE reading any file); else require non-blank `input.model_ref.artifact_ref`. Load model weights strictly via `_read_bounded_regular_file(model_path, _MAX_MODEL_FILE_BYTES, "Model weights")` (zero unbounded `read_bytes()`, rejecting symlinks/junctions/directories/oversized files!).
   - Eval data path resolution honors Core's `None` sentinel (`evaluation.py:287-289`): if `"evaluation_data_local_path" in input.evaluation_context and input.evaluation_context["evaluation_data_local_path"] is not None`, require non-blank `str`; else use `input.evaluation_data_ref.artifact_ref`.
   - Load eval JSON **once** via `_load_strict_json_object(eval_path, max_bytes=_MAX_PREPARED_BUNDLE_BYTES, label="Evaluation data")` (rejects missing/symlinked/oversized/non-UTF-8/invalid-JSON/non-dict/NaN-Inf cleanly with `ValueError` or `OSError` — **zero `UnboundLocalError`, zero `AttributeError`**!).
   - **Strict GT Label Invariant (BOTH prepared & raw branches):** Every sample must be a `dict` whose `"label"` is a non-empty `str` (`isinstance(lbl, str) and bool(lbl.strip())`, zero `str(sample.get("label", ""))` coercion!) AND **`lbl in clf.classes`** (if an evaluation ground-truth label is absent from `clf.classes`, fail closed with `ValueError(f"evaluate: ground-truth label {lbl!r} is not in trained classifier classes")` rather than silently dropping it from `fn` and distorting `recall`/`macro_f1`!).
   - Branch strictly on `payload.get("schema") == "primary-cv-features-v1"`:
     - **Prepared feature bundle:** Validate `target_height` and `target_width` in bundle match `(clf.target_height, clf.target_width)` (else `ValueError`), `samples` is a non-empty `list` of `dict`s, each sample has a valid finite feature list of length `clf.n_features` and valid `label in clf.classes`.
     - **Raw manifest:** Require `samples` is a non-empty `list` of `dict`s. If `evaluation_config` specifies `target_height` or `target_width`, validate they are positive non-bool `int`s **matching** `(clf.target_height, clf.target_width)` (else `ValueError`); otherwise default directly to `(clf.target_height, clf.target_width)`! Load every image via `_read_confined_image_bytes(eval_path.parent, sample.get("image_ref"))`, require valid `label in clf.classes`, and extract features at `(clf.target_height, clf.target_width)`.
2. **Hardened `train()` and `preprocess()` (`W2B-DR-02`, `W2B-DR-03`):**
   - Validate `target_height`, `target_width` (positive non-bool `int`s, `1 <= v <= _MAX_IMAGE_DIMENSION`), `epochs` (non-bool `int >= 0`), `learning_rate` (finite non-bool `> 0.0`), `l2_penalty` (finite non-bool `>= 0.0`).
   - Validate `output_target` is a `Mapping` with non-blank `local_path` (raising `ValueError` instead of `AttributeError` when malformed) and write outputs strictly via `_write_atomic_bytes(target_path, payload, ...)` (direct `os.lstat()` non-link/non-dir target check, `O_CREAT | O_EXCL | O_NOFOLLOW` `.part` open, `os.fsync`, ownership-tracked `except:` cleanup).
   - **`preprocess()`:** Load manifest via `_load_strict_json_object(..., max_bytes=_MAX_MANIFEST_BYTES)`, validate non-empty `classes` (unique non-empty `str`s) and non-empty `samples` (`list` of `dict`s), require every sample's `label` to be a non-empty `str` in `class_set`, and load every image via `_read_confined_image_bytes()`.
   - **`train()` prepared branch (`input.prepared_data_ref is not None`):** Resolve prepared bundle path via strict precedence (`"prepared_data_local_path"` [`allow_none=True`] -> `"input_local_path"` [`allow_none=True`, Core sentinel] -> `prepared_data_ref.artifact_ref`), load via `_load_strict_json_object(..., max_bytes=_MAX_PREPARED_BUNDLE_BYTES)`, require `schema == "primary-cv-features-v1"`, validate non-empty `classes` (unique non-empty `str`s), non-empty `samples` of `dict`s with valid finite feature vectors and `label in classes`, read & validate `target_height` and `target_width` from the prepared bundle, **reject any explicit `training_config` `target_height`/`target_width` conflicting with the prepared bundle's dimensions (`ValueError`)**, pass `(target_height, target_width)` to `LinearClassifier`, and record `"target_height": target_height, "target_width": target_width` in `produced_model_artifact.metadata`.
   - **`train()` raw dataset branch (`input.dataset_ref is not None`):** Resolve manifest path via `run_context["input_local_path"]` (`allow_none=True`, Core sentinel!) -> `dataset_ref.metadata["local_path"]` (`allow_none=True`) -> `dataset_ref.artifact_ref`, load via `_load_strict_json_object(..., max_bytes=_MAX_MANIFEST_BYTES)`, validate non-empty `classes` (unique non-empty `str`s), non-empty `samples` (`list` of `dict`s), require every sample's `label` to be a non-empty `str` in `class_set`, load every image via `_read_confined_image_bytes()`, and pass `(target_height, target_width)` to `LinearClassifier` and `produced_model_artifact.metadata`.

---

### 6.5 Deterministic Seeding & Isolated Dataset Directories (`src/ai_lifecycle/cli/seed.py`)

```python
PRIMARY_CV_V1_0_0_REF = "python://ai_lifecycle_plugins.primary_cv:plugin"
PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
SECONDARY_DETECTION_V1_0_0_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"
SECONDARY_DETECTION_V1_0_1_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"
```

1. **Pre-Disk Fail-Closed Validation Helper (Shared Inside `seed.py`, Zero `.models`/`.repository` Imports):**
   - Both `seed_primary_cv()` and `seed_secondary_detection()` follow the exact `W1B-IR-02` ordering:
     1. Load plugin via `LocalPythonPluginLoader().load(ref)`, verify `isinstance(plug, DomainPlugin)` and `isinstance(plug, QualityGatePolicyProvider)`, compute `expected_hash = LocalPluginArtifactHasher().hash_reference(ref)`.
     2. Validate existing `(plugin_id, version)` registration if present (`status.value == "ACTIVE"`, `validation_status.value == "VALID"`, `artifact_ref == ref`, `artifact_hash == expected_hash`; else raise `ValueError` BEFORE any disk or DB write!).
     3. Validate existing `(policy_id, version)` policy if present via `policy_queries.require_active_policy(existing_policy.id)` (raises `QualityGatePolicyDisabledError` if disabled!), verify `existing_reg is not None`, `source_plugin_registration_id == existing_reg.id`, `conditions == policy_spec.conditions`, and `combination_rule == policy_spec.combination_rule` (else raise `ValueError` BEFORE any disk or DB write!).
     4. Only after steps 1–3 pass: register missing plugin/policy (tagging `metadata={"default": True, "plugin_version": plug.metadata.version}`), write dataset into its version-isolated directory (`store.root / "datasets" / "primary_cv_v1_0_1"` or `store.root / "datasets" / "secondary_detection_v1_0_2"` — preserving historical `datasets/primary_cv`, `datasets/secondary_detection`, and `datasets/secondary_detection_v1_0_1` files byte-for-byte!), register dataset + dataset version, and create workflow pinned to `(reg.id, policy.id)`.
2. **`src/ai_lifecycle/cli/main.py` Needs Zero Edits:** `handle_verify()` (`L201-225`) already imports `PRIMARY_CV_REF` and `SECONDARY_DETECTION_REF` from `ai_lifecycle.cli.seed`.

---

### 6.6 End-to-End Error Translation & Lifecycle Classification Matrix

| Scenario | Plugin Method & Behavior (`primary_cv_v1_0_1` & `secondary_detection_v1_0_2`) | Core Coordinator Outcome | Business vs Technical Classification |
| --- | --- | --- | --- |
| Empty dataset (`samples: []`, `classes: []`, missing/blank `label`/`class_label`, 0 total boxes) | `validate()` records blocking `violations`, returns `ValidationOutput(valid=False)` (zero exception) | `DomainValidationCoordinator`: persists `ValidationResult(valid=False)`, transitions `Workflow` -> **`VALIDATION_FAILED`** | **Negative business outcome** (`VALIDATION_FAILED`) |
| Malformed JSON manifest (bad UTF-8/JSON, non-dict root, `NaN`/`Infinity`, non-list `samples`/`classes`/`boxes`, non-dict sample/box, non-str `image_ref`, `bool` coordinates) | `validate()` catches all type/parse errors, records blocking `violations`, returns `ValidationOutput(valid=False)` (zero `TypeError`/`AttributeError`/`KeyError`) | `DomainValidationCoordinator`: persists `ValidationResult(valid=False)`, transitions `Workflow` -> **`VALIDATION_FAILED`** | **Negative business outcome** (`VALIDATION_FAILED`) |
| Path escape (`image_ref` = `/etc/passwd`, `C:\...`, `../secret.pgm`, `images/link.pgm` symlink, NTFS junction, non-regular file, `os.lstat` `PermissionError`, > 64 MiB file) | `validate()`: caught inside per-sample guard -> `ValidationOutput(valid=False, violations=(...,))`. `preprocess()`/`train()`/`evaluate()`: raises `ValueError`/`OSError` | `validate()` -> **`VALIDATION_FAILED`**. `preprocess()`/`train()`/`evaluate()` -> run `FAILED`, `Workflow` -> **`FAILED`** (`EXECUTION_FAILED`) | Clean boundary: dataset validation rejects bad data; post-validation tamper fails technically |
| Hostile image payload (5,000+ PGM comments, PGM pixel `> maxval`, `0x0` PNG, PNG zip bomb, bad CRC, missing `IEND`/`IDAT`, corrupt `zlib`) | `validate()`: caught -> `ValidationOutput(valid=False, violations=(...,))` (zero `RecursionError`/`ZeroDivisionError`/OOM/`zlib.error`). `preprocess()`/`train()`/`evaluate()`: raises `ValueError` | `validate()` -> **`VALIDATION_FAILED`**. `preprocess()`/`train()`/`evaluate()` -> **`FAILED`** (`EXECUTION_FAILED`) | Stack/memory-safe; zero uncaught runtime crashes |
| Malformed eval JSON (invalid JSON/UTF-8, list/null root, `NaN`/`Inf`, empty `samples`, out-of-vocabulary GT label, bad thresholds, missing/mismatched `target_height`/`target_width`, unknown prepared `image_format`) in `primary_cv_v1_0_1` or `secondary_detection_v1_0_2` `evaluate()` | Raises `ValueError` (zero `UnboundLocalError`/`AttributeError`, zero silent `0.0` -> `GATE_FAILED`) | `ModelEvaluationCoordinator`: `EvaluationRunStatus.FAILED`, `WorkflowState.FAILED` (`EVALUATION_EXECUTION_FAILED`), zero `EvaluationResult` | **Technical failure** (`FAILED`) |
| Symlink/junction/oversized model weights or `.part`/destination target during `preprocess()`/`train()`/`evaluate()` | `_read_bounded_regular_file()` / `_load_detector_weights()` / `_write_atomic_bytes()` raises `ValueError`/`OSError` (and removes batch-owned `.part` on failure) | Core preprocessing/training/evaluation coordinator transitions run & `Workflow` -> **`FAILED`** (`EXECUTION_FAILED`) | **Technical failure** (`FAILED`) |
| Corrupt/truncated/trailing-byte/NaN-Inf/empty-class `LinearClassifier` or `BBoxDetector` weights | `from_bytes()` / `load()` raises `ValueError` (atomic; zero partial mutation) | `ModelEvaluationCoordinator`: `EvaluationRunStatus.FAILED`, `WorkflowState.FAILED` (`EVALUATION_EXECUTION_FAILED`), zero `EvaluationResult` | **Technical failure** (`FAILED`) |
| Explicit blank or wrong-type `model_local_path` (or `weights_path` when `model_local_path` absent) | Raises `ValueError` **before** any model file read (zero fallback to lower-priority path) | `ModelEvaluationCoordinator`: `EvaluationRunStatus.FAILED`, `WorkflowState.FAILED` (`EVALUATION_EXECUTION_FAILED`) | **Technical failure** (`FAILED`) |
| Valid hardened dataset + low model performance below gate thresholds (`0.80` / `0.65` & `0.75`) | Returns real `EvaluationOutput(metrics=...)` | `EvaluationRunStatus.SUCCEEDED`, `EvaluationResult` persisted, `QualityGateDecision.FAIL` -> `WorkflowState.GATE_FAILED` | **Negative business outcome** (`GATE_FAILED`) preserved |
| Existing `1.0.1` / `1.0.2` registration or policy `DISABLED` / hash-drifted / conditions-drifted during `seed-demo` | `seed_primary_cv()` / `seed_secondary_detection()` raises `ValueError` or `QualityGatePolicyDisabledError` **before** writing any dataset files or DB rows | CLI exits `1` with JSON error; zero disk writes, zero new datasets/workflows, historical `1.0.0`/`1.0.1` untouched | **Fail-closed operational guard** |

---

## 7. Milestones

- [x] **`M1` — Baseline Audit, Initial ExecPlan & Design Reviews (`r01`–`r02`):** Inspected all `15` baseline plugin source files, `seed.py`, `main.py`, `artifact_integrity.py`, workflow coordinators, AST boundary tests, contract tests, unit tests, E2E suites, `README.md`, and `docs/demo-guide.md`; empirically verified flush-free bounded `zlib.decompressobj()` loop on Python 3.12 (`ALL_ZLIB_TESTS_PASSED=True`); closed all `5` `r01` findings (`W2B-DR-01`–`W2B-DR-05`) in `r02` and addressed `W2B-DR-06` prior to `r03`.
- [x] **`M2` — Clean Zero-Note Design Sign-Off (`r03` `PASS`), Maintainer Decisions (`W2B-D1`–`W2B-D5`) & Code Freeze Exception:** Completed adversarial read-only design sign-off `r03` (**`PASS`**, `0` blocking, `0` non-blocking, `W2B-DR-06` `CLOSED`), obtained Maintainer acceptance of `W2B-D1` (Option A) and `W2B-D2`–`W2B-D5`, and received bounded Maintainer Code Freeze Exception grant for `M3`–`M6`.
- [x] **`M3` — Implement `primary_cv_v1_0_1` (`1.0.1`) & Unit Tests:** Created self-contained `5`-file `src/ai_lifecycle_plugins/primary_cv_v1_0_1/` (`PLG-02` + `PLG-04`), appended `TestPrimaryCVPluginV101` to `tests/unit/test_primary_cv_plugin.py` (covering `Path.is_symlink`/`is_junction`/`is_dir` forbidden guards, `os.lstat` fault injection, atomic write `.part` collision/cleanup & `fstat` race, PGM `maxval < 255` & 5,000 comments, flush-free PNG zip bomb & chunk order, `evaluate()` JSON/OOV-label/dimension hardening, `LinearClassifier` strict schema/NaN/trailing-byte rejection, `1.0.0` immutability, `5/5` tamper sensitivity, and AST zero-cross-import check).
- [x] **`M4` — Implement `secondary_detection_v1_0_2` (`1.0.2`) & Unit Tests:** Created self-contained `5`-file `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/` (`PLG-02` + `PLG-03` + `PLG-05` + `PLG-06`), appended `TestSecondaryDetectionPluginV102` to `tests/unit/test_secondary_detection_plugin.py` (covering `Path.is_symlink`/`is_junction`/`is_dir` forbidden guards, `os.lstat` fault injection matrix, atomic write `.part` collision/cleanup & `<dir>/weights.bin` symlink check, 5,000 PGM comments & `maxval < 255`, `0x0` PNG & flush-free PNG zip bomb/post-`eof`/`unused_data`, hardened `BBoxDetector.load()`/`fit()` with atomic rollback, integral-image numerical equivalence `<= 1e-12` & `256x256` `< 1.0 s`, extensionless target path, per-class NMS, `strict=True`, dead-code & `_resolve_local_path` absence, `1.0.0`/`1.0.1` immutability, `5/5` tamper sensitivity, and AST zero-cross-import check).
- [x] **`M5` — Update Seeding, Contract Tests, Coordinator/Coexistence Tests & Minimal Doc Sync (`W2B-D1` Option A):** Updated `src/ai_lifecycle/cli/seed.py`, `tests/contract/test_real_domain_plugins_contract.py`, `tests/unit/test_seed_secondary_detection.py`, `tests/unit/test_cli.py`; created `tests/unit/test_seed_primary_cv.py` and `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py`; applied accepted `W2B-D1` Option A minimal doc sync in `README.md` & `docs/demo-guide.md` preserving exact `5` `Wait-DemoResource` occurrences.
- [x] **`M6` — Offline Verification, ExecPlan Promotion & Stop at `READY_FOR_REVIEW`:** Executed full offline verification route (Ruff lint & format, strict `mypy` across `225` source files, `alembic heads`, `58` architecture/contract tests, `292` targeted W2-B unit tests, `1,128` P0 product unit tests across `35` files, `15`-file & `3`-hash immutability proofs, AST scan, `GOV-WS-001` & `git diff --check`, `graphify update .`, and `scripts/check_agent_state.py --json`), promoted this ExecPlan with exact results and SHA-256 manifest, and stopped at **`READY_FOR_REVIEW`** (`SECURITY HOLD = ACTIVE`).

---

## 8. Acceptance Criteria / Definition of Done

### 8.1 Offline Acceptance Criteria (Mandatory Before Post-Implementation Review)

| ID | Criterion & Observable Proof |
| --- | --- |
| **`AC-W2B-01`** | **Immutable Legacy Preservation (`15` files & `3` aggregate hashes):** All 5 files of `primary_cv/` (`sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b`), all 5 files of `secondary_detection/` (`sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1`), and all 5 files of `secondary_detection_v1_0_1/` (`sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7`) match §2.1 baseline sizes and SHA-256 digests 100% byte-for-byte. Zero Core modules, zero W2-A files, and zero pre-existing dirty tracked files are modified. |
| **`AC-W2B-02`** | **100% Self-Contained Hash Coverage & AST Isolation:** Both `primary_cv_v1_0_1/` (`5` `.py` files) and `secondary_detection_v1_0_2/` (`5` `.py` files) contain zero imports from any sibling `ai_lifecycle_plugins.*` package, pass `tests/architecture/test_p0_full_boundaries.py` & `test_import_boundaries.py`, produce distinct canonical `sha256:<64-hex>` hashes via `LocalPluginArtifactHasher`, and change their `compute_path_sha256()` digest when any 1 of the 5 `.py` files is tampered. |
| **`AC-W2B-03`** | **CRITICAL `PLG-02` Empty Datasets & Safe Malformed Manifest Validation:** Both `primary_cv_v1_0_1.validate()` and `secondary_detection_v1_0_2.validate()` return `ValidationOutput(valid=False, violations=(...,))` (with zero uncaught exceptions!) for: `samples: []`, `classes: []`, missing/blank/non-string `label` or `class_label` (including when `classes` is empty), zero total boxes in detection, invalid JSON/UTF-8, non-object roots (`[]`, `42`, `null`, `"x"`), `NaN`/`Infinity` JSON constants, non-list `samples`/`classes`/`boxes`, non-dict sample/box elements, duplicate/non-string/blank `classes`, non-string `image_ref`, and `bool` box coordinates. Offline `DomainValidationCoordinator` tests confirm these produce `ValidationResult(valid=False)` + `WorkflowState.VALIDATION_FAILED` (NEVER `WorkflowState.FAILED`). |
| **`AC-W2B-04`** | **CRITICAL `PLG-02` Direct `os.lstat()` Confinement, Bounded Regular-File Reads & Hardened Atomic Writes (`W2B-DR-02`):** Across **all 4 methods** (`validate`, `preprocess`, `train`, `evaluate`) of both new plugins: (a) manifest `image_ref` rejects absolute paths (`/etc/passwd`, `C:\Windows\win.ini`, `C:rel.pgm`), UNC/backslash paths, URI schemes, `..`/`.`/empty segments, NUL/control chars, symlinked/junctioned `manifest_dir`, intermediate dir symlinks/NTFS junctions, leaf symlinks/NTFS junctions, non-regular files, and injected `os.lstat` `PermissionError` (`valid=False` in `validate()`; `ValueError`/`OSError` in `preprocess`/`train`/`evaluate`). (b) Manifest, prepared-bundle, AND model-weights reads all route through `_read_bounded_regular_file()` (direct `os.lstat()` non-link + `S_ISREG` + pre-open size cap + `O_NOFOLLOW` + `fstat`/post-`lstat` check), and `_load_detector_weights()` dispatches directories via direct `os.lstat()` `S_ISDIR` (zero `Path.is_dir()`/`is_symlink()`/`is_junction()` calls). (c) `_write_atomic_bytes()` / `detector.save()` reject symlink/junction/directory final targets (including `<dir>/weights.bin`), open `.part` with `O_CREAT \| O_EXCL \| O_NOFOLLOW`, and unlink owned `.part` on error without touching unowned files. Unit tests guard `Path.is_symlink` and `Path.is_junction` with `AssertionError`. |
| **`AC-W2B-05`** | **MAJOR `PLG-03` Decoder & `BBoxDetector` Hardening (`secondary_detection_v1_0_2`, `W2B-DR-01`/`02`/`03`/`05`):** (a) PGM with `5,000` consecutive `# comment\n` lines parses cleanly without `RecursionError`; exact raster length enforced (truncated & trailing-byte rasters rejected); PGM `maxval < 255` scales pixels accurately (`0 -> 0`, `maxval -> 255`) and rejects pixels `> maxval`; non-whitespace separator after `maxval` raises `ValueError`. (b) `0x0`, `0x10`, `10x0` PNGs raise `ValueError` (zero `ZeroDivisionError`); duplicate `IHDR`, non-empty `IEND`, `IDAT` after `IEND`, trailing bytes after `IEND`, bad `compression`/`filter_method`/missing `IDAT`/missing `IEND`/corrupt `zlib`/`struct.error` all raise `ValueError`. (c) Flush-free streaming `zlib.decompressobj().decompress(buf, remaining)` rejects huge-`IHDR` (`50000x50000`), small-`IHDR` (`8x8` + 10 MiB/100 MiB compressed-zeros `IDAT`, single- and multi-chunk), truncated zlib streams, and post-`eof` `IDAT`/`unused_data` instantaneously without OOM or `TypeError`. (d) `BBoxDetector.load()` reads via `_read_bounded_regular_file()`, preserves `W1B-IR-01` zero-sample empty template compatibility while rejecting truncation, trailing bytes, non-finite values, `image_width`/`image_height > _MAX_IMAGE_DIMENSION` (or `0` with `sample_count > 0`), `mean_intensity` outside `[0.0, 1.0]`, `mean_contrast` outside `[-1.0, 1.0]`, negative/zero `mean_width`/`mean_height`/`aspect_ratio`, out-of-range thresholds, blank/duplicate `class_label`s, and `sample_count == 0` with non-empty template, preserving prior weights atomically on failure; `fit()` rejects empty images or 0 GT boxes. |
| **`AC-W2B-06`** | **MAJOR `PLG-03` Integral-Image Performance + `PLG-05`/`06` + Non-`validate()` Hardening (`secondary_detection_v1_0_2`, `W2B-DR-03`):** (a) `BBoxDetector.predict()` uses exact-integer summed-area table (`O(W*H)` build + `O(1)` window mean), matching `1.0.1` window scores within `<= 1e-12` on both grayscale and RGB images and completing a `256x256` detection pass with `16x16` windows in `< 1.0 s`. (b) `train()` writes directly to an extensionless non-existent file path (`.../model`) as a regular file, supports existing dir -> `<dir>/weights.bin` (with `os.lstat` check on `weights.bin`), and rejects symlink/junction targets. (c) `nms()` preserves overlapping boxes of distinct classes while suppressing overlapping boxes of the same class (identical metrics to `1.0.1` on single-class datasets). (d) `compute_detection_metrics()` raises `ValueError` on `len(all_predictions) != len(all_ground_truth)` (`strict=True`), and `_build_template` does not exist in `secondary_detection_v1_0_2/`. (e) `evaluate()` rejects empty/non-list `samples` (`ValueError`, NEVER `0.0` -> `GATE_FAILED`), rejects out-of-range/bool `iou_threshold`/`nms_threshold`, rejects prepared-bundle vs weights dimension mismatches, rejects unknown `image_format` in `_decode_prepared_image()`; `preprocess()`/`train()` reject `bool`/non-positive dims, empty `samples`, malformed/out-of-bounds boxes, and `training_config`-vs-prepared-bundle dim conflicts; all 4 methods share unified `_decode_image_bytes()` (`P5` or PNG magic only). |
| **`AC-W2B-07`** | **MAJOR `PLG-04` `primary_cv_v1_0_1` Hardening (`W2B-DR-01`/`02`/`03`/`05`):** (a) `evaluate()` reads model via `_read_bounded_regular_file()`, raises `ValueError` (NEVER `UnboundLocalError`/`AttributeError`) on malformed JSON, non-UTF-8 bytes, non-dict JSON roots, `NaN`/`Infinity`, empty/non-list `samples`, non-str/blank GT `label`, or out-of-vocabulary GT `label not in clf.classes`; `ModelEvaluationCoordinator` maps these to `EvaluationRunStatus.FAILED` + `WorkflowState.FAILED` (`EVALUATION_EXECUTION_FAILED`). (b) `read_pgm()` enforces exact raster length, scales `maxval < 255` pixels accurately (`maxval=15, p=15 -> 255`; `maxval=15, p=8 -> 136`), and rejects `p > maxval`; `read_png()` uses flush-free bounded streaming `zlib` decompression + strict chunk guards blocking zip bombs and truncated/post-`eof`/trailing streams. (c) `LinearClassifier` persists and strictly validates `schema`, `target_height`, `target_width`, rejects empty/duplicate/blank classes, rejects NaN/Inf in `fit`/`predict`/`to_bytes`/`from_bytes`, rejects trailing bytes in `from_bytes`; `train()` rejects `training_config`-vs-prepared-bundle dimension conflicts and honors Core's `input_local_path=None` sentinel on raw datasets; `evaluate()` on raw manifests defaults to `(clf.target_height, clf.target_width)` while rejecting mismatched prepared-bundle or explicit config dimensions. |
| **`AC-W2B-08`** | **Deterministic Multi-Version Coexistence & Seeding:** `verify_capability_snapshot()` simultaneously resolves and verifies `primary-cv-classifier` (`1.0.0` + `1.0.1`) and `secondary-bbox-detector` (`1.0.0` + `1.0.1` + `1.0.2`). Both `seed_primary_cv()` and `seed_secondary_detection()` pass across all DB states (fresh, existing `ACTIVE` legacy, existing `DISABLED` legacy, idempotent re-run, disabled target policy fail-closed, drifted target registration/policy fail-closed), write zero disk files or DB rows on rejection, and isolate `datasets/primary_cv_v1_0_1` and `datasets/secondary_detection_v1_0_2` leaving legacy dataset bytes intact. `test_cli.py` confirms `handle_verify` loads both active defaults. |
| **`AC-W2B-09`** | **Minimal Doc Sync (Accepted `W2B-D1` Option A):** `README.md` (`L303, L366-380, L475-480`) and `docs/demo-guide.md` (`L18-19, L65, L182-183, L206, L674`) accurately reflect `primary_cv_v1_0_1` (`1.0.1`, `datasets\primary_cv_v1_0_1\manifest.json`) and `secondary_detection_v1_0_2` (`1.0.2`) as active `seed-demo`/`verify` defaults, preserve explicit immutable historical release notes for `1.0.0`/`1.0.1`, and retain all ADR 0008/0009 safeguards (exact `5` `Wait-DemoResource` occurrences, `0` broken links). |
| **`AC-W2B-10`** | **Static, Architecture, Contract, Unit & Governance Hygiene:** `ruff check`, `ruff format --check`, strict `uv run --no-sync python -B -m mypy` over both new plugin packages, `seed.py`, and all new/modified W2-B tests (plus `src migrations tests` when clean), `alembic heads` (`d83e5a17c402`), `tests/architecture` + `tests/contract` (`-W error`), targeted W2-B unit tests, full P0 product unit suite (`-W error`), `git diff --check` on W2-B files, and `python -B scripts/check_agent_state.py --json` (`PASS`, `0` errors) all succeed; `.git/index` remains clean (`0` staged). |

### 8.2 PostgreSQL-Dependent Verification Criteria (Deferred Until Explicit DB Target Grant)

| ID | Suite / Check | What It Verifies Beyond Offline Unit Tests |
| --- | --- | --- |
| **`PG-W2B-01`** | `tests/e2e/test_api_and_cli_e2e.py` | Live PostgreSQL `cli seed-demo --domain primary-cv` -> `run-workflow` -> `list-reviews` -> `submit-review` -> `provenance` -> `verify` exercising `primary_cv_v1_0_1` (`1.0.1`) end-to-end alongside API E2E using preserved `primary_cv` (`1.0.0`). |
| **`PG-W2B-02`** | `tests/e2e/test_p0_lifecycle_scenarios.py` | Live PostgreSQL confirmation that all historical `1.0.0` lifecycle scenarios (primary CV + secondary detection) continue passing unchanged alongside newly registered `1.0.1` / `1.0.2` releases. |
| **`PG-W2B-03`** | `tests/integration/*` + `alembic current`/`check` | Real PostgreSQL persistence of `PluginRegistration` & `QualityGatePolicy` unique constraints across coexisting `1.0.0`/`1.0.1`/`1.0.2` versions and schema parity against `d83e5a17c402`. |

---

## 9. Test Strategy

### 9.1 Offline Verification Route & Required Regression Test Matrix (Mandatory Before Post-Implementation Review)

Run with `$env:PYTHONDONTWRITEBYTECODE='1'`, `DATABASE_URL` unset, `python -B`, and `pytest -p no:cacheprovider -W error`:

1. `uv run --no-sync python -B -m ruff check --no-cache src tests migrations scripts`
2. `uv run --no-sync python -B -m ruff format --check --no-cache src tests migrations scripts`
3. `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2b_mypy" src/ai_lifecycle_plugins/primary_cv_v1_0_1 src/ai_lifecycle_plugins/secondary_detection_v1_0_2 src/ai_lifecycle/cli/seed.py tests/unit/test_primary_cv_plugin.py tests/unit/test_secondary_detection_plugin.py tests/unit/test_seed_primary_cv.py tests/unit/test_seed_secondary_detection.py tests/unit/test_w2b_plugin_coexistence_and_coordinators.py tests/unit/test_cli.py tests/contract/test_real_domain_plugins_contract.py` *(Note: use `python -B -m mypy` with external `--cache-dir`, not `.venv\Scripts\mypy.exe`, because Windows Smart App Control blocks `.exe` shims while permitting `python -B -m mypy` and avoiding `.mypy_cache` repo pollution — `W2B-DR-04`.)*
4. `uv run --no-sync python -B -m alembic heads` (single head `d83e5a17c402 (head)`)
5. `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture tests/contract -q`
6. `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/unit/test_primary_cv_plugin.py tests/unit/test_secondary_detection_plugin.py tests/unit/test_seed_primary_cv.py tests/unit/test_seed_secondary_detection.py tests/unit/test_w2b_plugin_coexistence_and_coordinators.py tests/unit/test_cli.py -q`
   - **Mandatory W2-B Test Matrix Coverage:**
     - **`PLG-02` Empty & Malformed Manifests (both `primary_cv_v1_0_1` & `secondary_detection_v1_0_2`):** `samples: []`, `classes: []`, missing/blank/non-str `label` & `class_label` (both with `classes: ["target"]` and `classes: []`), 0 total boxes vs valid background image alongside annotated image, invalid JSON/UTF-8, `[]`/`42`/`null`/`"str"` roots, `NaN`/`Infinity`, non-list `samples`/`classes`/`boxes`, non-dict sample/box, duplicate/blank/int `classes`, int/list/bool `image_ref`, `bool` box coordinates (`True`/`False`).
     - **`PLG-02` Confinement, Bounded Regular-File Reads & Hardened Atomic Writes (`W2B-DR-02`, both plugins, across ALL 4 methods):** absolute POSIX & Windows paths, drive-relative `C:a.pgm`, `../` traversal, backslash `..\a.pgm`, `file://`/`local://` URI schemes, NUL/control chars, monkeypatched `os.lstat` returning `S_IFLNK`, `IO_REPARSE_TAG_SYMLINK`, `IO_REPARSE_TAG_MOUNT_POINT`, and `PermissionError` on `manifest_dir`, intermediate dir, leaf file, manifest file, prepared bundle, model weights file (including `<dir>/weights.bin`), and output write target / `.part` file, non-regular file (directory/FIFO), oversized files, concurrent `os.fstat` identity mismatch, `.part` cleanup on write/replace failure while preserving pre-existing unowned `.part` sentinel, AND `monkeypatch.setattr(Path, "is_symlink", _forbid)` + `monkeypatch.setattr(Path, "is_junction", _forbid)` asserting **zero calls**.
     - **`PLG-03` Secondary Detection `1.0.2` (`W2B-DR-01`/`03`/`05`):** `5,000` consecutive PGM `# comment\n` lines; PGM exact raster length (truncated & trailing-byte rejection), `maxval=15` pixel scaling (`0 -> 0`, `15 -> 255`, `8 -> 136`), `p > maxval` & non-whitespace separator rejection; PNG `0x0`/`0x8`/`8x0` `ValueError` (no `ZeroDivisionError`); duplicate `IHDR`, non-empty `IEND`, `IDAT` after `IEND`, trailing bytes after `IEND`, bad `compression`/`filter_method`/missing `IDAT`/missing `IEND`/corrupt `zlib`/`struct.error` -> `ValueError`; flush-free PNG zip-bomb tests (huge `50000x50000` IHDR, `8x8` IHDR with 10 MiB/100 MiB compressed-zeros single-chunk & split-chunk `IDAT`, truncated zlib stream, post-`eof` `IDAT`, `unused_data`, verifying `< 50 ms` rejection); hardened `BBoxDetector.load()` (truncation, trailing byte, non-finite, `image_width`/`image_height > _MAX_IMAGE_DIMENSION` or `0` with `sample_count > 0`, `mean_intensity`/`mean_contrast` out-of-range, negative/zero `mean_width`/`mean_height`/`aspect_ratio`, out-of-range thresholds, blank/duplicate `class_label`, `sample_count == 0` with non-empty template, `sample_count > 0` with empty template, preserving `sample_count == 0` with empty template & atomic rollback of prior weights on error); `fit()` empty-input/zero-box rejection; integral-image numerical equivalence vs `1.0.1` (`abs(diff) <= 1e-12` on grayscale & RGB) + `256x256` performance test (`< 1.0 s`); `PLG-05` extensionless file target (`tmp_path / "model_file"` written as regular file) & existing dir target (`<dir>/weights.bin` with `os.lstat` guard) & symlink target rejection; `PLG-05` per-class NMS (overlapping `"car"` + `"person"` both kept; overlapping `"car"` + `"car"` suppressed; single-class parity with `1.0.1`); `PLG-06` `compute_detection_metrics` length mismatch raises `ValueError` (`strict=True`) and `not hasattr(detector_mod, "_build_template")`; `W2B-DR-03` empty-`samples` `evaluate()` raises `ValueError` (never `0.0` -> `GATE_FAILED`), bad `iou_threshold`/`nms_threshold`, prepared-vs-weights & prepared-vs-`training_config` dim conflicts, unknown prepared `image_format`, `bool`/non-positive `preprocess()`/`train()` dims, unified `_decode_image_bytes()` (`P5`/PNG only), and explicit non-`image_ref` path precedence (Core `None` sentinels honored, no `ARTIFACT_ROOT` escape).
     - **`PLG-04` Primary CV `1.0.1` (`W2B-DR-01`/`02`/`03`/`05`):** `evaluate()` bounded model load + malformed JSON / non-UTF-8 / list root / `null` root / `NaN` JSON / empty `samples` / non-str GT `label` / out-of-vocabulary GT `label not in clf.classes` -> `ValueError` (never `UnboundLocalError`/`AttributeError`); `evaluate()` strict `model_local_path` key-presence precedence vs Core `evaluation_data_local_path=None` sentinel; `train()` `training_config`-vs-prepared-bundle dim conflict rejection + raw `input_local_path=None` sentinel + strict `classes`/`samples`/`label` validation in `preprocess()`/`train()`; `read_pgm()` exact raster length + `maxval=15`/`maxval=100` scaling + `p > maxval` rejection + `5,000` comment lines; `read_png()` flush-free zip-bomb & strict chunk-order rejection; `LinearClassifier` empty/duplicate/blank classes rejected, `n_features <= 0` rejected, `target_height`/`target_width` <= 0 rejected, NaN/Inf in `fit`/`predict`/`to_bytes`/`from_bytes` rejected, trailing bytes in `from_bytes` rejected, missing `target_height`/`target_width` in `from_bytes` rejected, train at `8x8` -> raw evaluate with `evaluation_config={}` automatically uses `8x8` (and mismatched `evaluation_config={"target_height": 16}` or mismatched prepared bundle raises `ValueError`).
     - **Coexistence, Seed & Coordinators:** `test_seed_primary_cv.py` + `test_seed_secondary_detection.py` (all 6 DB states, zero disk writes on rejection, preservation of `datasets/primary_cv`, `datasets/secondary_detection`, `datasets/secondary_detection_v1_0_1`); `test_w2b_plugin_coexistence_and_coordinators.py` (simultaneous 5-version `verify_capability_snapshot()` verification, `DomainValidationCoordinator` -> `VALIDATION_FAILED` on `PLG-02` inputs, `ModelEvaluationCoordinator` -> `FAILED` on `PLG-03`/`04` corrupt inputs).
     - **Immutability, Tamper Sensitivity & AST Self-Containment:** Exact SHA-256 verification of all 15 legacy plugin files & 3 legacy plugin aggregate hashes; 5/5 file tamper sensitivity and AST zero-cross-import verification for BOTH `primary_cv_v1_0_1` and `secondary_detection_v1_0_2`.
7. Full P0 product unit suite offline (`-p no:cacheprovider -W error`).
8. `git diff --check` on all edited W2-B files + direct `GOV-WS-001` UTF-8/LF/no-trailing-whitespace check on all new & edited files.
9. `python -B scripts/check_agent_state.py --json` (`PASS`, `0` errors) + preservation SHA-256 check across all 15 legacy plugin files, Core modules, W2-A files, `docs/current.md`, and the `14` pre-existing dirty tracked files.

### 9.2 Live PostgreSQL Verification (Explicitly `SKIPPED` Offline)
- `tests/integration/*`, `tests/e2e/*`, and `alembic current`/`check` MUST remain `SKIPPED` during offline verification unless the Maintainer separately authorizes an exact PostgreSQL test target per `.agent/PLANS.md`.
- Host limitations documented upfront: (1) Windows PowerShell execution policy blocks direct launch of `scripts/verify.ps1`, so individual `uv run --no-sync python -B -m ...` commands supply offline evidence; (2) Windows Smart App Control blocks `.venv\Scripts\mypy.exe` (and similar `.exe` shims), so strict typing MUST be invoked via `uv run --no-sync python -B -m mypy ...`.

---

## 10. Migration and Recovery

- **Not applicable (zero schema or migration changes):** `W2-B` adds zero Alembic revisions, modifies zero SQLAlchemy models or constraints, and leaves `alembic heads` at `d83e5a17c402`.
- **Historical Data & Workflow Preservation:** Existing `plugin_registrations`, `quality_gate_policies`, `workflows`, `training_runs`, `model_versions`, and `evaluation_results` pinned to `primary-cv-classifier:1.0.0`, `secondary-bbox-detector:1.0.0`, or `secondary-bbox-detector:1.0.1` remain 100% readable, verifiable, and executable with identical `artifact_hash` values and untouched legacy dataset directories (`datasets/primary_cv`, `datasets/secondary_detection`, `datasets/secondary_detection_v1_0_1`).
- **Recovery / Rollback:** Purely code-level revert of new sibling packages and `seed.py` constants; zero database downgrade required.

---

## 11. Risks and Open Questions

1. **Active `seed-demo`/`verify` Default Bump & `docs/demo-guide.md:674` Coupling (`W2B-D1` — `ACCEPTED BY MAINTAINER` Option A, `2026-11-26`):** Isolating `1.0.1` primary CV demo data into `datasets/primary_cv_v1_0_1` (preventing clobbering of historical `1.0.0` `datasets/primary_cv` files, matching `W1B-IR-02`) paired with minimal surgical sync in `README.md` (`L303`, `L366-380`, `L475-480`) and `docs/demo-guide.md` (`L18-19`, `L65`, `L182-183`, `L206`, `L674` -> `datasets\primary_cv_v1_0_1\manifest.json`) keeps Walkthrough 3 executable and docs aligned with active `seed-demo`/`verify` defaults.
2. **Windows Python 3.12 Platform Confinement Limit (`W2B-D4`, aligned with accepted `W2A-D5`):** On Windows Python 3.12, `getattr(os, "O_NOFOLLOW", 0) == 0`, so leaf open cannot use kernel `O_NOFOLLOW`. Direct `os.lstat()` symlink/NTFS-junction classification + `resolve(strict=True).is_relative_to(resolved_root)` + `os.lstat()`/`os.fstat()` identity checks close application-level escapes and eliminate `Path.is_junction()` error swallowing, while explicitly preserving the `W2A-D5` platform trust assumption and P0 in-process plugin caveat.
3. **Windows Unprivileged Symlink Creation in Unit Tests:** Unprivileged Windows hosts may raise `OSError` (WinError 1314) on `os.symlink()`. Deterministic `os.lstat` monkeypatch tests (`S_IFLNK`, `IO_REPARSE_TAG_SYMLINK`, `IO_REPARSE_TAG_MOUNT_POINT`, `PermissionError`) + `Path.is_symlink`/`Path.is_junction` forbidden guards provide 100% deterministic coverage on every Windows host without skips.
4. **Windows Smart App Control `.exe` Shim Restriction:** On this host, Windows Smart App Control blocks `.venv\Scripts\mypy.exe`, whereas `uv run --no-sync python -B -m mypy ...` executes normally. All new W2-B plugin files were authored to full `[tool.mypy] strict = true` compliance and verified across `225` source files via `python -B -m mypy` (never bypassing AppControl).
5. **Cross-Wave Coordination & Sequencing with W2-E (`CLI-03` & `QA-04`, `W2B-DR-06`):** `W2-B` scopes `cli/seed.py` strictly to advancing active plugin refs + pre-disk fail-closed validation & isolated dataset dirs (matching `W1B-IR-02`), leaving broader CLI idempotency/atomicity (`CLI-01`–`CLI-06`) and `test_p0_full_boundaries.py` / `pyproject.toml` tightening (`QA-04`, `QA-10`) cleanly to `W2-E`. Because four files (`src/ai_lifecycle/cli/seed.py`, `tests/unit/test_cli.py`, `tests/unit/test_seed_secondary_detection.py`, and `tests/unit/test_primary_cv_plugin.py`) are sequentially modified by both W2-B and W2-E (matching W2-E `§3` / `W2E-DR-02`), W2-B and W2-E MUST execute sequentially (never concurrently on overlapping files) with W2-B landing first so W2-E layers CLI/QA hardening cleanly on top of the finalized `1.0.1` / `1.0.2` defaults.

---

## 12. Decision Log

| ID | Status | Decision & Rationale |
| --- | :---: | --- |
| **`W2B-D1`** | **`ACCEPTED BY MAINTAINER` (Option A; `2026-11-26`)** | **Minimal Doc Sync (`README.md` & `docs/demo-guide.md`) Paired with `seed.py` Default Advance (W1-B `Q1` Precedent):** Accepted Option A — advanced `PRIMARY_CV_REF` -> `1.0.1` (`datasets/primary_cv_v1_0_1`) and `SECONDARY_DETECTION_REF` -> `1.0.2` (`datasets/secondary_detection_v1_0_2`) in `src/ai_lifecycle/cli/seed.py` AND performed minimal surgical sync in `README.md` (`L303`, `L366-380`, `L475-480`) and `docs/demo-guide.md` (`L18-19`, `L65`, `L182-183`, `L206`, `L674`) so Walkthrough 3's `$manifestPath` stays executable and docs match `seed-demo`/`verify` defaults while preserving all ADR 0008/0009 safeguards (`5` `Wait-DemoResource` occurrences). |
| **`W2B-D2`** | **`ACCEPTED BY MAINTAINER` (`r03` `PASS`; Implemented `2026-11-26`)** | **Strict `primary_cv_v1_0_1` `LinearClassifier` Wire Schema (`primary-cv-linear-v1`) & Dimension Enforcement:** Require `schema == "primary-cv-linear-v1"`, `target_height`, and `target_width` in `LinearClassifier.from_bytes()`, reject trailing bytes and non-finite weights/biases/centroids, propagate prepared-bundle dimensions into `train()`, default raw-manifest `evaluate()` resize dimensions to `(clf.target_height, clf.target_width)`, and reject dimension mismatches. Historical `1.0.0` models continue executing under immutable `primary_cv` `1.0.0`. |
| **`W2B-D3`** | **`ACCEPTED BY MAINTAINER` (`r03` `PASS`; Implemented `2026-11-26`)** | **`secondary_detection_v1_0_2` Empty-Annotation Rule & Per-Class NMS:** Reject manifests with `samples: []`, `classes: []`, missing/blank/non-string `class_label`, or `total_valid_boxes == 0` across all samples as blocking `violations` (`valid=False`), while permitting individual background images (`boxes: []`) when other samples carry valid annotations. Switch `nms()` from class-agnostic to per-class NMS (preserving identical single-class metrics while eliminating multi-class cross-suppression). |
| **`W2B-D4`** | **`ACCEPTED BY MAINTAINER` (`r03` `PASS`; Implemented `2026-11-26`)** | **Direct `os.lstat()` Dataset Confinement & Honest Platform Boundary (`W2A-D5`-Aligned):** Enforce dataset `image_ref` confinement across `validate`, `preprocess`, `train`, and `evaluate` via direct `os.lstat()` symlink/NTFS-junction checks (zero `Path.is_symlink()`/`Path.is_junction()`/`Path.is_dir()` calls), `resolve(strict=True).is_relative_to(resolved_root)`, POSIX `os.O_NOFOLLOW`, `os.lstat()`/`os.fstat()` identity checks, and `64 MiB` bounded reads; explicitly document Windows Python 3.12 (`O_NOFOLLOW == 0`) and P0 in-process plugin caveats without overclaiming kernel-atomic isolation. |
| **`W2B-D5`** | **`ACCEPTED BY MAINTAINER` (`r03` `PASS`; Implemented `2026-11-26`)** | **Zero File Overlap with Committed `W2-A` Subjects:** Placed W2-B coordinator integration (`DomainValidationCoordinator` + `ModelEvaluationCoordinator`) and 5-version `verify_capability_snapshot()` coexistence tests in the dedicated module `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` rather than modifying `tests/unit/test_model_evaluation_coordinator.py`, keeping `W2-A` and `W2-B` cleanly orthogonal. |

---

## 13. Progress Log & Surprises / Discoveries

### Progress
- `2026-11-26` — Completed read-only inspection of all `15` baseline plugin source files (`primary_cv`, `secondary_detection`, `secondary_detection_v1_0_1`), `cli/seed.py`, `cli/main.py`, `plugin_management/artifact_integrity.py`, `workflow/{validation,preprocessing,training,evaluation}.py`, `tests/architecture/test_p0_full_boundaries.py`, `tests/contract/test_real_domain_plugins_contract.py`, plugin/seed/CLI/coordinator unit suites, E2E suites, `README.md`, and `docs/demo-guide.md`. Authored initial ExecPlan draft (`r01`: `FAIL` — `W2B-DR-01`..`W2B-DR-05`), empirically verified the flush-free streaming `zlib.decompressobj()` loop on Python 3.12 (`ALL_ZLIB_TESTS_PASSED=True`), closed all `5` `r01` findings in `r02` (`PASS WITH NON-BLOCKING NOTES` — `W2B-DR-06`), addressed `W2B-DR-06` and achieved independent read-only design sign-off `r03` **`PASS`** (`0` blocking, `0` non-blocking).
- `2026-11-26` — Following local recording of `W2-A` (`8bc5c2c`, [ADR 0011](../adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md)) and `W2-C` (`2c70795`, [ADR 0012](../adr/0012-p0-w2c-technical-report-reconciliation-acceptance.md)), Maintainer approved **`W2B-D1` (Option A)** and **`W2B-D2`–`W2B-D5`** and granted a bounded **Code Freeze Exception** for `M3`–`M6`.
- `2026-11-26` — Implemented `M3` (`src/ai_lifecycle_plugins/primary_cv_v1_0_1/` `5` files + `TestPrimaryCVPluginV101`), `M4` (`src/ai_lifecycle_plugins/secondary_detection_v1_0_2/` `5` files + `TestSecondaryDetectionPluginV102`), and `M5` (`src/ai_lifecycle/cli/seed.py`, `README.md`, `docs/demo-guide.md`, `tests/contract/test_real_domain_plugins_contract.py`, `tests/unit/test_seed_primary_cv.py`, `tests/unit/test_seed_secondary_detection.py`, `tests/unit/test_cli.py`, `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py`).
- `2026-11-26` — Completed `M6` offline verification (`ruff check`, `ruff format --check` across `236` files, strict `mypy` across `225` files, `alembic heads` `d83e5a17c402`, `58` architecture/contract tests, `292` targeted W2-B unit tests, `1,128` P0 product unit tests across `35` files, `15`-file & `3`-hash legacy immutability proof, AST scan, `5/5` `Wait-DemoResource` preservation, `GOV-WS-001` & `git diff --check`, `graphify update .`, and `scripts/check_agent_state.py --json`), promoted this ExecPlan to `docs/plans/checkpoint-p0-w2b-plugin-security-hardening.md`, and handed off for independent post-implementation review `r01`.
- `2026-11-26` — Independent post-implementation review `r01` verified all `10` new plugin files, `src/ai_lifecycle/cli/seed.py`, `docs/demo-guide.md`, and all `7` W2-B test files with `0` code/test defects and raised `2` documentation/ExecPlan findings (`W2B-IR-01` blocking at `README.md:303`; `W2B-IR-02` non-blocking ExecPlan alignment at `L224, L413, L807, L828`). Remediated both findings cleanly in `README.md` and this ExecPlan (`0` code/test edits), re-verified `git diff --check`, `GOV-WS-001` byte hygiene, relative Markdown links, and `scripts/check_agent_state.py --json` (`PASS`, `0` errors), and stopped at **`READY_FOR_REVIEW`** (`r02`, `SECURITY HOLD = ACTIVE`).

### Surprises & Discoveries
1. **Python 3.12 `zlib.Decompress.flush()` zip-bomb hazard (`W2B-DR-01`):** `flush()` accepts no `max_length` keyword argument (`TypeError`) and treats its positional `length` argument only as an initial output buffer hint — calling `d.flush(50)` on a 10 MiB zip bomb unboundedly decompressed all `10,485,660` bytes. Eliminating `flush()` completely and validating `decompressor.eof` directly after the bounded `decompress(buf, remaining)` loop closes both the `TypeError` and the OOM vector cleanly.
2. **Hidden `primary_cv` `validate()` `TypeError` at `L210`:** When `manifest["samples"]` is not a list (e.g., `42`), `primary_cv/plugin.py:152-153` appends a violation without resetting `samples = []`, causing `L210` `len(samples)` to crash with uncaught `TypeError` (unlike `classes`, which WAS reset at `L156`).
3. **Core `None` sentinel on `evaluation_data_local_path` and `input_local_path`:** `src/ai_lifecycle/workflow/evaluation.py:287-289` and `training.py:340` explicitly populate `"evaluation_data_local_path": None` and `"input_local_path": None` when evaluating/training on raw datasets — whereas `"model_local_path"` is always a non-`None` `str`. Both hardened plugins honor `allow_none=True` on optional dataset/bundle context keys while enforcing strict key-presence rejection on `model_local_path`.
4. **`docs/demo-guide.md:674` hardcoded `datasets\primary_cv\manifest.json`:** Isolating `primary_cv_v1_0_1` demo datasets into `datasets/primary_cv_v1_0_1` (matching `W1B-IR-02`'s isolation of `datasets/secondary_detection_v1_0_1`) required updating `docs/demo-guide.md:674` under accepted `W2B-D1` Option A.
5. **Exact-integer summed-area table eliminates float cancellation completely:** Storing the 2D integral image in Python arbitrary-precision `int` (`0..255` scale `255.0` grayscale; `299*r + 587*g + 114*b` scale `255000.0` RGB) eliminates floating-point drift while matching `1.0.1` scores within `<= 1e-12` and completing `256x256` detection well under `1.0 s`.
6. **Zero edits required in `src/ai_lifecycle/cli/main.py`:** `handle_verify()` (`L201`) already imports `PRIMARY_CV_REF` and `SECONDARY_DETECTION_REF` from `ai_lifecycle.cli.seed`, automatically validating `1.0.1` and `1.0.2`.
7. **Python package-attribute shadowing of `plugin` submodule & `Path.mkdir` under global `Path.is_dir` guard:** Because `__init__.py` exports `plugin = ...` alongside the submodule `plugin.py`, `import pkg.plugin as alias` binds the singleton instance rather than the module; tests inspecting module-level helpers/absence use `importlib.import_module("...plugin")`. Likewise, using `os.makedirs(target_path.parent, exist_ok=True)` inside `_write_atomic_bytes()` avoids `Path.mkdir(exist_ok=True)` calling `Path.is_dir()` internally, keeping `Path.is_symlink` / `Path.is_junction` / `Path.is_dir` strictly forbidden across the entire lifecycle of both plugins.

---

## 14. Verification Results

### 14.1 Executed Offline Checks (`2026-11-26`, `PYTHONDONTWRITEBYTECODE=1`, `DATABASE_URL` unset)

| Check | Exact Command | Result | Details |
| --- | --- | :---: | --- |
| **Ruff Lint** | `uv run --no-sync python -B -m ruff check --no-cache src tests migrations scripts` | **PASS** | Exit `0` (`All checks passed!`) |
| **Ruff Format** | `uv run --no-sync python -B -m ruff format --check --no-cache src tests migrations scripts` | **PASS** | Exit `0` (`236 files already formatted`) |
| **Strict Mypy (`python -m mypy`)** | `uv run --no-sync python -B -m mypy --no-incremental --cache-dir="$env:TEMP\w2b_mypy" src migrations tests` | **PASS** | Exit `0` (`Success: no issues found in 225 source files`; direct `.venv\Scripts\mypy.exe` trampoline remains blocked by Windows Smart App Control `os error 4551`) |
| **Alembic Heads** | `uv run --no-sync python -B -m alembic heads` | **PASS** | Exit `0` (single head `d83e5a17c402 (head)`) |
| **Architecture & Contract** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/architecture tests/contract -q` | **PASS** | Exit `0` (`58 passed in 7.50s`, `0` skipped) |
| **Targeted W2-B Unit (`6` files)** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error tests/unit/test_primary_cv_plugin.py tests/unit/test_secondary_detection_plugin.py tests/unit/test_seed_primary_cv.py tests/unit/test_seed_secondary_detection.py tests/unit/test_w2b_plugin_coexistence_and_coordinators.py tests/unit/test_cli.py -q` | **PASS** | Exit `0` (`292 passed in 12.91s`, `0` skipped) |
| **Full P0 Product Unit Suite (`35` files)** | `uv run --no-sync python -B -m pytest -p no:cacheprovider -W error <35 P0 product unit files> -q` | **PASS** | Exit `0` (`1128 passed, 1 skipped in 25.84s` — single pre-existing unprivileged Windows symlink skip at `tests/unit/test_local_artifact_store.py:288`) |
| **Legacy Immutability & AST Scan** | `LocalPluginArtifactHasher` + exact SHA-256 verification of `15` legacy files & `3` legacy aggregate hashes + AST scan of all `10` new plugin files | **PASS** | Exit `0` (`ALL_15_LEGACY_MATCH: True`; all `3/3` legacy hashes exact; `0` calls to `is_symlink`/`is_junction`/`is_dir`/`exists`/`is_file`/`read_bytes`/`write_bytes`/`.flush()`, `0` cross-plugin imports, `0` `_resolve_local_path`/`_build_template`/`_MATH_PI`) |
| **Whitespace, Patch & Doc Links** | `git diff --check -- <8 modified W2-B paths>` + `GOV-WS-001` byte hygiene across all `21` W2-B files + Markdown link check + `Wait-DemoResource` count | **PASS** | Exit `0` (`0` whitespace/BOM/CRLF/EOF issues across all `21` W2-B files; `Wait-DemoResource` count = `5`; `0` broken relative links in `README.md`, `docs/demo-guide.md`, and this ExecPlan) |
| **Knowledge Graph Refresh** | `graphify update .` | **PASS** | Exit `0` (AST knowledge graph refreshed after final W2-B code edits) |
| **Governance State Checker** | `uv run --no-sync python -B scripts/check_agent_state.py --json` | **PASS** | Exit `0` (`status: "PASS"`, `0` errors) |
| **Live PostgreSQL Integration / E2E / Alembic DB** | `tests/integration/*`, `tests/e2e/*`, `alembic current`/`check` | **SKIPPED** | Offline scope (`DATABASE_URL` unset; zero PostgreSQL connections attempted; `PG-W2B-01`..`PG-W2B-03` deferred) |
| **PowerShell Runner (`verify.ps1`)** | `& .\scripts\verify.ps1` | **SKIPPED / BLOCKED** | Host PowerShell execution policy blocks direct launch of `scripts/verify.ps1` (and `verify.ps1` calls blocked `.venv\Scripts\mypy.exe`); all offline commands executed directly via PSF-signed `python -B -m ...` above |

*(Exact `35`-file P0 product unit list: the `33` P0 product unit files from W2-A (`test_api_app.py`, `test_api_routes.py`, `test_artifact_store_platform.py`, `test_artifact_store_protocol.py`, `test_artifact_store_references.py`, `test_audit_and_provenance.py`, `test_cli.py`, `test_database_target_guard.py`, `test_evaluation_contracts.py`, `test_human_review_contracts.py`, `test_human_review_coordinator.py`, `test_local_artifact_store.py`, `test_model_evaluation_coordinator.py`, `test_model_lifecycle_contracts.py`, `test_model_training_coordinator.py`, `test_plugin_artifact_integrity.py`, `test_plugin_capability_validation.py`, `test_plugin_loader.py`, `test_plugin_registration_validation.py`, `test_plugin_snapshot_verification.py`, `test_preexecution_diagnostics.py`, `test_preprocessing_contracts.py`, `test_preprocessing_schema.py`, `test_primary_cv_plugin.py`, `test_quality_gate_evaluator.py`, `test_quality_gate_policy_schemas.py`, `test_secondary_detection_plugin.py`, `test_seed_secondary_detection.py`, `test_source_preprocessing_coordinator.py`, `test_validation_evidence.py`, `test_workflow_orchestrator_and_stage.py`, `test_workflow_schemas.py`, `test_workflow_state.py`) plus the `2` new W2-B modules (`test_seed_primary_cv.py`, `test_w2b_plugin_coexistence_and_coordinators.py`).)*

### 14.2 Implemented W2-B Subject Manifest (`20` Code, Test & Minimal-Sync Doc Files)

| Path | Bytes | SHA-256 | Git State |
| --- | ---: | --- | :---: |
| `src/ai_lifecycle_plugins/primary_cv_v1_0_1/__init__.py` | 329 | `8e9db923d785d0949e8883dc722148617dcc07d7cad8f875ac52c308c695eb2f` | untracked |
| `src/ai_lifecycle_plugins/primary_cv_v1_0_1/classifier.py` | 18,657 | `768fd2e39516327ebf97d0d271ca89777b96dd47373c480e858ecc2b6ca0afa6` | untracked |
| `src/ai_lifecycle_plugins/primary_cv_v1_0_1/features.py` | 7,353 | `e4db161dcd6ce791554b665520a1ad67db7c76e4987fd1fc479ebcf34d6f1426` | untracked |
| `src/ai_lifecycle_plugins/primary_cv_v1_0_1/image_io.py` | 15,397 | `15c73f2379c994ab14302f9b738482b83dcac4d8fe715e0e9ca33232cfd27a5b` | untracked |
| `src/ai_lifecycle_plugins/primary_cv_v1_0_1/plugin.py` | 45,238 | `0faefc2b597714c6477ee04bf9f7d92cba4f600c9c8b4a3270900b413020101f` | untracked |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/__init__.py` | 349 | `7c20aab08bd81fd525b4fb398418644a31d81958749520082639c76668b3f971` | untracked |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/boxes.py` | 7,301 | `81d27d547c3082069564660df198c9a955f6d0af690109bc6d5023747b2782fc` | untracked |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/detector.py` | 35,368 | `84c99e2a5185234d91d349cab3c0a21ddcf57a5913ac2da489f359f6ab627e56` | untracked |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/image_io.py` | 16,454 | `a52d5ca403a2655fe2ef2f171edfe7785143a9f9d9deced8703a872630da6407` | untracked |
| `src/ai_lifecycle_plugins/secondary_detection_v1_0_2/plugin.py` | 46,033 | `eaf4aa6f4e543a05defdc4755461650ca87cadf748ab7c9887735f1c6f0322e0` | untracked |
| `src/ai_lifecycle/cli/seed.py` | 15,336 | `f33048479fa2f2883badad5064ee8551a5cf4429401bc0314860b24dd98ca2b4` | modified |
| `README.md` | 34,822 | `36547ef7ca6cd8f7134f8da5643bcc881ebb9722fd5a6441d5e3158565507bc2` | modified |
| `docs/demo-guide.md` | 40,684 | `4ed8a305ff001ba1ae05d1edff6f9da952b578ecfada871d99bae80f3d4f64c6` | modified |
| `tests/contract/test_real_domain_plugins_contract.py` | 14,898 | `85f21cbbac18173437230d91558fbb66106b18d0e030c12f9b0a2b09a2c4250b` | modified |
| `tests/unit/test_cli.py` | 9,523 | `60b455a68c2febf1d742ea6cf6d04566907f0fb5160f5c6e249be62788e4fd40` | modified |
| `tests/unit/test_primary_cv_plugin.py` | 69,895 | `38aabe747bc71393a1f6d540506cd306176c58a4650e47825dc7a07625b11c69` | modified |
| `tests/unit/test_secondary_detection_plugin.py` | 89,254 | `e21c40d421aff197ff53d7612e72e9c94e38bb04dea05fdcda36abadf065684f` | modified |
| `tests/unit/test_seed_primary_cv.py` | 21,388 | `7ff040c5d4e6606e9ea6bb8caf238e2361eb7d92eacf36a172635361d1f89208` | untracked |
| `tests/unit/test_seed_secondary_detection.py` | 25,916 | `c8735f137ac4d7c6da9bc72af96392ce0eba5d93de5f88e8bfc274869dd9ed9a` | modified |
| `tests/unit/test_w2b_plugin_coexistence_and_coordinators.py` | 36,064 | `4b96d2afc6f58859d49e446cad72f270c8c5d25d00e28e63dd5af9b03ed60317` | untracked |

*(This promoted ExecPlan `docs/plans/checkpoint-p0-w2b-plugin-security-hardening.md` completes the `21`-file W2-B subject set and is intentionally excluded from the self-hash table above to avoid circular hash dependencies.)*

- **Verified Aggregate Plugin Artifact Hashes (`LocalPluginArtifactHasher`):**
  - `python://ai_lifecycle_plugins.primary_cv:plugin` (`1.0.0`, immutable legacy): `sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b` (UNCHANGED)
  - `python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin` (`1.0.1`, new W2-B): **`sha256:7b99769577a030e2ac1ce599649d495158385d7b5b3104268fafef26bc642f48`**
  - `python://ai_lifecycle_plugins.secondary_detection:plugin` (`1.0.0`, immutable legacy): `sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1` (UNCHANGED)
  - `python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin` (`1.0.1`, immutable legacy): `sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7` (UNCHANGED)
  - `python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin` (`1.0.2`, new W2-B): **`sha256:1ee42029cb4ca8ac1b46be7310b9cac4d091894c0107b2f75ca93f8c2b7d613b`**

### 14.3 Preservation & Governance Evidence (`2026-11-26`)
- **Immutable Legacy Plugins (`15/15` files & `3/3` aggregate hashes):** All `5` files of `primary_cv/`, all `5` files of `secondary_detection/`, and all `5` files of `secondary_detection_v1_0_1/` verified `MATCH=True` byte-for-byte against `§2.1`.
- **Zero Forbidden Calls or Dead Code:** AST inspection across all `10` new plugin files confirms `0` calls to `Path.is_symlink`, `Path.is_junction`, `Path.is_dir`, `Path.exists`, `Path.is_file`, `read_bytes`, `write_bytes`, or `.flush()`, `0` cross-plugin imports, and complete absence of `_resolve_local_path`, `_build_template`, and `_MATH_PI` in `secondary_detection_v1_0_2`.
- **Protected Surfaces & Git Boundary:** Zero edits to Core modules outside `cli/seed.py`, `tests/architecture/*`, `tests/unit/test_model_evaluation_coordinator.py`, `migrations/`, `docs/current.md`, `docs/agent/current_stage.md`, `docs/technical-report.md`, `docs/testing.md`, `CHANGELOG.md`, `docs/reviews/`, `docs/review-snapshots/`, `docs/adr/`, the `14` pre-existing dirty tracked files, or the `5` untracked `M3-010` GCS files. `HEAD = 2c7079587ab8fff88a6e20507a171f5a23c75749`, `.git/index` clean (`0` staged, SHA-256 `bfa78a3dafa219f31859577ce5c27fb66d6d77d07f5fbe1a6f9dd1f59c93aff9`), `git remote -v` empty (`SECURITY HOLD = ACTIVE`).

---

## 15. Review and Approval Status

- **Initial Design Review (`r01`):** `checkpoint-p0-w2b-plugin-security-hardening-r01.md` (`2026-11-26`) — **`FAIL`** (`W2B-DR-01`, `W2B-DR-02`, `W2B-DR-03` blocking; `W2B-DR-04`, `W2B-DR-05` non-blocking).
- **Design Re-Review (`r02`):** `checkpoint-p0-w2b-plugin-security-hardening-r02.md` (`2026-11-26`) — **`PASS WITH NON-BLOCKING NOTES`** (`0` blocking; `W2B-DR-01`–`W2B-DR-05` **CLOSED**; `1` non-blocking observation `W2B-DR-06`).
- **Final Design Sign-Off (`r03`):** `checkpoint-p0-w2b-plugin-security-hardening-r03.md` (`2026-11-26`) — **`PASS`** (`0` blocking findings, `0` non-blocking findings; `W2B-DR-01`–`W2B-DR-06` all **`CLOSED`**).
- **Maintainer Design Decisions (`W2B-D1` Option A & `W2B-D2`–`W2B-D5`):** **`ACCEPTED BY MAINTAINER` (`2026-11-26`)**.
- **Code Freeze Exception (`M3`–`M6` Implementation):** **`GRANTED BY MAINTAINER` (`2026-11-26`)** (strictly bounded to W2-B `M3`–`M6` offline scope).
- **Post-Implementation Independent Review (`r01`):** `w2b-implementation-review-r01.md` (`2026-11-26`) — **`FAIL`** (`0` code/test defects across all `18` Python files & `docs/demo-guide.md`; `1` blocking doc finding `W2B-IR-01` at `README.md:303` + `1` non-blocking ExecPlan alignment finding `W2B-IR-02`; both remediated for `r02`).
- **Post-Implementation Independent Re-Review (`r02`):** **`READY_FOR_REVIEW`** (awaiting independent read-only post-implementation re-review `r02` confirming closure of `W2B-IR-01` & `W2B-IR-02` and subsequent separate formal review recording).
- **Human Acceptance / Local Git Recording:** **Awaiting independent post-implementation review `PASS`** (`SECURITY HOLD = ACTIVE`; zero staging, commit, or push).

---

## 16. Final Handoff / Next Action & Outcomes / Retrospective

- **Achieved (`M1`–`M6` + `r01` Remediation, `2026-11-26`):** Completed adversarial design sign-off (`r03` `PASS`), received Maintainer approval for `W2B-D1` (Option A), `W2B-D2`–`W2B-D5`, and a bounded Code Freeze Exception, implemented both self-contained hardened sibling plugin releases (`primary_cv_v1_0_1` `1.0.1` and `secondary_detection_v1_0_2` `1.0.2`), upgraded `src/ai_lifecycle/cli/seed.py` with pre-disk fail-closed validation and isolated dataset directories, applied accepted minimal doc sync to `README.md` and `docs/demo-guide.md` (`5` `Wait-DemoResource` occurrences preserved), built comprehensive offline unit/contract/coordinator/coexistence test suites, remediated both `r01` doc/ExecPlan findings (`W2B-IR-01`, `W2B-IR-02`), and verified offline (`ruff check`, `ruff format --check` across `236` files, strict `mypy` across `225` files, `alembic heads`, `58` architecture/contract tests, `292` targeted W2-B unit tests, `1,128` P0 product unit tests across `35` files, `15`-file & `3`-hash legacy immutability, `GOV-WS-001` & `git diff --check`, `graphify update .`, and `scripts/check_agent_state.py --json`), with live PostgreSQL suites `SKIPPED` offline.
- **Next Action:** Hand off the `21`-file W2-B implementation package (`10` new plugin files + `seed.py` + `README.md` + `docs/demo-guide.md` + `7` W2-B test files + this promoted ExecPlan) to `@w2b-reviewer` for **independent read-only post-implementation re-review (`r02`)**, followed by separate formal review recording, separate Human Acceptance, separate `docs/current.md` handoff update, and separate local Git recording (`SECURITY HOLD = ACTIVE`).
- **Outcomes & Retrospective:** Shipping `primary_cv_v1_0_1` (`1.0.1`) and `secondary_detection_v1_0_2` (`1.0.2`) as 100% self-contained sibling packages eliminated all `PLG-02`–`PLG-06` security, validation, decoder, memory/stack, and `O(W^2 H^2)` performance defects while keeping `15/15` legacy plugin files and `3/3` aggregate plugin hashes byte-identical and maintaining zero churn across Core modules and committed W2-A / W2-C deliverables.
