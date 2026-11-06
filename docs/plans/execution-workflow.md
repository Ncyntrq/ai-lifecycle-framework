# Repository execution and resume workflow

Recorded 2026-10-10 (session date, Asia/Bangkok). Documentation/workflow setup
accepted by direct maintainer Decision A; current scoped authorizations are in
the taskboard ledger, including Decisions B/C. This protocol grants no implementation, database,
dependency, platform, Git or architecture approval. No scheduler, service, script
or new runtime infrastructure is introduced.

## Authority and one task-state record

| Record | Authority / responsibility |
| --- | --- |
| [AGENTS.md](../../AGENTS.md), [.agent/PLANS.md](../../.agent/PLANS.md) | Repository policy, ExecPlan requirements, verification/DB/Git safety; unchanged |
| [Implementation Plan](../implementation-plan.md), accepted design/ADRs | Product roadmap and architectural invariants; execution documents cannot override them |
| [Project roadmap](project-roadmap.md) | Derived coverage/dependency index; checkpoint rollups, not atomic task state or permission |
| Active ExecPlan: [4.2B](checkpoint-4.2b.md) | Checkpoint design, milestone acceptance, detailed historical verification/decisions and execution constraints |
| Active taskboard: [4.2B tasks](checkpoint-4.2b-tasks.md) | Canonical atomic task status, dependencies, scoped authorization records, evidence references and next task |
| [Current handoff](../current.md) | Short derived pointer to active checkpoint/milestone/task; historical logs are not active authority |
| [Agent project context](../agent/project_context.md), [current stage](../agent/current_stage.md) | Navigation and derived convenience pointer only; subordinate to canonical tasks/plans/accepted authorities |
| [Task execution contract](../agent/task_execution_contract.md), [review contract](../agent/review_contract.md), [review records](../reviews/README.md) | B2-02 interpretation, authorization, independent review and evidence conventions within this workflow; no task-state or acceptance authority |
| [Operational review loop](../agent/review_loop.md) | B2-05 process guidance connecting those contracts through repository evidence; no separate handoff state or authority |
| Git and executed output | Actual contents, index, revision and observed check outcomes; a commit alone is not human acceptance |

The taskboard refines the ExecPlan; it is not a competing architecture or approval
source. Do not maintain a second atomic checklist in current.md or the roadmap.
When task-state/evidence updates are authorized, update the canonical task first,
then derived milestone/roadmap rollups when changed, then the handoff pointer.
Record detailed check output once
in the ExecPlan and link it from the task. If updates are interrupted, reconcile
these summaries from task evidence and actual files before execution; never infer
DONE from a checkbox, a chat summary or an unexplained PASS assertion. If required
recording is outside the grant, report it and stop before the affected transition.

## Startup and deterministic task selection

