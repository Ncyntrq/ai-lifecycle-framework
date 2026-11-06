# Resource Decision Draft for M2-SUPPLEMENT

**PENDING HUMAN APPROVAL. No external resource authority is inferred or used.**
This proposal prepares the separate resource decision requested in the S0
recovery instruction. It does not resolve the record-recovery policy stop,
complete S0 consumer closure, start S1, or authorize E1-E7 now.

## Fresh external workspace

Requested root: **`E:\m2s-20261105`**. A read-only existence check returned absent
during this task. Recheck absence, resolved containment and absence of links or
reparse points at admission; a collision or changed identity requires stop.
This short root avoids adding unnecessary Windows path length. It does not
authorize any Git configuration or timeout workaround.

| Exact boundary | Purpose and permitted operations after approval |
| --- | --- |
| `E:\m2s-20261105\admission` | Create-only resource/baseline receipts and a stable source inventory. |
| `E:\m2s-20261105\attempt-01\prepare-a` and `prepare-b` | Two independent create-only builds of the fixed 109 originals into five deterministic packages, provenance and 41 prepared references; read/compare all output bytes. |
| `E:\m2s-20261105\attempt-01\restore` | Fresh extraction children `rehearsal` and `aggregate` for full 738-member verification; no extraction over canonical files. |
| `E:\m2s-20261105\attempt-01\tests` | Disposable synthetic corruption, archive, namespace, G3 and interrupted-journal fixtures; pytest basetemp and test output. Writes only within owned fresh children. No database or network fixture. |
| `E:\m2s-20261105\attempt-01\seed` | Independent Git seed and private index/objects/refs for selected candidate preparation. Read locally available canonical objects; write only the external seed. No linked worktree, canonical index operation, new commit or history rewrite. |
| `E:\m2s-20261105\attempt-01\exact` | Create-only exact-candidate envelope, repository, manifest and preparation receipt through the unchanged materializer when S3 is separately eligible. |
| `E:\m2s-20261105\attempt-01\checks` | External immutable native stdout/stderr, command/exit/config fingerprints, per-check manifests/pins and final gate receipts bound to one frozen manifest. No injection into that frozen subject. |
| `E:\m2s-20261105\attempt-01\cache` | Process-local TEMP/TMP, pytest/Ruff/mypy/uv caches as needed; separate fresh empty `bytecode-<command-id>` directories before each Python exact check, with bytecode writes disabled. No persistent environment/configuration edits. |
| `E:\m2s-20261105\attempt-02` | Same finite child layout as attempt-01, only if the canonical second-attempt conditions and a surviving correction/re-entry grant hold. Existence of this resource grant alone does not authorize a retry. |

Request permission to create/read/hash those directories/files, execute the
bounded offline tooling and synthetic tests there, and copy only verified new
supplement artifacts into the already defined canonical supplement namespace.
Process-local cache/temp redirection is limited to these children and restored
after each command. Do not install dependencies, provision a runtime, enable
network access, change timeouts, inject global Git configuration or reuse failed
outputs. Any test requiring broader resources or commits must stop for separate
authority. Ordinary owned synthetic fixture mutations are allowed only inside
the current test's subtree; failed evidence/envelopes are retained.

Requested cap: **10 GiB total across the root**, at most the two canonical
attempts, with size checks before each phase and stop before exceeding the cap.
No automatic deletion or cleanup of failed output is included. Review and retain
all receipts after execution stops; later cleanup needs its own exact scope.

Requested write/execute window: **72 elapsed hours from explicit human approval,
ending earlier at CP-M READY_FOR_REVIEW, a mandatory stop, grant revocation or
budget exhaustion**. A stop does not delete output. Continuation after expiry or
a mandatory stop requires fresh authority; no silent renewal on resume.

## Existing runtime: read/execute only

| Exact root | Requested use and limit |
| --- | --- |
| `E:\source\repos\ai-lifecycle-framework\.venv` | Existing trusted Python, pytest, Ruff, mypy and installed dependencies; read/execute only. No install/sync/upgrade, site-package write, junction creation or copying a new runtime. Route caches to the fresh external root. |
| `C:\Users\Nguyen\AppData\Local\Programs\Python\Python312` | Existing CPython 3.12 base runtime and standard library used by the venv and byte-preserving helpers; read/execute only. No bytecode writes beside installed files. |
| `C:\Program Files\Git` | Existing Git executable and its required runtime; offline local object/index operations and unchanged guards only. No remote operation, hooks, filters, persistent config write or canonical staging/commit. |

