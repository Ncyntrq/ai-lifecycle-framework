# Draft QA candidate retention — 2026-11-10

This package preserves the four O1, O2, B05 plan, and B05 implementation
candidate roots. The sibling journals and orchestrators remain at their
original paths. The package also carries their exact bytes for independent
recovery. The [recording convention](../../reviews/README.md#binding-schema-v2-and-durable-archives)
continues to govern the finalized review records and snapshots.

- [Manifest](manifest.json) lists each candidate's exact relative file and
  directory sets, file byte lengths and SHA-256 digests, original NTFS
  identities and link counts, and the historical Draft QA overlay.
- [Payloads](payloads.zip) stores each distinct byte stream under
  `sha256/<digest>`. Source locators in the manifest document where the 49
  historical versions were recovered. Their bytes are also in the package.
- [Round-trip proof](roundtrip.json) records independent restoration of 20,352
  files and exact reproduction of all four historical Draft QA JSON reports.
  Each raw Git index matches the historical SHA-256 in the manifest. Draft
  QA reproduced the same fingerprints with independent NTFS files.
- [Cleanup postflight](cleanup-postflight.json) records the four removed roots
  and the original SHA-256 and single-link count of each canonical M2 file.

## Restore into a fresh directory

Verify the files listed in [SHA256SUMS.txt](SHA256SUMS.txt). For each candidate,
create the recorded directories. For each relative file path, stream the
corresponding `sha256/<digest>` member to a new file and check its size and
SHA-256 against the manifest. Restore the recorded attachments as siblings of
the candidate directory. Use independent files throughout.

To reproduce the historical Draft QA run, apply that candidate's
`historical_overlay` from the same payload store after verifying its
current-tree round-trip. From the restored candidate root, run the command
recorded in its `journal/01-draft-qa.receipt.json`. Compare the parsed report
against its retained `journal/01-draft-qa.stdout.bin`, including every input
fingerprint, the HEAD, and both Git index fingerprints.

**SECURITY HOLD ACTIVE.**
