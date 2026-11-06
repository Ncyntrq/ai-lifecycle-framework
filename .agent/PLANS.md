# Execution plans (ExecPlans)

An ExecPlan is a living, repository-local execution specification. Store checkpoint
plans in `docs/plans/checkpoint-<identifier>.md`. A fresh session must be able to
understand the goal, locate the code, perform the authorized next milestone, and
verify its result without previous chat history. Explain non-obvious terms, name
real paths/interfaces, and provide executable commands and observable outcomes.

Use plans for the substantial changes listed in [AGENTS.md](../AGENTS.md). A small
fix can update the existing plan or use a shorter scoped plan; do not manufacture
an extensive process for a trivial edit. Plans guide work already authorized by
the user and do not authorize excluded implementation, destructive operations,
approval, staging, or commits.

## Ownership and sources of truth

- `docs/plans/checkpoint-4.2b-tasks.md`: canonical individual task/checkpoint state
  and scoped authorization ledger for current 4.2B execution; its ExecPlan supplies
  checkpoint detail. Accepted ADRs govern architecture within their scope.
- `docs/implementation-plan.md`: overall roadmap and implementation conventions.
- Architecture, contracts, data/state/interface documents: architectural invariants.
- ExecPlans: checkpoint execution detail, remaining work, and evidence.
- `docs/current.md`: concise latest handoff, linked to the active ExecPlan.
- ADRs: accepted architectural decisions. New records use `docs/adr/`; preserve
  the existing `docs/decisions/ADR-001-modular-monolith.md` and its numbering.
- Git: committed history and staged/working-tree contents.

