# M2 Lossless Supplement Amendment

2026-11-05, Asia/Bangkok. Canonical specification for the proposed M2 supplement.
**Planning: READY_FOR_REVIEW. Implementation: BLOCKED. Scope acceptance and new
budget: PENDING. SECURITY HOLD ACTIVE.** This plan neither accepts itself nor
reopens M2 final gates. The human grant in the current chat authorizes only
PLAN/SPECIFY, planning QA, integrity evidence and durable handoff.

## Objective, authority and baseline

Resolve the expanded M2 evidence representation boundary without changing raw
historical bytes, historical verdicts, policy eligibility or the canonical index.
The accepted [parent plan](git-recording-evidence-retention.md) and
[M1 amendment](git-recording-gov-ce-evidence-amendment.md) remain accepted for their
identified contents. This proposed amendment adds a separate contract; it does
not retrospectively expand those acceptances.

Sources, in addition to [PLANS](../../.agent/PLANS.md), the
[task contract](../agent/task_execution_contract.md),
[review contract](../agent/review_contract.md) and
[continuous execution protocol](../agent/continuous_execution.md):

- [RCA_COMPLETE](../verification-evidence/git-recording-retention/m2/rca-cached-fail-20261105/RCA.md)
  and [durable handoff](../verification-evidence/git-recording-retention/m2/rca-cached-fail-20261105/HANDOFF.md).
- [Exact proposal](../verification-evidence/git-recording-retention/m2/rca-cached-fail-20261105/analysis-v2/remediation-proposal.json),
  [109-member inventory](../verification-evidence/git-recording-retention/m2/rca-cached-fail-20261105/analysis-v2/bundle-inventory.json),
  [metadata ledger](../verification-evidence/git-recording-retention/m2/rca-cached-fail-20261105/analysis-v2/metadata-ledger.json),
  [review bindings](../verification-evidence/git-recording-retention/m2/rca-cached-fail-20261105/analysis-v2/review-bindings.json).
- Latest Independent Review, subject
  `git-recording-retention-m2-rca-and-supplement-proposal-20261105`:
  **FAIL (BLOCKED — SPEC incomplete for implementation)**. The read-only review
  was delivered as an attachment in chat `ai-lifecycle-framework`, turn
  `9bc71f5c-1f86-45fd-b37f-58a80e5b7811`. Its byte-exact
  [source copy](../verification-evidence/git-recording-m2-supplement-plan-20261105/independent-review-source.txt)
  has SHA-256 `c07fecbebb9889a218633ece6ab7fff252cc756c801b58cbf7151565904d3ffa`.
  This is source preservation, not a newly authored v2 review record or acceptance.

Observed startup: branch `main`, HEAD
`d5f1df91570438b9b79e654d3ddabf8ff8c2637f`, no staged diff. There are extensive
pre-existing modified/untracked governance, plans, tools, tests and evidence;
the [planning baseline](../verification-evidence/git-recording-m2-supplement-plan-20261105/baseline.json)
pins 2,264 existing selected workspace files and the raw index. Preserve all of
them. Only this new plan, its new evidence directory and one additive current.md
handoff block are planning writes. No branch/worktree changes are authorized.

M2 has fifteen installed references and remains BLOCKED at valid cached FAIL/1:
26,715 ineligible findings across 37 paths, zero gate errors. Earlier long-path
ERROR/2 and every failed attempt remain immutable. Selection expanded from 959
to 1,151 files; M1 PASS does not admit that enlarged subject. Current-stage and
older parent-plan next-action prose lag this canonical RCA/M2 evidence; they do
not authorize restarting migration or supersede this planning-only grant.

## Finding disposition and pending human decisions

| Finding | Specification/disposition | Closure authority |
| --- | --- | --- |
| RET-01 | This canonical amendment defines membership, consumers, readiness, gates, recovery and handoff. | Independent planning review must assess the actual plan and QA. Author does not declare the review finding closed. |
| RET-02 | Propose exactly the scope and G3 two-identity disposition below; no archive rewrite. | Explicit human acceptance of this revision, 109/41/68 scope and both G3 views remains mandatory before implementation. |
| RET-03 | Propose a separate maximum TWO-attempt supplement budget below. | Human budget grant remains pending; zero supplement implementation attempts authorized or spent now. |
| RET-04, non-blocking | Invocation-only long-path handling below. | Future implementation proves configuration preservation and unchanged gate semantics. |

