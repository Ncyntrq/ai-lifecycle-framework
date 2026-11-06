# GOV-EP-002 — Restore strict typing for evidence-package tests

Created 2026-10-22 (Asia/Bangkok). This standalone follow-up is the canonical
task specification and short ExecPlan for six Mypy diagnostics introduced by
the GOV-EP-001 test file and observed during GOV-ISO-001 full verification.

## State, authority and readiness

**DONE; implementation IMPLEMENTED; bounded verification PASS; independent
review PASS; human acceptance RECEIVED; completion RECORDED.** The 2026-10-22
instruction `Làm GOV-EP-002.` supplied the bounded implementation and fresh
canonical Mypy grant. The independent review found no findings, and the human
explicitly accepted GOV-EP-002 and authorized this DONE/handoff recording.
SECURITY HOLD remains ACTIVE. This is not a product checkpoint task.

The original task-creation instruction was planning-only:

> Tạo task follow-up execution-ready cho 6 lỗi Mypy trong
> `tests/unit/test_evidence_package.py` phát hiện từ full verification mới nhất.
> Không sửa code ở bước này.

It authorizes this specification and a linked additive handoff, not code changes
or verification reruns. A future instruction must authorize GOV-EP-002 repair
and a fresh canonical `uv run --no-sync mypy src migrations tests` check. The
ordinary affected offline checks below belong to that bounded repair. No full
runner, DB access or candidate rematerialization is included in this task's
implementation grant. Do not borrow the historical GOV-ISO-001 grant to bypass
its stop-on-new-defect boundary. An authorization gap is not a missing design.

