# GOV-EP-004 amendment M1-PROTECTED-ACCOUNTING-01 — Authorized post-baseline governance handoff accounting for docs/current.md

Created 2026-10-27 (Asia/Bangkok). Parent task **GOV-EP-004 / WP-GOV-02**.
**ADOPTED / ACCEPTED; amendment specification human-accepted on 2026-10-27.**
Bound to independent review [`gov-ep-004-2026-10-27-r03`](../reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r03.md) (verdict **PASS WITH NON-BLOCKING NOTES**)
and durable snapshot [`gov-ep-004-2026-10-27-r03.json`](../review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r03.json).
The accepted parent plan and adopted M1-RAW-BASELINE-01 remain accepted; execution remains **BLOCKED at M1** pending separately authorized controlled M1 re-entry from the start.
**SECURITY HOLD ACTIVE; no publication authorized.**

## Authority, objective and exact write boundary

Direct human instruction in this authoring turn:

> Soạn một amendment hẹp cho GOV-EP-004 để xử lý protected-state accounting gap vừa được forensic xác minh.
>
> Không retry M1.
> Không implementation.

This proposes a narrow accounting rule for the existing authorized acceptance
handoff in `docs/current.md`. Forensic conclusion:
**B. AUTHORIZED DELTA BUT CONTRACT DOES NOT ACCOUNT FOR IT**.
Subsequent direct human acceptance instruction:

> Chấp nhận amendment M1-PROTECTED-ACCOUNTING-01 cho GOV-EP-004 / WP-GOV-02.

Official human acceptance adopts this amendment specification for authorized post-baseline governance handoff accounting for `docs/current.md`, bound to independent review [`gov-ep-004-2026-10-27-r03`](../reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r03.md) (verdict **PASS WITH NON-BLOCKING NOTES**) and durable snapshot [`gov-ep-004-2026-10-27-r03.json`](../review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r03.json).

Adopted human acceptance terms:
1. Historical protected aggregate remains strictly preserved as `80113eba59069bd4ac54d790bb45838c2575480d93bed237b530e248d3c0b1f7`.
2. Historical `docs/current.md` identity remains strictly preserved: size 143,958 bytes, SHA-256 `c680cc137ea52c644b6afb3d8d3a471ce8e50649926126c8183cbbef63fb287d`.
3. Current authorized `docs/current.md` state is bound exactly: size 146,889 bytes, SHA-256 `c776e252f30930758b0fa6640bf2eded606aafc0b906b159c7fe10b026db22c1`, exact authorized handoff block 2,931 bytes, block SHA-256 `1538029db9f89b1d893b26e4f98ece54ac33e0c697fc8665267c7274e60a2d33`, byte range `[25:2956]`.
4. M1 admission following acceptance must prove simultaneously:
   - Historical projection reconstructs `80113eba59069bd4ac54d790bb45838c2575480d93bed237b530e248d3c0b1f7`.
   - Current authorized `docs/current.md` matches exact authorized bytes/hash (`146889` bytes, `c776e252...`).
   - Current aggregate on the same 1,743-path set matches `a7600d386ce808475eb1b0559f4cfb4c62abdc04917bacb7eefe66dd0e01a1c3`.
   - Remaining 1,742 protected paths retain their historical hashes exactly.
5. This amendment does NOT exclude `docs/current.md` wholesale, create a blanket governance waiver, permit future `docs/current.md` drift, redefine the historical baseline, or change global protected-state policy.
6. M1-RAW-BASELINE-01 remains fully in force: historical raw transition remains UNPROVEN; authorized raw execution control point remains `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac`; every future raw-index drift fails closed.
7. Earlier M1 BLOCKED attempts remain strictly BLOCKED historically; subsequent execution requires fresh controlled M1 re-entry FROM THE START under separate authorization.
8. This acceptance grants NO implementation of M2–M3, staging, unstaging, reset, stash, index transition, commit, push, or publication.

The only repository write subject is this new document:
`docs/plans/wp-pub-01-m1-protected-accounting-amendment.md`.
Existing parent plan, previous amendment, registry, handoff, reviews/snapshots,
evidence, source/tests/scripts and index retain their bytes. Results and handoff
are contained here. No M1 retry, package/successor/validator/test implementation,
stage/unstage/reset/stash/checkout, commit/push/remote/publication is authorized.

