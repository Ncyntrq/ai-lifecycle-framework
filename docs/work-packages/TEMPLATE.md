# WP specification template

Copy this document to the registered stream directory and replace every
`REPLACE_*` value. Relative links in this template resolve from this directory;
adjust them in nested specifications. The template itself is not executable work.
Follow the [registry and standard](README.md) and
[eight-element DoR](../agent/task_execution_contract.md#definition-of-ready).

```yaml
work_package_id: "REPLACE_REGISTERED_ID"
title: "REPLACE_SINGLE_OUTCOME"
work_stream: "REPLACE_STREAM"
author_role: "REPLACE_AUTHOR_AND_SCOPE"
reviewer_role: "PENDING: independent session distinct from author/implementer"
baseline_revision: "REPLACE_FULL_LOCAL_COMMIT"
target_files:
  - "REPLACE_EXACT_EDITABLE_PATH"
excluded_files:
  - "REPLACE_PROTECTED_PATH_OR_EXPLICIT_DIRECTORY"
prerequisites:
  - "REPLACE_CANONICAL_DEPENDENCY_AND_CURRENT_GATE"
dor_status: "INCOMPLETE"
lifecycle_state: "DRAFT"
```

## Baseline and canonical mapping

Name the primary canonical task and authoritative links, observed branch/HEAD,
index/worktree/untracked subject state, protected user work, discrepancies and
historical versus current evidence. Record actual instruction and permitted
operation. State specification state, implementation state and execution authority
separately; metadata is not a grant or a substitute for a dirty subject manifest.

## 1. Objective / expected outcome

Describe the observable behavior and why this is one bounded delivery.

## 2. Authoritative requirements

Link the canonical task, relevant ExecPlan sections, contracts and accepted ADRs.
Identify actual owning modules and public interfaces; do not reproduce broad
architecture documents or invent a replacement decomposition.

## 3. Change boundary and exclusions

List exact editable source/test/evidence paths, read-only checks and protected
overlays. Name excluded features, resource operations and Git/publication actions.
If an exact path restriction applies, supporting-file discovery cannot expand it.

## 4. Behavioral invariants / required cases

Specify success, rejection, technical failure and historical preservation behavior.
Include applicable ownership, pinning, transaction and import/I/O boundaries.

## 5. Preconditions, dependencies and authority

Identify satisfied and open gates and their canonical evidence. State the smallest
unblock decision, spent attempts and scope of any future grant. Do not infer
permission from connectivity, prior grants for another task, or checker PASS.

## 6. Acceptance criteria

List observable completion conditions. Separate implementation, verification,
independent review, human acceptance and Git recording. Required failure or skip
prevents VERIFIED/completion; historical PASS is not fresh evidence.

## 7. Verification route

Provide exact commands, expected outcomes, fixture/resource effects, prerequisites
and stop rules. Distinguish checks permitted now from future gated checks; name
the exact DB/storage target only when actually authorized. Documentation-only work
uses offline QA. Code delivery uses the verification skill and repository runner
unless a narrower canonical task explicitly constrains it; report unresolved gates.

## 8. Review and completion

Name independent review scope, qualified record/archive directories and closure
mechanism. Require new v2 evidence under a separate recording grant, explicit human
acceptance and separate Git authority. Keep prior records immutable.

## Progress

- [ ] Populate and check all eight DoR elements.
- [ ] Execute only the authorized phase and preserve protected work.
- [ ] Record actual command/output/exit and limitations for identified contents.
- [ ] Hand off for independent review; do not self-approve.

## Surprises & Discoveries

Record discrepancies and evidence, or explicitly state none observed.

## Decision Log

Record actual instructions/accepted decisions with dates and sources; distinguish
routine implementation choices and proposals from human acceptance.

## Verification results

Record command, subject/revision, PASS/FAIL/SKIPPED, exit and material output.
Use `NOT RUN` for future checks; do not fill successful results from a template.

## Outcomes & Retrospective

State achieved outcome, remaining blockers and exact next authorized action.
Explain migration/recovery applicability and how historical evidence is preserved.
