"""Governance validation uses synthetic evidence and isolated local Git repositories."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/check_agent_state.py"
SPEC = importlib.util.spec_from_file_location("agent_state_checker", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
checker = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = checker
SPEC.loader.exec_module(checker)

RECORD = "docs/reviews/task-example/review-example.md"
SUBJECT = "notes/example.md"


def write(root: Path, path: str, data: bytes) -> None:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)


def git(root: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    return (
        subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "-c",
                "user.name=Governance Test",
                "-c",
                "user.email=governance-test@example.invalid",
                "-c",
                "core.autocrlf=false",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=" + str(root / "no-hooks"),
                *args,
            ],
            env=env,
            check=True,
            capture_output=True,
        )
        .stdout.decode("utf-8")
        .strip()
    )


@pytest.fixture
def repository(tmp_path: Path) -> tuple[Path, str]:
    git(tmp_path, "init", "-b", "main")
    write(tmp_path, "base.txt", b"base\n")
    git(tmp_path, "add", "--", "base.txt")
    git(tmp_path, "commit", "-m", "base")
    return tmp_path, git(tmp_path, "rev-parse", "HEAD")


def block(name: str, data: dict[str, Any]) -> str:
    return f"<!-- {name}:v1\n{json.dumps(data)}\n-->\n"


def stage_data(root: Path) -> dict[str, Any]:
    sources = []
    for path in checker.SOURCES:
        write(root, path, b"canonical evidence\r\n")
        sources.append({"path": path, "sha256": checker.digest((root / path).read_bytes())})
    return {"sources": sources}


def review_data(base: str, data: bytes = b"reviewed\r\n") -> dict[str, Any]:
    return {
        "review_id": "review-example",
        "task": "task-example: bounded documentation",
        "verdict": "PASS",
        "base_revision": base,
        "reviewer_role": "independent reviewer",
        "subjects": [
            {
                "path": SUBJECT,
                "sha256": checker.digest(data),
                "size": len(data),
                "state": "untracked",
            }
        ],
    }


def parse(root: Path, data: dict[str, Any]) -> Any:
    return checker.parse_review(root, RECORD, block("agent-review-binding", data))


def test_stage_valid_and_raw_byte_drift(tmp_path: Path) -> None:
    data = stage_data(tmp_path)
    text = block("agent-current-stage-binding", data)
    checker.validate_stage(tmp_path, text)
    # Same decoded lines, different raw bytes: newline normalization must not mask drift.
    write(tmp_path, checker.SOURCES[0], b"canonical evidence\n")
    with pytest.raises(checker.InvalidEvidence, match="source drift"):
        checker.validate_stage(tmp_path, text)


def test_missing_source(tmp_path: Path) -> None:
    data = stage_data(tmp_path)
    (tmp_path / checker.SOURCES[0]).unlink()
    with pytest.raises(FileNotFoundError):
        checker.validate_stage(tmp_path, block("agent-current-stage-binding", data))


@pytest.mark.parametrize(
    "text",
    [
        "",
        '<!-- agent-current-stage-binding:v1\n{"sources":}\n-->',
        '<!-- agent-current-stage-binding:v1\n{"sources": [], "sources": []}\n-->',
        '<!-- agent-current-stage-binding:v1\n{"sources": NaN}\n-->',
        '<!-- agent-current-stage-binding:v2\n{"sources": []}\n-->',
        '<!-- agent-current-stage-binding:v1\n{"sources": []}',
        block("agent-current-stage-binding", {"sources": []}) * 2,
    ],
)
def test_malformed_stage_blocks(tmp_path: Path, text: str) -> None:
    with pytest.raises(checker.InvalidEvidence):
        checker.validate_stage(tmp_path, text)


@pytest.mark.parametrize("change", ["duplicate", "unsafe", "omitted", "unknown_field"])
def test_invalid_stage_sources(tmp_path: Path, change: str) -> None:
    data = stage_data(tmp_path)
    if change == "duplicate":
        data["sources"].append(data["sources"][0].copy())
    elif change == "unsafe":
        data["sources"][0]["path"] = "../escape"
    elif change == "omitted":
        data["sources"].pop()
    else:
        data["auto_authorize"] = True
    with pytest.raises(checker.InvalidEvidence):
        checker.validate_stage(tmp_path, block("agent-current-stage-binding", data))


@pytest.mark.parametrize("verdict", ["PASS", "PASS WITH NON-BLOCKING NOTES", "FAIL"])
def test_v1_allowed_verdicts(repository: tuple[Path, str], verdict: str) -> None:
    root, base = repository
    data = review_data(base)
    data["verdict"] = verdict
    review = parse(root, data)
    assert review.verdict == verdict
    assert not review.legacy


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("verdict", "looks good"),
        ("verdict", []),
        ("task", ""),
        ("base_revision", "HEAD"),
        ("base_revision", "--help"),
        ("review_id", "another-record"),
        ("reviewer_role", ""),
    ],
)
def test_invalid_review_metadata(tmp_path: Path, field: str, value: object) -> None:
    data = review_data("a" * 40)
    data[field] = value
    with pytest.raises(checker.InvalidEvidence):
        parse(tmp_path, data)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sha256", "invalid"),
        ("sha256", "A" * 64),
        ("size", -1),
        ("size", True),
        ("size", "3"),
        ("state", "impossible"),
        ("state", []),
        ("state", None),
        ("path", RECORD),
        ("path", "../escape"),
        ("path", "/absolute"),
        ("path", "C:/absolute"),
    ],
)
def test_invalid_review_subject(tmp_path: Path, field: str, value: object) -> None:
    data = review_data("a" * 40)
    data["subjects"][0][field] = value
    with pytest.raises(checker.InvalidEvidence):
        parse(tmp_path, data)


def test_duplicate_subjects(tmp_path: Path) -> None:
    data = review_data("a" * 40)
    data["subjects"].append(data["subjects"][0].copy())
    with pytest.raises(checker.InvalidEvidence, match="duplicate subject"):
        parse(tmp_path, data)


@pytest.mark.parametrize(
    "path",
    [
        "../outside",
        "a/../b",
        "a\\b",
        "C:relative",
        "//host/share",
        "/etc/passwd",
        "a//b",
        "a/./b",
        "a/",
        "a\x00b",
        ".git/config",
        "NUL",
        "aux.txt",
        "a.",
        "a:b",
    ],
)
def test_path_rejection(tmp_path: Path, path: str) -> None:
    with pytest.raises(checker.InvalidEvidence):
        checker.safe_path(tmp_path, path)


def test_symlink_escape(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("platform does not permit test symlink creation")
    with pytest.raises(checker.InvalidEvidence, match="symlink"):
        checker.safe_path(tmp_path, "link/file")


def legacy(base: str) -> str:
    content = b"reviewed\r\n"
    row = (
        f"| `{checker.digest(content)}` | [`{SUBJECT}`](../../../{SUBJECT}) "
        f"| {len(content)} | Untracked (new file) |"
    )
    return f"""# Independent Review Record: task-example

