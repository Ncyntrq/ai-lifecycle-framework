# M2-SUPPLEMENT R5 consolidated recovery decision

2026-11-06, Asia/Bangkok. **PROPOSED. M2 remains BLOCKED at R5.**
The human authorized planning, QA and handoff for the binding and closure defects.
Independent Review and separate Human Adoption are pending for this decision.

## Objective and authority

Restore exactly the existing archive-bound bytes of one finalized Review Record
and close the newly identified raw evidence dependencies without adding raw copies
to the candidate. Keep the adopted [R5 Lossless Decision](m2-supplement-r5-lossless-decision.md)
and its thirteen-entry gzip ledger intact. This decision adds a bounded recovery
effect and a separate four-entry archive projection. The prior Human Adoption
covered the original two support files and its gzip projection. It did not cover
either new effect.

The [M2 amendment](git-recording-m2-supplement-amendment.md),
[S0 resource and recovery decision](m2-supplement-s0-exception-resource-admission.md),
[task contract](../agent/task_execution_contract.md),
[Continuous Execution](../agent/continuous_execution.md) and
[PLANS](../../.agent/PLANS.md) govern execution. The prior S0 restoration is spent
1/1 and applies only to the earlier amendment record. This is repository evidence
governance. Core, plugins, database and public interfaces are outside scope.

## Baseline and findings

Source `main`, HEAD `d5f1df91570438b9b79e654d3ddabf8ff8c2637f`. The index is
empty of staged changes. The [audit results](../verification-evidence/git-recording-retention/m2-supplement/r5-consolidated-plan-20261106/audit-results.json)
pin 2,387 pre-existing Git-visible files, the full original handoff, raw and
logical index, configuration and cached diff. The only permitted changes in this
planning turn are this plan, the new audit packet and an additive handoff block.
The new full governance run returned **FAIL/1** with 52 valid bindings, the five
known warnings and one `REVIEW_BINDING` failure for the R5 record. The earlier
handoff's reported 53-binding PASS is historical. No derived state was refreshed.

### Exact record identities

Affected [Review Record](../reviews/governance-git-recording-retention/m2-supplement-r5-lossless-decision-2026-11-06-r01.md)
and [immutable archive](../review-snapshots/governance-git-recording-retention/m2-supplement-r5-lossless-decision-2026-11-06-r01.json).

| Object | Bytes | SHA-256 |
| --- | ---: | --- |
| Observed record | 11,997 | `c2b4bcc35a2189ae5217b6ab3f7fd4f151356124c9ed1c4b318d0d9a0039ad86` |
| Archive-bound record | 11,996 | `df43c8fc53c2da933193a588c988d0db10bfd54effbb125b53eeaccb90ca87ac` |
| Existing archive | 1,422,769 | `d6fc7192f76546a3587ac949fa7f05605ee472391b64b87779a5b63ed71f6de1` |

Removing the final `0x0A` in memory yields the exact bound record. Unchanged
`parse_review` and `validate_archive` verify its original verdict, all 28 subjects
and the archive metadata. The source of the extra byte was not established.
The separate 4,664-byte historical and 4,665-byte live G3 README identities both
remain valid for their own namespaces. The recovery cannot touch G3.

### Evidence and dependency sweep

The [read-only audit](../verification-evidence/git-recording-retention/m2-supplement/r5-consolidated-plan-20261106/audit.py)
inventories all 2,197 Git-visible evidence and review paths, records the
354 UTF-8 text indicators (CRLF, trailing space or missing final LF), and audits
incoming inline Markdown links and reference definitions to that inventory.
The separate EOF sweep found 16 files ending in a blank line, including the
affected review record, the historical G3 difference and five copied M2 handoff
blocks. The [planning QA receipt](../verification-evidence/git-recording-retention/m2-supplement/r5-consolidated-plan-20261106/final-qa.json)
records the exact paths and dispositions.
An indicator is a discovery signal. Selected eligibility still comes from the
unchanged policy gate. Historical outputs outside this package are inventoried
without importing their directories or assigning new selection authority.

