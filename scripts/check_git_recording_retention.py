"""Lossless retention preparation/validation; never promotes canonical entry points.

The independently pinned accepted planning analysis defines every original/member.
Historical results remain historical. Extraction is validated and create-only.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
import types
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

ANALYSIS = "docs/verification-evidence/git-recording-retention-plan-20261105/analysis.json"
ANALYSIS_SHA256 = "7b92fc491b4db7a7000cf0d9e4fe7ef1a086e9ae3379dc69a912a29844cbcc2c"
ROOT = "docs/verification-evidence/git-recording-retention"
MANIFEST = ROOT + "/provenance.json"
HEAD = "d5f1df91570438b9b79e654d3ddabf8ff8c2637f"
INDEX_SHA256 = "d9155b9cf4b938e5e57f22fdeb5ef4d03892711d080fa4e2d695eb86017a6e73"
AUTHORITY = "Human M1 grant, 2026-11-05; accepted Git Recording Evidence Retention PLAN"
M2 = ROOT + "/m2-supplement"
M2_AUTHORITY = "Human M2-SUPPLEMENT-NEW attempt 1 grant; accepted M2 supplement scope"
M2_SCOPE = "docs/verification-evidence/git-recording-m2-supplement-plan-20261105/scope-lock.json"
M2_SCOPE_PIN = "b15bf9e60b61de8d7e2eb4be22cc2008388502c8afe7329dae2453b7697ceb74"
M2_PREFIXES = (
    ("COMMIT-A/20261026-a3-stat-cache-failure/", 38, 1248687),
    ("GOV-CE-001-RUNTIME-PILOT-G3-20261105/", 10, 62058),
    ("GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/", 17, 747943),
    ("GOV-CE-001-WP-AMENDMENT-20261105/", 13, 771460),
    ("GOV-CE-001-WP-INTEGRATION-20261105/", 31, 1105882),
)
G3 = "docs/verification-evidence/" + M2_PREFIXES[1][0] + "README.md"
G3_ARCHIVED = {
    "size": 4664,
    "sha256": "9fbf82db20411b23ef2ad8637c9dce376d68c39eb371cbc24feb960eb09a061a",
}
G3_LIVE = {
    "size": 4665,
    "sha256": "a10ac9af6352b210b6c054a3e4c2a4e834bde79f28058eb444664e99cd2fc427",
}
LIMIT = 64 * 1024 * 1024
Json = dict[str, Any]


class InvalidRetention(ValueError):
    """Fail closed, preserving inputs and any already-created output."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidRetention(message)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def identity(raw: bytes) -> Json:
    return {"sha256": digest(raw), "size": len(raw)}


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()


def unique(pairs: list[tuple[str, Any]]) -> Json:
    result: Json = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def invalid_constant(value: str) -> None:
    raise InvalidRetention("invalid JSON constant: " + value)


def decoded(raw: bytes) -> Json:
    result = json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid_constant
    )
    need(isinstance(result, dict), "expected JSON object")
    return cast(Json, result)


def safe_name(name: str) -> None:
    need(isinstance(name, str) and bool(name), "empty/nontext path")
    need(
        not name.startswith("/")
        and "\\" not in name
        and ":" not in name
        and all(
            part not in {"", ".", ".."}
            and part.casefold() != ".git"
            and not part.endswith((" ", "."))
            and not re.search(r'[\x00-\x1f\x7f<>"|?*]', part)
            and not re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", part)
            for part in name.split("/")
        ),
        "unsafe path: " + repr(name),
    )


def names_valid(names: list[str]) -> None:
    aliases: dict[str, str] = {}
    need(len(names) == len(set(names)), "duplicate paths")
    paths = set(names)
    for name in names:
        safe_name(name)
        parts = name.split("/")
        for count in range(1, len(parts) + 1):
            prefix = "/".join(parts[:count])
            need(aliases.setdefault(prefix.casefold(), prefix) == prefix, "case-aliased paths")
            need(count == len(parts) or prefix not in paths, "file/directory collision")


def no_links(path: Path) -> None:
    for part in (*reversed(path.absolute().parents), path.absolute()):
        no_link_component(part)


def no_link_component(path: Path) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    need(
        not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
        "linked/reparse path",
    )


def local(root: Path, name: str) -> Path:
    safe_name(name)
    no_links(root)
    current = root.absolute()
    for part in name.split("/"):
        if current.is_dir():
            aliases = [p.name for p in current.iterdir() if p.name.casefold() == part.casefold()]
            need(not aliases or aliases == [part], "case-aliased filesystem path")
        current /= part
        no_link_component(current)
    return current


