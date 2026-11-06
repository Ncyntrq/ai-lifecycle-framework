"""Validate GOV-EP-003 retention and successors; extraction is create-only.

Storage integrity does not rerun historical checks or approve GOV-ISO integration.
Independent fixed originals constrain untrusted manifests and compressed input.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import tarfile
from pathlib import Path, PurePosixPath
from typing import Any

TASK = "GOV-EP-003"
SOURCE = "docs/verification-evidence/GOV-EP-002/2026-10-22-implementation"
PACKAGE_ROOT = "docs/verification-evidence/GOV-EP-003"
MANIFEST = PACKAGE_ROOT + "/provenance.json"
PACKAGE = PACKAGE_ROOT + "/retained/GOV-EP-002-2026-10-22-implementation.tar.gz"
TREE = "5f054b674d987ccfb67137b1414e7df68f190f44"
CANDIDATE_PIN = "81d2a071097f839e6931ed3b636b63654ecec159f99ffbd39a29b08096c0179f"
PINS: dict[str, tuple[int, str]] = {
    "README.md": (1298, "b36b006a1ba65e758ef738bb3932886cabdfc691c0bd097ce2d7e67d3cb15d18"),
    "SHA256SUMS.txt": (2970, "8d32294f02abfab83b3a1ee873fd3d00cd1fd0350af81ac53212bb3e52f5f656"),
    "checks/01-ruff-lint.stderr.log": (
        2970,
        "97a39db7218ae9303022c1ae05c566ab9686eeb2a0b185b2a7845b7055522632",
    ),
    "checks/01-ruff-lint.stdout.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/02-ruff-lint-host.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/02-ruff-lint-host.stdout.log": (
        19,
        "82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18",
    ),
    "checks/03-ruff-format.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/03-ruff-format.stdout.log": (
        480,
        "a6c2651d71538a308e592184a1777b9beda2e8c4daca05c42ebaadf9b9cc7e5f",
    ),
    "checks/04-ruff-lint-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/04-ruff-lint-final.stdout.log": (
        19,
        "82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18",
    ),
    "checks/05-ruff-format-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/05-ruff-format-final.stdout.log": (
        25,
        "fd2299c9f1c6dc869070883e281051bfe93aacf66c1a3b0069f45b4aa410ca50",
    ),
    "checks/06-pytest.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/06-pytest.stdout.log": (
        101,
        "2337dc7bd9556dd1e5220e84d82ce04b6b684accca8833f15101fe4aec526e49",
    ),
    "checks/07-canonical-mypy.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/07-canonical-mypy.stdout.log": (
        258,
        "a5ac09b3f011e2444adbe7e25a61bbf65698e76a0cdc7fa3edbaa5f84f8a19f8",
    ),
    "checks/08-ruff-lint-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/08-ruff-lint-final.stdout.log": (
        19,
        "82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18",
    ),
    "checks/09-ruff-format-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/09-ruff-format-final.stdout.log": (
        470,
        "20135f0f866603bab933308e3a71585bfaa3823429850c2c2e7fefcf5c2ba9b1",
    ),
    "checks/10-ruff-lint-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/10-ruff-lint-final.stdout.log": (
        19,
        "82b3e6a6c090a57601d22943bd23fca9218d1031dbe5a7b754092f9a156b4f18",
    ),
    "checks/11-ruff-format-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/11-ruff-format-final.stdout.log": (
        25,
        "fd2299c9f1c6dc869070883e281051bfe93aacf66c1a3b0069f45b4aa410ca50",
    ),
    "checks/12-pytest-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/12-pytest-final.stdout.log": (
        102,
        "e6df40270769ffd12c2c6c2ea9df9ec43bfd690cf847744be5b997bc3963470f",
    ),
    "checks/13-canonical-mypy-final.stderr.log": (
        0,
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    ),
    "checks/13-canonical-mypy-final.stdout.log": (
        45,
        "e1933d29513c905ba6bf6828838a39f7d132a341e1fb63954bb71e0b3341fcff",
    ),
    "final-qa.json": (1931, "2670acc1c1f2576345f2566cc7feb0428036c06ac4fff52c518091951cdf1f25"),
    "preservation.json": (1049, "72d8a127790c48d652114838357e56a8406962c3627c95e08f1f855a364d3a67"),
    "result.json": (1831, "a7e03f956e7f280c64587c67d7835dd08afc7ab1e729c36ca9154c4720e4d374"),
}
SUCCESSORS = (
    "README.md",
    "SHA256SUMS.txt",
    "checks/06-pytest.stdout.log",
    "checks/07-canonical-mypy.stdout.log",
    "checks/12-pytest-final.stdout.log",
    "checks/13-canonical-mypy-final.stdout.log",
)


class InvalidPackage(ValueError):
    """Untrusted or inconsistent storage; leave all input untouched."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidPackage(message)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=True, sort_keys=True) + "\n").encode()


