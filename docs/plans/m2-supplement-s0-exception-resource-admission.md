# M2-SUPPLEMENT S0: proposed exception and resource admission

2026-11-05, Asia/Bangkok. **DRAFT: planning READY_FOR_REVIEW after QA;
exception adoption, recovery execution and resources NOT GRANTED.**
The current human instruction authorizes PLAN/SPECIFY, planning QA and handoff
only. SECURITY HOLD ACTIVE. This decision does not adopt itself.

## Objective, sources and baseline

Enable one exact record restoration without weakening general evidence
immutability, then admit the bounded resources needed for the accepted
[M2 supplement](git-recording-m2-supplement-amendment.md).
Read [latest recovery handoff](../verification-evidence/git-recording-retention/m2-supplement/s0-binding-recovery-policy-stop-20261105/HANDOFF.md),
[resource proposal](../verification-evidence/git-recording-retention/m2-supplement/s0-binding-recovery-policy-stop-20261105/EXTERNAL-RESOURCE-GRANT.md),
[storage convention](../reviews/README.md#binding-schema-v2-and-durable-archives),
[review contract](../agent/review_contract.md#deterministic-review-binding),
[task contract](../agent/task_execution_contract.md),
[continuous execution](../agent/continuous_execution.md) and
[PLANS](../../.agent/PLANS.md).

The generic recovery rule at storage-convention lines 173-177 forbids record
rewrites. It does not provide a direct exception procedure. Therefore propose
this narrower Canonical Exception Decision for independent review and explicit
human adoption; do not infer permission from recoverable bytes or acceptance of
the older supplement. No policy/checker edits are proposed. Once explicitly
adopted, this decision supersedes only that prohibition for the single effect
below. If review or the human rejects that mechanism, recovery stays blocked.

Branch main, HEAD `d5f1df91570438b9b79e654d3ddabf8ff8c2637f`; index SHA-256
`d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73`.
No staged changes; extensive pre-existing dirty work protected. The
[planning baseline](../verification-evidence/git-recording-retention/m2-supplement/s0-exception-plan-20261105/baseline.json)
pins 2,296 files. Planning writes: this new plan, its new evidence packet, and an
additive docs/current.md handoff only. No previous plan/evidence is rewritten.

## Proposed one-time exception decision

Exact record, relative to repository root:
`docs/reviews/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.md`.
Exact archive:
`docs/review-snapshots/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.json`.

| Identity | Size | SHA-256 |
| --- | ---: | --- |
| Required live preimage | 15468 | `b1c88665909e7a2073c8d67a49f1d24d733c655c0a8aa2e4c438021279b547f7` |
| Only permitted postimage, archive record pin | 15467 | `d1ccb3228efb7f849836f4e4be0e6e0493408d4450ff95da67aa272bba5efb03` |
| Immutable archive | 818677 | `62fef115af380994c9dfe7077dca1d73bea584bd0e416fdffb065bb00604adca` |

The postimage must equal the preimage minus exactly its final byte `0x0A`.
The archive contains a record identity, not an embedded copy of record bytes;
reconstruct the candidate from the live preimage and independently validate its
pin. Use unchanged parse_review/validate_archive on that candidate, all ten
archived subjects, schema, metadata order, provenance and related Git base.
Preserve the binding block and verdict exactly. No attribution of the LF writer
or historical acceptance of the extra byte is asserted. G3's separate one-LF
history is unrelated and must remain intact.

After independent review, explicit human adoption and a bounded execution grant,
allow **one** restoration effect on this record. Before the effect:

1. Pin the accepted decision and actual human grant, current branch/full HEAD,
   raw/logical index, cached patch, configs, full protected-file baseline and
   all old/new evidence. Reject symlinks, junctions, path aliases and drift.
2. Obtain exclusive Windows sharing protection that denies competing writes
   and deletion on the exact record through final read-back; failure stops.
   Re-read under that protection and compare both identities. Recheck archive
   and protected files. Stable hashes alone are not writer exclusion.
3. Create durable, create-only `recovery-01/preimage.raw.gz`, preimage size/hash,
   exact candidate pin, archive pin, decision/grant source and intent receipt
   under `docs/verification-evidence/git-recording-retention/m2-supplement/`.
   Read back and verify the lossless preimage before touching the record.
4. With the same protected file handle, truncate exactly one EOF byte; do not
   decode/re-encode, rewrite the binding, trim other whitespace or normalize LF.
   Flush, read back, verify exact postimage and unchanged archive, then write a
   create-only done receipt. Release protection in finally and retain history.

The recovery allowance is separate from `M2-SUPPLEMENT-NEW`: maximum one effect,
no implicit retry. Inspection/tests and recovery do not consume its S1-defined
attempts. Interruption reconciliation: preimage means no completed effect;
postimage means effect occurred even without done. Neither identity means stop
without overwrite. Complete missing receipts only under surviving authority.

### Adoption and recording order: avoid a circular prerequisite

Independent review first inspects this exact draft, its QA and existing FAIL.
It must explicitly assess both the exception and the recording order here.
Human adoption must identify reviewed pins, accept this one-time deviation and
separately grant recovery, resource use and S0-S3 continuation as desired.
An independently delivered review source with pinned bytes may support that
human decision before repository recording. This plan does not grant review
record creation or invent a review verdict.

If review recording is authorized before restoration, create a NEW v2 record
and archive for this decision; validate that pair with unchanged validators.
Global recording remains incomplete while the known predecessor binding fails.
Human adoption/execution must expressly accept this two-phase ordering, or
record the new review only after recovery. Do not demand global PASS as a
pre-recovery activation condition: that would make the exact repair impossible.
Any pre-recovery full check must show only the named predecessor failure and
the five known warnings; any additional failure stops. Nothing suppresses that
finding or relabels the old FAIL. After restoration full governance PASS/0 is
mandatory before recording is finalized or continuation is activated. No checker
allowlist, archive recapture, new schema or weakening of integrity is permitted.

## Proposed resource decision

Adopt only the finite paths/operations in the new
[Resource Decision Draft](../verification-evidence/git-recording-retention/m2-supplement/s0-exception-plan-20261105/RESOURCE-DECISION.md).
Root `E:\m2s-20261105`, 10 GiB = 10,737,418,240 bytes aggregate, 72 elapsed hours
from actual human grant timestamp, ending earlier at CP-M READY_FOR_REVIEW,
mandatory stop, revocation or exhausted budget. Neither resource approval nor
filesystem capability supplies recovery or implementation authority.

## DoR and continuation gates

| Eight readiness elements | Required before executable continuation |
| --- | --- |
| Outcome | Exact record recovery plus lossless 109/41/68 supplement; no changed requirements. |
| Authority | Independent exception/resource review, actual human adoption/execution, accepted original supplement and explicit recording order above. |
| Boundary | One record, finite resource map, original additive helper/tests/representation boundary; all exclusions retained. |
| Invariants | 629 old originals/four packages/15 refs; both G3 views; 738 originals overall; archives/manifests/other records and source HEAD/index/config exact. |
| Preconditions | Writer exclusion, no drift, validated preimage/candidate/archive, resource absence/containment, available trusted runtime, unspent grants and completed consumer closure. |
| Acceptance | Full recovery governance PASS/0, preservation and applicable whitespace; later same-manifest E1-E7 all PASS for CP-M. |
| Verification | Commands and evidence below; no DB/full runner or environmental workaround; exact budget semantics preserved. |
| Completion | Recovery at S0 first; only a new surviving package grant may continue ordered S0-S3 to independent CP-M, never self-approval/Git recording. |

Gate R0: independent review and explicit human exception adoption/execution;
recording sequencing must be resolved. R1: exclusive writer/drift/identity and
durable preimage admission. R2: single effect and unchanged validators/read-back.
R3: `python -B scripts/check_agent_state.py --json` to native completion, PASS/0,
51 predecessor bindings plus any explicitly recorded new decision bindings,
exactly five known warnings and no unexplained findings. Keep native streams,
command, tool pins and exits. Do not mistake archive-only validation for R3.

R4: unchanged full canonical `check_git_whitespace.py --cached --json` and
`--worktree --json`, distinct from E5/E6. Run both applicable modes; retain
raw/policy exits. Zero new/unresolved ineligible findings or errors required.
Untracked restored record requires direct raw-whitespace inspection and valid
archive proof; never use the draft-record route on a retained record. On existing
broader findings preserve diagnostics and stop; do not expand migration or use
an ungranted longpaths/timeout adapter. HEAD/index/config and all protected
evidence must remain exact. Full runner/DB are not part of recovery.

R5: actual finite resource grant, absence/containment/cap/time checks and complete
S0 consumer/inclusion/exclusion mapping. Only after R0-R5 PASS and an explicit
S0-S3 continuation grant under P1-P6 may the implementer continue without prompts
per task: S1 tests/tooling and reproducible packaging, CP-T verification, exactly
41 S2 journaled installations, then S3 E1-E7 in canonical order on one fresh
manifest. Original amendment owns exact gates and budgets; this decision does
not waive mandatory stops. S0 incomplete or resource grant alone cannot start S1.

## Verification, recovery and mandatory stops

Planning QA validates actual identities, official archive candidate validation,
all source/document pins, local links, UTF-8/LF/whitespace, arithmetic and
preservation. Execute startup governance to final native verdict and preserve
its expected known failure; it is an operational blocker, not grounds to edit
the checker or a claim this draft is adopted. No E1-E7 or full runner now.

The two new planning native streams have create-only lossless gzip companions
and a raw/compressed SHA-256 ledger. Raw files remain retained. A future selected
subject may use the companions and ledger with explicit duplicate-exclusion and
retrieval mappings, subject to independent review and selection closure; no
historical file is replaced and no 42nd reference is authorized. This proposed
finite representation covers only this packet's two planning streams.

After future restoration, R3/R4 failure ends recovery execution: retain state,
preimage, intent/done and streams; stop without a second record effect. Default
rollback is **none**. Restoring the corrupted 15,468-byte preimage would break
the binding again; it requires a separately reviewed exact human rollback grant,
current-pin checks, writer exclusion and a new journal. Never roll back an
archive, the old fifteen references or G3's 4,665-byte original. S2 rollback
remains governed separately by the original amendment; retain failed envelopes.

Stop immediately for wrong pins, unexpected drift, competing writer, uncertain
effects, unsupported sharing/flush semantics, rejection/expiry/missing authority,
resource collision/link, cap risk, failed required check, new dependency/scope,
environment workaround or budget exhaustion. No automatic root relocation,
third attempt, archive rewrite or rollback. Durable resume reconciles actual
bytes/journals, grants, clock deadline and spent allowances before any effect.

## Impact & Conflict Analysis

| Surface | Disposition |
| --- | --- |
| Immutability conflict | Proposed explicit one-record exception, reviewed/adopted before use; general rule unchanged. |
| Recording cycle | Human adoption based on pinned independent review; optional staged recording stays incomplete until global PASS. Needs explicit review/adoption. |
| Other subjects/consumers | No subject restoration, old review verdict change, G3 normalization or checker bypass. Consumer closure remains prerequisite. |
| Resources/path lengths | Short fresh root with finite children; size/time admission and host capability checked separately. No persistent config or timeout change. |
| Budgets/operations | One separately granted recovery effect; M2 0/2 unchanged until S1; no automatic retry at a mandatory stop. |
| Existing work | New planning documents plus additive current handoff only; full baseline/pins protect all other dirty work. |

## Progress

- [x] Resolve current prohibition, exact proposed identities and adoption route.
- [x] Draft exception/resource decisions, recovery and continuation gates.
- [x] Planning QA receipts and preservation: PASS; 738 originals / 52,877,160 bytes, both G3 views, 2,296 protected files and 17 links. Full startup governance FAIL/1 retains only the known predecessor binding failure, 50 successful bindings and five warnings. Recovery remains BLOCKED.
- [ ] Independent review, human adoption, recording/execution and resource grants.
- [ ] Recovery R0-R5 and subsequent eligible S0-S3; NOT RUN by planning.

## Surprises & Discoveries

A valid candidate hash is insufficient authorization. Requiring global checker
PASS before authorizing the one repair would create a circular prerequisite;
the independent review and human decision must resolve sequencing explicitly.

## Decision Log

Current human instruction grants planning only. Propose this canonical decision
instead of a direct unreviewed exception. No acceptance or resource grant is
issued by the author. Any future adopted version must be pinned independently.

## Outcomes & Retrospective / Durable Handoff

Planning subject is this draft plus its packet and additive current handoff.
Executed results live in the
[planning handoff](../verification-evidence/git-recording-retention/m2-supplement/s0-exception-plan-20261105/HANDOFF.md).
Next operation: independently review exact decision, resource map, sequencing
and QA, then human adoption/grants. Recovery and S0-S3 remain blocked. No record,
archive, checker or policy edits, root creation, S1 attempt, staging/commit,
M3, Gate 5, DB, remote or publication. SECURITY HOLD ACTIVE.

## Human adoption and execution handoff — 2026-11-06 (Asia/Bangkok)

This additive execution entry supersedes the operational DRAFT/pending text above
only for the exact human-adopted decision revision: SHA-256
`659ef07b29a3a38d7c4bbb05dbf33d5eef3b35bb217190086836ef70671b3d4b`,
14,770 bytes. Resource Decision SHA-256:
`1ffdca6ad3672997c1c2639543e0f9ed6f2aa311dd955c1ec66bf0a9c8689fd4`.
The reviewed bytes are preserved in the new planning-review archive and source
snapshot; this execution appendix is not attributed to the independent reviewer.

The [actual human adoption/grant](../verification-evidence/git-recording-retention/m2-supplement/recovery-01/grant.json)
selects B and grants the one-time exception, finite root and conditional R0-R5 /
S1-S3 continuation to CP-M or mandatory gate. Grant start 2026-11-05 23:52:46 +07.
The [independent review record](../reviews/governance-git-recording-retention/m2-supplement-s0-exception-resource-plan-2026-11-06-r01.md)
transcribes PASS WITH NON-BLOCKING NOTES for the original planning scope only.

Executed R0-R4 PASS: one protected EOF truncation, unchanged archive, durable
preimage/journals; R3 native PASS/0 (51 bindings/five warnings); recording draft,
capture and full post-check PASS/0 (52 bindings/five warnings); canonical cached
and worktree whitespace both native/policy PASS/0, raw Git 0, zero findings/errors.
No policy/checker/timeout/longpaths change. Recovery effect allowance spent 1/1.

R5 resource admission PASS created E:\m2s-20261105 with only admission/resource.json;
3,357 bytes observed. R5 consumer/inclusion/exclusion closure is **BLOCKED**:
the finalized recording links to its byte-exact independent source, 207 CRLF lines,
outside the 109/41 scope and this decision's finite two-planning-stream
representation. The raw source has native whitespace diagnostics and no current
Integrity.proof eligibility. New recovery QA receipts also require explicit
selection accounting; no generic new representation is inferred. The implementer
cannot drop that required provenance edge, normalize the original, add a 42nd
reference or rewrite a finalized record/archive. The original amendment's new
required-consumer/scope stop applies before S1.

Impact delta: recovery/adoption/recording order resolved within the granted exact
pins; general immutability remains unchanged. New review provenance creates a
selection dependency whose lossless representation/exclusion is not covered by
the finite adopted scope. Preserve it and stop for a bounded reviewed/adopted
disposition. Full consumer closure remains incomplete. The external window ends
early at the mandatory stop; no cleanup or automatic resume is authorized.

[Complete handoff and native evidence](../verification-evidence/git-recording-retention/m2-supplement/recovery-01/HANDOFF.md)
and [R5 stop](../verification-evidence/git-recording-retention/m2-supplement/recovery-01/R5-stop.json).
738 originals / 52,877,160 bytes and both G3 views preserved. S1-S3/E1-E7 NOT RUN,
CP-M NOT REACHED. M2-SUPPLEMENT-NEW started/spent 0/2; all old budgets unchanged.
Next: bounded reviewed/adopted representation/selection decision and surviving
resource authority, then R5 closure. This entry starts no new planning/remediation.
No staging/commit, M3, Gate 5, DB, remote or publication. SECURITY HOLD ACTIVE.
