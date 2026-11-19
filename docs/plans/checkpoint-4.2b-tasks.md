# Checkpoint 4.2B atomic taskboard

Recorded 2026-10-10 (session date, Asia/Bangkok). Canonical atomic task status under
the [4.2B ExecPlan](checkpoint-4.2b.md); use the [execution workflow](execution-workflow.md)
for transitions/resumption and [project roadmap](project-roadmap.md) for whole-system
coverage. Setup accepted by the maintainer on 2026-10-10 (Decision A below).
Task IDs are scoped to checkpoint 4.2B and
must never be renumbered or reused; append new IDs with a reason if scope changes.

## Current selection and milestone rollup

- Current P0 Rebaseline / WP-01 status (**2026-11-18**): **HD-01 — P0 Deadline Rebaseline** adopted ([ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md), [WP-01](../work-packages/product-4.2b/WP-01.md)). `LocalArtifactStore` (`M3-011`) and `M3-002` P0 local rollup are **READY_FOR_REVIEW**; `M3-005` (S3 Linux-native), Linux/ext4 qualification (Gates B/C), and Cloud Gates B/C are **DEFERRED / Future Work** (offline M3-003, M3-004, M3-006–M3-010 retained as R&D evidence). `M4-001` is **READY_FOR_REVIEW** (R1 Option 2 + `NOTE-M4-PLAN-03` closed). `M4-004` (`verify_capability_snapshot` + `SourcePreprocessingCoordinator` + `tests/integration/test_source_preprocessing.py`) is **IMPLEMENTED** and offline-verified (`ruff`, `mypy`, `alembic heads`, unit/contract/architecture suites PASS); live PostgreSQL integration execution (`M4-003` / `M5-001`) is **BLOCKED** at the `Database target safety` trust boundary pending explicit maintainer permission for a dedicated test DB target (e.g., `localhost:55432/ai_lifecycle_m2_test`). SECURITY HOLD ACTIVE.

- Current B04 selection: none. **M3-010 DONE** for the accepted F-B04-05 offline scope. **M3-009 DONE** for the accepted test-only scope.

