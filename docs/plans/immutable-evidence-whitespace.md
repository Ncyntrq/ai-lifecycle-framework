# GOV-WS-001 — Preserve immutable evidence through the whitespace gate

Created 2026-10-17 (Asia/Bangkok). This standalone governance ExecPlan owns the
canonical specification, state and authorization ledger for **GOV-WS-001**.
It is separate from GOV-RB-001, GOV-TYP-001, AUD-02/PUB-001, AUD-03/PUB-002 and
product milestones. Exact task lookup and the latest handoff resolve here.

## Human acceptance and completion — 2026-10-18 (Asia/Bangkok)

**Canonical task state: GOV-WS-001 DONE. Policy ADOPTED; integration and typing
repair IMPLEMENTED; independent review PASS; supplied fresh full verification
PASS; human acceptance RECEIVED; authorized completion RECORDED.** This entry
supersedes all earlier pending/NOT DONE summaries for this task only. Their
historical evidence, verdicts and recorded limitations remain intact.

Direct human acceptance:

> Tôi chấp nhận phần integration sau policy activation, typing repair đã re-review PASS, cùng fresh full-verification evidence hiện tại của GOV-WS-001 và các giới hạn đã được ghi nhận.

Direct completion-recording authority:

> Ghi nhận human acceptance này và chuyển GOV-WS-001 sang DONE nếu contract hiện đã được thỏa mãn đầy đủ.

The human expressly excludes implementation changes, index changes, staging,
commit and push. This acceptance extends the previously accepted r02 policy
scope to the later reviewed integration and typing repair, and accepts the
supplied fresh verification evidence with its disclosed limits. It does not
rewrite or extend any independent review verdict.

### Completion gates and accepted evidence

