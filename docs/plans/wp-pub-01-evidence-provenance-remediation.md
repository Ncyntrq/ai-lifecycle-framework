# GOV-EP-004 — WP-PUB-01 evidence packaging and provenance remediation

Created 2026-10-27 (Asia/Bangkok). Canonical bounded governance task:
**GOV-EP-004**; discovery alias **WP-GOV-02**. This ExecPlan is also the
specification, following the registry's WP-GOV-01-to-ExecPlan alias precedent.

**Implementation ACCEPTED.** Independent implementation review (`gov-ep-004-2026-10-28-r01`)
PASS WITH NON-BLOCKING NOTES recorded; human implementation acceptance RECEIVED.
Milestones M1–M3 complete; implementation ACCEPTED. Milestone M4 (index transition of the 144
successors and GOV-EP-004 deliverables, and local Git commit) remains a separate operational
step requiring explicit authorization.
**SECURITY HOLD ACTIVE; no publication authorized.**

```yaml
work_package_id: "WP-GOV-02"
title: "Lossless WP-PUB-01 evidence retention and successor provenance"
work_stream: "governance"
author_role: "Codex GOV-EP-004 planning author; no packaging implementation"
reviewer_role: "Antigravity independent AI assistant; review gov-ep-004-2026-10-27-r01 PASS WITH NON-BLOCKING NOTES"
baseline_revision: "c5fef6b18cd6b712b9b7c2f3feff2f1213f1aedc"
target_files:
  - "docs/plans/wp-pub-01-evidence-provenance-remediation.md"
  - "docs/work-packages/README.md (bounded discovery entry only)"
excluded_files:
  - "all 306 current staged paths, including docs/current.md"
  - "all existing evidence, source, tests, scripts, policy and unrelated work"
prerequisites:
  - "Human request: Soạn ExecPlan cho GOV-EP-004; planning artifacts only"
  - "Completed diagnosis/navigation supplied by human; baseline below"
  - "Independent plan review PASS (gov-ep-004-2026-10-27-r01) and human plan acceptance"
  - "Separate bounded implementation grant and live frozen-source preflight"
dor_status: "SATISFIED"
lifecycle_state: "ACCEPTED"
```

The metadata describes specification coverage and this planning handoff, not an
implementation grant or completed engineering lifecycle. Future editable subjects
are separately bounded in section 3. All eight DoR elements are located in the
numbered sections below; open operational gates remain binding.

## 1. Objective and motivation

Preserve losslessly **all 298 WP-PUB-01 evidence artifacts**, including every
historical assertion and original checksum/manifest relationship. Replace
**exactly 144 whitespace-invalid entry points** with clean successor references;
leave the **154 clean originals byte-identical** at their existing paths.
The eventual WP-PUB-01 Git candidate must pass the existing whitespace policy
with zero ineligible findings, without weakening that policy.

An entry point is the repository path a reader currently opens. A successor is a
new reference at that same path, explicitly identifying the original bytes in a
retained archive. It is not the original report or a fresh test result. Retention
preserves the original logical path even when its active representation changes.

## 2. Authority, diagnosis and frozen initial state

Authority and relevant context:

- The human planning instruction on 2026-10-27, reproduced by its bounded scope
  here: author this ExecPlan and, only as needed by the registry convention, its
  discovery mapping; no implementation, evidence modification, staging or commit.
