"""Read-only source-verifying adapter for schema v1 authoritative vertices.

load_dataset is the structural/metadata parser (also useful before mounting
media). This production boundary additionally verifies topology and real source
association. It never substitutes another path if the declared path is missing.
"""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import numpy as np

from .synthetic_dataset import load_dataset
from .cuboid_geometry import validate_cuboid
from .dataset import Frame, decode_png
from .labels import parse_cars
from .projection import camera_corners
from .lidar_projection import to_camera, measure_vertices


def read_reference(root, reference):
    root=Path(root).resolve(strict=True)
    parts=reference.split('!/')
    path=(root/parts[0]).resolve(strict=True)
    if not path.is_relative_to(root):
        raise ValueError('source reference escapes dataset root (symlink/junction)')
    if len(parts)==1:
        return path.read_bytes()
    if len(parts)!=2:
        raise ValueError('invalid ZIP source reference')
    with ZipFile(path) as archive:
        return archive.read(parts[1])


def load_verified_dataset(folder):
    manifest,samples,digest=load_dataset(folder)
    frames,labels,hashes={}, {}, {}
    root=Path(manifest['dataset_root'])
    for sample in samples:
        source=sample['source'];fid=source['frame_id'];oid=source['object_id']
        if fid not in frames:
            raw={key:read_reference(root,source[key]) for key in
                 ('image_path','label_path','calibration_path','lidar_path')}
            scan=raw['lidar_path']
            if not scan or len(scan)%16 or not np.isfinite(np.frombuffer(scan,dtype='<f4')).all():
                raise ValueError(f'{fid}: invalid genuine Velodyne scan')
            frames[fid]=Frame(fid,decode_png(raw['image_path'],source['image_path']),
                              raw['label_path'].decode(),raw['calibration_path'].decode(),
                              {key:source[key] for key in raw})
            labels[fid]={c.object_id:c for c in parse_cars(frames[fid].labels)}
            hashes[fid]={key:hashlib.sha256(value).hexdigest() for key,value in raw.items()}
        frame=frames[fid]
        if any(source[key]!=value for key,value in frame.sources.items()):
            raise ValueError(f'{fid}: inconsistent frame source references')
        if oid not in labels[fid]:
            raise ValueError(f'{fid}/K{oid}: missing original Car label line')
        car=labels[fid][oid];ref=sample['reference_2d'];label=sample['kitti_label']
        if (ref['width'],ref['height'])!=(frame.image.shape[1],frame.image.shape[0]) or ref['bbox_xyxy']!=list(car.bbox_2d):
            raise ValueError(f'{fid}/K{oid}: reference image/bbox differs from source')
        if (label.get('dimensions_hwl')!=list(car.dimensions) or label.get('location_camera_bottom_xyz')!=list(car.location)
                or label.get('rotation_y')!=car.rotation_y or label.get('alpha')!=float(frame.labels.splitlines()[oid-1].split()[3])):
            raise ValueError(f'{fid}/K{oid}: kitti_label differs from original source')
        if sample['quality']['occluded']!=car.occluded or sample['quality']['truncated']!=car.truncated:
            raise ValueError(f'{fid}/K{oid}: quality differs from source')
        for field in ('camera_cuboid','clean_cuboid','corrupted_cuboid'):
            validate_cuboid(sample[field]['vertices_xyz'])
        expected=camera_corners(car)
        if (not np.allclose(sample['camera_cuboid']['vertices_xyz'],expected,atol=1e-8,rtol=0) or
                not np.allclose(to_camera(sample['clean_cuboid']['vertices_xyz'],frame.calibration),expected,atol=1e-8,rtol=0)):
            raise ValueError(f'{fid}/K{oid}: clean geometry/calibration does not match source')
        result=measure_vertices(sample['corrupted_cuboid']['vertices_xyz'],car.bbox_2d,ref['width'],ref['height'],frame.calibration)
        declared=sample['projection']
        if type(declared.get('valid')) is not bool or declared['valid']!=result.projection_valid:
            raise ValueError(f"{sample['sample_id']}: declared projection validity differs")
        if result.projection_valid and not np.allclose(declared['vertices_uv'],result.corners,atol=1e-6,rtol=0):
            raise ValueError(f"{sample['sample_id']}: declared projection differs")
        if not result.projection_valid and declared['reason']!=result.geometry_reason:
            raise ValueError(f"{sample['sample_id']}: declared invalid reason differs")
    return manifest,samples,digest,frames,hashes
