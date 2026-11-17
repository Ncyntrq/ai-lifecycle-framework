# WP-4.2B-03 — ArtifactStore S3 private Linux primitives

```yaml
work_package_id: "WP-4.2B-03"
title: "ArtifactStore S3 private Linux primitives"
work_stream: "product-4.2b"
author_role: "Codex planning author, 2026-11-08"
reviewer_role: "PENDING: independent native ABI/security reviewer distinct from author and future implementer"
baseline_revision: "ed130e05f63c0e278f1f022c5aa1ae82c274adda"
target_files:
  - "docs/work-packages/product-4.2b/WP-4.2B-03.md"
  - "docs/plans/checkpoint-4.2b-s3.md"
  - "docs/plans/checkpoint-4.2b-tasks.md"
  - "docs/work-packages/README.md"
  - "docs/current.md"
  - "docs/agent/current_stage.md"
excluded_files:
  - "src/"
  - "tests/"
  - "migrations/"
  - "scripts/"
  - "pyproject.toml"
  - "uv.lock"
  - ".github/"
  - "docs/plans/checkpoint-4.2b.md"
  - "docs/plans/checkpoint-4.2b-s2.md"
  - "docs/work-packages/product-4.2b/WP-4.2B-02.md"
  - "docs/reviews/"
  - "docs/review-snapshots/"
  - "docs/verification-evidence/"
prerequisites:
  - "M3-001 accepted decomposition, Q2-003 Gate A APPROVED — CONDITIONAL, M1-004 DONE"
  - "M3-003 S1 DONE and direct predecessor M3-004 S2 DONE for their accepted scopes"
  - "Independent Plan Review and human adoption of the exact plan and proposed M3-005 mapping"
  - "Separate implementation and native test grants, reviewed exact ABI/build, disposable native Linux/local ext4 target, and P1 admission"
dor_status: "INCOMPLETE"
lifecycle_state: "DRAFT"
```

## Baseline and proposed mapping

