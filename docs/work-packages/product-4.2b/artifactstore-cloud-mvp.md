# Work Package breakdown — 4.2B cloud ArtifactStore MVP

**Proposed planning scope · 2026-11-08 (Asia/Bangkok).**
Independent Architecture Review pending. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

The labels below are local proposal labels. They allocate no canonical task ID,
replace no adopted Work Package, and confer no implementation admission.
Every future package requires a canonical mapping, scoped human grant,
all eight [Definition of Ready](../../agent/task_execution_contract.md#definition-of-ready)
elements, and P1 admission under
[Continuous Execution Governance](../../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary).
This proposal's exact authoring boundary is the ADR, ExecPlan, this breakdown
and a byte-preserving additive current handoff.

## Ordered packages and gate map

| Proposal label and owner | Objective and future scope | Prerequisites, acceptance evidence and stop |
| --- | --- | --- |
| **Cloud design** · architecture author and independent reviewer | ADR, parallel gate definitions, change-impact analysis, Work Package ordering and acceptance matrix. No code or resources. | Pre-edit baseline and Governance, docs QA and exact review subject. Stop at Independent Architecture Review. Human Gate A adoption and any canonical mapping are separate. |
| **GCS target qualification** · cloud operator and independent qualifier | Record exact project/bucket/region/class, IAM, exposure, retention, Versioning, lifecycle, SDK endpoint, identity, budget, spool, fence and restart evidence. Execute bounded target probes only on authorized resources. | Accepted cloud A plus exact read/setup/probe grants and separate lock grant if needed. Matrix B01–B06. Stop at Gate B review and human qualification. Reject mutable retention or an unverified target. |
| **Cloud reference compatibility** · Dataset and Infrastructure | Extend Dataset's existing canonical reference/producer guard and supported read resolution in a bounded scope. Preserve DTO shape, local grammar, S1/S2 files and historical evidence. No schema/backfill or public provider registry. | Accepted A, reviewed B for initial profile, approved exact mapping and code/offline check grants. Matrix C01–C02. Stop at independent implementation review and scoped acceptance before dependent publication work. |
| **GCS sealing, publication and recovery** · Infrastructure | Private Core spool, durable intent/fence and budget reservation, single conditional create, pin retention and full readback, sanitized failure and operator reconciliation. No plugin invocation, Dataset persistence, DB or Workflow changes. | Accepted compatibility package, current B, reviewed protocol and implementation/test grants. Matrix C03–C09 offline plus authorized provider tests. Stop at independent implementation review. |
| **GCS conformance and M3 handoff** · independent reviewer and maintainer | Bind reviewed code/build and qualified target to the complete executed matrix and retained sanitized receipts. Carry unresolved issues and exact limitations into handoff. | Reviewed implementation, valid B and authorized evidence. Matrix C10. Stop at independent Gate C verdict then explicit human M3 decision. Workflow integration, Git and publication have separate gates. |
| **S3 fallback** · cloud operator, Infrastructure and independent reviewer | Optional future S3 Standard profile, not on the GCS critical path. Implement and qualify only S3-specific provider behavior within the same safety contract and aggregate capacity envelope. Preserve pinned GCS reads and recovery. | Cloud A explicitly covers S3, common reference contract accepted, separately authorized S3 B and implementation/conformance work. Run applicable B/C rows on its exact target/build and B06/C09/C11 before independent Gate C and separate activation for new admissions. |

For each package, bind input grant, exact eligible target or paths, ordered
children, dependencies, retry/stop rules, and evidence location before edits.
Future implementation DoR is **INCOMPLETE**. Missing inputs include approved
cloud architecture/mapping, exact source and test scope, target/SDK/spool
identity, approved retention horizon, recovery and budget owners, limits and
separate operation grants. Stop on changed qualification or missing mandatory
evidence. Ordinary in-scope failure handling stays within the admitted package
and its retry budget. Keep decisions, blockers, current reviewed build and next
action in the [ExecPlan](../../plans/checkpoint-4.2b-cloud-artifactstore.md).
No grouped review crosses the A/B/C or human acceptance boundaries.

## Acceptance matrix

This matrix specifies evidence for future work. Only planning QA was executed.
Every mandatory row must pass for the named gate, exact provider and reviewed
contents. Skips and mocked-only cloud evidence cannot qualify a real target.
Test with bounded synthetic bytes and separately granted resource use. Separate
negative permission tests and any destructive probes from protected targets.

| ID / gate | Required check and observable pass evidence |
| --- | --- |
| **A01 / A** | ADR records GCS priority and operator-selected S3 fallback, separate cloud protocol, compatibility amendment and explicit ext4 coexistence. Reviewer checks both authority and preservation against canonical task/ADR records. |
| **A02 / A** | Trace each D1/Q1 obligation to a cloud design control or explicit approved amendment. Review immutable byte identity, trusted seal, conditional create, pin/readback, completion boundary, threat assumptions, and loss/rollback of the journal. No unbounded automatic retry or new Workflow state. |
| **A03 / A** | Document supported data class/location, retention horizon, minimum remaining lock interval, retained historical references, estimated storage growth/stop, 4 GB envelope and meter/recovery requirements. Independent findings resolved and human adopts exact scope. |
| **B01 / B** | Bind current attestation to exact provider, account/project, bucket, location, Standard class, approved authenticated endpoint route, SDK/build, host and operator. Missing, stale or mismatched identity, exposure, class or configuration blocks admission. |
| **B02 / B** | Review effective inherited and bucket-scoped IAM. Demonstrate workload create/pinned get, separate audit/recovery/admin access, and deny anonymous access, delete, metadata mutation, arbitrary listing and policy or retention updates. For S3 prove condition enforcement, correct version-read and retention permissions and denied delete-marker creation by workload. Retain sanitized policy/probe receipts. |
| **B03 / B** | Inspect Versioning, lock and exact retention expiry for test version, with separately authorized probes proving protected pinned version cannot be destructively deleted. Show alternate live view/noncurrent or delete marker cannot change pinned bytes. Verify actual target's locked controls, compatible soft-delete and no expiration rule affecting references. |
| **B04 / B** | Capture wire and response semantics for the selected client build: conditional create, conflict on existing live key, version-specific metadata and GET, positive full SHA-256/length. Confirm no resumable/session fallback, hidden retries or automatic cleanup. |
| **B05 / B** | Demonstrate authorized disposable spool/journal restart and single-writer fence, access isolation, stale/rollback rejection, monitor freshness and usable recovery lane. Bind owner, timeouts, retry/attempt/byte limits and incident runbook to exact target. |
| **B06 / B** | Record dated billing eligibility, location/egress route, relevant aggregate usage, all-versions inventory and request classification. Prove headroom and alerts, billable soft delete/retention accounting, and limited recovery budget. S3 includes separate explicit numeric limits and cost ceiling. |
| **C01 / C** | Unit/contract tests accept exact pins losslessly and reject malformed, duplicate, wrong-producer, wrong-bucket, unqualified or aliased refs. Historical local refs and accepted S1/S2 regressions pass. No migration/backfill. |
| **C02 / C** | Architecture and contract checks prove Core/Plugin isolation, Dataset-owned descriptor and persistence, Workflow-owned orchestration and unchanged states. Offline module imports and tests touch no DB, credentials or configured artifact root. Future M4 completion proof remains separately scoped. |
| **C03 / C** | Fixtures prove sealed snapshot independence, untrusted claimed digest handling, length and cap validation, durable intent before network, single active attempt per operation under concurrency and denial of unsupported profiles before I/O. |
| **C04 / C** | Wire and qualified tests prove GCS generation match-zero or S3 If-None-Match on every upload and one winning live create under concurrency. Noncurrent/delete-marker scenarios prove no reuse or adoption of an existing key. Malformed success, missing pin and policy drift produce no descriptor. |
| **C05 / C** | Pinned readback proves exact size and full SHA-256 over stored bytes. Inject same-length corruption, wrong version, metadata-only success, truncation, transformed bytes, transport interruption and retention failure. Every case withholds the descriptor. |
| **C06 / C** | Fault matrix covers loss before send, response lost after accepted write, timeout then 404/late commit, 409/412, access denial, two candidates, wrong marker and restart after pin/readback. No blind write or fallback. Only exact uniquely proven attempt with fresh pinned readback can recover, with reservation retained until resolution. |
| **C07 / C** | Simulate stale/lost journal, reservation and writer races, fenced restart, false headroom, unsupported region, exact 4 GB boundary and concurrent projected exceedance. Count each known version once and reserve potential ambiguous versions. No request/descriptor after a denied admission; no release from estimated expiration. |
| **C08 / C** | Exercise Class A/B, egress and recovery reserve depletion, late metrics, account drift, period rollover and limits during a stream. Stop further effects, keep uncertain reservations, alert and require verified headroom before resuming. Existing retained bytes survive. |
| **C09 / C** | Prove restart and operator recovery preserve provider/pin and referenced bytes through conflicts, outages and soft-delete incidents. Confirm orphan cleanup requires exact-version scope, retention expiry and proof of no references, and is outside routine writes. Any already committed result must match the original descriptor. |
| **C10 / C** | Run scoped Ruff, strict mypy, DB-independent unit/contract/architecture tests and authorized exact-target provider checks. Retain commands, exit results, build/target identity, sanitized logs, failures and limitations. Reconcile with repository verification policy before any later runner with DB effects. Independent conformance and separate human M3 decision required. |
| **C11 / C** | S3 profile passes tests with opaque VersionId, conditional PutObject and Compliance retain-until proof. Switch only new admissions by explicit operator action and retain the GCS reader and recovery path. Failure or cap exhaustion triggers no fallback traffic. |

## Evidence and next gate

[ExecPlan](../../plans/checkpoint-4.2b-cloud-artifactstore.md#outcomes--retrospective)
records the planning baseline and QA. The reviewer must bind the exact
planning files and the additive [handoff entry](../../current.md#cloud-artifactstore-mvp--planning-handoff--2026-11-08)
under the [independent review contract](../../agent/review_contract.md).
For later execution, retain receipts with the applicable review/verification
evidence only under its separate authority. Exclude credentials, request
authorization headers and storage content. The next action is
**Independent Architecture Review**.
