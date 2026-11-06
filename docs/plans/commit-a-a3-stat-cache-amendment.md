# COMMIT-A amendment A3-STAT-01 — Candidate stat-cache admission

Created 2026-10-26 (Asia/Bangkok). **ADOPTED / ACCEPTED; specification
human-accepted on 2026-10-26. Implementation tracking is appended below; COMMIT-A
execution remains pending.**
COMMIT-A remains BLOCKED at A3. SECURITY HOLD ACTIVE.

## Authority, objective and scope

Direct human instruction:

> Soạn amendment cho COMMIT-A để xử lý A3 stat-cache refresh mà vẫn fail-closed với semantic index drift. Ghi đầy đủ evidence/verification route mới; không retry COMMIT-A.

Subsequent human acceptance instruction:

> Chấp nhận amendment A3-STAT-01 của COMMIT-A.

Official human acceptance adopts this amendment specification for candidate
stat-cache admission, bound to independent review [`commit-a-2026-10-26-r02`](../reviews/governance-COMMIT-A/commit-a-2026-10-26-r02.md)
(verdict **PASS**) and durable snapshot [`commit-a-2026-10-26-r02.json`](../review-snapshots/governance-COMMIT-A/commit-a-2026-10-26-r02.json).

This is PLAN / MODIFY DOCUMENTATION only. It permits this amendment, additive
discovery entries in the [canonical task](commit-a-accepted-foundation.md) and
[current handoff](../current.md), and byte-exact packaging of existing execution
evidence under `docs/verification-evidence/COMMIT-A/`. It grants no implementation,
synthetic executable tests, candidate preparation, priming, verification retry,
database operation, staging, commit, remote or publication. Earlier execution and
Git grants do not override the explicit no-retry restriction.

Preserve the original task, 65-row manifest, all frozen pins, existing review
records/archives, failed external envelope and every unrelated overlay/index
entry. This amendment and its evidence are excluded from Commit A. The
[task execution contract](../agent/task_execution_contract.md),
[review contract](../agent/review_contract.md) and
[PLANS](../../.agent/PLANS.md) govern the separate adoption/implementation gates.

The proposed result is a narrowly controlled stat-cache refresh before candidate
admission, followed by the unchanged frozen checker and standard runner. It must
never admit semantic index drift, reinterpret a native gate failure as PASS, or
relax raw-index preservation in the canonical repository.

## Observed failure and evidence limits

[Preserved package](../verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md)
contains 35 byte copies, including original commands, stdout/stderr, manifests,
preservation reports and original checksums. Copy provenance is in
[package.json](../verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/package.json).
These are historical execution artifacts, not newly executed checks.

| Historical check | Observed result |
| --- | --- |
| A1 | PASS; parent, 65 selected rows, 194 entries, frozen index/tool pins match |
| A2 / manifest M0 | PASS / 0; SHA-256 `cba2d3b4b26cefb5f93634e61e29d6e05ccac7130124f62805b17ba7c3f257a0` |
| External byte preflight | PASS / 0 |
| Frozen candidate governance | PASS / 0; five existing compatibility warnings |
| Frozen worktree whitespace | Policy ERROR / 2; raw Git 0; zero findings; `concurrent HEAD/index/path inventory drift` |
| Diagnostic postflight | FAIL / 2; `candidate HEAD/index/objects/environment changed` |
| Cached whitespace / A4-A7 | NOT RUN after A3 failure; no commit or DB connection |
| Canonical preservation | Original 1,677-file inventory/bytes preserved, apart from explicitly additive plan/current handoffs; HEAD/raw index/logical entries/staged patch unchanged |

Candidate raw index SHA-256 before the failed gate:
`8faa89ec2e64a4d020139aefa03912682dc14d03b652ee2875bacf0af2bae02d`.
After: `b049989e5d245a09a77427b5e4e8f69fa6821202c77893ed3ffb951887bea94c`.
Logical index remained
`eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0`.
The after-index diagnostic reports format v2, 194 entries and 194 populated
mtime records. All 194 source-file bytes still matched M0; no extra source input.

