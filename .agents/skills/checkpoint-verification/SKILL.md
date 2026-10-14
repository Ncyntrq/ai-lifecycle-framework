---
name: checkpoint-verification
description: Verify code ready for testing, review, or delivery with executed static checks, affected tests, migration checks, and Definition of Done evidence; report blocked checks without claiming approval.
---

# Checkpoint verification

Resolve paths from the repository root. Read `AGENTS.md`, `docs/current.md`, and
the active ExecPlan before judging readiness.

1. Inspect Git status and staged/unstaged diffs; identify the exact contents being
   verified, affected tests, architecture invariants, and protected changes.
2. Run appropriate affected tests and static checks. For full standard verification
   execute `& .\scripts\verify.ps1` in Windows PowerShell 5.1 (no PowerShell 7 required);
   invocation/exit details are in `.agent/PLANS.md`. Database checks require an explicit
   `-DevelopmentTestDatabaseTarget` matching a confirmed development/test target;
   connectivity alone is not safety. Do not autoformat or alter code to hide failures.
3. When persistence is relevant, use `database-migration-safety` to assess the
   chain, model/migration parity, provenance, and required preservation tests.
   The runner reads metadata and revisions; it does not test migration roundtrips.
4. Compare executed results against the ExecPlan's behavioral Definition of Done.
   Include contract, architecture, and real PostgreSQL evidence as applicable;
   green tests do not close unaddressed review findings.
5. Report each step as PASS, FAIL, or SKIPPED with its command, exit code and
   concise useful output. Retain exact failing test/check names and error details
   without publishing credentials. Distinguish earlier runs from this run.
6. If infrastructure is missing, record the failed preflight and dependent skips.
   Run a database-independent subset when useful, labeling it partial. Do not
   provision/reset/stamp/downgrade a database just to obtain a green run.
7. Update the ExecPlan's Verification Results and `docs/current.md`, preserving
   implementation/remediation/review status. Identify the exact remaining action.

Never claim human approval, full PASS with skipped required checks, automatic
skill invocation, or a new commit without observed evidence. This skill does not
authorize remediation excluded by the user's task or automatic staging/commits.
