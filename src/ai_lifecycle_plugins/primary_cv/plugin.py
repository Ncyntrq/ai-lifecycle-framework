"""Primary CV classification plugin implementing the DomainPlugin protocol.

Plugin ID: primary-cv-classifier
Version:   1.0.0
Domain:    computer_vision_classification
Entrypoint: python://ai_lifecycle_plugins.primary_cv:plugin

Imports ONLY Python 3.12 stdlib + ai_lifecycle.domain_contract.
Zero imports of ai_lifecycle.infrastructure or SQLAlchemy.
"""

from __future__ import annotations

import hashlib
import json
import os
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
_PLUGIN_VERSION = "1.0.0"
_DOMAIN_TYPE = "computer_vision_classification"
_POLICY_ID = "primary-cv-default-gate"
_POLICY_VERSION = "1.0.0"

_DEFAULT_TARGET_HEIGHT = 16
_DEFAULT_TARGET_WIDTH = 16


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _decode_image(path: Path) -> tuple[int, int, bytes]:
    """Decode a PGM or PNG file, returning (width, height, grayscale_pixels).

    Raises:
        ValueError: on format or I/O error (never propagates tech exceptions).
    """
    data = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix == ".pgm" or data[:2] == b"P5":
        w, h, pixels = read_pgm(data)
        return w, h, pixels
    elif suffix == ".png" or data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h, channels, pixels = read_png(data)
        if channels == 3:
            pixels = rgb_to_luminance(pixels, w, h)
        return w, h, pixels
    else:
        raise ValueError(f"Unsupported image format: {path.name!r}")


def _load_manifest(dataset_ref: ArtifactDescriptor) -> dict[str, Any]:
    """Load and parse the JSON manifest from dataset_ref.artifact_ref."""
    manifest_path = Path(dataset_ref.artifact_ref)
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Manifest must be a JSON object, got {type(data).__name__}")
    return {str(k): v for k, v in data.items()}


# ---------------------------------------------------------------------------
# PrimaryCVPlugin
# ---------------------------------------------------------------------------


