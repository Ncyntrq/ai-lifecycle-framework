"""Demo dataset and entity seeding for the CLI seed-demo command.

Generates real binary PGM datasets for primary-cv and secondary-detection,
registers datasets, versions, plugins, and policies, and creates workflows.

Preserves the architecture rule:
CLI NEVER imports .models or .repository.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    RegisterDatasetCommand,
)
from ai_lifecycle.dataset.service import DatasetCommandService
from ai_lifecycle.domain_contract import DomainPlugin, QualityGatePolicyProvider
from ai_lifecycle.evaluation.schemas import RegisterQualityGatePolicyCommand
from ai_lifecycle.evaluation.service import (
    QualityGatePolicyCommandService,
    QualityGatePolicyQueryService,
)
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader
from ai_lifecycle.plugin_management.schemas import RegisterPluginCommand
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
    PluginRegistryQueryService,
)
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, LifecycleConfig
from ai_lifecycle.workflow.service import WorkflowCommandService

PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv:plugin"
SECONDARY_DETECTION_V1_0_0_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"
SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"

DEFAULT_SEEDED_ACTOR = ActorContext(
    actor_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
    roles=frozenset({Role.ML_ENGINEER, Role.ADMIN, Role.REVIEWER}),
)


def _write_primary_cv_dataset(base_dir: Path) -> tuple[Path, str]:
    """Write binary PGM images and manifest for primary_cv."""
    base_dir.mkdir(parents=True, exist_ok=True)
    images_dir = base_dir / "images"
    images_dir.mkdir(exist_ok=True)

    header = b"P5\n16 16\n255\n"
    # Dark raster (class_a)
    (images_dir / "img_a.pgm").write_bytes(header + b"\x10" * 256)
    # Light raster (class_b)
    (images_dir / "img_b.pgm").write_bytes(header + b"\xe0" * 256)

    manifest_data = {
        "schema": "primary-cv-v1",
        "classes": ["class_a", "class_b"],
        "samples": [
            {"sample_id": "s-0", "label": "class_a", "image_ref": "images/img_a.pgm"},
            {"sample_id": "s-1", "label": "class_b", "image_ref": "images/img_b.pgm"},
        ],
    }
    manifest_bytes = json.dumps(manifest_data, indent=2).encode("utf-8")
    manifest_path = base_dir / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    content_identity = hashlib.sha256(manifest_bytes).hexdigest()
    return manifest_path, content_identity


def _write_secondary_detection_dataset(base_dir: Path) -> tuple[Path, str]:
    """Write binary PGM images with bounding boxes for secondary_detection."""
    base_dir.mkdir(parents=True, exist_ok=True)
    images_dir = base_dir / "images"
    images_dir.mkdir(exist_ok=True)

    header = b"P5\n32 32\n255\n"
    raster1 = bytearray([20] * 1024)
    for y in range(4, 16):
        for x in range(4, 16):
            raster1[y * 32 + x] = 220
    (images_dir / "img_0.pgm").write_bytes(header + bytes(raster1))

    raster2 = bytearray([20] * 1024)
    for y in range(8, 24):
        for x in range(8, 24):
            raster2[y * 32 + x] = 220
    (images_dir / "img_1.pgm").write_bytes(header + bytes(raster2))

    manifest_data = {
        "schema": "secondary-detection-v1",
        "classes": ["target"],
        "samples": [
            {
                "sample_id": "s-0",
                "image_ref": "images/img_0.pgm",
                "boxes": [
                    {
                        "x_min": 4,
                        "y_min": 4,
                        "x_max": 16,
                        "y_max": 16,
                        "class_label": "target",
                    }
                ],
            },
            {
                "sample_id": "s-1",
                "image_ref": "images/img_1.pgm",
                "boxes": [
                    {
                        "x_min": 8,
                        "y_min": 8,
                        "x_max": 24,
                        "y_max": 24,
                        "class_label": "target",
                    }
                ],
            },
        ],
    }
    manifest_bytes = json.dumps(manifest_data, indent=2).encode("utf-8")
    manifest_path = base_dir / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    content_identity = hashlib.sha256(manifest_bytes).hexdigest()
    return manifest_path, content_identity


def seed_primary_cv(
    session: Session,
    store: LocalArtifactStore,
    actor: ActorContext = DEFAULT_SEEDED_ACTOR,
) -> dict[str, Any]:
    """Seed demo dataset, plugin, policy, and workflow for primary CV."""
    dataset_commands = DatasetCommandService(session)
    plugin_commands = PluginRegistryCommandService(session)
    plugin_queries = PluginRegistryQueryService(session)
    policy_commands = QualityGatePolicyCommandService(session)
    policy_queries = QualityGatePolicyQueryService(session)
    workflow_commands = WorkflowCommandService(session)

    # 1. Dataset & Version
    dataset_dir = store.root / "datasets" / "primary_cv"
    manifest_path, content_id = _write_primary_cv_dataset(dataset_dir)
    manifest_ref = str(manifest_path.resolve())

    dataset = dataset_commands.register_dataset(
        RegisterDatasetCommand(
            name="primary-cv-demo",
            description="Primary Computer Vision demo dataset",
            metadata={"domain": "image_classification"},
        ),
        actor,
    )
    version = dataset_commands.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=dataset.id,
            manifest_ref=manifest_ref,
            content_identity=content_id,
            metadata={"samples_count": 2},
        ),
        actor,
    )

    # 2. Plugin Registration
    hasher = LocalPluginArtifactHasher()
    loader = LocalPythonPluginLoader()
    plug = loader.load(PRIMARY_CV_REF)
    if not isinstance(plug, DomainPlugin) or not isinstance(plug, QualityGatePolicyProvider):
        raise TypeError(f"Loaded plugin does not implement required protocols: {plug}")
    existing_reg = plugin_queries.find_exact(plug.metadata.plugin_id, plug.metadata.version)
    if existing_reg is None:
        reg = plugin_commands.register_plugin(
            RegisterPluginCommand(
                plugin_id=plug.metadata.plugin_id,
                version=plug.metadata.version,
                name=plug.metadata.name,
                domain_type=plug.metadata.domain_type,
                capabilities=plug.metadata.capabilities,
                artifact_ref=PRIMARY_CV_REF,
                artifact_hash=hasher.hash_reference(PRIMARY_CV_REF),
                registration_metadata={"author": "AI Lifecycle Team"},
            ),
            actor,
        )
    else:
        reg = existing_reg

    # 3. Quality Gate Policy
    policy_spec = plug.get_policy()
    existing_policy = policy_queries.find_exact(policy_spec.policy_id, policy_spec.version)
    if existing_policy is None:
        policy = policy_commands.register_policy(
            RegisterQualityGatePolicyCommand(
                policy_key=policy_spec.policy_id,
                version=policy_spec.version,
                source_plugin_registration_id=reg.id,
                conditions=policy_spec.conditions,
                combination_rule=policy_spec.combination_rule,
                metadata={"default": True},
            ),
            actor,
        )
    else:
        policy = existing_policy

    # 4. Workflow
    wf = workflow_commands.create_workflow(
        CreateWorkflowCommand(
            source_dataset_version_id=version.id,
            evaluation_dataset_version_id=version.id,
            plugin_registration_id=reg.id,
            quality_gate_policy_id=policy.id,
            lifecycle_config=LifecycleConfig(
                validation_config={},
                training_config={},
                evaluation_config={},
                preprocessing_config={},
            ),
            metadata={"demo": "primary-cv"},
        ),
        actor,
    )
    session.flush()

    return {
        "domain": "primary-cv",
        "dataset_id": str(dataset.id),
        "dataset_version_id": str(version.id),
        "plugin_registration_id": str(reg.id),
        "quality_gate_policy_id": str(policy.id),
        "workflow_id": str(wf.id),
    }


def seed_secondary_detection(
    session: Session,
    store: LocalArtifactStore,
    actor: ActorContext = DEFAULT_SEEDED_ACTOR,
) -> dict[str, Any]:
    """Seed demo dataset, plugin, policy, and workflow for secondary detection."""
    dataset_commands = DatasetCommandService(session)
    plugin_commands = PluginRegistryCommandService(session)
    plugin_queries = PluginRegistryQueryService(session)
    policy_commands = QualityGatePolicyCommandService(session)
    policy_queries = QualityGatePolicyQueryService(session)
    workflow_commands = WorkflowCommandService(session)

    # 1. Load Plugin & Validate Existing Registration / Quality Gate Policy BEFORE Disk or DB Writes
    hasher = LocalPluginArtifactHasher()
    loader = LocalPythonPluginLoader()
    plug = loader.load(SECONDARY_DETECTION_REF)
    if not isinstance(plug, DomainPlugin) or not isinstance(plug, QualityGatePolicyProvider):
        raise TypeError(f"Loaded plugin does not implement required protocols: {plug}")
    expected_hash = hasher.hash_reference(SECONDARY_DETECTION_REF)
    existing_reg = plugin_queries.find_exact(plug.metadata.plugin_id, plug.metadata.version)
    if existing_reg is not None:
        if existing_reg.status.value != "ACTIVE" or existing_reg.validation_status.value != "VALID":
            raise ValueError(
                f"Existing plugin registration {plug.metadata.plugin_id}@{plug.metadata.version} "
                f"must be ACTIVE and VALID (got status={existing_reg.status.value}, "
                f"validation_status={existing_reg.validation_status.value})"
            )
        if (
            existing_reg.artifact_ref != SECONDARY_DETECTION_REF
            or existing_reg.artifact_hash != expected_hash
        ):
            raise ValueError(
                f"Existing plugin registration {plug.metadata.plugin_id}@{plug.metadata.version} "
                f"drifted from {SECONDARY_DETECTION_REF} ({expected_hash})"
            )

    policy_spec = plug.get_policy()
    existing_policy = policy_queries.find_exact(policy_spec.policy_id, policy_spec.version)
    validated_existing_policy = None
    if existing_policy is not None:
        validated_existing_policy = policy_queries.require_active_policy(existing_policy.id)
        if existing_reg is None:
            raise ValueError(
                f"Existing policy {validated_existing_policy.policy_key}@"
                f"{validated_existing_policy.version} has no matching plugin registration "
                f"{plug.metadata.plugin_id}@{plug.metadata.version}"
            )
        if validated_existing_policy.source_plugin_registration_id != existing_reg.id:
            raise ValueError(
                f"Existing policy {validated_existing_policy.policy_key}@"
                f"{validated_existing_policy.version} has unexpected "
                f"source_plugin_registration_id="
                f"{validated_existing_policy.source_plugin_registration_id} "
                f"(expected {existing_reg.id})"
            )
        if (
            validated_existing_policy.conditions != policy_spec.conditions
            or validated_existing_policy.combination_rule != policy_spec.combination_rule
        ):
            raise ValueError(
                f"Existing policy {validated_existing_policy.policy_key}@"
                f"{validated_existing_policy.version} definition drifted from plugin default"
            )

    # 2. Register Plugin & Quality Gate Policy
    if existing_reg is None:
        reg = plugin_commands.register_plugin(
            RegisterPluginCommand(
                plugin_id=plug.metadata.plugin_id,
                version=plug.metadata.version,
                name=plug.metadata.name,
                domain_type=plug.metadata.domain_type,
                capabilities=plug.metadata.capabilities,
                artifact_ref=SECONDARY_DETECTION_REF,
                artifact_hash=expected_hash,
                registration_metadata={"author": "AI Lifecycle Team"},
            ),
            actor,
        )
    else:
        reg = existing_reg

    if validated_existing_policy is None:
        policy = policy_commands.register_policy(
            RegisterQualityGatePolicyCommand(
                policy_key=policy_spec.policy_id,
                version=policy_spec.version,
                source_plugin_registration_id=reg.id,
                conditions=policy_spec.conditions,
                combination_rule=policy_spec.combination_rule,
                metadata={"default": True, "plugin_version": plug.metadata.version},
            ),
            actor,
        )
    else:
        policy = validated_existing_policy

    # 3. Dataset & Version (isolated 1.0.1 directory; preserves historical 1.0.0 dataset files)
    dataset_dir = store.root / "datasets" / "secondary_detection_v1_0_1"
    manifest_path, content_id = _write_secondary_detection_dataset(dataset_dir)
    manifest_ref = str(manifest_path.resolve())

    dataset = dataset_commands.register_dataset(
        RegisterDatasetCommand(
            name="secondary-detection-demo",
            description="Secondary 2D Object Detection demo dataset",
            metadata={"domain": "object_detection_2d"},
        ),
        actor,
    )
    version = dataset_commands.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=dataset.id,
            manifest_ref=manifest_ref,
            content_identity=content_id,
            metadata={"samples_count": 2},
        ),
        actor,
    )

    # 4. Workflow
    wf = workflow_commands.create_workflow(
        CreateWorkflowCommand(
            source_dataset_version_id=version.id,
            evaluation_dataset_version_id=version.id,
            plugin_registration_id=reg.id,
            quality_gate_policy_id=policy.id,
            lifecycle_config=LifecycleConfig(
                validation_config={},
                training_config={},
                evaluation_config={},
                preprocessing_config={},
            ),
            metadata={"demo": "secondary-detection"},
        ),
        actor,
    )
    session.flush()

    return {
        "domain": "secondary-detection",
        "dataset_id": str(dataset.id),
        "dataset_version_id": str(version.id),
        "plugin_registration_id": str(reg.id),
        "quality_gate_policy_id": str(policy.id),
        "workflow_id": str(wf.id),
    }


def seed_demo(
    domain: str,
    session: Session,
    store: LocalArtifactStore,
    actor: ActorContext = DEFAULT_SEEDED_ACTOR,
) -> dict[str, Any]:
    """Seed demo data for the requested domain choice."""
    results: dict[str, Any] = {}
    if domain in ("primary-cv", "both"):
        results["primary_cv"] = seed_primary_cv(session, store, actor)
    if domain in ("secondary-detection", "both"):
        results["secondary_detection"] = seed_secondary_detection(session, store, actor)
    return results
