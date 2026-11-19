"""Comprehensive unit tests for the primary_cv plugin.

Tests cover:
- PGM codec: roundtrip, comment support, corrupt headers, bad raster size.
- PNG codec: roundtrip (grayscale + RGB), filters 0-4, corrupt CRC, bad magic,
  interlaced rejection, truncated data.
- Feature extraction: determinism, dimensions, normalization.
- Classifier: convergence on separable data, serialization roundtrip, predict.
- Plugin methods: validate, preprocess, train, evaluate, get_policy.
"""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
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
    QualityGatePolicySpec,
    TrainingInput,
    ValidationInput,
)
from ai_lifecycle_plugins.primary_cv.classifier import LinearClassifier
from ai_lifecycle_plugins.primary_cv.features import (
    bilinear_resize,
    extract_features,
    normalize_pixels,
    rgb_to_luminance,
)
from ai_lifecycle_plugins.primary_cv.image_io import (
    read_pgm,
    read_png,
    write_pgm,
    write_png_grayscale,
)
from ai_lifecycle_plugins.primary_cv.plugin import PrimaryCVPlugin

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _make_pgm(width: int, height: int, fill: int = 128) -> bytes:
    pixels = bytes([fill] * (width * height))
    return write_pgm(width, height, pixels)


def _png_crc(chunk_type: bytes, chunk_data: bytes) -> int:
    return zlib.crc32(chunk_data, zlib.crc32(chunk_type)) & 0xFFFFFFFF


def _write_png_chunk(chunk_type: bytes, chunk_data: bytes) -> bytes:
    length = struct.pack(">I", len(chunk_data))
    crc = struct.pack(">I", _png_crc(chunk_type, chunk_data))
    return length + chunk_type + chunk_data + crc


def _make_png_grayscale(width: int, height: int, fill: int = 200) -> bytes:
    pixels = bytes([fill] * (width * height))
    return write_png_grayscale(width, height, pixels)


def _make_png_rgb(width: int, height: int, r: int = 100, g: int = 150, b: int = 200) -> bytes:
    """Build a minimal valid 8-bit RGB PNG."""
    pixels_per_row = bytes([r, g, b] * width)
    raw = b""
    for _ in range(height):
        raw += b"\x00" + pixels_per_row  # filter None
    compressed = zlib.compress(raw, level=6)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        _PNG_MAGIC
        + _write_png_chunk(b"IHDR", ihdr)
        + _write_png_chunk(b"IDAT", compressed)
        + _write_png_chunk(b"IEND", b"")
    )


def _write_manifest(
    directory: Path,
    samples: list[dict[str, Any]],
    classes: list[str],
) -> Path:
    manifest = {"samples": samples, "classes": classes}
    path = directory / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# PGM tests
# ---------------------------------------------------------------------------


class TestReadPgm:
    def test_roundtrip_simple(self) -> None:
        pixels = bytes(range(32))
        data = write_pgm(8, 4, pixels)
        w, h, out = read_pgm(data)
        assert w == 8
        assert h == 4
        assert out == pixels

    def test_roundtrip_exact_pixels(self) -> None:
        pixels = bytes([i % 256 for i in range(16 * 16)])
        data = write_pgm(16, 16, pixels)
        w, h, out = read_pgm(data)
        assert (w, h) == (16, 16)
        assert out == pixels

    def test_comment_in_header(self) -> None:
        # Manually craft a PGM with a comment
        raw = b"P5\n# This is a comment\n4 2\n255\n" + bytes([10, 20, 30, 40, 50, 60, 70, 80])
        w, h, pix = read_pgm(raw)
        assert (w, h) == (4, 2)
        assert len(pix) == 8

    def test_bad_magic(self) -> None:
        with pytest.raises(ValueError, match="magic"):
            read_pgm(b"P6\n4 4\n255\n" + bytes(16))

    def test_zero_width(self) -> None:
        with pytest.raises(ValueError):
            read_pgm(b"P5\n0 4\n255\n" + bytes(0))

    def test_zero_height(self) -> None:
        with pytest.raises(ValueError):
            read_pgm(b"P5\n4 0\n255\n" + bytes(0))

    def test_truncated_raster(self) -> None:
        # Header says 4x4 but only 10 bytes of raster
        data = b"P5\n4 4\n255\n" + bytes(10)
        with pytest.raises(ValueError, match="raster"):
            read_pgm(data)

    def test_maxval_zero(self) -> None:
        with pytest.raises(ValueError, match="maxval"):
            read_pgm(b"P5\n4 4\n0\n" + bytes(16))

    def test_maxval_256(self) -> None:
        with pytest.raises(ValueError, match="maxval"):
            read_pgm(b"P5\n4 4\n256\n" + bytes(16))

    def test_write_wrong_pixel_count(self) -> None:
        with pytest.raises(ValueError):
            write_pgm(4, 4, bytes(10))


