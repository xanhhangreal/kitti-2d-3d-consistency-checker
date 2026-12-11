"""Canonical eight-vertex cuboids; no yaw-only reconstruction or repair.

Length tolerance: 1e-8 m + 1e-6 times maximum edge, plus 64 coordinate ULPs.
Normalized axis dot tolerance: 1e-5 (rounded KITTI rotations are ~1e-7).
These are numerical tolerances, not permission to fit a deformed box.
"""
import numpy as np

FACES = ((0,1,2,3), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7))
AXIS_EDGES = (((0,1),(3,2),(4,5),(7,6)),
              ((0,3),(1,2),(4,7),(5,6)),
              ((0,4),(1,5),(2,6),(3,7)))
ORTHOGONAL_COS_TOL = 1e-5


def coordinate_tolerance(points, scale):
    return 1e-8 + 1e-6*scale + 64*np.finfo(float).eps*max(1.,float(np.max(abs(points))))


def validate_cuboid(vertices):
    try:
        points = np.asarray(vertices, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError('invalid_cuboid_vertices') from exc
    if points.shape != (8,3) or not np.isfinite(points).all():
        raise ValueError('invalid_cuboid_vertices')
    axes = points[[1,3,4]]-points[0]
    lengths = np.linalg.norm(axes,axis=1)
    tol = coordinate_tolerance(points,float(max(lengths)))
    distances = np.linalg.norm(points[:,None]-points[None,:],axis=2)
    if np.any(distances[np.triu_indices(8,1)] <= tol):
        raise ValueError('duplicate_vertex')
    if min(lengths) <= tol or np.linalg.matrix_rank(axes) < 3:
        raise ValueError('degenerate_cuboid')
    for axis,edges in enumerate(AXIS_EDGES):
        vectors = np.asarray([points[b]-points[a] for a,b in edges])
        if np.any(np.linalg.norm(vectors-axes[axis],axis=1)>tol):
            raise ValueError('inconsistent_opposite_edges:invalid_corner_order')
    normalized = axes/lengths[:,None]
    if np.max(abs(normalized@normalized.T-np.eye(3))) > ORTHOGONAL_COS_TOL:
        raise ValueError('non_orthogonal_axes')
    # Ordered parallelograms on all six faces, hence planar noncrossing faces.
    for a,b,c,d in FACES:
        if np.linalg.norm(points[a]+points[c]-points[b]-points[d])>tol:
            raise ValueError('invalid_face_topology')
    return points
