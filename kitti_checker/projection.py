import math

import numpy as np

from .labels import Car


EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6),
         (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7))


class ProjectionError(ValueError):
    pass


def project_points(points: np.ndarray, p2: np.ndarray) -> np.ndarray:
    if not np.isfinite(points).all():
        raise ProjectionError("non_finite_corners")
    if (points[:, 2] <= 0.01).any():
        raise ProjectionError("corner_depth_le_0.01_m")
    homogeneous = np.column_stack((points, np.ones(len(points))))
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        camera = homogeneous @ p2.T
        if (camera[:, 2] <= 0).any():
            raise ProjectionError("nonpositive_projection_denominator")
        if not np.isfinite(camera).all():
            raise ProjectionError("non_finite_projection")
        pixels = camera[:, :2] / camera[:, 2:3]
    if not np.isfinite(pixels).all():
        raise ProjectionError("non_finite_projection")
    return pixels


def camera_corners(car: Car) -> np.ndarray:
    h, w, length = car.dimensions
    if not all(math.isfinite(size) and size > 0 for size in car.dimensions):
        raise ProjectionError("invalid_dimensions")
    if not math.isfinite(car.rotation_y) or not all(map(math.isfinite, car.location)):
        raise ProjectionError("invalid_pose")
    x, z = length / 2, w / 2
    base = np.array([(x, 0, z), (x, 0, -z), (-x, 0, -z), (-x, 0, z)])
    corners = np.vstack((base, base - [0, h, 0]))
    c, s = math.cos(car.rotation_y), math.sin(car.rotation_y)
    rotation = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    with np.errstate(over="ignore", invalid="ignore"):
        points = corners @ rotation.T + car.location
    return points


def project_car(car: Car, p2: np.ndarray) -> np.ndarray:
    return project_points(camera_corners(car), p2)


def envelope(pixels: np.ndarray) -> tuple[float, ...]:
    return tuple(np.concatenate((pixels.min(axis=0), pixels.max(axis=0))).tolist())