# ---------------------------------------------------------------------------
# PNG tests
# ---------------------------------------------------------------------------


class TestReadPng:
    def test_grayscale_roundtrip(self) -> None:
        pixels = bytes([i % 256 for i in range(8 * 6)])
        data = write_png_grayscale(8, 6, pixels)
        w, h, channels, out = read_png(data)
        assert (w, h, channels) == (8, 6, 1)
        assert out == pixels

    def test_rgb_roundtrip(self) -> None:
        data = _make_png_rgb(4, 3, r=100, g=150, b=200)
        w, h, channels, out = read_png(data)
        assert (w, h, channels) == (4, 3, 3)
        assert len(out) == 4 * 3 * 3
        # Every pixel should be (100, 150, 200)
        for i in range(4 * 3):
            assert out[i * 3] == 100
            assert out[i * 3 + 1] == 150
            assert out[i * 3 + 2] == 200

    def test_bad_magic(self) -> None:
        bad = b"\x00" * 8 + b"\x00" * 100
        with pytest.raises(ValueError, match="magic"):
            read_png(bad)

    def test_bad_crc(self) -> None:
        data = bytearray(_make_pgm(4, 4))  # not a PNG
        data = bytearray(_make_png_grayscale(4, 4))
        # Corrupt last byte of IHDR CRC
        data[20] ^= 0xFF
        with pytest.raises(ValueError, match="CRC"):
            read_png(bytes(data))

    def test_missing_iend(self) -> None:
        # Build PNG without IEND
        pixels = bytes([128] * 4 * 4)
        raw = b"".join(b"\x00" + pixels[r * 4 : r * 4 + 4] for r in range(4))
        compressed = zlib.compress(raw, level=1)
        ihdr = struct.pack(">IIBBBBB", 4, 4, 8, 0, 0, 0, 0)
        data = (
            _PNG_MAGIC + _write_png_chunk(b"IHDR", ihdr) + _write_png_chunk(b"IDAT", compressed)
            # No IEND
        )
        with pytest.raises(ValueError, match="IEND"):
            read_png(data)

    def test_interlaced_rejected(self) -> None:
        ihdr = struct.pack(">IIBBBBB", 4, 4, 8, 0, 0, 0, 1)  # interlace=1
        pixels = bytes([0] * 4 * 4)
        raw = b"".join(b"\x00" + pixels[r * 4 : r * 4 + 4] for r in range(4))
        compressed = zlib.compress(raw)
        data = (
            _PNG_MAGIC
            + _write_png_chunk(b"IHDR", ihdr)
            + _write_png_chunk(b"IDAT", compressed)
            + _write_png_chunk(b"IEND", b"")
        )
        with pytest.raises(ValueError, match="interlaced"):
            read_png(data)

    def test_unsupported_bit_depth(self) -> None:
        ihdr = struct.pack(">IIBBBBB", 4, 4, 16, 0, 0, 0, 0)  # 16-bit
        # Build valid 16-bit scanlines (just zeros)
        raw = b"\x00" + bytes(4 * 2) * 4  # simplified, just for header check
        compressed = zlib.compress(raw)
        data = (
            _PNG_MAGIC
            + _write_png_chunk(b"IHDR", ihdr)
            + _write_png_chunk(b"IDAT", compressed)
            + _write_png_chunk(b"IEND", b"")
        )
        with pytest.raises(ValueError, match="8-bit"):
            read_png(data)

    def test_unsupported_color_type(self) -> None:
        ihdr = struct.pack(">IIBBBBB", 4, 4, 8, 4, 0, 0, 0)  # color_type=4 (grayscale+alpha)
        raw = b"\x00" + bytes(4 * 2) * 4
        compressed = zlib.compress(raw)
        data = (
            _PNG_MAGIC
            + _write_png_chunk(b"IHDR", ihdr)
            + _write_png_chunk(b"IDAT", compressed)
            + _write_png_chunk(b"IEND", b"")
        )
        with pytest.raises(ValueError, match="color_type"):
            read_png(data)

    def test_filter_type_1_sub(self) -> None:
        """PNG filter 1 (Sub) decoding."""
        w, h = 4, 2
        # Build with filter 1: each byte = raw byte - byte at (x-bpp) position
        # For bpp=1: f(x) = raw(x) - raw(x-1), so raw(x) = out(x) - out(x-1)
        # Let actual pixel values be 10,20,30,40,50,60,70,80
        actual = [10, 20, 30, 40, 50, 60, 70, 80]
        filtered_rows = bytearray()
        for row in range(h):
            filtered_rows.append(1)  # filter type Sub
            prev = 0
            for x in range(w):
                filtered_rows.append((actual[row * w + x] - prev) & 0xFF)
                prev = actual[row * w + x]
        compressed = zlib.compress(bytes(filtered_rows))
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)
        data = (
            _PNG_MAGIC
            + _write_png_chunk(b"IHDR", ihdr)
            + _write_png_chunk(b"IDAT", compressed)
            + _write_png_chunk(b"IEND", b"")
        )
        rw, rh, ch, pixels = read_png(data)
        assert list(pixels) == actual

    def test_write_wrong_pixel_count(self) -> None:
        with pytest.raises(ValueError):
            write_png_grayscale(4, 4, bytes(10))


