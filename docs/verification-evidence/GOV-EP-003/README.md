# GOV-EP-003 implementation handoff

31 original GOV-EP-002 implementation artifacts are retained byte-exactly in
retained/GOV-EP-002-2026-10-22-implementation.tar.gz. provenance.json pins every
original and the stored package. migration-journal.jsonl records publication,
prepared hashes and completed promotion of exactly six historical references.
The original SHA256SUMS.txt inside the archive remains the checksum authority.

Validate and extract from the canonical repository root:

```powershell
python -B scripts/check_ep002_evidence_package.py --manifest docs/verification-evidence/GOV-EP-003/provenance.json --extract <new-directory>
```

Bounded implementation checks PASS: 42 synthetic tests, Ruff lint/format,
scoped helper Mypy, extraction and governance integrity. Exact native outputs,
including early failures and their successful follow-ups, are retained in
qa-streams.tar.gz with qa-streams-inventory.json. The initial uv default-cache
bootstrap failed before tools ran; its console output was not captured here.
Subsequent invocations used an owned UV_CACHE_DIR. Initial pytest temporary
allocation failed (2 passed, 40 setup errors); fresh owned --basetemp resolved
this. Two initial Mypy diagnostics and one Ruff import diagnostic were fixed.
No dependency install, policy change or expanded verification occurred.

inclusion-map.json freezes the complete subject path selection. The disposable
seed and canonically prepared candidate are under .tmp/govep003-20261023/.
Candidate manifest/preflight, both whitespace modes, full QA inventory and
preservation are reported under validation-results/ AFTER the subject freeze.
Those results are outside the subject they evaluate; they identify its exact
manifest hash. Their binary archives and LF inventories account for every new
raw stream without recursive self-certification. Read their native exits before
claiming candidate admission; absence or failure blocks VERIFIED.

Independent review and explicit human acceptance remain pending. No task DONE,
GOVISO-R02 closure, canonical Mypy/full runner, DB/Docker/credential operation,
canonical staging, commit or push is claimed. SECURITY HOLD ACTIVE.
Shared docs/current.md and GOV-ISO artifacts are deliberately preserved under
the task's explicit boundary; this file and the task plan carry the handoff.
