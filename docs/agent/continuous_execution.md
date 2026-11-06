# Repo-native Continuous Execution Governance

Process guidance within the [execution workflow](../plans/execution-workflow.md),
[task execution contract](task_execution_contract.md) and
[operational review loop](review_loop.md). This document owns no task state or
permission. It extends their bounded sequential execution and durable evidence;
it creates no scheduler, permission engine, second taskboard or automatic agent
communication. **SECURITY HOLD ACTIVE; no publication is authorized.**


The accepted [Work Package amendment](../plans/gov-ce-001-work-package-amendment.md)
is integrated here under its separate P1–P6 implementation grant. P1–P5 below
define the active process; P6 integration evidence, independent review and human
acceptance are recorded in that canonical plan. Historical setup acceptance
does not accept changed integration contents or authorize a future operation.

## Phase and milestone execution envelope

A phase is an ordered set of milestones in an authoritative plan. A milestone
contains canonical executable tasks and its acceptance boundary. These are
execution scopes, not new product states. A phase name, accepted plan or request
to continue cannot supply missing child mappings, readiness or operation grants.

Before execution, locate the following in the canonical task/authorization ledger
and linked ExecPlan. For standalone governance, use its bounded canonical plan:

| Envelope field | Required evidence |
| --- | --- |
| Identity and order | Qualified phase/milestone/task, canonical source, dependencies and selection order. |
| Authority | Actual human instruction/reference, permitted operations and semantic/path/resource boundary; conditions, expiry, spent retries and superseding restrictions. |
| Readiness | All eight Definition of Ready elements, satisfied prerequisites and applicable accepted design. |
| Continuation boundary | Which tasks and milestone transitions are expressly covered, required reviews/human gates, and the stop condition. |
| Verification | Required commands and success criteria, exact authorized resources, content identity and permitted retries. |
| Handoff | Authorized evidence locations, partial results, next action and unresolved gates. |

Document the envelope in existing task/plan locations; a new authorization ledger
or mutable agent registry is unnecessary. Do not copy whole policies into it.
The human instruction is the authority; an agent's transcription is evidence to
check and cannot enlarge it. A later narrower restriction controls its scope.

The default remains one authorized milestone. Crossing into another milestone
requires an explicit surviving grant covering that transition, all intervening
review/acceptance gates satisfied, and the next task ready. A phase-wide grant may
cover multiple named milestones only under those same conditions. Generic
"continuous execution" never grants product work or milestone expansion.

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

## Impact & Conflict Analysis

Before the first subject edit, before each task/milestone transition, and when
requirements, reviewed contents, resources or authority drift, inspect the actual
Git diff and affected dependencies. Record a concise analysis in the active
ExecPlan, with source paths, impact, conflict, disposition and verification:

| Surface | Questions to resolve |
| --- | --- |
| Requirements and authority | Do task, accepted plan/ADR, human grant, retry limits and stop condition agree? Which more-specific authority applies? |
| Whole-system behavior | Which owners, public contracts, callers, lifecycle states, evidence/provenance, persistence and historical consumers could change? Read the relevant design and code when affected. |
| Operational integration | Do entrypoints, routing, selection, readiness, skills, checks, review bindings, handoff and security gates remain consistent? |
| Existing work | Which staged, unstaged and untracked contents belong to others or earlier scopes? Are there overlapping writers, immutable evidence or an exact frozen candidate? |
| Verification and recovery | Which results become stale? Which checks/resources are permitted? How can interrupted work be resumed without replaying side effects or destroying evidence? |

Use evidence-backed dispositions: compatible within grant; affected checks
required; resolved navigation drift; or blocking conflict requiring the named
decision/authority. This is analysis, not independent review or architectural
approval. Do not invent severity/status vocabularies for canonical taskboards.

Resolve derived-pointer drift against canonical sources and report it. Refresh
navigation only within authorized scope. Material canonical conflicts, significant
unaccepted architecture, incompatible ownership or uncertain external effects
stop the affected work. Do not hide them with a new state, alternate task or
environment workaround. Unrelated dirty work alone is not a blocker when its
boundary is clear and can be preserved. Continue independent authorized work only
when it does not bypass ordering, a required stop or the affected dependency.

## Continuous execution loop

1. Perform repository startup and the offline governance checker. On failure,
   stop relying on derived state, inspect canonical evidence and report the cause;
   PASS proves integrity only. Resolve the actual operation and surviving envelope.
2. Select the earliest eligible canonical task in the granted range. Check
   readiness, dependencies, ownership, resource permissions and Impact & Conflict
   Analysis. No eligible task means a precise blocker/gate report, not speculative
   planning, a substituted task or permission request for already known scope.
3. Record IN_PROGRESS where the canonical policy and grant permit it, then execute
   the bounded operation. Recheck before irreversible effects. Never replay an
   interrupted DB/external write merely because a checkbox is incomplete.
