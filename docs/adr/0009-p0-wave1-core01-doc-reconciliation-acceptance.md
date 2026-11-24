# ADR 0009 — P0 Wave 1 (`W1-A` `CORE-01` + `W1-C` Doc Reconciliation) Human Acceptance

## Maintainer decision

On 2026-11-24 (Asia/Bangkok), the Maintainer issued Human Acceptance for Wave 1 (`W1-A` `CORE-01` + `W1-C` demo/testing documentation reconciliation) under [Independent Re-Review Recovery Transcription 2026-11-24-r02](../reviews/p0-wave1-core01-doc-reconciliation/2026-11-24-r02.md) (`9,661` bytes, SHA-256 `c230746d03b0bcb42fa3f4520cd8552c91080b6c28afe20319bb0fb62504b01b`) and accepted **PASS WITH NON-BLOCKING NOTES**. That record faithfully transcribes the completed external independent OpenAI Codex re-review (session `01a20858-6206-7cf1-9ab8-fe3bb92e6cf8`, turn `01a20968-f241-74e0-8709-574e6b4a3934`). The [v2 binding and durable snapshot](../review-snapshots/p0-wave1-core01-doc-reconciliation/2026-11-24-r02.json) (`252,779` bytes, SHA-256 `7877ae2f15398dc02ed15bff4fc37fbbf97a0d5c3b1402728f7beea97e87986b`) pin the exact six reviewed subjects against baseline `ed88a2249cfcbe486bb068441f64052263a6949d`.

| Reviewed subject | Bytes | SHA-256 |
| --- | ---: | --- |
| [README.md](../../README.md) | 29,911 | `511aae81e2f6234f34b5eeefb51f545b3bf53a08f442c753778f7ebca9fc732f` |
| [docs/demo-guide.md](../demo-guide.md) | 39,214 | `7ae870ea916869a6c478869a8878185b5eebeab2945b614c0fb7e18a507fd394` |
| [docs/plans/checkpoint-p0-wave1-core01-doc-reconciliation.md](../plans/checkpoint-p0-wave1-core01-doc-reconciliation.md) | 50,425 | `50e8f69490993dd84a730b0a0bdc36c1f60c70f5ef118cc57cafe69d80cd1d30` |
| [docs/testing.md](../testing.md) | 24,338 | `e69876004fddcc148aa1ad883d142b31799bd6616828bc7145be86f4102e8df9` |
| [src/ai_lifecycle/workflow/review.py](../../src/ai_lifecycle/workflow/review.py) | 14,430 | `34f06ed3163713c0bdf3973f276a24d58654da7c015ef699443e797ef1c143e8` |
| [tests/unit/test_human_review_coordinator.py](../../tests/unit/test_human_review_coordinator.py) | 29,851 | `95446e840ebf5bae496cd28d3a55cf0e7b0066c02bfcd12e9d37abe641d61f76` |

## Preserved predecessors and accepted offline limits

- Both predecessor review records and their durable v2 snapshots remain preserved byte-for-byte:
  - [2026-11-23-r01](../reviews/p0-wave1-core01-doc-reconciliation/2026-11-23-r01.md) (`FAIL`; findings `W1-IR-01` and `W1-IR-02` subsequently remediated and verified `CLOSED`).
  - [2026-11-24-r01](../reviews/p0-wave1-core01-doc-reconciliation/2026-11-24-r01.md) (`PASS WITH NON-BLOCKING NOTES`; workspace Draft QA hit the pre-existing >256 MiB workspace `MAX_CANDIDATE_BYTES` budget, superseded procedurally by `2026-11-24-r02`).
- The Maintainer explicitly accepts the four non-blocking notes (`NOTE-01` through `NOTE-04`) and offline verification limits recorded in `2026-11-24-r02`:
  - `NOTE-01`: Live PostgreSQL checks (`tests/integration`, `tests/e2e`, `alembic current`/`check`) remain `SKIPPED` per authorized offline scope.
  - `NOTE-02`: Host PowerShell execution policy continues to block `scripts/verify.ps1` at launch.
  - `NOTE-03`: Isolated Draft QA (`scripts/check_git_whitespace.py --worktree --draft-record`) on `2026-11-24-r02.md` returned `PASS` (exit `0`) in an isolated minimal repository copy prior to durable snapshot capture, resolving the pre-existing >256 MiB workspace `MAX_CANDIDATE_BYTES` budget block on `2026-11-24-r01`.
  - `NOTE-04`: Independent review `PASS` remained evidence only until this separate Human Acceptance decision, and local Git recording remains a separate gate.

## Exclusions and Git recording boundary

- **Explicit exclusions:** `W1-B` (`PLG-01` `1.0.1`), `CORE-02`, and `PLG-02` are excluded from this acceptance. Earlier acceptances under [ADR 0007](0007-p0-code-freeze-exception-acceptance.md) and [ADR 0008](0008-p0-documentation-freeze-exception-acceptance.md) remain intact.
- **Stopped before Git recording:** This ADR records Human Acceptance only. No Git staging, commit, branch mutation, or push is authorized by this decision; any local Git recording requires a separate explicit Maintainer grant.
- **Governance status:**
  - **P0 WAVE 1 (`W1-A` `CORE-01` + `W1-C` DOC RECONCILIATION) = HUMAN ACCEPTED (STOPPED BEFORE GIT RECORDING)**
  - **CODE FREEZE = ACTIVE**
  - **SECURITY HOLD ACTIVE; no publication authorized.**
