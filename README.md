# AI Lifecycle Framework

## Capabilities and development entrypoint

Implemented Python services include Dataset registration/version lookup, Plugin
Management registration and exact-version resolution, and Workflow creation,
start and validation-result lookup. These are internal typed service boundaries;
the current HTTP application exposes only the health endpoint. See
[src/ai_lifecycle](src/ai_lifecycle) and the
[canonical checkpoint state](docs/plans/checkpoint-4.2b-tasks.md).

Optional source preprocessing is partially implemented under Checkpoint 4.2B.
ArtifactStore completion, the complete preprocessing orchestration, training,
evaluation execution, quality-gate execution, human review lifecycle and full
lifecycle API/CLI remain deferred. Existing models or contracts do not establish
an operational end-to-end pipeline. This is an Unreleased development snapshot,
not a production-ready service or a published release.

For an authorized local development setup, use Python 3.12 and the committed
uv.lock. From the repository root, these are setup/run instructions, not commands
executed by this documentation change:

```powershell
uv sync --locked --group dev
uv run --no-sync uvicorn ai_lifecycle.api.main:app --host 127.0.0.1 --port 8000
```

`uv sync --locked` installs the locked environment and rejects a stale lockfile;
obtain the necessary local installation/network authorization before running it.
Configure privately as described below. Do not start or migrate a database as
part of checking the HTTP entrypoint.

`GET http://127.0.0.1:8000/health` returns HTTP 200 with
`{"status":"ok","environment":"development"}` under default settings.
The environment value follows APP_ENV; the handler does not query PostgreSQL or
verify plugin availability, storage readiness or the complete lifecycle.
The entrypoint is defined in [main.py](src/ai_lifecycle/api/main.py), with settings
in [config.py](src/ai_lifecycle/infrastructure/config.py).

## Access, contributions and security

The maintainer has declared individual copyright ownership. The project remains
private: public distribution or reuse is not permitted and no public license is
granted. See the recorded
[PUB-D01 decision](docs/plans/publication-remediation-tasks.md#pub-d01-human-decision--2026-10-29).

Authorized collaborators should follow [CONTRIBUTING.md](CONTRIBUTING.md).
[SECURITY.md](SECURITY.md) states the current reporting-support limits;
[CHANGELOG.md](CHANGELOG.md) records the Unreleased development snapshot.
SECURITY HOLD ACTIVE; no publication is authorized.

## Development snapshot and provenance

This repository contains a development-stage snapshot of the AI Lifecycle
Framework; the MVP and Checkpoint 4.2B are not complete. The canonical clean
root is `8d0a4571496e4c945e430abc1220984853463d70` (2026-10-15), followed by
later local commits on `main`; the 2026-10-28 reconciliation baseline is
`e987e6b810e187f143912cd80562c349635c4501`. Pre-root development SHA references
belong to separately preserved legacy history. Historical verification and
acceptance apply only to their identified contents and scopes.
See [the current handoff](docs/current.md#pub-003-implementation-handoff--2026-10-28)
for Git/review evidence, acceptance gates and protected uncommitted work.
**SECURITY HOLD ACTIVE; no publication authorized.**

Direct integration tests require explicit process-local
`AI_LIFECYCLE_TEST_DATABASE_TARGET` (the exact approved host:port/database),
`DATABASE_URL`, `APP_ENV=test` and the existing `AI_LIFECYCLE_M2_SERVER_ADDRESS`.
The test-only guard retains the existing M2 dedicated-target constraints and
checks actual server identity read-only before yielding an engine. Destructive
migration tests retain their additional disposable-target proofs and separate
authorization. Configuration is not permission to access any database.

## Local development configuration

Use Python 3.12, uv for the project's locked Python dependencies, and Docker
Engine or Docker Desktop with Docker Compose v2 for the local PostgreSQL service.
The Compose service uses PostgreSQL 17. These instructions configure development;
they do not provision or verify a running environment.

For a new local setup, copy `.env.example` to `.env` and edit it privately.
If `.env` already exists, review it rather than overwriting it.
The local `.env` is ignored by Git. Never commit real credentials, and do not
paste them into shell commands, command history, logs or issue reports.

Configure the following deliberately before using database-backed commands:

- `POSTGRES_USER` and `POSTGRES_DB` identify the intended local role and database.
- `POSTGRES_PASSWORD` must be your own local password. The example leaves it
  blank, and Compose rejects an unset or empty value instead of providing a default.
  Use a credential dedicated to this development environment, not a shared account.
- `POSTGRES_PORT` controls the published host port; its default is `55432`.
  PostgreSQL's container port remains `5432`.
- `DATABASE_URL` must be configured separately for the application. Use the
  `postgresql+pg8000` driver, host `127.0.0.1`, the chosen host port, and
  the matching database, username and password. URL-encode credential components
  where required and follow dotenv quoting rules. No populated URL is provided.

Both blank settings in the example are intentionally unconfigured.
An empty `DATABASE_URL` is not a working connection string; do not leave it blank
for database access. Application Settings, Alembic and integration fixtures use
this URL. They do not construct it from the `POSTGRES_*` variables or automatically
synchronize it when the Compose password changes. Real integration tests also
require separate authorization for the exact dedicated test target; this
development template does not provide that permission.

## Local network boundary

The published PostgreSQL port binds only to IPv4 loopback (`127.0.0.1`).
Host-side clients must use that address and the configured host port.
The mapping does not provide IPv6-only or remote-client access. Shared or external
deployments require separate security and network configuration; do not broaden
this development binding to make them work.

## Existing persistent databases

The named `postgres_data` volume remains mounted at
`/var/lib/postgresql/data`. A new, empty PostgreSQL volume is initialized using
the configured initialization settings. An already initialized volume retains its
stored database and role credentials: changing `POSTGRES_PASSWORD` in `.env` or
Compose does not rotate that role's password. Changing `DATABASE_URL` only changes
the client's connection configuration.

If the configured credentials do not match an existing database, stop and obtain
a separately authorized operational plan from its owner. Do not delete or reset
the volume to resolve authentication. Credential rotation and coordinated client
updates are separate operations; these configuration instructions perform neither.

Editing these files also does not reconfigure an existing running container.
Applying configuration to an existing service requires a separately approved
operation. Keep existing data and authentication state intact until then.
