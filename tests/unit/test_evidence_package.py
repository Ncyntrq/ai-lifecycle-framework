"""Synthetic, offline package corruption and extraction boundary regressions."""

from __future__ import annotations

import gzip
import importlib.util
import io
import json
import tarfile
from pathlib import Path
from typing import TypedDict

import pytest

SPEC = importlib.util.spec_from_file_location(
    "evidence_package", Path(__file__).resolve().parents[2] / "scripts/check_evidence_package.py"
)
assert SPEC is not None and SPEC.loader is not None
ep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ep)


class SourceCandidate(TypedDict):
    manifest_sha256: str
    tree: str


class Original(TypedDict):
    original_logical_path: str
    original_sha256: str


class StoredPackage(TypedDict):
    path: str
    stored_size: int
    stored_sha256: str


class EvidenceManifest(TypedDict):
    schema: str
    task_id: str
    source_directory: str
    source_candidate: SourceCandidate
    supersession_role: str
    authorization_reference: str
    created_at: str
    originals: list[Original]
    original_checksum_file: Original
    package: StoredPackage


Bundle = tuple[Path, dict[str, bytes], EvidenceManifest]


@pytest.fixture
def bundle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Bundle:
    payloads: dict[str, bytes] = {n: ("historical " + n + "\r\n").encode() for n in ep.PINS}
    payloads["SHA256SUMS.txt"] = b"".join(
        f"{ep.sha(raw)}  {n}\r\n".encode()
        for n, raw in sorted(payloads.items())
        if n != "SHA256SUMS.txt"
    )
    monkeypatch.setattr(ep, "PINS", {n: (len(r), ep.sha(r)) for n, r in payloads.items()})
    packed = ep.package_bytes(payloads)
    manifest: EvidenceManifest = {
        "schema": "evidence-package-v1",
        "task_id": ep.TASK,
        "source_directory": ep.SOURCE,
        "source_candidate": {"manifest_sha256": ep.CANDIDATE_PIN, "tree": ep.TREE},
        "supersession_role": "storage-reference-only; historical claims unchanged",
        "authorization_reference": "synthetic fixture",
        "created_at": "2026-10-22T00:00:00+00:00",
        "originals": [ep.original(n) for n in sorted(payloads)],
        "original_checksum_file": ep.original("SHA256SUMS.txt"),
        "package": {
            "path": ep.PACKAGE,
            "stored_size": len(packed),
            "stored_sha256": ep.sha(packed),
        },
    }
    for relative, raw in ((ep.PACKAGE, packed), (ep.MANIFEST, ep.json_bytes(manifest))):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    for name, raw in payloads.items():
        path = tmp_path / ep.SOURCE / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name in ep.JSON_MEMBERS:
            raw = ep.json_bytes(ep.descriptor(name, manifest, ep.json_bytes(manifest)))
        elif name in ep.SUCCESSORS:
            raw = ep.notice(name, manifest, ep.json_bytes(manifest))
        path.write_bytes(raw)
    return tmp_path, payloads, manifest