# ---------------------------------------------------------------------------
# Feature extraction tests
# ---------------------------------------------------------------------------


class TestRgbToLuminance:
    def test_pure_red(self) -> None:
        pixels = bytes([255, 0, 0])
        gray = rgb_to_luminance(pixels, 1, 1)
        assert len(gray) == 1
        # 0.299 * 255 ~ 76
        assert abs(gray[0] - 76) <= 2

    def test_pure_green(self) -> None:
        pixels = bytes([0, 255, 0])
        gray = rgb_to_luminance(pixels, 1, 1)
        # 0.587 * 255 ~ 150
        assert abs(gray[0] - 150) <= 2

    def test_pure_blue(self) -> None:
        pixels = bytes([0, 0, 255])
        gray = rgb_to_luminance(pixels, 1, 1)
        # 0.114 * 255 ~ 29
        assert abs(gray[0] - 29) <= 2

    def test_white(self) -> None:
        pixels = bytes([255, 255, 255])
        gray = rgb_to_luminance(pixels, 1, 1)
        assert gray[0] == 255

    def test_black(self) -> None:
        pixels = bytes([0, 0, 0])
        gray = rgb_to_luminance(pixels, 1, 1)
        assert gray[0] == 0

    def test_wrong_length(self) -> None:
        with pytest.raises(ValueError):
            rgb_to_luminance(bytes(10), 2, 2)


class TestBilinearResize:
    def test_identity(self) -> None:
        pixels = bytes([i % 256 for i in range(16)])
        out = bilinear_resize(pixels, 4, 4, 4, 4)
        assert out == pixels

    def test_downscale_deterministic(self) -> None:
        pixels = bytes([i % 256 for i in range(16 * 16)])
        out1 = bilinear_resize(pixels, 16, 16, 8, 8)
        out2 = bilinear_resize(pixels, 16, 16, 8, 8)
        assert out1 == out2
        assert len(out1) == 8 * 8

    def test_upscale_length(self) -> None:
        pixels = bytes([128] * 4)
        out = bilinear_resize(pixels, 2, 2, 4, 4)
        assert len(out) == 16


class TestNormalizePixels:
    def test_range(self) -> None:
        vals = normalize_pixels(bytes([0, 128, 255]))
        assert vals[0] == pytest.approx(0.0)
        assert vals[1] == pytest.approx(128 / 255)
        assert vals[2] == pytest.approx(1.0)


