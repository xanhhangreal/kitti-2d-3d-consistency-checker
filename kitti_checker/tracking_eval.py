"""Evaluate independently reviewed Tracking clips and optional controlled shifts."""

from collections import Counter, defaultdict
import csv
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
from itertools import groupby
import json
from math import ceil, isfinite
from pathlib import Path
import re

import numpy as np

from .dataset import decode_png
from .evaluation import CLEAN, MISMATCH, UNCERTAIN
from .labels import Car, parse_p2
from .tracking import TrackFrame, measure_frame, track_events
from .tracking_dataset import parse_tracks, read_sequence_text, tracking_images, validate_sequence
from .tracking_review import Clip, IDENTITY_FIELDS, REVIEW_FIELDS


Interval = tuple[int, int]


@dataclass(frozen=True)
class Settings:
    iou_threshold: float = .85
    jump: float = .20
    drift: float = .15
    sustained_frames: int = 3
    budget: float = .10

    def validate(self) -> None:
        if not (0 <= self.iou_threshold <= 1 and 0 < self.budget <= 1 and self.sustained_frames >= 2
                and all(isfinite(value) and value > 0 for value in (self.jump, self.drift))):
            raise ValueError("Invalid IoU, temporal thresholds, sustained frames or budget fraction")


@dataclass(frozen=True)
class Verdict:
    label: str
    intervals: tuple[Interval, ...]


@dataclass(frozen=True)
class Prediction:
    priority: float
    intervals: tuple[Interval, ...]


@dataclass(frozen=True)
class Trial:
    case: str
    truth: tuple[Interval, ...] | None
    predictions: dict[str, Prediction]
    stream: str


@dataclass(frozen=True)
class LocatedEvent:
    first: int
    last: int
    cases: tuple[str, ...]

    def evidence(self) -> dict:
        return {"case_ids": self.cases, "frames": (self.first, self.last)}


METHODS = ("per_frame_iou", "temporal_edges")


def load_manifest(path: Path) -> tuple[dict[str, Clip], dict]:
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(raw, dict) or raw.get("schema_version") != 1 or not isinstance(raw.get("cases"), list)
            or not isinstance(raw.get("sources"), dict)):
        raise ValueError("Invalid Tracking review manifest")
    clips = {}
    intervals_by_track = defaultdict(list)
    for case in raw["cases"]:
        if not isinstance(case, dict) or not set(IDENTITY_FIELDS) <= case.keys():
            raise ValueError("Invalid clip identity in the manifest")
        sequence, track, start, end = (case[field] for field in IDENTITY_FIELDS[1:])
        if (not isinstance(sequence, str) or type(track) is not int or track < 0
                or any(not isinstance(frame, str) or not re.fullmatch(r"[0-9]{6}", frame) for frame in (start, end))
                or int(end) - int(start) < 2):
            raise ValueError("Invalid clip identity in the manifest")
        validate_sequence(sequence)
        clip = Clip(sequence, track, int(start), int(end))
        case_id = clip.identity()["case_id"]
        if case_id != case["case_id"] or case_id in clips:
            raise ValueError(f"Invalid or repeated manifest case {case['case_id']!r}")
        clips[case_id] = clip
        intervals_by_track[sequence, track].append((clip.first, clip.last))
    if not clips or set(raw["sources"]) != {clip.sequence for clip in clips.values()}:
        raise ValueError("Manifest must provide source hashes for exactly the sequences under review")
    for intervals in intervals_by_track.values():
        ordered = sorted(intervals)
        if any(next_first <= end for (_, end), (next_first, _) in zip(ordered, ordered[1:])):
            raise ValueError("Clips on the same track overlap; one event must not be counted twice")
    return clips, raw["sources"]


def parse_intervals(text: str, clip: Clip) -> tuple[Interval, ...]:
    intervals = []
    for part in text.split(";"):
        match = re.fullmatch(r"([0-9]{1,6})\s*-\s*([0-9]{1,6})", part.strip())
        if not match:
            raise ValueError("use start-end ranges separated by semicolons")
        first, last = map(int, match.groups())
        if not clip.first <= first <= last <= clip.last:
            raise ValueError("mismatch range is outside the clip")
        intervals.append((first, last))
    ordered = tuple(sorted(intervals))
    if any(next_first <= end + 1 for (_, end), (next_first, _) in zip(ordered, ordered[1:])):
        raise ValueError("overlapping or adjacent mismatch ranges must be merged")
    return ordered


