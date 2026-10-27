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
future records use v2 below. Do not rewrite accepted v1/legacy evidence.

## Minimum record

Each record must include:

- Qualified task/scope and canonical task/plan/requirement links; authorization for
  the review and any record authoring; reviewer identity/role and independence.
- Review ID and observed timestamp/timezone; branch and full HEAD or explicit
  absence; worktree/index state; included/excluded paths and diff scope.
- Reproducible revision/diff binding under the
  [review contract](../agent/review_contract.md#revision-and-diff-binding): for
  uncommitted work, base revision plus raw-file SHA-256 manifest and index identity
  where different. A patch digest is supplemental only. Include
  deletion/rename markers. HEAD, path names or diff statistics alone do not suffice.
  Exclude the record and its archive from its subject manifest and state that exclusion.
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

“Ghi nhận review.” / “Record this review.” authorizes the new evidence record and
its complete durable archive as one recording operation;
follow the [operational recording steps](../agent/review_loop.md#record-a-completed-review),
including capture and post-write checker validation. New records use schema v2;
finalization requires its valid archive and checker success. Both are immutable
once finalized. Re-review recording needs its own authorization and a
new record; preserve previous records and link superseded scope/findings. No
mutable “latest” pointer is required. Recording grants no subject-fix authority.

Review records are evidence, **not canonical task status or acceptance authority**.
PASS does not mark a task DONE or imply human approval. The canonical taskboard
may link a real record through an authorized evidence update; the record itself
does not perform that transition. Git/publication permissions remain separate.
No product review records or retroactive reviews are created by B2-02.

## Binding schema v1

Earlier v1 records contain exactly one `<!-- agent-review-binding:v1` comment,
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
record predates adoption; enforcing that cutoff remains a human review responsibility.

## Binding schema v2 and durable archives

Every new authorized recording uses exactly one `agent-review-binding:v2` HTML
comment with the v1 fields above plus required `snapshot_path`. Its exact value is
`docs/review-snapshots/<review-record-directory>/<review-id>.json`, using the
qualified directory under `docs/reviews/`, not the free-form `task` label. Nested
qualified directories retain their structure. No archive or Markdown payload is
stored inside the review-record directory. The record and archive are excluded
from subjects to avoid a hash cycle. Unsupported versions and unknown fields fail.

Archive schema version 1 is strict JSON with exactly these top-level fields:

- `schema_version`: integer `1`, excluding bool.
- `record`: exactly `path`, `sha256`, `size` of the complete raw finalized record.
- `base_revision`: identical to the record's local ancestor commit.
- `provenance`: exactly `method` (`capture` or `reconstruction`), `observed_at`
  (actual ISO timestamp with timezone), `source` (nonempty recipe/authority reference).
- `subjects`: the entire manifest, sorted by path, with identical metadata. Every
  non-deleted entry additionally has `content_base64` containing exact raw bytes;
  deleted entries have only `path` and `state: deleted`. Renames remain a deletion
  plus addition. No extraction, compression, filters or newline conversion occurs.

Limits: 10,000 subjects, 4,096 characters per path, 8 MiB decoded per subject,
32 MiB decoded total, 64 MiB archive JSON. Over-limit evidence fails explicitly;
larger records require a separately scoped convention change. Duplicate JSON keys,
unknown fields, unsafe/case-aliased/duplicate paths, self-inclusion, invalid base64,
non-integer/bool sizes, missing/extra payloads and any metadata/hash/size mismatch
fail closed. Archive paths cannot traverse symlinks or junctions; ordinary files
are required. Retained material inherits the subjects' access/publication limits.
It is not a signature or proof of authorship, confidentiality or true findings.

Under a separate recording grant, author the complete new v2 draft, then run:

```powershell
python -B scripts/check_git_whitespace.py --worktree --draft-record docs/reviews/<qualified-task>/<review-id>.md
python -B scripts/capture_review_snapshot.py --record docs/reviews/<qualified-task>/<review-id>.md
python -B scripts/check_agent_state.py
```

Capture obtains all subjects from live files or one matching reachable historical
commit, never a mixture. It rechecks record/source identity before publishing the
complete artifact exclusively and atomically, then reads it back. Windows uses
same-directory rename with no overwrite; POSIX uses an exclusive hard link.
Conflicting/corrupt existing artifacts fail without replacement. Identical valid
retained evidence is a no-write success, preserving its original timestamp and
provenance. No subject, record, index or Git history is changed. Only invocation-owned
temporary files may be cleaned up. An unsupported publication filesystem fails.

Record creation, capture and successful checker validation form one recording
operation. Drift/failure means recording is incomplete: stop and report it, never
change the verdict or rebind it to today's bytes. Resume only for the same verified
evidence. Ordinary read-only REVIEW and the checker never capture automatically.
A successor is a new record/archive and cannot supply bytes for its predecessor.

Earlier v1/legacy records remain compatible without an archive when one complete
live/history snapshot matches. A present archive is always validated, even if
live/history matches. V2 requires its archive in all cases. There is no adoption
inventory: the checker cannot prove a manually authored v1/legacy record predates
v2. Independent recording review must reject newly authored v1/legacy records.

Recovery needs its own explicit bounded grant: preserve current work first, then
use the generic `build_archive`/`publish_archive` functions with a complete mapping
of proven raw bytes and `reconstruction` provenance. Record the actual recovery
time and recipe, not an invented review-time capture. Do not restore subjects or
rewrite records. Unrecoverable evidence remains a blocking diagnostic. Preserve
live-matchable uncommitted evidence before convention/handoff edits; committed
historical matches need no retrofitting. GOV-RB-001's bounded recovery recipe is in
[its ExecPlan](../plans/review-binding-durability.md#recording-lifecycle-and-recovery).

## Checker operation and limits

Run `python scripts/check_agent_state.py` from the repository (add `--json` for
stable machine output). It discovers Markdown records under this directory,
excluding `README.md` and `CONVENTIONS.md` case-insensitively. Other Markdown files
must be supported records; malformed files fail, rather than silently disappear.
No generated review, state update, Git write or network request is performed.

After validating any present archive (required for v2), it first tries a complete
live subject manifest. If that differs, it searches the
base commit and up to 1,000 commits reachable from HEAD and descended from the base;
one commit must match every subject, including deletions. It hashes Git blob bytes
without checkout/filter/newline conversion, and reports the matching commit.
It finally accepts a complete valid archive when live and bounded history do not
match. Sources are never combined. Candidate hashes and findings are sorted for
stable output. No match after these routes, missing local objects, unsafe paths
or an exhausted unmatched search without an archive is a blocking failure.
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
and `snapshots` (record/kind/commit; null commit for live files). The additive
`kind: archived` variant has `commit: null`, `archive_path` and raw `archive_sha256`;
text output shows that archive path. Existing live/historical entries and output
schema version 1 remain unchanged. An archived review covers historical bytes,
not the current diff. Exit 1 denotes
validation/execution failure; invalid CLI usage is nonzero. PASS cannot prove
authorship, truth of findings, acceptance, complete review coverage, or detect a
deleted record without a separate authoritative inventory. B2-04 adds neither
that inventory nor CI/hooks, automatic refresh, routing or external-agent handoff.

<a id="proposed-draft-whitespace-qa-gov-ws-001"></a>
## Draft whitespace QA (GOV-WS-001)

This [GOV-WS-001 convention is human-adopted](../plans/immutable-evidence-whitespace.md#human-acceptance-and-policy-adoption--2026-10-17-asiabangkok).
Authorized new recording must pass this full-text, read-only draft check before capture:

```powershell
python -B scripts/check_git_whitespace.py --worktree --draft-record docs/reviews/<qualified-task>/<review-id>.md
```

The draft command requires a new untracked v2 record with no retained archive or
reachable historical record. It rejects trailing spaces/tabs/CR, space-before-tab indentation,
extra EOF blank lines and missing final LF. Exit 0 means draft text QA only;
1 means a draft defect; 2 means invalid input or an already staged/historical/
retained record. No draft result finalizes recording or grants capture authority.
Use LF and one final newline in new text. An authorized author may correct the
new draft, rerun QA, then follow the existing capture/checker sequence. Neither
this command nor the regular gate formats files. Finalized predecessors and
captured historical payloads remain exact bytes, including inherited whitespace.

The regular `--cached` / `--worktree` modes validate complete candidate review
integrity before classifying any raw Git finding. An exact valid retained record
may qualify; a valid archive additionally needs an independent retained-subject or
reachable historical byte anchor. Recovery copies and inventory artifacts need
retained payload proof plus valid inventory digest, exact copy mappings, sizes
and hashes. Directory membership or a manifest entry alone never suffices.
Ordinary docs/source/tests, README/CONVENTIONS and recovery helper scripts cannot
qualify. Corrupt archives block even live/history matches; v1/legacy without a
valid retained archive receives no exception. This proves consistency only.

JSON v1 includes selected mode, HEAD/index/read-input fingerprints, full raw
stdout/stderr (also base64 for exact bytes), native raw exit and deterministic
per-finding classification/reason/proof references. Policy exits are 0/1/2 for
admission/ineligible findings/validation errors. Both modes are required by the
runner; raw exits/output are diagnostics and policy exits determine whitespace
admission. Keep raw FAIL visible; executing the tool cannot supply approval,
adoption, full-runner PASS or publication permission. Untracked ordinary files are not scanned by Git diff; draft QA exists
to check new record text before finalization without staging the real candidate.
