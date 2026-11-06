# GOV-CE-001 — Consolidated Work Package / Phase amendment

<!-- gov-ce-wp-integration-20261105:start -->
## Human acceptance: GOV-CE-001 P1–P6 Integration accepted — 2026-11-05 (Asia/Bangkok)

[Canonical ExecPlan](gov-ce-001-work-package-amendment.md),
[Active protocol](../agent/continuous_execution.md),
[Implementer QA evidence packet](../verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md),
[Independent review record](../reviews/governance-GOV-CE-001/gov-ce-001-p1-p6-integration-2026-11-05-r01.md),
and [Durable snapshot](../review-snapshots/governance-GOV-CE-001/gov-ce-001-p1-p6-integration-2026-11-05-r01.json).

**INTEGRATION ACCEPTED: Work Package GOV-CE-001 P1–P6 Integration.**

The human explicitly stated:
> Tôi chấp thuận toàn bộ GOV-CE-001 P1–P6 Integration theo Independent Review vừa hoàn tất.
> Ủy quyền ghi Review Record, Durable Snapshot và Human Acceptance theo đúng thứ tự repository governance.
> Tự hoàn tất verification, handoff và dừng tại gate tiếp theo. Nếu integrity hoặc quyền hạn không đáp ứng, dừng và báo cáo.
> Chưa runtime pilot, M2/M3, Git recording hoặc Gate 5. SECURITY HOLD ACTIVE.

Official human acceptance confirms the completion and integration of GOV-CE-001 Work Package P1–P6:
- Scope: Full integration of P1–P5 into the active continuous execution protocol (`docs/agent/continuous_execution.md`), active operational reference alignment to schema v2, P6 canonical adoption map, offline verification packet, and governance synchronization — **ACCEPTED**.
- Canonical ExecPlan: [docs/plans/gov-ce-001-work-package-amendment.md](gov-ce-001-work-package-amendment.md) — **ACCEPTED**.
- Independent review: [gov-ce-001-p1-p6-integration-2026-11-05-r01](../reviews/governance-GOV-CE-001/gov-ce-001-p1-p6-integration-2026-11-05-r01.md)
  - Verdict: **PASS WITH NON-BLOCKING NOTES** (0 blocking findings; 3 non-blocking notes: `NOTE-WP-INT-01`, `NOTE-WP-INT-02`, `NOTE-WP-INT-03`).
- Durable snapshot: [docs/review-snapshots/governance-GOV-CE-001/gov-ce-001-p1-p6-integration-2026-11-05-r01.json](../review-snapshots/governance-GOV-CE-001/gov-ce-001-p1-p6-integration-2026-11-05-r01.json).
- Non-permissions: This acceptance confirms completion and adoption of the P1–P6 integration package only. It grants **NO** runtime pilot, Milestone 2 (canonical migration), Milestone 3 (local Git recording), staging/commit, Gate 5 runner execution, canonical S1, database access, remote push, or publication.
- Next step: Explicit human decision and grant for next operation (e.g., Local Git recording of accepted governance work or next canonical roadmap task).
- **SECURITY HOLD remains strictly ACTIVE; no Gate 5, canonical S1, DB, push or publication.**

## P1–P6 integration package record — 2026-11-05 (Asia/Bangkok)

**P1–P6 INTEGRATION: IMPLEMENTED / VERIFIED / ACCEPTED (entire Work Package).**
The amendment specification remains ACCEPTED. The human grant authorized
the entire P1–P6 integration Work Package and in-scope self-check/fixes:

> Tôi ủy quyền triển khai toàn bộ P1–P6 của GOV-CE-001 Work Package Amendment đã ACCEPTED.
>
> Tích hợp vào canonical repository governance, thực hiện liên tục cả Work Package, tự kiểm thử và khắc phục trong phạm vi được duyệt.
>
> Kiểm tra tương thích, preservation và khả năng resume. Dừng tại READY_FOR_REVIEW cho toàn bộ Work Package, không review từng task nhỏ.
>
> Chưa runtime pilot ngoài phạm vi, M2/M3, Git recording, Gate 5 hoặc publication. SECURITY HOLD ACTIVE.

This current disposition supersedes older inactive/pending-integration-grant prose
below and in historical handoffs. Those bytes remain intact as accepted proposal
and historical operation evidence. [The protocol](../agent/continuous_execution.md)
is the single active P1–P5 process definition. This block implements P6's separate
adoption/integration sequence; it does not change the accepted proposal clauses.
Integration review and human completion acceptance remain pending for new contents.

