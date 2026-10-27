# GOV-RB-001 — Durable review snapshots and safe REVIEW_BINDING recovery

Created 2026-10-16 (Asia/Bangkok). This standalone governance ExecPlan is the
canonical task specification, state and authorization ledger for **GOV-RB-001**.
It is not a product checkpoint, publication permission or a new review verdict.

## Human acceptance and canonical completion — 2026-10-17 (Asia/Bangkok)

**Canonical state: DONE.** The human explicitly accepted the reviewed GOV-RB-001
scope and authorized this completion recording:

> Tôi chấp nhận GOV-RB-001 và GOV-TYP-001 theo các review PASS hiện tại. Ghi nhận human acceptance và chuyển hai task sang DONE nếu contract cho phép. Không stage, commit hay push.

Acceptance is bound to [gov-rb-001-2026-10-17-r02](../reviews/governance-GOV-RB-001/gov-rb-001-2026-10-17-r02.md),
verdict **PASS**, aggregate subject SHA-256
`a2f144aed1253f8ef16baf6738ea7cb70de486a9077423a1a4849275c46312c3`.
Pre-edit comparison matched all 35 reviewed subject hashes/sizes to current bytes.
The retained v2 archive preserves that snapshot across these authorized evidence edits.
The re-review closes GOVRB-R01 for the remediated snapshot; the predecessor FAIL
and every existing record/archive remain immutable.

Completion follows this plan's Milestones and acceptance criteria and the task
execution contract: implementation and bounded preservation/recovery evidence,
fresh standard-runner PASS (human-reported), independent PASS with no remaining
findings, explicit human acceptance and authorized canonical recording are present.
The human-reported runner provenance limitations and three focused platform skips
remain as disclosed in r02; no new runner, mypy or DB execution is claimed.

- [x] Implementation and GOVRB-R01 remediation delivered and verified within the recorded scope.
- [x] Independent re-review PASS and durable review recording finalized.
- [x] Human acceptance received and canonical DONE recorded.

This section supersedes earlier pending/blocker handoffs for GOV-RB-001 only;
those dated entries remain historical evidence. AUD-03 FAIL/PUB002-R01, other
publication tasks and product checkpoint state are unchanged. Git recording is
pending and separately unauthorized; no stage, commit or push. SECURITY HOLD ACTIVE.
Next action for this task: none required for completion; any Git operation needs
separate explicit authority.

## Authorization, state and next operation

