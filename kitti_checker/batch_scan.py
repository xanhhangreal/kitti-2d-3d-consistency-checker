"""Scan paired KITTI labels and export flagged images for a separate CVAT QC task."""

import csv
from dataclasses import dataclass
import json
from pathlib import Path
from shutil import rmtree
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import cv2

from .dataset import load_frame
from .labels import parse_cars, parse_p2
from .projection import EDGES
from .scoring import classify, clip_box, measure


FLAG_TAG = "QC_2D3D_FLAG"
BBOX_LABEL = "QC_BBOX_2D"
ENVELOPE_LABEL = "QC_PROJECTED_3D"
WIREFRAME_LABEL = "QC_CUBOID_WIREFRAME"


@dataclass(frozen=True)
class Alert:
    frame_id: str
    object_id: int
    group_id: int
    iou: float
    edge_error: float | None
    reason: str


def _write_alert_queue(stage: Path, alerts: list[Alert], threshold: float,
                       images: dict[str, ET.Element]) -> None:
    ranked = sorted(alerts, key=lambda alert: (alert.iou, alert.frame_id, alert.object_id))
    image_names: dict[str, tuple[int, str]] = {}
    by_group: dict[int, tuple[int, Alert]] = {}
    digits = max(6, len(str(len(ranked))))
    with (stage / "alerts.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("priority_rank", "frame_id", "object_id", "iou", "threshold", "mean_edge_error_px",
                         "status", "reason", "cvat_image", "cvat_group_id"))
        for rank, alert in enumerate(ranked, 1):
            _, name = image_names.setdefault(alert.frame_id, (rank, f"{rank:0{digits}d}_{alert.frame_id}.png"))
            by_group[alert.group_id] = (rank, alert)
            writer.writerow((rank, alert.frame_id, alert.object_id, alert.iou, threshold, alert.edge_error,
                             "FLAG", alert.reason, name, alert.group_id))
    if not ranked:
        return

    xml = ET.Element("annotations")
    ET.SubElement(xml, "version").text = "1.1"
    with ZipFile(stage / "cvat-images.zip", "w") as archive:
        for image_id, (frame_id, (first_rank, name)) in enumerate(image_names.items()):
            png = stage / "images" / f"{frame_id}.png"
            archive.write(png, name)
            png.unlink()
            image = images[frame_id]
            image.set("id", str(image_id))
            image.set("name", name)
            tag = ET.Element("tag", label=FLAG_TAG, source="auto")
            image.insert(0, tag)
            ET.SubElement(tag, "attribute", name="priority_rank").text = str(first_rank)
            for box in image.findall(f"box[@label='{BBOX_LABEL}']"):
                rank, alert = by_group[int(box.attrib["group_id"])]
                for key, value in (("priority_rank", rank), ("object_id", alert.object_id), ("iou", alert.iou)):
                    ET.SubElement(box, "attribute", name=key).text = str(value)
            xml.append(image)
    (stage / "images").rmdir()
    ET.indent(xml)
    ET.ElementTree(xml).write(stage / "cvat-annotations.xml", encoding="utf-8", xml_declaration=True)
    labels = [
        {"name": name, "type": kind, "color": color, "attributes": [
            # CVAT's Raw label editor requires a non-empty values array even for text.
            {"name": key, "mutable": False, "input_type": "text", "default_value": "", "values": [""]}
            for key in attributes
        ]}
        for name, kind, color, attributes in (
            (FLAG_TAG, "tag", "#ff4d4f", ("priority_rank",)),
            (BBOX_LABEL, "rectangle", "#00a65a", ("priority_rank", "object_id", "iou")),
            (ENVELOPE_LABEL, "rectangle", "#f08c00", ()),
            (WIREFRAME_LABEL, "polyline", "#36a3ff", ()),
        )
    ]
    (stage / "cvat-labels.json").write_text(json.dumps(labels, indent=2) + "\n", encoding="utf-8")


def scan_batch(root: Path, output: Path, frame_ids: list[str], threshold: float) -> dict[str, int]:
    if not 0 <= threshold <= 1:
        raise ValueError("IoU threshold must be in [0, 1]")
    if not frame_ids or len(frame_ids) != len(set(frame_ids)):
        raise ValueError("Provide at least one frame and no duplicate frame IDs")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Scan output already exists: {output}; choose another --out")
    output.parent.mkdir(parents=True, exist_ok=True)

    counts = dict.fromkeys(("flag", "review", "pass", "no_car"), 0)
    alerts: list[Alert] = []
    images: dict[str, ET.Element] = {}
    # A sibling created with normal directory permissions inherits the destination
    # parent's ACL. Renaming on Windows would keep a TemporaryDirectory's private ACL.
    stage = output.parent.resolve() / f".scan-{uuid4().hex}"
    stage.mkdir()
    try:
        with (stage.joinpath("frames.csv").open("w", encoding="utf-8-sig", newline="") as frame_file,
              stage.joinpath("objects.csv").open("w", encoding="utf-8-sig", newline="") as object_file):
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
                image = ET.Element("image", width=str(width), height=str(height))
                for car in cars:
                    result = measure(car, p2, width, height)
                    status, reason = classify(car, result, threshold)
                    object_counts[status] += 1
                    cvat_group = None
                    if status == "FLAG":
                        assert result.iou is not None and result.projected_box is not None and result.corners is not None
                        cvat_group = len(alerts) + 1
                        alerts.append(Alert(frame_id, car.object_id, cvat_group, result.iou,
                                            result.mean_edge_error_px, reason))
                        flagged.append(str(car.object_id))
                        common = {"source": "auto", "occluded": "0", "group_id": str(cvat_group), "z_order": "0"}
                        for label, box in ((BBOX_LABEL, car.bbox_2d), (ENVELOPE_LABEL, result.projected_box)):
                            coordinates = dict(zip(("xtl", "ytl", "xbr", "ybr"), map(str, clip_box(box, width, height))))
                            ET.SubElement(image, "box", label=label, **coordinates, **common)
                        for start, end in EDGES:
                            points = ";".join(f"{x},{y}" for x, y in result.corners[[start, end]])
                            ET.SubElement(image, "polyline", label=WIREFRAME_LABEL, points=points, **common)
                    objects.writerow((frame_id, name, car.object_id, result.iou,
                                      result.mean_edge_error_px, status, reason, cvat_group))

                frame_status = next((key for key in object_counts if object_counts[key]), "NO_CAR")
                frames.writerow((frame_id, name, frame_status, len(cars), *object_counts.values(),
                                 ";".join(flagged)))
                counts[frame_status.lower()] += 1
                if not flagged:
                    continue

                encoded, png = cv2.imencode(".png", frame.image)
                if not encoded:
                    raise ValueError(f"Cannot encode CVAT image: {name}")
                (stage / "images").mkdir(exist_ok=True)
                (stage / "images" / name).write_bytes(png.tobytes())
                images[frame_id] = image

        _write_alert_queue(stage, alerts, threshold, images)
        report = {"threshold": threshold, "threshold_kind": "operational", "frames": len(frame_ids),
                  "frame_counts": counts, "flagged_pairs": len(alerts)}
        (stage / "scan.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if output.exists() or output.is_symlink():
            raise FileExistsError(f"Scan output already exists: {output}; choose another --out")
        stage.rename(output)
    finally:
        if stage.exists():
            rmtree(stage)
    return counts