Four required logical payloads outside both the 109-member scope and the two
adopted gzip ledgers are directly diagnosed with native Git exit 3. Each has an
exact copy already stored in one of two valid v2 snapshots.

| Required logical payload | CRLF | Existing snapshot route |
| --- | ---: | --- |
| M2 amendment packet `independent-review-source.txt` | 218 | M2 amendment snapshot subject with the same logical path |
| M2 amendment packet `baseline.json` | 9,066 | Same amendment snapshot |
| M2 amendment packet `delivery-manifest.json` | 47 | Same amendment snapshot |
| S0 exception packet `governance-receipt.json` | 11 | S0 exception review snapshot subject with the same logical path |

The amendment plan, record and packet documentation link to the first three.
The S0 receipt is consumed by the S0 historical planning recipe and pinned in
the packet inventory. Its linked packet requires a verified route even where
there is no direct Markdown link. Preserve its captured command and original
receipt bytes. Treat it as historical QA, without replaying its recipe.

The audit rechecked 629 retained originals and all 109 supplemental member
pins, the 41/68 split, the two G3 revisions, 121 metadata rows and the seven
historical reader source pins. The rows retain 101 exact internal matches,
one G3 historical difference and 19 historical outward declarations. Eleven of
the 68 canonical-live COMMIT-A members also give raw diagnostics when compared
directly to an empty file. The fixed inventory already marks all eleven
unselected, and the audit found only package metadata edges and no incoming
Markdown link to them. Keep the eleven canonical files and resolve the metadata
from the exact 109-package originals during rehearsal. Their absence from
physical selection remains conditional on rechecking incoming edges and their
package retrieval, as with every exclusion. The 37 original diagnostics and
four clean reference replacements retain their existing dispositions.

Active reader checks focused on canonical scripts, tests, CI and agent paths.
Governance discovers review records dynamically and validates their archives.
The whitespace gate checks physical selected bytes. The retention route verifies
the fixed packages and selected live members, and the exact materializer
consumes the selected filesystem manifest. Historical QA and integration
recipes stay pinned and are inspected in their original logical namespace.
Literal-path inspection, the Markdown scan and archive equality are planning
evidence. Final R5 admission must still close every active reader, metadata,
receipt and inclusion/exclusion edge against the actual proposed selection.
No exact candidate or full R5 PASS exists in this planning turn.

## Proposed finite changes

### A. One create-once recovery journal and one byte effect

Give a new, separate maximum-one-effect allowance for the exact R5 Review Record.
Before touching it, independently pin this decision, the accepted plan and
authority, current HEAD and index, the complete protected inventory, and the
record, archive and both expected byte identities. Refuse any path alias,
reparse point, non-ordinary file, unexpected hardlink or content drift.

Under a separately authorized, fresh
`docs/verification-evidence/git-recording-retention/m2-supplement/r5-binding-recovery-01/`
packet, create and fsync `preimage.raw.gz` and `intent.json`. The intent
includes both record identities, the archive pin, actual grant and plan pin,
and the verified compressed and decoded preimage. Open the exact Windows
record with exclusive sharing that denies competing writes and deletes. Re-read
the preimage under the same protection, prove both byte identities and unchanged
archive, and retain protection across the effect and read-back. Truncate exactly
one EOF byte through the protected handle, flush and read it back. Validate the
exact postimage and unchanged archive, then create and flush `done.json`.
Create-only check receipts may contain the native post-check results and gzip
streams under that same packet. No older recovery packet or archive is changed.

On interruption reconcile journal and live identity. A valid postimage consumes
the allowance even if the done receipt is missing. A valid preimage with
unreconciled effects stops for writer and journal diagnosis. Any third identity,
conflicting receipt or uncertain side effect stops. No automatic rollback,
overwrite, second truncation, or recapture is authorized.

### B. Four exact archive-backed logical targets

