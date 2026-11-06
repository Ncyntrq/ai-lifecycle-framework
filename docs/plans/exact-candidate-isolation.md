# GOV-ISO-001 — Exact candidate materialization and diagnostic isolation

## Human acceptance and completion - 2026-10-23 (Asia/Bangkok)

[Accepted review / canonical completion](../reviews/governance-GOV-ISO-001/gov-iso-001-2026-10-23-r01.md)

**GOV-ISO-001 DONE; implementation IMPLEMENTED; verification PASS;
independent review PASS; human acceptance RECEIVED; completion RECORDED.
GOVISO-R01 and GOVISO-R02 CLOSED.**

The human explicitly stated "Human acceptance: GOV-ISO-001 được chấp nhận.",
authorized GOV-ISO-001 DONE and its corresponding handoff, requested governance
and preservation checks, excluded staging/commit/push, and retained SECURITY HOLD.
This acceptance/completion entry supersedes the pending/open statements in the
historical entries below for current GOV-ISO-001 state only.

Acceptance binds to independent review `gov-iso-001-2026-10-23-r01`:
PASS with no remaining findings; record SHA-256
`f62fa99ca88418638fdd0f655a7b95f7a3d39bd54ae9aa814a0d7767d26c0ae8`;
v2 archive SHA-256
`e06b06ee3599e802ccb765ef62e5a647f0f35ac6c9c87fd190c184fc968c5221`.
Before completion edits, all 418 archived subjects other than the two previously
authorized closure handoffs matched live bytes. Those two additive closure
entries were already validated by governance against the retained archive.

The reviewed full run `verify-20261023T032645Z-944b943bf665` completed with exit 0
on the exact 461-file candidate: manifest SHA-256
`97760455ae93813a7c53fdc05efc96a7ca05cf68064f00d2d892c50beafac095`,
tree `271b537328894fddc3f99700716b94030f3bbe77`.
Its 12 command records PASS; pytest 1081 passed, five required native link cases
PASS, and the sole destructive migration roundtrip skip is explicitly outside
the authorized execution scope. Preflight/postflight, DB/revision/metadata,
Mypy/Ruff, both whitespace policy gates and preservation PASS.
The independent review confirms ISO-AC1-5 and the verification/review portions
of ISO-AC6; this explicit human acceptance and authorized recording complete
ISO-AC6. These are retained execution results, not acceptance-time reruns.

Acceptance-time governance preflight PASS/exit 0 with the five existing legacy
compatibility warnings. Preservation baseline covers 1365 canonical files,
HEAD/raw index/logical index/staged patch, immutable review/archive/evidence,
and all 461 selected candidate files plus its manifest/index. Only this plan and
docs/current.md receive additive completion entries; their old bytes remain
intact. Final governance and preservation checks are reported by this recording
operation after the edits. No application tests/full verification were rerun.

Historical FAIL reviews, bindings, evidence and candidate bytes remain unchanged.
These completion entries postdate the accepted snapshot and do not change its
identity or represent a freshly verified publication candidate. Acceptance of
GOV-ISO-001 does not advance PUB-V01, accept a product checkpoint, authorize
another task or release SECURITY HOLD.

Next action: consult the publication remediation taskboard for its remaining
prerequisites and obtain the relevant operation authority before further work.
No staging, commit or push is authorized or performed. SECURITY HOLD ACTIVE.


## Updated independent PASS and GOVISO-R02 closure - 2026-10-23 (Asia/Bangkok)

[Updated review record](../reviews/governance-GOV-ISO-001/gov-iso-001-2026-10-23-r01.md)

The human explicitly authorized recording the updated PASS verdict and closing
GOVISO-R02 while preserving all previous reviews and immutable evidence.
The new independent review record confirms **PASS; GOVISO-R02 CLOSED at the
reviewer-confirmed evidence level; no remaining findings in the reviewed scope**.
GOVISO-R01 remains closed. This supersedes the earlier R02-open handoffs below
for current finding status only; historical FAIL verdicts and evidence remain intact.

The corrected review authenticates full run
`verify-20261023T032645Z-944b943bf665` on the 461-file exact candidate:
manifest `97760455ae93813a7c53fdc05efc96a7ca05cf68064f00d2d892c50beafac095`,
tree `271b537328894fddc3f99700716b94030f3bbe77`.
Full runner COMPLETED/exit 0, all 12 command records PASS, 1081 pytest cases PASS,
five required native link cases PASS, and only the explicitly excluded destructive
migration roundtrip SKIPPED. All 284 current overlay paths and 177 staged-base
paths match the selected subject. Preflight/postflight, DB/revision/metadata,
whitespace policy and preservation PASS; all 137 inspected artifact hashes match.
This is inspected existing execution evidence, not a rerun during recording.

The v2 record and complete 420-subject archive finalized after draft QA, capture
and governance integrity PASS/exit 0. Only then were these additive closure
handoffs written. They postdate the reviewed candidate and do not retroactively
change its identity or historical results. Old record/archive bytes stay intact.

Record SHA-256: `f62fa99ca88418638fdd0f655a7b95f7a3d39bd54ae9aa814a0d7767d26c0ae8`.
Archive SHA-256: `e06b06ee3599e802ccb765ef62e5a647f0f35ac6c9c87fd190c184fc968c5221`.

