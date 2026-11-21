# ADR 0008 — P0 Documentation Freeze Exception Human Acceptance

## Maintainer decision

On 2026-11-21 (Asia/Bangkok), the Maintainer issued Human Acceptance for
[Independent Review 2026-11-21-r02](../reviews/p0-code-freeze-exception/2026-11-21-r02.md)
and accepted **PASS WITH NON-BLOCKING NOTES**. The
[v2 binding and durable snapshot](../review-snapshots/p0-code-freeze-exception/2026-11-21-r02.json)
pin the two documentation subjects against baseline
5957d64874ec7d282bdba206157f536dd6972199. The snapshot SHA-256 is
4cc5954dc2381f0dbe90179199d29817ea97974ccad6e87eb2119676bab00bc8.

| Reviewed subject | Bytes | SHA-256 |
| --- | ---: | --- |
| [README.md](../../README.md) | 29,518 | fda5c69c0d2c2b600f3fdcf69098c9dfa0f553356315caac3df60c7e932044e3 |
| [docs/demo-guide.md](../demo-guide.md) | 39,722 | 9e67eb16f29fc2ff8b5d66eac241bfc6a930d98cae81a73d120bf43b50dac2c0 |

The accepted correction covers setup readiness, the separate Detection review
attempt, strict gate and retry behavior, and REST DatasetVersion readiness.
The earlier code-freeze exception retains its acceptance under
[ADR 0007](0007-p0-code-freeze-exception-acceptance.md).

## Local Git Recording

The Maintainer authorized one documentation-only corrective commit with the
two exact reviewed subjects, the r02 review record and snapshot, this
acceptance record, and the current handoff and stage pointer. Before recording,
admission requires the exact r02 bytes, Git whitespace and governance PASS.
The recording closes when postflight verifies the new HEAD and its sole parent,
the selected paths and bytes, a clean index, preservation of unrelated
worktree bytes, and governance PASS. The commit containing this decision is
the resulting freeze baseline after that postflight.

- **P0 MVP = DONE**
- **SUBMISSION/DEFENSE HARDENING = ACCEPTED**
- **CODE-FREEZE EXCEPTION = ACCEPTED**
- **DOCUMENTATION FREEZE EXCEPTION = ACCEPTED**
- **CODE FREEZE = ACTIVE**
- **SECURITY HOLD ACTIVE.**
