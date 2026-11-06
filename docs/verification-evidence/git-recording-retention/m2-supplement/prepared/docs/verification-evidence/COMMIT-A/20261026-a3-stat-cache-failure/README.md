# Historical evidence reference

{
  "bundle_member_count": 38,
  "exact_selection": "For a partial exact subject, additionally provide --exact-manifest <exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. All original package members are still validated and extracted.",
  "historical_recipe": "The package preserves the entire captured evidence bundle, including failed attempts and empty files. Extract for inspection only. Historical QA, integration and handoff recipes describe their captured repository and must not be replayed.",
  "kind": "historical-evidence-reference",
  "meaning": "Reference only; not native output, an applicable patch, an original checksum inventory or a new test result. Historical claims use extracted originals.",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md",
  "original_sha256": "436d25d812655475039c0fe1bd7f7e659843cb3a814d4d508f3dec0fd753b5bd",
  "original_size": 2461,
  "package_path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-01.tar.gz",
  "package_sha256": "e6d398485c7466480328b4c95cbfc038fd7ac3de593b194a8835e2e7ba22d1de",
  "provenance_path": "docs/verification-evidence/git-recording-retention/m2-supplement/provenance.json",
  "provenance_sha256": "abf77423fcc7d3f1507205c55837982eab1591fb14f5bb9946cb11ab4345e8b6",
  "retrieve": "python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --gov-ce-supplement --m2-supplement --extract <fresh-root>",
  "schema": "git-recording-reference-v1"
}