Human acceptance of GOV-ISO-001 and authorized DONE recording remain pending.
Next: human acceptance for this reviewed scope, then separately authorized
completion recording. No stage, commit or push; SECURITY HOLD ACTIVE.


## JUnit testcase-name remediation — 2026-10-22 (Asia/Bangkok)

Direct human grant: "Sửa false positive secret detector tại JUnit testcase@name
theo run đã phân loại. Chưa rerun full verification." This authorizes a bounded
operator-harness repair and offline checks only. No new full-run or DB operation
is performed. GOVISO-R02 remains OPEN; SECURITY HOLD ACTIVE.

The [successor bundle](../verification-evidence/GOV-ISO-001/2026-10-22/junit-name-remediation/README.md)
repairs the finalization false positive from `verify-20261022T081215Z-e6124718f0f5`.
Thirteen exact testcase-name/reference pairs are derived from pinned test source
AST, then revalidated against the candidate before credential access. Only their
reference substrings receive XML attribute provenance. Unknown/changed fields,
whole-token/URL secrets, body/error text, malformed XML and encoded disclosures
remain fail-closed. Original byte scanning and aggregate provenance are unchanged.
Historical XML/logs and the completed runner exit 1 are not rewritten.

Progress: implementation complete; 79 offline regressions PASS, Python embedded
syntax/compile PASS and PowerShell parser PASS. The tests exercise both safe byte
preservation and injected disclosures, including actual finalization with mocked
child exit 0/1. No live credentials, DB/Docker, canonical Mypy, native tests or
full runner were used. Independent review and human acceptance remain separate.

Discovery/decision: the prior aggregate fix did not cover XML testcase@name.
Add only independently source-pinned XML provenance; do not exempt the whole
JUnit artifact. Preserve the accepted GOV-EP-002 typing repair and all historical
artifacts. Its current DONE state does not supply a new full verification result.

Outcome/next action: retain the new repair and preservation evidence. The old
408-file candidate is byte-intact but no longer represents the current full
subject. This bundle retains its old binding to fail closed. Later integration
requires authorized canonical rematerialization and a new binding/harness;
neither is performed by this repair. No ordinary checkout substitution, index
change, staging, commit or push.


Created 2026-10-19 (Asia/Bangkok). This standalone governance task/ExecPlan owns
the canonical specification, state and authorization ledger for **GOV-ISO-001**.
It is separate from product tasks, prior accepted governance tasks and PUB-V01.

## Bounded host-harness secret-detector repair — 2026-10-21

Direct human grant: repair the diagnosed false positive, do not weaken secret
protection, and do not rerun full verification. This is an operator-harness
repair, not product or exact-candidate runner implementation, R02 closure or
independent review. SECURITY HOLD remains ACTIVE.

The latest host run `verify-20261021T053854Z-9f00162371e4` retained read-only SQL
exit 0/PASS, server address 172.19.0.2, internal port 5432 and matching actual/head
revision b62f4e9a730c. Docker was healthy with loopback publication. It stopped
before DB guard/full runner when credential substring matching redacted the
public database-name field. Preservation PASS; raw stdout was redacted. This is
historical evidence, not a new DB probe or completed DB preflight.

The [repair bundle](../verification-evidence/GOV-ISO-001/2026-10-21/secret-detector-remediation/README.md)
keeps the original raw substring protection and adds exact JSON-location/value
provenance for independently known public identifiers, static query command and
unchanged pre-credential snapshot entries. No global word/path allowlist or
word-boundary relaxation. Unknown/changed fields, arbitrary logs, stderr,
whole-token secrets and complete credential URLs remain blocked. Escaped JSON
credential representations are scanned too. Finalization scans before deciding
status and prints only the same filtered bytes saved in result.json.

Verification is restricted to synthetic offline detector/boundary regressions,
Python/PowerShell syntax checks and preservation. The bundle records actual
results, including the initial sandbox-Temp fixture failure. No live credential,
DB or Docker access, native cases, canonical mypy or full runner was executed.
Historical artifacts are immutable. Canonical HEAD/index/staging and existing
candidate bytes must match the captured baseline after this repair.

Updating this plan and current.md changes two of the existing frozen subjects.
The new operator binding refreshes only those two document hashes/sizes, retaining
the original selection, source mechanism and Git pins. The existing candidate
must fail the current-subject check; no rematerialization is executed here.
Next: review the repair, canonical rematerialization for the updated subject,
then fresh authorized DB preflight/full verification. R02 remains OPEN.

## Native-admin evidence and resumed DB preflight — 2026-10-20 (Asia/Bangkok)

**Current result: DB prerequisite BLOCKED; full verification NOT RUN; R02 OPEN.**
The direct human instruction authorizes fresh DB/server identity/revision probes
and exact-candidate full verification under the surviving exact-target and
process-scoped PowerShell Bypass grants, stopping on failure before any repair.
Migration opt-in must remain unset; no DATABASE_URL/password may enter evidence.
The historical native-capability gap below is superseded by the verified
[native-admin bundle](../verification-evidence/GOV-ISO-001/2026-10-20/native-admin-20261020T082024Z-617348db18204f15bfda715f36f3e6e5/result.json):
all 16 listed artifact hashes match, the five exact required tests actually PASS,
and preflight, postflight and preservation PASS. Current canonical/candidate Git
fingerprints and all 315 candidate source hashes match that run's snapshot.

