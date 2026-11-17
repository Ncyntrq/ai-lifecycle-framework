import builtins
import importlib
import io
import os
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from typing import Any

import pytest

from ai_lifecycle.infrastructure import _artifact_store_offline
from ai_lifecycle.infrastructure._artifact_store_offline import (
    _run_offline_sequence,
    _SyntheticEvidence,
    _SyntheticTarget,
    _UnsupportedPublicationPlatform,
)

TARGET = _SyntheticTarget("test-profile", "test-root", "test-mount", "observation-2")
EVIDENCE = _SyntheticEvidence(
    target=replace(TARGET),
    native_linux=True,
    filesystem="ext4",
    mount_id_mask=True,
    unambiguous_mount_record=True,
    same_mount=True,
    journal_options=True,
    durable_ancestor_baseline=True,
    descriptor_access=True,
    stable_namespace=True,
    storage_flush_chain=True,
    cooperative_writers=True,
    required_apis_and_sync=True,
    storage_health=True,
    current_qualification=True,
)


def assert_rejected(expected: _SyntheticTarget | None, evidence: _SyntheticEvidence | None) -> None:
    calls: list[str] = []

    def unexpected() -> None:
        calls.append("operation")

    with pytest.raises(_UnsupportedPublicationPlatform) as error:
        _run_offline_sequence(
            expected, evidence, recheck_retained_root=unexpected, mark_next_step=unexpected
        )
    assert str(error.value) == "Required offline platform evidence is unavailable"
    assert calls == []


def test_each_required_fact_must_be_explicitly_affirmative() -> None:
    for fact in (
        "native_linux",
        "mount_id_mask",
        "unambiguous_mount_record",
        "same_mount",
        "journal_options",
        "durable_ancestor_baseline",
        "descriptor_access",
        "stable_namespace",
        "storage_flush_chain",
        "cooperative_writers",
        "required_apis_and_sync",
        "storage_health",
        "current_qualification",
    ):
        for value in (None, False, 1):
            # Include a truthy value outside the annotated Boolean evidence type.
            changes: dict[str, Any] = {fact: value}
            assert_rejected(TARGET, replace(EVIDENCE, **changes))


def test_requires_exact_ext4_evidence() -> None:
    for filesystem in (None, "ntfs", "EXT4", "overlay"):
        assert_rejected(TARGET, replace(EVIDENCE, filesystem=filesystem))


def test_rejects_each_changed_identity_or_stale_generation() -> None:
    for field in ("profile", "root", "mount", "generation"):
        observed = replace(TARGET, **{field: "previous-or-foreign"})
        assert_rejected(TARGET, replace(EVIDENCE, target=observed))


def test_matching_but_missing_identity_is_ineligible() -> None:
    for field in ("profile", "root", "mount", "generation"):
        for missing in ("", " "):
            target = replace(TARGET, **{field: missing})
            assert_rejected(target, replace(EVIDENCE, target=target))


def test_evidence_and_identity_cannot_be_mutated() -> None:
    for record, field in ((TARGET, "root"), (EVIDENCE, "filesystem")):
        with pytest.raises(FrozenInstanceError):
            setattr(record, field, "changed")


def test_requires_both_expected_and_observed_evidence() -> None:
    assert_rejected(None, EVIDENCE)
    assert_rejected(TARGET, None)
    assert_rejected(TARGET, replace(EVIDENCE, target=None))


def test_import_and_admission_do_not_use_io_or_runtime_modules(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = Path(__file__).resolve().parents[2] / (
        "src/ai_lifecycle/infrastructure/_artifact_store_offline.py"
    )
    code = compile(source.read_text(encoding="utf-8"), str(source), "exec")
    original_import = builtins.__import__
    imported: list[str] = []

    def allowed_import(name: str, *args: Any, **kwargs: Any) -> Any:
        assert name in {"collections.abc", "dataclasses"}
        imported.append(name)
        return original_import(name, *args, **kwargs)

    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("S2 attempted I/O or a runtime import")

    def no_op() -> None:
        return None

    with monkeypatch.context() as guard:
        guard.setattr(importlib, "import_module", forbidden)
        guard.setattr(builtins, "open", forbidden)
        guard.setattr(io, "open", forbidden)
        for name in (
            "open",
            "stat",
            "lstat",
            "scandir",
            "mkdir",
            "fsync",
            "rename",
            "read",
            "write",
        ):
            guard.setattr(os, name, forbidden)
        guard.setattr(builtins, "__import__", allowed_import)
        exec(code, {"__name__": "_offline_import_probe"})
        _run_offline_sequence(TARGET, EVIDENCE, recheck_retained_root=no_op, mark_next_step=no_op)
        try:
            _run_offline_sequence(
                TARGET,
                replace(EVIDENCE, native_linux=False),
                recheck_retained_root=no_op,
                mark_next_step=no_op,
            )
        except _UnsupportedPublicationPlatform:
            pass
        else:
            raise AssertionError("S2 accepted unsupported evidence")

    assert set(imported) == {"collections.abc", "dataclasses"}
    assert not hasattr(_artifact_store_offline, "PublishedPreparedDataDescriptor")
