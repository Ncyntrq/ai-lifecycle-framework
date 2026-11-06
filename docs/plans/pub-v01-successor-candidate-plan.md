# PUB-V01 successor candidate — selection remediation PLAN

Prepared 2026-10-29 (Asia/Bangkok). **PLAN: ACCEPTED; Milestone 2–3: ACCEPTED.**
This is a bounded remediation scope under PUB-V01. PUB-V01 remains **BLOCKED**;
Gate 5 execution remains **BLOCKED**. Independent review passed with non-blocking
notes ([pub-v01-m2-m3-2026-10-30-r01](../reviews/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.md))
and human acceptance is received. **SECURITY HOLD ACTIVE; delivery refs remain empty.**

## Authority, objective and sources

The human authorized PLAN for the PUB-V01 successor candidate, applying GOV-EP-003
lossless evidence retention and reference notices, delegated baseline/manifest/
verification/governance design, required preservation of the current candidate
and original repository, and required stopping at READY_FOR_REVIEW before
implementation. Only this new specification and additive planning handoffs in
the publication taskboard, publication ExecPlan and docs/current.md are authored.
Existing source/evidence bytes are not selected for canonical replacement.

The objective is a reviewable design for a new, fully accounted verification
subject whose ordinary evidence passes the existing whitespace policy while
every predecessor byte and historical result remains recoverable. It does not
assert that the successor exists or that PUB-V01 verification has passed.

Governing sources:

