# GOV-RB-001 — Durable review snapshots and safe REVIEW_BINDING recovery

Created 2026-10-16 (Asia/Bangkok). This standalone governance ExecPlan is the
canonical task specification, state and authorization ledger for **GOV-RB-001**.
It is not a product checkpoint, publication permission or a new review verdict.

## Authorization, state and next operation

Direct human planning/recording instruction:

> Ghi diagnosis này thành một task execution-ready để khắc phục systemic REVIEW_BINDING cho mọi review tương lai. Không sửa implementation, không làm mất thay đổi hiện tại, không sửa FAIL record.

This grant permits this specification and additive discovery pointers in
`docs/current.md` and `docs/plans/publication-remediation-tasks.md` only. It does
not authorize implementing the proposed convention, checker, capture tool, tests
or snapshot recovery. No review record, source/test implementation or existing
evidence body may be changed. No staging, commit, push or publication follows.

Task state: **PENDING; specification complete; implementation NOT STARTED**.
All eight readiness elements are resolved below. A future explicit bounded
implementation instruction for GOV-RB-001 can authorize milestones 1–3 and their
offline checks; this planning grant does not. Full repository verification,
independent review/recording, human acceptance and canonical completion remain
separate gates. No design approval, completed review or implementation grant is
inferred from this document. SECURITY HOLD remains ACTIVE.

Readiness is specification completeness, not today's execution permission:

| Definition-of-Ready element | Resolved by |
| --- | --- |
| 1. Objective | Objective and diagnosis |
| 2. Requirements | Authoritative requirements and owners |
| 3. Scope/exclusions | Implementation boundary and preservation boundary |
| 4. Invariants | Durable snapshot contract and recording lifecycle |
| 5. Preconditions/authority | This ledger, preservation proof and verification gates |
| 6. Acceptance | Milestones and acceptance criteria |
| 7. Verification | Verification route and permission limits |
| 8. Review/completion | Independent review, recording and human acceptance gates |

## Objective and diagnosis

Finalized review evidence must remain reproducible after later authorized edits
to shared subjects, without requiring a commit, restoring old worktree contents,
rewriting a finalized review, or weakening integrity checks. Apply the same
mechanism to every future authorized repository review recording, regardless of
task name or PASS/FAIL verdict. Repair the known AUD-03 binding as a regression
case, not as a checker exception.

Observed diagnosis at main / `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`:

- The [AUD-03 / PUB-002 FAIL record](../reviews/publication-PUB-002/aud03-pub002-2026-10-16-r01.md)
  binds five uncommitted subjects. AUD-02 subsequently updated the three shared
  evidence documents. Both AUD-03 source/test subjects still match their digests.
- `resolve_snapshot` in [the checker](../../scripts/check_agent_state.py) accepts
  a complete live manifest or one matching reachable base/descendant commit.
  HEAD equals the review base; there are zero descendants. No supported snapshot
  contains all five reviewed subjects, so REVIEW_BINDING fails.
- Creating a successor review does not repair this failure: discovery validates
  the predecessor too. A hash manifest identifies bytes but does not retain them.
- During the preceding read-only diagnosis, all three old documents were
  reconstructed in memory and matched the record's exact SHA-256 and size.
  Recovery is possible; no archived payload was written by that diagnosis.
- PUB002-R01 remains MAJOR / BLOCKING for missing mandatory verification. Binding
  recovery must not close that finding or extend the old review to current bytes.

This is a systemic retention gap for uncommitted reviews, including reviews of
shared handoffs. It does not establish an AUD-03 code defect or authorize reverting
AUD-02. Existing historical/live matching remains useful and must be preserved.

## Baseline and preservation boundary

Planning preflight observed 13 modified tracked files, two untracked files and
no staged changes. The two new files are the AUD-03 review and
`tests/unit/test_preexecution_diagnostics.py`. A 151-file tracked/untracked
raw-byte inventory was captured in the planning tool session before edits.
It is transient QA evidence, not an existing durable backup for future execution.