def no_links(path: Path) -> None:
    for part in (path, *path.parents):
        need(not part.is_symlink() and not part.is_junction(), "linked path forbidden")


def local_path(root: Path, relative: str) -> Path:
    need(isinstance(relative, str), "path must be text")
    parts = PurePosixPath(relative).parts
    need(
        bool(parts)
        and not relative.startswith("/")
        and "\\" not in relative
        and ":" not in relative
        and all(p not in {".", ".."} for p in relative.split("/"))
        and PurePosixPath(relative).as_posix() == relative,
        "unsafe repository-relative path",
    )
    path = root / relative
    no_links(path)
    need(path.resolve().is_relative_to(root.resolve()), "path escapes root")
    # On case-insensitive hosts, resolve() alone does not prove spelling.
    current = root
    for part in parts:
        if current.is_dir():
            names = [p.name for p in current.iterdir() if p.name.casefold() == part.casefold()]
            need(not names or names == [part], "case-aliased path")
        current /= part
    return path


def read_limited(path: Path, limit: int) -> bytes:
    no_links(path)
    need(path.is_file(), "not an ordinary file")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    need(len(raw) <= limit, "input exceeds size limit")
    return raw


def ordinary_text(raw: bytes) -> str:
    text = raw.decode("utf-8")
    need(not text.startswith("\ufeff") and "\r" not in text, "text must be UTF-8/LF without BOM")
    need(text.endswith("\n") and not text.endswith("\n\n"), "invalid final newline")
    need(all(line == line.rstrip(" \t") for line in text.splitlines()), "trailing whitespace")
    return text


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def load_json(raw: bytes) -> dict[str, Any]:
    result = json.loads(ordinary_text(raw), object_pairs_hook=unique_object)
    need(isinstance(result, dict), "expected JSON object")
    assert isinstance(result, dict)
    return result


def canonical_tar(payloads: dict[str, bytes]) -> bytes:
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, raw in sorted(payloads.items()):
            info = tarfile.TarInfo(name)
            info.size = len(raw)
            info.mode = 0o644
            info.uid = info.gid = info.mtime = 0
            info.uname = info.gname = ""
            archive.addfile(info, io.BytesIO(raw))
    return stream.getvalue()


def package_bytes(payloads: dict[str, bytes]) -> bytes:
    stream = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
        compressed.write(canonical_tar(payloads))
    return stream.getvalue()


def validate_payloads(payloads: dict[str, bytes]) -> None:
    need(set(payloads) == set(PINS), "wrong member inventory")
    for name, (size, pin) in PINS.items():
        need(
            len(payloads[name]) == size and sha(payloads[name]) == pin,
            "original pin mismatch: " + name,
        )
    checksum = payloads["SHA256SUMS.txt"].decode("ascii").splitlines()
    expected = {n: sha(raw) for n, raw in payloads.items() if n != "SHA256SUMS.txt"}
    actual = {}
    for row in checksum:
        need(bool(re.fullmatch(r"[0-9a-f]{64}  [^ \\]+", row)), "bad original checksum row")
        pin, name = row.split("  ")
        need(name not in actual, "duplicate checksum entry")
        actual[name] = pin
    need(actual == expected, "original checksum relationships differ")