The [agent context](../docs/agent/project_context.md#authority-and-routing) routes
to this hierarchy; `docs/agent/current_stage.md` is a derived, non-authoritative
pointer. Specific task/accepted decision authority wins over broad summaries;
neither navigation file creates task state, a roadmap or permission.

Use [task routing](../docs/agent/task_routing.md) to resolve natural-language
operations/targets and select only relevant sources/skills. Routing grants no
authorization and creates no task state. Task resolution/execution must obey the
[task execution contract](../docs/agent/task_execution_contract.md); independent
review and remediation must obey the [review contract](../docs/agent/review_contract.md).
Use the [review storage convention](../docs/reviews/README.md) for authorized
records. These govern execution/evidence, never override canonical task state,
and grant no new implementation, state-update, Git or publication authority.

Use the [operational review loop](../docs/agent/review_loop.md) for repository-native
handoff and short-prompt review, recording, remediation, re-review and commit
sequencing within the existing workflow; it adds no state or permission authority.

For substantive implementation/resume/review, run the offline, read-only
[governance checker](../scripts/check_agent_state.py) before relying on derived
state: `python scripts/check_agent_state.py` (or `--json`). Failure blocks reliance
on stale/invalid governance, not inspection of canonical evidence. Refreshes need
their own scope; PASS neither grants permission nor establishes human acceptance.

Reference authoritative definitions; do not copy whole documents. When code,
Git, output, or status documents disagree, record the discrepancy, evidence, and
resolution needed. A historical checkpoint report is implementation evidence,
not an approval record or proof that a command still passes.

## Status vocabulary

| Status | Meaning |
| --- | --- |
| PENDING | Authorized milestone not started, or next work awaiting authorization |
| IN_PROGRESS | Work underway, with partial progress explicitly recorded |
| IMPLEMENTED | Scoped implementation exists; verification/review may still be open |
| VERIFIED | Applicable acceptance checks executed successfully for the identified contents |
| BLOCKED | A specified dependency, conflict, or finding prevents the next required step |
| APPROVED | A human explicitly approved the identified scope/content; cite that evidence |

Track implementation, verification, review, and commit separately when they differ.
An overall checkpoint remains IMPLEMENTED or IN_PROGRESS if remediation is open,
even when an earlier implementation passed tests. Use BLOCKED for the affected
milestone and identify work that can proceed. Never assign APPROVED from an
agent review or test run. Commit pending is a Git/approval fact, not a seventh
execution status. A material change after verification requires relevant reruns;
a material change after approval requires review of that changed scope.

## Required plan contents

Task identity is separate from execution readiness. Product and governance tasks
must satisfy the [eight-element Definition of Ready](../docs/agent/task_execution_contract.md#definition-of-ready)
before implementation. Resolve the elements through canonical tasks and linked
plans, accepted ADRs and shared contracts/conventions; no single-file template is
required. A bounded module, directory, subsystem, artifact type or semantic scope
with material exclusions is valid without an exhaustive implementation file list.
Planning authors must supply missing specifications under separate PLAN / DECOMPOSE
intent. “Làm X” with an incomplete specification causes zero subject edits and a
precise NOT READY report, not an unsolicited plan for approval. Maintaining an
execution plan for an already-ready authorized task remains ordinary execution.

Every substantial checkpoint plan must cover the following. Combine related
headings when that improves readability; retain all information.

1. **Objective and motivation:** intended behavior and why it matters.
2. **Baseline and initial state:** exact commit, branch when relevant, staged and
   unstaged changes, protected work, and observed discrepancies.
3. **Sources and constraints:** relevant design paths/sections and accepted ADRs.
4. **Scope:** bounded behavior/modules/artifacts and any task-specific path limits.
5. **Exclusions:** deferred features and operations that are not authorized.
6. **Modules/interfaces:** actual owners, public APIs/contracts, input/output context.
7. **Milestones:** prose describing changes, proof of completion, and operational
   checklists separating done, partial, and remaining work.
8. **Acceptance / Definition of Done:** behavior, invariants, review gates, and
   what constitutes checkpoint completion.
9. **Test strategy:** affected unit, contract, architecture, and PostgreSQL tests;
   distinguish historical passing coverage from tests still needed.
10. **Migration/recovery:** chain, model parity, preservation evidence, safe
    forward upgrades and disposable rollback testing, or explain not applicable.
11. **Risks/open questions:** assumptions, infrastructure gaps, and decision owners.
12. **Decisions and rationale:** accepted choices linked to ADRs; proposed choices
    clearly labeled; no invented approval/meeting history.
13. **Progress log:** evidence-based milestones/interruptions and next action.
14. **Verification results:** command, contents/revision, PASS/FAIL/SKIPPED, relevant
    output, environment limitations, and reruns still required.
15. **Review/approval status:** real findings, severity, remediation, human approval
    evidence or explicitly pending approval; commit authorization separately.
16. **Final handoff / next action:** achieved outcome, remaining work, and the exact
    authorized resumption point.

Maintain **Progress**, **Surprises & Discoveries**, **Decision Log**, and
**Outcomes & Retrospective** sections throughout the plan. Use checkboxes for
operational milestones/progress, and prose for reasoning. Dates/times must be
observed; mark retrospective entries as such if the original date is unknown.
Do not reconstruct a fictional original plan or claim new tests were executed
because an earlier report mentions them.

## Execution and handoff

Inspect Git/current context, then read the active plan and relevant source. Work
through milestones within the user's scope. Update the plan when discoveries
change the approach or a milestone produces new evidence. At each handoff, record
what remains, where to resume, and any required authorization. Significant
architectural conflicts require an explicit decision; do not hide them with a
new entity, state, infrastructure component, or broadened scope.

Use the four skills linked from AGENTS.md for implementation, verification,
migration safety, and architecture review as relevant. Implementation completion
hands off to verification/review; human approval and commit remain separate.

## Standard verification runner

From the repository root:

```powershell
& .\scripts\verify.ps1
```

Windows PowerShell 5.1 is supported; `pwsh`/PowerShell 7 is not required.
From another directory, use `& 'E:\source\repos\ai-lifecycle-framework\scripts\verify.ps1'`.
It resolves the repository
root from its own location and restores the caller's location. It uses the
existing `.venv` through uv with `--no-sync` to avoid installing dependencies.
Its standard checks are Ruff lint, Ruff format check, mypy (`src migrations tests`),
full pytest (`-q --tb=short`), Alembic check, and both working-tree/cached whitespace
policy gates (with raw Git diagnostics retained). It reads Alembic heads/current and reports whether their revision sets
agree. It never upgrades/stamps/resets a schema, autoformats, or changes Git state.

The script checks local tools and `.venv`, executes independent checks after a
failure, prints useful command output and a PASS/FAIL/SKIPPED table, and exits with
the first nonzero command exit code (1 for revision mismatch, 2 for target safety
rejection, 127 for missing tool/environment). Native stderr may contain harmless
diagnostics; native exit codes determine success. Overall PASS requires every
required step to pass. It restores the calling directory even on failure.

### Byte-exact selected candidate (GOV-ISO-001)

Ordinary `verify.ps1` verifies the working tree and labels that scope. It does not
certify index equality. When separately authorized to prepare an exact candidate,
use `scripts/prepare_exact_candidate.py prepare --source <repository> --destination
<new-envelope>` with the existing Python environment. The destination must not
exist and must be outside the source repository. This helper creates an independent
`repo/`, `manifest.json` and `preparation.json`; it never checks out files, stages
the source, creates a linked worktree, copies unstaged/untracked files or removes
failed output. It materializes the current index and records its selected tree,
HEAD, raw/logical index hashes, object patch hash, conversion-policy origins and
per-path blob/mode/raw SHA-256/size. Unsupported attributes/filters/modes/paths,
unmerged inputs and concurrent drift fail closed. Existing evidence keeps its bytes.

Preparation is not verification or approval. Preserve the returned manifest
SHA-256 separately. Once the candidate contains the selected tooling and a separately
authorized existing dependency runtime is available, the full-run route is:

```powershell
# Only after the exact-candidate/full-run, typing and exact DB grants are present.
& '<new-envelope>\repo\scripts\verify.ps1' `
    -ExactCandidateManifest '<new-envelope>\manifest.json' `
    -ExactCandidateManifestSha256 '<SHA-256 returned by preparation>' `
    -DevelopmentTestDatabaseTarget '<explicitly authorized host:port/database>'
```

Both exact-candidate parameters are mandatory together. Preflight rejects raw
byte, mode/index, HEAD, binding or inventory mismatches **before** lint, typing,
tests or DB work. It does not trust Git cleanliness or ignore rules: additional
`pytest.ini`, `.env`, injected source and other unexplained files fail. Postflight
repeats the checks even after a failed run. Each run retains before/after reports,
command/exit records and UTF-8 output logs with SHA-256 under a fresh sibling
`run-<id>/`; exact-mode whitespace logs use JSON, including original raw diagnostic
bytes in base64 and native versus policy exits. Preparation/report destinations
are never overwritten. Keep the envelope on failure; retry into a new destination.

Explicit non-source runtime directories are root `.venv`, `.pytest_cache`,
`.mypy_cache`, `.ruff_cache` and `__pycache__` directories. Links/junctions are
rejected; selected source may not overlap these exclusions. A dependency runtime
must be separately provisioned/trusted: this manifest certifies repository source,
not installed packages or interpreter provenance. On Windows, executable Git modes
are preserved/checked in the index; POSIX also checks filesystem executable bits.
The helper neither creates a venv nor installs dependencies or supplies DB grants.

Exact execution additionally isolates Python bytecode reads (GOVISO-R01).
Before **each** native check, including preflight and postflight, the runner creates
a new empty external `run-<id>/python-cache-<id>/` namespace and sets process-local
`PYTHONPYCACHEPREFIX` and `PYTHONDONTWRITEBYTECODE=1`. Children inherit both settings;
the previous environment is restored even on failure. Existing adjacent and ambient
cache files are preserved but cannot supply bytecode to these checks. `-B` alone is
insufficient because it still permits cache reads. Preflight requires the effective
interpreter prefix to match the inherited setting, writes disabled, and an empty,
unlinked external namespace; a bare preflight without this isolation fails closed.
The runner checks that each namespace remains empty after execution and retains it
with the command's native exit and policy exit. A changed namespace fails the check.
This execution policy is mandatory for exact-mode claims; preparation or a byte
inventory report does not certify arbitrary Python commands run outside this route.

Cached whitespace diagnostics compare HEAD to an isolated selected tree. Worktree
diagnostics compare the index tree to raw snapshots of tracked working files;
untracked evidence still undergoes integrity validation. Both routes avoid Git's
stat reuse after conversion-policy changes. Temporary indexes/objects are owned
by the tool; the source index, file bytes and timestamps stay untouched. Text output
escapes characters unsupported by its stream encoding; JSON uses ASCII transport.
Neither conversion nor escaping changes immutable admission or policy exits.

### Explicit database target permission

Fixtures use application Settings/DATABASE_URL and can commit/delete fixture
records. The current [test-only target guard](../tests/integration/database_target_guard.py)
and [integration admission fixture](../tests/integration/conftest.py) fail closed:
they require explicit process-local `AI_LIFECYCLE_TEST_DATABASE_TARGET`, `APP_ENV=test`,
`DATABASE_URL` and `AI_LIFECYCLE_M2_SERVER_ADDRESS`, with an allowlisted exact target
and read-only server verification (plus revision verification for persistence
tests) before write-capable engine use.
Disposable migration tests additionally require their existing opt-in/creation
proofs. Inspect the guard for exact requirements; do not infer permission from
those variables, historical grants, successful connectivity or localhost.
The runner therefore refuses **all database connections/checks/tests by default**.
After confirming a target is a dedicated development/test database, pass its exact
identity (host:port/database, with IPv6 host bracketed), for example:

```powershell
& .\scripts\verify.ps1 -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'
```

This example names the guard's dedicated persistence test target; it is not
permission to connect or test. The operator must explicitly authorize the exact
target and scope. Runner permission does not set or replace the stricter test
guard's process-local requirements. The runner's separate configuration-only check
uses the same Settings/.env/environment precedence as pytest, requires an explicitly
configured APP_ENV of development/test, matches the supplied identity exactly,
accepts only loopback hosts and `postgresql+pg8000`, and rejects URL query overrides
or ambiguous database names. It prints no credentials/connection URL. Unsupported
remote targets fail closed even if explicitly supplied. The test-only guard does
not change application defaults or grant provisioning/destructive-operation scope.

Identity and operator permission are a conservative boundary, not proof of data
ownership or that loopback cannot forward elsewhere. Do not pass the permission
for production/shared data. If safety is uncertain, omit it and use only partial
verification. Environment/configuration must remain stable during the run; a new
process rereads the configuration for each existing Alembic/pytest command.

Target rejection skips Alembic current, pytest, metadata comparison and revision
agreement; it records FAIL/exit 2 and opens no database connection. If a permitted
target is unavailable, the current-revision read is FAIL and dependent checks are
SKIPPED. Full pytest and metadata comparison require target safety, heads/current
reads, and migration agreement all PASS. Revision mismatch records agreement
FAIL/exit 1 and skips both schema-dependent checks; failed or unparseable revision
reads also prevent those checks. Nothing provisions a database. Full tests require the existing migrated
development/test target and create/rollback/clean up their own records. The runner
does not reset, stamp, migrate, or downgrade it to make verification pass.

For a database-independent partial run when full verification is blocked:

```powershell
uv run --no-sync pytest tests/unit tests/contract tests/architecture -q --tb=short
```

Label this partial evidence; it is not the full suite or post-remediation approval.
If sandbox network/temp/cache permissions block a command, report that and use an
authorized execution context. An ignored workspace-local uv cache may be selected
through `UV_CACHE_DIR`; do not change project dependencies or credentials.

Repository Markdown is UTF-8. Windows PowerShell 5.1's default text decoding can
misread UTF-8 without a BOM; use `Get-Content -Encoding UTF8` when reading/exporting
these documents. Inspect the source bytes before repairing apparent mojibake.
Do not change correct punctuation/encoding based only on an aggregated export.
The verification script itself uses ASCII source so it needs no UTF-8 BOM for 5.1.
If execution policy blocks local scripts, use an organizationally permitted policy;
do not change persistent user/machine policy merely to run verification. The local
runtime checks here used a child process with `-ExecutionPolicy RemoteSigned`,
which changed no persistent policy settings. Supported normal invocation remains
`& .\scripts\verify.ps1` when local-script execution is permitted.

## Official convention references

This local standard adapts OpenAI's [AGENTS.md guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md),
[skill guidance](https://learn.chatgpt.com/docs/build-skills), and the archived
[ExecPlan recipe](https://developers.openai.com/cookbook/articles/codex_exec_plans).
The recipe is inspiration, not an overriding repository policy: this repository
uses explicit scope/review/approval gates and does not adopt automatic commits.

<a id="gov-ws-001-proposed-whitespace-gate-not-adopted"></a>
## GOV-WS-001 adopted whitespace gate

The [human adoption](../docs/plans/immutable-evidence-whitespace.md#human-acceptance-and-policy-adoption--2026-10-17-asiabangkok)
accepts the reviewed immutable-evidence policy. The subsequent continuation grant
activates it in `scripts/verify.ps1`: both `--worktree` and `--cached` modes of
`scripts/check_git_whitespace.py` are required by default. The former proposal
switch is removed. The CLI exposes a neutral policy label; executing it cannot
supply adoption, task acceptance or invocation/database authority.

The runner displays the gate's full raw diagnostics and native raw exit but
aggregates the policy exit: 0 for valid integrity with no ineligible findings,
1 for ineligible findings, 2 for validation/Git/parser/environment/drift errors.
A raw FAIL may coexist with policy PASS only with the reviewed exact-byte proofs.
Raw FAIL remains visibly FAIL evidence; it is never relabeled as a raw PASS.
The runner does not separately execute unguarded raw diffs, which could invoke
unsupported filters or use attributes outside the candidate. The gate's reviewed
environment admission applies before raw dispatch, including fallback diagnostics.
All other checks, native-exit aggregation, PowerShell 5.1 behavior and database
permission guards remain unchanged. Missing required checks still prevent full PASS.

Only exact retained review records, separately anchored valid archives, and
validated retained recovery copies/inventories qualify. Only CR immediately before
LF (without preceding trailing space/tab/CR) and extra EOF blank lines are eligible.
Source/tests, live docs/plans, README/CONVENTIONS and recovery helpers always fail
admission for their own findings, even if included in a manifest. Legacy evidence
without durable proof retains integrity compatibility but has no exception.
Integrity is checked even when raw Git is clean. No path/hash allowlist, persistent
Git config change, evidence normalization or policy expansion is permitted.
Record/archive hashes prove consistency, not authorship or human acceptance.

<!-- gov-ce-001:start -->
## Continuous execution and durable handoff

For explicitly authorized Work Package / Phase execution, use [P1–P5 Continuous Execution Governance](../docs/agent/continuous_execution.md) within existing task/workflow contracts. Record package outcome, child order, actual transition/resource grants, exclusions, gate map/shared review subject, per-child readiness and exact stop in the active canonical plan. Default remains one authorized milestone without broader coverage. Use concise impact deltas, affected verification and bounded ordinary-failure correction; no missing gate, retry or permission is implied. At interruption preserve full Git/subject identity, partial effects, spent retries and next safe operation before updating pointers. Shared review requires P3 coverage and independence. This adds no state store, runtime service or permission and does not open PUB-V01 Gate 5.
<!-- gov-ce-001:end -->
