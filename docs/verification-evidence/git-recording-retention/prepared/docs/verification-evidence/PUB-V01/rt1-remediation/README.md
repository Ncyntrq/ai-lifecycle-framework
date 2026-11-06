# Historical evidence reference

{
  "exact_selection": "For a partial exact subject, additionally provide --exact-manifest <exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. All original package members are still validated and extracted.",
  "kind": "historical-evidence-reference",
  "meaning": "Reference only; not native output, an applicable patch, an original checksum inventory or a new test result. Historical claims use extracted originals.",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/PUB-V01/rt1-remediation/README.md",
  "original_sha256": "301634e68e0d5f3bca7ace8d12c877917476c707beebe0e9cf77a6a8c8ffcb51",
  "original_size": 2602,
  "package_path": "docs/verification-evidence/git-recording-retention/retained/bundle-03.tar.gz",
  "package_sha256": "5e3f9ad6d95785b47477ba7d4e906e0323974f46aa92367dc89144471b09b657",
  "provenance_path": "docs/verification-evidence/git-recording-retention/provenance.json",
  "provenance_sha256": "e580840993cd6ef4f2e9204d2136bf59ee17a2d80fa9d41eeb76ddb89bb4f32d",
  "retrieve": "python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --extract <fresh-root>",
  "schema": "git-recording-reference-v1"
}