Authority: [AGENTS.md](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
[task execution contract](../agent/task_execution_contract.md#definition-of-ready),
[review contract](../agent/review_contract.md) and [review storage](../reviews/README.md).
[GOV-EP-001](evidence-provenance-remediation.md) retains its accepted DONE scope;
[GOV-ISO-001](exact-candidate-isolation.md) owns subsequent integration and R02.
This follow-up does not rewrite either task's historical result or acceptance.

All eight readiness elements resolve here: objective and authority; exact change
boundary; behavioral invariants; baseline/dependencies and grant boundary;
acceptance criteria; executable verification route; independent review and closure.
No architectural decision or schema migration is needed.

## Frozen diagnosis and baseline

Source run:
[`verify-20261022T081215Z-e6124718f0f5`](../verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/result.json).
The [Mypy command record](../verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.json)
records canonical command `uv run --no-sync mypy src migrations tests`, native
exit 1. Its [raw log](../verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.log)
has SHA-256 `6cefc10d290a94a364a0674942d755c01e6eb25d0d93e0c835556c3512365aca`.
It reports six errors in one file, checking 94 source files:

| Baseline line | Declaration | Diagnostic |
| --- | --- | --- |
| 23 | `bundle` fixture return `tuple[Path, dict, dict]` | Missing type arguments for `dict` |
| 64 | `test_roundtrip_original_claims_and_create_only_extraction` | Bare `bundle: tuple` |
| 99 | `test_reject_malicious_archives` | Bare `bundle: tuple` |
| 147 | `test_manifest_cannot_redefine_originals_or_storage` | Bare `bundle: tuple` |
| 178 | `test_wrong_reference_rejected` | Bare `bundle: tuple` |
| 217 | `test_duplicate_json_and_original_checksum_corruption` | Bare `bundle: tuple` |

All diagnostics have code `[type-arg]`. The wrapper exited 2; the actual full
runner completed with exit 1 / FULL_RUNNER_FAILED. A separate JUnit testcase-name
secret-detector false positive is outside this task. It neither explains nor
invalidates this intact Mypy log. Prior Mypy PASS does not cover this test version.
GOV-EP-001 accepted 39 affected tests and scoped Ruff checks, explicitly no Mypy.

Observed canonical baseline: branch `main`, HEAD
`d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`; raw index SHA-256
`304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a`.
SHA-256 of `git diff --cached --binary --no-ext-diff` stdout bytes:
`e1aa068cca6927998373a0e986843a7cec92700f427e1b5f2c0295977a09f4c3`.
There are 65 staged paths and substantial unrelated unstaged/untracked work.
The target test is currently untracked; do not stage it or clean up other work.

| Protected input | SHA-256 before repair |
| --- | --- |
| `tests/unit/test_evidence_package.py` | `530ca8127741b86331a9f8885f3719928cb3106776534524c27c5a1a0b8186b1` |
| `pyproject.toml` | `449761dbd867ed4a51f01885b61ea46c9d7c35fdfca9e60f787c3c1847e60cfa` |

Historical selected candidate:
`.tmp/goviso-host-admin/20261022T030546Z-ea7258527a19/exact-candidate/repo`;
manifest SHA-256 `fe41540d7a13278bf21086eb9956d609512a99b895dfd7320a60b394fe34ae20`;
tree `75497628f6ceb3a071495ed433a720f5b21d95fd`.
Preserve this candidate and all historical evidence; do not edit them in place.
The updated handoff and a future test repair require fresh subject selection by
the canonical exact-candidate mechanism before subsequent GOV-ISO integration.
A conventional checkout or the old candidate cannot stand in for updated bytes.

## Change boundary and behavioral invariants

Only implementation path: `tests/unit/test_evidence_package.py`. Supporting
records may be added under `docs/verification-evidence/GOV-EP-002/`; update this
plan and a concise `docs/current.md` handoff as work progresses. Separate review
recording uses `docs/reviews/governance-GOV-EP-002/` and the repository convention.

Replace bare generics with accurate test-local types. The fixture returns the
root Path, mutable `dict[str, bytes]` payloads, and a heterogeneous manifest.
Use a shared precise bundle alias and test-local structured manifest types
(for example TypedDicts) where needed to support the existing nested mutations.
Apply the same fixture contract to all five consumers. Keep the dynamic module
loading boundary and production APIs unchanged; do not make the whole fixture
Any or use unstructured `tuple[Any, ...]` to silence checking. Exact local type
names and minimal annotations are routine implementation choices.

Preserve every test name, parametrized case, assertion, corruption operation,
expected exception and create-only extraction guard. Annotation-only repair and
necessary type declarations/imports must not change generated fixture/package
bytes or acceptance/rejection behavior. Do not add casts, ignores, exclusions,
Mypy overrides or relax strictness to hide diagnostics. Do not delete tests or
reduce their coverage. No new runtime test suite is needed for annotation changes.

Excluded: `scripts/check_evidence_package.py`, all other code, dependencies/locks,
typing configuration, whitespace policy, materializer, verification runner,
host-admin harness/secret detector, evidence packaging or migration, original
logs/checksums/reviews, and existing candidate contents. No DB/Docker/Alembic,
credential access, elevation, security setting changes, staging, commit, push,
branch/worktree changes or publication. No database recovery is applicable.

## Implementation and verification route after authorization

1. Re-run the repository startup/governance preflight and inspect Git. Confirm
   the target file/configuration/source-log pins above and current HEAD/index.
   If they differ, stop and classify drift before edits; do not silently rebind.
   Capture current HEAD, raw index, staged diff bytes, protected implementation
   hashes and candidate manifest/input identities. Check existing test fixtures
   and configuration for side effects before running tests.
2. Make only the specified typing repair in the canonical working tree. Keep
   the index intact. Inspect the diff for behavioral changes and scope expansion.
3. Under the verification skill and the new bounded grant, use the existing
   environment without dependency synchronization. From the repository root:

   ```powershell
   uv run --no-sync ruff check tests/unit/test_evidence_package.py
   uv run --no-sync ruff format --check tests/unit/test_evidence_package.py
   uv run --no-sync pytest -q --tb=short tests/unit/test_evidence_package.py
   uv run --no-sync mypy src migrations tests
   ```

   Capture each native exit immediately and retain stdout/stderr bytes in a new
   task-owned evidence directory, with command/cwd, tool versions, source hashes
   and SHA-256 inventory. Do not use PowerShell text re-encoding as raw-byte
   capture. Run sequentially; stop on an unexpected failure. Do not repeat a
   failing check unchanged or repair newly exposed out-of-scope defects.
4. Require all four commands exit 0: Ruff clean, 39 selected tests PASS with no
   skip, and the unmodified canonical Mypy command clean. Record actual file
   count (94 at diagnosis); investigate an unexplained count change instead of
   narrowing selection. A single-file Mypy check cannot replace the canonical
   gate. These offline checks require no database or full verification run.
5. Run documentation/governance QA and scoped whitespace checks for changed
   ordinary files. Record before/after HEAD/index/staging and protected-file/
   candidate preservation. Existing historical whitespace findings are not
   authority to normalize evidence. Preserve unrelated canonical work.
6. Hand off as bounded VERIFIED / independent review pending only when every
   required check and preservation check passes. Any required FAIL/SKIPPED or
   unavailable renewed Mypy authority blocks that claim. Full verification
   remains NOT RUN by this task; this is not GOVISO-R02 closure evidence.

## Acceptance and completion

- EP2-AC1: All six recorded `[type-arg]` diagnostics are resolved by accurate
  annotations in the single allowed implementation file, without suppressions.
- EP2-AC2: Test behavior and all 39 cases remain intact; scoped pytest and Ruff
  checks PASS on the identified changed bytes.
- EP2-AC3: Fresh authorized canonical Mypy PASS, with raw output/exits and subject
  hashes. Historical PASS or selected-file success is insufficient.
- EP2-AC4: HEAD/index/staging, unrelated work, historical evidence, packages and
  frozen candidate remain unchanged. New evidence identifies its own subject.
- EP2-AC5: Independent review finds no blocking issue, followed by explicit human
  acceptance and authorized completion recording in this plan/current handoff.
  Implementation, verification, review, acceptance and Git remain distinct.

DONE for GOV-EP-002 closes this bounded typing follow-up only. It does not reopen
or rewrite GOV-EP-001 acceptance, fix the JUnit detector, turn the failed run into
PASS, or close GOVISO-R02. Later authorized GOV-ISO integration must rematerialize
through `scripts/prepare_exact_candidate.py` under its current ExecPlan, bind the
new candidate/harness and satisfy its full verification and review gates.

## Human acceptance and canonical completion — 2026-10-22 (Asia/Bangkok)

The human instruction `Human acceptance: GOV-EP-002 được chấp nhận. Cập nhật
GOV-EP-002 sang DONE và handoff tương ứng.` explicitly accepts the reviewed
GOV-EP-002 result and authorizes this plan/handoff completion recording. It also
explicitly excludes commit/push and retains SECURITY HOLD ACTIVE.

Completion is bound to independent review
[`gov-ep-002-2026-10-22-r01`](../reviews/governance-GOV-EP-002/gov-ep-002-2026-10-22-r01.md):
**PASS**, no blocking or non-blocking findings. The review binds target SHA-256
`643382b34e36dc8f58ad4e9ff4a6b5bee98779a9b26fde15e25ba52e1b32f90a`,
the retained implementation evidence and preservation identities, and records
fresh review-time Ruff, 39-case pytest and canonical Mypy PASS. The governance
checker validates its durable snapshot at
`docs/review-snapshots/governance-GOV-EP-002/gov-ep-002-2026-10-22-r01.json`.

EP2-AC1 through EP2-AC5 are satisfied for this bounded typing follow-up. This
transition changes no reviewed source or evidence bytes and grants no broader
GOV-ISO integration, Git or publication authority.

## Progress

- [x] 2026-10-22: Classified six intact Mypy diagnostics; inspected target tests,
  strict configuration, accepted GOV-EP-001 scope and current Git baseline.
- [x] Created this execution-ready specification and linked planning handoff.
- [x] 2026-10-22: Received bounded implementation plus fresh canonical Mypy
  authorization through `Làm GOV-EP-002.`
- [x] 2026-10-22: Added precise test-local `TypedDict` structures and the shared
  `Bundle` alias in the sole implementation file; retained verification and
  preservation evidence under
  `docs/verification-evidence/GOV-EP-002/2026-10-22-implementation/`.
- [x] 2026-10-22: Final Ruff lint/format, 39-case pytest and canonical Mypy all
  passed on target SHA-256
  `643382b34e36dc8f58ad4e9ff4a6b5bee98779a9b26fde15e25ba52e1b32f90a`.
- [x] 2026-10-22: Independent review
  `gov-ep-002-2026-10-22-r01` recorded PASS with no findings.
- [x] 2026-10-22: Human acceptance received; GOV-EP-002 completion recorded as
  DONE. No commit/push; SECURITY HOLD remains ACTIVE.

## Surprises & Discoveries

The accepted GOV-EP-001 scope omitted Mypy; its later inclusion in full GOV-ISO
verification exposed the typing defect. This is neither candidate conversion nor
an environment blocker. Strict typing may expose follow-on errors while accurate
types are introduced; keep any repair within this file and the same typing scope,
and stop if production behavior or another file would need changes.

The first sandboxed Ruff invocation exited 2 because uv could not persist its
interpreter cache; the retained host rerun passed without a source change. Two
format-check failures identified annotation layout only and were manually repaired.
The first canonical Mypy run reduced the six baseline diagnostics to one fixture
return-inference error; explicit local annotations resolved it without a cast or
suppression. The final command checked 95 rather than 94 files because the current
working tree contains unrelated `tests/unit/test_preexecution_diagnostics.py`,
which the frozen candidate does not; no Mypy selection was narrowed.

## Decision Log

2026-10-22: Create a separate GOV-EP-002 task rather than alter accepted historical
results. Use an annotation-only boundary and the canonical Mypy command to prove
closure. Keep full-run/JUnit remediation under its own authority.

2026-10-22: Treat `Làm GOV-EP-002.` as the plan's required bounded repair and
canonical Mypy grant. Use precise test-local `TypedDict` declarations plus a
shared tuple alias; retain failed attempts and final raw outputs rather than
rewriting execution history.

2026-10-22: Accept independent review `gov-ep-002-2026-10-22-r01` (PASS, no
findings) plus the explicit human acceptance as EP2-AC5 closure evidence. Record
DONE without changing reviewed source/evidence, staging, committing or publishing.

## Outcomes & Retrospective

GOV-EP-002 is DONE. Implementation and bounded verification are complete. Startup
`python scripts/check_agent_state.py` exited 0 / PASS with existing legacy-format
and supplemental-patch warnings. Final evidence records Ruff lint exit 0, Ruff
format exit 0, 39 tests passed, and canonical Mypy exit 0 with 95 source files.
HEAD, raw index, staged diff, `pyproject.toml` and frozen candidate manifest hashes
match the pinned baseline. Independent review
`gov-ep-002-2026-10-22-r01` is PASS with no findings; explicit human acceptance
was received and completion recorded. Full runner and database checks were not
in scope. Subsequent GOV-ISO integration remains a separately authorized task and
must rematerialize the changed subject through its canonical mechanism. SECURITY
HOLD ACTIVE; no stage, commit or push.
