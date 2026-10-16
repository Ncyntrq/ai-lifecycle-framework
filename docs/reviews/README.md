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
new attestations. The first accepted B2-03 record uses the legacy Markdown format;
future records use v1 below. Do not retrofit accepted evidence.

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

“Ghi nhận review.” / “Record this review.” authorizes only the new evidence file;
follow the [operational recording steps](../agent/review_loop.md#record-a-completed-review),
including post-write checker validation. New records use schema v1 and become
immutable once finalized. Re-review recording needs its own authorization and a
new record; preserve previous records and link superseded scope/findings. No
mutable “latest” pointer is required. Recording grants no subject-fix authority.

Review records are evidence, **not canonical task status or acceptance authority**.
PASS does not mark a task DONE or imply human approval. The canonical taskboard
may link a real record through an authorized evidence update; the record itself
does not perform that transition. Git/publication permissions remain separate.
No product review records or retroactive reviews are created by B2-02.

## Binding schema v1

Future records contain exactly one `<!-- agent-review-binding:v1` comment,
strict JSON on following lines, then `-->` on its own line. Required object keys:

| Key | Value |
| --- | --- |
| `review_id` | Nonempty filesystem-safe ID matching the filename stem |
| `task` | Nonempty qualified task/bounded scope; no task creation implied |
| `verdict` | `PASS`, `PASS WITH NON-BLOCKING NOTES`, or `FAIL` |
| `base_revision` | Full lowercase Git commit object ID, locally present and ancestor of current HEAD |
| `reviewer_role` | Nonempty reviewer identity/role; human report explains independence |
| `subjects` | Nonempty array of subject objects, described below |
| `patch` | Optional supplemental object with `sha256`, `size`, `role: "supplemental"` |

Each ordinary subject has `path`, `sha256` and `size`, optionally `state`.
Paths are canonical repository-relative forward-slash paths: no absolute/drive
paths, backslashes, empty/dot/traversal components, `.git`, control characters,
Windows reserved device names or trailing dots/spaces. Symlinks/junctions are
unsupported; subjects must be ordinary files. Duplicate paths (including case
aliases) and the review record's own path are rejected. SHA-256 is 64 lowercase
hex characters over exact raw bytes; size is a non-negative JSON integer (not bool).

Optional state labels are `modified`, `added`, `untracked`, `unchanged`, `deleted`;
they describe review-time state, not current Git status. A `deleted` subject has
only `path` and `state` (no hash/size); its path must be absent in the matched
snapshot. Represent a rename as deletion plus addition. Separate staged-content
identities, if required by the review contract, stay in the human report; this
small schema does not verify a second index snapshot. Duplicate JSON keys, unknown
fields/versions, invalid values and malformed blocks fail closed.

The normative binding is the subject manifest. Supplemental patch metadata is
syntax-checked only and emits a warning; no unspecified patch-generation command
is reconstructed. Do not present a supplemental patch digest as verified. V1 does
not support normative patch-only bindings; such a future extension would require
an explicit reproducible byte-generation recipe/scope and checker support.

Legacy compatibility accepts the existing numbered report layout: backticked
Review ID, Qualified Task / Scope and Base Revision (HEAD) fields, Reviewer field,
numbered Verdict section, declared manifest count and the SHA-256/File Path/Byte
Size/Git State table. Counts/sizes may use comma thousands separators. Supported
legacy labels: `Tracked modified (unstaged)`, `Tracked modified (staged)`,
`Tracked added (staged)`, `Tracked unchanged`, `Untracked (new file)`.
Its optional tracked-diff hash/size is supplemental. Legacy records generate a
format warning; no hash, task name or revision is special-cased. There is no
canonical schema-adoption ledger, so the checker cannot prove a legacy-format
record predates v1; enforcing that cutoff remains a human review responsibility.

## Checker operation and limits

Run `python scripts/check_agent_state.py` from the repository (add `--json` for
stable machine output). It discovers Markdown records under this directory,
excluding `README.md` and `CONVENTIONS.md` case-insensitively. Other Markdown files
must be supported records; malformed files fail, rather than silently disappear.
No generated review, state update, Git write or network request is performed.

It first tries a complete live subject manifest. If that differs, it searches the
base commit and up to 1,000 commits reachable from HEAD and descended from the base;
one commit must match every subject, including deletions. It hashes Git blob bytes
without checkout/filter/newline conversion, and reports the matching commit.
Candidate hashes and findings are sorted for stable output. No match, missing
local objects, unsafe paths or an exhausted unmatched search is a blocking failure.
Network/lazy fetching is disabled; shallow/missing history may need separately
authorized preparation. This checker never retrieves it.

Current-stage validation requires exactly the two current canonical 4.2B sources
in its binding. Source-set changes need a scoped checker/convention update, not
a silently weakened manifest. The small invariant checks require explicit existing
statements after Markdown emphasis/whitespace normalization: derived pointer,
routing without authority, read-only review/separate fix authority, evidence-only
records and active hold in current_stage/AGENTS. They also check core file presence.
They detect disappearance, not all possible contradictory prose or semantic drift.

Exit 0 means all blocking integrity checks pass; warnings are distinct from FAIL.
JSON contains `schema_version`, `status`, sorted `findings` (path/code/severity/message)
and `snapshots` (record/kind/commit; null commit for live files). Exit 1 denotes
validation/execution failure; invalid CLI usage is nonzero. PASS cannot prove
authorship, truth of findings, acceptance, complete review coverage, or detect a
deleted record without a separate authoritative inventory. B2-04 adds neither
that inventory nor CI/hooks, automatic refresh, routing or external-agent handoff.
