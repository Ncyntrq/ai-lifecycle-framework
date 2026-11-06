# GOV-ISO-001 environment-unblock probes — 2026-10-20 (Asia/Bangkok)

**BLOCKED; GOVISO-R02 remains OPEN.** The latest human grant allows minimal real
native probes and DB verification only on `localhost:55432/ai_lifecycle_m2_test`.
Full verification using process-scoped `powershell.exe -NoProfile -ExecutionPolicy
Bypass ...` requires five native PASS results, DB preflight PASS and no new defect.
Neither prerequisite passed; full verification and Bypass were **not invoked**.
No canonical mypy rerun, implementation repair, persistent policy/ACL/security
change, elevation, Developer Mode, DB setup/migration/destructive opt-in, staging,
commit or push occurred. SECURITY HOLD ACTIVE.

## Executed results

| Exact native case | Actual operation result |
| --- | --- |
| `test_agent_state.py::test_symlink_escape` | Directory symlink: `builtins.OSError`, WinError 1314, errno 22 |
| `test_git_whitespace.py::test_worktree_symlink_and_directory_rejected` | File symlink: `builtins.OSError`, WinError 1314, errno 22; preceding ordinary-directory assertion passed |
| `test_git_whitespace.py::test_actual_worktree_junction_rejected` | `cmd /c mklink /J`: exit 1, stdout empty, stderr `Access is denied.\r\n` |
| `test_review_snapshot.py::test_actual_archive_junction_rejected` | `cmd /c mklink /J`: exit 1, stdout empty, stderr `Access is denied.\r\n` |
| `test_review_snapshot.py::test_actual_archive_symlink_rejected` | Directory symlink: `builtins.OSError`, WinError 1314, errno 22 |

All three subject symlink messages report `A required privilege is not held by the
client`, with exact source/destination paths retained in [native-details.json](native-details.json).
Junction stderr proves access denial; it does not identify which ACL or security
component caused it. Pytest result: **5 skipped in 4.83s, exit 0**. No native
rejection assertion after link creation was reached. These results do not close
coverage. Pytest's ancillary `current` symlink attempts also failed and are recorded
separately; [outcome.json](outcome.json) identifies the five subject event indices.

The diagnostic wrappers call the original `Path.symlink_to` and `subprocess.run`,
return their original results and re-raise the original exceptions. They do not
replace native operations with mocks, alter the tests or change skip expectations.
The five existing tests run from the exact candidate with task-owned workspace
fixtures. Failed fixtures are retained; no original candidate directory is deleted.

[database-details.json](database-details.json) records:

- Docker server probe exit 1: `dockerDesktopLinuxEngine` named pipe not found.
  Raw stdout/stderr bytes are also retained as base64.
- TCP to localhost:55432: `PermissionError`, WinError 10013, errno 13,
  `An attempt was made to access a socket in a way forbidden by its access permissions`.
  This is not proof that PostgreSQL itself is stopped.
- Candidate-process `DATABASE_URL`, `APP_ENV`, `AI_LIFECYCLE_TEST_DATABASE_TARGET`
  and `AI_LIFECYCLE_M2_SERVER_ADDRESS` absent. Settings had no database URL and an
  implicit development environment. No destructive migration opt-in was present.
- DB preflight **BLOCKED / exit 2**. No PostgreSQL connection or revision query
  attempted; actual revision is unobserved. No credentials guessed or emitted.

Startup and final governance checker PASS/0, with the five existing compatibility warnings.
The previous canonical mypy PASS on 94 files remains historical evidence in the
[typing-remediation bundle](../typing-remediation/README.md), not a new result.

## Binding, raw logs and preservation

[checks.json](checks.json) lists command arrays, cwd, timestamps, native exit codes,
environment overrides and raw-log hashes. Gzip files decompress to original bytes;
[SHA256SUMS.txt](SHA256SUMS.txt) binds this evidence bundle except itself.
The probe scripts and pre-operation baseline are retained for reproducibility.
Safety-variable values that could contain credentials are not emitted.

Retained candidate: HEAD `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`,
tree `884c1da899db8baf73bcb28383dbdcfa28250204`, 315 selected files,
manifest SHA-256 `659e2ce8ce19293050cc4b26825d128c3ef1641aeb3313faea83dcd517e0b740`.
The existing manifest bytes are copied losslessly, not reconstructed or rebound.
[preservation.json](preservation.json) compares original canonical files and
HEAD/raw index/semantic index/staged patch, plus selected candidate bytes/index,
against the captured baseline. Only current handoff and ExecPlan gain this
authorized grant/result entry; original source/tests/review/archive/evidence remain
unchanged. This is not a full runner before/after certification or independent review.

Next requires an authorized environment able to create the real links and access
the existing exact DB target with complete safety settings. No automatic retry,
privilege change or DB provisioning is performed. Once all prerequisite checks
actually PASS, the conditional exact-run grant can be exercised; R02 still needs
independent review of final evidence, human acceptance and authorized completion.
