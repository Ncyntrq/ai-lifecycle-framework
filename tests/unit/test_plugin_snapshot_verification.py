import uuid
from datetime import UTC, datetime

import pytest

from ai_lifecycle.domain_contract import (
    PluginCapability,
    PreprocessingCapability,
    TrainingCapability,
    ValidationCapability,
)
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginRegistrationSnapshot,
    ResolvePluginCapabilityCommand,
    verify_capability_snapshot,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import PluginResolutionError
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus


def _snapshot(
    artifact_ref: str = "python://ai_lifecycle_plugins.preprocessing_demo:plugin",
    *,
    plugin_id: str = "local-preprocessing-demo",
    name: str = "Deterministic Local Preprocessing Demo Plugin",
    domain_type: str = "test-local",
    artifact_hash: str | None = None,
    status: PluginStatus = PluginStatus.ACTIVE,
    validation_status: PluginValidationStatus = PluginValidationStatus.VALID,
    capabilities: frozenset[PluginCapability] | None = None,
) -> PluginRegistrationSnapshot:
    resolved_hash = (
        LocalPluginArtifactHasher().hash_reference(artifact_ref)
        if artifact_hash is None
        else artifact_hash
    )
    return PluginRegistrationSnapshot(
        id=uuid.uuid4(),
        plugin_id=plugin_id,
        version="1.0.0",
        name=name,
        domain_type=domain_type,
        capabilities=(
            frozenset(
                {
                    PluginCapability.VALIDATION,
                    PluginCapability.PREPROCESSING,
                    PluginCapability.TRAINING,
                    PluginCapability.EVALUATION,
                    PluginCapability.QUALITY_GATE_POLICY,
                }
            )
            if capabilities is None
            else capabilities
        ),
        artifact_ref=artifact_ref,
        artifact_hash=resolved_hash,
        registration_metadata={"source": "unit-test"},
        validation_status=validation_status,
        status=status,
        registered_at=datetime.now(UTC),
        registered_by=uuid.uuid4(),
    )


def test_verify_capability_snapshot_resolves_capabilities_without_session() -> None:
    snap = _snapshot()
    for cap, expected_proto in (
        (PluginCapability.VALIDATION, ValidationCapability),
        (PluginCapability.PREPROCESSING, PreprocessingCapability),
        (PluginCapability.TRAINING, TrainingCapability),
    ):
        basis = PluginCapabilityVerificationInput.from_registration(
            snap,
            ResolvePluginCapabilityCommand(
                plugin_id=snap.plugin_id,
                version=snap.version,
                required_capability=cap,
            ),
        )
        resolved = verify_capability_snapshot(basis)
        assert resolved.plugin_registration_id == snap.id
        assert resolved.capability_type is cap
        assert isinstance(resolved.handle, expected_proto)


def test_verify_capability_snapshot_rejects_model_construct_bypasses_and_bad_hash() -> None:
    snap = _snapshot()
    valid_basis = PluginCapabilityVerificationInput.from_registration(
        snap,
        ResolvePluginCapabilityCommand(
            plugin_id=snap.plugin_id,
            version=snap.version,
            required_capability=PluginCapability.PREPROCESSING,
        ),
    )

    bypassed_disabled = PluginCapabilityVerificationInput.model_construct(
        **{**valid_basis.model_dump(), "status": PluginStatus.DISABLED}
    )
    with pytest.raises(PluginResolutionError):
        verify_capability_snapshot(bypassed_disabled)

    bypassed_invalid = PluginCapabilityVerificationInput.model_construct(
        **{**valid_basis.model_dump(), "validation_status": PluginValidationStatus.INVALID}
    )
    with pytest.raises(PluginResolutionError):
        verify_capability_snapshot(bypassed_invalid)

    bypassed_missing_cap = PluginCapabilityVerificationInput.model_construct(
        **{
            **valid_basis.model_dump(),
            "capabilities": frozenset({PluginCapability.VALIDATION}),
        }
    )
    with pytest.raises(PluginResolutionError):
        verify_capability_snapshot(bypassed_missing_cap)

    tampered_hash = _snapshot(artifact_hash="sha256:" + "0" * 64)
    tampered_basis = PluginCapabilityVerificationInput.from_registration(
        tampered_hash,
        ResolvePluginCapabilityCommand(
            plugin_id=tampered_hash.plugin_id,
            version=tampered_hash.version,
            required_capability=PluginCapability.PREPROCESSING,
        ),
    )
    with pytest.raises(Exception, match="artifact hash"):
        verify_capability_snapshot(tampered_basis)


def test_verify_plugin_capabilities_snapshot_and_resolve_all_exact_hash_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import MagicMock

    from ai_lifecycle.plugin_management import (
        PluginResolver,
        verify_plugin_capabilities_snapshot,
    )

    snap = _snapshot()
    caps = (
        PluginCapability.VALIDATION,
        PluginCapability.PREPROCESSING,
        PluginCapability.TRAINING,
        PluginCapability.EVALUATION,
    )
    hash_calls = 0
    real_hash = LocalPluginArtifactHasher.hash_reference

    def counted_hash(self: LocalPluginArtifactHasher, ref: str) -> str:
        nonlocal hash_calls
        hash_calls += 1
        return real_hash(self, ref)

    monkeypatch.setattr(LocalPluginArtifactHasher, "hash_reference", counted_hash)

    resolved_map = verify_plugin_capabilities_snapshot(snap, caps)
    assert set(resolved_map.keys()) == set(caps)
    assert hash_calls == 1

    # PluginResolver.resolve_all_exact also hashes once across all requested capabilities.
    from ai_lifecycle.plugin_management.models import PluginRegistration

    hash_calls = 0
    orm_reg = PluginRegistration(
        id=snap.id,
        plugin_id=snap.plugin_id,
        version=snap.version,
        name=snap.name,
        domain_type=snap.domain_type,
        capabilities=sorted(cap.value for cap in snap.capabilities),
        artifact_ref=snap.artifact_ref,
        artifact_hash=snap.artifact_hash,
        registration_metadata=dict(snap.registration_metadata),
        validation_status=snap.validation_status,
        status=snap.status,
        registered_at=snap.registered_at,
        registered_by=snap.registered_by,
    )
    resolver = PluginResolver(MagicMock())
    resolver._repository = MagicMock(find_exact=MagicMock(return_value=orm_reg))
    resolved_via_resolver = resolver.resolve_all_exact(snap.plugin_id, snap.version, caps)
    assert set(resolved_via_resolver.keys()) == set(caps)
    assert hash_calls == 1

    # Missing required capability rejected cleanly with exact required_capability attribution.
    limited = snap.model_copy(update={"capabilities": frozenset({PluginCapability.VALIDATION})})
    with pytest.raises(
        PluginResolutionError, match="required capability is not declared"
    ) as exc_info:
        verify_plugin_capabilities_snapshot(limited, caps)
    assert exc_info.value.required_capability is PluginCapability.PREPROCESSING
