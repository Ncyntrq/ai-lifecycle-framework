"""A3-STAT-01 matrix: binary adversaries and newly owned synthetic Git roots.

All Git writes below belong to pytest-created fixtures. No canonical preparation,
index update, COMMIT-A execution, database access or Git recording is exercised.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from test_agent_state import git, write
from test_exact_candidate import exact
from test_git_whitespace import retain, simple, stage

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/prepare_commit_a_admission.py"
SPEC = importlib.util.spec_from_file_location("commit_a_admission", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
adapter = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = adapter
SPEC.loader.exec_module(adapter)


def trailer(raw: bytes) -> bytes:
    return raw + hashlib.sha1(raw).digest()


def binary(files: dict[str, Any], tree: bool = True) -> bytes:
    raw = b"DIRC" + struct.pack(">II", 2, len(files))
    for path, item in sorted(files.items()):
        name = path.encode()
        row = struct.pack(">10I", 0, 0, 0, 0, 0, 0, 0o100644, 0, 0, 0)
        row += bytes.fromhex(item["blob"]) + struct.pack(">H", len(name)) + name + b"\0"
        row += b"\0" * (-len(row) % 8)
        raw += row
    if tree:
        computed = adapter.trees(files)

        def node(path: str) -> bytes:
            count, children, object_id = computed[path]
            name = path.rsplit("/", 1)[-1] if path else ""
            value = (
                name.encode() + b"\0" + f"{count} {children}\n".encode() + bytes.fromhex(object_id)
            )
            for child in sorted(p for p in computed if p and p.rpartition("/")[0] == path):
                value += node(child)
            return value

        payload = node("")
        raw += b"TREE" + struct.pack(">I", len(payload)) + payload
    return trailer(raw)


@pytest.fixture
def files() -> dict[str, Any]:
    return {
        f"src/group-{i // 20:02d}/file-{i:03d}.py": {
            "mode": "100644",
            "blob": adapter.oid("blob", f"value {i}\n".encode()),
        }
        for i in range(194)
    }


def changed(raw: bytes, offset: int, data: bytes) -> bytes:
    value = raw[:-20]
    return trailer(value[:offset] + data + value[offset + len(data) :])


@pytest.mark.parametrize("with_tree", [True, False])
def test_stat_pair_and_noop_with_complete_offsets(files: dict[str, Any], with_tree: bool) -> None:
    before = binary(files, with_tree)
    assert adapter.classify(before, before, files, 194)["noop"]
    entries, _ = adapter.parse_index(before, files, 194)
    after = before
    for entry in entries:
        for start, end, _ in adapter.STAT_FIELDS:
            after = changed(after, entry.offset + start, b"\1" * (end - start))
    proof = adapter.classify(before, after, files, 194)
    assert len(proof["changes"]) == 194 * 9
    assert not proof["noop"]
    assert proof["tree"] == adapter.trees(files)[""][2]
    for item in proof["changes"]:
        assert after[item["offset"] : item["end"]].hex() == item["after"]


@pytest.mark.parametrize(
    "defect",
    [
        "signature",
        "v3",
        "v4",
        "count",
        "mode",
        "symlink",
        "gitlink",
        "oid",
        "stage",
        "assume",
        "extended",
        "ita",
        "skip",
        "length",
        "path",
        "padding",
        "order",
        "duplicate",
        "case",
        "unsafe",
        "truncated",
        "checksum",
        "appended",
        "extension",
        "split",
        "sparse",
        "tree-oid",
        "tree-count",
        "tree-length",
        "tree-name",
        "tree-removed",
    ],
)
def test_semantic_and_malformed_rejected(files: dict[str, Any], defect: str) -> None:
    before = binary(files)
    entries, ext = adapter.parse_index(before, files, 194)
    start, end = entries[0].offset, entries[0].end
    after = before
    if defect == "signature":
        after = changed(before, 0, b"NOPE")
    elif defect in {"v3", "v4", "count"}:
        after = changed(
            before,
            4 if defect != "count" else 8,
            struct.pack(">I", {"v3": 3, "v4": 4, "count": 193}[defect]),
        )
    elif defect in {"mode", "symlink", "gitlink"}:
        after = changed(
            before,
            start + 24,
            struct.pack(">I", {"mode": 0o100755, "symlink": 0o120000, "gitlink": 0o160000}[defect]),
        )
    elif defect == "oid":
        after = changed(before, start + 40, b"\xff" * 20)
    elif defect in {"stage", "assume", "extended", "ita", "skip", "length"}:
        flags = int.from_bytes(before[start + 60 : start + 62], "big")
        bit = {
            "stage": 0x1000,
            "assume": 0x8000,
            "extended": 0x4000,
            "ita": 0x4000,
            "skip": 0x4000,
            "length": 1,
        }[defect]
        after = changed(before, start + 60, struct.pack(">H", flags ^ bit))
    elif defect == "path":
        after = changed(before, start + 62, b"xxx")
    elif defect == "padding":
        after = changed(before, end - 1, b"x")
    elif defect in {"order", "duplicate"}:
        a, b = entries[:2]
        row = before[b.offset : b.end] if defect == "order" else before[a.offset : a.end]
        if defect == "order":
            after = trailer(
                before[: a.offset] + row + before[a.offset : a.end] + before[b.end : -20]
            )
        else:
            after = changed(before, b.offset, row)
    elif defect in {"case", "unsafe"}:
        modified = dict(files)
        original = entries[0].path
        modified[(original.upper() if defect == "case" else "../escape")] = modified.pop(original)
        if defect == "case":
            second = entries[1].path
            modified[original] = modified.pop(second)
        after = binary(modified, False)
    elif defect == "truncated":
        after = trailer(before[:80])
    elif defect == "checksum":
        after = before[:-1] + bytes([before[-1] ^ 1])
    elif defect == "appended":
        after = before + b"suffix"
    elif defect == "tree-removed":
        after = trailer(before[: -20 - len(ext)])
    else:
        offset = len(before) - 20 - len(ext)
        if defect in {"extension", "split", "sparse"}:
            after = changed(
                before, offset, {"extension": b"UNKN", "split": b"link", "sparse": b"sdir"}[defect]
            )
        elif defect == "tree-oid":
            after = changed(before, offset + 8 + ext[8:].index(b"\n") + 1, b"x" * 20)
        elif defect == "tree-count":
            after = changed(before, offset + 9, b"999")
        elif defect == "tree-length":
            after = changed(before, offset + 4, struct.pack(">I", len(ext)))
        else:
            after = changed(before, offset + 8, b"x")
    with pytest.raises(ValueError):
        adapter.classify(before, after, files, 194)


def historical_verifiers() -> dict[str, bytes]:
    repo = SCRIPT.parents[1]
    snapshot_path = (
        repo / "docs/review-snapshots/governance-GOV-EP-001/gov-ep-001-2026-10-22-r01.json"
    )
    snapshot = json.loads(snapshot_path.read_bytes())
    assert snapshot["schema_version"] == 1
    pins = {
        "scripts/check_agent_state.py": (
            "17dcf6b53e78a3db31cfb05468727a373e83ed8766b8b775f8b4be54f42346d5"
        ),
        "scripts/check_git_whitespace.py": adapter.PINS[str(adapter.TRANSPORT)],
    }
    verifiers: dict[str, bytes] = {}
    for subject in snapshot["subjects"]:
        path = subject["path"]
        if path in pins:
            raw = base64.b64decode(subject["content_base64"], validate=True)
            assert path not in verifiers
            assert len(raw) == subject["size"]
            assert hashlib.sha256(raw).hexdigest() == subject["sha256"] == pins[path]
            verifiers[path] = raw
    assert verifiers.keys() == pins.keys()
    return verifiers


def make_synthetic(root: Path, base: str, ending: bytes = b"\n\n") -> None:
    """Exactly 58 retained eligible findings, with the OWN frozen native gate."""
    simple(root, base, ending)
    for path, raw in historical_verifiers().items():
        write(root, path, raw)
    prefix = "docs/review-snapshot-recovery/example/capture"
    copies = {
        "docs/current.md": b"LF header\n" + b"retained\r\n" * 53 + b"LF tail\n",
        "docs/reviews/old/old.md": b"historical text\n\n",
    }
    index = b"retained index fixture\n"
    inventory = adapter.encoded(
        {
            "branch": "main",
            "head": base,
            "files": [
                {"path": p, "copy": "files/" + p, "sha256": adapter.sha(b), "size": len(b)}
                for p, b in sorted(copies.items())
            ],
            "observed_at": "2026-10-26T00:00:00+00:00",
            "index_sha256": adapter.sha(index),
        }
    )
    payloads = {prefix + "/files/" + p: b for p, b in copies.items()}
    payloads.update(
        {
            prefix + "/inventory.json": inventory,
            prefix + "/inventory.sha256": (adapter.sha(inventory) + "\r\n").encode(),
            prefix + "/index-entries.bin": index,
        }
    )
    for path, raw in payloads.items():
        write(root, path, raw)
    for number in range(3):
        retain(root, base, payloads, f"docs/reviews/task/record-{number}.md")
    # Fill the complete inventory to 194. This independent synthetic parent has
    # 193 additions; its actual delta is bound below. The production CLI keeps
    # the adopted 65-path delta and all original frozen identities.
    names = set(git(root, "ls-files").splitlines()) | set(payloads)
    names |= {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }
    for i in range(194 - len(names)):
        write(root, f"filler/file-{i:03d}.txt", b"synthetic bytes\n")
    stage(root)


@pytest.fixture
def seed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> dict[str, Any]:
    source = tmp_path / "source"
    source.mkdir()
    git(source, "init", "-b", "main")
    write(source, "base.txt", b"base\n")
    git(source, "add", "--", "base.txt")
    git(source, "commit", "-m", "synthetic base")
    base = git(source, "rev-parse", "HEAD")
    # The Windows compatibility fixture has exactly the original 58 eligible
    # historical findings. Other counterexamples keep their original fixture
    # bytes; this change affects only the positive compatibility row.
    ending = b"\n" if request.node.name.startswith("test_real_windows_") else b"\n\n"
    make_synthetic(source, base, ending)
    # Bind the fixture transport path to the same production digest.
    transport = source / "scripts/check_git_whitespace.py"
    pins = dict(adapter.PINS)
    pins[str(transport)] = pins.pop(str(adapter.TRANSPORT))
    monkeypatch.setattr(adapter, "TRANSPORT", transport)
    monkeypatch.setattr(adapter, "PINS", pins)
    # All external state belongs to this pytest fixture.
    cache = tmp_path / "bytecode"
    cache.mkdir()
    monkeypatch.setenv("PYTHONPYCACHEPREFIX", str(cache))
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setattr(sys, "pycache_prefix", str(cache))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    envelope = tmp_path / "envelope"
    prepared = exact.prepare(source, envelope)
    assert prepared["exit_code"] == 0, prepared
    root = envelope / "repo"
    if request.node.name == "test_hidden_drift_and_post_m1_rejected":
        # Git marks packs read-only on Windows. Set up only this newly owned
        # tamper fixture before the admission baseline, so its object-corruption
        # counterexample actually changes bytes rather than failing on open.
        for pack in (root / ".git/objects/pack").glob("*.pack"):
            pack.chmod(0o600)
    monkeypatch.setenv("PYTHONPATH", str(root / "src"))
    snapshot = adapter.source_snapshot(source)
    baseline = tmp_path / "baseline.json"
    baseline.write_bytes(adapter.encoded(snapshot))
    manifest = envelope / "manifest.json"
    m0 = json.loads(manifest.read_bytes())
    delta = git(
        root, "diff-tree", "--no-commit-id", "--name-only", "-r", base, m0["tree"]
    ).splitlines()
    policy = adapter.Policy(
        194, len(delta), base, m0["tree"], snapshot["index"], snapshot["entries"]
    )
    return {
        "root": root,
        "source": source,
        "snapshot": snapshot,
        "manifest": manifest,
        "h0": prepared["manifest_sha256"],
        "baseline": baseline,
        "output": tmp_path / "admission",
        "policy": policy,
    }


def admit(seed: dict[str, Any]) -> dict[str, Any]:
    return dict(
        adapter.prime(
            seed["root"],
            seed["manifest"],
            seed["h0"],
            seed["baseline"],
            seed["output"],
            seed["policy"],
        )
    )


def test_real_windows_refresh_frozen_gates_m1_and_preservation(seed: dict[str, Any]) -> None:
    assert os.name == "nt", "required real Windows Git compatibility route"
    before = (seed["root"] / ".git/index").read_bytes()
    result = admit(seed)
    assert result["exit_code"] == 0
    output, root = seed["output"], seed["root"]
    assert (output / "I0.bin").read_bytes() == before
    assert json.loads((output / "prime.json").read_bytes())["exit_code"] == 0
    assert json.loads((output / "proof.json").read_bytes())["changes"]
    hchain = result["chain_sha256"]
    adapter.guard(output, hchain, output.parent / "guard.json", seed["policy"])
    for mode, native_code, findings in (("worktree", 0, 0), ("cached", 2, 58)):
        run = adapter.run(
            output,
            hchain,
            mode,
            [sys.executable, "-B", "scripts/check_git_whitespace.py", "--" + mode, "--json"],
            seed["policy"],
        )
        assert run["exit_code"] == 0, run
        report = json.loads((output / "runs" / mode / "native.stdout").read_bytes())
        assert report["raw"]["exit_code"] == native_code
        assert len(report["findings"]) == findings
        assert all(f["classification"] == "eligible" for f in report["findings"])
        assert report["exit_code"] == 0
        assert (root / ".git/index").read_bytes() == (output / "I1.bin").read_bytes()
    assert adapter.source_snapshot(seed["source"]) == seed["snapshot"]


def hidden_case(
    seed: dict[str, Any], defect: str, monkeypatch: pytest.MonkeyPatch, result: dict[str, Any]
) -> None:
    root = seed["root"]
    file = root / "base.txt"
    if defect == "same-stat-bytes":
        before = file.stat()
        file.write_bytes(b"evil\n")
        os.utime(file, ns=(before.st_atime_ns, before.st_mtime_ns))
    elif defect == "missing":
        file.unlink()
    elif defect == "extra":
        write(root, "ignored.py", b"extra\n")
    elif defect == "head":
        (root / ".git/HEAD").write_bytes(b"ref: refs/heads/other\n")
    elif defect == "config":
        git(root, "config", "core.fsmonitor", "evil")
    elif defect == "object":
        pack = next((root / ".git/objects/pack").glob("*.pack"))
        raw = pack.read_bytes()
        pack.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    elif defect in {"stat-index", "semantic-index"}:
        path = root / ".git/index"
        path.write_bytes(changed(path.read_bytes(), 12 if defect == "stat-index" else 52, b"\xff"))
    elif defect == "runtime":
        write(root, ".venv/Lib/injected.py", b"runtime mutation\n")
    else:
        monkeypatch.setenv("A3_MUTATION", "yes")
    with pytest.raises(ValueError):
        adapter.verify(seed["output"], result["chain_sha256"], seed["policy"])


def chain_case(
    seed: dict[str, Any], defect: str, monkeypatch: pytest.MonkeyPatch, result: dict[str, Any]
) -> None:
    output = seed["output"]
    hchain = result["chain_sha256"]
    if defect == "Hchain":
        hchain = "0" * 64
    elif defect == "tool":
        monkeypatch.setattr(
            adapter,
            "PINS",
            {
                str(adapter.HELPER): "0" * 64,
                str(adapter.TRANSPORT): adapter.PINS[str(adapter.TRANSPORT)],
            },
        )
    elif defect == "original":
        seed["manifest"].write_bytes(seed["manifest"].read_bytes() + b"\n")
    elif defect == "baseline":
        (output / "source-baseline.json").unlink()
    elif defect in {"pair", "proof", "log"}:
        (output / {"pair": "I0.bin", "proof": "proof.json", "log": "prime.stderr"}[defect]).unlink()
    else:
        chain = json.loads((output / "chain.json").read_bytes())
        if defect == "admission":
            chain["admission"] = str(output.with_name("copied-admission"))
        elif defect in {"H0", "H1"}:
            chain[defect.lower()] = "0" * 64
        elif defect == "command":
            command = json.loads((output / "prime.json").read_bytes())
            command.pop("exit_code")
            (output / "prime.json").write_bytes(adapter.encoded(command))
            chain["artifacts"]["prime.json"] = adapter.sha((output / "prime.json").read_bytes())
        else:
            m1 = json.loads((output / "M1.json").read_bytes())
            m1[{"M1-tree": "tree", "M1-files": "files", "M1-source": "source"}[defect]] = {}
            (output / "M1.json").write_bytes(adapter.encoded(m1))
            chain["h1"] = chain["artifacts"]["M1.json"] = adapter.sha(
                (output / "M1.json").read_bytes()
            )
        (output / "chain.json").write_bytes(adapter.encoded(chain))
        hchain = adapter.sha((output / "chain.json").read_bytes())
    with pytest.raises((ValueError, OSError)):
        adapter.verify(output, hchain, seed["policy"])


def snapshot_bytes(root: Path) -> dict[Path, bytes]:
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


def restore_bytes(root: Path, originals: dict[Path, bytes]) -> None:
    # Restore only pytest-owned tamper fixtures between independent read-only
    # verifier counterexamples. Never prime again, repair a failed run or touch
    # a canonical path. Failed native-run cases use separate fresh seeds.
    for p in root.rglob("*"):
        if p.is_file() and p not in originals:
            p.unlink()
    for p, raw in originals.items():
        if not p.exists() or p.read_bytes() != raw:
            p.write_bytes(raw)


def test_hidden_drift_and_post_m1_rejected(seed: dict[str, Any]) -> None:
    result = admit(seed)
    original = snapshot_bytes(seed["root"])
    for defect in (
        "same-stat-bytes",
        "missing",
        "extra",
        "head",
        "config",
        "object",
        "stat-index",
        "semantic-index",
        "runtime",
        "environment",
    ):
        try:
            with pytest.MonkeyPatch.context() as patch:
                hidden_case(seed, defect, patch, result)
        finally:
            restore_bytes(seed["root"], original)


def test_chain_and_manifest_tampering(seed: dict[str, Any]) -> None:
    result = admit(seed)
    original = snapshot_bytes(seed["output"])
    manifest = seed["manifest"].read_bytes()
    for defect in (
        "admission",
        "H0",
        "H1",
        "Hchain",
        "M1-tree",
        "M1-files",
        "M1-source",
        "pair",
        "proof",
        "log",
        "command",
        "tool",
        "original",
        "baseline",
    ):
        try:
            with pytest.MonkeyPatch.context() as patch:
                chain_case(seed, defect, patch, result)
        finally:
            restore_bytes(seed["output"], original)
            seed["manifest"].write_bytes(manifest)


@pytest.mark.parametrize("native_code", [1, 2, 7])
def test_native_failure_preserved_and_stops_next_command(
    seed: dict[str, Any], native_code: int
) -> None:
    admitted = admit(seed)
    output, hchain = seed["output"], admitted["chain_sha256"]
    result = adapter.run(
        output,
        hchain,
        "fails",
        [
            sys.executable,
            "-B",
            "-c",
            "import sys; print('concurrent HEAD/index/path inventory drift'); "
            f"sys.exit({native_code})",
        ],
        seed["policy"],
    )
    assert result["exit_code"] == result["native_exit"] == native_code
    assert result["post_guard"] == 0
    assert (
        b"concurrent HEAD/index/path inventory drift"
        in (output / "runs/fails/native.stdout").read_bytes()
    )
    with pytest.raises(ValueError):
        adapter.run(
            output, hchain, "next", [sys.executable, "-c", "raise Exception()"], seed["policy"]
        )
    assert not (output / "runs/next").exists()
    assert adapter.source_snapshot(seed["source"]) == seed["snapshot"]


def test_postguard_drift_blocks_next_dispatch(seed: dict[str, Any]) -> None:
    admitted = admit(seed)
    output, hchain = seed["output"], admitted["chain_sha256"]
    result = adapter.run(
        output,
        hchain,
        "changes",
        [
            sys.executable,
            "-B",
            "-c",
            "from pathlib import Path; Path('base.txt').write_bytes(b'evil\\n')",
        ],
        seed["policy"],
    )
    assert result["native_exit"] == 0
    assert result["exit_code"] == result["post_guard"] == 2
    with pytest.raises(ValueError):
        adapter.run(
            output, hchain, "next", [sys.executable, "-c", "raise Exception()"], seed["policy"]
        )
    assert not (output / "runs/next").exists()
    assert adapter.source_snapshot(seed["source"]) == seed["snapshot"]


def test_failed_preguard_never_dispatches(seed: dict[str, Any]) -> None:
    admitted = admit(seed)
    write(seed["root"], "base.txt", b"evil\n")
    result = adapter.run(
        seed["output"],
        admitted["chain_sha256"],
        "no-dispatch",
        [sys.executable, "-c", "raise Exception()"],
        seed["policy"],
    )
    assert result["pre_guard"] == result["exit_code"] == 2
    assert result["native_exit"] is None
    assert not (seed["output"] / "runs/no-dispatch/native.stdout").exists()


@pytest.mark.parametrize(
    "defect", ["canonical", "existing-output", "repeat", "wrong-H0", "linked-git", "config"]
)
def test_scope_output_ownership_fail_closed(seed: dict[str, Any], defect: str) -> None:
    if defect == "canonical":
        seed["root"] = seed["source"]
    elif defect == "existing-output":
        seed["output"].mkdir()
    elif defect == "repeat":
        admit(seed)
        seed["output"] = seed["output"].with_name("another-output")
    elif defect == "wrong-H0":
        seed["h0"] = "0" * 64
    elif defect == "linked-git":
        write(seed["root"], ".git/commondir", str(seed["source"] / ".git").encode())
    else:
        git(seed["root"], "config", "core.fsmonitor", "evil")
    with pytest.raises(ValueError):
        admit(seed)
    assert adapter.source_snapshot(seed["source"]) == seed["snapshot"]


def test_same_tree_assume_unchanged_counterexample(seed: dict[str, Any]) -> None:
    root = seed["root"]
    before = (root / ".git/index").read_bytes()
    entries = adapter.git(root, "ls-files", "--stage", "-z")
    git(root, "update-index", "--assume-unchanged", "--", "base.txt")
    assert adapter.git(root, "ls-files", "--stage", "-z") == entries
    files = json.loads(seed["manifest"].read_bytes())["files"]
    with pytest.raises(ValueError):
        adapter.classify(before, (root / ".git/index").read_bytes(), files, 194)


def test_actual_junction_input_rejected(seed: dict[str, Any]) -> None:
    target = seed["root"] / "filler"
    junction = seed["root"] / "linked"
    response = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(junction), str(target)], capture_output=True, check=False
    )
    assert response.returncode == 0, response.stderr
    with pytest.raises(ValueError):
        admit(seed)


def test_no_cli_synthetic_policy_override() -> None:
    result = subprocess.run(
        [sys.executable, "-B", str(SCRIPT), "prime", "--policy", "synthetic"],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2


def test_paths_and_bootstrap_fail_before_any_write(tmp_path: Path) -> None:
    compile(adapter.BOOTSTRAP, "pinned-helper-bootstrap", "exec")
    with pytest.raises(ValueError, match="parent traversal"):
        adapter.no_links(tmp_path / "owned" / ".." / "source")
    with pytest.raises(ValueError, match="absolute"):
        adapter.no_links(Path("relative-output"))
    assert not (tmp_path / "owned").exists()


def test_incomplete_prior_success_record_blocks_dispatch(tmp_path: Path) -> None:
    (tmp_path / "chain.json").write_bytes(adapter.encoded({"fixture": "chain"}))
    run = tmp_path / "runs" / "prior"
    run.mkdir(parents=True)
    raw = {
        "exit_code": 0,
        "pre_guard": 0,
        "native_exit": 0,
        "post_guard": 0,
        "chain_sha256": adapter.sha((tmp_path / "chain.json").read_bytes()),
        "name": "prior",
        "artifacts": {},
    }
    (run / "result.json").write_bytes(adapter.encoded(raw))
    with pytest.raises(ValueError, match="incomplete previous command proof"):
        adapter.previous_runs(tmp_path)
    raw["chain_sha256"] = "0" * 64
    (run / "result.json").write_bytes(adapter.encoded(raw))
    with pytest.raises(ValueError, match="chain/name mismatch"):
        adapter.previous_runs(tmp_path)