The [planning ledger](../../plans/checkpoint-4.2b-tasks.md#wp-42b-03-s3-planning-only--2026-11-08)
proposes one atomic Category L task, **4.2B / M3-005**, with sole direct
predecessor **M3-004**. M3-003 is transitive. No task is registered or selected.
The maintainer's 2026-11-08 grant ends at the Independent Plan Review handoff.
The specification is ready for plan review. Implementation DoR is incomplete
because the concrete ABI/build, resource bounds and grants are pending.
See the [ExecPlan baseline and integrity reconciliation](../../plans/checkpoint-4.2b-s3.md#baseline-and-integrity).

## 1. Objective / expected outcome

Provide private, lazily initialized Linux primitive bindings and explicit file
descriptor ownership for later ArtifactStore steps. Demonstrate constrained
operations and fail-closed handling on one identified build in an authorized
disposable area. These components expose no production publication entry point
or official artifact descriptor.

## 2. Authoritative requirements

- [M3-001 ordered decomposition](../../plans/checkpoint-4.2b.md#d-ordered-m3-work-breakdown-and-dependency-graph),
  §§E–L for boundaries, risk and proof obligations, and [Gate A acceptance](../../plans/checkpoint-4.2b-tasks.md#formal-q2-003-gate-a-acceptance--recorded-2026-10-12).
- [Frozen C3 native ABI and syscall obligations](../../plans/checkpoint-4.2b.md#d-c3--native-abi-and-syscall-obligations),
  [C2 target obligations](../../plans/checkpoint-4.2b.md#c-c2--operational-qualification-requirements)
  and [P0–P16 protocol](../../plans/checkpoint-4.2b.md#q2-002-detailed-linuxext4-candidate-protocol--2026-10-11).
- [Architecture ownership](../../architecture.md#23-explicit-module-boundaries),
  [completion transaction](../../module-interface-design.md#86-preprocessing-completion-boundary),
  [Domain Contract](../../domain-contract.md#12-preprocessing-capability),
  [Workflow success guard](../../workflow-state-model.md#35-preprocessing-success)
  and [PreparedDataArtifact integrity](../../lifecycle-data-model.md#20-prepareddataartifact-integrity).

## 3. Change boundary and exclusions

The YAML paths are the current documentation write scope. The [ExecPlan](../../plans/checkpoint-4.2b-s3.md#scope-and-interfaces)
proposes a future private sibling and isolated tests, subject to review and a
separate grant. Preserve S1 lexical checks and S2 synthetic eligibility/order
as accepted dependencies. No S3 source or tests, native imports, target/root
inspection, probes, Linux/DB connection, environment changes, stage, commit,
push or publication in this planning operation.

S3 excludes real root bootstrap/provisioning and Gate B qualification (S4),
durable hierarchy (S5), production copy/seal/hash (S6), publication and
acknowledgment (S7), Gate C closure (S8), Workflow/P2/P16, Dataset persistence,
public API/DTOs, settings, dependencies, migration and provider selection.

## 4. Behavioral invariants / required cases

Follow the [C3 traceability matrix](../../plans/checkpoint-4.2b-s3.md#c3-traceability-and-acceptance).
Unsupported hosts/builds/features fail closed before work proceeds. Retain
security flags, exact returned masks, held descriptor identity, required barrier
order, exclusive rename and first failure. A lost result or interruption after
possible side effects withholds success. Release known owned FDs once, including
FD 0. Preserve data and report uncertainty without retries, fallback, adoption
or cleanup. There is no public or official completion caller for S3.

## 5. Preconditions, dependencies and authority

The [S1](../../plans/checkpoint-4.2b-tasks.md#m3-003-s1-human-acceptance--received-2026-11-07)
and [S2](../../plans/checkpoint-4.2b-tasks.md#wp-42b-02-s2-human-acceptance--received-2026-11-08)
closures and the accepted M3-001 decomposition satisfy the historical
dependency evidence. The [mandatory gate map](../../plans/checkpoint-4.2b-s3.md#mandatory-gate-map)
keeps Independent Plan Review, Human Adoption, exact build/target authorization
and execution P1 distinct. No Linux build, target, root, operation budget or
retry is granted. Category L component testing can precede Gate B under a
separate grant. Category H operations require separate exact authorization.

## 6. Acceptance criteria

Planning requires complete reviewable C3 coverage, the proposed dependency
mapping, explicit missing execution predicates, bounded paths and offline QA.
Future S3 requires reviewed ABI facts, passing per-row component checks and
offline guard/static checks, exact subject evidence, independent native
ABI/security implementation review and human S3 acceptance. A required skip,
failure or unresolved blocking finding holds the respective gate. S3 acceptance
is component-scoped. Gate B and Gate C require their own evidence and decisions.

## 7. Verification route

The [verification plan and results](../../plans/checkpoint-4.2b-s3.md#verification)
separate planning QA, future isolated Linux tests and deferred qualified
conformance. Native test setup must be bounded to the explicitly granted
disposable local ext4 area and independent of any application root or database
fixtures. Windows offline checks cover guards and error/ownership transcripts
only. See the ExecPlan for commands, identity, expected outcomes and stop rules.

## 8. Review and completion

A distinct reviewer examines the exact Spec, ExecPlan, proposed mapping and
navigation overlays together. Plan review is the current stop. Separately
authorized evidence would go in `docs/reviews/WP-4.2B-03/` and
`docs/review-snapshots/WP-4.2B-03/` using v2 binding and the ordered
Draft QA, Capture, Final Governance sequence. Human adoption, code admission,
native implementation review, human acceptance and Git recording are separate.

## Progress

- [x] Reconcile the planning prerequisites and historical snapshot counts.
- [x] Specify C3-01–C3-10, implementation DoR gaps and the mandatory gates.
- [x] Hand off the planning subject with author QA in the ExecPlan.
- [ ] Independent Plan Review, then separate Human Adoption.

## Surprises & Discoveries

The historical 64 count predates two S2 implementation review archives.
The proposed native test location avoids the existing integration-wide DB guard.
See [ExecPlan findings](../../plans/checkpoint-4.2b-s3.md#surprises--discoveries).

## Decision Log

2026-11-08 planning-only grant recorded in the taskboard ledger. The private
module and DB-independent test locations are proposals for review.

## Verification results

See the [author QA receipt](../../plans/checkpoint-4.2b-s3.md#planning-qa-receipt).
S3 runtime verification is pending separate grants.

## Outcomes & Retrospective

Stop at **Independent Plan Review**. Product M3 **NOT APPROVED**.
Gates B/C **NOT SATISFIED**. **SECURITY HOLD ACTIVE.**
