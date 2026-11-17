# ExecPlan amendment proposal — Cloud M3 offline work before GCS Gate B

## M3-009 — Offline prototype accepted and closed

The maintainer accepts [Independent Implementation Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-b04-prototype-impl-2026-11-12-r01.md),
**PASS WITH NON-BLOCKING NOTES** and NOTE-M3-009-01–04, for the
[exact archived subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b04-prototype-impl-2026-11-12-r01.json).
[Canonical acceptance](checkpoint-4.2b-tasks.md#m3-009-human-acceptance)
closes F-B04-01–04 within the offline prototype scope. Review-time
execution evidence follows below. The scratch manifest SHA-256 is
`a0338dcd314ebc8c3e731b869df76bc6f219984c526cb616b61172ab3de5cdc0`.
Closure verified all 80 artifact hashes, nine tool pins, 21 wheels and
65 regression inputs before recording acceptance.

The notes carry forward the fixture/process-crash boundary and zero
Gate B/C credit, conservative reservation retention, the scratch DLL and
auth boundary, and the original P1 receipt's earlier run ID. Keep the
scratch evidence and reviewed pins.

The next bounded step is to bind the accepted transport's minimal
dependency subset and interpreter/DLL profile to one intended
qualification build, using the existing
[Gate B target checklist](checkpoint-4.2b-cloud-artifactstore.md#next-package-sequence).
Prepare the isolated build input and identify the project, bucket, host
and spool owner before seeking the exact read-only B01 grant. Official
dependency admission and any live qualification remain separate.
F-B04-05, real B04/B05, Gate B/C and M3-002 remain open. SECURITY HOLD ACTIVE.

## M3-009 — B04 offline amendment adopted

The maintainer adopted r02 on 2026-11-12 (Asia/Bangkok) for the
[exact four archived subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b04-amendment-plan-2026-11-12-r01.json).
The [Plan Re-review](../reviews/4.2b-cloud-artifactstore/cloud-offline-b04-amendment-plan-2026-11-12-r01.md) records PASS WITH
NON-BLOCKING NOTES, zero blockers and NOTE-PLAN-B04-01–03.
The original r02 proposal below retains its review-time wording.
[Canonical M3-009](checkpoint-4.2b-tasks.md#m3-009--b04-offline-transport-durable-arm-and-reconciliation-prototype)
is selected for test-only scope after M3-008 DONE. The interpreter split
and zero Gate B/C credit remain binding.

**Test-only candidate verified.** Scratch candidate and evidence: C:/Users/Nguyen/.codex/visualizations/2026/11/11/01a1cba2-8ee7-7b52-9d79-c537d2c4574a/b04-m3-009-scratch/20261112T105924Z-647ae7cc61fe. All six candidate test groups passed across 48 scenarios and 65 child launches. All 110 copied O1/O2/M3-008 and import-boundary regressions passed. Strict mypy, Ruff lint and Ruff format passed. Stop at one consolidated Independent Implementation Review.

F-B04-05, real B04/B05, Cloud Gate B/C and M3-002 remain open.
Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

### M3-009 execution and bound scratch evidence

| Check | Executed result |
| --- | --- |
| P1 | PASS. Exact r02 archive, runtime pins, 21 wheel hashes, isolated scratch and guard self-test. |
| Candidate | PASS / exit 0. Six groups, 48 cases, 65 worker launches in 143.58 seconds. Includes 15 intentional barrier terminations and one controlled pipe-overflow termination. |
| Copied regressions | PASS / exit 0. 110 passed in 7.11 seconds, no skip. |
| Static | Ruff lint/format and strict mypy PASS / exit 0. Three scratch files. |
| Excluded checks | `verify.ps1`, DB and live GCS SKIPPED under the adopted test-only scope. |

Auth preflight uses fixture google-auth refresh before journal arm. The
transport uses a bounded Requests adapter with retry/redirect disabled.
The scratch journal layers process-local durable commits and an
independent supervisor over the accepted O2 reservation/decision model.
Recovery uses pinned metadata and raw EOF readback. The evidence covers
synthetic process crash and recovery with zero Gate B/C credit.

The initial run exposed a Windows CRC32C DLL loader issue under the
minimal environment and Ruff/mypy diagnostics. The final worker uses
only the pinned wheel DLL directory and keeps the environment allowlist.
Earlier failure receipts and the subsequent five-group pass are pinned in
`evidence/earlier-run-manifest.json`. The initial format created one
ignored Ruff cache entry in the checkout. Its exact harness-only entry
was removed, and the final checks used `--no-cache`.

External run root: `C:/Users/Nguyen/.codex/visualizations/2026/11/11/01a1cba2-8ee7-7b52-9d79-c537d2c4574a/b04-m3-009-scratch/20261112T105924Z-647ae7cc61fe`.
External manifest: `evidence/external-manifest.json`.
Manifest SHA-256: `a0338dcd314ebc8c3e731b869df76bc6f219984c526cb616b61172ab3de5cdc0`.
The manifest binds every retained harness and receipt below plus exact
tool and wheel-manifest hashes. The v2 implementation review binds only
repo-relative subjects, with the reviewer independently rehashing the
external evidence. Preserve scratch until review and Human Acceptance.

| Relative path | Bytes | SHA-256 |
| --- | ---: | --- |
| harness/b04_runner.py | 10869 | `60ccc49d53d277ec170ac0e0594d8b9ce517d422df6590f6115ca18118082989` |
| harness/b04_worker.py | 26406 | `c9636f899df81050ebec882dfb05452cde38b150913e2fbec9c8b32b6313da53` |
| harness/test_b04_prototype.py | 6814 | `c902ef299cddb659deb52fba00fade7a6e5d3c0d3149042b1bcc2abc6541dfd2` |
| evidence/candidate-pytest.txt | 473 | `d4e07ed4c8065b11b85ce913875cfc1604f3013f7a18a488df3343905d8f872c` |
| evidence/commands.json | 7238 | `54d2ffe295f114d0ea5a8e5dd20be28599b7ba5b5bbab9fad2e88836c1c957eb` |
| evidence/earlier-run-manifest.json | 13897 | `b16369dc7383be4eef9b6adf012d7421a01d109f3e1d9a16219591a8b9f59f48` |
| evidence/finding-matrix.json | 607 | `c305a8b62378e73c371d4f5e2749dd758dbf7d62c08338f69388e6114509cf4b` |
| evidence/mypy.txt | 44 | `281a094c39385b4d7b53e5db635f52158036861433c2a4975b9039e77a627a24` |
| evidence/p1-checks.json | 526 | `6811fd1ad72c584090084aa81b05f37b17a81e0e4404ed068382c4b3219fc47f` |
| evidence/p1-pins.json | 811 | `8e699f737acc31690ffce70a64aea46b29ba58022646f9c2fc6910d95ec4a13b` |
| evidence/regression-inputs.json | 7643 | `24b72533cc385ac428eb3cb1cc8f98d86a56d9bdfe720635d8d1674f4312f281` |
| evidence/regression-pytest.txt | 919 | `6f8d607ddaa6fd85b1f9ab222ec3d26696e6fb893eda1d7c0a9c2f710ee24c9d` |
| evidence/ruff-check.txt | 20 | `a4443afdcfb6d7363adb285762515ccf7cf50473b1a05c20c1a50f6bed4d26b0` |
| evidence/ruff-format.txt | 27 | `81e0708af79a682467b0ecbd3453a0a33cfcbbe2812201b4d4f405f78ded2976` |
| evidence/run0-307-launch-1.json | 798 | `00dc21846978437dbedabcd8d5f22bc3d68c3901cc2b17d34a083971410f0d1f` |
| evidence/run0-308-launch-1.json | 798 | `7a0fa36ed25e0e0facf0a73a4a79dfdcc90f77a4eeb753736210e7b71cb708f6` |
| evidence/run0-401-launch-1.json | 798 | `b5e6f9a039323e1d876c8d6313b277730ec84dc765e041d3f1a2ae8607b88c14` |
| evidence/run0-503-launch-1.json | 798 | `8a819b7537e3416d82dfc0a4cbbea805e0db4269f8b66b90ac04ff58f93bb973` |
| evidence/run0-connect-timeout-launch-1.json | 798 | `8255129cb51ccd3e71c53314dd2630444ac12a01d905946b7c4da501ece2d42d` |
| evidence/run0-corrupt-launch-1.json | 1656 | `973eabf93ad94f4c1c9bfd8efd0258a56006a4ca851c72c2f6a818e4bda894cf` |
| evidence/run0-corrupt-state-launch-1.json | 919 | `286a6baea16f7444c4992a96664750364de725ad548f23c7da31a9b08da7f79f` |
| evidence/run0-corrupt-state-launch-2.json | 332 | `033c6bbf75fa62c91e96171ec8f71613ff1bebbaa7b0c7758a58b3f799fdb46b` |
| evidence/run0-crash-armed-launch-1.json | 496 | `a5ded4d7c49651c22b415ec0556c7659db8c79aca29bda49e2221e91abb41f7a` |
| evidence/run0-crash-armed-launch-2.json | 784 | `c868a9f15fbf154a245c7ca3dc5b9109856243e5845bdf559d0f5bf9cbdfbe85` |
| evidence/run0-crash-before-intent-launch-1.json | 207 | `f6502cad46a9ea45706302d204479ff41ae8daa5e0a2e06f49c5ec376a69b90f` |
| evidence/run0-crash-before-intent-launch-2.json | 333 | `305a784602fb432eae56f60cf8f1846193e09055b452ab6ca8b4e8c882c92891` |
| evidence/run0-crash-effect-launch-1.json | 603 | `2c171e6238fa28b69bf68660a6094f634ae349b921f45abac4a72419aaf71765` |
| evidence/run0-crash-effect-launch-2.json | 2158 | `62cc8590de6e84adb7fa5c8cb545af2f674a5a8d9506cd84fcf260ddd1931709` |
| evidence/run0-crash-pinned-launch-1.json | 919 | `5d742833dff4aaf3cdc90042e87a5676afcc41d3679b80dde63749d667469b5a` |
| evidence/run0-crash-pinned-launch-2.json | 2175 | `aa8deeaa86f53087ae010c4cc42cb51bb97e07bc40976d9750dba57f38cc79e9` |
| evidence/run0-definitive-412-launch-1.json | 1103 | `31f57182450eaa14b339f0e851b185327e5c8db58c5e6e52acc7eebf2bc24dc9` |
| evidence/run0-definitive-412-launch-2.json | 333 | `305a784602fb432eae56f60cf8f1846193e09055b452ab6ca8b4e8c882c92891` |
| evidence/run0-disconnect-launch-1.json | 797 | `128bea0bc924655c2eeb53054a0182568da9096ff2ee62ed1258875af818ad97` |
| evidence/run0-drip-launch-1.json | 1655 | `1f8c34d053e5f55744c89447350bc734195f254527ff9074bce7e93bb7771a3b` |
| evidence/run0-expired-token-launch-1.json | 392 | `b3b58b45b8a13cc4ee2b87cbea133abf34b35e9808e36da85d3a5ed9149fd170` |
| evidence/run0-full-size-launch-1.json | 2316 | `b0fb8bca87b033661d485572297678366b903143434cf65af01c774f9d6da7c9` |
| evidence/run0-late-effect-launch-1.json | 603 | `03f448eafacf552c4fa1be6715c9543f9bd00bae435dfbc5323217e9d824a955` |
| evidence/run0-late-effect-launch-2.json | 784 | `b4c8c1b8f1ea2837519e33ec68443b6b37ec9962a081d63f97f42d86e06579ad` |
| evidence/run0-late-effect-launch-3.json | 2157 | `a067c210dfb1a974f0b8f7d04d795766b7dbe4ee9065032b719fed660ca38008` |
| evidence/run0-leading-zero-launch-1.json | 902 | `801fb1413f88373084322f4c37ae5a5cb36f0c374a226e264a40e4bfcf428592` |
| evidence/run0-lost-ack-launch-1.json | 902 | `a24cd244a2a38ecec2ac2d799d2ecc1db615ec2033e6ab0cff9ac4749104bd8d` |
| evidence/run0-malformed-json-launch-1.json | 903 | `dce05c0c6db28884c6fb3f2eb6e0eb348d2bf187b4fb3edd4afae299bca69536` |
| evidence/run0-no-retention-launch-1.json | 1438 | `7c07d4d9bfb2ac06de1d446376db4b1855b62ff39a1d7a1db5d15742fb9bad18` |
| evidence/run0-numeric-pin-launch-1.json | 903 | `fa7a84792e2727a778b210310e516161e57de7d51517d2cd72d01b45b713f501` |
| evidence/run0-old-fence-launch-1.json | 918 | `4c220e295d796597e98d6606c484be46fa7135f4fba585038354b4352cf30f7f` |
| evidence/run0-old-fence-launch-2.json | 333 | `23675a6ad05158afab3789692ea8d62cf2c5f38969cca6da5ddcb14f12be5cdf` |
| evidence/run0-overread-launch-1.json | 1656 | `6f6fd21fc30639e98014a0f1b2aa913b8788d90e6de8971ea84d1628322343a0` |
| evidence/run0-pipe-overflow-launch-1.json | 503 | `4f0423a10a3e3745606635bb8ebad9cdba4ac72f14acb95a5952f6486329fdfe` |
| evidence/run0-read-timeout-launch-1.json | 798 | `6519f59a127e49d2fa682236ec96ea05896af1f43e2634af65c9a53c1e058834` |
| evidence/run0-recover-absent-launch-1.json | 603 | `667d2a6b9bfc6a5ea4c873b19bf3dacb364e915a6e8b831403c8958bcc456e9e` |
| evidence/run0-recover-absent-launch-2.json | 784 | `374c70b314d090d0cb710fd808459f4a7ff44b3f37d1b7bf0ec8973b5b75ccdc` |
| evidence/run0-recover-ambiguous-412-launch-1.json | 603 | `62a67da215c7c32f6941c677063f476f1acc0eff349a9ac629e861edc60bb49f` |
| evidence/run0-recover-ambiguous-412-launch-2.json | 784 | `ffaafd2e686d3ae760cac434c5dfb247efb071c50e4b33133e4272c4e255ae76` |
| evidence/run0-recover-incomplete-launch-1.json | 603 | `9e527e32695d7a9bac2436e1cdc2f32a2a5cb93864c9142ef0fd75518564d755` |
| evidence/run0-recover-incomplete-launch-2.json | 784 | `ee9767771d6e9a1465fd5f76ce4aa893623a94478544b2d5df18166e1ce204e7` |
| evidence/run0-recover-multiple-launch-1.json | 603 | `c331f854319e8acecdc4295ecbcd293b96787cc72bbf3668a94fd435f581b8af` |
| evidence/run0-recover-multiple-launch-2.json | 784 | `4b0f15b02941de89e4eb7416ad864434def2b51a8da0424e944eb78b8ba91ff3` |
| evidence/run0-recover-pin-drift-launch-1.json | 919 | `c1e2c429a16b25f47d73971ea4db6df409ee590d7ba429bbfaa4b06e38f094ce` |
| evidence/run0-recover-pin-drift-launch-2.json | 802 | `a4e7e25d1361af7a43e3b3e09e0bff4899ecaf26da6c887d683d7144e438fb34` |
| evidence/run0-recover-wrong-marker-launch-1.json | 603 | `253a61ed46c6e3167a3a5696fd17fa176d7a27790ea49471e54fd144e3e8ed10` |
| evidence/run0-recover-wrong-marker-launch-2.json | 784 | `818a4d87dc81c6fad8404227bb4fac99681d98337c0421516df4c49e6865bf6d` |
| evidence/run0-rollback-launch-1.json | 919 | `502c5f32203e740e1ca1a485f5489a3f452468753b91c2a0b11b95ed8cd0afed` |
| evidence/run0-rollback-launch-2.json | 333 | `ba00253c126a1f60207e565e95b45f0e3265b097574b8602ba8c4fd76235095b` |
| evidence/run0-stale-before-arm-launch-1.json | 392 | `860d8658f37586f9d02d179c80c2374ef70c55463bb44845a9d0fff7289fb0b0` |
| evidence/run0-stale-before-send-launch-1.json | 713 | `296fbf1ed7fae8e2d1c084f86ab042710a49f633728c6072cb7b26971921a841` |
| evidence/run0-stall-launch-1.json | 798 | `37b4c97e9c86d5cc227e94b5c8f26a779fff6515e17559d721e5a276a2989d6f` |
| evidence/run0-tls-launch-1.json | 798 | `5d43bb5a433977ddfb4f6caac03956c09aaf0a35417e2e820c76bdb197680bb5` |
| evidence/run0-token-failure-launch-1.json | 392 | `4d6b27ca72bef22edd4d46b6df33e9a113514632188568c38971a7154cbde4de` |
| evidence/run0-transformed-launch-1.json | 1656 | `c27cfa6b9740562c42fae62f444ddb924fe7e624b1d2559f28911bff636568bb` |
| evidence/run0-truncated-launch-1.json | 1656 | `ec9d800f4215ee45a09163da00ce87175fcd789c6105ab99354ccae7e7cd6cde` |
| evidence/run0-unicode-pin-launch-1.json | 903 | `3e02e602ebeaee4f7ba21b40186731160141bf3a5e16875564e27c754a7a591f` |
| evidence/run0-wrong-class-launch-1.json | 1438 | `1449cec44e39fd0268aa49e4c1218af36c7485f05e29fe4720f04e66b7c4eb7b` |
| evidence/run0-wrong-crc-launch-1.json | 1438 | `a8e8e6b857cdf3c583ddce73a6bb92b4808b80464766858f277e22e00c9444b2` |
| evidence/run0-wrong-journal-launch-1.json | 919 | `fb123c53d0af94390f89feadcfdc9b4bc3891ef729776ef148b7166cb2b36f0e` |
| evidence/run0-wrong-journal-launch-2.json | 333 | `072a3ded1e1a601fc0d94283e73f8e44a9a94e16dd7328662ff55847e99a58c8` |
| evidence/run0-wrong-key-launch-1.json | 903 | `f8545d4638b92d12f7a3fa8cb804d97ad3252519aa21b7bb83212a194d0052d9` |
| evidence/run0-wrong-origin-launch-1.json | 333 | `66231baaffbedd7b56e2e39c6587b843183bd9ebffcaa5dd88b03b7030058d95` |
| evidence/run0-wrong-version-launch-1.json | 1437 | `e9ac1488c04016c4401881cc69a273ba7693a9365342185fd88ac30e0679106f` |
| evidence/run0-zero-pin-launch-1.json | 903 | `4e6adf4d0722d12a8646a79f07a9b78790e3d490c59c222b59caab7d28c18809` |
| evidence/runner.json | 257 | `6cd69858960871722941dcc981cdee8c02b32dc093e5aa112f049de582f4ee80` |

## Proposed B04 offline-only Work Package

**Revision r02 · 2026-11-12 (Asia/Bangkok) · Independent Plan Re-review pending.**
One test-only candidate for F-B04-01–04. The earlier B04 technical review
still reports FAIL for a production implementation grant. The separate
Plan Review FAIL identified F-PLAN-B04-01–05. Its supplied transcript
is retained locally as `C:/Users/Nguyen/.codex/visualizations/2026/11/11/01a1cba2-8ee7-7b52-9d79-c537d2c4574a/b04-plan-r02-a2o1fq4p/source-plan-review.txt`
with SHA-256 `9d738111cc6996662040f9530dbb8991184a05f8c89710f014505c78d56df28a`.
Its two reviewed document hashes matched the r01 preimage. The technical
review transcript for F-B04-01–05 is at
`C:/Users/Nguyen/.codex/visualizations/2026/11/11/01a1cba2-8ee7-7b52-9d79-c537d2c4574a/b04-offline-work-package-proposal-qjijfevu/source-review-transcript.txt`
with SHA-256 `9475e3951b9a30d3d706aeb6382a0d2f91759c5eeb280e28030f9e12531af7de`.
The Plan Review transcript
is source evidence for remediation. Formal review recording is separate.
Governance preflight passed with 76 snapshots, five historical warnings
and zero errors.

| Plan finding | r02 remediation |
| --- | --- |
| F-PLAN-B04-01 | Proposed mapping, ledger and derived pointer for M3-009. |
| F-PLAN-B04-02 | Pinned interpreter, scratch layout, guarded workers and hard limits. |
| F-PLAN-B04-03 | Exact allowed paths, verification commands, skips and retry policy. |
| F-PLAN-B04-04 | Repository binding for external evidence and all 20 adopted rows. |
| F-PLAN-B04-05 | Impact, exact Git baseline, interruption handling and conditional grant. |

### Proposed mapping and DoR

[Proposed 4.2B / M3-009](checkpoint-4.2b-tasks.md#proposed-m3-009--b04-offline-prototype)
is one test-only atomic child, unregistered and unselected. Its sole
direct task dependency is **M3-008 DONE**. **M3-007/O2 DONE** and
**M3-006/O1 DONE** are transitive prerequisites. Cloud Gate A is
**APPROVED — CONDITIONAL**. Keep M3-002 and every existing dependency.
[Proposed ledger](checkpoint-4.2b-tasks.md#b04-offline-prototype--proposed-admission-ledger).

| DoR element | r02 specification |
| --- | --- |
| 1. Outcome | One runnable scratch harness and finding-indexed evidence for F-B04-01–04, covering auth, dispatch, crash/restart and reconciliation. |
| 2. Requirements | [Adopted ADR 0002](../adr/0002-artifactstore-cloud-mvp.md), [protocol and recovery](checkpoint-4.2b-cloud-artifactstore.md#protocol-and-recovery), [matrix](../work-packages/product-4.2b/artifactstore-cloud-mvp.md#acceptance-matrix), accepted O1/O2/M3-008, and the technical matrix below. |
| 3. Boundary | The exact future write locations, existing runtime pins and resource bounds below. Repo code, tests, dependency files and existing evidence are protected. |
| 4. Invariants | JSON multipart at 32,000,000 media bytes, one conditional dispatch, closed failure paths, independent lease/revision and verified canonical pins/readback. |
| 5. Preconditions | Exact Plan Re-review and Human Adoption of r02 and proposed mapping. Confirm the surviving conditional grant, baseline, tools, scratch and isolation at fresh P1 before writing prototype code. |
| 6. Acceptance | All finding and crash/fault cases below pass, no unexplained skip, and process, data and timeout bounds hold. The Gate B credit is zero. |
| 7. Verification | The pinned entry points, exact regression paths and offline QA commands below. Required tooling failures stop handoff. |
| 8. Review and closure | One consolidated Independent Implementation Review after complete evidence. Separate Human Acceptance may close only the test-only child. |

All eight elements have a draft specification. **P1 execution remains
pending** Plan Re-review, Human Adoption, canonical registration and
selection under the surviving grant, then fresh admission against the
exact resources. This revision provides no execution result or approval.

### Scratch, environment and subprocess bounds

- SDK lane uses Windows AMD64 CPython 3.12.10 at `$Pin/sdk-venv/Scripts/python.exe`
  with executable SHA-256
  `0b471133e110cfb53a061cad528ce8e517d7b9ac41a0a396c39ad795a487fc14`.
  `$Pin` is `C:/Users/Nguyen/.codex/visualizations/2026/11/11/01a1cba2-8ee7-7b52-9d79-c537d2c4574a/b04-b05-pinned-preparation-c2w5ee7t`.
  Pin `wheel-manifest.json` SHA-256
  `27b36fc190c61ab17fee5a7f03a7119941600a3f3572258296583b93ee6fa4c8`
  and `requirements-win-amd64-py312.txt` SHA-256
  `5137c0c015c991289687bf0c3443a3733e4fc5cf2f578e8ca38179919233ce76`.
  Validate the 21 wheel hashes, installed versions and offline `pip check`
  without reinstalling. Required subset is google-auth 2.62.2, Requests
  2.34.2, urllib3 2.8.0 and google-crc32c 1.9.0. Storage SDK 3.17.1
  stays in the pinned environment for reference. The harness uses public
  auth and HTTP APIs. `$RepoPy` and `$Ruff` are the checkout's existing
  `.venv/Scripts/python.exe` and `.venv/Scripts/ruff.exe` for supervision,
  pytest 9.1.1, mypy 2.4.0 and Ruff 0.16.10. Confirm executable and tool
  hashes and versions at P1.
- `$Run` is a fresh directory under
  `C:/Users/Nguyen/.codex/visualizations/2026/11/11/01a1cba2-8ee7-7b52-9d79-c537d2c4574a/b04-m3-009-scratch`, named UTC timestamp plus 12 hex digits.
  Resolve it outside the checkout. Reject reparse points, symlinks,
  junctions, existing run IDs and paths escaping the run. Future authored
  files are `harness/b04_runner.py`, `harness/b04_worker.py` and
  `harness/test_b04_prototype.py`. Future generated paths are
  `cases/`, `tmp/`, `regression/` and `evidence/` beneath that run.
  Load O1/O2 from exact read-only repo `src/` via explicit path insertion.
  Invoke any reused M3-008 worker through the guarded harness after
  validating its path and hash. For unchanged regression execution,
  copy `src/**/*.py`, `pyproject.toml`, the four named tests and
  `tests/unit/_cloud_artifact_restart_fixture.py` into `regression/`
  with relative paths preserved and byte hashes checked. This keeps
  M3-008's required `.tmp/cloud-b05-offline-fixture` under the scratch
  regression tree. The copied regression worker retains its admitted
  stdlib-only, socket-free execution and minimal environment.
- Run the fixture and each new worker with `-I -B` and explicit scratch
  `-X pycache_prefix=<run>/tmp/pycache`. Set
  `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPYCACHEPREFIX` to that scratch
  directory for applicable tools. The isolated interpreter ignores
  `PYTHON*` environment settings, so the command flags enforce the boundary.
  Use an allowlist of `SystemRoot` and `WINDIR` plus
  scratch `TEMP`/`TMP`, the two cache variables and
  `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` for pytest. Exclude inherited
  ADC, `GOOGLE_APPLICATION_CREDENTIALS`, `CLOUDSDK_*`, proxies,
  external `PYTHONPATH` and credentials. Use absolute executable paths.
  Install socket/DNS denial in the runner and at the start of each new
  worker before loading fixture/auth/HTTP code. A guard self-test must
  fail a socket and credential-discovery attempt without I/O. Regressions
  run offline in the sandbox and use the copied, unchanged M3-008
  worker. Runtime state and imports must stay on these exact roots.
- One live worker at a time. Maximum 64 prototype scenarios and four
  launches per scenario. Bound each worker to 30 seconds, including up
  to five seconds for cleanup, and the prototype suite to 600 seconds.
  Regressions retain M3-008's existing 30-second worker and 600-second
  suite bounds. Combined candidate and regression test budget is 1,200
  seconds. Each crash case permits up to 4,096 media bytes, 16 regular
  files and 256 KiB total. The full-size cases permit 32,000,000 media
  bytes, 16 regular files and 96,000,000 disk bytes per case. Retain
  hashes and receipts for large synthetic payloads and cap total run
  scratch at 256 MiB and 2,048 files. Precheck disk headroom and enforce
  case and run budgets. Keep at most one 32 MB case's media on disk.
  Bound combined stdout/stderr to 64 KiB per child and use deterministic
  parent barriers. On timeout, unexpected overflow, invalid event or
  missing barrier, stop and reap only the owned worker within the cleanup
  window. A test that injects one of these outcomes passes only when it
  observes the expected failure, zero replay and preserved uncertainty.
  An unexpected timeout/overflow, escaped path or unreaped worker fails
  the suite. Zero worker retries. Preserve failure evidence.

### Finding matrix and gate map

| Step | Findings | Required test evidence |
| --- | --- | --- |
| Auth and dispatch | F-B04-01 and transport portion of F-B04-03 | Public google-auth token fixture before arm. Verify expiry, origin/TLS, redaction, routine create/get versus recovery list/get. Token failure or denied preflight dispatches zero. Test 32 MB success, 401, redirects, 503, connect/read timeout, disconnect/protocol error, TLS failure, malformed 200, deadline, stalled and drip-fed replies. At most one POST, no replay/refresh on 401, no retry, redirect follow or hidden request. |
| Durable arm and restart | F-B04-02 | Reuse O2 reservations and M3-008 acknowledged commit/oracle. Check current lease, journal identity and minimum revision before arm and before dispatch. Persist exact attempt, target, key, length, SHA-256 and reservation before send. Crash before intent commit, after arm before send, after effect before pin, and after pin. Fresh process reopens without create, retains uncertain capacity and rejects stale, rolled-back and corrupt state. |
| Canonical identity and reconciliation | F-B04-04 and readback portion of F-B04-03 | Reuse `require_cloud_artifact_reference` for canonical key and positive ASCII decimal generation. Reject aliases, Unicode digits, leading zero, mismatched markers and pin drift. First definitive 412 retires the key. Capacity disposition follows definitive no-write proof and reconciliation. Ambiguous or reopened 412/404 stays unresolved. Exercise wrong or multiple candidates, late effects and stale fences. Require generation-pinned metadata, matching target/key/marker/length/class/CRC32C and retention. Use generation-pinned uncached raw GET, identity encoding, decoding disabled, bound, EOF and independent SHA-256. Reject wrong pins, truncation, transformed or same-length corrupt bytes, deadline and missing retention. |

| Gate | Protects | Source and stop |
| --- | --- | --- |
| Independent Plan Re-review and Human Adoption | Exact r02 and proposed M3-009 mapping | This amendment and the [taskboard proposal](checkpoint-4.2b-tasks.md#proposed-m3-009--b04-offline-prototype). The current stop is Plan Re-review. |
| Fresh P1 | First prototype write | [P1](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary), exact admission inputs and all eight DoR elements. Verify prior hashes, runtime, paths, isolation and surviving grant. |
| Auth/transport, crash and reconciliation checks | One complete candidate | Finding matrix above and exact verification route below. Fix in scope and rerun affected checks. Required failures block review handoff. |
| Consolidated Independent Implementation Review and Human Acceptance | Test-only M3-009 closure | Four repo handoff files plus evidence binding below. One review for all findings. Human Acceptance is separate and only then may M3-009 become DONE. |

### Exact future verification route

From the checkout in Windows PowerShell, bind `$Repo` to its resolved
root, `$Run` and `$Pin` as above, `$SdkPy = "$Pin/sdk-venv/Scripts/python.exe"`,
`$RepoPy = "$Repo/.venv/Scripts/python.exe"`, `$Ruff = "$Repo/.venv/Scripts/ruff.exe"`,
`$H = "$Run/harness"` and `$Reg = "$Run/regression"`.
The scratch runner starts candidate workers using `$SdkPy` and
enforces the isolation and budgets above. For regressions, it forwards
the explicit pytest arguments in the byte-exact copied tree and retains
the accepted subprocess limits. Use fresh basetemp directories. Capture
command, input hashes, exit, duration and output for every line.

```powershell
& $SdkPy -I -B -m pip --isolated --disable-pip-version-check check
& $Ruff check --no-cache "$H/b04_runner.py" "$H/b04_worker.py" "$H/test_b04_prototype.py"
& $Ruff format --check --no-cache "$H/b04_runner.py" "$H/b04_worker.py" "$H/test_b04_prototype.py"
& $RepoPy -I -B -m mypy --strict --no-incremental --cache-dir "$Run/tmp/mypy" --python-executable $SdkPy "$H/b04_runner.py" "$H/b04_worker.py" "$H/test_b04_prototype.py"
& $RepoPy -I -B -X "pycache_prefix=$Run/tmp/pycache" "$H/b04_runner.py" candidate --sdk-python $SdkPy --repo $Repo --run $Run -- -p no:cacheprovider --basetemp "$Run/tmp/pytest-candidate" "$H/test_b04_prototype.py"
& $RepoPy -I -B -X "pycache_prefix=$Run/tmp/pycache" "$H/b04_runner.py" regressions --repo $Repo --run $Run -- -p no:cacheprovider -c "$Reg/pyproject.toml" -o "pythonpath=$Reg/src $Reg/tests/unit" --basetemp "$Reg/.tmp/cloud-b05-offline-fixture/pytest-m3-009" "$Reg/tests/unit/test_cloud_artifact_references.py" "$Reg/tests/unit/test_artifact_store_gcs_offline.py" "$Reg/tests/unit/test_cloud_artifact_restart_fixture.py" "$Reg/tests/architecture/test_import_boundaries.py"
& $RepoPy -I -B scripts/check_agent_state.py --json
& $RepoPy -I -B scripts/check_git_whitespace.py --cached --json
git --no-optional-locks diff --cached --check
git --no-optional-locks diff --check -- docs/plans/checkpoint-4.2b-cloud-offline-amendment.md docs/plans/checkpoint-4.2b-tasks.md docs/current.md docs/agent/current_stage.md
```

For untracked docs, explicitly verify raw UTF-8, LF, trailing whitespace
and EOF because Git diff omits them. Run exact-byte preservation postflight.
`verify.ps1`, DB and live GCS tests are expected SKIPPED. Whole-worktree
whitespace is outside this scoped route because of the previously observed
candidate budget. Permit at most one rerun of an unchanged failed tool
after diagnosing a transient failure, with the first receipt preserved.
This does not permit worker replay or retry of an ambiguous attempt.
After a bounded fix, run affected checks again. An unresolved mypy
loader error, failed required command or unexpected skip blocks review.

### Evidence binding and carry-forward

Write sanitized scratch receipts under `$Run/evidence/` for commands,
fixture events, exit/limits, dispatch counts, durable journal revisions,
reservation disposition, canonical references and raw readback outcomes.
Index every authored harness and retained receipt using path relative to
`$Run`, byte size and SHA-256, plus exact tool, interpreter, dependency
and wheel hashes. Record the run root, manifest and its hash in the
in-repo ExecPlan/handoff. The independent reviewer rehashes the external
artifacts and verifies coverage against that index. Preserve the scratch
evidence until review and scoped Human Acceptance complete.
[Review schema v2](../reviews/README.md#binding-schema-v2-and-durable-archives)
and `capture_review_snapshot.py` archive repo-relative subjects only.
Bind the four in-repo planning/handoff paths below in v2. Their embedded
external manifest pins the scratch evidence. Review-record creation and
archive capture require separate authorization.

| Adopted rows | Carry-forward disposition |
| --- | --- |
| A01–A03 | Cloud Gate A remains APPROVED — CONDITIONAL. This draft alters no architecture decision. |
| B01–B06 | **Zero Gate B credit.** B04 real wire, real-host B05, target controls and all other Gate B proof remain open. |
| C01–C02 | Existing accepted O1 offline proof retains its original scope. |
| C03–C09 | Existing O2/M3-008 evidence retains its original scope. Proposed fixture evidence may cover selected cases after review. Target conformance remains open. |
| C10–C11 | Existing matrix applies. No new credit, activation or fallback qualification. |

All 20 rows remain governed by the [adopted matrix](../work-packages/product-4.2b/artifactstore-cloud-mvp.md#acceptance-matrix).
F-B04-05, Gate B/C, M3-002 and Product M3 acceptance remain open.

### Impact, resumption and proposed grant

Baseline `main`, HEAD `ed130e05f63c0e278f1f022c5aa1ae82c274adda`,
tree `0cea99b0829190bfff2f9a30ec3ea7fa696de586`, empty cached diff,
raw index SHA-256
`8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96`.
Protect accepted O1/O2/M3-008 code/tests and evidence, Dataset and all
other code/tests, `pyproject.toml`, `uv.lock`, repo `.venv`, pinned
external environment, review records/archives and unrelated dirty work.
The only repo write subjects are this ExecPlan,
`docs/plans/checkpoint-4.2b-tasks.md`, `docs/current.md` and
`docs/agent/current_stage.md`. Future updates within those paths are
additive evidence and permitted task/navigation transitions after their
gates. Keep existing task entries and adoption evidence intact.
Resume by rechecking HEAD, raw index, protected and subject hashes,
adopted scope, child mapping, run identity, journal and independent
oracle, live owned workers and spent retries. Preserve partial evidence.
Reopened or ambiguous cases never send POST. Stop on scope, identity
or effect uncertainty.

> After independent Plan Re-review and Human Adoption of the exact r02
> subject and M3-009 mapping, apply the maintainer's existing conditional
> grant to one test-only scratch candidate for F-B04-01–04. At fresh P1,
> admit only the specified pinned interpreters, scratch paths, read-only
> inputs, process and retry bounds, commands and four evidence paths.
> Permit ordinary in-scope corrections and affected checks. Stop at one
> consolidated Independent Implementation Review or a mandatory blocker.
> No production integration, dependency/lockfile changes, actual
> credentials, network to GCS, Billing, DB or Git recording/publication.

**Stop at Independent Plan Re-review of r02.** M3-009 remains a proposal.
M3-002 remains TODO. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

## M3-008 closure

[Human Acceptance](checkpoint-4.2b-tasks.md#m3-008-human-acceptance) closes M3-008 as **DONE**
for the test-only offline fixture, with NOTE-M3-008-01–04 carried forward.
The [review archive](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b05-fixture-impl-2026-11-10-r01.json) retains the exact six reviewed subjects.
The previous handoff below records the review-time state. Real-host B05
and Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED. SECURITY HOLD
ACTIVE. No new work is selected.

## M3-008 verification and review handoff

**READY_FOR_REVIEW** for the test-only scope. The Windows fixture launches
real child processes in fresh, workspace-local pytest roots with a minimal
environment and a bounded combined output pipe. The supervisor checks
committed bytes before continuing across barriers, kills and reaps only
the owned child, and independently supplies identity, revision, fence and
the synthetic discovery transcript to fresh workers.

The 12 scenarios produced 28 child-run receipts. They cover process
termination before intent commit, after intent commit before create, after
one modeled create before pin, and after pin commit. Reopen preserves
reservation and exact decimal pin, and never repeats create. Empty,
incomplete, multiple or mismatched evidence stays unresolved. Valid older
snapshots, stale fence, wrong journal and corrupt data are rejected with
journal and effect bytes preserved.

Scoped verification on the final fixture hashes: Ruff lint and format
**PASS / 0**, strict mypy **PASS / 0** on two files, and offline pytest
**PASS / 0** with 392 passed. The first static run identified import ordering
and a missing qualification field in the typed fixture candidate. Those
were corrected within the two admitted paths and all checks rerun.
The pytest invocation supplies the approved fresh basetemp. DB and live
conformance are outside this test-only receipt.

[Local verification receipts](../../.tmp/cloud-b05-offline-fixture/receipts-m3-008)
bind the exact commands, child PID/exit, state hashes and final six-subject
manifest. Stop at Antigravity Independent Implementation Review, then
separate Human Acceptance. The fixture demonstrates process restart only.
Actual host B05, production durability/fencing, Cloud Gate B/C and Product
M3 acceptance remain separate. SECURITY HOLD ACTIVE.

## M3-008 adoption and P1 admission

The maintainer accepts [Antigravity Plan Review r01](../reviews/4.2b-cloud-artifactstore/cloud-offline-b05-fixture-plan-2026-11-10-r01.md),
**PASS WITH NON-BLOCKING NOTES** and NOTE-B05-01–04 for the
[exact four reviewed subjects](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-b05-fixture-plan-2026-11-10-r01.json).
The [canonical adoption](checkpoint-4.2b-tasks.md#m3-008-human-adoption-and-p1)
reactivates the existing grant only for M3-008. The reviewed supplement
below retains its original bytes. This overlay controls current status.

**P1 PASS before implementation.** M3-007 is accepted and DONE. Exact
record/archive, official recording receipts and live subjects matched.
Baseline and current Governance passed. Confirmed both paths absent and
the existing Windows Python 3.12.10, Ruff, mypy and pytest toolchain. An
isolated child startup check with a minimal environment passed. The
workspace-local basetemp route is ignored, and will use fresh run roots.

| DoR element | Admitted scope |
| --- | --- |
| Outcome | Test-only real-process crash/restart fixture and per-case evidence. |
| Authority | Adopted supplement, r01 and NOTE-B05-01–04, surviving B05 grant and adopted recovery invariants. |
| Boundary | Exactly two test files plus additive taskboard/ExecPlan/navigation receipts. No production or O1/O2 edits. |
| Invariants | Acknowledged fixture-local commit, exact pin/reservation, independent oracle, recovery without create and fail-closed rejection. |
| Preconditions | Exact baseline, Governance PASS, accepted O2, two absent paths and the existing Windows toolchain. |
| Acceptance | All adopted crash and negative cases under the specified subprocess, data and time limits. |
| Verification | Scoped offline Ruff, strict mypy and pytest, Governance and protected-path/index postflight. |
| Review | Stop at Antigravity Independent Implementation Review and scoped Human Acceptance. |

Impact: this test-only fixture has no Dataset, Workflow, cloud or production
journal call path. Preserve all accepted evidence. Tool receipts and exact
pins go in a workspace-local ignored journal. On interruption, reconcile
actual file hashes, owned child cleanup and remaining retry authority
before proceeding. Real-host B05 remains part of Gate B qualification.
Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

## B05 offline fixture admission supplement

**Draft · Independent Plan Review pending.** Canonical planning mapping
[4.2B / M3-008](checkpoint-4.2b-tasks.md#m3-008--b05-offline-crashrestart-fixture)
has one direct dependency, accepted M3-007. M3-006 is transitive. The
earlier B05 fixture implementation grant survives within its original
scope. It becomes usable for M3-008 after Human Adoption of this exact
supplement and separate P1 PASS. There is no selected task. This supplement
does not change the qualification scope of
[B05 on the actual target](../work-packages/product-4.2b/artifactstore-cloud-mvp.md#acceptance-matrix),
Cloud Gate A, Gate B/C, the 20 criteria, O1/O2 or any live authorization.

### Scope and authoritative requirements

The fixture exercises the adopted [intent and recovery protocol](checkpoint-4.2b-cloud-artifactstore.md#protocol-and-recovery)
through local process termination and fresh-process recovery. Apply the
adopted rules for journal identity, current fence, exact operation/attempt/key,
reservation, known generation, complete discovery and full SHA-256/length
readback. The [adopted amendment](checkpoint-4.2b-cloud-offline-amendment.md#o2-acceptance-and-closure)
keeps O2 in memory. M3-008 adds separate test-only evidence for modeled
process restart and does not substitute for a qualified spool/journal,
actual host fencing, storage durability or wire behavior.

Exact future code/test subject paths:

- `tests/unit/_cloud_artifact_restart_fixture.py` — standalone stdlib child and fixture-local state I/O.
- `tests/unit/test_cloud_artifact_restart_fixture.py` — supervisor, scenarios and assertions.

Only additive execution receipts in this ExecPlan and existing handoff,
with authorized taskboard/status and derived binding updates, are allowed
outside the two test files. Preserve O1/O2, Dataset, ext4 and all retained
records. No production journal/adapter, SDK, fake transport extension,
new dependency, configured artifact root, DB, cloud, Billing, credentials,
network, Git recording or publication.

### Fixture commit boundary and independent oracle

Use a fixture-only, versioned JSON snapshot under the supervisor's temporary
root. Its committed state binds the journal ID and revision, fence,
operation/attempt/target/key, marker, sealed size and SHA-256, reservation,
phase and optional generation as an exact decimal string. Publish an entire snapshot by writing a
same-directory temporary file, flushing it and calling `os.fsync`, closing
it, then `os.replace` into the committed name. The worker may signal
`COMMITTED` only after replacement succeeds. The supervisor checks the
committed file's bytes and the expected revision before allowing a later
fault barrier. Recovery opens the committed name only. A temp file, partial
state or unacknowledged event is insufficient proof for these scripted
cases. This boundary tests persistence across child process termination on
the named Windows filesystem. Power-loss, filesystem cache and production
commit guarantees are outside the fixture.

The supervisor holds the expected journal identity, minimum committed
revision and current fence **outside** the worker journal. It supplies these
inputs independently to each replacement child, based on the supervisor's
script and acknowledged transitions. Never derive the oracle from the
journal under test. For rollback, replace the committed file in the
disposable fixture with a byte-valid older snapshot after a later commit
was observed. For stale fence, supply a former lease and retain the current
supervisor fence. Both must fail closed without create or reservation release.
A separate fixture-owned effect ledger models provider visibility. The
worker writes an exclusive synthetic create receipt at the effect barrier.
The supervisor inspects that receipt independently of the journal and
supplies a complete/incomplete exact-key discovery transcript. Recovery
may inspect that transcript and pinned bytes. It cannot issue a create,
including when a discover result is empty, incomplete or contradictory.

### Acceptance and fault points

| Scenario | Observable result in a fresh child |
| --- | --- |
| Before intent commit | Terminate at a barrier before replacement, with an uncommitted temporary snapshot present. Committed state is absent for this operation. No create receipt or reservation is invented from the temporary file. |
| After intent commit, before create | Terminate after supervisor verifies the acknowledged intent, while create count is zero. Recover the exact intent and reservation. No pin and no automatic create. An empty discovery leaves the attempt unresolved. |
| After modeled create, before pin | Terminate after observing one exclusive effect receipt, before worker receives or persists a generation. Restart with the intent/reservation intact. Recovery leaves the write count at one. A pin is admitted only for one candidate in a complete exact-key transcript, matching target, attempt marker, length, retention evidence and full pinned byte SHA-256. Persist an admitted pin through the same commit boundary and verify it on another reopen. Zero, multiple, incomplete or mismatched evidence stays unresolved with the reservation held. |
| Already committed pin | Terminate after a known pin is committed. Restart preserves pin and reservation exactly. A different generation is rejected even when other metadata matches. |
| Rollback, stale fence and corrupt state | A byte-valid older revision, wrong journal identity, stale lease or corrupt snapshot cannot advance recovery or release reservation. Prove journal/side-effect bytes unchanged after rejection. |

Use real separate Python subprocesses for crash and recovery and deterministic
barriers rather than sleeps. Observe PID/exit, hashes of committed snapshots,
exact generation, reservations and create receipt count. The supervisor
terminates and reaps only its own live child. Use bounded waits and preserve
sanitized output on failure. No fixture case may claim that an absent
provider response proves no remote write or grants capacity reclamation.

### P1, resources and verification

Use the existing Windows Python 3.12 environment. Launch children with
`sys.executable -B -I` and a minimal environment allowlist, without passing
credential values. Keep the child working directory and all data under one
pytest temporary root per case, scoped under an approved workspace-local
`--basetemp` at `.tmp/cloud-b05-offline-fixture/pytest-<unique-run-id>`. Verify
the resolved root stays in the workspace and is fresh before invoking pytest.
No shell launch, real provider or configured data root.
Fixture-only limits are one live worker at a time, at most 12 scenarios and
five child launches per scenario, 30 seconds per child and 600 seconds for
the fixture suite, at most 16 files and 256 KiB per scenario, at most 4 KiB
for synthetic artifact data, and at most 64 KiB combined stdout/stderr per
child. Logs retained after execution go in a task-owned ignored workspace
receipt directory, outside the case roots. Abort and reap on timeout or output overflow. No worker-managed
retry. Allow one rerun of an unchanged failed check only after diagnosing
a transient tool issue. Ordinary in-scope code fixes and affected reruns
remain covered by the surviving grant.

After Human Adoption, run fresh P1 against the exact mapping, grant, baseline,
Governance, two absent/approved paths, Windows build, workspace temp root,
resource bounds and DB-free fixture/test route. Execute scoped Ruff lint and
format, strict mypy and pytest on the two files as applicable, plus the
accepted Cloud O1/O2 and local/architecture regressions with existing
`uv run --offline --no-sync`. Use the installed `python -m mypy` entry point
if needed. Capture exact commands, exit codes, source hashes, per-case crash
receipts and baseline/whitespace/Governance postflight. Full DB and live
conformance checks remain outside this fixture grant.

Stop at Independent Implementation Review of the exact fixture/test and
handoff subjects, then separate Human Acceptance. If P1 or a mandatory
check fails, stop at that blocker. This draft itself stops at
**Independent Plan Review**. No test file is created before Human Adoption.

### Admission recovery QA

Baseline PASS at `ed130e05f63c0e278f1f022c5aa1ae82c274adda`, with empty cached diff and the index
matching O2 closure. Pre-edit Governance **PASS / 0** with 73 snapshots,
5 historical warnings and zero errors. Scoped planning QA **PASS** for the four
planning files, stage binding, local links, all five scenario rows, scoped
and cached whitespace, and 1,157 protected paths. No fixture exists.

## O2 acceptance and closure

**M3-007 DONE** for synthetic offline C03–C09 after the [maintainer decision](checkpoint-4.2b-tasks.md#m3-007--o2-human-acceptance)
accepting O2 Independent Implementation Review r01 and NOTE-O2-01–04 for
the exact six archived subjects. The prior READY_FOR_REVIEW handoff below
is historical. O1 and O2 close the two adopted offline slices. The
in-memory decisions and private verification evidence establish neither
durable restart nor live qualification. Inventory reconciliation and safe
capacity release remain future work. Dataset remains local-only. No new
task is selected or authorized by this closure. Cloud Gate B/C NOT
SATISFIED, Product M3 NOT APPROVED and SECURITY HOLD ACTIVE.

[Closure journal](../../.tmp/cloud-offline-o2-acceptance-20261110)
holds preflight, Governance and preservation receipts.

## O2 verification and review handoff

**M3-007 / O2 READY_FOR_REVIEW.** The private model consumes O1's
accepted exact GCS reference matcher. It reserves modeled storage, request
classes and egress under a fenced in-memory journal before the conditional
create. It binds one exact generation, requires matching locked retention
evidence and checks full raw SHA-256 and length to EOF. It emits only
synthetic verification evidence.

Recovery retains unresolved reservations across period changes. It never
issues another create. An authorized recovery requires complete bounded
discovery, exactly one matching attempt marker, the same previously bound
pin when present, and a fresh pinned readback. The modeled meter charges
a discovery listing as Class A and metadata/data reads as Class B. This
model conservatively retains reservations without a reconciliation/cleanup
operation. It does not establish durable journaling, actual host fencing,
SDK wire behavior, provider controls, or deployment eligibility.

| Check | Result |
| --- | --- |
| O1 closure and O2 P1 | **PASS**, separate gates. Closure Governance exit 0 with 72 snapshots and five historical warnings. Postflight preserves accepted O1 bytes and evidence. |
| O2 scoped Ruff | **PASS / 0** for lint and format on the two authorized files. |
| O2 strict mypy | **PASS / 0** on two files via the installed `python -m mypy` entry point. The first run identified typed fixture issues, corrected only in the O2 test file. |
| O2 scoped pytest | **PASS / 0**, 380 tests. Includes one-create, malformed/wrong pin, retention, raw full EOF integrity, ambiguity, stale fence/journal, quota, meter drift, rollover and accepted O1/Dataset/S1/S2/architecture regressions. |
| O2 Governance | **PASS / 0** on the final source/test hashes, 72 snapshots and five historical warnings. O1 r01 still resolves from its retained archive. The earlier run overlapped the test fixture correction and failed its unchanged-input assertion, so it supplies no final evidence. |
| Standard runner, DB and live conformance | **SKIPPED** under the adopted scoped offline receipt. Exact target and full Gate C evidence remain required. |

The [local journal](../../.tmp/cloud-offline-o2-20261110) contains exact
commands, raw results and final review pins. Stop at O2 Independent
Implementation Review, then separate scoped Human Acceptance. Dataset
remains local-only. Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

## O2 P1 admission

**M3-007 / O2 IN_PROGRESS.** M3-006 is DONE under the exact accepted O1
review. Closure Governance and byte/whitespace postflight passed before this
separate admission. The [consolidated grant](checkpoint-4.2b-tasks.md#cloud-offline-amendment--human-adoption-and-execution-grant)
covers O2 without a new grant. No additional lane is selected.

| DoR element | O2 admission evidence |
| --- | --- |
| Outcome | Private GCS publication/recovery decision logic with a scripted fake and synthetic evidence. |
| Authority | Adopted amendment and r02, accepted O1 r01 with NOTE-O1-01–04, Cloud Gate A and offline C03–C09. |
| Change boundary | Only the two mapped O2 source/test files plus additive handoff. O1, Dataset, ext4, S1/S2/S3 and retained review evidence are protected. |
| Invariants | Journal/fence and reservations before create, one conditional write, exact pin, immutable retention proof, full uncached raw SHA-256 readback and fail-closed recovery. |
| Preconditions | O1 acceptance, closure postflight PASS, exact source paths absent, Windows Python 3.12.10 and existing Ruff 0.16.10, mypy 2.4.0 and pytest 9.1.1. |
| Acceptance | Synthetic success and failure matrix including ambiguous writes, stale identity, lost/rolled-back journal, races, quota, meter drift and rollover. No official Dataset descriptor or runtime activation. |
| Verification | Scope the offline Ruff, strict mypy and affected pytest commands to O2 plus O1 and adopted regressions. Keep commands and hashes in the local journal. |
| Review stop | O2 Independent Implementation Review, then separate human acceptance. Gate B/C and all 20 criteria still apply to Cloud M3. |

### O2 impact and conflict analysis

Consume the accepted O1 lexical matcher as a pure boundary. The model uses an
in-memory journal/fence and scripted clock/meter. They cannot establish real
durability or target qualification. Imports and fixtures were checked for
the DB-independent route. Use existing dependencies with uv offline/no-sync,
no pytest plugin autoload, and workspace-local cache and fixture output.
The full runner's database-target settings inspection remains outside the
adopted offline receipt. Protect the raw index and prior review archives.
On interruption, reconcile actual effects, hashes and the current selected
task from the [O2 local journal](../../.tmp/cloud-offline-o2-20261110) before
resuming. Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

## O1 acceptance and closure

**M3-006 DONE** for offline C01–C02 after the [maintainer decision](checkpoint-4.2b-tasks.md#m3-006--o1-human-acceptance)
accepting the exact six-subject Independent Implementation Review r01 and
NOTE-O1-01–04. The O1 source, tests and retained evidence are byte-pinned.
O2 remains unselected until closure postflight and separate O2 P1 PASS under
the existing grant. The O1 READY_FOR_REVIEW evidence below is historical.

## Human adoption and execution authorization

The maintainer accepts [Antigravity review r02](../reviews/4.2b-cloud-artifactstore/cloud-offline-amendment-plan-2026-11-09-r02.md),
its **PASS WITH NON-BLOCKING NOTES** verdict and NOTE-AMEND-01–04, and adopts
the exact [two-subject archive](../review-snapshots/4.2b-cloud-artifactstore/cloud-offline-amendment-plan-2026-11-09-r02.json).
The [canonical grant and mapping](checkpoint-4.2b-tasks.md#cloud-offline-amendment--human-adoption-and-execution-grant)
authorize O1 and O2 offline subject to their separate P1 and acceptance gates.
This overlay controls current status. The reviewed draft below is preserved.
O1 maps to M3-006 and O2 to M3-007. O1 is READY_FOR_REVIEW and O2 is unselected.

### O1 P1 admission

**PASS** before source/test edits. Windows with existing Python, uv and test
tools confirmed (Python 3.12.10, Ruff 0.16.10, mypy 2.4.0 via
`python -m mypy`, and pytest 9.1.1). Governance preflight PASS / 0 with 71
snapshots, five historical warnings and zero errors. The official r02 receipt
sequence and exact live archive subjects matched. Use repository-local uv cache, no sync or network, disabled
Python bytecode writes and scoped test/cache outputs. The four authorized
source/test paths were absent. The two O2 paths remain excluded from this slice.
Fixtures and imports of the named unit and architecture tests were inspected.
Full runner reads Settings for database target safety and stays outside this
offline grant. Use the adopted scoped receipt under NOTE-AMEND-04.

| DoR element | O1 evidence |
| --- | --- |
| Outcome | Pure cloud URI parser and exact trusted synthetic identity matcher. |
| Authority | Exact r02 archive, human adoption/grant, Cloud Gate A, ADR 0002 and offline C01–C02. |
| Change boundary | The two O1 files below, plus additive governance/handoff evidence. No Dataset, Infrastructure, test fixture, dependency or O2 edits. |
| Invariants | Lossless pin, canonical encoding and UUID/key syntax, exact provider/bucket/producer matching, local-only Dataset and no runtime I/O. |
| Preconditions | Baseline and current Governance PASS, r02 receipts and live subjects verified before adoption, existing offline test toolchain, approved mapping and grant. |
| Acceptance | Positive canonical round trips, fail-closed wrong/unknown target or identity, malformed syntax and Dataset/S1/S2 regressions. |
| Verification | Scoped Ruff, strict mypy, unit/contract/architecture pytest, Governance and byte/whitespace checks. |
| Review and completion | Stop for Antigravity Independent Implementation Review and separate human acceptance. O2 remains unselected. |

### O1 verification and review handoff

**M3-006 / O1 READY_FOR_REVIEW.** The pure common helper checks canonical
pinned GCS and S3 references and matches an explicitly supplied trusted
target and Workflow/operation/publication IDs. GCS generation stays a decimal
string to preserve precision. S3 decodes once and must re-encode to the exact
original query value. No production reader or Dataset entry point was wired.

| Check | Result |
| --- | --- |
| Scoped Ruff lint and format | **PASS / 0** on both O1 files. The initial test line-length and format findings were corrected in the O1 test and the checks were rerun. |
| Strict mypy | **PASS / 0**, two source files. Windows Application Control blocked the launcher during preflight. The same installed mypy ran via `uv run --offline --no-sync python -m mypy`. |
| Scoped pytest | **PASS / 0**, 333 tests. Includes cloud round trips and rejection cases, offline import/call guard, actual Dataset local-only descriptor regression, accepted S1/S2 and architecture tests. |
| Governance | **PASS / 0**, 71 snapshots, five historical warnings, zero errors. Both amendment review bindings resolve from the retained archives. |
| Standard runner, DB and live conformance | **SKIPPED** under the adopted scoped offline receipt. The full runner reads database-target settings. C10 and exact-target conformance remain separate. |

[Local verification receipts and review pins](../../.tmp/cloud-offline-o1-20261110)
include the exact commands, raw outputs, source hashes, postflight and P1
baseline. Reviewed amendment bytes, accepted evidence, Dataset code and raw
index are protected. The two O1 implementation files and this bounded
adoption/P1/handoff are the review subject. The review stop is Antigravity
Independent Implementation Review, then separate scoped Human Acceptance.
Do not activate O2 until that acceptance is recorded and O2 P1 passes.

### Impact and conflict analysis

The common helper exposes lexical identity and compares caller-supplied trusted
target/IDs without asserting real target qualification. Existing Dataset
commands and snapshots keep their local-only grammar. No owner, runtime reader,
state, persistence or trust boundary changes. The ordering exception covers only
O1 and O2 offline. Real B/C evidence and all 20 criteria still bind Cloud M3.
Worktree preimages and the raw index are pinned in the local O1 journal. Only
the canonical taskboard, derived stage pin, additive handoffs and the two O1
source/test files are in this slice's write scope. On interruption, check
actual diffs, archive bindings, retained tool output and the current task status
before resuming. A changed prerequisite or mandatory failed check blocks review.

**DRAFT · 2026-11-09 (Asia/Bangkok) · planning only · Independent Plan Review pending.**
Cloud Gate A APPROVED — CONDITIONAL for GCS Standard `us-central1`.
Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED. SECURITY HOLD ACTIVE.

## Authority, baseline and impact

The maintainer directs a narrow planning amendment for pre-B offline work,
starting with C01–C02, followed by GCS logic that needs no credentials.
This grant covers this proposal, its handoff and documentation QA. Review,
human adoption, canonical mapping and a future execution grant are separate.

The governing [Cloud ExecPlan sequence](checkpoint-4.2b-cloud-artifactstore.md#next-package-sequence)
and [adopted Work Package](../work-packages/product-4.2b/artifactstore-cloud-mvp.md#ordered-packages-and-gate-map)
require reviewed Gate B before Cloud reference compatibility. This proposal
changes that ordering for the two bounded offline slices below, subject to
human adoption. It creates no global exception to the
[task execution contract](../agent/task_execution_contract.md#definition-of-ready)
or [P1](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary).
Review binds this draft and its additive current handoff. The accepted ADR,
taskboard, cloud plan, matrix, archives and ext4/S1/S2/S3 evidence retain their
authority and reviewed bytes. The human adoption record would identify the
exact ordering exception and bind the canonical child mappings.

Baseline `main` at `ed130e05f63c0e278f1f022c5aa1ae82c274adda`, cached diff
empty, six modified tracked paths and 1,142 untracked paths before this draft.
Raw index SHA-256
`8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96`.
Pre-edit Governance **PASS / 0**, 69 snapshots, 5 historical warnings, zero errors. The Cloud r01 archive resolved with its adopted hash. Edit scope is this new plan and a prepend to
`docs/current.md`. Pre-existing work, including the remaining five modified
tracked files, is protected.

### Provider disposition

**GCS remains the target. B2 NO-GO as primary on the evidence already
reviewed.** Native B2 creates another version on upload to the same key.
B2 S3 PutObject documentation did not establish atomic create-if-absent.
Unique keys and publisher fencing cannot retract a request already sent
before fence loss. A later same-key write can still race with that request.
This is a documentation-based disposition. There was no provider probe.
Retain AWS S3 as separately qualified fallback per ADR 0002. Provider
research ends here.
[Prior Native B2 version evidence](https://www.backblaze.com/docs/cloud-storage-file-versions),
[prior B2 PutObject evidence](https://www.backblaze.com/apidocs/s3-put-object).

## Proposed change to admission

After Independent Plan Review, human adoption of this exact scope and
approved canonical mappings, allow **O1 then O2** to enter P1 before GCS Gate B.
These are draft slice labels, not task IDs. Independent Implementation Review
and scoped human acceptance of O1 remain a dependency for O2. Their offline
acceptance closes only the mapped offline slice. Real I/O, runtime activation,
target binding, cloud publication, and all dependent integration still need
valid Gate B and their own grants. Gate C conformance and separate human M3
acceptance still follow the full adopted matrix. All 20 rows **A01–A03,
B01–B06 and C01–C11** remain mandatory in their reviewed scopes. No local
result can satisfy a live-target row, cover S3 qualification or authorize
publication. No change to D1–D4, Q1, reference format, provider priority,
4 GB aggregate storage, 32 MB/object, monthly 4,000 Class A / 40,000 Class B /
80 GB outbound maxima or the included 10% recovery reserve. Lower proven
account headroom still governs live admission.

| Slice | Proposed editable paths and owner | Deliverable and stop |
| --- | --- | --- |
| **O1 — Cloud reference compatibility, offline** | `src/ai_lifecycle/common/artifact_reference.py` and `tests/unit/test_cloud_artifact_references.py`. Shared pure Core grammar, with Dataset retaining descriptor and producer validation ownership. | Implement/test pure canonical parsing and matching against trusted inputs for C01 and boundary evidence for C02. Preserve the existing local parser and public DTO behavior. Stop at O1 Independent Implementation Review, then scoped human acceptance. |
| **O2 — GCS publication decision logic, offline** | `src/ai_lifecycle/infrastructure/_artifact_store_gcs_offline.py` and `tests/unit/test_artifact_store_gcs_offline.py`. Infrastructure owns the private seam and synthetic outputs. | Implement/test decisions against a typed in-process fake transport and test journal/clock. Consume O1's accepted parser. Stop at O2 Independent Implementation Review, then scoped human acceptance. |

### O1 boundary

Use the [adopted pinned grammar](../adr/0002-artifactstore-cloud-mvp.md#proposed-decision)
for `gs://` and `s3://` references. Check canonical UUIDs and fixed key shape,
strict query parameters, lossless positive decimal GCS generation and strict
opaque S3 VersionId percent encoding. Check the exact expected bucket and
producer/Workflow/publication IDs using injected trusted values. Reject unknown
or unqualified synthetic targets, aliases, duplicate qualifiers, path escapes,
mutable/latest references, and malformed encoding. Test large generation values
and canonical round trips. Existing local staging/prepared grammar and accepted
S1/S2 files and tests are regression inputs.

Dataset's current `_published_identity` guards the descriptor, command,
artifact snapshot and completion aggregate. Keep those entry points local-only
for this offline slice. Enabling cloud acceptance there before runtime target
controls could admit cloud-shaped input to Dataset completion. The pure helper
prepares the cloud logic while keeping current call paths closed. After Gate B,
a separately granted integration must exercise these actual Dataset callers,
including historical local references, as part of final C01/C02. No DB schema,
backfill or ownership change.

### O2 boundary

Use immutable synthetic byte snapshots, SHA-256/length, scripted qualification
and narrow typed fake inputs/outputs. Model one ordered path: validate target
and candidate, reserve budget and record intent, emit at most one synthetic
create request with `ifGenerationMatch=0`, bind response generation, validate
version-specific retention evidence and stream a synthetic pinned response to
EOF. A fake success yields only private verification evidence. It cannot
construct or return an official Dataset descriptor. No SDK, socket, credentials,
real retention check, runtime wiring, plugin invocation or settings import.

Fault tests cover missing or stale qualification, wrong/missing generation,
wrong retention or expired protection, truncated or same-length corrupted
readback, conflict and lost response. For timeout followed by absence or late
success, retain reservation. Recovery may proceed only on exact attempt
evidence and a fresh complete pinned readback. Multiple candidates, mismatched
marker, unknown effects, lost/stale journal and exhausted budget fail closed.
Use modeled admission races, exact caps, late meters and period rollover.
A fake fence, journal or transcript cannot prove actual host fencing, durable
spool restart or SDK wire semantics. B05, the real SDK/transport and qualified
conformance stay in later work.

## Dependencies, P1 and consolidated grant

The proposed package order is adoption and mapping → O1 P1 → O1 offline QA →
independent review and scoped acceptance → O2 P1 → O2 offline QA → independent
review and scoped acceptance. B01–B06 remain an independent future lane with
exact resource and operation authority. The package stops at the first
mandatory gate or blocker. A consolidated grant can survive the O1 review
pause for O2 only if it expressly covers both slices and O1 acceptance and
fresh O2 P1 are recorded. Implementation does not authorize review recording,
review verdicts or human acceptance.

Before each slice, record the exact canonical mapping, eight DoR elements,
baseline/diff and protected work, adopted amendment and grant, source/test
paths, platform/build, evidence destination and safe resume point. Refresh
Impact & Conflict Analysis on changed inputs. DoR remains incomplete pending
adoption, mapping, grant and environment confirmation. Use the checkpoint
implementation and verification skills when their future scopes apply.

Proposed wording for a separate future human grant:

> After Independent Plan Review and human adoption of the exact amendment
> revision, authorize O1 and O2 under their approved canonical mappings,
> ordered dependencies and four listed source/test paths. Authorize scoped
> offline checks and additive ExecPlan/handoff evidence for this package.
> Use one confirmed local Python 3.12/uv environment with existing dependencies,
> isolated fixtures and no network. Permit ordinary in-scope fixes and
> affected reruns, with one bounded retry of an unchanged failed tool check
> after diagnosing a transient issue. Stop at O1 Independent Implementation
> Review and wait for scoped human acceptance before O2 admission. On that
> acceptance and fresh P1 PASS, the grant covers O2 through its independent
> review handoff. No new dependency, image pull, cloud/API operation, credential
> use, Billing, provision, DB, stage, commit, push or publication.

Windows with the existing Python 3.12/uv environment is the default.
Planning preflight observed Python 3.12.10, uv 0.12.23 and an existing
`.venv/Scripts/python.exe`. P1 still verifies that environment's test tools
and isolation before running them. WSL or
Docker can run the same pure tests only with an already available compatible
environment, explicitly selected for P1, with network disabled and no secrets
or production mounts. No platform is required to emulate GCS. An unavailable
environment blocks that execution lane. A Windows PASS says nothing about
ext4 or a future Linux host. No DB fixture, configured artifact root, or live
spool is needed.

## Verification and matrix carry-forward

For future offline execution, run the following for each slice with the exact
two approved source/test paths in place of `<slice paths>` and its test path
in place of `<slice test>`. Inspect fixture imports before invoking pytest.
Use existing locked dependencies only. Verify the new tests reject socket and
credential discovery calls, and keep test bytecode/cache writes inside the
approved workspace or fixture scope.

```text
uv run --offline --no-sync ruff check <slice paths>
uv run --offline --no-sync ruff format --check <slice paths>
uv run --offline --no-sync mypy --strict <slice paths>
uv run --offline --no-sync python -m pytest -q --tb=short <slice test> tests/unit/test_preprocessing_contracts.py tests/unit/test_artifact_store_references.py tests/unit/test_artifact_store_platform.py tests/unit/test_artifact_store_protocol.py tests/architecture/test_import_boundaries.py
python -B scripts/check_agent_state.py
git --no-optional-locks diff --check -- <slice paths>
git --no-optional-locks diff --cached --check
```

Run O1's tests again for O2. Check whitespace of new untracked files directly.
Retain actual command, build, scope, exit status and sanitized evidence in
the approved handoff. Use `& .\scripts\verify.ps1` in Windows PowerShell 5.1
as required by repository verification policy when its reviewed mode is within
the grant. The current runner inspects settings for database-target resolution.
P1 must confirm the runner's exact inputs and credential/configuration
effects before invoking it. If that invocation is outside the grant, record
the runner as blocked and retain scoped results. DB checks stay skipped without
exact target authority. A blocked mandatory check remains a review blocker
unless the adopted amendment explicitly permits the scoped offline receipt
for the offline milestone. The proposal permits that receipt for O1/O2 only.
The complete C10 runner/conformance obligations remain at their applicable
later gates.

| Matrix coverage | What can be credited offline | Required later evidence |
| --- | --- | --- |
| A01–A03, B01–B06 | Existing Gate A review/adoption evidence. No new B credit. | Actual GCS qualification and independent Gate B review/human decision. |
| C01–C02 | O1 pure grammar and provenance checks, local regressions, import and negative boundary evidence. | Qualified target resolution and runtime integration through actual Dataset guards and production call paths. |
| C03–C09 | O2 synthetic sealing, sequencing, retention and hash checks, modeled races, recovery and quota rejection. | Actual client/target/build, durable spool/fence, wire, measured retention/readback, and failure and operator recovery evidence. |
| C10–C11 | Scoped static and offline test receipts only. S3 lexical coverage contributes to C01. | Complete C10 verification and independent conformance review. C11 remains mandatory and requires separately qualified S3 evidence. Overall Cloud M3 acceptance must account for all 20 rows. No GCS evidence substitutes for C11 and this amendment creates no fallback activation authority. |

## Progress

- [x] Inspect Git baseline, adopted scope and affected code/test boundaries.
- [x] Draft narrow ordering amendment, two slices and conditional grant.
- [x] Complete planning QA for the exact draft and additive handoff.
- [ ] Independent Plan Review.
- [ ] Human adoption, canonical mapping and separate execution grant.
- [ ] P1 and scoped offline implementation within the future grant.

## Surprises & Discoveries

The Dataset command is only one of several readers of the published-reference
grammar. Snapshot and completion aggregate guards also use it. A pre-B change
to the public validator would affect more callers than the pure lexical
work needs. Isolating the parser leaves the actual activation boundary
available for later qualified integration.

## Decision Log

- Human direction retains GCS and closes further B2 research at NO-GO on
  existing evidence.
- Proposal changes dependency timing for exactly two offline slices. It keeps
  O1 acceptance before O2 and defers runtime activation and real effects.
- Proposed P1 environments use existing dependencies. The scoped offline
  verification receipt applies only to these slices if adopted.

## Outcomes & Retrospective

- **PASS** — checked 7 local links and anchors, UTF-8 and scoped/cached
  whitespace, and all 20 adopted matrix rows.
- **PASS** — protected path/status/content manifest matched for all 1,147
  paths. HEAD, raw index and all 295,913 pre-existing handoff bytes matched.
- **SKIPPED** — code, DB and live conformance checks are outside this
  planning grant. This is author QA for the plan.

**Next action:** Independent Plan Review of this proposal and the
[additive handoff](../current.md#cloud-m3-offline-amendment--planning-handoff).
The reviewer should verify the change in dependency timing, the C01–C11
offline/live evidence split, runner scope, the public DTO activation boundary,
and the grant's behavior at the O1 review pause. Review remains separate from
adoption and execution. Cloud Gate B/C NOT SATISFIED. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.
