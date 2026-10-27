"""Durable review lifecycle tests, exclusively in isolated synthetic repositories."""

from __future__ import annotations

import copy
import importlib.util
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from test_agent_state import (
    RECORD,
    SUBJECT,
    block,
    checker,
    git,
    governance_fixture,
    legacy,
    repository,
    review_data,
    write,
)

sys.modules["check_agent_state"] = checker
SCRIPT = Path(__file__).resolve().parents[2] / "scripts/capture_review_snapshot.py"
SPEC = importlib.util.spec_from_file_location("snapshot_capture", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
capture = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(capture)

# Re-export the fixture explicitly for pytest and Ruff.
__all__ = ["repository"]


def record_v2(
    root: Path, base: str, *, record: str = RECORD, data: dict[str, Any] | None = None
) -> Any:
    data = copy.deepcopy(data or review_data(base))
    data["review_id"] = Path(record).stem
    data["snapshot_path"] = checker.archive_location(root, record)
    raw = block("agent-review-binding", data).replace(":v1", ":v2").encode()
    write(root, record, raw)
    return checker.parse_review(root, record, raw.decode())


def inventory(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("verdict", sorted(checker.VERDICTS))
def test_retention_across_two_edits_shared_tasks_and_successor(
    repository: tuple[Path, str], verdict: str
) -> None:
    root, base = repository
    governance_fixture(root, base)
    data = review_data(base)
    data["verdict"] = verdict
    first = record_v2(root, base, data=data)
    with pytest.raises(checker.InvalidEvidence, match="v2 requires"):
        checker.resolve_snapshot(root, first, checker.Git(root))
    location, created = capture.capture(root, RECORD)
    assert created
    archive = (root / location).read_bytes()
    old_record = (root / RECORD).read_bytes()
    index = git(root, "ls-files", "--stage")
    for number in (1, 2):
        current = f"authorized shared document change {number}\n".encode()
        write(root, SUBJECT, current)
        other = f"docs/reviews/task-other/successor-{number}.md"
        new_data = review_data(base, current)
        new_data["task"] = "another task sharing the same document"
        record_v2(root, base, record=other, data=new_data)
        capture.capture(root, other)
        before = inventory(root)
        result = checker.check(root)
        assert result["status"] == "PASS"
        assert checker.check(root) == result
        assert inventory(root) == before
        old = next(s for s in result["snapshots"] if s["record"] == RECORD)
        assert old == {
            "record": RECORD,
            "kind": "archived",
            "commit": None,
            "archive_path": location,
            "archive_sha256": checker.digest(archive),
        }
        assert location in checker.render(result)
    assert (root / location).read_bytes() == archive
    assert (root / RECORD).read_bytes() == old_record
    assert capture.capture(root, RECORD) == (location, False)
    assert git(root, "rev-parse", "HEAD") == base
    assert git(root, "ls-files", "--stage") == index


def test_full_raw_manifest_and_historical_capture(repository: tuple[Path, str]) -> None:
    root, base = repository
    payloads = {
        "bytes/lf.txt": b"line\n",
        "bytes/crlf.txt": b"line\r\n",
        "bytes/unicode.txt": "Tiếng Việt\r\n".encode(),
        "bytes/new.bin": b"\x00\xff",
        "base.txt": b"base\n",
        "bytes/renamed.txt": b"renamed",
        "bytes/deleted.txt": None,
        "bytes/old-name.txt": None,
    }
    states = ["modified", "added", "untracked", None, "unchanged", "added", "deleted", "deleted"]
    data = review_data(base)
    data["subjects"] = []
    for (path, payload), state in zip(payloads.items(), states, strict=True):
        item: dict[str, str | int] = {"path": path}
        if state is not None:
            item["state"] = state
        if payload is not None:
            write(root, path, payload)
            item.update(sha256=checker.digest(payload), size=len(payload))
        data["subjects"].append(item)
    review = record_v2(root, base, data=data)
    # Commit only in this synthetic repository, then drift live contents.
    git(root, "add", "--", "bytes")
    git(root, "commit", "-m", "whole historical subject")
    write(root, "bytes/lf.txt", b"later")
    location, _ = capture.capture(root, RECORD)
    actual = checker.validate_archive(
        root, review, (root / RECORD).read_bytes(), (root / location).read_bytes()
    )
    assert actual == payloads
    assert checker.resolve_snapshot(root, review, checker.Git(root))[0] == "historical"


def test_legacy_and_v1_recovery_uses_generic_builder(repository: tuple[Path, str]) -> None:
    root, base = repository
    for raw in (block("agent-review-binding", review_data(base)).encode(), legacy(base).encode()):
        write(root, RECORD, raw)
        review = checker.parse_review(root, RECORD, raw.decode())
        with pytest.raises(checker.InvalidEvidence, match="requires review binding v2"):
            capture.capture(root, RECORD)
        payloads = {SUBJECT: b"reviewed\r\n"}
        artifact = capture.build_archive(
            root, RECORD, raw, payloads, method="reconstruction", source="test authorized recipe"
        )
        location, _ = capture.publish_archive(root, RECORD, raw, artifact, lambda: None)
        assert checker.resolve_snapshot(root, review, checker.Git(root)) == ("archived", None)
        assert not (root / SUBJECT).exists()  # No reconstruction extraction.
        (root / location).unlink()  # Fixture cleanup only.


@pytest.mark.parametrize("candidate", ["live", "historical", "growing-live"])
def test_oversized_candidates_preserve_archive_fallback(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, candidate: str
) -> None:
    root, base = repository
    governance_fixture(root, base)
    review = record_v2(root, base)
    location, _ = capture.capture(root, RECORD)
    # Small limits exercise the real bounded readers without large fixture allocations.
    limit = 64
    monkeypatch.setattr(checker, "MAX_SUBJECT_BYTES", limit)
    oversized = b"x" * (limit + 1)
    oid = None
    if candidate != "growing-live":
        write(root, SUBJECT, oversized)
    if candidate == "historical":
        git(root, "add", "--", SUBJECT)
        git(root, "commit", "-m", "later oversized candidate")
        oid = git(root, "rev-parse", "HEAD:" + SUBJECT)
        write(root, SUBJECT, b"later small drift")
    before = inventory(root)
    real_open = Path.open
    real_run = checker.Git.run

    class BoundedStream(io.BytesIO):
        def read(self, size: int | None = -1, /) -> bytes:
            assert size == limit + 1
            return super().read(size)

    def guarded_open(path: Path, *args: Any, **kwargs: Any) -> Any:
        if path == root / SUBJECT:
            assert candidate != "live", "oversized live payload must not be opened"
            if candidate == "growing-live":
                # The file grew after stat; read still stops at the bounded sentinel.
                return BoundedStream(oversized)
        return real_open(path, *args, **kwargs)

    def guarded_run(
        instance: Any, *args: str, allowed: tuple[int, ...] = (0,)
    ) -> subprocess.CompletedProcess[bytes]:
        assert args != ("cat-file", "blob", oid), "oversized Git blob must not be loaded"
        result: subprocess.CompletedProcess[bytes] = real_run(instance, *args, allowed=allowed)
        return result

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", guarded_open)
        patch.setattr(checker.Git, "run", guarded_run)
        assert checker.resolve_snapshot(root, review, checker.Git(root)) == ("archived", None)
        result = checker.check(root)
        assert result["status"] == "PASS", result["findings"]
        assert result["snapshots"][0]["kind"] == "archived"
    assert inventory(root) == before
    assert checker.validate_archive(
        root, review, (root / RECORD).read_bytes(), (root / location).read_bytes()
    ) == {SUBJECT: b"reviewed\r\n"}


def test_oversized_live_candidate_can_capture_matching_history(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    git(root, "add", "--", SUBJECT)
    git(root, "commit", "-m", "reviewed subject")
    commit = git(root, "rev-parse", "HEAD")
    monkeypatch.setattr(checker, "MAX_SUBJECT_BYTES", 64)
    write(root, SUBJECT, b"x" * 65)
    location, created = capture.capture(root, RECORD)
    assert created
    assert checker.resolve_snapshot(root, review, checker.Git(root)) == ("historical", commit)
    assert checker.validate_archive(
        root, review, (root / RECORD).read_bytes(), (root / location).read_bytes()
    ) == {SUBJECT: b"reviewed\r\n"}


@pytest.mark.parametrize("oversized_evidence", ["archive", "record"])
def test_oversized_retained_evidence_still_blocks_live_match(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, oversized_evidence: str
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    location, _ = capture.capture(root, RECORD)
    limit = len((root / location).read_bytes())
    monkeypatch.setattr(checker, "MAX_ARCHIVE_BYTES", limit)
    path = location if oversized_evidence == "archive" else RECORD
    write(root, path, b" " * (limit + 1))
    with pytest.raises(checker.InvalidEvidence, match="file byte size exceeds limit"):
        checker.resolve_snapshot(root, review, checker.Git(root))


@pytest.mark.parametrize("route", ["live", "historical", "archived"])
def test_corrupt_archive_blocks_every_resolution_route(
    repository: tuple[Path, str], route: str
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    location, _ = capture.capture(root, RECORD)
    if route == "historical":
        git(root, "add", "--", SUBJECT)
        git(root, "commit", "-m", "historical match")
    if route != "live":
        write(root, SUBJECT, b"drift")
    write(root, location, b"{}")
    before = inventory(root)
    with pytest.raises(checker.InvalidEvidence):
        checker.resolve_snapshot(root, review, checker.Git(root))
    with pytest.raises(checker.InvalidEvidence):
        capture.capture(root, RECORD)
    assert inventory(root) == before


def test_strict_archive_schema_and_payloads(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    location, _ = capture.capture(root, RECORD)
    original = (root / location).read_bytes()
    record = (root / RECORD).read_bytes()
    value = json.loads(original)
    mutations = [
        ("schema_version", True),
        ("schema_version", 2),
        ("schema_version", "1"),
        ("base_revision", "0" * 40),
        ("unknown", 1),
        ("subjects", []),
        ("subjects", value["subjects"] * 2),
    ]
    for key, replacement in mutations:
        data = copy.deepcopy(value)
        data[key] = replacement
        with pytest.raises(checker.InvalidEvidence):
            checker.validate_archive(root, review, record, json.dumps(data).encode())
    for section, key, replacement in [
        ("record", "sha256", "0" * 64),
        ("record", "size", True),
        ("record", "path", "wrong"),
        ("provenance", "method", "invented"),
        ("provenance", "observed_at", "2026-10-16"),
        ("provenance", "source", ""),
        ("provenance", "extra", 1),
        ("subject", "content_base64", "!!!"),
        ("subject", "content_base64", "eA=="),
        ("subject", "content_base64", None),
        ("subject", "size", True),
        ("subject", "path", SUBJECT.upper()),
        ("subject", "state", "modified"),
        ("subject", "sha256", "0" * 64),
        ("subject", "extra", 1),
    ]:
        data = copy.deepcopy(value)
        target = data["subjects"][0] if section == "subject" else data[section]
        target[key] = replacement
        with pytest.raises(checker.InvalidEvidence):
            checker.validate_archive(root, review, record, json.dumps(data).encode())
    for raw in [
        b"{",
        original.replace(b'"schema_version": 1', b'"schema_version": 1, "schema_version": 1'),
        original.replace(b'"size": 10', b'"size": NaN'),
    ]:
        with pytest.raises(checker.InvalidEvidence):
            checker.validate_archive(root, review, record, raw)
    with pytest.raises(checker.InvalidEvidence, match="record binding"):
        checker.validate_archive(root, review, record.replace(b'"PASS"', b'"FAIL"'), original)


def test_binding_paths_versions_and_limits(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    base = "a" * 40
    data = review_data(base)
    archive = checker.archive_location(tmp_path, RECORD)
    data["snapshot_path"] = archive
    for path in [
        "../escape",
        "/absolute",
        "C:/absolute",
        "a/NUL",
        SUBJECT.upper(),
        RECORD,
        archive,
        "a" * 4097,
    ]:
        invalid = copy.deepcopy(data)
        invalid["subjects"].append({"path": path, "sha256": "a" * 64, "size": 1})
        with pytest.raises(checker.InvalidEvidence):
            record_v2(tmp_path, base, data=invalid)
    for path in [None, "wrong.json", "../escape", archive.upper()]:
        invalid = copy.deepcopy(data)
        invalid["snapshot_path"] = path
        text = block("agent-review-binding", invalid).replace(":v1", ":v2")
        with pytest.raises(checker.InvalidEvidence):
            checker.parse_review(tmp_path, RECORD, text)
    for version in ["v0", "v3", "v02", "v2x"]:
        with pytest.raises(checker.InvalidEvidence):
            checker.parse_review(
                tmp_path, RECORD, block("agent-review-binding", data).replace("v1", version)
            )
    for field, limit in [("MAX_SUBJECTS", 0), ("MAX_SUBJECT_BYTES", 2), ("MAX_TOTAL_BYTES", 2)]:
        with monkeypatch.context() as patch:
            patch.setattr(checker, field, limit)
            with pytest.raises(checker.InvalidEvidence, match="limit"):
                record_v2(tmp_path, base)


def test_resource_bounds_and_deleted_payload(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    location, _ = capture.capture(root, RECORD)
    raw = (root / location).read_bytes()
    record = (root / RECORD).read_bytes()
    for field, limit in [
        ("MAX_ARCHIVE_BYTES", 2),
        ("MAX_SUBJECT_BYTES", 2),
        ("MAX_TOTAL_BYTES", 2),
    ]:
        with monkeypatch.context() as patch:
            patch.setattr(checker, field, limit)
            with pytest.raises(checker.InvalidEvidence):
                checker.validate_archive(root, review, record, raw)
    data = review_data(base)
    data["subjects"] = [{"path": "absent", "state": "deleted"}]
    deleted = record_v2(root, base, data=data)
    record = (root / RECORD).read_bytes()
    raw = capture.build_archive(
        root, RECORD, record, {"absent": None}, method="capture", source="test"
    )
    value = json.loads(raw)
    value["subjects"][0]["content_base64"] = ""
    with pytest.raises(checker.InvalidEvidence):
        checker.validate_archive(root, deleted, record, json.dumps(value).encode())


def test_capture_races_interruption_and_exclusive_conflicts(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    record_v2(root, base)
    record = (root / RECORD).read_bytes()
    raw = capture.build_archive(
        root, RECORD, record, {SUBJECT: b"reviewed\r\n"}, method="capture", source="test"
    )
    location = checker.archive_location(root, RECORD)
    calls = 0

    def interrupt() -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise checker.InvalidEvidence("simulated interrupted operation")

    with pytest.raises(checker.InvalidEvidence, match="interrupted"):
        capture.publish_archive(root, RECORD, record, raw, interrupt)
    assert not (root / location).exists()
    assert not list((root / location).parent.glob(".snapshot-*"))
    write(root, RECORD, record + b"changed")
    with pytest.raises(checker.InvalidEvidence, match="record changed"):
        capture.publish_archive(root, RECORD, record, raw, lambda: None)
    write(root, RECORD, record)
    real_publish = capture.publish_exclusive

    def competing_link(source: Path, destination: Path) -> None:
        write(root, location, b"conflicting evidence")
        real_publish(source, destination)

    monkeypatch.setattr(capture, "publish_exclusive", competing_link)
    with pytest.raises(checker.InvalidEvidence):
        capture.publish_archive(root, RECORD, record, raw, lambda: None)
    assert (root / location).read_bytes() == b"conflicting evidence"
    assert not list((root / location).parent.glob(".snapshot-*"))


def test_capture_subject_drift_fails_without_archive(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    record_v2(root, base)
    original = capture.build_archive

    def change_after_build(*args: Any, **kwargs: Any) -> bytes:
        raw: bytes = original(*args, **kwargs)
        write(root, SUBJECT, b"concurrent change")
        return raw

    monkeypatch.setattr(capture, "build_archive", change_after_build)
    with pytest.raises(checker.InvalidEvidence, match="subjects changed"):
        capture.capture(root, RECORD)
    assert not (root / checker.archive_location(root, RECORD)).exists()


def test_archive_symlink_junction_and_directory_rejection(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    location = checker.archive_location(root, RECORD)
    (root / location).mkdir(parents=True)
    with pytest.raises(checker.SnapshotMismatch):
        checker.resolve_snapshot(root, review, checker.Git(root))
    for method in ("is_symlink", "is_junction"):
        with monkeypatch.context() as patch:
            original = getattr(Path, method)
            patch.setattr(
                Path,
                method,
                lambda p, original=original: p.name == "review-snapshots" or original(p),
            )
            with pytest.raises(checker.InvalidEvidence, match="symlink/junction"):
                checker.safe_path(root, location)


def test_actual_archive_junction_rejected(repository: tuple[Path, str]) -> None:
    root, base = repository
    if os.name != "nt":
        pytest.skip("Windows junction test")
    target = root / "junction-target"
    target.mkdir()
    (root / "docs").mkdir()
    link = root / "docs/review-snapshots"
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True
    )
    if result.returncode:
        pytest.skip("platform cannot create test junction")
    try:
        with pytest.raises(checker.InvalidEvidence, match="junction"):
            record_v2(root, base)
    finally:
        link.rmdir()  # Remove only this synthetic junction, never its target.


def test_cli_exits_text_json_and_no_writes(repository: tuple[Path, str]) -> None:
    root, base = repository
    governance_fixture(root, base)
    record_v2(root, base)
    for name in ("check_agent_state.py", "capture_review_snapshot.py"):
        write(root, f"scripts/{name}", (SCRIPT.parent / name).read_bytes())

    def run(name: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(root / "scripts" / name), *args],
            cwd=root,
            capture_output=True,
            text=True,
        )

    missing = run("check_agent_state.py", "--json")
    assert missing.returncode == 1
    assert json.loads(missing.stdout)["status"] == "FAIL"
    result = run("capture_review_snapshot.py", "--record", RECORD)
    assert result.returncode == 0 and "captured" in result.stdout
    before = inventory(root)
    assert run("capture_review_snapshot.py", "--record", RECORD).returncode == 0
    assert run("check_agent_state.py").stdout.startswith("PASS:")
    first = run("check_agent_state.py", "--json")
    assert first.returncode == 0
    assert run("check_agent_state.py", "--json").stdout == first.stdout
    assert inventory(root) == before
    bad = run("capture_review_snapshot.py", "--record", "../outside")
    assert bad.returncode == 1 and "FAIL:" in bad.stdout
    assert inventory(root) == before


def test_missing_v2_archive_blocks_historical_match(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    git(root, "add", "--", SUBJECT)
    git(root, "commit", "-m", "reviewed")
    write(root, SUBJECT, b"changed")
    with pytest.raises(checker.InvalidEvidence, match="v2 requires"):
        checker.resolve_snapshot(root, review, checker.Git(root))


def test_bounded_search_archive_fallback_and_base_validation(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = record_v2(root, base)
    location, _ = capture.capture(root, RECORD)
    write(root, SUBJECT, b"changed")
    git(root, "add", "--", SUBJECT)
    git(root, "commit", "-m", "later")
    monkeypatch.setattr(checker, "HISTORY_LIMIT", 0)
    assert checker.resolve_snapshot(root, review, checker.Git(root)) == ("archived", None)
    (root / location).unlink()
    raw = (root / RECORD).read_bytes()
    data = review_data(base)
    write(root, RECORD, block("agent-review-binding", data).encode())
    old = checker.parse_review(root, RECORD, (root / RECORD).read_text())
    with pytest.raises(checker.InvalidEvidence, match="bounded search"):
        checker.resolve_snapshot(root, old, checker.Git(root))
    write(root, RECORD, raw)
    invalid = record_v2(root, "0" * 40)
    with pytest.raises(checker.InvalidEvidence, match="Git rev-parse failed"):
        checker.resolve_snapshot(root, invalid, checker.Git(root))


def test_partial_mapping_or_mixed_snapshot_cannot_be_captured(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    write(root, "second.txt", b"old")
    git(root, "add", "--", SUBJECT, "second.txt")
    git(root, "commit", "-m", "first half")
    write(root, SUBJECT, b"different")
    write(root, "second.txt", b"new")
    data = review_data(base)
    data["subjects"].append({"path": "second.txt", "sha256": checker.digest(b"new"), "size": 3})
    record_v2(root, base, data=data)
    before = inventory(root)
    with pytest.raises(checker.InvalidEvidence, match="neither live"):
        capture.capture(root, RECORD)
    assert inventory(root) == before
    with pytest.raises(checker.InvalidEvidence, match="entire subject mapping"):
        capture.build_archive(
            root,
            RECORD,
            (root / RECORD).read_bytes(),
            {SUBJECT: b"reviewed\r\n"},
            method="reconstruction",
            source="test",
        )


def test_simultaneous_identical_publication_and_idempotence(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    record_v2(root, base)
    record = (root / RECORD).read_bytes()
    raw = capture.build_archive(
        root, RECORD, record, {SUBJECT: b"reviewed\r\n"}, method="capture", source="test"
    )
    location = checker.archive_location(root, RECORD)
    original = capture.publish_exclusive

    def competitor(source: Path, destination: Path) -> None:
        write(root, location, raw)
        original(source, destination)

    monkeypatch.setattr(capture, "publish_exclusive", competitor)
    assert capture.publish_archive(root, RECORD, record, raw, lambda: None) == (location, False)
    before = inventory(root)
    assert capture.publish_archive(root, RECORD, record, raw, lambda: None) == (location, False)
    assert inventory(root) == before
    assert not list((root / location).parent.glob(".snapshot-*"))
    conflicting = json.loads(raw)
    conflicting["provenance"]["source"] = "a different authority or recipe"
    with pytest.raises(checker.InvalidEvidence, match="conflicting archive provenance"):
        capture.publish_archive(
            root, RECORD, record, json.dumps(conflicting).encode(), lambda: None
        )
    assert inventory(root) == before


def test_actual_archive_symlink_rejected(repository: tuple[Path, str]) -> None:
    root, base = repository
    target = root / "symlink-target"
    target.mkdir()
    (root / "docs").mkdir()
    link = root / "docs/review-snapshots"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("platform cannot create archive symlink")
    with pytest.raises(checker.InvalidEvidence, match="symlink"):
        record_v2(root, base)
