"""Offline behavioral corruption, losslessness and no-overwrite boundary tests."""

from __future__ import annotations

import base64
import copy
import gzip
import hashlib
import importlib.util
import io
import json
import os
import sys
import tarfile
from pathlib import Path
from typing import Any, cast

import pytest

SPEC = importlib.util.spec_from_file_location(
    "git_recording_retention",
    Path(__file__).resolve().parents[2] / "scripts/check_git_recording_retention.py",
)
assert SPEC is not None and SPEC.loader is not None
g = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = g
SPEC.loader.exec_module(g)

Fixture = tuple[Path, Any, dict[str, bytes]]


def test_supplement_namespace_preserves_base(bundle: Fixture) -> None:
    root, contract, payloads = bundle
    before = (root / g.MANIFEST).read_bytes()
    storage = g.ROOT + "/supplement-test"
    g.prepare(root, contract, storage)
    assert (
        g.validate(
            root, root / storage / "provenance.json", contract, retention_only=True, storage=storage
        )
        == payloads
    )
    assert (root / g.MANIFEST).read_bytes() == before
    with pytest.raises(g.InvalidRetention):
        g.prepare(root, contract, storage)


def test_external_preparation_is_reproducible(bundle: Fixture, tmp_path: Path) -> None:
    from datetime import UTC, datetime

    root, contract, payloads = bundle
    target_a = tmp_path / "prepare-a"
    target_b = tmp_path / "prepare-b"
    observed_at = datetime(2026, 11, 6, tzinfo=UTC)
    for target in (target_a, target_b):
        g.prepare(root, contract, g.M2, artifact_root=target, observed_at=observed_at)
        assert (
            g.validate(
                root,
                target / g.M2 / "provenance.json",
                contract,
                retention_only=True,
                storage=g.M2,
                artifact_root=target,
            )
            == payloads
        )
    assert not (root / g.M2).exists()
    assert {
        p.relative_to(target_a): p.read_bytes() for p in target_a.rglob("*") if p.is_file()
    } == {p.relative_to(target_b): p.read_bytes() for p in target_b.rglob("*") if p.is_file()}


