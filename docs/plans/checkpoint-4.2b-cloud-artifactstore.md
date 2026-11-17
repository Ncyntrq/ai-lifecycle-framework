# ExecPlan — Checkpoint 4.2B cloud ArtifactStore MVP

## Human adoption — 2026-11-08

[Cloud Gate A APPROVED — CONDITIONAL](checkpoint-4.2b-tasks.md#cloud-artifactstore-mvp--human-adoption-and-gate-a--2026-11-08)
for the exact reviewed planning subjects and NOTE-ARCH-01–04. The original
plan below records the review-time status. This overlay governs the current
handoff. GCS Standard `us-central1` is the MVP architecture. AWS S3 remains
a separately qualified fallback for new admissions. Cloud Gate B/C NOT
SATISFIED. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

The adopted matrix remains A01–A03, B01–B06 and C01–C11. Preserve the decimal
32 MB/object and aggregate 4 GB storage caps, GCS monthly maxima of 4,000
Class A, 40,000 Class B and 80 GB outbound (or lower verified headroom), and
the included 10% recovery reserve. S3 requires separate limits and cost approval.

| Accepted note | Required follow-through |
| --- | --- |
| NOTE-ARCH-01 | C01/C02 preserve exact local URI parsing and producer validation while validating the two pinned cloud reference forms. Reject absent, aliased, malformed and noncanonical encodings. |
| NOTE-ARCH-02 | GCS B03/B04 qualify a referenced noncurrent generation by pinned read and demonstrate no lifecycle rule can expire referenced versions. |
| NOTE-ARCH-03 | S3 B03/B04 and C04/C11 exercise the delete-marker conditional-create case on the separately authorized target. Retired keys remain unavailable to the application even when provider preconditions allow creation. |
| NOTE-ARCH-04 | B06 verifies account-level shared usage and current headroom. C07/C08 enforce conservative caps and fail closed on unknown or exhausted capacity. Preserve the reviewed cost model's distinction between an admission envelope and actual billed spend. |

### Next package sequence

1. **Next dependency — GCS target qualification (B01–B06).** Prepare the
   exact target and grant checklist before P1 admission. Required inputs
   include project and bucket identity, region, IAM principals and operator,
   retention horizon and lock approval scope, SDK/build, spool/fence host,
   data classification, billing headroom and bounded commands. Separate
   setup, credential, probe and irreversible lock permissions apply.
   Independent Gate B review and human qualification precede implementation.
2. **First proposed implementation package — Cloud reference compatibility
   (C01–C02).** Bound the change to Dataset's descriptor and producer validation,
   supported Infrastructure reference resolution, and DB-independent contract
   and boundary tests. Preserve local URI semantics, accepted S1/S2 files
   and historical evidence. Keep the descriptor shape. The package requires
   reviewed Gate B, approved canonical mapping and exact paths, separate
   implementation/test authorization, complete DoR and P1 admission.
   Independent Implementation Review and scoped human acceptance are the
   stop before dependent GCS sealing, publication and recovery work.
3. **Dependent work.** Follow the adopted Work Package ordering for GCS
   publication/recovery, GCS Gate C and separate human M3 decision. S3 runs
   through independent B/C qualification and explicit activation when granted.

No implementation package is selected. The
[adopted breakdown](../work-packages/product-4.2b/artifactstore-cloud-mvp.md)
retains the exact reviewed matrix and original ordering.

### Adoption verification scope

Pre-edit baseline `main` at `ed130e05f63c0e278f1f022c5aa1ae82c274adda`, cached diff empty.
Governance PASS / 0, 69 snapshots and 5 historical warnings. The four
live subjects matched the v2 binding and archive payloads byte for byte.
The adoption preserves the reviewed text, record and archive. The derived
stage pin is refreshed from the authorized taskboard addition. The optional
repository-wide worktree whitespace diagnostic exceeded its candidate input
budget before adoption. Adoption QA is scoped to the documentation overlay
and baseline preservation.

**Planning-only · 2026-11-08 (Asia/Bangkok) · Independent Architecture Review pending.**
Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

## Authority and baseline

The maintainer authorized drafting an ADR, revised Gates A/B/C, a Work Package
breakdown and an acceptance matrix for GCS Standard Always Free in
`us-central1`, with AWS S3 fallback. The grant covers local planning QA and
ends at Independent Architecture Review. Cloud resources or credentials,
retention changes, implementation, database access, Git staging/recording
and publication are outside this grant. The [proposed ADR](../adr/0002-artifactstore-cloud-mvp.md)
and [Work Package breakdown](../work-packages/product-4.2b/artifactstore-cloud-mvp.md)
are planning subjects. No canonical task mapping or execution admission.

- Preflight on `main`, HEAD `ed130e05f63c0e278f1f022c5aa1ae82c274adda`.
  Cached diff empty. Six pre-existing modified tracked paths and 1,137
  untracked paths. Index SHA-256
  `8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96`.
  The only pre-existing file in the edit scope is the append-only handoff
  overlay in `docs/current.md` (prepend a new entry, preserving the original
  bytes). S1/S2 code, tests, reviews, snapshots and S3 adoption history are
  protected with the rest of the pre-existing dirty contents.
- Pre-edit `python scripts/check_agent_state.py --json`: **PASS / 0**. 68 resolved bindings, five historical format/patch warnings, zero errors.
  S1, S2 and both WP-4.2B-03 plan records resolved to archives. The earlier
  S3 plan's 66 bindings are historical pre-adoption evidence.
- [Taskboard](checkpoint-4.2b-tasks.md#current-selection-and-milestone-rollup)
  remains authoritative. M1/M2 APPROVED. M3-001 and M3-003 S1 DONE. M3-004
  S2 DONE for Category W/offline. M3-005 S3 TODO and unselected. Existing
  Q2-003 Gate A APPROVED — CONDITIONAL for ext4. Ext4 B/C NOT SATISFIED.
  Cloud gates below are separate and proposed.

## Objective, scope and impact

Publish one independently sealed, version-pinned prepared artifact per
operation. The store can return an evidence descriptor only after it
has verified exact identity, immutable retention and every stored byte.
Persisted evidence must keep resolving the original provider version.
Do not broaden this to general artifact hosting, deployment orchestration,
training, replication, cross-provider migration or public URLs.

| Boundary | Proposed change and conflict disposition |
| --- | --- |
| D1 / P0–P16 / C1–C4 | Add an independent cloud protocol and threat envelope in the ADR. Retain D1's seal, actual bytes, exact identity and exclusive publication. Cloud provider guarantees and qualified evidence replace only the physical ext4 barriers for this route. The proposed cloud-only operator recovery is also an explicit expansion over M3-001's ext4 recovery exclusion. The ext4 plan and acceptance are untouched. |
| Q1 / Dataset | Retain staging grammar, canonical UUIDs, basenames and producer checks. Add the pinned cloud grammar explicitly at the Dataset public boundary after separate Gate A acceptance. Existing local references continue to parse and resolve. Current `preprocessing_contracts.py` only accepts local references. `PreparedDataArtifact.artifact_ref` is already text. No schema migration or backfill is proposed. If the pin or historical mapping cannot be preserved within this design, reopen Gate A. |
| D2/D3/D4 / Workflow | Preserve CREATED/RUNNING/SUCCEEDED/FAILED, actor and prerequisite checks, exact dataset/plugin pins, metadata separation, short transactions and Workflow-before-operation lock ordering. Infrastructure makes no Dataset persistence calls. Future authorized Workflow integration performs guarded artifact + success completion in one transaction after store evidence and fresh checks. Keep plugin calls, cloud I/O and hashing outside ordinary DB transactions and row locks. |
| S1–S3 and other work | S1 lexical proof stays local. S2 is a synthetic ext4 eligibility seam. S3 is an adopted native-component plan. Their history, status, fingerprints and evidence are preserved. Cloud depends on the accepted ownership and contract baseline. S2/S3 results confer no cloud qualification. MVP priority and coexistence require an explicit decision. |

See the [accepted M3-001 scope](checkpoint-4.2b.md#b-scope-exclusions-and-frozen-architectural-decisions),
[Domain Contract](../domain-contract.md#12-preprocessing-capability),
[Workflow state model](../workflow-state-model.md#35-preprocessing-success)
and [Dataset completion boundary](../module-interface-design.md#86-preprocessing-completion-boundary).

## Protocol and recovery

1. **Admit.** Require a current reviewed Gate B attestation for the exact
   provider, target and executing build/profile. Bind the Core-owned staging
   candidate and distinct publication UUID to the operation. Use the
   existing untrusted plugin output checks and seal an independent immutable
   snapshot in a Core-only spool. Compute its byte length and SHA-256. Enforce
   the per-object cap before upload. A supplied plugin digest is only a claim
   and must match if present.
2. **Reserve and arm.** The proposed MVP uses one fenced publisher on one
   qualified host, with a Core-only crash-durable intent and budget journal.
   Atomically reserve capacity and bind one operation to one attempt before
   sending any PUT. Record provider, exact target/qualification revision, key,
   operation/attempt IDs, random Core-authored attempt marker, size, expected
   digest, phase, reservation and any known provider pin. Keep sealed bytes
   available for reconciliation. The marker travels in protected object
   metadata, corroborated by the journal, writer isolation and full readback.
   Journal transitions are private publication bookkeeping. A lost, corrupt,
   rolled-back or unfenced journal or unknown spool durability blocks writes
   and completion. Gate A must review the durability/atomicity and ownership
   design. Gate B qualifies the actual spool and fencing/restart mechanics.
3. **Create once.** Use bounded single-request GCS JSON multipart insert
   (metadata and data in one request) or S3 single-part PutObject, always
   conditional as in the ADR. No resumable/multipart session, copy, compose,
   automatic upload retry, SDK automatic cleanup or redirect to another
   endpoint. Qualify request shape, storage class, checksums and wire behavior
   for the selected client build. Persist the observed exact version and
   keep the reservation on any interruption. There is no application-visible
   acknowledgment at this point.
4. **Verify and hand off.** Read pinned metadata for target/key/version,
   marker, size and retention proof. Stream an uncached full pinned GET to EOF
   with byte limit, expected raw representation and independent SHA-256.
   Check version, size, digest, qualification freshness and retention before
   constructing the descriptor. Persist verification evidence durably. A
   crash or replay never skips required reconciliation or readback. The store
   hands only the descriptor to the future Workflow coordinator. Stale
   prerequisites or an uncertain completion transaction require the
   coordinator's separately authorized reconciliation of the existing
   operation/descriptor via Dataset's public APIs before any completion
   retry. No store DB session, new status or rewrite of accepted evidence.
5. **Recover.** Freeze the attempt on lost responses, timeout, disconnect,
   unclassified failure or restart after arming. A 412 on a first
   definitive attempt is a conflict. A 412/409 after an uncertain effect
   does not resolve ownership. Never retry the write automatically. With
   recovery authority and budget, an operator can use exact-key metadata
   or bounded version discovery solely to identify candidates. A missing
   result (including 404 after timeout), permission error, missing or wrong
   marker, unexpected version(s), changed qualified target or hash mismatch
   leaves the attempt unresolved or quarantined with no descriptor.
   An observed 404 alone cannot exclude an in-flight request completing later.
   Promote a recovered attempt to verified only with one provably matching
   version, current target and retention evidence and a new full pinned
   SHA-256 readback. Compare any previously known pin and never replace it.
   Recovery requires current Workflow admissibility before official
   completion. If already completed, return only the existing exact
   committed result after consistency checks at that boundary. If FAILED,
   preserve the artifact as an orphan and the terminal evidence. A known
   no-write outcome may release storage only after definitive evidence and
   reconciliation. Retire the attempted key. An unresolved write occupies
   capacity until resolved. A provider outage or lost referenced version
   is a technical incident. Restore or repair requires separate exact
   authorization and a design that preserves the original pin. No implicit
   soft-delete restore to a new generation or silent repointing.
6. **Quarantine and cleanup.** Preserve conflicting or corrupt versions for
   authorized diagnosis. No routine GC or TTL on referenced data. Release
   charged storage only after independently reconciling inventory and
   in-flight attempts. A post-retention orphan cleanup needs a separate
   exact-version operation grant and proof that no current/historical
   reference or unresolved attempt depends on it. Keep tombstone/key
   retirement evidence. Preserve immutable history when capacity runs out.

## Cost envelope and fail-closed admission

**Proposed operating limits, pending Gate A.** Capacity is at most
**4 GB decimal (4,000,000,000 bytes)** at any instant, measured before
free credits. Budget for all billable artifact data in the MVP estate:
live versions, noncurrent versions, retained and soft-deleted versions,
orphans/quarantine, any separately approved overlap and the worst-case
effect of unresolved or reserved writes. Count each known version once.
Reserve unknown effects conservatively in addition to inventory until
they can be attributed. Count GCS and S3 together if both hold MVP data.
A proposed **32 MB decimal** per object keeps single-request uploads and
full readbacks bounded. Track storage byte-time/GB-month separately from
the instantaneous cap. No credit for predicted deletions or unobserved
expiry. For example, 100 artifacts of 32 MB each consume 3.2 GB before
versions or orphans. Their first full readbacks add up to 3.2 GB of outbound
bytes if routed over a metered egress path. Estimate growth with retention and historical-reference obligations
before Gate B. At zero authorized reclaim capacity, intake ends when full.

Published GCS Always Free allowances are 5 GB-month of eligible Standard
storage, 5,000 Class A and 50,000 Class B operations/month, plus eligible
outbound transfer up to 100 GB under location/destination conditions.
Verify the account, aggregate eligible-region usage, billing period and
actual network route at Gate B. Apply an aggregate conservative internal
cap of **4,000 Class A**, **40,000 Class B** and **80 GB decimal outbound**
per provider billing month to the MVP or the lower proven remaining
allowance after other account usage. Admit only qualified routes.
Count metadata, retries, readbacks, recovery, monitoring/inventory requests
and traffic. Count potentially billed operations and bytes before credit
and reserve worst-case attempts before each request. Use 10% of each
request and egress cap as an included recovery/reconciliation reserve
unavailable to routine traffic. Reconcile provider usage and local
reservations by billing period. Carry outstanding effects across period
boundaries until attributed. S3 needs independently approved numeric
request, egress and monetary caps and a regional cost estimate at its
own Gate B. No assumption of AWS credits. [GCS pricing](https://cloud.google.com/storage/pricing),
[Free Tier scope](https://docs.cloud.google.com/free/docs/free-cloud-features),
[soft-delete charges](https://docs.cloud.google.com/storage/docs/soft-delete),
[S3 pricing](https://aws.amazon.com/s3/pricing/).

The fenced admission path serializes reservations, including full readback
and bounded failed/duplicate calls. It enforces the lower of policy cap
and remaining metered allowance. Proposed alerts at 80%, 90% and 100%
cover storage bytes/byte-time, requests by class, egress by route and
project/account billing. The operator correlates provider monitoring and
billing data with the admission journal, alerting on unexplained usage or
drift. Proposed freshness is at most 24 hours for inventory/control
reconciliation plus immediate invalidation on detected drift, accounting
for provider reporting lag with the journal. Gate B must prove usable
freshness and reserve headroom for the actual target and operational traffic.
Provider alerts or request quotas are supplementary. Budget alerts alone
do not cap spending, and existing retained bytes can still incur charges
when admission is halted. [Cloud Billing budgets](https://docs.cloud.google.com/billing/docs/how-to/budgets).

If usage plus reservation would exceed a cap, required measurements are
unknown/stale, or a limit is breached, reject new publications before
network I/O. At the exact cap, reject any additional use of that dimension.
In flight, stop further requests/readback/descriptor handoff on an
unexpected breach or invalidated authorization. Cancel an active stream
where possible and account for bytes already transferred. Keep the intent and
possible storage charged in the journal. Recovery and historical reads
can use only independently available budget, authorized operations and
current target trust. If these are unavailable, return a sanitized
technical failure and alert. Never relax retention, delete referenced
data, bypass verification or switch providers to free capacity.
Resume only after operator reconciliation and documented proof of
headroom and valid qualification within the accepted envelope.

## Revised Gate A/B/C

Gate names below apply only to the proposed cloud profile. The accepted
Q2-003 Gate A and its ext4 B/C history retain their existing authority.

| Gate | Required exit evidence and approver | Current state |
| --- | --- | --- |
| A — Conditional cloud architecture | Independent Architecture Review of the exact ADR/plan/breakdown, including conflict disposition with D1/Q1, immutable provenance, versioned grammar and historical readers, seal, durable intent and fencing, acceptance matrix, retention horizon and cost/recovery limits. Resolve blocking findings and obtain explicit human adoption identifying the cloud profile, changed design sections and coexistence with ext4. This decision grants no execution. | PROPOSED. Human authorization is planning-only. |
| B — Actual target qualification | Accepted cloud A and separately authorized exact resources and actions. Bind provider, project/account, bucket, location, class, workload/admin identities, effective IAM, bucket ownership/public access, SDK/build/endpoint, spool/fencing, retention lock and versioning, expiry/soft-delete/lifecycle, billing eligibility and headroom, monitoring, incident owner and security/data policy. Record reviewed target evidence and negative tests of permissions, conditions, retention and readback on an expressly authorized isolated target. Review proof from the actual admitted target, including current immutable controls. Any lock operation requires its own irreversible-action grant. Unknowns, mismatches and stale evidence reject the target. | NOT SATISFIED. No target or cloud operation admitted. |
| C — Implementation conformance | A and valid B for the same profile and target, exact reviewed code/build/configuration, separate implementation and test authority, executed offline and authorized provider scenarios in the matrix, recovery and historical-reader proof, resolved findings and independent conformance verdict. Scope proof to provider and build. M3 human acceptance is separate. Any later Workflow/DB integration or externally usable publication has separate gates and grants. | NOT SATISFIED. No implementation or tests admitted. |

S3 has independent B/C evidence and explicit activation. Gate A must
specifically approve its conditional-write, version/retention and identity
profile. A GCS PASS confers no S3 operational status. Unavailable capability
or budget cannot waive a gate.

## Progress

- [x] Inspect Git baseline, authoritative task state and exact proposal scope.
- [x] Verify pre-edit Governance and preserve existing evidence.
- [x] Draft ADR, revised gates, Work Package ordering and acceptance matrix.
- [x] Execute documentation-only planning QA and identify review scope.
- [ ] Independent Architecture Review by a reviewer distinct from this author.
- [ ] Separate human Gate A decision after independent review and any re-review.
- [ ] Separate future grants, per-child readiness and P1 admission for eligible work.

## Surprises & Discoveries

The accepted local URI grammar is enforced in Dataset's DTO and again in the
producer command guard. Reusing the field shape still requires an explicit
semantic contract amendment and reader regression evidence. With Versioning,
a GCS live object can become noncurrent under a locked retention policy.
A live-key create precondition and retention alone therefore cannot encode
historical uniqueness or recovery identity. Use exact pins and key retirement.

## Decision Log

- **Human, 2026-11-08:** planning only, GCS Standard `us-central1` priority and
  S3 fallback, ≤4 GB operating objective, stop at Independent Architecture Review.
- **Author proposal, pending review:** explicit cloud URI grammar and separate
  gate track, bounded single-request uploads, one fenced publisher and durable
  intent/budget journal, decimal units and proposed limits/headroom above.
- **Open for reviewer and maintainer:** compatibility with the accepted contract,
  minimum retention and historical-read horizon, spool durability and exact
  target prerequisites, fit of request/egress limits to full readback,
  data residency and who owns qualification and incident response. Exact
  provider accounts, buckets, roles, operating limits for S3 and lock actions
  require later documented decisions and grants.

## Outcomes & Retrospective

- **PASS** — scoped Markdown QA resolved 26 local file/anchor links, checked
  UTF-8 and whitespace for the four planning scopes, and checked the 20
  unique acceptance rows (A01–A03, B01–B06, C01–C11).
- **PASS** — scoped working-tree and cached `git diff --check`. HEAD and
  the raw index matched preflight. SHA-256 of the sorted protected
  path/status/byte-digest manifest matched for all 1,142 protected paths
  (`addbdd5722b63705fbe0ae41f4257460115eaeb5d1f16b273c58266d415518d3`).
  All 294,550 pre-existing `docs/current.md` bytes matched after the prepend
  (`4f81466932c2edc870aab891d334b8763d0a240c76bc92a831dbd1070175728f`).
- **SKIPPED** — code, runtime, provider and DB checks are outside this
  planning grant. Matrix rows specify future evidence. Planning QA is
  author verification only.

**Next action:** Independent Architecture Review of the exact three new
planning documents and the new entry in [current handoff](../current.md#cloud-artifactstore-mvp--planning-handoff--2026-11-08).
Bind the actual bytes and review against the protected pre-existing taskboard,
adopted ext4 and S1–S3 evidence. The reviewer must independently evaluate the
proposed D1/Q1 amendment and whether its trust, crash/replay and capacity
assumptions are reviewable at Gate A. The [review contract](../agent/review_contract.md)
governs evidence and separation of roles. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.
