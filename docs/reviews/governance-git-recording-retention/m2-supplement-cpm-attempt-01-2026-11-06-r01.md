# Independent review recording: M2-SUPPLEMENT attempt-01 at CP-M READY_FOR_REVIEW

Recorded 2026-11-06T08:35:00+07:00 (Asia/Bangkok). Reviewer: Antigravity independent read-only session. Direct review recording authorized by human instruction.

## Authority, source and reviewed revision

- Review authority: direct human instruction ("Perform an independent, strictly read-only review of M2-SUPPLEMENT attempt-01 at CP-M READY_FOR_REVIEW. Use canonical plans, CP-M.json, attempt-01/HANDOFF.md, manifest and repository evidence. Verify S1?S3, CP-T, E1?E7, retention integrity, 41 replacements, governance, skipped symlink test, budget and baseline invariants. Report PASS / PASS WITH NON-BLOCKING NOTES / FAIL, blocking findings, exact evidence pins and acceptance readiness. Identify any mandatory Review Record requirements. No edits, staging, commits, push or self-acceptance. SECURITY HOLD ACTIVE. Do not start M3.").
- Recording authority: direct human instruction ("Ghi nh?n Independent Review CP-M attempt-01 v?a ho?n t?t theo repository governance. L?u Review Record, Durable Snapshot, exact subject pins v? handoff. X?c minh integrity. Kh?ng t? Human Acceptance, kh?ng implementation. SECURITY HOLD ACTIVE.").
- Branch: `main`.
- Full HEAD: `d5f1df91570438b9b79e654d3ddabf8ff8c2637f`.
- Raw index SHA-256: `d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73`.
- Staged changes: None (zero staged diff). Pre-existing dirty work is protected by the baseline.
- Manifest: Binds 192 subjects across canonical plans, tooling/tests, R5 support mappings, deterministic packages, prepared descriptors, attempt-01 gate execution receipts and 41 installed canonical references.
- Self-exclusion: The review record (`docs/reviews/governance-git-recording-retention/m2-supplement-cpm-attempt-01-2026-11-06-r01.md`) and snapshot archive (`docs/review-snapshots/governance-git-recording-retention/m2-supplement-cpm-attempt-01-2026-11-06-r01.json`) are self-excluded from the manifest to avoid hash cycles.

## Verdict and findings

**PASS WITH NON-BLOCKING NOTES**, exactly as independently evaluated and reported.
Blocking findings: **NONE** for the CP-M scope.

