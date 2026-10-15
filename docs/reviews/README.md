# Independent review records

Store future authorized review records at:

`docs/reviews/<qualified-task>/<review-id>.md`

Use a stable, filesystem-safe qualified task name: checkpoint plus canonical task
ID and approved slice if applicable (for example `4.2b-M3-003-S1`). Qualification
does not create a task or slice mapping. B2 records use a separate governance name
such as `governance-B2-02`; they do not become product taskboard entries.

Use a unique review ID such as `YYYY-MM-DD-r01`, incrementing the suffix for a new
review on the same day. Record the actual timestamp/timezone and reviewer identity
inside the record. Do not overwrite a previous verdict, reuse IDs, backdate records
or reconstruct reviews that never occurred. Preserve superseded/failed reviews;
new reviews link to predecessors and state which scope/findings they supersede.
Historical reviews elsewhere remain where they are; link them without manufacturing
new attestations. This directory initially contains conventions only.

## Minimum record

Each record must include:

- Qualified task/scope and canonical task/plan/requirement links; authorization for
  the review and any record authoring; reviewer identity/role and independence.
- Review ID and observed timestamp/timezone; branch and full HEAD or explicit
  absence; worktree/index state; included/excluded paths and diff scope.
- Reproducible revision/diff binding under the
  [review contract](../agent/review_contract.md#revision-and-diff-binding): for
  uncommitted work, base revision plus raw-file SHA-256 manifest and index identity
  where different, or preserved exact patch/new-file contents and digest. Include
  deletion/rename markers. HEAD, path names or diff statistics alone do not suffice.
  Exclude the record itself from its subject manifest and state that exclusion.
- Verification evidence with commands, exits, PASS/FAIL/SKIPPED, useful results,
  revision identity, rerun versus inspected historical evidence and limitations.
- Exactly one verdict: **PASS**, **PASS WITH NON-BLOCKING NOTES**, or **FAIL**.
- Findings with stable IDs, BLOCKING/NON-BLOCKING classification, evidence,
  requirement/impact and actionable closure criteria; say “none” if none exist.
- Unresolved assumptions, remaining gates, required remediation/re-verification/
  re-review, and links to prior reviews and finding closure evidence when relevant.

Follow the [review contract](../agent/review_contract.md) for independence and the
review-fix loop, and the [task contract](../agent/task_execution_contract.md) for
authorization and completion. A review request alone remains read-only; storing
a record needs authorized documentation scope. An authorized recorder may transcribe
an actual external review with its source/identity, without claiming to be its
reviewer or changing its verdict.

Review records are evidence, **not canonical task status or acceptance authority**.
PASS does not mark a task DONE or imply human approval. The canonical taskboard
may link a real record through an authorized evidence update; the record itself
does not perform that transition. Git/publication permissions remain separate.
No product review records or retroactive reviews are created by B2-02.