- Current Cloud offline selection: no task selected. **M3-006 / O1 DONE**, **M3-007 / O2 DONE**, and **M3-008 DONE** for the [accepted test-only offline scope](#m3-008-human-acceptance). The dated entries below preserve prior lane history.

- Current selection (2026-11-08): No task selected. **M3-004 S2 DONE** and **WP-4.2B-02 closed for Category W/offline** under [human acceptance](#wp-42b-02-s2-human-acceptance--received-2026-11-08). M3-003 S1 DONE. Gate A APPROVED — CONDITIONAL.
- Last completed task: **M3-004 DONE**, offline synthetic eligibility and sequencing. M3-001 planning and M3-003 S1 remain DONE. M1/M2 APPROVED; checkpoint 4.2B IN_PROGRESS / NOT YET APPROVED.
- Next action: The [S3 plan and mapping are adopted](#wp-42b-03-s3-human-adoption--2026-11-08). M3-005 is TODO and unselected. Stop at the [next-grant checklist](checkpoint-4.2b-s3.md#next-grant-checklist). Implementation DoR INCOMPLETE. Gates B/C NOT SATISFIED. SECURITY HOLD ACTIVE.
- Historical S2 planning follow-up (2026-11-07): [WP-4.2B-02 proposal and conditional grant](#wp-42b-02--s2-planning-and-conditional-implementation-grant--received-2026-11-07) supersede the previous stop for planning only. No task selected for implementation while plan and mapping adoption are pending.
- Historical human adoption follow-up (2026-11-07): the [S2 plan and M3-004 mapping are adopted](#wp-42b-02-human-adoption--received-2026-11-07). M3-004 is READY_FOR_REVIEW. Stop for consolidated Antigravity Independent Review.
- Historical M2-007 disposable DB: ai_lifecycle_m2_migration_test (OID 25389 / owner 10) was qualified and conditionally dropped; absence verified then. No target creation/reuse or DB connection occurred in this acceptance task.
- Earlier M2-008 verification grant covered only existing ai_lifecycle_m2_test. This acceptance grants no new DB access; ai_lifecycle and the deleted migration target remain protected.
- Historical S1 verification (not rerun in Phase 1A): 190 pytest cases PASS / 0 in 0.93s; Ruff lint/format PASS / 0. Mandatory single mypy retry BLOCKED / exit 1 INTERNAL ERROR, no typing diagnostics. [Remediation and integrity evidence](checkpoint-4.2b.md#m3-003-test-only-remediation-and-verification--2026-10-12); historical failed run preserved below.

| Milestone / gate | Derived status; atomic task states below are authoritative |
| --- | --- |
| M1 Pure Contracts | APPROVED by Decision B for eight unchanged reviewed fingerprints; independent of Q2 |
| M2 Dataset Persistence | Formally APPROVED on 2026-10-11 for exact M2-008 verified contents; all M2-001–M2-008 DONE; no whole-checkpoint approval |
| Q2 Platform Decision | Gate A APPROVED — CONDITIONAL; Q2-001/002/003 DONE. Actual support/conformance unverified: Gates B/C NOT SATISFIED; Windows publication DEFERRED; deployment UNDECIDED |
| M3 ArtifactStore | **READY_FOR_REVIEW** (P0 local scope under HD-01); M3-001, M3-003, M3-004, M3-006–M3-010 DONE (offline R&D retained); **M3-011** (`LocalArtifactStore`) VERIFIED / READY_FOR_REVIEW; **M3-002** rollup READY_FOR_REVIEW; **M3-005** / Linux-ext4 Gates B–C / Cloud Gates B–C **DEFERRED / Future Work** |
| M4 Workflow Coordination | **IN_PROGRESS**; `M4-001` READY_FOR_REVIEW (R1 Option 2 + `NOTE-M4-PLAN-03` resolved); **M4-004** (`verify_capability_snapshot` + `SourcePreprocessingCoordinator`) IMPLEMENTED & offline-verified; `M4-002` / `M4-003` live PostgreSQL verification BLOCKED on explicit test DB target grant |
| M5 Verification/Handoff | **IN_PROGRESS / BLOCKED at DB target grant**; static checks, `alembic heads`, and DB-independent suites verified; `M5-001` (`verify.ps1 -DevelopmentTestDatabaseTarget`) & `M5-002` Human Acceptance pending explicit DB target permission |

## Authorization ledger and shared task constraints

### HD-01 — P0 Deadline Rebaseline and WP-01 execution — 2026-11-18

Source: direct maintainer instruction on **2026-11-18 (Asia/Bangkok)**:

> Tôi phê duyệt `HD-01 — P0 Deadline Rebaseline`. Cho P0/Đồ án 1: `LocalArtifactStore` là ArtifactStore chính thức; M3-005, Linux/ext4 qualification và Cloud Gates B/C chuyển sang `DEFERRED / Future Work`; giữ toàn bộ kết quả offline đã nghiệm thu làm R&D evidence; deadline 20/12/2026; code freeze không muộn hơn 15/12/2026. Canonicalize quyết định rebaseline này và thực hiện trọn `WP-01: Checkpoint 4.2B Closure & LocalArtifactStore Foundation`.

Canonically materialized in [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md), [WP-01](../work-packages/product-4.2b/WP-01.md), and the [Checkpoint 4.2B Report](../checkpoint-4.2b.md). Protected M1/S1/R&D baselines and all three frozen `checkpoint-4.2b.md` sections remain unchanged. Because `HD-01` did not name an explicit PostgreSQL test target under `.agent/PLANS.md`, implementation and all offline/static verification completed cleanly and execution stopped before PostgreSQL integration tests (`M4-003` / `M5-001`) at the `Database target safety` boundary. SECURITY HOLD ACTIVE.

### M3-010 Owner Policy Human Adoption

The maintainer adopts [Owner Policy Design Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-f-b04-05-owner-policy-design-2026-11-15-r01.md)
and NOTE-M3010-OWNER-01 through 05. [Adoption and Fresh P1](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-owner-policy-adoption-and-fresh-p1-handoff)
bind the two exact SYSTEM-owned profile roots and the unchanged private
role ownership and access requirements. M3-010 remains BLOCKED pending
real role results. The combined invocation is unspent. SECURITY HOLD ACTIVE.

### M3-010 Bootstrap Human Adoption

The maintainer adopts [Bootstrap Design Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-f-b04-05-bootstrap-design-2026-11-15-r01.md)
and NOTE-M3010-BOOTSTRAP-01 through 05. [Owner diagnostics](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-bootstrap-adoption-and-owner-diagnostics)
are prepared and tested locally. Fresh P1 remains BLOCKED pending the
real receipt and any required owner-policy amendment. The combined
verification invocation remains unspent. SECURITY HOLD ACTIVE.

### M3-010 Publisher Identity Human Adoption

The maintainer adopts [Publisher Identity Design Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-f-b04-05-publisher-identity-design-2026-11-15-r01.md)
for SID 1009 and NOTE-M3010-PUBID-01 through 05.
[Adoption and Fresh P1](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-publisher-sid-1009-adoption-and-post-restart-fresh-p1)
record the checked restoration and remaining real-role proofs. M3-010
is BLOCKED and unselected. The combined verification invocation remains
unspent. SECURITY HOLD ACTIVE.

### M3-010 Automatic Relay Human Adoption

The maintainer adopts [Independent Design Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-f-b04-05-autorelay-design-2026-11-14-r01.md)
and NOTE-M3010-AUTORELAY-01 through 05. [Adoption and Fresh P1](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-automatic-relay-adoption-and-fresh-p1-stop)
record r04 disposition and the Publisher Standard Account blocker.
Implementation and rehearsal remain BLOCKED and unselected. A new
effect-capable drill requires its own specific grant. The combined
verification invocation remains unspent. SECURITY HOLD ACTIVE.

### M3-010 r03 disposition and one fresh drill

The maintainer disposed r03 as `AMBIGUOUS_AFTER_SPENT`. Preserve its
journal, checkpoint and 20-byte reservation. At most one fresh offline
drill is granted within the adopted scope and with new identities,
spool and Witness key. [R04 relay preflight](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-r03-disposition-and-r04-relay-preflight)
records the operator gate. Use the remaining combined verification only
after r04 PASS. Stop at Independent Implementation Review or a mandatory
blocker. SECURITY HOLD ACTIVE.

### M3-010 Post-Witness-Exit design Human Adoption

The maintainer adopted [Dual-Path Readback and NOTE-M3010-VER-01–05](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-dual-path-readback-human-adoption-and-fresh-p1).
Fresh P1 passed. The final combined verification invocation remains unspent.

### M3-010 Witness Exit design Human Adoption

The maintainer adopted [Option A and all five review notes](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-witness-exit-adoption-and-binding-repair).
[Fresh P1 passed](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-witness-exit-fresh-p1-pass).
One combined verification invocation remains unspent.

### M3-010 Supervisor design Human Adoption

The maintainer adopted the [Supervisor design and five review notes](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-supervisor-adoption-and-fresh-p1-witness-stop)
with one hard deadline probe rerun and one combined affected/regression
run after candidate completion. [Fresh P1 passed](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-supervisor-fresh-p1-pass).
Stop at consolidated Independent Implementation Review or a mandatory blocker.

### M3-010 cancellation design Human Adoption

The maintainer adopted cloud-offline-f-b04-05-cancellation-design-2026-11-13-r01 and all five non-blocking notes.
[The adopted offline scope and fresh P1 record](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-cancellation-design-human-adoption-and-fresh-p1)
bind the process owner, verification notes and review-record blocker.
Execution remains BLOCKED and unselected pending fresh P1. SECURITY HOLD ACTIVE.

### M3-010 fence design Human Adoption

The maintainer adopted [Independent Design Review cloud-offline-f-b04-05-fence-design-2026-11-13-r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-f-b04-05-fence-design-2026-11-13-r01.md)
with NOTE-M3010-DES-01–04 and continued the existing offline Work Package
grant subject to fresh P1. [Adoption and fresh P1](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-fence-design-human-adoption-and-fresh-p1)
records the exact design and the unverified witness launcher. M3-010
remains BLOCKED and unselected. SECURITY HOLD ACTIVE.

### M3-010 PyPI input and spool authorization

The maintainer authorized fetching only the r01 registry/build inputs from
official PyPI into isolated scratch and approved the existing NTFS spool for
test use. Read-only identity discovery was authorized. See the
[resource verification](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-registry-inputs-verified-and-windows-witness-still-required).
The registry inputs passed offline verification. Fresh P1 remains BLOCKED
at the independent Windows witness and non-Core access test. SECURITY HOLD ACTIVE.

### M3-010 Human Adoption and conditional offline grant

The maintainer adopts F-B04-05 amendment r01 and its M3-010 mapping with
[Independent Plan Review cloud-offline-f-b04-05-amendment-plan-2026-11-12-r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-f-b04-05-amendment-plan-2026-11-12-r01.md),
**PASS WITH NON-BLOCKING NOTES**, NOTE-F05-PLAN-01–04, and the
[exact four archived subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-f-b04-05-amendment-plan-2026-11-12-r01.json).
The maintainer grants one offline Work Package after fresh P1 PASS, within
the exact optional dependency/build, two private Infrastructure modules,
three test paths and evidence/navigation limits of the
[adopted plan](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-human-adoption-and-fresh-p1).
The grant carries one affected rerun after an ordinary correction and a stop
at one Independent Implementation Review or a mandatory blocker. Registry
access and Windows security changes require their own authority.

M3-010 is registered and **BLOCKED** at fresh P1. Execution is unselected.
No implementation or product verification began. SECURITY HOLD ACTIVE.

### F-B04-05 Windows offline amendment proposal

Historical review-time proposal. The adoption above records the current grant.

The maintainer requested planning and permitted local checks for a Windows
candidate. The [r01 amendment](checkpoint-4.2b-cloud-b04-05-amendment.md)
proposes an offline sequence exception for dependency/build admission, a
private transport and candidate-host proof. It requests a future bounded
execution grant. [Proposed M3-010](#proposed-m3-010--windows-offline-gcs-build-and-transport)
is unregistered and unselected pending Independent Plan Review and Human
Adoption. Fresh P1 requires approved offline registry inputs and the exact
Windows scratch and identities. No runtime or dependency grant is active.
M3-009 stays DONE, M3-002 stays TODO, and SECURITY HOLD ACTIVE.

### M3-009 human acceptance

The maintainer accepts [Independent Implementation Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-b04-prototype-impl-2026-11-12-r01.md),
**PASS WITH NON-BLOCKING NOTES** and NOTE-M3-009-01–04 for the
[exact four reviewed subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b04-prototype-impl-2026-11-12-r01.json)
and its bound scratch evidence. **M3-009 READY_FOR_REVIEW → DONE** for the
test-only F-B04-01–04 prototype. No task is selected in the B04 lane.
F-B04-05, real B04/B05, Cloud Gate B/C and M3-002 remain open.
Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

### M3-009 B04 offline amendment adoption

The maintainer adopts [Plan Re-review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-b04-amendment-plan-2026-11-12-r01.md), **PASS WITH NON-BLOCKING NOTES**,
zero blockers and NOTE-PLAN-B04-01–03, for the [exact four archived subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b04-amendment-plan-2026-11-12-r01.json).
The accepted r02 mapping registers M3-009 and selects it for fresh P1 under
the surviving conditional grant. The grant covers the adopted scratch
candidate only. SECURITY HOLD ACTIVE.

### B04 offline prototype — proposed admission ledger

The maintainer's conditional grant covers one test-only B04 package after
the [r02 amendment](checkpoint-4.2b-cloud-offline-amendment.md#proposed-b04-offline-only-work-package)
passes Plan Re-review, the exact revision and mapping are adopted, and
fresh P1 passes. [M3-009 mapping](#proposed-m3-009--b04-offline-prototype)
is proposed and unselected. No Human Adoption or implementation
transition has been recorded. SECURITY HOLD ACTIVE.

### Planning-only Human Adoption for M4-001

On 2026-11-12 (Asia/Bangkok), the maintainer adopted the M4-001 Planning-Only
Supplement and accepted [Independent Plan Review r01](../reviews/4.2b-M4-001/m4-001-planning-supplement-2026-11-12-r01.md),
**PASS WITH NON-BLOCKING NOTES**, and NOTE-M4-PLAN-01–04 for the
[exact four archived subjects](../review-snapshots/4.2b-M4-001/m4-001-planning-supplement-2026-11-12-r01.json).
The [adoption overlay](checkpoint-4.2b.md#m4-001--planning-only-supplement-adopted)
records R1 Option 2 as the preferred direction pending the final architecture
decision and carries forward the open NOTE-M4-PLAN-03 design items.

Planning adoption is closed. M4-001 is TODO and unselected with direct
dependencies M2-008 and M3-002. M3-002 is TODO and Product M3 remains
NOT APPROVED. Real-host B05 and Cloud Gates B/C remain NOT SATISFIED.
No implementation admission or task transition is authorized. SECURITY HOLD ACTIVE.

### Planning-only supplement scope for M4-001

On 2026-11-12 the maintainer requested the
[M4-001 Planning-Only Admission Supplement](checkpoint-4.2b.md#m4-001-planning-only-admission-supplement)
with offline Planning QA, governance verification and postflight. The
planning review subject is the additive change in this taskboard, the
checkpoint ExecPlan, [current handoff](../current.md#m4-001--planning-supplement-handoff)
and [derived stage pointer](../agent/current_stage.md#m4-001--planning-supplement-review-pending).
Stop at Independent Plan Review or a mandatory blocker. Human Adoption
is a separate gate. No task is selected. M4-001 stays TODO with M2-008 and
M3-002 as direct dependencies. M3-002 stays TODO as the Product M3
acceptance gate. Implementation, cloud, DB, Git recording and publication
are outside the grant. SECURITY HOLD ACTIVE.

### M3-008 human acceptance

The maintainer accepts [Antigravity Independent Implementation Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-b05-fixture-impl-2026-11-10-r01.md),
**PASS WITH NON-BLOCKING NOTES**, and NOTE-M3-008-01–04 for the [exact six
reviewed subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b05-fixture-impl-2026-11-10-r01.json). Before recording acceptance, the live subject bytes
matched the retained payloads and Governance passed with the reviewed Git index.

**M3-008 READY_FOR_REVIEW → DONE** for the admitted test-only offline fixture.
The notes retain the process-crash boundary, read-only recovery with conservative
reservation retention, independent supervisor oracle, and separation from
production and live qualification. No new fixture or Work Package is selected.
Real-host B05 and Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

### M3-008 human adoption and P1

The maintainer adopts the exact [B05 fixture plan review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-b05-fixture-plan-2026-11-10-r01.md),
its PASS WITH NON-BLOCKING NOTES verdict and NOTE-B05-01–04. The
[adopted supplement](checkpoint-4.2b-cloud-offline-amendment.md#b05-offline-fixture-admission-supplement)
reactivates the consolidated grant for M3-008 only. O2 is DONE. M3-008 is
admitted after separate P1 PASS. Stop at Antigravity Independent
Implementation Review or a mandatory blocker.

### M3-008 B05 fixture admission recovery and grant

The maintainer authorizes one planning recovery for the B05 offline fixture.
Register M3-008 as the test-only child with sole direct dependency M3-007.
The [admission supplement](checkpoint-4.2b-cloud-offline-amendment.md#b05-offline-fixture-admission-supplement)
is pending Independent Plan Review and Human Adoption. The earlier explicit
B05 implementation grant covers only the fixture under `tests/unit/`,
bounded Windows subprocess/temporary filesystem operations, scoped checks,
self-fix and handoff. It remains conditional on adoption and separate P1 PASS.
No new grant is needed when resuming within that adopted scope. Real B05
qualification remains a separate requirement on the exact GCS target and host.
No task selected. SECURITY HOLD ACTIVE.

### M3-007 / O2 human acceptance

The maintainer accepts [Antigravity Independent Implementation Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-o2-impl-2026-11-10-r01.md),
its **PASS WITH NON-BLOCKING NOTES** verdict and NOTE-O2-01–04 for the
[exact six archived subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-o2-impl-2026-11-10-r01.json).
M3-007 transitions READY_FOR_REVIEW → DONE for the synthetic offline scope
only. Carry forward the in-memory model limits, conservative reservations
pending reconciliation, private evidence outside Dataset and mandatory
Gate B/C. No Cloud offline task is selected. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

### M3-006 / O1 human acceptance

The maintainer accepts [Antigravity Independent Implementation Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-o1-impl-2026-11-10-r01.md),
**PASS WITH NON-BLOCKING NOTES** and NOTE-O1-01–04 for the
[exact six reviewed subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-o1-impl-2026-11-10-r01.json).
M3-006 transitions READY_FOR_REVIEW → DONE for offline C01–C02 only.
Carry forward the pure lexical trust boundary, Dataset local-only, mandatory
Gate B/C and O2 admission dependency. The accepted O1 source and tests remain
byte-pinned. The adopted consolidated grant survives for O2 after O1 closure
postflight and separate O2 P1 PASS. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

### Cloud Offline Amendment — human adoption and execution grant

The maintainer accepts [Antigravity Plan Review r02](../reviews/4.2b-cloud-artifactstore/cloud-offline-amendment-plan-2026-11-09-r02.md),
**PASS WITH NON-BLOCKING NOTES** and NOTE-AMEND-01–04, for the
[exact two reviewed subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-amendment-plan-2026-11-09-r02.json).
The maintainer adopts the [Cloud Offline Amendment](checkpoint-4.2b-cloud-offline-amendment.md)
and its ordering exception for offline O1 and O2 before GCS Gate B. This
maps O1 to **M3-006** and O2 to **M3-007**, the next unused M3 IDs.
The consolidated human grant authorizes those exact slices and scoped
offline verification, with separate P1 admission for each. O1 is the only
selected slice. O2 may be selected only after O1 Independent Implementation
Review, scoped human acceptance and O2 P1 PASS, within this same grant.
This adoption does not alter the Cloud Gate A review, full 20-row matrix,
ext4 evidence, or S1/S2/S3 scope. Cloud Gate B/C NOT SATISFIED. Product M3
NOT APPROVED. SECURITY HOLD ACTIVE.

### Cloud ArtifactStore MVP — human adoption and Gate A — 2026-11-08

The maintainer accepts [Independent Architecture Review r01](../reviews/4.2b-cloud-artifactstore/cloud-artifactstore-plan-2026-11-08-r01.md),
its **PASS WITH NON-BLOCKING NOTES** verdict and NOTE-ARCH-01–04 for the
[exact four archived subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-artifactstore-plan-2026-11-08-r01.json).
The maintainer adopts [ADR 0002](../adr/0002-artifactstore-cloud-mvp.md),
the [Cloud ExecPlan](checkpoint-4.2b-cloud-artifactstore.md) and the
[Cloud MVP Work Package breakdown](../work-packages/product-4.2b/artifactstore-cloud-mvp.md)
at that reviewed scope.

**Cloud Gate A APPROVED — CONDITIONAL** for GCS Standard `us-central1` as
the MVP target architecture, with AWS S3 as a separately qualified fallback
for new admissions only. The adopted scope includes the cloud-only D1/Q1
amendment and bounded operator recovery. The exact review archive controls
the adopted design. The existing ext4 Gate A and S1/S2/S3 decisions, statuses
and evidence retain their scope. The 32 MB/object cap, aggregate 4 GB storage
cap, request/egress budgets and 20 acceptance criteria are adopted as reviewed.

The [next package sequence](checkpoint-4.2b-cloud-artifactstore.md#next-package-sequence)
carries NOTE-ARCH-01–04 into qualification and conformance. Cloud Gate B/C
NOT SATISFIED. No canonical task or implementation selection is created by
this decision. This grant covers adoption recording and documentation QA.
Cloud access, provisioning, retention locking, credentials, implementation,
DB access, staging, commit, push and publication require separate authority.
Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

### WP-4.2B-03 S3 human adoption — 2026-11-08

The maintainer accepts [Independent Plan Review wp-4.2b-03-plan-2026-11-08-r02](../reviews/WP-4.2B-03/wp-4.2b-03-plan-2026-11-08-r02.md),
its **PASS WITH NON-BLOCKING NOTES** verdict and NOTE-PLAN-01–04 for the
[exact six archived planning subjects](../review-snapshots/WP-4.2B-03/wp-4.2b-03-plan-2026-11-08-r02.json).
The decision adopts the [Work Package Spec](../work-packages/product-4.2b/WP-4.2B-03.md),
[S3 ExecPlan](checkpoint-4.2b-s3.md) and [canonical M3-005 mapping](#m3-005--artifactstore-private-linux-native-primitives-s3).
It confirms the proposed `tests/native/` layout for Category L component
tests outside the integration DB fixtures.

This decision authorizes recording and handoff only. Implementation DoR
**INCOMPLETE**. M3-005 is unselected and awaits the separate grant and P1
admission described in the [checklist](checkpoint-4.2b-s3.md#next-grant-checklist).
M3-002 remains TODO. Gates B/C NOT SATISFIED. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

### WP-4.2B-03 S3 planning-only — 2026-11-08

The maintainer authorizes planning-only for ArtifactStore S3, Category L,
after Governance and 64/66 snapshot reconciliation. Author the
[Work Package Spec](../work-packages/product-4.2b/WP-4.2B-03.md) and
[ExecPlan](checkpoint-4.2b-s3.md), complete planning QA and stop at
Independent Plan Review. No S3 code, filesystem probes, Linux/DB connection,
repeat of A–D or S1/S2, Git stage/commit/push or publication.

**Proposed mapping for adoption.** `4.2B / M3-005 — ArtifactStore private
Linux native primitives (S3)` has one direct predecessor, **M3-004 S2 DONE**.
M3-003 S1 is transitive and M3-001 owns the accepted decomposition. M3-002
remains the TODO acceptance placeholder. The proposal does not register a
task, alter canonical dependencies or select implementation. Independent
Plan Review and Human Adoption precede any registration. An implementation
grant, exact native target/build authority and P1 admission are pending.
Product M3 NOT APPROVED. Gates B/C NOT SATISFIED. SECURITY HOLD ACTIVE.

### WP-4.2B-02 S2 human acceptance — received 2026-11-08

The maintainer accepted [Independent Review wp-4.2b-02-impl-2026-11-08-r02](../reviews/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.md),
**PASS WITH NON-BLOCKING NOTES**, and all four notes NOTE-IMPL-01–04 for the
[exact ten archived subjects](../review-snapshots/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.json).
The instruction authorizes recording and closure of M3-004 and WP-4.2B-02
only for Category W/offline. M3-004 is DONE and WP-4.2B-02 execution is closed
for that scope. See [closure and postflight](checkpoint-4.2b-s2.md#wp-42b-02-s2-human-acceptance--2026-11-08).
The separately preserved r01 implementation review and recovery journal
retain the historic Draft QA failure and the exact original capture.
Product M3 remains NOT APPROVED, M3-002 remains TODO, and Gates B/C remain
NOT SATISFIED. S3–S8, Git stage/commit/push, DB and publication are excluded.
SECURITY HOLD ACTIVE.

### WP-4.2B-02 human adoption — received 2026-11-07

The maintainer accepts [wp-4.2b-02-plan-2026-11-07-r01](../reviews/WP-4.2B-02/wp-4.2b-02-plan-2026-11-07-r01.md),
**PASS WITH NON-BLOCKING NOTES**, and NOTE-WP02-01–04. The decision adopts
the exact [archived seven-file planning subject](../review-snapshots/WP-4.2B-02/wp-4.2b-02-plan-2026-11-07-r01.json),
the [Work Package Spec](../work-packages/product-4.2b/WP-4.2B-02.md),
[S2 ExecPlan](checkpoint-4.2b-s2.md) and mapping to [M3-004](#m3-004--artifactstore-offline-eligibility-and-sequencing-seam-s2).
The earlier Category W grant survives for implementation and offline testing
only after P1 admission. This decision authorizes recording adoption, P1 and,
on PASS, continuous in-scope implementation, fixes and verification through
consolidated Independent Review at READY_FOR_REVIEW. The accepted review and
its archive are preserved. No S3–S8, Linux native, filesystem probe, DB, Git
stage/commit/push, or publication. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

### WP-4.2B-02 — S2 planning and conditional implementation grant — received 2026-11-07

The human conditionally approved WP-4.2B-02 for ArtifactStore S2, Category W/offline,
and expressly requested a Work Package spec, atomic mapping and ExecPlan.
Implementation, in-scope corrections, offline tests and an isolated candidate
when needed are authorized only after the mandatory plan and admission gates.
Stop for Antigravity consolidated Independent Review at implementation
READY_FOR_REVIEW, subject to the preceding Human Gate. No S3–S8, Linux native,
filesystem probe, DB, stage/commit/push or publication. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

**Mapping proposal for adoption.** [WP-4.2B-02](../work-packages/product-4.2b/WP-4.2B-02.md)
maps one prospective task, **4.2B / M3-004 — ArtifactStore offline eligibility
and sequencing seam (S2)**, with sole direct predecessor **M3-003 (S1 DONE)**.
M3-001 remains the accepted decomposition. M3-002 remains the TODO acceptance
rollup. The [S2 ExecPlan](checkpoint-4.2b-s2.md) defines scope, behavioral
invariants, acceptance, verification, review and completion for this one task.
The ID and dependency are proposed in this ledger. Register the atomic entry
only after scoped independent plan review and human mapping adoption. No task
state, dependency edge, or current selection is changed by this proposal.

### M3-003 S1 human acceptance — received 2026-11-07

The maintainer explicitly accepted
[Independent Review m3-003-s1-2026-11-07-r01](../reviews/4.2b-M3-003-S1/m3-003-s1-2026-11-07-r01.md),
its **PASS WITH NON-BLOCKING NOTES** verdict and all four notes
NOTE-S1-01–04, and authorized closure recording. Acceptance binds to the
[exact archived S1 review subject](../review-snapshots/4.2b-M3-003-S1/m3-003-s1-2026-11-07-r01.json)
at base `ed130e05f63c0e278f1f022c5aa1ae82c274adda`.
**M3-003 S1 DONE** and **WP-4.2B-M3-S1-UNBLOCK closed**. The accepted
scope is the existing S1 implementation, the Windows typing unblock and their
offline evidence. M3-002 remains TODO, Product M3 remains BLOCKED / NOT APPROVED,
and Gates B/C remain NOT SATISFIED. S2–S8, Git recording, DB and publication
remain outside the grant. SECURITY HOLD ACTIVE.

### WP-4.2B-M3-S1-UNBLOCK authorization — received 2026-11-07

The maintainer authorized reproducing and resolving the mandatory mypy failure
for M3-003 S1, a typing correction within S1 if required, and fresh offline
verification through READY_FOR_REVIEW. This grant covers an isolated candidate
for the QA input budget and retains the existing gate. It renews only this
bounded operation after the 2026-10-12 retry was spent. Independent Review is
the required stop, with separate human acceptance afterward. S2–S8, DB,
publication, Git recording and changes to orchestration A–D are excluded.
See the [admission and verification evidence](checkpoint-4.2b.md#wp-42b-m3-s1-unblock--2026-11-07).

### Phase 1A design acceptance — received 2026-10-16

Source: direct maintainer instruction in the current chat, received/recorded
2026-10-16 (Asia/Bangkok), following the read-only Phase 1A design review:

> Tôi phê duyệt thiết kế Phase 1A theo verdict trên. Ghi nhận phê duyệt này vào đúng canonical planning evidence. Không delivery, không remote, không push và không chạy CI.

Accepted scope: the Phase 1A workflow design reviewed as **PASS WITH NON-BLOCKING
NOTES**, at `main` / `d3d91fad9df67708d42dca65c01b9d938070db6d`, with clean
worktree/index. The exact `.github/workflows/ci.yml` raw-byte SHA-256 is
`2e4e3f955582f32b922384a49a26e5c95fefe75ac42af7c0437f3aedf563b2b1`.
The unchanged S1/config/lock identities remain those guarded by that workflow.
The review report is in this chat; no repository review record is created or
implied by this approval recording. See the [acceptance handoff](checkpoint-4.2b.md#phase-1a-design-acceptance--2026-10-16).

The accepted non-blocking observations remain explicit: PH1A-N1, the authoring
baseline is historical and future delivery must identify current contents;
PH1A-N2, Linux provisioning/sync/typing remain unexecuted and the old INTERNAL
ERROR cause is unverified; PH1A-N3, scoped `--follow-imports=skip` typing cannot
establish whole-project correctness, storage qualification or milestone acceptance.

This authorizes only bounded approval-evidence recording and corresponding
handoff/derived-pointer reconciliation. It grants no delivery, remote/repository
setup, push, CI/manual dispatch, staging/commit, dependency sync/install, product
implementation, DB/storage operations or release of **SECURITY HOLD ACTIVE**.
M3-003 remains BLOCKED; no Linux typing PASS, S1/M3 acceptance, S2–S8 authority,
Gate B/C satisfaction or checkpoint advancement follows.

### CI direction acceptance and Phase 1A authoring grant — received 2026-10-12

Source: direct maintainer attachment
4a8fa90b-bebf-446b-93bb-a5853b3a7619/Pasted text.txt, received/recorded
2026-10-12 (Asia/Bangkok). One combined canonical human decision:

> The maintainer ACCEPTS the long-term cross-platform CI architecture WITH CONDITIONS: Windows remains primary local development; Linux supplies typing/portable regression evidence; later Windows CI checks portable Windows behavior. Real storage durability and Linux/ext4 qualification stay separate from hosted CI. Windows/NTFS publication remains DEFERRED; deployment OS/filesystem UNDECIDED; accepted Q2 P0–P16/C1–C4 unchanged. The maintainer AUTHORIZES Phase 1A ONLY: author exactly one reviewable .github/workflows/ci.yml draft, one manual-only Linux S1 typing job, and narrowly update this taskboard, the active ExecPlan and docs/current.md. This grants no CI execution, dependency installation/sync, Git delivery or milestone advancement.

Required draft: ubuntu-24.04, Python 3.12.10, mypy 2.4.0 from unchanged uv.lock,
existing strict configuration, immutable upstream-verified action SHA pins and
specific uv version. workflow_dispatch only; contents: read; bounded timeout;
no shared dependency cache, external secrets, database, storage or other jobs.
Fail before mypy on absent/mismatched S1 raw SHA-256
`a9b270cce8407bc3dac4676720e79d80c6f5760333213c5b6cdbf5b3378bb573`;
log revision/digest; use a unique writable runner-temp cache and preserve scoped
--follow-imports=skip / --show-traceback and nonzero failure.

Read-only inventory/upstream identity checks, static YAML/security review and
documentation/Git QA authorized. No local pytest/Ruff/mypy/full runner, installs,
DB/root/native/publication/qualification/provisioning/security operations,
remote/repository setup, staging/commit/push or other Git writes. Source, tests,
configuration, existing decisions/evidence and execution-workflow.md protected;
roadmap only for actual derived-status inconsistency (none requires an edit).
No new canonical M3 task; M3-003 BLOCKED, M3-002 TODO, M1/M2 APPROVED,
Gate A conditional, B/C NOT SATISFIED and S2–S8 unauthorized unchanged.
STOP after [draft/static QA handoff](checkpoint-4.2b.md#phase-1a--linux-s1-typing-workflow-draft--2026-10-12)
for human review and separate delivery/execution decisions.

### M3-003 bounded test-only remediation grant — received 2026-10-12

Source: direct maintainer attachment
c468620c-48f6-4dc2-8998-07a9c973936a/Pasted text.txt, received/recorded
2026-10-12 (Asia/Bangkok). One test-only remediation/offline verification pass:
only tests/unit/test_artifact_store_references.py is editable Python; application
artifact_store.py and architecture tests READ/EXECUTE ONLY. Narrow evidence updates
permitted only in this taskboard, checkpoint-4.2b.md and docs/current.md; workflow,
roadmap and all unrelated files protected. Install the strict import hook last,
retain all guard/assertion semantics, and use installed Ruff only on that test.
One existing Python-module mypy retry permitted after read-only path/metadata
inspection; no further attempt or workaround if it fails. No S2–S8, acceptance,
DB/root/native/environment/dependency/security or Git-write authority.
The unresolved mandatory typing check keeps M3-003 BLOCKED while this explicitly
authorized bounded remediation runs; no eligibility or readiness is inferred.
[Executed remediation evidence](checkpoint-4.2b.md#m3-003-test-only-remediation-and-verification--2026-10-12)
records this exhausted pass; further action requires a human decision.

### M3-001 plan acceptance and S1-only implementation grant — received 2026-10-12

Source: direct maintainer attachment
7bb16c98-91da-4554-a590-9e74fd584339/Pasted text.txt, received/recorded
2026-10-12 (Asia/Bangkok). Canonical bounded human decision:

> 2026-10-12: Maintainer formally accepts the reviewed M3-001 ArtifactStore Implementation Plan, including its S1–S8 decomposition, subject to preserving the Q2 Gate A P0–P16/C1–C4 architecture, existing M1/M2 contracts, Windows-safe development boundaries, Gate B/C obligations, and separate authorization for each implementation slice. The maintainer additionally authorizes S1-only implementation and offline tests in the two explicitly named source/test files, together with the approved canonical M3-003 task mapping. No other M3 implementation, target qualification, database, artifact-root, environment or Git-write authority is granted.

Accepted plan: [M3-001 A–N and planning QA](checkpoint-4.2b.md#m3-001--artifactstore-implementation-plan-planning-only),
SHA-256 `4f19ec3a0a934abb2ff83b9e04501c31919342b98d9871efa1cfd63a08b0f6bf`, UTF-8 normalized LF from its level-two
heading through terminating blank lines immediately before Q2-003 Gate A acceptance
handoff. Verified unchanged against the preceding planning delivery; frozen as
historical accepted planning contents. The grant explicitly narrows the proposal's
three code/test paths to exactly two editable files:
src/ai_lifecycle/infrastructure/artifact_store.py and
tests/unit/test_artifact_store_references.py. Existing
tests/architecture/test_import_boundaries.py is READ/EXECUTE ONLY; any additional
S1 assertions belong in the new unit test. This explicit scope overrides that
proposal without rewriting the accepted plan.

M3-001 prerequisites Q2-003/M1-004 DONE. Planning coverage/QA and actual human
acceptance satisfy its decomposition gate; record BLOCKED -> TODO -> IN_PROGRESS
for reconciliation/documentation -> DONE only after documentation checks.
Append exactly one canonical M3-003 dependent on M3-001; existing dependencies
and IDs unchanged. M3-003 TODO -> IN_PROGRESS only after that confirmation,
then READY_FOR_REVIEW after scoped checks/self-review, never DONE by this grant.

Authorized checks: new S1 units, unchanged import-boundary architecture tests after
fixture/import inspection, Ruff on the two new files, mypy on the implementation,
documentation/Git/fingerprint QA. No full runner/suite, DB/native/storage tests,
root access, environment/dependency/configuration operations or Git writes.
No S2–S8/M4/M5 authority. M3-002 stays TODO; M3 overall unapproved and actual
publication BLOCKED by remaining B/C obligations. Gate A conditional, B/C NOT
SATISFIED, deployment UNDECIDED and M1/M2 APPROVED unchanged. STOP for independent
S1 technical/human review and acceptance or bounded remediation; no automatic S2.

### M3-001 planning-only grant — received 2026-10-12

Source: direct maintainer attachment
5e4acadc-4704-4d35-af60-50c090929233/Pasted text.txt, received and recorded
2026-10-12 (Asia/Bangkok). This replaces the interrupted, unexecuted planning
request; no implementation grant is inferred from either attachment.

> 2026-10-12: Maintainer authorizes M3-001 ArtifactStore implementation planning only, based on the formally accepted Q2 Gate A protocol. No source changes, target qualification, implementation, tests, environment operations, Git writes or automatic milestone advancement are authorized.

Only relevant existing ExecPlan/taskboard/current planning and handoff sections
may change; roadmap only for inconsistent derived state, workflow only for a
concrete inconsistency. Accepted P0–P16/C1–C4 identities and all prior grants,
implementation/evidence/ADRs remain frozen. No application/test/fixture/migration/
native adapter/prototype/configuration creation or edit; no root reads, probes,
DB/environment/install/container/security operations, new directories/ADRs/plans
or Git writes.

[Planning deliverable](checkpoint-4.2b.md#m3-001--artifactstore-implementation-plan-planning-only)
is ready for human review only after documentation QA. S1–S8 are proposed substeps,
not new canonical tasks or execution authority. M3-001 **BLOCKED**, M3-002 TODO,
M3 milestone BLOCKED; no implementation state transition. Q2-001/002/003 DONE,
Gate A APPROVED — CONDITIONAL, B/C NOT SATISFIED, M1/M2 APPROVED and checkpoint
4.2B IN_PROGRESS / NOT YET APPROVED unchanged. Windows retained; deployment
OS/filesystem UNDECIDED. Existing M3-002 requires approved appended atomic task
mapping before code; this grant neither creates those IDs nor bypasses that gate.
STOP after planning/documentation QA for separate explicit first-slice authority.

### Formal Q2-003 Gate A acceptance — recorded 2026-10-12

Source: direct human maintainer attachment
0ec86e12-e60e-49d7-a9e2-8c028a8fc456/Pasted text.txt. Decision date explicitly
specified by the maintainer: **2026-10-11**. Received and recorded in this session
on **2026-10-12** (Asia/Bangkok); no earlier receipt is inferred.

> On 2026-10-11, the human maintainer formally accepts Q2-003 Gate A — Conditional Publication Protocol Architecture, covering the reviewed native Linux/local ext4 candidate P0–P16 protocol and Q2-002 C1–C4 evidence-hardening appendix. Acceptance is strictly conditional on the documented D1 support envelope, directory/ancestor durability premises, storage assumptions, security threat model, failure boundaries, and future qualification/conformance gates.

**Gate A: ACCEPTED / APPROVED — CONDITIONAL**, for these exact reviewed sections
of [the ExecPlan](checkpoint-4.2b.md). Section fingerprints are SHA-256 of UTF-8
text normalized to LF, including the heading and terminating blank lines, ending
immediately before the next named level-two heading:

| Accepted section and end boundary | SHA-256 |
| --- | --- |
| [P0–P16 report](checkpoint-4.2b.md#q2-002-detailed-linuxext4-candidate-protocol--2026-10-11), ending before Q2-002 Evidence Hardening — C1–C4 | `e26f1218ca7e6da74bb564748c33b6c68db6f8b948e07ec1c0277f6dc1665ed7` |
| [C1–C4 appendix](checkpoint-4.2b.md#q2-002-evidence-hardening--c1c4), ending before Q2-001 comparative publication research — 2026-10-11 | `2cf9f6b9b095d77c88f6a4744af5a3c53d9d89e21c0d4a5ab3089b118093c49f` |

Acceptance retains D1–D4, A/B and Q1: Core-owned sealing and actual-byte SHA-256;
atomic no-overwrite publication; ordered file/directory/necessary ancestor
barriers; conditional Reach(P) → Reach(C) reasoning and durable root/restart
prerequisites; atomic visibility distinct from crash durability; fail-closed
acknowledgment, collision/ambiguous-error/orphan handling and transaction
boundaries; cooperative namespace security; and C1–C4 obligations. Existing
DOCUMENTED / INFERRED / PROPOSED / UNKNOWN / CONTRADICTED classifications stand.

**Gate B — Actual Target Qualification: NOT SATISFIED.** Actual OS/kernel/ext4
configuration, mount/root identity and ancestor reachability, storage stack,
flush/error propagation and operational trust remain unqualified. A filesystem
label or successful API call is insufficient. Until valid qualification, a future
backend must fail closed rather than acknowledge real D1-compliant publication.

**Gate C — Implementation Conformance: NOT SATISFIED.** Native syscall/ABI bindings,
errors/interruption/cancellation, real-byte SHA-256, no-overwrite/synchronization
ordering, namespace/concurrency, acknowledgment suppression and integration/
independent review evidence remain future obligations. Neither gate is PASS,
DONE, VERIFIED or APPROVED by this decision.

No actual Linux/ext4 instance, production OS/filesystem, root/storage target,
hardware flush honesty, Windows/NTFS backend, WSL2/Docker Desktop/VM equivalence,
native bindings, real-byte publication or end-to-end runtime D1 capability is
certified. Windows development retained; deployment OS/filesystem **UNDECIDED**.

Task criteria reconciliation: Q2-003's protocol/version/target/support
**assumptions** identify the fingerprinted P0–P16/C1–C4 design revision and its
conditional native Linux/local ext4 support envelope; its existing evidence
already assigns concrete version/target qualification to B and code conformance
to C. No actual deployment version is claimed. Gate A criteria are satisfied
without changing acceptance criteria or dependencies. Q2-002 READY_FOR_REVIEW →
DONE after this human review; Q2-003 TODO → IN_PROGRESS for authorized identity/
acceptance recording on 2026-10-12 → DONE after documentation QA. No retrospective
implementation or agent self-approval is claimed.

M1/M2 remain APPROVED; checkpoint 4.2B IN_PROGRESS / NOT YET APPROVED. Q2 conditional
design acceptance is resolved only; actual support/conformance remains unverified.
M3 remains BLOCKED pending a separate explicit human implementation/task-scope
grant, applicable existing prerequisites and adherence to B/C fail-closed
boundaries. No M3 planning, implementation, qualification, probe, test, DB or Git
write is authorized here. STOP after [documentation QA](checkpoint-4.2b.md#q2-003-gate-a-acceptance-handoff--recorded-2026-10-12).

### Q2-002 C1–C4 evidence-hardening grant — received 2026-10-11

Source: direct maintainer attachment
8177dd5a-0d0e-483a-8d0e-cecd07ee131a/Pasted text.txt, received 2026-10-11
(Asia/Bangkok). Canonical bounded authorization:

> 2026-10-11: Maintainer authorizes one architecture-only Q2-002 evidence-hardening pass for C1–C4, with no platform selection, runtime probes, application changes or Q2-003/M3 implementation authority.

Q2-002 READY_FOR_REVIEW -> IN_PROGRESS for this authorized revision/audit only,
then READY_FOR_REVIEW after C1–C4 delivery and documentation QA. This is not DONE
or design/platform approval; no critical architecture contradiction was found.
P0–P16 is the baseline; a required critical redesign must be reported and stopped
for human decision. Only relevant ExecPlan/taskboard/current Q2 portions may change;
roadmap only if derived Q2 status changes, workflow only for an actual inconsistency.
No implementation/tests/migrations/runner/config changes, artifact-root operations,
DB access, provisioning/install/security change, ADR or Git write. Earlier grants,
M1/M2 approval, D1–D4/A–B/Q1 and Windows verdict C remain intact. No automatic
next task. Return to review readiness only after completed C1–C4 deliverables and
documentation QA with no unresolved critical architecture contradiction.

### Q2-002 primary candidate design grant — received 2026-10-11

Source: direct maintainer attachment
4b384eed-75c6-4cdc-92f7-9ddbe5cfc81b/Pasted text.txt, received 2026-10-11
(Asia/Bangkok). Canonical bounded decision:

> 2026-10-11: Human approval to use native Linux/local ext4 as the primary Q2-002 design candidate, while retaining Windows development and leaving actual deployment OS/filesystem undecided. Architecture-only; no implementation, probes or production-platform approval.

This satisfies Q2-001's human design-direction acceptance criterion only.
Recorded gate transition: BLOCKED -> TODO after direction received -> IN_PROGRESS
for scope/evidence reconciliation -> DONE after direct instruction matched the
prior report and D1/Q1/exclusions. Q2-002 TODO -> IN_PROGRESS for detailed protocol,
sources, failure/crash/security/interface analysis and documentation QA, then
READY_FOR_REVIEW after delivery and QA PASS. This records review readiness only. No
production platform, complete publication design, Q2-003, M3 or ADR approved.
Windows/NTFS is deferred, not permanently rejected; WSL2/containers/VMs/shares
are separate qualification targets. No code/test/migration/runner/config changes,
artifact-root access, runtime experiment, provision/install/security change, DB
operation or Git write. Earlier grants/evidence and D1–D4/A–B/Q1 unchanged.

### Q2-001 comparative research grant — received 2026-10-11

Source: direct maintainer attachment
8f3d3e54-9eab-4182-81e2-4deb99f21761/Pasted text.txt, received 2026-10-11
(Asia/Bangkok). Exact bounded authorization:

> Maintainer-authorized Q2-001 architecture-only comparative research; no platform choice, implementation, runtime probes, or Q2-002/M3 authority.

Allows primary public-document research, existing interface/evidence inspection,
comparison and conditional recommendation in the existing ExecPlan, narrow derived
handoff edits and documentation/Git QA. No platform/design approval, ADR, artifact
root access, experiment, provisioning, code/test/migration/runner/config change,
DB access, installation, security change, later task or Git write. D1–D4/A–B/Q1
and all earlier accepted/technical evidence stay unchanged. Research deliverable
COMPLETE / awaiting human review: see [Q2-001 report](checkpoint-4.2b.md#q2-001-comparative-publication-research--2026-10-11).
Q2-001 still BLOCKED on actual human platform/design direction; Q2 BLOCKED and
M3 BLOCKED. Q2-002/003 TODO, M1/M2 APPROVED, checkpoint IN_PROGRESS. No approval
or selection is inferred from this grant or the conditional Linux/ext4 preference.

### Formal M2 acceptance — received 2026-10-11

Decision ID: **M2-ACCEPT-2026-10-11**. Source: direct human maintainer attachment
af04a108-e482-4a05-a078-3ca9da5f3acb/Pasted text.txt, received 2026-10-11
(Asia/Bangkok). This is the single new formal acceptance decision:

> The maintainer formally accepts M2 Dataset Persistence for the implementation contents technically verified by M2-008, with the accepted architectural boundaries and documented limitations unchanged.

Content identity reconciled before recording: every SHA-256 in the
[85-file source/migration/test manifest](checkpoint-4.2b.md#m2-008-identified-source-and-test-fingerprints)
matches current bytes; the successful repeat's current runner hash is
e0481218e66e43a0e25e03678eb1be184f2f50f942038bb65ecdbb59e20e4b56.
The old runner hash beside the initial manifest belongs to pre-correction history.
[Accepted M2-008 verification](checkpoint-4.2b.md#m2-008-authorized-runner-correction-and-repeat--2026-10-10):
all 11 standard checks PASS / exit 0; 485 passed, 1 expected destructive-migration
skip (54.59s); Ruff/mypy/Alembic/Git checks PASS, architecture findings NONE,
final exact test-target identity/revision/parity/zero residue PASS. These are
recorded 2026-10-10 results, not new database checks or a suite rerun today.

Apply M2-008 READY_FOR_REVIEW -> DONE and M2 VERIFIED -> APPROVED only for these
identified contents. M1 stays APPROVED; checkpoint 4.2B IN_PROGRESS / NOT YET
APPROVED. No approval of Q2/M3/M4/M5, new DB access or staging/commit/push.
D1 real-byte SHA-256/safe publication/crash durability, D2 lifecycle, D3 trusted
coordinator authorization/exact pins/Workflow-first locks/caller-owned transactions,
D4 immutable typed evidence and Q1 canonical staging/prepared references unchanged.
Q2 verdict C remains Windows/NTFS BLOCKED/DEFERRED; deployment OS/filesystem
UNDECIDED. Synthetic descriptors/database tests prove persistence/schema behavior,
not actual artifact bytes/durability or future end-to-end coordinator authorization;
those remain M3/M4 responsibilities. STOP; separate human instruction required.

### M2-008 runner correction and repeat verification — received 2026-10-10

Direct maintainer attachment 43271e22-7977-434c-802a-4c3c3742d735/Pasted text.txt:
"exactly ONE reviewed verification-runner correction", replacing the existing
pytest executable invocation with `uv run --no-sync python -m pytest -q --tb=short`.
Pre-edit runner SHA-256 must equal
6fc918a7190670155c1dd544b5487b1af03e995cfb715e540b1617e6f4ea1dbb;
exact original line and all protected source/test/migration fingerprints checked.
The independent uploaded-runner/ExecPlan review PASSED per maintainer; this is not
formal M2 acceptance. Verify uv resolves the existing project interpreter, repeat
fresh read-only identity/revision/parity and unchanged-fixture safety gates,
then the actual standard runner on existing localhost:55432/ai_lifecycle_m2_test
only. All previous exclusions remain: no protected DB connection, provisioning,
migration/destructive operations, dependency/security/permanent-config changes,
other source changes, Q2/M3–M5 or Git writes. All mandatory checks PASS permits
M2 VERIFIED/M2-008 READY_FOR_REVIEW, never DONE/APPROVED without subsequent human
acceptance. Startup master/full 1dda491, unchanged index, 22 existing dirty paths,
126 file fingerprints; previous 121 protected files unchanged before correction.
Repeat completed: all 11 standard checks PASS / exit 0, 485 passed/1 expected skip
in 54.59s, final exact identity/parity/zero residue PASS. M2-008 moved BLOCKED ->
TODO -> IN_PROGRESS -> READY_FOR_REVIEW; M2 technically VERIFIED, acceptance PENDING.

| Scope | Actual authority / acceptance record |
| --- | --- |
| Existing D1–D4/A–B/Q1 and M1 work | Maintainer instructions recorded in ExecPlan Decision Log, 2026-10-08/09; approved directions and bounded pure-contract/remediation work only |
| Current workflow setup | Maintainer attachment requesting repository-native execution management, followed by explicit continuation after interruption, 2026-10-10; these three new docs, current.md and minimal ExecPlan links/log only |
| Formal M1 acceptance | Decision B, maintainer attachment dbf6397d-f0fb-4f47-b5b5-e513fb46f338, received 2026-10-10; acceptance applies to all eight matching M1 fingerprints below |
| Dependency-refinement / setup human review | Decision A accepts the 2026-10-10 setup including its integration; Decision C explicitly adopts the existing M2 trusted-caller boundary |
| M2 implementation | Decision C: M2-001 through M2-008 authorized sequentially within accepted architecture, offline scope only; stop at the first mandatory missing DB verification/permission |
| Q2 design/probes, M3, M4, M5 implementation | NOT GRANTED; no platform selection, store, coordinator or Session-free verifier work |
| Dedicated M2 PostgreSQL preparation/tests | Attachment 9d6302b9-b398-460b-a9b1-45e996235f8c plus direct corrected-preflight resume, 2026-10-10; preparation and M2-003–M2-006 PASS on exact target below; no M2-007 or expanded scope |
| Disposable M2-007 verification | Attachment eebf139b-29d9-452f-952c-1c613f080c32, received 2026-10-10; one NEW ai_lifecycle_m2_migration_test, phases A–D and conditional cleanup only; both earlier DBs protected; STOP before M2-008 |
| Development DB access, unlisted DB operations, dependency/security changes, Git writes | NOT GRANTED; ai_lifecycle is protected, including connections; prior development-target permission is historical |

### Full M2-008 verification grant — received 2026-10-10

Source: direct maintainer attachment
7c56f2ea-d104-4c08-9cf1-57bc6b02c28e/Pasted text.txt.
Faithful excerpts: "full verification on the existing dedicated PostgreSQL test
database"; "localhost:55432/ai_lifecycle_m2_test"; "This instruction grants the
verification scope defined below. It does NOT constitute formal acceptance of M2";
"Do NOT mark M2-008 DONE or M2 APPROVED before receiving explicit human acceptance."

- Existing exact target only: postgresql+pg8000, localhost published 55432 ->
  PostgreSQL internal 5432, ai_lifecycle_m2_test, APP_ENV=test,
  single b62f4e9a730c revision/head; Compose ai-lifecycle-framework/db,
  postgres:17-alpine. Process-local overrides only, no credentials displayed.
- Permit read-only identity/schema/current/parity/actual row inventory before
  writes, full-suite fixture safety audit, then complete standard runner and
  affected M2 tests, owned UUID fixture insert/update/commit/rollback/concurrency
  and exact FK-safe owned cleanup, static checks and independent M2 review.
- STOP before full tests if any fixture/identity/contents/ownership uncertain.
  Destructive migration test opt-in and created-this-run proof variables absent.
- Protect ai_lifecycle from all connections, and never recreate/reuse the deleted
  ai_lifecycle_m2_migration_test. Read-only postgres maintenance solely if needed.
  No database create/drop/reset/downgrade/stamp/upgrade, permanent config/role/
  privilege/security/dependency/infrastructure changes, M1/old migration edits,
  Q2/M3–M5, platform selection or Git writes. Do not redo M2-007.
- If every technical criterion passes: M2 technically VERIFIED for fingerprints,
  M2-008 READY_FOR_REVIEW, formal human approval PENDING; otherwise BLOCKED.
  No self-approval or continuation into another milestone.

### Disposable M2-007 grant — received 2026-10-10

Source: direct maintainer attachment
eebf139b-29d9-452f-952c-1c613f080c32/Pasted text.txt.
Faithful excerpts: "creating and using ONE NEW disposable PostgreSQL database
named ai_lifecycle_m2_migration_test"; "Never connect to, modify, migrate,
downgrade, reset or delete either protected database"; "Before every destructive
database command, revalidate the exact target identity"; "STOP after M2-007.
Do not automatically begin M2-008."

- Exact existing instance: localhost:55432 -> internal 5432, Compose project
  ai-lifecycle-framework/service db, postgres:17-alpine, postgresql+pg8000,
  existing configured role without elevation.
- Read-only maintenance postgres identity/catalog checks first. Only after full
  successful preflight and target absence, create exactly that new DB once;
  record OID/ownership, confirm empty, use process-local settings only.
- Permit phases A–D: reviewed base->b62f4e9a730c; downgrade ONLY b62->e72a9c418b06;
  commit old-schema sentinels including separate valid/invalid Workflows/results;
  upgrade/preservation/parity; synthetic new evidence then same bounded roundtrip.
- Conditional DROP ONLY that newly owned DB after all required checks PASS,
  evidence durably recorded in ExecPlan, all rows test-owned, closed Sessions,
  unchanged OID/owner/identity and no unexpected connections; verify absence.
  Otherwise preserve it and STOP. No force/termination/elevation/substitution.
- Permits focused opt-in verification source and execution-document updates;
  forbids protected ai_lifecycle AND ai_lifecycle_m2_test connections, old revision/
  M1 edits, permanent config, roles/grants/extensions/infrastructure/dependencies/
  security/Git changes, M2-008 and Q2/M3–M5. Earlier broader test access is not
  active for this task. This is not human M2 acceptance.
- Fresh preflight PASS / exit 0: healthy exact Docker instance; normalized server
  address 172.19.0.2, PostgreSQL 170011, internal 5432, role OID 10 with creation
  capability; new target absent. Single b62 head/e72 predecessor, seven reviewed
  revisions, only expected create/drop table/index operations (op.f is naming).
  Baseline master/1dda49138d46a8722284f09bf9f3560de55fee68, empty index,
  21 prior dirty paths, 125 file fingerprints. Both protected connections: zero.

### Dedicated PostgreSQL grant — received 2026-10-10

**Resume instruction received 2026-10-10:** direct maintainer message explicitly
corrects the IP representation comparison, preserves the existing conditional grant
and authorizes continuation after a fully successful fresh preflight. Corrected
probe uses host(inet_server_addr()) plus Python ipaddress comparison, checks the
observed Docker address and internal port 5432 against published port 55432, and
retains every identity assertion. Fresh complete preflight PASS / exit 0: exact
Docker/config/maintenance identity, read-only mode, target absence, existing-role
creation privilege, seven reviewed additive revisions and single b62f4e9a730c head.
Conditional preparation then passed: newly created empty ai_lifecycle_m2_test now at b62f4e9a730c; Alembic current/check PASS. This adds no permission or architecture.
M2-003–M2-006 subsequently completed; next gate M2-007 is excluded. The earlier STOP evidence below is historical, not an outstanding resume gate.

Source: direct user attachment
`9d6302b9-b398-460b-a9b1-45e996235f8c/Pasted text.txt`.
Faithful bounded excerpts: "If ai_lifecycle_m2_test already exists, STOP."
"Authorize creating exactly ONE new logical PostgreSQL database";
"authorize targeted PostgreSQL integration testing for M2-003 through M2-006";
"If a required check fails or a new architectural issue is discovered, stop";
"Do not execute M2-007 under this instruction."

- Exact instance: localhost:55432, Compose project ai-lifecycle-framework, service
  db, postgres:17-alpine, driver postgresql+pg8000. Never connect to ai_lifecycle.
- Initial permission: read-only catalog inspection on postgres maintenance DB.
  Only after all identity/safety checks PASS and target absence is confirmed, create
  ai_lifecycle_m2_test once using the existing configured role without elevation.
  If it exists, creation fails, or any preflight fails, STOP; no reuse/reset/retry
  with elevated privileges. No alternative target or infrastructure is authorized.
- Only the newly created, identity-confirmed empty test DB may receive the reviewed
  existing forward migration chain to b62f4e9a730c, then current/parity checks.
  Configuration must be process-local; permanent .env/Compose unchanged.
- Then, only in that DB, permit selected M2-003–M2-006 tests: unique owned fixture
  inserts/updates, metadata reads, commit/rollback, multiple Sessions and deletion
  of explicitly identified owned rows in FK-safe order. Inspect setup/cleanup first.
- This target/task-bound permission persists across sessions. It adds no full-suite,
  development DB, M2-007 roundtrip, downgrade/stamp/drop/reset, role/grant/extension,
  container/volume, dependency/security/Git, Q2/M3–M5 or architectural authority.
- Initial result (historical, superseded by the successful resume above): maintenance-only query executed read-only; target absent. The
  one-off IP comparison failed on CIDR text, so STOP occurred before all writes.
  [Detailed preflight evidence](checkpoint-4.2b.md#postgresql-preflight-stop--2026-10-10).
  No target created, migrations/tests run or new task completed. Human review/resume
  is required before a corrected preflight; do not treat this grant as revoked or
  the failed preflight as a passed preparation gate.

### Maintainer decisions A–C — received 2026-10-10

Source: direct user attachment `dbf6397d-f0fb-4f47-b5b5-e513fb46f338/Pasted text.txt`
("Act as the implementation agent for ai-lifecycle-framework"). Faithful excerpts:

- A: "Accept the Repository Execution Workflow Setup reviewed on 2026-10-10",
  including the three execution documents and current/ExecPlan integration.
- B: "Formally accept Checkpoint 4.2B M1 Pure Contracts after R1/R2 remediation,
  for the reviewed implementation contents."
- C: "explicitly authorizes implementing Checkpoint 4.2B M2 Dataset Persistence
  tasks within their accepted architecture and approved non-database scope."
  "Database authorization is NOT included."

Before recording B, read-only SHA-256 comparison PASS / exit 0: all eight M1
source/test files match the setup fingerprint inventory below exactly. No unknown
contents are accepted; previous technical PASS evidence remains historical.
A identifies the five setup documents present at session startup; their startup
SHA-256 values are recorded in the ExecPlan. Subsequent living handoff changes are
execution evidence, not a claim that the maintainer reviewed new M2 code.

C permits Dataset models, one additive migration, snapshot adapters, repository/
service work and test authoring only in task order, with offline checks using the
existing environment. It persists across sessions; no per-task prompt is required.
It excludes every PostgreSQL connection/test/migration/schema/data operation,
ArtifactStore/filesystem publication, plugins/verifier/coordinator, M3–M5/Q2,
new infrastructure/dependencies, platform/security changes and Git writes.
Exact DB authority must be separately received; do not pass a blocked predecessor.

On actual human approval, append source/date, a faithful bounded excerpt, exact
scope/paths/task range, exclusions, target/operation permissions and accepted content
identity. Do not replace this ledger with a proposed approval. M2 authorization can
cover its bounded atomic tasks sequentially; a separate prompt per task is unnecessary.

All future tasks preserve module ownership, 4.2A behavior, exact pins, None versus {},
status/cardinality guards, independent requested/applied/output/descriptor maps,
reserved v1 envelope and immutable snapshots. Dataset commands are trusted internal,
flush-only and caller-owned; no new standalone user entry point. M3 D1 publication
must succeed before the future M4 caller requests completion. Descriptor validation
and synthetic persistence fixtures are never evidence of bytes/hash/durability.
No automatic retries, recovery, GC, distributed exactly-once or platform selection.

Every task may update this board, the ExecPlan evidence/living sections and current
pointer within its separately authorized documentation scope. Expected future test
paths below are proposals, not existing tests or executed commands. Commands below
are verification specifications unless linked to executed evidence. Initial setup
ran documentation/Git QA only; the current M2 session has separately authorized
offline checks recorded in the ExecPlan.
Use task statuses TODO/IN_PROGRESS/BLOCKED/READY_FOR_REVIEW/DONE as defined in the
workflow; milestone acceptance and commits are separate. DONE tasks below describe
technical scope only; their common formal milestone gate M1-004 is now satisfied
by actual Decision B, without expanding Q2/M3 authority.

M2 integration has an explicit resource precondition: an authorized dedicated test
target must already be at the new revision before M2-003 and later DB tests. The
human may prepare it, or separately authorize the agent's exact forward test-target
setup after M2-002 authors the revision; record that permission/result before the
first connection/test. No task silently bootstraps a DB. M2-007 is the later full
parity/preservation/disposable roundtrip qualification, not a circular prerequisite
to the first test-target upgrade. If setup authority is absent, affected tasks stay
BLOCKED; offline authoring alone never completes their integration criteria.

## M1 — Pure Contracts

### M1-001 — Pure preparation contracts and R1 consistency

- Objective: preserve typed contracts, immutable evidence, exact pins and correct enablement/config semantics.
- Dependencies: committed 4.2A and existing accepted D1–D4/A–B/Q1.
- Allowed scope: already authorized M1 DTO/error/compatibility code and regressions; no new execution authority.
- Expected files/components: dataset/preprocessing_contracts.py, workflow/preprocessing_contracts.py, workflow/schemas.py, dataset/errors.py, common/immutable_json.py, plugin_management/verification_contracts.py under src/ai_lifecycle; unit/architecture tests.
- Acceptance: None disables, {} enables; required flag/config/producer pins match; envelope/maps immutable and distinct; old payloads compatible; confirmed R1 corrected.
- Verification: historical focused preprocessing/Workflow/validation DTO pytest group; inspect ExecPlan R1 regressions and final R2 retained coverage, not merely file presence.
- Status: **DONE** — retrospective technical import during setup; formal M1 acceptance excluded.
- Evidence/results: ExecPlan R1 section records pre-fix 14 failed/59 passed, post-fix focused 114 and DB-independent 242 PASS; later R2 retained R1, maintainer reports external technical review PASS. Actual contracts/tests inspected in setup; no rerun.
- Blockers: none; historical technical scope retained and M1-004 formal gate satisfied by Decision B.
- Human approval required: original scoped work was authorized; Decision B now supplies formal M1 acceptance through M1-004 for identical contents.

### M1-002 — R2 structural JSON comparison and regressions

- Objective: remove list/tuple and bool/number comparison inconsistencies without altering R1/public meaning.
- Dependencies: M1-001.
- Allowed scope: historical narrow R2 helper/test remediation only; no further code changes authorized now.
- Expected files/components: workflow/preprocessing_contracts.py; tests/unit/test_preprocessing_contracts.py.
- Acceptance: recursive list/tuple arrays preserve order/scalar types, unsupported/nonfinite JSON rejected, no mutation; normal DTO freezing retained.
- Verification: historical direct reproductions plus focused tests and DB-independent subset; inspect helper and 17 recorded regression instances.
- Status: **DONE** — retrospective technical import, not newly executed work.
- Evidence/results: ExecPlan R2 records intentional RED 10 failed/80 passed; final focused 131 PASS and subset 259 PASS; actual helper/tests inspected and protected.
- Blockers: none for historical R2 technical scope.
- Human approval required: no new approval implied; external technical review PASS recorded, formal M1 gate remains M1-004.

### M1-003 — Technical verification/review evidence handoff

- Objective: retain auditable M1 regression/static/review evidence separate from formal acceptance.
- Dependencies: M1-001, M1-002.
- Allowed scope: review existing evidence and affected files; current setup does not authorize runtime reruns.
- Expected files/components: ExecPlan R2 verification table, M1 source/tests, current handoff.
- Acceptance: identify final R2 working contents, counts/exits/limitations and external technical review; distinguish DB-independent checks from 4.2A full suite.
- Verification: read recorded commands/results and actual contracts/test/diff contents; verify fingerprint inventory below; no previous PASS adopted without review.
- Status: **DONE** — retrospective record of existing technical evidence, not formal milestone completion.
- Evidence/results: recorded 2026-10-09 R2 subset 259 PASS in 3.34s; Ruff lint/format and mypy PASS, 80 files; external technical review PASS supplied by maintainer. Setup reviewed records/files, not rerun checks. Prior 312 full-suite tests belong to 4.2A.
- Blockers: none for this evidence task; rerun if relevant contents change; Q2 does not invalidate pure-contract evidence.
- Human approval required: task records supplied external review; it cannot substitute for M1-004 formal acceptance.

### M1-004 — Record formal human M1 acceptance

- Objective: close the human gate for the identified Pure Contracts scope, independently of Q2.
- Dependencies: M1-001, M1-002, M1-003; explicit human acceptance actually received.
- Allowed scope: record a real maintainer decision and content identity; no code, DB or implicit M2 grant.
- Expected files/components: authorization ledger, M1 acceptance evidence in ExecPlan, current pointer.
- Acceptance: explicit acceptance names M1 Pure Contracts/current contents, distinguishes technical PASS, and states any limitations; no invented reviewer/date.
- Verification: match direct human instruction to scope/fingerprints; confirm no material code change since reviewed evidence; document-only link/state QA.
- Status: **DONE**.
- Evidence/results: 2026-10-10 Decision B formally accepts identified M1 contents; all eight SHA-256 values match exactly (PASS / exit 0). BLOCKED → TODO → IN_PROGRESS → DONE; ledger/ExecPlan record actual source, date, limitations and content identity. No runtime rerun or Q2 acceptance inferred.
- Blockers: none; actual human gate satisfied for unchanged reviewed M1 contents.
- Human approval required: **YES**, this is the gate itself; Q2 closure is not required.

## M2 — Dataset Persistence (Decision C plus conditional dedicated PostgreSQL grant)

### M2-001 — Approve bounded M2 scope and execution permissions

- Objective: establish authority for persistence work without importing the Q2 blocker or bypassing D1.
- Dependencies: M1-004; human review of refined trusted-caller boundary/setup and explicit M2 instruction.
- Allowed scope: record task range, allowed files, required checks and separate DB permissions; no implementation before scope is granted.
- Expected files/components: ledger, M2 ExecPlan boundary/checklist and current handoff.
- Acceptance: identify permitted M2 tasks; exclude store/coordinator/endpoints/platform changes; distinguish revision/test authoring from DB execution; exact target/operations required before any connection.
- Verification: compare actual instruction with task/ExecPlan scope; list missing DB permissions rather than assume localhost is safe.
- Status: **DONE**.
- Evidence/results: 2026-10-10 scope review PASS: direct Decisions A/B/C establish all dependencies; ledger records bounded M2-001–M2-008 offline authority, unchanged D1/D3 trusted boundary and separate DB permissions. BLOCKED → TODO → IN_PROGRESS → DONE. No DB operation or later milestone authorized.
- Blockers: none for completed scope recording; separate conditional DB grant now exists above, but preparation remains blocked.
- Human approval required: **YES**; this task may record a single bounded milestone authorization covering subsequent eligible tasks.

### M2-002 — Dataset schema, additive revision and snapshot mapping

- Objective: define the two Dataset-owned entities coherently with existing M1 representations.
- Dependencies: M2-001.
- Allowed scope: author models/migration and offline schema tests; no migration execution or filesystem APIs.
- Expected files/components: dataset/models.py, dataset/__init__.py, dataset/preprocessing_snapshots.py; migrations/versions/b62f4e9a730c_create_preprocessing_tables.py; tests/unit/test_preprocessing_schema.py. No existing M1 contract/test file changed.
- Acceptance: exact UUID FKs/RESTRICT, unique Workflow/producer, constrained M1 status, UTC/JSONB, no duplicate provenance/result columns; complete v1 projection/serialization; no old revision edits.
- Verification: review revision/down_revision and compiled metadata/DDL parity offline; proposed focused schema pytest via existing Python; Ruff/mypy for affected contents. DB upgrade proof deferred to M2-007.
- Status: **DONE** — offline task only; no PostgreSQL verification/approval.
- Evidence/results: 2026-10-10 TODO → IN_PROGRESS → DONE. Added two Dataset-owned models, revision b62f4e9a730c after e72a9c418b06, public DTO exports and Dataset-local row projections. [Executed evidence and five content hashes](checkpoint-4.2b.md#m2-002-offline-evidence--2026-10-10): 31 new schema/projection cases PASS within 290 offline tests; Ruff lint/format and mypy PASS; actual revision SQL generated in memory matches ORM declarations. Final docs/scope QA PASS / exit 0: 10 allowed paths, 113 protected files, unchanged M1/Q1/Q2/accepted records/index, 67 local links and acyclic 22-task graph. Live DB parity/preservation remains unverified.
- Blockers: none for completed offline task; PostgreSQL execution/parity/preservation belongs to mandatory later tasks, not inferred from generated SQL.
- Human approval required: M2-001 scope approval; any new architectural deviation returns to maintainer; no new per-task prompt if covered.

### M2-003 — Exact queries, refreshed locks and immutable adapters

- Objective: query durable preparation evidence by exact IDs/producer with fresh lock reads.
- Dependencies: M2-002; authorized dedicated test target at the new revision for integration proof (shared resource precondition above).
- Allowed scope: Dataset repository/query APIs and snapshot adapters; no Workflow persistence imports or public user endpoint.
- Expected files/components: dataset/repository.py, service.py, __init__.py; proposed tests/integration/test_preprocessing_service.py.
- Acceptance: exact get/require/find semantics; absence distinct from corrupt evidence; producer/URI Workflow identity checked; recursively detached snapshots; reused Session state refreshed.
- Verification: targeted query/roundtrip/corruption/refresh integration cases with explicit DB permission; affected architecture tests and static checks. Mark BLOCKED if required DB checks cannot run.
- Status: **DONE**.
- Evidence/results: 2026-10-10 exact queries/paired snapshots/fresh locks implemented; 8 targeted PostgreSQL + 290 offline cases and Ruff/mypy PASS. [Identified contents and checks](checkpoint-4.2b.md#m2-003-executed-evidence--2026-10-10).
- Blockers: none
- Human approval required: M2-001 scope and exact DB permission; no independent approval invented for query implementation.

### M2-004 — Guarded creation, admission and failure commands

- Objective: persist legal operation transitions without weakening D2 or caller transaction ownership.
- Dependencies: M2-003.
- Allowed scope: Dataset command/guard logic and targeted tests; no Workflow orchestration, file/plugin work or automatic retry.
- Expected files/components: dataset/service.py, repository.py, owning guard if needed; reuse M1 PreprocessingStatus/errors; preprocessing service tests.
- Acceptance: CREATED creation, CREATED → RUNNING once, CREATED/RUNNING → FAILED with correct timestamps/error/no artifact; terminal/repeat conflicts; command revalidation; flush-only, no commit; caller Workflow-before-operation lock precondition documented.
- Verification: targeted transition/duplicate/stale Session/caller rollback tests on authorized PostgreSQL, static/boundary checks; no lease/exactly-once claim.
- Status: **DONE**.
- Evidence/results: 2026-10-10 guarded flush-only commands implemented; 29 targeted PostgreSQL cases and Ruff/mypy PASS. [Contents/checks](checkpoint-4.2b.md#m2-004-executed-evidence--2026-10-10).
- Blockers: none
- Human approval required: within M2-001 granted scope; human decision for any changed state/concurrency semantics.

### M2-005 — Atomic completion and independent metadata preservation

- Objective: persist one artifact plus SUCCEEDED/envelope together under the trusted-caller publication precondition.
- Dependencies: M2-004.
- Allowed scope: internal Dataset completion command and tests; no store calls, standalone completion endpoint, fake verification flag/token or altered M1 contract.
- Expected files/components: dataset/service.py/repository.py/adapters; preprocessing service regression tests.
- Acceptance: RUNNING only; exact operation/URI Workflow/producer; immutable final output; one artifact; separate requested/applied/output/descriptor metadata; flush-only atomic changes. API documents real D1 publication must have succeeded before future coordinator calls it.
- Verification: authorized DB atomicity/rollback/duplicate/envelope/corrupt-command tests; syntactic mismatches rejected. Synthetic descriptors explicitly prove DB behavior only; no on-disk/durability claim or synthetic production registration.
- Status: **DONE**.
- Evidence/results: 2026-10-10 atomic completion implemented; 37 targeted PostgreSQL cases and Ruff/mypy PASS. [Contents/checks](checkpoint-4.2b.md#m2-005-executed-evidence--2026-10-10).
- Blockers: none
- Human approval required: M2-001 scope/boundary approval; architecture deviation stops work.

### M2-006 — Persistence constraints and concurrency regression proof

- Objective: demonstrate service/DB invariants under duplicates, conflicting finalization and rollback.
- Dependencies: M2-005.
- Allowed scope: meaningful PostgreSQL service/concurrency regressions and minimal in-scope corrections; no new coordinator or storage simulation marketed as publication.
- Expected files/components: tests/integration/test_preprocessing_service.py; affected Dataset services only if authorized correction is needed.
- Acceptance: UNIQUE/FK SQLSTATE behavior, first final evidence preserved, failed/no artifact, no partial completion, refreshed locks and caller commit/rollback; prior records remain unchanged.
- Verification: existing Python pytest targeted integration file on exact permitted target; pure regression/static/boundary checks; record failures/skips and actual counts.
- Status: **DONE**.
- Evidence/results: 2026-10-10 PostgreSQL constraints/concurrency/preservation proof complete: 50 targeted + 290 offline cases, Ruff/mypy and final target revision/parity/owned-cleanup PASS. [Contents and all failures/reruns](checkpoint-4.2b.md#m2-006-executed-evidence--2026-10-10).
- Blockers: none
- Human approval required: exact test target and fixture mutation/cleanup scope; critical invariant failure stops for review.

### M2-007 — Migration parity, preservation and disposable roundtrip

- Objective: verify the additive schema without damaging prior lifecycle evidence.
- Dependencies: M2-002, M2-006; exact targets/operations approved separately.
- Allowed scope: only expressly approved migration verification; never old revision rewrite, shared-data downgrade/reset/stamp or automatic provisioning.
- Expected files/components: new revision/models; proposed tests/integration/test_preprocessing_migrations.py; ExecPlan preservation evidence.
- Acceptance: one new head, metadata parity, empty upgrade and prior e72a9c418b06 sentinel preservation; downgrade only new revision on owned disposable DB then re-upgrade; document loss of new preprocessing tables/evidence.
- Verification: authorized Alembic heads/current/check and explicit owned disposable upgrade/downgrade/re-upgrade procedure from ExecPlan. Target creation/cleanup and forward development upgrade require separate named operation authority; no generic destructive command is preapproved.
- Status: **DONE**.
- Evidence/results: 2026-10-10 BLOCKED -> TODO -> IN_PROGRESS -> DONE under task-specific grant. Full preflight/one-time creation PASS; OID 25389 / owner OID 10. Phases A–D PASS (1 scenario, 12.07s): nine old-schema rows/all fields/counts and schema unchanged, intentional synthetic new evidence loss verified, final b62 parity. 290 offline regressions, Ruff/mypy PASS; ordinary run safely SKIPPED. Conditional non-FORCE DROP PASS after durable evidence, unchanged identity/ownership/owned rows and zero connections; maintenance absence verified. See [detailed evidence](checkpoint-4.2b.md#m2-007-disposable-migration-qualification--2026-10-10). Full runner intentionally gated FAIL 2 / DB steps SKIPPED outside M2-008 scope; no full M2 verification/acceptance claim. Final documentation/Git/safeguard QA PASS: 120 protected files, accepted records and HEAD/index unchanged; exactly five docs plus one new test.
- Blockers: none within M2-007; historical stop was at M2-008 instruction/verification scope and later formal M2 acceptance. Those gates are now satisfied; no later execution authority follows.
- Human approval required: exact task/DB operations GRANTED by disposable ledger; cleanup conditions actually passed. No further task-specific approval required for DONE; separate milestone acceptance was PENDING then, now satisfied by M2-ACCEPT-2026-10-11.

### M2-008 — Persistence review, verification and milestone handoff

- Objective: close bounded M2 technical work and seek human acceptance while leaving M3 blocked.
- Dependencies: M2-006, M2-007.
- Allowed scope: in-scope verification/review/docs; no M3/M4 start or automatic Git writes.
- Expected files/components: Dataset diff/tests/new revision; taskboard, ExecPlan/current; future report only if authorized.
- Acceptance: required M2 checks PASS for identified contents, no unresolved critical ownership/atomicity/bypass finding; synthetic test limitations explicit; human M2 acceptance recorded before task DONE.
- Verification: architecture-review plus affected tests/static checks and standard verify.ps1 with exact permitted migrated target; skipped required checks prevent VERIFIED. The ordinary-run destructive M2-007 opt-in case must stay skipped, with historical qualification retained. Distinguish M2 acceptance from complete 4.2B.
- Status: **DONE**.
- Evidence/results: Historical 2026-10-10 authorized correction/repeat: BLOCKED -> TODO -> IN_PROGRESS -> READY_FOR_REVIEW. Pre-edit runner hash/original line matched; exactly one invocation changed to uv Python-module pytest. Existing .venv Python 3.12.10 confirmed. All source/tests/migrations/fixtures and accepted M1 contents unchanged since the complete prior review. Fresh read-only identity/b62 parity/empty-table checks and same 486-case, zero-connection collection audit PASS; destructive opt-in/proof absent. Actual corrected standard runner ALL 11 checks PASS / exit 0; full pytest 485 passed, 1 expected destructive-case skip, 0 failed in 54.59s. Post-run same OID 25246/owner 10/address/revision/parity, eight tables empty, zero other sessions. Prior independent architecture findings NONE retained for identical implementation; maintainer reports independent runner/ExecPlan review PASSED. [Latest evidence and runner fingerprint](checkpoint-4.2b.md#m2-008-authorized-runner-correction-and-repeat--2026-10-10). At that handoff M2 was VERIFIED and acceptance PENDING. On 2026-10-11 all 85 manifest hashes and successful-repeat runner hash rechecked PASS; [formal acceptance](#formal-m2-acceptance--received-2026-10-11) received for exactly those contents. READY_FOR_REVIEW -> DONE; M2 APPROVED. No tests/DB operations rerun.
- Blockers: none within accepted M2 scope; STOP at the separate Q2 design/authorization gate. M3 BLOCKED by Q2; M4/M5 pending dependencies and separate authority.
- Human approval required: SATISFIED for M2 by M2-ACCEPT-2026-10-11 only; Git writes, whole-checkpoint acceptance, Q2 and M3–M5 remain unapproved/unauthorized.


## Q2 — Separate platform architecture gate

### Q2-001 — Obtain a scoped supported-platform design decision

- Objective: obtain human direction for a supported publication design while preserving D1/Q1 and Windows deferral.
- Dependencies: existing Q2 verdict C/evidence; explicit human design direction, independent of M1/M2 acceptance.
- Allowed scope: comparative research and recording actual bounded human design direction under the Q2-001/Q2-002 grants; no production OS/FS selection, probes, provisioning, settings or D1 downgrade.
- Expected files/components: Q2 decision/boundary in ExecPlan and ledger.
- Acceptance: actual human instruction defines design target/assumptions or another explicit resolution, exclusions and whether any research/probe is authorized; retain unchanged prior evidence.
- Verification: document/source consistency, primary-source classification, instruction-to-scope and docs-only Git/fingerprint/link QA; no application/runtime/DB checks.
- Status: **DONE**.
- Evidence/results: [comparative report](checkpoint-4.2b.md#q2-001-comparative-publication-research--2026-10-11) complete; new direct maintainer decision authorizes native Linux/local ext4 as primary detailed-design candidate, retains Windows development and all exclusions. Acceptance satisfied only for direction; original research gate history preserved. No production selection or protocol approval.
- Blockers: none for scoped Q2-001 direction; Gate A now conditionally accepted, Gates B/C NOT SATISFIED and M3 authority still absent.
- Human approval required: SATISFIED for design direction by Q2-002 ledger grant only; no ADR or complete protocol approval.

### Q2-002 — Detailed native Linux/ext4 publication protocol design

- Objective: produce a complete protocol/support-boundary proposal for the chosen authorized target.
- Dependencies: Q2-001.
- Allowed scope: detailed architecture-only candidate protocol, support assumptions, authoritative evidence, crash/security/errors/interfaces and future acceptance criteria; no implementation, prototype, experiment, provisioning, production-platform choice or D1/Q1 change.
- Expected files/components: ExecPlan design/evidence; additional files only if separately authorized.
- Acceptance: exact staging/sealing/hash/no-overwrite/namespace-durability/error ordering and path/security assumptions justified; D1/Q1 unchanged; unsupported conditions fail closed.
- Verification: authoritative target API/FS documentation and explicit evidence classification; any probe requires new bounded authority and cannot itself prove crash guarantees.
- Status: **DONE**.
- Evidence/results: READY_FOR_REVIEW → DONE following actual human review dated 2026-10-11, recorded 2026-10-12 in the [canonical Gate A acceptance](#formal-q2-003-gate-a-acceptance--recorded-2026-10-12). Exact P0–P16/C1–C4 fingerprints retained. Prior design/hardening QA remains historical; current [acceptance QA](checkpoint-4.2b.md#q2-003-gate-a-acceptance-handoff--recorded-2026-10-12) is documentation-only.
- Blockers: None for scoped conditional architecture deliverable. Gate B actual target qualification and Gate C implementation conformance remain NOT SATISFIED; real publication is not certified.
- Human approval required: SATISFIED for reviewed conditional design by Q2-003 Gate A acceptance; M3 remains separately unauthorized.

### Q2-003 — Human acceptance of complete publication design

- Objective: resolve the architecture gate for a specifically supported implementation scope.
- Dependencies: Q2-002.
- Allowed scope: record actual design/support approval; no implicit M3 code/probes/DB authority.
- Expected files/components: ExecPlan Q2 acceptance and ledger/current pointer.
- Acceptance: explicit human approval identifies protocol/version/target/support assumptions satisfying D1/Q1; no evidence gap relabeled proven and no automatic platform switch.
- Verification: review approved contents and required proof against accepted invariants; resolve critical findings; document QA.
- Status: **DONE**.
- Evidence/results: Gate A Conditional Architecture Acceptance only; [canonical Gate A acceptance](#formal-q2-003-gate-a-acceptance--recorded-2026-10-12) identifies exact protocol revision and conditional native Linux/local ext4 support assumptions. TODO → IN_PROGRESS for authorized identity/acceptance recording on 2026-10-12 → DONE after [acceptance QA](checkpoint-4.2b.md#q2-003-gate-a-acceptance-handoff--recorded-2026-10-12). Human decision dated 2026-10-11; concrete target/version qualification remains Gate B, native/code conformance Gate C. Criteria and dependencies unchanged.
- Blockers: None for Gate A conditional architecture acceptance. Gates B/C NOT SATISFIED; M3 lacks separate explicit implementation/task-scope authority.
- Human approval required: SATISFIED for Gate A only by actual human decision in canonical ledger; no actual platform certification or M3 authority.

## M3–M5 — Scoped execution and remaining planning placeholders

### M3-001 — Authorize and decompose approved ArtifactStore design

- Objective: convert accepted Q2 design into small verifiable artifact tasks without inventing platform APIs now.
- Dependencies: Q2-003, M1-004; separate explicit M3 instruction.
- Allowed scope: TBD / REQUIRES PLANNING, design-to-task mapping only until granted.
- Expected files/components: ArtifactStore portion of ExecPlan/taskboard; planned infrastructure/artifact_store.py only after approved decomposition.
- Acceptance: concrete tasks cover actual bytes/SHA-256, Q1 refs, supported safe/durable publication, failure/orphan behavior and no DB transaction over I/O; no weakening D1.
- Verification: protocol/task coverage and architecture/document QA; no implementation in this placeholder.
- Status: **DONE**.
- Evidence/results: Actual 2026-10-12 human acceptance and approved M3-003 mapping recorded once in ledger. BLOCKED -> TODO -> IN_PROGRESS for reconciliation -> DONE after planning/prerequisite/documentation gate PASS / exit 0: frozen accepted plan/protocol/appendix, A–N/eight package/all 17 phase coverage, 23 ten-field tasks and M1-004/Q2-003 DONE confirmed; both Git whitespace checks exit 0. Decomposition only, no ArtifactStore implementation acceptance.
- Blockers: None for scoped approved planning/decomposition; S1 only authorized under M3-003. All other implementation slices lack authority, Gates B/C NOT SATISFIED and real publication BLOCKED; Windows publication DEFERRED.
- Human approval required: SATISFIED for reviewed plan/decomposition and M3-003 S1 mapping only, by canonical 2026-10-12 ledger. Other slices and final M3 acceptance remain separately unauthorized.

### M3-002 — ArtifactStore implementation and acceptance placeholder

- Objective: deliver reviewed artifact capabilities after concrete tasks are approved.
- Dependencies: M3-001.
- Allowed scope: P0 local scope under HD-01 ([ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md)) appends `M3-011` (`LocalArtifactStore`) and moves `M3-005`/Cloud Gates B-C to `DEFERRED / Future Work`.
- Expected files/components: `src/ai_lifecycle/infrastructure/local_artifact_store.py`, `src/ai_lifecycle/infrastructure/__init__.py`, `tests/unit/test_local_artifact_store.py`, `src/ai_lifecycle_plugins/preprocessing_demo/__init__.py`, `tests/contract/test_local_preprocessing_demo.py`.
- Acceptance: all active appended P0 tasks verified (`M3-003`, `M3-004`, `M3-006`–`M3-010` DONE; `M3-011` VERIFIED offline), real-byte hash/safety/local durability/failure evidence, and explicit M3 Human Acceptance; `M3-005` & Cloud Gates B/C deferred.
- Verification: offline unit, contract, architecture, Ruff, and strict mypy checks PASS; M3-002 is **DB-independent**.
- Status: **READY_FOR_REVIEW** (P0 LocalArtifactStore scope under HD-01; pending Independent Review and Human Acceptance).
- Evidence/results: `M3-011` offline unit/contract/architecture/static checks PASS; `artifact_store.py` (S1) preserved unchanged; `M3-005` deferred.
- Blockers: Independent Review and Human Acceptance of WP-01.
- Human approval required: **YES**, WP-01 Human Acceptance closes M3-002 for P0.

### M3-003 — Implement Pure Artifact Reference Validation and Typed Errors (S1)

- Objective: implement the accepted S1 pure Q1 canonical reference/assigned-identity boundary and minimal internal typed errors on Windows-compatible Python 3.12.
- Dependencies: M3-001.
- Allowed scope: S1 only; edit exactly src/ai_lifecycle/infrastructure/artifact_store.py and tests/unit/test_artifact_store_references.py plus authorized execution evidence. Existing architecture test READ/EXECUTE ONLY. No S2–S8/native/backend/filesystem/root/DB/config/plugin/DTO/public success API or unrelated edit.
- Expected files/components: two new approved source/unit files; canonical ledger and linked ExecPlan/current evidence. No migration or existing M1/M2 change.
- Acceptance: exact Q1 staging/prepared grammar, canonical UUID spelling without version restriction, complete expected-reference and producer/artifact identity equality, narrow typed errors, no forbidden imports/I/O/publication descriptor; mandatory scoped checks PASS and independent technical review. Human final acceptance separate.
- Verification: offline new unit tests plus protected import-boundary architecture tests, Ruff lint/format check on two new files, strict project mypy for implementation, documentation/Git/85 accepted Python/runner/frozen report integrity. No full verify.ps1, integration fixtures, DB/native/probes.
- Status: **DONE**.
- Evidence/results: [2026-11-07 offline evidence](checkpoint-4.2b.md#wp-42b-m3-s1-unblock--2026-11-07) resolves the cache-path crash. Strict scoped mypy, 190 tests, scoped Ruff and offline QA passed. [Consolidated Independent Review and human acceptance](#m3-003-s1-human-acceptance--received-2026-11-07) close S1 and its unblock package for the archived scope.
- Blockers: None for accepted S1. Gates B/C and later slices remain outside this closure.
- Human approval required: SATISFIED for the archived S1 subject, verdict and all four non-blocking notes. STOP at S1 closure; S2–S8 and Git recording require separate authority.

### M3-004 — ArtifactStore offline eligibility and sequencing seam (S2)

- Objective: demonstrate the synthetic P0 eligibility and call-order boundary on Windows.
- Dependencies: M3-003 (S1 DONE).
- Allowed scope: Category W only, under [WP-4.2B-02 human adoption](#wp-42b-02-human-adoption--received-2026-11-07) and its P1 admission. Private sibling and in-memory tests. S1 source/test and protected architecture tests read/execute only.
- Expected files/components: src/ai_lifecycle/infrastructure/_artifact_store_offline.py, tests/unit/test_artifact_store_platform.py, tests/unit/test_artifact_store_protocol.py and the approved execution documents.
- Acceptance: fail closed before callbacks for unsupported/incomplete/stale/contradictory evidence; exact call order and stop on fault; no runtime or official completion path. See the [adopted ExecPlan](checkpoint-4.2b-s2.md).
- Verification: approved offline scoped pytest, Ruff lint/format, project-strict mypy, cached/worktree whitespace, governance and exact-content preservation.
- Status: **DONE**.
- Evidence/results: [Offline implementation verification](checkpoint-4.2b-s2.md#implementation-verification-and-review-handoff) and [accepted consolidated Independent Review](../reviews/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.md) cover the same ten archived subjects. [S2 closure](checkpoint-4.2b-s2.md#wp-42b-02-s2-human-acceptance--2026-11-08) records the scope and postflight.
- Blockers: None for the accepted Category W task. Gates B/C still block real publication.
- Human approval required: SATISFIED for the exact r02 verdict, ten subjects and NOTE-IMPL-01–04 under the [maintainer decision](#wp-42b-02-s2-human-acceptance--received-2026-11-08).

### M3-005 — ArtifactStore private Linux native primitives (S3)

- Objective: provide private lazy Linux primitive bindings and explicit file-descriptor ownership for ArtifactStore S3.
- Dependencies: M3-004 (S2 DONE), with M3-003 as its transitive predecessor. M3-001 supplies the accepted decomposition.
- Allowed scope: planning adoption and handoff under the [human decision](#wp-42b-03-s3-human-adoption--2026-11-08). Future implementation is Category L and requires separate exact grants and P1 admission.
- Expected files/components: the [three adopted proposed source/test paths](checkpoint-4.2b-s3.md#scope-and-interfaces), including the DB-independent `tests/native/test_artifact_store_linux.py` path.
- Acceptance: component proof of C3-01–C3-10 on one reviewed ABI/build and disposable native Linux/local ext4 fixture, with independent native ABI/security review and explicit S3 acceptance.
- Verification: the [adopted verification route](checkpoint-4.2b-s3.md#verification) covers scoped offline/static and native component checks under separate authority.
- Status: **DEFERRED / Future Work** (under `HD-01 — P0 Deadline Rebaseline`, 2026-11-18; [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md)). Adopted S3 planning artifacts preserved unchanged.
- Evidence/results: the maintainer adopted the exact six-subject plan, r02 verdict and NOTE-PLAN-01–04; HD-01 explicitly deferred M3-005 and Linux-native ext4 qualification post-P0.
- Blockers: deferred out of P0 scope under HD-01.
- Human approval required: plan and mapping adoption satisfied. Separate implementation/native grants and later S3 acceptance remain required.

### M4-001 — Resolve reporting boundary and approve coordinator task design

- Objective: resolve malformed historical-config outcome handling and map approved capabilities to the existing Tx1/Tx2/Tx3 design.
- Dependencies: M2-008, M3-002 (P0 local scope unblocked by HD-01); HD-01 WP-01 grant.
- Allowed scope: [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md) and [WP-01](../work-packages/product-4.2b/WP-01.md) adopt R1 Option 2 (`PreprocessingInvalidConfigurationOutcome`) and close `NOTE-M4-PLAN-03`; map execution to appended `M4-004`.
- Expected files/components: ADR 0003, WP-01 specification, `M4-004` task mapping.
- Acceptance: R1 Option 2 anti-bypass contract, Tx1-Tx3 lock/session rules, `NOTE-M4-PLAN-03` failure classification, and verification plan specified cleanly.
- Verification: unit/contract/architecture/static checks PASS; PostgreSQL integration tests authored in `tests/integration/test_source_preprocessing.py`.
- Status: **READY_FOR_REVIEW** (materialized and verified under WP-01; pending Independent Review and Human Acceptance).
- Evidence/results: R1 Option 2 + `NOTE-M4-PLAN-03` materialized in ADR 0003, WP-01, and `workflow/preprocessing.py`.
- Blockers: WP-01 Independent Review and Human Acceptance.
- Human approval required: **YES**, bound to WP-01 Human Acceptance.

### M4-002 — Workflow integration implementation placeholder

- Objective: deliver the bounded optional stage coordinator without a full orchestrator.
- Dependencies: M4-001.
- Allowed scope: materialized through appended atomic task `M4-004`; this ID remains the M4 integration rollup placeholder.
- Expected files/components: `src/ai_lifecycle/workflow/preprocessing.py`, `src/ai_lifecycle/plugin_management/resolver.py` (`verify_capability_snapshot`), `tests/unit/test_source_preprocessing_coordinator.py`, `tests/integration/test_source_preprocessing.py`.
- Acceptance: disabled/true-success/technical-failure paths, owner/role/prerequisite/pins, acknowledged admission, no long transaction, no completion after failed/unsupported publication, no distributed exactly-once/retry claims.
- Verification: offline coordinator + snapshot-verifier tests PASS; live PostgreSQL integration tests in `tests/integration/test_source_preprocessing.py` awaiting explicit DB target grant.
- Status: **IN_PROGRESS** (`M4-004` implemented & offline verified; live DB execution pending).
- Evidence/results: see `M4-004` and `docs/verification-evidence/WP-01/`.
- Blockers: explicit PostgreSQL test target authorization (`-DevelopmentTestDatabaseTarget`) to execute `tests/integration/test_source_preprocessing.py`.
- Human approval required: WP-01 Human Acceptance after live DB verification and Independent Review.

### M4-003 — Coordinator technical review and human acceptance placeholder

- Objective: review integrated stage behavior and hand off a verified pipeline to M5.
- Dependencies: M4-002 (`M4-004`).
- Allowed scope: WP-01 terminal Independent Review and Human Acceptance after permitted verification.
- Expected files/components: M4 diff/tests and WP-01/ExecPlan/taskboard/current evidence.
- Acceptance: required stage checks (including authorized PostgreSQL integration) pass with no unresolved critical finding and explicit human acceptance.
- Verification: checkpoint-verification/architecture-review, approved targeted integration (`tests/integration/test_source_preprocessing.py`) and static checks.
- Status: **BLOCKED** (on explicit PostgreSQL test target permission for `test_source_preprocessing.py`).
- Evidence/results: offline static/unit/contract/architecture suites PASS; DB guard preflight confirmed fail-closed behavior.
- Blockers: explicit `-DevelopmentTestDatabaseTarget` grant.
- Human approval required: **YES**, WP-01 Human Acceptance.

### M5-001 — Full checkpoint verification and architecture review placeholder

- Objective: verify the completed preprocessing pipeline and preserve existing 4.2A behavior.
- Dependencies: M2-008, M3-002, M4-003; separate explicit DB target authorization for `verify.ps1`.
- Allowed scope: WP-01 verification, static/whitespace/governance checks, and `verify.ps1` once DB target is granted.
- Expected files/components: full affected source/tests, `docs/checkpoint-4.2b.md`, `docs/verification-evidence/WP-01/`.
- Acceptance: every 4.2B P0 DoD item has executed appropriate proof; full `verify.ps1 -DevelopmentTestDatabaseTarget ...` passes without required skips or critical findings.
- Verification: standard `verify.ps1` without target refused DB checks cleanly (exit 2); full DB-independent suite, Ruff, strict mypy across 124 files, `alembic heads`, whitespace policy gates, and `check_agent_state.py` executed.
- Status: **BLOCKED** (on explicit `-DevelopmentTestDatabaseTarget` authorization for `verify.ps1`).
- Evidence/results: see `docs/verification-evidence/WP-01/`.
- Blockers: explicit `-DevelopmentTestDatabaseTarget` authorization.
- Human approval required: DB target authorization and M5-002 Human Acceptance.

### M5-002 — Human checkpoint acceptance and final handoff placeholder

- Objective: obtain explicit 4.2B acceptance with accurate remaining risks and next checkpoint planning pointer.
- Dependencies: M5-001.
- Allowed scope: WP-01 closure, [Checkpoint 4.2B report](../checkpoint-4.2b.md), ExecPlan/taskboard/current and roadmap.
- Expected files/components: `docs/checkpoint-4.2b.md`, `docs/work-packages/product-4.2b/WP-01.md`, ExecPlan/taskboard/current/roadmap.
- Acceptance: actual human checkpoint decision recorded; remaining deferrals explicit; statuses agree; Git authorization remains separate.
- Verification: evidence-to-DoD review, document/link/Git QA, governance checker PASS, and explicit human decision after `M5-001`.
- Status: **TODO** (awaiting `M5-001` live DB pass, Independent Review, and Human Acceptance).
- Evidence/results: report `docs/checkpoint-4.2b.md` authored for review.
- Blockers: `M5-001` DB target verification and WP-01 Independent Review.
- Human approval required: **YES**, checkpoint acceptance; stage/commit/push remain separate even afterward.

## Evidence inventory, counts and setup handoff

There are **22 task IDs**: M1 4, M2 8, Q2 3, M3 2, M4 3, M5 2.
Initial state: 3 retrospective technical DONE, 4 BLOCKED, 15 TODO; none IN_PROGRESS
or READY_FOR_REVIEW. Future decomposition appends IDs and updates this count; never
erase the placeholder's original meaning or mark it DONE without its accepted scope.

Evidence detail: ExecPlan sections External MAJOR R1, MINOR R2, Previous R2
remediation verification, Current dependency review, Review/approval gates and
Outcomes. Dates/results remain original; workflow setup provides only documentation
and Git QA, not new runtime verification. New session must inspect affected files
and material changes before relying on these scoped historical results.

Current baseline fingerprints of eight protected uncommitted M1 code/test paths
are recorded below for cross-session identification; they are not new test results.

| Path | SHA-256 observed at setup startup |
| --- | --- |
| `src/ai_lifecycle/common/immutable_json.py` | `d464c68356d127c17af1df5844064adde6b20043fd6e7bbadfaae25b0ea7fbfd` |
| `src/ai_lifecycle/dataset/errors.py` | `7f160fdd0197999609af110cf5ce0c3171777b8a1545abde83eca201c0685146` |
| `src/ai_lifecycle/dataset/preprocessing_contracts.py` | `d2df1f1dac11fa1d6444e4d68080fca94b50d533be22e33b1c1ccd4f0deabe81` |
| `src/ai_lifecycle/plugin_management/verification_contracts.py` | `1b78671f4b1c89e8fb07ce59df66381bda07674e81184907ee262ce5ab1c2cd7` |
| `src/ai_lifecycle/workflow/preprocessing_contracts.py` | `9db04aed70263d140f03eac6ea6f331f4235a3f5729d2f7b73ca379f69ff5824` |
| `src/ai_lifecycle/workflow/schemas.py` | `c67e1fa4c331a6d615e9a6308b3e18c1efa2421bc2af833ad90ca60d28f80f00` |
| `tests/architecture/test_import_boundaries.py` | `4116d753c09666b3c7d1c5ca8e0ab1522e6b6476387ff663a93b0850d6af10f8` |
| `tests/unit/test_preprocessing_contracts.py` | `852c6ae8d2e3863cffa0f419fd4149c2c55405d51d3d33e5a67520ec6c6a6f77` |

Setup documentation/Git QA: **PASS / exit 0**, recorded in the
[workflow evidence](execution-workflow.md#setup-evidence-and-review-gate).
The setup result above is historical. Decision A accepts that setup; Decision B
accepts unchanged M1; Decision C permits bounded offline M2. Current state:
**6 DONE, 3 BLOCKED, 13 TODO**; none IN_PROGRESS or READY_FOR_REVIEW. M2-003 is the
first mandatory unresolved gate. M2-002 has offline evidence only; all database,
Q2/M3–M5 and Git permissions remain absent. STOP; resume at M2-003 after the
separate resource/permission condition is satisfied.

## Cloud offline atomic tasks

### M3-006 — Cloud reference compatibility offline O1

- Objective: parse version-pinned cloud prepared references and match trusted targets and identities.
- Requirements: adopted amendment O1, ADR 0002, NOTE-AMEND-01 and NOTE-AMEND-04, C01–C02 offline subset.
- Scope: `src/ai_lifecycle/common/artifact_reference.py` and `tests/unit/test_cloud_artifact_references.py`. Dataset stays local-only.
- Dependency: accepted Cloud Gate A and amendment, exact consolidated grant, and fresh O1 P1. Gate B applies to runtime integration.
- Acceptance: lossless canonical pins, no ambiguous aliases, exact trusted identity, local regressions and no credential/network effects.
- Verification: adopted scoped Ruff, strict mypy, unit/contract/architecture and Governance checks.
- Evidence: [O1 verification and handoff](checkpoint-4.2b-cloud-offline-amendment.md#o1-verification-and-review-handoff).
- Status: **DONE** after scoped human acceptance of the exact O1 implementation review.
- Stop: Antigravity Independent Implementation Review and separate scoped human acceptance before O2.

### M3-007 — GCS publication decision logic offline O2

- Objective: implement the adopted private synthetic GCS decision seam, including recovery and budget decisions.
- Requirements and scope: adopted amendment O2, NOTE-AMEND-02–04 and its two listed Infrastructure/unit paths.
- Dependency: M3-006 accepted, then separate O2 P1 PASS under the consolidated grant.
- Acceptance and verification: O2 synthetic acceptance and scoped verification in the adopted amendment. No official Dataset descriptor or provider effects.
- Status: **DONE** after scoped human acceptance of the exact O2 implementation review.
- Evidence and closure: [O2 human acceptance](#m3-007--o2-human-acceptance) and [O2 verification](checkpoint-4.2b-cloud-offline-amendment.md#o2-verification-and-review-handoff).

### M3-008 — B05 offline crash/restart fixture

- Objective: test fixture-local commit and fresh-process recovery without provider I/O.
- Requirements/scope: [test-only admission supplement](checkpoint-4.2b-cloud-offline-amendment.md#b05-offline-fixture-admission-supplement), with exact paths, oracle, barriers and resource limits.
- Dependency: accepted M3-007, Independent Plan Review and Human Adoption of the supplement, then separate P1 PASS under the existing [fixture grant](#m3-008-b05-fixture-admission-recovery-and-grant).
- Acceptance and verification: the supplement's crash matrix, bounded subprocess, offline checks and preservation evidence.
- Status: **DONE** after [Human Acceptance](#m3-008-human-acceptance) of the exact six reviewed subjects for the test-only offline scope.
- Closure: real-host B05 and Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

### Proposed M3-009 — B04 offline prototype

- **Proposed identity**: 4.2B / M3-009, B04 offline transport, durable arm/crash and reconciliation prototype for F-B04-01–04.
- **Proposed direct dependency**: M3-008 (DONE). M3-007/O2 and M3-006/O1 are DONE transitive prerequisites. Cloud Gate A is APPROVED — CONDITIONAL.
- **Proposed boundary and criteria**: one test-only scratch candidate under the [r02 DoR, acceptance, verification and evidence specification](checkpoint-4.2b-cloud-offline-amendment.md#proposed-b04-offline-only-work-package).
- **Registration**: proposal only, unregistered and unselected. Human Adoption of the reviewed revision may register the mapping. Fresh P1 and the surviving grant govern execution.
- **Closure**: consolidated Independent Implementation Review and scoped Human Acceptance before DONE. F-B04-05, real B04/B05, Gate B/C and M3-002 stay open.

### M3-009 — B04 offline transport, durable arm and reconciliation prototype

- Objective: close F-B04-01–04 for one isolated test-only candidate.
- Dependencies: M3-008 (DONE). M3-007/O2 and M3-006/O1 are transitive. Cloud Gate A APPROVED — CONDITIONAL.
- Requirements/scope: [adopted r02](checkpoint-4.2b-cloud-offline-amendment.md#proposed-b04-offline-only-work-package), exact scratch, pins and four handoff paths.
- Acceptance and verification: r02 finding matrix and executed verification. One consolidated Independent Implementation Review and separate Human Acceptance.
- Status: **DONE**.
- Selection: unselected after [Human Acceptance](#m3-009-human-acceptance).
- Evidence: [B04 handoff](../current.md#b04--m3-009-adoption-and-execution).
- Closure: F-B04-05, real B04/B05, Cloud Gate B/C and M3-002 remain open. SECURITY HOLD ACTIVE.

### Proposed M3-010 — Windows offline GCS build and transport

- **Proposed identity** is 4.2B / M3-010, one F-B04-05 Windows offline
  qualification candidate. This proposal reserves no task state or selection.
- **Direct prerequisite** is M3-009 DONE for its accepted test-only scope.
  O1, O2 and M3-008 are accepted transitive prerequisites. Cloud Gate A
  remains APPROVED — CONDITIONAL.
- **Scope and DoR** are in the [r01 amendment](checkpoint-4.2b-cloud-b04-05-amendment.md#proposed-mapping-and-readiness).
  It proposes four optional Windows pins, two private Infrastructure modules,
  three test paths and an exact offline spool/build verification boundary.
- **Admission and closure** require independent plan review, Human Adoption,
  a scoped execution grant and fresh P1, followed by one Independent
  Implementation Review and scoped Human Acceptance. Real Gate B/C,
  M3-002 and Product M3 acceptance stay open.

### M3-010 — Windows offline GCS build and transport

- Objective: one offline Windows qualification build with private GCS
  transport and candidate NTFS spool/fencing proof for F-B04-05.
- Requirements and scope: [adopted r01](checkpoint-4.2b-cloud-b04-05-amendment.md#m3-010-human-adoption-and-fresh-p1),
  [exact paths](checkpoint-4.2b-cloud-b04-05-amendment.md#exact-proposed-change-boundary),
  and NOTE-F05-PLAN-01–04.
- Direct task prerequisite: M3-009 DONE. O1, O2 and M3-008 are accepted
  transitively. Cloud Gate A remains APPROVED — CONDITIONAL.
- Authorization: [recorded human grant](#m3-010-human-adoption-and-conditional-offline-grant)
  is conditional on fresh P1. Independent Implementation Review and scoped
  Human Acceptance follow the exact verified offline candidate.
- Status: **DONE** under [scoped Human Acceptance](#m3-010-human-acceptance)
  for the reviewed F-B04-05 offline candidate. Preserve the reservations,
  drill evidence and consumed combined ledgers.
  M3-009 DONE, M3-002 TODO, Gate B/C unsatisfied and SECURITY HOLD ACTIVE.

### M3-010 Human Acceptance

On 2026-11-17, the maintainer accepted the M3-010 offline scope and directed
the transition **READY_FOR_REVIEW → DONE**. The
[Independent Implementation Review](../reviews/m3-010/m3-010-independent-implementation-review-2026-11-17-r01.md)
passed with non-blocking notes and binds the
[25 reviewed subjects](../review-snapshots/m3-010/m3-010-independent-implementation-review-2026-11-17-r01.json).
The [Human Acceptance receipt](../verification-evidence/M3-010/p01-final-qualification-r07/human-acceptance.json)
pins that review and the final r07 qualification. Cloud Gates B/C remain
unsatisfied and M3-002 stays TODO. SECURITY HOLD ACTIVE.

## P0 LocalArtifactStore & M4 Rebaseline Tasks (Appended under HD-01 — 2026-11-18)

### M3-011 — LocalArtifactStore P0 implementation and D1 local publication

- Objective: deliver `LocalArtifactStore` (`put`/`get`/`exists`/`verify` plus controlled preprocessing staging and sealed atomic publication) as the official P0 `ArtifactStore` without modifying protected S1 `artifact_store.py`.
- Dependencies: M3-001, M3-003 (S1 DONE), HD-01 / [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md).
- Allowed scope: `src/ai_lifecycle/infrastructure/local_artifact_store.py`, `src/ai_lifecycle/infrastructure/__init__.py`, `src/ai_lifecycle_plugins/preprocessing_demo/__init__.py`, `tests/unit/test_local_artifact_store.py`, `tests/contract/test_local_preprocessing_demo.py`, `tests/architecture/test_preprocessing_boundaries.py`.
- Acceptance: path confinement, symlink/junction rejection, `.seal.<uuid>.bin` copy + stability checks, actual SHA-256 verification, `os.fsync`, exclusive no-overwrite publish, reopen/rehash verification, deterministic local demo plugin contract pass, zero DB/persistence imports.
- Verification: `tests/unit/test_local_artifact_store.py`, `tests/contract/test_local_preprocessing_demo.py`, `tests/architecture/test_preprocessing_boundaries.py`, Ruff, and strict mypy PASS.
- Status: **READY_FOR_REVIEW** (VERIFIED offline; awaits WP-01 Independent Review and Human Acceptance).
- Evidence/results: see `docs/verification-evidence/WP-01/`.
- Blockers: WP-01 Independent Review and Human Acceptance.
- Human approval required: **YES**, bound to WP-01 Human Acceptance (closes M3-002 rollup for P0).

### M4-004 — Session-free plugin snapshot verifier and SourcePreprocessingCoordinator implementation

- Objective: implement Session-free `verify_capability_snapshot`, R1 Option 2 `PreprocessingInvalidConfigurationOutcome`, and `SourcePreprocessingCoordinator` across independent short `Tx1`/`Tx2`/`Tx3` transactions, plus unit and PostgreSQL integration suites.
- Dependencies: M2-008, M3-011 / M3-002 (P0 local scope), M4-001.
- Allowed scope: `src/ai_lifecycle/plugin_management/resolver.py`, `src/ai_lifecycle/plugin_management/__init__.py`, `src/ai_lifecycle/workflow/errors.py`, `src/ai_lifecycle/workflow/preprocessing.py`, `src/ai_lifecycle/workflow/__init__.py`, `tests/unit/test_plugin_snapshot_verification.py`, `tests/unit/test_source_preprocessing_coordinator.py`, `tests/architecture/test_preprocessing_boundaries.py`, `tests/integration/test_source_preprocessing.py`.
- Acceptance: Session-free verifier supports all 5 capabilities with entry revalidation; Tx1/Tx2/Tx3 enforce owner/role/pin/lock order and zero open transaction across staging/verifier/invocation/publication; R1 Option 2 anti-bypass verified; Tx3 rollback retains published orphan bytes; PostgreSQL integration tests pass under explicit target grant.
- Verification: offline unit/contract/architecture suites, Ruff, strict mypy PASS; live PostgreSQL execution of `tests/integration/test_source_preprocessing.py` awaits explicit `-DevelopmentTestDatabaseTarget` permission.
- Status: **IMPLEMENTED** (offline verified; live PostgreSQL integration **BLOCKED** at `Database target safety` trust boundary).
- Evidence/results: offline suites and static checks PASS; `db-guard-preflight.log` proved fail-closed DB guard; see `docs/verification-evidence/WP-01/`.
- Blockers: explicit PostgreSQL test target authorization (`-DevelopmentTestDatabaseTarget`) before executing `tests/integration/test_source_preprocessing.py`.
- Human approval required: explicit test DB target permission for live integration run, followed by WP-01 Independent Review and Human Acceptance.
