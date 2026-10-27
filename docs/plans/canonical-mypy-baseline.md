# GOV-TYP-001 — Restore the canonical mypy gate from baseline test errors

Created 2026-10-16 (Asia/Bangkok). This standalone maintenance plan owns the
canonical specification, state and authorization ledger for **GOV-TYP-001**.
It is separate from GOV-RB-001, AUD-02/PUB-001, AUD-03/PUB-002 and product milestones.

## Human acceptance and canonical completion — 2026-10-17 (Asia/Bangkok)

**Canonical state: DONE.** The human explicitly accepted the reviewed GOV-TYP-001
scope and authorized this completion recording:

> Tôi chấp nhận GOV-RB-001 và GOV-TYP-001 theo các review PASS hiện tại. Ghi nhận human acceptance và chuyển hai task sang DONE nếu contract cho phép. Không stage, commit hay push.

Acceptance is bound to [gov-typ-001-2026-10-16-r01](../reviews/governance-GOV-TYP-001/gov-typ-001-2026-10-16-r01.md),
verdict **PASS WITH NON-BLOCKING NOTES**. The three task implementation files
(`test_database_target_guard.py`, `test_agent_state.py` and
`test_artifact_store_references.py`) still match their reviewed hashes/sizes.
Later changes to shared `docs/current.md` and protected regression context
`test_review_snapshot.py` belong to GOV-RB-001's remediation and r02 review;
they do not extend this typing acceptance to that separate implementation.
The retained v2 archive preserves the exact original typing review snapshot.

Completion follows this plan's Review and completion contract: the canonical
mypy and standard-runner PASS reports, independent scoped checks and preservation
evidence, independent PASS without blockers, explicit human acceptance and
currently authorized canonical recording satisfy the task's gates. TYP-R01 remains
a disclosed non-blocking provenance note: retain raw output and candidate manifest
with the next separately authorized run. No raw logs, run-time manifest or skip
details are reconstructed, and no new runner, mypy or DB check is claimed here.

- [x] Bounded three-file typing repair and affected checks complete.
- [x] Canonical mypy/full verification PASS reports assessed by the independent reviewer.
- [x] Independent PASS and durable review recording finalized.
- [x] Human acceptance received and canonical DONE recorded.

This section supersedes earlier pending/blocker handoffs for GOV-TYP-001 only;
those dated entries remain historical evidence. It accepts no AUD-02/AUD-03 task,
product S1 or wider publication candidate. Git recording is pending and separately
unauthorized; no stage, commit or push. SECURITY HOLD ACTIVE.
Next action for this task: none required for completion; any Git operation needs
separate explicit authority.

## Standard runner PASS reported by maintainer — 2026-10-16

Direct human evidence and recording instruction: the standard runner outside the
sandbox passed on the current working tree; record this evidence for GOV-TYP-001
and stop at independent-review pending, with no further commands.

**IMPLEMENTED; full verification PASS (human-reported); INDEPENDENT REVIEW
PENDING.** The reported full-runner result supersedes the earlier missing-runner
verification blocker and readiness assessment for this candidate. The task can
now be handed to a fresh independent reviewer. No independent verdict, human
acceptance, DONE transition or Git authorization is inferred.

| Reported runner check | Result |
| --- | --- |
| Ruff lint | PASS |
| Ruff format | PASS |
| mypy src migrations tests | PASS; 92 source files |
| Alembic heads/current | PASS; b62f4e9a730c |
| pytest full suite | 857 passed, 3 skipped |
| Alembic check | PASS |
| git diff --check | PASS |
| git diff --cached --check | PASS |
| Overall | PASS; exit code 0 |

Execution provenance: **maintainer-reported run outside the sandbox on the current
working tree**, using a child PowerShell with `-ExecutionPolicy Bypass` at process
scope only. The maintainer reports no persistent execution-policy change. The
agent did not execute or independently observe this runner invocation.

The report does not supply the raw console log, exact execution timestamp,
run-time file manifest, DB target/environment details or the identities/reasons
of the three skipped tests. Those details are not reconstructed from older runs;
the reviewer must assess the supplied evidence and its limitations independently.
The previously recorded candidate hashes and task-only diff remain available as
implementation evidence, not a newly captured runner-time binding.

