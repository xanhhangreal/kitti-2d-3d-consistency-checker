import csv
from dataclasses import dataclass, replace
from itertools import groupby
import json
import math
from pathlib import Path
import random
import re
from collections.abc import Iterable

from .dataset import load_frame, training_ids
from .labels import Car, parse_cars, parse_p2
from .render import REVIEW_FIELDS, write_blind_review
from .scoring import Measurement, classify, eligible, measure


CLEAN = "khớp"
MISMATCH = "lệch rõ"
UNCERTAIN = "chưa đủ căn cứ"
SPLITS = ("calibration", "evaluation")


@dataclass(frozen=True)
class Reviewed:
    frame_id: str
    car: Car
    result: Measurement
    verdict: str
    reason: str
    reviewer: str

    @property
    def key(self) -> tuple[str, int]:
        return self.frame_id, self.car.object_id


def prepare_sample(root: Path, output: Path, calibration: int, evaluation: int, seed: int,
                   exclude_batches: Iterable[Path] = ()) -> None:
    if calibration <= 0 or evaluation <= 0:
        raise ValueError("Both split sizes must be positive")
    excluded = {"000008"}
    for batch in exclude_batches:
        excluded.update(read_splits(batch / "splits.csv"))
    population = [frame_id for frame_id in training_ids(root) if frame_id not in excluded]
    if calibration + evaluation > len(population):
        raise ValueError(f"Only {len(population)} matched training frames remain after exclusions")
    ids = random.Random(seed).sample(population, calibration + evaluation)
    assignment = dict(zip(ids, [SPLITS[0]] * calibration + [SPLITS[1]] * evaluation))
    manifest = output / "splits.csv"
    expected = {frame_id: (split, seed) for frame_id, split in assignment.items()}
    if manifest.exists():
        if read_splits(manifest) != expected:
            raise ValueError("Output already has a different split manifest; choose another --out")
    else:
        if output.exists() and any(output.iterdir()):
            raise ValueError("Output directory is not empty and has no split manifest; choose another --out")
        output.mkdir(parents=True, exist_ok=True)
        # Record the assignment before rendering so an interrupted run can resume
        # without resampling or adopting a partially prepared directory blindly.
        with manifest.open("x", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(("frame_id", "split", "seed"))
            writer.writerows((frame_id, split, seed) for frame_id, split in assignment.items())
    for frame_id in ids:
        frame = load_frame(root, frame_id)
        write_blind_review(frame, parse_cars(frame.labels), parse_p2(frame.calibration),
                           output / frame_id / "review")
    sections = []
    for split, title in zip(SPLITS, ("Hiệu chỉnh", "Đánh giá")):
        links = "\n".join(f'<li><a href="{frame_id}/review/index.html">{frame_id}</a></li>'
                          for frame_id, assigned in assignment.items() if assigned == split)
        sections.append(f"<h2>{title}</h2><ul>{links}</ul>")
    (output / "index.html").write_text(
        '<!doctype html><html lang="vi"><meta charset="utf-8">'
        '<title>Duyệt theo lô KITTI</title><h1>Duyệt theo lô KITTI</h1>'
        '<p>Mở từng ảnh để duyệt và lưu kết luận trước khi xem điểm.</p>'
        + "\n".join(sections) + "</html>", encoding="utf-8")


def read_splits(path: Path) -> dict[str, tuple[str, int]]:
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file)
        if rows.fieldnames != ["frame_id", "split", "seed"]:
            raise ValueError(f"{path}: expected frame_id,split,seed header")
        for row in rows:
            frame_id, split = row["frame_id"], row["split"]
            if (not frame_id or not re.fullmatch(r"[0-9]{6}", frame_id)
                    or frame_id == "000008" or frame_id in result or split not in SPLITS):
                raise ValueError(f"{path}: invalid or duplicated frame/split: {frame_id}, {split}")
            result[frame_id] = (split, int(row["seed"] or ""))
    if {split for split, _ in result.values()} != set(SPLITS):
        raise ValueError(f"{path}: both splits must be present")
    return result