- [AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
  [task execution contract](../agent/task_execution_contract.md#definition-of-ready),
  [task routing](../agent/task_routing.md), and
  [review contract](../agent/review_contract.md).
- [Work Package registry](../work-packages/README.md) and
  [WP/IR standard](work-package-independent-review.md#6-work-package-wp-architecture--standards).
- [Adopted whitespace policy](immutable-evidence-whitespace.md#narrow-immutable-evidence-eligibility)
  and the actual [gate](../../scripts/check_git_whitespace.py). Ordinary evidence
  JSON/log/checksum files gain no exemption through a manifest or directory name.
- [WP-PUB-01](../work-packages/publication/WP-PUB-01.md),
  [PUB-002 canonical task](publication-remediation-tasks.md#pub-002--sanitize-produced-pre_execution-failure-messages),
  and [publication ExecPlan](publication-remediation.md). PUB-002 acceptance is
  historical product evidence, distinct from this storage remediation.
- [GOV-EP-001 precedent](evidence-provenance-remediation.md#specified-representation-and-implementation-sequence)
  and [its validator](../../scripts/check_evidence_package.py) inform the format.
  Neither its pins nor its acceptance apply to GOV-EP-004.
- [Review storage conventions](../reviews/README.md) govern future separately
  authorized v2 records and durable snapshots.

The human supplies the completed diagnosis and independent navigation as the
planning baseline: cached whitespace has **118,980 ineligible findings on 144
paths**, all under `docs/verification-evidence/WP-PUB-01/`; the other 154 evidence
files and eight staged non-evidence files are clean. **137 of the 144 affected
files have checksum pins; all 346 original checksum relationships currently
match.** These diagnostic counts are supplied evidence, not a new policy-gate
execution or independent review by this planning author. They are mandatory M1
comparison targets, never a license to infer the affected set from file suffixes.

Observed branch: `main`; HEAD:
`c5fef6b18cd6b712b9b7c2f3feff2f1213f1aedc`.
Planning preflight independently confirmed 306 staged paths, 298 evidence paths,
and exact equality of those 298 worktree payloads with their selected index blobs.

| Frozen identity | SHA-256 |
| --- | --- |
| Raw `.git/index` | `ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d` |
| `git ls-files --stage -z` output | `e8549a7ff6dd1d143e0424b62794cdc47585b6cc789a53fd12a1d743105ce272` |
| `git diff --cached --binary --no-ext-diff` output | `90de707978bf11252ff54dca072574efeda7df048d30bd28b491feaa4d13c22e` |
| Staged path list | `d912ffa8a5ecbdf294168f75970edfbe6594e7e873c3fa52fce72e27fc28ffc4` |
| Original 298 evidence blobs | `c68e03c651f07d313515143d8502b7312ad0b0328ee91e57b8bd5d04d1450e76` |
| 1,743 protected worktree file identities | `80113eba59069bd4ac54d790bb45838c2575480d93bed237b530e248d3c0b1f7` |

Hash definitions use raw bytes, without text conversion. The staged path-list
hash covers `git diff --cached --name-only -z`. The evidence hash covers the
concatenation, in bytewise lexical path order, of each full repository-relative
UTF-8 path, one NUL byte, then that path's complete index blob bytes. For the
protected worktree hash, enumerate the sorted unique paths from
`git ls-files --cached --others --exclude-standard -z`, excluding only this plan
and `docs/work-packages/README.md`; concatenate for each path its UTF-8 path, NUL,
ASCII lowercase raw-file SHA-256 (or `ABSENT`), and LF. This covers existing
tracked/untracked source, evidence and handoffs; it is not a full Git-metadata or
ignored-file inventory. Run read-only Git with `GIT_OPTIONAL_LOCKS=0`.

The eight protected staged non-evidence paths are:

1. `docs/current.md`
2. `docs/plans/publication-remediation-tasks.md`
3. `docs/plans/publication-remediation.md`
4. `docs/review-snapshots/WP-PUB-01/wp-pub-01-2026-10-26-r01.json`
5. `docs/reviews/WP-PUB-01/wp-pub-01-2026-10-26-r01.md`
6. `docs/work-packages/publication/WP-PUB-01.md`
7. `src/ai_lifecycle/workflow/service.py`
8. `tests/unit/test_preexecution_diagnostics.py`

Pre-existing unstaged tracked changes include `.agent/PLANS.md`, `docs/current.md`,
`scripts/check_git_whitespace.py`, `scripts/verify.ps1` and
`tests/unit/test_git_whitespace.py`. Existing untracked governance plans,
validators/tests, reviews/snapshots and evidence are also protected. Do not absorb
them into this task. The cached and uncached diff stats at startup were 306 files
(234,123 insertions, 50 deletions) and five files (1,132 insertions, 65 deletions).
The latest current handoff still concerns accepted WP-GOV-01/COMMIT-A, while Git
HEAD is the later GOV-WP-001 adoption commit. That handoff is not a GOV-EP-004
execution grant and is deliberately left untouched by this narrower request.

## 3. Change boundary, owners and non-goals

This turn may write only this plan and the bounded alias entry in the registry.
No new package, provenance manifest, validator, unit test, review record, snapshot
or `docs/current.md` update belongs to this planning turn. Handoff is in this plan.

After plan review, acceptance and a separate implementation grant, the bounded
future subject is:

- `docs/verification-evidence/GOV-EP-004/`: one retained package, provenance,
  frozen inventory/diagnostic bindings, preservation journal and new verification
  evidence. New outputs must be clean text or lossless binary; do not generate
  another collection of whitespace-invalid logs. Original raw output may be
  stored losslessly in binary form with separately hashed clean descriptors.
- Exactly the 144 diagnosed paths within
  `docs/verification-evidence/WP-PUB-01/`, replaced only after retention succeeds.
- `scripts/check_wp_pub_evidence_package.py` and
  `tests/unit/test_wp_pub_evidence_package.py`.
- Bounded progress/results in this plan and its registry entry. Any later
  `docs/current.md` handoff needs an explicit additive scope preserving both its
  existing worktree overlay and staged WP-PUB-01 version; it is not in the current
  implementation write boundary.

The 154 clean evidence entry points and eight non-evidence paths remain protected
in both worktree and index. Existing review records/snapshots are immutable.
Any additional write outside this boundary requires separately resolved authority.

This is repository evidence tooling, not a Core or Plugin module. No product
public API, database ownership, Workflow state, transaction boundary or plugin
contract changes. Cross-module ownership and historical provenance remain as
specified by the existing architecture and contracts.

Non-goals: no evidence normalization or regeneration; no whitespace exemption,
allowlist, waiver, attributes/config override or policy modification; no
product-source, dependency, CI or shared-runner changes; no destructive DB or
migration rerun, database connection, credential access or infrastructure changes;
no publication, push, remote setup or SECURITY HOLD removal. No branch/worktree
change, stage/unstage/reset/stash, commit or push in plan/review. Historical failed
or successful checks are not rerun or reclassified by this storage migration.

## 4. Retained package and provenance contract

### 4.1 Deterministic retained representation

Create exactly one package at:
`docs/verification-evidence/GOV-EP-004/retained/WP-PUB-01-originals.tar.gz`.
It contains exactly the 298 original artifacts, including the 154 whose live
entry points remain unchanged. Archive existing binary/compressed artifacts as
their exact stored bytes; never decompress/recompress their inner contents.

Use USTAR tar plus one gzip stream, with bytewise lexical ordering of complete
repository-relative member names. Each member name is its original full logical
path beneath `docs/verification-evidence/WP-PUB-01/`. Members are regular files
only, with no directory entries, uid/gid 0, empty uname/gname, mtime 0, mode 0644,
no link target, no PAX/GNU extensions, fixed USTAR header encoding and canonical
zero padding/end records. Stored file mode metadata is separate from original
Git modes, which provenance retains. Pin the tar record padding convention.

Gzip uses mtime 0, empty filename, no optional name/comment/extra fields, compression
level 9, XFL 2 and OS 255. Freeze the Python 3.12/zlib implementation/version and
compression parameters in the build evidence. Rebuild twice from independently
read frozen originals under that recorded runtime; require byte-identical output.
A different compressor/runtime cannot silently establish a new package identity.
Check USTAR name/prefix representability and lengths first; failure stops work,
without truncation, renaming, PAX fallback or scope expansion.

Read payloads from the frozen selected blobs, cross-check worktree identity, and
verify the baseline evidence aggregate before building. Fixing tar/gzip metadata
does not alter any payload byte. Build into a new task-owned destination; existing
destinations fail closed. No source mutation occurs while preparing retention.

### 4.2 `evidence-package-v1` provenance

Canonical manifest:
`docs/verification-evidence/GOV-EP-004/provenance.json`.
Use `schema: "evidence-package-v1"`, UTF-8 without BOM, LF, final single newline,
no trailing whitespace, strict unique JSON keys and deterministic key/array order.
The task-specific profile defines these mandatory fields:

| Field | Required content |
| --- | --- |
| `task_id`, `work_package_id`, `source_directory` | GOV-EP-004, WP-GOV-02, original WP-PUB-01 evidence root |
| `source_candidate` | Original HEAD, raw/logical index hashes, staged path/patch hashes, 306-path count and 298-blob aggregate from section 2; original candidate/tree/manifest identities cited by historical evidence remain separate |
| `package` | Canonical repository-relative path, stored byte size and SHA-256, USTAR/gzip profile and fixed metadata |
| `originals` | All 298 original logical paths, member names, byte sizes, SHA-256, original Git modes, and affected-successor versus clean-retained role |
| `original_checksum_relationships` | All 346 original relationships, without dropping duplicates that represent distinct source claims |
| `successors` | Exact 144-path mapping, reference type, original identity, retained member, package and provenance locators |
| `authorization_reference` | Durable reference/quotation identifying the later actual implementation and replacement grant, separate from this planning instruction |
| `supersession_role` | Exactly `storage-reference-only; historical claims unchanged` |
| `created_at`, `build_runtime` | Actual observed timestamp and pinned compressor/runtime identity, not reconstructed history |

Each checksum relationship identifies the original declaring file and its raw
size/hash, syntax and unambiguous row/field locator, original target spelling,
resolved original logical target, algorithm, expected digest and applicable size.
Preserve original relative-resolution context and manifest/candidate namespaces;
do not retarget a historical checksum to a successor. Validate declared digests
against original retained target bytes, including relationships whose declaring
file itself becomes a successor. All 346 must be individually accounted for;
137 affected files with pins is not the relationship count.

M1 must reconcile the complete diagnosed relationship inventory with the 298-file
retention closure. Any endpoint outside that closure needs its existing immutable
source and independently bound identity to be explicitly accounted for, without
network/DB access or invented bytes. An unresolved endpoint, ambiguous syntax or
different count blocks implementation before replacements; it cannot be treated
as validated merely because a manifest repeats the expected hash.

No original digest is reassigned to new bytes. Package, original, provenance and
successor identities have distinct fields. Avoid a self-hash cycle: provenance
does not embed its own digest or successor-content digests; successors carry the
digest of the finalized provenance. A separate verification record may pin both.
The format is a GOV-EP-004 profile; do not modify earlier task validators/manifests
to make it a new universal schema. Hashes establish consistency, not approval.

## 5. Successor model and historical semantics

The affected set is exactly the 144 paths from the completed diagnosis, frozen
and pinned at M1. Use `evidence-reference-v1` JSON for suitable JSON entry points.
Replace other affected file classes with clean textual successor notices, even
when their original suffix was `.log`, `.txt`, `.bin`, `.py` or another format.
These are historical artifacts, not callable programs; never execute a retained
operator/helper or present a replacement as executable historical code.

Every successor identifies schema, kind `historical-evidence-reference`, task ID,
original logical path/member/size/SHA-256, canonical package path and stored hash,
provenance path and its raw SHA-256, and the storage-only supersession role.
Textual notices include the same descriptor in a parseable, uniquely delimited
JSON block and valid relative links where the format permits. They state that
the original report/checksum inventory/output is in the archive, historical claims
are unchanged, and migration neither reruns checks nor changes old verdicts.

All 144 replacements must be UTF-8 without BOM, LF-only, with one final newline
and no trailing whitespace. Derive references from finalized validated retention,
then compare their complete expected bytes. No partial ambiguous prose-only
redirects, package-only locators without members, external URLs or new whitespace
eligibility proofs. The 154 clean originals remain unchanged at their paths and
also have lossless copies in the package.

Historical consumers must read original manifests/checksums from the retained
namespace. Do not feed successor descriptors into old report parsers and infer
the old schema still applies. Existing WP-PUB-01 review evidence continues to
identify its original subject; only a fresh review covers this representation
change. Preserve every old review record, archive, claim and verdict as-is.

## 6. Dedicated validator and adversarial verification design

Implement only the dedicated script/test paths in section 3. Default validation
is read-only and offline, with no execution of archived code, no repair and no Git
mutation. Planned CLI, from the repository root:

```powershell
python -B scripts/check_wp_pub_evidence_package.py --manifest docs/verification-evidence/GOV-EP-004/provenance.json --retention-only
python -B scripts/check_wp_pub_evidence_package.py --manifest docs/verification-evidence/GOV-EP-004/provenance.json
python -B scripts/check_wp_pub_evidence_package.py --manifest docs/verification-evidence/GOV-EP-004/provenance.json --extract <new-absolute-scratch-directory>
```

`--retention-only` explicitly checks retention before successors exist and cannot
satisfy EP4-AC3/AC5 final validation. Default and extraction modes require all
successors and the clean-original preservation checks. Exit 0 means every required
check for that mode passed; any invalid input, unsafe path, unsupported capability
or technical read/decompression error is nonzero, distinctly reported. No missing
required check becomes a successful skip.

The script must contain **task-specific independent hard-coded pins**: all 298
path/size/SHA-256 identities, original candidate fingerprint, exact 144/154 sets,
and the complete 346 relationship inventory. Establish these from the frozen
source/diagnosis at M1, before generating provenance or replacing entry points.
Do not obtain expected values from the package/provenance under validation or
regenerate pins after tampering. Recompute the section 2 aggregate from that map
as an independent check. Final package/provenance identities are separately pinned
in verification/review evidence; tests must reject coordinated edits to manifest
and payload, not merely compare two mutually editable copies.

Required positive and negative behavior:

- Rebuild the deterministic archive from validated original members and compare
  complete gzip bytes, canonical headers/order/padding and stored size/hash.
  Decompress within hard bounds derived from pinned total sizes; reject extra
  streams, trailing data, truncation, invalid CRC and decompression bombs.
- Verify 298/298 roundtrip byte identities and all 346 original relationships,
  plus the exact successor set and the 154 unchanged live originals. Reject
  missing/extra/duplicate members, duplicate JSON keys, duplicate/case-aliased
  logical paths, wrong task/candidate/authorization or supersession identity,
  wrong reference destinations, altered originals, malformed checksums and count
  mismatches. Preserve historical statements even when they describe FAIL.
- Negative tests mutate one payload, manifest pins, relationship edge, successor,
  clean original and archive metadata/order; include coordinated manifest+payload
  tampering, missing/extra members, false positive counts and wrong source pins.
  Tests must use independent expectations and exercise actual failure behavior.
- Reject absolute/drive/UNC/backslash/dot/traversal paths, Windows device names,
  ADS/colon forms, trailing dot/space aliases, case collisions, symlinks, hardlinks,
  junctions/reparse points, devices and special tar entries. Check source and
  extraction ancestors; string prefix or `resolve()` alone is insufficient.
- Extraction is optional, only to an explicitly supplied NEW absolute scratch
  directory with an existing trusted parent, outside the repository/evidence
  roots. Validate everything before writing; reject an existing destination,
  including an empty one, and create each output exclusively without overwrite.
  Preserve the full logical member hierarchy under that destination. Never use
  unrestricted `extractall`. Prevent link/junction traversal at each directory
  and file operation, including replacement races, using appropriate no-follow
  or directory-handle controls; fail closed if this cannot be guaranteed.
  Preserve partial task-owned output on failure and report it; no automatic
  recursive cleanup, recovery into originals, or overwrite retry.
- Tests exercise actual junction rejection on Windows and symlink cases where
  supported, with a simulated adversarial path-control case for unavailable
  capabilities. A platform skip is disclosed and cannot stand in for the required
  Windows junction/no-overwrite proof. Use only newly owned temporary fixtures;
  no tests may mutate canonical evidence or access a DB/network resource.

## 7. Milestones, gates and staged-index preservation

The required lifecycle is:

```text
Plan authoring -> independent plan review -> human plan acceptance
-> separately authorized bounded implementation -> bounded verification
-> fresh independent implementation review -> human implementation acceptance
-> separately authorized index transition and GOV-EP-004 local Git recording
-> only then retry separately authorized WP-PUB-01 Git recording.
```

Review recording is a separate grant at each review stage. Use fresh unique v2
records in `docs/reviews/governance-GOV-EP-004/` and matching durable snapshots in
`docs/review-snapshots/governance-GOV-EP-004/`, under the storage convention. Distinct
plan and implementation review IDs/subjects must identify their actual contents.
The author/implementer cannot independently review their own subject. Plan PASS
does not review future code; implementation PASS does not supply human acceptance.

### M0 — Planning handoff (this turn)

- [x] Resolve PLAN-only authority, inspect canonical policy and actual Git state.
- [x] Capture frozen index/evidence/protected-worktree identities before edits.
- [x] Author this specification and bounded registry alias.
- [x] Complete final read-only documentation/governance and preservation checks.
- [x] Independent plan review and separately authorized recording (`gov-ep-004-2026-10-27-r01`).
- [x] Human acceptance of the exact reviewed plan (`Chấp nhận plan GOV-EP-004 / WP-GOV-02.`).

Stop at ACCEPTED; do not start M1 without explicit implementation authorization. The 306-path index is the frozen
diagnostic subject throughout plan/review. No stage, unstage, reset, stash,
refresh-index operation, broad `git add`, commit, branch/worktree or remote action.

### Adopted amendment M1-RAW-BASELINE-01 — 2026-10-27 (Asia/Bangkok)

[Adopted amendment](wp-pub-01-m1-raw-baseline-amendment.md) specifies conditional
re-baselining of the M1 raw-index execution control point following pre-baseline raw drift
classified under **B. SEMANTICALLY STABLE BUT RAW DRIFT UNPROVEN**:
- Historical plan raw-index pin `ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d`
  remains strictly preserved in historical plan, review records and provenance;
- Transition `ae312... -> 197099...` retains status `UNPROVEN`;
- The amendment does not prove stat-only causation and attributes no causal command/actor;
- Current stable raw index `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac`
  becomes the new authorized M1 execution control point;
- This is a NEW control point, not a reconstructed continuation of the historical pin;
- The historical M1 BLOCKED attempt remains BLOCKED evidence;
- Next implementation must re-enter M1 FROM THE START;
- Any subsequent raw-index byte drift fails closed and requires a fresh human governance decision;
- All independent semantic admission invariants (306 paths, complete write-tree, logical index,
  staged binary patch, staged path-list, 298 original evidence blobs and aggregate) remain mandatory preconditions;
- This acceptance grants NO staging, unstaging, reset, stash, commit, push, or publication.

Authority: direct human instruction **"Chấp nhận amendment M1-RAW-BASELINE-01 cho GOV-EP-004 / WP-GOV-02."**
Binds to independent review [`gov-ep-004-2026-10-27-r02`](../reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md) (verdict **PASS**)
and durable snapshot [`gov-ep-004-2026-10-27-r02.json`](../review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.json).

**ADOPTED; amendment human-accepted. Execution remains BLOCKED at M1 pending controlled re-entry. SECURITY HOLD ACTIVE.**

### M1 — Authorized source admission and independent pins (future)

After plan review/acceptance AND a bounded implementation grant covering retention
and exactly 144 replacements, check all eight DoR elements against live state.
Require the original HEAD, 306 selected paths/content/modes and all section 2
source fingerprints. Compare protected worktree overlays as well. Stop on drift;
do not silently update source pins or include unrelated changes.

Locate and hash-bind the completed diagnosis/navigation evidence, explicitly
enumerate the 144 affected and 154 clean paths, and reproduce the 346 relationships
and 137 affected pinned-file coverage from raw original checksum/manifest bytes.
If the prior diagnostic artifact is not available, a separately scoped read-only
reproduction must establish the same complete inventory before any subject
replacement. Counts alone or suffix/EOL heuristics are insufficient authority.
Save the exact 306-path source manifest and 298 original identities in clean new
GOV-EP-004 evidence; establish the validator's independent pins before packaging.
Do not run historical scripts or DB workflows to recreate their contents.

### M2 — Retention, validation and journaled replacement (future)

Implement the bounded validator/tests, build the single deterministic package and
provenance in fresh task-owned output, and complete retention-only validation,
two-build identity and extraction/roundtrip checks first. Record a journal of
original/successor hashes, per-path operations and preservation checkpoints.
Only then replace the exactly pinned 144 worktree entry points. Check the 154
clean originals and eight non-evidence paths after each batch. Run full default
validator mode and the bounded checks in section 8. The source index stays
byte-identical throughout implementation and verification before transition.

### M3 — Verification, fresh review and acceptance (future)

Require EP4-AC1/2/3/5/6, the worktree part of AC4, and a non-mutating proof for the
eventual selected candidate. The still-frozen canonical cached gate may retain its
known 118,980 findings: disclose this as the expected untransitioned subject, not
a fresh PASS. A prospective cached result must be labeled with its independent
candidate, not attributed to the unchanged canonical index. Obtain fresh
independent implementation review PASS and explicit human acceptance before any
Git recording grant. Record AC4's final canonical cached result after the separately
authorized transition; any mismatch returns to review/acceptance as appropriate.

### M4 — Separately authorized index transition and local Git recording (future)

**GOV-EP-004 MUST be recorded as its own local commit before WP-PUB-01. Do not
combine the two commits.** Acceptance alone does not authorize staging or commit.

Before transition, present the reviewed explicit-path manifest and preservation
proof for human authorization. Only that later grant may update the 144 successor
index entries and separately named GOV-EP-004 artifacts. Do not update the 154
clean evidence blobs, eight non-evidence WP-PUB-01 blobs or unrelated entries.
Never use `git add .`, `git add -A`, directory-wide staging, unstage/reset/stash,
or a default commit that consumes the whole populated index.

The eventual GOV-EP-004 commit's selected delta must contain only the explicitly
authorized GOV-EP-004 artifacts and 144 successors. Because those predecessor
paths are currently staged additions, a path-limited recording must keep the
remaining **162 WP-PUB-01 index blobs/modes** (154 clean evidence + eight others)
intact and uncommitted. Specify and approve the exact path-limited recording
procedure before executing it; recheck all excluded entries before/after. This
plan grants no alternate-index preparation or Git operation now. A plain commit
of the 306-path index would violate the two-commit requirement.

Validate the selected commit manifest and unchanged-policy cached gate before
recording. After the GOV-EP-004 commit, verify its actual parent/tree/delta and
the remaining WP-PUB-01 selected subject. Original HEAD/raw index hashes then
become historical source provenance; only the explicitly authorized transition
may change them. Retain the before/after mapping, do not overwrite the baseline.
Only after that successful separate local commit may a fresh WP-PUB-01 recording
attempt be considered under its own exact Git grant and fresh gate results.
No push or publication follows either local commit.

## 8. Acceptance criteria and verification route

| ID | Required observable result |
| --- | --- |
| EP4-AC1 | One deterministic retained package reconstructs 298/298 original byte strings, paths, sizes and hashes, with two independent builds byte-identical. |
| EP4-AC2 | All 346 original checksum/manifest relationships validate in their original namespace; all original declaring bytes and claims remain retained. |
| EP4-AC3 | Exactly 144 affected entry points are valid clean successors; all 154 clean originals remain byte-identical at their existing paths. |
| EP4-AC4 | Worktree and eventual actual cached whitespace policy gates PASS/0, zero ineligible findings, no validation errors, under unchanged policy; preserve raw native diagnostics separately. |
| EP4-AC5 | Dedicated validator and unit tests PASS, including roundtrip, coordinated tampering, exact-membership, successor and safe-extraction/no-overwrite rejection cases. |
| EP4-AC6 | All eight staged non-evidence WP-PUB-01 paths, 154 clean evidence originals and unrelated repository state are preserved; frozen index stays identical until the separately authorized transition. |
| EP4-AC7 | Fresh independent implementation review PASS for exact implementation and verification subject; separately authorized immutable v2 record/archive retained. |
| EP4-AC8 | Explicit human acceptance identifies the reviewed implementation before Git recording; index transition/commit have separate exact human authorization. |

Planning-safe checks now: offline UTF-8/LF/trailing-whitespace/final-newline QA and
relative-link/anchor checks for the new plan and bounded registry addition;
read-only `python -B scripts/check_agent_state.py`; exact before/after HEAD,
index, staged-path/patch/evidence and protected-worktree comparisons. Existing
registry lines retain their original bytes/EOLs; only the new bounded entry is
required to be LF. No product tests, full runner, extraction, packaging, DB or
cached policy rerun is needed to author this plan. Do not claim existing FAIL is
fixed by documentation.

Future bounded implementation commands, after the required grants, from repository
root using the existing trusted environment (no dependency install/sync):

```powershell
& .\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_wp_pub_evidence_package.py
& .\.venv\Scripts\python.exe -B -m ruff check --no-cache scripts/check_wp_pub_evidence_package.py tests/unit/test_wp_pub_evidence_package.py
& .\.venv\Scripts\python.exe -B -m ruff format --check --no-cache scripts/check_wp_pub_evidence_package.py tests/unit/test_wp_pub_evidence_package.py
& .\.venv\Scripts\python.exe -B -m mypy scripts/check_wp_pub_evidence_package.py tests/unit/test_wp_pub_evidence_package.py
python -B scripts/check_agent_state.py
python -B scripts/check_git_whitespace.py --worktree --json
```

Use the validator commands in section 6 for both pre-replacement retention-only
and final validation, plus extraction into a fresh explicitly supplied scratch
destination. Apply the checkpoint-verification skill at code verification time.
Check existing evidence-package/whitespace unit regressions read-only as warranted
by the implemented interfaces; do not edit their pre-existing overlays or invoke
fixtures with DB effects. No product integration/contract/architecture behavior
changes or migrations are part of this task.

This task explicitly selects bounded offline verification rather than a full
runner/DB rerun. `& .\scripts\verify.ps1` in Windows PowerShell 5.1 remains the
repository standard for any separately required full code-delivery qualification;
this plan grants no DB target or such full-run invocation. Historical full-run
PASS is not fresh package verification, and bounded package PASS is not a new
product full-suite claim. A later broader qualification requirement must resolve
its exact invocation/resources separately, without weakening any existing gate.

Before index-transition authorization, any prospective selected-tree check needs
its own bounded preparation scope, a fresh non-overwriting independent candidate
and exact manifest identifying the projected 144 updates/GOV artifacts. It must
not change the source index or include user overlays. Validate using unchanged
tooling and report candidate identity and raw/policy exits. After authorized
transition, run the actual canonical cached gate:

```powershell
python -B scripts/check_git_whitespace.py --cached --json
```

Retain command, native exit, policy exit, subject fingerprints and complete
findings/errors for each applicable check. Required FAIL/error/unsupported safety
proof blocks advancement; disclose SKIPPED with reason, never promote it to PASS.
No automatic migration/reset, fixture cleanup of existing data, evidence repair,
whitelist or historical log rewrite to make a check pass.

## 9. Recovery, risks and decisions

No schema migration applies. Recovery concerns evidence representation only.
The retained package plus pinned inventory is the lossless recovery source, but
restoration to original live paths is not part of optional scratch extraction.
On interrupted replacement, retain package/provenance/journal/partial outputs,
verify the unchanged index and clean/non-evidence subjects, report exact paths
completed and stop. A later bounded resumption grant must validate both predecessor
and successor pins; no overwrite retry, reset/stash or automatic rollback.

Risks and stop conditions:

- Diagnostic counts without the exact affected-path/relationship inventory are
  insufficient for M1 admission. Capture that inventory from the diagnosed frozen
  subject before changes; do not fabricate links or a previous review identity.
- Original manifests may point through nested relative contexts; blanket JSON
  rewriting or checksumming successors would destroy original provenance.
- USTAR/path-budget limits, compression-runtime differences and unsafe extraction
  controls must fail closed. They do not authorize format or platform-policy changes.
- The large dirty workspace and staged `docs/current.md` overlay make broad
  staging/committing unsafe. AC6 and the explicit commit manifest are mandatory.
- Existing review snapshots describe historical bytes; successor replacement
  must not rebind them. If unchanged-policy integrity rejects the proposed
  representation, stop for a human decision without editing policy or old records.
- This plan has no accepted architectural deviation or human plan acceptance.
  Material design conflicts go to the human after independent review; ordinary
  bounded implementation details remain with the later authorized implementer.

## Progress

- [x] 2026-10-27: planning-only request and immutable baseline recorded.
- [x] 2026-10-27: retained format, provenance, successors, dedicated validation,
  acceptance criteria and separate Git sequence specified; no package implemented.
- [x] Final planning verification recorded below.
- [x] Independent plan review PASS (`gov-ep-004-2026-10-27-r01`) and human plan acceptance.
- [x] M1-M3 implementation/verification under separate authority.
- [x] Fresh implementation review PASS (`gov-ep-004-2026-10-28-r01`) and human acceptance.
- [ ] Separate index transition/GOV-EP-004 local commit; then WP-PUB-01 retry.

## Surprises & Discoveries

The initial read-only governance checker returned **PASS / exit 0**, with the
existing `LEGACY_FORMAT` warning and four `SUPPLEMENTAL_PATCH` warnings. The actual
staged subject confirms 298 evidence artifacts plus eight other paths, and all
298 worktree payloads match their selected blobs. The latest `docs/current.md`
entry concerns the older foundation acceptance; Git is already at GOV-WP-001.
No derived pointer or historical acceptance is refreshed in this operation.
Read-only USTAR name/prefix admission also passed for all 298 original logical
paths; the longest UTF-8 path is 190 bytes. No archive was built for this check.

## Decision Log

- 2026-10-27, human planning instruction: retain all 298 originals, replace exactly
  144 invalid entry points, no normalization/exemption, and stop after planning.
- 2026-10-27, human requirement: deterministic USTAR+gzip, independent task pins,
  all 346 relationships, and separate GOV-EP-004-before-WP-PUB-01 local commits.
- 2026-10-27, planning author proposal: reuse the registry's existing governance
  alias-to-ExecPlan precedent for WP-GOV-02, keeping one specification and no
  duplicate taskboard. Detailed format/CLI choices above await plan review and
  human acceptance; they are not recorded as accepted architectural decisions.
- 2026-10-27, human plan acceptance: GOV-EP-004 / WP-GOV-02 plan accepted based on
  independent review `gov-ep-004-2026-10-27-r01` PASS with non-blocking notes.
  Implementation NOT STARTED; implementation requires a separate explicit grant.
- 2026-10-27, human amendment acceptance: Amendment M1-RAW-BASELINE-01 adopted under direct human instruction
  "Chấp nhận amendment M1-RAW-BASELINE-01 cho GOV-EP-004 / WP-GOV-02.", bound to independent review
  `gov-ep-004-2026-10-27-r02` PASS. Authorizes `197099...` as new M1 execution control point upon controlled
  re-entry; historical pin `ae312...` and unproven transition status preserved; M1 execution remains BLOCKED
  until separately authorized controlled M1 re-entry from the start.
- 2026-10-28, human implementation acceptance: GOV-EP-004 / WP-GOV-02 implementation accepted under direct human instruction "Chấp nhận implementation GOV-EP-004 / WP-GOV-02.", bound to independent review `gov-ep-004-2026-10-28-r01` (verdict PASS WITH NON-BLOCKING NOTES) and durable snapshot `gov-ep-004-2026-10-28-r01.json`. Milestones M1–M3 complete; implementation ACCEPTED. Milestone M4 index transition and local Git recording remain pending separate explicit authorization; frozen Git index and protected state (especially `docs/current.md`) strictly preserved; isolated GOV-EP-004 commit must precede WP-PUB-01 retry; SECURITY HOLD ACTIVE.

## Verification results

| Check / subject | Result and limitation |
| --- | --- |
| Startup Git/history and source inventory | PASS: stated HEAD; 306 staged paths, 298 original evidence blobs, eight other paths; worktree/index evidence equality. |
| Initial `python scripts/check_agent_state.py` | PASS / exit 0; existing one legacy and four supplemental-patch warnings; integrity only, not authority. |
| Final document/link QA | PASS / exit 0: strict UTF-8, LF, trailing-whitespace/EOF/fence checks; 17 local links/anchors resolve. Registry has one added LF row; removing it reconstructs the original SHA-256 `e7109ae48f7e5511b85e6c5bede111baecb405e867921a4fd33372d109a4fc1f`. |
| Scoped raw Git whitespace QA | PASS: registry `git diff --check` exit 0; new-plan `git diff --no-index --check -- NUL <plan>` exit 1 with empty stdout/stderr (addition difference, zero whitespace diagnostics). |
| Final `python -B scripts/check_agent_state.py --json` | PASS / exit 0, `status: PASS`; only the same five existing warnings (one LEGACY_FORMAT, four SUPPLEMENTAL_PATCH), no errors. |
| USTAR path representability, read-only | PASS / exit 0: 298/298 names fit USTAR, no unrepresentable member; maximum 190 UTF-8 bytes. No packaging executed. |
| Final frozen-index/protected-worktree comparison | PASS / exit 0: all eleven comparison fields match pre-edit values in section 2, including HEAD, raw/logical index, staged path list, staged patch, 306-path count, all 298 original evidence blobs and 1,743 protected worktree identities. |
| Packaging, extraction, validator/unit tests, full runner, DB, cached policy rerun | NOT RUN: outside this planning turn. Original cached blocker remains. |
| Independent plan/implementation review, human acceptance, Git recording | NOT PERFORMED; separate gates/grants required. |

## Outcomes & Retrospective

The deliverable is a planning specification and bounded discovery mapping only.
Exact repository write scope: this new plan and one added WP-GOV-02 row in
`docs/work-packages/README.md`. No pre-existing registry byte changed. The raw
index SHA-256 before and after is
`ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d`;
logical entries, staged paths/content and patch hashes also match section 2.
No retained package, successor, validator or test has been implemented. Original
evidence and the index remain the frozen diagnostic subject. The next operation
is a **fresh independent plan review of GOV-EP-004 / WP-GOV-02**; recording that
review and human plan acceptance are separate. Stop at **READY_FOR_REVIEW**.
No implementation, index transition, commit, push or SECURITY HOLD change follows
this handoff.

## M2-M3 execution handoff — 2026-10-28 (Asia/Bangkok)

This section supersedes historical planning-only status prose for the current
execution. It changes no accepted representation, invariant or Git gate.

- Authority: the human explicitly authorized M2-M3 implementation and bounded
  verification, including in-scope fixes, stopping at READY_FOR_REVIEW or a genuine
  blocker. The exact instruction is in
  [implementation-authority.json](../verification-evidence/GOV-EP-004/implementation-authority.json).
  No staging, commit, push, publication or Docker/DB operations are authorized.
- M1: fresh admission PASS, exact 306 selected paths and 298 original identities;
  [source-admission.json](../verification-evidence/GOV-EP-004/source-admission.json)
  retains the successful report, including the two adopted amendments and dual
  protected-state accounting. Historical raw transition remains UNPROVEN and
  previous BLOCKED attempts remain historical BLOCKED evidence.
- M2 implementation: dedicated validator and adversarial tests implemented.
  Independent original/checksum/affected pins were established before packaging.
  Initial unit run found a native metadata-only directory-handle race; fixed by
  requesting directory-read access, then rerun: **65 passed, 1 disclosed native
  symlink privilege skip**. Both actual junction cases, no-overwrite and held-handle
  directory-swap tests PASS. No replacement occurred before this fix.
- Retention: two independent reads/builds match byte-for-byte; 298 original blobs
  equal the worktree and all 346 checksum relationships validate. The one canonical
  archive is 3,253,364 bytes, SHA-256
  `7a82736b5c6166c6a0e08f0f4eddc9930e276fd007686d529b5fafb942411bc8`.
  Retention-only CLI/API and pre-replacement extraction roundtrip PASS for all
  298 originals. Exactly 144 successors were then completed in six journaled
  24-path batches; every per-path intent/completion and batch preservation check
  is retained. Full default validator PASS: 298 originals, 346 relationships and
  144 exact successors; all 154 clean originals and eight non-evidence paths remain
  intact. M2 is IMPLEMENTED; M3 qualification remains in progress.
- Latest pre-replacement suite after strict nested JSON-type, injected-output and
  exclusive predecessor/truncation regressions: **71 passed, 1 disclosed native
  symlink privilege skip (1314)**. Both actual junction tests, directory-swap,
  no-overwrite and simulated unsupported-capability cases PASS. Source hashes
  bind this run; unchanged primary implementation reuses it during M3.
- Static checks: Ruff lint/format and strict mypy PASS for the new validator/test.
  Existing policy, runner, product code, immutable reviews and docs/current.md are
  unchanged. The pre-M2 accepted plan/registry bytes are retained losslessly in
  the new task evidence directory before these authorized progress updates.
- Preservation: every observed raw-index checkpoint remains
  `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac`;
  selected entries/path/patch fingerprints match. No canonical index operation.

M3 bounded qualification PASS: Ruff lint/format, strict mypy, final validator,
final native extraction/roundtrip, fresh governance checker and worktree policy
gate. The source-bound 71-pass/one-skip suite is reused from this same attempt.
Governance exit 0, zero errors/five historical compatibility warnings. Worktree
raw/policy exits 0/0, zero findings/errors. Complete command/native output and
subject bindings are in
[verification/m3-r01](../verification-evidence/GOV-EP-004/verification/m3-r01/summary.json).
The 1,607 pre-existing paths outside the 144 replacements and two progress
documents match their original M1 hashes; raw index and staged fingerprints match.

Final selected-tree proof/readiness:
[review-readiness.json](../verification-evidence/GOV-EP-004/verification/review-readiness.json)
is created only after the independent directory proof and final preservation
pass. It binds the full per-path snapshot and
[proof archive](../verification-evidence/GOV-EP-004/verification/selected-tree-proof.json.gz).
The proof creates no index/commits and checks both the full projected selection
and GOV-EP-004-only delta using read-only Git object comparisons plus unchanged
governance/whitespace integrity routines. Its two named new self-evidence files
are outside their own input tree and receive separate exact-byte clean/raw QA.
READY_FOR_REVIEW applies only when that final readiness record says so; until
then the selected-tree proof remains the outstanding verification step.
The canonical cached
subject stays frozen with its known 118,980 findings; no fresh cached PASS is
claimed. Independent implementation review/human acceptance remain separate.
Next on READY_FOR_REVIEW: fresh independent implementation review of the exact
implementation/evidence. No review record, human acceptance or M4 permission is
created by this implementation session.
docs/current.md retains its exact adopted current identity; this
authorized ExecPlan/registry handoff is the resumption source. SECURITY HOLD ACTIVE.

## M4 isolated local Git recording ? 2026-10-28 (Asia/Bangkok)

The human explicitly authorized **GOV-EP-004 M4 only: selective Git index
transition and isolated local commit**, with the frozen 306-path baseline,
144 successors, preservation of the other 162 WP-PUB-01 staged entries,
required integrity/whitespace gates, and no WP-PUB-01 commit or publication.
This dated execution receipt supersedes the earlier pending-M4 narrative only
for that authorized local operation; prior evidence remains historical.

- Local commit: `1b893beeec0dda1ceaa6017e1f4816f4507e8f9f`.
- Parent: `c5fef6b18cd6b712b9b7c2f3feff2f1213f1aedc`.
- Actual tree: `5180364b34838dc78153e031881956fb88764e1c`, matching the
  independently checked candidate and explicit manifest.
- Exactly 194 committed paths: 144 successors and 50 GOV-EP-004 artifacts.
  Recording used `git commit --only --pathspec-from-file=... --pathspec-file-nul`;
  no broad staging/default commit was used.
- Pre-transition admission PASS: exact 306 paths, raw index `197099a9...`,
  complete tree, logical index, staged binary patch/path-list, all 298 original
  blobs and their aggregate. The historical `ae312... -> 197099...` transition
  remains UNPROVEN; no old failure was reclassified.
- Dedicated final package validator PASS: 298 originals, 346 checksum
  relationships, 144 exact successors and 154 unchanged clean originals.
- Pre-commit governance PASS with the five existing compatibility warnings.
  Working-tree, transitioned canonical cached and isolated GOV-only cached gates
  PASS, native/policy exits 0, zero findings and no integrity errors.
- Actual parent/tree/path delta, all 162 remaining staged modes/blob IDs and all
  1,793 pre-existing worktree files verified unchanged by the commit. Only this
  additive post-commit handoff changes a worktree file afterward; it stays
  **unstaged**, outside the completed commit. `docs/current.md` remains protected
  byte-for-byte in worktree and index; no new handoff is written there.

The [M4 evidence directory](C:/Users/Nguyen/AppData/Local/Temp/gov-ep-004-m4-shared-20261028-r01/)
retains `baseline.json`, original index bytes, the exact `commit-manifest.json`,
per-command native outputs, transition/commit mapping and `commit.json`.
The [final post-commit result](C:/Users/Nguyen/AppData/Local/Temp/gov-ep-004-m4-shared-20261028-r01/result.json)
is created only after the post-commit governance, actual canonical cached and
working-tree gates pass and preservation is rechecked. It binds this additive
handoff separately from the unchanged commit subject.

Execution-environment failures remain retained: sandbox ownership rejection,
an unreadable sandbox-private scratch path, a scratch alternates-path CRLF error,
and a long scratch path rejected on native Git stderr. Fresh scratch candidates
corrected only invocation/output setup; no policy, repository Git configuration,
accepted subject or canonical index entry was repaired to bypass a failed gate.
The successful isolated candidate is retained at `C:/g4m403`.
No historical product tests, full runner, Docker or database operation was rerun.

Next action after the linked final result passes: **STOP**. No WP-PUB-01 recording
retry is authorized by this M4 grant. **SECURITY HOLD ACTIVE; no push, remote
configuration or publication.**
