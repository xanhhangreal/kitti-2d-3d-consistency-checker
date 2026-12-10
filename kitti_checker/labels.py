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


def calibration_matrix(calibration: str, name: str, shape: tuple[int, int]) -> np.ndarray:
    rows = []
    for line in calibration.splitlines():
        key, _, values = line.partition(":")
        if key.strip() == name:
            rows.append(values.split())
    size = math.prod(shape)
    if len(rows) != 1 or len(rows[0]) != size:
        raise ValueError(f"Calibration needs exactly one {name} row with {size} values")
    try:
        matrix = np.asarray(rows[0], dtype=float).reshape(shape)
    except ValueError as exc:
        raise ValueError(f"Calibration {name} has an invalid numeric value") from exc
    if not np.isfinite(matrix).all():
        raise ValueError(f"Calibration {name} must be finite")
    return matrix


def parse_p2(calibration: str) -> np.ndarray:
    return calibration_matrix(calibration, "P2", (3, 4))
