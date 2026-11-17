# ExecPlan — WP-4.2B-02 ArtifactStore S2

2026-11-07 (Asia/Bangkok). Plan and proposed mapping for Category W only.
Read the [Work Package spec](../work-packages/product-4.2b/WP-4.2B-02.md),
[taskboard ledger](checkpoint-4.2b-tasks.md#wp-42b-02--s2-planning-and-conditional-implementation-grant--received-2026-11-07),
[accepted M3-001 decomposition](checkpoint-4.2b.md#m3-001--artifactstore-implementation-plan-planning-only)
and [P1–P4 protocol](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary).

## WP-4.2B-02 S2 human acceptance — 2026-11-08

**M3-004 DONE. WP-4.2B-02 ACCEPTED and closed for Category W/offline.**
The [maintainer decision](checkpoint-4.2b-tasks.md#wp-42b-02-s2-human-acceptance--received-2026-11-08) accepts
[Antigravity review wp-4.2b-02-impl-2026-11-08-r02](../reviews/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.md),
**PASS WITH NON-BLOCKING NOTES**, and NOTE-IMPL-01–04 for the
[ten pinned review subjects](../review-snapshots/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.json).
The reviewed handoff and plan below are retained as execution history.

- [x] Verify the r02 record, archive, four notes and all ten live subject bytes
  against the recording handoff before closure edits.
- [x] Verify the ordered receipt chain and pinned draft for isolated Draft QA
  PASS/0, standard Capture PASS/0 and recording Final Governance PASS/0.
- [x] Record the maintainer's acceptance and close the admitted S2 task.

The r02 record SHA-256 is 09cc35c451ae457c240188fa4d3a1e70adb4c3f8c89a55389c53c77b9633d2fa.
The archive SHA-256 is e1f80eff8a2f096816d45319dfcf95f9e92a3afa89951572f0016754c3301d9f.
The r01 record, original archive, preimage, transcript, Draft QA failure and
recovery journal retain their verified bytes. The three implementation and
test paths retain their reviewed bytes. The seven closure documents now record
the human decision. The immutable archive retains their reviewed versions.

The acceptance baseline, closure Governance output and byte-preservation
postflight are retained in Codex task workspace
01a1b670-365b-7013-9f47-32ea7ed2bdc9, wp02-impl-r02-acceptance/.
The original recovery and recording journal remains in wp02-impl-r02/.
This closes synthetic Windows/offline evidence only. Gates B/C are unsatisfied.
Product M3 remains NOT APPROVED, S3–S8 remain unauthorized and SECURITY HOLD ACTIVE.

## Human adoption and execution status

The [2026-11-07 human decision](checkpoint-4.2b-tasks.md#wp-42b-02-human-adoption--received-2026-11-07)
adopts the archived plan and task mapping under the independent verdict
**PASS WITH NON-BLOCKING NOTES** and all four notes. The reviewed plan below is
historical where it lists adoption as pending. The new execution status is
recorded in this section and the taskboard.

- [x] Bind adoption to the independent plan review, archive and seven live files.
- [x] Record the adopted M3-004 mapping with sole predecessor M3-003.
- [x] Complete P1 admission and record selection before editing code or tests.
- [x] Implement and verify the admitted S2 task.
- [x] Stop at the consolidated implementation review boundary.

The accepted notes preserve the Category W limits and Gates B/C, isolate S2
from the S1 module, use verified in-repo dependencies under NOTE-WP02-03,
and keep the implementation gate separate from plan review. No additional
external report has been supplied and none is needed for this admission.

### P1 recovery and admission — 2026-11-07

The maintainer granted a one-time exception for the exact r01 review record.
Before the write, the private recovery journal preserved the record preimage,
unchanged snapshot, prior P1 failure, approved manifest and SHA-256 manifest.
The official archive validator authenticated the same seven subjects with the
in-memory record minus one EOF LF. The only write to evidence restored the
15,392-byte record pinned by the original snapshot. The snapshot, S1, three
frozen sections, remaining inputs, HEAD and index were preserved.

The re-run of python -B scripts/check_agent_state.py --json returned PASS / 0
with 64 snapshots, five historical warnings and zero errors. r01 resolved
from its archive. The original FAIL / 1 and preimage remain retained. Evidence
is in the Codex task workspace 01a1b670-365b-7013-9f47-32ea7ed2bdc9,
wp-4.2b-02-s2/recovery-r01/ (SHA256SUMS.txt, recovery-receipt.json and governance
output), with p1-admission.json in its parent.

**P1 PASS.** Reconciled all eight approved DoR elements, M3-003 S1 DONE and
M3-001/M1-004/Q2-003 DONE, the reviewed record, the approved scope and notes,
and the surviving implementation grant. The installed Windows toolchain and
candidate input limit support the exact offline route. One serial lane admits
M3-004 only. The first change is the private eligibility predicate. The
second connects it to the synthetic callbacks. Stop after verification at
the consolidated Independent Review boundary. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

### Implementation impact delta

The eligibility predicate and immutable synthetic inputs are isolated in the
approved private sibling. There are no call sites in production code and no
change to the pinned S1 module or its read-only tests. The next edit adds only
the two in-memory callbacks after eligibility. This preserves the P0 boundary,
the accepted exception behavior, and Dataset/Workflow ownership. The affected
offline checks remain the four approved pytest modules plus lint, format and
strict typing for the three S2 paths.

### Implementation verification and review handoff

**READY_FOR_REVIEW.** The private S2 module implements immutable synthetic
target/evidence inputs, fail-closed P0 validation and the two ordered callbacks.
Matching inputs return None. A callback exception or interruption propagates
without retry or a later call. The new code has no production callers. There
is no change to S1 or to official completion, platform or storage behavior.

| Required check | Executed result |
| --- | --- |
| Four approved pytest modules in Windows PowerShell 5.1, plugin autoload disabled and cache provider off | PASS / 0. 199 passed, comprising 9 S2 tests with the fault and input matrices, 183 S1 unit tests and 7 protected architecture tests. |
| Ruff check and Ruff format --check, both --no-cache on the three S2 paths | PASS / 0 for each. No lint findings and three files formatted. |
| Project-strict mypy with --config-file pyproject.toml --follow-imports=skip --no-incremental and a fresh regular cache directory on the three S2 paths | PASS / 0. No issues in three source files. |
| Cached and worktree immutable-evidence whitespace policies | PASS / 0 on the standalone candidate with unchanged limits. The receipts preserve each raw Git exit and finding count. |
| Governance on the same candidate and exact-content postflight | PASS / 0. Candidate and canonical review subject bytes match. HEAD, raw index, Git config, S1 pins and frozen sections preserved. |
| Standard full runner, integration tests, DB/Alembic, Linux and filesystem qualification | SKIPPED by the adopted Category W scope. |

Platform tests cover every affirmative predicate, non-ext4 or absent filesystem,
identity/generation mismatch, absent target/evidence, immutability and the import
and I/O boundary. Protocol tests cover the exact successful transcript and
faults after each callback starts, including interruption and possible lost
result. No fixture accesses the configured artifact root.

The initial scoped run returned pytest FAIL / 1 (255 passed, import guard
intercepted pytest's own inspect import during setup), Ruff lint and format
FAIL / 1, and mypy FAIL / 1. The test installs the guard last and uses typed
loops to exercise the same cases without untyped pytest decorators under
follow-imports=skip. The first green test run hit a PowerShell 5.1 hash-receipt
wrapper failure. Passing the explicit file array to Get-FileHash resolved it.
The final run re-executed all four product checks and retained the failure logs.

In the Codex task workspace 01a1b670-365b-7013-9f47-32ea7ed2bdc9, under
wp-4.2b-02-s2/, verified-checks.json binds the Windows commands and three
tested paths. candidate-input.json lists admitted modes, byte hashes and
excluded unrelated untracked evidence. Candidate receipts and
candidate-postflight.json bind the gated handoff to the same code and docs.
The candidate held the proposed handoff bytes before the canonical taskboard
was advanced. canonical-review-handoff.json records the exact matching
ten-file implementation subject. The r01 recovery evidence is separate.

Next action is one read-only Antigravity Independent Review of WP-4.2B-02
and M3-004. Review recording and human implementation acceptance are separate
operations. S1 stays DONE, M3-002 stays TODO, Product M3 stays NOT APPROVED,
Gates B/C remain unsatisfied and SECURITY HOLD ACTIVE.

### P1 admission stop — 2026-11-07

**BLOCKED before implementation.** Human plan and mapping adoption is recorded.
The conditional implementation grant remains inactive. M3-004 transitioned from
TODO to BLOCKED without selection. No candidate materialization, S2 source/test
edits, or S2 verification attempts occurred.

| P1 item | Observed result |
| --- | --- |
| Human scope and eight DoR items | Reviewed and adopted. One serial Category W task with a consolidated implementation review stop. |
| Canonical dependencies | S1 DONE; accepted M3-001 and Q2 Gate A; verified in-repo evidence under NOTE-WP02-03. Gates B/C still unsatisfied for real publication. |
| Git and plan subject | All seven plan subjects matched the r01 manifest before adoption overlays. HEAD ed130e05f63c0e278f1f022c5aa1ae82c274adda, tree 0cea99b0829190bfff2f9a30ec3ea7fa696de586, empty staged diff and index SHA-256 8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96. S1 pins and three frozen sections matched. |
| Offline resource preflight | Windows PowerShell 5.1.26100.9818, Python 3.12.10, pytest 9.1.1, Ruff 0.16.10 and mypy 2.4.0 present. Projected candidate 257,009,992 bytes within 256 MiB; mixed checkout 318,012,520 bytes. No candidate created. |
| Governance integrity | FAIL / 1, 63 resolved snapshots, 5 historical warnings and one REVIEW_BINDING error on wp-4.2b-02-plan-2026-11-07-r01: archive record binding mismatch. |

The [live record](../reviews/WP-4.2B-02/wp-4.2b-02-plan-2026-11-07-r01.md)
is 15,393 bytes with SHA-256
6565378449cfeb5afbccc8730c554859a08b5c9b4ec80619428c12be40a4770f.
The [archive](../review-snapshots/WP-4.2B-02/wp-4.2b-02-plan-2026-11-07-r01.json)
pins 15,392 bytes and SHA-256
f01b24d49170aa229a9927cd3ca315645f432087ea955fae7f2eb88a814b9327.
A one-byte EOF LF removal in memory exactly reproduced the pinned identity.
The record and archive are untouched. The historical recording PASS in r01
cannot clear this current error. This is a P2 fail-closed integrity stop.
[Review storage](../reviews/README.md#binding-schema-v2-and-durable-archives)
requires separate authority for recovery. The next action requires an explicit,
bounded human disposition for preserving the current preimage and restoring
the exact captured record under an exception, then governance PASS and fresh
P1 admission. The existing adoption remains recorded. No implementation review,
Product M3 approval or Git authority follows.

## Objective and dependencies

Make the P0 eligibility rule and its order relative to the next operation
testable on Windows with synthetic evidence and in-memory callbacks. Keep the
seam private and disconnected from all production entry points. `M3-003` S1 is
DONE with [accepted Antigravity evidence](../reviews/4.2b-M3-003-S1/m3-003-s1-2026-11-07-r01.md).
M3-001, M1-004 and Q2-003 are DONE. Gate A is conditional. Gates B/C remain
unsatisfied for actual publication. The accepted decomposition permits Category W
S2 before B/C. No live target is selected by this package.

The local dependency basis is the canonical S1 closure and the accepted M3-001
dependency graph. The human instruction also references a latest dependency
report without providing its path or text. No separately identified S2 report
was found in the linked taskboard, plan, handoff or S1 review. Reconcile any
additional report conditions at plan admission before enabling code.

## Baseline and impact analysis

- `main` at `ed130e05f63c0e278f1f022c5aa1ae82c274adda`, tree
  `0cea99b0829190bfff2f9a30ec3ea7fa696de586`, cached diff empty. Raw index SHA-256
  `8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96`.
  Five tracked documentation overlays and 1,120 untracked paths predate this
  work. Preserve unrelated overlays and untracked paths. Use additive navigation
  and ledger sections. Refresh the taskboard/ExecPlan hash binding in the derived
  pointer after the authorized ledger addition.
- The S1 source and read-only tests match the reviewed hashes. The S1 unit
  test pins the module's top-level imports and symbols. A private sibling
  implements only S2, avoiding a change to the accepted S1 subject or tests.
- Dataset owns official artifact evidence. Workflow owns authorization,
  transitions and the caller transaction. The proposed private seam supplies
  neither a lifecycle outcome nor a persistence call. Domain/Plugin DTOs,
  exact Q1 and version pins, P0–P16, C1–C4, accepted ADRs, and M1/M2 contracts
  retain their current boundaries. There is no schema, migration, data write,
  rollback, cleanup, or retry of an ambiguous operation.
- The earlier registry outline called S2 path canonicalization. The accepted
  M3-001 decomposition and the S1 WP's discrepancy note establish the offline
  scope here. The draft mapping leaves all existing task IDs and dependencies
  in place. The S1 closure stop applied to the S1 grant. This grant is conditional
  on S2's own review, mapping adoption and admission.

## Proposed private contract

For review and adoption. Model one synthetic P0 evaluation with typed,
immutable in-memory values. Use an expected identity supplied separately from
observations, with opaque profile, root and mount labels and a current observation
generation supplied by the fixture. Compare all four exactly. Require the current
generation to match the evidence generation. A change to profile, root, mount,
or generation invalidates the prior fixture. No clock, TTL, configuration,
qualification store or runtime evidence transport is selected for S4.

| Required synthetic input | C2 trace and rejection |
| --- | --- |
| Expected synthetic target plus observed native Linux and ext4 | C2-01/02. Reject absent evidence, unsupported platform or filesystem, virtualized or unknown host, or mismatching target identity. These are modeled inputs independent of the Windows test host. |
| Present mount-ID mask, unambiguous mount record, matching root and mount, same-mount constraint | C2-02/04/05/07. Reject absent mask, absent or ambiguous record, root/target mismatch or mount disagreement. A filesystem label alone is insufficient. |
| Explicit affirmative synthetic facts for effective journal/options, root/ancestor baseline, descriptor ownership/type/access, namespace stability, storage flush chain, cooperative writers, required APIs/sync, health and identified current qualification | C2-03–12. Reject each missing or non-affirmative fact independently, including contradictory or stale observations. The positive fixture supplies assumptions for this exercise only. |

The private function raises a sanitized `_UnsupportedPublicationPlatform`
for eligibility failures. It validates all supplied facts before invoking any
callback. On a fully matching synthetic input it calls a test-supplied retained
root recheck, then a test-supplied next-step marker, each at most once and in
that order. Callbacks have no defaults and return `None` or raise. A fault or
interruption propagates and terminates the sequence. The function returns `None`
on synthetic success. No native adapter, loader, backend, operation engine,
hashing, runtime profile or publication descriptor is added. The marker models
the boundary between P0 and later work. It performs no P1–P16 behavior.

## Gate map and continuation

| Boundary | Admission evidence and decision |
| --- | --- |
| Planning and documentation QA | Authorized now. Deliver the spec, prospective M3-004 mapping and this ExecPlan. Resolve all eight specification elements and preserve S1 and other existing subjects. |
| Independent plan review | Antigravity reviews the combined planning subject, including the private freshness/input proposal, path boundary, verification route, mapping and report reconciliation. M3-001 §§J–L require scoped review of the open evidence decision and approved mapping before code. Any blocking finding prevents adoption of that subject. |
| Human Gate for the plan and mapping | Obtain a human decision adopting the exact reviewed plan, mapping and constraints. The current conditional grant does not adopt this draft. Stop at this gate until that decision is recorded. |
| P1 execution admission | Reconcile Git and exact accepted plan/mapping, upstream evidence, dependency report conditions, DoR, surviving scope and test resources. Register the approved M3-004 once with predecessor M3-003 before implementation. Stop on any conflict or unmet prerequisite. |
| S2 implementation and verification | One atomic task, one serial lane. Implement eligibility, then connect only the synthetic sequencing seam, then run affected checks. Record an impact delta before moving from predicates to seam. Fix ordinary in-scope failures and rerun affected checks under the grant. |
| Consolidated implementation review | After every mandatory offline check passes, stop at `READY_FOR_REVIEW`. Bind S2 requirements, three source/test paths, relevant plan and evidence to a single review subject. Antigravity reviews the package and its sole task together. No intermediate implementation review is deferred by this grouping. |
| Human acceptance and Git | Implementation acceptance is a separate human gate after independent review. Git recording is separately gated. Product M3 remains NOT APPROVED and SECURITY HOLD ACTIVE. No transition to S3–S8. |

The 2026-11-07 instruction covers ordinary in-scope corrections and offline
reruns after admission, including an isolated candidate when needed. Keep the
failed command and explain each correction or changed input. A fail-closed
integrity guard, candidate drift, uncertain side effect, or unresolved required
check stops dependent work. No automatic retry, environmental workaround,
destructive recovery, or bypass lane applies to those cases.

## Verification

### Plan-only checks

Run UTF-8/LF/whitespace and new local-link/anchor checks, exact frozen-section and
S1 hash comparisons, `git diff --check`, `git diff --cached --check`, and
`python -B scripts/check_agent_state.py`. Compare Git HEAD, raw index and actual
changed path scope against startup. Record actual results below.

### Post-admission S2 checks

The proposed scoped runner route is Windows PowerShell 5.1 with the existing
Python 3.12 environment, no sync or install. Inspect the admitted fixture/import
graph and pytest config before running the exact node files. The new tests use
synthetic memory-only inputs. S1 and architecture tests read repository source
as test input. They perform no storage probe. Disable pytest plugin autoload for
these targeted files. `$s2MypyCache` is a fresh ordinary directory outside the
candidate tree in the authorized QA area. Use a separate unused bytecode namespace
for candidate runs and disable bytecode writes.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$s2Files = @('src/ai_lifecycle/infrastructure/_artifact_store_offline.py', 'tests/unit/test_artifact_store_platform.py', 'tests/unit/test_artifact_store_protocol.py')
& .\.venv\Scripts\python.exe -B -m pytest tests/unit/test_artifact_store_platform.py tests/unit/test_artifact_store_protocol.py tests/unit/test_artifact_store_references.py tests/architecture/test_import_boundaries.py -p no:cacheprovider -q --tb=short
& .\.venv\Scripts\python.exe -B -m ruff check --no-cache @s2Files
& .\.venv\Scripts\python.exe -B -m ruff format --check --no-cache @s2Files
& .\.venv\Scripts\python.exe -B -m mypy --config-file pyproject.toml --follow-imports=skip --no-incremental --cache-dir $s2MypyCache @s2Files
python -B scripts/check_git_whitespace.py --cached
python -B scripts/check_git_whitespace.py --worktree
python -B scripts/check_agent_state.py
```

Require exit 0 on all scoped commands and no required skips. Record collected
cases and actual results. The platform tests cover each input family and zero
calls on rejection. Protocol tests cover the exact successful transcript, a
fault at each callback, interruption, and no publishable return. Include an
offline import/I/O boundary assertion for the new module. Ruff and mypy cover
all three new code/test paths. The full runner, DB/Alembic, integration suite,
Linux and filesystem qualification are outside this proposed S2 route. Full
project verification, platform support and Gate B/C evidence are separate.

If the primary tree exceeds the whitespace policy's 256 MiB input cap, use a
standalone Windows candidate with private Git metadata. Preserve source HEAD,
index and config. Include the exact S2 bytes plus tracked baseline, overlays
needed by the test or checker, and live review records and their snapshots.
Declare unrelated input exclusions and all paths with mode and byte hashes.
Use unchanged admission limits, read-only Git commands, pre/postflight identity
checks, and a fresh candidate when separately allowed by the candidate contract.
No stage/commit or branch/worktree operation. Store candidate receipts outside
the candidate tree in the authorized workspace QA area. A partial scope or
unmatched byte cannot stand in for a required result.

## Progress

- [x] Resolve canonical dependencies and record the plan and proposed atomic mapping.
- [x] Verify the planning documents and hand them off for independent plan review.
- [ ] Obtain human adoption of the reviewed plan and mapping and pass P1 admission.
- [ ] Implement the admitted S2 task and verify its offline requirements.
- [ ] Stop at the implementation `READY_FOR_REVIEW` boundary.

## Surprises & Discoveries

S1's existing tests fix the exact AST surface and imports of `artifact_store.py`.
Using a private sibling avoids expanding that surface. Current Git matches the
accepted S1 source/test bytes. Historical runner/candidate results describe S1.

## Decision Log

- 2026-11-07. Record the human's conditional S2 grant. Use M3-004 as the proposed
  next atomic ID. The private sibling, synthetic evidence model and two-call
  seam are planning choices submitted for review and human adoption.

## Verification results

- Startup `python scripts/check_agent_state.py` and `python -B scripts/check_agent_state.py`
  PASS / 0, with five historical binding warnings.
- Post-edit `python -B scripts/check_agent_state.py` PASS / 0, with 63 resolved
  snapshots, five historical warnings and zero errors.
- Offline document QA via `python -B -` PASS / 0 after correcting the C2 anchor.
  Seven planning paths, eight DoR sections and 33 local links checked. All
  three reviewed S1 files and all three frozen sections matched. Original bytes
  of the five edited overlays matched after removing this plan's insertions
  and reversing its two derived pointer hashes. No staged entries and the
  original raw index SHA-256 and HEAD matched.
- `git --no-optional-locks diff --check` and `git --no-optional-locks diff --cached --check`
  PASS / 0. The budgeted candidate whitespace policy is part of future S2
  implementation QA and was not run for this draft.
- S2 product tests, Ruff, mypy, full runner, and runtime checks SKIPPED at the
  planning gate. No prior product result is carried forward.

## Outcomes & Retrospective

Planning only. No implementation effect, test retry, platform qualification or
review record. Next safe operation is independent plan review, then human
adoption of the exact spec/plan/mapping. The conditional grant may proceed only
after documented P1 admission. Resume against the actual Git and file identities.
