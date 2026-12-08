"""Scan paired KITTI labels and export flagged images for a separate CVAT QC task."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import cv2

from .dataset import load_frame
from .labels import parse_cars, parse_p2
from .scoring import classify, clip_box, measure


CVAT_LABELS = (
    ("QC_2D3D_FLAG", "tag", "#ff4d4f"),
    ("QC_BBOX_2D", "rectangle", "#00a65a"),
    ("QC_PROJECTED_3D", "rectangle", "#f08c00"),
)


def scan_batch(root: Path, output: Path, frame_ids: list[str], threshold: float) -> dict[str, int]:
    if not 0 <= threshold <= 1:
        raise ValueError("IoU threshold must be in [0, 1]")
    if not frame_ids or len(frame_ids) != len(set(frame_ids)):
        raise ValueError("Provide at least one frame and no duplicate frame IDs")
    if output.exists():
        raise FileExistsError(f"Scan output already exists: {output}; choose another --out")
    output.parent.mkdir(parents=True, exist_ok=True)

    counts = dict.fromkeys(("flag", "review", "pass", "no_car"), 0)
    group_id = 0
    xml = ET.Element("annotations")
    ET.SubElement(xml, "version").text = "1.1"
    with TemporaryDirectory(prefix=".scan-", dir=output.parent) as temporary:
        stage = Path(temporary) / "result"
        stage.mkdir()
        images = stage / "cvat-images.zip"
        with (stage.joinpath("frames.csv").open("w", encoding="utf-8-sig", newline="") as frame_file,
              stage.joinpath("objects.csv").open("w", encoding="utf-8-sig", newline="") as object_file,
              ZipFile(images, "w") as archive):
            frames = csv.writer(frame_file)
            objects = csv.writer(object_file)
            frames.writerow(("frame_id", "image", "status", "cars", "flagged", "review", "passed", "flagged_object_ids"))
            objects.writerow(("frame_id", "image", "object_id", "iou", "mean_edge_error_px",
                              "status", "reason", "cvat_group_id"))
            for frame_id in sorted(frame_ids):
                try:
                    frame = load_frame(root, frame_id)
                    cars = parse_cars(frame.labels)
                    p2 = parse_p2(frame.calibration)
                except (OSError, ValueError) as exc:
                    raise ValueError(f"Frame {frame_id}: {exc}") from exc
                height, width = frame.image.shape[:2]
                name = f"{frame_id}.png"
                object_counts = dict.fromkeys(("FLAG", "REVIEW", "PASS"), 0)
                flagged = []
                for car in cars:
                    result = measure(car, p2, width, height)
                    status, reason = classify(car, result, threshold)
                    object_counts[status] += 1
                    cvat_group = None
                    if status == "FLAG" and result.projected_box is not None:
                        group_id += 1
                        cvat_group = group_id
                        flagged.append((car.object_id, cvat_group, clip_box(car.bbox_2d, width, height),
                                        clip_box(result.projected_box, width, height)))
                    objects.writerow((frame_id, name, car.object_id, result.iou,
                                      result.mean_edge_error_px, status, reason, cvat_group))

                frame_status = next((key for key in object_counts if object_counts[key]), "NO_CAR")
                frames.writerow((frame_id, name, frame_status, len(cars), *object_counts.values(),
                                 ";".join(str(object_id) for object_id, _, _, _ in flagged)))
                counts[frame_status.lower()] += 1
                if not flagged:
                    continue

                encoded, png = cv2.imencode(".png", frame.image)
                if not encoded:
                    raise ValueError(f"Cannot encode CVAT image: {name}")
                archive.writestr(name, png.tobytes())
                image = ET.SubElement(xml, "image", id=str(counts["flag"] - 1), name=name,
                                      width=str(width), height=str(height))
                ET.SubElement(image, "tag", label=CVAT_LABELS[0][0], source="auto")
                for _, cvat_group, original, projected in flagged:
                    for label, box in zip(CVAT_LABELS[1:], (original, projected)):
                        coordinates = dict(zip(("xtl", "ytl", "xbr", "ybr"), map(str, box)))
                        ET.SubElement(image, "box", label=label[0], source="auto", occluded="0",
                                      z_order="0", group_id=str(cvat_group), **coordinates)

        if counts["flag"]:
            ET.indent(xml)
            ET.ElementTree(xml).write(stage / "cvat-annotations.xml", encoding="utf-8", xml_declaration=True)
            labels = [{"name": name, "type": kind, "color": color, "attributes": []}
                      for name, kind, color in CVAT_LABELS]
            (stage / "cvat-labels.json").write_text(json.dumps(labels, indent=2) + "\n", encoding="utf-8")
        else:
            images.unlink()
        report = {"threshold": threshold, "threshold_kind": "operational", "frames": len(frame_ids),
                  "frame_counts": counts}
        (stage / "scan.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return counts
