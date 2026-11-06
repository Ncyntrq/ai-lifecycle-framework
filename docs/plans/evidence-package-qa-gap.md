# GOV-EP-003 â€” GOV-EP-002 evidence packaging and QA coverage

Created 2026-10-22 (Asia/Bangkok). This file is the canonical standalone
governance task, execution specification and planning handoff. It is outside
the product taskboard and does not reopen the accepted GOV-EP-002 typing repair.

## Human acceptance and completion - 2026-10-23 (Asia/Bangkok)

**GOV-EP-003 DONE; implementation IMPLEMENTED; bounded verification PASS;
independent review PASS; human acceptance RECEIVED; completion RECORDED.**

The human explicitly stated `Human acceptance: GOV-EP-003 được chấp nhận.`,
authorized updating GOV-EP-003 to DONE and its corresponding handoff, excluded
commit/push, and retained SECURITY HOLD ACTIVE. This supersedes the pending
status and documentation-write exclusions in the historical handoffs below
only for this completion recording and `docs/current.md` handoff.

Acceptance binds to independent review
[`gov-ep-003-2026-10-23-r01`](../reviews/governance-GOV-EP-003/gov-ep-003-2026-10-23-r01.md):
PASS with no blocking or non-blocking findings. Record SHA-256:
`296980bf88c471271fe0c32fef2e0f200b40fffe35d9c0cc6bb1b9498eb2e40b`;
retained v2 archive SHA-256:
`63cebe11dea46f97406ce33d0d7543a11d3a5573afd94119fc9ce43768b75419`.
All 70 review-subject hashes matched live bytes before completion edits.

EP3-AC1 through EP3-AC5 are supported by the implementation evidence and
independent review; this explicit acceptance and recording complete EP3-AC6.
The reviewed 454-path candidate manifest remains
`62381a74757fe2430d60c5c4df521b8c77f94862809f6211a9d0b4a59fb70efe`.
Review-time checks passed: 42 tests, Ruff lint/format, scoped helper Mypy,
retention/extraction, governance, candidate preflight and both whitespace modes
(cached: 58 eligible, zero ineligible; worktree: zero findings).
These are recorded prior checks, not reruns during acceptance recording.

Only this plan and the shared handoff change during completion recording.
Reviewed implementation/evidence, review record/archive and existing candidate
bytes remain preserved. Their historical pending labels remain snapshot facts.
These new documentation bytes are outside the accepted candidate identity;
future authorized GOV-ISO integration must prepare a successor candidate and
bind a successor harness before full verification. GOVISO-R02 remains OPEN;
GOV-EP-002 remains accepted DONE. No integration, full runner, canonical Mypy,
DB/Docker/credential operation, staging, commit or push is authorized or performed.
SECURITY HOLD ACTIVE; no publication authorized.

## Implementation handoff - 2026-10-23 (Asia/Bangkok; historical)

Human instruction `Làm GOV-EP-003.` authorizes the specified complete lossless
migration, including six entry-point replacements and bounded offline QA.
All frozen source pins matched before edits. Implementation is IMPLEMENTED;
bounded helper checks PASS (42 cases, lint/format, scoped Mypy, extraction,
governance). The final selected-candidate admission and preservation verdict
is recorded outside the frozen subject under
[validation-results](../verification-evidence/GOV-EP-003/validation-results/).
Missing/failed required evidence prevents VERIFIED. This entry is frozen before
those final checks; their report binds the candidate manifest, complete path
selection and native exits. Do not mistake this handoff for a predeclared PASS.

See the [implementation evidence](../verification-evidence/GOV-EP-003/README.md)
and [coverage clarification](../verification-evidence/GOV-EP-003/coverage-clarification.md).
Original bytes, results, accepted typing and old reviews remain preserved.
Independent review, human acceptance and completion recording remain pending.
No shared handoff edit, GOV-ISO integration/rebinding or Git recording is granted.

## State and authority (planning baseline; superseded by implementation handoff)

**PENDING implementation authorization. Specification complete; implementation,
verification, independent review and human acceptance NOT STARTED. SECURITY HOLD
ACTIVE.** Execution-ready describes the specification, not an execution grant.

The current human instruction is:

