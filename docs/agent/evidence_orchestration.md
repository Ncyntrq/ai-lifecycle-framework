# Local evidence orchestration

`python -B scripts/orchestrate_evidence.py --help` lists the entrypoints.
Each operation needs its own existing authority under the
[operational review loop](review_loop.md) and [task contract](task_execution_contract.md).
The tool coordinates local evidence. Human acceptance and Git recording are
separate operations.

| Operation | Inputs and effects |
| --- | --- |
| `inspect` | Pass `--root` and the fixed query `head` or `index`. The JSON output identifies the protected Git state and hashes the query output. |
| `record` | Pass `--root`, `--record` with a new untracked v2 draft path, and `--receipts` with a fresh directory outside the repository. The standard capture CLI publishes the archive. |
| `identity` | Pass `--root`, `--manifest`, its externally pinned `--manifest-sha256`, a unique `--run-id`, and a new external `--receipt` file. The exact candidate preflight retains its existing manifest and [isolated Python namespace requirements](../../.agent/PLANS.md#byte-exact-selected-candidate-gov-iso-001). |
| `postflight` | Pass `--root`, the full `--target` commit ID, every `--deliverable` path once, the `--identity` receipt and `--identity-sha256`, the `--recording` completed receipt and `--recording-sha256`, and a new external `--receipt` destination. Declare these inputs in the authorized disposition before effects. |

The protected entrypoint requires Windows share-read access to the actual index.
It disables optional Git locks and checks raw index and config before and after
each operation. Unsupported operating systems, missing leases, and redirected
or shared Git metadata block the operation. Any separately authorized operation
that can write Git metadata belongs in a standalone copy with private metadata.

For a new recording, Draft QA must pass on the pinned draft before the standard
Capture CLI is invoked. Governance then validates the same pair. The receipt
directory retains admission, command, exit and output-hash evidence. Keep the
directory and any created archive on failure. When `captured.json` exists and a
continuation is separately authorized, supply its pinned SHA-256 through
`--resume-captured-sha256` with the same root, draft and receipt directory. The
tool verifies the original prerequisite receipts and existing pair before
dispatching Governance alone. An uncertain Capture without a valid captured
receipt requires explicit evidence recovery. A completed receipt ends that run.

Payload identity covers the parent commit/tree, selected tree, delta and selected
path/mode/blob/raw-byte identities. It can demonstrate comparability of unchanged
payloads across runs. Envelope identity covers the root, index/config,
manifest, preflight and run ID. Those claims apply to that invocation. An
equivalent payload can support reuse of review coverage only through a
[separate independently checked mapping](continuous_execution.md#p3--consolidated-review-checkpoints)
of unchanged bytes and affected envelope claims.

Postflight requires one exact parent, the expected tree and declared delta, and
the complete reviewed subject at the nominated commit. The record's v2 base
must match that parent. The tool separately verifies the archive and checks
record or archive bytes at the target if they are deliverables. It derives the
historical resolution from those checks. The output receipt is external and
records its disposition. Producing it creates no follow-on review or recording
obligation for the closed Git scope.