Human acceptance must identify the reviewed plan/content pins, exact scope and
G3 disposition, the granted attempt cap (at most two), operations/resources and
continuation boundary. Acceptance alone is not an execution grant. A later
explicit grant may cover the ordered supplement Work Package through its shared
implementation review boundary; it cannot waive intervening mandatory gates.

## Exact proposed scope and preservation contract

All prefixes below are under `docs/verification-evidence/`. Membership is the
finite list in the linked RCA `analysis-v2/bundle-inventory.json`, **not** a future
recursive directory glob. The proposal's `proposed_references` list is the exact
41-path replacement boundary; SHA-256 and size there identify pre-replacement
originals. Planning QA pins both source documents and reproduces these sets in
`scope-lock.json`. Drift, a missing member or an additional required replacement
requires stop and a bounded reviewed amendment, never automatic scope growth.

| Bundle prefix | Members | Original bytes | References | Live members unchanged |
| --- | ---: | ---: | ---: | ---: |
| COMMIT-A/20261026-a3-stat-cache-failure/ | 38 | 1,248,687 | 8 | 30 |
| GOV-CE-001-RUNTIME-PILOT-G3-20261105/ | 10 | 62,058 | 2 | 8 |
| GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/ | 17 | 747,943 | 14 | 3 |
| GOV-CE-001-WP-AMENDMENT-20261105/ | 13 | 771,460 | 6 | 7 |
| GOV-CE-001-WP-INTEGRATION-20261105/ | 31 | 1,105,882 | 11 | 20 |
| Total | 109 | 3,936,030 | 41 | 68 |

The 41 comprise 37 diagnostic paths and four clean coverage/retrieval READMEs.
G3 README already belongs to the 37; do not count it twice. Keep whole bundles,
including failed attempts, clean metadata and empty outputs. Archive all 109;
replace only 41; retain the other 68 live bytes unchanged.

| Contract | Existing, immutable | Proposed aggregate |
| --- | ---: | ---: |
| Originals | 629 / 48,941,130 bytes | 738 / 52,877,160 bytes |
| Deterministic packages | 4 | 9, exactly five new packages |
| References | 15 installed | 56, exactly 41 additional |
| Unchanged live originals | 614 | 682 = 614 + 68 |

New membership must have zero overlap with the 629. Preserve the existing four
packages, both provenance contracts, default fixed 629 pins, fifteen installed
references, records, snapshots, failed envelopes and source HEAD/index byte-exact.
Do not reinstall or roll back the existing fifteen references. The failed frozen
manifest `9cbd6b707649121256086107e2799f2b08c7cece559b1b4330595d5b29e7f901`
continues to describe its old subject; it cannot certify a new representation.

## G3 revision and consumer contract

For `GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md`, preserve these separate views:

| View | Bytes | SHA-256 | Meaning |
| --- | ---: | --- | --- |
| Historical manifest/archive | 4,664 | `9fbf82db20411b23ef2ad8637c9dce376d68c39eb371cbc24feb960eb09a061a` | Reviewed archived revision; old manifest continues to describe it. |
| Live original at M2 baseline | 4,665 | `a10ac9af6352b210b6c054a3e4c2a4e834bde79f28058eb444664e99cd2fc427` | Exactly one additional final LF; retain verbatim in new G3 package. |
| Future reference | Newly pinned | Determined only after authorized preparation | Retrieval descriptor, neither historical payload nor newly accepted original. |

Do not trim the live original, repair/recalculate the historical manifest,
regenerate/rebind the historical archive, or claim historical acceptance covers
the added LF. No writer attribution is established. New provenance and the G3
reference explicitly describe both identities, their one-LF relationship and the
scope of each checksum. Historical internal metadata must be evaluated against
its historical namespace, not the descriptor or a reserialized live inventory.

