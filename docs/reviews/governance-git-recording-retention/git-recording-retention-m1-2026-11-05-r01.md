# Independent review: governance-git-recording-retention (M1 Retention Implementation & GOV-CE Supplement)

- Review ID: `git-recording-retention-m1-2026-11-05-r01`.
- Qualified task: **governance-git-recording-retention — M1 Retention Implementation & GOV-CE Supplement**.
- Reviewer: Antigravity independent AI assistant session; distinct from author of retention implementation and supplement.
- Review completed observed: 2026-11-05T11:35:00+07:00 (Asia/Bangkok).
- Recording observation: 2026-11-05T11:45:00+07:00 (Asia/Bangkok).
- Review authority: direct human instruction ("Independent Review toàn bộ M1 Git Recording Evidence Retention theo repository governance, bao gồm GOV-CE Supplement. Xác minh lossless restore, cached gates, review bindings, consumers, regression, symlink skips và preservation trên toàn bộ phạm vi đã duyệt. Chỉ đọc; báo cáo verdict và findings. Không tự ghi review record. Chưa M2/M3, Git recording hoặc Gate 5. SECURITY HOLD ACTIVE.").
- Recording authority: subsequent direct human instruction ("Ghi nhận Independent Review toàn bộ M1 theo repository governance. Dừng tại Human Acceptance gate. SECURITY HOLD ACTIVE.").
- Branch: `main`.
- Base revision and review-time HEAD: `d5f1df91570438b9b79e654d3ddabf8ff8c2637f`.

## Requirements and reviewed scope

