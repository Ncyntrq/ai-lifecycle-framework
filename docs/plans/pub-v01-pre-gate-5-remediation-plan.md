# PUB-V01 Work Package: Pre-Gate 5 Remediation

Prepared 2026-10-30 (Asia/Bangkok). **PLAN: ACCEPTED.**
PUB-V01 remains BLOCKED; AUD-01 OPEN; M2–M3 remains ACCEPTED for its historical
subject. SECURITY HOLD ACTIVE. Independent review passed with non-blocking notes
([pub-v01-pre-gate5-plan-2026-10-30-r01](../reviews/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.md))
and human acceptance is received.

## Objective, authority and bounded readiness

The current human instruction authorizes planning the three pre-Gate 5 blockers
and safe preparation, expressly requiring a stop for separate approval before
changing a baseline, ACCEPTED candidate or verification contract. It excludes
full runner, canonical S1, DB, Git recording and publication. This is a bounded
governance work package under PUB-V01, not a newly invented canonical task ID.

Authoritative sources (read in the canonical repository):

- [Execution contract](../agent/task_execution_contract.md),
  including its eight readiness elements and separate blocked-task preparation.
- [PLANS](../../.agent/PLANS.md), particularly strict
  exact-candidate admission, external bytecode namespaces and DB permission.
- [Canonical PUB-V01 taskboard](publication-remediation-tasks.md)
  and [publication ExecPlan](publication-remediation.md).
- [Accepted successor plan](pub-v01-successor-candidate-plan.md),
  [DoR](pub-v01-definition-of-ready.md),
  and [M2–M3 review](../reviews/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.md),
  NOTE-01/02/03 and six prerequisite rows.
- [A3-STAT-01](commit-a-a3-stat-cache-amendment.md)
  is diagnostic precedent only; its COMMIT-A scope does not amend PUB-V01.

Readiness for **preparation** is resolved: objective is a reviewable disposition;
requirements are the sources above; boundaries are external inventory, diagnosis
and proposals; invariants are immutable protected subjects and fail-closed gates;
authorization is the current instruction; acceptance is traceable coverage of all
three blockers; verification is offline hash/structural/document QA and one-file
diagnostic typing; completion is READY_FOR_REVIEW with later independent review
and human approval. Implementation on a replacement subject is gated separately.

## Baseline and preservation boundary

Canonical repository: `E:\source\repos\ai-lifecycle-framework`, branch main, HEAD
`245c9ed702f9680789c4d9d1a6e13c4a630080d7`. Initial inspection showed nine modified
tracked files, existing untracked governance plans/tooling/reviews/evidence and
an empty cached diff. These are pre-existing user work, not this work package.

| Subject | Frozen identity / observed state |
| --- | --- |
| Canonical raw index | `e51a8c16a6f2383fd091a355a1aa70d91d06365b7e38b9ab8c7caa0d732d5084`, matches historical pin |
| Predecessor | `E:\pv01-20261029`; 1,806 selected files; exact manifest `015fc48f3097144f3268b091686ef094e5a6f1b99a06ea6ed06b4d217941a5a9` |
| Accepted successor | `E:\pvs01-20261029`; 1,830 selected files; tree `7c84f6f55fb3c53bf51974449a0984c3e05f8757` |
| Successor exact manifest | `fc21f90652065887c740e15e111101b859796c7eb9e653c78367db9252623109` |
| Successor selection manifest | `2b93280bd6c305d035a77bd138aef40efaea7ddcaebeb6836450cd7113ae541d` (accepted review pin; retained in complete envelope inventory) |
| Successor observed raw index | `3ac523cbf35251a3d240f09933a66b29c4874787aa938cfd4efa13cf3fec28c6` |
| Successor manifest raw index | `7363a382392b495b895873758df32c837ec17217b1e9d11fbcd395f60c30d6d2` |