- [PUB-V01 canonical task](publication-remediation-tasks.md#pub-v01--verify-a-stable-remediated-candidate),
  [DoR](pub-v01-definition-of-ready.md), [publication ExecPlan](publication-remediation.md).
- [Accepted GOV-EP-003](evidence-package-qa-gap.md#human-acceptance-and-completion---2026-10-23-asiabangkok)
  and [independent review](../reviews/governance-GOV-EP-003/gov-ep-003-2026-10-23-r01.md):
  whole-bundle retention, explicit notices, complete old/new inclusion map,
  whole-candidate QA, and external post-freeze validation results.
- [GOV-EP-001 representation design](evidence-provenance-remediation.md),
  [unchanged whitespace policy](immutable-evidence-whitespace.md),
  [GOV-ISO](exact-candidate-isolation.md) and [PLANS](../../.agent/PLANS.md).
- [Execution contract](../agent/task_execution_contract.md),
  [independent review contract](../agent/review_contract.md),
  [review storage](../reviews/README.md).

GOV-EP-003 is precedent for the method, not authorization to reuse its fixed pins,
validator identity, review verdict or six-path scope for a different package.

## Baseline and protected state

Canonical repository: `E:\source\repos\ai-lifecycle-framework`, main at
`245c9ed702f9680789c4d9d1a6e13c4a630080d7`; empty staged delta. Startup found nine
modified tracked paths and substantial untracked governance/evidence work. All
pre-existing work is protected except additive handoffs expressly listed above.
The planning inventory covers 1,824 tracked/nonignored untracked files.

The successor starts from the frozen **1,806-file selection**, not current HEAD
alone and not an unrestricted copy of today's dirty working tree:

- Predecessor repo: `E:\pv01-20261029\final\repo`.
- Predecessor tree: `eedd31533364becf22dda328ce3e9e21faf1a7c4`.
- [Exact manifest](E:/pv01-20261029/final/manifest.json) SHA-256:
  `015fc48f3097144f3268b091686ef094e5a6f1b99a06ea6ed06b4d217941a5a9`.
- [Selection manifest](E:/pv01-20261029/selection-manifest.json) supplies baseline
  raw sizes/hashes/blob IDs/modes, intended deltas, four captured internal refs
  and 17 reachable commits. Delivery refs remain empty.
- [Execution gate](E:/pv01-20261029/execution-gate.md) retains the failed admission,
  interrupted scan and missing execution/resource authority.

Planning reinspection matched all 1,806 file hashes to the exact manifest and
logical index hash `af04ed8f06f0866d4c6af2a7db30702487cefa5b1f3b4f55cf6430f7586a1082`.
The original manifests and historical FAIL/BLOCKED/interrupted results remain
unchanged; neither the raw comparison nor file equality is an exact preflight PASS.

### Raw-index discrepancy and preservation limit

After a planning-time `git -C E:/pv01-20261029/final/repo status --short`, the
observed raw candidate index hash is
`6422ac0fd15117c5e6d0c45285a99790ed69c3a8f4f602186b72a28f89fe22d3`, versus manifest
pin `78ae037babf0200c31a94b08d021f44bc47682c70390a893715a0fa354416ba0`.
No immediate pre-command raw-index copy was captured. Git status may have
refreshed stat data; causation and a stat-only classification are not proved.
Equal logical entries do not prove equal flags/extensions. Do not claim complete
raw-index preservation, silently rewrite the old manifest or restore/reconstruct
the index. Preserve the observed discrepancy and require independent disposition
before successor materialization. [A3-STAT-01](commit-a-a3-stat-cache-amendment.md)
explains this proof limitation; its COMMIT-A acceptance is not a PUB-V01 waiver.
All further Git reads use process-local `GIT_OPTIONAL_LOCKS=0`.

The [planning baseline receipt](C:/Users/Nguyen/.codex/visualizations/2026/10/29/01a187cd-6e6f-7723-83ac-dfe560da97d5/pub-v01-plan/baseline.json)
has SHA-256 `1704632b2ba5d5b2b058d24d7d48800a13f0f7838dff4ec4a0c2abe277cd4deb`.
It records canonical/candidate file inventory, observed Git fingerprints and
top-level envelope evidence. It was captured after the index observation above;
it cannot retroactively attest to before-command preservation.

## Diagnosis and exact representation boundary

Read-only replay of the recorded object-only raw diff returned native exit 2,
287,992 diagnostics on **295 paths**; stdout hash matched the historical receipt
`87577b0f08f25125736b24d1f670a97a1b4bee437449c1f4ef1aff3ede34d70b`.
All paths are ordinary verification evidence. The selected policy's recorded
integrity PASS/proof=None witness establishes a blocker; the interrupted cached
policy scan still has **no aggregate verdict**. Raw counts are not policy counts.

The complete [295-path planning inventory](C:/Users/Nguyen/.codex/visualizations/2026/10/29/01a187cd-6e6f-7723-83ac-dfe560da97d5/pub-v01-plan/raw-path-inventory.json)
pins original size/hash and raw diagnostic count for every proposed substitution.
SHA-256: `b23450d419e9f0cbae78ca1113d2e862024bb754240e2a2bc89b80de768fb28f`.
This is a diagnostic inventory, **not** a runnable successor manifest.

| Selected source prefix under docs/verification-evidence/ | Proposed notices |
| --- | ---: |
| COMMIT-A/20261026-a3-stat-cache-failure/ | 18 |
| COMMIT-A/amendment-a3-stat-cache-20261026/ | 3 |
| GOV-ISO-001/2026-10-20/ | 19 |
| GOV-ISO-001/2026-10-21/ | 40 |
| GOV-ISO-001/2026-10-22/ | 26 |
| GOV-ISO-001/2026-10-23/ | 3 |
| GOV-ISO-001/host-admin-runs/ | 186 |

Proposed migration is **successor-only**: replace exactly these 295 active paths
in a new owned seed with historical-reference notices. The old candidate and
canonical evidence paths retain their original bytes. Retain **every selected
file under all seven prefixes** in lossless packages, including unflagged streams,
empty outputs, manifests, checksums, compressed payloads and metadata. This
whole-bundle rule prevents selective retention of favorable results. Membership
is the frozen predecessor manifest restricted to each exact prefix, not whatever
files later happen to exist on disk. No removal or unlisted substitution is allowed.

Other old selected paths stay byte-identical except these explicitly proposed
documentation updates: this plan is added; the publication taskboard, publication
ExecPlan and docs/current.md receive only the approved successor planning/handoff
sections. Derive those three overlays against their predecessor bytes, with
exact patch/hash entries; do not copy unrelated later changes from the canonical
files. Older DoR/current-stage statements remain historical pointers and are
superseded through the additive handoff, not rewritten inside frozen evidence.

Preserve existing review records, snapshots, recovery proofs, GOV-EP-001/002/003
packages and their fixed validators at their original paths. Product code,
dependencies, runner, materializer, whitespace/governance policy and Git
attributes/configuration are unchanged. No raw-output filtering, exemptions,
line-ending normalization or claim of proof based merely on a hash is permitted.

## Proposed package, notice and manifest contracts

Future task-owned outputs use
`docs/verification-evidence/PUB-V01/successor-retention/` in the successor only.
Use seven deterministic `.tar.gz` packages, one per prefix above, with source-
relative regular members in lexical order, USTAR, uid/gid 0, empty owner names,
mode 0644, mtime 0; gzip mtime 0 and empty filename. Preserve payload bytes,
including inner compressed streams, exactly. Check USTAR path limits before
writing; an unsupported member blocks this design rather than truncating names.
Never extract over the canonical repository or predecessor candidate.

Use a task-specific validator and synthetic tests, proposed as
`scripts/check_pub_v01_retention.py` and `tests/unit/test_pub_v01_retention.py`.
Do not change accepted fixed-pin helpers. Its inputs bind independently pinned
predecessor selection/exact manifests and the approved 295-path inventory;
never accept a package's self-reported hashes as the only trust root.

Provenance JSON is UTF-8 without BOM, LF-only, versioned, and records:

- Predecessor HEAD/tree, exact/selection manifest digests, authority and timestamp.
- Every original logical path, blob/mode, raw size/hash, package member and role.
- Stored package size/hash, exact member count/total expanded size, original
  checksum-file pins and evaluated relationships; unsupported inventory formats
  or unavailable referenced originals are explicit blockers, not ignored checks.
- Every unchanged path and substitution; original and successor identities in
  different fields. Record any checksum that refers outside the retained bundle
  against the pinned predecessor selection, without inventing unavailable bytes.

Each of the 295 notices is ordinary UTF-8/LF text. JSON paths use a versioned
`historical-evidence-reference` object, other extensions use a clearly labeled
text notice. Each supplies original logical path/size/hash, package path/hash,
member, provenance path/hash and retrieval command. It explicitly says it is a
reference, not native output, not a new test result and not an original checksum
inventory. A `.bin` or `.log` extension alone never establishes binary admission.

Add a central README and coverage clarification: historical result/checksum
objects refer to **extracted originals**, not current notices. Unchanged historical
metadata may retain its old hashes; those hashes must still resolve through the
retention map. Existing machine consumers needing original bytes use validated
extraction into new scratch. Before promotion, enumerate references to all 295
paths and verify no active checker requires parsing notices as historical JSON
or comparing notice bytes to original hashes. If an active contract cannot be
satisfied through extraction without code/policy changes, stop for a bounded
amendment; do not broaden the substitution set or rewrite the historical claim.

The new selection manifest accounts for all 1,806 predecessor paths as unchanged,
reference-substituted or approved documentation overlay, plus every new package,
notice metadata, plan, validator/test and pre-freeze QA deliverable. Record
predecessor-to-successor mapping and selection reason per path; no omitted old
path. New files have their own blob/mode/raw SHA-256/size. Freeze provenance first,
then notices referring to it, then selection: avoid reciprocal hash dependencies.

Keep three identities distinct: retention provenance manifest, successor selection
manifest, and GOV-ISO exact executable manifest. Derive a **new selected tree**
from a new independent seed using the unchanged accepted materializer. Keep the
same baseline HEAD/history/ref scope unless separately amended; successor tree,
raw/logical seed index, object patch and exact-manifest hashes are newly computed.
No canonical stage, branch, worktree, commit or remote mutation is needed.

## Milestones and governance gates (future work; not authorized now)

1. **Plan review and acceptance.** Independent reviewer checks this entire design,
   the inventory, predecessor identity and raw-index discrepancy. Human accepts
   the identified plan and disposition, then grants bounded implementation.
   READY_FOR_REVIEW is a planning handoff only; it does not remove PUB-V01 BLOCKED.
2. **Retention and bounded tooling.** Exact grant identifies a fresh short external
   root, proposed `E:\pvs01-20261029` only if absent, and permits create-only seed,
   package/notice/validator/test writes there. Revalidate all pins before writes;
   drift stops. Canonical source and old envelope remain read-only. Validate all
   original bytes/checksum relationships before creating replacement notices.
3. **Successor selection and admission.** Build the complete map; run bounded
   helper tests/checks; package raw QA streams losslessly with LF metadata. Freeze
   all intended deliverables, materialize a separate `final/` envelope and run
   exact preflight, governance and both full whitespace gates, then postflight.
   Results live outside the frozen subject and name its exact manifest/hash.
   A later selected-byte change requires a new selection/materialization/check.
4. **Implementation review/acceptance.** Independently review retention, notices,
   complete candidate accounting, preservation and actual admission outputs.
   Explicit human acceptance is separate. No automatic integration back into
   canonical evidence; any later canonical migration needs its own exact grant.
5. **PUB-V01 execution.** Only after successful admission and a separate exact
   verification/resource grant, run the standard runner on the successor. Current
   runtime has editable `.pth` pointing at canonical src: trust/isolation must
   be resolved for the successor, not assumed from copying the existing venv.

Gate 5 retains all [DoR execution conditions](pub-v01-definition-of-ready.md):
renewed candidate-bound canonical mypy authority including exhausted S1;
trusted Python/uv/runtime with no install/sync; existing dedicated
`localhost:55432/ai_lifecycle_m2_test` identity and allowed fixture writes/commits/
cleanup; actual native symlink/junction coverage and any required host consent;
identified secret/advisory/license/build tools/data and exact allowed access.
Destructive migration, DB provisioning, service mutation, credentials beyond the
exact grant, network/source upload, CI, Git recording and publication remain
separate. Neither plan acceptance nor successful retention renews those grants.

## Verification and acceptance criteria

The future helper's proposed CLI is `python -B scripts/check_pub_v01_retention.py
--manifest <provenance> --baseline-manifest <pinned-selection>
--baseline-sha256 <pin> --substitutions <pinned-inventory>
--substitutions-sha256 <pin>`, with optional `--extract <fresh-root>`.
Default is read-only. Reject duplicate JSON keys, duplicate/case-aliased paths,
traversal/absolute names, links/reparse points/devices, missing/extra members,
corrupt/truncated/oversized archives, wrong hashes/sizes and notice mismatches.
Validate all bounded members before extraction; an existing destination fails.

| Criterion | Required evidence for later implementation review |
| --- | --- |
| SC-1 Retention | Every selected member of all seven bundles extracts byte-for-byte against independent predecessor pins, including empty/binary/CRLF streams and checksum relationships. |
| SC-2 References | Exactly 295 declared replacements resolve; historical JSON/stdout/checksum claims remain retrievable and are never interpreted as fresh results. Active consumers and links are accounted for. |
| SC-3 Selection | All 1,806 old paths and all new deliverables accounted for; only declared notices and documentation overlays differ. No omitted QA stream, metadata or unexplained new file. |
| SC-4 Safety | Synthetic negative tests cover every rejection above, extraction no-overwrite, omission of one log, notice-as-result misuse, failed destination/resume and baseline drift. |
| SC-5 Admission | Completed exact pre/postflight, governance and worktree/cached policy gates PASS over the entire successor; retain raw Git exits, integrity/proof/parser outcomes and full findings. No hidden skip or timeout. |
| SC-6 Preservation | Canonical HEAD/raw+logical index/staged delta/refs/remotes and protected files unchanged; predecessor files/manifest/history retained. Raw-index discrepancy explicitly disposed of without retroactive PASS or silent rebinding. |
| SC-7 Governance | Independent implementation review and human acceptance; PUB-V01 execution and completion remain distinct later gates. SECURITY HOLD and empty delivery scope persist. |

Bounded code QA after implementation grant: existing trusted runtime with
`uv run --no-sync pytest tests/unit/test_pub_v01_retention.py -q --tb=short`, Ruff
lint/format-check and scoped helper/test mypy. Scoped typing must be included in
that grant; it does not renew canonical S1 mypy. No product/full-suite/DB tests
are required for a retention-only implementation before Gate 5.

For exact checks, use fresh empty external bytecode namespaces and disabled
bytecode writes before every native command per PLANS. Use unchanged
`prepare_exact_candidate.py prepare`, then its pinned `preflight` interface;
run candidate `check_agent_state.py` and `check_git_whitespace.py --worktree
--json` / `--cached --json`. Complete the latter even if expensive; retain
incomplete attempts and do not substitute raw-diff counts for the verdict.
Compare every baseline diagnostic path/line/type to the successor result, proving
representation substitution rather than omission or altered eligibility. No
historical count such as GOV-EP-003's 58 eligible findings is presumed here.

Record command/working directory, interpreter/tool hashes, environment policy,
native/policy exit, stdout/stderr hashes and candidate identity. Store final
validation results outside their frozen subject; if later included, package and
verify a new subject. Required FAIL/SKIPPED/incomplete checks block admission.

## Recovery, risks and decisions

No database/schema migration applies. The migration is a representation change
inside a new successor only. Write packages/provenance first, validate, then
notices into the owned seed; journal original/successor pins and completed steps.
On failure retain partial output and stop. Resume only against matching journal
and original pins, or create a separately authorized fresh destination. Never
delete, overwrite or roll back the original repository/candidate automatically.

Proposed design decisions: fixed 295-path notice set, seven complete retention
bundles, successor-only substitution, no policy changes, unchanged parent/history,
complete new/old coverage and external post-freeze results. These are submitted
for review, not recorded as accepted decisions. Review must resolve the raw-index
incident; additional active-consumer or path-limit conflicts require an amendment.
Runtime isolation, full execution and specialized assurance remain later gates.

## Progress

- [x] Resolve canonical task, explicit PLAN scope and accepted GOV-EP-003 precedent.
- [x] Read predecessor receipts and reproduce raw object-diff identity; pin the
  complete 295-path planning inventory and compare all 1,806 source hashes.
- [x] Specify baseline, substitutions, retention/manifest contracts, acceptance,
  resource gates, recovery and independent review boundary.
- [x] Submit PLAN at READY_FOR_REVIEW with the raw-index preservation limitation
  visible; no implementation, package creation or successor materialization.
- [x] Independent plan review, discrepancy disposition and human acceptance.
- [ ] Separate implementation/materialization grant and later PUB-V01 execution.

## Surprises & Discoveries

The blocker spans 295 ordinary evidence paths, not one diagnostic JSON. The old
cached scan was interrupted, so it supplies no overall policy verdict. Planning
inspection also exposed the raw-index mismatch described above; content/logical
equality is narrower evidence. Original current-stage/DoR navigation predates
materialization and must be read with the newer handoffs, not used as permission.

## Decision Log

2026-10-30: human acceptance received for Milestone 2 (Retention & Bounded Tooling)
and Milestone 3 (Successor Selection & Admission) implementation, bound to
independent review pub-v01-m2-m3-2026-10-30-r01 (verdict PASS WITH NON-BLOCKING NOTES)
and durable snapshot pub-v01-m2-m3-2026-10-30-r01.json. Candidate E:\pvs01-20261029
(tree 7c84f6..., manifest fc21f9...) verified and accepted. All 6 pre-Gate 5
conditions (index stat-cache disposition, runtime isolation, helper typing, DB grant,
runner authority) remain strictly BLOCKED. No remediation, Git recording, or Gate 5
execution is authorized. PUB-V01 remains BLOCKED; SECURITY HOLD ACTIVE.

2026-10-29: human acceptance received for this successor candidate selection
remediation PLAN, bound to independent review pub-v01-plan-2026-10-29-r01 (verdict
PASS WITH NON-BLOCKING NOTES) and durable snapshot pub-v01-plan-2026-10-29-r01.json.
Raw Git index discrepancy disposition accepted: preserve predecessor candidate
as immutable historical evidence and enforce process-local GIT_OPTIONAL_LOCKS=0
on successor candidate. Implementation, materialization and Git recording remain
unauthorized pending separate grants. PUB-V01 remains BLOCKED; SECURITY HOLD ACTIVE.

2026-10-29: apply GOV-EP-003's lossless representation/whole-candidate QA method
to a new successor only. Keep canonical evidence and predecessor source bytes.
Do not reuse old manifests or accept a hash-only whitespace exception. Stop at
planning review; disclose index preservation uncertainty rather than normalize
or restore evidence. No new task ID or product task-state transition is invented.

## Verification results

Planning-only checks and receipts are retained in
[the external PLAN evidence directory](C:/Users/Nguyen/.codex/visualizations/2026/10/29/01a187cd-6e6f-7723-83ac-dfe560da97d5/pub-v01-plan/).
Initial governance checker `python -B scripts/check_agent_state.py`: PASS / 0,
38 records and five historical warnings. The earlier sandbox invocation was
interrupted without a result; no PASS is attributed to it. Object-only comparison:
exit 2, expected historical raw diagnostics/hash; file/logical comparisons PASS.
Final document/link/whitespace/preservation QA is reported in `final-qa.json`
against the exact four planning subjects, including this untracked plan.
The first handoff QA failed on CRLF in newly authored text; only those new
blocks were rewritten as LF, preserving all predecessor document bytes. The
failed receipt is retained as `attempt-1-final-qa.json`. Governance PASS preceded
that EOL-only correction; affected document/whitespace/preservation checks rerun.
Raw-index preservation against the original candidate manifest is **NOT PROVEN**;
this exception is not hidden by successful documentation checks.

Full runner, product/helper implementation tests, mypy, DB, native-link suite,
specialized assurance and successor exact preflight: NOT RUN, outside PLAN.

## Outcomes & Retrospective

The design is READY_FOR_REVIEW; no remediation has been implemented. Review the
four-file planning diff and pinned diagnostic inventory, including the explicit
preservation limitation. Next action is independent PLAN review; after its
findings are resolved, human acceptance and exact implementation authority are
required. PUB-V01 remains BLOCKED, existing acceptance/history is unchanged,
and no commit, push, publication or SECURITY HOLD release is authorized.
