# Git Recording retention — planning evidence

Observed 2026-11-05 (Asia/Bangkok). [Canonical PLAN](../../plans/git-recording-evidence-retention.md)
is READY_FOR_REVIEW; independent review/acceptance pending. This directory contains
planning receipts only. No original evidence, locked review/archive or candidate
was rewritten. No retention package, implementation helper, reference substitution,
canonical migration or Git recording was performed. SECURITY HOLD ACTIVE.

- `baseline.json`: 1,889 tracked/nonignored files and observed Git identity, captured
  after startup reads and before planning subject edits; excludes ignored runtimes.
- `analysis.json`: 181 pinned dependency paths, nine proposed substitution pins,
  598 whole-bundle original pins, archive intersections, reference search hits and
  read-only external precedent comparison. It is a specification inventory, not
  a package manifest or independent review. Its digest is pinned in the PLAN.

Executed offline analysis: three bundle inventories (578 + 10 + 10), all 982
external-precedent original hashes compared to canonical bytes, and all current
archive manifests inspected for intersections. The three affected archives cover
115/10/10 retained subjects, all currently matching; five chain binding pins are
retained. Basename search hits are candidates, with false positives explicitly
separated in the PLAN; dynamic-reader audit of the final implementation remains
required. This analysis does not prove a final commit allowlist or policy PASS.

Startup governance completed through Python `runpy.run_path` of the unchanged
`scripts/check_agent_state.py` with `run_name='__main__'` and script `sys.argv`:
**PASS, native exit 0, five existing legacy/supplemental warnings.**
Earlier direct startup attempts were interrupted without a verdict; they are not
PASS evidence. The completed invocation is an integrity check, not task authority.
Post-write governance and scoped documentation/preservation results are recorded
separately in new task-owned QA receipts. No source tests, canonical mypy/S1,
full runner, DB, Gate 5, external candidate execution or publication is run.

The Python stdin documentation/inventory/preservation check completed **PASS/0**:
25 local targets and two anchors, UTF-8/LF/fences/trailing-whitespace checks,
analysis pin, all 1,889 baseline originals, and HEAD/branch/raw index/logical index/
cached patch. Removing only this task's delimited additions reproduces the two
shared documentation originals byte-for-byte. See `planning-qa.json`; its observed
new-file list precedes later task-owned QA receipts. A final check covers those
receipts as well. Native `git diff --check -- docs/current.md
docs/plans/continuous-execution-governance.md` completed **PASS/0**; the latter is
untracked, so direct full-text QA, rather than tracked diff alone, covers it.

Post-write governance runs `python -B scripts/check_agent_state.py --json`.
`governance-result.json` records its actual exit/status/counts and raw stream
hashes; `governance.stdout.gz` / `governance.stderr.gz` retain exact output bytes.
This invocation checks the post-handoff contents. It does not check a migrated
or staged candidate. Final preservation/document checks are in `final-qa.json`.

Completed post-write governance: **PASS/0, 43 snapshots, five existing warnings**.
The planning baseline already contains all 43 review records; no record was added
or removed. Historical attempt prose reporting 42 is not the current inventory.