### Integration envelope and Definition of Ready

| Element | Current evidence / boundary |
| --- | --- |
| Outcome | Integrate accepted P1–P6 coherently into canonical governance; one whole-package READY_FOR_REVIEW stop. |
| Requirements | Accepted amendment clauses/adoption map below; independent proposal review and recorded human acceptance; current implementation grant quoted above; AGENTS/PLANS and linked task/review contracts. |
| Boundary | The 13 documents in the [baseline](../verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json), plus this new offline evidence packet. Protocol, contracts, routing, bounded summaries and additive canonical/derived handoffs only. |
| Invariants | Existing task ownership/statuses, eight-element readiness, exact operations/resources/retries, mandatory gates, review independence/current v2 schema, historical evidence and SECURITY HOLD. |
| Preconditions | Accepted proposal/review/acceptance inspected; separate integration authority above; startup Git/canonical inspection and governance integrity PASS (exit 0). No missing implementation specification or interim child acceptance dependency. |
| Acceptance | Complete P1–P6 mapping below, coherent active routing, positive/negative static cases and protected bytes/index/HEAD/branch preserved. No runtime capability claims from static checks. |
| Verification | Offline document/link/anchor/whitespace/scenario/navigation checks; full baseline raw-byte preservation and final governance checker. Required failure prevents verified handoff. No application runner/tests, DB, S1 retry or external rehearsal/pilot. |
| Completion | P1 -> P2 -> P3 -> P4 -> P5 -> P6, with concise impact deltas and one permitted shared review subject. Stop READY_FOR_REVIEW for distinct independent review; separate recording/acceptance/Git gates remain. |

No independent parallel lane is selected; there is one serial writer. Each clause
is ready through the accepted specification and shared contracts. P1–P5 policy
integration needs no intermediate independent acceptance before P6 handoff; the
current grant names the entire package and its common review boundary. No existing
task review gate is relocated. Supporting evidence recipes verify documentation
only; they introduce no production checker, permission engine, adapter or schema.

### Integration Impact & Conflict Analysis and coverage / gate map

| Child / source | Result, paths and transition delta | Required verification / gate |
| --- | --- | --- |
| P1 admission | Protocol adds bounded package/child mapping, gate map and per-child readiness; task contract, workflow, AGENTS/PLANS/project navigation link it. Default one milestone survives. | Offline source/anchor/scenario QA; common integration review, then human completion. |
| P2 failures/dependencies | Protocol preserves ordinary in-scope correction, expected RED, strict integrity stops and permitted independent-lane conditions; workflow/contract align. No retry/resource expansion. | Positive/negative failure/dependency scenarios; common boundary. |
| P3 shared review | Protocol defines all grouping conditions; review contract/loop link complete constituent coverage and no moved mandatory gates. Correct only the two active new-record v1 references to v2; historical pilot/report v1 text stays exact. | Coverage/gate/independence cases and existing archived bindings; common boundary. |
| P4 resume | Canonical grant/identity and additive current/stage/setup pointers identify this exact package and next independent review. Protocol/routing specify partial effects, spent retries and short prompts. | Fresh on-disk file reconstruction and interruption cases; static only; common boundary. |
| P5 orchestration | Protocol uses serial baseline, host-dependent capability/authority limits and separately granted runtime-pilot requirements. Session-specific slot observations remain historical proposal evidence, not portable policy. | Capability/delegation/Goal/thread/pilot negative cases; no actual runtime pilot; common boundary. |
| P6 integration | Accepted clause bytes, finalized reviews/archives, retention M1/tools/packages/references and the original fixed GOV-CE bundle remain protected. New packet, explicit current grant, canonical-first handoff and full package review subject. | Final governance integrity, baseline/reversible-edit inventory, Git identity, content hashes; READY_FOR_REVIEW ends this operation. |

Compatibility: no product/domain/module/state/transaction/schema/dependency or
taskboard change. No migration/recovery operation is applicable. Canonical M1
ACCEPTED controls over older BLOCKED prose; no M1 rerun/rebind is claimed. The
accepted proposal's three non-blocking notes remain respected: separate integration
authority now exists; runtime pilots remain excluded; recording stays separate.
Old review PASS covers archived historical bytes only; changed integration paths
require this new package review. No frozen subject, evidence manifest or retention
membership is expanded to include this packet.

### Integration Progress

