# GOV-ISO-001 r01 bounded remediation evidence

Authority: direct instruction “Sửa theo review” with the explicit condition not
to run full verification while separate authorization is required. Scope and gates
are in the [canonical ExecPlan](../../../../plans/exact-candidate-isolation.md).
The [r01 review](../../../../reviews/governance-GOV-ISO-001/gov-iso-001-2026-10-19-r01.md)
remains immutable **FAIL**. This is implementer evidence, not independent re-review,
human acceptance or closure. SECURITY HOLD ACTIVE.

## GOVISO-R01 repair and evidence

Each exact-mode native invocation receives a newly created external bytecode
namespace and `PYTHONDONTWRITEBYTECODE=1` before Python startup. This includes
preflight itself, whose checker import could otherwise read obsolete bytecode.
Children inherit isolation; the previous environment is restored on all exit
paths. The namespace must remain empty and is retained with the command evidence.
Native success cannot hide a cache-policy failure. Preflight checks the effective
interpreter state against inherited settings and rejects absent, populated,
internal or linked prefixes, and enabled writes. `-B` alone is insufficient.

Regression fixtures create real timestamp pyc with source size/mtime unchanged
but different code. The control invocation executes `obsolete`; the isolated
runner executes `selected`. Both adjacent and ambient cache locations are covered,
as is a poisoned preflight checker-import cache. Actual preflight/postflight pass
under isolation; existing cache bytes are preserved. Standard runner operations
are intercepted by the fixture: no full suite, canonical mypy or DB/Alembic runs.

| Check | Result |
| --- | --- |
| Candidate test module | PASS/0: 31 passed, no skips |
| Added cache-write runner negative, first run | FAIL/1: 3 passed, 1 failed; fixture searched shared parent and found four logs instead of its own |
| Initial added-test static checks | FAIL/1: Ruff E501 and formatting on the new parameter line |
| Final runner rerun after fixture repair | PASS/0: 4 passed, 28 deselected; verifies preflight blocking, postflight failure, success and unexpected cache writes |
| Final scoped Ruff lint/format | PASS/0; 22 files already formatted |
| Governance | PASS/0; r01 matches its immutable archive; five existing compatibility warnings |
| Preservation QA | Results and hashes retained below |

The 31-test run precedes only the added negative case and its fixture/format
repair; production helper/runner bytes stayed unchanged. The final affected rerun
binds the final test bytes. Neither result is relabeled as full verification of a
final publication candidate. All failed logs remain available.

## GOVISO-R02 and next gate

Full exact-candidate verification, renewed canonical mypy and exact dedicated DB
grants are absent: **BLOCKED / NOT RUN**. The five historical native symlink/junction
skips remain unclosed. This repair does not satisfy ISO-AC6 or authorize VERIFIED,
DONE, PUB-V01 advancement, stage/commit or publication. Next is independent
re-review of R01; R02 still requires its separate grants and missing evidence.

## Retained provenance

[checks.json](checks.json) contains command/exit records, raw-log hashes and
before/after input manifests. Gzip artifacts retain original bytes, including
failed runs; [SHA256SUMS.txt](SHA256SUMS.txt) binds stored artifacts. The initial
source inventory was captured before any remediation edit. The focused harness
uses only task-owned disposable fixtures and workspace-local runtime caches.

[preservation.json](preservation.json) compares every original non-ignored file
and HEAD/raw index/staged patch against that baseline. Only the helper, runner,
affected unit test, usage guidance, ExecPlan and current handoff change. Review
records/archives, original implementation evidence and unrelated user work remain
byte-identical. [qa.json](qa.json) records document-link/text/diff checks.