def load_verdicts(paths: list[Path], clips: dict[str, Clip]) -> dict[str, Verdict]:
    verdicts = {}
    for path in paths:
        seen = set()
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if len(reader.fieldnames or ()) != len(REVIEW_FIELDS) or set(reader.fieldnames or ()) != set(REVIEW_FIELDS):
                raise ValueError(f"{path.name}: unexpected verdict CSV header")
            for row in reader:
                if None in row or None in row.values():
                    raise ValueError(f"{path.name}: wrong column count at line {reader.line_num}")
                case_id = row["case_id"]
                clip = clips.get(case_id)
                if clip is None or any(row[key] != str(value) for key, value in clip.identity().items()):
                    raise ValueError(f"{path.name}: case {case_id!r} does not match the review manifest")
                if case_id in seen:
                    raise ValueError(f"{path.name}: repeated case {case_id}")
                seen.add(case_id)
                label, ranges, reason, reviewer = (row[field].strip() for field in REVIEW_FIELDS[5:])
                if not any((label, ranges, reason, reviewer)):
                    continue
                if (label not in (CLEAN, MISMATCH, UNCERTAIN) or not reason or not reviewer
                        or bool(ranges) != (label == MISMATCH)):
                    raise ValueError(f"{path.name}: {case_id} needs a valid verdict, ranges, reason and reviewer")
                try:
                    verdict = Verdict(label, parse_intervals(ranges, clip) if ranges else ())
                except ValueError as exc:
                    raise ValueError(f"{path.name}: {case_id}: {exc}") from exc
                if case_id in verdicts and verdicts[case_id] != verdict:
                    raise ValueError(f"{case_id}: conflicting verdicts or ranges; provide an adjudicated review")
                verdicts[case_id] = verdict
    return verdicts


def read_partitions(path: Path | None, sequences: set[str]) -> dict[str, list[str]]:
    if path is None:
        return {"pilot": sorted(sequences)}
    groups = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(groups, dict) or set(groups) != {"calibration", "evaluation"}:
        raise ValueError("Split must provide calibration and evaluation sequence lists")
    combined = []
    for group in groups.values():
        if not isinstance(group, list) or not group or any(not isinstance(sequence, str) for sequence in group):
            raise ValueError("Both splits need nonempty lists of sequence IDs")
        combined.extend(group)
    if len(combined) != len(set(combined)) or set(combined) != sequences:
        raise ValueError("Split must cover the manifest sequences exactly once, without sequence leakage")
    return groups


def predict(track: int, rows: list[TrackFrame], settings: Settings) -> dict[str, Prediction]:
    measured = [row.iou for row in rows if not row.reason and row.iou is not None]
    iou_priority = 1 - min(measured) if measured else -1.0
    iou_intervals = []
    for flagged, group in groupby(rows, key=lambda row: not row.reason and row.iou is not None
                                 and row.iou < settings.iou_threshold):
        batch = list(group)
        if flagged:
            iou_intervals.append((batch[0].frame, batch[-1].frame))

    events = track_events(track, rows, settings.jump, settings.drift, settings.sustained_frames)
    temporal_intervals: list[Interval] = []
    for event in events:
        first, last = event["start_frame"], event["end_frame"]
        if temporal_intervals and first <= temporal_intervals[-1][1]:
            previous_first, previous_last = temporal_intervals[-1]
            temporal_intervals[-1] = (previous_first, max(previous_last, last))
        else:
            temporal_intervals.append((first, last))
    temporal_priority = max((abs(edge.peak) / (settings.jump if event["kind"] == "isolated" else settings.drift)
                             for event in events for edge in event["edge_runs"]), default=0.0 if measured else -1.0)
    return {"per_frame_iou": Prediction(iou_priority, tuple(iou_intervals)),
            "temporal_edges": Prediction(temporal_priority, tuple(temporal_intervals))}


def match_intervals(truth: tuple[Interval, ...], predicted: tuple[Interval, ...]) -> tuple[tuple[int, int], ...]:
    """Maximum one-to-one matches at temporal IoU >= 0.5 for sorted, disjoint intervals."""
    def overlaps(first: Interval, second: Interval) -> bool:
        a, b = first
        c, d = second
        intersection = max(0, min(b, d) - max(a, c) + 1)
        union = (b - a + 1) + (d - c + 1) - intersection
        return 2 * intersection >= union

    best = [[0] * (len(predicted) + 1) for _ in range(len(truth) + 1)]
    for i in reversed(range(len(truth))):
        for j in reversed(range(len(predicted))):
            matched = 1 + best[i + 1][j + 1] if overlaps(truth[i], predicted[j]) else 0
            best[i][j] = max(matched, best[i + 1][j], best[i][j + 1])
    matches = []
    i = j = 0
    while i < len(truth) and j < len(predicted) and best[i][j]:
        if overlaps(truth[i], predicted[j]) and best[i][j] == 1 + best[i + 1][j + 1]:
            matches.append((i, j))
            i, j = i + 1, j + 1
        elif best[i + 1][j] == best[i][j]:
            i += 1
        else:
            j += 1
    return tuple(matches)


