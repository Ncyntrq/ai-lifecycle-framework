# M1 execution handoff — 2026-11-05 (Asia/Bangkok)

**M1 tooling/retention/restore IMPLEMENTED; whole-subject verification BLOCKED.**
The successful READY_FOR_REVIEW condition is not established while the required
cached whitespace gate fails. This is a blocker handoff for independent assessment,
not independent review, acceptance, M1 closure or permission to start M2/M3.
SECURITY HOLD ACTIVE; no Gate 5, DB, canonical S1, Git recording or publication.

## Completed bounded work

- New helper `scripts/check_git_recording_retention.py`: independently pinned
  analysis/baseline, deterministic packages, complete checksum/member validation,
  strict reference checks and create-only extraction. Preparation never promotes
  a canonical entry point; repeated/incomplete preparation fails closed.
- Synthetic corruption, unsafe path/member/link/alias, expansion, extraction,
  source drift, interrupted preparation and partial exact-selection tests.
- Three packages: 578/10/10 originals, stored sizes 6,837,072 / 188,401 / 204,027
  bytes. All 598 original bytes (43,666,353 bytes total) round-trip exactly;
  all 564 checksum relationships resolve within retention.
- Nine prepared references under the new task-owned `prepared/` tree. All nine
  original canonical entry points remain byte-identical. Provenance SHA-256:
  `e580840993cd6ef4f2e9204d2136bf59ee17a2d80fa9d41eeb76ddb89bb4f32d`.
- Fresh external root `E:\grr01-20261105`, complete restore under `restore/`,
  independent seeds/exact subjects under `attempt-01/` and `attempt-02/`.
  No prior external envelope or canonical index was modified.

## Executed checks and limitations

Startup governance PASS/0: 44 review records, five existing warnings. Strict
scoped mypy PASS on the helper/tests/rehearsal recipe; Ruff lint/format PASS.
Retention regressions outside sandbox: **219 passed, two skipped** (real symlink
privilege unavailable). Real Windows junction/hardlink tests pass; simulated
reparse and archive link rejection pass. The initial three sandbox access-denied
regressions and the first typing/formatting failures remain retained; no test or
strictness suppression was added. See native check receipts in this directory.

GOV-EP-001/003 unchanged validators PASS. GOV-EP-004's full frozen validator
reports FAIL on its old protected `docs/current.md` pin, already different before
M1. Its unchanged package/provenance, 298 live representations and 346 checksum
relationships PASS separate component validation. At that check, all eight
protected paths matched the M1 startup baseline. Later authorized handoff additions
preserve the original shared-document bytes; final preservation checks remove
only these additions to reproduce the originals. No old pins were changed and the
full frozen-validator FAIL is not relabeled PASS. Old matching protected document
bytes were not recoverable from the inspected named history/archive/proof sources;
the incomplete external diagnostic view is preserved, with no invented recovery.

The first subject contains 866 selected paths and passes exact materialization,
preflight, retention and governance. Whole cached whitespace FAIL/1 (raw Git 2):
19,348 ineligible findings on five old GOV-CE-001 files; 211 eligible immutable
RT1 review findings retain their original proof. The worktree gate PASS does not
override cached FAIL. Final postflight and second-subject outputs are retained
under the external attempt check directories and summarized in final receipts.

Active-overlay link QA inspected 22 documents / 713 targets. It found one omitted
LF-only `exact-manifest.json`, already a pinned member of the 598 retained set;
attempt-02 explicitly adds its unchanged bytes. It creates no tenth substitution.
Every new subject preserves its predecessor and uses a fresh exact manifest.
The complete inclusion maps distinguish unchanged HEAD, authorized dependency
overlays, nine external reference substitutions and retained-but-unselected members.
They are rehearsal selections, not accepted commit allowlists.

## Scope conflict that blocks completion

The unchanged cached policy requires a separate disposition for these old files:

| Existing GOV-CE-001 artifact | Ineligible findings |
| --- | ---: |
| `baseline.json` | 7,423 |
| `governance-final.log` | 48 |
| `integration.patch` | 5 |
| `local-git-recording-2026-11-04-r03/dor-whitespace-cached.json` | 3,238 |
| `local-git-recording-2026-11-04-r03/dor-whitespace-worktree.json` | 8,634 |

All paths are below `docs/verification-evidence/GOV-CE-001/`; every byte still
matches the M1 baseline. None is among the approved 598 originals/nine replacements.
The GOV-CE-001 self-check README names baseline, incremental patch and raw
governance evidence and gives a reproducer consuming that baseline. The attempt
README identifies the old whitespace receipts. Retaining these selected
dependencies exposed the conflict; dropping them solely to produce PASS would
not demonstrate lossless dependency closure. New review binding alone cannot
make ordinary evidence eligible or exempt actual trailing spaces.

The current M1 grant does not authorize extending fixed retention membership or
the nine replacement paths, rewriting old evidence, changing policy, canonical
promotion, new independent review records or Git recording. Those operations
were not performed. See `additional-scope-blocker.json` for raw identities and
the actual gate classification. Required FAIL prevents VERIFIED/closure.

Next action: obtain a bounded, authoritative dependency/representation disposition
for these GOV-CE-001 artifacts through the applicable PLAN/amendment and review
gates. Preserve current outputs and all failed attempts. Do not rerun accepted
RT1 remediation, normalize these files, expand M1 implicitly, or start M2/M3.
Once that gate is resolved, use a new rehearsal subject and rerun affected checks;
never repair or rebind the frozen attempts.

## Completed final admission and durable evidence

Both attempts have now completed every required native gate and postflight:
materialization, exact preflight, retention, governance, worktree whitespace and
postflight PASS; cached whitespace FAIL/1 in both (raw Git 2, 19,348 ineligible /
211 eligible findings, no policy errors). Raw index equality is preserved around
each command, including failed admission. The second subject's 22 active overlay
documents / 713 targets and delivered tooling equality PASS link/anchor QA.

- Attempt 1: 866 files, tree `40e1578924662378f2d269baa48296634fdceb7b`,
  exact manifest `cce1a3538f599d323b74de329efe06e7fe1b8324035e65124af381e417358396`.
- Attempt 2: 881 files, tree `4479660a3e8ecd7cace819b83e109e7e62ea24ba`,
  exact manifest `f925c67cfc25dcc7631ebc8c4f6d02585a0fffdb2abb5f74b40473299c3a38a0`.
- [Final result](result.json) separates implementation, each PASS/FAIL/SKIPPED,
  dependency conflict, remaining grants and canonical preservation. Post-handoff
  canonical governance PASS/0, 44 records/five existing warnings; all 1,900
  baseline originals reproduce exactly after removal of authorized additions.
- `rehearsal-native-evidence.tar.gz` retains 54 exact native report/log, manifest,
  preparation and inclusion-map byte strings from both external envelopes, with
  independent member hashes in the result. Stored SHA-256:
  `8f356e53041ed63e41144e2f3ecc3eaa5f2daee33c251f907ca181ec760b0a06`.

These post-freeze validation receipts are outside both exact source selections;
they do not extend an old candidate identity. Future integration must select and
verify a new subject if including them. No M2/M3 work followed the failed gate.