Progress: implementation and reported full verification are complete for handoff;
independent review, any separately authorized review recording, explicit human
acceptance and completion recording remain pending. Next action is a fresh
independent review of GOV-TYP-001. This authoring session remains the implementer.

This turn records evidence only. No checker, test, runner, mypy, DB, Git or other
command was executed, as instructed. Historical entries below retain their dated
claims and are superseded only for the latest verification result/readiness.
SECURITY HOLD ACTIVE; no publication authorization follows.

## Canonical mypy PASS reported by maintainer — 2026-10-16

Direct human evidence and recording instruction:

> Canonical mypy đã được chạy một lượt ngoài sandbox trên working tree hiện tại và PASS. Ghi nhận evidence này cho GOV-TYP-001. Không chạy lại mypy, runner hay DB; cho biết task đã đủ điều kiện để independent review chưa.

Provenance: **human-reported canonical mypy PASS**, one execution outside the
sandbox on the current working tree. The canonical command established by this
task is `uv run --no-sync mypy src migrations tests`. This records the
maintainer's reported result; the agent did not execute or independently observe
that run. Raw console output, numeric exit code, execution timestamp and a
run-time file manifest were not supplied and are not reconstructed here.

At recording time, Git remains main / d6733f42456e218a2ef92ae0b1a8d8aa12e0d395, with an
empty index. All three task subjects and the protected snapshot regression test
match the raw SHA-256 identities in Candidate file identities below. These are
recording-time observations, not a newly captured run-time manifest. They connect
the current test contents to the previous agent-executed pytest/Ruff evidence.

The reported PASS supersedes the historical 37-baseline-error result and the
implementation handoff's pending canonical mypy invocation for this candidate.
It supports resolution of the 37 baseline diagnostics and no remaining diagnostics
in the canonical scope, including GOV-RB-001, as reported by the maintainer.
No further mypy invocation is needed or authorized by this instruction.

**State: IMPLEMENTED; canonical mypy PASS (human-reported); full verification
BLOCKED; independent review and human acceptance pending.** Existing scoped
pytest evidence is 331 passed / 3 platform skips, exit 0; Ruff lint/format PASS.
The platform skips remain disclosed and do not prove real symlink/junction behavior.

### Independent-review readiness assessment

The task-only diff, requirements, file identities, preservation evidence and
scoped checks are available for a fresh independent reviewer. However, this
plan's Verification route and acceptance explicitly require the standard runner
for full VERIFIED/readiness. That mandatory full-verification evidence remains
absent, with separate runner/mypy and exact DB target/operation grants outstanding.
The present instruction explicitly excludes running those operations.

Therefore **the task is not yet fully ready for a passing independent review
under its current requirements**. A read-only independent inspection may begin
under a separate review instruction, but the review contract classifies missing
mandatory verification as BLOCKING; this recording neither waives that requirement
nor issues an independent verdict. The authoring session remains the implementer.

Next required gate: authorized full verification and its evidence, followed by a
fresh independent reviewer. Raw output/exit and run-time identities for the
external mypy execution remain provenance limitations for that reviewer to assess.
This instruction supplies evidence recording only, not runner/DB authority,
independent review, review-record creation, acceptance, completion or Git authority.
No mypy, standard runner or DB operation was performed in this recording turn.
Earlier handoffs below retain their original bytes as dated evidence.
SECURITY HOLD ACTIVE.

## Implementation handoff — 2026-10-16 (Asia/Bangkok)

Direct human instruction: **“Làm GOV-TYP-001.”** This supplies the implementation
and affected offline-test grant described below. The eight readiness elements are
resolved by this specification. It does not supply the separately required exact
canonical mypy invocation or runner/DB grants.

**IMPLEMENTED; canonical typing and full verification BLOCKED.** The three-file
repair is present; confirmation that all 37 diagnostics are gone awaits a fresh
authorized canonical mypy run. Independent review, human acceptance, completion
recording and Git remain pending. The original planning-only evidence below is
historical and is superseded only for this task's implementation/local-test grant.

