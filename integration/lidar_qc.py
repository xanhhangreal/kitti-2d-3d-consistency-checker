"""Validate Datumaro 3D exports and replay the pinned CVAT QC engine."""

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
from statistics import median
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile


PIN = '51c9bb3f2936871424f0f24bafeafe4a983afdc5'
ROOT = Path(__file__).resolve().parents[1]
ROW_FIELDS = (
    'case_id', 'batch', 'frame_id', 'cuboid_id', 'object_id', 'suggested_object_id',
    'iou', 'mean_edge_error_px', 'normalized_center_deviation', 'truncated', 'occluded', 'status', 'reason',
)
REVIEW_ID_FIELDS = ROW_FIELDS[:6]
REVIEW_FIELDS = (*REVIEW_ID_FIELDS, 'verdict', 'reason', 'reviewer')


def read_annotations(path, expected):
    with ZipFile(path) as archive:
        payload = json.loads(archive.read('annotations/default.json'))
    categories = payload['categories']['label']['labels']
    items = {}
    for item in payload['items']:
        frame = item['id']
        if not isinstance(frame, str) or not re.fullmatch(r'[0-9]{6}', frame) or frame in items:
            raise ValueError(f'{path.name}: invalid or repeated item ID {frame!r}')
        media = PurePosixPath(item['point_cloud']['path'])
        if media.name != f'{frame}.pcd':
            raise ValueError(f'{path.name}: pointcloud path does not identify frame {frame}')
        items[frame] = item['annotations']
    missing, unexpected = sorted(set(expected) - items.keys()), sorted(items.keys() - set(expected))
    if missing or unexpected:
        raise ValueError(f'{path.name}: frame mismatch (missing {missing}; unexpected {unexpected})')

    grouped = {}
    for frame, annotations in items.items():
        cuboids = []
        ids = set()
        for annotation in annotations:
            if annotation['type'] != 'cuboid_3d':
                continue
            label_id = annotation['label_id']
            if type(label_id) is not int or not 0 <= label_id < len(categories):
                raise ValueError(f'{path.name}: invalid label ID on {frame}')
            if categories[label_id]['name'].casefold() != 'car' or annotation.get('attributes', {}).get('outside'):
                continue
            parts = [annotation[key] for key in ('position', 'rotation', 'scale')]
            if any(len(part) != 3 or any(type(n) not in (int, float) or not math.isfinite(n) for n in part)
                   for part in parts) or min(parts[2]) <= 0:
                raise ValueError(f'{path.name}: invalid cuboid geometry on {frame}')
            cuboid_id = f"D{annotation['id']}"
            if cuboid_id in ids:
                raise ValueError(f'{path.name}: repeated cuboid ID {cuboid_id} on {frame}')
            ids.add(cuboid_id)
            cuboids.append({'id': cuboid_id, 'points': [n for part in parts for n in part]})
        grouped[frame] = cuboids
    if not any(grouped.values()):
        raise ValueError(f'{path.name}: no Car cuboids to evaluate')
    return grouped