The [resumed verification bundle](../verification-evidence/GOV-ISO-001/2026-10-20/full-20261020T132807Z-ef833663/README.md)
records these newly executed checks:

- Governance PASS/0, with the same five legacy/supplemental-format warnings.
- Exact-candidate preflight PASS/0 with an empty isolated bytecode namespace.
  Candidate tree `884c1da899db8baf73bcb28383dbdcfa28250204`; manifest SHA-256
  `659e2ce8ce19293050cc4b26825d128c3ef1641aeb3313faea83dcd517e0b740`.
- Docker engine probe FAIL/1 at 13:30:52 UTC / 20:30:52 Asia/Bangkok:
  `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.`
  Raw stdout is one LF byte; raw stderr and exit are retained. This establishes
  endpoint unavailability in this execution context, not the daemon's state
  outside it, a particular ACL cause, or a PostgreSQL server failure.
- Stop at the failed prerequisite: container inspection, TCP, credential lookup,
  DB safety configuration, actual DB/server identity/revision, full runner and
  standalone mypy were NOT RUN. No Bypass invocation was needed or attempted.
- Before handoff edits, all 399 pre-existing canonical files, canonical HEAD/raw
  index/logical index/staged patch, candidate equivalents, manifest and all 315
  selected files were unchanged. Only this plan, `docs/current.md` and new
  verification artifacts are authorized handoff changes.

The harness removes `AI_LIFECYCLE_M2_MIGRATION_OPT_IN` and creation proof from
every child environment; no credential value was accessed or persisted before
the stop. No implementation defect was observed or repaired. No elevation,
security/policy change, DB provisioning/migration, stage, commit or push occurred.
Next: make the existing Docker target accessible in an authorized execution
context, then re-probe actual DB/server/revision and run the conditional standard
verification once its prerequisites PASS. No automatic retry was performed.
Independent R02 re-review and human acceptance remain separate; SECURITY HOLD ACTIVE.

## Environment-unblock grant and executed stop — 2026-10-20 (Asia/Bangkok)

**Current state: verification BLOCKED by observed environment failures; R02 OPEN.**
This entry supersedes the earlier mypy-stop/selection-gap next action below.
The [typing-remediation evidence](../verification-evidence/GOV-ISO-001/2026-10-20/typing-remediation/README.md)
already records canonical mypy PASS on 94 files, 32 candidate tests PASS, and a
prepared candidate; those results are not rerun or relabeled here.

The latest direct human grant permits `powershell.exe -NoProfile -ExecutionPolicy
Bypass ...` solely for the full-verification invocation, minimal diagnostics for
the five native cases with original errors/streams retained, and DB probes only
on `localhost:55432/ai_lifecycle_m2_test`. Full verification is conditional on all
five native cases actually PASS, DB preflight PASS and no new implementation defect.
No Set-ExecutionPolicy, persistent policy/registry/Group Policy change, Developer
Mode, elevation, ACL/security change, DB provision/reset/upgrade/downgrade/stamp,
destructive migration opt-in, canonical staging, commit or push is granted.
Stop on environment incapability or a new implementation defect before remediation.

Executed against the retained 315-file candidate, after governance PASS:

- All five required native test bodies reached their real creation operations,
  then SKIPPED; pytest exit 0 is not coverage PASS. Directory/file symlink creation
  in `test_symlink_escape`, `test_worktree_symlink_and_directory_rejected` and
  `test_actual_archive_symlink_rejected` each raised `builtins.OSError`,
  WinError **1314**, errno 22: `A required privilege is not held by the client`.
- `test_actual_worktree_junction_rejected` and
  `test_actual_archive_junction_rejected`: real `cmd /c mklink /J` each returned
  exit **1**, empty stdout, stderr `Access is denied.\r\n`. This proves access
  denial in this context, not a particular ACL/security component. Pytest's own
  ancillary `current` symlink failures are retained separately, not confused with
  the junction commands or the five subject operations.
- DB probe: **BLOCKED / exit 2**. `docker version --format {{.Server.Version}}`
  exited 1 because `dockerDesktopLinuxEngine` named pipe could not be found.
  TCP to localhost:55432 raised `PermissionError`, WinError **10013**. These
  observations do not establish whether PostgreSQL itself is running.
  Candidate-process `DATABASE_URL`, explicit `APP_ENV`, test-target variable and
  expected server address were absent; effective APP_ENV remained the implicit
  development default. No PostgreSQL connection or revision query was attempted;
  actual DB revision remains UNOBSERVED.
- Full runner, process-scoped Bypass and canonical mypy: **NOT RUN this attempt**.
  Both native and DB prerequisite gates failed, so the conditional full-run grant
  was not exercised. No new implementation defect was observed or repaired.

