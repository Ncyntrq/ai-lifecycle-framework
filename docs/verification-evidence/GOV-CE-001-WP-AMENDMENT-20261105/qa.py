"""Offline author QA for this proposal; writes only this packet's qa.json."""

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKET = Path(__file__).resolve().parent
PROPOSAL = "docs/plans/gov-ce-001-work-package-amendment.md"
SHARED = {
    "docs/current.md": "current.before.bin",
    "docs/agent/current_stage.md": "stage.before.bin",
    "docs/plans/continuous-execution-governance.md": "plan.before.bin",
}
ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
issues = []


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, env=ENV)


def anchors(content):
    result = set(re.findall(r'<a\s+id="([^"]+)"', content))
    for heading in re.findall(r"^#{1,6}\s+(.+)$", content, re.M):
        slug = heading.lower().replace(" ", "-")
        result.add("".join(c for c in slug if c in "-_" or c.isalnum()))
    return result


baseline = json.loads((PACKET / "baseline.json").read_text(encoding="utf-8"))
fragments = {}
preserved = 0
pattern = re.compile(
    rb"\r?\n<!-- gov-ce-wp-amendment-20261105:start -->\r?\n"
    rb".*?<!-- gov-ce-wp-amendment-20261105:end -->\r?\n(?:\r?\n)?",
    re.S,
)
for rel, expected in baseline["files"].items():
    path = ROOT / rel
    if not path.is_file():
        issues.append([rel, "missing baseline file"])
        continue
    raw = path.read_bytes()
    if rel in SHARED:
        matches = list(pattern.finditer(raw))
        if len(matches) != 1:
            issues.append([rel, "expected one additive handoff block"])
            continue
        match = matches[0]
        fragments[rel] = match.group().decode("utf-8")
        raw = raw[: match.start()] + raw[match.end() :]
        if raw != (PACKET / SHARED[rel]).read_bytes():
            issues.append([rel, "raw before snapshot mismatch"])
    if digest(raw) != expected["sha256"] or len(raw) != expected["size"]:
        issues.append([rel, "pre-existing bytes changed"])
    else:
        preserved += 1

new_docs = [PROPOSAL, str((PACKET / "README.md").relative_to(ROOT)).replace("\\", "/")]
for rel in new_docs:
    fragments[rel] = (ROOT / rel).read_text(encoding="utf-8")
links = 0
for rel, content in fragments.items():
    raw = (ROOT / rel).read_bytes()
    raw.decode("utf-8", errors="strict")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        issues.append([rel, "final newline"])
    for number, line in enumerate(content.splitlines(), 1):
        if line.endswith((" ", "\t")):
            issues.append([rel, number, "trailing whitespace"])
    for target in re.findall(r"(?<!!)\[[^\]]*\]\(([^)]+)\)", content):
        if re.match(r"[a-zA-Z]+:", target):
            continue
        local, _, anchor = target.partition("#")
        path = (ROOT / rel).parent / local if local else ROOT / rel
        links += 1
        if path.resolve() == (PACKET / "qa.json").resolve():
            continue  # This invocation writes that output after validation.
        if not path.is_file():
            issues.append([rel, target, "missing local target"])
        elif anchor and anchor not in anchors(path.read_text(encoding="utf-8")):
            issues.append([rel, target, "missing local anchor"])

scenario = json.loads((PACKET / "scenarios.json").read_text(encoding="utf-8"))
cases = scenario["cases"]
if [c["id"] for c in cases] != [f"S{i:02}" for i in range(1, 21)]:
    issues.append(["scenarios", "expected 20 unique ordered cases"])
proposal = (ROOT / PROPOSAL).read_text(encoding="utf-8")
for case in cases:
    if case["clause"] not in anchors(proposal):
        issues.append([case["id"], "missing proposal clause"])
    if not all(case.get(k) for k in ("case", "current", "proposed", "assessment")):
        issues.append([case["id"], "incomplete author assessment"])

