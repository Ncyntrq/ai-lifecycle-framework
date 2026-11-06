# A3-STAT-01 documentation QA — 2026-10-26

Scope: [proposed amendment](../../../plans/commit-a-a3-stat-cache-amendment.md),
additive pointers in the canonical COMMIT-A plan/current handoff, and packaging
of existing failure artifacts. No implementation or COMMIT-A retry.

[baseline.json](baseline.json) records all 1,677 original canonical file hashes
and HEAD/raw index/logical-index/staged-patch identities before authoring.
Original plan/current bytes are in [preserved/plan.md](preserved/plan.md) and
[preserved/current.md](preserved/current.md); exact insertion bytes are recorded
separately. Removing only those insertions recovers both original hashes.

[documentation-qa.json](documentation-qa.json) records executed stdlib assertions:
UTF-8 without BOM, LF, trailing whitespace/EOF, balanced fences, all authored
relative links/anchors, frozen delta serialization versus index, unchanged
original file inventory/hashes, allowed new-file scope, and native scoped
`git diff --check -- docs/current.md` exit. It also verifies every copied
historical artifact against its package SHA-256/size and original external bytes.

The final canonical governance command is `python -B scripts/check_agent_state.py`
from the canonical repository, with captured stdout/stderr/native exit. The final
QA/reporting update follows the initial structural assertions and precedes final
governance and preservation checks. Artifact hashes/checksums are frozen last.

No adapter/synthetic/application tests, Ruff/mypy, full runner, candidate command,
database connection or Git mutation was executed. The existing A3 FAIL remains
FAIL; the proposed route is unimplemented and untested. These documentation QA
results establish neither independent review nor human adoption or COMMIT-A DONE.
