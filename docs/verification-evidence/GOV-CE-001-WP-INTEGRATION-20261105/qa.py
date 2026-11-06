"""Offline integration QA; static document evidence, never an agent/runtime pilot."""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKET = Path(__file__).resolve().parent
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
parser = argparse.ArgumentParser()
parser.add_argument("--output", required=True)
parser.add_argument("--require-governance", action="store_true")
args = parser.parse_args()
output = PACKET / args.output
assert output.parent == PACKET and not output.exists(), "Retain each result separately"
issues = []


def meta(raw):
    return {"sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)}


def git(*command):
    return subprocess.check_output(["git", *command], cwd=ROOT, env=ENV)


def anchors(text):
    result = set(re.findall(r'<a\s+id="([^"]+)"', text))
    for heading in re.findall(r"^#{1,6}\s+(.+)$", text, re.M):
        heading = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading)
        slug = heading.lower().replace(" ", "-")
        result.add("".join(c for c in slug if c in "-_" or c.isalnum()))
    return result


baseline = json.loads((PACKET / "baseline.json").read_text(encoding="utf-8"))
operations = json.loads((PACKET / "edits.json").read_text(encoding="utf-8"))
subjects = baseline["subjects"]
preserved = []
changed = []
fragments = {}
for rel, expected in baseline["files"].items():
    path = ROOT / rel
    if not path.is_file():
        issues.append([rel, "baseline path missing"])
        continue
    raw = path.read_bytes()
    if rel in subjects:
        before = (PACKET / subjects[rel]).read_bytes()
        current = raw
        steps = [op for op in operations if op["path"] == rel]
        for step in reversed(steps):
            old = base64.b64decode(step["old_base64"])
            new = base64.b64decode(step["new_base64"])
            if current.count(new) != 1:
                issues.append([rel, "changed span missing or ambiguous"])
                break
            current = current.replace(new, old, 1)
        if current != before or meta(before) != expected:
            issues.append([rel, "subject not exactly reversible to baseline"])
        if raw == before:
            issues.append([rel, "planned integration path unchanged"])
        changed.append(rel)
        fragments[rel] = "\n".join(
            base64.b64decode(op["new_base64"]).decode("utf-8") for op in steps
        )
    elif meta(raw) == expected:
        preserved.append(rel)
    else:
        issues.append([rel, "protected baseline bytes changed"])