> Táº¡o task governance follow-up execution-ready cho evidence packaging/QA gap
> cá»§a GOV-EP-002 vá»«a phÃ¢n loáº¡i.
>
> KhÃ´ng sá»­a evidence, policy hoáº·c GOV-ISO-001 á»Ÿ bÆ°á»›c nÃ y.

This planning operation creates only this file. Keep `docs/current.md`, existing
plans, evidence, code, policy, candidates and the canonical index unchanged.
This file carries the handoff because the shared current handoff is part of the
frozen GOV-ISO subject. No verification rerun or remediation is authorized now.

A later implementation instruction naming GOV-EP-003 must authorize the complete
lossless representation migration below, including six active entry-point
replacements. Preparation-only authority does not permit those replacements.
Implementation includes bounded offline checks only; GOV-ISO integration,
host-admin binding and full verification remain separate operations.

## Objective and governing sources

Preserve every original GOV-EP-002 implementation evidence byte while exposing
policy-compliant storage and references. Close the QA coverage gap by accounting
for every selected evidence artifact and checking the entire new candidate,
including newly generated QA evidence. Never normalize a historical raw stream
or substitute a retention PASS for a historical test result.

Authority and relevant contracts:

- [AGENTS.md](../../AGENTS.md), [ExecPlan policy](../../.agent/PLANS.md), and
  [eight-element readiness contract](../agent/task_execution_contract.md#definition-of-ready).
- [Existing whitespace eligibility](immutable-evidence-whitespace.md#narrow-immutable-evidence-eligibility)
  and unchanged `scripts/check_git_whitespace.py`.
- [Accepted GOV-EP-002 scope](evidence-package-test-typing.md) and
  [review r01](../reviews/governance-GOV-EP-002/gov-ep-002-2026-10-22-r01.md).
- [GOV-EP-001 representation precedent](evidence-provenance-remediation.md#specified-representation-and-implementation-sequence),
  without extending its task-specific validator's fixed pins or acceptance.
- [GOV-ISO boundary](exact-candidate-isolation.md#change-boundary-and-exclusions),
  [review contract](../agent/review_contract.md) and [review storage](../reviews/README.md).

## Frozen diagnosis and source identity

Run [verify-20261022T161538Z-59e83219583d](../verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T161538Z-59e83219583d/result.json)
stopped with `PRE_CREDENTIAL_WHITESPACE_REFERENCE_FAILED:cached`.
Its [cached report](../verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T161538Z-59e83219583d/public-reference-cached.stdout.bin)
records policy exit 1, raw Git exit 2, integrity PASS, no parser errors,
58 eligible findings and seven ineligible findings. The process completed;
stderr was empty. DB/credentials were not reached, full runner was NOT RUN,
and preservation passed. Do not rerun these operations to recreate diagnosis.

Source bundle: `docs/verification-evidence/GOV-EP-002/2026-10-22-implementation/`.

| Original member | Bytes | Lines | SHA-256 |
| --- | ---: | --- | --- |
| `checks/06-pytest.stdout.log` | 101 | 1, 2 | `2337dc7bd9556dd1e5220e84d82ce04b6b684accca8833f15101fe4aec526e49` |
| `checks/07-canonical-mypy.stdout.log` | 258 | 1, 2 | `a5ac09b3f011e2444adbe7e25a61bbf65698e76a0cdc7fa3edbaa5f84f8a19f8` |
| `checks/12-pytest-final.stdout.log` | 102 | 1, 2 | `e6df40270769ffd12c2c6c2ea9df9ec43bfd690cf847744be5b997bc3963470f` |
| `checks/13-canonical-mypy-final.stdout.log` | 45 | 1 | `e1933d29513c905ba6bf6828838a39f7d132a341e1fb63954bb71e0b3341fcff` |

Each flagged line contains terminal CRLF, with no trailing space/tab before CR.
Candidate, canonical and review-bound original bytes agree. Rematerialization
did not introduce the EOLs. The originating write operation is not established.
Archive membership and checksum integrity do not confer whitespace eligibility.

`final-qa.json` SHA-256
`2670acc1c1f2576345f2566cc7feb0428036c06ac4fff52c518091951cdf1f25`
records scoped whitespace PASS for seven code/docs/metadata paths, excluding all
`checks/*.log`. Review r01 records that scoped check and inventory integrity,
not full candidate integration. Add a coverage clarification, not an accusation
that the explicitly scoped result itself was fabricated. Preserve earlier failed
and final passed Mypy/pytest outputs and the accepted typing verdict.

Freeze the entire 31-file bundle, including all 26 streams and five metadata
files. Its original `SHA256SUMS.txt` is 2,970 bytes, SHA-256
`8d32294f02abfab83b3a1ee873fd3d00cd1fd0350af81ac53212bb3e52f5f656`.
The 30 exact path/hash entries in that independently pinned file, plus this pin
for the checksum file itself, define the complete 31-member retention inventory.
Reject extras, omissions, duplicate/aliased names or mismatches before writing.
Do not infer original pins from a newly produced package manifest.

Other protected anchors:

- Original README (1,298 bytes):
  `b36b006a1ba65e758ef738bb3932886cabdfc691c0bd097ce2d7e67d3cb15d18`.
- GOV-EP-002 review r01:
  `1e78ec51de34086f7ac95712e8884c2f94ca26eb5bc48c236e5cd7e8c1d43942`;
  corresponding retained archive:
  `cf4a245ce5ad1960a50dd6230b7648451cd0bde27397ab19761f6cf77b786cfa`.
- Accepted `tests/unit/test_evidence_package.py`:
  `643382b34e36dc8f58ad4e9ff4a6b5bee98779a9b26fde15e25ba52e1b32f90a`.

Canonical branch `main`, HEAD `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`;
raw index SHA-256 `304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a`;
`git ls-files --stage -z` SHA-256
`eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0`;
`git diff --cached --binary --full-index` stdout SHA-256
`46db2f3a735580a85005932de3ecface1d8a21780820ffa035cde4ef2c84bbf3`.
There is extensive staged and unstaged user work, including Workflow edits.
It is protected, not a cleanup opportunity.

Protected 442-file candidate:
`.tmp/goviso-host-admin/20261022T145109Z-c6606b4351f5/exact-candidate/repo`;
manifest SHA-256 `81d2a071097f839e6931ed3b636b63654ecec159f99ffbd39a29b08096c0179f`;
tree `5f054b674d987ccfb67137b1414e7df68f190f44`.
Keep this candidate and its old harness binding immutable. Future changed bytes
require a new candidate; an existing candidate PASS cannot certify them.

## Change boundary and exclusions

Future implementation may add only task-owned outputs under
`docs/verification-evidence/GOV-EP-003/`, this plan's progress, the bounded helper
`scripts/check_ep002_evidence_package.py` and its synthetic tests
`tests/unit/test_ep002_evidence_package.py`.

After retention validation and the exact migration grant, replace only SIX source
entry points: the four stdout paths above, `README.md`, and `SHA256SUMS.txt`.
Each becomes an explicit UTF-8/LF historical-reference notice. The other 25
bundle files remain byte-identical at their paths and also exist in the package.
The checksum notice must clearly say it is NOT the original inventory; original
checksum relationships are evaluated against extracted originals, never notices.

No changes to accepted typing code, old review records/archives, GOV-EP-001,
GOV-EP-002 plan/state, GOV-ISO-001 plan/code/harness/state/evidence, shared handoff,
policy, whitespace/governance checkers, materializer, runner, secret detector,
Git attributes/configuration, dependencies or product code. No exemptions,
renormalization, output filtering, history rewriting, canonical staging,
checkout/worktree creation, DB/Docker/credentials, network, elevation or
security-policy changes. No full runner, native-link suite, commit or push.

## Implementation sequence and interfaces

1. Revalidate all frozen pins and capture fresh HEAD/raw index/logical entries/
   staged diff, protected candidate bytes and unrelated-file fingerprints.
   Drift stops execution; do not silently refresh pins or overwrite destinations.
2. In a fresh task-owned scratch directory, create deterministic
   `retained/GOV-EP-002-2026-10-22-implementation.tar.gz` with exactly 31 original
   regular-file members, source-relative names, lexical order, USTAR, uid/gid 0,
   empty owner names, mode 0644, mtime 0, gzip mtime 0 and empty gzip filename.
   Preserve zero-length streams and raw CRLF. No reconstructed test output.
3. Write a UTF-8/LF provenance manifest recording task/schema version, original
   logical path/member/size/hash, stored package size/hash, original checksum pin,
   source candidate identity and migration authority. Keep original and successor
   identities distinct. Implement a task-specific read-only validator, using the
   independently pinned original checksum inventory and fixed source constants.
   Do not repurpose the GOV-EP-001 validator, which has task-specific fixed pins.
4. Validate every original byte and checksum relationship before preparing six
   notices. Each notice labels its successor role and gives original path/hash/
   size, package path/hash, member, provenance manifest path/hash, and retrieval
   command. Original `result.json`, `preservation.json` and `final-qa.json` remain
   historical claims; README explains their original-stream references. Never
   parse a notice as native stdout or claim the old tests just ran.
5. The new helper interface is
   `python -B scripts/check_ep002_evidence_package.py --manifest <path>` with
   optional `--extract <fresh-directory>`. Default is read-only; extraction
   validates the complete bounded archive first, then writes only ordinary files
   under a new owned root. Reject existing destinations, traversal, absolute or
   case-aliased names, links/devices, duplicate/missing/extra members, duplicate
   JSON keys, truncation, size/hash mismatches and reference inconsistencies.
   Enforce exact inventory and total uncompressed size from frozen originals.
   Exit 0 means storage/reference integrity only; invalid data returns nonzero.
6. Add a coverage clarification under GOV-EP-003 identifying the four files,
   seven lines, original scoped QA selection and integration failure. Preserve
   prior FAIL/PASS claims. Do not change old final-qa.json or review assertions.
7. Publish the validated package/manifest first, using create-only writes. Then
   promote six notices, rechecking each source pin immediately before replacing
   it. Keep a durable journal of original/successor hashes and completed steps.
   Failure stops with retained package/scratch/journal; no automatic rollback.
   Resume only after every recorded byte and remaining original pin matches.
8. Build a NEW disposable candidate using unchanged
   `scripts/prepare_exact_candidate.py` and its documented prepare/preflight
   interface. Freeze an inclusion map: all 442 old selected paths remain, six
   with explicit representation substitution, plus this plan and every new
   deliverable. The protected old candidate is never modified. Use an owned
   disposable seed index as in the canonical mechanism, never canonical staging
   or an ordinary checkout. This is GOV-EP-003 bounded validation, not GOV-ISO
   rematerialization/rebinding or permission to start full verification.
9. Validate all selected ordinary evidence, not a hand-picked metadata list.
   Record inventory membership, original/successor mapping, byte integrity and
   whitespace admission as distinct outcomes. Newly generated raw check streams
   must also be stored losslessly in binary packages with LF metadata. Check
   their full inventory before finalizing; do not introduce new raw CRLF text.
   Freeze deliverable bytes before candidate checks. Store resulting validation
   logs outside that frozen subject with its identity; any later addition to the
   subject requires a new bounded candidate check, not circular self-certification.
10. Record bounded results and handoff in this plan/task outputs. Stop for
    independent review and human acceptance. Future GOV-ISO integration requires
    separately authorized canonical rematerialization and host-admin rebinding.

## Acceptance criteria and verification route

| ID | Required observable outcome |
| --- | --- |
| EP3-AC1 | All 31 extracted originals match frozen pins, including original checksum relationships, CRLF and empty streams; six notices resolve exactly. |
| EP3-AC2 | Additive coverage clarification accurately distinguishes scoped QA from complete candidate admission and preserves GOV-EP-002 acceptance and historical results. |
| EP3-AC3 | Complete inclusion map accounts for every selected old/new artifact. Both candidate whitespace modes pass under unchanged policy; seven ineligible findings disappear through lossless substitution, while the 58 historical eligible findings retain their proof/classification. No unreported new ineligible finding. |
| EP3-AC4 | Validator rejects all corrupt/unsafe/ambiguous packages and references; extraction cannot overwrite or escape; omission of any selected log from QA inventory is a failing regression. |
| EP3-AC5 | HEAD/index/staging, old candidate, reviews/archives, accepted typing, unrelated files and GOV-ISO bytes are unchanged; only six authorized old entry points change with recoverable byte-exact predecessors. |
| EP3-AC6 | Independent review PASS, explicit human acceptance and authorized completion recording; no inference of GOVISO-R02 closure, full verification PASS or publication permission. |

After implementation authority, apply checkpoint-verification; inspect fixtures
before execution. Use the existing environment, no install/sync, `python -B`,
`PYTHONDONTWRITEBYTECODE=1`, and fresh external bytecode namespaces where needed.
Required bounded checks (retain commands, raw streams, native exits and hashes):

- New helper validation and extraction to a fresh owned directory; byte comparison
  against all 31 original pins and original inventory, not self-reported hashes.
- `uv run --no-sync pytest tests/unit/test_ep002_evidence_package.py -q --tb=short`.
- `uv run --no-sync ruff check scripts/check_ep002_evidence_package.py tests/unit/test_ep002_evidence_package.py`.
- `uv run --no-sync ruff format --check scripts/check_ep002_evidence_package.py tests/unit/test_ep002_evidence_package.py`.
- `uv run --no-sync mypy scripts/check_ep002_evidence_package.py tests/unit/test_ep002_evidence_package.py`
  is scoped new-helper typing, explicitly not a canonical Mypy rerun or claim.
- `python -B scripts/check_agent_state.py`: historical review bindings still
  resolve through unchanged retained archives after representation substitution.
- Canonical materializer preflight, then candidate Python runs
  `scripts/check_git_whitespace.py --worktree --json` and
  `scripts/check_git_whitespace.py --cached --json` over the entire selection.
- Compare all baseline findings with resulting findings, preservation snapshots,
  notice resolution, LF metadata, complete QA inventory and evidence SHA-256.

Any required FAIL/SKIPPED blocks VERIFIED; preserve evidence and classify before
expanding scope. No full verification, DB access or canonical Mypy run is needed
to execute this bounded task. A historical binding failure is a stop condition,
not permission to edit the accepted record, archive or policy.

## Definition of Ready and completion

All eight elements are resolved: objective and requirements above; six-path
migration plus new task outputs as boundary; byte/provenance/QA invariants;
matching frozen pins and future migration grant as preconditions; EP3-AC1..6;
bounded executable verification; independent review, explicit human acceptance
and authorized task-state recording. The remaining gate is implementation
permission, not unspecified technical design. Task creation grants none of it.

## Progress, decisions and planning handoff

- [x] Diagnose saved cached-gate failure; specify GOV-EP-003 only.
- [x] Planning preflight: `python -B scripts/check_agent_state.py` exit 0, PASS;
  existing legacy-format/supplemental-patch warnings retained, not new findings.
- [x] Receive bounded implementation/migration authority and revalidate pins (2026-10-23).
- [x] Package originals; validate and journal six successor replacements (31 retained, six promoted).
- [x] Complete bounded QA and preservation, then independent review (r01 PASS).
- [x] Receive human acceptance and authorized completion recording (2026-10-23).

Decision: use explicit successor references after lossless retention, following
the accepted packaging precedent; leave policy and historical acceptance intact.
Discovery: valid provenance integrity and scoped whitespace PASS did not establish
whole-bundle admission. Future coverage must explicitly enumerate raw streams.
Outcome of this planning operation: a separate execution-ready specification;
no remediation or GOV-ISO verification claimed. Next action is a bounded
implementation grant naming GOV-EP-003 and the six-entry-point migration.

## Surprises & Discoveries

The sandbox default uv cache and pytest temp root could not persist files.
Owned workspace cache and fresh pytest scratch directories resolved these
resource failures without elevation or environment/security policy changes.
Early failures are kept distinct from final bounded check PASS.

## Decision Log

2026-10-23: freeze all subject deliverables and the complete inclusion map before
materializer/preflight and whitespace checks. Store final native validation
streams in a separately inventoried binary archive outside that subject, bound
to its manifest identity. Preserve all 442 old paths; substitute only the six
specified representations. Canonical Git/index and the old candidate stay intact.

## Outcomes & Retrospective

GOV-EP-003 is DONE for its bounded packaging/QA scope, as recorded above.
No remaining implementation, review or acceptance gate exists for this task.
Future GOV-ISO integration is a separate authorized operation; historical
implementation handoff and frozen evidence retain their original wording.

Historical implementation outcome:

Retention and reference migration implemented; scoped helper QA passed. Final
candidate admission/preservation evidence is the separate validation-results
report linked above. Next gate after its PASS is independent review, then human
acceptance and separately authorized completion recording. GOVISO-R02 remains
open; GOV-EP-002 remains accepted DONE. No canonical Mypy/full runner or DB,
Docker, credentials, publication, stage, commit or push is performed.