@pytest.fixture
def m2_checker_root(tmp_path: Path) -> Path:
    root = Path(__file__).resolve().parents[2]
    snapshot_path = (
        root / "docs/review-snapshots/governance-GOV-EP-001/gov-ep-001-2026-10-22-r01.json"
    )
    snapshot = json.loads(snapshot_path.read_bytes())
    assert snapshot["schema_version"] == 1

    # Preserve both historical verifier pins before materializing the M2 checker.
    checker_path = "scripts/check_agent_state.py"
    pins = {
        checker_path: "17dcf6b53e78a3db31cfb05468727a373e83ed8766b8b775f8b4be54f42346d5",
        "scripts/check_git_whitespace.py": (
            "8ba955f4953e1aef78669010e3df13de43056a11c29549ca886364caf1a9794e"
        ),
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
    g.create(tmp_path / checker_path, verifiers[checker_path])
    return tmp_path


def test_fixed_m2_scope_and_support_routes(m2_checker_root: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    contract = g.m2_supplement_contract(root)
    originals = g.originals(contract)
    assert len(originals) == 109 and len(contract.substitutions) == 41
    assert sum(entry["size"] for entry in originals.values()) == 3936030
    map_path = root / g.M2 / "r5-binding-recovery-01/R5-consumer-map.json"
    # The accepted M2 CP-M review pins the physical selection independently.
    map_raw = map_path.read_bytes()
    assert hashlib.sha256(map_raw).hexdigest() == (
        "bbfdcdfd66d576a10c8f59320812d917ee25566589958dc54d38b072f604523a"
    )
    selected = set(json.loads(map_raw)["selected_physical"])
    checker = g.m2_governance(m2_checker_root, selected)
    aux = g.m2_support(root, checker, selected)
    assert len(aux) == 24 and not set(originals).intersection(aux)
    for name, raw in aux.items():
        if (root / name).is_file():
            assert (root / name).read_bytes() == raw
    manifest = root / g.M2 / "provenance.json"
    # The selected checkout omits duplicate historical originals. The checker still
    # validates every archived original and compares any live copies against it.
    present_originals = {name for name in originals if (root / name).exists()}
    payloads = g.validate(
        root, manifest, contract, storage=g.M2, selected=selected | present_originals
    )
    commit_a_prefix = contract.bundles[0]["prefix"]
    commit_a_selected = {p for p in selected if p.startswith(commit_a_prefix)}
    commit_a_payloads = {p: raw for p, raw in payloads.items() if p.startswith(commit_a_prefix)}
    assert len(commit_a_selected) == 18
    assert commit_a_selected <= set(payloads)
    assert len(commit_a_payloads) == 38
    g.m2_metadata(root, checker, payloads, selected)


def test_m2_exact_selection_rejects_missing_store_and_physical_raw_alias(
    m2_checker_root: Path,
) -> None:
    root = Path(__file__).resolve().parents[2]
    map_path = root / g.M2 / "r5-binding-recovery-01/R5-consumer-map.json"
    selected = set(json.loads(map_path.read_bytes())["selected_physical"])
    checker = g.m2_governance(m2_checker_root, selected)
    aux = g.m2_support(root, checker, selected)
    missing = selected - {g.M2 + "/r5-support/independent-review-source.txt.gz"}
    with pytest.raises(g.InvalidRetention, match="required M2 input omitted"):
        g.m2_support(root, checker, missing)
    with pytest.raises(g.InvalidRetention, match="duplicate paths"):
        g.m2_support(root, checker, selected | {next(iter(aux))})


@pytest.mark.parametrize("mutation", ["trailing", "concatenated", "truncated", "expansion", "pin"])
def test_m2_support_gzip_fails_closed(mutation: str) -> None:
    raw = b"historical\r\n"
    expected = g.identity(raw)
    packed = gzip.compress(raw)
    assert g.support_gzip(packed, expected) == raw
    if mutation == "trailing":
        packed += b"trailing bytes"
    elif mutation == "concatenated":
        packed += packed
    elif mutation == "truncated":
        packed = packed[:-1]
    elif mutation == "expansion":
        expected["size"] = 1
    else:
        expected["sha256"] = "0" * 64
    with pytest.raises(g.InvalidRetention, match="support gzip integrity"):
        g.support_gzip(packed, expected)


def test_projected_handoff_rejects_missing_repeated_and_reordered_markers() -> None:
    opening = b"<!-- valid:start -->\n"
    closing = b"<!-- valid:end -->\n\n"
    block = opening + b"payload\n" + closing
    assert g.handoff_block(b"prefix\n" + block + b"suffix\n", "valid") == block
    for invalid in (opening, block + block, closing + opening):
        with pytest.raises(g.InvalidRetention, match="handoff marker"):
            g.handoff_block(invalid, "valid")


@pytest.fixture
def orchestration(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setitem(sys.modules, "check_git_recording_retention", g)
    spec = importlib.util.spec_from_file_location(
        "run_m2_supplement",
        Path(__file__).resolve().parents[2] / "scripts/run_m2_supplement.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_m2_replacement_preserves_interrupted_journal(
    orchestration: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = tmp_path / "original.txt"
    original.write_bytes(b"raw\r\n")
    journal = tmp_path / "journal"
    raw = g.identity(original.read_bytes())

    def blocked(source: Path, destination: Path) -> None:
        assert source.read_bytes() == b"reference\n" and destination == original
        assert (journal / "intent.json").is_file()
        raise PermissionError("synthetic blocked atomic replacement")

    with monkeypatch.context() as patch:
        patch.setattr(orchestration.os, "replace", blocked)
        with pytest.raises(PermissionError, match="synthetic blocked"):
            orchestration.replace_original(original, raw, b"reference\n", journal)
    assert original.read_bytes() == b"raw\r\n" and not (journal / "done.json").exists()
    with pytest.raises(g.InvalidRetention, match="temporary file exists"):
        orchestration.replace_original(original, raw, b"reference\n", journal)


@pytest.mark.parametrize("mode", ["cached", "worktree"])
def test_m2_longpaths_adapter_only_changes_raw_diff(
    orchestration: Any, tmp_path: Path, mode: str
) -> None:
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
        str(tmp_path),
    ]
    revisions = ["a" * 40, "b" * 40] if mode == "cached" else ["b" * 40, "c" * 40]
    raw = prefix + list(orchestration.RAW_DIFF) + revisions
    assert orchestration.longpaths_command(raw, tmp_path) == [
        "git",
        "-c",
        "core.longpaths=true",
        *raw[1:],
    ]
    config = [*prefix, "config", "--list"]
    assert orchestration.longpaths_command(config, tmp_path) is config
    assert orchestration.longpaths_command(raw, tmp_path / "other") is raw
    with pytest.raises(g.InvalidRetention, match="comparison arguments"):
        orchestration.longpaths_command([*raw, "--"], tmp_path)


@pytest.fixture
def bundle(tmp_path: Path) -> Fixture:
    payloads = {
        "evidence/a/README.md": b"Historical failure\r\n",
        "evidence/a/empty.log": b"",
        "evidence/b/proposal.patch": b" context \n+added\r\n",
        "evidence/b/failure.json": b'{"exit":1}\r\n',
        "evidence/c/qa.json": b'{"status":"historical PASS"}\r\n',
    }
    payloads["evidence/a/SHA256SUMS.txt"] = b"".join(
        f"{g.digest(payloads[path])}  {Path(path).name}\r\n".encode()
        for path in ["evidence/a/README.md", "evidence/a/empty.log"]
    )
    groups = []
    for prefix in ("evidence/a/", "evidence/b/", "evidence/c/"):
        members = [
            {"path": p, **g.identity(b)}
            for p, b in sorted(payloads.items())
            if p.startswith(prefix)
        ]
        groups.append(
            {
                "prefix": prefix,
                "count": len(members),
                "total_size": sum(x["size"] for x in members),
                "originals": members,
            }
        )
    contract = g.Contract(
        tuple(groups),
        ("evidence/a/README.md", "evidence/b/proposal.patch", "evidence/c/qa.json"),
        {p: g.identity(b) for p, b in payloads.items()},
        "a" * 64,
    )
    for path, data in payloads.items():
        g.create(tmp_path / path, data)
    g.prepare(tmp_path, contract)
    return tmp_path, contract, payloads


def validate(fixture: Fixture, retention_only: bool = True) -> dict[str, bytes]:
    root, contract, _ = fixture
    return cast(
        dict[str, bytes],
        g.validate(
            root,
            root / g.MANIFEST,
            contract,
            retention_only=retention_only,
        ),
    )


def test_lossless_restore_and_notice_modes(bundle: Fixture, tmp_path: Path) -> None:
    root, contract, original = bundle
    assert validate(bundle) == original
    destination = tmp_path / "restore"
    g.extract(validate(bundle), destination)
    assert {
        p.relative_to(destination).as_posix(): p.read_bytes()
        for p in destination.rglob("*")
        if p.is_file()
    } == original
    manifest_raw = (root / g.MANIFEST).read_bytes()
    manifest = g.decoded(manifest_raw)
    for name in contract.substitutions:
        (root / name).write_bytes(g.notice(name, manifest, manifest_raw))
    assert validate(bundle, retention_only=False) == original
    with pytest.raises(g.InvalidRetention, match="original/reference mismatch"):
        validate(bundle)
    assert original["evidence/a/empty.log"] == b""
    assert original["evidence/b/proposal.patch"].endswith(b"\r\n")


def test_no_overwrite_or_automatic_resume(bundle: Fixture, tmp_path: Path) -> None:
    root, contract, originals = bundle
    before = {p: (root / p).read_bytes() for p in originals}
    with pytest.raises(g.InvalidRetention, match="preparation output exists"):
        g.prepare(root, contract)
    g.extract(validate(bundle), tmp_path / "restored")
    with pytest.raises(g.InvalidRetention, match="destination exists"):
        g.extract(validate(bundle), tmp_path / "restored")
    assert before == {p: (root / p).read_bytes() for p in originals}


def test_interrupted_prepare_preserved(tmp_path: Path) -> None:
    # An incomplete intent is never treated as a successful or resumable promotion.
    intent = tmp_path / g.ROOT / "prepare-intent.json"
    g.create(intent, b'{"partial":true}\n')
    contract = g.Contract((), (), {}, "a" * 64)
    with pytest.raises(g.InvalidRetention, match="preparation output exists"):
        g.prepare(tmp_path, contract)
    assert intent.read_bytes() == b'{"partial":true}\n'


@pytest.mark.parametrize("target", ["manifest", "package", "prepared", "original"])
def test_corruption_fails_without_output(bundle: Fixture, tmp_path: Path, target: str) -> None:
    root, _, originals = bundle
    paths = {
        "manifest": root / g.MANIFEST,
        "package": root / g.ROOT / "retained/bundle-01.tar.gz",
        "prepared": root / g.ROOT / "prepared/evidence/a/README.md",
        "original": root / "evidence/a/README.md",
    }
    path = paths[target]
    path.write_bytes(path.read_bytes() + b"corruption")
    destination = tmp_path / "must-not-exist"
    with pytest.raises((g.InvalidRetention, ValueError)):
        g.extract(validate(bundle), destination)
    assert not destination.exists()
    assert (root / "evidence/a/empty.log").read_bytes() == originals["evidence/a/empty.log"]


@pytest.mark.parametrize(
    "change",
    [
        "extra-field",
        "wrong-schema",
        "wrong-source",
        "wrong-analysis",
        "wrong-original",
        "wrong-package",
        "wrong-count",
        "wrong-subs",
        "wrong-checksums",
        "no-timezone",
    ],
)
def test_manifest_cannot_redefine_trust_roots(bundle: Fixture, change: str) -> None:
    root, _, _ = bundle
    path = root / g.MANIFEST
    m = g.decoded(path.read_bytes())
    if change == "extra-field":
        m["extra"] = True
    elif change == "wrong-schema":
        m["schema"] = "other"
    elif change == "wrong-source":
        m["source"]["head"] = "0" * 40
    elif change == "wrong-analysis":
        m["analysis_sha256"] = "b" * 64
    elif change == "wrong-original":
        m["originals"]["evidence/a/README.md"]["sha256"] = "b" * 64
    elif change == "wrong-package":
        m["packages"][0]["path"] = "elsewhere.tar.gz"
    elif change == "wrong-count":
        m["packages"][0]["member_count"] += 1
    elif change == "wrong-subs":
        m["substitutions"] = []
    elif change == "wrong-checksums":
        m["checksums"] = []
    else:
        m["created_at"] = "2026-11-05T00:00:00"
    path.write_bytes(g.encoded(m))
    with pytest.raises(g.InvalidRetention):
        validate(bundle)


@pytest.mark.parametrize("raw", [b'{"x":1,"x":2}', b'{"x":NaN}', b"\xef\xbb\xbf{}", b"[]"])
def test_strict_json(raw: bytes) -> None:
    with pytest.raises((g.InvalidRetention, ValueError)):
        g.decoded(raw)


@pytest.mark.parametrize(
    "name",
    [
        "../x",
        "/x",
        "C:/x",
        "a//x",
        "a/./x",
        "a\\x",
        "AUX.txt",
        ".git/x",
        "x. ",
        "x\x00",
        "x\ny",
        "x.",
        "a/../x",
    ],
)
def test_unsafe_names_rejected_before_extraction(tmp_path: Path, name: str) -> None:
    destination = tmp_path / "not-created"
    with pytest.raises(g.InvalidRetention):
        g.extract({name: b"payload"}, destination)
    assert not destination.exists()


@pytest.mark.parametrize("names", [["x", "X"], ["dir/a", "DIR/b"], ["x", "x/y"], ["x", "x"]])
def test_alias_collision_and_duplicate(names: list[str]) -> None:
    with pytest.raises(g.InvalidRetention):
        g.names_valid(names)


def tar_bytes(entries: list[tuple[str, bytes, bytes]], *, mode: int = 0o644) -> bytes:
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, payload, kind in entries:
            item = tarfile.TarInfo(name)
            item.mode, item.size, item.type = mode, len(payload), kind
            if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE):
                item.linkname = "target"
            archive.addfile(item, io.BytesIO(payload))
    return stream.getvalue()


def compress(raw: bytes) -> bytes:
    stream = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as f:
        f.write(raw)
    return stream.getvalue()


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "extra",
        "duplicate",
        "traversal",
        "absolute",
        "symlink",
        "hardlink",
        "device",
        "directory",
        "metadata",
        "content",
        "size",
        "case",
        "padding",
        "trailing-gzip",
        "trailing-data",
        "truncated",
        "expansion",
    ],
)
def test_untrusted_compressed_input(mutation: str) -> None:
    expected = {"a": g.identity(b"abc"), "empty": g.identity(b"")}
    entries = [("a", b"abc", tarfile.REGTYPE), ("empty", b"", tarfile.REGTYPE)]
    mode = 0o644
    if mutation == "missing":
        entries.pop()
    elif mutation == "extra":
        entries.append(("x", b"", tarfile.REGTYPE))
    elif mutation == "duplicate":
        entries.append(entries[0])
    elif mutation in {"traversal", "absolute", "case"}:
        name = {"traversal": "../a", "absolute": "/a", "case": "A"}[mutation]
        entries[0] = (name, b"abc", tarfile.REGTYPE)
    elif mutation in {"symlink", "hardlink", "device", "directory"}:
        kind = {
            "symlink": tarfile.SYMTYPE,
            "hardlink": tarfile.LNKTYPE,
            "device": tarfile.CHRTYPE,
            "directory": tarfile.DIRTYPE,
        }[mutation]
        entries[0] = ("a", b"", kind)
    elif mutation == "metadata":
        mode = 0o755
    elif mutation == "content":
        entries[0] = ("a", b"bad", tarfile.REGTYPE)
    elif mutation == "size":
        entries[0] = ("a", b"longer", tarfile.REGTYPE)
    raw = tar_bytes(entries, mode=mode)
    if mutation == "padding":
        raw = raw[:-1] + b"x"
    if mutation == "expansion":
        raw += b"\x00" * 20000
    packed = compress(raw)
    if mutation == "trailing-gzip":
        packed += compress(b"")
    elif mutation == "trailing-data":
        packed += b"trailer"
    elif mutation == "truncated":
        packed = packed[:-1]
    with pytest.raises((g.InvalidRetention, tarfile.TarError, ValueError)):
        g.unpack(packed, expected)