Before promotion, construct a complete consumer map for all 109 members:
incoming Markdown edges, whole-bundle qa/integrate/handoff scripts, explicit
metadata/checksum maps, outward historical declarations and active native readers.
Each edge names original path, historical revision where applicable, selected
representation, retrieval route and verification disposition. The RCA found 101
internal matches, one G3 discrepancy and 19 historical outward declarations;
preserve these distinctions. Preserve 71 subjects in four GOV-CE review archives
(70 live matches and the G3 revision difference). Historical archive fallback
must keep working; new descriptors receive separate review, not inherited PASS.

Top READMEs explain extraction/coverage and warn that historical recipes/command
receipts describe their captured environment; they must not advertise replay of
qa.py, integrate.py or handoff.py against the current repository. Native JSON
readers must consume extracted originals, never parse descriptors as original
JSON. Audit active scripts/tests/.github/.agent and dynamic readers; absence of
literal prefix matches alone is insufficient. An unresolved required consumer
or any need for a 42nd reference is a mandatory stop, not permission to extend.

## Definition of Ready and implementation boundaries

Planning admission is satisfied by the explicit current grant and the linked
RCA/review. Implementation is **BLOCKED** until all eight elements resolve:

| DoR element | Required evidence before implementation |
| --- | --- |
| 1. Outcome | Lossless five-bundle representation with exact 109/41/68 boundary. |
| 2. Requirements | This plan independently reviewed; human accepts exact pinned revision and G3 disposition; accepted parent/M1 authority preserved. |
| 3. Boundary | New supplement namespace, additive retention validator/affected tests and bounded selection/journal orchestration only; exact 41 canonical paths. |
| 4. Invariants | Preserve all old evidence, contracts, policies, HEAD/index and 68 live members; consumer/review namespace separation. |
| 5. Preconditions/authority | Explicit new budget and tooling/packaging/rehearsal/promotion/exact-gate grant with authorized fresh external target roots; no overlap/drift; consumer map complete before promotion. |
| 6. Acceptance | DoD and seven exact gates below, with zero unresolved required failures/skips. |
| 7. Verification | Scoped tests/static checks, full extraction and same-manifest gates; disposable external output roots explicitly bounded; no DB/full runner. |
| 8. Completion | Durable packet, independent migration review, separate human acceptance, separate Git authority; implementer stops READY_FOR_REVIEW. |

Future semantic boundaries: add an independently pinned fixed M2 supplement
contract/CLI route in `scripts/check_git_recording_retention.py` (proposed function
name `m2_supplement_contract`, not an existing API); affected tests in
`tests/unit/test_git_recording_retention.py`; create-only preparation, reference
installer and selection evidence under a fresh M2 supplement namespace. Do not
change default 629 behavior or accepted pins. No Core/Plugin/runtime API, schema,
state transition, dependency, whitespace checker, governance checker, exact
materializer or historical recipe edits. DB migration is not applicable.

Proposed canonical output namespace:
`docs/verification-evidence/git-recording-retention/m2-supplement/`, with
`retained/bundle-01.tar.gz` through `bundle-05.tar.gz` in the table's order,
`provenance.json`, prepared references, consumer map, journals and attempt receipts.
The implementation must refuse existing output collisions. Proposed new CLI
switch `--m2-supplement` is additive, not available today. It combines with the
existing `--gov-ce-supplement` route to validate all three fixed contracts; neither
switch changes the default contract or self-authorizes preparation/promotion.
The E3 command contract after implementation is:

```powershell
python -B scripts/check_git_recording_retention.py --gov-ce-supplement --m2-supplement --exact-manifest <manifest> --exact-manifest-sha256 <pin> --extract <fresh-extraction-root>
```

Require the aggregate extraction route to combine the three disjoint inventories
into one checked fresh root and report exact 738/9/56 totals. No hypothetical CLI
above was executed during planning.

