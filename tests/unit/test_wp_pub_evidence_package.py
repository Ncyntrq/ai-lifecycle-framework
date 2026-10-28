"""Offline adversarial GOV-EP-004 storage and native Windows boundary checks."""

from __future__ import annotations

import copy
import gzip
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import tarfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

SPEC = importlib.util.spec_from_file_location(
    "wp_pub_evidence",
    Path(__file__).absolute().parents[2] / "scripts/check_wp_pub_evidence_package.py",
)
assert SPEC is not None and SPEC.loader is not None
ep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ep)

Bundle = tuple[Path, dict[str, bytes], dict[str, Any]]


def blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


@pytest.fixture
def bundle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Bundle:
    root = tmp_path / "repository"
    source: str = ep.SOURCE
    a, b, c, sums = (source + "/" + name for name in ("a.json", "b.log", "c.txt", "SHA256SUMS.txt"))
    payloads = {a: b'{"status":"FAIL"}\r\n', b: b"original diagnostic\r\n\r\n", c: b"clean\n"}
    rows = [("a.json", a), ("b.log", b), ("c.txt", c), ("a.json", a)]
    payloads[sums] = b"".join(
        hashlib.sha256(payloads[target]).hexdigest().encode() + b"  " + name.encode() + b"\r\n"
        for name, target in rows
    )
    pins = {
        path: (len(raw), hashlib.sha256(raw).hexdigest(), "100644", blob(raw))
        for path, raw in payloads.items()
    }
    candidate = copy.deepcopy(ep.SOURCE_CANDIDATE)
    candidate["evidence_aggregate"] = hashlib.sha256(
        b"".join(path.encode() + b"\0" + raw for path, raw in sorted(payloads.items()))
    ).hexdigest()
    monkeypatch.setattr(ep, "PINS", pins)
    monkeypatch.setattr(ep, "AFFECTED", frozenset((a, b, sums)))
    monkeypatch.setattr(ep, "CHECKSUM_ROWS", {sums: tuple(rows)})
    monkeypatch.setattr(ep, "SOURCE_CANDIDATE", candidate)
    monkeypatch.setattr(
        ep, "PROTECTED", {"protected.txt": hashlib.sha256(b"protected\n").hexdigest()}
    )
    monkeypatch.setattr(ep, "ADMISSION_SHA256", hashlib.sha256(b"admission\n").hexdigest())
    monkeypatch.setattr(ep, "AUTHORITY_SHA256", hashlib.sha256(b"explicit grant\n").hexdigest())
    stored = ep.package_bytes(payloads)
    manifest = ep.build_manifest(payloads, stored, "2026-10-28T00:00:00+00:00")
    manifest = copy.deepcopy(manifest)
    for path, raw in {
        **payloads,
        ep.PACKAGE: stored,
        ep.MANIFEST: ep.json_bytes(manifest),
        ep.ADMISSION: b"admission\n",
        ep.AUTHORITY: b"explicit grant\n",
        "protected.txt": b"protected\n",
    }.items():
        destination = root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
    install_successors(root, manifest)
    return root, payloads, manifest


def install_successors(root: Path, manifest: dict[str, Any]) -> None:
    raw = ep.json_bytes(manifest)
    for path in ep.AFFECTED:
        (root / path).write_bytes(ep.successor_bytes(path, manifest, raw))


def check(root: Path, **options: Any) -> dict[str, bytes]:
    result: dict[str, bytes] = ep.validate(root, root / ep.MANIFEST, **options)
    return result


def update_package(root: Path, manifest: dict[str, Any], raw: bytes) -> None:
    (root / ep.PACKAGE).write_bytes(raw)
    manifest["package"]["stored_size"] = len(raw)
    manifest["package"]["stored_sha256"] = hashlib.sha256(raw).hexdigest()
    (root / ep.MANIFEST).write_bytes(ep.json_bytes(manifest))
    install_successors(root, manifest)


def arbitrary_tar(
    payloads: dict[str, bytes], edit: Callable[[list[tuple[tarfile.TarInfo, bytes]]], None]
) -> bytes:
    rows = []
    for name, raw in sorted(payloads.items()):
        item = tarfile.TarInfo(name)
        item.size, item.mode = len(raw), 0o644
        item.uid = item.gid = item.mtime = 0
        item.uname = item.gname = ""
        rows.append((item, raw))
    edit(rows)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for item, raw in rows:
            archive.addfile(item, io.BytesIO(raw))
    compressed = io.BytesIO()
    with gzip.GzipFile(
        filename="", mode="wb", fileobj=compressed, mtime=0, compresslevel=9
    ) as stream:
        stream.write(buffer.getvalue())
    return compressed.getvalue()


