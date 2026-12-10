"""Measure 2D–3D consistency along a labeled KITTI Tracking sequence."""

from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
from dataclasses import dataclass
from itertools import groupby
import json
from math import isfinite
from pathlib import Path
from shutil import rmtree
from uuid import uuid4

import numpy as np

from .dataset import decode_png
from .labels import Car, parse_p2
from .projection import EDGES
from .scoring import clip_box, eligible, measure
from .tracking_dataset import parse_tracks, read_sequence_text, tracking_images, validate_sequence


SIDES = ("left", "top", "right", "bottom")


@dataclass(frozen=True)
class TrackFrame:
    frame: int
    has_image: bool
    reason: str = ""
    source_line: int | None = None
    box: tuple[float, ...] | None = None
    corners: list[list[float]] | None = None
    iou: float | None = None
    signed_px: tuple[float, ...] = ()
    normalized: tuple[float, ...] = ()


def measure_frame(frame: int, car: Car | None, size: tuple[int, int] | None, p2: np.ndarray) -> TrackFrame:
    if size is None:
        reason = "missing_image" if car else "missing_image;missing_label"
        return TrackFrame(frame, False, reason, car.object_id if car else None)
    if car is None:
        return TrackFrame(frame, True, "missing_label")
    width, height = size
    result = measure(car, p2, width, height)
    box = clip_box(car.bbox_2d, width, height) if all(map(isfinite, car.bbox_2d)) else None
    corners = result.corners.tolist() if result.corners is not None else None
    if not eligible(car, result):
        reasons = [result.geometry_reason, f"occluded={car.occluded}" if car.occluded else "",
                   f"truncated={car.truncated:g}" if car.truncated else ""]
        return TrackFrame(frame, True, ";".join(filter(None, reasons)), car.object_id, box, corners, result.iou)
    assert box is not None and result.projected_box is not None
    projected = clip_box(result.projected_box, width, height)
    signed = tuple(b - a for a, b in zip(box, projected))
    box_size = (box[2] - box[0], box[3] - box[1])
    normalized = tuple(delta / length for delta, length in zip(signed, box_size * 2))
    return TrackFrame(frame, True, source_line=car.object_id, box=box, corners=corners, iou=result.iou,
                      signed_px=signed, normalized=normalized)


@dataclass(frozen=True)
class EdgeEvent:
    start: int
    end: int
    edge: str
    peak: float
    evidence_frame: int


def isolated_events(segment: list[TrackFrame], jump: float) -> list[EdgeEvent]:
    events = []
    for previous, current, following in zip(segment, segment[1:], segment[2:]):
        for edge, before, value, after in zip(SIDES, previous.normalized, current.normalized, following.normalized):
            rising = value - max(before, after) >= jump
            falling = min(before, after) - value >= jump
            if abs(after - before) < jump and (rising or falling):
                events.append(EdgeEvent(current.frame, current.frame, edge, value - (before + after) / 2,
                                        current.frame))
    return events


def sustained_events(segment: list[TrackFrame], drift: float, duration: int) -> list[EdgeEvent]:
    events = []
    for index, edge in enumerate(SIDES):
        def direction(row: TrackFrame) -> int:
            value = row.normalized[index]
            return 1 if value >= drift else -1 if value <= -drift else 0

        for sign, run in groupby(segment, key=direction):
            rows = list(run)
            if sign and len(rows) >= duration:
                peak = max(rows, key=lambda row: abs(row.normalized[index]))
                events.append(EdgeEvent(rows[0].frame, rows[-1].frame, edge, peak.normalized[index], peak.frame))
    return events


def summarize_events(track: int, kind: str, events: list[EdgeEvent]) -> list[dict]:
    """Merge overlapping edge intervals so one drift episode is one review item."""
    result = []
    for event in sorted(events, key=lambda event: (event.start, event.end, event.edge)):
        if not result or event.start > result[-1]["end_frame"]:
            result.append(dict(track_id=track, kind=kind, start_frame=event.start, end_frame=event.end,
                               edge_runs=[]))
        item = result[-1]
        item["end_frame"] = max(item["end_frame"], event.end)
        item["edge_runs"].append(event)
    return result


def track_events(track: int, rows: list[TrackFrame], jump: float, drift: float, duration: int) -> list[dict]:
    result = []
    for ok, group in groupby(rows, key=lambda row: not row.reason):
        if not ok:
            continue
        segment = list(group)
        sustained = sustained_events(segment, drift, duration)
        isolated = [event for event in isolated_events(segment, jump) if not any(
            run.edge == event.edge and run.start <= event.start <= run.end for run in sustained
        )]
        result.extend(summarize_events(track, "isolated", isolated))
        result.extend(summarize_events(track, "sustained", sustained))
    return sorted(result, key=lambda item: (item["start_frame"], item["kind"]))


