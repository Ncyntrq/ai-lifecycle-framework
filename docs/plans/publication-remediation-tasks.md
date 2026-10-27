# Publication remediation taskboard

This is the canonical task/state record for the bounded **publication remediation**
workstream created on 2026-10-16 (Asia/Bangkok). It is separate from the canonical
[4.2B taskboard](checkpoint-4.2b-tasks.md); it changes no product milestone,
accepted design, exhausted retry, review verdict or SECURITY HOLD.
Implementation detail and shared requirements are in the
[ExecPlan](publication-remediation.md). Finding authority is the immutable
[audit publication-readiness-audit / 2026-10-16-r01](../reviews/publication-readiness-audit/2026-10-16-r01.md).

## Authorization ledger and current selection

### AUD-02 / PUB-001 human acceptance and completion — 2026-10-18 (Asia/Bangkok)

Direct human instruction in this acceptance chat:

> Tôi chấp nhận AUD-02 / PUB-001 theo review PASS WITH NON-BLOCKING NOTES hiện tại, bao gồm giới hạn PUB001-N01 đã ghi nhận.
>
> Ghi nhận human acceptance và chuyển AUD-02 / PUB-001 sang DONE nếu contract hiện đã được thỏa mãn đầy đủ.
>
> Không sửa implementation, không thay đổi index, không stage, commit hay push.

