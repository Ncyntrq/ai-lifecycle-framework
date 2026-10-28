# GOV-EP-004 / WP-GOV-02 retention and successor evidence

M2 implementation complete; bounded M3 qualification PASS. Final selected-tree
proof and readiness are reported in
[review-readiness.json](verification/review-readiness.json). Independent
implementation review and human acceptance are pending. SECURITY HOLD ACTIVE.

This is a storage migration. It reruns no historical product checks, changes no
old verdicts and grants no Git recording or publication authority.

- [Original source admission](source-admission.json): fresh M1 PASS, exact 306
  staged paths, 298 original identities, 144/154 partition, 346 relationships and
  adopted raw/protected-state accounting. Earlier BLOCKED attempts stay historical.
- [Implementation authority](implementation-authority.json): exact current human
  M2-M3 grant. The transport-corrupted initial receipt is retained under
  `development-failures/`; only the corrected receipt is bound by the validator.
- [Retained archive](retained/WP-PUB-01-originals.tar.gz): exactly 298 original
  byte strings, including all 154 clean live originals. Member names are full
  original repository-relative paths. Nested binary/compressed originals are
  stored as their exact original bytes, without regeneration.
- [Provenance](provenance.json): original identities and all checksum relationships
  retain their original namespace, distinct from archive and successor identities.
  Successors carry the finalized provenance digest; provenance has no self-hash.
- [Build proof](build-verification.json): two independent frozen-blob reads/builds
  produce identical canonical USTAR/gzip bytes under CPython 3.12.10 / zlib 1.3.1.
- [Pre-replacement extraction](verification/retention-roundtrip.json): 298/298
  original paths/bytes reconstructed before any replacement. No retained helper
  or historical script was executed.
- [Replacement plan](replacement-plan.json), [journal](replacement-journal.jsonl)
  and [completion](replacement-completion.json): exactly 144 replacements, intent
  and completion per path, six batches of 24, protected-file and index checks.
  All 154 clean originals and eight non-evidence paths remain unchanged.

Independent M1 pins are literal constants in
[`check_wp_pub_evidence_package.py`](../../../scripts/check_wp_pub_evidence_package.py).
The validator obtains no expected originals, candidate identity or checksum graph
from the untrusted provenance. It rejects coordinated manifest/payload changes.

From the repository root, using the trusted existing Python 3.12 environment:

```powershell
python -B scripts/check_wp_pub_evidence_package.py --manifest docs/verification-evidence/GOV-EP-004/provenance.json
python -B scripts/check_wp_pub_evidence_package.py --manifest docs/verification-evidence/GOV-EP-004/provenance.json --extract <new-absolute-scratch-directory>
```

Default validation is read-only and offline. Extraction requires Windows native
no-follow handles, a new absolute destination outside the repository and an
existing unlinked parent. Existing destinations, hardlinks, symlinks, junctions,
device paths and unsafe names are rejected. Each output is created exclusively;
partial output is retained on failure. Unsupported native safety fails closed.
Do not execute extracted historical programs or treat successors as old schemas.

`--retention-only` proves retention before replacements; it does not qualify final
successors and cannot be combined with `--extract`. The final mode additionally
checks all 144 expected successor byte strings and the 154 unchanged live originals.

The initial native race regression failed because a metadata-only directory
handle did not block rename. Directory-read handles fixed it; actual junction,
no-overwrite, directory-swap and injected-output regressions pass. The latest
pre-replacement suite has 71 PASS and one disclosed real-symlink privilege skip
(Windows error 1314); real junction coverage and simulated unsupported capability
coverage are mandatory and passed. Original failing output remains retained.

The frozen canonical cached subject still has its historical 118,980 ineligible
findings. Its raw/logical index, paths and staged binary patch are unchanged.
That known untransitioned FAIL is not a successor or prospective-candidate PASS.
M3 identifies its independent selected-tree proof and fresh working-tree gate
separately. No canonical staging, commit, push, Docker or DB operation is permitted.

## Bounded M3 results and review handoff

[Qualification summary](verification/m3-r01/summary.json) and compressed complete
native command/output records retain PASS for Ruff lint/format, strict mypy,
default validator, final extraction/roundtrip, fresh canonical governance checker
and working-tree whitespace gate. The source-bound 71-pass/one-skip unit run is
reused from this same attempt. Governance has zero errors and five existing
compatibility warnings; worktree raw and policy exits are both 0, no findings.
All 1,607 prior paths outside the 144 replacements and two authorized progress
documents retain their exact M1 hashes. The canonical index remains byte-identical.

The [selected-tree proof](verification/selected-tree-proof.json.gz) uses a new
external, index-free object store. It checks both the full projected selection
and GOV-EP-004-only delta, with no commits or canonical Git writes. The unchanged
whitespace integrity and diagnostic-parser routines inspect the exact tree view;
this proof is distinct from executing the cached gate CLI. Full per-path modes,
OIDs, sizes/hashes and protected 162-entry remainder are retained in that report.

The new proof archive and readiness JSON are explicitly excluded from their own
projected input snapshot and receive exact-byte clean/raw QA. Fresh M4 manifest,
index-transition and local Git recording authority remain required. The final
readiness marker is created only after the proof and final preservation pass.
Next: independent implementation review; review recording and human acceptance
remain separate. No implementation self-approval is claimed.