Guard helpers, fixture arguments, fake engine/connection methods and statement
storage now have concrete annotations. The context manager returns Literal[False]
to retain its existing exception propagation. Agent-state payload helpers use
parameterized dictionaries, parse has an explicit Any return at the dynamic
checker boundary, and capsys uses CaptureFixture[str]. The artifact-reference
success test calls the None-returning validator directly, keeping the identical
arguments and UUID assertion. No additional runtime repair was needed.

Before editing, an in-memory raw-byte inventory captured 176 tracked/untracked
non-ignored paths, exact bytes of all three subjects, HEAD and index. HEAD remains
main / d6733f42456e218a2ef92ae0b1a8d8aa12e0d395. Pre-edit inventory SHA-256:
`2a5ff4415a1b9e8018ca36681f32b3fef01b3399ef4249d4fe7155f286635f86` (sorted path/hash pairs, JSON UTF-8).
Index raw-byte SHA-256: `c1e3c5917d9009136a68c2a6f525dce2281b187f2d6152a50193c0db16122ce1`.
The AUD-02 guard formatting remains the starting point, with only the task delta
below added. Existing shared-document bodies, archives, recovery copies and review
records are preserved; the derived current-stage pointer was not refreshed.
Its older publication/remediation summary is superseded by canonical task evidence.

An executed Python AST comparison passed for all three files after removing typing
metadata/imports and normalizing only the explicitly authorized redundant None
assertion. This supports preservation of test bodies, parametrization, fixture
cleanup and admission assertions; it is not a replacement for mypy or review.

### Candidate file identities

| Path | Pre-task SHA-256 | Post-task SHA-256 |
| --- | --- | --- |
| `tests/unit/test_database_target_guard.py` | `3c507b343d8af9d52899bf3978ec975db6c69fbb8717050800a51f9c3d756cc6` | `68904b8932622efb0904afe4f3548ab671017eeb9b3b2aee6a04ca7e8050ba94` |
| `tests/unit/test_agent_state.py` | `7026fbaf24a55a0e0360e38cf5cb1f5840ff01cd5d8ae2b322e0e52ec7729c04` | `7e1f5792fb77181e49d9ec795f917e3bef6876ae401223713a2996f9e5737a53` |
| `tests/unit/test_artifact_store_references.py` | `916503cb280c95e67948a110d483c9eb46fc77cabe787e5861e6aad2c8fb670f` | `53645f4dd1f28fd6e60f32f7796d4ee1bfedf2513880d86e77c78572af37d147` |

The protected regression test `tests/unit/test_review_snapshot.py` retains
SHA-256 `e234f4c0d6aa383af54a96415e1416872296a190779c2ec780a4e890cc9c97be`.

### Executed verification and remaining gates

All executions here used the existing local environment in the Windows sandbox;
no dependencies, credentials, security policy or database target were changed.

- PASS / exit 0: `python scripts/check_agent_state.py` before subject edits.
  Nine review bindings resolved, including the archived AUD-03 FAIL snapshot;
  five existing legacy/supplemental-patch warnings remain. Integrity is not approval.
- FAIL / exit 1: the exact four-file pytest command in Verification route below,
  with default temporary directory: **227 passed, 107 setup errors in 72.27s**.
  The errors report inability to create a numbered directory in the sandbox temp
  root after ten attempts; no test assertion failure was reported.
- PASS / exit 0: the same pytest command with
  `--basetemp=.pytest_cache/gov-typ-001-20261016`: **331 passed, 3 skipped in 111.27s**.
  The target was verified absent and under this repository's ignored .pytest_cache
  before execution, so no existing temporary tree was overwritten. Skips:
  `test_agent_state.py:252` (test symlink), `test_review_snapshot.py:390` (archive
  junction), and `test_review_snapshot.py:533` (archive symlink); platform creation
  was denied. These remain limitations, not GOV-RB-001 real-link evidence.
- PASS / exit 0: both specified four-file Ruff commands, `check --no-cache`
  (All checks passed!) and `format --check --no-cache` (4 files already formatted).
- PASS / exit 0: the Python AST preservation comparison described above.
- SKIPPED / BLOCKED: `uv run --no-sync mypy src migrations tests`; no new exact
  invocation grant. No typing PASS or diagnostic-count reduction is claimed.
