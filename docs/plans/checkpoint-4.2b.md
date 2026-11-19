# Checkpoint 4.2B — Optional source preprocessing

## HD-03 — P0 local checkpoint closure — 2026-11-19

[HD-03](../adr/0005-hd03-p0-mvp-human-acceptance.md) closes WP-01 and the local P0 scope of Checkpoint 4.2B after the
consolidated review **PASS WITH NON-BLOCKING NOTES**. The
[WP-01 live PostgreSQL receipts](../verification-evidence/WP-01/db-integration/README.md)
and [WP-05 terminal qualification](checkpoint-wp05-hardening-demo-report.md#15-verification-results--review-status)
supersede the initial DB-target stop below for the accepted P0 delivery.
The [canonical taskboard](checkpoint-4.2b-tasks.md#hd-03--p0-mvp-human-acceptance--2026-11-19) records
the standalone runner evidence limitation and the Cloud/Linux deferrals.

## HD-01 — P0 Deadline Rebaseline and WP-01 Execution — 2026-11-18

Under Maintainer Decision `HD-01 — P0 Deadline Rebaseline` (2026-11-18,
[ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md), and
[WP-01](../work-packages/product-4.2b/WP-01.md)):

- **`LocalArtifactStore` official P0 adoption:** `src/ai_lifecycle/infrastructure/local_artifact_store.py`
  implements `ArtifactStore` (`put`/`get`/`exists`/`verify` across `datasets`, `prepared`, `models`,
  `evaluations`, `plugins`) and 4.2B Q1/D1 controlled preprocessing staging & exclusive sealed local
  publication (`allocate_preprocessing_staging`, `publish_prepared_artifact`), reusing S1's byte-pinned
  `artifact_store.py` helpers unchanged (`M3-011`).
- **Scope deferrals (`DEFERRED / Future Work`):** `M3-005` (S3 Linux-native primitives), Linux/ext4
  qualification (`Gates B/C`), and Cloud `Gates B/C` are formally deferred post-P0; all accepted offline
  deliverables (`M3-003`, `M3-004`, `M3-006`–`M3-010`) and `ADR 0002` remain intact as R&D evidence.
- **M4 architecture resolution:** Adopts **R1 Option 2** (`PreprocessingInvalidConfigurationOutcome`
  with anti-bypass `LifecycleConfig` validator in `src/ai_lifecycle/workflow/preprocessing.py`) and closes
  `NOTE-M4-PLAN-03` via Tx1 lookup error mapping (`workflow`-only `FAILED` when FK missing; atomic
  `CREATED -> FAILED` once both FKs exist), detached `ArtifactStoreError -> PREPARATION_FAILED`, and
  Session-free `verify_capability_snapshot` exported in `src/ai_lifecycle/plugin_management/__init__.py`.
- **Execution & DB trust boundary:** `LocalArtifactStore` (`M3-011`), `M3-002` (P0 local rollup),
  `M4-001`, `LocalPreprocessingDemoPlugin`, `verify_capability_snapshot`, `SourcePreprocessingCoordinator`
  (`M4-004`), and `tests/integration/test_source_preprocessing.py` are implemented and verified against
  static checks and DB-independent suites. Live PostgreSQL integration verification (`M4-003` / `M5-001`)
  is stopped cleanly at the `Database target safety` trust boundary pending explicit maintainer permission
  for a dedicated test database target (e.g. `localhost:55432/ai_lifecycle_m2_test`).
- **SECURITY HOLD ACTIVE:** No remote push, cloud access, or publication occurred.

## M4-001 — Planning-only supplement adopted

The maintainer adopted the [planning-only supplement](#m4-001-planning-only-admission-supplement)
on 2026-11-12 (Asia/Bangkok) for the exact four subjects and notes in
[Independent Plan Review r01](../reviews/4.2b-M4-001/m4-001-planning-supplement-2026-11-12-r01.md).
The [canonical adoption ledger](checkpoint-4.2b-tasks.md#planning-only-human-adoption-for-m4-001)
links the retained review bytes. The original supplement below records
review-time status.

**R1 Option 2 is the preferred design direction.** The additive stage response
variant would report a committed Workflow-only technical failure while
preserving the strict M1 outcome and historical Workflow snapshot. Carry
forward the NOTE-M4-PLAN-02 guard for the later decision. The variant must
require genuinely invalid LifecycleConfig and committed FAILED/PREPROCESSING
evidence with the approved context-invalid code. The exact signature,
discriminator and validation rules await the M4-001 architecture decision.

**NOTE-M4-PLAN-03 remains open** for the coordinator specification and
M4-002 atomic decomposition.

- Decide the Tx1 failure classification and exact failure codes for blank
  manifest references and disabled, invalid or missing-capability registrations.
  Define when only Workflow fails and when a CREATED operation can also fail.
- Decide which M3 staging errors propagate and which classify as
  PREPARATION_FAILED on the CREATED attempt. Cover
  `UnsupportedPublicationPlatform` and `PublicationStorageFailure`.
- Specify the public Plugin Management verifier export and entry revalidation,
  including the `verify_capability_snapshot` export and
  `PluginCapabilityVerificationInput.model_validate(command)` at entry.
  Specify resolved identity and `PreprocessingCapability` handle checks and
  fresh independent Sessions across Tx1–Tx3.

NOTE-M4-PLAN-01 retains the M3-002 gate. NOTE-M4-PLAN-04 records isolated
review QA provenance and requires no remediation. Pre-adoption verification
matched all four live documents byte for byte to the retained archive and
confirmed the review-time Git index. Governance preflight PASS / exit 0
with 76 snapshots and five historical warnings. Adoption closes planning only.
M4-001 remains TODO and unselected. Canonical M4-001 work requires
M3-002 DONE and a specific grant. SECURITY HOLD ACTIVE.

## M4-001 Planning-Only Admission Supplement

### Planning scope and P1

The 2026-11-12 maintainer instruction authorizes a documentation-only
supplement for [4.2B M4-001](checkpoint-4.2b-tasks.md#m4-001--resolve-reporting-boundary-and-approve-coordinator-task-design).
The deliverable is one reviewable proposal for the reporting decision and
coordinator planning gates. [P1](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary)
and the [Definition of Ready](../agent/task_execution_contract.md#definition-of-ready)
apply to the operation being considered. This authoring pass covers one
supplement and stops at **Independent Plan Review** or a mandatory blocker.
There are no selected executable children or parallel lanes. The authority
and exact review subject are recorded in the
[taskboard ledger](checkpoint-4.2b-tasks.md#planning-only-supplement-scope-for-m4-001).

| P1 / readiness element | Planning disposition |
| --- | --- |
| Outcome | Explain the R1 reporting gap, candidate boundaries, and evidence required to resume canonical M4 planning. |
| Requirements | Use the [R1 observation](#external-major-r1--configuration-consistency-remediation), [accepted transaction design](#failure-handling-state-guards-transactions-and-recovery), [M4 scope](#m4--workflow-preprocessing-coordination-pending), and [module ownership](../module-interface-design.md#64-workflow-module-ownership). |
| Boundary | Additive documentation in this ExecPlan, its taskboard ledger, `docs/current.md` and `docs/agent/current_stage.md`. The grant excludes source, tests, migrations, cloud, DB, Git recording and publication. |
| Invariants | Preserve historical snapshots, strict outcome validation, exact pins, existing owners, and committed evidence. Preserve the direct M2-008 and M3-002 dependencies. |
| Preconditions and authority | The current instruction covers authoring and offline QA. [M2-008](checkpoint-4.2b-tasks.md#m2-008--persistence-review-verification-and-milestone-handoff) is DONE. [M3-002](checkpoint-4.2b-tasks.md#m3-002--artifactstore-implementation-and-acceptance-placeholder) is TODO and continues to block canonical M4 execution. Implementation admission is blocked. |
| Acceptance | The four-document subject must state the open reporting decision, future proof and gate order, preserve all canonical states and dependencies, and make the Independent Plan Review stop unambiguous. |
| Verification | Offline Planning QA, governance integrity and Git preservation postflight. Correct ordinary issues in the four-document candidate before the review stop. A failed required check or a scope conflict blocks handoff. |
| Review and completion | A distinct reviewer examines the exact four documents. Human Adoption of the supplement is a separate gate. Any later canonical work needs its own satisfied dependencies and authority. |

### Impact and conflict analysis

The latest repository handoff closes [M3-008](checkpoint-4.2b-tasks.md#m3-008-human-acceptance)
for its test-only offline fixture. It leaves real-host B05 and Cloud Gates B/C
unsatisfied. Accepted offline M3 slices provide component evidence. M3-002
still requires its own real publication proof and explicit Product M3 acceptance.
No synthetic descriptor, replay fixture, Cloud Gate A decision or offline slice
supplies that proof. Product M3 remains BLOCKED / NOT APPROVED.

Workflow owns stage entry and failure reporting. Dataset owns operation and
artifact evidence. Plugin Management owns the exact release verifier. The
[existing outcome contract](../../src/ai_lifecycle/workflow/preprocessing_contracts.py)
revalidates the config in its Workflow snapshot. The
[regression](../../tests/unit/test_preprocessing_contracts.py) demonstrates that
malformed historical JSON survives a WorkflowSnapshot round-trip while outcome
validation rejects it. The
[existing resolver](../../src/ai_lifecycle/plugin_management/resolver.py) uses
a Session-backed lookup before validating and loading the release. Future
coordination needs the planned additive Session-free verifier within Plugin
Management. Existing resolver callers keep their contract.

The baseline is `main` at `ed130e05f63c0e278f1f022c5aa1ae82c274adda`, with an
empty staged diff and pre-existing tracked and untracked work. The four subject
documents already contain earlier handoffs. The supplement adds text at bounded
insertion points and refreshes the two derived source hashes. Prior review
records, snapshots, acceptance evidence and other work are protected. The postflight
checks the index and existing path contents.

### Reporting decision for later M4-001

After role, ownership, IN_PROGRESS and committed valid evidence checks, the
accepted Tx1 design permits a Workflow-only PREPROCESSING technical failure
for malformed historical configuration. This branch creates no operation,
artifact or plugin call and has no known `preprocessing_required` value.
A public report can describe a durable failure only after an acknowledged
commit or exact durable evidence establishing the result after ambiguity.
Authorization, stale context and missing or negative validation evidence
retain their existing rejection behavior. Preserve the historical payload and
use sanitized stage, code and message diagnostics.

Evaluate two candidate boundaries in the later design review. One candidate
is a typed technical error from the stage call after commit, with the
committed Workflow snapshot available through its existing read path. Review
how callers distinguish persisted failure from a conflict, persistence error
or ambiguous commit. Another candidate is an explicitly approved additive
stage response variant carrying the committed Workflow-only failure. Review
its compatibility and its separation from the strict
`PreprocessingExecutionOutcome`. The choice and public contract require a
separate architecture decision. Existing snapshots, outcome shape and R1
validation remain in force for both candidates. Valid `None` still disables
preprocessing and a valid empty object still enables it.

### Evidence for the later coordinator design

| Boundary | Future acceptance evidence |
| --- | --- |
| Tx1 entry | Role, initiating owner, IN_PROGRESS and the committed valid ValidationResult gate both enabled and disabled paths. Disabled creates no operation and resolves no capability. Eligible malformed config preserves the original snapshot and records only the Workflow technical failure. Cover rejection and rollback cases. |
| Detached preparation | Public Plugin Management verification takes a detached exact registration snapshot and returns the exact PREPROCESSING handle. Demonstrate that hashing, loading and staging run after the creation transaction closes. Preserve the existing resolver entry point and requested versus applied config. |
| Tx2 admission | Workflow-before-operation locks and fresh reads compare exact validation, source, plugin, operation and config context against the detached basis. Recheck release eligibility. Cover changed pins, disable races and competing admission. Only this request's acknowledged RUNNING commit permits invocation. Rollback or ambiguity dispatches zero calls. |
| Outside transactions | Use the assigned output target and accepted M3 real-byte publication boundary. Show that resolution, invocation and artifact I/O have no coordinator transaction or row lock. Failed or unsupported publication prevents completion even with a well-formed descriptor. |
| Tx3 and failure | Recheck the admitted context and exact producer. Commit the artifact and SUCCEEDED atomically through Dataset after real publication. A classified execution failure uses the guarded Workflow and operation failure path with no official artifact. Cover stale completion, rollback, lost acknowledgment, preserved orphans and propagation of persistence errors and termination. |
| Compatibility and ownership | Cover historical JSON round-trip, strict outcome/config matching, safe diagnostics, public cross-module calls and preserved validation behavior. No migration is proposed in this supplement. A later schema proposal would need separate scope and review. |

The future verification plan must identify concrete unit, contract,
architecture and integration checks for those rows and exact target permissions
before execution. Real publication and DB integration evidence remain later
scoped operations. The existing [verification matrix](#unit-integration-contract-and-architecture-test-strategy)
provides the starting coverage.

### Progress and decision log

- [x] Resolve the canonical task, dependencies and planning scope.
- [x] Draft the reporting candidates, impact analysis and future proof.
- [ ] Independent Plan Review of the four-document subject.
- [ ] Separate Human Adoption of the reviewed supplement.

The current grant applies only to drafting and verifying this proposal. No
new task IDs or state transitions are proposed here. The latest handoff records an offline fixture closure. Its historical review
and acceptance apply to that fixture. The R1 reporting decision remains open.

### Outcomes and handoff

First complete the Independent Plan Review and separate Human Adoption of
this supplement. Before canonical M4-001 work resumes, require M3-002 DONE
with accepted Product M3 capability evidence, then confirm the specific
M4-001 grant. Before M4 implementation, require the approved reporting
decision and canonical atomic mapping, a separate implementation grant and
fresh per-child P1 admission. M4-002 and M4-003 remain future gates. No task
is selected. **SECURITY HOLD ACTIVE.**

### Planning QA and postflight

<!-- m4-001-planning-qa:start -->
2026-11-12 (Asia/Bangkok)

- Governance preflight **PASS / exit 0** from
  `python scripts/check_agent_state.py` with 75 snapshots and five historical
  warnings. Repeat governance on the final four-document review subject.
- Planning QA **PASS / exit 0** for UTF-8, 23 local links and anchors,
  eight planning readiness elements, six future evidence rows, all 28
  canonical task headings, statuses, dependencies and selection, and the
  derived source bindings. Scoped `git diff --check -- <four paths>` and
  `git diff --cached --check` passed with no diagnostics.
- Preservation **PASS / exit 0** for 2,632 protected tracked or nonignored
  paths, pre-existing subject text, HEAD, index and Git config. Index SHA-256
  `8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96`.
- Product tests and runtime verification **SKIPPED** for this documentation
  scope. Independent Plan Review and Human Adoption are pending.
<!-- m4-001-planning-qa:end -->

## WP-4.2B-02 — S2 acceptance and closure — 2026-11-08

The [maintainer accepted S2](checkpoint-4.2b-tasks.md#wp-42b-02-s2-human-acceptance--received-2026-11-08)
under independent implementation review [r02](../reviews/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.md) and all four notes.
**M3-004 DONE. WP-4.2B-02 closed for Category W/offline.**
See the [S2 ExecPlan closure](checkpoint-4.2b-s2.md#wp-42b-02-s2-human-acceptance--2026-11-08) for the archived
subject and postflight. Gates B/C remain NOT SATISFIED. Product M3 remains
NOT APPROVED. SECURITY HOLD ACTIVE.

## WP-4.2B-02 — S2 plan adoption — 2026-11-07

The [canonical decision](checkpoint-4.2b-tasks.md#wp-42b-02-human-adoption--received-2026-11-07)
adopts the reviewed S2 plan and mapping to M3-004. The [active ExecPlan](checkpoint-4.2b-s2.md#human-adoption-and-execution-status)
records P1 and subsequent offline verification. Gate A remains conditional.
Product M3 remains NOT APPROVED. SECURITY HOLD ACTIVE.

## WP-4.2B-02 — ArtifactStore S2 planning handoff — 2026-11-07

The [Work Package spec](../work-packages/product-4.2b/WP-4.2B-02.md),
[proposed M3-004 mapping and conditional grant](checkpoint-4.2b-tasks.md#wp-42b-02--s2-planning-and-conditional-implementation-grant--received-2026-11-07)
and [S2 ExecPlan](checkpoint-4.2b-s2.md) describe offline eligibility and
synthetic sequencing under the accepted M3-001 decomposition. Stop for
independent plan review and human adoption before P1 implementation admission.
S1 remains DONE. Product M3 remains NOT APPROVED. SECURITY HOLD ACTIVE.

## WP-4.2B-M3-S1-UNBLOCK — 2026-11-07

[Maintainer grant](checkpoint-4.2b-tasks.md#wp-42b-m3-s1-unblock-authorization--received-2026-11-07)
and [adopted S1 specification](../work-packages/product-4.2b/WP-4.2B-01.md)
govern this single-child package. M3-001 is DONE. The package resolves the
specific typing blocker for M3-003 S1 on the existing Windows Python 3.12
environment. The target is the existing lexical parser, exact assigned-identity
check and narrow typed error. Permitted source changes are limited to a necessary
typing correction within the two S1 files. The architecture test is read/execute
only. M3-002, S2–S8, DB, storage qualification and publication are excluded.

**Impact & Conflict Analysis.** Startup was `main` at
`ed130e05f63c0e278f1f022c5aa1ae82c274adda`, with an empty staged diff and
two modified tracked docs plus 1,118 untracked paths. Preserve unrelated
work, the existing current.md bytes and A–D evidence. The bounded grant addresses
the spent retry and does not invoke the Phase 1A Linux design. Q1, ownership,
public contracts, transactions and lifecycle transitions are unaffected. All three
frozen M3-001/P0–P16/C1–C4 sections match their accepted hashes. Of the 85
historical M2 Python pins, 76 still match and nine match later committed HEAD
bytes instead. The runner likewise has later committed changes. The current
S1 test matches the [reviewed GOV-TYP repair](canonical-mypy-baseline.md),
which supersedes the historical S1 test fingerprint for this baseline.

**Gate map.** Reproduce once with the previous cache argument and a traceback.
Run strict mypy on the same source with the project config and import scope,
then the S1 unit and protected import-boundary suites, scoped Ruff lint/format,
Git whitespace, governance and fingerprint/documentation QA. For the mandatory
worktree whitespace check, the mixed checkout exceeds the input budget. Use the
unchanged policy against the admitted isolated candidate with exact subject
and review dependencies. At a mandatory remaining failure, preserve evidence
and stop. After fresh required checks pass, hand off the identified S1 subject
and verification together at READY_FOR_REVIEW for Independent Review. Human
acceptance and Git recording are separate gates. SECURITY HOLD ACTIVE.

### Diagnosis and application checks

The historical command with `--cache-dir NUL`, repeated with `--show-traceback`,
reproduced `INTERNAL ERROR` on compiled mypy 2.4.0, process exit 2. The stack
terminated in `mypy.metastore` at `os.makedirs` with `FileNotFoundError` /
WinError 3 for `NUL\3.12`, before source analysis. The corrected invocation uses
`--config-file pyproject.toml --follow-imports=skip --no-incremental --cache-dir`
with a fresh ordinary temporary directory. This keeps the checker, strictness and
source scope and returned exit 0 with `Success: no issues found in 1 source file`.
No S1 source or test edits were necessary.

Using the existing `.venv/Scripts/python.exe -B`, the offline pytest run for
`tests/unit/test_artifact_store_references.py` and
`tests/architecture/test_import_boundaries.py`, with
`-p no:anyio -p no:pytest_cov -p no:cacheprovider -q --tb=short`, passed 190 tests
in 1.57s, exit 0. Ruff `check --no-cache` and `format --check --no-cache` on the
two S1 paths both returned 0. Full `verify.ps1`, integration, DB and native/storage
qualification are outside the S1 verification route.

A controlled diagnostic kept `--show-traceback` and the rest of the
reproduction command fixed and replaced only `NUL` with a fresh directory.
Mypy returned exit 0 and reported no issues in one source file.

### Offline QA and review handoff

The primary checkout's worktree policy reported gate exit 2, candidate input
budget exceeded, with raw Git exit 0. Cached policy passed (exit 0).
The authorized standalone candidate retained the same HEAD/tree and index
entries, all tracked inputs, and every live review record/archive and plan.
It omitted only unrelated untracked verification-evidence files and used the
same 256 MiB gate. The worktree gate and governance checker passed (exit 0)
on the isolated review subject. Exact path/byte inventory, omitted paths,
commands and gate logs are in the Codex task workspace
`01a1b580-2de0-7123-ba6a-89dbd3450ab5`, named `s1-overlay.json`,
`s1-review-subject.json`, `s1-gate-*` and `s1-postflight.json`. The overlay
contains 1490 paths. This scoped PASS applies to that candidate.

Review the existing S1 implementation and GOV-TYP-corrected tests together
with the diagnostic, exact Windows invocation and fresh checks. Source
SHA-256 `a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573`,
unit test `53645f4dd1f28fd6e60f32f7796d4ee1bfedf2513880d86e77c78572af37d147`,
and protected import-boundary test
`4116d753c09666b3c7d1c5ca8e0ab1522e6b6476387ff663a93b0850d6af10f8`.
The source and both test files are identical to startup and candidate bytes.
**READY_FOR_REVIEW.** The next operation is consolidated Independent Review.
The historical Linux design and qualification gates retain their own scope.

### S1 human acceptance and package closure — 2026-11-07

The maintainer accepted [Independent Review m3-003-s1-2026-11-07-r01](../reviews/4.2b-M3-003-S1/m3-003-s1-2026-11-07-r01.md)
with **PASS WITH NON-BLOCKING NOTES**, zero blocking findings and all four notes.
The [taskboard ledger](checkpoint-4.2b-tasks.md#m3-003-s1-human-acceptance--received-2026-11-07)
records the decision for the [retained seven-file subject](../review-snapshots/4.2b-M3-003-S1/m3-003-s1-2026-11-07-r01.json).

- NOTE-S1-01 records the Windows mypy cache-path failure and the successful ordinary temporary cache invocation.
- NOTE-S1-02 records the primary checkout's QA budget limit and the successful isolated-candidate check under the existing gate.
- NOTE-S1-03 confines acceptance to pure S1 lexical validation and typed errors.
- NOTE-S1-04 records the protected architecture test as read/execute-only and all seven checks passing.

**M3-003 S1 DONE. WP-4.2B-M3-S1-UNBLOCK closed.** This records acceptance
of the archived bytes and review. The current handoff retains the earlier
review-recording entry and reviewed payload. The three S1 Python files and the
frozen P0–P16, C1–C4 and M3-001 planning sections remain pinned. The Windows
typing and offline checks above are evidence from the unblock and review runs.
Acceptance recording uses `python -B scripts/check_agent_state.py --json`
for the mandatory governance postflight.

Receipt identity clarification: the hash `4ad708d01eb42752e5b42a2ae3d7cf8e7654f48c330af71a46a50c1f695a4bf5`
cited next to `s1-postflight.json` in the immutable review narrative identifies
`s1-review-subject.json`. The postflight receipt carries this value as
`candidate_review_subject_sha256`. The review binding and archived subjects
remain authoritative for the accepted bytes.

STOP at S1 closure. M3-002 remains TODO, Product M3 remains BLOCKED / NOT APPROVED
and Gates B/C remain NOT SATISFIED. S2–S8 require separate authority.
SECURITY HOLD ACTIVE.

## Current provenance reconciliation -- 2026-10-28

Canonical Git root `8d0a4571496e4c945e430abc1220984853463d70` already exists;
later local commits reach `main` / `e987e6b810e187f143912cd80562c349635c4501`
at this PUB-003 preflight. The index is empty; the mixed working tree contains
protected uncommitted work. See the [current handoff](../current.md#pub-003-implementation-handoff--2026-10-28).

All dated sections below retain evidence of their recorded snapshots. The
2026-10-13 uncommitted/future-root candidate wording is historical. The
2026-10-16 approval-recording edits were subsequently committed at
`4e143bb214953c659ecf931aa96f64f20ced80c1`; their unstaged/STOP wording describes
that recording operation. Phase 1A design acceptance covers its identified scope.
M1/M2 APPROVED, 4.2B IN_PROGRESS / NOT YET APPROVED, M3-003 S1 BLOCKED with its
typing retry spent, Q2 Gate A conditional, Gates B/C NOT SATISFIED and S2-S8
unauthorized remain as the [canonical board](checkpoint-4.2b-tasks.md#current-selection-and-milestone-rollup)
records. This reconciliation supplies no new product verification, acceptance,
Linux typing PASS or delivery/dispatch grant. **SECURITY HOLD ACTIVE.**

## Phase 1A design acceptance — 2026-10-16

The maintainer explicitly approved the reviewed Phase 1A workflow **design only**
following the current chat's **PASS WITH NON-BLOCKING NOTES** verdict. The direct
instruction and bounded acceptance are recorded once in the
[canonical authorization ledger](checkpoint-4.2b-tasks.md#phase-1a-design-acceptance--received-2026-10-16).
Reviewed baseline: `main` / `d3d91fad9df67708d42dca65c01b9d938070db6d`, clean
worktree/index, no configured remotes. Workflow raw SHA-256:
`2e4e3f955582f32b922384a49a26e5c95fefe75ac42af7c0437f3aedf563b2b1`.
S1, pyproject.toml and uv.lock matched the workflow's fixed hashes; none is edited.

The review executed governance integrity, YAML/duplicate-key and two embedded
Python AST checks, source/config/lock identity checks and Git whitespace checks:
PASS. Python AST parsing did not execute the embedded workflow blocks. The first
YAML attempt lacked PyYAML in the default interpreter; the existing `.venv`
interpreter supplied PyYAML 6.0.3 and the repeat passed without installation.
These are the preceding review's checks, not new CI/typing results from recording
this decision. Actionlint was unavailable; Bash/GitHub runtime, Linux dependency
sync and mypy remain NOT RUN. The chat report is the review evidence; no separate
repository review record is claimed.

Accepted observations PH1A-N1–N3 remain: the 2026-10-12 dirty/master baseline is
historical (current reviewed bytes are committed); Linux runtime success and the
old mypy INTERNAL ERROR cause are unverified; `--follow-imports=skip` provides
only scoped S1 evidence. This entry supersedes older pending-design-review/next-
review wording below, while preserving the historical authoring/check evidence.

- [x] Human acceptance of the identified Phase 1A design received and recorded.
- [ ] Delivery/remote/push and CI/manual dispatch: expressly excluded, NOT RUN.
- [ ] Linux typing PASS and independent S1 review/human acceptance: still pending.

Approval-recording QA (2026-10-16): `python scripts/check_agent_state.py`,
`git diff --check` and `git diff --cached --check` PASS / exit 0. Read-only
Python `-B` stdin QA PASS / exit 0: four-file scope, UTF-8/newlines/fences,
seven added local links/anchors, preserved historical tails and 140 other tracked
files byte-identical; HEAD/index unchanged. Existing LEGACY_FORMAT and
SUPPLEMENTAL_PATCH checker warnings remain; no new review record or product-state
advance. The derived pointer's two source hashes were refreshed for this canonical
decision. Application/full runner, DB, network and CI: SKIPPED by recording scope.
Edits remain unstaged; no commit is authorized.

STOP after evidence recording. **SECURITY HOLD ACTIVE**; future delivery requires
satisfied security gates plus explicit repository/manifest/revision/Git scope,
then separately authorized manual dispatch. M3-003 BLOCKED, M3-002 TODO,
M1/M2 APPROVED, Gate A conditional, Gates B/C NOT SATISFIED and S2–S8 unauthorized
remain unchanged. No checkpoint advancement or implementation is authorized.

## Candidate context and supersession — 2026-10-13

This uncommitted clean publication candidate carries historical development
evidence; legacy SHA references are not ancestry of a future root commit.
Older summaries labelled Latest, including the M3 milestone and Review and
approval gates sections, describe earlier observations. For the resolved S1
test/format findings, use the [subsequent remediation record](#m3-003-test-only-remediation-and-verification--2026-10-12)
and [canonical taskboard handoff](checkpoint-4.2b-tasks.md#current-selection-and-milestone-rollup).
The later recorded result is 190 scoped pytest cases and Ruff PASS, with mypy
INTERNAL ERROR; those checks were not rerun by H4-R. M3-003 remains BLOCKED,
M3-001 DONE, M3-002 TODO, Gate A conditional and Gates B/C NOT SATISFIED.

H4-R is a candidate-only test-target guard and publication-context correction.
Changed test-file bytes require new candidate review; accepted M1/M2 manifest
entries and frozen Q2/M3 sections below remain historical and unchanged.
No milestone acceptance, database access, CI execution or Git write is granted.

## Phase 1A — Linux S1 typing workflow draft — 2026-10-12

Historical authoring status (2026-10-12): **draft authored; static review only;
human draft review PENDING**. The [2026-10-16 design acceptance](#phase-1a-design-acceptance--2026-10-16)
above supersedes that review gate only; delivery/execution remain unauthorized.
[Canonical combined acceptance/authoring grant](checkpoint-4.2b-tasks.md#ci-direction-acceptance-and-phase-1a-authoring-grant--received-2026-10-12)
is recorded once in the taskboard. This is a bounded CI authoring handoff,
not a new canonical implementation task or a typing result. M3-003 **BLOCKED**,
M3-001 DONE, M3-002 TODO; M1/M2 APPROVED, Gate A APPROVED — CONDITIONAL,
B/C NOT SATISFIED, checkpoint IN_PROGRESS / NOT YET APPROVED unchanged.

### Reconciled baseline and protected scope

Observed master / 1dda49138d46a8722284f09bf9f3560de55fee68, empty index,
25 existing dirty paths, no .github directory or configured Git remote.
Existing Windows Python 3.12.10 and installed mypy 2.4.0 metadata confirmed
without invoking the analyzer. pyproject.toml requires >=3.12,<3.13;
.python-version is 3.12. Strict mypy is enabled without plugins. uv.lock
version 1 / revision 5 pins mypy 2.4.0, pytest 9.1.1 and Ruff 0.16.10.
S1 raw SHA-256 matches the authorized identity below. Accepted 85 Python
fingerprints, corrected runner, Q2 protocol/appendix and M3 plan matched.
All existing edits protected except the three explicitly editable handoff docs.
No artifact-root contents inspected.

Created only [the workflow draft](../../.github/workflows/ci.yml), plus narrow
updates to this ExecPlan, checkpoint-4.2b-tasks.md and docs/current.md. Roadmap
derived states still agree on M3 BLOCKED/B/C unsatisfied; no edit needed.
execution-workflow.md, architecture/ADRs, source/tests/configuration/migrations
and accepted/historical evidence remain protected.

### Reviewed pins and proposed execution flow

Official upstream release-to-commit links and pinned action.yml definitions were
reviewed read-only on 2026-10-12 before authoring. No action was executed.

| Action | Reviewed release | Immutable commit used |
| --- | --- | --- |
| actions/checkout | [v5.0.0](https://github.com/actions/checkout/releases/tag/v5.0.0) | [08c6903cd8c0fde910a37f88322edcfb5dd907a8](https://github.com/actions/checkout/commit/08c6903cd8c0fde910a37f88322edcfb5dd907a8) |
| actions/setup-python | [v6.0.0](https://github.com/actions/setup-python/releases/tag/v6.0.0) | [e797f83bcb11b83ae66e0230d6156d7c80228e7c](https://github.com/actions/setup-python/commit/e797f83bcb11b83ae66e0230d6156d7c80228e7c) |
| astral-sh/setup-uv | [v9.0.0](https://github.com/astral-sh/setup-uv/releases/tag/v9.0.0) | [c771a70e6277c0a99b617c7a806ffedaca235ff9](https://github.com/astral-sh/setup-uv/commit/c771a70e6277c0a99b617c7a806ffedaca235ff9) |

Select Python **3.12.10**, uv **0.12.0**, locked mypy **2.4.0**. uv is a
specific reviewed [release](https://github.com/astral-sh/uv/releases/tag/0.12.0),
not latest. Its [version-1 lock reader](https://github.com/astral-sh/uv/blob/0.12.0/crates/uv-resolver/src/lock/mod.rs)
documents forward-compatible revisions (newer fields may be ignored). The
existing revision-5 lock retains package/declaration/dev metadata and pinned
edges; selecting this reader is a format-compatibility assessment, not an executed
Linux sync result. The future --locked invocation must reject stale/incompatible
lock state; no regeneration/fallback is allowed. Actual lock synchronization and
Linux package availability remain **NOT RUN** until separately authorized CI.
The [uv sync semantics](https://docs.astral.sh/uv/concepts/projects/sync/)
and [CLI options](https://docs.astral.sh/uv/reference/cli/) were reviewed:
--locked checks without updating the lock; --dev selects the existing dev group;
--no-install-project skips the root package build/install while retaining its
dependencies. The existing mypy_path=src resolves the target without installing
application code. --no-sync prevents implicit sync during the subsequent commands.

One job: ubuntu-24.04, 15-minute timeout, bash, no matrix/concurrency/services.
workflow_dispatch only, contents: read; checkout exact github.sha with credentials
not persisted. No action caches: setup-python cache omitted, setup-uv enable/
restore/save/cache-python explicitly false. No external secrets or write scopes.
Pinned Node-24 actions require a compatible hosted runner; runtime availability
is not established by this static review.

Order: checkout -> setup Python -> identity/config guard -> setup uv -> locked
dependency sync -> actual Python/mypy/uv identity check -> scoped mypy. Python
downloads are disabled for uv; sync selects setup-python's absolute interpreter.
The guard logs GITHUB_SHA, actual checkout HEAD and observed raw S1 SHA-256, then
fails on revision mismatch or absent/different source before synchronization or
mypy. Expected digest is fixed to:

`a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573`

It also logs pyproject/lock digests and rejects lost strict mode, changed typing
Python version or added plugins. This interim source pin requires an authorized
update for future S1 changes; current uncommitted source is absent from HEAD and
cannot supply CI evidence until a reviewed delivery preserves these exact bytes.

The proposed Linux invocation is exactly:

```bash
uv run --no-sync python -B -m mypy --show-traceback --follow-imports=skip --cache-dir "$S1_CACHE" src/ai_lifecycle/infrastructure/artifact_store.py
```

mktemp -d creates S1_CACHE exclusively under RUNNER_TEMP; creation failure fails
the step. No NUL/repository cache or cache sharing. GitHub job logs retain stdout,
stderr/traceback and tool/revision/digest identity. The shell captures a failing
mypy status immediately, prints it and exits with that exact nonzero code;
there is no retry, continue-on-error, success masking or artifact upload. The
scoped import-following exception does not change project-wide typing policy.

### Static QA and review limits

- [x] Draft authored within one Linux S1 job and permitted three-doc scope.
- [x] Static YAML, scope/security, documentation and Git integrity QA PASS /
  exit 0 on 2026-10-12 using existing Python -B stdin validators; no workflow
  step, analyzer or embedded Python block was executed.
- [ ] Human draft review and exact GitHub/delivery manifest approval PENDING.
- [ ] Git delivery and manual CI execution NOT AUTHORIZED / NOT RUN.

Executed read-only QA: existing **PyYAML 6.0.3 SafeLoader** parses the quoted
on key correctly; duplicate-key detection and exact workflow/job/step keys,
two whitelisted GitHub expressions and their setup-python output reference
PASS. Confirmed one manual Linux S1 job, three immutable pins, version/config
guards before mypy, locked/no-project sync design, unique temporary cache and
explicit failing exit propagation. Both embedded Python blocks parse with ast
without execution. Static security/scope review found no blocking draft finding;
this is author self-review, not human approval or GitHub runtime validation.

New untracked YAML separately checked: UTF-8/no BOM, LF/no tabs/control characters,
no trailing whitespace, final newline PASS. Five execution docs have balanced
fences/clean text; **165 local file/section links resolve**, **23 ten-field acyclic
tasks: 16 DONE / 6 TODO / 1 BLOCKED**. No canonical record/dependency changed.
All **123 other inventoried non-artifact-root files byte-identical**, including
85 accepted Python files, S1 source/test, corrected runner, policy, workflow,
roadmap, config and migrations. Frozen P0–P16/C1–C4/M3 plan, both old S1 reports,
prior authorization ledger, all task records and historical current.md tail
match startup fingerprints. No artifact-root reads.

master / 1dda49138d46a8722284f09bf9f3560de55fee68 unchanged; empty index
byte-identical SHA-256
`93a003002bd94266e993dbe532ba34c71c4c1112e112706ed4a25131eeccdee6`.
All 25 pre-existing dirty paths preserved, plus only the new workflow = 26 paths;
no configured remote. git diff --check and git diff --cached --check **PASS /
exit 0**. Only new ci.yml and the three authorized execution docs changed.

**NOT RUN:** actionlint (unavailable), Bash parser (the discovered bash.exe is a
Windows WSL entry point; no Linux environment launched), GitHub service-side
validation, hosted-runner/action/tool provisioning, dependency sync, and CI/mypy
runtime checks. YAML/AST/manual control-flow review cannot prove action execution,
Linux package availability, lock synchronization or clean typing. Those remain
separately authorized future checks; no observed PASS is invented.

No local pytest/Ruff/mypy/full runner, dependency installation/sync, workflow run,
DB/Alembic, artifact-root/native/publication/storage qualification, provisioning,
security changes or Git writes performed. No Windows/test matrix, M4/M5 or S2–S8.
Future mypy PASS would establish scoped static typing for the pinned bytes only;
it cannot certify D1, Linux/ext4, B/C, Windows/NTFS or S1/M3 formal acceptance.

### Exact next human gate

STOP for draft review. Before any Git delivery, the maintainer must identify and
approve the GitHub repository, explicit file manifest preserving S1/config/lock
identity, target branch/revision and permitted Git operations. The baseline has
25 uncommitted paths and no remote; neither blanket staging nor repository setup
is implied. After approved delivery, separately authorize one manual dispatch
against the identified revision. GitHub's [manual dispatch requirements](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onworkflow_dispatch)
include the workflow being present on the default branch; reconcile that with
the delivery decision before any execution. Preserve the fixed source guard.
Record real CI logs/exit status before reconsidering the typing blocker; independent
S1 review/human acceptance remain separate. No automatic Phase 2 or implementation.

## M3-003 test-only remediation and verification — 2026-10-12

Scope: [bounded test-only grant](checkpoint-4.2b-tasks.md#m3-003-bounded-test-only-remediation-grant--received-2026-10-12).
Startup master / 1dda49138d46a8722284f09bf9f3560de55fee68; empty index,
25 pre-existing dirty paths. Both uploaded baseline hashes matched exactly.
M3-001 DONE, M3-003 BLOCKED, M3-002 TODO; M1/M2 APPROVED, Gate A APPROVED —
CONDITIONAL, B/C NOT SATISFIED and checkpoint IN_PROGRESS reconciled unchanged.

### Remediation and executed checks

Moved the restrictive builtins.__import__ patch after every OS monkeypatch,
immediately before exec. Reading/compilation remains outside the guard; only uuid
may be imported. All I/O guards, exact canonical/invalid/identity assertions and
module-set assertion remain intact. monkeypatch.context retains restoration on
normal exit and exceptions; installing the import hook last also restores it
first during context undo. No source correction. Installed formatter ran only:

```powershell
& .\.venv\Scripts\python.exe -B -m ruff format --no-cache tests/unit/test_artifact_store_references.py
```

PASS / exit 0: one file reformatted. Read-only AST comparison against the original
test with only the hook moved confirms that every other edit is layout only;
no assertion, case, guard or validation semantics changed.

Actual scoped commands after remediation, using existing Python 3.12.10:

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_artifact_store_references.py tests/architecture/test_import_boundaries.py -p no:anyio -p no:pytest_cov -p no:cacheprovider -q --tb=short

& .\.venv\Scripts\python.exe -B -m ruff check --no-cache src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py

& .\.venv\Scripts\python.exe -B -m ruff format --check --no-cache src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py

& .\.venv\Scripts\python.exe -B -m mypy --follow-imports=skip --cache-dir NUL src/ai_lifecycle/infrastructure/artifact_store.py
```

| Check | Observed result |
| --- | --- |
| Scoped pytest | PASS / exit 0: 190 passed in 0.93s; 183 S1 cases including the dynamic guard, seven unchanged architecture tests |
| Ruff lint | PASS / exit 0: All checks passed! |
| Ruff format check | PASS / exit 0: 2 files already formatted |
| Required mypy, single Python-module retry | BLOCKED / process exit 1: INTERNAL ERROR, version 2.4.0; no source typing diagnostics or success summary |
| Full runner/suite, DB/migrations, root/native/storage/qualification | SKIPPED / NOT RUN, outside this grant |

Read-only inspection confirmed existing interpreter, mypy module/launcher paths
and installed mypy 2.4.0 metadata; pytest entrypoints anyio/pytest_cov were disabled,
cacheprovider disabled, and the selected test trees have no DB conftest. Architecture
tests inspect source AST only. Historical M1/M2 passing records were read, not reused.

Exact current mypy diagnostic:

```text
error: INTERNAL ERROR -- Please try using mypy master on GitHub:
https://mypy.readthedocs.io/en/stable/common_issues.html#using-a-development-mypy-build
If this issue continues with mypy master, please report a bug at https://github.com/python/mypy/issues
version: 2.4.0
note: please use --show-traceback to print a traceback when reporting a bug
```

This differs from the historical Application Control DLL-import failure. The
current output does not establish that same cause, demonstrate a source typing
defect or prove successful analysis. No traceback/launcher retry, installation,
alternate checker, policy/environment change or workaround was attempted.

### Review, status and next gate

The previous MAJOR guard-setup and MINOR Ruff findings are resolved by executed
scoped checks. No remaining code finding observed within this test-only pass;
mandatory typing verification remains unresolved, not a clean typing result.
M3-003 stays BLOCKED; no READY_FOR_REVIEW/DONE transition or acceptance. M3-001
DONE/M3-002 TODO/M3 overall BLOCKED / NOT APPROVED unchanged; S2–S8 PENDING.
Independent technical review/human S1 acceptance remain pending. The maintainer
must decide how to diagnose/restore permitted mypy execution and explicitly
authorize the next bounded verification action. This single retry grant is spent.
STOP; no automatic S2.

Source SHA-256 unchanged:
`a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573`.
Remediated test SHA-256:
`916503cb280c95e67948a110d483c9eb46fc77cabe787e5861e6aad2c8fb670f`.
Accepted P0–P16/C1–C4 and M3 planning section hashes remain respectively
`e26f1218ca7e6da74bb564748c33b6c68db6f8b948e07ec1c0277f6dc1665ed7`,
`2cf9f6b9b095d77c88f6a4744af5a3c53d9d89e21c0d4a5ab3089b118093c49f`,
`4f19ec3a0a934abb2ff83b9e04501c31919342b98d9871efa1cfd63a08b0f6bf`.

### Remediation integrity QA

**PASS / exit 0**, read-only stdlib/Git QA on 2026-10-12, repeated after
final handoff update. Only the authorized unit test and three execution docs
changed; all **122 other inventoried non-artifact-root files byte-identical**,
including application source, all 85 accepted Python files, corrected runner,
architecture tests, workflow, roadmap, policy/configuration/migrations. No
artifact-root read. Accepted P0–P16/C1–C4/M3 planning and original S1 report hashes,
prior authorization ledger and historical current.md tail unchanged.

Five execution docs: valid UTF-8/no BOM/final newline, balanced fences, no trailing
whitespace/control characters; **159 local file/section links resolve**.
Exactly **23 ten-field acyclic tasks: 16 DONE / 6 TODO / 1 BLOCKED**, all dependency
lines unchanged. Initial QA task matcher included seven ledger headings (30);
restricted it to actual status-bearing task records, then reran PASS. No task
content was changed to satisfy that checker.

master / 1dda49138d46a8722284f09bf9f3560de55fee68 and all **25 dirty paths**
unchanged. Empty index byte-identical, SHA-256
`93a003002bd94266e993dbe532ba34c71c4c1112e112706ed4a25131eeccdee6`.
Both `git diff --check` and `git diff --cached --check` **PASS / exit 0**.
Test AST differs only by the authorized hook reorder; formatter layout changes
preserve all assertions/cases. Source and test hashes above verified again.
Corrected runner SHA-256 unchanged:
`e0481218e66e43a0e25e03678eb1be184f2f50f942038bb65ecdbb59e20e4b56`.

Earlier S1 evidence below is a preserved historical snapshot; its unresolved
guard/Ruff wording is superseded above. Read-only workflow/roadmap derived
snapshots are historical; current taskboard and this handoff take precedence.
Neither protected document was edited. Documentation QA does not clear mypy,
satisfy B/C, accept S1/M3 or authorize S2.

## M3-003 S1 execution and review handoff — 2026-10-12

Scope: [M3-001 plan acceptance and S1-only grant](checkpoint-4.2b-tasks.md#m3-001-plan-acceptance-and-s1-only-implementation-grant--received-2026-10-12).
Startup master/1dda49138d46a8722284f09bf9f3560de55fee68, empty index, 23 dirty
paths; accepted P0–P16/C1–C4 and 85 Python/runner fingerprints match. The accepted
M3 plan section hash is `4f19ec3a0a934abb2ff83b9e04501c31919342b98d9871efa1cfd63a08b0f6bf`; no pre-existing M3-003,
artifact_store.py or S1 unit file. Prior planning QA replay PASS / exit 0.

M3-001 BLOCKED -> TODO -> IN_PROGRESS -> DONE after actual human plan acceptance
and prerequisite/planning/documentation gate PASS / exit 0. Frozen plan/protocol/
appendix, A–N/eight packages/all 17 phases, 23 ten-field tasks, M1-004/Q2-003 DONE
and both Git whitespace checks confirmed before source work. M3-003 TODO ->
IN_PROGRESS after M3-001 DONE; no other canonical dependencies changed.
Editable code/test scope is exactly two new files; protected architecture test
may execute after inspection, with no source edit. S1-specific import/I/O assertions
will live in the new unit file. The frozen planning section's three-path proposal
is superseded only by the explicitly narrower grant.

Existing Domain ArtifactDescriptor is a generic plugin DTO; Dataset's private
_published_identity covers prepared grammar only and is not imported/copied.
Pure local validation will reuse documented Q1 rules, returning only ephemeral
UUID identities/None. No public DTO/backend/descriptor success or platform logic.
Only the ArtifactInvalid reference error category is needed; unsupported-operation
APIs and future platform/storage/ambiguity error classes are not implemented by S1.

Test preflight: architecture module imports only ast/Path and reads source under
src; no fixture or application import. Only tests/integration/conftest.py exists,
outside selected unit/architecture paths. Installed pytest entrypoints anyio and
pytest_cov will be disabled explicitly, cacheprovider disabled, Python -B used.
Scoped Ruff --no-cache and mypy --cache-dir NUL avoid persistent tool caches.
The full runner is excluded by the human grant despite the general verification
skill's full-delivery convention; no DB/static whole-project verification inferred.

### S1 implementation and verification evidence

**PARTIAL IMPLEMENTATION / VERIFICATION BLOCKED.** Only the two approved new
source/unit files were created. No further source change or runtime rerun followed
the unresolved required mypy environment blocker; work is preserved for bounded
review/remediation. This is not S1 technical readiness or acceptance.

Implemented private helpers:
- _parse_artifact_reference(reference): validates the exact paired
  staging/output.bin or prepared/artifact.bin grammar, ASCII spelling, seven
  slash-separated components and all three canonical UUIDs. Returns only
  ephemeral UUID identities, with no UUID-version/variant restriction.
- _require_artifact_reference(...): independently validates actual and expected
  full references, requires exact string equality plus Workflow/operation/
  candidate-or-publication UUID equality. Returns None only.
- _ArtifactReferenceInvalid(ValueError): one narrowly required internal
  ArtifactInvalid category for malformed/foreign references, with fixed messages.
  No unsupported-operation API exists, so no speculative platform/storage error
  hierarchy is implemented.

New deterministic units cover both canonical families, nil/max/non-v4 UUIDs,
foreign identities and exact expected equality, all UUID component positions,
malformed syntax/encoding/traversal/aliases, wrong types and protected source
import boundary. The runtime initialization/no-I/O guard test has a test-setup
defect: it installs the import restriction before monkeypatch.setattr has finished
its own inspect import. That test fails before executing the guarded module.
Move the restriction after guard setup under a future bounded remediation grant;
do not relax the application import boundary. No corrected runtime-guard PASS
claimed. Seven test-file line-length findings and formatter differences also
remain unremediated at this required stop. Production helper file has no reported
Ruff finding; its formatter check was already formatted.

Commands executed from repository root, existing Python 3.12.10; no installation,
dependency sync, DB fixture or full runner. Third-party pytest plugins anyio/
pytest_cov and cacheprovider disabled by command flags, Python -B used:

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_artifact_store_references.py tests/architecture/test_import_boundaries.py -p no:anyio -p no:pytest_cov -p no:cacheprovider -q --tb=short
& .\.venv\Scripts\python.exe -B -m ruff check --no-cache src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py
& .\.venv\Scripts\python.exe -B -m ruff format --check --no-cache src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py
& .\.venv\Scripts\python.exe -B -m mypy --follow-imports=skip --cache-dir NUL src/ai_lifecycle/infrastructure/artifact_store.py
& .\.venv\Scripts\mypy.exe --follow-imports=skip --cache-dir NUL src/ai_lifecycle/infrastructure/artifact_store.py
```

| Check | Actual result / exit |
| --- | --- |
| Scoped unit + protected architecture pytest | FAIL / 1: 189 passed, 1 failed, 1.20s. Failure: test_module_initialization_and_validation_perform_no_storage_or_foreign_imports, guard setup imported inspect; no guarded module execution. Seven unchanged architecture tests passed within the combined run; 182 other S1 cases passed. |
| Ruff lint, two approved files | FAIL / 1: seven E501 findings in test file (initial lines 45, 176, 184, 185, 198, 199, 231). No application-source lint finding. |
| Ruff format --check, two approved files | FAIL / 1: one test file would be reformatted, application helper already formatted. No autoformat performed. |
| Python -B -m mypy, implementation only | FAIL / 1 before source analysis: ImportError loading compiled internal module; Windows Application Control blocked the DLL. No typing diagnostics or PASS. |
| Existing mypy.exe, same implementation scope | FAIL / 1, same compiled-module Application Control error. This ordinary existing launcher was the only alternate tried; no policy, environment, package or loader workaround. |
| Full runner/suite, DB/migrations, native/storage/qualification or artifact-root operations | SKIPPED / NOT RUN by explicit grant. No S2–S8/M4/M5 execution. |

### S1 review and remaining gates

Separate self-review against Q1 and accepted architecture confirms the small
source boundary imports only uuid, defines only private lexical/error helpers,
uses complete equality without URI normalization, preserves canonical UUID
version/variant acceptance and exposes no public DTO/store/success API. Source
review identifies no storage/DB/native/config/plugin call. Syntax validation
does not establish D1 publication. Existing M1/M2 and architecture tests unchanged.

**BLOCKER:** required mypy cannot analyze source in the current existing
environment. **MAJOR technical-readiness finding:** required no-I/O guard test
fails in test setup; its intended dynamic evidence is absent. **MINOR:** seven
test-file line lengths and formatting differences. These are open verification/
test findings, not accepted-plan or architecture redesign findings. No independent
external technical review or human S1 acceptance claimed; source/self-review alone
cannot close the failed checks. M3-003 IN_PROGRESS -> BLOCKED, not READY_FOR_REVIEW
or DONE. M3-001 DONE for human-accepted planning/decomposition only; M3-002 TODO.

Next human decision: restore/identify an organizationally permitted existing
mypy execution environment without an agent security/package change, then issue
bounded S1 test-remediation/reverification authority for the same two paths.
Review/accept S1 only after required checks and independent technical review
succeed. S2–S8 PENDING; M3 overall BLOCKED / NOT APPROVED; checkpoint IN_PROGRESS.
Gate B/C NOT SATISFIED, Windows retained, deployment UNDECIDED. No real artifact
publication or official DB completion enabled.

The read-only execution-workflow.md current-gate snapshot still describes the
previous planning-only handoff/M3-001 BLOCKED. It is stale derived status prose,
not a policy conflict or authority source. Preserved per this grant; canonical
ledger/taskboard/current.md supersede that snapshot. Execution/status/resume rules
unchanged. Only the roadmap's derived current status is synchronized.

### S1 final documentation and Git integrity QA

**PASS / exit 0 for documentation/integrity only**, 2026-10-12, read-only stdlib
checks via existing Python -B and Git inspection, repeated after handoff sync.
This does not clear the failed S1 tests/Ruff or blocked mypy.

| Executed integrity check | Actual result |
| --- | --- |
| Scope / protected baseline | PASS: only four existing execution documents changed, plus exactly two approved new source/test files. All 121 other inventoried non-artifact-root files byte-identical, including protected architecture test, all 85 accepted Python fingerprints, runner, workflow, policy, configuration and prior code/tests/migrations. No artifact-root file read. |
| Frozen accepted content | PASS: exact P0–P16/C1–C4 hashes and accepted M3 plan section hash unchanged; previous ledger, research, accepted directions/Q1/Q2, M2 review/acceptance/failed-run records and historical current.md tail unchanged. |
| Authority and canonical tasks | PASS: one new combined plan-acceptance/S1 grant; exactly one M3-003 appended dependent on M3-001; 23 ten-field acyclic tasks (16 DONE / 6 TODO / 1 BLOCKED), every old dependency line unchanged. M3-001 DONE, M3-003 BLOCKED, M3-002 TODO; no readiness/acceptance or S2 authority inferred. |
| Markdown and references | PASS: five inspected execution docs valid UTF-8/no BOM/final newline/no trailing whitespace/control characters, balanced fences; 157 local file/section links resolve. |
| Static source inspection | PASS for boundary inspection only: new module imports uuid alone and declares only the two private helpers and one private error. No application import or runtime validation by this checker. Failed dynamic guard evidence remains open. |
| Git identity and whitespace | PASS: master / 1dda49138d46a8722284f09bf9f3560de55fee68; byte-identical empty index, all 23 previous dirty paths preserved plus two new allowed files (25 total). Both git diff --check and git diff --cached --check exit 0. |
| Workflow/roadmap | Workflow byte-identical; stale derived planning-only status explicitly reported. Only roadmap current status synchronized, no policy/dependency/architecture scope change. |
| Runtime and prohibited operations | NOT RUN by this QA; no additional tests/static app checks past blocker, no native/storage/root/DB/migrations, installs/security/environment operations, full runner or Git writes. |

Identified partial implementation contents (raw file SHA-256; not a verification
or human acceptance manifest):

| File | SHA-256 |
| --- | --- |
| [artifact_store.py](../../src/ai_lifecycle/infrastructure/artifact_store.py) | `a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573` |
| [test_artifact_store_references.py](../../tests/unit/test_artifact_store_references.py) | `2f2256faa1766a6792e17abd00e1703f3a4502ab6bbf62c7d4a90618fa95bf57` |

Initial combined integrity command exceeded the Windows command-line limit before
process creation; splitting protected fingerprints from document checks produced
PASS / exit 0. No temporary checker file, policy change or runtime rerun.

STOP: S1 remains BLOCKED. Next required decision is a permitted existing mypy
execution context and bounded same-file test remediation/reverification, followed
by independent review/acceptance or further bounded remediation. No automatic S2.

## M3-001 — ArtifactStore Implementation Plan (Planning Only)

Recorded **2026-10-12** (Asia/Bangkok). **Planning document ready for human review;
all proposed work packages PENDING and unauthorized for execution.** M3-001 and
M3 milestone remain BLOCKED; M3-002 remains TODO. No canonical task ID added.
Gate A APPROVED — CONDITIONAL; Gates B/C NOT SATISFIED; M1/M2 APPROVED;
checkpoint 4.2B IN_PROGRESS / NOT YET APPROVED. Windows development retained;
deployment OS/filesystem UNDECIDED.

### A. Authorization, repository baseline and acceptance identity

The [single planning grant](checkpoint-4.2b-tasks.md#m3-001-planning-only-grant--received-2026-10-12)
permits this decomposition and documentation QA only. No pending implementation
task has been selected or advanced. The interrupted preceding turn issued only a
commentary message; reconciliation found no partial M3 deliverable or unexplained
working-tree change. Existing accepted contents, authorization and task states
match the last acceptance handoff.

Git startup: master at **1dda49138d46a8722284f09bf9f3560de55fee68**, empty index,
same 23 dirty paths, including uncommitted M1/M2 source/tests/migration/runner and
five execution documents. All are protected except authorized documentation
sections. The 85 accepted Python manifest hashes and corrected runner SHA-256
e0481218e66e43a0e25e03678eb1be184f2f50f942038bb65ecdbb59e20e4b56 match.
Earlier 485 passed / one expected skip and 11 runner checks are historical M2
evidence; none rerun here.

The [canonical Gate A acceptance](checkpoint-4.2b-tasks.md#formal-q2-003-gate-a-acceptance--recorded-2026-10-12)
states decision date 2026-10-11 and recording date 2026-10-12. SHA-256 uses UTF-8
normalized LF, heading through terminating blank lines immediately before the
next named level-two heading:

| Frozen section | End boundary | SHA-256 |
| --- | --- | --- |
| Q2-002 detailed Linux/ext4 candidate protocol — 2026-10-11, including P0–P16 | Q2-002 Evidence Hardening — C1–C4 | `e26f1218ca7e6da74bb564748c33b6c68db6f8b948e07ec1c0277f6dc1665ed7` |
| Q2-002 Evidence Hardening — C1–C4 | Q2-001 comparative publication research — 2026-10-11 | `2cf9f6b9b095d77c88f6a4744af5a3c53d9d89e21c0d4a5ab3089b118093c49f` |

Both match actual sections. Their historical status prose and evidence labels
DOCUMENTED / INFERRED / PROPOSED / UNKNOWN / CONTRADICTED remain unchanged.
Acceptance does not promote an inference or unknown fact to verified evidence.

### B. Scope, exclusions and frozen architectural decisions

**DOCUMENTED/ACCEPTED requirements:** [Implementation Plan §§14/15/53](../implementation-plan.md#14-artifactstore-interface),
[Architecture ownership/failure rules](../architecture.md),
[Module Interfaces §§85/86](../module-interface-design.md#85-no-transaction-across-plugin-computation),
[Domain Contract §§12/13](../domain-contract.md#12-preprocessing-capability),
[Lifecycle Data Model §§16–20](../lifecycle-data-model.md#16-preprocessingoperation),
[Workflow State Model §§34–36](../workflow-state-model.md#34-optional-preprocessing),
[modular-monolith ADR](../decisions/ADR-001-modular-monolith.md) and
[validation concurrency ADR](../adr/0001-validation-invocation-concurrency.md)
remain authoritative. The validation process guard is not permission to introduce
artifact locks, another lifecycle state or distributed exactly-once execution.

D1 requires independent Core seal, actual sealed-byte SHA-256, exact identity,
exclusive atomic publication, ordered inode/directory/ancestor barriers and
conditional durable acknowledgment before official DB completion. Visibility,
readback, a syntactically valid descriptor and successful individual syscall are
each insufficient. D2 preserves CREATED/RUNNING/SUCCEEDED/FAILED and durable
admission; ambiguity is an internal exception/phase condition, never a persistent
UNKNOWN state. D3 leaves authorization, owner/ML_ENGINEER/prerequisite/exact pins,
Workflow-before-operation locks and transaction ownership with future Workflow.
D4 retains immutable DTOs and distinct requested/applied config and evidence maps.
Q1 fixes Core-assigned canonical staging/prepared UUID paths and basenames.

**PROPOSED planning decisions only:** slice ordering, private function names and
test filenames below; a narrow private native helper may be split from the
roadmapped artifact_store module only for ABI isolation/review. These do not amend
the accepted protocol or preapprove a public API. No provider registry, duplicate
public descriptor, persistent support profile/entity, migration, setting, new
dependency, cross-platform backend or generalized protocol/state framework.

Now excluded: code/tests/fixtures/native adapter/prototype generation, execution
of application checks or runner, artifact-root access, probes/storage operations,
DB/migrations, installs/provisioning/containers/security/configuration, ADRs and
Git mutations. Future M3 excludes Workflow coordinator/P2/P16 execution, training,
generic multi-artifact store breadth, adoption/overwrite/retry/cleanup/GC/recovery.
No production OS/FS choice; Windows/NTFS publication stays DEFERRED.

### C. Existing interfaces and module-boundary inventory

Read-only inspection used actual files; no application import or test execution.

| Existing boundary / observed implementation | Future M3 responsibility and constraint |
| --- | --- |
| [Domain DTOs](../../src/ai_lifecycle/domain_contract/schemas.py): ArtifactDescriptor, PreprocessingInput, PreprocessingOutput | Plugin descriptor has optional claimed hash and mutable nested metadata; validate assigned candidate equality and detach metadata. Reuse unchanged schema. execution_context.output_target remains existing artifact_ref/local_path convention, not a new Domain DTO. |
| [PublishedPreparedDataDescriptor / commands](../../src/ai_lifecycle/dataset/preprocessing_contracts.py) | Frozen descriptor validates canonical prepared URI and sha256 spelling, not durability. CompletePreprocessingCommand checks operation identity; aggregate completion checks Workflow provenance. Store returns this existing descriptor only after real accepted publication, never imports Dataset persistence. |
| [DatasetCommandService](../../src/ai_lifecycle/dataset/service.py): create_preprocessing_operation, mark_preprocessing_running, fail_preprocessing, complete_preprocessing | Flush-only, caller-owned transactions; RUNNING-only completion atomically flushes artifact + success. M3 accepts no Session and never calls these. Future M4 performs fresh authorization/pins/locks and commit/rollback, with P15 preceding Tx3. |
| [Dataset queries](../../src/ai_lifecycle/dataset/service.py): require_preprocessing_operation, require_prepared_data_artifact, find_prepared_data_artifact_by_operation | Existing historical evidence queries, not adoption/retry authority. No M3 persistence query, DB receipt or physical inode field. |
| [Workflow outcome](../../src/ai_lifecycle/workflow/preprocessing_contracts.py) and [detached plugin verification](../../src/ai_lifecycle/plugin_management/verification_contracts.py) | Reuse future M4 boundary; M3 does not resolve/invoke plugins or import Workflow/private foreign helpers. No duplicate outcome or configuration DTO. |
| [Settings.artifact_root](../../src/ai_lifecycle/infrastructure/config.py) | Existing setting only. Future caller supplies the configured root; offline helpers must not load Settings/.env or open root. Root bootstrap and operator evidence remain explicit eligibility prerequisites. |
| [infrastructure package](../../src/ai_lifecycle/infrastructure/__init__.py) | No artifact_store/native adapter exists. Keep native initialization lazy and unsupported on Windows; do not import database.py from store. |
| [fake_demo](../../src/ai_lifecycle_plugins/fake_demo/__init__.py) | Existing preprocess returns fake://prepared-data with claimed digest, no actual output bytes. Preserve release unchanged. Separate deterministic local test plugin may later be authorized; synthetic fake output cannot satisfy D1. |
| [test configuration](../../pyproject.toml), [architecture tests](../../tests/architecture/test_import_boundaries.py), [integration fixtures](../../tests/integration/conftest.py) | Python 3.12 / strict mypy / pytest unit-contract-architecture conventions. Integration db_session imports engine and rolls back; do not depend on it or execute its DB fixtures for filesystem tests. New Linux tests need fixture inspection and isolated explicitly authorized disposable root, never configured artifact_root. |

Proposed public preprocessing surface remains the accepted specialization:
prepare an assigned output target from exact Workflow/operation IDs; publish from
that assignment and returned ArtifactDescriptor to PublishedPreparedDataDescriptor.
Names/signatures finalized in bounded review; no actor, Session, native FD/flag or
qualification certificate exposed to plugin/Dataset. Pure URI/error helpers may
remain private; no import of Dataset's private _published_identity function.
Reuse its documented grammar and existing public DTO at the actual return boundary.

Private native mechanics are only constrained open/statx/mkdir/read/write/fsync/
rename/close with explicit ownership and immediate error handling. Prefer ordinary
functions in artifact_store.py and one lazy private _artifact_store_linux.py if
needed; use a minimal callable seam for deterministic testing, not a registry or
state-machine engine. Ephemeral handles, inode/mount/size/digest/phase observations
stay in memory. Qualification evidence representation is deliberately not settled
as a public DTO or permanent configuration mechanism; see H/N.

### D. Ordered M3 work breakdown and dependency graph

**S1–S8 are proposed substep labels, not canonical task IDs. All are PENDING.**
Existing M3-001 means authorization plus decomposition; this planning-only grant
does not satisfy its separate implementation/task-scope gate. Existing M3-002 is
a broad implementation/acceptance placeholder and explicitly requires appended
atomic canonical IDs before coding. A future approved mapping must append those
IDs once, retaining M3-001/M3-002, without changing existing dependencies. This
session intentionally appends none and marks neither DONE.

| Substep | Dependencies / authorization prerequisite | Category | Bounded purpose / owned phases | Review stop |
| --- | --- | --- | --- | --- |
| S1 Pure Q1 validation and typed errors | Human approves first-slice scope and canonical task mapping; M1 contracts unchanged | W | Exact grammar/identity matching and existing failure families; no storage, native imports or successful descriptor | URI/security/import-boundary review before further slice |
| S2 Offline eligibility and sequencing seam | S1 reviewed; separate bounded implementation/test grant | W | Represent mandatory evidence checks and ordered call expectations privately; unsupported/absent evidence rejects; synthetic fault model only | Review no test double can authorize official completion |
| S3 Private Linux native primitives | S1/S2 boundaries reviewed; chosen ABI/build and separately authorized disposable Linux test area | L; H for environment/probes | C3-01–10 bindings, flags/masks/errno and FD lifecycle; no full publication interface | Independent native ABI/security review, known unsupported cases |
| S4 Actual-target qualification package | S3 mechanics reviewed for checks; operator evidence can be collected in parallel only under separate grant | L/Q/H | C2-01–12 evidence, root/bootstrap/mount/storage/trust; qualification decision, no provisioning here | Human accepts exact target evidence; missing premise blocks real use |
| S5 Checked durable hierarchy and assigned staging | S2/S3 reviewed; S4 valid for real D1 paths; separately authorized slice/root | W synthetic; L/Q real; H as scoped | P0/P1/P4 checked shared prefixes, exclusive leaves, child-then-parent barriers | Independent ancestor/concurrency review before seal work |
| S6 Independent copy/seal/hash | S5 reviewed; same evidence/root/slice permission | W synthetic; L/Q real | P3/P5–P8 candidate checks, complete copy, hash S, seal/name barriers | Actual-byte/inode/link and partial-I/O review |
| S7 Exclusive publication and final acknowledgment | S6 reviewed; valid B and prior native/sequence/security conformance review for real execution | W synthetic; L/Q real | P9–P15 no-replace, post-rename barriers, final verify, checked close, gated existing DTO | No externally usable P15 path before mandatory evidence/reviews; independent ambiguity audit |
| S8 Conformance closure and M3 acceptance boundary | S1–S7 evidence; exact Linux target and test permission; separate M3 review/acceptance grant | W/L/Q; H crash experiments separately | Gate C matrix, real-byte standalone integration, separate test plugin if granted; P2/P16 contract handoff only | Human M3 acceptance; no automatic M4/M5 or Git action |

```mermaid
flowchart LR
    S1["S1 pure URI/errors"] --> S2["S2 offline eligibility/seam"]
    S2 --> S3["S3 Linux primitives"]
    S3 --> S4["S4 Gate B target evidence"]
    S3 --> S5["S5 hierarchy"]
    S4 --> S5
    S5 --> S6["S6 seal/hash"]
    S6 --> S7["S7 publish/verify"]
    S7 --> S8["S8 Gate C review and M3 acceptance"]
```

Graph edges are implementation/evidence dependencies, not permission. Planning/
offline unit work may proceed before B only after its own grant. S3 is the earliest
slice requiring actual Linux for native ABI evidence; code inspection or mocks
on Windows cannot finish S3. Real S5–S7 qualification-dependent operations remain
disabled until S4. Observing actual storage is not needed for S1/S2. S4 may require
additional authorized checks from already reviewed S3; no circular dependency on a
successful P15 result and no syscall success alone qualifies B.

### E. Proposed file/module change map

No path below is created/edited by this task. All future paths require the
slice-specific approved mapping; accepted M1/M2 files are references, not edits.

| Anticipated path | Slice / expected change and reason |
| --- | --- |
| src/ai_lifecycle/infrastructure/artifact_store.py | S1 small pure Q1/error helpers initially; S2/S5–S7 add only reviewed preprocessing surface/private protocol functions. No broader put/get/exists/verify implementation required for this checkpoint. |
| src/ai_lifecycle/infrastructure/_artifact_store_linux.py | S3 proposed private lazy native binding isolation only if its size/ABI review justifies split; not a public backend or registry. |
| tests/unit/test_artifact_store_references.py | S1 exact lexical/assigned-identity errors; zero file/native/DB I/O. |
| tests/unit/test_artifact_store_protocol.py | S2/S5–S7 deterministic operation transcripts/faults, explicit synthetic status, never official DB proof. |
| tests/unit/test_artifact_store_platform.py | S2 unsupported/absent/stale profile and lazy-import rejection; offline synthetic evidence only. |
| tests/integration/test_artifact_store_linux.py | S3/S5–S8 separately authorized native/component/real-byte tests; module-level unsupported-host skip before binding/root fixture setup; no db_session/get_engine or application root. Fixture definition local unless separately reviewed shared fixture necessary. |
| tests/architecture/test_import_boundaries.py | First-slice scope may add narrow pure-store/no-native-or-persistence import assertions; later store isolation checks. No changes to existing assertions solely to allow a violation. |
| src/ai_lifecycle_plugins/local_preprocessing_demo/__init__.py; tests/contract/test_local_preprocessing_demo.py | S8 optional separately granted test/demo plugin, deterministic assigned output.bin bytes, writer closed, existing Domain DTOs. Preserve fake_demo and avoid registry/DB registration. Directory/file creation requires future grant. |
| docs/plans/checkpoint-4.2b.md; docs/plans/checkpoint-4.2b-tasks.md; docs/current.md | Future slice evidence/handoffs and approved canonical task mapping; no automatic ADR or new plan. |

No Dataset ORM/service/repository/contract, Workflow coordinator, migration, settings,
Compose, dependency lockfile or database change is anticipated for M3. Any need
to alter an accepted interface or introduce a profile configuration API stops for
explicit design/scope review rather than expanding this map silently.

### F. P0–P16 implementation traceability matrix

This matrix assigns responsibilities without rewriting the frozen P sequence.
R = qualified root; C = assigned candidate; D = new publication directory;
S = private .seal.bin in D; V = canonical reopen; w/o/c/p = accepted Q1 identities.

| Phase | Owner / slice and dependency | Required postcondition before advancing | Fault boundary / future tests |
| --- | --- | --- | --- |
| P0 | Store S2/S3/S4/S5, before writes | Qualified existing root/bootstrap, returned mount mask/identity and current matching support evidence; retain R | Unknown/non-Linux/ext4 mismatch, missing mask/ambiguous mount record or stale evidence: reject before writes; no binding fallback |
| P1 | Store S5 after future coordinator's Tx1 commit, outside DB | Fresh c; staging/w/o/c per-edge child then parent sync; return assigned output_target only | Shared prefix validation; exclusive leaf collision; each mkdir/open/child-sync/parent-sync error; no invocation/admission claim |
| P2 | Future M4 coordinator/plugin, not M3 implementation | Fresh committed Tx2 RUNNING by the invoking request, exact pins/authorization; plugin finishes and closes assigned output | M3 only assigned-output equality boundary; invocation/concurrent admission/rollback tests belong to later authorized M4 |
| P3 | Store S6 after plugin return | Constrained actual C regular/stable/readable, expected type/identity/size, nlink == 1 | Foreign target, symlink/magic-link/mount/type/link/instability rejection; O_NONBLOCK is not device sandboxing |
| P4 | Store S5 before seal | prepared/w/o/p established with barriers on every required new or unproven existing edge; p exclusive | Child-then-parent and ancestry order transcripts; shared-prefix races; no adoption/new UUID on collision |
| P5 | Store S6 | New O_EXCL .seal.bin in D, expected regular/UID/link identity; S retained | Existing name/creation/type/owner/link mismatch stops without truncation or unlink |
| P6 | Store S6 | Full independent copy C to S, short-write remainders drained, byte count and stable source/seal identities | Short reads continue to actual EOF; partial/zero-progress write, read/write error, cancellation or changed size/identity abort; private data preserved |
| P7 | Store S6 | Read/hash S from start through EOF; counted size and optional claimed sha256 match; no later writes | Hash actual sealed bytes, not C descriptor/executable framing; claim mismatch/read error/mutation withholds success |
| P8 | Store S6 | Buffers drained, fsync(S) then fsync(D) establishes private seal/source-name baseline | Every sync error including interruption aborts; no later sync/reopen repair |
| P9 | Store S7 | Current root-relative D/hierarchy/profile and named S match retained identities/link policy | Detected retarget/mount/ownership/name change rejects; no claim checks freeze host ancestors |
| P10 | Store S7 / S3 | Same-D renameat2 RENAME_NOREPLACE; held S survives; no alternate primitive | EEXIST preserves occupant, EXDEV/unsupported abort; lost result/EIO/cancellation possibly exposed; never repeat/adopt/copy fallback |
| P11 | Store S7 | Required post-rename fsync(S) succeeds | Failure may leave canonical orphan; subsequent success cannot rescue attempt |
| P12 | Store S7 | fsync(D) after P10/P11; P4 ancestors already durable under profile | No missing second source parent: rename is same D. Dir-sync failure withholds descriptor despite visible name |
| P13 | Store S7 | V opened through full canonical path; identities/UID/link/mount/size/rehash and current chain match held S/profile | Readback/metadata do not replace barriers; every mismatch/read/open failure preserves bytes and rejects |
| P14 | Store S7 / S3 | Owned C/S/V/operation chain resources released once, required close results checked; store-owned R lifetime explicit | Close failure/interruption/FD ownership uncertainty suppresses acknowledgment; never retry close or delete data; preserve first failure |
| P15 | Store S7, conformance closure S8 | All mandatory preceding gates, support/qualification/conformance prerequisites valid; existing immutable descriptor with computed hash and detached original metadata | No descriptor on any skipped/failing/unknown gate; no size/inode/path fields persisted; reply loss can leave unregistered durable artifact |
| P16 | Future M4 + existing Dataset API, not M3 | Fresh guarded caller-owned Tx3 atomically artifact + SUCCEEDED after real P15 | No store DB call; rollback/ambiguous commit preserves orphan, no second failure write in aborted transaction or adoption/retry |

C1-01–12 remain the proof checklist: durable root initialization, per-edge child/
parent induction and retained ancestry, sealed inode/source-name baseline, same-D
exclusive rename, post-rename inode/final directory barriers, canonical identity,
checked resources and acknowledgment premise. Review actual implementation against
the unchanged C1 rows, not only this summary.

### G. Windows-safe versus Linux/qualified-target execution matrix

| Category / work | Permitted future development context | Evidence limit / extra gate |
| --- | --- | --- |
| W — S1 URI/errors, immutable existing contract use | Windows, existing Python environment, after bounded code/test grant | No native import, Settings load, root stat/open, file write or descriptor success |
| W — S2 and component order/fault transcripts | Windows in-memory test doubles; no hidden real operations | Proves control/error order only, cannot qualify ext4, hash real artifact bytes or authorize Dataset completion |
| L — S3 bindings and real descriptor/type/link/mount/sync behavior | Explicitly identified native Linux ABI and disposable test area | Earliest actual Linux requirement; unqualified tests report component/API evidence only; never D1 publication support |
| L/Q — S4 actual target evidence; real S5–S8 D1 paths | Actual native Linux/local ext4 instance matching reviewed profile | Gate B and applicable independent code review required; filesystem label or OS string insufficient |
| H — provisioning/mounting/permission/storage changes, process/system crash or power interruption | Separate exact human authorization, disposable target, bounds and preservation/cleanup decisions | Never implied by ordinary test permission; any reset/delete/cleanup separately bounded; finite crash results do not prove arbitrary hardware durability |

Categories overlap. Windows need not be abandoned for daily work. WSL2/Docker
Desktop/VM/overlay/host shares are not admitted as native Linux/local ext4 merely
because calls pass. No virtual equivalence, fixture identity or production target
selected here. A future Linux test collection must skip on unsupported hosts
before native initialization or fixture writes and report SKIPPED, not PASS.

### H. Gate B actual-target qualification plan — NOT SATISFIED

S4 is a **future qualification checklist**, not an operation or new persistent
entity. No actual target/version/root/device/evidence has been selected.
The backend can check current observable predicates; an operator supplies reviewed
facts it cannot establish. Neither one replaces the other.

| C2 obligation | Future current runtime check | Required operator/trust evidence and approval |
| --- | --- | --- |
| C2-01 | Supported OS/API/ABI/build consistency | Native-host identity; maintained exact kernel/libc/architecture/Python/build evidence. Feature floors are not release support. |
| C2-02 | Returned STATX_MNT_ID mask and mountinfo correspondence/type/root topology; supplementary fstatfs/st_dev | Identify actual filesystem/root/device; ext magic alone also matches ext2/ext3. |
| C2-03 | Match observable mount options/features to approved profile; unknown effective facts reject | Internal journal, data=ordered, normal recovery and effective feature settings; unreviewed fast-commit/encryption/casefold/stacked modes not inferred safe. |
| C2-04 | Root exists and current bootstrap object/path matches reviewed anchor | Prior authorized persistent root/host-ancestor provisioning, necessary edge baseline and boot/recovery mapping; not root creation or readback proof. |
| C2-05 | Directory/file type, ownership, access, retained FD identity; checked new 0700/0600 objects | Actual effective access/ACL/capability policy; no permission changes or isolation claim from mode bits. |
| C2-06 | Detected current namespace/path discrepancies reject | Stable root/ancestor/canonical lifetime namespace and operator control; held FDs do not freeze host paths. |
| C2-07 | Managed descendant NO_XDEV, returned mount IDs and same-D publication | Exactly the admitted root mount/bootstrap boundary; same device does not authorize descendant bind mount. |
| C2-08 | Report actual required syscall failures; no introspection proof of hardware honesty | Complete block/remapping/controller/cache/device flush/error path and supported failure assumptions; explicit accountable operator evidence. |
| C2-09 | Observable owner/access/source/seal checks | Trusted synchronous plugin closes writers; cooperative Core processes never retarget ancestors/mutate foreign seal; hostile same-UID/admin excluded. |
| C2-10 | Required symbol/API/flag/mask and directory/file sync supported via reviewed adapter | Exact supported binding/build; separately authorized disposable feature checks, never live-root probes by default. |
| C2-11 | Detect current fault/profile loss and reject | Known prior writeback/recovery/mount/storage-health incidents and confidence; clean current fsync cannot erase a known fault. |
| C2-12 | Match complete current mandatory evidence before any real operation/acknowledgment | Human-reviewed target-specific qualification decision; UNKNOWN remains unsupported. |

Qualification evidence should identify target/root/storage mapping, evidence
date/version/scope, accountable operator and invalidation conditions in authorized
execution records, with no credentials. Its minimal runtime input/transport and
freshness policy need human review before S2 enforcement is finalized: no default
success, invented time-to-live, permanent setting or proof-token DTO. A bounded
implementation may use private explicit inputs only after that review; absence,
staleness, contradiction or inability to verify a mandatory predicate rejects.

Invalidate eligibility after detected mount/root/build/profile change, unsupported
API/mask, namespace/trust loss, storage errors or known health incident; withhold
acknowledgment and require operator review, not automatic repair/requalification.
Runtime mount IDs may be reused and need not match numerically across reboot.
Restart must reestablish the intended persistent mapping and fresh runtime identity
from qualified operator evidence. Do not invent a root bootstrap algorithm or
apply descendant NO_XDEV blindly from host slash across the admitted root mount.

Before S4 operations, request an exact native Linux/local ext4 disposable target,
approved kernel/ABI/root/mount/storage scope, allowed read-only checks versus
file/dir writes/syncs and target lifetime. Provisioning, mounting, security changes,
fault injection, crash/power experiments and deletion/cleanup need explicitly
bounded additional approval; no existing app artifact_root/database is a default.
Human reviews complete evidence and assumptions. This is not a production choice.

### I. Gate C conformance and verification plan — NOT SATISFIED

Gate C closes only on identified code/build plus independently reviewed native and
qualified integration evidence. Mock transcripts, B acceptance and Gate A approval
are individually insufficient. Keep S7 production-facing acknowledgment unavailable
while its mandatory conformance conditions remain unresolved.

Evidence sequence: pure contracts/order tests → reviewed native primitive
implementation and actual Linux component tests → valid B qualification → reviewed
hierarchy/seal/publication implementation → separately authorized qualified
conformance tests → independent findings remediation/reverification → explicit
M3 acceptance. Qualification does not depend on a P15 success. A conformance test
execution grant permits testing identified reviewed code; it is not production
support approval or a bypass to return a descriptor with missing mandatory checks.
Never feed synthetic or provisional conformance outputs into official Dataset DB
completion. If a required conformance check blocks safe test execution, STOP.

| C3 / behavior | Future evidence and failure coverage |
| --- | --- |
| C3-01/02/03 root open, mkdir, statx | Exact ABI widths/layouts/size/version, libc vs syscall availability and syscall numbers for chosen architecture; RESOLVE_BENEATH/NO_SYMLINKS/NO_MAGICLINKS/NO_XDEV retained; required mask actually returned. Root bootstrap reviewed separately. |
| C3-04/05 candidate/seal/copy | Type/UID/nlink/mount/stability, O_NONBLOCK/O_EXCL flags; byte-complete independent copy, short-write drain, zero-progress/error/EOF behavior; sealed-byte digest and optional claim mismatch. |
| C3-06 rename | Same-D RENAME_NOREPLACE, unchanged occupant on collision, no weaker fallback; held inode identity; concurrent cooperative publisher exclusion; failure/lost-return window. |
| C3-07 barriers | P1/P4 child-before-parent with initialized child before descent; P8 S then D; P11 S then P12 D; no acknowledgment after one failed barrier or later successful repair. |
| C3-08 release | Every owned FD exactly once on success/failure/cancellation; FD 0 valid, no close retry/double-close/ignored error, no data cleanup. Preserve original failure if cleanup also fails. |
| C3-09 bindings | Signed return and immediate errno capture, use_errno/thread behavior, pointer/buffer lifetime and integer width; libc -1/errno not raw kernel negative-error decoding. Unsupported ABI/symbol/mask fails closed. |
| C3-10 interruption | Review CPython/libc transparent resumption separately from prohibited explicit retry. Exception after side effect/lost return/cancellation suppresses success, preserves possible exposure and owned-resource uncertainty. |
| Final identity / D4 | Full canonical reopen, retained S identity/size/digest comparison and chain checks; detached descriptor metadata, existing DTO only after every gate. No native observations persisted. |
| Namespace / C4 | Negative symlink/magic-link/traversal/mount-cross/type/hard-link fixtures; shared-prefix cooperative races; detected root changes reject. No test claim of hostile equal-privilege isolation or frozen host path. |
| Future P2/P16 boundary | Architecture/import assertions and documented caller prerequisites only in M3. Real authorization, admission/locks, atomic DB completion and orphan-on-commit-failure integration belong to separately authorized M4/DB targets. |

Future test commands are specified in J for approved slices; none run now. S8
records contents/hash, exact target/grant, commands/exits, skips, fault schedule,
reviewer findings and residual assumptions. A skipped Linux test is missing
conformance evidence. Process-crash tests and physical power-loss experiments
require H; finite passing schedules supplement proof and never establish arbitrary
hardware flush honesty. Destructive experiments are not mandatory to unblock S1.

### J. Per-work-package tests, evidence and acceptance criteria

Every package requires: explicit human scope, approved canonical mapping before
code, startup reconciliation, no unrelated edits and independent review of its
identified diff. All checkboxes below are **PENDING**. Exact concrete native ABI,
qualification input and commands are settled only by relevant scoped reviews.
There is no automatic permission to advance between packages.

| Slice / allowed responsibility and exclusion | Required future tests and completion evidence | Independent review / immediate STOP |
| --- | --- | --- |
| S1: pure private Q1 parse/assigned equality and sanitized error families in artifact_store.py; no path access/hash/publish/DTO success | Unit rejection table: uppercase/noncanonical UUID, percent/userinfo/port/query/fragment/backslash/extra-slash/dot/filename aliases, foreign w/o/c and complete target mismatch; canonical positive cases. Assert no Linux/Settings/SQLAlchemy/Workflow/private Dataset import. No OS path mapping beyond lexical components. | Security/contract review verifies exact Q1 and no duplicated public DTO. STOP if grammar/Domain DTO change or storage/native execution needed. |
| S2: private offline evidence predicates and minimal operation seam; no native calls/qualification issuance/framework | Missing/stale/contradictory synthetic facts reject; invalid platform loads no adapter; deterministic gate/call transcripts and faults cannot issue official evidence. Review explicit unsupported path before any filesystem side effect. | Architecture/error review; STOP if profile transport/freshness decision unresolved, new setting/registry/state engine needed, or mocked success reaches real completion. |
| S3: private lazy bindings and ownership; no full publish/production platform selection | Chosen ABI/header/layout/signatures/flags/masks reviewed; actual Linux call/FD/errno/short-I/O/close/interruption tests in authorized disposable area; Windows lazy import/unsupported tests. Bindings missing support reject. | Independent native ABI/security reviewer required before real protocol use. STOP unsupported ABI, weaker flag fallback, uncertain ownership, missing environment permission. |
| S4: evidence checklist and target approval; no code-driven self-certification/provisioning | Each C2 row identified/current, runtime vs operator facts separated; root/ancestor/restart/storage evidence and invalidation; explicitly reviewed actual target identity. No PASS from labels/API success alone. | Human/operator qualification review; STOP unknown or contradictory mandatory fact, unapproved storage/security operation or unsupported virtual equivalence. |
| S5: P0/P1/P4 per-edge hierarchy and target assignment; no plugin invocation/seal/DB | Transcript each accepted edge child then parent; new leaf collision fails without UUID retry; shared-prefix concurrent creation validates winner and establishes own required baseline; actual qualified directory barriers/FD identities. | Independent C1 ancestry/concurrency review. STOP missing bootstrap/B, changed prefix/mount, unsupported directory fsync or attempt to repair existing namespace. |
| S6: P3/P5–P8 only, private seal remains nonofficial; no rename/DB | Independent real-byte copy/hash, optional claim absent/matching/mismatching, empty file, short transfer/zero write, type/link/source changes, read/write/space/quota/sync/cancel faults; exactly S-before-D baseline. | Review byte accounting/source trust/FDs; STOP if success relies on plugin digest or writer stability without accepted trust premise, or removes partial files. |
| S7: P9–P15 only after prior gates; no retries/adoption/cleanup/DB | Fault injection at every operation/barrier/final verify/close; rename collision preserves occupant; interrupted/lost/unknown result never success; actual canonical bytes and held identity under valid qualified/conformance prerequisites. Synthetic transcript tests remain explicitly synthetic. | Independent protocol/ambiguity/security review before real tests/acknowledgment. STOP any skipped mandatory gate, changed support profile, public success before close/identity/barriers, or second attempt to rescue ambiguity. |
| S8: closure/integration/evidence and optional independent local plugin; no M4 code or live DB | Qualified standalone store integration and plugin assigned actual bytes/closed writer; regression unit/contract/architecture/static checks under grant, reviews resolved, B and C records explicit. Verify P2/P16 handoff without calling Dataset or changing schema. | Independent final implementation/architecture review plus human M3 acceptance. STOP unresolved required skip/failure, request to execute DB fixture/M4, or claim full checkpoint approval. |

Proposed future Windows S1 commands, after implementation/test authority only:

```powershell
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_artifact_store_references.py tests/architecture/test_import_boundaries.py -q --tb=short
& .\.venv\Scripts\python.exe -B -m ruff check src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py tests/architecture/test_import_boundaries.py
& .\.venv\Scripts\python.exe -B -m ruff format --check src/ai_lifecycle/infrastructure/artifact_store.py tests/unit/test_artifact_store_references.py tests/architecture/test_import_boundaries.py
```

Use existing mypy conventions for the approved changed paths; no dependency sync
or autoformat. Broaden to offline unit/contract/architecture checks only when the
grant/change warrants. Linux S3 and S5–S8 use that approved target's existing
Python 3.12 environment with equivalent targeted pytest selection of
tests/integration/test_artifact_store_linux.py after checking fixture behavior,
platform skip and exact disposable root authorization. Do not copy a default
application-root path into a command. Per-slice test selections and allowed
fault injections must be recorded before execution, not discovered by running the
whole integration directory. Standard verify.ps1 is a later code-delivery check
only with separate exact DB authority; it is prohibited in this task and cannot
prove filesystem Gate B or perform crash qualification.

- [ ] PENDING: human review of this decomposition and approved canonical mapping.
- [ ] PENDING: S1 pure URI/error implementation and independent review.
- [ ] PENDING: S2 evidence-input/freshness decision and offline seam review.
- [ ] PENDING: S3 ABI selection, Linux component tests and independent review.
- [ ] PENDING: S4 exact target permission, C2 evidence and human qualification.
- [ ] PENDING: S5 hierarchy and S6 seal/hash implementation plus targeted reviews.
- [ ] PENDING: S7 publication/acknowledgment conformance and ambiguity review.
- [ ] PENDING: S8 integration/conformance closure and human M3 acceptance.
- [ ] PENDING: any later M4/DB/full-checkpoint or Git grant, independently.

### K. Risk register and independent review checkpoints

| Risk / classification | Consequence / mitigation and decision owner |
| --- | --- |
| Native ABI portability — high implementation risk | Wrong signed widths/layout/syscall or errno corrupts safety. S3 exact-build/header review and real native tests; unsupported by default. Human selects permitted test ABI, independent native reviewer checks it. |
| Descriptor/cancellation ownership — high implementation risk | Lost native result may leak/close wrong FD or expose artifact. C3 ledger/first-error/close-once and interruption review at S3/S7; no background cancellation framework or recovery. |
| Directory reachability/order — high conformance risk | Correct bytes but missing ancestor edge makes false durability claim. S5/C1 per-edge review and S7 barrier transcripts/qualified checks. Accepted conditional proof is frozen, not reopened as an absent-host defect. |
| Shared-prefix concurrency/exclusive publication — high implementation risk | Existing leaf/name must never be adopted or replaced. S5 prefix race tests, S7 same-D no-replace tests; no new cross-process lock or lifecycle exactly-once promise. |
| Root bootstrap/storage identity — unresolved B obligation | Need accountable operator anchor/root/ancestor/restart/storage evidence. Actual target absent; S4 blocks real support, not S1 planning or pure implementation after grant. |
| Same-UID plugin/host namespace trust — accepted support premise | FD/path checks cannot isolate hostile native code or prevent all root moves. S4/C4 operating evidence and S7 detection tests; expand threat model only by new human architecture decision. |
| Orphans/ambiguous outcomes — accepted failure boundary | Error after exposure or DB commit ambiguity leaves unregistered bytes. No delete/adopt/retry; safe phase diagnostics and no false descriptor. M4 later owns DB outcomes. |
| Descriptor/DB misuse — high integration risk | Trusted caller can syntactically forge descriptor; no token/schema workaround. M3 synthetic outputs never official; future M4 pins/authorization/admission/Tx3 guarded after true P15. |
| Qualification evidence transport/freshness — open implementation design detail | Accepted C2 mandates evidence but no concrete runtime input exists. S2/S4 review minimal private input and invalidation policy before enforcement; no silent permanent settings/public DTO addition. Does not block S1. |
| Task mapping versus planning authority — governance blocker | M3-001 still requires separate execution/task-scope authority; M3-002 requires appended canonical tasks before code. Human approves mapping in next grant; no IDs manufactured here. |
| Resource bounds — deferred operational question | No artifact size limit invented. Complete/zero-progress/error accounting required; adding product quotas or retry/timeouts needs separate scope/decision. |

No new confirmed contradiction in the accepted architecture identified by this
planning review. Physical-platform absence and unimplemented ABI are B/C obligations,
not newly proven architectural defects. This is not an independent review PASS
for nonexistent code. Review gates are S1 contract/security, S3 native ABI, S5 C1
concurrency/reachability, S6 actual bytes, S7 ambiguity/security and S8 integration/
human acceptance; unresolved critical findings stop that package.

### L. Authorization boundaries and STOP conditions

The planning grant ends with documentation QA and handoff. It permits no S1–S8
execution, no BLOCKED-to-IN_PROGRESS promotion, no test/probe/DB/root read and no
automatic new task. Before future work: reconcile accepted hashes and implementation,
read canonical ledger/fixtures, record exact human slice grant, approve required
canonical task mapping and choose only an eligible task using the unchanged
[execution workflow](execution-workflow.md).

STOP immediately for changed approved content/task authority, missing native/target/
storage/trust evidence where required, unsupported ABI/flags/masks/sync, failed
required check, unexpected root/mount mutation, ambiguous publication/resource
ownership, requested retry/cleanup/adoption, cross-module persistence, new schema/
DTO/state/config/dependency or expansion to M4/M5. Preserve observed effects and
report sanitized evidence; do not repair environment or fabricate rollback.
M3 runtime failures do not themselves authorize Workflow FAILED writes.

### M. Recommended smallest first implementation slice

**S1 only: exact Q1 URI/assigned-identity validation plus typed publication errors,
with pure tests and narrow import-boundary assertions.** Proposed allowed files:
artifact_store.py, test_artifact_store_references.py and
test_import_boundaries.py, plus existing execution evidence documents. Do not
create native adapter, map/open/stat root, allocate storage, hash/copy bytes,
instantiate a successful publication descriptor or implement prepare/publish yet.
Use existing public DTOs only as documented references; no Dataset private helper.

This slice is useful on Windows and independently reviewable: invalid/foreign
input is rejected before any future OS boundary; error categories match accepted I.
First action after a suitable future grant: reconcile baseline, approve and append
canonical atomic task mapping as explicitly authorized, record the eligible S1
task IN_PROGRESS, then implement pure rejection/identity rules and meaningful
targeted tests. A mere approval of this planning document is not that grant.

### N. Exact next human decision request

Review this planning document and decide whether to authorize **S1 only**, including
the stated three code/test paths, offline pytest/Ruff/mypy/import-boundary checks,
documentation evidence and explicit canonical task mapping before code. All
storage/native/root/qualification/DB/environment/Git operations remain excluded;
stop after independent S1 technical/security review and handoff. Alternatively
request exact plan revisions. No further package automatically follows.

Before S2: review the minimal private qualification-input/freshness design.
Before S3/S4: separately identify native Linux ABI and disposable target, allowed
checks/writes/sync/faults, operator evidence and target lifecycle; separately bound
provisioning, crash experiments and cleanup. None selected here. Before real
acknowledgment: applicable B qualification and C conformance/reviews must hold.
No M4 integration or production-platform decision is requested by S1.

### Planning-only documentation and Git QA — 2026-10-12

**PASS / exit 0**, executed 2026-10-12 through the existing
`.venv\\Scripts\\python.exe -B -` using read-only stdlib documentation assertions
and Git inspection, then repeated after final synchronization. No application
module imported. This is document consistency evidence, not implementation
verification, plan approval or Gate B/C satisfaction.

| Executed check | Actual result / limitation |
| --- | --- |
| Startup and acceptance reconciliation | PASS: actual master/full HEAD, empty index and 23 dirty paths match preceding handoff. Previous acceptance QA replay passed / exit 0; no interrupted M3 deliverable. Both normalized frozen section hashes match ledger and supplied identities. |
| Protected contents | PASS: 120 other inventoried non-artifact-root files byte-identical; all 85 accepted Python manifest hashes and corrected runner unchanged. Original P0–P16/C1–C4, prior research/accepted directions/Q1/Q2, M2 review/acceptance/failed-run records, previous authorization ledger and historical current.md tail unchanged. Prior Gate A acceptance handoff separately compared unchanged. Artifact-root contents not read. |
| Architecture-to-plan traceability | PASS for planning review: A–N present, all 17 P0–P16 phases mapped in order; eight S1–S8 work-package rows and per-package evidence/acceptance/review/STOP boundaries; all 12 C2 rows. C1 barriers, C3 ABI/error/FD duties and C4 cooperative threat limits retained. This agent planning review is not independent implementation approval. |
| Dependencies and state integrity | PASS: proposed package dependencies ordered/acyclic; 22 original ten-field canonical tasks, 15 DONE / 6 TODO / 1 BLOCKED, exact dependency lines unchanged. M3-001 BLOCKED, M3-002 TODO; no new canonical ID, code execution or milestone promotion. |
| Authority and remaining gates | PASS: exactly one new quoted planning grant and unchanged single Gate A acceptance; all packages PENDING, no implementation/qualification permission inferred. Gate A APPROVED — CONDITIONAL, B/C NOT SATISFIED, deployment UNDECIDED, M1/M2 APPROVED and checkpoint IN_PROGRESS retained. |
| Markdown and references | PASS: five execution documents UTF-8/no BOM, final newline, no trailing whitespace/control characters, balanced fences, consistent new-plan table columns; 154 local file/section links resolve. Proposed nonexistent source/test paths are plain text, not broken links. |
| Roadmap/workflow exception | PASS: stale current-gate “No M3 planning” statements contradicted the separate new grant; only those derived current-gate paragraphs/link synchronized. Roadmap coverage and workflow execution/status/resume rules remain byte-identical; no AGENTS.md/.agent/PLANS.md edits. |
| Git integrity and whitespace | PASS: master / 1dda49138d46a8722284f09bf9f3560de55fee68, byte-identical empty index, same 23 dirty paths. Both git diff --check and git diff --cached --check exit 0; untracked edited docs also checked directly. Existing user work preserved. |
| Runtime and prohibited operations | SKIPPED / NOT RUN: application tests/static checks/runner, native/storage/qualification probes, artifact-root reads, DB/Alembic/migrations, environment/install/provision/container/security/config changes, new source/test/fixture/ADR/plan/directory creation, Git writes. No new durability or runtime result. |

Planning readiness only: human review and explicit S1-only implementation/test
authority with approved canonical task mapping remain PENDING. Qualification
evidence input/freshness detail remains open before S2; actual Linux ABI/target
selection and all B/C evidence remain future separately authorized obligations.
STOP. No implementation, target qualification or testing follows this handoff.

## Q2-003 Gate A acceptance handoff — recorded 2026-10-12

The maintainer's decision is dated **2026-10-11**; this session received and
recorded it on **2026-10-12** (Asia/Bangkok). The single formal decision and exact
section fingerprints are in the [canonical acceptance ledger](checkpoint-4.2b-tasks.md#formal-q2-003-gate-a-acceptance--recorded-2026-10-12).
**Gate A ACCEPTED / APPROVED — CONDITIONAL**; Q2-001/Q2-002/Q2-003 DONE.
The unchanged reports below retain their historical pre-acceptance statuses;
this handoff and the taskboard supply current state.

Accepted identities (SHA-256, normalized UTF-8/LF sections):
P0–P16 report `e26f1218ca7e6da74bb564748c33b6c68db6f8b948e07ec1c0277f6dc1665ed7`;
C1–C4 appendix `2cf9f6b9b095d77c88f6a4744af5a3c53d9d89e21c0d4a5ab3089b118093c49f`.
No protocol, evidence classification, support premise or historical result changed.

D1–D4/A–B/Q1 remain binding. Conditional native Linux/local ext4 architecture
acceptance covers Core sealing, actual-byte SHA-256, exclusive publication,
ordered inode/directory/ancestor barriers and conditional restart reachability;
visibility is distinct from durability. Root/storage/security premises,
fail-closed acknowledgment, error/orphan handling and DB boundaries remain as
reviewed. The conditional architecture gate is resolved; actual publication
capability is not qualified or certified.

**Gate B — Actual Target Qualification: NOT SATISFIED.** Actual OS/kernel/ext4,
mount/root/ancestor, storage/flush/error and trust facts remain unqualified.
**Gate C — Implementation Conformance: NOT SATISFIED.** Native ABI, error/
interruption/cancellation, real bytes, no-overwrite/barrier ordering, namespace/
concurrency, failure acknowledgment suppression and independent integration/
review evidence remain outstanding. Future real D1 acknowledgment must fail
closed until applicable qualification/conformance is valid.

Windows development retained; deployment OS/filesystem **UNDECIDED**. No actual
target, Windows/virtualized equivalence or production readiness accepted.
M1/M2 APPROVED; checkpoint 4.2B IN_PROGRESS / NOT YET APPROVED; M3 BLOCKED pending
a separate explicit human implementation/task-scope grant and applicable
prerequisites, with B/C boundaries retained. M4/M5 unchanged. No new task
decomposition, runtime authority, ADR or implementation follows.

### Acceptance-recording documentation and Git QA

**PASS / exit 0**, executed 2026-10-12 using the existing
`.venv\\Scripts\\python.exe -B -`, read-only Python stdlib assertions and Git
inspection. Repeated after final handoff synchronization; no application import.

| Executed check | Actual result |
| --- | --- |
| Reviewed identities and evidence | PASS: exact P0–P16 and C1–C4 section SHA-256 above unchanged; prior research, accepted direction/Q1/Q2 ranges, M2 review/acceptance and failed-run records, previous ledger and historical current.md tail unchanged. Hardening content reconciled with the previous report and recorded final QA. |
| Scope and implementation | PASS: only five allowed execution documents changed; 120 other inventoried non-artifact-root files byte-identical, including all 85 accepted Python fingerprints, corrected runner, AGENTS.md/.agent/PLANS.md and permanent configuration. Artifact-root contents not read; no file/ADR created. |
| Human decision and gates | PASS: exactly one new formal Gate A acceptance entry, explicit decision/recording dates and exact section fingerprints; B/C NOT SATISFIED, deployment UNDECIDED, M3 BLOCKED without separate authority; M1/M2 APPROVED and checkpoint IN_PROGRESS retained. |
| Task/workflow integrity | PASS: 22 unique ten-field tasks, 15 DONE / 6 TODO / 1 BLOCKED; required transitions recorded, exact dependency lines unchanged and acyclic. Workflow rules and roadmap coverage unchanged; only stale derived current-gate sections synchronized. |
| Markdown/local references | PASS: five files UTF-8/no BOM, final newlines, no trailing whitespace/control characters, balanced fences; 124 local file/section links resolve. |
| Git integrity | PASS: master / 1dda49138d46a8722284f09bf9f3560de55fee68, empty byte-identical index, same 23 dirty paths. Both `git diff --check` and `git diff --cached --check` exit 0. Existing user edits preserved. |
| Runtime/native/application/DB checks and mutations | SKIPPED / NOT RUN by scope: tests, static application checks, native probes, qualification, filesystem experiments, artifact-root reads, DB/Alembic/migrations, installs, configuration/container changes and Git writes. No new technical verification or certification result. |

QA preparation initially replayed the previous checker without its task-state
constant (NameError / exit 1); adding the recorded READY_FOR_REVIEW constant
produced the full baseline PASS. An in-memory edit selector initially matched a
grant heading rather than a task heading (assertion / exit 1); no file was written
before correcting it. Neither failure was an application/runtime result.

STOP. Next maintainer decision: whether to issue a separately bounded M3
planning/implementation grant, specifying scope and how applicable B/C
prerequisites will be addressed; alternatively request an exact design revision.
This handoff does not start that work or choose a deployment platform.

## Q2-002 detailed Linux/ext4 candidate protocol — 2026-10-11

**Architecture-only design deliverable: READY_FOR_REVIEW. Documentation/Git QA
PASS; not implementation, runtime verification or approval.**
Q2-001 is DONE only for the bounded human design direction. Overall Q2 remains
BLOCKED pending Q2-003; M3 remains BLOCKED pending complete design acceptance and
separate implementation authority. M1/M2 APPROVED, checkpoint 4.2B IN_PROGRESS.
Windows development is retained; deployment OS/filesystem remain UNDECIDED.

### A. Decision context and exact authorization

The direct maintainer attachment
4b384eed-75c6-4cdc-92f7-9ddbe5cfc81b/Pasted text.txt authorizes native Linux/local
ext4 as the **PRIMARY DESIGN CANDIDATE**, not a production choice.
The [canonical grant](checkpoint-4.2b-tasks.md#q2-002-primary-candidate-design-grant--received-2026-10-11)
satisfies Q2-001's design-direction criterion and permits only this detailed
architecture study, primary-document research and execution-document QA.

Startup: master/1dda49138d46a8722284f09bf9f3560de55fee68, empty index, the same
23 dirty paths; all 85 accepted Python fingerprints and corrected runner hash
match. No unexplained conflict with M1/M2 approval or prior research was found.
The architecture-review skill applies; no architecture-research skill is installed.
Actual Dataset completion/contracts and relevant tests were inspected without
importing application modules or executing tests.

Authority remains [Implementation Plan §§14/15/53](../implementation-plan.md#14-artifactstore-interface),
[Architecture](../architecture.md), [Module Interfaces §§59/86](../module-interface-design.md#86-preprocessing-completion-boundary),
[Domain Contract §§12/13](../domain-contract.md),
[Lifecycle Data Model §§16–20](../lifecycle-data-model.md#16-preprocessingoperation),
[Workflow State Model §§34–36](../workflow-state-model.md#34-optional-preprocessing),
the [modular-monolith ADR](../decisions/ADR-001-modular-monolith.md) and
[validation concurrency ADR](../adr/0001-validation-invocation-concurrency.md).
No new ADR, DTO/schema change or cross-module persistence access is proposed.

D1–D4/A–B/Q1, complete earlier Windows verdict C and the Q2-001 comparison remain
unchanged below. Historical claims that design direction was missing belong to
their dated handoffs and are superseded only by this actual bounded grant.
Windows/NTFS remains DEFERRED, not permanently rejected. No artifact payload was
accessed, storage directory created, runtime experiment performed, or target provisioned.

### B. Proposed support envelope and exclusions

This is a **PROPOSED conditional profile**, not an observed deployment.
All mandatory predicates must hold before a future backend acknowledges publication;
unknown or incompatible predicates fail closed. Operator qualification cannot
be replaced with an OS string or successful synthetic descriptor.

| Mandatory predicate / rationale | Current evidence / qualification still needed |
| --- | --- |
| Native Linux, local ext4, one stable mount for staging and prepared paths | Human-selected reference candidate only; actual host/device/root UNKNOWN. WSL2, VMs, containers, network/FUSE/overlay/tmpfs and host-shared/bind-mounted storage are separate, presently unsupported qualification targets. |
| Required kernel/API features actually available: constrained openat2, statx mount identity, renameat2 no-replace, regular-file and directory synchronization | S2/S3/S10 below document feature introduction. The selected mount-ID mask implies Linux 5.8 or equivalent feature support; openat2 began in 5.6 and ext4 no-replace in 3.15. These are API floors, not a supported kernel release or deployment recommendation. Exact maintained kernel/libc/architecture/Python versions and bindings remain UNKNOWN. |
| Journaled ext4 with data=ordered; normal journal recovery; internal journal for this initial bounded profile | PROPOSED scope restriction, not proof other ext4 modes cannot work. Actual effective settings UNKNOWN. Exclude disabled journal/recovery and unreviewed modes/features (including casefold/encryption/stacked storage) until separately qualified. No option is changed by this task. |
| Effective persistence barriers and honest flush/error propagation through the entire local block stack | S7/S8; literal option spelling varies by version. Defaults, journal timing and filesystem labels do not establish the actual configuration. Controller/cache/remapping/device assumptions need operator evidence and review. |
| Configured ARTIFACT_ROOT already exists, has a justified durable root/host-ancestor baseline and stable restart mapping | Runtime root provisioning is outside this protocol. Root path, mount anchor and ancestor ownership are UNKNOWN. A root descriptor alone does not prove canonical reachability after restart. |
| Dedicated cooperative Core namespace; ordinary nonprivileged Core identity; trusted synchronous in-process plugin | Existing D3 trust model retained. Proposed new Core directories/files use 0700/0600 subject to verified ownership/access; no permissions on existing paths are changed. No unrelated writer may mutate managed names/inodes; administrators and malicious same-privilege native code are outside the enforceable boundary. |
| No mount/root/ancestor replacement, rename, unlink or permission changes during publication or subsequent official artifact use | Descriptor checks reduce path races; they cannot enforce this against equivalent authority. Different Core operations may add their own unique leaves but cannot remove/retarget existing managed ancestors. |
| Resource availability and readable stable regular-file candidate | Capacity/quota/error handling are mandatory, not guaranteed resources. No size limit is invented; resource limits remain a separate product/operations question. |

Proposed qualification binds the opened root's mount identity to the current
process mount record and operator-approved storage profile. **fstatfs magic
0xef53 alone is insufficient: ext2/ext3/ext4 share it (S11).** statx's returned
mount-ID mask and the corresponding mountinfo filesystem type/options must be
checked (S10/S12); absence, parse ambiguity, change or mismatch is unsupported.
st_dev is supplementary, not proof of one mount. Native-host identity, hardware
honesty and all effective filesystem settings cannot be established by these
calls alone; those remain operational evidence obligations. No detection or
capability probe is executed here.

### C. D1/D3/Q1 traceability

| Invariant | Candidate realization / review obligation |
| --- | --- |
| Actual bytes, plain SHA-256, optional claimed hash | Independent Core-owned seal; digest computed by reading its bytes; final canonical identity/size/digest checked. No plugin-executable hash framing or metadata substitution. |
| Atomic exclusive canonical visibility | Same-directory renameat2(RENAME_NOREPLACE); collision never authorizes replacement/adoption. No ordinary rename/replace or cross-mount copy fallback. |
| Durable bytes and full canonical namespace before acknowledgment | Per-edge durable hierarchy, sealed-file barrier, same-directory publication, post-rename inode and directory barriers, then final verification. Full composition is INFERRED/PROPOSED, not experimentally certified. |
| Safe staging and path boundary | Exact assigned Q1 candidate; constrained descriptor operations, regular-file checks, exclusive publication directory/seal and stable cooperative ownership. |
| D3 authorization/committed valid prerequisite/exact pins | Future Workflow coordinator retains all eligibility/pin checks and Workflow-first locking. Store accepts no Session, actor authorization responsibility or DB persistence access. |
| D2/A transaction and crash semantics | Tx1 creation; transaction-free preparation/resolution; Tx2 fresh RUNNING admission; plugin/store work without ordinary transaction/lock; Tx3 atomic official artifact + SUCCEEDED. No automatic retry/recovery/GC or new lifecycle state. |
| D4 evidence and Q1 identity | Existing PublishedPreparedDataDescriptor and completion envelope unchanged. Exact local://staging/<w>/<o>/<c>/output.bin and local://prepared/<w>/<o>/<p>/artifact.bin; independent Core candidate/publication UUIDs, same Workflow/operation IDs. |
| Failure must never become false official success | No published descriptor on incomplete/ambiguous/unsupported publication. Dataset remains flush-only; caller commits only after valid publication and fresh guarded completion. |

### D. Ordered proposed protocol

**Proposed family: Core copy/seal in the final publication directory, then
same-directory exclusive rename.** The private name is
ARTIFACT_ROOT/prepared/<w>/<o>/<p>/.seal.bin; it has no public URI and is never an
official artifact. This placement uses the existing prepared hierarchy and one
extra temporary file, not a new store/entity. Renaming to artifact.bin changes
only one directory's file entries, eliminating a second source-directory barrier.
The publication UUID directory is exclusively created; never reuse an existing
publication leaf or silently allocate a replacement UUID after a collision.

The table is design specification, **not runnable code or a validated recipe**.
Required descriptors are retained until their final uses. Names passed to
mkdir/rename are fixed single components, never plugin paths.

| Handle / symbolic access flags | Object and ownership |
| --- | --- |
| R and chain handles: O_RDONLY + O_DIRECTORY + O_CLOEXEC + O_NOFOLLOW | Checked root and each managed directory, suitable for Linux directory synchronization; O_PATH handles are not used as synchronization handles. Retain identity/mount/ownership data. |
| C: O_RDONLY + O_CLOEXEC + O_NOFOLLOW + O_NONBLOCK | Assigned output.bin, constrained open then fstat regular-file validation; nonblocking avoids waiting on an unexpected FIFO but is not a device/isolation defense. |
| S: O_RDWR + O_CREAT + O_EXCL + O_CLOEXEC + O_NOFOLLOW, mode 0600 | Core's new .seal.bin inside exclusive D (publication directory). fstat regular file, expected UID, one link; keep open across rename. No append/truncate-existing/direct-I/O flags. |
| V: O_RDONLY + O_CLOEXEC + O_NOFOLLOW + O_NONBLOCK | Canonical artifact reopened relative to R, constrained through the entire Q1 path; must equal held S identity and content. |

All managed opens additionally require RESOLVE_BENEATH + RESOLVE_NO_SYMLINKS +
RESOLVE_NO_MAGICLINKS + RESOLVE_NO_XDEV via openat2. The initial root bootstrap
from a trusted host/mount anchor is separately qualified: opening a root on a
different mount cannot simply apply NO_XDEV from the host slash and assume it
works. Only the explicitly qualified root boundary is admitted; descendants must
not cross another mount. Do not use AT_FDCWD or absolute plugin input for managed
operations. S2/S4 support primitives; the complete security argument is in H.

Error groups used below: OPEN = EACCES/EPERM, ENOENT/ENOTDIR/ELOOP, EXDEV,
ENOSYS/EINVAL/E2BIG/EAGAIN and resource exhaustion; CREATE additionally
EEXIST/ENOSPC/EDQUOT; IO = short/zero-progress transfer, EINTR/EIO/ENOSPC/EDQUOT,
read/type/identity errors; SYNC = nonzero synchronization result, including
EINTR/EIO/ENOSPC/EINVAL/EROFS; CLOSE = reported close error. Error groups are
illustrative, not exhaustive; any unexpected error also withholds success.

| Step / preconditions and affected objects | Primitive, atomicity and barriers | Postcondition, errors, possible failure state and permission to advance | Evidence |
| --- | --- | --- | --- |
| P0 Qualify before use: configured root exists and B's operator evidence is available | Acquire R from checked bootstrap; fstat, statx mount-ID/mask, mountinfo/profile checks and supplementary fstatfs. Read-only checks do not prove storage honesty. | Only a matching qualified root/profile may continue. OPEN/mismatch: unsupported; no store writes or successful publication. Root descriptor is retained. | S2/S4/S10–S12; B is PROPOSED |
| P1 Assign staging after authorized Tx1 creation, outside DB work; exact w/o known | Core allocates c; create staging/w/o/c with the per-edge helper below (mkdirat mode 0700, constrained directory open, child then parent barriers). Shared prefixes may be validated/reused; c must be new. | Return existing Q1 output_target convention with mapped local_path. CREATE/SYNC failure leaves nonofficial hierarchy, no invocation/admission success. A plugin output.bin is not canonical; D1 exclusivity is independently enforced for S. | Q1/D2; S1/S2/S17 |
| P2 Later coordinator commits fresh Tx2 RUNNING, then invokes plugin without transaction/lock | Existing PreprocessingCapability receives assigned target; plugin finishes/closes output before returning its existing descriptor. Store only checks expected target equality, not domain transformation correctness. | Invocation belongs only to committing request. Bad/mismatched output: no publication; classified coordinator failure or propagated infrastructure error under D2. | Domain Contract/D3/A |
| P3 Open actual C only after plugin return and target equality | Constrained read open + fstat; require stable regular-file type/size/identity during copy. Reject source hard-link aliases (nlink != 1) in this proposed bounded profile. | OPEN/IO/mismatch: invalid candidate, no canonical artifact. Descriptor stability checks detect some changes; trust/cooperative writers are still required. Continue only with actual readable C. | S2/S4; D1, policy PROPOSED |
| P4 Establish prepared/w/o/p before sealing | For each shared prefix validate existing or mkdirat new; p must be newly created 0700. Apply child/parent helper to every accepted edge, including validated existing prefixes with no trusted durable baseline. Retain D and parents. | Successful barriers establish proposed hierarchy premise. EEXIST for p is collision, not adoption; failed CREATE/SYNC leaves only nonofficial directories. No file publication until all edges pass. | S1/S2/S17; F INFERRED |
| P5 Create S in D | Exclusive constrained creation of .seal.bin with flags above; fstat/type/UID/link checks. File creation is exclusive, not durable yet. | Existing seal or any CREATE/identity error aborts. No overwrite/truncation; only a newly owned regular S may receive bytes. | S2/S4 |
| P6 Copy complete actual C to S | Read byte chunks; drain each successful short write's remainder; count bytes and verify stable C/S identity/size after EOF. No buffers may remain unaccounted for. | IO/cancellation/instability aborts with partial/private seal possible. No domain/descriptor metadata can substitute for bytes. Advancing requires a complete independent copy and no remaining writers to S. | S5; D1 |
| P7 Hash S and validate optional claim | Read S from beginning to EOF with hashlib.sha256; match counted size, held identity and optional claimed digest; freeze digest/size/identity in operation memory. No subsequent byte writes. | Read/hash/claim mismatch: invalid artifact, preserve private data, no publication. Identical size/time checks alone are not proof against hostile writes. | S14; D1 |
| P8 Persist seal and its source name | Complete any application buffer flush, then fsync(S), then fsync(D); retain descriptors. This makes private source-name baseline explicit; neither close nor readback substitutes. | Any SYNC error ends this attempt. Complete seal may remain but acknowledgment forbidden. Continue only with file and D barriers successful under B. | S1; ordering PROPOSED |
| P9 Recheck publication identity and current hierarchy | Reopen/check current root-relative D against retained handles, mount/profile and cooperative ownership; verify S still names the held inode with one link. No check-for-absence authorizes replacement. | OPEN/type/root/mount/name/permission mismatch aborts. Checks do not freeze ancestors. Continue only while all B/H invariants hold. | S2/S4/S10/S12; H |
| P10 Publish exclusively inside D | renameat2(D, .seal.bin, D, artifact.bin, RENAME_NOREPLACE). No replace/exchange/copy/whiteout flags or fallback; S remains open. Live namespace transition is atomic/exclusive under the selected primitive. | EEXIST: preserve occupant, no successful descriptor even if bytes match. EXDEV/unsupported/permission error aborts; EIO/interruption/lost return is potentially ambiguous. Source-name disappearance on success is part of publication, not GC. | S3; durability not implied |
| P11 Account for post-rename inode metadata | fsync(S) again through the retained writable handle; no content change allowed. Conservative barrier covers required inode changes, not a claimed recursive directory flush. | SYNC failure after live publication: unknown/unsupported completion, canonical orphan possible. No acknowledgment or later successful-sync repair of this failed attempt. | S1/S13; conservative PROPOSED |
| P12 Persist final namespace | fsync(D) after P10/P11. Both removed .seal.bin and added artifact.bin belong to D; no other source parent changed. Ancestor construction barriers already completed at P4. | SYNC failure means canonical visibility without established acknowledgment. Success supplies the final namespace premise, conditional on F/B; no DB work yet. | S1/S3; F INFERRED |
| P13 Verify final current evidence | Open V through R's entire canonical path with constrained flags; fstat identity (device/inode while S held, mount, type, UID, link count), count/rehash full bytes; compare size/digest and revalidate retained path identities. | OPEN/IO/any mismatch: withhold descriptor, preserve canonical/private data. Current readback is an integrity check, never the missing persistence proof. Continue only after all comparisons pass. | S2/S4/S14; D1/Q1 |
| P14 Release per-operation resources before return | Close C/S/V and operation chain handles exactly once, retaining store-owned R as applicable. Check errors without retrying close; failure cleanup also closes held resources, preserving original diagnostic. No unlink/rmdir occurs. | Any required close error withholds acknowledgment; published data may remain. No deletion, automatic recovery or ignored error can turn failure into success. | S6; policy PROPOSED |
| P15 Acknowledge | Construct existing immutable PublishedPreparedDataDescriptor: canonical Q1 ref, computed sha256:<lowercase digest>, detached original descriptor metadata. No size/inode/physical path added to persisted DTO. | Allowed only if P0–P14 all passed and the full support/proof boundary is approved/qualified. Otherwise raise a typed error. Reply loss can leave a durable unregistered artifact. | D1/D4/Q1; composition INFERRED |
| P16 Future coordinator completion, separate from store | Only after P15, fresh guarded Tx3 calls existing DatasetCommandService.complete_preprocessing; Workflow-before-operation locks/pins/auth remain caller responsibility. Dataset flushes artifact + SUCCEEDED; caller commits/rolls back. | Failure/ambiguous commit: preserve bytes; never delete possibly official evidence or fabricate FAILED. Exact durable queries require later authorized coordination. No cross-resource atomic transaction. | Existing M2/D2/D3/A–B |

Per-edge helper (architectural pseudocode only):

~~~text
REQUIRE durable reachable parent P and stable cooperative namespace
CREATE child C under P, or validate an allowed existing shared prefix
OPEN C with constrained directory access; verify identity/mount/type/ownership
REQUIRE synchronization of C succeeds
REQUIRE synchronization of P succeeds
ONLY THEN use C as the durable parent for the next component
ON ERROR: close owned descriptors, preserve names, return no publication success
~~~

For CREATE/EEXIST shared-prefix races, re-open the exact component under retained P,
validate it as a permitted managed directory and apply both barriers. A symlink,
non-directory, unexpected owner/mount or exclusive-leaf collision is rejection.
There is no business retry or new publication identity; reconciling the result of
mkdir's reported EEXIST is a constrained existing-prefix branch. No cleanup of
another publisher's path is authorized.

### E. Primitive selection and authoritative evidence

Accessed 2026-10-11. Source identifiers are local to this section. DOCUMENTED is
limited to each stated API property; INFERRED labels composition, PROPOSED labels
design choices, UNKNOWN labels unqualified deployment/proof facts, CONTRADICTED
labels an incompatible mechanism. Kernel/CPython documents and Linux man-pages
are primary references. Some direct man7 requests failed; authoritative indexed
excerpts were available. Tagged man-pages-6.12 source was retrieved for openat2
and link. No fetch failure is reported as a runtime test result.

| ID / exact title and source | DOCUMENTED semantics; protocol application and remaining obligation |
| --- | --- |
| S1 [fsync(2), Linux man-pages](https://man7.org/linux/man-pages/man2/fsync.2.html) | File synchronization does not necessarily persist its directory entry; explicit directory synchronization is needed. Completion/error semantics support individual barriers. Application ordering and recursive reachability still need F's argument and actual filesystem qualification. |
| S2 [openat2(2), man-pages-6.12 source](https://kernel.googlesource.com/pub/scm/docs/man-pages/man-pages/+/refs/tags/man-pages-6.12/man/man2/openat2.2) | Constraints apply across path components, including symlink/magic-link/mount restrictions. glibc lacks an openat2 wrapper in this reference. Binding, supported flags and root bootstrap require review; a descriptor does not freeze later mutations. |
| S3 [rename(2), Linux man-pages](https://man7.org/linux/man-pages/man2/rename.2.html) | RENAME_NOREPLACE refuses an existing destination; ext4 feature support and cross-mount EXDEV are explicit. Same-D use narrows affected namespace. Crash persistence is not supplied by atomic rename alone. |
| S4 [open(2), Linux man-pages](https://man7.org/linux/man-pages/man2/open.2.html) | O_CREAT/O_EXCL rejects an existing name; O_NOFOLLOW alone checks the leaf; descriptors retain object association. Handle flags and regular-file checks are necessary but not hostile-writer isolation. |
| S5 [write(2), Linux man-pages](https://man7.org/linux/man-pages/man2/write.2.html) | Short writes are possible; remaining bytes must be accounted for. Write success is not disk persistence, and errors may surface later. P6 completion and checked later barriers address those distinct obligations. |
| S6 [close(2), Linux man-pages](https://man7.org/linux/man-pages/man2/close.2.html) | Linux can release a descriptor before reporting a close error; repeating close risks a reused descriptor. Closing is resource release, not publication durability; error/cancellation behavior needs binding review. |
| S7 [ext4 General Information, kernel](https://docs.kernel.org/admin-guide/ext4.html) | Documents data modes, journal recovery and barrier dependence on the I/O stack. The proposed ordered/internal-journal profile is a scope choice; effective settings and version-specific behavior remain UNKNOWN. No implicit journal timer is an acknowledgment. |
| S8 [Explicit volatile write back cache control, kernel](https://docs.kernel.org/block/writeback_cache_control.html) | Flush/FUA semantics and propagation obligations explain the hardware assumption. Actual device/controller/remapping compliance is UNKNOWN; filesystem API success cannot independently certify it. |
| S9 [link(2), man-pages-6.12 source](https://kernel.googlesource.com/pub/scm/docs/man-pages/man-pages/+/refs/tags/man-pages-6.12/man/man2/link.2) | Existing destination is not overwritten; both names alias one inode. A hard-link alternative needs alias/link-metadata/source-cleanup proof; it is not this proposed protocol or a fallback. |
| S10 [statx(2), Linux man-pages](https://man7.org/linux/man-pages/man2/statx.2.html) | Returned mask indicates supported data; STATX_MNT_ID appeared in 5.8 and identifies the mount record. A missing mask must not be treated as zero/valid. ABI and stable mount namespace still need qualification. |
| S11 [statfs(2), Linux man-pages](https://man7.org/linux/man-pages/man2/fstatfs.2.html) | ext2/ext3/ext4 share the listed superblock magic. It cannot by itself identify the required ext4 target or effective storage guarantees. |
| S12 [proc_pid_mountinfo(5), Linux man-pages](https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html) | Provides process mount IDs, filesystem type, root, mount and superblock options; IDs may be reused after unmount. Parsing and matching held root identity are proposed checks, not proof of native hardware or immutable mounts. |
| S13 [The errseq_t datatype, kernel 6.10 documentation](https://docs.kernel.org/6.10/core-api/errseq.html) | Error observers track changes; previously seen errors may not reappear for new observers. Hence later successful synchronization/reopening cannot erase a recorded failed attempt. This does not select kernel 6.10. |
| S14 [hashlib, Python 3.12](https://docs.python.org/3.12/library/hashlib.html) | SHA-256 is available for actual byte streams. It proves content correspondence under stable input assumptions, not path confinement, persistence or semantic dataset validity. |
| S15 [os, Python 3.12](https://docs.python.org/3.12/library/os.html) | Provides descriptor I/O, fsync and relevant relative operations; buffered streams need draining. Some EINTR calls resume automatically. No documented openat2/renameat2-flags/statx wrapper here; native bindings need separate review. |
| S16 [ctypes, Python 3.12](https://docs.python.org/3.12/library/ctypes.html) | Native access is possible without a new dependency; explicit signatures, structure layout and errno handling remain implementation proof obligations. No binding was built or invoked. |
| S17 [mkdir(2), Linux man-pages](https://man7.org/linux/man-pages/man2/mkdir.2.html) | mkdirat is directory-relative; EEXIST can denote a symlink or non-directory. P1/P4 must validate/reject rather than assume safe directory existence. Creation alone is not a persistence barrier. |

No-replace rename is the proposed selection **within the authorized design
candidate**, subject to Q2-003 review. A same-directory hard-link alternative
could reduce the rename binding requirement through os.link but would leave
writable inode aliases, change link count, and require an explicit source-lifetime
and post-link persistence policy. It still needs directory/native path checks and
does not solve ancestor durability. Do not link plugin-owned output or silently
switch families if rename is unsupported.

fdatasync is not selected: full fsync keeps required metadata obligations explicit.
Neither a plain rename/replace nor exists-then-rename is an exclusive publication
mechanism on Linux; using either to satisfy D1 is CONTRADICTED by S3. A global
sync, periodic journal commit, O_DIRECT, readback or close does not replace the
ordered proof obligations. No setting changes or privileged volume-wide flushes
are proposed.

### F. Directory and ancestor durability argument

Define Reach(P): a restart can resolve the qualified canonical prefix to P under
B's storage and immutable-namespace assumptions. The base Reach(R) includes the
host's stable mount/root mapping; existence during one process is not the base
proof. It is a required operational premise, currently UNKNOWN for any target.

**Inductive argument, INFERRED:** for each new child C, first complete C's
initialization barrier, then the containing parent's entry barrier. With
Reach(P), successful barriers under the qualified directory contract and no
subsequent mutation imply Reach(C). Descend only after that pair completes.
Apply to prepared, w, o and p; the staging helper follows the same rule. Reused
prefixes receive validation/barriers unless a reviewed durable baseline exists.
The sequence deliberately does not postpone ancestor work until after rename.

With Reach(D), a separately persisted stable inode S, successful same-D exclusive
rename, the additional inode barrier and D's final barrier, the proposed conclusion
is a complete canonical artifact reachable through all established edges.
Source and destination entries are in D; no distinct source parent requires an
additional barrier. Namespace atomicity while running is a separate documented
premise, not a theorem about every pre-ack crash state.

This composition is **not a verbatim guarantee for this entire algorithm in any
single source**. Q2-003 must review the induction, initialization requirements,
same-directory namespace effects and inode/error obligations against a concrete
supported ext4/kernel profile. The actual profile/root/cache/permission premises
remain UNKNOWN, and no durability experiments were run. If a required directory
contract/order cannot be justified, acknowledgment remains forbidden; adding
more successful calls or a finite crash test cannot manufacture missing semantics.

A leaf-directory barrier alone cannot supply Reach(R) or any unpersisted ancestor.
Conversely, once an edge has been established and not modified, this proposal does
not repeatedly synchronize all host ancestors after every file rename. That
optimization is conditional on stable baseline proof; it is not permission to
omit newly created edges or changed namespace parents. No ext4 incidental
co-commit behavior is relied upon.

### G. Crash-window and persistent-state matrix

Labels here describe storage observations, **not new lifecycle statuses**:
PRIVATE = nonofficial stage/seal; VISIBLE = canonical entry but no completed proof;
DURABLE = publication barriers and integrity conditions completed under B/F;
OFFICIAL = subsequent DB commit. A guarantee is always conditional on the named
premises. Possible pre-ack survivors are not promised recovery outcomes.

| Boundary | Process death, OS alive | Kernel/OS crash; power loss with honest S8 stack | Caller/DB conclusion |
| --- | --- | --- | --- |
| Before P1 or before any candidate bytes | No output or only owned directories possible | No candidate/canonical guarantee; interrupted ancestor construction may be absent | No successful publication or official artifact |
| During plugin/staging writes | Partial/private output possible; CREATED/RUNNING may strand | Missing/partial private data or hierarchy possible | Never adopt on restart or automatically reinvoke |
| During ancestor helper, including between child and parent barriers | Current directories may be visible | That new reachability edge is not established; complete canonical chain not guaranteed | Stop; no rename/ack before helper completes |
| Writes complete, before P8 file barrier | Complete-looking private seal possible | Data/size/name may not persist; no crash atomicity promised for private writes | Hash/readback is not acknowledgment |
| File barrier complete, before source-name/D barrier | Stable inode was synchronized; private name currently visible | Name/ancestor reachability still depends on separate completed barriers | No canonical publication |
| P8 complete, before rename | Complete private seal and durable hierarchy premise | Private seal baseline supported under B/F; no canonical entry created by this attempt | No DB completion |
| During P10 or return lost | Canonical or old private name may be observable | Exact pre-ack survivor set not certified by this research; possible canonical/private orphan or unresolved namespace | Publication outcome unknown; inspect only under later authority, never retry/adopt |
| Rename returned, before P11/P12 | Complete canonical entry visible, no Store acknowledgment | Final rename persistence not established; cannot conclude DURABLE | No successful descriptor/DB registration |
| P11 complete, before destination-directory P12 | File/inode barrier completed | Directory transition still requires P12; ancestor success does not substitute | Same withheld acknowledgment |
| P12 complete, before final P13 verification | Namespace persistence premise complete | Conditional reachability/durability follows B/F, but final identity/integrity still unchecked | No descriptor until P13/P14 pass |
| P13/P14 complete, before P15 reply | Verified DURABLE artifact under profile; reply may be lost | Same conditional DURABLE conclusion; permanent media loss/dishonest stack outside profile | Durable unregistered orphan possible; no automatic receipt replay |
| P15 acknowledged, before future Tx3 | Published artifact without official DB row; operation may be RUNNING | Artifact survives under B/F; DB contains only prior committed evidence | Publication is not SUCCEEDED/official DB evidence |
| During Tx3, before commit | File exists; DB uncommitted work may roll back | File remains conditional DURABLE; DB outcome depends on its separate transaction | Never claim SUCCEEDED from file presence |
| Commit sent, acknowledgment lost | DB may or may not have committed | Same DB ambiguity; filesystem does not resolve it | Preserve bytes and query exact producer evidence under later authorized coordination |
| DB commit acknowledged | OFFICIAL artifact plus SUCCEEDED committed atomically by existing M2 boundary | Filesystem and DB each rely on their accepted durability contracts | Valid official success only after all prior obligations; no exactly-once/cross-resource atomicity claim |

A process kill does not evict kernel caches and is not evidence of power-loss
survival. Power loss with dishonest cache completion, permanent media/controller
failure, corruption or later privileged deletion is not solved by this sequence.
The proposed exclusions must be explicitly reviewed rather than silently changing
D1 into a weaker process-crash-only requirement.

### H. Namespace security and concurrency

All untrusted URI components are validated as exact canonical ASCII/Q1 UUIDs and
fixed basenames before physical mapping. Reject traversal, dot segments, encoded
aliases, NUL, backslashes, alternate UUID case/spelling, extra separators,
userinfo/ports/query/fragment and any foreign candidate. Root configuration is
trusted, absolute POSIX mapping and is separately checked; a plugin's local_path
or metadata cannot change authority.

openat2 restrictions cover intermediate components, unlike leaf-only O_NOFOLLOW.
mkdirat/renameat2 operate through retained checked parent descriptors using single
basenames. Final V is opened through R's canonical path, not merely the potentially
stale D descriptor. Compare held S and V identities while S prevents inode reuse.
A removed/replaced directory or changed root/mount/owner causes rejection; never
fall back to a new absolute path to make a check pass.

**Residual limitations are mandatory, not hidden:** descriptors survive directory
renames; checks cannot freeze ancestry or future contents. NO_XDEV does not
qualify the initial mount or hardware. NO_SYMLINKS does not reject hard-link aliases,
so this profile rejects multi-link input and requires one link for the private/
published inode. Link count alone cannot detect an already open writer. Even 0700/
0600 cannot stop a malicious same-UID plugin or privileged administrator. Stable
candidate/canonical bytes and nonretargeting ancestors depend on accepted trusted
cooperative code. Stronger malicious-plugin isolation requires a separate design.

For concurrent cooperative Core operations: shared prefixes can be opened/validated
after mkdir EEXIST; exclusive c/p leaves and exclusive final rename arbitrate
collisions. Existing canonical content is never removed, overwritten or adopted,
even if its hash matches. Different publication UUIDs may produce unregistered
files; store uniqueness does not enforce one official operation or serialize
cross-process plugin execution. Existing coordinator admission/Workflow locks and
M2 uniqueness guard official evidence. No lock over plugin/I/O, lease, claim entity,
background writer, OS advisory-lock protocol or exactly-once guarantee is added.

### I. Failure categories and acknowledgment rules

Typed categories below are **PROPOSED internal exception families**, not new
persisted enums, statuses or DTO fields. Exact class names need future M3 review.

| Failure family / examples | Store result and permitted coordinator meaning |
| --- | --- |
| UnsupportedPublicationPlatform — absent profile, wrong OS/FS/mount, missing feature/mask, EINVAL/ENOSYS/E2BIG, failed root qualification | No success; reject backend availability. No Windows fake durable fallback or automatic provisioning/configuration repair. |
| ArtifactInvalid — foreign URI, missing/nonregular/aliased/unstable bytes, digest mismatch | No success; existing PREPROCESSING_ARTIFACT_INVALID/OUTPUT_INVALID may be used only where later coordinator classifies the failure under accepted rules. |
| PublicationCollision — EEXIST exclusive leaf/seal/final entry | No success, no target inspection-as-adoption, no new UUID attempt. Existing PREPROCESSING_PUBLICATION_FAILED if classified; preserve occupant. |
| PublicationStorageFailure — permission, capacity/quota, read/write/sync/close errors before exposure | Preserve private data; no descriptor. Infrastructure errors propagate where required; no fabricated business-negative result or committed FAILED claim. |
| PublicationOutcomeUnknown — publication in flight/lost result, EIO or failed barrier after exposure, final identity/read failure | Preserve bytes and sanitized phase/producer diagnostic; never register/adopt/retry. No new persistent UNKNOWN operation state. If infrastructure ambiguity prevents an authorized classified failure, leave prior committed state and report blocker. |

Observed EINTR/cancellation aborts the attempt; no explicit retry loop for interrupted
native operations, synchronization or publication is proposed. Completing reported
short-write remainders is completion of one copy, not reinvoking preprocessing.
Python may transparently resume certain calls (S15); future binding review must
make that behavior explicit and preserve cancellation, without adding business
retries. Never retry Linux close. A recorded writeback error cannot be cleared by
reopening or a later successful barrier (S13). Loss of profile/storage confidence
requires operator review, not automatic repair.

Acknowledgment requires every ordered gate, complete identity/digest proof,
successful required resource release and accepted support assumptions. Errors
after visible publication retain an orphan; visibility is never converted into a
successful descriptor by best effort. No automatic unlink/rmdir, GC, retry,
reconciliation, reset or recovery occurs, including on the success path beyond
the source-name removal inherent in rename.

DatasetCommandService.complete_preprocessing's existing docstring already requires
D1 before calling and caller-owned rollback/commit; it does not verify file bytes.
DB flush/commit failure must not trigger deletion of the artifact or a second
failure write in an aborted transaction. Classified preparation failures remain
eligible coordinator-only atomic FAILED transitions under D2/D3; published
orphans do not become official artifacts merely because a failure row is recorded.

### J. Python/public-interface proposal

Reuse the already-roadmapped ArtifactStore/LocalArtifactStore in
src/ai_lifecycle/infrastructure/artifact_store.py when separately authorized.
No implementation file exists or is created now. Keep platform mechanics private
inside that boundary; no backend registry, general provider framework or multiple
implementations are required.

Proposed preprocessing specialization of the roadmap's conceptual put operation:

| Boundary | Typed responsibility; no code or DTO modification now |
| --- | --- |
| Prepare assigned output target | Accept exact Workflow/operation IDs from trusted coordinator, allocate candidate UUID, return existing execution_context.output_target artifact_ref/local_path convention. Local path is execution-only; failure does not claim admission. |
| Publish prepared output | Accept exact assigned target/context plus validated existing ArtifactDescriptor; Core allocates publication UUID and performs P0/P3–P15 outside persistence. Return existing PublishedPreparedDataDescriptor only on success. |
| URI mapping | Pure exact grammar/identity checks independent of OS; physical root/descriptor operations belong only to backend. Neither exists nor generic verify proves durable publication/adoption. |
| Native mechanics | Linux-specific constrained opens, statx/mount matching and no-replace rename hidden from plugin/Dataset and lazily unavailable on Windows. No public handle/ABI flag leaks. |

Descriptor fields and D4 maps remain unchanged. Ephemeral identity/size/barrier
observations stay internal, not a new database receipt, schema entity or transferable
cryptographic certificate. Immutable syntax alone remains forgeable by trusted
native callers; D3's trusted coordinator owns the precondition. Workflow constructs
CompletePreprocessingCommand only from a successful real store call and fresh
pinned context; Dataset receives no plugin/store import or session-free I/O callback.

os provides most descriptor I/O and directory-relative creation; hashlib provides
the digest. Python 3.12 does not document the required openat2, renameat2 flag or
statx interfaces. Proposed stdlib ctypes access needs architecture-specific syscall
identifier/structure layout, signed return/errno, argument lifetime, cancellation,
feature-mask and libc-symbol review. Do not hardcode an unverified universal syscall
number or downgrade flags. No binding/package is implemented or installed here.

```mermaid
sequenceDiagram
    participant W as Future trusted Workflow coordinator
    participant DB as Dataset / caller-owned transaction
    participant P as Trusted plugin
    participant S as Future ArtifactStore
    W->>DB: Tx1 create; commit
    W->>S: Assign staging target outside transaction
    W->>DB: Tx2 fresh admission; commit RUNNING
    W->>P: Invoke outside transaction / row lock
    P-->>W: Existing output descriptor
    W->>S: Seal, hash, persist, publish, verify
    S-->>W: Existing immutable descriptor only if all gates pass
    W->>DB: Tx3 fresh guards; artifact + SUCCEEDED; commit
```

This shows a proposed successful path only. Exceptions and lost acknowledgments
follow I/G; neither the diagram nor the descriptor proves platform qualification.

### K. Windows development and Linux qualification

Windows remains the maintainer's daily environment. Pure DTO/URI/state/orchestration
tests and synthetic service-boundary tests can remain Windows-runnable where
their dependencies allow; test doubles must be explicitly synthetic and cannot
produce a real durable publication for official registration. Native backend
imports/initialization must fail closed on unsupported systems without breaking
pure contract imports or installing Linux.

Actual Linux publication tests require separately qualified native local-ext4
storage. Windows/NTFS has no backend implemented or newly rejected here. WSL2,
Docker Desktop, a VM or a mounted share cannot silently satisfy this target.
No Linux installation, move of the repository or development workflow migration
is required by this design.

### L. Future M3 acceptance criteria and verification plan

**All implementation/runtime checks below are PENDING and not authorized or run.**
No migration is required by this candidate; approved M2 models/contracts stay intact.

- [ ] Human-reviewed protocol/support/error/security boundaries, followed by separate
  M3 implementation/task authority and exact disposable filesystem target permission.
- [ ] Qualification records concrete maintained kernel/libc/architecture/Python,
  ext4 effective options, mount/root/ancestor ownership/durable baseline, native
  block/cache chain and supported failure assumptions. Unknown predicates reject.
- [ ] Unit/contract cases: exact Q1 and producer mismatch rejection; actual seal
  SHA-256 with absent/matching/mismatching claim; detached metadata; short reads/
  writes and zero progress; every injected barrier/native/close error withholds
  acknowledgment; no fallback, adoption, automatic cleanup or invocation retry.
- [ ] Linux integration cases on only an authorized owned target: real regular
  files, all new/reused ancestor levels, symlinks/magic links/nonregular input,
  hard-link aliases, stale/replaced parents, collisions/concurrent publishers,
  unsupported APIs/masks, same-mount identity and separately authorized cross-mount
  rejection fixtures. No privilege/mount changes are implied by this list.
- [ ] Protocol-order assertions plus native binding/ABI review: child-before-parent
  barriers before descent; hash/seal barrier before rename; post-inode/D barrier
  and final identity verification before descriptor/DB completion. A spy trace
  proves implementation ordering only, not real crash durability.
- [ ] Independent architecture/security review against this design and accepted
  D1–D4/A–B/Q1; no DB transaction/lock spans plugin/hash/store calls. Existing
  Dataset rollback/uniqueness/metadata evidence remains distinct from D1 proof.
- [ ] Future coordinator integration, when M4 and exact DB authority are separately
  granted: valid store receipt before completion; classified failure handling;
  publication then DB rollback/stale/ambiguous commit preserves files and never
  fabricates official success. No M2 rerun is implied now.
- [ ] Any process-kill/kernel-crash/power-loss testing needs a separate explicit
  disposable-target/environment grant and safe procedure; none is authorized by
  Q2-002 or ordinary test permission. Finite experiments supplement documented
  semantics and cannot certify arbitrary hardware or replace a missing contract.
- [ ] Execute appropriate repository verification only when code and exact targets
  are separately authorized. Record actual commands, versions, fingerprints,
  PASS/FAIL/SKIPPED and limitations; no inference from historical green tests.

The future acceptance predicate is observable complete bytes + exclusive canonical
identity + supported persistence ordering + no false acknowledgment under failures,
not merely a passing API call, synthetic descriptor, file readback or journal replay.

### M. Unknowns, risks and review blockers

| Obligation | Classification / owner / impact |
| --- | --- |
| Specific maintained Linux/ext4/native-storage target and complete effective profile | UNKNOWN; maintainer/operator. API floors or mount labels alone cannot qualify deployment. Blocks production support and runtime verification, not delivery of a conditional design for review. |
| Root/host-ancestor durable baseline and immutable restart mapping | UNKNOWN for any actual root; operator plus architecture reviewer. Critical if skipped: canonical bytes may become unreachable despite leaf synchronization. |
| Composed per-edge initialization/source/destination/inode proof | INFERRED/PROPOSED; Q2-003 architecture review. Must be accepted on documented premises or revised; no source asserts this whole application algorithm. |
| Honest cache/flush/error chain, unreviewed ext4 features and power-failure boundary | UNKNOWN actual environment; operator/reviewer. Critical durability risk; no invented model, numeric likelihood or weaker D1 wording. |
| Trusted namespace/no same-privilege hostile writer | Existing accepted threat boundary; actual permissions UNKNOWN. Review confirms profile compliance; stronger hostile-code protection would be a new decision. |
| Native Python ABI/platform/error/cancellation qualification | PENDING future implementation review and authorized tests. Incorrect binding is a high-impact risk; no tested native Linux binding exists here. |
| Orphan/stranded lifecycle/commit ambiguity | Accepted architectural limitation; preserve B/D2 and no automatic recovery. Operational frequency UNKNOWN. |

Architecture-review finding: **BLOCKER for resolving Q2/M3**, not a new defect in
approved M2: complete protocol/support acceptance and these critical premises are
still open. Technical Q2-002 design deliverables are reviewable; no implementation
readiness or deployment durability PASS is claimed. If review cannot justify any
required property, Q2-002 must return to authorized revision/BLOCKED as appropriate;
human approval cannot relabel UNKNOWN evidence as DOCUMENTED.

#### Documentation and Git QA — 2026-10-11

Executed read-only Python stdlib assertions through the existing
`.venv\Scripts\python.exe -B -` and read-only Git commands. No application module
was imported. The initial checker counted crash-matrix P rows as ordered steps
(assertion / exit 1); restricting that assertion to D's protocol table corrected
the checker. The complete corrected check passed / exit 0 before the status
handoff and again after final synchronization.

| Executed check | Actual result |
| --- | --- |
| Allowed changes and protected inventory | PASS: exactly five existing execution documents changed; all 121 other inventoried repository files unchanged, including application/tests/migrations/runner, configuration, AGENTS.md and .agent/PLANS.md. No new file or ADR. |
| Accepted implementation identities | PASS: all 85 Python manifest fingerprints and corrected runner SHA-256 match. No runtime verification rerun. |
| Historical and accepted evidence | PASS: prior Q2-001 report, accepted Q1/Q2/direction ranges, complete M2 acceptance/review history, canonical M2 ledger block and historical current.md tail retain their startup hashes. One new canonical design grant; one existing canonical M2 acceptance. |
| Markdown and links | PASS: strict UTF-8/no BOM, final newline, no trailing whitespace/control characters, balanced backtick/tilde fences, consistent new-report table columns; all 114 local file/section links across the five documents resolve. |
| Task schema/status/dependencies | PASS: 22 unique tasks, ten fields each, resolving acyclic dependencies; 13 DONE, 7 TODO, 1 BLOCKED, 1 READY_FOR_REVIEW. Q2-001 DONE only for direction, Q2-002 READY_FOR_REVIEW, Q2-003 TODO, M3-001 BLOCKED. M1/M2 APPROVED and checkpoint IN_PROGRESS retained. |
| Git branch/HEAD/index/worktree inventory | PASS: master / 1dda49138d46a8722284f09bf9f3560de55fee68; byte-identical empty index, same 23 pre-existing dirty paths. Prior edits preserved. |
| git diff --check; git diff --cached --check | PASS: both exit 0; untracked execution docs also checked directly above. |
| Tests/static application checks, native bindings/probes, DB/migrations, provisioning/installs, Git writes | SKIPPED / NOT RUN by architecture-only scope. No artifact payload or runtime storage target used. No deployment or durability PASS implied. |

This QA validates documentation and scope integrity, not the proposed storage
protocol. Source-access limitations are recorded in E. Execution-workflow changes
only correct its stale current gate; its execution/resume rules are unchanged.

### N. Q2-003 human review checklist and decision request

- [ ] Confirm the bounded primary design candidate, continued Windows development,
  undecided deployment and separate qualification of virtual/shared storage.
- [ ] Review same-directory seal/rename family, exclusive leaf/collision behavior
  and deliberate exclusion of automatic hard-link fallback.
- [ ] Review B/F's full root/ancestor/inode/directory argument and complete crash cuts;
  identify any unsupported guarantee before accepting a complete protocol.
- [ ] Resolve the actual support/qualification boundary, storage/error assumptions
  and cooperative security obligations without weakening D1/Q1.
- [ ] Review Python/private native boundary, existing DTO/envelope preservation,
  failure classification, no automatic retries/GC/recovery and separate Tx3.
- [ ] Confirm all future tests/probes/provisioning/DB/Git operations require their
  own authority; neither interface abstraction nor design review certifies a backend.

Exact next human decision: **review this Q2-002 candidate for Q2-003**, and either
request bounded revisions/further evidence, retain Q2 BLOCKED, or explicitly
identify a complete acceptable protocol/support scope only after the critical
proof obligations are resolved. No approval is proposed as already granted.
Any conditional acceptance must state unresolved qualification gates honestly and
cannot claim supported production deployment or authorize M3 by implication.

STOP. Q2-003 remains TODO / human approval PENDING. M3 remains BLOCKED until
separately accepted complete publication design and explicit M3 implementation
authority. No automatic next task, runtime experiment or code follows.


## Q2-002 Evidence Hardening — C1–C4

Recorded 2026-10-11 (Asia/Bangkok). One architecture-only evidence-remediation
pass under the [canonical grant](checkpoint-4.2b-tasks.md#q2-002-c1c4-evidence-hardening-grant--received-2026-10-11).
**Recommendation: Q2-002 remains READY_FOR_REVIEW after the documentation checks
recorded below; Q2-003 may consider conditional architecture acceptance, not
target qualification, implementation conformance or deployment certification.**
No critical ordering contradiction requiring a P0–P16 redesign was found.
Q2 overall and M3 remain BLOCKED; Q2-003 TODO / NOT APPROVED.

### A. Scope and baseline design identity

C1–C4 are the only hardening targets. The complete
[original detailed design](#q2-002-detailed-linuxext4-candidate-protocol--2026-10-11),
including P0–P16, is preserved verbatim. Its startup normalized UTF-8 section
SHA-256 is e26f1218ca7e6da74bb564748c33b6c68db6f8b948e07ec1c0277f6dc1665ed7.
This appendix supplies explicit obligations and gate separation, not a replacement
algorithm or new DTO/interface/backend. Earlier S1–S17 identifiers below refer to
the original design's [exact-title/URL evidence register](#e-primitive-selection-and-authoritative-evidence).
H1–H3 are the narrowly added references in I.

Startup Git: master / 1dda49138d46a8722284f09bf9f3560de55fee68; same 23 dirty paths,
empty index with SHA-256
93a003002bd94266e993dbe532ba34c71c4c1112e112706ed4a25131eeccdee6.
All 85 accepted Python fingerprints and corrected runner match. Artifact-root
paths were excluded from fingerprint file reads in this pass. No unexplained
content/status conflict; M1/M2 APPROVED, Q2-001 DONE, Q2-002 READY_FOR_REVIEW before
the authorized revision, Q2-003 TODO, checkpoint IN_PROGRESS.

Architecture-review applies. DatasetCommandService.complete_preprocessing and
PublishedPreparedDataDescriptor were reinspected: the former requires D1 already
satisfied and only flushes atomic completion; the latter is syntax, not a storage
certificate. Existing synthetic persistence tests remain no evidence for C1–C4.
No relevant owner, state, pin, transaction, provenance or URI contract changes.
The prior Windows verdict C and Q2-001 research remain unchanged. Windows remains
the development OS; native Linux/local ext4 remains the primary design candidate,
and deployment OS/filesystem remain UNDECIDED.

### B. C1 — Composed durability proof audit

Use the original handles: R = qualified root, P = an already established parent,
C = its directory child (distinct here from the original candidate-file handle),
D = publication leaf, S = Core's independent seal, V = final reopened artifact.
Reach(X) means the configured post-restart mapping resolves the canonical prefix
to the intended directory/inode, not merely that a current descriptor can access
a detached object. It includes normal recovery on the qualified storage stack,
stable host/mount mapping and no subsequent authorized mutation of that prefix.

The argument uses three separate premises: the Linux file/directory synchronization
contract (S1), persistence/replay consistent with that contract on the selected
journaled ext4 profile (S7/H1), and honest end-to-end storage acknowledgments (S8).
None is replaced by an OS label, journal mode, readback, or an untested syscall.
The following is a composed proof audit, not a quotation of an application-level
guarantee from a manual.

| Invariant / obligation | Preconditions | Ordered primitive / barrier | Evidence | Reasoning to next invariant | Classification | Remaining uncertainty | If not established |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C1-01 Reach(R), base case | Existing root; durable host ancestors on their own filesystems; reproducible mount/root mapping and stable ownership | P0 acquires and identifies the qualified root; prior authorized provisioning/qualification must already establish the base | S1/S4/S10/S12; C2 checklist | A live R alone cannot establish its containing host names or recreate a mount after restart. Root mountpoint topology is part of the base, not an omitted recursive fsync | PROPOSED prerequisite; actual baseline UNKNOWN | Actual host path, provisioning evidence and restart mapping absent | Reject unsupported before store writes; Gate B unsatisfied. No inference from an existing directory |
| C1-02 Initialized child | Reach(P); accepted new or verified shared C; checked descriptor to the right directory | P1/P4 helper: mkdirat or allowed existing-prefix branch, open/validate C, fsync(C) | S1/S2/S17 | Child's required directory state must be persistent before relying on its parent link. Synchronizing C is not recursively synchronizing the name inside P | DOCUMENTED object-level primitive; application order INFERRED | Actual directory-sync semantics/health must match qualified profile | No descent or acknowledgment; preserve nonofficial hierarchy |
| C1-03 Reach(P) implies Reach(C) | C1-02 complete; parent identity retained; no retarget/unlink; parent synchronization contract honored | Then fsync(P), before using C as parent | S1; S7/H1 for replay context | Persistent C plus persistent P-to-C entry plus already persistent P prefix establish the next edge; induction repeats from R through prepared/w/o/p | INFERRED composed implication, not DOCUMENTED whole protocol | Target must honor metadata/namespace barriers; no claim of arbitrary pre-ack survivors | If directory-entry or initialization semantics cannot be justified even conditionally, Gate A fails; Q2-003 cannot accept this ordering |
| C1-04 Existing prefixes without a trusted baseline | Begin at Reach(R), not at an arbitrary deepest existing directory; accepted owner/type/mount | Top-down validation and child/parent pair at each reused edge in P1/P4 | S1/S2/S17 | Existence or EEXIST is not reachability evidence. The same edge proof applies after checking a permitted prefix; no different publication family is needed | INFERRED; validation policy PROPOSED | Unknown root cannot be repaired by syncing only lower prefixes; prior errors must not be ignored | Reject unknown base or any failed barrier; exclusive c/p leaves are never adopted |
| C1-05 Stable actual seal bytes and source name | Reach(D); exclusive S; completed copy/hash; no writer to S | P6/P7 then P8 fsync(S), fsync(D) | S1/S4/S5/S14 | S's bytes/required metadata and its private name have separate baselines. Hash is content correspondence only. The plugin candidate name is not the rename source | INFERRED from documented primitives; stable-writer premise explicit | Source stability remains cooperative; exact target persistence UNKNOWN | Withhold success; private seal/partial data may remain |
| C1-06 Exclusive live canonical transition | Same held D on both sides; fixed distinct names; S remains held; no foreign replacement | P9 checks, P10 renameat2(D,.seal.bin,D,artifact.bin,RENAME_NOREPLACE) | S3 | One containing directory's entries change; the named inode and directory metadata may also change. No independent staging-source parent is modified | DOCUMENTED no-replace behavior; affected-object reasoning INFERRED | Lost return or I/O failure may leave unresolved exposure | No overwrite/adoption/retry; collision fails, ambiguous exposure is preserved |
| C1-07 Renamed inode obligations | P8 stable contents; no later byte writes; retained writable S | P11 fsync(S) after successful P10 | S1/S3 | Conservative coverage for relevant inode metadata. It does not prove D's names, and is not claimed indispensable on every ext4 implementation | PROPOSED conservative step; object-level synchronization DOCUMENTED | Exact kernel's metadata handling is not inspected/certified here | Keep P11; any failure withholds acknowledgment. Removing it requires a separately reviewed revision |
| C1-08 Durable final name through full chain | C1-01–07; all prior edges unchanged; successful P10 and P11 | P12 fsync(D) after rename/inode barrier | S1; S7/H1; S8 | Persist both private-name removal and canonical-name addition in the same D. Together with Reach(D) and stable S this yields reachable complete canonical bytes after supported restart | INFERRED conditional end-to-end result | Not a promise for incompatible recovery modes or dishonest storage; concrete premises still UNKNOWN | No P15/DB completion. No additional successful call repairs a failed attempt |
| C1-09 No missing second-parent barrier | Seal and final names both in D; rename moves a regular file, not a directory | P8 source-name baseline and P12 final D barrier | S3; original D/F | The source-parent and destination-parent obligations refer to the same object D. Copying C earlier does not rename/unlink C. P11/P12 cover changed required inode/D metadata | INFERRED audit result | A future cross-directory variation would invalidate this audit | Do not implement such a variation under this protocol |
| C1-10 Post-barrier integrity and acknowledgment | All persistence gates passed; current canonical mapping and bytes match held S | P13 canonical reopen/hash/identity, P14 checked resource release, then P15 | S2/S4/S6/S14; original I | Verification rejects a detected mismatch; it supplies no missing persistence. Read-access timestamps are not required content/reachability evidence; no further byte/name mutation is allowed | PROPOSED acknowledgment predicate; durability remains INFERRED | Unobserved equivalent-privilege mutations excluded by C4, not detected by a hash theorem | Any comparison/close error, cancellation or UNKNOWN proof means no successful descriptor |
| C1-11 Errors and ambiguous rename | Every required result observed; no ignored error or lost phase ownership | Stop on failed/unknown create/copy/sync/rename/close; no business retry or later-sync rescue | S1/S3/S6/S13; original I | Successful later observation cannot retroactively complete an aborted attempt. Namespace success before reply loss can leave an unregistered artifact | PROPOSED fail-closed rule; error APIs DOCUMENTED | Interruption's exact effect is call/platform dependent, not universally “unchanged” | Preserve data and safe phase diagnostic; do not publish a descriptor or invent a persistent UNKNOWN state |
| C1-12 Publication before official completion | P15 valid; trusted coordinator fresh guards/pins/Workflow-first locks | P16 separate caller-owned Tx3, artifact plus SUCCEEDED atomically | Existing M2 service and Module Interfaces §86 | Filesystem and DB have separate acknowledgment boundaries; an orphan is permitted, false registration is not | Existing accepted D1–D4; application sequencing INFERRED | DB commit acknowledgment loss remains independent ambiguity | No byte deletion, fabricated FAILED, automatic recovery or exactly-once claim |

**C1 result:** the induction is conditionally justified at the object/edge level.
No unbarriered new prepared ancestor or second source parent was identified in
P0–P16. Successful child/parent barriers are sufficient for the next edge only
with Reach(P), the supported directory persistence contract and stable namespace;
they are neither a recursive guarantee nor proof that the actual environment
satisfies that contract. P11 remains conservative; it cannot replace P12.
Journal recovery provides context for committed metadata, not a substitute for
the explicit seal or directory barriers.

The failure implication is precise: without durable child initialization or
persistent P-to-C linkage, Reach(P) does not imply Reach(C); without persistent
D's post-rename entries, a durable S does not imply a durable canonical name;
without Reach(R), neither proves canonical reachability after restart. Those are
Gate A logical obligations, not problems to hide behind later runtime tests.
With their documented premises and C4's explicit assumptions retained, this
audit finds no contradiction to conditional architecture consideration.
The original G crash matrix remains applicable: pre-ack rename survivors are
unqualified, process death is not power loss, and acknowledgment loss creates
ambiguity without retry authority.

### C. C2 — Operational qualification requirements

R = directly checkable by a future backend; O = operator/deployment evidence;
T = explicit architecture/trust assumption; U = unresolved fact that currently
blocks any actual support claim. A row's primary class does not claim it was
checked now. All actual Linux target predicates remain unobserved.

| ID / required evidence before real publication | Primary class | Future evidence / rejection rule | Gate and safe deferral |
| --- | --- | --- | --- |
| C2-01 Native Linux and maintained kernel/configuration | O | Identify host/runtime, maintained kernel build/config, architecture, libc and Python. uname/API availability alone cannot exclude a VM/container/host translation layer. Unknown/incompatible target is unsupported | B: the candidate is conditional; no version or actual host selected |
| C2-02 Opened root's ext4 mount identity | R | Require returned STATX_MNT_ID and corresponding current process mountinfo record, filesystem type ext4, supplementary device identity and root/mount topology. 0xef53 alone is insufficient (S10–S12). Missing/ambiguous/mismatching data rejects | B plus C's implementation of checks; no live mount examined |
| C2-03 Effective journaling/data mode/features | O | Evidence for original B's internal journal, data=ordered, normal recovery, effective options and relevant superblock features. mountinfo is useful but not necessarily a complete effective configuration. Unreviewed fast-commit or other feature behavior requires qualification, not default acceptance | B: instance facts may be deferred; Gate A retains explicit required semantics, not presumed journal co-commit |
| C2-04 Existing root and host-ancestor baseline | O | Record canonical root, mount anchor and each necessary host/root namespace edge; evidence of prior authorized persistent provisioning and correct boot/recovery mapping. Durable on-disk names and reconstructed mount attachments are different obligations; root existence/readback is insufficient | B: no new root creation or provisioning is implied |
| C2-05 Current descriptor/object/access checks | R | Verify required root/chain ownership, object types, mount membership and effective access against qualified profile; new 0700/0600 objects checked, existing permissions unchanged. Mode bits alone do not establish every ACL/capability/access fact | B/C: reject mismatch; no new ACL/security policy |
| C2-06 Stable mapping and lifetime namespace control | T | Trusted operations do not move/remove/retarget roots, managed ancestors or canonical inodes during publication and later official use. Current checks are not a lock against equal authority | A must explicitly accept this existing trust boundary; B demonstrates operational compliance |
| C2-07 Same qualified mount | R | Staging, seal and canonical descent stay on R's admitted mount; constrained opens, returned mount IDs and same-D rename enforce the local requirement. st_dev alone or same underlying device does not authorize bind-mount traversal | B/C: EXDEV or detected mount change rejects; no copy fallback |
| C2-08 Flush/cache/error chain | O | Document filesystem/block drivers, remapping/controller/cache/device chain and supported power-loss assumptions. S8 requires propagation through lower layers; an fsync return cannot independently attest physical honesty | B: actual chain UNKNOWN; Gate A must first accept the explicit storage-failure boundary |
| C2-09 Ordinary identity and cooperative writers | T | Trusted synchronous in-process plugin closes writers before return; Core alone cooperatively manages names, seal has no competing writer. No hostile same-UID/admin isolation claim | A/C4 first; B establishes actual ownership/access and operating practice |
| C2-10 Required API and sync availability | R | Matching reviewed binding/profile and successful required call results with all flags retained. Missing symbol/API/mask, unsupported directory sync, security denial, or I/O error withholds publication; a disposable feature test requires separate permission | B/C: feature floors are not a selected release or complete qualification |
| C2-11 Error/health confidence | O | Operator evidence must address known prior writeback faults, recovery/mount changes and storage-health incidents; S13 means a new descriptor's clean result need not reproduce an earlier observed error. No automated repair/requalification | B: absence of current error alone is insufficient historical-health evidence |
| C2-12 Actual eligible deployment record | U | No concrete target, durable root baseline, hardware assurance or qualification outcome exists in this Windows session. Reject any real D1 claim until the preceding predicates have identified, current evidence | B: UNKNOWN remains UNKNOWN; do not convert this appendix into a qualification record |

A qualification record is an evidence obligation, not a new database entity,
configuration setting or public DTO. The future backend must compare directly
observable facts to that reviewed record and reject missing, stale, contradictory
or unverifiable mandatory predicates. Detection cannot prove invisible hardware
behavior; operator evidence and the explicitly accepted trust/failure model remain
necessary. If eligibility is lost during an attempt, no successful acknowledgment
is returned and no automatic platform/configuration repair or retry follows.

Mount IDs are runtime namespace identifiers and may be reused after unmount
(S12); do not require the same numeric ID across a reboot as durable identity.
A future restart must instead map the recorded logical root to the intended
filesystem/root under qualified operator control, then establish fresh runtime
identity. Bootstrap may admit the one qualified root mount boundary from its
trusted host anchor; NO_XDEV is mandatory for managed descendants. The original
P0 does not authorize unconstrained traversal of arbitrary host paths.

Conditional architecture acceptance settles the rule and assumptions.
Target qualification establishes that a specific instance meets them.
Implementation conformance establishes that code executes the rule correctly.
Any certification claim must additionally name the evaluated implementation,
qualified storage stack, supported failure envelope and evidence limits; no
universal hardware certification follows from any of these gates.

### D. C3 — Native ABI and syscall obligations

No binding is selected, built or called. The original J proposes a private Linux
adapter and discusses ctypes; this matrix specifies obligations rather than a
new public API. Each chosen architecture/libc path requires its own reviewed
headers, constants, structure sizes/offsets/alignment and call signatures. Never
assume one syscall number, C type width, packed layout or wrapper availability.
Failure must preserve original I's categories and no-retry policy.

| Operation / documented mechanism | Descriptors, arguments and critical flags | ABI / success / errors / cancellation obligations | Future conformance evidence; unsupported outcome |
| --- | --- | --- | --- |
| C3-01 Root bootstrap and constrained openat2 (S2) | Trusted anchor/root admission at P0, then only checked directory FDs and validated relative components; original D's O flags and BENEATH/NO_SYMLINKS/NO_MAGICLINKS/NO_XDEV unchanged | Review zero-initialized open_how and correct size, flags/mode/resolve widths. Nonzero mode only with creation; never discard flags/shrink requirements to fix EINVAL/E2BIG. Success is FD >= 0, including 0; ENOSYS/missing binding is unsupported. ELOOP/EXDEV/EAGAIN reject this attempt; manual retry permission is not this protocol's policy | Header/layout/call review, pure parameter/return tests, later authorized native escape/symlink/mount and unavailable-feature cases. No ordinary-open fallback or host-slash NO_XDEV shortcut |
| C3-02 statx against held objects (S10) | Valid held FD, non-NULL empty pathname plus AT_EMPTY_PATH; request STATX_MNT_ID explicitly. All identity fields consumed require supported results or a separately reviewed fstat check; never treat missing fields as zero evidence | Match complete output struct ABI/reserved layout; validate return before reading, then returned stx_mask, not requested mask. Use ordinary MNT_ID for mountinfo matching, not a newer UNIQUE ID silently substituted. A metadata query/AT_STATX_FORCE_SYNC is not P8/P12 durability. 0 success, -1 failure on libc path | ABI and missing-mask/output tests, live FD-to-record identity on authorized target; unavailable/mismatching result rejects. Empty string avoids assuming NULL-path support on older APIs |
| C3-03 mountinfo/profile matching (S12) | Same process mount namespace as held R; parse separator, escaped path fields and relevant per-mount/per-superblock data | Mount record/ID may change or be reused. Validate unambiguously against held-object evidence and reviewed profile; do not infer all effective settings or hardware identity from a row | Parser fixtures, inconsistent/reused-ID cases and qualified-target review. Unknown facts stay operator obligations; ambiguous mandatory match is unsupported |
| C3-04 mkdirat and directory opening (S17/S2) | Held established P, single validated component, 0700 request; constrained read/directory FD for C; unique c/p cannot be reused | 0 success; EEXIST shared prefix requires checked existing-branch behavior, not success assumption. EBADF/EFAULT/unexpected type/UID/mount means no progression. Keep FD ownership stable through child/parent barriers | Existing/non-directory/symlink/concurrent shared-prefix fixtures and every barrier error; no new identity after exclusive collision |
| C3-05 Copy and hash (S5/S14/S15) | Original checked regular C and independent writable S; retained buffers/FDs; counted short-write remainder; SHA-256 from S and final V | Review signed ssize_t/size limits if using native I/O, never wrap a negative result into a large byte count. EOF/short read/zero write, exceptions or changed identity cannot fabricate completed bytes. No external writer or unowned buffer lifetime | Boundary/short-transfer/error/hash/metadata tests, later real-byte tests. stdlib support does not establish runtime target eligibility |
| C3-06 renameat2 no-replace (S3) | Same held D for both dirfds, fixed .seal.bin/artifact.bin strings, exactly RENAME_NOREPLACE; retained S | Review libc symbol signature (int return, unsigned flags), or separately reviewed syscall path. 0 success; EEXIST collision; EINVAL/ENOSYS/unsupported errors or EXDEV fail closed. No replace/exchange/link/copy fallback. Once invoked, lost result/cancellation or uncertain EIO must be treated as possibly exposed, not “nothing happened” | Native no-overwrite/collision/held-FD and error/lost-return review on authorized target. No repeat of rename or new UUID attempt to disambiguate |
| C3-07 fsync file and directory (S1) | Original S writable and R/chain/D read-directory handles, not O_PATH; application buffers drained; ordering P1/P4/P8/P11/P12 retained | 0 only is success. EINTR/EIO/space/quota/unsupported-type errors abort; EOPNOTSUPP if surfaced is also failure, not an invented universally listed errno. Preserve first error and phase; do not rescue with fdatasync/global sync/reopen or a subsequent successful call | Ordering/error injection plus independently reviewed qualified file/directory behavior. Native sync availability alone never certifies the storage chain |
| C3-08 Resource release (S6) | Explicit ownership ledger for every returned FD and retained Python buffer/library reference; no foreign thread closes/reuses FDs during calls | Release each owned FD once. Linux close error does not authorize retry. If result delivery is interrupted after a creating call, no acknowledgment; report ownership uncertainty rather than unlinking or assuming no effect | Success/failure/cancellation/resource-lifetime review and tests; no ignored required close error or automatic data cleanup |
| C3-09 libc/syscall/ctypes boundary (S16/H2/H3) | Fixed and variadic arguments typed for chosen ABI; buffers and structures alive and unchanged throughout; no implicit pointer/int truncation | libc wrappers and libc syscall report -1 plus errno; raw kernel negative-error conventions are different and architecture dependent. Do not decode both as one convention. Configure signed restype/arguments and thread-local use_errno behavior, capture errno immediately only on failure. ctypes defaults/GIL behavior supply no namespace lock | Independent ABI/header review, signed returns, FD 0, errno isolation, pointer-width/lifetime tests on each supported build. Unknown ABI or unavailable symbol is unsupported; no new dependency selected |
| C3-10 Interruption and cancellation across all phases (S15/S16; original I) | Caller owns attempt and handles until synchronous native completion; no background publisher whose result is abandoned then treated as success | Specify which stdlib wrappers resume EINTR and which native path reports it; signals/exception may be delivered after side effects. No guarantee that cancelling Python undoes a syscall or immediately interrupts storage I/O. No explicit native retry; observe safe phase, withhold descriptor and preserve possible exposure | Wrapper behavior, exception-after-native-success and lost-result tests; distinguish libc/CPython transparent resumption from prohibited business retry. No new worker/cancellation framework |

These are mandatory Gate A safety/error semantics with Gate C concrete ABI
proofs. A reviewer must not defer the meaning of success, the preservation of
security flags or ambiguous-publication policy to “whatever the binding does.”
The chosen binding's architecture-specific implementation/testing may be deferred
because it cannot issue a real successful descriptor until qualified and reviewed.

### E. C4 — Namespace threat-model matrix

| Actor / event | Inside supported boundary? | Mechanism and exact protection | Cooperative assumption / remaining risk | Required failure behavior |
| --- | --- | --- | --- | --- |
| Untrusted URI/identifier strings | YES | Original H's exact Q1 grammar, Core IDs/fixed names, assigned-target equality before descriptor-relative mapping; no plugin absolute path as authority | Validation is pure; metadata must not override mapping | Reject malformed/foreign/encoded/traversal forms before physical work |
| Accidental symlink/magic-link insertion or path traversal | YES, rejected input/state | openat2 constraints apply during the lookup; O_NOFOLLOW alone is not the whole-path mechanism (S2/S4) | An attacker with equivalent authority can bypass application calls; protection is confined to these operations | ELOOP/EXDEV/EAGAIN or detected mismatch withholds success; no weaker reopen |
| Unexpected FIFO/socket/device/directory/hard-link input | YES, reject unexpected object | Required type/UID/link checks and original constrained flags; O_NONBLOCK reduces FIFO wait risk, not hostile-device isolation | Link count is not proof that no process already holds a writable descriptor | Reject mismatch; no candidate adoption or claim of sandbox protection |
| Unexpected descendant mount crossing | YES, reject | NO_XDEV includes bind mounts during managed lookup; held mount evidence compared to qualified profile | Does not prove native-host identity or prevent later privileged mount change; bootstrap is separate | Reject crossing/missing or changed mount evidence |
| Benign concurrent Core publishers | YES | Checked shared-prefix branch, unique c/p creation, exclusive seal and no-replace canonical transition | Publishers may add own leaves but never retarget/remove established prefixes or mutate another seal. File exclusivity is not distributed lifecycle exactly-once | Collision fails; preserve occupant and possible orphans, no automatic cleanup/retry |
| Trusted synchronous in-process plugin | YES as trusted code | Core chooses target and independent S; hash/final identity check reduce accidental input mismatch | Plugin obeys returned-target/closed-writer contract and does not mutate Core namespace. Core copy is not OS-enforced protection from that same code | Classify invalid output or propagate infrastructure error; no false descriptor |
| Malicious same-UID plugin/native code | NO | No enforced isolation supplied by 0700/0600, directory FDs or in-process interfaces | Can access names/inodes/process memory or open writers; checks cannot freeze bytes or namespaces | Detected violation rejects; there is no promise to detect all such attacks or retain D1 under this excluded condition |
| Malicious external equivalent-privilege process | NO | Same lack of isolation; descriptor association is not revocation of its authority | Can rename/unlink/retarget ancestors or write inodes before/after validation | Reject detected violation; do not market the profile as hostile equal-privilege safe |
| Privileged administrator/root/mount operator | NO as adversary; trusted operational role only | No application mechanism forbids mount/root replacement or later deletion | Stability over publication and official lifetime is an explicit operational premise | Detected profile loss rejects; no elevated repair/security-policy change |

**Descriptor/path gap:** S4 documents stable association with a directory even
after rename. A held R or D therefore may remain usable after its configured
pathname no longer reaches it. P9/P13's root-relative rechecks detect some changes
below R; they do not prove that the host pathname still names R, nor prevent a
change after the last check. Original H's rejection wording applies to a
**detected** mismatch, not universal detection of every mutation. Its explicit
stable-root/ancestor premise and same-privilege exclusions are essential.

This is a clarification of the existing B/H trust boundary, not stronger
isolation or a weaker D1. Returning a correct file from a detached directory
would not satisfy canonical reachability on an eligible target. Such a mutation
violates the support precondition; a claim to tolerate it would require a new
architecture decision and enforceable protection. No sandbox, process split,
ACL policy, new locking infrastructure or plugin privilege change is proposed.
Equivalent-privilege hostility cannot safely be “tested away” or deferred as a
Gate C implementation detail.

### F. Critical evidence gaps and severity

| Finding / severity | Evidence and impact | Required disposition |
| --- | --- | --- |
| EH-01 — OBSERVATION: conditional C1 ordering is coherent | Original D/F/G and C1-01–12; full reachability is INFERRED, with explicit root, synchronization, recovery and storage premises. No missing new-parent or distinct source-parent barrier identified | Gate A must review the proof and precise premises; no claim that every deployment or implementation is supported |
| EH-02 — OBSERVATION: root/path rejection language needs bounded reading | Original H already states descriptor-survival and inability to freeze ancestry; S4 and C4 make clear that checks reject detected changes only | Clarified here without modifying P0–P16 or introducing another root algorithm. Gate A must accept the cooperative boundary, not an equal-privilege isolation claim |
| EH-03 — BLOCKER for actual support/certification, not conditional-design readiness | No actual Linux/root/ext4/cache-chain qualification; C2-01–12 remain unobserved or UNKNOWN | Gate B required before any real D1 support claim; current Windows machine is not substituted |
| EH-04 — BLOCKER for claiming implementation conformance, not a current code defect | No ArtifactStore/native binding exists; C3 behavior/ABI/order/error paths unimplemented and untested | Gate C under separate M3 and exact-target authority; no change to accepted M2 or reliance on its synthetic descriptors |

No new MAJOR or BLOCKER contradiction in the conditional P0–P16 architecture was
identified by this bounded review. EH-03/04 are real evidence blockers for later
claims, not hidden logical gaps deferred to tests. The existing Q2/M3 governance
blocker remains until actual human decisions are recorded. If Gate A review
rejects any necessary C1 implication or security premise, Q2-002 requires revision
or BLOCKED status; do not proceed with a “conditional” label covering broken logic.

### G. Gate A/B/C decision matrix

| Remaining item | Correct gate | What must be resolved / why deferral is safe or forbidden |
| --- | --- | --- |
| C1 per-edge induction, P8/P11/P12 order, no missing affected namespace and post-ack definition | A — conditional protocol architecture | Not deferrable. Accept the explicit supported file/directory/recovery premises and reasoning, or require revision before Q2-003 acceptance. “Tests will prove it later” is not a resolution |
| Root baseline meaning and allowed bootstrap boundary | A for rule; B for instance evidence | A must specify no root-existence shortcut and top-down proof. Actual host paths/mount/restart provenance may await B because no real publication is permitted without it |
| Storage-failure and security envelope, no equal-privilege isolation, no retries/recovery | A | Not deferrable or silently weakened. Review D1 against the explicit storage-honesty/cooperative-namespace premises; no process-crash-only reinterpretation |
| Particular maintained Linux/ext4 version, options/features, native host, device/cache stack and durable root | B — actual target qualification | Instance facts are absent and deployment is undecided. Deferral is safe only because UNKNOWN denies support and real acknowledgment, not because names/features are assumed sufficient |
| Current mount/ownership/profile/API checks on the actual target | B plus C | B establishes admissibility; C proves checks are faithfully implemented. Neither a mount label nor a passing feature call certifies the other predicates |
| Concrete libc/syscall path, ABI layout/numbers, errno/flags and resource/cancellation behavior | C — implementation conformance | Semantic obligations are already in A/C3; target-specific binding and code evidence require future separately authorized work. Unknown correctness must not acknowledge publication |
| Real-byte SHA-256, no-overwrite, ordered barriers, all failure paths and independent code review | C | Unit/contract and authorized native integration/fault-injection evidence must match reviewed code; no database-synthetic descriptor shortcut |
| Claim about behavior under supported storage failures | B and C after A | Must name qualified stack, implementation and explicit failure model. Finite process/crash tests supplement source/qualification evidence; they do not certify arbitrary hardware durability |

Q2-003 can consider Gate A while deployment remains UNDECIDED. Gate A acceptance
does not mark B/C passed, certify a backend or grant M3. Any future proposed
target that cannot meet the accepted profile requires a new review, not an
automatic platform switch or weakened barrier rule. Roadmap and execution workflow
statuses/rules need no edit because the derived Q2/M3 gate is unchanged.

### H. Specific Q2-003 review checklist and recommendation

- [ ] Accept or challenge each C1-01–12 implication, especially root baseline,
  reused-prefix top-down ordering and the single D publication-parent argument.
- [ ] Confirm that P11 is retained as conservative coverage and P12 remains
  mandatory; no file/readback/journal-timer substitute or unknown-sync success.
- [ ] Accept the explicit qualified-storage failure envelope without rewriting D1;
  insist that actual C2 predicates stay UNKNOWN until separately evidenced.
- [ ] Confirm C3's mandatory ABI/flag/errno/lifetime/cancellation obligations and
  lost-result/no-retry behavior before any binding is authorized.
- [ ] Confirm C4's cooperative root/ancestor/plugin boundary and exclusions;
  no claim that relative opens freeze a host path or isolate same-UID native code.
- [ ] Record a bounded Gate A decision identifying P0–P16, this appendix, the
  support predicates and deferred B/C evidence. Do not record a production target,
  passed qualification or M3 implementation permission by implication.

**Recommendation:** Q2-003 may now consider **conditional architecture acceptance**
of the unchanged protocol plus these explicit C1–C4 obligations. This is not an
agent approval. If the reviewer cannot accept a necessary logical implication or
trust/storage premise, request the exact revision/evidence and keep Q2 BLOCKED;
do not defer it to B/C. If Gate A is accepted, the decision must explicitly retain
B/C as unsatisfied and require a separate M3 instruction. No next task is executed
by this pass.

### I. References, classifications and source limits

Reuse original S1–S17 exact titles/URLs rather than duplicate their full register.
This pass rechecked S1/S3/S4/S10/S12 through primary man-pages indexed text, S2's
tagged source, S7/S8/S13 kernel documents and S15/S16 official Python documents.
Some direct man7 requests and tagged alternatives for fsync/statx/rename were
unavailable; no successful fetch is invented. A candidate ext4 fsync source-code
URL was unavailable and is **not** used to substantiate the argument. No concrete
kernel implementation or future target was audited. Earlier source classifications
and runtime evidence remain unchanged.

| Added reference / exact URL and title | Documented contribution / application / limit |
| --- | --- |
| H1 [3.6. Journal (jbd2), Linux kernel documentation](https://docs.kernel.org/filesystems/ext4/journal.html) | Commit/replay structure explains metadata crash consistency and distinguishes data from metadata persistence; also identifies fast commits. Supports C1's recovery context and C2 feature review, not this full application ordering or an actual target's behavior. |
| H2 [syscall(2), Linux man-pages](https://man7.org/linux/man-pages/man2/syscall.2.html) | libc indirect-call interface and architecture-dependent invocation/error behavior. Supports C3 ABI review; no universal call number, wrapper or layout is selected. |
| H3 [intro(2), Linux man-pages](https://man7.org/linux/man-pages/man2/intro.2.html) | Distinguishes kernel negative-error conventions from C-library -1/errno translation. Supports C3's error-boundary requirement; direct fetch unavailable, primary indexed excerpt available. |

DOCUMENTED is limited to an individual cited guarantee. C1's composition remains
INFERRED; choices/error/trust/qualification predicates are PROPOSED where not
already accepted. Actual instance facts remain UNKNOWN. Treating rename alone
as durability, directory FDs as hostile-writer isolation, or readback/magic/OS
labels as whole-chain proof is CONTRADICTED by the cited limits. Source access
is evidence research, not platform verification. No verbatim external technical
passages are reproduced.

### J. Scope, execution evidence and stop

No implementation, native binding, prototype, filesystem publication/experiment,
artifact-root operation, DB connection, migration, application/static test run,
provisioning, dependency install, security/environment change, new ADR or Git
write occurred. Only relevant Q2 parts of ExecPlan/taskboard/current are edited.
M1/M2 APPROVED, Q2-001 DONE, Q2-003 TODO / NOT APPROVED, Q2/M3 BLOCKED and checkpoint
IN_PROGRESS remain. Windows development and undecided deployment are preserved.

Documentation/Git QA **PASS / exit 0**, executed through the existing
`.venv\Scripts\python.exe -B -` with read-only stdlib assertions and Git commands,
before the final evidence handoff and again after synchronization. No application
module was imported. Historical detailed-design QA remains preserved and is not
this pass's result.

The first complete checker passed / exit 0. An added final threat-matrix count
assertion then failed / exit 1 because it included the header/separator as data;
counting only data rows corrected the checker, followed by a complete PASS / exit 0.
This was a documentation-checker counting error, not a protocol/runtime result.

| Executed check | Actual result for this pass |
| --- | --- |
| Scope and protected fingerprints | PASS: only ExecPlan/taskboard/current changed; 122 other inventoried non-artifact-root files byte-identical. Roadmap/workflow, AGENTS.md/.agent/PLANS.md, configuration, all application/tests/migrations/runner preserved. Artifact-root file reads excluded; tracked placeholder checked only through Git path inventory. No added file/ADR. |
| Accepted implementation identity | PASS: all 85 accepted Python manifest hashes and corrected runner unchanged. No runtime check repeated. |
| Prior design and evidence | PASS: entire original Q2-002 report/P0–P16 retains A's hash; prior Q2-001 research, accepted Q1/Q2/direction ranges, M2 review/acceptance history, prior canonical ledger block and historical current.md tail retain startup hashes. One new canonical hardening grant, previous grants intact. |
| C1–C4 and decision readiness | PASS: ten appendix sections A–J, twelve C1 proof obligations, twelve C2 qualification rows, ten C3 operation/ABI rows, nine C4 threat categories, explicit Gate A/B/C separation and severity/disposition. Reviewability is not architectural approval or platform verification. |
| Markdown and local references | PASS: UTF-8/no BOM, final newline, no trailing whitespace/control characters, balanced fences and consistent appendix table columns; all 120 local file/section links across the five execution documents resolve. External-source access limits are in I; no blanket external-fetch PASS claimed. |
| Tasks and dependencies | PASS: 22 unique tasks, required ten fields, resolving acyclic dependencies; 13 DONE, 7 TODO, 1 BLOCKED, 1 READY_FOR_REVIEW. Q2-001 DONE, Q2-002 READY_FOR_REVIEW, Q2-003 TODO, M3-001 BLOCKED; M1/M2 APPROVED and checkpoint IN_PROGRESS unchanged. |
| Git identity and worktree inventory | PASS: same master/full HEAD and byte-identical empty index recorded in A; same 23 dirty paths. Existing edits preserved. |
| git diff --check; git diff --cached --check | PASS: both exit 0; edited untracked docs also checked directly above. |
| Runtime/native qualification, probes/publication, DB/migrations, tests/static application checks, installs/security changes, Git writes | SKIPPED / NOT RUN by scope. No new technical verification result, target qualification or deployment claim. |

STOP for Q2-003 human review. No automatic further hardening pass, target
qualification, certification or M3 work is authorized.


## Q2-001 comparative publication research — 2026-10-11

**Research deliverable COMPLETE / awaiting human review. Q2-001 platform-direction
gate BLOCKED; Q2 BLOCKED; M3 BLOCKED.** M1/M2 remain APPROVED; checkpoint 4.2B
IN_PROGRESS / NOT YET APPROVED. Q2-002/003 remain TODO and unstarted. No platform
has been selected and no complete publication protocol has been approved.

Authority: direct maintainer attachment
8f3d3e54-9eab-4182-81e2-4deb99f21761/Pasted text.txt; bounded grant transcribed in
the [canonical ledger](checkpoint-4.2b-tasks.md#q2-001-comparative-research-grant--received-2026-10-11).
The architecture-review skill was applied; no architecture-research skill exists
in the repository skill catalog. This is document research and architectural
comparison, not Q2-002 implementation-level planning, runtime qualification,
production selection, or an ADR. Earlier Q2 assessment and accepted D1–D4/A–B/Q1
are preserved verbatim below.

Startup reconciled master/1dda49138d46a8722284f09bf9f3560de55fee68, empty index and
23 existing dirty paths. All 85 accepted source/migration/test fingerprints and
the corrected runner fingerprint match the accepted M2-008 contents. There is no
unexplained approval/content conflict. No application modules were imported and
no database, artifact root, container, VM or filesystem capability was probed.

### A. Existing requirements and constraints

Repository authority remains [Implementation Plan §53](../implementation-plan.md#53-phase-vi--domain-validation-and-optional-preprocessing),
[Architecture](../architecture.md), [Module Interfaces §§59/86](../module-interface-design.md#86-preprocessing-completion-boundary),
[Domain Contract §§12/13](../domain-contract.md),
[Lifecycle Data Model §§16–20](../lifecycle-data-model.md#16-preprocessingoperation),
[Workflow State Model §§34–36](../workflow-state-model.md#34-optional-preprocessing),
the [modular-monolith ADR](../decisions/ADR-001-modular-monolith.md) and
[validation concurrency ADR](../adr/0001-validation-invocation-concurrency.md).
The validation ADR does not create a preprocessing recovery/worker protocol.

| Accepted requirement | Publication-platform consequence |
| --- | --- |
| D1 actual sealed bytes and computed SHA-256, optional claimed hash comparison | Publication consumes a Core-owned stable regular-file copy; plugin metadata or a descriptor cannot certify bytes. |
| D1 atomic no-overwrite publication and crash durability before DB registration | A complete canonical name must appear exclusively, followed by supported persistence of data and every necessary namespace edge; visibility and durability are separate postconditions. |
| D2 operation lifecycle; accepted refinement B orphan boundary | CREATED/RUNNING may strand after a crash; no automatic retry, cleanup, reconciliation, new state, lease or exactly-once promise. |
| D3/refinement A trusted coordinator and caller-owned transactions | Authorization, committed valid prerequisite, exact source/plugin/config pins and fresh state/lock checks stay in Workflow coordination. Expensive plugin/hash/filesystem work holds no ordinary DB transaction or row lock. Dataset completion remains flush-only; caller commits. |
| D4 immutable typed evidence | Requested/applied configuration, summary, output metadata and descriptor metadata retain distinct meanings; filesystem research adds no schema/envelope changes. |
| Q1 exact canonical references | Keep local://staging/<workflow_uuid>/<operation_uuid>/<candidate_uuid>/output.bin and local://prepared/<workflow_uuid>/<operation_uuid>/<publication_uuid>/artifact.bin. UUIDs/fixed names are Core-assigned; the execution-only local path is not an alternative persisted URI. |

Actual interfaces inspected: Dataset's PublishedPreparedDataDescriptor explicitly
states that syntax is not durability proof; CompletePreprocessingCommand checks
producer identity. DatasetCommandService.complete_preprocessing validates
RUNNING and aggregate provenance, inserts the artifact and flushes SUCCEEDED
together; it performs no artifact I/O and delegates authorization/transaction
ownership to its trusted caller. PreprocessingExecutionOutcome checks exact
Workflow/source/plugin/config identity and terminal evidence. Existing integration
tests use synthetic descriptors. No ArtifactStore/LocalArtifactStore implementation
was found. This assessment does not reopen accepted M2 or infer D1 from its tests.

**Prior Q2 blocker, precisely:** Windows verdict C was insufficient evidence for
the whole newly created prepared/Workflow/operation/publication ancestor chain
plus final entry after a system/storage crash. File flush, current readback and
a successful directory-handle flush probe did not establish the required scope
and ordering. The path-move candidate retained a namespace race under controlled
root assumptions; real reparse rejection fixtures and the alternative native
handle-rename ABI were not qualified. Windows publication remains DEFERRED, not
declared inherently impossible. Earlier proposed durability/security wording
remains unaccepted and is not incorporated into D1.

#### Evidence register and source limits

Accessed 2026-10-11. DOCUMENTED means the reference directly supports the stated
primitive under its assumptions; INFERRED is an explicit composition of premises;
PROPOSED is a future design preference; UNKNOWN lacks sufficient evidence;
CONTRADICTED applies only to the specified incompatible mechanism/assumptions.
No experimental result is introduced.

Only primary sources inform the comparison. Linux man-pages pages identify the
kernel/C-library documentation project; some direct man7 fetches timed out, so
indexed authoritative excerpts were used for fsync/rename/open. Tagged 6.12
source pages were readable for link/openat2. Kernel, Microsoft, Python 3.12,
Docker and QEMU documentation was also retrieved. Floating documentation and
historical API introduction dates do not establish a supported deployed version.

| ID, title and exact URL | DOCUMENTED behavior; applicability and remaining uncertainty |
| --- | --- |
| L1 [fsync(2), Linux man-pages](https://man7.org/linux/man-pages/man2/fsync.2.html) | Synchronizes file data/metadata and waits for device completion; a containing directory needs separate synchronization. Errors include EINTR/EIO/ENOSPC. Assumes a supported filesystem/device contract. Does not document this application's complete ancestor protocol or certify hardware. |
| L2 [rename(2), Linux man-pages](https://man7.org/linux/man-pages/man2/rename.2.html) | renameat2 with RENAME_NOREPLACE rejects an occupied destination; support began in ext4 3.15 and XFS 4.0. Different mounts fail EXDEV, even for the same underlying filesystem. Ordinary rename replaces. Atomic namespace semantics alone do not establish crash persistence. |
| L3 [link(2), man-pages-6.12 source](https://kernel.googlesource.com/pub/scm/docs/man-pages/man-pages/+/refs/tags/man-pages-6.12/man/man2/link.2) | Adds another name for an inode without overwriting an existing name; EEXIST/EXDEV are explicit. Requires same mount and supported hard links. Alias immutability and persistence are separate obligations. |
| L4 [openat2(2), man-pages-6.12 source](https://kernel.googlesource.com/pub/scm/docs/man-pages/man-pages/+/refs/tags/man-pages-6.12/man/man2/openat2.2) | RESOLVE_BENEATH/NO_SYMLINKS/NO_XDEV constrain resolution, including ancestor components and bind mounts. Linux 5.6 introduction is not a version selection. Resolution failure must not be bypassed; handles do not forbid later same-authority mutations. |
| L5 [open(2), Linux man-pages](https://man7.org/linux/man-pages/man2/open.2.html) | O_NOFOLLOW ordinarily checks only the trailing component; O_DIRECTORY enforces directory type. A single leaf check cannot secure an entire path. Descriptor-relative traversal still needs a controlled namespace and suitable handles. |
| L6 [ext4 General Information, kernel](https://docs.kernel.org/admin-guide/ext4.html) | Documents journal/data modes, delayed allocation and barriers requiring a capable I/O stack. Ordered journaling is not application acknowledgment; replacement heuristics are not substitutes for explicit synchronization. Actual version/options/storage remain unknown. |
| L7 [Explicit volatile write back cache control, kernel](https://docs.kernel.org/block/writeback_cache_control.html) | Describes cache flush/FUA and propagation through block/remapping drivers. Acknowledged persistence depends on the whole storage chain honoring the contract. No actual controller/device qualification occurred. |
| L8 [XFS Logging Design, kernel](https://docs.kernel.org/filesystems/xfs/xfs-delayed-logging-design.html) | Log recovery can preserve filesystem consistency while losing recent application changes; applications need fsync for integrity. Does not certify a particular XFS publication sequence or deployment. |
| P1 [os — Python 3.12](https://docs.python.org/3.12/library/os.html) | Exposes fsync, descriptor-oriented operations and link; Python buffers must be flushed first. No documented renameat2-flags/openat2 wrapper exists here. Target feature availability is untested. |
| P2 [ctypes — Python 3.12](https://docs.python.org/3.12/library/ctypes.html) | Standard-library native calls are possible with explicit ABI/signature/error handling. This establishes feasibility, not safe bindings or permission to implement/probe them. |
| W1 [MoveFileExW, Microsoft](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw) | Replacement and cross-volume copy behavior are flag-dependent; WRITE_THROUGH includes a general on-disk move promise. Extending it to separate ancestor creations is unproved in prior Q2. That promise is not dismissed. |
| W2 [FlushFileBuffers, Microsoft](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers) | Flushes specified-file buffers with documented handle/access requirements. Does not close the prior complete ancestor-chain proof gap. Existing native observations remain historical. |
| V1 [Bind mounts, Docker](https://docs.docker.com/engine/storage/bind-mounts/) | Bind mounts use daemon-host paths; Docker Desktop mediates native-host paths through a Linux VM. Mount type alone does not identify the backing filesystem or certify end-to-end flushes. |
| V2 [Overlay Filesystem, kernel](https://docs.kernel.org/filesystems/overlayfs.html) | Copy-up adds file/directory operations; automatic directory synchronization depends on mode. Volatile mounts omit upper-layer synchronization and are not crash-durable. Actual overlay configuration is unknown. |
| V3 [Comparing WSL Versions, Microsoft](https://learn.microsoft.com/en-us/windows/wsl/compare-versions) and [WSL disk space](https://learn.microsoft.com/en-us/windows/wsl/disk-space) | WSL2 uses a managed VM; distribution storage commonly uses an ext4 VHD. Guest filesystem identity does not prove host/virtual-disk power-loss persistence; Windows-shared paths are a separate case. |
| V4 [QEMU User Documentation](https://www.qemu.org/docs/master/system/qemu-manpage.html) | cache.no-flush permits ignoring persistence; unsafe mode enables it. These configurations contradict durable acknowledgment. This illustrates a VM hazard, not a claim that WSL or the project runs QEMU. |

### B. Candidate comparison matrix

All candidates retain Q1 logically; this is not proof of actual mapping, storage
qualification or production approval. Linux rows assume **one controlled local
mount**, not merely equal device-number strings. Operational rankings below are
qualitative PROPOSED assessments for this solo Windows development context.

| Property | Native Linux / local ext4 | Native Linux / local XFS | Existing Windows / local NTFS | Container or VM variants |
| --- | --- | --- | --- | --- |
| Atomic no-overwrite | DOCUMENTED L2 exclusive rename; L3 exclusive hard-link alternative | Same API; filesystem support required, L2/L3 | W1 without replacement/copy flags remains prior candidate, not qualified whole protocol | Depends on actual mount/guest API; not inherited from host branding |
| Single-filesystem condition | Same mounted filesystem; cross-mount copy fallback rejected | Same | Same volume for the assessed move candidate | Bind/upper/guest boundaries must be established; UNKNOWN now |
| Regular-file sync | L1/P1 separate from namespace sync | L1, supported target required | W2 file flush; prior observations do not certify chain | Guest/overlay/host/device path must propagate completion |
| Directory and new ancestors | Explicit directory primitive L1; per-edge ordering composition INFERRED, complete sequence unapproved | Same generic premise; XFS-specific qualification outstanding L8 | Prior Q2 whole-chain persistence UNKNOWN | Additional copy-up or virtual-disk dependencies; no blanket proof |
| Process crash / OS crash | Complete owned orphans possible; pre-ack reachability uncertain. Post-ack durability conditional on complete reviewed barriers | Same; journal consistency alone insufficient L8 | Prior process observations; OS-crash completeness unresolved | Container/process exit differs from guest/host failure |
| Power loss | Requires honest flush/cache/controller/storage chain L7; actual stack UNKNOWN | Same | Same class of end-to-end storage assumption; not established | Adds hypervisor, host filesystem and disk-cache obligations V3/V4 |
| Errors / ambiguity | Collision, unsupported flags, cross-mount, I/O/space errors fail closed; barrier failure after visibility leaves uncertain orphan | Same | Sharing/native errors plus unresolved guarantees; no success fallback | Extra copy-up, host-full, virtual I/O and translation failures |
| Namespace security | Descriptor-relative component checks or constrained openat2; trusted root/no hostile same-privilege writer remains essential L4/L5 | Same | Reparse/ancestor handling and residual race unresolved as recorded | Host/daemon/guest writers and mounts expand qualification scope |
| Q1 / module compatibility | Compatible INFERRED; no new entity/store scheme | Compatible INFERRED | Q1 compatible, D1 incomplete | Compatible only if approved local mapping is retained; remote-store redesign excluded |
| Python feasibility | P1 largely suffices for copying/handles/sync/link; exclusive rename/constrained open need reviewed native binding P2 | Same | Prior ctypes feasibility with unresolved native details | Python API availability does not qualify backing storage |
| Deployment burden | New Linux target/operational competence; bounded local stack | Similar plus separate filesystem-specific evidence; no demonstrated project benefit over ext4 | Closest development environment; highest unresolved proof burden in current record | Native Linux bind mount may be bounded; Desktop/WSL/virtual disks add proof and operations |
| Evidence completeness / verdict | Best-supported **design candidate**, not certified | Credible reserve candidate; not rejected or ranked by unmeasured speed | Keep verdict C / publication DEFERRED | Narrow native-host bind case conditional; unspecified or volatile stacks unsuitable now |

Meaningful virtualized distinctions: a bind mount on an already qualified native
Linux ext4 host could expose the same candidate storage, **INFERRED**, if no
overlay or unexpected mount intervenes and every writer obeys the boundary.
A Docker label or named volume does not prove those premises. Container writable
layers require an independent overlay protocol; V2 volatile mode is
**CONTRADICTED** for D1 crash durability. WSL2 distribution ext4, Windows-shared
mounts, and a generic Linux guest on a virtual disk are distinct candidates:
their end-to-end durability is **UNKNOWN** here, not inherently impossible.
V4 no-flush is **CONTRADICTED**; other cache modes are not automatically qualified.

### C. Leading candidate analysis

**Technical preference (PROPOSED): consider native Linux with local ext4 first.**
L1 supplies an explicit namespace synchronization primitive missing from the
complete Windows evidence argument; L2 supplies exclusive publication support.
Their composition is inspectable without relying on implicit journal timing,
ordinary rename replacement, or a successful readback as a persistence barrier.
This is a narrower stack to qualify than Desktop/WSL/virtual-disk translation.
XFS has similar primitives; L8 also cautions against treating journal recovery
as proof of recent acknowledged application state. No benchmark or reliability
superiority of ext4 over XFS is claimed. The preference is about this research's
bounded evidence/operational scope, not a production selection.

Two publication families remain design alternatives: exclusive rename relocates
the sealed inode; exclusive hard-link publication exposes that same Core-owned
inode while retaining a private alias. L3 does not require mutating a destination.
Its live exclusive-name behavior is a plausible alternative to a native rename
binding, **INFERRED**, but alias lifetime and post-link inode metadata need review.
Never link plugin-owned output directly: that would preserve a writer alias and
violate stable sealed bytes. Hard-link publication is not a decision to add
automatic unlink/garbage collection; those remain excluded.

#### Conceptual D1 lifecycle and crash boundaries

This table expresses proof obligations and ordering at architecture level.
It is **not** Q2-002 task decomposition, an executable syscall schedule or a
validated protocol. Individual primitives are DOCUMENTED; the full lifecycle is
PROPOSED/INFERRED until target-specific review and human acceptance. No numeric
flags, ABI layout, code, new API, infrastructure or deployment command is specified.

| Transition | Invariant, operation and evidence | Ordering, crash window and responsibility |
| --- | --- | --- |
| 1. Accept assigned staging reference | Q1 exact equality to the Core-assigned output target; bind Workflow/operation/candidate. Pure contracts establish syntax, not bytes. | After committed authorized admission; outside DB transaction. Rejected refs yield no publication. A crash may strand RUNNING; no automatic reinvocation. |
| 2. Establish controlled namespace | Trusted root and its containing chain already have a justified durable baseline; validated component handles/type/identity, L4/L5. Same-mount requirement retained. | Before consuming output or making names. Pre-existing does not mean proven durable. Unknown root/mount baseline blocks acknowledgment; operator owns qualification. |
| 3. Receive actual output into private seal | Validate regular-file input; copy actual candidate bytes into an exclusively owned inode; reject short I/O/type/identity problems. D1, P1. | Plugin completed; no retained writer may modify the seal. Crash can leave partial private bytes; no official artifact. Core owns failure reporting, not automatic cleanup. |
| 4. Calculate and validate hash | SHA-256 of the stable seal, size/identity bound to that object; optional plugin claim must match. D1. | After complete copy; detect mutation/mismatch before publication. Current matching bytes alone give no persistence guarantee. |
| 5. Establish sealed-file persistence | Application buffers drained and file data/required metadata synchronized, L1/P1; return checked. | Before exposing canonical name. Failure means no success; private complete/partial orphan possible. Technical storage errors are not negative business validation results. |
| 6. Establish destination hierarchy | Each new prepared/Workflow/operation/publication directory needs its own initialized state and its entry in the containing parent justified through directory synchronization, L1. | PROPOSED parent-first durable construction: finish each child/containing-parent obligation before relying on that edge for the next. Crash can leave an incomplete unpublished hierarchy. Existing edges also need baseline proof. |
| 7. Expose complete canonical name exclusively | Same-mount exclusive rename (L2) or separately reviewed exclusive-link alternative (L3); no overwrite, existence-check race or cross-mount copy fallback. | Only after stable seal and hierarchy prerequisites. Collision never authorizes deletion/replacement. During interruption, inspect exact owned identities later; no guessed success. |
| 8. Complete affected namespace persistence | Destination entry and affected source namespace, plus any newly changed ancestor obligations, require barriers. Post-publication inode metadata must be accounted for, especially a link-count change. L1–L3. | After exposure and before success. Exact per-family ordering remains a design proof obligation. Visible canonical bytes with a failed/unreturned barrier are an uncertain orphan, not a D1 acknowledgment. |
| 9. Validate final evidence | Canonical object must match sealed identity, size and computed digest; reject redirected name/type or inconsistent metadata. D1/Q1/D4. | After required barriers; readback supplements integrity only. Same-authority mutation remains outside the trusted boundary. Any uncertainty withholds descriptor. |
| 10. Acknowledge publication | Return immutable published descriptor only when every byte/identity/namespace obligation and accepted support assumption holds. D1. | No DB effects yet. Process loss after completion but before reply leaves a possible durable orphan; no automatic re-publication. End-to-end power-loss postcondition still depends on qualified storage. |
| 11. Register/complete separately | Later caller-owned Tx3 rechecks authorization/pins/state/Workflow-first locks; Dataset flushes official artifact + SUCCEEDED; caller commits. Existing D2/D3 API. | Only after publication acknowledgment. Rollback/stale completion leaves a canonical orphan. Lost commit acknowledgment requires exact durable evidence lookup under later authorized coordination; preserve bytes, no blind failure marking, deletion or retry. |

The ancestor argument is **INFERRED**, not an additional Linux API promise:
if a durable parent P reaches child C, and C's initialized directory state and
the P-to-C link receive the relevant successful barriers under the filesystem
contract, that edge can be relied on before constructing the next edge.
Apply this reasoning from a justified root baseline through every new Q1 level,
then account for publication's namespace changes. A leaf barrier cannot certify
an unsynchronized ancestor. Linux's documented directory mechanism makes this a
reviewable composition; the exact implementation and all crash cuts are not proved
by this research. No reliance is placed on incidental ext4/XFS journal co-commit.

Process death alone leaves OS caches alive and may leave complete or partial
unacknowledged files. OS failure loses volatile state; acknowledged reachability
requires the entire reviewed persistence composition. Power loss additionally
requires truthful flush completion throughout L7's storage chain. Hardware that
ignores flushes, permanent media loss and corruption are not solved by changing
the OS. Any proposed support boundary for those cases needs human acceptance;
D1 is not rewritten here.

Namespace scope is equally conditional. Constrained openat2 may reject symlink,
magic-link, mount and escape paths; a stdlib component-by-component descriptor
walk is another family to review. O_NOFOLLOW on a whole path only checks its leaf.
Directory descriptors bind objects but do not freeze the namespace; symlink
controls do not defeat hard-link aliases, privileged mounts, same-UID writes or
an ancestor moved outside the root after opening. Identity checks and a stable
controlled namespace remain necessary. P0 trusted synchronous plugins are not
a security sandbox, and no ACL/privilege changes are authorized by this report.

### D. Missing evidence and failure boundaries

| Gap / classification | Required next evidence or decision; boundary now |
| --- | --- |
| Complete ancestor and publication proof — INFERRED/PROPOSED | Review every root/child/parent/source/destination/inode obligation for a single chosen publication family and all crash cuts. Q2-002 must be separately authorized; do not implement the conceptual table. |
| Concrete Linux target — UNKNOWN | Human specifies candidate OS/kernel/libc/Python/filesystem version and mount/storage scope; API introduction dates alone are insufficient. No target provisioned or inspected. |
| Actual hardware/cache behavior — UNKNOWN | Operator supplies supported storage/flush assumptions, including controller/remapping layers. If qualification needs power-cut/crash experiments, STOP for separately scoped disposable-target authority; finite probes cannot replace a missing contract. |
| Security boundary — PROPOSED/UNKNOWN | Confirm controlled root/ancestors and cooperative writers; choose and review component traversal and final identity strategy. Stronger hostile-plugin isolation would require a separate architecture decision. |
| Exclusive publication family / Python binding — PROPOSED | Decide rename binding versus Core-owned hard-link family during authorized design; document platform/ABI/error handling and alias obligations. No unsupported fallback, hardcoded syscall success, new dependency or automatic cleanup. |
| Native error recovery — UNKNOWN implementation behavior | EEXIST is a collision, EXDEV a rejected topology, ENOSYS/EINVAL a missing primitive; write/sync failures and interruptions cannot be ignored. A failed barrier after live publication cannot be repaired merely by another successful fsync/readback. Preserve uncertainty and stop; reviewed manual recovery needs separate authority. |
| Virtualized/container stack — UNKNOWN, specific unsafe modes CONTRADICTED | Establish actual daemon host/mount or guest/hypervisor/image/host-FS/device guarantees before considering equivalence. Native Linux qualification cannot be transferred to Windows shares or an overlay by name. |
| Cross-resource crash/commit ambiguity — documented repository limitation | No file+DB atomic transaction. Keep orphan/stranded-operation behavior and existing exact lookup boundary; no new recovery capability is authorized. |

Failures before acknowledgment never yield a published descriptor or authorize
successful DB registration. If classified preparation failure is later persisted,
existing operation FAILED + Workflow FAILED rules apply atomically where an
operation exists; infrastructure/persistence errors do not falsely claim such a
commit. A pre-existing destination, including matching bytes, is not permission
to adopt it or declare idempotent success. UUID uniqueness reduces expected naming
collisions but does not supply exclusivity or exactly-once execution.

**Architecture-review result:** the publication gate remains a **BLOCKER** for M3
under the existing D1 requirements, not a confirmed defect in approved M2. No new
accepted contract or migration is needed for the conditional platform comparison.
Evidence-dependent runtime/security questions above remain open; this report
does not turn them into passed checks or permit experimentation.

### E. Qualitative risk assessment

Likelihood is UNKNOWN unless a specified incompatible configuration makes the
failure exposure direct; no numerical probabilities or benchmarks were obtained.

| Risk | Impact / likelihood basis | Proposed response, not an approved operational change |
| --- | --- | --- |
| Acknowledgment before whole namespace persistence | CRITICAL: official DB evidence may reference unreachable bytes; likelihood UNKNOWN | Require explicit ancestor/publication proof and barriers before descriptor/Tx3. |
| Flush ignored below filesystem or inside VM | CRITICAL durability breach; UNKNOWN actual stack, directly incompatible with V4 no-flush | Qualify bounded storage chain; reject unsupported stack rather than weaken D1. |
| Alias/race mutates hashed or published bytes | HIGH integrity/provenance breach; UNKNOWN within actual permissions | Stable Core-owned seal and controlled cooperative namespace; do not claim malicious in-process isolation. |
| Collision, unsupported primitive, ENOSPC/EIO | HIGH availability/integrity risk if mishandled; frequency UNKNOWN | Fail closed, preserve ambiguous evidence; no overwrite/copy/retry fallback. |
| Crash between file publication and DB commit | HIGH operational stranded/orphan state; explicitly admitted architecture window, frequency UNKNOWN | Preserve artifacts and exact producer evidence; separately authorized manual handling only. |
| Linux operational adoption | MODERATE delivery/maintenance burden for Windows solo maintainer; likelihood unmeasured | Human evaluates feasibility before selecting design direction; no infrastructure added. |
| Accidental dependency/approval escalation | HIGH governance/scope impact; preventable by explicit gates | Research completion does not advance Q2-001/DONE, Q2-002, Q2-003 or M3. |

### F. Conditional recommended next direction

Consider **native Linux, one local ext4 mount, a controlled durable artifact-root
baseline, cooperative trusted writers and an end-to-end flush-honoring storage
chain** first for detailed design. This is a PROPOSED research preference only.
It preserves the minimal LocalArtifactStore, Q1 and current public contracts;
it needs no schema/entity or remote storage abstraction.

The maintainer would need to authorize that bounded design direction and identify
acceptable version/storage/security assumptions. Then Q2-002 could begin
separately authorized detailed protocol work, resolving both publication families,
exact persistence ordering, error/crash handling and support rejection rules.
That authority would still grant no runtime experiments, provisioning, implementation,
new ADR or M3; complete design approval remains Q2-003 and later M3 authority
remains separate. If evidence review shows an unprovable required barrier,
uncontrolled namespace, unsupported exclusive primitive, cross-mount topology,
or unqualified flush chain, reject that candidate profile or remain BLOCKED.
Do not silently reduce D1 to process-crash safety.

#### Research delivery and documentation QA

- [x] Repository/prior Q2 evidence and actual public interfaces reconciled.
- [x] Primary-source comparison and conceptual D1 lifecycle delivered.
- [x] Conditional recommendation and explicit human options recorded.
- [x] Documentation/Git QA executed: PASS / exit 0, 2026-10-11.
- [ ] Actual human platform/design-direction decision; Q2-001 stays BLOCKED.
- [ ] Complete protocol approval at Q2-003; no design approval inferred.

Executed a standard-library, read-only documentation checker through
`& .\.venv\Scripts\python.exe -B -` (source supplied on stdin), followed by
`git diff --check` and `git diff --cached --check`: **PASS / exit 0**.
The first oversized checker invocation could not spawn (Windows error 206);
shortening its embedded baseline resolved the command-length issue without any
extra file, installation or runtime/configuration change. Successful checks:

- Exactly the five authorized execution documents differ from the startup hashes;
  all 121 other baseline files unchanged, including implementation, tests,
  migrations, runner, policies, skills and permanent configuration.
- All 85 accepted Python manifest hashes and corrected runner hash match actual
  bytes; prior M2 technical/failed-run evidence and historical current.md tail
  unchanged. Original accepted D1–D4/A–B table, Q1 and complete prior Q2 record
  retain their startup hashes. One canonical M2 acceptance remains intact; one
  new research-only grant, no new approval.
- Strict UTF-8, fences, references/anchors and whitespace PASS; 103 local links
  valid. Sixteen primary-source register rows with explicit scope/uncertainty;
  external technical sources retrieved as described above, not runtime-tested.
- 22 unique acyclic tasks: 12 DONE, 8 TODO, 2 BLOCKED. Q2-001/M3-001 BLOCKED;
  Q2-002/003 TODO. M1/M2 APPROVED, checkpoint IN_PROGRESS; derived handoffs agree.
- master/full HEAD 1dda491 and exact empty-index bytes unchanged; same 23 dirty
  paths as startup. No stage, commit, push, branch change, DB connection,
  application test, artifact-root access, filesystem probe or implementation.

Research delivery does not satisfy the remaining Q2-001 human acceptance gate.
All historical records below retain their original scopes/statuses; this section
supersedes only their stale statement that Q2-001 research lacks authorization.

### G. Human decision request and stop point

Choose one explicitly; none is preselected or recorded as granted:

1. **Authorize Q2-002 detailed architecture/protocol design for the native Linux /
   local ext4 candidate**, specifying the intended version/storage/security scope
   or authorizing its documentation-only refinement. This chooses a design study,
   not a production deployment or complete protocol approval. No runtime probes,
   provisioning, implementation, ADR, DB or Git operations follow.
2. **Request additional bounded Q2-001 research**, naming the unresolved question
   or alternative (for example XFS or a specified virtual storage stack), still
   with no platform choice or runtime authority.
3. **Maintain Q2 BLOCKED** without further work.

STOP for human direction. No Q2-002 planning, runtime probe or implementation
has started or is authorized by this research delivery.


## M2 formal human acceptance handoff — 2026-10-11

**M2 Dataset Persistence APPROVED; M2-001–M2-008 DONE.**
Actual human acceptance is recorded once in the
[canonical acceptance ledger](checkpoint-4.2b-tasks.md#formal-m2-acceptance--received-2026-10-11)
(M2-ACCEPT-2026-10-11). M1 remains APPROVED; checkpoint 4.2B overall remains
IN_PROGRESS / NOT YET APPROVED.

Before recording, all 85 source/migration/test SHA-256 entries below and the
successful-repeat runner SHA-256
e0481218e66e43a0e25e03678eb1be184f2f50f942038bb65ecdbb59e20e4b56
matched actual current bytes. Accepted technical evidence is the
[successful 2026-10-10 M2-008 repeat](#m2-008-authorized-runner-correction-and-repeat--2026-10-10),
including all 11 standard checks PASS / exit 0, 485 passed/1 expected destructive
skip, architecture NONE and final test-target integrity PASS. No fresh runtime
verification is claimed; no database access or tests occurred in this task.

D1–D4/Q1 and trusted coordinator/publication preconditions remain unchanged.
Synthetic descriptors prove persistence/schema behavior, not actual artifact-byte
publication/crash durability or future coordinator authorization. Q2 verdict C:
Windows/NTFS publication BLOCKED/DEFERRED; deployment OS/filesystem UNDECIDED.
M3 remains BLOCKED by Q2; M4/M5 retain dependencies and require separate authority.

**STOP. Exact next separately instructable task: Q2-001**, obtain scoped human
direction for supported-platform publication design. No research, platform
selection, filesystem probe, M3–M5 implementation, DB operation or Git write
is authorized by M2 acceptance. Commit authorization remains absent.

Documentation-only QA PASS / exit 0 (2026-10-11): only the five authorized execution
documents changed; all 121 other baseline files, all 85 verified Python hashes and
corrected runner unchanged. Original technical evidence/failed-run history,
accepted Q1/Q2/decision sections and historical current.md tail preserved.
Exactly one canonical acceptance; 87 valid local links, 22 unique acyclic tasks
(12 DONE, 8 TODO, 2 BLOCKED; none IN_PROGRESS/READY_FOR_REVIEW). Both Git whitespace
checks PASS; master/full 1dda491, exact index bytes and all 23 dirty paths unchanged.
No source/test/migration/runner change, DB access/test execution, install/security
change, staging, commit or push. Workflow edits only synchronize its current gate.

Technical evidence below retains its original verification-handoff statuses.
The formal acceptance above supersedes only the prior pending M2 human gate.

## M2-008 authorized runner correction and repeat — 2026-10-10

**M2 technically VERIFIED; M2-008 READY_FOR_REVIEW. Formal human M2 acceptance
PENDING. STOP at the human acceptance gate.** No Q2/M3–M5 or Git writes follow.

Direct maintainer attachment 43271e22-7977-434c-802a-4c3c3742d735 authorizes exactly
one reviewed runner correction and repeat M2-008 verification on the previously
approved test target. Independent uploaded-runner/ExecPlan review PASSED per the
maintainer; this is not formal M2 acceptance. See the
[canonical ledger](checkpoint-4.2b-tasks.md#m2-008-runner-correction-and-repeat-verification--received-2026-10-10).

Startup master/1dda49138d46a8722284f09bf9f3560de55fee68, unchanged empty index,
22 existing dirty paths, 126 file fingerprints. All 121 other baseline files
matched the preceding complete M2 review/audit before correction. Exact original
line and required pre-edit runner hash matched.

### Authorized correction and current file identity

Only scripts/verify.ps1:152 changed: replace the pytest executable token with
python, -m, pytest in the existing uv run --no-sync Invoke-Check call.
Test selection, check name/order, database authorization/revision gates, metadata,
error/exit-code handling and reporting unchanged. Reversing only this replacement
reproduces the complete pre-edit runner bytes/hash.

| scripts/verify.ps1 | SHA-256 |
| --- | --- |
| Reviewed pre-edit | 6fc918a7190670155c1dd544b5487b1af03e995cfb715e540b1617e6f4ea1dbb |
| Current post-edit | e0481218e66e43a0e25e03678eb1be184f2f50f942038bb65ecdbb59e20e4b56 |

All 85 source/migration/test Python hashes in the initial M2-008 manifest below
remain unchanged; its old runner hash identifies pre-correction evidence only.
No implementation/M1/fixture/migration edit occurred.

uv run --no-sync python -B -c <interpreter identity assertions>: PASS / exit 0.
sys.executable=E:/source/repos/ai-lifecycle-framework/.venv/Scripts/python.exe;
sys.prefix resolves to the same .venv; Python 3.12.10. Initial sandbox cache
persistence failed (access denied, exit 1); identical no-sync identity assertions
passed in the authorized execution context. No dependency install/sync, executable
unblocking, Windows policy or permanent configuration change.

### Fresh safety gates and actual standard verification

Fresh read-only preflight PASS / exit 0, including actual runner configuration-only
gate. Same healthy Docker container
5a36d0cd847842461625ec49ebadf4cd08f6478e84666dd652cb56217892ca2f,
ai-lifecycle-framework/db, postgres:17-alpine. Published 55432 -> internal 5432;
host(inet_server_addr()) normalized to 172.19.0.2; PostgreSQL 170011. Exact target
ai_lifecycle_m2_test, OID 25246 / owner OID 10, read_only=on; current/single head
b62f4e9a730c, e72a9c418b06 predecessor; compare_metadata=[]; eight application
tables empty, no views/other connections. Process-local DATABASE_URL/APP_ENV=test/
expected server address used by all children; no credentials recorded.

Fixture recheck PASS: unchanged source/config/fake-plugin hashes retain the complete
prior audit; shared Session/owned UUID teardown, M2 identity guard and migration gate
reinspected. Instrumented collect-only PASS / exit 0: same 486 cases/file counts,
zero Engine.connect/raw_connection attempts. Destructive case skipif=True; migration
opt-in and created-this-run proof variables absent. No new fixture/override/hook.

Actual Windows PowerShell 5.1 command in the documented child-only RemoteSigned
process, using the existing environment:

    & .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'

Every required check and actual child/native exit were inspected:

| Required check | Actual result / exit / evidence |
| --- | --- |
| Ruff lint | PASS / 0; all checks passed |
| Ruff format | PASS / 0; 92 files already formatted |
| Mypy src migrations tests | PASS / 0; 85 source files, no issues |
| Alembic heads | PASS / 0; single b62f4e9a730c |
| Database target safety | PASS / 0; exact process-local permitted target |
| Alembic current | PASS / 0; b62f4e9a730c |
| Migration agreement | PASS / 0; current=[b62f4e9a730c], heads=[b62f4e9a730c] |
| uv run --no-sync python -m pytest -q --tb=short | PASS / 0; **485 passed, 1 skipped, 0 failed in 54.59s** |
| Alembic metadata | PASS / 0; No new upgrade operations detected |
| Git working-tree whitespace | PASS / 0 |
| Git index whitespace | PASS / 0 |
| Overall / actual child exit | **PASS / 0**, all 11 required checks PASS, none skipped |

Sole expected skip: tests/integration/test_preprocessing_migrations.py:394,
M2-007 destructive scenario requires explicit new-disposable-target opt-in.
All 195 ordinary PostgreSQL and 290 offline cases pass; no acceptance-critical
ordinary test skipped. Historical M2-007 qualification preserved, not repeated.
No fallback suite needed in this repeat.

### Final integrity and review gate

Final independent read-only identity/inventory/parity PASS / exit 0: identical
container/server/address/port, database OID 25246/owner 10, current/head b62;
compare_metadata=[]; eight application tables still zero, no other target sessions.
No fixture residue/manual cleanup. Protected ai_lifecycle and deleted
ai_lifecycle_m2_migration_test never connected to or recreated; conclusion based on
audited factories/process-local target and disabled destructive scenario, not an
inspection of protected contents. No provisioning/upgrade/downgrade/stamp/reset/
DROP/schema/role/privilege operation.

Prior complete-M2 architecture review NONE remains applicable to identical
implementation/tests/migration contents. Runner correction adds no domain/state/
module/transaction behavior. Maintainer-supplied independent runner/ExecPlan review
PASSED. No unresolved BLOCKER/MAJOR/MINOR finding or mandatory technical failure.
Synthetic descriptors prove DB behavior only, not D1 filesystem publication;
Q2 and M3–M5 remain deferred.

M2-008: BLOCKED -> TODO -> IN_PROGRESS -> READY_FOR_REVIEW. M2 technically VERIFIED
for the identified current contents plus new runner hash; checkpoint 4.2B remains
IN_PROGRESS. Formal M2 human acceptance PENDING, M2-008 not DONE, M2 not APPROVED.
**Exact next action: subsequent explicit human M2 acceptance; STOP.**

### Repeat documentation and Git QA

PASS / exit 0: exactly the authorized runner line plus five execution documents
changed this repeat; all 120 other baseline files retain their SHA-256 values.
The 85-file Python manifest, accepted M1/Q1/Q2/decision sections, permanent .env,
AGENTS.md and .agent/PLANS.md unchanged. Reversing the runner's single replacement
reproduces its reviewed pre-edit hash; current runner hash matches above.
No added/deleted nonignored paths; 22 pre-existing dirty paths preserved plus
scripts/verify.ps1 (23 total). Branch/full HEAD and exact index bytes unchanged.
Both Git whitespace checks PASS. All five documents: UTF-8/no BOM, final newline,
no trailing whitespace, balanced fences and 76 valid local file/anchor links.
All 22 unique tasks retain ten required fields and valid acyclic dependencies:
11 DONE, 8 TODO, 2 BLOCKED (Q2-001/M3-001), 1 READY_FOR_REVIEW (M2-008), none
IN_PROGRESS. Derived handoffs agree on M2 VERIFIED and human acceptance PENDING.
No implementation/test/migration change, protected DB connection, provisioning,
destructive operation, dependency/security change, staging, commit or push.

Initial M2-008 evidence below is historical: its launcher failure was resolved
by this separately authorized correction and successful standard repeat.

## M2-008 persistence verification and architecture review — 2026-10-10

**BLOCKED** after verification under the [exact existing-test-target grant](checkpoint-4.2b-tasks.md#full-m2-008-verification-grant--received-2026-10-10).
This is technical verification authority, not formal M2 acceptance.
Baseline master at 1dda49138d46a8722284f09bf9f3560de55fee68, empty index,
22 prior dirty paths; 126 existing-file hashes captured, including permanent .env.
M2-001–M2-007 DONE; disposable M2-007 qualification will not be repeated.
Only existing localhost:55432/ai_lifecycle_m2_test may receive application
connections/tests after preflight and fixture safety audit. Both development
ai_lifecycle and deleted ai_lifecycle_m2_migration_test protected.
No source/test/migration/runner edit made; formal human M2 acceptance PENDING.
Standard runner FAIL / exit 2 (pytest launcher blocked, os error 4551); separate
full module suite PASS (485 passed, 1 expected skip), architecture review NONE,
final DB integrity PASS. M2 is not VERIFIED. STOP for review of the concrete runner
correction below; no Q2/M3–M5 or automatic implementation follows.

### M2-008 preflight and full-suite fixture safety audit

**Preflight PASS / exit 0** (read-only, existing authorized target only).
Docker /ai-lifecycle-framework-db-1,
5a36d0cd847842461625ec49ebadf4cd08f6478e84666dd652cb56217892ca2f,
project ai-lifecycle-framework/service db/image postgres:17-alpine, healthy.
Published localhost:55432 -> internal 5432; host(inet_server_addr()) normalized
against fresh Docker IP using ipaddress: 172.19.0.2; PostgreSQL 170011.
current_database()=ai_lifecycle_m2_test, OID 25246 / owner OID 10, read_only=on;
actual current single b62f4e9a730c matching file head, e72 predecessor,
live compare_metadata=[]; exactly eight ORM application tables plus alembic_version,
no unexpected views. All eight application tables have zero rows, no other target
sessions; no unknown/foreign-owned records or cleanup attempted.
Settings/get_engine/session factory all resolve to the process-local target,
APP_ENV=test. Executed the runner's actual extracted configuration-only safety
code in child Windows PowerShell 5.1: PASS, exact permitted target confirmed.
Both migration opt-in and created-this-run proof absent. No maintenance or
protected-database connection; no migration/schema/data write.

**Fixture safety audit PASS**, source review plus instrumented collect-only
PASS / exit 0: 486 cases, zero Engine.connect/raw_connection attempts.
22 test Python files; tests/conftest.py absent, integration conftest inspected.
Collection contains 290 offline cases, 195 ordinary integration cases (including
all 50 M2 persistence cases), and one explicitly gated destructive migration
scenario. Its skipif evaluates True; both opt-in/proof variables absent. No
ordinary fixture calls its helpers or opens its disposable target.

| Actual fixtures/test paths reviewed | Safety basis |
| --- | --- |
| integration/conftest.py:10; test_dataset_service.py; test_quality_gate_policy_service.py | Shared Session uses get_engine -> explicit Settings target. Flush-only fixture work rolls back in finally; FK-negative deletes are exact owned IDs inside savepoints, never blanket cleanup |
| test_plugin_registry_service.py:47; test_plugin_resolver.py:47 | Independent engines use get_settings URL; explicit external transaction rolls back and connections/engines close; fixed logical test release names are transaction-local, UUID PK/actor fixtures; initially empty target avoids existing release collision |
| test_workflow_service.py:146–169 | Committed UUID fixture tracks Workflow/policy/plugin/Dataset IDs, rolls back open Session then FK-safe exact-owned deletes; all commit/concurrency tests use that fixture. Negative deletion tests constrain exact owned parents; monitor queries read only |
| test_domain_validation.py:77–165 | Committed fixture creates UUID-owned context; teardown deletes own ValidationResult/Workflow/policy/plugin/versions/Dataset in FK order. Coordinator/multiple Sessions use same get_engine; injected failures roll back, no arbitrary cleanup |
| test_preprocessing_service.py:62–87, 99–207 | Explicit exact ai_lifecycle_m2_test/driver/host/ports/APP_ENV/address/revision guard before fixture writes. Unique Workflow-owned operation/artifact and parent UUIDs, FK-safe identified teardown; concurrent contexts close before cleanup |
| test_preprocessing_migrations.py:66–70, 394 onward | Explicit opt-in skip before scenario execution. Absent created-this-run/OID proofs; no module-import connection. Destructive operations disabled; no qualification rerun |
| unit/test_preprocessing_schema.py:50–58, 120–157 | Autouse forbids DB connections. upgrade/downgrade calls use Alembic as_sql StringIO only; emitted DROP text never executes against a server |
| Entire collected source, fake demo implementations, runner | No test env override, unrestricted DELETE/TRUNCATE/schema/reset/stamp/role/database creation or active subprocess hook. Fake plugin behavior is deterministic in-memory; source hashing is read-only. Only ordinary tmp_path unit files/generated Python caches, no artifact publication or unrelated external I/O |

Source audit explicitly checked every delete expression's surrounding .where()
and fixture ownership, commit/savepoint/finally paths, autouse/hooks/helpers and
all connection factories. No unrelated test rewrite or safety bypass.
These observations record the preflight boundary. Executed runner and independent
complete-M2 review results follow; preflight alone does not establish verification.


### M2-008 executed verification results and operational blocker

Recorded 2026-10-10. **M2-008 BLOCKED**; M2 is not technically VERIFIED or
APPROVED. Independent architecture review PASS and module-invoked full-suite
PASS do not replace the mandatory failed standard-runner step.

| Check / actual command | Result / exit / evidence |
| --- | --- |
| Complete read-only preflight, repeated before module suite | PASS / 0; exact target/server/OID/owner, b62 current/single head, live parity, eight tables empty, no other sessions; actual runner configuration-only code PASS |
| Instrumented `python -B -` collect-only/source fixture audit | PASS / 0; 486 collected, zero connection attempts; all nine repository fixtures audited, destructive scenario disabled |
| Windows PS 5.1 child-only RemoteSigned: `& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'` | **FAIL / 2**; genuine runner executed, no outer-shell zero misclassification |
| Runner Ruff lint / format / mypy | PASS / 0 each; `uv run --no-sync ruff check .`; `ruff format --check .` (92 files); `mypy src migrations tests` (85 files) |
| Runner Alembic heads / exact DB safety / current / agreement | PASS / 0 each; current=[b62f4e9a730c], heads=[b62f4e9a730c], exact process-local authorized target |
| Runner full pytest step | **FAIL / 2 before collection**, `uv run --no-sync pytest -q --tb=short`: "Failed to spawn: pytest"; "An Application Control policy has blocked this file. (os error 4551)". No tests executed in this invocation |
| Runner Alembic metadata / working-tree whitespace / index whitespace | PASS / 0 each; "No new upgrade operations detected"; both Git whitespace checks pass |
| Separately authorized existing-Python full suite: `.venv\Scripts\python.exe -B -m pytest -q --tb=short` | **PASS / 0**, 485 passed, 1 skipped in 54.76s; all 195 ordinary PostgreSQL integration cases (including 50 M2) and 290 offline cases pass; zero failures |
| Expected sole suite skip | `tests/integration/test_preprocessing_migrations.py:394`; M2-007 destructive scenario requires explicit new-disposable-target opt-in, deliberately absent; no acceptance-critical ordinary test skipped |
| Independent final read-only identity/inventory/parity plus Alembic heads/current/check | PASS / 0; same Docker/server/OID 25246/owner 10, b62 current/head, compare_metadata=[], eight application tables zero, no residue/other target sessions |
| Compatibility AST comparison against HEAD | PASS / 0; Dataset and DatasetVersion class ASTs plus all pre-existing Dataset repository/public methods unchanged (initializers excluded only because reviewed internal setup can evolve) |

Ten runner checks PASS; its single required pytest check FAIL. No standard runner
retry or launch-wrapper substitution, no executable unblocking, dependency
reinstallation, persistent security/configuration change or test/source rewrite.
The separately executed existing-Python module command is the repository's
documented verification invocation style, within the full-suite target grant.
It supplies actual behavioral evidence; the standard runner remains FAIL.
No migration/DDL command, M2-007 rerun, blanket cleanup or maintenance connection.

Post-run row counts (same as preflight, after every fixture teardown):

| Table | Before | After |
| --- | --- | --- |
| datasets | 0 | 0 |
| dataset_versions | 0 | 0 |
| plugin_registrations | 0 | 0 |
| quality_gate_policies | 0 | 0 |
| workflows | 0 | 0 |
| validation_results | 0 | 0 |
| preprocessing_operations | 0 | 0 |
| prepared_data_artifacts | 0 | 0 |

Only application connection factories reviewed above were used with process-local
DATABASE_URL/APP_ENV=test and matching expected server address; no test overrides
that configuration. Protected ai_lifecycle and deleted migration target never
connected to or recreated; no excluded migration/reset/drop/stamp/upgrade occurred.
This access conclusion is based on audited factories/settings/disabled destructive
case and exact executed processes, not inference about protected database contents.

### M2-008 independent complete-M2 architecture review

**PASS; findings: BLOCKER 0 / MAJOR 0 / MINOR 0 / NONE.** Scope is the complete
uncommitted M2 implementation and consumed accepted M1 contracts, not just the
migration test. This is an agent review, not human approval. Review authority:
Architecture §6 (Dataset owns preparation evidence), Module Interface Design
§§17–21 (typed creation/completion/failure and atomic cardinality), Lifecycle Data
Model §§16–20, Workflow State Model §§34–36, accepted modular-monolith and
validation-concurrency ADRs, and accepted D1–D4/A–B/Q1/trusted D3 boundary in this plan.

| Invariant | Actual code and substantive evidence / review result |
| --- | --- |
| Ownership/public typed boundary | dataset/models.py:99/140 owns both entities; dataset/__init__.py exports DTOs, not ORM. dataset/service.py consumes only own persistence and M1 types; repository.py:64 reads paired own evidence in one statement. Seven architecture tests pass; no Workflow persistence import, concrete plugin/domain branching or new endpoint |
| Exact pins; None versus empty configuration | service.py:86 stores supplied Workflow/source/plugin/config unchanged; DTO root revalidation and source/plugin FKs preserve exact IDs. workflow/schemas.py:59/81 distinguishes None from {}; preprocessing_contracts outcome validates flag/config and all pins. Pure-contract tests cover None/{}, copied/model_construct corruption, bool/number structural mismatch. Trusted caller still owns actual Workflow equality/eligibility rechecks |
| State/failure rules | service.py:111/126/139 refreshes locked row, permits CREATED->RUNNING and only classified CREATED preparation failures; terminal evidence cannot reopen. All 16 failure-code/admission combinations, rollback, duplicate admission/failure and stale Sessions exercised. SQLAlchemy errors propagate; no fake durable FAILED on persistence failure; safe fixed diagnostics retained |
| Constraints/cardinality/provenance | models.py:99/140 and unchanged b62 migration: UNIQUE Workflow/producer, four RESTRICT FKs, status CHECK, UUID/aware dates/JSONB. Unit DDL/parity checks and live tests verify exact pins, 23505/23503 violations and producer deletion restrictions. Query service.py:283 validates SUCCEEDED/exactly-one artifact and URI Workflow/producer together; corrupt evidence raises instead of hiding/repairing it |
| Atomicity/transaction ownership | service.py:176 validates root/nested DTOs and aggregate before changing completion; one flush stores SUCCEEDED/envelope/artifact, caller alone commits/rolls back. Integration test_preprocessing_service.py:546/629/674 proves observer isolation, full rollback, injected artifact-insert failure, malformed copied commands and no partial official artifact |
| Concurrency/first evidence | repository.py:24 FOR UPDATE + populate_existing, service.py:111 state recheck, repository.py:64 single-statement pair. Integration tests at :318/:473/:833/:873/:922 prove stale refresh, concurrent creation UNIQUE race, admission/finalization/success-vs-failure races and first winner preservation; no retry/reopen/exactly-once claim |
| Snapshot immutability/D4 metadata | preprocessing_snapshots.py projections revalidate persisted shapes; common/immutable_json.py recursively copies/freezes finite JSON. Requested/applied/output/descriptor maps remain independent, reserved v1 completion envelope preserved. Unit projection/90 pure contract cases and integration :266/:546 exercise nested mutation, serialization and corruption |
| Authorization/lock ordering/D3 | service.py:71 documents trusted coordinator ML_ENGINEER/initiating-owner, committed valid validation, expected phase, exact pins and Workflow-before-operation lock. Dataset does not read another owner's tables or pretend to enforce external authorization. Internal service is not exposed as user API. D3 is an accepted trusted in-process boundary, not a new capability/security guarantee |
| D1 and later integration | service.py:176 explicitly requires actual byte/hash/no-overwrite/durable publication before completion, outside ordinary transaction. M2 has no artifact/plugin I/O, store/verifier/coordinator stub or fabricated proof flag; synthetic descriptors test DB only. M3/M4 must prove real publication and Workflow transition integration later; Q2 remains blocked |
| Historical compatibility | Existing Dataset models/methods unchanged by AST comparison; 54 validation and 50 Workflow integration cases pass. Recorded M2-007 preserved nine full old-schema sentinel rows and demonstrated intentional new-table loss; unchanged source fingerprint/evidence inspected, not rerun |

No material architecture finding requires remediation. Limits are explicit:
raw SQL/arbitrary trusted Python can bypass business APIs; DB constraints alone
do not prove Workflow pin equality or cross-table status/cardinality; accepted
coordinator/public guard/atomic-commit design supplies those responsibilities.
M2 tests do not certify the future coordinator's authorization/Workflow-first
locking, real filesystem publication, distributed invocation or ambiguous-commit
recovery. These remain scoped later responsibilities, not M2 acceptance claims.

**Operational verification BLOCKER (not a production architecture defect):**
scripts/verify.ps1:152 invokes the Application-Control-blocked pytest launcher.
The actual required runner therefore FAILS even though module-invoked pytest
passes. Human review is needed for a bounded runner invocation correction before
M2-008 can reach READY_FOR_REVIEW; no source change was made here.

Concrete proposed next correction, **PENDING authorization, not applied**:
at scripts/verify.ps1:152, keep the same Invoke-Check/check name/arguments and use
existing uv environment Python to launch pytest as a module:

```powershell
$null = Invoke-Check 'Pytest full suite' 'uv' @('run', '--no-sync', 'python', '-m', 'pytest', '-q', '--tb=short')
```

This would preserve real full-suite execution, permission/revision gates and
exit-code accounting without changing security policy or installing anything.
After explicit authorization, inspect contents/target again, make only that
runner correction, rerun the exact standard command and final DB/Git checks,
then record M2 VERIFIED/M2-008 READY_FOR_REVIEW only if every required check passes.
Formal human M2 acceptance remains a separate subsequent decision. No Q2/M3–M5
or Git write follows. Do not rerun disposable qualification or recreate its DB.

### M2-008 final documentation and Git QA

Executed 2026-10-10, PASS / exit 0: only the five execution documents changed in
this turn; all 121 other baseline files (including source/tests/migrations,
scripts/verify.ps1, AGENTS.md, .agent/PLANS.md and permanent .env) retain their
SHA-256 values. No new/deleted paths; the same 22 pre-existing dirty paths,
master/1dda49138d46a8722284f09bf9f3560de55fee68 and exact Git index bytes remain.
Accepted Q1/Q2/decision sections unchanged. Both git diff --check and
git diff --cached --check PASS. All five documents have valid UTF-8 without BOM,
balanced fences, final newline and no trailing whitespace; 75 local file/anchor
links resolve. All 22 tasks retain ten fields and unique IDs with acyclic valid
dependencies: 11 DONE, 8 TODO, 3 BLOCKED, none IN_PROGRESS/READY_FOR_REVIEW.
M2-001–M2-007 DONE; M2-008/Q2-001/M3-001 BLOCKED. Latest pointers agree on the
runner blocker, exact existing test target and pending human correction review.
No source/runner change, provisioning/migration/destructive DB operation, protected
DB connection, dependency/security change, staging, commit or push occurred.

### M2-008 identified source and test fingerprints

SHA-256 below identifies all 85 current src/migrations/tests Python files, each
unchanged from this execution's startup inventory. This ties passing module-suite/
review evidence to actual working contents, not HEAD alone. It is not a full
standard-runner VERIFIED claim. Runner fingerprint:
`scripts/verify.ps1` = `6fc918a7190670155c1dd544b5487b1af03e995cfb715e540b1617e6f4ea1dbb`.

| Path | SHA-256 |
| --- | --- |
| `migrations/env.py` | `47a6db8ff9baa16314ba0fa8b66874e72bfb3dca755e140c195f8bddf5d5d4de` |
| `migrations/versions/2c8c464e7661_baseline.py` | `c727c4971a70d0a6a5a97db3380c1a6720ac1d3de6dc2af99666831c1516f6e3` |
| `migrations/versions/41ca12d774db_create_plugin_registrations.py` | `ce26d91df776792afa4c34479b0244457f7ae36e860b3b88573399293c890972` |
| `migrations/versions/8bd742c93e10_create_quality_gate_policies.py` | `2df91830c3142c5441764e151f764c1ac7ca3a91e1a47d4d90cf8b34d7c9adff` |
| `migrations/versions/b62f4e9a730c_create_preprocessing_tables.py` | `7aaeeed01453863c7c46d1d81941eaa40ccdf767db546a496e067f1b17ca1c96` |
| `migrations/versions/ca6f9e2b3104_create_workflows.py` | `52f1715138d84a654f3d53d0fc84a686c79cdbe062c731a41662fb636f80c640` |
| `migrations/versions/e72a9c418b06_create_validation_results.py` | `d71b569be8c578f5631027987b4c0ff68af0c519710777c28d5a8ef033901ed4` |
| `migrations/versions/f633438c4c6e_create_dataset_tables.py` | `e490e8597226c2b5ddf64da8e14d567a08e2840ceb26ce7ce7770eb7595692d6` |
| `src/ai_lifecycle/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/api/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/api/main.py` | `9ce971883396cc2f589603dd10616ad1b72c2ed35fe44748d238a728af21e4b9` |
| `src/ai_lifecycle/audit_provenance/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/cli/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/common/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/common/authorization.py` | `9247c4613820192c6e8159a7b81b5b0f6ba167cf7675d9d7b5c7cd2d11268402` |
| `src/ai_lifecycle/common/immutable_json.py` | `d464c68356d127c17af1df5844064adde6b20043fd6e7bbadfaae25b0ea7fbfd` |
| `src/ai_lifecycle/dataset/__init__.py` | `289a96199087b5b0c2a51b82dba32fd76754a454db8efa8b34382dd7d1928f90` |
| `src/ai_lifecycle/dataset/errors.py` | `7f160fdd0197999609af110cf5ce0c3171777b8a1545abde83eca201c0685146` |
| `src/ai_lifecycle/dataset/models.py` | `db56326fb997978d29e35fe11bedc73ccd1c337415e7b2e8f27adab724a41147` |
| `src/ai_lifecycle/dataset/preprocessing_contracts.py` | `d2df1f1dac11fa1d6444e4d68080fca94b50d533be22e33b1c1ccd4f0deabe81` |
| `src/ai_lifecycle/dataset/preprocessing_snapshots.py` | `572b3c069c6acec08819d77b24ed8076bff71f9b9183526b57358debf88f5bbb` |
| `src/ai_lifecycle/dataset/repository.py` | `e38f980edc352cb78026d879360775fb48b8060209ab25b033bd2899f5e49de0` |
| `src/ai_lifecycle/dataset/schemas.py` | `d23bbe2987513484584c5f4b6620da8805a8a3a7cdf58b04464147cfc0647f56` |
| `src/ai_lifecycle/dataset/service.py` | `0290d66746e98e6b4f5f32d0b3590b6cc4a4408948f976bd206a663138469975` |
| `src/ai_lifecycle/domain_contract/__init__.py` | `8be2150ccf2b138957d27d8684b4c79b9b8db2e7ae236c6bfee448e1ee49ec00` |
| `src/ai_lifecycle/domain_contract/capabilities.py` | `54eb96c303cb0d4a28081625a42113924499e050ae3396d13c86d18cc1c852cd` |
| `src/ai_lifecycle/domain_contract/schemas.py` | `17d8c47c803e8366845c437ec21bd4f9d2731f0a2d8846f4e0d93356a3ba6e9f` |
| `src/ai_lifecycle/evaluation/__init__.py` | `db7d02097e701ad81d7cd9d8f960bf80686344754728754dbc6a2ca6f5c42f39` |
| `src/ai_lifecycle/evaluation/errors.py` | `8731f685035851b78bbdc95f6170be747b298845bcccad6ea7a730b46ef8d6b1` |
| `src/ai_lifecycle/evaluation/models.py` | `bc71c49cff2e026b4a4996857728e7db2a572e728a814b72a68ec17cfe07a082` |
| `src/ai_lifecycle/evaluation/repository.py` | `a8edf88e0a336dcde7e330fcc9d8c1753a90f44947a5bdae15934f4d3a5b2e92` |
| `src/ai_lifecycle/evaluation/schemas.py` | `40c62f1165c64f7e24358901cbb50533c99f28242041a1b6b22c19a2d188c368` |
| `src/ai_lifecycle/evaluation/service.py` | `fd79495b26f862bb5a4bcd76800d297d55ccec793088c86a5b04c78eea35c67e` |
| `src/ai_lifecycle/human_review/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/infrastructure/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/infrastructure/config.py` | `93664d208da6a8df0612f35e861354acef7bb097cf4968ce1f118ddfabe17fa5` |
| `src/ai_lifecycle/infrastructure/database.py` | `221f82c6c003633ab43f3aa44c3c31bf4dbd7b96200cbb8da6fbfbe4bba7fade` |
| `src/ai_lifecycle/model_lifecycle/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/plugin_management/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle/plugin_management/artifact_integrity.py` | `705553ac67a93f19995994ead1acc6c32c7c307bc7542b6c322a1eea63889fb3` |
| `src/ai_lifecycle/plugin_management/capability_handles.py` | `43035bfcb6317ab8f446e3d4868ea58c3a1cd9971d61695e60254add3838bd85` |
| `src/ai_lifecycle/plugin_management/capability_validation.py` | `6f20a13f3465e8727afb595ef82d5586add7ba4e30939f31a9da2575d01c0e34` |
| `src/ai_lifecycle/plugin_management/errors.py` | `0e0dcf1824ecc00f6d98cfa1ad397ea8c89c19011d9c5eaf85f5f70dc75f0531` |
| `src/ai_lifecycle/plugin_management/loader.py` | `9363f5ec13740258d5a7f4dd495a7c46f093b35a3b61716601c4273a9cdaab95` |
| `src/ai_lifecycle/plugin_management/models.py` | `29889c9279aed983939f528d57c24e1da7810bb29d4c26c2de1165f3d9e22a9f` |
| `src/ai_lifecycle/plugin_management/registration_validation.py` | `c2b1dc252eb9eb6647c251ed8fa0ec7a49192d5fd7fd5132d9dda9b9a69307bd` |
| `src/ai_lifecycle/plugin_management/repository.py` | `55d51a9826e061e30de598025edddcfd35016564ee0f2c75b6ee821a74ccc08f` |
| `src/ai_lifecycle/plugin_management/resolver.py` | `49764f255553347365858e5a24bbff278a796d012712b51be9c006fd16adfd4e` |
| `src/ai_lifecycle/plugin_management/schemas.py` | `e456372d08f03c08560fee28715071be220b4d206e9d797fe94e31e66823cc80` |
| `src/ai_lifecycle/plugin_management/service.py` | `54f113a5acfa86e899a7fa8010ef4f3b3f8bbd7564e6daaee92bafb0ae61ea75` |
| `src/ai_lifecycle/plugin_management/verification_contracts.py` | `1b78671f4b1c89e8fb07ce59df66381bda07674e81184907ee262ce5ab1c2cd7` |
| `src/ai_lifecycle/workflow/__init__.py` | `5efc82da7f5ad6bab6ab0059b28f90beef11e2ba18bfffe95e4742b6db79de20` |
| `src/ai_lifecycle/workflow/errors.py` | `e9b011265007215cd12c5518a30cb3c51b42c97f6ef35db63a0ab1b31f341c05` |
| `src/ai_lifecycle/workflow/models.py` | `331ba354d855ebc7fa840c103080f9f33dc5e1cd8976410101d13a9d2474d831` |
| `src/ai_lifecycle/workflow/preprocessing_contracts.py` | `9db04aed70263d140f03eac6ea6f331f4235a3f5729d2f7b73ca379f69ff5824` |
| `src/ai_lifecycle/workflow/repository.py` | `70f4a534a76e2a86547be0b19cc7eeea90e49b3a410687ea9e8c1ad035b9283d` |
| `src/ai_lifecycle/workflow/schemas.py` | `c67e1fa4c331a6d615e9a6308b3e18c1efa2421bc2af833ad90ca60d28f80f00` |
| `src/ai_lifecycle/workflow/service.py` | `1027729f08de07eadf3e97ed46cf52b95baf7bec4213190654ae379409fd3c27` |
| `src/ai_lifecycle/workflow/state.py` | `d5bae58f166cca60a0bd1bac4400ba978b4821b5dcb008175b2ab9b305e4c439` |
| `src/ai_lifecycle/workflow/validation.py` | `2352ad1724b0abfcad568df0874659b7f1b0aedab56f77a29359767552210549` |
| `src/ai_lifecycle_plugins/__init__.py` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `src/ai_lifecycle_plugins/fake_demo/__init__.py` | `ae9b7dcc86145f610811e8f3ed3c3d0de7697cdfb55b60b15dba4fc3a083d8c9` |
| `src/ai_lifecycle_plugins/validation_only_demo/__init__.py` | `76cb2a52243d67a92d70663671b5225add51c847d0ef20c2f8d51f0009afaf5e` |
| `tests/architecture/test_import_boundaries.py` | `4116d753c09666b3c7d1c5ca8e0ab1522e6b6476387ff663a93b0850d6af10f8` |
| `tests/contract/test_domain_plugin_contract.py` | `b812e361d8233cac383dca7cf5b53e95258c101239e00da48974414974b3a0ab` |
| `tests/integration/conftest.py` | `90a5d09cfd085f379b8161bf870fabfe27068ddf817fccb09ef4a3eb86191735` |
| `tests/integration/test_dataset_service.py` | `c2ffc932e57a8495bdd50920ea27e40af1395bc7779f3f245deb493fc20b106f` |
| `tests/integration/test_domain_validation.py` | `22dddc2c77cd3a950dcdde4688e72e112776d63e37803a1dde7a495d65ca1b62` |
| `tests/integration/test_plugin_registry_service.py` | `4e2374bb3e6fae261325f9891a6983ade4c5ecb4e8cba56a46e1f9d9696f74aa` |
| `tests/integration/test_plugin_resolver.py` | `e045dd05affa33085978b35de278451d03fa3c1a14fecfee8d35d25fc0b8aa9c` |
| `tests/integration/test_preprocessing_migrations.py` | `ae142fb76a2758a878df434383e7687a811ab5c5fb520371d236e8eda030aec3` |
| `tests/integration/test_preprocessing_service.py` | `e7493bcb4ea3f5edcbcecd8c18ada261413f5e684400211a7d19cea8ccedea70` |
| `tests/integration/test_quality_gate_policy_service.py` | `9a448308396be645b974ed8bb0c0f5a41d1e501a13b125a26485e75f76b6060b` |
| `tests/integration/test_workflow_service.py` | `844dfba3654f8cc98df7b19064d9d7018cdef0e4f8689b3e3c494582d8b2a558` |
| `tests/unit/test_api_app.py` | `22edfdd8583f0e222459470c964d8696bfbd8bc925d1eeb3009d305120d723de` |
| `tests/unit/test_plugin_artifact_integrity.py` | `7fef67c4f4dd959ae0ea8e160cff75b97e9f59c7c5b59a21e03adf9561806391` |
| `tests/unit/test_plugin_capability_validation.py` | `a8a05640308e938c7f04fce9e6ff76b88c7979036948ee3033587ef1594b332b` |
| `tests/unit/test_plugin_loader.py` | `a21d3c722b423cd6785e58bbed6a6b588469a0f7904a262aa27402b2d2db71f9` |
| `tests/unit/test_plugin_registration_validation.py` | `a9aee1c88565ad1afe38e2935a7f005200df4772db8d103982e07b2dfb41ab82` |
| `tests/unit/test_preprocessing_contracts.py` | `852c6ae8d2e3863cffa0f419fd4149c2c55405d51d3d33e5a67520ec6c6a6f77` |
| `tests/unit/test_preprocessing_schema.py` | `b8c2078b6f789784be7a0bef120f65a22c9daf53b60073f990ffc55a7d906543` |
| `tests/unit/test_quality_gate_policy_schemas.py` | `4f6b222f71df9d93bbc7dbb5ab03dd451e87305663e8daecfbc54bccc4dfd056` |
| `tests/unit/test_validation_evidence.py` | `cdf84c47034b0b7fd26f060f77ec3d6e1885721c2b009c19679de88018b3fd54` |
| `tests/unit/test_workflow_schemas.py` | `9ad6d71c6f7044d0aac4b4bdd914de86c572edc60b6cbfda44181d2743692a8c` |
| `tests/unit/test_workflow_state.py` | `dc652d19eacd77eb5dabb5b2927fafbd8a49158d2b871fc684b39c5a0481f830` |


## M2-007 disposable migration qualification — 2026-10-10

Historical M2-007 handoff: **M2-007 DONE**; M2-001–M2-007 DONE; STOP before M2-008.
Disposable target qualified and conditionally dropped; catalog absence verified.
Full M2 verification and human acceptance remain pending.
Latest [task-specific grant](checkpoint-4.2b-tasks.md#disposable-m2-007-grant--received-2026-10-10)
permits only one new ai_lifecycle_m2_migration_test and conditional cleanup.
Both ai_lifecycle and ai_lifecycle_m2_test are protected, including connections.

Preflight **PASS / exit 0**: master/full 1dda491, empty index, 21 existing dirty
paths; 125 existing-file fingerprints captured. Exact healthy
/ai-lifecycle-framework-db-1, container
5a36d0cd847842461625ec49ebadf4cd08f6478e84666dd652cb56217892ca2f,
project ai-lifecycle-framework/service db/image postgres:17-alpine.
Published localhost:55432 routes to internal 5432. Read-only postgres maintenance
query used host(inet_server_addr()) and ipaddress comparison: 172.19.0.2,
PostgreSQL 170011, transaction_read_only=on, existing role OID 10 with creation
capability. New target absent. Single b62f4e9a730c head; immediate e72a9c418b06
predecessor. All seven revision upgrade/downgrade bodies reviewed: only expected
table/index creation/deletion; op.f names the existing DatasetVersion index.
Only b62->e72 downgrades are authorized; older drops will never execute.
Settings can be overridden process-locally; permanent .env/Compose protected.

Creation **PASS / exit 0**, after repeated complete preflight PASS and immediate
identity/absence recheck. CREATE DATABASE ai_lifecycle_m2_migration_test TEMPLATE
template0 executed once, existing configured role unchanged. Recorded DB OID
25389, owner role OID 10, same container ID/address above. Connected only to that
new DB read-only: exact name/OID/owner/server verified; zero user relations and
only public user schema. No retry/elevation, protected connections zero.
At the creation boundary these checks were PENDING; phases A–D, sentinel
preservation, scoped verification and conditional cleanup subsequently PASS
as recorded below. Earlier M2-003–M2-006 evidence is historical.

### M2-007 executed verification and pre-cleanup evidence

Recorded before conditional DROP, 2026-10-10; historical pre-cleanup state was
IN_PROGRESS. Cleanup and absence subsequently passed as recorded below. Verified contents are the new
`tests/integration/test_preprocessing_migrations.py`; all application code,
existing tests and seven revision files remain protected. No architecture change.

| Executed check / command | Actual result and scope |
| --- | --- |
| Read-only preflight; repeated immediately before creation | PASS / exit 0 twice; exact Docker/route/normalized PG identity, role capability, absence, seven reviewed revisions, single head/predecessor |
| Conditional CREATE DATABASE ... TEMPLATE template0 and empty identity | PASS / exit 0; exactly one new target, OID 25389 / owner OID 10; zero user relations, only public user schema |
| Opt-in `pytest tests/integration/test_preprocessing_migrations.py -q -s --tb=no` through existing Python/process-local guard wrapper | PASS / exit 0: 1 scenario, 12.07s; phases A–D below; no repair/retry |
| A: empty base -> b62f4e9a730c | PASS; all eight application tables empty; actual current/head agree; live compare_metadata=[] and Alembic check reports "No new upgrade operations detected." |
| A/C/D schema details | PASS; exact table inventory, PK/unique constraints/backing unique indexes, four RESTRICT FKs, JSONB and nullability match ORM; preprocessing CHECK has all four statuses; older DatasetVersion index included in full parity and stable old-schema signature |
| B: b62 -> e72a9c418b06 and old-schema baseline commit | PASS; only new tables absent; nine uniquely owned rows committed in six old tables; separate valid IN_PROGRESS and invalid VALIDATION_FAILED Workflows/results, exact source/evaluation/plugin/policy IDs/config pins |
| C: e72 -> b62 | PASS; full old-table schema signature, every persisted column/row and counts unchanged in fresh read-only Sessions; new tables empty |
| D: synthetic evidence, b62 -> e72 -> b62 | PASS; one valid synthetic operation/artifact committed; only new tables removed; all old schemas/rows unchanged; final parity/current b62; both new tables empty, no false restoration |
| Independent final read-only identity/current/parity/sentinel check | PASS / exit 0; OID/owner/address unchanged; complete snapshot SHA-256 d588cf0b3ab5d5cbd254b6fca122b51d59fddfa145bf0e4694851545ab1ac940; all application rows owned, preprocessing rows zero |
| Ordinary new-file pytest without opt-in | PASS safeguard / exit 0: 1 SKIPPED, zero Engine.connect/raw_connection attempts; both protected target names rejected before connection setup |
| Offline unit/contract/architecture regressions | Initial FAIL / exit 1: 286 passed, four setup errors in test_plugin_artifact_integrity (sandbox pytest numbered temp directory unavailable). Existing environment rerun with normal temporary-directory access: PASS / exit 0, 290 passed in 2.16s, connection methods instrumented: zero attempts. No code/config fix or dependency change |
| Ruff / mypy | PASS / exit 0: ruff check src migrations tests; ruff format --check . (92 files); mypy src migrations tests (85 files). Initial new-file authoring checks found formatting/Any return annotation issues; corrected only the new file before DB creation, final checks PASS |
| Windows PowerShell 5.1 standard runner | Invoked process-only RemoteSigned via child, `& .\scripts\verify.ps1`, deliberately without full-suite target switch: overall FAIL / exit 2 at explicit permission gate. Static checks, file head and both Git whitespace checks PASS; current/agreement/full-suite/metadata steps SKIPPED with no runner connection. M2-008/full-suite verification outside this task; separately executed M2-007 current/parity above PASS |

Execution used process-local DATABASE_URL/APP_ENV=test, exact target opt-in,
created-this-execution proof, OID/owner/container/address. The new test validates
configuration before connection; revalidates Docker and PG identity, migration
hashes/head/predecessor and current revision before every migration, and afterwards.
It never provisions, drops a database, stamps, resets, or downgrades below e72.
No shared db_session/default get_engine fixture. All Sessions end lexically;
NullPool connections and explicit engine disposal close before operator cleanup.
The test is deliberately one fail-closed scenario: an existing populated target
cannot satisfy its empty-base guard. Opt-in is not self-granted database authority.

Synthetic evidence is DB-only; its canonical reference/hash/envelope proves
persistence and intentional new-table loss, **not D1 byte/hash/durability
publication**. No plugin, artifact file, store or coordinator invoked.
Both protected databases had zero connections throughout this execution.

Persisted baseline (all fields, IDs, relationships, aware timestamps, enums and
JSON), captured after commit and compared unchanged after every later boundary:

```json
{
  "dataset_versions": [
    {
      "content_identity": "sha256:2222222222222222222222222222222222222222222222222222222222222222",
      "created_at": "2026-10-10T14:27:18.060698+00:00",
      "created_by": "9913a7a8-9ca2-462b-a629-13c25a1411e4",
      "dataset_id": "6caa5592-bc44-42ae-b7eb-7664c560498b",
      "id": "c14a181d-a279-4c47-bd06-e12937ddd274",
      "manifest_ref": "synthetic://m2-007/evaluation",
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "version": 2
    },
    {
      "content_identity": "sha256:1111111111111111111111111111111111111111111111111111111111111111",
      "created_at": "2026-10-10T14:27:18.060698+00:00",
      "created_by": "9913a7a8-9ca2-462b-a629-13c25a1411e4",
      "dataset_id": "6caa5592-bc44-42ae-b7eb-7664c560498b",
      "id": "d6d84fe8-a797-43ca-a1e2-b3df6709c362",
      "manifest_ref": "synthetic://m2-007/source",
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "version": 1
    }
  ],
  "datasets": [
    {
      "created_at": "2026-10-10T14:27:18.060698+00:00",
      "created_by": "9913a7a8-9ca2-462b-a629-13c25a1411e4",
      "description": "owned historical sentinel",
      "id": "6caa5592-bc44-42ae-b7eb-7664c560498b",
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "name": "m2-007-6caa5592-bc44-42ae-b7eb-7664c560498b"
    }
  ],
  "plugin_registrations": [
    {
      "artifact_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "artifact_ref": "synthetic://m2-007/plugin",
      "capabilities": [
        "VALIDATION",
        "PREPROCESSING",
        "TRAINING",
        "EVALUATION"
      ],
      "domain_type": "migration-fixture",
      "id": "53c19f80-ecb1-40cd-a0a7-2ea34f8f1af2",
      "name": "owned migration sentinel",
      "plugin_id": "m2-007-53c19f80-ecb1-40cd-a0a7-2ea34f8f1af2",
      "registered_at": "2026-10-10T14:27:18.060698+00:00",
      "registered_by": "9913a7a8-9ca2-462b-a629-13c25a1411e4",
      "registration_metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "status": "ACTIVE",
      "validation_status": "VALID",
      "version": "1.0.0"
    }
  ],
  "quality_gate_policies": [
    {
      "combination_rule": "ALL",
      "conditions": [
        {
          "metric": "accuracy",
          "operator": "GREATER_THAN_OR_EQUAL",
          "threshold": 0.9
        }
      ],
      "created_at": "2026-10-10T14:27:18.060698+00:00",
      "created_by": "9913a7a8-9ca2-462b-a629-13c25a1411e4",
      "id": "90c0410c-8682-4880-9335-5ecdab08385d",
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "policy_key": "m2-007-90c0410c-8682-4880-9335-5ecdab08385d",
      "source_plugin_registration_id": "53c19f80-ecb1-40cd-a0a7-2ea34f8f1af2",
      "status": "ACTIVE",
      "version": "1.0.0"
    }
  ],
  "validation_results": [
    {
      "created_at": "2026-10-10T14:27:17.959493+00:00",
      "id": "2ca5d58a-6862-47f0-916b-8ec8177bc126",
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "summary": "invalid historical evidence",
      "valid": false,
      "violations": [
        "synthetic domain-invalid input"
      ],
      "warnings": [
        "migration sentinel"
      ],
      "workflow_id": "de1dda5b-07f0-4ec6-b220-170135969b05"
    },
    {
      "created_at": "2026-10-10T14:27:17.959493+00:00",
      "id": "71412215-f5dc-4d52-8f68-58196bf800b2",
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "summary": "valid historical evidence",
      "valid": true,
      "violations": [],
      "warnings": [
        "migration sentinel"
      ],
      "workflow_id": "2e55e925-a587-48b0-b5f2-9d8f8c3431e7"
    }
  ],
  "workflows": [
    {
      "completed_at": null,
      "created_at": "2026-10-10T14:27:18.060698+00:00",
      "evaluation_dataset_version_id": "c14a181d-a279-4c47-bd06-e12937ddd274",
      "failure_reason": null,
      "id": "2e55e925-a587-48b0-b5f2-9d8f8c3431e7",
      "initiated_by": "9913a7a8-9ca2-462b-a629-13c25a1411e4",
      "lifecycle_config": {
        "evaluation_config": {
          "split": "holdout"
        },
        "preprocessing_config": {
          "normalize": true
        },
        "training_config": {
          "epochs": 2
        },
        "validation_config": {
          "strict": true
        }
      },
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "plugin_registration_id": "53c19f80-ecb1-40cd-a0a7-2ea34f8f1af2",
      "quality_gate_policy_id": "90c0410c-8682-4880-9335-5ecdab08385d",
      "source_dataset_version_id": "d6d84fe8-a797-43ca-a1e2-b3df6709c362",
      "started_at": "2026-10-10T14:27:17.959493+00:00",
      "state": "IN_PROGRESS"
    },
    {
      "completed_at": "2026-10-10T14:27:17.959493+00:00",
      "created_at": "2026-10-10T14:27:18.060698+00:00",
      "evaluation_dataset_version_id": "c14a181d-a279-4c47-bd06-e12937ddd274",
      "failure_reason": null,
      "id": "de1dda5b-07f0-4ec6-b220-170135969b05",
      "initiated_by": "9913a7a8-9ca2-462b-a629-13c25a1411e4",
      "lifecycle_config": {
        "evaluation_config": {
          "split": "holdout"
        },
        "preprocessing_config": {
          "normalize": true
        },
        "training_config": {
          "epochs": 2
        },
        "validation_config": {
          "strict": true
        }
      },
      "metadata": {
        "m2_007": "6caa5592-bc44-42ae-b7eb-7664c560498b",
        "nested": [
          1,
          {
            "flag": true,
            "null": null
          }
        ]
      },
      "plugin_registration_id": "53c19f80-ecb1-40cd-a0a7-2ea34f8f1af2",
      "quality_gate_policy_id": "90c0410c-8682-4880-9335-5ecdab08385d",
      "source_dataset_version_id": "d6d84fe8-a797-43ca-a1e2-b3df6709c362",
      "started_at": "2026-10-10T14:27:17.959493+00:00",
      "state": "VALIDATION_FAILED"
    }
  ]
}
```

Intentional evidence loss at D (these rows are NOT restored by re-upgrade):

```json
{
  "prepared_data_artifacts": [
    {
      "artifact_hash": "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      "artifact_ref": "local://prepared/2e55e925-a587-48b0-b5f2-9d8f8c3431e7/6fae16fa-358e-4e72-a458-1a1a14bd874d/3a57d224-dd87-4079-b6ea-4ff4c11af4b4/artifact.bin",
      "created_at": "2026-10-10T14:27:21.285318+00:00",
      "id": "376b2cc9-31f1-4f1a-8c8d-8c54686e8587",
      "metadata": {
        "synthetic": true
      },
      "preprocessing_operation_id": "6fae16fa-358e-4e72-a458-1a1a14bd874d"
    }
  ],
  "preprocessing_operations": [
    {
      "completed_at": "2026-10-10T14:27:21.285318+00:00",
      "error_info": null,
      "id": "6fae16fa-358e-4e72-a458-1a1a14bd874d",
      "metadata": {
        "completion": {
          "applied_config": {
            "normalize": true
          },
          "output_metadata": {
            "synthetic": true
          },
          "preprocessing_summary": "synthetic persistence only",
          "schema_version": 1
        },
        "purpose": "M2-007 synthetic DB proof"
      },
      "plugin_registration_id": "53c19f80-ecb1-40cd-a0a7-2ea34f8f1af2",
      "preprocessing_config": {
        "normalize": true
      },
      "source_dataset_version_id": "d6d84fe8-a797-43ca-a1e2-b3df6709c362",
      "started_at": "2026-10-10T14:27:21.269769+00:00",
      "status": "SUCCEEDED",
      "workflow_id": "2e55e925-a587-48b0-b5f2-9d8f8c3431e7"
    }
  ]
}
```

Structured completed migration result, retained before DROP:

```json
{
  "all_rows_owned": true,
  "baseline_sha256": "d588cf0b3ab5d5cbd254b6fca122b51d59fddfa145bf0e4694851545ab1ac940",
  "cleanup": "PENDING operator conditional gate",
  "final_revision": "b62f4e9a730c",
  "historical_counts": {
    "dataset_versions": 2,
    "datasets": 1,
    "plugin_registrations": 1,
    "quality_gate_policies": 1,
    "validation_results": 2,
    "workflows": 2
  },
  "new_rows_after_reupgrade": 0,
  "oid": 25389,
  "owner_oid": 10,
  "phases": {
    "A": "PASS",
    "B": "PASS",
    "C": "PASS",
    "D": "PASS"
  },
  "protected_connections": 0,
  "synthetic_lost_ids": [
    "6fae16fa-358e-4e72-a458-1a1a14bd874d",
    "376b2cc9-31f1-4f1a-8c8d-8c54686e8587"
  ],
  "target": "ai_lifecycle_m2_migration_test"
}
```

Verified new test SHA-256: ae142fb76a2758a878df434383e7687a811ab5c5fb520371d236e8eda030aec3.

Conditional cleanup: **PENDING**. Every required M2-007 migration/preservation/
roundtrip criterion above passed; all nine remaining application rows match the
owned baseline. This evidence is durably written before any DROP. Operator must
still freshly validate Docker/DB OID/owner/name, closed Sessions and zero other
connections via maintenance postgres; otherwise preserve target and STOP.
No human M2 acceptance or M2-008 execution is claimed.


### M2-007 conditional cleanup and stop

**PASS / exit 0**, performed only after the preceding evidence was saved and
re-read from this ExecPlan. Independent final read-only target snapshot exactly
matched all nine owned sentinel rows/checksum/counts; new rows zero. All Sessions
closed, NullPool engines disposed. Fresh maintenance postgres read-only identity
and catalog checks, then another immediate Docker/route and catalog recheck before
DROP: exact name ai_lifecycle_m2_migration_test, OID 25389 / owner OID 10 unchanged,
same existing role/instance, zero target pg_stat_activity connections.
Executed DROP DATABASE ai_lifecycle_m2_migration_test once, without FORCE,
session termination, privilege elevation or retry. Separate read-only maintenance
catalog query confirmed both the exact name and recorded OID absent.

M2-007 acceptance complete: DONE; M2-008 remains TODO / NOT STARTED. STOP for human
review and an explicit M2-008 instruction with an exact verification target and
operation scope. This execution's disposable target no longer exists. Neither
protected database was connected to. No full M2/4.2B VERIFIED/APPROVED claim.

Pre-cleanup snapshot/result above is historical evidence (cleanup PENDING there
was accurate at capture); this paragraph records the later completed cleanup.
Pre-cleanup file QA PASS: 120 protected existing files, HEAD/index and accepted
Q1/Q2/directions unchanged. Final documentation/Git QA recorded below separately.

### M2-007 final documentation and Git QA

**PASS / exit 0**, after cleanup and all handoff updates. Exactly five existing
execution documents changed in this execution plus one new focused migration
test; all 120 other captured files unchanged, including AGENTS.md/.agent/PLANS.md,
all accepted M1/M2 application code/tests, seven revision files, .env/Compose.
Q1/Q2/accepted-direction section hashes unchanged; master/full 1dda491 and the
empty index byte-identical. Prior 21 dirty paths preserved; total now 22.
Strict UTF-8/no BOM/newlines/whitespace/fences, 73 local links/anchors and all 22
task definitions/fields/dependencies/acyclic graph PASS: 11 DONE, 9 TODO, 2 BLOCKED.
M2-001–M2-007 DONE; M2-008 TODO, Q2-001/M3-001 BLOCKED. Both git diff --check and
git diff --cached --check PASS. Rechecked final test safeguards: 1 ordinary-run
SKIPPED with instrumented zero connection attempts, both protected database names
rejected before engine creation. Verified test SHA-256 remains
ae142fb76a2758a878df434383e7687a811ab5c5fb520371d236e8eda030aec3.

Scoped agent safety review PASS: additive chain unchanged, only b62->e72 drops,
identity assertions retained before each destructive action, actual all-field/
schema preservation and new-row loss proven, default fixture bypass avoided,
conditional cleanup respected. This is not human architecture/M2 acceptance.
No M2-008, Q2/M3–M5, protected DB connections, permanent environment/dependency/
security changes, staging/commit/push/reset/branch changes. STOP for human review.

## Corrected PostgreSQL preparation and M2 execution — 2026-10-10

Historical M2-003–M2-006 execution record; its old STOP/grant wording is superseded
only by the task-specific M2-007 evidence above.

**Current rollup: M2-003–M2-006 DONE; STOP at M2-007 BLOCKED.** Dedicated test
preparation, 50 targeted PostgreSQL cases, 290 offline regressions, Ruff/mypy and
final current/parity/owned-cleanup checks PASS. Full M2/4.2B verification and human
acceptance remain pending. No M2-007, Q2/M3–M5 or Git write executed. Detailed
per-task evidence below identifies contents and preserves all failures/reruns.


Latest direct maintainer resume message explicitly preserves the conditional grant
and corrects the address representation comparison. Prior STOP evidence below is
historical. Full fresh read-only preflight **PASS / exit 0**, using
host(inet_server_addr()) and Python ipaddress identity comparison against freshly
inspected Docker: project/service/image/health, localhost published 55432 → internal
5432, address 172.19.0.2, maintenance postgres, read_only on, PostgreSQL 17, existing
role creation privilege and test target absence all independently confirmed.
No identity assertion removed or hardcoded success. A file-inspection harness
initially rejected Alembic op.f; read-only AST inspection confirmed it only formats
an index name. Corrected helper classification, retained all identity checks and
reran the full preflight successfully before any DB write.

Conditional preparation **PASS / exit 0**: repeated full preflight plus immediate
read-only identity/absence recheck, created exactly ai_lifecycle_m2_test once using
CREATE DATABASE ... TEMPLATE template0 (clean built-in template; existing role,
no grants/extensions/infrastructure changes). Verified exact connected test DB,
server address/internal port, zero user relations and only public user schema.
Existing seven-file additive chain reviewed; single b62f4e9a730c head. Alembic
current on empty new DB returned no revision, then upgrade b62f4e9a730c applied only
the existing chain. Actual current **b62f4e9a730c (head)**; Alembic check **PASS**, "No
new upgrade operations detected." DATABASE_URL/APP_ENV=test were process-local,
Settings cache cleared/rechecked before Alembic. Never connected to ai_lifecycle;
.env/Compose unchanged. No downgrade/stamp/reset/drop or M2-007 procedure executed.

At the preparation boundary, M2-003 resource gate was satisfied: BLOCKED → TODO →
IN_PROGRESS. The authorized scope was limited to
Dataset repository/exact query services and owned integration fixtures, followed
sequentially by eligible M2-004–M2-006. Caller-owned transactions and accepted
trusted-caller D1/D3 constraints remain unchanged. Baseline: master/full 1dda491,
empty index, 18 existing paths and 124 existing-file hashes captured; all eight M1
fingerprints and M2-002 model/revision/mapper/test contents remain protected.

### M2-003 executed evidence — 2026-10-10

Exact queries read operation/artifact together with one outer-join statement, so
a concurrent completion cannot produce a split RUNNING/artifact observation.
Snapshot projection and paired M1 completion validation enforce state/cardinality,
canonical producer/Workflow URI and complete envelope; corrupt evidence raises,
absence alone returns None/NotFound. Fresh selects and locked reads use
populate_existing. No foreign persistence imports or architecture deviation.

Inspected owned integration fixture before execution: explicit process DATABASE_URL,
APP_ENV=test and observed server address required, exact target/revision verified
read-only first; unique parent UUIDs, owned operation/artifact identification and
FK-safe exact cleanup, no global db_session/default engine, truncate/schema/reset.
Synthetic descriptors prove DB behavior only.

PASS / exit 0: targeted test_preprocessing_service.py **8 passed in 5.24s**
(initial 7 passed before splitting stale-read cases); offline unit/contract/
architecture **290 passed in 5.34s**; Ruff lint/format **84 files** and mypy
**84 source files** PASS. Initial authoring lint found 12 long lines, resolved by
formatting the new test; mypy caught the aggregate field name artifact instead of
prepared_data_artifact, corrected to the existing M1 API before DB tests. No
unresolved required failure or architecture finding. M2-003 IN_PROGRESS → DONE;
M2-004 TODO → IN_PROGRESS. No checkpoint/milestone approval inferred.

Identified working contents (master/full 1dda491; no commit):

| Path | SHA-256 |
| --- | --- |
| src/ai_lifecycle/dataset/repository.py | b3a855876137596d7daeb581601e88b4bbb23871582aa446fc80bf90c6bdbab3 |
| src/ai_lifecycle/dataset/service.py | 7b3089a1d9546747997e5bd7fc1741233f6b4fe27b11f59ceafbca245701b14f |
| tests/integration/test_preprocessing_service.py | 62aa5c49e3fadcdeb8290d75a5cbab32c4be476b9d47d5538d90e0736d497ed2 |

### M2-004 executed evidence — 2026-10-10

Implemented trusted internal create/mark-running/fail methods with root DTO
revalidation, fresh row locks, existing error types, exact creation pins and caller
Workflow-before-operation/auth/evidence/phase preconditions documented. CREATED
permits only INPUT_UNAVAILABLE/PLUGIN_UNAVAILABLE/CONTEXT_INVALID/PREPARATION_FAILED;
RUNNING may record classified failure. Final/repeat commands conflict. JSON is
detached before JSONB persistence, safe messages only; state/timestamps/error/no
artifact remain consistent. All methods flush only; SQLAlchemy errors propagate.

Inspected each added test: same fail-closed target fixture and UUID-owned setup/
cleanup, only owned state transitions/commits/rollbacks. PASS / exit 0: complete
targeted integration file **29 passed in 27.32s**, Ruff lint/format **84 files**,
mypy **84 source files**. Initial mypy flagged two test-only narrowing/None
comparison expressions; corrected assertions before DB execution, rerun PASS.
No unresolved required check or architecture finding. Prior 290 offline regression
PASS remains valid for unchanged baseline paths; final regression rerun follows
completion/concurrency changes. M2-004 IN_PROGRESS → DONE; M2-005 TODO → IN_PROGRESS.

Identified working contents (master/full 1dda491; no commit):

| Path | SHA-256 |
| --- | --- |
| src/ai_lifecycle/dataset/repository.py | e38f980edc352cb78026d879360775fb48b8060209ab25b033bd2899f5e49de0 |
| src/ai_lifecycle/dataset/service.py | 5d787227ce1c2dadfb2975b89dafd97334b1d51df72a74bac17d9130aeb6f3dc |
| tests/integration/test_preprocessing_service.py | d0324702182d40aac51d5d46065e9df768bc65d2bd69d7ea0949599aada86231 |

### M2-005 executed evidence — 2026-10-10

Atomic completion implemented on existing DatasetCommandService, RUNNING-only
with fresh lock and root/nested command revalidation. Builds/revalidates candidate
operation, descriptor and aggregate before mutating rows, enforces URI Workflow/
producer, preserves independent requested/applied/output/descriptor namespaces,
inserts one artifact and flushes SUCCEEDED/envelope together. No commit, file I/O,
store/verifier/coordinator/token or changed M1 contract. Explicit D1 actual-byte/
hash/no-overwrite/durability and trusted caller auth/evidence/pin/phase preconditions
are documented on the API. Schema syntax and synthetic fixtures are not D1 proof.

Inspected added cases/cleanup before executing: same exact-target owned fixture;
one temporary SQLAlchemy listener injects a synthetic OperationalError on owned
artifact INSERT, removed in finally; caller rollback leaves RUNNING with no
artifact. PASS / exit 0: targeted integration **37 passed in 24.98s**; Ruff lint/
format **84 files**, mypy **84 source files**. Import sorting corrected during
authoring. No unresolved required check/architecture finding. M2-005 IN_PROGRESS →
DONE; M2-006 TODO → IN_PROGRESS. Public services remain at existing
dataset.service module; no package facade or cross-module dependency required.

Identified working contents (master/full 1dda491; no commit):

| Path | SHA-256 |
| --- | --- |
| src/ai_lifecycle/dataset/repository.py | e38f980edc352cb78026d879360775fb48b8060209ab25b033bd2899f5e49de0 |
| src/ai_lifecycle/dataset/service.py | 0290d66746e98e6b4f5f32d0b3590b6cc4a4408948f976bd206a663138469975 |
| tests/integration/test_preprocessing_service.py | 3ceb206559c1883442ba7427cebc1f594361ca4c4afa443b637dc09ef4a94a5b |

### M2-006 executed evidence — 2026-10-10

M2-006 completed with real PostgreSQL FK/UNIQUE SQLSTATE checks, forced concurrent
creation race (both absence reads synchronized), competing admission/completion/
completion-versus-failure Sessions, stale finalization, first-evidence preservation,
owned parent-evidence preservation, caller rollback and no partial artifact/state.
Existing command guards required no production correction. Thread workers own
Sessions, use bounded barriers/future waits and 15-second driver socket timeouts.
Test inspection confirmed only UUID-owned mutations/deletes and rollback; fixture
finally blocks identify owned operation/artifact IDs before FK-safe cleanup.

| Executed command/check | Outcome |
| --- | --- |
| Existing Python -B -m pytest tests/integration/test_preprocessing_service.py -q --tb=short, initial M2-006 run | FAIL / exit 1: 4 failed, 45 passed in 37.60s. PostgreSQL correctly rejected FK operations with SQLSTATE 23503, but pg8000 wrapped them as ProgrammingError rather than the test's IntegrityError expectation |
| Same targeted file after test-only DBAPIError/SQLSTATE correction and added producer-FK/RESTRICT case | **PASS / exit 0: 50 passed in 34.19s**. No production exception translation; all persistence errors propagate |
| Existing Python -B -m pytest tests/unit tests/contract tests/architecture -q --tb=short --basetemp .pytest_cache/m2-final-offline-20261010 | **PASS / exit 0: 290 passed in 5.80s** |
| Existing Python -B -m ruff check src migrations tests; ruff format --check src migrations tests | **PASS / exit 0**, All checks passed; 84 files formatted; final test authoring formatting/import sorting applied only to new/authorized paths |
| Existing Python -B -m mypy src migrations tests | **PASS / exit 0**, no issues in 84 source files, rerun after final test correction |
| Final read-only test identity/revision/counts, Alembic current/check | **PASS / exit 0**; exact test target/internal address/port, b62f4e9a730c (head), no new upgrade operations, all eight application tables zero rows after owned fixture cleanup |
| Windows PowerShell standard runner with process-local test URL/APP_ENV, no full-suite DB switch | Initial child was execution-policy blocked; shell returned 0 despite non-execution, **not PASS**. Repository-documented child-only RemoteSigned retry with UV_OFFLINE=1 and owned UV_CACHE_DIR ran successfully; no persistent policy/dependency/config change |
| Same executed runner retry | **Overall FAIL / exit 2 by intentional full-suite permission gate**: Ruff lint/format PASS (root format 91 files), mypy PASS (84), file head b62f4e9a730c PASS, both Git whitespace checks PASS. Current/agreement/full pytest/live metadata inside runner SKIPPED; no DB connection from runner. Dedicated current/parity and authorized targeted tests passed separately above |

The grant covers selected M2-003–M2-006 tests, not every existing database fixture;
the runner's full-suite switch was deliberately omitted. Its gate does not waive
M2-007/M2-008 verification. No unresolved failure remains within M2-006 criteria.
Scoped architecture review PASS: Dataset ownership/public typed boundaries, fresh
row locks, consistent paired reads, immutable exact provenance, flush-only caller
transactions, atomic completion, explicit trusted-caller auth/phase/D1 preconditions,
no plugin/file call or foreign persistence dependency. No new BLOCKER/MAJOR finding
in M2-003–M2-006 scope; this is agent review, not human M2 acceptance.

M2-006 IN_PROGRESS → DONE. M2-007 TODO → BLOCKED without execution: exact disposable
target/creation/cleanup and preservation/downgrade/re-upgrade scopes need separate
human approval. Existing forward empty-target upgrade/live parity is preparation
evidence only; no e72 sentinel roundtrip or M2-007 qualification claimed. M2-008,
Q2 and M3–M5 remain unstarted. M2/4.2B not fully VERIFIED or APPROVED.

Identified working contents (master/full 1dda491; no commit):

| Path | SHA-256 |
| --- | --- |
| src/ai_lifecycle/dataset/repository.py | e38f980edc352cb78026d879360775fb48b8060209ab25b033bd2899f5e49de0 |
| src/ai_lifecycle/dataset/service.py | 0290d66746e98e6b4f5f32d0b3590b6cc4a4408948f976bd206a663138469975 |
| tests/integration/test_preprocessing_service.py | e7493bcb4ea3f5edcbcecd8c18ada261413f5e684400211a7d19cea8ccedea70 |

#### Final repository handoff QA — 2026-10-10

PASS / exit 0, existing Python -B stdlib-only scope/document/Git harness. Exactly
seven existing authorized files changed (five execution documents plus Dataset
repository/service) and one new owned integration test; all 117 other baseline
files, including .env/Compose, AGENTS.md/.agent/PLANS.md, M1 and M2-002 contents,
unchanged. Eight M1 fingerprints and Q1/Q2/accepted-directions block hashes match;
old Dataset repository/service methods AST-identical. Latest M2-006 implementation/
test hashes above match final files. UTF-8/no BOM, fences/newlines/whitespace,
72 local links, 22 unique tasks (10 DONE / 3 BLOCKED / 9 TODO), ten required task
fields and acyclic dependency graph PASS. Master/full HEAD/index bytes unchanged;
index empty; 21 existing/new dirty paths preserved. Both Git diff whitespace checks
PASS. Three specifically owned workspace pytest/uv directories removed after
absolute containment checks; no unrelated cleanup. No staging/commit/push/branch,
permanent environment/security/dependency or excluded milestone operation.

## PostgreSQL preflight STOP — 2026-10-10

This is the latest execution record; prior no-DB-authority wording below is
historical. Direct maintainer attachment
`9d6302b9-b398-460b-a9b1-45e996235f8c/Pasted text.txt` conditionally authorizes
maintenance-only catalog reads, one new ai_lifecycle_m2_test database, reviewed
forward migrations to b62f4e9a730c and selected M2-003–M2-006 integration tests.
The [canonical authorization ledger](checkpoint-4.2b-tasks.md#dedicated-postgresql-grant--received-2026-10-10)
records exact operations and exclusions. It does not grant access to ai_lifecycle,
reuse of an existing test DB, M2-007, destructive operations or later milestones.

**Outcome: BLOCKED at preflight, before database creation or implementation.**
The one-off inspection incorrectly compared PostgreSQL's inet text
`172.19.0.2/32` against Docker's plain `172.19.0.2`. Those spellings represent the
same address, but the literal assertion failed. This is an inspection-script
defect, not evidence of a different PostgreSQL server. The maintainer explicitly
requires STOP on preflight/required-check failure; no corrective retry or database
write was performed. Human review/resume is the next gate. A future corrected
read-only preflight should compare `host(inet_server_addr())` or parsed IP values
with Docker's freshly observed address and recheck target absence before creation.

Startup reconfirmed master at 1dda49138d46a8722284f09bf9f3560de55fee68, empty index,
18 pre-existing changed/untracked paths. The existing 124-file baseline includes
.env. Read repository policy, execution documents, relevant skills, configuration,
Compose, migrations/env.py, all seven revision files and integration db_session
fixture. Existing integration fixtures use application settings and rollback;
that alone would not establish safe ownership for future committed/concurrency tests.
The migration chain remains additive but was not applied or qualified in this run.

| Executed check | Actual result |
| --- | --- |
| Git status, both diff stats, recent log and branch | PASS; unchanged startup branch/HEAD, index empty; existing edits preserved |
| Read-only Docker ps, selected inspect fields and resolved Compose projection | PASS / exit 0; ai-lifecycle-framework-db-1, project ai-lifecycle-framework, service db, postgres:17-alpine, running/healthy, host 55432 → internal 5432 on IPv4/IPv6; network IP 172.19.0.2, POSTGRES_DB ai_lifecycle; no secret values emitted by these inspection commands |
| Configuration-only Settings/make_url identity projection | PASS; postgresql+pg8000, localhost:55432, configured development database ai_lifecycle, no URL query overrides; never used as a connection target |
| Existing Python -B one-off SQLAlchemy/pg8000 catalog probe, explicit postgres maintenance target | Read-only transaction confirmed: current_database postgres, server_address 172.19.0.2/32, server_port 5432, transaction_read_only on, server_version_num 170011; target_exists false; existing role has database-creation privilege. No role identity or credentials printed |
| Probe connected-address assertion | **FAIL**; literal CIDR/plain-IP comparison. Script requested exit 2; PowerShell tool command reported exit 1. STOP before creation; no elevated-privilege retry |
| Creation / empty-target check / forward migration / current / live parity | SKIPPED after failed preflight; no new DB created, test revision NOT VERIFIED. No connection to ai_lifecycle |
| M2-003–M2-006 implementation and tests / Ruff / mypy / standard runner | SKIPPED; implementation never started. Prior offline PASS evidence below remains historical |

Only five living execution documents were updated for the required stop handoff;
source/tests/migrations, .env/Compose, AGENTS.md/.agent/PLANS.md and accepted
M1/D1–D4/A–B/Q1/Q2 records are protected. No task completed after M2-002. M2 and
4.2B remain incomplete; no new VERIFIED/APPROVED status or Git authorization.
Documentation/Git QA **PASS / exit 0**, existing Python -B stdlib-only harness:
exactly five execution documents changed, all 119 other baseline files (including
.env, source/tests/revisions, Compose and repository policy) hash-identical; no
new paths. All eight accepted M1 fingerprints and Q1/Q2/accepted-directions blocks
match. All 22 tasks retain 6 DONE / 3 BLOCKED / 13 TODO with acyclic dependencies;
68 local file/section links resolve. UTF-8/no BOM, final newlines, Markdown fences,
whitespace and cached/uncached Git checks PASS. Branch/full HEAD/index bytes and
18-path Git status match startup; index empty. This validates the stop handoff,
not database preparation, application behavior or milestone acceptance.

## Current bounded M2 execution — 2026-10-10

This earlier offline section is superseded by the preflight STOP record above;
it supersedes previous PENDING-authority and next-action prose below;
prior dated records remain historical. The maintainer's attachment
`dbf6397d-f0fb-4f47-b5b5-e513fb46f338/Pasted text.txt` supplies Decisions A–C.
A explicitly accepts the 2026-10-10 workflow setup/integration; B formally accepts
M1 Pure Contracts after R1/R2 for its reviewed contents; C grants sequential
M2-001–M2-008 implementation only within the accepted architecture and offline
scope. Canonical task state and the faithful approval excerpts are in the
[taskboard ledger](checkpoint-4.2b-tasks.md#maintainer-decisions-ac--received-2026-10-10).

Before recording B: **PASS / exit 0**, all eight M1 source/test SHA-256 values
match the taskboard's setup inventory exactly. No M1 source/test content changed.
The previous 259/312 results are historical; B is actual human acceptance,
not inferred from another technical PASS.

Startup: `master`, HEAD `1dda49138d46a8722284f09bf9f3560de55fee68`, empty index;
13 existing changed paths (the ten M1/handoff paths plus three setup documents).
All 120 tracked/untracked nonignored files and index bytes were hashed before
editing. Prior edits, old revisions, D1–D4/A–B/Q1, Q2 records and accepted M1 code
must be preserved. Scope permits only M2 task files and living execution docs.

Decision A identifies these five setup contents at startup (SHA-256):

| Path | Accepted setup identity |
| --- | --- |
| `docs/plans/project-roadmap.md` | `de8c9be85db66699fb4900d8065470bc1c4e7b9aa84ea464ac4f558ad3970b50` |
| `docs/plans/checkpoint-4.2b-tasks.md` | `675483e1d0fd7416eb9f648e10a8a2c5fd1588817ff0848bff6d10ea5341d614` |
| `docs/plans/execution-workflow.md` | `71ba943681194dc0cce960ea5ab4b924635f849a8b6641050738656ce0573575` |
| `docs/current.md` | `bc09ea47691c542154b47cc5949c662da7859bb0c6cd84a334726b2e427cfef5` |
| `docs/plans/checkpoint-4.2b.md` | `4bfe912bcac10f331d1145458d7fbb798627b8e97313a736084658996ffca5a4` |

M1 acceptance and M2 boundaries are recorded; offline schema/projection work is
complete. Current task M2-003 is BLOCKED (not started). It requires a
separately authorized dedicated PostgreSQL target at the new revision before
integration proof; **stop there if permission is absent**, without skipping to
later tasks. No DB connection, current/check/test/upgrade/provisioning, fixture
mutation, downgrade/reset/stamp/drop is authorized. Live revision is UNKNOWN.
No M3–M5, Q2 probes/research, platform choice, store/filesystem publication,
coordinator/verifier/plugin invocation, dependency/security or Git write authority
is added. The migration safety skill's live-current step is SKIPPED by the direct
human restriction; file-only chain/DDL inspection remains permitted.


### M2-002 offline evidence — 2026-10-10

Delivered only two Dataset-owned ORM entities, one additive revision, exports of
existing public DTOs and Dataset-local row projections. Existing Dataset/Version
fields/constraints are unchanged. New revision **b62f4e9a730c** follows
**e72a9c418b06**; env.py already imports dataset.models, so no registration edit is
needed. Operation.created_at is omitted: the normative entity/M1 snapshot does not
require it and this plan makes it optional. Status reuses the M1 nonnative enum
with CHECK. UUID FKs use RESTRICT; Workflow/producer uniqueness is explicit.
Nullable error_info uses SQL NULL for None. No duplicate result/provenance/path/
proof columns are added. This is an in-scope implementation detail, not a new ADR.

Projection validates the complete reserved v1 envelope, error/state/timestamps and
canonical descriptor using accepted M1 DTOs; malformed evidence raises rather
than being repaired. Requested/applied/output/descriptor JSON remain separate,
recursively immutable and detached. Helpers issue no queries and do not prove
cross-table cardinality in PostgreSQL. Locks, authorization, exact queries and
flush-only commands remain later M2 tasks; repository/service/Workflow files are
untouched. Synthetic descriptors exist only in memory and prove no bytes/hash/
durability. The trusted D1 caller precondition is unchanged.

Identified implementation contents verified by the commands below:

| Path | SHA-256 |
| --- | --- |
| `src/ai_lifecycle/dataset/models.py` | `db56326fb997978d29e35fe11bedc73ccd1c337415e7b2e8f27adab724a41147` |
| `src/ai_lifecycle/dataset/__init__.py` | `289a96199087b5b0c2a51b82dba32fd76754a454db8efa8b34382dd7d1928f90` |
| `src/ai_lifecycle/dataset/preprocessing_snapshots.py` | `572b3c069c6acec08819d77b24ed8076bff71f9b9183526b57358debf88f5bbb` |
| `migrations/versions/b62f4e9a730c_create_preprocessing_tables.py` | `7aaeeed01453863c7c46d1d81941eaa40ccdf767db546a496e067f1b17ca1c96` |
| `tests/unit/test_preprocessing_schema.py` | `b8c2078b6f789784be7a0bef120f65a22c9daf53b60073f990ffc55a7d906543` |

Commands use existing .venv only. Source inspection found no PostgreSQL fixture/
connection calls in the selected unit/contract/architecture roots; integration's
db_session fixture is outside collection. New tests also reject Engine connect/
raw_connection. Alembic Operations run in an as_sql PostgreSQL context with
StringIO output; env.py is not run. Generating upgrade/downgrade SQL in memory is
not executing either against a database.

| Executed command/check | Actual outcome and limitation |
| --- | --- |
| M1 fingerprint comparison against eight taskboard records | PASS / exit 0 before applying Decision B; exact matches |
| Existing Python -B -m pytest tests/unit/test_preprocessing_schema.py -q --tb=short, initial | FAIL / exit 1: 1 failed, 30 passed. Initial DDL test treated constraint order as significant; printed SQL confirmed identical declarations. Corrected comparison to ignore declaration ordering |
| Initial Ruff lint / format | FAIL / exit 1: four long lines and one new file formatting; corrected new test only |
| Initial mypy src migrations tests | FAIL / exit 1: 8 new mapper/test typing errors. Explicit M1 error_info validation and typed Table/column narrowing resolved them; no DTO validation bypass |
| Existing Python -B -m pytest tests/unit tests/contract tests/architecture -q --tb=short, first regression | FAIL / exit 1: 286 passed, 4 setup errors in existing plugin integrity tmp_path fixtures because sandbox temp directory creation was denied. All 31 new cases passed |
| Same pytest with --basetemp .pytest_cache/m2-offline-89e17fa8d8e84349bb726f5e9d49f681 | PASS / exit 0: **290 passed in 3.53s**, including **31 new** cases. DB-independent partial evidence, not full M2 |
| Existing Python -B -m ruff check src migrations tests | PASS / exit 0, All checks passed |
| Existing Python -B -m ruff format --check src migrations tests | PASS / exit 0, 83 files already formatted |
| Existing Python -B -m mypy src migrations tests | PASS / exit 0, no issues in 83 source files |
| & .\scripts\verify.ps1, default cache/no target | FAIL; runner reports 2, host command exits 1. uv cache persistence denied for four uv-backed checks; DB safety rejected, live DB steps SKIPPED; Git whitespace PASS. No install/connection |
| Runner retry: process-local UV_CACHE_DIR=.ruff_cache/m2-uv-70724cb03d9d43769e41e4d4b7efe184, UV_OFFLINE=1, no target, explicit exit propagation | **Overall FAIL / exit 2 at permission gate**. Ruff lint/format PASS (root format scope: 90 files); mypy PASS (83); Alembic heads PASS b62f4e9a730c. DB safety FAIL 2: explicit target permission required. Current, migration agreement, full pytest and live metadata comparison SKIPPED; both Git whitespace checks PASS. No connection attempted |
| Actual revision SQL vs ORM PostgreSQL DDL, FK resolution and file chain | PASS within 31 new cases: tables, columns/types/nullability/defaults, CHECK/FK/UNIQUE declarations match; one file head. Generated downgrade drops only artifacts then operations. **Not live parity/preservation/roundtrip evidence** |
| Cleanup of two specifically owned pytest/uv directories | PASS / exit 0; absolute paths checked under workspace cache roots before LiteralPath recursive removal; unrelated trees untouched |

Scoped architecture-review and checkpoint-verification: PASS for offline M2-002;
no BLOCKER/MAJOR finding in that scope. No reverse Workflow import, foreign
persistence access, domain branching, endpoint, plugin/file invocation, new
infrastructure, proof token or changed transaction ownership. Mandatory DB/guard/
cardinality/concurrency proof is still pending. Full M2 is **not VERIFIED or
APPROVED**. Final document/scope QA **PASS / exit 0**: exactly 10 allowed changed paths
(five execution docs, two existing Dataset files, three new implementation/test/
revision files); all 113 other existing tracked/untracked nonignored files unchanged.
All eight M1 hashes, Q1/Q2 and accepted-directions table hashes match. Existing
Dataset/Version class ASTs unchanged. 22 unique tasks (6 DONE, 3 BLOCKED, 13 TODO),
acyclic dependencies and 67 local file/section links resolve; UTF-8/no BOM,
newlines/fences/whitespace and both Git diff checks PASS. Master/exact HEAD/index
bytes unchanged, index empty; owned temporary directories removed. No DB operations
executed. Stop at M2-003; no task after it started.

### Minimum database authorization to resume M2-003

**Proposal only; NOT GRANTED / NOT EXECUTED.** Maintainer supplies the exact
`host:port/database`, explicitly identifies a dedicated non-production development/
test target, and confirms settings match it (loopback, postgresql+pg8000, explicit
APP_ENV development/test, no URL query overrides). No credentials are recorded.
No historical target permission carries forward. Prefer an isolated disposable
test DB; disposability is mandatory for later M2-007 destructive roundtrips,
not permission to provision/destroy one now.

Minimum gate-opening scope:

1. Target already prepared by the maintainer at **b62f4e9a730c**; predecessor is
   **e72a9c418b06**. Authorize connection plus Alembic current/check, and selected
   M2-003 query/snapshot/corruption/refresh tests in the future
   tests/integration/test_preprocessing_service.py. That file is not authored yet;
   inspect its exact selected cases before execution. No general full-suite or
   all-database authorization is implied.
2. Permit isolated UUID-owned Dataset/Version, PluginRegistration/QualityGatePolicy,
   Workflow/ValidationResult and operation/artifact fixture inserts as needed;
   synthetic descriptors provide DB evidence only. Permit fixture commits/rollbacks,
   multiple Sessions for refresh/visibility tests, and updates to test-owned rows
   for corruption/stale-evidence tests. Preserve all pre-existing records.
3. Permit rollback and exact fixture cleanup only, in FK-safe order: artifacts,
   operations, validation results, Workflows, policy/plugin, versions/datasets.
   No blanket DELETE, database/schema creation/drop, reset, stamp, downgrade,
   security/config/dependency or platform operation is included.

Proposed commands after actual target permission: existing Python -B -m alembic
current; existing Python -B -m alembic check; existing Python -B -m pytest
 tests/integration/test_preprocessing_service.py -q --tb=short -k
 'query or snapshot or refresh'. The selector is a future case-naming specification,
not a command executed here; inspect authored cases/counts before running it.

If the target is at e72a9c418b06, this minimum is insufficient: maintainer can
forward-prepare it, or separately grant **that exact target** an
`alembic upgrade b62f4e9a730c` after permitted current/target preflight. It adds only
two tables/constraints, creates no lifecycle rows, and never runs against unknown
or mismatched revisions. No upgrade is needed/requested for an already prepared
target. Later M2-007 needs separate exact disposable creation/cleanup, prior-record
preservation and downgrade/re-upgrade scopes; not included in this minimum.

On actual resource/permission evidence, resolve M2-003 BLOCKED → TODO, recheck
Decision C/content baseline, mark IN_PROGRESS and implement exact query/locked
refresh APIs with authorized integration proof. Never skip to M2-004. Stop again
at missing required scope or the authorized milestone's human acceptance boundary.

## Repository execution management links — historical setup, 2026-10-10

Latest authorized work is documentation-only workflow setup after an interrupted
inspection; no M2–M5 implementation or DB/Git operations are authorized. Setup
human review remains PENDING. The earlier dated plan content below is preserved.

- [Project roadmap](project-roadmap.md) derives whole-system coverage from the
  authoritative implementation plan; future checkpoint IDs remain TBD.
- [4.2B taskboard](checkpoint-4.2b-tasks.md) is the canonical atomic task-state and
  scoped authorization ledger under this ExecPlan, which continues to own design,
  milestone acceptance and detailed evidence. Current gate M1-004; no implementation
  task is eligible under present authority.
- [Execution workflow](execution-workflow.md) defines task transitions, sequential
  execution within a granted milestone, evidence requirements and cross-session
  resume. [Current handoff](../current.md) is a concise derived pointer.

Task statuses do not replace .agent/PLANS.md milestone vocabulary. Existing D1–D4,
A–B/Q1, Q2 verdict/evidence, original verification and prior review records are
unchanged. M1 formal acceptance is pending independently of Q2; M2 requires a
separate scope instruction. M3 remains BLOCKED by Q2, M4 requires M2/M3 capabilities,
and M5 requires the pipeline. Deployment OS/filesystem remain UNDECIDED.

Setup verification/evidence and remaining human gate are recorded in
[execution-workflow.md](execution-workflow.md#setup-evidence-and-review-gate).
No AGENTS.md/.agent/PLANS.md change or competing architecture authority is created.

<!-- PRE-SETUP-EXECPLAN -->

Living ExecPlan under [.agent/PLANS.md](../../.agent/PLANS.md), initially prepared
2026-10-08. Latest documentation-only dependency refinement recorded **2026-10-10**
(session date, Asia/Bangkok); prior evidence retains its original dates.

Checkpoint execution: **IN_PROGRESS**, limited to pure M1 contracts. M1 contract
implementation: **IMPLEMENTED**, current DB-independent tests/Ruff/mypy: **PASS**
after R2 remediation (prior Application Control block is historical). External M1
technical review: **PASS**; formal human M1 acceptance: **PENDING independently of Q2**.
M2/M4/M5: **PENDING / not authorized**. M3: **BLOCKED by Q2 / not authorized**.
Q2 Windows/NTFS verdict C remains BLOCKED; Windows publication is DEFERRED.
Deployment OS and artifact filesystem are **UNDECIDED**. Development on Windows
does not select a production target. This refinement is pending human review.
The maintainer's explicit M1-only instruction approves this ExecPlan for
implementation planning, accepts D1–D4/A–B and Q1's P0 convention, and requests an
early Q2 feasibility assessment. This approval/authorization is recorded separately
from human acceptance of M1 implementation, which is **PENDING**. The instruction
does not approve Q2 alternatives or the completed checkpoint. No staging, commit,
push, database connection, dependency installation or M2–M5 execution is authorized.

The subsequent external-review remediation instruction, recorded 2026-10-09,
authorizes only correction of the confirmed M1 configuration-consistency defect,
focused tests, these two handoff documents, and bounded Win32/ctypes research with
disposable owned files. That investigation is now complete within this scope;
Q2 is **PARTIALLY FEASIBLE / BLOCKED**, not an approved publication recipe.
Human acceptance of the remediated M1 implementation remains **PENDING**.

Historical R2 instruction, recorded 2026-10-09: only MINOR R2 helper investigation/fix,
focused regressions, database-independent verification and minimal handoff edits.
No further Q2 investigation is authorized or performed; D1–D4/A–B/Q1 are unchanged.

Historical authority, recorded 2026-10-09: bounded final Q2 architecture decision review,
official-document research and edits to this plan/current.md only, with **no new
filesystem probes**. The maintainer reports external **M1 Pure Contracts technical
review PASS after R1/R2**; this is distinct from formal human acceptance, still
PENDING. Final Q2 recommendation is **C — WINDOWS/NTFS REMAINS BLOCKED UNDER CURRENT
CONSTRAINTS**; see the decision record below. No Q2 approval or M3 unblocking occurs.

Latest authority, recorded 2026-10-10: documentation-only architecture refinement
of milestone dependencies in this plan and docs/current.md. Evaluate M1/M2
independence; preserve D1–D4/A–B/Q1, Q2 evidence and all prior implementation.
No source/test/migration/ADR edit, probe, runtime check, DB connection, dependency,
platform/configuration change or Git mutation is authorized. Technical review,
formal acceptance, architectural eligibility, execution authority and completion
are distinct. The dependency proposal below grants none of the pending approvals.

## Objective and motivation

Complete the optional source-data preprocessing portion of Phase VI after a
successfully persisted Domain Validation result. Record one Dataset-owned
`PreprocessingOperation` and, on success, exactly one official
`PreparedDataArtifact`, preserving the exact source version, plugin release and
configuration. Failed preprocessing must not expose an official artifact or
advance the lifecycle. The disabled path leaves the exact source DatasetVersion
available for future training without creating preprocessing evidence.

**Documented requirement:** [Implementation Plan](../implementation-plan.md)
section 53 defines Phase VI as Domain Validation and Optional Preprocessing.
Sections 11–13, 26 and 54 define transaction boundaries, source-only preprocessing,
and the subsequent, separate training phase. The roadmap does **not** contain a
checkpoint explicitly named 4.2B. The committed [4.2A report](../checkpoint-4.2a.md),
"Deferred work", assigns optional source preprocessing, operation/artifact evidence
and consumption of successful ValidationResult to 4.2B. This plan interprets that
handoff as the remaining Phase VI work; the subsequent M1 instruction explicitly
confirms Optional Source Preprocessing as 4.2B.
It does not infer that 4.2B includes training or the complete orchestrator.

## Baseline and initial state

Dependency-refinement startup, observed 2026-10-10: branch `master`, exact HEAD
`1dda49138d46a8722284f09bf9f3560de55fee68`, empty index and the same ten prior
changed paths listed below. Cached diff stat is empty; uncached tracked stat is
four files, 308 insertions/30 deletions (untracked plan/contracts are not in that
stat). Recent history still begins 1dda491, 2b2bbef, 801b2bb. No expected-baseline
discrepancy. All 117 tracked/untracked nonignored files and the index were hashed
before edits; only the two authorized documents may change. All eight prior
source/test paths, migration history and dependencies must remain byte-identical.

Final Q2 architecture-review startup, observed 2026-10-09: `master` at exact HEAD
`1dda49138d46a8722284f09bf9f3560de55fee68`, empty index, the same ten prior M1 paths.
Only this plan and docs/current.md may change; all eight other changed paths are
protected by startup SHA-256. No runtime check, artifact-root access or new probe
is part of this review. Historical R2 verification remains 259 tests/Ruff/mypy PASS.

R2 startup, observed 2026-10-09: same exact master/1dda491 HEAD and empty index;
the same ten pre-existing M1 paths listed below. Preserve R1 and all prior work.
Only workflow/preprocessing_contracts.py, tests/unit/test_preprocessing_contracts.py
and the two handoff documents change in R2; the other six file hashes and the entire
Q2 assessment section are compared with startup values at final QA.

Historical R1 remediation startup, observed 2026-10-09: branch `master`, HEAD
`1dda49138d46a8722284f09bf9f3560de55fee68`, empty index, ten existing changed paths:
the two handoff documents, dataset/errors.py, workflow/schemas.py,
tests/architecture/test_import_boundaries.py, common/immutable_json.py,
dataset/preprocessing_contracts.py, plugin_management/verification_contracts.py,
workflow/preprocessing_contracts.py and tests/unit/test_preprocessing_contracts.py
(source paths are under src/ai_lifecycle). All were prior authorized work. Only
workflow/preprocessing_contracts.py, tests/unit/test_preprocessing_contracts.py and
the two handoff documents receive changes in this remediation; the other six paths
are protected by startup SHA-256 comparison. The clean startup below belongs to
initial planning, not this remediation.

Observed Git on 2026-10-08:

- Branch `master`; HEAD `1dda49138d46a8722284f09bf9f3560de55fee68`,
  `feat: implement domain validation checkpoint 4.2a`.
- Previous commit `2b2bbef`, `chore: establish agent workflow foundation`;
  Workflow foundation `801b2bb`, policy foundation `28b4b7d`, plugin boundary
  `b69665c`, Dataset foundation `130e245`.
- `git status --short`, `git diff --stat` and `git diff --cached --stat` were empty.
  No staged, unstaged or untracked user work was present. The index is protected.
- `docs/current.md`, the 4.2A ExecPlan and report still described pending commit
  and staged remediation at older HEADs. Git supersedes those Git-status claims.
  The user identifies 4.2A as completed and committed; the commit is independently
  confirmed. No missing reviewer identity/date is inferred from the commit.
  Only `docs/current.md` is updated; the historical 4.2A files remain untouched.
- Historical full verification recorded in the committed 4.2A plan/handoff:
  **312 tests passed**, runner Overall PASS/exit 0, Alembic agreement at
  `e72a9c418b06`, architecture review PASS. These checks were **not rerun here**.
- File migration head independently observed by the existing virtualenv's
  Alembic: `e72a9c418b06 (head)`. Live database revision, connectivity and contents
  are **unknown in this session**; no database connection or permission is assumed.

Architecture-refinement startup on 2026-10-08 independently rechecked the same
branch/HEAD. The earlier planning deliverables are already present as unstaged
`docs/current.md` and untracked `docs/plans/checkpoint-4.2b.md`; the index is empty,
with no other changed paths. Preserve those planning contents/history while
updating only these two files. The clean startup and Alembic-head command above
belong to the earlier planning pass; neither a clean current working tree nor a
new Alembic run is claimed for this refinement.

The preceding write restriction applied to the historical planning/refinement
turns. M1 startup independently confirmed the same HEAD/master, an empty index,
and only the two existing planning documents changed. Preserve that prior work.
That historical M1 instruction additionally authorized narrowly scoped pure DTOs/enums/
errors and database-independent tests, plus disposable filesystem probes and these
two handoff documents. Runtime services, ORM, repositories, migrations, plugin
loading, artifact storage, coordinators, databases and M2–M5 remain excluded.

## Sources and architecture constraints

Design authority, with sections relevant to this checkpoint:

| Source | Requirement used |
| --- | --- |
| [Implementation Plan](../implementation-plan.md), §§5–15, 19–26, 34–40, 50, 53–54, 65–66 | SQLAlchemy/Alembic, UUID/UTC/JSONB, uniqueness, short transactions, ArtifactStore/LocalArtifactStore/SHA-256, exact resolution, one sequential executor, source-only preparation, verification and exclusions |
| [Architecture](../architecture.md), §§6, 8, 13–15, 21–24 | Dataset owns preparation records; Workflow owns orchestration/state; plugins own transformations; public boundaries; historical evidence; technical failures |
| [Module Interface Design](../module-interface-design.md), §§4, 6–8, 10, 12–21, 59, 66, 72, 84–86, 93–96, 100–102, 117 | Commands/snapshots, actor context, no reverse Workflow dependency, completion atomicity, duplicate protection, explicit evaluation provenance |
| [Domain Contract](../domain-contract.md), §§3–6, 12–15 | Structured preprocessing input/output, applied config, explicit provenance, no plugin persistence/state writes |
| [Workflow State Model](../workflow-state-model.md), §§30–36, 58–65, 67, WSM-06/09/21/25 | Persisted valid prerequisite; optional preprocessing; success stays IN_PROGRESS; failure becomes FAILED; no reopen/business retry/new Workflow state |
| [Lifecycle Data Model](../lifecycle-data-model.md), §§16–22, 28, 48, 55, LDM-03–08/37–41/48 | Operation fields/statuses, one output, artifact hash, producer-derived provenance, future effective training input |
| [Modular-monolith ADR](../decisions/ADR-001-modular-monolith.md) | Accepted module separation without distributed infrastructure |
| [ADR 0001](../adr/0001-validation-invocation-concurrency.md) | Accepted **validation-specific** process guard and crash limitations; not blanket approval of a new preprocessing protocol |
| [4.1A](../checkpoint-4.1a.md), [4.1B](../checkpoint-4.1b.md), [4.2A](../checkpoint-4.2a.md), [4.2A ExecPlan](checkpoint-4.2a.md) | Baseline evidence, existing configuration/ownership conventions and deferred work; historical status is not fresh verification |

Repository-local checkpoint-implementation, architecture-review and
database-migration-safety skills were read and used for the initial planning pass;
checkpoint-implementation and architecture-review were reread for this refinement.
Their execution instructions confer no implementation or database authority.
Load checkpoint-verification when future code is ready for testing/delivery.

The 2026-10-10 dependency refinement uses architecture-review and the read-only
planning aspects of database-migration-safety. The explicit documentation-only
instruction excludes its database/Alembic execution steps; no live target is read.

## Scope and exclusions

Future implementation scope follows human-accepted D1–D4/A–B below; concrete
protocol names and remaining interface questions still require final plan review:

- Dataset-owned operation/artifact ORM, repositories, guarded flush-only command
  services, immutable snapshots and exact queries.
- A bounded Workflow preprocessing coordinator consuming existing validation
  evidence, invoking only PREPROCESSING when enabled, and returning committed
  success, disabled-path or technical-failure outcomes.
- Additive PREPROCESSING failure codes/stage support without changing existing
  PRE_EXECUTION/VALIDATION serialized payloads or the Workflow state graph.
- Exact config/source/plugin provenance; output validation; atomic evidence and
  failure persistence; concurrency/duplicate and rollback behavior.
- Minimal real-byte LocalArtifactStore under D1 and the artifact protocol below,
  one additive migration, behavioral tests and implementation evidence/handoff.
- Additive Plugin Management verification of detached registration snapshots
  without a Session, required by refinement A; existing resolve_exact callers
  and completed 4.2A semantics remain compatible.

Out of scope: TrainingRun/ModelVersion or TrainingInput execution adapter;
EvaluationRun/results/gate execution/review; full WorkflowOrchestrator; API/CLI
endpoints; current-stage UI; AuditEvent store/provenance aggregate queries;
independent evaluation-data preprocessing; dataset repair during validation;
multiple operations/outputs per Workflow; in-Workflow business retries or terminal
reopen; cancellation/automatic crash recovery; queues/workers/leases/advisory locks,
new execution-claim entity, new Workflow state, distributed exactly-once claims;
real CV/ML processing, cloud artifact infrastructure, dependency installation;
rewriting completed checkpoint behavior or modifying existing migration history.

## Inspected implementation, reuse and gaps

| Actual baseline component | Reuse / missing work |
| --- | --- |
| `workflow/schemas.py`: LifecycleConfig | `preprocessing_config=None` disables; an object, **including `{}`**, enables. Use `preprocessing_enabled`, never config truthiness. Stage config is pinned JSON, not plugin-specific Core rules. |
| `workflow/service.py`: WorkflowQueryService | `require_workflow` and `find_validation_result_by_workflow` expose durable prerequisite evidence. Missing/false evidence must block preprocessing without invoking validation again. |
| `workflow/validation.py`: DomainValidationCoordinator | Reference independent Session factory, preflight/output/completion boundaries, sanitization and context rechecks. Do not import its private helpers/guard into Dataset or refactor 4.2A just to share logic. |
| `workflow/repository.py` / `state.py` | Workflow-owned refresh + row lock and structural `require_transition`; state graph already permits IN_PROGRESS → FAILED. No new Workflow enum/migration needed. |
| `dataset/models.py`, `repository.py`, `schemas.py`, `service.py` | Existing Dataset/Version exact query and flush-only commands. No preparation entities/services exist. Current Dataset DTOs are only shallow-frozen; detach new plugin inputs and make **new** preparation snapshots recursively immutable without a broad retrofit. |
| `domain_contract/schemas.py`, `capabilities.py` | PreprocessingInput, PreprocessingOutput, ArtifactDescriptor and PreprocessingCapability already exist and are exported. Contract instances can contain mutable nested maps and unvalidated model copies; the adapter must strictly revalidate/detach at the boundary. No new capability is needed. |
| `plugin_management/resolver.py`, `registration_validation.py`, service.py | Existing resolve_exact reads a registration through Session, then calls validation/hash/loading before that transaction ends. It cannot be called inside the new locked admission path or simply wrapped in a supposedly transaction-free phase. Add a public Session-free snapshot verification function within Plugin Management; reuse existing validator and handle builder internally. Admission uses only fresh lightweight registration queries. Preserve existing resolve_exact behavior/callers. |
| `plugin_management/artifact_integrity.py` | Hashes executable plugin packages using a special framing format. **Not** a prepared-data ArtifactStore or interchangeable plain file SHA-256. |
| `infrastructure/database.py`, config.py | Session factory/SQLAlchemy metadata, existing `artifact_root` setting and PostgreSQL configuration. No new runtime/dependency needed. No ArtifactStore exists despite roadmap §§14–15/50. |
| `ai_lifecycle_plugins/fake_demo/__init__.py` | PREPROCESSING is declared/implemented; returns `fake://prepared-data` with synthetic SHA-256. Useful for contract/descriptor tests, not proof of real bytes/integrity. Preserve the existing release and its validation behavior. |
| Existing tests | Validation invocation/exception/rollback/race coverage, optional capability checks at Workflow start, plugin contract suite and AST boundary tests can guide new tests. They do not verify preprocessing persistence or real artifacts. |
| `migrations/env.py` | Already imports Dataset models; defining new classes in that module needs no additional model-registration import. Audit/model/review execution modules remain placeholders. |

Dependencies are the Dataset/plugin/policy foundations, committed Workflow
context/state, and committed 4.2A evidence/query services. A new full runner is
not a dependency. Existing fixture cleanup deletes validation before Workflow;
new preprocessing fixtures must delete their own artifact/operation rows before
upstream rows in their explicitly authorized disposable test scope.

## Proposed modules, public interfaces and data flow

Concrete contracts below are the **M1 implementation proposal for human review**.
DTOs exist; service/query/verifier signatures are documentation for later authorized
milestones, not callable stubs or implemented runtime APIs. The shared finite-JSON
type in `common/immutable_json.py` supports the new Dataset and Plugin Management
contracts without refactoring the completed 4.2A JSON helpers.
Use snake_case matching the existing Python services; no ORM object crosses an
interface. Dataset never imports Workflow services/models/repositories to perform
orchestration. Cross-module foreign-key targets may be declared as table strings.

Dataset public command additions, all on the caller's Session and **flush-only**:

- `create_preprocessing_operation(CreatePreprocessingOperationCommand)` →
  `PreprocessingOperationSnapshot`: exact Workflow/source/plugin UUIDs, pinned
  preprocessing config, metadata; initial CREATED.
- `mark_preprocessing_running(MarkPreprocessingRunningCommand)` → operation snapshot, only CREATED.
- `complete_preprocessing(CompletePreprocessingCommand)` →
  `PreprocessingCompletion(operation, prepared_data_artifact)`, only RUNNING;
  official artifact insert and SUCCEEDED change in one transaction.
- `fail_preprocessing(FailPreprocessingCommand)` → operation snapshot, normally
  RUNNING, and also CREATED for classified preparation failures accepted in D2.
  Reject final-state changes and generic unguarded mutation.

Dataset public query additions: `get/require_preprocessing_operation(id)`,
`find_preprocessing_operation_by_workflow(workflow_id)`,
`get/require_prepared_data_artifact(id)` and
`find_prepared_data_artifact_by_operation(operation_id)`. Return exact immutable
snapshots, including failed history; no default latest/global success selection.

Proposed `SourcePreprocessingCoordinator(session_factory, capability_verifier, artifact_store)`
in `workflow/preprocessing.py` exposes
`execute_preprocessing_if_required(workflow_id, actor)` →
`PreprocessingExecutionOutcome(workflow, preprocessing_required, operation?, artifact?)`.
Use typed distinctions: disabled success has `preprocessing_required=false` and
no operation/artifact; enabled success has SUCCEEDED and exactly one artifact;
enabled technical failure has FAILED Workflow, no artifact and operation where
creation committed. It executes neither validation nor training automatically.

Authorization is checked at this externally callable boundary: ML_ENGINEER role
before lookup/locks; initiating actor owns the Workflow; no implicit ADMIN override.
Under accepted D3 and conceptual Dataset §13, lower-level preparation commands
are trusted orchestration interfaces rather than independently exposed
HTTP/use-case entry points. Workflow checks its ownership/state/evidence/context
before using them; Dataset enforces its own state/cardinality/output invariants.
They are typed and flush-only; the coordinator/caller owns commit/rollback.
Do not invent an ORM-based reverse authorization query or ADMIN bypass.

**Plugin Management refinement A:** propose public
`verify_capability_snapshot(command: PluginCapabilityVerificationInput) -> ResolvedCapability` in its resolver
module, exported through its public API. It accepts a revalidated, detached exact
snapshot, has no Session/repository/DB call, and internally reuses the existing
PluginRegistrationValidator and capability handle builder for expensive hash,
load, metadata/interface checks. Workflow never imports these implementation
helpers. Compare the returned registration UUID, logical plugin ID/version,
PREPROCESSING type and typed handle to the verification basis. Snapshot nested
metadata must be detached/revalidated despite the baseline DTO being only
shallow-frozen. No cached start-time handle or latest lookup substitutes for this
phase. M1 implements only the input DTO and its completed pure
`from_registration(snapshot, ResolvePluginCapabilityCommand)` adapter, which
requires exact requested ID/version, ACTIVE/VALID and declared capability, and
recursively freezes registration metadata. The future verifier function has no
Session constructor/parameter, performs no DB work, and returns existing
ResolvedCapability; its hash/load/handle-building implementation is deferred to
M4. Existing resolve_exact and all 4.2A callers remain unchanged.

Lightweight admission uses `PluginRegistryQueryService.require_registration`
with its existing refreshed read. It requires ACTIVE/VALID and PREPROCESSING
declared, and compares all executable release fields against the verified basis:
registration UUID, plugin ID/version, name/domain_type, capabilities, artifact
reference/hash and registration metadata. No file access/loading/hashing occurs
there. It does not import another module's repository or require a new plugin row
lock. Eligibility can change after this read/admission; that remaining window is
explicit, not hidden behind a claim of complete revocation safety.

Data flow: committed IN_PROGRESS Workflow + its committed valid result → typed
LifecycleConfig → optional branch → exact source snapshot + exact plugin release
→ detached registration verification outside transactions → locked fresh admission
→ PreprocessingInput → plugin → checked PreprocessingOutput → controlled staging,
real-byte verification/publication → Dataset completion → exact official artifact
snapshot for a later training checkpoint. Source/evaluation/policy Workflow pins never change.
Execution context contains Workflow, operation, source and plugin IDs/version;
source metadata/config are detached from persistence. `content_identity` remains
contextual identity, never fabricated as an artifact hash.

## Current dependency review — M1/M2 independent of Q2 (proposed, 2026-10-10)

**Review conclusion: architecturally valid within the existing trusted-caller
boundary.** No higher-level requirement makes filesystem implementation a
prerequisite to accepting pure contracts or implementing Dataset persistence.
This is a proposed execution dependency refinement, pending human review, not
M1 acceptance or M2 implementation authorization. Identifiers M1–M5 are retained.

**Documented authority:** Architecture §§6.2–6.3 separates Dataset lifecycle
metadata from plugin computation. Module Interface Design §§13, 17–21 and 86
defines Dataset commands and atomic artifact/operation completion; §§84–85 keeps
module ownership and short transactions. Lifecycle Data Model §§16–20 defines
IDs, config, statuses, cardinality and artifact integrity without prescribing OS
calls. Roadmap §§13–15 and 53 requires atomic DB evidence and ArtifactStore in the
finished pipeline, not a concrete filesystem dependency in Dataset persistence.
Its §50 lists a store foundation earlier in the roadmap; inspected code has none.
That existing gap remains M3 work and prevents pipeline delivery, not isolated
Dataset schema/service development. Neither accepted ADR adds a filesystem gate
to pure contracts or persistence; validation ADR 0001 remains validation-specific.

**Inspected code evidence:** dataset/preprocessing_contracts.py stores UUIDs,
immutable finite JSON, canonical logical references, hash spelling and timestamps.
PublishedPreparedDataDescriptor explicitly says it is not proof of durability;
its validators parse strings without opening files. CompletePreprocessingCommand
checks operation membership, while PreprocessingCompletion also checks Workflow
identity. workflow/preprocessing_contracts.py enforces pinned config/enablement
and provenance with no filesystem dependency. Existing Dataset services already
flush on the caller's Session. Dataset ORM/repository contain only Dataset/Version;
no preparation persistence or completion service exists. M1 tests use synthetic
descriptors (for example a repeated hexadecimal digest), proving representation
only. No existing M1 contract must change to support the refined dependencies.

**Exact M2 boundary, required by accepted D1/D3 rather than a new mechanism:**

- Reuse M1 commands/status/envelope/snapshots; implement only Dataset-owned tables,
  repository/query methods and guarded flush-only commands. No ArtifactStore,
  filesystem/native API, physical-path column, OS switch, plugin load/invocation,
  coordinator, endpoint, CLI or independently callable user use case in M2.
- Preparation commands are trusted internal module services. Their caller must
  establish Workflow owner/ML_ENGINEER authorization, committed valid validation,
  exact Workflow/source/plugin/config pins and Workflow-before-operation lock order.
  Dataset enforces its operation state, exact producer/URI Workflow membership,
  cardinality, timestamps, immutable final evidence and complete metadata.
  FKs establish referenced row existence; they do not prove pins match the Workflow.
- Before calling complete_preprocessing, the future authorized coordinator must
  have received successful publication from the approved M3 implementation under
  its supported deployment boundary: real sealed bytes, actual SHA-256, safe
  no-overwrite publication and the required D1 durability barrier. It must then
  recheck Tx3 context. A well-formed descriptor or caller-supplied hash cannot
  establish this precondition. A failed/unsupported publication must never call
  completion; only the existing classified failure path is available.
- Document that precondition on the future service API and its call sites. Dataset
  revalidates root commands and stored context, writes artifact + completion envelope
  + SUCCEEDED atomically, and flushes without commit. It neither verifies files
  within a DB transaction nor reports on-disk verification. No new proof token,
  verification flag, entity, store stub or descriptor contract change is proposed.
  Trusted Python code could misuse the internal service; D3 is a trust boundary,
  not a security capability against arbitrary in-process callers. Exposing it as a
  standalone entry point would require another architecture review and is excluded.
- M2 success-path tests may simulate that caller precondition using explicitly
  synthetic descriptors only in unit fixtures or an authorized disposable test
  scope. They verify persistence/atomicity/guards and rollback/cleanup their own
  rows, never register synthetic production artifacts or claim file existence,
  hash computation or durability. Real publication-before-completion proof belongs
  to M3/M4 integration. M2 cannot deliver an operational preprocessing pipeline.

**Dependencies that remain real:** M2 needs accepted M1 representations, existing
Workflow/DatasetVersion/PluginRegistration FK tables and PostgreSQL authorization
for persistence verification. It does not need M3 file calls. The complete public
execution path requires M2 guards plus M3's successful publication before completion;
M4 must also implement detached Plugin Management verification and resolve the
open malformed historical lifecycle-config reporting question. If implementation
cannot retain the trusted-only completion boundary, stop that affected work for
human review rather than add a bypass or silently change D3.

| Gate / milestone | Current status and proposed prerequisite |
| --- | --- |
| M1 — Pure Contracts | IMPLEMENTED; R1/R2 remediated; external technical review PASS and recorded verification PASS; formal human acceptance PENDING, independent of Q2 |
| M2 — Dataset Persistence | PENDING, not started/authorized; architecturally eligible for separate scoped authorization after human M1 acceptance and review of this boundary; DB targets/operations need separate explicit permission |
| Q2 — Artifact Publication Platform Decision | BLOCKED for Windows/NTFS under verdict C; Windows publication DEFERRED; deployment OS/filesystem UNDECIDED; approved complete supported-platform design or other human-approved resolution required before M3 |
| M3 — ArtifactStore | BLOCKED by Q2, unimplemented/unauthorized; no platform or API chosen |
| M4 — Workflow Coordination | PENDING, unimplemented/unauthorized; requires necessary completed/verified M2 persistence and approved M3 publication capabilities, plus resolution of its open reporting boundary |
| M5 — Verification and Handoff | PENDING, unauthorized; requires implemented pipeline, authorized DB/migration checks, architecture review and separate human acceptance |

Proposed order: human M1 acceptance and review of this refinement → separately
authorized M2; in parallel only if separately authorized, Q2 platform/design
decision → approved M3. Necessary M2 + M3 capabilities → separately authorized M4
→ M5 and checkpoint acceptance. No Q2 resolution is required for M1 acceptance or
M2 eligibility. No milestone implementation, DB operation or parallel agent work
is authorized by this dependency diagram.

## Minimal artifact integrity protocol (accepted D1 and refinement B)

**Contract inspection:** existing PreprocessingInput contains source_data_ref,
preprocessing_config and execution_context; PreprocessingOutput contains an
ArtifactDescriptor in prepared_data_ref, summary, applied_config and output_metadata.
ArtifactDescriptor is a reference/hash/metadata object; its hash is optional and
it contains no byte stream. Keep these public meanings and field shapes unchanged:
the plugin produces data and returns its descriptor; Core publishes that data and
registers the official entity. Do not add a bytes field, make plugins import a Core
store, or pretend a descriptor alone is materialized content.

The following protocol uses the **human-accepted Q1 P0 convention** from the
M1-only instruction. Its filesystem execution remains deferred and blocked by Q2;
Q1 acceptance does not establish publication durability.

1. Outside transactions, Core allocates a fresh, operation-specific directory
   beneath existing ARTIFACT_ROOT:
   `staging/<workflow_uuid>/<operation_uuid>/<candidate_uuid>/`. UUID segments are
   generated/validated by Core, never taken as arbitrary path strings from plugin
   metadata/config. Allocate exclusively; never reuse another attempt's directory.
   One regular output file, `output.bin`, is the single P0 primary artifact. A
   dataset bundle may be represented by one self-contained file; directory trees
   or manifests with unverified external payloads are not integrity-verified bundles.
2. Proposed `PreprocessingInput.execution_context["output_target"]` contains
   `artifact_ref = local://staging/<workflow_uuid>/<operation_uuid>/<candidate_uuid>/output.bin`
   and its Core-selected absolute `local_path`. The path is an execution-only
   location, not a canonical persisted artifact reference or authority to write
   Core tables. The plugin writes this file (it may use a sibling .part first),
   completes/closes all writes before returning, and returns its exact assigned
   staging ref through prepared_data_ref. The synchronous contract requires no
   continuing/background writes after return. Staging allocation failure before
   admission is a classified preparation failure under D2.
3. Core accepts only the assigned staging ref for this operation in the returned
   descriptor. Reject arbitrary absolute paths, file://, fake://, remote schemes,
   another operation's staging ref, already-published refs, query/fragment aliases,
   traversal/encoded separators and directories. Check root confinement and every
   managed path component; reject symlinks and Windows reparse/junction escapes,
   nonregular files, missing files and output still represented only by a partial
   file. A .part sibling is never selected or published as the candidate.
4. Outside any DB transaction, LocalArtifactStore opens the checked candidate
   using safe/no-follow handling where supported, checks file identity before and
   after copying, and seals the bytes into a separate **Core-owned** temporary
   file on the same managed filesystem. Hash the sealed copy's actual bytes with
   ordinary SHA-256, never executable-plugin framing. If plugin hash is present,
   require `sha256:<64 hexadecimal digits>` and compare its digest to those bytes;
   reject mismatch. If absent, compute it; the existing optional contract remains
   optional but the official record always has the computed hash. Reject unstable
   candidates/partial copy/I/O failure; do not fabricate integrity evidence.
5. Allocate a fresh Core-owned publication directory, then atomically publish the
   complete sealed file without replacing any existing output. Proposed canonical
   ref: `local://prepared/<workflow_uuid>/<operation_uuid>/<publication_uuid>/artifact.bin`.
   Flush/fsync complete bytes before publication; verify the canonical file/ref
   and hash after publication and complete the supported local-filesystem durability
   barrier **before** reporting publication success. Never write directly to a
   final filename incrementally, overwrite an official file, or pass off a rename
   alone as a proven durability barrier. The exact safe no-overwrite primitive
   and platform durability recipe are Q2, now assessed as BLOCKED in M1;
   no dependent M3 implementation may start until the blocker is resolved; unsupported safety/durability must fail closed and remain a reported
   blocker, not degrade to descriptor-only success.
6. Core constructs a published ArtifactDescriptor using the canonical ref,
   computed `sha256:<lowercase digest>` and detached **original descriptor metadata**.
   Pass it plus independently preserved summary/applied_config/output_metadata
   to Dataset completion in the final short DB transaction. Persist canonical ref,
   real hash, producer UUID, UTC created_at and descriptor metadata. Never persist
   the execution-only absolute path as the official ref. Normalization from the
   plugin's staged candidate to Core's published artifact is explicit; the output
   descriptor still refers to produced data, not to a Core lifecycle entity.
7. Only a successfully committed PreparedDataArtifact makes the published file
   official evidence. Publication followed by rollback/stale completion can leave
   durable but unreferenced bytes; ambiguous DB commit means official status is
   unknown until a producer/ref query. Directory location or a successful file
   write alone never implies official evidence. Retain such candidates/publications
   without automatic deletion/retry/reconciliation; do not delete a file merely
   because commit acknowledgement failed. Garbage collection/distributed file+DB
   transactions remain out of scope.

The store's minimal public surface follows the roadmap's put/get/exists/verify;
controlled staging/publication are an internal or small typed adapter needed by
this single-file protocol. No cloud schemes, arbitrary plugin path import,
unverified manifest expansion, general format conversion or new dependency.
Existing fake-demo release remains unchanged; a separate deterministic plugin may
write the assigned real file through the existing contract and stdlib.

Safety boundary: trusted in-process P0 plugins and a locally controlled artifact
root, not hostile native code or an external actor concurrently replacing root
components. Root/parent permissions, component/handle checks and supported local
filesystem must be explicit in M3. Path.resolve plus a string-prefix check alone
is insufficient for the accepted symlink/reparse protections. Do not claim total
OS/process isolation or survival of unsupported filesystem/power-loss conditions.

## Completion evidence envelope (accepted D4)

M1 version-1 contract, for future JSONB metadata columns without
redundant identity/config/result columns:

```text
PreprocessingOperation.preprocessing_config = requested configuration (unchanged)
PreprocessingOperation.metadata = {
  ...creation_metadata,
  "completion": {
    "schema_version": 1,
    "preprocessing_summary": <strict string>,
    "applied_config": <finite JSON object>,
    "output_metadata": <finite JSON object>
  }
}
PreparedDataArtifact.metadata = <exact detached descriptor.metadata object>
```

Reserve `completion` only at operation metadata's top level. Reject its presence
in CreatePreprocessingOperationCommand rather than merge/overwrite caller data.
Domain output_metadata, applied_config and descriptor.metadata may themselves
contain a key named completion: preserve those nested keys in their distinct
namespaces. Revalidate creation/completion commands, including copied/constructed
instances. The envelope has exactly the four documented keys; reject missing,
extra or wrong-version envelope fields, nonstring summary and nonfinite/non-JSON
values. Requested config is never replaced with applied_config and equality is
not a generic Core domain rule.

Dataset completion writes this envelope only alongside the single artifact and
SUCCEEDED change. CREATED/RUNNING/FAILED have no completion envelope. Preserve
creation metadata and all output/descriptor metadata independently; fail malformed
output rather than persisting partial completion. Typed operation snapshots expose
preprocessing_summary, applied_config and output_metadata explicitly (None until
successful completion); artifact snapshots expose descriptor metadata as immutable
metadata. These projected fields derive from the envelope, not additional columns.
All nested data is detached and recursively immutable; JSON serialization returns
ordinary objects/arrays and revalidation reconstructs equal snapshots. Query
roundtrips must preserve every nested field, including overlapping key names,
and expose corruption as an invariant/schema error instead of inventing evidence.
The implemented type is PreprocessingCompletionEnvelope. CompletePreprocessingCommand
contains the exact operation UUID, PublishedPreparedDataDescriptor and `completion`
envelope. Grouping existing conceptual summary/applied/output fields in that typed
envelope prevents loss during the future persistence adapter; it changes no Domain
Contract field. Official hash/reference syntax validation is not evidence that bytes
exist, were hashed or were durably published. Those checks belong to blocked M3.

### Concrete M1 contracts and future exact queries

Implemented public contracts are in `dataset/preprocessing_contracts.py`,
`plugin_management/verification_contracts.py`, `workflow/preprocessing_contracts.py`,
and the additive PREPROCESSING branch of `workflow/schemas.py`.

| Contract | Concrete shape / invariants |
| --- | --- |
| CreatePreprocessingOperationCommand | workflow_id, source_dataset_version_id, plugin_registration_id, required JSON preprocessing_config, metadata; completion reserved only at metadata top level; None cannot create an operation |
| MarkPreprocessingRunningCommand | exact preprocessing_operation_id; only CREATED may transition to RUNNING in the later service |
| CompletePreprocessingCommand | exact preprocessing_operation_id, canonical PublishedPreparedDataDescriptor (ref/hash/immutable descriptor metadata), version-1 completion envelope; reference must identify that operation |
| FailPreprocessingCommand | exact preprocessing_operation_id, PreprocessingErrorInfo; later service allows CREATED/RUNNING → FAILED only |
| PreprocessingOperationSnapshot | exact context, requested config, status, aware start/completion timestamps, error_info, metadata and explicit summary/applied_config/output_metadata; projections must equal the stored completion envelope |
| PreparedDataArtifactSnapshot | id, exact producing operation UUID, canonical ref, computed-hash spelling, aware created_at, immutable descriptor metadata; no duplicate source/Workflow fields |
| PreprocessingCompletion | SUCCEEDED operation and one artifact with identical producing operation and URI Workflow identity |
| PreprocessingExecutionOutcome | valid pinned LifecycleConfig; strict required flag equals preprocessing_enabled; operation requested config structurally equals pinned config with scalar types and array order preserved; exact Workflow/source/plugin identity; disabled has no preparation evidence, success remains IN_PROGRESS, technical failure requires FAILED/PREPROCESSING and consistent operation diagnostics where present |
| PreprocessingErrorInfo | enum code + fixed safe message; for_code constructs diagnostics; raw exception/path/traceback payloads are rejected. Runtime exception classification is deferred |
| PluginCapabilityVerificationInput | exact executable release basis, eligible statuses, requested declared capability and recursively immutable registration metadata; from_registration detaches baseline shallow snapshot |

PreprocessingFailureCode values are INPUT_UNAVAILABLE, PLUGIN_UNAVAILABLE,
CONTEXT_INVALID, PREPARATION_FAILED, EXECUTION_FAILED, OUTPUT_INVALID, ARTIFACT_INVALID
and PUBLICATION_FAILED, each serialized with the PREPROCESSING_ prefix. No new
Workflow state or negative business outcome is added. Existing PRE_EXECUTION and
VALIDATION serialized reasons retain their keys/defaults and code-stage rules.
New preparation DTOs reject extra fields and revalidate nested instances; later
services must explicitly revalidate complete root commands at entry, including
model_copy/model_construct inputs (Pydantic construction itself is not a guard).

Future query signatures on DatasetQueryService, **not implemented in M1**:

```text
get_preprocessing_operation(operation_id: UUID) -> PreprocessingOperationSnapshot | None
require_preprocessing_operation(operation_id: UUID) -> PreprocessingOperationSnapshot
find_preprocessing_operation_by_workflow(workflow_id: UUID) -> PreprocessingOperationSnapshot | None
get_prepared_data_artifact(artifact_id: UUID) -> PreparedDataArtifactSnapshot | None
require_prepared_data_artifact(artifact_id: UUID) -> PreparedDataArtifactSnapshot
find_prepared_data_artifact_by_operation(operation_id: UUID) -> PreparedDataArtifactSnapshot | None
```

require methods raise the corresponding Dataset-owned NotFoundError; conflicts
raise PreprocessingConflictError rather than mutate final evidence. These pure
error definitions exist in dataset/errors.py. Get/find return None only for absence;
malformed stored evidence must raise validation/invariant errors, never masquerade
as absence/success. Queries select exact IDs, not latest/global successful evidence.

### External MAJOR R1 — configuration consistency remediation

**Confirmed requirement and finding:** LifecycleConfig semantics (reuse table
above; lifecycle-data-model sections 16–17 and module-interface-design section 17)
pin requested configuration to the Workflow. None disables, while an object,
including {}, enables. Before remediation, a direct reproduction accepted both
an enabled Workflow reported as disabled and a successful operation with different
requested configuration. Existing fixtures also encoded these contradictions.
The prior agent DTO review missed this MAJOR finding and is superseded for it.

**Implemented correction:** Workflow's pure outcome validator revalidates pinned
LifecycleConfig, uses preprocessing_enabled, and compares every supplied operation's
requested config with validated immutable JSON. Object key order is irrelevant;
array order and scalar types are retained (true differs from 1, and integer 1 from
float 1.0). No serialization-string or identity comparison, mutation or truthiness
substitution is used. The existing producer/provenance/state/failure checks remain;
plugin-reported applied_config remains independent. Only workflow's new M1 outcome
contract and focused unit tests changed; no Domain Contract/4.2A code changed.

**Regression evidence:** corrected fixtures and 20 added parametrized cases cover
None/empty/populated enablement and opposite flags, matching success, mismatched
success and failure, nested/scalar/array differences, object-key order, input
detachment, requested/applied separation and exact Workflow/source/plugin IDs.
The pre-fix run failed 14 cases (59 passed), then the focused compatible DTO group
passed 114 and the complete DB-independent subset passed 242.

**OBSERVATION / future M4 contract question:** WorkflowSnapshot intentionally still
preserves malformed historical lifecycle_config; this existing 4.2A behavior is
unchanged. Such a snapshot cannot now be embedded in this outcome, which requires
a valid LifecycleConfig rather than guessing preprocessing_required. Tx1 below
still specifies an eligible Workflow-only technical failure for malformed config.
Before implementing M4, explicitly review how that failure is reported through the
public boundary without fabricating a Boolean or changing historical snapshots.
No coordinator behavior or alternative result type is selected in this remediation.

### MINOR R2 — JSON array comparison remediation

Confirmed before production edits: direct helper calls returned true for [true]
versus [1] and [1] versus [1.0], but false for [1] versus (1,). Only tuple/tuple
arrays recursed; lists fell through to Python equality. Normally validated
WorkflowSnapshot, LifecycleConfig and ImmutableJSONObject operation configs freeze
arrays recursively to tuples. An operation copied with raw lists is revalidated
and frozen by the public outcome. Thus this is a private-helper inconsistency;
no normally validated public-outcome failure/exploit was demonstrated. Bypassing
validation with model_construct skips guards altogether and is not evidence that
normal public validation invokes this helper with raw arrays.

The smallest correction treats list/tuple as equivalent array containers, comparing
length/order/elements recursively; mappings retain exact key sets and string keys.
Scalar equality is restricted to exact JSON scalar types and finite floats, so
unsupported bytes/sets/objects/non-string keys/non-finite numbers cannot compare as
valid JSON. No coercion, serialization, mutation or general equality framework.
R1 outcome validators and all other public contracts remain unchanged.

17 added regression instances: ten direct structural/type/order/nonmutation cases,
six unsupported-value cases (also nested), and one normal/copy-revalidated DTO
array-freezing case. Existing R1 success/failure/pinning/provenance tests are retained.
Scoped architecture review: **R2 REMEDIATED**, no additional code finding in this
scope; Q2 and the future M4 malformed-config reporting observation remain open.

### Q1 exact representation and authority

URI grammar is case-sensitive ASCII with exactly three canonical UUID components:

```text
uuid = xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx (lowercase hex, parsed UUID, str(UUID) == input)
candidate = local://staging/<workflow_uuid>/<operation_uuid>/<candidate_uuid>/output.bin
published = local://prepared/<workflow_uuid>/<operation_uuid>/<publication_uuid>/artifact.bin
output_target = {"artifact_ref": <assigned candidate>, "local_path": <Core absolute path>}
```

Core allocates fresh uuid4 directory identities; URI validation accepts canonical
UUID spelling and does not reinterpret user strings as physical paths. The staging
and prepared authorities are literal namespace names, not hostnames. No percent
decoding, alternate UUID spelling/case, userinfo/ports, query/fragment, extra slash,
backslash, dot segment or filename alias is accepted. Plugin output must equal
its complete assigned candidate string, including all three UUIDs and filename;
syntactically valid candidates from any other operation/attempt are rejected.

Map candidate to `ARTIFACT_ROOT/staging/<w>/<o>/<c>/output.bin` and published ref to
`ARTIFACT_ROOT/prepared/<w>/<o>/<p>/artifact.bin` by fixed components under Core's
configured, checked absolute root. On supported local Windows require a drive-rooted
absolute path; reject UNC/network, drive-relative, root-relative, device/extended
path aliases, alternate data streams, dot/traversal and trailing-dot/space components.
Core supplies the absolute local_path derived from that mapping; never accept a
plugin-supplied local_path or infer authority from config/metadata. Root/component,
regular-file, identity and reparse checks are runtime obligations, not lexical DTO
proof. Existing Domain Contract remains unchanged. Q2 still blocks claiming this
mapping is safely executable on the present host.

Candidate and publication UUIDs are independently Core-assigned, and <w>/<o> stay
identical across copying/sealing/publication. The official DB artifact has its own
entity UUID, which is not a filename/publication UUID. Preserve descriptor metadata;
compute official plain-byte SHA-256 independently of optional plugin claim and of
executable-plugin hashing. Only the official record persists the published ref.

**Historical Q2 record below:** the initial/native/final assessments are preserved
verbatim through the end of the final decision record. Their observations, verdict C,
proposals and original acceptance questions retain their dates and scope. Earlier
statements coupling M1 closure to Q2, keeping the entire checkpoint blocked or
recommending a specific Linux/ext4 alternative are historical; the current gate
and next actions are the dependency review/milestones/approval sections of this
2026-10-10 refinement. No OS/filesystem is selected, and the Windows evidence and
D1/Q1 are unchanged.

### Q2 feasibility assessment — PARTIALLY FEASIBLE / BLOCKED

The following initial stdlib-only observations are historical. The later native
assessment supersedes the inference that no directory flush can be invoked here;
it does not supersede the unresolved complete durability/safety proof.

Observed Python **3.12.10**, Windows **11 / 10.0.26300**, on this repository's E:
volume. Probes created only fresh `.m1-q2-*` directories directly beneath the
repository, outside ARTIFACT_ROOT; every owned directory was removed after absolute
parent/prefix checks. No production/artifact data, DB or dependency was touched.
Filesystem type, hardware write-cache behavior and real artifact-root permissions
were not established; these observations are not a platform support certification.

| Guarantee | Executed observation / limit |
| --- | --- |
| Atomic visibility | Corrected concurrent probe: 40 same-directory publications of closed 65,536-byte files via os.rename; 1,821 successful reader observations, zero partial reads, five transient PermissionError errno 13 observations. Live visibility evidence only; no universal scheduling or crash proof and readers must handle access errors. |
| No overwrite | os.rename into an existing filename raised FileExistsError / WinError 183; both original destination and source bytes were preserved. Windows behavior, not a portable Unix no-overwrite primitive. |
| File-content flush | Buffered file flush followed by os.fsync returned successfully. This proves the calls are usable, not persistence under arbitrary power loss or unsupported storage caches. |
| Publication metadata | os.open(directory, O_RDONLY), needed by a directory-fsync recipe, raised PermissionError errno 13 before fsync. No successful parent-directory/namespace durability barrier was established. rename alone is not evidence of D1 durability. **Essential blocker.** |
| Symlink/junction handling | Path.is_junction and lstat reparse attributes are available in 3.12. Symlink fixture creation failed WinError 1314 (privilege). Junction fixture creation failed (cmd syntax error; alternative PowerShell creation exited 1), so runtime rejection of a real junction was not demonstrated. No privilege/settings changes or escalation. |
| Check/open races | os.open is absent from supports_dir_fd; O_NOFOLLOW unavailable on this host. Path inspection alone does not establish handle-level no-follow safety. Trusted plugins/controlled root remain explicit assumptions; hostile root replacement is not covered. |

Initial visibility harness terminated its reader on a transient PermissionError;
its five successful reads are not a PASS result. It was corrected to count access
errors; corrected finite observations are above. Fixture failures are probe gaps,
not proof that Windows cannot create junctions. No LocalArtifactStore prototype,
crash/power-loss test, volume flush or production filesystem change was performed.

Primary references: Python documents Windows rename's existing-target rejection,
fsync using `_commit`, and platform-specific APIs in [Python 3.12 os documentation](https://docs.python.org/3.12/library/os.html#os.fsync);
[Python pathlib](https://docs.python.org/3.12/library/pathlib.html#pathlib.Path.is_junction)
documents junction inspection. Neither successful calls nor path inspection proves
safe publication plus crash durability. [MoveFileExW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw)
describes WRITE_THROUGH, with an explicit copy/delete flush description;
[FlushFileBuffers](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers)
describes native buffering and volume-flush privileges. A native recipe is a
candidate for investigation, not a demonstrated same-volume namespace barrier.

### Q2 independent native assessment, recorded 2026-10-09

**Conclusion: PARTIALLY FEASIBLE / BLOCKED.** The maintainer authorized this bounded
investigation after external review. No production API/recipe, platform change or
D1 reduction is approved. Successful calls are evidence of usability on this host,
not a general atomicity, escape-safety or arbitrary power-loss certification.

**Scope and reproducibility:** ephemeral Python stdin programs used only Python
3.12 ctypes.WinDLL(kernel32, use_last_error=True), explicit Win32 argument/result
types, and unique `.m1-q2-native-*` repository directories. Inspect/create only
owned files, close handles in finally, verify absolute parent/prefix, then remove
only the owned tree. ARTIFACT_ROOT was not inspected or changed. No volume/disk
handle, volume flush, ACL/security/Developer Mode change, privilege elevation,
dependency, database operation, cross-volume move or crash experiment occurred.
All owned probe directories were removed. These programs are not persistent
repository additions or a LocalArtifactStore prototype.

| Property | Documented mechanism | Observed native result | Remaining limitation |
| --- | --- | --- | --- |
| Atomic visibility | Same-volume MoveFileExW with WRITE_THROUGH (0x8), excluding COPY_ALLOWED and REPLACE_EXISTING; file is fully written and closed first. API documentation alone is not a complete D1 proof. | 20 same-directory publications; 1,571 complete reader observations, zero partial reads, one transient errno 13 access error. | Finite visibility evidence only; no universal concurrent-reader/crash guarantee. Sharing errors require explicit handling. |
| No overwrite | CreateFileW CREATE_NEW refuses an existing name; MoveFileExW requires an explicit replacement flag to replace. | Duplicate CREATE_NEW failed WinError 80; move into an existing target failed 183 and preserved both source and destination bytes. | Leaf existence checks alone do not bind the entire parent path against replacement. Do not introduce a copy/delete fallback. |
| File-content durability | WRITE_THROUGH file handle and FlushFileBuffers with GENERIC_WRITE; documented NTFS metadata behavior is relevant too. | Wrote 53,248 bytes with WriteFile; file flush before move and reopened published-file flush returned true / error 0. | Actual hardware/cache/filter behavior and power-loss survival were not established. Success is not a hardware durability certificate. |
| Publication-metadata durability | CreateFileW BACKUP_SEMANTICS obtains directory handles. CreateFileW documents NTFS write-through metadata flushing and FlushFileBuffers for buffered information; see precise qualifications below. | Directory GENERIC_READ open succeeded but flush failed error 5. GENERIC_READ plus GENERIC_WRITE open and flush succeeded (repeated independently). | This disproves the earlier stdlib-call availability inference. It does not by itself establish the exact namespace/new-parent barrier ordering/scope or the full file-to-official-name durability sequence. **Q2 blocker remains.** |
| Symlink/junction safety | OPEN_REPARSE_POINT, handle attribute/tag/identity queries and final-path checks support inspection of the opened object; BACKUP_SEMANTICS supports directory handles. | Normal directory FileAttributeTagInfo succeeded with tag 0. Symlink creation failed 1314; own junction fixture FSCTL_SET_REPARSE_POINT failed 5. | Real symlink/junction rejection/escape branches are SKIPPED; no permission change. A final-component flag does not prove safe ancestor traversal or eliminate check/open races. |
| Platform assumptions | Read-only GetVolumeInformationW and GetDriveTypeW metadata queries require no volume handle. | E: reports NTFS, fixed-drive type 3 and reparse support; Python 3.12.10, Windows 11 / 10.0.26300, 64-bit. | This is the investigation location, not certification of ARTIFACT_ROOT. Its ACLs/root control, actual storage/cache/virtualization/filter guarantees and support boundary remain unestablished. |

**Positive documented conditions, distinct from observations:**
[CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)
states that NTFS write-through requests flush metadata changes such as timestamps
and rename resulting from processing the request. It also warns metadata may
remain cached (for example empty-file creation) and discusses hardware support
limits for write-through/no-buffering. This is meaningful conditional support,
not evidence that Windows is inherently incompatible. It does not identify the
complete accepted publication protocol merely from the name of a flag.
[FlushFileBuffers](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers)
requires write access and describes flushing buffered file information; its
volume-flush route requires privileges and is outside this authorization.
[Directory handles](https://learn.microsoft.com/en-us/windows/win32/fileio/obtaining-a-handle-to-a-directory)
document BACKUP_SEMANTICS, while
[file caching](https://learn.microsoft.com/en-us/windows/win32/fileio/file-caching)
explains lazy/metadata caching. Neither the directory-flush return value nor a
MoveFileExW return value alone establishes all D1 namespace durability obligations.

**Handle-bound rename experiment not validated:**
[SetFileInformationByHandle](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-setfileinformationbyhandle)
and [FILE_RENAME_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info)
were investigated only to assess binding publication to an already-open object.
An absolute-target attempt returned success with stable FileIdInfo/final path and
flushes, but its collision attempt returned success unexpectedly and subsequent
path observations disagreed with the expected result. This is an unresolved
harness/ABI/environment/path-view discrepancy, not a claimed Win32 API defect or
validated no-overwrite recipe. An independent classic BOOLEAN ReplaceIfExists=0,
RootDirectory plus relative-name attempt returned error 87 (INVALID_PARAMETER)
for both fresh and existing targets; source/existing bytes remained intact.
Do not select either attempted handle-rename recipe for production.

Source inspection references:
[GetFileInformationByHandleEx](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getfileinformationbyhandleex)
for FileAttributeTagInfo/FileIdInfo,
[GetFinalPathNameByHandleW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfinalpathnamebyhandlew),
[reparse operations](https://learn.microsoft.com/en-us/windows/win32/fileio/reparse-point-operations),
[FSCTL_SET_REPARSE_POINT](https://learn.microsoft.com/en-us/windows/win32/api/winioctl/ni-winioctl-fsctl_set_reparse_point),
[CreateSymbolicLinkW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createsymboliclinkw),
and [GetVolumeInformationW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getvolumeinformationw).
Leaf inspection must not be presented as a full component-walk/ancestor guarantee.
Controlled-root permissions and trusted in-process plugins remain assumptions,
not proof against arbitrary hostile native writers replacing ancestors.

**Probe failures retained:** the first native harness exited 1 on errno 13 when
reading through pathlib while a DELETE-access handle remained open; a reader
without FILE_SHARE_DELETE also failed WinError 32. The second exited 1 on a missing
expected path after the handle-rename discrepancy. Both finally blocks cleaned
their owned trees. Corrected defensive harness and independent follow-up each
exited 0 with cleanup true, reporting unresolved properties rather than asserting
all were proven. A probe process exit 0 is not an artifact-protocol test PASS.

**Precise next options requiring human decision:**

- Retain Windows/D1 and authorize a focused platform/harness review: establish the
  complete supported local-NTFS file/rename/parent barrier sequence and its published
  guarantees; resolve the handle-rename binding experiment; validate real reparse
  fixtures in an already permitted non-elevated context. This preserves scope but
  may still leave unsupported durability/threat-model assumptions. Any new probes
  need a bounded instruction; this investigation does not authorize storage work.
- Keep Q2 and dependent storage work blocked/deferred until that evidence and
  support boundary are accepted. This delays M1 closure without weakening D1.
  A platform change would require a separate explicit human architectural decision
  and its own proof; POSIX is neither automatically chosen nor automatically proven.

No current authority permits elevation, settings/ACL changes, volume operations,
crash testing or weakening accepted requirements to resolve these gaps. M1 human
acceptance, Q2 resolution and M2–M5 execution remain separate gates.

### Final Q2 architecture decision review — verdict C, human decision PENDING

Recorded 2026-10-09. This is a design recommendation, not an accepted ADR, runtime
implementation or platform certification. Existing probe evidence above is retained
verbatim; **no new probe** was run. M1 contracts have external technical review PASS
as supplied by the maintainer; the 259-test/Ruff/mypy results are historical R2
evidence, not newly executed checks. Formal M1/Q2 acceptance remains PENDING.

**Verdict C — WINDOWS/NTFS REMAINS BLOCKED UNDER CURRENT CONSTRAINTS. Preferred path:
defer Windows artifact publication, retain D1, and make an explicit supported-target
decision before any M3 implementation.** Candidate A below is the simplest Windows
design worth retaining, but its complete durability gate cannot currently be met
with sufficiently specific documentation. This does not prove NTFS incapable.
No API or platform is selected for implementation. A requirement clarification
alone does not supply the missing namespace guarantee, so verdict A or B would
overstate the evidence currently available.

#### D1 meaning and proposed testable wording

**Existing accepted requirements:** the Minimal artifact integrity protocol above,
D1/refinement B and Definition of Done require sealed actual bytes, computed SHA-256,
confined canonical references, no overwrite, atomic publication and a supported
durability barrier **before** DB completion. Roadmap sections 14–15 supply
ArtifactStore/LocalArtifactStore and logical references, not a platform crash model.
D2 explicitly allows stranded operations/orphans and forbids automatic recovery;
it does not license returning publication success without D1's barrier.

| Layer | Required meaning / boundary | Evidence classification |
| --- | --- | --- |
| Application | Complete sealed bytes only; exact producer/assigned ref; no overwrite; official artifact only after successful separate DB commit; unsupported conditions fail closed. | Existing D1/D2/Q1 requirements, independently testable. |
| Process / OS | Readers must never obtain a partial canonical file. A process exit before completion may leave staging or a full orphan; no automatic invocation/recovery. File data and the complete canonical namespace must pass the supported platform's documented persistence ordering before DB registration. | Existing ordering requirement; precise restart boundary below is a PROPOSED clarification, not silently accepted. |
| Hardware / infrastructure | Assumes the selected OS/filesystem/storage stack honors acknowledged flushes; no unconditional guarantee against lying controllers, lost volatile device caches, filter/VM behavior outside the support contract, disk loss or corruption. | EXPLICIT ASSUMPTION requiring operator support declaration; no ordinary application API establishes arbitrary physical survival. |
| Security | Trusted synchronous in-process plugins, Core-controlled local root/managed ancestors, no authorized untrusted writer replacing them; reject accidental reparse/path injection. Same-authority malicious native code/privileged administrators are outside this boundary. | Existing plan safety boundary, consistent with roadmap section 16; precise operating conditions require human confirmation. |

**PROPOSED wording for human approval, not applied to D1:** "Publication succeeds
only after complete sealed bytes, their digest and the final canonical name through
every newly created ancestor have satisfied the supported platform's documented
flush/namespace ordering. On a storage stack honoring those acknowledgements, a
subsequent process/OS restart must not make an acknowledged canonical artifact
partial or unreachable. Before acknowledgement, staging/full orphan/absence may be
observed, with no DB registration. This is not a guarantee against hardware or
infrastructure violating flush semantics. Root control and trusted-plugin conditions
must hold throughout. Missing platform guarantees fail closed."

This clarifies the intended namespace and restart boundary. If the maintainer
instead wants process-termination-only safety or accepts possible missing artifacts
after OS crash, that is a **different, weaker requirement** requiring an explicit
D1 change and a missing-artifact/recovery policy; this review does not recommend or
apply it. Hardware qualifications cannot be used to excuse an unproven OS barrier.

#### Official evidence and exact limits

The labels below apply throughout: **DOCUMENTED GUARANTEE** is limited to the cited
scope; **OBSERVED EVIDENCE** is historical finite probing; **EXPLICIT ASSUMPTION**
must be declared; **UNRESOLVED / UNSUPPORTED** cannot be promoted to a postcondition.

| ID | Official source and what it establishes | What it does not establish here |
| --- | --- | --- |
| W1 | [MoveFileExW, dwFlags/return](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw): WRITE_THROUGH states that return waits for the move on disk; it explicitly describes flushing copy/delete moves. Replacement/cross-volume copy are separate opt-in flags. | Do not dismiss its general on-disk statement. It still does not specify a barrier for earlier independent CreateDirectory operations and every new ancestor; no universal crash protocol follows merely from flag 0x8. |
| W2 | [CreateFileW, sharing/creation/caching](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew): CREATE_NEW refuses existing names, share modes constrain compatible opens, write-through affects NTFS request metadata including rename, and hardware support is qualified. | Final-component OPEN_REPARSE_POINT does not constitute a full ancestor traversal primitive. A later reopen cannot retroactively make unrelated parent creation a documented durable operation. |
| W3 | [FlushFileBuffers](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers) flushes buffered information for the specified write-access file; [file caching](https://learn.microsoft.com/en-us/windows/win32/fileio/file-caching) distinguishes cached data/metadata; [system-buffer flushing](https://learn.microsoft.com/en-us/windows/win32/fileio/flushing-system-buffered-i-o-data-to-disk) explains why close alone is insufficient. | None supplies a precise complete directory-tree persistence contract for this sequence. Volume flushing is outside scope and is not proposed. |
| W4 | [CreateDirectoryW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createdirectoryw) creates one leaf, inherits security and reports existing/missing-parent failures. [Directory handles](https://learn.microsoft.com/en-us/windows/win32/fileio/obtaining-a-handle-to-a-directory) documents obtaining/using such handles. | No documented child-plus-parent crash barrier ordering is specified on these pages. The directory-handle function list omits FlushFileBuffers; that omission alone is not proof of prohibition, just not a persistence contract. |
| W5 | [GetFileInformationByHandleEx](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getfileinformationbyhandleex) supplies attribute/tag, standard file information and file identity classes; [GetFinalPathNameByHandleW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfinalpathnamebyhandlew) supplies a resolved handle path. | Identity and current-path checks detect mismatches, not future durability or hostile replacement after a handle is closed. |
| W6 | [FILE_RENAME_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info) specifies existing-target failure when replacement is false and a directory-relative target option. | It documents no missing namespace flush barrier; prior contradictory experiment/error 87 is unresolved and not an accepted recipe. |
| P1 | [Python os.rename](https://docs.python.org/3.12/library/os.html#os.rename) describes atomic successful rename and Windows existing-target failure; Unix behavior can replace a destination. | Do not transfer a Python API statement into certification of every ctypes/filesystem/filter combination, or use a Unix exists-check plus rename as no-overwrite. |
| L1 | [Linux fsync](https://man7.org/linux/man-pages/man2/fsync.2.html) explicitly distinguishes file flushing from containing-directory fsync. [Linux rename](https://man7.org/linux/man-pages/man2/rename.2.html) documents renameat2 RENAME_NOREPLACE with filesystem support requirements. | This makes a concrete Linux alternative reasonable, not every POSIX target certified. Hardware/cache/error and ancestor ordering obligations still apply. |

**OBSERVED EVIDENCE, unchanged:** local E: reported NTFS/fixed/reparse support;
file flushes and read/write-directory flushes succeeded, while read-only-directory
flush failed 5. CREATE_NEW collision failed 80; native move collision failed 183
and preserved bytes. Twenty native publications yielded 1,571 whole-file reads,
zero partial reads and one access error. Symlink/junction fixtures failed 1314/5;
real rejection branches remain untested. Handle-rename anomalies/error 87 remain
unresolved. These are usability/collision/finite visibility observations, not crash
certification. ARTIFACT_ROOT permissions/storage were never certified.

**Essential unresolved postcondition:** after successful final-name publication
under newly created prepared/<w>/<o>/<p> directories, no cited contract specifies
the exact acknowledgement that establishes persistence of **all** those directory
links before the independent DB commit. File hashing, reopening, additional file
flushes and NTFS journaling as a general concept do not supply that contract.
Removing parent creation from a toy probe does not remove it from Q1's real layout.

#### Candidate A — sealed copy plus same-volume pathname publication

Only this candidate receives full evaluation. It preserves the existing Domain
Contract, Q1 grammar, Dataset ownership and transaction separation. It uses no
new dependency, general storage layer, raw volume handle or security-setting change.
Its API design is **PROPOSED / BLOCKED**, not executable implementation guidance
with an implied guarantee. Every API failure, unsupported filesystem/identity/query
or sharing condition fails closed with owned handles closed; no descriptor/DB
completion may be fabricated.

Proposed synchronous, non-inherited handle profiles (security/template NULL;
no OVERLAPPED, DELETE_ON_CLOSE, TEMPORARY or NO_BUFFERING flags):

| Profile | Access / sharing / disposition / flags | Purpose and limit |
| --- | --- | --- |
| D, directory guard | FILE_LIST_DIRECTORY plus FILE_READ_ATTRIBUTES; FILE_SHARE_READ plus FILE_SHARE_WRITE, omit FILE_SHARE_DELETE; OPEN_EXISTING; BACKUP_SEMANTICS plus OPEN_REPARSE_POINT | Inspect/retain each root/ancestor directory; prevent compatible rename/delete opens on that object, not a proof of globally race-free path traversal. |
| C, candidate | GENERIC_READ; FILE_SHARE_READ only; OPEN_EXISTING; OPEN_REPARSE_POINT | Read one regular output through its inspected handle; incompatible active writer/deleter causes failure. Trusted plugin must close writes before return; memory mappings/same-authority malicious behavior are not isolated. |
| S, sealed copy | GENERIC_READ plus GENERIC_WRITE; share 0; CREATE_NEW; WRITE_THROUGH plus OPEN_REPARSE_POINT | Core-only exclusive file under its own managed sealing location; close before pathname move. No TEMPORARY caching hint. |
| V, published verification | GENERIC_READ plus GENERIC_WRITE; FILE_SHARE_READ only; OPEN_EXISTING; WRITE_THROUGH plus OPEN_REPARSE_POINT | Allows final file flush and readback while denying new write/delete opens. Readers whose sharing is incompatible may fail; no official reader consumes before descriptor/DB completion. Close after verification. |
| F, diagnostic directory flush candidate | GENERIC_READ plus GENERIC_WRITE; FILE_SHARE_READ plus FILE_SHARE_WRITE; OPEN_EXISTING; BACKUP_SEMANTICS plus OPEN_REPARSE_POINT | Would be requested for each affected directory/parent only after its semantics were accepted. Prior success is OBSERVED, not proof this is the required namespace barrier. |

Profiles use CreateFileW (W2); access/share requirements are deliberate and must
not be loosened to make a sharing failure pass. Normal later artifact reads use
read-only handles and no write path. For C/S/V/D use W5 attribute/tag information
to reject any reparse tag, wrong file-versus-directory type, delete-pending object
or identity/path mismatch. GetFileType must report a disk file, not pipe/device.
Retain volume identity plus FileIdInfo, size and relevant before/after information;
identity is a within-operation check, not a new persistent lifecycle field.

**Platform assumptions:** supported local Windows/NTFS on one volume for candidate,
seal and final hierarchy; normal inherited permissions already establish Core root
control, without modifying ACLs. Root and external ancestors are trusted and stable.
No UNC/network/removable/overlay redirection is assumed supported; storage/filter/VM
flush behavior must be explicitly supported. Ordinary DB locks never span these
file operations. No background plugin writes, mapped writers or Core maintenance
may mutate candidate/sealed/published bytes or replace ancestors during publication.

**End-to-end candidate protocol — all steps are design-only.** The UNSUPPORTED
postcondition at steps 9/11 blocks this candidate before publication success; later
steps describe the necessary contract if that gate is resolved, not current authority
to invoke anything. Evidence IDs link directly to the official sources above.

| Step | Preconditions and operation | Required verified postcondition / failure handling / evidence |
| --- | --- | --- |
| 1. Establish root | Trusted settings derive one absolute drive-rooted ARTIFACT_ROOT; operator establishes its security/storage support and a pre-existing stable root. Walk from trusted volume/root anchors with D handles, W5 checks and volume metadata. | Directory identities/path components match, no reparse/redirection. Unsupported/missing trust evidence rejects initialization; no automatic ACL/root repair. W2/W5; root authority is EXPLICIT ASSUMPTION. |
| 2. Allocate staging | Authorized exact Workflow/operation context supplied. CreateDirectoryW builds staging/<w>/<o> parent-first; exclusively create fresh <c> and inspect/retain D handles. Shared ancestors may already exist only after validation. | Never reuse a leaf on collision; abort this attempt. No recursive blind mkdir accepting existing leaves. Record ownership only in the operation context; no new DB entity. W4/Q1. |
| 3. Assign target | Core validates/generates canonical UUIDs and fixes output.bin. Supply exact staging URI and Core-derived absolute local_path via existing execution_context.output_target. | No arbitrary plugin path; plugin completes/closes writes before returning. Construction failure prevents invocation/admission as already specified by D2. Q1/Domain Contract. |
| 4. Accept output ref | Returned PreprocessingOutput revalidated; prepared_data_ref.artifact_ref must equal the complete assigned candidate string. | Wrong producer/ref/alias/foreign candidate fails; do not resolve plugin text into a physical pathname. Q1/D1; no prepared descriptor yet. |
| 5. Inspect candidate | Recheck D ancestor identities; C opens the exact Core-derived path. Query W5 identity/type/tag/size/final path. | Regular, non-reparse disk file in expected directory. Missing/partial-name-only/writer-sharing/query/identity failure aborts. C stays open while copying; no path-based second read. W2/W5. |
| 6. Copy and seal | Exclusive Core-generated sealing location on the final volume, validated with D. Create S under a noncanonical name; ReadFile(C)/WriteFile(S), checking byte counts until EOF and handling complete writes. | C identity/size remains stable; independent complete copy exists, S unshared. Failure leaves owned nonofficial bytes, never canonical partial content. W2; stdlib SHA-256 and accepted D1 copy semantics. |
| 7. Hash exact bytes | Seek/read the sealed file to EOF, hashlib.sha256; compare optional plugin claim using accepted sha256 syntax. Record sealed identity and byte count; no writes afterwards. | Computed digest describes S bytes, independently of applied_config/metadata. Mismatch/read instability fails. No fake/executable-plugin hash framing. D1/Domain Contract. |
| 8. Flush sealed content | All writes complete; FlushFileBuffers(S) with write access; check return. Capture identity/size and close S/C with error handling before pathname move. | File flush acknowledgement obtained, not yet namespace durability. Any failure blocks publication; close alone never substitutes. W2/W3. |
| 9. Prepare final hierarchy | Create/validate prepared/<w>/<o>/<p> parent-first, fresh <p>. Every new child link needs a supported persistence action on itself/containing parent before being relied upon; creation is distinct from flushing artifact bytes. | Exact non-reparse directory chain and same volume required. **UNSUPPORTED:** documented Windows whole-chain barrier/order is missing. F(child/parent), ordered before advancing, is only a proposed action; its successful return cannot close this gate. W4/W3. |
| 10. Publish complete file | Only after support/gates accepted, recheck parents/sealed identity, close any incompatible file handles; MoveFileExW(sealed_path, final artifact.bin, MOVEFILE_WRITE_THROUGH=0x8) on the same volume. No replace/copy/reboot flags or precheck-then-overwrite. | Existing target or move/sharing failure aborts; never remove target or copy to it incrementally. On uncertain outcome query both owned names/identity, preserve files, return no success. W1; live atomicity has P1/OBSERVED support but not a new native crash proof. |
| 11. Namespace barrier | After move, require supported persistence of the final entry plus each new parent and affected source parent; file flush alone is insufficient. F directory/parent calls are a candidate schedule, not a documented implementation contract. | **UNRESOLVED / UNSUPPORTED: cannot currently certify this postcondition.** Do not proceed to success/DB registration even if all observed calls return true. W1's general move guarantee is retained; extending it to unrelated directory creates is the missing inference. W1/W3/W4. |
| 12. Reopen/verify | Only after the barrier is accepted and succeeds, V opens canonical path. W5 volume/file identity must equal sealed identity; rehash/read complete bytes and compare size/digest; file flush checked as applicable, then close V. | Correct current canonical object/hash; reject any identity/type/tag/path/flush mismatch. Reopening proves current visibility/integrity, not previously missing crash durability. W2/W3/W5. |
| 13. Return descriptor | Steps 1–12 succeeded under accepted support boundary. Construct canonical local://prepared/<w>/<o>/<p>/artifact.bin, computed sha256:<lowercase digest>, detached original descriptor metadata. | No execution-only path persisted and no descriptor on error/unsupported gate. Q1/D1; requested/applied/output metadata remain distinct. |
| 14. Separate DB completion | Descriptor plus independently pinned context passed to later Tx3; locked owner/state/producer/config guards still apply. | Dataset artifact insert and operation SUCCEEDED commit atomically only after publication success. No database call/lock within file work; DB failure does not retroactively make publication unsuccessful or official. D2/D3/refinement A. |
| 15. Preserve ambiguity/orphans | Tx3 fails, is stale or acknowledgement is lost. Retain full published/staging bytes; query exact durable producer/ref before claiming DB state. | No deletion of potentially official evidence, retry/reset/reconciliation or automatic reinvocation; manual handling needs separate authority. D2/refinement B. |

Root and namespace prefixes must themselves have an established durable baseline;
merely precreating them during the same process is not a proof. Per-operation UUID
directories remain new even if static prefixes existed at restart. Required ordering
is parent-first allocation with an accepted child/containing-parent persistence
barrier at each new level. Sealed data flush precedes atomic no-overwrite publication;
affected namespace barriers and readback precede DB completion. Flushing just
artifact.bin cannot be substituted for this ordering. No finite probe can supply
the missing normative persistence scope; no new experiment is proposed as a cure.

#### Auditable path safety and residual race

Q1 grammar is unchanged:

```text
local://staging/<workflow_uuid>/<operation_uuid>/<candidate_uuid>/output.bin
local://prepared/<workflow_uuid>/<operation_uuid>/<publication_uuid>/artifact.bin
```

Generate IDs in Core and require lowercase canonical UUID equality. Use only fixed
names and those components; reject traversal, percent escapes, alternate case/UUID
spellings, query/fragment, extra separators, ADS colons, trailing dots/spaces, UNC,
drive-relative/root-relative/device aliases and unsupported long paths. Do not
change Windows long-path policy. Normalize only trusted configuration once; plugin
references never become paths. Native handle-path APIs may return a device prefix:
parse that internally against the known volume/root, not as newly accepted input
syntax or a string-prefix confinement test. W5 resolved paths are supplementary to
component identity checks, not a substitute for them.

Inspect **every component**, including root/managed ancestors and each leaf, through
D/C/S/V handles. Reject all FILE_ATTRIBUTE_REPARSE_POINT tags, not just symlink or
mount-point/junction tags; reject file/directory type confusion and volume changes.
Retain guards during copy/publication and recheck identities around pathname use.
No Path.resolve/lstat/string-prefix/final-component-only shortcut establishes this.
Existing real reparse fixture rejection is still unverified and must be tested in
a separately authorized already permitted context before any eventual implementation
acceptance; no privilege/settings change is justified by this design.

**Residual TOCTOU:** this pathname candidate closes S before rename and uses
absolute-path component opens. Handle queries bind inspected objects, but do not
make the entire traversal/close-to-rename/reopen interval race-free. Omitting delete
sharing protects the held objects against compatible opens, not against all native
same-authority operations or previously acquired authority. Under the existing
trusted-plugin/controlled-root model, malicious replacement is outside scope;
ordinary Core writers must follow no-mutation/unique-leaf rules. This conditional
security interpretation is defensible for P0, subject to explicit human confirmation
and real rejection tests. It cannot repair the independent durability blocker.

#### Crash windows and partial failure outcomes

| Window | Allowed observation after process restart | OS/storage-crash limitation and handling |
| --- | --- | --- |
| During plugin/copy/before seal flush | Missing/partial staging or seal; no canonical descriptor/official DB artifact. | Do not infer success from file presence; no automatic restart/reinvoke. |
| After seal flush/before move | Complete sealed orphan, no official artifact. | Parent namespace survival still needs its accepted barrier; preserve what exists. |
| During move or before namespace acknowledgement | Old/new name or uncertain full orphan; never return publication success on uncertain outcome. | Precise OS-crash ordering is unsupported here; inspect exact identities/state, never blindly overwrite/retry. |
| After readback but without established namespace gate | Current complete bytes may be visible. | This must still fail closed: current hash is not restart reachability. DB completion forbidden. |
| After a fully supported publication acknowledgement, before Tx3 | Full canonical orphan; operation may remain RUNNING. | Desired D1 result is durable canonical reachability under storage assumptions; Candidate A cannot currently certify that acknowledgement. |
| During/after Tx3 acknowledgement loss | File plus either absent or official DB evidence; producer query resolves database ambiguity. | Keep bytes; file/DB transactions are independent. No cross-resource atomicity or automatic recovery claim. |

A killed process does not itself establish an OS/power-loss guarantee. An intact
filesystem journal does not, without a documented ordering contract, prove the
latest application artifact name/ancestor survived. Unavailable hardware/cache/VM
semantics are explicit unsupported deployment conditions, not reasons to claim
physical durability from a successful return.

#### Alternatives and decision matrix

**Candidate B screened out rather than promoted to a second full protocol:**
SetFileInformationByHandle(FileRenameInfo) with a retained DELETE-access source,
ReplaceIfExists=false and directory-relative destination can improve object binding
in principle (W6). It neither supplies parent namespace durability nor changes the
trusted same-process threat model. The existing collision discrepancy/error 87 is
unresolved. Its ABI/sharing complexity adds risk without resolving the essential
gate, so no further experiment or wrapper is justified for this decision. It is
not selected merely because an earlier return was true.

| Dimension | Windows Candidate A | B (screened out) | Defer Windows — preferred now | Explicit Linux/local-filesystem alternative |
| --- | --- | --- | --- | --- |
| Contract compatibility | Preserves Q1/Domain Contract/D1 intent; barrier incomplete. | Same references possible, no contract benefit. | Preserves D1 unchanged; no artifact functionality delivered. | Logical refs/producer rules reusable; Windows physical-path support condition needs separate amendment. |
| Atomic visibility | Same-volume complete-file rename; finite evidence/P1, native support boundary must be accepted. | Handle-bound rename candidate unvalidated. | No new claim/exposure. | Documented rename mechanisms; exact chosen local FS/syscall required (L1). |
| No overwrite | Exclude replacement/copy flags, CREATE_NEW sealing; observed 80/183. | W6 says false must fail existing target; harness unresolved. | No writes. | Use supported RENAME_NOREPLACE or another reviewed exclusive-publication primitive; ordinary Unix rename can overwrite. |
| Namespace durability | Essential whole new-parent barrier remains unsupported. | Same missing barrier. | No falsely acknowledged durability. | File fsync plus explicit affected-directory/new-parent fsync has a documented basis (L1); complete schedule still needs review. |
| Reparse/path safety | Component handles plus controlled-root assumptions; real fixture gap. | Better binding potential, no full malicious-process isolation. | No new surface. | dir-fd/no-follow design possible; symlink/mount/root control still explicit. |
| Complexity | Moderate native handles/sharing, but no acceptable complete recipe yet. | Higher ABI/DELETE-sharing complexity, no essential improvement. | Lowest; delivery postponed. | Moderate platform-specific work and deployment cost; no generic POSIX certification. |
| Testability | Live I/O/collision/hash/error cases testable; finite tests cannot define missing crash contract. | Additional harness ambiguity. | Documentation/scope checks only. | Syscall/FS and ordered flush/failure tests possible on an explicitly designated target. |
| Residual risk | New ancestors/final name may not satisfy the claimed restart boundary; filters/storage/root assumptions. | Same plus unvalidated rename behavior. | Schedule delay; Q2/M1 remain unclosed. | Hardware/cache/VM/filter errors, fsync failures, unsafe defaults, permission/TOCTOU conditions remain. |
| New human decision | Yes: documented support/complete barrier acceptance; not available from current evidence. | Yes; no recommendation to pursue now. | Confirm deferral/retain D1 and select next platform decision. | Explicitly select OS + local FS + storage assumptions; authorize a separate design review, then implementation separately. |

The reasonable alternative is **a specifically supported Linux local ext4 target**,
not "POSIX automatically works" or a Windows-mounted/shared/unknown VM filesystem.
L1 supplies the missing kind of directory-fsync contract and no-overwrite option;
operator storage assumptions, new-parent ordering and Python/native accessibility
still require a separate platform design. No environment is provisioned or selected
here. Reusing os.replace, check-then-rename, copy/delete fallback, volume-wide flush,
TxF/new infrastructure or process-crash-only semantics would respectively violate
no-overwrite, add races, lose atomic visibility, exceed scope or change D1; none is
recommended as a shortcut.

#### Exact human decision and proposed decision-record content

**Acceptance question:** "Do you accept verdict C and defer Windows artifact
publication under unchanged D1, confirm the proposed conditional durability/security
wording, and choose either (1) keep the checkpoint blocked with no further work,
or (2) authorize a separate architecture-only design for a supported Linux/local
ext4 execution target? Neither choice accepts/closes M1/Q2 or authorizes M2–M5,
probes, provisioning, database operations or implementation."

**Recommended answer:** accept deferral with D1 unchanged. If continuing delivery
now, explicitly select option 2 for a bounded platform decision; do not spend
another Windows probe cycle on a guarantee that finite observations cannot create.
If Windows execution is mandatory, option 1 is the safe result until authoritative
complete namespace semantics or an explicitly revised D1 requirement is supplied.
This is an actionable support/requirement gate, not an instruction to vaguely
"investigate more". A human may choose a requirement revision separately; it is
not preapproved by this recommendation.

Proposed future ADR content, **not a new ADR or accepted decision**: retain D1/Q1;
define the acknowledged whole-path persistence boundary and controlled-root/trusted
plugin threat model; document excluded storage behavior; defer Candidate A and
reject Candidate B for the present scope; explicitly select a supported execution
target before storage implementation; retain separate file/DB commits, orphans,
no automatic recovery and all milestone/verification/human acceptance gates.

## Failure handling, state guards, transactions and recovery

**Normative plus accepted D2:** success leaves Workflow IN_PROGRESS with no
completed_at; technical failure becomes FAILED with PREPROCESSING diagnostics;
VALIDATION_FAILED is a distinct earlier business outcome. Operation transitions:
CREATED → RUNNING → SUCCEEDED/FAILED, and CREATED → FAILED for classified
preparation failures. Set started_at only on RUNNING, completed_at on a final
status; never set a start timestamp to imply a plugin call occurred during a
preparation failure. RUNNING means durable admission, so crash before invocation
can leave it RUNNING without proof the plugin actually began. This explicitly
refines the conceptual status description; it introduces no Workflow state.
SUCCEEDED and its artifact are inseparable; no official artifact belongs to
CREATED/RUNNING/FAILED and no final state/output can be rewritten.

**Revised sequence under accepted refinements A–B**, using fresh independent
Sessions. Labels Tx1–Tx3 are transaction phases, not the refinement identifiers:

1. **Tx1, short prerequisite/creation transaction:** require ML_ENGINEER before
   lookup; lock/refresh Workflow, require initiating owner and IN_PROGRESS. Require
   its own committed valid ValidationResult, then revalidate LifecycleConfig. Missing/false
   evidence, unauthorized requests, wrong state, duplicate operation and changed
   context are conflicts, with no plugin invocation or manufactured failure of
   another attempt. The disabled branch creates no operation and resolves no
   PREPROCESSING capability. Retain the existing valid-evidence check on that
   disabled stage entry; it is not a validation bypass. For enabled preprocessing,
   create exactly one CREATED operation, obtain detached source/registration
   snapshots through lightweight public queries and capture expected Workflow,
   validation result, operation and release context. Commit/close before expensive
   work. No source file I/O, hash or module loading inside Tx1. If classified
   preparation lookup failure occurs once an operation can truthfully be created,
   record that CREATED operation FAILED plus Workflow FAILED atomically. Malformed
   config or failure before an operation can exist records only an eligible,
   owner-authorized Workflow technical failure; never invent an operation or defeat
   FK constraints to attach nonexistent evidence.
2. **Outside transactions, preparation/verification:** allocate the controlled
   staging target and construct detached input; call the public Session-free
   Plugin Management snapshot verifier. No coordinator Session, transaction,
   connection checkout or row lock survives into hashing, executable-module
   loading or interface verification. Calling current resolve_exact here on an
   open Session is expressly insufficient. Retain the detached verification basis
   and exact resolved handle for admission; no ORM entity crosses this boundary.
   A classified preparation failure uses a new short failure-recording transaction:
   lock Workflow then operation; require the same context, IN_PROGRESS and CREATED;
   record both FAILED atomically with no artifact. If another admission/state change
   has won, reject this stale failure and do not fail the newer RUNNING/success path.
3. **Tx2, short locked admission transaction:** lock/refresh Workflow **then** the
   operation through Dataset's public service. Recheck owner, IN_PROGRESS, the
   committed valid prerequisite, expected CREATED, exact operation membership,
   source/plugin pins, full config and the verified execution basis. Freshly read
   the source DatasetVersion through its public query and compare ID, manifest
   reference, content_identity and input metadata to the detached source basis;
   reject changed source meaning without file I/O or an implicit latest lookup. Read
   the exact registration by UUID through PluginRegistryQueryService; require
   ACTIVE/VALID, PREPROCESSING declaration and equality of executable release
   fields to the verified snapshot. No hash/load/plugin/filesystem call inside Tx2.
   Disable/INVALID or lost declared eligibility during resolution prevents admission;
   when context still belongs to this CREATED attempt, record preparation FAILED
   and Workflow FAILED atomically. Identity/context mismatch is a conflict: discard
   the handle and reject, never attach it to changed provenance. Mark RUNNING with
   started_at via Dataset; commit/close. Only this request's **successfully
   acknowledged admission commit** grants it permission to invoke.
4. **Outside transactions, execution and artifacts:** after Tx2 success only,
   invoke preprocess using the admitted exact handle and assigned staging target.
   Strictly revalidate output/copies, detach all metadata, copy/seal/hash/compare
   and durably publish by the artifact protocol above. No database transaction or
   row lock across these steps. Preserve requested versus reported applied config;
   no domain-specific transformation/validity decision occurs in Core.
5. **Tx3, short atomic completion/failure transaction:** lock/refresh Workflow
   then operation; require IN_PROGRESS, valid prerequisite, expected RUNNING,
   unchanged Workflow/operation pins/config and producer identity. Complete through
   Dataset commands: canonical descriptor insert + completion envelope + SUCCEEDED
   commit together. Classified execution/output/artifact failure instead commits
   operation FAILED + Workflow FAILED together, with no official artifact. Return
   only after commit. Reject stale completion/failure without overwriting newer
   state/evidence. Do not use a later disable to erase a legitimately admitted
   output; no new capability begins at completion.

Registration eligibility is checked again **after** expensive resolution. The
refreshed read is deliberately lightweight and is not a lock spanning computation.
Disable or executable-file mutation after this read/before call can still race;
neither eligibility rechecks nor file verification fully eliminates this
time-of-check/time-of-use window. P0 trusts in-process plugins and immutable
registered releases; no cancellation or perpetual file lock is introduced.

Use narrow exception boundaries: expected lookup/resolution failures only at
those boundaries; ordinary plugin `Exception` only around invocation becomes a
sanitized execution failure; SQLAlchemyError and BaseException termination
propagate. Preparation/output/programming and flush/commit failures keep their
proper boundaries. Store safe codes/messages, never raw exception strings,
credentials or unrestricted tracebacks. Extend WorkflowFailureReason additively
with stage/code agreement and backward payload roundtrips.

Accepted D2 concurrency direction: use the **already required** unique operation
and guarded CREATED → RUNNING transaction as durable admission. Concurrent creation rejects
duplicates; only the transaction that commits the first RUNNING change may invoke.
RUNNING/SUCCEEDED/FAILED repeat requests reject, and failed completion never
rewrites success. Dataset locked reads must refresh reused Session state.
UNIQUE producer ID plus guarded completion protects one official artifact.
Use consistent Workflow-before-operation lock order across creation/admission/
completion/failure-recording paths. Lightweight plugin reads add no foreign lock.
Do not generalize/import the private validation guard, add a lease, or claim
exactly-once invocation. This human-accepted preprocessing admission direction is
distinct from validation-specific ADR 0001; that ADR/code remain unchanged.

Crash after CREATED/RUNNING commit or after producing bytes can strand the
operation. Accepted default: query and report durable state; no automatic
reinvocation, RUNNING reset, terminal reopen, recovery endpoint or timeout-based
lease takeover. A new business attempt uses a new Workflow. Manual reconciliation
needs separate scope/authority and proof the original execution is no longer
active. A Tx1 rollback creates no official operation; a Tx2 rollback supplies no
invocation permission and normally leaves CREATED; Tx3 rollback leaves no partial
official completion, normally RUNNING. Any ambiguous commit requires queries by
Workflow/operation producer IDs before asserting what committed. In particular,
reading RUNNING after an ambiguous admission acknowledgement is **not** authority
to dispatch: this checkpoint does not infer which request committed admission or
automatically resume it. PostgreSQL exceptions can leave operation
RUNNING/Workflow IN_PROGRESS; never claim FAILED unless its recording committed.

Filesystem and DB commits are not atomic together. Register only complete,
verified durable bytes; failed/stale completion can leave unreferenced files.
They are not official artifacts. No cleanup may delete shared/referenced evidence;
automatic garbage collection and cross-resource transactions are deferred.

## Data model and migration strategy

Required entities justify one **additive** revision after `e72a9c418b06`.
Choose a real revision ID only during authorized implementation. Inspected chain:

```text
2c8c464e7661 → f633438c4c6e → 41ca12d774db → 8bd742c93e10
→ ca6f9e2b3104 → e72a9c418b06 → <new preprocessing revision>
```

Proposed table `preprocessing_operations`: UUID id; nonnull Workflow/source
DatasetVersion/plugin registration UUID FKs; JSONB preprocessing_config/metadata;
CREATED/RUNNING/SUCCEEDED/FAILED status constrained like existing nonnative enums;
nullable UTC started_at/completed_at and structured error_info; optional created_at
following repository conventions. UNIQUE(workflow_id); all upstream FKs RESTRICT.

Proposed `prepared_data_artifacts`: UUID id; nonnull operation UUID FK RESTRICT;
nonnull canonical artifact_ref and actual-byte SHA-256 artifact_hash under accepted
D1; UTC created_at; JSONB descriptor metadata;
UNIQUE(preprocessing_operation_id). Do not duplicate workflow_id, source version,
plugin release or policy ID here; provenance derives through its producer.

Accepted D4 direction uses the reserved completion envelope described above,
preserves requested config independently and exposes explicit immutable snapshot
fields. The version-1 schema/collision/roundtrip details are proposed for final
review. Do not add dedicated duplicate result columns as a substitute without
justification and another review; no evidence fields may be dropped silently.

DB FKs/UNIQUE/status checks complement service invariants. They alone do not
prove operation pins equal Workflow pins or the cross-table SUCCEEDED ⇔ artifact
rule; coordinator/public command guards and atomic commits prove those behaviors.
No trigger, composite cross-module key or additional entity is proposed without
justification and another review. Raw SQL is not an authorized business entry.

Future migration verification, **only with separately authorized exact targets**:

- Inspect `alembic heads/current` and whether existing DB is already migrated.
  Review generated SQL and model parity; do not change old revisions or autogenerate
  unrelated changes. No backfill/new row in existing Workflow/evidence tables.
- On an explicitly owned disposable DB: upgrade from empty; compare metadata;
  separately populate prior Dataset/Version, PluginRegistration, QualityGatePolicy,
  Workflow and true/false ValidationResult sentinels at e72a9c418b06, upgrade and
  compare IDs, pins, payloads, statuses, timestamps and counts.
- On the same explicitly disposable target: downgrade **only the new revision**,
  confirm prior entities/evidence survive, then re-upgrade and compare metadata.
  The downgrade drops prepared artifacts before operations and destroys all
  new preprocessing evidence. Test/document this loss; never use development or
  historical/shared data for roundtrips.
- Forward development upgrade only after exact target and upgrade authorization;
  no reset/stamp/drop/downgrade to make verification green. Creation/cleanup of a
  disposable database needs its own exact name/target and permission.

## Milestones and Progress

Current 2026-10-10: Decisions A/B accept setup and identified M1; Decision C bounds
M2 offline authority. Offline M2-002 is complete; M2-003 is BLOCKED on mandatory
DB resource/permission before implementation. Atomic task states live in the
canonical taskboard; this is a milestone checklist. M3 remains blocked by Q2;
M4/M5 pending and unauthorized. Prior planning/technical records stay historical.

### M1 — Pure Contracts (APPROVED for reviewed contents, Decision B)

Pure contract implementation, including R1/R2 remediation, is IMPLEMENTED. Current
database-independent tests, Ruff and mypy PASS; the prior Application Control
failure is historical. External technical review after R1/R2 is PASS; human M1
acceptance is now explicitly recorded by Decision B after eight exact content
hashes matched. Earlier technical results remain historical. Earlier Q2 research
items below are completed historical supporting work, not M1 acceptance criteria.
DTO checks do not imply an executable preparation system.

- [x] Confirm Optional Source Preprocessing as remaining Phase VI; defer training.
- [x] Record human plan-planning approval, accepted D1–D4/A–B/Q1 and M1-only authority.
- [x] Finalize Q1 grammar, exact assigned-target acceptance, path mapping/authority.
- [x] Implement pure Dataset commands/snapshots/envelope/errors and Workflow outcome/
  additive PREPROCESSING reasons, preserving existing payloads and module ownership.
- [x] Define immutable Session-free Plugin Management input and future verifier API;
  implement no loading/hash/service stub; leave resolve_exact unchanged.
- [x] Verify recursive immutability, independent config/metadata roundtrips, envelope
  collisions, producer identity, sanitized diagnostic shape and old failure payloads.
- [x] Specify later state/prerequisite/authorization/concurrency/artifact/commit cases.
- [x] Execute isolated Q2 probe and record observed limitations/real alternatives.
- [x] Confirm external MAJOR R1, enforce pinned enablement/requested config and add
  20 regression cases; focused 114 and full DB-independent subset 242 PASS.
- [x] Complete authorized bounded native Q2 research/probes; record positive NTFS
  directory-flush evidence and unresolved durability/reparse/handle-rename limits.
- [x] R2 helper corrected and 17 regressions added; focused 131 / full subset 259
  PASS. Required mypy now PASS in the same existing virtualenv without policy changes.
- [x] Final Q2 architecture-only review recorded verdict C, complete Candidate A
  specification with blocked namespace gate, decision matrix and exact human question.
  External M1 Pure Contracts technical review PASS is supplied by the maintainer.
- [x] Decision B: formal M1 acceptance, eight reviewed source/test hashes match; independent of Q2.

### M2 — Dataset Persistence and public services (APPROVED; M2-001–M2-008 DONE)

Add only the required Dataset-owned entities/repositories and migration. Expose
guarded commands and exact queries; caller controls commit/rollback. Completion
proof includes roundtrip snapshots, PostgreSQL uniqueness/FKs, legal/illegal
operation transitions, rollback and one-output behavior.
Decisions A–C satisfy M1 acceptance, boundary review and bounded offline M2
authority; Q2/M3 are not prerequisites for this bounded persistence work. Any DB connection/test/migration execution or schema operation additionally
requires separately explicit exact target/scope permission. No OS/file calls or
standalone user entry point may be introduced. Completion's trusted-caller D1
publication precondition is mandatory even though M2 cannot verify it itself.

- [x] Add only Dataset-owned ORM models and pure snapshot projections; reuse M1
  status/contracts/errors and export existing DTOs without changing representations.
- [x] M2-003–M2-006: fresh exact/paired queries, locks, guarded flush-only commands and targeted PostgreSQL proof.
- [x] Document trusted-caller authorization/pinning/publication preconditions;
  enforce exact operation/URI Workflow membership and keep completion internal to
  orchestration, with no filesystem dependency or fabricated verification flag.
- [x] Implement accepted CREATED preparation failure and immutable final states;
  preserve pinned config plus complete envelope/descriptor metadata from M1.
- [x] Author/review additive b62f4e9a730c; offline ORM/revision DDL declarations and
  existing Dataset model registration checked. Separately authorized new empty test-target upgrade/current/live parity now PASS.
- [x] M2-007 disposable phases A–D/preservation/parity/conditional cleanup PASS;
  nine historical rows unchanged, intentional synthetic evidence loss verified.
- [x] M2-008 preflight/fixture audit, separate module full suite (485 passed,
  1 expected skip), independent architecture review and post-run DB integrity PASS.
- [x] M2-008 exact authorized runner correction and standard repeat PASS / exit 0:
  all 11 checks, 485 passed/1 expected skip; final identity/parity/cleanup PASS.
- [x] Formal human M2 acceptance received 2026-10-11: canonical M2-ACCEPT-2026-10-11;
  M2-008 DONE and M2 APPROVED for unchanged verified contents. Synthetic descriptors
  prove DB only; checkpoint 4.2B is not yet approved.

### Q2 — Artifact Publication Platform Decision (Gate A APPROVED — CONDITIONAL; B/C NOT SATISFIED)

Q2-001/Q2-002/Q2-003 are DONE for direction, reviewed design and conditional Gate A
acceptance respectively. The human decision dated 2026-10-11, recorded 2026-10-12,
is identified in the [acceptance handoff](#q2-003-gate-a-acceptance-handoff--recorded-2026-10-12).
Native Linux/local ext4 remains the conditional design candidate; Windows
development retained and deployment OS/filesystem UNDECIDED. The design gate is
resolved only; Gates B/C are NOT SATISFIED, actual support/conformance unverified.

Separate architecture gate, not part of M1 formal acceptance or M2 persistence
eligibility. Verdict C and all prior Windows/NTFS evidence remain unchanged:
insufficient evidence for the complete accepted D1 protocol, not inherent NTFS
incapability. The maintainer is developing solo on Windows; deployment OS and
artifact filesystem remain UNDECIDED. D1–D4/A–B/Q1 are unchanged.

- [ ] Human review of the dependency refinement and continued Windows deferral.
- [x] 2026-10-11: bounded primary-candidate design direction and Q2-002 architecture
  work authorized through the canonical ledger; no production OS/FS selected.
- [x] Human Gate A acceptance of the exact P0–P16/C1–C4 conditional protocol and
  support assumptions, preserving D1/Q1; canonical ledger records the decision.
- [ ] Gate B actual target qualification and Gate C implementation conformance;
  neither is approved or verified. No real D1 acknowledgment without applicable proof.
- [ ] Separate explicit M3 implementation/task-scope authority; no ADR, probe or
  requirement reduction authorized by this acceptance.

### M3 — ArtifactStore / accepted local artifact protocol (BLOCKED; separate authority pending)

Latest S1 handoff 2026-10-12: actual plan acceptance makes canonical M3-001 DONE;
approved M3-003 mapping implemented only two new files, now verification BLOCKED
by compiled mypy Application Control, unit guard setup and test formatting findings.
M3 remains BLOCKED / NOT APPROVED; S2–S8 have no authority. See latest S1 evidence.
Earlier planning/dependency description below is historical, not current S1 authority.

Planning-only grant received 2026-10-12 produced the
[M3-001 proposed implementation breakdown](#m3-001--artifactstore-implementation-plan-planning-only).
S1–S8 remain PENDING; canonical M3-001 BLOCKED/M3-002 TODO, no IDs appended or
implementation started. Plan review and separate first-slice authority are next.

Gate A dependency is resolved for the conditional architecture only. M3 remains
**BLOCKED pending separate explicit human implementation/task-scope authority**
and applicable prerequisites; Gates B/C remain NOT SATISFIED. Future publication
must fail closed until applicable qualification/conformance holds. Do not build
against a weakened durability requirement or a rename-only assumption.

Close the gap between a plugin descriptor and verifiable official bytes. Follow
the reviewed protocol within accepted D1/refinement B; a descriptor-only substitute
is no longer an available approved direction. Completion proof includes real-byte
hashes, candidate/publication safety and supported durability before DB recording.

- [ ] Implement the assigned single-file output_target, exclusive per-operation
  staging and minimal stdlib LocalArtifactStore under existing artifact_root.
- [ ] Strictly accept only the assigned candidate ref; copy/seal/hash actual bytes,
  compare optional claimed hash and create an independent canonical published descriptor.
- [ ] Prove safe no-overwrite atomic publication and supported durability before
  DB completion; retain original descriptor metadata without Core/domain key clashes.
- [ ] Run all file work outside DB transactions; reject missing/partial/nonregular
  files, unsupported refs, traversal, symlink/junction escape and mismatched hashes.
- [ ] Add a separate deterministic local preprocessing test/demo plugin if needed;
  preserve existing fake-demo release; test real bytes and unchanged contract shape.
- [ ] Verify publication-success/DB-rollback or ambiguous-commit orphan behavior;
  no automatic cleanup, retries, reconciliation or descriptor-only success.

### M4 — Workflow preprocessing coordination (PENDING)

Requires the necessary completed/verified M2 persistence and approved, implemented
M3 publication capabilities; no execution is authorized. M1/M2 progress alone
cannot bypass Q2 or produce an operational success path.
Add the standalone stage coordinator with Dataset public calls and existing
Workflow ownership/validation evidence. Proof is committed optional-path,
success/failure behavior and transaction/concurrency regressions.

- [ ] Implement authorization, persisted valid prerequisite and disabled path.
- [ ] Resolve malformed historical lifecycle-config reporting through the public
  outcome boundary before implementation; do not guess preprocessing_required or
  silently change existing snapshots/contracts.
- [ ] Create exact operation in Tx1; verify detached exact release outside every
  coordinator transaction using the additive Plugin Management public API.
- [ ] Recheck state/context/fresh eligibility in locked Tx2; only its acknowledged
  RUNNING commit authorizes this request to invoke. Reject competing admission.
- [ ] Build detached typed input; invoke only PREPROCESSING outside transactions.
- [ ] Adapt checked output/artifact; atomically complete or record technical failure.
- [ ] Prove completion is never called after failed/unsupported publication, even
  for a syntactically valid canonical descriptor; real D1 success must precede Tx3.
- [ ] Recheck state/pins/producer; preserve all earlier evidence and reject repeats.
- [ ] Verify expensive resolution as well as plugin/file work has no open
  coordinator transaction; test disable/context races, Tx1/Tx2/Tx3 rollback,
  ambiguous admission no-dispatch, sanitization and stranded-operation behavior.
- [ ] Verify BaseException/SQLAlchemy propagation and no misleading durable FAILED
  when failure-state persistence does not commit.
- [ ] Keep training/evaluation/gate/review, complete orchestrator and API/CLI deferred.

### M5 — Verification, architecture review and handoff (PENDING)

Depends on completion of the implemented pipeline, authorized database/migration
verification and architecture review; formal checkpoint acceptance remains separate.

- [ ] Load checkpoint-verification; run affected and full checks under repository policy.
- [ ] Execute schema parity, authorized disposable migration roundtrip/preservation.
- [ ] Run architecture-review for scope, ownership, evidence, pinning, transactions,
  authorization, admission, Session-free verification, artifact protocol/envelope
  and future training/evaluation compatibility.
- [ ] Resolve BLOCKER/MAJOR findings; rerun affected checks after material changes.
- [ ] Record actual PASS/FAIL/SKIPPED, report and update current/plan without inventing approval.
- [ ] Obtain human implementation acceptance separately; staging/commit remain
  separate explicit authorizations. Stop if not authorized.

## Expected future file changes

These are planning estimates, **not files changed by this task**. Use the approved
decision scope; M1 contracts now listed above exist, while all runtime files here
remain deferred. Avoid editing completed behavior merely for
convenience.

| Paths | Expected action / reason |
| --- | --- |
| `src/ai_lifecycle/dataset/models.py`, `repository.py`, `schemas.py`, `service.py`, `errors.py`, `__init__.py` | Extend with Dataset-owned preparation entities/public APIs; keep existing Dataset/Version semantics |
| `src/ai_lifecycle/dataset/state.py` (new, proposed) | Optional owning transition guard if clearer than models/service; reuse existing M1 PreprocessingStatus, do not create a duplicate enum |
| `src/ai_lifecycle/workflow/preprocessing.py` (new) | Stage coordinator; own Workflow writes, public Dataset calls |
| `src/ai_lifecycle/workflow/schemas.py`, `errors.py`, `__init__.py` | Add PREPROCESSING codes/outcome/errors/exports; preserve old payloads |
| `src/ai_lifecycle/plugin_management/resolver.py`, `__init__.py` | Add public Session-free snapshot verification; internally reuse existing validator/handle builder; preserve existing resolve_exact behavior |
| `migrations/versions/<new_id>_create_preprocessing_tables.py` (new) | Only two required preparation tables, additive after current head |
| `src/ai_lifecycle/infrastructure/artifact_store.py` (new, D1) | Minimal already-roadmapped ArtifactStore/LocalArtifactStore; no new dependency |
| `src/ai_lifecycle_plugins/preprocessing_demo/__init__.py` (new, D1) | Distinct deterministic release producing concrete local bytes; only Domain Contract imports from Core |
| `tests/unit/test_preprocessing_schemas.py`, `test_preprocessing_state.py` (new); `tests/unit/test_local_artifact_store.py` (new, D1) | New DTO/operation/adapter/storage behavior |
| `tests/unit/test_validation_evidence.py` | Narrowly extend shared failure-stage compatibility cases only if necessary; retain validation regressions |
| `tests/integration/test_preprocessing_service.py`, `test_source_preprocessing.py` (new) | Persistence/public service/coordinator behavior and independent cleanup |
| `tests/integration/test_preprocessing_migrations.py` (new, proposed) | Disposable-only chain/parity/preservation; target policy must gate any connection/setup |
| `tests/unit/test_plugin_snapshot_verification.py` (new, proposed), `tests/integration/test_plugin_resolver.py` | Verify additive Session-free API and backward compatibility of existing resolution |
| `tests/contract/test_domain_plugin_contract.py`, `tests/architecture/test_import_boundaries.py` | Add assigned-output plugin contract, Session-free verification and Dataset reverse-dependency/public-interface checks |
| `docs/checkpoint-4.2b.md` (new), this plan, `docs/current.md` | Actual implementation/verification evidence and resumable handoff |

`migrations/env.py` already registers Dataset models; change only if implementation
actually uses a new unregistered module. Existing Workflow ORM/state/validation,
Domain Contract capability schemas, existing resolver callers, fake-demo plugin, old migrations,
dependency files and runner need no planned behavioral rewrite. A new ADR would
require separate documentation scope/approval if the reviewer requests one; this
planning task does not create it.

## Unit, integration, contract and architecture test strategy

No test count is an acceptance target; historical 312 green tests are regression
context, not proof of the new behavior. Proposed behavioral matrix:

| Layer | Required observable scenarios |
| --- | --- |
| Unit | None/omission disables vs `{}` enables; strict/finite JSON; copied/constructed malformed DTO rejection; recursive snapshot immutability/input detachment; CREATED → FAILED preparation vs RUNNING failure; PREPROCESSING stage compatibility; versioned envelope exact keys/reserved collision rejection; overlapping nested key names and requested/applied/descriptor/output metadata roundtrip without loss |
| PostgreSQL service | Exact context roundtrip, producer queries, caller commit/rollback, UNIQUE Workflow/producer, RESTRICT FKs (assert SQLSTATE rather than driver exception subclass), constrained status, timestamps, immutable final outputs; success/artifact atomicity and failed/no-artifact rule |
| Coordinator | Real declared capability resolution; true persisted validation including warnings continues; no result/false/terminal/wrong actor block without side effects; disabled branch calls no PREPROCESSING resolver/plugin and writes no preparation rows; same/different source/evaluation IDs both prepare **source only** |
| Failures | Disable/INVALID/missing capability/hash-mismatched plugin before admission prevents invocation; wrong resolved UUID/ID/version/type rejected; input unavailable; ordinary plugin exceptions sanitized; malformed output/artifact failure produces no official artifact; SQLAlchemy/BaseException and errors outside invocation propagate |
| Transactions/recovery | Instrument expensive snapshot hash/load verification and plugin/staging/copy/hash/publication: all coordinator sessions closed/outside transactions; PostgreSQL NOWAIT can lock Workflow/operation during resolution and invocation; Tx1/Tx2/Tx3 and failure-recording flush/commit rollback; no returned durable FAILED without commit; ambiguous admission never dispatches merely after reading RUNNING; no automatic stranded-operation recovery |
| Concurrency | Concurrent creation/admission has one committed admission winner and only that acknowledged request invokes; disable/INVALID/capability/release-field changes during resolution block admission; changed Workflow/source/config/operation identity rejects the verified handle; stale CREATED failure cannot overwrite admitted work; completion/failure races preserve first final evidence; stale cached Session refresh; no distributed exactly-once claim |
| Artifacts (D1/B) | Assigned candidate URI/path only; actual copied/sealed byte hashes with optional claim absent/present/mismatch; canonical normalization and descriptor metadata preservation; missing/.part/nonregular/unstable candidates; traversal/encoded alias/out-of-root/symlink/junction escape; safe no-overwrite atomic publication; fsync/durability barrier precedes DB completion; publication success plus rollback/ambiguous commit never triggers deletion or fabricated official evidence |
| Contract | Existing shared suite unchanged in meaning; separate deterministic plugin writes/closes assigned bytes and returns existing PreprocessingOutput/ArtifactDescriptor shape; reviewed output_target convention and exact ref mapping; no bytes/schema reinterpretation or Core-store import; fake descriptors are not real-byte integrity evidence |
| Architecture | Core never imports concrete plugins; Workflow uses public Plugin Management Session-free verifier, not its validator/repository/handle-builder internals; Dataset imports no Workflow persistence/services/private helpers; all preparation writes use Dataset public commands; no downstream capability calls/new Workflow states or distributed mechanisms |
| Migrations | Empty upgrade, e72a9c418b06 sentinel preservation, explicitly disposable downgrade/re-upgrade, single new head and Alembic metadata parity |

Keep tests compatible with future tables: observe forbidden downstream calls and
actual module writes/queries; never assert that future entity tables cannot exist.
Future training must consume the exact successful artifact or exact raw source;
future evaluation may use it only when its source provenance matches the pinned
evaluation version. No future TrainingRun/EvaluationRun is created just to test
these downstream exclusions now.

### Later behavioral acceptance cases — specifications only

M1 validates DTO representations, not runtime state transitions or DB atomicity.
The following tests must be implemented only with their later authorized stages:

| Stage | Arrange / action / expected observable result |
| --- | --- |
| M2 transitions | Fresh CREATED admits once to RUNNING; RUNNING may complete SUCCEEDED with one artifact or fail FAILED without artifact; classified preparation permits CREATED → FAILED with started_at=None. Direct CREATED → SUCCEEDED, same-state replay, final rewrites and second artifact are conflicts with unchanged evidence. |
| M2 preservation | Flush then caller rollback creates no durable operation/artifact; failure recording and artifact+SUCCEEDED completion are atomic; queries preserve exact IDs, all creation metadata and separate requested/applied/output/descriptor maps. Wrong/malformed envelope is rejected, not repaired or treated as absence. |
| M4 prerequisites | Both disabled None and enabled {} require this Workflow's committed valid ValidationResult. Missing, false, another Workflow's or only in-memory/uncommitted evidence blocks entry without invocation or new preparation evidence. True evidence with warnings permits entry; disabled returns no preparation rows or PREPROCESSING resolution/call. |
| M4 ownership/pins | Missing ML_ENGINEER, ADMIN alone or noninitiating engineer cannot mutate/fail the Workflow. After verification, changed source manifest/content identity/metadata, plugin exact release/eligibility, config or operation membership blocks admission; evaluation/policy/source pins remain unchanged and only source data is prepared. |
| M4 concurrency | Two creators/admitters have one acknowledged RUNNING admission owner. Tx2 rollback/lost acknowledgement dispatches zero calls for that request; observing RUNNING afterward is not ownership. Stale CREATED failure cannot overwrite RUNNING/SUCCEEDED. Finalization races preserve first committed evidence. |
| M4 failure categories | Ordinary invocation errors become fixed PREPROCESSING diagnostics with no secret/path/traceback and atomic Workflow+operation failure; SQLAlchemyError/BaseException and unrelated errors propagate. No claim of durable FAILED is returned when its commit fails. |
| M3 artifact protocol | After Q2 resolution, test assigned candidate only, malformed/foreign/canonical candidate rejection, symlink/junction/reparse/nonregular/unstable/partial files, actual sealed-byte SHA-256 and optional claim mismatch, no overwrite, canonical metadata preservation and accepted durability barrier before any completion DB work. |
| M4 ambiguous commits | Tx1 ambiguity never fabricates absence; Tx2 ambiguity never grants dispatch; publication followed by Tx3 rollback retains unreferenced bytes and RUNNING state; Tx3 ambiguity requires exact durable producer/ref queries and never deletes potentially official bytes. No auto retry/reconciliation/reset. |
| M3/M4 transaction boundaries | Instrument source/plugin file access, hash/load, invocation and publication to prove all coordinator sessions/transactions/locks closed. Only lightweight fresh queries and guarded state/evidence writes run in Tx1/Tx2/Tx3. |

## Acceptance criteria and Definition of Done

M1 pure-contract acceptance and bounded M2 persistence acceptance are separate
milestone gates. Neither requires Q2 closure, proves publication or completes 4.2B.
M2 acceptance requires its guards/roundtrips/atomicity, reviewed trusted-caller
preconditions and authorized persistence/migration evidence; synthetic descriptors
prove no file guarantee. Q2 remains a blocker for M3, the complete M4 pipeline and
checkpoint Definition of Done below. No full VERIFIED/APPROVED checkpoint status
may be inferred from M1/M2 progress or tests.

- Every documented remaining Phase VI behavior above is implemented, including
  disabled-path no-op, successful valid prerequisite and exactly one official output.
- Missing/false/uncommitted validation, wrong actor/state, mismatched provenance,
  terminal reopen and duplicates cannot start or corrupt this stage.
- Exact Workflow/source/plugin/config is traceable; requested and applied configs,
  summary, output/descriptor metadata and hash survive query roundtrips. No source
  or evaluation DatasetVersion is rewritten and no implicit latest is selected.
- Success evidence/operation status and technical failure/Workflow state commit
  atomically through owners' public services; no DB transaction spans expensive
  plugin resolution/verification, plugin execution or any file/hash/publication work.
- CREATED preparation failure retains no fake started_at/artifact; only acknowledged
  RUNNING admission authorizes invocation; fresh eligibility/context checks occur
  after resolution. Rollback/ambiguous acknowledgement never authorizes redelivery.
- Real artifact bytes are confined, sealed, SHA-256 verified and safely published
  durably before official DB recording under accepted D1/refinement B. No fake
  hash, symlink/partial-file fallback or descriptor-only substitution. Requested
  config, versioned completion envelope and descriptor metadata roundtrip independently.
- Crash-stranded operations, publication orphans and the remaining verification/
  eligibility-to-invocation window are documented; no distributed exactly-once,
  automatic reconciliation or unsupported durability guarantee is claimed.
- Existing PRE_EXECUTION/VALIDATION behavior/payloads and completed evidence remain
  compatible; no domain branching or downstream lifecycle implementation is added.
- Affected tests, full standard checks, authorized migration/preservation checks
  pass for identified contents. Unavailable/unauthorized checks remain recorded
  SKIPPED or blocked and cannot be relabeled VERIFIED.
- Architecture review has no unresolved BLOCKER/MAJOR findings; human implementation
  acceptance is explicit. Plan review, implementation, verification, human approval
  and Git commit are separately recorded; a green suite does not approve architecture.

## Accepted directions, risks and remaining review questions

Current state recorded 2026-10-12: M1/M2 APPROVED; Q2 Gate A APPROVED —
CONDITIONAL, B/C NOT SATISFIED, M3 BLOCKED pending separate authority. The original
direction/Windows review context below is historical; accepted directions remain
unchanged. See the current acceptance handoff for exact accepted report identities.

Decision owner/source: the human project maintainer, through the explicit request
"finalizing the architecture decisions for Checkpoint 4.2B" supplied in this task.
Prior direction-acceptance date **2026-10-08** is specified by that request;
current M1 approval/authorization recording is 2026-10-09. No separate meeting,
reviewer identity, ADR approval or implementation authorization is invented.
The six directions and Q1 convention are accepted. Plan-planning approval and
M1-only execution authority are now explicit. M1 implementation acceptance and
Q2 platform recipe/alternative approval remain pending.

| ID / scoped status | Human-accepted direction / rationale |
| --- | --- |
| D1 — APPROVED direction, 2026-10-08 | Minimal LocalArtifactStore, existing ARTIFACT_ROOT/stdlib, real bytes and SHA-256, canonical refs, controlled staging and safe durable publication before DB recording. Reject traversal/symlink/partial/hash problems; all I/O/hash outside transactions. Preserve fake-demo; separate deterministic plugin permitted. No cloud/dependencies/general storage expansion or executable-plugin hash reuse. This closes the descriptor-only alternative. |
| D2 — APPROVED direction, 2026-10-08 | CREATED → FAILED for classified preparation failure; operation FAILED + Workflow FAILED atomic where operation exists. RUNNING is durable admission; only the request that commits it may invoke. Reject duplicates/mismatched identity; infrastructure errors propagate and no durable failure is claimed without commit. Crashes may strand CREATED/RUNNING; no retry/reset/lease/recovery/exactly-once claim. Existing Workflow graph remains intact. |
| D3 — APPROVED direction, 2026-10-08 | Workflow coordinator owns ML_ENGINEER/initiator authorization and committed valid prerequisite before enabled preprocessing. Dataset owns entity persistence/invariants through trusted typed public module services, flush-only and caller-owned transactions; no independent user endpoints, reverse Workflow imports/private helpers or ADMIN bypass. |
| D4 — APPROVED direction, 2026-10-08 | Requested config is distinct from applied_config; documented reserved completion envelope, summary/output/descriptor metadata independently preserved; explicit immutable snapshot fields, validated collision handling/serialization/query roundtrip. No unjustified redundant columns. |
| A — ACCEPTED refinement, 2026-10-08 | Separate short creation, transaction-free expensive resolution/verification, short locked eligibility/context recheck and RUNNING admission, transaction-free plugin/artifact work, then atomic completion/failure. Handle races/rollback/ambiguous commits with consistent lock order; no queues/leases/advisory locks/new claim entity/Workflow state or eliminated-TOCTOU claim. |
| B — ACCEPTED refinement, 2026-10-08 | Specify plugin output-reference reception, accepted refs, staging, real hash comparison, safe canonical publication, DB timing and orphan behavior. Keep protocol deterministic/minimal; no garbage collection, remote stores, automatic reconciliation or file+DB distributed transaction. |

Remaining narrow questions, not reopened architectural directions:

- **Q1 — ACCEPTED / detailed M1 representation ready for review:** the maintainer's
  M1 instruction accepts output_target, assigned staging and canonical prepared refs.
  Exact grammar, mapping, rejection rules and authority are specified above without
  modifying Domain Contract. This does not approve artifact implementation.
- **Q2 — PARTIALLY FEASIBLE / BLOCKED:** native directory flush is usable and NTFS
  write-through has documented metadata conditions. A complete accepted namespace
  durability sequence, bound safe publication and actual reparse fixture proof
  remain unestablished. See the dedicated evidence/options above. D1 is unchanged;
  M3/dependent artifact execution must stop. M2–M5 are independently unauthorized.
  Current gate: Windows publication DEFERRED, deployment OS/filesystem UNDECIDED;
  Q2 does not block formal M1 acceptance or bounded M2 eligibility. M3 is BLOCKED;
  M2/M4/M5 are PENDING, all remain unauthorized.

Other integration risks: a full orchestrator may later adopt this coordinator but
must preserve committed prerequisite/lock ordering; multiple executor processes
or crash-resilient redelivery need an accepted recovery design; file retention and
DB state are separate resource lifecycles; P0 plugins remain trusted in-process
code; a disable after fresh preflight does not cancel started work. Hash format
for prepared data must not reuse executable-plugin framing. PostgreSQL availability
and exact test-target authorization are unknown and may block future verification.

The current documentation-only dependency proposal preserves all accepted
directions/Q1 and does not extend M1-only implementation authority. The refinement,
checkpoint and formal M1 implementation acceptance remain pending human review.
Major conflict discovered during future implementation stops the affected milestone
and returns to the human decision owner.

## Decision Log

- 2026-10-12 Phase 1A: combined human CI-direction acceptance and authoring scope
  linked to the canonical ledger above. Draft manual-only Linux S1 typing uses
  reviewed immutable action pins, a fixed source guard and existing strict lock;
  no runtime, task advancement, deployment or storage qualification inferred.

- 2026-10-12 test-only remediation: recorded one bounded grant; source read-only, strict import hook moved last and test formatted. Mandatory mypy retry exhausted with INTERNAL ERROR; no workaround, task remains BLOCKED.

- 2026-10-12: actual human M3 plan acceptance and explicit two-file S1 grant recorded
  once; frozen plan fingerprint retained, architecture test read/execute only.
  M3-001 DONE after prerequisite/documentation gate, appended only M3-003 ->
  IN_PROGRESS -> BLOCKED at required mypy Application Control. Guard setup and
  Ruff findings preserved; no source/runtime work continued past environment blocker.

- 2026-10-12: actual M3-001 planning-only grant recorded once in canonical ledger.
  Detailed S1–S8 proposal maps frozen P0–P16/C1–C4; no code, qualification or task
  advancement authorized. M3 remains BLOCKED. S1 pure URI/errors is recommended;
  qualification-input/freshness detail requires review before S2 enforcement.

- Decision dated 2026-10-11, recorded 2026-10-12: actual human Q2-003 Gate A
  conditional acceptance is recorded once in the canonical taskboard ledger.
  Exact P0–P16/C1–C4 fingerprints are preserved. Q2-002/Q2-003 DONE under existing
  task criteria/transitions; deployment UNDECIDED, B/C NOT SATISFIED, M3 BLOCKED
  pending separate authority. M1/M2 APPROVED; checkpoint IN_PROGRESS unchanged.

- 2026-10-11: direct maintainer grant permits one Q2-002 architecture-only C1–C4
  evidence-hardening pass. Recorded once in the taskboard ledger; no critical
  conditional-protocol contradiction found. Gate A recommendation is distinct
  from UNKNOWN target qualification (B) and future implementation conformance (C).
  Q2-003 unapproved and Q2/M3 BLOCKED; original design/decisions unchanged.

- 2026-10-11: direct maintainer Q2-002 grant satisfies Q2-001's scoped direction
  gate. Q2-001 DONE; detailed same-directory Linux/ext4 seal/rename candidate
  delivered for review, not approved. Windows development retained, deployment
  UNDECIDED. D1–D4/A–B/Q1 and prior research preserved; Q2/M3 remain BLOCKED.

- 2026-10-11: canonical Q2-001 research-only grant recorded; primary-document
  comparison delivered. Native Linux/local ext4 is a conditional design preference,
  not selected or approved. D1–D4/A–B/Q1 and Windows verdict C unchanged. Human
  direction still missing; Q2-001/Q2/M3 BLOCKED, Q2-002/003 TODO, no runtime work.

- 2026-10-11: [canonical M2 acceptance](checkpoint-4.2b-tasks.md#formal-m2-acceptance--received-2026-10-11)
  recorded after all verified source/test/migration/runner hashes matched.
  M2-008 READY_FOR_REVIEW -> DONE; M2 VERIFIED -> APPROVED. Scope/limitations,
  Q2 verdict C, later milestone and Git gates unchanged; no DB/test execution.

- 2026-10-10: attachment 43271e22-7977-434c-802a-4c3c3742d735 authorizes exactly
  one reviewed runner line and repeat on the existing test DB. Required hash/line/
  interpreter/safety gates PASS; correction applied, all 11 standard checks PASS /
  exit 0, final DB integrity PASS. M2 VERIFIED, M2-008 READY_FOR_REVIEW; formal human
  acceptance PENDING, no later task/Git grant.

- 2026-10-10: direct maintainer attachment 7c56f2ea-d104-4c08-9cf1-57bc6b02c28e
  authorizes complete M2-008 verification on existing ai_lifecycle_m2_test only,
  after read-only preflight and fixture audit. Both passed; standard runner FAIL 2
  (pytest launcher blocked), separate full module suite PASS, architecture NONE,
  final DB integrity PASS. M2-008 BLOCKED; no M2 VERIFIED/acceptance claim.
  Single-line runner correction proposed for human authorization, not applied.

- 2026-10-10: direct maintainer attachment eebf139b-29d9-452f-952c-1c613f080c32
  authorizes one NEW ai_lifecycle_m2_migration_test for M2-007 A–D and conditional
  cleanup; both earlier DBs protected. Preflight, creation, qualification and
  conditional drop/absence PASS; STOP before M2-008. No architecture/Git approval.

- 2026-10-10 corrected-preflight resume: direct maintainer message preserves exact
  conditional authority. All identity/absence checks passed with normalized IP;
  one new empty test DB created and existing chain applied through b62f4e9a730c.
  M2-003–M2-006 completed sequentially within D1/D3 and existing boundaries; STOP
  at excluded M2-007. No new architecture, target or privilege decision made.


- 2026-10-10: separate direct maintainer grant conditionally permits exact
  localhost:55432/ai_lifecycle_m2_test preparation and M2-003–M2-006 testing;
  full bounded ledger above. Maintenance catalog read only executed. Honor the
  explicit preflight-failure STOP after the IP/CIDR assertion failed; no creation,
  implementation, M2-007 or development DB access. Existing grants persist.

- 2026-10-10: direct maintainer Decisions A–C accept workflow setup and exact
  reviewed M1 contents (eight fingerprints PASS), then grant bounded sequential
  offline M2. Faithful excerpts/content IDs are in the current section and
  canonical ledger. No DB/Q2/M3–M5/platform/Git authority granted. M2-002's
  schema/projection scope completed; stop before M2-003's resource gate.

Historical planning/refinement decision entries below retain their original scope;
current approval/authorization is recorded first.

- Recorded 2026-10-10: documentation-only dependency review supports separate M1
  acceptance and bounded M2 persistence eligibility under existing D3. Proposed
  dependency refinement awaits human review; M1 acceptance and all later execution
  remain unauthorized/PENDING. Q2 gates M3; M4 needs M2 + M3; M5 needs the pipeline.
  Windows publication DEFERRED, deployment OS/filesystem UNDECIDED. Preserve all
  D1–D4/A–B/Q1 and prior Q2 evidence verbatim; no new ADR or production mechanism.
  Earlier coupling of M1 closure/whole checkpoint progress to Q2 is historical and
  superseded only in current planning, not erased from prior records.

- Recorded 2026-10-09: final Q2 architecture-only review authorized, with only two
  document edits and no new probes. Maintainer supplies external M1 contracts review
  PASS. Recommend C/deferral under unchanged D1; proposed durability wording/platform
  alternative requires human decision. No ADR created, Q2 approval or M3 unblocking.

- Recorded 2026-10-09: maintainer authorizes R2 only, not more Q2 investigation.
  Fix helper list/tuple recursion and unsupported-value acceptance; preserve R1 and
  accepted architecture. Existing-virtualenv mypy now runs normally; initial new
  test typing errors corrected, final 80-file PASS. No security bypass/install.

- Recorded 2026-10-09: external human review authorizes only targeted M1 R1
  remediation and bounded native Q2 investigation. R1 confirmed and corrected by
  reusing LifecycleConfig semantics and exact structural requested-config pinning;
  applied_config remains independent. No accepted architectural direction changed.
- Native investigation completed within disposable-file limits. Q2 remains
  PARTIALLY FEASIBLE / BLOCKED; no production native recipe or platform chosen.
  Windows Application Control blocks the current mypy import; report this required
  check as BLOCKED, preserve historical PASS, and do not bypass policy.

- Recorded 2026-10-09: explicit maintainer M1-only instruction approves the plan for
  implementation planning, accepts D1–D4/A–B/Q1, and authorizes pure contracts/tests
  plus early filesystem assessment. It does not approve implementation or M2–M5.
- M1 representation for review: Dataset completion groups the descriptor and v1
  completion envelope; shared immutable JSON type is limited to new DTOs. Future
  verifier accepts a detached PluginCapabilityVerificationInput, never a Session.
- Q2 BLOCKED; no platform alternative or durability reduction accepted by the agent.


- 2026-10-08: Accepted source decisions remain the modular monolith, entity
  ownership, exact pinning, coarse Workflow state and short transactions referenced
  above. ADR 0001 remains validation-specific and unchanged.
- 2026-10-08: This plan proposes mapping 4.2B to remaining Phase VI from roadmap
  plus committed 4.2A handoff. In the initial planning pass D1–D4 were proposals;
  their former pending status is superseded by the explicit acceptance below.
- 2026-10-08: The human maintainer explicitly accepted D1–D4 and refinements A–B
  in this documentation-only task. The accepted content/date/source is recorded
  in the scoped table above. It does not approve implementation, commit or the
  unresolved detailed Q1–Q2 representations/recipe. No new ADR is authorized.
- 2026-10-08: Revised the prior locked resolver sequence after code inspection
  confirmed resolve_exact holds its query Session while hashing/loading. Proposed
  additive public Session-free verification plus lightweight fresh admission read
  meets refinement A without changing completed resolve_exact callers.
- 2026-10-08: Planning authorization permits only two documentation writes.
  No implementation, database permission, new ADR, staging or commit is inferred.

## Surprises & Discoveries

- 2026-10-12 Phase 1A: no remote/workflow and S1 remains uncommitted; a hosted
  checkout at current HEAD cannot prove S1 typing. Fixed raw-byte identity must
  fail before mypy until an explicit delivery manifest/revision is approved.
  uv format compatibility was reviewed statically; no dependency sync executed.

- 2026-10-12 remediation: guard/Ruff now pass. Single mypy 2.4.0 retry reports INTERNAL ERROR rather than the previous DLL Application Control diagnostic; cause unverified, no source typing result.

- 2026-10-12 S1: Windows Application Control again blocks compiled mypy despite
  historical successful M2 runs; both current entrypoints fail before analysis.
  Historical PASS cannot substitute. New no-I/O guard restricts imports too early
  for pytest monkeypatch's inspect import; failure is test setup, not observed
  application I/O. Stop preserves the failed test and formatting findings for review.

- 2026-10-12 planning: M3-001 bundles scope authorization/decomposition and M3-002
  requires appended approved atomic tasks before code. Planning-only permission
  satisfies neither execution gate; proposed S1–S8 labels are not canonical IDs.
  Existing Linux test placement must avoid DB integration fixtures and configured
  artifact_root; binding evidence first requires Linux at S3, not S1/S2.

- 2026-10-12 acceptance recording: the maintainer specifies 2026-10-11 as the
  decision date; receipt/recording is today. Gate A review identifies a conditional
  design revision/support envelope, not a qualified installed platform. Existing
  Q2-003 criteria and evidence distinguish those assumptions from Gate B facts.

- C1–C4 audit, 2026-10-11: a stable R descriptor does not prove that the host
  pathname still names it; the existing cooperative root/ancestor premise is
  essential. Runtime mount IDs are not persistent reboot identities. libc's
  -1/errno translation must not be confused with raw kernel error conventions.
  These clarify evidence obligations without changing P0–P16.

- 2026-10-11 detailed design: private seal and canonical entry can share the
  exclusive publication directory, narrowing rename to one changed parent.
  ext2/ext3/ext4 share filesystem magic; a magic-number-only ext4 check would
  be insufficient. Mount/profile and native-binding qualification remain open.

- 2026-10-11 research: explicit Linux directory synchronization offers a reviewable
  premise for the prior namespace gap. Whole-ancestor composition remains inferred
  and unapproved; guest ext4/container labels do not qualify a backing storage chain.

- 2026-10-11 acceptance reconciliation found no verified-content discrepancy.
  The old runner hash near the initial manifest is historical; the successful
  repeat identifies the accepted corrected runner hash. No rerun was needed.

- Authorized M2-008 repeat: initial interpreter probe hit sandbox cache access
  denial; identity passed in authorized execution context. Module invocation now
  passes the genuine standard runner, without security/dependency/fixture changes.

- M2-008: Windows Application Control blocked the pytest launcher (os error 4551)
  before collection in the required runner. The existing Python interpreter's
  module invocation passed the full suite; it does not turn the runner failure
  into PASS. No security setting, executable or dependency was changed.

- M2-007: sandbox temporary-directory setup prevented four existing offline tests;
  rerun with temporary-directory access passed all 290 without code/config change.
  Bounded b62 downgrade intentionally loses both preprocessing tables/evidence;
  re-upgrade creates empty tables and preserves all old rows/schema exactly.

- 2026-10-10 resumed M2: pg8000 reports FK SQLSTATE 23503 through ProgrammingError,
  while UNIQUE SQLSTATE 23505 uses IntegrityError. Tests now inspect DBAPIError
  SQLSTATE rather than assuming exception subclass; production errors propagate.
  Four initial expectation failures corrected; all 50 targeted cases pass.
- Single-statement operation/artifact reads avoid legitimate concurrent completion
  producing inconsistent paired snapshots under READ COMMITTED. Existing M1
  aggregate validation supplies provenance/cardinality checks without new contracts.


- 2026-10-10 PostgreSQL preflight: inet_server_addr()::text returned a /32 CIDR
  suffix; the plain-IP literal assertion falsely rejected the same Docker address.
  Fix normalization in a future reviewed/resumed one-off preflight, not application
  configuration. Current run stopped without retry or database mutation.

- 2026-10-10 M2: Alembic/ORM SQL declarations have different constraint ordering,
  but identical contents; offline parity test normalizes only declaration order.
  Four existing tmp_path tests initially hit sandbox temp restrictions; an owned
  workspace basetemp resolved them (290 PASS). Default uv cache denied writes;
  process-local workspace UV_CACHE_DIR plus UV_OFFLINE=1 resolved tool execution.
  Neither required security/dependency changes. Standard runner still correctly
  rejects missing DB permission; that gate is unresolved, not a test waiver.

- Dependency review, 2026-10-10: no concrete M3 API/physical path is required by
  existing M1 DTOs or proposed M2 columns. The genuine cross-resource dependency
  is the trusted coordinator's successful D1 publication before DB completion;
  lexical descriptor validity cannot prove that precondition. FKs also cannot
  prove Workflow pin equality. Retain those M4 responsibilities rather than add
  reverse Dataset dependencies or new verification credentials.

- Final Q2 review: MoveFileExW's general on-disk guarantee is stronger than a
  copy/delete-only reading; acknowledge it explicitly. It still does not document
  the earlier independent new-directory/ancestor barrier needed by the Q1 layout.
  Directory-flush usability and file readback cannot fill that normative gap.
- Controlled-root/trusted-plugin conditions make accidental reparse rejection a
  meaningful P0 design without claiming hostile same-authority native isolation.
  This security clarification does not resolve namespace persistence or certify the
  unexecuted real reparse rejection cases.

- R2 direct helper errors are not reproduced through normal immutable public DTOs;
  array freezing/revalidation prevents raw lists reaching this comparison there.
- R2 verification: the same existing-virtualenv mypy now executes source analysis.
  Its initial six diagnostics were in the new test's union narrowing, corrected
  with runtime assertions; final PASS supersedes the earlier environment blocker.

- Current remediation: prior fixtures/review accepted contradictory enablement
  and requested configuration. Red regressions reproduced R1; strict structural
  equality also avoids Python treating true/1 or 1/1.0 as identical pins.
- Native read/write directory handles can flush successfully here; the earlier
  stdlib os.open failure does not establish a Windows directory-flush impossibility.
  Handle-rename experiments remain unvalidated and actual reparse fixture creation
  is permission-blocked. Documented conditions and finite observations stay separate.
- At the R1 handoff, mypy failed importing compiled mypy.main because Windows Application
  Control blocks the DLL; it produces no code diagnostics. Earlier mypy PASS is
  historical evidence, not verification of the remediation.
- Raw malformed Workflow config remains historical snapshot data, but cannot be a
  consistent outcome requiring a valid config. Future M4 reporting must be reviewed
  explicitly; no fabricated enablement/result representation was introduced.

- M1, recorded 2026-10-09: Windows directory open for fsync failed; live rename
  readers can receive transient access errors. A finite successful probe cannot
  establish publication crash durability. Symlink/junction fixture checks are limited.
- Database-independent full-subset test attempt hit sandbox pytest temp-directory
  permissions. A fresh owned workspace-local basetemp solved this without installs,
  database access or modifying existing test behavior; temporary directories removed.


- Actual Git confirms the user's 4.2A commit; handoff/4.2A plan/report Git prose is
  stale. Preserve historical evidence and supersede only the current handoff.
- 4.2B is named in 4.2A's deferred-work report, not in the roadmap's checkpoint list.
- Typed preprocessing capability and enabled-config checks exist, but persistence
  and local artifact infrastructure do not. Fake descriptor/hash is not actual bytes.
- Existing resolve_exact is not transaction-free: its registration read precedes
  PluginRegistrationValidator hash/load. Resolution must be split through a public
  Plugin Management boundary for this checkpoint, not merely moved outside a lock.
- Descriptor has optional hash/no bytes. The output_target/staging convention can
  fit the existing execution_context/ref contract, but its exact spelling and
  supported-filesystem publication durability remain final-review details.
- `uv run --no-sync --no-cache alembic heads` failed querying the interpreter because
  sandbox temporary-cache persistence was denied. Direct existing-virtualenv Alembic
  with `-B` succeeded, without dependency installation or database access.

## Progress log

- [x] 2026-10-12 Phase 1A: reconciled protected baseline, recorded actual combined
  human grant once, and authored the one-job workflow draft and narrow handoff.
- [x] 2026-10-12 Phase 1A: static YAML/security/docs/Git/protected-content QA
  PASS / exit 0; runtime/service-side checks NOT RUN.
- [ ] PENDING: human draft/delivery review and separate manual CI authority;
  M3-003 remains BLOCKED. No additional implementation authorized.

- [x] 2026-10-12 bounded test remediation: strict guard reorder/layout only, 190 pytest cases and both Ruff checks PASS / 0.
- [ ] BLOCKED: required mypy retry exit 1 INTERNAL ERROR; independent review/acceptance pending. No S2.

- [x] 2026-10-12: reconciled frozen accepted plan/architecture/85 Python/runner;
  recorded actual plan/S1 grant, M3-001 prerequisite gate PASS and DONE, approved
  M3-003 mapping, two-file S1 implementation and initial scoped checks.
- [ ] BLOCKED: required typing environment, test-guard/format remediation and
  revalidation; independent S1 technical/human acceptance remains open. No S2.

- [x] 2026-10-12: planning-only M3 document delivered for human review; exact accepted
  section/source identities reconciled, no partial interrupted deliverable found.
  Documentation QA is recorded in the new planning section.
- [ ] Human plan review, approved canonical mapping and separate S1-only grant;
  canonical M3-001/M3 milestone remain BLOCKED, all proposed packages PENDING.

- [x] 2026-10-12: reconciled reviewed report/appendix and accepted implementation;
  recorded actual 2026-10-11 Gate A decision, synchronized task/rollup/handoff
  sections only. Documentation QA recorded in the current acceptance handoff.
- [ ] Separate explicit M3 grant and applicable B/C obligations; STOP, no M3 work.

- [x] 2026-10-11: single authorized C1–C4 audit appended; conditional proof,
  operational qualification, native ABI/error and threat matrices completed.
  P0–P16 and original report preserved; Q2-002 READY_FOR_REVIEW with documentation/
  Git QA PASS / exit 0 in appendix J. No runtime/DB or application work.
- [x] Q2-003 actual Gate A human decision recorded 2026-10-12; Gate B/C evidence remains unsatisfied,
  and M3 requires separate authority. No automatic next hardening pass.

- [x] 2026-10-11: reconciled actual bounded human direction and unchanged accepted
  contents; Q2-001 DONE. Authored Q2-002 protocol, crash/security/error/interface
  evidence and future checks; documentation/Git QA PASS and Q2-002 READY_FOR_REVIEW,
  without runtime work.
- [x] Q2-003 conditional design/support acceptance; separate M3 authority remains pending.

- [x] 2026-10-11 Q2-001 primary-source comparative research and conceptual lifecycle
  delivered within architecture-only grant; awaiting human direction/review.
- [x] Q2-001 direction was pending at the comparative handoff; satisfied by the
  later bounded 2026-10-11 human grant. At that handoff Q2-003 acceptance remained
  pending; now resolved for Gate A only, recorded 2026-10-12.

- [x] 2026-10-11: reconciled exact verified fingerprints and existing M2-008
  evidence; recorded canonical human M2 acceptance. All M2 tasks DONE, M2 APPROVED.
  Documentation-only handoff; no further milestone or DB/Git work.

- [x] 2026-10-10 authorized M2-008 repeat: reviewed hash/line, existing interpreter,
  unchanged fixture/content audit, fresh preflight, single-line runner correction,
  all 11 standard checks PASS / exit 0 (485 passed/1 expected skip, 54.59s), final
  DB identity/parity/zero residue PASS. M2 technically VERIFIED.
- [x] Human M2 acceptance was pending at the repeat handoff; satisfied on
  2026-10-11 by the canonical acceptance entry. M2-008 DONE; STOP before Q2 work.

Initial M2-008 attempt below is historical, superseded by the repeat above.

- [x] 2026-10-10 M2-008: grant/baseline, read-only preflight, full fixture audit,
  486-case collection, actual standard runner, separate 485-pass/1-skip full module
  suite, independent architecture review and final DB integrity recorded above.
- [x] Initial launcher blocker recorded; later exact authorization/correction and
  standard repeat resolved it as above. Formal human M2 acceptance PENDING.

Earlier M2-007 scope/STOP records below are historical; the latest M2-008 grant
supersedes only their instruction/target gate, not the separate acceptance gate.

- [x] 2026-10-10: corrected full preflight and exact conditional preparation PASS;
  newly created empty test DB forward upgraded, current/live parity b62f4e9a730c.
- [x] M2-003, M2-004, M2-005, M2-006 completed sequentially with per-task evidence;
  final 50 PostgreSQL + 290 offline cases, Ruff/mypy, target/parity/cleanup PASS.
- [x] M2-007: separate task-specific disposable grant, phases A–D, all-field
  preservation, guarded verification and conditional DROP/absence PASS. DONE.
- [x] Historical M2-007 STOP before M2-008 respected; later explicit M2-008 grant
  received. Formal acceptance remains pending; no later milestone execution.

Earlier interrupted/preparation records below are historical; their pending gates
are superseded only by the scoped completed work above.


- [x] 2026-10-10: record separate conditional dedicated PostgreSQL grant, inspect
  Docker/config and execute postgres maintenance catalog read in read-only mode.
- [ ] Human review/resume after failed IP/CIDR assertion; corrected identity and
  renewed absence preflight, conditional create/empty-check/upgrade/parity remain.
- [x] 2026-10-10: record actual Decisions A/B/C after matching all eight M1 hashes;
  transition M1-004 and M2-001 through workflow states to DONE.
- [x] M2-002 offline schema/revision/projection and 31 new cases; 290 offline tests,
  Ruff/mypy PASS. Evidence/content hashes in current section; no DB execution.
- [ ] M2-003 mandatory prepared-target gate BLOCKED after preflight assertion failed;
  do not skip. M2-004–M2-008 and Q2/M3–M5 not started in this session.

Earlier dated entries below are historical and do not override Decisions A–C.

- [x] 2026-10-10: inspect actual Git/instructions/design/ADRs/M1 code/tests and
  migration files; preserve prior work and separate filesystem-dependent gates.
- [x] Update only the plan/current handoff; retain Q2 record and accepted decisions.
- [ ] Human review of dependency refinement and formal M1 acceptance remain PENDING.
- [ ] Separate M2 implementation/DB authorization remains PENDING; M3 BLOCKED by Q2,
  M4/M5 PENDING. No implementation checkbox for these milestones is completed.

Historical progress below retains the status recorded at each earlier handoff;
it does not reinstate the superseded M1/Q2 coupling.

- [x] Final Q2 review: same Git baseline/index, all existing M1 work protected;
  official references reviewed, at most one full candidate plus screened-out B,
  verdict C and explicit decision question recorded. No probe/runtime/DB operation.
- [ ] Human Q2 decision, formal M1 acceptance and subsequent milestone authority
  remain PENDING; M2–M5 remain unchecked and unauthorized.

- [x] R2 confirmed before code edits; minimal helper fix and 17 regressions complete.
  Current focused/full DB-independent tests, Ruff/mypy PASS; no new Q2 investigation.

- [x] Remediation startup: exact master/1dda491 HEAD, empty index, ten prior changed
  paths captured; only two contract/test files and two docs authorized for edits.
- [x] R1 reproduced, corrected, and verified by focused 114 / full subset 242 tests;
  Ruff lint/format PASS. Bounded native research/probes complete; Q2 still BLOCKED.
- [ ] Historical R1 handoff: mypy was BLOCKED; M1 human acceptance and Q2 closure
  remained pending then. Current R2 typing PASS is recorded above/below.

- [x] M1 startup rechecked master/1dda491, empty index and protected two prior docs.
- [x] M1 pure contracts/errors/tests implemented and checked; Q1 specified.
- [x] Q2 disposable probe completed with limitations; Q2 BLOCKED, not bypassed.
- [ ] M1 human acceptance and Q2 resolution pending; M2–M5 not started/authorized.


2026-10-08: inspected clean Git/status/diffs/history; read repository instructions,
active plan, roadmap, relevant architecture/interfaces/contract/state/data/ADRs,
checkpoint reports and local skills. Inspected Dataset/Workflow/contract/plugin/
infrastructure code, tests and migration chain. Prepared this plan and corrected
current handoff. All implementation milestones remain PENDING. No code, test,
migration, database, dependency, completed-checkpoint file or index change.

2026-10-08, architecture refinement: independently confirmed HEAD 1dda491/master,
the two pre-existing planning-document changes and empty index. Reread instructions,
skills, design authority/ADRs and actual resolver/validator/query/contract code.
Recorded human-accepted D1–D4/A–B from this request, revised the transaction sequence,
and specified minimal artifact/envelope proposals with Q1–Q2 kept explicit.
Updated only this plan and current handoff; every implementation milestone remains
PENDING/unchecked. No database/Alembic/runtime test/dependency/Git mutation ran.

## Verification strategy and results

Latest executed M2-002 evidence is in
[M2-002 offline evidence](#m2-002-offline-evidence--2026-10-10); earlier result
sections below remain historical. Overall runner FAIL 2 at missing DB permission
prevents full M2 VERIFIED; it does not invalidate the completed offline-only task.

Latest recorded M1 verification covers only pure contracts and database-independent
tests. No runtime check is rerun in this documentation-only refinement; no fresh
full database-suite result is claimed. Prior dated results remain historical evidence.

### Current documentation-only dependency review, recorded 2026-10-10

| Check / evidence | Result |
| --- | --- |
| Design authority, accepted ADRs, actual M1 contracts/tests, Dataset ORM/services and migration-file chain | PASS for dependency assessment under D3; no higher-level conflict. No M3/file dependency in M1/M2 representations; runtime publication is still a caller precondition |
| Proposed status/dependency/gate consistency | PASS: M1 acceptance independent of Q2; M2/M4/M5 PENDING, M3 BLOCKED; all later execution unauthorized. Q2 BLOCKED, Windows publication DEFERRED, deployment OS/filesystem UNDECIDED |
| Documentation/Git QA | PASS / exit 0: exact two-document delta; all 115 other tracked/untracked nonignored files (including eight existing code/test changes), branch/full HEAD, index bytes and ten-path Git status unchanged. Strict UTF-8/no BOM, final newline, whitespace, balanced fences, 16 plan + 6 handoff local references and unchecked M2–M5 implementation boxes PASS |
| Accepted decisions and historical evidence preservation | PASS / exit 0: D1 protocol, D4 envelope, Q1, accepted D1–D4/A–B table, transaction/failure protocol and prior R2/R1/M1 verification text match startup. Q2 record untouched by narrow edit review; retained startup text matches. Large startup output omitted an interior span, so no full-section baseline hash equality is claimed for Q2 |
| Runtime tests/Ruff/mypy, filesystem probes, DB/Alembic/migrations, installs/configuration | SKIPPED by explicit documentation-only scope; historical 259 DB-independent tests/Ruff/mypy and 312 full-suite results not rerun |

This review supports a planning refinement only. Formal M1 acceptance, human
review of this refinement, M2 authority and the separate Q2 platform gate remain
pending. No platform selection or checkpoint completion/approval is inferred.
QA harness handling was corrected for large-output truncation and Windows command
length/session limits; bounded final checks returned exit 0. Those harness issues
are not application test failures, and no application check was run.

### Previous final Q2 architecture review evidence (historical), recorded 2026-10-09

| Check / evidence | Result |
| --- | --- |
| Git startup branch/HEAD/status, cached/uncached stats and recent history | PASS / exit 0, master at exact 1dda491 HEAD, empty index, ten prior changed paths |
| Repository/code/ADR authority and official Microsoft/Python/Linux API documentation | Reviewed; separate documented/observed/assumed/unsupported conclusions above. One batched web request failed connection and was retried with smaller requests; no missing result is represented as evidence |
| External M1 Pure Contracts technical review | PASS supplied by maintainer's current instruction after R1/R2; no reviewer identity or formal acceptance invented |
| Runtime tests, Ruff/mypy, full runner, artifact/root probes, DB/Alembic/migrations | SKIPPED in this documentation-only review. Prior R2 259 tests/Ruff/mypy PASS retained below, not rerun |
| Final document/Git/scope QA | PASS / exit 0: same master/exact HEAD, empty index, same ten prior Git paths, only two docs changed; eight other files SHA-256 identical, prior Q2 evidence and accepted-directions table hashes unchanged; UTF-8/whitespace/fences/16 plan + 5 handoff local links PASS, 15 protocol steps, M2–M5 PENDING/unchecked |

This review finishes with a recommendation, not Q2 approval/closed M1. No additional
empirical fact is claimed decision-critical: the essential gap is the documented
whole-namespace persistence contract, which another finite probe cannot establish.

### Previous R2 remediation verification (historical), recorded 2026-10-09

Commands use the existing `& .\.venv\Scripts\python.exe -B` in this repository,
without dependency sync or an alternate environment. These are final R2 contents;
the R1/native investigation and older M1 evidence below are historical.

| Check / command | R2 result |
| --- | --- |
| Direct helper/DTO reproduction before code edit | CONFIRMED helper true/true/false inconsistencies; normal Workflow/LifecycleConfig/operation arrays and copied operation after outcome validation are tuples |
| Pre-fix pytest tests/unit/test_preprocessing_contracts.py -q --tb=short | Expected RED / exit 1: **10 failed, 80 passed in 3.81s**; includes unsupported JSON acceptance gaps |
| Final pytest tests/unit/test_preprocessing_contracts.py tests/unit/test_workflow_schemas.py tests/unit/test_validation_evidence.py -q --tb=short | PASS / exit 0: **131 passed in 4.04s** (earlier pre-narrowing run 2.47s) |
| Final pytest tests/unit tests/contract tests/architecture -q --tb=short --basetemp <fresh owned .m1-r2-tests-*/pytest> | PASS / exit 0: **259 passed in 3.34s**; unique parent/prefix verified, owned tree removed. Earlier pre-narrowing run also 259 PASS in 5.43s |
| python -B -m ruff check src migrations tests | PASS / exit 0, All checks passed; initial FAIL / exit 1: one E501 in new test, corrected |
| python -B -m ruff format --check src migrations tests | PASS / exit 0, **80 files already formatted**; initial FAIL / exit 1: same new test line needed wrapping, corrected |
| python -B -m mypy src migrations tests | PASS / exit 0, **no issues in 80 source files**; initial FAIL / exit 1: six union-index diagnostics in new test, corrected with Mapping/tuple assertions. No Application Control error this turn, no policy/environment modification |
| Git/document/scope QA and architecture review | PASS / exit 0: same master/HEAD, empty index, ten prior paths, only four changed this turn, six protected file hashes and full Q2 assessment unchanged; UTF-8/16 plan + 4 current local links/fences/whitespace PASS, M2–M5 unchecked, owned test trees removed. R1 validator body unchanged; R2 scoped review finds no additional code defect; Q2 unresolved |
| Full runner/DB/Alembic/migrations and additional Q2 research/probes | SKIPPED by explicit R2 scope; none performed; Q2 PARTIALLY FEASIBLE / BLOCKED unchanged |

M1 acceptance remains PENDING and mandatory Q2 remains BLOCKED despite green
database-independent verification. No checkpoint completion/approval is inferred.

### Previous R1 targeted remediation results (historical), recorded 2026-10-09

All Python commands used `& .\.venv\Scripts\python.exe -B`; no dependency sync.
These results identify the remediated working tree, not HEAD alone. Native sources
were ephemeral stdin programs described in the Q2 assessment, not persistent files.

| Check / command | Current result |
| --- | --- |
| Pre-fix direct outcome reproduction | CONFIRMED: enabled-as-disabled accepted=true; mismatched-success accepted=true |
| Pre-fix pytest tests/unit/test_preprocessing_contracts.py -q --tb=short after regression additions | Expected RED / exit 1: **14 failed, 59 passed**; confirms defect before code fix |
| python -B -m pytest tests/unit/test_preprocessing_contracts.py tests/unit/test_workflow_schemas.py tests/unit/test_validation_evidence.py -q --tb=short | PASS / exit 0: **114 passed in 1.69s** |
| python -B -m pytest tests/unit tests/contract tests/architecture -q --tb=short --basetemp <fresh owned .m1-remediation-tests-*/pytest> | PASS / exit 0: **242 passed in 4.68s**; wrapper validates unique repo parent/prefix and removes only its owned tree; cleanup true |
| python -B -m ruff check src migrations tests | PASS / exit 0, All checks passed; initial targeted line-length finding corrected |
| python -B -m ruff format --check src migrations tests | PASS / exit 0, **80 files already formatted**; initial formatting/line-ending findings corrected on only two authorized code/test paths |
| python -B -m mypy src migrations tests (and initial targeted attempt) | **FAIL / exit 1, required verification BLOCKED**: ImportError importing mypy.main, DLL load failed, Application Control policy blocked file. Both attempts fail before checking source; no bypass/settings change, no fresh typing PASS |
| Native ctypes investigation | Initial two harness runs exit 1 with owned cleanup; corrected full probe and independent follow-up exit 0 / cleanup true. **PARTIAL evidence**, not production safety/durability verification; real symlink/junction checks SKIPPED due errors 1314/5 |
| Full verify.ps1, DB tests/connections, Alembic/migrations | SKIPPED by explicit instruction; no DB access, historical 312 full-suite PASS unchanged |
| Final Git/document QA | PASS / exit 0: UTF-8/no BOM, balanced fences, 16 plan / 4 handoff local links, living sections, M2–M5 PENDING/unchecked, tracked/cached and new-file whitespace. Same ten prior Git paths, only four changed this turn; six protected paths SHA-256 identical; master/HEAD/index unchanged; owned temporary trees absent. Git emits existing LF-to-CRLF conversion notices, not whitespace defects |

At the R1 handoff, required typing verification remained incomplete; older mypy
PASS could not verify that remediation. Current R2 mypy PASS is separate evidence
above. M1 remains unclosed/unapproved because Q2 and human acceptance are pending.

### Previous M1 executed results (historical), recorded 2026-10-09

| Check / exact command (existing virtualenv Python with -B) | Result |
| --- | --- |
| pytest focused contracts, old validation/workflow DTOs, contract + architecture groups | PASS / exit 0, 107 passed before final M1 factory/boundary edits; superseded by final subset below |
| python -B -m pytest tests/unit tests/contract tests/architecture -q --tb=short | FAIL / exit 1: 218 passed, 4 fixture setup errors in test_plugin_artifact_integrity due sandbox default temp-directory creation; no test assertion failed |
| Same full DB-independent subset with --basetemp <fresh owned repository .m1-tests-*/pytest> | PASS / exit 0, **222 passed in 3.78s** (final rerun after deterministic UUID/copied-command regression; earlier run 3.39s); Python wrapper created/validated unique parent, ran subprocess, removed only owned temporary tree; no DB tests or connection |
| python -B -m ruff check src migrations tests | PASS / exit 0, All checks passed (initial line length/import findings corrected) |
| python -B -m ruff format --check src migrations tests | PASS / exit 0, **80 files already formatted** (format-only findings corrected on authorized test paths) |
| python -B -m mypy src migrations tests | PASS / exit 0, **80 source files**, initial enum reexport/constructor typing findings corrected |
| Isolated filesystem probe | PARTIAL evidence / process exit 0 and cleanup confirmed; no-overwrite/file fsync usable, corrected finite visibility observation, metadata durability BLOCKED, junction/symlink fixture proof SKIPPED/limited |
| Full scripts/verify.ps1, PostgreSQL, Alembic current/check, migration operations | SKIPPED by explicit M1-only/no-database instruction; no access or schema change; historical 312 tests unchanged |
| Final Git/document QA | PASS / exit 0: UTF-8 without BOM, balanced fences, 16 plan / 4 current local links, required living sections, M2–M5 PENDING/unchecked, exact ten authorized changed paths, clean tracked/cached and new-file whitespace, unchanged master/HEAD and empty index |

Command prefix was `& .\.venv\Scripts\python.exe -B`, with no uv synchronization
or installation. Reruns were limited to corrected code/checks or sandbox fixture
handling. Final Git/document QA and scoped architecture review are recorded here at
handoff; green pure checks are not a complete checkpoint or human acceptance.

The following table preserves the **initial planning pass** evidence, before the
architecture-refinement edits. Its Alembic/runtime results are not newly executed
in this documentation-only refinement.

| Check / command | Initial planning result (historical for this refinement) |
| --- | --- |
| `git status --short`; `git diff --stat`; `git diff --cached --stat`; `git log -8 --oneline`; `git branch --show-current`; `git rev-parse HEAD` | PASS; clean startup, master, exact 1dda491 HEAD above |
| Migration file inspection (`rg` revision/down_revision) | PASS; linear chain through e72a9c418b06, no preprocessing revision |
| `uv run --no-sync --no-cache alembic heads` | FAIL/exit 1; sandbox temporary interpreter-cache write denied, no database connection |
| `& .\.venv\Scripts\python.exe -B -m alembic heads` | PASS/exit 0; e72a9c418b06 (head), file-only inspection |
| `alembic current/check`, database tests/migration operations | SKIPPED; planning-only scope, no current exact target permission; live state unknown |
| Ruff/mypy/pytest/full standard runner | SKIPPED; no application change or implementation verification requested; historical 312-test PASS retained separately |
| Final documentation QA and Git inspection | PASS/exit 0; strict UTF-8 without BOM, all 16 plan/5 handoff local links resolve, required sections and five PENDING milestones present, no completed implementation boxes; staged/unstaged whitespace checks clean, index empty, HEAD unchanged, only the two authorized documentation paths differ |

Architecture-refinement checks, 2026-10-08:

| Check | Refinement result |
| --- | --- |
| Git startup status/HEAD/history and both diff stats | PASS; master at exact 1dda491 HEAD, only the two pre-existing planning documents differ; empty index |
| Design/code consistency inspection | PASS for documentation assessment; existing resolver needs the proposed Session-free boundary, existing output contract has references/optional hash/no bytes, no fabricated detailed interface approval |
| Initial documentation QA harness | FAIL/exit 1 at harness assertion: it incorrectly required no-index new-file diff to exit 0; Git returned ordinary difference exit 1 with no whitespace findings. Corrected the harness interpretation; no document defect or application test failure. |
| Final UTF-8/local-link/whitespace/status/milestone consistency and scope/index/HEAD review | PASS/exit 0; strict UTF-8 without BOM, balanced fences, 16 plan/5 handoff local links; six scoped accepted directions with date, five PENDING unchecked milestones, no stale pending-D1–D4 or locked-resolution sequence. Tracked and untracked-plan diffs reviewed, all whitespace checks clean; HEAD unchanged, empty index, only the two authorized documentation paths differ. |
| Application tests, standard runner, Alembic/database/migration operations, dependency changes | SKIPPED in this refinement; documentation-only scope, no new application verification or live database evidence |

Future implementation commands, from repository root, no dependency installation:

```powershell
uv run --no-sync pytest tests/unit tests/contract tests/architecture -q --tb=short
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy src migrations tests
```

The subset is database-independent partial evidence. Once its exact dedicated
development/test target is explicitly authorized and already migrated, execute
affected new integration tests by their M2/M4 paths and the full standard runner
in **Windows PowerShell 5.1**:

```powershell
& .\scripts\verify.ps1
```

Without target permission the runner deliberately rejects DB work; this is not
full verification. With the operator's confirmed exact target, use
`-DevelopmentTestDatabaseTarget 'host:port/database'` (replace with that authorized
identity; the historical localhost:55432/ai_lifecycle value is not permission).
Follow [.agent/PLANS.md](../../.agent/PLANS.md) configuration safety, migration
agreement and exit-code gates. Target must have development/test APP_ENV, supported
loopback/driver/configuration; do not provision/reset/migrate it to make runner pass.
The runner uses existing .venv/uv --no-sync, performs lint/format/mypy/full pytest,
Alembic heads/current/agreement/check and staged/unstaged whitespace checks.
Capture PASS/FAIL/SKIPPED, exit code, actual test counts and identified Git contents.
Disposable migration setup/rollback/cleanup is a separate explicitly authorized
procedure, not a side effect of standard verification. Cache restrictions may use
an existing approved workspace-local cache or be reported as blocked; no installs.

## Review and approval gates

Latest S1 gate 2026-10-12: M3-001 human-accepted planning DONE; M3-003 BLOCKED,
not technically ready. Required mypy environment blocker, failed guard-setup test
and Ruff findings open; independent technical/human S1 acceptance pending.
Protected architecture test unchanged; full runner excluded by specific grant.

Latest 2026-10-12 planning gate: M3 implementation plan ready for human review only;
no independent implementation review or plan acceptance claimed. Separate S1
authority and approved atomic mapping required before code; B/C NOT SATISFIED.

Current gate recorded 2026-10-12: M1/M2 APPROVED; Q2 Gate A ACCEPTED / APPROVED —
CONDITIONAL under the single canonical human decision. B/C NOT SATISFIED;
checkpoint IN_PROGRESS / NOT YET APPROVED; M3 BLOCKED pending separate authority.
No M3 planning starts. Earlier review/next-action prose below is historical and
superseded only in these expressly accepted scopes, not rewritten evidence.

Latest gate: corrected PostgreSQL preparation and M2-003–M2-006 checks PASS, scoped
agent architecture review PASS; human M2 acceptance remains pending. STOP at
M2-007 for separate exact disposable qualification authorization. No destructive
roundtrip or complete M2 verification/approval has occurred. Earlier gate records
below are historical and superseded only by the identified scoped results.

Latest gate status 2026-10-10: actual Decision A accepts setup; B formally accepts
identified M1; C authorizes offline M2 sequentially. Full M2 human acceptance is
still pending. M2-003 needs its separately named migrated PostgreSQL target and
operation scope. Q2/M3/M4/M5 and Git gates remain closed. The earlier review prose
below records earlier requests/conditions, superseded only in the A/B/C scopes.

Current scoped architecture review: **MAJOR R1 and MINOR R2 REMEDIATED**, with the
explicit **Q2 BLOCKER** preventing M3/dependent artifact execution, not M1 acceptance
or bounded M2 persistence eligibility. Dependency review supports the separation
under D3; this proposal remains pending human review.
The maintainer now supplies external M1 Pure Contracts technical review **PASS**;
formal human M1/Q2 acceptance is still PENDING. Final Q2 verdict C recommends
deferral under unchanged D1; it supplies no storage implementation approval.
Current R2 mypy PASS resolves the prior verification environment blocker without
security changes; its earlier failure remains historical. The prior DTO review's
claim of no MAJOR findings missed R1; its historical evidence is not current approval.
Dataset owns commands/evidence without reverse Workflow imports; Workflow consumes
public contracts and only adds compatible failure stages; Plugin Management owns
its detached verification basis. Existing resolver/Domain Contract/state graph/
validation coordinator, ORM and migration history remain unchanged. No other
MAJOR/MINOR code finding identified in this scoped remediation. Tests verify nested detachment, malformed
completion rejection, provenance, safe diagnostic shape and old reason payloads.
Runtime transaction/auth/concurrency/hash/durability guarantees remain acceptance
specifications for later stages, not claims about DTO behavior. This agent review
is not human approval and does not resolve Q2.
OBSERVATION: malformed historical config reporting through the future M4 public
boundary requires explicit review as recorded under R1; snapshots are unchanged.

1. Plan-planning approval, accepted D1–D4/A–B/Q1 and M1-only execution authority
   are supplied by the explicit maintainer M1 instruction, recorded 2026-10-09.
2. Human reviews this dependency refinement and formally accepts M1 Pure Contracts
   separately; external technical review PASS is not acceptance. Q2 need not close
   for these decisions. No M1 acceptance is recorded by this document edit.
3. After those decisions, a separate scoped M2 instruction may authorize Dataset
   persistence under the trusted-caller boundary. No such authority exists now.
   DB targets/tests/schema operations still need exact target/scope authorization.
4. Q2 remains a separate unresolved platform gate. Windows publication is DEFERRED;
   deployment OS/filesystem are UNDECIDED. Human approves a complete supported-target
   protocol or other explicit resolution before a separate M3 instruction. The
   previous proposed D1/security wording and Linux/ext4 recommendation remain
   historical, unapproved alternatives; neither is required for M1/M2 eligibility.
5. Necessary M2 persistence and M3 publication capabilities must be completed and
   verified before a separately authorized M4 integration; resolve its historical
   malformed-config reporting observation before choosing runtime behavior.
6. Any later database connection/test/upgrade requires exact target/scope permission
   under .agent/PLANS.md and database-migration-safety. None is granted here.
7. M5/full checkpoint verification/architecture/human acceptance follow runtime work;
   staging/commit/push require separately explicit authorization.

## Outcomes & Retrospective / final handoff

Current Phase 1A outcome 2026-10-12: manual Linux S1 typing workflow draft authored;
static YAML/security/docs/Git/protected-content QA PASS / exit 0; runtime NOT RUN.
Human review/delivery/execution decisions pending.
No runtime evidence or milestone advancement. M3-003 BLOCKED, M3-002 TODO,
B/C NOT SATISFIED; STOP at the exact human gate above. Earlier verification
outcomes below are historical and were not rerun in this authoring task.

Current remediation outcome 2026-10-12: test-only defect/format findings resolved; 190 pytest cases and Ruff PASS. Mypy INTERNAL ERROR / exit 1 prevents readiness; M3-003 BLOCKED. STOP for a human diagnostic/verification decision, no S2.

Prior S1 execution outcome (historical):

Current S1 outcome 2026-10-12: only approved pure source/unit files created;
M3-001 DONE, M3-003 BLOCKED, M3-002 TODO and S2–S8 PENDING. Scoped pytest/Ruff
failures and required mypy Application Control blocker recorded, no false
readiness or acceptance. M3 overall BLOCKED / NOT APPROVED; checkpoint IN_PROGRESS.
STOP for permitted existing mypy environment and bounded S1 remediation/reruns,
then independent technical/human review. No native/root/DB/environment/Git work.

Prior planning outcome (historical):

Current planning outcome 2026-10-12: M3-001 implementation plan ready for human
review under documentation-only grant. S1–S8 proposed/PENDING, canonical M3-001
BLOCKED/M3-002 TODO; M3 BLOCKED, no implementation. Q2 Gate A remains APPROVED —
CONDITIONAL; B/C NOT SATISFIED, deployment UNDECIDED, M1/M2 APPROVED and checkpoint
IN_PROGRESS. STOP for plan review and separate S1-only authority/canonical mapping.
No runtime, target qualification or other work follows; see planning section QA.

Prior Gate A acceptance outcome (historical):

Current outcome recorded 2026-10-12: actual human Gate A conditional architecture
acceptance dated 2026-10-11 recorded once, exact reviewed identities unchanged.
Q2-001/Q2-002/Q2-003 DONE; B/C NOT SATISFIED; deployment UNDECIDED, Windows
development retained. M1/M2 APPROVED; checkpoint IN_PROGRESS / NOT YET APPROVED.
M3 BLOCKED pending separate explicit implementation/task-scope authority and
applicable prerequisites. STOP; next maintainer decision is a separately bounded
grant or exact revision request. See current acceptance handoff for executed QA.

Prior C1–C4 outcome (historical):

Current C1–C4 outcome 2026-10-11: bounded evidence hardening delivered for review;
conditional ordering is coherent under explicit reviewed premises, with no critical
redesign finding. Q2-002 READY_FOR_REVIEW after documentation QA; Q2-003 may
consider Gate A only, not B/C certification or M3 authority. Q2/M3 BLOCKED,
M1/M2 APPROVED, checkpoint IN_PROGRESS. STOP for human review; no further work.

Prior detailed-design outcome (historical):

Current outcome 2026-10-11: Q2-001 DONE for actual human design direction;
Q2-002 detailed candidate design READY_FOR_REVIEW after documentation/Git QA PASS.
Native Linux/local ext4
is the primary design candidate, Windows development retained, deployment
UNDECIDED. Q2-003 unapproved; Q2/M3 BLOCKED. STOP for explicit Q2-003 review/
evidence direction; no implementation, runtime qualification or approval inferred.

Prior comparative-research outcome (historical):

Current outcome 2026-10-11: Q2-001 research deliverable COMPLETE / awaiting human
review; its platform-direction gate and Q2/M3 remain BLOCKED. Conditional Linux /
local ext4 design preference only; no selected OS/FS, approved protocol or new
runtime evidence. Q2-002/003 TODO and unstarted; M1/M2 APPROVED, checkpoint
IN_PROGRESS. STOP for one of the report's explicit human options. No implementation,
probe, database access or Git write occurred.

Prior M2 acceptance outcome (historical):

Current outcome 2026-10-11: M2 formally APPROVED, M2-008 DONE through the single
canonical human acceptance decision for unchanged M2-008 verified contents.
Documentation-only recording; no new runtime/DB evidence, source change or Git
write. Checkpoint 4.2B IN_PROGRESS / NOT YET APPROVED. STOP; Q2-001 requires a
separate human instruction, with M3 blocked and M4/M5 pending separate authority.

The prior verification handoff below is historical.

Historical outcome 2026-10-10: **M2 technically VERIFIED; M2-008 READY_FOR_REVIEW**.
Authorized runner line applied; actual standard runner all 11 checks PASS / exit 0,
full pytest 485 passed/1 expected skip (54.59s), architecture NONE retained, final
DB identity/revision/parity/zero residue PASS. Formal human M2 acceptance PENDING;
STOP. Only one runner line plus five execution documents changed in this repeat;
implementation/tests/migrations/accepted decisions/permanent config preserved.
No later task or Git write follows.

Initial M2-008 outcome below is historical, before the correction/repeat.

Initial M2-008 outcome 2026-10-10 (historical): **M2-008 BLOCKED**, M2-001–M2-007 DONE. Exact-target
preflight/audit PASS; mandatory runner FAIL 2 before test collection (Application
Control/os error 4551); separate full module suite 485 passed/1 expected skip,
independent architecture review NONE and final DB integrity PASS. M2 not VERIFIED
or APPROVED. Human review/authorization of the proposed single-line runner change,
successful required rerun, then separate formal M2 acceptance are next gates.
This verification turn changed only the five execution documents; source/tests,
runner, migrations, permanent config, accepted decisions and HEAD/index preserved.
No Q2/M3–M5, provisioning/migration/destructive database or Git write occurred.

Prior M2-007 outcome (historical): one newly owned disposable DB qualified
through A–D and conditionally dropped, absence verified. Nine historical rows and
old schema preserved; synthetic new evidence intentionally lost, no false restore.
290 offline tests, Ruff/mypy PASS; full runner intentionally gated FAIL 2 / DB
steps SKIPPED, not complete M2 verification. STOP before M2-008 for human review,
new instruction and exact verification-target scope, then formal M2 acceptance.
Both protected DBs unconnected this task; prior code/tests/revisions and permanent
config unchanged. No Q2/M3–M5, dependency/security or Git writes.
Prior dated outcomes follow as historical context.

M1 delivered pure typed preparation commands/snapshots/envelope/errors, compatible
Workflow preprocessing failure/outcome DTOs, detached plugin verification input,
exact Q1 convention, later behavioral acceptance cases and partial Q2 feasibility
evidence. MAJOR R1 and MINOR R2 are remediated with exact config/flag pinning and
consistent list/tuple structural comparison; current focused group **131 PASS**,
DB-independent subset **259 PASS**, Ruff lint/format and mypy **PASS** (80 files).
The prior Application Control failure is historical. External M1 Pure Contracts
technical review PASS is supplied by the maintainer, separately from formal
acceptance. Final Q2 review recommends **C — WINDOWS/NTFS REMAINS BLOCKED UNDER
CURRENT CONSTRAINTS**, retaining the earlier PARTIALLY FEASIBLE / BLOCKED status:
native directory flush works, but the complete new-parent/final-name durability
barrier remains unsupported by sufficiently specific documentation. Candidate A,
screened-out B, a 15-step blocked design, threat model, matrix and original human
question are retained as historical evidence. This 2026-10-10 refinement changes
only this plan/current.md, separating pure contracts/persistence from the unresolved
filesystem gate; no new test/probe/runtime evidence or implementation is claimed.
M1 technical work/review is complete; formal human acceptance remains PENDING
independently of Q2. M2/M4/M5 are PENDING, M3 BLOCKED by Q2; all are unauthorized.
Windows publication remains DEFERRED; deployment OS/filesystem remain UNDECIDED.
No ORM/repository/persistence service/migration/coordinator/plugin loading/store,
database/dependency/staging/commit work occurred in this refinement.

**Exact next action:** STOP for human review of this dependency proposal and formal
acceptance of M1 Pure Contracts. The next smallest separately authorizable work is
bounded M2 Dataset persistence, after those decisions. On a later explicit M2
instruction, reinspect Git, load checkpoint-implementation/database-migration-safety,
and first map the accepted M1 fields/status/envelope to the two Dataset-owned ORM
tables/constraints and snapshot adapters. Reuse M1 types; document the completion
precondition before implementing guarded services. Authoring the additive revision
and persistence tests requires that later scope; any DB execution requires exact
target/operation permission. Do not begin M3/M4 or infer file verification from M2
tests. Q2 platform design can be considered separately only when authorized; no
platform selection, additional probe, D1 downgrade or implicit M2 start follows.


Current resumption point (2026-10-11): **M2 APPROVED; M2-001–M2-008 DONE**.
No active execution authorized. Exact next task requiring separate human instruction:
Q2-001, scoped supported-platform publication-design direction, with verdict C and
Windows publication deferral retained. M3 BLOCKED by Q2; M4/M5 retain dependencies.
No DB connection/test, platform research/probe, later implementation or Git write.
Checkpoint 4.2B remains IN_PROGRESS / NOT YET APPROVED.
