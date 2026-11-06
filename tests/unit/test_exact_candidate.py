"""Exact preparation uses only newly owned synthetic Git repositories."""

from __future__ import annotations

import importlib.util
import json
import os
import py_compile
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, cast

import pytest
from test_agent_state import RECORD, SUBJECT, git, write
from test_git_whitespace import gate, repository, simple, stage

sys.modules["check_git_whitespace"] = gate
SCRIPT = Path(__file__).resolve().parents[2] / "scripts/prepare_exact_candidate.py"
SPEC = importlib.util.spec_from_file_location("exact_candidate", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
exact = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(exact)
__all__ = ["repository"]


@pytest.fixture(autouse=True)
def isolated_bytecode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    prefix = tmp_path.with_name(tmp_path.name + "-bytecode")
    prefix.mkdir()
    monkeypatch.setenv("PYTHONPYCACHEPREFIX", str(prefix))
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setattr(sys, "pycache_prefix", str(prefix))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)


def destination(root: Path) -> Path:
    return root.with_name(root.name + "-candidate")


def prepared(root: Path, base: str) -> tuple[Path, Path, str]:
    simple(root, base)
    stage(root)
    output = destination(root)
    result = exact.prepare(root, output)
    assert result["exit_code"] == 0, result
    return output / "repo", output / "manifest.json", result["manifest_sha256"]


@pytest.mark.parametrize("autocrlf", ["true", "false", "input"])
def test_materialize_exact_bytes_preserve_source_and_bindings(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, autocrlf: str
) -> None:
    root, base = repository
    simple(root, base, b"\r\n")
    payloads = {
        "payload/lf": b"a\nb\n",
        "payload/crlf": b"a\r\nb\r\n",
        "payload/mixed": b"a\r\nb\nc\r\n\n",
        "payload/eof": b"no newline",
        "payload/binary": bytes(range(256)),
    }
    for path, raw in payloads.items():
        write(root, path, raw)
    stage(root)
    git(root, "update-index", "--chmod=+x", "--", "payload/eof")
    write(root, SUBJECT, b"unstaged user edit\n")
    write(root, "pytest.ini", b"untracked configuration\n")
    # Isolated config file affects only read-only ambient observation, not users.
    config = root.with_name(root.name + "-global.config")
    config.write_text(f"[core]\n autocrlf = {autocrlf}\n", encoding="ascii")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    before = {
        p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()
    }
    result = exact.prepare(root, destination(root))
    assert result["exit_code"] == 0, result
    manifest_path = destination(root) / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    copy = destination(root) / "repo"
    assert all((copy / p).read_bytes() == raw for p, raw in payloads.items())
    assert (copy / RECORD).read_bytes() == (root / RECORD).read_bytes()
    assert (copy / SUBJECT).read_bytes() != (root / SUBJECT).read_bytes()
    assert not (copy / "pytest.ini").exists()
    assert manifest["files"]["payload/eof"]["mode"] == "100755"
    assert autocrlf in str(manifest["ambient_conversion_origins"]["core.autocrlf"])
    assert exact.preflight(copy, manifest_path, result["manifest_sha256"])["exit_code"] == 0
    after = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert after == before
    # Preparation never uses hardlinks/alternates to share mutable objects.
    assert not (copy / ".git/objects/info/alternates").exists()


@pytest.mark.parametrize(
    "defect", ["eol", "missing", "extra", "ignored", "binding", "index", "manifest"]
)
def test_preflight_fails_closed_before_execution(repository: tuple[Path, str], defect: str) -> None:
    root, base = repository
    copy, manifest, sha = prepared(root, base)
    if defect == "eol":
        write(copy, gate.CHECKER, (copy / gate.CHECKER).read_bytes().replace(b"\n", b"\r\n"))
    elif defect == "missing":
        (copy / SUBJECT).unlink()
    elif defect == "extra":
        write(copy, "pytest.ini", b"[pytest]\n")
    elif defect == "ignored":
        write(copy, ".git/info/exclude", b"injected.py\n")
        write(copy, "injected.py", b"pass\n")
    elif defect == "binding":
        write(copy, RECORD, (copy / RECORD).read_bytes() + b"corruption\n")
    elif defect == "index":
        write(copy, SUBJECT, b"other\n")
        git(copy, "add", "--", SUBJECT)
    else:
        manifest.write_bytes(manifest.read_bytes() + b"\n")
    result = exact.preflight(copy, manifest, sha)
    assert result["exit_code"] == 2, result
    if defect in {"extra", "ignored"}:
        assert result["byte_inventory"]["extra"]


