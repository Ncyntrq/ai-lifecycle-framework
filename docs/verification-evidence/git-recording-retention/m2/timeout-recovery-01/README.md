# M2 timeout recovery 01

Technical timeout diagnosis and one retry are separately authorized by the human.
[Admission, scope and budget](admission.json), [pre-operation inventory](baseline.json),
[exact process-local adapter](recover.py).

The fixed technical subprocess timeout is in scripts/check_git_whitespace.py
Git.run and is used by prepare_exact_candidate.prepare. No fixed 30-second rule
was found in the applicable governance contracts. No on-disk helper, safety rule,
whitespace eligibility, object/size bound, pin or review binding was changed.
The targeted adapter retains a finite 180-second bound only for one destination
index-pack invocation; other calls retain 30 seconds and all other arguments.
Six adapter regression checks PASS; timeout propagation and repeat refusal tested.

Read-only process inventory found no remaining Git/index-pack process. Initial
sandbox CIM access failed; the authorized escalated read completed with no
matching processes. No process was stopped. Old scratch, native FAIL and pack
remain exact. The existence of a pack was not treated as successful preparation.
Underlying delay cause remains unknown.

One retry in a fresh envelope completed PASS/0. Index-pack native exit 0 after
2.125 seconds; the adapter was unconditionally removed. New manifest SHA-256:
9cbd6b707649121256086107e2799f2b08c7cece559b1b4330595d5b29e7f901.
It binds exactly 1,151 files of the prior frozen seed. Old failed envelopes and
all earlier budgets remain intact. Timeout recovery budget is now 1/1 SPENT;
the separate classification-only remainder is unchanged.

External execution/evidence root: the prior task root plus timeout-recovery-01.
Six exact gates are in progress against this one frozen manifest. Final receipts
and later canonical handoffs live outside that frozen candidate, without a hash
cycle. They are separately identified evidence, not retroactive changes to its
selected bytes or a Git recording allowlist. No implicit retry on any failed gate.

No M3, canonical staging/commit, DB, Gate5, remote or publication.
SECURITY HOLD ACTIVE. Independent migration review and human acceptance remain
separate from implementation, checks and the later READY_FOR_REVIEW boundary.

## Latest result: mandatory cached-gate stop

**BLOCKED; not READY_FOR_REVIEW.** [Executed results](result.json),
[lossless native execution archive](native-execution.tar.gz),
[fresh restore and prior-envelope preservation](recovery-qa.json).

Preparation, preflight, retention, governance and postflight PASS. Cached gate
ERROR/2 because Git emits Filename too long for .gitattributes lookup under the
current candidate root. Worktree gate NOT RUN after the mandatory error. No
stderr suppression, config change, helper patch, repair or second retry. Timeout
budget 1/1 spent; all older budget/history unchanged. Separate exact authority
is needed for a Windows path/environment remedy or fresh shorter-root candidate.

The earlier in-progress prose records execution admission; this final result
governs resume. Independent review/acceptance remains pending; SECURITY HOLD ACTIVE.