4. Execute affected permitted checks; bind commands, exits, PASS/FAIL/SKIPPED and
   limits to actual contents. Correct ordinary in-scope implementation failures
   under surviving authority; honor retry limits. A remaining required failure or
   skip prevents VERIFIED and advancement. Preserve failed evidence.
5. Record results once in the active task/ExecPlan, then update authorized derived
   handoff links. Reconcile partial writes from canonical evidence and actual Git;
   neither newest prose nor file existence establishes completion.
6. At a required review boundary, leave READY_FOR_REVIEW (or the task's existing
   equivalent), with content identity and next operation. Stop the implementer
   there. Otherwise continue eligible tasks within the envelope without a prompt
   for every atomic step. Re-evaluate the envelope before crossing a milestone.

Stop the affected execution at its explicit user stop, required review/human
gate, scope boundary, unmet dependency, unresolved required check, missing/exhausted
grant, material conflict or uncertain ownership/effects. A package-wide stop ends
the whole loop; a child blocker permits independent work only under all P2 lane
conditions. Preserve partial work and write a durable handoff within authorized
locations. Do not auto-expand the
grant, create a new plan for an unready implementation request, or auto-retry a
spent check. A READY_FOR_REVIEW stop does not authorize later remediation.

## P2 — Execution, ordinary failures and dependencies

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

## Independent Review and Human Gates

Use the existing [review contract](review_contract.md) and
[review storage convention](../reviews/README.md). A distinct human or separately
tasked agent/session that did not author the subject independently resolves
requirements and inspects the actual diff and evidence. Implementer self-checks
cannot issue the independent verdict. No delegation or external messaging is
authorized by this protocol. A reviewer who fixes becomes an implementer for the
changed scope and needs another independent reviewer.

Review is read-only. Record authoring is separately authorized, uses the current
v2 binding/durable archive convention and preserves predecessors. An old PASS
covers its identified historical bytes; changed scope needs re-verification and
independent re-review. On FAIL, only authorized finding remediation may proceed;
the reviewer must confirm closure. Use the existing three verdicts and blocking
classification, without inventing acceptance from a passing checker.

These are semantic boundaries, deliberately not numbered "Gate 1–5":

| Boundary | Required condition to cross |
| --- | --- |
| Execution admission | Ready canonical task, satisfied dependencies and actual operation/resource grant. |
| Review | Verified identified subject handed to an independent reviewer under a review request. |
| Human acceptance | Actual human acceptance bound to scope/revision and authorized recording; review PASS alone is insufficient. |
| Milestone/phase continuation | Explicit coverage of transition, satisfied task-specific review/acceptance and next-task readiness. |
| Git recording | Separate explicit path/content grant and all applicable task gates; preserve unrelated index/work. |
| DB, destructive or security-sensitive work | Exact target/operation permissions and safeguards required by AGENTS/PLANS and the task. |
| Publication/remote/CI | Separate authority and satisfied security gates; active SECURITY HOLD blocks publication. |