Index-entry SHA-256 (`git ls-files --stage -z`):
`9c883cee09359de2f516159ef00191bb5bb41fc098caf7e9921181fbe2d6ff48`.
The immutable AUD-03 record has size **11721** bytes and SHA-256:
`2c505f7a189fa387dd1e3ebdd7cbc9c1bf6659ca12f9ca74bc071c3f2f282039`.

Diagnosis-time shared-document hashes, before this task's additive pointers:

| Path | SHA-256 | Size |
| --- | --- | --- |
| docs/current.md | f34305bde7a950842501e07676c5ec1d5c244932069f922c19f3e0206583df09 | 50483 |
| docs/plans/publication-remediation-tasks.md | e4319e86aedbeee4c107fff2019b91b7929943b6c65ce090007e72d4d4859e64 | 25150 |
| docs/plans/publication-remediation.md | 962848023ecab21efb3a6b2018e8bfd6981e300eaa31f14d6dde77e6ec2e11df | 29187 |

Future execution must first create and read back a persistent preservation copy
of all then-current tracked/untracked changes, record bytes and HEAD/index
identities, under `docs/review-snapshot-recovery/GOV-RB-001/`. Include exact bytes
and a hashed inventory; retain untracked files, not only a tracked diff. Use an
exclusive new capture directory; never overwrite another backup. Keep this
backup distinct from review evidence: it contains current work, not necessarily
reviewed work. Do not record credentials/environment values or dump diagnostics.
If preservation cannot be demonstrated, stop before writes to existing files.

During implementation protect every pre-existing review record byte-for-byte,
all current AUD-02 test changes and AUD-03 implementation/test changes. Shared
board/ExecPlan/current handoffs may receive additive GOV-RB-001 progress only;
preserve their previous bytes and dated evidence. Preserve HEAD, branch and index.

## Authoritative requirements and owners

