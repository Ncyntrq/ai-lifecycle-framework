# WP-01 Verification Evidence

The [WP-01 specification](../../work-packages/product-4.2b/WP-01.md) and
[ADR 0003](../../adr/0003-p0-local-artifactstore-rebaseline.md) own the canonical grant,
scope, and rebaseline terms under Maintainer Decision `HD-01 — P0 Deadline Rebaseline`
(2026-11-18). This directory seals all offline verification receipts produced before the
`Database target safety` trust-boundary stop.

- Baseline captured in [preflight.json](preflight.json): branch `main`, `HEAD`
  `1b8c384494cf043421315e8a7e1de50e6f033283`, `.git/index` SHA-256
  `e7f35b04f833af554bc47bf8a2f2ef8f017d49d95d4adf5bd04d4c80c2d21afe`, `.git/config`
  SHA-256 `c10d9aaaa49f63d75329380a3510ae533cc22ef9841a716884acab0c4594a20a`, and empty
  staged diff (`staged_diff_count = 0`).
- Subject manifest: [review-subject.json](review-subject.json) binds the 23 WP-01
  implementation/documentation files and all verification receipts in this directory.
- Preservation proof: [preservation.json](preservation.json) confirms 100% byte-for-byte
  preservation of `HEAD`, `.git/index`, `.git/config`, all 8 M1 files, all 13 M3 R&D
  files, `checkpoint-4.2b.md` from `## M4-001` to EOF (including frozen sections `M3-001`,
  `P0-P16`, and `C1-C4`), and all 13 untouched pre-existing dirty paths.

## Check Summary

| Check / Receipt | Command Scope & Outcome |
| --- | --- |
| [static-and-alembic.log](static-and-alembic.log) | **PASS (exit 0):** `ruff check src migrations tests`, `ruff format --check src migrations tests` (124 files), `mypy src migrations tests` (`Success: no issues found in 124 source files`), and `alembic heads` (`b62f4e9a730c (head)`). Also `ruff check .` & `ruff format --check .` passed across all 145 repo files. |
| Targeted WP-01 pytest (recorded in WP-01 & checkpoint report) | **PASS:** 38 passed, 1 OS-symlink skipped (`test_local_artifact_store.py:282`), 0 failed across all 6 new/affected suites plus `test_import_boundaries.py` and `test_domain_plugin_contract.py`. |
| [product-offline-pytest.log](product-offline-pytest.log) | **PASS (exit 0):** 685 passed, 19 platform/optional-wheel skips, 0 failed in `13.70s` across Core/Plugin/Infrastructure/Contract/Architecture suites (excluding untracked M3-010 wheel test `test_artifact_store_gcs_windows.py` and governance repo-history/M2 fixtures). |
| [offline-pytest.log](offline-pytest.log) | **PARTIAL / FAIL (exit 1):** 1,268 passed, 24 skipped, 2 failed in `4138.06s`. Both failures are pre-existing NTFS `st_nlink == 5` hardlink checks in `tests/unit/test_git_recording_retention.py` (`scope-lock.json`, `representations.json`), unrelated to WP-01 and left untouched. |
| [db-guard-preflight.log](db-guard-preflight.log) | **FAIL CLOSED (exit 1 at setup, 6 errors):** `tests/integration/test_source_preprocessing.py` without DB env vars refused connections (`Database-test safety: explicit dedicated test target required`). |
| [standard-verifier-no-db.log](standard-verifier-no-db.log) | **FAIL (exit 2, expected without DB target):** `Ruff lint` PASS, `Ruff format` PASS (`145 files`), `Alembic heads` PASS (`b62f4e9a730c`), `Index whitespace policy` PASS. Blocked/expected stops: `uv run --no-sync mypy` blocked by Windows Application Control `os error 4551` (covered directly via `python -B -m mypy` in `static-and-alembic.log`), `Database target safety` exited 2 (skipping DB checks), and raw-root `--worktree` exceeded the 256 MiB candidate budget due to pre-existing untracked `docs/verification-evidence/`. |
| [whitespace-cached.json](whitespace-cached.json) | **PASS (exit 0):** `scripts/check_git_whitespace.py --cached --json`, 0 findings (`51.375s`). |
| [whitespace-worktree.json](whitespace-worktree.json) | **PASS (exit 0):** Isolated WP-01 worktree partition (`1,556` files = all 1,544 tracked + 12 untracked WP-01 subject paths, `268,072,906` bytes), `scripts/check_git_whitespace.py --worktree --json`, 0 findings (`375.906s`). |
| [scoped-whitespace.json](scoped-whitespace.json) | **PASS:** `git -c core.attributesfile=NUL diff --check` exit 0 on all 11 modified tracked paths + UTF-8 no-BOM / LF `\n` / trailing `\n` / zero trailing-whitespace scan across all 23 WP-01 subject files. |
| [governance-postflight.json](governance-postflight.json) | **PASS (exit 0):** `scripts/check_agent_state.py --json` verified 95 snapshots with `"status": "PASS"` and 0 FAIL findings (retaining 5 pre-existing legacy/supplemental patch `WARNING` entries). |
| [preservation.json](preservation.json) | **PASS:** Byte-for-byte integrity verified against `preflight.json` (`HEAD`, `.git/index`, `.git/config`, 8 M1 files, 13 M3 R&D files, frozen `checkpoint-4.2b.md` sections, and 13 untouched dirty paths). |

## Remaining Trust Boundary Gate

Live execution of [tests/integration/test_source_preprocessing.py](../../../tests/integration/test_source_preprocessing.py)
and `& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget '<host:port/database>'` for
`M4-003` / `M5-001` requires explicit Maintainer authorization naming the dedicated
loopback PostgreSQL test target (e.g., `localhost:55432/ai_lifecycle_m2_test`).
`SECURITY HOLD ACTIVE; no publication authorized.`