Adopt the exact [archive projection](../verification-evidence/git-recording-retention/m2-supplement/r5-consolidated-plan-20261106/archive-projection.json)
through the [delivery pins](../verification-evidence/git-recording-retention/m2-supplement/r5-consolidated-plan-20261106/delivery-manifest.json).
It names four paths, two source records and their two stored v2 archives.
The four raw payloads total 523,213 bytes. This reuses already required records
and archives and creates zero new payload files. The existing source paths,
records and archive bytes are preserved. Selection of the projection metadata
and both pinned record/archive pairs is mandatory wherever a covered edge is
included. Neither adding physical raw duplicates nor dropping the logical
targets is permitted.

Resolve each exact edge in its original namespace. Verify the independently
pinned projection, both full record/archive pairs through unchanged validation,
and each exact subject key, declared byte size and SHA-256. Require exact
decoded bytes, explicit per-entry bounds plus existing archive caps. JSON
consumers use the retrieved original bytes before decoding the document.
Record source edge, raw identity, stored archive pin and exact subject selector
in the inclusion and consumer maps. The candidate exposes the actual archive
path, with the logical raw path restored only in the external rehearsal
namespace. File discovery cannot manufacture a new projection or treat archive
fallback as implicit permission to omit an incoming dependency.

Reject unknown aliases, missing or extra mappings, unsafe paths, collisions with
the 109, both gzip ledgers or physical selected paths, wrong archives or wrong
record hashes, tampered or duplicate subjects, missing base64, wrong raw size,
wrong SHA-256 and oversize expansion. The 13-entry R5 gzip ledger and the
separate two-entry S0 stream ledger keep their own pins, counts and decoder
requirements. Report the four archive-backed targets separately. The main
738 originals / 52,877,160 bytes / nine packages / 56 references and 109/41/68
remain fixed. Keep support retrieval outside the 738-member aggregate.

### C. Exact historical handoff blocks

Five auxiliary `current-handoff-addition.txt` files outside the 109 end with
the blank separator used when prepending a block. Direct Git diagnosis returns
exit 3 for each. Each file is exactly one existing, uniquely delimited block
in canonical `docs/current.md`, and none has an incoming Markdown link.
Retain the standalone historical files and their delivery pins. For selection
that needs those historical metadata edges, use the five exact block markers
and byte pins in the projection packet, through the existing M2 handoff-overlay
mechanism. Verify the bytes and links in the original `docs/current.md`
namespace. If selected handoff composition cannot prove a required block by
exact marker and identity, stop. A declaration in a historic inventory does not
authorize selecting the raw copy, a prefix exemption, or replaying its recipe.
These five block proofs do not add support payloads or main references.

## Gate map and prevention

1. **Independent Review** inspects this exact plan, audit, four-entry map and
   pins. A review can be delivered externally with exact subject pins while the
   predecessor binding is broken. **Human Adoption** explicitly names the
   reviewed pins, one new effect, allowed recovery packet, projection, and the
   requested continuation and surviving external grant. Review recording is
   separate. If separately granted, record the new review only after the
   recovery and full governance PASS to avoid a circular prerequisite.
2. **Recovery admission and effect.** Recheck the exact failure set and every
   protected pin before any write. The only allowed pre-effect governance FAIL
   is the named record binding mismatch with the five known warnings. Perform
   the one-byte recovery and postflight. Require new full governance PASS/0
   with 53 bindings and the five known warnings before any new recording.
   If a new record is separately finalized, require its additional binding
   and governance PASS. Run unchanged applicable cached/worktree whitespace
   checks, plus exact record/archive and preservation checks. Keep the native
   exits, tool pins and compressed streams. An additional failure stops.
3. **R5 activation and closure.** With surviving explicit resource authority,
   readmit the existing `E:\m2s-20261105` root, original receipt, runtime and
   historical pins. The early stop suspends the prior grant. A later grant
   must name the same root and finite boundaries and respect the cap of 10 GiB
   and surviving deadline. Record the actual authority and stop on expiry,
   collisions or uncertain effects. Under the adopted R5 decision, create
   only its two named support files with durable intent and read-back. Verify
   all relevant source/target edges and the separate ledgers before S1.