def read_reviews(path: Path, frame_id: str, cars: list[Car]) -> dict[int, tuple[str, str, str]]:
    reviews = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file)
        if rows.fieldnames != list(REVIEW_FIELDS):
            raise ValueError(f"{path}: review CSV header must be {','.join(REVIEW_FIELDS)}")
        for row in rows:
            object_id = int(row["object_id"] or "")
            if row["frame_id"] != frame_id or object_id in reviews:
                raise ValueError(f"{path}: incorrect frame or duplicate object K{object_id}")
            verdict, reason, reviewer = ((row[field] or "").strip() for field in REVIEW_FIELDS[2:])
            if verdict not in (CLEAN, MISMATCH, UNCERTAIN) or not reason or not reviewer:
                raise ValueError(f"{path}: K{object_id} needs a verdict, reason and reviewer")
            reviews[object_id] = verdict, reason, reviewer
    if reviews.keys() != {car.object_id for car in cars}:
        raise ValueError(f"{path}: include every Car label exactly once")
    return reviews


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def select_threshold(entries: list[Reviewed]) -> float | None:
    positives = sum(row.verdict == MISMATCH for row in entries)
    if not positives or not any(row.verdict == CLEAN for row in entries):
        return None
    candidates = sorted((row for row in entries if eligible(row.car, row.result)),
                        key=lambda row: row.result.iou)
    if (not any(row.verdict == MISMATCH and row.result.iou < 1 for row in candidates)
            or not any(row.verdict == CLEAN for row in candidates)):
        return None  # No usable positive/negative pair under the classifier's eligibility rule.
    best = (0.0, 0, 0.0)
    tp = fp = flags = 0
    for score, group in groupby(candidates, key=lambda row: row.result.iou):
        if score >= 1:
            break  # A strict IoU < threshold cannot flag IoU=1 within [0,1].
        for row in group:
            tp += row.verdict == MISMATCH
            fp += row.verdict == CLEAN
            flags += 1
        # Inconclusive flags count toward the tie-break workload, not F1.
        threshold = math.nextafter(score, 1.0)
        best = max(best, (2 * tp / (positives + tp + fp), -flags, -threshold))
    return -best[2] or 0.0


def summary(entries: list[Reviewed], threshold: float | None) -> dict:
    statuses = [(row, classify(row.car, row.result, threshold)[0]) for row in entries]
    positives = [row for row in entries if row.verdict == MISMATCH]
    tp = sum(status == "FLAG" and row.verdict == MISMATCH for row, status in statuses)
    false_alarms = [row.key for row, status in statuses if status == "FLAG" and row.verdict == CLEAN]
    missed = [row.key for row, status in statuses if status != "FLAG" and row.verdict == MISMATCH]
    review = sum(status == "REVIEW" for _, status in statuses)
    pool = sorted((row for row in entries if eligible(row.car, row.result)),
                  key=lambda row: (row.result.iou, row.key))
    budget = math.ceil(len(pool) * 0.10)
    positives_in_pool = sum(row.verdict == MISMATCH for row in pool)
    ranked = sum(row.verdict == MISMATCH for row in pool[:budget])
    random_expected = budget * positives_in_pool / len(pool) if pool else 0.0
    return {"pairs": len(entries), "confirmed_mismatches": len(positives),
            "ineligible_confirmed_mismatches": sum(
                not eligible(row.car, row.result) for row in positives),
            "unconfirmed": sum(row.verdict == UNCERTAIN for row in entries),
            "true_flags": tp, "false_flags": len(false_alarms),
            "precision": _ratio(tp, tp + len(false_alarms)) if threshold is not None else None,
            "mismatch_recall": _ratio(tp, len(positives)) if threshold is not None else None,
            "review_count": review, "review_rate": _ratio(review, len(entries)),
            "false_alarm_examples": false_alarms[:5],
            "missed_examples": missed[:5] if threshold is not None else [],
            "low_iou_vs_random": {"eligible_pairs": len(pool), "confirmed_mismatches": positives_in_pool,
                                  "opened": budget, "low_iou_found": ranked,
                                  "random_expected": random_expected}}