def test_roundtrip_claims_metadata_and_determinism(bundle: Bundle, tmp_path: Path) -> None:
    root, payloads, _ = bundle
    assert check(root) == payloads
    packed = (root / ep.PACKAGE).read_bytes()
    assert packed == ep.package_bytes(dict(reversed(list(payloads.items()))))
    assert packed[:10] == b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff"
    with tarfile.open(fileobj=io.BytesIO(gzip.decompress(packed)), mode="r:") as archive:
        assert archive.getnames() == sorted(payloads)
        for item in archive:
            assert (item.mode, item.uid, item.gid, item.mtime) == (0o644, 0, 0, 0)
            assert item.type == tarfile.REGTYPE and not item.linkname and not item.pax_headers
    destination = tmp_path / "roundtrip"
    ep.extract(payloads, destination, root)
    assert {
        p.relative_to(destination).as_posix(): p.read_bytes()
        for p in destination.rglob("*")
        if p.is_file()
    } == payloads
    assert json.loads((destination / ep.SOURCE / "a.json").read_bytes())["status"] == "FAIL"
    descriptor = json.loads((root / ep.SOURCE / "a.json").read_bytes())
    assert (
        descriptor["original_sha256"] == hashlib.sha256(payloads[ep.SOURCE + "/a.json"]).hexdigest()
    )
    assert descriptor["member"] == ep.SOURCE + "/a.json"
    assert descriptor["supersession_role"] == "storage-reference-only; historical claims unchanged"


def test_retention_only_is_not_final_successor_qualification(bundle: Bundle) -> None:
    root, payloads, _ = bundle
    for path in ep.AFFECTED:
        (root / path).write_bytes(payloads[path])
    assert check(root, retention_only=True) == payloads
    with pytest.raises(ep.InvalidPackage, match="successor|UTF-8"):
        check(root)


@pytest.mark.parametrize(
    "kind",
    [
        "source",
        "relationship",
        "original",
        "successor",
        "authorization",
        "role",
        "runtime",
        "extra",
        "timestamp",
        "boolean-size",
        "boolean-profile",
        "boolean-relationship-line",
    ],
)
def test_provenance_tampering(bundle: Bundle, kind: str) -> None:
    root, _, manifest = bundle
    if kind == "source":
        manifest["source_candidate"]["admitted_execution_raw_index_baseline"] = "0" * 64
    elif kind == "relationship":
        manifest["original_checksum_relationships"][0]["expected_digest"] = "0" * 64
    elif kind == "original":
        manifest["originals"][0]["original_size"] += 1
    elif kind == "successor":
        manifest["successors"][0]["package_path"] = "elsewhere.gz"
    elif kind == "authorization":
        manifest["authorization_reference"]["sha256"] = "0" * 64
    elif kind == "role":
        manifest["supersession_role"] = "historical checks rerun"
    elif kind == "runtime":
        manifest["build_runtime"]["python_version"] = "3.12.0"
    elif kind == "extra":
        manifest["unknown"] = True
    elif kind == "timestamp":
        manifest["created_at"] = "2026-10-28T00:00:00"
    elif kind == "boolean-profile":
        manifest["package"]["profile"]["gzip_mtime"] = False
    elif kind == "boolean-relationship-line":
        manifest["original_checksum_relationships"][0]["line_1_based"] = True
    else:
        manifest["package"]["stored_size"] = True
    (root / ep.MANIFEST).write_bytes(ep.json_bytes(manifest))
    with pytest.raises(ep.InvalidPackage):
        check(root)


def test_duplicate_manifest_keys(bundle: Bundle) -> None:
    root, _, _ = bundle
    raw = (root / ep.MANIFEST).read_bytes()
    (root / ep.MANIFEST).write_bytes(
        raw.replace(b"{\n", b'{\n  "schema": "evidence-package-v1",\n', 1)
    )
    with pytest.raises(ep.InvalidPackage, match="duplicate"):
        check(root)


def test_coordinated_manifest_package_and_payload_tampering(bundle: Bundle) -> None:
    root, payloads, manifest = bundle
    path = ep.SOURCE + "/a.json"
    payloads[path] = b'{"status":"PASS"}\r\n'
    for item in manifest["originals"]:
        if item["original_logical_path"] == path:
            item["original_sha256"] = hashlib.sha256(payloads[path]).hexdigest()
            item["original_size"] = len(payloads[path])
    update_package(root, manifest, ep.package_bytes(payloads))
    with pytest.raises(ep.InvalidPackage, match="original pin"):
        check(root)


