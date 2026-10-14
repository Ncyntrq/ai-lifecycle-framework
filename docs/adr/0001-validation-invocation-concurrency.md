# ADR 0001: P0 validation invocation concurrency

Status: Accepted decision supplied by the user for Checkpoint 4.2A.
Recorded: 2026-10-08. The original decision date/reviewer identity is not recorded.
This records the concurrency choice, not approval of the staged implementation.

## Context

Validation must execute outside ordinary PostgreSQL transactions while guarding
state changes and persisting at most one official ValidationResult per Workflow.
P0 has neither a ValidationRun entity nor a VALIDATING Workflow state. A UNIQUE
constraint alone cannot prevent duplicate concurrent plugin invocations or provide
exactly-once invocation after a crash. Keeping a row lock during validation would
contradict the short-transaction rule.

Implementation Plan sections 11 and 21 require short transactions and specify
one process executing stages sequentially. Module Interface Design sections 85,
88, 93, and 94 require guarded, atomic official evidence/state persistence. Its
section 119 allows later scheduling choices but does not mandate distributed
workers for P0. The existing modular-monolith ADR is compatible with this scope.

## Decision

For P0, use a shared, bounded process-local invocation guard for the same Workflow
across coordinator instances. Preflight and completion use separate short database
transactions; no transaction/row lock spans `ValidationCapability.validate()`.
Completion locks/rechecks the Workflow and atomically persists evidence and any
VALIDATION_FAILED transition. The database UNIQUE(workflow_id) enforces at most
one official ValidationResult across processes.

The current staged implementation bounds active guard entries at 128 and releases
claims in finally. That bound is a local implementation choice, not a benchmark
or an accepted service throughput requirement. No ValidationRun, persistent claim,
advisory-lock protocol, distributed worker, or extra Workflow state is introduced.

## Alternatives considered

- Hold a PostgreSQL row lock/transaction through computation: violates the accepted
  transaction boundary and ties up persistence resources during plugin work.
- Use only UNIQUE(workflow_id): protects official evidence, but leaves overlapping
  invocation unguarded even within one process.
- Add a persistent execution claim/new entity or state: would change the accepted
  checkpoint model and needs a separate architecture decision.
- Add advisory locks or distributed workers/leases: introduces a broader execution
  protocol and operational assumptions not required for this P0 checkpoint.

These are design alternatives assessed here, not claims about prototypes or
measured performance.

## Consequences and limitations

Within the supported single executor process, overlapping calls for the same
Workflow are rejected. Database locks/rechecks and uniqueness preserve one official
result even if separate processes compute concurrently. Independent process guards
cannot serialize those computations. Exactly-once invocation across processes or
crashes is not guaranteed; a crash/persistence failure between computation and
completion can leave no evidence and permit re-execution. An ambiguous commit
requires a durable query before deciding on another invocation.

This decision does not authorize arbitrary business retries, reopening terminal
Workflows, revoking an already-started invocation, or self-approving the checkpoint.

## Revisit conditions

Revisit before adding multiple lifecycle executor processes, workers/queues,
cross-process invocation exclusion, crash-resilient claims, or non-idempotent plugin
effects requiring stronger invocation guarantees. Define claim ownership, expiry/
recovery, commit ambiguity, and plugin idempotency in an explicitly accepted design
before expanding the execution model.

## Sources

- [Implementation Plan](../implementation-plan.md), sections 11, 12, 13, 21, and 30.
- [Module Interface Design](../module-interface-design.md), sections 70, 85, 88,
  93, 94, and 119.
- [Workflow State Model](../workflow-state-model.md).
- [Lifecycle Data Model](../lifecycle-data-model.md).
- [Existing modular-monolith ADR](../decisions/ADR-001-modular-monolith.md).
- [4.2A implementation evidence](../checkpoint-4.2a.md) and
  [active ExecPlan](../plans/checkpoint-4.2a.md).

The new `docs/adr/0001` sequence is local to this ADR directory; it does not replace
or renumber the earlier `docs/decisions/ADR-001` record.