[before.json](file:///C:/Users/Nguyen/.codex/visualizations/2026/10/30/01a18ac6-b051-78b2-943c-e035316ba2f9/pub-v01-pre-gate5/before.json) captures 1,829 canonical tracked/nonignored files,
complete canonical `.git`, all 3,709 files in the predecessor envelope and all
5,180 files in the successor envelope, including seeds, manifests, QA and Git data.
It was captured after startup reads, not before them. The first canonical status
read lacked GIT_OPTIONAL_LOCKS=0; the subsequently observed raw index still matches
the independently recorded historical pin. Do not claim a missing startup snapshot.
Subsequent Git reads use process-local GIT_OPTIONAL_LOCKS=0.

All new files are in this external task directory. Canonical source, policies,
plans/current/taskboard, accepted reviews/snapshots/evidence, both candidate trees,
manifests, indexes, runtime, refs and configuration are not edited. This external
[current.md](../current.md) is the resumable handoff; repository navigation remains
historical, including its now-outdated statement that no remediation preparation
has been authorized. No canonical state or binding refresh is implied.

## Preparation executed

[diagnosis.json](../verification-evidence/PUB-V01/pre-gate-5-remediation/diagnosis.json) checks each selected file against its manifest:
all 1,806 predecessor and all 1,830 successor size/SHA-256 identities match.
Direct v2 index parsing checks checksum, entries, mode/OID/path/flags and retains
extension bytes. No missing or mismatched manifest entry was observed. This is
read-only inventory, not GOV-ISO exact preflight or a fresh retention-suite PASS.

[stat-cache-proof.json](../verification-evidence/PUB-V01/pre-gate-5-remediation/stat-cache-proof.json) reconstructs zero-stat index bytes
**in memory only**, preserving header, mode, OIDs, flags, paths, padding and every
extension byte, then recalculating the trailing checksum. For both candidates the
SHA-256 equals the independent original manifest pin. This supports a stat-field
content difference for the current indexes; it neither proves which process caused
the change nor changes a historical FAIL into PASS. No reconstructed index is written.

Static runtime inspection finds no `.venv` in either final candidate. Canonical
`.venv/Lib/site-packages/_editable_impl_ai_lifecycle_framework.pth` contains two
references to canonical `src`. `_virtualenv.pth` and `a1_coverage.pth` also execute
startup code and need explicit treatment in future runtime qualification. Copying
the runtime unchanged or setting PYTHONPATH alone is not evidence of isolation.

One byte-identical helper copy was diagnosed under strict mypy/Python 3.12 in
scratch. [Completed typing receipt](../verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2-result.json) and
[stdout](../verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2.stdout.bin) show **8 errors in 1 source file, native exit 1**.
The diagnostic config retains strict typing but omits project `packages` and
`mypy_path` to prevent accidentally selecting canonical `ai_lifecycle`/S1. This is
a diagnostic-only config, not a change to the accepted verification contract.
The base interpreter uses `-B -P -S`; only the existing mypy distribution directory
is explicitly added, no `.pth` startup occurs, and `--no-site-packages` limits
typing to the helper's standard-library imports. No install/sync or product import.
This diagnostic isolation is not qualification of the future Gate 5 runtime.

## Proposed disposition 1: Git index stat cache

**Recommended: preserve both old envelopes and create a new replacement subject
after approval, with the unchanged strict GOV-ISO materializer/checker.** Keep the
same parent/history/ref scope; never overwrite or rebind old manifests. Do not run
read-tree, update-index, refresh, status or native worktree diff in either accepted
candidate as a repair. GIT_OPTIONAL_LOCKS=0 remains hygiene, not a sufficient lock
or proof against stat refresh.

Future preparation should own a fresh short root, proposed
`E:\pvg5r01-20261030` **only if absent and separately authorized**, with independent
seed, final envelope, runtime and QA. Revalidate original manifest pins and every
selected byte before copying; do not use a linked worktree or share writable Git
objects. Exactly 1,830 predecessor paths are accounted for: 1,829 unchanged and
one proposed helper update. Selection/provenance/runtime receipts and this new QA
remain external to the frozen source. Any additional source/test/tool change needs
an explicit revised inclusion map and review before freezing.

Before selection freeze, rehearse the unchanged exact preflight, governance and
both full whitespace gates in a newly owned disposable subject, with raw-index
snapshots around each command and source/environment checks. The accepted
whitespace implementation already uses isolated indexes and object comparisons;
no ordinary Git diff/status read should be introduced against the final subject.
Prevent IDE/background Git discovery operationally and verify preservation rather
than asserting that optional locks guarantee it. Final admission must repeat all
required checks against the final manifest, with fresh empty external bytecode
namespaces and writes disabled before every native command.

If even the controlled unchanged route mutates the index, retain the failed
envelope and stop for a separate verification-contract amendment. Do not silently
replace raw equality with tree equality, ignore flags/extensions, prime/rewrite
the frozen index, modify the checker or reuse COMMIT-A's authorization. This plan
does not yet prove the new route will pass; that is an implementation acceptance
criterion. Existing candidate preflight remains blocked.

## Proposed disposition 2: isolated runtime

After exact approval, make a physical, create-only copy of the existing trusted
Python 3.12 runtime/dependencies into the **new** candidate's root `.venv`, which
the unchanged runner requires. Reject links/reparse points and unsupported layouts;
check total source/runtime/TEMP paths against the recorded Windows path budget
before provisioning. No dependency install/update, uv sync/download, canonical
venv mutation, network, credentials, ACL or persistent environment/config changes.

Inventory/hash interpreter, Python home, uv, installed distribution metadata,
`.pth`, sitecustomize/usercustomize and executable tool paths. Modify only the new
copy's editable `.pth` to point to the new candidate `src`. Record original/new
bytes and reasons; do not blanket-delete other startup hooks. If copying cannot
yield a self-consistent supported interpreter/runtime, stop for an explicit
alternative provisioning decision rather than installing packages.

Qualification acceptance must establish effective sys.executable/sys.prefix,
sys.path, package/module origins and namespace search locations for both
`ai_lifecycle` and `ai_lifecycle_plugins`, and the tools used by every runner route.
Use direct candidate Python and `uv run --no-sync python` probes under candidate
CWD; prevent ambient PYTHONPATH/PYTHONHOME/user-site contamination process-locally.
Origins for project code must resolve under the new candidate, never canonical
src or another candidate. Validate approved startup hooks and disabled unexpected
coverage/plugin injection; path strings alone do not certify executable hooks.
Record no imports with DB/service side effects. Dependency packages/base stdlib
may reside in their explicitly pinned runtime roots. Test the relocation and
qualified environment before accepting it; exclude no unexplained dependency.

The existing per-command bytecode prefix and no-write policy stays mandatory.
Runtime trust receipt is separate from exact source manifest. No Gate 5 runner or
DB command is part of this runtime preparation milestone.

## Proposed disposition 3: eight scoped typing errors

[typing-proposal.patch](../verification-evidence/PUB-V01/pre-gate-5-remediation/typing-proposal.patch) is a review-only patch, **not applied**.
[proposal.json](../verification-evidence/PUB-V01/pre-gate-5-remediation/proposal.json) binds original helper SHA-256
`8713ce6c96071dd14a261cd861c43626352f702dc5759538946ef289ec3de29b`, patch SHA-256
`8c4e04514285159993d567f43fb9daffc81c3c196964253718c66cc262286173`, and proposed result.

| Original line / error | Proposed change |
| --- | --- |
| 71 no-any-return | Explicit cast at parsed JSON object boundary after existing object guard |
| 145 type-arg; 171 no-any-return | Parameterize heterogeneous JSON dictionaries and explicitly type the files mapping |
| 196 type-arg | Parameterize expected per-file metadata |
| 215 assignment | Use `member_stream` for tar extraction instead of reusing the gzip stream name; retain None guard/assert |
| 229 type-arg | Parameterize file metadata and checksum result rows (`dict[str, str]`) |
| 269 type-arg | Parameterize notice manifest JSON boundary |
| 306 type-arg | Parameterize input manifests and return `dict[str, bytes]` |

Keep runtime guards, fixed trust pins, archive/member/notice/checksum semantics
unchanged. No ignore directives, Any-return suppression, strictness relaxation or
unchecked cast claimed as new input validation. Existing JSON validation remains
the runtime authority; broader typed-schema redesign is outside this package.
The proposed patch parses successfully, but no typing or behavior PASS is claimed
for it. Applying it changes an accepted selected byte, so implementation stops here.

After approval, apply only to the new seed, run Ruff check/format-check, strict
helper mypy and the existing 40-test retention suite with plugin autoload disabled,
external test/cache paths, raw streams and command/tool/environment identity receipts.
Require the negative archive, tamper, omission and no-overwrite cases to retain
behavior. Run the retention validator and compare all 982 original payloads / 988
checksum relationships as candidate-bound fresh evidence before final admission.
The counts are historical expectations, not newly passed checks in this work.
If scoped test typing or other checks reveal additional issues, retain the failure
and assess exact scope; do not spend canonical S1 authority or silently broaden fixes.

## Milestones and acceptance

- [x] Resolve NOTE-01/02/03, accepted baseline and current authority.
- [x] Capture protected inventories, file comparisons, index proof and runtime startup inputs.
- [x] Reproduce the eight errors in one isolated copied helper and prepare an unapplied patch.
- [x] Deliver disposition, exclusions, test strategy and reviewable approval boundary.
- [ ] Independent review and separate human acceptance of the replacement-subject plan.
- [ ] Exact fresh-root/runtime/materialization authority; implement proposed helper change there.
- [ ] New selection mapping, scoped tests/typing, runtime qualification, exact pre/postflight,
  governance, full worktree/cached whitespace and complete preservation evidence PASS.
- [ ] Independent review/human acceptance of that new subject before any Gate 5 request.

Preparation is sufficient when all three blockers have reproducible diagnosis,
concrete proposed changes, exact preservation evidence and separate next gates.
It does not close the blockers or make PUB-V01 executable. Later implementation
acceptance requires every named check, no unexplained source/index/runtime drift,
complete provenance, and fresh review/acceptance. A FAIL/SKIPPED required check
prevents VERIFIED. No database/schema migration applies; recovery is retain-and-stop,
never deletion, reset, overwrite, old-index restoration or automatic rollback.

## Verification results and limitations

| Check | Actual result |
| --- | --- |
| `python scripts/check_agent_state.py` in canonical repository | PASS / 0; 39 snapshots, 5 historical warnings; observed tool session 10498, unchanged canonical documents; no invented raw log |
| `python -B -S inspect.py before` | PASS / 0 after replacing unavailable external Git reads with direct file inventory; candidate Git `-C` attempt failed Permission denied / 128, not an approval rejection |
| `python -B -P -S prove_stat_delta.py` | PASS / 0; both in-memory zero-stat reconstructions match independent original raw-index pins |
| `python -B -S prepare_proposal.py` | PASS / 0; bounded replacements and AST syntax check; patch not applied |
| First typing diagnostic | FAIL / native 1 before mypy diagnostics: local `inspect.py` shadowed stdlib inspect; original streams/receipt retained |
| `python -B -P -S diagnose_typing.py typing-attempt2` | Diagnostic completed; mypy FAIL / native 1, exactly eight errors, one file; wrapper exit 0 records completion, not typing PASS |
| Candidate exact preflight/full gates | SKIPPED; current known raw-index mismatch, no new subject authorized |
| Proposed-patch tests/Ruff/mypy, runtime provisioning | SKIPPED; proposal not applied; separate baseline approval boundary |
| Full runner, canonical S1, DB, Git recording, publication | SKIPPED / expressly unauthorized; SECURITY HOLD ACTIVE |

The [final QA](../verification-evidence/PUB-V01/pre-gate-5-remediation/final-qa.json) and [preservation receipt](../verification-evidence/PUB-V01/pre-gate-5-remediation/preservation.json) bind this
external preparation. Read them alongside the plan; they certify only their stated
scope. Canonical ignored runtime/cache files are not fully inventoried; selected
source plus all canonical Git files and both complete candidate envelopes are.
Static runtime startup-file hashes are retained separately. No new full assurance
of package provenance, DB, native-link coverage, security/advisory/license/build
checks or publication readiness is inferred.

## Progress

2026-10-30: preparation completed and handed off at READY_FOR_REVIEW. No protected
subject edits; only external work-package artifacts. Current grant supersedes the
historical prohibition on preparation only; the other gates remain unchanged.

## Surprises & Discoveries

The raw-index discrepancy can be bounded by an in-memory reconstruction without
repairing accepted data. Git's optional-lock setting is insufficient as the sole
preservation argument. The project mypy configuration selects `ai_lifecycle`, so
a narrowly isolated diagnostic config is necessary to avoid unintended S1 scope.
The scratch script name collided with Python stdlib inspect on the first attempt;
`-P` removed CWD injection for the completed retry. All failed artifacts are retained.

## Decision Log

2026-10-30: human acceptance received for this Pre-Gate 5 Remediation PLAN, bound to
independent review pub-v01-pre-gate5-plan-2026-10-30-r01 (verdict PASS WITH NON-BLOCKING NOTES)
and durable snapshot pub-v01-pre-gate5-plan-2026-10-30-r01.json. Bounded implementation,
candidate materialization (E:\pvg5r01-20261030), patch application, isolated runtime
provisioning, full runner, DB access, and Git recording remain unauthorized pending separate grants.
PUB-V01 remains BLOCKED; SECURITY HOLD ACTIVE.

2026-10-30 proposed: preserve old subjects; replace one helper in a
new independently materialized candidate; retain strict raw-index contract; qualify
a separately inventoried copied runtime with candidate-local editable path. No
verification-policy amendment is adopted. If strict admission still fails, a
new narrowly scoped amendment must be reviewed before further action.

## Outcomes & Retrospective

The three blockers are diagnosed and a concrete remediation path is ready for
review. Required separate decision: approve the replacement-subject design and
exact future create-only root/runtime/typing/admission scope, without authorizing
Gate 5. Do not mutate the accepted successor in place. After independent review
and human approval, execute only the bounded preparation milestones above; later
full runner/S1/exact DB and other assurance grants remain separate. M2–M3 acceptance,
historical evidence and SECURITY HOLD are preserved.

## Bounded implementation continuation

2026-10-30: explicit human implementation grant received in current chat.
Progress: old pins verified; protected inventories captured; one approved patch
applied only to the create-only seed. Runtime, rehearsal, freeze and admission
remain pending. See external docs/current.md and qa/ for fresh receipts.

## Offline runtime correction milestone — 2026-11-04

Progress: [x] new independent source envelope; [x] offline launcher provisioning;
[x] actual uv/mypy interpreter PASS; [x] affected scoped tests/static checks;
[x] exact admission/governance/whitespace; [x] preservation.
Independent review PASS (pub-v01-pre-gate5-rt1-2026-11-04-r01) and human acceptance received.

Surprises & Discoveries: copied Windows uv launchers embed the original absolute
interpreter; Python probes alone did not certify console routes.

Decision Log: latest human explicitly authorized offline provisioning and fixing
wrong interpreter selection. Regenerate existing console scripts with installed
distlib on a new subject; update only copied script RECORD entries. No installation
or source/verification-contract change. Original subjects remain immutable.

2026-11-04: human acceptance received for PUB-V01 Runtime Remediation RT1 bound to
independent review pub-v01-pre-gate5-rt1-2026-11-04-r01 (verdict PASS WITH NON-BLOCKING NOTES)
and durable snapshot pub-v01-pre-gate5-rt1-2026-11-04-r01.json. Full runner, canonical S1,
DB access, Git recording, and publication remain unauthorized pending separate grants.
Candidate E:\pvg5r01-20261030\r2\rt1\f\repo qualified for Gate 5 consideration.
PUB-V01 remains BLOCKED; SECURITY HOLD ACTIVE.

Outcomes & Retrospective: runtime-route blocker resolved on new rt1 subject.
See current.md and ../result.json for executed evidence and remaining gates.
No full runner, S1, DB, Git recording or publication. SECURITY HOLD ACTIVE.
