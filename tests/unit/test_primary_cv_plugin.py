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


# ---------------------------------------------------------------------------
# W2-B Hardened Release: PrimaryCVPluginV101 (v1.0.1)
# ---------------------------------------------------------------------------


def _make_fake_lstat(
    real_lstat: Any,
    target_paths: set[Path],
    *,
    mode: int | None = None,
    reparse_tag: int | None = None,
    size_override: int | None = None,
    error: BaseException | None = None,
) -> Any:
    """Build deterministic os.lstat monkeypatch injecting link/junction/size/permission faults."""
    resolved_targets = {str(p) for p in target_paths}

    class _FakeStat:
        def __init__(self, base: Any) -> None:
            self.st_mode = mode if mode is not None else base.st_mode
            self.st_size = size_override if size_override is not None else base.st_size
            self.st_mtime_ns = base.st_mtime_ns
            self.st_ino = base.st_ino
            self.st_dev = base.st_dev
            if reparse_tag is not None:
                self.st_reparse_tag = reparse_tag
            else:
                self.st_reparse_tag = getattr(base, "st_reparse_tag", 0)

    def _wrapped(path: Any, *args: Any, **kwargs: Any) -> Any:
        if str(Path(path)) in resolved_targets:
            if error is not None:
                raise error
            return _FakeStat(real_lstat(path, *args, **kwargs))
        return real_lstat(path, *args, **kwargs)

    return _wrapped


def _make_primary_v101_dataset(
    base_dir: Path,
    *,
    width: int = 16,
    height: int = 16,
) -> Path:
    from ai_lifecycle_plugins.primary_cv_v1_0_1.image_io import write_pgm as write_pgm_v101

    base_dir.mkdir(parents=True, exist_ok=True)
    img_dir = base_dir / "images"
    img_dir.mkdir(exist_ok=True)
    (img_dir / "dark.pgm").write_bytes(
        write_pgm_v101(width, height, bytes([20] * (width * height)))
    )
    (img_dir / "light.pgm").write_bytes(
        write_pgm_v101(width, height, bytes([220] * (width * height)))
    )
    manifest = {
        "schema": "primary-cv-v1",
        "classes": ["dark", "light"],
        "samples": [
            {"sample_id": "s-0", "label": "dark", "image_ref": "images/dark.pgm"},
            {"sample_id": "s-1", "label": "light", "image_ref": "images/light.pgm"},
        ],
    }
    manifest_path = base_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return manifest_path