Use the directly provisioned venv executables. uv is not required; if later
needed, enumerate and authorize its exact executable/cache resources before
using them. Reads of canonical sources, source index/config fingerprints and
objects stay inside the already authorized repository boundary. Read-only
configuration guards remain unchanged; no new configuration location or write
is authorized by this proposal. These paths identify resources, not a new claim
of dependency provenance or executable trust; pin/check them at admission.

## Historical external source files: read/hash only

Request read/hash access to exactly the four files already pinned in
`docs/verification-evidence/git-recording-m2-supplement-plan-20261105/scope-lock.json`:

1. `C:\Users\Nguyen\.codex\visualizations\2026\11\05\01a1ab19-a8b7-7ad3-b569-8f062a67ac38\git-recording-retention-m2\long-path-recovery-01\checks\cached.stdout.gz`
2. `C:\Users\Nguyen\.codex\visualizations\2026\11\05\01a1ab19-a8b7-7ad3-b569-8f062a67ac38\git-recording-retention-m2\timeout-recovery-01\exact\manifest.json`
3. `C:\Users\Nguyen\.codex\visualizations\2026\11\05\01a1ab19-a8b7-7ad3-b569-8f062a67ac38\git-recording-retention-m2\reentry-01\attempt-04\inclusion-map.json`
4. `E:\grr01-20261105\attempt-04\exact\manifest.json`

No writes, execution of historical recipes, recursive import or alteration of
their directories. Historical paths occurring inside evidence are declarations,
not new resource grants. Any additional active dependency needs a named bounded
resource decision; consumer discovery must resolve it before promotion.

## Approval scope

A human may approve this resource proposal by its exact path and SHA-256 in the
packet delivery manifest, with the root, finite children, runtime reads,
10-GiB/72-hour limits and stop conditions. Filesystem/sandbox write capability
outside the canonical repository is a separate host constraint: if unavailable,
request the exact required host approval and stop on denial; do not choose an
unapproved fallback root. This document requests resources only. S1-S3 still
require the canonical grant, satisfied S0/CP-T prerequisites and the surviving
two-attempt budget. No staging/commit, M3, Gate 5, DB, remote or publication.
**SECURITY HOLD ACTIVE.**

## Exact adoption clause proposed for independent review

Human adoption must identify this file and the Canonical Exception Decision by
reviewed SHA-256, the independent review source/pins, actual UTC grant start,
expiry = start + 72 hours, 10,737,418,240-byte aggregate cap, separate recovery
execution allowance and explicit S0-S3 transition coverage if intended. No
unspecified runtime, storage or operational permission is added by adoption.

Within attempt-02 only these same children are permitted: prepare-a, prepare-b,
restore/rehearsal, restore/aggregate, tests, seed, exact, checks and cache. Root
admission is single-use; no other top-level directories. Descendants within
these finite semantic boundaries must be named/pinned in the attempt journal.
Reserve worst-case output sizes before commands (including extraction/pack and
test/cache expansion), recount actual root usage after commands and at phase
boundaries, and stop before the total could exceed the cap. Unknown expansion
requires stop rather than relying solely on an after-the-fact measurement.

Canonical recovery evidence stays in the specific recovery-01 packet, separately
from external resource usage. No external root is needed for the authorized
planning work. Local S0 recovery checks use only existing canonical/runtime
resources if explicitly granted; resource approval does not cure the policy gate.

The blanket no-commit restriction applies also to synthetic repositories: tests
must avoid commit creation; any required synthetic commit needs separate exact
authority. Private external seed index construction is allowed only as candidate
preparation explicitly granted by the human, never canonical Git staging.

Read-only authority for the four historical files and runtime roots expires with
the same execution window. Retained external evidence must remain on disk after
expiry; no further execution/write or automatic cleanup follows expiry. Later
read-only review access can be separately granted. No implicit cache cleanup,
root alias, path substitution or persistent longpaths configuration is allowed.
