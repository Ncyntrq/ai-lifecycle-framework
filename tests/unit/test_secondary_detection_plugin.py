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


TrainingOutput_Any = Any