def read(path: Path, limit: int = LIMIT) -> bytes:
    no_links(path)
    need(stat.S_ISREG(path.stat().st_mode), "nonregular input")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    need(len(raw) <= limit, "oversized input")
    return raw


def check_membership(root: Path, group: Json, selected: set[str] | None = None) -> None:
    folder = local(root, group["prefix"][:-1])
    actual: set[str] = set()
    for directory, dirs, files in os.walk(folder, followlinks=False):
        for name in dirs + files:
            no_link_component(Path(directory) / name)
        actual.update((Path(directory) / name).relative_to(root).as_posix() for name in files)
    expected = {v["path"] for v in group["originals"]}
    if selected is not None:
        expected &= selected
    need(actual == expected, "source membership drift")


def create(path: Path, raw: bytes) -> None:
    no_links(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    no_links(path)
    with path.open("xb") as stream:
        stream.write(raw)


@dataclass(frozen=True)
class Contract:
    bundles: tuple[Json, ...]
    substitutions: tuple[str, ...]
    baseline: dict[str, Json]
    analysis_sha256: str


def load_contract(root: Path) -> Contract:
    raw = read(local(root, ANALYSIS))
    need(digest(raw) == ANALYSIS_SHA256, "independent analysis pin mismatch")
    analysis = decoded(raw)
    baseline_raw = read(
        local(
            root, "docs/verification-evidence/git-recording-retention-plan-20261105/baseline.json"
        )
    )
    need(
        digest(baseline_raw) == "94c8ff7f09bb704d1a870d6487b80092779c80c58c3197ac3ddcdd690841bd35",
        "independent baseline pin mismatch",
    )
    baseline = decoded(baseline_raw)
    groups = tuple(analysis["retention_bundles"])
    need(sum(b["count"] for b in groups) == 598 and len(groups) == 3, "retention inventory")
    return Contract(
        groups,
        tuple(x["path"] for x in analysis["proposed_substitutions"]),
        baseline["files"],
        ANALYSIS_SHA256,
    )


def originals(contract: Contract) -> dict[str, Json]:
    result: dict[str, Json] = {}
    for index, group in enumerate(contract.bundles):
        prefix = group["prefix"]
        need(prefix.endswith("/"), "bundle prefix")
        safe_name(prefix[:-1])
        need(group["count"] == len(group["originals"]), "member count")
        need(group["total_size"] == sum(v["size"] for v in group["originals"]), "bundle size")
        for entry in group["originals"]:
            path = entry["path"]
            need(path.startswith(prefix) and path not in result, "overlapping bundle/member")
            need(type(entry["size"]) is int and 0 <= entry["size"] <= LIMIT, "invalid size")
            need(bool(re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])), "invalid SHA-256")
            result[path] = {
                **entry,
                "bundle": index,
                "member": path[len(prefix) :],
                "role": "original historical evidence",
            }
    names_valid(list(result))
    names_valid(list(contract.substitutions))
    need(set(contract.substitutions) <= set(result), "substitution outside originals")
    return result


def canonical_tar(payloads: dict[str, bytes]) -> bytes:
    names_valid(list(payloads))
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, raw in sorted(payloads.items()):
            item = tarfile.TarInfo(name)
            item.size = len(raw)
            item.mode = 0o644
            item.uid = item.gid = item.mtime = 0
            item.uname = item.gname = ""
            item.tobuf(format=tarfile.USTAR_FORMAT)
            archive.addfile(item, io.BytesIO(raw))
    return stream.getvalue()


def package_bytes(payloads: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0) as compressed:
        compressed.write(canonical_tar(payloads))
    return output.getvalue()