- SKIPPED / BLOCKED: `& .\scripts\verify.ps1`, full repository/DB verification;
  separate runner/mypy and exact DB target/operation grants remain absent.

The rerun command was:

```powershell
.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-typ-001-20261016 tests/unit/test_database_target_guard.py tests/unit/test_agent_state.py tests/unit/test_artifact_store_references.py tests/unit/test_review_snapshot.py
```

### Current progress and next action

- [x] Receive implementation/local-test authority and capture preservation baseline.
- [x] Apply the three-file repair and pass permitted pytest/Ruff with stated skips.
- [ ] Obtain a fresh canonical mypy PASS under one separately authorized invocation.
- [ ] Complete remaining verification, independent review and human acceptance.

Next: obtain the exact bounded mypy grant and execute the unchanged canonical
command once in a permitted context. A denial/nonzero result must be recorded;
no retry, installation or elevation follows automatically. Standard runner/DB,
independent review/recording, acceptance, completion and Git remain separate gates.
GOV-RB-001 and AUD-02/AUD-03 retain their own states; PUB002-R01 stays open.
SECURITY HOLD ACTIVE; no staging, commit or publication occurred.

Surprises & Discoveries: default pytest temp setup failed in this sandbox; an
unused repository-local ignored temp directory allowed the same test scope to run.
Decision Log: use the permitted local-test grant and keep canonical mypy scope,
configuration and invocation limits unchanged. Outcomes & Retrospective: the
specified minimal repair is implemented with partial verification; restoration of
the canonical typing gate is still unverified and task completion is pending.


### Task-only diff for independent review

This zero-context unified diff is against the captured pre-task working bytes,
not HEAD. The three files retain their pre-existing line-ending convention.
It is implementation evidence, not an independent review record.

