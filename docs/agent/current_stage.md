# Current stage — convenience pointer

**DERIVED / NON-AUTHORITATIVE. The canonical taskboard and accepted project
authorities always win.** Governance summary refreshed 2026-10-16 for B2-05;
verify linked evidence before resuming. This is not a second taskboard or an
execution grant.

## Product checkpoint

- **4.2B — Optional source preprocessing: IN_PROGRESS / NOT YET APPROVED.**
  M1/M2 are approved for their recorded scopes. See the
  [canonical selection and rollup](../plans/checkpoint-4.2b-tasks.md#current-selection-and-milestone-rollup).
- Last completed planning task: **M3-001 DONE**, accepted decomposition only.
  [M3-002 is TODO](../plans/checkpoint-4.2b-tasks.md#m3-002--artifactstore-implementation-and-acceptance-placeholder):
  an acceptance placeholder, explicitly not selectable for implementation itself.
- Current blocked work: [M3-003 S1](../plans/checkpoint-4.2b-tasks.md#m3-003--implement-pure-artifact-reference-validation-and-typed-errors-s1).
  Mandatory typing remains unresolved after mypy 2.4.0 INTERNAL ERROR; cause
  unverified. Historical test/Ruff findings were resolved. Independent S1 review
  and human acceptance remain pending; **S2–S8 remain unauthorized**.
- Next gate: human review of the [Phase 1A Linux S1 typing draft](../plans/checkpoint-4.2b.md#phase-1a--linux-s1-typing-workflow-draft--2026-10-12).
  No Linux typing PASS is recorded. Delivery and manual dispatch require separate
  exact authorization; no product implementation task is currently selected to run.
- Q2 **Gate A APPROVED — CONDITIONAL; Gates B/C NOT SATISFIED**. See
  [canonical acceptance](../plans/checkpoint-4.2b-tasks.md#formal-q2-003-gate-a-acceptance--recorded-2026-10-12).
  Windows publication is deferred; deployment OS/filesystem remains undecided.

## Agent-governance bootstrap and repository context

B2-01 through B2-04 are independently reviewed, human-accepted and committed per
the maintainer's B2-05 instruction (attachment
`154aef1c-8f5f-4e32-add6-8d8ef242e8b9/Pasted text.txt`, received 2026-10-16,
Asia/Bangkok). Observed history: `dbb8fb4`, `7cbd0fd`, `edaca12`, `60a537a`.
B2-05 base: `main` / `60a537afe1317724216e66e94cdbed655be721e1`, subject
`chore(agent): add deterministic governance validation`; preflight worktree clean,
index empty, remotes 0. The prior pending B2-04 summary is superseded by that
instruction and Git evidence; older handoff QA/status prose remains historical.

The offline read-only [checker](../../scripts/check_agent_state.py) is operational;
B2-05 preflight PASS validates the source binding and preserved
[B2-03](../reviews/governance-B2-03/2026-10-15-r01.md) and
[B2-04](../reviews/governance-B2-04/2026-10-16-r01.md) review records. Both identify
fresh Antigravity review sessions, preserving the observed routing evidence
without asserting broad runtime acceptance. Historical B2-04 pytest/Ruff evidence
is in its record; those code checks are not rerun for documentation-only B2-05.

**B2-05 current candidate:** [repository-native operational review loop](review_loop.md)
plus narrow integration in AGENTS.md, .agent/PLANS.md, project_context.md, this
pointer, task_routing.md, review_contract.md, docs/reviews/README.md and
docs/plans/execution-workflow.md. Scope is process documentation: distinguish
read-only review, separately authorized v1 recording, bounded remediation,
independent re-review and explicit local Git recording, with no second handoff
state. Requirements and static scenarios are in review_loop.md; the instruction
above is the bounded governance authority, not a product taskboard entry.

B2-05 static validation, 2026-10-16 (Asia/Bangkok):
`python scripts/check_agent_state.py` and `--json`: PASS / exit 0; B2-03 matches
historical `edaca12`, B2-04 matches historical `60a537a`. Existing legacy-format
and supplemental-patch warnings remain; patch bytes are not verified.
`git diff --check` and `git diff --cached --check`: PASS / exit 0. Read-only
Python stdlib QA via stdin: PASS / exit 0 for all nine changed/new Markdown files,
140 local links (27 anchors), UTF-8, final newlines, whitespace and balanced fences.
Eleven preflight SHA-256 comparisons preserve both review records, checker/test,
canonical taskboard/ExecPlan, task execution contract, docs/current.md, this
pointer's product section/source binding and the workflow's historical tail.
Git inventory: eight modified tracked docs plus the new loop, all unstaged;
branch/full HEAD/remotes unchanged, index empty, SECURITY HOLD ACTIVE.
Static scenario inspection A–J: all required routes documented, not runtime tests.
Application/full-runner, DB, network and CI checks: SKIPPED by scope.

Independent B2-05 review and human acceptance remain pending. All deliverable edits
remain unstaged; staging/commit/publication, product-state edits, checker/tests,
existing records, DB/network and CI operations are excluded. docs/current.md and
the product ExecPlan remain unchanged under this task's explicit path restriction;
this authorized pointer carries the candidate handoff. Next action is independent
B2-05 review; B2-06 end-to-end pilots remain deferred.

The binding below is DERIVED / NON-AUTHORITATIVE. It fingerprints only canonical
sources used by the product-state assertions above, using raw-byte SHA-256.
Any change makes the pointer stale; refresh only after authorized canonical review.

<!-- agent-current-stage-binding:v1
{
  "sources": [
    {
      "path": "docs/plans/checkpoint-4.2b-tasks.md",
      "sha256": "c4932c5f5f86489a06bd3397efff49f1cb36b42bf17986e1c6d9eb0bf62cf3a5"
    },
    {
      "path": "docs/plans/checkpoint-4.2b.md",
      "sha256": "ce48f06b15d4fe193c264d26ea89b567d9d227dfb7ee52c3404bf76b71aff38f"
    }
  ]
}
-->

**SECURITY HOLD ACTIVE; no publication authorized.** The canonical migration/root
commit is complete; old uncommitted-candidate/legacy-branch statements describe
historical snapshots, not current Git. See [current provenance](../current.md#current--canonical-repository-and-b2-01).
The ExecPlan retains dated candidate history; its provenance wording does not
override current Git, and this reconciliation changes no canonical task state.

Start with [project_context.md](project_context.md), confirm the taskboard and
relevant [ExecPlan](../plans/checkpoint-4.2b.md) sections, then follow the
[resume protocol](../plans/execution-workflow.md). Refresh this pointer from those
authorities when evidence changes; never advance a task based on this file alone.
