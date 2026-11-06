"""Bounded offline verification and new selected-candidate preparation only."""
import datetime
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

import migrate as migration

ep = migration.ep
ROOT, OLD = migration.ROOT, migration.OLD
OUT = migration.OUT / "candidate-attempt-4"
WORK = ROOT / ".tmp/gov-ep-validation-4"
PYTHON = ROOT / ".venv/Scripts/python.exe"
save, git = migration.save, migration.git


def run(name, command, cwd=ROOT):
    env = dict(os.environ)
    for key in list(env):
        if key.startswith(("PYTHON", "PYTEST", "UV_", "AI_LIFECYCLE_M2_")):
            env.pop(key)
    env.pop("DATABASE_URL", None)
    env.pop("VIRTUAL_ENV", None)
    cache = WORK / ("bytecode-" + uuid.uuid4().hex)
    cache.mkdir(parents=True)
    temp = WORK / ("temp-" + uuid.uuid4().hex)
    temp.mkdir()
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=str(cache),
               PYTHONNOUSERSITE="1", UV_OFFLINE="1", UV_CACHE_DIR=str(ROOT / ".tmp/gov-ep-uv-cache"),
               UV_PROJECT_ENVIRONMENT=str(ROOT / ".venv"), TEMP=str(temp), TMP=str(temp))
    command = [str(c) for c in command]
    print("Running", name, flush=True)
    started = datetime.datetime.now(datetime.UTC).isoformat()
    proc = subprocess.run(command, cwd=cwd, env=env, capture_output=True)
    record = {"command": command, "cwd": str(cwd), "started_at": started,
              "completed_at": datetime.datetime.now(datetime.UTC).isoformat(),
              "native_exit_code": proc.returncode, "bytecode_prefix": str(cache),
              "bytecode_empty": not any(cache.iterdir()), "raw_streams": {}}
    for label, raw in (("stdout", proc.stdout), ("stderr", proc.stderr)):
        packed = gzip.compress(raw, mtime=0)
        path = OUT / "checks" / (name + "." + label + ".gz")
        save(path, packed)
        record["raw_streams"][label] = {"path": path.relative_to(ROOT).as_posix(),
                                       "original_sha256": ep.sha(raw), "original_size": len(raw),
                                       "stored_sha256": ep.sha(packed)}
    save(OUT / "checks" / (name + ".json"), record)
    ep.need(record["bytecode_empty"], "bytecode written")
    print(name, "exit", proc.returncode, flush=True)
    return proc


def checks():
    runs = [
        ("package", [PYTHON, "-B", "scripts/check_evidence_package.py", "--manifest", ep.MANIFEST,
                     "--extract", WORK / "extracted"]),
        ("pytest", ["uv", "run", "--no-sync", "pytest", "tests/unit/test_evidence_package.py",
                    "-q", "--tb=short", "--basetemp=" + str(WORK / "pytest"), "-p", "no:cacheprovider"]),
        ("ruff-lint", ["uv", "run", "--no-sync", "ruff", "check",
                       "scripts/check_evidence_package.py", "tests/unit/test_evidence_package.py"]),
        ("ruff-format", ["uv", "run", "--no-sync", "ruff", "format", "--check",
                         "scripts/check_evidence_package.py", "tests/unit/test_evidence_package.py"]),
        ("governance", [PYTHON, "-B", "scripts/check_agent_state.py"]),
    ]
    for name, command in runs:
        proc = run(name, command)
        ep.need(proc.returncode == 0, name + " failed")
    extracted = {n: (WORK / "extracted" / n).read_bytes() for n in ep.PINS}
    ep.validate_payloads(extracted)
    save(OUT / "extraction-check.json", {"status": "PASS", "files": {
        n: {"size": len(raw), "sha256": ep.sha(raw)} for n, raw in extracted.items()}})


