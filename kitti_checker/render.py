import csv
from pathlib import Path

import cv2
import numpy as np

from .dataset import Frame
from .labels import Car
from .projection import EDGES, ProjectionError, project_car


GT = (70, 240, 90)
WIRE = (255, 195, 50)
ENVELOPE = (70, 170, 255)
REVIEW_FIELDS = ("frame_id", "object_id", "verdict", "reason", "reviewer")


def write_png(path: Path, image: np.ndarray) -> None:
    encoded, data = cv2.imencode(".png", image)
    if not encoded:
        raise ValueError(f"Cannot encode PNG: {path}")
    path.write_bytes(data.tobytes())


def _pixel(point) -> tuple[int, int]:
    # Keep off-screen coordinates safe for OpenCV's signed integer input.
    return tuple(int(round(min(max(value, -100_000_000), 100_000_000))) for value in point)


def draw_box(canvas: np.ndarray, box, color, *, thickness: int = 1) -> None:
    if np.isfinite(box).all() and box[0] < box[2] and box[1] < box[3]:
        cv2.rectangle(canvas, _pixel(box[:2]), _pixel(box[2:]), color, thickness)


def draw_wire(canvas: np.ndarray, corners: np.ndarray, color) -> None:
    points = [_pixel(point) for point in corners]
    for start, end in EDGES:
        cv2.line(canvas, points[start], points[end], color, 2)


def draw_id(canvas: np.ndarray, car: Car) -> None:
    if not np.isfinite(car.bbox_2d).all():
        return
    height, width = canvas.shape[:2]
    x = int(np.clip(car.bbox_2d[0], 0, max(0, width - 44)))
    y = int(np.clip(car.bbox_2d[1] - 4, 16, max(16, height - 1)))
    label = f"K{car.object_id}"
    cv2.putText(canvas, label, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0, 255), 3)
    cv2.putText(canvas, label, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255, 255), 1)


def write_blind_review(frame: Frame, cars: list[Car], p2: np.ndarray, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    layers = np.zeros((*frame.image.shape[:2], 4), dtype=np.uint8)
    gt, wire, ids = layers.copy(), layers.copy(), layers
    skipped = []
    for car in cars:
        draw_box(gt, car.bbox_2d, (*GT, 255), thickness=2)
        draw_id(ids, car)
        try:
            draw_wire(wire, project_car(car, p2), (*WIRE, 255))
        except ProjectionError:
            skipped.append(f"K{car.object_id}")
    write_png(output / "image.png", frame.image)
    write_png(output / "bbox.png", gt)
    write_png(output / "wire.png", wire)
    write_png(output / "ids.png", ids)
    note = f"<p>Không có khung dây hợp lệ: {', '.join(skipped)}.</p>" if skipped else ""
    (output / "index.html").write_text(f"""<!doctype html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Duyệt KITTI {frame.frame_id}</title>
<style>
body {{font: 16px system-ui; background: #111827; color: #f9fafb; margin: 2rem auto; padding: 0 1rem; max-width: 1242px}}
label {{display: inline-block; margin: 0 1rem 1rem 0}}
.scene {{position: relative}} .scene img {{display: block; width: 100%}}
.scene img+img {{position: absolute; inset: 0}} .scene img[hidden] {{display: none}}
a {{color: #bae6fd}}
</style>
<h1>Duyệt ảnh KITTI {frame.frame_id}</h1>
<p>Xem ảnh gốc trước, rồi bật từng lớp để kiểm tra hộp bám cùng xe. Ghi kết luận và lý do vào <a href="review.csv">review.csv</a> trước khi xem điểm.</p>
<label><input type="checkbox" data-layer="bbox"> Bbox 2D (xanh lá)</label>
<label><input type="checkbox" data-layer="wire"> Khung dây 3D (xanh lam)</label>
<label><input type="checkbox" data-layer="ids"> Mã xe</label>
<div class="scene">
  <img src="image.png" alt="Ảnh camera trái KITTI">
  <img id="bbox" src="bbox.png" alt="" hidden>
  <img id="wire" src="wire.png" alt="" hidden>
  <img id="ids" src="ids.png" alt="" hidden>
</div>{note}
<script>
for (const toggle of document.querySelectorAll('[data-layer]')) {{
  const sync = () => document.getElementById(toggle.dataset.layer).hidden = !toggle.checked;
  toggle.addEventListener('change', sync);
  sync();
}}
</script></html>
""", encoding="utf-8")
    try:
        with (output / "review.csv").open("x", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(REVIEW_FIELDS)
            writer.writerows((frame.frame_id, car.object_id, "", "", "") for car in cars)
    except FileExistsError:
        pass  # Never replace the user's review when regenerating the layers.