def test_checksums_missing_ambiguous_and_unsupported() -> None:
    meta = g.identity(b"original")
    baseline = {"a/file": meta}
    for raw in [b"unsupported format\n", ("0" * 64 + "  file\n").encode(), b""]:
        with pytest.raises(g.InvalidRetention):
            g.checksum_edges({"a/SHA256SUMS.txt": raw}, baseline)
    checksum = (meta["sha256"] + "\n").encode()
    with pytest.raises(g.InvalidRetention, match="ambiguous"):
        g.checksum_edges({"a/inventory.sha256": checksum}, {"x": meta, "y": meta})
    duplicate = ((meta["sha256"] + "  file\n") * 2).encode()
    with pytest.raises(g.InvalidRetention, match="duplicate checksum"):
        g.checksum_edges({"a/SHA256SUMS.txt": duplicate}, baseline)


def test_prepare_detects_unlisted_member_before_writes(bundle: Fixture, tmp_path: Path) -> None:
    _, contract, payloads = bundle
    root = tmp_path / "fresh"
    for path, data in payloads.items():
        g.create(root / path, data)
    g.create(root / "evidence/a/unlisted", b"extra")
    with pytest.raises(g.InvalidRetention, match="membership drift"):
        g.prepare(root, contract)
    assert not (root / g.MANIFEST).exists()


