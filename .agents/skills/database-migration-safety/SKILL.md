---
name: database-migration-safety
description: Assess and verify SQLAlchemy schemas, Alembic revisions, persistence constraints, or historical lifecycle data preservation using safe migration targets and explicit authorization.
---

# Database migration safety

Resolve paths from the repository root. Read the active ExecPlan and relevant
data/interface/state documents. Activation of this skill grants no permission
to change or destroy a database.

1. Inspect `uv run --no-sync alembic heads` and `uv run --no-sync alembic current`
   before proposing migration operations. Record whether the configured database
   is reachable and matches the file head; never infer current from a report.
2. Inspect `migrations/versions/`, `migrations/env.py`, owning ORM models and
   public services. Verify the down_revision chain and Alembic model registration.
3. Identify historical records, exact pinned references, uniqueness constraints,
   foreign-key deletion restrictions, and atomic evidence/state requirements.
   Use UUIDs, UTC/timezone-aware timestamps, and JSONB consistently with the plan.
4. Review generated SQL/migrations and run `uv run --no-sync alembic check` against
   a database already at the intended revision. Never auto-generate or apply an
   unexpected migration merely to remove metadata differences.
5. Development upgrades are forward-only and within the authorized scope. Identify
   the exact target, inspect data impact, and preserve existing records. Do not
   run reset, stamp, drop, downgrade, or destructive data/schema operations on a
   development/shared database without explicit approval for that operation.
6. Upgrade/downgrade/re-upgrade testing belongs only on an explicitly owned,
   disposable database. Establish exact database identity and authorized creation/
   cleanup scope first; never derive destructive targets from unchecked input.
   Do not reuse the development database for roundtrips. Check prior-record
   preservation where relevant and compare ORM/migration metadata after upgrade.
7. Report each executed step and any skips, migration/data risks, rollback
   limitations (including loss of newly created evidence), and actual current
   revision. Update the ExecPlan and `docs/current.md`.

If the database is unavailable or a migration would violate provenance/history,
stop the affected operation and report the blocker/minimal proposal. Read-only
inspection and unaffected verification may continue; do not self-authorize
destructive setup or cleanup merely because it is called a test.
