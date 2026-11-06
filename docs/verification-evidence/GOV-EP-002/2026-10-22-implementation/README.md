# Historical evidence successor reference

Storage migration only. No historical test was rerun or newly passed.
GOV-EP-002 acceptance and earlier FAIL/PASS results remain unchanged.

```json
{
  "kind": "historical-evidence-reference",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/GOV-EP-002/2026-10-22-implementation/README.md",
  "original_sha256": "b36b006a1ba65e758ef738bb3932886cabdfc691c0bd097ce2d7e67d3cb15d18",
  "original_size": 1298,
  "package_path": "docs/verification-evidence/GOV-EP-003/retained/GOV-EP-002-2026-10-22-implementation.tar.gz",
  "package_sha256": "c1874412e00fa87e052ab2f7c4851a4dacf56068719177596615e84cf4263f77",
  "provenance_manifest_path": "docs/verification-evidence/GOV-EP-003/provenance.json",
  "provenance_manifest_sha256": "b9f40b43f9dbfc90a4957ff39d05724ca091da5c6ac82ace8fb7ae101a6485e8",
  "schema": "evidence-reference-v1",
  "task_id": "GOV-EP-003"
}
```

From the repository root, retrieve into a NEW directory:

```powershell
python -B scripts/check_ep002_evidence_package.py --manifest docs/verification-evidence/GOV-EP-003/provenance.json --extract <new-scratch-directory>
```

The retained README and SHA256SUMS.txt contain the original references.
Original result.json, preservation.json and final-qa.json refer to retained
original streams, never to these notices. Integrity PASS is storage only.