def test_runtime_cache_explicitly_separate_from_source(repository: tuple[Path, str]) -> None:
    root, base = repository
    copy, manifest, sha = prepared(root, base)
    write(copy, ".pytest_cache/v/cache/nodeids", b"[]")
    write(copy, "scripts/__pycache__/helper.cpython-312.pyc", b"runtime")
    write(copy, ".venv/Lib/site-packages/runtime.py", b"# separately trusted dependency runtime\n")
    result = exact.preflight(copy, manifest, sha)
    assert result["exit_code"] == 0, result
    write(copy, "scripts/injected.py", b"pass\n")
    assert exact.preflight(copy, manifest, sha)["exit_code"] == 2


@pytest.mark.parametrize("defect", ["absent", "writes", "effective", "populated", "internal"])
def test_preflight_requires_effective_empty_bytecode_isolation(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, defect: str
) -> None:
    root, base = repository
    copy, manifest, sha = prepared(root, base)
    if defect == "absent":
        monkeypatch.delenv("PYTHONPYCACHEPREFIX")
    elif defect == "writes":
        monkeypatch.setattr(sys, "dont_write_bytecode", False)
    elif defect == "effective":
        monkeypatch.setattr(sys, "pycache_prefix", None)
    elif defect == "populated":
        Path(os.environ["PYTHONPYCACHEPREFIX"]).joinpath("stale.pyc").write_bytes(b"stale")
    else:
        prefix = copy / "__pycache__"
        prefix.mkdir()
        monkeypatch.setenv("PYTHONPYCACHEPREFIX", str(prefix))
        monkeypatch.setattr(sys, "pycache_prefix", str(prefix))
    report = exact.preflight(copy, manifest, sha)
    assert report["exit_code"] == 2, report
    assert "bytecode" in str(report["errors"])


def obsolete_cache(source: Path, obsolete: bytes, prefix: str | None) -> Path:
    """Real timestamp pyc: selected source is restored with equal size/mtime."""
    selected = source.read_bytes()
    timestamp = source.stat()
    previous = sys.pycache_prefix
    try:
        sys.pycache_prefix = prefix
        source.write_bytes(obsolete.ljust(len(selected), b" "))
        assert source.stat().st_size == len(selected)
        os.utime(source, ns=(timestamp.st_atime_ns, timestamp.st_mtime_ns))
        cache = Path(cast(str, py_compile.compile(str(source), doraise=True)))
    finally:
        source.write_bytes(selected)
        os.utime(source, ns=(timestamp.st_atime_ns, timestamp.st_mtime_ns))
        sys.pycache_prefix = previous
    return cache


