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
