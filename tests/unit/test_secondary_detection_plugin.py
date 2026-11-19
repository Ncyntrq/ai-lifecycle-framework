"""Unit tests for the Secondary 2D Bounding-Box Detection Plugin.

Covers:
- Image I/O: PGM (P5) and PNG reading/writing, CRC-32 verification, corrupt file rejection.
- Box geometry: width, height, area, coordinate validation, exact IoU, greedy NMS, scaling.
- Detector: template fitting, weights save/load persistence, sliding-window scoring.
- Plugin methods: validate, preprocess, train, evaluate, get_policy across clean and corrupt cases.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    CombinationRule,
    ComparisonOperator,
    EvaluationInput,
    PluginCapability,
    PreprocessingInput,
    TrainingInput,
    ValidationInput,
)
from ai_lifecycle_plugins.secondary_detection.boxes import (
    BoundingBox,
    compute_detection_metrics,
    iou,
    match_predictions,
    nms,
    scale_box,
    scale_boxes,
)
from ai_lifecycle_plugins.secondary_detection.detector import BBoxDetector
from ai_lifecycle_plugins.secondary_detection.image_io import (
    ImageBuffer,
    read_pgm,
    read_png,
    resize_image,
    write_pgm,
    write_png,
)
from ai_lifecycle_plugins.secondary_detection.plugin import (
    SecondaryDetectionPlugin,
    plugin,
)

# ---------------------------------------------------------------------------
# Test Helpers & Synthetic Data Generators
# ---------------------------------------------------------------------------


def make_synthetic_image(
    width: int = 32,
    height: int = 32,
    channels: int = 1,
    bg_val: int = 20,
    fg_val: int = 220,
    box: tuple[int, int, int, int] | None = None,
) -> ImageBuffer:
    """Create a test image with a bright foreground box on a dark background."""
    stride = width * channels
    pixels = bytearray(height * stride)
    for y in range(height):
        for x in range(width):
            in_box = box is not None and box[0] <= x < box[2] and box[1] <= y < box[3]
            val = fg_val if in_box else bg_val
            for c in range(channels):
                pixels[y * stride + x * channels + c] = val
    return ImageBuffer(width=width, height=height, channels=channels, pixels=bytes(pixels))


def setup_synthetic_dataset(
    root: Path,
    img_fmt: str = "pgm",
) -> tuple[Path, list[tuple[int, int, int, int]]]:
    """Create a miniature dataset on disk with 2 samples and 1 class ('target')."""
    root.mkdir(parents=True, exist_ok=True)
    images_dir = root / "images"
    images_dir.mkdir(exist_ok=True)

    boxes_gt = [
        (4, 4, 16, 16),
        (8, 8, 24, 24),
    ]

    samples: list[dict[str, Any]] = []
    for idx, b in enumerate(boxes_gt):
        channels = 1 if img_fmt == "pgm" else 3
        img = make_synthetic_image(32, 32, channels=channels, box=b)
        img_name = f"sample_{idx:02d}.{img_fmt}"
        img_path = images_dir / img_name
        if img_fmt == "pgm":
            img_path.write_bytes(write_pgm(img))
        else:
            img_path.write_bytes(write_png(img))

        samples.append(
            {
                "sample_id": f"s-{idx}",
                "image_ref": f"images/{img_name}",
                "boxes": [
                    {
                        "x_min": b[0],
                        "y_min": b[1],
                        "x_max": b[2],
                        "y_max": b[3],
                        "class_label": "target",
                    }
                ],
            }
        )

    manifest_path = root / "manifest.json"
    manifest = {
        "schema": "secondary-detection-v1",
        "classes": ["target"],
        "samples": samples,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path, boxes_gt


# ---------------------------------------------------------------------------
# Image I/O Tests
# ---------------------------------------------------------------------------


class TestImageIO:
    def test_pgm_roundtrip(self) -> None:
        img = make_synthetic_image(16, 16, channels=1, box=(2, 2, 8, 8))
        raw = write_pgm(img)
        assert raw.startswith(b"P5\n16 16\n255\n")
        decoded = read_pgm(raw)
        assert decoded.width == 16
        assert decoded.height == 16
        assert decoded.channels == 1
        assert decoded.pixels == img.pixels

    def test_pgm_comments_and_whitespace(self) -> None:
        raw = b"P5\n# comment here\n10  10 # another comment\n255\n" + (b"\x7f" * 100)
        decoded = read_pgm(raw)
        assert decoded.width == 10
        assert decoded.height == 10
        assert decoded.pixels == b"\x7f" * 100

    def test_pgm_invalid_header_or_raster(self) -> None:
        with pytest.raises(ValueError, match="Not a binary PGM"):
            read_pgm(b"P6\n10 10\n255\n")
        with pytest.raises(ValueError, match="dimensions must be positive"):
            read_pgm(b"P5\n0 10\n255\n")
        with pytest.raises(ValueError, match="raster length mismatch"):
            read_pgm(b"P5\n10 10\n255\n" + b"\x00" * 50)

    def test_png_grayscale_roundtrip(self) -> None:
        img = make_synthetic_image(16, 16, channels=1, box=(4, 4, 12, 12))
        raw = write_png(img)
        assert raw.startswith(b"\x89PNG\r\n\x1a\n")
        decoded = read_png(raw)
        assert decoded.width == 16
        assert decoded.height == 16
        assert decoded.channels == 1
        assert decoded.pixels == img.pixels

    def test_png_rgb_roundtrip(self) -> None:
        img = make_synthetic_image(16, 16, channels=3, box=(2, 2, 10, 10))
        raw = write_png(img)
        decoded = read_png(raw)
        assert decoded.width == 16
        assert decoded.height == 16
        assert decoded.channels == 3
        assert decoded.pixels == img.pixels

    def test_png_crc_failure(self) -> None:
        img = make_synthetic_image(8, 8, channels=1)
        raw = bytearray(write_png(img))
        # Corrupt one byte inside IHDR data
        raw[16] ^= 0xFF
        with pytest.raises(ValueError, match="CRC mismatch"):
            read_png(bytes(raw))

    def test_png_magic_failure(self) -> None:
        with pytest.raises(ValueError, match="Not a valid PNG"):
            read_png(b"NOT_A_PNG_FILE")

    def test_resize_image(self) -> None:
        img = make_synthetic_image(16, 16, channels=1, box=(0, 0, 8, 8))
        res = resize_image(img, 32, 32)
        assert res.image.width == 32
        assert res.image.height == 32
        assert res.scale_x == 2.0
        assert res.scale_y == 2.0


# ---------------------------------------------------------------------------
# Bounding Box Geometry & Math Tests
# ---------------------------------------------------------------------------


class TestBoxGeometry:
    def test_box_properties(self) -> None:
        b = BoundingBox(x_min=10, y_min=20, x_max=30, y_max=60, class_label="car")
        assert b.width == 20
        assert b.height == 40
        assert b.area == 800
        assert b.is_valid_for(100, 100) is True
        assert b.is_valid_for(25, 100) is False

    def test_exact_iou(self) -> None:
        b1 = BoundingBox(0, 0, 10, 10, "car")
        b2 = BoundingBox(0, 0, 10, 10, "car")
        assert iou(b1, b2) == pytest.approx(1.0)

        # Disjoint
        b3 = BoundingBox(20, 20, 30, 30, "car")
        assert iou(b1, b3) == 0.0

        # Partial overlap (5x10 intersection on 10x10 and 10x10)
        # Inter = 50, Union = 100 + 100 - 50 = 150 -> IoU = 50/150 = 1/3
        b4 = BoundingBox(5, 0, 15, 10, "car")
        assert iou(b1, b4) == pytest.approx(1.0 / 3.0)

    def test_nms(self) -> None:
        boxes = [
            BoundingBox(0, 0, 10, 10, "car", score=0.9),
            BoundingBox(1, 1, 10, 10, "car", score=0.8),  # overlaps with high IoU
            BoundingBox(50, 50, 60, 60, "car", score=0.7),  # disjoint
        ]
        kept = nms(boxes, iou_threshold=0.4)
        assert len(kept) == 2
        assert kept[0].score == 0.9
        assert kept[1].score == 0.7

    def test_scale_boxes(self) -> None:
        b = BoundingBox(10, 20, 30, 40, "cat")
        scaled = scale_box(b, 2.0, 0.5)
        assert scaled.x_min == 20.0
        assert scaled.y_min == 10.0
        assert scaled.x_max == 60.0
        assert scaled.y_max == 20.0

        lst = scale_boxes([b], 2.0, 0.5)
        assert len(lst) == 1
        assert lst[0].x_min == 20.0

    def test_metrics_computation(self) -> None:
        gt = [[BoundingBox(0, 0, 10, 10, "car")]]
        preds = [[BoundingBox(0, 0, 10, 10, "car", score=0.95)]]
        metrics = compute_detection_metrics(preds, gt, iou_threshold=0.5)
        assert metrics["mean_iou"] == pytest.approx(1.0)
        assert metrics["precision"] == pytest.approx(1.0)
        assert metrics["recall"] == pytest.approx(1.0)
        assert metrics["detection_f1"] == pytest.approx(1.0)

        # Direct match_predictions verification
        tp, fp, fn, s_iou = match_predictions(preds[0], gt[0], iou_threshold=0.5)
        assert tp == 1
        assert fp == 0
        assert fn == 0
        assert s_iou == pytest.approx(1.0)

        # Mismatched class
        mismatch_preds = [[BoundingBox(0, 0, 10, 10, "pedestrian", score=0.95)]]
        mismatch_metrics = compute_detection_metrics(mismatch_preds, gt, iou_threshold=0.5)
        assert mismatch_metrics["precision"] == 0.0
        assert mismatch_metrics["recall"] == 0.0
        assert mismatch_metrics["detection_f1"] == 0.0


# ---------------------------------------------------------------------------
# Detector State & Persistence Tests
# ---------------------------------------------------------------------------


class TestBBoxDetector:
    def test_fit_and_predict(self) -> None:
        img = make_synthetic_image(32, 32, box=(8, 8, 24, 24))
        box = BoundingBox(8, 8, 24, 24, "target")
        detector = BBoxDetector()
        detector.fit([img], [[box]], 32, 32)

        assert len(detector.weights.classes) == 1
        ct = detector.weights.classes[0]
        assert ct.class_label == "target"
        assert ct.sample_count == 1
        assert ct.mean_contrast > 0.5

        # Predict on same image
        preds = detector.predict(img)
        assert len(preds) > 0
        best = max(preds, key=lambda b: b.score)
        assert best.class_label == "target"
        assert iou(best, box) >= 0.5

    def test_save_and_load(self, tmp_path: Path) -> None:
        img = make_synthetic_image(32, 32, box=(4, 4, 20, 20))
        box = BoundingBox(4, 4, 20, 20, "obj")
        detector = BBoxDetector()
        detector.fit([img], [[box]], 32, 32)

        target = tmp_path / "model" / "weights.bin"
        file_hash = detector.save(target)
        assert target.is_file()
        assert len(file_hash) == 64

        restored = BBoxDetector()
        restored.load(target)
        assert restored.weights.image_width == 32
        assert restored.weights.image_height == 32
        assert len(restored.weights.classes) == 1
        assert restored.weights.classes[0].class_label == "obj"


# ---------------------------------------------------------------------------
# Plugin Lifecycle Interface Tests
# ---------------------------------------------------------------------------


class TestSecondaryDetectionPlugin:
    @pytest.fixture
    def plugin_instance(self) -> SecondaryDetectionPlugin:
        return SecondaryDetectionPlugin()

    def test_metadata(self, plugin_instance: SecondaryDetectionPlugin) -> None:
        meta = plugin_instance.metadata
        assert meta.plugin_id == "secondary-bbox-detector"
        assert meta.version == "1.0.0"
        assert meta.domain_type == "object_detection_2d"
        assert meta.capabilities == frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.PREPROCESSING,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
                PluginCapability.QUALITY_GATE_POLICY,
            }
        )

    def test_validation_valid(
        self,
        plugin_instance: SecondaryDetectionPlugin,
        tmp_path: Path,
    ) -> None:
        manifest_path, _ = setup_synthetic_dataset(tmp_path / "dataset", img_fmt="pgm")
        out = plugin_instance.validate(
            ValidationInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
            )
        )
        assert out.valid is True
        assert len(out.violations) == 0

    def test_validation_corrupt_box(
        self,
        plugin_instance: SecondaryDetectionPlugin,
        tmp_path: Path,
    ) -> None:
        manifest_path, _ = setup_synthetic_dataset(tmp_path / "dataset", img_fmt="pgm")
        # Inject an out-of-bounds box
        data = json.loads(manifest_path.read_text("utf-8"))
        data["samples"][0]["boxes"].append(
            {"x_min": 0, "y_min": 0, "x_max": 999, "y_max": 999, "class_label": "target"}
        )
        data["samples"][0]["boxes"].append(
            {"x_min": 10, "y_min": 10, "x_max": 20, "y_max": 20, "class_label": "unknown_cls"}
        )
        manifest_path.write_text(json.dumps(data), "utf-8")

        out = plugin_instance.validate(
            ValidationInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
            )
        )
        assert out.valid is False
        assert any("invalid x geometry" in v for v in out.violations)
        assert any("not in declared classes" in v for v in out.violations)

    def test_validation_missing_file(
        self,
        plugin_instance: SecondaryDetectionPlugin,
    ) -> None:
        out = plugin_instance.validate(
            ValidationInput(
                dataset_ref=ArtifactDescriptor(artifact_ref="nonexistent/manifest.json"),
            )
        )
        assert out.valid is False
        assert len(out.violations) > 0

    def test_preprocessing(
        self,
        plugin_instance: SecondaryDetectionPlugin,
        tmp_path: Path,
    ) -> None:
        manifest_path, _ = setup_synthetic_dataset(tmp_path / "dataset", img_fmt="png")
        target_path = tmp_path / "prepared" / "prepared_data.json"

        out = plugin_instance.preprocess(
            PreprocessingInput(
                source_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                preprocessing_config={"target_width": 64, "target_height": 64},
                execution_context={
                    "output_target": {
                        "artifact_ref": "local://prepared-data/1.json",
                        "local_path": str(target_path),
                    }
                },
            )
        )
        assert target_path.is_file()
        assert out.prepared_data_ref.artifact_ref == "local://prepared-data/1.json"
        assert out.prepared_data_ref.artifact_hash is not None
        assert out.prepared_data_ref.metadata["target_width"] == 64

        # Read back prepared json
        prepared_data = json.loads(target_path.read_text("utf-8"))
        assert len(prepared_data["samples"]) == 2
        assert prepared_data["samples"][0]["image_width"] == 64

    def test_train_and_evaluate(
        self,
        plugin_instance: SecondaryDetectionPlugin,
        tmp_path: Path,
    ) -> None:
        manifest_path, _ = setup_synthetic_dataset(tmp_path / "dataset", img_fmt="pgm")
        model_target = tmp_path / "model" / "weights.bin"

        # Train directly from dataset
        train_out = plugin_instance.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                training_config={"target_width": 32, "target_height": 32},
                run_context={
                    "output_target": {
                        "artifact_ref": "local://models/m1.bin",
                        "local_path": str(model_target),
                    }
                },
            )
        )
        assert model_target.is_file()
        assert train_out.produced_model_artifact.artifact_ref == "local://models/m1.bin"
        assert train_out.training_metrics["sample_count"] == 2.0

        # Evaluate on the same dataset
        eval_out = plugin_instance.evaluate(
            EvaluationInput(
                model_ref=train_out.produced_model_artifact,
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                evaluation_config={"iou_threshold": 0.5, "nms_threshold": 0.4},
                evaluation_context={},
            )
        )
        assert "mean_iou" in eval_out.metrics
        assert "detection_f1" in eval_out.metrics
        assert eval_out.metrics["precision"] >= 0.0

    def test_get_policy(self, plugin_instance: SecondaryDetectionPlugin) -> None:
        policy = plugin_instance.get_policy()
        assert policy.policy_id == "secondary-detection-default-gate"
        assert policy.version == "1.0.0"
        assert policy.combination_rule == CombinationRule.ALL
        assert len(policy.conditions) == 2
        cond_map = {c.metric: c for c in policy.conditions}
        assert cond_map["mean_iou"].threshold == 0.65
        assert cond_map["mean_iou"].operator == ComparisonOperator.GREATER_THAN_OR_EQUAL
        assert cond_map["detection_f1"].threshold == 0.75
        assert cond_map["detection_f1"].operator == ComparisonOperator.GREATER_THAN_OR_EQUAL


def test_exported_plugin_symbol() -> None:
    assert isinstance(plugin, SecondaryDetectionPlugin)