| Required gate | Evidence and result |
| --- | --- |
| Human policy adoption | Recorded r02-bound adoption on 2026-10-17; remains ADOPTED. |
| Independent integration review | [r03](../reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r03.md) PASS for activation/integration. |
| Independent typing-remediation re-review | [2026-10-18-r01](../reviews/governance-GOV-WS-001/gov-ws-001-2026-10-18-r01.md) PASS; no blocking or non-blocking findings. |
| Applicable full verification | [Fresh supplied run](#fresh-full-verification-recorded--2026-10-18-asiabangkok): Overall PASS, human-reported VERIFY_EXIT=0; mypy 93 source files, pytest 980 passed/4 skipped, Ruff/DB/Alembic and both policy gates PASS. |
| Explicit task acceptance and completion authority | Direct human statements above accept the post-r02 scope, verification and disclosed limits, and authorize evidence-backed DONE recording. |

Accepted re-review record SHA-256:
`c59f7d8d43fc9903615f5ab7852bfb0a941a58cd4dbb82c9f706bf82eba07407`;
complete retained archive SHA-256:
`1cfb0ce8138a58d2a886d31a57d75539fd9b73b6af35d97ddf8e8addbaf3aa13`.
The reviewed test file remains SHA-256
`73075159b87f335081c4b2ff0fcc2a0f2db0e46fecc242b842d52ab6cb9b0f28`.
Before recording, 23 of its 25 retained subjects match live bytes; only this
plan and current.md differ through the separately authorized evidence updates.
No implementation/dependency byte has changed since re-review.

The accepted fresh external log remains raw SHA-256
`b7d1f1192ca55947839ba4218392e0aba15967c73e7cd0335ed70b65f35d7f1c`,
rechecked during this recording. Its exact path, commands, exits, four conditional/
platform skips and execution-binding limits remain in the section below.
The human explicitly accepts those limits; no new actual-symlink or destructive
migration coverage is claimed. Cached raw Git remains FAIL/2 with 58 eligible
immutable-evidence findings under the adopted policy. No required runner gate
failed or was skipped in the supplied run. The earlier full FAIL remains
historical evidence, superseded by the accepted fresh PASS.

All task completion gates are now satisfied for this bounded scope. No additional
implementation or full-verification rerun is required for this documentation-only
recording. Pre-edit governance PASS/0, 16 bindings and the same five existing
legacy/supplemental warnings. Post-write governance also PASS/0, 16 bindings and
the same five warnings. Document QA PASS (UTF-8, newlines, fences and 77 local
links/anchors); raw worktree `git diff --check` PASS/0. Preservation PASS: exactly
the two authorized documents changed, all 191 other baseline files byte-identical,
no new non-ignored files, HEAD/raw index/logical index/staged patch unchanged.
These checks precede only this final evidence-summary addition, followed by a
direct final whitespace/preservation check. Only this plan and current.md change; the 193-file baseline,
HEAD, raw/logical index, staged patch, old records/archives/recovery and unrelated
AUD work are protected. DONE records task completion without Git recording,
publication, product-state changes or changes to other task acceptances.
SECURITY HOLD remains ACTIVE. No further GOV-WS-001 completion gate is pending.

## Fresh full verification recorded — 2026-10-18 (Asia/Bangkok)

**Current state: policy ADOPTED; implementation and typing repair IMPLEMENTED;
independent review PASS; supplied fresh full verification PASS;
human acceptance of the post-r02 integration/remediation scope PENDING; NOT DONE.**
This entry supersedes older pending-review and failed/pending-full-verification
summaries for the current scope; historical records and the earlier failed run
remain unchanged.

Direct human authority: record the supplied fresh full-verification evidence and
transition GOV-WS-001 to DONE if its contract permits. Implementation, index,
staging, commit and push changes are expressly excluded. This is evidence and
conditional completion-recording authority, not explicit acceptance of new bytes.

### Supplied execution evidence

- Source: `C:\Users\Nguyen\AppData\Local\Temp\gov-ws-001-full-verification-20261018-085424.log`.
- Raw SHA-256 verified against the human-supplied digest:
  `b7d1f1192ca55947839ba4218392e0aba15967c73e7cd0335ed70b65f35d7f1c`.
- Size: **48,462 bytes**, UTF-16 with BOM; inspected with BOM-aware decoding.
  The external Temp artifact remains untouched; it is not a durable review archive.
- Log: **Overall PASS**. Human-reported wrapper result: **VERIFY_EXIT=0**.
  The transcript does not contain that wrapper variable; its check table records
  every runner gate PASS/0. No full runner, mypy or DB command was rerun here.
- Ruff lint/format and canonical `uv run --no-sync mypy src migrations tests`:
  **PASS/0**, `Success: no issues found in 93 source files`.
- `uv run --no-sync python -m pytest -q --tb=short`: **PASS/0**,
  **980 passed, 4 skipped in 368.36s**.
- Skips remain disclosed: destructive migration scenario
  `tests/integration/test_preprocessing_migrations.py:387` lacks explicit
  new-disposable-target opt-in; actual symlink creation is unavailable at
  `tests/unit/test_agent_state.py:252`, `tests/unit/test_git_whitespace.py:662`
  and `tests/unit/test_review_snapshot.py:626`. No new migration-roundtrip or
  actual-symlink coverage is claimed. These conditional/platform cases do not
  change the runner's supplied Overall PASS or authorize destructive execution.
- Target safety, Alembic heads/current, migration agreement and metadata check:
  **PASS/0**, dedicated target `localhost:55432/ai_lifecycle_m2_test`, agreed
  revision `b62f4e9a730c`.
- Worktree and index whitespace policy gates: **PASS/0**. Cached raw Git stays
  **FAIL/2 with 58 eligible immutable-evidence findings**, as designed.
- Human reports `HEAD_PRESERVED=True` and `INDEX_PRESERVED=True`; these wrapper
  assertions are absent from the raw transcript and retain human-report provenance.
  The log does not provide a complete execution-time HEAD/index/subject manifest;
  no stronger raw-log revision binding or another execution grant is inferred.

### Review and completion assessment

Independent activation [r03 PASS](../reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r03.md)
is followed by typing-remediation [2026-10-18-r01 PASS](../reviews/governance-GOV-WS-001/gov-ws-001-2026-10-18-r01.md),
with no blocking or non-blocking findings. Before this evidence-only update,
all 25 retained subjects of the latest review matched live hashes and sizes.
The earlier full FAIL is historical; the supplied fresh PASS supersedes it as
the latest reported execution result. No implementation changed in this turn.

The completion contract below requires explicit human task acceptance as well
as independent PASS, verification and authorized recording. Existing acceptance
is explicitly bound to r02; the latest review expressly does not establish
human acceptance of the subsequent integration/remediation bytes. The current
conditional DONE request authorizes recording when gates hold, without waiving
that acceptance requirement. Therefore **DONE is withheld only pending explicit
human acceptance of the latest reviewed integration/remediation scope and its
supplied verification evidence**, including the disclosed coverage/provenance
limits. No further implementation or full-verification rerun is selected here.

Recording preflight governance: **PASS/0**, 16 bindings and five existing
legacy/supplemental warnings. Post-write governance: **PASS/0**, 16 bindings and
the same five warnings; latest review resolves through its unchanged archive.
Offline document QA: **PASS**, UTF-8/final newlines/fences/local targets and
30 local anchors; `git diff --check` **PASS/0**. Preservation: **PASS**, exactly
this plan and current.md changed, all 191 other baseline files byte-identical,
no new non-ignored files; HEAD, raw/logical index and binary staged patch intact.
These checks precede only this final evidence-summary addition, which receives
a final direct whitespace/preservation check. All review records, archives,
recovery, unrelated work and the external raw log remain intact. SECURITY HOLD ACTIVE.

## Failed full verification and bounded typing repair — 2026-10-17 (Asia/Bangkok)

**Current state: policy ADOPTED; activation IMPLEMENTED; typing repair IMPLEMENTED;
scoped verification PASS; independent re-review PENDING; supplied full verification
FAIL; fresh full verification PENDING; NOT DONE.** This entry supersedes the older
integration-review/full-verification-pending summaries only where evidenced below.

Direct human authority: “Ghi nhận failed full-verification evidence này vào
GOV-WS-001, sửa đúng lỗi mypy trong phạm vi task, chạy scoped verification cần thiết,
rồi dừng ở trạng thái chờ re-review/full verification mới. Không thay đổi index,
không stage, commit hay push.” The grant covers this bounded test typing repair,
affected offline checks and plan/handoff evidence. It does not authorize a new
real full runner, canonical whole-repository mypy, database operation or Git write.

The earlier independent [r03 PASS](../reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r03.md)
and its complete archive remain exact historical evidence for their original
activation snapshot. That review did not execute canonical mypy/full verification.
This session now implements the typing fix; a distinct reviewer must assess the
new bytes. No old verdict, binding, archive or acceptance is rewritten or extended.

### Supplied failed full-verification evidence

Provenance: human-supplied external execution log, read and hash-verified during
this recording/remediation turn. The full runner/DB commands in that log were not
executed again by this agent. No full-run grant or exact full-tree revision binding
is inferred from possession of the log. The log identifies the repository and
commands but contains no complete HEAD/index/subject manifest for that execution.

- Raw source: `C:\Users\Nguyen\AppData\Local\Temp\gov-ws-001-full-verification-20261017-223843.log`.
- Exact raw SHA-256 verified:
  `ec0404769cfab9eb619a3d365e7aaab668f0c0c24dfb61d416f1a0249e203c00`.
- Size: **49,404 bytes**, UTF-16 with BOM. Read with BOM-aware decoding; the
  original external log is untouched. This entry retains the checksum and scoped
  findings; the Temp log is an external artifact, not a repository review archive.
- Overall: **FAIL / exit 1**; the table's sole failed check is
  `uv run --no-sync mypy src migrations tests`, **FAIL / exit 1**, one error
  in one file, 93 source files checked.
- Exact diagnostic (path separators normalized for this prose):
  `tests/unit/test_git_whitespace.py:127: error: Argument 3 to "retain" has incompatible type "dict[str, bytes]"; expected "dict[str, bytes | None]" [arg-type]`.
  The log notes that `dict` is invariant in its value type.
- Other recorded gates: Ruff lint/format, Alembic heads/current, target safety,
  revision agreement, full pytest, Alembic metadata and both whitespace policy
  gates **PASS / exit 0**. Revision agreement is `b62f4e9a730c`; the log's
  permitted target is `localhost:55432/ai_lifecycle_m2_test`. These observations
  do not grant another database invocation.
- Full pytest: **980 passed, 4 skipped in 393.34s**. Skips: the destructive
  migration scenario at `tests/integration/test_preprocessing_migrations.py:387`
  lacks new-disposable-target opt-in, and actual symlink creation is unavailable
  at `test_agent_state.py:252`, `test_git_whitespace.py:661`, and
  `test_review_snapshot.py:626`. Preserve these coverage limits.
- Cached raw Git remains **FAIL / exit 2**, with **58 eligible findings**;
  policy admission remains PASS. A raw cached FAIL is not the full-runner's
  failing gate under the adopted policy.

### Repair and locally executed scoped verification

Only `tests/unit/test_git_whitespace.py` changes in code: import
`collections.abc.Mapping` and type the read-only `retain` payload parameter as
`Mapping[str, bytes | None]`. Its implementation only iterates/reads the mapping;
the downstream archive builder already accepts that same interface. Covariance
admits `dict[str, bytes]` without casts, ignores, weaker mypy rules, test deletion
or runtime behavior changes. The caller/fixture bytes and production gate remain
unchanged.

Remediation baseline: `main`, HEAD
`d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`; 191 existing non-ignored files.
Raw index SHA-256:
`ed7fa05fedc5433795c2cfe4cb298fa397ba84629f60fa4a5a790daef97a4cae`.
Logical stage inventory SHA-256:
`5c208ab7c75e4080f9d6f87d3b8a72dbec965de1cd81109c6b738f32c9fc74be`.
The tested file's post-fix raw SHA-256 is
`73075159b87f335081c4b2ff0fcc2a0f2db0e46fecc242b842d52ab6cb9b0f28`
(34,616 bytes). The prior r03 archive retains the original file bytes.

Executed locally in the existing environment, using unchanged strict project
configuration and verified-absent UUID cache/temp paths:

- Pre-edit governance: `python -B scripts/check_agent_state.py`, **PASS / exit 0**,
  15 bindings and five existing legacy/supplemental warnings; r03 matched live.
- RED: `.venv/Scripts/python.exe -B -m mypy --cache-dir .pytest_cache/gov-ws-mypyfix-red-3ead4e9f32af4eb580a0592587a2e5aa tests/unit/test_git_whitespace.py`,
  **FAIL / exit 1**, reproducing the supplied line-127 diagnostic; one source
  file checked. This is executed evidence, separate from the external full log.
- GREEN: the same scoped command with cache
  `.pytest_cache/gov-ws-mypyfix-green-a70755280fec4b4fabe2799770f20158`,
  **PASS / exit 0**, `Success: no issues found in 1 source file`.
- Affected fixture: `.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-ws-mypyfix-test-891ce3de084c451f800d829422a7ed51 tests/unit/test_git_whitespace.py -k generic_58_findings_exact_bytes_and_proof`,
  **PASS / exit 0**, **1 passed, 117 deselected in 6.46s**. Deselected tests
  are outside this targeted run, not newly executed coverage.
- `.venv/Scripts/ruff.exe check --no-cache tests/unit/test_git_whitespace.py` and
  `.venv/Scripts/ruff.exe format --check --no-cache tests/unit/test_git_whitespace.py`,
  **PASS / exit 0** each; all checks passed, one file already formatted.
- Post-handoff governance JSON checker: **PASS / exit 0**, 15 bindings and the
  same five legacy/supplemental warnings. r03 resolves through its unchanged
  complete archive, SHA-256
  `594f2446b78d0c7c7cd3c12107ff349ef4196bf065a56def22077da1ec6361b1`.
- Real cached policy probe: **PASS / exit 0**, 12 snapshots, all 58 findings
  eligible, raw **FAIL / exit 2**; exact raw stdout SHA-256 remains
  `832f7c4028ca36bbbe15fb9cab2205384f0fe3274f31b5627a7d1a7282b3f034`.
  Worktree probe: **PASS / exit 0**, raw exit 0, no findings, 15 snapshots.
- Markdown UTF-8/final-newline/fence/local-target-and-anchor QA: **PASS / exit 0**,
  70 local links checked across this plan and current.md.
- Preservation: **PASS**, 188 of 191 prior files byte-identical, exactly the
  authorized test/plan/current.md changed, no new non-ignored file. HEAD/main,
  raw/logical index and binary staged patch are unchanged. All prior records,
  archives, recovery bytes, unrelated AUD work and the supplied raw log are intact.

These probes precede only this evidence-summary replacement and its final direct
QA/preservation check; tested code and all retained evidence are unchanged afterward.
No full-runner, canonical mypy or DB rerun is claimed by this remediation.

Next gate: independent re-review of this exact typing/evidence delta, followed by
fresh full verification under explicit exact invocation/resource authority.
Scoped PASS does not replace the supplied full FAIL or mark the task VERIFIED/DONE.
Stop at that gate. SECURITY HOLD ACTIVE; no publication authorized.

## Adopted-policy integration — 2026-10-17 (Asia/Bangkok)

Direct human continuation: **“Tiếp tục GOV-WS-001 sau khi policy đã được human-accepted.”**
The canonical adoption below and independent r02 PASS resolve the prerequisite;
this new instruction authorizes the remaining bounded runner/convention integration
and affected offline checks. All eight readiness elements remain specified by this
plan. It does not supply an exact full-runner/mypy/database invocation/target grant,
Git recording permission or acceptance of newly changed integration bytes.

**Policy remains ADOPTED; activation IMPLEMENTED; integration review PENDING;
full verification BLOCKED; NOT DONE.** This section supersedes the earlier
integration-authorization-pending statements for this bounded continuation.

The standard PowerShell runner now requires both worktree and cached policy gates
by default and aggregates their exit codes. Raw Git diagnostics/native exits remain
visible through the CLI. The former proposal switch and separate unguarded raw-diff
calls are removed, so attributes/filters cannot bypass the reviewed gate's environment
admission. All other checks, first-nonzero exit behavior and database guards remain
unchanged. The CLI's proposal-only labels become neutral immutable-evidence labels;
its schema, classification, proof, environment and drift logic are unchanged.
A successful execution still cannot establish human adoption or task authority.

PLANS, review contract/loop and storage conventions now describe the adopted gate
and required draft QA before authorized new capture. Old heading anchors remain
available. Historical acceptance text, review records, archives and recovery bytes
are preserved. Review r02 remains PASS for its own retained snapshot; it is not
claimed to review this new integration delta.

Preflight: governance PASS / exit 0, 14 bindings and five existing warnings.
The retained r02 record matched exactly; 18/20 reviewed subjects matched live bytes,
with only the documented acceptance edits to this plan and current.md differing.
The fresh 189-file raw preservation inventory is invocation-owned under
`.pytest_cache/gov-ws-activation-20261017/`. HEAD/main and the 41-path stage inventory,
raw index, staged patch and raw cached diagnostic digest match the prior baseline.
No subject or existing index entry was reset, staged or rebound.

### Activation verification

- Existing environment, affected offline pytest selection:
  `tests/unit/test_git_whitespace.py -k 'powershell or cli_and_modes or draft_qa or raw_timeout or real_cli_does_not_invoke'`,
  with `-B -q -rs --tb=short -p no:cacheprovider` and an invocation-owned UUID
  basetemp verified absent before launch: **PASS / exit 0, 22 passed, 96 deselected**.
  The exact command/stdout/stderr are retained in the local invocation directory.
- Ten PowerShell 5.1 mock cases exercise both required modes without an opt-in flag,
  clean and eligible-raw-failure admission, policy exits 1/2/127, first-nonzero
  aggregation, other-check failure and database-safety rejection. Any direct raw
  Git call fails the fixture. Every native tool is mocked; no DB/config/mypy/full
  runner execution is implied. CLI/draft/filter/timeout tests cover changed reporting
  and preserve the reviewed execution boundaries.
- Ruff lint and format check for the gate and its unit tests: PASS / exit 0.
  Candidate probes, final documentation QA and preservation are recorded below.
- Cached policy probe: PASS / exit 0, 12 review snapshots, exactly 58 eligible
  findings in six files. Raw Git remains FAIL / exit 2, with unchanged stdout SHA-256
  `832f7c4028ca36bbbe15fb9cab2205384f0fe3274f31b5627a7d1a7282b3f034`.
  Under the adopted policy this raw diagnostic alone no longer fails whitespace
  admission; it is not a raw PASS or full-runner PASS.
- Final stable worktree policy probe: PASS / exit 0, raw exit 0, no findings,
  14 valid review snapshots. Post-integration governance checker: PASS / exit 0,
  14 bindings and the same five legacy/supplemental warnings.
- Documentation QA: PASS, UTF-8/newlines/fences and **110 local links/anchors**,
  including retained old section anchors. An introduced CR in one new normative
  line was corrected; the probe concurrent with that edit rejected input drift.
  The stable rerun above passed. No immutable evidence byte was normalized.
- Preservation: PASS, **180 of 189 baseline files byte-identical**, exactly nine
  authorized prior files changed, no new non-ignored files. HEAD/main, raw/logical
  index, full staged patch and cached raw diagnostics unchanged; uncached raw
  whitespace PASS. All prior record/archive/recovery and unrelated AUD bytes remain
  exact. These results precede this evidence-only plan update.
- Full standard runner, canonical mypy and database checks: NOT RUN; the exact
  invocation/resource grant is absent. The five prior actual symlink/junction
  coverage gaps remain disclosed and were not claimed as rerun or resolved.

Next: independent assessment of this bounded integration delta and explicit full
verification authority with the exact development/test target and permitted scope.
Then execute the authorized required checks and assess completion under this plan.
Adoption is not a waiver for missing checks; no full VERIFIED/DONE, new review record,
stage, commit, push or publication is asserted. SECURITY HOLD remains ACTIVE.

## Human acceptance and policy adoption — 2026-10-17 (Asia/Bangkok)

**Canonical state: IMPLEMENTED; human acceptance RECEIVED; whitespace policy
ADOPTED; full verification BLOCKED; NOT DONE.** Direct human instruction:

> Tôi chấp nhận GOV-WS-001 theo review PASS hiện tại và chấp thuận policy whitespace cho immutable evidence như đặc tả đã review. Ghi nhận human acceptance. Chưa chuyển DONE nếu full verification theo contract vẫn còn thiếu. Không stage, commit hay push.

Acceptance and adoption are bound to
[gov-ws-001-2026-10-17-r02](../reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r02.md),
verdict **PASS**, aggregate reviewed manifest/index identity SHA-256
`989053cd721453dbcd0c36c424c4b36e39c6c3c90baad04e299c2272b6c7bd9a`.
Pre-edit comparison matched all 20 subject hashes/sizes to current bytes. The
retained v2 archive preserves that reviewed snapshot across these additive
acceptance/handoff edits; no record, archive or binding is changed. Re-review r02
closes GOV-WS-R01/R02 for that snapshot; r01 remains immutable FAIL evidence.

The human adopts the narrow immutable-evidence whitespace policy exactly as
reviewed, including selected-candidate integrity, proof eligibility, preserved
raw diagnostics and fail-closed environment checks. This supersedes earlier
adoption/acceptance-pending statements for this scope only. It grants no broader
exception or waiver of other required checks.

This plan's completion contract still requires full applicable verification.
The r02 evidence excludes real standard-runner, canonical mypy and database
execution; five actual symlink/junction cases were skipped. Bounded suite PASS
and earlier GOV-RB/GOV-TYP evidence do not supply this missing verification.
No new code tests, runner, mypy or database execution are claimed by this recording.
GOV-WS-001 therefore remains NOT DONE and is not full VERIFIED.

Adoption does not itself edit runner aggregation. The current runner still
requires both raw gates, with the recorded cached raw FAIL retained. Next:
separately authorize the reviewed runner/convention integration edits and any
exact full-verification invocation/resources under PLANS, execute and record
the required checks, then assess completion through the contract. No integration
or resource grant is inferred from this acceptance-recording instruction.
The existing index and unrelated work remain protected; no stage, commit or push.
SECURITY HOLD ACTIVE; no publication authorized.

## Authorization, state and next operation

The dated grants and pending summaries below are historical, superseded only
where the human acceptance and policy-adoption section above explicitly says so.

### Review remediation — 2026-10-17 (Asia/Bangkok)

Direct human instruction **“Sửa theo review.”** authorizes bounded remediation
of **GOV-WS-R01** and **GOV-WS-R02** from the recorded
[independent FAIL](../reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r01.md).
The reviewer is now an implementer of these fixes; another independent reviewer
must assess the changed subject. The old record/archive and verdict stay immutable.
This grant covers the CLI, its focused tests, this plan and additive current.md
handoff. No runner/policy adoption, full-runner/mypy/DB grant or Git grant follows.

The fix adds a raw-diff environment admission check, rechecked immediately before
execution, afterward and before admission, including the candidate-error fallback.
It refuses repository/index attributes, working attributes in every relevant
ancestor (including ignored files), info/attributes, config includes, explicit
attributes/whitespace/EOL overrides, automatic CRLF conversion and clean/process
filter definitions. These semantics are deliberately unsupported and return error
2; the implementation does not parse arbitrary attributes into a new policy.
Implicit user/system attributes are disabled in the child process, consistent
with selected-candidate isolation. No persistent Git config or attributes change
is made. Config values are fingerprinted, never disclosed in reports.

If environment admission fails, raw diff is not invoked and the report explicitly
marks its result unavailable; it does not fabricate a clean result. Once raw Git
has returned, its native result remains present even if later drift validation
fails. The old unconditional fallback cannot bypass environment admission.
Safe real-candidate raw diagnostics must remain byte-identical to the baseline.

Preservation baseline: 187 working files, HEAD/main and the existing 41-path
index/staged patch, saved under the ignored invocation directory
`.pytest_cache/gov-ws-remediation-20261017-r01/`. The existing v2 GOV-WS archive
already retains the complete reviewed subject before these authorized edits.
Pre-edit governance checker PASS / exit 0: 13 bindings and five existing warnings.

**IMPLEMENTED remediation; bounded checks PASS with platform skips; independent
re-review PENDING.** Initial verification: 24 new regressions reproduced defects
(24 FAIL, exit 1), then passed after the fix (24 PASS, exit 0). The combined
regression run passed 219 tests with five platform skips. A final reporting/error
handling change distinguishes an attempted raw invocation without a returned
result from a pre-execution refusal, and avoids retrying the former; 22 affected
tests passed afterward. Detailed execution evidence is recorded below.
Independent re-review, policy adoption, required full verification and task
acceptance remain pending. The initial implementation handoff below is historical.

### Implementation grant and current handoff — 2026-10-17 (Asia/Bangkok)

Direct human instruction: **“Làm GOV-WS-001.”** Fresh readiness resolution found
all eight elements specified here; this instruction authorizes milestones 1–3,
bounded tooling/policy proposals and offline checks. It does not adopt the policy,
renew a Git grant, authorize full runner/mypy/DB work, or permit publication.
The planning-only instruction below is historical, superseded only within this
implementation boundary. Derived current-stage summaries remain stale; this
canonical plan and observed Git evidence govern this task.

**IMPLEMENTED proposal; executed offline checks PASS with platform skips; independent review/adoption PENDING.**
Independent review, human policy adoption, full verification and task acceptance
remain pending. GOV-WS-001 is not DONE. The mandatory cached raw gate remains FAIL.

Implemented `scripts/check_git_whitespace.py` reads stage-0 objects for cached mode
and snapshots working bytes for worktree mode. Both load the checker from their
selected candidate (including CLI bootstrap, with no live checker import), validate
all review records/archives using its existing strict validators, and retain raw
Git diagnostics. JSON v1 records HEAD/raw-index/logical-index/input/object/tree
fingerprints, native exits and sorted finding/proof references. It rechecks read
inputs, rejects unsupported paths/modes/objects and fails on concurrent drift.
Record, separately anchored archive and retained recovery eligibility is narrow;
ordinary files and mixed findings fail. Existing checker/capture implementations
and their schema/historical behavior were not edited.

`--worktree --draft-record <path>` is a read-only, pre-capture full-text QA route
for a new untracked v2 draft. Staged, retained or reachable historical predecessors
are rejected. No record or payload is formatted. Four convention documents carry
explicitly unadopted proposals. PowerShell 5.1's `-ProposedWhitespaceGate` adds both
proposal checks while preserving both mandatory raw calls and all other checks;
it cannot turn a raw FAIL into overall PASS. After independent review/adoption,
activating replacement gate aggregation needs a separately authorized integration
edit. There is no user-controlled adoption bypass or inferred acceptance.

Preflight preserved 183 tracked/untracked non-ignored files in the invocation-owned
`.pytest_cache/gov-ws-001-preservation-20261017/` raw inventory/copies. HEAD/main,
logical index SHA-256 `5c208ab7c75e4080f9d6f87d3b8a72dbec965de1cd81109c6b738f32c9fc74be`
and raw index SHA-256 `ed7fa05fedc5433795c2cfe4cb298fa397ba84629f60fa4a5a790daef97a4cae`
match the planning baseline. The 41-path staged candidate and mixed AUD hunks
remain protected. Review preservation was validated before shared-document edits;
no capture, rebind or review-record write occurred.


Direct human planning instruction:

> Ghi diagnosis này thành task execution-ready GOV-WS-001 trong repository. Không implement task. Giữ nguyên staged candidate, index, working-tree bytes hiện có và mọi review binding; chỉ thêm/cập nhật planning/handoff cần thiết để task có thể được gọi bằng `Làm GOV-WS-001`.

Planning-time state: **PENDING; specification complete; implementation NOT STARTED.** This grant permits
this new plan and an additive `docs/current.md` handoff only. Existing bodies,
implementation, records, archives, recovery material and the entire index are
protected. No effective exception, policy adoption or implementation grant follows.

Next: **“Làm GOV-WS-001”** resolves this task through the existing governance-task
route in [task routing](../agent/task_routing.md#target-resolution-order). After
fresh preservation/readiness preflight, that future instruction can authorize
the bounded tooling, policy proposals and offline verification below. No further
decomposition is needed. Independent review, human adoption of the proposed policy,
full verification resource grants, Git recording and publication remain separate.

The current raw whitespace gate remains FAIL. Implementation may prepare and test
the proposed replacement gate without treating it as approved policy. Before that
gate is used to admit the real candidate, obtain explicit human policy adoption
after independent review; until then report proposed-gate results separately and
retain the current required-gate failure. A review/acceptance of this proposal must
not be represented as a fresh full-runner PASS. SECURITY HOLD remains ACTIVE.

## Objective and authoritative requirements

Reconcile mandatory whitespace checks with exact-byte evidence preservation.
Provide a reproducible, read-only gate which reports raw Git diagnostics and
admits only narrowly defined immutable-evidence findings after validating their
provenance and exact bytes. Ordinary implementation/docs findings must still fail.

Authorities: [AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
[task execution contract](../agent/task_execution_contract.md),
[review contract](../agent/review_contract.md),
[review loop](../agent/review_loop.md),
[review storage convention](../reviews/README.md), and
[standard runner](../../scripts/verify.ps1). Existing requirements apply until a
separately accepted convention change explicitly supersedes them within scope.
The [GOV-RB plan](review-binding-durability.md) owns durable retention; reuse its
validation guarantees without changing historical evidence or task acceptance.

| Definition-of-Ready element | Resolved by this plan |
| --- | --- |
| 1. Objective | Observable gate behavior above |
| 2. Requirements | Linked contracts, current gate and diagnosis below |
| 3. Scope/exclusions | Exact implementation subjects and preservation boundary |
| 4. Invariants | Eligibility, candidate isolation, failures and reporting below |
| 5. Dependencies/authority | Future implementation grant, preflight and separate policy/verification gates |
| 6. Acceptance | Acceptance matrix and completion criteria |
| 7. Verification | Offline commands, real-candidate probes and resource limits |
| 8. Review/completion | Independent review, policy adoption, full verification and authorized closure |

## Baseline and protected work

Recording-time HEAD/main: `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`.
The index contains the separately authorized 41-path GOV-RB/GOV-TYP candidate:
38 complete files and three partially staged files. Raw `git ls-files --stage -z`
SHA-256: `5c208ab7c75e4080f9d6f87d3b8a72dbec965de1cd81109c6b738f32c9fc74be`.
Raw `.git/index` SHA-256 at planning preflight:
`ed7fa05fedc5433795c2cfe4cb298fa397ba84629f60fa4a5a790daef97a4cae`.
These fingerprints identify the observed baseline, not permission or timeless state.

There are 182 tracked/untracked non-ignored working files. Remaining AUD work is
13 tracked unstaged paths plus untracked `tests/unit/test_preexecution_diagnostics.py`.
Mixed files are `docs/current.md`, `docs/plans/publication-remediation-tasks.md`
and `tests/unit/test_database_target_guard.py`. Preserve the guard's typing-only
index blob SHA-256 `249e839474fc7807497d911b14d370013ad0d7f23521f93d795cb4e4c850086f`
and its seven unstaged AUD-02 formatting hunks. Preserve all source/integration
changes, the four retained record/archive pairs and all 20 recovery files.

GOV-RB-001 and GOV-TYP-001 remain human-accepted/DONE for their recorded scopes.
AUD-02/AUD-03 remain unaccepted; AUD-03 FAIL/PUB002-R01 stays open. This task
does not reopen or extend those acceptances or advance publication/product state.
The derived current-stage summaries are stale; use canonical plans and actual Git.

Before future edits, capture a fresh durable raw-byte inventory, HEAD, branch,
raw index and logical index entries, staged patch and raw whitespace diagnostics.
Use `GIT_OPTIONAL_LOCKS=0` for read-only Git. Preserve review snapshots before
authorized shared-document edits; do not capture/rebind records without a separate
recording grant. Drift requires ownership reconciliation, never reset or overwrite.

## Diagnosis: all six files and 58 findings

The 2026-10-17 read-only diagnosis reran `git diff --cached --check`: **FAIL,
exit 2**, 54 `trailing whitespace` and four `new blank line at EOF` findings.
In the table, `R` means exactly
`docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z`.

| Finding IDs | Exact repository-relative file | Lines | Byte cause |
| --- | --- | --- | --- |
| 1-53 | R/files/docs/current.md | Every line 266-318 inclusive | 53 CR bytes immediately before LF |
| 54 | R/files/docs/reviews/publication-PUB-002/aud03-pub002-2026-10-16-r01.md | 202 | Extra final LF; suffix is LF LF |
| 55 | R/inventory.sha256 | 1 | CR immediately before LF |
| 56 | docs/reviews/governance-GOV-RB-001/gov-rb-001-2026-10-17-r01.md | 301 | Extra final LF; suffix is LF LF |
| 57 | docs/reviews/governance-GOV-TYP-001/gov-typ-001-2026-10-16-r01.md | 250 | Extra final LF; suffix is LF LF |
| 58 | docs/reviews/publication-PUB-002/aud03-pub002-2026-10-16-r01.md | 202 | Extra final LF; suffix is LF LF |

All 54 CR findings have no trailing SP/TAB before CR. The three recovery files
are exact subjects/payloads of both retained GOV-RB r01 and r02. The three original
records match their own archives' `record.path/sha256/size`; GOV-RB r01 and AUD-03
also occur as complete subjects in GOV-RB r02. Each staged blob equals its working
copy. In-memory normalization changes every offending file's hash. Thus every
finding is in immutable evidence/recovery; none is in ordinary implementation,
live handoff, plan or recording-convention documents.

| File, in table order | Raw SHA-256 | Size |
| --- | --- | --- |
| Recovery current.md | d23dc00867f85621cb900e3bc30af2ad85fbae4c3c0d9e7d03d133086269cafc | 51728 |
| Recovery AUD-03 record | 2c505f7a189fa387dd1e3ebdd7cbc9c1bf6659ca12f9ca74bc071c3f2f282039 | 11721 |
| Recovery inventory.sha256 | 86899bfa522ecd59e4f1f8d92f82cfd57706588d91dd5b25a0f9aca9924b848e | 66 |
| GOV-RB r01 record | 719f1edf94002193ba55484c361c4a11532a0003f3f8a674b5680fc656835262 | 19268 |
| GOV-TYP r01 record | 3cbb5b1f7390abed513bedd8a6630a09eb3a167c3fc723e2dabe8dcd375a1cd4 | 12848 |
| AUD-03 record | 2c505f7a189fa387dd1e3ebdd7cbc9c1bf6659ca12f9ca74bc071c3f2f282039 | 11721 |

These are diagnosis fixtures, never a production allowlist. Prior empty-index
whitespace PASS did not scan these then-untracked files. Staging additions made
their full retained contents visible to Git's whitespace check.

### Existing policy has no waiver

PLANS requires both whitespace gates and every required standard-runner step to
pass. `verify.ps1` invokes raw Git at lines 160-161 and propagates native nonzero
exits; it has no immutable-evidence classifier. Review PASS cannot waive a required
check. `check_agent_state.py` validates bindings, not whitespace admission.
Read-only searches of governance contracts, plans, accepted decisions and tooling
found no applicable exception. There is no `.gitattributes` or `.git/info/attributes`;
all six paths have whitespace/text/eol unspecified, `core.whitespace` is unset
and repository `core.autocrlf` is false. Do not alter config to bypass this gate.

## Implementation boundary and exclusions

Allowed subjects under a future implementation grant:

- New `scripts/check_git_whitespace.py` and `tests/unit/test_git_whitespace.py`.
- `scripts/check_agent_state.py`: only reusable read-only candidate/index validation
  needed by the new gate; retain schema, safety, bounds and historical behavior.
- `scripts/verify.ps1`: only whitespace-gate integration and reporting, preserving
  PowerShell 5.1, native exit propagation and every other check/resource boundary.
- `.agent/PLANS.md`, `docs/agent/review_contract.md`, `docs/agent/review_loop.md`
  and `docs/reviews/README.md`: consistent proposed gate/adoption/recording rules.
- Existing `tests/unit/test_agent_state.py` and `tests/unit/test_review_snapshot.py`
  only for affected validator/recording regressions; preserve prior task deltas.
- This plan and additive `docs/current.md` progress/evidence only.

No Core/plugin production, integration, schema/migration, dependency/lock,
pyproject, AGENTS routing, CI, Git attributes/config or acceptance-state edits.
No existing finalized record/archive/recovery write, newline conversion, blanket
formatting, SHA/path whitelist, ignored-rule workaround, index mutation, commit,
stash/restore/revert, branch/worktree change, installation or security change.
Migration/database recovery is not applicable. No database access is authorized.

## Proposed interfaces and behavioral invariants

### Candidate reader and raw diagnostics

Provide read-only CLI modes `--cached` (HEAD to index) and `--worktree` (index to
working tree), exactly one required, plus optional `--json`. Both modes retain the
matching raw Git command's full stdout/stderr and native exit. Preserve raw FAIL;
report a distinct policy result. Do not suppress diagnostics or change Git config.

Load the checker and every record/archive/payload from the selected candidate.
Cached mode uses stage-0 blobs, not live fallback. Worktree mode uses its actual
working bytes and index baseline. Validate modes, paths and all needed local
objects. Reject unmerged entries, unsupported symlinks/junctions, unavailable
objects, unsafe paths and ambiguous filenames. Use argument arrays, no shell
interpolation, external diff/textconv, network/lazy fetch or optional index locks.
Bound reads as in the existing checker. Capture/recheck HEAD, index and all read
inputs; concurrent drift fails instead of combining snapshots.

### Narrow immutable-evidence eligibility

Only CR immediately before LF and extra blank lines at EOF may be classified as
eligible. Other whitespace types and unknown/unparseable diagnostics fail.
Require the entire candidate's review integrity to pass even if raw Git is clean.
For each eligible finding prove the affected bytes belong to one of:

1. A finalized review record under `docs/reviews/`, excluding README/CONVENTIONS,
   with its complete valid retained archive and exact record hash/size match.
2. A complete valid retained archive at its deterministic snapshot path. If that
   archive has findings, its exact raw bytes must additionally be anchored by a
   validated retained subject or matching reachable historical blob; otherwise fail.
3. A recovery copy under `docs/review-snapshot-recovery/<task>/<capture>/files/`,
   or its inventory.json, inventory.sha256 or index-entries.bin. Require an exact
   retained subject/payload match for the artifact, validate inventory digest and
   copy mappings/hash/size where applicable, and reject unsafe/case-aliased paths.

Directory membership or inclusion in any subject manifest alone is insufficient.
Never exempt ordinary source/tests, live docs/plans, README/CONVENTIONS or recovery
helper scripts. No successor may replace predecessor bytes; no cross-source mixing.
Reuse existing strict record/archive/base/provenance validation, including corrupt
archive rejection even when live/history matches. Legacy records without durable
proof retain integrity compatibility but receive no new whitespace exception.
No automatically generated retroactive archive or immutable-evidence rewrite.

Integrity proves consistency, not true authorship, independence or human approval.
Human policy adoption remains an operational gate; do not infer it from a checker,
task state, user-controlled prose, self-consistent hashes or synthetic fixtures.

### Results, runner integration and future recording

JSON schema version 1 must identify candidate mode, HEAD/index/input fingerprints,
raw command/exit/output, and each finding's path, line, type, classification,
reason and record/archive/inventory proof references. Sort output deterministically.
Return 0 only if integrity is valid and all raw findings are eligible (or none);
return 1 for ordinary/ineligible findings and 2 for validation/Git/parser/drift
errors. A mixed eligible/ineligible set fails the gate. Retain nonzero raw exit
in the report even when the proposed policy result passes.

After separately accepted policy adoption, the runner invokes both modes as its
required whitespace gates, reports raw results as diagnostics and uses policy-gate
exits for aggregation. All other required checks and database permission guards
remain unchanged. Raw failure must remain visible rather than being called PASS.
Before adoption, only report the new tool as a proposed gate; do not use it to
claim real-candidate acceptance or erase the current mandatory whitespace FAIL.

Future record authoring checks new record text before finalization, without
automatic formatting. A malformed newly authored draft may be corrected within
recording scope; finalized predecessors and captured historical payloads remain
exact bytes. This gate does not grant capture/recovery/recording authority.

## Milestones and acceptance

1. Establish preservation preflight; reproduce 58 findings and their retained
   proof in memory. Inspect affected tooling/tests before edits.
2. Implement the proposed CLI/readers, strict classification and focused fixtures;
   prepare consistent convention and PowerShell runner integration changes.
3. Execute offline checks and candidate-only probes, preserve the old index and
   protected files, and hand off for independent review with raw FAIL disclosed.
4. Obtain independent review and explicit human adoption of the proposed policy
   before treating its classification as an effective exception. Record adoption
   only under separate authorized evidence scope. Do not self-approve this plan.
5. Obtain any required exact full-verification grants, execute the accepted route,
   complete independent review/recording and human task acceptance, then record DONE
   only with separate completion authority. No automatic stage/commit follows.

Required tests/acceptance outcomes:

| Scenario | Required result |
| --- | --- |
| Valid retained CRLF, mixed LF/CRLF, non-ASCII and extra EOF blank lines | Exact bytes preserved; raw findings retained; proposed gate PASS |
| Current real candidate, unchanged index | All 58 findings classified with proof; six exact evidence files; no real index/worktree write |
| Same findings in source/tests/live docs/README/recovery helper | FAIL even if those files occur in a review manifest |
| One ordinary finding plus eligible evidence findings | Whole gate FAIL |
| Fake/missing/corrupt archive, record hash mismatch, unsafe/case-aliased paths | Validation FAIL; no exemption |
| Legacy evidence without durable proof; unanchored archive findings | FAIL admission without breaking historical integrity semantics |
| Index/live divergence, unmerged index, concurrent HEAD/index/input drift | Correct selected bytes or explicit FAIL; no fallback/mixing |
| Unknown diagnostic, Git error, missing objects or unsupported file mode | Explicit nonzero error |
| Raw Git clean but malformed evidence | Integrity FAIL |
| Both runner modes, clean and failed cases | Native exit/JSON/text consistent; other checks and DB guards unchanged |
| Future draft record versus finalized record/payload | Draft QA enforced; finalized/historical bytes never normalized |

The initial generic fixtures must reproduce the 53 consecutive CRLF lines, one
CRLF inventory line and four EOF findings without hard-coding the six real hashes
into the implementation. Also test renamed/deleted paths and whitespace in safe
filenames, bounded reads and missing files. Synthetic Git writes are permitted
only inside newly created disposable test repositories, never this canonical index.

## Verification route and resource limits

Use checkpoint-verification when implementation reaches testing/review readiness.
After inspecting fixtures, a future implementation grant covers affected offline
tests, lint/format checks and read-only governance/whitespace probes. Example commands
from the repository root, using the existing environment:

```powershell
.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-ws-001-<unique-run> tests/unit/test_git_whitespace.py tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py
.venv/Scripts/ruff.exe check --no-cache scripts tests/unit/test_git_whitespace.py tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py
.venv/Scripts/ruff.exe format --check --no-cache scripts tests/unit/test_git_whitespace.py tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py
python -B scripts/check_agent_state.py
python -B scripts/check_agent_state.py --json
python -B scripts/check_git_whitespace.py --cached --json
python -B scripts/check_git_whitespace.py --worktree --json
git diff --check
git diff --cached --check
```

Replace `<unique-run>` with a verified absent invocation-owned temp path. Platform
symlink/junction inability must be disclosed, not reported as actual coverage.
Exercise PowerShell 5.1 runner wiring with isolated mocked-tool fixtures; never
invoke real DB checks or rely on global ExecutionPolicy changes. Do not run a real
standard runner, canonical mypy or DB from this planning grant. Full verification
still needs separate exact invocation authority and development/test target scope
under PLANS; missing required checks remain BLOCKED. Do not fabricate a full PASS
from the focused suites or historical human-reported GOV-RB/GOV-TYP results.

The real-candidate probe must read its unchanged staged blobs and archives,
independent of mixed working contents, without adding future GOV-WS changes to the
index. Record candidate fingerprints and all raw diagnostics. Recheck raw index,
HEAD, stage inventory, every protected byte and retained evidence after checks.
New implementation changes to currently staged files remain unstaged for later
review; a full combined candidate requires a future separately authorized staging
operation. No current Git grant is renewed by this plan.

## Review, risks and completion requirements

Independent review assesses policy scope, proof eligibility and spoofing limits,
candidate isolation, read-only behavior, strict parsing, coverage and runner exits.
The implementer cannot independently review the resulting work. New records need
separate recording authority and complete durable archives. Preserve every old
verdict; new review/adoption/acceptance records do not change old bindings.

This is a significant verification-policy proposal. The human owns adoption;
independent review assesses the proposal and its executed bounded evidence. Pending
adoption/current raw failures must remain disclosed during that review. No such
review may silently waive other mandatory checks, grant full VERIFIED or mark DONE.
Full applicable verification, independent PASS without blocking findings, explicit
human task acceptance and authorized completion recording precede DONE. If policy
adoption or required verification is refused/missing, report that precise blocker.

Risks: a broad path exclusion would hide normal defects; working-tree proof could
wrongly admit index drift; normalization would destroy provenance; self-consistent
archives cannot prove genuine human approval; runner mocking is not DB verification.
The contract above resolves implementation behavior while leaving actual operation
grants, policy adoption and acceptance to their explicit human boundaries.

## Progress

- [x] Record the supplied full-verification FAIL and repair the isolated retain mapping annotation; scoped mypy/test/Ruff PASS.
- [x] Obtain independent re-review of the typing repair (2026-10-18-r01 PASS) and record supplied fresh full-verification PASS (2026-10-18).

- [x] Activate the adopted policy in the default runner and conventions; 22 affected tests and candidate probes pass.
- [x] Independently assess the integration delta (r03 PASS); record the supplied fresh full-verification PASS.


- [x] Diagnose all 58 findings and prove their exact evidence bindings read-only.
- [x] Record canonical task, eight readiness elements and bounded resume route.
- [x] Receive implementation authority and establish fresh preservation preflight.
- [x] Implement proposal, execute affected checks and hand off independent evidence (platform skips disclosed).
- [x] Obtain initial independent review: FAIL with GOV-WS-R01/R02; preserve its v2 record/archive.
- [x] Complete bounded remediation verification and independent re-review of GOV-WS-R01/R02 (r02 PASS; platform limits retained).
- [x] Obtain explicit human policy adoption after independent review (2026-10-17).
- [x] Record human acceptance of the r02 reviewed scope (2026-10-17).
- [x] Record supplied fresh full-verification PASS and its checksum/provenance/coverage limits.
- [x] Receive explicit human acceptance of the post-r02 reviewed integration/remediation scope, fresh verification and disclosed limits; record GOV-WS-001 DONE (2026-10-18).

## Surprises & Discoveries

2026-10-17 full verification exposed an invariant-dict fixture annotation missed
by the bounded activation review. The raw PowerShell log is UTF-16 with BOM;
checksum verification uses raw bytes and BOM-aware reading, with no normalization.

Review remediation: Git's implicit user attributes are independent of the global
configuration-file switch. Ignored ancestor attributes and index fallback also
affect raw diff. The diagnostics fallback needs the same admission checks as the
normal path, and a blocked raw check must be reported as unavailable, not PASS.

Implementation: a direct live-checker import would violate cached isolation before
candidate selection. The gate therefore has self-contained read-only transport
and loads semantic validators exclusively from selected checker bytes. Tests
exercise a corrupt live checker through the real cached CLI. Concurrent ordinary
worktree changes also require snapshotting all diff inputs, not only review files.
Historical local objects are rechecked as well as current candidate inputs.


The blocker became visible when previously untracked immutable files were staged.
Historical empty-index whitespace PASS and current 58-finding FAIL describe different
Git coverage. Hash-preservation requirements and whitespace requirements both remain
valid; no existing contract explains their conflict. Checker integrity PASS alone
does not resolve it. Existing current-stage prose remains non-authoritative and stale.

## Decision Log

2026-10-17 bounded remediation: use the read-only Mapping interface already
accepted by the archive builder, keep strict typing and runtime fixture behavior,
and stop after scoped checks at independent re-review/new-full-verification pending.

2026-10-17 continuation: activate both reviewed policy modes by default under the
new continuation grant and recorded adoption. Remove unguarded raw calls and the
proposal switch; preserve raw diagnostics within the admitted gate. No full-runner
or database permission is inferred, and r02 remains bound to its original snapshot.


2026-10-17 human acceptance: adopt the immutable-evidence whitespace policy
exactly as reviewed in r02 and accept that reviewed task scope. Preserve the
remaining full-verification gate and current runner behavior; record no DONE,
Git permission or publication permission. The direct instruction is quoted above.

2026-10-17 review remediation: select the recorded finding's fail-closed option.
Reject unsupported attributes/filter/configuration sources before raw execution;
do not normalize bytes, edit repository config, infer policy adoption or waive
the existing cached whitespace failure. Both findings await independent closure.

2026-10-17 implementation: preserve raw gates as mandatory until separate adoption;
add an explicitly diagnostic runner switch now. Reuse selected candidate validators
without changing checker/capture code or old records. Add read-only draft QA before
future capture, with explicit rejection of finalized/staged/historical evidence.


2026-10-17: the human authorized repository task recording only, with the current
staged candidate protected. Use one standalone canonical plan and additive latest
handoff; no routing/tooling modification is needed for exact-ID resolution.
The exception and validation design above is proposed for future implementation
and review, not an accepted policy or active waiver.

## Verification results

Historical read-only diagnosis: raw cached whitespace FAIL / exit 2 / 58 findings;
all six file hash/size and retained-payload comparisons PASS; in-memory normalization
changes all six hashes. Governance checker PASS / exit 0 / 12 bindings and five
known legacy/supplemental warnings. HEAD, raw index and 182 working files were
unchanged through that diagnosis. No product/full-runner/mypy/DB verification ran.

Planning-recording QA is reported separately below after execution. The known
raw cached FAIL is expected to remain byte-identical; do not repair it in this task
recording. No implementation, policy adoption or task acceptance is claimed.

### Planning-recording QA executed — 2026-10-17

- `python -B scripts/check_agent_state.py`: PASS / exit 0 before and after the
  authorized document writes; all 12 bindings resolve, with the same one legacy
  and four supplemental-patch warnings. Record/archive/recovery bytes are unchanged.
- Python stdlib UTF-8, final-newline, fenced-block and local-link/anchor checks:
  PASS / exit 0 across the new plan and new handoff; 10 local links/anchors resolve.
  Direct whitespace QA covers the new untracked plan, which Git diff does not scan.
- `git diff --check`: PASS / exit 0, empty diagnostic output.
- `git diff --cached --check`: FAIL / exit 2 as expected, the same 58 findings.
  Entire diagnostic stdout/stderr SHA-256 remains
  `832f7c4028ca36bbbe15fb9cab2205384f0fe3274f31b5627a7d1a7282b3f034`.
  This is the existing blocker, not a waived or newly passing gate.
- Preservation comparison: PASS. HEAD, raw index, logical index entries and full
  binary staged patch are unchanged. Of 182 preflight files, 181 are byte-identical;
  only the authorized current.md prefix was added, and removing that bounded prefix
  reproduces its complete original bytes/hash. Exactly this plan is newly untracked;
  no old path was deleted. All pre-existing review bindings/evidence remain intact.
- Exact-ID routing QA: the canonical title, authorization ledger and linked latest
  handoff map GOV-WS-001 to this file through existing governance lookup. No routing
  code, current-stage refresh, product mapping or automatic runtime pilot is claimed.

These results precede this evidence-only addition to the new, unbound plan.
No implementation tests, mypy, standard runner or DB operation was executed.

## Planning outcomes (historical)

The diagnosis now has a canonical governance task with bounded implementation,
negative cases, verification and policy-adoption gates. The two accepted tasks
and their staged candidate remain separate from this unimplemented task.
Next operation: a future **“Làm GOV-WS-001”** can authorize the specified proposal
implementation and offline checks; stop at the separate adoption/review/verification
gates above. SECURITY HOLD ACTIVE; no publication authorized.

## Implementation verification — 2026-10-17 (Asia/Bangkok)

All executions below are local/offline under the implementation grant. No full
runner, canonical mypy, database, installation, capture, staging, commit, branch
change or publication was performed. Runner tests execute a disposable copy with
mock native tools only; they are not full verification or database evidence.

- Pre-edit `python scripts/check_agent_state.py`: PASS / exit 0, 12 bindings and
  five existing warnings (one legacy, four supplemental-patch warnings).
- Affected combined regression command:
  `.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-ws-001-tests-02 tests/unit/test_git_whitespace.py tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py`
  PASS / exit 0: **173 passed, 4 skipped**. Existing validator/capture source and
  tests remained unchanged. Later changes were limited to the new gate and its
  tests; the final affected-suite rerun below covers those changes.
- Final new-gate suite:
  `.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-ws-001-tests-06 tests/unit/test_git_whitespace.py`
  PASS / exit 0: **71 passed, 2 skipped**. Covers generic 58-finding preservation,
  records/anchored archives/recovery inventories, ordinary and mixed rejection,
  corrupt/missing/unsafe/case-aliased evidence, both real CLI modes and exits
  0/1/2, selected checker isolation, concurrent input/index/HEAD/history-object
  drift, unsupported modes/objects, byte bounds, Unicode/space filenames,
  renames/deletions, raw-clean integrity failure, draft QA and runner mocks.
- Platform coverage gaps: new-gate actual symlink and junction creation were
  unavailable; existing suites additionally skipped one subject-symlink and two
  archive-symlink/junction tests. Unsupported-mode/path rejection and ordinary
  directory rejection executed, but are not substituted for these actual OS cases.
- Ruff lint and format-check on `scripts` plus the three affected unit-test files:
  PASS / exit 0; all six files formatted. New untracked code/tests also passed
  direct UTF-8/final-newline/trailing-whitespace QA.
- Final cached JSON probe: proposed PASS / exit 0; 12 review snapshots validated;
  exactly **58 eligible findings in six files**. Raw Git remains **FAIL / exit 2**,
  with exact diagnostic stdout SHA-256
  `832f7c4028ca36bbbe15fb9cab2205384f0fe3274f31b5627a7d1a7282b3f034`.
  The unchanged index was used, not a staged combined GOV-WS candidate.
- Post-implementation worktree JSON probe before this evidence/handoff addition:
  proposed PASS / exit 0, raw Git exit 0, no findings, 12 review snapshots valid.
  Governance JSON checker: PASS / exit 0, same 12 bindings/five existing warnings.
  Post-handoff preservation, documentation QA and final probes are recorded below.

Development history: the first new suite reported 51 PASS / one platform SKIP /
one failed CLI fingerprint comparison because the gate source was edited during
that test run. Subsequent stable-source runs passed, including the final suite
above. Initial Ruff line-length findings were corrected only in new files and
rechecked. No failure was waived, and no immutable bytes were normalized.

Local invocation evidence is in
`.pytest_cache/gov-ws-001-preservation-20261017/`: preflight inventory/raw copies,
raw index/logical index/staged patch/diagnostics, final probe JSON and final gate
suite stdout/stderr. These ignored working artifacts are not a review record,
archive, approval or durable repository binding. A future reviewer must identify
the actual combined worktree diff and separately authorize any record capture.

## Outcomes & Retrospective

2026-10-17 typing-repair outcome: supplied full verification remains FAIL evidence;
the exact error was locally reproduced and scoped mypy now passes after a two-line
typing-only fix. r03 remains historical PASS, independent coverage of new bytes is
pending, and no full VERIFIED/DONE or Git permission follows.

2026-10-17 acceptance-recording outcome: r02 PASS closes both findings for its
retained snapshot; human task acceptance and policy adoption are recorded above.
Full verification remains BLOCKED and DONE is withheld. Only this plan and the
additive current handoff are edited; runner integration and Git remain separate.
The earlier outcomes below describe their dated implementation/remediation scope.

Review-remediation outcome: GOV-WS-R01/R02 have implementation and regression
evidence in the CLI/tests, with explicit rejection of unsupported execution
inputs and guarded fallback. Initial combined regression PASS and final focused
PASS are partial offline evidence. The immutable r01 verdict remains FAIL and
both finding closures require an independent re-review of the new bytes.
Only the CLI, its test file, this plan and the additive current handoff changed.
No policy adoption, full verification, task acceptance, staging or commit occurred.

Milestones 1–3 are implemented with executed bounded evidence. The gate admits the
observed immutable whitespace only as a proposal, without rewriting any protected
bytes or changing the current mandatory failure. The CLI bootstrap isolation and
history-object recheck cases strengthen the originally specified candidate boundary.
The four convention additions preserve their prior bodies exactly; current.md is
additive, and all pre-existing staged/AUD/evidence content remains protected.

Next operation: **independent review of GOV-WS-001's actual unstaged/new-file
proposal**, followed by explicit human policy adoption if acceptable. Full required
verification needs its own exact grants; real symlink/junction coverage remains
unproven in this environment. Adoption does not itself supply full-runner PASS,
task acceptance, DONE, staging or commit authority. No derived pointer, product
state, GOV-RB/GOV-TYP acceptance or AUD-03 FAIL finding was changed.
**SECURITY HOLD ACTIVE; no publication authorized.**

### Post-handoff QA

- Governance JSON checker PASS / exit 0 after the handoff: all 12 bindings and
  the same five warnings. Worktree proposed gate PASS / exit 0, raw Git exit 0,
  no findings and 12 valid review snapshots. These probes precede this evidence-only
  paragraph and a return-type annotation in the new test helper (no behavior change).
- Preservation PASS: **176 pre-existing files byte-identical**, seven prior files
  changed only within the authorized scope, and exactly two new code/test files.
  All finalized records, archives, recovery payloads and unrelated AUD work remain
  exact bytes. The four convention bodies remain exact prefixes, and removing the
  bounded current.md insertion reproduces its original bytes.
- HEAD/main, raw index, logical stage inventory and binary staged patch are
  unchanged. Raw cached diagnostics remain byte-identical FAIL / exit 2; raw
  uncached whitespace PASS / exit 0. No index mutation was performed.
- Markdown UTF-8, final newline, fence pairing and local targets/anchors PASS:
  **102 local links checked** across the six affected Markdown documents.
- No new grant, approval, independent review or completion transition follows from
  this verification. Required full verification and actual OS-link coverage remain
  pending as stated above.

## Review-remediation verification — 2026-10-17 (Asia/Bangkok)

The direct remediation grant covers these local/offline checks. The full runner,
canonical mypy and database checks remain unexecuted under the existing resource
limits. No dependency installation, review capture/rebinding or Git mutation ran.
All synthetic Git/configuration writes occurred only in disposable test repositories.

- RED: `.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-ws-remediation-red-01 tests/unit/test_git_whitespace.py -k 'attributes_cannot or filters_never or external_diff_configuration or diff_environment_drift'`
  FAIL / exit 1: **24 failed, 73 deselected in 59.17s**. Ordinary defects became
  false PASS under root/nested/ignored/info/index attributes; configuration and
  drift cases also failed the new expectations. A subprocess boundary observer
  blocked actual raw dispatch in filter RED tests and proved the old gate tried
  both normal and fallback dispatches.
- GREEN: the same selection using
  `--basetemp=.pytest_cache/gov-ws-remediation-green-01`:
  PASS / exit 0, **24 passed, 73 deselected in 47.62s**.
- Combined regressions:
  `.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-ws-remediation-full-01 tests/unit/test_git_whitespace.py tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py`
  PASS / exit 0, **219 passed, 5 skipped in 395.06s**. This includes 38 new cases
  for both modes, attribute sources, user-default attributes, clean/process
  drivers, real CLI marker-filter refusal, pre-diff/fallback admission changes
  and post-diff drift. Existing integrity/capture/runner mock regressions passed.
- Final affected run after the small raw-attempt/timeout reporting change:
  `.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-ws-remediation-final-01 tests/unit/test_git_whitespace.py -k 'pre_diff_and_fallback or raw_timeout or index_object_and_bound or filters_never'`
  PASS / exit 0, **22 passed, 90 deselected in 35.79s**. The combined run above
  predates that last change; these tests cover its affected dispatch/error paths.
- Final Ruff lint and format-check commands on `scripts` and
  `tests/unit/test_git_whitespace.py tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py`,
  with `--no-cache`: PASS / exit 0; all six files formatted. Only the two changed
  Python files were formatted during implementation.
- Actual OS-link skips remain: new-gate symlink/junction creation, existing
  subject-symlink creation, and existing archive-junction/archive-symlink creation.
  No successful actual-link coverage is claimed. Marker-filter CLI cases passed
  by refusing before raw dispatch; they do not rely on the OS denying a child process.
- After the main fix, real cached probe PASS / exit 0: **58 eligible findings**,
  12 staged review snapshots, raw Git **FAIL / exit 2**, and unchanged raw stdout
  SHA-256 `832f7c4028ca36bbbe15fb9cab2205384f0fe3274f31b5627a7d1a7282b3f034`.
  Real worktree probe PASS / exit 0: no findings, 13 snapshots (including the
  unstaged GOV-WS record), raw Git exit 0. These probes precede the final timeout
  reporting change and handoff; final post-handoff checks are reported separately.

The fixture helpers and marker scripts are ordinary disposable test artifacts.
Local preservation/probe output is under
`.pytest_cache/gov-ws-remediation-20261017-r01/`; this is execution evidence, not
a new review record or policy-adoption record. No test result self-closes either
finding. Next action: independent re-review of GOV-WS-R01/R02, including source
admission, refusal reporting, fallback, ordinary-file rejection and preservation.

### Remediation post-handoff QA

- Final `check_agent_state.py --json`: PASS / exit 0, **13 bindings** and the
  same five legacy/supplemental warnings. GOV-WS r01 now resolves through its
  existing complete archive, SHA-256
  `7759aa7dd5fa93a3a24a610b0c93c9236f52a8ff6a4bba678092bc6f01b0e13b`;
  its record/archive were not edited or rebound.
- Final CLI probes after the timeout/reporting adjustment and handoff: cached
  proposed PASS / exit 0 with 58 findings, 12 staged snapshots and raw FAIL/2;
  worktree proposed PASS / exit 0, no findings, 13 snapshots and raw exit 0.
  Cached raw stdout retains the baseline hash shown above. The unstaged GOV-WS
  record is intentionally absent from the unchanged index candidate.
- Preservation PASS: **183 of 187 pre-existing files byte-identical**; exactly
  the four authorized source/test/plan/handoff files changed, no new subject path.
  HEAD, raw/logical index and binary staged patch are byte-identical. The full
  pre-existing current.md body is preserved after its additive latest handoff.
- Markdown UTF-8/final newline/fence and local-target QA PASS (64 local link
  paths); added/changed-line whitespace QA PASS. An initial whole-file CR check
  flagged inherited current.md CRLF bytes; baseline comparison proved them
  unchanged, so QA was correctly restricted to the edited lines. Nothing was
  normalized. Raw uncached whitespace PASS/0; cached raw FAIL/2 is unchanged.

These final probes precede only this evidence-only plan/current.md summary.
The tested Python code is unchanged afterward. The summaries add no grant,
policy adoption, finding closure or task acceptance. Independent re-review is
the next gate; mandatory raw/full-verification limitations remain disclosed.
