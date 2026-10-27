# WP-4.2B-01 — M3-003 S1 pure artifact reference validation

```yaml
work_package_id: "WP-4.2B-01"
title: "Preserve pure Q1 artifact reference validation and narrow typed errors"
work_stream: "product-4.2b"
author_role: "Codex GOV-WP-001 M2 specification author; no code authored in M2"
reviewer_role: "PENDING: fresh session distinct from specification/code authors"
baseline_revision: "d6733f42456e218a2ef92ae0b1a8d8aa12e0d395"
target_files:
  - "src/ai_lifecycle/infrastructure/artifact_store.py"
  - "tests/unit/test_artifact_store_references.py"
  - "docs/work-packages/product-4.2b/WP-4.2B-01.md"
  - "docs/plans/checkpoint-4.2b-tasks.md"
  - "docs/plans/checkpoint-4.2b.md"
  - "docs/current.md"
excluded_files:
  - "tests/architecture/test_import_boundaries.py"
  - "src/ai_lifecycle/dataset/"
  - "src/ai_lifecycle/workflow/"
  - "src/ai_lifecycle/domain_contract/"
  - "src/ai_lifecycle_plugins/"
  - "tests/integration/"
  - "migrations/"
  - "pyproject.toml"
  - "uv.lock"
  - ".github/"
  - "scripts/verify.ps1"
  - "docs/reviews/"
  - "docs/review-snapshots/"
prerequisites:
  - "M3-001 DONE: accepted decomposition and S1-only canonical M3-003 mapping"
  - "M1-004 and Q2-003 DONE; Gate A conditional; Gates B/C remain unsatisfied"
  - "Mandatory typing BLOCKED; single retry exhausted; separate human decision required"
  - "M2 specification review/acceptance and separate WP operation grant pending"
dor_status: "SATISFIED"
lifecycle_state: "DRAFT"
```

## Baseline and canonical mapping