Canonical task, specification and handoff documents:
- [docs/plans/git-recording-evidence-retention.md](../../plans/git-recording-evidence-retention.md) (Parent retention plan and M1 progress)
- [docs/plans/git-recording-gov-ce-evidence-amendment.md](../../plans/git-recording-gov-ce-evidence-amendment.md) (Accepted GOV-CE evidence amendment)
- [docs/verification-evidence/git-recording-retention/gov-ce-supplement/README.md](../../verification-evidence/git-recording-retention/gov-ce-supplement/README.md) (Bounded M1 supplement handoff)
- [docs/verification-evidence/git-recording-retention/m1/handoff.md](../../verification-evidence/git-recording-retention/m1/handoff.md) (Base M1 execution handoff and initial scope blocker)
- [scripts/check_git_recording_retention.py](../../../scripts/check_git_recording_retention.py) (Retention preparation and verification tool)
- [tests/unit/test_git_recording_retention.py](../../../tests/unit/test_git_recording_retention.py) (Corruption, validation, and retention regression tests)
- [docs/current.md](../../current.md#bounded-m1-supplement-ready-20261105) (Derived handoff pointer)
- [docs/agent/current_stage.md](../../agent/current_stage.md) (Current stage convenience pointer)

Governing policies and contracts:
- [Repository Entrypoint Instructions (AGENTS.md)](../../../AGENTS.md)
- [Planning Policy (.agent/PLANS.md)](../../../.agent/PLANS.md)
- [Task Execution Contract](../../agent/task_execution_contract.md)
- [Review Contract](../../agent/review_contract.md)
- [Continuous Execution Governance](../../agent/continuous_execution.md)
- [Operational Review Loop](../../agent/review_loop.md)
- [Review Storage Conventions](../README.md)
- [Immutable Evidence Whitespace Policy](../../plans/immutable-evidence-whitespace.md)

This review evaluates the **M1 Retention Implementation & GOV-CE Supplement**:
1. **Aggregate Retention Scope:** 629 original evidence artifacts (48,941,130 bytes) across four deterministic packages (`bundle-01.tar.gz`, `bundle-02.tar.gz`, `bundle-03.tar.gz`, and `GOV-CE-001-originals.tar.gz`) with fifteen prepared reference entry points, keeping 614 bundle members canonical originals.
2. **Lossless Restore & Verification:** Exact extraction and recovery of all 629 original files (48,941,130 bytes) verified against independent pins and sha256 checksums. Fail-closed behavior on corruption, links, aliases, and pre-existing destinations confirmed.
3. **Whitespace Cached Gates:** Candidate rehearsal (attempt-04) achieves policy exit 0 on cached whitespace check (211 eligible RT1 findings under `Integrity.proof`, 0 ineligible findings, 0 errors). All 19,348 previously failing findings on five GOV-CE artifacts resolved losslessly.
4. **Review Bindings & Compatibility:** 45 review snapshots verified with 0 failures under `scripts/check_agent_state.py`. Historical reviews resolve original subjects via durable archive fallback without changing hashes or verdicts.
5. **Consumers & Metadata Integrity:** 736 active local links resolve; 564 base checksum edges and 85 GOV-CE metadata edges match. Active codebase audit confirms no machine consumers parse replaced paths natively. README updated to prohibit raw replay of historical QA commands in current tree.
6. **Regression & Skips:** 220 regression tests pass with two conditional symlink skips on unprivileged Windows runtime. Simulated reparse detection, real directory junctions, and hardlinks pass. Scoped static typing and Ruff lint/format pass.
7. **Preservation & Non-Permissions:** Canonical working tree entry points, index, and HEAD preserved. M2 (canonical migration), M3 (local Git recording), Gate 5, database operations, and publication remain excluded.
8. Affirmation that `SECURITY HOLD remains ACTIVE; no publication is authorized`.

This review record (`docs/reviews/governance-git-recording-retention/git-recording-retention-m1-2026-11-05-r01.md`) and its durable archive (`docs/review-snapshots/governance-git-recording-retention/git-recording-retention-m1-2026-11-05-r01.json`) are self-excluded from the subject manifest to prevent a circular hash dependency.

## Verdict and findings

### **PASS WITH NON-BLOCKING NOTES**

0 BLOCKING findings for the authorized M1 implementation and supplement scope; 3 NON-BLOCKING notes:

1. **NOTE-M1-REV-01 (Windows Symlink Platform Limitation):**
   - *Classification:* NON-BLOCKING (OBSERVATION).
   - *Details:* Two tests conditionally skip creating native filesystem symlinks (`WinError 1314: A required privilege is not held by the client`).
   - *Impact:* Fully addressed by test coverage: simulated reparse attribute (`FILE_ATTRIBUTE_REPARSE_POINT 0x400`), real Windows junctions, and hardlinks are verified and pass.

2. **NOTE-M1-REV-02 (External Rehearsal Root Isolation):**
   - *Classification:* NON-BLOCKING (OBSERVATION).
   - *Details:* The external candidate and attempt directories in `E:\grr01-20261105\` remain outside repository boundaries and are backed up in `execution/native-rehearsal.tar.gz`.
   - *Impact:* M2 canonical migration requires separate explicit human authority and must not be triggered automatically.

3. **NOTE-M1-REV-03 (Historical Limitations Preservation):**
   - *Classification:* NON-BLOCKING (OBSERVATION).
   - *Details:* The pre-existing GOV-EP-004 protected document CLI check limitation remains disclosed and unaffected by this scope.
   - *Impact:* Historical evidence integrity is preserved without asserting unwarranted new passes.

## Executed review verification

| Verification category | Verified item | Specification pin / standard | Observed repository state | Result |
| :--- | :--- | :--- | :--- | :--- |
| Commit baseline | Current repository HEAD | Commit `d5f1df91570438b9b79e654d3ddabf8ff8c2637f` | Exact match with baseline revision | PASS |
| Raw index stability | Current raw index SHA-256 | `d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73` | Exact match; 0 staged changes | PASS |
| Governance integrity | Agent state checker | `python scripts/check_agent_state.py` | 45 review snapshots PASS; 5 baseline warnings retained; exit 0 | PASS |
| Lossless restore | Retention validator extract | 629 files / 48,941,130 bytes extracted to fresh root | 100% byte-for-byte SHA-256 match across all 629 members | PASS |
| Whitespace cached gate | Attempt-04 candidate rehearsal | `check_git_whitespace.py --cached --json` | Policy exit 0; 211 eligible RT1 findings; 0 ineligible; 0 errors | PASS |
| Regressions suite | Pytest retention & package tests | 222 total test items | 220 passed, 2 conditional symlink skips | PASS |
| Static type & lint | Mypy strict & Ruff lint/format | Scoped scripts and tests | All checks passed; 0 errors | PASS |
| Scope boundaries | Implementation / migration / Git | Excluded operations | M2/M3, Git recording, Gate 5 unexecuted | PASS |
| Security hold | Publication status | Security hold strictly active | `git remote -v` empty; `security_hold: ACTIVE` | PASS |

## Subject manifest

| SHA-256 Checksum | File Path | Byte Size | Git State |
| :--- | :--- | ---: | :--- |
| `9696700ae13fd08d06b263185bfd56e5aaa01f8ed1b4c171038bd5f9f9a84439` | [`docs/agent/current_stage.md`](../../../docs/agent/current_stage.md) | 8,530 | modified |
| `3ea8b172f53d3f076c02263cf1133030a570499e83134c4adee26ff4e10298d6` | [`docs/current.md`](../../../docs/current.md) | 221,661 | modified |
| `708928418519112f20233beda3c5759ef8618284b1e4fdcc8b08b1a9c25d373b` | [`docs/plans/git-recording-evidence-retention.md`](../../../docs/plans/git-recording-evidence-retention.md) | 42,248 | untracked |
| `d86ae01863aaf7db1e563e71af928f02648fc4bb60d599a405bdba37e4353571` | [`docs/plans/git-recording-gov-ce-evidence-amendment.md`](../../../docs/plans/git-recording-gov-ce-evidence-amendment.md) | 26,241 | untracked |
| `2b5c1ea84a997d2359b8096d26751868123baf8ffdca6d1d3b024df7721048a6` | [`docs/verification-evidence/git-recording-retention/README.md`](../../../docs/verification-evidence/git-recording-retention/README.md) | 2,566 | untracked |
| `85e75b769570da02c117dd8b128e207656821a6993cace614a09300f73d994f6` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/README.md`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/README.md) | 2,370 | untracked |
| `a87e8aeb64a66e85342c33c51f6415716ca990958baf831f3f5b411fa81b95a9` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/baseline.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/baseline.json) | 439,374 | untracked |
| `859e4c2ad7229a46dbd44a56368c53205ff6dd2ee49469a84afc71c2de714e50` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/consumer-link-check.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/consumer-link-check.json) | 100 | untracked |
| `2a0d5afac8e12821dce228a8559935e8d29f707b69596891cdbcb70cbf7f0507` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.json) | 667 | untracked |
| `8a0b94290d14fe03f19c3922ff7876558f3e203cca746d65946cdbbaaf428d79` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.original.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.original.gz) | 194 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.stderr.gz) | 20 | untracked |
| `6c066492bedf2c7c06186a97684cea0d1e628278d525de259f880247f8a1aa77` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.stdout.gz) | 46 | untracked |
| `67ed6bc87d3969bf2123a246c8da858d2e71c91478b341429f5547e0e48c90f3` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.json) | 647 | untracked |
| `88d2c082af5758bd4dbc45b0c19f7bdcded2dda71faab147dcd67fce485b6dc6` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.original.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.original.gz) | 190 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.stderr.gz) | 20 | untracked |
| `84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.stdout.gz) | 39 | untracked |
| `0a65127c8e7b9478982bdaa2240ff9ee0aa476522117e74296f6872fdb89a37f` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-preservation.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-preservation.json) | 264 | untracked |
| `79e12766d1b05246239b6443b98f4013e1912e0997aa5023fbbb03954df18d83` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.json) | 762 | untracked |
| `b69eee98fb4b080e21b779c7972b33833f64947f4a48afdddf6afe1d4778a108` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.original.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.original.gz) | 225 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.stderr.gz) | 20 | untracked |
| `8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.stdout.gz) | 64 | untracked |
| `103aebe636676723077dcfc8b9745dc2ecd43ec61ed19de2c1e5de7d868293f5` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.json) | 616 | untracked |
| `91de6f55d7e1fa96c6a297b2f246ad1e74bb14883cc4aa4620a4d141f8a64705` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.original.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.original.gz) | 181 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.stderr.gz) | 20 | untracked |
| `38e6f50375288912a4b7b848300743b4552f8b8432ed56d7715b060d2e01448d` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.stdout.gz) | 40 | untracked |
| `95e010d2b3bc34bba26533a82612461291ddbc7b7a66e68313add26686c19655` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/README.md`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/README.md) | 1,544 | untracked |
| `05080b1c10736b8e6e01484d07d694a74bc5fbbf9f5aa15c6bc0f4fb32f35f0d` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/baseline.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/baseline.json) | 1,340 | untracked |
| `08ffdd2c33796f379ec071ee692f449f3341b857d36d4a76d3252444cfae9765` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/governance-final.log`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/governance-final.log) | 1,385 | untracked |
| `f69068c663a6e25efa4069d289925ec32528d7cd387fc9d2f7553479c270f553` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/integration.patch`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/integration.patch) | 1,379 | untracked |
| `c0f9dce3a02818551d167ea31e42b04688b5333b3cde6be49aaa7dbc18a135e3` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-cached.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-cached.json) | 1,436 | untracked |
| `7f6f615e0636c6a24cb33add25148f735c84475fcde987c1846557625fc1f582` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-worktree.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-worktree.json) | 1,440 | untracked |
| `ed5c28c5f03f8ea213e744a868a13eee794ab07088062641f1e359bb96ec7114` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.json) | 153 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.stderr.gz) | 20 | untracked |
| `5da3b90fb7f92d8bad3e429f178cd28f9197c2445f493562f2eed8fb21112bc6` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.stdout.gz) | 2,786 | untracked |
| `1cd00b467943fa092d78b2b5860ebe40b00b02bc31399b3d97325a977bb3d7d7` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.json) | 641 | untracked |
| `2f63e73d0023c0598f844ea376c144f36546a040055792eabaf6c62524cd42c9` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.original.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.original.gz) | 190 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.stderr.gz) | 20 | untracked |
| `6a6b8631d7c7a241b995248b658426e9f07a0206fb17986020bf477d2b464611` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.stdout.gz) | 302 | untracked |
| `e3d9bc5260492d92e31d88ed12e4f1dddcda6587928f1290febeb9d08570d923` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/native-rehearsal.tar.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/native-rehearsal.tar.gz) | 1,997,348 | untracked |
| `90f327243e08d3f3a0e03fad2958dafbba2a0b4706770039bf562dd706d24598` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/preservation.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/preservation.json) | 273 | untracked |
| `ddf8a7ae14e384a04d0ab5cdc76d4d409a87d1da3bcc183462fafd714764be9e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/rehearse-supplement.py`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/rehearse-supplement.py) | 13,763 | untracked |
| `9b668ed31693f08a869e5a0d8d976cec5319fa1a1cfe2cacd98eeaeebea9477d` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/restore-consumer-check.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/restore-consumer-check.json) | 543 | untracked |
| `1a649803187b4799a61fff441ef55055943fe57ab1b4eb80291e265c4b4cf76f` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/result.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/result.json) | 2,459 | untracked |
| `0e5a11428712c188ba3f4f1b27d99e68dbdcc1b3660d9eafb361815077962215` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.json) | 591 | untracked |
| `204a1d4379ab80ef418e6169a8ffa512d154924293b9d76cc33e97f8c7ed622e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.original.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.original.gz) | 152 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.stderr.gz) | 20 | untracked |
| `db916c133c85d20e13ef686c0489a9e661d61dad452beab0f00a0d73715b8dbd` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.stdout.gz) | 221 | untracked |
| `c0449cc9aaf2ffb8ef01efd40ed3db7300274b51dd59116a4cdc8631b45bf78b` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.json) | 756 | untracked |
| `b69eee98fb4b080e21b779c7972b33833f64947f4a48afdddf6afe1d4778a108` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.original.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.original.gz) | 225 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.stderr.gz) | 20 | untracked |
| `8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.stdout.gz) | 64 | untracked |
| `2d5060ffdb68d70ea561c696f9dce7c2cff2508296cecb804b35ad27125dc800` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepare-done.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepare-done.json) | 208 | untracked |
| `62f152e388dd802143ac4a235929430e6f6fd07ea01cf0869a7543014c0ac99f` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepare-intent.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepare-intent.json) | 207 | untracked |
| `e786244d6848c98071f11569a5232d027dfbca1de2b45183fbcaee21cdbd0e08` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/README.md`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/README.md) | 1,526 | untracked |
| `22d8a809f420bb67178eba7e3cece432ec36e55090c68f5ad2a00f43df7bfa25` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/baseline.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/baseline.json) | 1,322 | untracked |
| `c4577c8ac37c9fa9ee5f8fe7635026aebd589664c77659695fdc724736b0f867` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/governance-final.log`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/governance-final.log) | 1,367 | untracked |
| `da1f91c4ccea6c9021e88c165b70feee13733e616aeb510e235ae6cc16260619` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/integration.patch`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/integration.patch) | 1,361 | untracked |
| `81fda0940fb2b671c9ceaf3b2204b2c68b83d7b566331168c8e5d508b979b2da` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-cached.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-cached.json) | 1,418 | untracked |
| `4fb604d9b9ecfba2721b4322627557bdde452337f6f180aa0bdecb494a1d7c71` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-worktree.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-worktree.json) | 1,422 | untracked |
| `901d6a016766818fc2ae86faa39203d92a188d5b3b586a971c9b65c5cde8c4bc` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/provenance.json`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/provenance.json) | 14,652 | untracked |
| `9ea60367bb9cc16fd75d9406cd025f3f245ff72a2df615372b99c2a493fecdb8` | [`docs/verification-evidence/git-recording-retention/gov-ce-supplement/retained/GOV-CE-001-originals.tar.gz`](../../../docs/verification-evidence/git-recording-retention/gov-ce-supplement/retained/GOV-CE-001-originals.tar.gz) | 682,593 | untracked |
| `53c0b94755233e5a22ace815370967bf93922bc9934d81b88d59d736ea21ee69` | [`docs/verification-evidence/git-recording-retention/m1/additional-scope-blocker.json`](../../../docs/verification-evidence/git-recording-retention/m1/additional-scope-blocker.json) | 2,370 | untracked |
| `76fee9e4dff894e87edc4e623a9f8dee2dc3827c3f4fd6b0c44ffcf1d61fa219` | [`docs/verification-evidence/git-recording-retention/m1/baseline.json`](../../../docs/verification-evidence/git-recording-retention/m1/baseline.json) | 416,410 | untracked |
| `9b589ba61fbaf6217f24c934ee7485ef4410c747f0495696ddf7592fa70325ba` | [`docs/verification-evidence/git-recording-retention/m1/dependency-audit.json`](../../../docs/verification-evidence/git-recording-retention/m1/dependency-audit.json) | 14,158 | untracked |
| `fff8001c099de8b3d024ca807527c0e62b2c1db99757896d5e9be6ea1ac19345` | [`docs/verification-evidence/git-recording-retention/m1/documentation-qa.json`](../../../docs/verification-evidence/git-recording-retention/m1/documentation-qa.json) | 16,886 | untracked |
| `9c562bf2b47b5ff08130542335fe598981aa5437056e855828b166e03950ed4a` | [`docs/verification-evidence/git-recording-retention/m1/ep001.json`](../../../docs/verification-evidence/git-recording-retention/m1/ep001.json) | 353 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/ep001.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/ep001.stderr.gz) | 20 | untracked |
| `34918358f31e5053922d603d9a49e4f8eb778ba2c69188eaebee447a3dfb6ef2` | [`docs/verification-evidence/git-recording-retention/m1/ep001.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/ep001.stdout.gz) | 93 | untracked |
| `2fe55ff9b2fd5ebefb7e48bbcafd81d1f0aceffc7947e16a64f73768cbfd8665` | [`docs/verification-evidence/git-recording-retention/m1/ep003.json`](../../../docs/verification-evidence/git-recording-retention/m1/ep003.json) | 359 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/ep003.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/ep003.stderr.gz) | 20 | untracked |
| `253cd9b12386381865b5216d4b79714291a6bbb10d71c1736f79725b4ea68147` | [`docs/verification-evidence/git-recording-retention/m1/ep003.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/ep003.stdout.gz) | 90 | untracked |
| `d39eb520b7e334a455e8c00de7a10e5286f47b3f0144bd3f0f3947d8368b78c5` | [`docs/verification-evidence/git-recording-retention/m1/ep004-component-validation.json`](../../../docs/verification-evidence/git-recording-retention/m1/ep004-component-validation.json) | 3,168 | untracked |
| `fd20cdefcac37af3a3961ec978d6e0c2cc8060862dcf3b3f32648e10e8fb3050` | [`docs/verification-evidence/git-recording-retention/m1/ep004.json`](../../../docs/verification-evidence/git-recording-retention/m1/ep004.json) | 360 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/ep004.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/ep004.stderr.gz) | 20 | untracked |
| `9b9af75f5b746e9f0e2c2306d7428bdd48f4c156b8d58c594d875e07b0893514` | [`docs/verification-evidence/git-recording-retention/m1/ep004.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/ep004.stdout.gz) | 118 | untracked |
| `eb25d616125e8625ed538839760b6715d3121dc6d5f329407a1f5a0f6bcac1b4` | [`docs/verification-evidence/git-recording-retention/m1/final-format-check.json`](../../../docs/verification-evidence/git-recording-retention/m1/final-format-check.json) | 489 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/final-format-check.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/final-format-check.stderr.gz) | 20 | untracked |
| `6c066492bedf2c7c06186a97684cea0d1e628278d525de259f880247f8a1aa77` | [`docs/verification-evidence/git-recording-retention/m1/final-format-check.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/final-format-check.stdout.gz) | 46 | untracked |
| `8eaf8016f716e69ebf0dbc803bed322b78e18166d0e928ef1787d6a506ddbdfb` | [`docs/verification-evidence/git-recording-retention/m1/final-lint.json`](../../../docs/verification-evidence/git-recording-retention/m1/final-lint.json) | 473 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/final-lint.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/final-lint.stderr.gz) | 20 | untracked |
| `84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464` | [`docs/verification-evidence/git-recording-retention/m1/final-lint.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/final-lint.stdout.gz) | 39 | untracked |
| `5da4dc4464ec92b0019edaca2051ac06fec967b7bddcfdf6a91c16789354a925` | [`docs/verification-evidence/git-recording-retention/m1/final-overlay-link-audit.json`](../../../docs/verification-evidence/git-recording-retention/m1/final-overlay-link-audit.json) | 392 | untracked |
| `1be145439ce6a9ab54e72fa283db7701a70c824f367f0d955ff2211ac34f4a87` | [`docs/verification-evidence/git-recording-retention/m1/final-typing.json`](../../../docs/verification-evidence/git-recording-retention/m1/final-typing.json) | 560 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/final-typing.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/final-typing.stderr.gz) | 20 | untracked |
| `8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9` | [`docs/verification-evidence/git-recording-retention/m1/final-typing.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/final-typing.stdout.gz) | 64 | untracked |
| `aee21db2f58baf0f4d4a788cf2d92045a80b9066e0808c2f3650b6f7e71a777f` | [`docs/verification-evidence/git-recording-retention/m1/first-format.json`](../../../docs/verification-evidence/git-recording-retention/m1/first-format.json) | 371 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/first-format.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/first-format.stderr.gz) | 20 | untracked |
| `075e6072592633cda40a688d2b5918ca098ce047b1abad6cfacd3bbfe2015419` | [`docs/verification-evidence/git-recording-retention/m1/first-format.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/first-format.stdout.gz) | 58 | untracked |
| `c4835b0b7c0d793b0a8450d199acc4209ae4010cb5e65aaf327837effcac3382` | [`docs/verification-evidence/git-recording-retention/m1/first-lint.json`](../../../docs/verification-evidence/git-recording-retention/m1/first-lint.json) | 370 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/first-lint.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/first-lint.stderr.gz) | 20 | untracked |
| `84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464` | [`docs/verification-evidence/git-recording-retention/m1/first-lint.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/first-lint.stdout.gz) | 39 | untracked |
| `172dbd5b90db45b67998f01028fb7832ad9b9370bb056e3e77e901a6036c53e7` | [`docs/verification-evidence/git-recording-retention/m1/first-typing.json`](../../../docs/verification-evidence/git-recording-retention/m1/first-typing.json) | 483 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/first-typing.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/first-typing.stderr.gz) | 20 | untracked |
| `8c8d46605af7f8c839bd860ee71c534766bc2ff05584aad8b0c5506689920b9d` | [`docs/verification-evidence/git-recording-retention/m1/first-typing.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/first-typing.stdout.gz) | 305 | untracked |
| `8c087da548ff5cb461da9e37e05632370273196deaddca2d6b11ec687adabd5c` | [`docs/verification-evidence/git-recording-retention/m1/handoff.md`](../../../docs/verification-evidence/git-recording-retention/m1/handoff.md) | 7,618 | untracked |
| `aee7e647371502bfdcaecbb7a79f22ad89b4e16ef91b0533d1688c87d9fbce9e` | [`docs/verification-evidence/git-recording-retention/m1/overlay-link-audit.json`](../../../docs/verification-evidence/git-recording-retention/m1/overlay-link-audit.json) | 1,357 | untracked |
| `17f62674b0f3721b0b123d875f6a6429be1cb76f02d6034ccc29755f39153d24` | [`docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.json`](../../../docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.json) | 418 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.stderr.gz) | 20 | untracked |
| `bb416fafa1eb6778ba6d21631d2132c42a1eccbe1968b0595e87ddfa96b371ac` | [`docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.stdout.gz) | 2,718 | untracked |
| `83c7987a342118857d5ff3fc00267fdf991f488eb41ee43901e0b3ef974a6d32` | [`docs/verification-evidence/git-recording-retention/m1/prepare-result.json`](../../../docs/verification-evidence/git-recording-retention/m1/prepare-result.json) | 322 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/prepare.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/prepare.stderr.gz) | 20 | untracked |
| `d030bd32fb1d61b2b8a42e7d047a64798907bc48b3d6aee7280c53d631d2dbd8` | [`docs/verification-evidence/git-recording-retention/m1/prepare.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/prepare.stdout.gz) | 154 | untracked |
| `e216d128b8c5b52240ab968dbb6ba234d5d72cb9f1f0d2fd3cba85d938d5331b` | [`docs/verification-evidence/git-recording-retention/m1/preservation-check.json`](../../../docs/verification-evidence/git-recording-retention/m1/preservation-check.json) | 8,559 | untracked |
| `812c5cc2a7090a905a29c3119de13fe8a6fbeec9aa1624293017d7a74582e1db` | [`docs/verification-evidence/git-recording-retention/m1/regressions-native.json`](../../../docs/verification-evidence/git-recording-retention/m1/regressions-native.json) | 864 | untracked |
| `8f356e53041ed63e41144e2f3ecc3eaa5f2daee33c251f907ca181ec760b0a06` | [`docs/verification-evidence/git-recording-retention/m1/rehearsal-native-evidence.tar.gz`](../../../docs/verification-evidence/git-recording-retention/m1/rehearsal-native-evidence.tar.gz) | 3,415,546 | untracked |
| `415f75f0e1edbe83540d8c07648bbd22ed99fcfe58a532ae08d7be093d49af3d` | [`docs/verification-evidence/git-recording-retention/m1/rehearse.py`](../../../docs/verification-evidence/git-recording-retention/m1/rehearse.py) | 13,054 | untracked |
| `a3c6d196fa9c3bee9cadb4f4a3df30d83e3ad6baf82c7bafd9ea68d7a5da8257` | [`docs/verification-evidence/git-recording-retention/m1/restore-check.json`](../../../docs/verification-evidence/git-recording-retention/m1/restore-check.json) | 274 | untracked |
| `e1c5f591f42c1c3e45c5dd7e3cf9a76e2fb28f0013e75f2fdb256698fd5f0ced` | [`docs/verification-evidence/git-recording-retention/m1/result.json`](../../../docs/verification-evidence/git-recording-retention/m1/result.json) | 14,231 | untracked |
| `20946b83304e684282393ede95d9dab78adc534df90b510167a7345678104689` | [`docs/verification-evidence/git-recording-retention/m1/scoped-mypy.ini`](../../../docs/verification-evidence/git-recording-retention/m1/scoped-mypy.ini) | 43 | untracked |
| `d2d7c10ffc45ad7e3dc2abe1d0666c00b49bf9ac322f5e7720d9ce1ec9b37ab2` | [`docs/verification-evidence/git-recording-retention/m1/second-format.json`](../../../docs/verification-evidence/git-recording-retention/m1/second-format.json) | 371 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/second-format.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-format.stderr.gz) | 20 | untracked |
| `c418cac1cfa5e9ea85b92d0990510699585b7ebf69c375579728fb293165e421` | [`docs/verification-evidence/git-recording-retention/m1/second-format.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-format.stdout.gz) | 40 | untracked |
| `c4835b0b7c0d793b0a8450d199acc4209ae4010cb5e65aaf327837effcac3382` | [`docs/verification-evidence/git-recording-retention/m1/second-lint.json`](../../../docs/verification-evidence/git-recording-retention/m1/second-lint.json) | 370 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/second-lint.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-lint.stderr.gz) | 20 | untracked |
| `84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464` | [`docs/verification-evidence/git-recording-retention/m1/second-lint.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-lint.stdout.gz) | 39 | untracked |
| `2f6d6069b38d1b3b1b5811ef6ea489e9faf7eef590adc31214c26e88f1861ecb` | [`docs/verification-evidence/git-recording-retention/m1/second-tests.json`](../../../docs/verification-evidence/git-recording-retention/m1/second-tests.json) | 339 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/second-tests.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-tests.stderr.gz) | 20 | untracked |
| `09749efe0c405d72a5e8934dec14b7df8dbf577a555689ea713d381318be1c36` | [`docs/verification-evidence/git-recording-retention/m1/second-tests.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-tests.stdout.gz) | 205 | untracked |
| `b72b94cf26df00eda7a2c104d5611a3eada2b38bd640a427690d2886b11dcfd6` | [`docs/verification-evidence/git-recording-retention/m1/second-typing.json`](../../../docs/verification-evidence/git-recording-retention/m1/second-typing.json) | 483 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/second-typing.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-typing.stderr.gz) | 20 | untracked |
| `9e004c18764929852817ee4a68aa99ce6304a47f9d5734f03ce9e61934bb3b49` | [`docs/verification-evidence/git-recording-retention/m1/second-typing.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/second-typing.stdout.gz) | 64 | untracked |
| `ff04a4ff831f2e3693223ed7850cb250287ac759270bcbe16b9bb5f502d16d00` | [`docs/verification-evidence/git-recording-retention/m1/startup-governance.json`](../../../docs/verification-evidence/git-recording-retention/m1/startup-governance.json) | 165 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/startup-governance.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/startup-governance.stderr.gz) | 20 | untracked |
| `bb416fafa1eb6778ba6d21631d2132c42a1eccbe1968b0595e87ddfa96b371ac` | [`docs/verification-evidence/git-recording-retention/m1/startup-governance.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/startup-governance.stdout.gz) | 2,718 | untracked |
| `bd33c30ad8b54a49db7ac7c7a15c4e71c8c2880e4ee70d47171035ed2a13df7b` | [`docs/verification-evidence/git-recording-retention/m1/third-format.json`](../../../docs/verification-evidence/git-recording-retention/m1/third-format.json) | 448 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/third-format.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-format.stderr.gz) | 20 | untracked |
| `bf091a5b7ab5a9002a3f3466d2a50cd610d9dc42e2f4df34bd019aba71ff12a2` | [`docs/verification-evidence/git-recording-retention/m1/third-format.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-format.stdout.gz) | 60 | untracked |
| `6788c5777fa3a45e94793a357e8322a351dce82824d4aa05820200996ec32f1f` | [`docs/verification-evidence/git-recording-retention/m1/third-lint.json`](../../../docs/verification-evidence/git-recording-retention/m1/third-lint.json) | 447 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/third-lint.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-lint.stderr.gz) | 20 | untracked |
| `498f50eb7bfce67d2f991f6354928f7e9df235ed78c41c50d1103b385e842aba` | [`docs/verification-evidence/git-recording-retention/m1/third-lint.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-lint.stdout.gz) | 691 | untracked |
| `588d364e48b05567bb3d71ab71a2aeb84c790a523fd5cc17465446b161d8ab6c` | [`docs/verification-evidence/git-recording-retention/m1/third-regressions.json`](../../../docs/verification-evidence/git-recording-retention/m1/third-regressions.json) | 481 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/third-regressions.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-regressions.stderr.gz) | 20 | untracked |
| `d75c3bfd1df1c5d90f7c2a82fa45a014411e8911ee97547940b8dc81ac57f1f4` | [`docs/verification-evidence/git-recording-retention/m1/third-regressions.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-regressions.stdout.gz) | 869 | untracked |
| `1be145439ce6a9ab54e72fa283db7701a70c824f367f0d955ff2211ac34f4a87` | [`docs/verification-evidence/git-recording-retention/m1/third-typing.json`](../../../docs/verification-evidence/git-recording-retention/m1/third-typing.json) | 560 | untracked |
| `46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e` | [`docs/verification-evidence/git-recording-retention/m1/third-typing.stderr.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-typing.stderr.gz) | 20 | untracked |
| `8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9` | [`docs/verification-evidence/git-recording-retention/m1/third-typing.stdout.gz`](../../../docs/verification-evidence/git-recording-retention/m1/third-typing.stdout.gz) | 64 | untracked |
| `c2f390db657a0028eac1833932e80c597879566c542df33b55cec7db090dc411` | [`docs/verification-evidence/git-recording-retention/prepare-done.json`](../../../docs/verification-evidence/git-recording-retention/prepare-done.json) | 210 | untracked |
| `5c35b17857e4d1a0f2d3865b9063bca99fbcad597cdb90e5dca1f689d73b57b8` | [`docs/verification-evidence/git-recording-retention/prepare-intent.json`](../../../docs/verification-evidence/git-recording-retention/prepare-intent.json) | 209 | untracked |
| `b89aa9edb9bc3b604b6c7d6be9faf5b9d27c2b1b6705b51e2f7da8b9f1f0aa78` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261021T145105Z-c9d47556bef8/run-5ad489dd1d57498f96fb90c7534b8a2b/12-Index-whitespace-policy.json`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261021T145105Z-c9d47556bef8/run-5ad489dd1d57498f96fb90c7534b8a2b/12-Index-whitespace-policy.json) | 1,453 | untracked |
| `8443d9bd5c85e2e676d32925d66ea8e040fbd3c49d5ce0112fb8acf5aba24365` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.json`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.json) | 1,415 | untracked |
| `a9d64b0a133c02fc52d12f774b7801307b844e5399c7de05e3a181224fe84624` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.log`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.log) | 1,446 | untracked |
| `5990247b0969b4824c31de3bc59e6423e268d01399243a1528b20a71960090be` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T161538Z-59e83219583d/public-reference-cached.stdout.bin`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T161538Z-59e83219583d/public-reference-cached.stdout.bin) | 1,421 | untracked |
| `2a3f7048a1859db3325df3df57ceb8a82f653ba69ade77476dac92491257ef55` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/README.md`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/README.md) | 1,298 | untracked |
| `72678203c57334c527cab7d004ce62aa2eb1d277691681fc813e59ec8910e202` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2.stdout.bin`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2.stdout.bin) | 1,332 | untracked |
| `9218ff1241e688e777779f27d11206d11cac5d6f2eb307af8e89569350b5a47e` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-proposal.patch`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-proposal.patch) | 1,322 | untracked |
| `d7455ba21f45fdf422736d9bdfee49d2d4ce039c5e853728850b32fccd8628f5` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/rt1-remediation/README.md`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/rt1-remediation/README.md) | 1,291 | untracked |
| `8baebcedb40927369cf9446c99cab9f67c055e2380092b7a3c6428c07f2ed390` | [`docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/rt1-remediation/qa-summary.json`](../../../docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/rt1-remediation/qa-summary.json) | 1,270 | untracked |
| `e580840993cd6ef4f2e9204d2136bf59ee17a2d80fa9d41eeb76ddb89bb4f32d` | [`docs/verification-evidence/git-recording-retention/provenance.json`](../../../docs/verification-evidence/git-recording-retention/provenance.json) | 603,122 | untracked |
| `8d00603b7ef912d543ddce1a4eabc288186f5f56f09e82c73a0398d0be51d0c4` | [`docs/verification-evidence/git-recording-retention/retained/bundle-01.tar.gz`](../../../docs/verification-evidence/git-recording-retention/retained/bundle-01.tar.gz) | 6,837,072 | untracked |
| `4df3f7235a3cbaa251d37ea15402fcfc58dcc3a2deafb0371b14578ff6ad5ebf` | [`docs/verification-evidence/git-recording-retention/retained/bundle-02.tar.gz`](../../../docs/verification-evidence/git-recording-retention/retained/bundle-02.tar.gz) | 188,401 | untracked |
| `5e3f9ad6d95785b47477ba7d4e906e0323974f46aa92367dc89144471b09b657` | [`docs/verification-evidence/git-recording-retention/retained/bundle-03.tar.gz`](../../../docs/verification-evidence/git-recording-retention/retained/bundle-03.tar.gz) | 204,027 | untracked |
| `53f1aeba436af0889b22554769c12632bb8b4615a935a63321b4403f9875427d` | [`scripts/check_git_recording_retention.py`](../../../scripts/check_git_recording_retention.py) | 26,734 | untracked |
| `da25403afcdba35e3e9443343888c4e09c8e4f0e6cef2a6a5c7eeae030388724` | [`tests/unit/test_git_recording_retention.py`](../../../tests/unit/test_git_recording_retention.py) | 16,870 | untracked |

<!-- agent-review-binding:v2
{
  "base_revision": "d5f1df91570438b9b79e654d3ddabf8ff8c2637f",
  "review_id": "git-recording-retention-m1-2026-11-05-r01",
  "reviewer_role": "Antigravity independent AI assistant session; distinct from author of retention implementation and supplement",
  "snapshot_path": "docs/review-snapshots/governance-git-recording-retention/git-recording-retention-m1-2026-11-05-r01.json",
  "subjects": [
    {
      "path": "docs/agent/current_stage.md",
      "sha256": "9696700ae13fd08d06b263185bfd56e5aaa01f8ed1b4c171038bd5f9f9a84439",
      "size": 8530,
      "state": "modified"
    },
    {
      "path": "docs/current.md",
      "sha256": "3ea8b172f53d3f076c02263cf1133030a570499e83134c4adee26ff4e10298d6",
      "size": 221661,
      "state": "modified"
    },
    {
      "path": "docs/plans/git-recording-evidence-retention.md",
      "sha256": "708928418519112f20233beda3c5759ef8618284b1e4fdcc8b08b1a9c25d373b",
      "size": 42248,
      "state": "untracked"
    },
    {
      "path": "docs/plans/git-recording-gov-ce-evidence-amendment.md",
      "sha256": "d86ae01863aaf7db1e563e71af928f02648fc4bb60d599a405bdba37e4353571",
      "size": 26241,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/README.md",
      "sha256": "2b5c1ea84a997d2359b8096d26751868123baf8ffdca6d1d3b024df7721048a6",
      "size": 2566,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/README.md",
      "sha256": "85e75b769570da02c117dd8b128e207656821a6993cace614a09300f73d994f6",
      "size": 2370,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/baseline.json",
      "sha256": "a87e8aeb64a66e85342c33c51f6415716ca990958baf831f3f5b411fa81b95a9",
      "size": 439374,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/consumer-link-check.json",
      "sha256": "859e4c2ad7229a46dbd44a56368c53205ff6dd2ee49469a84afc71c2de714e50",
      "size": 100,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.json",
      "sha256": "2a0d5afac8e12821dce228a8559935e8d29f707b69596891cdbcb70cbf7f0507",
      "size": 667,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.original.gz",
      "sha256": "8a0b94290d14fe03f19c3922ff7876558f3e203cca746d65946cdbbaaf428d79",
      "size": 194,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-format.stdout.gz",
      "sha256": "6c066492bedf2c7c06186a97684cea0d1e628278d525de259f880247f8a1aa77",
      "size": 46,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.json",
      "sha256": "67ed6bc87d3969bf2123a246c8da858d2e71c91478b341429f5547e0e48c90f3",
      "size": 647,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.original.gz",
      "sha256": "88d2c082af5758bd4dbc45b0c19f7bdcded2dda71faab147dcd67fce485b6dc6",
      "size": 190,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-lint.stdout.gz",
      "sha256": "84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464",
      "size": 39,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-preservation.json",
      "sha256": "0a65127c8e7b9478982bdaa2240ff9ee0aa476522117e74296f6872fdb89a37f",
      "size": 264,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.json",
      "sha256": "79e12766d1b05246239b6443b98f4013e1912e0997aa5023fbbb03954df18d83",
      "size": 762,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.original.gz",
      "sha256": "b69eee98fb4b080e21b779c7972b33833f64947f4a48afdddf6afe1d4778a108",
      "size": 225,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/final-typing.stdout.gz",
      "sha256": "8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9",
      "size": 64,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.json",
      "sha256": "103aebe636676723077dcfc8b9745dc2ecd43ec61ed19de2c1e5de7d868293f5",
      "size": 616,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.original.gz",
      "sha256": "91de6f55d7e1fa96c6a297b2f246ad1e74bb14883cc4aa4620a4d141f8a64705",
      "size": 181,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/format.stdout.gz",
      "sha256": "38e6f50375288912a4b7b848300743b4552f8b8432ed56d7715b060d2e01448d",
      "size": 40,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/README.md",
      "sha256": "95e010d2b3bc34bba26533a82612461291ddbc7b7a66e68313add26686c19655",
      "size": 1544,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/baseline.json",
      "sha256": "05080b1c10736b8e6e01484d07d694a74bc5fbbf9f5aa15c6bc0f4fb32f35f0d",
      "size": 1340,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/governance-final.log",
      "sha256": "08ffdd2c33796f379ec071ee692f449f3341b857d36d4a76d3252444cfae9765",
      "size": 1385,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/integration.patch",
      "sha256": "f69068c663a6e25efa4069d289925ec32528d7cd387fc9d2f7553479c270f553",
      "size": 1379,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-cached.json",
      "sha256": "c0f9dce3a02818551d167ea31e42b04688b5333b3cde6be49aaa7dbc18a135e3",
      "size": 1436,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/initial-prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-worktree.json",
      "sha256": "7f6f615e0636c6a24cb33add25148f735c84475fcde987c1846557625fc1f582",
      "size": 1440,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.json",
      "sha256": "ed5c28c5f03f8ea213e744a868a13eee794ab07088062641f1e359bb96ec7114",
      "size": 153,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/integration-governance.stdout.gz",
      "sha256": "5da3b90fb7f92d8bad3e429f178cd28f9197c2445f493562f2eed8fb21112bc6",
      "size": 2786,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.json",
      "sha256": "1cd00b467943fa092d78b2b5860ebe40b00b02bc31399b3d97325a977bb3d7d7",
      "size": 641,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.original.gz",
      "sha256": "2f63e73d0023c0598f844ea376c144f36546a040055792eabaf6c62524cd42c9",
      "size": 190,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/lint.stdout.gz",
      "sha256": "6a6b8631d7c7a241b995248b658426e9f07a0206fb17986020bf477d2b464611",
      "size": 302,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/native-rehearsal.tar.gz",
      "sha256": "e3d9bc5260492d92e31d88ed12e4f1dddcda6587928f1290febeb9d08570d923",
      "size": 1997348,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/preservation.json",
      "sha256": "90f327243e08d3f3a0e03fad2958dafbba2a0b4706770039bf562dd706d24598",
      "size": 273,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/rehearse-supplement.py",
      "sha256": "ddf8a7ae14e384a04d0ab5cdc76d4d409a87d1da3bcc183462fafd714764be9e",
      "size": 13763,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/restore-consumer-check.json",
      "sha256": "9b668ed31693f08a869e5a0d8d976cec5319fa1a1cfe2cacd98eeaeebea9477d",
      "size": 543,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/result.json",
      "sha256": "1a649803187b4799a61fff441ef55055943fe57ab1b4eb80291e265c4b4cf76f",
      "size": 2459,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.json",
      "sha256": "0e5a11428712c188ba3f4f1b27d99e68dbdcc1b3660d9eafb361815077962215",
      "size": 591,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.original.gz",
      "sha256": "204a1d4379ab80ef418e6169a8ffa512d154924293b9d76cc33e97f8c7ed622e",
      "size": 152,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/tests.stdout.gz",
      "sha256": "db916c133c85d20e13ef686c0489a9e661d61dad452beab0f00a0d73715b8dbd",
      "size": 221,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.json",
      "sha256": "c0449cc9aaf2ffb8ef01efd40ed3db7300274b51dd59116a4cdc8631b45bf78b",
      "size": 756,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.original.gz",
      "sha256": "b69eee98fb4b080e21b779c7972b33833f64947f4a48afdddf6afe1d4778a108",
      "size": 225,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/execution/typing.stdout.gz",
      "sha256": "8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9",
      "size": 64,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepare-done.json",
      "sha256": "2d5060ffdb68d70ea561c696f9dce7c2cff2508296cecb804b35ad27125dc800",
      "size": 208,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepare-intent.json",
      "sha256": "62f152e388dd802143ac4a235929430e6f6fd07ea01cf0869a7543014c0ac99f",
      "size": 207,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/README.md",
      "sha256": "e786244d6848c98071f11569a5232d027dfbca1de2b45183fbcaee21cdbd0e08",
      "size": 1526,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/baseline.json",
      "sha256": "22d8a809f420bb67178eba7e3cece432ec36e55090c68f5ad2a00f43df7bfa25",
      "size": 1322,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/governance-final.log",
      "sha256": "c4577c8ac37c9fa9ee5f8fe7635026aebd589664c77659695fdc724736b0f867",
      "size": 1367,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/integration.patch",
      "sha256": "da1f91c4ccea6c9021e88c165b70feee13733e616aeb510e235ae6cc16260619",
      "size": 1361,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-cached.json",
      "sha256": "81fda0940fb2b671c9ceaf3b2204b2c68b83d7b566331168c8e5d508b979b2da",
      "size": 1418,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/prepared/docs/verification-evidence/GOV-CE-001/local-git-recording-2026-11-04-r03/dor-whitespace-worktree.json",
      "sha256": "4fb604d9b9ecfba2721b4322627557bdde452337f6f180aa0bdecb494a1d7c71",
      "size": 1422,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/provenance.json",
      "sha256": "901d6a016766818fc2ae86faa39203d92a188d5b3b586a971c9b65c5cde8c4bc",
      "size": 14652,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/gov-ce-supplement/retained/GOV-CE-001-originals.tar.gz",
      "sha256": "9ea60367bb9cc16fd75d9406cd025f3f245ff72a2df615372b99c2a493fecdb8",
      "size": 682593,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/additional-scope-blocker.json",
      "sha256": "53c0b94755233e5a22ace815370967bf93922bc9934d81b88d59d736ea21ee69",
      "size": 2370,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/baseline.json",
      "sha256": "76fee9e4dff894e87edc4e623a9f8dee2dc3827c3f4fd6b0c44ffcf1d61fa219",
      "size": 416410,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/dependency-audit.json",
      "sha256": "9b589ba61fbaf6217f24c934ee7485ef4410c747f0495696ddf7592fa70325ba",
      "size": 14158,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/documentation-qa.json",
      "sha256": "fff8001c099de8b3d024ca807527c0e62b2c1db99757896d5e9be6ea1ac19345",
      "size": 16886,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep001.json",
      "sha256": "9c562bf2b47b5ff08130542335fe598981aa5437056e855828b166e03950ed4a",
      "size": 353,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep001.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep001.stdout.gz",
      "sha256": "34918358f31e5053922d603d9a49e4f8eb778ba2c69188eaebee447a3dfb6ef2",
      "size": 93,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep003.json",
      "sha256": "2fe55ff9b2fd5ebefb7e48bbcafd81d1f0aceffc7947e16a64f73768cbfd8665",
      "size": 359,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep003.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep003.stdout.gz",
      "sha256": "253cd9b12386381865b5216d4b79714291a6bbb10d71c1736f79725b4ea68147",
      "size": 90,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep004-component-validation.json",
      "sha256": "d39eb520b7e334a455e8c00de7a10e5286f47b3f0144bd3f0f3947d8368b78c5",
      "size": 3168,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep004.json",
      "sha256": "fd20cdefcac37af3a3961ec978d6e0c2cc8060862dcf3b3f32648e10e8fb3050",
      "size": 360,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep004.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/ep004.stdout.gz",
      "sha256": "9b9af75f5b746e9f0e2c2306d7428bdd48f4c156b8d58c594d875e07b0893514",
      "size": 118,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-format-check.json",
      "sha256": "eb25d616125e8625ed538839760b6715d3121dc6d5f329407a1f5a0f6bcac1b4",
      "size": 489,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-format-check.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-format-check.stdout.gz",
      "sha256": "6c066492bedf2c7c06186a97684cea0d1e628278d525de259f880247f8a1aa77",
      "size": 46,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-lint.json",
      "sha256": "8eaf8016f716e69ebf0dbc803bed322b78e18166d0e928ef1787d6a506ddbdfb",
      "size": 473,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-lint.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-lint.stdout.gz",
      "sha256": "84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464",
      "size": 39,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-overlay-link-audit.json",
      "sha256": "5da4dc4464ec92b0019edaca2051ac06fec967b7bddcfdf6a91c16789354a925",
      "size": 392,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-typing.json",
      "sha256": "1be145439ce6a9ab54e72fa283db7701a70c824f367f0d955ff2211ac34f4a87",
      "size": 560,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-typing.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/final-typing.stdout.gz",
      "sha256": "8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9",
      "size": 64,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-format.json",
      "sha256": "aee21db2f58baf0f4d4a788cf2d92045a80b9066e0808c2f3650b6f7e71a777f",
      "size": 371,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-format.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-format.stdout.gz",
      "sha256": "075e6072592633cda40a688d2b5918ca098ce047b1abad6cfacd3bbfe2015419",
      "size": 58,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-lint.json",
      "sha256": "c4835b0b7c0d793b0a8450d199acc4209ae4010cb5e65aaf327837effcac3382",
      "size": 370,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-lint.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-lint.stdout.gz",
      "sha256": "84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464",
      "size": 39,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-typing.json",
      "sha256": "172dbd5b90db45b67998f01028fb7832ad9b9370bb056e3e77e901a6036c53e7",
      "size": 483,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-typing.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/first-typing.stdout.gz",
      "sha256": "8c8d46605af7f8c839bd860ee71c534766bc2ff05584aad8b0c5506689920b9d",
      "size": 305,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/handoff.md",
      "sha256": "8c087da548ff5cb461da9e37e05632370273196deaddca2d6b11ec687adabd5c",
      "size": 7618,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/overlay-link-audit.json",
      "sha256": "aee7e647371502bfdcaecbb7a79f22ad89b4e16ef91b0533d1688c87d9fbce9e",
      "size": 1357,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.json",
      "sha256": "17f62674b0f3721b0b123d875f6a6429be1cb76f02d6034ccc29755f39153d24",
      "size": 418,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/post-handoff-governance.stdout.gz",
      "sha256": "bb416fafa1eb6778ba6d21631d2132c42a1eccbe1968b0595e87ddfa96b371ac",
      "size": 2718,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/prepare-result.json",
      "sha256": "83c7987a342118857d5ff3fc00267fdf991f488eb41ee43901e0b3ef974a6d32",
      "size": 322,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/prepare.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/prepare.stdout.gz",
      "sha256": "d030bd32fb1d61b2b8a42e7d047a64798907bc48b3d6aee7280c53d631d2dbd8",
      "size": 154,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/preservation-check.json",
      "sha256": "e216d128b8c5b52240ab968dbb6ba234d5d72cb9f1f0d2fd3cba85d938d5331b",
      "size": 8559,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/regressions-native.json",
      "sha256": "812c5cc2a7090a905a29c3119de13fe8a6fbeec9aa1624293017d7a74582e1db",
      "size": 864,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/rehearsal-native-evidence.tar.gz",
      "sha256": "8f356e53041ed63e41144e2f3ecc3eaa5f2daee33c251f907ca181ec760b0a06",
      "size": 3415546,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/rehearse.py",
      "sha256": "415f75f0e1edbe83540d8c07648bbd22ed99fcfe58a532ae08d7be093d49af3d",
      "size": 13054,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/restore-check.json",
      "sha256": "a3c6d196fa9c3bee9cadb4f4a3df30d83e3ad6baf82c7bafd9ea68d7a5da8257",
      "size": 274,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/result.json",
      "sha256": "e1c5f591f42c1c3e45c5dd7e3cf9a76e2fb28f0013e75f2fdb256698fd5f0ced",
      "size": 14231,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/scoped-mypy.ini",
      "sha256": "20946b83304e684282393ede95d9dab78adc534df90b510167a7345678104689",
      "size": 43,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-format.json",
      "sha256": "d2d7c10ffc45ad7e3dc2abe1d0666c00b49bf9ac322f5e7720d9ce1ec9b37ab2",
      "size": 371,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-format.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-format.stdout.gz",
      "sha256": "c418cac1cfa5e9ea85b92d0990510699585b7ebf69c375579728fb293165e421",
      "size": 40,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-lint.json",
      "sha256": "c4835b0b7c0d793b0a8450d199acc4209ae4010cb5e65aaf327837effcac3382",
      "size": 370,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-lint.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-lint.stdout.gz",
      "sha256": "84931ab9ec9e1526cb7bec3ccb46f05bfc2bdd164d156ef72c5d02f319baf464",
      "size": 39,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-tests.json",
      "sha256": "2f6d6069b38d1b3b1b5811ef6ea489e9faf7eef590adc31214c26e88f1861ecb",
      "size": 339,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-tests.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-tests.stdout.gz",
      "sha256": "09749efe0c405d72a5e8934dec14b7df8dbf577a555689ea713d381318be1c36",
      "size": 205,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-typing.json",
      "sha256": "b72b94cf26df00eda7a2c104d5611a3eada2b38bd640a427690d2886b11dcfd6",
      "size": 483,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-typing.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/second-typing.stdout.gz",
      "sha256": "9e004c18764929852817ee4a68aa99ce6304a47f9d5734f03ce9e61934bb3b49",
      "size": 64,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/startup-governance.json",
      "sha256": "ff04a4ff831f2e3693223ed7850cb250287ac759270bcbe16b9bb5f502d16d00",
      "size": 165,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/startup-governance.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/startup-governance.stdout.gz",
      "sha256": "bb416fafa1eb6778ba6d21631d2132c42a1eccbe1968b0595e87ddfa96b371ac",
      "size": 2718,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-format.json",
      "sha256": "bd33c30ad8b54a49db7ac7c7a15c4e71c8c2880e4ee70d47171035ed2a13df7b",
      "size": 448,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-format.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-format.stdout.gz",
      "sha256": "bf091a5b7ab5a9002a3f3466d2a50cd610d9dc42e2f4df34bd019aba71ff12a2",
      "size": 60,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-lint.json",
      "sha256": "6788c5777fa3a45e94793a357e8322a351dce82824d4aa05820200996ec32f1f",
      "size": 447,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-lint.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-lint.stdout.gz",
      "sha256": "498f50eb7bfce67d2f991f6354928f7e9df235ed78c41c50d1103b385e842aba",
      "size": 691,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-regressions.json",
      "sha256": "588d364e48b05567bb3d71ab71a2aeb84c790a523fd5cc17465446b161d8ab6c",
      "size": 481,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-regressions.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-regressions.stdout.gz",
      "sha256": "d75c3bfd1df1c5d90f7c2a82fa45a014411e8911ee97547940b8dc81ac57f1f4",
      "size": 869,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-typing.json",
      "sha256": "1be145439ce6a9ab54e72fa283db7701a70c824f367f0d955ff2211ac34f4a87",
      "size": 560,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-typing.stderr.gz",
      "sha256": "46b50c321b39e89a491b6727a01628c34245605a30beb3e7414c5e01cff90e6e",
      "size": 20,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m1/third-typing.stdout.gz",
      "sha256": "8e06ba3e6b28d670493ad1f77fd6481e1ec82fe35f1c74a41210dbad730957c9",
      "size": 64,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepare-done.json",
      "sha256": "c2f390db657a0028eac1833932e80c597879566c542df33b55cec7db090dc411",
      "size": 210,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepare-intent.json",
      "sha256": "5c35b17857e4d1a0f2d3865b9063bca99fbcad597cdb90e5dca1f689d73b57b8",
      "size": 209,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261021T145105Z-c9d47556bef8/run-5ad489dd1d57498f96fb90c7534b8a2b/12-Index-whitespace-policy.json",
      "sha256": "b89aa9edb9bc3b604b6c7d6be9faf5b9d27c2b1b6705b51e2f7da8b9f1f0aa78",
      "size": 1453,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.json",
      "sha256": "8443d9bd5c85e2e676d32925d66ea8e040fbd3c49d5ce0112fb8acf5aba24365",
      "size": 1415,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T081215Z-e6124718f0f5/run-f0c5cd42853e4f86a4510a89c42c0acf/04-Mypy.log",
      "sha256": "a9d64b0a133c02fc52d12f774b7801307b844e5399c7de05e3a181224fe84624",
      "size": 1446,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/GOV-ISO-001/host-admin-runs/verify-20261022T161538Z-59e83219583d/public-reference-cached.stdout.bin",
      "sha256": "5990247b0969b4824c31de3bc59e6423e268d01399243a1528b20a71960090be",
      "size": 1421,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/README.md",
      "sha256": "2a3f7048a1859db3325df3df57ceb8a82f653ba69ade77476dac92491257ef55",
      "size": 1298,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2.stdout.bin",
      "sha256": "72678203c57334c527cab7d004ce62aa2eb1d277691681fc813e59ec8910e202",
      "size": 1332,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-proposal.patch",
      "sha256": "9218ff1241e688e777779f27d11206d11cac5d6f2eb307af8e89569350b5a47e",
      "size": 1322,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/rt1-remediation/README.md",
      "sha256": "d7455ba21f45fdf422736d9bdfee49d2d4ce039c5e853728850b32fccd8628f5",
      "size": 1291,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/prepared/docs/verification-evidence/PUB-V01/rt1-remediation/qa-summary.json",
      "sha256": "8baebcedb40927369cf9446c99cab9f67c055e2380092b7a3c6428c07f2ed390",
      "size": 1270,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/provenance.json",
      "sha256": "e580840993cd6ef4f2e9204d2136bf59ee17a2d80fa9d41eeb76ddb89bb4f32d",
      "size": 603122,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/retained/bundle-01.tar.gz",
      "sha256": "8d00603b7ef912d543ddce1a4eabc288186f5f56f09e82c73a0398d0be51d0c4",
      "size": 6837072,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/retained/bundle-02.tar.gz",
      "sha256": "4df3f7235a3cbaa251d37ea15402fcfc58dcc3a2deafb0371b14578ff6ad5ebf",
      "size": 188401,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/retained/bundle-03.tar.gz",
      "sha256": "5e3f9ad6d95785b47477ba7d4e906e0323974f46aa92367dc89144471b09b657",
      "size": 204027,
      "state": "untracked"
    },
    {
      "path": "scripts/check_git_recording_retention.py",
      "sha256": "53f1aeba436af0889b22554769c12632bb8b4615a935a63321b4403f9875427d",
      "size": 26734,
      "state": "untracked"
    },
    {
      "path": "tests/unit/test_git_recording_retention.py",
      "sha256": "da25403afcdba35e3e9443343888c4e09c8e4f0e6cef2a6a5c7eeae030388724",
      "size": 16870,
      "state": "untracked"
    }
  ],
  "task": "governance-git-recording-retention \u2014 M1 Retention Implementation & GOV-CE Supplement",
  "verdict": "PASS WITH NON-BLOCKING NOTES"
}
-->
