"""Exact-vertex Velodyne projection; camera label_2 stays on project_car."""
import numpy as np
from dataclasses import dataclass

from .labels import calibration_matrix, parse_p2
from .projection import ProjectionError, project_points, envelope
from .scoring import Measurement, clip_box, box_metrics, _valid_box
from .cuboid_geometry import validate_cuboid


@dataclass(frozen=True)
class VertexMeasurement(Measurement):
    geometry_valid: bool = False

    @property
    def projection_valid(self):
        return self.corners is not None

    @property
    def consistency_score(self):
        return self.iou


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
    geometry_valid = False
    try:
        try:
            xyz = validate_cuboid(vertices)
        except ValueError as exc:
            # Preserve all applicable diagnostics without ever projecting invalid
            # geometry. Some legacy depth fixtures also deform one corner.
            reason = str(exc)
            try:
                camera = to_camera(vertices,text)
                if (camera[:,2] <= .01).any():
                    reason += ';corner_depth_le_0.01_m'
            except (ValueError, TypeError, IndexError):
                pass
            return VertexMeasurement(geometry_reason=reason)
        geometry_valid = True
        uv = project_velodyne(xyz, text)
        box = envelope(uv)
        gt, clipped = clip_box(bbox, width, height), clip_box(box, width, height)
        if not _valid_box(bbox) or not _valid_box(gt):
            return VertexMeasurement(uv, box, geometry_reason='invalid_or_empty_bbox_2d', geometry_valid=True)
        if not _valid_box(clipped):
            return VertexMeasurement(uv, box, geometry_reason='empty_projected_bbox', geometry_valid=True)
        iou, edges = box_metrics(gt, clipped)
        return VertexMeasurement(uv, box, iou, edges, geometry_valid=True)
    except (ValueError, np.linalg.LinAlgError) as exc:
        return VertexMeasurement(geometry_reason=str(exc), geometry_valid=geometry_valid)