[Durable raw diagnostics and preservation evidence](../verification-evidence/GOV-ISO-001/2026-10-20/environment-unblock/README.md)
retain the transparent probe scripts, actual command exits/streams, exception
types/WinErrors/messages, pytest phase results and original manifest identity.
Candidate tree `884c1da899db8baf73bcb28383dbdcfa28250204`, manifest SHA-256
`659e2ce8ce19293050cc4b26825d128c3ef1641aeb3313faea83dcd517e0b740`;
all 315 selected files matched before probing. The diagnostics delegate to original
native operations and re-raise original exceptions; no mock result substitutes
for a native case. Failed fixtures are retained in a task-owned scratch directory.

Next action requires an authorized execution context with native link capability,
accessible existing Docker/DB target and complete safety configuration. The
process-scoped PowerShell grant already exists, but cannot clear these gates.
After real native PASS and DB preflight PASS, run the standard exact-candidate
contract; its required mypy step remains part of that runner. Do not repeat a
standalone mypy run merely for these environment diagnostics. Independent review
of R02 closure, human acceptance and completion remain separate. SECURITY HOLD ACTIVE.

## State, authority and next action - 2026-10-20 (Asia/Bangkok)

**State: IMPLEMENTED; current verification FAIL; stopped on a new mypy defect.**
The separately recorded [2026-10-20 review](../reviews/governance-GOV-ISO-001/gov-iso-001-2026-10-20-r01.md)
confirms R01 closure on its bound snapshot and retains FAIL with R02 open.
The new human grant authorizes canonical mypy, the five native link cases,
exact-candidate full verification and DB/Alembic only on
`localhost:55432/ai_lifecycle_m2_test`, with temporary link resources confined to
candidate/workspace/Temp. It excludes OS/security policy changes, elevation without
separate authority, destructive migration opt-in, DB provisioning/reset/migration,
staging, commit and push. Stop and report any new implementation defect before fixing.

Executed: canonical mypy FAIL/1, five errors in `test_exact_candidate.py` (four
implicit re-exports at line 16 and nullable Path argument at line 169); five native
symlink/junction cases all SKIPPED in this execution context, pytest exit 0.
No repair or mypy retry was performed. Full verification and DB/Alembic were not
run after the defect. DB/server revision remains unobserved; DATABASE_URL and the
expected server address are unconfigured in the current process/settings.

The current source index lacks the reviewed untracked helper/test and unstaged
runner bytes. A question about a disposable source/index for the reviewed task
bytes over the staged base was raised; no such candidate was constructed.
No exact-candidate manifest or full-run result is claimed for this attempt.
The [durable verification bundle](../verification-evidence/GOV-ISO-001/2026-10-20/verification/README.md)
retains raw logs, command/input manifests, skips, target and preservation evidence.

Next: human authorization for bounded repair of the five mypy diagnostics, then
fresh verification with native coverage and the candidate/DB setup gaps resolved.
This verification grant does not authorize that implementation repair. R02,
human acceptance and completion remain open. SECURITY HOLD ACTIVE.
The authority/pending statements below describe the earlier snapshots only.

## Historical state and authority before 2026-10-20 verification

**State: IMPLEMENTED; GOVISO-R01 remediation implemented with affected checks PASS;
independent re-review PENDING. Review r01 remains FAIL; GOVISO-R02 remains BLOCKED.**
The direct instruction “Sửa theo review. Không chạy full verification nếu contract
vẫn yêu cầu authorization riêng.” authorizes remediation of the recorded
[r01 findings](../reviews/governance-GOV-ISO-001/gov-iso-001-2026-10-19-r01.md).
GOVISO-R01 concerns stale bytecode execution; GOVISO-R02 remains BLOCKED on the
separate full-run/mypy/exact-DB grants and required native link evidence. Independent
re-review must assess the repair; the original FAIL record remains immutable.

All eight readiness elements were
resolved before edits. The direct 2026-10-19 instruction “Làm GOV-ISO-001.” supplies
the previously missing bounded implementation grant.
It authorizes the tooling, disposable regression fixtures, targeted offline checks
and scoped evidence/handoff below. Full verification, renewed canonical mypy and
exact DB authority remain absent; independent review and acceptance remain pending.
No canonical index/staging, branch/worktree change, commit or push is authorized.
SECURITY HOLD ACTIVE. The earlier diagnosis/planning grant below is historical.

The direct human request was to analyze the 2026-10-19 exact-candidate FAIL and
create execution-ready GOV-ISO-001, including raw/index bytes, line-ending/Git
configuration/archive binding and primary versus secondary failure analysis.
The [durable diagnosis](../verification-evidence/GOV-ISO-001/2026-10-19/README.md)
and original hash-verified artifacts supply the evidence. This is specification
readiness, not VERIFIED, APPROVED, DONE or authorization for a new full run.

Next operation: independent re-review of GOVISO-R01 remediation and its evidence;
obtain separate grants before full verification for GOVISO-R02.
The implementation grant does not authorize
a linked Git worktree, branch switch, canonical staging, existing-candidate
overwrite or DB access. Full verification stays BLOCKED at its separate grants.

## Objective and baseline

Make local verification of a selected index/tree use exactly those file bytes,
preserve immutable evidence bindings, isolate cached diagnostics from worktree
conversion/stat reuse, and render diagnostics without changing policy outcomes.
Detect mismatches before tests or DB work start. A Git-clean checkout alone is
not an exact-byte candidate.