for path in PACKET.glob("*.md"):
    fragments[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8")
links = 0
for rel, content in fragments.items():
    raw = (ROOT / rel).read_bytes()
    raw.decode("utf-8", errors="strict")
    if not raw.endswith(b"\n"):
        issues.append([rel, "missing final newline"])
    for number, line in enumerate(content.splitlines(), 1):
        if line.endswith((" ", "\t")):
            issues.append([rel, number, "new trailing whitespace"])
    for target in re.findall(r"(?<!!)\[[^\]]*\]\(([^)]+)\)", content):
        if re.match(r"[a-zA-Z]+:", target):
            continue
        local, _, anchor = target.partition("#")
        path = (ROOT / rel).parent / local if local else ROOT / rel
        links += 1
        # Only this invocation's output may be absent while checking its links.
        if path.resolve() == output.resolve():
            continue
        if not path.is_file():
            issues.append([rel, target, "missing local target"])
        elif anchor and anchor not in anchors(path.read_text(encoding="utf-8")):
            issues.append([rel, target, "missing anchor"])

proposal = (PACKET / subjects["docs/plans/gov-ce-001-work-package-amendment.md"]).read_text(encoding="utf-8")
protocol = (ROOT / "docs/agent/continuous_execution.md").read_text(encoding="utf-8")
for number in (1, 2, 3):
    accepted = proposal.split(f"### P{number} — ", 1)[1].split("\n### P", 1)[0].strip()
    if accepted not in protocol:
        issues.append([f"P{number}", "accepted normative body changed or omitted"])

cases = json.loads((PACKET / "scenarios.json").read_text(encoding="utf-8"))["cases"]
if len({case["id"] for case in cases}) != len(cases) or len(cases) < 28:
    issues.append(["static scenarios", "missing/duplicate case coverage"])
coverage = set()
for case in cases:
    coverage.add(case["clause"])
    if not all(case.get(k) for k in ("case", "expected", "reason", "source", "assessment")):
        issues.append([case["id"], "incomplete author assessment"])
    if case["assessment"] != "COMPATIBLE":
        issues.append([case["id"], "unresolved scenario"])
    rel, _, anchor = case["source"].partition("#")
    if not (ROOT / rel).is_file() or anchor not in anchors((ROOT / rel).read_text(encoding="utf-8")):
        issues.append([case["id"], "invalid normative source"])
if coverage != {f"P{n}" for n in range(1, 7)}:
    issues.append(["coverage", sorted(coverage)])

for rel in ("docs/current.md", "docs/agent/current_stage.md"):
    text = (ROOT / rel).read_text(encoding="utf-8")
    current = text.split("<!-- gov-ce-wp-integration-20261105:start -->", 1)[1].split("<!-- gov-ce-wp-integration-20261105:end -->", 1)[0]
    for token in ("gov-ce-001-work-package-amendment.md", "READY_FOR_REVIEW", "distinct reviewer", "read-only", "M1 remain ACCEPTED", "No runtime pilot, M2/M3", "SECURITY HOLD ACTIVE"):
        if token not in current:
            issues.append([rel, "resume route missing", token])
    if text.index("gov-ce-wp-integration-20261105:start") > text.index("gov-ce-wp-amendment-20261105:start"):
        issues.append([rel, "current pointer follows historical disposition"])
current_plan = (ROOT / "docs/plans/gov-ce-001-work-package-amendment.md").read_text(encoding="utf-8")
for token in ("Tôi ủy quyền triển khai toàn bộ P1–P6", "No existing\ntask review gate is relocated", "separate", "read-only review", "SECURITY HOLD ACTIVE"):
    if token not in current_plan:
        issues.append(["canonical resume", "missing evidence", token])
m1 = (ROOT / "docs/plans/git-recording-evidence-retention.md").read_text(encoding="utf-8")
if "**MILESTONE 1 IS ACCEPTED.**" not in m1:
    issues.append(["M1 acceptance", "canonical acceptance missing"])
for rel, token in (("docs/agent/task_routing.md", "new v2 evidence record and durable archive"), ("docs/plans/execution-workflow.md", "new bound v2 record/durable archive")):
    if token not in (ROOT / rel).read_text(encoding="utf-8"):
        issues.append([rel, "active recording reference not v2"])

head = git("rev-parse", "HEAD").decode().strip()
branch = git("branch", "--show-current").decode().strip()
index = ROOT / git("rev-parse", "--git-path", "index").decode().strip()
if (head, branch, meta(index.read_bytes())) != (baseline["head"], baseline["branch"], baseline["index"]):
    issues.append(["Git", "HEAD/branch/raw-index changed"])
actual = set(git("ls-files", "--cached", "--others", "--exclude-standard", "-z").decode().rstrip("\0").split("\0"))
prefix = PACKET.relative_to(ROOT).as_posix() + "/"
unexpected = sorted(p for p in actual - set(baseline["files"]) if not p.startswith(prefix))
if unexpected:
    issues.append(["unexpected new paths", unexpected])
whitespace_command = ["git", "diff", "--check", "--", *sorted(subjects)]
whitespace = subprocess.run(whitespace_command, cwd=ROOT, env=ENV, capture_output=True)
if whitespace.returncode:
    issues.append(["tracked whitespace", whitespace.returncode])

governance = {"status": "PENDING", "scope": "not required in preflight QA"}
if args.require_governance:
    try:
        run = json.loads((PACKET / "governance-handoff-run.json").read_text(encoding="utf-8"))
        report = json.loads((PACKET / "governance-handoff.json").read_text(encoding="utf-8"))
        governance = {"status": report["status"], "native_exit": run["exit_code"],
                      "snapshots": len(report["snapshots"]),
                      "warnings": sum(f["severity"] == "WARNING" for f in report["findings"])}
        for name, expected in run["outputs"].items():
            if meta((PACKET / name).read_bytes()) != expected:
                issues.append(["governance output hash mismatch", name])
        if report["status"] != "PASS" or run["exit_code"] != 0:
            issues.append(["final governance", governance])
    except (OSError, ValueError, KeyError) as error:
        issues.append(["final governance", str(error)])

manifest_paths = sorted(set(subjects) | {
    p.relative_to(ROOT).as_posix() for p in PACKET.rglob("*")
    if p.is_file() and p != output and "__pycache__" not in p.parts
})
result = {
    "status": "FAIL" if issues else "PASS", "exit_code": int(bool(issues)),
    "role": "implementer self-check; not independent review",
    "head": head, "branch": branch, "index": meta(index.read_bytes()),
    "baseline_files": len(baseline["files"]), "protected_files_unchanged": len(preserved),
    "reversible_subjects": changed, "edit_operations": len(operations),
    "local_links_checked": links, "static_scenarios": len(cases), "coverage": sorted(coverage),
    "resume_test": "fresh on-disk reads; no new agent/session/runtime pilot",
    "governance": governance, "unexpected_paths": unexpected,
    "tracked_whitespace": {"command": whitespace_command, "exit_code": whitespace.returncode,
                           "stdout": whitespace.stdout.decode("utf-8", errors="replace"),
                           "stderr": whitespace.stderr.decode("utf-8", errors="replace")},
    "issues": issues, "subjects": {p: meta((ROOT / p).read_bytes()) for p in manifest_paths},
}
output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in result.items() if k != "subjects"}, indent=2))
raise SystemExit(result["exit_code"])
