# Work Package registry and authoring standard

## HD-01 — P0 Deadline Rebaseline and WP-01 — 2026-11-18

Maintainer Decision `HD-01 — P0 Deadline Rebaseline` designates
`LocalArtifactStore` as the official P0 `ArtifactStore`, transitions `M3-005`,
Linux/ext4 qualification (Gates B/C), and Cloud Gates B/C to
`DEFERRED / Future Work`, retains accepted offline M3 results as R&D evidence,
sets hard code-freeze `<= 2026-12-15` (target early freeze `2026-12-08`) and
defense deadline `2026-12-20`, and authorizes `WP-01` through `READY_FOR_REVIEW`.
See [ADR 0003](../adr/0003-p0-local-artifactstore-rebaseline.md),
[WP-01](product-4.2b/WP-01.md), and the
[4.2B canonical taskboard](../plans/checkpoint-4.2b-tasks.md#hd-01--p0-deadline-rebaseline-and-wp-01-execution--2026-11-18).
SECURITY HOLD ACTIVE.

## HD-03 — P0 MVP Human Acceptance & Closure (WP-01 -> WP-05) — 2026-11-19

**P0 MVP and WP-01 through WP-05 are DONE** under [HD-03](../adr/0005-hd03-p0-mvp-human-acceptance.md), effective
2026-11-19 (Asia/Bangkok). The Maintainer accepted the [record of independent review p0-mvp-closure-2026-11-19-r01](../reviews/p0-mvp/p0-mvp-closure-2026-11-19-r01-transcription.md)
with verdict **PASS WITH NON-BLOCKING NOTES** and the 137 deliverable subjects in its [v2 snapshot](../review-snapshots/p0-mvp/p0-mvp-closure-2026-11-19-r01-transcription.json).
HD-03 ratifies local Git Recording of `ebb1465` ex post and admits the 64
supporting evidence files. **SECURITY HOLD ACTIVE.**

## HD-02 — Continuous Swarm Execution (WP-01 -> WP-05) — 2026-11-18

Maintainer Decision `HD-02 — Continuous Swarm Execution` ([ADR 0004](../adr/0004-hd02-continuous-swarm-execution.md))
authorizes continuous swarm execution across `WP-01 -> WP-02 -> WP-03 -> WP-04 -> WP-05`
to a single P3 Terminal `READY_FOR_REVIEW` stop at the end of `WP-05`.
Each work package enforces strict disjoint worker slicing, per-package independent review by `@reviewer`,
fail-closed database target safety (`localhost:55432/ai_lifecycle_m2_test` and `localhost:55432/ai_lifecycle_m2_migration_test`),
and zero Git mutation or publication (`SECURITY HOLD ACTIVE`). The five packages reached the historical P3 handoff before HD-03.

## Cloud ArtifactStore MVP breakdown adoption — 2026-11-08

The [canonical Gate A decision](../plans/checkpoint-4.2b-tasks.md#cloud-artifactstore-mvp--human-adoption-and-gate-a--2026-11-08)
adopts the exact [Cloud MVP Work Package breakdown](product-4.2b/artifactstore-cloud-mvp.md)
and its 20 criteria. [GCS target qualification](../plans/checkpoint-4.2b-cloud-artifactstore.md#next-package-sequence)
is the next dependency. Cloud reference compatibility is the first proposed
implementation package. Canonical mapping, grants and P1 admission are pending.

<a id="adopted-pub-003-mapping--2026-10-28"></a>
<a id="proposed-pub-003-mapping--2026-10-28"></a>
## Adopted PUB-003 mapping — 2026-10-28

| Work Package | Specification | Canonical source | Lifecycle gate |
| --- | --- | --- | --- |
| WP-PUB-04 | [Current-summary reconciliation](publication/WP-PUB-04.md) | [PUB-003 / AUD-04](../plans/publication-remediation-tasks.md#pub-003--reconcile-current-gitreview-summaries) | Implementation ACCEPTED under independent review [wp-pub-04-2026-10-28-r01](../reviews/WP-PUB-04/wp-pub-04-2026-10-28-r01.md) and official human acceptance; canonical PUB-003 DONE; AUD-04 CLOSED; Git recording separate |

The human explicitly accepted the implementation: "Tôi chấp nhận implementation WP-PUB-04 / PUB-003 / AUD-04 theo Independent Review wp-pub-04-2026-10-28-r01."
WP-PUB-04 implementation is ACCEPTED; canonical task PUB-003 is DONE; AUD-04 is CLOSED.
WP-PUB-02/03 retain their original roadmap definitions (diagnostics/runner integration and candidate re-audit).
Git recording remains a separate grant; no commit or publication.
**SECURITY HOLD ACTIVE.**

This directory materializes [GOV-WP-001 M2](../plans/work-package-independent-review.md#9-milestones--operational-checklist).
Authority: [AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
[task execution contract](../agent/task_execution_contract.md),
[review contract](../agent/review_contract.md), and
[review storage conventions](../reviews/README.md).

## Registry

| Work Package | Specification | Canonical task / source | Specification state | Execution state |
| --- | --- | --- | --- | --- |
| WP-PUB-01 | [Workflow diagnostic cleanup](publication/WP-PUB-01.md) | [PUB-002 / AUD-03](../plans/publication-remediation-tasks.md#pub-002--sanitize-produced-pre_execution-failure-messages) | Adopted; review PASS; ACCEPTED | Execution completed; PUB-002 DONE; review wp-pub-01-2026-10-26-r01 PASS; human accepted |
| WP-4.2B-01 | [Pure reference validation / S1](product-4.2b/WP-4.2B-01.md) | [M3-003](../plans/checkpoint-4.2b-tasks.md#m3-003--implement-pure-artifact-reference-validation-and-typed-errors-s1) | Complete draft; independent M2 review pending | Canonical BLOCKED; mandatory typing unresolved; single retry spent |
| WP-GOV-02 | [WP-PUB-01 evidence packaging and provenance](../plans/wp-pub-01-evidence-provenance-remediation.md) | [GOV-EP-004](../plans/wp-pub-01-evidence-provenance-remediation.md) (ExecPlan alias, following WP-GOV-01) | Implementation ACCEPTED; review PASS | Implementation ACCEPTED; review gov-ep-004-2026-10-28-r01 PASS; human acceptance received; M4 index transition and local Git recording remain pending separate explicit authorization; frozen index preserved; GOV-EP-004 commit must precede WP-PUB-01; SECURITY HOLD ACTIVE |
| WP-GOV-AI-NATIVE | [Offline governance execution](governance/WP-GOV-AI-NATIVE.md) | [WP-GOV-AI-NATIVE ExecPlan and ledger](governance/WP-GOV-AI-NATIVE.md) | Maintainer adopted 2026-11-17 | [ACCEPTED; DONE](governance/WP-GOV-AI-NATIVE.md#human-acceptance-and-closure--2026-11-17-asiabangkok), independent review r01 |
| WP-01 | [Checkpoint 4.2B Closure & LocalArtifactStore Foundation](product-4.2b/WP-01.md) | [4.2B M3-011 / M3-002 / M4-001 / M4-004](../plans/checkpoint-4.2b-tasks.md#hd-03--p0-mvp-human-acceptance--2026-11-19) | Adopted by HD-01 & HD-02; DoR SATISFIED | Full live test DB qualification PASS; review PASS; ACCEPTED; DONE |
| WP-02 | [Training & Model Lifecycle + Evaluation & Quality Gate](product-p0/WP-02.md) | [Phases VII & VIII](../plans/checkpoint-wp02-training-evaluation.md) | Adopted by HD-02 (2026-11-18); DoR SATISFIED | Implementation, migration c41d8f20a91b & full verification PASS; review PASS; ACCEPTED; DONE |
| WP-03 | [Human Review & DAG Audit/Provenance](product-p0/WP-03.md) | [Phases IX & X](../plans/checkpoint-wp03-review-provenance.md) | Adopted by HD-02 (2026-11-18); DoR SATISFIED | Implementation, migration d83e5a17c402 & full verification PASS; review PASS; ACCEPTED; DONE |
| WP-04 | [Primary CV & Secondary Detection Plugins + Orchestrator, API, CLI & E2E](product-p0/WP-04.md) | [Phases XI, XII & XIII Part A](../plans/checkpoint-wp04-plugins-orchestrator-api-cli.md) | Adopted by HD-02 (2026-11-18); DoR SATISFIED | Implementation, contract suites, 17+ E2E scenarios & full verification PASS; review PASS; ACCEPTED; DONE |
| WP-05 | [Clean Migration Qualification, Demo Rehearsal, Technical Report & Terminal Handoff](product-p0/WP-05.md) | [Phase XIII Part B](../plans/checkpoint-wp05-hardening-demo-report.md) | Adopted by HD-02 (2026-11-18); DoR SATISFIED | Clean base->head migration proof, CLI/API rehearsals, technical report & handoff ready; ACCEPTED; DONE |

This registry owns discovery and WP-to-task mapping only. Canonical taskboards
retain task state and authorization; individual WP files hold bounded execution
specifications. Reconcile a row against its canonical source at every resumption.
Neither a complete specification nor `dor_status: SATISFIED` grants execution.

WP-GOV-01 is an alias for the foundation
[COMMIT-A specification](../plans/commit-a-accepted-foundation.md); execution
completed (local commit `7b272538ae1a74eb3de62a042ccd9d0bd6f37b56`), independent review
`commit-a-2026-10-27-r01` PASS, and official human acceptance received. WP-PUB-02/03 and
WP-4.2B-02..08 are roadmap labels only, with no executable specifications or new
canonical mappings here. In particular, use the accepted M3-001 S2-S8 decomposition,
not the abbreviated stream descriptions in GOV-WP-001 section 8, for future planning.
This registry standardizes the two M2 IDs explicitly selected in section 9; it does
not create aliases using the inconsistent `WP-4.2B-M3-*` spelling in section 4.

### Current local recording receipt — 2026-10-28 (Asia/Bangkok)

The table's earlier handoff wording is historical for these two recording gates.
**WP-GOV-02 / GOV-EP-004 implementation remains ACCEPTED; M4 local Git recording
is COMPLETE** at `1b893beeec0dda1ceaa6017e1f4816f4507e8f9f` (194 paths).
Its accepted implementation review is **PASS WITH NON-BLOCKING NOTES**
(`gov-ep-004-2026-10-28-r01`), with zero blocking findings.
**WP-PUB-01 remains ACCEPTED; canonical PUB-002 remains DONE; local Git recording
is COMPLETE** at direct child `3491f68807f45c390ee74567aca0ae44f0815304`
(the 162 preserved entries). GOV-EP-004 preceded WP-PUB-01 as required.
See the [current closure receipt](../current.md#gov-ep-004-and-wp-pub-01-local-git-recording-closure--2026-10-28-asiabangkok)
and [canonical taskboard ledger](../plans/publication-remediation-tasks.md#gov-ep-004-and-wp-pub-01-local-recording-closure--2026-10-28-asiabangkok)
for the accepted reviews, human acceptance, verified trees and recording evidence.
This additive registry reconciliation preserves the original table and every
existing byte; it creates no new task state, acceptance or Git authority.
The new closure documentation is **ACCEPTED** following independent review
[`gov-doc-closure-2026-10-28-r01`](../reviews/governance-doc-closure/gov-doc-closure-2026-10-28-r01.md)
(**PASS WITH NON-BLOCKING NOTES**) and official human acceptance recorded in
[docs/current.md](../current.md#human-acceptance-gov-ep-004-and-wp-pub-01-documentation-closure-accepted--2026-10-28-asiabangkok).
Other work package and product gates are unchanged.
**SECURITY HOLD ACTIVE; no publication authorized.**

## WP-4.2B-03 plan adoption — 2026-11-08

The [maintainer decision](../plans/checkpoint-4.2b-tasks.md#wp-42b-03-s3-human-adoption--2026-11-08)
adopts the six-file Category L planning subject and canonical M3-005 mapping.
The [S3 ExecPlan](../plans/checkpoint-4.2b-s3.md#human-adoption--2026-11-08)
records adoption. Implementation DoR remains INCOMPLETE and no task is
selected. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

## WP-4.2B-03 planning entry — 2026-11-08

The [S3 Spec](product-4.2b/WP-4.2B-03.md) and [ExecPlan](../plans/checkpoint-4.2b-s3.md)
cover Category L private Linux primitives and component evidence. The
[ledger](../plans/checkpoint-4.2b-tasks.md#wp-42b-03-s3-planning-only--2026-11-08)
contains the proposed M3-005 mapping. Stop at Independent Plan Review.
Implementation and native operations require separate authority.
Product M3 NOT APPROVED. Gates B/C NOT SATISFIED. SECURITY HOLD ACTIVE.

## WP-4.2B-02 implementation closure — 2026-11-08

[WP-4.2B-02](product-4.2b/WP-4.2B-02.md) is ACCEPTED and closed for Category W/offline.
[Canonical M3-004](../plans/checkpoint-4.2b-tasks.md#m3-004--artifactstore-offline-eligibility-and-sequencing-seam-s2)
is DONE under the [recorded human acceptance](../plans/checkpoint-4.2b-tasks.md#wp-42b-02-s2-human-acceptance--received-2026-11-08).
The [S2 ExecPlan closure](../plans/checkpoint-4.2b-s2.md#wp-42b-02-s2-human-acceptance--2026-11-08) binds the decision
to r02. Product M3 remains NOT APPROVED. SECURITY HOLD ACTIVE.

## WP-4.2B-02 plan adoption — 2026-11-07

The maintainer adopted the [reviewed S2 specification](product-4.2b/WP-4.2B-02.md)
and [canonical M3-004 mapping](../plans/checkpoint-4.2b-tasks.md#m3-004--artifactstore-offline-eligibility-and-sequencing-seam-s2).
The [S2 ExecPlan](../plans/checkpoint-4.2b-s2.md#human-adoption-and-execution-status)
owns P1 and implementation evidence.

## WP-4.2B-02 planning entry — 2026-11-07

[WP-4.2B-02](product-4.2b/WP-4.2B-02.md) now has a complete draft specification
for S2 offline eligibility and sequencing. See the
[proposed M3-004 mapping](../plans/checkpoint-4.2b-tasks.md#wp-42b-02--s2-planning-and-conditional-implementation-grant--received-2026-11-07)
and [S2 ExecPlan](../plans/checkpoint-4.2b-s2.md). This entry supersedes the
roadmap-only statement for WP-4.2B-02. Plan review, human mapping adoption
and implementation admission remain open.

## Storage and metadata

Start from [TEMPLATE.md](TEMPLATE.md). Store one specification per
`<stream>/WP-<STREAM>-<NN>.md`, using the exact registered ID and a single primary
canonical task. Streams currently materialized are `publication` and `product-4.2b`.
Do not rename canonical tasks or copy their state into a competing taskboard.

Retain every metadata field required by
[GOV-WP-001 section 6](../plans/work-package-independent-review.md#6-work-package-wp-architecture--standards).
Use explicit pending identities for unassigned reviewers. Record full baseline
commit plus actual index/worktree differences: HEAD alone cannot identify an
uncommitted implementation. List exact editable paths, read-only test paths,
protected overlays, authorized operations and execution blockers separately.
This is a Markdown convention, not a newly implemented schema validator.

## Readiness, operations and review

Resolve all eight DoR elements in the specification and authoritative links.
Record specification completeness, lifecycle position, canonical implementation
state and current permission separately. Imported partial implementations remain
at their actual canonical gates; M2 does not restart them as new TODO tasks.
The initial M2 specifications remain `DRAFT` pending independent specification
review and human acceptance. A later lifecycle update needs its own evidence and
authority; it cannot clear canonical blockers or renew spent verification attempts.

Use the natural-language loop in
[GOV-WP-001 section 7](../plans/work-package-independent-review.md#7-independent-review-ir-protocol).
The author/implementer cannot perform independent review of its own changes.
Review the M2 documentation separately from subsequent engineering execution.
A future code review must bind the exact source/test bytes and executed evidence;
the prior M1 plan PASS does not review M2 or either implementation.

Under a separate recording grant, use v2 records and durable archives:

- M2 specification review: `docs/reviews/governance-GOV-WP-001/` and matching
  `docs/review-snapshots/governance-GOV-WP-001/`.
- WP execution review: `docs/reviews/<work-package-id>/` and matching
  `docs/review-snapshots/<work-package-id>/` (preserve exact registered ID casing).

Specify the actual review ID when recording. Run draft whitespace QA, snapshot
capture and the governance checker as prescribed in the storage convention.
Records/archives are immutable and self-excluded from their subjects. Never
capture a snapshot as a substitute for performing an independent review.

## Documentation verification and M2 acceptance

M2 delivers this registry, the template, both WP specifications and bounded
updates to the active ExecPlan and current handoff. Acceptance requires:

1. All metadata fields and eight DoR elements are populated in both WPs; mapping,
   exclusions, historical evidence, exact blockers and future verification are clear.
2. Offline UTF-8/LF/trailing-whitespace/EOF checks and relative link/anchor checks
   pass on new documents, the active plan and the new current-handoff section.
3. `python -B scripts/check_agent_state.py` passes; existing warnings are disclosed.
4. Verify the six-path write scope against preflight Git evidence and actual patches;
   confirm identical index entries and HEAD. Disclose any limitation in broader
   raw-byte preservation evidence rather than claiming an unavailable comparison.
5. A fresh independent reviewer evaluates M2; separately authorized recording
   retains a v2 record/archive; the human accepts the identified M2 contents.

Only items 1-4 are implementer verification. Until item 5, report M2 documentation
as `READY_FOR_REVIEW`, not human accepted or DONE. Application tests, mypy, the
full runner and database/storage operations are outside documentation-only M2.
Subsequent code verification follows the exact WP/task gates. **SECURITY HOLD ACTIVE.**
