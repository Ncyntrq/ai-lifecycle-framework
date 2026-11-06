# Historical evidence reference

{
  "bundle_member_count": 17,
  "exact_selection": "For a partial exact subject, additionally provide --exact-manifest <exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. All original package members are still validated and extracted.",
  "historical_recipe": "The package preserves the entire captured evidence bundle, including failed attempts and empty files. Extract for inspection only. Historical QA, integration and handoff recipes describe their captured repository and must not be replayed.",
  "kind": "historical-evidence-reference",
  "meaning": "Reference only; not native output, an applicable patch, an original checksum inventory or a new test result. Historical claims use extracted originals.",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/README.md",
  "original_sha256": "25ee06dedf0de942aa53d791c5b8b6246913ae09e73bbd9bbe7c927f90cc83a5",
  "original_size": 4226,
  "package_path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-03.tar.gz",
  "package_sha256": "b87c1bb19d47a7effc7bec879ff1c9a67dd257a7811867a48e99d574170d1761",
  "provenance_path": "docs/verification-evidence/git-recording-retention/m2-supplement/provenance.json",
  "provenance_sha256": "abf77423fcc7d3f1507205c55837982eab1591fb14f5bb9946cb11ab4345e8b6",
  "retrieve": "python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --gov-ce-supplement --m2-supplement --extract <fresh-root>",
  "schema": "git-recording-reference-v1"
}
