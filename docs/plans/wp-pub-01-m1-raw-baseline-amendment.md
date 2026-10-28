# GOV-EP-004 amendment M1-RAW-BASELINE-01 — Unproven pre-baseline raw-index transition disclosure and re-baselining

Created 2026-10-27 (Asia/Bangkok). Parent task **GOV-EP-004 / WP-GOV-02**.
**ADOPTED / ACCEPTED; amendment specification human-accepted on 2026-10-27.**
Bound to independent review [`gov-ep-004-2026-10-27-r02`](../reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md) (verdict **PASS**)
and durable snapshot [`gov-ep-004-2026-10-27-r02.json`](../review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.json).
The accepted parent plan remains accepted; execution remains **BLOCKED at M1** pending separately authorized controlled M1 re-entry from the start.
**SECURITY HOLD ACTIVE; no publication authorized.**

## Authority, objective and exact write boundary

Direct human instruction in the authoring chat:

> Soạn một governance amendment hẹp cho accepted GOV-EP-004 để xử lý M1 raw-index baseline discrepancy.
>
> Không tiếp tục implementation.

Subsequent direct human acceptance instruction:

> Chấp nhận amendment M1-RAW-BASELINE-01 cho GOV-EP-004 / WP-GOV-02.

Official human acceptance adopts this amendment specification for M1 raw-index baseline discrepancy remediation, bound to independent review [`gov-ep-004-2026-10-27-r02`](../reviews/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.md) (verdict **PASS**) and durable snapshot [`gov-ep-004-2026-10-27-r02.json`](../review-snapshots/governance-GOV-EP-004/gov-ep-004-2026-10-27-r02.json).

Adopted human acceptance terms:
- The historical raw-index pin `ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d` remains strictly preserved in historical records, parent plan and review snapshots;
- The transition `ae312... -> 197099...` retains status **UNPROVEN**;
- The amendment does not prove the transition was stat-only and attributes no causal command or actor;
- From this acceptance, current stable raw index `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac` becomes the new authorized M1 execution control point;
- This is a new control point, NOT a reconstructed continuation of the historical pin;
- The historical M1 BLOCKED attempt remains strictly BLOCKED evidence and is not retroactively validated;
- Future implementation must re-enter M1 **FROM THE START**;
- Every raw-index byte drift after the new control point fails closed and requires a new human governance decision;
- All independent semantic admission invariants (306 staged paths, complete write-tree, logical index, staged binary patch, staged path-list, 298 original evidence blobs and aggregate) remain mandatory preconditions;
- This acceptance grants NO staging, unstaging, reset, stash, commit, push, or publication.

The initial instruction fixed forensic classification **B. SEMANTICALLY STABLE BUT RAW
DRIFT UNPROVEN**, specified the admission terms below, and stopped at
READY_FOR_REVIEW. This authoring and acceptance handoff permits this document in the
repository. Read-only verification results are retained in task-owned external
scratch. Handoff is contained here.

The separate task-scoped amendment file and ID follow the naming precedent of
[COMMIT-A / A3-STAT-01](commit-a-a3-stat-cache-amendment.md). That precedent supplies
document organization only; its stat-cache diagnosis, refresh procedure,
acceptance and execution authority do not apply here.

Governing sources are the
[accepted GOV-EP-004 ExecPlan](wp-pub-01-evidence-provenance-remediation.md),
[AGENTS](../../AGENTS.md), [PLANS](../../.agent/PLANS.md),
[task execution contract](../agent/task_execution_contract.md),
[review contract](../agent/review_contract.md) and
[review storage convention](../reviews/README.md). This document proposes a
limited change to the parent's section 2/M1 raw admission requirement and the
corresponding task-specific provenance fields. Every other parent requirement
remains binding.

## 1. Explicit disclosure and historical record

| Identity | SHA-256 |
| --- | --- |
| Observed historical plan raw-index pin | `ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d` |
| Observed current stable raw index; proposed execution baseline | `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac` |

Raw continuity between these values **has not been proven**. No exact old raw
index bytes matching the historical pin were found in the forensic search.
**Historical byte delta cannot be proven.** Changed byte ranges, affected
entries, historical flags/extensions equality and the causal actor/command are
not established. The transition must not be called stat-only. This amendment
does not retroactively prove, classify or attribute the transition.

The scratch reproduction establishes only that default `git status` **can**
refresh stat cache in the observed Git environment. It does not establish the
cause of the canonical transition. Missing `GIT_OPTIONAL_LOCKS=0` in an earlier
command is not proof of causation. Matching semantic fingerprints establish
endpoint equality, not continuous raw or semantic immutability between captures.

