# WP-4.2B-02 — ArtifactStore S2 offline eligibility and sequencing

```yaml
work_package_id: "WP-4.2B-02"
title: "ArtifactStore S2 offline eligibility and sequencing"
work_stream: "product-4.2b"
author_role: "Codex planning author, 2026-11-07"
reviewer_role: "Antigravity independent session, implementation review wp-4.2b-02-impl-2026-11-08-r02"
baseline_revision: "ed130e05f63c0e278f1f022c5aa1ae82c274adda"
target_files:
  - "src/ai_lifecycle/infrastructure/_artifact_store_offline.py"
  - "tests/unit/test_artifact_store_platform.py"
  - "tests/unit/test_artifact_store_protocol.py"
  - "docs/work-packages/product-4.2b/WP-4.2B-02.md"
  - "docs/work-packages/README.md"
  - "docs/plans/checkpoint-4.2b-tasks.md"
  - "docs/plans/checkpoint-4.2b.md"
  - "docs/plans/checkpoint-4.2b-s2.md"
  - "docs/current.md"
  - "docs/agent/current_stage.md"
excluded_files:
  - "src/ai_lifecycle/infrastructure/artifact_store.py"
  - "tests/unit/test_artifact_store_references.py"
  - "tests/architecture/test_import_boundaries.py"
  - "tests/integration/"
  - "migrations/"
  - "scripts/"
  - "pyproject.toml"
  - "uv.lock"
  - ".github/"
  - "docs/reviews/"
  - "docs/review-snapshots/"
  - "docs/verification-evidence/"
prerequisites:
  - "M3-001, M3-003 S1, M1-004 and Q2-003 DONE"
  - "Independent review of the S2 plan and human adoption of scope, private evidence contract and M3-004 mapping"
  - "P1 admission against the accepted plan and surviving conditional implementation grant"
dor_status: "SATISFIED"
lifecycle_state: "ACCEPTED"
```

## Human acceptance and execution closure

