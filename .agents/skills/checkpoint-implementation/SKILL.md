---
name: checkpoint-implementation
description: Implement or continue a lifecycle checkpoint or substantial feature using the repository ExecPlan and typed module boundaries; keep implementation separate from review and approval.
---

# Checkpoint implementation

Use this skill for checkpoint/feature execution, not a standalone review or
documentation-only setup that excludes application changes. All paths below are
relative to the repository root; resolve it before reading them.

1. Inspect Git state and `docs/current.md`; preserve user/staged changes and read
   the active `docs/plans/` ExecPlan. Create/update one under `.agent/PLANS.md`
   when the authorized work needs a plan.
2. Read relevant architecture, state/data/interface documents and Domain Contract,
   then inspect the real implementation. Identify public APIs, ownership, exact
   context pinning, authorization, state/evidence guards, and transaction owners.
3. Define bounded milestones and behavioral acceptance tests. Include relevant
   unit/contract/architecture/PostgreSQL coverage; do not mirror implementation
   mechanically or impose a fixed table count.
4. Implement only authorized scope, using public cross-module services and typed
   contracts. Run affected tests and record actual results as milestones finish.
   If persistence changes, apply `database-migration-safety` as well.
5. Stop the affected milestone on an architectural conflict; record the minimal
   proposed decision and seek clarification when needed. A plan/skill never
   authorizes an excluded entity, state, distributed system, or destructive action.
6. Update Progress, Surprises & Discoveries, Decision Log, and Outcomes &
   Retrospective, plus `docs/current.md`, from evidence. Hand implemented work to
   `checkpoint-verification` and architecture review where relevant.

Report implementation, verification, approval, and commit separately. Never mark
APPROVED or commit/push automatically. Resume only work authorized in the current
task; pending plan milestones are not blanket permission to execute them.
