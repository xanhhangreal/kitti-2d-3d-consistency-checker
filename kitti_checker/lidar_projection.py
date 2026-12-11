"""Exact-vertex Velodyne projection; camera label_2 stays on project_car."""
import numpy as np

from .labels import calibration_matrix, parse_p2
from .projection import ProjectionError, project_points, envelope
from .scoring import Measurement, clip_box, box_metrics, _valid_box


def calibration(text):
    p2 = parse_p2(text)
    tr = calibration_matrix(text, 'Tr_velo_to_cam', (3, 4))
    rect = calibration_matrix(text, 'R0_rect', (3, 3))
    for rotation in (tr[:, :3], rect):
        if not np.allclose(rotation @ rotation.T, np.eye(3), atol=1e-4) or np.linalg.det(rotation) <= 0:
            raise ValueError('invalid_calibration_rotation')
    if np.linalg.matrix_rank(p2[:, :3]) != 3:
        raise ValueError('singular_projection_matrix')
    return p2, tr, rect


def to_camera(points, text):
    xyz = np.asarray(points, dtype=float)
    if xyz.ndim != 2 or xyz.shape[1] != 3 or not np.isfinite(xyz).all():
        raise ProjectionError('invalid_velodyne_points')
    _, tr, rect = calibration(text)
    return (xyz @ tr[:, :3].T + tr[:, 3]) @ rect.T


def project_velodyne(points, text):
    return project_points(to_camera(points, text), calibration(text)[0])


def measure_vertices(vertices, bbox, width, height, text):
    try:
        xyz = np.asarray(vertices, dtype=float)
        if xyz.shape != (8, 3) or not np.isfinite(xyz).all():
            raise ProjectionError('invalid_cuboid_vertices')
        if np.linalg.matrix_rank(xyz - xyz.mean(axis=0)) < 3:
            raise ProjectionError('degenerate_cuboid')
        uv = project_velodyne(xyz, text)
        box = envelope(uv)
        gt, clipped = clip_box(bbox, width, height), clip_box(box, width, height)
        if not _valid_box(bbox) or not _valid_box(gt):
            return Measurement(uv, box, geometry_reason='invalid_or_empty_bbox_2d')
        if not _valid_box(clipped):
            return Measurement(uv, box, geometry_reason='empty_projected_bbox')
        iou, edges = box_metrics(gt, clipped)
        return Measurement(uv, box, iou, edges)
    except (ValueError, np.linalg.LinAlgError) as exc:
        return Measurement(geometry_reason=str(exc))
