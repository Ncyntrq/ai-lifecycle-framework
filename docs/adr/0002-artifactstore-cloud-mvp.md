# ADR 0002 — Version-pinned cloud ArtifactStore for the 4.2B MVP

## Human adoption — 2026-11-08

**ADOPTED · Cloud Gate A APPROVED — CONDITIONAL.** The
[canonical human decision](../plans/checkpoint-4.2b-tasks.md#cloud-artifactstore-mvp--human-adoption-and-gate-a--2026-11-08)
adopts the exact archived ADR with NOTE-ARCH-01–04. GCS Standard
`us-central1` is the MVP target architecture. AWS S3 requires its own
qualification and activation for new admissions. The dated proposal below
is the preserved review text. Cloud Gate B/C NOT SATISFIED. Product M3
NOT APPROVED. SECURITY HOLD ACTIVE.

**PROPOSED · 2026-11-08 (Asia/Bangkok) · Independent Architecture Review pending.**

## Context and scope

The [maintainer's planning grant](../plans/checkpoint-4.2b-cloud-artifactstore.md#authority-and-baseline)
prioritizes GCS Standard in `us-central1`, with AWS S3 as fallback. Scope is
one prepared-data artifact per preprocessing operation. The existing
[Q2-003 Gate A](../plans/checkpoint-4.2b-tasks.md#formal-q2-003-gate-a-acceptance--recorded-2026-10-12)
remains the conditional acceptance of the native Linux/local ext4 protocol
P0–P16 and C1–C4. Its B/C obligations and the adopted M3-001 and S3 plans retain
their original scope. This ADR proposes a parallel cloud gate set and an explicit
change in MVP priority, subject to a separate human decision. S1 and S2 remain
accepted within their original scopes. S3 / M3-005 remains TODO and unselected
under its adopted plan. [Accepted task states and grants](../plans/checkpoint-4.2b-tasks.md).

## Proposed decision

- **Primary** is a dedicated private single-region GCS Standard bucket in
  `us-central1`. **Fallback** is S3 Standard in a separately selected region and
  private general-purpose bucket, after its own B/C qualification and explicit
  activation. An operator selects the provider for future admissions. A started
  operation, recovery, or historical reference stays bound to its original
  provider, qualified target and key. A GCS failure, budget stop or ambiguous
  result cannot route an attempt to S3. Existing references keep their original
  reader. Cross-provider copying and disaster migration require separate design.
- **Stable identity.** Core retains the exact local staging assignment and
  assigns the cloud key `prepared/<w>/<o>/<p>/artifact.bin` from canonical Workflow,
  operation and publication UUIDs. Proposed persisted forms are
  `gs://<bucket>/<key>?generation=<decimal>` and
  `s3://<bucket>/<key>?versionId=<encoded-version>`. GCS generation is a
  positive decimal integer in canonical spelling, carried losslessly. S3
  VersionId is an opaque nonempty provider string with a single canonical
  RFC 3986 percent encoding of its UTF-8 bytes (unreserved bytes literal,
  uppercase hex, decode once). Reject absent, duplicate, malformed or aliased
  query parameters, `null` S3 versions, wrong target/producer/key and any
  unrecognized qualifier. No latest-version reads of persisted references.
  Bind bucket identity to account/project, location and qualification evidence.
  Keep the mapping for historical reads and prohibit rebinding a referenced bucket
  name to a replacement target.
- **Compatibility decision for Gate A.** Keep Dataset's existing descriptor
  shape and `sha256:<lowercase hex>` evidence. Explicitly amend Dataset's
  local-only `_published_identity` grammar, producer guards and relevant readers
  for this parallel route. Preserve accepted local URI semantics and S1 source
  and tests. Cloud does not derive eligibility from S2's ext4 seam or from S3
  component evidence. The Dataset public boundary continues to own persistence
  and validates producer identity. Infrastructure owns sealing, storage,
  readback and diagnostics. Workflow owns authorization, exact input and plugin
  pins and guarded completion. Plugins receive the existing local staging
  contract and no cloud authority. [Module boundaries](../architecture.md#23-explicit-module-boundaries),
  [completion transaction](../module-interface-design.md#86-preprocessing-completion-boundary),
  [artifact integrity](../lifecycle-data-model.md#20-prepareddataartifact-integrity).
- **Conditional create and positive evidence.** Freeze Core-owned sealed bytes,
  compute their size and SHA-256, and persist intent before network I/O.
  GCS create uses `ifGenerationMatch=0`; this protects the live key, even when
  old noncurrent generations exist. S3 uses `If-None-Match: *` on `PutObject`
  and enforces it in bucket policy; a current delete marker does not reserve
  the name. Neither condition proves a name has never existed. Exclusive
  namespace access, never reusing retired keys, and durable intent establish
  attempt identity. Pin the response generation/VersionId, check the target and
  immutable retention evidence for that version, and stream every stored byte
  from a version-qualified GET through independent SHA-256 and length checks.
  GCS requests specify `generation=g` with `ifGenerationMatch=g` where
  supported. S3 GET supplies `versionId`. The application compares the
  response identity and consumes to EOF under the reserved limits. Transfer
  checksums can add protection. ETag, metadata digests, CRC32C, MD5, HEAD or
  a partial read cannot satisfy the SHA-256 proof. Require identity encoding,
  no transformations or cache, and bound streaming and retry. This provider
  proof replaces the ext4 barriers only within the proposed cloud route.
  [GCS preconditions](https://docs.cloud.google.com/storage/docs/request-preconditions),
  [GCS object GET](https://docs.cloud.google.com/storage/docs/json_api/v1/objects/get),
  [GCS checksum behavior](https://docs.cloud.google.com/storage/docs/data-validation),
  [S3 conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html),
  [S3 GetObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html).
- **IAM and retention.** GCS uses Uniform bucket-level access, enforced Public
  Access Prevention, and a dedicated workload identity with bucket-scoped
  `storage.objects.create` and `storage.objects.get` only (no list, delete,
  update or bucket administration). Gate B must check inherited grants and
  negative permissions. Inventory/recovery inspection and retention/IAM
  administration use separate audited identities with least privilege.
  Enable Object Versioning and a finite locked bucket retention policy; check
  the policy lock and minimum remaining retention on each candidate generation.
  Versioning can preserve noncurrent generations, and a retention-protected
  live version can still become noncurrent. A lock prevents removing or
  shortening the policy and blocks deletion of protected versions until expiry.
  Locking is irreversible and requires an exact-target grant. Use no automatic
  expiration/deletion for referenced artifacts, including after retention expiry.
  Gate B must reconcile the retention duration, long-term access obligations,
  soft delete and permitted cleanup with the capacity envelope. S3 requires
  Bucket Owner Enforced, Block Public Access, Versioning and Object Lock
  **Compliance** default retention, checking the version's actual mode and
  retain-until date. A delete marker can hide a locked version from unqualified
  reads. Use a separate least-privilege workload role for conditional writes
  and pinned reads plus the minimum read-only retention evidence permission;
  deny delete/retention override and keep discovery and policy control separate.
  [GCS IAM](https://docs.cloud.google.com/storage/docs/uniform-bucket-level-access),
  [Public Access Prevention](https://docs.cloud.google.com/storage/docs/public-access-prevention),
  [GCS versioning](https://docs.cloud.google.com/storage/docs/object-versioning),
  [GCS Bucket Lock](https://docs.cloud.google.com/storage/docs/bucket-lock),
  [S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html).
- **Fail closed and reconcile by exact attempt.** Any unknown effect, conflict,
  drift, missing pin, retention failure, exhausted budget, or byte mismatch
  withholds the descriptor and keeps publication incomplete. Persist enough
  attempt identity and budget evidence to reconcile after interruption. No
  blind retry, overwrite, deletion, adoption by digest alone, provider switch,
  or success from a mutable pointer. [Protocol and recovery](../plans/checkpoint-4.2b-cloud-artifactstore.md#protocol-and-recovery).

## Consequences and decisions still open

GCS Standard is the first target because the documented Always Free regional
allowance covers the proposed small workload if billing eligibility, traffic
route and aggregate account usage qualify. The operating envelope counts
at most **4,000,000,000 bytes** of storage that could be billed before free-tier
credits and also caps requests and egress. A full readback costs a full data
read, and a locked orphan can occupy quota until it becomes eligible for
authorized disposal. S3 can incur charges at any volume and requires its own
approved cost envelope. [GCS pricing](https://cloud.google.com/storage/pricing),
[S3 pricing](https://aws.amazon.com/s3/pricing/).

The trust model covers ordinary application errors, concurrent attempts,
transport interruption and accidental lifecycle actions inside the qualified
envelope. IAM and target attestation, retention and pinned readback have distinct
roles. GCS IAM limits who can write. Core must enforce the write precondition on
its GCS requests as part of the trusted runtime boundary. The design assumes
the provider honors its documented API, the admitted
Core host and administrative trust boundaries hold, and the target remains
available. It offers no guarantee of continuous access through region outage,
account suspension, loss of permissions or expiry followed by privileged deletion.
Gate A must resolve the compatibility amendment, retention and historical-read
requirements, and crash/recovery design before any cloud execution request.
[Proposed cloud gates](../plans/checkpoint-4.2b-cloud-artifactstore.md#revised-gate-abc).