```diff
--- pre-task/tests/unit/test_database_target_guard.py
+++ GOV-TYP-001/tests/unit/test_database_target_guard.py
@@ -7,0 +8 @@
+from collections.abc import Iterator
@@ -10 +11,2 @@
-from types import SimpleNamespace
+from types import ModuleType, SimpleNamespace
+from typing import Literal
@@ -14 +16 @@
-from sqlalchemy.engine import make_url
+from sqlalchemy.engine import URL, make_url
@@ -20 +22 @@
-def load_module(name: str, path: Path):
+def load_module(name: str, path: Path) -> ModuleType:
@@ -49 +51 @@
-def isolated_environment(monkeypatch):
+def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[Mock]:
@@ -116 +118 @@
-def test_rejects_unsafe_configuration_before_engine_access(key, value):
+def test_rejects_unsafe_configuration_before_engine_access(key: str, value: str | None) -> None:
@@ -127 +129 @@
-def test_explicit_approved_configuration_passes_without_connection(migration):
+def test_explicit_approved_configuration_passes_without_connection(migration: bool) -> None:
@@ -137 +139 @@
-def test_disposable_target_still_requires_both_existing_proofs(missing):
+def test_disposable_target_still_requires_both_existing_proofs(missing: str) -> None:
@@ -170 +172,3 @@
-def test_independent_gateway_cannot_bypass_missing_target(monkeypatch, filename, entry):
+def test_independent_gateway_cannot_bypass_missing_target(
+    monkeypatch: pytest.MonkeyPatch, filename: str, entry: str
+) -> None:
@@ -182 +186 @@
-    def __init__(self, engine):
+    def __init__(self, engine: "FakeEngine") -> None:
@@ -185 +189 @@
-    def __enter__(self):
+    def __enter__(self) -> "FakeConnection":
@@ -188 +192 @@
-    def __exit__(self, *args):
+    def __exit__(self, *args: object) -> Literal[False]:
@@ -191 +195 @@
-    def begin(self):
+    def begin(self) -> "FakeConnection":
@@ -194 +198 @@
-    def exec_driver_sql(self, sql):
+    def exec_driver_sql(self, sql: str) -> None:
@@ -198 +202 @@
-    def execute(self, sql):
+    def execute(self, sql: object) -> SimpleNamespace:
@@ -208 +212 @@
-    def __init__(self, url):
+    def __init__(self, url: URL) -> None:
@@ -212 +216 @@
-        self.statements = []
+        self.statements: list[str] = []
@@ -216 +220 @@
-    def connect(self):
+    def connect(self) -> FakeConnection:
@@ -220 +224 @@
-    def dispose(self):
+    def dispose(self) -> None:
@@ -224 +228 @@
-def reconcile_settings(monkeypatch):
+def reconcile_settings(monkeypatch: pytest.MonkeyPatch) -> URL:
@@ -233 +237,3 @@
-def test_admitted_engine_is_verified_read_only_before_return(monkeypatch, factory):
+def test_admitted_engine_is_verified_read_only_before_return(
+    monkeypatch: pytest.MonkeyPatch, factory: str
+) -> None:
@@ -244 +250 @@
-def test_cached_settings_mismatch_rejected_before_factory(monkeypatch):
+def test_cached_settings_mismatch_rejected_before_factory(monkeypatch: pytest.MonkeyPatch) -> None:
@@ -257 +263,3 @@
-def test_actual_server_or_engine_mismatch_never_returns_engine(monkeypatch, mismatch):
+def test_actual_server_or_engine_mismatch_never_returns_engine(
+    monkeypatch: pytest.MonkeyPatch, mismatch: str
+) -> None:
@@ -278 +286,3 @@
-def test_disposable_engine_preserves_independent_revision_proof(monkeypatch):
+def test_disposable_engine_preserves_independent_revision_proof(
+    monkeypatch: pytest.MonkeyPatch,
+) -> None:
@@ -289 +299 @@
-def test_rejection_does_not_expose_authentication_material(monkeypatch):
+def test_rejection_does_not_expose_authentication_material(monkeypatch: pytest.MonkeyPatch) -> None:
@@ -299 +309 @@
-def test_all_integration_engine_imports_use_guarded_gateways():
+def test_all_integration_engine_imports_use_guarded_gateways() -> None:
@@ -318 +328,3 @@
-def test_direct_pytest_admission_rejects_before_fixture_or_body(monkeypatch):
+def test_direct_pytest_admission_rejects_before_fixture_or_body(
+    monkeypatch: pytest.MonkeyPatch,
+) -> None:

--- pre-task/tests/unit/test_agent_state.py
+++ GOV-TYP-001/tests/unit/test_agent_state.py
@@ -10,0 +11 @@
+from typing import Any
@@ -76 +77 @@
-def block(name: str, data: dict) -> str:
+def block(name: str, data: dict[str, Any]) -> str:
@@ -80 +81 @@
-def stage_data(root: Path) -> dict:
+def stage_data(root: Path) -> dict[str, Any]:
@@ -88 +89 @@
-def review_data(base: str, data: bytes = b"reviewed\r\n") -> dict:
+def review_data(base: str, data: bytes = b"reviewed\r\n") -> dict[str, Any]:
@@ -106 +107 @@
-def parse(root: Path, data: dict):
+def parse(root: Path, data: dict[str, Any]) -> Any:
@@ -409 +410 @@
-    capsys: pytest.CaptureFixture,
+    capsys: pytest.CaptureFixture[str],

--- pre-task/tests/unit/test_artifact_store_references.py
+++ GOV-TYP-001/tests/unit/test_artifact_store_references.py
@@ -33,9 +33,6 @@
-    assert (
-        _require_artifact_reference(
-            reference,
-            expected_reference=reference,
-            workflow_id=WORKFLOW_ID,
-            operation_id=OPERATION_ID,
-            artifact_id=ARTIFACT_ID,
-        )
-        is None
+    _require_artifact_reference(
+        reference,
+        expected_reference=reference,
+        workflow_id=WORKFLOW_ID,
+        operation_id=OPERATION_ID,
+        artifact_id=ARTIFACT_ID,
```

## Original planning specification and evidence

The following text is the preserved planning-time record. The implementation
handoff above owns the latest execution evidence and next action.

## Authorization, state and next operation

Direct human instruction:

> Canonical mypy ngoài sandbox vừa chạy lại: 37 errors trong 3 file, tất cả là baseline tại HEAD; không còn diagnostic của GOV-RB-001.
>
> Ghi nhận evidence này cho GOV-RB-001 và tạo một task execution-ready riêng để khôi phục canonical mypy gate, đồng thời bảo toàn toàn bộ AUD-02/AUD-03/GOV-RB-001 hiện tại. Chưa triển khai, không chạy thêm verification.

