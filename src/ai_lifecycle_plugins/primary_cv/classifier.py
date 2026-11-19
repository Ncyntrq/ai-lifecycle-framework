"""Deterministic supervised classifier for the primary CV classification plugin.

Implements:
- Nearest-centroid classifier (always used for prediction; centroids are updated
  during training as a stable initialization).
- L2-regularized linear classifier (batch gradient descent) trained on top of
  the centroid initialization for improved accuracy.
- JSON + binary weight serialization/deserialization.

All operations use Python 3.12 stdlib only (struct, math, json).
"""

from __future__ import annotations

import json
import math
import struct

# ---------------------------------------------------------------------------
# Internal math helpers
# ---------------------------------------------------------------------------


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _softmax(logits: list[float]) -> list[float]:
    max_l = max(logits)
    exps = [math.exp(v - max_l) for v in logits]
    s = sum(exps)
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
    """Regularized linear classifier with nearest-centroid initialization.

    Attributes:
        classes: ordered list of class labels.
        n_features: number of input features.
        weights: list of per-class weight vectors (n_classes x n_features).
        biases: per-class bias terms (n_classes,).
        centroids: per-class feature centroids used for nearest-centroid prediction.
    """

    def __init__(
        self,
        classes: list[str],
        n_features: int,
    ) -> None:
        self.classes = list(classes)
        self.n_classes = len(classes)
        self.n_features = n_features
        self.weights: list[list[float]] = [[0.0] * n_features for _ in range(self.n_classes)]
        self.biases: list[float] = [0.0] * self.n_classes
        self.centroids: list[list[float]] = [[0.0] * n_features for _ in range(self.n_classes)]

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
        """Fit the classifier.

        First computes class centroids (nearest-centroid initialization), then
        runs batch gradient descent with L2 regularization.

        Args:
            features: list of feature vectors (n_samples x n_features).
            labels: string class label for each sample.
            epochs: number of gradient descent passes.
            learning_rate: step size.
            l2_penalty: L2 regularization coefficient.

        Returns:
            dict with ``loss`` and ``train_accuracy`` after final epoch.
        """
        n = len(features)
        if n == 0:
            raise ValueError("LinearClassifier.fit: no training samples")
        if n != len(labels):
            raise ValueError("LinearClassifier.fit: features and labels length mismatch")

        # Encode labels
        label_to_idx = {cls: i for i, cls in enumerate(self.classes)}
        y: list[int] = []
        for lbl in labels:
            if lbl not in label_to_idx:
                raise ValueError(f"LinearClassifier.fit: unknown label {lbl!r}")
            y.append(label_to_idx[lbl])

        # --- Centroid computation ---
        counts = [0] * self.n_classes
        sums: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]
        for feat, yi in zip(features, y, strict=True):
            counts[yi] += 1
            for j in range(self.n_features):
                sums[yi][j] += feat[j]
        for c in range(self.n_classes):
            if counts[c] > 0:
                self.centroids[c] = [sums[c][j] / counts[c] for j in range(self.n_features)]
            # Initialize weights from centroid
            self.weights[c] = list(self.centroids[c])
            self.biases[c] = 0.0

        # --- Batch gradient descent ---
        last_loss = 0.0
        last_acc = 0.0

        for _ in range(epochs):
            # Forward pass: compute logits and softmax probabilities
            probs_list: list[list[float]] = []
            for feat in features:
                logits = [
                    _dot(self.weights[c], feat) + self.biases[c] for c in range(self.n_classes)
                ]
                probs_list.append(_softmax(logits))

            # Compute cross-entropy loss + L2 regularization
            ce_loss = 0.0
            for i, probs in enumerate(probs_list):
                ce_loss -= math.log(max(probs[y[i]], 1e-12))
            reg_loss = 0.0
            for c in range(self.n_classes):
                reg_loss += sum(w * w for w in self.weights[c])
            last_loss = ce_loss / n + 0.5 * l2_penalty * reg_loss

            # Gradients (softmax cross-entropy)
            dW: list[list[float]] = [[0.0] * self.n_features for _ in range(self.n_classes)]
            db: list[float] = [0.0] * self.n_classes

            for i, (feat, probs) in enumerate(zip(features, probs_list, strict=True)):
                for c in range(self.n_classes):
                    delta = probs[c] - (1.0 if y[i] == c else 0.0)
                    db[c] += delta
                    for j in range(self.n_features):
                        dW[c][j] += delta * feat[j]

            # Update weights with L2 regularization
            for c in range(self.n_classes):
                self.biases[c] -= learning_rate * db[c] / n
                for j in range(self.n_features):
                    grad_w = dW[c][j] / n + l2_penalty * self.weights[c][j]
                    self.weights[c][j] -= learning_rate * grad_w

        # Final accuracy
        correct = 0
        for feat, yi in zip(features, y, strict=True):
            pred = self.predict_one(feat)
            if pred == self.classes[yi]:
                correct += 1
        last_acc = correct / n if n > 0 else 0.0

        return {"loss": last_loss, "train_accuracy": last_acc}

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------

    def predict_one(self, feat: list[float]) -> str:
        """Predict the class label for a single feature vector."""
        logits = [_dot(self.weights[c], feat) + self.biases[c] for c in range(self.n_classes)]
        return self.classes[_argmax(logits)]

    def predict(self, features: list[list[float]]) -> list[str]:
        """Predict class labels for a list of feature vectors."""
        return [self.predict_one(f) for f in features]

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def to_bytes(self) -> bytes:
        """Serialize classifier to JSON header + binary weights blob.

        Format:
          - 4 bytes (big-endian uint32): JSON header byte length.
          - N bytes: UTF-8 JSON with keys: classes, n_features, biases.
          - Remaining: packed float64 weights (n_classes * n_features) in
            class-major order, then centroids in the same layout.
        """
        header = {
            "classes": self.classes,
            "n_features": self.n_features,
            "biases": self.biases,
        }
        header_bytes = json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")
        # Pack weights: n_classes rows of n_features float64
        fmt = f">{self.n_classes * self.n_features}d"
        flat_weights = [w for row in self.weights for w in row]
        flat_centroids = [w for row in self.centroids for w in row]
        weight_bytes = struct.pack(fmt, *flat_weights)
        centroid_bytes = struct.pack(fmt, *flat_centroids)
        return struct.pack(">I", len(header_bytes)) + header_bytes + weight_bytes + centroid_bytes

    @classmethod
    def from_bytes(cls, data: bytes) -> LinearClassifier:
        """Deserialize a classifier from bytes produced by ``to_bytes``."""
        if len(data) < 4:
            raise ValueError("LinearClassifier.from_bytes: data too short")
        (header_len,) = struct.unpack_from(">I", data, 0)
        if 4 + header_len > len(data):
            raise ValueError("LinearClassifier.from_bytes: truncated header")
        header = json.loads(data[4 : 4 + header_len].decode("utf-8"))
        classes: list[str] = header["classes"]
        n_features: int = header["n_features"]
        biases: list[float] = header["biases"]

        obj = cls(classes, n_features)
        obj.biases = biases

        n_classes = len(classes)
        n_floats = n_classes * n_features
        offset = 4 + header_len
        fmt = f">{n_floats}d"
        size = struct.calcsize(fmt)
        if offset + 2 * size > len(data):
            raise ValueError("LinearClassifier.from_bytes: truncated weight data")
        flat_weights = struct.unpack_from(fmt, data, offset)
        offset += size
        flat_centroids = struct.unpack_from(fmt, data, offset)

        obj.weights = [
            list(flat_weights[c * n_features : (c + 1) * n_features]) for c in range(n_classes)
        ]
        obj.centroids = [
            list(flat_centroids[c * n_features : (c + 1) * n_features]) for c in range(n_classes)
        ]
        return obj
