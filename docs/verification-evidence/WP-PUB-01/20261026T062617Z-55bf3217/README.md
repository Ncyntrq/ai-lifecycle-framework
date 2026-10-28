# WP-PUB-01 / PUB-V01 exact verification — 2026-10-26

Result: **BLOCKED; full verification FAIL / exit 2.** The user authorized exact
candidate creation and necessary full verification, including canonical mypy and
guarded DB tests under the existing contract. Migrations/provision/reset/stamp,
canonical staging/unstaging, commit/push and publication remain excluded.
SECURITY HOLD ACTIVE. This is execution evidence, not independent review or acceptance.

## Candidate and provenance

- Candidate: `E:\source\repos\ai-lifecycle-framework\.tmp\wp-pub01-20261026T062617Z-55bf3217\exact-candidate\repo`.
- [Retained exact manifest](exact-manifest.json), SHA-256
  `d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5`.
- HEAD: `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`;
  selected tree: `652829b7a19bb3598268f44ec1428c9c0fb82fe7`; 474 files.
- [Selection](selection.json) retains all 461 previous GOV-ISO selected paths at
  current raw canonical bytes, plus 13 diagnostic/WP/governance context paths.
  Five existing selected paths changed, including the active Workflow service.
  Execution artifacts remain outside the selected subject.
- Service SHA-256: `dc039e2cfe67d2e3fe607c5d05890a57d18e5dd58c41c55025340fdc9d557e8d`.
- Diagnostic test SHA-256: `5049a47e1dbe5d0082c5d4e015eeaece8cc6e2eafd53862dd6e04058afab0e6f`.
- Runtime: byte copy of the existing canonical `.venv`, with no install/sync;
  interpreter SHA-256 `0b471133e110cfb53a061cad528ce8e517d7b9ac41a0a396c39ad795a487fc14`.
  Source exactness does not certify installed packages.

## Executed results

| Check | Actual result |
| --- | --- |
| Seed and final canonical-helper preparation | PASS / exit 0 |
| Exact full-run preflight and postflight | PASS / exit 0 |
| `uv run --no-sync ruff check .` | PASS / exit 0 |
| `uv run --no-sync ruff format --check .` | PASS / exit 0 |
| `uv run --no-sync mypy src migrations tests` | PASS / exit 0; 96 source files |
| `uv run --no-sync alembic heads` | PASS / exit 0; `b62f4e9a730c` |
| Database target safety | FAIL / exit 2; no verified DB configuration supplied, no connection attempted |
| Alembic current, revision agreement, full pytest, metadata | SKIPPED by the runner's DB safety gate |
| Working-tree whitespace policy | PASS / policy 0, raw Git 0 |
| Cached whitespace policy | PASS / policy 0, raw Git 2; eligible immutable evidence only |
| Full runner overall | FAIL / exit 2; mandatory DB checks missing |
| First offline unit/contract/architecture run | FAIL / exit 1; 916 passed, 5 failed, 5 skipped in 1015.17s |
| Focused environment retry outside sandbox | PASS / exit 0; 8 passed, 3 skipped in 39.14s; required symlink coverage still incomplete |

The unchanged candidate `scripts/verify.ps1` was invoked in Windows PowerShell
5.1 with `-ExactCandidateManifest`, its externally pinned SHA-256, and
`-DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'`.
[Corrected full-run command and exits](ps51-run/full-verification.json),
[stdout](ps51-run/full-verification.stdout.log),
[per-check records](ps51-run/run-d5866c853430445c88d95e569e725b9d/01-Exact-candidate-preflight.json)
and [result](ps51-run/result.json) retain actual evidence. Every native exact-run
check used an empty isolated bytecode namespace; pre/postflight certified the
selected bytes. A separate final inventory follows the offline tests.

## Environment diagnosis and retained failures

The initial full runner failed with exit 1 before Ruff/mypy because a PowerShell
5.1 child inherited PowerShell 7 module directories and could not resolve
`Get-FileHash`. Its [stdout](full-verification.stdout.log),
[command](full-verification.json) and pre/postflight evidence remain unchanged.
The first offline run encountered that same cause in five exact-runner cases;
the failing node IDs/messages remain in [JUnit](offline-pytest.xml) and
[stdout](offline-pytest.stdout.log). The first operator's `result.json` describes
that initial failed attempt; it is not the corrected full-run verdict.

The successor invocation sets child-only `PSModulePath` to Windows PowerShell
5.1's native modules. The [probe](ps51-run/ps51-module-probe.json) passes; no runner
source, function, persistent execution policy or security setting changed.
The [focused retry command](focused-rerun/command.json) reruns all six affected
PowerShell cases, including the earlier passing case, and all five native link
cases. All six PowerShell cases and both junction cases PASS. These results are
separate executions on the same bytes, not a single green 926-case run.

Three cases remain SKIPPED even outside the sandbox:

- `tests/unit/test_agent_state.py::test_symlink_escape`.
- `tests/unit/test_git_whitespace.py::test_worktree_symlink_and_directory_rejected`.
- `tests/unit/test_review_snapshot.py::test_actual_archive_symlink_rejected`.

Their [JUnit evidence](focused-rerun/pytest.xml) records that the platform cannot
create the required symlink. No elevation, Developer Mode, ACL or security-policy
change was attempted. Mandatory native coverage remains incomplete.

## DB admission, preservation and next action

[Admission evidence](db-admission.json) records Docker engine unavailable and
TCP localhost:55432 unreachable. No credentials were accessed; no DATABASE_URL
was supplied to the isolated candidate. The runner therefore rejected configuration
before any connection. No DB test, persistence regression, migration, provisioning,
reset or stamp ran. Read-only heads inspection does not establish actual DB revision.

[Preservation](preservation.json) verifies all 1377 pre-existing canonical files,
HEAD/raw index/logical entries/staged patch and the old candidate's Git, manifest
and all 461 source bytes. Only the four authorized handoff documents change after
the candidate freeze; the final handoff audit records those exact exceptions.
The new candidate and both failed/corrected run logs remain retained.

Handoff QA: governance PASS (26 reviews, five existing compatibility warnings),
exact inventory after focused tests PASS, scoped documentation/link QA PASS,
canonical cached policy PASS, and only the four authorized original documents
changed. The first concurrent QA invocation's worktree gate returned ERROR / 2:
`concurrent HEAD/index/path inventory drift`, because sibling QA commands added
their new output files during its inventory. Its raw Git exit was 0 and integrity
PASS. That failed attempt remains in `final-qa/summary.json`; the separate serialized
`final-qa/worktree-rerun.json` records the final gate with output collected in an
ignored external-to-subject directory and copied here only after completion.

Next: make the existing dedicated DB available, perform guarded server/revision
admission and persistence/full checks, and execute the three mandatory symlink
cases in a context that supports them. The recorded verification authority covers
this bounded work; lack of runtime capability is the current blocker. Preserve
the exact candidate or prepare a new bound candidate if selected source changes.
Then obtain independent re-review of PUB002-R01, separate recording and human
acceptance. PUB-002 remains IMPLEMENTED / full verification BLOCKED; no finding
or publication gate is closed by this evidence.
