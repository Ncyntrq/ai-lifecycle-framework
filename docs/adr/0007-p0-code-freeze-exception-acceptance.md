# ADR 0007 — P0 Code-Freeze Exception Human Acceptance

## Maintainer decision

On 2026-11-21 (Asia/Bangkok), the Maintainer issued Human Acceptance for
[Independent Review 2026-11-21-r01](../reviews/p0-code-freeze-exception/2026-11-21-r01.md)
of the P0 code-freeze exception and accepted its **PASS WITH NON-BLOCKING NOTES**
verdict. The [v2 snapshot](../review-snapshots/p0-code-freeze-exception/2026-11-21-r01.json) and
[qualification receipt](../verification-evidence/P0-CODE-FREEZE-EXCEPTION/2026-11-21/qualification.json) bind the exception to
freeze baseline 078e37925965637febb64ae86214e6a2811dff26 and these six reviewed paths:

- docs/testing.md
- pyproject.toml
- qualification/deferred/windows_gcs/test_artifact_store_gcs_windows.py
- tests/unit/test_artifact_store_gcs_windows.py (deletion)
- tests/unit/test_commit_a_admission.py
- tests/unit/test_git_recording_retention.py

The accepted change keeps the Windows GCS qualification test in the deferred
lane with identical contents and makes the two historical verification
fixtures self-contained using retained verifier bytes. Production code,
migrations, pins, checkers, and feature scope are unchanged by this exception.

## Local Git Recording and closure

The Maintainer authorized one local corrective commit for the exact subjects,
the r01 record, the v2 snapshot, the linked qualification receipt, this
decision, and the current handoff and stage pointer. Admission compares each
subject to the accepted snapshot. The final postflight checks the commit's
single parent, exact path and blob set, index, and preservation of unrelated
worktree bytes.

This decision takes effect as the new code-freeze baseline when its local
corrective commit and final postflight succeed. P0 MVP = DONE under
[HD-03](0005-hd03-p0-mvp-human-acceptance.md) and SUBMISSION/DEFENSE HARDENING =
ACCEPTED under [ADR 0006](0006-p0-submission-defense-hardening-acceptance.md).
On closure, **CODE-FREEZE EXCEPTION = ACCEPTED** and **CODE FREEZE = ACTIVE**.
**SECURITY HOLD ACTIVE.**
