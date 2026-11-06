# S0 exception/resource decision: planning handoff

2026-11-05, Asia/Bangkok. Planning READY_FOR_REVIEW subject to executed QA in this
packet; operational S0 remains BLOCKED. No exception or resource is adopted.

[Canonical Exception Decision](../../../../plans/m2-supplement-s0-exception-resource-admission.md)
and [Resource Decision Draft](RESOURCE-DECISION.md) form the proposed subject.
Read [baseline](baseline.json), [planning QA](planning-qa.py),
[executed QA](qa-results.json), [source pins](source-pins.json) and
[delivery inventory](delivery-manifest.json) before review.

The original policy bars record rewrites. The draft proposes a separately
reviewed, human-adopted one-time deviation for exactly the 15,468-byte preimage
to the archive-pinned 15,467-byte record; preserve preimage/raw hashes, deny
competing writers, journal one effect and verify by unchanged validators. No
archive/manifest/other record modification, normalization or verdict rebind.

Independent review must assess the two-phase recording ordering explicitly:
human adoption based on pinned independent review evidence precedes recovery;
any provisional new recording stays incomplete until global governance PASS.
Do not use global PASS as a circular prerequisite for authorizing its exact
repair. This sequencing is proposed, not an existing exception or checker bypass.

Resource draft requests E:\m2s-20261105 only, exact bounded children, 10 GiB /
72 elapsed hours, early stop at CP-M or mandatory gate. It includes existing
runtime and four finite historical-file reads, rejects host/scope fallbacks,
prohibits commits and persistent configuration, and keeps failed evidence.
No root has been created; absence must be rechecked at actual admission.

Planning writes are this new plan/packet and one additive current handoff only.
All prior records/archives/manifests/checkers/policies and pre-existing work are
protected. No S1-S3, E1-E7, full runner, DB or independent review executed here.
M2-SUPPLEMENT-NEW remains started 0, spent 0/2; separate proposed single recovery
effect does not draw from that budget. Old budgets unchanged.

Full startup governance is captured to native completion in governance receipt
and raw streams. The known predecessor failure remains an operational blocker;
no planning QA PASS relabels it. Final qa-results.json states actual findings.
Next operation: independent review of pinned plan/resource/QA, then explicit
human adoption and separate execution/recording/resource/continuation decisions.
Do not repair the record or create resources on a generic resume prompt.
No staging/commit, M3, Gate 5, DB, remote or publication. SECURITY HOLD ACTIVE.

Executed results: planning QA PASS/0, all 738 originals / 52,877,160 bytes,
both G3 identities, 2,296 protected files, 17 links at that run and preserved
HEAD/raw-logical index/config. Full governance native FAIL/1 after 174.734s:
exactly the known record/archive mismatch, 50 successful bindings and five
historical warnings. New handoff links receive final document QA separately.
Scoped native git diff --check for docs/current.md PASS/0; standalone new
Markdown passes direct UTF-8/LF/trailing-whitespace inspection. This is neither
full whitespace policy admission nor E1-E7 execution. One initial planning-QA
separator assertion failure is retained in qa-attempt-01.json; its explicit
handoff-copy separator handling was corrected, with no protected/policy edit.
Native streams remain raw and have lossless gzip companions plus exact pins
in stream-ledger.json; future selection must prove their declared mapping.
Planning READY_FOR_REVIEW; independent review/human adoption still pending.
