"""Read-only GOV-EP-001 retention/reference validation; optional fresh extraction.

Pins are independent of the manifest. Validation proves storage integrity, never
reruns or approves a historical diagnostic. No network or automatic repair.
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

TASK = "GOV-EP-001"
SOURCE = "docs/verification-evidence/GOV-ISO-001/2026-10-19"
PACKAGE_ROOT = "docs/verification-evidence/GOV-EP-001"
MANIFEST = PACKAGE_ROOT + "/provenance.json"
PACKAGE = PACKAGE_ROOT + "/retained/GOV-ISO-001-2026-10-19.tar.gz"
TREE = "f75d8b39bd58eefca02357397a186a78ed44b0eb"
CANDIDATE_PIN = "6021ed9eb7156992fcddbcd10856b6c9e992aa11725e032bbd36a2871e9dbd20"
PINS = {
    "byte-audit.json": (269161, "64c8fe8f7eca551d172a844285e871dd704eb271e2c83cf3d1316bc3d64e40f8"),
    "cached-diagnostic-summary.json": (
        656,
        "2a9d16fbb19be9fe93bbe24a5082942ad475259c1a2d01b667c89827a2f8b613",
    ),
    "candidate-manifest.txt.gz": (
        1167,
        "62539145a13637924865f28ad60366bb8b7566bb3f40643782cc818f3743aa03",
    ),
    "fixture-diagnostic.json": (
        1275,
        "380016e07df60492282c1543a6e0ff071094698c5feaf32279d90abed8ac09f2",
    ),
    "git-diagnostic-comparison.json": (
        7116,
        "770c5e5e889286dd0ed65b01b29fa3c6205a3f3121caf213470e0a46120a66fb",
    ),
    "qa-results.json": (3216, "5e45409376b802616edb2a31e8b8a57d71c89f6470ed3fb1159f589cbf87d48e"),
    "README.md": (9707, "d89537ec408eb2bcc172870e32d4ca93016fb8213bac1c1817957ae5403f580e"),
    "SHA256SUMS.txt": (794, "51f15027cfc09a0334add0f49c8c0b8149bcd46cf0db41c682c6baa455d61f30"),
    "tree-diff-check.txt.gz": (
        2495,
        "8297752b4e51cff64ea5acc8b702620508d57579eaf25d83c663fe56cfdb9347",
    ),
    "verify.log.gz": (3058, "dc097712b0c19f60d121f9b3b44cc63f431a327c97ea0c47c1ff7fa6809640c3"),
}
JSON_MEMBERS = tuple(n for n in PINS if n.endswith(".json"))
SUCCESSORS = (*JSON_MEMBERS, "SHA256SUMS.txt", "README.md")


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


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def load_json(raw: bytes) -> dict:
    result = json.loads(ordinary_text(raw), object_pairs_hook=unique_object)
    need(isinstance(result, dict), "expected JSON object")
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
        need(bool(re.fullmatch(r"[0-9a-f]{64}  [^ /\\]+", row)), "bad original checksum row")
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
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        tar_raw = stream.read(limit + 1)
    need(len(tar_raw) == limit, "truncated or oversized tar stream")
    payloads = {}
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


def original(name: str) -> dict:
    size, pin = PINS[name]
    return {
        "original_logical_path": SOURCE + "/" + name,
        "member": name,
        "original_size": size,
        "original_sha256": pin,
    }


def validate_manifest(root: Path, path: Path) -> tuple[dict, dict[str, bytes], bytes]:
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


def descriptor(name: str, manifest: dict, manifest_raw: bytes) -> dict:
    return {
        "schema": "evidence-reference-v1",
        "kind": "historical-evidence-reference",
        "task_id": TASK,
        **original(name),
        "package_path": PACKAGE,
        "package_sha256": manifest["package"]["stored_sha256"],
        "provenance_manifest_path": MANIFEST,
        "provenance_manifest_sha256": sha(manifest_raw),
    }


def notice(name: str, manifest: dict, manifest_raw: bytes) -> bytes:
    ref = descriptor(name, manifest, manifest_raw)
    title = "Historical evidence successor reference"
    if name == "SHA256SUMS.txt":
        title += " — NOT the original checksum inventory"
    text = "# " + title + "\n\n"
    text += "Storage migration only. No historical check was rerun or newly passed.\n"
    text += "The original QA assertion and failed verification verdicts remain unchanged.\n\n"
    text += "```json\n" + json_bytes(ref).decode() + "```\n\n"
    text += "[Provenance](../../GOV-EP-001/provenance.json) · "
    text += "[Retained package](../../GOV-EP-001/retained/GOV-ISO-001-2026-10-19.tar.gz) · "
    text += "[Erratum](../../GOV-EP-001/erratum-2026-10-22.md)\n\n"
    text += "From the repository root, validate and retrieve into a NEW scratch directory:\n\n"
    text += "```powershell\npython -B scripts/check_evidence_package.py --manifest " + MANIFEST
    text += " --extract <new-scratch-directory>\n```\n\n"
    text += "The archive members `README.md` and `SHA256SUMS.txt` are the unchanged original\n"
    text += "README and checksum inventory; the manifest identifies their original hashes.\n"
    return text.encode()


def validate_references(root: Path, manifest: dict, manifest_raw: bytes) -> None:
    for name in SUCCESSORS:
        raw = read_limited(local_path(root, SOURCE + "/" + name), 65536)
        if name in JSON_MEMBERS:
            need(
                load_json(raw) == descriptor(name, manifest, manifest_raw),
                "incorrect reference: " + name,
            )
        else:
            ordinary_text(raw)
            need(raw == notice(name, manifest, manifest_raw), "incorrect notice: " + name)
    for name in ("candidate-manifest.txt.gz", "tree-diff-check.txt.gz", "verify.log.gz"):
        raw = read_limited(local_path(root, SOURCE + "/" + name), 1048576)
        need((len(raw), sha(raw)) == PINS[name], "existing gzip changed")


def extract(payloads: dict[str, bytes], destination: Path) -> None:
    validate_payloads(payloads)
    destination = destination.absolute()
    no_links(destination)
    need(not destination.exists(), "extraction destination already exists")
    destination.mkdir()  # Parent must exist; keep partial output on any error.
    for name, raw in sorted(payloads.items()):
        with (destination / name).open("xb") as stream:
            stream.write(raw)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    try:
        root = Path(__file__).resolve().parents[1]
        m, payloads, raw = validate_manifest(root, args.manifest.absolute())
        validate_references(root, m, raw)
        if args.extract:
            extract(payloads, args.extract)
        print("PASS: retained bytes and successor references (historical checks NOT rerun)")
        return 0
    except (OSError, ValueError, KeyError, TypeError, EOFError, tarfile.TarError) as exc:
        print("FAIL:", type(exc).__name__, str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