def unpack(raw: bytes, expected: dict[str, Json]) -> dict[str, bytes]:
    names_valid(list(expected))
    limit = (
        (sum(512 + ((v["size"] + 511) // 512) * 512 for v in expected.values()) + 1024 + 10239)
        // 10240
    ) * 10240
    need(limit <= LIMIT, "expanded archive exceeds bound")
    need(raw[:10] == b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff", "gzip metadata")
    decoder = zlib.decompressobj(31)
    expanded = decoder.decompress(raw, limit + 1)
    need(
        decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
        "truncated/trailing/oversized compressed stream",
    )
    need(len(expanded) == limit, "expanded size mismatch")
    payloads: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(expanded), mode="r:") as archive:
        for item in archive:
            safe_name(item.name)
            need(item.name in expected and item.name not in payloads, "extra/duplicate member")
            need(item.type == tarfile.REGTYPE and not item.linkname, "nonregular member")
            meta = expected[item.name]
            need(type(item.size) is int and item.size == meta["size"], "member size")
            member_stream = archive.extractfile(item)
            need(member_stream is not None, "missing member stream")
            assert member_stream is not None
            data = member_stream.read(item.size + 1)
            need(identity(data) == {k: meta[k] for k in ("size", "sha256")}, "member hash/size")
            payloads[item.name] = data
    need(set(payloads) == set(expected), "missing member, including empty output")
    need(expanded == canonical_tar(payloads), "tar metadata/order/padding")
    return payloads


def checksum_edges(payloads: dict[str, bytes], baseline: dict[str, Json]) -> list[Json]:
    """Interpret named checksum inventories; original JSON result claims are not rerun."""
    edges: list[Json] = []
    for path, raw in sorted(payloads.items()):
        if not any(word in Path(path).name.lower() for word in ("sha256", "checksum")):
            continue
        rows = raw.decode("ascii").splitlines()
        need(bool(rows), "empty checksum inventory")
        seen: set[str] = set()
        for row in rows:
            match = re.fullmatch(r"([0-9a-f]{64})  (.+)", row)
            if match:
                sha256, member = match.groups()
                safe_name(member)
                target = path.rsplit("/", 1)[0] + "/" + member
            else:
                need(bool(re.fullmatch(r"[0-9a-f]{64}", row)), "unsupported checksum format")
                matches = [name for name, meta in baseline.items() if meta["sha256"] == row]
                need(len(matches) == 1, "ambiguous/unavailable bare checksum")
                sha256, target = row, matches[0]
            need(target not in seen, "duplicate checksum target")
            seen.add(target)
            need(
                target in baseline and baseline[target]["sha256"] == sha256,
                "unavailable/mismatched checksum original",
            )
            if target in payloads:
                need(digest(payloads[target]) == sha256, "retained checksum relationship")
            edges.append(
                {
                    "inventory": path,
                    "inventory_sha256": digest(raw),
                    "target": target,
                    "sha256": sha256,
                    "scope": "retained"
                    if target in payloads
                    else "independently pinned unchanged original",
                }
            )
    return edges


def notice(path: str, manifest: Json, manifest_raw: bytes, storage: str = ROOT) -> bytes:
    entry = manifest["originals"][path]
    package = manifest["packages"][entry["bundle"]]
    descriptor = {
        "schema": "git-recording-reference-v1",
        "kind": "historical-evidence-reference",
        "original_logical_path": path,
        "original_sha256": entry["sha256"],
        "original_size": entry["size"],
        "member": entry["member"],
        "package_path": package["path"],
        "package_sha256": package["sha256"],
        "provenance_path": (storage + "/provenance.json"),
        "provenance_sha256": digest(manifest_raw),
        "meaning": "Reference only; not native output, an applicable patch, an original "
        "checksum inventory or a new test result. Historical claims use extracted originals.",
        "retrieve": "python -B scripts/check_git_recording_retention.py --manifest "
        + MANIFEST
        + (
            " --gov-ce-supplement --m2-supplement"
            if storage == M2
            else (" --gov-ce-supplement" if storage != ROOT else "")
        )
        + " --extract <fresh-root>",
        "exact_selection": "For a partial exact subject, additionally provide --exact-manifest "
        "<exact-manifest.json> --exact-manifest-sha256 <independently retained SHA-256>. "
        "All original package members are still validated and extracted.",
    }
    if storage != ROOT and path.endswith("README.md"):
        descriptor["historical_recipe"] = (
            "Do not run qa-command.txt in the current repository. "
            "It writes qa.json and requires the historical full repository/Git state. "
            "Extract for inspection only."
        )
    if storage == M2 and path.endswith("/README.md"):
        descriptor["historical_recipe"] = (
            "The package preserves the entire captured evidence bundle, including failed "
            "attempts and empty files. Extract for inspection only. Historical QA, integration "
            "and handoff recipes describe their captured repository and must not be replayed."
        )
        descriptor["bundle_member_count"] = package["member_count"]
    if storage == M2 and path == G3:
        descriptor["g3_identity"] = {
            "historical_manifest_and_review_archive": G3_ARCHIVED,
            "packaged_live_original": G3_LIVE,
            "relationship": "The live original has one additional final LF.",
        }
    if path.endswith(".json"):
        return encoded(descriptor)
    return b"# Historical evidence reference\n\n" + encoded(descriptor)


def prepare(
    root: Path,
    contract: Contract,
    storage: str = ROOT,
    *,
    artifact_root: Path | None = None,
    observed_at: datetime | None = None,
) -> Json:
    """Create new packages/metadata/prepared references only. Refuse a second preparation."""
    ROOT = storage
    MANIFEST = storage + "/provenance.json"
    artifacts = root if artifact_root is None else artifact_root
    inventory = originals(contract)
    for relative in (
        MANIFEST,
        ROOT + "/retained",
        ROOT + "/prepared",
        ROOT + "/prepare-intent.json",
    ):
        need(
            not local(artifacts, relative).exists(),
            "preparation output exists; preserve and inspect",
        )
    payloads = {path: read(local(root, path)) for path in inventory}
    for path, raw in payloads.items():
        need(
            identity(raw) == {k: inventory[path][k] for k in ("sha256", "size")},
            "original changed before preparation: " + path,
        )
    # Check every bundle's live membership, not only the files enumerated in its manifest.
    for group in contract.bundles:
        check_membership(root, group)
    checksums = checksum_edges(payloads, contract.baseline)
    for edge in checksums:
        if edge["target"] not in payloads:
            need(
                digest(read(local(root, edge["target"]))) == edge["sha256"], "checksum target drift"
            )
    packages: list[Json] = []
    packed_data: list[bytes] = []
    for index, group in enumerate(contract.bundles):
        members = {v["member"]: payloads[p] for p, v in inventory.items() if v["bundle"] == index}
        packed = package_bytes(members)
        unpack(
            packed,
            {
                inventory[p]["member"]: inventory[p]
                for p in payloads
                if inventory[p]["bundle"] == index
            },
        )
        packages.append(
            {
                "path": ROOT
                + (
                    "/retained/GOV-CE-001-originals.tar.gz"
                    if storage == SUPPLEMENT
                    else f"/retained/bundle-{index + 1:02}.tar.gz"
                ),
                "prefix": group["prefix"],
                "member_count": group["count"],
                "expanded_size": group["total_size"],
                **identity(packed),
            }
        )
        packed_data.append(packed)
    manifest: Json = {
        "schema": "git-recording-retention-v1",
        "analysis_sha256": contract.analysis_sha256,
        "source": {"head": HEAD, "index_sha256": INDEX_SHA256},
        "authority": M2_AUTHORITY if storage == M2 else AUTHORITY,
        "created_at": (datetime.now(UTC) if observed_at is None else observed_at).isoformat(),
        "originals": inventory,
        "packages": packages,
        "substitutions": list(contract.substitutions),
        "checksums": checksums,
    }
    raw_manifest = encoded(manifest)
    create(
        local(artifacts, ROOT + "/prepare-intent.json"),
        encoded(
            {
                "role": (
                    "M2 create-only preparation; no canonical promotion"
                    if storage == M2
                    else "M1 create-only preparation; no canonical promotion"
                ),
                "manifest": identity(raw_manifest),
                "originals": len(inventory),
            }
        ),
    )
    for package, packed in zip(packages, packed_data, strict=True):
        create(local(artifacts, package["path"]), packed)
    create(local(artifacts, MANIFEST), raw_manifest)
    for path in contract.substitutions:
        create(
            local(artifacts, ROOT + "/prepared/" + path),
            notice(path, manifest, raw_manifest, storage),
        )
    validate(
        root,
        artifacts / MANIFEST,
        contract,
        retention_only=True,
        storage=storage,
        artifact_root=artifacts,
    )
    create(
        local(artifacts, ROOT + "/prepare-done.json"),
        encoded(
            {
                "manifest": identity(raw_manifest),
                "originals": len(inventory),
                "prepared_notices": len(contract.substitutions),
                "canonical_entrypoints": "UNCHANGED",
            }
        ),
    )
    return manifest


def validate(
    root: Path,
    manifest_path: Path,
    contract: Contract,
    *,
    retention_only: bool = False,
    selected: set[str] | None = None,
    storage: str = ROOT,
    artifact_root: Path | None = None,
) -> dict[str, bytes]:
    ROOT = storage
    MANIFEST = storage + "/provenance.json"
    artifacts = root if artifact_root is None else artifact_root
    need(manifest_path.absolute() == local(artifacts, MANIFEST), "wrong manifest location")
    raw = read(manifest_path)
    manifest = decoded(raw)
    need(raw == encoded(manifest), "manifest must be canonical UTF-8/LF")
    need(
        set(manifest)
        == {
            "schema",
            "analysis_sha256",
            "source",
            "authority",
            "created_at",
            "originals",
            "packages",
            "substitutions",
            "checksums",
        },
        "manifest fields",
    )
    need(manifest["schema"] == "git-recording-retention-v1", "manifest schema")
    need(manifest["analysis_sha256"] == contract.analysis_sha256, "analysis trust root")
    need(manifest["source"] == {"head": HEAD, "index_sha256": INDEX_SHA256}, "source identity")
    need(
        manifest["authority"] == (M2_AUTHORITY if storage == M2 else AUTHORITY),
        "authority reference",
    )
    observed = datetime.fromisoformat(manifest["created_at"])
    need(observed.utcoffset() is not None, "timestamp requires timezone")
    inventory = originals(contract)
    need(encoded(manifest["originals"]) == encoded(inventory), "original mapping changed")
    if selected is not None:
        names_valid(list(selected))
        need(set(contract.substitutions) <= selected, "selection omits a required reference")
    need(manifest["substitutions"] == list(contract.substitutions), "substitution set")
    need(len(manifest["packages"]) == len(contract.bundles), "bundle count")
    payloads: dict[str, bytes] = {}
    for index, group in enumerate(contract.bundles):
        check_membership(root, group, selected)
        package = manifest["packages"][index]
        relative = ROOT + (
            "/retained/GOV-CE-001-originals.tar.gz"
            if storage == SUPPLEMENT
            else f"/retained/bundle-{index + 1:02}.tar.gz"
        )
        packed = read(local(artifacts, relative))
        need(
            encoded(package)
            == encoded(
                {
                    "path": relative,
                    "prefix": group["prefix"],
                    "member_count": group["count"],
                    "expanded_size": group["total_size"],
                    **identity(packed),
                }
            ),
            "stored package identity/accounting",
        )
        expected = {v["member"]: v for v in inventory.values() if v["bundle"] == index}
        content = unpack(packed, expected)
        payloads.update({group["prefix"] + name: data for name, data in content.items()})
    edges = checksum_edges(payloads, contract.baseline)
    need(manifest["checksums"] == edges, "checksum coverage changed")
    for edge in edges:
        if edge["target"] not in payloads:
            need(
                digest(read(local(root, edge["target"]))) == edge["sha256"], "checksum target drift"
            )
    for path, data in payloads.items():
        if selected is not None and path not in selected:
            continue  # Complete original bytes were checked in the packages above.
        expected_raw = (
            data
            if retention_only or path not in contract.substitutions
            else notice(path, manifest, raw, storage)
        )
        need(read(local(root, path)) == expected_raw, "original/reference mismatch: " + path)
    for path in contract.substitutions:
        need(
            read(local(artifacts, ROOT + "/prepared/" + path))
            == notice(path, manifest, raw, storage),
            "prepared notice mismatch",
        )
    return payloads


def extract(payloads: dict[str, bytes], destination: Path) -> None:
    names_valid(list(payloads))
    destination = destination.absolute()
    no_links(destination)
    need(not destination.exists(), "extraction destination exists")
    destination.mkdir()  # Parent must already exist; never create an unexpected hierarchy.
    for path, raw in sorted(payloads.items()):
        create(local(destination, path), raw)


SUPPLEMENT = ROOT + "/gov-ce-supplement"
SCOPE = ROOT + "/m1-disposition-20261105/proposed-scope.json"
SCOPE_PIN = "1ee1a5b047674e0aa75c7c682dcd12473dbde7abd2d9e1cc02e5baf604a4d9ab"


def supplement_contract(root: Path) -> Contract:
    raw = read(local(root, SCOPE))
    need(digest(raw) == SCOPE_PIN, "supplement inventory pin")
    scope = decoded(raw)
    need(
        digest(read(local(root, MANIFEST)))
        == "e580840993cd6ef4f2e9204d2136bf59ee17a2d80fa9d41eeb76ddb89bb4f32d",
        "base provenance changed",
    )
    group = {
        "prefix": scope["source_prefix"],
        "count": 31,
        "total_size": 5274777,
        "originals": scope["originals"],
    }
    return Contract(
        (group,),
        tuple(v["path"] for v in scope["proposed_references"]),
        {v["path"]: v for v in scope["originals"]},
        SCOPE_PIN,
    )


def m2_pinned(root: Path, name: str, sha256: str, selected: set[str] | None = None) -> bytes:
    need(selected is None or name in selected, "required M2 input omitted: " + name)
    path = local(root, name)
    need(path.stat().st_nlink == 1, "hardlinked M2 input: " + name)
    raw = read(path)
    need(digest(raw) == sha256, "M2 input pin mismatch: " + name)
    return raw


def m2_supplement_contract(root: Path, selected: set[str] | None = None) -> Contract:
    scope = decoded(m2_pinned(root, M2_SCOPE, M2_SCOPE_PIN, selected))
    entries = [{key: row[key] for key in ("path", "sha256", "size")} for row in scope["members"]]
    baseline = {row["path"]: {k: row[k] for k in ("sha256", "size")} for row in entries}
    groups = []
    for suffix, count, size in M2_PREFIXES:
        prefix = "docs/verification-evidence/" + suffix
        groups.append(
            {
                "prefix": prefix,
                "count": count,
                "total_size": size,
                "originals": [row for row in entries if row["path"].startswith(prefix)],
            }
        )
    references = tuple(row["path"] for row in scope["references"])
    live = set(scope["unchanged_live_members"])
    contract = Contract(tuple(groups), references, baseline, M2_SCOPE_PIN)
    inventory = originals(contract)
    need(
        len(entries) == len(inventory) == len(baseline) == 109
        and len(references) == 41
        and len(live) == 68
        and live == inventory.keys() - set(references),
        "M2 scope/count drift",
    )
    for row in scope["references"]:
        name = row["path"]
        need(baseline[name] == {k: row[k] for k in ("sha256", "size")}, "M2 reference pin")
    return contract


def support_gzip(packed: bytes, expected: Json) -> bytes:
    size = expected["size"]
    need(type(size) is int and 0 <= size <= LIMIT, "invalid support expansion bound")
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(packed, size + 1)
    need(
        decoder.eof
        and not decoder.unused_data
        and not decoder.unconsumed_tail
        and identity(raw) == expected,
        "support gzip integrity/expansion mismatch",
    )
    return raw


def m2_governance(root: Path, selected: set[str] | None) -> types.ModuleType:
    name = "scripts/check_agent_state.py"
    raw = m2_pinned(
        root, name, "17dcf6b53e78a3db31cfb05468727a373e83ed8766b8b775f8b4be54f42346d5", selected
    )
    module = types.ModuleType("_m2_pinned_governance")
    module.__file__ = str(root / name)
    sys.modules[module.__name__] = module
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module


def m2_archive(
    root: Path, checker: types.ModuleType, row: Json, selected: set[str] | None
) -> dict[str, bytes | None]:
    record_name = row["source_record"]
    snapshot_name = row["snapshot"]
    record = m2_pinned(root, record_name, row["record"]["sha256"], selected)
    snapshot = m2_pinned(root, snapshot_name, row["snapshot_pin"]["sha256"], selected)
    need(identity(record) == row["record"], "projected record size")
    need(identity(snapshot) == row["snapshot_pin"], "projected snapshot size")
    review = checker.parse_review(root, record_name, record.decode("utf-8"))
    need(review.base_revision == row["review_base"], "projected review base")
    need(checker.archive_location(root, record_name) == snapshot_name, "projected snapshot path")
    return cast(dict[str, bytes | None], checker.validate_archive(root, review, record, snapshot))


def handoff_block(handoff: bytes, marker: str) -> bytes:
    need(bool(re.fullmatch(r"[a-z0-9-]+", marker)), "unsafe handoff marker")
    opening = f"<!-- {marker}:start -->\n".encode()
    closing = f"<!-- {marker}:end -->\n\n".encode()
    need(
        handoff.count(opening) == handoff.count(closing) == 1, "handoff marker missing or ambiguous"
    )
    start = handoff.index(opening)
    end = handoff.find(closing, start)
    need(end >= start, "handoff marker order")
    return handoff[start : end + len(closing)]


def m2_support(
    root: Path, checker: types.ModuleType, selected: set[str] | None = None
) -> dict[str, bytes]:
    r5 = decoded(
        m2_pinned(
            root,
            M2 + "/r5-support/representations.json",
            "9928aa5cb222aaa77503e008103c70d799e396699cb030e44ff14eee599a52db",
            selected,
        )
    )
    s0_dir = M2 + "/s0-exception-plan-20261105/"
    s0 = json.loads(
        m2_pinned(
            root,
            s0_dir + "stream-ledger.json",
            "83064dbffa6e9de1936c5d40a28049c78dbd9582fb20bd40678dc453df567f70",
            selected,
        )
    )
    projection = decoded(
        m2_pinned(
            root,
            M2 + "/r5-consolidated-plan-20261106/archive-projection.json",
            "28f6137558e979796484bf872bae2442ad499fd14661c33c532fbbe8cdaaf815",
            selected,
        )
    )
    need(
        (
            len(r5["entries"]),
            len(s0),
            len(projection["archive_targets"]),
            len(projection["historical_handoff_overlays"]),
        )
        == (13, 2, 4, 5),
        "M2 support counts",
    )
    sources: list[tuple[str, bytes]] = []
    for row in r5["entries"]:
        packed = m2_pinned(root, row["selected_storage"], row["gzip"]["sha256"], selected)
        need(identity(packed) == row["gzip"], "R5 gzip stored identity")
        sources.append((row["logical_path"], support_gzip(packed, row["raw"])))
    for row in s0:
        expected = row["compressed_identity"]
        packed = m2_pinned(root, s0_dir + row["compressed_path"], expected["sha256"], selected)
        need(identity(packed) == expected, "S0 gzip stored identity")
        raw = support_gzip(packed, {k: row[k] for k in ("sha256", "size")})
        sources.append((s0_dir + row["raw_path"], raw))
    archive_payloads: dict[str, dict[str, bytes | None]] = {}
    for row in projection["archive_targets"]:
        path = row["snapshot"]
        if path not in archive_payloads:
            archive_payloads[path] = m2_archive(root, checker, row, selected)
        target = row["logical_path"]
        retrieved = archive_payloads[path][target]
        need(retrieved is not None, "missing archive projection subject")
        assert retrieved is not None
        need(identity(retrieved) == row["raw"], "archive projection identity")
        sources.append((target, retrieved))
    need(selected is None or "docs/current.md" in selected, "projected handoff omitted")
    handoff = read(local(root, "docs/current.md"))
    for row in projection["historical_handoff_overlays"]:
        need(row["store"] == "docs/current.md", "unknown handoff store")
        block = handoff_block(handoff, row["marker"])
        need(identity(block) == row["raw"], "handoff projection identity")
        sources.append((row["logical_path"], block))
    names_valid([name for name, _ in sources] + sorted(selected or ()))
    for name, raw in sources:
        if selected is None:
            need(read(local(root, name)) == raw, "canonical support original drift: " + name)
    return dict(sources)


def m2_metadata(
    root: Path, checker: types.ModuleType, payloads: dict[str, bytes], selected: set[str] | None
) -> None:
    path = ROOT + "/m2/rca-cached-fail-20261105/analysis-v2/metadata-ledger.json"
    rows = json.loads(
        m2_pinned(
            root, path, "bd5889a006f181b4d6c5315592e6747e893e3619775606a9d8ac38586f1ea051", selected
        )
    )
    package = "docs/verification-evidence/" + M2_PREFIXES[0][0]
    declarations = {
        package + "source/" + row["path"]: {k: row[k] for k in ("sha256", "size")}
        for row in decoded(payloads[package + "package.json"])["files"]
    }
    internal = [row for row in rows if row["kind"] == "internal retained-original declaration"]
    need(len(rows) == 121 and len(internal) == 102, "M2 metadata counts")
    for row in internal:
        target = row["target"]
        actual = identity(payloads[target])
        expected = (
            declarations[target] if row["source"] == "COMMIT-A package.json" else row["actual"]
        )
        need(actual == expected, "M2 metadata original identity: " + target)
        need(bool(row["matches"]) == (target != G3), "unexpected historical revision difference")
    record_name = "docs/reviews/governance-GOV-CE-001/gov-ce-001-runtime-pilot-g3-2026-11-05-r01.md"
    snapshot_name = checker.archive_location(root, record_name)
    record = m2_pinned(
        root,
        record_name,
        "32e263b53d85955681edd4a3cf5d631c81bafd55aaba907b323b269eeb1de31d",
        selected,
    )
    snapshot = m2_pinned(
        root,
        snapshot_name,
        "c5c57b87cbc671742885390c66dcea82a0443bfa499d50a7fd28f9f4412847a4",
        selected,
    )
    review = checker.parse_review(root, record_name, record.decode("utf-8"))
    historical = checker.validate_archive(root, review, record, snapshot)[G3]
    need(
        isinstance(historical, bytes)
        and identity(historical) == G3_ARCHIVED
        and historical + b"\n" == payloads[G3]
        and identity(payloads[G3]) == G3_LIVE,
        "G3 two-revision relationship",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path(MANIFEST))
    parser.add_argument("--retention-only", action="store_true")
    parser.add_argument("--extract", type=Path)
    parser.add_argument("--prepare", action="store_true", help="M1 create-only; never promotes")
    parser.add_argument("--exact-manifest", type=Path)
    parser.add_argument("--exact-manifest-sha256")
    parser.add_argument("--gov-ce-supplement", action="store_true")
    parser.add_argument("--prepare-supplement", action="store_true")
    parser.add_argument("--m2-supplement", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).absolute().parents[1]
    try:
        contract = load_contract(root)
        need(
            bool(args.exact_manifest) == bool(args.exact_manifest_sha256),
            "exact manifest and pin required together",
        )
        need(
            not args.m2_supplement
            or (args.gov_ce_supplement and not args.prepare and not args.prepare_supplement),
            "M2 validation requires the existing GOV-CE route and no preparation flags",
        )
        selected: set[str] | None = None
        if args.exact_manifest:
            need(not args.prepare, "prepare requires the complete canonical source")
            exact_raw = read(args.exact_manifest)
            need(digest(exact_raw) == args.exact_manifest_sha256, "exact selection pin mismatch")
            exact = decoded(exact_raw)
            need(exact["head"] == HEAD, "exact selection HEAD")
            need(
                type(exact["schema_version"]) is int and exact["schema_version"] == 1,
                "exact selection schema",
            )
            need(Path(exact["root"]).absolute() == root, "exact selection root")
            need(isinstance(exact["files"], dict) and bool(exact["files"]), "exact files")
            selected = set(exact["files"])
            names_valid(list(selected))
            for name, entry in exact["files"].items():
                need(
                    identity(read(local(root, name))) == {k: entry[k] for k in ("sha256", "size")},
                    "exact selected bytes changed: " + name,
                )
        if args.prepare:
            need(not args.extract, "prepare and extract are separate operations")
            env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
            head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], env=env)
            need(head.decode().strip() == HEAD, "source HEAD changed")
            need(digest(read(root / ".git/index")) == INDEX_SHA256, "source index changed")
            prepare(root, contract)
        payloads = validate(
            root,
            args.manifest.absolute(),
            contract,
            retention_only=args.retention_only or args.prepare,
            selected=selected,
        )
        if args.gov_ce_supplement or args.prepare_supplement:
            supplemental = supplement_contract(root)
            if args.prepare_supplement:
                need(not args.exact_manifest, "preparation requires full originals")
                prepare(root, supplemental, SUPPLEMENT)
            more = validate(
                root,
                root / SUPPLEMENT / "provenance.json",
                supplemental,
                retention_only=args.retention_only or args.prepare_supplement,
                selected=selected,
                storage=SUPPLEMENT,
            )
            need(not set(payloads).intersection(more), "overlapping supplemental originals")
            payloads.update(more)
        support_counts = {}
        if args.m2_supplement:
            supplemental = m2_supplement_contract(root, selected)
            more = validate(
                root,
                root / M2 / "provenance.json",
                supplemental,
                retention_only=args.retention_only,
                selected=selected,
                storage=M2,
            )
            checker = m2_governance(root, selected)
            m2_metadata(root, checker, more, selected)
            support = m2_support(root, checker, selected)
            need(not set(payloads).intersection(more), "overlapping M2 main originals")
            payloads.update(more)
            need(
                not set(payloads).intersection(support), "auxiliary mapping overlaps main originals"
            )
            need(
                len(payloads) == 738 and sum(map(len, payloads.values())) == 52877160,
                "M2 aggregate totals",
            )
            support_counts = {
                "r5_gzip_support": 13,
                "s0_gzip_support": 2,
                "archive_support": 4,
                "handoff_overlays": 5,
                "main_original_bytes": 52877160,
            }
        if args.extract:
            extract(payloads, args.extract)
        print(
            encoded(
                {
                    "status": "PASS",
                    "members": len(payloads),
                    "references": len(contract.substitutions)
                    + (6 if args.gov_ce_supplement or args.prepare_supplement else 0)
                    + (41 if args.m2_supplement else 0),
                    "packages": (
                        9
                        if args.m2_supplement
                        else (4 if args.gov_ce_supplement or args.prepare_supplement else 3)
                    ),
                    **support_counts,
                    "claims": "storage integrity only",
                    "mode": "retention-only"
                    if args.retention_only or args.prepare
                    else "references",
                    "canonical_promotion": "NOT IMPLEMENTED",
                }
            ).decode()
        )
        return 0
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError, zlib.error) as exc:
        print(encoded({"status": "FAIL", "error": str(exc)}).decode())
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
