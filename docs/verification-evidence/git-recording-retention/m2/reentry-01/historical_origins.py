"""Resolve proven retained Markdown copies in their original logical namespace.

This supplies link-audit context, never a whitespace exemption or review proof.
Unregistered files remain live documents. Every registered copy and its metadata
must match the independent pre-M2 inventory before any origin is returned.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any

RECOVERY = "docs/review-snapshot-recovery/GOV-RB-001/20261016T082607345662Z"
PRESERVED = (
    "docs/verification-evidence/COMMIT-A/amendment-a3-stat-cache-20261026",
    "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/source",
)


def identity(raw: bytes) -> dict[str, Any]:
    return {"sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw)}


def safe_name(name: str) -> None:
    if (
        not name
        or PurePosixPath(name).is_absolute()
        or "\\" in name
        or ":" in name
        or any(part in {"", ".", "..", ".git"} for part in name.split("/"))
    ):
        raise ValueError("unsafe logical/storage name")


def pinned(root: Path, name: str, control: dict[str, Any]) -> bytes:
    safe_name(name)
    path = root / name
    for parent in (path, *path.parents):
        if parent.is_symlink() or parent.is_junction():
            raise ValueError("linked historical origin/proof")
        if parent == root:
            break
    raw = path.read_bytes()
    if name not in control or identity(raw) != control[name]:
        raise ValueError("historical origin/proof drift: " + name)
    return raw


def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate proof key")
        result[key] = value
    return result


def origin_map(root: Path, control: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}

    def register(storage: str, logical: str, expected: dict[str, Any], proof: str) -> None:
        safe_name(logical)
        raw = pinned(root, storage, control)
        if identity(raw) != expected or storage in result:
            raise ValueError("historical copy identity/mapping mismatch")
        result[storage] = {
            "logical_path": logical,
            "copy": identity(raw),
            "proof_path": proof,
            "proof": control[proof],
        }

    proof = RECOVERY + "/inventory.json"
    inventory_raw = pinned(root, proof, control)
    checksum = pinned(root, RECOVERY + "/inventory.sha256", control)
    if checksum.strip().decode("ascii") != hashlib.sha256(inventory_raw).hexdigest():
        raise ValueError("recovery inventory digest mismatch")
    inventory = json.loads(inventory_raw, object_pairs_hook=unique)
    for row in inventory["files"]:
        if "copy" in row and row["copy"].endswith(".md"):
            safe_name(row["copy"])
            if row["copy"] != "files/" + row["path"]:
                raise ValueError("recovery copy logical mapping mismatch")
            register(
                RECOVERY + "/" + row["copy"],
                row["path"],
                {key: row[key] for key in ("sha256", "size")},
                proof,
            )
    for prefix in PRESERVED:
        proof = prefix + "/baseline.json"
        baseline = json.loads(pinned(root, proof, control), object_pairs_hook=unique)
        for leaf, logical in (
            ("current.md", "docs/current.md"),
            ("plan.md", "docs/plans/commit-a-accepted-foundation.md"),
        ):
            storage = prefix + "/preserved/" + leaf
            expected = {**control[storage], "sha256": baseline["files"][logical]}
            register(storage, logical, expected, proof)
    return result


def document_origin(name: str, raw: bytes, origins: dict[str, dict[str, Any]]) -> tuple[str, str]:
    safe_name(name)
    if name not in origins:
        return name, "live document"
    row = origins[name]
    safe_name(row["logical_path"])
    if identity(raw) != row["copy"]:
        raise ValueError("historical payload changed after proof")
    return row["logical_path"], "proven historical copy; links use original logical namespace"