The historical pin remains an observed historical value in the parent plan,
review snapshot and provenance. It must not be erased, overwritten, relabeled as
the admitted execution baseline, or made to appear part of a proven stat-only
chain. Historical M1 **BLOCKED** remains BLOCKED evidence; it is never relabeled
PASS by this amendment.

The forensic report and source excerpts remain at the task-owned local directory
`C:/Users/Nguyen/.codex/visualizations/2026/10/27/01a17cf9-6298-78a2-887e-eb659b0bed19/gov-ep-004-status-forensic-51jl528a/`.
`FORENSIC-REPORT.md` has SHA-256
`744bea0fa9b70f9bbe3b3d0a40eb102e1d9260c77a06afefdf6f49890f13dd28`.
Its search inventory records 95,395 files checked, 1,370 index-shaped files,
zero old-pin matches and nine ACL-inaccessible scratch directories. Those limits
remain disclosed; absence from the readable search is not proof of absence
everywhere. The reviewed plan snapshot retains plan bytes, not old index bytes.

## 2. Mandatory semantic and source-candidate admission

The proposed new control point is permitted only because the following
independent source checks must all match the accepted baseline. A count alone is
insufficient; compare the exact selected paths, entries and original bytes.

| Required invariant | Exact expected value |
| --- | --- |
| HEAD | `c5fef6b18cd6b712b9b7c2f3feff2f1213f1aedc` |
| Selected delta | Exactly the original 306 staged paths; no missing/extra paths |
| Selected complete tree | `8d06a5e675771e51ad6eefbdda8038873161eb89` |
| `git ls-files --stage -z` SHA-256 | `e8549a7ff6dd1d143e0424b62794cdc47585b6cc789a53fd12a1d743105ce272` |
| `git diff --cached --binary --no-ext-diff` SHA-256 | `90de707978bf11252ff54dca072574efeda7df048d30bd28b491feaa4d13c22e` |
| `git diff --cached --name-only -z` SHA-256 | `d912ffa8a5ecbdf294168f75970edfbe6594e7e873c3fa52fce72e27fc28ffc4` |
| Original evidence | Exactly 298/298 selected blobs; original path/size/SHA-256/mode/OID identities and worktree equality |
| Original evidence aggregate SHA-256 | `c68e03c651f07d313515143d8502b7312ad0b0328ee91e57b8bd5d04d1450e76` |
| Historical protected inventory | 1,743 paths, SHA-256 `80113eba59069bd4ac54d790bb45838c2575480d93bed237b530e248d3c0b1f7` |

Use the parent's section 2 raw-byte/NUL/order definitions for these hashes.
The historical protected aggregate excludes the original planning write subjects
(parent plan and registry). Account separately for the later, intentionally
created GOV-EP-004 review record/snapshot and this new amendment. Preserve their
current bytes too, along with every other existing overlay. During this authoring
turn the complete 1,747-file pre-existing inventory is frozen; only this new
amendment may be added. A future intentional governance addition needs explicit
authority and an exact path/hash accounting, never a blanket directory exclusion.

Fresh independent amendment review must revalidate these invariants against the
live source, rather than rely only on this author's report. Controlled M1 re-entry
must repeat the checks before any admission or implementation. **Any mismatch,
unresolved protected-state change or unavailable required proof makes this
amendment inapplicable and keeps GOV-EP-004 BLOCKED.** Neither raw re-baselining
nor human acceptance of the disclosed uncertainty permits semantic drift.

## 3. New raw control point and fail-closed preservation

After independent amendment review PASS and explicit human acceptance of this
exact amendment, the specified current hash
`197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac`
is the authorized M1 raw baseline, conditional on all section 2 checks still
passing. Actual admission occurs during separately authorized controlled M1
re-entry, with the observed admission time, acceptance reference, before/after
raw hashes and exact source inventory recorded. Authoring measurements do not
themselves establish admission.

This is a **NEW CONTROL POINT**, not a reconstructed continuation of
`ae312a…`. Human acceptance must explicitly acknowledge the unproven pre-baseline
raw transition. It cannot be inferred from parent-plan acceptance, review PASS,
checker PASS, amendment existence or an implementation request.

From this admitted control point, every raw `.git/index` byte drift is **BLOCKED**,
including drift that appears semantically harmless. Measure raw bytes immediately
before and after each bounded Git/check/implementation batch, retaining the
unchanged baseline and actual observations. No automatic refresh, rewrite,
re-baseline, repeated priming, pin update or restoration is permitted. Another
raw mismatch stops work before further subject edits and requires a separately
resolved human decision; this amendment cannot be applied recursively.