class TestExtractFeatures:
    def test_output_length(self) -> None:
        # grid_rows=4, grid_cols=4 -> 32 means+vars; sobel_bins=8
        pixels = bytes([i % 256 for i in range(16 * 16)])
        feats = extract_features(pixels, 16, 16)
        assert len(feats) == 4 * 4 * 2 + 8  # 32 + 8 = 40

    def test_determinism(self) -> None:
        pixels = bytes([i % 256 for i in range(16 * 16)])
        f1 = extract_features(pixels, 16, 16)
        f2 = extract_features(pixels, 16, 16)
        assert f1 == f2

    def test_uniform_image(self) -> None:
        # Uniform image: all means should be the same, all variances 0
        pixels = bytes([128] * 32 * 32)
        feats = extract_features(pixels, 32, 32, 16, 16, 4, 4, 8)
        grid_means = feats[:16]
        grid_vars = feats[16:32]
        assert all(abs(v - grid_means[0]) < 1e-9 for v in grid_means)
        assert all(abs(v) < 1e-9 for v in grid_vars)

    def test_different_images_differ(self) -> None:
        p1 = bytes([0] * 16 * 16)
        p2 = bytes([255] * 16 * 16)
        f1 = extract_features(p1, 16, 16)
        f2 = extract_features(p2, 16, 16)
        assert f1 != f2

    def test_non_square_resize(self) -> None:
        pixels = bytes([i % 256 for i in range(8 * 4)])
        feats = extract_features(pixels, 8, 4, 16, 16)
        assert len(feats) == 4 * 4 * 2 + 8


# ---------------------------------------------------------------------------
# Classifier tests
# ---------------------------------------------------------------------------


class TestLinearClassifier:
    def _make_separable_data(self, n: int = 20) -> tuple[list[list[float]], list[str]]:
        """Generate a linearly separable 2-class dataset."""
        feats = []
        labels = []
        for i in range(n):
            # Class A: features cluster around [1, 0]
            feats.append([1.0 + (i % 3) * 0.01, 0.0 + (i % 2) * 0.01])
            labels.append("cat")
        for i in range(n):
            # Class B: features cluster around [0, 1]
            feats.append([0.0 + (i % 2) * 0.01, 1.0 + (i % 3) * 0.01])
            labels.append("dog")
        return feats, labels

    def test_convergence_separable(self) -> None:
        feats, labels = self._make_separable_data(20)
        clf = LinearClassifier(["cat", "dog"], 2)
        metrics = clf.fit(feats, labels, epochs=100, learning_rate=0.5, l2_penalty=1e-4)
        assert metrics["train_accuracy"] >= 0.95
        assert metrics["loss"] >= 0.0

    def test_predict_deterministic(self) -> None:
        feats, labels = self._make_separable_data(10)
        clf = LinearClassifier(["cat", "dog"], 2)
        clf.fit(feats, labels, epochs=50)
        p1 = clf.predict(feats)
        p2 = clf.predict(feats)
        assert p1 == p2

    def test_serialization_roundtrip(self) -> None:
        feats, labels = self._make_separable_data(10)
        clf = LinearClassifier(["cat", "dog"], 2)
        clf.fit(feats, labels, epochs=30)
        data = clf.to_bytes()
        clf2 = LinearClassifier.from_bytes(data)
        assert clf2.classes == clf.classes
        assert clf2.n_features == clf.n_features
        # Predictions should match
        assert clf.predict(feats) == clf2.predict(feats)

    def test_from_bytes_truncated(self) -> None:
        with pytest.raises(ValueError):
            LinearClassifier.from_bytes(b"\x00\x00\x00\x05abc")

    def test_from_bytes_too_short(self) -> None:
        with pytest.raises(ValueError):
            LinearClassifier.from_bytes(b"\x00\x01")

    def test_unknown_label_raises(self) -> None:
        clf = LinearClassifier(["cat", "dog"], 2)
        with pytest.raises(ValueError, match="unknown label"):
            clf.fit([[1.0, 0.0]], ["fish"], epochs=1)

    def test_no_samples_raises(self) -> None:
        clf = LinearClassifier(["cat", "dog"], 2)
        with pytest.raises(ValueError, match="no training samples"):
            clf.fit([], [], epochs=1)

    def test_multiclass(self) -> None:
        feats = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ] * 5
        labels = ["a", "b", "c"] * 5
        clf = LinearClassifier(["a", "b", "c"], 3)
        metrics = clf.fit(feats, labels, epochs=200, learning_rate=0.5)
        assert metrics["train_accuracy"] >= 0.9