def test_prepare_detects_original_drift_before_writes(bundle: Fixture, tmp_path: Path) -> None:
    _, contract, payloads = bundle
    root = tmp_path / "fresh"
    for path, data in payloads.items():
        g.create(root / path, data)
    (root / "evidence/b/proposal.patch").write_bytes(b"normalized")
    with pytest.raises(g.InvalidRetention, match="original changed"):
        g.prepare(root, contract)
    assert not (root / g.MANIFEST).exists()


def test_reparse_detection_without_platform_privilege(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_lstat = Path.lstat

    class Reparse:
        st_mode = 0o40755
        st_file_attributes = 0x400

    def fake_lstat(path: Path, *, follow_symlinks: bool = False) -> Any:
        if path == tmp_path:
            return Reparse()
        return real_lstat(path)

    monkeypatch.setattr(Path, "lstat", fake_lstat)
    with pytest.raises(g.InvalidRetention, match="linked/reparse"):
        g.extract({"ordinary": b"data"}, tmp_path / "new")


def test_package_determinism_and_wrong_gzip_metadata() -> None:
    payloads = {"z": b"\r\n", "a": b""}
    packed = g.package_bytes(payloads)
    assert packed == g.package_bytes(dict(reversed(list(payloads.items()))))
    expected = {p: g.identity(b) for p, b in payloads.items()}
    assert g.unpack(packed, expected) == payloads
    bad = bytearray(packed)
    bad[4] = 1
    with pytest.raises(g.InvalidRetention, match="gzip metadata"):
        g.unpack(bytes(bad), expected)


def test_manifest_reference_is_not_native_output(bundle: Fixture) -> None:
    root, contract, _ = bundle
    m = g.decoded((root / g.MANIFEST).read_bytes())
    raw = g.encoded(m)
    ref = json.loads(g.notice("evidence/c/qa.json", m, raw))
    assert ref["kind"] == "historical-evidence-reference"
    assert "status" not in ref and "exit_code" not in ref
    assert "not native output" in ref["meaning"]
    assert len(g.checksum_edges(validate(bundle), contract.baseline)) == 2


def test_contract_outside_duplicate_and_bad_size(bundle: Fixture) -> None:
    _, contract, _ = bundle
    for field in ("outside", "duplicate", "size"):
        groups = copy.deepcopy(contract.bundles)
        subs = contract.substitutions
        if field == "outside":
            subs = (*subs, "not/retained")
        elif field == "duplicate":
            groups[0]["originals"].append(groups[0]["originals"][0])
        else:
            groups[0]["originals"][0]["size"] = True
        with pytest.raises(g.InvalidRetention):
            g.originals(g.Contract(groups, subs, contract.baseline, contract.analysis_sha256))


def test_boolean_package_metadata_is_not_an_integer(bundle: Fixture) -> None:
    root, _, _ = bundle
    path = root / g.MANIFEST
    manifest = g.decoded(path.read_bytes())
    assert manifest["packages"][2]["member_count"] == 1
    manifest["packages"][2]["member_count"] = True
    path.write_bytes(g.encoded(manifest))
    with pytest.raises(g.InvalidRetention, match="stored package identity"):
        validate(bundle)


def test_validate_detects_extra_live_member(bundle: Fixture) -> None:
    root, _, _ = bundle
    g.create(root / "evidence/a/injected", b"not in approved membership")
    with pytest.raises(g.InvalidRetention, match="membership drift"):
        validate(bundle)


def test_analysis_is_an_independent_trust_root(tmp_path: Path) -> None:
    g.create(tmp_path / g.ANALYSIS, g.encoded({"retention_bundles": []}))
    with pytest.raises(g.InvalidRetention, match="analysis pin mismatch"):
        g.load_contract(tmp_path)


def test_actual_symlink_parent_is_rejected(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip(
            "actual symlink creation unavailable; simulated reparse detection tested separately"
        )
    with pytest.raises(g.InvalidRetention, match="linked/reparse"):
        g.extract({"ordinary": b"data"}, link / "destination")
    assert list(target.iterdir()) == []


def test_partial_selected_subject_keeps_whole_retention(bundle: Fixture) -> None:
    root, contract, payloads = bundle
    selected = set(payloads) - {"evidence/b/failure.json"}
    (root / "evidence/b/failure.json").unlink()
    m = g.decoded((root / g.MANIFEST).read_bytes())
    for name in contract.substitutions:
        (root / name).write_bytes(g.notice(name, m, g.encoded(m)))
    assert g.validate(root, root / g.MANIFEST, contract, selected=selected) == payloads
    with pytest.raises(g.InvalidRetention, match="omits a required reference"):
        g.validate(root, root / g.MANIFEST, contract, selected=selected - {"evidence/c/qa.json"})
    g.create(root / "evidence/b/unselected-extra", b"must fail")
    with pytest.raises(g.InvalidRetention, match="membership drift"):
        g.validate(root, root / g.MANIFEST, contract, selected=selected)
