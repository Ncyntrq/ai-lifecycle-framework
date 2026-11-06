"""Bounded M2-SUPPLEMENT attempt 1 orchestration and durable checks."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import types
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch

import check_git_recording_retention as retention

SOURCE = Path(__file__).absolute().parents[1]
EXTERNAL = Path("E:/m2s-20261105")
ATTEMPT = EXTERNAL / "attempt-01"
JOURNAL = SOURCE / retention.M2 / "attempt-01"
CHECKS = ATTEMPT / "checks"
CACHE = ATTEMPT / "cache"
R5 = retention.M2 + "/r5-binding-recovery-01/R5-consumer-map.json"
TOOLS = (
    "scripts/check_git_recording_retention.py",
    "scripts/run_m2_supplement.py",
    "tests/unit/test_git_recording_retention.py",
)
Json = dict[str, Any]
need = retention.need
identity = retention.identity


def read_json(path: Path) -> Json:
    return retention.decoded(retention.read(path))


def durable(path: Path, data: bytes) -> None:
    retention.no_links(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    retention.no_links(path)
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    need(retention.read(path) == data, "write read-back mismatch: " + str(path))


def save(path: Path, report: Json) -> None:
    durable(path, retention.encoded(report))


def git(*args: str, root: Path = SOURCE, data: bytes | None = None) -> bytes:
    return subprocess.check_output(
        ["git", "--no-optional-locks", "--no-pager", "-c", "core.fsmonitor=false", *args],
        cwd=root,
        input=data,
    )


def inventory(root: Path) -> dict[str, Json]:
    result = {}
    for folder, dirs, files in os.walk(root, followlinks=False):
        parent = Path(folder)
        for name in dirs + files:
            retention.no_link_component(parent / name)
        for name in files:
            path = parent / name
            with path.open("rb") as stream:
                sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
                result[path.relative_to(root).as_posix()] = {
                    "sha256": sha256,
                    "size": path.stat().st_size,
                }
    return result


def usage(root: Path) -> int:
    total = 0
    for folder, dirs, files in os.walk(root, followlinks=False):
        parent = Path(folder)
        for name in dirs + files:
            retention.no_link_component(parent / name)
        total += sum((parent / name).stat().st_size for name in files)
    return total


class Attempt:
    def __init__(self) -> None:
        self.start = read_json(JOURNAL / "start-intent.json")
        self.baseline = self.start["baseline"]
        self.preflight = self.start["preflight"]
        self.deadline = datetime.fromisoformat(self.preflight["deadline_utc"])
        self.cap = self.preflight["cap"]
        self.contract = retention.m2_supplement_contract(SOURCE)
        self.r5 = read_json(SOURCE / R5)

    def guard(self, reserve: int = 0) -> None:
        need(self.start["attempt"] == 1 and self.start["spent_before"] == 0, "attempt identity")
        need(datetime.now(UTC) < self.deadline, "external grant expired")
        retention.no_links(EXTERNAL)
        need(
            EXTERNAL.resolve() == EXTERNAL and not EXTERNAL.is_relative_to(SOURCE), "external root"
        )
        need(self.cap == 10737418240 and usage(EXTERNAL) + reserve < self.cap, "external cap")
        need(shutil.disk_usage(EXTERNAL).free > reserve, "insufficient external disk space")
        need(
            identity(retention.read(SOURCE / R5)) == self.preflight["r5_consumer_map"],
            "R5 consumer evidence drift",
        )
        need(
            identity(retention.read(SOURCE / retention.M2_SCOPE)) == self.preflight["scope"],
            "M2 scope drift",
        )
        done = retention.read(EXTERNAL / "admission/r5-support.done.json")
        need(identity(done) == self.r5["activation_done"], "R5 activation receipt drift")
        for name, expected in retention.decoded(done)["verified_outputs"].items():
            need(identity(retention.read(SOURCE / name)) == expected, "R5 support drift: " + name)
        need(git("rev-parse", "HEAD").decode().strip() == self.baseline["head"], "HEAD drift")
        need(
            identity(retention.read(SOURCE / ".git/index")) == self.baseline["index"], "index drift"
        )
        need(
            identity(git("ls-files", "--stage", "-z")) == self.baseline["logical_index"],
            "index entries",
        )
        need(
            identity(git("config", "--show-origin", "--null", "--list")) == self.baseline["config"],
            "Git config drift",
        )
        need(not git("diff", "--cached", "--binary"), "unexpected staged changes")

    def preserve(self, changed: set[str]) -> None:
        attempt_prefix = JOURNAL.relative_to(SOURCE).as_posix() + "/"
        names = set(
            git("ls-files", "--cached", "--others", "--exclude-standard", "-z").decode().split("\0")
        ) - {""}
        names = {name for name in names if not name.startswith(attempt_prefix)}
        need(
            names - changed == self.baseline["files"].keys() - changed, "workspace inventory drift"
        )
        for name in sorted(names - changed):
            need(
                identity(retention.read(SOURCE / name)) == self.baseline["files"][name],
                "protected source drift: " + name,
            )

    def native(
        self,
        label: str,
        command: list[str],
        *,
        cwd: Path = SOURCE,
        extra_env: dict[str, str] | None = None,
    ) -> tuple[int, bytes]:
        self.guard(64 * 1024 * 1024)
        home = CACHE / label
        home.mkdir()
        bytecode = home / "bytecode"
        bytecode.mkdir()
        env = {
            **os.environ,
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPYCACHEPREFIX": str(bytecode),
            "TEMP": str(home),
            "TMP": str(home),
            "TMPDIR": str(home),
            "GIT_OPTIONAL_LOCKS": "0",
            **(extra_env or {}),
        }
        started = datetime.now(UTC)
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True)
        need(not list(bytecode.iterdir()), "bytecode cache was populated")
        streams = {}
        for stream, raw in (("stdout", result.stdout), ("stderr", result.stderr)):
            packed = gzip.compress(raw, mtime=0)
            path = CHECKS / f"{label}.{stream}.raw.gz"
            durable(path, packed)
            need(gzip.decompress(retention.read(path)) == raw, "native stream round-trip")
            streams[stream] = {"storage": path.name, "raw": identity(raw), "gzip": identity(packed)}
        save(
            CHECKS / f"{label}.receipt.json",
            {
                "command": command,
                "started": started.isoformat(),
                "exit": result.returncode,
                "completed": datetime.now(UTC).isoformat(),
                "streams": streams,
                "tool": identity(retention.read(Path(command[0]))),
                "cwd": str(cwd),
            },
        )
        self.guard()
        print(f"{label} native exit {result.returncode}", flush=True)
        return result.returncode, result.stdout


def prepare(attempt: Attempt) -> None:
    attempt.guard(512 * 1024 * 1024)
    attempt.preserve(set(TOOLS))
    need(not ATTEMPT.exists(), "attempt external root already exists")
    ATTEMPT.mkdir()
    for name in ("prepare-a", "prepare-b", "checks", "cache", "tests", "restore"):
        (ATTEMPT / name).mkdir()
    observed = datetime.fromisoformat(attempt.start["observed_at"])
    for name in ("prepare-a", "prepare-b"):
        attempt.guard(64 * 1024 * 1024)
        retention.prepare(
            SOURCE,
            attempt.contract,
            retention.M2,
            artifact_root=ATTEMPT / name,
            observed_at=observed,
        )
        attempt.preserve(set(TOOLS))
    prepared = ATTEMPT / "prepare-a"
    prepared_files = inventory(prepared)
    need(prepared_files == inventory(ATTEMPT / "prepare-b"), "independent preparation mismatch")
    manifest = prepared / retention.M2 / "provenance.json"
    new = retention.validate(
        SOURCE,
        manifest,
        attempt.contract,
        storage=retention.M2,
        retention_only=True,
        artifact_root=prepared,
    )
    checker = retention.m2_governance(SOURCE, None)
    retention.m2_metadata(SOURCE, checker, new, None)
    support = retention.m2_support(SOURCE, checker)
    old = retention.validate(SOURCE, SOURCE / retention.MANIFEST, retention.load_contract(SOURCE))
    supplement = retention.validate(
        SOURCE,
        SOURCE / retention.SUPPLEMENT / "provenance.json",
        retention.supplement_contract(SOURCE),
        storage=retention.SUPPLEMENT,
    )
    need(len(old.keys() | supplement.keys() | new.keys()) == 738, "main overlap/count")
    lifecycle = old | supplement | new
    need(sum(map(len, lifecycle.values())) == 52877160, "main byte count")
    need(len(support) == 24 and not support.keys() & lifecycle.keys(), "auxiliary count/overlap")
    attempt.guard(64 * 1024 * 1024)
    rehearsal = ATTEMPT / "restore/rehearsal"
    rehearsal.mkdir()
    retention.extract(lifecycle, rehearsal / "lifecycle")
    retention.extract(support, rehearsal / "support")
    for key, payloads in (("lifecycle", lifecycle), ("support", support)):
        need(
            inventory(rehearsal / key) == {n: identity(raw) for n, raw in payloads.items()},
            "rehearsal extraction differs: " + key,
        )
    for name in attempt.contract.substitutions:
        raw = retention.read(prepared / retention.M2 / "prepared" / name)
        need(raw.endswith(b"\n") and b"\r" not in raw, "reference line endings")
        need(all(line == line.rstrip(b" \t") for line in raw.split(b"\n")), "reference whitespace")
    attempt.guard()
    attempt.preserve(set(TOOLS))
    save(
        JOURNAL / "S1-preparation.json",
        {
            "status": "PASS",
            "prepared": prepared_files,
            "manifest": identity(retention.read(manifest)),
            "main_originals": 738,
            "main_bytes": 52877160,
            "support_roundtrips": 24,
            "new_packages": 5,
            "prepared_references": 41,
            "canonical_references_installed": 0,
            "tooling": {name: identity(retention.read(SOURCE / name)) for name in TOOLS},
        },
    )


def checkpoint(attempt: Attempt) -> None:
    rehearsal = read_json(JOURNAL / "S1-preparation.json")
    need(rehearsal["status"] == "PASS", "S1 rehearsal gate")
    for name, expected in rehearsal["tooling"].items():
        need(identity(retention.read(SOURCE / name)) == expected, "tooling changed after rehearsal")
    tools = SOURCE / ".venv/Scripts"
    commands = (
        ("ruff-check", [str(tools / "ruff.exe"), "check", "--no-cache", *TOOLS], None),
        ("ruff-format", [str(tools / "ruff.exe"), "format", "--check", "--no-cache", *TOOLS], None),
        (
            "mypy-strict",
            [
                str(tools / "mypy.exe"),
                "--strict",
                "--no-incremental",
                "--cache-dir",
                str(CACHE / "mypy-results"),
                *TOOLS,
            ],
            None,
        ),
        (
            "pytest-unit",
            [
                str(tools / "python.exe"),
                "-B",
                "-m",
                "pytest",
                "-v",
                "-ra",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(ATTEMPT / "tests/pytest"),
                TOOLS[-1],
            ],
            {"PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"},
        ),
    )
    checked = {}
    platform_evidence = "Native and simulated link cases passed."
    for label, command, env in commands:
        status, stdout = attempt.native(label, command, extra_env=env)
        need(status == 0, "required CP-T gate failed: " + label)
        if label == "pytest-unit" and b" skipped" in stdout:
            skipped = [line for line in stdout.splitlines() if b" SKIPPED [" in line]
            need(
                len(skipped) == 1
                and b"test_actual_symlink_parent_is_rejected" in skipped[0]
                and b"actual symlink creation unavailable" in stdout
                and b"test_reparse_detection_without_platform_privilege PASSED" in stdout,
                "required pytest platform behavior skipped without equivalent evidence",
            )
            platform_evidence = "Native symlink unavailable; simulated Windows reparse guard PASS."
        checked[label] = identity(retention.read(CHECKS / f"{label}.receipt.json"))
    attempt.preserve(set(TOOLS))
    save(
        JOURNAL / "CP-T.json",
        {
            "status": "PASS",
            "checks": checked,
            "preparation": identity(retention.read(JOURNAL / "S1-preparation.json")),
            "tooling": rehearsal["tooling"],
            "DB_and_full_runner": "out of scope",
            "platform_evidence": platform_evidence,
        },
    )


def replace_original(path: Path, expected: Json, prepared: bytes, journal: Path) -> None:
    retention.no_links(path)
    need(path.stat().st_nlink == 1, "hardlinked original")
    need(identity(retention.read(path)) == expected, "original changed before replacement")
    temp = path.with_name(path.name + ".m2-attempt-01")
    need(not temp.exists(), "replacement temporary file exists")
    save(
        journal / "intent.json",
        {
            "target": str(path),
            "original": expected,
            "prepared": identity(prepared),
        },
    )
    durable(temp, prepared)
    need(identity(retention.read(path)) == expected, "original changed before atomic replacement")
    os.replace(temp, path)
    need(retention.read(path) == prepared, "installed reference differs")
    save(journal / "done.json", {"target": str(path), "installed": identity(prepared)})


def promote(attempt: Attempt) -> None:
    gate = read_json(JOURNAL / "CP-T.json")
    need(gate["status"] == "PASS", "CP-T required before promotion")
    preparation = read_json(JOURNAL / "S1-preparation.json")
    need(
        gate["preparation"] == identity(retention.read(JOURNAL / "S1-preparation.json")),
        "CP-T preparation identity",
    )
    for name, expected in gate["tooling"].items():
        need(identity(retention.read(SOURCE / name)) == expected, "tooling drift after CP-T")
    attempt.preserve(set(TOOLS))
    attempt.guard(16 * 1024 * 1024)
    prepared = ATTEMPT / "prepare-a"
    need(inventory(prepared) == preparation["prepared"], "prepared artifacts drift")
    need(not (JOURNAL / "promotion").exists(), "prior promotion intent or effects exist")
    selected = {
        name: expected
        for name, expected in preparation["prepared"].items()
        if name.startswith((retention.M2 + "/retained/", retention.M2 + "/prepared/"))
        or name == retention.M2 + "/provenance.json"
    }
    need(len(selected) == 47, "unexpected promotion artifact count")
    for path in (
        retention.M2 + "/retained",
        retention.M2 + "/prepared",
        retention.M2 + "/provenance.json",
    ):
        need(not retention.local(SOURCE, path).exists(), "promotion output already exists")
    journal = JOURNAL / "promotion"
    save(journal / "package-intent.json", {"new_artifacts": selected})
    order = sorted(selected, key=lambda p: ("/prepared/" in p, "/retained/" not in p, p))
    for name in order:
        attempt.guard()
        data = retention.read(prepared / name)
        need(identity(data) == selected[name], "prepared artifact drift")
        durable(retention.local(SOURCE, name), data)
    save(journal / "package-done.json", {"installed_artifacts": selected})
    retained = retention.validate(
        SOURCE,
        SOURCE / retention.M2 / "provenance.json",
        attempt.contract,
        storage=retention.M2,
        retention_only=True,
    )
    originals = retention.originals(attempt.contract)
    provenance = retention.M2 + "/provenance.json"
    manifest = read_json(SOURCE / provenance)
    for index, name in enumerate(attempt.contract.substitutions, 1):
        attempt.guard()
        ref_path = retention.M2 + "/prepared/" + name
        package = manifest["packages"][originals[name]["bundle"]]["path"]
        for artifact in (provenance, package):
            need(
                identity(retention.read(retention.local(SOURCE, artifact))) == selected[artifact],
                "canonical package or provenance drift",
            )
        ref = retention.read(retention.local(SOURCE, ref_path))
        need(identity(ref) == selected[ref_path], "canonical prepared reference drift")
        need(
            identity(retained[name]) == {k: originals[name][k] for k in ("size", "sha256")},
            "retained original drift",
        )
        replace_original(
            retention.local(SOURCE, name), identity(retained[name]), ref, journal / f"{index:02d}"
        )
    need(
        retention.validate(
            SOURCE,
            SOURCE / retention.M2 / "provenance.json",
            attempt.contract,
            storage=retention.M2,
        )
        == retained,
        "installed storage validation",
    )
    attempt.preserve(set(TOOLS) | set(selected) | set(attempt.contract.substitutions))
    save(
        JOURNAL / "S2.json",
        {
            "status": "PASS",
            "artifacts": selected,
            "installed": list(attempt.contract.substitutions),
            "CP-T": identity(retention.read(JOURNAL / "CP-T.json")),
        },
    )


def compose_current(attempt: Attempt) -> bytes:
    live = retention.read(SOURCE / "docs/current.md")

    def blocks(markers: list[str]) -> bytes:
        values = []
        for name in markers:
            token = name.encode()
            pattern = rb"<!-- " + token + rb":start -->.*?<!-- " + token + rb":end -->"
            matches = re.findall(pattern, live, re.DOTALL)
            need(len(matches) == 1, "missing/ambiguous handoff block: " + name)
            values.append(matches[0] + b"\n\n")
        return b"".join(values)

    base = git("show", "HEAD:docs/current.md")
    m1 = (
        blocks(
            [
                "git-recording-retention-m1-20261105",
                "git-recording-retention-plan-20261105",
                "gov-ce-001",
            ]
        )
        + base
    )
    m2 = (
        blocks(
            [
                "git-recording-retention-m2-reentry-01",
                "git-recording-retention-m2-20261105",
                "bounded-m1-supplement-ready-20261105",
                "gov-ce-wp-integration-20261105",
            ]
        )
        + m1
    )
    need(identity(m1) == attempt.r5["historical_floor"]["approved_M1_current"], "M1 handoff pin")
    need(identity(m2) == attempt.r5["historical_floor"]["old_current"], "M2 handoff pin")
    combined = blocks(attempt.r5["proposed_current"]["new_markers"]) + m2
    need(identity(combined) == attempt.r5["proposed_current"]["identity"], "R5 handoff pin")
    return combined


def exact_selection(attempt: Attempt) -> tuple[dict[str, bytes], dict[str, str]]:
    stage = read_json(JOURNAL / "S2.json")
    need(stage["status"] == "PASS", "S2 required before exact admission")
    checked = read_json(JOURNAL / "CP-T.json")
    need(stage["CP-T"] == identity(retention.read(JOURNAL / "CP-T.json")), "CP-T drift")
    need(set(stage["installed"]) == set(attempt.contract.substitutions), "S2 scope drift")
    attempt.preserve(set(TOOLS) | set(stage["artifacts"]) | set(stage["installed"]))
    old = SOURCE / retention.ROOT / "m2/reentry-01/attempt-04-native.tar.gz"
    with tarfile.open(old, "r:gz") as archive:
        stream = archive.extractfile("inclusion-map.json")
        need(stream is not None, "historical inclusion map missing")
        assert stream is not None
        previous_raw = stream.read(2 * 1024 * 1024)
    need(identity(previous_raw) == attempt.r5["historical_floor"]["map"], "historical floor pin")
    previous = retention.decoded(previous_raw)["selected"]
    selected: dict[str, bytes] = {}
    modes: dict[str, str] = {}
    current = compose_current(attempt)
    prepared = retention.M2 + "/prepared/"
    refs = set(stage["installed"])
    for name, source_pin in attempt.r5["selected_physical"].items():
        raw = (
            current if name == "docs/current.md" else retention.read(retention.local(SOURCE, name))
        )
        expected = (
            stage["artifacts"][prepared + name]
            if name in refs
            else checked["tooling"].get(name, source_pin)
        )
        need(identity(raw) == expected, "R5 physical selection drift: " + name)
        selected[name] = raw
        modes[name] = previous.get(name, {}).get("mode", "100644")
    for name in sorted(set(TOOLS) | set(stage["artifacts"])):
        raw = retention.read(retention.local(SOURCE, name))
        expected = checked["tooling"].get(name) if name in TOOLS else stage["artifacts"][name]
        need(identity(raw) == expected, "successor addition drift: " + name)
        selected[name] = raw
        modes.setdefault(name, "100644")
    need(
        not selected.keys() & attempt.r5["logical_projections"].keys(),
        "physical and logical selection overlap",
    )
    need(set(previous) <= selected.keys(), "historical selection floor omitted")
    retention.names_valid(list(selected))
    return selected, modes


RAW_DIFF = ("diff", "--check", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames")


def longpaths_command(command: list[str], candidate: Path) -> list[str]:
    prefix = [
        "git",
        "--no-pager",
        "-c",
        "protocol.allow=never",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.attributesfile=" + os.devnull,
        "-C",
        str(candidate),
    ]
    if (
        command[: len(prefix)] != prefix
        or tuple(command[len(prefix) : len(prefix) + len(RAW_DIFF)]) != RAW_DIFF
    ):
        return command
    refs = command[len(prefix) + len(RAW_DIFF) :]
    need(
        len(refs) in (0, 2) and all(re.fullmatch(r"[0-9a-f]{40}", ref) for ref in refs),
        "unexpected raw Git comparison arguments",
    )
    return ["git", "-c", "core.longpaths=true", *command[1:]]


def exact_whitespace(candidate: Path, mode: str) -> int:
    name = "scripts/check_git_whitespace.py"
    raw = retention.read(candidate / name)
    module = types.ModuleType("_m2_exact_whitespace")
    module.__file__ = str(candidate / name)
    sys.modules[module.__name__] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    original = subprocess.run
    effective: list[list[str]] = []

    def scoped(command: list[str], *args: Any, **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        replacement = longpaths_command(command, candidate)
        if replacement is not command:
            effective.append(replacement)
        return original(replacement, *args, **kwargs)

    with patch.object(subprocess, "run", scoped):
        result = module.check(candidate, mode)
    result["m2_effective_raw_git"] = effective
    need(result["status"] != "PASS" or len(effective) == 1, "missing scoped raw invocation")
    print(retention.encoded(result).decode(), end="")
    return int(result["exit_code"])


def seed(attempt: Attempt, selected: dict[str, bytes], modes: dict[str, str]) -> Path:
    attempt.guard(2 * 1024 * 1024 * 1024)
    seed_root = ATTEMPT / "seed"
    need(not seed_root.exists() and not (ATTEMPT / "exact").exists(), "exact root already exists")
    seed_root.mkdir()
    git("init", "--template=", root=seed_root)
    head = attempt.baseline["head"]
    packed = git("pack-objects", "--stdout", "--revs", data=(head + "\n").encode())
    git("index-pack", "--stdin", root=seed_root, data=packed)
    git("update-ref", "HEAD", head, root=seed_root)
    rows = []
    for name, raw in sorted(selected.items()):
        durable(retention.local(seed_root, name), raw)
        oid = git("hash-object", "-w", "--stdin", "--no-filters", root=seed_root, data=raw)
        mode = modes[name]
        need(mode in ("100644", "100755"), "unsupported selected mode")
        rows.append(f"{mode} {oid.decode().strip()}\t{name}".encode() + b"\0")
    git("read-tree", "--empty", root=seed_root)
    git("update-index", "-z", "--index-info", root=seed_root, data=b"".join(rows))
    attempt.guard()
    return seed_root


def exact(attempt: Attempt) -> None:
    selected, modes = exact_selection(attempt)
    save(
        JOURNAL / "S3-selection.json",
        {
            "R5_map": attempt.preflight["r5_consumer_map"],
            "selected": {name: identity(raw) for name, raw in selected.items()},
            "modes": modes,
            "logical_projections": attempt.r5["logical_projections"],
        },
    )
    source = seed(attempt, selected, modes)
    envelope = ATTEMPT / "exact"
    manifest = envelope / "manifest.json"
    python = sys.executable
    prepare_script = SOURCE / "scripts/prepare_exact_candidate.py"
    status, _ = attempt.native(
        "E1",
        [
            python,
            "-B",
            str(prepare_script),
            "prepare",
            "--source",
            str(source),
            "--destination",
            str(envelope),
        ],
    )
    if status != 0 or not manifest.is_file():
        save(
            JOURNAL / "E7-status.json",
            {
                "status": "SKIPPED",
                "reason": "E1 did not admit a valid manifest",
                "external_inventory": inventory(ATTEMPT),
            },
        )
        need(False, "E1 exact materialization failed")
    manifest_raw = retention.read(manifest)
    exact_manifest = retention.decoded(manifest_raw)
    manifest_pin = retention.digest(manifest_raw)
    candidate = Path(exact_manifest["root"]).absolute()
    need(
        candidate == envelope / "repo" and exact_manifest["head"] == attempt.baseline["head"],
        "E1 manifest identity",
    )
    need(
        {
            name: {key: row[key] for key in ("sha256", "size")}
            for name, row in exact_manifest["files"].items()
        }
        == {name: identity(raw) for name, raw in selected.items()},
        "E1 materialized selection differs",
    )
    save(
        JOURNAL / "E1.json",
        {
            "status": "PASS",
            "manifest": identity(manifest_raw),
            "tree": exact_manifest["tree"],
            "head": exact_manifest["head"],
        },
    )
    preflight = [
        python,
        "-B",
        str(candidate / "scripts/prepare_exact_candidate.py"),
        "preflight",
        "--root",
        str(candidate),
        "--manifest",
        str(manifest),
        "--manifest-sha256",
        manifest_pin,
    ]
    extract = ATTEMPT / "restore/aggregate"
    commands = (
        ("E2", [*preflight, "--report", str(CHECKS / "E2-report.json")]),
        (
            "E3",
            [
                python,
                "-B",
                str(candidate / "scripts/check_git_recording_retention.py"),
                "--gov-ce-supplement",
                "--m2-supplement",
                "--exact-manifest",
                str(manifest),
                "--exact-manifest-sha256",
                manifest_pin,
                "--extract",
                str(extract),
            ],
        ),
        ("E4", [python, "-B", str(candidate / "scripts/check_agent_state.py"), "--json"]),
        ("E5", [python, "-B", str(Path(__file__)), "exact-whitespace", str(candidate), "cached"]),
        ("E6", [python, "-B", str(Path(__file__)), "exact-whitespace", str(candidate), "worktree"]),
    )
    exits = {"E1": 0}
    try:
        for name, command in commands:
            need(retention.read(manifest) == manifest_raw, "same-manifest guard")
            status, stdout = attempt.native(name, command, cwd=candidate)
            exits[name] = status
            need(status == 0, "required exact gate failed: " + name)
            result = retention.decoded(stdout)
            need(result["status"] == "PASS", "gate report failed: " + name)
            if name == "E3":
                need(
                    (result["members"], result["packages"], result["references"]) == (738, 9, 56)
                    and len(inventory(extract)) == 738,
                    "aggregate output",
                )
            elif name == "E4":
                need(
                    len(result["snapshots"]) == 53
                    and result["findings"] == attempt.start["governance"]["findings"],
                    "selected governance baseline drift",
                )
            elif name in ("E5", "E6"):
                need(
                    not result["errors"]
                    and all(row["classification"] == "eligible" for row in result["findings"]),
                    "exact whitespace policy failed",
                )
    finally:
        status, _ = attempt.native(
            "E7",
            [*preflight, "--report", str(CHECKS / "E7-report.json")],
            cwd=candidate,
        )
        exits["E7"] = status
        stage = read_json(JOURNAL / "S2.json")
        attempt.preserve(set(TOOLS) | set(stage["artifacts"]) | set(stage["installed"]))
        need(retention.read(manifest) == manifest_raw, "postflight manifest drift")
        save(
            JOURNAL / "exact-gates.json",
            {
                "manifest": identity(manifest_raw),
                "exits": exits,
                "external_checks": str(CHECKS),
                "candidate": str(candidate),
            },
        )
        need(status == 0, "required exact postflight failed")
    save(
        JOURNAL / "CP-M.json",
        {
            "status": "READY_FOR_REVIEW",
            "manifest": identity(manifest_raw),
            "gate_exits": exits,
            "candidate": str(candidate),
            "remaining": "independent CP-M review and human acceptance",
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("S1", "CP-T", "S2", "S3", "exact-whitespace"))
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("mode", choices=("cached", "worktree"), nargs="?")
    args = parser.parse_args()
    if args.operation == "exact-whitespace":
        need(
            args.candidate == ATTEMPT / "exact/repo" and args.mode is not None,
            "exact whitespace candidate/mode",
        )
        return exact_whitespace(args.candidate, args.mode)
    need(args.candidate is None and args.mode is None, "unexpected operation arguments")
    attempt = Attempt()
    operations = {"S1": prepare, "CP-T": checkpoint, "S2": promote, "S3": exact}
    try:
        attempt.guard()
        operations[args.operation](attempt)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        save(
            JOURNAL / f"{args.operation}-stop.json",
            {
                "status": "STOP",
                "operation": args.operation,
                "error": str(exc),
                "attempt": 1,
            },
        )
        print(f"{args.operation} STOP: {exc}", file=sys.stderr)
        return 2
    print(f"{args.operation} PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