def candidate():
    old = json.loads((OLD / "manifest.json").read_bytes())
    migration.old_candidate()
    seed = WORK / "selected-source"
    ep.need(not seed.exists(), "selected-source already exists")
    ep.need(not (WORK / "candidate").exists(), "candidate already exists")
    # Freeze all task outputs existing at this point, before any disposable index write.
    additions = [p.relative_to(ROOT).as_posix() for p in migration.OUT.rglob("*") if p.is_file()]
    additions += [migration.PLAN, "scripts/check_evidence_package.py", "tests/unit/test_evidence_package.py"]
    replacements = {ep.SOURCE + "/" + n for n in ep.SUCCESSORS}
    files = {p: (OLD / "repo" / p).read_bytes() for p in old["files"]}
    files.update({p: (ROOT / p).read_bytes() for p in additions + sorted(replacements)})
    modes = {p: old["files"].get(p, {}).get("mode", "100644") for p in files}
    mapping = {p: {"role": "successor" if p in replacements else "task-addition" if p in additions else "frozen-base",
                   "before_sha256": old["files"].get(p, {}).get("sha256"),
                   "sha256": ep.sha(raw), "size": len(raw), "mode": modes[p]}
               for p, raw in sorted(files.items())}
    ep.need(set(old["files"]) <= set(files), "frozen evidence omitted")
    save(OUT / "inclusion-map.json", {"source_manifest_sha256": ep.CANDIDATE_PIN,
         "source_tree": ep.TREE, "files": mapping,
         "post_freeze_evidence": "inclusion-map, preparation/preflight/gate reports, comparison, preservation and final handoff are outside the frozen subject"})
    # The inclusion map itself is metadata about the selection, not a recursive member.
    seed.mkdir(parents=True)
    git(seed, "init", "--template=")
    pack = git(OLD / "repo", "pack-objects", "--stdout", "--revs",
               data=(old["head"] + "\n" + old["tree"] + "\n").encode())
    git(seed, "index-pack", "--stdin", data=pack)
    git(seed, "update-ref", "HEAD", old["head"])
    git(seed, "read-tree", old["tree"])
    for p, raw in files.items():
        path = seed / p
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        if p in replacements or p in additions:
            oid = git(seed, "hash-object", "-w", "--stdin", data=raw).decode().strip()
            git(seed, "update-index", "--add", "--cacheinfo", modes[p], oid, p)
    proc = run("prepare", [PYTHON, "-B", ROOT / "scripts/prepare_exact_candidate.py", "prepare",
                           "--source", seed, "--destination", WORK / "candidate"])
    ep.need(proc.returncode == 0, "canonical preparation failed")
    mpath = WORK / "candidate/manifest.json"
    actual = json.loads(mpath.read_bytes())
    ep.need({p: v["sha256"] for p, v in actual["files"].items()} ==
            {p: ep.sha(raw) for p, raw in files.items()}, "new selected bytes differ")
    save(OUT / "candidate-manifest.json", mpath.read_bytes())
    save(OUT / "candidate-preparation.json", (WORK / "candidate/preparation.json").read_bytes())
    print("PASS: prepared", len(files), "selected files", flush=True)


def preflight():
    root = WORK / "candidate/repo"
    manifest = WORK / "candidate/manifest.json"
    proc = run("preflight", [PYTHON, "-B", root / "scripts/prepare_exact_candidate.py", "preflight",
                            "--root", root, "--manifest", manifest,
                            "--manifest-sha256", ep.sha(manifest.read_bytes()),
                            "--report", OUT / "candidate-preflight.json"], root)
    ep.need(proc.returncode == 0, "new candidate preflight failed")


def gate(mode):
    root = WORK / "candidate/repo"
    proc = run("gate-" + mode, [PYTHON, "-B", "scripts/check_git_whitespace.py", "--" + mode, "--json"], root)
    report = json.loads(proc.stdout)
    save(OUT / ("gate-" + mode + ".json"), report)
    ep.need(proc.returncode == report["exit_code"] == 0, "candidate gate failed")


if __name__ == "__main__":
    action = sys.argv[1]
    if action in {"worktree", "cached"}:
        gate(action)
    else:
        {"checks": checks, "candidate": candidate, "preflight": preflight}[action]()
