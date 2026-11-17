# ExecPlan — WP-4.2B-03 ArtifactStore S3

## Human Adoption — 2026-11-08

The [maintainer decision](checkpoint-4.2b-tasks.md#wp-42b-03-s3-human-adoption--2026-11-08)
accepts [Antigravity review wp-4.2b-03-plan-2026-11-08-r02](../reviews/WP-4.2B-03/wp-4.2b-03-plan-2026-11-08-r02.md),
**PASS WITH NON-BLOCKING NOTES**, and NOTE-PLAN-01–04 for the
[exact six archived subjects](../review-snapshots/WP-4.2B-03/wp-4.2b-03-plan-2026-11-08-r02.json).
It adopts this Category L plan, the Work Package Spec and the
[canonical M3-005 mapping](checkpoint-4.2b-tasks.md#m3-005--artifactstore-private-linux-native-primitives-s3).
M3-005 is **TODO**, unselected, with M3-004 as its sole direct predecessor.
The planning text below and the byte-preserved Spec describe the reviewed
baseline. This adoption section controls current plan status.

The adopted notes limit the disposable fixture to component evidence
(NOTE-PLAN-01), keep implementation DoR **INCOMPLETE** (NOTE-PLAN-02),
confirm the DB-independent `tests/native/` layout (NOTE-PLAN-03) and retain
C3-01–C3-10 fail-closed and no-retry obligations (NOTE-PLAN-04).
Independent Plan Review and Human Adoption are complete for planning.
The next operational gate is separate implementation/native authority and
P1 admission. Gates B/C NOT SATISFIED. Product M3 NOT APPROVED.
SECURITY HOLD ACTIVE.

### Next-grant checklist

| Missing input | Required scope before implementation admission |
| --- | --- |
| Exact ABI and build | Identify one maintained Linux OS/kernel release and architecture, libc version/build and wrapper or syscall entry path, Python 3.12 and locked tool build. Provide reviewed headers, signatures, structure sizes/offsets/alignment, integer and return widths, flags, errno rules and required feature/mask support for C3. |
| Disposable native Linux/local ext4 fixture | Identify the accountable owner, exact native host, disposable fixture root, mount namespace and local ext4 mapping. Declare isolation and stability away from the configured application root, production storage and DB. Specify lifetime, path boundaries, file/directory/byte/concurrency/time budgets and teardown or preservation on failure. |
| Execution grants | Explicitly authorize the three S3 source/test paths and scoped offline checks. Separately authorize exact native commands and fixture operations on the named target, including permitted reads, writes, sync, rename and bounded cleanup where applicable. Category H probes or environment changes need separate exact authorization. |
| P1 admission | After grants, reconcile the adopted plan, all eight DoR elements, named build and target, satisfied S2 dependency and Governance. Admit one M3-005 lane only with the adopted verification and Independent Implementation Review stop. |

### Adoption verification

Preflight verified the r02 record and archive pins, all six exact live
planning files, NOTE-PLAN-01–04 and the ordered recording receipts before
any adoption overlays. The adoption changes the taskboard and four handoff
documents. The Spec, reviews, archives and historical Draft QA evidence
remain byte-pinned. The [current handoff](../current.md#wp-42b-03--s3-plan-adopted--2026-11-08)
routes to this checklist. Local Governance and byte-preservation receipts
are retained in the private `.tmp/wp03-review-recording-20261108/adoption/`
journal.

2026-11-08 (Asia/Bangkok). **Category L. Planning subject for Independent Plan
Review.** Read the [Work Package Spec](../work-packages/product-4.2b/WP-4.2B-03.md),
[proposed M3-005 mapping and grant](checkpoint-4.2b-tasks.md#wp-42b-03-s3-planning-only--2026-11-08),
[accepted M3-001 decomposition](checkpoint-4.2b.md#d-ordered-m3-work-breakdown-and-dependency-graph)
and [Continuous Execution Governance](../agent/continuous_execution.md#p1--work-package--phase-admission-and-stop-boundary).

## Objective

Specify the smallest private ABI and descriptor ownership surface that S4–S7
can later consume under their own gates. Prove native mechanics in disposable
component fixtures, keeping the accepted D1–D4/Q1 contracts and the synthetic
S2 boundary intact.

## Baseline and integrity

Planning preflight on `main` at `ed130e05f63c0e278f1f022c5aa1ae82c274adda`.
The cached diff is empty. Raw index SHA-256
`8d8732e63fc085e67caa8c1d0d34584a4f71ba4a6339edba873ebf47f59f6d96`.
Six tracked paths already had unstaged changes. They include the four planning
overlays listed below, the checkpoint parent ExecPlan and the Git recording
retention plan. 1,131 paths were untracked, including protected earlier source/tests,
documentation and evidence. A read-only preimage of all 1,137 dirty paths
was fingerprinted for the postflight.

- The [S2 P1 recovery run](checkpoint-4.2b-s2.md#p1-recovery-and-admission--2026-11-07)
  resolved 64 snapshots, including the restored S2 **plan** r01. The references
  to 64 in the implementation reviews refer to that earlier run.
- Current Governance resolves 66 records. The two additions relative to that
  count are the S2 **implementation** [r01](../review-snapshots/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r01.json)
  and [r02](../review-snapshots/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.json).
  Removing those two names from current discovery yields 64. Both resolve as
  archives with matching record pins and identical ten-subject manifests.
  [r02](../reviews/WP-4.2B-02/wp-4.2b-02-impl-2026-11-08-r02.md)
  is a successor recording of the same review, including the historical r01
  Draft QA failure. [S2 human closure](checkpoint-4.2b-tasks.md#wp-42b-02-s2-human-acceptance--received-2026-11-08)
  binds to r02. The historical failure and recovery stay intact.
- The three live frozen sections match the exact sections in all three
  WP-4.2B-02 archives. The normalized SHA-256 values are
  `e26f1218ca7e6da74bb564748c33b6c68db6f8b948e07ec1c0277f6dc1665ed7` (P0–P16),
  `2cf9f6b9b095d77c88f6a4744af5a3c53d9d89e21c0d4a5ab3089b118093c49f` (C1–C4) and
  `4f19ec3a0a934abb2ff83b9e04501c31919342b98d9871efa1cfd63a08b0f6bf` (M3-001).
  The three live S2 code/test files match both implementation archives.
  Governance preflight **PASS / 0**, 66 bindings, five historical warnings,
  zero errors. No integrity blocker was found.

## Scope and interfaces

**Planning files** are the new Spec and this ExecPlan, plus bounded additions
to the taskboard authorization ledger, WP registry, `docs/current.md` and
derived `docs/agent/current_stage.md`. The four overlays retain prior content,
with one explicit next-action update in the taskboard. The parent ExecPlan,
S2 plan/spec, accepted sources/tests, retained reviews and snapshots are protected.

**Proposed future editable paths** for separate adoption and authorization:

| Path | Purpose |
| --- | --- |
| `src/ai_lifecycle/infrastructure/_artifact_store_linux.py` | Private lazy ABI adapter, constrained descriptors and ownership. Keep native initialization inside the admitted path. |
| `tests/unit/test_artifact_store_linux_boundary.py` | Host-independent import guards, ABI parameter/return/error modeling, ownership and interruption transcripts. |
| `tests/native/test_artifact_store_linux.py` | Authorized native ABI/component fixtures outside the integration DB guard. |

Input is reviewed ABI data, checked owned or borrowed handles, validated relative
components and explicitly bounded buffers. Output is private operation results,
known ownership or a sanitized failure preserving phase and possible effects.
Infrastructure owns these mechanics. Workflow owns orchestration and guarded
completion. Dataset owns its public descriptor/commands and persistence. Plugins
own their domain processing. Keep S1 and S2 separate, including their source and
tests. Do not expose raw handles to cross-module callers, create a registry or
state machine, edit DTOs/configuration/dependencies, add DB calls or implement
P2/P15/P16. No migration, state repair or historical data operation applies.
S4–S8 retain their M3-001 responsibilities.

## C3 traceability and acceptance

The [frozen C3 table](checkpoint-4.2b.md#d-c3--native-abi-and-syscall-obligations)
owns row identities. M3-001 §I groups open, statx, mkdir and candidate/seal for
evidence planning. The rows below use the detailed C3 numbering. Preserve C1
barrier semantics and C4 threat assumptions without reopening the Gate A design.

| Row | S3 acceptance and minimum evidence | Later composition |
| --- | --- | --- |
| C3-01 Constrained openat2 | Accept a trusted, already supplied anchor and one validated relative component. Verify zeroed `open_how`, layout, size and flags/mode widths. Supply mode only on creation. Preserve BENEATH, NO_SYMLINKS, NO_MAGICLINKS and NO_XDEV for managed descendants. Native success includes FD 0. Exercise constrained opens and safe escape/symlink rejection. Model unavailable ABI and ELOOP/EXDEV/EAGAIN/EINVAL/E2BIG with unchanged flags and no fallback. | S4 owns root/bootstrap approval. S5 owns hierarchy. No host-slash bootstrap shortcut. |
| C3-02 Held-FD statx | Use a non-null empty path and AT_EMPTY_PATH. Request ordinary STATX_MNT_ID and require it in returned stx_mask. Check success and complete ABI layout before consuming fields. Verify real FD identity and model missing required masks and failed returns. Metadata observations do not satisfy a sync barrier. | S4 owns actual C2 identity. S5–S7 use held-object checks. |
| C3-03 Mountinfo correspondence | Exercise parser fixtures for separator, escaped paths, per-mount/superblock data, ambiguity and reused/mismatched IDs. In a separately authorized fixture check, match held-object evidence in the same process mount namespace. Reject missing or contradictory mandatory facts. ext filesystem magic or st_dev alone is insufficient. | S4 owns operator evidence and current target qualification. |
| C3-04 mkdirat and directory FD | Use a held parent, one validated component and 0700 request, then constrained readable directory FD. Exercise existing/non-directory/symlink cases and shared-prefix EEXIST as a checked branch. Reject exclusive name collisions. Type/UID/mount mismatch rejects. Keep known ownership through sync calls. | S5 owns durable shared prefixes, exclusive leaves and per-edge checks. |
| C3-05 Short I/O and copy/hash mechanics | Use checked independent regular descriptors, retained buffers and signed size/return types. Exercise O_NONBLOCK/O_EXCL policy, type/UID/nlink/mount/stability, counted short transfers, actual EOF, zero-progress write, size mismatch and errors. Component fixtures compare copied bytes and sealed-byte digest, including empty content and modeled claim mismatch. No hashing the claimed value or source in place of seal evidence. | S6 owns production seal creation, byte/digest accounting and P5–P8. S7 owns final reopen/rehash. |
| C3-06 renameat2 | Same held D for both dirfds, fixed .seal.bin/artifact.bin and exactly RENAME_NOREPLACE, retained S. Native collision preserves occupant and held inode identity. Cover cooperating contenders within the granted fixture budget. Unsupported/EXDEV fails closed. Lost return, uncertain EIO or cancellation after invocation preserves possible exposure. Stop without a second rename, new UUID or weaker substitute. | S7 owns P9–P15 publication and ambiguity composition. |
| C3-07 fsync | Exercise regular file and readable directory FDs with drained buffers, zero success and injected error/interruption. Component transcripts preserve P1/P4 child before parent, P8 S then D, P11 S before P12 D. Reject O_PATH for sync and halt after failure, without reopen, repair or weaker barrier. | S5–S8 prove ancestor and full protocol composition on the qualified chain. |
| C3-08 Release | Track each known owned FD once, FD 0 included. Borrowed FDs remain with the owner. Test success, failure, cancellation and close errors without retry or data cleanup. Preserve the first error and uncertainty if ownership delivery was interrupted. | S7 P14 and acknowledgment require checked release. |
| C3-09 ABI boundary | Pin architecture, libc entry or syscall path, exact headers/constants, sizes, offsets, alignment, signed return widths and arg types. Test pointer/buffer lifetime, FD 0 and immediate thread-local errno capture on failure. libc syscall/wrapper -1 plus errno uses a different convention from raw kernel negative errors. Unknown symbol/ABI/mask is unsupported. | Independent native ABI/security implementation review before protocol consumption. |
| C3-10 Interruption | Document each chosen wrapper's transparent EINTR behavior separately from prohibited explicit operation retry. Exercise lost result, exception after possible effect and cancellation. Retain caller ownership until synchronous completion, preserve possible exposure and suppress success without a worker framework. | S7 integrates phase handling. No official acknowledgment from component evidence. |

## Native environment and DoR

The accepted reference envelope is **native Linux on local ext4**. Future
component tests require one identified disposable fixture area on such a host
and exact grants. Windows can supply only offline evidence. WSL, VM/container,
overlay, network/FUSE, tmpfs and host shares do not establish this envelope.
The test area is independent of Settings, the configured application root,
production storage and DB. Before P1, identify:

- One maintained OS/kernel release and architecture, libc build and chosen
  entry path, Python 3.12 and locked tool build, headers and feature/mask
  expectations. Record exact reviewed signature/layout decisions. No ABI
  or target is selected by this plan.
- Accountable target owner, exact native host and disposable root identity,
  mount namespace/local ext4 mapping and stable fixture conditions. Separate
  declarations and permitted read-only assertions from fixture mutations.
- Exact permitted commands and operations, lifetime, root boundaries and
  file/directory/byte/concurrency/time budgets. Bound fixture teardown or
  preservation explicitly, including failure disposition. No default
  application root, automatic provisioning, permission change or crash test.
  Category H operations, including environment or feature probes, require a
  separate exact grant. Unexpected native effects stop the attempt.

| DoR element | Planning evidence and implementation disposition |
| --- | --- |
| 1. Objective | Private native primitives and component-only proof above. |
| 2. Authority | M3-001 §§D–L, conditional Gate A and frozen C3 with accepted S1/S2 closures. |
| 3. Boundary | Three proposed implementation/test paths, six planning paths and explicit exclusions. Exact adoption pending. |
| 4. Invariants | C3 matrix and S4–S8 division above. Exact ABI implementation choices need scoped review. |
| 5. Preconditions and authority | M3-004 and its S1 predecessor closed. Independent review, adoption, exact ABI/target/budgets, implementation/native grants and P1 pending. |
| 6. Acceptance | Each C3 row demonstrated in scope, guarded imports, native and static evidence, separate review and human S3 acceptance. |
| 7. Verification | Named commands and mandatory evidence below. Target-specific permissions and concrete build required. |
| 8. Review/completion | Ordered gate map and exact subject binding below. Git recording separate. |

The planning packet is reviewable. Implementation **NOT READY**. A failed or
skipped mandatory native case leaves S3 verification incomplete.

## Mandatory gate map

| Gate | Required evidence and protected transition | Status |
| --- | --- | --- |
| Planning preflight and author QA | Offline integrity, freeze pins, dependency/authority cross-check and exact planning-only patch. | See [receipt](#planning-qa-receipt). |
| Independent Plan Review | Distinct reviewer checks combined Spec, ExecPlan, M3-005 proposal and navigation patch, including C3, test route, DoR and authority. A blocking finding prevents adoption. Any recording needs separate authority and v2 Draft QA → Capture → Final Governance. | **Current stop**. |
| Human Adoption | Bind decision to exact reviewed plan/mapping and findings. Register one M3-005 entry after authorization and leave existing edges/rollup intact. | Pending. |
| Exact native/implementation grants and P1 | Recheck Governance, dependency, named ABI/build and safe disposable native Linux/local ext4 fixture scope, eight DoR elements and authorized operations. One serial M3-005 lane with bounded checks. Cross-slice transitions and automatic retries are outside the grant. | Pending separate authority. |
| S3 verification and Independent Implementation Review | Exact code/build, per-row evidence, failures/skips, subject identity and native ABI/security review by a distinct reviewer before real protocol use. On blocking findings, bounded authorized remediation and independent re-review. | Pending. |
| Human S3 acceptance | Accept exact component scope and review evidence before closure or dependency consumption. S4 requires a separate grant. | Pending. |
| Gate B, S4 actual target | Reviewed C2-01–12 current runtime and operator evidence for exact actual target, stable root/mount/restart mapping, journal profile, trust/access and storage flush/health chain. Mandatory unknowns reject. S3 fixture results are component evidence. Gate B protects real D1 paths. | **NOT SATISFIED**. |
| Gate C, S8 conformance | Reviewed native/code/build evidence, valid Gate B, independently reviewed S5–S7 implementation and qualified integration against P0–P16/C1–C4, resolved findings and explicit M3 acceptance before externally usable acknowledgment. | **NOT SATISFIED**. |
| Git recording and delivery | Separate authority and applicable gates. Publication blocked by SECURITY HOLD. | Outside this grant. |

[Gate B and C sequence](checkpoint-4.2b.md#h-gate-b-actual-target-qualification-plan--not-satisfied),
[M3-001 testing and stop criteria](checkpoint-4.2b.md#j-per-work-package-tests-evidence-and-acceptance-criteria),
[review independence](../agent/review_contract.md#independence-and-scope) and
[review storage](../reviews/README.md) govern the above.

## Verification

Future commands below assume separately approved paths and the existing locked
Python 3.12 environment on the authorized runner, with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` and the reviewed local fixture gate in place. Record exact invocation,
interpreter, source hashes, target/build, expected fault cases, observed outputs,
exit and all skips. Scoped fixture grants must cover every native operation.
An unsupported host must skip at collection before adapter initialization or
fixture writes. On the named native host, required skips, missing flags/masks,
weak fallback, mount/profile loss, unbounded effects or uncertain ownership
stop verification. No live mount mutation or provisioning is implied by
C3 negative cases. Use modeled errors where real injection would cross scope,
and disclose any mandatory evidence still missing.

```text
python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_artifact_store_linux_boundary.py tests/architecture/test_import_boundaries.py
python -B -m pytest -p no:cacheprovider -q --tb=short tests/native/test_artifact_store_linux.py
python -B -m ruff check --no-cache src/ai_lifecycle/infrastructure/_artifact_store_linux.py tests/unit/test_artifact_store_linux_boundary.py tests/native/test_artifact_store_linux.py
python -B -m ruff format --check --no-cache src/ai_lifecycle/infrastructure/_artifact_store_linux.py tests/unit/test_artifact_store_linux_boundary.py tests/native/test_artifact_store_linux.py
python -B -m mypy --config-file pyproject.toml --follow-imports=skip --no-incremental --cache-dir <approved-scratch> src/ai_lifecycle/infrastructure/_artifact_store_linux.py tests/unit/test_artifact_store_linux_boundary.py tests/native/test_artifact_store_linux.py
```

Expected results are zero failures and zero mandatory skips on the identified
test host, clean lint/format/type output and matching exact candidate evidence.
For a future code delivery, apply the verification skill and the repository
runner policy. Any DB/full runner check requiring a separate exact grant stays
SKIPPED until authorized. Windows static and mock results are not ABI proof.
S1/S2 test results are historical evidence. This turn has no code/test, Linux,
fixture, filesystem probe, DB/Alembic, full runner or publication result.

### Planning QA receipt

| Check | Executed result |
| --- | --- |
| `python -B scripts/check_agent_state.py --json` before planning edits | PASS / 0. 66 snapshot bindings, zero errors, five historical warnings (one legacy-format warning and four supplemental-patch warnings). Both implementation archives and S2 plan r01 resolved. |
| Governance postflight after the ledger and navigation update | Draft FAIL / 1 on STAGE_BINDING because the taskboard digest was stale. Refreshed only the derived digest. Corrected rerun PASS / 0 with 66 bindings, five historical warnings and zero errors. |
| Offline documentation QA on new files and overlay additions | PASS / 0. Six paths, 47 local links and anchors, UTF-8, scoped whitespace and new-file LF/EOF checks. C3-01–10 and all eight DoR rows present, mandatory gates present, no canonical M3-005 entry or implementation selection. |
| `git --no-optional-locks diff --cached --check` and `git --no-optional-locks diff --check` restricted to the four tracked planning paths | PASS / 0 for both. The new untracked documents were checked directly. |
| Pre/post byte preservation and frozen sections | PASS / 0. Exact six-path delta, same HEAD and raw index, 1,133 other pre-existing dirty paths byte-identical, WP-4.2B-02 archives and all three frozen sections preserved. |
| Code/static/runtime suites, full-runner whitespace policy, native/DB/probe checks | SKIPPED. This receipt covers offline planning documentation only. |

## Impact and Conflict Analysis

- **Authority.** The new grant opens the S3 planning packet after S2 closure.
  The canonical implementation selection remains empty. The 64/66 difference
  is retained recording history. No freeze, accepted dependency or grant changes.
- **Architecture.** Future code stays private to Infrastructure. No public
  interface, state transition, persistent evidence, transaction or product
  artifact contract changes are proposed. Real operations stay gated.
- **Integration.** The new `tests/native/` location is an explicit proposal
  against M3-001 §E's anticipated `tests/integration/` path. The latter's
  [autouse DB guard](../../tests/integration/conftest.py) would run for every
  test there. Review the isolated path at plan adoption. Do not edit or bypass
  the guard and do not collect DB fixtures under S3's grant.
- **Existing work.** Only additive S3 navigation/ledger overlays and the two
  new docs are in this planning subject. Archived S2 review subjects retain
  their bound versions. No evidence normalization or recovery is needed.
- **Operational risk.** An exact ABI avoids pointer/errno ambiguity. An
  admitted fixture envelope limits native writes and descriptor lifetimes.
  Unknown build, target, rollback effects or missing authorization stop
  admission. Lost outcomes preserve data and hold acknowledgment.

## Progress

- [x] Reconcile Governance, 64/66, frozen sections and the S1/S2 closure evidence.
- [x] Prepare the package Spec, proposed M3-005 ledger, DoR and gate map.
- [x] Perform offline planning QA and hand off the bounded packet.
- [ ] Independent Plan Review and separately authorized recording.
- [ ] Human Adoption and separate implementation/native permissions.
- [ ] Future P1, implementation, verification, review and S3 acceptance.

## Surprises & Discoveries

The 64 count is the earlier S2 P1 run. r01 and r02 each contribute one validated
binding for the same ten reviewed subjects. No evidence repair is indicated.
The integration DB fixture creates a scope conflict for the anticipated native
test path, resolved in this proposal with DB-independent collection.

## Decision Log

- 2026-11-08. Maintainer authorized planning-only Category L and set the
  Independent Plan Review stop.
- 2026-11-08. Propose M3-005 with one direct edge from M3-004, matching M3-001
  §D. Propose a private sibling and DB-independent native tests. Adoption is
  pending. No platform/build selection or Category H operation was granted.

## Outcomes & Retrospective

At resume, bind the exact six planning paths and their diff, then perform a
separately requested **Independent Plan Review**. Compare the C3 matrix,
mapping, fixture isolation, QA and gates against accepted M3-001 and archived
S1/S2 evidence. No canonical implementation task is selected. Product M3
**NOT APPROVED**, Gates B/C **NOT SATISFIED**, **SECURITY HOLD ACTIVE**.
