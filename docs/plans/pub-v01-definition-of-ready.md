# PUB-V01 — Definition of Ready preparation

Prepared 2026-10-29 (Asia/Bangkok). **Preparation only; PUB-V01 remains BLOCKED
for execution. SECURITY HOLD ACTIVE.**

## Authority and objective

The human requested preparation of PUB-V01's Definition of Ready, delegated
candidate/manifest/test-condition discovery to repository governance, and
expressly withheld full-runner, mypy and DB execution without separate grants.
This permits this bounded planning artifact, additive handoffs, local inventory
and byte/hash capture. It supplies neither independent review nor acceptance.

The canonical [PUB-V01 task](publication-remediation-tasks.md#pub-v01--verify-a-stable-remediated-candidate),
[active ExecPlan](publication-remediation.md), [execution contract](../agent/task_execution_contract.md#definition-of-ready)
and [verification policy](../../.agent/PLANS.md#standard-verification-runner)
govern execution. PUB-001/002/003/004 and PUB-D01/D02 are DONE for their recorded
scopes; their historical evidence does not verify this candidate.

## Candidate decision and change boundary

Baseline is main at `245c9ed702f9680789c4d9d1a6e13c4a630080d7`, with an empty
staged delta. Preparation observed 1,805 tracked/nonignored untracked files,
nine modified tracked paths, four refs and 17 commits reachable through all refs.
HEAD alone omits accepted governance tooling and retained evidence; the historical
474-file WP-PUB-01 candidate also predates later fixes/decisions. Neither is selected
as the final verification subject.

Selected subject: current raw bytes of the tracked tree plus the explicitly
identified governance overlays and retained evidence, followed by this preparation
document and the three additive handoffs. The manifest assigns every selected
path a mode, raw size, SHA-256, Git blob identity and selection reason. Tracked
changes comprise PLANS, current_stage, current, publication plans, WP-PUB-01
provenance plan, whitespace helper/runner and its tests. Untracked groups are
COMMIT-A/A3, GOV-EP-001/002/003 and GOV-ISO-001 plans, review/snapshot/evidence
packages and their helper/test files. Their canonical acceptance entries were
inspected; including their current bytes is a selection decision, not a new
review or acceptance of their integration. Unexpected paths fail selection.

Exclude ignored secrets/environment files, virtual environments, caches, runtime
data, restricted legacy/H2 repositories and all new PUB-V01 output evidence from
its own subject. Preserve all existing files except additive edits to the active
ExecPlan, taskboard and current handoff. No code/test/tooling repair is authorized.

The new evidence directory is `docs/verification-evidence/PUB-V01/dor-20261029/`.
`candidate-manifest.json` is a **selection manifest**, not the GOV-ISO runner's
`ExactCandidateManifest` schema. It binds raw source bytes, baseline HEAD/index,
the tracked delta, all observed refs and reachable commit IDs. The matching
external `candidate.zip` freezes the selected bytes; its digest is in the receipt.
Evidence is outside the subject to avoid self-referential hashing. Changes after
the freeze require a successor manifest/candidate; never relabel historical runs.

History review scope is all four observed local refs and all 17 reachable commits,
including internal Codex refs for internal assurance only. The manifest records
their exact identities. **Delivery refs remain empty** under PUB-D02. This is not
authorization to publish history or transmit source to scanners.

## Eight-element readiness assessment

| Element | Resolution / gate |
| --- | --- |
| Objective | New candidate-bound verification evidence and explicit remaining assurance gaps; original audit retains FAIL. |
| Requirements | Canonical PUB-V01, PLANS, accepted remediation/review records, PUB-D01 private retention policy and PUB-D02 empty delivery scope. |
| Boundary | Frozen selected source/evidence above; read-only verification plus new results/handoffs; no fixes, installs, Git recording or external writes. |
| Invariants | Preserve historical evidence, exact bytes and index; no credential disclosure; no silent skip, retry, acceptance or hold release. |
| Preconditions | Remediation scope closures exist. Execution, renewed typing, exact DB/runtime and specialized-tool grants remain absent. Executable GOV-ISO materialization/admission remains pending. |
| Acceptance | Required checks have candidate-bound commands, native/policy exits, logs and PASS/FAIL/SKIPPED; required omissions block full PASS. |
| Verification | Staged route below, source/fixture inspection complete; resource identity must be freshly proved after permission. |
| Review/completion | New independent candidate readiness review, separate record authority where required, and human acceptance before canonical completion; Git recording separate. |

The specification is sufficient. The frozen selection is reviewable; it is not
yet a runnable exact-mode envelope or a VERIFIED publication candidate.

## Test conditions and execution sequence (not executed)

1. Recheck manifest hashes, HEAD/index/refs and selection preservation. Materialize
   through accepted GOV-ISO tooling using a new owned independent selection seed
   and final envelope; keep the canonical index untouched. A direct preparation
   from today's canonical index would select HEAD and omit required overlays.
   Record seed/selected tree, raw/logical indexes, object patch, conversion policy,
   per-file identities and preparation output. Do not use an ordinary checkout
   or archive hash as proof of GOV-ISO admission.
2. Establish a short external envelope and trusted existing Python 3.12/uv/.venv
   runtime without install/sync. The longest selected baseline relative path is
   190 characters; the current long visualization root cannot meet the historical
   240-character path budget. Preflight source, runtime and pytest temporary paths
   before materialization/testing. Pin runtime/tool identities; a source manifest
   does not certify installed dependencies. No runtime copy/use grant is inferred.
3. Use Windows PowerShell 5.1, its native module discovery, permitted process-only
   execution policy and writable owned TEMP/TMP. Preflight effective external
   JUnit path/quoting. Every native check requires a new empty external bytecode
   namespace and disabled bytecode writes per GOV-ISO; keep before/after reports.
4. Only after exact grants, run the candidate's `scripts/verify.ps1` with paired
   `-ExactCandidateManifest`/`-ExactCandidateManifestSha256` and
   `-DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'`.
   Required rows: exact pre/postflight, Ruff lint/format, canonical
   `uv run --no-sync mypy src migrations tests`, full pytest, Alembic heads/current
   agreement and metadata check, worktree/cached whitespace policy with raw exits.
   No standalone mypy retry is authorized now, including the exhausted S1 check.
5. Native link cases must actually execute: three actual-symlink cases in
   test_agent_state, test_git_whitespace and test_review_snapshot, plus junction
   coverage. An unsupported-platform skip is a coverage gap. A necessary host/admin
   context needs separate authority and actual Windows consent/token evidence;
   no ACL, Developer Mode or persistent security change is authorized.
6. Inspect and admit the exact DB before write-capable fixtures: APP_ENV=test,
   explicit DATABASE_URL kept in memory, AI_LIFECYCLE_TEST_DATABASE_TARGET exactly
   matching the target, and a freshly verified AI_LIFECYCLE_M2_SERVER_ADDRESS.
   Guard verifies current_database, server address/internal port 5432 and revision
   `b62f4e9a730c`. Loopback alone does not prove ownership or grant access.
7. Persistence effects are real writes: tests/integration/conftest.py rolls back
   its final session but does not undo prior commits. committed_case in
   test_workflow_service.py commits fixtures and deletes their Workflow, policy,
   plugin, dataset-version and dataset rows in a separate cleanup transaction.
   Preprocessing/concurrency tests also commit and delete scoped test records.
   Grant must cover inserts/updates/commits, concurrent reads and fixture cleanup,
   as well as read-only identity/revision/metadata checks. Preserve unrelated and
   historical records; stop on failed admission or new defects, without repairs.
8. Keep AI_LIFECYCLE_M2_MIGRATION_OPT_IN and disposable-creation proofs unset.
   test_preprocessing_migrations.py then skips its destructive roundtrip before
   fixture access. Report this explicit exclusion. If separately required, its
   ONLY target is localhost:55432/ai_lifecycle_m2_migration_test with new disposable
   ownership/creation/OID/container proofs and exact upgrade/downgrade scope;
   never run it on the persistence target. No provisioning/stamp/reset/migration
   grant is requested implicitly by the normal verification route.
9. Retain exact command/log/hash and preservation evidence, then independent
   review and human acceptance. Linux CI/dispatch is a separate optional operation,
   not a local verification prerequisite that may silently bypass SECURITY HOLD.

## Specialized assurance and remaining Maintainer decisions

Local discovery found Python, uv and Git; existing runtime metadata reports
mypy 2.4.0, pytest 9.1.1 and Ruff 0.16.10. No gitleaks, trufflehog, pip-audit or
syft command was found on PATH. No pip-audit, build, hatchling, cyclonedx-bom or
pip-licenses distribution was found in the inspected .venv site-packages.
This is bounded discovery, not proof that no tool exists anywhere on the host.

| Grant / decision still needed | Exact scope to resolve |
| --- | --- |
| Exact preparation/runtime | New short external seed/envelope location; only owned disposable Git/index operations for selecting the frozen bytes; accepted prepare_exact_candidate route; trusted existing runtime location/copy/use. No canonical stage/commit/branch/worktree mutation. |
| PUB-V01 execution | One candidate-bound standard verification run and affected checks, explicitly renewing canonical mypy authority including formerly exhausted S1; define any retry boundary. No automatic fix/retry on failure. |
| Existing test DB | Confirm dedicated existing localhost:55432/ai_lifecycle_m2_test, allow fresh safe credential acquisition, identity/revision checks, test transactions/commits and scoped cleanup. Existing service inspect/start requires its own scope if needed. No schema or destructive changes. |
| Native environment, if necessary | Host/admin execution and Windows consent for required actual link cases; no persistent security-policy/ACL change. |
| Secret/advisory/license/build assurance | Name/provide trusted local tool binaries and hashes/versions or approved offline databases, and approve exact read-only scope over selected source plus all captured history/refs. Any advisory network endpoint and transmitted package metadata need explicit permission; no source/secret upload. Build execution requires an identified trusted existing backend/runtime and owned output directory, no install/sync. |

Potential routes for the last row are a pinned local full-history secret scanner,
an approved offline advisory database matched to uv.lock, installed-distribution
license/SBOM inspection, and a no-isolation/no-network build using a supplied
trusted backend. These are proposed routes, not installed/trusted tools or a
security clearance. Without such resources, retain four unclosed assurance gaps.
PUB-D01's choice of no public license does not establish dependency-license review.

Destructive migration testing, CI dispatch, independent review/recording, human
acceptance and Git recording remain separate grants/gates when reached. No
publication/remote/push or hold-release permission is requested as part of this DoR.

## Progress, verification and handoff

- [x] Resolve canonical requirements, accepted dependencies, candidate scope,
  DB target/fixture effects and missing tool/resource authority by local inspection.
- [x] Initial `python scripts/check_agent_state.py`: PASS, exit 0; 38 review
  records and five existing legacy/supplemental warnings. Grants no task authority.
- [ ] Frozen selection/byte archive and final offline QA: receipts in the evidence
  directory are authoritative for actual results; no planned check is a PASS.
- [ ] Exact runnable materialization/admission, standard/full checks, mypy, DB,
  native qualification and specialized scans: NOT RUN / gated as above.
- [ ] Independent review and human acceptance: pending.

Decision log: preserve the existing index and all historical evidence; identify
the whole current internal verification subject without pretending HEAD or an
old snapshot includes later accepted work. Freeze selection before writing its
result evidence. Do not advance canonical PUB-V01 status.

Surprise: the accepted legacy candidate and current dirty governance overlays
are distinct subjects. Selection can be fixed offline while executable envelope,
runtime trust, native host capability and exact execution permission remain gates.

Outcome: resume from the frozen manifest and final QA receipt; obtain only the
specific grants above, complete GOV-ISO materialization/admission, then execute.
SECURITY HOLD ACTIVE. The original audit FAIL and all product gates are unchanged.
