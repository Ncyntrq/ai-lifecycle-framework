# GOV-ISO-001 — resumed DB preflight, 2026-10-20

Result: **BLOCKED at Docker engine prerequisite; full verification NOT RUN.**
The user authorized exact-target DB preflight and the exact-candidate full runner,
with migration opt-in unset, no secret output, no implementation repair and no
canonical Git/index changes. SECURITY HOLD ACTIVE.

## Observed results

| Check | Result |
| --- | --- |
| Retained native-admin bundle | All 16 listed SHA-256 entries valid; exactly five required test cases PASS; no skipped/error/failure cases |
| Binding to current candidate | PASS: same manifest, candidate files and canonical/candidate Git identities |
| Fresh canonical governance | PASS/0; five historical compatibility warnings |
| Fresh exact-candidate preflight | PASS/0; isolated bytecode namespace remains empty |
| Docker version/server probe | FAIL/1, 2026-10-20 13:30:52 UTC / 20:30:52 Asia/Bangkok |
| Container/TCP/DB identity/revision | NOT RUN after Docker failure |
| Exact-candidate full runner | NOT RUN; process-scoped Bypass not invoked |
| Verification-time preservation | PASS: 399 existing canonical files and 315 candidate files; both Git identities and manifest unchanged |

Docker command: `docker version --format {{.Server.Version}}`.
Raw stdout is one LF byte. Raw stderr:

```text
failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
```

Classification: an environment endpoint is unavailable in this execution context.
The observation does not prove that Docker Desktop is stopped elsewhere, identify
an ACL/security cause, or establish PostgreSQL health. The user's earlier health
report is not substituted for a fresh server observation. No DB revision is
claimed. Native coverage is established by the separate Administrator execution,
not by this agent running elevated.

## Evidence and safety

`run.py` is the exact diagnostic harness used. `*.command.json` records argument
arrays, cwd, timestamps, native exits, bytecode isolation and stream hashes.
`*.stdout.bin` and `*.stderr.bin` preserve captured bytes without PowerShell
text re-encoding. `preflight.inventory.json`, `exact-manifest.json`,
`candidate-identity.json`, `before.json`, `after.json`, `preservation.json` and
`native-evidence-validation.json` bind the result to the retained candidate.
`SHA256SUMS.txt` covers the final retained files.

Every child had `AI_LIFECYCLE_M2_MIGRATION_OPT_IN` and
`AI_LIFECYCLE_M2_CREATED_THIS_RUN` removed from its environment. Execution stopped
before credential retrieval, DB configuration or connection; no URL/password
value was printed or saved. The prepared DB/full-run branches in the retained
harness are unexecuted code, not evidence of those operations.

The harness's own shell wrapper returned exit 1; its `outcome.json` records the
diagnostic BLOCKED state, and the Docker subprocess's authoritative native exit
is 1. No implementation, dependency, DB or policy change was made.
The plan and current handoff were updated after verification-time preservation;
`handoff-preservation.json` accounts separately for those two documentation edits.
No stage, commit or push occurred.

Next: use an authorized context with access to the existing Docker engine and
repeat actual DB/server/revision preflight. Only after that PASS may the existing
conditional full-run grant be exercised. No repair or automatic retry occurred.