def test_roundtrip_original_claims_and_create_only_extraction(
    bundle: Bundle, tmp_path: Path
) -> None:
    root, payloads, manifest = bundle
    m, actual, raw = ep.validate_manifest(root, root / ep.MANIFEST)
    ep.validate_references(root, m, raw)
    assert actual == payloads
    assert ep.package_bytes(payloads) == ep.package_bytes(payloads)
    destination = tmp_path / "extracted"
    ep.extract(actual, destination)
    assert {p.name: p.read_bytes() for p in destination.iterdir()} == payloads
    with pytest.raises(ep.InvalidPackage, match="already exists"):
        ep.extract(actual, destination)
    assert all(b"\r\n" in r for r in actual.values())


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "extra",
        "duplicate",
        "traversal",
        "absolute",
        "case",
        "symlink",
        "hardlink",
        "device",
        "size",
        "content",
        "metadata",
        "padding",
        "truncated",
        "bomb",
    ],
)
def test_reject_malicious_archives(bundle: Bundle, mutation: str) -> None:
    _, payloads, _ = bundle
    stream = io.BytesIO()
    names = sorted(payloads)
    if mutation == "missing":
        names.pop()
    if mutation == "duplicate":
        names.append(names[0])
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for i, name in enumerate(names):
            raw = payloads[name]
            info = tarfile.TarInfo(name)
            info.mode = 0o644
            if i == 0:
                info.name = {
                    "extra": "extra",
                    "traversal": "../escape",
                    "absolute": "/escape",
                    "case": name.lower(),
                }.get(mutation, name)
                if mutation in {"symlink", "hardlink", "device"}:
                    info.type = {
                        "symlink": tarfile.SYMTYPE,
                        "hardlink": tarfile.LNKTYPE,
                        "device": tarfile.CHRTYPE,
                    }[mutation]
                    info.linkname = "elsewhere"
                if mutation == "size":
                    raw += b"!"
                if mutation == "content":
                    raw = b"!" + raw[1:]
                if mutation == "metadata":
                    info.uid = 123
            info.size = len(raw)
            archive.addfile(info, io.BytesIO(raw))
    tar_raw = stream.getvalue()
    if mutation == "padding":
        tar_raw = tar_raw[:-1] + b"!"
    if mutation == "bomb":
        tar_raw += b"0" * 100000
    packed = gzip.compress(tar_raw, mtime=0)
    if mutation == "truncated":
        packed = packed[:-6]
    with pytest.raises((ep.InvalidPackage, EOFError, tarfile.TarError)):
        ep.unpack(packed)


@pytest.mark.parametrize("mutation", ["hash", "size", "path", "duplicate", "logical", "pin"])
def test_manifest_cannot_redefine_originals_or_storage(bundle: Bundle, mutation: str) -> None:
    root, _, m = bundle
    if mutation == "hash":
        m["package"]["stored_sha256"] = "0" * 64
    elif mutation == "size":
        m["package"]["stored_size"] += 1
    elif mutation == "path":
        m["package"]["path"] = "https://example.invalid/package"
    elif mutation == "duplicate":
        m["originals"].append(m["originals"][0])
    elif mutation == "logical":
        m["originals"][0]["original_logical_path"] = m["originals"][1]["original_logical_path"]
    else:
        m["originals"][0]["original_sha256"] = "0" * 64
    (root / ep.MANIFEST).write_bytes(ep.json_bytes(m))
    with pytest.raises(ep.InvalidPackage):
        ep.validate_manifest(root, root / ep.MANIFEST)


@pytest.mark.parametrize(
    "field",
    [
        "original_sha256",
        "member",
        "package_path",
        "package_sha256",
        "provenance_manifest_path",
        "provenance_manifest_sha256",
        "kind",
    ],
)
def test_wrong_reference_rejected(bundle: Bundle, field: str) -> None:
    root, _, m = bundle
    path = root / ep.SOURCE / "qa-results.json"
    ref = json.loads(path.read_bytes())
    ref[field] = "invalid"
    path.write_bytes(ep.json_bytes(ref))
    with pytest.raises(ep.InvalidPackage, match="incorrect reference"):
        ep.validate_references(root, m, ep.json_bytes(m))


@pytest.mark.parametrize(
    "path",
    [
        "../outside",
        "/absolute",
        "C:/escape",
        "a\\b",
        "a/../b",
        "a//b",
        "./a",
        "https://example.invalid",
    ],
)
def test_unsafe_local_path_rejected(tmp_path: Path, path: str) -> None:
    with pytest.raises(ep.InvalidPackage):
        ep.local_path(tmp_path, path)


def test_case_alias_and_simulated_link_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "Actual").write_bytes(b"x")
    with pytest.raises(ep.InvalidPackage, match="case-aliased"):
        ep.local_path(tmp_path, "actual")
    monkeypatch.setattr(Path, "is_junction", lambda self: self.name == "linked")
    with pytest.raises(ep.InvalidPackage, match="linked path"):
        ep.no_links(tmp_path / "linked")


def test_duplicate_json_and_original_checksum_corruption(bundle: Bundle) -> None:
    _, payloads, _ = bundle
    with pytest.raises(ep.InvalidPackage, match="duplicate JSON"):
        ep.load_json(b'{"a": 1, "a": 2}\n')
    payloads["SHA256SUMS.txt"] = b"incorrect\r\n"
    with pytest.raises(ep.InvalidPackage):
        ep.validate_payloads(payloads)
