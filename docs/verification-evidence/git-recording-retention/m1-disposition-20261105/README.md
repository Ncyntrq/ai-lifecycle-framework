# M1 cached-gate disposition — review handoff

Observed 2026-11-05 (Asia/Bangkok). The human authorizes diagnosis, disposition and
scope-amendment preparation only. **Amendment READY_FOR_REVIEW; M1 BLOCKED.**
No expanded implementation, retention package/reference creation, original-evidence
edit, independent review record, canonical migration, staging/commit, Gate 5 or
publication occurred. SECURITY HOLD ACTIVE.

[Proposed amendment](../../../plans/git-recording-gov-ce-evidence-amendment.md),
[parent canonical PLAN](../../../plans/git-recording-evidence-retention.md),
and [original blocked M1 handoff](../m1/handoff.md).

## Result and minimum proposed scope

All **19,348** ineligible tuples in both recorded cached reports are reconciled:
19,343 CRLF-only findings, four trailing-space findings on unified-diff context
lines, and one EOF diagnostic on the last such line. The patch has five findings
on four lines (52, 98, 118, 120), with a dual diagnostic at line 120. All nine hunks
are structurally consistent; no patch was applied. All source hashes still match
the original M1 and current disposition baselines and both frozen exact manifests.

The exact newline writer/transport is unproven. The demonstrated causes are the
original stored representation, ordinary-artifact proof ineligibility and earlier
QA coverage/subject boundaries. Earlier scoped PASS and historical DoR PASS remain
valid for their original scopes; M1 cached FAIL remains FAIL. The other 211
eligible immutable RT1 review findings retain their original proof/classification.

Proposed minimum: retain **all 31 GOV-CE originals / 5,274,777 bytes**, then prepare
**six** external references after new authority: five failing paths plus README.
The README advertises a native-baseline QA recipe and is already a normative
subject of the twelve-subject GOV-CE review. Its predecessor remains recoverable
through the unchanged locked archive; a future reference closes the human/native
JSON consumer contract. The historical recipe is preserved, not run or rewritten.
The original fixed 598/nine contract stays unchanged. Proposed aggregate after
acceptance/grants is 629 originals / fifteen references, not current authority.

## Evidence and reproducibility

- `baseline.json`: 1,993 original file pins plus HEAD, branch, raw/logical index
  and cached patch identity, captured before disposition subject edits.
- `analysis-command.txt`: retained source of the executed Python forensic audit.
  It verifies the old native evidence package, replays the complete raw streams
  through the unchanged parser, reconciles exact tuples and pins original files.
  It writes only fresh disposition receipts exclusively. Do not rerun it over
  existing receipts or execute the old GOV-CE QA recipe that overwrites qa.json.
- `analysis.json`: measured representation, five path-level counts, hunk structure,
  direct archive binding, scoped historical QA interpretation and initial edges.
  SHA-256 `28f52b9e1a4f51529ac590337d4b007e61dab4cacb0a4eddb83621c823fcaf68`.
- `finding-ledger.jsonl.gz`: all 19,348 findings, artifact ID/path-map, exact line,
  diagnostic type, type eligibility, ineligible disposition and source-line digest.
  Decoded SHA-256 `c874ccf50def291485f15788d8b70c10467391f69fb676145c034c4f11cf2ad7`.
- `parser-input-check.json`: parser SHA-256
  `8ba955f4953e1aef78669010e3df13de43056a11c29549ca886364caf1a9794e`
  matches both frozen subjects. This is replay/input equality, not a fresh gate.
- `proposed-scope.json`: exact 31-member/six-reference proposal, original hashes,
  source namespace and unchanged review/archive pins. SHA-256
  `1ee1a5b047674e0aa75c7c682dcd12473dbde7abd2d9e1cc02e5baf604a4d9ab`.
- `metadata-edges.jsonl.gz` / `hash-namespace-ledger.jsonl.gz`: preserved preliminary
  path/digest and generic leaf analyses. Their initial non-path bucket includes
  root-file and Git-object cases resolved by the final typed audit below.
- `complete-dependencies.json` / `complete-dependency-ledger.jsonl.gz`: final
  classification of every one of 12,228 SHA-256-valued JSON leaves: 85 internal
  member declarations, 20 existing review/archive digests, 11,369 historical
  outward-path declarations, 696 Git-object, 30 tree-listing and 28 other historical
  identities. All 85 internal and 20 review/archive digests match; no unclassified
  leaf or internal mismatch. Outward declarations are preserved historical
  assertions, not a claim of replay/current-state equality. Decoded final ledger
  SHA-256 `b0ba7d1345483117e6b85b20887ed7cfdcc31fd14c398ee714b78d7671fab5d4`.

The supplemental JSON-leaf audit executed through Python stdin. Its typed rule
maps known file/input/subject/selection containers and record/archive peer fields
to paths, fingerprints/objects to Git objects, historical_trees to tree listings,
and an explicit finite set of index/diff/config/operator/selection digest fields
to historical identities. Unknown cases fail the audit rather than being ignored.
Each row retains source JSON pointer and namespace for independent reproduction.
The final typed ledger supersedes preliminary generic classification only; earlier
analysis receipts remain unchanged.

Startup `python -B scripts/check_agent_state.py --json` completed PASS/0, 44 records,
five existing warnings. Complete ledger/source and document QA PASS/0:
19,348 unique tuples/source-line hashes, all 31 original pins and all 1,993 baseline
files preserved, twenty local targets valid, HEAD/raw+logical index/cached diff
unchanged. Post-write governance and final packet identities are retained
separately. No source tests, fresh cached gate,
M1 rehearsal or old historical producer is rerun by this disposition operation.

## Independent Review handoff

Review the amendment and this bounded evidence packet, not a silently expanded M1
implementation. Independently verify full tuple/line coverage, dual EOF diagnostic,
ordinary-artifact proof rules, source/native-manifest equality, original QA scope,
the native-baseline consumer, twelve-subject archive continuity, complete namespace
classification and the minimum six-reference proposal. Check that 31 members are
retained without importing unrelated historical whole-repository states, and that
base M1 packages/pins and all current source originals remain unchanged.

No independent verdict is supplied by the author. Review remains read-only;
record/archive creation needs its own explicit grant and must self-exclude those
new record artifacts. Human amendment acceptance and exact M1 supplement grant
remain separate. Existing failures, prior records/archives and frozen attempts
are not overwritten/rebound. The review-ready proposal does not make M1 ready:
M1 remains BLOCKED, and M2/M3/Gate 5/publication remain unauthorized.
