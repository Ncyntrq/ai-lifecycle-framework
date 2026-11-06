# Historical evidence reference

{
  "exact_selection": "For a partial exact subject, additionally provide --exact-manifest <exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. All original package members are still validated and extracted.",
  "historical_recipe": "Do not run qa-command.txt in the current repository. It writes qa.json and requires the historical full repository/Git state. Extract for inspection only.",
  "kind": "historical-evidence-reference",
  "meaning": "Reference only; not native output, an applicable patch, an original checksum inventory or a new test result. Historical claims use extracted originals.",
  "member": "README.md",
  "original_logical_path": "docs/verification-evidence/GOV-CE-001/README.md",
  "original_sha256": "7d5dfa40c376735cc6aebb7f6e7dffa0447bf7d7685c53a935c07c7b12373b85",
  "original_size": 5212,
  "package_path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/retained/GOV-CE-001-originals.tar.gz",
  "package_sha256": "9ea60367bb9cc16fd75d9406cd025f3f245ff72a2df615372b99c2a493fecdb8",
  "provenance_path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/provenance.json",
  "provenance_sha256": "901d6a016766818fc2ae86faa39203d92a188d5b3b586a971c9b65c5cde8c4bc",
  "retrieve": "python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/gov-ce-supplement/provenance.json --gov-ce-supplement --extract <fresh-root>",
  "schema": "git-recording-reference-v1"
}
