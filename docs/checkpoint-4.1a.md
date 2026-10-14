# Checkpoint 4.1A — Core-managed QualityGatePolicy Foundation

Evaluation owns the versioned `QualityGatePolicy` and exposes the following
public API from `ai_lifecycle.evaluation`:

- `RegisterQualityGatePolicyCommand` and `QualityGatePolicySnapshot`;
- `QualityGatePolicyCommandService.register_policy(command, actor)`;
- `QualityGatePolicyCommandService.disable_policy(policy_id, actor)`;
- `QualityGatePolicyQueryService.get_policy(policy_id)`;
- `QualityGatePolicyQueryService.require_policy(policy_id)`;
- `QualityGatePolicyQueryService.require_active_policy(policy_id)`;
- `QualityGatePolicyQueryService.find_exact(policy_key, version)`.

Commands and snapshots have frozen fields, immutable condition tuples, and
recursively read-only JSON metadata. Serialization produces ordinary JSON data.
`RegisterQualityGatePolicyCommand.from_spec(...)` accepts a Domain Contract
`QualityGatePolicySpec`; its logical `policy_id` becomes the Core `policy_key`.
The database assigns a separate UUID identity to each registered version.

Registration validates non-blank identity and metrics, at least one condition,
finite thresholds, Domain Contract operators, and the P0 `ALL` combination rule.
New policies start `ACTIVE`. Rules and identity have no update command: changes
require a new version. Disabling is idempotent and changes only operational
status. Disabled policies remain queryable, including through exact lookup.

## Implementation assumptions

- Policy administration requires `Role.ADMIN`, matching framework administrative
  operations. The current conceptual policy interface does not specify a role.
- `created_by` comes exclusively from `ActorContext.actor_id`; commands reject
  caller-supplied `created_by` and `status` fields.
- An optional source plugin ID is provenance, not execution authority. Its exact
  registration must exist, checked through `PluginRegistryQueryService`.
  Disabled source plugins remain valid provenance references. Source plugin
  status and policy status are independent; registration does not invoke a
  policy provider or require a particular plugin capability.
- Identity strings are stripped of surrounding whitespace during registration.
  Exact queries use the stored key and version without selecting a latest version.
- Public services flush and leave commit/rollback to the caller. Duplicate
  identities normally raise `DuplicateQualityGatePolicyError`; concurrent inserts
  are also protected by the database unique constraint and may raise SQLAlchemy
  `IntegrityError`, with transaction recovery left to the caller, matching the
  existing registry pattern.

Migration `8bd742c93e10` follows `41ca12d774db`, creates
`quality_gate_policies`, and drops that table on downgrade. Its source plugin
foreign key uses `ON DELETE RESTRICT` to preserve provenance.

This checkpoint introduces no Workflow, evaluation runs/results, gate decisions,
gate execution, endpoints, CLI commands, dependencies, or architectural changes.

## Files

Created:

- `src/ai_lifecycle/evaluation/models.py`
- `src/ai_lifecycle/evaluation/schemas.py`
- `src/ai_lifecycle/evaluation/repository.py`
- `src/ai_lifecycle/evaluation/service.py`
- `src/ai_lifecycle/evaluation/errors.py`
- `migrations/versions/8bd742c93e10_create_quality_gate_policies.py`
- `tests/unit/test_quality_gate_policy_schemas.py`
- `tests/integration/test_quality_gate_policy_service.py`
- `docs/checkpoint-4.1a.md`

Changed:

- `src/ai_lifecycle/evaluation/__init__.py`: exports the public policy API.
- `migrations/env.py`: imports Evaluation models for Alembic metadata.
- `tests/architecture/test_import_boundaries.py`: checks Evaluation repository boundaries.

## Verification

Executed successfully on Python 3.12.10 with the existing dependencies:

- `uv run ruff check .`
- `uv run ruff format --check .`: 62 files already formatted.
- `uv run mypy src migrations tests`: no issues in 61 source files.
- `uv run pytest`: 100 passed, including 23 policy integration tests and
  23 policy schema unit tests, against PostgreSQL 17 with pg8000.

The database suite used a newly created temporary database. Alembic upgraded
from an empty database to `8bd742c93e10`, downgraded to `41ca12d774db`, and
upgraded again. The downgrade removed only the policy table and retained the
plugin registrations table. `uv run alembic check` passed after both upgrades.
The temporary database was removed afterward. The configured development
database was subsequently upgraded to `8bd742c93e10` for local tests.

The first full test run had two assertion failures because pg8000 classifies
foreign-key violations as `ProgrammingError`. The tests now verify PostgreSQL
SQLSTATE `23503`; the final full run passed.

Sandbox restrictions required approved access for local PostgreSQL verification
and a workspace-local uv cache. There are no remaining blockers. Changes remain
uncommitted, and implementation stops at Checkpoint 4.1A.