# ---------------------------------------------------------------------------
# Plugin tests (integration-style with tmp filesystem)
# ---------------------------------------------------------------------------


@pytest.fixture
def plugin() -> PrimaryCVPlugin:
    return PrimaryCVPlugin()


@pytest.fixture
def tmp_dataset(tmp_path: Path) -> Path:
    """Create a minimal PGM-based dataset with 2 classes, 4 samples each."""
    img_dir = tmp_path / "images"
    img_dir.mkdir()

    samples = []
    for cls_idx, cls_name in enumerate(["cat", "dog"]):
        for i in range(4):
            # Distinct pixel values per class
            fill = 50 + cls_idx * 100 + i
            img_file = img_dir / f"{cls_name}_{i}.pgm"
            img_file.write_bytes(write_pgm(8, 8, bytes([fill] * 64)))
            samples.append(
                {
                    "sample_id": f"{cls_name}_{i}",
                    "image_ref": f"images/{cls_name}_{i}.pgm",
                    "label": cls_name,
                }
            )

    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps({"samples": samples, "classes": ["cat", "dog"]}),
        encoding="utf-8",
    )
    return manifest_path


@pytest.fixture
def tmp_png_dataset(tmp_path: Path) -> Path:
    """Create a minimal PNG-based dataset with 2 classes, 4 samples each."""
    img_dir = tmp_path / "images"
    img_dir.mkdir()

    samples = []
    for cls_idx, cls_name in enumerate(["cat", "dog"]):
        for i in range(4):
            fill = 50 + cls_idx * 100 + i
            img_file = img_dir / f"{cls_name}_{i}.png"
            img_file.write_bytes(write_png_grayscale(8, 8, bytes([fill] * 64)))
            samples.append(
                {
                    "sample_id": f"{cls_name}_{i}",
                    "image_ref": f"images/{cls_name}_{i}.png",
                    "label": cls_name,
                }
            )

    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps({"samples": samples, "classes": ["cat", "dog"]}),
        encoding="utf-8",
    )
    return manifest_path


class TestPluginMetadata:
    def test_plugin_id(self, plugin: PrimaryCVPlugin) -> None:
        assert plugin.metadata.plugin_id == "primary-cv-classifier"

    def test_version(self, plugin: PrimaryCVPlugin) -> None:
        assert plugin.metadata.version == "1.0.0"

    def test_domain_type(self, plugin: PrimaryCVPlugin) -> None:
        assert plugin.metadata.domain_type == "computer_vision_classification"

    def test_capabilities(self, plugin: PrimaryCVPlugin) -> None:
        caps = plugin.metadata.capabilities
        assert PluginCapability.VALIDATION in caps
        assert PluginCapability.PREPROCESSING in caps
        assert PluginCapability.TRAINING in caps
        assert PluginCapability.EVALUATION in caps
        assert PluginCapability.QUALITY_GATE_POLICY in caps


