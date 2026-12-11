"""Read AI 1's signed v1 handoff without importing its generator."""
import hashlib
import json
import re
from pathlib import Path

import numpy as np

SCHEMA = 'm44.synthetic.kitti.v1'


def load_dataset(folder):
    folder = Path(folder)
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    raw = (folder / 'samples.jsonl').read_bytes()
    if manifest['schema_version'] != SCHEMA:
        raise ValueError('Unsupported manifest schema')
    if set(manifest['frames']) != set(manifest['splits']) or len(set(manifest['frames'])) != len(manifest['frames']):
        raise ValueError('Invalid manifest frames')
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    seen, anchors = set(), {}
    for row in rows:
        source = row['source']
        frame, obj = source['frame_id'], source['object_id']
        if (row['schema_version'] != SCHEMA or row['coordinate_frame'] != 'VELODYNE'
                or row['unit'] != 'meter' or type(row['is_corrupted']) is not bool):
            raise ValueError('Invalid schema/frame/unit/ground truth')
        if (not re.fullmatch(r'[0-9]{6}', frame) or type(obj) is not int or obj < 1
                or source['label_line_index'] != obj):
            raise ValueError('Invalid source identity')
        if row['split'] not in ('train', 'validation', 'test') or manifest['splits'].get(frame) != row['split']:
            raise ValueError('Frame split leakage or manifest mismatch')
        if not re.fullmatch(r'[A-Za-z0-9_-]+', row['sample_id']) or row['sample_id'] in seen:
            raise ValueError('Invalid or duplicated sample ID')
        seen.add(row['sample_id'])
        for field in ('clean_cuboid', 'corrupted_cuboid', 'camera_cuboid'):
            points = np.asarray(row[field]['vertices_xyz'], dtype=float)
            if points.shape != (8, 3) or not np.isfinite(points).all():
                raise ValueError('Expected eight finite authoritative vertices')
        reference = row['reference_2d']
        box = reference['bbox_xyxy']
        if (len(box) != 4 or not np.isfinite(box).all() or box[0] >= box[2] or box[1] >= box[3]
                or any(type(reference[k]) is not int or reference[k] <= 1 for k in ('width', 'height'))):
            raise ValueError('Invalid 2D reference')
        q = row['quality']
        if type(q['occluded']) is not int or q['occluded'] not in range(4) or not 0 <= q['truncated'] <= 1:
            raise ValueError('Invalid quality')
        for key, modality, extension in [('image_path','image_2','png'), ('lidar_path','velodyne','bin'),
                                         ('calibration_path','calib','txt'), ('label_path','label_2','txt')]:
            value = source[key].replace('\\', '/')
            if not value.endswith(f'training/{modality}/{frame}.{extension}') or '..' in value.split('/'):
                raise ValueError('Source path/frame mismatch')
        if row['is_corrupted']:
            if not row['corruption'] or not row['corruption']['operations'] or row['corruption']['seed'] != manifest['seed']:
                raise ValueError('Missing corruption provenance')
        elif row['corruption'] is not None or row['clean_cuboid'] != row['corrupted_cuboid']:
            raise ValueError('Clean ground truth changed')
        key = (frame, obj)
        if not row['is_corrupted']:
            if key in anchors:
                raise ValueError('Duplicate clean anchor')
            anchors[key] = row
    for row in rows:
        anchor = anchors.get((row['source']['frame_id'], row['source']['object_id']))
        if anchor is None:
            raise ValueError('Missing clean anchor')
        for field in ('source', 'reference_2d', 'quality', 'kitti_label', 'camera_cuboid', 'clean_cuboid', 'split'):
            if row[field] != anchor[field]:
                raise ValueError(f'Clean/corrupted pairing mismatch: {field}')
    return manifest, rows, hashlib.sha256(raw).hexdigest()
