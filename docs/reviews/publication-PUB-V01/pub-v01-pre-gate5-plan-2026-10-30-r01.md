# Independent review: publication-PUB-V01 (Pre-Gate 5 Remediation PLAN)

- Review ID: `pub-v01-pre-gate5-plan-2026-10-30-r01`.
- Qualified task: **publication-PUB-V01 — Pre-Gate 5 Remediation PLAN** (canonical PUB-V01 / AUD-01).
- Reviewer: Antigravity independent AI assistant session; distinct from Codex work package author (`Codex PUB-V01 implementer / author, 2026-10-30`).
- Review completed observed: 2026-10-30T11:05:00+07:00 (Asia/Bangkok).
- Recording observation: 2026-10-30T11:15:00+07:00 (Asia/Bangkok).
- Review authority: direct human instruction in this chat session ("Thực hiện Independent Review Work Package PUB-V01 Pre-Gate 5 Remediation tại READY_FOR_REVIEW. Đánh giá phương án stat cache, runtime isolation, typing patch và successor candidate mới. Xác minh tính an toàn, preservation, baseline/manifest, phạm vi admission và các điều kiện governance. Đặc biệt kiểm tra phương án có thực sự giải quyết 3 blocker trước Gate 5 mà không làm sai lệch evidence. Chỉ đọc, báo cáo verdict và findings. Chưa ghi review record hoặc implementation. SECURITY HOLD ACTIVE.").
- Recording authority: subsequent direct human instruction ("Tôi ủy quyền ghi nhận Independent Review PUB-V01 Pre-Gate 5 Remediation PLAN với verdict PASS WITH NON-BLOCKING NOTES. Lưu đầy đủ findings và bằng chứng Work Package, ràng buộc đúng review subjects theo governance, tạo durable snapshot và xác minh toàn vẹn. Dừng tại READY_FOR_HUMAN_ACCEPTANCE. Chưa tạo candidate mới, áp dụng patch hay chạy Gate 5. SECURITY HOLD ACTIVE.").
- Branch: `main`.
- Base revision and review-time HEAD: `245c9ed702f9680789c4d9d1a6e13c4a630080d7`.
- Predecessor reviews and audit baseline:
  - [docs/reviews/publication-PUB-V01/pub-v01-m2-m3-2026-10-30-r01.md](pub-v01-m2-m3-2026-10-30-r01.md) (accepted PUB-V01 successor candidate Milestone 2–3 implementation review establishing NOTE-01, NOTE-02, NOTE-03).
  - [docs/reviews/publication-PUB-V01/pub-v01-plan-2026-10-29-r01.md](pub-v01-plan-2026-10-29-r01.md) (accepted PUB-V01 successor candidate PLAN review).
  - [docs/reviews/publication-PUB-004/aud05-pub004-2026-10-29-r01.md](../publication-PUB-004/aud05-pub004-2026-10-29-r01.md) (accepted PUB-004 review).
  - [docs/reviews/WP-PUB-04/wp-pub-04-2026-10-28-r01.md](../WP-PUB-04/wp-pub-04-2026-10-28-r01.md) (accepted WP-PUB-04 implementation review).
  - [docs/reviews/WP-PUB-01/wp-pub-01-2026-10-26-r01.md](../WP-PUB-01/wp-pub-01-2026-10-26-r01.md) (accepted WP-PUB-01 implementation review).
  - [docs/reviews/publication-PUB-001/aud02-pub001-2026-10-18-r01.md](../publication-PUB-001/aud02-pub001-2026-10-18-r01.md) (accepted PUB-001 implementation review).
  - [docs/reviews/publication-readiness-audit/2026-10-16-r01.md](../publication-readiness-audit/2026-10-16-r01.md) (original publication readiness audit establishing AUD-01).

## Requirements and reviewed scope

