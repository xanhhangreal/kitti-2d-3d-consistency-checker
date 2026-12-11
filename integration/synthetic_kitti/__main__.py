"""Generate, validate, and reproduce the M44 synthetic KITTI dataset."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import random
import re
from zipfile import ZipFile

import cv2
import numpy as np

from kitti_checker.dataset import load_frame, training_ids
from kitti_checker.labels import calibration_matrix, parse_cars, parse_p2
from kitti_checker.projection import EDGES, camera_corners as geometry, ProjectionError, project_points

SCHEMA = 'm44.synthetic.kitti.v1'
TOLERANCE_M = 1e-9
TOLERANCE_PX = 1e-6


def transform(calibration):
    tr = calibration_matrix(calibration, 'Tr_velo_to_cam', (3, 4))
    rect = calibration_matrix(calibration, 'R0_rect', (3, 3))
    matrix = np.eye(4)
    matrix[:3] = tr
    r = np.eye(4)
    r[:3, :3] = rect
    result = r @ matrix
    if not np.isfinite(result).all() or abs(np.linalg.det(result[:3, :3])) < 1e-12:
        raise ValueError('Singular camera/Velodyne calibration')
    return result


def apply_matrix(points, matrix):
    return (np.column_stack((points, np.ones(len(points)))) @ matrix.T)[:, :3]


def lidar_bytes(root, frame_id):
    path = root / 'training' / 'velodyne' / f'{frame_id}.bin'
    if path.is_file():
        return path.read_bytes(), f'training/velodyne/{frame_id}.bin'
    archive = root / 'data_object_velodyne.zip'
    with ZipFile(archive) as source:
        return source.read(f'training/velodyne/{frame_id}.bin'), f'data_object_velodyne.zip!/training/velodyne/{frame_id}.bin'


def scan_points(raw):
    if not raw or len(raw) % 16:
        raise ValueError('Invalid KITTI Velodyne record length')
    values = np.frombuffer(raw, dtype='<f4').reshape(-1, 4)
    if not np.isfinite(values).all():
        raise ValueError('Non-finite LiDAR points')
    return values


def operation(points, spec):
    result = points.copy()
    kind = spec['kind']
    if kind in ('translation', 'vertical'):
        result[:, spec['axis_index']] += spec['meters']
    elif kind == 'dimension':
        center = result.mean(axis=0)
        axis = spec['local_axis']
        # Opposite edge vectors define the exact transformed local axes.
        basis = (result[3] - result[0], result[0] - result[1], result[0] - result[4])
        direction = basis[axis] / np.linalg.norm(basis[axis])
        distance = (result - center) @ direction
        result += np.outer(distance * (spec['factor'] - 1), direction)
    elif kind == 'rotation':
        radians = math.radians(spec['degrees'])
        c, s = math.cos(radians), math.sin(radians)
        center = result.mean(axis=0)
        result = (result - center) @ np.array(((c, -s, 0), (s, c, 0), (0, 0, 1))).T + center
    elif kind == 'swap_width_length':
        center = result.mean(axis=0)
        length = np.linalg.norm(result[3] - result[0])
        width = np.linalg.norm(result[0] - result[1])
        if min(length, width) <= 0:
            raise ValueError('Degenerate cuboid')
        for axis, factor in ((0, width / length), (1, length / width)):
            basis = (result[3] - result[0], result[0] - result[1])
            direction = basis[axis] / np.linalg.norm(basis[axis])
            result += np.outer(((result - center) @ direction) * (factor - 1), direction)
    else:
        raise ValueError(f'Unknown operation: {kind}')
    if not np.isfinite(result).all() or min(np.linalg.norm(result[a] - result[b]) for a, b in ((0, 3), (0, 1), (0, 4))) <= 1e-6:
        raise ValueError('Invalid resulting cuboid')
    return result


def recipes(seed, frame_id, object_id):
    rng = random.Random(f'{seed}:{frame_id}:{object_id}')
    trans = [{'kind': 'translation', 'axis': a, 'axis_index': i, 'meters': sign * d}
             for i, a in enumerate('xyz') for sign in (-1, 1) for d in (0.1, 0.25, 0.5, 1.0)]
    dims = [{'kind': 'dimension', 'axis': a, 'local_axis': i, 'factor': f}
            for i, a in enumerate(('length', 'width', 'height')) for f in (0.8, 0.9, 0.95, 1.05, 1.1, 1.2)]
    dims.append({'kind': 'swap_width_length'})
    rotations = [{'kind': 'rotation', 'degrees': d} for d in (-45, -30, -20, -10, -5, 5, 10, 20, 30, 45, 90, 180)]
    vertical = [{'kind': 'vertical', 'axis': 'z', 'axis_index': 2, 'meters': d}
                for d in (-0.2, -0.1, -0.05, 0.05, 0.1, 0.2)]
    groups = {'translation': trans, 'dimension': dims, 'rotation': rotations, 'vertical': vertical}
    for kind, specs in groups.items():
        for index, spec in enumerate(specs):
            yield f'{kind}-{index:02d}', kind, [spec]
    combos = (('translation', 'rotation'), ('translation', 'dimension'),
              ('rotation', 'dimension'), ('translation', 'rotation', 'dimension'),
              ('translation', 'dimension', 'vertical'))
    for index, kinds in enumerate(combos):
        yield f'compound-{index:02d}', 'compound', [rng.choice(groups[k]) for k in kinds]


def severity_label(specs):
    labels = []
    for spec in specs:
        kind = spec['kind']
        if 'meters' in spec:
            labels.append(f"{kind} {spec['axis']} {spec['meters']:+g}m")
        elif 'factor' in spec:
            labels.append(f"{spec['axis']} {spec['factor'] - 1:+.0%}")
        elif 'degrees' in spec:
            labels.append(f"yaw {spec['degrees']:+g}deg")
        else:
            labels.append('swap width/length')
    return ' > '.join(labels)


def classify(car):
    if car.truncated > 0:
        return 'truncated'
    if car.occluded == 3:
        return 'occlusion_unknown'
    if car.occluded > 0:
        return 'partially_occluded'
    return 'clean_easy'


def source_path(root, folder, frame_id, suffix):
    direct = root / 'training' / folder / f'{frame_id}.{suffix}'
    if direct.is_file():
        return f'training/{folder}/{frame_id}.{suffix}'
    return f'data_object_{folder}.zip!/training/{folder}/{frame_id}.{suffix}'


def projection_status(vertices, matrix, p2):
    try:
        pixels = project_points(apply_matrix(vertices, matrix), p2)
        return {'valid': True, 'reason': None, 'vertices_uv': pixels.tolist()}
    except ProjectionError as exc:
        return {'valid': False, 'reason': str(exc), 'vertices_uv': None}


def preview(path, frame, car, clean, corrupt, matrix, p2, points, sample_id, kind, severity):
    image = frame.image.copy()
    a, b, c, d = map(int, car.bbox_2d)
    cv2.rectangle(image, (a, b), (c, d), (0, 255, 0), 2)
    for vertices, color in ((clean, (255, 0, 0)), (corrupt, (0, 0, 255))):
        status = projection_status(vertices, matrix, p2)
        if status['valid']:
            uv = np.rint(status['vertices_uv']).astype(int)
            for u, v in EDGES:
                cv2.line(image, tuple(uv[u]), tuple(uv[v]), color, 1)
    title = f'{sample_id} {kind} {severity}'
    cv2.putText(image, title, (12, 25), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 2)
    # Bird's-eye LiDAR audit, cropped around the genuine scan near this cuboid.
    center = clean.mean(axis=0)
    near = points[(np.abs(points[:, :2] - center[:2]) < 10).all(axis=1)]
    canvas = np.zeros((500, 500, 3), np.uint8)
    xy = np.rint((near[:, :2] - center[:2]) * 22 + 250).astype(int)
    valid = ((xy >= 0) & (xy < 500)).all(axis=1)
    canvas[499 - xy[valid, 1], xy[valid, 0]] = (110, 110, 110)
    for vertices, color in ((clean, (255, 0, 0)), (corrupt, (0, 0, 255))):
        xy = np.rint((vertices[:4, :2] - center[:2]) * 22 + 250).astype(int)
        xy[:, 1] = 499 - xy[:, 1]
        cv2.polylines(canvas, [xy], True, color, 2)
    panel = np.zeros((500, 1000, 3), np.uint8)
    scale = min(1000 / image.shape[1], 500 / image.shape[0])
    camera_view = cv2.resize(image, None, fx=scale, fy=scale)
    offset = (500 - camera_view.shape[0]) // 2
    panel[offset:offset + camera_view.shape[0], :camera_view.shape[1]] = camera_view
    if not cv2.imwrite(str(path), np.hstack((panel, canvas))):
        raise OSError(f'Cannot write preview {path}')


def source_anchor(root, frame, car, camera, clean, matrix, p2, lidar_path, split):
    frame_id = frame.frame_id
    height, width = frame.image.shape[:2]
    quality = classify(car)
    common = {'schema_version': SCHEMA, 'source': {'dataset': 'KITTI_Object',
        'frame_id': frame_id, 'object_id': car.object_id, 'label_line_index': car.object_id,
        'image_path': source_path(root, 'image_2', frame_id, 'png'),
        'lidar_path': lidar_path, 'calibration_path': source_path(root, 'calib', frame_id, 'txt'),
        'label_path': source_path(root, 'label_2', frame_id, 'txt')},
        'coordinate_frame': 'VELODYNE', 'unit': 'meter',
        'reference_2d': {'bbox_xyxy': list(car.bbox_2d), 'width': width, 'height': height},
        'quality': {'truncated': car.truncated, 'occluded': car.occluded, 'group': quality},
        'kitti_label': {'dimensions_hwl': list(car.dimensions), 'location_camera_bottom_xyz': list(car.location),
                        'rotation_y': car.rotation_y, 'alpha': float(frame.labels.splitlines()[car.object_id-1].split()[3])},
        'camera_cuboid': {'vertices_xyz': camera.tolist()}, 'clean_cuboid': {'vertices_xyz': clean.tolist()},
        'split': split}
    return {**common, 'sample_id': f'{frame_id}-K{car.object_id}-clean',
              'corrupted_cuboid': {'vertices_xyz': clean.tolist()}, 'is_corrupted': False,
              'corruption': None, 'projection': projection_status(clean, matrix, p2)}


def variant(anchor, clean, matrix, p2, recipe_id, kind, specs, seed):
    bad = clean.copy()
    for spec in specs:
        bad = operation(bad, spec)
    sample_id = anchor['sample_id'].removesuffix('clean') + recipe_id
    projection = projection_status(bad, matrix, p2)
    return {**anchor, 'sample_id': sample_id, 'corrupted_cuboid': {'vertices_xyz': bad.tolist()},
              'is_corrupted': True, 'corruption': {'type': kind, 'seed': seed, 'operations': specs},
              'projection': projection}


def generate(root, out, frames, seed, preview_limit):
    if out.exists() and any(out.iterdir()):
        raise ValueError('Output is nonempty; use a new directory to protect reviewed results')
    if frames <= 0 or preview_limit < 0:
        raise ValueError('frames must be positive and previews nonnegative')
    lidar_ids = {p.stem for p in (root / 'training/velodyne').glob('*.bin')}
    if (root / 'data_object_velodyne.zip').is_file():
        with ZipFile(root / 'data_object_velodyne.zip') as source:
            lidar_ids.update(Path(name).stem for name in source.namelist()
                            if re.fullmatch(r'training/velodyne/[0-9]{6}\.bin', name))
    ids = [fid for fid in training_ids(root) if fid in lidar_ids]
    if not ids:
        raise ValueError('No frames have image, labels, calibration and genuine LiDAR')
    selected = random.Random(seed).sample(ids, min(frames, len(ids)))
    splits = dict(zip(selected, (['train'] * round(len(selected) * .6) +
                                  ['validation'] * round(len(selected) * .2) +
                                  ['test'] * (len(selected) - round(len(selected) * .6) - round(len(selected) * .2)))))
    for name in ('clean', 'corrupted', 'previews'):
        (out / name).mkdir(parents=True, exist_ok=True)
    counts, qualities, severities = Counter(), Counter(), Counter()
    samples = objects = invalid = previews = 0
    max_m = max_px = 0.0
    with (out / 'samples.jsonl').open('x', encoding='utf-8') as stream:
        for frame_id in selected:
            frame = load_frame(root, frame_id)
            raw, lidar_path = lidar_bytes(root, frame_id)
            points = scan_points(raw)[:, :3]
            matrix = transform(frame.calibration)
            inverse = np.linalg.inv(matrix)
            p2 = parse_p2(frame.calibration)
            height, width = frame.image.shape[:2]
            for car in parse_cars(frame.labels):
                left, top, right, bottom = car.bbox_2d
                if not np.isfinite(car.bbox_2d).all() or left >= right or top >= bottom:
                    raise ValueError(f'Invalid source bbox: {frame_id}/K{car.object_id}')
                camera = geometry(car)
                clean = apply_matrix(camera, inverse)
                restored = apply_matrix(clean, matrix)
                max_m = max(max_m, float(np.max(np.abs(restored - camera))))
                try:
                    max_px = max(max_px, float(np.max(np.abs(project_points(camera, p2) - project_points(restored, p2)))))
                except ProjectionError:
                    pass
                if max_m > TOLERANCE_M or max_px > TOLERANCE_PX:
                    raise ValueError(f'Round-trip failed: {frame_id}/K{car.object_id}')
                objects += 1
                quality = classify(car)
                qualities[quality] += 1
                anchor = source_anchor(root, frame, car, camera, clean, matrix, p2, lidar_path, splits[frame_id])
                (out / 'clean' / f"{anchor['sample_id']}.json").write_text(json.dumps(anchor, allow_nan=False), encoding='utf-8')
                stream.write(json.dumps(anchor, allow_nan=False) + '\n')
                samples += 1
                invalid += not anchor['projection']['valid']
                for recipe_id, kind, specs in recipes(seed, frame_id, car.object_id):
                    sample = variant(anchor, clean, matrix, p2, recipe_id, kind, specs, seed)
                    sample_id = sample['sample_id']
                    bad = np.asarray(sample['corrupted_cuboid']['vertices_xyz'])
                    projection = sample['projection']
                    (out / 'corrupted' / f'{sample_id}.json').write_text(json.dumps(sample, allow_nan=False), encoding='utf-8')
                    stream.write(json.dumps(sample, allow_nan=False) + '\n')
                    samples += 1
                    counts[kind] += 1
                    severities[severity_label(specs)] += 1
                    invalid += not projection['valid']
                    if previews < preview_limit and recipe_id in (
                            'translation-00', 'dimension-00', 'rotation-00',
                            'rotation-11', 'vertical-00', 'compound-00'):
                        preview(out / 'previews' / f'{sample_id}.png', frame, car, clean, bad,
                                matrix, p2, points, sample_id, kind, severity_label(specs))
                        previews += 1
    report = {'frames': len(selected), 'objects': objects, 'clean_samples': objects,
              'corrupted_samples': samples - objects, 'by_error_type': counts,
              'by_severity': severities, 'by_quality': qualities, 'invalid_projection': invalid,
              'max_roundtrip_m': max_m, 'max_roundtrip_px': max_px, 'previews': previews}
    (out / 'dataset_statistics.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    manifest = {'schema_version': SCHEMA, 'dataset_root': str(root.resolve()), 'seed': seed,
                'frames': selected, 'splits': splits, 'source_policy': 'original KITTI files, never copied or modified'}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    validate(out)
    return report


def frame_records(root, fid, split, seed):
    frame = load_frame(root, fid)
    raw, lidar_path = lidar_bytes(root, fid)
    scan_points(raw)
    matrix = transform(frame.calibration)
    p2 = parse_p2(frame.calibration)
    for car in parse_cars(frame.labels):
        camera = geometry(car)
        clean = apply_matrix(camera, np.linalg.inv(matrix))
        anchor = source_anchor(root, frame, car, camera, clean, matrix, p2, lidar_path, split)
        yield anchor
        for code, kind, specs in recipes(seed, fid, car.object_id):
            yield variant(anchor, clean, matrix, p2, code, kind, specs, seed)


def validate(out):
    manifest = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    frames, splits = manifest['frames'], manifest['splits']
    if (not frames or manifest['schema_version'] != SCHEMA or len(frames) != len(set(frames))
            or set(frames) != set(splits) or set(splits.values()) - {'train', 'validation', 'test'}):
        raise ValueError('Invalid frame split manifest')
    counts = Counter()
    occupied = set()
    invalid = 0
    with (out / 'samples.jsonl').open(encoding='utf-8') as stream:
        for fid in frames:
            for expected in frame_records(Path(manifest['dataset_root']), fid, splits[fid], manifest['seed']):
                sid = expected['sample_id']
                family = 'corrupted' if expected['is_corrupted'] else 'clean'
                line = stream.readline()
                if not line or json.loads(line) != expected:
                    raise ValueError(f'Missing or inconsistent JSONL record: {sid}')
                saved = out / family / f'{sid}.json'
                if json.loads(saved.read_text(encoding='utf-8')) != expected:
                    raise ValueError(f'Shard differs from KITTI source and seeded recipe: {sid}')
                occupied.add(fid)
                counts[family] += 1
                invalid += not expected['projection']['valid']
        if stream.readline():
            raise ValueError('Unexpected extra JSONL rows')
    for family in ('clean', 'corrupted'):
        if len(list((out / family).glob('*.json'))) != counts[family]:
            raise ValueError(f'Unexpected {family} shard count')
    stats = json.loads((out / 'dataset_statistics.json').read_text(encoding='utf-8'))
    if (stats['clean_samples'], stats['corrupted_samples'], stats['invalid_projection']) != (
            counts['clean'], counts['corrupted'], invalid):
        raise ValueError('Statistics differ from replay')
    report = {'valid': True, 'samples': sum(counts.values()), 'selected_frames': len(frames),
              'frames_with_cars': len(occupied), 'counts': counts, 'invalid_projection': invalid,
              'source_and_shard_replay': True, 'frame_split_leakage': 0, 'schema_version': SCHEMA}
    (out / 'validation_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


def reproduce(out, sample_id):
    match = re.fullmatch(r'([0-9]{6})-K[1-9][0-9]*-(?:clean|(?:translation|vertical|dimension|rotation|compound)-[0-9]{2})', sample_id)
    if not match:
        raise ValueError('Invalid sample ID')
    manifest = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    fid = match[1]
    for record in frame_records(Path(manifest['dataset_root']), fid, manifest['splits'][fid], manifest['seed']):
        if record['sample_id'] == sample_id:
            return record
    raise ValueError(f'No such sample: {sample_id}')


def render_sample(out, sample_id):
    sample = reproduce(out, sample_id)
    root = Path(json.loads((out / 'manifest.json').read_text(encoding='utf-8'))['dataset_root'])
    frame_id = sample['source']['frame_id']
    frame = load_frame(root, frame_id)
    car = next(car for car in parse_cars(frame.labels) if car.object_id == sample['source']['object_id'])
    clean = np.asarray(sample['clean_cuboid']['vertices_xyz'])
    bad = np.asarray(sample['corrupted_cuboid']['vertices_xyz'])
    points = scan_points(lidar_bytes(root, frame_id)[0])[:, :3]
    target = out / 'previews' / f'{sample_id}.png'
    if target.exists():
        raise ValueError(f'Preview already exists: {target}')
    preview(target, frame, car, clean, bad, transform(frame.calibration), parse_p2(frame.calibration),
            points, sample_id, sample['corruption']['type'] if sample['corruption'] else 'clean',
            severity_label(sample['corruption']['operations']) if sample['corruption'] else 'reference')
    return {'preview': str(target)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    gen = sub.add_parser('generate')
    gen.add_argument('--dataset', type=Path, required=True)
    gen.add_argument('--out', type=Path, default=Path('outputs/synthetic_kitti_v1_reviewed'))
    gen.add_argument('--frames', type=int, default=40)
    gen.add_argument('--seed', type=int, default=42)
    gen.add_argument('--previews', type=int, default=20)
    val = sub.add_parser('validate')
    val.add_argument('--out', type=Path, default=Path('outputs/synthetic_kitti_v1_reviewed'))
    rep = sub.add_parser('reproduce')
    rep.add_argument('--out', type=Path, default=Path('outputs/synthetic_kitti_v1_reviewed'))
    rep.add_argument('--sample-id', required=True)
    image = sub.add_parser('preview')
    image.add_argument('--out', type=Path, default=Path('outputs/synthetic_kitti_v1_reviewed'))
    image.add_argument('--sample-id', required=True)
    args = parser.parse_args()
    if args.command == 'generate':
        result = generate(args.dataset, args.out, args.frames, args.seed, args.previews)
    elif args.command == 'validate':
        result = validate(args.out)
    elif args.command == 'preview':
        result = render_sample(args.out, args.sample_id)
    else:
        result = reproduce(args.out, args.sample_id)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
