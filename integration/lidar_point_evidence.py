"""Overlay KITTI Velodyne returns for cases exported by lidar_match_audit."""

import argparse
from collections import defaultdict
import csv
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

import cv2
import numpy as np

from kitti_checker.dataset import load_frame
from kitti_checker.labels import calibration_matrix, parse_cars, parse_p2
from kitti_checker.render import ENVELOPE, GT, WIRE, draw_box, write_png
from .lidar_match_audit import CASE_FIELDS
from .lidar_qc import write_csv


def camera_points(scan, calibration):
    if not scan or len(scan) % 16:
        raise ValueError('Expected KITTI Velodyne records (four float32 values each).')
    xyz = np.frombuffer(scan, dtype='<f4').reshape(-1, 4)[:, :3]
    if not np.isfinite(xyz).all():
        raise ValueError('Non-finite Velodyne coordinates.')
    transform = calibration_matrix(calibration, 'Tr_velo_to_cam', (3, 4))
    rect = calibration_matrix(calibration, 'R0_rect', (3, 3))
    return (xyz @ transform[:, :3].T + transform[:, 3]) @ rect.T


def inside_cuboid(points, car):
    # Undo KITTI yaw about camera Y; location is the bottom face center.
    h, w, length = car.dimensions
    if not np.isfinite((*car.location, *car.dimensions, car.rotation_y)).all() or min(car.dimensions) <= 0:
        raise ValueError(f'Invalid KITTI cuboid K{car.object_id}.')
    dx, dy, dz = (points - car.location).T
    c, s = np.cos(car.rotation_y), np.sin(car.rotation_y)
    return ((np.abs(c * dx - s * dz) <= length / 2) & (np.abs(s * dx + c * dz) <= w / 2)
            & (dy >= -h) & (dy <= 0))


def visible_pixels(points, p2, width, height):
    projected = points @ p2[:, :3].T + p2[:, 3]
    indices = np.flatnonzero((points[:, 2] > 0.01) & (projected[:, 2] > 0))
    pixels = projected[indices, :2] / projected[indices, 2:3]
    visible = ((pixels >= 0) & (pixels <= (width - 1, height - 1))).all(axis=1)
    return indices[visible], pixels[visible]


def load_cases(path):
    by_frame = defaultdict(list)
    cases, objects = set(), set()
    with path.open(encoding='utf-8-sig', newline='') as source:
        for row in csv.DictReader(source):
            identity = {key: row[key] for key in CASE_FIELDS}
            case, batch, frame, obj = (identity[key] for key in CASE_FIELDS)
            if not (batch in ('A', 'B', 'C') and re.fullmatch(r'[0-9]{6}', frame)
                    and re.fullmatch(r'K[1-9][0-9]*', obj)
                    and re.fullmatch(fr'{batch}-{frame}-[0-9]+', case)):
                raise ValueError(f'Invalid audit identity: {identity}')
            if case in cases or (frame, obj) in objects:
                raise ValueError(f'Duplicate audit case or KITTI object: {identity}')
            cases.add(case)
            objects.add((frame, obj))
            by_frame[frame].append(identity)
    if not by_frame:
        raise ValueError('No audited boxes in input CSV.')
    return by_frame


def export_evidence(audit, dataset, output):
    if output.exists():
        raise ValueError('Choose a new output directory.')
    targets = load_cases(audit)
    rows = []
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder, ZipFile(dataset / 'data_object_velodyne.zip') as scans:
        staged = Path(folder) / 'evidence'
        (staged / 'images').mkdir(parents=True)
        for frame_id, cases in targets.items():
            frame = load_frame(dataset, frame_id)
            cars = {f'K{car.object_id}': car for car in parse_cars(frame.labels)}
            scan = scans.read(f'training/velodyne/{frame_id}.bin')
            points = camera_points(scan, frame.calibration)
            height, width = frame.image.shape[:2]
            indices, pixels = visible_pixels(points, parse_p2(frame.calibration), width, height)
            for case in cases:
                car = cars[case['object_id']]
                box = car.bbox_2d
                in_box = ((pixels >= box[:2]) & (pixels <= box[2:])).all(axis=1)
                in_3d = inside_cuboid(points, car)
                on_screen = in_3d[indices]
                image = frame.image.copy()
                draw_box(image, box, GT, thickness=2)
                for mask, color in ((in_box & ~on_screen, ENVELOPE), (on_screen, WIRE)):
                    for point in np.rint(pixels[mask]).astype(int):
                        cv2.circle(image, tuple(point), 1, color, -1)
                caption = f"{case['case_id']} / {case['object_id']} | blue: in KITTI 3D; orange: in 2D only"
                cv2.rectangle(image, (0, 0), (min(width, 690), 24), (15, 15, 15), cv2.FILLED)
                cv2.putText(image, caption, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.48, GT, 1, cv2.LINE_AA)
                path = f"images/{case['case_id']}.png"
                write_png(staged / path, image)
                rows.append({**case, 'points_in_bbox_2d': int(in_box.sum()),
                             'points_in_kitti_3d': int(in_3d.sum()),
                             'points_in_both': int((on_screen & in_box).sum()), 'image': path})
        write_csv(staged / 'point-evidence.csv', tuple(rows[0]), rows)
        staged.rename(output)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', required=True, type=Path, help='unpaired-audit.csv from match audit')
    parser.add_argument('--dataset', required=True, type=Path, help='KITTI Object directory with data_object_velodyne.zip')
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        count = export_evidence(args.audit, args.dataset, args.out)
    except (OSError, KeyError, ValueError, BadZipFile) as exc:
        parser.error(str(exc))
    print(f'Exported point evidence for {count} boxes: {args.out}')


if __name__ == '__main__':
    main()
