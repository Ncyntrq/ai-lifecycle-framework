# GOV-ISO-001 operator secret-detector remediation — 2026-10-21

Authorized scope: fix the classified public-identifier collision without weakening
secret protection. No full verification or live DB/Docker/credential probe is run.
R02 remains OPEN. SECURITY HOLD ACTIVE. This is not independent review/acceptance.

## Change and provenance

This is a new version of `../host-admin-harness/`; the old bundle and all historical
host runs remain byte-for-byte unchanged. `payload.py`, `secret_detector.py` and
`build.py` are durable, inspectable sources. Both generated PS1 files embed the
detector, payload and frozen binding; runtime execution needs no sibling imports.

The historical failure was in
`../../host-admin-runs/verify-20261021T053854Z-9f00162371e4` (relative to the
GOV-ISO-001 directory: `host-admin-runs/verify-20261021T053854Z-9f00162371e4`).
Its SQL subprocess exited 0/PASS, then a secret substring collided with the public
database identifier in stdout, static command metadata and finalization metadata.
The original run remains FAIL with incomplete raw evidence; it is not relabeled.

The repair grants provenance only to exact JSON paths/values independently known
before inspecting that output:

- `actual_identity.database`: the fixed authorized database name, only in the
  DB identity report; neither arbitrary messages nor stderr get this exception.
- `command`: the exact static read-only SQL command or full runner command
  assembled from pinned paths/hash and the fixed target, never DB environment.
- `target`: the fixed authorized target in safety/progress/final result records.
- Preservation snapshot entries: matching keys/values at their original paths
  in the pre-credential snapshot. New/changed keys or values get no exemption.

All occurrences are scanned, including overlaps. Complete credential URLs and
whole-token secrets are always blocked. Password/percent/plus/UTF-8/UTF-16LE and
JSON-escaped representations are retained in the detection set. No word-boundary
heuristic or global identifier/path allowlist is introduced. Public spans require
valid canonical ASCII JSON strings; malformed/duplicate-key JSON fails closed.
Other stdout, all stderr, JUnit and runner logs retain strict byte scanning.
A future ambiguous collision in unstructured output will therefore still stop
the run, preserve filtered evidence and require diagnosis; this patch does not
promise that unexecuted full verification will pass.

Final result scanning precedes final status determination. Terminal output uses
the same sanitized bytes written to result.json, including finalization-only
secret violations. Redaction still means FAIL and raw_evidence_complete=false.

## Executed bounded validation

- `python -B .../test_secret_detector.py`: **24 tests PASS**, exit 0. Synthetic
  credentials only; subprocess calls in boundary tests are test doubles. Lines
  saying `Running: db-readonly-preflight` in test stdout refer to those doubles,
  not a real DB probe. Raw test stdout/stderr and exit records are retained.
- Attempt 1: 18 pure detector tests passed; five boundary-test setups/cleanups
  failed with sandbox OS Temp WinError 5. Its logs are retained. Fixtures now use
  unique workspace `.tmp/secret-detector-test-*` directories, retained without
  ACL changes or recursive deletion. Attempt 2 passed 23 tests; final run adds
  the terminal/finalization leak regression and passes all 24.
- Python AST parsing of both embedded payloads and embedded SQL/guard strings;
  PowerShell parser validation only. No PS1/harness entry point is executed.
- `preservation.json` records canonical HEAD/raw index/logical index/staged diff,
  all 315 existing candidate file hashes, manifest, and pre-existing canonical
  files. Only current.md and the ExecPlan are authorized existing-file changes.
- SHA256SUMS.txt binds the delivered files and stored validation evidence.

## Candidate and next operation

Existing candidate remains physically unchanged:
`E:\source\repos\ai-lifecycle-framework\.tmp\goviso-host-admin\20261020T175630Z-b8408a4e142f\exact-candidate\repo`.
Its manifest SHA-256 remains
`3b946463543d6126db187207ff2a26b80f7ab708b09da22ad048b3e8ddfad43b`.

The handoff updates to `docs/current.md` and `docs/plans/exact-candidate-isolation.md`
change two frozen subjects. The new binding updates only those two hashes/sizes;
315 selected files, 138 subjects, source recipe and canonical Git pins stay fixed.
Do not pass the existing candidate to the new verifier expecting acceptance:
the current-subject check must fail closed. Future authorized preparation must use
this bundle's `Rematerialize-GOVISO.ps1` (the unchanged canonical helper mechanism,
not a checkout), then use its freshly returned candidate path/manifest hash with
this bundle's `Verify-GOVISO-R02.ps1`. Neither operation was executed here.

The current restriction remains: do not rerun full verification. No candidate
runtime, product implementation, canonical runner, canonical staging or Git
history was changed; no commit or push was made.