4. **S1 and CP-T.** Only a later surviving S1–S3 grant and an explicit attempt
   start allow work to proceed. Extend the already scoped additive M2 retention
   helper, affected tests and selection recipe to validate the independently
   pinned projection. Require four archive round trips, negative cases,
   source/target closure, reproducible packages and existing CP-T tests before
   S2. Use the declared test scope and no DB or full runner. The new recovery,
   resource admission and planning use none of the S1–S3 budget.
5. **S2, S3 and CP-M.** Keep the exact 41 journaled promotions and E1–E7 order.
   E1 includes the projection and its anchors and proves exclusion and all
   retrieval routes. E3 proves the four identities and separate counts against
   the same frozen manifest, alongside the original route. Physical bytes
   still pass unchanged E2 and E4–E7. Stop at CP-M READY_FOR_REVIEW or the first
   mandatory blocker.

For future authorized review recording, complete the draft including its final
byte before draft QA. Freeze that exact raw identity before capture. Ensure
single-writer control through capture, read-back and final governance PASS.
On Windows a future recording wrapper may hold read-sharing without write or
delete sharing so the unchanged tools can read the record under protection.
Verify the draft hash before and after every step and again at handoff. No
editor save, formatter, newline fixer or handoff append may target a finalized
record. A post-capture byte change fails the recording and is investigated before
the user is asked to adopt it. Before the first capture, rehearse and reject
late-LF, identity drift and competing-writer cases.

Keep independently delivered review source inside new v2 record prose as
bounded base64 plus raw pin, when authorized, with the existing draft QA and
size limits. Capture native streams gzip-only and new metadata as canonical
UTF-8/LF with raw and stored pins. Audit incoming Markdown, metadata/receipt
references, archive subjects and active readers before freezing the review
subject. Review recording cannot create an implicit new raw dependency.
These are proposed operational controls within the existing schema and gates.

## Progress, decisions and durable handoff

- [x] Ran full startup governance and reproduced the exact sole binding failure.
- [x] Audited raw evidence, exact archive alternatives, member pins and dependency
  surfaces. Verified four reusable archive payloads and both existing gzip ledgers.
- [x] Prepared and verified the combined decision and planning delivery packet.
- [ ] Independent Review, then explicit Human Adoption and exact recovery grant.
- [ ] Recovery, R5 closure, then any separately eligible S1–S3 and CP-M work.

**Surprises & Discoveries.** The raw issue includes the two amendment packet
metadata files and one S0 receipt as well as the 218-CRLF review source.
The EOF sweep also found five historical standalone handoff copies with exact
blocks available in `docs/current.md`.
The finalized R5 record repeats the exact one-LF failure pattern of the earlier
record. Its archived verdict and 28 reviewed subjects are recoverable without
changing the archive. Writer attribution remains unresolved.

**Decision Log.** The proposed minimum is one guarded byte restoration and
four exact routes into existing validated snapshots. This preserves canonical raw
files and avoids new gzip payloads, checker changes, broad aliases and a
42nd canonical reference. The original adoption and old recovery allowance
remain separately accounted for.

**Verification.** The audit verifies both archive anchors and four round trips,
rejects corrupted archive payloads and three record variants, and retains native
direct whitespace diagnostics and stream identities. Governance remains FAIL/1.
Full runner, DB, S1, CP-T, S2, E1–E7 and CP-M were not run or reached.

**Outcomes & Retrospective.** Planning READY_FOR_REVIEW at the delivered pins.
Next operation is independent review of this proposal and packet. Budget
M2-SUPPLEMENT-NEW started 0, spent 0/2. No record edits, support activation,
external grant reactivation, staging/commit, M3, Gate 5, DB, remote or publication.
**SECURITY HOLD ACTIVE.**
