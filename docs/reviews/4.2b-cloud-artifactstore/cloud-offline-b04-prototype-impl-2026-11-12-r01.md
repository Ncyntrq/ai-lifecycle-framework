# Consolidated Independent Implementation Review: M3-009 B04 Offline Prototype (F-B04-01–04)

- Review ID: `cloud-offline-b04-prototype-impl-2026-11-12-r01`
- Qualified task: `4.2B / M3-009 — B04 offline transport, durable arm and reconciliation prototype (F-B04-01–04)`
- Reviewer: Antigravity independent AI assistant session (read-only verification and authorized review recording); distinct from author of prototype and handoff
- Review completed observed: `2026-11-12T20:06:58+07:00 (Asia/Bangkok)`
- Recording authority: Direct human instruction dated 2026-11-12 authorizing consolidated Independent Implementation Review for `M3-009` (`F-B04-01–04`), complete review record (`Draft QA -> Capture -> Final Governance`) and postflight, stopping at Human Acceptance
- Source branch and canonical HEAD: `main` at `ed130e05f63c0e278f1f022c5aa1ae82c274adda`, tree `0cea99b0829190bfff2f9a30ec3ea7fa696de586`
- Base revision: `ed130e05f63c0e278f1f022c5aa1ae82c274adda`
- Source raw index SHA-256: `8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96` (empty staged diff)
- External scratch run root (preserved unmodified): `C:/Users/Nguyen/.codex/visualizations/2026/11/11/01a1cba2-8ee7-7b52-9d79-c537d2c4574a/b04-m3-009-scratch/20261112T105924Z-647ae7cc61fe`
- External manifest SHA-256: `a0338dcd314ebc8c3e731b869df76bc6f219984c526cb616b61172ab3de5cdc0` (`evidence/external-manifest.json`, 80 files + 9 tool/wheel pins)
- Procedural order: Isolated Draft QA (`scripts/check_git_whitespace.py --worktree --draft-record` in an external temp candidate excluding untracked `docs/verification-evidence/` and `.tmp/` due to the 256 MiB worktree candidate budget) -> Standard Snapshot Capture (`scripts/capture_review_snapshot.py --record`) -> Final Governance (`scripts/check_agent_state.py --json`) -> Postflight
- Exclusions: This review record (`docs/reviews/4.2b-cloud-artifactstore/cloud-offline-b04-prototype-impl-2026-11-12-r01.md`) and its durable archive (`docs/review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b04-prototype-impl-2026-11-12-r01.json`) are excluded from the subject manifest. `F-B04-05`, production integration, real GCS, DB, Billing, `verify.ps1`, stage/commit/push, and publication are excluded. Cloud Gates B/C NOT SATISFIED; `M3-002` remains `TODO`; Product M3 NOT APPROVED; **SECURITY HOLD ACTIVE**.

## Requirements and reviewed scope