Packages are deterministic regular-file-only tar.gz archives: pinned member names,
bytes and sizes, deterministic ordering/metadata/compression; reject traversal,
absolute/drive/alias paths, duplicate entries, symlinks, hardlinks/junctions,
truncation and unbounded expansion. Validate independent contract pins, not
manifest self-assertions. Build in fresh authorized external storage, then copy
new immutable outputs to a separate canonical supplement namespace when granted.
Publish packages -> new provenance -> prepared references -> inclusion map;
avoid hash cycles. Repeating deterministic preparation in separate fresh roots
must reproduce package bytes. No historical package rebuild/re-pin.

## Ordered work, budget and review checkpoints

Proposed single Work Package: **M2-SUPPLEMENT**, ordered children below. It is not
admitted for execution now. A future package grant must explicitly cover its
operations and transitions; otherwise stop at the narrower grant boundary.

1. **S0 Admission:** reconstruct Git/baseline, source pins, consumer map, old
   budgets, exact resource grant, accepted plan and G3 decision. Stop on drift.
2. **S1 Tooling and rehearsal:** additive validator, synthetic negative tests,
   exact 109-member extraction and consumer/review compatibility, five new
   packages/provenance and 41 prepared LF references; check original identity
   before/after every preparation. Demonstrate clean descriptor syntax.
3. **S2 Promotion:** after S1 checks PASS and surviving promotion authority,
   install exactly 41 references via per-path atomic replacement and durable
   intent/done journal; verify original/package/prepared/installed pins before
   each effect. No new human prompt needed for each path under an explicit
   package grant, but any mandatory integrity/consumer gate stops the package.
4. **S3 Exact admission:** fresh independent seed/envelope and seven gates below,
   preservation, immutable execution receipts and shared review packet.
5. **S4 Shared checkpoint:** READY_FOR_REVIEW for independently reviewed tooling,
   packages, consumers, G3 disposition, migration, selection and gate evidence.
   Implementer stops; independent review and human acceptance remain separate.

Planning checkpoint **CP-P** precedes S0: independent plan review, then explicit
human scope/G3 acceptance and new budget/grant. Execution checkpoint **CP-T**
precedes S2: S1 verification/consumer closure must PASS; if tooling-only authority
was granted, independent review/acceptance and a separate promotion grant are
required here. A grant covering the whole reviewed package may group S1–S3 at
CP-M under continuous-execution P3; it does not waive CP-T verification. **CP-M**
is the independent implementation/migration review after all seven gates. Only
after its human acceptance could separate M3/Git authority be considered.

Proposed budget identifier **M2-SUPPLEMENT-NEW**: at most **2 attempts**, pending
human approval, spent **0**. An attempt starts with the first S1 implementation
effect or a subsequent authorized correction of the failed supplement subject;
it includes its bounded ordinary fixes/tests and one fresh S3 admission sequence.
Record start, meaningful changed inputs, effects, exits and stop in a durable
ledger. A second attempt requires a diagnosed ordinary in-scope defect and a
surviving grant explicitly permitting correction/re-entry; create a fresh envelope.
It is not automatic permission to cross a mandatory stop. Integrity/safety drift,
uncertain side effects, new scope/consumer/authority conflicts or environment
workarounds stop for separate disposition even if an attempt remains. After two
attempts stop; no third attempt or renaming a retry as QA. Planning QA consumes
none of this implementation budget.

For accounting, the first required verification/admission failure ends the active
attempt: any subject correction followed by verification consumes the next
attempt, even if it happens before S3 or is called an ordinary fix. Deliberate
synthetic negative test cases are expected test behavior, not failed admission
attempts. Read-only diagnosis consumes no new attempt; unchanged command retries
and environment workarounds remain prohibited without their own authority.

Old budgets remain segregated: initial two corrections spent; classification
re-entry one of two spent, one remaining **only** for historical
preserved/current.md classification; timeout 1/1 spent; long-path 1/1 spent.
Neither transfer nor reset is permitted. Existing reference installation is not
replayed. Every interrupted/resumed attempt reconciles journals before effects.

## Seven exact gates and verification strategy

The following are **future required checks, NOT RUN by this planning task**.
Use one fresh manifest and independently recorded SHA-256 throughout gates 2–7;
gate 1 produces that manifest. Record selected tree/index/HEAD, tool and command
identity, full raw stdout/stderr, native exit and policy exit separately.
Preparation PASS alone is not admission. Canonical-only PASS cannot replace
selected-candidate checks. Never reuse the frozen failed M2 manifest.

