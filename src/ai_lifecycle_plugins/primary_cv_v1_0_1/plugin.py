"""Primary CV classification plugin v1.0.1 implementing the DomainPlugin protocol.

Plugin ID:  primary-cv-classifier
Version:    1.0.1
Domain:     computer_vision_classification
Entrypoint: python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin

Imports ONLY Python 3.12 stdlib + ai_lifecycle.domain_contract + intra-package
relative modules. Zero imports of ai_lifecycle.infrastructure, SQLAlchemy, or
sibling plugins.
"""

from __future__ import annotations

import hashlib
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

from .classifier import LinearClassifier
from .features import extract_features, rgb_to_luminance
from .image_io import read_pgm, read_png

_PLUGIN_ID = "primary-cv-classifier"
_PLUGIN_VERSION = "1.0.1"
_DOMAIN_TYPE = "computer_vision_classification"
_POLICY_ID = "primary-cv-default-gate"
_POLICY_VERSION = "1.0.1"

_DEFAULT_TARGET_HEIGHT = 16
_DEFAULT_TARGET_WIDTH = 16
_MAX_IMAGE_DIMENSION = 16_384

_MAX_MANIFEST_BYTES = 16 * 1024 * 1024  # 16 MiB
_MAX_IMAGE_FILE_BYTES = 64 * 1024 * 1024  # 64 MiB
_MAX_MODEL_FILE_BYTES = 64 * 1024 * 1024  # 64 MiB
_MAX_PREPARED_BUNDLE_BYTES = 128 * 1024 * 1024  # 128 MiB

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_BINARY = getattr(os, "O_BINARY", 0)


# ---------------------------------------------------------------------------
# Direct os.lstat() Confinement, Bounded Regular-File I/O & Atomic Writes
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# JSON, Image, Path & Parameter Validation Helpers
# ---------------------------------------------------------------------------


