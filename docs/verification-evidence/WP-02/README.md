# WP-02 Verification Evidence (`HD-02` — Phase VII Training & Model Registration + Phase VIII Evaluation & Quality Gate)

Under Maintainer Decisions `HD-01` ([ADR 0003](../../adr/0003-p0-local-artifactstore-rebaseline.md))
and `HD-02` ([ADR 0004](../../adr/0004-hd02-continuous-swarm-execution.md)), Wave 2 implementation
and offline + disposable migration + live PostgreSQL verification for
[WP-02](../../work-packages/product-p0/WP-02.md)
([ExecPlan](../../plans/checkpoint-wp02-training-evaluation.md)) were executed across disjoint slices
`WP02-A`, `WP02-B`, and `WP02-C`.

## Safety & Isolation Controls

- **Database target isolation:** Connected exclusively to dedicated loopback test targets
  `localhost:55432/ai_lifecycle_m2_test` (OID `25246`) and newly created/dropped disposable
  `localhost:55432/ai_lifecycle_m2_migration_test` (OID `42866`) on Docker Compose `db` container
  `fe95eaf4370e61a85ca222a490552d4b3090d0b019c745b69c8f5f6641f7d010` (`172.19.0.2`). The main
  `ai_lifecycle` database was never accessed, queried, or altered; zero credentials or raw
  `DATABASE_URL` strings appear in any receipt.
- **Git & protected-baseline seal:** Verified in [preservation.json](preservation.json): branch `main`,
  `HEAD` `1b8c384494cf043421315e8a7e1de50e6f033283`, `.git/index` SHA-256
  `e7f35b04f833af554bc47bf8a2f2ef8f017d49d95d4adf5bd04d4c80c2d21afe`, `.git/config` SHA-256
  `c10d9aaaa49f63d75329380a3510ae533cc22ef9841a716884acab0c4594a20a`, `staged_diff_count = 0`, and
  100% byte-for-byte preservation of all 7 untouched M1 files, all 13 M3 R&D files,
  `test_preprocessing_migrations.py`, `pyproject.toml`, and `uv.lock`.
- **Subject manifest:** [review-subject.json](review-subject.json) binds SHA-256 digests and sizes for
  all 40 `WP-02` target files and all verification receipts in this directory.

## Check Summary

| Receipt | Command / Scope & Outcome |
| --- | --- |
| [static-and-alembic.log](static-and-alembic.log) | **PASS (exit 0):** `ruff check src migrations tests` (`All checks passed!`), `ruff format --check src migrations tests` (`148 files already formatted`), `mypy src migrations tests` (`Success: no issues found in 148 source files`), and `alembic heads` (`c41d8f20a91b (head)`). |
| [product-offline-pytest.log](product-offline-pytest.log) | **PASS (exit 0):** `813 passed, 19 skipped in 14.25s` across unit, contract, and architecture suites (`50` in `WP02-A` unit suites, `93` in `WP02-B` + `QualityGatePolicy` unit suites, `49` in `test_database_target_guard.py`, `5` in `test_training_evaluation_boundaries.py`, and `test_preprocessing_schema.py` DDL parity). |
| [initial-migration-test-failure.log](initial-migration-test-failure.log) | **RETAINED P2 TEST-ONLY RECEIPT (exit 1):** Initial run of `test_wp02_migrations.py` passed Phases A–C and triggered the intended PostgreSQL `23503` `RESTRICT` FK rejection in Phase D (`pg8000` raises `sqlalchemy.exc.ProgrammingError` rather than `IntegrityError`); remediated in `test_wp02_migrations.py`. |
| [pytest-wp02-migrations.log](pytest-wp02-migrations.log) | **PASS (exit 0):** `1 passed in 116.05s` on newly created disposable `localhost:55432/ai_lifecycle_m2_migration_test` (OID `42866`, dropped post-run): Phase A empty `base -> c41d8f20a91b` `compare_metadata == []` + `alembic check` PASS, Phase B `c41d8f20a91b -> b62f4e9a730c` downgrade + 8-table seeding, Phase C `b62f4e9a730c -> c41d8f20a91b` 100% historical preservation (`baseline_sha256: d156b509602a3114bd8e518cc98a5d8e687f52c8ee0df24323f722080fdf0003`), Phase D 5-table roundtrip + `RESTRICT` FK proof + downgrade/re-upgrade. |
| [db-preflight.json](db-preflight.json) | **PASS (exit 0):** Read-only preflight (`SET TRANSACTION READ ONLY`) on `localhost:55432/ai_lifecycle_m2_test` (OID `25246`) confirmed revision `b62f4e9a730c`, 8 public tables, all `0` rows. |
| [alembic-upgrade-and-check.log](alembic-upgrade-and-check.log) | **PASS (exit 0):** Upgraded `localhost:55432/ai_lifecycle_m2_test` to `head` (`c41d8f20a91b`), verified `alembic current == heads == c41d8f20a91b (head)`, and `alembic check` (`No new upgrade operations detected.`). |
| [pytest-wp02-integration.log](pytest-wp02-integration.log) | **PASS (exit 0):** `165 passed in 99.42s` across `test_model_lifecycle_and_training.py` (`7`), `test_evaluation_and_quality_gate.py` (`7`), `test_source_preprocessing.py` (`6`), `test_quality_gate_policy_service.py` (`23`), `test_workflow_service.py` (`50`), `test_dataset_service.py` (`6`), `test_domain_validation.py` (`54`), `test_plugin_registry_service.py` (`6`), and `test_plugin_resolver.py` (`6`). |
| [db-postflight.json](db-postflight.json) | **PASS (exit 0):** Read-only postflight (`SET TRANSACTION READ ONLY`) confirmed revision `c41d8f20a91b` and `0` rows across all `13` public tables (`datasets`, `dataset_versions`, `plugin_registrations`, `quality_gate_policies`, `workflows`, `validation_results`, `preprocessing_operations`, `prepared_data_artifacts`, `training_runs`, `model_versions`, `evaluation_runs`, `evaluation_results`, `quality_gate_results`). |
| [governance-postflight.json](governance-postflight.json) | **PASS (exit 0):** `scripts/check_agent_state.py --json` verified `95` snapshots with `"status": "PASS"` and `0` FAIL findings. |
| [preservation.json](preservation.json) | **PASS:** Byte-for-byte integrity verified against `WP-01/preflight.json` (`HEAD`, `.git/index`, `.git/config`, 7 untouched M1 files, 13 M3 R&D files, `test_preprocessing_migrations.py`, `pyproject.toml`, `uv.lock`, and frozen `checkpoint-4.2b.md` sections). |
| [review-subject.json](review-subject.json) | **SEALED:** SHA-256 subject manifest binding all 40 `WP-02` target files and all receipts in `docs/verification-evidence/WP-02/` (`READY_FOR_REVIEW` by `@reviewer`; `SECURITY HOLD ACTIVE`). |