- [x] Reconstruct accepted proposal, actual grant, readiness and common gate map.
- [x] Capture 2,088-file pre-edit baseline and 13 raw subject originals; index has no staged changes.
- [x] Integrate P1–P5 into the single protocol and align active consumers/record version references.
- [x] P6: add canonical integration evidence before derived pointers; preserve historical text.
- [x] Execute offline QA/governance PASS and record the entire-package READY_FOR_REVIEW disposition; repeat affected final checks after this handoff update.
- [x] Distinct independent review of the entire integration package ([gov-ce-001-p1-p6-integration-2026-11-05-r01](../reviews/governance-GOV-CE-001/gov-ce-001-p1-p6-integration-2026-11-05-r01.md), PASS WITH NON-BLOCKING NOTES).
- [x] Separately authorized review recording, durable snapshot capture and human completion acceptance.

### Integration Surprises & Discoveries / Decision Log

2026-11-05: Startup checker PASS completed after canonical inspection; derived
state was not used as authority while it ran. Two active operational v1 references
lagged the current v2 contract; historical pilot occurrences are intentionally
preserved. Use exact byte-span edits plus additive handoffs and a separate packet,
so accepted proposal/archive/M1 evidence stays recoverable without rebinding.
No delegation, new Goal/chat, background automation or cross-tool dispatch occurs.

2026-11-05: Independent review completed by Antigravity session (gov-ce-001-p1-p6-integration-2026-11-05-r01,
verdict PASS WITH NON-BLOCKING NOTES; 0 blocking findings, 3 non-blocking notes).
Human acceptance granted and recorded according to repository governance.

### Integration verification and durable outcome

Executed offline QA: PASS/exit 0, 28 static cases covering P1–P6, 42 local
links/anchors, 2,075 protected files byte-identical and all 13 subject documents
exactly reversible to baseline; scoped raw whitespace exit 0. Post-wording-fix
QA also PASS/exit 0. Native governance integrity PASS/exit 0: 47 snapshots,
5 pre-existing legacy/supplemental warnings. These are author checks, not
an independent verdict. The affected-child/package-stop wording was clarified
under P2, with no mandatory gate moved; its affected QA was rerun successfully.
Post-handoff governance and final current-byte QA are retained in the same packet.
Independent integration review (gov-ce-001-p1-p6-integration-2026-11-05-r01,
PASS WITH NON-BLOCKING NOTES) and human completion acceptance are complete.


Commands, native exits, actual counts, subject hashes and limitations are retained
once in the [integration evidence README](../verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md)
and its QA reports. Baseline: `main`, full HEAD
`d5f1df91570438b9b79e654d3ddabf8ff8c2637f`, raw index SHA-256
`d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73`.
The packet records the complete uncommitted subject separately from HEAD.
No retry-limited product/resource check was attempted or consumed; no uncertain
external effects exist. In an interruption, compare current bytes with baseline,
edit spans and retained QA before replaying anything; recipes are one-use evidence.

Next safe operation after human acceptance: an explicit human decision and grant
for next operation (e.g., local Git recording of accepted governance work or next
canonical roadmap task). A short “Tiếp tục Work Package GOV-CE-001.” reports that
integration is ACCEPTED and awaits next task/Git grant; it does not authorize
self-directed Git recording, M2/M3, Gate 5, DB or publication. Accepted setup,
accepted amendment specification and retention M1 remain ACCEPTED for historical
scopes. **SECURITY HOLD ACTIVE.**
<!-- gov-ce-wp-integration-20261105:end -->

Observed 2026-11-05 (Asia/Bangkok). **AMENDMENT: ACCEPTED.** Independent review completed
([gov-ce-001-work-package-amendment-2026-11-05-r01](../reviews/governance-GOV-CE-001/gov-ce-001-work-package-amendment-2026-11-05-r01.md),
PASS WITH NON-BLOCKING NOTES) and human acceptance received.
This is the canonical ExecPlan for this bounded amendment. P1–P6 remain inactive
pending a separate integration grant. The accepted GOV-CE-001 setup remains accepted
for its historical reviewed scope.
**Retention M1 remains ACCEPTED. M2/M3, Git recording, Gate 5 and publication are
excluded. SECURITY HOLD ACTIVE.**

## Human acceptance — 2026-11-05 (Asia/Bangkok)

Official human acceptance confirms the GOV-CE-001 Work Package / Phase Amendment:
- Scope: Specification of package admission, continuous work/failures/dependencies,
  valid shared review checkpoints, short-prompt resume and practical orchestration
  limits (P1–P6).