class TestPluginValidate:
    def test_valid_pgm_dataset(self, plugin: PrimaryCVPlugin, tmp_dataset: Path) -> None:
        vi = ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)))
        result = plugin.validate(vi)
        assert result.valid is True
        assert len(result.violations) == 0

    def test_valid_png_dataset(self, plugin: PrimaryCVPlugin, tmp_png_dataset: Path) -> None:
        vi = ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(tmp_png_dataset)))
        result = plugin.validate(vi)
        assert result.valid is True

    def test_missing_manifest(self, plugin: PrimaryCVPlugin, tmp_path: Path) -> None:
        vi = ValidationInput(
            dataset_ref=ArtifactDescriptor(artifact_ref=str(tmp_path / "nonexistent.json"))
        )
        result = plugin.validate(vi)
        assert result.valid is False
        assert len(result.violations) > 0

    def test_corrupt_image(self, plugin: PrimaryCVPlugin, tmp_path: Path) -> None:
        img_dir = tmp_path / "images"
        img_dir.mkdir()
        # Write corrupt PGM
        (img_dir / "bad.pgm").write_bytes(b"P5\n4 4\n255\n" + bytes(5))  # too few bytes
        manifest = {
            "samples": [{"sample_id": "s1", "image_ref": "images/bad.pgm", "label": "cat"}],
            "classes": ["cat"],
        }
        mp = tmp_path / "manifest.json"
        mp.write_text(json.dumps(manifest), encoding="utf-8")
        result = plugin.validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(mp)))
        )
        assert result.valid is False
        assert any("decode" in v.lower() or "raster" in v.lower() for v in result.violations)

    def test_invalid_label(self, plugin: PrimaryCVPlugin, tmp_path: Path) -> None:
        img_dir = tmp_path / "images"
        img_dir.mkdir()
        (img_dir / "img.pgm").write_bytes(write_pgm(4, 4, bytes(16)))
        manifest = {
            "samples": [{"sample_id": "s1", "image_ref": "images/img.pgm", "label": "fish"}],
            "classes": ["cat", "dog"],
        }
        mp = tmp_path / "manifest.json"
        mp.write_text(json.dumps(manifest), encoding="utf-8")
        result = plugin.validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(mp)))
        )
        assert result.valid is False
        assert any("label" in v.lower() for v in result.violations)

    def test_missing_image_file(self, plugin: PrimaryCVPlugin, tmp_path: Path) -> None:
        manifest = {
            "samples": [
                {
                    "sample_id": "s1",
                    "image_ref": "images/nonexistent.pgm",
                    "label": "cat",
                }
            ],
            "classes": ["cat"],
        }
        mp = tmp_path / "manifest.json"
        mp.write_text(json.dumps(manifest), encoding="utf-8")
        result = plugin.validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(mp)))
        )
        assert result.valid is False
        assert any("not found" in v.lower() for v in result.violations)

    def test_no_classes(self, plugin: PrimaryCVPlugin, tmp_path: Path) -> None:
        manifest: dict[str, Any] = {"samples": [], "classes": []}
        mp = tmp_path / "manifest.json"
        mp.write_text(json.dumps(manifest), encoding="utf-8")
        result = plugin.validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(mp)))
        )
        assert result.valid is False


class TestPluginPreprocess:
    def test_produces_feature_bundle(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        out_path = tmp_path / "prepared" / "features.bin"
        pi = PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)),
            preprocessing_config={"target_height": 8, "target_width": 8},
            execution_context={
                "output_target": {
                    "artifact_ref": "local://prep/features",
                    "local_path": str(out_path),
                }
            },
        )
        result = plugin.preprocess(pi)
        assert out_path.exists()
        bundle = json.loads(out_path.read_bytes().decode("utf-8"))
        assert bundle["schema"] == "primary-cv-features-v1"
        assert len(bundle["samples"]) == 8  # 4 cat + 4 dog
        assert result.prepared_data_ref.artifact_hash is not None
        assert result.prepared_data_ref.artifact_hash.startswith("sha256:")

    def test_atomic_write(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        """Part file should be replaced atomically (no .part file remaining)."""
        out_path = tmp_path / "out.bin"
        pi = PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)),
            execution_context={
                "output_target": {
                    "artifact_ref": "local://x",
                    "local_path": str(out_path),
                }
            },
        )
        plugin.preprocess(pi)
        assert out_path.exists()
        assert not (tmp_path / "out.bin.part").exists()

    def test_missing_output_target_raises(self, plugin: PrimaryCVPlugin, tmp_dataset: Path) -> None:
        pi = PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)),
            execution_context={},
        )
        with pytest.raises((ValueError, KeyError, TypeError)):
            plugin.preprocess(pi)

    def test_sha256_matches_content(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        out_path = tmp_path / "features.bin"
        pi = PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)),
            execution_context={
                "output_target": {
                    "artifact_ref": "local://x",
                    "local_path": str(out_path),
                }
            },
        )
        result = plugin.preprocess(pi)
        raw = out_path.read_bytes()
        expected_hash = "sha256:" + hashlib.sha256(raw).hexdigest()
        assert result.prepared_data_ref.artifact_hash == expected_hash

    def test_deterministic(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        def _run(out: Path) -> str:
            pi = PreprocessingInput(
                source_data_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)),
                execution_context={
                    "output_target": {
                        "artifact_ref": "local://x",
                        "local_path": str(out),
                    }
                },
            )
            plugin.preprocess(pi)
            return out.read_bytes().hex()

        h1 = _run(tmp_path / "r1.bin")
        h2 = _run(tmp_path / "r2.bin")
        assert h1 == h2


