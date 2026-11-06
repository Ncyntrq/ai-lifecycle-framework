# GOV-EP-001 implementation handoff — 2026-10-22 (Asia/Bangkok)

Implemented under the human instruction **"Làm GOV-EP-001."** and the exact
[migration specification](../../plans/evidence-provenance-remediation.md).
Bounded verification PASS. Independent review, human acceptance and completion
recording remain pending. This is implementation evidence, not a review verdict.

## Retention and successor identities

All ten original bundle objects are retained byte-for-byte in
[the deterministic USTAR/gzip package](retained/GOV-ISO-001-2026-10-19.tar.gz).
Its SHA-256 is `9a17667a16868f2dae8b3d8d5a1e0f140f15e6b665f702859c61a1c1c7f4bd5d`.
[Provenance](provenance.json) separates original path/hash/size identities from
current storage identities and identifies the source candidate and human grant.

Five old JSON paths now contain explicit historical-reference descriptors; the
old checksum path is a labeled reference notice and the old README explains
retrieval. The three existing gzip files remain unchanged. The original README,
checksum inventory, QA assertion and diagnostic results are archive members,
not regenerated reports. [The additive erratum](erratum-2026-10-22.md) accounts
for the original QA claim contradicted by 7,119 CRLF sequences.

From the canonical repository root:

```powershell
python -B scripts/check_evidence_package.py --manifest docs/verification-evidence/GOV-EP-001/provenance.json
python -B scripts/check_evidence_package.py --manifest docs/verification-evidence/GOV-EP-001/provenance.json --extract .tmp/new-gov-ep-extraction
```

The extraction destination must not exist and its parent must exist. The reader
rejects bad pins, paths, links, missing/extra/duplicate members, invalid sizes,
truncated/oversized streams, incorrect references and existing destinations.
It validates storage integrity; it does not execute historical diagnostics.

## Executed checks

| Check | Result | Evidence |
| --- | --- | --- |
| Package/references and fresh extraction | PASS / 0; ten pinned originals and nine original checksum relationships | [command](checks/package.json), [extraction](extraction-check.json) |
| Targeted pytest | PASS / 0; 39 tests | [command and raw stream identities](checks/pytest.json) |
| Scoped Ruff lint and format-check | PASS / 0 for helper/test | [lint](checks/ruff-lint.json), [format](checks/ruff-format.json) |
| Fresh governance integrity after migration | PASS / 0; historical bindings resolve | [command](checks/governance.json) |
| Canonical exact-candidate preparation/preflight | PASS / 0 | [preparation](candidate-attempt-4/candidate-preparation.json), [preflight](candidate-attempt-4/candidate-preflight.json) |
| Worktree whitespace gate | PASS / 0; raw Git 0; zero findings | [report](candidate-attempt-4/gate-worktree.json) |
| Cached whitespace gate | PASS / 0; raw Git 2; 58 eligible, zero ineligible | [report](candidate-attempt-4/gate-cached.json) |
| Finding/provenance comparison | PASS; all 7,119 old findings accounted for, all 58 eligible findings/proofs unchanged | [comparison](comparison.json) |
| Canonical Git, protected files, old candidate preservation | PASS | [initial baseline](before.json), [preservation](preservation.json), [final QA](final-qa.json) |

The cached gate compares HEAD to the selected index; worktree compares index to
working bytes and therefore has no delta in the exact candidate. Raw Git exit 2
is retained, not suppressed. Existing policy admits the 58 proven historical
findings. No whitespace checker, policy, attributes, whitelist or exception changed.

Command records identify the actual cwd, native exit and original/stored hashes
of each raw stdout/stderr stream. Streams are losslessly gzip-compressed; JSON
metadata uses UTF-8/LF. Every verification subprocess had a fresh empty external
bytecode prefix with bytecode writes disabled. Existing dependencies were used
without install/sync. All tests are synthetic and DB-independent.

## Exact reviewed subject and preservation

The new [inclusion map](candidate-attempt-4/inclusion-map.json) was recorded before
writing its disposable index. It retains all 315 frozen GOV-ISO paths: 308 are
byte-identical, seven are explicit representation substitutions. Seventy task
additions yield 385 selected files, including retained earlier-attempt evidence.
The originals behind those seven substitutions are present in the pinned package.

- Selected tree: `959e54498e7bde4396ad167ab810fbaecc439248`.
- [Manifest](candidate-attempt-4/candidate-manifest.json) SHA-256:
  `67a4bbea2620fbac95bc7f3057b9db6b3c4df55fcb1a21940e47aa805d203870`.
- Disposable repo: `.tmp/gov-ep-validation-4/candidate/repo`.
- Canonical HEAD remains `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`.

Final comparison, preservation and handoff metadata are produced after freezing
that subject. They do not rebind its manifest; helper/test and migration/reference
bytes remain the selected bytes. The live ExecPlan adds final outcomes to its
selected pre-verification snapshot. No unrelated user file, canonical index,
old review/run archive or protected existing candidate was changed.

[Preparation](prepared.json), [raw baseline inputs](baseline-inputs.tar.gz) and
the nine [intent/completion pairs](journal/) retain each publication/replacement
step and its before/after identity. [migrate.py](migrate.py) revalidates every
completed byte and journal on resume; it stops on unrecognized partial state and
never rolls back, cleans up or silently overwrites it. Staging remains under
`.tmp/gov-ep-001-staging`. Re-executing create-only preparation is not a rerun recipe.

## Earlier failures and limits

The first uv invocation failed because sandbox cache persistence was denied.
A task-owned cache resolved it; final scoped checks passed. Candidate attempt 1
failed in OS Temp with WinError 5 ([retained command/streams](checks/prepare.json)).
Attempt 2 stopped before index creation because its new scratch parent was absent;
its [inclusion map](candidate-attempt-2/inclusion-map.json) remains. The driver now
creates a fresh parent and subprocess Temp under task scratch. Attempt 3 prepared
and preflighted successfully; its [cached FAIL](candidate-attempt-3/gate-cached.json)
identified one extra EOF blank line in this task's live plan. Only that ordinary
document defect was corrected; [its worktree gate passed](candidate-attempt-3/gate-worktree.json).
Attempt 4 contains the correction and both gates pass. No old attempt was rewritten.

The historical full-run log has harness redactions outside its finding objects.
The comparison uses the retained, unredacted finding/proof objects and independently
matches all 7,119 ineligible coordinates to original packaged bytes. No pre-redaction
log was reconstructed. The original full runner remains FAIL; this task does not
close GOV-ISO-001/R02 or resolve the separate detector/STARTED-summary issues.

Full runner, mypy, native-link suite, DB/Docker/Alembic and publication were NOT RUN
under this grant. No staging or commit occurred. SECURITY HOLD remains ACTIVE.
Next: independent GOV-EP-001 review of retention, provenance, compatibility and
bounded verification; then explicit human acceptance/completion recording.
