"""Offline orchestration cases use files, mock commands, and no Git writes."""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


@pytest.fixture
def orch(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.syspath_prepend(str(SCRIPTS))
    return importlib.import_module("orchestrate_evidence")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows share-read lease")
def test_index_lease_denies_write_and_replace(orch: Any, tmp_path: Path) -> None:
    index = tmp_path / "index"
    index.write_bytes(b"original index")
    replacement = tmp_path / "replacement"
    replacement.write_bytes(b"replacement")
    with orch.index_lease(index):
        assert index.read_bytes() == b"original index"
        with pytest.raises(PermissionError), index.open("r+b"):
            pass
        with pytest.raises(PermissionError):
            os.replace(replacement, index)
    assert index.read_bytes() == b"original index"
    os.replace(replacement, index)
    assert index.read_bytes() == b"replacement"


def test_allowlist_and_redirects_fail_closed(orch: Any, tmp_path: Path) -> None:
    with pytest.raises(orch.GateError, match="unsupported inspection"):
        orch.inspect(tmp_path, "write-tree")
    (tmp_path / ".git").write_text("gitdir: ../shared", encoding="ascii")
    with pytest.raises(orch.GateError, match="standalone"):
        orch.git_paths(orch.Git(tmp_path))


@pytest.mark.skipif(sys.platform != "win32", reason="Windows share-read lease")
def test_inspection_rejects_drift_and_unavailable_lease(
    orch: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index = tmp_path / "index"
    config = tmp_path / "config"
    paths = orch.GitPaths(tmp_path, index, config)
    monkeypatch.setattr(orch, "git_paths", lambda git: paths)
    monkeypatch.setattr(orch.Git, "read", lambda self, *args: b"base\n")
    with pytest.raises(orch.GateError, match="acquire index lease"):
        orch.inspect(tmp_path, "head")
    index.write_bytes(b"index")
    config.write_bytes(b"config")
    with pytest.raises(orch.GateError, match="protected Git identity changed"):
        with orch.protected_git(tmp_path):
            config.write_bytes(b"changed")


@pytest.fixture
def recording(orch: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    root = tmp_path / "repo"
    root.mkdir()
    record, archive = "record.md", "archive.json"
    (root / record).write_bytes(b"draft")
    pin = orch.GitPin(str(root), "base", "index", "config")
    tools = {"script": "hash"}

    @contextmanager
    def protected(path: Path) -> Iterator[tuple[Any, Any]]:
        assert path == root
        yield orch.Git(root), pin

    monkeypatch.setattr(orch, "protected_git", protected)
    monkeypatch.setattr(orch, "git_paths", lambda _: None)
    monkeypatch.setattr(orch, "git_pin", lambda *_: pin)
    monkeypatch.setattr(orch, "tool_pins", lambda _: tools)
    monkeypatch.setattr(
        orch,
        "draft_identity",
        lambda *_: (
            SimpleNamespace(snapshot_path=archive),
            orch.digest((root / record).read_bytes()),
        ),
    )
    monkeypatch.setattr(
        orch, "archive_identity", lambda *_: orch.digest((root / archive).read_bytes())
    )
    state = SimpleNamespace(
        root=root,
        record=record,
        archive=root / archive,
        receipts=tmp_path / "receipts",
        calls=[],
        fail=None,
        drift=False,
    )

    def dispatch(path: Path, command: list[str]) -> subprocess.CompletedProcess[bytes]:
        assert path == root
        script = command[2]
        state.calls.append(script)
        if state.fail == script:
            return subprocess.CompletedProcess(command, 1, b"failed", b"error")
        if script == orch.QA_SCRIPT and state.drift:
            (root / record).write_bytes(b"drifted")
        if script == orch.CAPTURE_SCRIPT:
            state.archive.write_bytes(b"synthetic archive")
            return subprocess.CompletedProcess(
                command, 0, f"PASS: captured {archive}; not review approval\n".encode(), b""
            )
        output = json.dumps(
            {
                "status": "PASS",
                "findings": [],
                "snapshots": [{"record": record, "kind": "archived"}],
            }
        ).encode()
        return subprocess.CompletedProcess(command, 0, output, b"")

    monkeypatch.setattr(orch, "dispatch", dispatch)
    return state


def test_recording_order_and_receipts(orch: Any, recording: SimpleNamespace) -> None:
    s = recording
    complete = orch.record_review(s.root, s.record, s.receipts)
    assert s.calls == [orch.QA_SCRIPT, orch.CAPTURE_SCRIPT, orch.GOVERNANCE_SCRIPT]
    for filename, script in zip(
        ("draft-qa.json", "capture.json", "governance.json"), s.calls, strict=True
    ):
        receipt = json.loads((s.receipts / filename).read_bytes())
        assert receipt["command"][1:3] == ["-B", script]
        assert receipt["draft_sha256"] == complete["draft_sha256"] == orch.digest(b"draft")
        assert receipt["exit"] == 0
        assert receipt["stderr_sha256"] == orch.digest(b"")


@pytest.mark.parametrize("stage", ["QA_SCRIPT", "CAPTURE_SCRIPT", "GOVERNANCE_SCRIPT"])
def test_recording_stops_after_failed_gate(
    orch: Any, recording: SimpleNamespace, stage: str
) -> None:
    s = recording
    s.fail = getattr(orch, stage)
    ordered = [orch.QA_SCRIPT, orch.CAPTURE_SCRIPT, orch.GOVERNANCE_SCRIPT]
    with pytest.raises(orch.GateError, match="failed"):
        orch.record_review(s.root, s.record, s.receipts)
    assert s.calls == ordered[: ordered.index(s.fail) + 1]
    assert not (s.receipts / "completed.json").exists()


def test_recording_rejects_existing_archive_or_draft_drift(
    orch: Any, recording: SimpleNamespace
) -> None:
    s = recording
    s.archive.write_bytes(b"preexisting")
    with pytest.raises(orch.GateError, match="new archive"):
        orch.record_review(s.root, s.record, s.receipts)
    assert not s.receipts.exists() and not s.calls
    s.archive.unlink()
    s.drift = True
    with pytest.raises(orch.GateError, match="identity changed"):
        orch.record_review(s.root, s.record, s.receipts)
    assert s.calls == [orch.QA_SCRIPT]


def test_recording_resume_governance_only(orch: Any, recording: SimpleNamespace) -> None:
    s = recording
    s.fail = orch.GOVERNANCE_SCRIPT
    with pytest.raises(orch.GateError, match="failed"):
        orch.record_review(s.root, s.record, s.receipts)
    captured_sha = orch.digest((s.receipts / "captured.json").read_bytes())
    s.fail = None
    prior = s.archive.read_bytes()
    s.archive.write_bytes(b"drift")
    with pytest.raises(orch.GateError, match="captured identity"):
        orch.record_review(s.root, s.record, s.receipts, resume_sha=captured_sha)
    assert len(s.calls) == 3
    s.archive.write_bytes(prior)
    orch.record_review(s.root, s.record, s.receipts, resume_sha=captured_sha)
    assert s.calls == [
        orch.QA_SCRIPT,
        orch.CAPTURE_SCRIPT,
        orch.GOVERNANCE_SCRIPT,
        orch.GOVERNANCE_SCRIPT,
    ]
    assert s.archive.read_bytes() == prior


def test_timed_out_step_retains_partial_output_hashes(
    orch: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def dispatch(path: Path, command: list[str]) -> subprocess.CompletedProcess[bytes]:
        raise subprocess.TimeoutExpired(command, 1, output=b"partial", stderr=b"diagnostic")

    monkeypatch.setattr(orch, "dispatch", dispatch)
    receipt = tmp_path / "timeout.json"
    with pytest.raises(orch.GateError, match="timed out"):
        orch.recording_step(tmp_path, receipt, "draft", orch.CAPTURE_SCRIPT, [])
    data = json.loads(receipt.read_bytes())
    assert data["exit"] is None
    assert data["stdout_sha256"] == orch.digest(b"partial")


def test_candidate_payload_and_envelope_identity(orch: Any, tmp_path: Path) -> None:
    head, parent, selected, old, new = (c * 40 for c in "abcde")
    old_bytes, new_bytes = b"old", b"new"
    trees = {
        parent: f"100644 blob {old}\told.txt\0".encode(),
        selected: f"100755 blob {new}\tnew.txt\0".encode(),
    }

    def read(*args: str) -> bytes:
        if args[0] == "rev-parse":
            return (parent + "\n").encode()
        return trees[args[-1]]

    git = SimpleNamespace(read=read, load=lambda _: None, objects={old: old_bytes})
    files = {
        "new.txt": {
            "mode": "100755",
            "blob": new,
            "sha256": orch.digest(new_bytes),
            "size": len(new_bytes),
        }
    }
    manifest = {"head": head, "tree": selected, "files": files}
    report = {"status": "PASS", "exit_code": 0, "head": head, "tree": selected, "bindings": []}
    one = orch.project_identity(
        git, orch.GitPin(str(tmp_path), head, "index", "config"), manifest, report, "m1", "r1"
    )
    two = orch.project_identity(
        git,
        orch.GitPin(str(tmp_path / "copy"), head, "other", "config"),
        manifest,
        report,
        "m2",
        "r2",
    )
    assert one["payload_sha256"] == two["payload_sha256"]
    assert one["envelope_sha256"] != two["envelope_sha256"]
    assert one["payload"]["delta"]["old.txt"] == {
        "before": {
            "mode": "100644",
            "blob": old,
            "sha256": orch.digest(old_bytes),
            "size": len(old_bytes),
        },
        "after": None,
    }
    changed = {"new.txt": {**files["new.txt"], "sha256": orch.digest(b"different bytes")}}
    three = orch.project_identity(
        git,
        orch.GitPin(str(tmp_path), head, "index", "config"),
        {**manifest, "files": changed},
        report,
        "m1",
        "r1",
    )
    assert one["payload_sha256"] != three["payload_sha256"]
    with pytest.raises(orch.GateError, match="selected tree"):
        orch.project_identity(
            git,
            orch.GitPin(str(tmp_path), head, "index", "config"),
            {**manifest, "files": {"new.txt": {**files["new.txt"], "mode": "100644"}}},
            report,
            "m1",
            "r1",
        )


def test_postflight_commit_checks_one_parent_and_exact_delta(orch: Any) -> None:
    target, parent, tree, parent_tree, blob = (x * 40 for x in "abcde")
    data = b"changed"
    files = {
        "sample.txt": {
            "mode": "100644",
            "blob": blob,
            "sha256": orch.digest(data),
            "size": len(data),
        }
    }
    payload = {
        "parent_commit": parent,
        "parent_tree": parent_tree,
        "selected_tree": tree,
        "files": files,
        "delta": {"sample.txt": {"before": None, "after": files["sample.txt"]}},
    }
    responses = {
        ("rev-list", "--parents", "-n", "1", target): f"{target} {parent}".encode(),
        ("merge-base", "--is-ancestor", target, "HEAD"): b"",
        ("rev-parse", "--verify", f"{target}^{{tree}}"): tree.encode(),
        ("rev-parse", "--verify", f"{parent}^{{tree}}"): parent_tree.encode(),
        ("ls-tree", "-r", "-z", tree): f"100644 blob {blob}\tsample.txt\0".encode(),
        ("ls-tree", "-r", "-z", parent_tree): b"",
    }
    git = SimpleNamespace(
        read=lambda *args: responses[args], load=lambda _: None, objects={blob: data}
    )
    orch.verify_commit(git, target, payload)
    git.objects[blob] = b"wrong bytes"
    with pytest.raises(orch.GateError, match="delta bytes"):
        orch.verify_commit(git, target, payload)
    responses[("rev-list", "--parents", "-n", "1", target)] = f"{target} {parent} {tree}".encode()
    with pytest.raises(orch.GateError, match="single parent"):
        orch.verify_commit(git, target, payload)


def test_postflight_binds_every_subject_to_target_and_validates_archive(
    orch: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path
    target, parent = "a" * 40, "b" * 40
    record = "docs/reviews/demo/demo-r01.md"
    archive = "docs/review-snapshots/demo/demo-r01.json"
    subjects = [
        {"path": "deleted.txt", "state": "deleted"},
        {"path": "required.txt", "sha256": orch.digest(b"content"), "size": 7},
    ]
    binding = {
        "base_revision": parent,
        "review_id": "demo-r01",
        "task": "demo",
        "reviewer_role": "independent",
        "verdict": "PASS",
        "subjects": subjects,
        "snapshot_path": archive,
    }
    record_bytes = f"<!-- agent-review-binding:v2\n{json.dumps(binding)}\n-->\n".encode()
    (root / record).parent.mkdir(parents=True)
    (root / record).write_bytes(record_bytes)
    capture = importlib.import_module("capture_review_snapshot")
    archive_bytes = capture.build_archive(
        root,
        record,
        record_bytes,
        {"deleted.txt": None, "required.txt": b"content"},
        method="capture",
        source="synthetic fixture",
    )
    (root / archive).parent.mkdir(parents=True)
    (root / archive).write_bytes(archive_bytes)
    state: dict[str, bytes | None] = {"required.txt": b"content", "deleted.txt": None}
    seen = []

    def blob(commit: str, path: str) -> bytes | None:
        seen.append(commit)
        return state[path]

    monkeypatch.setattr(orch.checker, "Git", lambda _: SimpleNamespace(blob=blob))
    git = SimpleNamespace(root=root)
    recording = {
        "record": record,
        "draft_sha256": orch.digest(record_bytes),
        "archive_sha256": orch.digest(archive_bytes),
    }
    orch.verify_review_at_target(git, target, parent, recording, set())
    assert seen == [target, target]
    state["deleted.txt"] = b"present"
    with pytest.raises(orch.GateError, match="deleted.txt"):
        orch.verify_review_at_target(git, target, parent, recording, set())
    state["deleted.txt"] = None
    state["required.txt"] = None
    with pytest.raises(orch.GateError, match="required.txt"):
        orch.verify_review_at_target(git, target, parent, recording, set())
    (root / archive).write_bytes(b"{}")
    with pytest.raises(orch.checker.InvalidEvidence):
        orch.verify_review_at_target(git, target, parent, recording, set())


def test_postflight_receipt_closes_archived_review_and_rejects_undeclared_output(
    orch: Any, recording: SimpleNamespace, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = recording
    complete = orch.record_review(s.root, s.record, s.receipts)
    identity_path = tmp_path / "identity.json"
    payload = {"delta": {"file.txt": {}}, "parent_commit": "a" * 40}
    payload_sha = orch.digest(orch.json_bytes(payload))
    envelope = {"payload_sha256": payload_sha}
    identity_sha = orch.write_receipt(
        identity_path,
        {
            "schema_version": 1,
            "payload": payload,
            "payload_sha256": payload_sha,
            "envelope": envelope,
            "envelope_sha256": orch.digest(orch.json_bytes(envelope)),
        },
    )
    output = tmp_path / "closure.json"
    checks: list[str] = []
    monkeypatch.setattr(orch, "verify_commit", lambda *_: checks.append("commit"))
    monkeypatch.setattr(orch, "verify_review_at_target", lambda *_: checks.append("review"))

    def postflight(deliverables: list[str], destination: Path) -> Any:
        return orch.postflight(
            s.root,
            "b" * 40,
            deliverables,
            identity_path,
            identity_sha,
            s.receipts / "completed.json",
            complete["completed_receipt"],
            destination,
        )

    with pytest.raises(orch.GateError, match="outside"):
        postflight(["file.txt"], s.root / "closure.json")
    with pytest.raises(orch.GateError, match="declared deliverables"):
        postflight(["file.txt", "extra.txt"], output)
    assert not checks and not output.exists()
    receipt = postflight(["file.txt"], output)
    assert checks == ["commit", "review"]
    assert receipt["previous_resolution"] == "archived"
    assert receipt["resolution"] == "historical"
    assert receipt["deliverables"] == ["file.txt"]
    assert receipt["receipt_destination"] == str(output)