Canonical task, adopted amendment, ADR, and handoff sources:
- [docs/plans/checkpoint-4.2b-cloud-offline-amendment.md](../../plans/checkpoint-4.2b-cloud-offline-amendment.md#m3-009--b04-offline-amendment-adopted) (Adopted r02 amendment, P1/DoR 8/8 specification, finding matrix, and external evidence manifest)
- [docs/plans/checkpoint-4.2b-tasks.md](../../plans/checkpoint-4.2b-tasks.md#m3-009--b04-offline-transport-durable-arm-and-reconciliation-prototype) (Canonical `M3-009` adoption ledger and `READY_FOR_REVIEW` entry)
- [docs/current.md](../../current.md#b04--m3-009-adoption-and-execution) (Latest B04 / M3-009 handoff)
- [docs/agent/current_stage.md](../../agent/current_stage.md#b04--m3-009-test-only-work-package) (Derived navigation pointer and source SHA-256 binding)
- [docs/reviews/4.2b-cloud-artifactstore/cloud-offline-b04-amendment-plan-2026-11-12-r01.md](cloud-offline-b04-amendment-plan-2026-11-12-r01.md) (Accepted r02 Plan Re-review)
- [docs/adr/0002-artifactstore-cloud-mvp.md](../../adr/0002-artifactstore-cloud-mvp.md) (Adopted ADR 0002)
- [docs/plans/checkpoint-4.2b-cloud-artifactstore.md](../../plans/checkpoint-4.2b-cloud-artifactstore.md#protocol-and-recovery) (Protocol, recovery, and cost envelope)
- [docs/work-packages/product-4.2b/artifactstore-cloud-mvp.md](../../work-packages/product-4.2b/artifactstore-cloud-mvp.md#acceptance-matrix) (20-row acceptance matrix `A01–C11`)

Governing repository authorities and baseline code:
- [AGENTS.md](../../../AGENTS.md), [.agent/PLANS.md](../../../.agent/PLANS.md), [Task Execution Contract](../../agent/task_execution_contract.md), [Continuous Execution Governance (P1–P4)](../../agent/continuous_execution.md)
- [Independent Review Contract](../../agent/review_contract.md), [Operational Review Loop](../../agent/review_loop.md), [Review Storage Conventions](../../reviews/README.md), [Architecture Review Skill](../../../.agents/skills/architecture-review/SKILL.md)
- [src/ai_lifecycle/common/artifact_reference.py](../../../src/ai_lifecycle/common/artifact_reference.py) (O1 `require_cloud_artifact_reference`, `QualifiedCloudArtifactTarget`)
- [src/ai_lifecycle/infrastructure/_artifact_store_gcs_offline.py](../../../src/ai_lifecycle/infrastructure/_artifact_store_gcs_offline.py) (O2 `_Journal`, `_publish`, `_recover`, `_verify`, `_Lease`, `_Control`)

## Independent technical and invariant assessment

### 1. External scratch SHA-256, P1 runtime pins, and DoR 8/8

- **Manifest & wheel verification:** Independently verified `evidence/external-manifest.json` (`15,747` bytes, SHA-256 `a0338dcd314ebc8c3e731b869df76bc6f219984c526cb616b61172ab3de5cdc0`) and all `80` listed files (`3` harness files + `69` evidence receipts + manifests/tool outputs) plus `9` pinned tool/executable/DLL entries with **0 mismatches**. Verified `wheel-manifest.json` (`27b36fc1...`, `21` wheels on disk, **0 mismatches**) and `requirements-win-amd64-py312.txt` (`5137c0c0...`), plus `pip --isolated check` (exit `0`).
- **Regression input parity:** Independently verified all `65` entries in `evidence/regression-inputs.json` (`pyproject.toml`, `src/**/*.py`, `tests/architecture/test_import_boundaries.py`, and the 4 cloud offline test/fixture files) match both the live repository and `$Run/regression/` byte for byte (**0 mismatches**).
- **P1 & DoR 8/8:** Direct prerequisite `M3-008` is `DONE`, `M3-007/O2` and `M3-006/O1` are `DONE`, `Cloud Gate A` is `APPROVED — CONDITIONAL`, `M3-002` stays `TODO`, and the r02 adoption + `M3-009` registration/selection match the adopted ledger. All 8 DoR elements and P1 isolation bounds (CPython 3.12.10 `-I -B`, minimal env allowlist, `socket`/`DNS`/`Popen`/`google.auth.default` denial guard self-test, 1 live worker, <=64 scenarios, <=4 launches/case, 30s child / 600s suite timeouts, 64 KiB pipe limit, 32,000,000-byte media cap, 256 MiB / 2,048-file scratch cap) are enforced in `b04_runner.py` and `b04_worker.py`.
- **In-repo additive diff:** Byte-level diff against `cloud-offline-b04-amendment-plan-2026-11-12-r01` confirms strictly additive changes across the 4 subject documents (`docs/current.md` old 305,311 bytes preserved verbatim at offset 721; `docs/plans/checkpoint-4.2b.md` unchanged at `e98d95a2...`; `src/`, `tests/`, `pyproject.toml`, `uv.lock`, and unrelated dirty docs untouched).

### 2. Auth preflight & credential isolation (`F-B04-01`)

- `b04_worker.py:preflight` executes `google.oauth2.credentials.Credentials.refresh(google.auth.transport.requests.Request(session=transport))` before `model._publish` / `journal.arm`. `google.auth.default` is blocked and `sys.addaudithook` blocks network sockets/DNS and `subprocess.Popen`.
- `Adapter.get_connection_with_tls_context` rejects origin mismatch, `verify is not True`, `proxies`, or `cert`.
- Routine scope (`fixture.create`, `fixture.get`) vs recovery scope (`fixture.list`, `fixture.get`) are enforced in both `Transport` and `Pool`; routine cannot call `GET /storage/...` listing and recovery cannot call `POST /upload/...`.
- `token-failure` (HTTP 400), `expired-token` (`expires_in=0` failing `creds.valid`), and `wrong-origin` all fail closed before `journal.arm`, emitting **0** upload `POST`s and leaving `journal.json` absent.
- `401` on upload uses `OfflineSession` directly (not `AuthorizedSession`), issuing **1** `POST /token` and **1** `POST /upload/...` with zero token refresh or replay.
- `b04_runner.py` fails on any `fixture-token`, `fixture-secret`, or `fixture-refresh` in child stdout/stderr; independent audit of all 65 launch receipts confirms **0** credential leaks.

### 3. Single-dispatch transport & deadline (`F-B04-01`, `F-B04-03`)

- `OfflineSession.request` forces `allow_redirects=False`; `session()` sets `trust_env=False` and `max_redirects=0`; `Adapter` configures `urllib3.util.Retry(total=0, connect=0, read=0, redirect=0, status=0, other=0)`; `Pool.urlopen` enforces `retries.total == 0`, `not redirect`, `not chunked`, exact query `uploadType=multipart&ifGenerationMatch=0`, exact `Content-Length`, and `multipart/related; boundary=b04-fixture` body with JSON metadata (`name`, `storageClass: STANDARD`, compiled C `google_crc32c`, `metadata: {"attempt": str(MARK)}`) and exact media bytes (`32,000,000` bytes in `full-size`).
- Tested faults (`401`, `503`, `307`, `308`, `connect-timeout`, `read-timeout`, `disconnect`, `tls`, `stall`, `drip`, `malformed-json`, `lost-ack`): every case dispatches at most **1** `POST /upload/...`, follows zero redirects, executes zero retries or hidden calls, retains conservative reservation, and fails closed.
- `Deadline.remaining()` is checked via `journal.clock()` before `arm`, before `Transport.request`, after `http.request`, during `stall` (0.3s sleep > 0.25s budget), and on every `drip` read chunk (`0.1s` sleep per 2-byte chunk > `0.25s` budget).

### 4. Durable journal, crash recovery, independent fencing, and rollback (`F-B04-02`)

- `Durable.persist` writes compact sorted JSON to `journal.pending` via exclusive create (`xb`), `flush()`, `os.fsync()`, close, and `os.replace(..., journal.json)`.
- Supervisor (`b04_runner.py`) maintains `authority.json` (`journal`, `fence`, `minimum` revision, `journal_sha256`) externally outside the worker and verifies committed journal identity, reservation, and strictly increasing revision at barriers (`armed`, `pinned`, `reopening`, `terminal`).
- Real `subprocess.Popen` kills (`worker.kill()`) at 4 deterministic barriers:
  - `before-intent`: `journal.pending` present, `journal.json` absent -> reopen fails closed (`creates == 0`).
  - `armed`: `journal.json` committed (`phase="armed"`, `reserved=128`) -> reopen calls `reopen` + `discover` (404) -> unresolved fail-closed (`creates == 0`, `reserved=128`).
  - `effect`: `effect.json` committed while `journal.json` at `armed` -> reopen discovers 1 candidate, verifies metadata + raw readback, pins and finishes `verified` (`creates == 0`).
  - `pinned`: `journal.json` at `pinned` with generation -> reopen verifies pinned metadata + raw readback and finishes `verified` (`creates == 0`).
- Negative/oracle faults: `stale-before-arm` (0 `POST`, no `journal.json`), `stale-before-send` (supervisor flips `authority.json` fence to `"stale"` at `armed` barrier -> `Transport.request` fails `journal.clock()` before send, 0 `POST`), `corrupt-state`, `rollback` (older revision 1 written), `old-fence`, and `wrong-journal` all fail closed in `Durable.restore()` with **0** HTTP calls and unchanged `journal.json` bytes. `pipe-overflow` kills and reaps only the owned worker cleanly while `journal.json` stays `armed` and `effect.json` stays absent.

### 5. Canonical identity, HTTP 412, metadata/retention, and raw SHA-256 readback (`F-B04-03`, `F-B04-04`)

- Canonical identity reuses O1 `require_cloud_artifact_reference`; `leading-zero` (`"0123"`), `unicode-pin` (`"\u0661"`), `numeric-pin` (`123`), `zero-pin` (`"0"`), and `wrong-key` (`alias/...`) all fail closed before metadata/readback.
- Definitive first `412` on `POST /upload/...` raises `model._CreateConflict`, commits `phase="retired"` with `reserved=128`, and subsequent `recover` issues **0** creates and preserves `journal.json` bytes untouched.
- Generation-pinned metadata (`GET` with `generation=<pin>&ifGenerationMatch=<pin>`) validates bucket, key, generation pin, `attempt` marker, ASCII decimal `size`, `storageClass == "STANDARD"`, `crc32c`, `locked is True`, and `retain_until >= now + minimum_retention` both before and after readback (`wrong-version`, `no-retention`, `wrong-crc`, `wrong-class` all fail closed).
- Raw SHA-256 readback (`GET` with `generation=<pin>&ifGenerationMatch=<pin>&alt=media`, `Accept-Encoding: identity`, `Cache-Control: no-cache`, `stream=True`, `decode_content=False`) rejects `Content-Encoding: gzip` (`transformed`), `truncated`, same-length 1-byte flip (`corrupt`), `overread` (exceeding reserved size and charging overread), and `drip` deadline expiry.
- Recovery reconciliation (`absent`, `ambiguous-412`, `multiple`, `incomplete`, `wrong-marker`, `pin-drift`) fails closed with **0** creates and reservation held; `late-effect` (404 on first recover, 200 on second recover) succeeds on the second recover with **0** creates.

## Verdict and findings

### **PASS WITH NON-BLOCKING NOTES**

**0 BLOCKING findings; 4 NON-BLOCKING notes:**

1. **NOTE-M3-009-01 (Synthetic In-Process Fixture & Process-Crash Boundary vs. Real Wire/Host B04/B05):**
   - *Classification:* NON-BLOCKING (VERIFICATION BOUNDARY OBSERVATION).
   - *Evidence:* `b04_worker.py` (`Pool`, `Adapter`, `sys.addaudithook`, `Durable`) and [adopted amendment](../../plans/checkpoint-4.2b-cloud-offline-amendment.md#evidence-binding-and-carry-forward).
   - *Details:* `b04_worker.py` uses an in-process `Pool` substitute and Windows local JSON `os.fsync`/`os.replace` with an external `authority.json` oracle. It proves single-dispatch HTTP/auth/readback client controls and process-crash invariants under scripted faults, not live GCS wire behavior, real IAM/ADC/KMS/Workload Identity, OS/power-loss durability, or real-host fencing.
   - *Disposition:* Strictly within the adopted `M3-009` test-only boundary. **Zero Gate B/C credit**; `F-B04-05`, real `B04` wire qualification, real-host `B05`, Cloud `Gate B/C`, `M3-002`, and Product `M3` acceptance remain open.

2. **NOTE-M3-009-02 (Conservative Reservation Retention Without Post-Conflict Reclamation):**
   - *Classification:* NON-BLOCKING (ACCOUNTING / LIFECYCLE OBSERVATION).
   - *Evidence:* `src/ai_lifecycle/infrastructure/_artifact_store_gcs_offline.py:230-232`, `test_b04_prototype.py:86-93`, `evidence/run0-definitive-412-launch-1.json`.
   - *Details:* Consistent with O2, the prototype retires the key (`phase="retired"`) on definitive first `412` and retains `reserved == len(data)` and `held` across definitive `412`, ambiguous failures, and unresolved recoveries without automatic reclamation.
   - *Disposition:* Preserves fail-closed capacity safety; definitive no-write reclamation and reconciliation remain deferred to future production design (`F-B04-05` / `C07`–`C09`).

3. **NOTE-M3-009-03 (Scratch Prototype Isolation, DLL Directory Pinning & Production Scope Deferred to F-B04-05):**
   - *Classification:* NON-BLOCKING (IMPLEMENTATION BOUNDARY OBSERVATION).
   - *Evidence:* `b04_worker.py:45-49,485-501`, `tests/unit/test_cloud_artifact_references.py`, `src/ai_lifecycle/`.
   - *Details:* All prototype code stays in the external scratch directory (`src/`, `tests/`, `pyproject.toml`, `uv.lock`, and Dataset `local://prepared/...` are untouched). `b04_worker.py` registers `sdk-venv`'s `google_crc32c/extra-dll` via `os.add_dll_directory` under the minimal allowlist, and `preflight` checks `creds.valid` prior to arm while relying on short 15s/0.25s request deadlines within the 600s token TTL rather than mid-stream expiry revalidation.
   - *Disposition:* Valid for the `M3-009` test-only prototype. Production packaging/DLL loading, dependency/lockfile changes, live credential refresh policy, observability, and `F-B04-05` runtime/config integration remain separate future work.

4. **NOTE-M3-009-04 (Earlier Run P1 Receipt Path & External Evidence Preservation Until Acceptance):**
   - *Classification:* NON-BLOCKING (PROVENANCE OBSERVATION).
   - *Evidence:* `evidence/p1-pins.json` (`20261112T104906Z-00853560276e`), `evidence/earlier-run-manifest.json`, `evidence/external-manifest.json`.
   - *Details:* `evidence/p1-pins.json` records the initial run ID (`20261112T104906Z-00853560276e`) prior to the `google_crc32c` DLL loader fix and final static cleanup (`evidence/earlier-run-manifest.json`), while all pinned executable/wheel/repo-index hashes (`0b471133...`, `7663ebf1...`, `27b36fc1...`, `5137c0c0...`, `8d8732e6...`) are identical across both runs and independently verified against live pins. Because schema v2 archives only repo-relative subjects, the external scratch run (`20261112T105924Z-647ae7cc61fe`) must remain preserved unmodified until Human Acceptance closes `M3-009`.
   - *Disposition:* No remediation required.

## Executed review verification

| Verification check | Command / Scope | Observed result | Status |
| :--- | :--- | :--- | :--- |
| External manifest & pin hashes | Rehashed `external-manifest.json`, 80 listed files, 9 tool pins, 21 wheels, 65 `regression-inputs.json` files | `a0338dcd...` matched; 80/80 files, 9/9 tools, 21/21 wheels, 65/65 regression inputs exact match | PASS |
| ExecPlan table & 65 receipt audit | Cross-checked ExecPlan 80-row table vs `external-manifest.json`; audited all 65 `run0-*-launch-*.json` receipts | 80/80 rows exact match; 48 cases / 65 runs, <=1 upload `POST`, <=1 `/token` `POST`, 15 barrier kills + 1 overflow kill, 0 leaked secrets | PASS |
| Pinned `pip check` | `$SdkPy -I -B -m pip --isolated --disable-pip-version-check check` | `No broken requirements found.` (exit `0`) | PASS |
| Scoped Ruff lint & format | `$Ruff check --no-cache` and `$Ruff format --check --no-cache` on 3 scratch harness files | `All checks passed!` and `3 files already formatted` (exit `0`) | PASS |
| Scoped strict mypy | `$RepoPy -I -B -m mypy --strict --no-incremental --cache-dir $TEMP/... --python-executable $SdkPy` on 3 harness files | `Success: no issues found in 3 source files` (exit `0`) | PASS |
| Guard self-test (isolated) | `$SdkPy -I -B` audit hook + `google.auth.default = denied` negative check | `GUARD_SELF_TEST_PASS` (socket & ADC blocked with `PermissionError`, exit `0`) | PASS |
| Isolated candidate re-run | Copied 3 harness files to `$env:TEMP/m3-009-rev-...` and ran `b04_runner.py candidate` (`$Run` untouched) | `6 passed in 152.61s`, 48 case dirs, 65 launch receipts, exit `0`; temp cleaned | PASS |
| Isolated regressions re-run | Ran `b04_runner.py regressions` on 4 exact repo suites in `$env:TEMP/m3-009-rev-...` | `110 passed in 9.79s`, exit `0` (44 O1 + 47 O2 + 12 M3-008 + 7 architecture) | PASS |
| Subject diff, links & encoding | Diff vs r02 snapshot, 61 links/anchors, UTF-8/LF/trailing-whitespace/EOF checks | Strictly additive across 4 docs; 61/61 links valid; `current.md` old bytes preserved at offset 721 | PASS |
| Cached & scoped Git whitespace | `git diff --cached --check`, `git diff --check -- <4 subjects>`, `check_git_whitespace.py --cached --json` | All PASS / exit `0` | PASS |
| Governance integrity (pre-record) | `.venv/Scripts/python.exe -B scripts/check_agent_state.py --json` | `status: PASS`, 77 snapshots, 0 errors, 5 historical warnings (exit `0`) | PASS |
| Recording sequence (Draft QA -> Capture -> Final Governance) | `check_git_whitespace.py --worktree --draft-record` -> `capture_review_snapshot.py --record` -> `check_agent_state.py --json` | Executed as one sequence after draft completion; archive and 78-snapshot governance PASS verified in postflight | EXECUTED_IN_SEQUENCE |
| Excluded checks | `verify.ps1`, PostgreSQL DB, live GCS, Billing, `F-B04-05`, whole-worktree whitespace | Excluded under adopted test-only `M3-009` scope and active **SECURITY HOLD** | SKIPPED |

## Remaining gates (Stop at Human Acceptance)

1. **Human Acceptance (`M3-009` test-only scope):** Maintainer decision accepting this consolidated review (`PASS WITH NON-BLOCKING NOTES`, `NOTE-M3-009-01`–`NOTE-M3-009-04`) and transitioning `M3-009` from `READY_FOR_REVIEW` to `DONE` for the test-only `F-B04-01–04` prototype only.
2. **Open product & qualification gates:** `F-B04-05`, real `B04` wire qualification, real-host `B05`, `Cloud Gate B/C`, `M3-002` (`TODO`), and Product `M3` approval remain open.
3. **Git & security boundaries:** Local Git staging/commit requires separate authorization; **SECURITY HOLD remains ACTIVE** (no remote setup, push, or publication).

## Subject manifest

| SHA-256 Checksum | File Path | Byte Size | Git State |
| :--- | :--- | ---: | :--- |
| `64a28dc2fc390990ad6db371a3602943268b4740c2145994dcf5146bd3fe7823` | [`docs/agent/current_stage.md`](../../agent/current_stage.md) | 18,236 | modified |
| `8a41104a298c91f0f50823e3195563018df41f0e7bcdb155b7e92f758ef189bd` | [`docs/current.md`](../../current.md) | 306,032 | modified |
| `7974224157ef7e10753699ebc1a8e0efc7a883d94110d5ef5995a0381903cedb` | [`docs/plans/checkpoint-4.2b-cloud-offline-amendment.md`](../../plans/checkpoint-4.2b-cloud-offline-amendment.md) | 71,287 | untracked |
| `5771dd013e9c8cd7dcd16e26b58f5ed601d1f2bfc3582b85224003b92e2e9579` | [`docs/plans/checkpoint-4.2b-tasks.md`](../../plans/checkpoint-4.2b-tasks.md) | 101,143 | modified |

<!-- agent-review-binding:v2
{
  "base_revision": "ed130e05f63c0e278f1f022c5aa1ae82c274adda",
  "review_id": "cloud-offline-b04-prototype-impl-2026-11-12-r01",
  "reviewer_role": "Antigravity independent AI assistant session (read-only verification and authorized review recording); distinct from author of prototype and handoff",
  "snapshot_path": "docs/review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b04-prototype-impl-2026-11-12-r01.json",
  "subjects": [
    {
      "path": "docs/agent/current_stage.md",
      "sha256": "64a28dc2fc390990ad6db371a3602943268b4740c2145994dcf5146bd3fe7823",
      "size": 18236,
      "state": "modified"
    },
    {
      "path": "docs/current.md",
      "sha256": "8a41104a298c91f0f50823e3195563018df41f0e7bcdb155b7e92f758ef189bd",
      "size": 306032,
      "state": "modified"
    },
    {
      "path": "docs/plans/checkpoint-4.2b-cloud-offline-amendment.md",
      "sha256": "7974224157ef7e10753699ebc1a8e0efc7a883d94110d5ef5995a0381903cedb",
      "size": 71287,
      "state": "untracked"
    },
    {
      "path": "docs/plans/checkpoint-4.2b-tasks.md",
      "sha256": "5771dd013e9c8cd7dcd16e26b58f5ed601d1f2bfc3582b85224003b92e2e9579",
      "size": 101143,
      "state": "modified"
    }
  ],
  "task": "4.2B / M3-009 — B04 offline transport, durable arm and reconciliation prototype (F-B04-01–04)",
  "verdict": "PASS WITH NON-BLOCKING NOTES"
}
-->
