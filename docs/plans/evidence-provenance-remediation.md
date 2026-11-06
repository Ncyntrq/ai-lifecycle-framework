# GOV-EP-001 — Evidence packaging and provenance remediation

Created 2026-10-22 (Asia/Bangkok). This standalone governance task and ExecPlan
owns remediation of the six-file evidence packaging defect diagnosed during
GOV-ISO-001. It is not a product task, a whitespace-policy amendment, or a
replacement for GOV-ISO-001 and its review findings.

## Human acceptance and canonical completion — 2026-10-22 (Asia/Bangkok)

**Canonical task state: GOV-EP-001 DONE. Implementation IMPLEMENTED; bounded
verification PASS; independent review PASS; human acceptance RECEIVED; authorized
completion RECORDED. SECURITY HOLD remains ACTIVE.** This entry supersedes the
pending-review/acceptance summaries below for GOV-EP-001 only. Historical results,
failed attempts and limitations remain unchanged.

Direct human acceptance and completion authority:

> Human acceptance: GOV-EP-001 được chấp nhận.
>
> Cập nhật GOV-EP-001 sang DONE và handoff tương ứng.
> Không commit/push.
> SECURITY HOLD vẫn ACTIVE.

The accepted independent review is
[`gov-ep-001-2026-10-22-r01`](../reviews/governance-GOV-EP-001/gov-ep-001-2026-10-22-r01.md):
**PASS**, no findings. It covers the deterministic package, provenance manifest,
seven successor entry points, erratum, validator and negative tests, journaled
migration, exact-candidate evidence, finding comparison, preservation and handoff.
The review supplies the independent-review portion of EP-AC6. Its record SHA-256
is `561b9c5b0490e7e8eb9bf3d7b28ed7ef9f06a69bf3d84ce8cf1978aaf726a058`;
the retained v2 archive SHA-256 is
`46f631befc35c8dbc0be9349cbb9b0bfedc47b3fc6e5b91ad0f2f951b73a3db5`.

The human statement above supplies explicit acceptance and completion-recording
authority. EP-AC1 through EP-AC5 retain their reviewed implementation and bounded
verification evidence; EP-AC6 is now satisfied by the recorded PASS, this human
acceptance and this canonical state transition. No implementation, evidence,
review record/archive, GOV-ISO-001 state or policy is changed by this recording.
The plan and `docs/current.md` are the only authorized completion-state documents;
their post-review status-only changes do not extend or rewrite the review verdict.

DONE closes this bounded governance task only. It does not certify or close
GOV-ISO-001/R02, relabel the historical full-run FAIL, authorize another full run,
or release the publication hold. Git recording remains separate: no staging,
commit or push is authorized or performed. No further GOV-EP-001 completion gate
is pending.

## State, authorization and stop boundary

**Historical pre-completion state: implementation IMPLEMENTED and bounded
verification PASS; independent review and human acceptance were pending.
Superseded by the DONE recording above. SECURITY HOLD ACTIVE.**

Current implementation authority: the human instruction **"Làm GOV-EP-001."** on
2026-10-22 names this complete migration, including the seven active-entry-point
replacements specified below. All ten source pins, original checksum relationships,
HEAD/index/staged fingerprints and 315 existing candidate files matched before work.
The planning-only restrictions in the following paragraphs describe the prior
operation. The current grant covers this task's bounded implementation and checks;
review, acceptance, Git recording and GOV-ISO integration remain separate.

The human request authorizes creation of this task only: "Tạo task governance
riêng, execution-ready, cho defect evidence/provenance vừa phân loại. Không sửa
evidence, policy hay GOV-ISO-001 ở bước này. Sau khi tạo task, dừng và báo task ID."

This planning operation adds only this file. No evidence, policy, GOV-ISO-001
plan/status/code, current.md, derived pointer, existing candidate or index is
changed. No verification rerun, task implementation, commit or push is authorized.

A subsequent implementation grant naming GOV-EP-001 must cover the exact
representation migration below, including replacement of seven active entry
points after lossless retention. That is the remaining operation-permission
gate, not an unresolved technical design choice. A grant for package preparation
alone does not authorize active-entry-point replacement. Revalidate live pins
before any future work; mismatch means stop and report drift, not rebind it.

