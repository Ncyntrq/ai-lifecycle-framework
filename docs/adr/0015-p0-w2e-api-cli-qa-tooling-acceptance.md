# ADR 0015 — Offline Human Acceptance of P0 W2-E1 and W2-E2

## Maintainer decision

On 2026-11-27 (Asia/Bangkok), the Maintainer accepted the offline implementation
of **W2-E1 and W2-E2** reviewed in implementation re-review `r02` and authorized
one local commit of exactly **45 files** on `main`.

> Tôi chấp thuận nghiệm thu offline W2-E1 + W2-E2 theo r02 và cho phép ghi review, tạo snapshot v2, lập ADR 0015, rồi commit local đúng 45 tệp trên main.

The decision applies to the 42 subjects listed by the independent reviewer against
baseline `f717123dc62a1cc0f9c11298b6e6b22e28dbcb9f`, the local recording of
W2-D1 under [ADR 0014](0014-p0-w2d1-core-security-concurrency-audit-acceptance.md).
The subjects comprise 23 W2-E1 source files, 18 W2-E2 test and configuration
files, and the reviewed [ExecPlan](../plans/checkpoint-p0-w2e-api-cli-qa-tooling.md).
The three additional commit paths are this ADR, the
[review transcription](../reviews/p0-w2e-api-cli-qa-tooling/2026-11-27-r01.md)
and its [durable snapshot](../review-snapshots/p0-w2e-api-cli-qa-tooling/2026-11-27-r01.json).
The v2 binding identifies each accepted file by path, size and SHA-256.

## Accepted behavior

- W2-E1 covers API and CLI hardening. All 17 business GET routes require actor
  headers. The review-decision route checks reviewer authority before reading
  the task. Missing or malformed actor headers return HTTP 422. Core command
  services own transactional audit writes. By default, `seed-demo` reuses a
  matching workflow in the `CREATED` state. `--new-workflow` requests a new one.
- W2-E2 covers API and CLI regression tests, architecture and import-boundary
  checks, database-target guards, and pytest marker registration and selection.
  The marker hooks live in the repository-root `conftest.py`.

## Evidence and limits

Independent reviewer `@w2e-reviewer` returned **PASS** on implementation
re-review `r02`, with zero open findings. The reviewer closed the three `r01`
findings concerning non-finite JSON inputs in API validation errors, relative imports
escaping their package, and inaccurate ExecPlan wording and manifest counts.
The repository transcription uses recording ID `2026-11-27-r01`.

The reviewer reported passing Ruff lint and format checks, mypy, and all 62
architecture and contract tests. The full offline product selection yielded
1,370 passed, one skipped, and 956 deselected. The skipped symlink test requires
a Windows privilege unavailable to the test account. The offline Alembic head
was `d83e5a17c402`.

Live PostgreSQL qualification (`PG-W2E-01` through `PG-W2E-04`) remains pending
separate target authorization. W2-E3 packaging, runner and CI work remains
deferred under `W2E-D5` and `W2E-D6`. **SECURITY HOLD ACTIVE.**
