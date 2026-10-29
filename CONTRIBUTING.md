# Contributing

This private development repository accepts work only within the maintainer's
explicit task scope. No public distribution/reuse permission or public license
is granted under [PUB-D01](docs/plans/publication-remediation-tasks.md#pub-d01-human-decision--2026-10-29).

## Before making changes

Read [AGENTS.md](AGENTS.md), [project context](docs/agent/project_context.md),
the [task routing](docs/agent/task_routing.md) and the canonical task specification.
Inspect Git status, staged/unstaged diffs and recent commits; preserve unrelated
work and the index. Run `python -B scripts/check_agent_state.py` for substantive
work. A PASS checks governance integrity and grants no execution authority.
Resolve all eight readiness elements in the
[task execution contract](docs/agent/task_execution_contract.md).

Use Python 3.12 and the locked uv setup in [README.md](README.md). Keep local
credentials private, use non-default credentials and preserve loopback bindings.
Do not reset a database, change credentials or start services to make a check pass.

## Implementation and verification

Use public typed services across module boundaries. Preserve Core/Plugin
separation, exact version pinning, state guards, provenance and historical
records. Follow the relevant architecture documents linked from AGENTS.md.
Use an ExecPlan when required by [.agent/PLANS.md](.agent/PLANS.md).

Run affected checks within the task's grant. Documentation-only work uses offline
UTF-8, whitespace, link, Git and governance checks. Code readiness uses the
repository verification skill and Windows PowerShell 5.1 runner:

```powershell
& .\scripts\verify.ps1
```

The runner includes typing and database-dependent checks. Run it only when all
applicable task/retry and exact database-target/operation permissions hold.
Inspect fixtures first; destructive migration checks need separate disposable-
target authorization. Report actual PASS/FAIL/SKIPPED results and limitations.
Historical results, database connectivity and checker PASS are not permission.

## Review and completion

Update the active plan and current handoff with scope, executed checks, blockers
and next action. Stop at READY_FOR_REVIEW when required. A fresh independent
reviewer must review the actual changes under the
[review contract](docs/agent/review_contract.md); authors cannot self-review.
Review recording, remediation, re-review, human acceptance and completion follow
the [review loop](docs/agent/review_loop.md) as distinct authorized operations.

Staging and commit require separate explicit human approval and exact paths.
Do not create branches/worktrees, publish, push or dispatch CI without their
applicable authority. SECURITY HOLD ACTIVE; no publication is authorized.
