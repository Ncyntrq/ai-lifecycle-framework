# WP-01 Live PostgreSQL Integration Verification Evidence (`HD-02`)

Under Maintainer Decision `HD-02` (`2026-11-18`), live PostgreSQL integration and schema-parity
verification for [WP-01](../../../work-packages/product-4.2b/WP-01.md) (`M4-003`) was executed
against the dedicated loopback test database `localhost:55432/ai_lifecycle_m2_test` (OID `25246`,
Docker Compose `db` container `fe95eaf4370e61a85ca222a490552d4b3090d0b019c745b69c8f5f6641f7d010`,
bridge IPv4 `172.19.0.2`).

## Safety & Isolation Controls

- **Target boundary:** Connected exclusively to `localhost:55432/ai_lifecycle_m2_test` with
  process-local `APP_ENV=test`, `AI_LIFECYCLE_TEST_DATABASE_TARGET=localhost:55432/ai_lifecycle_m2_test`,
  `AI_LIFECYCLE_M2_SERVER_ADDRESS=172.19.0.2`, and `DATABASE_URL` scoped strictly to
  `ai_lifecycle_m2_test`. The main `ai_lifecycle` database and `.env` were never read, queried,
  modified, or created; zero credentials or connection URLs appear in any receipt.
- **Preserved offline seal:** All 12 existing files in `docs/verification-evidence/WP-01/` and all
  20 unedited WP-01 subject files (including every `src/` module and plugin) remain 100%
  byte-for-byte identical to [review-subject.json](../review-subject.json).
- **Terminal `verify.ps1` scheduling:** Per `HD-02` wave governance, full-repository `verify.ps1`
  qualification (`M5-001`) is reserved for terminal `WP-05` while all DB target safety, Alembic
  revision/metadata parity, static typing, and `tests/integration` suites are proven here.

## Check Summary

| Receipt | Command / Scope & Outcome |
| --- | --- |
| [db-preflight.json](db-preflight.json) | **PASS (exit 0):** Started `db` container (`healthy`), read-only probe (`SET TRANSACTION READ ONLY`) confirmed `ai_lifecycle_m2_test` (OID `25246`), revision `b62f4e9a730c`, 8 public tables, all `0` rows. |
| [initial-failure.log](initial-failure.log) | **RETAINED P2 INITIAL FAILURE (exit 1, 6 setup errors):** First live run of `tests/integration/test_source_preprocessing.py` caught 3 test-only harness defects (`plugin_id` suffix mismatch at L127, `PreprocessingAlreadyRecordedError` tuple omission at L339, and `Session.commit` vs SQLAlchemy 2.0 `before_commit` hook at L379-390) with zero `src/` defects and `0` leaked rows. |
| [pytest-existing-integration.log](pytest-existing-integration.log) | **PASS (exit 0):** `.venv\Scripts\python.exe -B -m pytest tests/integration --ignore=tests/integration/test_source_preprocessing.py -q --tb=short` -> `195 passed, 1 skipped` (`test_preprocessing_migrations.py` M2-007 disposable-target opt-in) in `721.25s`. |
| [static-remediation.log](static-remediation.log) | **PASS (exit 0):** Post-remediation `ruff check tests/integration/test_source_preprocessing.py`, `ruff format --check tests/integration/test_source_preprocessing.py`, `mypy src migrations tests` (`Success: no issues found in 124 source files`), and `alembic heads` (`b62f4e9a730c (head)`). |
| [pytest-source-preprocessing.log](pytest-source-preprocessing.log) | **PASS (exit 0):** `.venv\Scripts\python.exe -B -m pytest tests/integration/test_source_preprocessing.py -v --tb=short` -> `6 passed in 9.42s` (disabled no-op, enabled happy path with `FOR UPDATE NOWAIT` zero-lock proof across verifier & plugin, R1 Option 2 malformed historical config, 2-runner concurrent race single admission, pre-`Tx2` plugin disable atomic block, and `Tx3` commit failure rollback preserving orphan `artifact.bin`). |
| [alembic-current.log](alembic-current.log) | **PASS (exit 0):** `.venv\Scripts\python.exe -B -m alembic current` -> `b62f4e9a730c (head)` (100% agreement with `alembic heads`). |
| [alembic-check.log](alembic-check.log) | **PASS (exit 0):** `.venv\Scripts\python.exe -B -m alembic check` -> `No new upgrade operations detected.` (100% ORM/schema metadata parity). |
| [db-postflight.json](db-postflight.json) | **PASS (exit 0):** Read-only postflight (`SET TRANSACTION READ ONLY`) confirmed revision `b62f4e9a730c` and `0` rows across all 8 fixture tables (`datasets`, `dataset_versions`, `plugin_registrations`, `quality_gate_policies`, `workflows`, `validation_results`, `preprocessing_operations`, `prepared_data_artifacts`). |
| [review-subject-r02.json](review-subject-r02.json) | **SEALED:** Updated SHA-256 review subject manifest binding all 23 WP-01 subject files (including remediated `test_source_preprocessing.py`, `WP-01.md`, and `docs/checkpoint-4.2b.md`), all 12 preserved offline receipts, and all receipts in `db-integration/`. |
