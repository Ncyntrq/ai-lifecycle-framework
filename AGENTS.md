# Repository instructions

## Repository orientation

`ai-lifecycle-framework` is a Python 3.12 modular monolith using FastAPI,
SQLAlchemy 2, PostgreSQL, Alembic, Pydantic v2, uv, pytest, Ruff, and mypy.
[Implementation plan](docs/implementation-plan.md) owns the roadmap. Read the
relevant [architecture](docs/architecture.md), [module interfaces](docs/module-interface-design.md),
[Domain Contract](docs/domain-contract.md), [Workflow state model](docs/workflow-state-model.md),
and [lifecycle data model](docs/lifecycle-data-model.md) for design authority.

Core is under `src/ai_lifecycle/`; plugins are under `src/ai_lifecycle_plugins/`.
Workflow owns Workflow/ValidationResult and lifecycle transitions; Dataset owns
datasets/versions; Plugin Management owns registration/resolution; Evaluation
owns QualityGatePolicy. Other modules contain deferred lifecycle work. Use public
services and typed contracts across modules, never another module's persistence.

## Session startup

This file is the repository entrypoint where supported/discovered by the agent;
automatic discovery by a particular tool is not assumed. Accept natural-language
Vietnamese or English without special command syntax.

Fresh-session bootstrap for substantive work:

1. Inspect `git status --short`, both cached and uncached diff stats, and recent log;
   identify staged/uncommitted user work and files that must remain untouched.
