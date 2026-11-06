# Historical evidence reference

{
  "bundle_member_count": 10,
  "exact_selection": "For a partial exact subject, additionally provide --exact-manifest <exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. All original package members are still validated and extracted.",
  "g3_identity": {
    "historical_manifest_and_review_archive": {
      "sha256": "9fbf82db20411b23ef2ad8637c9dce376d68c39eb371cbc24feb960eb09a061a",
      "size": 4664
    },
    "packaged_live_original": {
      "sha256": "a10ac9af6352b210b6c054a3e4c2a4e834bde79f28058eb444664e99cd2fc427",
      "size": 4665
    },
    "relationship": "The live original has one additional final LF."
  },
  "historical_recipe": "The package preserves the entire captured evidence bundle, including failed attempts and empty files. Extract for inspection only. Historical QA, integration and handoff recipes describe their captured repository and must not be replayed.",
  "kind": "historical-evidence-reference",
  "meaning": "Reference only; not native output, an applicable patch, an original checksum inventory or a new test result. Historical claims use extracted originals.",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md",
  "original_sha256": "a10ac9af6352b210b6c054a3e4c2a4e834bde79f28058eb444664e99cd2fc427",
  "original_size": 4665,
  "package_path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-02.tar.gz",
  "package_sha256": "70ae07317d9d370636b4bf09d28188fcda800caad8a517d71d0e925997f0f2f3",
  "provenance_path": "docs/verification-evidence/git-recording-retention/m2-supplement/provenance.json",
  "provenance_sha256": "abf77423fcc7d3f1507205c55837982eab1591fb14f5bb9946cb11ab4345e8b6",
  "retrieve": "python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --gov-ce-supplement --m2-supplement --extract <fresh-root>",
  "schema": "git-recording-reference-v1"
}
