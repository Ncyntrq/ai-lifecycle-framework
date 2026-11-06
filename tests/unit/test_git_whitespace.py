"""Whitespace admission uses disposable repositories; never the canonical index."""

from __future__ import annotations

import base64
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from test_agent_state import RECORD, SCRIPT, SUBJECT, block, checker, git, repository, write
from test_review_snapshot import capture

sys.modules["check_agent_state"] = checker
GATE_SCRIPT = SCRIPT.with_name("check_git_whitespace.py")
SPEC = importlib.util.spec_from_file_location("whitespace_gate", GATE_SCRIPT)
assert SPEC is not None and SPEC.loader is not None
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)
__all__ = ["repository"]


def setup(root: Path) -> None:
    # Synthetic helper source has canonical LF regardless of the outer checkout.
    # Evidence payloads and selected-byte regressions below never use this conversion.
    write(root, gate.CHECKER, SCRIPT.read_bytes().replace(b"\r\n", b"\n"))
    write(root, "scripts/check_git_whitespace.py", GATE_SCRIPT.read_bytes().replace(b"\r\n", b"\n"))


def retain(
    root: Path,
    base: str,
    payloads: Mapping[str, bytes | None],
    record: str = RECORD,
    ending: bytes = b"\n\n",
    version: int = 2,
) -> str:
    data: dict[str, Any] = {
        "review_id": Path(record).stem,
        "task": "fixture evidence",
        "verdict": "FAIL",
        "base_revision": base,
        "reviewer_role": "independent fixture reviewer",
        "subjects": [],
    }
    for path, raw in sorted(payloads.items()):
        item: dict[str, Any] = {"path": path, "state": "deleted" if raw is None else "added"}
        if raw is not None:
            item.update(size=len(raw), sha256=checker.digest(raw))
        data["subjects"].append(item)
    archive: str = checker.archive_location(root, record)
    if version == 2:
        data["snapshot_path"] = archive
    raw_record = (
        block("agent-review-binding", data).replace(":v1", f":v{version}").encode().rstrip(b"\n")
        + ending
    )
    write(root, record, raw_record)
    raw_archive = capture.build_archive(
        root, record, raw_record, payloads, method="reconstruction", source="synthetic fixture"
    )
    write(root, archive, raw_archive)
    return archive


def stage(root: Path) -> None:
    # Every caller receives pytest's newly created disposable repository.
    git(root, "add", "--all")


def simple(root: Path, base: str, ending: bytes = b"\n\n") -> str:
    setup(root)
    write(root, SUBJECT, b"ordinary clean text\n")
    archive = retain(root, base, {SUBJECT: b"ordinary clean text\n"}, ending=ending)
    stage(root)
    return archive


def run(root: Path, mode: str = "cached") -> dict[str, Any]:
    result: dict[str, Any] = gate.check(root, mode)
    return result


def assert_code(result: dict[str, Any], code: int) -> None:
    assert result["exit_code"] == code, result


def test_generic_58_findings_exact_bytes_and_proof(repository: tuple[Path, str]) -> None:
    root, base = repository
    setup(root)
    prefix = "docs/review-snapshot-recovery/example/capture"
    copies = {
        "docs/current.md": b"LF header\n" + "Tiáº¿ng Viá»‡t\r\n".encode() * 53 + b"LF tail\n",
        "docs/reviews/old/old.md": b"historical text\n\n",
    }
    index = b"retained index fixture\n"
    items = [
        {"path": p, "copy": "files/" + p, "sha256": checker.digest(b), "size": len(b)}
        for p, b in sorted(copies.items())
    ]
    inventory = (
        json.dumps(
            {
                "branch": "main",
                "head": base,
                "files": items,
                "observed_at": "2026-10-17T00:00:00+00:00",
                "index_sha256": checker.digest(index),
            },
            indent=2,
        ).encode()
        + b"\n"
    )
    payloads = {prefix + "/files/" + p: b for p, b in copies.items()}
    payloads.update(
        {
            prefix + "/inventory.json": inventory,
            prefix + "/inventory.sha256": (checker.digest(inventory) + "\r\n").encode(),
            prefix + "/index-entries.bin": index,
        }
    )
    for path, raw in payloads.items():
        write(root, path, raw)
    for number in range(3):
        retain(root, base, payloads, f"docs/reviews/task/record-{number}.md")
    stage(root)
    before = {p: (root / p).read_bytes() for p in payloads}
    index_before = (root / ".git/index").read_bytes()
    result = run(root)
    assert_code(result, 0)
    assert result["raw"]["exit_code"] == 2
    assert len(result["findings"]) == 58
    assert len({f["path"] for f in result["findings"]}) == 6
    assert all(f["classification"] == "eligible" and f["proof"] for f in result["findings"])
    assert len([f for f in result["findings"] if f["type"] == "trailing whitespace"]) == 54
    assert {p: (root / p).read_bytes() for p in payloads} == before
    assert (root / ".git/index").read_bytes() == index_before
    assert run(root) == result