- Independent review: [gov-ce-001-work-package-amendment-2026-11-05-r01](../reviews/governance-GOV-CE-001/gov-ce-001-work-package-amendment-2026-11-05-r01.md)
  (verdict **PASS WITH NON-BLOCKING NOTES**; 0 blocking findings, 3 non-blocking notes).
- Durable snapshot: [docs/review-snapshots/governance-GOV-CE-001/gov-ce-001-work-package-amendment-2026-11-05-r01.json](../review-snapshots/governance-GOV-CE-001/gov-ce-001-work-package-amendment-2026-11-05-r01.json).
- The human explicitly stated:
  > Tôi chấp thuận GOV-CE-001 Work Package/Phase Amendment theo Independent Review vừa hoàn tất.
  > Ủy quyền ghi review record, durable snapshot và Human Acceptance theo đúng thứ tự repository governance. Xác minh governance checker hoàn tất PASS.
  > Nếu cần quyết định riêng hoặc có lỗi integrity, dừng và báo cáo.
  > Chưa triển khai P1–P6, M2/M3, Git recording hoặc Gate 5. SECURITY HOLD ACTIVE.
- Non-permissions: This acceptance confirms adoption of the amendment text only. It grants
  **NO** implementation of P1–P6 integration into active governance files, Milestone 2
  (canonical migration), Milestone 3 (local Git recording), Gate 5 runner execution,
  canonical S1, database access, remote push, or publication.
- Next step: Separate explicit human grant for P1–P6 policy integration or next canonical work.
- **SECURITY HOLD remains strictly ACTIVE.**

## Objective, authority and readiness

The human requests review and optimization of GOV-CE-001 for continuous execution
at Work Package / Phase level: handle tasks, errors and dependencies inside the
grant without stopping after each small task; consolidate review where valid;
preserve Independent Review and Human Gates; check short-prompt resume and actual
orchestration limits. If governance changes are needed, prepare one consolidated
amendment and stop READY_FOR_REVIEW, without expanding authority. Preserve accepted
M1; no M2/M3, Git recording, Gate 5 or publication; SECURITY HOLD ACTIVE.

That instruction permits this assessment, proposal, offline QA and handoff. It
does not activate the proposed rules or authorize their rollout. This assessment
is by the proposal author; it supplies no independent verdict or review record.

| Definition of Ready element | Resolution for this proposal operation |
| --- | --- |
| Outcome | One reviewable amendment specifying the requested continuation behavior and its limits. |
| Requirements | Human instruction above; [AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md), [accepted setup](continuous-execution-governance.md), [protocol](../agent/continuous_execution.md), [task contract](../agent/task_execution_contract.md), [workflow](execution-workflow.md), [review contract](../agent/review_contract.md), [review loop](../agent/review_loop.md), [record convention](../reviews/README.md). |
| Boundary | This proposal and new offline evidence; additive handoff blocks in the accepted setup plan, docs/current.md and current_stage.md only. |
| Invariants | Existing authority hierarchy, eight-element readiness, canonical ownership, historical acceptance/evidence, role independence, exact operation/resource grants and explicit stops. |
| Preconditions | Explicit proposal intent; Git and canonical inspection. Checker failure blocks derived-state reliance; inspect canonical sources directly. |
| Acceptance | Concrete clauses for package admission, continuous work, failure/dependency handling, valid review grouping, resume and orchestration; impact mapping and negative scenarios; unchanged protected work/index. |
| Verification | Offline governance checker; scoped UTF-8, links/anchors, whitespace, scenario traceability, raw-byte preservation and Git identity checks. No application tests, runner, DB, S1 retry, external rehearsal or runtime installation. |
| Completion | Proposal plus offline QA -> READY_FOR_REVIEW. Independent review, authorized v2 recording, human acceptance and any policy integration remain separate pending operations. |

## Baseline and protected work

Branch `main`, HEAD `d5f1df91570438b9b79e654d3ddabf8ff8c2637f`.
Raw index SHA-256 `d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73`;
no staged changes. Preflight observes 15 modified tracked files, plus existing
untracked plans, helpers, tests, reviews, snapshots and evidence. The baseline
inventories 2,072 tracked/non-ignored existing files, independently of HEAD.

Preserve all prior source/tooling/tests, retention plans/packages/references,
M1 acceptance, review/archive bytes and the original 31-file GOV-CE evidence
bundle. The new evidence has a separate root so it cannot change that fixed
membership: [proposal evidence](../verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md).
Three shared handoff documents receive delimited additive blocks; their previous
bytes must survive exactly in order. No accepted policy text is replaced now.
Ignored runtimes, historical recovery repositories and external candidates are
outside this assessment. No branch/worktree, index, Git config or resource change.

