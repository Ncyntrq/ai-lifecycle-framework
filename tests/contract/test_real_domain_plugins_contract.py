"""Shared parameterized Domain Contract test suite for real domain plugins.

Tests all five immutable real domain plugin releases:
- Primary CV Plugin v1.0.0 (python://ai_lifecycle_plugins.primary_cv:plugin)
- Primary CV Plugin v1.0.1 (python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin)
- Secondary Detection Plugin v1.0.0 (python://ai_lifecycle_plugins.secondary_detection:plugin)
- Secondary Detection Plugin v1.0.1 (python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin)
- Secondary Detection Plugin v1.0.2 (python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin)

Verifies:
1. DomainPlugin Protocol conformity and declared capability validation.
2. QualityGatePolicyProvider contracts and declarative gate specifications.
3. ValidationCapability graceful rejection on missing/corrupt/empty/traversal data without crash.
4. PreprocessingCapability and TrainingCapability atomic artifact generation with real staging.
5. EvaluationCapability metric computation and fail-closed technical error behavior.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    DomainPlugin,
    EvaluationCapability,
    EvaluationInput,
    EvaluationOutput,
    PluginCapability,
    PluginMetadata,
    PreprocessingCapability,
    PreprocessingInput,
    PreprocessingOutput,
    QualityGatePolicyProvider,
    QualityGatePolicySpec,
    TrainingCapability,
    TrainingInput,
    TrainingOutput,
    ValidationCapability,
    ValidationInput,
    ValidationOutput,
)
from ai_lifecycle.plugin_management.capability_validation import (
    validate_declared_capabilities,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader

PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv:plugin"
PRIMARY_CV_V1_0_1_REF = "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"
SECONDARY_DETECTION_V1_0_1_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
SECONDARY_DETECTION_V1_0_2_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"

REAL_PLUGIN_REFS = (
    PRIMARY_CV_REF,
    PRIMARY_CV_V1_0_1_REF,
    SECONDARY_DETECTION_REF,
    SECONDARY_DETECTION_V1_0_1_REF,
    SECONDARY_DETECTION_V1_0_2_REF,
)

HARDENED_W2B_REFS = (
    PRIMARY_CV_V1_0_1_REF,
    SECONDARY_DETECTION_V1_0_2_REF,
)

ALL_CAPABILITIES = (
    PluginCapability.VALIDATION,
    PluginCapability.PREPROCESSING,
    PluginCapability.TRAINING,
    PluginCapability.EVALUATION,
    PluginCapability.QUALITY_GATE_POLICY,
)


# ---------------------------------------------------------------------------
# Synthetic Dataset Generators for Real Domain Plugins
# ---------------------------------------------------------------------------


def _setup_primary_cv_dataset(root: Path) -> Path:
    """Generate a miniature binary PGM dataset for primary_cv."""
    root.mkdir(parents=True, exist_ok=True)
    img_dir = root / "images"
    img_dir.mkdir(exist_ok=True)

    header = b"P5\n16 16\n255\n"
    (img_dir / "img_a.pgm").write_bytes(header + b"\x10" * 256)
    (img_dir / "img_b.pgm").write_bytes(header + b"\xe0" * 256)

    manifest: dict[str, Any] = {
        "schema": "primary-cv-v1",
        "classes": ["class_a", "class_b"],
        "samples": [
            {"sample_id": "s-0", "label": "class_a", "image_ref": "images/img_a.pgm"},
            {"sample_id": "s-1", "label": "class_b", "image_ref": "images/img_b.pgm"},
        ],
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path


def _setup_secondary_detection_dataset(root: Path) -> Path:
    """Generate a miniature binary PGM dataset for secondary_detection."""
    root.mkdir(parents=True, exist_ok=True)
    img_dir = root / "images"
    img_dir.mkdir(exist_ok=True)

    header = b"P5\n32 32\n255\n"
    raster1 = bytearray([20] * 1024)
    for y in range(4, 16):
        for x in range(4, 16):
            raster1[y * 32 + x] = 220
    (img_dir / "img_0.pgm").write_bytes(header + bytes(raster1))

    raster2 = bytearray([20] * 1024)
    for y in range(8, 24):
        for x in range(8, 24):
            raster2[y * 32 + x] = 220
    (img_dir / "img_1.pgm").write_bytes(header + bytes(raster2))

    manifest: dict[str, Any] = {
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
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path


def create_plugin_dataset(plugin_ref: str, root: Path) -> Path:
    if plugin_ref in (PRIMARY_CV_REF, PRIMARY_CV_V1_0_1_REF):
        return _setup_primary_cv_dataset(root)
    if plugin_ref in (
        SECONDARY_DETECTION_REF,
        SECONDARY_DETECTION_V1_0_1_REF,
        SECONDARY_DETECTION_V1_0_2_REF,
    ):
        return _setup_secondary_detection_dataset(root)
    raise ValueError(f"Unknown plugin ref: {plugin_ref}")


# ---------------------------------------------------------------------------
# Test Cases
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("plugin_ref", REAL_PLUGIN_REFS)
def test_real_plugin_metadata_and_capabilities(plugin_ref: str) -> None:
    """Verify plugin implements DomainPlugin and declares all 5 capabilities."""
    plugin = LocalPythonPluginLoader().load(plugin_ref)
    assert isinstance(plugin, DomainPlugin)

    metadata = plugin.metadata
    assert isinstance(metadata, PluginMetadata)
    assert metadata.plugin_id
    assert metadata.name
    assert metadata.version
    assert metadata.domain_type
    assert set(metadata.capabilities) == set(ALL_CAPABILITIES)

    validate_declared_capabilities(plugin, metadata.capabilities)

    assert isinstance(plugin, ValidationCapability)
    assert isinstance(plugin, PreprocessingCapability)
    assert isinstance(plugin, TrainingCapability)
    assert isinstance(plugin, EvaluationCapability)
    assert isinstance(plugin, QualityGatePolicyProvider)


@pytest.mark.parametrize("plugin_ref", REAL_PLUGIN_REFS)
def test_real_plugin_quality_gate_policy_contract(plugin_ref: str) -> None:
    """Verify QualityGatePolicyProvider returns a valid QualityGatePolicySpec."""
    plugin = LocalPythonPluginLoader().load(plugin_ref)
    assert isinstance(plugin, QualityGatePolicyProvider)

    policy = plugin.get_policy()
    assert isinstance(policy, QualityGatePolicySpec)
    assert policy.policy_id
    assert policy.version
    assert len(policy.conditions) > 0
    for cond in policy.conditions:
        assert cond.metric
        assert cond.operator
        assert isinstance(cond.threshold, (int, float))


@pytest.mark.parametrize("plugin_ref", REAL_PLUGIN_REFS)
def test_real_plugin_validation_nonexistent_dataset_safe_rejection(
    plugin_ref: str,
) -> None:
    """Verify validate() handles unreadable/missing files without raising exceptions."""
    plugin = LocalPythonPluginLoader().load(plugin_ref)
    assert isinstance(plugin, ValidationCapability)

    out = plugin.validate(
        ValidationInput(
            dataset_ref=ArtifactDescriptor(artifact_ref="nonexistent/manifest.json"),
        )
    )
    assert isinstance(out, ValidationOutput)
    assert out.valid is False
    assert len(out.violations) > 0


@pytest.mark.parametrize("plugin_ref", HARDENED_W2B_REFS)
def test_hardened_real_plugin_plg02_empty_and_traversal_validation(
    plugin_ref: str,
    tmp_path: Path,
) -> None:
    """PLG-02 contract: hardened releases reject empty, malformed, and traversal datasets safely."""
    plugin = LocalPythonPluginLoader().load(plugin_ref)
    assert isinstance(plugin, ValidationCapability)

    # 1. Empty samples list -> blocking violation (valid=False)
    empty_manifest = tmp_path / "empty_manifest.json"
    empty_manifest.write_text(
        json.dumps({"classes": ["c1"], "samples": []}),
        encoding="utf-8",
    )
    out_empty = plugin.validate(
        ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(empty_manifest)))
    )
    assert out_empty.valid is False
    assert len(out_empty.violations) > 0

    # 2. Malformed non-object JSON root -> valid=False (never AttributeError)
    list_manifest = tmp_path / "list_manifest.json"
    list_manifest.write_text("[1, 2, 3]", encoding="utf-8")
    out_list = plugin.validate(
        ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(list_manifest)))
    )
    assert out_list.valid is False
    assert len(out_list.violations) > 0

    # 3. Parent-traversal image_ref -> valid=False (confined to manifest_dir)
    secret_img = tmp_path / "outside.pgm"
    secret_img.write_bytes(b"P5\n4 4\n255\n" + b"\x80" * 16)
    ds_dir = tmp_path / "ds"
    ds_dir.mkdir()
    trav_manifest = ds_dir / "manifest.json"
    sample_entry: dict[str, Any] = {
        "sample_id": "s-escape",
        "image_ref": "../outside.pgm",
        "label": "c1",
        "boxes": [
            {"x_min": 0, "y_min": 0, "x_max": 2, "y_max": 2, "class_label": "c1"},
        ],
    }
    trav_manifest.write_text(
        json.dumps({"classes": ["c1"], "samples": [sample_entry]}),
        encoding="utf-8",
    )
    out_trav = plugin.validate(
        ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(trav_manifest)))
    )
    assert out_trav.valid is False
    assert len(out_trav.violations) > 0


@pytest.mark.parametrize("plugin_ref", REAL_PLUGIN_REFS)
def test_real_plugin_full_lifecycle_contract(
    plugin_ref: str,
    tmp_path: Path,
) -> None:
    """Exercise validation -> preprocessing -> training -> evaluation on real disk artifacts."""
    plugin = LocalPythonPluginLoader().load(plugin_ref)

    dataset_manifest = create_plugin_dataset(plugin_ref, tmp_path / "dataset")

    # 1. Validation on valid dataset
    assert isinstance(plugin, ValidationCapability)
    val_out = plugin.validate(
        ValidationInput(
            dataset_ref=ArtifactDescriptor(artifact_ref=str(dataset_manifest)),
        )
    )
    assert isinstance(val_out, ValidationOutput)
    assert val_out.valid is True
    assert len(val_out.violations) == 0

    # 2. Preprocessing
    prep_target = tmp_path / "staging" / "prepared.json"
    assert isinstance(plugin, PreprocessingCapability)
    prep_out = plugin.preprocess(
        PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(dataset_manifest)),
            preprocessing_config={"target_width": 16, "target_height": 16},
            execution_context={
                "output_target": {
                    "artifact_ref": "local://prepared/data.json",
                    "local_path": str(prep_target),
                }
            },
        )
    )
    assert isinstance(prep_out, PreprocessingOutput)
    assert prep_target.is_file()
    assert prep_out.prepared_data_ref.artifact_hash is not None
    assert prep_out.prepared_data_ref.artifact_ref == "local://prepared/data.json"

    # 3. Training
    model_target = tmp_path / "staging" / "model.bin"
    assert isinstance(plugin, TrainingCapability)
    train_out = plugin.train(
        TrainingInput(
            prepared_data_ref=prep_out.prepared_data_ref,
            training_config={"epochs": 2},
            run_context={
                "prepared_data_local_path": str(prep_target),
                "output_target": {
                    "artifact_ref": "local://models/m1.bin",
                    "local_path": str(model_target),
                },
            },
        )
    )
    assert isinstance(train_out, TrainingOutput)
    assert model_target.is_file()
    assert train_out.produced_model_artifact.artifact_ref == "local://models/m1.bin"
    assert len(train_out.training_metrics) > 0

    # 4. Evaluation
    assert isinstance(plugin, EvaluationCapability)
    eval_out = plugin.evaluate(
        EvaluationInput(
            model_ref=train_out.produced_model_artifact,
            evaluation_data_ref=prep_out.prepared_data_ref,
            evaluation_config={},
            evaluation_context={
                "model_local_path": str(model_target),
                "evaluation_data_local_path": str(prep_target),
            },
        )
    )
    assert isinstance(eval_out, EvaluationOutput)
    assert len(eval_out.metrics) > 0
    assert eval_out.summary


@pytest.mark.parametrize(
    "plugin_ref",
    (
        PRIMARY_CV_REF,
        PRIMARY_CV_V1_0_1_REF,
        SECONDARY_DETECTION_V1_0_1_REF,
        SECONDARY_DETECTION_V1_0_2_REF,
    ),
)
def test_real_plugin_fail_closed_evaluation_technical_errors(
    plugin_ref: str,
    tmp_path: Path,
) -> None:
    """Verify hardened real plugins raise technical exceptions on missing/corrupt models."""
    plugin = LocalPythonPluginLoader().load(plugin_ref)
    dataset_manifest = create_plugin_dataset(plugin_ref, tmp_path / "dataset")
    assert isinstance(plugin, EvaluationCapability)

    missing_model = tmp_path / "missing_model.bin"
    with pytest.raises((FileNotFoundError, OSError, ValueError)):
        plugin.evaluate(
            EvaluationInput(
                model_ref=ArtifactDescriptor(artifact_ref=str(missing_model)),
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(dataset_manifest)),
                evaluation_config={},
                evaluation_context={"model_local_path": str(missing_model)},
            )
        )

    corrupt_model = tmp_path / "corrupt_model.bin"
    corrupt_model.write_bytes(b"\x00\x01\x02")
    with pytest.raises(ValueError):
        plugin.evaluate(
            EvaluationInput(
                model_ref=ArtifactDescriptor(artifact_ref=str(corrupt_model)),
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(dataset_manifest)),
                evaluation_config={},
                evaluation_context={"model_local_path": str(corrupt_model)},
            )
        )