Canonical taskboard, specification and handoff documents:
- [docs/plans/pub-v01-pre-gate-5-remediation-plan.md](../../plans/pub-v01-pre-gate-5-remediation-plan.md) (PLAN under review)
- [docs/plans/pub-v01-successor-candidate-plan.md](../../plans/pub-v01-successor-candidate-plan.md) (ACCEPTED successor plan)
- [docs/plans/publication-remediation-tasks.md](../../plans/publication-remediation-tasks.md#independent-review-pub-v01-pre-gate5-plan--2026-10-30-asiabangkok)
- [docs/plans/publication-remediation.md](../../plans/publication-remediation.md#independent-review-pub-v01-pre-gate5-plan--2026-10-30-asiabangkok)
- [docs/current.md](../../current.md#independent-review-pub-v01-pre-gate5-plan--2026-10-30-asiabangkok)
- [docs/verification-evidence/PUB-V01/pre-gate-5-remediation/README.md](../../verification-evidence/PUB-V01/pre-gate-5-remediation/README.md) (Evidence package)
- [Predecessor candidate execution gate](file:///E:/pv01-20261029/execution-gate.md) and [exact manifest](file:///E:/pv01-20261029/final/manifest.json)
- [Successor candidate implementation handoff](file:///E:/pvs01-20261029/implementation-handoff.md) and [exact manifest](file:///E:/pvs01-20261029/final/manifest.json)

Governing policies and contracts:
- [Repository Entrypoint Instructions (AGENTS.md)](../../../AGENTS.md)
- [Planning Policy (.agent/PLANS.md)](../../../.agent/PLANS.md)
- [Task Execution Contract](../../agent/task_execution_contract.md)
- [Review Contract](../../agent/review_contract.md)
- [Operational Review Loop](../../agent/review_loop.md)
- [Review Storage Conventions](../README.md)
- [Accepted GOV-EP-003 Evidence Package Remediation](../../plans/evidence-package-qa-gap.md)
- [Exact Candidate Isolation (GOV-ISO-001)](../../plans/exact-candidate-isolation.md)
- [Immutable Evidence Whitespace Policy](../../plans/immutable-evidence-whitespace.md)

This review evaluates the **Work Package: PUB-V01 Pre-Gate 5 Remediation PLAN** proposing disposition and remediation of the three pre-Gate 5 blockers:
1. **Git Index Stat Cache Disposition (NOTE-01):** In-memory forensic reconstruction proving zero-stat index equality with independent manifest pins (`78ae037b...` for predecessor `E:\pv01-20261029` and `7363a382...` for successor `E:\pvs01-20261029`); strict retention of the binary index contract without in-place repair or checker relaxation; procedural rehearsal to avoid ambient stat refresh on the new candidate.
2. **Runtime Isolation Resolution (NOTE-02):** Identification of canonical `.venv` editable `.pth` reference to canonical `src/`; proposal to provision a physical, create-only copy of the trusted Python 3.12 runtime into the new candidate `.venv` with candidate-local editable `.pth`, verified by formal runtime qualification (sys.executable, sys.prefix, sys.path, and import origin checks) prior to Gate 5.
3. **Scoped Helper Typing Patch (NOTE-03):** Review-only patch `typing-proposal.patch` resolving all 8 strict mypy errors in `scripts/check_pub_v01_retention.py` without `# type: ignore` or strictness relaxation; verified in scratch environment to yield `Success: no issues found in 1 source file` while all 40 synthetic retention tests pass.
4. **Successor Candidate Remediation Strategy:** Correct recognition that modifying helper source bytes changes SHA-256, Git blob OID, and tree hash, necessitating a fresh candidate materialization (proposed `E:\pvg5r01-20261030`) rather than mutating accepted candidate `E:\pvs01-20261029` in place.
5. **Preservation & Boundaries:** Byte-for-byte preservation of canonical repository, predecessor envelope `E:\pv01-20261029`, and accepted candidate `E:\pvs01-20261029`. All historical failures, warnings, and diagnostic receipts remain intact without retrospective alteration.
6. **Exclusions & Governance:** Candidate materialization, patch application, Gate 5 runner execution, test database target provisioning, Git recording, and publication were excluded from this preparation scope.
7. Affirmation that `SECURITY HOLD remains ACTIVE; no publication authorized; delivery refs empty`.

This review record (`docs/reviews/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.md`) and its durable archive (`docs/review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.json`) are self-excluded from the subject manifest to prevent a circular hash dependency.

## Verdict and findings

### **PASS WITH NON-BLOCKING NOTES**

0 BLOCKING findings for the authorized preparation and proposal scope; 3 NON-BLOCKING notes:

1. **NOTE-01 (Git Stat-Cache Operational Hygiene During Future Candidate Admission):**
   - *Classification:* NON-BLOCKING (OPERATIONAL HYGIENE).
   - *Details:* The in-memory reconstruction in `stat-cache-proof.json` proves that binary index divergence is strictly restricted to stat cache fields. However, during materialization and admission of the future candidate (`E:\pvg5r01-20261030`), running standard Git commands against the working tree (such as `git status` or `git diff`) without isolated index/environment settings could immediately refresh stat cache fields before `prepare_exact_candidate.py preflight` runs.
   - *Required Action:* Future candidate admission must adhere to the plan's rehearsal protocol, use isolated temporary indexes for checks, and prevent ambient IDE/file-watcher access from touching the candidate `.git/index`.

2. **NOTE-02 (Windows Python Runtime Copying and Script Wrapper Qualification):**
   - *Classification:* NON-BLOCKING (OBSERVATION).
   - *Details:* When copying a `.venv` directory on Windows, entrypoint executables under `Scripts/*.exe` or console wrapper scripts may contain embedded absolute interpreter paths pointing to the source venv.
   - *Required Action:* Runtime qualification must verify that tool invocations (such as pytest, mypy, and ruff) either execute via `python.exe -m <module>` or confirm that script wrappers resolve to the candidate's local interpreter without invoking canonical Python binaries.

3. **NOTE-03 (Distinction Between Plan Review and Candidate Execution Authority):**
   - *Classification:* NON-BLOCKING (GOVERNANCE BOUNDARY).
   - *Details:* This review affirms the architectural soundness, completeness, and safety of the Pre-Gate 5 Remediation PLAN. It does not constitute authorization to create `E:\pvg5r01-20261030`, apply the typing patch, provision the runtime, or execute Gate 5.
   - *Required Action:* Candidate materialization and runtime provisioning require separate explicit human acceptance and bounded execution grants. All six Gate 5 prerequisite conditions remain enforced.

## Executed review verification

| Verification category | Verified item | Specification pin / standard | Observed repository state | Result |
| :--- | :--- | :--- | :--- | :--- |
| Commit baseline | Current repository HEAD | Commit `245c9ed702f9680789c4d9d1a6e13c4a630080d7` | Exact match with baseline revision | PASS |
| Governance integrity | Agent state check | `python scripts/check_agent_state.py` | PASS / exit 0; 40 review snapshots validate, 5 historical warnings | PASS |
| Stat-cache proof | Zero-stat index reconstruction | `stat-cache-proof.json` | Predecessor matches pin `78ae037b...`; successor matches pin `7363a382...` (100% pin match) | PASS |
| Typing diagnosis | Mypy reproduction | `typing-attempt2-result.json` | 8 errors reproduced in 1 file; native exit 1 | PASS |
| Scratch typing repair | Patched helper strict mypy | Scratch execution with `scoped-mypy.ini` | `Success: no issues found in 1 source file` (exit 0) | PASS |
| Scratch retention test | Synthetic test suite with patch | `pytest test_patched_retention.py` | 40 passed in 1.20s; negative test coverage intact | PASS |
| Predecessor preservation | Predecessor candidate manifest | `015fc48f3097144f3268b091686ef094e5a6f1b99a06ea6ed06b4d217941a5a9` | Exact match on `E:/pv01-20261029/final/manifest.json` | PASS |
| Successor preservation | Accepted candidate manifest | `fc21f90652065887c740e15e111101b859796c7eb9e653c78367db9252623109` | Exact match on `E:/pvs01-20261029/final/manifest.json` | PASS |
| Canonical preservation | Canonical raw index & HEAD | Pin `e51a8c16a6f2383fd091a355a1aa70d91d06365b7e38b9ab8c7caa0d732d5084` | Exact match; zero unstaged code changes | PASS |
| Security hold | Publication status | Security hold strictly active | `git remote -v` empty; `delivery_refs` empty; `security_hold: ACTIVE` | PASS |

## Subject manifest

| SHA-256 Checksum | File Path | Byte Size | Git State |
| :--- | :--- | :--- | :--- |
| `9d68d02ca5427ce0e2f7b17791c31b8abf424b516c86c96c4b6b4eef2ceabc49` | [`docs/current.md`](../../current.md) | 195,978 | modified |
| `a228fea2ab96a6d9c2a74756497f6d6a1663707049f271541340c62b59c674ce` | [`docs/plans/pub-v01-pre-gate-5-remediation-plan.md`](../../plans/pub-v01-pre-gate-5-remediation-plan.md) | 18,939 | untracked |
| `f68c57ea291588ad4426daf9782ec91fa6b73e6c405432ab7acd778cd4e30897` | [`docs/plans/publication-remediation-tasks.md`](../../plans/publication-remediation-tasks.md) | 79,161 | modified |
| `75b2095da24578f15823d990c92343fb1a00bb3a023ab81003f1f30d9ccdbd33` | [`docs/plans/publication-remediation.md`](../../plans/publication-remediation.md) | 89,077 | modified |
| `b40f13549519f81f1b7823c2e5cb58450cd96bd60567fc7bfbc57725fbfd8b88` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/README.md`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/README.md) | 2,154 | untracked |
| `9b609b24cf79689ec927246566256ec3839c82fa5064049c207b10d2986c102c` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/diagnosis.json`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/diagnosis.json) | 1,817,943 | untracked |
| `d6b29611e315073bbac57fbc7cf47639bf70b21d8783c627a4945fc8611bcfd7` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/final-qa.json`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/final-qa.json) | 3,504 | untracked |
| `17be4fef98864c8da90aa2ca15877e7d0c28a7ba20dfa8edf81ec4c5d0b4935d` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/preservation.json`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/preservation.json) | 205 | untracked |
| `b718dab24f1c54f8ec085d1a33c2ff75ab3e9b084be45d1f3e577493c11a1336` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/proposal.json`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/proposal.json) | 628 | untracked |
| `20946b83304e684282393ede95d9dab78adc534df90b510167a7345678104689` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/scoped-mypy.ini`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/scoped-mypy.ini) | 43 | untracked |
| `779e4cf2a2c07582c0460343c5ce389027dc8ad78faf37776fd358ae2b166087` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/stat-cache-proof.json`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/stat-cache-proof.json) | 1,482 | untracked |
| `9a6d552a3c7b34e31e493c1cf5cc3a4766071990b4262d0604c763ff5fb0ec1e` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2-result.json`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2-result.json) | 1,562 | untracked |
| `2f70bc8cb463f04255b69fb6e788eade4b489b48ef0ab1d22beac6e08bb1538e` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2.stdout.bin`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2.stdout.bin) | 1,083 | untracked |
| `8c4e04514285159993d567f43fb9daffc81c3c196964253718c66cc262286173` | [`docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-proposal.patch`](../../verification-evidence/PUB-V01/pre-gate-5-remediation/typing-proposal.patch) | 3,619 | untracked |

<!-- agent-review-binding:v2
{
  "base_revision": "245c9ed702f9680789c4d9d1a6e13c4a630080d7",
  "review_id": "pub-v01-pre-gate5-plan-2026-10-30-r01",
  "reviewer_role": "Antigravity independent AI assistant session; distinct from Codex work package author",
  "snapshot_path": "docs/review-snapshots/publication-PUB-V01/pub-v01-pre-gate5-plan-2026-10-30-r01.json",
  "subjects": [
    {
      "path": "docs/current.md",
      "sha256": "9d68d02ca5427ce0e2f7b17791c31b8abf424b516c86c96c4b6b4eef2ceabc49",
      "size": 195978,
      "state": "modified"
    },
    {
      "path": "docs/plans/pub-v01-pre-gate-5-remediation-plan.md",
      "sha256": "a228fea2ab96a6d9c2a74756497f6d6a1663707049f271541340c62b59c674ce",
      "size": 18939,
      "state": "untracked"
    },
    {
      "path": "docs/plans/publication-remediation-tasks.md",
      "sha256": "f68c57ea291588ad4426daf9782ec91fa6b73e6c405432ab7acd778cd4e30897",
      "size": 79161,
      "state": "modified"
    },
    {
      "path": "docs/plans/publication-remediation.md",
      "sha256": "75b2095da24578f15823d990c92343fb1a00bb3a023ab81003f1f30d9ccdbd33",
      "size": 89077,
      "state": "modified"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/README.md",
      "sha256": "b40f13549519f81f1b7823c2e5cb58450cd96bd60567fc7bfbc57725fbfd8b88",
      "size": 2154,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/diagnosis.json",
      "sha256": "9b609b24cf79689ec927246566256ec3839c82fa5064049c207b10d2986c102c",
      "size": 1817943,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/final-qa.json",
      "sha256": "d6b29611e315073bbac57fbc7cf47639bf70b21d8783c627a4945fc8611bcfd7",
      "size": 3504,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/preservation.json",
      "sha256": "17be4fef98864c8da90aa2ca15877e7d0c28a7ba20dfa8edf81ec4c5d0b4935d",
      "size": 205,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/proposal.json",
      "sha256": "b718dab24f1c54f8ec085d1a33c2ff75ab3e9b084be45d1f3e577493c11a1336",
      "size": 628,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/scoped-mypy.ini",
      "sha256": "20946b83304e684282393ede95d9dab78adc534df90b510167a7345678104689",
      "size": 43,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/stat-cache-proof.json",
      "sha256": "779e4cf2a2c07582c0460343c5ce389027dc8ad78faf37776fd358ae2b166087",
      "size": 1482,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2-result.json",
      "sha256": "9a6d552a3c7b34e31e493c1cf5cc3a4766071990b4262d0604c763ff5fb0ec1e",
      "size": 1562,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-attempt2.stdout.bin",
      "sha256": "2f70bc8cb463f04255b69fb6e788eade4b489b48ef0ab1d22beac6e08bb1538e",
      "size": 1083,
      "state": "untracked"
    },
    {
      "path": "docs/verification-evidence/PUB-V01/pre-gate-5-remediation/typing-proposal.patch",
      "sha256": "8c4e04514285159993d567f43fb9daffc81c3c196964253718c66cc262286173",
      "size": 3619,
      "state": "untracked"
    }
  ],
  "task": "publication-PUB-V01 — Pre-Gate 5 Remediation PLAN",
  "verdict": "PASS WITH NON-BLOCKING NOTES"
}
-->
