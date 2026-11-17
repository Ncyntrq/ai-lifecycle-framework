"""Private synthetic P0 eligibility and operation sequencing for offline tests."""

from collections.abc import Callable as _Callable
from dataclasses import dataclass as _dataclass


class _UnsupportedPublicationPlatform(ValueError):
    """Mandatory synthetic platform evidence is missing or inconsistent."""


@_dataclass(frozen=True, slots=True)
class _SyntheticTarget:
    profile: str
    root: str
    mount: str
    generation: str


@_dataclass(frozen=True, slots=True)
class _SyntheticEvidence:
    target: _SyntheticTarget | None
    native_linux: bool | None
    filesystem: str | None
    mount_id_mask: bool | None
    unambiguous_mount_record: bool | None
    same_mount: bool | None
    journal_options: bool | None
    durable_ancestor_baseline: bool | None
    descriptor_access: bool | None
    stable_namespace: bool | None
    storage_flush_chain: bool | None
    cooperative_writers: bool | None
    required_apis_and_sync: bool | None
    storage_health: bool | None
    current_qualification: bool | None


def _require_eligible_evidence(
    expected: _SyntheticTarget | None, evidence: _SyntheticEvidence | None
) -> None:
    if (
        expected is None
        or evidence is None
        or evidence.target != expected
        or not all(
            type(label) is str and label.strip()
            for label in (expected.profile, expected.root, expected.mount, expected.generation)
        )
        or evidence.filesystem != "ext4"
        or not all(
            fact is True
            for fact in (
                evidence.native_linux,
                evidence.mount_id_mask,
                evidence.unambiguous_mount_record,
                evidence.same_mount,
                evidence.journal_options,
                evidence.durable_ancestor_baseline,
                evidence.descriptor_access,
                evidence.stable_namespace,
                evidence.storage_flush_chain,
                evidence.cooperative_writers,
                evidence.required_apis_and_sync,
                evidence.storage_health,
                evidence.current_qualification,
            )
        )
    ):
        raise _UnsupportedPublicationPlatform("Required offline platform evidence is unavailable")


def _run_offline_sequence(
    expected: _SyntheticTarget | None,
    evidence: _SyntheticEvidence | None,
    *,
    recheck_retained_root: _Callable[[], None],
    mark_next_step: _Callable[[], None],
) -> None:
    """Run only the two supplied synthetic operations after P0 eligibility."""
    _require_eligible_evidence(expected, evidence)
    recheck_retained_root()
    mark_next_step()