Canonical [M1 acceptance](git-recording-evidence-retention.md#human-acceptance-milestone-1-tooling--rehearsal-accepted--2026-11-05-asiabangkok)
and [independent M1 review](../reviews/governance-git-recording-retention/git-recording-retention-m1-2026-11-05-r01.md)
control over older BLOCKED/readiness prose in historical handoffs. These are
historical accepted results, not rerun lossless-restore or rehearsal claims.
M1 acceptance grants no M2 migration or M3 recording. Do not reopen M1 or reuse
old Git grants to override the latest restrictions.

## Assessment and Impact & Conflict Analysis

These are author findings, not an independent review verdict.

| ID / concrete source | Assessment and proposed disposition |
| --- | --- |
| CE-A01 — protocol, Phase and milestone execution envelope; workflow, Execution loop within one authorized milestone | Sequential work already exists, but Work Package has no explicit definition/admission contract. Specify an enclosing bounded unit; retain the one-milestone fallback without a broader grant. |
| CE-A02 — protocol, Continuous execution loop steps 4 and 6 | Ordinary fixes and continuation are allowed, but the distinction between task boundary, review checkpoint and dependency requiring acceptance needs explicit criteria. Add clauses P2–P4; never infer a gate move from package size. |
| CE-A03 — task contract, Resolve the requested action / stop rules; workflow selection step 6 | A blocker can be misread as either stop everything or freely skip ahead. Preserve canonical order; permit only genuinely eligible independent work under an already allowed lane/selection rule. New dependencies outside the envelope need disposition authority. |
| CE-A04 — protocol, Durable Handoff and short-prompt resume; current_stage setup pointer | Short prompts reconstruct permission, but the pointer still foregrounds accepted setup, not this new proposal. Add proposal navigation with an explicit review stop. Do not silently refresh product bindings or reinterpret historical acceptance. |
| CE-A05 — protocol, Independent Review and Human Gates | Correct independence and separate recording are already present. Preserve them; define conditions for a shared review package with complete task coverage and no deferred mandatory gates. |
| CE-A06 — workflow, Independent review/remediation; routing, REVIEW RECORDING row | Some operational text still says new v1 record while the authoritative review/storage contracts require v2. Proposed rollout corrects active operational references only; historical pilot reports and finalized records remain exact. No schema change. |
| CE-A07 — protocol, runtime/discovery caveats; live tool contracts | Documentation does not prove scheduling, automatic discovery, cross-tool handoff or independently reviewed execution. Record capability versus authority and a bounded future pilot route; do not install orchestration. |
| CE-A08 — retention M1 accepted plan/review and fixed evidence manifests | This proposal changes no M1 tool, package, replacement, pin or external candidate. New proposal review must bind the added handoff contents; old PASS remains historical coverage, without rebind or M1 regression claims. |

No product module, public service, domain rule, Workflow state, persistence,
transaction, plugin boundary, schema or dependency changes. No migration/recovery
or new ADR is needed for this documentation proposal. The policy-level conflict
is resolved only by review and human adoption, not by treating this file as policy.

## Proposed normative clauses — inactive pending adoption

### P1 — Work Package / Phase admission and stop boundary

A Work Package is a bounded outcome containing canonical tasks and their ordered
dependencies, with a named review/completion boundary. A Phase may contain such
packages and milestones. These are execution scopes in an existing canonical
plan, never new task states, a new board or an implicit grant to every child.

Before package execution, resolve the existing envelope fields plus:

- Outcome, semantic/path limits, exclusions, canonical child mapping and order.
- Actual grant for operations and any task/milestone/package transitions; explicit
  stop; allowed independent lanes if any; exact resource and retry limits.
- A gate map naming each required check, independent review, human acceptance
  and the dependency it protects, with its canonical source. Identify the shared
  review subject and constituent requirements if grouping is permitted by P3.
- Authorized evidence locations and the safe continuation action after interruption.

Evaluate all eight readiness elements for each selected task. A package may be
partly blocked; an unready task never becomes executable because its siblings are
ready. Record its gap without inventing a specification under an IMPLEMENT grant.
An explicit planning grant is needed for missing specification/child mapping.

With this admission satisfied, continue eligible tasks until the package/phase's
required stop, rather than ending after every small task. Default remains one
authorized milestone where no broader transition grant exists. A package/phase
grant covers only its actual boundaries; every intervening mandatory gate holds.

### P2 — Execution, ordinary failures and dependencies

At each task transition use a concise delta to the existing Impact & Conflict
Analysis; reread affected sources when something changes. Do not duplicate full
startup, full historical plans or a full test suite for every small task.

Implement, run meaningful affected checks, fix ordinary in-scope failures and
re-verify under the surviving grant. Supporting edits discovered inside the
semantic boundary may proceed when they change no requirement, owner, public
contract, operation/resource permission or explicit path restriction. Record why
they are necessary. Supporting steps are not new canonically accepted tasks.

| Situation | Required action within the granted package |
| --- | --- |
| Ordinary implementation/test defect in scope | Diagnose, correct and rerun affected checks while existing verification authority/retry limits permit. Retain failures and invalidate affected prior results. No prompt after every correction. |
| Expected RED regression reproduction | Retain as expected RED, then correct under implementation scope and demonstrate affected GREEN; never count RED as final verification. |
| Required unresolved failure/skip | Do not mark VERIFIED/DONE or start dependent work. Continue diagnosis/remediation only if already permitted; report the exact remaining gate. |
| Fail-closed integrity/safety guard, exact-candidate drift, critical invariant failure, spent retry or uncertain side effect | Stop the affected execution immediately under its governing contract. Preserve failed evidence/candidate. No implicit retry, repair, recapture, migration or environmental workaround. Perform only separately permitted safe inspection. |
| In-scope prerequisite already specified and authorized | Resolve it first in canonical order, verify it and satisfy any review/acceptance dependency before the consumer runs. |
| New supporting dependency inside the boundary | Apply readiness/impact and operation checks above. If it needs a new architectural decision, specification, permission, fixed-manifest expansion or acceptance, stop that action and name the exact gap. |
| Blocked task with another independent ready task | Continue only if the canonical selection/lane rules already allow that task, the same grant covers it, it consumes no blocked result and no package-wide stop applies. Record dependency independence; do not bypass the blocked task or switch work streams by guesswork. |
| Out-of-scope dependency, dependency upgrade, exact DB/resource grant missing | Record the dependency and smallest unblock decision; do not import scope, provision resources or manufacture a new task/grant. |

Each attempt needs a meaningful changed input, diagnosis or authorized transient
retry rationale. Do not loop unchanged commands or infer unlimited retries from
continuous execution. A task-specific stricter stop wins. Persist implemented,
verified, review-pending and accepted facts separately using existing statuses.

### P3 — Consolidated review checkpoints

A shared review checkpoint may cover several tasks only when all conditions hold:

1. The canonical gate map places their review at that shared boundary, or their
   existing policies already permit the grouping. An author cannot move a required
   task review/acceptance gate; a proposed move needs its own reviewed, human-adopted
   amendment before any dependent work. Ambiguous gate placement means keep it.
2. All included implementation/verification operations and transitions are granted.
   Each task meets readiness and required checks. No later task consumes evidence
   whose independent review or human acceptance is still a prerequisite.
3. The combined subject is bounded and stable, includes all relevant diffs,
   requirements and verification, and maps each task/criterion to paths, executed
   checks, outstanding findings and its own closure/acceptance rule. No omitted
   failures, hidden skips or unsupported aggregate PASS.
4. A distinct reviewer can inspect the entire subject. Split at a real risk,
   ownership, reviewability or mandatory acceptance boundary; a smaller number of
   review events is not an acceptance criterion by itself.

Use one independently requested review of the shared package when appropriate.
Keep task-level coverage in its report and authorized v2 manifest/archive, using
the existing schema without inventing statuses or extending predecessor bindings.
Any blocking constituent prevents a shared PASS; unaffected accepted historical
scopes retain their own evidence. Canonical state updates remain separately
authorized. A shared review never means shared automatic human acceptance.

At the required boundary the implementer stops READY_FOR_REVIEW. Independent
review remains read-only; recording needs explicit write authority; human
acceptance needs the actual human instruction bound to the identified scope.
Review failure returns only to already authorized or newly granted bounded
remediation, followed by affected verification and independent re-review.
Fixing a finding cannot close it independently. Later changes invalidate affected
review coverage. An explicit READY_FOR_REVIEW stop ends the current implementer
operation even if a previous broad grant might otherwise cover more tasks.

### P4 — Durable resume and compact handoff

Keep one canonical source: existing task/ledger plus ExecPlan. At interruptions,
milestone/checkpoint boundaries and context limits, record the envelope, role,
grant source, exclusions, spent retries, full HEAD/index/subject identity,
completed/partial effects, check outputs/exits, findings, pending gates and exact
next safe operation. Update canonical evidence before derived pointers. Do not
rewrite frozen review subjects merely to update a handoff; add evidence only in
authorized locations and identify coverage changes.

| Short prompt | Expected result |
| --- | --- |
| “Tiếp tục Work Package X.” | Resolve X -> Git/partial effects -> canonical grant/gate map -> ready eligible work -> continue to the next required stop. Missing transition/resource authority is reported, never inferred. |
| “Tiếp tục phần đang làm.” | Use current pointer as navigation; verify unique canonical operation/role. At this proposal's READY_FOR_REVIEW, report independent review pending; do not implement P1–P6. |
| “Review amendment GOV-CE-001.” | Distinct reviewer resolves this exact proposal and new contents, reviews read-only; author cannot satisfy independence by changing role. |
| “Sửa theo review.” | Resolve bound findings; perform only granted remediation and affected verification, then stop at independent re-review. |
| “Tiếp tục M2.” after accepted retention M1 | Report missing separate M2 grant. Neither M1 acceptance nor this amendment authorizes migration. |

If instructions were not loaded, use the explicit bootstrap: “Đọc AGENTS.md,
làm theo startup và tiếp tục Work Package X trong quyền hiện hành.” If several
targets remain materially plausible, ask once. Never select by recency alone.
Before replaying an interrupted command inspect actual effects and ownership;
uncertain DB/external writes stop for reconciliation. A short prompt resumes
surviving authority; it does not renew spent retries or reverse a required stop.

### P5 — Practical orchestration contract

Separate policy permission, exposed capability and demonstrated execution.
The baseline implementation is a single active agent executing serial work in
the granted package. Repository Markdown is not a scheduler or installed adapter.

| Surface | Evidence and limit observed in this assessment |
| --- | --- |
| Current Codex active turn | Local reads, sequential tool calls, bounded asynchronous command polling and repository writes are available and used. Tool/session/context/time limits can interrupt work; durable handoff is required. A final message alone promises no later execution. |
| Subagents | Collaboration tools expose four concurrent slots including the root in this session. Current policy requires explicit delegation authority; this task grants none and no agent is spawned. Availability/slot counts are runtime observations, not portable repository policy. Shared filesystem writers require ownership coordination; an author/fixer cannot be its independent reviewer. |
| Desktop chats/threads | Tools exist, but create-thread requires an explicit request; messaging requires explicit authorization; handoff may affect checkout state. No thread creation, messages, worktree changes or cross-tool dispatch occur here. Tool presence grants none of them. |
| Optional persistent Goals | Exposed lifecycle tools require explicit user intent to create a Goal. No Goal is created here. Product support does not activate one or authorize work beyond the repository gate map. |
| Codex versus Antigravity | Shared repository bootstrap/resume procedure is specified. This supplied session includes AGENTS instructions; automatic discovery is not tested. No Antigravity process/session, native cross-tool handoff or unattended fresh-session continuation is exercised. |
| Offline checker | Integrity evidence only, not task readiness, authority, gate scheduling, reviewer independence or orchestration proof. |

Official OpenAI documentation describes host-controlled execution, threads/events
and approval boundaries in [Codex as a platform](https://developers.openai.com/blog/codex-as-a-platform).
Its [Goals guide](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex)
describes optional scoped continuation and stopping controls. These establish
product mechanisms, not their activation here or Antigravity compatibility.
Inference for this repository: continuous policy should remain usable through
serial execution and durable resume without requiring a new runtime service.

A future runtime pilot requires its own bounded grant: named tool/version,
fresh session and instruction-discovery mode, disposable local subject/resource
limits, interruption point, recorded before/after identities, resumed next action,
expected gate and observed transcript/command evidence. Exercise ordinary resume,
missing grant, reviewer independence and spent-retry cases separately. No product,
M2/M3, DB or publication action may be used as an ungranted pilot. Do not report
this static assessment as an executed fresh-session or cross-tool pilot.

### P6 — Adoption and integration map

This amendment changes no active governance now. Required sequence: independent
proposal review -> separately authorized v2 recording -> human acceptance ->
bounded integration authority with exact reviewed clauses and allowed paths ->
offline consistency/preservation checks -> any required integration review and
human completion gate. Changed proposal contents require affected re-review.
Acceptance alone is not an implementation or Git grant; follow actual instructions.

| Future target | Exact integration intent if later authorized |
| --- | --- |
| docs/agent/continuous_execution.md | Make P1–P5 the single process definition; keep all accepted safety/ownership/evidence rules. |
| docs/agent/task_execution_contract.md | Link package admission/continuation and P2 boundary tests; preserve zero-edit unready IMPLEMENT, operation grants and completion semantics. |
| docs/plans/execution-workflow.md | Align selection/loop with P1–P3; retain default one milestone and all canonical gates. Correct active new-record v1 reference to current v2; preserve historical pilot evidence. |
| docs/agent/review_loop.md and review_contract.md | Link shared-package coverage criteria without changing independence, verdicts, recording authority or v2 schema. |
| docs/agent/task_routing.md | Route named package/phase resume through the same readiness/grant checks; correct active new-record v1 reference to v2. |
| AGENTS.md, .agent/PLANS.md, project_context.md | Update bounded navigation/summary only to the adopted clauses; do not create a parallel policy store or new permission. |
| Canonical setup plan and derived handoffs | Record actual adoption/integration/review separately, bind new contents, retain prior acceptance and historical evidence. |

No retention M1 artifact or canonical replacement belongs to this rollout. M2/M3
remain separate exact-grant operations. No checker, permission engine, scheduler,
review schema, application code, dependency or runtime adapter is proposed.

## Acceptance and verification

The evidence README records the executed commands and limitations. Static
scenarios exercise P1–P6 as an author reasoning check with source/expected-route
traceability; they are neither runtime tests nor independent review. Document QA
checks raw UTF-8, final newline, local links/anchors and whitespace including new
files. Preservation compares every baseline file; the three handoff blocks must
be removable to recover exact originals. HEAD, branch, raw index and inventory
must be unchanged except the named additions. Full runner/tests/DB are inapplicable
to this proposal; do not execute them merely to claim a full verification PASS.

## Progress

- [x] Inspect Git/startup and canonical setup, loop, task/review contracts and M1 acceptance.
- [x] Capture pre-edit 2,072-file/raw-index baseline; identify protected scopes and policy gaps.
- [x] Prepare one consolidated inactive proposal, adoption map and short-prompt scenarios.
- [x] Execute offline document/scenario/preservation QA; retain results and final governance output in the linked evidence packet.
- [x] Independent proposal review by a distinct reviewer ([gov-ce-001-work-package-amendment-2026-11-05-r01](../reviews/governance-GOV-CE-001/gov-ce-001-work-package-amendment-2026-11-05-r01.md), PASS WITH NON-BLOCKING NOTES).
- [x] Separately authorized review recording, durable snapshot capture and human acceptance.
- [ ] Later bounded policy integration, only if actually granted.

## Surprises & Discoveries

The accepted protocol already forbids stopping for every atomic step where no
gate applies. The optimization is chiefly a precise package/gate contract and
bounded failure/dependency handling. Historical handoffs mix older BLOCKED prose
with later M1 ACCEPTED evidence; canonical latest acceptance wins. Some active
operational v1 references lag the current v2 contract; no old record is rewritten.

## Decision Log

2026-11-05: Prepare one amendment rather than silently adopting broader execution
or modifying accepted M1. Preserve the existing milestone fallback, all exact
grants and mandatory Independent Review/Human Gates. Use only author self-checks;
do not delegate independent review, create a Goal, install orchestration or use
external candidates to demonstrate continuous execution.

2026-11-05: Human acceptance received for GOV-CE-001 Work Package / Phase Amendment
under Independent Review `gov-ce-001-work-package-amendment-2026-11-05-r01` (verdict
PASS WITH NON-BLOCKING NOTES) and durable snapshot `gov-ce-001-work-package-amendment-2026-11-05-r01.json`.
The amendment is accepted. Implementation of P1–P6 into active governance files,
Milestone 2 canonical migration, Milestone 3 Git recording, Gate 5, DB, and publication
remain unauthorized pending separate explicit grant. SECURITY HOLD ACTIVE.

## Outcomes & Retrospective / Durable handoff

Amendment **ACCEPTED** under Independent Review `gov-ce-001-work-package-amendment-2026-11-05-r01`
and Human Acceptance received.
P1–P6 normative text is approved but inactive pending a separate integration grant.
No active policy integration, product code, DB access or Git recording performed.

GOV-CE-001 historical setup and retention M1 remain ACCEPTED. M2/M3, canonical
migration, Git recording, Gate 5, canonical S1/DB and publication remain unexecuted
by this operation and unauthorized here. **SECURITY HOLD ACTIVE.**