The frozen gate invokes working-tree `git diff --check` directly and compares
raw index bytes afterwards. Stat-cache refresh explains the observations; this
is a causal diagnosis, not a complete retrospective binary-delta proof. The old
attempt did not retain the raw before-index file or a complete before/after
flags/extensions comparison. Equal `ls-files --stage` output does not establish
equal index flags or extensions. Earlier handoff wording that says "only stat"
must be read with this limitation. Keep the historical FAIL; never manufacture
missing evidence or certify it retroactively using the proposed classifier.

Git documents `update-index --refresh` as rematching stat information without
updating recorded content/modes, including after `read-tree`.
[Primary command documentation](https://git-scm.com/docs/git-update-index#_using_refresh).
Git's index format separates stat fields, mode, object ID, flags, path and
extensions. [Primary format documentation](https://git-scm.com/docs/gitformat-index).
The restrictions below are this proposal's admission policy, not an assertion
that all Git-supported formats or optional extensions are safe to ignore.

## Frozen identities and limited supersession

All [original frozen pins](commit-a-accepted-foundation.md#frozen-baseline-and-pins)
remain requirements, including:

| Identity | Unchanged value |
| --- | --- |
| Canonical branch / parent | main / `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395` |
| Selected complete tree | `174191f1021616395c3ae12b545c8c4c870d39d1` |
| Selection | 65 delta paths, all 100644; 194 complete-tree files |
| Canonical raw index SHA-256 | `304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a` |
| Logical index SHA-256 | `eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0` |
| Delta manifest SHA-256 | `28e5436f761d2d36d84be186e31024fef1d55091639be7c4ba2d620317e6bfe2` |
| External materializer SHA-256 | `cb665741e90cd606736897b5ce754049b8bcc59f0e5c652f96b6b09df0d57c77` |
| External transport gate SHA-256 | `8ba955f4953e1aef78669010e3df13de43056a11c29549ca886364caf1a9794e` |

If separately adopted, A3-STAT-01 changes only A2 candidate preparation/admission:
one owned disposable-index stat refresh and one derived admission manifest before
A3. It also explicitly permits the external admission adapter specified below,
replacing the original prohibition on a new wrapper for this narrow function.
A3 native gates, A4 required checks and native exits, A5 acceptance/scope checks,
A6 canonical commit selection and A7 postconditions remain mandatory. No source
blob, live overlay, original manifest, runner/checker or canonical Git setting
changes. New materialization/admission digests are run-specific evidence, never
replacements for the frozen canonical pins.

## Proposed index acceptance contract

The exception exists only during a single PRE_ADMISSION_PRIME phase, on a newly
owned independent candidate. Never apply it to canonical `.git/index`, the failed
candidate, a reviewed record, or any already admitted command. No retry inside
this phase and no fallback to a semantic-only comparison.

1. Retain complete raw index files I0 and I1, their SHA-256, timestamps, exact
   command and native outputs. Require valid Git SHA-1 trailer checksums on both
   files before comparing. Use bounded reads, validated lengths and ordinary
   files; reject links, concurrent changes, truncation and trailing garbage.
2. This first implementation supports SHA-1, DIRC v2 only. Require exactly 194
   sorted, unique paths, stage 0, mode 100644 and the exact expected blob IDs.
   Validate complete header, flag/name-length fields, paths and NUL padding.
   Assume-valid/assume-unchanged and extended bits must be clear. Reject v3/v4,
   extended flags, sparse/split indexes, intent-to-add, skip-worktree, unmerged
   entries, duplicate/case-aliased/unsafe paths and unsupported object modes.
3. Compare each entry by validated boundaries, never search/replace byte patterns.
   Relative to each v2 entry start, allow changes only at byte ranges [0,24) and
   [28,40): ctime, mtime, device, inode, uid, gid and cached file size. Mode bytes
   [24,28), object ID, every flag bit, path, padding, header/version/count and
   ordering must be byte-identical. A no-op refresh is allowed and recorded.
4. The trailer may differ only as the correctly recomputed checksum of each
   whole index. Outside these stat ranges and the validated trailer, bytes must
   be identical. Optional extension does not mean ignored: allow at most the
   seed's TREE extension, require it byte-identical, and independently validate
   its tree/count structure against trees computed from entry paths/modes/OIDs.
   Reject all other extensions, unknown signatures, malformed lengths and any
   extension addition/removal/change. Do not drop TREE to make a pair pass.
5. Independently require exact raw `git ls-files --stage -z` bytes before/after,
   expected complete-tree hash computed without trusting TREE caches, exact
   65-row delta against the parent, and full 194-file size/SHA-256 inventory.
   Verify bytes against blobs regardless of filesystem timestamps or flags.
   Neither tree equality nor logical-index equality substitutes for steps 1-4.
6. Preserve canonical HEAD/branch/raw index/logical entries/staged patch and all
   tracked/non-ignored overlays byte-for-byte during preparation/verification.
   Require unchanged candidate HEAD, object contents, Git environment/config and
   inventory. A changed file with matching timestamp/size is still rejected by
   raw hashing. Missing/extra input, unsupported input, command failure or any
   incomplete proof stops admission with nonzero exit and retained artifacts.

Once M1 is frozen, require exact candidate raw-index equality to I1 before and
after every command. Even another stat-only refresh is now a failure. Preserve
all native failures, including exit 2 plus the historical drift error: a matching
error string is never an exception or an alternate PASS condition. This route
does not amend `Candidate.recheck()` or the selected policy implementation.

## Proposed adapter, manifests and evidence chain

The bounded future implementation is a new external
`scripts/prepare_commit_a_admission.py` with
`tests/unit/test_commit_a_admission.py`, plus this plan/current/evidence scope.
Neither file exists or is implemented by this documentation grant. Do not edit
the two pinned existing transport tools or any of the selected 65 blobs. The
adapter must use absolute pinned paths to those tools, reject mutable import
substitution and record all executed helper/runtime/Git binary hashes. Pin its
own final SHA-256 and dependency hashes after review; no invented hash is supplied
here. If scope must expand, obtain that decision before implementation.

The proposed CLI has three operations:

- `prime --root <candidate> --seed-manifest <M0> --seed-sha256 <H0>
  --source-baseline <baseline> --output <new-admission-directory>`: validate M0
  using the unchanged pinned helper; capture I0; invoke exactly one
  `git -C <candidate> update-index --refresh` with no path arguments and no
  `--add`, `--remove`, `--really-refresh`, `--cacheinfo`, `--index-info`, quiet or
  ignore-error flags; require native exit 0; capture I1; apply the full contract.
  The candidate-only command must use the same sanitized Git configuration as
  the pinned tools: no system/global executable config, filters, attributes,
  hooks, fsmonitor, lazy fetch or replacements. Reject unsupported effective
  configuration; no persistent config, ACL, security-policy or filesystem-time
  modification. Verify scratch/root ownership and isolation before any write.
- `guard --admission <new-admission-directory> --chain-sha256 <Hchain>
  --report <new-report>`: verify the complete chain and all source/candidate
  invariants, then call unchanged helper preflight with M1 and H1. Read-only
  apart from a new external report; it cannot refresh or repair the index.
- `run --admission <new-admission-directory> --chain-sha256 <Hchain>
  --name <unique-command-name> -- <argv...>`: guard before/after the native
  command, retain argv/cwd, approved non-secret environment, UTC times, stdout,
  stderr and exit; propagate any guard/native failure. Do not replace, wrap
  imports inside, intercept or modify the frozen runner/checker implementation.

Retain the materializer's original M0 and checksum unmodified. Derive a new M1
with exactly one parsed JSON field different:
`candidate_index_sha256 = SHA256(I1)`. Every other M0 field, including source pins,
files, tree, patch, runtime policy and environments, must remain equal. Serialize
M1 separately using the existing JSON convention; retain H1 separately. Changing
M0 in place, adding a new selected source/config file, or accepting any other
manifest-field change fails admission.

The inherited M0 `tool_sha256` describes the original materializer; it does not
claim that tool alone produced M1. A separately hashed `chain.json` must identify
the derivation adapter and both manifests, bind I0/I1 and their parsed/delta proof,
canonical baseline, runtime inventory, commands/logs, Git/tool hashes and time.
Check and freeze Hchain only after those artifacts exist. The unchanged helper
validates M1 raw identity; it does not validate the derivation chain, so the outer
guard must do both. Require read-before/read-after hash checks of all proof inputs
and distinct newly created output files. Missing or tampered chain/proof is FAIL.

Runtime copying, cache setup and all permitted non-source setup precede the seed
preflight/prime. Use a fresh empty external PYTHONPYCACHEPREFIX plus
PYTHONDONTWRITEBYTECODE=1 from interpreter startup, candidate `src` first on
PYTHONPATH, external temp/caches/logs, existing trusted runtime with no install or
sync, and native PowerShell 5.1 module discovery. No linked runtime directories.
Freeze the environment before priming; record safe effective settings, not secrets.

## Future verification route — specification, NOT RUN

Review/adoption of this document permits neither implementing the adapter nor
retrying COMMIT-A. Future execution additionally requires implemented/reviewed
adapter pins, the synthetic matrix below, and an explicit fresh-attempt grant
with a new outside-repository destination, runtime, mypy/full-run and exact DB
fixture scope. The failed envelope is retained and never reused. Any failure
stops the attempt; no second prime, manifest replacement, reset or automatic retry.

| Phase | Required evidence / stop condition |
| --- | --- |
| A1 | Recheck every original frozen pin; capture a fresh full canonical preservation baseline, including raw index bytes. Any drift stops before materialization. |
| A2 seed | Use the original pinned `prepare_exact_candidate.py prepare --source <canonical> --destination <new-envelope>`; retain M0/H0 and 194-file inventory. Provision only separately trusted runtime/scratch, then unchanged helper preflight on M0. |
| A2 prime/freeze | Run the new pinned adapter prime once; retain I0/I1 and complete proof. Derive M1/H1 and chain/Hchain only on full PASS; unchanged helper preflight on M1 plus outer guard must PASS. |
| A3 | Under outer guard, run the candidate's OWN frozen governance checker, worktree whitespace JSON, then cached whitespace JSON. Require native/policy exits 0; worktree raw 0 with 0 findings; cached raw 2 with exactly 58 eligible historical findings, zero ineligible/errors. Keep raw cached FAIL visibly intact. Raw index must stay exactly I1 across every command. |
| A4 affected | Under the same guards, run original-plan Ruff lint/format and affected offline pytest against the unchanged candidate. Retain full JUnit/outcomes and exact skip identities. No source fix on a failure. |
| A4 standard | Run the OWN frozen `scripts/verify.ps1` in Windows PowerShell 5.1, with the separately authorized `-DevelopmentTestDatabaseTarget`. Require native runner exit 0 and every required table row PASS, then guard/postflight PASS. Do not pass the unsupported ExactCandidateManifest parameters or substitute the newer runner. |
| A5 | Assess all command evidence, M0-to-M1 proof, exact I1 preservation, 194 bytes/modes/blobs, original parent/tree/delta/accepted-scope map and canonical preservation. Required native failure/skip, wrong eligible count, missing proof or unexplained drift blocks A6. |
| A6-A7 | Original conditional local-commit grant and commit message apply only if current human scope still covers execution and every gate passes. Commit the matching canonical index directly; verify exact parent/tree/65-path delta, logical index and preserved overlays. No add/unstage/amend/reset/hooks bypass, remote or push. |

Each A3/A4 command runs through `run`; it invokes the unchanged native command and
records separate native and guard exits. The original command spellings remain
in the [canonical verification route](commit-a-accepted-foundation.md#verification-route-and-external-tooling-pins).
Label evidence "frozen standard runner over stat-primed, byte-checked candidate";
do not label it the GOV-ISO exact-mode runner or a repaired source gate.

An exact target grant must identify the existing dedicated test DB, currently
the contract target `localhost:55432/ai_lifecycle_m2_test`, with fresh server and
revision guards before any fixture write. Historical health/address observations
are not fresh DB identity. No provision/recreate/migrate/reset/stamp/downgrade or
destructive migration opt-in. Unavailable PostgreSQL blocks required full checks.
Existing accepted conditional limits are not extended: disclose the excluded
destructive migration roundtrip and any of the same three accepted actual-symlink
platform skips in the frozen subject by exact node ID and reason; any different
skip needs assessment and blocks admission until resolved or explicitly accepted.
Never renew product M3-003 S1's exhausted attempt by inference.

The frozen subject's conditional cases are:

- `tests/integration/test_preprocessing_migrations.py::test_disposable_migration_parity_preservation_roundtrip` — destructive opt-in excluded.
- `tests/unit/test_agent_state.py::test_symlink_escape` — accepted actual-symlink capability limit only.
- `tests/unit/test_git_whitespace.py::test_worktree_symlink_and_directory_rejected` — same capability limit only.
- `tests/unit/test_review_snapshot.py::test_actual_archive_symlink_rejected` — same capability limit only.

Require executed junction cases on this Windows route. These named historical
limits waive neither a failed test nor a newly skipped required check.

Endpoint guards cannot prove absence of an undetected transient A-to-B-to-A change.
Use a newly owned isolated envelope with no concurrent writer, disable background
Git helpers, and retain this limitation. Do not describe endpoint hash equality as
continuous monitoring or authorship proof.

## Mandatory future synthetic verification

These tests are a prerequisite for adapter acceptance, not permission to execute
the frozen COMMIT-A candidate. Only newly owned synthetic repositories/fixtures;
no canonical index mutations or access to the retained failed candidate. Their
fixture/index mutations require separate implementation/testing authority.

| Matrix | Required outcome |
| --- | --- |
| Valid v2 stat-only pair / no-op | Accept only the bounded pre-admission prime; retain complete raw pair and checksums; changed-stat report identifies exact entry/field offsets. |
| v2 semantic changes | Reject each path, mode, OID, stage, count, ordering, duplicate, assume-valid flag or any unrelated flags/header/padding byte; include a same-tree assume-unchanged counterexample where ls-files --stage is unchanged. |
| Unsupported/malformed encodings | Reject v3/v4, extended/ITA/skip-worktree encodings, sparse/split and symlink/gitlink entries, truncated lengths, bad trailer, appended bytes and unknown/changed/removed TREE or other extensions. Never mask unparsed bytes. |
| Hidden source drift | Reject changed bytes with matching size/mtime and otherwise stat-only index delta, plus missing/extra/linked/case-aliased files, changed local objects/HEAD/config. |
| Manifest/chain tampering | Reject wrong H0/H1/Hchain, changed frozen source pins/files/tree, any M1 difference other than the one candidate raw-index field, missing logs/raw pair, wrong tool/import pin or incomplete command result. |
| Post-M1 drift / failure | Reject semantic AND stat-only drift at each command boundary; preserve native nonzero exits; do not turn the known drift string or a raw-clean result into success. Prove a failed pre-guard prevents dispatch and post-guard failure prevents next command/A6. |
| Scope/preservation | Reject canonical/linked/existing failed roots and repeated prime/output reuse. Prove canonical HEAD/raw index/entries/patch/overlays unchanged even when a synthetic command fails. |
| Real Windows Git compatibility | In a fresh synthetic read-tree/materialized-byte repo, prove refresh exits 0, the strict pair classifier passes, M1 passes unchanged external preflight, and the unchanged frozen worktree/cached gates leave I1 stable with their expected native/raw/policy outcomes. If TREE or another unallowed byte changes, FAIL and stop; no automatic expansion of the mask. |

Future affected tests must execute with exact commands, exits and coverage/skip
evidence, plus Ruff/mypy appropriate to the new adapter and tests under repository
policy. Synthetic runner wiring can use mock commands solely to test forwarding;
it never replaces actual A3/A4 outputs. A passing synthetic matrix alone cannot
admit Commit A. Independently review parser bounds, canonical write isolation,
manifest provenance and the complete negative matrix before human adoption of
the implementation/pins. No independent verdict is issued in this authoring task.

## Progress

- [x] Inspect actual Git state, task/transport code and retained failure evidence.
- [x] Preserve old execution outputs byte-for-byte in a repository package.
- [x] Specify one pre-admission stat refresh, strict semantic/binary checks,
  derived manifest provenance, native verification route and stop rules.
- [x] Record documentation QA below and hand off the proposed specification for review.
- [x] Independent amendment review and explicit human adoption.
- [x] Separate adapter implementation/testing grant; implementation and matrix executed.
- [ ] Independent implementation review, human acceptance and execution pins.
- [ ] Explicit fresh-attempt/resource authority; COMMIT-A A1-A7 retry remains NOT RUN.

## Surprises & Discoveries

The old logical-index digest excludes admission-relevant flags/extensions.
Retained after-index stats support the stat-refresh diagnosis, but absent raw I0
prevents retrospective strict binary classification. Newly specified raw-pair
evidence closes that future proof gap. The proposed compatibility route itself
is untested; a synthetic compatibility failure remains a blocker, not grounds
to relax the classifier or refresh a frozen source pin.

## Decision Log

2026-10-26: propose pre-admission priming and a separately derived M1. Keep the
frozen gate/runner and all canonical source pins. After M1, retain strict raw
index equality. Reject the broader alternatives of ignoring raw-index checks,
swallowing the known error, patching selected code, or replacing the runner.
This is a proposal under the current drafting instruction, not human adoption.

2026-10-26: Human acceptance received ("Chấp nhận amendment A3-STAT-01 của COMMIT-A.").
Amendment A3-STAT-01 adopted as official verification route specification for
candidate stat-cache admission, bound to independent review commit-a-2026-10-26-r02
(verdict PASS). Adapter implementation and COMMIT-A retry remain separate future
gates; COMMIT-A BLOCKED at A3; SECURITY HOLD ACTIVE.

## Verification Results

Executed documentation QA on 2026-10-26 (Asia/Bangkok):

- Initial canonical `python -B scripts/check_agent_state.py` PASS / 0, with the
  same five legacy/supplemental compatibility warnings.
- Stdlib UTF-8/LF, whitespace/EOF, balanced-fence and local link/anchor assertions
  PASS / 0: 28 local targets in the amendment, package README and additive pointers.
- Evidence copying PASS / 0: all 35 package artifacts match both the recorded
  source SHA-256/size and original external files; original checksums verified.
- Preservation PASS / 0: all 1,677 original file identities remain intact except
  the two authorized additive discovery entries, whose removal recovers the exact
  original document bytes. All 65 manifest rows/194 index entries and canonical
  HEAD/raw index/logical entries/staged patch remain fixed. New files are confined
  to this amendment and the COMMIT-A evidence subtree.
- Scoped `git diff --check -- docs/current.md` PASS / 0. New authored documents
  and additive blocks pass the same stdlib whitespace checks; retained source
  artifact bytes were checked for equality, not normalized.

[Documentation QA evidence](../verification-evidence/COMMIT-A/amendment-a3-stat-cache-20261026/README.md)
records the final governance/structural recheck after this reporting update.
No adapter code, parser matrix, candidate preparation/prime, gate retry,
Ruff/mypy/pytest/full runner or database operation is executed under this amendment
grant. Original A3 FAIL and A4-A7 NOT RUN remain the actual execution state.

## Outcomes & Retrospective

The amendment defines the decision and evidence needed for a future attempt
without weakening the frozen semantic boundary. Next action is independent
review and human adoption of this proposed specification, followed by separate
implementation/testing scope. This document alone changes no execution gate to
PASS and authorizes no retry, commit or release of SECURITY HOLD.

## Authorized adapter implementation — 2026-10-26 (Asia/Bangkok)

Status: **READY_FOR_REVIEW; implementation and the complete synthetic matrix
finished. Independent review and human acceptance of execution pins are pending.**
This section supersedes the
earlier implementation-pending handoff only. Specification acceptance and the
historical A3 FAIL remain unchanged. COMMIT-A stays BLOCKED at A3.

Direct human instruction:

> Thực hiện implementation của amendment A3-STAT-01 theo specification đã adopted: tạo admission adapter và synthetic tests, chạy đầy đủ verification matrix, pin hash/evidence và đưa implementation tới READY_FOR_REVIEW. Không retry COMMIT-A, không stage/unstage/commit/push; giữ SECURITY HOLD ACTIVE.

This grants the adapter, synthetic tests, required local offline verification,
implementation evidence and this plan/current handoff. It grants no COMMIT-A
materialization, prime or verification retry; no database connection/fixtures;
no index or Git recording operation in the canonical repository. Git writes in
the tests belong exclusively to newly created synthetic repositories. No branch,
worktree, dependency installation, persistent configuration or security setting
is changed. The exact-target/full-run execution gate remains separate.

The eight readiness elements resolve through this adopted specification, its
independent PASS/adoption, the bounded instruction above and the task execution
contract. This is executable amendment implementation, separate from the blocked
COMMIT-A execution task. Apply checkpoint-implementation and
checkpoint-verification; no persistence or lifecycle interface changes are made.

Implementation scope:

- `scripts/prepare_commit_a_admission.py`: the three specified CLI operations;
  CLI policy is fixed to the frozen 194-entry/65-delta subject. An internal typed
  policy allows independently owned synthetic identities in the tests, without a
  CLI override. The two original transport tool pins remain literal requirements.
- `tests/unit/test_commit_a_admission.py`: binary positive/negative matrix,
  guarded-command behavior, ownership/preservation and actual Windows Git route.
- This plan, `docs/current.md` and the new implementation evidence subtree;
  neither selected source blobs nor immutable review/failure packages are edited.

The adapter computes tree objects directly, validates TREE structure/checksums,
retains I0/I1 and field offsets/timestamps, derives M1 separately and freezes a
hashed artifact chain. An exclusive candidate claim prevents repeated priming.
Source preservation covers HEAD/branch/raw index/logical entries/staged patch,
tracked/non-ignored overlays and Git metadata. Candidate snapshots additionally
bind local objects, source bytes/modes and runtime files. Guards invoke the
unchanged external helper from absolute pinned byte sources with isolated
standard-library imports, and recheck the derivation and byte inventories.
Native failures and failed/incomplete prior command records block further
dispatch. After M1, even a valid stat-only delta is a failure.

`--source-baseline` consumes a JSON serialization of the adapter's read-only
`source_snapshot(canonical_root)` result. It must be captured fresh under a
future execution grant, then remain equal throughout admission/verification.
All input/output paths must be absolute and unlinked; output directories and
reports must be new and external to both roots. Runtime copying/setup, candidate
`src` first on PYTHONPATH, external scratch/cache and effective startup bytecode
isolation precede prime. These interfaces do not supply resource authority.

Implementation Progress:

- [x] Resolve adopted authority and preserve initial canonical Git/file baseline.
- [x] Implement adapter and synthetic matrix in the two authorized new files.
- [x] Complete and retain matrix/static/regression/standard-runner evidence.
- [x] Freeze review candidate hashes, preservation proof and READY_FOR_REVIEW handoff.
- [x] Independent implementation review and human acceptance of execution pins.
- [ ] Separately granted fresh COMMIT-A attempt; still NOT RUN.

Implementation Surprises & Discoveries:

- Windows path stat and fstat differ in ctime and executable permission bits;
  access time also changes on a read. The bounded reader compares inode/device,
  regular-file type, length and nanosecond mtime across APIs; ctime and permission
  bits are compared within their own API before/after. Bytes remain hashed, and
  candidate filesystem modes are independently frozen.
- Default sandbox temp/cache paths were unwritable. Synthetic checks use owned
  ignored workspace scratch and the existing runtime, with no dependency sync.
- Normal PowerShell script loading was blocked by execution policy. The documented
  process-local RemoteSigned invocation is used without altering saved policy.

Implementation Decision Log:

2026-10-26: use the adopted exact binary mask and preserve all frozen tooling.
Retain a failed native command as a failed command even when its output contains
the historical drift string. Hash equality remains endpoint evidence; the owned,
isolated-root/no-concurrent-writer assumption and A-to-B-to-A limitation remain.
Implementation review and pin acceptance are pending, with no self-approval.

2026-10-26: human acceptance granted for adapter implementation and execution pins
under direct human instruction "Chấp nhận implementation và pinned hashes của A3-STAT-01 cho COMMIT-A."
Binds to independent review docs/reviews/governance-COMMIT-A/commit-a-2026-10-26-r03.md (verdict PASS)
and durable snapshot docs/review-snapshots/governance-COMMIT-A/commit-a-2026-10-26-r03.json.
Implementation and execution pins are ACCEPTED. COMMIT-A remains BLOCKED at A3 awaiting a separate
explicit fresh execution attempt grant. SECURITY HOLD ACTIVE.

Implementation Verification Results:

[Retained package](../verification-evidence/COMMIT-A/a3-stat-01-implementation-20261026/README.md),
[complete matrix](../verification-evidence/COMMIT-A/a3-stat-01-implementation-20261026/matrix.json)
and [review candidate pins](../verification-evidence/COMMIT-A/a3-stat-01-implementation-20261026/pins.json).

- All eight adopted matrix categories PASS: **52/52 final adapter tests, zero
  skips**, with every final command bound to the same adapter/test SHA-256 pair.
- Real Windows refresh/native exit 0 and strict binary/TREE proof PASS. M1
  unchanged helper preflight and outer guards PASS. Frozen worktree raw/policy
  0/0 with no findings; frozen cached raw FAIL / 2, policy/native 0, exactly 58
  eligible findings. I1 remains exact across both commands. This is synthetic
  evidence over an independent 194-file/193-addition subject, not COMMIT-A retry.
  The production CLI keeps the original 194-file/65-path frozen policy.
- Complete prior-command proof validation rejects absent logs/runtime artifacts,
  wrong chain/name, inconsistent native/pre/post exits and incomplete results;
  the final Windows route also verifies successful history admits the next command.
- Repository Ruff lint/format PASS / 0 (111 files); strict adapter/test mypy
  PASS / 0. The PowerShell 5.1 standard runner's non-DB checks all PASS, including
  full mypy and both whitespace gates. Overall remains FAIL / 2 because no DB
  target authority was granted; dependent DB/full-suite rows are SKIPPED without
  a connection. This is not a full runner PASS or A4 evidence.
- Existing offline regression: 921 PASS, 5 initial platform skips. Targeted
  outside-sandbox actual-junction run: 3 PASS, closing the two junction skips.
  Only the three named actual-symlink capability skips remain, with exact node
  IDs/reasons in the package. No adapter case is skipped.
- Canonical preservation: 23,202 original file identities checked; only this
  plan and current handoff change. HEAD/raw index bytes/logical entries/staged
  patch and original transport tool pins are unchanged. Final QA is retained
  separately from the raw archive.

Accepted execution pins (SHA-256):

| File | SHA-256 |
| --- | --- |
| Adapter | `ba2e995a426a441bf70efe1dea3b585431e4ca322a39d960dc065e913edf64b7` |
| Synthetic tests | `9198b5485ae633c354bae0773e64286d93081831beb4fc9be0577af0c95e8fe8` |

Implementation Decision Log, final entry — 2026-10-26: retain every preliminary
FAIL and rerun the complete matrix on the final subject, including complete
prior-command proof checks. Fixture corrections affect only synthetic setup;
no frozen tool/source pin, stat mask, native-exit rule or TREE policy changed.
Raw archive SHA-256 is
`5168280264fba6121658bb45c2b736cc4565a2366d5baf41b5fc4df675d91595`.

Implementation Outcomes & Retrospective: **ACCEPTED** for this adapter
implementation and execution pins. Next is an explicit separate grant for
a fresh COMMIT-A execution attempt; none is inferred here. COMMIT-A
remains BLOCKED at the original A3. No stage/unstage/commit/push or publication;
SECURITY HOLD ACTIVE.