| Gate, canonical order | Execution and PASS criteria | FAIL/stop criteria |
| --- | --- | --- |
| E1 Seed Preparation & Isolation | Complete dependency/consumer/inclusion and exclusion maps, original-namespace links and selected floor; fresh independent index/seed; `prepare_exact_candidate.py prepare --source <seed> --destination <fresh-envelope>` exit 0, valid manifest and pinned digest, source index unchanged. | Missing dependency, unproved exclusion, unexplained file, unsupported path/filter, drift, timeout, nonzero exit or missing manifest: stop; no E2–E6. |
| E2 Fresh-bytecode Preflight | `prepare_exact_candidate.py preflight --root <candidate> --manifest <manifest> --manifest-sha256 <pin> --report <fresh-report>` exit 0, same bytes/modes/index/HEAD/inventory. Fresh empty external bytecode namespace as below. | Any mismatch, cache/isolation failure or nonzero exit stops forward gates. |
| E3 Aggregate Retention & Extraction | Existing base and GOV-CE contracts plus new fixed supplement route against exact manifest; all 738 originals / 52,877,160 bytes restore exactly in fresh extraction roots; all 9 package pins, 56 descriptors, 682 unchanged live originals, metadata namespaces and consumers PASS/0. | Missing/extra/corrupt/unsafe member, descriptor, package, consumer or undocumented metadata discrepancy; any required skip/failure stops. |
| E4 Governance Integrity | Candidate `python -B scripts/check_agent_state.py --json` PASS/0; all selected bindings/archive fallback valid. Compare baseline 50 bindings/five historical warnings; additional bindings need explicit justified inclusion. | Broken/stale binding, new unexplained warning, incomplete closure or nonzero exit stops. |
| E5 Cached Whitespace | Candidate `python -B scripts/check_git_whitespace.py --cached --json`, complete selected HEAD-to-index comparison, policy PASS/0, zero ineligible and zero gate errors. | FAIL/1 or ERROR/2 stops; do not run E6 after failed E5. Raw Git exit 2 may coexist with policy PASS only for valid proofs, never suppressed diagnostics. |
| E6 Worktree Whitespace | Candidate `python -B scripts/check_git_whitespace.py --worktree --json`, complete raw worktree-to-index comparison, policy PASS/0, zero ineligible/errors. | Any required failure/skip, parsing error, stderr environment error or drift prevents admission. |
| E7 Independent Postflight | Fresh independent preflight-style verification after execution, all manifest identities unchanged, no unexplained output/source leakage; source HEAD/index/configs and protected evidence preserved; exit 0. | Any mismatch/nonzero exit prevents READY_FOR_REVIEW. Run postflight/preservation even after earlier failure when a valid envelope exists; if E1 leaves no valid manifest, record E7 exact check SKIPPED and independently inventory all partial effects. |

Before each Python gate use a new empty external `PYTHONPYCACHEPREFIX` plus
`PYTHONDONTWRITEBYTECODE=1`; check namespace emptiness before/after, restore
process environment afterward and retain proof. `-B` alone does not prevent
reading stale bytecode. These partial exact checks do not authorize full
`verify.ps1`, Gate 5, pytest DB fixtures or S1 typing work.

**Invocation-only long paths:** for the raw Git `diff --check` child inside E5/E6,
pass `git -c core.longpaths=true ... diff --check ...` with the existing exact
arguments and comparisons unchanged. A process-local, in-memory orchestration
adapter may prepend that flag only to this matched raw-diff invocation; it must
assert the command shape, retain unmodified streams/exits, preserve attribute
absence/config fingerprint guards, test both gate modes and restore itself in
`finally`. No on-disk checker patch, persistent/local/global/system config,
environment-wide Git config injection, path shortening or timeout change is
implicitly allowed. Other Git invocations retain their normal configuration.
Log effective command and config fingerprints before/after. If this bounded
method cannot operate without semantic change, stop for a separate decision.