def collect_events(trials: list[Trial], method: str | None = None) -> dict[str, list[LocatedEvent]]:
    by_stream = defaultdict(list)
    for trial in trials:
        if trial.truth is not None:
            intervals = trial.predictions[method].intervals if method else trial.truth
            by_stream[trial.stream].extend((first, last, trial.case) for first, last in intervals)
    events = {}
    for stream, spans in by_stream.items():
        joined = []
        for first, last, case in sorted(spans):
            if joined and first <= joined[-1].last + 1:
                previous = joined[-1]
                joined[-1] = LocatedEvent(previous.first, max(previous.last, last),
                                          tuple(dict.fromkeys((*previous.cases, case))))
            else:
                joined.append(LocatedEvent(first, last, (case,)))
        events[stream] = joined
    return events


def compare(trials: list[Trial], budget_fraction: float) -> dict | None:
    if not any(trial.truth is not None for trial in trials):
        return None
    budget = ceil(len(trials) * budget_fraction)
    methods, open_sets = {}, {}
    truth = collect_events(trials)
    expected = sum(map(len, truth.values()))
    for method in METHODS:
        ordered = sorted(trials, key=lambda trial: (-trial.predictions[method].priority, trial.case))
        opened = ordered[:budget]
        open_sets[method] = {trial.case for trial in opened}
        matched, false_alarms, misses = [], [], []
        predictions = collect_events(trials, method)
        for stream in sorted(truth.keys() | predictions.keys()):
            expected_events, predicted = truth.get(stream, []), predictions.get(stream, [])
            pairs = match_intervals(tuple((event.first, event.last) for event in expected_events),
                                    tuple((event.first, event.last) for event in predicted))
            matched.extend({"expected": expected_events[i].evidence(), "predicted": predicted[j].evidence()} for i, j in pairs)
            hit_truth, hit_predicted = {i for i, _ in pairs}, {j for _, j in pairs}
            misses.extend(event.evidence() for i, event in enumerate(expected_events) if i not in hit_truth)
            false_alarms.extend(event.evidence() for j, event in enumerate(predicted) if j not in hit_predicted)
        found = sum(not open_sets[method].isdisjoint(event.cases) for events in truth.values() for event in events)
        matches = len(matched)
        methods[method] = {
            "opened_case_ids": [trial.case for trial in opened], "review_budget": budget,
            "confirmed_events_in_opened_clips": found, "confirmed_events_outside_budget": expected - found,
            "clean_clips_opened": sum(trial.truth == () for trial in opened),
            "uncertain_clips_opened": sum(trial.truth is None for trial in opened),
            "localization": {"matched": matches, "matched_events": matched, "false_alarms": false_alarms, "missed": misses,
                             "precision": matches / (matches + len(false_alarms)) if matches + len(false_alarms) else None,
                             "recall": matches / expected if expected else None},
        }
    return {"confirmed_events": expected, "methods": methods,
            "only_temporal_opened": sorted(open_sets["temporal_edges"] - open_sets["per_frame_iou"]),
            "only_per_frame_opened": sorted(open_sets["per_frame_iou"] - open_sets["temporal_edges"])}


@dataclass(frozen=True)
class SequenceEvidence:
    tracks: dict[int, dict[int, Car]]
    p2: np.ndarray
    sizes: dict[int, tuple[int, int]]


def measure_inputs(root: Path, clips: dict[str, Clip], sources: dict) -> dict[str, SequenceEvidence]:
    by_sequence = defaultdict(list)
    for clip in clips.values():
        by_sequence[clip.sequence].append(clip)
    evidence = {}
    for sequence, sequence_clips in sorted(by_sequence.items()):
        labels, _ = read_sequence_text(root, sequence, "label_02", "data_tracking_label_2.zip")
        calibration, _ = read_sequence_text(root, sequence, "calib", "data_tracking_calib.zip")
        digests = {"labels_sha256": sha256(labels.encode()).hexdigest(),
                   "calibration_sha256": sha256(calibration.encode()).hexdigest()}
        if sources[sequence] != digests:
            raise ValueError(f"Sequence {sequence}: labels or calibration do not match the blind manifest")
        tracks, p2 = parse_tracks(labels), parse_p2(calibration)
        for clip in sequence_clips:
            track = tracks.get(clip.track)
            if not track or clip.first < min(track) or clip.last > max(track):
                raise ValueError(f"{clip.identity()['case_id']}: clip does not match the original track span")
        frames = sorted({frame for clip in sequence_clips for frame in range(clip.first, clip.last + 1)})
        sizes = {}
        for frame, image in tracking_images(root, sequence, frames):
            if image is not None:
                height, width = decode_png(image, f"{sequence}/{frame:06d}.png").shape[:2]
                sizes[frame] = (width, height)
        evidence[sequence] = SequenceEvidence(tracks, p2, sizes)
    return evidence


