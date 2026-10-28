# ExecPlan: Transition Workflow to Work Package + Independent Review Model

## PUB-003 mapping adopted — 2026-10-28

Under explicit human instruction ("Tôi chấp nhận PLAN WP-PUB-04 và mapping PUB-003 / AUD-04 theo Independent Review wp-pub-04-plan-2026-10-28-r01."),
[WP-PUB-04](../work-packages/publication/WP-PUB-04.md) is ACCEPTED and ADOPTED for canonical
[PUB-003 / AUD-04](publication-remediation-tasks.md#pub-003--reconcile-current-gitreview-summaries):
current Git/review-summary reconciliation only. Independent review
[`wp-pub-04-plan-2026-10-28-r01`](../reviews/WP-PUB-04/wp-pub-04-plan-2026-10-28-r01.md)
passed with PASS WITH NON-BLOCKING NOTES, and durable snapshot is retained.
WP-PUB-02 remains diagnostics/runner integration; WP-PUB-03 remains candidate re-audit.

The [registry entry](../work-packages/README.md#adopted-pub-003-mapping--2026-10-28)
reflects the adopted mapping. Canonical PUB-003 remains TODO; AUD-04 remains open.
Implementation and Git operations require separate explicit grants. SECURITY HOLD ACTIVE.

## PUB-003 additive mapping proposal - 2026-10-28

Under the human's separate PUB-003 PLAN grant, propose
[WP-PUB-04](../work-packages/publication/WP-PUB-04.md) for existing canonical
[PUB-003 / AUD-04](publication-remediation-tasks.md#pub-003--reconcile-current-gitreview-summaries):
current Git/review-summary reconciliation only. This is an additive PLAN proposal
pending independent review and human adoption; it changes neither the accepted
M1/M2 model nor section 8's existing scopes. WP-PUB-02 remains diagnostics/runner
integration; WP-PUB-03 remains candidate re-audit. Neither acquires a new
specification or execution grant through this proposal.

The [registry proposal](../work-packages/README.md#proposed-pub-003-mapping--2026-10-28)
is discoverability only. PUB-003 stays TODO, and the six-file PLAN stops at
READY_FOR_REVIEW after offline QA. Review recording, human acceptance and later
implementation/Git operations retain their separate gates. SECURITY HOLD ACTIVE.

Task Identifier: **GOV-WP-001**
Canonical Plan: `docs/plans/work-package-independent-review.md`
Status: **M1 & M2 ACCEPTED; MILESTONES M1 & M2 COMPLETE**
Date Recorded: 2026-10-26 (Asia/Bangkok)
Governing Policies: [AGENTS.md](../../AGENTS.md), [.agent/PLANS.md](../../.agent/PLANS.md), [Task Execution Contract](../agent/task_execution_contract.md), [Review Contract](../agent/review_contract.md), [Operational Review Loop](../agent/review_loop.md), [Review Storage Convention](../reviews/README.md).

---

## 1. Objective and Motivation

### Objective
Establish the **Work Package (WP) + Independent Review (IR)** operational model as the unified, institutionalized development and governance workflow across `ai-lifecycle-framework`. This task defines the formal Work Package architecture, lifecycle state transitions, boundary enforcement rules, independent review gates, and concrete migration paths for all in-flight work streams (Foundation Commit A, Publication Remediation, and Checkpoint 4.2B M3 ArtifactStore).

### Motivation
The framework's evolutionary progress has revealed key friction points in agent-driven execution:
1. **Ad-hoc Task Granularity**: Previous tasks alternated between massive checkpoint milestones (e.g., 4.2B M3-001 with 8 informal sub-slices S1–S8) and fragmented ad-hoc governance fixes (GOV-RB, GOV-TYP, GOV-WS, GOV-ISO, GOV-EP).
2. **Review Sprawl and Working-Tree Overlays**: Without strict work-package isolation, unstaged overlay differences accumulate (currently 8 shared overlay paths exist in the live worktree), making independent verification and commit isolation complex.
3. **Role Contamination**: When an agent session implements code, verifies it, and self-evaluates completion, verification biases occur. B2-02/B2-05 proved that strict independent review by a fresh session produces bulletproof evidence and prevents premature "DONE" claims.
4. **Transition to Execution**: Having completed the foundational governance audit, candidate isolation (GOV-ISO-001), evidence packaging (GOV-EP-001..003), and the COMMIT-A foundation specification, the repository requires a durable, repeatable operational engine for all subsequent development.

---

## 2. Baseline and Initial State

- **Branch**: `main`
- **HEAD Commit**: `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`
- **Index State**: 65 staged files representing the accepted foundation (GOV-RB-001, GOV-TYP-001, GOV-WS-001, PUB-001), verified under COMMIT-A.
- **Working-Tree State**:
  - 8 shared overlay paths with unstaged differences (`.agent/PLANS.md`, `docs/current.md`, `docs/plans/publication-remediation-tasks.md`, `docs/plans/publication-remediation.md`, `scripts/check_git_whitespace.py`, `scripts/verify.ps1`, `tests/unit/test_git_whitespace.py`, and `src/ai_lifecycle/workflow/service.py`).
  - Completed governance artifacts: GOV-ISO-001 (accepted, exit 0 full run), GOV-EP-001..003 evidence packages, COMMIT-A specification ([commit-a-accepted-foundation.md](commit-a-accepted-foundation.md)) and its independent review record (`docs/reviews/governance-COMMIT-A/commit-a-2026-10-26-r01.md`).
- **Governance Integrity**: `scripts/check_agent_state.py` reports **PASS / exit 0** (24 review bindings validated, 5 pre-existing legacy/supplemental warnings).
- **Security Posture**: **SECURITY HOLD ACTIVE**; no remote publication, push, or unauthorized destructive operations permitted.

---

## 3. Sources and Constraints

### Authoritative Architecture & Contracts
- **Modular Monolith Architecture**: [docs/architecture.md](../architecture.md) & [ADR-001](../decisions/ADR-001-modular-monolith.md) — Core/Plugin strict separation; typed public interfaces only; never access another module's persistence.
- **Transaction & Concurrency Invariants**: [ADR-0001](../adr/0001-validation-invocation-concurrency.md) & [docs/module-interface-design.md](../module-interface-design.md) §85 — Never hold database transactions or row locks across plugin computations or storage I/O.
- **Task Execution Contract**: [docs/agent/task_execution_contract.md](../agent/task_execution_contract.md) — 8-element Definition of Ready (DoR), operation authorization ledger, zero-subject-edits rule for unready tasks.
- **Independent Review Contract**: [docs/agent/review_contract.md](../agent/review_contract.md) — Independent reviewer identity; read-only review; strict v2 revision and diff binding.
- **Operational Review Loop**: [docs/agent/review_loop.md](../agent/review_loop.md) — Standardized natural-language commands ("Review task này.", "Ghi nhận review.", "Sửa theo review.", "Review lại.", "Commit phần này.").
- **Durable Review Storage**: [docs/reviews/README.md](../reviews/README.md) — Deterministic archive `docs/review-snapshots/<task>/<id>.json` schema v1.

---

## 4. Scope

### In-Scope
1. **Work Package Standard Architecture**:
   - Defining the canonical Work Package (WP) specification standard, schema, and lifecycle.
   - Standardizing the 8-element Definition of Ready specifically tailored for Work Packages.
   - Defining the Work Package Directory and naming conventions (`WP-<stream>-<index>`).
2. **Independent Review Institutionalization**:
   - Embedding the independent review gate as a non-bypassable transition between implementation and acceptance.
   - Standardizing the review artifact hierarchy and durable snapshot capture for every WP.
3. **Transition Roadmap for Active Work Streams**:
   - Stream A: Foundation Commit (COMMIT-A execution transition).
   - Stream B: Publication Remediation (`WP-PUB-01` to `WP-PUB-03`).
   - Stream C: Product Checkpoint 4.2B ArtifactStore (`WP-4.2B-M3-01` to `WP-4.2B-M3-08`).
4. **Execution Tooling Alignment**:
   - Leveraging `scripts/check_agent_state.py`, `scripts/capture_review_snapshot.py`, and `scripts/check_git_whitespace.py` as mandatory WP quality gates.

---

## 5. Exclusions

1. **No Product Code Edits**: Does not modify code under `src/ai_lifecycle/` or `src/ai_lifecycle_plugins/`.
2. **No Schema or Database Mutations**: Does not run migrations or alter PostgreSQL test instances.
3. **No Premature Git Operations**: Does not execute COMMIT-A staging, local commits, branch switches, or remote pushes.
4. **No Security Hold Release**: **SECURITY HOLD REMAINS STRICTLY ACTIVE.**

---

## 6. Work Package (WP) Architecture & Standards

### 6.1 What is a Work Package?
A **Work Package (WP)** is an atomic, self-contained, reviewable unit of engineering delivery within `ai-lifecycle-framework`. A WP encapsulates:
- A single coherent objective.
- Explicit, bounded input/output file sets.
- Complete 8-element Definition of Ready (DoR).
- Deterministic verification commands and expected passing evidence.
- An independent review gate producing an immutable v2 review record.

### 6.2 Work Package Metadata Schema
Every Work Package specification must declare:
```yaml
work_package_id: "WP-<STREAM>-<NNN>" # e.g., WP-PUB-01, WP-M3-01
title: "Descriptive Work Package Title"
work_stream: "governance" | "publication" | "product-4.2b" | "infrastructure"
author_role: "Implementer session identity"
reviewer_role: "Independent reviewer session identity (must differ from author)"
baseline_revision: "<full-git-sha>"
target_files:
  - "path/to/in-scope/file.py"
excluded_files:
  - "path/to/protected/file.py"
prerequisites:
  - "WP-PREV-01"
dor_status: "SATISFIED" | "INCOMPLETE"
lifecycle_state: "DRAFT" | "READY" | "IN_PROGRESS" | "IMPLEMENTED" | "VERIFIED" | "READY_FOR_REVIEW" | "REVIEWED" | "ACCEPTED" | "COMMITTED" | "DONE"
```

### 6.3 Work Package Lifecycle State Machine
```
   [DRAFT]
      │
      ▼  (Author completes 8 DoR elements)
   [READY] ◄────────────────────────────────────────┐
      │                                             │
      ▼  (Implementer granted "Làm WP-XXX.")        │
   [IN_PROGRESS]                                    │
      │                                             │
      ▼  (Code, tests, and documentation authored)  │
   [IMPLEMENTED]                                    │
      │                                             │
      ▼  (Implementer executes verification suite)  │
   [VERIFIED]                                       │
      │                                             │
      ▼  (Evidence handoff published)               │
   [READY_FOR_REVIEW]                               │
      │                                             │
      ▼  ("Review WP-XXX." — Fresh Independent      │
          Reviewer Session)                         │
     ┌┴─────────────────────────────────────────────┴┐
     ▼                                               ▼
  [REVIEW_PASS]                                   [REVIEW_FAIL]
     │                                               │
     │                                               ▼
     │                                          [REMEDIATING]
     │                                               │ ("Sửa theo review.")
     │                                               └───────────────┘
     ▼  ("Ghi nhận review." — v2 binding + snapshot)
  [REVIEWED]
     │
     ▼  (Human review & explicit acceptance: "Chấp nhận WP-XXX.")
  [ACCEPTED]
     │
     ▼  ("Commit WP-XXX." — explicit human Git grant)
  [COMMITTED]
     │
     ▼  (Postcondition verified & handoff updated)
   [DONE]
```

### 6.4 The Eight-Element Definition of Ready for Work Packages
Before any WP moves from `DRAFT` to `READY`, all eight elements must be verified without reliance on chat history:
1. **Objective / Expected Outcome**: Clear, observable deliverables and semantic intent.
2. **Authoritative Requirements**: Explicit cross-references to system architecture, domain contract, module interfaces, and accepted ADRs.
3. **Change Boundary and Exclusions**: Strict list of touched paths; explicit exclusions of shared overlay paths and unrelated modules.
4. **Behavioral Invariants**: Concurrency rules, plugin transaction barriers, exact pinning, immutability of historical records.
5. **Preconditions & Dependencies**: Upstream WPs, required baseline commit/tree, necessary execution tools/services.
6. **Acceptance Criteria (DoD)**: Deterministic conditions that separate complete execution from partial or regression-prone work.
7. **Verification Route**: Prescribed commands (`pytest`, `mypy`, `ruff`, `check_git_whitespace.py`, `check_agent_state.py`), target scopes, and acceptable skip/fail policies.
8. **Review & Completion Requirements**: Named review scope, review recording path, human acceptance gate, and commit boundaries.

---

## 7. Independent Review (IR) Protocol

### 7.1 Independence Invariant
- **Strict Role Separation**: The session or agent that authors/implements code in a Work Package **cannot** perform its independent review.
- **Fresh Context**: The reviewer must operate with fresh repository context and read-only authority, resolving requirements solely from repository files and Git evidence.

### 7.2 Standard Review Loop Commands
| Natural-Language Instruction | Role | Permitted Action | Boundary / Gate |
| --- | --- | --- | --- |
| `Review WP-XXX.` / `Review task này.` | Reviewer | Read-only inspection of WP diff, code, tests, and verification evidence. Run allowed non-destructive checks. Output structured review report. | Read-only; zero subject edits; no task status update. |
| `Ghi nhận review.` | Recorder | Author `docs/reviews/<qualified-wp>/<review-id>.md` with v2 binding. Run `check_git_whitespace.py --draft-record`, `capture_review_snapshot.py`, and `check_agent_state.py`. | Scoped to review record and durable snapshot only. |
| `Sửa theo review.` | Implementer | Bounded remediation addressing specific findings from the review report. Re-run affected verification. | Limited strictly to finding closure. Stops at `READY_FOR_REVIEW`. |
| `Review lại.` | Reviewer | Independent re-review of the remediated diff by a clean session. | Confirms finding closure; never applies previous PASS to changed bytes. |
| `Commit phần này.` | Operator | Stage exact WP-authorized paths; verify tree and commit message; create local Git commit. | Requires prior Independent Review PASS + Human Acceptance. SECURITY HOLD ACTIVE. |

---

## 8. Transition Matrix for Active Work Streams

```
Current State (Uncommitted Overlays & Tasks)
 ├── Foundation Staged (65 paths) ──► WP-GOV-01 (COMMIT-A Execution)
 ├── Publication Remediation ──────► WP-PUB-01 (Workflow Service Cleanup)
 │                                  WP-PUB-02 (Diagnostics & Runner Integration)
 │                                  WP-PUB-03 (Candidate Publication Gate)
 └── Checkpoint 4.2B (ArtifactStore) ► WP-4.2B-01 (S1: Ref Validation & Typing)
                                     WP-4.2B-02 (S2: Path Canonicalization)
                                     WP-4.2B-03..08 (S3-S8: I/O & Storage Engines)
```

### 8.1 Work Stream 1: Foundation Git Recording (COMMIT-A)
- **Work Package Identifier**: `WP-GOV-01` (Execution of COMMIT-A).
- **Status**: Ready for Execution authorization (Specification and Independent Review PASS already complete in `docs/reviews/governance-COMMIT-A/commit-a-2026-10-26-r01.md`).
- **Scope**: Executing phases A2–A7 under explicit resource grant:
  - Local commit of the 65 foundation files to parent `d6733f42...` yielding tree `174191f1...`.
  - Clears the foundation from the working index, isolating subsequent work packages.

### 8.2 Work Stream 2: Publication Readiness Remediation
- **WP-PUB-01: Service Cleanup & Boundary Isolation**
  - Scope: Resolve unstaged changes in `src/ai_lifecycle/workflow/service.py` without holding transactions across plugin calls.
  - Verification: `pytest tests/unit/test_workflow_service.py`, boundary check.
- **WP-PUB-02: Preexecution Diagnostics & Runner Integration**
  - Scope: Integrate candidate isolation harness and diagnostics into candidate runner.
  - Verification: GOV-ISO-001 candidate tests, exact candidate runner verification.
- **WP-PUB-03: Publication Candidate Re-Audit**
  - Scope: Formal audit run (PUB-V01) verifying the complete candidate against publication requirements.

### 8.3 Work Stream 3: Product Checkpoint 4.2B (ArtifactStore Resumption)
- Transition M3-001 proposed slices (S1–S8) into formal Work Packages:
  - `WP-4.2B-01` (S1): Artifact reference pure validation and typed error hierarchy.
  - `WP-4.2B-02` (S2): Prepared data URI and filesystem path canonicalization.
  - `WP-4.2B-03` (S3): Constrained POSIX/Linux native I/O primitives and syscall barriers.
  - `WP-4.2B-04` (S4): Ephemeral staging lifecycle and atomic publication protocol.
  - `WP-4.2B-05` (S5): ArtifactStore public service interface and unit test suite.
  - `WP-4.2B-06` (S6): Integration test fixtures with isolated disposable filesystem root.
  - `WP-4.2B-07` (S7): Architecture boundary verification and import guard tests.
  - `WP-4.2B-08` (S8): Checkpoint 4.2B M3 verification rollup and milestone evidence.

---

## 9. Milestones & Operational Checklist

- [x] **M0: Conceptualization and Framework Alignment**
  - [x] Define Work Package architecture, metadata schema, and lifecycle states.
  - [x] Standardize the 8-element Definition of Ready for Work Packages.
  - [x] Establish role separation and the natural-language command loop.
- [x] **M1: Task Specification and Review (This Document)**
  - [x] Author ExecPlan `docs/plans/work-package-independent-review.md`.
  - [x] Execute documentation QA (link integrity, whitespace QA, checker validation).
  - [x] Request independent review of GOV-WP-001.
  - [x] Record independent review in `docs/reviews/governance-GOV-WP-001/`.
  - [x] Obtain explicit human acceptance for GOV-WP-001.
- [x] **M2: Active Work Stream Migration**
  - [x] Author formal Work Package specification for `WP-PUB-01`.
  - [x] Author formal Work Package specification for `WP-4.2B-01` (M3-003 S1).
  - [x] Establish `docs/work-packages/` standard template and registry.
  - [x] Independent M2 review, separately authorized recording and human acceptance.
- [ ] **M3: Operational Execution under WP + IR**
  - [ ] Execute `WP-GOV-01` (COMMIT-A) upon human authorization.
  - [ ] Execute `WP-PUB-01` under the WP + IR loop.
  - [ ] Execute `WP-4.2B-01` under the WP + IR loop.

---

## 10. Acceptance Criteria (Definition of Done)

1. **Self-Contained Plan**: `docs/plans/work-package-independent-review.md` completely specifies the Work Package architecture, lifecycle state transitions, 8-element DoR, and stream migration matrix without unreferenced assumptions.
2. **Contract Consistency**: Zero conflict with [AGENTS.md](../../AGENTS.md), [.agent/PLANS.md](../../.agent/PLANS.md), [task_execution_contract.md](../agent/task_execution_contract.md), [review_contract.md](../agent/review_contract.md), and [review_loop.md](../agent/review_loop.md).
3. **Automated QA Conformance**:
   - Strict LF line endings, zero trailing whitespace, valid UTF-8.
   - All internal links and anchor references resolve.
   - `scripts/check_agent_state.py` passes with zero regressions.
4. **Independent Review Ready**: The plan is ready for a fresh independent reviewer session to inspect and evaluate under `docs/agent/review_contract.md`.

---

## 11. Test and Verification Strategy

| Check | Tool / Command | Target Scope | Expected Result |
| --- | --- | --- | --- |
| Whitespace & Format | Python stdlib verification script | `docs/plans/work-package-independent-review.md` | PASS; LF only, no trailing whitespace, single EOF newline. |
| Link Integrity | Python stdlib markdown link checker | All links in `work-package-independent-review.md` | PASS; 100% relative links resolve to existing filesystem targets. |
| Governance Checker | `python -B scripts/check_agent_state.py --json` | Whole repository state | PASS / exit 0; all 24 review bindings valid, no new warnings. |
| Working Tree Safety | `git status --short` | Workspace index & worktree | PASS; no touched staged files, no accidental deletions or resets. |

---

## 12. Migration and Recovery

- **Backward Compatibility**: Existing review records in `docs/reviews/` and archives in `docs/review-snapshots/` remain unchanged and valid.
- **Additive Transition**: The Work Package model does not discard the existing taskboards (`checkpoint-4.2b-tasks.md`, `publication-remediation-tasks.md`); it provides the execution vehicle that fulfills them.
- **Rollback**: If the WP model requires revision, this plan can be updated or superseded without affecting code or database state.

---

## 13. Risks and Open Questions

1. **Risk: Overhead on Small Fixes**
   *Mitigation*: Small documentation or typo fixes can update an existing plan or record directly under an authorized grant without requiring a multi-stage Work Package.
2. **Risk: Tooling Enforcement**
   *Mitigation*: The governance checker currently validates review evidence and durable snapshot integrity. Future tooling enhancements can deterministically validate the WP metadata schema.
3. **Open Question: Work Package Storage Location**
   *Resolution*: High-level governance and milestone WPs reside in `docs/plans/`. Granular engineering WPs may be organized under `docs/work-packages/<stream>/` once approved in milestone M2.

---

## 14. Decision Log

- **2026-10-26 (Decision WP-D01)**: Adopt **Work Package (WP)** as the canonical operational delivery unit and **Independent Review (IR)** as the mandatory completion gate.
- **2026-10-26 (Decision WP-D02)**: Retain the full 8-element Definition of Ready as the prerequisite for advancing any Work Package from `DRAFT` to `READY`.
- **2026-10-26 (Decision WP-D03)**: Require strict role separation: an implementer session cannot act as the reviewer of its own Work Package.
- **2026-10-26 (Decision WP-D04)**: Map in-flight work streams (COMMIT-A, Publication Remediation, Checkpoint 4.2B M3) into discrete Work Packages rather than monolithic execution blocks.
- **2026-10-26 (Decision WP-D05)**: Explicit human acceptance received ("Chấp nhận task GOV-WP-001."). Adopt the Work Package (WP) + Independent Review (IR) operational model across ai-lifecycle-framework.
- **2026-10-26 (Decision WP-D06)**: Explicit human acceptance received ("Chấp nhận Milestone M2 của GOV-WP-001."). Milestone M2 ACCEPTED and COMPLETE. Adopted formal specifications WP-PUB-01 and WP-4.2B-01; operational execution under M3 requires separate authorized grants.

---

## 15. Progress Log

- **2026-10-26**: User requested "Thiết kế và ghi task chuyển workflow sang Work Package + Independent Review."
- **2026-10-26**: Designed the complete Work Package architecture, lifecycle state machine, 8-element DoR standard, and active stream migration matrix.
- **2026-10-26**: Authored canonical ExecPlan `docs/plans/work-package-independent-review.md` (GOV-WP-001).
- **2026-10-26**: Ran documentation QA, link verification, and governance checker preflight. Specification is COMPLETE and PENDING REVIEW.
- **2026-10-26**: Independent review conducted by clean session; verdict PASS.
- **2026-10-26**: Recorded review record `docs/reviews/governance-GOV-WP-001/gov-wp-001-2026-10-26-r01.md` and captured durable snapshot `docs/review-snapshots/governance-GOV-WP-001/gov-wp-001-2026-10-26-r01.json`.
- **2026-10-26**: Explicit human acceptance granted ("Chấp nhận task GOV-WP-001."). Milestone M1 complete; model adopted.
- **2026-10-26**: Under "Làm Milestone M2 của GOV-WP-001.", authored four WP-standard/specification documents and bounded plan/current updates. Offline documentation, governance and adopted whitespace gates PASS; exact index/HEAD preserved. M2 READY_FOR_REVIEW; new independent review/acceptance pending, with preservation-evidence limitation disclosed below.
- **2026-10-26**: Independent review of Milestone M2 conducted; verdict PASS (zero blocking findings). Review recorded at `docs/reviews/governance-GOV-WP-001/gov-wp-001-2026-10-26-r02.md` and durable snapshot `docs/review-snapshots/governance-GOV-WP-001/gov-wp-001-2026-10-26-r02.json`.
- **2026-10-26**: Explicit human acceptance granted ("Chấp nhận Milestone M2 của GOV-WP-001."). Milestone M2 COMPLETE.

---

## 16. Review / Approval Status and Next Action

- **M1 Status**: **ACCEPTED / MILESTONE M1 COMPLETE** for the previously reviewed specification.
- **M1 Independent Review**: PASS recorded at `docs/reviews/governance-GOV-WP-001/gov-wp-001-2026-10-26-r01.md` (snapshot `docs/review-snapshots/governance-GOV-WP-001/gov-wp-001-2026-10-26-r01.json`). This immutable record does not review the M2 additions or WP engineering implementations.
- **M1 Human Approval**: **RECEIVED** (2026-10-26 Asia/Bangkok via user instruction "Chấp nhận task GOV-WP-001.").
- **M2 Status**: **ACCEPTED / MILESTONE M2 COMPLETE**.
- **M2 Independent Review**: PASS recorded at `docs/reviews/governance-GOV-WP-001/gov-wp-001-2026-10-26-r02.md` (snapshot `docs/review-snapshots/governance-GOV-WP-001/gov-wp-001-2026-10-26-r02.json`).
- **M2 Human Approval**: **RECEIVED** (2026-10-26 Asia/Bangkok via user instruction "Chấp nhận Milestone M2 của GOV-WP-001.").
- **Next Action**:
  - Milestone M3 operations: execution of `WP-GOV-01` (COMMIT-A), `WP-PUB-01`, and `WP-4.2B-01` upon separate explicit grants and satisfied admission gates.
  - WP engineering execution remains separately gated; COMMIT-A retains its own verification/resource/Git admission gates, not merely a missing commit command.

## Milestone M2 materialization — 2026-10-26

### Authority, scope and readiness

Direct user instruction: "Làm Milestone M2 của GOV-WP-001."
M1 acceptance above satisfies the model-adoption prerequisite. Sections 6-12 and
the task/review contracts supply M2's outcome, schema, bounded documentation scope,
behavioral/role invariants, acceptance, offline QA and independent completion gates.
This is authorized materialization of the accepted milestone, not engineering
execution of its child WPs. No implementation or verification skill is activated
for this documentation-only phase.

Exactly six documentation subjects comprise the M2 delivery:

- [Registry and authoring standard](../work-packages/README.md).
- [Reusable metadata/DoR template](../work-packages/TEMPLATE.md).
- [WP-PUB-01](../work-packages/publication/WP-PUB-01.md), mapped to PUB-002/AUD-03.
- [WP-4.2B-01](../work-packages/product-4.2b/WP-4.2B-01.md), mapped to M3-003 S1.
- This active ExecPlan (bounded milestone/progress/evidence changes).
- [Current handoff](../current.md#gov-wp-001-m2-documentation-handoff--2026-10-26-asiabangkok)
  (new M2 section; older handoffs retained).

The four new documents resolve metadata, all eight DoR elements, exact source/test
boundaries, observable acceptance, future commands/resource gates, review storage
and closure. WP metadata remains DRAFT while M2 review/acceptance is pending;
specification completeness is distinct from canonical execution state/permission.
The existing taskboards retain authority. No new canonical task, DoR parser,
automated handoff, code/test/tooling or evidence-record rewrite is introduced.

### Baseline and preservation

Observed `main` / `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`; 65 staged
foundation paths, eight unstaged overlay paths and existing untracked governance
work. Startup included cached/uncached diff stats and recent log. The M2 author
captured SHA-256 for 1,371 existing Git-visible files and `git ls-files --stage -z`
output before edits. The per-file inventory was written to command-local sandbox
temporary storage and is unavailable to later invocations; a full pre/post byte
comparison cannot be claimed. The printed baseline index digest remains available:
`eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0`.
This is session preservation evidence, not a durable review binding or candidate
verification manifest. Verify actual patch scope and preflight Git differences;
only this plan and the current handoff may differ among pre-existing files, with
four new documents added. Index and HEAD must match exactly. Broader full-tree
raw-byte preservation remains a disclosed evidence limitation.

### Progress

- [x] Resolve M2 readiness/authority and canonical child scopes before edits.
- [x] Startup governance checker: PASS / exit 0; 24 review records, five known warnings.
- [x] Author registry, template and both complete WP draft specifications.
- [x] Record canonical blockers and preserve separate specification/execution states.
- [x] Complete fresh documentation/governance/whitespace and scoped preservation QA below; disclose unavailable full-tree byte comparison.
- [x] Independent M2 review, separately authorized v2 recording and human acceptance.
- [ ] M3 operations: NOT STARTED; each requires separate grants and admission.

### Surprises & Discoveries

The broad section 8 migration outline is not execution authority. Canonical PUB-002
limits service cleanup to the produced PRE_EXECUTION diagnostic sink; its actual
unit suite replaces the outline's nonexistent test_workflow_service.py unit path.
Canonical M3-001 S2 is offline eligibility/sequencing, not the section 8 shorthand
path-canonicalization label. The selected section 9 IDs are WP-PUB-01 and WP-4.2B-01;
the section 4 WP-4.2B-M3-* spelling does not create alternate tasks. These M2 mappings
and narrower canonical sources govern subsequent operations; the accepted M1
snapshot remains immutable historical evidence.

The derived current_stage still contains older publication summaries; fresh
canonical evidence and this exact user target govern M2, without refreshing that
pointer. PUB-002 is already IMPLEMENTED; its row's old AUD-02 failure wording is
stale after PUB-001 DONE. M3-003 S1 remains BLOCKED, typing unresolved and retry
spent; newer governance verification does not close the product gate.

### Decision Log

- 2026-10-26: User authorized M2 documentation; honor M1 acceptance while requiring
  new independent review/acceptance for these changed contents.
- Use additive WP-to-task mappings and retain the narrower canonical scopes,
  imported work, task states and spent attempts. No engineering grant is inferred.
- Keep COMMIT-A outside M2 and its frozen foundation manifest/index untouched.

### Verification results

| Check | Command / scope | Result |
| --- | --- | --- |
| Startup governance | `python scripts/check_agent_state.py` before edits | PASS / exit 0; 24 reviews; five pre-existing LEGACY_FORMAT/SUPPLEMENTAL_PATCH warnings |
| Format and links | Python stdlib UTF-8/LF/EOF/trailing whitespace and relative link/anchor checks on four new docs, active plan and new current section | PASS / exit 0; six scoped documents, 76 relative links/anchors; both WP metadata field sets and eight DoR sections validated |
| Post-edit governance | `python -B scripts/check_agent_state.py --json` | PASS / exit 0; 24 review bindings; same five pre-existing warnings, no new findings |
| Preservation | Preflight Git/diff and six-path patch scope; exact `git ls-files --stage -z` / HEAD digest comparison | PASS / exit 0 for index/HEAD; broader inventory comparison unavailable (command-local temporary baseline) |
| Protected tracked overlays | Compare `git diff --numstat` with startup observations | PASS / exit 0; same seven protected unstaged paths/counts and tracked changed-path set; not a byte-identity claim |
| Raw Git whitespace | `git diff --check`; `git diff --cached --check` | Worktree PASS / exit 0; cached exit 2 with pre-existing immutable recovery CRLF diagnostics (112 output lines); retained unchanged |
| Adopted whitespace gate | `python -B scripts/check_git_whitespace.py --worktree --json` and `--cached --json` | Both workspace-temporary reruns PASS / exit 0. Worktree raw exit 0; cached raw exit 2 classified as eligible immutable evidence. Initial attempts ERROR / exit 1 from sandbox-temp WinError 5, resolved by invocation-owned workspace temp |
| Application / mypy / full runner / DB / storage | Outside documentation-only M2 | SKIPPED / NOT RUN; no engineering verification claim |

The offline QA recipe resolves each relative Markdown target from its source,
checks existence and GitHub-style heading anchors, and checks strict UTF-8, no CR,
no trailing whitespace and exactly one final newline. The new current section is
checked separately so historical handoffs outside M2 are not silently rewritten.
Preservation checks actual writes against the six paths above and preflight Git
state, and compares index/HEAD exactly. It does not attest to an unavailable
whole-tree byte comparison. Whitespace tooling is not modified.
The gate rerun uses TEMP/TMP only in the verification subprocess, pointing to an
invocation-owned temporary directory inside the writable workspace; it changes no
persistent environment setting. Temporary objects remain outside the source Git
object store/index and are removed after verifying their exact workspace parent.

### Outcomes & Retrospective

Milestone M2 documentation is authored, independently verified PASS (review r02),
and officially human-accepted: MILESTONE M2 COMPLETE.
Exact index/HEAD preservation is verified; the full-tree raw-byte baseline limitation
above is retained. No source/test or database/storage migration applies; no rollback
operation is needed. Existing reviews/archives and accepted historical plan/report
contents remain retained. Next action: proceed with Milestone M3 operational execution
under the WP + IR model (`WP-GOV-01`, `WP-PUB-01`, `WP-4.2B-01`), each requiring separate
explicit grants and satisfied gates. Do not execute either WP, COMMIT-A or other M3
work without explicit authorization. **SECURITY HOLD ACTIVE.**
