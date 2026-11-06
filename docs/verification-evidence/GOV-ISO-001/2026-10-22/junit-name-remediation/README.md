# GOV-ISO-001 — JUnit testcase-name secret-detector repair

2026-10-22 (Asia/Bangkok). IMPLEMENTED; bounded offline validation PASS.
Independent review and human acceptance pending; GOVISO-R02 remains open.
SECURITY HOLD ACTIVE. Full verification NOT RUN.

The direct human instruction authorizes repair of the classified JUnit
`testcase@name` false positive, with no full verification rerun. This successor
bundle preserves all earlier harnesses and evidence, including
`verify-20261022T081215Z-e6124718f0f5` and its already-redacted XML. It does not
restore, reconstruct or relabel historical raw evidence.

## Source and change boundary

Predecessor: `../host-admin-verifier-remediation/`; `source-provenance.json`
records copied input hashes. The core `secret_detector.py`, aggregate provenance,
candidate binding and PowerShell wrapper prefix/suffix remain byte-identical.
Only new XML provenance, its narrow finalizer integration, builder and associated
offline tests are changed. Runtime finalizer routes `full-pytest.xml` through
`protect_junit`; actual process outcome recording is unchanged.

`prepare-junit-reference.py` reads two manifest-pinned source files as AST, without
importing test/application code or collecting tests. It derives `junit-reference.json`
containing exactly 13 classified `(classname, name, public_reference)` entries:
eight contract cases and five malformed-reference cases. These values never come
from output being scanned, a password or environment credentials. On a future
run, `JUnitProvenance` verifies both source hashes against the pinned candidate
manifest and bytes after exact preflight, before `db_preflight` reads credentials.
Source drift stops execution rather than extending the trusted set.

## Protection invariant

Only the plugin-reference substring inside the canonical raw `name` attribute
of an exact source-pinned `(classname, name)` pair receives provenance, under
`testsuites/testsuite/testcase`. The entire test name, other attributes, class
names, failure/error/skip messages, stdout/stderr and XML body are not exempt.
Namespace changes, unknown/changed names, entity-encoded names and duplicate cases
cannot acquire those spans. There is no global word/reference allowlist.

The original byte scanner still examines all occurrences and overlaps. A whole
reference token, full testcase name, cross-boundary secret or credential URL is
blocked even where a shorter public substring would be a collision. Valid safe
XML retains exactly its original bytes; no XML serialization is used on output.
An additional entity-decoded scan catches XML-escaped disclosures in attributes
and text. Encoded disclosure or invalid/unsupported XML is withheld as a whole;
DTD/entity declarations, processing instructions and alternate encodings fail
closed. Parser error text is never logged. Such a violation invalidates evidence,
latches the existing failure flag and cannot become raw_evidence_complete=true.

## Executed checks and limitations

- `tests-attempt-1.json` / raw stdout/stderr: **79 tests PASS**, exit 0. Includes
  57 predecessor regressions and 22 new JUnit checks. The source-derived fixture
  uses a synthetic component/secret, covers all 13 positions, and verifies exact
  byte retention plus disclosure, ambiguity, malformed XML and drift rejection.
- Mocked actual finalizer checks: child exit 1 stays COMPLETED/FAIL with
  FULL_RUNNER_FAILED and complete safe raw XML; child exit 0 with genuine XML
  disclosure remains process PASS but overall FAIL/incomplete evidence. Safe
  XML plus child exit 0 retains overall PASS. Final checksums cover stored bytes.
- `build.json`: embedded Python and DB-snippet AST/compile checks PASS; no payload
  execution. `syntax-final.json`: Windows PowerShell parser PASS, exit 0.
- Fresh empty isolated bytecode namespaces stayed empty; source hashes and raw
  stream SHA-256s accompany each executed validation. Test stdout mentioning
  `exact-full` or `db-readonly-preflight` is mocked and is not a live invocation.
- `preservation.json` and `after.json` record final preservation separately from
  the authorized additive handoff changes. `SHA256SUMS.txt` covers this bundle.
- Final governance integrity PASS / exit 0, with existing legacy compatibility
  warnings. Preservation PASS: HEAD/raw index/logical entries/staged patch, all
  408 candidate files and manifest, and 1,053 of 1,055 preexisting canonical files
  unchanged. Only current.md and the GOV-ISO ExecPlan receive authorized additive
  handoffs; their preexisting document bytes are verified intact.

An initial validation-driver dispatch used the unsupported label
`governance-final` and exited 1 before launching a check. The supported
`governance` invocation above completed successfully; this was a dispatch error,
not a governance or full-verification failure.

No canonical Mypy, native-link suite, DB/Docker probe, credential access,
rematerialization, full runner, elevation or persistent security change occurred.
No stage, commit or push. Existing GOV-EP-002 typing repair is preserved.

## Candidate binding: not launch-ready

The generated `Verify-GOVISO-R02.ps1` is a self-contained repaired implementation,
not permission or a ready command to verify the current subject. Its SHA-256 is
`74432ea082dadcd0ce142c2e94373ed9144dc41ac929f53e608762ecd75114e9`.
It deliberately retains the predecessor binding to:

- Candidate `.tmp/goviso-host-admin/20261022T030546Z-ea7258527a19/exact-candidate/repo`.
- Manifest `fe41540d7a13278bf21086eb9956d609512a99b895dfd7320a60b394fe34ae20`.
- Tree `75497628f6ceb3a071495ed433a720f5b21d95fd`, 408 selected files.

The candidate bytes themselves remain intact. The binding no longer represents
the whole current subject following GOV-EP-002 and documentation changes; its
existing live-subject gate must stop before DB access. Do not remove that gate,
refresh pins in place, launch the old wrapper, or use a conventional checkout.
For a later separately authorized integration, rematerialize the complete current
subject through the canonical mechanism in the GOV-ISO-001 ExecPlan, create a new
successor binding/harness with this XML fix, and revalidate source pins and syntax.
Keep this bundle immutable once delivered. No rematerialization was done here.
