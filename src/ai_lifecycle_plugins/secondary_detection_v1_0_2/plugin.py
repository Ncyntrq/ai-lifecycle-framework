"""SecondaryDetectionPluginV102 — Hardened 2D Bounding-Box Detection v1.0.2.

Plugin ID:  secondary-bbox-detector
Version:    1.0.2
Domain:     object_detection_2d
Entrypoint: python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin

Implements the DomainPlugin Protocol using 100% Python 3.12 stdlib +
ai_lifecycle.domain_contract + intra-package relative modules. Zero imports of
ai_lifecycle.infrastructure, SQLAlchemy, sibling plugins, or third-party packages.
"""

from __future__ import annotations

import json
import math
import os
import stat
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    CombinationRule,
    ComparisonOperator,
    EvaluationInput,
    EvaluationOutput,
    PluginCapability,
    PluginMetadata,
    PreprocessingInput,
    PreprocessingOutput,
    QualityGateCondition,
    QualityGatePolicySpec,
    TrainingInput,
    TrainingOutput,
    ValidationInput,
    ValidationOutput,
)

from .boxes import (
    BoundingBox,
    compute_detection_metrics,
    nms,
    scale_boxes,
)
from .detector import (
    BBoxDetector,
    _is_link_or_junction_stat,
    _lstat_non_link,
    _read_bounded_regular_file,
    _reject_non_finite_json,
    _stat_identity,
    _write_atomic_bytes,
)
from .image_io import (
    ImageBuffer,
    read_pgm,
    read_png,
    resize_image,
    write_pgm,
    write_png,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_PLUGIN_ID = "secondary-bbox-detector"
_PLUGIN_VERSION = "1.0.2"
_DOMAIN_TYPE = "object_detection_2d"
_POLICY_ID = "secondary-detection-default-gate"
_POLICY_VERSION = "1.0.2"

_DEFAULT_TARGET_WIDTH = 64
_DEFAULT_TARGET_HEIGHT = 64
_DEFAULT_NMS_THRESHOLD = 0.4
_DEFAULT_IOU_THRESHOLD = 0.5
_MAX_IMAGE_DIMENSION = 16_384

_MAX_MANIFEST_BYTES = 16 * 1024 * 1024  # 16 MiB
_MAX_IMAGE_FILE_BYTES = 64 * 1024 * 1024  # 64 MiB
_MAX_PREPARED_BUNDLE_BYTES = 128 * 1024 * 1024  # 128 MiB

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_BINARY = getattr(os, "O_BINARY", 0)


# ---------------------------------------------------------------------------
# Direct os.lstat() Dataset Image Confinement
# ---------------------------------------------------------------------------


def _validate_relative_image_ref(image_ref: object) -> tuple[str, ...]:
    if not isinstance(image_ref, str):
        raise ValueError(f"image_ref must be a string, got {type(image_ref).__name__}")
    if not image_ref or image_ref != image_ref.strip():
        raise ValueError("image_ref must be a non-empty string without surrounding whitespace")
    if "\x00" in image_ref or any(ord(ch) < 32 or ord(ch) == 0x7F for ch in image_ref):
        raise ValueError("image_ref must not contain control characters or NUL bytes")
    if "://" in image_ref or ":" in image_ref:
        raise ValueError("image_ref must be a relative path without URI scheme or drive prefix")
    if "\\" in image_ref or image_ref.startswith("/") or image_ref.endswith("/"):
        raise ValueError("image_ref must use relative POSIX '/' separators inside dataset root")
    parts = tuple(image_ref.split("/"))
    for part in parts:
        if part in {"", ".", ".."}:
            raise ValueError(f"image_ref contains forbidden path segment {part!r}")
    if Path(image_ref).is_absolute():
        raise ValueError("image_ref must not be an absolute path")
    return parts


def _read_confined_image_bytes(manifest_dir: Path, image_ref: object) -> tuple[Path, bytes]:
    parts = _validate_relative_image_ref(image_ref)

    root_info = _lstat_non_link(
        manifest_dir, "Dataset root directory must not be a symlink or junction"
    )
    if not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("Dataset root path is not a directory")
    resolved_root = manifest_dir.resolve(strict=True)

    current = resolved_root
    for segment in parts[:-1]:
        current = current / segment
        seg_info = _lstat_non_link(
            current,
            f"Image directory segment {segment!r} must not be a symlink or junction",
        )
        if not stat.S_ISDIR(seg_info.st_mode):
            raise ValueError(f"Image parent path segment {segment!r} is not a directory")
        resolved_seg = current.resolve(strict=True)
        if not resolved_seg.is_relative_to(resolved_root):
            raise ValueError("Image directory path escapes dataset root")

    leaf = current / parts[-1]
    pre_info = _lstat_non_link(leaf, "Image path must not be a symlink or junction")
    if not stat.S_ISREG(pre_info.st_mode):
        raise ValueError("Image path must reference a regular file")
    resolved_leaf = leaf.resolve(strict=True)
    if not resolved_leaf.is_relative_to(resolved_root):
        raise ValueError("Image path escapes dataset root")
    if pre_info.st_size > _MAX_IMAGE_FILE_BYTES:
        raise ValueError(
            f"Image file size ({pre_info.st_size} bytes) exceeds limit "
            f"({_MAX_IMAGE_FILE_BYTES} bytes)"
        )

    fd = os.open(leaf, os.O_RDONLY | _O_NOFOLLOW | _O_BINARY)
    try:
        fd_info = os.fstat(fd)
        if not stat.S_ISREG(fd_info.st_mode):
            raise ValueError("Opened image descriptor is not a regular file")
        if _stat_identity(fd_info) != _stat_identity(pre_info):
            raise ValueError("Image file changed concurrently during open")
        if fd_info.st_size > _MAX_IMAGE_FILE_BYTES:
            raise ValueError("Image file size exceeds allowed limit")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > _MAX_IMAGE_FILE_BYTES:
                raise ValueError("Image file grew beyond allowed size limit during read")
            chunks.append(chunk)
    finally:
        os.close(fd)

    post_info = _lstat_non_link(leaf, "Image path became a symlink or junction during read")
    if not stat.S_ISREG(post_info.st_mode) or _stat_identity(post_info) != _stat_identity(fd_info):
        raise ValueError("Image file changed concurrently during read")

    return resolved_leaf, b"".join(chunks)


# ---------------------------------------------------------------------------
# Strict JSON, Path, Image & Annotation Validation Helpers
# ---------------------------------------------------------------------------


def _load_strict_json_object(path: Path, *, max_bytes: int, label: str) -> dict[str, Any]:
    raw = _read_bounded_regular_file(path, max_bytes, label)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label} is not valid UTF-8: {exc}") from exc
    try:
        data = json.loads(text, parse_constant=_reject_non_finite_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{label} must be a JSON object, got {type(data).__name__}")
    return {str(k): v for k, v in data.items()}


def _require_non_blank_str(raw: object, label: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"{label} must be a non-empty string.")
    return raw.strip()


def _resolve_path_candidates(
    candidates: Sequence[tuple[str, bool, object, bool]],
) -> Path:
    """Resolve first present path candidate, honoring Core None sentinels when allowed."""
    for label, present, value, allow_none in candidates:
        if not present:
            continue
        if value is None and allow_none:
            continue
        return Path(_require_non_blank_str(value, label))
    raise ValueError("No valid local file path could be resolved.")


def _require_local_path(context: Mapping[str, Any], key: str = "output_target") -> tuple[str, Path]:
    """Extract (artifact_ref, local_path) from an execution/run context mapping."""
    raw = context.get(key)
    if not isinstance(raw, Mapping):
        raise ValueError(f"Context must provide mapping '{key}'")
    artifact_ref = _require_non_blank_str(raw.get("artifact_ref"), f"'{key}.artifact_ref'")
    local_path = _require_non_blank_str(raw.get("local_path"), f"'{key}.local_path'")
    return artifact_ref, Path(local_path)


def _require_pos_int(value: Any, label: str, *, max_val: int = _MAX_IMAGE_DIMENSION) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    if value > max_val:
        raise ValueError(f"{label} ({value}) exceeds maximum ({max_val})")
    return value


def _require_finite_coord(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _require_unit_threshold(value: Any, label: str) -> float:
    result = _require_finite_coord(value, label)
    if not (0.0 <= result <= 1.0):
        raise ValueError(f"{label} must be in [0.0, 1.0], got {result}")
    return result


def _validate_non_empty_classes(raw: Any, label: str) -> list[str]:
    if not isinstance(raw, list) or len(raw) == 0:
        raise ValueError(f"{label} must be a non-empty list of strings")
    classes: list[str] = []
    seen: set[str] = set()
    for idx, item in enumerate(raw):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{label}[{idx}] must be a non-empty string")
        if item in seen:
            raise ValueError(f"{label} contains duplicate class {item!r}")
        seen.add(item)
        classes.append(item)
    return classes


def _decode_image_bytes(data: bytes, source_label: str) -> tuple[ImageBuffer, str]:
    """Decode PGM (P5) or PNG image bytes strictly by magic signature."""
    if data[:8] == _PNG_MAGIC:
        return read_png(data), "png"
    if data[:2] == b"P5":
        return read_pgm(data), "pgm"
    raise ValueError(f"Unsupported image format in {source_label}")


def _decode_prepared_image(sample: Mapping[str, Any]) -> ImageBuffer:
    """Reconstruct an ImageBuffer strictly from a prepared sample dict."""
    fmt = sample.get("image_format")
    if fmt not in ("pgm", "png"):
        raise ValueError(f"Unsupported or missing prepared image_format: {fmt!r}")
    hex_str = sample.get("image_bytes_b64")
    if not isinstance(hex_str, str) or not hex_str:
        raise ValueError("Prepared sample 'image_bytes_b64' must be a non-empty hex string")
    if len(hex_str) > 2 * _MAX_IMAGE_FILE_BYTES:
        raise ValueError("Prepared sample 'image_bytes_b64' exceeds maximum allowed size")
    try:
        raw = bytes.fromhex(hex_str)
    except ValueError as exc:
        raise ValueError(f"Prepared sample 'image_bytes_b64' is not valid hex: {exc}") from exc
    if fmt == "png":
        return read_png(raw)
    return read_pgm(raw)


def _parse_validated_boxes(
    boxes_raw: Any,
    *,
    img_w: int,
    img_h: int,
    context_label: str,
    allowed_classes: set[str] | None = None,
) -> list[BoundingBox]:
    """Strictly parse and validate bounding boxes within [0..img_w] x [0..img_h]."""
    if not isinstance(boxes_raw, list):
        raise ValueError(f"{context_label}: 'boxes' must be a list")
    parsed: list[BoundingBox] = []
    for idx, b in enumerate(boxes_raw):
        if not isinstance(b, dict):
            raise ValueError(f"{context_label}, box {idx}: must be a JSON object")
        for key in ("x_min", "y_min", "x_max", "y_max"):
            if key not in b:
                raise ValueError(f"{context_label}, box {idx}: missing required key {key!r}")
        x_min = _require_finite_coord(b["x_min"], f"{context_label}, box {idx} 'x_min'")
        y_min = _require_finite_coord(b["y_min"], f"{context_label}, box {idx} 'y_min'")
        x_max = _require_finite_coord(b["x_max"], f"{context_label}, box {idx} 'x_max'")
        y_max = _require_finite_coord(b["y_max"], f"{context_label}, box {idx} 'y_max'")
        if not (0.0 <= x_min < x_max <= img_w):
            raise ValueError(
                f"{context_label}, box {idx}: invalid x geometry "
                f"(x_min={x_min}, x_max={x_max}, width={img_w})"
            )
        if not (0.0 <= y_min < y_max <= img_h):
            raise ValueError(
                f"{context_label}, box {idx}: invalid y geometry "
                f"(y_min={y_min}, y_max={y_max}, height={img_h})"
            )
        if "class_label" not in b:
            raise ValueError(f"{context_label}, box {idx}: missing 'class_label'")
        cls = b["class_label"]
        if not isinstance(cls, str) or not cls.strip():
            raise ValueError(
                f"{context_label}, box {idx}: 'class_label' must be a non-empty string"
            )
        if allowed_classes is not None and cls not in allowed_classes:
            raise ValueError(
                f"{context_label}, box {idx}: class_label {cls!r} not in declared "
                f"classes {sorted(allowed_classes)}"
            )
        parsed.append(
            BoundingBox(
                x_min=x_min,
                y_min=y_min,
                x_max=x_max,
                y_max=y_max,
                class_label=cls,
            )
        )
    return parsed


def _load_detector_weights(
    model_ref: ArtifactDescriptor,
    evaluation_context: Mapping[str, Any],
) -> BBoxDetector:
    """Resolve model weights via strict key-presence precedence and direct os.lstat()."""
    if "model_local_path" in evaluation_context:
        candidate_path = Path(
            _require_non_blank_str(
                evaluation_context["model_local_path"],
                "evaluation_context['model_local_path']",
            )
        )
    elif "weights_path" in model_ref.metadata:
        candidate_path = Path(
            _require_non_blank_str(
                model_ref.metadata["weights_path"],
                "model_ref.metadata['weights_path']",
            )
        )
    else:
        candidate_path = Path(
            _require_non_blank_str(model_ref.artifact_ref, "model_ref.artifact_ref")
        )

    info = _lstat_non_link(candidate_path, "Model weights path must not be a symlink or junction")
    detector = BBoxDetector()
    if stat.S_ISDIR(info.st_mode):
        detector.load(candidate_path / "weights.bin")
    elif stat.S_ISREG(info.st_mode):
        detector.load(candidate_path)
    else:
        raise ValueError("Model weights path must be a regular file or directory")
    return detector


# ---------------------------------------------------------------------------
# Plugin implementation
# ---------------------------------------------------------------------------


class SecondaryDetectionPluginV102:
    """Hardened 2D Bounding-Box Detection plugin v1.0.2."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            plugin_id=_PLUGIN_ID,
            name="Secondary 2D Bounding-Box Detector",
            version=_PLUGIN_VERSION,
            domain_type=_DOMAIN_TYPE,
            capabilities=frozenset(
                {
                    PluginCapability.VALIDATION,
                    PluginCapability.PREPROCESSING,
                    PluginCapability.TRAINING,
                    PluginCapability.EVALUATION,
                    PluginCapability.QUALITY_GATE_POLICY,
                }
            ),
        )

    # ------------------------------------------------------------------
    # validate
    # ------------------------------------------------------------------

    def validate(self, input: ValidationInput) -> ValidationOutput:
        """Validate dataset manifest, confined images, and box annotations safely.

        Never raises uncaught exceptions on malformed manifests, bad paths,
        symlink/junction escapes, or hostile images; always returns
        ``ValidationOutput(valid=False, violations=...)`` so Core transitions
        to ``WorkflowState.VALIDATION_FAILED``.
        """
        violations: list[str] = []
        warnings: list[str] = []

        dataset_ref = input.dataset_ref or input.artifact_ref
        if dataset_ref is None:
            return ValidationOutput(
                valid=False,
                violations=("No dataset_ref or artifact_ref provided.",),
                warnings=(),
                summary="Validation failed: no input reference.",
                output_metadata={"plugin_id": _PLUGIN_ID, "plugin_version": _PLUGIN_VERSION},
            )

        ctx = input.validation_context
        try:
            manifest_path = _resolve_path_candidates(
                (
                    (
                        "validation_context['dataset_local_path']",
                        "dataset_local_path" in ctx,
                        ctx.get("dataset_local_path"),
                        True,
                    ),
                    (
                        "dataset_ref.metadata['local_path']",
                        "local_path" in dataset_ref.metadata,
                        dataset_ref.metadata.get("local_path"),
                        True,
                    ),
                    ("dataset_ref.artifact_ref", True, dataset_ref.artifact_ref, False),
                )
            )
            manifest = _load_strict_json_object(
                manifest_path, max_bytes=_MAX_MANIFEST_BYTES, label="Dataset manifest"
            )
        except Exception as exc:
            return ValidationOutput(
                valid=False,
                violations=(f"Cannot read dataset manifest: {exc}",),
                warnings=(),
                summary="Validation failed: unreadable manifest.",
                output_metadata={"plugin_id": _PLUGIN_ID, "plugin_version": _PLUGIN_VERSION},
            )

        manifest_dir = manifest_path.parent
        raw_samples = manifest.get("samples")
        raw_classes = manifest.get("classes")

        sample_list: list[Any] = []
        if not isinstance(raw_samples, list):
            violations.append("'samples' must be a list.")
        elif len(raw_samples) == 0:
            violations.append("Dataset contains no samples.")
        else:
            sample_list = raw_samples

        classes_declared: set[str] = set()
        if not isinstance(raw_classes, list):
            violations.append("'classes' must be a list.")
        elif len(raw_classes) == 0:
            violations.append("Manifest declares no classes.")
        else:
            for c_idx, cls_entry in enumerate(raw_classes):
                if not isinstance(cls_entry, str) or not cls_entry.strip():
                    violations.append(f"Class entry [{c_idx}] must be a non-empty string.")
                elif cls_entry in classes_declared:
                    violations.append(f"Duplicate class declared: {cls_entry!r}.")
                else:
                    classes_declared.add(cls_entry)

        class_box_counts: dict[str, int] = {c: 0 for c in classes_declared}
        total_valid_boxes = 0

        for s_idx, sample in enumerate(sample_list):
            if not isinstance(sample, dict):
                violations.append(f"Sample [{s_idx}]: must be a JSON object.")
                continue

            raw_sid = sample.get("sample_id")
            sid = raw_sid if isinstance(raw_sid, str) and raw_sid.strip() else f"[{s_idx}]"

            if "image_ref" not in sample or sample.get("image_ref") is None:
                violations.append(f"Sample {sid!r}: missing 'image_ref'.")
                continue

            try:
                _, img_bytes = _read_confined_image_bytes(manifest_dir, sample.get("image_ref"))
            except (OSError, ValueError) as exc:
                violations.append(f"Sample {sid!r}: cannot read image: {exc}")
                continue

            try:
                img, _ = _decode_image_bytes(img_bytes, f"sample {sid!r}")
                img_w, img_h = img.width, img.height
            except ValueError as exc:
                violations.append(f"Sample {sid!r}: cannot decode image: {exc}")
                continue

            if "boxes" not in sample:
                violations.append(f"Sample {sid!r}: missing 'boxes'.")
                continue
            boxes = sample.get("boxes")
            if not isinstance(boxes, list):
                violations.append(f"Sample {sid!r}: 'boxes' must be a list.")
                continue

            for idx, b in enumerate(boxes):
                if not isinstance(b, dict):
                    violations.append(f"Sample {sid!r}, box {idx}: must be a JSON object.")
                    continue

                box_valid = True
                try:
                    for key in ("x_min", "y_min", "x_max", "y_max"):
                        if key not in b:
                            raise ValueError(f"missing required key {key!r}")
                    x_min = _require_finite_coord(b["x_min"], "x_min")
                    y_min = _require_finite_coord(b["y_min"], "y_min")
                    x_max = _require_finite_coord(b["x_max"], "x_max")
                    y_max = _require_finite_coord(b["y_max"], "y_max")
                except ValueError as exc:
                    violations.append(f"Sample {sid!r}, box {idx}: malformed box data: {exc}")
                    continue

                if not (0.0 <= x_min < x_max <= img_w):
                    violations.append(
                        f"Sample {sid!r}, box {idx}: invalid x geometry "
                        f"(x_min={x_min}, x_max={x_max}, width={img_w})"
                    )
                    box_valid = False
                if not (0.0 <= y_min < y_max <= img_h):
                    violations.append(
                        f"Sample {sid!r}, box {idx}: invalid y geometry "
                        f"(y_min={y_min}, y_max={y_max}, height={img_h})"
                    )
                    box_valid = False

                if "class_label" not in b:
                    violations.append(f"Sample {sid!r}, box {idx}: missing 'class_label'.")
                    box_valid = False
                else:
                    cls = b["class_label"]
                    if not isinstance(cls, str) or not cls.strip():
                        violations.append(
                            f"Sample {sid!r}, box {idx}: 'class_label' must be a non-empty string."
                        )
                        box_valid = False
                    elif cls not in classes_declared:
                        violations.append(
                            f"Sample {sid!r}, box {idx}: class_label {cls!r} not in declared "
                            f"classes {sorted(classes_declared)}"
                        )
                        box_valid = False
                    elif box_valid:
                        class_box_counts[cls] += 1

                if box_valid:
                    total_valid_boxes += 1

        if sample_list and total_valid_boxes == 0:
            violations.append("Dataset contains no bounding-box annotations.")

        if sample_list:
            for cls_label in sorted(class_box_counts):
                if class_box_counts[cls_label] == 0:
                    warnings.append(f"Class {cls_label!r} has no bounding-box annotations.")

        valid = len(violations) == 0
        summary = (
            "Validation passed."
            if valid
            else f"Validation failed with {len(violations)} violation(s)."
        )
        return ValidationOutput(
            valid=valid,
            violations=tuple(violations),
            warnings=tuple(warnings),
            summary=summary,
            output_metadata={
                "plugin_id": _PLUGIN_ID,
                "plugin_version": _PLUGIN_VERSION,
                "sample_count": len(sample_list),
            },
        )

    # ------------------------------------------------------------------
    # preprocess
    # ------------------------------------------------------------------

    def preprocess(self, input: PreprocessingInput) -> PreprocessingOutput:
        """Resize confined images, scale validated boxes, write prepared bundle atomically."""
        cfg = input.preprocessing_config
        target_w = _require_pos_int(
            cfg.get("target_width", _DEFAULT_TARGET_WIDTH),
            "preprocessing_config['target_width']",
        )
        target_h = _require_pos_int(
            cfg.get("target_height", _DEFAULT_TARGET_HEIGHT),
            "preprocessing_config['target_height']",
        )

        artifact_ref, target_path = _require_local_path(input.execution_context)
        ctx = input.execution_context
        manifest_path = _resolve_path_candidates(
            (
                (
                    "execution_context['source_data_local_path']",
                    "source_data_local_path" in ctx,
                    ctx.get("source_data_local_path"),
                    True,
                ),
                (
                    "source_data_ref.metadata['local_path']",
                    "local_path" in input.source_data_ref.metadata,
                    input.source_data_ref.metadata.get("local_path"),
                    True,
                ),
                ("source_data_ref.artifact_ref", True, input.source_data_ref.artifact_ref, False),
            )
        )
        manifest = _load_strict_json_object(
            manifest_path, max_bytes=_MAX_MANIFEST_BYTES, label="Dataset manifest"
        )
        manifest_dir = manifest_path.parent
        classes = _validate_non_empty_classes(manifest.get("classes"), "manifest['classes']")
        class_set = set(classes)

        raw_samples = manifest.get("samples")
        if not isinstance(raw_samples, list) or len(raw_samples) == 0:
            raise ValueError("preprocess: manifest 'samples' must be a non-empty list")

        prepared_samples: list[dict[str, Any]] = []
        total_boxes = 0
        for s_idx, sample in enumerate(raw_samples):
            if not isinstance(sample, dict):
                raise ValueError(f"preprocess: sample [{s_idx}] must be a JSON object")
            raw_sid = sample.get("sample_id")
            sid = raw_sid if isinstance(raw_sid, str) else f"[{s_idx}]"
            _, img_bytes = _read_confined_image_bytes(manifest_dir, sample.get("image_ref"))
            img, fmt = _decode_image_bytes(img_bytes, f"sample {sid!r}")

            original_boxes = _parse_validated_boxes(
                sample.get("boxes"),
                img_w=img.width,
                img_h=img.height,
                context_label=f"preprocess: sample {sid!r}",
                allowed_classes=class_set,
            )
            total_boxes += len(original_boxes)

            result = resize_image(img, target_w, target_h)
            resized = result.image

            if fmt == "png":
                encoded_bytes = write_png(resized)
            else:
                if resized.channels != 1:
                    lum = bytearray(resized.width * resized.height)
                    for i in range(resized.width * resized.height):
                        off = i * resized.channels
                        r, g, b = (
                            resized.pixels[off],
                            resized.pixels[off + 1],
                            resized.pixels[off + 2],
                        )
                        lum[i] = int(0.299 * r + 0.587 * g + 0.114 * b)
                    resized = ImageBuffer(
                        width=resized.width,
                        height=resized.height,
                        channels=1,
                        pixels=bytes(lum),
                    )
                encoded_bytes = write_pgm(resized)

            scaled = scale_boxes(original_boxes, result.scale_x, result.scale_y)
            prepared_samples.append(
                {
                    "sample_id": sid,
                    "image_bytes_b64": encoded_bytes.hex(),
                    "image_width": resized.width,
                    "image_height": resized.height,
                    "image_channels": resized.channels,
                    "image_format": fmt,
                    "boxes": [
                        {
                            "x_min": s.x_min,
                            "y_min": s.y_min,
                            "x_max": s.x_max,
                            "y_max": s.y_max,
                            "class_label": s.class_label,
                        }
                        for s in scaled
                    ],
                }
            )

        if total_boxes == 0:
            raise ValueError("preprocess: dataset contains no bounding-box annotations")

        prepared = {
            "schema": "secondary-detection-prepared-v1",
            "target_width": target_w,
            "target_height": target_h,
            "classes": classes,
            "samples": prepared_samples,
        }
        payload = json.dumps(
            prepared, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        file_hash = _write_atomic_bytes(target_path, payload, "Prepared dataset")

        return PreprocessingOutput(
            prepared_data_ref=ArtifactDescriptor(
                artifact_ref=artifact_ref,
                artifact_hash=f"sha256:{file_hash}",
                metadata={
                    "sample_count": len(prepared_samples),
                    "target_width": target_w,
                    "target_height": target_h,
                    "local_path": str(target_path),
                },
            ),
            preprocessing_summary=(
                f"Resized {len(prepared_samples)} samples to {target_w}x{target_h} "
                f"and scaled bounding boxes."
            ),
            applied_config={
                "target_width": target_w,
                "target_height": target_h,
            },
            output_metadata={
                "format": "secondary-detection-prepared-v1",
                "plugin_id": _PLUGIN_ID,
                "plugin_version": _PLUGIN_VERSION,
            },
        )

    # ------------------------------------------------------------------
    # train
    # ------------------------------------------------------------------

    def train(self, input: TrainingInput) -> TrainingOutput:
        """Compute class templates and size priors; persist weights atomically."""
        cfg = input.training_config
        cfg_target_w: int | None = (
            _require_pos_int(cfg["target_width"], "training_config['target_width']")
            if "target_width" in cfg
            else None
        )
        cfg_target_h: int | None = (
            _require_pos_int(cfg["target_height"], "training_config['target_height']")
            if "target_height" in cfg
            else None
        )

        artifact_ref, target_path = _require_local_path(input.run_context)
        ctx = input.run_context

        images: list[ImageBuffer] = []
        all_boxes: list[list[BoundingBox]] = []

        if input.prepared_data_ref is not None:
            prep_path = _resolve_path_candidates(
                (
                    (
                        "run_context['prepared_data_local_path']",
                        "prepared_data_local_path" in ctx,
                        ctx.get("prepared_data_local_path"),
                        True,
                    ),
                    (
                        "run_context['input_local_path']",
                        "input_local_path" in ctx,
                        ctx.get("input_local_path"),
                        True,
                    ),
                    (
                        "prepared_data_ref.metadata['local_path']",
                        "local_path" in input.prepared_data_ref.metadata,
                        input.prepared_data_ref.metadata.get("local_path"),
                        True,
                    ),
                    (
                        "prepared_data_ref.artifact_ref",
                        True,
                        input.prepared_data_ref.artifact_ref,
                        False,
                    ),
                )
            )
            prepared = _load_strict_json_object(
                prep_path,
                max_bytes=_MAX_PREPARED_BUNDLE_BYTES,
                label="Prepared detection bundle",
            )
            if prepared.get("schema") != "secondary-detection-prepared-v1":
                raise ValueError(
                    f"train: unsupported prepared bundle schema {prepared.get('schema')!r}"
                )
            target_w = _require_pos_int(
                prepared.get("target_width"), "prepared bundle['target_width']"
            )
            target_h = _require_pos_int(
                prepared.get("target_height"), "prepared bundle['target_height']"
            )
            if cfg_target_w is not None and cfg_target_w != target_w:
                raise ValueError(
                    f"train: training_config target_width ({cfg_target_w}) conflicts with "
                    f"prepared bundle target_width ({target_w})"
                )
            if cfg_target_h is not None and cfg_target_h != target_h:
                raise ValueError(
                    f"train: training_config target_height ({cfg_target_h}) conflicts with "
                    f"prepared bundle target_height ({target_h})"
                )

            raw_samples = prepared.get("samples")
            if not isinstance(raw_samples, list) or len(raw_samples) == 0:
                raise ValueError("train: prepared bundle 'samples' must be a non-empty list")

            for s_idx, s in enumerate(raw_samples):
                if not isinstance(s, dict):
                    raise ValueError(f"train: prepared sample [{s_idx}] must be a JSON object")
                img = _decode_prepared_image(s)
                if img.width != target_w or img.height != target_h:
                    raise ValueError(
                        f"train: prepared sample [{s_idx}] image dimensions "
                        f"({img.width}x{img.height}) != target ({target_w}x{target_h})"
                    )
                boxes = _parse_validated_boxes(
                    s.get("boxes"),
                    img_w=target_w,
                    img_h=target_h,
                    context_label=f"train: prepared sample [{s_idx}]",
                )
                images.append(img)
                all_boxes.append(boxes)
        else:
            if input.dataset_ref is None:
                raise ValueError("train: either prepared_data_ref or dataset_ref is required")
            target_w = cfg_target_w if cfg_target_w is not None else _DEFAULT_TARGET_WIDTH
            target_h = cfg_target_h if cfg_target_h is not None else _DEFAULT_TARGET_HEIGHT
            manifest_path = _resolve_path_candidates(
                (
                    (
                        "run_context['input_local_path']",
                        "input_local_path" in ctx,
                        ctx.get("input_local_path"),
                        True,
                    ),
                    (
                        "dataset_ref.metadata['local_path']",
                        "local_path" in input.dataset_ref.metadata,
                        input.dataset_ref.metadata.get("local_path"),
                        True,
                    ),
                    ("dataset_ref.artifact_ref", True, input.dataset_ref.artifact_ref, False),
                )
            )
            manifest = _load_strict_json_object(
                manifest_path, max_bytes=_MAX_MANIFEST_BYTES, label="Dataset manifest"
            )
            manifest_dir = manifest_path.parent
            classes = _validate_non_empty_classes(manifest.get("classes"), "manifest['classes']")
            class_set = set(classes)
            raw_samples = manifest.get("samples")
            if not isinstance(raw_samples, list) or len(raw_samples) == 0:
                raise ValueError("train: manifest 'samples' must be a non-empty list")

            for s_idx, s in enumerate(raw_samples):
                if not isinstance(s, dict):
                    raise ValueError(f"train: sample [{s_idx}] must be a JSON object")
                _, img_bytes = _read_confined_image_bytes(manifest_dir, s.get("image_ref"))
                img, _ = _decode_image_bytes(img_bytes, f"sample [{s_idx}]")
                original_boxes = _parse_validated_boxes(
                    s.get("boxes"),
                    img_w=img.width,
                    img_h=img.height,
                    context_label=f"train: sample [{s_idx}]",
                    allowed_classes=class_set,
                )
                result = resize_image(img, target_w, target_h)
                images.append(result.image)
                all_boxes.append(scale_boxes(original_boxes, result.scale_x, result.scale_y))

        detector = BBoxDetector()
        detector.fit(images, all_boxes, target_w, target_h)

        # Direct os.lstat() target classification (fixes PLG-05 extensionless file target bug)
        try:
            target_info = os.lstat(target_path)
        except FileNotFoundError:
            weights_path = target_path
        else:
            if _is_link_or_junction_stat(target_info):
                raise ValueError(
                    "train: output_target.local_path must not be a symlink or junction"
                )
            if stat.S_ISDIR(target_info.st_mode):
                weights_path = target_path / "weights.bin"
            elif stat.S_ISREG(target_info.st_mode):
                weights_path = target_path
            else:
                raise ValueError(
                    "train: output_target.local_path must be a regular file or directory"
                )

        file_hash = detector.save(weights_path)

        total_boxes = sum(len(b) for b in all_boxes)
        n_classes = len(detector.weights.classes)

        return TrainingOutput(
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref=artifact_ref,
                artifact_hash=f"sha256:{file_hash}",
                metadata={
                    "schema": "secondary-bbox-detector-v1",
                    "image_width": target_w,
                    "image_height": target_h,
                    "n_classes": n_classes,
                    "weights_path": str(weights_path),
                },
            ),
            training_summary=(
                f"Trained BBoxDetector on {len(images)} samples, "
                f"{total_boxes} GT boxes, {n_classes} class(es)."
            ),
            training_metrics={
                "sample_count": float(len(images)),
                "total_gt_boxes": float(total_boxes),
                "n_classes": float(n_classes),
            },
            output_metadata={
                "format": "secondary-bbox-detector-v1",
                "plugin_id": _PLUGIN_ID,
                "plugin_version": _PLUGIN_VERSION,
            },
        )

    # ------------------------------------------------------------------
    # evaluate
    # ------------------------------------------------------------------

    def evaluate(self, input: EvaluationInput) -> EvaluationOutput:
        """Predict boxes, run per-class NMS, match GT, return detection metrics."""
        cfg = input.evaluation_config
        iou_threshold = _require_unit_threshold(
            cfg.get("iou_threshold", _DEFAULT_IOU_THRESHOLD),
            "evaluation_config['iou_threshold']",
        )
        nms_threshold = _require_unit_threshold(
            cfg.get("nms_threshold", _DEFAULT_NMS_THRESHOLD),
            "evaluation_config['nms_threshold']",
        )

        detector = _load_detector_weights(input.model_ref, input.evaluation_context)
        target_w = detector.weights.image_width
        target_h = detector.weights.image_height
        if target_w <= 0 or target_h <= 0:
            raise ValueError(
                f"evaluate: detector weights require positive image dimensions, "
                f"got {target_w}x{target_h}"
            )

        ctx = input.evaluation_context
        eval_ref = input.evaluation_data_ref
        eval_path = _resolve_path_candidates(
            (
                (
                    "evaluation_context['evaluation_data_local_path']",
                    "evaluation_data_local_path" in ctx,
                    ctx.get("evaluation_data_local_path"),
                    True,
                ),
                (
                    "evaluation_context['prepared_data_local_path']",
                    "prepared_data_local_path" in ctx,
                    ctx.get("prepared_data_local_path"),
                    True,
                ),
                (
                    "evaluation_data_ref.metadata['local_path']",
                    "local_path" in eval_ref.metadata,
                    eval_ref.metadata.get("local_path"),
                    True,
                ),
                ("evaluation_data_ref.artifact_ref", True, eval_ref.artifact_ref, False),
            )
        )
        eval_data = _load_strict_json_object(
            eval_path, max_bytes=_MAX_PREPARED_BUNDLE_BYTES, label="Evaluation data"
        )
        eval_dir = eval_path.parent

        raw_samples = eval_data.get("samples")
        if not isinstance(raw_samples, list) or len(raw_samples) == 0:
            raise ValueError("evaluate: no evaluation samples found")

        is_prepared = eval_data.get("schema") == "secondary-detection-prepared-v1"
        if is_prepared:
            prep_w = _require_pos_int(
                eval_data.get("target_width"), "evaluation bundle['target_width']"
            )
            prep_h = _require_pos_int(
                eval_data.get("target_height"), "evaluation bundle['target_height']"
            )
            if (prep_w, prep_h) != (target_w, target_h):
                raise ValueError(
                    f"evaluate: prepared bundle dimensions ({prep_w}x{prep_h}) do not match "
                    f"detector weights dimensions ({target_w}x{target_h})"
                )

        all_predictions: list[list[BoundingBox]] = []
        all_ground_truth: list[list[BoundingBox]] = []

        for s_idx, s in enumerate(raw_samples):
            if not isinstance(s, dict):
                raise ValueError(f"evaluate: sample [{s_idx}] must be a JSON object")
            if is_prepared:
                img = _decode_prepared_image(s)
                if img.width != target_w or img.height != target_h:
                    raise ValueError(
                        f"evaluate: prepared sample [{s_idx}] image dimensions "
                        f"({img.width}x{img.height}) != target ({target_w}x{target_h})"
                    )
                gt_boxes = _parse_validated_boxes(
                    s.get("boxes"),
                    img_w=target_w,
                    img_h=target_h,
                    context_label=f"evaluate: prepared sample [{s_idx}]",
                )
            else:
                _, img_bytes = _read_confined_image_bytes(eval_dir, s.get("image_ref"))
                img_raw, _ = _decode_image_bytes(img_bytes, f"sample [{s_idx}]")
                original_boxes = _parse_validated_boxes(
                    s.get("boxes"),
                    img_w=img_raw.width,
                    img_h=img_raw.height,
                    context_label=f"evaluate: sample [{s_idx}]",
                )
                result = resize_image(img_raw, target_w, target_h)
                img = result.image
                gt_boxes = scale_boxes(original_boxes, result.scale_x, result.scale_y)

            raw_preds = detector.predict(img)
            filtered = nms(raw_preds, iou_threshold=nms_threshold)
            all_predictions.append(filtered)
            all_ground_truth.append(gt_boxes)

        metrics = compute_detection_metrics(all_predictions, all_ground_truth, iou_threshold)

        return EvaluationOutput(
            metrics=metrics,
            summary=(
                f"Evaluated {len(raw_samples)} samples. "
                f"mean_iou={metrics['mean_iou']:.4f}, "
                f"precision={metrics['precision']:.4f}, "
                f"recall={metrics['recall']:.4f}, "
                f"detection_f1={metrics['detection_f1']:.4f}."
            ),
            artifacts=(),
            output_metadata={
                "iou_threshold": iou_threshold,
                "nms_threshold": nms_threshold,
                "plugin_id": _PLUGIN_ID,
                "plugin_version": _PLUGIN_VERSION,
            },
        )

    # ------------------------------------------------------------------
    # get_policy
    # ------------------------------------------------------------------

    def get_policy(self) -> QualityGatePolicySpec:
        """Return the declarative quality gate policy for this domain v1.0.2."""
        return QualityGatePolicySpec(
            policy_id=_POLICY_ID,
            version=_POLICY_VERSION,
            conditions=(
                QualityGateCondition(
                    metric="mean_iou",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.65,
                ),
                QualityGateCondition(
                    metric="detection_f1",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.75,
                ),
            ),
            combination_rule=CombinationRule.ALL,
        )


plugin = SecondaryDetectionPluginV102()
