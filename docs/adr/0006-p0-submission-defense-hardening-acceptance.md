# ADR 0006 — P0 MVP Submission/Defense Hardening Human Acceptance

## Maintainer decision

On 2026-11-20 (Asia/Bangkok), the Maintainer issued Human Acceptance for
`p0-submission-defense-hardening`, accepted the verdict **PASS WITH NON-BLOCKING
NOTES** in [Independent Review r02](../reviews/p0-mvp/p0-defense-hardening-2026-11-20-r02.md),
and accepted all 12 deliverable subjects on base
`91c0f93bb45c42a6fb883d90a431a34def34ead0`. The [v2 review snapshot](../review-snapshots/p0-mvp/p0-defense-hardening-2026-11-20-r02.json)
holds the exact subject bytes. The review's five non-blocking notes stand as issued.

The decision covers optional GCS/`cryptography` test handling (M-01), portable
demo commands (M-02), HTTP 422 deprecation cleanup (S-03), Authentication/RBAC
defense documentation (S-04), lossless Draft-QA retention, cleanup of the four
historical candidate roots after the round-trip proof, the semantic correction
to `test_fixed_m2_scope_and_support_routes`, and the reviewed readiness handoff.
**SUBMISSION/DEFENSE HARDENING = ACCEPTED.** **P0 MVP = DONE** under [HD-03](0005-hd03-p0-mvp-human-acceptance.md).

## Local Git Recording and code freeze

The same instruction authorizes a local Git recording of the 12 exact r02
subjects, the r02 review and snapshot, this decision, the WP-05 terminal
handoff, and the derived current-stage pointer. The index must admit those
exact paths and blobs after scoped whitespace and governance checks. The final
postflight checks the resulting commit, empty staged diff, and SHA-256 of all
12 pre-existing historical modifications against their preflight values.

The [retention checksum receipt](../verification-evidence/draft-qa-candidate-retention-20261110/SHA256SUMS.txt)
binds `manifest.json` and `payloads.zip` as external local evidence. The four
reviewed retention receipts are part of the commit scope. The two external
payload files and the pre-existing historical changes remain in the local
worktree outside that scope. The [reviewed readiness handoff](../current.md#draft-qa-candidate-retention-migration--2026-11-20)
is recorded at its exact r02 bytes.

**CODE FREEZE = ACTIVE** for P0 MVP upon successful local recording of this
decision and a passing final postflight. The freeze baseline is the commit
that introduces this decision with the accepted candidate. Further P0 changes
require a separate Maintainer decision. This grant covers local Git recording
and closure documentation. **SECURITY HOLD ACTIVE.**
