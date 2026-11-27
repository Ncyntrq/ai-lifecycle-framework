# ADR 0016 — Offline Human Acceptance of P0 W2-C Refresh Defense Documentation

## Maintainer decision

On 2026-11-27 (Asia/Bangkok), the Maintainer accepted the **W2-C Refresh** defense and repository documentation reconciliation reviewed in independent re-review `r02` and authorized recording the review, capturing the durable v2 snapshot, authoring this ADR, and creating one local commit on `main`.

> Tôi chấp thuận nghiệm thu W2-C Refresh theo r02 và cho phép ghi nhận review, tạo snapshot v2, lập ADR 0016, rồi commit local trên main.

The decision applies to the `5` reviewed repository documentation subjects bound against committed baseline `ce45db71cd0e46e8d51bbef8f55cc32830de7305` (`ce45db7`, the local recording of `W2-E1` and `W2-E2` under [ADR 0015](0015-p0-w2e-api-cli-qa-tooling-acceptance.md)), together with `3` governance artifacts (`8` authorized commit paths total):

| Authorized commit path (`8` files total) | Role | Bytes | SHA-256 / Reference |
| :--- | :--- | ---: | :--- |
| [CHANGELOG.md](../../CHANGELOG.md) | Reviewed subject | 4,627 | `22285281f27017d5e9c497c4be23fba382cd3b2055de1f89fe428332da6b7d4b` |
| [README.md](../../README.md) | Reviewed subject | 38,452 | `2fe63d779027801f10bcd960906439df288fe85ecfffcc198677d496e997f5cc` |
| [docs/demo-guide.md](../demo-guide.md) | Reviewed subject | 45,513 | `9b77d35c17a68cd7a1d87a8321313e1ae265fb99f64d83ed5566f59e98d29b7f` |
| [docs/technical-report.md](../technical-report.md) | Reviewed subject | 72,727 | `e9a1aa7ed449d6e4555b343a6943a693da5d31ea245502d501c696fee29083b5` |
| [docs/testing.md](../testing.md) | Reviewed subject | 31,687 | `fca9561e08f13459e5d3548fe245e8bf105aef3d8549b8421360cf1353e19d07` |
| [2026-11-27-r01.md](../reviews/p0-w2c-technical-report-reconciliation/2026-11-27-r01.md) | Review transcription | — | Transcribes `r02` `PASS` |
| [2026-11-27-r01.json](../review-snapshots/p0-w2c-technical-report-reconciliation/2026-11-27-r01.json) | Durable v2 snapshot | — | Archives `5` reviewed subjects |
| [0016-p0-w2c-refresh-documentation-acceptance.md](0016-p0-w2c-refresh-documentation-acceptance.md) | Acceptance ADR | — | This record |

## Accepted scope and evidence

Independent reviewer `@w2c-reviewer` returned **`PASS`** on documentation re-review `r02` (`0` blocking findings, `0` open non-blocking findings), recorded in [2026-11-27-r01.md](../reviews/p0-w2c-technical-report-reconciliation/2026-11-27-r01.md) and archived in [2026-11-27-r01.json](../review-snapshots/p0-w2c-technical-report-reconciliation/2026-11-27-r01.json):

- **Closed `r01` findings (`W2C-R01-01`..`W2C-R01-06`):** `docs/demo-guide.md` (`"stage_reached": "QUALITY_GATE"`), `docs/technical-report.md` (`r02 & ce45db7` recording header and `116` vs `117` snapshot distinction plus `W2-D1` `f717123` SQL attribution; greedy per-class NMS; `.models`/`.repository` vs `sqlalchemy` AST boundaries; `stage_projection.py:105-150`), `docs/testing.md` (`.models`/`.repository` vs `sqlalchemy` AST boundaries), and `README.md` (`WorkflowOrchestrator` and `6` coordinators) were verified against live `ce45db7` source and evidence.
- **Accepted historical entry (`W2C-R01-07`):** `CHANGELOG.md` remained untouched (`22285281f27017d5e9c497c4be23fba382cd3b2055de1f89fe428332da6b7d4b`), preserving the 2026-10-29 historical line 67 verbatim (`#pub-d01-human-decision--2026-10-29` resolves at [publication-remediation-tasks.md](../plans/publication-remediation-tasks.md#pub-d01-human-decision--2026-10-29)).
- **Link, hygiene, and out-of-repo boundary:** All `140/140` relative file links and `#anchor` targets across the `5` repository documentation subjects passed (`0` broken links, `0` broken anchors) with `GOV-WS-001` byte hygiene (`UTF-8` no BOM, LF-only, `0` trailing whitespace, single EOF LF, `0` host paths). Out-of-repo scratch sheet `defense_qa_evidence_sheet.md` was updated and verified during `r02` outside the repository and is excluded from repository Git recording.
- **Referenced `ce45db7` code verification evidence:** The refreshed documentation accurately preserves the `r02` offline code test evidence from `ce45db7` (`1,370 passed, 1 skipped, 956 deselected` under `-m product -W error`; [ADR 0015](0015-p0-w2e-api-cli-qa-tooling-acceptance.md)), while live PostgreSQL qualification (`PG-W2E`) awaits explicit database target authorization and `W2-D2` / `W2-E3` remain deferred.

## Exclusions and security boundary

- `docs/current.md` is updated separately post-commit outside the `8`-file commit boundary. Pre-existing unrelated dirty worktree files, source code, tests, migrations, plugins, and earlier acceptance records ([ADR 0012](0012-p0-w2c-technical-report-reconciliation-acceptance.md), [ADR 0014](0014-p0-w2d1-core-security-concurrency-audit-acceptance.md), [ADR 0015](0015-p0-w2e-api-cli-qa-tooling-acceptance.md)) remain untouched.
- **SECURITY HOLD ACTIVE:** No remote push or publication is authorized (`git remote -v` empty).