- [AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
  [task execution contract](../agent/task_execution_contract.md): scope, eight
  readiness elements, resource permissions, preservation and completion gates.
- [Review contract](../agent/review_contract.md#revision-and-diff-binding),
  [review storage convention](../reviews/README.md),
  [review loop](../agent/review_loop.md#record-a-completed-review): immutable
  records, exact reviewed bytes, independent review and separate recording.
- [Checker](../../scripts/check_agent_state.py): `parse_review`, `safe_path`,
  `matches`, `resolve_snapshot`, `discover_reviews`, `check`, `render` and `main`.
  [Existing tests](../../tests/unit/test_agent_state.py) use isolated synthetic
  Git repositories; never use the canonical repository as a mutation fixture.
- [Publication taskboard](publication-remediation-tasks.md) and
  [AUD-02 execution evidence](publication-remediation.md#aud-02--pub-001-execution--2026-10-16)
  own publication remediation state. GOV-RB-001 only repairs evidence retention;
  it does not accept PUB-001/PUB-002 or replace PUB-V01 verification authority.

The owner is repository governance tooling, not Workflow, Dataset, Evaluation or
Plugin Management. There is no database schema/data migration or public product
API change. This proposed additive storage convention does not take effect until
authorized implementation; do not treat existing v1 as already supporting archives.

## Implementation boundary and exclusions

Future bounded implementation may change `scripts/check_agent_state.py`, add
`scripts/capture_review_snapshot.py` and focused shared helpers under `scripts/`,
extend `tests/unit/test_agent_state.py` and add focused snapshot-capture unit tests.
Update `docs/reviews/README.md`, `docs/agent/review_contract.md` and
`docs/agent/review_loop.md` together to define recording/finalization and recovery.
Use `docs/review-snapshots/` for durable evidence, the recovery-backup directory
above, this plan and additive progress/discovery pointers. Do not edit old records.

Exclude product source/tests, publication remediation behavior, product task
states, migrations, dependencies/config/locks, CI/hooks/automatic agent dispatch,
network/storage/DB probes, security settings, Git staging/objects/refs/history,
branches/worktrees, commit/push and release of SECURITY HOLD. No per-record skip
list, task/hash special case, mutable latest pointer or rewriting old bindings.

## Proposed durable snapshot contract

Keep finalized review binding v1 and supported legacy records unchanged. Future
recordings use additive review binding v2: the existing v1 metadata/subjects plus
required `snapshot_path`, with the comment marker `agent-review-binding:v2`.
The path must equal the deterministic archive location below; it is not an
arbitrary URI. A v2 record requires a valid archive even when live/history matches.
Do not add the archive itself to subjects: its payload binds the complete record
hash, while the record already binds subject hashes, avoiding a hash cycle.

Add an external, immutable JSON artifact at the deterministic path
`docs/review-snapshots/<review-record-directory>/<review-id>.json`.
The directory is the existing qualified directory under `docs/reviews/`, not
the free-form `task` string. Store no Markdown payloads under `docs/reviews/`.

Snapshot schema version 1 is a strict JSON object with exactly these keys:

- `schema_version`: integer 1, excluding bool.
- `record`: object with exactly `path`, `sha256`, `size`, binding the full raw
  finalized record bytes at its canonical repository-relative path.
- `base_revision`: exact base from the record, still required to be local and
  an ancestor of HEAD even when an archive matches.
- `provenance`: object with `method` (`capture` or `reconstruction`),
  `observed_at` (actual timezone-aware ISO timestamp), and `source` (nonempty
  human-readable capture/recipe and authority reference). This is provenance,
  not an assertion that reconstruction happened at the original review time.
- `subjects`: the record's entire subject manifest, in sorted path order. Each
  non-deleted entry copies `path`, `sha256`, `size` and `state` if present, plus
  `content_base64` containing the exact raw bytes. A deleted entry has only
  `path` and `state: deleted`, with no payload. Renames retain deletion/addition.

Reject duplicate JSON keys, unknown fields/versions, invalid base64, bool sizes,
missing/extra subjects, duplicate/case-aliased/unsafe paths, self-subject records,
hash/size/state mismatches, and archive paths traversing symlinks/junctions.
Use existing canonical path restrictions; never interpret subject paths as
commands or archive extraction destinations. No compression or filters/newline
conversion. Enforce resource bounds: at most 10000 subjects, 4096 characters per
path, 8 MiB decoded per subject, 32 MiB decoded total and 64 MiB artifact JSON.
Exceeding a bound is an explicit failure, never silent omission; larger evidence
needs a separately scoped convention change. This is retention, not a signature
or proof of reviewer authorship, confidentiality or the truth of findings.

Validate any artifact present at the deterministic path even if live/history
matches; a corrupt artifact cannot be hidden by fallback. If no artifact exists,
retain existing live/history compatibility for earlier v1/legacy records only;
missing archives for v2 fail closed. Resolution order
is live, bounded Git history, then valid archive, without combining sources to
make one manifest. A valid archive provides a complete historical subject snapshot;
it does not make the current diff reviewed. Preserve existing warnings, unrelated
failures, local-only Git safety and bounded historical search.

The capture CLI and recording documentation must support only v2 for new
recordings; v1/legacy parsing remains backward compatibility, not a new-record
option. There is no historical adoption inventory, so the checker alone cannot
prove that a manually authored v1 record predates adoption. State that existing
limit explicitly; independent recording review must reject newly authored v1
records. Do not invent timestamps or add a per-record grandfather skip list.

Keep checker output schema version 1 and existing snapshot entries unchanged.
For archive resolution report `kind: archived`, `commit: null`, plus
`archive_path` and raw `archive_sha256`; document this additive variant and render
its path in text output. Exit 0 remains integrity only, never review PASS/approval.
Invalid archive/schema/record binding must produce a deterministic blocking
finding and exit 1. The checker remains read-only and never creates an archive.

## Recording lifecycle and recovery

Provide `python -B scripts/capture_review_snapshot.py --record <repo-relative-path>`.
Only a separate authorized recording operation may run this write-capable command.
It validates the actual record, captures the full manifest from live files or
one matching reachable historical commit and captures the record bytes. Never
mix those sources. It builds one complete artifact, rechecks source/record identity before
publication and reads back the result. Fail on unstable/nonmatching subjects.
Use exclusive, atomic publication of the complete artifact; partial writes cannot
appear finalized. An identical validated existing artifact is a no-write success;
a conflicting/corrupt artifact is a failure, never an overwrite or auto-repair.
Clean up only temporary files created by this invocation after checked paths.

For every future review recording, author v2 and archive all manifest subjects, including
changed requirements/shared documents. Record creation, capture and checker
validation form one authorized recording operation. Finalization requires the
complete durable archive and checker success; on drift/failure stop and report
an incomplete recording, without changing the verdict or rebinding to new bytes.
An interrupted operation can resume only for the same verified bytes. Capture
does not authorize subject edits, and read-only REVIEW never auto-captures files.
Do not copy a successor review's bytes into a predecessor artifact.

Before applying the new convention to current handoffs, retain all currently
live-matchable uncommitted review snapshots so those documentation edits cannot
repeat this incident. Existing committed historical matches need no retrofitting.
Any unrecoverable old record remains a blocking diagnostic; never fabricate bytes.

For AUD-03, use the same generic artifact validation/publication path with an
explicit `reconstruction` provenance. The builder must accept a complete mapping
of raw subject bytes without writing them to the worktree. This one-time recovery
is authorized only by a future GOV-RB-001 implementation grant, not this plan.

The verified reconstruction recipe is:

1. Work from preservation copies/in-memory bytes. Remove only this plan's bounded
   discovery blocks (`gov-rb-001-handoff` in current.md and `gov-rb-001-pointer` in
   the publication board), including their added separator, and require all three
   diagnosis-time document hashes above before continuing. Later unrelated edits
   require their own proven source copy; never guess removals from current prose.
2. In current.md, remove the AUD-02 implementation-handoff section up to, but not
   including, the following AUD-03 implementation-handoff heading.
3. In the board, remove the AUD-02 repair-grant section up to the AUD-03 repair-grant
   heading. Restore only PUB-001's row and completion paragraph to the base commit
   texts (the row beginning `| PUB-001 |` and the paragraph beginning
   `8 I001 + 1 F401 + 5 E501 and the format failure.`). Keep every AUD-03 change.
4. In publication-remediation.md, remove the paragraphs beginning `The later
   AUD-02 / PUB-001 grant`, `AUD-02 execution (2026-10-16):` and `Later AUD-02
   outcome:` including their following blank separators; remove the AUD-02
   decision-log entry only; remove the trailing AUD-02 execution section and
   its one added separating blank line. Preserve raw bytes/newlines otherwise.
5. Require reconstructed size/hash matches for all three documents against the
   immutable record. Combine them with the two already-matching source/test
   payloads into one artifact and revalidate all five entries and the record hash.
   A mismatch stops recovery; it is never permission to update the old manifest.

Rollback means stopping use of an unaccepted new tooling change under a separate
bounded remediation instruction; retain old records, archives and preservation
copies. Never reset/stash/restore the dirty worktree or rewrite Git to recover.

## Milestones and acceptance criteria

1. Preserve the actual worktree/index/HEAD and every immutable record; reproduce
   this systemic failure in isolated synthetic fixtures. Capture currently
   matchable uncommitted evidence before changing recording documents.
2. Implement the generic snapshot builder/capture CLI and read-only checker
   extension, adding mandatory v2 retention while keeping v1/legacy compatibility
   and fail-closed validation. Update
   the three convention/lifecycle documents consistently for all future records.
3. Recover AUD-03 through the same mechanism; execute affected checks, compare
   protected bytes and hand off the stable candidate for independent review.

Acceptance requires all of the following:

- A captured uncommitted review remains integrity-valid after two sequential
  authorized changes to shared subjects, with no canonical Git commit or subject
  rollback; archive bytes and predecessor record remain unchanged.
- Exercise PASS, PASS WITH NON-BLOCKING NOTES and FAIL, two tasks sharing a document,
  a new successor record, new/untracked/modified/unchanged/deleted/renamed subjects,
  and exact LF/CRLF/non-ASCII bytes. No cross-snapshot mixing or verdict propagation.
- Existing live/history/legacy/base/search-limit failures and warnings retain their
  meaning. Old valid v1/legacy records without archives still validate under their
  old route. New v2 records with missing archives fail even while all subjects
  match live/history. Verify mandatory/deterministic snapshot_path and rejection
  of archive self-inclusion, unknown binding versions and malformed v2 fields.
- Corrupt/missing payloads, altered record hash/verdict, extra/missing entries,
  duplicate/case-alias/traversal/absolute/reserved paths, malformed JSON/base64,
  unsupported versions, limits, conflicting publication, race/interruption and
  unsupported filesystem entries fail safely. Symlink/junction tests may skip
  only for actual platform inability, reported as a remaining verification limit.
- Capture is idempotent for identical evidence, refuses overwrite and never changes
  subjects/records/index/HEAD. Checker invocations are deterministic and read-only.
- The real AUD-03 artifact matches the five original manifest entries and the
  record fingerprint above. Current AUD-02/AUD-03 implementation and dated
  evidence remain preserved. All prior records validate; AUD-03 verdict stays
  FAIL with PUB002-R01 open, and no publication/product task is advanced.
- Independent review confirms both the generalized lifecycle and the recovery;
  separate record-authoring authority, human acceptance and canonical completion
  recording precede DONE. A green checker alone is insufficient.

## Verification route and permission limits

After future authorized implementation, inspect fixtures first and execute:

```powershell
.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py
.venv/Scripts/ruff.exe check --no-cache scripts tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py
.venv/Scripts/ruff.exe format --check --no-cache scripts tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py
python -B scripts/check_agent_state.py
python -B scripts/check_agent_state.py --json
git diff --check
git diff --cached --check
```

`test_review_snapshot.py` is the planned new focused test file, not an existing
test result. Synthetic fixture commits are allowed only inside newly created
isolated test repositories; no Git writes in the canonical workspace. Include
CLI subprocess exit/text/JSON tests and a byte-inventory comparison for read-only
checker execution, capture failure and all real protected files. Do not install
dependencies or use external resources to make checks pass.

Use the checkpoint-verification skill when code is ready. Full VERIFIED/readiness
still requires `& .\scripts\verify.ps1` in Windows PowerShell 5.1 under repository
policy. Renewed exact mypy/runner authority and an approved development/test DB
target/resource scope remain prerequisite to executing that runner; no exhausted
S1 retry or database grant is renewed here. Until available, report targeted
offline results and IMPLEMENTED / full verification BLOCKED, never full PASS or
DONE. No DB/migration behavior is changed by GOV-RB-001; DB tests are not simulated
by snapshot unit tests. Missing required checks remain explicit.

For this planning delivery only, use offline UTF-8/newline/fence/link QA, Git
whitespace checks, full captured-file preservation comparison and governance
checker diagnostics. The known REVIEW_BINDING failure is expected to remain;
do not modify implementation to obtain planning PASS.

## Risks and decisions

Raw snapshots duplicate reviewed material; they inherit its access/publication
restrictions. Do not archive secrets that require an exact security decision,
omit subjects silently, or publish artifacts under this task. SECURITY HOLD is
unchanged. Hashes detect mismatch against retained evidence, not malicious joint
replacement of record and artifact; authenticity/signing is out of scope.

Proposal: retain exact bytes externally rather than commit old work, freeze shared
documents indefinitely, or rewrite immutable bindings. Record hash + full subject
validation prevents silently associating today's files with yesterday's verdict.
The capture tool is the only new writer; checker and ordinary REVIEW stay read-only.
No new product architecture, approval engine or schema migration is introduced.

## Progress

- [x] Record diagnosis, recovery proof, authority and protected baseline.
- [x] Specify generic retention, recording lifecycle, compatibility and recovery.
- [x] Resolve objective, authority, scope, invariants, preconditions, acceptance,
  verification and independent completion requirements for a fresh implementer.
- [ ] Independent review/human acceptance of this planning delivery if requested.
- [ ] Explicit GOV-RB-001 implementation instruction and fresh preservation proof.
- [ ] Implement milestones 1–3; execute checks and report remaining gates.
- [ ] Independent implementation review, separate recording, human acceptance and
  authorized completion. Commit/publication remain separately unauthorized.

## Surprises & Discoveries

The old snapshot is recoverable in memory even though the current v1 resolver
cannot find it. All five subjects, including requirement/evidence documents, must
be retained together. Merely adding a newer review or validating code hashes does
not preserve the old complete snapshot.

## Decision Log

- 2026-10-16: direct human instruction authorizes a task specification only; retain
  all existing implementation and the FAIL record. The external snapshot format
  and lifecycle above are proposed executable requirements, not implemented rules.
- 2026-10-16: give systemic governance work its own canonical GOV-RB-001 plan;
  publication pointers do not create a new audit finding or alter task states.

## Verification Results

Read-only diagnosis executed before this planning grant: checker FAIL / exit 1
with only AUD-03 REVIEW_BINDING; eight other records valid; two code/test hashes
and index fingerprint matched; all three reconstructed old document hashes/sizes
matched in memory. No recovery payload was written. This is historical diagnosis
evidence, not a fresh implementation test or passing review.

Planning-delivery verification executed on 2026-10-16:

- Preflight `python -B scripts/check_agent_state.py`: FAIL / exit 1, only the
  known AUD-03 REVIEW_BINDING; eight other records validate. One LEGACY_FORMAT
  and four SUPPLEMENTAL_PATCH warnings remain.
- After the discovery-pointer writes, `python -B scripts/check_agent_state.py
  --json`: FAIL / exit 1 with exactly the same blocking record and warnings;
  eight historical snapshots still validate. Later verification prose changes
  only this new plan, which is not a subject of any existing review.
- Python stdlib read_bytes/SHA-256 inventory comparison: PASS / exit 0; all
  149 files outside the two additive pointer documents match the captured
  planning baseline. Removing only the new pointer blocks in memory restores
  both complete prior document hashes/sizes. The only new path is this plan;
  HEAD and raw index-entry fingerprint are unchanged. AUD-03 record fingerprint
  remains the exact value recorded above.
- UTF-8/final-newline/fence/local-link/anchor QA: PASS / exit 0, 64 local links
  checked across this plan and the two discovery documents.
- In-memory reconstruction following this task's recipe after pointer insertion:
  PASS / exit 0; all five original subjects match the immutable manifest's
  SHA-256 and size. No recovered file or snapshot artifact was written.
- `git diff --check`: PASS / exit 0. `git diff --cached --check`: PASS / exit 0.
- First preservation-helper invocation did not launch: exit 1, Windows launcher
  error 206 from an oversized command. No file operation ran. A shorter read-only
  inventory helper replaced it and produced the successful comparison above;
  no temporary baseline file was relied on.
- Implementation, snapshot creation, pytest/Ruff/mypy/full runner, DB and
  independent review: SKIPPED / not executed; outside this planning grant.

These are planning QA and recovery-feasibility results, not implementation
verification, an independent review or human acceptance. The known governance
failure intentionally remains until separately authorized implementation.

## Outcomes & Retrospective

GOV-RB-001 is specified for future bounded implementation, including one real
recovery regression and all future recording operations. No systemic fix or
AUD-03 closure is claimed. Next action is a separately authorized review of this
specification or explicit GOV-RB-001 implementation; recheck actual sources and
preservation before edits, with full verification still subject to its exact gates.