for rel in ("docs/current.md", "docs/agent/current_stage.md"):
    fragment = fragments.get(rel, "")
    for required in (
        "gov-ce-001-work-package-amendment.md",
        "READY_FOR_REVIEW",
        "distinct reviewer",
        "M1 remain ACCEPTED",
        "No M2/M3",
        "SECURITY HOLD ACTIVE",
    ):
        if required not in fragment:
            issues.append([rel, "resume navigation missing", required])
m1 = (ROOT / "docs/plans/git-recording-evidence-retention.md").read_text(encoding="utf-8")
if "**MILESTONE 1 IS ACCEPTED.**" not in m1:
    issues.append(["M1", "canonical acceptance not found"])

head = git("rev-parse", "HEAD").decode().strip()
branch = git("branch", "--show-current").decode().strip()
index = ROOT / git("rev-parse", "--git-path", "index").decode().strip()
index_sha = digest(index.read_bytes())
if (head, branch, index_sha) != (
    baseline["head"], baseline["branch"], baseline["index_sha256"]
):
    issues.append(["Git", "HEAD/branch/raw index drift"])
actual = set(
    git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    .decode()
    .rstrip("\0")
    .split("\0")
)
prefix = PACKET.relative_to(ROOT).as_posix() + "/"
unexpected = sorted(
    p for p in actual - set(baseline["files"])
    if p != PROPOSAL and not p.startswith(prefix)
)
if unexpected:
    issues.append(["unexpected new paths", unexpected])
command = [
    "git", "diff", "--check", "--", "docs/current.md",
    "docs/agent/current_stage.md", "docs/plans/continuous-execution-governance.md",
]
whitespace = subprocess.run(command, cwd=ROOT, env=ENV, capture_output=True)
if whitespace.returncode:
    issues.append(["tracked whitespace", whitespace.returncode])

governance = {"status": "MISSING", "exit_code": None}
try:
    exit_record = json.loads((PACKET / "governance-final-exit.json").read_text(encoding="utf-8"))
    output = json.loads((PACKET / "governance-final.json").read_text(encoding="utf-8"))
    governance = {
        "status": output["status"], "exit_code": exit_record["exit_code"],
        "snapshots": len(output["snapshots"]),
        "warnings": sum(f["severity"] == "WARNING" for f in output["findings"]),
    }
    if output["status"] != "PASS" or exit_record["exit_code"] != 0:
        issues.append(["final governance", governance])
except (OSError, ValueError, KeyError) as error:
    issues.append(["final governance", str(error)])

subjects = sorted(set([PROPOSAL, *SHARED]) | {
    p.relative_to(ROOT).as_posix() for p in PACKET.rglob("*")
    if p.is_file() and p.name != "qa.json" and "__pycache__" not in p.parts
})
manifest = {
    rel: {"sha256": digest((ROOT / rel).read_bytes()), "size": (ROOT / rel).stat().st_size}
    for rel in subjects
}
result = {
    "status": "FAIL" if issues else "PASS", "exit_code": int(bool(issues)),
    "role": "author self-check, not independent review",
    "head": head, "branch": branch, "raw_index_sha256": index_sha,
    "baseline_files": len(baseline["files"]), "preserved_original_files": preserved,
    "shared_additive_only": list(SHARED), "local_links_checked": links,
    "static_cases": len(cases), "runtime_agent_pilots": "NOT EXECUTED",
    "governance": governance, "unexpected_paths": unexpected,
    "tracked_whitespace": {
        "command": command, "exit_code": whitespace.returncode,
        "stdout": whitespace.stdout.decode("utf-8", errors="replace"),
        "stderr": whitespace.stderr.decode("utf-8", errors="replace"),
    },
    "issues": issues, "subjects": manifest,
}
(PACKET / "qa.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: v for k, v in result.items() if k != "subjects"}, indent=2))
raise SystemExit(result["exit_code"])