@pytest.mark.parametrize(
    "path",
    [
        "src/module.py",
        "tests/test_x.py",
        "docs/current.md",
        "docs/plans/example.md",
        "docs/reviews/README.md",
        "docs/reviews/task/CONVENTIONS.md",
        "docs/review-snapshot-recovery/task/helper.py",
    ],
)
def test_ordinary_manifest_subjects_never_exempt(repository: tuple[Path, str], path: str) -> None:
    root, base = repository
    setup(root)
    payload = b"bad\r\n"
    write(root, path, payload)
    retain(root, base, {path: payload})
    stage(root)
    result = run(root)
    assert_code(result, 1)
    assert {f["classification"] for f in result["findings"]} == {"eligible", "ineligible"}


@pytest.mark.parametrize("ending", [b" \n", b"\t\n", b" \r\n", b"\r\r\n"])
def test_retained_noneligible_whitespace_fails(repository: tuple[Path, str], ending: bytes) -> None:
    root, base = repository
    simple(root, base, ending)
    assert_code(run(root), 1)


@pytest.mark.parametrize("ending", [b"\r\n", b"\n\n", b"\n\n\n"])
def test_record_allowed_byte_causes(repository: tuple[Path, str], ending: bytes) -> None:
    root, base = repository
    simple(root, base, ending)
    assert_code(run(root), 0)


@pytest.mark.parametrize(
    "defect",
    [
        "missing",
        "corrupt",
        "mismatched-record",
        "fake-archive",
        "unsafe",
        "case-alias",
        "bad-base",
        "orphan",
    ],
)
def test_invalid_integrity_never_admitted(repository: tuple[Path, str], defect: str) -> None:
    root, base = repository
    archive = simple(root, base, b"\n")  # raw-clean integrity failures must still fail.
    if defect == "missing":
        (root / archive).unlink()
    elif defect == "corrupt":
        write(root, archive, b"{}\n")
    elif defect == "mismatched-record":
        write(root, RECORD, (root / RECORD).read_bytes() + b"changed\n")
    elif defect == "fake-archive":
        data = json.loads((root / archive).read_bytes())
        data["subjects"][0]["content_base64"] = "ZmFrZQ=="
        write(root, archive, json.dumps(data).encode() + b"\n")
    elif defect in {"unsafe", "case-alias", "bad-base"}:
        raw = (root / RECORD).read_bytes()
        if defect == "unsafe":
            raw = raw.replace(SUBJECT.encode(), b"../escape")
        elif defect == "case-alias":
            raw = raw.replace(SUBJECT.encode(), SUBJECT.upper().encode())
        else:
            raw = raw.replace(base.encode(), b"0" * len(base))
        write(root, RECORD, raw)
    else:
        write(root, "docs/review-snapshots/task/orphan.json", b"{}\n")
    stage(root)
    result = run(root)
    assert_code(result, 2)
    assert result["raw"]["exit_code"] == 0


def test_legacy_integrity_without_durable_proof_no_exception(repository: tuple[Path, str]) -> None:
    root, base = repository
    setup(root)
    payload = b"clean\n"
    write(root, SUBJECT, payload)
    archive = retain(root, base, {SUBJECT: payload}, version=1)
    (root / archive).unlink()
    stage(root)
    result = run(root)
    assert_code(result, 1)
    assert result["integrity"]["status"] == "PASS"


def test_archive_requires_separate_anchor(repository: tuple[Path, str]) -> None:
    root, base = repository
    archive = simple(root, base)
    raw = (root / archive).read_bytes() + b"\n"
    write(root, archive, raw)
    stage(root)
    assert_code(run(root), 1)
    retain(root, base, {archive: raw}, "docs/reviews/successor/successor.md", ending=b"\n")
    stage(root)
    result = run(root)
    assert_code(result, 0)
    finding = next(f for f in result["findings"] if f["path"] == archive)
    assert finding["proof"]["anchor"]["record"].endswith("successor.md")
    # A successor cannot override a mismatched predecessor record.
    write(root, RECORD, (root / RECORD).read_bytes() + b"changed\n")
    stage(root)
    assert_code(run(root), 2)


def test_archive_historical_anchor(repository: tuple[Path, str]) -> None:
    root, base = repository
    archive = simple(root, base)
    raw = (root / archive).read_bytes() + b"\n"
    write(root, archive, raw)
    stage(root)
    git(root, "commit", "-m", "historical raw archive")
    # Stage clean baseline, leave exact historical bytes in the worktree.
    write(root, archive, raw.rstrip(b"\n") + b"\n")
    git(root, "add", "--", archive)
    write(root, archive, raw)
    result = run(root, "worktree")
    assert_code(result, 0)
    assert result["findings"][0]["proof"]["historical_commit"]


