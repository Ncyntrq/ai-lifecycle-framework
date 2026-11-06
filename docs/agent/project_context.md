# Project context and navigation

Stable navigation only; this file owns neither task state nor the roadmap.
Canonical workspace: `E:\source\repos\ai-lifecycle-framework`.

The project is a domain-extensible AI lifecycle management framework for Computer
Vision: reusable lifecycle orchestration, evaluation, human oversight and
provenance, with domain-specific behavior supplied by plugins. P0 is a modular
monolith. Core lives in `src/ai_lifecycle/`, plugins in `src/ai_lifecycle_plugins/`.
Modules communicate through public services and typed contracts, not another
module's persistence. Workflow owns lifecycle transitions; Dataset owns versions;
Plugin Management owns registration/resolution; Evaluation owns QualityGatePolicy.

The [implementation plan](../implementation-plan.md) specifies Python 3.12,
FastAPI, Pydantic v2, SQLAlchemy 2, PostgreSQL, Alembic, uv, pytest, Ruff and mypy.
Read task-relevant [architecture](../architecture.md),
[interfaces](../module-interface-design.md), [Domain Contract](../domain-contract.md),
[state model](../workflow-state-model.md) and [data model](../lifecycle-data-model.md)
for design constraints; planned capabilities are not evidence of implementation.

## Authority and routing

[AGENTS.md](../../AGENTS.md) contains repository policy and serves as the entrypoint
where supported/discovered;
[.agent/PLANS.md](../../.agent/PLANS.md) governs ExecPlans, evidence and operational
safety. These policies and explicit human scope apply throughout. Within them:

1. [4.2B taskboard](../plans/checkpoint-4.2b-tasks.md): canonical individual task
   states, dependencies, authorization ledger and current selection for 4.2B.
2. [4.2B ExecPlan](../plans/checkpoint-4.2b.md): checkpoint execution detail,
   acceptance criteria and evidence. Other checkpoint plans live in `docs/plans/`.
3. Accepted ADRs: architectural decisions within their scope, in `docs/adr/` and
   the preserved `docs/decisions/` directory. Start with the
   [modular-monolith decision](../decisions/ADR-001-modular-monolith.md) or
   [validation concurrency decision](../adr/0001-validation-invocation-concurrency.md)
   only when relevant. Task status never overrides an accepted architectural rule.
4. [Implementation plan](../implementation-plan.md): overall roadmap;
   [project roadmap](../plans/project-roadmap.md): derived coverage/dependency index.
   Neither overrides specific task state or accepted decisions.
5. [docs/current.md](../current.md): current/historical narrative and handoff.
6. This file: stable navigation, subordinate to the sources above.
7. [current_stage.md](current_stage.md): small DERIVED, NON-AUTHORITATIVE pointer.

Narrower, more-specific accepted authority wins over broad summaries within its
scope. Verify Git contents and recorded check evidence; preserve and report
conflicts instead of inventing missing state or approval. Historical acceptance
and provenance must remain intact; a new edit or clean snapshot is not a fresh
test result or milestone acceptance.

## Small-context startup and execution boundaries

Follow AGENTS.md's Git/current preflight. From the current handoff, read this file
and current_stage.md; use [task routing](task_routing.md) to resolve the operation
and target, then confirm the selected task in the canonical taskboard. Routing
selects sources/process only; it creates neither authority nor task state.
Load only its relevant plan sections, ADRs, source/tests and local
[skills](../../.agents/skills/). The [execution workflow](../plans/execution-workflow.md)
defines selection, transitions and review/approval gates. Skills guide scoped
work; they grant no authority. Implementation, verification, independent review,
human acceptance and commit are distinct.

Apply the [task execution contract](task_execution_contract.md) for resolution,
authorization and completion, the [independent review contract](review_contract.md)
for review/remediation, and the [review storage convention](../reviews/README.md)
for authorized evidence records. These define how to work; they do not override
canonical task state or the authority hierarchy above.

Task identity does not establish execution readiness. Apply the contract's
[Definition of Ready](task_execution_contract.md#definition-of-ready) to product
and governance work before edits. “Làm X” on an unready task means zero subject
edits, a precise gap report and stop; planning requires separate intent.
Next-work navigation distinguishes roadmap-next, executable-next and specification
work required before implementation. The derived current stage stores pointers,
never full task specifications. The existing planning layer holds the
[B2-06 pilot specification](../plans/execution-workflow.md#b2-06--fresh-session-agent-workflow-pilot);
it is separate from canonical product task state and does not grant execution.

The [operational review loop](review_loop.md) connects these contracts to repository
handoff, separate review recording, bounded remediation and independent re-review.
It is process guidance only; Git recording and publication remain separate.

The offline [governance validator](../../scripts/check_agent_state.py) checks source
drift, review bindings and explicit invariants before substantive work; it grants
no authorization and never refreshes state automatically.

The [verification runner](../../scripts/verify.ps1) is the local code verification
entrypoint; [.agent/PLANS.md](../../.agent/PLANS.md#standard-verification-runner)
defines invocation and exact database permission/guard requirements. Run only
checks appropriate to authorized work. Documentation-only work uses offline
document/Git checks. Existing [CI](../../.github/workflows/ci.yml) is a draft;
file presence is not execution evidence or dispatch permission.

**SECURITY HOLD ACTIVE: no publication is authorized.** Preserve the index and
unrelated work. Do not stage, commit, push, change branches/worktrees, provision or
alter databases, or change credentials/security settings without the necessary
explicit scope. Historical original-hold and H2 recovery repositories are outside
this workspace's authorized scope. Historical payload hashes describe accepted
snapshots; authorized documentation edits need not retain those payload hashes.

Future interaction invariant: accept natural-language Vietnamese or English;
Vietnamese does not require a special command syntax. “Làm M3-002.” routes to that
task's actual prerequisites and authority; “Tiếp tục phần đang làm dở.” routes
through current_stage.md to canonical selection and partial-work evidence.
Ambiguity or a missing gate must be resolved, not guessed. B2-01 supplies navigation;
B2-02 defines execution/review contracts and review storage conventions. B2-04's
deterministic validation is operational; B2-05 documents the review loop. Automated
external-agent handoff and state regeneration are not implemented; full fresh-session
end-to-end behavior remains the separate B2-06 pilot.

<!-- gov-ce-001:start -->
## Continuous execution navigation

[Continuous Execution Governance](continuous_execution.md) is the single process definition for package admission, bounded continuation/failure handling, valid shared review and durable resume (P1–P5). [GOV-CE-001](../plans/continuous-execution-governance.md) preserves accepted setup evidence; the [accepted amendment and P6 integration plan](../plans/gov-ce-001-work-package-amendment.md) owns only this integration package and actual grant/state. Neither changes product/publication boards or retention M1 acceptance. Default remains one authorized milestone unless broader transitions are granted; all mandatory gates hold. Codex/Antigravity share startup/resume contracts; automatic discovery and cross-tool runtime handoff remain unproven without a separately authorized pilot.
<!-- gov-ce-001:end -->