The existing **PUB-V01 Gate 5** retains its exact meaning and prerequisites in the
[successor plan](../plans/pub-v01-successor-candidate-plan.md#milestones-and-governance-gates-future-work-not-authorized-now)
and [DoR](../plans/pub-v01-definition-of-ready.md). This governance does not open
it, renew canonical S1 typing authority, authorize the full runner/DB or alter
candidate/runtime admission. Acceptance of one scope never accepts another.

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

## Durable Handoff and short-prompt resume

The repository is the durable handoff medium. Use canonical task/ledger and active
ExecPlan for authority, execution detail and evidence; docs/current.md and
current_stage.md hold only navigation. Update canonical evidence before pointers.
Do not introduce a second state store or transfer authority through chat summaries.

At each milestone, interruption, context limit or stop, persist enough to resume:

- Qualified task/phase/milestone and canonical plan/ledger links; exact surviving
  grant, exclusions, retry state, role and required stop.
- Branch/full HEAD, index and staged/unstaged/untracked subject identity; changed
  paths and exact relevant content hashes/manifests or diff identity, including
  deletions/renames and protected pre-existing work. HEAD alone is insufficient.
- Completed versus partial work, commands/exits/output/evidence paths, required
  failures/skips and affected-result invalidation after edits.
- Latest applicable bound review/findings/closure evidence, human decisions and
  unresolved gates. Never label a self-check an independent review.
- Interrupted effects already performed, safe next action, pending operation and
  the precise unblock condition. Avoid secrets and unrestricted tracebacks.

A fresh Codex or Antigravity session follows the same repository contracts:
inspect Git first, read AGENTS.md and linked startup context, run the checker,
resolve the canonical envelope, then compare partial work and current permissions.
Do not rely on tool memory, agent name, recency or the previous implementer's
assertion of permission. Confirm no overlapping writer before resuming edits;
unclear ownership/effects means stop, not blind replay. Changing agent tools does
not renew exhausted grants or invalidate historical evidence by itself.

| Short prompt | Required route |
| --- | --- |
| "Tiếp tục phần đang làm." / "Continue." | Current pointer -> canonical task/plan -> surviving operation/grant -> readiness and impact check -> execute only if eligible; otherwise report the next gate. |
| "Tiếp tục milestone X." | Resolve X and actual transition coverage; do not infer permission for another milestone or blocked children. |
| "Review task này." | Resolve current actual subject and independent reviewer role; read-only review under the existing contract. |
| "Ghi nhận review." | Resolve completed exact review; separately authorized new v2 record/archive only. |
| "Sửa theo review." / "Review lại." | Separate bounded remediation from independent re-review; retain old verdicts. |
| "Trạng thái và bước tiếp theo?" | Distinguish roadmap-next, executable-next and planning/gates still required; no execution grant. |

If multiple materially different targets or grants remain, ask one focused
question. Do not ask for information already in the repo. A short prompt supplies
intent; it cannot bypass missing acceptance, resources, readiness or explicit stop.

Automatic AGENTS/skill discovery by either tool is **not proven** by these files.
If a tool has not loaded repository instructions, use this explicit bootstrap:
"Đọc AGENTS.md trong repo, làm theo startup và tiếp tục GOV-CE-001 trong phạm vi
quyền hiện hành." Then the same short prompts apply. This is a documented entry
path, not an installed Antigravity adapter or background execution service.
Fresh-session runtime pilots for each tool/operation need their own bounded
authority and observed evidence; static scenario checks do not establish them.


### P4 — Compact package resume

Use the handoff fields above for the whole package, including spent retries,
completed and partial effects, full HEAD/index/subject identity and the exact
next safe operation. A task transition needs only a concise Impact & Conflict
Analysis delta unless requirements, effects, resources or authority change.
Do not rewrite frozen subjects to update navigation; identify new coverage.

| Short prompt | Required package route |
| --- | --- |
| “Tiếp tục Work Package X.” / “Continue Work Package X.” | Resolve X, Git/partial effects, canonical grant/gate map, then ready eligible work until the next required stop. Missing transition/resource authority is reported. |
| “Tiếp tục phần đang làm.” | Confirm the unique canonical operation/role. At READY_FOR_REVIEW report independent review pending; do not resume authoring or self-review. |
| “Review amendment GOV-CE-001.” | A distinct reviewer resolves the exact current subject and performs read-only review; the author cannot become independent by changing roles. |
| “Sửa theo review.” | Resolve bound findings, execute only authorized remediation and affected checks, then stop for independent re-review. |
| “Tiếp tục M2.” after accepted retention M1 | Report the missing separate M2 grant; neither M1 acceptance nor package policy authorizes migration. |

If instructions were not loaded, explicitly bootstrap: “Đọc AGENTS.md, làm theo
startup và tiếp tục Work Package X trong quyền hiện hành.” Ask once only if
several materially different targets remain. Inspect actual effects and ownership
before replaying any interrupted command; uncertain DB/external writes stop for
reconciliation. Resume renews no spent retry and reverses no explicit stop.

## P5 — Practical orchestration contract

Distinguish policy permission, exposed capability and demonstrated execution.
The portable baseline is one active agent executing serially inside its granted
package, with durable handoff at interruption. Markdown is neither a scheduler
nor an installed adapter; a final response promises no unattended execution.

| Surface | Authority and evidence limit |
| --- | --- |
| Active turn and local tools | Use only currently exposed capabilities within actual grants. Session, context and time limits may interrupt work; persist the next safe action. |
| Subagents | Availability and slot counts depend on the host/session. Explicit delegation authority is required; coordinate shared-file ownership. An author/fixer cannot supply independent review of its changes. |
| Desktop chats/threads | Creation, messaging, handoff and checkout effects retain their own explicit authority and host restrictions. Tool availability supplies none. |
| Optional persistent Goals | Create only under explicit user intent and exposed tool contracts. Goal support creates no repository permission beyond the gate map. |
| Codex and Antigravity | Use the same repository bootstrap/resume contracts. File presence proves neither automatic discovery nor native cross-tool or unattended handoff. |
| Offline checker | Integrity only; it proves neither task readiness, authority, gate scheduling, reviewer independence nor orchestration. |

A future runtime pilot requires a separate bounded grant: named tool/version,
fresh session and instruction-discovery mode, disposable local subject/resource
limits, interruption point, before/after identities, resumed next action,
expected gate and observed transcript/command evidence. Exercise ordinary resume,
missing grant, reviewer independence and spent retries separately. No ungranted
product, retention M2/M3, DB or publication action may serve as a pilot. Static
scenario checks do not establish fresh-session or cross-tool execution.

Historical setup grant, acceptance and evidence remain in
[GOV-CE-001](../plans/continuous-execution-governance.md). The
[amendment integration plan](../plans/gov-ce-001-work-package-amendment.md) owns
this changed package and its pending review. Neither supplies authority for a
future task; subsequent work uses its own canonical grant and gates.
