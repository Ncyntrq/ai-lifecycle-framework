# M2-SUPPLEMENT attempt 1 at CP-M READY_FOR_REVIEW

2026-11-06, Asia/Bangkok. Attempt 1 of 2 completed. Attempt 2 unstarted.
The original external grant window ended at CP-M under its mandatory stop.
Independent CP-M review and human acceptance are pending. SECURITY HOLD ACTIVE.

## Subject and evidence

- [Start intent and current grant](start-intent.json) and [start done](start-done.json).
  Fresh governance preflight PASS/0 with 53 bindings and five historical warnings.
- [S1 preparation](S1-preparation.json). Two byte-identical builds, five
  packages and 41 LF descriptors. Rehearsal restored 738 main originals and
  24 auxiliary objects separately.
- [CP-T](CP-T.json). Scoped Ruff lint, Ruff format and strict mypy PASS/0.
  Offline pytest PASS/0, 80 passed and one native symlink test skipped for
  Windows privilege. The simulated Windows reparse guard passed.
- [S2](S2.json). Created five packages, provenance and 41 prepared
  descriptors in the repository. Installed exactly 41 canonical references
  atomically with 41 journaled intent/done pairs. The 68 live originals
  and the old fifteen references were preserved.
- [S3 selection](S3-selection.json), [E1 receipt](E1.json),
  [exact gates](exact-gates.json) and [CP-M checkpoint](CP-M.json).
  The 1,312-file candidate is at `E:\m2s-20261105\attempt-01\exact\repo`.
  Manifest SHA-256 `14c43186cf51ad18b8429df307cc69f5a70932166a112edd9be9bf0baa2b35e8`,
  902,167 bytes. Selected tree `5c74ae90a8f5c1e71b7dfd7a535434c30d66c90e`.
  Native stdout/stderr, command receipts and postflight reports are retained
  in `E:\m2s-20261105\attempt-01\checks`.

## Executed gates

| Gate | Result and evidence |
| --- | --- |
| E1 | PASS/0. Independent seed and materialized manifest matched all 1,312 selected paths. |
| E2 | PASS/0. Exact preflight on the E1 manifest with isolated fresh bytecode policy. |
| E3 | PASS/0. Restored 738 main originals, 52,877,160 bytes, nine packages and 56 references. Verified 13 R5 gzip, two S0 gzip, four archive and five handoff projections separately. |
| E4 | PASS/0. 53 valid governance bindings and the same five historical warnings. |
| E5 | PASS/0. Raw Git exit 2, 406 eligible findings, zero ineligible and zero errors. The raw invocation used the approved process-local longpaths option once. |
| E6 | PASS/0. Raw Git exit 0, zero findings and zero errors. The raw invocation used the approved process-local longpaths option once. |
| E7 | PASS/0. Independent postflight matched the same manifest and source preservation passed. |

The existing GOV-EP-004 historical CLI limitation retains its earlier result
and scope. Database, full verification runner, Gate 5 and M3 were excluded
from this attempt. Canonical HEAD, raw and logical index and Git configuration
matched the start baseline. Canonical staging, commit, push and publication
did not occur.