Canonical Git reads must use process-local `GIT_OPTIONAL_LOCKS=0` where applicable,
inherited by subprocesses, and avoid operations that intentionally update index
metadata. This setting is a precaution, not a substitute for before/after raw
measurement. Do not invoke `write-tree` directly against the canonical index to
obtain a tree proof: use a read-only in-memory tree calculation, or an explicitly
bounded disposable byte copy with isolated writable Git metadata. Neither route
may refresh or alter the canonical index. No persistent Git setting changes.

The parent's separately authorized M4 index transition remains a distinct later
operation with its own reviewed subject, exact grant and preservation evidence.
It is not a raw-drift exception during M1–M3 and is not authorized here.

## 4. Task-specific provenance and evidence-content meaning

Future GOV-EP-004 `evidence-package-v1` provenance must explicitly distinguish
these fields under `source_candidate`:

```json
{
  "historical_plan_raw_index_pin": "ae312aac013887e24b32e80775ad4b994fb326ca9d84377bc4b2c59110082d1d",
  "admitted_execution_raw_index_baseline": "197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac",
  "raw_transition_status": "unproven"
}
```

This is a specification fragment, not an admitted provenance manifest. Future
provenance also binds this amendment's exact accepted contents, independent
review/human acceptance references and actual control-point observation. Do not
emit a claim of admitted execution before those events occur. Avoid an ambiguous
single raw-index field; any preserved legacy field must be explicitly identified
as historical rather than silently reassigned. The task-specific independent
validator pins must enforce the two distinct identities and `unproven` status;
no validator is implemented in this authoring turn.

**Historical raw-index continuity is not proof of evidence content.** Content
identity continues to be established independently by selected Git blobs, the
exact path set, logical entries, tree/patch fingerprints, all 298 original
path/size/hash identities and their aggregate. A new raw baseline supplies no
missing historical bytes and validates no checksum relationship by itself.
The parent's deterministic package, 346 checksum relationships, 144 exact
successors, 154 unchanged originals, eight protected non-evidence paths,
security checks, verification and review requirements remain unchanged.

## 5. Narrow applicability and lifecycle gates

This amendment applies only to **GOV-EP-004 M1 admission** and its corresponding
task-specific provenance. It does not redesign global provenance policy, change
whitespace policy, create a general raw-index waiver or apply to any other task.
It grants no implementation, evidence replacement, package/successor/validator
work, index transition, staging, Git commit, branch/worktree change, remote
operation or publication. Acceptance of this amendment alone grants none of
those operations.

Required sequence:

```text
draft
-> fresh independent amendment review PASS
-> explicit human acceptance of the unproven transition and exact amendment
-> separately authorized controlled M1 re-entry and fresh admission checks
-> implementation restarts from the beginning of M1
```

The author cannot independently review this document. Review record creation and
durable snapshot recording require their own scope under the review convention.
Changed amendment contents require review of the changed subject. Keep the
original accepted plan/review and historical BLOCKED execution intact. No earlier
partial M1 or forensic result becomes an M1 PASS. Resume only after the required
grant; reproduce all original M1 work, including diagnosis binding, independent
pins and checksum/affected-path admission, before proceeding to M2.

## 6. Authoring verification and review handoff

This documentation-only turn requires fresh governance PASS, strict UTF-8/LF/
whitespace/link checks for this document, complete semantic checks from section 2,
multiple raw-index measurements and exact staged/pre-existing-file preservation.
Run the checker using the existing interpreter, with no dependency installation:

```powershell
$env:GIT_OPTIONAL_LOCKS = '0'
& .\.venv\Scripts\python.exe -B scripts/check_agent_state.py --json
```

Use raw subprocess bytes for Git fingerprints and batch-read selected blobs;
hashes of formatted console text are insufficient. Retain the exact 306-path list,
298 original identities, before/after worktree inventory and check outputs in
external authoring scratch. Tree identity may be calculated in memory without
writing Git objects/index. Keep distinct historical, current observed and future
admitted values. Required failure blocks READY_FOR_REVIEW; historical check PASS
is not a fresh run.

Authoring scratch:
`C:/Users/Nguyen/.codex/visualizations/2026/10/27/01a17cf9-6298-78a2-887e-eb659b0bed19/m1-raw-baseline-amendment-authoring/`.
`before.json` was observed at 20:42:30.312846 (Asia/Bangkok): all section 2
fingerprints match; 298/298 originals equal selected blobs; 1,747 existing files
are frozen with aggregate SHA-256
`2c4ce1f334f1f12a7586651d3fd8a98b3cd3f06205483f630552a645943f3348`.
The exact paths and individual hashes are retained in that report.