Specification complete; canonical
[M3-003 S1](../../plans/checkpoint-4.2b-tasks.md#m3-003--implement-pure-artifact-reference-validation-and-typed-errors-s1)
remains BLOCKED. Branch `main` / full baseline above observed on 2026-10-26
(Asia/Bangkok) contains an existing source file unchanged from HEAD and a staged
test-only remediation in `test_artifact_store_references.py`. The workspace also
contains 65 staged foundation paths, eight unstaged overlay paths and untracked
governance work. Preserve all of it. S1 was uncommitted in older reports; use
current Git evidence rather than repeating that historical subject state.

The M2 instruction, "Làm Milestone M2 của GOV-WP-001.", authorizes this specification
and offline documentation QA only. It neither renews verification attempts nor
resumes implementation. This WP is the execution specification for existing
M3-003, not a new product task or acceptance of M3-002. See the [registry](../README.md).

## 1. Objective / expected outcome

Provide pure, Windows-compatible Python 3.12 validation of canonical Q1 local
artifact references and exact Core-assigned identity, with narrow typed failures.
Carry forward the existing S1 implementation and unresolved mandatory typing gate
without adding storage behavior or silently restarting the task.

## 2. Authoritative requirements

- [Canonical M3-003](../../plans/checkpoint-4.2b-tasks.md#m3-003--implement-pure-artifact-reference-validation-and-typed-errors-s1),
  [S1-only grant/mapping](../../plans/checkpoint-4.2b-tasks.md#m3-001-plan-acceptance-and-s1-only-implementation-grant--received-2026-10-12),
  and [spent test-only remediation grant](../../plans/checkpoint-4.2b-tasks.md#m3-003-bounded-test-only-remediation-grant--received-2026-10-12).
- [Q1 grammar/authority](../../plans/checkpoint-4.2b.md#q1-exact-representation-and-authority),
  [accepted M3-001 A-N decomposition](../../plans/checkpoint-4.2b.md#m3-001--artifactstore-implementation-plan-planning-only),
  and [latest S1 execution evidence](../../plans/checkpoint-4.2b.md#m3-003-test-only-remediation-and-verification--2026-10-12).
- [Phase 1A design-only acceptance](../../plans/checkpoint-4.2b-tasks.md#phase-1a-design-acceptance--received-2026-10-16),
  [Domain Contract](../../domain-contract.md), [module interfaces](../../module-interface-design.md),
  [architecture](../../architecture.md), and [task contract](../../agent/task_execution_contract.md).

The private Infrastructure helpers are `_ArtifactReferenceInvalid`,
`_parse_artifact_reference` and `_require_artifact_reference` in the existing
artifact_store module. Domain DTOs remain unchanged. Workflow owns lifecycle
transitions and Dataset owns official artifact records; S1 touches neither owner.

## 3. Change boundary and exclusions

The original S1 implementation boundary is exactly the two metadata source/unit
paths plus bounded execution evidence. The later test-only remediation grant was
narrower: source and architecture tests read-only; only the unit file editable.
Neither grant is broadened by this WP. A future action must state which path and
operation is actually authorized. Metadata lists the maximum existing S1 boundary,
not currently permitted edits. In M2 only this specification is authored.

Existing architecture tests are READ/EXECUTE ONLY under an admitted check.
Protect M1/M2 source/contracts, frozen P0-P16/C1-C4/M3 planning/report bytes,
runner/config/lock/workflow identity and the staged index. No S2-S8, path
canonicalization/backend, filesystem or artifact-root read/write/probe, native import,
Settings load, DB, plugin/coordinator work, public success API or publication descriptor.
No environment/security/package workaround, installation/sync, branch/worktree,
stage/commit/push, CI dispatch or hold release. **SECURITY HOLD ACTIVE.**

## 4. Behavioral invariants / required cases

Accept case-sensitive ASCII references with exactly three canonical UUID components
(`str(UUID(component)) == component`), without restricting UUID version/variant:

```text
local://staging/<workflow_uuid>/<operation_uuid>/<candidate_uuid>/output.bin
local://prepared/<workflow_uuid>/<operation_uuid>/<publication_uuid>/artifact.bin
```

Reject percent encoding, userinfo/ports, query/fragment, alternate UUID spellings,
uppercase UUIDs, extra slash/backslash, dot segments, filename aliases, non-ASCII
and wrong types. Validate the entire expected reference as well as the supplied
reference. Require exact URI equality and equality of all three trusted Core UUID
identities; do not coerce identity arguments or normalize a foreign target.
Candidate and publication identities remain distinct Core assignments.

Use the existing narrow private error with sanitized text; no Linux/Settings/
SQLAlchemy/Workflow/private Dataset imports and no initialization/validation I/O.
Lexical acceptance returns identity only, never durability, path-safety or successful
publication evidence. Preserve Core/plugin separation and historical evidence.

## 5. Preconditions, dependencies and authority

M3-001 planning acceptance/mapping, M1-004 and Q2-003 prerequisite completion are
recorded. M1/M2 APPROVED and Gate A APPROVED — CONDITIONAL remain unchanged;
Gate B/C NOT SATISFIED, S2-S8 unauthorized, and M3/checkpoint unapproved.

Mandatory mypy verification remains unresolved after INTERNAL ERROR / exit 1;
the one retry was spent on 2026-10-12 and its cause remains unverified. A human
decision must authorize the exact diagnostic/environment and new verification
operation before another attempt. GOV-TYP/GOV-ISO verification for other contents
does not clear this canonical product gate. Phase 1A accepted design permits no
delivery, remote/push, CI execution, install/sync or S1 advancement.

M2 supplies no such decision. After independent M2 review/acceptance, the next
engineering action is the bounded human typing/verification decision, then only
the permitted operation. Do not rerun mypy, the full runner, or change environment
to bypass this gate. Future remediation must have explicit finding/path scope.

## 6. Acceptance criteria

1. Exact positive Q1 grammar and full assigned-identity equality pass, including
   canonical UUIDs of different versions/variants and both namespaces.
2. All rejection families above produce the narrow typed error; importing and
   validating performs no forbidden imports, I/O or descriptor success.
3. Scoped unit/import-boundary tests, Ruff and mandatory project-strict typing for
   the implementation pass under a renewed exact grant. Required failure/skip
   prevents readiness; historical results are not new verification.
4. Accepted architecture, existing M1/M2 contracts, protected Python/runner/config/
   lock identities and frozen plan/report evidence remain intact, except for
   specifically authorized S1 finding fixes and their explicitly updated identities.
5. Independent security/contract technical review passes for the actual source/test
   diff; human accepts S1 and authorized canonical completion records M3-003 closure.
   No M3/checkpoint approval, storage qualification, S2 or Git grant follows.

## 7. Verification route

Historical scoped results: 190 pytest cases passed (183 S1 + seven protected
architecture tests), Ruff lint/format passed; mandatory mypy retry INTERNAL ERROR /
exit 1. These were not rerun in M2. Code ready for verification uses the
checkpoint-verification skill, constrained by canonical S1 scope and exact grant.

Future affected commands, only after explicit bounded verification authorization
and fixture/import inspection, using the existing environment:

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_artifact_store_references.py tests/architecture/test_import_boundaries.py -q --tb=short -p no:cacheprovider
& .\.venv\Scripts\python.exe -B -m ruff check src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py
& .\.venv\Scripts\python.exe -B -m ruff format --check src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py
```

Expect exit 0, complete case collection, no required skips, unchanged protected
architecture assertions. Record actual counts rather than assuming 190 forever.
For typing, there is no currently permitted command/retry: the separate human
decision must select and authorize the exact environment/command. Existing reviewed
Phase 1A design specifies scoped project-config mypy with `--follow-imports=skip`
and identity guards; its execution remains prohibited. Such scoped success alone
cannot prove whole-project correctness, Linux/ext4 support or Gate B/C satisfaction.

Canonical M3-003 explicitly excludes full `verify.ps1`, the full suite, integration
fixtures, DB and native/storage qualification. Do not broaden checks to work around
an unresolved gate. Under future scope, execute offline documentation/Git/fingerprint
QA and `python -B scripts/check_agent_state.py`; capture exact candidate, source/test
hashes, commands, outputs/exits and skips. A typing failure stops with BLOCKED;
no further automatic retry or S2. None of these application checks runs in M2.

## 8. Review and completion

M2 specification review is independent and separate from technical S1 review.
The technical reviewer must not have authored the implementation/remediation, must
inspect canonical Q1 requirements, actual source/test diff, import/I/O rejection
coverage and fresh admitted verification evidence, and must preserve accepted
M1/M2/P0-P16/C1-C4 contracts.

Under separately authorized recording, use v2 evidence at `docs/reviews/WP-4.2B-01/`
with matching `docs/review-snapshots/WP-4.2B-01/`, self-excluding record/archive;
follow [storage conventions](../../reviews/README.md). Blocking findings require
authorized remediation and fresh independent re-review. Human final S1 acceptance
and canonical M3-003 completion recording remain separate. Git writes require
separate explicit scope. Never infer S2-S8 authority from S1 acceptance.

## Progress

- [x] M2: map M3-003 S1, existing partial work and eight DoR elements.
- [ ] Independent M2 specification review and human acceptance.
- [ ] Human decision on exact typing diagnosis/environment/reverification.
- [ ] Fresh admitted checks, independent technical review and human S1 acceptance.

## Surprises & Discoveries

The stream outline's S2 path-canonicalization label is not the accepted S2 slice:
canonical M3-001 S2 is offline eligibility/sequencing. M2 materializes S1 only;
future packages must follow the accepted decomposition rather than renumber it.
Recent governance typing results do not update the still-BLOCKED product task.

## Decision Log

- 2026-10-26: M2 request authorizes specification and offline QA; preserve S1
  blocker, spent retry, original path restrictions and all acceptance boundaries.
- Retain the registered `WP-4.2B-01` ID and existing M3-003 mapping; create no new
  canonical task or speculative successor slice.

## Verification results

M2 documentation QA is in the
[parent M2 evidence](../../plans/work-package-independent-review.md#milestone-m2-materialization--2026-10-26).
Application/typing/full-run/DB/storage checks: NOT RUN in M2. Historical results
remain evidence with their original scope and limitations.

## Outcomes & Retrospective

Complete draft specification for existing S1 work; implementation remains BLOCKED.
No schema/data migration, storage action or rollback applies. Keep prior evidence
immutable; documentation revision cannot clear it. Next action: independent M2
review/acceptance, followed by the specific human typing decision before any
dependent engineering operation.
