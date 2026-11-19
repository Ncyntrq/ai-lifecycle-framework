"""2D Bounding-box primitives: BoundingBox, IoU, NMS, proportional scaling.

All arithmetic is pure Python — no third-party packages.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned bounding box with an integer pixel coordinate system.

    Coordinates are *inclusive* on x_min/y_min and *exclusive* on x_max/y_max
    so that ``width = x_max - x_min`` and ``height = y_max - y_min``.
    """

    x_min: float
    y_min: float
    x_max: float
    y_max: float
    class_label: str
    score: float = 1.0

    # ------------------------------------------------------------------
    # Geometry helpers
    # ------------------------------------------------------------------

    @property
    def width(self) -> float:
        return self.x_max - self.x_min

    @property
    def height(self) -> float:
        return self.y_max - self.y_min

    @property
    def area(self) -> float:
        return max(0.0, self.width) * max(0.0, self.height)

    def is_valid_for(self, img_width: int, img_height: int) -> bool:
        """Return True iff box geometry is strictly valid within canvas."""
        return (
            0 <= self.x_min < self.x_max <= img_width and 0 <= self.y_min < self.y_max <= img_height
        )


# ---------------------------------------------------------------------------
# Intersection-over-Union
# ---------------------------------------------------------------------------


def iou(a: BoundingBox, b: BoundingBox) -> float:
    """Exact 2-D Intersection-over-Union.

    Returns 0.0 when both areas are zero (degenerate case).
    """
    ix_min = max(a.x_min, b.x_min)
    iy_min = max(a.y_min, b.y_min)
    ix_max = min(a.x_max, b.x_max)
    iy_max = min(a.y_max, b.y_max)
    inter_w = max(0.0, ix_max - ix_min)
    inter_h = max(0.0, iy_max - iy_min)
    intersection = inter_w * inter_h
    union = a.area + b.area - intersection
    if union <= 0.0:
        return 0.0
    return intersection / union


# ---------------------------------------------------------------------------
# Greedy Non-Maximum Suppression
# ---------------------------------------------------------------------------


def nms(boxes: list[BoundingBox], iou_threshold: float = 0.4) -> list[BoundingBox]:
    """Greedy class-agnostic NMS: highest score survives; suppress overlaps >= threshold.

    ``boxes`` is sorted descending by score.  The returned list preserves order.
    """
    if not boxes:
        return []
    sorted_boxes = sorted(boxes, key=lambda b: b.score, reverse=True)
    kept: list[BoundingBox] = []
    suppressed = [False] * len(sorted_boxes)
    for i, box in enumerate(sorted_boxes):
        if suppressed[i]:
            continue
        kept.append(box)
        for j in range(i + 1, len(sorted_boxes)):
            if not suppressed[j]:
                if iou(box, sorted_boxes[j]) >= iou_threshold:
                    suppressed[j] = True
    return kept


# ---------------------------------------------------------------------------
# Proportional coordinate scaling
# ---------------------------------------------------------------------------


def scale_box(box: BoundingBox, scale_x: float, scale_y: float) -> BoundingBox:
    """Scale a bounding box proportionally when resizing a canvas.

    ``scale_x = new_width / old_width``,
    ``scale_y = new_height / old_height``.
    """
    return BoundingBox(
        x_min=box.x_min * scale_x,
        y_min=box.y_min * scale_y,
        x_max=box.x_max * scale_x,
        y_max=box.y_max * scale_y,
        class_label=box.class_label,
        score=box.score,
    )


def scale_boxes(boxes: list[BoundingBox], scale_x: float, scale_y: float) -> list[BoundingBox]:
    """Scale a list of bounding boxes proportionally."""
    return [scale_box(b, scale_x, scale_y) for b in boxes]


# ---------------------------------------------------------------------------
# Detection matching helpers
# ---------------------------------------------------------------------------


def match_predictions(
    predictions: list[BoundingBox],
    ground_truth: list[BoundingBox],
    iou_threshold: float = 0.5,
) -> tuple[int, int, int, float]:
    """Greedy matching of predicted boxes to GT boxes by class + IoU.

    Returns ``(tp, fp, fn, sum_iou_matched)``.

    One GT box may be matched at most once; predictions are consumed greedily
    from highest score to lowest.
    """
    sorted_preds = sorted(predictions, key=lambda b: b.score, reverse=True)
    matched_gt = [False] * len(ground_truth)
    tp = 0
    fp = 0
    sum_iou_matched = 0.0

    for pred in sorted_preds:
        best_iou = 0.0
        best_idx = -1
        for gi, gt in enumerate(ground_truth):
            if matched_gt[gi]:
                continue
            if gt.class_label != pred.class_label:
                continue
            v = iou(pred, gt)
            if v > best_iou:
                best_iou = v
                best_idx = gi
        if best_idx >= 0 and best_iou >= iou_threshold:
            tp += 1
            sum_iou_matched += best_iou
            matched_gt[best_idx] = True
        else:
            fp += 1

    fn = sum(1 for m in matched_gt if not m)
    return tp, fp, fn, sum_iou_matched


def compute_detection_metrics(
    all_predictions: list[list[BoundingBox]],
    all_ground_truth: list[list[BoundingBox]],
    iou_threshold: float = 0.5,
) -> dict[str, float]:
    """Aggregate detection metrics over a dataset.

    Returns ``{"mean_iou": ..., "precision": ..., "recall": ..., "detection_f1": ...}``.
    ``mean_iou`` is the mean IoU over true-positive matches (0.0 when tp=0).
    """
    total_tp = 0
    total_fp = 0
    total_fn = 0
    total_iou = 0.0

    for preds, gts in zip(all_predictions, all_ground_truth, strict=False):
        tp, fp, fn, s_iou = match_predictions(preds, gts, iou_threshold)
        total_tp += tp
        total_fp += fp
        total_fn += fn
        total_iou += s_iou

    mean_iou = total_iou / total_tp if total_tp > 0 else 0.0
    precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
    recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
    denom = precision + recall
    detection_f1 = 2.0 * precision * recall / denom if denom > 0.0 else 0.0
    # Round to avoid floating-point presentation noise
    return {
        "mean_iou": round(mean_iou, 6),
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "detection_f1": round(detection_f1, 6),
    }


# Keep math imported for potential future use in caller code
_MATH_PI = math.pi  # noqa: F401 — avoids unused-import lint for stdlib math