def unpack(raw: bytes) -> dict[str, bytes]:
    # Bound expansion before the tar parser sees anything. Include block padding.
    limit = (
        (sum(512 + ((s + 511) // 512) * 512 for s, _ in PINS.values()) + 1024 + 10239) // 10240
    ) * 10240
    need(raw[:8] == b"\x1f\x8b\x08\x00\x00\x00\x00\x00", "noncanonical gzip header")
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as compressed:
        tar_raw = compressed.read(limit + 1)
    need(len(tar_raw) == limit, "truncated or oversized tar stream")
    payloads: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(tar_raw), mode="r:") as archive:
        for item in archive:
            need(item.name in PINS and item.name not in payloads, "unknown or duplicate member")
            need(item.type == tarfile.REGTYPE and not item.linkname, "nonordinary member")
            need(item.size == PINS[item.name][0], "member size mismatch")
            stream = archive.extractfile(item)
            need(stream is not None, "missing member content")
            assert stream is not None
            payloads[item.name] = stream.read(item.size + 1)
    validate_payloads(payloads)
    need(tar_raw == canonical_tar(payloads), "noncanonical tar order/metadata/padding")
    return payloads


def original(name: str) -> dict[str, Any]:
    size, pin = PINS[name]
    return {
        "original_logical_path": SOURCE + "/" + name,
        "member": name,
        "original_size": size,
        "original_sha256": pin,
    }


def validate_manifest(root: Path, path: Path) -> tuple[dict[str, Any], dict[str, bytes], bytes]:
    need(path.absolute() == local_path(root, MANIFEST).absolute(), "wrong manifest location")
    raw = read_limited(path, 65536)
    m = load_json(raw)
    need(m["schema"] == "evidence-package-v1" and m["task_id"] == TASK, "wrong manifest identity")
    need(m["source_directory"] == SOURCE, "wrong source directory")
    need(
        m["source_candidate"] == {"manifest_sha256": CANDIDATE_PIN, "tree": TREE},
        "wrong source candidate",
    )
    need(
        m["supersession_role"] == "storage-reference-only; historical claims unchanged",
        "wrong supersession role",
    )
    need(
        isinstance(m["authorization_reference"], str) and bool(m["authorization_reference"]),
        "missing authorization reference",
    )
    need(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}T.*\+00:00", m["created_at"])), "bad timestamp")
    need(m["originals"] == [original(n) for n in sorted(PINS)], "wrong original inventory")
    need(m["original_checksum_file"] == original("SHA256SUMS.txt"), "wrong checksum identity")
    p = m["package"]
    need(p["path"] == PACKAGE, "package outside allowed location")
    stored = read_limited(local_path(root, p["path"]), 1048576)
    need(
        len(stored) == p["stored_size"] and sha(stored) == p["stored_sha256"],
        "package hash/size mismatch",
    )
    return m, unpack(stored), raw


def notice(name: str, manifest: dict[str, Any], manifest_raw: bytes) -> bytes:
    ref = {
        "schema": "evidence-reference-v1",
        "kind": "historical-evidence-reference",
        "task_id": TASK,
        **original(name),
        "package_path": PACKAGE,
        "package_sha256": manifest["package"]["stored_sha256"],
        "provenance_manifest_path": MANIFEST,
        "provenance_manifest_sha256": sha(manifest_raw),
    }
    title = "Historical evidence successor reference"
    if name == "SHA256SUMS.txt":
        title += " - NOT the original checksum inventory"
    text = "# " + title + "\n\n"
    text += "Storage migration only. No historical test was rerun or newly passed.\n"
    text += "GOV-EP-002 acceptance and earlier FAIL/PASS results remain unchanged.\n\n"
    text += "```json\n" + json_bytes(ref).decode() + "```\n\n"
    text += "From the repository root, retrieve into a NEW directory:\n\n```powershell\n"
    text += "python -B scripts/check_ep002_evidence_package.py --manifest " + MANIFEST
    text += " --extract <new-scratch-directory>\n```\n\n"
    text += "The retained README and SHA256SUMS.txt contain the original references.\n"
    text += "Original result.json, preservation.json and final-qa.json refer to retained\n"
    text += "original streams, never to these notices. Integrity PASS is storage only.\n"
    return text.encode()


def validate_references(root: Path, manifest: dict[str, Any], manifest_raw: bytes) -> None:
    source = local_path(root, SOURCE)
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    need(actual == set(PINS), "source entry-point inventory differs")
    for name, pin in PINS.items():
        raw = read_limited(local_path(root, SOURCE + "/" + name), 65536)
        if name in SUCCESSORS:
            ordinary_text(raw)
            need(raw == notice(name, manifest, manifest_raw), "incorrect notice: " + name)
        else:
            need((len(raw), sha(raw)) == pin, "unchanged source differs: " + name)


def validate_coverage(selected: dict[str, str], qa_inventory: dict[str, str]) -> None:
    """Require every selected artifact, including empty/raw logs, by exact hash.

    Callers freeze selection independently before checks. Metadata-only lists and
    inventories derived from their own report cannot establish complete coverage.
    """
    need(selected == qa_inventory, "incomplete or inconsistent selected QA inventory")


def extract(payloads: dict[str, bytes], destination: Path) -> None:
    validate_payloads(payloads)
    destination = destination.absolute()
    no_links(destination)
    need(not destination.exists(), "extraction destination already exists")
    destination.mkdir()
    for name, raw in sorted(payloads.items()):
        path = local_path(destination, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    try:
        root = Path(__file__).resolve().parents[1]
        manifest, payloads, raw = validate_manifest(root, args.manifest.absolute())
        validate_references(root, manifest, raw)
        if args.extract:
            extract(payloads, args.extract)
        print("PASS: retained bytes and successor references; historical tests NOT rerun")
        return 0
    except (OSError, ValueError, KeyError, TypeError, EOFError, tarfile.TarError) as exc:
        print("FAIL:", type(exc).__name__, str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
