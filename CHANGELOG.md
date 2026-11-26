# Changelog

## Unreleased

Private development snapshot; no public release is declared. The package's
internal version is not evidence of a published or production-ready release.

### Recorded development history

- `3491f68807f45c390ee74567aca0ae44f0815304`: preserve safe Workflow
  PRE_EXECUTION diagnostics (WP-PUB-01).
- `e987e6b810e187f143912cd80562c349635c4501`: record accepted GOV-EP-004 /
  WP-PUB-01 documentation closure.
- `eb89eecbe0f2f59c286a6e80cf08f5b90be5ac4a`: record accepted WP-PUB-04
  plan and PUB-003 current-summary reconciliation.

### P0 MVP Completion & Post-Freeze Remediation History

- `ebb1465` ([ADR 0005](docs/adr/0005-hd03-p0-mvp-human-acceptance.md)): P0 MVP
  (`WP-01`–`WP-05`) local `LocalArtifactStore` rebaseline ([ADR 0003](docs/adr/0003-p0-local-artifactstore-rebaseline.md)),
  full 16-table PostgreSQL lifecycle (`base -> d83e5a17c402`), stdlib
  `primary_cv` and `secondary_detection` plugins, FastAPI REST API, CLI, and
  5-layer verification suite.
- `078e379` ([ADR 0006](docs/adr/0006-p0-submission-defense-hardening-acceptance.md)):
  P0 submission/defense hardening and Code Freeze activation.
- `5957d64` ([ADR 0007](docs/adr/0007-p0-code-freeze-exception-acceptance.md)):
  bounded Code-Freeze exception isolating deferred Windows GCS qualification
  under `qualification/deferred/windows_gcs/`.
- `ed88a22` ([ADR 0008](docs/adr/0008-p0-documentation-freeze-exception-acceptance.md)):
  bounded Documentation-Freeze exception hardening `README.md` and
  `docs/demo-guide.md` rehearsal flows.
- `35292cf` ([ADR 0009](docs/adr/0009-p0-wave1-core01-doc-reconciliation-acceptance.md)):
  Wave 1 `CORE-01` `HumanReviewCoordinator` prerequisite/recovery hardening and
  demo/testing documentation reconciliation.
- `2e17b02` ([ADR 0010](docs/adr/0010-p0-w1b-plg01-detection-101-acceptance.md)):
  `W1-B` / `PLG-01` immutable `secondary-bbox-detector` `v1.0.1`
  (`secondary_detection_v1_0_1`) active default preserving `v1.0.0` byte-for-byte.
- `8bc5c2c` ([ADR 0011](docs/adr/0011-p0-w2a-core02-evaluation-artifact-sealing-acceptance.md)):
  `W2-A` / `CORE-02` confined evaluation staging and three-phase single-pass
  evaluation artifact sealing (`W2A-D5` accepted with P0 in-process plugin caveat).

### Historical working-tree documentation note -- 2026-10-29 (Asia/Bangkok)

PUB-004 adds development onboarding, contribution guidance and the explicit
absence of a supported security reporting channel, following the recorded
[PUB-D01 decision](docs/plans/publication-remediation-tasks.md#pub-d01-human-decision--2026-10-29).
These historical 2026-10-29 working-tree entries are preserved for traceability.

P0 local lifecycle work is recorded locally while cloud/GCS Gates B/C remain
formally deferred under [ADR 0003](docs/adr/0003-p0-local-artifactstore-rebaseline.md);
see [current handoff](docs/current.md). **SECURITY HOLD ACTIVE; no publication authorized.**