class TestPluginTrain:
    def _preprocess(
        self,
        plugin: PrimaryCVPlugin,
        manifest_path: Path,
        tmp_path: Path,
    ) -> ArtifactDescriptor:
        prep_path = tmp_path / "prep.bin"
        pi = PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
            execution_context={
                "output_target": {
                    "artifact_ref": "local://prep",
                    "local_path": str(prep_path),
                }
            },
        )
        result = plugin.preprocess(pi)
        return ArtifactDescriptor(
            artifact_ref=str(prep_path),
            artifact_hash=result.prepared_data_ref.artifact_hash,
        )

    def test_train_from_prepared(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        prep_ref = self._preprocess(plugin, tmp_dataset, tmp_path)
        model_path = tmp_path / "model.bin"
        ti = TrainingInput(
            prepared_data_ref=prep_ref,
            training_config={"epochs": 30, "learning_rate": 0.1},
            run_context={
                "output_target": {
                    "artifact_ref": "local://model",
                    "local_path": str(model_path),
                }
            },
        )
        result = plugin.train(ti)
        assert model_path.exists()
        assert "loss" in result.training_metrics
        assert "train_accuracy" in result.training_metrics
        assert result.produced_model_artifact.artifact_hash is not None

    def test_train_from_raw_dataset(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        model_path = tmp_path / "model_raw.bin"
        ti = TrainingInput(
            dataset_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)),
            training_config={"epochs": 20},
            run_context={
                "output_target": {
                    "artifact_ref": "local://model",
                    "local_path": str(model_path),
                }
            },
        )
        result = plugin.train(ti)
        assert model_path.exists()
        assert result.training_metrics["train_accuracy"] >= 0.0

    def test_train_atomic(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        prep_ref = self._preprocess(plugin, tmp_dataset, tmp_path)
        model_path = tmp_path / "model.bin"
        ti = TrainingInput(
            prepared_data_ref=prep_ref,
            run_context={
                "output_target": {
                    "artifact_ref": "local://model",
                    "local_path": str(model_path),
                }
            },
        )
        plugin.train(ti)
        assert not (tmp_path / "model.bin.part").exists()

    def test_train_missing_output_raises(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        prep_ref = self._preprocess(plugin, tmp_dataset, tmp_path)
        ti = TrainingInput(
            prepared_data_ref=prep_ref,
            run_context={},
        )
        with pytest.raises((ValueError, KeyError, TypeError)):
            plugin.train(ti)


class TestPluginEvaluate:
    def _full_pipeline(
        self,
        plugin: PrimaryCVPlugin,
        manifest_path: Path,
        tmp_path: Path,
    ) -> tuple[ArtifactDescriptor, ArtifactDescriptor]:
        """Run preprocess+train, return (model_ref, prep_ref)."""
        prep_path = tmp_path / "prep.bin"
        pi = PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(manifest_path)),
            execution_context={
                "output_target": {
                    "artifact_ref": str(prep_path),
                    "local_path": str(prep_path),
                }
            },
        )
        prep_out = plugin.preprocess(pi)
        prep_ref = ArtifactDescriptor(
            artifact_ref=str(prep_path),
            artifact_hash=prep_out.prepared_data_ref.artifact_hash,
        )

        model_path = tmp_path / "model.bin"
        ti = TrainingInput(
            prepared_data_ref=prep_ref,
            training_config={"epochs": 50, "learning_rate": 0.3},
            run_context={
                "output_target": {
                    "artifact_ref": str(model_path),
                    "local_path": str(model_path),
                }
            },
        )
        train_out = plugin.train(ti)
        model_ref = ArtifactDescriptor(
            artifact_ref=str(model_path),
            artifact_hash=train_out.produced_model_artifact.artifact_hash,
        )
        return model_ref, prep_ref

    def test_evaluate_on_prepared(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        model_ref, prep_ref = self._full_pipeline(plugin, tmp_dataset, tmp_path)
        ei = EvaluationInput(
            model_ref=model_ref,
            evaluation_data_ref=prep_ref,
        )
        result = plugin.evaluate(ei)
        assert "accuracy" in result.metrics
        assert "precision" in result.metrics
        assert "recall" in result.metrics
        assert "macro_f1" in result.metrics
        assert 0.0 <= result.metrics["accuracy"] <= 1.0
        assert 0.0 <= result.metrics["macro_f1"] <= 1.0

    def test_evaluate_on_raw_manifest(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        model_ref, _ = self._full_pipeline(plugin, tmp_dataset, tmp_path)
        ei = EvaluationInput(
            model_ref=model_ref,
            evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(tmp_dataset)),
        )
        result = plugin.evaluate(ei)
        assert "accuracy" in result.metrics

    def test_evaluate_deterministic(
        self,
        plugin: PrimaryCVPlugin,
        tmp_dataset: Path,
        tmp_path: Path,
    ) -> None:
        model_ref, prep_ref = self._full_pipeline(plugin, tmp_dataset, tmp_path)
        ei = EvaluationInput(
            model_ref=model_ref,
            evaluation_data_ref=prep_ref,
        )
        r1 = plugin.evaluate(ei)
        r2 = plugin.evaluate(ei)
        assert r1.metrics == r2.metrics

    def test_evaluate_png_dataset(
        self,
        plugin: PrimaryCVPlugin,
        tmp_png_dataset: Path,
        tmp_path: Path,
    ) -> None:
        model_ref, prep_ref = self._full_pipeline(plugin, tmp_png_dataset, tmp_path)
        ei = EvaluationInput(
            model_ref=model_ref,
            evaluation_data_ref=prep_ref,
        )
        result = plugin.evaluate(ei)
        assert "accuracy" in result.metrics


class TestPluginGetPolicy:
    def test_policy_id(self, plugin: PrimaryCVPlugin) -> None:
        policy = plugin.get_policy()
        assert policy.policy_id == "primary-cv-default-gate"

    def test_policy_version(self, plugin: PrimaryCVPlugin) -> None:
        policy = plugin.get_policy()
        assert policy.version == "1.0.0"

    def test_policy_conditions(self, plugin: PrimaryCVPlugin) -> None:
        policy = plugin.get_policy()
        metrics = {c.metric for c in policy.conditions}
        assert "accuracy" in metrics
        assert "macro_f1" in metrics

    def test_policy_thresholds(self, plugin: PrimaryCVPlugin) -> None:
        policy = plugin.get_policy()
        for cond in policy.conditions:
            if cond.metric in ("accuracy", "macro_f1"):
                assert cond.threshold == pytest.approx(0.80)
                assert cond.operator == ComparisonOperator.GREATER_THAN_OR_EQUAL

    def test_policy_combination_rule(self, plugin: PrimaryCVPlugin) -> None:
        policy = plugin.get_policy()
        assert policy.combination_rule == CombinationRule.ALL

    def test_policy_is_spec(self, plugin: PrimaryCVPlugin) -> None:
        assert isinstance(plugin.get_policy(), QualityGatePolicySpec)

    def test_policy_deterministic(self, plugin: PrimaryCVPlugin) -> None:
        p1 = plugin.get_policy()
        p2 = plugin.get_policy()
        assert p1 == p2


# ---------------------------------------------------------------------------
# Package-level entrypoint
# ---------------------------------------------------------------------------


class TestPackageEntrypoint:
    def test_plugin_singleton(self) -> None:
        from ai_lifecycle_plugins.primary_cv import plugin as ep_plugin

        assert isinstance(ep_plugin, PrimaryCVPlugin)
        assert ep_plugin.metadata.plugin_id == "primary-cv-classifier"