- **Review ID:** `review-example`
- **Qualified Task / Scope:** `task-example` (bounded doc change)
- **Reviewer:** Independent test reviewer
- **Base Revision (HEAD):** `{base}` (base)
- **Tracked Diff Patch SHA-256:** `{"b" * 64}` (1,234 bytes)
- **Raw Subject File SHA-256 Manifest (1 files):**

| SHA-256 Checksum | File Path | Byte Size | Git State |
| :--- | :--- | :--- | :--- |
{row}

## 3. Verdict

### **PASS WITH NON-BLOCKING NOTES**

## 4. Findings
None blocking.
"""


def test_generic_legacy_compatibility(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    report = legacy(base).replace("\n", "\r\n")
    review = checker.parse_review(root, RECORD, report)
    assert review.legacy and review.supplemental_patch
    assert checker.resolve_snapshot(root, review, checker.Git(root)) == ("live", None)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Untracked (new file)", "IMPOSSIBLE"),
        ("(1 files)", "(2 files)"),
        ("b" * 64, "bad-patch-hash"),
        ("../../../notes/example.md", "../../../wrong.md"),
        ("PASS WITH NON-BLOCKING NOTES", "MAYBE"),
    ],
)
def test_malformed_legacy(tmp_path: Path, old: str, new: str) -> None:
    with pytest.raises(checker.InvalidEvidence):
        checker.parse_review(tmp_path, RECORD, legacy("a" * 40).replace(old, new))


def test_live_then_historical_snapshot(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    review = parse(root, review_data(base))
    plumbing = checker.Git(root)
    assert checker.resolve_snapshot(root, review, plumbing) == ("live", None)
    git(root, "add", "--", SUBJECT)
    git(root, "commit", "-m", "reviewed snapshot")
    committed = git(root, "rev-parse", "HEAD")
    write(root, SUBJECT, b"later content\n")
    assert checker.resolve_snapshot(root, review, plumbing) == ("historical", committed)


def test_no_snapshot_match(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"never reviewed")
    with pytest.raises(checker.InvalidEvidence, match="neither live"):
        checker.resolve_snapshot(root, parse(root, review_data(base)), checker.Git(root))


def test_nonexistent_base_fails_even_live_match(repository: tuple[Path, str]) -> None:
    root, _ = repository
    write(root, SUBJECT, b"reviewed\r\n")
    with pytest.raises(checker.InvalidEvidence, match="Git rev-parse failed"):
        checker.resolve_snapshot(root, parse(root, review_data("0" * 40)), checker.Git(root))


def test_unreachable_snapshot_is_not_evidence(repository: tuple[Path, str]) -> None:
    root, base = repository
    git(root, "checkout", "-b", "other")
    write(root, SUBJECT, b"reviewed\r\n")
    git(root, "add", "--", SUBJECT)
    git(root, "commit", "-m", "unreachable from main")
    other = git(root, "rev-parse", "HEAD")
    git(root, "checkout", "main")
    with pytest.raises(checker.InvalidEvidence, match="neither live"):
        checker.resolve_snapshot(root, parse(root, review_data(base)), checker.Git(root))
    with pytest.raises(checker.InvalidEvidence, match="not an ancestor"):
        checker.resolve_snapshot(root, parse(root, review_data(other)), checker.Git(root))


def test_manifest_must_match_one_whole_snapshot(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    write(root, "second.txt", b"old")
    git(root, "add", "--", SUBJECT, "second.txt")
    git(root, "commit", "-m", "first half")
    write(root, SUBJECT, b"different")
    write(root, "second.txt", b"new")
    git(root, "add", "--", SUBJECT, "second.txt")
    git(root, "commit", "-m", "second half")
    data = review_data(base)
    data["subjects"].append({"path": "second.txt", "sha256": checker.digest(b"new"), "size": 3})
    with pytest.raises(checker.InvalidEvidence, match="neither live"):
        checker.resolve_snapshot(root, parse(root, data), checker.Git(root))


def test_deleted_subject(repository: tuple[Path, str]) -> None:
    root, base = repository
    data = review_data(base)
    data["subjects"] = [{"path": "absent.txt", "state": "deleted"}]
    assert checker.resolve_snapshot(root, parse(root, data), checker.Git(root)) == ("live", None)
    data["subjects"][0]["sha256"] = "a" * 64
    with pytest.raises(checker.InvalidEvidence, match="deleted subject"):
        parse(root, data)


def governance_fixture(root: Path, base: str) -> None:
    for path in checker.CORE:
        write(root, path, b"# Fixture\n")
    data = stage_data(root)
    write(
        root,
        checker.STAGE,
        (
            "DERIVED / NON-AUTHORITATIVE.\nSECURITY HOLD ACTIVE; no publication authorized.\n"
            + block("agent-current-stage-binding", data)
        ).encode(),
    )
    write(root, "AGENTS.md", b"SECURITY HOLD remains ACTIVE; no publication is authorized.\n")
    write(root, "docs/agent/task_routing.md", b"Successful routing does not equal authorization.\n")
    write(
        root,
        "docs/agent/review_contract.md",
        (
            b"Review-only work remains read-only: no fixes,\n"
            b"If a reviewer is separately authorized to fix,\n"
        ),
    )
    write(
        root,
        "docs/reviews/README.md",
        (b"Review records are evidence, not canonical task status or acceptance authority.\n"),
    )
    write(root, SUBJECT, b"reviewed\r\n")
    write(root, RECORD, block("agent-review-binding", review_data(base)).encode())


def test_end_to_end_deterministic_json_and_exit(
    repository: tuple[Path, str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root, base = repository
    governance_fixture(root, base)
    monkeypatch.setattr(checker, "__file__", str(root / "scripts/check_agent_state.py"))
    assert checker.main(["--json"]) == 0
    first = capsys.readouterr().out
    assert json.loads(first)["status"] == "PASS"
    assert checker.main(["--json"]) == 0
    assert capsys.readouterr().out == first
    write(root, "docs/agent/task_routing.md", b"permission bypass\n")
    write(root, checker.SOURCES[0], b"drift\n")
    assert checker.main(["--json"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "FAIL"
    assert {f["code"] for f in result["findings"]} == {"INVARIANT_ROUTING", "STAGE_BINDING"}
    assert result["findings"] == sorted(result["findings"], key=lambda f: (f["path"], f["code"]))
    assert checker.render(result) == checker.render(checker.check(root))


@pytest.mark.parametrize(
    "path",
    [
        checker.STAGE,
        "docs/agent/task_routing.md",
        "docs/agent/review_contract.md",
        "docs/reviews/README.md",
        "AGENTS.md",
        "docs/agent/task_execution_contract.md",
    ],
)
def test_core_guarantees_cannot_disappear(repository: tuple[Path, str], path: str) -> None:
    root, base = repository
    governance_fixture(root, base)
    (root / path).unlink()
    assert checker.check(root)["status"] == "FAIL"


def test_malformed_record_is_not_silently_ignored(repository: tuple[Path, str]) -> None:
    root, base = repository
    governance_fixture(root, base)
    write(root, "docs/reviews/task-example/broken.md", b"not a valid review")
    result = checker.check(root)
    assert result["status"] == "FAIL"
    assert any(f["code"] == "REVIEW_BINDING" for f in result["findings"])


@pytest.mark.parametrize("change", ["version", "duplicate_key", "unknown", "normative_patch"])
def test_v1_strict_schema(tmp_path: Path, change: str) -> None:
    data = review_data("a" * 40)
    if change == "unknown":
        data["automatic_acceptance"] = True
    if change == "normative_patch":
        data["patch"] = {"sha256": "b" * 64, "size": 5, "role": "normative"}
    text = block("agent-review-binding", data)
    if change == "version":
        text = text.replace(":v1", ":v2")
    if change == "duplicate_key":
        text = text.replace('"verdict": "PASS"', '"verdict": "PASS", "verdict": "FAIL"')
    with pytest.raises(checker.InvalidEvidence):
        checker.parse_review(tmp_path, RECORD, text)


def test_directory_now_still_allows_historical_match(repository: tuple[Path, str]) -> None:
    root, base = repository
    write(root, SUBJECT, b"reviewed\r\n")
    git(root, "add", "--", SUBJECT)
    git(root, "commit", "-m", "reviewed")
    expected = git(root, "rev-parse", "HEAD")
    (root / SUBJECT).unlink()
    (root / SUBJECT).mkdir()
    assert checker.resolve_snapshot(root, parse(root, review_data(base)), checker.Git(root)) == (
        "historical",
        expected,
    )


def test_symlink_guard_without_platform_privileges(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda p: p.name == "alias" or original(p))
    with pytest.raises(checker.InvalidEvidence, match="symlink"):
        checker.safe_path(tmp_path, "alias/file.md")


@pytest.mark.parametrize(
    ("path", "code"),
    [
        (checker.STAGE, "INVARIANT_DERIVED"),
        (checker.STAGE, "INVARIANT_HOLD"),
        ("AGENTS.md", "INVARIANT_HOLD"),
        ("docs/agent/task_routing.md", "INVARIANT_ROUTING"),
        ("docs/agent/review_contract.md", "INVARIANT_READ_ONLY"),
        ("docs/agent/review_contract.md", "INVARIANT_FIX_SCOPE"),
        ("docs/reviews/README.md", "INVARIANT_EVIDENCE"),
    ],
)
def test_missing_invariant_statement(tmp_path: Path, path: str, code: str) -> None:
    write(tmp_path, path, b"# Still exists, guarantee removed\n")
    assert any(f.path == path and f.code == code for f in checker.core_invariants(tmp_path))


def test_checker_does_not_write_and_fail_verdict_remains_evidence(
    repository: tuple[Path, str],
) -> None:
    root, base = repository
    governance_fixture(root, base)
    data = review_data(base)
    data["verdict"] = "FAIL"
    write(root, RECORD, block("agent-review-binding", data).encode())

    def inventory() -> dict[str, bytes]:
        return {
            p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()
        }

    before = inventory()
    result = checker.check(root)
    assert result["status"] == "PASS"  # Integrity PASS does not change the review's FAIL.
    assert inventory() == before
    assert (
        json.loads((root / RECORD).read_text().split("\n", 1)[1].split("\n-->")[0])["verdict"]
        == "FAIL"
    )