Non-blocking notes:
- M2S-N01: Platform Symlink Privilege Skip: `test_actual_symlink_parent_is_rejected` skipped on Windows (`WinError 1314: A required privilege is not held`). The invariant is fully verified by the passing synthetic test `test_reparse_detection_without_platform_privilege` simulating `FILE_ATTRIBUTE_REPARSE_POINT` (0x400).
- M2S-N02: G3 Dual Identity Preservation: Historical archive view (4,664 bytes, `9fbf82db...`) and live original view (4,665 bytes, `a10ac9af...`, with exactly one additional trailing LF) are properly segregated and accurately documented in descriptor and provenance.
- M2S-N03: Process-Local Longpaths Flag: E5 and E6 whitespace checks used `-c core.longpaths=true` scoped strictly in-memory to the single raw diff child process without modifying persistent Git configuration.
- M2S-N04: External Resource Grant Completion: The external execution window in `E:\m2s-20261105\` ended under its mandatory stop at CP-M. Human acceptance remains pending before any subsequent phase or cleanup.

## Verification, closure and limitations

1. **S1 Tooling and Deterministic Packaging:**
   - Verified 5 new tar.gz packages (`bundle-01.tar.gz` to `bundle-05.tar.gz`) and `provenance.json` (SHA-256 `abf77423fcc7d3f1507205c55837982eab1591fb14f5bb9946cb11ab4345e8b6`, 83,940 bytes).
   - Rehearsal restored all 738 main originals (52,877,160 bytes) and 24 auxiliary objects separately (`support_roundtrips: 24`). Clean descriptor syntax confirmed.
2. **CP-T Verification:**
   - Scoped Ruff lint: PASS (0 errors). Scoped Ruff format: PASS (3 files already formatted). Strict mypy: PASS (0 errors in 3 source files).
   - Offline pytest unit suite: PASS / exit 0 (80 passed, 1 conditional symlink skip on unprivileged Windows; simulated reparse detection PASS).
3. **S2 Promotion & Reference Replacement:**
   - Installed exactly 41 canonical references in working tree via atomic replacement.
   - Verified 41 complete intent/done journal pairs in `promotion/01` to `promotion/41`. All 41 pairs match targets, prepared hashes and installed hashes bit-for-bit.
   - All 41 installed descriptors terminate with a pure LF newline and adhere to `git-recording-reference-v1` schema.
   - The 68 live original members from the 109-member bundle inventory and 15 pre-existing references are preserved bit-for-bit.
4. **S3 Selection & Candidate Materialization:**
   - 1,312-file candidate materialized at `E:\m2s-20261105\attempt-01\exact\repo`.
   - Manifest SHA-256 `14c43186cf51ad18b8429df307cc69f5a70932166a112edd9be9bf0baa2b35e8` (902,167 bytes).
   - Selected tree: `5c74ae90a8f5c1e71b7dfd7a535434c30d66c90e`. Head: `d5f1df91570438b9b79e654d3ddabf8ff8c2637f`.
5. **Seven Exact Candidate Gates (E1?E7):**
   - E1 (Seed Preparation & Isolation): PASS/0 (`E1.receipt.json`). Matched all 1,312 selected paths; source index unchanged.
   - E2 (Fresh-bytecode Preflight): PASS/0 (`E2.receipt.json`). Verified bytes, modes, index, HEAD and inventory with isolated fresh bytecode.
   - E3 (Aggregate Retention & Extraction): PASS/0 (`E3.receipt.json`). Verified all 738 main originals (52,877,160 bytes), 9 packages, 56 references, 13 R5 gzip, 2 S0 gzip, 4 review snapshot archives and 5 handoff projections.
   - E4 (Candidate Governance): PASS/0 (`E4.receipt.json`). 53 valid bindings and 5 historical warnings; zero errors.
   - E5 (Cached Whitespace): PASS/0 (`E5.receipt.json`). Raw Git exit 2 with 406 eligible findings, zero ineligible, zero errors.
   - E6 (Worktree Whitespace): PASS/0 (`E6.receipt.json`). Raw Git exit 0, zero findings, zero errors.
   - E7 (Independent Postflight): PASS/0 (`E7.receipt.json`). Postflight verified candidate unchanged against manifest; source preservation passed.
6. **Budget Accounting & Baseline Preservation:**
   - Budget `M2-SUPPLEMENT-NEW`: attempt 1 of 2 completed at CP-M; attempt 2 unstarted. Spent: 1 of 2.
   - Prior segregated budgets (RCA, re-entry, timeout, long-path) remain untouched.
   - Canonical HEAD (`d5f1df91570438b9b79e654d3ddabf8ff8c2637f`), raw index and Git config preserved. Zero staged changes.
   - Database, full verification runner, Gate 5 and M3 were excluded from this attempt.
   - `SECURITY HOLD remains ACTIVE; no publication is authorized`.

## Subject manifest

| SHA-256 Checksum | File Path | Byte Size | Git State |
| :--- | :--- | ---: | :--- |
| `7f79546ecf5b329203f82f9c53626a2bfadd4f34514827993a95ff2401fea1fd` | [`docs/current.md`](../../../docs/current.md) | 265,088 | modified |
| `ddb177c54a4c7b74d9df551cae0fb9a881eb96ab51c5bbe5eee864263442f834` | [`docs/plans/git-recording-m2-supplement-amendment.md`](../../../docs/plans/git-recording-m2-supplement-amendment.md) | 35,268 | untracked |
| `00dfa68ec7731c8d569414f6f3f7378552b892431c09d98b1f0651e2d03c5490` | [`docs/plans/m2-supplement-r5-lossless-decision.md`](../../../docs/plans/m2-supplement-r5-lossless-decision.md) | 12,081 | untracked |
| `ac2fc516e9dcf480961749dff7cc48991c1fdbe0d20009afc210d4b14a168af3` | [`docs/plans/m2-supplement-s0-exception-resource-admission.md`](../../../docs/plans/m2-supplement-s0-exception-resource-admission.md) | 18,105 | untracked |
| `4a2a250fd8b0a90c61f124d6833c8877861916a1b4c1ea8e14a5dd114f1dfd77` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md) | 1,665 | untracked |
| `7afd365df928537f8eee5c7164a0acd3c6b6bba400779fdf4dddb589ef55cc58` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/candidate-index-stat-diagnosis.json`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/candidate-index-stat-diagnosis.json) | 1,405 | untracked |
| `13539da073b3b38cb7b813f1dc9bbebd2dc804d0a01254694da2722ca6ff85f4` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/final-preservation.json`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/final-preservation.json) | 1,379 | untracked |
| `985f81c29af20abba39c8d3e6511cd7e8c73097b0869a4b357a2a4d179303235` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/01-governance.stdout.bin`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/01-governance.stdout.bin) | 1,425 | untracked |
| `a86ea1c6bad0a87ad559366edd96b257f2b71edabd2d56a110a14f9f74f57d24` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.command.json`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.command.json) | 1,413 | untracked |
| `df28241e7e4e12a3b07f4f02f7d475477652fc754dde45f88a867991833aa6a5` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.stdout.bin`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.stdout.bin) | 1,444 | untracked |
| `f129299ea7ecd05fdf10febe71b39a58bd0c2fb64f8a0e7389d098d31183c4e1` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/final-governance.tool-output.txt`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/final-governance.tool-output.txt) | 1,441 | untracked |
| `556800da46b6158105220a0a530ce45c034ec96c5fa2d2571508a7fda7724729` | [`docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/preservation-after-a3-fail.json`](../../../docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/preservation-after-a3-fail.json) | 1,396 | untracked |
| `804f850e385260b831f1e27ccc6ae45a7382a5857ed351b8cfee4462d2a93f1e` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md) | 2,055 | untracked |
| `e99ce6f5df04d29f3c05ddc8087a1e18745821e79d5007ac9fc9ccbec3cd6a83` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/manifest.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/manifest.json) | 1,343 | untracked |
| `78ff95ca590c429b434a9dd7380a978109a823ba73b6fa7f3ae3e5d3a73d8654` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/README.md`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/README.md) | 1,664 | untracked |
| `54ddad42241d6f3ce8e3e2b23ce7ce03111c3dfd6217f33b32649baf456ff383` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/baseline.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/baseline.json) | 1,347 | untracked |
| `290b1acc4f289db78da32e2e2098f7bc9befa4ae9472de67e676fd7c2868dff1` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/result.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/result.json) | 1,386 | untracked |
| `2ded7b03dd7fe11a0f93596e6680b1c2c5fa697bd7e770e09f2231999895b687` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/stdout.txt`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/stdout.txt) | 1,419 | untracked |
| `5721844203860607f6a528207596fa08e8207a7e6e853f4c6ea15b4c35590fe7` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-timeout120.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-timeout120.json) | 1,370 | untracked |
| `ff4b2b89d26cafc156cfc07ce572d5b61f6cbdb94a73c2324354d71fe6aca033` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.json) | 1,348 | untracked |
| `6dafeea4b66738d70125e75f6badcdab1b761c6ac274fee12cf60680e3f173c2` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.stdout.txt`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.stdout.txt) | 1,395 | untracked |
| `23c2f6716d5f33613af4883db62834b733e90079de8d5df6bed479f4ebf2a4b4` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/manifest.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/manifest.json) | 1,345 | untracked |
| `eaec6a2e52bcf0789e126e2a4453b90621db1c7a5fa9da0db2e4fd3e7c2b97fd` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/01.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/01.json) | 1,357 | untracked |
| `d5cab5bb76ac16cb6d4d8644ccca5c85dceba38d1adaa975024dd877bfcb8ce5` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/02.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/02.json) | 1,357 | untracked |
| `2fd54e680d5536c266e0e9ab5a2458395ccbaf5bf16fd45ef9c171158dc27be5` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/03.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/03.json) | 1,357 | untracked |
| `dd2f6e1abc5274ce1d559b715cbd29493a7676423e3ff4653b296e3e9f637eb6` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-initial-fail.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-initial-fail.json) | 1,359 | untracked |
| `bb7144c227665be5284f294b17390ffecd7aa3b2370605900f826af5e627e281` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-results.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-results.json) | 1,349 | untracked |
| `9670cc61bcfb5df791d5d1cb03529fb8f6cb14665008456508f8874a700b04a9` | [`docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/verification-summary.json`](../../../docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/verification-summary.json) | 1,368 | untracked |
| `e578fa74cd2157a6f749bed02272799dfce634846a09f9fdb136e51b1791c3d1` | [`docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md`](../../../docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md) | 1,658 | untracked |
| `6a59ebc74b27cb30b5da203231d74cd969c8a02fcd529268175840a2100f0f2a` | [`docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/baseline.json`](../../../docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/baseline.json) | 1,341 | untracked |
| `7c0e88c6a96a5f0438fffdfa6e867caf72ed343eb8c20c4b326aecd61c85c6a5` | [`docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final-exit.json`](../../../docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final-exit.json) | 1,363 | untracked |
| `0d838ee60fc812ea83c455276c051ee58e63f83a67c5ba223a44dfae41e99497` | [`docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final.json`](../../../docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final.json) | 1,356 | untracked |
| `6abc09ad8b948aa318644cc27d0f8168c96e6f241671557d0e9e977e6b42c02a` | [`docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.initial.json`](../../../docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.initial.json) | 1,343 | untracked |
| `30eb5328fc00db1ed4c5c511ff9202a9b1f35daa8d82ec1853b7062fb749c738` | [`docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.json`](../../../docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.json) | 1,327 | untracked |
| `bb76f88bf6558d2110480a02ba3bd2f0a29b792260644f6202f7310b90c38d49` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md) | 1,660 | untracked |
| `38174d455b078ac8e1ee97e1aaa287a640bae82e4fa4c60eae6d0cf5360142c4` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json) | 1,343 | untracked |
| `d87fa367f1f39bc72c53688f5fcdc867c6e6bca6bd7326a6b1417b779d8fc7af` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/edits.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/edits.json) | 1,336 | untracked |
| `7d437382cff80fa30a168841f36d7e1ec0ff5a2d6d87628b8aebfc40b37597a0` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final-run.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final-run.json) | 1,364 | untracked |
| `32e1c43d268b6770b4cb65502688ca4811a3834199bae896e96fc6d4e6340d2a` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final.json) | 1,358 | untracked |
| `f3d5d923b309d999d090ac498db6285f0ca97c38138b92f9cdfaac90c7b5f00b` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff-run.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff-run.json) | 1,368 | untracked |
| `2e52d4d4133bd8210a370358d9d807ce47deb8b1f3c2a6cad50e58a6b72508fd` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff.json) | 1,362 | untracked |
| `6d6c12c66d213ddef15db0af6469e485792d412d22b4ffd00cc578d8cc057204` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.final.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.final.json) | 1,342 | untracked |
| `03c6fafe079c134839e2ec963af6e69f2df8684f92f75907b1607de088d1cdc8` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.preflight.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.preflight.json) | 1,349 | untracked |
| `fc2d7003bda6c1210db3343645611d2a1ea95c527c730007da34b98dce051e49` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.scope-fix.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.scope-fix.json) | 1,349 | untracked |
| `2c7ab90afc52a5f82eeee4bcad6a67532f10586eb27ce483220a0e664bad36b0` | [`docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/scenarios.json`](../../../docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/scenarios.json) | 1,344 | untracked |
| `f205a8769ccc22c37e83d42d31ef186644ed390b3d6245cbc5640bea2ff1a74c` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/CP-M.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/CP-M.json) | 393 | untracked |
| `c3f45403d46c083a94045fc17bd43201aa9cdb30974c1b41d8b09e4149acbc88` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/CP-T.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/CP-T.json) | 1,312 | untracked |
| `1bf88031e65e4ec0422bbe7cc3416aa06f395818e353bda8c249ec0e34edc5da` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/E1.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/E1.json) | 253 | untracked |
| `4cc467402abfb4e4f08bc1b4853616d2f4b04d00b3a12956a1b09339dabc78d5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/HANDOFF.md`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/HANDOFF.md) | 2,863 | untracked |
| `c45aef29ab80064c824ccdb04414f018561ca0fe72ece36631c6c561f2583342` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S1-preparation.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S1-preparation.json) | 13,946 | untracked |
| `199b2c9e50fa77faf47254f11a709e7d36435f09dc168b89883e112eec5dc48f` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S2.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S2.json) | 16,731 | untracked |
| `61a1a3ad8f64bc354640c802dae82053e566e4798ee6b286f5c1bc90a4816202` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S3-selection.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S3-selection.json) | 415,989 | untracked |
| `61ac22faef58ff52555ef217c4f0995eae31cde7acd75d1425ce53b4df395f2e` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/exact-gates.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/exact-gates.json) | 354 | untracked |
| `8e107032dbc6e22bc41f9c3c02dbecea3a8b8da3ddc9adc80545133b5d6fd3d0` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/01/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/01/done.json) | 263 | untracked |
| `0ad023d6f0692e12991235d3ac92735e25dd85f24acdbc085d3058c97f77b920` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/01/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/01/intent.json) | 382 | untracked |
| `d94f8978bb2d08a8d9e55e32a36ad1054efeb00cdea51563881815693c7d5da2` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/02/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/02/done.json) | 297 | untracked |
| `77bbc3421001b1c12c7d15d20a8725827f00f554b8331f267ae3f938f57109a5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/02/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/02/intent.json) | 417 | untracked |
| `12fa81e3d118ee822cd569cc89284b269a5cdb72ab94b1c4871e09089f18a088` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/03/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/03/done.json) | 285 | untracked |
| `310ebea43bf87c7a29a3c099e2c92378eab056d5aa8306dc8664228618169d2a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/03/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/03/intent.json) | 403 | untracked |
| `f339f1b909e552b171fb7080a98b506e7a1bcfca8008d04226b31da8c177c292` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/04/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/04/done.json) | 292 | untracked |
| `0f65436c98c88a9319045a3aef6e8d5265d70f4a544b9126ccbd162873de7fd3` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/04/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/04/intent.json) | 411 | untracked |
| `66e6a5a39e47edf0371eb02d5b5ca36676d173ae2c6b77e76ed3f7ca2f0194ae` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/05/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/05/done.json) | 303 | untracked |
| `c99618c9451db8534ff1d7d61e0b67e3b3ef40bac38c2e01626513edf56885bd` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/05/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/05/intent.json) | 421 | untracked |
| `9b11596b29cd60cc5ff0771f81d1607e0663e7af2f6024c813b5e085fb5c6d2a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/06/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/06/done.json) | 301 | untracked |
| `894a8e805dbec3dbcf0c6a825f16cc786a4708cdf1dbe5b894461511e4bc8a78` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/06/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/06/intent.json) | 421 | untracked |
| `3dda078edf2a3f6751e91951320761647486b357f6dfadd9ce0a5e2eaeb04a5d` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/07/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/07/done.json) | 300 | untracked |
| `1a43f3fb1f457a3494365c90ef1c2d78bca1e894878877c7094a635413c0f306` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/07/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/07/intent.json) | 419 | untracked |
| `7090db58eb4609276ea03f23567804868a98409303454437f1b228b9c326005c` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/08/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/08/done.json) | 293 | untracked |
| `e24d7785a7da7c70038d4aa409d24735f8a858aca958c1ca9ab7b08bd2f08c55` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/08/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/08/intent.json) | 412 | untracked |
| `7e47fcb692d80aea5705eade1652d1675f439a0c5a188c6f401a2d52d4c19020` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/09/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/09/done.json) | 259 | untracked |
| `245f4651f91aec320f2cd6161380043168bc44306e77a6b546d562b94a849569` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/09/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/09/intent.json) | 378 | untracked |
| `6636bdcc6112d654c67f0bf30453bb58ea07738b1e9a4d9f72636540ce442d2d` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/10/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/10/done.json) | 263 | untracked |
| `0746590521759889c0148dd8c6bf77eacabd775a0fbfbacf0170294f4f39c669` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/10/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/10/intent.json) | 382 | untracked |
| `9d31cefc24bf075caba861fb9bba46742b25af961b37fb6b97ec242acf9e99b0` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/11/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/11/done.json) | 261 | untracked |
| `ec16c8218600292e83159ace1e968fcd1767b25c24bf4dd45c30e3d3bd94ee9c` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/11/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/11/intent.json) | 380 | untracked |
| `2be6407be6ec1d927d8400aee733c7a198c9abff24b82480c0b44fd82cf295f3` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/12/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/12/done.json) | 265 | untracked |
| `6e0d2c41f0c47d2012d28e5eaa55fecaa8f87f240693bb0694a1ec93580351c0` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/12/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/12/intent.json) | 386 | untracked |
| `9f82ea55d881f62e712043145798bf54a8c31972c816bf5bcd5144828a708002` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/13/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/13/done.json) | 288 | untracked |
| `7c90fbb7ad4659f16341937c2956c918b1e2af2c887772128c6b01f64af28916` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/13/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/13/intent.json) | 406 | untracked |
| `9d6c435d50e169db6dbca05c7ea144b64c972603d7a2404b44fb476cb50bf35c` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/14/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/14/done.json) | 287 | untracked |
| `c9442750a3b9215677c7d734ec0ea24413d095bddd5a2d5a65460f20482dd73e` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/14/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/14/intent.json) | 407 | untracked |
| `221bb27f41098dad8db9451dc7d2d853590be3c9e24cf97bcf43677b0ef082ca` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/15/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/15/done.json) | 278 | untracked |
| `9b7ec54b15a08878c4831484c246a4105519931861b1da1067463b7a7eacbd0f` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/15/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/15/intent.json) | 396 | untracked |
| `b10cca0c32cabbc914ec6ee96f0972047327366c2e32e7ba65a71fa90a2640ac` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/16/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/16/done.json) | 267 | untracked |
| `0706efd8cff399bc93eb5c154faaa58d6ad0eee3a375d543cd87bb9fd8615590` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/16/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/16/intent.json) | 385 | untracked |
| `dd93c186af56549f398f3e611f1691d2684ecb7a69c35e05dda9ffcf2bc5753b` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/17/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/17/done.json) | 273 | untracked |
| `04f617362dbf05c1c450ae874c2ff97f5eaa2d65b2fca471de7f0a8e79504f1d` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/17/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/17/intent.json) | 393 | untracked |
| `d8cc8757bff7091669e1b8043e6da67cb4ba720ecabef11689c4dd6312cd5c0a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/18/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/18/done.json) | 265 | untracked |
| `86cc9ddb4da6802c6234c701bdd87600085582b4c8278045cb09978a8a19bcec` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/18/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/18/intent.json) | 384 | untracked |
| `f8adb979f45bfaa7ff8b3d4a672742494e8e33b054b6f452f0054b6b947f4d7e` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/19/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/19/done.json) | 272 | untracked |
| `22ffb32ba302769b443904c6eb298aa4c04c2c10246dccb1e666b89d18258d01` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/19/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/19/intent.json) | 391 | untracked |
| `cece88ddd4d9b1ef5ec92d8e3ebd49f921b973bb6a30cf9499d0c9d71358294b` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/20/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/20/done.json) | 272 | untracked |
| `5a1187f07eea97d0eeff3aff8231da90586f627107dac9e4f8dae35f5433a89a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/20/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/20/intent.json) | 391 | untracked |
| `a58ef914cf658c0d8d2d263e04afd82a42f6157550114286599c0685032192c7` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/21/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/21/done.json) | 272 | untracked |
| `f6ff9ae391e5a4c0aebc875e91fc630fa3633da929b736369c7ad9b075f8d1da` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/21/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/21/intent.json) | 391 | untracked |
| `ae71b560559a27f2fb84ad975a8ec8f21d82cd6d336f88db03c9596a105197b9` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/22/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/22/done.json) | 272 | untracked |
| `378219efbcd72c18f0881a1114922a3f5804436ccf5130503079e3264cf3fdbc` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/22/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/22/intent.json) | 391 | untracked |
| `879d503d0cc94204e8b6307b418ead25b45ac6ba7e6a47a927af4473a42a2681` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/23/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/23/done.json) | 267 | untracked |
| `1a4beb8a8180e3dab60531597a0bf9d92bb542c7a8a60331b374b33211b10ae0` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/23/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/23/intent.json) | 386 | untracked |
| `da7b352ba2bdff04f84216dcd38938808d14f00da9e66ead2a2f5c1616aff630` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/24/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/24/done.json) | 277 | untracked |
| `12e39e4de6dffa550ccc5107d4f318e1637f926fa14d959586391822b7d3f464` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/24/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/24/intent.json) | 395 | untracked |
| `65b14feb9bd856eb6850d1545d50a1aaa3ea0225cf42e2e2ae2e53b848c3a898` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/25/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/25/done.json) | 255 | untracked |
| `eec63cdd6dbb560fd69d304b925b784eb4b14551c480a9130121c1510e148b9f` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/25/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/25/intent.json) | 374 | untracked |
| `f6990191e63a1051724c2c0ac05f7c739a77cf2f46f8ceadd17915a774d294f6` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/26/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/26/done.json) | 259 | untracked |
| `ac6b6028bb068a21ef63f9500e30886bc622624ed0353aa65d26baaf4303aee1` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/26/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/26/intent.json) | 380 | untracked |
| `dfd04f762c588459cd68701912cfe09ba91fac64b2800df3415354200e1e3370` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/27/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/27/done.json) | 272 | untracked |
| `2875a52c15cc7e0b59472ecefba270914db899bb16f25fe840d6da296488f1ab` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/27/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/27/intent.json) | 389 | untracked |
| `603d26c454ae6e768813daed06adc7d949d835c9473fc212989881d7ce821ecc` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/28/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/28/done.json) | 267 | untracked |
| `e6621736394fcba6d980b5dfb68ce7c13237147c53925b1f69699b73d5bbefce` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/28/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/28/intent.json) | 387 | untracked |
| `664825b3e2e8482af6ef88b2224d056ecd86e3c11996ec87123d1375e9a80ca2` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/29/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/29/done.json) | 261 | untracked |
| `dc913d378e513aca4ef35a225a74695560f9f9d002396b1259b7775012be6854` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/29/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/29/intent.json) | 380 | untracked |
| `7006c42d57ff51f497f00543f47f013aac6873f5ad3d569896d2c87c3bec47b5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/30/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/30/done.json) | 253 | untracked |
| `400723abe57becdb9e36f9c430596ff0dbcf21ca710142dc5e967b42adf1b8f6` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/30/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/30/intent.json) | 372 | untracked |
| `034dfc2d9865dbc467016b2b66d0974bc0a064b14b1e7373d8a6ee40bf6bd09c` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/31/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/31/done.json) | 257 | untracked |
| `f2b92f71e36c20c7d4f3c43118c3a9b81ff4bc8d59d85cd9d520efe0464c62db` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/31/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/31/intent.json) | 376 | untracked |
| `2ee05e968e8b30c93ae7f4929130b40248480266dab509af764d97e96c78c8bf` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/32/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/32/done.json) | 261 | untracked |
| `84a9af420b181dd865812a2690862f1705d16c21e88c41351c952f6284a379a4` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/32/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/32/intent.json) | 382 | untracked |
| `3edf96826df82e2bd7799d81d61cb67653cc5b0578aad4777e7bd364ae578a2b` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/33/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/33/done.json) | 258 | untracked |
| `ba9b3171de1de7b44eeff2c9983f2c221df4b65097430a373950a7e95c7d79f4` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/33/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/33/intent.json) | 378 | untracked |
| `90f8308bd2416ce44cf47e5acebe7c6c01d048aacdb72e5b352a684f2580baa5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/34/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/34/done.json) | 273 | untracked |
| `ad65a6cb58197cb2bc9c41cf0fb4e5f6dbd36c2f5d5214e69bdc47fb1b09fd47` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/34/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/34/intent.json) | 391 | untracked |
| `21b9c71c718b21b764c992b4d8e5f7337bee7d85be1cc461f4c7a25b3f20c59d` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/35/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/35/done.json) | 269 | untracked |
| `26053f88b9a50d2746992e8bad9c492a93fa8c95cff42e9b5d69e47e23ccff17` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/35/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/35/intent.json) | 389 | untracked |
| `f84f53e616059327870ef9b5801e45a27aaaff9df6ec8e11c1601b469ebd8380` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/36/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/36/done.json) | 275 | untracked |
| `9ba0c9d696c258047479c068ea52b2abf16face6c54aaebc28ab99cbd6ba232b` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/36/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/36/intent.json) | 393 | untracked |
| `70822c8afc58fcff0acd1306f4c6fa5df9cb75ab321e9576b0eed99ad34d80e5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/37/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/37/done.json) | 271 | untracked |
| `72d40ce8c9bf451ded4c7f2b92393c7564c0c837b8eeac797e1b5e193489b24a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/37/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/37/intent.json) | 391 | untracked |
| `ae3681ccb380bf3d5a0f617fe5421c13c11424c38e5e760c18020895ccc09274` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/38/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/38/done.json) | 261 | untracked |
| `b8d8558e90f3680b5510b20454e7fa63a72ec97d5a29be38f1b3698a90402fdc` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/38/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/38/intent.json) | 381 | untracked |
| `6003be46958bcdb6bcc472fa76d956f4017720e3d6b74fe990e606a8eb0c2e33` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/39/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/39/done.json) | 265 | untracked |
| `12c3eb0d44e16c23e872036a83dfe7376e679b83aecc16e7893c1c698f9cc9b0` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/39/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/39/intent.json) | 384 | untracked |
| `9de25e942015ea639f3bd87d7f2be7684bf2888b90f2f353f5f47c14839d92a1` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/40/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/40/done.json) | 265 | untracked |
| `1067fbe3d55f6ecb1f018b157f52eed9f7bddc528e1a16f8152eeea36ec0725d` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/40/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/40/intent.json) | 384 | untracked |
| `e4799767a17b959f6fb8aac90f6365e34b262438555d00f2b0ec26e88c0a5592` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/41/done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/41/done.json) | 262 | untracked |
| `1acd65f98032d5a7209661d41a7855e17dc777dcaa30f208cd59a831cd63f647` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/41/intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/41/intent.json) | 382 | untracked |
| `d2cc24b6a68c77e89147c4b310e3ce2f65cbcc66a4ae153c8335e6ae7d08dbc2` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/package-done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/package-done.json) | 12,752 | untracked |
| `864c11262fd49630980ceb904b873869a9b22132dbe1a7b79c627ec5c2c35803` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/package-intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/package-intent.json) | 12,746 | untracked |
| `2de94131cb440e534fd1541d37906a80f4ae64dc36e5ba7af63242a86fb142bf` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/start-done.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/start-done.json) | 728 | untracked |
| `3a745606ef021618cadeb6c6eb5737625481fc1f47e09c4f06fd2d8915aeb81a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/start-intent.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/start-intent.json) | 546,571 | untracked |
| `4a2a250fd8b0a90c61f124d6833c8877861916a1b4c1ea8e14a5dd114f1dfd77` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md) | 1,665 | untracked |
| `7afd365df928537f8eee5c7164a0acd3c6b6bba400779fdf4dddb589ef55cc58` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/candidate-index-stat-diagnosis.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/candidate-index-stat-diagnosis.json) | 1,405 | untracked |
| `13539da073b3b38cb7b813f1dc9bbebd2dc804d0a01254694da2722ca6ff85f4` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/final-preservation.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/final-preservation.json) | 1,379 | untracked |
| `985f81c29af20abba39c8d3e6511cd7e8c73097b0869a4b357a2a4d179303235` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/01-governance.stdout.bin`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/01-governance.stdout.bin) | 1,425 | untracked |
| `a86ea1c6bad0a87ad559366edd96b257f2b71edabd2d56a110a14f9f74f57d24` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.command.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.command.json) | 1,413 | untracked |
| `df28241e7e4e12a3b07f4f02f7d475477652fc754dde45f88a867991833aa6a5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.stdout.bin`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.stdout.bin) | 1,444 | untracked |
| `f129299ea7ecd05fdf10febe71b39a58bd0c2fb64f8a0e7389d098d31183c4e1` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/final-governance.tool-output.txt`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/final-governance.tool-output.txt) | 1,441 | untracked |
| `556800da46b6158105220a0a530ce45c034ec96c5fa2d2571508a7fda7724729` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/preservation-after-a3-fail.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/preservation-after-a3-fail.json) | 1,396 | untracked |
| `804f850e385260b831f1e27ccc6ae45a7382a5857ed351b8cfee4462d2a93f1e` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md) | 2,055 | untracked |
| `e99ce6f5df04d29f3c05ddc8087a1e18745821e79d5007ac9fc9ccbec3cd6a83` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/manifest.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/manifest.json) | 1,343 | untracked |
| `78ff95ca590c429b434a9dd7380a978109a823ba73b6fa7f3ae3e5d3a73d8654` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/README.md`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/README.md) | 1,664 | untracked |
| `54ddad42241d6f3ce8e3e2b23ce7ce03111c3dfd6217f33b32649baf456ff383` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/baseline.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/baseline.json) | 1,347 | untracked |
| `290b1acc4f289db78da32e2e2098f7bc9befa4ae9472de67e676fd7c2868dff1` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/result.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/result.json) | 1,386 | untracked |
| `2ded7b03dd7fe11a0f93596e6680b1c2c5fa697bd7e770e09f2231999895b687` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/stdout.txt`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/stdout.txt) | 1,419 | untracked |
| `5721844203860607f6a528207596fa08e8207a7e6e853f4c6ea15b4c35590fe7` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-timeout120.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-timeout120.json) | 1,370 | untracked |
| `ff4b2b89d26cafc156cfc07ce572d5b61f6cbdb94a73c2324354d71fe6aca033` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.json) | 1,348 | untracked |
| `6dafeea4b66738d70125e75f6badcdab1b761c6ac274fee12cf60680e3f173c2` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.stdout.txt`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.stdout.txt) | 1,395 | untracked |
| `23c2f6716d5f33613af4883db62834b733e90079de8d5df6bed479f4ebf2a4b4` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/manifest.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/manifest.json) | 1,345 | untracked |
| `eaec6a2e52bcf0789e126e2a4453b90621db1c7a5fa9da0db2e4fd3e7c2b97fd` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/01.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/01.json) | 1,357 | untracked |
| `d5cab5bb76ac16cb6d4d8644ccca5c85dceba38d1adaa975024dd877bfcb8ce5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/02.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/02.json) | 1,357 | untracked |
| `2fd54e680d5536c266e0e9ab5a2458395ccbaf5bf16fd45ef9c171158dc27be5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/03.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/03.json) | 1,357 | untracked |
| `dd2f6e1abc5274ce1d559b715cbd29493a7676423e3ff4653b296e3e9f637eb6` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-initial-fail.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-initial-fail.json) | 1,359 | untracked |
| `bb7144c227665be5284f294b17390ffecd7aa3b2370605900f826af5e627e281` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-results.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-results.json) | 1,349 | untracked |
| `9670cc61bcfb5df791d5d1cb03529fb8f6cb14665008456508f8874a700b04a9` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/verification-summary.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/verification-summary.json) | 1,368 | untracked |
| `e578fa74cd2157a6f749bed02272799dfce634846a09f9fdb136e51b1791c3d1` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md) | 1,658 | untracked |
| `6a59ebc74b27cb30b5da203231d74cd969c8a02fcd529268175840a2100f0f2a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/baseline.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/baseline.json) | 1,341 | untracked |
| `7c0e88c6a96a5f0438fffdfa6e867caf72ed343eb8c20c4b326aecd61c85c6a5` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final-exit.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final-exit.json) | 1,363 | untracked |
| `0d838ee60fc812ea83c455276c051ee58e63f83a67c5ba223a44dfae41e99497` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final.json) | 1,356 | untracked |
| `6abc09ad8b948aa318644cc27d0f8168c96e6f241671557d0e9e977e6b42c02a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.initial.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.initial.json) | 1,343 | untracked |
| `30eb5328fc00db1ed4c5c511ff9202a9b1f35daa8d82ec1853b7062fb749c738` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.json) | 1,327 | untracked |
| `bb76f88bf6558d2110480a02ba3bd2f0a29b792260644f6202f7310b90c38d49` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md) | 1,660 | untracked |
| `38174d455b078ac8e1ee97e1aaa287a640bae82e4fa4c60eae6d0cf5360142c4` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json) | 1,343 | untracked |
| `d87fa367f1f39bc72c53688f5fcdc867c6e6bca6bd7326a6b1417b779d8fc7af` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/edits.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/edits.json) | 1,336 | untracked |
| `7d437382cff80fa30a168841f36d7e1ec0ff5a2d6d87628b8aebfc40b37597a0` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final-run.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final-run.json) | 1,364 | untracked |
| `32e1c43d268b6770b4cb65502688ca4811a3834199bae896e96fc6d4e6340d2a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final.json) | 1,358 | untracked |
| `f3d5d923b309d999d090ac498db6285f0ca97c38138b92f9cdfaac90c7b5f00b` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff-run.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff-run.json) | 1,368 | untracked |
| `2e52d4d4133bd8210a370358d9d807ce47deb8b1f3c2a6cad50e58a6b72508fd` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff.json) | 1,362 | untracked |
| `6d6c12c66d213ddef15db0af6469e485792d412d22b4ffd00cc578d8cc057204` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.final.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.final.json) | 1,342 | untracked |
| `03c6fafe079c134839e2ec963af6e69f2df8684f92f75907b1607de088d1cdc8` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.preflight.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.preflight.json) | 1,349 | untracked |
| `fc2d7003bda6c1210db3343645611d2a1ea95c527c730007da34b98dce051e49` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.scope-fix.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.scope-fix.json) | 1,349 | untracked |
| `2c7ab90afc52a5f82eeee4bcad6a67532f10586eb27ce483220a0e664bad36b0` | [`docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/scenarios.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/scenarios.json) | 1,344 | untracked |
| `abf77423fcc7d3f1507205c55837982eab1591fb14f5bb9946cb11ab4345e8b6` | [`docs/verification-evidence/git-recording-retention/m2-supplement/provenance.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/provenance.json) | 83,940 | untracked |
| `bbfdcdfd66d576a10c8f59320812d917ee25566589958dc54d38b072f604523a` | [`docs/verification-evidence/git-recording-retention/m2-supplement/r5-binding-recovery-01/R5-consumer-map.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/r5-binding-recovery-01/R5-consumer-map.json) | 1,648,246 | untracked |
| `da0b9aa2d75c6ebca3cc921291c24f2e524d0a1e1c4e68a866f840f9b0a970a3` | [`docs/verification-evidence/git-recording-retention/m2-supplement/r5-support/independent-review-source.txt.gz`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/r5-support/independent-review-source.txt.gz) | 7,082 | untracked |
| `9928aa5cb222aaa77503e008103c70d799e396699cb030e44ff14eee599a52db` | [`docs/verification-evidence/git-recording-retention/m2-supplement/r5-support/representations.json`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/r5-support/representations.json) | 11,827 | untracked |
| `e6d398485c7466480328b4c95cbfc038fd7ac3de593b194a8835e2e7ba22d1de` | [`docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-01.tar.gz`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-01.tar.gz) | 282,687 | untracked |
| `70ae07317d9d370636b4bf09d28188fcda800caad8a517d71d0e925997f0f2f3` | [`docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-02.tar.gz`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-02.tar.gz) | 13,957 | untracked |
| `b87c1bb19d47a7effc7bec879ff1c9a67dd257a7811867a48e99d574170d1761` | [`docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-03.tar.gz`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-03.tar.gz) | 191,159 | untracked |
| `b3d8ef89ff70b8dc7c490bb86499c57d71fc3b0dacba2cf401ced68121dae5f2` | [`docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-04.tar.gz`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-04.tar.gz) | 176,477 | untracked |
| `2f9f1704303ce6905c539f42ae4725e4b5b8d3db6dbe8b10b22eee61093cf762` | [`docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-05.tar.gz`](../../../docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-05.tar.gz) | 273,965 | untracked |
| `33404bdfae3a367e43c82330a3536be6d6b168134518abd4687e339db7a6f852` | [`scripts/check_git_recording_retention.py`](../../../scripts/check_git_recording_retention.py) | 40,201 | untracked |
| `63da651d8cdd0ac98d152f245bc78f4410dbfefba4cf814de5c63e10e8d75ccb` | [`scripts/run_m2_supplement.py`](../../../scripts/run_m2_supplement.py) | 31,755 | untracked |
| `8cf683af4b10b45529788dca5341f86b2281ef3f771ce47d4cdf04546d2c761a` | [`tests/unit/test_git_recording_retention.py`](../../../tests/unit/test_git_recording_retention.py) | 23,154 | untracked |


<!-- agent-review-binding:v2
{
  "base_revision": "d5f1df91570438b9b79e654d3ddabf8ff8c2637f",
  "review_id": "m2-supplement-cpm-attempt-01-2026-11-06-r01",
  "reviewer_role": "Antigravity independent read-only session; direct review recording under user authorization",
  "snapshot_path": "docs/review-snapshots/governance-git-recording-retention/m2-supplement-cpm-attempt-01-2026-11-06-r01.json",
  "subjects": [
    {
      "path": "docs/current.md",
      "sha256": "7f79546ecf5b329203f82f9c53626a2bfadd4f34514827993a95ff2401fea1fd",
      "size": 265088,
      "state": "modified"
    },
    {
      "path": "docs/plans/git-recording-m2-supplement-amendment.md",
      "sha256": "ddb177c54a4c7b74d9df551cae0fb9a881eb96ab51c5bbe5eee864263442f834",
      "size": 35268,
      "state": "untracked"
    },
    {
      "path": "docs/plans/m2-supplement-r5-lossless-decision.md",
      "sha256": "00dfa68ec7731c8d569414f6f3f7378552b892431c09d98b1f0651e2d03c5490",
      "size": 12081,
      "state": "untracked"
    },
    {
      "path": "docs/plans/m2-supplement-s0-exception-resource-admission.md",
      "sha256": "ac2fc516e9dcf480961749dff7cc48991c1fdbe0d20009afc210d4b14a168af3",
      "size": 18105,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md",
      "sha256": "4a2a250fd8b0a90c61f124d6833c8877861916a1b4c1ea8e14a5dd114f1dfd77",
      "size": 1665,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/candidate-index-stat-diagnosis.json",
      "sha256": "7afd365df928537f8eee5c7164a0acd3c6b6bba400779fdf4dddb589ef55cc58",
      "size": 1405,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/final-preservation.json",
      "sha256": "13539da073b3b38cb7b813f1dc9bbebd2dc804d0a01254694da2722ca6ff85f4",
      "size": 1379,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/01-governance.stdout.bin",
      "sha256": "985f81c29af20abba39c8d3e6511cd7e8c73097b0869a4b357a2a4d179303235",
      "size": 1425,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.command.json",
      "sha256": "a86ea1c6bad0a87ad559366edd96b257f2b71edabd2d56a110a14f9f74f57d24",
      "size": 1413,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.stdout.bin",
      "sha256": "df28241e7e4e12a3b07f4f02f7d475477652fc754dde45f88a867991833aa6a5",
      "size": 1444,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/final-governance.tool-output.txt",
      "sha256": "f129299ea7ecd05fdf10febe71b39a58bd0c2fb64f8a0e7389d098d31183c4e1",
      "size": 1441,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/preservation-after-a3-fail.json",
      "sha256": "556800da46b6158105220a0a530ce45c034ec96c5fa2d2571508a7fda7724729",
      "size": 1396,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md",
      "sha256": "804f850e385260b831f1e27ccc6ae45a7382a5857ed351b8cfee4462d2a93f1e",
      "size": 2055,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/manifest.json",
      "sha256": "e99ce6f5df04d29f3c05ddc8087a1e18745821e79d5007ac9fc9ccbec3cd6a83",
      "size": 1343,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/README.md",
      "sha256": "78ff95ca590c429b434a9dd7380a978109a823ba73b6fa7f3ae3e5d3a73d8654",
      "size": 1664,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/baseline.json",
      "sha256": "54ddad42241d6f3ce8e3e2b23ce7ce03111c3dfd6217f33b32649baf456ff383",
      "size": 1347,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/result.json",
      "sha256": "290b1acc4f289db78da32e2e2098f7bc9befa4ae9472de67e676fd7c2868dff1",
      "size": 1386,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/stdout.txt",
      "sha256": "2ded7b03dd7fe11a0f93596e6680b1c2c5fa697bd7e770e09f2231999895b687",
      "size": 1419,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-timeout120.json",
      "sha256": "5721844203860607f6a528207596fa08e8207a7e6e853f4c6ea15b4c35590fe7",
      "size": 1370,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.json",
      "sha256": "ff4b2b89d26cafc156cfc07ce572d5b61f6cbdb94a73c2324354d71fe6aca033",
      "size": 1348,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.stdout.txt",
      "sha256": "6dafeea4b66738d70125e75f6badcdab1b761c6ac274fee12cf60680e3f173c2",
      "size": 1395,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/manifest.json",
      "sha256": "23c2f6716d5f33613af4883db62834b733e90079de8d5df6bed479f4ebf2a4b4",
      "size": 1345,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/01.json",
      "sha256": "eaec6a2e52bcf0789e126e2a4453b90621db1c7a5fa9da0db2e4fd3e7c2b97fd",
      "size": 1357,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/02.json",
      "sha256": "d5cab5bb76ac16cb6d4d8644ccca5c85dceba38d1adaa975024dd877bfcb8ce5",
      "size": 1357,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/03.json",
      "sha256": "2fd54e680d5536c266e0e9ab5a2458395ccbaf5bf16fd45ef9c171158dc27be5",
      "size": 1357,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-initial-fail.json",
      "sha256": "dd2f6e1abc5274ce1d559b715cbd29493a7676423e3ff4653b296e3e9f637eb6",
      "size": 1359,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-results.json",
      "sha256": "bb7144c227665be5284f294b17390ffecd7aa3b2370605900f826af5e627e281",
      "size": 1349,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/verification-summary.json",
      "sha256": "9670cc61bcfb5df791d5d1cb03529fb8f6cb14665008456508f8874a700b04a9",
      "size": 1368,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md",
      "sha256": "e578fa74cd2157a6f749bed02272799dfce634846a09f9fdb136e51b1791c3d1",
      "size": 1658,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/baseline.json",
      "sha256": "6a59ebc74b27cb30b5da203231d74cd969c8a02fcd529268175840a2100f0f2a",
      "size": 1341,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final-exit.json",
      "sha256": "7c0e88c6a96a5f0438fffdfa6e867caf72ed343eb8c20c4b326aecd61c85c6a5",
      "size": 1363,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final.json",
      "sha256": "0d838ee60fc812ea83c455276c051ee58e63f83a67c5ba223a44dfae41e99497",
      "size": 1356,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.initial.json",
      "sha256": "6abc09ad8b948aa318644cc27d0f8168c96e6f241671557d0e9e977e6b42c02a",
      "size": 1343,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.json",
      "sha256": "30eb5328fc00db1ed4c5c511ff9202a9b1f35daa8d82ec1853b7062fb749c738",
      "size": 1327,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md",
      "sha256": "bb76f88bf6558d2110480a02ba3bd2f0a29b792260644f6202f7310b90c38d49",
      "size": 1660,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json",
      "sha256": "38174d455b078ac8e1ee97e1aaa287a640bae82e4fa4c60eae6d0cf5360142c4",
      "size": 1343,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/edits.json",
      "sha256": "d87fa367f1f39bc72c53688f5fcdc867c6e6bca6bd7326a6b1417b779d8fc7af",
      "size": 1336,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final-run.json",
      "sha256": "7d437382cff80fa30a168841f36d7e1ec0ff5a2d6d87628b8aebfc40b37597a0",
      "size": 1364,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final.json",
      "sha256": "32e1c43d268b6770b4cb65502688ca4811a3834199bae896e96fc6d4e6340d2a",
      "size": 1358,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff-run.json",
      "sha256": "f3d5d923b309d999d090ac498db6285f0ca97c38138b92f9cdfaac90c7b5f00b",
      "size": 1368,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff.json",
      "sha256": "2e52d4d4133bd8210a370358d9d807ce47deb8b1f3c2a6cad50e58a6b72508fd",
      "size": 1362,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.final.json",
      "sha256": "6d6c12c66d213ddef15db0af6469e485792d412d22b4ffd00cc578d8cc057204",
      "size": 1342,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.preflight.json",
      "sha256": "03c6fafe079c134839e2ec963af6e69f2df8684f92f75907b1607de088d1cdc8",
      "size": 1349,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.scope-fix.json",
      "sha256": "fc2d7003bda6c1210db3343645611d2a1ea95c527c730007da34b98dce051e49",
      "size": 1349,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/scenarios.json",
      "sha256": "2c7ab90afc52a5f82eeee4bcad6a67532f10586eb27ce483220a0e664bad36b0",
      "size": 1344,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/CP-M.json",
      "sha256": "f205a8769ccc22c37e83d42d31ef186644ed390b3d6245cbc5640bea2ff1a74c",
      "size": 393,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/CP-T.json",
      "sha256": "c3f45403d46c083a94045fc17bd43201aa9cdb30974c1b41d8b09e4149acbc88",
      "size": 1312,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/E1.json",
      "sha256": "1bf88031e65e4ec0422bbe7cc3416aa06f395818e353bda8c249ec0e34edc5da",
      "size": 253,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/HANDOFF.md",
      "sha256": "4cc467402abfb4e4f08bc1b4853616d2f4b04d00b3a12956a1b09339dabc78d5",
      "size": 2863,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S1-preparation.json",
      "sha256": "c45aef29ab80064c824ccdb04414f018561ca0fe72ece36631c6c561f2583342",
      "size": 13946,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S2.json",
      "sha256": "199b2c9e50fa77faf47254f11a709e7d36435f09dc168b89883e112eec5dc48f",
      "size": 16731,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/S3-selection.json",
      "sha256": "61a1a3ad8f64bc354640c802dae82053e566e4798ee6b286f5c1bc90a4816202",
      "size": 415989,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/exact-gates.json",
      "sha256": "61ac22faef58ff52555ef217c4f0995eae31cde7acd75d1425ce53b4df395f2e",
      "size": 354,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/01/done.json",
      "sha256": "8e107032dbc6e22bc41f9c3c02dbecea3a8b8da3ddc9adc80545133b5d6fd3d0",
      "size": 263,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/01/intent.json",
      "sha256": "0ad023d6f0692e12991235d3ac92735e25dd85f24acdbc085d3058c97f77b920",
      "size": 382,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/02/done.json",
      "sha256": "d94f8978bb2d08a8d9e55e32a36ad1054efeb00cdea51563881815693c7d5da2",
      "size": 297,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/02/intent.json",
      "sha256": "77bbc3421001b1c12c7d15d20a8725827f00f554b8331f267ae3f938f57109a5",
      "size": 417,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/03/done.json",
      "sha256": "12fa81e3d118ee822cd569cc89284b269a5cdb72ab94b1c4871e09089f18a088",
      "size": 285,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/03/intent.json",
      "sha256": "310ebea43bf87c7a29a3c099e2c92378eab056d5aa8306dc8664228618169d2a",
      "size": 403,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/04/done.json",
      "sha256": "f339f1b909e552b171fb7080a98b506e7a1bcfca8008d04226b31da8c177c292",
      "size": 292,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/04/intent.json",
      "sha256": "0f65436c98c88a9319045a3aef6e8d5265d70f4a544b9126ccbd162873de7fd3",
      "size": 411,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/05/done.json",
      "sha256": "66e6a5a39e47edf0371eb02d5b5ca36676d173ae2c6b77e76ed3f7ca2f0194ae",
      "size": 303,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/05/intent.json",
      "sha256": "c99618c9451db8534ff1d7d61e0b67e3b3ef40bac38c2e01626513edf56885bd",
      "size": 421,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/06/done.json",
      "sha256": "9b11596b29cd60cc5ff0771f81d1607e0663e7af2f6024c813b5e085fb5c6d2a",
      "size": 301,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/06/intent.json",
      "sha256": "894a8e805dbec3dbcf0c6a825f16cc786a4708cdf1dbe5b894461511e4bc8a78",
      "size": 421,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/07/done.json",
      "sha256": "3dda078edf2a3f6751e91951320761647486b357f6dfadd9ce0a5e2eaeb04a5d",
      "size": 300,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/07/intent.json",
      "sha256": "1a43f3fb1f457a3494365c90ef1c2d78bca1e894878877c7094a635413c0f306",
      "size": 419,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/08/done.json",
      "sha256": "7090db58eb4609276ea03f23567804868a98409303454437f1b228b9c326005c",
      "size": 293,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/08/intent.json",
      "sha256": "e24d7785a7da7c70038d4aa409d24735f8a858aca958c1ca9ab7b08bd2f08c55",
      "size": 412,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/09/done.json",
      "sha256": "7e47fcb692d80aea5705eade1652d1675f439a0c5a188c6f401a2d52d4c19020",
      "size": 259,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/09/intent.json",
      "sha256": "245f4651f91aec320f2cd6161380043168bc44306e77a6b546d562b94a849569",
      "size": 378,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/10/done.json",
      "sha256": "6636bdcc6112d654c67f0bf30453bb58ea07738b1e9a4d9f72636540ce442d2d",
      "size": 263,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/10/intent.json",
      "sha256": "0746590521759889c0148dd8c6bf77eacabd775a0fbfbacf0170294f4f39c669",
      "size": 382,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/11/done.json",
      "sha256": "9d31cefc24bf075caba861fb9bba46742b25af961b37fb6b97ec242acf9e99b0",
      "size": 261,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/11/intent.json",
      "sha256": "ec16c8218600292e83159ace1e968fcd1767b25c24bf4dd45c30e3d3bd94ee9c",
      "size": 380,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/12/done.json",
      "sha256": "2be6407be6ec1d927d8400aee733c7a198c9abff24b82480c0b44fd82cf295f3",
      "size": 265,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/12/intent.json",
      "sha256": "6e0d2c41f0c47d2012d28e5eaa55fecaa8f87f240693bb0694a1ec93580351c0",
      "size": 386,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/13/done.json",
      "sha256": "9f82ea55d881f62e712043145798bf54a8c31972c816bf5bcd5144828a708002",
      "size": 288,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/13/intent.json",
      "sha256": "7c90fbb7ad4659f16341937c2956c918b1e2af2c887772128c6b01f64af28916",
      "size": 406,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/14/done.json",
      "sha256": "9d6c435d50e169db6dbca05c7ea144b64c972603d7a2404b44fb476cb50bf35c",
      "size": 287,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/14/intent.json",
      "sha256": "c9442750a3b9215677c7d734ec0ea24413d095bddd5a2d5a65460f20482dd73e",
      "size": 407,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/15/done.json",
      "sha256": "221bb27f41098dad8db9451dc7d2d853590be3c9e24cf97bcf43677b0ef082ca",
      "size": 278,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/15/intent.json",
      "sha256": "9b7ec54b15a08878c4831484c246a4105519931861b1da1067463b7a7eacbd0f",
      "size": 396,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/16/done.json",
      "sha256": "b10cca0c32cabbc914ec6ee96f0972047327366c2e32e7ba65a71fa90a2640ac",
      "size": 267,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/16/intent.json",
      "sha256": "0706efd8cff399bc93eb5c154faaa58d6ad0eee3a375d543cd87bb9fd8615590",
      "size": 385,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/17/done.json",
      "sha256": "dd93c186af56549f398f3e611f1691d2684ecb7a69c35e05dda9ffcf2bc5753b",
      "size": 273,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/17/intent.json",
      "sha256": "04f617362dbf05c1c450ae874c2ff97f5eaa2d65b2fca471de7f0a8e79504f1d",
      "size": 393,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/18/done.json",
      "sha256": "d8cc8757bff7091669e1b8043e6da67cb4ba720ecabef11689c4dd6312cd5c0a",
      "size": 265,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/18/intent.json",
      "sha256": "86cc9ddb4da6802c6234c701bdd87600085582b4c8278045cb09978a8a19bcec",
      "size": 384,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/19/done.json",
      "sha256": "f8adb979f45bfaa7ff8b3d4a672742494e8e33b054b6f452f0054b6b947f4d7e",
      "size": 272,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/19/intent.json",
      "sha256": "22ffb32ba302769b443904c6eb298aa4c04c2c10246dccb1e666b89d18258d01",
      "size": 391,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/20/done.json",
      "sha256": "cece88ddd4d9b1ef5ec92d8e3ebd49f921b973bb6a30cf9499d0c9d71358294b",
      "size": 272,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/20/intent.json",
      "sha256": "5a1187f07eea97d0eeff3aff8231da90586f627107dac9e4f8dae35f5433a89a",
      "size": 391,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/21/done.json",
      "sha256": "a58ef914cf658c0d8d2d263e04afd82a42f6157550114286599c0685032192c7",
      "size": 272,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/21/intent.json",
      "sha256": "f6ff9ae391e5a4c0aebc875e91fc630fa3633da929b736369c7ad9b075f8d1da",
      "size": 391,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/22/done.json",
      "sha256": "ae71b560559a27f2fb84ad975a8ec8f21d82cd6d336f88db03c9596a105197b9",
      "size": 272,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/22/intent.json",
      "sha256": "378219efbcd72c18f0881a1114922a3f5804436ccf5130503079e3264cf3fdbc",
      "size": 391,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/23/done.json",
      "sha256": "879d503d0cc94204e8b6307b418ead25b45ac6ba7e6a47a927af4473a42a2681",
      "size": 267,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/23/intent.json",
      "sha256": "1a4beb8a8180e3dab60531597a0bf9d92bb542c7a8a60331b374b33211b10ae0",
      "size": 386,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/24/done.json",
      "sha256": "da7b352ba2bdff04f84216dcd38938808d14f00da9e66ead2a2f5c1616aff630",
      "size": 277,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/24/intent.json",
      "sha256": "12e39e4de6dffa550ccc5107d4f318e1637f926fa14d959586391822b7d3f464",
      "size": 395,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/25/done.json",
      "sha256": "65b14feb9bd856eb6850d1545d50a1aaa3ea0225cf42e2e2ae2e53b848c3a898",
      "size": 255,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/25/intent.json",
      "sha256": "eec63cdd6dbb560fd69d304b925b784eb4b14551c480a9130121c1510e148b9f",
      "size": 374,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/26/done.json",
      "sha256": "f6990191e63a1051724c2c0ac05f7c739a77cf2f46f8ceadd17915a774d294f6",
      "size": 259,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/26/intent.json",
      "sha256": "ac6b6028bb068a21ef63f9500e30886bc622624ed0353aa65d26baaf4303aee1",
      "size": 380,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/27/done.json",
      "sha256": "dfd04f762c588459cd68701912cfe09ba91fac64b2800df3415354200e1e3370",
      "size": 272,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/27/intent.json",
      "sha256": "2875a52c15cc7e0b59472ecefba270914db899bb16f25fe840d6da296488f1ab",
      "size": 389,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/28/done.json",
      "sha256": "603d26c454ae6e768813daed06adc7d949d835c9473fc212989881d7ce821ecc",
      "size": 267,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/28/intent.json",
      "sha256": "e6621736394fcba6d980b5dfb68ce7c13237147c53925b1f69699b73d5bbefce",
      "size": 387,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/29/done.json",
      "sha256": "664825b3e2e8482af6ef88b2224d056ecd86e3c11996ec87123d1375e9a80ca2",
      "size": 261,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/29/intent.json",
      "sha256": "dc913d378e513aca4ef35a225a74695560f9f9d002396b1259b7775012be6854",
      "size": 380,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/30/done.json",
      "sha256": "7006c42d57ff51f497f00543f47f013aac6873f5ad3d569896d2c87c3bec47b5",
      "size": 253,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/30/intent.json",
      "sha256": "400723abe57becdb9e36f9c430596ff0dbcf21ca710142dc5e967b42adf1b8f6",
      "size": 372,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/31/done.json",
      "sha256": "034dfc2d9865dbc467016b2b66d0974bc0a064b14b1e7373d8a6ee40bf6bd09c",
      "size": 257,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/31/intent.json",
      "sha256": "f2b92f71e36c20c7d4f3c43118c3a9b81ff4bc8d59d85cd9d520efe0464c62db",
      "size": 376,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/32/done.json",
      "sha256": "2ee05e968e8b30c93ae7f4929130b40248480266dab509af764d97e96c78c8bf",
      "size": 261,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/32/intent.json",
      "sha256": "84a9af420b181dd865812a2690862f1705d16c21e88c41351c952f6284a379a4",
      "size": 382,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/33/done.json",
      "sha256": "3edf96826df82e2bd7799d81d61cb67653cc5b0578aad4777e7bd364ae578a2b",
      "size": 258,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/33/intent.json",
      "sha256": "ba9b3171de1de7b44eeff2c9983f2c221df4b65097430a373950a7e95c7d79f4",
      "size": 378,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/34/done.json",
      "sha256": "90f8308bd2416ce44cf47e5acebe7c6c01d048aacdb72e5b352a684f2580baa5",
      "size": 273,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/34/intent.json",
      "sha256": "ad65a6cb58197cb2bc9c41cf0fb4e5f6dbd36c2f5d5214e69bdc47fb1b09fd47",
      "size": 391,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/35/done.json",
      "sha256": "21b9c71c718b21b764c992b4d8e5f7337bee7d85be1cc461f4c7a25b3f20c59d",
      "size": 269,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/35/intent.json",
      "sha256": "26053f88b9a50d2746992e8bad9c492a93fa8c95cff42e9b5d69e47e23ccff17",
      "size": 389,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/36/done.json",
      "sha256": "f84f53e616059327870ef9b5801e45a27aaaff9df6ec8e11c1601b469ebd8380",
      "size": 275,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/36/intent.json",
      "sha256": "9ba0c9d696c258047479c068ea52b2abf16face6c54aaebc28ab99cbd6ba232b",
      "size": 393,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/37/done.json",
      "sha256": "70822c8afc58fcff0acd1306f4c6fa5df9cb75ab321e9576b0eed99ad34d80e5",
      "size": 271,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/37/intent.json",
      "sha256": "72d40ce8c9bf451ded4c7f2b92393c7564c0c837b8eeac797e1b5e193489b24a",
      "size": 391,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/38/done.json",
      "sha256": "ae3681ccb380bf3d5a0f617fe5421c13c11424c38e5e760c18020895ccc09274",
      "size": 261,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/38/intent.json",
      "sha256": "b8d8558e90f3680b5510b20454e7fa63a72ec97d5a29be38f1b3698a90402fdc",
      "size": 381,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/39/done.json",
      "sha256": "6003be46958bcdb6bcc472fa76d956f4017720e3d6b74fe990e606a8eb0c2e33",
      "size": 265,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/39/intent.json",
      "sha256": "12c3eb0d44e16c23e872036a83dfe7376e679b83aecc16e7893c1c698f9cc9b0",
      "size": 384,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/40/done.json",
      "sha256": "9de25e942015ea639f3bd87d7f2be7684bf2888b90f2f353f5f47c14839d92a1",
      "size": 265,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/40/intent.json",
      "sha256": "1067fbe3d55f6ecb1f018b157f52eed9f7bddc528e1a16f8152eeea36ec0725d",
      "size": 384,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/41/done.json",
      "sha256": "e4799767a17b959f6fb8aac90f6365e34b262438555d00f2b0ec26e88c0a5592",
      "size": 262,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/41/intent.json",
      "sha256": "1acd65f98032d5a7209661d41a7855e17dc777dcaa30f208cd59a831cd63f647",
      "size": 382,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/package-done.json",
      "sha256": "d2cc24b6a68c77e89147c4b310e3ce2f65cbcc66a4ae153c8335e6ae7d08dbc2",
      "size": 12752,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/promotion/package-intent.json",
      "sha256": "864c11262fd49630980ceb904b873869a9b22132dbe1a7b79c627ec5c2c35803",
      "size": 12746,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/start-done.json",
      "sha256": "2de94131cb440e534fd1541d37906a80f4ae64dc36e5ba7af63242a86fb142bf",
      "size": 728,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/attempt-01/start-intent.json",
      "sha256": "3a745606ef021618cadeb6c6eb5737625481fc1f47e09c4f06fd2d8915aeb81a",
      "size": 546571,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/README.md",
      "sha256": "4a2a250fd8b0a90c61f124d6833c8877861916a1b4c1ea8e14a5dd114f1dfd77",
      "size": 1665,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/candidate-index-stat-diagnosis.json",
      "sha256": "7afd365df928537f8eee5c7164a0acd3c6b6bba400779fdf4dddb589ef55cc58",
      "size": 1405,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/final-preservation.json",
      "sha256": "13539da073b3b38cb7b813f1dc9bbebd2dc804d0a01254694da2722ca6ff85f4",
      "size": 1379,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/01-governance.stdout.bin",
      "sha256": "985f81c29af20abba39c8d3e6511cd7e8c73097b0869a4b357a2a4d179303235",
      "size": 1425,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.command.json",
      "sha256": "a86ea1c6bad0a87ad559366edd96b257f2b71edabd2d56a110a14f9f74f57d24",
      "size": 1413,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/02-whitespace-worktree.stdout.bin",
      "sha256": "df28241e7e4e12a3b07f4f02f7d475477652fc754dde45f88a867991833aa6a5",
      "size": 1444,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/logs/final-governance.tool-output.txt",
      "sha256": "f129299ea7ecd05fdf10febe71b39a58bd0c2fb64f8a0e7389d098d31183c4e1",
      "size": 1441,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source/preservation-after-a3-fail.json",
      "sha256": "556800da46b6158105220a0a530ce45c034ec96c5fa2d2571508a7fda7724729",
      "size": 1396,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md",
      "sha256": "804f850e385260b831f1e27ccc6ae45a7382a5857ed351b8cfee4462d2a93f1e",
      "size": 2055,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/manifest.json",
      "sha256": "e99ce6f5df04d29f3c05ddc8087a1e18745821e79d5007ac9fc9ccbec3cd6a83",
      "size": 1343,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/README.md",
      "sha256": "78ff95ca590c429b434a9dd7380a978109a823ba73b6fa7f3ae3e5d3a73d8654",
      "size": 1664,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/baseline.json",
      "sha256": "54ddad42241d6f3ce8e3e2b23ce7ce03111c3dfd6217f33b32649baf456ff383",
      "size": 1347,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/result.json",
      "sha256": "290b1acc4f289db78da32e2e2098f7bc9befa4ae9472de67e676fd7c2868dff1",
      "size": 1386,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-attempts/01/stdout.txt",
      "sha256": "2ded7b03dd7fe11a0f93596e6680b1c2c5fa697bd7e770e09f2231999895b687",
      "size": 1419,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance-timeout120.json",
      "sha256": "5721844203860607f6a528207596fa08e8207a7e6e853f4c6ea15b4c35590fe7",
      "size": 1370,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.json",
      "sha256": "ff4b2b89d26cafc156cfc07ce572d5b61f6cbdb94a73c2324354d71fe6aca033",
      "size": 1348,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/governance.stdout.txt",
      "sha256": "6dafeea4b66738d70125e75f6badcdab1b761c6ac274fee12cf60680e3f173c2",
      "size": 1395,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/manifest.json",
      "sha256": "23c2f6716d5f33613af4883db62834b733e90079de8d5df6bed479f4ebf2a4b4",
      "size": 1345,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/01.json",
      "sha256": "eaec6a2e52bcf0789e126e2a4453b90621db1c7a5fa9da0db2e4fd3e7c2b97fd",
      "size": 1357,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/02.json",
      "sha256": "d5cab5bb76ac16cb6d4d8644ccca5c85dceba38d1adaa975024dd877bfcb8ce5",
      "size": 1357,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-attempts/03.json",
      "sha256": "2fd54e680d5536c266e0e9ab5a2458395ccbaf5bf16fd45ef9c171158dc27be5",
      "size": 1357,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-initial-fail.json",
      "sha256": "dd2f6e1abc5274ce1d559b715cbd29493a7676423e3ff4653b296e3e9f637eb6",
      "size": 1359,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/qa-results.json",
      "sha256": "bb7144c227665be5284f294b17390ffecd7aa3b2370605900f826af5e627e281",
      "size": 1349,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/verification-summary.json",
      "sha256": "9670cc61bcfb5df791d5d1cb03529fb8f6cb14665008456508f8874a700b04a9",
      "size": 1368,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/README.md",
      "sha256": "e578fa74cd2157a6f749bed02272799dfce634846a09f9fdb136e51b1791c3d1",
      "size": 1658,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/baseline.json",
      "sha256": "6a59ebc74b27cb30b5da203231d74cd969c8a02fcd529268175840a2100f0f2a",
      "size": 1341,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final-exit.json",
      "sha256": "7c0e88c6a96a5f0438fffdfa6e867caf72ed343eb8c20c4b326aecd61c85c6a5",
      "size": 1363,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/governance-final.json",
      "sha256": "0d838ee60fc812ea83c455276c051ee58e63f83a67c5ba223a44dfae41e99497",
      "size": 1356,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.initial.json",
      "sha256": "6abc09ad8b948aa318644cc27d0f8168c96e6f241671557d0e9e977e6b42c02a",
      "size": 1343,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-AMENDMENT-20261105/qa.json",
      "sha256": "30eb5328fc00db1ed4c5c511ff9202a9b1f35daa8d82ec1853b7062fb749c738",
      "size": 1327,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/README.md",
      "sha256": "bb76f88bf6558d2110480a02ba3bd2f0a29b792260644f6202f7310b90c38d49",
      "size": 1660,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/baseline.json",
      "sha256": "38174d455b078ac8e1ee97e1aaa287a640bae82e4fa4c60eae6d0cf5360142c4",
      "size": 1343,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/edits.json",
      "sha256": "d87fa367f1f39bc72c53688f5fcdc867c6e6bca6bd7326a6b1417b779d8fc7af",
      "size": 1336,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final-run.json",
      "sha256": "7d437382cff80fa30a168841f36d7e1ec0ff5a2d6d87628b8aebfc40b37597a0",
      "size": 1364,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-final.json",
      "sha256": "32e1c43d268b6770b4cb65502688ca4811a3834199bae896e96fc6d4e6340d2a",
      "size": 1358,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff-run.json",
      "sha256": "f3d5d923b309d999d090ac498db6285f0ca97c38138b92f9cdfaac90c7b5f00b",
      "size": 1368,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/governance-handoff.json",
      "sha256": "2e52d4d4133bd8210a370358d9d807ce47deb8b1f3c2a6cad50e58a6b72508fd",
      "size": 1362,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.final.json",
      "sha256": "6d6c12c66d213ddef15db0af6469e485792d412d22b4ffd00cc578d8cc057204",
      "size": 1342,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.preflight.json",
      "sha256": "03c6fafe079c134839e2ec963af6e69f2df8684f92f75907b1607de088d1cdc8",
      "size": 1349,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/qa.scope-fix.json",
      "sha256": "fc2d7003bda6c1210db3343645611d2a1ea95c527c730007da34b98dce051e49",
      "size": 1349,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/prepared/docs/verification-evidence/GOV-CE-001-WP-INTEGRATION-20261105/scenarios.json",
      "sha256": "2c7ab90afc52a5f82eeee4bcad6a67532f10586eb27ce483220a0e664bad36b0",
      "size": 1344,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/provenance.json",
      "sha256": "abf77423fcc7d3f1507205c55837982eab1591fb14f5bb9946cb11ab4345e8b6",
      "size": 83940,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/r5-binding-recovery-01/R5-consumer-map.json",
      "sha256": "bbfdcdfd66d576a10c8f59320812d917ee25566589958dc54d38b072f604523a",
      "size": 1648246,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/r5-support/independent-review-source.txt.gz",
      "sha256": "da0b9aa2d75c6ebca3cc921291c24f2e524d0a1e1c4e68a866f840f9b0a970a3",
      "size": 7082,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/r5-support/representations.json",
      "sha256": "9928aa5cb222aaa77503e008103c70d799e396699cb030e44ff14eee599a52db",
      "size": 11827,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-01.tar.gz",
      "sha256": "e6d398485c7466480328b4c95cbfc038fd7ac3de593b194a8835e2e7ba22d1de",
      "size": 282687,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-02.tar.gz",
      "sha256": "70ae07317d9d370636b4bf09d28188fcda800caad8a517d71d0e925997f0f2f3",
      "size": 13957,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-03.tar.gz",
      "sha256": "b87c1bb19d47a7effc7bec879ff1c9a67dd257a7811867a48e99d574170d1761",
      "size": 191159,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-04.tar.gz",
      "sha256": "b3d8ef89ff70b8dc7c490bb86499c57d71fc3b0dacba2cf401ced68121dae5f2",
      "size": 176477,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/git-recording-retention/m2-supplement/retained/bundle-05.tar.gz",
      "sha256": "2f9f1704303ce6905c539f42ae4725e4b5b8d3db6dbe8b10b22eee61093cf762",
      "size": 273965,
      "state": "untracked"
    },
    {
      "path": "scripts/check_git_recording_retention.py",
      "sha256": "33404bdfae3a367e43c82330a3536be6d6b168134518abd4687e339db7a6f852",
      "size": 40201,
      "state": "untracked"
    },
    {
      "path": "scripts/run_m2_supplement.py",
      "sha256": "63da651d8cdd0ac98d152f245bc78f4410dbfefba4cf814de5c63e10e8d75ccb",
      "size": 31755,
      "state": "untracked"
    },
    {
      "path": "tests/unit/test_git_recording_retention.py",
      "sha256": "8cf683af4b10b45529788dca5341f86b2281ef3f771ce47d4cdf04546d2c761a",
      "size": 23154,
      "state": "untracked"
    }
  ],
  "task": "M2-SUPPLEMENT attempt-01 at CP-M: independent review of S1?S3, CP-T, E1?E7, retention integrity and 41 replacements",
  "verdict": "PASS WITH NON-BLOCKING NOTES"
}
-->