def export_sequence(root: Path, output: Path, sequence: str, track_id: int | None,
                    jump: float, drift: float, duration: int) -> dict:
    validate_sequence(sequence)
    if not all(isfinite(value) and value > 0 for value in (jump, drift)) or duration < 2:
        raise ValueError("Provide positive finite jump/drift thresholds and at least two sustained frames")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Tracking output already exists: {output}; choose another --out")
    labels, label_source = read_sequence_text(root, sequence, "label_02", "data_tracking_label_2.zip")
    calibration, calib_source = read_sequence_text(root, sequence, "calib", "data_tracking_calib.zip")
    p2 = parse_p2(calibration)
    tracks = parse_tracks(labels)
    if track_id is not None:
        if track_id not in tracks:
            raise ValueError(f"Sequence {sequence} has no Car track {track_id}")
        tracks = {track_id: tracks[track_id]}
    if not tracks:
        raise ValueError(f"Sequence {sequence} has no Car tracks")

    # Invert the track timeline so each image is decoded and written just once.
    by_frame = defaultdict(list)
    for track, labels_by_frame in sorted(tracks.items()):
        for frame in range(min(labels_by_frame), max(labels_by_frame) + 1):
            by_frame[frame].append((track, labels_by_frame.get(frame)))
    with tracking_output(output) as stage:
        (stage / "images").mkdir()
        measured = defaultdict(list)
        for frame, image in tracking_images(root, sequence, sorted(by_frame)):
            size = None
            if image is not None:
                name = f"{frame:06d}.png"
                height, width = decode_png(image, f"{sequence}/{name}").shape[:2]
                size = width, height
                (stage / "images" / name).write_bytes(image)
            for track, car in by_frame[frame]:
                measured[track].append(measure_frame(frame, car, size, p2))
        report = write_tracking_export(stage, sequence, measured, jump, drift, duration,
                                       {"labels": label_source, "calibration": calib_source})
    return report


@contextmanager
def tracking_output(output: Path):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Tracking output already exists: {output}; choose another --out")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = output.parent.resolve() / f".tracking-{uuid4().hex}"
    stage.mkdir()
    try:
        yield stage
        stage.rename(output)
    finally:
        if stage.exists():
            rmtree(stage)


def write_tracking_export(stage: Path, sequence: str, measured: dict[int, list[TrackFrame]],
                          jump: float, drift: float, duration: int, sources: dict[str, str]) -> dict:
    model = {"sequence": sequence, "edges": EDGES, "tracks": [], "events": []}
    counts = Counter()
    with (stage / "observations.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("sequence_id", "frame_id", "track_id", "source_label_line", "segment_id", "status",
                         "reason", "iou", *(f"{edge}_signed_px" for edge in SIDES),
                         *(f"{edge}_normalized" for edge in SIDES)))
        for track, rows in sorted(measured.items()):
            track_model = {"id": track, "first": rows[0].frame, "frames": []}
            model["tracks"].append(track_model)
            segment_id = 0
            previous_eligible = False
            for row in rows:
                valid = not row.reason
                if valid and not previous_eligible:
                    segment_id += 1
                previous_eligible = valid
                status = "MEASURED" if valid else "REVIEW"
                counts[status] += 1
                writer.writerow((sequence, f"{row.frame:06d}", track, row.source_line, segment_id if valid else None,
                                 status, row.reason, row.iou, *(row.signed_px or (None,) * 4),
                                 *(row.normalized or (None,) * 4)))
                track_model["frames"].append(dict(image=row.has_image, box=row.box, wire=row.corners,
                                                  iou=row.iou, reason=row.reason))
            for event in track_events(track, rows, jump, drift, duration):
                runs = event.pop("edge_runs")
                edges = ";".join(f"{run.edge}:{run.peak:+.3f}@{run.start:06d}-{run.end:06d}" for run in runs)
                peak = max(runs, key=lambda run: abs(run.peak))
                evidence = f"index.html#track={track}&frame={peak.evidence_frame}"
                model["events"].append({**event, "edges": edges, "evidence": evidence})

    with (stage / "events.csv").open("w", encoding="utf-8-sig", newline="") as file:
        fields = ("track_id", "kind", "start_frame", "end_frame", "edges", "evidence")
        writer = csv.DictWriter(file, fieldnames=("sequence_id", *fields))
        writer.writeheader()
        for event in model["events"]:
            writer.writerow({"sequence_id": sequence, **event, "start_frame": f'{event["start_frame"]:06d}',
                             "end_frame": f'{event["end_frame"]:06d}'})
    report = {"sequence_id": sequence, "tracks": len(measured), "observations": sum(counts.values()),
              "statuses": dict(counts), "events": dict(Counter(event["kind"] for event in model["events"])),
              "operating_settings": {"jump": jump, "drift": drift, "sustained_frames": duration},
              "sources": sources, "scope": "image-plane consistency, uncalibrated operating thresholds"}
    (stage / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_tracking_view(stage, model)
    return report


def write_tracking_view(stage: Path, model: dict) -> None:
    template = Path(__file__).with_name("tracking_view.html").read_text(encoding="utf-8")
    data = json.dumps(model, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    (stage / "index.html").write_text(template.replace("/* TRACKING_DATA */", data), encoding="utf-8")