**Accepted and closed for Category W/offline.** The
[maintainer decision](../../plans/checkpoint-4.2b-tasks.md#wp-42b-02-s2-human-acceptance--received-2026-11-08)
closes M3-004 and this package for the exact archived subject of implementation
review r02, including all four notes. The
[S2 ExecPlan](../../plans/checkpoint-4.2b-s2.md#wp-42b-02-s2-human-acceptance--2026-11-08) records the acceptance
scope and postflight. Git recording remains separately gated. SECURITY HOLD ACTIVE.

## Human adoption

The [maintainer adopted the reviewed plan and mapping](../../plans/checkpoint-4.2b-tasks.md#wp-42b-02-human-adoption--received-2026-11-07).
The accepted specification below is preserved as planning history. Active
admission and verification are tracked in the [S2 ExecPlan](../../plans/checkpoint-4.2b-s2.md#human-adoption-and-execution-status).

## Baseline and canonical mapping

Category **W / offline**. This specification resolves the eight readiness
elements for a reviewable plan. Code admission is blocked on the plan gates in
the [ExecPlan](../../plans/checkpoint-4.2b-s2.md#gate-map-and-continuation).
The [taskboard proposal](../../plans/checkpoint-4.2b-tasks.md#wp-42b-02--s2-planning-and-conditional-implementation-grant--received-2026-11-07)
maps this package to one prospective atomic task, `4.2B / M3-004`. Its sole
implementation predecessor is `M3-003` (S1). `M3-002` is the existing rollup.
No atomic task is selected while mapping adoption is pending.

## 1. Objective / expected outcome

Demonstrate that a private pre-operation eligibility check rejects unsupported,
incomplete, stale or contradictory evidence and that the private seam runs
in-memory test operations only in the required order. Leave official artifact
completion without any S2 entry point.

## 2. Authoritative requirements

- [Accepted M3-001 decomposition](../../plans/checkpoint-4.2b.md#m3-001--artifactstore-implementation-plan-planning-only), especially D, F–J and L, and the [C2 obligations](../../plans/checkpoint-4.2b.md#c-c2--operational-qualification-requirements).
- [S1 closure](../../plans/checkpoint-4.2b-tasks.md#m3-003-s1-human-acceptance--received-2026-11-07) and [Gate A conditions](../../plans/checkpoint-4.2b-tasks.md#formal-q2-003-gate-a-acceptance--recorded-2026-10-12).
- [Architecture ownership](../../architecture.md#23-explicit-module-boundaries), [completion transaction boundary](../../module-interface-design.md#86-preprocessing-completion-boundary), [Domain Contract](../../domain-contract.md#12-preprocessing-capability), [state model](../../workflow-state-model.md#35-preprocessing-success), and [lifecycle data model](../../lifecycle-data-model.md#20-prepareddataartifact-integrity).

## 3. Change boundary and exclusions

The YAML lists the proposed maximum paths. This turn may author the planning
documents. Implementation paths become editable only after admission. The
existing S1 and architecture files are read/execute only. The new private sibling
keeps S1's reviewed lexical module and exact AST/import checks intact.

S3–S8, Linux native code/imports, actual platform/qualification probes, root
or artifact I/O, DB/Alembic, public DTOs/APIs, new dependencies/configuration,
and changes to Dataset, Workflow, plugin, migration or runner code are excluded.
No Git staging/commit/push, branch/worktree changes, CI or publication.
Product M3 remains NOT APPROVED. **SECURITY HOLD ACTIVE.**

## 4. Behavioral invariants / required cases

Use only caller-supplied synthetic inputs and private callables. Reject any
unmet mandatory predicate before the first operation or loader. Use a private
sanitized unsupported-platform failure for inadmissible input. Stop the attempt
at the first operation fault or interruption, including a lost-result fixture.
Return `None` on successful synthetic execution. Preserve S1 Q1, all lifecycle
states and transaction ownership. See the [proposed contract](../../plans/checkpoint-4.2b-s2.md#proposed-private-contract).

## 5. Preconditions, dependencies and authority

S1 is accepted; Q2 Gate A is conditional. Gates B/C continue to protect real
publication. Category W P0 fixtures require no live target. The 2026-11-07 human
instruction authorizes planning now and code/test execution conditionally after
mandatory gates. The proposed transport/freshness model and atomic mapping
require review/adoption before code. The [gate map](../../plans/checkpoint-4.2b-s2.md#gate-map-and-continuation)
sets ordering, resource bounds and mandatory stops.

## 6. Acceptance criteria

1. Each required synthetic evidence omission, stale observation, wrong OS/FS,
   mismatched identity or contradiction gives typed rejection and zero calls.
2. An internally consistent synthetic input executes the prescribed transcript
   in order. Fault injection at each callable stops subsequent calls without
   retry, fallback, translation to business rejection or success evidence.
3. No S2 import or check loads a native adapter, Settings, Dataset, Workflow,
   SQLAlchemy or plugin code, accesses the artifact root, or exposes a descriptor,
   qualification token, digest, or official completion path.
4. Scoped offline verification passes on the identified implementation with S1,
   protected contracts and frozen planning/review evidence preserved.
5. One implementation subject reaches `READY_FOR_REVIEW` for Antigravity.
   Final human acceptance and any Git recording require their own gates.

## 7. Verification route

See [verification](../../plans/checkpoint-4.2b-s2.md#verification) for exact
offline commands, fixture effects, candidate limits and pass/stop rules. This
turn verifies only the planning documents. S1 review results are historical
evidence and do not verify the S2 plan or implementation.

## 8. Review and completion

The planning subject is this spec, the S2 ExecPlan, the proposed taskboard
mapping and their navigation updates. After independent plan review, the human
adopts the exact plan and mapping. Once admitted and verified, stop at one
consolidated implementation review for M3-004 and WP-4.2B-02, with requirement,
path and check coverage. Review is read-only. Under separate recording authority,
use a new v2 pair under `docs/reviews/WP-4.2B-02/` and
`docs/review-snapshots/WP-4.2B-02/` for each subject. Human acceptance follows
implementation review. It grants neither S3 nor M3 approval.
