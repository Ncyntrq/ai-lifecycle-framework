# Publication remediation taskboard

<a id="human-acceptance-pub-v01-rt1-remediation-accepted--2026-11-04-asiabangkok"></a>
## Human acceptance: PUB-V01 Pre-Gate 5 Runtime Remediation (RT1) accepted — 2026-11-04 (Asia/Bangkok)

[PUB-V01 Pre-Gate 5 Remediation PLAN](pub-v01-pre-gate-5-remediation-plan.md),
[Independent review record](../reviews/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.md),
[Durable snapshot](../review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.json),
and [rt1-remediation evidence](../verification-evidence/PUB-V01/rt1-remediation/README.md).

**PUB-V01 Pre-Gate 5 Runtime Remediation (RT1) ACCEPTED.**

The human explicitly stated:
> Tôi chấp thuận PUB-V01 Runtime Remediation RT1
> theo Independent Review pub-v01-pre-gate5-rt1-2026-11-04-r01.
>
> Ghi nhận Human Acceptance, xác minh governance
> và cập nhật handoff cho bước tiếp theo.
>
> Chưa Gate 5, DB, canonical S1, Git recording
> hoặc publication. SECURITY HOLD ACTIVE.

Official human acceptance confirms:
- Scope: Pre-Gate 5 Runtime Remediation (RT1) resolving NOTE-02 (console route interpreter isolation) under [pub-v01-pre-gate-5-remediation-plan.md](pub-v01-pre-gate-5-remediation-plan.md) — **ACCEPTED**.
- Candidate qualified: `E:\pvg5r01-20261030\r2\rt1\f\repo` at tree `98ddd3908df65dc35dd98175f4e17f15c94fc6ca`, exact manifest SHA-256 `5e08af8e1276ef3cfbea5f2f2169523cdaaf3e398656f410840fa1423aaeab2b`.
- Canonical task: [PUB-V01](#pub-v01--verify-a-stable-remediated-candidate) remains **BLOCKED**; AUD-01 remains **OPEN**.
- Independent review: [pub-v01-pre-gate5-rt1-2026-11-04-r01](../reviews/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.md)
  - Verdict: **PASS WITH NON-BLOCKING NOTES** (0 blocking findings; 4 non-blocking notes).
  - Note `NOTE-RT1-01`: Bounded orchestration interruption & continuation acknowledged and verified.
  - Note `NOTE-RT1-02`: Offline launcher generation (19 console executables, distlib) and RECORD synchronization boundary confirmed.
  - Note `NOTE-RT1-03`: Independent manifest hash delta (`root` and timestamp metadata only; 1,830 source files and tree OID identical) confirmed.
  - Note `NOTE-RT1-04`: Scope exclusions and security invariants strictly upheld.
- Pre-Gate 5 Missing Conditions Checklist Status:
  1. Human Acceptance of Pre-Gate 5 PLAN: SATISFIED (2026-10-30).
  2. Bounded Implementation & Materialization: SATISFIED (`E:\pvg5r01-20261030\r2\rt1\f\repo`).
  3. Git Index Stat Cache Disposition (NOTE-01): SATISFIED on `rt1` candidate (`3cc67a04...` invariant across all gates).
  4. Scoped Helper Typing Patch (NOTE-03): SATISFIED on `rt1` candidate (strict mypy 0 errors in 65 modules; 40 retention tests pass).
  5. Runtime Isolation Resolution (NOTE-02): SATISFIED on `rt1` candidate (`uv run --no-sync mypy` executes candidate interpreter `E:\pvg5r01-20261030\r2\rt1\f\repo\.venv\Scripts\python.exe`; direct/uv probes clean).
  6. Database Target Authorization: UNAUTHORIZED / BLOCKED (`localhost:55432/ai_lifecycle_m2_test` requires separate human grant).
  7. Full Runner & Canonical S1 Authority: UNAUTHORIZED / BLOCKED (requires separate human grant).
- Durable snapshot: [docs/review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.json](../review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.json).
- Preservation: Canonical repository (`e51a8c16...`), canonical runtime, predecessor envelopes (`pv01-20261029`, `pvs01-20261029`), and historical r2 evidence remain 100% byte-preserved.
- Non-permissions: This acceptance confirms completion and acceptance of RT1 runtime remediation only. It grants **NO** Gate 5 runner execution, canonical S1, database access, Git recording (staging/commit), remote push, or publication.
- Next operational step: Resolution of Gate 5 execution prerequisites (explicit database target authorization and full runner execution grant for candidate `E:\pvg5r01-20261030\r2\rt1\f\repo`).
- **SECURITY HOLD remains strictly ACTIVE; no remote push or publication authorized; delivery refs empty.**

<a id="independent-review-pub-v01-rt1-remediation--2026-11-04-asiabangkok"></a>
## Independent review: PUB-V01 Pre-Gate 5 Runtime Remediation (RT1) — 2026-11-04 (Asia/Bangkok)

[PUB-V01 Pre-Gate 5 Remediation PLAN](pub-v01-pre-gate-5-remediation-plan.md),
[Independent review record](../reviews/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.md),
[Durable snapshot](../review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.json),
and [rt1-remediation evidence](../verification-evidence/PUB-V01/rt1-remediation/README.md).

**PUB-V01 Pre-Gate 5 Runtime Remediation (RT1): READY_FOR_HUMAN_ACCEPTANCE.**
Verdict: **PASS WITH NON-BLOCKING NOTES** ([pub-v01-pre-gate5-rt1-2026-11-04-r01](../reviews/publication-PUB-V01/pub-v01-pre-gate5-rt1-2026-11-04-r01.md)).

- Qualified scope: Offline runtime remediation RT1 resolving NOTE-02 (console route interpreter isolation).
- Candidate materialized: `E:\pvg5r01-20261030\r2\rt1\f\repo` at tree `98ddd3908df65dc35dd98175f4e17f15c94fc6ca`, exact manifest SHA-256 `5e08af8e1276ef3cfbea5f2f2169523cdaaf3e398656f410840fa1423aaeab2b`.
- Runtime qualification: Offline distlib generation of 19 console launchers; `uv run --no-sync mypy` executes candidate interpreter `E:\pvg5r01-20261030\r2\rt1\f\repo\.venv\Scripts\python.exe` (native exit 0, 0 errors across 65 modules); direct and uv Python probes confirm clean executable/prefix and project namespace origins.
- Exact admission & retention: Preflight, governance (39 snapshots), cached and worktree whitespace, postflight, and last-postflight all PASS with zero findings; candidate raw index remains preserved at `3cc67a0420b915ae1fea74bcbd2a74378f0e4886dd58949d4298ba99fb4be446`. Retention suite (40 tests) and full retention audit pass.
- Preservation: Canonical repository (`e51a8c16...`), canonical runtime, predecessor envelopes (`pv01-20261029`, `pvs01-20261029`), and prior r2 evidence 100% byte-preserved.
- Exclusions & Invariants: Full runner, canonical S1, database targets, Git recording, and publication were excluded.
- Canonical task [PUB-V01](#pub-v01--verify-a-stable-remediated-candidate) remains **BLOCKED**; AUD-01 remains **OPEN**; **SECURITY HOLD ACTIVE**.

<a id="human-acceptance-pub-v01-pre-gate5-plan-accepted--2026-10-30-asiabangkok"></a>
## Human acceptance: PUB-V01 Pre-Gate 5 Remediation PLAN accepted — 2026-10-30 (Asia/Bangkok)

[PUB-V01 Pre-Gate 5 Remediation PLAN](pub-v01-pre-gate-5-remediation-plan.md),
[Independent review record](../reviews/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.md),
and [Durable snapshot](../review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.json).

**PUB-V01 Pre-Gate 5 Remediation PLAN ACCEPTED.**

The human explicitly stated:
> Tôi chấp thuận PLAN PUB-V01 Pre-Gate 5 Remediation
> theo Independent Review pub-v01-pre-gate5-plan-2026-10-30-r01.
>
> Ghi nhận Human Acceptance và xác minh governance.
> Giữ nguyên toàn bộ evidence và các điều kiện Gate 5.
>
> Chưa implementation, Git recording, full runner,
> canonical S1 hoặc DB.
>
> SECURITY HOLD ACTIVE.

Official human acceptance confirms:
- Scope: [docs/plans/pub-v01-pre-gate-5-remediation-plan.md](pub-v01-pre-gate-5-remediation-plan.md) — **ACCEPTED**.
- Canonical task: [PUB-V01](#pub-v01--verify-a-stable-remediated-candidate) remains **BLOCKED**; AUD-01 remains **OPEN**.
- Independent review: [pub-v01-pre-gate5-plan-2026-10-30-r01](../reviews/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.md)
  - Verdict: **PASS WITH NON-BLOCKING NOTES** (0 blocking findings for plan scope; 3 non-blocking notes).
  - Note `NOTE-01`: Rehearsal and procedural hygiene for stat cache on future candidate admission accepted.
  - Note `NOTE-02`: Windows Python runtime copying script wrapper caution acknowledged.
  - Note `NOTE-03`: Separation between plan acceptance and candidate execution authority reaffirmed.
- Pre-Gate 5 Missing Conditions Checklist (All 6 prerequisites strictly preserved):
  1. Human Acceptance of Pre-Gate 5 PLAN: SATISFIED by this acceptance.
  2. Bounded Implementation Grant: PENDING / UNAUTHORIZED (creation of fresh root `E:\pvg5r01-20261030`, patch application, isolated `.venv` provisioning).
  3. Git Index Stat Cache Disposition: REHEARSAL / PENDING on new candidate.
  4. Runtime Isolation Resolution: PENDING qualification on new candidate `.venv`.
  5. Database Target Authorization: UNAUTHORIZED / BLOCKED (`localhost:55432/ai_lifecycle_m2_test`).
  6. Full Runner & Canonical S1 Authority: UNAUTHORIZED / BLOCKED.
- Durable snapshot: [docs/review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.json](../review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.json).
- Preservation: Canonical repository, predecessor candidate `E:\pv01-20261029`, and accepted candidate `E:\pvs01-20261029` remain 100% byte-preserved.
- Non-permissions: This acceptance adopts the PLAN only. It grants **NO** implementation, candidate materialization, patch application, staging, commit, full runner execution, canonical S1, database access, remote push, or publication.
- Next operational step: Separate explicit implementation and materialization grant for fresh candidate root `E:\pvg5r01-20261030`, applying `typing-proposal.patch`, provisioning isolated `.venv`, and executing admission gates.
- **SECURITY HOLD remains strictly ACTIVE; no remote push or publication authorized; delivery refs empty.**

<a id="independent-review-pub-v01-pre-gate5-plan--2026-10-30-asiabangkok"></a>
## Independent review: PUB-V01 Pre-Gate 5 Remediation PLAN — 2026-10-30 (Asia/Bangkok)

[PUB-V01 Pre-Gate 5 Remediation PLAN](pub-v01-pre-gate-5-remediation-plan.md),
[Independent review record](../reviews/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.md),
and [Durable snapshot](../review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.json).

**PUB-V01 Pre-Gate 5 Remediation PLAN: READY_FOR_HUMAN_ACCEPTANCE.**
Verdict: **PASS WITH NON-BLOCKING NOTES** ([pub-v01-pre-gate5-plan-2026-10-30-r01](../reviews/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.md)).

Evaluates the bounded work package addressing NOTE-01 (stat cache), NOTE-02 (runtime isolation), and NOTE-03 (helper typing errors).
Predecessor candidate `E:\pv01-20261029` and accepted candidate `E:\pvs01-20261029` remain untouched.
No candidate created, no patch applied, no Gate 5 execution.
Canonical PUB-V01 remains BLOCKED; AUD-01 remains OPEN; SECURITY HOLD ACTIVE.

<a id="human-acceptance-pub-v01-successor-candidate-milestone-23-accepted--2026-10-30-asiabangkok"></a>
## Human acceptance: PUB-V01 successor candidate Milestone 2–3 accepted — 2026-10-30 (Asia/Bangkok)

[PUB-V01 successor candidate PLAN](pub-v01-successor-candidate-plan.md),
[Independent review record](../reviews/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.md),
and [Durable snapshot](../review-snapshots/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.json).

**PUB-V01 successor candidate selection remediation Milestone 2–3 ACCEPTED.**

The human explicitly stated:
> Tôi chấp thuận implementation PUB-V01 Milestone 2–3
> theo Independent Review pub-v01-m2-m3-2026-10-30-r01.
>
> Ghi nhận Human Acceptance và xác minh governance.
> Giữ nguyên các blockers trước Gate 5.
>
> Chưa remediation, Git recording hoặc Gate 5.
> SECURITY HOLD ACTIVE.

Official human acceptance confirms:
- Scope: Milestone 2 & Milestone 3 implementation of [docs/plans/pub-v01-successor-candidate-plan.md](pub-v01-successor-candidate-plan.md) — **ACCEPTED**.
- Successor candidate materialized: `E:\pvs01-20261029\final\repo` at tree `7c84f6f55fb3c53bf51974449a0984c3e05f8757`, exact manifest SHA-256 `fc21f90652065887c740e15e111101b859796c7eb9e653c78367db9252623109`, selection manifest `2b93280bd6c305d035a77bd138aef40efaea7ddcaebeb6836450cd7113ae541d`.
- Canonical task: [PUB-V01](#pub-v01--verify-a-stable-remediated-candidate) remains **BLOCKED**; AUD-01 remains **OPEN**.
- Independent review: [pub-v01-m2-m3-2026-10-30-r01](../reviews/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.md)
  - Verdict: **PASS WITH NON-BLOCKING NOTES** (0 blocking findings for M2–M3 scope; 4 findings with explicit separation between M2–M3 acceptance and Gate 5 blockers).
  - Note `NOTE-01`: Raw Git index stat-cache mutation identified as Gate 5 blocker; M2–M3 acceptance confirms candidate materialization and postflight integrity.
  - Note `NOTE-02`: Runtime isolation and editable `.pth` dependency identified as Gate 5 blocker.
  - Note `NOTE-03`: Scoped typing errors in `scripts/check_pub_v01_retention.py` identified as Gate 5 blocker.
  - Note `NOTE-04`: Candidate governance interruption/clean resume verified.
- Pre-Gate 5 Missing Conditions Checklist (All 6 prerequisites strictly preserved):
  1. Human Acceptance for M2–M3: SATISFIED by this acceptance.
  2. Git Index Stat Cache Disposition: UNRESOLVED / BLOCKED.
  3. Runtime Isolation Resolution: DEFECTIVE / BLOCKED (`.pth`).
  4. Scoped Typing Remediation: UNRESOLVED / BLOCKED (8 errors).
  5. Database Target Authorization: UNAUTHORIZED / BLOCKED (`localhost:55432/ai_lifecycle_m2_test`).
  6. Full Runner & Canonical S1 Authority: UNAUTHORIZED / BLOCKED.
- Durable snapshot: [docs/review-snapshots/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.json](../review-snapshots/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.json).
- Non-permissions: This acceptance adopts M2–M3 implementation only. It grants **NO** remediation, Git recording (no staging/commit), Gate 5 execution, full runner, database access, remote push, or publication.
- Next operational step: Separate remediation grants for pre-Gate 5 blockers (typing fix for helper, stat-cache index disposition, runtime isolation resolution) and resource/execution authorizations.
- **SECURITY HOLD remains strictly ACTIVE; no remote push or publication authorized; delivery refs empty.**

<a id="human-acceptance-pub-v01-successor-candidate-plan-accepted--2026-10-29-asiabangkok"></a>
## Human acceptance: PUB-V01 successor candidate PLAN accepted — 2026-10-29 (Asia/Bangkok)

[PUB-V01 successor candidate PLAN](pub-v01-successor-candidate-plan.md),
[Independent review record](../reviews/publication-PUB-V01/pub-v01-plan-2026-10-29-r01.md),
and [Durable snapshot](../review-snapshots/publication-PUB-V01/pub-v01-plan-2026-10-29-r01.json).

**PUB-V01 successor candidate selection remediation PLAN ACCEPTED.**

The human explicitly stated:
> Tôi chấp nhận PLAN PUB-V01 Successor Candidate
> theo Independent Review pub-v01-plan-2026-10-29-r01.
>
> Ghi nhận Human Acceptance và xác minh theo
> repository governance.
>
> Chưa implementation, materialization hoặc Git recording.
> SECURITY HOLD ACTIVE.

Official human acceptance confirms:
- Scope: [docs/plans/pub-v01-successor-candidate-plan.md](pub-v01-successor-candidate-plan.md) — **ACCEPTED**.
- Canonical task: [PUB-V01](#pub-v01--verify-a-stable-remediated-candidate) remains **BLOCKED**; AUD-01 remains **OPEN**.
- Independent review: [pub-v01-plan-2026-10-29-r01](../reviews/publication-PUB-V01/pub-v01-plan-2026-10-29-r01.md)
  - Verdict: **PASS WITH NON-BLOCKING NOTES** (0 blocking findings, 4 non-blocking notes).
  - Note `NOTE-01`: Raw Git index discrepancy confirmed as stat-cache update (zero blob, mode, flag or tree change across 1,806 entries); disposition accepted: preserve predecessor candidate untouched as immutable evidence and enforce process-local `GIT_OPTIONAL_LOCKS=0` on successor candidate (`E:\pvs01-20261029`).
  - Note `NOTE-02`: Runtime isolation and editable `.pth` resolution acknowledged as Gate 5 prerequisite.
  - Note `NOTE-03`: Active consumer boundary verified; retention helper extraction required for historical raw bytes.
  - Note `NOTE-04`: Governance integrity verified via `check_agent_state.py` PASS / exit 0 (39 review snapshots).
- Durable snapshot: [docs/review-snapshots/publication-PUB-V01/pub-v01-plan-2026-10-29-r01.json](../review-snapshots/publication-PUB-V01/pub-v01-plan-2026-10-29-r01.json).
- Non-permissions: This acceptance adopts the PLAN and disposition only. It grants **NO** implementation, package creation, notice generation, candidate materialization (`E:\pvs01-20261029`), staging, commit, push, or publication.
- Next operational step: Separate explicit implementation and materialization grant for Milestone 2 (Retention & Bounded Tooling) and Milestone 3 (Successor Selection & Admission).
- **SECURITY HOLD remains strictly ACTIVE; no remote push or publication authorized; delivery refs empty.**


## PUB-V01 successor candidate PLAN -- 2026-10-29 (Asia/Bangkok)

**Planning deliverable: READY_FOR_REVIEW. PUB-V01 remains BLOCKED.** The human
explicitly authorized PLAN using GOV-EP-003 lossless retention/reference notices,
delegated baseline/manifest/verification/governance design, and required stopping
before implementation. The [successor specification](pub-v01-successor-candidate-plan.md) proposes
295 successor-only notice substitutions, seven complete retained evidence bundles,
a complete predecessor/new-file inclusion map and fresh GOV-ISO admission.
Original canonical evidence and predecessor source bytes remain protected.

Read-only inventory matched all 1,806 predecessor source hashes and logical index;
287,992 raw diagnostics on 295 paths match the historical object-diff receipt.
These counts are not an aggregate policy verdict. After a planning Git status
read, raw candidate index differs from its manifest pin; no immediate before-copy
exists to prove cause or stat-only drift. The plan discloses this preservation
limitation and requires independent disposition before materialization. No old
manifest was rebound and no index restore was attempted.

Next: independent PLAN review, then human acceptance and a separate exact
implementation/materialization grant. No packages/notices/successor created;
no full runner, mypy, DB, install, CI, stage, commit or push. Review/acceptance and
PUB-V01 execution/resource gates remain open. SECURITY HOLD ACTIVE; delivery
refs remain empty. This additive entry supersedes earlier planning-next wording
only; historical evidence, product state and publication hold are unchanged.


## PUB-V01 Definition of Ready preparation -- 2026-10-29 (Asia/Bangkok)

The human requested bounded DoR preparation and delegated candidate, manifest and
test-condition discovery; full runner, mypy and DB still require separate grants.
The [preparation specification](pub-v01-definition-of-ready.md) resolves all eight elements,
selects current raw source plus accepted governance overlays/evidence, and defines
the exact DB fixture effects and remaining resource/execution grants. Initial
governance check PASS / exit 0 (38 records, five historical warnings). Final
selection manifest and offline QA receipts are retained under
`docs/verification-evidence/PUB-V01/dor-20261029/`; these new outputs are excluded
from their own candidate. A frozen selection is not a GOV-ISO runnable envelope.

PUB-V01 remains BLOCKED for execution. Exact executable materialization, trusted
runtime, renewed full-run/mypy, existing dedicated DB and specialized assurance
permissions remain gates; native host/admin authority is conditional on capability.
No code repair, application tests, mypy, DB, install/sync, CI, stage, commit, push
or publication is performed. Independent review/human acceptance remain pending.
This preparation supersedes the earlier assessment-only next step, not historical
results or task states. SECURITY HOLD ACTIVE; delivery refs remain empty.


## PUB-D02 human decision and PUB-V01 readiness -- 2026-10-29 (Asia/Bangkok)

Direct human instruction:

> Tôi chấp thuận PUB-D02 theo chính sách bảo mật đã thống nhất:
> không công khai thông tin cá nhân, không phân phối hoặc
> phát hành; chỉ lưu giữ nội bộ trong repository riêng tư.
>
> Ghi nhận quyết định và hoàn tất verification theo governance.
> Sau đó đánh giá readiness của PUB-V01, chưa triển khai.
>
> Không staging, commit, push hoặc publication.
> SECURITY HOLD ACTIVE.

**PUB-D02 DONE; AUD-06 exposure/delivery decision RESOLVED for private retention only.**
No personal information may be made public; no distribution or release is allowed.
Existing author/committer metadata and development-path text remain internal in
this private repository. No content redaction or history rewrite was requested
or performed. Delivery scope is empty: no branch, tag, history or internal Codex
ref is approved for delivery. Any future exposure/delivery change needs a new
explicit decision and separately bounded remediation/verification if applicable.
The immutable 2026-10-16 audit retains FAIL and its original AUD-06 observation.
This is authorized recording of the human choice, not independent agent approval.

**PUB-V01 readiness: BLOCKED for execution; specification is sufficient.**
PUB-001/002/003/004 and PUB-D01/D02 are DONE for their recorded scopes. Accepted
GOV-ISO-001 provides a historical isolation mechanism, not a current candidate.
Remaining gates are (1) an exact stable final candidate and revision/diff/history/
ref manifest incorporating intended changes while excluding unrelated dirty work;
(2) a separate PUB-V01 execution grant, including renewed exact mypy/standard-runner
authority covering the formerly exhausted S1 check; (3) exact existing dedicated
development/test DB identity and permitted operations, with fixture effects checked
before DB access; destructive migration tests need separate disposable-target
proofs and authority; (4) identified trusted tools/sources and allowed read-only
scope for specialized secret/advisory/license/build assurance, with unavailable
coverage reported explicitly. Linux CI requires separate dispatch authority.
Independent candidate readiness review and separate human acceptance remain the
completion gates after execution. Historical runner PASS does not verify current
bytes. This request authorizes readiness assessment only: no PUB-V01 execution,
new candidate capture, application tests, mypy, DB, install/sync or CI dispatch.

SECURITY HOLD ACTIVE. No staging, commit, push, publication, remote, branch/worktree,
history or security-setting mutation. Product state and gates are unchanged.

Verification and preservation receipts are linked from the active ExecPlan.


## PUB-D01 and PUB-004 Local Git Recording -- 2026-10-29 (Asia/Bangkok)

The human explicitly authorizes Local Git Recording for accepted PUB-D01 and
PUB-004 / AUD-05, delegates bounded commit selection, requires preservation of
unrelated work and repository verification, and retains SECURITY HOLD ACTIVE.
This grant supersedes earlier no-Git restrictions for this recording only.
No push, remote change, publication, branch/worktree change or CI dispatch is
authorized. PUB-D01/PUB-004 remain DONE; AUD-05 remains CLOSED. PUB-D02, PUB-V01
and all product/resource gates are unchanged.

### Progress and selected scope

One atomic documentation commit records the maintainer decision, accepted
implementation, human acceptance, derived navigation and existing independent
review/snapshot pair aud05-pub004-2026-10-29-r01. The ten selected paths are
README.md, CONTRIBUTING.md, CHANGELOG.md, SECURITY.md, docs/agent/current_stage.md,
docs/current.md, docs/plans/publication-remediation-tasks.md,
docs/plans/publication-remediation.md, and that pair under
docs/reviews/publication-PUB-004/ and docs/review-snapshots/publication-PUB-004/.
The four reviewed policy/onboarding files and both evidence files retain their
exact pre-recording bytes. Historical working-tree/pending-review wording in the
accepted changelog describes its implementation-time snapshot; the later review,
acceptance and containing Git commit supply current evidence.

### Surprises & Discoveries / Decision Log

Baseline HEAD is eb89eecbe0f2f59c286a6e80cf08f5b90be5ac4a on main, with an empty
staged delta and 1,805 tracked/untracked files inventoried. docs/current.md mixes
the 136-line PUB-D01/PUB-004 prefix with older unrelated changes. Only that prefix
and this receipt are selected against HEAD; its remaining baseline bytes stay
outside the commit. Other dirty governance plans, tooling, tests and evidence
remain untouched. The human authorized compatibility anchor repairs and verification environment
recovery. Two additive HTML anchors in the ExecPlan/current handoff preserve
links from immutable evidence; current_stage.md points to the existing heading.
No accepted prose, reviewed policy file, review record or snapshot is changed.
Earlier blocked attempts remain retained in external receipts. The remaining
subject edits in this operation are this additive receipt
in the taskboard, ExecPlan and current handoff; no implementation is revised.

### Verification and Outcomes & Retrospective

Preflight governance text PASS / exit 0 validates 38 records with five historical
compatibility warnings and no errors. Raw worktree/cached Git whitespace checks
PASS / exit 0. Final offline gates cover governance JSON, both whitespace policy
modes, raw Git, UTF-8/control-byte/Markdown/link QA including untracked subjects,
reviewed-byte equality, exact staged contents and preservation of the baseline.
The retained receipts own each executed command, exit and result; any required
failure blocks the commit. Postflight checks the actual parent/tree, exact ten
changed paths and blob modes/hashes, empty staged delta, unchanged branch/remotes
and protected working files. The containing commit plus successful postflight
establish local recording completion without a self-referential commit hash.

Application/full runner, mypy, pytest, DB, migrations, install/service execution
and CI are SKIPPED by this documentation-only scope. No fresh independent review,
new human acceptance or publication readiness is claimed. Next: report the local
commit and verification, then stop. SECURITY HOLD ACTIVE; no publication.

[Local recording receipts](C:/Users/Nguyen/.codex/visualizations/2026/10/29/01a186a0-f2c6-73f2-9ba5-0d370dc9b117/pub-recording/).

## PUB-004 human acceptance and completion -- 2026-10-29 (Asia/Bangkok)

Human acceptance received: canonical task PUB-004 is DONE; finding AUD-05 is CLOSED.
Bound to Independent Review [aud05-pub004-2026-10-29-r01](../reviews/publication-PUB-004/aud05-pub004-2026-10-29-r01.md) (verdict PASS)
and durable snapshot [aud05-pub004-2026-10-29-r01.json](../review-snapshots/publication-PUB-004/aud05-pub004-2026-10-29-r01.json).
Implementation of development onboarding and policy documentation (`README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `SECURITY.md`)
is accepted under maintainer decision PUB-D01. Local Git recording separate; no commit or publication. SECURITY HOLD ACTIVE.

### Progress and milestone mapping

- [x] FIND-PUB004-01: replace the vertical-tab byte in CONTRIBUTING.md with literal `\v`; verified 0 control characters.
- [x] FIND-PUB004-02: reconcile detailed status with IN_PROGRESS and READY_FOR_REVIEW gate.
- [x] Independent re-review completed: aud05-pub004-2026-10-29-r01 PASS.
- [x] Review recording and durable snapshot captured under repository governance.
- [x] Human acceptance received: PUB-004 DONE; AUD-05 CLOSED.
- [ ] Git recording: separate authorization required.

## PUB-004 findings remediation -- 2026-10-29 (Asia/Bangkok)

The human authorizes remediation of FIND-PUB004-01 and FIND-PUB004-02 only,
verification including untracked files, and delivery at READY_FOR_REVIEW for
independent re-review. SECURITY HOLD ACTIVE; no Git recording or publication.

### Progress and finding mapping

- [x] FIND-PUB004-01: replace the vertical-tab byte in CONTRIBUTING.md with the
  literal backslash and v in the scripts/verify.ps1 path; verify exact command bytes.
- [x] FIND-PUB004-02: reconcile the detailed PUB-004 status with IN_PROGRESS and
  the READY_FOR_REVIEW gate, retaining independent re-review/human acceptance.
- [ ] Independent re-review and reviewer-confirmed closure; AUD-05 remains open.

### Surprises & Discoveries

The read-only external review issued FAIL, one BLOCKING and one NON-BLOCKING
finding. Its supplied report was located through the ai-lifecycle-framework chat
and its attached text; no repository review record was authored. FIND-PUB004-01
confirmed an authoring escape bug. Historical PASS receipts omitted raw control-
byte detection and cannot establish absence of that defect. Preserve those logs.
NOTE-PUB004-01's repository checker gap is outside this bounded remediation;
explicit local QA covers tracked and untracked subject bytes without changing tooling.

### Decision Log

2026-10-29: apply only the two authorized findings. Keep README.md, CHANGELOG.md
and SECURITY.md byte-identical to the remediation baseline. Preserve private/no-
public-license/no-formal-reporting policy, code, metadata, lockfile, CI and all
review evidence. Canonical PUB-004 remains IN_PROGRESS; prior FAIL remains FAIL.

### Verification and Outcomes & Retrospective

[Remediation receipts](C:/Users/Nguyen/.codex/visualizations/2026/10/28/01a18393-989f-7d92-894a-f1fdccd8d45d/pub004-remediation/)
retain baseline/original bytes, exact edits, per-command logs/exits and final
results.json with subject hashes. Required checks cover both governance modes,
both whitespace policy modes, raw Git, full raw-byte control-character and UTF-8
scans on all seven tracked/untracked subjects, new-text whitespace/fences/links,
exact command bytes, exact edit replay and protected inventory/HEAD/raw/logical
index preservation. Results.json records actual outcomes; any required failure
prevents READY_FOR_REVIEW. No application/full runner/mypy/DB/CI/install/service
execution; migration/recovery not applicable. After PASS, stop at
READY_FOR_REVIEW for independent re-review; this is no self-approval or acceptance.

## PUB-004 implementation -- 2026-10-29 (Asia/Bangkok)

The human authorizes PUB-004 implementation and verification under its existing
specification and recorded PUB-D01 decision, stopping at READY_FOR_REVIEW.
This supersedes the preceding grant's PUB-004 exclusion only. No staging, commit
or publication is authorized. SECURITY HOLD ACTIVE.

PUB-003 and PUB-D01 are DONE. All eight readiness elements resolve through the
canonical PUB-004 specification, shared requirements and PUB-D01 decision.
Scope: README.md, CONTRIBUTING.md, CHANGELOG.md, SECURITY.md, plus bounded
updates to the publication taskboard, ExecPlan and docs/current.md.
LICENSE, pyproject.toml, lockfile, CI, code/tests and immutable evidence remain
protected. No public license, contact channel or release is invented.

Implementation is complete; READY_FOR_REVIEW delivery is conditional on all
required offline checks passing in the retained verification receipt. Canonical
PUB-004 is IN_PROGRESS until independent review and human acceptance; AUD-05
remains open. No independent review or acceptance is supplied by the author.

### Progress

- [x] Reconcile scope with private retention and no public license/reporting channel.
- [x] Document actual internal services, deferred lifecycle work and health API.
- [x] Add locked setup, contribution gates and Unreleased development history.
- [ ] Independent review, separate recording, human acceptance and DONE.

### Surprises & Discoveries

The HTTP app exposes /health only; internal services are not lifecycle HTTP APIs.
The health response reflects APP_ENV and does not establish database readiness.
The existing README database safety guidance is retained byte-for-byte.

### Decision Log

2026-10-29: execute the explicit PUB-004 grant using the existing specification.
No new WP mapping or architecture decision is needed. No LICENSE or package
metadata change is applicable under PUB-D01; the CI identity guard stays intact.

### Verification and Outcomes & Retrospective

Documentation-only QA: both governance modes, both whitespace policy gates,
raw Git checks, UTF-8/new-text whitespace/fences/links, exact replay, protected
hashes and unchanged HEAD/index. Commands, outputs, exits, baseline and subject
hashes are retained in
[verification receipts](C:/Users/Nguyen/.codex/visualizations/2026/10/28/01a18393-989f-7d92-894a-f1fdccd8d45d/pub004/).
results.json owns executed results; any required failure blocks delivery.
Application/full runner/mypy/DB/CI/install/service execution is SKIPPED by scope;
migration/recovery is not applicable. Next: independent documentary review of
this seven-file delta against the retained pre-edit originals, then separate
recording and human acceptance. PUB-D02/PUB-V01 and product gates are unchanged.

This is the canonical task/state record for the bounded **publication remediation**
workstream created on 2026-10-16 (Asia/Bangkok). It is separate from the canonical
[4.2B taskboard](checkpoint-4.2b-tasks.md); it changes no product milestone,
accepted design, exhausted retry, review verdict or SECURITY HOLD.
Implementation detail and shared requirements are in the
[ExecPlan](publication-remediation.md). Finding authority is the immutable
[audit publication-readiness-audit / 2026-10-16-r01](../reviews/publication-readiness-audit/2026-10-16-r01.md).

## Authorization ledger and current selection

<a id="pub-004-human-acceptance-and-completion--2026-10-29"></a>
### PUB-004 / AUD-05 human acceptance and completion — 2026-10-29 (Asia/Bangkok)

Direct human instruction in this acceptance chat:

> Tôi chấp nhận implementation PUB-004 / AUD-05
> theo Independent Review aud05-pub004-2026-10-29-r01.
>
> Ghi nhận Human Acceptance, hoàn tất trạng thái canonical
> theo repository governance và thực hiện verification.
>
> Chưa Git recording hoặc publication.
> SECURITY HOLD ACTIVE.

**PUB-004 DONE; AUD-05 CLOSED; human acceptance RECEIVED.**
The accepted scope is the public onboarding and policy documentation specified in
[PUB-004](#pub-004--complete-public-onboarding-and-policy-documentation) and independently reviewed in
[`aud05-pub004-2026-10-29-r01`](../reviews/publication-PUB-004/aud05-pub004-2026-10-29-r01.md), verdict
**PASS**, with durable snapshot retained in
[`aud05-pub004-2026-10-29-r01.json`](../review-snapshots/publication-PUB-004/aud05-pub004-2026-10-29-r01.json).

Current selection: **none for execution**. Canonical `PUB-004` transition to **DONE** is complete.
Finding **AUD-05** is **CLOSED** for this reviewed scope.

All eight DoR and DoD elements are fully satisfied. The delivery provides an accurate, factual development
entrypoint in `README.md`, contribution and review-loop gates in `CONTRIBUTING.md`, an unreleased development
snapshot in `CHANGELOG.md`, and explicit vulnerability reporting boundaries in `SECURITY.md`. All policy
statements strictly reflect the maintainer's recorded decision [PUB-D01](#pub-d01-human-decision--2026-10-29)
(individual copyright ownership, private retention, no public reuse/distribution, no public license, no formal
security reporting channel). Excluded scopes (`pyproject.toml`, `uv.lock`, `.github/workflows/ci.yml`, `src/`, `tests/`)
remain untouched. Predecessor findings FIND-PUB004-01 and FIND-PUB004-02 are confirmed resolved and closed.

Offline verification (governance checker, worktree and cached whitespace policy gates, raw Git checks, UTF-8/control-character QA) PASS.
Git recording remains a separate grant; this acceptance authorizes no staging, commit, push, or publication.
Other tasks (PUB-D02, PUB-V01) retain their independent gates. **SECURITY HOLD ACTIVE.**

<a id="pub-d01-human-decision--2026-10-29"></a>
### PUB-D01 human decision and authorized recording -- 2026-10-29 (Asia/Bangkok)

> Tôi phê duyệt quyết định PUB-D01:
>
> Tôi sở hữu bản quyền ai-lifecycle-framework với tư cách cá nhân.
> Dự án tiếp tục private, chưa cho phép phân phối hoặc tái sử dụng
> công khai, chưa cấp public license và chưa hỗ trợ kênh báo cáo
> bảo mật chính thức.
>
> Ghi nhận quyết định theo repository governance và hoàn tất
> verification. Chưa triển khai PUB-004 hoặc Git recording.
>
> SECURITY HOLD ACTIVE.

**PUB-D01 DONE: actual human decision received and recorded.** This is the
maintainer's individual ownership statement, not an agent's legal determination
or third-party ownership attestation. The repository remains private; public
distribution/reuse is not permitted, no public license is granted, and no formal
security reporting channel is supported. No license identifier, license text,
contact address or organization attribution is invented; none is approved for
publication by this decision. All required PUB-D01 policy inputs are answered.

Downstream scope remains PUB-004's existing README.md, CONTRIBUTING.md,
CHANGELOG.md and SECURITY.md documentation boundary, only under a separate grant
consistent with this private/no-public-license/no-supported-channel decision.
LICENSE creation and pyproject.toml license/associated metadata changes are not
authorized; no exact license text or metadata value was approved. No README,
policy file, package metadata or CI change occurs in this recording.

PUB-003 is DONE and PUB-D01's decision prerequisite is now satisfied. PUB-004
remains BLOCKED for execution: the human explicitly excludes implementation.
Its earlier PUB-D01/PUB-003 blocker wording below describes the pre-decision
baseline; a later implementation grant must reconcile scope with this decision.
AUD-05 remains open pending applicable documentation, independent review and
human acceptance; this decision closes only PUB-D01. PUB-D02, PUB-V01 and all
product/resource gates remain unchanged. Current selection: none for execution.

Authorized writes are this taskboard, the publication ExecPlan and current
handoff only. Verification uses offline governance, whitespace and document/
link/preservation checks; no application/full runner, mypy, DB, install/network,
review record, snapshot, Git recording or publication operation is included.
Verification receipts are linked from the active ExecPlan; a missing or failed
required result prevents a verification-complete claim. SECURITY HOLD ACTIVE.

<a id="pub-003-human-acceptance-and-completion--2026-10-28"></a>
### PUB-003 / AUD-04 human acceptance and completion — 2026-10-28 (Asia/Bangkok)

Direct human instruction in this acceptance chat:

> Tôi chấp nhận implementation WP-PUB-04 / PUB-003 / AUD-04
> theo Independent Review wp-pub-04-2026-10-28-r01.
>
> Ghi nhận Human Acceptance theo repository governance.
> Bảo toàn review record, snapshot và các thay đổi hiện có.
>
> Chưa thực hiện Git recording hoặc publication.
> SECURITY HOLD ACTIVE.

**PUB-003 DONE; WP-PUB-04 ACCEPTED; human acceptance RECEIVED.**
The accepted scope is the current Git and review summary reconciliation specified in
[`WP-PUB-04`](../work-packages/publication/WP-PUB-04.md) and independently reviewed in
[`wp-pub-04-2026-10-28-r01`](../reviews/WP-PUB-04/wp-pub-04-2026-10-28-r01.md), verdict
**PASS WITH NON-BLOCKING NOTES** (notes `NOTE-PUB04-I01` and `NOTE-PUB04-I02`), with durable snapshot
retained in [`wp-pub-04-2026-10-28-r01.json`](../review-snapshots/WP-PUB-04/wp-pub-04-2026-10-28-r01.json).

Current selection: **none for execution**. Canonical `PUB-003` transition to **DONE** is complete.
Finding **AUD-04** is **CLOSED** for this reviewed scope.

All eight DoR and DoD elements are fully satisfied. The reconciliation aligns README, current handoff,
agent stage, and checkpoint 4.2B with canonical Git history (root `8d0a4571496e4c945e430abc1220984853463d70`
and subsequent local commits through `e987e6b810e187f143912cd80562c349635c4501`), removes stale requests for
already recorded B2-06 review, and distinguishes completed review/commits from unproven human acceptance.
Derived binding in `docs/agent/current_stage.md` accurately binds the reconciled `docs/plans/checkpoint-4.2b.md`.
All historical handoffs, review records, snapshots, and product states are preserved.

Offline verification (governance checker, worktree and cached whitespace policy gates, raw Git checks) PASS.
Git recording remains a separate grant; this acceptance authorizes no staging, commit, push, or publication.
Other tasks (PUB-004, PUB-D01/D02, PUB-V01) retain their independent gates. **SECURITY HOLD ACTIVE.**

<a id="pub-003-implementation-grant--2026-10-28"></a>
### PUB-003 implementation grant -- 2026-10-28

Direct human instruction:

> Tôi ủy quyền triển khai WP-PUB-04 / PUB-003 / AUD-04
> theo PLAN và mapping đã ACCEPTED.
>
> Tự thực hiện remediation và verification theo repository governance.
> Dừng tại READY_FOR_REVIEW để Independent Review.
>
> Không staging, commit hoặc publication.
> SECURITY HOLD ACTIVE.

Current selection: **PUB-003 IN_PROGRESS; WP-PUB-04 READY_FOR_REVIEW**. All eight DoR
elements resolve through accepted [WP-PUB-04](../work-packages/publication/WP-PUB-04.md#implementation-execution--2026-10-28)
and canonical PUB-003/shared requirements. PLAN review/mapping acceptance are
complete; this grant supplies separate implementation authority. Fresh baseline:
main / e987e6b810e187f143912cd80562c349635c4501, empty index, 1,798-file inventory.
Preflight governance PASS / exit 0, five historical compatibility warnings.
Implementation is complete and offline verification PASS; the specification
retains commands/exits, five warnings, the superseded drift failure, exact delta
and preservation evidence. Stop for fresh Independent Review; AUD-04 is open.

Only four canonical documentation subjects and three tracking files are writable.
Offline governance, whitespace and document/link/preservation QA are permitted;
full runner, mypy, DB, installs/network and product work are excluded. AUD-04
remains open; implementation review, human acceptance and completion recording
are separate. Earlier PLAN-only TODO/no-selection statements below describe
their dated grants. No staging/commit/publication. **SECURITY HOLD ACTIVE.**

<a id="pub-003-plan-human-acceptance-and-mapping-adoption--2026-10-28"></a>
### WP-PUB-04 PLAN human acceptance and mapping adoption — 2026-10-28 (Asia/Bangkok)

Direct human instruction:
> Tôi chấp nhận PLAN WP-PUB-04 và mapping PUB-003 / AUD-04 theo Independent Review wp-pub-04-plan-2026-10-28-r01.

**WP-PUB-04 PLAN and mapping to PUB-003 / AUD-04 ACCEPTED and ADOPTED.**
The adopted specification is [`WP-PUB-04`](../work-packages/publication/WP-PUB-04.md),
independently reviewed in [`wp-pub-04-plan-2026-10-28-r01`](../reviews/WP-PUB-04/wp-pub-04-plan-2026-10-28-r01.md),
verdict **PASS WITH NON-BLOCKING NOTES** (notes `NOTE-PUB04-01` and `NOTE-PUB04-02`),
with durable snapshot retained in [`wp-pub-04-plan-2026-10-28-r01.json`](../review-snapshots/WP-PUB-04/wp-pub-04-plan-2026-10-28-r01.json).

The mapping `WP-PUB-04 -> PUB-003 / AUD-04` is formally adopted into the repository
work package registry and roadmap. Roadmap labels `WP-PUB-02` (runner integration)
and `WP-PUB-03` (candidate re-audit) remain preserved.

Current selection: **none for execution**. Canonical `PUB-003` remains **TODO**;
`AUD-04` remains **open**. This acceptance covers the planning specification and
mapping only; it grants no implementation authorization, target file modifications,
Git staging, commit, push, or publication. Implementation requires a separate
explicit grant. **SECURITY HOLD ACTIVE.**

<a id="pub-003-plan-authorization-and-proposed-wp-mapping--2026-10-28"></a>
### PUB-003 PLAN authorization and proposed WP mapping - 2026-10-28

The human explicitly authorizes PLAN for PUB-003: reconcile roadmap, canonical
task and governance; resolve an appropriate WP mapping without changing approved
scope; prepare specification and necessary PLAN documentation; stop at
READY_FOR_REVIEW before implementation. SECURITY HOLD ACTIVE.

[Proposed WP-PUB-04 specification](../work-packages/publication/WP-PUB-04.md)
maps only existing PUB-003 / AUD-04. WP-PUB-02 already names diagnostics/runner
integration on the roadmap; WP-PUB-03 names candidate re-audit. Those scopes
remain intact. The new mapping is proposed pending independent PLAN review and
human acceptance, not silently adopted.

Current selection is PUB-003 PLAN only. Canonical implementation state remains
TODO; the existing PUB-003 entry and eight readiness elements are unchanged.
No implementation IN_PROGRESS/DONE transition or AUD-04 closure is recorded.
The PLAN scope is six documentation files listed in the specification; necessary
handoffs are additive and preserve all existing work. Offline QA precedes
independent PLAN review. Review recording, human acceptance, implementation
and Git recording remain separate operations with their applicable authority.

### Documentation closure local Git recording - 2026-10-28 (Asia/Bangkok)

The human separately authorizes local Git recording for the ACCEPTED
GOV-EP-004 / WP-PUB-01 documentation closure: the three closure documents
and existing `gov-doc-closure-2026-10-28-r01` review/snapshot only. The
[recording handoff](../current.md#documentation-closure-local-git-recording---2026-10-28-asiabangkok)
defines content selection, fresh verification and preservation boundaries.
All unrelated uncommitted work remains outside the selected delta. Earlier
no-Git statements apply to their historical grants. This records no new
acceptance or task transition. **SECURITY HOLD ACTIVE; no publication.**

### GOV-EP-004 and WP-PUB-01 local recording closure — 2026-10-28 (Asia/Bangkok)

The current human grant authorizes documentation-only governance closure in
`docs/current.md`, `docs/work-packages/README.md` and this taskboard, including a
narrow additive update to the protected current handoff. Preserve all prior
content and unstaged changes; no review/snapshot/code/test edit or Git write.

**PUB-002 remains DONE; WP-PUB-01 remains ACCEPTED; local Git recording is
COMPLETE.** This reconciles the earlier separate/pending Git statements with
verified commit `3491f68807f45c390ee74567aca0ae44f0815304`, direct child of
`1b893beeec0dda1ceaa6017e1f4816f4507e8f9f`, tree
`4e87fd3c6db574f88d8e34013b3b69c26313ea92`, exactly 162 paths.
The prior [human acceptance](#wp-pub-01--pub-002-human-acceptance-and-completion--2026-10-26-asiabangkok)
and [independent PASS review](../reviews/WP-PUB-01/wp-pub-01-2026-10-26-r01.md)
remain the acceptance/finding-closure authority; Git recording supplies no new
acceptance. PUB002-R01 and AUD-03 remain closed for that reviewed scope.

The prerequisite **GOV-EP-004 / WP-GOV-02 M4 local recording is COMPLETE** at
`1b893beeec0dda1ceaa6017e1f4816f4507e8f9f`, parent
`c5fef6b18cd6b712b9b7c2f3feff2f1213f1aedc`, tree
`5180364b34838dc78153e031881956fb88764e1c`, exactly 194 paths (144 successors
and 50 governance artifacts). Implementation acceptance is recorded in its
[canonical plan](wp-pub-01-evidence-provenance-remediation.md#decision-log), bound
to [review gov-ep-004-2026-10-28-r01](../reviews/governance-GOV-EP-004/gov-ep-004-2026-10-28-r01.md),
**PASS WITH NON-BLOCKING NOTES**, zero blocking findings. The required isolated
GOV-EP-004-before-WP-PUB-01 sequence is satisfied.

Retained final recording receipts:
[GOV-EP-004 PASS](C:/Users/Nguyen/AppData/Local/Temp/gov-ep-004-m4-shared-20261028-r01/result.json),
[WP-PUB-01 PASS](C:/Users/Nguyen/AppData/Local/Temp/wp-pub-01-local-20261028T111613Z-a1454879/result.json).
Fresh [independent read-only commit comparison PASS](C:/Users/Nguyen/AppData/Local/Temp/gov-doc-closure-q1uwvfvg/commit-verification.json)
confirms both manifest-bound parent/tree/path/mode/blob/size/SHA-256 sets, the
162-entry protected handoff and zero remaining staged paths. These host-local
temporary receipts are separate from the immutable repository review records.

This additive receipt supersedes only the historical pending local recording
statements. Earlier failures, raw-index transition UNPROVEN status and accepted
review notes remain historical evidence. PUB-003/PUB-004, PUB-D01/PUB-D02 and
PUB-V01 retain their existing states and gates; this bounded closure does not
complete the broader summary-remediation task or global publication verification.
The documentation closure is **ACCEPTED**. Independent review
[`gov-doc-closure-2026-10-28-r01`](../reviews/governance-doc-closure/gov-doc-closure-2026-10-28-r01.md)
is **PASS WITH NON-BLOCKING NOTES**; official human acceptance is recorded in the
[current closure handoff](../current.md#human-acceptance-gov-ep-004-and-wp-pub-01-documentation-closure-accepted--2026-10-28-asiabangkok).
Executed governance checks PASS (exit 0; five historical compatibility warnings);
worktree/cached whitespace policy gates and raw Git checks PASS (exit 0; zero
findings/errors); additive content, local links and 1,790-file protected
preservation checks PASS.
Stop at this handoff. No staging, new commit, push, remote change or publication
is authorized or performed. **SECURITY HOLD ACTIVE.**

### WP-PUB-01 / PUB-002 human acceptance and completion — 2026-10-26 (Asia/Bangkok)

Direct human instruction in this acceptance chat:

> Chấp nhận WP-PUB-01.

**PUB-002 DONE; WP-PUB-01 ACCEPTED; human acceptance RECEIVED.**
The accepted scope is the Workflow PRE_EXECUTION diagnostic cleanup specified in
[`WP-PUB-01`](../work-packages/publication/WP-PUB-01.md) and independently reviewed in
[`wp-pub-01-2026-10-26-r01`](../reviews/WP-PUB-01/wp-pub-01-2026-10-26-r01.md), verdict **PASS**.
Predecessor finding PUB002-R01 is confirmed closed based on the complete native-admin full verification
and durable PostgreSQL persistence evidence retained in [`ready-20261026T080654Z-664964a7`](../verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/README.md).
Pre-recording and post-recording governance validation PASS (27 review records; schema v2 snapshot captured).
Zero blocking findings remain. AUD-03 is closed for this reviewed scope.
Git recording remains a separate grant. Other tasks and product state remain unchanged; SECURITY HOLD ACTIVE.

### WP-PUB-01 native qualification / readiness — 2026-10-26

After the human's "Đã xác nhận UAC" and continuation instruction, the pinned
native-admin verifier completed **PASS / exit 0**, with an actual Administrator
token and all 12 required command records PASS. [Durable readiness evidence](../verification-evidence/WP-PUB-01/ready-20261026T080654Z-664964a7/README.md).
Candidate: 474 files, manifest
`d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5`.
Full pytest: **1121 passed / 1 explicitly excluded destructive-migration skip**;
all five native cases and seven-code durable persistence PASS. DB identity/revision,
metadata, exact pre/postflight, Ruff, canonical mypy, whitespace and preservation
PASS. No source/test/schema/security/Git change; old evidence remains unchanged.

Current selection: **WP-PUB-01 READY_FOR_REVIEW; PUB-002 IMPLEMENTED / verification
VERIFIED / independent re-review pending**. This supersedes prior runtime-blocked
handoffs for this subject only. PUB002-R01 closure is pending reviewer confirmation;
no agent review/acceptance/DONE or global PUB-V01/publication completion is inferred.
Next: independent architecture/security re-review, separately authorized recording,
then human acceptance. SECURITY HOLD ACTIVE; no Git operation is granted/performed.

### WP-PUB-01 host-admin and existing-service continuation — 2026-10-26

Resumption: the human replied **"Đã xác nhận UAC"**. Continue the existing
authorized operation by launching the pinned native-admin verifier; that child
must prove its actual Administrator token before execution. The existing DB is
still running/healthy, HEAD/raw index and harness/launcher hashes match. Full-run
results remain pending until the child returns actual bound evidence. This
resumption supersedes the awaiting-Windows-action handoff below for the operation
only; it does not pre-approve verification, review or task completion.

The human authorized use of the existing contract test DB and necessary native
host/admin context, inspection/start of existing services/container, and necessary
verification retries until READY_FOR_REVIEW or a real human-decision blocker.
Exact target remains `localhost:55432/ai_lifecycle_m2_test`. No provision/reset/
recreate/migrate/stamp, canonical stage/unstage/commit/push or publication.

The unchanged 474-file candidate and all active code/test
pins still match; reuse its manifest
`d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5`.
Docker Desktop was started; the existing validated `ai-lifecycle-framework-db-1`
container was started by its ID with its existing data volume, and is healthy.
Fresh guarded DB/server/revision admission and seven-code durability PASS,
including caller commit, separate-session read, cleanup and historical Workflow
preservation. The first fixture retry failure is retained.
[Durable results and prepared verifier](../verification-evidence/WP-PUB-01/host-20261026T070906Z-39ac97c1/README.md).
Windows RunAs returned "The operation was canceled by the user"; no Administrator
token/probe was obtained. Operation BLOCKED on actual UAC/native-admin admission.
The successor full verifier is hash-pinned and parses successfully but has not
run; mandatory full/native qualification remains outstanding. No policy/ACL/
Developer Mode change, privilege bypass or historical evidence edit. The existing
repository grant is sufficient; Windows consent/token is the missing human step.
Only bounded WP/board/ExecPlan/current handoff and new verification evidence are
written. Engineering review, review-record authoring, acceptance and finding
closure remain separate operations; SECURITY HOLD ACTIVE.

### WP-PUB-01 exact verification grant — 2026-10-26

Direct human instruction: "Tiếp tục WP-PUB-01; cho phép tạo exact candidate và
chạy PUB-V01/full verification cần thiết, gồm mypy và DB test theo contract hiện
hành. Không migration/provision/reset/stamp, không stage/unstage/commit/push;
SECURITY HOLD ACTIVE."

This renews full-run/canonical mypy authority for this bounded verification,
allows a fresh independent exact candidate including the existing Workflow repair
and diagnostic test, and admits the contract's sole persistence-test target
`localhost:55432/ai_lifecycle_m2_test` subject to fresh identity/revision guards.
The canonical index remains untouched; selection uses only an owned disposable
repository, as in the accepted GOV-ISO preparation mechanism. Existing runtime
may be copied for the run; no dependency installation or synchronization.
New PUB-V01 command/manifest/preservation evidence belongs under
`docs/verification-evidence/WP-PUB-01/`; only the four WP/board/plan/current
handoff documents receive bounded progress updates. No source/test fix or
independent review/closure recording is performed by this verification grant.

Verification attempt completed; full verification **FAIL / exit 2, BLOCKED**.
[Durable results](../verification-evidence/WP-PUB-01/20261026T062617Z-55bf3217/README.md):
474-file exact candidate preparation/preflight/postflight PASS; full-repository
Ruff and canonical mypy PASS (96 files); Alembic heads PASS; both whitespace
policy gates PASS. DB target safety FAIL / 2 without a connection; current,
agreement, full pytest and metadata SKIPPED. Docker engine and TCP target are
unavailable. Initial environment FAIL is retained; corrected child-only native
PowerShell 5.1 module discovery permits the full runner to complete.

Offline suite: 916 passed / 5 failed / 5 skipped. Focused retry with corrected
PowerShell environment outside sandbox: 8 passed / 3 skipped, clearing the five
PowerShell failures and executing both junction cases. Three mandatory symlink
cases remain unavailable. No source/test fix, DB operation or canonical Git write.
The new grant resolves the prior candidate/full-run/mypy permission gaps for this
scope; remaining gates are runtime DB availability/guarded identity/persistence
and mandatory symlink capability, followed by independent re-review/acceptance.
PUB-002 remains IMPLEMENTED; PUB002-R01 and SECURITY HOLD remain open.

### WP-PUB-01 local continuation grant — 2026-10-26

Direct human instruction: **"Làm WP-PUB-01."** The adopted
[WP specification](../work-packages/publication/WP-PUB-01.md) maps uniquely to
PUB-002/AUD-03 and resolves all eight DoR elements. M2 review r02 PASS and human
acceptance are recorded in the parent GOV-WP-001 plan. This grants bounded local
continuation, affected offline checks and WP/board/ExecPlan/current evidence.
The repair already exists; do not repeat it or include other overlays.

Current selection: **PUB-002 IMPLEMENTED; local verification PASS; full verification
BLOCKED**. Fresh affected suite: 140 passed; changed-file Ruff lint/format PASS.
Source/test bytes and index are preserved. The
[execution evidence](publication-remediation.md#wp-pub-01-local-continuation--2026-10-26)
binds actual hashes and reconciles the later GOV-ISO manifest: its active source
is the unrepaired index version and its test is absent, so that full run does not
qualify this repair. PUB-001 is DONE; the older AUD-02-failure rationale is stale.

Missing current gates: stable repair-inclusive candidate, separate PUB-V01
full-run/canonical mypy authority and exact DB/fixture/persistence scenario scope.
No full runner, mypy or DB operation is attempted. PUB002-R01, independent
re-review, human acceptance/completion and Git gates remain open. No task state
is advanced; SECURITY HOLD ACTIVE. Other tasks/index/immutable records are protected.

### GOV-ISO-001 implementation grant — 2026-10-19

The direct instruction “Làm GOV-ISO-001.” authorizes the standalone task's bounded
tooling/fixture implementation and targeted checks. Its
[canonical ExecPlan](exact-candidate-isolation.md) owns implementation state and
the separate full-run/mypy/DB/review/acceptance gates. This supersedes the earlier
awaiting-implementation-grant narrative only. PUB-V01 remains BLOCKED; no accepted
scope, immutable verdict, product state, index or publication permission changes.

### Exact-candidate FAIL and GOV-ISO-001 planning grant — 2026-10-19

The human authorized diagnosis and durable FAIL/provenance recording for tree
`174191f1021616395c3ae12b545c8c4c870d39d1`, plus creation of execution-ready
GOV-ISO-001. The [original log/manifest and diagnosis](../verification-evidence/GOV-ISO-001/2026-10-19/README.md)
record VERIFY_EXIT=1, 17 failed/923 passed/4 skipped, worktree binding failure,
and the secondary cached Unicode crash. Post-run byte evidence identifies
converted candidate bytes and cached diagnostic isolation failure.

The separate [GOV-ISO-001 task/ExecPlan](exact-candidate-isolation.md) owns that
new governance scope and its complete readiness specification. Implementation
is PENDING, awaiting a separate grant. This request explicitly excludes code
changes, index/staging, full-verification reruns, commit and push. PUB-V01 stays
BLOCKED; GOV-ISO-001 resolution is required before relying on a newly prepared
exact candidate, in addition to PUB-V01's existing prerequisites. This adds a
follow-up dependency without reopening accepted PUB-001 or governance tasks.
No product state, existing verdict or acceptance is changed. SECURITY HOLD ACTIVE.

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

### AUD-03 / PUB-002 repair grant — 2026-10-16

Direct human instruction in the current implementation chat: **“Làm AUD-03.”**
AUD-03 maps uniquely to PUB-002 in the immutable audit. This grants the specified
Workflow diagnostic repair, new offline regressions, affected local checks and
bounded board/ExecPlan/current handoff updates. All eight readiness elements resolve
through PUB-002, the shared requirements and the fixed-message ExecPlan table.
Preflight: main / d6733f4, clean worktree/index; governance checker PASS with the
existing legacy/supplemental-patch warnings. The planning review record is present
and bound; its existence does not imply human acceptance or publication permission.

Current selection: **PUB-002 IMPLEMENTED; full verification BLOCKED**, superseding
the original no-execution selection below for this task only. Source/test scope is
service.py and the new test_preexecution_diagnostics.py. No DB grant: integration
tests remain untouched.
Full runner/mypy remain gated by PUB-V01; no exhausted S1 retry is renewed.
Independent review, acceptance, completion recording and Git remain separate.
SECURITY HOLD ACTIVE. All other tasks and product state remain unchanged.

Implementation handoff: fixed messages cover all seven codes; actual start-service
regressions reproduced the leak before repair (16 failed / 24 passed) and now pass.
The required targeted suite passes 140 tests; changed-file Ruff lint/format pass.
Full-repository Ruff retains AUD-02's 14 lint errors and one format failure, outside
this grant. DB persistence, mypy/full runner and independent runtime/security review
are outstanding; this is neither full VERIFIED, READY_FOR_REVIEW nor DONE. See the
[AUD-03 execution evidence](publication-remediation.md#aud-03--pub-002-execution--2026-10-16).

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
| PUB-002 | Safe PRE_EXECUTION diagnostics / AUD-03 | DONE | Independent review wp-pub-01-2026-10-26-r01 PASS; PUB002-R01 confirmed closed; explicit human acceptance recorded 2026-10-26. WP-PUB-01 ACCEPTED / COMPLETED. Git recording separate. |
| PUB-003 | Reconcile current summaries / AUD-04 | DONE | WP-PUB-04 ACCEPTED; independent review wp-pub-04-2026-10-28-r01 PASS WITH NON-BLOCKING NOTES; official human acceptance received 2026-10-28. AUD-04 CLOSED. Git recording separate. |
| PUB-D01 | Human license/reporting decision / AUD-05 | DONE | Actual human decision recorded 2026-10-29 in the canonical ledger: individual ownership statement, private retention, no public distribution/reuse or public license, no formal reporting channel. |
| PUB-004 | Public onboarding and policy docs / AUD-05 | DONE | Independent review aud05-pub004-2026-10-29-r01 PASS; official human acceptance received 2026-10-29. AUD-05 CLOSED. Git recording separate. |
| PUB-D02 | Human exposure/delivery-scope decision / AUD-06 | DONE | Human decision recorded 2026-10-29: internal private retention only; no public personal information, distribution or release; no delivery refs authorized. AUD-06 decision resolved for this scope. |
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
Status: DONE under explicit human acceptance ("Chấp nhận WP-PUB-01."); bound to
independent review wp-pub-01-2026-10-26-r01 PASS; PUB002-R01 confirmed closed;
WP-PUB-01 ACCEPTED and completed. Git recording remains separate.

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
recording gates. Status: DONE under the 2026-10-28 human acceptance; bound to
independent review wp-pub-04-2026-10-28-r01 PASS WITH NON-BLOCKING NOTES;
AUD-04 closed; WP-PUB-04 ACCEPTED. Git recording separate.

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
**Dependencies:** human input received and recorded in the [2026-10-29 decision](#pub-d01-human-decision--2026-10-29); PUB-D01 DONE. Previously BLOCKED. This is a fully specified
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
Status: DONE under 2026-10-29 human acceptance; bound to independent review aud05-pub004-2026-10-29-r01 PASS; AUD-05 CLOSED. Git recording separate.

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
publication or history mutation. Status: DONE by the 2026-10-29 human decision
and authorized recording above; no delivery or history alteration authorized.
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
AUD-05: PUB-D01 and PUB-004 (both DONE; AUD-05 CLOSED).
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