@pytest.mark.parametrize("kind", ["crc", "truncate", "extra-stream", "trailing", "mtime", "bomb"])
def test_compressed_stream_rejection(bundle: Bundle, kind: str) -> None:
    root, _, manifest = bundle
    raw = (root / ep.PACKAGE).read_bytes()
    if kind == "crc":
        raw = raw[:-8] + bytes([raw[-8] ^ 1]) + raw[-7:]
    elif kind == "truncate":
        raw = raw[:-3]
    elif kind == "extra-stream":
        raw += gzip.compress(b"", mtime=0)
    elif kind == "trailing":
        raw += b"trailing bytes"
    elif kind == "mtime":
        raw = raw[:4] + b"\x01" + raw[5:]
    else:
        stream = io.BytesIO()
        with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as target:
            target.write(b"\0" * (ep.tar_limit() + 1))
        raw = stream.getvalue()
    update_package(root, manifest, raw)
    with pytest.raises((ep.InvalidPackage, ep.zlib.error)):
        check(root)


@pytest.mark.parametrize(
    "kind",
    [
        "missing",
        "extra",
        "duplicate",
        "order",
        "metadata",
        "symlink",
        "hardlink",
        "device",
        "fifo",
        "traversal",
        "case",
        "padding",
    ],
)
def test_archive_membership_metadata_and_special_files(bundle: Bundle, kind: str) -> None:
    root, payloads, manifest = bundle

    def edit(rows: list[tuple[tarfile.TarInfo, bytes]]) -> None:
        if kind == "missing":
            rows.pop()
        elif kind == "extra":
            item = tarfile.TarInfo(ep.SOURCE + "/extra")
            rows.append((item, b""))
        elif kind == "duplicate":
            rows.append(copy.deepcopy(rows[0]))
        elif kind == "order":
            rows.reverse()
        elif kind == "metadata":
            rows[0][0].uid = 7
        elif kind in {"symlink", "hardlink", "device", "fifo"}:
            item = rows[0][0]
            item.type = {
                "symlink": tarfile.SYMTYPE,
                "hardlink": tarfile.LNKTYPE,
                "device": tarfile.CHRTYPE,
                "fifo": tarfile.FIFOTYPE,
            }[kind]
            item.linkname = "outside" if kind in {"symlink", "hardlink"} else ""
            item.size = 0
            rows[0] = (item, b"")
        elif kind == "traversal":
            rows[0][0].name = "../escape"
        elif kind == "case":
            rows[0][0].name = rows[0][0].name.upper()

    raw = arbitrary_tar(payloads, edit)
    if kind == "padding":
        tar_raw = gzip.decompress(raw)
        tar_raw = tar_raw[:-1] + b"x"
        stream = io.BytesIO()
        with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as target:
            target.write(tar_raw)
        raw = stream.getvalue()
    update_package(root, manifest, raw)
    with pytest.raises((ep.InvalidPackage, tarfile.TarError)):
        check(root)


@pytest.mark.parametrize(
    "kind", ["clean", "protected", "successor", "missing", "extra", "admission", "authority"]
)
def test_live_entrypoint_and_preservation_rejection(bundle: Bundle, kind: str) -> None:
    root, _, _ = bundle
    path = {
        "clean": ep.SOURCE + "/c.txt",
        "protected": "protected.txt",
        "successor": ep.SOURCE + "/a.json",
        "missing": ep.SOURCE + "/b.log",
        "extra": ep.SOURCE + "/extra.bin",
        "admission": ep.ADMISSION,
        "authority": ep.AUTHORITY,
    }[kind]
    if kind == "missing":
        (root / path).unlink()
    else:
        (root / path).write_bytes(b"different\n")
    with pytest.raises((ep.InvalidPackage, OSError)):
        check(root)


@pytest.mark.parametrize(
    "name",
    [
        "/abs",
        "C:/abs",
        "//server/share",
        "a\\b",
        "a/../b",
        "./a",
        "a//b",
        "a:stream",
        "CON.txt",
        "NUL",
        "COM1.log",
        "LPT9",
        "a.",
        "a ",
        "a/",
        "a\x00b",
        "a?b",
    ],
)
def test_unsafe_paths(name: str) -> None:
    with pytest.raises(ep.InvalidPackage):
        ep.relative_path(name)


@pytest.mark.parametrize("existing", ["empty", "nonempty"])
def test_extraction_never_overwrites(bundle: Bundle, tmp_path: Path, existing: str) -> None:
    root, payloads, _ = bundle
    destination = tmp_path / "already-there"
    destination.mkdir()
    if existing == "nonempty":
        (destination / "sentinel").write_bytes(b"keep")
    with pytest.raises(OSError):
        ep.extract(payloads, destination, root)
    assert list(destination.iterdir()) == (
        [] if existing == "empty" else [destination / "sentinel"]
    )


def test_extraction_repository_relative_and_missing_parent_rejected(
    bundle: Bundle, tmp_path: Path
) -> None:
    root, payloads, _ = bundle
    for destination in (root / "forbidden", Path("relative")):
        with pytest.raises(ep.InvalidPackage):
            ep.extract(payloads, destination, root)
    with pytest.raises(OSError):
        ep.extract(payloads, tmp_path / "missing" / "child", root)