Before S2 also execute affected database-independent unit tests and scoped Ruff,
format and strict mypy checks for changed helper/tests/recipe only. Tests cover
bit-exact extraction, deterministic reproduction, corruption, alias/traversal,
duplicates/links/expansion, wrong pins, truncation, descriptor substitution,
consumer namespace errors, both G3 revisions and journal interruption/drift.
Required platform skips must be disclosed and resolved with authorized equivalent
evidence before claiming their invariant verified. Preserve GOV-EP-001/003
compatibility; disclose the existing GOV-EP-004 historical CLI limitation without
changing its verdict or misrepresenting it as a fresh PASS.

Final selection must close over tooling, new packages, descriptors, review
dependencies and selected QA receipts, including their representation. Raw
streams requiring retention need an explicitly bounded lossless representation,
not an ad hoc exception or unbounded new supplement. Final execution outputs
generated after manifest freeze remain clearly external, independently pinned
receipts bound to that manifest; do not inject them into the frozen subject.
Any later inclusion creates a successor subject requiring its own admission.

## Definition of Done

Planning DoD: canonical plan and exact scope lock exist; source review preserved;
inventory/hash/arithmetic, G3 identities, document links/whitespace and preservation
QA PASS with actual receipts; handoff names pending gates and zero implementation.
This satisfies planning delivery only, at READY_FOR_REVIEW.

Implementation DoD, contingent on future authority: all DoR gates satisfied;
exact 5/109/41/68 scope implemented with complete consumer map and journals;
old 629/four/fifteen and all historical bindings remain intact; full aggregate
restoration and seven exact gates PASS on one manifest; all required tests/static
checks resolved; failures/limitations/budgets and preservation evidence retained;
shared packet READY_FOR_REVIEW. M2 completion additionally requires independent
migration review and human acceptance. No automatic Git recording or publication.

## Impact & Conflict Analysis

| Surface / risk | Disposition and evidence required |
| --- | --- |
| Scope versus old acceptance | Additive new contract only; zero overlap; source inventory pins; explicit human decision prevents treating RCA or M1 acceptance as execution authority. |
| Historical bytes / G3 metadata | Preserve two revisions and old archive; verify extracted live original and historical archived payload separately; no normalized originals. |
| Consumer breakage | Complete edge map and extraction-based readers; old QA results are historical, not replay instructions. Stop on unhandled reader. |
| Selection recursion and new receipts | Prove every inclusion/exclusion, historical namespace and receipt disposition; do not drop 37 findings or assume M1 floor proves closure. |
| Concurrent dirty work / index | Before/after byte baseline; append-only current handoff with reversible block; stop on unexpected writer/drift; never stash/reset/unstage. |
| Integrity and policy | Unchanged whitespace/governance/exact helpers, independently pinned additive retention contract; no path/hash exemption or broadened proof. |
| Windows paths and runtime | Invocation flag only, preserve stderr and raw/policy distinction; isolated bytecode and unchanged config guards. New timeout/environment failure requires separate disposition. |
| Review provenance | Old review subjects/verdicts unchanged; supplement descriptors separately reviewed; archive fallback verified. |
| Resource/security | Fresh external roots need exact future authorization; no DB, source runtime, M3, Gate 5, remote or publication. SECURITY HOLD ACTIVE. |

## Rollback, interruption and recovery

Before any installation record baseline original hash/size, prepared reference pin,
package/provenance identities and durable per-path intent; after atomic rename
record installed pin/done. On interruption, inspect actual bytes and journal:
original matches means not installed; prepared reference matches means installed
even if done receipt is missing; neither match means stop without overwrite.
Do not replay uncertain effects. Recovery completes receipts only under surviving
authority and retains the interrupted history.

Default failure action is preserve partial state, run safe postflight/preservation,
write handoff and stop. Rollback is a separately authorized per-path operation,
never implied by this plan. If expressly granted for exact supplemental paths,
restore only installed references whose current pins still match the journal,
from validated extracted originals; verify byte identity and record recovery.
Never restore the 4,664-byte historical G3 revision over the 4,665-byte original.
Never roll back the original fifteen references, remove packages/failed outputs,
reset Git or mutate archives. Keep every failed envelope and package for audit;
new attempt uses fresh destinations, pins and manifest. No database rollback.

