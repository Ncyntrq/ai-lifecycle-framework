# Historical evidence reference

{
  "exact_selection": "For a partial exact subject, additionally provide --exact-manifest <exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. All original package members are still validated and extracted.",
  "kind": "historical-evidence-reference",
  "meaning": "Reference only; not native output, an applicable patch, an original checksum inventory or a new test result. Historical claims use extracted originals.",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/README.md",
  "original_sha256": "b40f13549519f81f1b7823c2e5cb58450cd96bd60567fc7bfbc57725fbfd8b88",
  "original_size": 2154,
  "package_path": "docs/verification-evidence/git-recording-retention/retained/bundle-02.tar.gz",
  "package_sha256": "4df3f7235a3cbaa251d37ea15402fcfc58dcc3a2deafb0371b14578ff6ad5ebf",
  "provenance_path": "docs/verification-evidence/git-recording-retention/provenance.json",
  "provenance_sha256": "e580840993cd6ef4f2e9204d2136bf59ee17a2d80fa9d41eeb76ddb89bb4f32d",
  "retrieve": "python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --extract <fresh-root>",
  "schema": "git-recording-reference-v1"
}