Failure baseline: HEAD `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`, staged tree
`174191f1021616395c3ae12b545c8c4c870d39d1`; original VERIFY_EXIT=1;
17 failed/923 passed/4 skipped; worktree binding error and cached cp1252 crash.
The [byte audit](../verification-evidence/GOV-ISO-001/2026-10-19/byte-audit.json)
binds the preserved candidate and canonical inputs. It confirms 171 candidate
EOL-only divergences, nine record-binding mismatches, and unchanged logical tree.
Canonical pre-existing staged work spans 65 paths; unstaged work includes three
handoff/planning documents and `src/ai_lifecycle/workflow/service.py`;
`tests/unit/test_preexecution_diagnostics.py` is untracked. Preserve all of it.
Re-establish the live baseline when implementation is authorized; this evidence
does not freeze or authorize overwriting later user work.

## Authoritative requirements and ownership

Follow [AGENTS.md](../../AGENTS.md), [PLANS](../../.agent/PLANS.md), the
[task execution contract](../agent/task_execution_contract.md#definition-of-ready),
[review contract](../agent/review_contract.md) and
[operational review loop](../agent/review_loop.md).
The adopted [GOV-WS-001 policy](immutable-evidence-whitespace.md) owns admission
rules and raw/policy exit semantics; [GOV-RB-001](review-binding-durability.md)
owns exact-byte archives. Neither policy is weakened by this follow-up.
[PUB-V01](publication-remediation-tasks.md#pub-v01--verify-a-stable-remediated-candidate)
owns final publication-candidate verification and its separate permissions.

Verification tooling owns this change: `scripts/check_git_whitespace.py`,
`scripts/verify.ps1`, a bounded candidate-preparation helper if needed, and their
unit tests in `tests/unit/`. `scripts/check_agent_state.py` archive validation
and `scripts/capture_review_snapshot.py` are compatibility dependencies; do not
relax their hashes or rewrite old evidence. No product module/interface/schema
change or ADR is required. Relevant docs are this plan, the parent publication
plan/taskboard, `docs/current.md` and verification usage in `.agent/PLANS.md`.

## Change boundary and exclusions

Implement only candidate byte transport/preflight, cached diagnostic isolation,
console rendering and regression fixtures for those behaviors. A helper may
create newly owned disposable repositories under a task-specific temporary
directory; refuse pre-existing destinations and preserve failure artifacts.
No recursive cleanup of existing candidates and no automatic canonical staging.
Tests may stage synthetic files only inside their own disposable repositories.

Exclude product code, dependencies, DB schemas/migrations, existing raw logs,
review records/archives/recovery copies, historical verdicts and accepted task
states. No `.gitattributes` policy expansion, persistent Git/user/system config
change, mass normalization, hash rebinding, path allowlists or hidden skip gates.
Do not mask parser/integrity failures or count Unicode handling as finding closure.
No branch/worktree switch, remote setup, publication, CI dispatch, commit or push.

## Behavioral requirements and implementation sequence

1. Capture source HEAD, selected tree/logical index and raw-index fingerprints
   without mutating the source index. Materialize supported regular files from
   selected object bytes using binary writes into a new isolated destination,
   independent of ambient autocrlf/eol. Preserve LF, CRLF, mixed EOL, binary and
   EOF bytes exactly, including historical evidence. Reject unmerged entries,
   unsupported modes/links, unsafe paths and concurrent input drift before
   verification. Use existing gate restrictions as the supported input contract.
   Do not copy unstaged/untracked canonical source into an index-only candidate.
2. Add an explicit exact-candidate preflight to the preparation/verification
   route: compare every selected path's raw hash/size and mode against its blob,
   record missing/extra source inputs and effective conversion/attribute policy,
   and validate archive bindings. Allow runtime/cache files only as explicitly
   documented non-source inputs. Reject unexplained extra verification inputs
   such as pytest configuration or injected source. Bind the executed script,
   tests and source inventory, not only HEAD/tree. Ordinary working-tree verify
   remains available and labeled as such; it is not silently forced to equal the
   index or described as an exact candidate. Recheck fingerprints after execution.
3. Source cached raw whitespace diagnostics from selected object content even
   when a stat-matching worktree has different bytes and Git configuration seen
   by checkout differs from the gate. Prefer an object-to-object comparison or
   an equivalent isolated immutable snapshot; preserve added/modified/deleted
   semantics and selected-checker behavior. Do not refresh/write the real index,
   mutate worktree timestamps, disable integrity checks or accept mismatched
   diagnostic lines. Worktree mode must continue checking actual worktree bytes.
4. Make synthetic whitespace fixtures independent of the outer checkout's EOL
   for ordinary copied helper code. Any intentional normalization is confined to
   disposable synthetic helper generation; tests for actual selected bytes and
   immutable record/subject payloads must retain exact bytes. Add regressions
   proving both modes still reject ordinary source defects and binding corruption.
5. Make human-readable output safe for restrictive encodings (including cp1252
   and ASCII) and redirected PowerShell 5.1 output. JSON stays parseable with
   `ensure_ascii` or equivalent safe transport. Preserve raw diagnostic bytes
   through base64; printable escaping may affect presentation only. The process
   must return the computed 0/1/2 policy exit, including reports containing
   Vietnamese/non-ASCII paths or content. Do not require a global UTF-8 setting.
6. Record commands, per-path byte manifests, configuration origins, native/raw
   versus policy exits and log hashes at execution time. Failures retain useful
   artifacts without secrets. Update this plan and current handoff, then stop at
   independent review. Preserve the original FAIL as historical evidence.

## Acceptance criteria

| ID | Observable required result |
| --- | --- |
| ISO-AC1 | Same selected object set materializes byte-identically with ambient autocrlf true, false and input; mixed/CRLF/binary/EOF payloads and archive record hashes remain exact. A deliberately converted candidate is rejected before tests/DB invocation. |
| ISO-AC2 | Cached mode yields identical diagnostics/classification/exit for the same selected blobs despite modified or stat-matching converted worktree bytes and differing ambient Git configuration. Worktree mode sees its actual divergence. Parser mismatch still fails closed. |
| ISO-AC3 | All existing whitespace tests pass under the supported Windows environment and under simulated checkout EOL variants. Include the 17 historical failures and raw-clean integrity-negative cases; no expectation loosening or blanket exclusions. |
| ISO-AC4 | cp1252, ASCII and UTF-8 subprocess output tests cover policy exits 0, 1 and 2 in text/JSON with non-ASCII data. No UnicodeEncodeError; JSON parses, original bytes round-trip via base64, intended exit survives. |
| ISO-AC5 | Canonical HEAD/raw index/logical index/staged patch and unrelated raw files are unchanged by preparation, diagnostics and tests; concurrent drift and unsupported attributes/filters remain rejected. Existing evidence is never normalized/rebound. |
| ISO-AC6 | Fresh authorized checks are bound to post-change bytes and saved logs/manifests. Required FAIL/SKIPPED remains blocking. Independent reviewer confirms all criteria, human accepts that scope, and authorized canonical completion is recorded separately. |

## Verification route and resource limits

After implementation authority, inspect fixtures and use the verification skill.
First run affected database-independent checks from the repository root:

```powershell
uv run --no-sync pytest tests/unit/test_git_whitespace.py tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py -q --tb=short
uv run --no-sync ruff check scripts tests/unit
uv run --no-sync ruff format --check scripts tests/unit
python scripts/check_agent_state.py
```

Include any newly added candidate-preparation unit test file explicitly in that
pytest invocation. Use only newly owned temporary fixtures; do not operate on
the preserved historical candidate/pytest directories as mutable test fixtures.
The matrix must exercise inherited configuration with process-local overrides
and isolated Git config files, not changes to real system/global config. Exercise
exact stat-match conversion behavior on Windows, not only an ordinary dirty file.
Document platform skips precisely; a required scenario without an equivalent
executed regression blocks closure. Targeted gate probes must preserve raw FAIL
when eligible immutable evidence produces it; expected policy result is assessed
separately. No historical passing run substitutes for new checks.

Final standard runner remains required for VERIFIED/completion:

```powershell
& .\scripts\verify.ps1
```

Run in Windows PowerShell 5.1 only after a separate exact-candidate/full-run grant,
the applicable renewed mypy authority and an explicit existing dedicated DB
target/operation grant under PLANS. Supply the runner's database-target parameter
only for the authorized target; the historical manifest is not that grant. No
DB/Alembic call, migration/reset, package installation or full suite is authorized
by the current planning request. If that grant/resource is missing, finish the
bounded implementation/targeted checks and record full verification BLOCKED;
do not claim VERIFIED or DONE. Do not automatically retry exhausted full checks.

## Review, completion, recovery and risks

An independent reviewer who did not author the fixes must inspect candidate
materialization, cached/worktree selection, all negative cases, rendering and
preservation evidence. Record any authorized review through the existing durable
review convention; this diagnosis itself is not a review verdict. Completion
requires passing applicable checks, no blocking findings, explicit human
acceptance and authorized state recording. Git recording remains separate.

No schema migration or data rollback applies. Preserve the original failed
candidate, raw evidence and canonical work. Recovery from a failed preparation
means retain its manifest/log and stop; a subsequent authorized attempt uses a
new destination, not a reset or repaired historical candidate. The original
candidate-creation command sequence and the Git stat-reuse mechanism remain
untraced; the fix must satisfy the observable byte/isolation contract regardless.

## Definition of Ready mapping

| Element | Resolution |
| --- | --- |
| 1 Objective | Objective and baseline; exact bytes, isolation and reliable exits. |
| 2 Authority | Authoritative requirements and ownership; original FAIL artifacts. |
| 3 Boundary | Change boundary and exclusions; bounded tooling/tests/documents. |
| 4 Behavior | Six implementation requirements and unchanged adopted policies. |
| 5 Preconditions | Separate implementation grant; live baseline; separate full-run/mypy/DB permissions. No unresolved design decision is delegated to implementers. |
| 6 Acceptance | ISO-AC1–6, including negative cases and preservation. |
| 7 Verification | Explicit affected commands, EOL/encoding/stat matrix, full-run gate and skip rules. |
| 8 Closure | Independent review, human acceptance, durable evidence, authorized completion; separate Git authority. |

## Progress

- [x] r01 remediation: isolate every exact-mode process from existing bytecode;
  require effective empty-prefix policy in preflight; execute affected regressions.
- [ ] Independent re-review confirms GOVISO-R01 closure; GOVISO-R02 full-run and
  native-link evidence gates remain open.
- [x] 2026-10-19: authenticate and retain original FAIL log/manifest.
- [x] Compare raw candidate/canonical bytes, index, Git configuration and bindings.
- [x] Diagnose fixture contamination and expose cached error through JSON.
- [x] Specify the bounded follow-up and all eight readiness elements.
- [x] Receive separate implementation authority: “Làm GOV-ISO-001.” (2026-10-19).
- [x] Implement byte transport/preflight, object-only diagnostics and safe rendering.
- [x] Complete executable affected regressions: broad run plus focused repair rerun
  and the full whitespace suite from CRLF helper/test source (see evidence below).
- [ ] Obtain separate grants and execute final full verification.
- [ ] Independent review, human acceptance and authorized completion recording.

## Surprises & Discoveries

Review r01 demonstrated that `-B` still reads timestamp-valid `.pyc` with obsolete
code. The remediation supplies a new empty external prefix before every native
check, including the preflight's imports, with writes disabled. Each namespace is
retained and checked after the command; native exit remains separate from policy
failure when a namespace changes. Prior environment values are restored in finally.
Existing caches are neither deleted nor trusted for exact-mode source execution.

Implementation regression: Git can reuse the stat-matching CRLF working file for
cached diagnostics, and also report a clean worktree diff against its LF index.
A disposable Windows fixture with an old mtime before staging reproduces both;
the gate never changes source timestamps. Both modes now use isolated object
comparisons. The worktree side snapshots actual tracked file bytes, preserving
ordinary `git diff` tracked-file semantics and separate untracked-evidence checks.

The broad run found two new-helper failures: permitted runtime cache growth
changed DiffEnvironment's consulted-path inventory, and Windows Git rejected
the unsafe-name fixture before the helper could inspect it. Preflight now checks
fixed configuration separately while still inspecting/rechecking all currently
consulted attribute paths; actual attributes remain rejected. After proving raw
files equal the selected blobs, binding checks use those selected blobs and do
not ingest the trusted venv/cache as repository source. The unsafe-name fixture
uses a command-local Git path-guard override only inside its disposable index.
The final helper matrix includes negative runtime-attribute coverage. Git's
C-quoted alternate-object path also needs literal UTF-8 rather than JSON Unicode
escapes; a Vietnamese repository-location regression now passes.

Initial test-fixture corrections: review ID stems must remain ASCII even when the
parent directory is Vietnamese; blanket PowerShell Get-Command/Test-Path mocks
interfered with real log hashing. The exact-run harness now supplies a disposable
runtime placeholder and intercepts only native check execution. No schema or
evidence-parser rules were weakened. Sandbox Temp denied the first baseline
write, so task-owned ignored workspace directories hold runtime fixtures/logs.
The preservation manifest explicitly records the two-file index reconstruction
needed for that failed initial write; their startup status had no unstaged edits.

Index/tree identity survives checkout conversion; exact archive bindings do not.
The cached text crash concealed a diagnostic/source mismatch. Raw object-only
diff has 58 findings while cached diagnostics in the converted candidate have
25070; this must not be fixed by broadening immutable-evidence admission.
The shared 2026-10-18 PASS and 2026-10-19 candidate FAIL cover different executed
bytes. Neither overwrites the other or reopens accepted scopes automatically.

## Decision Log

2026-10-19 implementation: the direct “Làm GOV-ISO-001.” instruction grants this
bounded task after readiness resolution. Reuse Candidate/DiffEnvironment/Integrity
without changing archive admission. Construct selected trees in temporary object
stores/indexes and transport a self-contained local pack to a newly owned repo;
never mutate the canonical index or borrow shared mutable objects. The preparation
helper selects the current index, pins the resulting tree and does binary writes.
Verification requires an externally pinned manifest hash, rejects extra source
regardless of Git ignore rules, and records before/after bytes and per-check logs.
Runtime/cache exclusions and Windows mode semantics are documented in PLANS.

2026-10-19 planning decision: preserve original FAIL and all historical bindings;
repair transport, diagnostic isolation and output at their own boundaries.
Use a standalone governance task, with additive publication handoff pointers.
No product architecture change, evidence normalization or policy expansion.
This records the requested specification, not human approval of implementation.

## Verification results

Implementation evidence is retained in the
[implementation verification bundle](../verification-evidence/GOV-ISO-001/2026-10-19/implementation/README.md).
Every recorded full/repair command binds source hashes before/after and retains
its native exit and raw log hash. This is targeted mixed-worktree verification,
not a prepared final-candidate/full-run claim.

- Broad affected invocation: **FAIL/1**, 271 passed, 2 failed, 5 skipped.
  Both failures were in the new helper tests described above; the original
  whitespace, agent-state and review-snapshot suites had no failures.
- Full whitespace suite with actual CRLF copies of ordinary helper/test source:
  **PASS/0**, 141 passed, 2 platform skips. All 17 historically failing cases are
  included. Immutable record/subject payloads were not normalized. This run
  precedes the narrowly scoped runtime/Unicode-root follow-up; the copied
  whitespace fixture logic and ASCII-root object-selection behavior are unchanged.
- Final affected rerun: **PASS/0**, 32 passed / 135 deselected, covering all 24
  helper cases plus generic 58-finding, cached stat-match and CLI/mode regressions.
  This validates the final runtime repair and Vietnamese-root quoting change.
- Final scoped Ruff lint and format checks: **PASS/0**, 22 files formatted.
- Governance and real worktree/cached gate reports are retained with their exact
  run inputs. Initial probes PASS: worktree raw/policy 0/0; cached raw/policy 2/0
  with the original 58 eligible immutable findings. Final handoff probes are
  recorded separately in the bundle, never substituted for a full runner.
- Five broad-run skips are actual symlink/junction creation unavailable in this
  environment (two whitespace, one agent-state, two snapshot cases). Synthetic
  unsupported-index-mode/path and integrity-negative regressions execute, but
  these do not claim the skipped native link operations ran. Retain this coverage
  limitation for independent review and eventual completion.

The final standard runner is **BLOCKED / NOT RUN**:
no exact-candidate/full-run, renewed canonical mypy or exact dedicated DB grant.
PowerShell runner regressions execute only disposable mocked native checks; they
do not run the full suite, type checker, Alembic or connect to a database.

Original full run: FAIL/1; see the durable diagnosis for each historical check.
Planning session: canonical governance PASS/0, authenticated source copies, byte/index
audit, read-only cached/fixture probes and tree-only diff. Documentation QA and
preservation results are in the linked evidence directory's `qa-results.json`.
No pytest/full verification, mypy, database, staging, commit or push in that planning session.

## Outcomes & Retrospective

Bounded implementation and executable targeted verification are delivered. Required
full verification, independent review and human acceptance are pending; GOV-ISO-001
is not VERIFIED or DONE. Final candidate verification/PUB-V01 remains blocked and
SECURITY HOLD remains ACTIVE. Historical diagnosis and original FAIL are preserved.

## r01 bounded remediation evidence — 2026-10-19 (Asia/Bangkok)

Authority: “Sửa theo review. Không chạy full verification nếu contract vẫn yêu cầu
authorization riêng.” The [r01 record](../reviews/governance-GOV-ISO-001/gov-iso-001-2026-10-19-r01.md)
remains immutable FAIL. Readiness and fix scope follow its two actionable findings
and the existing execution/review contracts; no new implementation scope is added.

- GOVISO-R01: `scripts/verify.ps1` creates a distinct empty bytecode prefix for
  each exact-mode check before native process startup, disables writes, restores
  the inherited environment in finally and rejects namespace changes. Logs retain
  native and policy exits separately. `prepare_exact_candidate.py` requires
  matching effective interpreter/inherited prefix, disabled writes, empty external
  unlinked directory, and rechecks the policy at completion. Standalone bare
  preflight without isolation fails closed; arbitrary commands outside the exact
  runner are not certified by preparation or inventory alone.
- `test_exact_candidate.py` executes real equal-size/equal-timestamp obsolete pyc
  for adjacent and ambient caches: control `python -B` returns `obsolete`, while
  the runner's intercepted check executes `selected`; actual before/after preflight
  passes, including with a poisoned checker-import cache. Cache bytes and source
  bytes remain intact; absent/ineffective/populated/internal prefixes fail closed.
  Runner tests also prove a native success becomes policy FAIL/2 on unexpected
  cache writes, suppressing standard checks while retaining postflight.
- Affected run: `uv run --no-sync pytest tests/unit/test_exact_candidate.py -q
  --tb=short`: PASS/0, **31 passed**, no skips. Final additional runner regression
  initially failed due to the fixture searching a shared parent for records
  (3 passed / 1 failed); a 101-character test line also failed Ruff. Both are
  corrected. Final `-k powershell_exact_preflight` rerun: PASS/0, **4 passed,
  28 deselected**. Scoped `ruff check scripts tests/unit` and `ruff format --check
  scripts tests/unit`: PASS/0, 22 files formatted. No production fix changed after
  the 31-test run; the final rerun binds the modified test fixture. These are
  affected checks, not a full final-candidate suite or independent review.
- `python -B scripts/check_agent_state.py`: PASS/0, with five existing compatibility
  warnings; the r01 FAIL record matches its unchanged durable archive after remediation.
- GOVISO-R02: **BLOCKED / NOT RUN**. Full exact-candidate runner, canonical mypy,
  DB/Alembic and the five previously skipped native link cases are not supplied
  by this grant. No full verification was executed; no new permission is inferred
  from the remediation request or successful harness tests.

The [durable remediation bundle](../verification-evidence/GOV-ISO-001/2026-10-19/r01-remediation/README.md)
retains all run outcomes, before/after code manifests, hashes and preservation QA.
Only the helper, runner, its affected unit test, usage guidance, this plan and
current handoff change. Existing records, archives, implementation evidence,
product work and index remain protected. Next: independent re-review for R01;
separate full-run/mypy/exact-DB grants and missing native evidence for R02, then
human acceptance and authorized completion. No VERIFIED/DONE, PUB-V01 advancement,
staging, commit or publication. SECURITY HOLD ACTIVE.