Durable resume reads this plan, scope lock, latest grant/acceptance, budget ledger,
consumer map, journals, Git identity and last gates; it first reconciles drift and
uncertain effects. An unchanged short prompt or another agent/tool adds no rights.

## Progress

- [x] Read canonical RCA/proposal/handoff and actual latest Independent Review.
- [x] Specify exact scope, preservation, G3 disposition, gates and proposed budget.
- [x] Execute offline planning QA and preservation; retain results in the packet.
- [ ] Independent planning review (CP-P).
- [ ] Human scope/G3 acceptance, new budget and explicit implementation grant.
- [ ] S0–S3 implementation/exact admission; independent CP-M and human acceptance.

## Surprises & Discoveries

The latest M2 review was a chat attachment, not a repository v2 record. Its source
copy is preserved with identity, without inventing a recorded review. G3's one-LF
difference predates M2; neither historical identity supersedes the other.
Governance startup is long-running; only its completed native exit is evidence.

## Decision Log

2026-11-05: Human authorized PLAN/SPECIFY and planning QA only. Proposed exact
five-bundle additive supplement, two G3 views and maximum two new attempts;
all three remain subject to independent review/human authority as stated above.
No scope, budget, implementation or migration acceptance issued by the author.

## Verification results

See [executed planning packet](../verification-evidence/git-recording-m2-supplement-plan-20261105/README.md)
for actual commands, source/content pins, QA results and limitations. Planning QA
is self-checking, not independent review. All seven M2 exact gates, implementation
tests, package preparation, reference promotion and full runner are NOT RUN here.

## Outcomes & Retrospective / Durable Handoff

Deliverable: planning READY_FOR_REVIEW, while M2 implementation remains BLOCKED.
Next operation is independent review of this plan and its exact scope/QA packet,
then explicit human scope/G3 acceptance and new budget/grant. RET-02/RET-03 are
pending human gates; no agent-generated text closes them. No second planning
cycle or implementation starts automatically. No staging/commit, M3, Gate 5, DB,
remote or publication. SECURITY HOLD ACTIVE.

## Execution admission stop — 2026-11-05 (Asia/Bangkok)

The later human scope/G3 acceptance and two-attempt budget are recorded in
[the acceptance handoff](../current.md). Startup for the separately requested
Codex S0-S3 continuation completed with **governance FAIL/1**:
`REVIEW_BINDING: archive record binding mismatch` for the amendment r01 review.
Therefore the conditional implementation grant is **not activated**. S0 is
BLOCKED; S1-S3 and E1-E7 are NOT RUN; CP-M READY_FOR_REVIEW is not reached.

[Stop evidence and durable handoff](../verification-evidence/git-recording-retention/m2-supplement/s0-admission-stop-20261105/HANDOFF.md)
preserve the completed checker result, binding diagnosis, source pins and full
pre-write Git/file baseline. The record is 15,468 bytes versus archive pin
15,467 bytes; subtracting one final LF in memory matches the archive pin. No
on-disk review record/archive repair, checker edit or retry was performed.
All ten review-subject live/archive payloads match. This does not cure the
failed record binding. Fifty other bindings pass; five historical warnings remain.

Progress: read-only S0 validates 738 originals / 52,877,160 bytes bit-for-bit,
the existing four packages/fifteen references, exact 109/41/68 scope and both
G3 views. Consumer closure and fresh external target-root admission remain
incomplete at this stop. No new package/reference/manifest or S1 effect occurred.
`M2-SUPPLEMENT-NEW`: cap 2, started 0, spent 0; all older budgets unchanged.

Impact & Conflict Analysis: observed integrity failure supersedes the current
handoff assertion of complete recording; human acceptance remains recorded,
but its integrity-dependent implementation condition is unsatisfied. Historical
plan/review payloads and all original evidence remain preserved. Only additive
execution-stop documentation is written. No Core/Plugin/schema or policy change.