Governing sources are the [accepted parent plan](wp-pub-01-evidence-provenance-remediation.md),
[accepted M1-RAW-BASELINE-01](wp-pub-01-m1-raw-baseline-amendment.md),
[AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
[task execution contract](../agent/task_execution_contract.md),
[review contract](../agent/review_contract.md) and
[review storage convention](../reviews/README.md).
This task-specific rule changes only protected-state accounting for the one bound
handoff. No global provenance/whitespace policy, product/API, Core/Plugin,
Workflow-state, schema or migration change applies.

## 1. Immutable historical proof and exact authorized current state

| Identity | Exact value |
| --- | --- |
| Historical protected set | 1,743 paths |
| Historical protected aggregate | `80113eba59069bd4ac54d790bb45838c2575480d93bed237b530e248d3c0b1f7` |
| Sorted protected path-list SHA-256 | `d6e3f024baf7f0702a67a90c6499a476d196cf85fbddbec9588876ebdf77e84f` |
| Current aggregate on the SAME exact set | `a7600d386ce808475eb1b0559f4cfb4c62abdc04917bacb7eefe66dd0e01a1c3` |
| Added / removed protected paths | 0 / 0 |
| Modified-byte protected paths | Exactly one: `docs/current.md` |
| Historical `docs/current.md` size | 143958 bytes |
| Historical `docs/current.md` SHA-256 | `c680cc137ea52c644b6afb3d8d3a471ce8e50649926126c8183cbbef63fb287d` |
| Authorized current `docs/current.md` size | 146889 bytes |
| Authorized current `docs/current.md` SHA-256 | `c776e252f30930758b0fa6640bf2eded606aafc0b906b159c7fe10b026db22c1` |
| Exact authorized addition | 2931 bytes |
| Addition SHA-256 | `1538029db9f89b1d893b26e4f98ece54ac33e0c697fc8665267c7274e60a2d33` |

The addition is the official handoff recording human acceptance/adoption of
M1-RAW-BASELINE-01 for GOV-EP-004 / WP-GOV-02. The recorded human instruction is:

> Chấp nhận amendment M1-RAW-BASELINE-01 cho GOV-EP-004 / WP-GOV-02.

This lineage is retained by the [accepted amendment](wp-pub-01-m1-raw-baseline-amendment.md),
[parent adoption note](wp-pub-01-evidence-provenance-remediation.md),
[current handoff](../current.md), [review r02](../reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md)
and [snapshot r02](../review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.json).
The canonical records date acceptance to 2026-10-27. The exact timestamp of the
human message was not recovered; file modification times are not that timestamp.

Forensic proof establishes that removing only this acceptance block in memory
reconstructs the exact historical size/hash, and substituting only its historical
hash reconstructs the historical aggregate. No evidence original changed and no
protected path replacement occurred. Neither fact retrospectively passes M1.

Preserve the historical aggregate and historical file identity forever as
historical proof. Do not erase/replace them, redefine the 1,743-path set, exclude
`docs/current.md` wholesale, declare historical bytes current, or treat the current
aggregate as a new historical baseline.

## 2. Exact historical inventory source and hashing algorithm

The pin originated in the GOV-EP-004 ExecPlan authoring turn, session
`01a17ccd-8fa4-7321-afad-c0053d8468e2`. An inline Python command was dispatched at
`2026-10-27T10:02:21.706Z`; output returned at `2026-10-27T10:02:28.409Z`.
No internal measurement timestamp was emitted. Do not invent a more precise time.

Retained source:
`C:/Users/Nguyen/.codex/sessions/2026/10/27/rollout-2026-10-27T17-00-09-01a17ccd-8fa4-7321-afad-c0053d8468e2.jsonl`,
command line 71 and result line 74. The inline script enumerated sorted unique raw
paths from `git ls-files --cached --others --exclude-standard -z`, excluding only
the original planning subjects (parent plan and registry). Later governance
artifacts were absent from that original inventory.

A complete independent historical map reproducing this exact pin is retained at:

`C:/Users/Nguyen/.codex/visualizations/2026/10/27/01a17cf9-6298-78a2-887e-eb659b0bed19/m1-raw-baseline-amendment-authoring/before.json`

Required report raw SHA-256:
`fc921988e01e33af655aaa3c50a98c229c94beed483e68920f471c8145546a9d`.
Embedded observation: `2026-10-27T13:42:30.312846+00:00`.
The producing `m1_raw_amendment_preflight.py` in that session's parent directory
has SHA-256 `455a77224704f247a7a86c9a77a25be379b60b115f2718d4e418b7e1b28ebfdb`.
Read these historical artifacts; do not execute the report-writing script or
overwrite its outputs as an admission shortcut.

Verify the report hash and parse strict JSON with unique keys. Obtain its
`all_existing_files` map and remove exactly these four existing entries, as
defined by that script and the accepted previous amendment:

1. `docs/plans/wp-pub-01-evidence-provenance-remediation.md`
2. `docs/work-packages/README.md`
3. `docs/reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r01.md`
4. `docs/review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r01.json`

Require all four to exist before removal, exactly 1,743 remaining paths, and both
section 1 historical pins. This reconstructs the original map; it is not permission
to exclude four paths from an arbitrary current map. Never derive expected
historical hashes from current files or a newly generated manifest. Missing or
changed source proof BLOCKS verification. A relocated byte-exact report copy is
usable only if it matches the same independently pinned raw report hash.

For path-list hashing, sort complete repository-relative UTF-8 path byte strings
lexicographically; concatenate each followed by NUL, including the last.
For the aggregate, concatenate in that order:

```text
UTF8(path) || NUL || ASCII(lowercase SHA256(raw file bytes), or ABSENT) || LF
```

SHA-256 the complete concatenation. No BOM, EOL conversion, formatted console
text or Git blob substitution. Mode, timestamp and file type are not bound by
this content-only algorithm: do not infer historical type/mode continuity.
Applicable staged-mode and path/link safety checks remain separate requirements;
do not follow live symlinks/junctions to satisfy a content hash.

## 3. Proposed historical projection procedure and dual preservation

This rule may satisfy the protected-state part of M1 only after independent
amendment review, explicit human acceptance and separately authorized fresh
controlled M1 re-entry. Read-only authoring verification below is not admission.

1. Confirm `GIT_OPTIONAL_LOCKS=0` before every Git read and directly measure raw
   canonical `.git/index` before the bounded batch. Require section 5's raw pin.
2. Load and independently verify section 2's frozen map and exact path-set hash.
   Enumerate current repository paths under the same Git inventory rules; account
   individually for section 4's governance artifacts and any separately authorized
   later review artifacts. Reject unexplained additions/removals/replacements.
   Do not filter paths until a convenient count matches.
3. Read every original protected path as raw current bytes with file/ancestor
   link checks. Require **each of the other 1,742 paths** to match its historical
   hash. Missing, changed, replaced or unsafe members BLOCK. All 298 evidence
   originals independently retain the parent's selected-blob equality requirements.
4. Require current `docs/current.md` to be exactly 146889 bytes and SHA-256
   `c776e252f30930758b0fa6640bf2eded606aafc0b906b159c7fe10b026db22c1`.
   No other current hash is accepted, including the historical hash.
5. Independently compare the delta to Appendix A's exact bytes. Require the file's
   25-byte prefix to be UTF-8 `# Current project state\n\n`.
   Require bytes `[25:2956]` (zero-based, end-exclusive) to equal the appendix
   payload exactly, with length 2931 and SHA-256
   `1538029db9f89b1d893b26e4f98ece54ac33e0c697fc8665267c7274e60a2d33`.
   No semantic-only Markdown parse, whitespace normalization, global replacement,
   duplicate block or alternative acceptance handoff is permitted.
   Construct `current_bytes[:25] + current_bytes[2956:]` **in memory only**.
   Require size 143958 and SHA-256
   `c680cc137ea52c644b6afb3d8d3a471ce8e50649926126c8183cbbef63fb287d`.
6. Require current aggregate over the same frozen set to be exactly
   `a7600d386ce808475eb1b0559f4cfb4c62abdc04917bacb7eefe66dd0e01a1c3`.
   Copy its hash map in memory, substitute only the bound historical
   `docs/current.md` hash, and require projected aggregate
   `80113eba59069bd4ac54d790bb45838c2575480d93bed237b530e248d3c0b1f7`.
7. Re-read current identities, exact inventory and raw index after the batch.
   Require no drift. Record actual times, independent source-map identity,
   individual comparisons, exact authorized block, current and projected
   aggregates in separately authorized admission evidence.

Admission must prove BOTH:

- **A — Historical projection integrity:** exact original set/historical hashes
  reconstruct `80113e...`.
- **B — Current authorized preservation:** live `docs/current.md` retains the exact
  authorized bytes/`c776e2...` and current aggregate remains `a7600d...`.

Neither assertion substitutes for the other. Projection is a verification model
only. Never rewrite, restore or materialize historical `docs/current.md` into the
repository or index. No future arbitrary handoff edit is authorized.

## 4. Exact governance accounting and lineage

These pre-authoring identities remain protected. Hashes establish consistency,
not new write authority or authorship. Existing reviews/snapshots are immutable.

| Repository-relative path | Bytes | Current raw SHA-256 |
| --- | ---: | --- |
| `docs/plans/wp-pub-01-evidence-provenance-remediation.md` | 42125 | `451412f383efdb3cb2a619d8c34dd166211d1249a679524bb26b2154447a7f91` |
| `docs/work-packages/README.md` | 6603 | `573234073fc6ab34c29411933b942d424ebce960dce74fcd92ac1a9a366c8bcf` |
| `docs/plans/wp-pub-01-m1-raw-baseline-amendment.md` | 19663 | `039a46c8135c5f06834b0ecb14102d9aeed81c5a995b8cf92396bad61ee9fc11` |
| `docs/reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r01.md` | 6794 | `cc925294e6e59f287c0362efc2b11706ec1b3a2cea1cb972b7e7b200f4abd239` |
| `docs/review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r01.json` | 62138 | `fa171de6c34a0757a67b32aef14119943fd4340b03d26053757d86a31b486010` |
| `docs/reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md` | 8060 | `3543989df6c04c492869a45100f5896f14132b5e808ca07cc9c13fbef2086701` |
| `docs/review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.json` | 23815 | `0ecf418a8fbd170b0f139395b1962fdecc1e4e1eabd13d16b15624b9bd52780f` |
| `docs/current.md` | 146889 | `c776e252f30930758b0fa6640bf2eded606aafc0b906b159c7fe10b026db22c1` |

Parent plan and registry are the original planning subjects. Removing only the
current WP-GOV-02 registry row in memory reconstructs the original registry
SHA-256 `e7109ae48f7e5511b85e6c5bede111baecb405e867921a4fd33372d109a4fc1f`.
The registry records accepted plan status, not implementation acceptance.

Review r01 records human instruction "Ghi nhận review plan GOV-EP-004."; its
snapshot capture is `2026-10-27T10:25:11.652581+00:00`. The pair remains unchanged
from the pinned 13:42 inventory. Review r02 records human instruction
"Ghi nhận review amendment M1-RAW-BASELINE-01."; its snapshot capture is
`2026-10-27T14:29:20.387676+00:00`. Snapshot r02 preserves reviewed draft amendment
bytes: 17268 bytes, SHA-256
`012501a05059297c4ecf3e6f604a4ce252552cdfb1aa71905fa78ebe5c509f38`.
The live amendment's later acceptance annotations have a distinct identity;
no historical snapshot is reassigned to those bytes.

The recorded acceptance quoted in section 1 explains the amendment acceptance
annotations, parent-plan adoption note and exact current handoff. Removing only
the parent's "Adopted amendment M1-RAW-BASELINE-01" section and corresponding
amendment-acceptance Decision Log entry, in memory, reconstructs its pre-adoption
39710 bytes, SHA-256
`1790594dfb7353d57e774c35e5e7acab0b160701aeefbc667d33d5946f19442b`.
Exactly 2415 bytes were added to that plan. File modification observations in UTC:

- Amendment acceptance annotations: `2026-10-27T14:47:48.033539Z`.
- Parent-plan adoption note: `2026-10-27T14:48:20.757380Z`.
- Current acceptance handoff: `2026-10-27T14:48:40.311813Z`.

These timestamps corroborate ordering, not the exact human-message time or actor.
The supplied human forensic findings and canonical acceptance/review records
provide the authorization lineage.

This new document is one specifically authorized addition outside the unchanged
historical set. Subsequent independent review/snapshot must bind its final bytes;
no self-hash is embedded. Later review records/snapshots need their own recording
grant and exact path/hash accounting. No blanket directory exclusion follows.
**This amendment authorizes no future edit of `docs/current.md`**, including a new
handoff for its own acceptance. Any such edit needs separately resolved authority
and, if this bound identity changes, a new explicit accounting decision.

## 5. Fail-closed behavior and unchanged M1 controls

BLOCK on missing proof, failed required checks or unresolved protected changes,
including:

- Current `docs/current.md` differs from its exact authorized current size/hash,
  or the delta differs from the exact Appendix A handoff.
- Any other 1,742 protected path differs, a protected path is added/removed/replaced,
  or an unsafe file/ancestor link is encountered.
- Historical projection is not `80113e...`, current aggregate is not `a7600d...`,
  or exact governance accounting is unresolved.
- Raw index drifts from
  `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac`.
- Any parent M1 semantic/source invariant drifts.

M1-RAW-BASELINE-01 remains fully in force. Historical raw pin
`ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d`
remains separate from execution control point `197099...`.
`raw_transition_status = "unproven"`; no stat-only continuity or causal attribution
is established. No silent rebaseline or refresh of canonical index is permitted.

| Unchanged semantic control | Exact expected value |
| --- | --- |
| HEAD | `c5fef6b18cd6b712b9b7c2f3feff2f1213f1aedc` |
| Selected delta | Exact original 306 staged paths |
| Complete selected tree | `8d06a5e675771e51ad6eefbdda8038873161eb89` |
| Logical index SHA-256 | `e8549a7ff6dd1d143e0424b62794cdc47585b6cc789a53fd12a1d743105ce272` |
| Staged binary patch SHA-256 | `90de707978bf11252ff54dca072574efeda7df048d30bd28b491feaa4d13c22e` |
| Staged path-list SHA-256 | `d912ffa8a5ecbdf294168f75970edfbe6594e7e873c3fa52fce72e27fc28ffc4` |
| Original evidence aggregate | `c68e03c651f07d313515143d8502b7312ad0b0328ee91e57b8bd5d04d1450e76` |
| Original evidence | Exact 298/298 selected blobs and worktree equality |

All Git subprocesses inherit `GIT_OPTIONAL_LOCKS=0`. Do not run canonical
`git write-tree`; use read-only in-memory reconstruction or the previous
amendment's bounded isolated-copy route. Direct raw before/after checks remain
mandatory; the environment setting does not replace them.

The parent contract's exact 144 affected / 154 clean set, 346 checksum
relationships, independent pins, retention/security checks, eight non-evidence
protected paths, verification, independent implementation review, human
implementation acceptance and separate index-transition/Git gates are unchanged.
No wholesale handoff exclusion, general governance-file waiver or other-task
exception is created.

## 6. Lifecycle and authoring verification

Required lifecycle:

```text
draft
-> fresh independent amendment review
-> explicit human acceptance
-> separately authorized fresh controlled M1 re-entry FROM THE START
```

Previous blocked attempts remain BLOCKED. The author cannot independently review
this document. Review recording/snapshot creation needs separate scope.
Amendment acceptance alone does not authorize retry or implementation. Changed
contents require review of the changed subject.

Before authoring READY_FOR_REVIEW, execute:

- Existing offline `python -B scripts/check_agent_state.py --json`: require PASS;
  disclose existing warnings without treating PASS as acceptance.
- Direct raw-index before/after, exact staged paths/count, all section 5 semantic
  fingerprints, and 298/298 originals/worktree equality.
- Independent historical-map verification, exact authorized current file/delta,
  other 1,742 hashes, current aggregate and historical projection.
- All 1,750 pre-existing file identities preserved; only this document is added.
- Strict UTF-8/no BOM, LF, final-newline/trailing-whitespace/fence checks, resolving
  actual Markdown links and scoped raw whitespace diagnostics for this new file.

These are read-only authoring preservation checks, not an M1 retry/admission.
Package/successor/validator implementation, product tests, full runner and DB
operations are outside this turn. Cached whitespace remediation is not claimed.

## Progress

- [x] Resolve PLAN-only scope and freeze pre-authoring raw index/file identities.
- [x] Specify exact historical/current/delta identities and dual preservation.
- [x] Complete saved-document verification and record executed results.
- [x] Fresh independent amendment review.
- [x] Explicit human acceptance; separate fresh M1 re-entry authorization.

## Surprises & Discoveries

The identical 1,743-path set yields different aggregates solely because the official
acceptance handoff changes one protected file. Exact delta and unchanged historical
remainder can both be proven in memory. This explains the gap without changing
historical proof, evidence originals or the live authorized handoff.

## Decision Log

- 2026-10-27: human selects forensic conclusion B and requests this narrow draft,
  expressly excluding retry, implementation and historical pin replacement.
- Proposed only: exact dual-preservation accounting for the one existing
  authorized handoff; no future general exception.
- 2026-10-27: independent review `gov-ep-004-2026-10-27-r03` PASS WITH NON-BLOCKING NOTES recorded.
- 2026-10-27: human acceptance received ("Chấp nhận amendment M1-PROTECTED-ACCOUNTING-01 cho GOV-EP-004 / WP-GOV-02.").
  Amendment M1-PROTECTED-ACCOUNTING-01 adopted; dual-preservation accounting authorized for M1 admission;
  historical aggregate `80113e...` and historical file identity `c680cc...` strictly preserved; current live `docs/current.md`
  bound to `146889` bytes / `c776e2...`; M1-RAW-BASELINE-01 controls remain intact; M1 execution remains BLOCKED
  until controlled M1 re-entry from the start is separately authorized.

## Verification results

Pre-authoring inventory observed at `2026-10-27T15:56:38.259163+00:00`:
1750 files, aggregate `4f65cd966482355025917629c312b240a07342c61b96c611e9ebd496d908ba59`,
using the same raw-file row algorithm. Initial direct raw-index observation at
`2026-10-27T15:56:04.2038997Z` matched `197099...`; inherited environment was
`GIT_OPTIONAL_LOCKS=0`. Executed saved-document checks at
`2026-10-27T16:01:51.693421+00:00` returned PASS. Governance completed separately
with exit 0. These results describe documentation authoring, not M1 admission.

| Executed check | Result and limits |
| --- | --- |
| Existing `python -B scripts/check_agent_state.py --json`, read-only outside sandbox | PASS / exit 0, zero errors; five existing warnings: one LEGACY_FORMAT and four SUPPLEMENTAL_PATCH. No state refresh or acceptance follows. |
| Historical map and exact frozen set | PASS: pinned report verified, unique JSON keys, exact 1743 paths and path-list pin; historical aggregate matches `80113e...`. |
| Dual preservation and independent delta | PASS: current file exactly 146889 bytes / `c776e2...`; Appendix A exactly 2931 bytes at `[25:2956]`; in-memory removal reconstructs 143958 bytes / `c680cc...`; all other 1742 hashes match. Current aggregate `a7600d...` and projected aggregate `80113e...` both match. |
| Frozen semantic source | PASS: HEAD, exact 306 staged paths, logical index, binary patch, path-list and complete tree match section 5. Tree computed in memory; no canonical write-tree. All 298 original selected blobs equal current files and aggregate matches. |
| Direct raw-index monitor | PASS: initial and pre/post semantic batch hashes equal `197099...`; every dispatched Git read inherits GIT_OPTIONAL_LOCKS=0. Final saved-file handoff additionally requires the same raw pin. |
| Repository preservation | PASS: all 1750 pre-existing per-path hashes unchanged; exactly this new amendment added. Parent plan, previous amendment, registry, current handoff, evidence and immutable reviews/snapshots retain bytes. No current file/ancestor symlink or reparse point found. |
| New-document QA and raw addition whitespace | PASS: strict UTF-8/no BOM, LF, one final newline, no trailing whitespace, balanced fences, 12 resolving actual Markdown links; appendix checked as bytes. `git diff --no-index --check -- NUL <new-document>` returns 1 for the addition, with zero stdout/stderr diagnostic bytes. Final metadata/result edits receive the same QA before handoff. |
| M1 retry, implementation, full runner/DB, independent review, human adoption, Git recording | NOT RUN / NOT GRANTED in this authoring turn. No blocked attempt is reclassified. |

The final document SHA-256 and closing preservation/raw observations are reported
in the authoring handoff, not embedded here as a self-referential hash.

## Outcomes & Retrospective

Amendment M1-PROTECTED-ACCOUNTING-01 is **ACCEPTED and ADOPTED**. Independent review `gov-ep-004-2026-10-27-r03`
PASS WITH NON-BLOCKING NOTES is recorded and official human acceptance is received.
GOV-EP-004 execution remains **BLOCKED at M1** pending separately authorized controlled M1 re-entry from the start.
No implementation, index transition, staging, commit, push or publication follows this handoff.
SECURITY HOLD ACTIVE.

## Appendix A — Exact authorized 2931-byte handoff

Payload bytes begin immediately after the following opening `text` fence's newline
and end before the closing fence's first backtick. Include both LF bytes after the
final sentence. Exclude fence bytes. Do not normalize text, add BOM, or interpret
the quoted links relative to this draft. This is quoted existing handoff content,
not a new acceptance statement. Its independent length/hash must match section 1.

```text
## Human acceptance: GOV-EP-004 / WP-GOV-02 amendment M1-RAW-BASELINE-01 adopted — 2026-10-27 (Asia/Bangkok)

[GOV-EP-004 parent plan](plans/wp-pub-01-evidence-provenance-remediation.md),
[adopted amendment M1-RAW-BASELINE-01](plans/wp-pub-01-m1-raw-baseline-amendment.md),
and [work package registry](work-packages/README.md).

**GOV-EP-004 amendment M1-RAW-BASELINE-01 ACCEPTED and ADOPTED.**

The human explicitly stated "Chấp nhận amendment M1-RAW-BASELINE-01 cho GOV-EP-004 / WP-GOV-02.", granting official human acceptance for the unproven pre-baseline raw-index transition disclosure and re-baselining amendment:
- Independent review: [docs/reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md](reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md)
  - Verdict: **PASS** (zero blocking findings).
- Durable snapshot: [docs/review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.json](review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.json)
- Historical raw-index pin: `ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d` remains strictly preserved in historical plan, review records and provenance.
- Transition status: `ae312... -> 197099...` remains strictly **UNPROVEN**; no stat-only attribution; no causal command/actor proven.
- New execution control point: current stable raw index `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac` is authorized as the new M1 execution control point upon controlled re-entry.
- Not a continuation: this is a new control point, NOT a reconstructed continuation of the historical pin.
- Fail-closed enforcement: every subsequent raw-index byte drift from the new control point is strictly BLOCKED and requires a new human governance decision.
- Mandatory semantic invariants: exact 306 staged paths, complete write-tree `8d06a5e675771e51ad6eefbdda8038873161eb89`, logical index `e8549a7ff6dd1d143e0424b62794cdc47585b6cc789a53fd12a1d743105ce272`, staged binary patch `90de707978bf11252ff54dca072574efeda7df048d30bd28b491feaa4d13c22e`, staged path-list `d912ffa8a5ecbdf294168f75970edfbe6594e7e873c3fa52fce72e27fc28ffc4`, and all 298 original evidence blobs/aggregate `c68e03c651f07d313515143d8502b7312ad0b0328ee91e57b8bd5d04d1450e76` remain mandatory preconditions.
- Historical execution preservation: the earlier M1 BLOCKED attempt remains BLOCKED evidence; it is not retroactively passed.
- Next implementation requirement: implementation must re-enter M1 **FROM THE START** under a separate explicit grant.
- Non-permissions: this acceptance grants NO staging, unstaging, reset, stash, commit, push, or publication.

Task states and blockers:
- Amendment M1-RAW-BASELINE-01 is **ACCEPTED and ADOPTED**.
- GOV-EP-004 execution remains **BLOCKED at M1** pending separately authorized controlled M1 re-entry from the start.
- **SECURITY HOLD remains strictly ACTIVE; no remote push or publication authorized.**

```