Current handoff, recorded 2026-10-17: **GOVRB-R01 REMEDIATION IMPLEMENTED;
fresh standard runner PASS (human-reported); INDEPENDENT RE-REVIEW PENDING**.
The [post-remediation runner evidence](#fresh-standard-runner-after-govrb-r01-human-reported--2026-10-17)
supersedes the missing fresh-runner blocker for the reported current working tree.
Remediation was authorized by “Sửa theo review.” The immutable
[independent FAIL](../reviews/governance-GOV-RB-001/gov-rb-001-2026-10-17-r01.md)
owns the finding; [remediation evidence](#govrb-r01-remediation--2026-10-17)
tracks this bounded repair. The pre-remediation runner PASS remains historical;
the new report is recorded separately without inferred step counts. Independent re-review,
human acceptance and canonical completion remain pending; this is not DONE.
The original planning grant and dated execution evidence below are historical.

Direct human planning/recording instruction:

> Ghi diagnosis này thành một task execution-ready để khắc phục systemic REVIEW_BINDING cho mọi review tương lai. Không sửa implementation, không làm mất thay đổi hiện tại, không sửa FAIL record.

This grant permits this specification and additive discovery pointers in
`docs/current.md` and `docs/plans/publication-remediation-tasks.md` only. It does
not authorize implementing the proposed convention, checker, capture tool, tests
or snapshot recovery. No review record, source/test implementation or existing
evidence body may be changed. No staging, commit, push or publication follows.

Planning-time task state: **PENDING; specification complete; implementation NOT STARTED**.
The later authorized execution and current state are recorded in
[the implementation handoff](#implementation-handoff--2026-10-16).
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

## Implementation handoff — 2026-10-16

### Authority and current state

Direct human instruction **“Làm GOV-RB-001.”**, followed by **“Tiếp tục phần đang làm.”**,
authorizes milestones 1–3 and their bounded offline checks under this complete
specification. All eight readiness elements were resolved before implementation.
This supersedes the planning-only next-operation description, not its exclusions.
Current state: **IMPLEMENTED; full verification BLOCKED**. Independent review,
recording, human acceptance and completion remain pending. No full VERIFIED,
READY_FOR_REVIEW, approval or DONE is claimed. SECURITY HOLD remains ACTIVE.

Baseline: main / `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`, empty index,
13 modified tracked files and three untracked files (including this plan).
The derived current-stage no-implementation summary is stale; canonical plans
and observed Git state governed execution. No derived state was refreshed.

### Progress and delivered behavior

- [x] Create/read back an exclusive persistent preservation capture before edits:
  [inventory](../review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z/inventory.json),
  152 inventory entries and 16 complete changed/untracked byte copies. Inventory
  SHA-256: `4c85eab59876746cdf5e0693addc72ee445a636758d65076f03c7164b49016a4`.
  Raw index-entry fingerprint remains the planning baseline recorded above.
- [x] Reproduce the sole AUD-03 REVIEW_BINDING failure. The eight other records
  resolved to committed historical snapshots; no currently live-matchable
  uncommitted review needed retention before convention-document edits.
- [x] Implement strict v2 parsing, mandatory archives, archive validation even on
  live/history matches, generic raw-byte builder, exclusive atomic capture CLI,
  rechecks/read-back, no-overwrite/idempotence and additive archived output.
  Earlier v1/legacy formats, local ancestor requirement and warnings remain.
- [x] Update review storage, review contract and review loop together for all future
  recordings, finalization, interrupted recording and explicit recovery authority.
- [x] Recover AUD-03 using the generic builder/publisher with reconstruction
  provenance. The [reproducible recovery helper](../review-snapshot-recovery/GOV-RB-001/reconstruct_aud03.py)
  reads only preservation inputs, removes the specified additions in memory,
  requires diagnosis-time hashes, then verifies all five original hash/size pairs.
  It never restores worktree subjects or modifies the review.
- [x] Retain [the archive](../review-snapshots/publication-PUB-002/aud03-pub002-2026-10-16-r01.json),
  raw SHA-256 `9c3dc6b26d75fc2c3df697f3763a3d1abeb733d44df72f54a6ebf8aa5b24d1ba`.
  A second recovery run returned no-write success (`created=False`). The immutable
  record fingerprint remains `2c505f7a189fa387dd1e3ebdd7cbc9c1bf6659ca12f9ca74bc071c3f2f282039`.
- [ ] Full verification, independent review, separate recording, human acceptance
  and authorized completion; none inferred from the tooling results.

### Surprises & Discoveries and decisions

The default pytest temp root was not writable in this sandbox. The initial run
ended with 102 setup errors before test bodies; an isolated `-x` diagnostic
confirmed the temp-root cause. New exclusive workspace-local pytest base directories
under ignored `.pytest_cache/` allowed isolated fixtures without touching canonical
Git. No dependency, environment-secret, DB or security setting was changed.

The first working test run found Windows hard-link publication denied (85 PASS,
1 SKIPPED, 1 FAIL). Use Windows same-directory rename, which refuses an existing
destination, and POSIX exclusive hard-link publication. Both paths publish only a
complete flushed artifact; unsupported filesystems fail closed. This is a bounded
implementation choice within the specified atomic/no-overwrite contract.

Recovery initially stopped safely on an assumed CRLF marker; inspection established
that the actual documents are LF. A helper-edit attempt also hit Python's default
cp1252 decoding and was retried with explicit UTF-8. Both failed before archive
publication; no protected bytes were edited. The successful recipe uses actual
raw LF separators and validates every intermediate/original hash.

Repeated publication preserves the original provenance/timestamp. A newly proposed
artifact with conflicting provenance method/source is rejected; a new observation
time alone does not replace already valid identical evidence. Capture's provenance
points to the record's human report for actual recording authority.

### Executed verification and remaining gates

- Initial `python scripts/check_agent_state.py`: FAIL / exit 1, only AUD-03
  REVIEW_BINDING; eight historical snapshots valid, one LEGACY_FORMAT and four
  SUPPLEMENTAL_PATCH warnings. No derived-state reliance followed this failure.
- Focused pytest with workspace base directory: **104 PASS, 3 SKIPPED**, exit 0,
  110.12s, covering existing checker tests plus snapshot lifecycle tests. Command:
  `.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider
  --basetemp=.pytest_cache/gov-rb-001-final tests/unit/test_agent_state.py
  tests/unit/test_review_snapshot.py`.
- Three skips are actual platform inability to create a subject symlink, archive
  symlink and archive junction. Simulated symlink/junction rejection tests pass;
  real link/junction creation remains a platform verification limit.
- After the final provenance-conflict tightening, rerun the affected snapshot
  tests and static checks; final results are appended below.
- `python -B docs/review-snapshot-recovery/GOV-RB-001/reconstruct_aud03.py`:
  PASS / exit 0 on creation and a repeat no-write run; all five payloads match.
- `python -B scripts/check_agent_state.py --json`: PASS / exit 0 after recovery
  and convention edits: nine valid snapshots (eight historical, one archived),
  same five warnings, output schema version 1. AUD-03 remains FAIL and PUB002-R01
  remains open. This validates evidence integrity, not the repaired product task.
- Full Windows PowerShell 5.1 `& .\scripts\verify.ps1`, mypy and DB-dependent
  verification: **SKIPPED / BLOCKED**, not invoked. This plan explicitly requires
  renewed exact mypy/runner authority and approved development/test DB resource
  scope before that runner; neither grant is present. The exhausted S1 retry was
  not renewed. Snapshot tests do not establish PostgreSQL or full-suite results.

### Outcomes & Retrospective and next action

The candidate retains uncommitted review evidence across later shared-document
changes, validates corrupt artifacts before fallback, and repairs the original
AUD-03 retention gap without changing its verdict or current AUD-02/AUD-03 work.
New records must use v2; the documented absence of an adoption inventory remains
an explicit limit enforced by independent recording review. Preservation files
contain current pre-implementation work, not newly reviewed/approved subjects.

Next: independent review of the bounded governance candidate and recovery, with
full verification still blocked on the exact runner/mypy/DB grants above. Review
recording and human acceptance are separate. No canonical product/publication
state was advanced; all changes remain unstaged and no commit/push was performed.

### Final candidate checks — 2026-10-16

- After provenance-conflict tightening, affected snapshot tests: **19 PASS,
  2 SKIPPED**, exit 0, 92.43s, with the same real junction/archive-symlink
  platform limits. Command uses the focused pytest arguments above with
  `--basetemp=.pytest_cache/gov-rb-001-publish-final tests/unit/test_review_snapshot.py`.
  The earlier 104/3 run covers the unchanged checker and existing regressions;
  this rerun covers the final capture semantics. Final formatting preserves behavior.
- Final Ruff lint and format checks: PASS / exit 0, `All checks passed!` and
  `5 files already formatted`. Both use the specified `scripts`, existing checker
  tests and new snapshot tests, plus the explicit one-time recovery helper path.
  Intermediate style findings were fixed only in new/in-scope tooling/test files.
- Preservation comparison: PASS / exit 0. All **146 baseline files outside the
  six authorized existing-file changes** match raw hash/size; all 16 persistent
  copies match inventory. Removing only the new current-handoff block reproduces
  its complete baseline bytes. HEAD, branch, raw index entries, immutable FAIL
  record and published archive retain their recorded fingerprints. The publication
  board/ExecPlan and all AUD-02/AUD-03 source/tests remain byte-identical to preflight.
- Offline documentation QA: PASS / exit 0 for UTF-8, final newline, fence pairing
  and all 75 local link targets across the five changed Markdown documents.
- `git diff --check` and `git diff --cached --check`: PASS / exit 0; index remains
  empty. No stage/commit, branch/worktree or remote operation was performed.
- Final checker text and JSON subprocesses both PASS / exit 0 after handoff
  updates: nine snapshots, unchanged five warnings. A before/after raw-byte
  inventory of **175 tracked/untracked files** and raw index entries is identical;
  these real checker invocations performed no repository writes. This final
  evidence append changes only the unreviewed GOV-RB-001 plan.

### Mypy verification attempt — 2026-10-16

Direct human authorization:

> Cho phép một lượt mypy mới cho toàn phạm vi `src migrations tests` theo verification của GOV-RB-001. Không chạy standard runner, không kết nối DB và không thay đổi dữ liệu.

This is one new GOV-RB-001 mypy invocation only; it does not renew the historical
S1 retry, authorize the standard runner or grant database access. Read-only Git
preflight confirmed main / `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`, unchanged
dirty scopes and an empty index. The existing runner specifies the invocation
`uv run --no-sync mypy src migrations tests`.

Executed that exact command **once** using the installed uv/existing environment,
with process-local `UV_CACHE_DIR` under ignored
`.pytest_cache/gov-rb-001-uv-cache`. No dependencies were synchronized or installed.

Result: **FAIL / exit 1 before type checking**. The entry point failed to import
mypy: `ImportError: DLL load failed while importing mypy: An Application Control
policy has blocked this file.` There are no mypy diagnostics or typing PASS/FAIL
conclusions for the requested source scope. This is an execution-policy blocker;
it is not the previously recorded mypy INTERNAL ERROR or proof of its resolution.

The single-invocation grant is **spent**. No second invocation, standard runner,
DB connection, data mutation, security-policy change or code fix was attempted.
Only this execution evidence and the additive current handoff were updated.
State remains **IMPLEMENTED; full verification BLOCKED**. The next mypy attempt
requires a permitted execution context and a new explicit bounded invocation
grant. Existing runner/DB gates, real symlink/junction limitations and independent
review/recording/human acceptance remain outstanding; no task closure follows.

### Canonical mypy follow-up and baseline handoff — 2026-10-16

Direct human evidence and recording instruction:

> Canonical mypy ngoài sandbox vừa chạy lại: 37 errors trong 3 file, tất cả là baseline tại HEAD; không còn diagnostic của GOV-RB-001.
>
> Ghi nhận evidence này cho GOV-RB-001 và tạo một task execution-ready riêng để khôi phục canonical mypy gate, đồng thời bảo toàn toàn bộ AUD-02/AUD-03/GOV-RB-001 hiện tại. Chưa triển khai, không chạy thêm verification.

Evidence provenance: **human-reported canonical run outside the sandbox**, after
the bounded GOV-RB-001 test fixes. The reported command is the existing canonical
`uv run --no-sync mypy src migrations tests`; result is **FAIL: 37 errors in three
files; no GOV-RB-001 diagnostics**. The latest raw output, numeric exit code and
exact execution-time snapshot hashes were not supplied. This is recorded human
evidence, not an agent-executed rerun or a newly captured immutable review binding.

The earlier 39-diagnostic analysis mapped 30 guard errors, six agent-state errors
and one artifact-reference error to HEAD `d6733f4`; zero were caused by other
tasks' dirty changes. The two GOV-RB-001 errors were confined to the new snapshot
test. The guard file's AUD-02 formatting was AST-identical to HEAD; the other two
baseline tests and artifact-store implementation were unchanged. The latest
report is consistent with removing only the two GOV-RB-001 diagnostics.

Previously authorized bounded fixes, now recorded retrospectively:

- Changed the new test's helper import to `from test_agent_state import (...)`
  to resolve duplicate module identity without changing package layout/config.
- Added `item: dict[str, str | int]` and `raw: bytes` in
  `tests/unit/test_review_snapshot.py`, exactly the two diagnosed typing points.
- The latest agent-executed scoped pytest after those two annotations returned
  **104 passed, 3 skipped; exit 0; 114.89s**. Command:
  `.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-rb-001-two-annotations-20261016 tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py`.
  Skips: real test symlink, archive junction and archive symlink creation denied
  by the platform. Ruff `check --no-cache` and `format --check --no-cache` on those
  two test files both passed, exit 0. Before/after byte comparison established
  exactly the two annotation changes, with other inventoried files/index intact.
  These are prior executions, not checks run by this recording operation.

Current conclusion: **GOV-RB-001 typing diagnostics resolved in the reported
canonical run; global canonical mypy gate FAIL on 37 baseline errors**. This
supersedes the earlier missing-grant/import-failure descriptions only as the
latest typing evidence. It does not establish sandbox policy resolution or full
repository PASS. State remains **IMPLEMENTED; full verification BLOCKED**.

The separate [GOV-TYP-001 plan](canonical-mypy-baseline.md) owns the three-file
baseline repair, preservation requirements, verification route and completion
gates. It is specification-complete, PENDING and not authorized for implementation
by this recording instruction. Future mypy invocations require new bounded
authority. Runner/DB and platform evidence, independent review/recording, human
acceptance and Git gates remain open; PUB002-R01 and the AUD-03 FAIL remain intact.

This turn adds this evidence, a new task plan and an additive current handoff
only. No implementation or verification is executed, including checker/doc QA.
Existing AUD-02/AUD-03/GOV-RB-001 implementation and historical evidence are
preserved. SECURITY HOLD remains ACTIVE.

### GOV-TYP-001 implementation dependency update — 2026-10-16

The human's “Làm GOV-TYP-001.” and continuation instruction authorize the separate
baseline test repair/local checks. The [GOV-TYP-001 handoff](canonical-mypy-baseline.md#implementation-handoff--2026-10-16-asiabangkok)
records the three-file repair and its task-only diff, without modifying this
task's tooling, snapshot regression test, recovery bytes or immutable records.
The same four-file regression scope passed **331 tests, 3 platform skips, exit 0**
with a new repository-local temp directory (111.27s), after default sandbox temp
setup failed. Ruff lint/format passed. This is fresh affected-test evidence;
canonical mypy was not invoked because its new bounded grant is still missing.

GOV-RB-001 remains **IMPLEMENTED; full verification BLOCKED**. The historical
human-reported zero GOV-RB-001 diagnostics is retained; it is not a new canonical
PASS. No runner/DB or real symlink/junction evidence, independent review, human
acceptance, task closure or Git authorization is inferred. AUD-03's FAIL and
PUB002-R01 remain open. SECURITY HOLD ACTIVE.

### Standard runner evidence (human-reported) — 2026-10-16

The human explicitly authorized recording the following standard-runner results
for GOV-RB-001 and updating its handoff to **INDEPENDENT REVIEW PENDING**, excluding
any verification execution, implementation changes, DONE transition or commit/push.

**Provenance: human-reported.** The human identifies the tested candidate as the
current working tree and reports execution outside the sandbox using a child
PowerShell with **ExecutionPolicy Bypass at process scope only**. This is not an
agent-executed run. The report does not establish a persistent policy change,
resolution of the sandbox Application Control failure, or future execution/DB
authority. No such changes or permissions are inferred.

| Reported standard-runner step | Human-reported result |
| --- | --- |
| Ruff lint/format | PASS |
| mypy src migrations tests | PASS; 92 source files |
| Alembic heads/current/check | PASS; revision b62f4e9a730c |
| Full pytest suite | 857 passed, **3 skipped** |
| git diff --check | PASS |
| git diff --cached --check | PASS |
| Overall | PASS; exit 0 |

The latest raw runner log, exact invocation arguments, DB target, execution time
and run-time file manifest/hashes were not supplied in this report. Do not invent
them, infer migration execution or bind the result to an unobserved immutable
snapshot. Alembic results establish only the reported checks/revision.

**Skip disclosure:** three tests were skipped in the reported full suite; they
are not passing tests. Their names/reasons were not included in this latest
summary. Earlier agent-executed scoped evidence identified inability to create
a test symlink, an archive junction and an archive symlink. That earlier detail
remains historical context, not confirmation that the latest runner's three
skips are identical. No new real symlink/junction coverage is established here.
The plan permits actual platform-inability skips with the limitation disclosed;
the independent reviewer must assess the latest skip details and scope.

Current state: **IMPLEMENTED; standard runner Overall PASS (human-reported);
INDEPENDENT REVIEW PENDING**. The reported PASS supersedes the earlier canonical
mypy and full-runner blocker descriptions for this reported candidate. It does
not supply an independent verdict, waive skip assessment, accept the task or
close any review finding. The next operation is a fresh independent review of
GOV-RB-001's generalized retention lifecycle, safe AUD-03 recovery, actual diff,
preservation evidence and verification provenance/limits, including snapshot
identity and all three skips. A reviewer must be distinct from the implementer.

**AUD-03's immutable FAIL and PUB002-R01 remain open.** Only the required
independent review/closure process can change their disposition; runner PASS
does not close them automatically. Review-record authoring, human acceptance,
canonical completion and Git operations remain separate. SECURITY HOLD ACTIVE.

This evidence-recording operation updates only this plan and the additive
`docs/current.md` handoff. No verification (including checker or document QA),
implementation edit, review-record rewrite, task-to-DONE transition, commit or
push is performed. Earlier evidence and concurrent task work are preserved.

### GOVRB-R01 remediation — 2026-10-17

Direct human instruction: **“Sửa theo review.”** Resolved via the current GOV-RB-001
context and immutable `gov-rb-001-2026-10-17-r01` FAIL record to its sole
MAJOR / BLOCKING finding **GOVRB-R01**. The review-loop remediation grant covers
this fix, affected offline verification and bounded evidence/handoff updates.
It does not renew the exact canonical mypy/full-runner/DB execution grants.

Preflight: HEAD `d6733f42456e218a2ef92ae0b1a8d8aa12e0d395`, index unstaged,
mixed AUD-02/AUD-03/GOV-TYP-001/GOV-RB-001 work preserved. Fresh governance checker
PASS / exit 0: 11 snapshots, one legacy and four supplemental-patch warnings.
The GOV-RB-001 FAIL record has a valid retained archive before subject changes.
A pre-edit inventory covers 180 tracked/untracked files plus the raw index.

Bounded subjects: `scripts/check_agent_state.py`,
`tests/unit/test_review_snapshot.py`, this plan and an additive current handoff.
All other existing files, review records, archives, recovery copies and the index
are protected. No public storage schema, resource limit or production behavior
changes are intended.

Remediation design: classify bounded-reader size failures separately from other
invalid evidence. Catch that specific failure only while trying live/history
subject candidates, so the resolver can continue to a whole matching historical
snapshot or a prevalidated archive. Archive/record validation remains outside
those catches. Over-limit reviewed manifests, malformed/corrupt/over-limit
archives, unsafe paths and unrelated/invalid bases must remain fail-closed.

Progress: the bounded-reader exception `ReadLimitExceeded` now distinguishes
allocation-limit failures. The resolver catches it only when examining live or
historical subject candidates. Retained archive/record reads still propagate it
as InvalidEvidence before fallback; reviewed manifest and payload limits remain
unchanged. Capture can skip oversized live drift and retain a whole matching
historical snapshot without changing capture's implementation.

Six new regression cases cover oversized live/stat, growth after stat, reachable
oversized Git history, capture from matching history, and strict archive/record
read limits. Tests forbid opening oversized live candidates or loading oversized
Git blobs, assert the growth read uses only limit + 1 bytes, exercise the real
checker PASS route, and compare synthetic repository bytes before/after resolution.
Existing corrupt-archive, malformed manifest, unsafe-path and invalid-base cases
remain in the affected suite.

Executed verification:

- Before the fix, the new cases reproduced **4 failed, 2 passed, 21 deselected**,
  exit 1, 16.17s. Command:
  `.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-rb-r01-before-20261017 tests/unit/test_review_snapshot.py -k 'oversized_candidates or oversized_live_candidate or oversized_retained_evidence'`.
  The four failures are the three candidate-fallback cases and capture from
  history; all fail on the reviewed size exception before fallback.
- After the checker fix, the affected suite returned **110 passed, 3 skipped**,
  exit 0, 144.26s:
  `.venv/Scripts/python.exe -B -m pytest -q -rs --tb=short -p no:cacheprovider --basetemp=.pytest_cache/gov-rb-r01-after-20261017 tests/unit/test_agent_state.py tests/unit/test_review_snapshot.py`.
  The terminal session handle was lost at the user interruption; its completed
  exit/output was recovered from this chat's command history, not guessed.
- A final test-double signature adjustment accepts `int | None` with a
  positional-only parameter to match the installed BytesIO type contract. The
  six affected regressions were rerun on that final test file: **6 passed,
  21 deselected**, exit 0, 16.86s, using the same `-k` filter and
  `--basetemp=.pytest_cache/gov-rb-r01-final-20261017`. No checker change followed
  the 110-test run; the signature-only test edit is covered by this focused rerun.
- Final Ruff lint and format checks: PASS, exit 0 each; `All checks passed!`,
  `5 files already formatted`. Commands use `.venv/Scripts/ruff.exe check --no-cache`
  and `format --check --no-cache` over `scripts`, both governance test files and
  `docs/review-snapshot-recovery/GOV-RB-001/reconstruct_aud03.py`.

Actual platform skips remain public: `test_agent_state.py:252` cannot create a
test symlink; `test_review_snapshot.py:483` cannot create a junction;
`test_review_snapshot.py:626` cannot create an archive symlink. No real platform
coverage is inferred from their simulated counterparts.

Status: **REMEDIATION IMPLEMENTED; INDEPENDENT RE-REVIEW PENDING**. Canonical mypy,
standard runner and DB checks are **SKIPPED / not invoked**: the exact new grants
and DB resource scope are absent. The earlier human-reported runner PASS covers
the pre-remediation candidate only; fresh full verification remains BLOCKED.
Independent re-review must confirm closure; the old FAIL and GOVRB-R01 remain
open until that review. AUD-03 FAIL/PUB002-R01 remain open. No review record is
rewritten, no task is DONE, and no stage/commit/push occurs. SECURITY HOLD ACTIVE.

Final governance/preservation evidence for this remediation:

- `.venv/Scripts/python.exe -B scripts/check_agent_state.py` and the same command
  with `--json`: **PASS / exit 0** each, 11 snapshots (8 historical, 3 archived),
  unchanged 1 LEGACY_FORMAT + 4 SUPPLEMENTAL_PATCH warnings. The GOV-RB-001 FAIL
  now resolves through its unchanged archive after authorized subject edits;
  its archive SHA-256 remains
  `7266f420c55067afdee306d8f249c37026ec9f3703b767faa6f02a0c40baed95`.
- Preservation comparison covers 180 ordinary tracked/untracked files: only
  the four authorized subject/evidence paths changed. After interruption, the
  comparison used 168 retained pre-edit hashes, HEAD bytes for ten paths observed
  clean at preflight, the immutable AUD-03 binding for its untracked test, and the
  GOV-RB-001 retained snapshot for the changed snapshot test. The two Python
  task-only diffs were inspected against the reviewed archive. All 176 paths
  outside this remediation are preserved, including every review, archive,
  recovery copy and AUD-02/AUD-03/GOV-TYP-001 subject. HEAD and logical index
  entries retain their preflight identities; index-entry SHA-256 remains
  `9c883cee09359de2f516159ef00191bb5bb41fc098caf7e9921181fbe2d6ff48`.
- A separate before/after 180-file comparison around final checker execution
  found no repository-file or index-entry changes. UTF-8/newline/fence/local-link
  QA for the two changed documents passed. Both `git diff --check` and
  `git diff --cached --check` passed, exit 0. This final evidence append changes
  only the unreviewed plan/handoff; it is not a new independent verdict.
- Final checker SHA-256:
  `17dcf6b53e78a3db31cfb05468727a373e83ed8766b8b775f8b4be54f42346d5`.
  Final snapshot-test SHA-256:
  `fa06b16565913c6d17f8b8f022d86b98c4ddcb4b8e57245da3edf4b3c7913816`.

Outcome and next action: the reproduced oversized-candidate defect is repaired
with bounded reads and unchanged strict evidence validation. Obtain separately
authorized fresh canonical verification and independent re-review; the implementer
does not mark GOVRB-R01 closed or replace the existing FAIL.

### Fresh standard runner after GOVRB-R01 (human-reported) — 2026-10-17

Direct human evidence and recording instruction:

> Fresh standard runner sau remediation GOVRB-R01 đã PASS trên working tree hiện tại. Ghi nhận evidence này và dừng ở INDEPENDENT RE-REVIEW PENDING. Không chạy thêm verification.

**Provenance: human-reported.** The human reports a fresh standard-runner
**PASS on the current working tree after GOVRB-R01 remediation**. This is a new
post-remediation result, distinct from the earlier human-reported runner result
for the pre-remediation candidate. No agent-executed rerun is claimed.

This latest report supplies no raw log, per-step results, test/file counts,
skip identities/counts, numeric exit code, exact invocation/environment/DB target,
run time or immutable run-time snapshot manifest. Do not carry forward the earlier
857 passed / 3 skipped, 92 files, Alembic revision, exit 0 or process-policy details
as observations of this new run. The fresh focused-suite three symlink/junction
skips documented above remain public coverage limitations; this summary does not
establish their status in the fresh runner or new real-filesystem coverage.

Current state: **GOVRB-R01 REMEDIATION IMPLEMENTED; fresh standard runner PASS
(human-reported); INDEPENDENT RE-REVIEW PENDING**. The previous fresh-runner
verification blocker is superseded for the human-reported current candidate.
Next operation: a fresh independent reviewer assesses the remediated diff,
GOVRB-R01 regressions, retained strict validation and verification provenance,
scope/skip limitations and candidate identity. The implementer does not issue
an independent verdict or close the finding from this PASS report.

The original GOV-RB-001 FAIL/GOVRB-R01 and AUD-03 FAIL/PUB002-R01 remain open
pending their respective independent closure processes. Human acceptance,
canonical completion, review recording and Git authority remain separate;
GOV-RB-001 is not DONE. SECURITY HOLD remains ACTIVE.

This recording changes only this plan's current evidence pointer, this additive
entry and the current handoff. No further verification (including checker/doc QA),
implementation change, archive/review rewrite, commit or push is performed.
