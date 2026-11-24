"""Foreground template / contrast detector for 2D bounding-box detection (v1.0.1).

Deterministic sliding-window / region scoring detector.

Training computes per-class:
- Mean foreground intensity template (normalized [0,1] pixel mean within GT boxes).
- Mean foreground-background contrast (mean within box minus mean outside box).
- Canonical aspect ratio prior (median w/h across GT boxes for the class).
- Canonical box-size priors (mean width, mean height in pixels).
- Detection score threshold (calibrated from training distributions).

Inference uses a coarse sliding window to generate candidate regions,
scores each region by template correlation, and returns BoundingBox instances
with class labels and scores.

Persistence: JSON manifest + raw float bytes for templates with strict fail-closed
header/manifest/payload-length validation in ``load()``.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .boxes import BoundingBox
from .image_io import ImageBuffer

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class ClassTemplate:
    """Per-class learned template."""

    class_label: str
    mean_intensity: float  # mean pixel value in [0, 1] within GT boxes
    mean_contrast: float  # mean(inside) - mean(outside), signed
    aspect_ratio: float  # canonical w/h prior (median)
    mean_width: float  # mean GT box width in pixels
    mean_height: float  # mean GT box height in pixels
    sample_count: int  # number of GT boxes used
    # Raw template as a list of floats (len = template_pixels)
    template: list[float] = field(default_factory=list)
    template_width: int = 0
    template_height: int = 0


@dataclass
class DetectorWeights:
    """Serialisable detector state."""

    domain_type: str = "object_detection_2d"
    version: str = "1.0.1"
    image_width: int = 0
    image_height: int = 0
    score_threshold: float = 0.3
    nms_iou_threshold: float = 0.4
    classes: list[ClassTemplate] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Validation & Intensity helpers
# ---------------------------------------------------------------------------

_TEMPLATE_SIZE = 8  # internal template resolution (8x8)
_WEIGHTS_SCHEMA = "secondary-bbox-detector-v1"


def _require_non_neg_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer")
    return value


def _require_finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _extract_region_pixels(img: ImageBuffer, x0: int, y0: int, x1: int, y1: int) -> list[float]:
    """Extract and return mean-normalised pixel values from a rectangular region.

    Returns one float per pixel in row-major order, in [0, 1].
    Region is clamped to image bounds.
    """
    x0c = max(0, min(x0, img.width - 1))
    y0c = max(0, min(y0, img.height - 1))
    x1c = max(x0c + 1, min(x1, img.width))
    y1c = max(y0c + 1, min(y1, img.height))

    vals: list[float] = []
    stride = img.width * img.channels
    for ry in range(y0c, y1c):
        for rx in range(x0c, x1c):
            off = ry * stride + rx * img.channels
            # Luminance from first channel (grayscale) or R+G+B weighted sum
            if img.channels == 1:
                v = img.pixels[off] / 255.0
            else:
                r, g, b = img.pixels[off], img.pixels[off + 1], img.pixels[off + 2]
                v = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            vals.append(v)
    return vals


def _image_mean(img: ImageBuffer) -> float:
    """Global mean pixel intensity in [0, 1]."""
    total = 0.0
    if img.channels == 1:
        for b in img.pixels:
            total += b
        return total / (len(img.pixels) * 255.0)
    else:
        n = img.width * img.height
        for i in range(0, len(img.pixels), img.channels):
            r, g, b = img.pixels[i], img.pixels[i + 1], img.pixels[i + 2]
            total += (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
        return total / n


def _build_template(img: ImageBuffer, boxes: list[BoundingBox], class_label: str) -> ClassTemplate:
    """Build a ClassTemplate from one image and its GT boxes for one class."""
    class_boxes = [b for b in boxes if b.class_label == class_label]
    if not class_boxes:
        return ClassTemplate(
            class_label=class_label,
            mean_intensity=0.5,
            mean_contrast=0.0,
            aspect_ratio=1.0,
            mean_width=max(1.0, img.width / 4),
            mean_height=max(1.0, img.height / 4),
            sample_count=0,
        )

    global_mean = _image_mean(img)

    inside_intensities: list[float] = []
    for b in class_boxes:
        inside_intensities.extend(
            _extract_region_pixels(img, int(b.x_min), int(b.y_min), int(b.x_max), int(b.y_max))
        )

    inside_mean = sum(inside_intensities) / len(inside_intensities) if inside_intensities else 0.5
    contrast = inside_mean - global_mean

    widths = [b.width for b in class_boxes]
    heights = [b.height for b in class_boxes]
    mean_w = sum(widths) / len(widths)
    mean_h = sum(heights) / len(heights)
    # Median aspect ratio
    ratios = sorted(w / max(h, 1.0) for w, h in zip(widths, heights, strict=True))
    mid = len(ratios) // 2
    aspect_ratio = ratios[mid]

    # Build a small _TEMPLATE_SIZE x _TEMPLATE_SIZE mean template
    template_pixels: list[float] = [0.0] * (_TEMPLATE_SIZE * _TEMPLATE_SIZE)
    for b in class_boxes:
        bw = max(1, int(b.x_max) - int(b.x_min))
        bh = max(1, int(b.y_max) - int(b.y_min))
        for ty in range(_TEMPLATE_SIZE):
            for tx in range(_TEMPLATE_SIZE):
                sx = int(b.x_min) + min(int(tx * bw / _TEMPLATE_SIZE), bw - 1)
                sy = int(b.y_min) + min(int(ty * bh / _TEMPLATE_SIZE), bh - 1)
                sx = max(0, min(sx, img.width - 1))
                sy = max(0, min(sy, img.height - 1))
                stride = img.width * img.channels
                off = sy * stride + sx * img.channels
                if img.channels == 1:
                    v = img.pixels[off] / 255.0
                else:
                    r, g, b_ch = img.pixels[off], img.pixels[off + 1], img.pixels[off + 2]
                    v = (0.299 * r + 0.587 * g + 0.114 * b_ch) / 255.0
                template_pixels[ty * _TEMPLATE_SIZE + tx] += v
    n = len(class_boxes)
    template_pixels = [v / n for v in template_pixels]

    return ClassTemplate(
        class_label=class_label,
        mean_intensity=inside_mean,
        mean_contrast=contrast,
        aspect_ratio=max(0.1, aspect_ratio),
        mean_width=max(1.0, mean_w),
        mean_height=max(1.0, mean_h),
        sample_count=n,
        template=template_pixels,
        template_width=_TEMPLATE_SIZE,
        template_height=_TEMPLATE_SIZE,
    )


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------


class BBoxDetector:
    """Sliding-window / template-correlation detector."""

    def __init__(self) -> None:
        self.weights = DetectorWeights()

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------

    def fit(
        self,
        images: list[ImageBuffer],
        annotations: list[list[BoundingBox]],
        image_width: int,
        image_height: int,
    ) -> None:
        """Fit detector from a list of (image, boxes) pairs.

        All images are assumed to be pre-resized to (image_width, image_height).
        """
        self.weights.image_width = image_width
        self.weights.image_height = image_height

        # Collect all class labels deterministically
        all_classes_set: set[str] = set()
        for boxes in annotations:
            for b in boxes:
                all_classes_set.add(b.class_label)
        sorted_classes = sorted(all_classes_set)

        # Build per-class templates by aggregating across all images
        accum: dict[str, dict[str, Any]] = {}

        for cls in sorted_classes:
            accum[cls] = {
                "inside_mean_sum": 0.0,
                "contrast_sum": 0.0,
                "widths": [],
                "heights": [],
                "template": [0.0] * (_TEMPLATE_SIZE * _TEMPLATE_SIZE),
                "n_boxes": 0,
                "n_images": 0,
            }

        for img, boxes in zip(images, annotations, strict=True):
            global_mean = _image_mean(img)
            for cls in sorted_classes:
                cls_boxes = [b for b in boxes if b.class_label == cls]
                if not cls_boxes:
                    continue
                inside_vals: list[float] = []
                for b in cls_boxes:
                    inside_vals.extend(
                        _extract_region_pixels(
                            img, int(b.x_min), int(b.y_min), int(b.x_max), int(b.y_max)
                        )
                    )
                if inside_vals:
                    im = sum(inside_vals) / len(inside_vals)
                    accum[cls]["inside_mean_sum"] += im
                    accum[cls]["contrast_sum"] += im - global_mean
                    accum[cls]["n_images"] += 1
                for b in cls_boxes:
                    accum[cls]["widths"].append(b.width)
                    accum[cls]["heights"].append(b.height)
                    accum[cls]["n_boxes"] += 1
                    # Template accumulation
                    bw = max(1, int(b.x_max) - int(b.x_min))
                    bh = max(1, int(b.y_max) - int(b.y_min))
                    for ty in range(_TEMPLATE_SIZE):
                        for tx in range(_TEMPLATE_SIZE):
                            sx = int(b.x_min) + min(int(tx * bw / _TEMPLATE_SIZE), bw - 1)
                            sy = int(b.y_min) + min(int(ty * bh / _TEMPLATE_SIZE), bh - 1)
                            sx = max(0, min(sx, img.width - 1))
                            sy = max(0, min(sy, img.height - 1))
                            stride = img.width * img.channels
                            off = sy * stride + sx * img.channels
                            if img.channels == 1:
                                v = img.pixels[off] / 255.0
                            else:
                                r, g, bch = (
                                    img.pixels[off],
                                    img.pixels[off + 1],
                                    img.pixels[off + 2],
                                )
                                v = (0.299 * r + 0.587 * g + 0.114 * bch) / 255.0
                            accum[cls]["template"][ty * _TEMPLATE_SIZE + tx] += v

        self.weights.classes = []
        for cls in sorted_classes:
            a = accum[cls]
            n_boxes = a["n_boxes"]
            n_images = max(1, a["n_images"])
            if n_boxes == 0:
                ct = ClassTemplate(
                    class_label=cls,
                    mean_intensity=0.5,
                    mean_contrast=0.0,
                    aspect_ratio=1.0,
                    mean_width=max(1.0, image_width / 4),
                    mean_height=max(1.0, image_height / 4),
                    sample_count=0,
                )
            else:
                widths = a["widths"]
                heights = a["heights"]
                mean_w = sum(widths) / n_boxes
                mean_h = sum(heights) / n_boxes
                ratios = sorted(w / max(h, 1.0) for w, h in zip(widths, heights, strict=True))
                mid = len(ratios) // 2
                aspect_ratio = ratios[mid]
                template = [v / n_boxes for v in a["template"]]
                ct = ClassTemplate(
                    class_label=cls,
                    mean_intensity=a["inside_mean_sum"] / n_images,
                    mean_contrast=a["contrast_sum"] / n_images,
                    aspect_ratio=max(0.1, aspect_ratio),
                    mean_width=max(1.0, mean_w),
                    mean_height=max(1.0, mean_h),
                    sample_count=n_boxes,
                    template=template,
                    template_width=_TEMPLATE_SIZE,
                    template_height=_TEMPLATE_SIZE,
                )
            self.weights.classes.append(ct)

        # Score threshold: mean of per-class contrast magnitudes * calibration factor
        contrasts = [abs(ct.mean_contrast) for ct in self.weights.classes if ct.sample_count > 0]
        if contrasts:
            avg_contrast = sum(contrasts) / len(contrasts)
            self.weights.score_threshold = max(0.05, min(0.9, avg_contrast * 0.5))
        else:
            self.weights.score_threshold = 0.3

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def _score_region(
        self,
        img: ImageBuffer,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        template: ClassTemplate,
    ) -> float:
        """Score a region against a class template using normalised correlation."""
        region_vals = _extract_region_pixels(img, x0, y0, x1, y1)
        if not region_vals:
            return 0.0
        region_mean = sum(region_vals) / len(region_vals)
        # Intensity proximity
        intensity_score = 1.0 - abs(region_mean - template.mean_intensity)
        # Contrast alignment
        global_mean = _image_mean(img)
        actual_contrast = region_mean - global_mean
        contrast_score = 1.0 - min(1.0, abs(actual_contrast - template.mean_contrast))

        # Template correlation if template is present
        if template.template and len(template.template) == _TEMPLATE_SIZE * _TEMPLATE_SIZE:
            diff_sum = 0.0
            bw = max(1, x1 - x0)
            bh = max(1, y1 - y0)
            stride = img.width * img.channels
            for ty in range(_TEMPLATE_SIZE):
                for tx in range(_TEMPLATE_SIZE):
                    sx = x0 + min(int(tx * bw / _TEMPLATE_SIZE), bw - 1)
                    sy = y0 + min(int(ty * bh / _TEMPLATE_SIZE), bh - 1)
                    sx = max(0, min(sx, img.width - 1))
                    sy = max(0, min(sy, img.height - 1))
                    off = sy * stride + sx * img.channels
                    if img.channels == 1:
                        pv = img.pixels[off] / 255.0
                    else:
                        r, g, bch = img.pixels[off], img.pixels[off + 1], img.pixels[off + 2]
                        pv = (0.299 * r + 0.587 * g + 0.114 * bch) / 255.0
                    diff_sum += abs(pv - template.template[ty * _TEMPLATE_SIZE + tx])
            template_sim = 1.0 - (diff_sum / (_TEMPLATE_SIZE * _TEMPLATE_SIZE))
            return 0.3 * intensity_score + 0.3 * contrast_score + 0.4 * max(0.0, template_sim)

        return 0.5 * intensity_score + 0.5 * contrast_score

    def predict(
        self,
        img: ImageBuffer,
        stride_ratio: float = 0.5,
    ) -> list[BoundingBox]:
        """Run sliding-window detection and return raw (pre-NMS) candidates."""
        boxes: list[BoundingBox] = []
        for ct in self.weights.classes:
            # Window size from class priors
            win_w = max(2, int(ct.mean_width))
            win_h = max(2, int(ct.mean_height))
            stride_x = max(1, int(win_w * stride_ratio))
            stride_y = max(1, int(win_h * stride_ratio))

            x0 = 0
            while x0 + win_w <= img.width:
                y0 = 0
                while y0 + win_h <= img.height:
                    score = self._score_region(img, x0, y0, x0 + win_w, y0 + win_h, ct)
                    if score >= self.weights.score_threshold:
                        boxes.append(
                            BoundingBox(
                                x_min=float(x0),
                                y_min=float(y0),
                                x_max=float(x0 + win_w),
                                y_max=float(y0 + win_h),
                                class_label=ct.class_label,
                                score=score,
                            )
                        )
                    y0 += stride_y
                x0 += stride_x

        return boxes

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self, target_path: Path) -> str:
        """Save weights atomically to target_path; return sha256 hex of saved bytes."""
        target_path.parent.mkdir(parents=True, exist_ok=True)

        # Encode templates as packed float bytes, one per class
        template_parts: list[bytes] = []
        classes_meta: list[dict[str, Any]] = []
        for ct in self.weights.classes:
            tpl_bytes = struct.pack(f">{len(ct.template)}f", *ct.template)
            template_parts.append(tpl_bytes)
            classes_meta.append(
                {
                    "class_label": ct.class_label,
                    "mean_intensity": ct.mean_intensity,
                    "mean_contrast": ct.mean_contrast,
                    "aspect_ratio": ct.aspect_ratio,
                    "mean_width": ct.mean_width,
                    "mean_height": ct.mean_height,
                    "sample_count": ct.sample_count,
                    "template_width": ct.template_width,
                    "template_height": ct.template_height,
                    "template_len": len(ct.template),
                }
            )

        template_blob = b"".join(template_parts)
        manifest: dict[str, Any] = {
            "schema": _WEIGHTS_SCHEMA,
            "domain_type": self.weights.domain_type,
            "version": self.weights.version,
            "image_width": self.weights.image_width,
            "image_height": self.weights.image_height,
            "score_threshold": self.weights.score_threshold,
            "nms_iou_threshold": self.weights.nms_iou_threshold,
            "classes": classes_meta,
            "template_blob_len": len(template_blob),
        }
        manifest_bytes = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        # Format: 4-byte big-endian manifest length, manifest JSON, template blob
        payload = struct.pack(">I", len(manifest_bytes)) + manifest_bytes + template_blob

        part_path = target_path.with_name(target_path.name + ".part")
        with part_path.open("wb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(part_path, target_path)

        return hashlib.sha256(payload).hexdigest()

    def load(self, source_path: Path) -> None:
        """Load and strictly validate weights from source_path (atomic in-memory)."""
        payload = source_path.read_bytes()
        if len(payload) < 4:
            raise ValueError("Detector weights file too short")

        (manifest_len,) = struct.unpack_from(">I", payload, 0)
        if manifest_len == 0 or 4 + manifest_len > len(payload):
            raise ValueError("Detector weights manifest length is invalid or truncated")

        manifest_bytes = payload[4 : 4 + manifest_len]
        template_blob = payload[4 + manifest_len :]
        manifest_raw = json.loads(manifest_bytes.decode("utf-8"))
        if not isinstance(manifest_raw, dict):
            raise ValueError("Detector weights manifest must be a JSON object")
        manifest: dict[str, Any] = manifest_raw

        if manifest.get("schema") != _WEIGHTS_SCHEMA:
            raise ValueError(f"Unsupported detector weights schema: {manifest.get('schema')!r}")

        classes_raw = manifest.get("classes")
        if not isinstance(classes_raw, list):
            raise ValueError("Detector weights manifest 'classes' must be a list")

        domain_type = manifest.get("domain_type", "object_detection_2d")
        if not isinstance(domain_type, str) or not domain_type.strip():
            raise ValueError("Detector weights 'domain_type' must be a non-empty string")
        version = manifest.get("version", "1.0.1")
        if not isinstance(version, str) or not version.strip():
            raise ValueError("Detector weights 'version' must be a non-empty string")

        image_width = _require_non_neg_int(manifest.get("image_width"), "manifest.image_width")
        image_height = _require_non_neg_int(manifest.get("image_height"), "manifest.image_height")
        score_threshold = _require_finite_number(
            manifest.get("score_threshold"), "manifest.score_threshold"
        )
        nms_iou_threshold = _require_finite_number(
            manifest.get("nms_iou_threshold"), "manifest.nms_iou_threshold"
        )

        declared_blob_len = _require_non_neg_int(
            manifest.get("template_blob_len"), "manifest.template_blob_len"
        )
        if len(template_blob) != declared_blob_len:
            raise ValueError(
                "Detector weights template payload length mismatch: "
                f"expected {declared_blob_len}, got {len(template_blob)}"
            )

        blob_offset = 0
        loaded_classes: list[ClassTemplate] = []
        for idx, cm in enumerate(classes_raw):
            if not isinstance(cm, dict):
                raise ValueError(f"Detector class entry {idx} must be a JSON object")

            class_label = cm.get("class_label")
            if not isinstance(class_label, str):
                raise ValueError(f"Detector class entry {idx} 'class_label' must be a string")

            tpl_len = _require_non_neg_int(cm.get("template_len"), f"classes[{idx}].template_len")
            tpl_w = _require_non_neg_int(cm.get("template_width"), f"classes[{idx}].template_width")
            tpl_h = _require_non_neg_int(
                cm.get("template_height"), f"classes[{idx}].template_height"
            )
            sample_count = _require_non_neg_int(
                cm.get("sample_count"), f"classes[{idx}].sample_count"
            )

            if sample_count > 0 and tpl_len == 0:
                raise ValueError(
                    f"Detector class {class_label!r} has sample_count={sample_count} "
                    "but an empty template"
                )
            if (tpl_len > 0 or tpl_w > 0 or tpl_h > 0) and tpl_len != tpl_w * tpl_h:
                raise ValueError(
                    f"Detector class {class_label!r} template_len ({tpl_len}) != "
                    f"template_width*template_height ({tpl_w * tpl_h})"
                )

            byte_len = tpl_len * 4
            if blob_offset + byte_len > len(template_blob):
                raise ValueError(
                    f"Detector weights template payload is truncated for class {class_label!r}"
                )

            if tpl_len > 0:
                template = list(struct.unpack_from(f">{tpl_len}f", template_blob, blob_offset))
                if not all(math.isfinite(v) for v in template):
                    raise ValueError(
                        "Detector template contains non-finite float value "
                        f"for class {class_label!r}"
                    )
            else:
                template = []
            blob_offset += byte_len

            ct = ClassTemplate(
                class_label=class_label,
                mean_intensity=_require_finite_number(
                    cm.get("mean_intensity"), f"classes[{idx}].mean_intensity"
                ),
                mean_contrast=_require_finite_number(
                    cm.get("mean_contrast"), f"classes[{idx}].mean_contrast"
                ),
                aspect_ratio=_require_finite_number(
                    cm.get("aspect_ratio"), f"classes[{idx}].aspect_ratio"
                ),
                mean_width=_require_finite_number(
                    cm.get("mean_width"), f"classes[{idx}].mean_width"
                ),
                mean_height=_require_finite_number(
                    cm.get("mean_height"), f"classes[{idx}].mean_height"
                ),
                sample_count=sample_count,
                template=template,
                template_width=tpl_w,
                template_height=tpl_h,
            )
            loaded_classes.append(ct)

        if blob_offset != len(template_blob):
            raise ValueError(
                "Detector weights template payload has trailing bytes or size mismatch: "
                f"consumed {blob_offset} of {len(template_blob)} byte(s)"
            )

        # Commit atomically only after full structural and numeric validation succeeds.
        self.weights = DetectorWeights(
            domain_type=domain_type,
            version=version,
            image_width=image_width,
            image_height=image_height,
            score_threshold=score_threshold,
            nms_iou_threshold=nms_iou_threshold,
            classes=loaded_classes,
        )