Surprises & Discoveries: the record/archive mismatch concerns one final LF in
the review record, independently of the accepted G3 README one-LF disposition.
Neither shared byte pattern establishes actor/timing or permits normalization.
Decision Log: honor the mandatory S0 integrity stop; preserve both identities and
all budgets. Outcomes & Retrospective: separate bounded human disposition and
recording remediation, governance PASS and exact resource admission are needed
before S1. No automatic repair or unchanged retry; no staging/commit, M3,
Gate 5, DB, remote or publication. SECURITY HOLD ACTIVE.

## S0 binding recovery admissibility — policy stop, 2026-11-05

The new direct human recovery request is conditional on repository governance
permitting restoration. [Review storage recovery](../reviews/README.md#binding-schema-v2-and-durable-archives)
explicitly says "Do not restore subjects or rewrite records." No exception is
inferred; no record/archive is written. The pinned in-memory candidate (remove
one EOF 0x0A) passes the unchanged official archive validator for all ten subjects.
Prior delivery pins and 2,276 protected baseline files show no unexpected drift.
Writer admission was not attempted after the policy block; no exclusive-write
assurance is claimed. Full governance/whitespace are NOT RUN after this stop;
the previous completed FAIL/1 remains. No post-recovery PASS is claimed.

[Current recovery stop and external-resource proposal](../verification-evidence/git-recording-retention/m2-supplement/s0-binding-recovery-policy-stop-20261105/HANDOFF.md)
preserve exact identities, checks, policy source, requested resource paths and
limits. Impact/conflict: current conditional instruction does not resolve the
record-immutability restriction. Recovery needs an explicit bounded disposition;
resources remain ungranted. Progress: read-only validation complete, no recovery
effect, S0 remains BLOCKED. Surprises & Discoveries: technically reconstructible
record bytes do not themselves authorize changing the record. Decision Log:
honor immediate policy stop and preserve all predecessor evidence. Outcomes &
Retrospective: pending human disposition and external resource approval; do not
start S1-S3 or E1-E7. M2-SUPPLEMENT-NEW remains 0/2, old budgets unchanged.
No staging/commit, M3, Gate 5, DB, remote or publication. SECURITY HOLD ACTIVE.

## S0 recovery and R5 mandatory stop — 2026-11-06 (Asia/Bangkok)

The separate [S0 Decision](m2-supplement-s0-exception-resource-admission.md) was
human-adopted by its exact reviewed pins with recording B and finite external
grant. [Execution handoff](../verification-evidence/git-recording-retention/m2-supplement/recovery-01/HANDOFF.md)
records R0-R4 PASS: exact one-byte restoration, unchanged archive, global R3
PASS/0 (51 bindings), finalized independent planning-review recording and global
post-check PASS/0 (52 bindings), five historical warnings throughout; cached and
worktree whitespace both PASS/0 with zero findings/errors.

R5 resources admitted E:\m2s-20261105 (admission receipt only). Consumer/selection
closure stopped at the new review's verbatim source dependency (207 CRLF lines),
which is outside this fixed 109/41 contract and the S0 Decision's two-stream
representation. [Exact blocker/partial map](../verification-evidence/git-recording-retention/m2-supplement/recovery-01/R5-stop.json).
No ad hoc exclusion/representation, 42nd reference, normalization, finalized
record/archive rewrite or checker change. Required closure remains incomplete;
the external execution window ends early at the mandatory stop.

Recovery effect 1/1, separately accounted. M2-SUPPLEMENT-NEW remains started 0,
spent 0/2. Old budgets unchanged. 738 originals / 52,877,160 bytes, old four
packages/fifteen references and both G3 views preserved. No S1 tooling/test edits,
new packages or reference installation; S1-S3/E1-E7 NOT RUN, CP-M NOT REACHED.
Next requires a bounded reviewed/adopted lossless selection/retrieval disposition
for the new required provenance/receipts, surviving resource authority, and R5
closure. Existing scope/G3 acceptance remains intact; no implementation acceptance
or new planning is inferred. No staging/commit, M3, Gate 5, DB, remote or publication.
SECURITY HOLD ACTIVE.
