# GOV-ISO-001 five-error typing remediation - 2026-10-20

Outcome: **typing repair PASS; full verification BLOCKED; SECURITY HOLD ACTIVE**.
This is executed remediation/verification evidence, not independent re-review,
human acceptance, VERIFIED/DONE, or permission to stage/commit/publish.

Only the existing `tests/unit/test_exact_candidate.py` changed. Four names now
import directly from their defining module; a `cast(str, ...)` resolves the
optional return annotation of successful `py_compile.compile(doraise=True)`.
The same runtime objects, calls and test assertions are retained.
`typing-only.diff` and compressed before/after bytes bind the exact edit.

| Check | Executed result |
| --- | --- |
| Scoped mypy | PASS / 0; 1 source file |
| Canonical mypy `src migrations tests` | PASS / 0; 94 source files |
| Scoped Ruff lint / format | PASS / 0 |
| `test_exact_candidate.py` | PASS / 0; 32 passed in 192.65s |
| Five required native link cases | SKIPPED; all 5, pytest exit 0; no coverage closure |
| Standard exact preparation | PASS / 0 |
| Candidate module resolution probe | PASS / 0; module loaded from candidate |
| Standard Windows PowerShell full invocation | BLOCKED / 1; script execution disabled before runner body |
| Standalone candidate inventory preflight | PASS / 0; no missing/extra/mismatched bytes |
| Candidate `alembic heads` | PASS / 0; `b62f4e9a730c` |
| DB current / agreement / full suite / metadata | NOT RUN |
| Final canonical governance | See final-governance.json and raw logs |

DB authorization remains exactly `localhost:55432/ai_lifecycle_m2_test`.
Actual database revision is **UNOBSERVED**, not the file head. The read-only
availability probe records Docker daemon unavailability and WinError10013 on
loopback; it does not prove the server itself is down. No credentials were guessed,
PostgreSQL connection opened, migration opt-in supplied, or schema operation run.
No elevation or execution-policy/security change was attempted.

Candidate HEAD: `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`.
Candidate tree: `884c1da899db8baf73bcb28383dbdcfa28250204`.
Manifest SHA-256: `659e2ce8ce19293050cc4b26825d128c3ef1641aeb3313faea83dcd517e0b740`.
Selected files: 315.

The user-authorized disposable source/index starts from canonical staged blobs,
then overlays current GOV-ISO reviewed subjects and scoped evidence at selection
time. `staged-base-identity.json`, `selection.json`, `exact-manifest.json.gz` and
`exact-preparation.json.gz` retain this identity. Later output logs are not
retroactively inserted into that candidate. The standard helper materialized
the final candidate. `setup-attempts.json` discloses the two earlier setup failures.
The copied local dependency environment is separately trusted runtime, with
candidate `src` explicitly first in PYTHONPATH; the resolution probe retains
actual interpreter/module/search paths. No dependency installation occurred.
The blocked runner produced no runner before/after reports; the standalone
final-inventory report is explicitly separate and is not full-run certification.

`preservation.json` confirms original HEAD, raw index, semantic index, staged
patch, historical review records/archive, and all other baseline files unchanged.
The archived reviewed-file manifest remains intact (106 subjects); the authorized
test edit has new working bytes and is bound by the new candidate manifest.
The candidate manifest, candidate index and selected source bytes are preserved.
No original staging, commit or push occurred. Existing ExecPlan/current.md were
left unchanged to respect the latest explicit single-file repair restriction;
this evidence bundle records current results and the resumable next action.

Remaining work: execute all five native cases without skips and run the standard
full candidate contract against the existing authorized dedicated DB in a capable
environment. The current host restrictions and missing DB configuration remain
blockers. No new implementation defect was observed, and no other fix was made.
The immutable FAIL review and GOVISO-R02 remain open.

Every executed captured command has a JSON command/exit/input/output-hash record
and gzip raw stdout/stderr. `SHA256SUMS.txt` covers this bundle except itself.
