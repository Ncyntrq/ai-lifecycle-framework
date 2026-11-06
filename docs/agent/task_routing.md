# Natural-language task routing

Tool-neutral navigation for the existing [execution workflow](../plans/execution-workflow.md).
**Successful routing does not equal authorization.** Successful task-ID resolution
implies neither readiness nor authorization. This document selects sources
and process; it owns no task state, roadmap or permission. Preserve the
[authority hierarchy](project_context.md#authority-and-routing). The
[task execution contract](task_execution_contract.md) owns execution/authorization
interpretation; the [review contract](review_contract.md) owns independent review.
The [operational review loop](review_loop.md) connects handoff and short-prompt
operations within those contracts; it creates no additional state authority.

## Routing pipeline

```text
User instruction -> locate governance / requested operation -> governance preflight
-> canonical target resolution / authority
-> Definition of Ready / task-contract classification -> authorization -> relevant context/skill
-> execute or stop -> applicable verification/review and evidence handoff
```

For substantive implementation/resume/review, run
`python scripts/check_agent_state.py` (or `--json`) from the repository before
trusting derived state. This [offline read-only checker](../../scripts/check_agent_state.py)
validates evidence, not permission. On failure, inspect canonical sources and
report the precise issue; do not rely on stale pointers, self-refresh bindings or
advance task state. Trivial read-only questions need not run it.

Accept natural-language Vietnamese and English without special syntax or exact
keywords. Interpret meaning and context, not a keyword-only parser. Separate
multiple requested operations and check each boundary; “implement and push” does
not merge implementation and publication permissions. Once resolved, briefly
identify the operation, qualified target and governing source; proceed without
asking the user to repeat information already available in the repository.

## Requested operation

These examples illustrate intent, not executable commands or authorization grants.

| Operation | Example requests | Process to select |
| --- | --- | --- |
| STATUS / EXPLAIN | “Tôi nên làm gì tiếp theo?”, “What next?”, “Explain this task.” | Distinguish roadmap-next, executable-next and planning required. Evaluate readiness before recommending an implementation prompt; name missing specification or actual prerequisite gates. Advice starts neither planning nor implementation. |
| PLAN / DECOMPOSE | “Phân rã M3-002.”, “Plan this feature.” | Locate existing plan and decomposition gates; use applicable PLANS guidance. Do not convert a planning request into code. |
| IMPLEMENT / MODIFY | “Làm X.”, “Implement X.”, “Làm task M3-003-S2.” | Resolve X, evaluate all eight readiness elements and gates, then implement only if EXECUTABLE and authorized. Otherwise zero subject edits, precise gap/blocker report, stop; no automatic PLAN / DECOMPOSE. |
| VERIFY / TEST | “Chạy lại test cho phần vừa làm.”, “Rerun the tests.” | Identify the affected contents and required checks; inspect fixture/resource effects and surviving verification authority. No automatic fixes or exhausted-retry bypass. |
| REVIEW | “Review task này.”, “Review độc lập task này.”, “Review B2-05.”, “Review this change.” | Apply the review contract and operational loop; independently find requirements and inspect the actual revision/diff. Remain read-only; no implicit record write. |
| REVIEW RECORDING | “Ghi nhận review.”, “Lưu review vừa rồi.”, “Record this review.” | Create only the separately authorized new v2 evidence record and durable archive for the exact completed review; preserve its verdict/findings and validate with the checker. No subject edits. |
| REMEDIATE REVIEW FINDINGS | “Sửa theo review.”, “Fix those findings.” | Resolve the review/task, fix only identified in-scope findings, re-verify and stop at re-review pending. This does not authorize independent re-review or unrelated cleanup. |
| RE-REVIEW | “Review lại.”, “Re-review this task.” | Independently review the current subject, closure evidence and affected regressions; preserve old verdicts. Read-only unless new record creation is separately requested. |
| CONTINUE / RESUME | “Tiếp tục phần đang làm.”, “Continue the previous task.” | Reconstruct the interrupted operation and surviving grant using the resume procedure below. |
| GIT RECORDING | “Commit phần này.”, “Commit this change.” | Resolve exact paths/contents and explicit Git scope under AGENTS/PLANS. Protect unrelated work/index; no implicit push. |
| REMOTE / PUBLICATION | “Push lên GitHub.”, “Publish this.” | Check publication authority and security gates before remote setup or delivery; SECURITY HOLD currently blocks publication. |
| DESTRUCTIVE / SECURITY-SENSITIVE | “Xóa database test.”, “Reset the database.”, “Change credentials.” | Locate exact target/operation restrictions in the task contract and PLANS; do not execute without required explicit scope. |

## Target resolution order

Prefer the first supported match; use later sources to corroborate it or resolve
missing detail, never to override an explicit target with a convenient substitute:

1. Exact qualified task/slice ID explicitly supplied by the user.
2. Exact named task or document section supplied by the user.
3. Explicit review ID/finding reference and its bound task/revision.
4. Actual current session/worktree/review context for “task này”, “phần này”,
   “cái vừa làm”, “phần vừa làm”, “review vừa rồi” or “sửa nó”.
5. [current_stage.md](current_stage.md) as a convenience pointer for “tiếp tục”,
   “làm tiếp” or “what next”; distinguish product work from governance bootstrap.
6. Focused search of canonical taskboard headings/entries for a named feature or
   domain. Follow the linked roadmap/plan only if no bounded task is found; an
   unallocated feature needs planning, not a fabricated task ID.
7. If materially different candidates remain, ask one concise question that
   distinguishes them. If evidence is absent, ask for the missing target/reference.

For current product work, confirm the candidate in the
[4.2B taskboard](../plans/checkpoint-4.2b-tasks.md), including its authorization
ledger, dependencies and linked [ExecPlan](../plans/checkpoint-4.2b.md) sections.
Qualify IDs by checkpoint; a slice suffix must have an approved canonical mapping.
An exact ID requires lookup, not a request to explain the task again. If the ID
does not exist as written, report the actual mapping/planning evidence rather
than inventing it or silently selecting another task. Classify the target through
the task contract before any dependent action.

For bounded governance work outside the product board, use its explicit human
instruction, linked repository specification and observed Git evidence; do not
manufacture a product task entry. For B2-06, follow the
[pilot specification](../plans/execution-workflow.md#b2-06--fresh-session-agent-workflow-pilot)
in the existing planning layer. Governance IDs undergo the same
[Definition of Ready](task_execution_contract.md#definition-of-ready) as product IDs.
If the ID resolves but that specification is incomplete, report the exact missing
elements and stop without edits or an open-ended question. Planning requires its
own user intent; a requirement gap is not a delegation of planning to implementers.
Review records identify reviewed contents, not canonical task status. Neither a
diff nor a record's existence establishes implementation or acceptance authority.

For review-loop references, use the resolved task, actual current subject, valid
records and available conversation context together. A historical PASS does not
approve changed content; do not select a stale subject merely because its record
is recent. Ask one concise question when unrelated dirty scopes or multiple
review/finding sets cannot be separated. A clear target needs no repeated consent.

## Continue and references to prior work

For “Tiếp tục”, “Làm tiếp phần đang làm”, or “Tiếp tục task trước”:

1. Inspect actual worktree/index state and relevant diffs first, including new files.
2. Consult current_stage for the candidate and recorded next action.
3. Confirm task/operation and partial-work evidence against canonical taskboard and
   relevant ExecPlan sections (or the explicit bounded governance instruction).
4. Re-evaluate the Definition of Ready and check that prior authority still covers
   this action, including exclusions, spent retries, review/acceptance gates and
   ownership of interrupted work.
5. Continue only when target and surviving authority are unambiguous; otherwise
   report the exact blocker or ask the one necessary clarification.

Unfinished files are not permission. A clean worktree does not prove completion.
Git identifies actual contents; canonical sources determine task state/permission.
If they contradict current_stage, report the discrepancy and use those sources;
never silently refresh the pointer or advance state without recording authority.

A fresh session must not invent prior conversational context for “this” or “it”.
Use the actual diff, bound review records, pointer and canonical references. Resolve
a uniquely supported target without asking; recency or a single dirty file alone
is insufficient when its task/scope is unclear. Ask about conflicting review
revisions or multiple plausible targets only when repository evidence cannot
separate the requested scope deterministically; unrelated changes alone need no
question when the target is already clear.

## Progressive context loading and skills

Start with repository entry instructions, [project context](project_context.md),
current_stage, this routing document and the task execution contract. Perform the
AGENTS Git preflight; read only the current entry/relevant links in
[docs/current.md](../current.md), not its historical tail by default. Then load the
resolved canonical task entry, relevant ledger grants/dependencies and only the
needed ExecPlan sections, accepted ADRs, skill and affected source/tests. Consult
[PLANS](../../.agent/PLANS.md) for applicable planning/evidence/operation rules.

Use scoped heading/ID searches and follow direct evidence links. Expand context
only to resolve a dependency, conflict, ownership question or verification need.
Do not ingest the entire ExecPlan, every ADR/skill, historical documents or whole
repository unless the resolved task genuinely requires that breadth. An unresolved
target calls for focused discovery, not a whole-repository scan.

Review sessions additionally load the review contract; load
[review storage conventions](../reviews/README.md) when referencing or authoring
review evidence. Follow [review_loop.md](review_loop.md) for the requested review,
recording, remediation or re-review operation. Record authoring still needs its
documentation scope. For fixes, load the identified review/findings and their
revision binding before editing; an agent who fixes cannot independently review
the resulting diff. Only writing self-excluded review evidence preserves that role.

| Existing repository skill | Load only when applicable |
| --- | --- |
| [checkpoint-implementation](../../.agents/skills/checkpoint-implementation/SKILL.md) | Authorized lifecycle checkpoint/substantial feature implementation or continuation. It excludes standalone review and documentation-only setup. |
| [checkpoint-verification](../../.agents/skills/checkpoint-verification/SKILL.md) | Code testing, review or delivery readiness: executed affected checks and DoD evidence; follow task-specific limits and exact DB permission rules. |
| [architecture-review](../../.agents/skills/architecture-review/SKILL.md) | Architecture-sensitive decisions/reviews involving ownership, states, contracts, transactions/concurrency, authorization or provenance. It supplies review, not authority to decide architecture or fix. |
| [database-migration-safety](../../.agents/skills/database-migration-safety/SKILL.md) | Schema/Alembic/constraints or historical data preservation work; add only the necessary implementation/review/verification skills. A skill's DB commands do not grant target access or destructive scope. |

STATUS and ordinary navigation need no implementation skill. Documentation-only
work uses applicable offline Markdown/Git checks. Load multiple skills only when
their actual scopes apply; never load all four by default. Skill activation grants
no authority and is not claimed to happen automatically in any external tool.

## Boundaries, interruptions and scenario expectations

Apply the task contract's [authorization](task_execution_contract.md#authorization-by-operation)
and [stop rules](task_execution_contract.md#stop-and-clarify-only-at-a-real-boundary),
without duplicating them here. Routing a migration does not authorize destructive
operations; locating a finding does not authorize unrelated cleanup; routing a
publication request cannot release **SECURITY HOLD ACTIVE**. Do not ask again for
routine reads, bounded implementation choices or local checks already authorized.
Stop at real gates; ask one concise disambiguating question only when needed.

These are static expected routes, not executed product actions or runtime tests:

| Scenario | Expected route and boundary |
| --- | --- |
| A — “Làm M3-002.” | Exact canonical lookup -> IMPLEMENT intent -> placeholder classification. Check children only within explicit child authority and readiness; otherwise zero edits, report the exact missing gate and stop. Never code the placeholder or start decomposition without separate planning intent. |
| B — “Làm M3-003-S2.” | Resolve M3-003 and the planned S2 reference. At the B2-03 baseline, the board maps M3-003 to S1 only; S2 lacks approved mapping/authority and S1 review prerequisites remain open. Explain those gates; imperative wording grants no bypass and creates no S2 ID. |
| C — “Tiếp tục phần đang làm.” | Worktree -> pointer -> canonical task/ExecPlan -> surviving authority. Continue only a unique authorized operation; at a product blocker report the gate instead. |
| D — “Review task này.” | Resolve the unique actual diff/task or clarify; independently discover requirements and apply the review contract read-only. |
| E — “Sửa theo review.” | Find bound review/findings -> in-scope remediation authority -> affected verification -> required independent re-review. No unrelated cleanup. |
| F — “Commit phần này.” | GIT RECORDING -> identify exact contents/paths and scope. The request can supply explicit bounded commit authority once the target is clear and policy gates hold; clarify only unresolved scope. Include no unrelated changes, preserve unrelated index entries and do not infer push permission. |
| G — “Push lên GitHub.” | REMOTE / PUBLICATION -> active SECURITY HOLD -> stop. Do not add a remote or push. |
| H — “Làm X.” where X exists but lacks acceptance criteria / verification | PLANNING-ONLY / NOT READY, identify both gaps and source sections, zero edits and stop. Do not invent a plan or ask the user how to implement X. |
| I — “What next?” where roadmap-next is unready | Name that roadmap item and the required planning/specification operation; distinguish any actually executable authorized work. Do not offer the unready item as an implementer-ready prompt. |
| J — “Làm B2-06.” | Resolve the linked pilot specification, check readiness-remediation acceptance/commit and fresh-session prerequisites; execute only the authorized pilot phase, then stop at separate reviewer/recording/acceptance/Git gates. |

Review, recording, remediation, re-review and local Git recording remain separate
grants. In particular, “Ghi nhận review.” does not authorize remediation and
“Sửa theo review.” does not authorize independent re-review. See the loop's
[A–J scenarios](review_loop.md#static-scenarios-and-runtime-limit) for the complete
operational cases, including superseded records and changed subjects.

Recheck canonical evidence when these examples are used; they are not a parallel
taskboard. VERIFY requests select the resolved task's allowed checks, not a default
full suite. “What next?” reports the canonical next gate/eligible work without
starting it. A roadmap position is not executable-next: if specification is missing,
report planning required; if a defined task is blocked, name its unblock condition.
Complete authorized work through the existing workflow and contracts;
verification, independent review, human acceptance and DONE remain separate.

## Discovery and acceptance limits

`docs/agent/*` supplies the common tool-neutral governance model.
[AGENTS.md](../../AGENTS.md) is the repository entrypoint where supported/discovered;
file presence does not prove that Codex, Antigravity or another agent loads it or
its linked skills. B2-03 establishes static routing readiness only. Fresh-session
runtime acceptance requires separate Codex/Antigravity pilots after independent
review; no automatic discovery, adapter or handoff is claimed here.

B2-04 adds bounded deterministic evidence checks; it does not implement semantic
task routing, a permission engine, CI enforcement, automatic state regeneration
or product work. The maintainer reports a successful Antigravity fresh-session
REVIEW pilot for B2-03; preserved B2-03/B2-04 records identify fresh Antigravity
review sessions. Those scoped observations do not establish every tool/operation's
discovery behavior or automatic handoff. B2-05 statically connects the operational
review loop; B2-06 remains the separate fresh-session end-to-end pilot.

<!-- gov-ce-001:start -->
## Work Package, Phase and milestone continuation

Named “Tiếp tục Work Package X.” / “Continue Work Package X.” and phase resume use [P1 admission](continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary) and [P4 durable resume](continuous_execution.md#p4--compact-package-resume) after canonical operation/target resolution. Reconstruct the surviving grant, child order, gate map, partial effects, content identity, spent retries and exact next safe action. Apply per-child readiness and P2 failure/dependency limits; continue only eligible covered work. Default remains one authorized milestone unless broader transitions are expressly granted. At READY_FOR_REVIEW report the independent-review gate; do not restart authoring, self-review or acceptance. Tool changes and short prompts add no authority. For P1–P6 integration resolve the [canonical amendment plan](../plans/gov-ce-001-work-package-amendment.md); historical [setup](../plans/continuous-execution-governance.md) remains accepted for its own scope.
<!-- gov-ce-001:end -->
