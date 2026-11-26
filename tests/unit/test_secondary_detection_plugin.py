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


# ---------------------------------------------------------------------------
# Secondary Detection Plugin v1.0.1 Tests (W1-B)
# ---------------------------------------------------------------------------


class TestSecondaryDetectionPluginV101:
    @pytest.fixture
    def plugin_v101(self) -> Any:
        from ai_lifecycle_plugins.secondary_detection_v1_0_1.plugin import (
            SecondaryDetectionPluginV101,
        )

        return SecondaryDetectionPluginV101()

    @staticmethod
    def _train_valid_weights(
        plugin_v101: Any, tmp_path: Path
    ) -> tuple[Path, Path, TrainingOutput_Any]:
        manifest_path, _ = setup_synthetic_dataset(tmp_path / "dataset", img_fmt="pgm")
        model_target = tmp_path / "model" / "weights.bin"
        train_out = plugin_v101.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                training_config={"target_width": 32, "target_height": 32},
                run_context={
                    "output_target": {
                        "artifact_ref": "local://models/m101.bin",
                        "local_path": str(model_target),
                    }
                },
            )
        )
        return manifest_path, model_target, train_out

    def test_v101_metadata_and_policy(self, plugin_v101: Any) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_1 import (
            SecondaryDetectionPluginV101,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_1 import (
            plugin as exported_v101,
        )

        assert isinstance(exported_v101, SecondaryDetectionPluginV101)
        meta = plugin_v101.metadata
        assert meta.plugin_id == "secondary-bbox-detector"
        assert meta.version == "1.0.1"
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

        policy = plugin_v101.get_policy()
        assert policy.policy_id == "secondary-detection-default-gate"
        assert policy.version == "1.0.1"
        assert policy.combination_rule == CombinationRule.ALL
        cond_map = {c.metric: c for c in policy.conditions}
        assert cond_map["mean_iou"].threshold == 0.65
        assert cond_map["detection_f1"].threshold == 0.75

    def test_v101_evaluate_missing_and_directory_weights(
        self,
        plugin_v101: Any,
        tmp_path: Path,
    ) -> None:
        manifest_path, model_target, train_out = self._train_valid_weights(plugin_v101, tmp_path)

        # Directory containing weights.bin loads cleanly
        dir_eval = plugin_v101.evaluate(
            EvaluationInput(
                model_ref=ArtifactDescriptor(artifact_ref=str(model_target.parent)),
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                evaluation_config={},
                evaluation_context={},
            )
        )
        assert dir_eval.metrics["mean_iou"] > 0.0

        # Missing file raises FileNotFoundError (no synthetic metrics fallback)
        missing_file = tmp_path / "missing" / "weights.bin"
        with pytest.raises(FileNotFoundError):
            plugin_v101.evaluate(
                EvaluationInput(
                    model_ref=ArtifactDescriptor(
                        artifact_ref=train_out.produced_model_artifact.artifact_ref,
                        metadata={"weights_path": str(missing_file)},
                    ),
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                    evaluation_config={},
                    evaluation_context={"model_local_path": str(missing_file)},
                )
            )

        # Directory missing weights.bin raises FileNotFoundError
        empty_dir = tmp_path / "empty_model_dir"
        empty_dir.mkdir()
        with pytest.raises(FileNotFoundError):
            plugin_v101.evaluate(
                EvaluationInput(
                    model_ref=ArtifactDescriptor(artifact_ref=str(empty_dir)),
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                    evaluation_config={},
                    evaluation_context={"model_local_path": str(empty_dir)},
                )
            )

    def test_v101_weights_decoder_rejects_truncation_and_corruption(
        self,
        plugin_v101: Any,
        tmp_path: Path,
    ) -> None:
        import struct

        from ai_lifecycle_plugins.secondary_detection_v1_0_1.detector import (
            BBoxDetector as BBoxDetectorV101,
        )

        manifest_path, valid_path, train_out = self._train_valid_weights(plugin_v101, tmp_path)
        valid_bytes = valid_path.read_bytes()
        (valid_manifest_len,) = struct.unpack_from(">I", valid_bytes, 0)
        valid_manifest = json.loads(valid_bytes[4 : 4 + valid_manifest_len].decode("utf-8"))
        valid_blob = valid_bytes[4 + valid_manifest_len :]

        bad_cases: list[tuple[str, bytes]] = [
            ("too_short", valid_bytes[:3]),
            ("zero_manifest_len", struct.pack(">I", 0) + b"{}"),
            ("truncated_manifest_len", struct.pack(">I", len(valid_bytes) + 10) + b"{}"),
            ("truncated_1_byte", valid_bytes[:-1]),
            ("trailing_extra_byte", valid_bytes + b"\x00"),
        ]

        # Manifest template_blob_len mismatch
        m_wrong_blob = dict(valid_manifest)
        m_wrong_blob["template_blob_len"] = len(valid_blob) + 4
        m_wrong_blob_bytes = json.dumps(m_wrong_blob, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        bad_cases.append(
            (
                "template_blob_len_mismatch",
                struct.pack(">I", len(m_wrong_blob_bytes)) + m_wrong_blob_bytes + valid_blob,
            )
        )

        # template_len != template_width * template_height
        m_wrong_tpl = json.loads(json.dumps(valid_manifest))
        m_wrong_tpl["classes"][0]["template_width"] = 4
        m_wrong_tpl_bytes = json.dumps(m_wrong_tpl, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        bad_cases.append(
            (
                "template_dim_mismatch",
                struct.pack(">I", len(m_wrong_tpl_bytes)) + m_wrong_tpl_bytes + valid_blob,
            )
        )

        # Non-finite float inside template blob (matching lengths, NaN in first float)
        nan_blob = struct.pack(">f", float("nan")) + valid_blob[4:]
        bad_cases.append(
            (
                "nan_template_value",
                valid_bytes[: 4 + valid_manifest_len] + nan_blob,
            )
        )

        # sample_count > 0 paired with empty template (W1B-IR-01)
        m_nonzero_empty = json.loads(json.dumps(valid_manifest))
        m_nonzero_empty["classes"][0]["sample_count"] = 1
        m_nonzero_empty["classes"][0]["template_len"] = 0
        m_nonzero_empty["classes"][0]["template_width"] = 0
        m_nonzero_empty["classes"][0]["template_height"] = 0
        m_nonzero_empty["template_blob_len"] = 0
        m_nonzero_empty_bytes = json.dumps(
            m_nonzero_empty, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        bad_cases.append(
            (
                "sample_count_nonzero_empty_template",
                struct.pack(">I", len(m_nonzero_empty_bytes)) + m_nonzero_empty_bytes,
            )
        )

        # Verify atomic load preserves previous valid detector weights on failure
        detector = BBoxDetectorV101()
        detector.load(valid_path)
        original_version = detector.weights.version
        original_classes = list(detector.weights.classes)

        for name, corrupt_bytes in bad_cases:
            corrupt_path = tmp_path / f"corrupt_{name}.bin"
            corrupt_path.write_bytes(corrupt_bytes)
            with pytest.raises(ValueError):
                detector.load(corrupt_path)
            assert detector.weights.version == original_version
            assert detector.weights.classes == original_classes

            with pytest.raises(ValueError):
                plugin_v101.evaluate(
                    EvaluationInput(
                        model_ref=train_out.produced_model_artifact,
                        evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                        evaluation_config={},
                        evaluation_context={"model_local_path": str(corrupt_path)},
                    )
                )

    def test_v101_weights_decoder_allows_zero_sample_empty_template(
        self,
        tmp_path: Path,
    ) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_1.detector import (
            BBoxDetector as BBoxDetectorV101,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_1.detector import ClassTemplate

        detector = BBoxDetectorV101()
        detector.weights.image_width = 32
        detector.weights.image_height = 32
        detector.weights.classes = [
            ClassTemplate(
                class_label="absent_target",
                mean_intensity=0.5,
                mean_contrast=0.0,
                aspect_ratio=1.0,
                mean_width=8.0,
                mean_height=8.0,
                sample_count=0,
                template=[],
                template_width=0,
                template_height=0,
            )
        ]
        weights_path = tmp_path / "zero_sample_weights.bin"
        detector.save(weights_path)

        restored = BBoxDetectorV101()
        restored.load(weights_path)
        assert len(restored.weights.classes) == 1
        assert restored.weights.classes[0].sample_count == 0
        assert restored.weights.classes[0].template == []

    @pytest.mark.parametrize("bad_value", ["", "   ", None, 123, ["invalid"]])
    def test_v101_path_precedence_rejects_explicit_blank_or_wrong_type_before_load(
        self,
        plugin_v101: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        bad_value: Any,
    ) -> None:
        import importlib

        plugin_v101_mod = importlib.import_module(
            "ai_lifecycle_plugins.secondary_detection_v1_0_1.plugin"
        )

        manifest_path, valid_path, _ = self._train_valid_weights(plugin_v101, tmp_path)

        load_calls = 0

        def spy_load(self: Any, source_path: Path) -> None:
            nonlocal load_calls
            load_calls += 1

        monkeypatch.setattr(plugin_v101_mod.BBoxDetector, "load", spy_load)

        # Case A: explicit blank/wrong-type model_local_path while metadata has valid path
        with pytest.raises(ValueError, match="model_local_path"):
            plugin_v101.evaluate(
                EvaluationInput(
                    model_ref=ArtifactDescriptor(
                        artifact_ref=str(valid_path),
                        metadata={"weights_path": str(valid_path)},
                    ),
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                    evaluation_config={},
                    evaluation_context={"model_local_path": bad_value},
                )
            )
        assert load_calls == 0

        # Case B: model_local_path absent, weights_path explicitly provided as blank/wrong-type
        with pytest.raises(ValueError, match="weights_path"):
            plugin_v101.evaluate(
                EvaluationInput(
                    model_ref=ArtifactDescriptor(
                        artifact_ref=str(valid_path),
                        metadata={"weights_path": bad_value},
                    ),
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                    evaluation_config={},
                    evaluation_context={},
                )
            )
        assert load_calls == 0

    def test_v101_path_precedence_valid_order(
        self,
        plugin_v101: Any,
        tmp_path: Path,
    ) -> None:
        manifest_path, valid_path, _ = self._train_valid_weights(plugin_v101, tmp_path)

        # 1. Explicit model_local_path takes priority over bogus metadata/artifact_ref
        out1 = plugin_v101.evaluate(
            EvaluationInput(
                model_ref=ArtifactDescriptor(
                    artifact_ref=str(tmp_path / "missing_artifact.bin"),
                    metadata={"weights_path": str(tmp_path / "missing_meta.bin")},
                ),
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                evaluation_config={},
                evaluation_context={"model_local_path": str(valid_path)},
            )
        )
        assert out1.metrics["mean_iou"] > 0.0

        # 2. When model_local_path key is absent, weights_path takes priority over artifact_ref
        out2 = plugin_v101.evaluate(
            EvaluationInput(
                model_ref=ArtifactDescriptor(
                    artifact_ref=str(tmp_path / "missing_artifact.bin"),
                    metadata={"weights_path": str(valid_path)},
                ),
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                evaluation_config={},
                evaluation_context={},
            )
        )
        assert out2.metrics == out1.metrics

        # 3. When both keys are absent, artifact_ref is resolved
        out3 = plugin_v101.evaluate(
            EvaluationInput(
                model_ref=ArtifactDescriptor(artifact_ref=str(valid_path), metadata={}),
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                evaluation_config={},
                evaluation_context={},
            )
        )
        assert out3.metrics == out1.metrics

    def test_v101_preprocess_and_train_require_output_target(
        self,
        plugin_v101: Any,
        tmp_path: Path,
    ) -> None:
        manifest_path, _ = setup_synthetic_dataset(tmp_path / "dataset", img_fmt="pgm")

        with pytest.raises(ValueError, match="output_target"):
            plugin_v101.preprocess(
                PreprocessingInput(
                    source_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                    preprocessing_config={"target_width": 32, "target_height": 32},
                    execution_context={},
                )
            )

        with pytest.raises(ValueError, match="output_target"):
            plugin_v101.train(
                TrainingInput(
                    dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                    training_config={"target_width": 32, "target_height": 32},
                    run_context={},
                )
            )

    def test_v100_vs_v101_equivalence_and_v101_determinism(
        self,
        plugin_v101: Any,
        tmp_path: Path,
    ) -> None:
        import uuid
        from datetime import UTC, datetime

        from ai_lifecycle.domain_contract import QualityGateCondition
        from ai_lifecycle.evaluation import (
            QualityGateDecision,
            QualityGateEvaluator,
            QualityGatePolicySnapshot,
            QualityGatePolicyStatus,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_1.detector import (
            BBoxDetector as BBoxDetectorV101,
        )

        plugin_v100 = SecondaryDetectionPlugin()
        manifest_path, _ = setup_synthetic_dataset(tmp_path / "dataset", img_fmt="pgm")

        def run_pipeline(
            plug: Any, run_dir: Path
        ) -> tuple[bytes, str, bytes, str, dict[str, float]]:
            prep_path = run_dir / "prepared.json"
            prep_out = plug.preprocess(
                PreprocessingInput(
                    source_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
                    preprocessing_config={"target_width": 32, "target_height": 32},
                    execution_context={
                        "output_target": {
                            "artifact_ref": "local://prep/data.json",
                            "local_path": str(prep_path),
                        }
                    },
                )
            )
            model_path = run_dir / "weights.bin"
            train_out = plug.train(
                TrainingInput(
                    prepared_data_ref=prep_out.prepared_data_ref,
                    training_config={},
                    run_context={
                        "prepared_data_local_path": str(prep_path),
                        "output_target": {
                            "artifact_ref": "local://models/weights.bin",
                            "local_path": str(model_path),
                        },
                    },
                )
            )
            eval_out = plug.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=prep_out.prepared_data_ref,
                    evaluation_config={},
                    evaluation_context={
                        "model_local_path": str(model_path),
                        "evaluation_data_local_path": str(prep_path),
                    },
                )
            )
            assert prep_out.prepared_data_ref.artifact_hash is not None
            assert train_out.produced_model_artifact.artifact_hash is not None
            return (
                prep_path.read_bytes(),
                prep_out.prepared_data_ref.artifact_hash,
                model_path.read_bytes(),
                train_out.produced_model_artifact.artifact_hash,
                dict(eval_out.metrics),
            )

        prep_100, _, w_100, hash_100, metrics_100 = run_pipeline(plugin_v100, tmp_path / "run_100")
        prep_a, prep_hash_a, w_a, hash_a, metrics_a = run_pipeline(
            plugin_v101, tmp_path / "run_101a"
        )
        prep_b, prep_hash_b, w_b, hash_b, metrics_b = run_pipeline(
            plugin_v101, tmp_path / "run_101b"
        )

        # 1. Cross-version weights manifest includes version="1.0.1" so bytes & hash differ
        assert w_100 != w_a
        assert hash_100 != hash_a
        assert b'"version":"1.0.1"' in w_a

        # 2. Cross-version predictions, metrics, and Quality Gate decisions are identical
        from ai_lifecycle_plugins.secondary_detection.detector import (
            BBoxDetector as BBoxDetectorV100,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_1.image_io import (
            read_pgm as read_pgm_101,
        )

        assert metrics_a == metrics_100
        det_100 = BBoxDetectorV100()
        det_100.load(tmp_path / "run_100" / "weights.bin")
        det_101 = BBoxDetectorV101()
        det_101.load(tmp_path / "run_101a" / "weights.bin")
        sample_img_bytes = (tmp_path / "dataset" / "images" / "sample_00.pgm").read_bytes()
        img_101 = read_pgm_101(sample_img_bytes)
        preds_100 = [
            (b.x_min, b.y_min, b.x_max, b.y_max, b.class_label, b.score)
            for b in det_100.predict(img_101)  # type: ignore[arg-type]
        ]
        preds_101 = [
            (b.x_min, b.y_min, b.x_max, b.y_max, b.class_label, b.score)
            for b in det_101.predict(img_101)
        ]
        assert preds_101 == preds_100

        # 1.0.1 decoder remains compatible with valid 1.0.0 serialized weights
        compat_det = BBoxDetectorV101()
        compat_det.load(tmp_path / "run_100" / "weights.bin")
        assert compat_det.weights.version == "1.0.0"

        now = datetime.now(UTC)
        actor_id = uuid.uuid4()
        spec_100 = plugin_v100.get_policy()
        spec_101 = plugin_v101.get_policy()
        snap_100 = QualityGatePolicySnapshot(
            id=uuid.uuid4(),
            policy_key=spec_100.policy_id,
            version=spec_100.version,
            conditions=spec_100.conditions,
            combination_rule=spec_100.combination_rule,
            status=QualityGatePolicyStatus.ACTIVE,
            created_at=now,
            created_by=actor_id,
        )
        snap_101 = QualityGatePolicySnapshot(
            id=uuid.uuid4(),
            policy_key=spec_101.policy_id,
            version=spec_101.version,
            conditions=spec_101.conditions,
            combination_rule=spec_101.combination_rule,
            status=QualityGatePolicyStatus.ACTIVE,
            created_at=now,
            created_by=actor_id,
        )
        dec_100, _ = QualityGateEvaluator.evaluate(metrics_100, snap_100)
        dec_101, _ = QualityGateEvaluator.evaluate(metrics_a, snap_101)
        assert dec_100 == dec_101

        pass_snap = QualityGatePolicySnapshot(
            id=uuid.uuid4(),
            policy_key="permissive-gate",
            version="1.0.0",
            conditions=(
                QualityGateCondition(
                    metric="mean_iou",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.0,
                ),
            ),
            combination_rule=CombinationRule.ALL,
            status=QualityGatePolicyStatus.ACTIVE,
            created_at=now,
            created_by=actor_id,
        )
        assert (
            QualityGateEvaluator.evaluate(metrics_100, pass_snap)[0]
            == QualityGateEvaluator.evaluate(metrics_a, pass_snap)[0]
            == QualityGateDecision.PASS
        )

        strict_snap = QualityGatePolicySnapshot(
            id=uuid.uuid4(),
            policy_key="strict-gate",
            version="1.0.0",
            conditions=(
                QualityGateCondition(
                    metric="mean_iou",
                    operator=ComparisonOperator.GREATER_THAN,
                    threshold=1.0,
                ),
            ),
            combination_rule=CombinationRule.ALL,
            status=QualityGatePolicyStatus.ACTIVE,
            created_at=now,
            created_by=actor_id,
        )
        assert (
            QualityGateEvaluator.evaluate(metrics_100, strict_snap)[0]
            == QualityGateEvaluator.evaluate(metrics_a, strict_snap)[0]
            == QualityGateDecision.FAIL
        )

        # 3. Intra-1.0.1 byte-for-byte & SHA-256 determinism across repeated runs
        assert prep_a == prep_b == prep_100
        assert prep_hash_a == prep_hash_b
        assert w_a == w_b
        assert hash_a == hash_b
        assert metrics_a == metrics_b

    def test_v100_immutability_and_v101_hash_coverage_and_ast(self, tmp_path: Path) -> None:
        import ast
        import shutil

        from ai_lifecycle.plugin_management.artifact_integrity import (
            LocalPluginArtifactHasher,
            compute_path_sha256,
        )

        hasher = LocalPluginArtifactHasher()
        hash_100 = hasher.hash_reference("python://ai_lifecycle_plugins.secondary_detection:plugin")
        assert hash_100 == "sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1"

        hash_101 = hasher.hash_reference(
            "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
        )
        assert hash_101.startswith("sha256:") and len(hash_101) == 71
        assert hash_101 != hash_100

        pkg_dir = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "ai_lifecycle_plugins"
            / "secondary_detection_v1_0_1"
        )
        py_files = sorted(pkg_dir.glob("*.py"))
        assert {p.name for p in py_files} == {
            "__init__.py",
            "boxes.py",
            "detector.py",
            "image_io.py",
            "plugin.py",
        }

        # Self-contained AST check: zero imports from 1.0.0 or sibling plugins
        for py_file in py_files:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert not alias.name.startswith("ai_lifecycle_plugins")
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    assert not node.module.startswith("ai_lifecycle_plugins")

        # Tamper-sensitivity check over every single file in 1.0.1 package
        baseline_copy = tmp_path / "pkg_copy"
        shutil.copytree(pkg_dir, baseline_copy, ignore=shutil.ignore_patterns("__pycache__"))
        clean_hash = compute_path_sha256(baseline_copy)
        for py_name in ("__init__.py", "boxes.py", "detector.py", "image_io.py", "plugin.py"):
            tamper_copy = tmp_path / f"tamper_{py_name}"
            shutil.copytree(
                baseline_copy, tamper_copy, ignore=shutil.ignore_patterns("__pycache__")
            )
            target = tamper_copy / py_name
            target.write_text(
                target.read_text(encoding="utf-8") + "\n# tamper-marker\n",
                encoding="utf-8",
            )
            assert compute_path_sha256(tamper_copy) != clean_hash


# ---------------------------------------------------------------------------
# W2-B Hardened Release: secondary_detection_v1_0_2 (PLG-02, 03, 05, 06)
# ---------------------------------------------------------------------------


def _craft_png_v102(chunks: list[tuple[bytes, bytes]], *, trailing: bytes = b"") -> bytes:
    import struct
    import zlib

    out = bytearray(b"\x89PNG\r\n\x1a\n")
    for ctype, cdata in chunks:
        crc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
        out.extend(struct.pack(">I", len(cdata)))
        out.extend(ctype)
        out.extend(cdata)
        out.extend(struct.pack(">I", crc))
    out.extend(trailing)
    return bytes(out)


def _make_v102_dataset(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    img_dir = root / "images"
    img_dir.mkdir(exist_ok=True)

    header = b"P5\n32 32\n255\n"
    r1 = bytearray([20] * 1024)
    for y in range(4, 16):
        for x in range(4, 16):
            r1[y * 32 + x] = 220
    (img_dir / "img_0.pgm").write_bytes(header + bytes(r1))

    r2 = bytearray([20] * 1024)
    for y in range(8, 24):
        for x in range(8, 24):
            r2[y * 32 + x] = 220
    (img_dir / "img_1.pgm").write_bytes(header + bytes(r2))

    manifest = {
        "schema": "secondary-detection-v1",
        "classes": ["target"],
        "samples": [
            {
                "sample_id": "s-0",
                "image_ref": "images/img_0.pgm",
                "boxes": [
                    {"x_min": 4, "y_min": 4, "x_max": 16, "y_max": 16, "class_label": "target"}
                ],
            },
            {
                "sample_id": "s-1",
                "image_ref": "images/img_1.pgm",
                "boxes": [
                    {"x_min": 8, "y_min": 8, "x_max": 24, "y_max": 24, "class_label": "target"}
                ],
            },
        ],
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path


class TestSecondaryDetectionPluginV102:
    """Comprehensive unit tests for W2-B hardened secondary_detection_v1_0_2 (1.0.2)."""

    def test_metadata_policy_entrypoint_and_dead_code_removed(self) -> None:
        import importlib

        boxes_mod = importlib.import_module("ai_lifecycle_plugins.secondary_detection_v1_0_2.boxes")
        detector_mod = importlib.import_module(
            "ai_lifecycle_plugins.secondary_detection_v1_0_2.detector"
        )
        plugin_mod = importlib.import_module(
            "ai_lifecycle_plugins.secondary_detection_v1_0_2.plugin"
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import (
            SecondaryDetectionPluginV102,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import (
            plugin as ep_plugin,
        )

        assert isinstance(ep_plugin, SecondaryDetectionPluginV102)
        assert ep_plugin.metadata.plugin_id == "secondary-bbox-detector"
        assert ep_plugin.metadata.version == "1.0.2"
        assert ep_plugin.metadata.domain_type == "object_detection_2d"

        policy = ep_plugin.get_policy()
        assert policy.policy_id == "secondary-detection-default-gate"
        assert policy.version == "1.0.2"
        assert {c.metric: c.threshold for c in policy.conditions} == {
            "mean_iou": 0.65,
            "detection_f1": 0.75,
        }

        # PLG-06 / W2B-DR-02: dead code & unsafe _resolve_local_path removed
        assert not hasattr(detector_mod, "_build_template")
        assert not hasattr(boxes_mod, "_MATH_PI")
        assert not hasattr(plugin_mod, "_resolve_local_path")

    @pytest.mark.parametrize(
        "payload",
        [
            b"{invalid json",
            b"\xff\xfe\xfd",
            b"[]",
            b"42",
            b"null",
            b'"str"',
            b'{"classes": ["target"], "samples": [{"image_ref": "images/img_0.pgm", "x": NaN}]}',
            json.dumps({"classes": ["target"], "samples": []}).encode("utf-8"),
            json.dumps({"classes": [], "samples": []}).encode("utf-8"),
            json.dumps(
                {
                    "classes": [],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "image_ref": "images/img_0.pgm",
                            "boxes": [{"x_min": 0, "y_min": 0, "x_max": 4, "y_max": 4}],
                        }
                    ],
                }
            ).encode("utf-8"),
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "image_ref": "images/img_0.pgm",
                            "boxes": [{"x_min": 0, "y_min": 0, "x_max": 4, "y_max": 4}],
                        }
                    ],
                }
            ).encode("utf-8"),
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [{"sample_id": "s0", "image_ref": "images/img_0.pgm", "boxes": []}],
                }
            ).encode("utf-8"),
            json.dumps({"classes": ["target", "target"], "samples": []}).encode("utf-8"),
            json.dumps({"classes": ["", 123], "samples": []}).encode("utf-8"),
            json.dumps({"classes": ["target"], "samples": 99}).encode("utf-8"),
            json.dumps({"classes": ["target"], "samples": ["not-dict"]}).encode("utf-8"),
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {"sample_id": "s0", "image_ref": 123, "boxes": []},
                    ],
                }
            ).encode("utf-8"),
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "image_ref": "images/img_0.pgm",
                            "boxes": [
                                {
                                    "x_min": False,
                                    "y_min": 0,
                                    "x_max": True,
                                    "y_max": 4,
                                    "class_label": "target",
                                }
                            ],
                        }
                    ],
                }
            ).encode("utf-8"),
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {"sample_id": "s0", "image_ref": "images/img_0.pgm", "boxes": "bad"}
                    ],
                }
            ).encode("utf-8"),
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {"sample_id": "s0", "image_ref": "images/img_0.pgm", "boxes": ["bad"]}
                    ],
                }
            ).encode("utf-8"),
        ],
    )
    def test_plg02_validate_empty_and_malformed_manifests_never_raise(
        self, tmp_path: Path, payload: bytes
    ) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import SecondaryDetectionPluginV102

        ds_dir = tmp_path / "ds"
        (ds_dir / "images").mkdir(parents=True)
        (ds_dir / "images" / "img_0.pgm").write_bytes(b"P5\n8 8\n255\n" + b"\x40" * 64)
        manifest_path = ds_dir / "manifest.json"
        manifest_path.write_bytes(payload)

        out = SecondaryDetectionPluginV102().validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)))
        )
        assert out.valid is False
        assert len(out.violations) >= 1

    def test_plg02_background_image_allowed_alongside_annotated_image(self, tmp_path: Path) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import SecondaryDetectionPluginV102

        ds_dir = tmp_path / "ds_bg"
        (ds_dir / "images").mkdir(parents=True)
        (ds_dir / "images" / "img_0.pgm").write_bytes(b"P5\n16 16\n255\n" + b"\x40" * 256)
        (ds_dir / "images" / "bg.pgm").write_bytes(b"P5\n16 16\n255\n" + b"\x10" * 256)
        manifest_path = ds_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "image_ref": "images/img_0.pgm",
                            "boxes": [
                                {
                                    "x_min": 2,
                                    "y_min": 2,
                                    "x_max": 10,
                                    "y_max": 10,
                                    "class_label": "target",
                                }
                            ],
                        },
                        {"sample_id": "bg", "image_ref": "images/bg.pgm", "boxes": []},
                    ],
                }
            ),
            encoding="utf-8",
        )
        out = SecondaryDetectionPluginV102().validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)))
        )
        assert out.valid is True
        assert out.violations == ()

    @pytest.mark.parametrize(
        "bad_ref",
        [
            "/etc/passwd",
            "C:\\Windows\\win.ini",
            "C:rel.pgm",
            "../secret.pgm",
            "images\\img_0.pgm",
            "file:///tmp/a.pgm",
            "local://img_0.pgm",
            "images/./img_0.pgm",
            "images/img_0.pgm\x00.png",
        ],
    )
    def test_plg02_confinement_rejected_across_all_4_methods_and_no_artifact_root_escape(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_ref: str
    ) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import SecondaryDetectionPluginV102

        plug = SecondaryDetectionPluginV102()
        good_manifest = _make_v102_dataset(tmp_path / "good")
        model_path = tmp_path / "model.bin"
        plug.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(good_manifest)),
                training_config={"target_width": 32, "target_height": 32},
                run_context={
                    "output_target": {
                        "artifact_ref": "local://models/m.bin",
                        "local_path": str(model_path),
                    }
                },
            )
        )

        # Even if ARTIFACT_ROOT points at secret directory, image_ref cannot escape manifest dir
        secret_dir = tmp_path / "secret_root"
        secret_dir.mkdir()
        (secret_dir / "img_0.pgm").write_bytes(b"P5\n8 8\n255\n" + b"\x44" * 64)
        (tmp_path / "secret.pgm").write_bytes(b"P5\n8 8\n255\n" + b"\x44" * 64)
        monkeypatch.setenv("ARTIFACT_ROOT", str(secret_dir))

        bad_dir = tmp_path / "bad_ds"
        bad_dir.mkdir()
        bad_manifest = bad_dir / "manifest.json"
        bad_manifest.write_text(
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "image_ref": bad_ref,
                            "boxes": [
                                {
                                    "x_min": 0,
                                    "y_min": 0,
                                    "x_max": 4,
                                    "y_max": 4,
                                    "class_label": "target",
                                }
                            ],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        assert (
            plug.validate(
                ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)))
            ).valid
            is False
        )
        with pytest.raises(ValueError):
            plug.preprocess(
                PreprocessingInput(
                    source_data_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)),
                    execution_context={
                        "output_target": {
                            "artifact_ref": "local://p.json",
                            "local_path": str(tmp_path / "p.json"),
                        }
                    },
                )
            )
        with pytest.raises(ValueError):
            plug.train(
                TrainingInput(
                    dataset_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)),
                    run_context={
                        "output_target": {
                            "artifact_ref": "local://m2.bin",
                            "local_path": str(tmp_path / "m2.bin"),
                        }
                    },
                )
            )
        with pytest.raises(ValueError):
            plug.evaluate(
                EvaluationInput(
                    model_ref=ArtifactDescriptor(artifact_ref=str(model_path)),
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)),
                    evaluation_context={"model_local_path": str(model_path)},
                )
            )

    def test_plg02_direct_lstat_forbids_path_is_symlink_junction_and_is_dir(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import os
        import stat
        from types import SimpleNamespace

        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import SecondaryDetectionPluginV102

        def _forbid(*_args: Any, **_kwargs: Any) -> Any:
            raise AssertionError("Path.is_symlink / is_junction / is_dir must never be called")

        monkeypatch.setattr(Path, "is_symlink", _forbid)
        if hasattr(Path, "is_junction"):
            monkeypatch.setattr(Path, "is_junction", _forbid)
        monkeypatch.setattr(Path, "is_dir", _forbid)

        plug = SecondaryDetectionPluginV102()
        ds = _make_v102_dataset(tmp_path / "ds")
        model_dir = tmp_path / "model_dir"
        model_dir.mkdir()

        # Full validate -> train (into existing dir -> weights.bin) -> evaluate (from dir)
        assert plug.validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(ds)))
        ).valid
        train_out = plug.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(ds)),
                training_config={"target_width": 32, "target_height": 32},
                run_context={
                    "input_local_path": None,
                    "output_target": {
                        "artifact_ref": "local://models/dir",
                        "local_path": str(model_dir),
                    },
                },
            )
        )
        assert (model_dir / "weights.bin").is_file()
        eval_out = plug.evaluate(
            EvaluationInput(
                model_ref=train_out.produced_model_artifact,
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(ds)),
                evaluation_context={
                    "model_local_path": str(model_dir),
                    "evaluation_data_local_path": None,
                },
            )
        )
        assert eval_out.metrics["mean_iou"] >= 0.0

        # Inject symlink / junction / PermissionError on leaf & weights.bin
        real_lstat = os.lstat
        weights_bin = (model_dir / "weights.bin").resolve()

        def _fake_lstat(p: Any) -> Any:
            rp = Path(p)
            if rp == weights_bin or rp.resolve(strict=False) == weights_bin:
                return SimpleNamespace(
                    st_mode=stat.S_IFLNK | 0o777,
                    st_size=10,
                    st_mtime_ns=1,
                    st_ino=1,
                    st_dev=1,
                    st_reparse_tag=0xA000000C,
                )
            return real_lstat(p)

        monkeypatch.setattr(os, "lstat", _fake_lstat)
        with pytest.raises(ValueError, match="symlink or junction"):
            plug.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(ds)),
                    evaluation_context={"model_local_path": str(model_dir)},
                )
            )
        # Also verify train() rejects writing to <dir>/weights.bin when weights.bin is a symlink
        with pytest.raises(ValueError, match="symlink or junction"):
            plug.train(
                TrainingInput(
                    dataset_ref=ArtifactDescriptor(artifact_ref=str(ds)),
                    training_config={"target_width": 32, "target_height": 32},
                    run_context={
                        "output_target": {
                            "artifact_ref": "local://models/dir",
                            "local_path": str(model_dir),
                        }
                    },
                )
            )

    @pytest.mark.parametrize(
        "fault_kind",
        ["symlink_mode", "reparse_symlink", "reparse_junction", "permission_error", "oversized"],
    )
    @pytest.mark.parametrize("target_slot", ["root", "dir", "leaf", "manifest", "model"])
    def test_plg02_lstat_fault_injection_matrix(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        fault_kind: str,
        target_slot: str,
    ) -> None:
        import os
        import stat as stat_mod
        from types import SimpleNamespace

        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import SecondaryDetectionPluginV102

        if fault_kind == "oversized" and target_slot in ("root", "dir"):
            return

        plug = SecondaryDetectionPluginV102()
        ds_dir = tmp_path / "ds"
        manifest = _make_v102_dataset(ds_dir)
        model_path = tmp_path / "model.bin"
        train_out = plug.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest)),
                training_config={"target_width": 32, "target_height": 32},
                run_context={
                    "output_target": {
                        "artifact_ref": "local://models/m.bin",
                        "local_path": str(model_path),
                    }
                },
            )
        )

        slot_map = {
            "root": ds_dir,
            "dir": (ds_dir / "images").resolve(),
            "leaf": (ds_dir / "images" / "img_0.pgm").resolve(),
            "manifest": manifest,
            "model": model_path,
        }
        target_str = str(slot_map[target_slot])
        real_lstat = os.lstat

        def _fake_lstat(p: Any, *args: Any, **kwargs: Any) -> Any:
            if str(Path(p)) == target_str:
                if fault_kind == "permission_error":
                    raise PermissionError("denied")
                base = real_lstat(p, *args, **kwargs)
                return SimpleNamespace(
                    st_mode=(
                        stat_mod.S_IFLNK | 0o777 if fault_kind == "symlink_mode" else base.st_mode
                    ),
                    st_size=200 * 1024 * 1024 if fault_kind == "oversized" else base.st_size,
                    st_mtime_ns=base.st_mtime_ns,
                    st_ino=base.st_ino,
                    st_dev=base.st_dev,
                    st_reparse_tag=(
                        0xA000000C
                        if fault_kind == "reparse_symlink"
                        else 0xA0000003
                        if fault_kind == "reparse_junction"
                        else getattr(base, "st_reparse_tag", 0)
                    ),
                )
            return real_lstat(p, *args, **kwargs)

        monkeypatch.setattr(os, "lstat", _fake_lstat)

        if target_slot == "model":
            with pytest.raises((ValueError, PermissionError)):
                plug.evaluate(
                    EvaluationInput(
                        model_ref=train_out.produced_model_artifact,
                        evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest)),
                        evaluation_context={"model_local_path": str(model_path)},
                    )
                )
        else:
            val_out = plug.validate(
                ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest)))
            )
            assert val_out.valid is False
            assert len(val_out.violations) >= 1
            with pytest.raises((ValueError, PermissionError)):
                plug.preprocess(
                    PreprocessingInput(
                        source_data_ref=ArtifactDescriptor(artifact_ref=str(manifest)),
                        execution_context={
                            "output_target": {
                                "artifact_ref": "local://prep/p.json",
                                "local_path": str(tmp_path / "prep.json"),
                            }
                        },
                    )
                )

    def test_plg02_atomic_write_part_collision_cleanup_and_concurrent_fstat(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import importlib
        import os
        from types import SimpleNamespace

        det_mod = importlib.import_module(
            "ai_lifecycle_plugins.secondary_detection_v1_0_2.detector"
        )

        # 1. Pre-existing unowned .part file fails without deleting sentinel
        dest = tmp_path / "weights.bin"
        part = tmp_path / "weights.bin.part"
        part.write_bytes(b"unowned-sentinel")
        with pytest.raises(ValueError, match="already exists"):
            det_mod._write_atomic_bytes(dest, b"payload", "Detector weights")
        assert part.read_bytes() == b"unowned-sentinel"
        part.unlink()

        # 2. Owned .part cleaned up when os.replace raises OSError
        def _boom_replace(_src: Any, _dst: Any) -> None:
            raise OSError("disk full")

        monkeypatch.setattr(os, "replace", _boom_replace)
        with pytest.raises(OSError, match="disk full"):
            det_mod._write_atomic_bytes(dest, b"payload", "Detector weights")
        assert not part.exists()
        monkeypatch.undo()

        # 3. Directory final target rejected by _write_atomic_bytes
        dir_dest = tmp_path / "dir_target"
        dir_dest.mkdir()
        with pytest.raises(ValueError, match="regular file"):
            det_mod._write_atomic_bytes(dir_dest, b"payload", "Detector weights")

        # 4. Concurrent os.fstat identity mismatch rejected in _read_bounded_regular_file
        reg_file = tmp_path / "reg.bin"
        reg_file.write_bytes(b"hello")
        real_fstat = os.fstat
        monkeypatch.setattr(
            os,
            "fstat",
            lambda fd: SimpleNamespace(
                st_mode=real_fstat(fd).st_mode,
                st_size=real_fstat(fd).st_size,
                st_mtime_ns=real_fstat(fd).st_mtime_ns + 999,
                st_ino=real_fstat(fd).st_ino,
                st_dev=real_fstat(fd).st_dev,
            ),
        )
        with pytest.raises(ValueError, match="changed concurrently"):
            det_mod._read_bounded_regular_file(reg_file, 1024, "Detector weights")

    def test_plg03_pgm_5000_comments_maxval_scaling_and_exact_raster(self) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.image_io import read_pgm

        # 5,000 consecutive comment lines without RecursionError
        comments = b"# comment\n" * 5000
        img = read_pgm(b"P5\n" + comments + b"4 4\n255\n" + b"\x80" * 16)
        assert (img.width, img.height, img.channels) == (4, 4, 1)

        # maxval=15 scaling: 0 -> 0, 8 -> 136, 15 -> 255
        scaled = read_pgm(b"P5\n3 1\n15\n" + bytes([0, 8, 15]))
        assert list(scaled.pixels) == [0, 136, 255]

        # pixel > maxval, truncated raster, trailing garbage, bad separator all rejected
        with pytest.raises(ValueError, match="exceeds maxval"):
            read_pgm(b"P5\n2 1\n15\n" + bytes([0, 16]))
        with pytest.raises(ValueError, match="raster length mismatch"):
            read_pgm(b"P5\n2 2\n255\n" + b"\x10" * 3)
        with pytest.raises(ValueError, match="raster length mismatch"):
            read_pgm(b"P5\n2 2\n255\n" + b"\x10" * 5)
        with pytest.raises(ValueError, match="whitespace"):
            read_pgm(b"P5\n2 2\n255#c\n" + b"\x10" * 4)

    def test_plg03_png_zero_dim_zip_bomb_and_strict_chunks(self) -> None:
        import struct
        import time
        import zlib

        from ai_lifecycle_plugins.secondary_detection_v1_0_2.image_io import read_png

        # 0x0, 0x8, 8x0 raise ValueError (zero ZeroDivisionError)
        for w, h in ((0, 0), (0, 8), (8, 0)):
            ihdr = struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)
            with pytest.raises(ValueError, match="positive"):
                read_png(_craft_png_v102([(b"IHDR", ihdr), (b"IEND", b"")]))

        # Bad compression / filter_method
        bad_comp = struct.pack(">IIBBBBB", 4, 4, 8, 0, 1, 0, 0)
        with pytest.raises(ValueError, match="compression"):
            read_png(_craft_png_v102([(b"IHDR", bad_comp), (b"IEND", b"")]))
        bad_filt = struct.pack(">IIBBBBB", 4, 4, 8, 0, 0, 1, 0)
        with pytest.raises(ValueError, match="filter method"):
            read_png(_craft_png_v102([(b"IHDR", bad_filt), (b"IEND", b"")]))

        # Huge IHDR 50000x50000 rejected before IDAT
        huge = struct.pack(">IIBBBBB", 50000, 50000, 8, 0, 0, 0, 0)
        with pytest.raises(ValueError):
            read_png(_craft_png_v102([(b"IHDR", huge), (b"IEND", b"")]))

        # Flush-free zip bomb (8x8 IHDR + 10 MiB compressed zeros, single & split IDAT)
        ihdr_8 = struct.pack(">IIBBBBB", 8, 8, 8, 0, 0, 0, 0)
        bomb = zlib.compress(b"\x00" * (10 * 1024 * 1024), level=9)
        t0 = time.perf_counter()
        with pytest.raises(ValueError, match="exceeds expected size"):
            read_png(_craft_png_v102([(b"IHDR", ihdr_8), (b"IDAT", bomb), (b"IEND", b"")]))
        mid = len(bomb) // 2
        with pytest.raises(ValueError, match="exceeds expected size"):
            read_png(
                _craft_png_v102(
                    [
                        (b"IHDR", ihdr_8),
                        (b"IDAT", bomb[:mid]),
                        (b"IDAT", bomb[mid:]),
                        (b"IEND", b""),
                    ]
                )
            )
        assert (time.perf_counter() - t0) < 0.5

        # Corrupt zlib translates to ValueError (not raw zlib.error)
        with pytest.raises(ValueError, match="zlib"):
            read_png(
                _craft_png_v102([(b"IHDR", ihdr_8), (b"IDAT", b"\x78\x9c\xff\xff"), (b"IEND", b"")])
            )

        # Duplicate IHDR, non-empty IEND, trailing after IEND, missing IEND, truncated zlib
        valid_zlib = zlib.compress(b"".join(b"\x00" + b"\x20" * 8 for _ in range(8)))
        with pytest.raises(ValueError, match="duplicate IHDR"):
            read_png(
                _craft_png_v102(
                    [(b"IHDR", ihdr_8), (b"IHDR", ihdr_8), (b"IDAT", valid_zlib), (b"IEND", b"")]
                )
            )
        with pytest.raises(ValueError, match="IEND"):
            read_png(_craft_png_v102([(b"IHDR", ihdr_8), (b"IDAT", valid_zlib), (b"IEND", b"1")]))
        with pytest.raises(ValueError, match="trailing"):
            read_png(
                _craft_png_v102(
                    [(b"IHDR", ihdr_8), (b"IDAT", valid_zlib), (b"IEND", b"")], trailing=b"x"
                )
            )
        with pytest.raises(ValueError, match="missing IEND"):
            read_png(_craft_png_v102([(b"IHDR", ihdr_8), (b"IDAT", valid_zlib)]))
        with pytest.raises(ValueError, match="incomplete|truncated"):
            read_png(
                _craft_png_v102([(b"IHDR", ihdr_8), (b"IDAT", valid_zlib[:-4]), (b"IEND", b"")])
            )
        with pytest.raises(ValueError, match="after end of zlib stream"):
            read_png(
                _craft_png_v102(
                    [
                        (b"IHDR", ihdr_8),
                        (b"IDAT", valid_zlib),
                        (b"IDAT", b"\x00"),
                        (b"IEND", b""),
                    ]
                )
            )
        with pytest.raises(ValueError, match="trailing bytes after zlib stream"):
            read_png(
                _craft_png_v102(
                    [(b"IHDR", ihdr_8), (b"IDAT", valid_zlib + b"EXTRA"), (b"IEND", b"")]
                )
            )

    def test_plg03_detector_load_and_fit_hardening_with_atomic_rollback(
        self, tmp_path: Path
    ) -> None:
        import struct

        from ai_lifecycle_plugins.secondary_detection_v1_0_2.boxes import BoundingBox as BBox102
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.detector import (
            BBoxDetector as Det102,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.detector import (
            ClassTemplate as CT102,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.image_io import ImageBuffer as Img102

        det = Det102()
        with pytest.raises(ValueError, match="non-empty"):
            det.fit([], [], 32, 32)
        with pytest.raises(ValueError, match="at least one bounding-box"):
            det.fit([Img102(8, 8, 1, b"\x10" * 64)], [[]], 8, 8)

        # Fit valid detector and save baseline
        img = Img102(16, 16, 1, b"\x10" * 256)
        det.fit([img], [[BBox102(2, 2, 10, 10, "target")]], 16, 16)
        good_path = tmp_path / "good.bin"
        det.save(good_path)
        good_payload = good_path.read_bytes()
        prior_weights = det.weights

        # W1B-IR-01 compatibility: sample_count == 0 with empty template loads cleanly
        z_det = Det102()
        z_det.weights.image_width = 16
        z_det.weights.image_height = 16
        z_det.weights.classes = [
            CT102(
                class_label="empty_cls",
                mean_intensity=0.5,
                mean_contrast=0.0,
                aspect_ratio=1.0,
                mean_width=4.0,
                mean_height=4.0,
                sample_count=0,
            )
        ]
        z_path = tmp_path / "zero_sample.bin"
        z_det.save(z_path)
        loader = Det102()
        loader.load(z_path)
        assert loader.weights.classes[0].sample_count == 0
        assert loader.weights.classes[0].template == []

        # Helper to craft mutated manifest payloads
        hdr_len = struct.unpack_from(">I", good_payload, 0)[0]
        base_manifest = json.loads(good_payload[4 : 4 + hdr_len].decode("utf-8"))
        base_blob = good_payload[4 + hdr_len :]

        def _write_mutated(
            name: str, mutate_fn: Any, *, blob_override: bytes | None = None
        ) -> Path:
            m = json.loads(json.dumps(base_manifest))
            mutate_fn(m)
            blob = base_blob if blob_override is None else blob_override
            mb = json.dumps(m).encode("utf-8")
            p = tmp_path / f"{name}.bin"
            p.write_bytes(struct.pack(">I", len(mb)) + mb + blob)
            return p

        bad_cases = [
            _write_mutated("dim_huge", lambda m: m.update({"image_width": 99999})),
            _write_mutated("dim_zero_pos", lambda m: m.update({"image_width": 0})),
            _write_mutated("score_oob", lambda m: m.update({"score_threshold": 1.5})),
            _write_mutated("nms_oob", lambda m: m.update({"nms_iou_threshold": -0.1})),
            _write_mutated(
                "intensity_oob",
                lambda m: m["classes"][0].update({"mean_intensity": 1.2}),
            ),
            _write_mutated(
                "contrast_oob",
                lambda m: m["classes"][0].update({"mean_contrast": -1.5}),
            ),
            _write_mutated(
                "neg_width",
                lambda m: m["classes"][0].update({"mean_width": 0.0}),
            ),
            _write_mutated(
                "neg_aspect",
                lambda m: m["classes"][0].update({"aspect_ratio": -1.0}),
            ),
            _write_mutated(
                "blank_cls",
                lambda m: m["classes"][0].update({"class_label": "   "}),
            ),
            _write_mutated(
                "dup_cls",
                lambda m: (
                    m["classes"].append(dict(m["classes"][0])),
                    m.update({"template_blob_len": len(base_blob) * 2}),
                ),
                blob_override=base_blob * 2,
            ),
            _write_mutated(
                "zero_sample_nonempty_tpl",
                lambda m: m["classes"][0].update({"sample_count": 0}),
            ),
            _write_mutated(
                "pos_sample_empty_tpl",
                lambda m: (
                    m["classes"][0].update(
                        {"template_len": 0, "template_width": 0, "template_height": 0}
                    ),
                    m.update({"template_blob_len": 0}),
                ),
                blob_override=b"",
            ),
            _write_mutated(
                "trailing",
                lambda _m: None,
                blob_override=base_blob + b"\x00",
            ),
        ]

        for bad_path in bad_cases:
            with pytest.raises(ValueError):
                det.load(bad_path)
            assert det.weights is prior_weights

    def test_plg03_integral_image_equivalence_and_256x256_performance(self) -> None:
        import time

        from ai_lifecycle_plugins.secondary_detection_v1_0_1.boxes import BoundingBox as BBox101
        from ai_lifecycle_plugins.secondary_detection_v1_0_1.detector import (
            BBoxDetector as Det101,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_1.image_io import ImageBuffer as Img101
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.boxes import BoundingBox as BBox102
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.detector import (
            BBoxDetector as Det102,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.image_io import ImageBuffer as Img102

        # 1. Exact numerical equivalence vs 1.0.1 on BOTH grayscale and RGB (<= 1e-12)
        gray_px = bytes((x * 7 + y * 13) & 0xFF for y in range(32) for x in range(32))
        rgb_px = bytes(
            ((x * 11 + y * 5 + c * 47) & 0xFF)
            for y in range(32)
            for x in range(32)
            for c in range(3)
        )
        for ch, px in ((1, gray_px), (3, rgb_px)):
            d101 = Det101()
            d102 = Det102()
            d101.fit([Img101(32, 32, ch, px)], [[BBox101(4, 4, 16, 16, "obj")]], 32, 32)
            d102.fit([Img102(32, 32, ch, px)], [[BBox102(4, 4, 16, 16, "obj")]], 32, 32)
            preds_101 = d101.predict(Img101(32, 32, ch, px))
            preds_102 = d102.predict(Img102(32, 32, ch, px))
            assert len(preds_101) == len(preds_102)
            for b1, b2 in zip(preds_101, preds_102, strict=True):
                assert (b1.x_min, b1.y_min, b1.x_max, b1.y_max, b1.class_label) == (
                    b2.x_min,
                    b2.y_min,
                    b2.x_max,
                    b2.y_max,
                    b2.class_label,
                )
                assert abs(b1.score - b2.score) <= 1e-12

        # 2. 256x256 performance bound (< 1.0 s)
        big_px = bytearray([25] * (256 * 256))
        for y in range(40, 56):
            for x in range(60, 76):
                big_px[y * 256 + x] = 230
        big_img = Img102(256, 256, 1, bytes(big_px))
        d_big = Det102()
        d_big.fit([big_img], [[BBox102(60, 40, 76, 56, "target")]], 256, 256)
        t0 = time.perf_counter()
        big_preds = d_big.predict(big_img)
        elapsed = time.perf_counter() - t0
        assert elapsed < 1.0
        assert len(big_preds) >= 1

    def test_plg05_plg06_extensionless_target_per_class_nms_and_strict_metrics(
        self, tmp_path: Path
    ) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import SecondaryDetectionPluginV102
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.boxes import (
            BoundingBox as BBox102,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.boxes import (
            compute_detection_metrics as metrics_102,
        )
        from ai_lifecycle_plugins.secondary_detection_v1_0_2.boxes import (
            nms as nms_102,
        )

        # PLG-05a: extensionless non-existent path written as regular file (not dir/weights.bin)
        plug = SecondaryDetectionPluginV102()
        ds = _make_v102_dataset(tmp_path / "ds")
        extless = tmp_path / "staging" / "model_file"
        train_out = plug.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(ds)),
                training_config={"target_width": 32, "target_height": 32},
                run_context={
                    "output_target": {
                        "artifact_ref": "local://models/model_file",
                        "local_path": str(extless),
                    }
                },
            )
        )
        assert extless.is_file()
        assert train_out.produced_model_artifact.metadata["weights_path"] == str(extless)

        # PLG-05b: per-class NMS preserves overlapping different classes, suppresses same class
        boxes = [
            BBox102(0, 0, 10, 10, "car", score=0.95),
            BBox102(0, 0, 10, 10, "person", score=0.90),
            BBox102(1, 1, 10, 10, "car", score=0.80),
        ]
        kept = nms_102(boxes, iou_threshold=0.4)
        assert [(b.class_label, b.score) for b in kept] == [("car", 0.95), ("person", 0.90)]

        # PLG-06: strict=True raises ValueError on prediction/GT length mismatch
        with pytest.raises(ValueError):
            metrics_102([[boxes[0]], [boxes[1]]], [[boxes[0]]])

    def test_w2b_dr03_evaluate_empty_samples_thresholds_and_dim_conflicts(
        self, tmp_path: Path
    ) -> None:
        from ai_lifecycle_plugins.secondary_detection_v1_0_2 import SecondaryDetectionPluginV102

        plug = SecondaryDetectionPluginV102()
        ds = _make_v102_dataset(tmp_path / "ds")
        prep_path = tmp_path / "prep.json"
        prep_out = plug.preprocess(
            PreprocessingInput(
                source_data_ref=ArtifactDescriptor(artifact_ref=str(ds)),
                preprocessing_config={"target_width": 32, "target_height": 32},
                execution_context={
                    "output_target": {
                        "artifact_ref": "local://prep.json",
                        "local_path": str(prep_path),
                    }
                },
            )
        )
        # training_config vs prepared bundle dim conflict rejected
        with pytest.raises(ValueError, match="conflicts"):
            plug.train(
                TrainingInput(
                    prepared_data_ref=prep_out.prepared_data_ref,
                    training_config={"target_width": 64},
                    run_context={
                        "prepared_data_local_path": str(prep_path),
                        "output_target": {
                            "artifact_ref": "local://m_bad.bin",
                            "local_path": str(tmp_path / "m_bad.bin"),
                        },
                    },
                )
            )
        # bool dims rejected
        with pytest.raises(ValueError):
            plug.preprocess(
                PreprocessingInput(
                    source_data_ref=ArtifactDescriptor(artifact_ref=str(ds)),
                    preprocessing_config={"target_width": True},
                    execution_context={
                        "output_target": {
                            "artifact_ref": "local://p2.json",
                            "local_path": str(tmp_path / "p2.json"),
                        }
                    },
                )
            )

        model_path = tmp_path / "m.bin"
        train_out = plug.train(
            TrainingInput(
                prepared_data_ref=prep_out.prepared_data_ref,
                run_context={
                    "prepared_data_local_path": str(prep_path),
                    "output_target": {
                        "artifact_ref": "local://m.bin",
                        "local_path": str(model_path),
                    },
                },
            )
        )

        # Empty samples in evaluate -> ValueError (never silent 0.0 -> GATE_FAILED)
        empty_eval = tmp_path / "empty_eval.json"
        empty_eval.write_text(json.dumps({"samples": []}), encoding="utf-8")
        with pytest.raises(ValueError, match="no evaluation samples"):
            plug.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(empty_eval)),
                    evaluation_context={"model_local_path": str(model_path)},
                )
            )

        # Bad iou_threshold / nms_threshold rejected
        for bad_cfg in ({"iou_threshold": True}, {"iou_threshold": 1.5}, {"nms_threshold": -0.1}):
            with pytest.raises(ValueError):
                plug.evaluate(
                    EvaluationInput(
                        model_ref=train_out.produced_model_artifact,
                        evaluation_data_ref=prep_out.prepared_data_ref,
                        evaluation_config=bad_cfg,
                        evaluation_context={
                            "model_local_path": str(model_path),
                            "evaluation_data_local_path": str(prep_path),
                        },
                    )
                )

        # Unknown prepared image_format rejected (zero silent PGM fallback)
        bad_fmt_prep = json.loads(prep_path.read_text(encoding="utf-8"))
        bad_fmt_prep["samples"][0]["image_format"] = "bmp"
        bad_fmt_path = tmp_path / "bad_fmt.json"
        bad_fmt_path.write_text(json.dumps(bad_fmt_prep), encoding="utf-8")
        with pytest.raises(ValueError, match="image_format"):
            plug.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(bad_fmt_path)),
                    evaluation_context={"model_local_path": str(model_path)},
                )
            )

        # Prepared bundle vs weights dimension mismatch rejected
        bad_dim_prep = json.loads(prep_path.read_text(encoding="utf-8"))
        bad_dim_prep["target_width"] = 64
        bad_dim_path = tmp_path / "bad_dim.json"
        bad_dim_path.write_text(json.dumps(bad_dim_prep), encoding="utf-8")
        with pytest.raises(ValueError, match="do not match"):
            plug.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(bad_dim_path)),
                    evaluation_context={"model_local_path": str(model_path)},
                )
            )

    def test_v100_v101_immutability_and_v102_hash_coverage_and_ast(self, tmp_path: Path) -> None:
        import ast
        import shutil

        from ai_lifecycle.plugin_management.artifact_integrity import (
            LocalPluginArtifactHasher,
            compute_path_sha256,
        )

        hasher = LocalPluginArtifactHasher()
        hash_100 = hasher.hash_reference("python://ai_lifecycle_plugins.secondary_detection:plugin")
        assert hash_100 == "sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1"

        hash_101 = hasher.hash_reference(
            "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
        )
        assert hash_101 == "sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7"

        hash_102 = hasher.hash_reference(
            "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"
        )
        assert hash_102.startswith("sha256:") and len(hash_102) == 71
        assert hash_102 not in (hash_100, hash_101)

        pkg_dir = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "ai_lifecycle_plugins"
            / "secondary_detection_v1_0_2"
        )
        py_files = sorted(pkg_dir.glob("*.py"))
        assert {p.name for p in py_files} == {
            "__init__.py",
            "boxes.py",
            "detector.py",
            "image_io.py",
            "plugin.py",
        }

        for py_file in py_files:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert not alias.name.startswith("ai_lifecycle_plugins")
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    assert not node.module.startswith("ai_lifecycle_plugins")

        baseline_copy = tmp_path / "pkg_copy"
        shutil.copytree(pkg_dir, baseline_copy, ignore=shutil.ignore_patterns("__pycache__"))
        clean_hash = compute_path_sha256(baseline_copy)
        for py_name in ("__init__.py", "boxes.py", "detector.py", "image_io.py", "plugin.py"):
            tamper_copy = tmp_path / f"tamper_{py_name}"
            shutil.copytree(
                baseline_copy, tamper_copy, ignore=shutil.ignore_patterns("__pycache__")
            )
            target = tamper_copy / py_name
            target.write_text(
                target.read_text(encoding="utf-8") + "\n# tamper-marker\n",
                encoding="utf-8",
            )
            assert compute_path_sha256(tamper_copy) != clean_hash


TrainingOutput_Any = Any
