"""Independent scalar port of KITTI devkit computeBox3D.m/projectToImage.m."""

import csv
import math
from pathlib import Path

import numpy as np

from .labels import Car
from .projection import project_car, project_points


def _devkit_pixels(car: Car, p2: np.ndarray) -> np.ndarray:
    h, w, length = car.dimensions
    tx, ty, tz = car.location
    c, s = math.cos(car.rotation_y), math.sin(car.rotation_y)
    x = [length / 2, length / 2, -length / 2, -length / 2] * 2
    y = [0] * 4 + [-h] * 4
    z = [w / 2, -w / 2, -w / 2, w / 2] * 2
    result = []
    for xx, yy, zz in zip(x, y, z):
        point = (c * xx + s * zz + tx, yy + ty, -s * xx + c * zz + tz, 1)
        if point[2] < 0.1:  # Devkit drawing guard; distinct from pilot's 0.01 m.
            raise ValueError(f"K{car.object_id}: KITTI devkit would skip a corner below 0.1 m")
        u, v, scale = (sum(a * b for a, b in zip(row, point)) for row in p2.tolist())
        result.append((u / scale, v / scale))
    return np.array(result)


def verify_projection(cars: list[Car], p2: np.ndarray, destination: Path) -> float:
    synthetic = np.array([[100, 0, 50, 0], [0, 100, 50, 0], [0, 0, 1, 0]])
    np.testing.assert_allclose(project_points(np.array([[1, 0, 10]]), synthetic), [[60, 50]])
    if not cars:
        raise ValueError("Projection verification requires at least one Car label")
    comparisons = []
    max_error = 0.0
    for car in cars:
        actual = project_car(car, p2)
        expected = _devkit_pixels(car, p2)
        errors = np.linalg.norm(actual - expected, axis=1)
        max_error = max(max_error, float(errors.max()))
        for corner, ((u, v), (u_ref, v_ref), error) in enumerate(zip(actual, expected, errors), 1):
            comparisons.append((car.object_id, corner, u, v, u_ref, v_ref, error))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["object_id", "corner", "u", "v", "u_devkit_port", "v_devkit_port", "error_px"])
        writer.writerows(comparisons)
    if max_error > 1e-9:
        raise ValueError(f"Projection differs from devkit port: max error {max_error:.3g} px")
    return max_error
