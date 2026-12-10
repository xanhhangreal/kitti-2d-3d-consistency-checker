"""Prepare score-independent blind review clips from KITTI Tracking labels."""

from collections import defaultdict
import csv
from dataclasses import dataclass
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
from random import Random

from .dataset import decode_png
from .labels import Car, parse_p2
from .projection import EDGES
from .tracking import measure_frame, tracking_output, write_tracking_view
from .tracking_dataset import parse_tracks, read_sequence_text, tracking_images, validate_sequence


IDENTITY_FIELDS = ("case_id", "sequence_id", "track_id", "start_frame", "end_frame")
REVIEW_FIELDS = (*IDENTITY_FIELDS, "verdict", "mismatch_ranges", "reason", "reviewer")


@dataclass(frozen=True)
class Clip:
    sequence: str
    track: int
    first: int
    last: int

    def identity(self) -> dict:
        first, last = f"{self.first:06d}", f"{self.last:06d}"
        return {"case_id": f"{self.sequence}-T{self.track}-{first}-{last}", "sequence_id": self.sequence,
                "track_id": self.track, "start_frame": first, "end_frame": last}


def sample_clips(sequence: str, tracks: dict[int, dict[int, Car]], length: int, count: int, seed: int) -> list[Clip]:
    visible, limited = [], []
    for track, labels in sorted(tracks.items()):
        last = max(labels)
        for start in range(min(labels), last + 1, length):
            end = min(start + length - 1, last)
            if sum(frame in labels for frame in range(start, end + 1)) >= 3:
                clip = Clip(sequence, track, start, end)
                visibility = (car is not None and not car.occluded and not car.truncated
                              for car in (labels.get(frame) for frame in range(start, end + 1)))
                fully_visible_run = any(clear and sum(1 for _ in group) >= 3 for clear, group in groupby(visibility))
                (visible if fully_visible_run else limited).append(clip)
    available = len(visible) + len(limited)
    if available < count:
        raise ValueError(f"Sequence {sequence} only has {available} eligible clips; lower --per-sequence")
    rng = Random(f"{seed}:{sequence}")
    rng.shuffle(visible)
    rng.shuffle(limited)
    n_visible = min(len(visible), max((count + 1) // 2, count - len(limited)))
    selected = visible[:n_visible] + limited[:count - n_visible]
    return sorted(selected, key=lambda clip: (clip.track, clip.first))


def prepare_tracking_review(root: Path, output: Path, sequences: list[str], count: int, length: int, seed: int) -> int:
    if not sequences or len(set(sequences)) != len(sequences) or count < 1 or length < 3:
        raise ValueError("Provide distinct sequences, at least one clip each and at least three frames per clip")
    for sequence in sequences:
        validate_sequence(sequence)
    model = {"edges": EDGES, "tracks": [], "reviewFields": REVIEW_FIELDS}
    sources = {}
    with tracking_output(output) as stage:
        for sequence in sorted(sequences):
            labels, _ = read_sequence_text(root, sequence, "label_02", "data_tracking_label_2.zip")
            calibration, _ = read_sequence_text(root, sequence, "calib", "data_tracking_calib.zip")
            sources[sequence] = {"labels_sha256": sha256(labels.encode()).hexdigest(),
                                 "calibration_sha256": sha256(calibration.encode()).hexdigest()}
            tracks = parse_tracks(labels)
            p2 = parse_p2(calibration)
            clips = sample_clips(sequence, tracks, length, count, seed)
            by_frame = defaultdict(list)
            for clip in clips:
                entry = {"id": clip.track, "first": clip.first, "image_dir": f"images/{sequence}",
                         "case": clip.identity(), "frames": []}
                model["tracks"].append(entry)
                for frame in range(clip.first, clip.last + 1):
                    by_frame[frame].append(entry)
            (stage / "images" / sequence).mkdir(parents=True)
            for frame, image in tracking_images(root, sequence, sorted(by_frame)):
                size = None
                if image is not None:
                    name = f"{frame:06d}.png"
                    height, width = decode_png(image, f"{sequence}/{name}").shape[:2]
                    size = width, height
                    (stage / "images" / sequence / name).write_bytes(image)
                for entry in by_frame[frame]:
                    row = measure_frame(frame, tracks[entry["id"]].get(frame), size, p2)
                    entry["frames"].append({"image": row.has_image, "box": row.box, "wire": row.corners,
                                            "reason": row.reason})

        identities = [entry["case"] for entry in model["tracks"]]
        manifest = {"schema_version": 1, "seed": seed, "clips_per_sequence": count, "max_clip_frames": length,
                    "sampling": "track windows with at least three labels, stratified by a three-frame visible run",
                    "sources": sources, "cases": identities}
        model["reviewId"] = sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        with (stage / "review.csv").open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=REVIEW_FIELDS)
            writer.writeheader()
            writer.writerows(identities)
        write_tracking_view(stage, model)
    return len(identities)