class TestPrimaryCVPluginV101:
    """Comprehensive W2-B tests for immutable primary_cv_v1_0_1 (PLG-02 & PLG-04)."""

    def test_metadata_and_policy_version_aligned(self) -> None:
        from ai_lifecycle_plugins.primary_cv_v1_0_1 import PrimaryCVPluginV101
        from ai_lifecycle_plugins.primary_cv_v1_0_1 import plugin as p101

        assert isinstance(p101, PrimaryCVPluginV101)
        assert p101.metadata.plugin_id == "primary-cv-classifier"
        assert p101.metadata.version == "1.0.1"
        assert p101.metadata.domain_type == "computer_vision_classification"
        assert p101.metadata.capabilities == frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.PREPROCESSING,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
                PluginCapability.QUALITY_GATE_POLICY,
            }
        )
        policy = p101.get_policy()
        assert policy.policy_id == "primary-cv-default-gate"
        assert policy.version == "1.0.1"
        assert policy.combination_rule == CombinationRule.ALL
        assert {(c.metric, c.operator, c.threshold) for c in policy.conditions} == {
            ("accuracy", ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.80),
            ("macro_f1", ComparisonOperator.GREATER_THAN_OR_EQUAL, 0.80),
        }

    @pytest.mark.parametrize(
        "raw_payload",
        [
            b"\xff\xfe\xfd",
            b"{bad json",
            b"[]",
            b"42",
            b"null",
            b'"hello"',
            b'{"classes":["a"],"samples":[{"sample_id":"s0","label":"a","image_ref":"x","v":NaN}]}',
            b'{"classes":["a"],"samples":[{"sample_id":"s0","label":"a","image_ref":"x","v":Infinity}]}',
            json.dumps({"classes": ["a", "b"], "samples": []}).encode(),
            json.dumps({"classes": [], "samples": []}).encode(),
            json.dumps({"classes": ["a"], "samples": 42}).encode(),
            json.dumps({"classes": "not-a-list", "samples": []}).encode(),
            json.dumps({"classes": ["a", "a"], "samples": []}).encode(),
            json.dumps({"classes": ["", 123], "samples": []}).encode(),
            json.dumps({"classes": ["a"], "samples": ["not-a-dict", 99]}).encode(),
            json.dumps(
                {"classes": ["a"], "samples": [{"sample_id": "s0", "label": 123, "image_ref": 456}]}
            ).encode(),
            json.dumps(
                {
                    "classes": ["a"],
                    "samples": [{"sample_id": "s0", "label": "", "image_ref": ["a"]}],
                }
            ).encode(),
            json.dumps(
                {
                    "classes": ["a"],
                    "samples": [{"sample_id": "s0", "label": "a", "image_ref": True}],
                }
            ).encode(),
        ],
    )
    def test_plg02_empty_and_malformed_manifests_never_crash_validate(
        self,
        tmp_path: Path,
        raw_payload: bytes,
    ) -> None:
        from ai_lifecycle_plugins.primary_cv_v1_0_1 import plugin as p101

        m_path = tmp_path / "manifest.json"
        m_path.write_bytes(raw_payload)
        out = p101.validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(m_path)))
        )
        assert out.valid is False
        assert len(out.violations) > 0

    @pytest.mark.parametrize(
        "bad_ref",
        [
            "/etc/passwd",
            "C:\\Windows\\win.ini",
            "C:rel.pgm",
            "../secret.pgm",
            "..\\secret.pgm",
            "images/../secret.pgm",
            "images/./dark.pgm",
            "images//dark.pgm",
            "file://images/dark.pgm",
            "local://images/dark.pgm",
            "images/dark\x00.pgm",
            "images/dark\n.pgm",
            " images/dark.pgm",
            "images/dark.pgm ",
            "images/dark.pgm/",
        ],
    )
    def test_plg02_lexical_path_escapes_blocked_across_all_4_methods(
        self,
        tmp_path: Path,
        bad_ref: str,
    ) -> None:
        from ai_lifecycle_plugins.primary_cv_v1_0_1 import plugin as p101

        # Train a valid model first so evaluate() reaches image_ref resolution
        good_manifest = _make_primary_v101_dataset(tmp_path / "good")
        model_path = tmp_path / "model.bin"
        train_out = p101.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(good_manifest)),
                training_config={"epochs": 2},
                run_context={
                    "output_target": {
                        "artifact_ref": "local://models/m.bin",
                        "local_path": str(model_path),
                    }
                },
            )
        )

        # Create outside secret image + hostile manifest
        (tmp_path / "secret.pgm").write_bytes(_make_pgm(16, 16, 128))
        bad_dir = tmp_path / "bad_ds"
        bad_dir.mkdir()
        bad_manifest = bad_dir / "manifest.json"
        bad_manifest.write_text(
            json.dumps(
                {
                    "classes": ["dark", "light"],
                    "samples": [{"sample_id": "s0", "label": "dark", "image_ref": bad_ref}],
                }
            ),
            encoding="utf-8",
        )

        val_out = p101.validate(
            ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)))
        )
        assert val_out.valid is False
        assert len(val_out.violations) > 0

        with pytest.raises(ValueError):
            p101.preprocess(
                PreprocessingInput(
                    source_data_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)),
                    execution_context={
                        "output_target": {
                            "artifact_ref": "local://prep/p.json",
                            "local_path": str(tmp_path / "prep.json"),
                        }
                    },
                )
            )

        with pytest.raises(ValueError):
            p101.train(
                TrainingInput(
                    dataset_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)),
                    run_context={
                        "output_target": {
                            "artifact_ref": "local://models/m2.bin",
                            "local_path": str(tmp_path / "m2.bin"),
                        }
                    },
                )
            )

        with pytest.raises(ValueError):
            p101.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(bad_manifest)),
                    evaluation_context={"model_local_path": str(model_path)},
                )
            )

    def test_plg02_direct_lstat_only_forbids_path_is_symlink_and_is_junction(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from ai_lifecycle_plugins.primary_cv_v1_0_1 import plugin as p101

        def _forbid(*_args: Any, **_kwargs: Any) -> bool:
            raise AssertionError("Path.is_symlink / is_junction / is_dir must never be called")

        manifest = _make_primary_v101_dataset(tmp_path / "ds")

        monkeypatch.setattr(Path, "is_symlink", _forbid)
        if hasattr(Path, "is_junction"):
            monkeypatch.setattr(Path, "is_junction", _forbid)
        monkeypatch.setattr(Path, "is_dir", _forbid)
        assert (
            p101.validate(
                ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest)))
            ).valid
            is True
        )

        prep_path = tmp_path / "prep.json"
        prep_out = p101.preprocess(
            PreprocessingInput(
                source_data_ref=ArtifactDescriptor(artifact_ref=str(manifest)),
                execution_context={
                    "output_target": {
                        "artifact_ref": "local://prep/p.json",
                        "local_path": str(prep_path),
                    }
                },
            )
        )
        model_path = tmp_path / "model.bin"
        train_out = p101.train(
            TrainingInput(
                prepared_data_ref=prep_out.prepared_data_ref,
                training_config={"epochs": 3},
                run_context={
                    "prepared_data_local_path": str(prep_path),
                    "output_target": {
                        "artifact_ref": "local://models/m.bin",
                        "local_path": str(model_path),
                    },
                },
            )
        )
        eval_out = p101.evaluate(
            EvaluationInput(
                model_ref=train_out.produced_model_artifact,
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest)),
                evaluation_context={
                    "model_local_path": str(model_path),
                    "evaluation_data_local_path": None,
                },
            )
        )
        assert eval_out.metrics["accuracy"] >= 0.0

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

        from ai_lifecycle_plugins.primary_cv_v1_0_1 import plugin as p101

        ds_dir = tmp_path / "ds"
        manifest = _make_primary_v101_dataset(ds_dir)
        model_path = tmp_path / "model.bin"
        train_out = p101.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest)),
                training_config={"epochs": 2},
                run_context={
                    "output_target": {
                        "artifact_ref": "local://models/m.bin",
                        "local_path": str(model_path),
                    }
                },
            )
        )

        if target_slot == "root":
            target = ds_dir
        elif target_slot == "dir":
            target = (ds_dir / "images").resolve()
        elif target_slot == "leaf":
            target = (ds_dir / "images" / "dark.pgm").resolve()
        elif target_slot == "manifest":
            target = manifest
        else:
            target = model_path

        if fault_kind == "oversized" and target_slot in ("root", "dir"):
            return

        real_lstat = os.lstat
        if fault_kind == "symlink_mode":
            fake = _make_fake_lstat(real_lstat, {target}, mode=stat_mod.S_IFLNK | 0o777)
        elif fault_kind == "reparse_symlink":
            fake = _make_fake_lstat(real_lstat, {target}, reparse_tag=0xA000000C)
        elif fault_kind == "reparse_junction":
            fake = _make_fake_lstat(real_lstat, {target}, reparse_tag=0xA0000003)
        elif fault_kind == "permission_error":
            fake = _make_fake_lstat(real_lstat, {target}, error=PermissionError("denied"))
        else:
            fake = _make_fake_lstat(real_lstat, {target}, size_override=200 * 1024 * 1024)

        monkeypatch.setattr(os, "lstat", fake)

        if target_slot == "model":
            with pytest.raises((ValueError, PermissionError)):
                p101.evaluate(
                    EvaluationInput(
                        model_ref=train_out.produced_model_artifact,
                        evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(manifest)),
                        evaluation_context={"model_local_path": str(model_path)},
                    )
                )
        else:
            out = p101.validate(
                ValidationInput(dataset_ref=ArtifactDescriptor(artifact_ref=str(manifest)))
            )
            assert out.valid is False
            assert len(out.violations) > 0
            with pytest.raises((ValueError, PermissionError)):
                p101.preprocess(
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
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        import importlib
        import os

        p101_mod = importlib.import_module("ai_lifecycle_plugins.primary_cv_v1_0_1.plugin")

        # 1. Pre-existing unowned .part file must fail without deleting it
        dest = tmp_path / "out.bin"
        part = tmp_path / "out.bin.part"
        part.write_bytes(b"unowned-sentinel")
        with pytest.raises(ValueError, match="already exists"):
            p101_mod._write_atomic_bytes(dest, b"payload", "Test artifact")
        assert part.read_bytes() == b"unowned-sentinel"
        part.unlink()

        # 2. Owned .part file cleaned up when os.replace raises OSError
        def _boom_replace(_src: Any, _dst: Any) -> None:
            raise OSError("disk full")

        monkeypatch.setattr(os, "replace", _boom_replace)
        with pytest.raises(OSError, match="disk full"):
            p101_mod._write_atomic_bytes(dest, b"payload", "Test artifact")
        assert not part.exists()
        monkeypatch.undo()

        # 3. Directory final destination rejected
        dir_dest = tmp_path / "existing_dir"
        dir_dest.mkdir()
        with pytest.raises(ValueError, match="regular file"):
            p101_mod._write_atomic_bytes(dir_dest, b"payload", "Test artifact")

        # 4. Concurrent os.fstat identity mismatch rejected during bounded read
        reg_file = tmp_path / "reg.bin"
        reg_file.write_bytes(b"hello")
        real_fstat = os.fstat

        class _AlteredFstat:
            def __init__(self, base: Any) -> None:
                self.st_mode = base.st_mode
                self.st_size = base.st_size
                self.st_mtime_ns = base.st_mtime_ns + 999
                self.st_ino = base.st_ino
                self.st_dev = base.st_dev

        monkeypatch.setattr(os, "fstat", lambda fd: _AlteredFstat(real_fstat(fd)))
        with pytest.raises(ValueError, match="changed concurrently"):
            p101_mod._read_bounded_regular_file(reg_file, 1024, "Test file")

    def test_plg04_pgm_comments_exact_raster_and_maxval_scaling(self) -> None:
        from ai_lifecycle_plugins.primary_cv_v1_0_1.image_io import read_pgm as read_pgm_v101

        # 5,000 consecutive comment lines -> zero RecursionError
        comments = b"# comment line\n" * 5000
        pgm_comments = b"P5\n" + comments + b"2 2\n255\n\x00\x40\x80\xff"
        w, h, px = read_pgm_v101(pgm_comments)
        assert (w, h, px) == (2, 2, b"\x00\x40\x80\xff")

        # maxval=15 scaling: 0->0, 8->(8*255+7)//15=136, 15->255
        pgm_mv15 = b"P5\n3 1\n15\n" + bytes([0, 8, 15])
        w, h, px = read_pgm_v101(pgm_mv15)
        assert (w, h, list(px)) == (3, 1, [0, 136, 255])

        # maxval=100 scaling
        pgm_mv100 = b"P5\n2 1\n100\n" + bytes([50, 100])
        _, _, px100 = read_pgm_v101(pgm_mv100)
        assert list(px100) == [128, 255]

        # Pixel > maxval rejected
        with pytest.raises(ValueError, match="exceeds maxval"):
            read_pgm_v101(b"P5\n2 1\n15\n" + bytes([0, 16]))

        # Non-whitespace separator after maxval rejected
        with pytest.raises(ValueError, match="whitespace"):
            read_pgm_v101(b"P5\n1 1\n255#comment\n\x10")

        # Truncated & trailing raster bytes both rejected
        with pytest.raises(ValueError, match="mismatch"):
            read_pgm_v101(b"P5\n2 2\n255\n\x00\x01\x02")
        with pytest.raises(ValueError, match="mismatch"):
            read_pgm_v101(b"P5\n2 2\n255\n\x00\x01\x02\x03\x04")

    def test_plg04_png_flush_free_zip_bomb_and_strict_chunks(self) -> None:
        import time

        from ai_lifecycle_plugins.primary_cv_v1_0_1.image_io import read_png as read_png_v101

        # 1. Huge IHDR (50000x50000) rejected before zlib
        ihdr_huge = struct.pack(">IIBBBBB", 50000, 50000, 8, 0, 0, 0, 0)
        png_huge = (
            _PNG_MAGIC
            + _write_png_chunk(b"IHDR", ihdr_huge)
            + _write_png_chunk(b"IDAT", zlib.compress(b"\x00"))
            + _write_png_chunk(b"IEND", b"")
        )
        with pytest.raises(ValueError, match="exceed"):
            read_png_v101(png_huge)

        # 2. Small 8x8 IHDR + 10 MiB compressed-zeros single-chunk & split-chunk zip bomb
        ihdr_8x8 = struct.pack(">IIBBBBB", 8, 8, 8, 0, 0, 0, 0)
        bomb_z = zlib.compress(b"\x00" * (10 * 1024 * 1024), level=9)
        png_bomb_single = (
            _PNG_MAGIC
            + _write_png_chunk(b"IHDR", ihdr_8x8)
            + _write_png_chunk(b"IDAT", bomb_z)
            + _write_png_chunk(b"IEND", b"")
        )
        t0 = time.perf_counter()
        with pytest.raises(ValueError, match="exceeds expected size"):
            read_png_v101(png_bomb_single)
        assert (time.perf_counter() - t0) < 0.5

        mid = len(bomb_z) // 2
        png_bomb_split = (
            _PNG_MAGIC
            + _write_png_chunk(b"IHDR", ihdr_8x8)
            + _write_png_chunk(b"IDAT", bomb_z[:mid])
            + _write_png_chunk(b"IDAT", bomb_z[mid:])
            + _write_png_chunk(b"IEND", b"")
        )
        with pytest.raises(ValueError, match="exceeds expected size"):
            read_png_v101(png_bomb_split)

        # 3. Duplicate IHDR, non-empty IEND, trailing after IEND, truncated zlib, post-eof IDAT
        valid_raw = b"".join(b"\x00" + bytes(8) for _ in range(8))
        valid_z = zlib.compress(valid_raw)
        with pytest.raises(ValueError, match="duplicate IHDR"):
            read_png_v101(
                _PNG_MAGIC
                + _write_png_chunk(b"IHDR", ihdr_8x8)
                + _write_png_chunk(b"IHDR", ihdr_8x8)
                + _write_png_chunk(b"IDAT", valid_z)
                + _write_png_chunk(b"IEND", b"")
            )
        with pytest.raises(ValueError, match="IEND chunk must be empty"):
            read_png_v101(
                _PNG_MAGIC
                + _write_png_chunk(b"IHDR", ihdr_8x8)
                + _write_png_chunk(b"IDAT", valid_z)
                + _write_png_chunk(b"IEND", b"x")
            )
        with pytest.raises(ValueError, match="trailing data after IEND"):
            read_png_v101(
                _PNG_MAGIC
                + _write_png_chunk(b"IHDR", ihdr_8x8)
                + _write_png_chunk(b"IDAT", valid_z)
                + _write_png_chunk(b"IEND", b"")
                + b"\x00"
            )
        with pytest.raises(ValueError, match="incomplete/truncated"):
            read_png_v101(
                _PNG_MAGIC
                + _write_png_chunk(b"IHDR", ihdr_8x8)
                + _write_png_chunk(b"IDAT", valid_z[:-4])
                + _write_png_chunk(b"IEND", b"")
            )
        with pytest.raises(ValueError, match="after end of zlib stream"):
            read_png_v101(
                _PNG_MAGIC
                + _write_png_chunk(b"IHDR", ihdr_8x8)
                + _write_png_chunk(b"IDAT", valid_z)
                + _write_png_chunk(b"IDAT", b"\x00")
                + _write_png_chunk(b"IEND", b"")
            )
        with pytest.raises(ValueError, match="trailing bytes after zlib stream"):
            read_png_v101(
                _PNG_MAGIC
                + _write_png_chunk(b"IHDR", ihdr_8x8)
                + _write_png_chunk(b"IDAT", valid_z + b"EXTRA")
                + _write_png_chunk(b"IEND", b"")
            )

    def test_plg04_features_parity_and_classifier_hardening(self) -> None:
        from ai_lifecycle_plugins.primary_cv_v1_0_1.classifier import (
            LinearClassifier as LinearClassifierV101,
        )
        from ai_lifecycle_plugins.primary_cv_v1_0_1.features import (
            extract_features as extract_features_v101,
        )
        from ai_lifecycle_plugins.primary_cv_v1_0_1.features import (
            normalize_pixels as normalize_pixels_v101,
        )

        # Bit-for-bit feature parity with 1.0.0 on valid inputs
        pixels = bytes([(i * 13) & 0xFF for i in range(16 * 16)])
        assert extract_features_v101(pixels, 16, 16) == extract_features(pixels, 16, 16)
        with pytest.raises(ValueError):
            normalize_pixels_v101(pixels, maxval=0)
        with pytest.raises(ValueError):
            extract_features_v101(pixels, 0, 16)

        # Constructor guards
        with pytest.raises(ValueError):
            LinearClassifierV101([], 4)
        with pytest.raises(ValueError):
            LinearClassifierV101(["a", "a"], 4)
        with pytest.raises(ValueError):
            LinearClassifierV101([" "], 4)
        with pytest.raises(ValueError):
            LinearClassifierV101(["a"], 0)
        with pytest.raises(ValueError):
            LinearClassifierV101(["a"], 4, target_height=0)
        with pytest.raises(ValueError):
            LinearClassifierV101(["a"], 4, target_width=True)

        # Fit atomic & NaN/Inf rejection
        clf = LinearClassifierV101(["a", "b"], 2, target_height=8, target_width=10)
        clf.fit([[0.0, 0.0], [1.0, 1.0]], ["a", "b"], epochs=5)
        saved_weights = [list(r) for r in clf.weights]
        with pytest.raises(ValueError):
            clf.fit([[float("nan"), 0.0]], ["a"], epochs=1)
        assert clf.weights == saved_weights
        with pytest.raises(ValueError):
            clf.predict_one([float("inf"), 0.0])

        # Serialization roundtrip + trailing bytes / schema / missing dims / NaN rejection
        blob = clf.to_bytes()
        restored = LinearClassifierV101.from_bytes(blob)
        assert (restored.target_height, restored.target_width) == (8, 10)
        assert restored.classes == ["a", "b"]
        with pytest.raises(ValueError, match="length mismatch"):
            LinearClassifierV101.from_bytes(blob + b"\x00")
        with pytest.raises(ValueError, match="length mismatch"):
            LinearClassifierV101.from_bytes(blob[:-1])

        # Missing target_height in header rejected
        bad_hdr = json.dumps(
            {
                "schema": "primary-cv-linear-v1",
                "classes": ["a"],
                "n_features": 2,
                "biases": [0.0],
            }
        ).encode("utf-8")
        with pytest.raises(ValueError, match="target_height"):
            LinearClassifierV101.from_bytes(
                struct.pack(">I", len(bad_hdr)) + bad_hdr + struct.pack(">4d", 0, 0, 0, 0)
            )

        # NaN inside packed weights rejected
        clf_len_hdr = struct.unpack_from(">I", blob, 0)[0]
        nan_blob = (
            blob[: 4 + clf_len_hdr]
            + struct.pack(">4d", float("nan"), 0.0, 0.0, 0.0)
            + struct.pack(">4d", 0.0, 0.0, 0.0, 0.0)
        )
        with pytest.raises(ValueError, match="non-finite"):
            LinearClassifierV101.from_bytes(nan_blob)

    def test_plg04_evaluate_malformed_json_oov_label_precedence_and_dims(
        self,
        tmp_path: Path,
    ) -> None:
        from ai_lifecycle_plugins.primary_cv_v1_0_1 import plugin as p101

        ds_manifest = _make_primary_v101_dataset(tmp_path / "ds", width=16, height=16)

        # Train at custom 8x8 via prepared bundle -> raw evaluate auto-uses 8x8
        prep_path = tmp_path / "prep_8x8.json"
        prep_out = p101.preprocess(
            PreprocessingInput(
                source_data_ref=ArtifactDescriptor(artifact_ref=str(ds_manifest)),
                preprocessing_config={"target_height": 8, "target_width": 8},
                execution_context={
                    "output_target": {
                        "artifact_ref": "local://prep/p8.json",
                        "local_path": str(prep_path),
                    }
                },
            )
        )

        # training_config vs prepared bundle dim conflict rejected
        with pytest.raises(ValueError, match="conflicts"):
            p101.train(
                TrainingInput(
                    prepared_data_ref=prep_out.prepared_data_ref,
                    training_config={"target_height": 16, "epochs": 2},
                    run_context={
                        "prepared_data_local_path": str(prep_path),
                        "output_target": {
                            "artifact_ref": "local://models/bad.bin",
                            "local_path": str(tmp_path / "bad.bin"),
                        },
                    },
                )
            )

        model_path = tmp_path / "model_8x8.bin"
        train_out = p101.train(
            TrainingInput(
                prepared_data_ref=prep_out.prepared_data_ref,
                training_config={"epochs": 50},
                run_context={
                    "prepared_data_local_path": str(prep_path),
                    "output_target": {
                        "artifact_ref": "local://models/m8.bin",
                        "local_path": str(model_path),
                    },
                },
            )
        )
        assert train_out.produced_model_artifact.metadata["target_height"] == 8
        assert train_out.produced_model_artifact.metadata["target_width"] == 8

        # Raw evaluate with evaluation_config={} auto-uses 8x8 + honors Core None sentinel
        raw_eval = p101.evaluate(
            EvaluationInput(
                model_ref=train_out.produced_model_artifact,
                evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(ds_manifest)),
                evaluation_config={},
                evaluation_context={
                    "model_local_path": str(model_path),
                    "evaluation_data_local_path": None,
                },
            )
        )
        assert raw_eval.metrics["accuracy"] == pytest.approx(1.0)

        # Explicit mismatched evaluation_config dims rejected
        with pytest.raises(ValueError, match="does not match"):
            p101.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(ds_manifest)),
                    evaluation_config={"target_height": 16},
                    evaluation_context={"model_local_path": str(model_path)},
                )
            )

        # Prepared bundle vs model dimension mismatch rejected
        bad_dim_prep = json.loads(prep_path.read_text(encoding="utf-8"))
        bad_dim_prep["target_height"] = 16
        bad_dim_prep_path = tmp_path / "prep_bad_dim.json"
        bad_dim_prep_path.write_text(json.dumps(bad_dim_prep), encoding="utf-8")
        with pytest.raises(ValueError, match="do not match"):
            p101.evaluate(
                EvaluationInput(
                    model_ref=train_out.produced_model_artifact,
                    evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(bad_dim_prep_path)),
                    evaluation_context={"model_local_path": str(model_path)},
                )
            )

        # Strict model_local_path key-presence precedence (explicit None/blank fails closed)
        for bad_mlp in (None, "", "   ", 123):
            with pytest.raises(ValueError, match="model_local_path"):
                p101.evaluate(
                    EvaluationInput(
                        model_ref=ArtifactDescriptor(artifact_ref=str(model_path)),
                        evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(ds_manifest)),
                        evaluation_context={"model_local_path": bad_mlp},
                    )
                )

        # Malformed eval payloads raise ValueError (NEVER UnboundLocalError / AttributeError)
        for bad_eval_bytes in (
            b"{invalid json",
            b"\xff\xfe",
            b"[1, 2, 3]",
            b"null",
            b'{"samples": []}',
            json.dumps(
                {
                    "classes": ["dark", "light"],
                    "samples": [
                        {"sample_id": "s0", "label": "unknown_cls", "image_ref": "images/dark.pgm"}
                    ],
                }
            ).encode(),
            json.dumps(
                {
                    "classes": ["dark", "light"],
                    "samples": [{"sample_id": "s0", "label": 123, "image_ref": "images/dark.pgm"}],
                }
            ).encode(),
        ):
            bad_eval = tmp_path / "ds" / "bad_eval.json"
            bad_eval.write_bytes(bad_eval_bytes)
            with pytest.raises(ValueError):
                p101.evaluate(
                    EvaluationInput(
                        model_ref=train_out.produced_model_artifact,
                        evaluation_data_ref=ArtifactDescriptor(artifact_ref=str(bad_eval)),
                        evaluation_context={"model_local_path": str(model_path)},
                    )
                )

        # Raw train honors Core's input_local_path=None sentinel
        raw_model_path = tmp_path / "raw_model.bin"
        raw_train = p101.train(
            TrainingInput(
                dataset_ref=ArtifactDescriptor(artifact_ref=str(ds_manifest)),
                training_config={"epochs": 2},
                run_context={
                    "input_local_path": None,
                    "output_target": {
                        "artifact_ref": "local://models/raw.bin",
                        "local_path": str(raw_model_path),
                    },
                },
            )
        )
        assert raw_model_path.is_file()
        assert raw_train.produced_model_artifact.artifact_hash is not None

    def test_v100_immutability_and_v101_hash_coverage_and_ast(self, tmp_path: Path) -> None:
        import ast
        import shutil

        from ai_lifecycle.plugin_management.artifact_integrity import (
            LocalPluginArtifactHasher,
            compute_path_sha256,
        )

        hasher = LocalPluginArtifactHasher()
        hash_100 = hasher.hash_reference("python://ai_lifecycle_plugins.primary_cv:plugin")
        assert hash_100 == "sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b"

        hash_101 = hasher.hash_reference("python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin")
        assert hash_101.startswith("sha256:") and len(hash_101) == 71
        assert hash_101 != hash_100

        pkg_dir = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "ai_lifecycle_plugins"
            / "primary_cv_v1_0_1"
        )
        py_files = sorted(pkg_dir.glob("*.py"))
        assert {p.name for p in py_files} == {
            "__init__.py",
            "classifier.py",
            "features.py",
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
        for py_name in ("__init__.py", "classifier.py", "features.py", "image_io.py", "plugin.py"):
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
