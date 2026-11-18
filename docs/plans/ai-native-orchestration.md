# AI-native orchestration hardening Work Package

2026-11-07 (Asia/Bangkok). Planning draft for one standalone governance Work
Package. The user's request to group the four closure follow-ups supplies the
planning scope. Child labels below are local to this proposal. Implementation
admission and any policy adoption remain pending.

## Outcome and sources

Make future local evidence operations safer to inspect, resume and verify from
either agent. The four requirements come from the closure handoff in the Codex
chat **Plan safe M2 Git recording**, turn `01a1b430-208e-7fb3-88e8-608186d9ec6f`.
The table below restates them so a fresh session can resolve the scope locally.
The [r04 review](../reviews/governance-git-recording-retention/post-recording-admission-2026-11-06-r04.md)
provides the observed index drift, recording-order and payload-equivalence cases.
The [retention plan](git-recording-evidence-retention.md) retains prior acceptance.
The closing postflight is `post-recording-r04-execution-20261107/RESULT.json`
under Codex visualizations `2026/11/06/01a1aeb4-fd36-7001-b374-85f9605c3dca`.
It is historical evidence for Git Recording 22 and is outside the new subject.

Apply the [Definition of Ready](../agent/task_execution_contract.md#definition-of-ready),
[P1–P3 package boundaries](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary),
[review recording sequence](../agent/review_loop.md#record-a-completed-review) and
[v2 storage convention](../reviews/README.md). The proposed tooling preserves
those contracts and the separation of review, recording, acceptance and Git.

## Baseline and Impact & Conflict Analysis

- `refs/heads/main` at `7e5e7c9a6cbd7dd8f6c1221feebc6d0eeb98a1ec`, tree
  `d26b3e21f0fee9250f904ced639efd8a9feaab87`. Cached diff empty. Raw index
  SHA-256 `440a5fda2bae5666dc770dbcaff9ac17bf2284ee6e1b7c00bb3c39703341b90a`
  matches postflight. Git config SHA-256
  `c10d9aaaa49f63d75329380a3510ae533cc22ef9841a716884acab0c4594a20a`.
- Initial tracked overlays are `docs/current.md` (SHA-256
  `d4fa5cf158b505966556b12800b889df79ca0580373f54afb75135fb7f121e79`)
  and `docs/plans/git-recording-evidence-retention.md` (SHA-256
  `926b8072c551ec3aa19a13a42633d06d31be403893edc7d177a0c9bf0591adba`).
  The 1,111 pre-existing untracked paths are outside this package. Preserve
  both overlays byte-for-byte apart from the separate navigation addition to
  `docs/current.md`. The acceptance overlay describes authority as of the
  pre-recording gate. Git and the completed postflight establish closure.
- Scope is local governance entrypoints and their directly affected tests and
  usage docs. The checker owns integrity and binding semantics. The standard
  capture CLI owns exclusive archive publication. The exact candidate tool
  owns manifest admission. An orchestration caller coordinates these tools
  while their existing CLI and v2 evidence contracts stay stable. No database,
  product, migration, deployment, permission engine or runtime pilot work.
- Fail closed on ambiguity, integrity failure, unexpected side effects,
  exhausted authority or protected-byte drift. Recovery preserves evidence and
  reuses results only for their demonstrated subject. No replay, rebinding,
  cleanup or normalization of Git Recording 22, candidate copies, or previous
  review evidence. No Git staging/commit/push, branch/worktree operations, Gate
  5, publication or M3. SECURITY HOLD ACTIVE.

## Proposed children and acceptance

Sequence A → B → C → D. B and C use the inspection boundary from A. D consumes
the receipts from B and identities from C. No independent bypass lanes.

| Child | Behavior and implementation surface | Acceptance cases |
| --- | --- | --- |
| **A — Protected inspection** | Provide an allowlisted, read-only entrypoint for future candidate inspection. Disable optional Git locks in the environment and Git invocation. On Windows hold a share-read-only handle on the actual candidate index for the full inspection, with raw index/config checks before and after. Verify the actual Git metadata and common directory, including redirects, before admitting a root. Route operations that may write Git metadata to a separately authorized standalone copy with private Git metadata. Reuse the Git controls in [the whitespace tool](../../scripts/check_git_whitespace.py) and the demonstrated Windows lease behavior in r04. | Inspection preserves raw index and config. A disposable Windows index refuses a write-capable open and replacement while the lease is held. A missing lease, redirect/shared metadata on a write lane, unsupported command, or changed pin prevents a successful receipt. Document any unsupported protection as a blocked lane. |
| **B — Review recording sequence** | For a separately authorized new review recording, require a new record/archive pair with no existing archive at admission. Pin the v2 draft and bind per-step command, exit and output hashes to its exact bytes. Run `python -B scripts/check_git_whitespace.py --worktree --draft-record <record>`, `python -B scripts/capture_review_snapshot.py --record <record>`, then `python -B scripts/check_agent_state.py --json`. Recheck the pin across steps and validate archive identity. The capture CLI remains the sole archive publisher. | Prove order and same-draft receipts. Cover pre-existing archive, draft drift, Draft QA failure, capture failure and governance failure. No later step after a failed prerequisite. After successful capture followed by a stop, preserve the exact pair and receipts. Any authorized continuation verifies the existing pair before finishing governance, without recapture. |
| **C — Payload and envelope identities** | Add a handoff/receipt projection over [exact candidate tooling](../../scripts/prepare_exact_candidate.py) and v2 bindings. Separate parent commit/tree, selected tree, exact delta and path/mode/blob/byte hashes from root, index/config, manifest and command receipts of the run. Preserve existing exact manifest checks. Record which claims depend on each layer. | Root, run or raw-index changes alter envelope identity while identical payload remains comparable. Any parent, tree, path, mode, deletion or payload-byte difference invalidates equivalence. Reuse of prior review coverage requires an explicit, independently checked mapping of unchanged bytes and affected envelope claims under P3. |
| **D — Semantic postflight and closure** | Implement a read-only check for an explicitly supplied target commit using [checker binding and archive validation](../../scripts/check_agent_state.py). Verify the exact target commit and complete subject bytes, including absence for applicable deletions, and independently validate any required archive. Admission declares the deliverable set and separate receipt destination before effects. Postflight receipts are accounted for in that disposition. | Accept the legitimate `archived` → `historical` resolution when the specified commit and full binding match. Reject a wrong target, missing/mismatched subject, mixed commits, corrupt required archive or undeclared deliverable. A summary `kind` value or checker exit alone cannot supply proof. Producing a receipt creates no follow-on recording or review obligation for the closed Git scope. |

## Verification and gate map

1. **Plan admission.** Review the four behaviors and negative cases, paths,
   permissions and proposed review map against P1. Significant changes to
   evidence admission need a human decision on this bounded design. The
   proposal below consolidates implementation authority for all four children.
2. **Implementation and checks.** After adoption and grant, use one serial lane
   in canonical order. At each transition record the affected diff, checks and
   identity. Stop on a required failure/skip until resolved. Ordinary in-scope
   fixes and affected reruns require a diagnosis or changed input. No implicit
   recovery/retry for fail-closed guards, candidate drift or uncertain effects.
   Use isolated Windows file fixtures, mocked command results and pre-existing
   synthetic Git objects as needed. No real review archive capture or Git write
   is needed to test the orchestrator's dispatch and stop behavior. Inspect
   fixture effects before using existing test modules. Use targeted
   `python -m pytest` over affected safe cases, Ruff lint/format, mypy as
   applicable and governance/whitespace QA. Use `& .\scripts\verify.ps1` in
   Windows PowerShell 5.1 for the required runner evidence within approved
   effects only. Report exact target-related skips and their impact without
   database access. If a required test cannot run safely, stop before review.
3. **One shared independent implementation review.** Proposed only if P3 is
   satisfied and plan adoption confirms this placement. Review the combined
   bounded subject plus A–D paths, case-to-check mapping, receipts, and exact
   content identity. Stop at READY_FOR_REVIEW. Independent review, its record
   and human acceptance follow their distinct repository permissions. No child
   depends on an intermediate review under this proposed map. A required child
   gate found during admission takes precedence over the proposed grouping.

## Progress, decisions and handoff

- [x] Confirm Git Recording 22 closure against the postflight and Git.
- [x] Resolve all four follow-ups and map the proposed acceptance/gates.
- [x] Run plan link/whitespace and working-tree preservation QA.
- [ ] Obtain independent plan review and human adoption with a bounded grant.
- [ ] Implement and verify A–D, then stop at the admitted review boundary.

**Surprises & Discoveries.** The top working-tree handoff preserves the pre-commit
acceptance overlay. The closing receipt and live HEAD agree on the recorded
tree and index. The existing checker validates a retained archive before seeking
live/history matches and prefers a complete historical match over an archive
fallback. Postflight must verify the nominated commit even if the checker finds
a different valid location for the subject.

**Decision Log.** Proposed one governance package with a serial dependency chain,
one implementation review subject, and no changes to the evidence format or
previous acceptance. Grouping derives from the request. Child labels, technical
checks and gate placement are planning proposals pending review and adoption.

**Outcomes & Retrospective.** Planning only. No child effect, retry budget or
independent review has begun. Next safe action is independent read-only review of
this plan and its proposed grant. Preserve the working-tree overlays and old
evidence when resuming. The current plan bytes plus the additive navigation
block form the planning subject. Use the plan QA below to identify the reviewed
contents and recheck after changes.

**Proposed consolidated implementation grant, effective only upon human adoption
of the independently reviewed plan.** Implement and verify A–D in sequence,
including directly affected local governance scripts, tests, usage docs and
this ExecPlan/handoff. Permit disposable local fixtures and offline receipts,
ordinary in-scope fixes and affected reruns within the above gates. Stop at the
shared implementation review or an earlier mandatory stop. Real review recording,
live recovery, Git writes, DB, M3, Gate 5 and publication are outside the grant.

## Planning verification

- Startup `python scripts/check_agent_state.py`, PASS/0 with five historical
  warnings and no errors. This checks governance integrity. The run began
  before the planning edits and is not verification of future tooling.
- Offline `python -B -` documentation and preservation audit, exit 0. Checked
  10 local Markdown links and anchors, UTF-8, trailing whitespace and final LF,
  original handoff suffix, retention plan/index/config pins, HEAD, empty staged
  diff and expected path counts. The only new untracked path is this plan.
- `git --no-optional-locks diff --check -- docs/current.md`, PASS/0, no output.
- Tooling, runner and database verification are outside this planning result.

## Implementation checkpoint — 2026-11-07 (Asia/Bangkok)

### Admission and progress

The human adopted the exact reviewed plan, accepted NOTE-ORCH-01 through
NOTE-ORCH-04, and authorized serial implementation A through D. Review
Recording r02 preserved the independent verdict and passed all three gates.
The subsequent human decision lifted the implementation hold. The accepted
plan bytes above remain the archived planning subject. The canonical order,
one shared review boundary, and all exclusions continue to apply.

- [x] A — protected Git inspection and Windows index lease.
- [x] B — ordered recording dispatch, durable receipts, and explicit resume.
- [x] C — separately hashed payload and invocation envelope.
- [x] D — exact-commit postflight and external closure receipt.
- [ ] Required working-tree whitespace policy PASS for the implementation.
- [ ] Shared Independent Review of the combined implementation.

### Implementation and verification evidence

[Usage and admission](../agent/evidence_orchestration.md) describes all four
operations. The implementation is in
[scripts/orchestrate_evidence.py](../../scripts/orchestrate_evidence.py).
The existing Git plumbing in the checker and whitespace tool now passes
the explicit optional-lock flag. The existing capture and exact candidate
CLI contracts and the v2 archive format stay stable.

| Child | Offline evidence |
| --- | --- |
| A | 3 cumulative pytest cases passed. Tested actual Windows write and replace denial, rejection of missing lease, unsupported query and redirected metadata, and rejection of config drift. Protected inspection of canonical HEAD also passed with the original raw index/config hashes. |
| B | 9 cumulative cases passed. Exercised ordered dispatch, same-draft receipts, existing archive, drift, failure at each gate, and governance-only resume. Final verification also covered timeout output hashes. Capture was mocked. |
| C | 10 cumulative cases passed. Exercised payload/envelope comparison, deletion representation, byte identity, and rejection of mode/tree disagreement using synthetic object reads. |
| D | Final focused pytest returned PASS/0 with 14 cases. Exercised exact target, single parent, delta bytes, missing and deleted subjects, corrupt archive, archived to historical resolution, and declared external receipt disposition. |

The standard runner executed in Windows PowerShell 5.1.26100.9818, using
the documented process-scoped RemoteSigned route after the default policy
blocked invocation. Ruff lint, Ruff format, mypy (100 files), Alembic heads
and the cached whitespace policy were PASS/0. The worktree policy returned
FAIL/2 with candidate input budget exceeded despite raw Git exit 0. At
invocation its 314,912,015 bytes exceeded the 268,435,456-byte limit.
The runner reported overall FAIL/2 (the nested shell returned 1). Database
safety preflight returned 2 without connection. Alembic current, migration
agreement, full pytest, and Alembic metadata were skipped. The package used
the scoped offline pytest suite as specified by the grant.

### Durable handoff and stop

The worktree policy failure is a mandatory verification blocker. Preserve the
canonical repo, index, config, r01/r02 pairs and prior evidence. The next
verification action requires separately authorized standalone candidate
preparation with private Git metadata and a byte-checked overlay of this
implementation. Admit the intended working-tree contents within the existing
gate budget before rerunning the required policy. The reviewed gate limit and
existing evidence are protected. Do not mark the package READY_FOR_REVIEW
until the required offline checks pass on the identified implementation.

Local receipts and the content inventory are under Codex visualizations
for task 01a1b45e-8612-7cf1-ae0e-bbc0a8b75a66, orchestration-implementation.
See implementation-scope.json, pytest-orchestration.log and
verify-powershell-5.1-remotesigned.log. Human adoption of the plan, implemented
work, verification, and Independent Review remain distinct. SECURITY HOLD ACTIVE.

## Isolated verification and consolidated review handoff

The human authorized a standalone candidate with private Git metadata to
complete A–D verification. This result supersedes the earlier working-tree
budget blocker for the authorized candidate scope.

- [x] Required working-tree whitespace policy PASS for A–D.
- [x] Offline verification and preservation postflight complete.
- [x] Independent Review of the combined implementation.

The candidate materialized the same selected base from local objects and passed
the exact seed preflight. Its declared working-tree overlay matched all seven
implementation paths byte-for-byte and included the r01/r02 plan-review pairs,
the linked r04 evidence and predecessor pairs, and the retention-plan overlay.
The linked r04 subjects were present in the selected base. The working-tree
gate admitted 253,914,726 bytes across 1,488 files
within the existing 268,435,456-byte limit. The runtime copied existing package
bytes, relocated the editable source mapping and regenerated two console
launchers for the isolated interpreter. The source repository remained intact.

The Windows PowerShell 5.1 runner recorded PASS/0 for Ruff lint, Ruff format,
mypy, Alembic heads, and both whitespace modes. Its aggregate exit was
2 due to the database safety gate. Alembic current,
migration agreement, full pytest, and Alembic metadata were skipped under the
offline grant. Separately, all 14 affected offline pytest cases, protected Git
inspection, and Governance Integrity passed. Governance resolved
61 snapshots with 5 historical
warnings and zero errors.

**READY_FOR_REVIEW.** The independent reviewer should inspect A–D together
using the path and behavior mapping in the implementation checkpoint above.
The candidate's implementation files and reviewed dependencies are pinned in
candidate-overlay.json. The canonical review subject is pinned in
review-handoff-postflight.json, which separately identifies the additive
status handoffs written after verification. Both receipts are in Codex
visualizations for task 01a1b45e-8612-7cf1-ae0e-bbc0a8b75a66 under
orchestration-verification. Candidate postflight SHA-256 is 4338d7c5189ac914ed7558e79eddaf361cf60f713112a4e29154c915101afdf1.
The reviewer should assess the combined code, tests, usage notes, exact scope
and receipts. Review, recording and human acceptance remain distinct.
SECURITY HOLD ACTIVE.

### Consolidated Independent Review checkpoint — 2026-11-07

The independent read-only review evaluated the combined implementation of
Children A–D across all 7 subject files, candidate evidence, acceptance criteria,
mandatory gates, baseline stability, and DB safety preflight classification.

- Review Record: [ai-native-orchestration-impl-2026-11-07-r01](../reviews/governance-ai-native-orchestration/ai-native-orchestration-impl-2026-11-07-r01.md).
- Durable Snapshot: [docs/review-snapshots/governance-ai-native-orchestration/ai-native-orchestration-impl-2026-11-07-r01.json](../review-snapshots/governance-ai-native-orchestration/ai-native-orchestration-impl-2026-11-07-r01.json).
- Procedure order verified: Isolated Draft QA PASS/0 -> Snapshot Capture PASS/0 -> Final Governance Integrity PASS/0 (62 snapshots, 0 errors, 5 historical warnings).
- Verdict: **PASS WITH NON-BLOCKING NOTES** (0 blocking findings; 4 non-blocking notes NOTE-IMPL-01 through NOTE-IMPL-04).
- Status: **READY_FOR_HUMAN_ACCEPTANCE**.
- Runner & DB classification: Standard runner overall exit 2 represents the safe offline refusal of database operations under the offline grant; dependent checks were cleanly skipped.
- Next safe action: Human acceptance of the consolidated Independent Review. Real review recording in production workflows, Git staging/commit/push, remote publication, Gate 5, and M3 remain strictly outside authority. SECURITY HOLD ACTIVE.


### Human acceptance and Work Package closure — 2026-11-07

**ACCEPTED and closed for the approved offline A–D Work Package.** The human
accepted the consolidated Independent Review and NOTE-IMPL-01 through
NOTE-IMPL-04 for the exact seven-file archived subject. The earlier review and
acceptance-pending entries above are retained as historical handoffs.

> Tôi chấp nhận Independent Review hợp nhất ai-native-orchestration-impl-2026-11-07-r01 và các non-blocking notes, đúng phạm vi 7 tệp được ghim trong snapshot.

- Review verdict: **PASS WITH NON-BLOCKING NOTES**, zero blocking findings.
  [Review Record r01](../reviews/governance-ai-native-orchestration/ai-native-orchestration-impl-2026-11-07-r01.md).
- Accepted scope: the seven per-path raw-byte identities in
  [the durable snapshot](../review-snapshots/governance-ai-native-orchestration/ai-native-orchestration-impl-2026-11-07-r01.json), matched against the consolidated
  review handoff manifest. Archive SHA-256 7eca198571677254029a7909a4335d19d74f3456e375f449c6054426b66c0f45.
  The live plan and current handoff include later administrative additions.
- Recording audit: r01's narrative cites 61 snapshots. The successful Final
  Governance log records 62 snapshots, five historical warnings, and zero
  errors. The first Governance attempt failed on an extra LF, and the
  succeeding attempt validated the restored 14,783-byte draft and original
  archive. The isolated verification candidate's earlier 61-snapshot result
  belongs to that separate run. The immutable record and archive are retained
  exactly. The Antigravity session a5303a2d-2a8b-4df6-8890-358d806d0e49 retains
  the draft QA, first Governance, and final Governance logs as tasks 208, 235,
  and 271.
- Environment note: the canonical Draft QA attempt also exceeded the input
  budget. The isolated Draft QA PASS/0 supplied the required pre-Capture gate.
  This observed limit qualifies the canonical draft-budget statement in
  NOTE-IMPL-02.
- Closure gate: the authorized standalone candidate passed the mandatory
  offline checks and preservation postflight. The consolidated review,
  verified recording, and explicit scoped human acceptance complete the
  package. The database-dependent checks were excluded by the offline grant.
  Git recording is a separate operation. SECURITY HOLD ACTIVE.

See the [current handoff](../current.md)
for navigation. The local acceptance postflight is retained in the Codex
visualizations for task 01a1b45e-8612-7cf1-ae0e-bbc0a8b75a66 under
orchestration-acceptance.
