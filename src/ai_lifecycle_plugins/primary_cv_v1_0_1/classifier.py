"""Hardened deterministic supervised classifier for primary CV plugin v1.0.1.

Implements:
- Nearest-centroid initialization + L2-regularized batch gradient descent.
- Strict input validation (unique non-empty classes, positive dimensions, finite
  feature vectors, atomic fit without NaN/Inf poisoning).
- Schema-versioned JSON + binary weight serialization/deserialization persisting
  ``target_height`` and ``target_width`` and rejecting truncation, trailing bytes,
  or non-finite floats.

All operations use Python 3.12 stdlib only (struct, math, json).
"""

from __future__ import annotations

import json
import math
import struct
from collections.abc import Sequence
from typing import Any

_CLASSIFIER_SCHEMA = "primary-cv-linear-v1"
_CLASSIFIER_VERSION = "1.0.1"
_MAX_HEADER_BYTES = 16 * 1024 * 1024  # 16 MiB
_MAX_MODEL_FLOATS = 16_777_216
_MAX_IMAGE_DIMENSION = 16_384


# ---------------------------------------------------------------------------
# Internal validation & math helpers
# ---------------------------------------------------------------------------


def _reject_non_finite_json(token: str) -> Any:
    raise ValueError(f"LinearClassifier: non-finite JSON constant not allowed: {token!r}")