Final executed results are recorded below after verification. Product tests,
Ruff/mypy, full runner/DB checks, packaging and cached whitespace remediation are
outside this documentation-only turn. The frozen canonical cached blocker is
not claimed fixed.

## Progress

- [x] Resolve PLAN-only authority and task-scoped amendment convention.
- [x] Preserve forensic classification B and the historical pin/uncertainty.
- [x] Define conditional semantic admission, new raw control point and provenance.
- [x] Complete authoring verification and preservation evidence; final saved-file
  checks accompany the review handoff in external scratch.
- [x] Fresh independent amendment review PASS (`gov-ep-004-2026-10-27-r02`).
- [x] Explicit human acceptance received; M1 execution control point `197099...` adopted.
- [ ] Separately authorized controlled M1 re-entry FROM THE START and fresh admission checks.
- [ ] M1-M3 implementation/verification under separate authority.

## Surprises & Discoveries

The complete pre-existing authoring inventory contains 1,747 files. Removing the
parent plan/registry and later review pair reconstructs the original 1,743-file
protected aggregate exactly. These are intentional governance artifacts, not
authority to exclude unrelated changes. No raw-history proof was recovered or
inferred during amendment authoring.

## Decision Log

- 2026-10-27: human requests this narrow draft using forensic classification B;
  drafting does not accept the unproven raw transition.
- 2026-10-27: independent review `gov-ep-004-2026-10-27-r02` PASS recorded.
- 2026-10-27: human acceptance received ("Chấp nhận amendment M1-RAW-BASELINE-01 cho GOV-EP-004 / WP-GOV-02.").
  Amendment M1-RAW-BASELINE-01 adopted; raw index `197099...` authorized as new M1 execution control point
  upon controlled re-entry; historical pin `ae312...` and unproven status preserved; M1 execution remains BLOCKED
  until controlled M1 re-entry from the start is separately authorized.

## Verification results

| Executed check | Result and limitation |
| --- | --- |
| Fresh `check_agent_state.py --json` using existing `.venv` | PASS / exit 0; zero errors, the same five existing warnings (one `LEGACY_FORMAT`, four `SUPPLEMENTAL_PATCH`). Repeated on the saved handoff document; full output retained in authoring scratch. Integrity only, not acceptance. |
| Semantic/source admission observations | PASS: every section 2 fingerprint matches, exact 306-path list retained, 298/298 blobs equal working files, evidence aggregate matches. Tree independently calculated in memory; canonical index not written. |
| Repeated raw-index reads | PASS: start/end reads at both 20:42:30.312846 and 20:44:55.268618 observations all equal `197099a92ffcd2d1fcb4a05c35ddec9f179464f7659afa8d85609fb3ceee7aac`; no historical continuity claim follows. Final check also requires equality. |
| Exact authoring preservation | PASS: `before.json` and `after.json` have no drift fields; all 1,747 pre-existing files retain individual hashes and aggregate `2c4ce1f334f1f12a7586651d3fd8a98b3cd3f06205483f630552a645943f3348`. Accepted plan, registry, review pair, 298 evidence files, eight non-evidence subjects and unrelated overlays are preserved. Only this new amendment is added. |
| Document QA and raw addition whitespace | PASS: strict UTF-8 without BOM, LF, single final newline, no trailing whitespace, balanced fences and seven resolving local links. `git diff --no-index --check -- NUL <amendment>` returns 1 for the addition with empty stdout/stderr: zero whitespace diagnostics. Rechecked after result recording. |
| Independent review, acceptance and M1 re-entry | PENDING / NOT PERFORMED. These are later separate operations; no implementation verification or adoption is claimed. |

Final saved-file command exits, document identity and before/after raw index are
retained in `governance-final.json`, `document-qa-final.json` and the final
preservation report in authoring scratch. No self-hash is embedded in this
document. Authoring PASS establishes READY_FOR_REVIEW only.

## Outcomes & Retrospective

Amendment M1-RAW-BASELINE-01 is **ACCEPTED and ADOPTED**. Independent review `gov-ep-004-2026-10-27-r02`
PASS is recorded and official human acceptance is received.
GOV-EP-004 execution remains **BLOCKED at M1** pending separately authorized controlled M1 re-entry from the start.
No implementation, index transition, staging, commit, push or publication follows this handoff.
SECURITY HOLD ACTIVE.
