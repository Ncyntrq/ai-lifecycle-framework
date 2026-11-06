"""Link-audit origin regressions; no native payload execution or policy changes."""

import importlib.util
import json
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "historical_origins", Path(__file__).with_name("historical_origins.py")
)
h = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(h)


def test_historical_current_resolves_links_without_excluding_them():
    name = h.PRESERVED[0] + "/preserved/current.md"
    raw = b"[plan](plans/commit-a-accepted-foundation.md)\n"
    origins = {name: {"logical_path": "docs/current.md", "copy": h.identity(raw)}}
    logical, kind = h.document_origin(name, raw, origins)
    assert logical == "docs/current.md" and "historical" in kind
    assert (Path(logical).parent / "plans/commit-a-accepted-foundation.md").as_posix() == (
        "docs/plans/commit-a-accepted-foundation.md"
    )
    assert b"[plan]" in raw  # The link remains an audited consumer.


@pytest.mark.parametrize(
    "name",
    ["docs/current.md", "docs/new/preserved/current.md", h.RECOVERY + "/files/unknown.md"],
)
def test_unregistered_preserved_names_remain_live(name):
    assert h.document_origin(name, b"[missing](missing.md)", {}) == (name, "live document")


def test_modified_historical_payload_fails_closed():
    name = h.PRESERVED[0] + "/preserved/current.md"
    origins = {name: {"logical_path": "docs/current.md", "copy": h.identity(b"original")}}
    with pytest.raises(ValueError, match="changed after proof"):
        h.document_origin(name, b"changed", origins)


@pytest.mark.parametrize("name", ["../current.md", "/docs/current.md", "x/../current.md"])
def test_unsafe_origins_rejected(name):
    with pytest.raises(ValueError, match="unsafe"):
        h.document_origin(name, b"payload", {})


def test_proof_or_payload_drift_rejected(tmp_path):
    path = tmp_path / "proof.json"
    path.write_bytes(b"original")
    assert h.pinned(tmp_path, "proof.json", {"proof.json": h.identity(b"original")}) == b"original"
    with pytest.raises(ValueError, match="drift"):
        h.pinned(tmp_path, "proof.json", {"proof.json": h.identity(b"different")})


def test_duplicate_proof_key_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        h.unique([("path", "a"), ("path", "b")])


def test_all_real_copies_have_proven_original_namespaces():
    root = Path(__file__).resolve().parents[5]
    baseline = json.loads(
        (root / "docs/verification-evidence/git-recording-retention/m2/baseline.json").read_bytes()
    )
    origins = h.origin_map(root, baseline["files"])
    assert len(origins) == 9
    for name, row in origins.items():
        raw = (root / name).read_bytes()
        logical, kind = h.document_origin(name, raw, origins)
        assert logical == row["logical_path"] and "historical" in kind
        assert h.identity(raw) == baseline["files"][name]