def _require_pos_int(value: Any, label: str, *, max_val: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    if max_val is not None and value > max_val:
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


def _validate_classes(classes: Any, label: str) -> list[str]:
    if not isinstance(classes, (list, tuple)) or len(classes) == 0:
        raise ValueError(f"{label} must be a non-empty list of strings")
    result: list[str] = []
    seen: set[str] = set()
    for idx, cls_name in enumerate(classes):
        if not isinstance(cls_name, str) or not cls_name.strip():
            raise ValueError(f"{label}[{idx}] must be a non-empty string")
        if cls_name in seen:
            raise ValueError(f"{label} contains duplicate class {cls_name!r}")
        seen.add(cls_name)
        result.append(cls_name)
    return result


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _softmax(logits: list[float]) -> list[float]:
    if not logits or not all(math.isfinite(v) for v in logits):
        raise ValueError("LinearClassifier: non-finite logits during softmax")
    max_l = max(logits)
    exps = [math.exp(v - max_l) for v in logits]
    s = sum(exps)
    if not math.isfinite(s) or s <= 0.0:
        raise ValueError("LinearClassifier: numerical instability in softmax")
    return [e / s for e in exps]


def _argmax(values: list[float]) -> int:
    best = 0
    for i in range(1, len(values)):
        if values[i] > values[best]:
            best = i
    return best


# ---------------------------------------------------------------------------
# Classifier
# ---------------------------------------------------------------------------


class LinearClassifier:
    """Regularized linear classifier with nearest-centroid initialization."""

    def __init__(
        self,
        classes: list[str],
        n_features: int,
        *,
        target_height: int = 16,
        target_width: int = 16,
    ) -> None:
        validated_classes = _validate_classes(classes, "LinearClassifier.classes")
        validated_n_features = _require_pos_int(n_features, "LinearClassifier.n_features")
        validated_th = _require_pos_int(
            target_height,
            "LinearClassifier.target_height",
            max_val=_MAX_IMAGE_DIMENSION,
        )
        validated_tw = _require_pos_int(
            target_width,
            "LinearClassifier.target_width",
            max_val=_MAX_IMAGE_DIMENSION,
        )
        n_params = len(validated_classes) * validated_n_features
        if n_params > _MAX_MODEL_FLOATS:
            raise ValueError(
                f"LinearClassifier parameter count ({n_params}) exceeds limit ({_MAX_MODEL_FLOATS})"
            )

        self.classes: list[str] = validated_classes
        self.n_classes: int = len(validated_classes)
        self.n_features: int = validated_n_features
        self.target_height: int = validated_th
        self.target_width: int = validated_tw
        self.weights: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]
        self.biases: list[float] = [0.0] * self.n_classes
        self.centroids: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------

    def fit(
        self,
        features: list[list[float]],
        labels: list[str],
        epochs: int = 50,
        learning_rate: float = 0.1,
        l2_penalty: float = 1e-3,
    ) -> dict[str, float]:
        """Fit the classifier atomically (never mutating state on invalid/non-finite data)."""
        valid_epochs = _require_non_neg_int(epochs, "LinearClassifier.fit.epochs")
        valid_lr = _require_finite_float(learning_rate, "LinearClassifier.fit.learning_rate")
        if valid_lr <= 0.0:
            raise ValueError("LinearClassifier.fit.learning_rate must be positive")
        valid_l2 = _require_finite_float(l2_penalty, "LinearClassifier.fit.l2_penalty")
        if valid_l2 < 0.0:
            raise ValueError("LinearClassifier.fit.l2_penalty must be non-negative")

        n = len(features)
        if n == 0:
            raise ValueError("LinearClassifier.fit: no training samples")
        if n != len(labels):
            raise ValueError("LinearClassifier.fit: features and labels length mismatch")

        # Validate feature vectors and labels upfront
        clean_features: list[list[float]] = []
        for idx, feat in enumerate(features):
            if not isinstance(feat, (list, tuple)) or len(feat) != self.n_features:
                raise ValueError(
                    f"LinearClassifier.fit: sample {idx} expected {self.n_features} features"
                )
            clean_row = [
                _require_finite_float(v, f"LinearClassifier.fit.features[{idx}][{j}]")
                for j, v in enumerate(feat)
            ]
            clean_features.append(clean_row)

        label_to_idx = {cls_name: i for i, cls_name in enumerate(self.classes)}
        y: list[int] = []
        for lbl in labels:
            if not isinstance(lbl, str) or lbl not in label_to_idx:
                raise ValueError(f"LinearClassifier.fit: unknown label {lbl!r}")
            y.append(label_to_idx[lbl])

        # --- Centroid computation on local copies ---
        new_centroids: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]
        new_weights: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]
        new_biases: list[float] = [0.0] * self.n_classes

        counts = [0] * self.n_classes
        sums: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]
        for feat, yi in zip(clean_features, y, strict=True):
            counts[yi] += 1
            for j in range(self.n_features):
                sums[yi][j] += feat[j]
        for c in range(self.n_classes):
            if counts[c] > 0:
                new_centroids[c] = [sums[c][j] / counts[c] for j in range(self.n_features)]
            new_weights[c] = list(new_centroids[c])
            new_biases[c] = 0.0

        # --- Batch gradient descent ---
        last_loss = 0.0
        try:
            for _ in range(valid_epochs):
                probs_list: list[list[float]] = []
                for feat in clean_features:
                    logits = [
                        _dot(new_weights[c], feat) + new_biases[c] for c in range(self.n_classes)
                    ]
                    probs_list.append(_softmax(logits))

                ce_loss = 0.0
                for i, probs in enumerate(probs_list):
                    ce_loss -= math.log(max(probs[y[i]], 1e-12))
                reg_loss = 0.0
                for c in range(self.n_classes):
                    reg_loss += sum(w * w for w in new_weights[c])
                last_loss = ce_loss / n + 0.5 * valid_l2 * reg_loss
                if not math.isfinite(last_loss):
                    raise ValueError("LinearClassifier.fit: non-finite loss encountered")

                dW: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]
                db: list[float] = [0.0] * self.n_classes

                for i, (feat, probs) in enumerate(zip(clean_features, probs_list, strict=True)):
                    for c in range(self.n_classes):
                        delta = probs[c] - (1.0 if y[i] == c else 0.0)
                        db[c] += delta
                        for j in range(self.n_features):
                            dW[c][j] += delta * feat[j]

                for c in range(self.n_classes):
                    new_biases[c] -= valid_lr * db[c] / n
                    if not math.isfinite(new_biases[c]):
                        raise ValueError("LinearClassifier.fit: non-finite bias update")
                    for j in range(self.n_features):
                        grad_w = dW[c][j] / n + valid_l2 * new_weights[c][j]
                        new_weights[c][j] -= valid_lr * grad_w
                        if not math.isfinite(new_weights[c][j]):
                            raise ValueError("LinearClassifier.fit: non-finite weight update")
        except OverflowError as exc:
            raise ValueError(f"LinearClassifier.fit: numerical overflow: {exc}") from exc

        # Verify all outputs are finite before atomic commit
        if not math.isfinite(last_loss):
            raise ValueError("LinearClassifier.fit: non-finite final loss")
        for c in range(self.n_classes):
            if not math.isfinite(new_biases[c]):
                raise ValueError("LinearClassifier.fit: non-finite bias")
            if not all(math.isfinite(v) for v in new_weights[c]):
                raise ValueError("LinearClassifier.fit: non-finite weight")
            if not all(math.isfinite(v) for v in new_centroids[c]):
                raise ValueError("LinearClassifier.fit: non-finite centroid")

        self.centroids = new_centroids
        self.weights = new_weights
        self.biases = new_biases

        correct = 0
        for feat, yi in zip(clean_features, y, strict=True):
            pred = self.predict_one(feat)
            if pred == self.classes[yi]:
                correct += 1
        last_acc = correct / n

        return {"loss": last_loss, "train_accuracy": last_acc}

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict_one(self, feat: list[float]) -> str:
        """Predict the class label for a single finite feature vector."""
        if not isinstance(feat, (list, tuple)) or len(feat) != self.n_features:
            raise ValueError(f"LinearClassifier.predict_one: expected {self.n_features} features")
        clean_feat = [
            _require_finite_float(v, f"LinearClassifier.predict_one.feat[{j}]")
            for j, v in enumerate(feat)
        ]
        logits = [_dot(self.weights[c], clean_feat) + self.biases[c] for c in range(self.n_classes)]
        if not all(math.isfinite(v) for v in logits):
            raise ValueError("LinearClassifier.predict_one: non-finite logit computed")
        return self.classes[_argmax(logits)]

    def predict(self, features: list[list[float]]) -> list[str]:
        """Predict class labels for a list of feature vectors."""
        return [self.predict_one(f) for f in features]

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_bytes(self) -> bytes:
        """Serialize classifier to schema-versioned JSON header + binary weights blob."""
        if len(self.biases) != self.n_classes:
            raise ValueError("LinearClassifier.to_bytes: biases length mismatch")
        if len(self.weights) != self.n_classes or len(self.centroids) != self.n_classes:
            raise ValueError("LinearClassifier.to_bytes: weights/centroids row count mismatch")

        validated_biases = [
            _require_finite_float(b, f"LinearClassifier.biases[{i}]")
            for i, b in enumerate(self.biases)
        ]
        flat_weights: list[float] = []
        flat_centroids: list[float] = []
        for c in range(self.n_classes):
            if len(self.weights[c]) != self.n_features:
                raise ValueError(f"LinearClassifier.to_bytes: weights[{c}] length mismatch")
            if len(self.centroids[c]) != self.n_features:
                raise ValueError(f"LinearClassifier.to_bytes: centroids[{c}] length mismatch")
            for j in range(self.n_features):
                flat_weights.append(
                    _require_finite_float(self.weights[c][j], f"LinearClassifier.weights[{c}][{j}]")
                )
                flat_centroids.append(
                    _require_finite_float(
                        self.centroids[c][j], f"LinearClassifier.centroids[{c}][{j}]"
                    )
                )

        header = {
            "biases": validated_biases,
            "classes": self.classes,
            "n_features": self.n_features,
            "schema": _CLASSIFIER_SCHEMA,
            "target_height": self.target_height,
            "target_width": self.target_width,
            "version": _CLASSIFIER_VERSION,
        }
        header_bytes = json.dumps(
            header, separators=(",", ":"), sort_keys=True, allow_nan=False
        ).encode("utf-8")
        fmt = f">{self.n_classes * self.n_features}d"
        weight_bytes = struct.pack(fmt, *flat_weights)
        centroid_bytes = struct.pack(fmt, *flat_centroids)
        return struct.pack(">I", len(header_bytes)) + header_bytes + weight_bytes + centroid_bytes

    @classmethod
    def from_bytes(cls, data: bytes) -> LinearClassifier:
        """Deserialize and strictly validate a classifier produced by ``to_bytes``."""
        if len(data) < 4:
            raise ValueError("LinearClassifier.from_bytes: data too short")
        (header_len,) = struct.unpack_from(">I", data, 0)
        if header_len == 0 or header_len > _MAX_HEADER_BYTES or 4 + header_len > len(data):
            raise ValueError("LinearClassifier.from_bytes: invalid or truncated header length")

        try:
            header_text = data[4 : 4 + header_len].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"LinearClassifier.from_bytes: invalid UTF-8 header: {exc}") from exc

        try:
            header_raw = json.loads(header_text, parse_constant=_reject_non_finite_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"LinearClassifier.from_bytes: invalid JSON header: {exc}") from exc

        if not isinstance(header_raw, dict):
            raise ValueError("LinearClassifier.from_bytes: header must be a JSON object")

        if header_raw.get("schema") != _CLASSIFIER_SCHEMA:
            raise ValueError(
                f"LinearClassifier.from_bytes: unsupported schema {header_raw.get('schema')!r}"
            )

        classes = _validate_classes(header_raw.get("classes"), "LinearClassifier.header.classes")
        n_features = _require_pos_int(
            header_raw.get("n_features"), "LinearClassifier.header.n_features"
        )
        target_height = _require_pos_int(
            header_raw.get("target_height"),
            "LinearClassifier.header.target_height",
            max_val=_MAX_IMAGE_DIMENSION,
        )
        target_width = _require_pos_int(
            header_raw.get("target_width"),
            "LinearClassifier.header.target_width",
            max_val=_MAX_IMAGE_DIMENSION,
        )

        raw_biases = header_raw.get("biases")
        if not isinstance(raw_biases, list) or len(raw_biases) != len(classes):
            raise ValueError("LinearClassifier.from_bytes: biases must match classes length")
        biases = [
            _require_finite_float(b, f"LinearClassifier.header.biases[{i}]")
            for i, b in enumerate(raw_biases)
        ]

        n_classes = len(classes)
        n_floats = n_classes * n_features
        if n_floats > _MAX_MODEL_FLOATS:
            raise ValueError(
                f"LinearClassifier.from_bytes: parameter count ({n_floats}) exceeds limit "
                f"({_MAX_MODEL_FLOATS})"
            )

        offset = 4 + header_len
        fmt = f">{n_floats}d"
        size = struct.calcsize(fmt)
        expected_total = offset + 2 * size
        if len(data) != expected_total:
            raise ValueError(
                f"LinearClassifier.from_bytes: payload length mismatch: "
                f"expected {expected_total}, got {len(data)}"
            )

        flat_weights = struct.unpack_from(fmt, data, offset)
        flat_centroids = struct.unpack_from(fmt, data, offset + size)
        if not all(math.isfinite(v) for v in flat_weights):
            raise ValueError("LinearClassifier.from_bytes: non-finite weight value")
        if not all(math.isfinite(v) for v in flat_centroids):
            raise ValueError("LinearClassifier.from_bytes: non-finite centroid value")

        obj = cls(
            classes,
            n_features,
            target_height=target_height,
            target_width=target_width,
        )
        obj.biases = biases
        obj.weights = [
            list(flat_weights[c * n_features : (c + 1) * n_features]) for c in range(n_classes)
        ]
        obj.centroids = [
            list(flat_centroids[c * n_features : (c + 1) * n_features]) for c in range(n_classes)
        ]
        return obj
