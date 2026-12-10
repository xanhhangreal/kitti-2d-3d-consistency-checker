"""Generate a self-contained synthetic KITTI Object/CVAT QC demonstration.

The 2D box and eight reference image points are computed from a clean 3D car.
The errors perturb X, depth, yaw, or the 2D box. This portable fixture uses
drawn images; use cvat_kitti_injection_demo for an actual KITTI Object image.
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import replace
from html import escape
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import cv2
import numpy as np

from kitti_checker.labels import Car
from kitti_checker.projection import envelope, project_car
from kitti_checker.scoring import classify, measure


WIDTH, HEIGHT = 1242, 375
P2 = np.array([[700., 0., 621., 0.], [0., 700., 180., 0.], [0., 0., 1., 0.]])
CALIB = 'P2: ' + ' '.join(f'{number:g}' for number in P2.flat) + '\n'
CASES = (("000008", "clean", 0.), ("900008", "shift_x_m", 1.),
         ("910008", "shift_x_m", 2.), ("920008", "shift_depth_m", 4.),
         ("930008", "yaw_rad", .6), ("940008", "shift_bbox_x_px", 60.))


def label(car: Car) -> str:
    values = (0, *car.bbox_2d, *car.dimensions, *car.location, car.rotation_y)
    return f'Car {car.truncated:.6f} {car.occluded:d} ' + ' '.join(f'{value:.6f}' for value in values) + '\n'


def picture(box: tuple[float, ...], frame: str) -> bytes:
    canvas = np.full((HEIGHT, WIDTH, 3), (35, 30, 23), dtype=np.uint8)
    cv2.rectangle(canvas, (0, 0), (WIDTH, 220), (145, 85, 55), -1)
    cv2.rectangle(canvas, (0, 220), (WIDTH, HEIGHT), (55, 65, 70), -1)
    cv2.line(canvas, (0, 220), (WIDTH, 220), (190, 180, 160), 2)
    for x in range(90, WIDTH, 180):
        cv2.line(canvas, (x, 340), (x + 80, 340), (200, 200, 190), 3)
    left, top, right, bottom = (int(round(value)) for value in box)
    cv2.rectangle(canvas, (left, top + 15), (right, bottom - 8), (50, 155, 215), -1)
    cv2.rectangle(canvas, (left + 15, top), (right - 15, top + 28), (60, 170, 225), -1)
    cv2.rectangle(canvas, (left + 22, top + 5), (right - 22, top + 23), (105, 75, 45), -1)
    for x in (left + 22, right - 22):
        cv2.circle(canvas, (x, bottom - 7), 10, (20, 20, 20), -1)
    cv2.putText(canvas, f'M44 synthetic camera / {frame}', (22, 35),
                cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2)
    ok, data = cv2.imencode('.png', canvas)
    if not ok:
        raise RuntimeError('Cannot encode synthetic image')
    return data.tobytes()


def render_html(rows: list[dict], images: dict[str, bytes], report: dict) -> str:
    cards = []
    for row in rows:
        frame = escape(row['frame'])
        status = escape(row['status'])
        image = base64.b64encode(images[row['frame']]).decode('ascii')
        box = row['bbox_2d']
        projected = row['projected_bbox']
        overlay = (f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" preserveAspectRatio="xMidYMid meet">'
                   f'<rect x="{box[0]}" y="{box[1]}" width="{box[2]-box[0]}" height="{box[3]-box[1]}" '
                   'fill="none" stroke="#41e59a" stroke-width="3"/>'
                   f'<rect x="{projected[0]}" y="{projected[1]}" width="{projected[2]-projected[0]}" '
                   f'height="{projected[3]-projected[1]}" fill="none" stroke="#5bc5ff" stroke-width="3"/>'
                   '</svg>')
        cards.append(f'<article><div class="image"><img src="data:image/png;base64,{image}" alt="Synthetic frame {frame}">{overlay}</div>'
                     f'<div class="body"><strong>{frame} / K1</strong><span class="tag {status}">{status}</span>'
                     f'<p>{escape(row["injection"])} · IoU <b>{row["consistency_score"]:.3f}</b> · '
                     f'boundary residual <b>{row["mean_edge_error_px"]:.1f} px</b></p></div></article>')
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>M44 · Synthetic QC pilot</title><style>
body{{font:16px system-ui,sans-serif;background:#111b27;color:#f2f6fb;margin:0}}
main{{max-width:1250px;margin:auto;padding:36px 22px}} h1{{font-size:2.1rem;margin:0 0 8px}}
.muted{{color:#aebecb}} .metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:14px;margin:24px 0}}
.metrics div,article{{background:#202e3d;border:1px solid #3b4e5d;border-radius:15px;overflow:hidden}}
.metrics div{{padding:20px}} .metrics b{{display:block;font-size:1.65rem;color:#84dcff;margin:7px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(350px,1fr));gap:18px}}
.image{{position:relative}} img,svg{{display:block;width:100%}} svg{{position:absolute;inset:0;height:100%}}
.body{{padding:16px}} .tag{{float:right;color:#79deac;font-weight:700}} .tag.FLAG{{color:#ff9b87}} p{{line-height:1.5}}
a{{color:#8de0ff}}
</style><main><h1>M44 · Visualization + consistency score</h1>
<p class="muted"><b>Bản minh họa ảnh vẽ.</b> Để thử cùng các lỗi này trên ảnh và calibration KITTI Object thật, xem <a href="../../docs/cvat-real-kitti-injection.md">hướng dẫn demo KITTI thật</a>; ảnh thật không được đưa vào Git.</p>
<p class="muted">Ca tổng hợp có đáp án biết trước; xanh lá = bbox 2D, xanh dương = bao hình chiếu 3D. Không phải đánh giá trên nhãn thật.</p>
<section class="metrics"><div>Mismatch recall — baseline không QC<b>0/{report['injected_cases']} · 0%</b></div>
<div>Mismatch recall — pilot QC IoU &lt; 0.85<b>{report['synthetic_mismatch_recall']:.0%} · {report['detected_cases']}/{report['injected_cases']}</b></div>
<div>Vertex reprojection error — trước sửa<b>{report['baseline_vertex_reprojection_error_px']:.1f} px</b></div>
<div>Vertex reprojection error — khôi phục oracle<b>0.0 px</b></div></section>
<p class="muted">Reprojection error đo 8 đỉnh so với hình chiếu sạch được giữ làm oracle; chỉ áp dụng fixture này. Lỗi chỉ dịch bbox 2D có reprojection error 3D = 0 dù consistency score giảm; yaw có thể bị IoU bỏ sót. Khôi phục oracle minh họa vòng sửa, không phải tính năng tự sửa của checker. Dữ liệu thật chưa có điểm 2D độc lập nên metric tương ứng = N/A.</p>
<section class="grid">{''.join(cards)}</section></main></html>'''


def generate(output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    seed = Car(1, 0., 0, (0., 0., 1., 1.), (1.6, 1.7, 4.), (0., 1.6, 20.), .1)
    clean_box = envelope(project_car(seed, P2))
    clean = replace(seed, bbox_2d=clean_box)
    oracle = project_car(clean, P2)
    rows, images = [], {}
    with ZipFile(output / 'task-images.zip', 'w', ZIP_DEFLATED) as image_zip, \
         ZipFile(output / 'kitti-source.zip', 'w', ZIP_DEFLATED) as source_zip:
        for frame, kind, value in CASES:
            if kind == 'shift_x_m':
                candidate = replace(clean, location=(value, *clean.location[1:]))
            elif kind == 'shift_depth_m':
                candidate = replace(clean, location=(0., clean.location[1], clean.location[2] + value))
            elif kind == 'yaw_rad':
                candidate = replace(clean, rotation_y=clean.rotation_y + value)
            elif kind == 'shift_bbox_x_px':
                candidate = replace(clean, bbox_2d=tuple(edge + value if i % 2 == 0 else edge
                                                          for i, edge in enumerate(clean_box)))
            else:
                candidate = clean
            measured = measure(candidate, P2, WIDTH, HEIGHT)
            status, reason = classify(candidate, measured, .85)
            images[frame] = picture(clean_box, frame)
            image_zip.writestr(f'{frame}.png', images[frame])
            source_zip.writestr(f'training/label_2/{frame}.txt', label(candidate))
            source_zip.writestr(f'training/calib/{frame}.txt', CALIB)
            rows.append({'frame': frame, 'object_id': 1, 'injection': f'{kind}={value:g}',
                         'ground_truth_mismatch': kind != 'clean',
                         'status': status, 'reason': reason, 'consistency_score': measured.iou,
                         'mean_edge_error_px': measured.mean_edge_error_px, 'bbox_2d': list(clean_box),
                         'projected_bbox': list(measured.projected_box),
                         'vertex_reprojection_error_px': float(np.linalg.norm(project_car(candidate, P2) - oracle, axis=1).mean())})
    injected = [row for row in rows if row['ground_truth_mismatch']]
    detected = sum(row['status'] == 'FLAG' for row in injected)
    report = {'scope': 'synthetic_only', 'threshold': .85, 'baseline': 'no automated QC',
              'pilot': 'IoU flag, manual/oracle restoration illustrated separately',
              'baseline_mismatch_recall': 0., 'injected_cases': len(injected), 'detected_cases': detected,
              'synthetic_mismatch_recall': detected / len(injected),
              'baseline_vertex_reprojection_error_px': sum(row['vertex_reprojection_error_px'] for row in injected) / len(injected),
              'post_oracle_restoration_vertex_reprojection_error_px': 0.,
              'real_data_vertex_reprojection_error_px': None, 'real_data_mismatch_recall': None,
              'cases': rows}
    (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
    (output / 'index.html').write_text(render_html(rows, images, report), encoding='utf-8', newline='\n')
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    report = generate(parser.parse_args().out)
    print(json.dumps({key: value for key, value in report.items() if key != 'cases'}, indent=2))


if __name__ == '__main__':
    main()