@pytest.mark.parametrize("location", ["adjacent", "ambient"])
def test_powershell_exact_execution_ignores_obsolete_timestamp_cache(
    repository: tuple[Path, str], location: str
) -> None:
    powershell = shutil.which("powershell.exe")
    if powershell is None:
        pytest.skip("Windows PowerShell 5.1 unavailable")
    root, base = repository
    simple(root, base)
    write(root, "payload.py", b'VALUE = "selected"\n')
    write(root, "scripts/prepare_exact_candidate.py", SCRIPT.read_bytes())
    write(root, "scripts/verify.ps1", SCRIPT.with_name("verify.ps1").read_bytes())
    stage(root)
    result = exact.prepare(root, destination(root))
    assert result["exit_code"] == 0, result
    copy = destination(root) / "repo"
    manifest = destination(root) / "manifest.json"
    ambient = destination(root) / "old-cache"
    ambient.mkdir()
    prefix = str(ambient) if location == "ambient" else None
    cache = obsolete_cache(copy / "payload.py", b'VALUE = "obsolete"\n', prefix)
    cache_raw = cache.read_bytes()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONPYCACHEPREFIX", None)
    if prefix:
        env["PYTHONPYCACHEPREFIX"] = prefix
    control = subprocess.run(
        [sys.executable, "-B", "-c", "import payload; print(payload.VALUE)"],
        cwd=copy,
        env=env,
        capture_output=True,
        check=False,
    )
    assert control.returncode == 0 and control.stdout.strip() == b"obsolete"
    # Poison preflight's own import too: isolation must start before that import.
    gate_cache = obsolete_cache(
        copy / "scripts/check_git_whitespace.py",
        b'raise RuntimeError("obsolete gate cache executed")\n',
        prefix,
    )
    gate_raw = gate_cache.read_bytes()
    write(copy, ".venv/Scripts/python.exe", b"placeholder; function invokes existing interpreter")

    def quote(path: str | Path) -> str:
        return str(path).replace("'", "''")

    harness = destination(root) / "runner.ps1"
    harness.write_text(
        f"""
Import-Module Microsoft.PowerShell.Utility
$taskPrefixBefore = $env:PYTHONPYCACHEPREFIX
$taskWriteBefore = $env:PYTHONDONTWRITEBYTECODE
function uv {{
    & '{quote(sys.executable)}' -B -c 'import payload; print(payload.VALUE)'
    if ($args -contains 'heads' -or $args -contains 'current') {{ 'abc123 (head)' }}
    $global:LASTEXITCODE = 0
}}
function .venv/Scripts/python.exe {{
    if ($args -contains 'preflight') {{ & '{quote(sys.executable)}' @args }}
    else {{ $global:LASTEXITCODE = 0 }}
}}
& '{quote(copy / "scripts/verify.ps1")}' -ExactCandidateManifest '{quote(manifest)}' `
    -ExactCandidateManifestSha256 '{result["manifest_sha256"]}'
$taskResult = $LASTEXITCODE
if ($env:PYTHONPYCACHEPREFIX -ne $taskPrefixBefore -or
    $env:PYTHONDONTWRITEBYTECODE -ne $taskWriteBefore) {{ exit 99 }}
exit $taskResult
""",
        encoding="utf-8",
    )
    response = subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", str(harness)],
        env=env,
        capture_output=True,
        check=False,
    )
    output = response.stdout.decode(errors="replace") + response.stderr.decode(errors="replace")
    assert response.returncode == 0, output
    assert "selected" in output.splitlines() and "obsolete" not in output.splitlines(), output
    reports = list(destination(root).glob("run-*/before.json"))
    assert len(reports) == 1
    for name in ("before.json", "after.json"):
        report = json.loads(reports[0].with_name(name).read_bytes())
        assert report["exit_code"] == 0 and report["bytecode_policy"]["empty"], report
    prefixes = list(reports[0].parent.glob("python-cache-*"))
    assert len(prefixes) > 5 and all(not list(p.iterdir()) for p in prefixes)
    assert cache.read_bytes() == cache_raw and gate_cache.read_bytes() == gate_raw


@pytest.mark.parametrize(
    "fault", ["link-mode", "unmerged", "attributes", "filter", "unsafe", "runtime-source"]
)
def test_preparation_rejects_unsupported_source(repository: tuple[Path, str], fault: str) -> None:
    root, base = repository
    simple(root, base)
    oid = git(root, "rev-parse", ":base.txt")
    if fault == "link-mode":
        git(root, "update-index", "--add", "--cacheinfo", f"120000,{oid},link")
    elif fault == "unmerged":
        response = gate.Git(root).run(
            "update-index", "--index-info", data=f"100644 {oid} 1\tconflict\n".encode()
        )
        assert response.returncode == 0
    elif fault == "attributes":
        write(root, ".git/info/attributes", b"* text\n")
    elif fault == "filter":
        git(root, "config", "filter.marker.clean", "a-command-that-must-not-run")
    elif fault == "runtime-source":
        git(root, "update-index", "--add", "--cacheinfo", f"100644,{oid},.venv/injected.py")
    else:
        # Only this synthetic index bypasses Git's own path guard, so the
        # preparation helper's independent unsafe-path rejection is exercised.
        git(
            root,
            "-c",
            "core.protectNTFS=false",
            "update-index",
            "--add",
            "--cacheinfo",
            f"100644,{oid},NUL.txt",
        )
    before = (root / ".git/index").read_bytes()
    result = exact.prepare(root, destination(root))
    assert result["exit_code"] == 2, result
    assert (destination(root) / "preparation.json").exists()
    assert (root / ".git/index").read_bytes() == before


def test_existing_destination_never_modified(repository: tuple[Path, str]) -> None:
    root, base = repository
    copy, manifest, sha = prepared(root, base)
    before = manifest.read_bytes()
    with pytest.raises(gate.GateError, match="already exists"):
        exact.prepare(root, destination(root))
    assert manifest.read_bytes() == before
    assert exact.preflight(copy, manifest, sha)["exit_code"] == 0


