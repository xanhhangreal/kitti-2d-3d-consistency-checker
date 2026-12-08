from dataclasses import dataclass
import math

import numpy as np

from .labels import Car
from .projection import ProjectionError, envelope, project_car


@dataclass(frozen=True)
class Measurement:
    corners: np.ndarray | None = None
    projected_box: tuple[float, ...] | None = None
    iou: float | None = None
    edge_errors: tuple[float, ...] | None = None
    geometry_reason: str = ""

    @property
    def mean_edge_error_px(self) -> float | None:
        if self.edge_errors is None:
            return None
        return sum(self.edge_errors) / 4


def _valid_box(box: tuple[float, ...]) -> bool:
    left, top, right, bottom = box
    return all(map(math.isfinite, box)) and left < right and top < bottom


def clip_box(box: tuple[float, ...], width: int, height: int) -> tuple[float, ...]:
    return tuple(min(max(value, 0), bound)
                 for value, bound in zip(box, (width - 1, height - 1) * 2))


def box_metrics(first: tuple[float, ...], second: tuple[float, ...]) -> tuple[float, tuple[float, ...]]:
    a, b, c, d = first
    e, f, g, h = second
    area_first = (c - a) * (d - b)
    area_second = (g - e) * (h - f)
    intersection = max(0, min(c, g) - max(a, e)) * max(0, min(d, h) - max(b, f))
    return intersection / (area_first + area_second - intersection), tuple(
        abs(original - projected) for original, projected in zip(first, second)
    )


def measure(car: Car, p2: np.ndarray, width: int, height: int) -> Measurement:
    try:
        corners = project_car(car, p2)
    except ProjectionError as exc:
        return Measurement(geometry_reason=str(exc))
    projection = envelope(corners)
    gt = clip_box(car.bbox_2d, width, height)
    clipped_projection = clip_box(projection, width, height)
    if not _valid_box(car.bbox_2d) or not _valid_box(gt):
        return Measurement(corners, projection, geometry_reason="invalid_or_empty_bbox_2d")
    if not _valid_box(clipped_projection):
        return Measurement(corners, projection, geometry_reason="empty_projected_bbox")
    iou, edge_errors = box_metrics(gt, clipped_projection)
    return Measurement(corners, projection, iou, edge_errors)


def eligible(car: Car, measurement: Measurement) -> bool:
    return measurement.iou is not None and car.occluded == 0 and car.truncated == 0


def classify(car: Car, measurement: Measurement, threshold: float | None) -> tuple[str, str]:
    reasons = [measurement.geometry_reason] if measurement.geometry_reason else []
    if car.occluded != 0:
        reasons.append(f"occluded={car.occluded}")
    if car.truncated != 0:
        reasons.append(f"truncated={car.truncated:g}")
    if reasons:
        return "REVIEW", ";".join(reasons)
    if threshold is None or measurement.iou is None:
        return "REVIEW", "threshold_not_calibrated"
    if measurement.iou >= threshold:
        return "PASS", "iou_at_or_above_threshold"
    return "FLAG", "iou_below_threshold"
