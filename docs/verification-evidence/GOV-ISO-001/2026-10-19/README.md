# Historical evidence successor reference

Storage migration only. No historical check was rerun or newly passed.
The original QA assertion and failed verification verdicts remain unchanged.

```json
{
  "kind": "historical-evidence-reference",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/GOV-ISO-001/2026-10-19/README.md",
  "original_sha256": "d89537ec408eb2bcc172870e32d4ca93016fb8213bac1c1817957ae5403f580e",
  "original_size": 9707,
  "package_path": "docs/verification-evidence/GOV-EP-001/retained/GOV-ISO-001-2026-10-19.tar.gz",
  "package_sha256": "9a17667a16868f2dae8b3d8d5a1e0f140f15e6b665f702859c61a1c1c7f4bd5d",
  "provenance_manifest_path": "docs/verification-evidence/GOV-EP-001/provenance.json",
  "provenance_manifest_sha256": "502e8431bfe6f2c380fe16eca60ab87a697fa8533989cf9265bbb09cd888a2a5",
  "schema": "evidence-reference-v1",
  "task_id": "GOV-EP-001"
}
```

[Provenance](../../GOV-EP-001/provenance.json) · [Retained package](../../GOV-EP-001/retained/GOV-ISO-001-2026-10-19.tar.gz) · [Erratum](../../GOV-EP-001/erratum-2026-10-22.md)

From the repository root, validate and retrieve into a NEW scratch directory:

```powershell
python -B scripts/check_evidence_package.py --manifest docs/verification-evidence/GOV-EP-001/provenance.json --extract <new-scratch-directory>
```

The archive members `README.md` and `SHA256SUMS.txt` are the unchanged original
README and checksum inventory; the manifest identifies their original hashes.