**PUB-001 DONE; human acceptance RECEIVED.** The accepted scope is the bounded
nine-file import/format repair in independent review
[`aud02-pub001-2026-10-18-r01`](../reviews/publication-PUB-001/aud02-pub001-2026-10-18-r01.md),
verdict **PASS WITH NON-BLOCKING NOTES**. Pre-edit governance validation PASS
(17 review bindings; five existing compatibility warnings), and all 25 reviewed
subject hashes/sizes match live. No blocking finding remains. The
[completion assessment](publication-remediation.md#aud-02--pub-001-human-acceptance-and-completion--2026-10-18-asiabangkok)
maps implementation, verification, independent review and this explicit human
acceptance/recording grant to the shared completion requirements. Git recording
is a separate operation and is not a prerequisite for this task's DONE state.

AUD-02 is closed for this reviewed repair scope. PUB001-N01 is accepted as a
non-blocking provenance limitation, not erased or represented as resolved: the
next separately authorized full run should durably retain its raw log and
execution-time candidate/HEAD/index manifest. Earlier pending statements below
are historical and superseded for PUB-001 only. PUB-V01, other task states,
AUD-03/PUB002-R01, the immutable original audit FAIL and SECURITY HOLD remain
unchanged. Only this board, its ExecPlan and the current handoff are updated.

### AUD-02 / PUB-001 shared verification recording grant — 2026-10-18

Human instruction: record the current fresh full-verification PASS as shared
AUD-02 evidence, explicitly on the current working tree, not a task-only or
index-only candidate. Only this board, its ExecPlan and the current handoff are
updated. Implementation/index/staging/commit/push changes are excluded.

Current selection: **PUB-001 IMPLEMENTED; shared full-verification PASS recorded;
independent re-review/acceptance/completion pending**. The
[canonical evidence and limitations](publication-remediation.md#aud-02--pub-001-shared-full-verification-evidence--2026-10-18-asiabangkok)
supersede older missing-full-run statements for shared evidence only. This is
not isolated candidate verification, finding closure, DONE or PUB-V01 completion.
Other task states, historical evidence and SECURITY HOLD remain unchanged.

### AUD-02 / PUB-001 repair grant — 2026-10-16

Direct human instruction in this implementation chat: **“Làm AUD-02.”**
AUD-02 maps uniquely to PUB-001. Its entry and shared requirements resolve all
eight readiness elements. This authorizes the nine named tests' import/format
repair, affected offline checks and bounded board/ExecPlan/current handoff updates.
Preflight: main / d6733f42456e218a2ef92ae0b1a8d8aa12e0d395, empty index;
pre-existing AUD-03 source/test/review and three documentation changes are protected.
All nine PUB-001 subjects match the audited 4e143bb revision. Governance checker
PASS with the existing legacy/supplemental-patch warnings. Fresh Ruff reproduces
exactly 8 I001 + 1 F401 + 5 E501 and one format failure.

Current selection: **PUB-001 IMPLEMENTED; full verification BLOCKED**. This supersedes earlier selection
statements only for this repair; PUB-002's implementation and evidence remain.
Full runner/mypy/DB remain gated by PUB-V01. Independent review, human acceptance,
closure recording and Git operations remain separate. SECURITY HOLD ACTIVE.

Targeted result: full-repository Ruff lint/format PASS (99 files formatted),
offline guard suite PASS (44 tests), and AST/diff inspection confirms unchanged
test/fixture bodies and gateway aliases, with only the authorized unused import
removed. See [execution evidence](publication-remediation.md#aud-02--pub-001-execution--2026-10-16).
This is not full VERIFIED, READY_FOR_REVIEW, independent closure or DONE.
Post-edit governance checker FAIL / REVIEW_BINDING: the existing PUB-002 review
binds the three shared documents now updated for AUD-02. Its source/test hashes
still match; the immutable review was not changed. See the execution evidence
for this additional unresolved evidence gate.

### Original recording/planning grant (historical)

Direct human request in the audit chat on 2026-10-16:

> Ghi nhận audit này thành durable repository evidence và tạo các remediation task execution-ready cho các finding cần sửa. Không sửa finding, không tạo remote và không push.

Grant: record the actual audit, specify bounded remediation/decision/verification
tasks, and add narrow discoverability handoffs. **No remediation implementation
is authorized now.** No task is IN_PROGRESS. No task/specification is human
APPROVED merely because this file was requested. Independent review of this
planning delivery is pending; the author cannot supply that independent review.

Current selection: **none for execution**. PUB-001/PUB-002/PUB-003 have complete
implementation specifications, subject to explicit future task grants and their
phase gates. PUB-004 has a complete conditional specification but is BLOCKED on
the maintainer decisions in PUB-D01. PUB-V01 is BLOCKED on remediation and exact
verification authority. Specification completeness is not the task contract's
EXECUTABLE classification. This is not a set of unimplemented planning placeholders:
each task below resolves all eight readiness elements through its own entry and
the linked shared requirements; unresolved decisions/permissions are named.

| ID | Type / finding | State | Dependencies and exact next boundary |
| --- | --- | --- | --- |
| PUB-001 | Test-only Ruff remediation / AUD-02 | DONE | Independent review aud02-pub001-2026-10-18-r01 PASS WITH NON-BLOCKING NOTES; targeted and shared verification PASS; human acceptance/completion recorded 2026-10-18 including PUB001-N01. Final candidate verification remains PUB-V01. |
| PUB-002 | Safe PRE_EXECUTION diagnostics / AUD-03 | TODO | Future bounded implementation grant; no product S1 retry or DB access implied. |
| PUB-003 | Reconcile current summaries / AUD-04 | TODO | Future documentation-remediation grant; use actual Git/review evidence, not assumptions. |
| PUB-D01 | Human license/reporting decision / AUD-05 | BLOCKED | Exact license/ownership and approved security reporting policy/channel from maintainer. |
| PUB-004 | Public onboarding and policy docs / AUD-05 | BLOCKED | PUB-003 complete, PUB-D01 actual decisions recorded and separate implementation grant. |
| PUB-D02 | Human exposure/delivery-scope decision / AUD-06 | BLOCKED | Actual maintainer choice about personal metadata/paths and permitted content/ref scope. |
| PUB-V01 | Final snapshot verification / audit evidence gaps | BLOCKED | Remediation/reviews, stable candidate, renewed exact mypy verification authority and any exact DB/resource grants. |

AUD-01 remains an external security/publication gate. There is deliberately no
task that releases SECURITY HOLD, creates a remote, publishes, rewrites history
or dispatches CI. PUB-D02/PUB-V01 do not grant those operations.

## Shared readiness, execution and completion requirements

Authority: [AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
[task execution contract](../agent/task_execution_contract.md#definition-of-ready),
[review contract](../agent/review_contract.md), and the immutable audit.
The objective/scope/requirements/invariants/prerequisites/acceptance/verification
of each task are below. This section supplies readiness element 8 and the common
parts of elements 5 and 7; the ExecPlan supplies the cross-cutting design/risks.

Before future edits, establish fresh Git/checker evidence, identify protected
work, confirm the explicit task grant, and record IN_PROGRESS in this board with
the actual instruction, revision/diff binding and permitted checks. A task grant
can include its bounded plan/board/handoff progress updates; it does not include
another task, product state changes, immutable record edits or Git operations.
Continue only the phase actually permitted. No arbitrary skip to another task.

For source/test changes, run the affected checks below with the verification
skill. The repository's full standard verification runner remains required for
full VERIFIED/readiness claims. It invokes mypy and DB-dependent steps: **do not
run it under a grant that would repeat the exhausted S1 typing attempt or access
an unapproved DB**. PUB-V01 records these exact prerequisites; its existence
does not renew them. An explicit bounded repair may stop IMPLEMENTED/BLOCKED at
that verification gate, with targeted results, rather than claiming full
VERIFIED, READY_FOR_REVIEW or DONE. No task relaxes a required repository check.
Documentation-only PUB-003/PUB-004 use offline document/Git checks and need no
application/full runner or database execution.

Independent re-review must map each finding to the new diff and executed evidence.
The implementer cannot independently review its own fix. A passing record,
separately authorized record creation, explicit human acceptance and authorized
canonical completion recording are required before DONE; no automatic acceptance
or Git staging/commit follows. Preserve the original audit FAIL as historical
evidence. Only reviewer-confirmed closure covers changed contents.

No schema/migration/dependency/CI change, DB provisioning/connection, storage probe,
environment/security setting change, remote, branch/worktree, history rewrite,
stage/commit/push or CI dispatch is included. Existing product blockers and
source/config/lock identity guards remain in force.

## PUB-001 — Correct test-only Ruff failures

**Objective:** remove exactly the current AUD-02 lint/format failures while
preserving the database admission guards and test behavior.
**Requirements:** AUD-02, unchanged [Ruff configuration](../../pyproject.toml),
[DB test guard](../../tests/integration/database_target_guard.py), and shared rules above.
**Allowed subject paths:** tests/integration/conftest.py,
test_domain_validation.py, test_plugin_registry_service.py,
test_plugin_resolver.py, test_preprocessing_migrations.py,
test_preprocessing_service.py, test_quality_gate_policy_service.py,
test_workflow_service.py (all under tests/integration/), and
tests/unit/test_database_target_guard.py. Supporting evidence updates only in
this board, its ExecPlan and narrow current handoff; no other Python paths.
**Invariants:** reorder imports, remove only the unused sqlalchemy.text import,
and apply formatting/line wrapping. Do not change assertions, fixture/autouse
admission, environment variable/target requirements, skip/opt-in conditions,
imported gateway aliases or migration/destructive safety. Never auto-fix the repo
broadly. Unexpected behavioral or typing repair is outside scope.
**Preconditions:** audit subjects match or drift is re-reviewed; explicit PUB-001
grant; no inseparable unrelated changes. Static repair does not depend on DB
connectivity or permission and supplies neither.
**Acceptance:** full-repository Ruff lint/format checks exit 0; no ignored rule/
config change; only allowed paths changed; meaningful guard regressions remain
intact. Full VERIFIED/completion still obey shared verification/review gates.
**Verification:** first record current failures, then run existing Ruff
`check --no-cache .` and `format --check --no-cache .` using the existing .venv.
Run the affected offline guard tests:
`.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_database_target_guard.py`
only under the local-test grant; these use mocked/denied targets, not a real DB.
Inspect the changed-test diff for behavioral identity. Preserve actual outputs
and any failure; standard runner only after PUB-V01's exact gates.
**Review/completion:** shared requirements; closure evidence specifically maps
8 I001 + 1 F401 + 5 E501 and the format failure. Status: **DONE** under the
2026-10-18 acceptance/completion ledger above; independent review PASS WITH
NON-BLOCKING NOTES, shared full-verification PASS and explicit human acceptance
including PUB001-N01. This closes only AUD-02's reviewed repair scope.

## PUB-002 — Sanitize produced PRE_EXECUTION failure messages

**Objective:** prevent arbitrary plugin/configuration exception text from reaching
new stored/returned Workflow failure messages through start_workflow.
**Requirements:** AUD-03; [Workflow service](../../src/ai_lifecycle/workflow/service.py),
[schemas](../../src/ai_lifecycle/workflow/schemas.py),
[4.1B semantics](../checkpoint-4.1b.md#state-and-failure-semantics),
[4.2A safe-failure boundary](../checkpoint-4.2a.md#transactions-and-concurrency),
and [module interfaces](../module-interface-design.md).
**Allowed subjects:** src/ai_lifecycle/workflow/service.py and a new
tests/unit/test_preexecution_diagnostics.py. Existing
tests/integration/test_workflow_service.py may receive only the directly affected
diagnostic assertions/regression scenario if an exact DB test grant is provided;
it may instead remain untouched with the DB scenario explicitly deferred.
Update bounded board/ExecPlan/handoff evidence. Loader/resolver exception classes,
public schemas, migrations, artifact_store.py, dependencies and CI are protected.
**Behavior/invariants:** use the fixed code-to-message table in the ExecPlan for
every newly produced PreExecutionFailureCode, including pinned mismatch and
configuration failure. Keep code, PRE_EXECUTION stage and required_capability
semantics. Preserve initiating-owner/role guards, exact pins, allowed transitions,
flush-only caller-owned transaction behavior and exception boundaries.
Do not make SQLAlchemyError/BaseException/unexpected failures into business
outcomes. Do not add message validation that rejects historical arbitrary-message
WorkflowSnapshot payloads; no rewrite of historical rows. No new authorization
bypass, schema or public error protocol.
**Preconditions:** explicit PUB-002 repair/local-test grant; actual baseline
inspection; no significant architectural conflict. Human confirmation is needed
only if a newly discovered conflict requires departing from these constraints.
**Acceptance:** synthetic exception markers, credential-like strings, filesystem
paths and raw Pydantic input details do not appear in new failure_reason.message row values or
returned failure messages. All seven failure codes produce the specified safe
text; old snapshot payloads remain readable; role/ownership/infrastructure cases
preserve their established behavior. No claim of actual persistence from mocks.
**Verification:** add meaningful offline regressions at the actual start service
boundary, with fake repository/session and failing public-service/resolver adapters.
Reproduce the audited leak before the fix and observe absence after it; include
invalid persisted configuration, plugin failure, unauthorized caller, infrastructure
propagation and historical-readability cases. Run
`.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_preexecution_diagnostics.py tests/unit/test_workflow_schemas.py tests/unit/test_workflow_state.py tests/architecture`
and existing Ruff checks. Real persistence regression and full runner remain
gated under PUB-V01; do not infer a DB commit from the unit regression.
**Review/completion:** independent architecture/security review plus shared gates;
a new record must distinguish runtime qualification from GitHub source publication.
Status: TODO, not granted/run.

## PUB-003 — Reconcile current Git/review summaries

**Objective:** resolve AUD-04 without rewriting historical evidence or inventing
human acceptance.
**Requirements:** immutable audit, actual Git history, existing bound review
records, canonical acceptance ledger and the authority hierarchy.
**Allowed subjects:** README.md development/provenance opening; current prose in
docs/current.md and docs/agent/current_stage.md; only leading current-status
paragraphs in docs/plans/checkpoint-4.2b.md. Do not change its accepted Q2/M3
sections, historical bodies or the canonical product taskboard.
If that ExecPlan's current prose changes, refresh only its digest in the existing
current-stage source binding under this task's explicit documentation grant;
the other source entry and product-state semantics remain unchanged.
**Invariants:** distinguish original clean root and later commits, current review
existence and still-unproven human acceptance. Keep historical observations dated/
labelled and byte-preserve immutable review records. Neither a commit nor a PASS
proves acceptance. Keep all product states, exhausted retry and hold unchanged.
The audit-recording handoff added now is discoverability, not prior AUD-04 closure.
**Preconditions:** explicit PUB-003 grant and fresh Git/checker evidence. No
dependency on PUB-001/PUB-002 or a human decision about unresolved acceptance:
document absence accurately.
**Acceptance:** current navigation no longer requests an already recorded B2-06
review or claims present dirty/root-pending status contrary to Git; original
dated handoffs remain clearly historical; unproven acceptance remains pending.
No authorization inferred; all review bindings and two canonical-source hashes
validate against their correct live/historical snapshots.
**Verification:** both checker modes, both Git whitespace checks; UTF-8/newline/
fence/link/anchor QA; compare preserved historical tails and records byte-for-byte;
inspect exact commit/record evidence and before/after diff. No application/DB/
mypy/full-runner execution.
**Review/completion:** independent documentary re-review and shared acceptance/
recording gates. Status: TODO, not granted/run.

## PUB-D01 — Maintainer license and security-reporting decision

**Objective:** supply the human-owned inputs for AUD-05, without an agent selecting
a license, asserting ownership or inventing a reporting destination.
**Requirements/boundary:** maintainer decides the intended source distribution/
reuse policy, exact license identifier/text if any, copyright holder/ownership
basis, and approved vulnerability reporting channel or an explicit no-supported-
channel disclosure. Reference the existing audit and README; no implementation.
**Acceptance/verification:** a separately authorized decision record quotes the
actual maintainer choice, distinguishes approved facts from unanswered inputs and
names the exact downstream document/metadata scope. Verify the recording offline.
No implied third-party ownership attestation or new contact account creation.
**Dependencies:** actual human input; presently BLOCKED. This is a fully specified
decision gate, not agent implementation authority or an executable code task.
**Completion:** actual human decision/authorized record; no independent agent
may self-approve it. PUB-004 remains blocked until required inputs exist.

## PUB-004 — Complete public onboarding and policy documentation

**Objective:** resolve AUD-05 with an accurate development entrypoint and the
maintainer-approved reuse/contribution/security expectations.
**Requirements:** AUD-05, actual implemented API/package paths, declared
development state, PUB-D01 recorded inputs and PUB-003 reconciled provenance.
**Allowed subjects:** README.md; CONTRIBUTING.md, CHANGELOG.md and SECURITY.md;
LICENSE only with the exact approved text/attribution; pyproject.toml only the
approved license/associated metadata fields. No dependency/build/runtime/CI edits.
**Invariants:** explicitly list implemented capabilities and deferred modules;
show the actual `ai_lifecycle.api.main:app` entrypoint and /health behavior.
Document Python 3.12 and locked uv setup without executing install/service commands.
Keep DB target authorization, non-default credentials and loopback guidance.
Contribution steps retain independent review/acceptance/Git gates. Changelog
describes an Unreleased development snapshot with verifiable dates/commits, never
a fabricated release. SECURITY.md uses only the approved channel/disclosure.
If license metadata changes pyproject bytes, the fixed workflow guard becomes a
known affected identity: **do not silently update CI**. Keep this task's package-
metadata portion BLOCKED for a separately reviewed/authorized guard-update scope,
or use the approved LICENSE-only delivery with the limitation explicitly recorded.
**Preconditions:** PUB-003, actual PUB-D01 decision; explicit PUB-004 grant.
**Acceptance:** fresh reader can identify implemented/deferred scope, configure
privately, locate the documented health entrypoint and allowed verification route;
all policy/contact/license claims trace to decisions. No implication of production
readiness, public release or CI PASS.
**Verification:** offline Markdown/Git/UTF-8/link QA, check commands against existing
source/config, byte-compare protected code/lock/workflow/records; both checker modes.
No build/install, server/DB start, mypy/pytest or external message is needed.
**Review/completion:** independent document/metadata review and shared human gates.
Status: BLOCKED on PUB-D01/PUB-003, not granted/run; decisions are not guessed.

## PUB-D02 — Maintainer personal-information and delivery-scope decision

**Objective:** resolve AUD-06's exposure choice; it is not evidence of a secret leak.
**Requirements/boundary:** inspect author/committer identity fields and the four
tracked Markdown development-path locations without copying full personal values
into public evidence. Maintainer chooses accept current exposure or specifies
exact content/privacy requirements, and identifies intended branch/ref delivery
scope. Internal Codex refs are not presumed deliverables.
**Acceptance:** separately authorized record quotes the actual choice and its
scope. If alteration is requested, specify a separate bounded remediation task
and its verification before any edit; history rewrite/security operations retain
their own exact human permission and are not granted by this decision task.
**Verification/review:** offline inventory/record accuracy review; no new remote,
publication or history mutation. Status: BLOCKED on actual human decision.
Completion is the human choice with authorized recording, not an agent approval.

## PUB-V01 — Verify a stable remediated candidate

**Objective:** collect new candidate-bound evidence and identify every remaining
gap before a separate publication decision; never turn the original audit into PASS.
**Requirements:** completed relevant fixes/re-reviews, declared development scope,
repository verification policy, exact reviewed candidate and audit limitations.
**Allowed actions:** read-only inventory/scans, explicitly permitted local checks,
new evidence/board/plan/handoff updates. No fixes, install/sync or external writes.
**Prerequisites:** explicit verification grant; stable revision/diff manifest;
renewed exact mypy/standard-runner authority covering the formerly exhausted S1
check if it will run; exact existing dedicated development/test DB identity and
operation scope before any DB check. Destructive migration tests need their
separate disposable-target proofs/scope. Linux CI needs its own dispatch grant
and cannot be run under this task's local grant. Missing resources are recorded
as BLOCKED/SKIPPED, never provisioned to make verification pass.
**Acceptance:** executed standard runner `& .\scripts\verify.ps1` under all applicable
permissions, affected tests and necessary persistence checks; candidate-bound
PASS/FAIL/SKIPPED with exits and exact limitations. Specialized full-history
secret/advisory/license/build checks require an identified trusted tool/source
and allowed read-only access; no installation permission inferred. Tool/source
absence is an explicit unclosed assurance gap, not a zero-vulnerability claim.
**Verification:** inspect fixture effects first; run Windows PowerShell 5.1 runner
only when its exact gates hold, then authorized affected checks once. Rebind all
outputs to actual bytes. Review the complete intended history/ref/manifest scope;
don't transmit source or secret candidates to scanners/services without authority.
**Review/completion:** independent new readiness review and separate human
acceptance; no delivery, hold release, remote, push or dispatch follows.
Status: BLOCKED; no actual DB target, renewed retry or external execution granted.

## Closure map and current handoff

AUD-01: external hold/publication gate, unchanged.
AUD-02: PUB-001 then candidate verification/re-review.
AUD-03: PUB-002 then runtime verification/re-review.
AUD-04: PUB-003.
AUD-05: PUB-D01 and PUB-004.
AUD-06: PUB-D02.
Original audit assurance gaps: PUB-V01.

No implementation or finding closure occurred while creating these entries.
Next operation: independent review of this recording/planning delivery if requested,
then explicit task/decision grants. Earliest technically bounded repair is PUB-001;
it is not currently authorized, and its full verification gate is not silently
waived. See the ExecPlan for this delivery's executed offline QA and preserved
subjects. **SECURITY HOLD ACTIVE; no publication is authorized.**

<!-- gov-rb-001-pointer:start -->
## Related governance task — REVIEW_BINDING durability

The 2026-10-16 human planning instruction is recorded in the standalone
[GOV-RB-001 canonical task/ExecPlan](review-binding-durability.md). It specifies
durable exact-byte snapshots for every future review recording and recovery of
the existing AUD-03 binding while preserving its FAIL record and all AUD-02/AUD-03
work. This is a separate governance task, not an additional publication finding.
The linked plan owns its state/grants; no implementation is authorized by this
pointer. Existing PUB-001/PUB-002 verification, re-review and acceptance gates
remain; binding recovery cannot close PUB002-R01 or release SECURITY HOLD.
<!-- gov-rb-001-pointer:end -->
