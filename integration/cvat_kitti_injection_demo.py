"""Inject controlled label errors into an actual KITTI Object frame for CVAT.

The camera PNG and calibration bytes are copied unchanged. Only one Car line
is modified per case. Generated media remain local because KITTI data are not
included in this repository.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from hashlib import sha256
from html import escape
import json
import math
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np

from kitti_checker.dataset import ARCHIVES, load_frame
from kitti_checker.labels import Car, parse_cars, parse_p2
from kitti_checker.projection import project_car
from kitti_checker.scoring import classify, measure


INJECTIONS = (
    ('clean', 0.),
    ('shift_x_m', 1.),
    ('shift_x_m', 2.),
    ('shift_depth_m', 4.),
    ('yaw_rad', .6),
    ('yaw_half_turn_rad', math.pi),
    ('shift_bbox_x_px', 60.),
)


def source_bytes(dataset: Path, folder: str, filename: str) -> bytes:
    member = f'training/{folder}/{filename}'
    extracted = dataset / member
    if extracted.is_file():
        return extracted.read_bytes()
    archive = dataset / ARCHIVES[folder]
    with ZipFile(archive) as source:
        return source.read(member)


def inject(car: Car, kind: str, amount: float) -> Car:
    x, y, z = car.location
    if kind == 'clean':
        return car
    if kind == 'shift_x_m':
        return replace(car, location=(x + amount, y, z))
    if kind == 'shift_depth_m':
        return replace(car, location=(x, y, z + amount))
    if kind in ('yaw_rad', 'yaw_half_turn_rad'):
        return replace(car, rotation_y=car.rotation_y + amount)
    if kind == 'shift_bbox_x_px':
        return replace(car, bbox_2d=tuple(edge + amount if index % 2 == 0 else edge
                                          for index, edge in enumerate(car.bbox_2d)))
    raise ValueError(f'Unknown injection: {kind}')


def patched_label(original: str, object_id: int, reference: Car, car: Car) -> str:
    lines = original.splitlines(keepends=True)
    if object_id < 1 or object_id > len(lines):
        raise ValueError('Car line is outside original label')
    old = lines[object_id - 1]
    fields = old.split()
    if len(fields) != 15 or fields[0] != 'Car':
        raise ValueError('Selected object is not a KITTI Car line')
    changes = list(zip(range(4, 8), reference.bbox_2d, car.bbox_2d))
    changes.extend(zip(range(11, 14), reference.location, car.location))
    changes.append((14, reference.rotation_y, car.rotation_y))
    for index, before, after in changes:
        if after != before:
            fields[index] = f'{after:.9f}'
    ending = '\r\n' if old.endswith('\r\n') else '\n' if old.endswith('\n') else ''
    lines[object_id - 1] = ' '.join(fields) + ending
    return ''.join(lines)


def render_html(report: dict, width: int, height: int) -> str:
    cards = []
    for row in report['cases']:
        box = row['bbox_2d']
        projected = row['projected_bbox']
        def rectangle(values: list[float], color: str) -> str:
            left, top, right, bottom = values
            return (f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" '
                    f'fill="none" stroke="{color}" stroke-width="3"/>')
        cards.append(f'''<article><div class="image"><img src="camera.png" alt="KITTI frame {escape(row['source_frame'])}">
<svg viewBox="0 0 {width} {height}">{rectangle(box, '#38e09b')}{rectangle(projected, '#39bfff')}</svg></div>
<div class="body"><strong>{escape(row['demo_frame'])} / K{row['object_id']}</strong>
<span class="tag {escape(row['status'])}">{escape(row['status'])}</span>
<p>{escape(row['injection'])} · IoU <b>{row['consistency_score']:.3f}</b> · lệch biên <b>{row['mean_edge_error_px']:.1f} px</b></p></div></article>''')
    detected = report['detected_cases']
    injected = report['injected_cases']
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>M44 · KITTI Object real-image injection demo</title><style>
body{{font:16px system-ui,sans-serif;background:#101b28;color:#f1f6fa;margin:0}}
main{{max-width:1260px;margin:auto;padding:32px 20px}}h1{{margin:0 0 10px}}
.muted{{color:#adbfce;line-height:1.5}}.metrics,.grid{{display:grid;gap:15px;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));margin:24px 0}}
.metrics div,article{{background:#203244;border:1px solid #395269;border-radius:14px;overflow:hidden}}
.metrics div{{padding:18px}}.metrics b{{display:block;color:#8ee0ff;font-size:1.65rem;margin-top:8px}}
.image{{position:relative}}img,svg{{display:block;width:100%}}svg{{position:absolute;inset:0;height:100%}}
.body{{padding:15px}}.tag{{float:right;color:#83d7a3;font-weight:700}}.tag.FLAG{{color:#ff9c83}}
</style><main><h1>M44 · KITTI Object thật, lỗi nhãn tạo có kiểm soát</h1>
<p class="muted">Ảnh camera gốc và calibration từ KITTI Object frame {escape(report['source_frame'])}; chỉ thay nhãn của K{report['object_id']} trong bản sao. Xanh lá: bbox 2D; xanh dương: hộp bao hình chiếu cuboid.</p>
<section class="metrics"><div>Mismatch recall · baseline không QC<b>0/{injected} · 0%</b></div>
<div>Mismatch recall · pilot IoU &lt; {report['threshold']:.2f}<b>{detected}/{injected} · {report['synthetic_mismatch_recall']:.0%}</b></div>
<div>Reprojection error so với nhãn sạch · trước khôi phục<b>{report['mean_injected_vertex_reprojection_error_px']:.1f} px</b></div>
<div>Reprojection error so với nhãn sạch · sau khôi phục oracle<b>0.0 px</b></div></section>
<p class="muted">Đây là lỗi <b>nhân tạo trên ảnh và nhãn KITTI thật</b>, không phải mismatch thật được xác nhận. Mốc tám đỉnh là hình chiếu của nhãn KITTI sạch, không phải điểm ảnh đánh dấu độc lập. Khôi phục oracle không phải tính năng tự sửa; PASS chỉ có nghĩa là đạt ngưỡng IoU.</p>
<section class="grid">{''.join(cards)}</section></main></html>'''


def generate(dataset: Path, output: Path, frame_id: str = '000008', object_id: int = 6,
             threshold: float = .85) -> dict:
    if not 0 <= threshold <= 1:
        raise ValueError('IoU threshold must be in [0, 1]')
    frame = load_frame(dataset, frame_id)
    image_bytes = source_bytes(dataset, 'image_2', f'{frame_id}.png')
    label_bytes = source_bytes(dataset, 'label_2', f'{frame_id}.txt')
    calib_bytes = source_bytes(dataset, 'calib', f'{frame_id}.txt')
    if label_bytes.decode('utf-8') != frame.labels or calib_bytes.decode('utf-8') != frame.calibration:
        raise ValueError('Dataset sources changed while reading')
    cars = {car.object_id: car for car in parse_cars(frame.labels)}
    if object_id not in cars:
        raise ValueError(f'K{object_id} is not a Car in frame {frame_id}')
    car = cars[object_id]
    p2 = parse_p2(frame.calibration)
    height, width = frame.image.shape[:2]
    clean = measure(car, p2, width, height)
    if car.occluded or car.truncated or clean.iou is None or clean.iou < threshold:
        raise ValueError('Source Car must be visible and pass the selected threshold')
    oracle = project_car(car, p2)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'camera.png').write_bytes(image_bytes)
    rows = []
    with ZipFile(output / 'task-images.zip', 'w', ZIP_DEFLATED) as images, \
         ZipFile(output / 'kitti-source.zip', 'w', ZIP_DEFLATED) as labels:
        for index, (kind, amount) in enumerate(INJECTIONS):
            demo_frame = frame_id if index == 0 else f'9{index-1}{frame_id[-4:]}'
            candidate = inject(car, kind, amount)
            result = measure(candidate, p2, width, height)
            status, reason = classify(candidate, result, threshold)
            images.writestr(f'{demo_frame}.png', image_bytes)
            changed_label = label_bytes if index == 0 else patched_label(frame.labels, object_id, car, candidate).encode('utf-8')
            labels.writestr(f'training/label_2/{demo_frame}.txt', changed_label)
            labels.writestr(f'training/calib/{demo_frame}.txt', calib_bytes)
            rows.append({'demo_frame': demo_frame, 'source_frame': frame_id, 'object_id': object_id,
                         'injection': f'{kind}={amount:g}', 'known_injected_mismatch': index > 0,
                         'status': status, 'reason': reason, 'consistency_score': result.iou,
                         'mean_edge_error_px': result.mean_edge_error_px,
                         'bbox_2d': list(candidate.bbox_2d), 'projected_bbox': list(result.projected_box or []),
                         'reference_relative_reprojection_error_px': float(np.linalg.norm(project_car(candidate, p2) - oracle, axis=1).mean())})
    injected = rows[1:]
    detected = sum(row['status'] == 'FLAG' for row in injected)
    report = {'scope': 'controlled_label_injection_on_real_KITTI_image', 'source_frame': frame_id,
              'object_id': object_id, 'threshold': threshold,
              'source_sha256': {'image_2': sha256(image_bytes).hexdigest(),
                                'label_2': sha256(label_bytes).hexdigest(), 'calib': sha256(calib_bytes).hexdigest()},
              'baseline': 'no automated QC', 'baseline_mismatch_recall': 0.,
              'pilot': 'IoU threshold on injected KITTI label copies',
              'injected_cases': len(injected), 'detected_cases': detected,
              'synthetic_mismatch_recall': detected / len(injected),
              'mean_injected_vertex_reprojection_error_px': sum(row['reference_relative_reprojection_error_px'] for row in injected) / len(injected),
              'post_oracle_restoration_reprojection_error_px': 0.,
              'real_world_mismatch_recall': None, 'independent_vertex_reprojection_error_px': None,
              'cases': rows}
    (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
    (output / 'index.html').write_text(render_html(report, width, height), encoding='utf-8', newline='\n')
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, required=True, help='KITTI Object root with training/ or original ZIP archives')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frame', default='000008')
    parser.add_argument('--object-id', type=int, default=6)
    parser.add_argument('--threshold', type=float, default=.85)
    args = parser.parse_args()
    report = generate(args.dataset, args.out, args.frame, args.object_id, args.threshold)
    print(json.dumps({key: value for key, value in report.items() if key != 'cases'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
