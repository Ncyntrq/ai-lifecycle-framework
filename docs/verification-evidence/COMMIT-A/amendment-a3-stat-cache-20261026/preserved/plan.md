# COMMIT-A - Record accepted foundation

## Execution attempt — 2026-10-26 (Asia/Bangkok)

**Execution BLOCKED at A3. A1/A2 PASS; A4-A7 NOT RUN; no commit.
SECURITY HOLD ACTIVE.** This dated execution entry supersedes the recording-only
status/checklist below for current operation state, preserving that history.

Authority: direct human instruction to execute WP-GOV-01 / COMMIT-A through DONE,
including one local commit of exactly the frozen 65-file candidate. The subsequent
resource answer "Cho phép toàn bộ phạm vi trên" authorizes a new external
COMMIT-A-20261026 envelope, the existing runtime, fresh mypy/full runner and guarded
localhost:55432/ai_lifecycle_m2_test fixtures. No publication, provision, migration,
reset, stamp, unrelated index manipulation or automatic gate retry is granted.

- [x] A1: all frozen source pins/65 manifest rows and 194 index entries match;
  execution baseline captures 1,677 canonical files.
- [x] A2: byte-exact materialization PASS / 0; selected tree remains
  174191f1021616395c3ae12b545c8c4c870d39d1. New complete-manifest SHA-256:
  cba2d3b4b26cefb5f93634e61e29d6e05ccac7130124f62805b17ba7c3f257a0.
- [ ] A3 BLOCKED: external byte preflight PASS / 0; frozen candidate governance
  PASS / 0 (five existing compatibility warnings). Frozen worktree whitespace
  policy FAIL / 2, raw Git PASS / 0, zero findings, error
  `concurrent HEAD/index/path inventory drift`. Cached mode NOT RUN after failure.
- [ ] A4-A7 NOT RUN: no application tests, mypy, full runner, DB checks or commit.

The old worktree gate's direct raw diff refreshed candidate index stat caches:
raw SHA-256 changed from 8faa89ec2e64a4d020139aefa03912682dc14d03b652ee2875bacf0af2bae02d
to b049989e5d245a09a77427b5e4e8f69fa6821202c77893ed3ffb951887bea94c;
logical entries stayed eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0.
Postfailure exact preflight FAIL / 2 confirms candidate raw-index drift. The newer
excluded gate's isolated tree comparison explains the difference; it was not
substituted into this frozen candidate. No repair, reset or retry was performed.

[Retained execution evidence](C:/Users/Nguyen/.codex/visualizations/2026/10/26/01a177ba-0aa1-7af0-a0e2-7ca03a6fb38a/COMMIT-A-20261026/README.md) contains commands, raw outputs, both manifest
pins, index-stat diagnosis and before/after preservation. Before these additive
handoffs, all 1,677 canonical files, HEAD, raw/logical index and staged patch match
the A1 baseline. Original plan/current bytes are retained externally and recovered
exactly by removing only the two new handoff blocks. Selected blobs remain intact.

Next action: obtain an explicit bounded amendment/acceptance of the verification
route and fresh-attempt authority before preparing another candidate. Keep this
failed envelope and all frozen pins; A6 local commit authority remains conditional
on required admission PASS. No DONE or new review/acceptance is claimed.

Created 2026-10-23 (Asia/Bangkok). This standalone governance task and ExecPlan
owns the COMMIT-A specification recorded from the preceding commit-audit planning
chat. It is not a product task or publication approval.

## State and recording authority

**Specification COMPLETE; execution BLOCKED pending verification/resource/Git
authority and admission gates. A2-A7 NOT STARTED. SECURITY HOLD ACTIVE.**
"Execution-ready" describes the complete specification, not permission to execute.
A1 identity observations exist; its future execution-time preservation baseline
must still be captured again. No task execution or commit completion is claimed.

Direct human recording instruction:

> Ghi đặc tả COMMIT-A vừa chốt thành task execution-ready trong repository, bảo toàn toàn bộ manifest và frozen pins.
>
> Chưa thực hiện A2–A7, không stage/commit/push. SECURITY HOLD ACTIVE.

This grant records the already specified task in this file and a narrow discovery
handoff in docs/current.md, with documentation/governance/preservation QA only.
It does not authorize candidate preparation, application checks, database access,
staging/unstaging, Git recording or publication. No implicit execution grant follows
from this plan's presence. This plan and the new handoff are outside the frozen
Commit A manifest; they must not be silently staged into it.

