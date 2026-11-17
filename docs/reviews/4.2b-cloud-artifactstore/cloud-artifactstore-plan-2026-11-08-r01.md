# Independent Architecture Review: Cloud ArtifactStore MVP (ADR 0002, ExecPlan, and Work Package Breakdown)

- Review ID: `cloud-artifactstore-plan-2026-11-08-r01`
- Qualified task: `4.2B / M3-001 — Cloud ArtifactStore MVP (ADR 0002, ExecPlan, and Work Package breakdown)`
- Reviewer: `Antigravity independent AI assistant session (read-only architecture verification); distinct from author of ADR/ExecPlan/Work Package`
- Review observation: `2026-11-08T21:55:00+07:00 (Asia/Bangkok)`
- Recording authority: `Human Authorization in user prompt dated 2026-11-08 for Independent Architecture Review and review recording`
- Base revision: `ed130e05f63c0e278f1f022c5aa1ae82c274adda`
- Review-time raw index SHA-256: `8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96`
- Scope: Four planning documents. This record and its archive are excluded from the subject manifest. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

## Requirements and reviewed scope

Canonical task, ExecPlan, ADR, Work Package specification, and navigation evidence:
- [docs/adr/0002-artifactstore-cloud-mvp.md](../../adr/0002-artifactstore-cloud-mvp.md) (ADR 0002: Version-pinned cloud ArtifactStore for the 4.2B MVP).
- [docs/plans/checkpoint-4.2b-cloud-artifactstore.md](../../plans/checkpoint-4.2b-cloud-artifactstore.md) (ExecPlan: Checkpoint 4.2B cloud ArtifactStore MVP).
- [docs/work-packages/product-4.2b/artifactstore-cloud-mvp.md](../../work-packages/product-4.2b/artifactstore-cloud-mvp.md) (Work Package breakdown: 4.2B cloud ArtifactStore MVP).
- [docs/current.md](../../current.md#cloud-artifactstore-mvp--planning-handoff--2026-11-08) (Derived planning handoff entry).

Governing policies and architecture authorities:
- [Repository Entrypoint Instructions (AGENTS.md)](../../../AGENTS.md)
- [Planning Policy (.agent/PLANS.md)](../../../.agent/PLANS.md)
- [Task Execution Contract](../../agent/task_execution_contract.md)
- [Review Contract](../../agent/review_contract.md)
- [Architecture Review Skill](../../../.agents/skills/architecture-review/SKILL.md)
- [Continuous Execution Governance (GOV-CE-001 P1–P6)](../../agent/continuous_execution.md)
- [Operational Review Loop](../../agent/review_loop.md)
- [Review Storage Conventions](../../reviews/README.md)
- [Immutable Evidence Whitespace Policy](../../plans/immutable-evidence-whitespace.md)
- [Architecture Definition](../../architecture.md)
- [Module Interface Design](../../module-interface-design.md)
- [Domain Contract](../../domain-contract.md)
- [Workflow State Model](../../workflow-state-model.md)
- [Lifecycle Data Model](../../lifecycle-data-model.md)
- [Checkpoint 4.2B Plan & Taskboard](../../plans/checkpoint-4.2b.md)

Detailed Architecture Review Scope:

1. **Alignment with M3-001 Invariants and Scope Separation:**
   - In the accepted M3-001 planning decomposition, Core/Domain Contract separation, atomic completion, and evidence prerequisites (D1–D4, Q1) are strictly preserved.
   - D1: Trusted Core sealing, actual byte length, independent SHA-256 calculation, and exclusive atomic publication are upheld in the cloud protocol. Cloud provider guarantees (generation preconditions, object versioning, and retention locks) replace physical ext4 filesystem barriers exclusively within the proposed cloud route; ext4 Gate A and S1–S3 artifacts remain independent and untouched.
   - D2: Lifecycle states remain strictly `CREATED/RUNNING/SUCCEEDED/FAILED`. Ambiguous network effects or timeout exceptions are treated as internal unclassified execution conditions and sanitized technical failures, never as persistent database states or unclassified business outcomes.
   - D3: Workflow maintains exclusive ownership of authorization, exact input/plugin pins, and completion transactions. Infrastructure handles storage I/O and verification outside ordinary database transactions and row locks.
   - D4: Immutable DTOs and separation of requested vs applied configurations are preserved.
   - Q1: Canonical staging assignment and key generation (`prepared/<workflow_id>/<operation_id>/<publication_id>/artifact.bin`) are maintained without drift.
   - Operator recovery is an explicit, well-bounded architectural expansion over M3-001 ext4 recovery exclusion, justified by the fallibility of network transport and designed to prevent silent data loss or unauthorized overwrites.

2. **Parallel Gate Structure (Gates A, B, C):**
   - Gate A (Conditional Cloud Architecture): Independent Architecture Review of ADR 0002, ExecPlan, Work Package breakdown, threat model, immutable provenance, versioned grammar, durable intent and fencing, acceptance matrix, retention horizon, and cost/recovery limits. Explicit human adoption required; grants zero execution authority.
   - Gate B (Actual Target Qualification): Requires accepted Gate A and separate explicit grant for exact target resources. Binds provider, project/account, bucket, region, class, IAM, public access prevention, SDK/build, spool/fencing, retention lock, versioning, soft-delete, and billing headroom.
   - Gate C (Implementation Conformance): Requires accepted Gate A and valid Gate B. Conformance against executed offline and authorized provider scenarios in the matrix (C01–C11), recovery and historical reader proof, resolved findings, and independent conformance verdict. Human M3 acceptance remains separate.
   - S3 Fallback Profile: Maintained as a secondary fallback with independent Gate B and Gate C requirements; GCS PASS confers no operational qualification for S3.

3. **Analysis of 20 Acceptance Criteria (A01–A03, B01–B06, C01–C11):**
   - Planning Gates (A01–A03): Complete coverage of priority ordering, D1/Q1 obligation tracing, immutable byte identity, threat model, retention horizons, 4 GB operating envelope, and meter/recovery requirements.
   - Target Qualification (B01–B06): Exact resource binding, IAM least privilege (workload create/get only; deny delete/list/mutate), Object Versioning and locked retention policy verification, wire/SDK semantics verification, crash-durable spool/fencing qualification, and billing/quota headroom evidence.
   - Implementation Conformance (C01–C11): Lossless exact pin validation, Core/Plugin isolation, snapshot sealing independence, conditional create (`ifGenerationMatch=0` / `If-None-Match: *`), full pinned SHA-256 readback, fault matrix execution (lost responses, timeouts, 404/412/409), capacity limit enforcement (4 GB), Class A/B request and egress budgeting with 10% recovery reserve, operator recovery preservation, static typing/linting checks, and independent S3 profile qualification.

4. **Preservation of S1, S2, and S3 Baselines:**
   - S1 (`WP-4.2B-01` / `4.2b-M3-003-S1`): Pure lexical reference validation and typed errors in `_published_identity` and `PublishedPreparedDataDescriptor`. Local URI parsing (`local://prepared/...`) and all existing S1 tests are preserved intact. Cloud URIs (`gs://` and `s3://`) are proposed as an explicit, additive amendment at Dataset's boundary at Gate A.
   - S2 (`WP-4.2B-02`): Private offline synthetic eligibility and sequencing boundary (`_artifact_store_offline.py`). The cloud architecture explicitly decouples from S2's ext4 synthetic seam (`filesystem == "ext4"`), avoiding invalid synthetic dependencies while upholding identical sequencing discipline.
   - S3 (`WP-4.2B-03`): Native Linux/ext4 component verification plan remains adopted, unselected, and preserved without modification.

5. **Generation Pinning and Concurrency Controls:**
   - Lossless representation: GCS `generation=<decimal>` (canonical positive decimal integer) and S3 `versionId=<encoded-version>` (RFC 3986 percent-encoded UTF-8).
   - Strict rejection of mutable reads: Absence of pin, malformed parameters, duplicate parameters, or unpinned latest-version reads reject immediately.
   - Precondition analysis: GCS `ifGenerationMatch=0` ensures no live object exists at the key; S3 `If-None-Match: *` ensures no current version exists. Both are combined with exclusive UUID namespace allocation, single-writer fenced admission, durable intent logging, and permanent key retirement to prevent race conditions or collision with noncurrent versions/delete markers.

6. **Ambiguous Recovery and Crash Durability:**
   - Network interruptions, timeouts, or disconnects freeze the attempt; automatic retries are strictly prohibited.
   - 404 responses following timeouts are recognized as inconclusive (in-flight write may commit asynchronously).
   - Recovery is operator-authorized, bounded, and requires matching the private Core attempt marker against the durable intent journal, followed by an uncached, full-length streaming SHA-256 readback to EOF before descriptor creation.
   - Unresolved writes permanently hold reserved capacity until definitive operator reconciliation.

7. **IAM and Retention Policies:**
   - GCS: Uniform bucket-level access (UBLA) and Public Access Prevention (PAP). Dedicated workload service account granted strictly `storage.objects.create` and `storage.objects.get` on the specific bucket (zero list, delete, update, or administration permissions). Bucket Lock retention policy irreversibly prevents object deletion until retention expires.
   - S3: Bucket Owner Enforced, Block Public Access enabled across all four controls. Least-privilege IAM role with conditional PutObject and GetObject/GetObjectVersion. Object Lock configured in Compliance mode.

8. **Capacity Envelopes, 32 MB Object Limit, and Cost Risk Management:**
   - Single-request upload cap of 32 MB decimal prevents resumable upload state fragmentation and bounds memory consumption during streaming readbacks.
   - Storage envelope of 4 GB decimal (4,000,000,000 bytes) counts all live, noncurrent, soft-deleted, orphaned, and worst-case unresolved writes across GCS and S3 combined.
   - Realistic cost risk mitigation: Account-wide Always Free quota aggregation is recognized and guarded via conservative internal operational caps (4,000 Class A, 40,000 Class B, 80 GB egress, 4 GB storage) with a dedicated 10% reserve for recovery operations. Fail-closed admission rejects new writes when headroom is exhausted.

## Verification results

| Verification check | Scope / target | Expected result | Observed result | Status |
| :--- | :--- | :--- | :--- | :--- |
| Planning link validation | ADR, ExecPlan, Work Package breakdown, current.md | All internal and cross-document markdown links resolve | 26 links resolved without broken targets | PASS |
| Whitespace & line endings | 4 planning subject files | UTF-8, LF only, no trailing whitespace, clean EOF | Clean; 0 CRLF, 0 trailing whitespace | PASS |
| Governance integrity pre-check | scripts/check_agent_state.py | Exit 0; PASS | PASS: governance integrity (69 snapshots verified) | PASS |
| Git whitespace cached pre-check | scripts/check_git_whitespace.py --cached | Exit 0; PASS | PASS: immutable-evidence whitespace gate (cached) | PASS |
| Security hold status | Repository publication policy | Security hold strictly active | Empty remotes; no push, publication, or Gate 5 | PASS |

## Verdict and findings

### **PASS WITH NON-BLOCKING NOTES**

Required architectural review checks and acceptance criteria for the identified planning scope are fully satisfied. No blocking findings exist. Four non-blocking observations are recorded below:

- **NOTE-ARCH-01 (OBSERVATION / Non-blocking):** Dataset's existing lexical validator `_published_identity` in `src/ai_lifecycle/dataset/preprocessing_contracts.py` strictly checks for `local://prepared/...` prefixes. At Gate A adoption and subsequent implementation, extending this validator to support `gs://` and `s3://` pinned forms must preserve exact local URI parsing and enforce strict parameter validation (rejecting unpinned, aliased, or unencoded queries).
- **NOTE-ARCH-02 (OBSERVATION / Non-blocking):** In Google Cloud Storage, Object Versioning creates noncurrent generations upon overwrite or deletion. Under a locked bucket retention policy, noncurrent generations retain their retention protections until expiry. Gate B qualification must confirm that referenced noncurrent generations remain readable via `generation=<decimal>` and that no bucket lifecycle expiration rules exist that would purge referenced noncurrent objects.
- **NOTE-ARCH-03 (OBSERVATION / Non-blocking):** On AWS S3, a delete marker in the current position allows a subsequent `PutObject` with `If-None-Match: *` to succeed. The architectural design successfully mitigates this through UUID freshness, single-writer fenced admission, durable intent journaling, and key retirement (never reusing keys). Gate B negative tests must explicitly verify this behavior on the qualified S3 bucket.
- **NOTE-ARCH-04 (OBSERVATION / Non-blocking):** GCP Always Free allowances (5 GB-month Standard, 5,000 Class A, 50,000 Class B, 100 GB egress) apply across the entire Google Cloud billing account. Gate B attestation must verify that concurrent account usage does not deplete these allowances, and must enforce the internal conservative caps (4,000 Class A, 40,000 Class B, 80 GB egress, 4 GB storage) to guarantee zero unexpected cloud expenditure.

## Subject manifest

| SHA-256 Checksum | File Path | Byte Size | Git State |
| :--- | :--- | ---: | :--- |
| `e05168f92b02641330c90c2164bc66161a4a27a8f2cc5e21fe7d0ca81551b584` | [`docs/adr/0002-artifactstore-cloud-mvp.md`](../../adr/0002-artifactstore-cloud-mvp.md) | 9,599 | untracked |
| `c5e9e64aa6d2ce60e3da50c9e9be72fc729c80760f06f6bcb28fc42369e388ef` | [`docs/current.md`](../../current.md) | 295,287 | modified |
| `1c3bc61a40bcd8411e08257a7e87f73c884a943d59e6afb72d120f488028ace5` | [`docs/plans/checkpoint-4.2b-cloud-artifactstore.md`](../../plans/checkpoint-4.2b-cloud-artifactstore.md) | 19,947 | untracked |
| `d59d8c49c7e75d7ced4b6b6149ba94ee4f442dcad2cbdcbdbd59cd24a315ddb0` | [`docs/work-packages/product-4.2b/artifactstore-cloud-mvp.md`](../../work-packages/product-4.2b/artifactstore-cloud-mvp.md) | 11,923 | untracked |

<!-- agent-review-binding:v2
{
  "base_revision": "ed130e05f63c0e278f1f022c5aa1ae82c274adda",
  "review_id": "cloud-artifactstore-plan-2026-11-08-r01",
  "reviewer_role": "Antigravity independent AI assistant session (read-only architecture verification); distinct from author of ADR/ExecPlan/Work Package",
  "snapshot_path": "docs/review-snapshots/4.2b-cloud-artifactstore/cloud-artifactstore-plan-2026-11-08-r01.json",
  "subjects": [
    {
      "path": "docs/adr/0002-artifactstore-cloud-mvp.md",
      "sha256": "e05168f92b02641330c90c2164bc66161a4a27a8f2cc5e21fe7d0ca81551b584",
      "size": 9599,
      "state": "untracked"
    },
    {
      "path": "docs/current.md",
      "sha256": "c5e9e64aa6d2ce60e3da50c9e9be72fc729c80760f06f6bcb28fc42369e388ef",
      "size": 295287,
      "state": "modified"
    },
    {
      "path": "docs/plans/checkpoint-4.2b-cloud-artifactstore.md",
      "sha256": "1c3bc61a40bcd8411e08257a7e87f73c884a943d59e6afb72d120f488028ace5",
      "size": 19947,
      "state": "untracked"
    },
    {
      "path": "docs/work-packages/product-4.2b/artifactstore-cloud-mvp.md",
      "sha256": "d59d8c49c7e75d7ced4b6b6149ba94ee4f442dcad2cbdcbdbd59cd24a315ddb0",
      "size": 11923,
      "state": "untracked"
    }
  ],
  "task": "4.2B / M3-001 — Cloud ArtifactStore MVP (ADR 0002, ExecPlan, and Work Package breakdown)",
  "verdict": "PASS WITH NON-BLOCKING NOTES"
}
-->
