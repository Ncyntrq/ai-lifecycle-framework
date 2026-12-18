"""Unit tests for resolve_recommended_policy and DatasetQueryService.list_dataset_versions."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from ai_lifecycle.dataset.errors import DatasetNotFoundError
from ai_lifecycle.dataset.models import Dataset, DatasetVersion
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    PluginCapability,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import PluginResolutionError
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.plugin_management.resolver import resolve_recommended_policy
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot

PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
SECONDARY_DET_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"


def _make_real_plugin_snapshot(
    plugin_id: str,
    version: str,
    name: str,
    domain_type: str,
    artifact_ref: str,
    *,
    capabilities: frozenset[PluginCapability] | None = None,
    status: PluginStatus = PluginStatus.ACTIVE,
    validation_status: PluginValidationStatus = PluginValidationStatus.VALID,
) -> PluginRegistrationSnapshot:
    artifact_hash = LocalPluginArtifactHasher().hash_reference(artifact_ref)
    return PluginRegistrationSnapshot(
        id=uuid.uuid4(),
        plugin_id=plugin_id,
        version=version,
        name=name,
        domain_type=domain_type,
        capabilities=capabilities
        if capabilities is not None
        else frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.PREPROCESSING,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
                PluginCapability.QUALITY_GATE_POLICY,
            }
        ),
        artifact_ref=artifact_ref,
        artifact_hash=artifact_hash,
        registration_metadata={},
        validation_status=validation_status,
        status=status,
        registered_at=datetime.now(UTC),
        registered_by=uuid.uuid4(),
    )


def test_resolve_recommended_policy_primary_cv_and_secondary_detection() -> None:
    cv_snap = _make_real_plugin_snapshot(
        "primary-cv-classifier",
        "1.0.1",
        "Primary CV Classifier Plugin",
        "computer_vision_classification",
        PRIMARY_CV_REF,
    )
    cv_policy = resolve_recommended_policy(cv_snap)
    assert cv_policy.policy_id == "primary-cv-default-gate"
    assert cv_policy.version == "1.0.1"
    assert cv_policy.combination_rule is CombinationRule.ALL
    assert [(c.metric, c.operator, c.threshold) for c in cv_policy.conditions] == [
        ("accuracy", ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.80),
        ("macro_f1", ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.80),
    ]

    det_snap = _make_real_plugin_snapshot(
        "secondary-bbox-detector",
        "1.0.2",
        "Secondary 2D Bounding-Box Detector",
        "object_detection_2d",
        SECONDARY_DET_REF,
    )
    det_policy = resolve_recommended_policy(det_snap)
    assert det_policy.policy_id == "secondary-detection-default-gate"
    assert det_policy.version == "1.0.2"
    assert [(c.metric, c.operator, c.threshold) for c in det_policy.conditions] == [
        ("mean_iou", ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.65),
        ("detection_f1", ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.75),
    ]


@pytest.mark.parametrize(
    ("status", "validation_status", "caps"),
    [
        (PluginStatus.DISABLED, PluginValidationStatus.VALID, None),
        (PluginStatus.ACTIVE, PluginValidationStatus.INVALID, None),
        (
            PluginStatus.ACTIVE,
            PluginValidationStatus.VALID,
            frozenset({PluginCapability.VALIDATION}),
        ),
    ],
)
def test_resolve_recommended_policy_rejects_ineligible_plugins(
    status: PluginStatus,
    validation_status: PluginValidationStatus,
    caps: frozenset[PluginCapability] | None,
) -> None:
    snap = _make_real_plugin_snapshot(
        "primary-cv-classifier",
        "1.0.1",
        "Primary CV Classifier Plugin",
        "computer_vision_classification",
        PRIMARY_CV_REF,
        capabilities=caps,
        status=status,
        validation_status=validation_status,
    )
    with pytest.raises(PluginResolutionError):
        resolve_recommended_policy(snap)


def test_dataset_query_service_list_dataset_versions_bounds_and_mapping() -> None:
    ds_id = uuid.uuid4()
    now = datetime.now(UTC)
    actor_id = uuid.uuid4()

    repo = MagicMock()
    repo.get_dataset.return_value = Dataset(
        id=ds_id,
        name="ds-1",
        description="d",
        created_at=now,
        created_by=actor_id,
        metadata_={},
    )
    v1 = DatasetVersion(
        id=uuid.uuid4(),
        dataset_id=ds_id,
        version=1,
        manifest_ref="local://v1/manifest.json",
        content_identity="a" * 64,
        created_at=now,
        created_by=actor_id,
        metadata_={"split": "train"},
    )
    v2 = DatasetVersion(
        id=uuid.uuid4(),
        dataset_id=ds_id,
        version=2,
        manifest_ref="local://v2/manifest.json",
        content_identity="b" * 64,
        created_at=now,
        created_by=actor_id,
        metadata_={"split": "eval"},
    )
    repo.list_dataset_versions.return_value = [v1, v2]

    svc = DatasetQueryService(MagicMock())
    svc._repository = repo  # noqa: SLF001

    versions = svc.list_dataset_versions(ds_id, limit=10, offset=0)
    assert [v.version for v in versions] == [1, 2]
    assert [v.id for v in versions] == [v1.id, v2.id]
    repo.list_dataset_versions.assert_called_once_with(ds_id, limit=10, offset=0)

    with pytest.raises(ValueError, match="limit"):
        svc.list_dataset_versions(ds_id, limit=0)
    with pytest.raises(ValueError, match="offset"):
        svc.list_dataset_versions(ds_id, offset=-1)

    repo.get_dataset.return_value = None
    with pytest.raises(DatasetNotFoundError):
        svc.list_dataset_versions(ds_id)
