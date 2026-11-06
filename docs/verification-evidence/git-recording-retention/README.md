# Git Recording Evidence Retention — M1 preparation

M1 implementation and external rehearsal are authorized under the accepted
[PLAN](../../plans/git-recording-evidence-retention.md). No canonical promotion,
M2, M3, Gate 5, DB, canonical S1 or publication is authorized. SECURITY HOLD ACTIVE.

Three deterministic packages retain 598 original artifacts, including empty,
failed and interrupted outputs. `provenance.json` maps every original and all
564 checksum relationships; original claims and hashes refer to extracted bytes.
`prepared/` contains nine explicitly labeled reference entry points for review.
All nine canonical entry points and other original evidence remain unchanged.
`prepare-intent.json` / `prepare-done.json` identify the create-only preparation;
an incomplete or repeated preparation fails closed and is preserved for inspection.

Use the existing trusted Python runtime, with no installation or dependency sync:

```powershell
python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --retention-only
python -B scripts/check_git_recording_retention.py --manifest docs/verification-evidence/git-recording-retention/provenance.json --retention-only --extract E:\grr01-20261105\new-restore-root
```

The extraction root must be absent, ordinary, outside protected targets and within
the operator's actual grant. Every package/member is validated before extraction;
the helper never executes payloads, applies the retained patch or promotes notices.
For a partial exact selected subject, additionally supply its exact manifest and
independently retained SHA-256 using `--exact-manifest` and
`--exact-manifest-sha256`. Every retained member is still validated/extracted;
only live entry-point comparison is bounded to that explicit source selection.
Ordinary canonical validation checks the complete 598-member live inventory.

`m1/` contains startup/protected-state evidence, scoped typing configuration and
native check receipts (losslessly compressed streams). The external rehearsal
root is `E:\grr01-20261105`. Its new exact manifest/inclusion map identifies a
rehearsal subject, not an accepted commit allowlist or a new Git recording grant.
The source index, original reviews/archives and previous external candidates are
preserved. Final admission outputs live outside the frozen source selection.

This README is frozen before final rehearsal admission and does not predeclare
those results. Later handoff and result receipts identify the exact checked subject.