## Objective and authoritative requirements

Make the selected evidence representation pass the existing whitespace policy
without changing historical bytes, inventing proof eligibility, rewriting a
historical QA assertion, or claiming the failed full run passed. Retain all ten
original bundle files in a lossless binary package, expose clearly labeled
successor references, and record an additive erratum to the incorrect QA claim.

Authority:
- [AGENTS.md](../../AGENTS.md), [PLANS](../../.agent/PLANS.md) and the
  [task execution contract](../agent/task_execution_contract.md).
- [GOV-WS-001 eligibility](immutable-evidence-whitespace.md#narrow-immutable-evidence-eligibility):
  ordinary diagnostic JSON/checksum files have no automatic exception.
- [GOV-ISO-001 boundary](exact-candidate-isolation.md#change-boundary-and-exclusions)
  and ISO-AC5/6: preserve evidence bytes and keep required FAIL blocking.
- [Review contract](../agent/review_contract.md) and
  [recording convention](../reviews/README.md): independent review, immutable
  predecessors, separate acceptance and Git authority.

This plan specifies a proposed storage migration, not a new admission rule or
an assertion that migration is already approved. The selected gate continues
checking new ordinary text normally. No old hash is reassigned to new bytes.

## Frozen diagnosis and baseline

Source bundle: `docs/verification-evidence/GOV-ISO-001/2026-10-19/`.
The latest diagnosed run is
[verify-20261021T145105Z-c9d47556bef8](../verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261021T145105Z-c9d47556bef8/result.json).
Its [cached gate record](../verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261021T145105Z-c9d47556bef8/run-5ad489dd1d57498f96fb90c7534b8a2b/12-Index-whitespace-policy.json)
records native/policy exit 1; the associated report records raw Git exit 2,
integrity PASS, no parser errors, 58 eligible and 7,119 ineligible findings.

| Defective ordinary artifact | Ineligible findings | Observed cause |
| --- | ---: | --- |
| SHA256SUMS.txt | 9 | Terminal CR before LF on every line |
| byte-audit.json | 6,881 | Same |
| cached-diagnostic-summary.json | 16 | Same |
| fixture-diagnostic.json | 30 | Same |
| git-diagnostic-comparison.json | 107 | Same |
| qa-results.json | 76 | Same |
| Total | 7,119 | No trailing space/tab before CR; no EOF findings in this group |

All six canonical files, selected blobs and candidate bytes match. They belong
to the authorized 138-path overlay and are untracked in the canonical index.
This is not conversion introduced by materialization. All findings have null
proof because diagnostic artifacts do not meet the adopted exception categories.
The original SHA256SUMS has nine matching entries; hash consistency alone does
not confer eligibility. The exact originating write operation is not established.

`qa-results.json` line 74 says no trailing CR; the retained bytes contradict that
assertion. Preserve that assertion as historical evidence and add an erratum,
never silently correct the old report. The six files are derived diagnostic/QA
records, distinct from the already losslessly compressed original raw logs.

The full runner exited 1 independently of the outer SECRET_OUTPUT_DETECTED.
The detector collision and stale STARTED summary are separate harness issues,
outside this task. Pytest/native PASS does not close the whitespace failure.
Run logs were subsequently redacted by that harness; do not reconstruct or
overwrite them. The six source-file pins below are from intact source bytes.

Canonical baseline: branch `main`, HEAD `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`;
raw index `304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a`;
logical entries `eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0`;
staged patch `46db2f3a735580a85005932de3ecface1d8a21780820ffa035cde4ef2c84bbf3`.
There are 65 staged paths plus unrelated unstaged/untracked work, including
Workflow service edits. None is available for cleanup or staging by this task.

Existing candidate remains protected:
`.tmp/goviso-host-admin/20261021T105839Z-99cd82df4d43/exact-candidate/repo`;
manifest SHA-256 `6021ed9eb7156992fcddbcd10856b6c9e992aa11725e032bbd36a2871e9dbd20`;
tree `f75d8b39bd58eefca02357397a186a78ed44b0eb`.

The complete ten-file retention inventory is pinned below. All paths are relative
to the source bundle; archive both compressed files and their exact compressed
bytes, without recompressing their inner content.

| Original file | Bytes | SHA-256 |
| --- | ---: | --- |
| `byte-audit.json` | 269161 | `64c8fe8f7eca551d172a844285e871dd704eb271e2c83cf3d1316bc3d64e40f8` |
| `cached-diagnostic-summary.json` | 656 | `2a9d16fbb19be9fe93bbe24a5082942ad475259c1a2d01b667c89827a2f8b613` |
| `candidate-manifest.txt.gz` | 1167 | `62539145a13637924865f28ad60366bb8b7566bb3f40643782cc818f3743aa03` |
| `fixture-diagnostic.json` | 1275 | `380016e07df60492282c1543a6e0ff071094698c5feaf32279d90abed8ac09f2` |
| `git-diagnostic-comparison.json` | 7116 | `770c5e5e889286dd0ed65b01b29fa3c6205a3f3121caf213470e0a46120a66fb` |
| `qa-results.json` | 3216 | `5e45409376b802616edb2a31e8b8a57d71c89f6470ed3fb1159f589cbf87d48e` |
| `README.md` | 9707 | `d89537ec408eb2bcc172870e32d4ca93016fb8213bac1c1817957ae5403f580e` |
| `SHA256SUMS.txt` | 794 | `51f15027cfc09a0334add0f49c8c0b8149bcd46cf0db41c682c6baa455d61f30` |
| `tree-diff-check.txt.gz` | 2495 | `8297752b4e51cff64ea5acc8b702620508d57579eaf25d83c663fe56cfdb9347` |
| `verify.log.gz` | 3058 | `dc097712b0c19f60d121f9b3b44cc63f431a327c97ea0c47c1ff7fa6809640c3` |

## Change boundary, interfaces and exclusions

Future implementation may add:
- `docs/verification-evidence/GOV-EP-001/`: retained package, provenance manifest,
  additive erratum, validation records and handoff.
- `scripts/check_evidence_package.py`: bounded read-only package/reference
  validator and extraction to a fresh explicitly supplied scratch destination.
- `tests/unit/test_evidence_package.py`: synthetic positive/negative regressions.
- Updates to this task's own progress and outcomes.

Only after the exact migration grant and successful retention validation, future
implementation may replace the six named text files and the source bundle's
README.md with explicitly labeled LF successor references. This replaces active
entry-point representations; the predecessor objects retain their original
logical paths, bytes, hashes and claims inside the package. The three existing
.gz files stay byte-identical at their current paths. Do not delete the source
bundle, change any other artifact, or treat the successor as the original report.

No edits to whitespace/governance checkers, verify.ps1, materializer, secret
detector, policy documents, GOV-ISO-001 plan/state, old review records/archives,
old run logs/manifests, dependencies, product code or DB. No attributes/config
override, whitelist, exemption by directory/hash, normalization of original
evidence, retroactive review archive, history rewrite, canonical staging,
checkout/worktree/branch switch, network, credential access or publication.

## Specified representation and implementation sequence

1. Re-establish HEAD/index/staging, source bundle and protected-file hashes.
   Validate all ten pins and the nine original checksum entries. Capture raw
   baselines outside the frozen source bundle. Stop on any unexpected drift.
2. Create a new task-owned staging directory. Build
   `GOV-EP-001/retained/GOV-ISO-001-2026-10-19.tar.gz` deterministically:
   exactly the ten basename members above, lexical order, regular files only,
   original payload bytes, fixed metadata (uid/gid 0, empty owner names,
   mtime 0, mode 0644), USTAR tar, gzip mtime 0 and empty filename.
   Never regenerate JSON or normalize source EOLs. Existing destinations fail.
3. Add `GOV-EP-001/provenance.json` as UTF-8 without BOM, LF-only JSON. Schema
   `evidence-package-v1` records task ID, source directory, original logical
   path/member/size/SHA-256 for every file, package stored SHA-256/size, the
   original checksum-file identity, creation timestamp, source candidate/tree
   identity, the authoring authorization reference and explicit supersession
   role. Original and current-storage digests must be separate named fields.
4. Verify the package independently against the ten pins and original checksum
   relationships. Reject missing/extra/duplicate members, duplicate logical
   paths, traversal/absolute/case-aliased paths, links/devices, truncated streams,
   altered content/size or package hash mismatch. Allow only the ten pinned
   members and pinned total uncompressed payload size; do not blindly extract.
   Extraction refuses an existing destination and writes validated ordinary
   members under a fresh scratch root only.
5. Prepare the seven successor entry points in staging, not by formatting old
   content. Five .json paths contain `evidence-reference-v1` descriptors:
   `kind=historical-evidence-reference`, task ID, original logical path/hash/size,
   package path/hash, member and provenance-manifest path/hash. They contain no
   substituted diagnostic result. The old SHA256SUMS.txt path becomes a labeled
   LF reference notice, explicitly not the original checksum inventory. README.md
   explains the migration and retrieval commands and links the unchanged original
   README/checksum objects in the package. Ordinary Markdown links continue to
   reach a readable reference at every old text path.
6. Add a separately dated erratum under GOV-EP-001: identify the old QA assertion,
   actual CRLF counts and proof limits; preserve the original assertion and FAIL
   verdicts. Do not claim when/how the CRLF was originally written.
7. Validate descriptors before promotion. Each resolves exactly one immutable
   predecessor; the validator resolves repository-relative references within the
   allowed package root, checks package/manifest hashes and never fetches URLs.
   It distinguishes reference validation from executing historical checks.
   New manifest/notice hashes describe successors, never replace old hashes.
8. With the named migration grant, publish the validated new package and metadata
   first using create-only writes, then the seven prepared successor entry points.
   Recheck source pins immediately before each replacement. Record completed
   steps and before/after identities in a durable journal outside the old bundle.
   On failure stop, retain package/journal/scratch and leave an explicit partial
   state; no automatic rollback or cleanup. A resumed operation verifies the
   journal and every already written byte before continuing. Never silently
   overwrite an unrecognized artifact.
9. Build a new disposable selected candidate with the canonical
   `prepare_exact_candidate.py` mechanism. Use the frozen GOV-ISO selected base
   plus this task's explicit new files and seven successor replacements; preserve
   every other selected path. Record the inclusion map before writing the
   disposable index; no ordinary checkout or canonical staging. This is a new
   GOV-EP validation subject, not a rebinding of an old GOV-ISO manifest.
10. Run the bounded checks below, record results, request independent review
    through the established workflow and stop. GOV-ISO integration, a new frozen
    full-verification subject and R02 closure remain separately authorized work.

## Acceptance criteria

| ID | Required observable evidence |
| --- | --- |
| EP-AC1 | Extraction reproduces all ten original bytes and pinned hashes; original checksum relationships still hold, including the original QA assertion. |
| EP-AC2 | Every old text entry point is explicitly a successor reference; links resolve, no descriptor presents old PASS as newly verified, and erratum is additive and accurate. |
| EP-AC3 | New text is UTF-8/LF with no forbidden whitespace. Under unchanged policy, the new candidate has zero ineligible findings attributable to the migrated bundle; historical 58 eligible findings retain their classification/proof. Other failures remain reported and blocking. |
| EP-AC4 | Validator rejects corruption, bad paths/links, missing/extra/duplicate members, wrong hashes/size, incorrect references and pre-existing extraction destinations; it never silently repairs data. |
| EP-AC5 | Canonical HEAD/raw index/logical entries/staged patch, all old review/run artifacts, existing candidate and unrelated files remain unchanged. Only explicitly authorized successor entry points differ; their original objects remain byte-exact in the package. |
| EP-AC6 | Independent review of migration/provenance/compatibility and actual bounded verification passes; human acceptance and completion recording are explicit. GOV-ISO/R02 and security hold remain unchanged by this task. |

Historical review records already bind the six original paths. Validate that
their retained archives continue resolving the old subjects without edits.
A broken historical binding is a hard failure, never permission to update a
record/hash, add a policy exception or silently broaden migration scope.

## Verification route and resource limits

After implementation authority, load checkpoint-verification. Use the existing
trusted Python/uv environment with no install/sync, fresh empty external
PYTHONPYCACHEPREFIX per process and PYTHONDONTWRITEBYTECODE=1. Inspect fixtures first.

Required bounded commands/checks:
- `python -B scripts/check_evidence_package.py --manifest <new-provenance.json>`
  and extraction into a new owned scratch directory; compare every retained byte.
- `uv run --no-sync pytest tests/unit/test_evidence_package.py -q --tb=short`.
- Scoped Ruff lint/format-check for the new helper/test.
- `python -B scripts/check_agent_state.py` to validate unchanged historical bindings.
- Canonical helper prepare/preflight on the NEW disposable selected candidate.
- From that candidate, its trusted Python executes
  `scripts/check_git_whitespace.py --worktree --json` and
  `scripts/check_git_whitespace.py --cached --json`. Retain raw streams, native
  and policy exits, original versus successor manifests, and SHA-256 evidence.
- Verify all preservation baselines, new LF bytes and successor link resolution.

A read-only report comparison must account for all 7,119 old findings and the
58 eligible findings, rather than merely hiding the old paths from diagnostics.
The inclusion map must prove lossless representation substitution, not omission
of evidence. New ordinary helper/test/manifest files receive no waiver.

No full runner, mypy rerun, native-link suite, DB/Docker/Alembic call, destructive
migration opt-in, privilege/policy/config change is included in this task's grant.
Any later full-run authorization must identify the new subject and resources.
Task completion cannot certify GOVISO-R02, or erase other defects in its harness.

## Definition of Ready mapping

| Element | Resolution |
| --- | --- |
| 1 Objective | Lossless retained history plus policy-compliant successor references. |
| 2 Requirements | Authority links, existing policy and pinned diagnosis. |
| 3 Boundary | Exact source bundle, seven successor entry points, new task outputs/helper/test; explicit exclusions. |
| 4 Behavior | Deterministic package, strict reader, explicit supersession, additive erratum, preservation and fail-closed recovery. |
| 5 Preconditions | Fresh matching pins and future exact migration implementation grant; no DB/full-run dependency for this bounded work. |
| 6 Acceptance | EP-AC1 through EP-AC6 and unchanged historical binding resolution. |
| 7 Verification | Bounded commands, negative cases, candidate inclusion map and raw/policy exit comparison. |
| 8 Completion | Independent review, human acceptance, authorized state recording; Git/publication separate. |

## Progress

- [x] 2026-10-22: create this standalone execution-ready specification from inspected
  run evidence, current policy and live source pins; planning only.
- [x] 2026-10-22: receive implementation authority for the named migration.
- [x] Build and validate lossless retained package, references, erratum and journal.
- [x] Complete journaled replacement of seven active entry points after retention.
- [x] Complete new exact candidate bounded checks and preservation verification.
- [x] 2026-10-22: independent review PASS with no findings; human acceptance
  received; authorized completion recorded; GOV-EP-001 DONE.

## Surprises & Discoveries

The gate accurately diagnoses preserved CRLF bytes; materialization is not the
cause. Valid checksums do not imply policy eligibility. Old QA prose contradicts
its own stored bytes. Those are distinct provenance and admission facts.
Review subjects already include the old paths, making binding compatibility a
mandatory check rather than permission to rewrite history.

2026-10-22 implementation: the source and all fixed Git/candidate pins matched.
The historical log contains harness redactions, but none of its 7,177 finding/proof
objects contains redaction markers. Compare only those retained objects and
independently check all old ineligible line coordinates against packaged bytes;
never reconstruct a pre-redaction log. The fresh governance check passed after
migration, confirming the unchanged retained review archives still resolve.

Candidate preparation attempt 1 failed with WinError 5 in sandbox OS Temp.
Its raw streams and exit 2 remain under the task evidence `checks/prepare.*`.
Attempt 2 stopped before creating a disposable index because the new scratch
parent did not exist (WinError 3); its inclusion map is retained. The task-owned
driver now creates its fresh parent and gives each subprocess a fresh workspace
Temp directory. Attempt 3 prepared 366 paths and preflight passed. No existing
candidate, helper/policy code or environment security setting was changed.

Attempt 3 cached whitespace gate returned FAIL/1: the bundle's 7,119 findings
were absent and 58 eligible historical findings remained, but this task's plan
had one extra EOF blank line. Fix only that ordinary live-plan whitespace and
select a new candidate; retain the failed candidate/report. The task-owned text
scan then passed for all 46 current ordinary text files (UTF-8/LF, no trailing
space/tab or extra EOF blank line).

## Decision Log

- 2026-10-22, specified here for future authorized implementation: retain the
  whole ten-file bundle as deterministic binary payload; use explicit successor
  references rather than normalize source or enlarge whitespace exceptions.
- Existing policy remains authoritative. This planning choice is not evidence of
  human implementation approval, policy adoption, an executed migration or review.
- No taskboard/current-stage/GOV-ISO edits are made in this planning operation;
  this standalone task is its canonical identity and resumable handoff.
- 2026-10-22: implement the named migration under the new human instruction;
  preserve the old full-run FAIL and treat successful package checks solely as
  retention/reference evidence. Use the unchanged materializer on a new selected
  source, keeping all 308 non-replaced frozen paths byte-identical. All original
  315 paths remain present; seven expose labeled successors with retained originals.
- 2026-10-22: accept independent review r01 PASS with no findings and the direct
  human acceptance/completion instruction as satisfying EP-AC6. Record DONE in
  this canonical plan and the handoff only. Preserve the reviewed implementation,
  evidence, review artifacts, index, GOV-ISO/R02 and active SECURITY HOLD.

## Outcomes & Retrospective

The authorized migration is implemented and its bounded checks pass. The original ten objects are retained
byte-for-byte; seven active text paths explicitly identify their successor role.
The additive erratum preserves the historical QA assertion and FAIL verdicts.
The task-owned [evidence directory](../verification-evidence/GOV-EP-001/) contains
the original/successor provenance, before baseline, preparation record and durable
per-step journal. Recovery verifies intents, completed bytes and original pins;
an unrecognized partial write stops without rollback or cleanup.

Final affected tests: **39 PASS**, exit 0. Scoped Ruff lint and format-check PASS,
exit 0. Package/reference validation, extraction of all ten pinned objects,
original checksum relationships and fresh governance validation PASS. The first
uv invocation failed on sandbox cache access; using a task-owned cache resolved
that environment failure without installs or policy changes.

The final selected candidate is attempt 4 (385 files). Canonical preparation and
preflight PASS. Worktree gate: native/policy exit 0, raw Git exit 0, no findings.
Cached gate: native/policy exit 0, raw Git exit 2, **58 eligible / 0 ineligible**.
The [comparison](../verification-evidence/GOV-EP-001/comparison.json) accounts for
all 7,119 old findings by original member/line and confirms the 58 eligible
finding/proof objects are unchanged. No original selected path is omitted, and
all 308 non-replaced frozen paths remain byte-identical. Attempt 3's cached FAIL
is retained; its ordinary live-plan EOF issue is resolved in attempt 4.

Raw streams, command metadata, original/stored stream digests, manifests,
inclusion maps, journal and preservation evidence are linked from the
[implementation handoff](../verification-evidence/GOV-EP-001/README.md).
The candidate binds the implementation and pre-freeze evidence; final status
prose and verification reports are later handoff metadata, not retroactive
members of that frozen subject. Helper/test bytes remain those tested and selected.

No full runner, mypy, DB/Docker/Alembic or native-link suite was run under this
grant. Historical full verification remains FAIL and GOV-ISO-001/R02 remains
open. Independent review r01 subsequently passed with no findings, and the human
accepted GOV-EP-001 and authorized this completion recording. EP-AC1 through
EP-AC6 are satisfied for the bounded task; **GOV-EP-001 is DONE**. No stage,
commit or push. SECURITY HOLD remains ACTIVE.

This task's own plan and evidence handoff are updated instead of docs/current.md:
the specific task boundary excludes GOV-ISO state/handoff and policy edits.
