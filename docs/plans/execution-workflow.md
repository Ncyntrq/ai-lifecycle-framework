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
-> relevant skill/context -> the implementation/verification/review gates below.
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
6. Select the earliest unfinished task in the **explicitly authorized milestone
   scope**, in taskboard order, whose dependencies and approval gates are satisfied.
   Tasks with pending dependencies, planning placeholders or absent permission are
   not executable. Do not skip a blocked task to expand scope. Independent Q2 design
   requires its own explicit authorization and recorded choice of work stream.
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
   absent DB/destructive-operation authority or the authorized milestone boundary.
   Do not automatically start another milestone. A task list is not blanket consent.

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
only a new bound v1 record and checker validation. “Sửa theo review.” requests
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
