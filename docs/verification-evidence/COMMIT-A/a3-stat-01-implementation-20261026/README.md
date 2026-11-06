# A3-STAT-01 implementation evidence — 2026-10-26

**READY_FOR_REVIEW. Independent implementation review and human pin acceptance
are pending. COMMIT-A remains BLOCKED at its original A3; SECURITY HOLD ACTIVE.**

Authority and requirements: [adopted amendment and implementation grant](../../../plans/commit-a-a3-stat-cache-amendment.md#authorized-adapter-implementation--2026-10-26-asiabangkok).
This package records adapter implementation and synthetic verification only.
No COMMIT-A retry, canonical stage/unstage/commit/push, branch/worktree change,
database connection, dependency installation or publication occurred.

## Review candidate pins

[pins.json](pins.json) contains the complete identities and dependency pins.
These are review candidates, not accepted execution pins.

| Subject | SHA-256 |
| --- | --- |
| `scripts/prepare_commit_a_admission.py` | `ba2e995a426a441bf70efe1dea3b585431e4ca322a39d960dc065e913edf64b7` |
| `tests/unit/test_commit_a_admission.py` | `9198b5485ae633c354bae0773e64286d93081831beb4fc9be0577af0c95e8fe8` |
| Raw evidence archive | `5168280264fba6121658bb45c2b736cc4565a2366d5baf41b5fc4df675d91595` |

Both original transport files remain byte-identical to their adopted SHA-256
pins. The CLI retains the original production HEAD/tree/index identities,
194-file inventory and 65-path delta. The independent synthetic subject has
194 files and 193 additions against its own parent; it supplies no COMMIT-A
execution evidence or replacement frozen pin.

## Executed verification

[matrix.json](matrix.json) maps the final 52 unique test cases to their JUnit
reports and all eight adopted matrix categories. Every final `bound-*` command
records exactly the two subject hashes above. No adapter test was skipped.

| Check | Observed result |
| --- | --- |
| Complete adapter matrix | PASS / 0; 52 cases, zero skips, all eight categories |
| Real Windows compatibility | PASS / 0; refresh, strict I0/I1 proof, M1 helper preflight, outer guards |
| Frozen worktree gate in synthetic root | Native/policy 0; raw 0, zero findings; I1 unchanged |
| Frozen cached gate in synthetic root | Native/policy 0; raw FAIL / 2, exactly 58 eligible findings; I1 unchanged |
| Prior-command proof completeness | PASS; missing artifacts/wrong chain reject; complete successful history still admits the next guarded command |
| Ruff repository lint / format | PASS / 0; 111 files formatted |
| Strict mypy on adapter/tests | PASS / 0; two files |
| Standard runner, PowerShell 5.1.26100.9711 | Overall FAIL / 2; DB target authority absent; all non-DB rows PASS |
| Existing offline unit/contract/architecture regression | PASS / 0; 921 passed, 5 platform skips initially |
| Targeted actual junctions outside sandbox | PASS / 0; 3 passed, including the two initially skipped regression junctions |

The three remaining regression skips are actual-symlink capability limits:

- `tests/unit/test_agent_state.py::test_symlink_escape` — platform does not permit test symlink creation.
- `tests/unit/test_git_whitespace.py::test_worktree_symlink_and_directory_rejected` — actual symlink creation unavailable.
- `tests/unit/test_review_snapshot.py::test_actual_archive_symlink_rejected` — platform cannot create archive symlink.

The standard runner was invoked with `& .\scripts\verify.ps1` in a child
Windows PowerShell 5.1 process using process-local RemoteSigned, with explicit
native exit propagation. No persistent policy changed. Ruff lint/format, full
`mypy src migrations tests`, Alembic heads and both whitespace policy rows PASS.
Database safety FAIL / 2 intentionally prevented Alembic current, migration
agreement, full pytest and Alembic metadata. No DB connection was attempted.
This is partial live-worktree runner evidence, not a full verification PASS or
the frozen COMMIT-A A4 run. The destructive migration roundtrip was not run.

## Retained raw evidence and provenance

[raw-evidence.tar.gz](raw-evidence.tar.gz) retains 417 ordinary-file payloads.
[inventory.json](inventory.json) lists their exact byte counts and SHA-256;
[SHA256SUMS.txt](SHA256SUMS.txt) binds the outer package files.

- `checks/bound-*.command.json`, stdout/stderr and JUnit: final exact commands,
  UTC times, exits, source pins and complete matrix results.
- `synthetic-windows-admission/`: complete I0/I1, timestamps/offset proof,
  M0/M1, preparation/source baseline, hashed chain, helper runtime inventory,
  and native pre/post guard outputs for both unchanged frozen gates.
- `synthetic-counterexamples/`: complete native-failure and provenance
  artifacts, including preserved exits 1/2/7 and failed guard results.
- `checks/baseline.json`, `index.before`, `preservation-interim.json`: initial
  canonical file/Git baseline and observed preservation check.
- `tested-source/`: exact final adapter/tests. Earlier exact tested source
  versions and their failed fixture checks remain under `checks/`.

The final synthetic chain SHA-256 is
`21d5337ca05095a03fe5b28d2ea4b34e04274ddc9410682bda2d6d5130f9e822`.
M0/H0, M1/H1, raw pair hashes and all observed helper/runtime/Git binary hashes
are retained; the frozen materializer identity continues to describe M0.

Preliminary failures are retained without changing their outcomes: default
temp/cache restrictions, script-loading policy, a concurrent live handoff edit,
sandbox junction denial, a 59-finding fixture corrected to 58, and test handling
of read-only packs/missing-file OSError. The final complete matrix reran on one
final adapter/test revision after these fixes and the history-completeness guard.
The index mask, TREE rules and original frozen tools were not relaxed.

Final preservation/handoff QA is recorded in [qa.json](qa.json), separately from
the immutable raw execution archive. The initial 23,202-file baseline is retained;
only the authorized plan/current handoffs change among original files. Canonical
HEAD, raw index bytes, logical entries and staged patch remain unchanged.

## Handoff

Review parser bounds, write isolation, complete manifest/command provenance and
the negative matrix independently against the pinned source bytes. Human
acceptance of the implementation and execution pins is still required, followed
by a separate fresh COMMIT-A resource/attempt grant. Endpoint equality does not
prove absence of transient A-to-B-to-A changes or establish authorship; isolated
owned roots with no concurrent writer remain a required operating assumption.
