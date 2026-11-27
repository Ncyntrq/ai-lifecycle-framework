"""Offline unit tests for cli/seed.py: domain dispatch, atomic writes, and confinement."""

from __future__ import annotations

import os
import stat
import uuid
from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock

import pytest

import ai_lifecycle.cli.seed as seed_mod
from ai_lifecycle.infrastructure.database import DatabaseSession
from ai_lifecycle.infrastructure.local_artifact_store import (
    ArtifactConfinementError,
    LocalArtifactStore,
)


def _forbid_path_link_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    def _forbidden(self: Path) -> bool:
        raise AssertionError("Path.is_symlink/is_junction must not be called; use direct os.lstat")

    monkeypatch.setattr(Path, "is_symlink", _forbidden)
    monkeypatch.setattr(Path, "is_junction", _forbidden)


def test_seed_demo_rejects_unknown_domain(tmp_path: Path) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    with pytest.raises(ValueError, match="Unsupported demo domain"):
        seed_mod.seed_demo("unknown-domain", cast(DatabaseSession, MagicMock()), store)


def test_seed_demo_dispatches_single_and_both_domains_with_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    session = cast(DatabaseSession, MagicMock())
    calls: list[tuple[str, bool]] = []

    def fake_primary(
        s: Any,
        st: Any,
        actor: Any = seed_mod.DEFAULT_SEEDED_ACTOR,
        *,
        create_new_workflow: bool = False,
    ) -> dict[str, Any]:
        calls.append(("primary-cv", create_new_workflow))
        return {"workflow_id": "wf-primary"}

    def fake_secondary(
        s: Any,
        st: Any,
        actor: Any = seed_mod.DEFAULT_SEEDED_ACTOR,
        *,
        create_new_workflow: bool = False,
    ) -> dict[str, Any]:
        calls.append(("secondary-detection", create_new_workflow))
        return {"workflow_id": "wf-secondary"}

    monkeypatch.setattr(seed_mod, "seed_primary_cv", fake_primary)
    monkeypatch.setattr(seed_mod, "seed_secondary_detection", fake_secondary)

    out_primary = seed_mod.seed_demo("primary-cv", session, store)
    assert out_primary == {"primary_cv": {"workflow_id": "wf-primary"}}

    out_secondary = seed_mod.seed_demo(
        "secondary-detection", session, store, create_new_workflow=True
    )
    assert out_secondary == {"secondary_detection": {"workflow_id": "wf-secondary"}}

    out_both = seed_mod.seed_demo("both", session, store, create_new_workflow=True)
    assert out_both == {
        "primary_cv": {"workflow_id": "wf-primary"},
        "secondary_detection": {"workflow_id": "wf-secondary"},
    }
    assert calls == [
        ("primary-cv", False),
        ("secondary-detection", True),
        ("primary-cv", True),
        ("secondary-detection", True),
    ]


def test_atomic_write_bytes_idempotent_skip_and_direct_lstat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    resolved_root = seed_mod._ensure_confined_demo_root(tmp_path / "artifacts")
    target = resolved_root / "datasets" / "primary_cv_v1_0_1" / "manifest.json"
    payload = b'{"schema": "primary-cv-v1"}\n'

    seed_mod._atomic_write_bytes(target, payload, resolved_root)
    assert target.read_bytes() == payload
    assert not list(target.parent.glob(".tmp.*"))

    # Identical payload skips rewrite (os.replace must not be called).
    replace_mock = MagicMock(side_effect=AssertionError("os.replace should be skipped"))
    monkeypatch.setattr(os, "replace", replace_mock)
    seed_mod._atomic_write_bytes(target, payload, resolved_root)
    replace_mock.assert_not_called()

    # Updated payload rewrites atomically.
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)
    updated = b'{"schema": "primary-cv-v1", "rev": 2}\n'
    seed_mod._atomic_write_bytes(target, updated, resolved_root)
    assert target.read_bytes() == updated
    assert not list(target.parent.glob(".tmp.*"))


def test_atomic_write_bytes_rejects_symlink_junction_directory_and_escape(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    resolved_root = seed_mod._ensure_confined_demo_root(tmp_path / "artifacts")

    # 1. Existing directory at target_path -> ArtifactConfinementError
    dir_target = resolved_root / "datasets" / "primary_cv_v1_0_1" / "manifest.json"
    dir_target.mkdir(parents=True)
    with pytest.raises(ArtifactConfinementError, match="ordinary regular file"):
        seed_mod._atomic_write_bytes(dir_target, b"hello", resolved_root)

    # 2. Target path escaping resolved_root -> ArtifactConfinementError
    outside_target = tmp_path / "outside.json"
    with pytest.raises(ArtifactConfinementError, match="escapes configured artifact root"):
        seed_mod._atomic_write_bytes(outside_target, b"escape", resolved_root)

    # 3. Simulated symlink/junction at target_path via direct os.lstat -> ArtifactConfinementError
    link_target = resolved_root / "datasets" / "primary_cv_v1_0_1" / "link.pgm"
    link_target.parent.mkdir(parents=True, exist_ok=True)
    link_target.write_bytes(b"original")

    real_lstat = os.lstat

    def fake_symlink_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == link_target:
            return os.stat_result((stat.S_IFLNK | 0o777, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", fake_symlink_lstat)
    with pytest.raises(ArtifactConfinementError, match="symlink or junction"):
        seed_mod._atomic_write_bytes(link_target, b"overwrite", resolved_root)
    assert link_target.read_bytes() == b"original"


def test_atomic_write_bytes_cleans_up_tmp_file_on_write_or_replace_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    resolved_root = seed_mod._ensure_confined_demo_root(tmp_path / "artifacts")
    target = resolved_root / "datasets" / "primary_cv_v1_0_1" / f"f_{uuid.uuid4().hex}.pgm"

    def boom_replace(src: Any, dst: Any) -> None:
        raise OSError("simulated replace failure")

    monkeypatch.setattr(os, "replace", boom_replace)
    with pytest.raises(OSError, match="simulated replace failure"):
        seed_mod._atomic_write_bytes(target, b"payload", resolved_root)

    assert not target.exists()
    assert list(target.parent.glob(".tmp.*")) == []


def test_write_demo_datasets_write_valid_files_atomically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    p_dir = tmp_path / "artifacts" / "datasets" / "primary_cv_v1_0_1"
    p_manifest, p_cid = seed_mod._write_primary_cv_dataset(p_dir)
    assert p_manifest.is_file()
    assert len(p_cid) == 64
    assert (p_dir / "images" / "img_a.pgm").is_file()
    assert (p_dir / "images" / "img_b.pgm").is_file()
    assert list(p_dir.rglob(".tmp.*")) == []

    s_dir = tmp_path / "artifacts" / "datasets" / "secondary_detection_v1_0_2"
    s_manifest, s_cid = seed_mod._write_secondary_detection_dataset(s_dir)
    assert s_manifest.is_file()
    assert len(s_cid) == 64
    assert (s_dir / "images" / "img_0.pgm").is_file()
    assert (s_dir / "images" / "img_1.pgm").is_file()
    assert list(s_dir.rglob(".tmp.*")) == []
