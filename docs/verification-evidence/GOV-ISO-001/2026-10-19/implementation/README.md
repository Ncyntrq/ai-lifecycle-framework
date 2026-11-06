# GOV-ISO-001 implementation verification — 2026-10-19 (Asia/Bangkok)

This is implementation/verification evidence, not an independent review or human
acceptance. Authority is the direct instruction “Làm GOV-ISO-001.” and subsequent
continuation of interrupted work. The [canonical ExecPlan](../../../../plans/exact-candidate-isolation.md)
owns the scope and remaining gates. The [original FAIL diagnosis](../README.md)
and all original artifacts remain unchanged. SECURITY HOLD ACTIVE.

## Executed scope and results

The [command index](checks.json) retains each command, native exit, raw-log hash
and manifest reference. Compressed logs/manifests decompress to their original
bytes; [SHA256SUMS.txt](SHA256SUMS.txt) binds the stored files. Input manifests bind
scripts, unit-test sources, pyproject and lockfile before/after each check. The
CRLF run separately binds the original and deliberately converted disposable
helper/test source. No immutable fixture record or subject payload is normalized.

| Run | Actual result and interpretation |
| --- | --- |
| Initial smoke/matrix runs | Retained diagnostic failures and fixes, including valid review-ID fixture setup and PowerShell harness isolation. These early logs have limited execution manifests and are not final PASS evidence. |
| `targeted` | FAIL/1: 271 passed, 2 failed, 5 skipped. Failures: permitted runtime cache growth rejected by preflight; unsafe-path fixture rejected by Windows Git before reaching the helper. |
| `crlf-suite` | PASS/0: all whitespace tests from actual CRLF helper/test source, 141 passed / 2 skipped. Includes the 17 original failures. |
| `final-targeted` | PASS/0: 32 passed / 135 deselected, all 24 helper cases plus 8 affected whitespace regressions. Closes both broad-run failures; also exercises literal UTF-8 alternate-object paths from a Vietnamese repository location. |
| `final-ruff-check`, `final-ruff-format` | PASS/0: scoped lint/format, 22 files formatted. |
| Governance and real gates | Per-run results are recorded in `checks.json`. Cached raw exit 2 / 58 eligible findings is preserved separately from policy exit 0; worktree raw/policy exits are 0/0. |
| Standard runner / canonical mypy / DB / Alembic | BLOCKED / NOT RUN: separate exact-candidate/full-run, renewed typing and exact dedicated DB grants are absent. Runner unit tests intercept native checks and never perform these operations. |

The broad and CRLF runs precede the final narrow runtime/Unicode-root repair.
Their manifests identify that revision; the final affected rerun covers those
changes on final bytes. They are not relabeled as a full-suite run of the final
candidate. Ordinary working-tree checks use the current mixed tree; no canonical
staging or preparation of a final publication candidate occurred.

## Coverage and limitations

- Exact binary transport covers autocrlf true/false/input, LF/CRLF/mixed EOL,
  binary and EOF payloads, executable index modes, archive binding preservation,
  source/index preservation, existing-destination refusal and concurrent drift.
- Preflight rejects conversion, missing/extra/ignored source, injected pytest
  configuration, corrupted evidence/index/manifest, unsupported modes/paths and
  attributes/filters. Trusted runtime growth remains allowed; actual runtime
  attributes remain rejected. Source byte checks bracket binding validation.
- The stat-match fixture reproduces cached Git emitting CRLF from an LF index
  and an ordinary worktree diff missing that divergence. Only the disposable
  fixture's mtime is primed before staging. The gate leaves source timestamps and
  the real index untouched; cached output uses objects, worktree output uses raw
  tracked snapshots. Parser/content mismatch still fails closed.
- Text/JSON subprocess tests cover cp1252, ASCII and UTF-8 with exits 0/1/2 and
  non-ASCII paths/content; JSON retains exact raw bytes as base64. PowerShell 5.1
  redirected JSON preserves the computed exits. Preflight failure suppresses
  native checks, postflight failure changes overall exit, and native log hashing
  runs in the disposable runner harness.
- Five broad-run skips reflect unavailable native link creation: whitespace
  symlink/junction, agent-state symlink, snapshot junction/archive symlink. The
  CRLF run has the same two whitespace skips. Synthetic unsupported-mode/path
  negatives execute; actual native link coverage is still a disclosed limitation.
- The manifest certifies repository source, not interpreter/installed-package
  provenance. `.venv` and documented caches are separately trusted non-source
  inputs. Windows checks executable modes in the index; POSIX filesystem mode
  behavior was not executed on this Windows host.

## Preservation and provenance

[Preservation results](preservation.json) compare every original non-ignored file
to the startup baseline and verify HEAD, raw index, logical index and staged patch.
Only task-owned tooling/tests and authorized handoff/usage documents change.
Product code, existing untracked diagnostics, review records, archives, recovery
copies and original verification evidence remain byte-identical. No stage, commit,
branch/worktree switch, reset, database action, remote operation or push occurred.

The initial Temp baseline write was denied. The baseline therefore reconstructs
the first two edited files (`check_git_whitespace.py` and its unit test) from the
unchanged index; startup status proved neither had unstaged changes. All other
original paths were captured before their edits. This limitation is explicit in
the retained baseline; it is not represented as an uninterrupted initial capture.
Task-owned ignored workspace directories hold disposable fixtures and runtime
logs. Only new helper destinations are created; the historical failed candidate
and its pytest directories are never used as mutable fixtures.

Independent review, required full verification, human acceptance and authorized
completion remain pending. GOV-ISO-001 is IMPLEMENTED, not VERIFIED/DONE, and
PUB-V01 remains BLOCKED.
