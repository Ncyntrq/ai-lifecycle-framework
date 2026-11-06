# Historical evidence reference

{
  "bundle_member_count": 13,
  "exact_selection": "For a partial exact subject, additionally provide --exact-manifest <exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. All original package members are still validated and extracted.",
  "historical_recipe": "The package preserves the entire captured evidence bundle, including failed attempts and empty files. Extract for inspection only. Historical QA, integration and handoff recipes describe their captured repository and must not be replayed.",
  "kind": "historical-evidence-reference",
  "meaning": "Reference only; not native output, an applicable patch, an original checksum inventory or a new test result. Historical claims use extracted originals.",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md",
  "original_sha256": "a61b62436e00723186d31e57626edc3c9a7065f3c2285d71456ae1b3d2143e55",
  "original_size": 4721,
  "package_path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-04.tar.gz",
  "package_sha256": "b3d8ef89ff70b8dc7c490bb86499c57d71fc3b0dacba2cf401ced68121dae5f2",
  "provenance_path": "docs/verification-evidence/git-recording-retention/m2-supplement/provenance.json",
  "provenance_sha256": "abf77423fcc7d3f1507205c55837982eab1591fb14f5bb9946cb11ab4345e8b6",
  "retrieve": "python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --gov-ce-supplement --m2-supplement --extract <fresh-root>",
  "schema": "git-recording-reference-v1"
}
