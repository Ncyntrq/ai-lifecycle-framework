---
name: architecture-review
description: Review architecture-sensitive module changes, Workflow state logic, plugin contracts, transaction/concurrency boundaries, authorization, and provenance against the accepted repository design.
---

# Architecture review

Review rather than remediate unless the user authorizes both. Resolve paths from
the repository root. Read `docs/current.md`, the active ExecPlan, relevant accepted
ADRs, and architecture/requirements/contract/state/data/interface documents.
Inspect the actual staged/working-tree code and tests before forming findings.

Evaluate:

- Requirements-to-implementation alignment and excluded scope.
- Module/entity ownership and public cross-module interfaces.
- Core/Domain Contract separation; no concrete plugin/domain branching in Core.
- Exact source/evaluation/plugin/configuration pinning and fresh eligibility checks.
- State guards, terminal rules, and successfully persisted evidence prerequisites.
- Negative business outcomes versus technical failures and persistence exceptions.
- Explicit transaction ownership, atomic completion, no transaction/row lock over
  plugin execution, and honest concurrency/crash guarantees.
- Security/authorization and safe failure details; unauthorized requests cannot
  irreversibly fail another actor's Workflow.
- Persistence constraints, provenance, and immutable historical meaning.
- Behavioral tests, failure/concurrency coverage, and compatibility with future
  checkpoints; avoid brittle assumptions that later module tables cannot exist.

Classify real findings as BLOCKER (prevents safe acceptance), MAJOR (material
 design/behavior gap), MINOR (limited defect), or OBSERVATION (nonblocking context).
Each finding must cite real code/evidence, explain impact and the required action,
and distinguish confirmed defects from open questions. Do not invent findings to
fill a template. A review without findings may conclude PASS.

Update the active ExecPlan with review scope, findings, remediation/reverification
needed, and human approval still pending. An agent review PASS is a review result,
not APPROVED checkpoint status. Do not silently accept major new architecture,
modify implementation during review-only work, or stage/commit automatically.
