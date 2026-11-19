# ADR 0005 — HD-03: P0 MVP Human Acceptance

- **Status:** Accepted and effective on 2026-11-19 (Asia/Bangkok).
- **Authority:** Direct Maintainer decision of 2026-11-19 in the P0 MVP regularization conversation.
- **Scope:** P0 MVP, WP-01 through WP-05, at `ebb14653b9e9e6c147eec04156572592cd5d8654`.

## Human acceptance

The Maintainer accepts the [record of independent review p0-mvp-closure-2026-11-19-r01](../reviews/p0-mvp/p0-mvp-closure-2026-11-19-r01-transcription.md) with verdict
**PASS WITH NON-BLOCKING NOTES** and formally accepts the **137 deliverable subjects**
across WP-01 through WP-05. The [v2 snapshot](../review-snapshots/p0-mvp/p0-mvp-closure-2026-11-19-r01-transcription.json) binds the complete subject
manifest and reviewed bytes to the review record. The five package
implementation manifests have 23, 40, 33, 52 and 11 entries respectively,
with 137 unique paths across them. The verdict and five non-blocking notes
are retained as issued. The accepted packages and P0 MVP are **DONE**.

The Maintainer authorized a [canonical transcription of r01](../reviews/p0-mvp/p0-mvp-closure-2026-11-19-r01-transcription.md)
with a separate record ID after Git admission found five ineligible whitespace
defects in the source Markdown. The transcription retains the source reviewer,
verdict, findings and exact reviewed subjects. Its preamble identifies the
original Markdown and snapshot by SHA-256. Both originals remain byte-identical
in the local workspace.

## Retrospective Git Recording

The Maintainer ratifies local Git Recording of `ebb14653b9e9e6c147eec04156572592cd5d8654` ex post.
The exact admitted scope is the 201 paths changed by that commit from its
parent. The 137 subjects are the paths in the review snapshot. The remaining
64 paths are admitted as supporting verification/governance evidence: 63
receipts under `docs/verification-evidence/WP-01` through `WP-05` and
[ADR 0004](0004-hd02-continuous-swarm-execution.md). The deliverable scope is 137.

The [pre-regularization audit](../plans/p0-mvp-closure-audit-handoff.md)
records the missing canonical evidence and authority at the original recording.
HD-03 takes effect after that event and supplies the acceptance and ratification.

The Maintainer authorizes exactly one local governance-regularization commit
containing this decision, the review and snapshot, the audit and the linked
closure entries. The grant excludes implementation edits, database operations,
reset, revert and history rewrite. **SECURITY HOLD ACTIVE.** Push, publication
and remote operations are outside the grant.

## Qualification and handoff

The accepted P0 qualification rests on the terminal review and the executed
package verification receipts. The accepted evidence contains no PASS receipt
for the standalone DB-enabled `M5-001` full `verify.ps1` invocation. Any future
standalone run requires separately scoped target and operation authority.

The [canonical 4.2B taskboard](../plans/checkpoint-4.2b-tasks.md#hd-03--p0-mvp-human-acceptance--2026-11-19)
and [Work Package registry](../work-packages/README.md#registry) record closure.
Cloud and Linux/ext4 deferrals remain governed by
[HD-01](0003-p0-local-artifactstore-rebaseline.md).
