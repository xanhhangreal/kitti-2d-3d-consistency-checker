import csv
from pathlib import Path

from .dataset import Frame
from .labels import Car
from .render import ENVELOPE, GT, WIRE, draw_box, draw_id, draw_wire, write_png
from .scoring import classify, measure


def write_pilot(frame: Frame, cars: list[Car], p2, threshold: float | None, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    overlay = frame.image.copy()
    height, width = overlay.shape[:2]
    with (output / "scores.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("frame_id", "object_id", "iou", "mean_edge_error_px", "status", "reason",
                         "consistency_score", "left_error_px", "top_error_px", "right_error_px",
                         "bottom_error_px", "reprojection_error_px", "threshold"))
        for car in cars:
            result = measure(car, p2, width, height)
            status, reason = classify(car, result, threshold)
            writer.writerow((frame.frame_id, car.object_id, result.iou, result.mean_edge_error_px,
                             status, reason, result.iou, *(result.edge_errors or (None,) * 4),
                             "N/A", threshold))
            draw_box(overlay, car.bbox_2d, GT, thickness=3)
            if result.corners is not None:
                draw_wire(overlay, result.corners, WIRE)
            if result.projected_box is not None:
                draw_box(overlay, result.projected_box, ENVELOPE)
        for car in cars:
            draw_id(overlay, car)
    write_png(output / "overlay.png", overlay)
