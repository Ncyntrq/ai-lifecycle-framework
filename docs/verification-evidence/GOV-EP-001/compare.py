"""Read-only finding comparison; write only a new task-owned comparison record."""
import collections
import json
import re

import migrate as migration

ep, ROOT, OUT = migration.ep, migration.ROOT, migration.OUT
CANDIDATE_RESULTS = OUT / "candidate-attempt-4"
old_path = ROOT / (
    "docs/verification-evidence/GOV-ISO-001/host-admin-runs/"
    "verify-20261021T145105Z-c9d47556bef8/"
    "run-5ad489dd1d57498f96fb90c7534b8a2b/12-Index-whitespace-policy.log"
)
old = json.loads(old_path.read_bytes())
manifest, retained, raw_manifest = ep.validate_manifest(ROOT, ROOT / ep.MANIFEST)
ep.validate_references(ROOT, manifest, raw_manifest)
eligible = [f for f in old["findings"] if f["classification"] == "eligible"]
ineligible = [f for f in old["findings"] if f["classification"] == "ineligible"]
ep.need(len(eligible) == 58 and len(ineligible) == 7119, "old diagnosis differs")
ep.need(not any("redact" in json.dumps(f).lower() for f in old["findings"]),
        "finding comparison unavailable due to redaction")
ep.need(old["exit_code"] == 1 and old["raw"]["exit_code"] == 2, "old verdict differs")
expected = {(ep.SOURCE + "/" + n, line)
            for n, raw in retained.items() if n.endswith(".json") or n == "SHA256SUMS.txt"
            for line, text in enumerate(raw.split(b"\n"), 1) if text.endswith(b"\r")}
actual = {(f["path"], f["line"]) for f in ineligible}
ep.need(len(actual) == len(ineligible) and actual == expected, "old findings not fully accounted for")
ep.need(all(f["proof"] is None and f["type"] == "trailing whitespace" for f in ineligible),
        "unexpected old finding type/proof")
results = {}
for mode in ("worktree", "cached"):
    new = json.loads((CANDIDATE_RESULTS / ("gate-" + mode + ".json")).read_bytes())
    fresh_eligible = [f for f in new["findings"] if f["classification"] == "eligible"]
    # Worktree compares index to worktree; a byte-exact candidate has no delta.
    # Cached compares HEAD to selected index, where historical findings persist.
    expected_eligible = eligible if mode == "cached" else []
    ep.need(sorted(map(ep.json_bytes, fresh_eligible)) == sorted(map(ep.json_bytes, expected_eligible)),
            "historical finding classification/proof changed")
    ep.need(len(new["findings"]) == len(expected_eligible) and new["status"] == "PASS" and new["exit_code"] == 0,
            "new candidate still has blocking findings")
    ep.need(not new["errors"] and new["integrity"]["status"] == "PASS", "new integrity failed")
    results[mode] = {"policy_exit": new["exit_code"], "raw_git_exit": new["raw"]["exit_code"],
                     "eligible": len(fresh_eligible), "ineligible": 0,
                     "unchanged_eligible_findings_and_proofs": True}
old_worktree_path = old_path.with_name("11-Working-tree-whitespace-policy.log")
old_worktree = json.loads(old_worktree_path.read_bytes())
ep.need(old_worktree["findings"] == [] and old_worktree["exit_code"] == 0
        and old_worktree["raw"]["exit_code"] == 0, "old worktree delta differs")

mapping = json.loads((CANDIDATE_RESULTS / "inclusion-map.json").read_bytes())["files"]
frozen = json.loads((migration.OLD / "manifest.json").read_bytes())["files"]
replacements = {ep.SOURCE + "/" + n for n in ep.SUCCESSORS}
ep.need(set(frozen) <= set(mapping), "old selected path omitted")
ep.need(all(mapping[p]["sha256"] == frozen[p]["sha256"] for p in frozen if p not in replacements),
        "unrelated frozen selected byte changed")
ep.need(all(mapping[p]["role"] == "successor" for p in replacements), "substitution not explicit")

checked_text = []
for path in [ROOT / migration.PLAN, ROOT / "scripts/check_evidence_package.py",
             ROOT / "tests/unit/test_evidence_package.py", *OUT.rglob("*"),
             *(ROOT / ep.SOURCE / n for n in ep.SUCCESSORS)]:
    if path.is_file() and path.suffix in {".md", ".py", ".json", ".txt"}:
        text = ep.ordinary_text(path.read_bytes())
        checked_text.append(path.relative_to(ROOT).as_posix())
        if path.suffix == ".md" and path.parent == ROOT / ep.SOURCE:
            for link in re.findall(r"\]\(([^)]+)\)", text):
                ep.need((path.parent / link).is_file(), "broken successor Markdown link")

migration.save(OUT / "comparison.json", {
    "status": "PASS", "old_report_path": old_path.relative_to(ROOT).as_posix(),
    "old_report_stored_sha256": ep.sha(old_path.read_bytes()),
    "old_report_limitation": "Historical log has harness redactions outside findings. No original log reconstructed. All 7,177 finding/proof objects are unredacted; old ineligible line coordinates independently match retained original bytes.",
    "old_full_run_remains": "FAIL; no full verification executed by GOV-EP-001",
    "accounted_old_ineligible": len(actual),
    "per_original_file": dict(collections.Counter(f["path"] for f in ineligible)),
    "gates": results, "frozen_base_paths_preserved": len(frozen) - len(replacements),
    "successor_paths": sorted(replacements), "total_selected_paths": len(mapping),
    "text_files_utf8_lf_pass": sorted(checked_text), "successor_links": "PASS",
})
print("PASS: all 7,119 old findings accounted for; 58 eligible findings/proofs unchanged")