def test_unicode_repository_location_preserves_exact_candidate(
    repository: tuple[Path, str],
) -> None:
    root, base = repository
    renamed = root.with_name(root.name + "-tiếng-Việt")
    root.rename(renamed)  # Only this newly owned disposable fixture is moved.
    copy, manifest, sha = prepared(renamed, base)
    assert exact.preflight(copy, manifest, sha)["exit_code"] == 0


def test_runtime_growth_does_not_waive_attribute_rejection(repository: tuple[Path, str]) -> None:
    root, base = repository
    copy, manifest, sha = prepared(root, base)
    write(copy, ".pytest_cache/.gitattributes", b"* -whitespace\n")
    result = exact.preflight(copy, manifest, sha)
    assert result["exit_code"] == 2
    assert any("attributes" in error for error in result["errors"])


def test_concurrent_source_drift_retains_failure(
    repository: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, base = repository
    simple(root, base)
    original = gate.Candidate.recheck

    def drift(candidate: Any) -> None:
        if candidate.root == root:
            write(root, "changed.txt", b"concurrent staged input\n")
            git(root, "add", "--", "changed.txt")
        original(candidate)

    monkeypatch.setattr(gate.Candidate, "recheck", drift)
    result = exact.prepare(root, destination(root))
    assert result["exit_code"] == 2
    assert any("drift" in error for error in result["errors"])
    assert (destination(root) / "preparation.json").exists()
    assert not (destination(root) / "manifest.json").exists()


@pytest.mark.parametrize(
    "before_code,after_code,cache_write",
    [(2, 0, False), (0, 2, False), (0, 0, False), (0, 0, True)],
)
def test_powershell_exact_preflight_blocks_checks_and_postflight_fails(
    tmp_path: Path, before_code: int, after_code: int, cache_write: bool
) -> None:
    powershell = shutil.which("powershell.exe")
    if powershell is None:
        pytest.skip("Windows PowerShell 5.1 unavailable")
    folder = tmp_path / "scripts"
    folder.mkdir()
    (folder / "verify.ps1").write_bytes(SCRIPT.with_name("verify.ps1").read_bytes())
    write(
        tmp_path, ".venv/Scripts/python.exe", b"fixture placeholder; function intercepts execution"
    )
    envelope = tmp_path / "envelope"
    envelope.mkdir()
    manifest = envelope / "manifest.json"
    manifest.write_bytes(b"{}")
    shim = f"""
Import-Module Microsoft.PowerShell.Utility
function uv {{
    Write-Host ('MOCK-CHECK ' + ($args -join ' '))
    if ($args -contains 'heads' -or $args -contains 'current') {{ 'abc123 (head)' }}
    $global:LASTEXITCODE = 0
}}
function .venv/Scripts/python.exe {{
    $global:LASTEXITCODE = 0
    if ($args -contains 'preflight') {{
        Write-Host ('PREFLIGHT ' + ($args -join ' '))
        $global:LASTEXITCODE = {before_code}
        if (($args -join ' ') -match 'after.json') {{ $global:LASTEXITCODE = {after_code} }}
        elseif (${str(cache_write).lower()}) {{
            [IO.File]::WriteAllText((Join-Path $env:PYTHONPYCACHEPREFIX 'unexpected.pyc'), 'cache')
        }}
    }}
}}
$taskManifest = '{str(manifest).replace("'", "''")}'
& '{str(folder / "verify.ps1").replace("'", "''")}' `
    -ExactCandidateManifest $taskManifest -ExactCandidateManifestSha256 '{"0" * 64}'
exit $LASTEXITCODE
"""
    harness = tmp_path / "harness.ps1"
    harness.write_text(shim, encoding="ascii")
    response = subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-File", str(harness)],
        capture_output=True,
        check=False,
    )
    output = response.stdout.decode(errors="replace")
    expected = before_code or after_code or (2 if cache_write else 0)
    assert response.returncode == expected, output + response.stderr.decode(errors="replace")
    assert ("MOCK-CHECK" in output) == (before_code == 0 and not cache_write)
    assert "before.json" in output and "after.json" in output
    if cache_write:
        records = list(envelope.glob("run-*/01-Exact-candidate-preflight.json"))
        assert len(records) == 1
        record = json.loads(records[0].read_bytes())
        assert record["native_exit_code"] == 0 and record["exit_code"] == 2
