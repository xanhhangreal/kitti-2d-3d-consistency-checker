from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class Car:
    object_id: int
    truncated: float
    occluded: int
    bbox_2d: tuple[float, ...]
    dimensions: tuple[float, ...]
    location: tuple[float, ...]
    rotation_y: float


def parse_cars(labels: str) -> list[Car]:
    cars = []
    for line_no, line in enumerate(labels.splitlines(), start=1):
        fields = line.split()
        if not fields or fields[0] != "Car":
            continue
        if len(fields) != 15:
            raise ValueError(f"Label line {line_no}: expected 15 KITTI Object ground-truth fields")
        try:
            truncated = float(fields[1])
            occluded = int(fields[2])
            float(fields[3])  # alpha is not used by the projection
            geometry = tuple(map(float, fields[4:]))
        except ValueError as exc:
            raise ValueError(f"Label line {line_no}: invalid numeric field") from exc
        if not math.isfinite(truncated) or not 0 <= truncated <= 1 or not 0 <= occluded <= 3:
            raise ValueError(f"Label line {line_no}: invalid truncation or occlusion")
        cars.append(Car(line_no, truncated, occluded, geometry[:4], geometry[4:7],
                        geometry[7:10], geometry[10]))
    return cars


def parse_p2(calibration: str) -> np.ndarray:
    rows = []
    for line in calibration.splitlines():
        key, _, values = line.partition(":")
        if key.strip() == "P2":
            rows.append(values.split())
    if len(rows) != 1 or len(rows[0]) != 12:
        raise ValueError("Calibration needs exactly one P2 row with 12 values")
    try:
        p2 = np.asarray(rows[0], dtype=float).reshape(3, 4)
    except ValueError as exc:
        raise ValueError("Calibration P2 has an invalid numeric value") from exc
    if not np.isfinite(p2).all():
        raise ValueError("Calibration P2 must be finite")
    return p2