2. Start with [project context](docs/agent/project_context.md),
   [current stage](docs/agent/current_stage.md) and [task routing](docs/agent/task_routing.md).
   For substantive implementation/resume/review, run
   `python scripts/check_agent_state.py` before relying on derived state. A failure
   blocks that reliance: inspect canonical evidence, report the cause and refresh
   only with authority. Checker PASS grants no task or operation permission.
   Resolve the requested operation/target from canonical sources, then apply the
   [task execution contract](docs/agent/task_execution_contract.md) and its
   [Definition of Ready](docs/agent/task_execution_contract.md#definition-of-ready).
   An identified task is not necessarily executable. “Làm X” / “Implement X”
   permits implementation only when ready and authorized; otherwise make zero
   subject edits, name the precise gaps and stop. Do not invent requirements or
   switch to PLAN / DECOMPOSE without separate planning intent.
3. Read the current entry/relevant links in [docs/current.md](docs/current.md), the
   resolved canonical task and only its relevant ExecPlan/ADR/skill/source material.
   Inspect affected code/tests before code edits, or affected documents for doc work.
4. For review, apply the [review contract](docs/agent/review_contract.md); remain
   read-only unless separately authorized. current_stage is a derived pointer and
   review records are evidence; neither owns canonical task state.

Route “Review task này.”, “Ghi nhận review.”, “Sửa theo review.”, “Review lại.” and
“Commit phần này.” (or English equivalents) through task_routing.md and the
[operational review loop](docs/agent/review_loop.md). Review, record creation,
remediation, independent re-review and Git recording are distinct operations.

Do not ask for context the repository already contains or scan the whole repository
before resolving the task. Proceed with clearly authorized bounded work; stop at
the task contract's gates. Git commit, remote publication, destructive and
security-sensitive operations retain separate permissions. **SECURITY HOLD remains
ACTIVE; no publication is authorized.** The routing docs are tool-neutral;
fresh-session discovery/runtime behavior requires separate verification.

For trivial tasks, read only the relevant instructions/context. Git and executed
checks take precedence over stale status prose; report discrepancies explicitly.
Trivial read-only questions do not require the governance checker.

## Planning policy

Follow [.agent/PLANS.md](.agent/PLANS.md). Use an ExecPlan in `docs/plans/` for new
lifecycle checkpoints, schema/migration changes, state-transition changes,
cross-module refactoring, significant public-interface changes, and multi-step
architectural work. Small targeted fixes may use a shorter plan or update the
existing ExecPlan. An implementation is not automatically a completed checkpoint.
Readiness may be resolved through linked authoritative sources; scope may be a
module/subsystem or semantic boundary, not necessarily an exhaustive file list.
For next-work advice, distinguish roadmap-next, executable-next and planning
needed before implementation. An unready roadmap item is not an executable task.

## Architecture invariants

Preserve Core/Plugin separation, explicit ownership, exact version pinning,
state-machine guards, evidence prerequisites, provenance, and historical evidence.
Keep negative business outcomes distinct from technical failures. Commit related
evidence and transitions atomically. Never hold an ordinary database transaction
or row lock across long-running plugin capability invocation. Keep domain rules
and concrete domain branching out of Core. Use the authoritative documents above
and accepted ADRs rather than inventing alternative architecture.

## Verification policy

Use the verification skill when code is ready for testing/review/delivery and run
[scripts/verify.ps1](scripts/verify.ps1) with `& .\scripts\verify.ps1` in Windows
PowerShell 5.1; PowerShell 7 is not required. Database checks additionally require
explicit permission for the exact development/test target as described in
`.agent/PLANS.md`; connectivity alone is not permission to run tests. Run affected
tests while implementing; execute checks rather than merely listing them. Report
PASS/FAIL/SKIPPED with actual output and limitations. Never infer success from a
prior run, and never equate green tests with architecture approval. If PostgreSQL
is unavailable, report the blocked checks; do not reset or migrate it to make the
verification script pass. Invocation and exit-code details are in `.agent/PLANS.md`.

## Approval and Git policy

Do not commit or push without explicit human approval; do not self-approve work.
Do not silently decide significant architectural changes: record the conflict and
seek a decision when required. Preserve unrelated work and the index; do not
reset, stash, discard, or unstage user changes. Stage only specifically authorized
paths, never unrelated files or blanket `git add .`/`git add -A`. Do not switch
branches or create worktrees without user authorization. Destructive database
operations require explicit approval for the exact target and scope. Skill
activation grants no additional authority.

## State handoff policy

At milestones or interruptions, update the active ExecPlan and `docs/current.md`
with implemented work, executed verification, blockers, accepted decisions, and
the next action. Preserve the distinction between implementation, verification,
human approval, and commit. Keep evidence concise and resumable without chat
history. Avoid recording credentials or unrestricted tracebacks in status files.

## Skill selection

Load only the skills relevant to the task:

- Implementing/continuing a checkpoint or substantial feature: use
  [checkpoint-implementation](.agents/skills/checkpoint-implementation/SKILL.md).
- Testing/review/delivery readiness: use
  [checkpoint-verification](.agents/skills/checkpoint-verification/SKILL.md).
- Schema, Alembic, constraints, or lifecycle data preservation changes: also use
  [database-migration-safety](.agents/skills/database-migration-safety/SKILL.md).
- Architecture-sensitive review of modules, states, contracts, transactions,
  concurrency, or authorization: use
  [architecture-review](.agents/skills/architecture-review/SKILL.md).

<!-- gov-ce-001:start -->
## Continuous execution governance

For an explicitly authorized Work Package / Phase, apply [Continuous Execution Governance](docs/agent/continuous_execution.md): admit the package and gate map, preserve per-child readiness and canonical order, handle ordinary in-scope failures/dependencies, and continue eligible work to the permitted shared review boundary. Default remains one authorized milestone without broader transition authority; mandatory review/human gates and explicit stops remain binding. Keep Impact & Conflict Analysis and Durable Handoff in existing canonical task/ExecPlan evidence. Short prompts and switching Codex/Antigravity add no authority. [GOV-CE-001 setup](docs/plans/continuous-execution-governance.md) and its [P1–P6 amendment integration](docs/plans/gov-ce-001-work-package-amendment.md) retain separate historical acceptance and current review scope. No Git recording, Gate 5 or publication; SECURITY HOLD ACTIVE.
<!-- gov-ce-001:end -->