**PENDING; specification complete; implementation NOT STARTED.** This instruction
authorizes evidence recording and task specification only. No verification is
executed in this recording turn, including the governance checker or document QA.
All eight Definition-of-Ready elements are resolved below. Execution-ready means
fully specified; under the task execution contract, implementation is still
BLOCKED for lack of a future implementation grant, and verification has its own
resource/invocation gates. No task is selected for execution by this document.

Next: an explicit GOV-TYP-001 implementation instruction can authorize the three
test paths, additive evidence updates and affected offline pytest/Ruff below.
Canonical mypy requires a new explicit bounded invocation grant in a permitted
execution context; the human-reported run is historical evidence, not a reusable
grant. Standard runner/DB, independent review, acceptance and Git remain separate.

## Objective and authoritative requirements

Remove the 37 identified baseline test diagnostics so that the unchanged command
`uv run --no-sync mypy src migrations tests` can complete with exit 0 on the
preserved combined candidate. Do not hide errors by reducing its scope.

Authority: [AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
[task execution contract](../agent/task_execution_contract.md#definition-of-ready),
[review contract](../agent/review_contract.md), existing strict settings in
[pyproject.toml](../../pyproject.toml), and the command in
[verify.ps1](../../scripts/verify.ps1). The
[GOV-RB-001 follow-up evidence](review-binding-durability.md#canonical-mypy-follow-up-and-baseline-handoff--2026-10-16)
records the motivating result. The
[publication taskboard](publication-remediation-tasks.md) continues to own AUD-02,
AUD-03 and PUB-V01; their grants and states are not transferred to this task.

| Readiness element | Resolved by |
| --- | --- |
| 1. Objective | Restore the unchanged canonical mypy gate above |
| 2. Requirements | Linked policies, strict configuration, runner and evidence |
| 3. Scope/exclusions | Exact three test paths and preservation boundary below |
| 4. Invariants | Minimal repair and required behavior below |
| 5. Preconditions/authority | Ledger, preservation preflight and separate verification grants |
| 6. Acceptance | Observable criteria below |
| 7. Verification | Commands, expected results and permission limits below |
| 8. Review/completion | Independent review, human acceptance and closure below |

## Baseline, ownership and preservation boundary

Recording-time Git inspection: HEAD/main at
`d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`, empty index and mixed uncommitted
AUD-02/AUD-03/GOV-RB-001 work. Do not reconstruct a clean HEAD checkout for editing.
The previous read-only 39-diagnostic analysis compared each position against
HEAD and current diff: 2 belonged to GOV-RB-001, 37 to HEAD, 0 were caused by
another task's dirty changes. The latest human report confirms only those 37
remain. The latest raw output, exit code and exact run-time snapshot hashes were
not supplied; do not invent them or label this an agent-executed verification.

| Subject under tests/unit/ | Baseline errors | Cause and prior source comparison |
| --- | ---: | --- |
| test_database_target_guard.py | 30 | 23 no-untyped-def and 7 no-untyped-call; AUD-02 changes formatting only, with identical AST to HEAD in the prior analysis |
| test_agent_state.py | 6 | 5 type-arg and 1 no-untyped-def; file unchanged from HEAD in the prior analysis |
| test_artifact_store_references.py | 1 | func-returns-value at line 34; test and artifact_store implementation unchanged from HEAD |

Diagnostic locations before this task's edits: guard lines 20, 49, 116, 127, 137,
170, 182, 185, 188, 191, 194, 198, 208, 216, 218, 220, 224, 233, 234, 235, 244,
257, 258, 259, 278, 281, 282, 289, 299, 318; agent-state lines 76, 80, 88,
106 (two errors), 409; artifact-reference line 34. Use symbols and actual diffs
when line numbers move. Preserve this diagnosis as history, not a fresh HEAD run.

Before future subject edits, inspect status, staged/unstaged diffs, canonical
evidence and the offline checker under the new grant. Capture an in-memory
raw-byte inventory of tracked/untracked files and HEAD/index identities, plus
exact pre-edit bytes of the three allowed files. Retain a before/after task-only
diff for review; do not rely solely on diff against HEAD for the dirty guard file.
If relevant contents have drifted, reconcile ownership before editing. A checker
failure blocks reliance on derived state; inspect canonical evidence rather than
refreshing a binding or overwriting an immutable record.

Allowed implementation subjects, exclusively:

- `tests/unit/test_database_target_guard.py`
- `tests/unit/test_agent_state.py`
- `tests/unit/test_artifact_store_references.py`

Supporting writes: progress/evidence in this plan, additive GOV-RB-001 dependency
evidence in its plan, and a bounded additive `docs/current.md` handoff.

Preserve AUD-02's current formatting/import changes in the guard file while
adding only this task's typing repair on top. Other AUD-02 integration tests,
all AUD-03 source/tests, GOV-RB-001 checker/capture tooling and its new snapshot
test, documentation conventions, recovery copies, archives and immutable reviews
are protected. Existing shared-document bodies must remain intact. Specifically,
retain GOV-RB-001's corrected helper import and both annotations in
`test_review_snapshot.py`; use that test as regression coverage without editing it.

No production source, integration test, schema/migration, dependency/lock,
configuration, runner, CI or package-layout change. No blanket formatting,
ignore/exclude/disable-error-code changes, broad Any casts to suppress failures,
reset/stash/discard, index mutation, branch/worktree creation, remote/publication,
security-policy change, installation or elevation. SECURITY HOLD remains ACTIVE.
Migration and data recovery are not applicable to this test-only task.

## Minimal repair and required behavior

1. Guard tests: type existing helpers, pytest fixtures/test parameters and fake
   engine/connection methods. Use concrete types such as ModuleType, URL,
   pytest.MonkeyPatch, Mock and Iterator[Mock] for the yielding fixture where
   appropriate; annotate fake state containers when needed. Keep Any confined to
   genuine dynamic module/mock boundaries. Preserve fixture yield/cleanup,
   parametrization, environment isolation, mocked engine/settings factories,
   all assertions, and rejection before any real connection or integration body.
   Existing no-untyped-call errors should resolve through typed callees.
2. Agent-state tests: supply dictionary type arguments, parse's return annotation
   and CaptureFixture[str]. The importlib-loaded checker has dynamic attributes;
   an explicit Any at that boundary is acceptable. Do not change module identity,
   loader behavior, evidence payloads, synthetic Git fixtures or assertions.
3. Artifact-reference test: invoke `_require_artifact_reference(...)` as a
   statement instead of asserting on the value of a function declared `-> None`.
   Keep the exact arguments, successful no-exception invocation, identity assertion
   on `_parse_artifact_reference`, parametrization and all invalid-reference tests.
   The removed `is None` check is redundant with the declared return contract;
   do not change the production contract or runtime implementation to accommodate it.

No new product behavior is intended. If enabling typed bodies exposes further
errors in these same test helpers, resolve only annotation/typing consequences
within the above boundary and explain them in the task diff. Behavioral defects,
new errors in other paths or a need to weaken tests require a separate diagnosis
and scope decision; do not expand this task silently.

## Verification route and acceptance

Commands below are future instructions, not executions or grants in this turn.
Use the checkpoint-verification skill for the future verification phase.

Under a future implementation/local-test grant, run the existing offline suites:

```powershell
.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider tests/unit/test_database_target_guard.py tests/unit/test_agent_state.py tests/unit/test_artifact_store_references.py tests/unit/test_review_snapshot.py
.venv/Scripts/ruff.exe check --no-cache tests/unit/test_database_target_guard.py tests/unit/test_agent_state.py tests/unit/test_artifact_store_references.py tests/unit/test_review_snapshot.py
.venv/Scripts/ruff.exe format --check --no-cache tests/unit/test_database_target_guard.py tests/unit/test_agent_state.py tests/unit/test_artifact_store_references.py tests/unit/test_review_snapshot.py
```

The guard suite uses mocked/denied targets, including nested pytest that must
fail admission before integration bodies. Inspect fixtures before execution;
no real DB target or connection is authorized. Governance tests use temporary
synthetic repositories. Report any platform symlink/junction skips explicitly;
they do not establish the corresponding GOV-RB-001 platform evidence.

With a separately renewed exact mypy grant in a context permitted to run the
existing environment, execute the unchanged canonical command once:

```powershell
uv run --no-sync mypy src migrations tests
```

Record full diagnostics/summary, exit code, environment/context, HEAD and candidate
identities. A missing grant, execution-policy failure or nonzero result remains
BLOCKED; do not retry, install dependencies or change the command to obtain PASS.
Inspect the task-only diff and protected-file/index comparison for preservation.

Acceptance requires all 37 baseline diagnostics resolved, no new diagnostics,
canonical command exit 0 over the full scope, scoped pytest/Ruff passing with
limitations disclosed, and evidence that AUD-02/AUD-03/GOV-RB-001 work was preserved.
GOV-RB-001 must still have no diagnostics in that same canonical run.

Restoring this individual mypy gate does not satisfy full repository verification.
The standard runner `& .\scripts\verify.ps1` remains required for full VERIFIED/
readiness under repository policy and requires separate runner/mypy authority
and exact development/test DB target and operation grants under PLANS/PUB-V01.
Do not run it merely because this task becomes implementable. No DB target is
approved here. Missing full verification leaves implementation IMPLEMENTED with
the affected verification gate BLOCKED; do not claim full VERIFIED or DONE.

## Review and completion

Independent review must assess the task-only diff, the redundant None assertion
change, fake/fixture typing, preserved admission guards and evidence for the full
canonical scope. The implementer cannot independently approve this work. A new
review record, if separately authorized, follows the current v2 snapshot rules;
do not rewrite AUD-03's FAIL or close PUB002-R01 through this task.
Required verification, independent PASS with no blocking findings, explicit human
acceptance and authorized completion recording precede DONE. Commit/publication
remain separate. This task does not accept GOV-RB-001, AUD-02/AUD-03, product S1 or
the wider publication candidate.

## Progress

- [x] Record the human-reported baseline-only failure and bounded task specification.
- [ ] Receive implementation/local-test authority and establish preservation preflight.
- [ ] Implement the three-file typing repair and run permitted affected checks.
- [ ] Obtain a fresh canonical mypy PASS under a new bounded invocation grant.
- [ ] Complete remaining verification, independent review and human acceptance gates.

## Surprises & Discoveries

A file can be dirty without its diagnostics being caused by that dirty task:
the guard's 30 typing failures predate AUD-02's formatting. The global gate mixes
baseline and current work; task ownership must follow the cause, not Git status.

## Decision Log

2026-10-16: the human requested a separate execution-ready baseline task and
explicitly excluded implementation and further verification now. Keep canonical
scope/configuration unchanged and preserve all concurrent work. No architectural
decision or verification waiver is introduced.

## Verification results and Outcomes & Retrospective

Planning/evidence recording only. No checks were run in this turn; no new PASS,
exit code, independent review, acceptance or Git recording is claimed. The human
reports 37 errors in three baseline files outside the sandbox and zero remaining
GOV-RB-001 diagnostics. Execution, fresh verification and completion remain pending.

### Final preservation and documentation QA — 2026-10-16

PASS: comparison of all 176 preflight tracked/untracked non-ignored paths found
exactly the three authorized tests and three evidence documents changed, no new
non-ignored path, and 170 protected paths byte-identical. HEAD, raw index bytes
and staged entries are unchanged. The three test hashes still match the tested
candidate above. Existing current.md and GOV-RB-001 plan bodies are byte-preserved.

PASS: UTF-8/final-newline/fence checks and all 65 local link targets across the
three evidence documents. `git diff --check` and `git diff --cached --check` both
returned exit 0. This final evidence append changes only the active task plan.
No independent review, acceptance, completion recording or Git operation follows.

### Evidence-recording checks — 2026-10-16

Executed `python scripts/check_agent_state.py`: PASS / exit 0, nine bindings
resolved and the same five legacy/supplemental-patch warnings. This was an offline
evidence-integrity check, not mypy, runner, DB verification or independent review.
Raw-byte comparison of 176 paths found only this plan and docs/current.md changed;
174 other paths and the raw index/HEAD remain unchanged. Existing document bodies
are preserved. UTF-8/newline/fence checks and 49 local link targets PASS.