def test_candidate_isolation_and_selected_checker(repository: tuple[Path, str]) -> None:
    root, base = repository
    archive = simple(root, base)
    expected = run(root)
    write(root, archive, b"broken working archive\n")
    write(root, gate.CHECKER, b"raise ValueError('working checker selected')\n")
    assert run(root) == expected
    # A real CLI must not import the working checker before selecting index bytes.
    cli = subprocess.run(
        [sys.executable, "-B", str(root / "scripts/check_git_whitespace.py"), "--cached", "--json"],
        capture_output=True,
        check=False,
    )
    assert cli.returncode == 0, cli.stderr
    assert json.loads(cli.stdout) == expected
    actual = run(root, "worktree")
    assert_code(actual, 2)
    assert "working checker selected" in actual["errors"]
    # Cached checker also comes from the selected bytes, with no live fallback.
    git(root, "add", "--", gate.CHECKER)
    assert "working checker selected" in run(root)["errors"]


@pytest.mark.parametrize("mode", ["cached", "worktree"])
@pytest.mark.parametrize("source", ["root", "nested", "ignored", "info", "index"])
def test_attributes_cannot_hide_ordinary_defects(
    repository: tuple[Path, str], mode: str, source: str
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    if mode == "worktree":
        git(root, "commit", "-m", "clean fixture")
    write(root, SUBJECT, b"ordinary defect \n")
    if mode == "cached":
        stage(root)
    assert_code(run(root, mode), 1)
    path = ".gitattributes"
    if source in {"nested", "ignored"}:
        path = "notes/.gitattributes"
    elif source == "info":
        path = ".git/info/attributes"
    if source == "ignored":
        write(root, ".git/info/exclude", b".gitattributes\n")
    write(root, path, b"* -whitespace\n")
    if source == "index":
        git(root, "add", "--", path)
        (root / path).unlink()  # Git can fall back to attributes from the index.
    index = (root / ".git/index").read_bytes()
    result = run(root, mode)
    assert_code(result, 2)
    assert result["raw"] is None  # Refusal must not masquerade as a clean raw check.
    assert any("attributes" in error for error in result["errors"])
    assert (root / ".git/index").read_bytes() == index


@pytest.mark.parametrize("mode", ["cached", "worktree"])
@pytest.mark.parametrize("driver", ["clean", "process"])
@pytest.mark.parametrize("preflight_failure", [False, True])
def test_filters_never_reach_raw_diff_or_fallback(
    repository: tuple[Path, str],
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
    driver: str,
    preflight_failure: bool,
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    write(root, "filter.py", b"from pathlib import Path\nPath('filter-ran').touch()\n")
    git(root, "config", "filter.probe." + driver, sys.executable + " filter.py")
    if preflight_failure:
        oid = git(root, "rev-parse", ":base.txt")
        git(root, "update-index", "--add", "--cacheinfo", f"120000,{oid},unsupported")
    original = gate.Git.run
    invocations = []

    def observe(self: Any, *args: str, data: bytes | None = None) -> Any:
        if args[0] == "diff":
            # A subprocess boundary assertion is effective even when this OS
            # cannot run the configured marker filter. Never launch it on RED.
            invocations.append(args)
            return subprocess.CompletedProcess(args, 0, b"", b"")
        return original(self, *args, data=data)

    monkeypatch.setattr(gate.Git, "run", observe)
    result = run(root, mode)
    assert invocations == []
    assert_code(result, 2)
    assert result["raw"] is None
    assert not (root / "filter-ran").exists()


@pytest.mark.parametrize(
    "key,value",
    [
        ("core.whitespace", "-trailing-space"),
        ("core.attributesFile", "outside-attributes"),
        ("include.path", "outside-config"),
        ("includeIf.gitdir:/.path", "outside-config"),
    ],
)
def test_external_diff_configuration_rejected(
    repository: tuple[Path, str], key: str, value: str
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    git(root, "config", key, value)
    result = run(root)
    assert_code(result, 2)
    assert result["raw"] is None


@pytest.mark.parametrize("change", ["attributes", "config"])
def test_diff_environment_drift_is_rejected(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    original = gate.Git.run

    def race(self: Any, *args: str, data: bytes | None = None) -> Any:
        result = original(self, *args, data=data)
        if args[0] == "diff":
            if change == "attributes":
                write(root, ".git/info/attributes", b"* -whitespace\n")
            else:
                git(root, "config", "core.whitespace", "-trailing-space")
        return result

    monkeypatch.setattr(gate.Git, "run", race)
    result = run(root)
    assert_code(result, 2)
    assert result["raw"] is not None  # Preserve an already executed raw result.


@pytest.mark.parametrize("mode", ["cached", "worktree"])
def test_default_user_attributes_cannot_suppress_findings(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    write(root, SUBJECT, b"ordinary defect \n")
    if mode == "cached":
        stage(root)
    write(root, "user-config/git/attributes", b"* -whitespace\n")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(root / "user-config"))
    result = run(root, mode)
    assert_code(result, 1)
    assert result["raw"]["exit_code"] == 2
    assert any(f["path"] == SUBJECT for f in result["findings"])


@pytest.mark.parametrize("mode", ["cached", "worktree"])
@pytest.mark.parametrize("change", ["attributes", "filter"])
@pytest.mark.parametrize("fail_candidate", [False, True])
def test_pre_diff_and_fallback_recheck_environment(
    repository: tuple[Path, str],
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
    change: str,
    fail_candidate: bool,
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    original_init = gate.Candidate.__init__
    original_run = gate.Git.run
    invocations = []

    def change_after_admission(self: Any, candidate_root: Path, candidate_mode: str) -> None:
        original_init(self, candidate_root, candidate_mode)
        if change == "attributes":
            write(root, ".git/info/attributes", b"* -whitespace\n")
        else:
            git(root, "config", "filter.probe.process", "must-not-run")
        if fail_candidate:
            raise gate.GateError("candidate preflight fixture failure")

    def observe(self: Any, *args: str, data: bytes | None = None) -> Any:
        if args[0] == "diff":
            invocations.append(args)
            return subprocess.CompletedProcess(args, 0, b"", b"")
        return original_run(self, *args, data=data)

    monkeypatch.setattr(gate.Candidate, "__init__", change_after_admission)
    monkeypatch.setattr(gate.Git, "run", observe)
    result = run(root, mode)
    assert_code(result, 2)
    assert invocations == []
    assert result["raw"] is None
    assert "not executed" in gate.render(result)


@pytest.mark.parametrize("mode", ["cached", "worktree"])
@pytest.mark.parametrize("driver", ["clean", "process"])
def test_real_cli_does_not_invoke_configured_marker_filter(
    repository: tuple[Path, str], mode: str, driver: str
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    write(root, "filter.py", b"from pathlib import Path\nPath('filter-ran').touch()\n")
    git(root, "config", "filter.probe." + driver, sys.executable + " filter.py")
    write(root, ".gitattributes", b"notes/example.md filter=probe\n")
    write(root, SUBJECT, b"changed content\n")
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(root / "scripts/check_git_whitespace.py"),
            "--" + mode,
            "--json",
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode == 2, result.stderr
    report = json.loads(result.stdout)
    assert report["raw"] is None
    assert any("filter.probe." + driver in e for e in report["errors"])
    assert not (root / "filter-ran").exists()


def test_raw_timeout_is_not_retried_or_reported_as_unexecuted(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    original = gate.Git.run
    invocations = []

    def timeout(self: Any, *args: str, data: bytes | None = None) -> Any:
        if args[0] == "diff":
            invocations.append(args)
            raise subprocess.TimeoutExpired(args, 30)
        return original(self, *args, data=data)

    monkeypatch.setattr(gate.Git, "run", timeout)
    result = run(root)
    assert_code(result, 2)
    assert len(invocations) == 1
    assert result["raw"] is None
    assert "not retried" in gate.render(result)
    assert "not executed" not in gate.render(result)


@pytest.mark.parametrize("mode", ["cached", "worktree"])
@pytest.mark.parametrize("case,expected", [("clean", 0), ("ordinary", 1), ("corrupt", 2)])
def test_cli_and_modes(repository: tuple[Path, str], mode: str, case: str, expected: int) -> None:
    root, base = repository
    archive = simple(root, base)
    if case == "ordinary":
        write(root, SUBJECT, b"ordinary defect \n")
    elif case == "corrupt":
        write(root, archive, b"{}\n")
    if mode == "cached":
        stage(root)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(root / "scripts/check_git_whitespace.py"),
            "--" + mode,
            "--json",
        ],
        capture_output=True,
        env=env,
        check=False,
    )
    assert result.returncode == expected, result.stderr
    parsed = json.loads(result.stdout)
    assert parsed == run(root, mode)
    text = gate.render(parsed)
    assert "immutable-evidence whitespace gate" in text and "Raw Git exit:" in text
    if mode == "cached":
        assert "Raw Git exit: 2" in text and parsed["raw"]["stdout"] in text


@pytest.mark.parametrize(
    "args", [[], ["--cached", "--worktree"], ["--cached", "--draft-record", RECORD]]
)
def test_cli_invalid_modes(args: list[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        gate.main(args)
    assert exc.value.code == 2


@pytest.mark.parametrize("name", ["safe name.md", "tiáº¿ng Viá»‡t.md"])
def test_renames_deletions_and_safe_filenames(repository: tuple[Path, str], name: str) -> None:
    root, base = repository
    simple(root, base, b"\n")
    git(root, "commit", "-m", "fixture baseline")
    (root / SUBJECT).unlink()
    renamed = "notes/" + name
    write(root, renamed, b"ordinary\r\n")
    retain(root, base, {SUBJECT: None, renamed: b"ordinary\r\n"}, "docs/reviews/new/new.md")
    stage(root)
    result = run(root)
    assert_code(result, 1)
    assert any(f["path"] == renamed for f in result["findings"])


@pytest.mark.parametrize("drift", ["head", "index", "input", "new-record"])
def test_concurrent_drift_fails(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, drift: str
) -> None:
    root, base = repository
    simple(root, base)
    real = gate.Candidate.recheck

    def change(candidate: Any) -> None:
        if drift == "head":
            git(root, "commit", "--allow-empty", "-m", "concurrent writer")
        elif drift == "index":
            write(root, "other.txt", b"new\n")
            git(root, "add", "--", "other.txt")
        elif drift == "input":
            write(root, RECORD, b"concurrent edit\n")
        else:
            write(root, "docs/reviews/task/new.md", b"concurrent record\n")
        real(candidate)

    monkeypatch.setattr(gate.Candidate, "recheck", change)
    result = run(root, "worktree")
    assert_code(result, 2)
    assert any("drift" in e for e in result["errors"])


@pytest.mark.parametrize(
    "fault", ["unknown", "git-error", "stderr", "line-mismatch", "content-mismatch"]
)
def test_raw_error_or_unknown_diagnostic(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    root, base = repository
    simple(root, base)
    original = gate.Git.run

    def fake(self: Any, *args: str, data: bytes | None = None) -> Any:
        response = original(self, *args, data=data)
        if args[0] == "diff":
            if fault == "unknown":
                response.stdout = b"not a diagnostic\n"
            elif fault == "git-error":
                response.returncode = 128
            elif fault == "stderr":
                response.stderr = b"error\n"
            elif fault == "content-mismatch":
                response.stdout = (SUBJECT + ":1: trailing whitespace.\n+not selected\n").encode()
            else:
                response.stdout = (RECORD + ":9999: new blank line at EOF.\n").encode()
        return response

    monkeypatch.setattr(gate.Git, "run", fake)
    assert_code(run(root), 2)


@pytest.mark.parametrize(
    "fault", ["unmerged", "symlink-mode", "missing-object", "bound", "missing-checker"]
)
def test_index_object_and_bound_rejections(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    root, base = repository
    simple(root, base)
    if fault == "unmerged":
        oid = git(root, "rev-parse", ":base.txt")
        env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        subprocess.run(
            ["git", "-C", str(root), "update-index", "--index-info"],
            input=f"100644 {oid} 1\tconflict.txt\n".encode(),
            env=env,
            check=True,
        )
    elif fault in {"symlink-mode", "missing-object"}:
        oid = git(root, "rev-parse", ":base.txt") if fault == "symlink-mode" else "f" * 40
        mode = "120000" if fault == "symlink-mode" else "100644"
        git(root, "update-index", "--add", "--cacheinfo", f"{mode},{oid},unsupported")
    elif fault == "bound":
        monkeypatch.setattr(gate, "MAX_CANDIDATE_BYTES", 1)
    else:
        git(root, "rm", "--cached", "--", gate.CHECKER)
    assert_code(run(root), 2)


def test_worktree_symlink_and_directory_rejected(repository: tuple[Path, str]) -> None:
    root, base = repository
    simple(root, base)
    (root / RECORD).unlink()
    (root / RECORD).mkdir()
    assert_code(run(root, "worktree"), 2)
    (root / RECORD).rmdir()
    try:
        (root / RECORD).symlink_to(root / SUBJECT)
    except OSError:
        pytest.skip("actual symlink creation unavailable on this platform")
    assert_code(run(root, "worktree"), 2)


def test_draft_qa_never_changes_finalized_bytes(repository: tuple[Path, str]) -> None:
    root, base = repository
    setup(root)
    archive = retain(root, base, {SUBJECT: b"clean\n"})
    (root / archive).unlink()
    bad = (root / RECORD).read_bytes()
    assert_code(gate.check_draft(root, RECORD), 1)
    assert (root / RECORD).read_bytes() == bad
    write(root, RECORD, bad.rstrip(b"\n") + b"\n")
    assert_code(gate.check_draft(root, RECORD), 0)
    retain(root, base, {SUBJECT: b"clean\n"})
    assert_code(gate.check_draft(root, RECORD), 2)


@pytest.mark.parametrize(
    "defect",
    [
        "digest",
        "mapping",
        "case-alias",
        "copy-hash",
        "index-hash",
        "missing-copy",
        "unmapped-copy",
        "unanchored",
        "empty-copy",
    ],
)
def test_recovery_requires_valid_inventory_and_retained_bytes(
    repository: tuple[Path, str], defect: str
) -> None:
    root, base = repository
    setup(root)
    prefix = "docs/review-snapshot-recovery/task/capture"
    copy_path = prefix + "/files/docs/old.md"
    copy_bytes = b"\n\n" if defect == "empty-copy" else b"inherited\r\n"
    index = b"retained index\n"
    item = {
        "path": "docs/old.md",
        "copy": "files/docs/old.md",
        "sha256": checker.digest(copy_bytes),
        "size": len(copy_bytes),
    }
    files = [item]
    if defect == "mapping":
        item["copy"] = "../escape"
    elif defect == "case-alias":
        files.append({**item, "path": "docs/OLD.md"})
    elif defect == "copy-hash":
        item["sha256"] = "f" * 64
    inventory = (
        json.dumps(
            {
                "branch": "main",
                "head": base,
                "files": files,
                "observed_at": "2026-10-17T00:00:00+00:00",
                "index_sha256": "f" * 64 if defect == "index-hash" else checker.digest(index),
            }
        ).encode()
        + b"\n"
    )
    checksum = (("f" * 64 if defect == "digest" else checker.digest(inventory)) + "\n").encode()
    payloads = {
        copy_path: copy_bytes,
        prefix + "/inventory.json": inventory,
        prefix + "/inventory.sha256": checksum,
        prefix + "/index-entries.bin": index,
    }
    for path, raw in payloads.items():
        write(root, path, raw)
    if defect == "unmapped-copy":
        write(root, prefix + "/files/extra.md", b"extra\n")
    if defect == "unanchored":
        del payloads[copy_path]
    retain(root, base, payloads, ending=b"\n")
    if defect == "missing-copy":
        (root / copy_path).unlink()
        # Trigger inventory validation through a different exact retained artifact.
        checksum = checksum.rstrip(b"\n") + b"\r\n"
        write(root, prefix + "/inventory.sha256", checksum)
        payloads[prefix + "/inventory.sha256"] = checksum
        retain(root, base, payloads, ending=b"\n")
    stage(root)
    expected = 0 if defect == "empty-copy" else (1 if defect == "unanchored" else 2)
    assert_code(run(root), expected)


def test_case_aliased_index_paths_rejected(repository: tuple[Path, str]) -> None:
    root, base = repository
    simple(root, base)
    oid = git(root, "rev-parse", ":base.txt")
    git(root, "update-index", "--add", "--cacheinfo", f"100644,{oid},BASE.txt")
    assert_code(run(root), 2)


def test_worktree_unread_ordinary_file_race_rejected(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    original = gate.Git.run

    def race(self: Any, *args: str, data: bytes | None = None) -> Any:
        response = original(self, *args, data=data)
        if args[0] == "diff":
            write(root, "base.txt", b"new defect \n")
        return response

    monkeypatch.setattr(gate.Git, "run", race)
    result = run(root, "worktree")
    assert_code(result, 2)
    assert result["raw"]["exit_code"] == 0
    assert any("input drift" in e for e in result["errors"])


def test_size_preflight_prevents_blob_allocation(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    simple(root, base)
    original = gate.Git.run
    batches = []

    def oversized(self: Any, *args: str, data: bytes | None = None) -> Any:
        if "--batch" in args:
            batches.append(args)
        response = original(self, *args, data=data)
        if "--batch-check" in args:
            first, *rest = response.stdout.splitlines()
            oid, kind, _ = first.split()
            response.stdout = (
                b"\n".join(
                    [oid + b" " + kind + b" " + str(checker.MAX_ARCHIVE_BYTES + 1).encode(), *rest]
                )
                + b"\n"
            )
        return response

    monkeypatch.setattr(gate.Git, "run", oversized)
    assert_code(run(root), 2)
    assert batches == []


def test_selected_checker_syntax_failure_is_structured(repository: tuple[Path, str]) -> None:
    root, base = repository
    simple(root, base, b"\n")
    write(root, gate.CHECKER, b"def broken syntax\n")
    stage(root)
    result = run(root)
    assert_code(result, 2)
    assert result["raw"]["exit_code"] == 0
    assert result["errors"]
    assert_code(gate.check_draft(root, RECORD), 2)


def test_historical_objects_rechecked_in_worktree(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    setup(root)
    write(root, SUBJECT, b"historical\n")
    stage(root)
    git(root, "commit", "-m", "historical subject")
    historical_base = git(root, "rev-parse", "HEAD")
    oid = git(root, "rev-parse", "HEAD:" + SUBJECT)
    archive = retain(root, historical_base, {SUBJECT: b"historical\n"}, version=1, ending=b"\n")
    (root / archive).unlink()
    write(root, SUBJECT, b"later\n")
    stage(root)
    original = gate.Candidate.recheck

    def remove_local_proof(candidate: Any) -> None:
        assert oid in candidate.git.objects
        (root / ".git" / "objects" / oid[:2] / oid[2:]).unlink()
        original(candidate)

    monkeypatch.setattr(gate.Candidate, "recheck", remove_local_proof)
    result = run(root, "worktree")
    assert_code(result, 2)
    assert result["raw"]["exit_code"] == 0


def test_draft_refuses_deleted_historical_predecessor(repository: tuple[Path, str]) -> None:
    root, base = repository
    simple(root, base, b"\n")
    raw = (root / RECORD).read_bytes()
    archive = checker.archive_location(root, RECORD)
    git(root, "commit", "-m", "finalized predecessor fixture")
    (root / RECORD).unlink()
    (root / archive).unlink()
    stage(root)
    git(root, "commit", "-m", "deleted historical fixture")
    write(root, RECORD, raw)
    assert_code(gate.check_draft(root, RECORD), 2)


def test_actual_worktree_junction_rejected(repository: tuple[Path, str]) -> None:
    root, base = repository
    simple(root, base)
    if os.name != "nt":
        pytest.skip("Windows junction test")
    target = root / "junction-target"
    target.mkdir()
    link = root / "docs" / "linked"
    response = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=False
    )
    if response.returncode:
        pytest.skip("actual junction creation unavailable on this platform")
    write(target, "file.md", b"linked\n")
    try:
        assert_code(run(root, "worktree"), 2)
    finally:
        link.rmdir()  # Remove only this disposable junction, never its target tree.


@pytest.mark.parametrize(
    "raw_code,worktree_code,cached_code,other_code,safety_code,expected",
    [
        (0, 0, 0, 0, 0, 0),
        (2, 0, 0, 0, 0, 0),
        (2, 1, 0, 0, 0, 1),
        (2, 0, 1, 0, 0, 1),
        (0, 2, 0, 0, 0, 2),
        (0, 0, 2, 0, 0, 2),
        (2, 1, 2, 0, 0, 1),
        (2, 0, 0, 7, 0, 7),
        (2, 0, 0, 0, 2, 2),
        (2, 127, 0, 0, 0, 127),
    ],
)
def test_powershell_runner_uses_adopted_policy_without_waiving_other_checks(
    tmp_path: Path,
    raw_code: int,
    worktree_code: int,
    cached_code: int,
    other_code: int,
    safety_code: int,
    expected: int,
) -> None:
    powershell = shutil.which("powershell.exe")
    if powershell is None:
        pytest.skip("Windows PowerShell 5.1 is unavailable")
    runner = SCRIPT.with_name("verify.ps1").read_text(encoding="utf-8")
    folder = tmp_path / "scripts"
    folder.mkdir()
    (folder / "verify.ps1").write_text(runner, encoding="ascii")
    # Every native command is replaced. Only the real runner's control flow runs;
    # no actual Ruff/mypy/database invocation or configuration read can occur.
    shim = f"""
function Get-Command {{ return [pscustomobject]@{{ Name='fixture-tool' }} }}
function Test-Path {{ return $true }}
function uv {{
    Write-Host ('MOCK uv ' + ($args -join ' '))
    if ($args -contains 'heads' -or $args -contains 'current') {{ 'abc123 (head)' }}
    $global:LASTEXITCODE = 0
    if ($args -contains 'ruff' -and $args -contains 'check') {{
        $global:LASTEXITCODE = {other_code}
    }}
}}
function git {{ throw 'Unexpected unguarded raw Git invocation' }}
function .venv/Scripts/python.exe {{
    if ($args -contains 'scripts/check_git_whitespace.py') {{
        Write-Host ('MOCK policy ' + ($args -join ' '))
        Write-Host 'Raw Git exit: {raw_code}'
        Write-Host 'retained raw diagnostic fixture'
        $global:LASTEXITCODE = {cached_code}
        if ($args -contains '--worktree') {{ $global:LASTEXITCODE = {worktree_code} }}
    }} else {{ $global:LASTEXITCODE = {safety_code} }}
}}
& '{str(folder / "verify.ps1").replace("'", "''")}'
exit $LASTEXITCODE
"""
    harness = tmp_path / "harness.ps1"
    harness.write_text(shim, encoding="ascii")
    result = subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", str(harness)],
        capture_output=True,
        check=False,
    )
    output = result.stdout.decode(errors="replace")
    assert result.returncode == expected, output + result.stderr.decode(errors="replace")
    assert output.count("MOCK policy") == 2
    assert "--worktree" in output and "--cached" in output
    assert "Unexpected unguarded raw Git invocation" not in output
    assert output.count(f"Raw Git exit: {raw_code}") == 2
    assert "retained raw diagnostic fixture" in output
    assert ("Overall: PASS" in output) == (expected == 0)
    if safety_code:
        assert "MOCK uv run --no-sync alembic current" not in output
        assert "MOCK uv run --no-sync python -m pytest" not in output
        assert "MOCK uv run --no-sync alembic check" not in output
        assert "SKIPPED" in output


@pytest.mark.parametrize("encoding", ["cp1252", "ascii", "utf-8"])
@pytest.mark.parametrize("json_mode", [False, True])
@pytest.mark.parametrize("expected", [0, 1, 2])
def test_unicode_cli_preserves_computed_exit_and_raw_bytes(
    repository: tuple[Path, str], encoding: str, json_mode: bool, expected: int
) -> None:
    root, base = repository
    setup(root)
    record = "docs/reviews/tiếng-Việt/review-unicode.md"
    archive = retain(root, base, {SUBJECT: b"clean\n"}, record=record, ending=b"\r\n")
    if expected == 1:
        write(root, "notes/tiếng-Việt.txt", "lỗi \n".encode())
    elif expected == 2:
        write(root, archive, b"{}\n")
    stage(root)
    env = dict(os.environ, PYTHONIOENCODING=encoding + ":strict", PYTHONUTF8="0")
    response = subprocess.run(
        [
            sys.executable,
            "-B",
            str(root / "scripts/check_git_whitespace.py"),
            "--cached",
            *(["--json"] if json_mode else []),
        ],
        capture_output=True,
        check=False,
        env=env,
    )
    assert response.returncode == expected, response.stderr
    output = response.stdout.decode(encoding)
    assert not response.stderr
    if json_mode:
        report = json.loads(output)
        assert report["exit_code"] == expected
        assert base64.b64decode(report["raw"]["stdout_base64"]).decode() == report["raw"]["stdout"]
        assert report["raw"]["exit_code"] == 2
    else:
        assert "Raw Git exit: 2" in output


def test_cached_stat_matching_converted_worktree_uses_objects(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    simple(root, base, b"\n")
    write(root, SUBJECT, b"converted\r\n")
    # Prime ONLY the disposable fixture before staging: avoid Git's racy-clean
    # timestamp protection, so this tests actual stat reuse rather than a reread.
    os.utime(root / SUBJECT, (1_600_000_000, 1_600_000_000))
    # Git records stat information for these CRLF working bytes while staging LF.
    git(root, "-c", "core.autocrlf=true", "add", "--all")
    assert git(root, "show", ":" + SUBJECT) == "converted"
    c = gate.Candidate(root, "cached")
    assert c.required(SUBJECT) == b"converted\n"
    legacy = c.git.run("diff", "--cached", "--check", "--no-ext-diff", "--no-textconv")
    if os.name == "nt":
        assert b"+converted\r\n" in legacy.stdout  # Reproduce the Windows stat-reuse defect.
    index_before = (root / ".git/index").read_bytes()
    stat_before = (root / SUBJECT).stat()
    result = run(root)
    assert_code(result, 0)
    assert result["raw"]["exit_code"] == 0
    assert "--cached" not in result["raw"]["command"]
    # Ambient config never changes which selected objects feed diagnostics.
    config = root.parent / (root.name + "-global.config")
    config.write_text("[core]\n autocrlf = input\n", encoding="ascii")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    assert run(root) == result
    assert_code(run(root, "worktree"), 1)
    assert (root / ".git/index").read_bytes() == index_before
    assert (root / SUBJECT).stat().st_mtime_ns == stat_before.st_mtime_ns
    assert (root / SUBJECT).read_bytes() == b"converted\r\n"


@pytest.mark.parametrize("mode", ["cached", "worktree"])
def test_synthetic_helpers_independent_of_checkout_eol(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    root, base = repository
    original = Path.read_bytes

    def converted(path: Path) -> bytes:
        raw = original(path)
        return (
            raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            if path in {SCRIPT, GATE_SCRIPT}
            else raw
        )

    with monkeypatch.context() as context:
        context.setattr(Path, "read_bytes", converted)
        simple(root, base)
    assert b"\r\n" not in (root / gate.CHECKER).read_bytes()
    assert_code(run(root, mode), 0)
    write(root, SUBJECT, b"ordinary defect \n")
    if mode == "cached":
        stage(root)
    assert_code(run(root, mode), 1)
    write(root, RECORD, (root / RECORD).read_bytes() + b"corrupt\n")
    if mode == "cached":
        stage(root)
    assert_code(run(root, mode), 2)


@pytest.mark.parametrize("expected", [0, 1, 2])
def test_powershell_redirected_unicode_json_retains_exit(
    repository: tuple[Path, str], expected: int
) -> None:
    powershell = shutil.which("powershell.exe")
    if powershell is None:
        pytest.skip("Windows PowerShell 5.1 unavailable")
    root, base = repository
    setup(root)
    archive = retain(root, base, {SUBJECT: b"clean\n"}, record="docs/reviews/tiếng-Việt/review.md")
    if expected == 1:
        write(root, "tiếng-Việt.txt", "lỗi \n".encode())
    elif expected == 2:
        write(root, archive, b"{}\n")
    stage(root)
    output = root / "redirected.json"
    harness = root / "redirect.ps1"
    python = sys.executable.replace("'", "''")
    script = str(root / "scripts/check_git_whitespace.py").replace("'", "''")
    target = str(output).replace("'", "''")
    harness.write_text(
        "$env:PYTHONIOENCODING = 'ascii:strict'\n"
        f"& '{python}' -B '{script}' --cached --json > '{target}'\nexit $LASTEXITCODE\n",
        encoding="ascii",
    )
    response = subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", str(harness)],
        capture_output=True,
        check=False,
    )
    assert response.returncode == expected, response.stderr
    assert json.loads(output.read_text(encoding="utf-16"))["exit_code"] == expected