def _reject_non_finite_json(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant not allowed: {token!r}")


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


def _decode_image_bytes(data: bytes, source_label: str) -> tuple[int, int, bytes]:
    """Decode PGM (P5) or PNG bytes into (width, height, grayscale_pixels)."""
    if data[:8] == _PNG_MAGIC:
        w, h, channels, pixels = read_png(data)
        if channels == 3:
            pixels = rgb_to_luminance(pixels, w, h)
        return w, h, pixels
    if data[:2] == b"P5":
        return read_pgm(data)
    raise ValueError(f"Unsupported image format in {source_label}")


def _require_non_blank_str(raw: object, label: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return raw.strip()


def _resolve_path_candidates(
    candidates: Sequence[tuple[str, bool, object, bool]],
) -> Path:
    """Resolve the first present path candidate, honoring optional None sentinels."""
    for label, present, value, allow_none in candidates:
        if not present:
            continue
        if value is None and allow_none:
            continue
        return Path(_require_non_blank_str(value, label))
    raise ValueError("No valid local file path could be resolved")


def _require_pos_int(value: Any, label: str, *, max_val: int = _MAX_IMAGE_DIMENSION) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    if value > max_val:
        raise ValueError(f"{label} ({value}) exceeds maximum ({max_val})")
    return value


def _require_non_neg_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a non-negative integer")
    return value


def _require_finite_float(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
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


def _extract_output_target(context: Mapping[str, Any], method_name: str) -> tuple[str, Path]:
    raw_target = context.get("output_target")
    if not isinstance(raw_target, Mapping):
        raise ValueError(f"{method_name}: context['output_target'] must be a mapping")
    local_path_str = _require_non_blank_str(
        raw_target.get("local_path"),
        f"{method_name}: output_target['local_path']",
    )
    target_path = Path(local_path_str)
    raw_artifact_ref = raw_target.get("artifact_ref")
    if raw_artifact_ref is None or raw_artifact_ref == "":
        artifact_ref = str(target_path)
    elif isinstance(raw_artifact_ref, str) and raw_artifact_ref.strip():
        artifact_ref = raw_artifact_ref.strip()
    else:
        raise ValueError(f"{method_name}: output_target['artifact_ref'] must be a non-empty string")
    return artifact_ref, target_path


# ---------------------------------------------------------------------------
# PrimaryCVPluginV101
# ---------------------------------------------------------------------------


class PrimaryCVPluginV101:
    """Hardened binary PGM/PNG computer vision classification plugin v1.0.1."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            plugin_id=_PLUGIN_ID,
            name="Primary CV Classifier Plugin",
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
        """Validate a dataset manifest and all confined image files safely.

        Never raises uncaught exceptions on malformed manifests, bad paths,
        symlink/junction escapes, or hostile images; always returns
        ``ValidationOutput(valid=False, violations=...)`` so Core transitions
        to ``WorkflowState.VALIDATION_FAILED``.
        """
        violations: list[str] = []
        warnings: list[str] = []

        ref = input.dataset_ref or input.artifact_ref
        if ref is None:
            return ValidationOutput(
                valid=False,
                violations=("ValidationInput has no dataset_ref or artifact_ref.",),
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
                        "local_path" in ref.metadata,
                        ref.metadata.get("local_path"),
                        True,
                    ),
                    ("dataset_ref.artifact_ref", True, ref.artifact_ref, False),
                )
            )
            manifest = _load_strict_json_object(
                manifest_path, max_bytes=_MAX_MANIFEST_BYTES, label="Dataset manifest"
            )
        except Exception as exc:
            return ValidationOutput(
                valid=False,
                violations=(f"Cannot load manifest: {exc}",),
                warnings=(),
                summary="Validation failed: manifest load error.",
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

        class_set: set[str] = set()
        if not isinstance(raw_classes, list):
            violations.append("'classes' must be a list.")
        elif len(raw_classes) == 0:
            violations.append("Manifest declares no classes.")
        else:
            for c_idx, cls_entry in enumerate(raw_classes):
                if not isinstance(cls_entry, str) or not cls_entry.strip():
                    violations.append(f"Class entry [{c_idx}] must be a non-empty string.")
                elif cls_entry in class_set:
                    violations.append(f"Duplicate class declared: {cls_entry!r}.")
                else:
                    class_set.add(cls_entry)

        class_sample_counts: dict[str, int] = {c: 0 for c in class_set}

        for idx, sample in enumerate(sample_list):
            if not isinstance(sample, dict):
                violations.append(f"Sample [{idx}]: must be a JSON object.")
                continue

            raw_sid = sample.get("sample_id")
            sample_id = raw_sid if isinstance(raw_sid, str) and raw_sid.strip() else f"[{idx}]"

            # --- label check ---
            label = sample.get("label")
            if not isinstance(label, str) or not label.strip():
                violations.append(f"Sample {sample_id!r}: 'label' must be a non-empty string.")
            elif label not in class_set:
                violations.append(f"Sample {sample_id!r}: label {label!r} not in declared classes.")
            else:
                class_sample_counts[label] += 1

            # --- confined image read & decode ---
            if "image_ref" not in sample or sample.get("image_ref") is None:
                violations.append(f"Sample {sample_id!r}: missing 'image_ref'.")
                continue

            try:
                _, img_bytes = _read_confined_image_bytes(manifest_dir, sample.get("image_ref"))
            except (OSError, ValueError) as exc:
                violations.append(f"Sample {sample_id!r}: image access failed: {exc}")
                continue

            try:
                _decode_image_bytes(img_bytes, f"sample {sample_id!r}")
            except ValueError as exc:
                violations.append(f"Sample {sample_id!r}: image decode failed: {exc}")

        if sample_list:
            for cls_label in sorted(class_sample_counts):
                if class_sample_counts[cls_label] == 0:
                    warnings.append(f"Class {cls_label!r} has no samples.")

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
        """Extract features from all confined manifest samples and write bundle atomically."""
        cfg = dict(input.preprocessing_config)
        target_height = _require_pos_int(
            cfg.get("target_height", _DEFAULT_TARGET_HEIGHT),
            "preprocessing_config['target_height']",
        )
        target_width = _require_pos_int(
            cfg.get("target_width", _DEFAULT_TARGET_WIDTH),
            "preprocessing_config['target_width']",
        )

        artifact_ref, target_path = _extract_output_target(input.execution_context, "preprocess")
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

        records: list[dict[str, Any]] = []
        for idx, sample in enumerate(raw_samples):
            if not isinstance(sample, dict):
                raise ValueError(f"preprocess: sample [{idx}] must be a JSON object")
            raw_sid = sample.get("sample_id")
            sample_id = raw_sid if isinstance(raw_sid, str) else f"[{idx}]"
            label = sample.get("label")
            if not isinstance(label, str) or not label.strip() or label not in class_set:
                raise ValueError(
                    f"preprocess: sample {sample_id!r} label {label!r} is not in declared classes"
                )
            _, img_bytes = _read_confined_image_bytes(manifest_dir, sample.get("image_ref"))
            w, h, gray = _decode_image_bytes(img_bytes, f"sample {sample_id!r}")
            feats = extract_features(gray, w, h, target_height, target_width)
            records.append({"sample_id": sample_id, "label": label, "features": feats})

        bundle = json.dumps(
            {
                "schema": "primary-cv-features-v1",
                "classes": classes,
                "target_height": target_height,
                "target_width": target_width,
                "samples": records,
            },
            separators=(",", ":"),
            sort_keys=True,
            allow_nan=False,
        ).encode("utf-8")

        digest = "sha256:" + _write_atomic_bytes(target_path, bundle, "Prepared feature bundle")
        return PreprocessingOutput(
            prepared_data_ref=ArtifactDescriptor(
                artifact_ref=artifact_ref,
                artifact_hash=digest,
                metadata={
                    "byte_length": len(bundle),
                    "sample_count": len(records),
                    "schema": "primary-cv-features-v1",
                    "target_height": target_height,
                    "target_width": target_width,
                },
            ),
            preprocessing_summary=f"Extracted features for {len(records)} sample(s).",
            applied_config={
                "target_height": target_height,
                "target_width": target_width,
            },
            output_metadata={"plugin_id": _PLUGIN_ID, "plugin_version": _PLUGIN_VERSION},
        )

    # ------------------------------------------------------------------
    # train
    # ------------------------------------------------------------------

    def train(self, input: TrainingInput) -> TrainingOutput:
        """Fit the hardened classifier and persist the model artifact atomically."""
        cfg = dict(input.training_config)
        epochs = _require_non_neg_int(cfg.get("epochs", 50), "training_config['epochs']")
        learning_rate = _require_finite_float(
            cfg.get("learning_rate", 0.1), "training_config['learning_rate']"
        )
        if learning_rate <= 0.0:
            raise ValueError("training_config['learning_rate'] must be positive")
        l2_penalty = _require_finite_float(
            cfg.get("l2_penalty", 1e-3), "training_config['l2_penalty']"
        )
        if l2_penalty < 0.0:
            raise ValueError("training_config['l2_penalty'] must be non-negative")

        cfg_target_height: int | None = (
            _require_pos_int(cfg["target_height"], "training_config['target_height']")
            if "target_height" in cfg
            else None
        )
        cfg_target_width: int | None = (
            _require_pos_int(cfg["target_width"], "training_config['target_width']")
            if "target_width" in cfg
            else None
        )

        artifact_ref_out, target_path = _extract_output_target(input.run_context, "train")
        ctx = input.run_context

        features_list: list[list[float]] = []
        labels_list: list[str] = []

        if input.prepared_data_ref is not None:
            bundle_path = _resolve_path_candidates(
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
            bundle = _load_strict_json_object(
                bundle_path,
                max_bytes=_MAX_PREPARED_BUNDLE_BYTES,
                label="Prepared feature bundle",
            )
            if bundle.get("schema") != "primary-cv-features-v1":
                raise ValueError(
                    f"train: unsupported prepared bundle schema {bundle.get('schema')!r}"
                )
            bundle_th = _require_pos_int(
                bundle.get("target_height"), "prepared bundle['target_height']"
            )
            bundle_tw = _require_pos_int(
                bundle.get("target_width"), "prepared bundle['target_width']"
            )
            if cfg_target_height is not None and cfg_target_height != bundle_th:
                raise ValueError(
                    f"train: training_config target_height ({cfg_target_height}) conflicts with "
                    f"prepared bundle target_height ({bundle_th})"
                )
            if cfg_target_width is not None and cfg_target_width != bundle_tw:
                raise ValueError(
                    f"train: training_config target_width ({cfg_target_width}) conflicts with "
                    f"prepared bundle target_width ({bundle_tw})"
                )
            target_height = bundle_th
            target_width = bundle_tw

            classes = _validate_non_empty_classes(
                bundle.get("classes"), "prepared bundle['classes']"
            )
            class_set = set(classes)
            raw_samples = bundle.get("samples")
            if not isinstance(raw_samples, list) or len(raw_samples) == 0:
                raise ValueError("train: prepared bundle 'samples' must be a non-empty list")

            expected_n_features: int | None = None
            for idx, rec in enumerate(raw_samples):
                if not isinstance(rec, dict):
                    raise ValueError(f"train: prepared sample [{idx}] must be a JSON object")
                lbl = rec.get("label")
                if not isinstance(lbl, str) or not lbl.strip() or lbl not in class_set:
                    raise ValueError(
                        f"train: prepared sample [{idx}] label {lbl!r} is not in declared classes"
                    )
                raw_feats = rec.get("features")
                if not isinstance(raw_feats, list) or len(raw_feats) == 0:
                    raise ValueError(
                        f"train: prepared sample [{idx}] 'features' must be a non-empty list"
                    )
                feats = [
                    _require_finite_float(v, f"train: sample[{idx}].features[{j}]")
                    for j, v in enumerate(raw_feats)
                ]
                if expected_n_features is None:
                    expected_n_features = len(feats)
                elif len(feats) != expected_n_features:
                    raise ValueError(
                        f"train: prepared sample [{idx}] feature length {len(feats)} != "
                        f"{expected_n_features}"
                    )
                features_list.append(feats)
                labels_list.append(lbl)
        else:
            if input.dataset_ref is None:
                raise ValueError("train: either prepared_data_ref or dataset_ref is required")
            target_height = (
                cfg_target_height if cfg_target_height is not None else _DEFAULT_TARGET_HEIGHT
            )
            target_width = (
                cfg_target_width if cfg_target_width is not None else _DEFAULT_TARGET_WIDTH
            )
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

            for idx, sample in enumerate(raw_samples):
                if not isinstance(sample, dict):
                    raise ValueError(f"train: sample [{idx}] must be a JSON object")
                lbl = sample.get("label")
                if not isinstance(lbl, str) or not lbl.strip() or lbl not in class_set:
                    raise ValueError(
                        f"train: sample [{idx}] label {lbl!r} is not in declared classes"
                    )
                _, img_bytes = _read_confined_image_bytes(manifest_dir, sample.get("image_ref"))
                w, h, gray = _decode_image_bytes(img_bytes, f"sample [{idx}]")
                feats = extract_features(gray, w, h, target_height, target_width)
                features_list.append(feats)
                labels_list.append(lbl)

        n_features = len(features_list[0])
        clf = LinearClassifier(
            classes,
            n_features,
            target_height=target_height,
            target_width=target_width,
        )
        metrics = clf.fit(
            features_list,
            labels_list,
            epochs=epochs,
            learning_rate=learning_rate,
            l2_penalty=l2_penalty,
        )

        model_bytes = clf.to_bytes()
        digest = "sha256:" + _write_atomic_bytes(target_path, model_bytes, "Model artifact")
        return TrainingOutput(
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref=artifact_ref_out,
                artifact_hash=digest,
                metadata={
                    "byte_length": len(model_bytes),
                    "n_classes": len(classes),
                    "n_features": n_features,
                    "target_height": target_height,
                    "target_width": target_width,
                },
            ),
            training_summary=(
                f"Trained linear classifier: {len(classes)} classes, "
                f"{len(features_list)} samples, {epochs} epochs."
            ),
            training_metrics={
                "loss": float(metrics["loss"]),
                "train_accuracy": float(metrics["train_accuracy"]),
            },
            output_metadata={"plugin_id": _PLUGIN_ID, "plugin_version": _PLUGIN_VERSION},
        )

    # ------------------------------------------------------------------
    # evaluate
    # ------------------------------------------------------------------

    def evaluate(self, input: EvaluationInput) -> EvaluationOutput:
        """Predict labels for the evaluation dataset and return metrics safely."""
        ctx = input.evaluation_context
        model_path = _resolve_path_candidates(
            (
                (
                    "evaluation_context['model_local_path']",
                    "model_local_path" in ctx,
                    ctx.get("model_local_path"),
                    False,
                ),
                ("model_ref.artifact_ref", True, input.model_ref.artifact_ref, False),
            )
        )
        model_bytes = _read_bounded_regular_file(model_path, _MAX_MODEL_FILE_BYTES, "Model weights")
        clf = LinearClassifier.from_bytes(model_bytes)
        classes = clf.classes
        class_set = set(classes)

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

        # Single strict JSON load — eliminates UnboundLocalError / AttributeError
        payload = _load_strict_json_object(
            eval_path, max_bytes=_MAX_PREPARED_BUNDLE_BYTES, label="Evaluation data"
        )

        cfg = dict(input.evaluation_config)
        if "target_height" in cfg:
            cfg_th = _require_pos_int(cfg["target_height"], "evaluation_config['target_height']")
            if cfg_th != clf.target_height:
                raise ValueError(
                    f"evaluate: evaluation_config target_height ({cfg_th}) does not match "
                    f"model target_height ({clf.target_height})"
                )
        if "target_width" in cfg:
            cfg_tw = _require_pos_int(cfg["target_width"], "evaluation_config['target_width']")
            if cfg_tw != clf.target_width:
                raise ValueError(
                    f"evaluate: evaluation_config target_width ({cfg_tw}) does not match "
                    f"model target_width ({clf.target_width})"
                )

        features_list: list[list[float]] = []
        true_labels: list[str] = []

        if payload.get("schema") == "primary-cv-features-v1":
            bundle_th = _require_pos_int(
                payload.get("target_height"), "evaluation bundle['target_height']"
            )
            bundle_tw = _require_pos_int(
                payload.get("target_width"), "evaluation bundle['target_width']"
            )
            if (bundle_th, bundle_tw) != (clf.target_height, clf.target_width):
                raise ValueError(
                    f"evaluate: prepared bundle dimensions ({bundle_th}x{bundle_tw}) do not match "
                    f"model dimensions ({clf.target_height}x{clf.target_width})"
                )
            raw_samples = payload.get("samples")
            if not isinstance(raw_samples, list) or len(raw_samples) == 0:
                raise ValueError("evaluate: no evaluation samples found")

            for idx, rec in enumerate(raw_samples):
                if not isinstance(rec, dict):
                    raise ValueError(f"evaluate: sample [{idx}] must be a JSON object")
                lbl = rec.get("label")
                if not isinstance(lbl, str) or not lbl.strip():
                    raise ValueError(
                        f"evaluate: sample [{idx}] ground-truth 'label' must be a non-empty string"
                    )
                if lbl not in class_set:
                    raise ValueError(
                        f"evaluate: ground-truth label {lbl!r} is not in trained classifier classes"
                    )
                raw_feats = rec.get("features")
                if not isinstance(raw_feats, list) or len(raw_feats) != clf.n_features:
                    raise ValueError(f"evaluate: sample [{idx}] expected {clf.n_features} features")
                feats = [
                    _require_finite_float(v, f"evaluate: sample[{idx}].features[{j}]")
                    for j, v in enumerate(raw_feats)
                ]
                features_list.append(feats)
                true_labels.append(lbl)
        else:
            raw_samples = payload.get("samples")
            if not isinstance(raw_samples, list) or len(raw_samples) == 0:
                raise ValueError("evaluate: no evaluation samples found")
            manifest_dir = eval_path.parent
            for idx, sample in enumerate(raw_samples):
                if not isinstance(sample, dict):
                    raise ValueError(f"evaluate: sample [{idx}] must be a JSON object")
                lbl = sample.get("label")
                if not isinstance(lbl, str) or not lbl.strip():
                    raise ValueError(
                        f"evaluate: sample [{idx}] ground-truth 'label' must be a non-empty string"
                    )
                if lbl not in class_set:
                    raise ValueError(
                        f"evaluate: ground-truth label {lbl!r} is not in trained classifier classes"
                    )
                _, img_bytes = _read_confined_image_bytes(manifest_dir, sample.get("image_ref"))
                w, h, gray = _decode_image_bytes(img_bytes, f"sample [{idx}]")
                feats = extract_features(gray, w, h, clf.target_height, clf.target_width)
                features_list.append(feats)
                true_labels.append(lbl)

        preds = clf.predict(features_list)

        tp: dict[str, int] = {c: 0 for c in classes}
        fp: dict[str, int] = {c: 0 for c in classes}
        fn: dict[str, int] = {c: 0 for c in classes}

        correct = 0
        for pred, true in zip(preds, true_labels, strict=True):
            if pred == true:
                correct += 1
                tp[pred] += 1
            else:
                fp[pred] += 1
                fn[true] += 1

        accuracy = correct / len(true_labels)

        precisions: list[float] = []
        recalls: list[float] = []
        f1s: list[float] = []
        for c in classes:
            denom_p = tp[c] + fp[c]
            denom_r = tp[c] + fn[c]
            p = tp[c] / denom_p if denom_p > 0 else 0.0
            r = tp[c] / denom_r if denom_r > 0 else 0.0
            f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
            precisions.append(p)
            recalls.append(r)
            f1s.append(f1)

        n_classes = len(classes)
        macro_precision = sum(precisions) / n_classes
        macro_recall = sum(recalls) / n_classes
        macro_f1 = sum(f1s) / n_classes

        return EvaluationOutput(
            metrics={
                "accuracy": accuracy,
                "precision": macro_precision,
                "recall": macro_recall,
                "macro_f1": macro_f1,
            },
            summary=(
                f"Evaluated {len(true_labels)} sample(s): "
                f"accuracy={accuracy:.4f}, macro_f1={macro_f1:.4f}."
            ),
            artifacts=(),
            output_metadata={"plugin_id": _PLUGIN_ID, "plugin_version": _PLUGIN_VERSION},
        )

    # ------------------------------------------------------------------
    # get_policy
    # ------------------------------------------------------------------

    def get_policy(self) -> QualityGatePolicySpec:
        """Return the declarative quality gate policy for this plugin v1.0.1."""
        return QualityGatePolicySpec(
            policy_id=_POLICY_ID,
            version=_POLICY_VERSION,
            conditions=(
                QualityGateCondition(
                    metric="accuracy",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.80,
                ),
                QualityGateCondition(
                    metric="macro_f1",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.80,
                ),
            ),
            combination_rule=CombinationRule.ALL,
        )


plugin = PrimaryCVPluginV101()
