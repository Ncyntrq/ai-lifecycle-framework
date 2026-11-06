# COMMIT-A execution attempt — 2026-10-26

**BLOCKED at A3; no local commit. SECURITY HOLD ACTIVE.**

The human authorized WP-GOV-01 / COMMIT-A execution and the exact 65-file local
commit, then separately authorized this new external envelope, existing runtime,
fresh mypy/full runner and guarded localhost:55432/ai_lifecycle_m2_test fixtures.
No publication, provisioning, migration, reset or stamp is authorized.

A1 PASS: frozen source HEAD, 65 manifest rows, 194 index entries, raw/logical
index and transport pins match. [Baseline](baseline.json) inventories 1677
canonical files; aggregate 8282b7c5d3e44fbcab8b466f6dbdcc5ed8697480a9e7f4373f7caca57a365e60.

A2 PASS: [materializer result](exact-candidate/preparation.json),
[complete manifest](exact-candidate/manifest.json), SHA-256
cba2d3b4b26cefb5f93634e61e29d6e05ccac7130124f62805b17ba7c3f257a0.
Selected tree 174191f1021616395c3ae12b545c8c4c870d39d1; 194 files.
The trusted existing .venv was copied without install/sync or source changes.
Python writes were disabled with an empty external bytecode prefix.

A3: [external preflight](preflight.json) PASS / 0; candidate governance PASS / 0
with five existing compatibility warnings. Frozen worktree whitespace gate
FAIL / 2, raw Git PASS / 0, zero findings, error:
`concurrent HEAD/index/path inventory drift`.
[Raw JSON output](logs/02-whitespace-worktree.stdout.bin) and
[command/exit](logs/02-whitespace-worktree.command.json) remain unchanged.

The candidate raw index changed from
8faa89ec2e64a4d020139aefa03912682dc14d03b652ee2875bacf0af2bae02d to
b049989e5d245a09a77427b5e4e8f69fa6821202c77893ed3ffb951887bea94c.
Logical index remains eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0.
The frozen gate invokes raw working-tree git diff directly; it populated
mtime/stat fields for all 194 freshly materialized index entries. The later
excluded GOV-ISO gate instead isolates object-to-object comparisons. That newer
gate was inspected as diagnosis only and was not substituted into verification.
[Stat diagnosis](candidate-index-stat-diagnosis.json).

[Postfailure preflight](postfailure-preflight.json) FAIL / 2:
`candidate HEAD/index/objects/environment changed`. It is preservation evidence,
not a retry of the failed gate. Source-file bytes remain equal to the selected
manifest; the raw index change alone prevents exact admission.

Cached whitespace, Ruff, affected pytest, fresh mypy, full runner, DB checks and
A5-A7 were NOT RUN after A3 failure. Docker identity inspection only confirmed
the existing service healthy at 172.19.0.2; no database connection or fixture write
was attempted. The sandbox denied the first Docker read; a separately escalated
read succeeded. No service state or security policy was changed.

[Canonical preservation](preservation-after-a3-fail.json) PASS before additive
handoff: all 1677 canonical file bytes/inventory, HEAD, raw/logical index and
staged patch unchanged. Only the active plan and docs/current.md receive additive
execution handoffs, with exact original bytes retained in preserved/ and verified
by removing the additions. No stage/unstage/reset/stash, commit, remote or push.

Next: explicit bounded amendment/acceptance of a verification route compatible
with this frozen candidate, followed by separately authorized fresh preparation
and verification. Retain this failed envelope. Do not refresh frozen source pins,
normalize evidence, change selected blobs, reuse/reset the failed candidate,
substitute a newer gate, or retry automatically.

Final handoff QA: canonical governance PASS / 0 with the same five warnings;
[tool output](logs/final-governance.tool-output.txt). [Final preservation](final-preservation.json)
PASS: original 1677-file inventory retained, all original bytes recovered after
removing only the additive handoffs; canonical HEAD/raw index/logical entries/
staged patch unchanged; all 194 candidate source-file bytes unchanged, no extra
source files, bytecode namespace empty. Scoped handoff whitespace PASS / 0.
