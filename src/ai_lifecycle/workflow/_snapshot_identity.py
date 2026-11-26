"""Internal snapshot-identity comparisons shared by Workflow coordinators."""

from __future__ import annotations

from ai_lifecycle.common.immutable_json import same_json_value
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginRegistrationSnapshot,
)


def same_dataset_version_snapshot(
    left: DatasetVersionSnapshot,
    right: DatasetVersionSnapshot,
) -> bool:
    """Compare two DatasetVersionSnapshots across all immutable fields without coercion."""
    return (
        left.id == right.id
        and left.dataset_id == right.dataset_id
        and left.version == right.version
        and left.manifest_ref == right.manifest_ref
        and left.content_identity == right.content_identity
        and left.created_at == right.created_at
        and left.created_by == right.created_by
        and same_json_value(left.metadata, right.metadata)
    )


def same_plugin_release_identity(
    registration: PluginRegistrationSnapshot,
    reference: PluginCapabilityVerificationInput | PluginRegistrationSnapshot,
) -> bool:
    """Compare immutable plugin release identity without checking mutable status fields."""
    reference_id = (
        reference.plugin_registration_id
        if isinstance(reference, PluginCapabilityVerificationInput)
        else reference.id
    )
    return (
        registration.id == reference_id
        and registration.plugin_id == reference.plugin_id
        and registration.version == reference.version
        and registration.name == reference.name
        and registration.domain_type == reference.domain_type
        and registration.artifact_ref == reference.artifact_ref
        and registration.artifact_hash == reference.artifact_hash
        and same_json_value(registration.registration_metadata, reference.registration_metadata)
    )
