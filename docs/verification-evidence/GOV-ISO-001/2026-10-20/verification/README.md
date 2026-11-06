# GOV-ISO-001 authorized verification — 2026-10-20

The user explicitly authorized canonical mypy, the five missing native link cases,
exact-candidate full verification, and DB/Alembic verification only against
`localhost:55432/ai_lifecycle_m2_test`. Temporary link resources may be created
and removed only in candidate/workspace/Temp. OS policy, Developer Mode, machine
security changes, elevation without a separate grant, destructive migration opt-in,
DB provisioning/reset/upgrade/downgrade/stamp, staging, commit and push remain excluded.
The user explicitly required stopping on a new implementation defect before repair.
SECURITY HOLD ACTIVE.

## Result and stop

**Verification FAIL; stopped on a newly exposed canonical mypy defect.**
No implementation repair was performed. No full runner or DB connection followed
the failure. This is verification evidence, not an independent review verdict,
human acceptance or canonical completion.

| Check | Result |
| --- | --- |
| Startup governance checker | PASS / exit 0, with the five existing compatibility warnings; executed in this session before verification |
| Five exact native symlink/junction tests | SKIPPED: all five; pytest exit 0, 5 skipped in 4.88 seconds; this does not satisfy mandatory native coverage |
| `uv run --no-sync mypy src migrations tests` | FAIL / exit 1; 5 errors in 1 file, checked 94 source files |
| Exact-candidate preparation/full verification | NOT PREPARED / NOT RUN; selection gap identified before the mypy stop |
| DB/Alembic verification | NOT RUN; authorized target recorded, no connection or revision observation |
| Destructive migration scenario | NOT RUN; no opt-in granted or supplied |

Mypy diagnostics in `tests/unit/test_exact_candidate.py`:
four `attr-defined` errors at line 16 because `test_git_whitespace` does not
explicitly export `RECORD`, `SUBJECT`, `git`, or `write`; one `arg-type`
error at line 169 because `Path` receives `str | None`.
The failure requires a separately authorized bounded remediation before re-verification.
No retry of canonical mypy was performed.

The native cases executed were:

- `tests/unit/test_agent_state.py::test_symlink_escape`
- `tests/unit/test_git_whitespace.py::test_worktree_symlink_and_directory_rejected`
- `tests/unit/test_git_whitespace.py::test_actual_worktree_junction_rejected`
- `tests/unit/test_review_snapshot.py::test_actual_archive_junction_rejected`
- `tests/unit/test_review_snapshot.py::test_actual_archive_symlink_rejected`

Their recorded reasons report unavailable symlink/junction creation in the current
execution context. No claim is made about availability in a different context.
No OS/security policy or elevation was used to bypass those skips.

## Candidate and DB identity

These commands verified the current mixed working tree, not a materialized exact
candidate. [baseline.json](baseline.json) and each check record retain a sorted
per-path raw-byte manifest, full HEAD, raw index hash, semantic index hash and
staged-patch hash before/after execution. HEAD is
`d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`.
The raw index SHA-256 is
`304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a`;
semantic `git ls-files --stage -z` SHA-256 is
`eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0`.

The standard helper selects the source index, which still lacks the untracked
candidate helper/test and the unstaged runner changes just reviewed. An explicit
question about a disposable source/index selecting the reviewed GOV-ISO-001 bytes
over the staged base was raised; no such source/index was constructed in this run.
No exact candidate identity/manifest exists for this stopped attempt, and no
working-tree manifest is represented as one.

Authorized DB endpoint: `localhost:55432/ai_lifecycle_m2_test`.
Read-only configuration inspection found no configured `DATABASE_URL` and no
`AI_LIFECYCLE_M2_SERVER_ADDRESS`; effective default APP_ENV was development.
No credentials were printed or recorded. Actual DB/server identity and Alembic
current revision are **UNOBSERVED**, because verification stopped before connection.
No destructive migration opt-in was present or supplied.

## Retained raw evidence and preservation

[canonical-mypy.json](canonical-mypy.json) and [native-links.json](native-links.json)
retain exact argument arrays, cwd, start/end UTC timestamps, exits, input manifests
and stdout/stderr artifact hashes. The paired `.stdout.gz` and `.stderr.gz`
files are lossless gzip containers with mtime zero; decompression recovers the
original raw bytes, including CRLF. Empty stderr is retained. The launcher used
the existing uv environment, `--no-sync`, process-local workspace TEMP/TMP,
`UV_CACHE_DIR` and disabled bytecode writes; no package installation occurred.
Synthetic fixtures lived under the task-owned workspace temporary directory.

Two initial launcher bootstrap attempts failed before verification dispatch due
to an incorrect parent-directory calculation in the temporary evidence harness.
That harness-only path was corrected before baseline capture and test execution;
the implementation under verification was untouched.

[launcher.py.gz](launcher.py.gz) preserves the execution recipe.
[preservation.json](preservation.json) and [SHA256SUMS.txt](SHA256SUMS.txt) retain
final source/index comparison and evidence hashes. Only this new evidence bundle,
the active ExecPlan and current handoff are authorized output changes.
Prior review records/archives and implementation sources/tests remain preserved.

The [2026-10-20 review](../../../../reviews/governance-GOV-ISO-001/gov-iso-001-2026-10-20-r01.md)
remains immutable FAIL: R01 closure is recorded, R02 remains open.
Next: report the five mypy errors for remediation authorization; retain native
coverage and candidate-selection/DB configuration gaps for later verification.
No VERIFIED/DONE, PUB-V01 advancement, acceptance or publication follows.
