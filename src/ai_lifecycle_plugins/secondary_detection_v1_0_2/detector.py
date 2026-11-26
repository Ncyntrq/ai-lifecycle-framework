"""Foreground template / contrast detector for 2D bounding-box detection (v1.0.2).

Deterministic sliding-window / region scoring detector hardened with:
- Exact-integer 2D summed-area table (integral image) providing O(1) window mean
  and precomputed luminance plane (replacing O(W^2 H^2) per-window scans).
- Bounded regular-file weights reading via direct os.lstat() + O_NOFOLLOW + fstat
  identity verification.
- Hardened atomic weights writing via direct os.lstat() + exclusive O_CREAT|O_EXCL
  .part open + ownership-tracked cleanup.
- Strict fail-closed fit() and load() validation (dimension, threshold, intensity,
  contrast, positivity, unique class label, and zero-sample consistency invariants).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import stat
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .boxes import BoundingBox
from .image_io import ImageBuffer

# ---------------------------------------------------------------------------
# Constants & Shared File-Safety Primitives (Direct os.lstat() Only)
# ---------------------------------------------------------------------------

_TEMPLATE_SIZE = 8
_WEIGHTS_SCHEMA = "secondary-bbox-detector-v1"
_MAX_IMAGE_DIMENSION = 16_384
_MAX_MANIFEST_BYTES = 16 * 1024 * 1024  # 16 MiB
_MAX_TEMPLATE_BLOB_BYTES = 64 * 1024 * 1024  # 64 MiB
_MAX_WEIGHTS_FILE_BYTES = 64 * 1024 * 1024  # 64 MiB

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_BINARY = getattr(os, "O_BINARY", 0)


def _is_link_or_junction_stat(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_tag = getattr(info, "st_reparse_tag", 0)
    return reparse_tag in (
        getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
        getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
    )


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)


def _lstat_non_link(path: Path, message: str) -> os.stat_result:
    info = os.lstat(path)
    if _is_link_or_junction_stat(info):
        raise ValueError(message)
    return info


def _read_bounded_regular_file(path: Path, max_bytes: int, label: str) -> bytes:
    pre_info = _lstat_non_link(path, f"{label} must not be a symlink or junction")
    if not stat.S_ISREG(pre_info.st_mode):
        raise ValueError(f"{label} must be a regular file")
    if pre_info.st_size > max_bytes:
        raise ValueError(
            f"{label} size ({pre_info.st_size} bytes) exceeds limit ({max_bytes} bytes)"
        )

    fd = os.open(path, os.O_RDONLY | _O_NOFOLLOW | _O_BINARY)
    try:
        fd_info = os.fstat(fd)
        if not stat.S_ISREG(fd_info.st_mode):
            raise ValueError(f"{label} descriptor is not a regular file")
        if _stat_identity(fd_info) != _stat_identity(pre_info):
            raise ValueError(f"{label} changed concurrently during open")
        if fd_info.st_size > max_bytes:
            raise ValueError(f"{label} size exceeds limit ({max_bytes} bytes)")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError(f"{label} grew beyond limit ({max_bytes} bytes) during read")
            chunks.append(chunk)
    finally:
        os.close(fd)

    post_info = _lstat_non_link(path, f"{label} became a symlink or junction during read")
    if not stat.S_ISREG(post_info.st_mode) or _stat_identity(post_info) != _stat_identity(fd_info):
        raise ValueError(f"{label} changed concurrently during read")
    return b"".join(chunks)


def _write_atomic_bytes(target_path: Path, payload: bytes, label: str) -> str:
    """Write payload atomically via exclusive .part file with direct os.lstat() checks."""
    os.makedirs(target_path.parent, exist_ok=True)
    parent_info = _lstat_non_link(
        target_path.parent, f"{label} parent directory must not be a symlink or junction"
    )
    if not stat.S_ISDIR(parent_info.st_mode):
        raise ValueError(f"{label} parent path is not a directory")

    try:
        existing_info = os.lstat(target_path)
    except FileNotFoundError:
        pass
    else:
        if _is_link_or_junction_stat(existing_info):
            raise ValueError(f"{label} target must not be a symlink or junction")
        if not stat.S_ISREG(existing_info.st_mode):
            raise ValueError(f"{label} target must be a regular file")

    part_path = target_path.with_name(target_path.name + ".part")
    try:
        part_existing = os.lstat(part_path)
    except FileNotFoundError:
        pass
    else:
        if _is_link_or_junction_stat(part_existing):
            raise ValueError(f"{label} temporary part path must not be a symlink or junction")
        if not stat.S_ISREG(part_existing.st_mode):
            raise ValueError(f"{label} temporary part path is not a regular file")

    fd: int | None = None
    owned_part = False
    try:
        try:
            fd = os.open(
                part_path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_BINARY,
                0o600,
            )
        except FileExistsError as exc:
            raise ValueError(
                f"{label} temporary part file already exists: {part_path.name}"
            ) from exc
        owned_part = True

        fd_info = os.fstat(fd)
        if not stat.S_ISREG(fd_info.st_mode):
            raise ValueError(f"{label} temporary part descriptor is not a regular file")

        view = memoryview(payload)
        written = 0
        while written < len(payload):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise OSError(f"{label} short write to temporary part file")
            written += n
        os.fsync(fd)
        fd_to_close = fd
        fd = None
        os.close(fd_to_close)

        os.replace(part_path, target_path)
        owned_part = False
    except BaseException:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if owned_part:
            try:
                p_info = os.lstat(part_path)
                if not _is_link_or_junction_stat(p_info) and stat.S_ISREG(p_info.st_mode):
                    os.unlink(part_path)
            except OSError:
                pass
        raise

    return hashlib.sha256(payload).hexdigest()


def _reject_non_finite_json(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant not allowed: {token!r}")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class ClassTemplate:
    """Per-class learned template."""

    class_label: str
    mean_intensity: float  # mean pixel value in [0, 1] within GT boxes
    mean_contrast: float  # mean(inside) - mean(outside), signed in [-1, 1]
    aspect_ratio: float  # canonical w/h prior (median), > 0
    mean_width: float  # mean GT box width in pixels, > 0
    mean_height: float  # mean GT box height in pixels, > 0
    sample_count: int  # number of GT boxes used
    template: list[float] = field(default_factory=list)
    template_width: int = 0
    template_height: int = 0


@dataclass
class DetectorWeights:
    """Serialisable detector state."""

    domain_type: str = "object_detection_2d"
    version: str = "1.0.2"
    image_width: int = 0
    image_height: int = 0
    score_threshold: float = 0.3
    nms_iou_threshold: float = 0.4
    classes: list[ClassTemplate] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Validation & Integral-Image Helpers
# ---------------------------------------------------------------------------


def _require_non_neg_int(value: Any, label: str, *, max_val: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer")
    if max_val is not None and value > max_val:
        raise ValueError(f"{label} ({value}) exceeds maximum ({max_val})")
    return value


def _require_pos_int(value: Any, label: str, *, max_val: int = _MAX_IMAGE_DIMENSION) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    if value > max_val:
        raise ValueError(f"{label} ({value}) exceeds maximum ({max_val})")
    return value


def _require_finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _build_luminance_and_integral(
    img: ImageBuffer,
) -> tuple[list[float], list[int], float, float]:
    """Build flat luminance plane and exact-integer 2D summed-area table in O(W * H).

    Returns ``(lum, sat, scale, global_mean)`` where:
    - ``lum`` has length ``width * height`` with values in ``[0.0, 1.0]``
    - ``sat`` has length ``(height + 1) * (width + 1)`` with exact integer prefix sums
    - ``scale`` is ``255.0`` (grayscale) or ``255000.0`` (RGB ITU-R BT.601 integer scale)
    - ``global_mean`` is the exact image luminance mean in ``[0.0, 1.0]``
    """
    w = _require_pos_int(img.width, "img.width")
    h = _require_pos_int(img.height, "img.height")
    if isinstance(img.channels, bool) or img.channels not in (1, 3):
        raise ValueError(f"Unsupported image channels: {img.channels!r}")
    expected_bytes = w * h * img.channels
    if len(img.pixels) != expected_bytes:
        raise ValueError(
            f"ImageBuffer pixel length mismatch: expected {expected_bytes}, got {len(img.pixels)}"
        )

    pixels = img.pixels
    sat_stride = w + 1
    sat = [0] * ((h + 1) * sat_stride)
    lum = [0.0] * (w * h)

    if img.channels == 1:
        scale = 255.0
        inv_scale = 1.0 / 255.0
        for y in range(h):
            row_sum = 0
            src_row = y * w
            prev_sat_row = y * sat_stride
            curr_sat_row = (y + 1) * sat_stride
            for x in range(w):
                p = pixels[src_row + x]
                lum[src_row + x] = p * inv_scale
                row_sum += p
                sat[curr_sat_row + x + 1] = sat[prev_sat_row + x + 1] + row_sum
    else:
        scale = 255000.0
        inv_scale = 1.0 / 255000.0
        for y in range(h):
            row_sum = 0
            src_row_px = y * w * 3
            lum_row = y * w
            prev_sat_row = y * sat_stride
            curr_sat_row = (y + 1) * sat_stride
            for x in range(w):
                off = src_row_px + x * 3
                p_int = 299 * pixels[off] + 587 * pixels[off + 1] + 114 * pixels[off + 2]
                lum[lum_row + x] = p_int * inv_scale
                row_sum += p_int
                sat[curr_sat_row + x + 1] = sat[prev_sat_row + x + 1] + row_sum

    global_mean = sat[h * sat_stride + w] / (w * h * scale)
    return lum, sat, scale, global_mean


def _region_mean_from_sat(
    sat: list[int],
    width: int,
    height: int,
    scale: float,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
) -> float:
    """Compute exact clamped rectangular region mean in O(1) from integer SAT."""
    x0c = max(0, min(x0, width - 1))
    y0c = max(0, min(y0, height - 1))
    x1c = max(x0c + 1, min(x1, width))
    y1c = max(y0c + 1, min(y1, height))
    stride = width + 1
    area_int = (
        sat[y1c * stride + x1c]
        - sat[y0c * stride + x1c]
        - sat[y1c * stride + x0c]
        + sat[y0c * stride + x0c]
    )
    return area_int / ((x1c - x0c) * (y1c - y0c) * scale)


def _score_region_fast(
    lum: list[float],
    sat: list[int],
    width: int,
    height: int,
    scale: float,
    global_mean: float,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    template: ClassTemplate,
) -> float:
    """Score a candidate region in O(1) window-mean + O(64) template correlation."""
    region_mean = _region_mean_from_sat(sat, width, height, scale, x0, y0, x1, y1)
    intensity_score = 1.0 - abs(region_mean - template.mean_intensity)
    actual_contrast = region_mean - global_mean
    contrast_score = 1.0 - min(1.0, abs(actual_contrast - template.mean_contrast))

    tpl = template.template
    if tpl and len(tpl) == _TEMPLATE_SIZE * _TEMPLATE_SIZE:
        diff_sum = 0.0
        bw = max(1, x1 - x0)
        bh = max(1, y1 - y0)
        sx_coords = [
            max(0, min(x0 + min(int(tx * bw / _TEMPLATE_SIZE), bw - 1), width - 1))
            for tx in range(_TEMPLATE_SIZE)
        ]
        for ty in range(_TEMPLATE_SIZE):
            sy = max(0, min(y0 + min(int(ty * bh / _TEMPLATE_SIZE), bh - 1), height - 1))
            row_off = sy * width
            tpl_off = ty * _TEMPLATE_SIZE
            for tx in range(_TEMPLATE_SIZE):
                diff_sum += abs(lum[row_off + sx_coords[tx]] - tpl[tpl_off + tx])
        template_sim = 1.0 - (diff_sum / (_TEMPLATE_SIZE * _TEMPLATE_SIZE))
        return 0.3 * intensity_score + 0.3 * contrast_score + 0.4 * max(0.0, template_sim)

    return 0.5 * intensity_score + 0.5 * contrast_score


# ---------------------------------------------------------------------------
# Detector
# ---------------------------------------------------------------------------


class BBoxDetector:
    """Sliding-window / integral-image template-correlation detector v1.0.2."""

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
        """Fit detector from a non-empty list of (image, boxes) pairs."""
        valid_w = _require_pos_int(image_width, "BBoxDetector.fit.image_width")
        valid_h = _require_pos_int(image_height, "BBoxDetector.fit.image_height")

        if not images:
            raise ValueError("BBoxDetector.fit: images must be non-empty")
        if len(images) != len(annotations):
            raise ValueError("BBoxDetector.fit: images and annotations length mismatch")

        all_classes_set: set[str] = set()
        for idx, boxes in enumerate(annotations):
            for b_idx, b in enumerate(boxes):
                if not isinstance(b.class_label, str) or not b.class_label.strip():
                    raise ValueError(
                        f"BBoxDetector.fit: annotation[{idx}][{b_idx}] "
                        "class_label must be non-empty"
                    )
                if (
                    not math.isfinite(b.x_min)
                    or not math.isfinite(b.y_min)
                    or not math.isfinite(b.x_max)
                    or not math.isfinite(b.y_max)
                    or b.width <= 0.0
                    or b.height <= 0.0
                ):
                    raise ValueError(
                        f"BBoxDetector.fit: annotation[{idx}][{b_idx}] has invalid box geometry"
                    )
                all_classes_set.add(b.class_label)

        sorted_classes = sorted(all_classes_set)
        if not sorted_classes:
            raise ValueError("BBoxDetector.fit: at least one bounding-box annotation is required")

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
            lum, sat, scale, global_mean = _build_luminance_and_integral(img)
            img_w = img.width
            img_h = img.height
            sat_stride = img_w + 1
            for cls in sorted_classes:
                cls_boxes = [b for b in boxes if b.class_label == cls]
                if not cls_boxes:
                    continue
                inside_int_sum = 0
                inside_pixel_count = 0
                for b in cls_boxes:
                    x0c = max(0, min(int(b.x_min), img_w - 1))
                    y0c = max(0, min(int(b.y_min), img_h - 1))
                    x1c = max(x0c + 1, min(int(b.x_max), img_w))
                    y1c = max(y0c + 1, min(int(b.y_max), img_h))
                    area_int = (
                        sat[y1c * sat_stride + x1c]
                        - sat[y0c * sat_stride + x1c]
                        - sat[y1c * sat_stride + x0c]
                        + sat[y0c * sat_stride + x0c]
                    )
                    inside_int_sum += area_int
                    inside_pixel_count += (x1c - x0c) * (y1c - y0c)

                if inside_pixel_count > 0:
                    im = inside_int_sum / (inside_pixel_count * scale)
                    accum[cls]["inside_mean_sum"] += im
                    accum[cls]["contrast_sum"] += im - global_mean
                    accum[cls]["n_images"] += 1

                for b in cls_boxes:
                    accum[cls]["widths"].append(b.width)
                    accum[cls]["heights"].append(b.height)
                    accum[cls]["n_boxes"] += 1
                    bw = max(1, int(b.x_max) - int(b.x_min))
                    bh = max(1, int(b.y_max) - int(b.y_min))
                    for ty in range(_TEMPLATE_SIZE):
                        sy = max(
                            0,
                            min(
                                int(b.y_min) + min(int(ty * bh / _TEMPLATE_SIZE), bh - 1), img_h - 1
                            ),
                        )
                        row_off = sy * img_w
                        tpl_off = ty * _TEMPLATE_SIZE
                        for tx in range(_TEMPLATE_SIZE):
                            sx = max(
                                0,
                                min(
                                    int(b.x_min) + min(int(tx * bw / _TEMPLATE_SIZE), bw - 1),
                                    img_w - 1,
                                ),
                            )
                            accum[cls]["template"][tpl_off + tx] += lum[row_off + sx]

        new_classes: list[ClassTemplate] = []
        for cls in sorted_classes:
            a = accum[cls]
            n_boxes = a["n_boxes"]
            n_images = max(1, a["n_images"])
            widths = a["widths"]
            heights = a["heights"]
            mean_w = sum(widths) / n_boxes
            mean_h = sum(heights) / n_boxes
            ratios = sorted(w / max(h, 1.0) for w, h in zip(widths, heights, strict=True))
            aspect_ratio = ratios[len(ratios) // 2]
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
            new_classes.append(ct)

        contrasts = [abs(ct.mean_contrast) for ct in new_classes if ct.sample_count > 0]
        score_threshold = (
            max(0.05, min(0.9, (sum(contrasts) / len(contrasts)) * 0.5)) if contrasts else 0.3
        )

        self.weights = DetectorWeights(
            domain_type="object_detection_2d",
            version="1.0.2",
            image_width=valid_w,
            image_height=valid_h,
            score_threshold=score_threshold,
            nms_iou_threshold=self.weights.nms_iou_threshold,
            classes=new_classes,
        )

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
        """Compatibility wrapper scoring a single region via exact-integer SAT."""
        lum, sat, scale, global_mean = _build_luminance_and_integral(img)
        return _score_region_fast(
            lum,
            sat,
            img.width,
            img.height,
            scale,
            global_mean,
            x0,
            y0,
            x1,
            y1,
            template,
        )

    def predict(
        self,
        img: ImageBuffer,
        stride_ratio: float = 0.5,
    ) -> list[BoundingBox]:
        """Run O(W*H + C*n_windows) sliding-window detection via integral image."""
        valid_stride = _require_finite_number(stride_ratio, "BBoxDetector.predict.stride_ratio")
        if valid_stride <= 0.0:
            raise ValueError("BBoxDetector.predict.stride_ratio must be positive")

        lum, sat, scale, global_mean = _build_luminance_and_integral(img)
        img_w = img.width
        img_h = img.height
        score_threshold = self.weights.score_threshold

        boxes: list[BoundingBox] = []
        for ct in self.weights.classes:
            win_w = max(2, int(ct.mean_width))
            win_h = max(2, int(ct.mean_height))
            stride_x = max(1, int(win_w * valid_stride))
            stride_y = max(1, int(win_h * valid_stride))

            x0 = 0
            while x0 + win_w <= img_w:
                y0 = 0
                while y0 + win_h <= img_h:
                    score = _score_region_fast(
                        lum,
                        sat,
                        img_w,
                        img_h,
                        scale,
                        global_mean,
                        x0,
                        y0,
                        x0 + win_w,
                        y0 + win_h,
                        ct,
                    )
                    if score >= score_threshold:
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
        """Validate and save weights atomically via hardened _write_atomic_bytes."""
        _require_finite_number(self.weights.score_threshold, "weights.score_threshold")
        _require_finite_number(self.weights.nms_iou_threshold, "weights.nms_iou_threshold")

        template_parts: list[bytes] = []
        classes_meta: list[dict[str, Any]] = []
        for idx, ct in enumerate(self.weights.classes):
            mean_intensity = _require_finite_number(
                ct.mean_intensity, f"weights.classes[{idx}].mean_intensity"
            )
            mean_contrast = _require_finite_number(
                ct.mean_contrast, f"weights.classes[{idx}].mean_contrast"
            )
            aspect_ratio = _require_finite_number(
                ct.aspect_ratio, f"weights.classes[{idx}].aspect_ratio"
            )
            mean_width = _require_finite_number(ct.mean_width, f"weights.classes[{idx}].mean_width")
            mean_height = _require_finite_number(
                ct.mean_height, f"weights.classes[{idx}].mean_height"
            )
            validated_tpl = [
                _require_finite_number(v, f"weights.classes[{idx}].template[{t_i}]")
                for t_i, v in enumerate(ct.template)
            ]
            tpl_bytes = struct.pack(f">{len(validated_tpl)}f", *validated_tpl)
            template_parts.append(tpl_bytes)
            classes_meta.append(
                {
                    "class_label": ct.class_label,
                    "mean_intensity": mean_intensity,
                    "mean_contrast": mean_contrast,
                    "aspect_ratio": aspect_ratio,
                    "mean_width": mean_width,
                    "mean_height": mean_height,
                    "sample_count": ct.sample_count,
                    "template_width": ct.template_width,
                    "template_height": ct.template_height,
                    "template_len": len(validated_tpl),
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
        manifest_bytes = json.dumps(
            manifest, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        payload = struct.pack(">I", len(manifest_bytes)) + manifest_bytes + template_blob
        return _write_atomic_bytes(target_path, payload, "Detector weights")

    def load(self, source_path: Path) -> None:
        """Load and strictly validate weights via bounded regular-file read (atomic in-memory)."""
        payload = _read_bounded_regular_file(
            source_path, _MAX_WEIGHTS_FILE_BYTES, "Detector weights"
        )
        if len(payload) < 4:
            raise ValueError("Detector weights file too short")

        (manifest_len,) = struct.unpack_from(">I", payload, 0)
        if (
            manifest_len == 0
            or manifest_len > _MAX_MANIFEST_BYTES
            or 4 + manifest_len > len(payload)
        ):
            raise ValueError("Detector weights manifest length is invalid or truncated")

        manifest_bytes = payload[4 : 4 + manifest_len]
        template_blob = payload[4 + manifest_len :]
        try:
            manifest_text = manifest_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Detector weights manifest is not valid UTF-8: {exc}") from exc

        try:
            manifest_raw = json.loads(manifest_text, parse_constant=_reject_non_finite_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Detector weights manifest is not valid JSON: {exc}") from exc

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
        version = manifest.get("version", "1.0.2")
        if not isinstance(version, str) or not version.strip():
            raise ValueError("Detector weights 'version' must be a non-empty string")

        image_width = _require_non_neg_int(
            manifest.get("image_width"),
            "manifest.image_width",
            max_val=_MAX_IMAGE_DIMENSION,
        )
        image_height = _require_non_neg_int(
            manifest.get("image_height"),
            "manifest.image_height",
            max_val=_MAX_IMAGE_DIMENSION,
        )
        score_threshold = _require_finite_number(
            manifest.get("score_threshold"), "manifest.score_threshold"
        )
        if not (0.0 <= score_threshold <= 1.0):
            raise ValueError(
                f"manifest.score_threshold must be in [0.0, 1.0], got {score_threshold}"
            )
        nms_iou_threshold = _require_finite_number(
            manifest.get("nms_iou_threshold"), "manifest.nms_iou_threshold"
        )
        if not (0.0 <= nms_iou_threshold <= 1.0):
            raise ValueError(
                f"manifest.nms_iou_threshold must be in [0.0, 1.0], got {nms_iou_threshold}"
            )

        declared_blob_len = _require_non_neg_int(
            manifest.get("template_blob_len"),
            "manifest.template_blob_len",
            max_val=_MAX_TEMPLATE_BLOB_BYTES,
        )
        if len(template_blob) != declared_blob_len:
            raise ValueError(
                "Detector weights template payload length mismatch: "
                f"expected {declared_blob_len}, got {len(template_blob)}"
            )

        blob_offset = 0
        loaded_classes: list[ClassTemplate] = []
        seen_labels: set[str] = set()
        has_positive_samples = False

        for idx, cm in enumerate(classes_raw):
            if not isinstance(cm, dict):
                raise ValueError(f"Detector class entry {idx} must be a JSON object")

            class_label = cm.get("class_label")
            if not isinstance(class_label, str) or not class_label.strip():
                raise ValueError(
                    f"Detector class entry {idx} 'class_label' must be a non-empty string"
                )
            if class_label in seen_labels:
                raise ValueError(f"Detector weights contain duplicate class_label {class_label!r}")
            seen_labels.add(class_label)

            tpl_len = _require_non_neg_int(cm.get("template_len"), f"classes[{idx}].template_len")
            tpl_w = _require_non_neg_int(cm.get("template_width"), f"classes[{idx}].template_width")
            tpl_h = _require_non_neg_int(
                cm.get("template_height"), f"classes[{idx}].template_height"
            )
            sample_count = _require_non_neg_int(
                cm.get("sample_count"), f"classes[{idx}].sample_count"
            )

            if sample_count > 0:
                has_positive_samples = True
                if tpl_len == 0:
                    raise ValueError(
                        f"Detector class {class_label!r} has sample_count={sample_count} "
                        "but an empty template"
                    )
            elif tpl_len > 0:
                raise ValueError(
                    f"Detector class {class_label!r} has sample_count=0 but non-empty template"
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

            mean_intensity = _require_finite_number(
                cm.get("mean_intensity"), f"classes[{idx}].mean_intensity"
            )
            if not (0.0 <= mean_intensity <= 1.0):
                raise ValueError(
                    f"classes[{idx}].mean_intensity must be in [0.0, 1.0], got {mean_intensity}"
                )
            mean_contrast = _require_finite_number(
                cm.get("mean_contrast"), f"classes[{idx}].mean_contrast"
            )
            if not (-1.0 <= mean_contrast <= 1.0):
                raise ValueError(
                    f"classes[{idx}].mean_contrast must be in [-1.0, 1.0], got {mean_contrast}"
                )
            aspect_ratio = _require_finite_number(
                cm.get("aspect_ratio"), f"classes[{idx}].aspect_ratio"
            )
            if aspect_ratio <= 0.0:
                raise ValueError(f"classes[{idx}].aspect_ratio must be positive")
            mean_width = _require_finite_number(cm.get("mean_width"), f"classes[{idx}].mean_width")
            if mean_width <= 0.0:
                raise ValueError(f"classes[{idx}].mean_width must be positive")
            mean_height = _require_finite_number(
                cm.get("mean_height"), f"classes[{idx}].mean_height"
            )
            if mean_height <= 0.0:
                raise ValueError(f"classes[{idx}].mean_height must be positive")

            ct = ClassTemplate(
                class_label=class_label,
                mean_intensity=mean_intensity,
                mean_contrast=mean_contrast,
                aspect_ratio=aspect_ratio,
                mean_width=mean_width,
                mean_height=mean_height,
                sample_count=sample_count,
                template=template,
                template_width=tpl_w,
                template_height=tpl_h,
            )
            loaded_classes.append(ct)

        if has_positive_samples and (image_width == 0 or image_height == 0):
            raise ValueError(
                "Detector weights with positive sample_count require positive image_width "
                "and image_height"
            )

        if blob_offset != len(template_blob):
            raise ValueError(
                "Detector weights template payload has trailing bytes or size mismatch: "
                f"consumed {blob_offset} of {len(template_blob)} byte(s)"
            )

        self.weights = DetectorWeights(
            domain_type=domain_type,
            version=version,
            image_width=image_width,
            image_height=image_height,
            score_threshold=score_threshold,
            nms_iou_threshold=nms_iou_threshold,
            classes=loaded_classes,
        )
