# S0 review binding recovery: policy stop

2026-11-05 (Asia/Bangkok). **BLOCKED before any recovery effect.**
The current human instruction grants recovery only if repository governance
permits it, requires immediate stop otherwise, and excludes S1-S3/E1-E7.

The [storage convention](../../../../reviews/README.md#binding-schema-v2-and-durable-archives)
states: "Do not restore subjects or rewrite records." The
[review contract](../../../../agent/review_contract.md#deterministic-review-binding)
also prohibits rewriting finalized evidence. The existing generic recovery route
reconstructs missing archives; it does not authorize writing this existing review
record. This request expressly preserves the existing archive. No record rewrite
exception was inferred from its conditional wording.

Read-only byte and archive validation succeeded:

- Record: `docs/reviews/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.md`.
- Live before/after: 15,468 bytes; SHA-256 `b1c88665909e7a2073c8d67a49f1d24d733c655c0a8aa2e4c438021279b547f7`.
- Archive-pinned record: 15,467 bytes; SHA-256 `d1ccb3228efb7f849836f4e4be0e6e0493408d4450ff95da67aa272bba5efb03`.
- Archive: `docs/review-snapshots/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.json`, 818,677 bytes; SHA-256 `62fef115af380994c9dfe7077dca1d73bea584bd0e416fdffb065bb00604adca`.
- Removing exactly the final `0x0A` in memory reproduces the record pin. The
  unchanged official `parse_review` and `validate_archive` accept that pinned
  candidate and all ten archived subjects. This is not a full governance PASS.
- The preceding stop delivery manifest and its additive handoff files still
  matched. All 2,276 earlier baseline files matched after reversing only the
  documented previous handoff additions. No unexpected file drift was found.
- No exclusive write handle was opened. Stable hash observations do not prove
  absence of an external writer. Writer admission remains required if a later
  explicit exception permits recovery.

No record, archive, historical manifest or other review was changed. Full
governance and whitespace commands were NOT RUN after this policy stop; the
previous completed governance FAIL/1 remains valid evidence. There is no
post-recovery subject, so PASS/0 cannot be claimed. No checker workaround,
archive recapture, normalization or bulk repair was attempted.

The independently requested [external resource grant proposal](EXTERNAL-RESOURCE-GRANT.md)
is prepared for human decision only; it grants nothing and creates no external
root. Resources and S0 consumer closure remain prerequisites before S1.

`M2-SUPPLEMENT-NEW`: cap two, started zero, spent **0/2**. This read-only
admissibility check and stop documentation are outside its S1 attempt definition;
no old budget is transferred or reset. No S1-S3, E1-E7, staging/commit, M3,
Gate 5, DB, remote or publication. **SECURITY HOLD ACTIVE.**

Next decision: explicitly resolve the cited record-immutability restriction for
this one pinned restoration, or use another separately reviewed governance
disposition. Do not recapture the archive or trim the record under the current
conditional grant. If an exception is granted, repeat drift/writer admission,
retain exact before bytes, perform only the one-byte EOF restoration, then
execute full governance to its final verdict and applicable preservation and
whitespace checks. Stop at S0 pending external resource grant.