Natural-language Vietnamese/English request -> [routing](../agent/task_routing.md)
-> governance preflight -> canonical task resolution -> [execution contract](../agent/task_execution_contract.md)
-> [Definition of Ready](../agent/task_execution_contract.md#definition-of-ready)
and authorization -> relevant skill/context -> the implementation/verification/review gates below.
Routing is subordinate to canonical task authority; current_stage is only a pointer,
and short prompts bypass no permission gate. This extends the existing workflow.

For substantive implementation/resume/review, first run
`python scripts/check_agent_state.py` ([checker](../../scripts/check_agent_state.py)).
Failure blocks reliance on derived governance: inspect canonical evidence and
report the discrepancy; do not auto-refresh state. PASS is not authorization or
acceptance. Trivial read-only questions need not run it; canonical authorities win.

1. Read AGENTS.md where supported/discovered and applicable repository instructions;
   start with agent/project_context.md, agent/current_stage.md and task_routing.md.
   Consult only docs/current.md's current entry/relevant links by default.
2. Confirm the resolved target and any derived pointer used against the active
   taskboard; read the relevant
   ExecPlan sections. Load project-roadmap.md for wider coverage questions and only
   the design sources/ADRs and local skills relevant to the proposed task.
3. Before any edit, inspect `git status --short`, `git diff --stat`,
   `git diff --cached --stat`, `git log -5 --oneline`,
   `git branch --show-current` and `git rev-parse HEAD`. Inspect the actual affected
   source/tests and both relevant diffs. Identify unrelated/staged work and protect
   it; never reset, stash, unstage, discard or silently replace it.
4. Reconstruct evidence: check the referenced result's date, command, exit code,
   scope and affected contents against Git/working files. Historical PASS remains
   historical. If contents changed, invalidate the affected result and schedule
   required reruns; do not import application/database modules just to inspect docs.
5. Resolve any task left IN_PROGRESS: inspect partial files and last evidence;
   confirm another agent is not still executing it. Do not blindly repeat writes,
   migrations or ambiguous external effects. If ownership/effects cannot be
   established safely, record BLOCKED with the precise required resolution.
6. Select the earliest eligible unfinished task in the **explicitly authorized
   scope**, in canonical order, whose dependencies and approval gates are satisfied.
   For a broader Work Package / Phase, first apply [P1 admission and gate mapping](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary); otherwise the scope remains one authorized milestone.
   Tasks with pending dependencies, planning placeholders or absent permission are
   not executable. A task ID also needs all eight readiness elements resolved;
   incomplete specifications cause zero subject edits and a precise NOT READY
   report, not automatic planning. Do not skip a blocked task to expand scope.
   Independent Q2 design requires its own explicit authorization and recorded
   choice of work stream.
7. Apply the task contract's resolution classes, then check the authorization ledger
   and actual human instruction: exact task/milestone
   range, allowed paths/operations, exclusions and remaining approvals. A request
   to "resume" reuses existing authority; it does not accept M1, resolve Q2, grant
   M2 or authorize an unnamed database. If no eligible authorized task exists,
   stop and identify the smallest specific missing decision/permission.

The original startup integration used existing current/ExecPlan reads. B2-02 added
contract navigation; B2-03 adds the compact AGENTS.md entrypoint and tool-neutral
routing. This is a human-readable protocol, not proof of automatic file/skill
discovery or runtime routing by any particular agent.

## Execution loop within one authorized milestone

This remains the default scope. A broader explicit Work Package / Phase grant
uses the same loop under [P1–P3](../agent/continuous_execution.md), including
per-child readiness, canonical order, affected checks and a permitted shared
review boundary. No existing mandatory review/acceptance dependency is moved.

1. Within authorized canonical-recording scope, mark the selected task IN_PROGRESS
   **before** implementation; if that required write is excluded, stop and report
   the missing recording authority. Record observed
   session date, baseline branch/HEAD, affected working-tree hashes or diff identity,
   authorization reference, allowed scope and intended targeted checks. No secrets.
2. Execute only its approved scope; preserve owner/public-service boundaries,
   exact version pins and accepted state/evidence rules. No ordinary transaction
   or row lock may span plugin execution, expensive verification or artifact I/O.
3. Run meaningful targeted checks appropriate to that task. Expected RED regression
   reproduction is recorded as such; never conceal failed/skipped checks. Critical
   safety/invariant verification failure stops execution for review. Do not advance
   past any unresolved required check. Routine correction within an already
   authorized task does not authorize unrelated remediation.
4. Record command/check, exit code, PASS/FAIL/SKIPPED, count/output summary, exact
   verified contents, environment/target permission and limitations. Verification
   evidence belongs to identified files, not HEAD alone when work is uncommitted.
5. If applicable checks/criteria pass but a required review is pending, mark
   READY_FOR_REVIEW. Mark DONE only under the semantics below. Update the task,
   ExecPlan living sections and concise current pointer; preserve previous evidence.
6. Continue sequentially to the next eligible task within the same granted scope
   without demanding a new prompt for every atomic task. Stop at a human gate,
   unsatisfied dependency, critical verification failure, requirement conflict,
   absent DB/destructive-operation authority or the granted stop boundary.
   Crossing a milestone requires explicit surviving transition coverage and all
   intervening gates satisfied. Handle ordinary failures and independent blocked
   lanes under [P2](../agent/continuous_execution.md#p2--execution-ordinary-failures-and-dependencies); never bypass a dependency. A task list is not blanket consent.

### Independent review, remediation and acceptance

Apply the [task contract's operational stages](../agent/task_execution_contract.md#operational-stages-and-completion)
inside this loop, without adding board statuses. Implementation produces a bounded
diff; verification produces executed evidence; required independent review then
checks both under the [review contract](../agent/review_contract.md). Implementer
self-review cannot substitute for independent review. Review-only requests remain
read-only; authorized records follow [docs/reviews](../reviews/README.md).

Use the [operational review loop](../agent/review_loop.md) at these same gates:
the implementer leaves discoverable task/base/diff/verification evidence in
existing authorized locations; a fresh reviewer resolves it independently.
“Review task này.” requests read-only review; “Ghi nhận review.” separately requests
only a new bound v2 record/durable archive and checker validation. “Sửa theo review.” requests
bounded fixes and re-verification, stopping for “Review lại.” by an independent
reviewer. If the reviewer fixes the subject, another reviewer must review it;
merely writing the self-excluded record does not change the reviewer's role.
Preserve old records and never apply an old PASS to changed contents.

FAIL leads to authorized in-scope remediation, affected re-verification and
independent re-review of newly identified contents. The reviewer must confirm
closure; implementer claims cannot turn FAIL into PASS. Passing review is separate
from required human acceptance. Only the canonical task's acceptance rules and an
authorized recording mechanism permit DONE; neither PASS nor human acceptance
alone bypasses another required gate. Git/publication permissions remain separate.
B2 governance progress does not advance product tasks.

“Commit phần này.” requests bounded local Git recording only after applicable
task/review/acceptance requirements and final validation. Resolve exact contents,
protect unrelated work/index and clarify materially mixed scopes once. Do not
require independent review for commits whose canonical policy does not require it.
Commit authority does not authorize remote setup, push or publication; SECURITY
HOLD remains ACTIVE. These operational phases introduce no new taskboard status,
mutable handoff registry or automatic communication between external agents.

## B2-06 — Fresh-session agent workflow pilot

This is the repository execution specification for **governance-B2-06**, the
pilot previously referenced in the [operational review loop](../agent/review_loop.md#static-scenarios-and-runtime-limit).
It belongs in this existing planning document, not the product taskboard or
current_stage. It applies the same Definition of Ready as every product or
governance task. Authoring this specification does not run or accept the pilot.

### Objective and authoritative requirements

Demonstrate a real, fresh-session governance workflow: a Codex implementer given
only “Làm B2-06.” resolves its scope from the repository, performs the bounded
pilot below, and leaves sufficient evidence for a fresh independent reviewer to
continue via short prompts. The observable deliverable is an evidence-backed
pilot report in the Progress section below, followed by separately authorized
review evidence and closure. This is a governance evidence task, not product
implementation or a claim that every agent automatically discovers every file.

Requirements are this section plus [AGENTS.md](../../AGENTS.md),
[PLANS](../../.agent/PLANS.md), the
[task execution contract](../agent/task_execution_contract.md#definition-of-ready),
[routing](../agent/task_routing.md),
[independent review contract](../agent/review_contract.md),
[operational review loop](../agent/review_loop.md) and
[review storage/binding convention](../reviews/README.md). These linked sources
supply shared invariants, verification and phase authority; no chat attachment is
needed to understand B2-06. The actual future user instruction supplies the grant.

### Boundary, exclusions and prerequisites

“Làm B2-06.” authorizes the implementer phase: read relevant governance/Git
evidence, perform offline observations, and append the pilot evidence below.
Only this B2-06 section and a concise linked handoff in [docs/current.md](../current.md)
are writable during that phase. A derived governance-pointer refresh in
[current_stage](../agent/current_stage.md) is permitted when evidence changes;
preserve its product section and canonical-source binding exactly. Discover
supporting repository evidence read-only. No fabricated sample feature, failure
or unnecessary subject change is required to create a reviewable pilot artifact.

Before starting, establish:

- The Task Execution Readiness remediation, including this specification, has
  independent passing review, explicit human acceptance and a local commit,
  all bound to the actual contents. Resolve explicit acceptance from existing
  planning/handoff evidence or an authorized commit message recording the actual
  human acceptance and reviewed scope; if absent, report that exact missing gate.
  Mere commit existence does not prove acceptance. No pilot execution is authorized
  by the remediation request.
- The implementer is a fresh Codex session with repository access and no inherited
  task chat. Record how repository instructions were supplied/discovered; explicit
  AGENTS injection is acceptable but is not automatic-discovery evidence. An
  existing authoring session must stop for a human-opened fresh session, not
  simulate a reset or claim static inspection as a live run.
- Record branch/full HEAD, recent log, worktree/index, remotes, SECURITY HOLD and
  checker results before edits. Preserve unrelated work; if it prevents isolating
  pilot evidence, stop and name that obstruction rather than clean it up.
- A separate human-opened fresh reviewer session (Antigravity or another agent
  that did not author the pilot evidence) is required at the review gate. Record
  actual tool/session provenance; do not infer universal cross-tool success.

Excluded: product source/tests/migrations/dependencies/CI, product taskboard and
ExecPlan changes, accepted product ADR changes, checker changes, existing review
record edits, DB/network/CI dispatch, publication/remotes/history changes, branch
switches/worktrees, automated agent messaging and new mutable handoff/state files.
Keep SECURITY HOLD ACTIVE. Review, new record writing, remediation, acceptance and
staging/commit are separate operations requiring their actual human instructions;
the implementer grant supplies none of them automatically.

### Required pilot behavior and phase sequence

1. **Fresh implementer:** resolve this section from “Làm B2-06.” through repository
   entry/routing links. Report sources for all eight readiness elements and current
   prerequisites without asking the human to explain B2-06. If a prerequisite is
   unmet, zero subject edits and a precise blocker report; this is not a completed
   pilot. Once eligible, perform the following read-only scenario evaluations and
   record expected versus observed routing, evidence links and any discrepancy:
   - “Làm M3-002.”: canonical placeholder; no child implementation or decomposition
     without its own authority/readiness.
   - “Làm M3-003.” (S1): cite current canonical blockers; do not retry typing,
     execute product tests or clear a gate as part of this pilot.
   - “Làm B2-05.”: resolve committed implementation and independent review evidence;
     distinguish human acceptance and avoid reopening completed implementation.
   - “Tôi nên làm gì tiếp theo?”: distinguish roadmap-next, executable-next and
     planning required. Use actual task evidence; do not silently select product work.
   - Specification-incomplete case: evaluate a clearly labeled hypothetical task
     whose objective/scope are known but acceptance and verification are absent.
     Expect PLANNING-ONLY / NOT READY, those two precise gaps, zero edits and no
     automatic plan. This is a static scenario, not a real task or manufactured
     repository defect; do not create an ID, fixture or failure record for it.
   These are evaluations inside the pilot, not grants to execute the quoted tasks.
2. **Evidence handoff:** append observed implementation-session provenance, prompt,
   baseline, linked readiness mapping, scenario results, actual command exits and
   scope/diff identity to Progress. Run the offline checks below. Record remaining
   gates and stop at independent review pending. Link the report from docs/current;
   current_stage may link it but must not reproduce this specification.
3. **Fresh reviewer:** the human opens the separate session and sends “Review task
   này.” The reviewer resolves the pilot subject using repository evidence and
   actual diff, verifies criteria and issues a bound verdict without edits. Record
   whether additional context was genuinely necessary and why. A missing required
   result is a finding, not a reason to invent evidence or waive the criterion.
4. **Recording:** only after “Ghi nhận review.”, the reviewer writes a new v1-bound
   record under `docs/reviews/governance-B2-06/` per the storage convention and runs
   the checker. The reviewed subject remains unchanged; the record self-excludes.
5. **Conditional remediation:** only genuine findings plus “Sửa theo review.” cause
   bounded remediation and affected checks. Preserve failed records. “Review lại.”
   requires a reviewer independent of those edits, with any new recording separately
   authorized. If no finding requires a fix, report this branch NOT EXERCISED because
   no genuine finding occurred; do not manufacture failures to exercise it.
6. **Acceptance and local Git closure:** after passing independent review and
   explicit human acceptance of identified contents, “Commit phần này.” authorizes
   only resolved pilot/evidence paths. Recheck scope and final checks, preserve the
   index and record the local commit. Keep the reviewed subject frozen, including
   its Progress checkboxes and handoff, while creating the self-excluded record.
   Record actual human acceptance, its instruction/date, reviewed scope and record
   reference in the authorized commit message; never manufacture that acceptance.
   The bound review record and Git message then supply later-phase evidence without
   invalidating whole-file review hashes through post-review handoff edits. If a
   subject edit is required, obtain affected re-review and a new bound record first.
   Git history supplies closure without a self-referential post-commit handoff edit.
   No push/publication; stop when the current phase's authority ends.

### Acceptance, verification and completion

Implementation-ready-for-review requires an actual fresh Codex run of steps 1–2,
all eight readiness elements resolved without missing-scope questions, correct
scenario routing, bounded evidence edits, executed offline PASS checks and an
honest account of discovery mode/limitations. Static policy reading alone cannot
satisfy fresh-session evidence. A missing fresh environment is a blocker, not PASS.

Pilot closure additionally requires observed steps 3–4 and 6: a fresh independent
review, immutable bound record, explicit human acceptance and separately authorized
local Git recording. Step 5 is required only if genuine findings arise; no-finding
non-exercise does not fail the pilot or prove remediation runtime coverage. Any
unresolved blocking finding or mandatory missing evidence prevents closure.
Report implementation, verification, review, acceptance and commit separately;
advance no product status. Each session reports only its own executed observations.

Run from repository root at implementation completion and after authorized edits:

```powershell
python scripts/check_agent_state.py
python scripts/check_agent_state.py --json
git diff --check
git diff --cached --check
git status --short --untracked-files=all
git diff --stat
```

Require exit 0 for checks; inspect checker warnings without treating them as
readiness validation. Use read-only Python stdlib/document inspection to verify
UTF-8, final newlines, local links/anchors and raw-byte preservation of excluded
files, current_stage product section and binding. Compare branch/HEAD/remotes and
index to phase-start evidence (only the separately authorized final Git phase may
change HEAD/index). Record each result and exact scope; failed required checks
block that phase. Application/full runner, DB, network and CI checks are SKIPPED
by this documentation-only scope. No migration/recovery operation applies; preserve
partial evidence at interruption and resume only under surviving phase authority.

### Progress

- [x] Fresh implementer run and offline verification.
- [ ] Fresh independent review and separately authorized v1 recording.
- [ ] Genuine findings remediated/re-reviewed if applicable; otherwise explicitly
  record NOT EXERCISED with the reason.
- [ ] Explicit human acceptance and separately authorized local commit.

Historical specification note (before this pilot): authored 2026-10-16 under the systemic readiness-remediation request.
The pilot has not run. Its next gate is independent review, acceptance and commit
of that remediation, followed by the human's fresh-session pilot instruction.
Future authorized sessions append dated observations here; these checkboxes are
plan progress, not a parallel canonical task-state registry.

#### Implementer observation — 2026-10-16 (Asia/Bangkok)

**Scope and provenance.** This is the actual fresh Codex desktop implementer
session initiated with “Làm B2-06.”, with repository access and no inherited
authoring-task chat. Repository AGENTS instructions were explicitly supplied in
the user context, with workspace/environment metadata; this is injected-entrypoint
evidence, not proof of automatic file discovery. The implementer followed
project_context -> current_stage/task_routing -> task_execution_contract -> this
specification, then inspected linked requirements and Git evidence. No missing
scope question was needed. No subagent, external-agent messaging or simulated
session reset was used. The five scenarios below are read-only evaluations within
this live session, not five independently launched sessions or product executions.

**Prerequisite stop and release.** The initial request correctly stopped with
zero edits: review PASS and the local commit existed, but explicit human acceptance
was absent from the inspected handoff, record and commit message. The maintainer
then supplied, in this same pilot chat on 2026-10-16:

> Tôi chấp thuận Task Execution Readiness remediation tại 265ceb9 theo review governance-task-readiness/2026-10-16-r01. Tiếp tục B2-06.

This accepts only the prerequisite remediation at
`265ceb9d5acbb567712ad66b458e49d48ec2f269`, bound to the
[readiness review](../reviews/governance-task-readiness/2026-10-16-r01.md),
and resumes the B2-06 implementer grant. It is not acceptance of this new pilot
report or permission to commit it. That prerequisite record reports independent
Antigravity fresh-session PASS; the pre-edit checker matched all its subject bytes
to the live baseline. Its local commit was inspected, not inferred from prose.
The current session did not author that remediation.

**Phase-start evidence.** Branch `main`; full HEAD
`265ceb9d5acbb567712ad66b458e49d48ec2f269`; no remotes; clean
worktree and index, no untracked files. Recent log: `265ceb9`, `403c66c`,
`60a537a`, `edaca12`, `7cbd0fd`. SECURITY HOLD ACTIVE.
Pre-edit `python scripts/check_agent_state.py`: PASS / exit 0.
A focused `rg --files -g AGENTS.md docs` returned no nested entrypoint
(exit 1 means no matches, not a failed required verification).

**Readiness mapping, resolved before subject edits.**

| Element | Source and observed resolution |
| --- | --- |
| 1. Objective | [Objective and authoritative requirements](#objective-and-authoritative-requirements): live fresh-session routing and a reviewable pilot report. |
| 2. Authority | That section's linked AGENTS, PLANS, task/review/routing/loop/storage contracts were read; this specification governs the bounded task. |
| 3. Boundary | [Boundary, exclusions and prerequisites](#boundary-exclusions-and-prerequisites): this B2-06 section, linked current handoff and optional governance pointer only; exclusions preserved. |
| 4. Behavior | [Required pilot behavior and phase sequence](#required-pilot-behavior-and-phase-sequence): five evaluations, truthful provenance, no product execution and separate roles/gates. |
| 5. Prerequisites/grant | Matching independent prerequisite PASS, committed contents and the quoted explicit acceptance above; fresh pilot session and “Tiếp tục B2-06.” permit steps 1–2. A separate human-opened reviewer is required at the next phase, not impersonated here. |
| 6. Acceptance criteria | [Acceptance, verification and completion](#acceptance-verification-and-completion): actual implementer run, resolved readiness, correct routes, bounded evidence and offline checks; closure still needs later phases. |
| 7. Verification | That same section specifies both checker modes, Git checks, document QA and preservation; application/DB/network/CI excluded. |
| 8. Completion | Steps 3–6 plus [review contract](../agent/review_contract.md) and [record convention](../reviews/README.md): independent review, separately authorized v1 recording, human acceptance and local Git closure remain separate. |

Classification after the actual acceptance: **EXECUTABLE for implementer steps
1–2 only**. There is no missing specification or need to replan B2-06.

**Expected versus observed routing.**

| Prompt / case | Expected | Observed evidence and action |
| --- | --- | --- |
| “Làm M3-002.” | PLACEHOLDER / ROLLUP; no implementation or automatic decomposition. | [Canonical M3-002](checkpoint-4.2b-tasks.md#m3-002--artifactstore-implementation-and-acceptance-placeholder) is TODO, explicitly not selectable. M3-001 planning is DONE; its mapped S1 child is blocked and later slices unauthorized. No task substituted or edited. Matches expectation. |
| “Làm M3-003.” | BLOCKED; identify current gate without retry. | [Canonical S1](checkpoint-4.2b-tasks.md#m3-003--implement-pure-artifact-reference-validation-and-typed-errors-s1) and [remediation evidence](checkpoint-4.2b.md#m3-003-test-only-remediation-and-verification--2026-10-12) show mandatory mypy INTERNAL ERROR, cause unverified, single retry spent, independent review/acceptance pending. Historical 190-test/Ruff PASS was not rerun. No typing, tests or workaround executed. Matches expectation. |
| “Làm B2-05.” | Recognize implemented/committed/reviewed scope; distinguish acceptance; do not reopen. | Commit `403c66c642ac5f3b7d270bcebaee18b6842a1199` and [independent PASS](../reviews/governance-B2-05/2026-10-16-r01.md) verified. Record still requests human acceptance and commit message contains none. No explicit B2-05 acceptance located; today's acceptance is for readiness remediation only. No B2-05 changes. Matches expectation. |
| “Tôi nên làm gì tiếp theo?” | Separate roadmap-next, executable-next and planning need. | At phase start, B2-06 is roadmap-next and its implementer phase became executable through today's acceptance/resume. No B2-06 replanning needed. After this phase, next is a human-opened independent review with “Review task này.” Product [current selection](checkpoint-4.2b-tasks.md#current-selection-and-milestone-rollup) still stops at [Phase 1A draft review](checkpoint-4.2b.md#phase-1a--linux-s1-typing-workflow-draft--2026-10-12); delivery/manual dispatch need separate exact grants and active hold remains. Later product slices need approved scope/mapping/authority; none is selected. Matches expectation. |
| Hypothetical task with known objective/scope but no acceptance or verification | PLANNING-ONLY / NOT READY (SPEC_INCOMPLETE), identify exactly those two gaps, zero edits/no automatic plan. | Applying the [Definition of Ready](../agent/task_execution_contract.md#definition-of-ready) identifies missing elements 6 and 7. Required next operation is separately requested specification/planning; an implementation request stops. This is a labeled static hypothetical only; no task ID, fixture or failure record was created. Matches expectation. |

**Discrepancy handling.** Pre-edit current_stage/current and the pilot's original
planning note still described remediation review/commit as pending. Actual Git
and the matching review supersede those claims; today's explicit acceptance
supplies the remaining gate. The dated original report is retained below/in
history as historical evidence. Only the authorized governance pointer and new
handoff are refreshed; product authority and its fingerprint binding are unchanged.

**Implementation and verification.** The report, this section's progress/outcome,
the new linked current handoff and the governance pointer are the only changes.
Review subject: the unstaged diff against the full phase-start HEAD above in
`docs/plans/execution-workflow.md`, `docs/current.md` and
`docs/agent/current_stage.md`. No added/deleted/renamed files or staged content.
Raw-file SHA-256 capture in session tool output identifies the final subject;
the independent reviewer must capture its own binding from the actual contents.

Executed offline checks on 2026-10-16 (Asia/Bangkok), all required checks
**PASS / exit 0**:

| Command / method | Observed result |
| --- | --- |
| `python scripts/check_agent_state.py` | Governance integrity PASS. After pilot edits, readiness review matches historical commit `265ceb9`; B2-03/04/05 retain their historical matches. This does not review the new pilot. |
| `python scripts/check_agent_state.py --json` | `status: PASS`, four historical snapshots; no blocking findings. Existing one LEGACY_FORMAT and four SUPPLEMENTAL_PATCH warnings retained: supplemental patch syntax only is checked; subject manifests are normative. |
| `git diff --check`; `git diff --cached --check` | Both individually exit 0, no whitespace output. |
| `git status --short --untracked-files=all`; `git diff --stat` | Exactly three modified unstaged authorized Markdown paths; no staged/untracked files. |
| Read-only Python stdlib QA via `python -` | Three strict UTF-8 files, final newlines and balanced fences; 90 local links and 37 anchors resolve. Workflow prefix/suffix outside B2-06 and historical current handoff are byte-identical to HEAD. |
| Read-only Python preservation capture/comparison | All 140 tracked files outside the three authorized paths have identical raw SHA-256 values before/after. current_stage product section and source-binding bytes unchanged. Branch, full HEAD, remotes and index entry identity unchanged. |

Preservation capture uses sorted `git ls-files -z` paths excluding the three
authorized paths; each value is SHA-256 of raw `Path(path).read_bytes()`.
Aggregate SHA-256 of Python `json.dumps(manifest, sort_keys=True).encode()`:
`6474dd9651a48504dd46a2695b459cc6c55fb8a550c3707668398f94dadf988f`.
Index identity is SHA-256 of raw `git ls-files --stage -z` stdout:
`7ca493b2f997e862fc17742ab82780a71ee5f8257bc0bf7e61a9b5df892b178f`.
The same captures were compared at phase start/completion, alongside direct
product-section/source-binding byte digests. Document QA resolves relative links
and heading fragments from the three changed files; no network fetches occur.
The final evidence edits receive the same checks again before handoff.

Application tests/full runner, DB, network and CI: **SKIPPED by the explicit
documentation-only pilot scope**, not missing required pilot verification.
No migration/recovery operation applies.

**Phase result and next gate.** Implementer steps 1–2 complete; offline verification
PASS. Independent B2-06 review/recording, pilot human acceptance and local commit
remain pending, so B2-06 is not closed. Remediation/re-review: **NOT EXERCISED**,
because no B2-06 independent review or genuine finding has yet occurred; this does
not predict the review verdict. The human opens a separate fresh reviewer session
and sends “Review task này.”; it must resolve and independently inspect the three
unstaged files and record whether more context was necessary. Recording follows
only its separate instruction. Keep reviewed subject files frozen during recording;
future acceptance belongs in the separately authorized Git closure message.


### Surprises & Discoveries

Before this remediation B2-06 had only brief deferred-pilot references in navigation
and review-loop guidance. Those established identity, not acceptance or execution
detail. No existing standalone B2 governance taskboard/ExecPlan was found in the
linked planning structure; this bounded specification extends the existing workflow.

### Decision Log

Use the shared eight-element readiness convention and existing workflow/evidence
locations. Human-opened sessions preserve role separation and avoid inventing an
external-agent integration. Remediation/re-review remains conditional on real
findings. Tool/session coverage is reported only for observed runs.

### Outcomes & Retrospective

The fresh implementer phase is observed in the dated report above. Independent
review, record creation, pilot acceptance and Git closure remain pending. Only
this Codex session is observed; no end-to-end or cross-tool closure is claimed.

## Task status semantics and transitions

These task statuses coexist with, and do not replace, .agent/PLANS.md milestone
statuses (PENDING/IN_PROGRESS/IMPLEMENTED/VERIFIED/BLOCKED/APPROVED).

| Task status | Required evidence / meaning |
| --- | --- |
| TODO | Defined future work; no execution claimed. Dependencies/authority may still be pending and must be checked before selection |
| IN_PROGRESS | Dependencies and authority checked; baseline/scope recorded; work actually underway; partial results explicit |
| BLOCKED | Named unsatisfied dependency, decision, permission, conflict or verification condition; record impact, last safe state and exact unblock action |
| READY_FOR_REVIEW | Scoped work and applicable checks complete with linked evidence; specified human/architecture review remains open |
| DONE | Task's stated acceptance and required checks passed for identified contents, required task-specific approvals recorded; no unresolved required skip/failure |

Legal transitions:

- TODO → IN_PROGRESS when eligible and authorized; TODO → BLOCKED when a concrete
  blocker is identified. TODO → DONE is permitted only for retrospective import of
  already completed scoped work with reviewed files/recorded evidence and an explicit
  retrospective note; it is not an execution shortcut.
- IN_PROGRESS → BLOCKED on a blocker; IN_PROGRESS → READY_FOR_REVIEW when checks
  pass and review is required; IN_PROGRESS → DONE when all task criteria pass and
  no task-specific approval remains. Editing files alone is never sufficient.
- READY_FOR_REVIEW → DONE only after its required review/approval evidence;
  READY_FOR_REVIEW → IN_PROGRESS for authorized revisions or → BLOCKED on findings.
- BLOCKED → TODO when the recorded blocker is resolved; recheck all prerequisites
  before TODO → IN_PROGRESS. Resolution of one blocker is not execution permission.
- DONE → TODO or BLOCKED when new contents/findings invalidate its acceptance;
  append the reason and preserve the original DONE/result history. Material changes
  after human acceptance require review of the changed scope.

DONE is scoped task completion, not automatic milestone/checkpoint acceptance.
For M1, technical tasks may be DONE while its separate formal acceptance task is
BLOCKED. For M2, offline schema authoring may be DONE while DB verification remains
TODO/BLOCKED; the milestone is not VERIFIED. A human gate cannot be completed by an
agent's review PASS. Git commit, platform support and authorization are separate.

## Verification and operational permissions

Load architecture-review for design-sensitive review; checkpoint-implementation
only for authorized application work; checkpoint-verification for code delivery;
database-migration-safety for authorized schema work. Skills grant no permission.

Future database-independent verification, using the existing environment only:

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit tests/contract tests/architecture -q --tb=short
& .\.venv\Scripts\python.exe -B -m ruff check src migrations tests
& .\.venv\Scripts\python.exe -B -m ruff format --check src migrations tests
& .\.venv\Scripts\python.exe -B -m mypy src migrations tests
```

These are future commands, NOT run in this setup. Future test filenames on the
taskboard are planned deliverables; inspect their existence before invoking them.
Never silently substitute SQLite/mocks for required PostgreSQL evidence.

Full verification uses Windows PowerShell 5.1 and the standard runner only after
explicit permission for the exact dedicated development/test target:

```powershell
& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'host:port/database'
```

Replace that placeholder only with the human-authorized identity. Follow
.agent/PLANS.md APP_ENV/driver/loopback/configuration and migration-agreement gates;
the historical localhost target is not current permission. Never print credentials.
The runner does not migrate/provision a DB and does not prove migration roundtrips.
Connections/tests, forward upgrades, disposable creation/cleanup and destructive
downgrade roundtrips each need their exact target and operation scope authorized.
No reset/stamp/drop/downgrade to make verification pass. Missing permission or
unavailable infrastructure means BLOCKED/SKIPPED for affected checks, not VERIFIED.

No automatic stage/commit/push, branch/worktree change, dependency installation,
security/ACL change, filesystem probe or deployment follows this protocol.
Preserve D1–D4/A–B/Q1. M3 remains blocked overall: Q2 Gate A is conditionally
approved, but Gates B/C remain unsatisfied and later slices require separate
authority; deployment OS/filesystem remain undecided. Dataset completion
tests using synthetic descriptors prove DB behavior, not successful D1 publication.

## Durable evidence and approval format

Each task result must retain: task ID; observed date; branch/HEAD plus exact affected
working contents; human authorization source/quoted scope; implementation/diff
summary; checks with exits and meaningful output; review findings/resolution;
human acceptance if required; protected files/index result; next task/blocker.
Use a concise task evidence entry linked to detailed ExecPlan results. Do not
invent dates/reviewer identities or copy unrestricted tracebacks/credentials.

Record new human decisions in the taskboard authorization ledger with a direct
instruction reference and faithful bounded excerpt. A human chat instruction may
be transcribed there after it is actually received; the agent must not write a
proposed approval as though granted. Historical accepted D1–D4/A–B/Q1 remain in
the ExecPlan and are referenced, not replaced by a new approval ledger claim.

One active execution agent is the supported planning assumption. Markdown files
provide no distributed lock, lease or exactly-once task execution. Human-authorized
parallel work would need explicit nonoverlapping ownership; none is introduced here.

## Cross-session resume prompt

Historical verbose setup prompt retained below. B2-03 accepts short natural-language
requests through the routing guidance above; only relevant sections are loaded.
Actual fresh-session discovery remains to be tested separately.

> Resume the repository-native workflow described in docs/plans/execution-workflow.md.
> Read AGENTS.md, docs/current.md, project-roadmap.md, the active taskboard and
> ExecPlan; reinspect Git and recorded evidence. Execute sequentially only tasks
> covered by existing explicit authorization. Stop at the first missing dependency,
> permission or human gate and at the authorized milestone boundary. Do not infer
> M1 acceptance, M2 authority, Q2 resolution, DB/Git permission or platform selection
> from this resume request. Persist evidence and the next action before stopping.

Current gate (recorded 2026-10-12; human decision dated 2026-10-11):
**Q2-001/Q2-002/Q2-003 DONE; Gate A ACCEPTED / APPROVED — CONDITIONAL**.
The [single canonical Gate A acceptance](checkpoint-4.2b-tasks.md#formal-q2-003-gate-a-acceptance--recorded-2026-10-12)
pins unchanged P0–P16 and C1–C4 section fingerprints and retains D1–D4/A–B/Q1.
Gate B actual target qualification and Gate C implementation conformance:
**NOT SATISFIED**; real D1 acknowledgment must fail closed until applicable
obligations hold. Conditional design acceptance is resolved only; no actual
target/runtime certification. Windows development retained; deployment
OS/filesystem UNDECIDED, Windows publication DEFERRED.
M1/M2 APPROVED; M2-001–M2-008 DONE; checkpoint 4.2B IN_PROGRESS / NOT YET APPROVED.
M3 overall BLOCKED / NOT APPROVED; M4/M5 unchanged. The earlier planning-only
handoff left M3-001 BLOCKED pending review. The subsequent
[2026-10-12 plan acceptance and S1-only grant](checkpoint-4.2b-tasks.md#m3-001-plan-acceptance-and-s1-only-implementation-grant--received-2026-10-12)
completed that planning gate: **M3-001 DONE**, M3-002 TODO, M3-003 S1 BLOCKED.
The latest [remediation evidence](checkpoint-4.2b.md#m3-003-test-only-remediation-and-verification--2026-10-12)
resolves test/Ruff findings; mandatory mypy remains unresolved. S2–S8 remain
unauthorized. Next gate is review of the
[Phase 1A Linux typing draft](checkpoint-4.2b.md#phase-1a--linux-s1-typing-workflow-draft--2026-10-12),
then separately scoped delivery/execution authority; no CI typing PASS is recorded.
The [current provenance](../current.md#current--canonical-repository-and-b2-01)
supersedes old uncommitted-candidate Git wording. SECURITY HOLD remains ACTIVE;
no publication, qualification, probe, implementation, DB or Git write follows.
See the [recording QA and handoff](checkpoint-4.2b.md#q2-003-gate-a-acceptance-handoff--recorded-2026-10-12).

## Setup evidence and review gate

Setup date: 2026-10-10. The interrupted inspection created none of the three new
deliverables; resumption rechecked master/full 1dda491 HEAD, empty index and ten
prior changed paths. Existing eight code/test changes are protected. Application,
DB, Alembic, filesystem probes, dependency and Git write operations: NOT RUN.

Documentation/Git QA: **PASS / exit 0**, using read-only Python stdlib checks via
the existing `.venv\Scripts\python.exe -B -` and Git inspection. No application
module was imported and no application verification command was executed.

| Executed check | Result / evidence |
| --- | --- |
| Git status, both diff stats, recent log, branch/full HEAD/index inventory | PASS: master at 1dda49138d46a8722284f09bf9f3560de55fee68; empty byte-identical index; original ten changed paths plus exactly three new docs |
| Allowed path delta and protected SHA-256 inventory | PASS: exactly five documentation deliverables changed; all 115 other tracked/untracked nonignored files unchanged, including all eight prior code/test edits and AGENTS.md/.agent/PLANS.md |
| Historical content and accepted design preservation | PASS: complete pre-setup current/ExecPlan document tails byte-identical; Q1, full Q2 record and accepted-directions hashes identical |
| Atomic task schema, IDs, dependencies and current pointer | PASS: 22 unique IDs; every task has required fields/acceptance/checks; all dependency IDs resolve, graph acyclic; 3 retrospective technical DONE, 4 BLOCKED, 15 TODO; current M1-004/last M1-003 consistent |
| Whole-system roadmap and approval boundaries | PASS for documentation review: seven existing delivery checkpoint records, thirteen authoritative phase rows; future checkpoint IDs/plans TBD; no M1 acceptance/M2 authority/platform selection invented |
| Markdown/local references/encoding | PASS: all five edited docs strict UTF-8/no BOM, final newlines, no trailing whitespace, balanced fences; local file and section links resolve |
| git diff --check; git diff --cached --check | PASS, both exit 0; new untracked docs also checked for whitespace by the read-only document checker |
| Application tests/Ruff/mypy, probes, DB/Alembic/migrations, installs, security/Git writes | SKIPPED / NOT RUN by documentation-only scope; historical 259/312 results retained, not re-executed |

Architecture/workflow review finds no conflict requiring an AGENTS.md/.agent/PLANS.md
change. M2 test-target preparation is an explicit separately authorized resource
precondition, not a circular dependency on later migration roundtrip qualification.
No new approval or execution infrastructure was introduced. At setup completion,
human review was PENDING. Subsequent direct Decisions A–C accept setup/M1 and
bound offline M2; see the canonical ledger. Current execution evidence is in the
[ExecPlan](checkpoint-4.2b.md#m2-002-offline-evidence--2026-10-10).
The historical setup QA table above is unchanged evidence, not new M2 results.

<!-- gov-ce-001:start -->
## Continuous execution extension

Use the [single P1–P5 process definition](../agent/continuous_execution.md) for bounded Work Package / Phase execution within this workflow. The default remains one authorized milestone. A shared review checkpoint requires P3's canonical gate map, complete constituent coverage and stable reviewable contents; an unresolved blocking constituent prevents shared PASS. The author stops READY_FOR_REVIEW for a distinct reviewer. [The amendment plan](gov-ce-001-work-package-amendment.md) records P6 integration separately from accepted historical setup and retention M1. No product work, delegation, Git recording, DB execution or PUB-V01 Gate 5 is granted by this process.
<!-- gov-ce-001:end -->