## Objective and authoritative requirements

Create exactly one local commit containing the accepted GOV-RB-001, GOV-TYP-001,
GOV-WS-001 and PUB-001 foundation plus its necessary historical evidence.
Preserve implementation bytes, existing acceptance, unfinished work and the
publication hold. The selected content is the frozen index, not the live worktree.

Authority:

- [Repository instructions](../../AGENTS.md) and [ExecPlan/verification policy](../../.agent/PLANS.md).
- [Task execution contract](../agent/task_execution_contract.md) and its eight readiness elements.
- [Git recording boundary](../agent/review_loop.md#git-boundary-and-interruptions).
- [Review contract](../agent/review_contract.md) and [evidence conventions](../reviews/README.md).
- [GOV-RB acceptance](review-binding-durability.md#human-acceptance-and-canonical-completion--2026-10-17-asiabangkok).
- [GOV-TYP acceptance](canonical-mypy-baseline.md#human-acceptance-and-canonical-completion--2026-10-17-asiabangkok).
- [GOV-WS acceptance](immutable-evidence-whitespace.md#human-acceptance-and-completion--2026-10-18-asiabangkok).
- [PUB-001 acceptance](publication-remediation-tasks.md#aud-02--pub-001-human-acceptance-and-completion--2026-10-18-asiabangkok).

Accepted reviews are gov-rb-001-2026-10-17-r02,
gov-typ-001-2026-10-16-r01, gov-ws-001-2026-10-18-r01 and
aud02-pub001-2026-10-18-r01. Existing disclosed provenance/platform limitations
remain accepted limitations, not newly executed checks. The predecessor FAIL
records remain historical evidence. No architecture, module interface, schema or
migration change is proposed.

## Frozen baseline and pins

| Property | Frozen value |
| --- | --- |
| Repository | E:\source\repos\ai-lifecycle-framework |
| Branch | main |
| Required parent | d6733f42456e218a2ef92ae0b1a8d8aa12e0d395 |
| Required commit tree | 174191f1021616395c3ae12b545c8c4c870d39d1 |
| Delta | Exactly 65 paths, all mode 100644, no deletion/rename |
| Complete tree | 194 files: the 65 manifest paths plus 129 paths inherited unchanged from the parent |
| Raw index SHA-256 | 304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a |
| Logical index SHA-256 | eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0 |
| Delta manifest SHA-256 | 28e5436f761d2d36d84be186e31024fef1d55091639be7c4ba2d620317e6bfe2 |

The logical index digest is over raw stdout of git ls-files --stage -z.
The delta-manifest serialization is specified below; the tree pin binds the
complete inherited contents as well. The commit object ID is not precomputed:
author/committer metadata and time are not yet selected or authorized.

Recording preflight matched the preceding audit: 65 staged paths, eight paths
with unstaged differences, 1,171 untracked files, no unmerged entries and 1,365
tracked/non-ignored files. This recording adds one plan and a handoff only; it
does not refresh any of the frozen candidate pins.

Additional recording-only preservation observations (not candidate selection):

- SHA-256 of git diff --cached --binary stdout:
  e1aa068cca6927998373a0e986843a7cec92700f427e1b5f2c0295977a09f4c3.
- Aggregate of the 1,365 pre-recording file identities:
  a7e48f759a718ab24f6e74c7dd3b0b0bcdd39df920078e572af9a1d747cd6523.
- Aggregate excluding docs/current.md:
  79a07830f0a7709aba3a6eb4ecadf1a06df337219c233e5dbcb912ef60cc7cc8.
- Pre-recording docs/current.md raw SHA-256:
  93dabe7ee1dea864bd307ee98fd48c0a503f12a536de450685f4ad3070dd16fd.

File aggregates use the union of git ls-files -z and
git ls-files --others --exclude-standard -z, unique sorted repository-relative
paths, mapping each path to its raw-byte SHA-256 (null if absent), serialized by
Python json.dumps(mapping, sort_keys=True).encode("utf-8"). No ignored runtime
inventory is implied. New documents do not alter historical observations.

## Scope, ownership and exclusions

Select exact index blobs. In particular, preserve the INDEX version of all seven
shared overlay paths:

- .agent/PLANS.md
- docs/current.md
- docs/plans/publication-remediation-tasks.md
- docs/plans/publication-remediation.md
- scripts/check_git_whitespace.py
- scripts/verify.ps1
- tests/unit/test_git_whitespace.py

Exclude the live PUB-002 implementation:
src/ai_lifecycle/workflow/service.py remains parent/index blob
d43f3f4067272196ae0081e1e00f2a7b79dbdb33, and
tests/unit/test_preexecution_diagnostics.py is absent from the commit tree.
Their copies INSIDE the recovery directory remain immutable historical evidence,
not active source/tests. Preserve the PUB-002 FAIL record, archive and recovery;
PUB002-R01 stays open and no PUB-002 acceptance is implied.

Exclude every untracked file, GOV-ISO/EP addition, unstaged overlay and Commit B
subject from Commit A. This includes this new task file and its new handoff.
The historical narrative inside selected documents is not a request to copy
today's worktree changes into the commit.

No implementation/status cleanup, evidence normalization, dependency/configuration
change, branch or linked-worktree creation, stage/unstage, amend/reset, remote/push,
CI or publication is authorized by this recording. Later A2 may create only its
separately authorized independent disposable repository; it is not authority to
switch the canonical branch or create a linked worktree. No schema migration is
needed. Keep failed artifacts; no automatic recovery/reset/retry or deletion.

## Verification/admission gates and execution sequence

All steps below are future task specification. Do not execute A2-A7 under the
recording grant. Resource/operation grants must identify their exact scope before
dependent work; historical grants or connectivity do not supply permission.

| Gate | Work and PASS criterion | Boundary / stop rule |
| --- | --- | --- |
| A1 - Identity | Recheck parent, branch, all 65 path/mode/blob rows, all 194 entries and tree. Capture preservation baseline for tracked/untracked files. | Any drift stops execution; do not substitute newer content or refresh this manifest. Recording observations do not replace this future check. |
| A2 - Materialization | Materialize index objects byte-exactly into a NEW envelope outside the repository, retaining ancestry needed for bindings. Full manifest covers 194 files, without extra source/configuration. | Separate destination/scratch grant required. No EOL-converting checkout, worktree copy or reuse of an old candidate. |
| A3 - Governance/admission | Run the candidate checker; validate review/archive/recovery. Run both whitespace modes. Expected worktree raw/policy 0/0; cached raw/policy 2/0, exactly 58 eligible historical findings, zero ineligible/errors. | Preserve raw FAIL; no waiver, normalization or substitution of live-worktree PASS for candidate checks. |
| A4 - Verification | Ruff lint/format, affected offline tests and the full standard runner on the candidate in Windows PowerShell 5.1. Retain commands, exits, logs, skips and before/after byte inventory. | Fresh mypy/full-run authority, trusted runtime and exact DB grant required. Required failure/skip blocks admission; no automatic fix/retry. |
| A5 - Final admission | Candidate bytes/index/tree unchanged; canonical HEAD/index/worktree preserved; accepted-scope mapping intact. Inspect final diff and execution evidence; no PUB-002 or Commit B content. | Do not reopen completed acceptance automatically. New content requires its own scope/review. |
| A6 - Local Git recording | Only after explicit human commit authority for this manifest. Recheck every pin immediately before commit; inspect hooks and author identity. Commit the matching existing index directly, without staging/unstaging. | No commit -a, path commit that selects live bytes or hook bypass. Hook drift stops the operation; no automatic reset/amend. |
| A7 - Postcondition | New commit has the exact parent/tree and 65-path delta. Logical index equals committed tree; unstaged/untracked bytes remain intact. Report commit SHA and remaining dirty scope. | Staged delta becoming empty is expected; raw index/staged-patch hashes need not remain identical AFTER commit. SECURITY HOLD stays ACTIVE. |

All excluded work must retain its raw file bytes and inventory across execution.
Before A6, preserve the raw/logical index and staged patch as well. After A6,
distinguish expected Git recording changes from unrelated drift.

### Verification route and external tooling pins

Use the existing accepted GOV-ISO materializer OUTSIDE the candidate, without
adding its helper or newer runner to Commit A. Frozen transport-tool raw SHA-256:

| External tool | SHA-256 |
| --- | --- |
| scripts/prepare_exact_candidate.py | cb665741e90cd606736897b5ce754049b8bcc59f0e5c652f96b6b09df0d57c77 |
| scripts/check_git_whitespace.py | 8ba955f4953e1aef78669010e3df13de43056a11c29549ca886364caf1a9794e |

The selected Commit A runner has only DevelopmentTestDatabaseTarget; it does NOT
support ExactCandidateManifest. Run independent byte preflight/postflight using
the pinned external tooling, while the candidate runs its OWN frozen runner and
checker blobs. Isolate bytecode in a new external namespace with writes disabled;
retain execution outputs outside selected source. Report this as the standard
runner over byte-checked materialization, not the GOV-ISO exact-mode runner.
Do not silently introduce a new wrapper implementation or modify selected code
to clear a gate. If the specified route cannot be established within the
resource grant, stop BLOCKED rather than substitute the 461-file candidate.

The future materialization interface is prepare with --source set to the
canonical repository and --destination set to the newly authorized external
envelope. The helper's preflight takes --root, --manifest, --manifest-sha256 and
--report; the report must be a new external output. Pin the generated complete
manifest and retain it separately. Exact byte identity is required before and
after commands; Git cleanliness alone is not proof.

Candidate commands, only after their required grants and fixture inspection:

```text
python -B scripts/check_agent_state.py
python -B scripts/check_git_whitespace.py --worktree --json
python -B scripts/check_git_whitespace.py --cached --json
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
python -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py tests/unit/test_git_whitespace.py tests/unit/test_database_target_guard.py tests/unit/test_artifact_store_references.py tests/architecture
```

Resolve Python/uv to the separately authorized existing trusted dependency
runtime; do not install/sync dependencies or create linked runtime directories
to bypass candidate inventory restrictions. Fixture effects and temporary
outputs must remain inside newly owned authorized scratch locations.

For full standard verification, the command is
& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget '<exact authorized target>'
in Windows PowerShell 5.1, from the candidate with the required trusted runtime.
An existing dedicated test target such as localhost:55432/ai_lifecycle_m2_test
is only an example until explicitly authorized for the required operations.
No DB connection, provisioning, schema migration or destructive migration
roundtrip is granted here. Do not renew the exhausted product S1 attempt by
inference. Report required versus explicitly excluded skips separately.

The audit's sandbox WinError 5 on the temporary directory remains unresolved
for execution. It is not proof of a code failure or a reason to change permissions
or use an unapproved location. Missing writable scratch/runtime/DB authority
blocks the dependent gate.

## Acceptance, review and Definition of Done

A1-A7 must complete with exactly one local commit whose parent/tree match the
frozen pins. The candidate must pass required admission and verification, with
reproducible command/output/identity evidence and preserved unfinished scope.
SECURITY HOLD stays ACTIVE. Record the actual commit SHA only after observing it.

Existing human acceptance is scoped to the four named foundation tasks. No
automatic new independent review is imposed on every Git commit by the review
loop. A5 still requires explicit assessment of scope, existing acceptance and
new verification evidence; changed content or newly discovered blocking findings
must follow their applicable remediation/re-review rules. Task recording itself
is not human approval of execution or a newly issued independent review verdict.
Evidence recording beyond this plan/handoff requires the corresponding scope.

Expected commit message:

```text
chore(governance): record accepted foundation and retained review evidence
```

If A6 succeeds but A7 finds an unexpected discrepancy, retain evidence, report
the observed commit and stop; do not amend/reset/rewrite history on this grant.

## Exact path/blob manifest

All paths are repository-relative. Every row is
"100644 <full Git blob OID> <full repository-relative path>".
Rows are sorted by full path; serialize as UTF-8 without BOM, LF separators
and one final LF. SHA-256 must be
28e5436f761d2d36d84be186e31024fef1d55091639be7c4ba2d620317e6bfe2.
This expands the prior chat's R/ recovery-prefix abbreviation without changing
any selected path, mode, blob or manifest digest. There are no wildcards or
implicit delta paths. The 129 inherited paths remain bound by parent/tree.

<!-- commit-a-delta-manifest:start -->
```text
100644 c5e7ee9563b6702e7b801f3ec859567c2ab0f593 .agent/PLANS.md
100644 e8cc99efd366685438fd6e436e72009d87c9ed81 docs/agent/review_contract.md
100644 c3621b5dc6d047864cccf9980eb1952c5eef2c9e docs/agent/review_loop.md
100644 f36ecde2b14e216fdb58113fcb6c41a0e7e3af5f docs/current.md
100644 e2a2870aba57514e3ba302dc20678c7285a05f82 docs/plans/canonical-mypy-baseline.md
100644 59e0ed169084d4576216af6cc39edc2335227b0c docs/plans/immutable-evidence-whitespace.md
100644 e624d4c2ac1aa280c8d12d639b6d4a4efc37ba9f docs/plans/publication-remediation-tasks.md
100644 636f0d7789fdddbab0fdab588929e0e5226a01aa docs/plans/publication-remediation.md
100644 812a6e1d764eee26b753b3980ce7a2e6e1b973e5 docs/plans/review-binding-durability.md
100644 b7a6c8d1162fb1a0752dd42c0829c58772a61de3 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/docs/current.md
100644 a0b8e7b494f5561e07f47e19f7d401560827dbe0 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/docs/plans/publication-remediation-tasks.md
100644 e4637542787ad33679ba339cb44e6e13beeb2d9d docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/docs/plans/publication-remediation.md
100644 3c86090749eaff538f88d34a60dee6398db59103 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/docs/plans/review-binding-durability.md
100644 1f0b1de7c80b13ed844fca34676f6412960ad573 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/docs/reviews/publication-PUB-002/aud03-pub002-2026-10-16-r01.md
100644 e82b82be4dd7655c8fed660807370a3146353893 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/src/ai_lifecycle/workflow/service.py
100644 fc9ac7c0e2b7f5b4efa5faf854ed6f3115cc17d1 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/conftest.py
100644 054abf6b13eae7c0ef039b1afd74ee8b9659e519 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/test_domain_validation.py
100644 e44387aafd21e0ce3a342e61e410e13547cba7d7 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/test_plugin_registry_service.py
100644 af5bdbabbe1529566790a5a144e690c67098f6dc docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/test_plugin_resolver.py
100644 7818f34d9ec68dffaddd46aa39219e759ebab48f docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/test_preprocessing_migrations.py
100644 446896b8ff9e729c05cccdec5c1da04fecd9ce06 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/test_preprocessing_service.py
100644 878dd1113e7cfc15b738b0847315e94dbc07b5cf docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/test_quality_gate_policy_service.py
100644 0c7a6a79bab3ed67834d8c8e119b9de131c58848 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/integration/test_workflow_service.py
100644 a5462d2153388c92e304a4bf72f8ef7625030431 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/unit/test_database_target_guard.py
100644 ae9f9fcfb47dd249d03b0a9c1dc4ef5dacafd034 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/files/tests/unit/test_preexecution_diagnostics.py
100644 bb0acd2ec3cc82ea8d39a890a6b4a6fe2c3703ea docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/index-entries.bin
100644 15ad6c9397b08cc59b3311c18f235ef1dcc15174 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/inventory.json
100644 b9973770be58ce2eb13ba949a0fe2833b7968bf4 docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/inventory.sha256
100644 2e5790d624ab7619f91e991548ffa383bbf9b151 docs/review-snapshot-recovery/GOV-RB-001/reconstruct_aud03.py
100644 94c4f3803034a653856732d3ed11204bc553b5f0 docs/review-snapshots/governance-GOV-RB-001/gov-rb-001-2026-10-17-r01.json
100644 fef8d1c14cc4ed30c5d547fdfeaf6e110b755011 docs/review-snapshots/governance-GOV-RB-001/gov-rb-001-2026-10-17-r02.json
100644 bbe2a674bc8293edab470c6ef011473e24587a51 docs/review-snapshots/governance-GOV-TYP-001/gov-typ-001-2026-10-16-r01.json
100644 5f09b4578b097122c83258d8795efbf8be2147cc docs/review-snapshots/governance-GOV-WS-001/gov-ws-001-2026-10-17-r01.json
100644 b0374cd8de57b6a76a93197b6591d10d773f4275 docs/review-snapshots/governance-GOV-WS-001/gov-ws-001-2026-10-17-r02.json
100644 cebdec1bc7a90e14d3a8fb19fb0aba7ef3315f5c docs/review-snapshots/governance-GOV-WS-001/gov-ws-001-2026-10-17-r03.json
100644 5ddbd04bac457d92fdf32adfe308f18afda13156 docs/review-snapshots/governance-GOV-WS-001/gov-ws-001-2026-10-18-r01.json
100644 8a1835d818bc0242ad9fa12abf18bf31d6bb2bba docs/review-snapshots/publication-PUB-001/aud02-pub001-2026-10-18-r01.json
100644 5744c487d5381f4c215caa5d96d3f844f444649b docs/review-snapshots/publication-PUB-002/aud03-pub002-2026-10-16-r01.json
100644 5f7d2b61a374446b0d2e59ff9964be73d617d75e docs/reviews/README.md
100644 2a49abe1005bab563745ee90f76cf5abaae69aea docs/reviews/governance-GOV-RB-001/gov-rb-001-2026-10-17-r01.md
100644 d3e87473265d49af62e2499612d6bdbba77260fd docs/reviews/governance-GOV-RB-001/gov-rb-001-2026-10-17-r02.md
100644 897a48c5cc66aae22a010b6f4fe796df205a739b docs/reviews/governance-GOV-TYP-001/gov-typ-001-2026-10-16-r01.md
100644 09371eb311ab59af47ac170c4bed9fcb4c7f4565 docs/reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r01.md
100644 1679b7d4f6bb37e07033535d0a6fc30e3514099d docs/reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r02.md
100644 e8cf35754cd98ec7b86b8d42a7c6a9daabd04cfc docs/reviews/governance-GOV-WS-001/gov-ws-001-2026-10-17-r03.md
100644 ddd5d817c948f451c656c961c65e3c0de0575ae0 docs/reviews/governance-GOV-WS-001/gov-ws-001-2026-10-18-r01.md
100644 c7e00e6a6f618c1e8af7e1e128b6d4ffc2938768 docs/reviews/publication-PUB-001/aud02-pub001-2026-10-18-r01.md
100644 1f0b1de7c80b13ed844fca34676f6412960ad573 docs/reviews/publication-PUB-002/aud03-pub002-2026-10-16-r01.md
100644 867191085722f6c30447a5c1b1d11f5036dc15ab scripts/capture_review_snapshot.py
100644 824f5d434f18b31c761d4c0ecda7f0990c7e4dd7 scripts/check_agent_state.py
100644 352768cb40f2bfe2642351d004c9c5fa7ee45ba8 scripts/check_git_whitespace.py
100644 16a396f20864defe67053f835e69bd25a50fcc20 scripts/verify.ps1
100644 fc9ac7c0e2b7f5b4efa5faf854ed6f3115cc17d1 tests/integration/conftest.py
100644 054abf6b13eae7c0ef039b1afd74ee8b9659e519 tests/integration/test_domain_validation.py
100644 e44387aafd21e0ce3a342e61e410e13547cba7d7 tests/integration/test_plugin_registry_service.py
100644 af5bdbabbe1529566790a5a144e690c67098f6dc tests/integration/test_plugin_resolver.py
100644 7818f34d9ec68dffaddd46aa39219e759ebab48f tests/integration/test_preprocessing_migrations.py
100644 446896b8ff9e729c05cccdec5c1da04fecd9ce06 tests/integration/test_preprocessing_service.py
100644 878dd1113e7cfc15b738b0847315e94dbc07b5cf tests/integration/test_quality_gate_policy_service.py
100644 0c7a6a79bab3ed67834d8c8e119b9de131c58848 tests/integration/test_workflow_service.py
100644 718e1be2a0f5012041b14a876e687b4f7ee8724d tests/unit/test_agent_state.py
100644 c0fca313dfb398c5fed97b7a67df436c75d799e9 tests/unit/test_artifact_store_references.py
100644 0c89a80251fdb45bfa8e240956f1d947224d9a3e tests/unit/test_database_target_guard.py
100644 3a8945d5045b31d75503d899f02cf00daf08dea4 tests/unit/test_git_whitespace.py
100644 be7d84cb1d78d7eab0a58fd31da5e3704b82e1a7 tests/unit/test_review_snapshot.py
```
<!-- commit-a-delta-manifest:end -->

## Definition of Ready mapping

| Element | Resolution |
| --- | --- |
| 1 Objective | One exact local accepted-foundation commit; Objective and frozen parent/tree. |
| 2 Requirements | Linked repository/task/review/verification policies and four acceptance sources. |
| 3 Boundary | Exact 65-path manifest; inherited parent contents; explicit unfinished/Commit B exclusions. |
| 4 Invariants | Index-object selection, immutable bytes/verdicts, preservation, no normalization or publication. |
| 5 Preconditions/authority | A1-A7 boundaries, external destination/runtime/typing/DB/Git grants; recording-only authority above. |
| 6 Acceptance | Exact parent/tree/delta, all required checks, preserved excluded work and observed commit identity. |
| 7 Verification | Candidate-specific commands, external tooling pins, raw/policy outcomes, logs and byte inventories. |
| 8 Review/completion | Existing scoped acceptance, A5 review of admission, separate Git authority and A7 closure. |

Specification completeness is not EXECUTABLE status. Missing operation/resource
grants and unpassed gates keep execution BLOCKED without making the scope an
unbounded planning placeholder.

## Progress

- [x] Read-only audit separated accepted foundation, unfinished work and evidence.
- [x] Chat specification froze all 65 path/blob rows, parent/tree and index/tool pins.
- [x] Record this standalone task with the unchanged manifest and pins.
- [ ] A1 fresh execution-time identity/preservation baseline.
- [ ] A2 byte-exact materialization.
- [ ] A3 candidate governance/whitespace admission.
- [ ] A4 authorized candidate verification.
- [ ] A5 final admission assessment.
- [ ] A6 separately authorized local commit.
- [ ] A7 post-commit preservation and closure.

## Surprises & Discoveries

The candidate tree is the older 194-file index, not the accepted GOV-ISO
461-file verification tree 271b537328894fddc3f99700716b94030f3bbe77.
Its runner lacks the later exact-mode interface. Copying current tools into the
candidate would change the selected commit. The separate materialization/admission
route must retain this distinction.

The preceding audit found ordinary whitespace defects among newer untracked
execution evidence. Those files are excluded from Commit A; their packaging is
a separate scope, not a reason to change this manifest or historical evidence.

A prior typing review's context subject tests/unit/test_review_snapshot.py differs
from its old snapshot, but the later accepted GOV-RB r02 covers the current
selected version. This does not extend typing acceptance to unrelated changes.

## Decision Log

2026-10-23: preserve the already agreed COMMIT-A selection and all frozen pins.
Expand the recovery abbreviation into full manifest rows for machine comparison.
Record this specification separately from the selected commit and retain only a
narrow live handoff. Do not edit accepted source, review records, archives,
recovery copies, index or existing task state.

2026-10-23: keep specification readiness, task execution, verification, human
acceptance and local Git authority separate. No A2-A7 execution under recording.

## Verification Results

Recording preflight: governance integrity PASS / exit 0, 23 bindings, the same
five legacy/supplemental compatibility warnings. Git identity and manifest
comparison PASS: 65 selected rows and the frozen digest; raw/logical index,
HEAD and all 1,365 pre-recording files match the preceding read-only audit.

Historical chat planning inspected accepted code/test context against index.
RB, WS and PUB-001 matched; the TYP context exception is explained above.
This is prior inspection, not a fresh application test run during recording.

Post-recording documentation checks executed on 2026-10-23 (Asia/Bangkok):

- Governance checker PASS / exit 0: 23 bindings, the same five compatibility
  warnings, after the main plan/handoff recording and before this QA summary.
- Stdlib manifest/document/preservation assertions PASS: all 65 rows equal the
  selected index entries; full serialization matches the frozen manifest digest;
  UTF-8/LF, balanced fences and all ten local links/anchors are valid.
- Preservation PASS: 1,364 existing files other than docs/current.md retain the
  aggregate above. Removing only the inserted handoff recovers docs/current.md's
  original raw hash. HEAD, branch, raw/logical index and staged patch are unchanged.
  The only new file is this plan; no existing evidence is edited.
- Scoped git diff --check for docs/current.md PASS / exit 0. New-plan
  git diff --no-index --check against NUL has zero diagnostics / exit 1 (file
  addition, not whitespace failure). Initial draft QA detected one extra EOF
  blank line; it was corrected only in this new plan and the check then passed.
- This QA summary is followed by a final manifest, document and preservation
  recheck; it does not change the selected candidate or any governance binding.

Candidate admission/application verification A2-A7 are NOT RUN.
No full runner, pytest, mypy, DB/Docker or permission/environment change is
included in documentation QA.

## Outcomes & Retrospective

The specification is durably discoverable without chat history. The frozen
manifest is the Commit A boundary; this new task document is not an additional
selected path. No accepted task is reopened or advanced by the recording.

Next action: review the recorded specification and resolve exact execution/resource
authority before A2-A5. Explicit local Git authority remains separate for A6.
Do not stage this plan or its live handoff into Commit A. SECURITY HOLD ACTIVE;
no stage/unstage, commit or push is authorized or performed by this recording.
