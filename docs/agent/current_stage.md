# Current stage — convenience pointer

**DERIVED / NON-AUTHORITATIVE. The canonical taskboard and accepted project
authorities always win.** Refreshed 2026-10-15 for B2-02; verify linked evidence
before resuming. This is not a second taskboard or an execution grant.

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

B2-01 navigation is accepted and committed at `dbb8fb4`, per the maintainer's
B2-02 instruction and observed Git. The B2-01 pending-acceptance prose in
docs/current.md records its earlier handoff; it is not current bootstrap status.
B2-02 [execution](task_execution_contract.md) and [review](review_contract.md)
contracts plus the [review storage convention](../reviews/README.md) are authored;
independent review and human acceptance remain pending. Offline documentation/Git
QA on 2026-10-15: PASS / exit 0; seven authorized paths, 80 local links, encoding/
whitespace/fences and historical-content preservation checked; contradiction
search inspected. Application/DB/CI/network checks not run by scope. Edits remain
unstaged; next action is B2-02 independent review. B2 work is separate from product
milestones; no product state changes or B2-03/B2-04 automation are included.

**SECURITY HOLD ACTIVE; no publication authorized.** The canonical migration/root
commit is complete; old uncommitted-candidate/legacy-branch statements describe
historical snapshots, not current Git. See [current provenance](../current.md#current--canonical-repository-and-b2-01).
The ExecPlan retains dated candidate history; its provenance wording does not
override current Git, and this reconciliation changes no canonical task state.

Start with [project_context.md](project_context.md), confirm the taskboard and
relevant [ExecPlan](../plans/checkpoint-4.2b.md) sections, then follow the
[resume protocol](../plans/execution-workflow.md). Refresh this pointer from those
authorities when evidence changes; never advance a task based on this file alone.