def test_injected_output_is_not_overwritten_or_cleaned_up(
    bundle: Bundle, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, payloads, _ = bundle
    original = ep._WinFS.write_new
    injected: list[Path] = []

    def inject(filesystem: Any, path: Path, raw: bytes) -> None:
        path.write_bytes(b"keep-injected-bytes")
        injected.append(path)
        original(filesystem, path, raw)

    monkeypatch.setattr(ep._WinFS, "write_new", inject)
    destination = tmp_path / "partial-preserved"
    with pytest.raises(OSError):
        ep.extract(payloads, destination, root)
    assert len(injected) == 1
    assert destination.is_dir() and injected[0].read_bytes() == b"keep-injected-bytes"


@pytest.mark.parametrize("replacement", [b"short\n", b"new bytes" * 1000, b""])
def test_explicit_m2_replacement_checks_predecessor_and_truncates(
    tmp_path: Path, replacement: bytes
) -> None:
    path = tmp_path / "authorized-target"
    original = b"original bytes" * 100
    path.write_bytes(original)
    with ep._WinFS() as filesystem:
        with pytest.raises(ep.InvalidPackage, match="predecessor"):
            filesystem.replace_existing(path, b"wrong predecessor", replacement)
    assert path.read_bytes() == original
    with ep._WinFS() as filesystem:
        filesystem.replace_existing(path, original, replacement)
    assert path.read_bytes() == replacement


def junction(link: Path, target: Path) -> None:
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, check=False
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    assert link.is_junction()


def test_actual_windows_junction_source_rejected(bundle: Bundle, tmp_path: Path) -> None:
    root, _, _ = bundle
    source = root / ep.SOURCE
    preserved = tmp_path / "preserved-original-source"
    source.rename(preserved)
    junction(source, preserved)
    before = {p.relative_to(preserved): p.read_bytes() for p in preserved.rglob("*") if p.is_file()}
    with pytest.raises(ep.InvalidPackage, match="reparse|linked"):
        check(root)
    assert before == {
        p.relative_to(preserved): p.read_bytes() for p in preserved.rglob("*") if p.is_file()
    }


def test_actual_windows_junction_extraction_ancestor_rejected(
    bundle: Bundle, tmp_path: Path
) -> None:
    root, payloads, _ = bundle
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "junction"
    junction(link, target)
    with pytest.raises(ep.InvalidPackage, match="reparse"):
        ep.extract(payloads, link / "new", root)
    assert not list(target.iterdir())


def test_hardlinked_input_rejected(bundle: Bundle, tmp_path: Path) -> None:
    root, _, _ = bundle
    path = root / ep.PACKAGE
    target = tmp_path / "linked-package"
    path.rename(target)
    os.link(target, path)
    with pytest.raises(ep.InvalidPackage, match="hardlink"):
        check(root)


def test_case_aliased_manifest_rejected(bundle: Bundle) -> None:
    root, _, _ = bundle
    path = root / ep.MANIFEST
    path.rename(path.with_name(path.name.upper()))
    with pytest.raises((ep.InvalidPackage, OSError)):
        check(root)


def test_real_symlink_source_when_privilege_available(bundle: Bundle, tmp_path: Path) -> None:
    root, _, _ = bundle
    path = root / ep.PACKAGE
    target = tmp_path / "symlink-package"
    path.rename(target)
    try:
        path.symlink_to(target)
    except OSError as error:
        pytest.skip(f"native symlink capability unavailable: {error.winerror}")
    with pytest.raises(ep.InvalidPackage, match="reparse|linked"):
        check(root)


def test_directory_swap_race_blocked_by_held_native_handles(
    bundle: Bundle, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, payloads, _ = bundle
    original = ep._WinFS.write_new
    attempts: list[str] = []

    def attack(filesystem: Any, path: Path, raw: bytes) -> None:
        with pytest.raises(OSError):
            path.parent.rename(path.parent.with_name("attacker-moved"))
        attempts.append(str(path))
        original(filesystem, path, raw)

    monkeypatch.setattr(ep._WinFS, "write_new", attack)
    destination = tmp_path / "race-proof"
    ep.extract(payloads, destination, root)
    assert len(attempts) == len(payloads)
    assert not list(tmp_path.rglob("attacker-moved"))


def test_unsupported_native_safety_fails_closed(
    bundle: Bundle, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, payloads, _ = bundle
    monkeypatch.setattr(ep.os, "name", "unsupported")
    with pytest.raises(ep.InvalidPackage, match="native handles"):
        ep.SafeReads()
    with pytest.raises(ep.InvalidPackage, match="native handles"):
        ep.extract(payloads, root.parent / "unsupported-new", root)