def batch_input(demo, batch, annotation):
    directory = demo / 'qc-chu-du-an'
    manifest = directory / ('manifest-C.csv' if batch == 'C' else 'manifest.csv')
    with manifest.open(encoding='utf-8-sig', newline='') as source:
        expected = [row['kitti_frame_id'] for row in csv.DictReader(source) if row['batch'] == batch]
    if not expected or len(set(expected)) != len(expected):
        raise ValueError(f'{manifest.name}: missing or repeated frame IDs for {batch}')
    cuboids = read_annotations(annotation, expected)
    media_path = demo / f'M44-LiDAR-{batch}-{len(expected)}frames.zip'
    ref_path = directory / f'M44-LiDAR-{batch}-KITTI-QC.zip'
    frames, images = [], {}
    with ZipFile(media_path) as media, ZipFile(ref_path) as reference:
        for frame in expected:
            filename = f'{frame}.png'
            image = media.read(f'related_images/{frame}_pcd/{filename}')
            if image[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR':
                raise ValueError(f'{filename}: invalid PNG header')
            width, height = struct.unpack('>II', image[16:24])
            frames.append(dict(batch=batch, frameId=frame, width=width, height=height,
                               cal=reference.read(f'training/calib/{frame}.txt').decode(),
                               labels=reference.read(f'training/label_2/{frame}.txt').decode(),
                               cuboids=cuboids[frame]))
            images[filename] = image
    with annotation.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    return frames, images, {'file': annotation.name, 'sha256': digest}


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as output:
        writer = csv.DictWriter(output, fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def save_results(output, results, images, sources):
    output.mkdir()
    image_dir = output / 'images'
    image_dir.mkdir()
    for filename, image in images.items():
        (image_dir / filename).write_bytes(image)
    rows = [row for frame in results for row in frame['rows']]
    write_csv(output / 'qc-results.csv', ROW_FIELDS, rows)
    matched = [row for row in rows if row['iou'] is not None]
    priority = sorted(matched, key=lambda row: (row['iou'], row['case_id']))
    write_csv(output / 'priority.csv', ROW_FIELDS,
              [row for row in priority if row['status'] != 'Đạt'])
    blind_rows = [{field: row[field] for field in REVIEW_ID_FIELDS} for row in rows]
    write_csv(output / 'review.csv', REVIEW_FIELDS, blind_rows)
    summary = {}
    for batch, source in sources.items():
        frames = [frame for frame in results if frame['batch'] == batch]
        batch_rows = [row for row in rows if row['batch'] == batch]
        batch_scores = [row['iou'] for row in matched if row['batch'] == batch]
        summary[batch] = {
            'input': source, 'frames': len(frames),
            'frames_with_cuboids': sum(bool(frame['projections']) for frame in frames),
            'kitti_cars': sum(len(frame['bboxes']) for frame in frames),
            'submitted_car_cuboids': sum(len(frame['projections']) for frame in frames),
            'paired': len(batch_scores),
            'mean_paired_iou': sum(batch_scores) / len(batch_scores) if batch_scores else None,
            'median_paired_iou': median(batch_scores) if batch_scores else None,
            'statuses': dict(Counter(row['status'] for row in batch_rows)),
        }
    report = {'engine_commit': PIN, 'batches': summary, 'precision': None, 'mismatch_recall': None,
              'independent_corner_reprojection_error_px': None}
    (output / 'summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # Only overlay geometry and IDs are included in the blind viewer, not QC statuses or scores.
    model = [{**{key: frame[key] for key in ('batch', 'frameId', 'width', 'height', 'bboxes', 'projections')},
              'cases': [{field: row[field] for field in REVIEW_ID_FIELDS} for row in frame['rows']]}
             for frame in results]
    template = Path(__file__).with_name('lidar_review.html').read_text(encoding='utf-8')
    fingerprint = hashlib.sha256(json.dumps(model, sort_keys=True).encode()).hexdigest()
    data = json.dumps({'id': fingerprint, 'frames': model, 'csvFields': REVIEW_FIELDS}, ensure_ascii=False)
    data = data.replace('<', '\\u003c')
    (output / 'review.html').write_text(template.replace('/* REVIEW_DATA */', data), encoding='utf-8')
    for batch in sources:
        packet = {'schema_version': 1, 'frames': [frame for frame in model if frame['batch'] == batch]}
        (output / f'cvat-review-{batch}.json').write_text(json.dumps(packet, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=True))


def replay_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--demo', type=Path, default=ROOT / 'outputs/lidar-labeling-demo')
    parser.add_argument('--cvat', type=Path, required=True, help='CVAT checkout pinned in docs/cvat-integration.md')
    parser.add_argument('--batch', choices=('A', 'B', 'C'), action='append', required=True)
    parser.add_argument('--annotations-c', type=Path, help='Override C ZIP with a verified replacement export')
    parser.add_argument('--node', type=Path, help='Local Node executable with TypeScript support (default: Docker)')
    parser.add_argument('--out', type=Path, required=True)
    return parser


def load_batches(demo, batches, annotations_c):
    frames, images, sources = [], {}, {}
    for batch in batches:
        default = demo / f'M44-LiDAR-{batch}-annotations.zip'
        annotation = annotations_c if batch == 'C' and annotations_c else default
        batch_frames, batch_images, sources[batch] = batch_input(demo, batch, annotation)
        if images.keys() & batch_images.keys():
            raise ValueError('Frame IDs overlap between selected batches.')
        frames.extend(batch_frames)
        images.update(batch_images)
    return frames, images, sources


def replay_frames(checkout, frames, work, node):
    checkout = checkout.resolve()
    head = subprocess.check_output(['git', '-C', str(checkout), 'rev-parse', 'HEAD'], text=True).strip()
    core = 'cvat-ui/src/utils/m44-cuboid-qc.ts'
    if (head != PIN or not (checkout / core).is_file() or subprocess.run(
            ['git', '-C', str(checkout), 'diff', '--quiet', 'HEAD', '--', core], check=False).returncode):
        raise ValueError(f'Expected the unmodified CVAT QC module at {PIN}.')
    (work / 'input.json').write_text(json.dumps(frames), encoding='utf-8')
    if node:
        command = [str(node.resolve()), str(ROOT / 'integration/lidar_qc.mjs'), str(checkout),
                   str(work / 'input.json'), str(work / 'results.json')]
    else:
        command = [
            'docker', 'run', '--rm', '--network', 'none',
            '--mount', f'type=bind,source={checkout},target=/cvat,readonly',
            '--mount', f'type=bind,source={ROOT / "integration"},target=/integration,readonly',
            '--mount', f'type=bind,source={work},target=/work',
            'node:lts-slim', 'node', '/integration/lidar_qc.mjs', '/cvat', '/work/input.json', '/work/results.json',
        ]
    subprocess.run(command, check=True)
    return json.loads((work / 'results.json').read_text(encoding='utf-8'))


def main():
    parser = replay_parser(__doc__)
    args = parser.parse_args()
    if args.out.exists() or len(set(args.batch)) != len(args.batch):
        parser.error('Choose a new output directory and list each batch exactly once.')
    try:
        frames, images, sources = load_batches(args.demo, args.batch, args.annotations_c)
        output = args.out.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as folder:
            work = Path(folder)
            results = replay_frames(args.cvat, frames, work, args.node)
            staged = work / 'deliverable'
            save_results(staged, results, images, sources)
            staged.rename(output)
    except (OSError, KeyError, ValueError, BadZipFile, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