def run_clip(clip: Clip, evidence: SequenceEvidence, shift: tuple[Interval, float] | None = None) -> list[TrackFrame]:
    observations = evidence.tracks[clip.track]
    rows = []
    for frame in range(clip.first, clip.last + 1):
        car = observations.get(frame)
        if car is not None and shift is not None and shift[0][0] <= frame <= shift[0][1]:
            x, y, z = car.location
            car = replace(car, location=(x + shift[1], y, z))
        rows.append(measure_frame(frame, car, evidence.sizes.get(frame), evidence.p2))
    return rows


def controlled_trials(case: str, clip: Clip, evidence: SequenceEvidence, rows: list[TrackFrame],
                      shift_x: float, settings: Settings) -> list[Trial]:
    for valid, group in groupby(rows, key=lambda row: not row.reason):
        run = list(group)
        duration = settings.sustained_frames
        if not valid or len(run) < duration + 2:
            continue
        start = run[(len(run) - duration) // 2].frame
        spans = {"control": None, "single": (start, start), "sustained": (start, start + duration - 1)}
        trials = []
        for kind, span in spans.items():
            key = f"{case}:{kind}"
            variant = rows if span is None else run_clip(clip, evidence, (span, shift_x))
            trials.append(Trial(key, (span,) if span else (), predict(clip.track, variant, settings), key))
        return trials
    return []


def evaluate_tracking(root: Path, manifest: Path, reviews: list[Path], output: Path, settings: Settings,
                      split: Path | None, shift_x: float | None, partition: str | None = None) -> dict:
    settings.validate()
    if shift_x is not None and (not isfinite(shift_x) or shift_x == 0):
        raise ValueError("Controlled shifts require a finite nonzero --shift-x")
    if partition is not None and split is None:
        raise ValueError("Selecting a partition requires a sequence --split")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Evaluation output already exists: {output}")
    clips, sources = load_manifest(manifest)
    verdicts = load_verdicts(reviews, clips)
    partitions = read_partitions(split, set(sources))
    if partition is not None:
        if partition not in partitions:
            raise ValueError(f"Unknown evaluation partition: {partition}")
        sequences = set(partitions[partition])
        partitions = {partition: partitions[partition]}
        clips = {case: clip for case, clip in clips.items() if clip.sequence in sequences}
        verdicts = {case: verdict for case, verdict in verdicts.items() if case in clips}
    evidence = measure_inputs(root, clips, sources)
    for case, verdict in verdicts.items():
        clip = clips[case]
        inputs = evidence[clip.sequence]
        if any(frame not in inputs.sizes or frame not in inputs.tracks[clip.track]
               for first, last in verdict.intervals for frame in range(first, last + 1)):
            raise ValueError(f"{case}: confirmed mismatch range includes missing images or labels")

    result = {"scope": "fixed operating settings; independent review and controlled shifts are separate",
              "manifest_sha256": sha256(manifest.read_bytes()).hexdigest(),
              "split_sha256": sha256(split.read_bytes()).hexdigest() if split is not None else None,
              "settings": asdict(settings),
              "partitions": {}}
    for name, sequences in partitions.items():
        cases = {case: clip for case, clip in clips.items() if clip.sequence in sequences}
        pending = sorted(cases.keys() - verdicts.keys())
        labels = Counter(verdicts[case].label for case in cases if case in verdicts)
        report = {"sequence_ids": sequences, "clips": len(cases), "pending_case_ids": pending,
                  "verdicts": dict(labels), "original": None, "controlled_shifts": None}
        result["partitions"][name] = report
        if pending:
            continue
        original, variants = [], []
        for case, clip in cases.items():
            verdict, inputs = verdicts[case], evidence[clip.sequence]
            rows = run_clip(clip, inputs)
            truth = None if verdict.label == UNCERTAIN else verdict.intervals
            original.append(Trial(case, truth, predict(clip.track, rows, settings), f"{clip.sequence}/{clip.track}"))
            if shift_x is not None and verdict.label == CLEAN:
                variants.extend(controlled_trials(case, clip, inputs, rows, shift_x, settings))
        report["original"] = compare(original, settings.budget)
        if shift_x is not None:
            report["controlled_shifts"] = {"shift_x_m": shift_x, "eligible_clean_clips": len(variants) // 3,
                                           "trials": len(variants), "comparison": compare(variants, settings.budget)}

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")
    return result