def perturbations(car: Car):
    x, y, z = car.location
    for delta in (0.25, 0.5, 1.0):
        yield "x", delta, "m", replace(car, location=(x + delta, y, z))
    for factor in (0.8, 1.2):
        yield "dimensions", factor, "factor", replace(car, dimensions=tuple(d * factor for d in car.dimensions))
    for degrees in (15, 45, 180):
        yield "yaw", degrees, "deg", replace(car, rotation_y=car.rotation_y + math.radians(degrees))
    for delta in (-1.0, 1.0, 2.0):
        yield "z", delta, "m", replace(car, location=(x, y, z + delta))


def _load_reviews(root: Path, path: Path, frame_id: str):
    frame = load_frame(root, frame_id)
    p2 = parse_p2(frame.calibration)
    cars = parse_cars(frame.labels)
    decisions = read_reviews(path, frame_id, cars)
    height, width = frame.image.shape[:2]
    return [Reviewed(frame_id, car, measure(car, p2, width, height), *decisions[car.object_id])
            for car in cars], p2, width, height


def _variants(entries, p2, width, height, threshold, split):
    for row in entries:
        if row.verdict != CLEAN:
            continue
        before, _ = classify(row.car, row.result, threshold)
        for kind, amount, unit, modified in perturbations(row.car):
            after = measure(modified, p2, width, height)
            status, reason = classify(modified, after, threshold)
            yield (*row.key, split, kind, amount, unit, row.result.iou, before,
                   after.iou, status, reason)


def _write_csv(path: Path, header, rows) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


VARIANT_FIELDS = ("frame_id", "object_id", "split", "change", "amount", "unit",
                  "iou_before", "status_before", "iou_after", "status_after", "reason_after")


def run_stress(root: Path, output: Path, frame_id: str, threshold: float | None) -> None:
    entries, p2, width, height = _load_reviews(root, output / "review" / "review.csv", frame_id)
    variants = list(_variants(entries, p2, width, height, threshold, "pilot"))
    if not variants:
        raise ValueError("No confirmed clean pairs; synthetic variants were not generated")
    _write_csv(output / "variants.csv", VARIANT_FIELDS, variants)


def run_evaluation(root: Path, batch: Path) -> None:
    splits = read_splits(batch / "splits.csv")
    reviewed = {}
    for frame_id in splits:
        path = batch / frame_id / "review" / "review.csv"
        reviewed[frame_id] = _load_reviews(root, path, frame_id)
    entries = {split: [row for frame_id, (assigned, _) in splits.items() if assigned == split
                       for row in reviewed[frame_id][0]] for split in SPLITS}
    threshold = select_threshold(entries["calibration"])
    originals = []
    variants = []
    for frame_id, (split, _) in splits.items():
        rows, p2, width, height = reviewed[frame_id]
        for row in rows:
            status, reason = classify(row.car, row.result, threshold)
            originals.append((*row.key, split, row.verdict, row.reason, row.reviewer,
                              f"{frame_id}/review/index.html", row.result.iou, status, reason))
        variants.extend(_variants(rows, p2, width, height, threshold, split))

    synthetic = {}
    for split in SPLITS:
        groups = {}
        for variant in variants:
            if variant[2] != split:
                continue
            group = groups.setdefault(f"{variant[3]}:{variant[4]:g} {variant[5]}", [])
            group.append(variant)
        synthetic[split] = {}
        for kind, group in groups.items():
            changes = [row[8] - row[6] for row in group if row[8] is not None and row[6] is not None]
            flags = sum(row[9] == "FLAG" for row in group)
            new_flags = sum(row[9] == "FLAG" and row[7] != "FLAG" for row in group)
            reviews = sum(row[9] == "REVIEW" for row in group)
            synthetic[split][kind] = {"variants": len(group), "flags": flags, "new_flags": new_flags,
                                      "reviews": reviews,
                                      "flag_rate": flags / len(group) if threshold is not None else None,
                                      "mean_iou_change": sum(changes) / len(changes) if changes else None}
    _write_csv(batch / "originals.csv", ("frame_id", "object_id", "split", "human_verdict", "human_reason",
               "reviewer", "evidence", "iou", "status", "reason"), originals)
    _write_csv(batch / "variants.csv", VARIANT_FIELDS, variants)
    report = {"threshold": threshold, "originals": {split: summary(entries[split], threshold)
                                                   for split in SPLITS}, "synthetic": synthetic}
    (batch / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