class PrimaryCVPlugin:
    """Real binary PGM/PNG computer vision classification plugin."""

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
        """Validate a dataset manifest and all referenced image files.

        Returns ValidationOutput(valid=False, violations=[...]) on any
        format or integrity error; never raises technical exceptions.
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
                output_metadata={"plugin_id": _PLUGIN_ID},
            )

        try:
            manifest = _load_manifest(ref)
        except Exception as exc:
            return ValidationOutput(
                valid=False,
                violations=(f"Cannot load manifest: {exc}",),
                warnings=(),
                summary="Validation failed: manifest load error.",
                output_metadata={"plugin_id": _PLUGIN_ID},
            )

        manifest_dir = Path(ref.artifact_ref).parent
        samples = manifest.get("samples", [])
        classes = manifest.get("classes", [])

        if not isinstance(samples, list):
            violations.append("'samples' must be a list.")
        if not isinstance(classes, list):
            violations.append("'classes' must be a list.")
            classes = []

        if not classes:
            violations.append("Manifest declares no classes.")

        class_set = set(str(c) for c in classes)
        class_sample_counts: dict[str, int] = {c: 0 for c in class_set}

        for idx, sample in enumerate(samples if isinstance(samples, list) else []):
            sample_id = sample.get("sample_id", f"[{idx}]")

            # --- label check ---
            label = sample.get("label")
            if label is None:
                violations.append(f"Sample {sample_id!r}: missing 'label'.")
            elif str(label) not in class_set:
                violations.append(f"Sample {sample_id!r}: label {label!r} not in declared classes.")
            else:
                class_sample_counts[str(label)] = class_sample_counts.get(str(label), 0) + 1

            # --- image check ---
            image_ref = sample.get("image_ref", "")
            if not image_ref:
                violations.append(f"Sample {sample_id!r}: missing 'image_ref'.")
                continue

            img_path = (
                Path(image_ref) if Path(image_ref).is_absolute() else manifest_dir / image_ref
            )
            if not img_path.exists():
                violations.append(f"Sample {sample_id!r}: image not found: {img_path}")
                continue

            try:
                _decode_image(img_path)
            except Exception as exc:
                violations.append(f"Sample {sample_id!r}: image decode failed: {exc}")

        # Minimum samples per class
        for cls_label, count in class_sample_counts.items():
            if count == 0:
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
            output_metadata={"plugin_id": _PLUGIN_ID, "sample_count": len(samples)},
        )

    # ------------------------------------------------------------------
    # preprocess
    # ------------------------------------------------------------------

    def preprocess(self, input: PreprocessingInput) -> PreprocessingOutput:
        """Extract features from all manifest samples and write a prepared bundle.

        Output is written atomically via .part + os.fsync + os.replace to
        execution_context["output_target"]["local_path"].
        """
        cfg = dict(input.preprocessing_config)
        target_height = int(cfg.get("target_height", _DEFAULT_TARGET_HEIGHT))
        target_width = int(cfg.get("target_width", _DEFAULT_TARGET_WIDTH))

        output_target = input.execution_context.get("output_target", {})
        artifact_ref: str = output_target.get("artifact_ref", "")
        local_path_str: str = output_target.get("local_path", "")
        if not local_path_str:
            raise ValueError(
                "preprocess: execution_context['output_target']['local_path'] is required"
            )
        target_path = Path(local_path_str)

        manifest = _load_manifest(input.source_data_ref)
        manifest_dir = Path(input.source_data_ref.artifact_ref).parent
        samples = manifest.get("samples", [])
        classes = manifest.get("classes", [])

        records: list[dict[str, Any]] = []
        for sample in samples:
            sample_id = sample.get("sample_id", "")
            label = sample.get("label", "")
            image_ref = sample.get("image_ref", "")
            img_path = (
                Path(image_ref) if Path(image_ref).is_absolute() else manifest_dir / image_ref
            )
            w, h, gray = _decode_image(img_path)
            feats = extract_features(gray, w, h, target_height, target_width)
            records.append({"sample_id": sample_id, "label": label, "features": feats})

        bundle = json.dumps(
            {
                "schema": "primary-cv-features-v1",
                "classes": list(classes),
                "target_height": target_height,
                "target_width": target_width,
                "samples": records,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")

        target_path.parent.mkdir(parents=True, exist_ok=True)
        part_path = target_path.with_name(target_path.name + ".part")
        with part_path.open("wb") as fh:
            fh.write(bundle)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(part_path, target_path)

        digest = "sha256:" + hashlib.sha256(bundle).hexdigest()
        return PreprocessingOutput(
            prepared_data_ref=ArtifactDescriptor(
                artifact_ref=artifact_ref or str(target_path),
                artifact_hash=digest,
                metadata={
                    "byte_length": len(bundle),
                    "sample_count": len(records),
                    "schema": "primary-cv-features-v1",
                },
            ),
            preprocessing_summary=f"Extracted features for {len(records)} sample(s).",
            applied_config={
                "target_height": target_height,
                "target_width": target_width,
            },
            output_metadata={"plugin_id": _PLUGIN_ID},
        )

    # ------------------------------------------------------------------
    # train
    # ------------------------------------------------------------------

    def train(self, input: TrainingInput) -> TrainingOutput:
        """Fit the classifier and persist the model artifact.

        Reads prepared features from prepared_data_ref (or extracts from
        dataset_ref when preprocessing is not used).
        Writes model atomically to run_context["output_target"]["local_path"].
        """
        cfg = dict(input.training_config)
        epochs = int(cfg.get("epochs", 50))
        learning_rate = float(cfg.get("learning_rate", 0.1))
        l2_penalty = float(cfg.get("l2_penalty", 1e-3))
        target_height = int(cfg.get("target_height", _DEFAULT_TARGET_HEIGHT))
        target_width = int(cfg.get("target_width", _DEFAULT_TARGET_WIDTH))

        # --- Load training data ---
        if input.prepared_data_ref is not None:
            # Load pre-extracted feature bundle
            bundle_path = Path(input.prepared_data_ref.artifact_ref)
            if not bundle_path.exists():
                # Try local_path from run_context if artifact_ref is a logical ref
                lp = input.run_context.get("prepared_data_local_path") or input.run_context.get(
                    "input_local_path", ""
                )
                if lp:
                    bundle_path = Path(lp)
            bundle = json.loads(bundle_path.read_bytes().decode("utf-8"))
            classes: list[str] = bundle["classes"]
            features_list: list[list[float]] = []
            labels_list: list[str] = []
            for rec in bundle["samples"]:
                features_list.append(rec["features"])
                labels_list.append(rec["label"])
        else:
            # Extract features on-the-fly from raw dataset
            assert input.dataset_ref is not None
            manifest = _load_manifest(input.dataset_ref)
            manifest_dir = Path(input.dataset_ref.artifact_ref).parent
            classes = list(manifest.get("classes", []))
            samples = manifest.get("samples", [])
            features_list = []
            labels_list = []
            for sample in samples:
                image_ref = sample.get("image_ref", "")
                img_path = (
                    Path(image_ref) if Path(image_ref).is_absolute() else manifest_dir / image_ref
                )
                w, h, gray = _decode_image(img_path)
                feats = extract_features(gray, w, h, target_height, target_width)
                features_list.append(feats)
                labels_list.append(str(sample.get("label", "")))

        if not features_list:
            raise ValueError("train: no training samples found")

        n_features = len(features_list[0])
        clf = LinearClassifier(classes, n_features)
        metrics = clf.fit(
            features_list,
            labels_list,
            epochs=epochs,
            learning_rate=learning_rate,
            l2_penalty=l2_penalty,
        )

        # --- Persist model ---
        output_target = input.run_context.get("output_target", {})
        artifact_ref_out: str = output_target.get("artifact_ref", "")
        local_path_str: str = output_target.get("local_path", "")
        if not local_path_str:
            raise ValueError("train: run_context['output_target']['local_path'] is required")
        target_path = Path(local_path_str)
        model_bytes = clf.to_bytes()

        target_path.parent.mkdir(parents=True, exist_ok=True)
        part_path = target_path.with_name(target_path.name + ".part")
        with part_path.open("wb") as fh:
            fh.write(model_bytes)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(part_path, target_path)

        digest = "sha256:" + hashlib.sha256(model_bytes).hexdigest()
        return TrainingOutput(
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref=artifact_ref_out or str(target_path),
                artifact_hash=digest,
                metadata={
                    "byte_length": len(model_bytes),
                    "n_classes": len(classes),
                    "n_features": n_features,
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
            output_metadata={"plugin_id": _PLUGIN_ID},
        )

    # ------------------------------------------------------------------
    # evaluate
    # ------------------------------------------------------------------

    def evaluate(self, input: EvaluationInput) -> EvaluationOutput:
        """Predict labels for the evaluation dataset and return metrics.

        Returns:
            EvaluationOutput with metrics:
            {"accuracy": ..., "precision": ..., "recall": ..., "macro_f1": ...}
        """
        # Load model
        model_path = Path(input.model_ref.artifact_ref)
        if not model_path.exists():
            lp = input.evaluation_context.get("model_local_path", "")
            if lp:
                model_path = Path(lp)
        model_bytes = model_path.read_bytes()
        clf = LinearClassifier.from_bytes(model_bytes)
        classes = clf.classes

        # Load evaluation data
        eval_ref = input.evaluation_data_ref
        eval_path = Path(eval_ref.artifact_ref)
        if not eval_path.exists():
            lp = input.evaluation_context.get("evaluation_data_local_path", "")
            if lp:
                eval_path = Path(lp)

        # Determine if the data is a prepared feature bundle or a raw manifest
        raw = eval_path.read_bytes()
        try:
            bundle = json.loads(raw.decode("utf-8"))
            schema = bundle.get("schema", "")
        except (json.JSONDecodeError, UnicodeDecodeError):
            schema = ""

        features_list: list[list[float]] = []
        true_labels: list[str] = []

        if schema == "primary-cv-features-v1":
            for rec in bundle.get("samples", []):
                features_list.append(rec["features"])
                true_labels.append(str(rec["label"]))
        else:
            # Raw manifest
            manifest = bundle if isinstance(bundle, dict) else json.loads(raw.decode("utf-8"))
            manifest_dir = eval_path.parent
            cfg = dict(input.evaluation_config)
            target_height = int(cfg.get("target_height", _DEFAULT_TARGET_HEIGHT))
            target_width = int(cfg.get("target_width", _DEFAULT_TARGET_WIDTH))
            for sample in manifest.get("samples", []):
                image_ref = sample.get("image_ref", "")
                img_path = (
                    Path(image_ref) if Path(image_ref).is_absolute() else manifest_dir / image_ref
                )
                w, h, gray = _decode_image(img_path)
                feats = extract_features(gray, w, h, target_height, target_width)
                features_list.append(feats)
                true_labels.append(str(sample.get("label", "")))

        if not features_list:
            raise ValueError("evaluate: no evaluation samples found")

        preds = clf.predict(features_list)

        # Compute per-class TP, FP, FN
        class_set = classes
        tp: dict[str, int] = {c: 0 for c in class_set}
        fp: dict[str, int] = {c: 0 for c in class_set}
        fn: dict[str, int] = {c: 0 for c in class_set}

        correct = 0
        for pred, true in zip(preds, true_labels, strict=True):
            if pred == true:
                correct += 1
                if pred in tp:
                    tp[pred] += 1
            else:
                if pred in fp:
                    fp[pred] += 1
                if true in fn:
                    fn[true] += 1

        accuracy = correct / len(true_labels)

        precisions: list[float] = []
        recalls: list[float] = []
        f1s: list[float] = []
        for c in class_set:
            denom_p = tp[c] + fp[c]
            denom_r = tp[c] + fn[c]
            p = tp[c] / denom_p if denom_p > 0 else 0.0
            r = tp[c] / denom_r if denom_r > 0 else 0.0
            f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
            precisions.append(p)
            recalls.append(r)
            f1s.append(f1)

        n_classes = len(class_set)
        macro_precision = sum(precisions) / n_classes if n_classes > 0 else 0.0
        macro_recall = sum(recalls) / n_classes if n_classes > 0 else 0.0
        macro_f1 = sum(f1s) / n_classes if n_classes > 0 else 0.0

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
            output_metadata={"plugin_id": _PLUGIN_ID},
        )

    # ------------------------------------------------------------------
    # get_policy
    # ------------------------------------------------------------------

    def get_policy(self) -> QualityGatePolicySpec:
        """Return the declarative quality gate policy for this plugin."""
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
