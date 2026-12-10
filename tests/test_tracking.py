import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import cv2
import numpy as np

from kitti_checker.tracking import TrackFrame, export_sequence, track_events
from kitti_checker.tracking_eval import (
    Prediction, Settings, Trial, compare, evaluate_tracking, load_verdicts, match_intervals, read_partitions,
)
from kitti_checker.tracking_dataset import parse_tracks
from kitti_checker.tracking_review import REVIEW_FIELDS, Clip, prepare_tracking_review
from kitti_checker.evaluation import CLEAN, MISMATCH, UNCERTAIN


def make_sequence(root: Path) -> None:
    """A synthetic sequence: an isolated shift, a sustained shift and three visibility breaks."""
    root.mkdir(parents=True, exist_ok=True)
    labels = []
    with ZipFile(root / "data_tracking_image_2.zip", "w") as images:
        for frame in range(14):
            image = np.full((200, 360, 3), (62, 49, 41), dtype=np.uint8)
            cv2.rectangle(image, (0, 93), (359, 199), (37, 41, 41), thickness=-1)
            cv2.line(image, (180, 102), (153, 198), (122, 139, 154), 2)
            for track, x, color in ((7, -3 + .04 * frame, (71, 100, 202)), (15, 4, (175, 142, 45))):
                u = [180 + 175 * num / depth for num in (x - 2, x + 2) for depth in (19, 21)]
                v = [100 + 175 * num / depth for num in (-1, 1) for depth in (19, 21)]
                box = (min(u), min(v), max(u), max(v))
                left, top, right, bottom = map(round, box)
                cv2.rectangle(image, (left, top), (right, bottom), color, thickness=-1)
                cv2.rectangle(image, (left + 4, top + 2), (right - 4, top + 7), (38, 40, 45), thickness=-1)
                if track == 7 and frame == 7:
                    continue
                shift = {2: 1.4, 4: -1.0, 5: -1.0, 6: -1.0}.get(frame, 0) if track == 7 else 0
                truncated = 2 if track == 7 and frame == 12 else 0
                occluded = 1 if track == 7 and frame == 11 else 0
                coordinates = " ".join(f"{value:.9f}" for value in box)
                labels.append(f"{frame} {track} Car {truncated} {occluded} 0 {coordinates} 2 2 4 {x + shift} 1 20 0")
            if frame != 10:
                _, png = cv2.imencode(".png", image)
                member = f"training/image_02/0000/{frame:06d}.png"
                if frame == 8:  # Also verify per-frame fallback between extracted files and ZIP.
                    path = root / member
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(png.tobytes())
                else:
                    images.writestr(member, png.tobytes())
    with ZipFile(root / "data_tracking_label_2.zip", "w") as archive:
        archive.writestr("training/label_02/0000.txt", "\n".join(reversed(labels)))
    calibration = root / "training/calib/0000.txt"
    calibration.parent.mkdir(parents=True, exist_ok=True)
    calibration.write_text("P2: 175 0 180 0 0 175 100 0 0 0 1 0\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


class TrackingTests(unittest.TestCase):
    def test_blind_package_contains_geometry_without_scores_or_event_metadata(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "dataset"
            make_sequence(root)
            output = Path(folder) / "blind"
            self.assertEqual(prepare_tracking_review(root, output, ["0000"], 2, 5, 44), 2)
            html = (output / "index.html").read_text(encoding="utf-8")
            model, _ = json.JSONDecoder().raw_decode(html.split("const model = ", 1)[1])
            self.assertEqual(set(model), {"edges", "tracks", "reviewFields", "reviewId"})
            self.assertTrue(all(set(frame) == {"image", "box", "wire", "reason"}
                                for clip in model["tracks"] for frame in clip["frames"]))
            self.assertFalse((output / "events.csv").exists())
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual([row["case_id"] for row in read_csv(output / "review.csv")],
                             [row["case_id"] for row in manifest["cases"]])
            second = Path(folder) / "second"
            prepare_tracking_review(root, second, ["0000"], 2, 5, 44)
            self.assertEqual((second / "index.html").read_bytes(), (output / "index.html").read_bytes())

    def test_events_do_not_bridge_missing_frames_or_combine_opposite_directions(self):
        rows = [TrackFrame(frame, True, normalized=(offset, 0, offset, 0))
                for frame, offset in enumerate((.3, .3, 0, .3, .3, -.3, -.3))]
        rows[2] = TrackFrame(2, False, "missing_image")
        self.assertEqual(track_events(7, rows, .2, .15, 3), [])

    def test_tracks_keep_dataset_identity_not_row_position(self):
        car = "Car 2 0 0 10 10 20 20 2 2 4 0 1 20 0"
        tracks = parse_tracks(f"2 7 {car}\n0 -1 DontCare\n0 7 {car}")
        self.assertEqual(tracks[7][0].object_id, 3)
        self.assertEqual(tracks[7][2].truncated, 2)
        with self.assertRaisesRegex(ValueError, "repeated Car track"):
            parse_tracks(f"0 7 {car}\n0 7 {car}")

    def test_export_preserves_gaps_and_groups_temporal_warnings(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "dataset"
            make_sequence(root)
            output = Path(folder) / "report"
            report = export_sequence(root, output, "0000", None, 0.2, 0.15, 3)
            self.assertEqual(report["statuses"], {"MEASURED": 23, "REVIEW": 5})
            self.assertEqual(report["events"], {"isolated": 1, "sustained": 1})
            rows = {(row["track_id"], row["frame_id"]): row for row in read_csv(output / "observations.csv")}
            self.assertGreater(float(rows["7", "000002"]["left_normalized"]), .20)
            self.assertLess(float(rows["7", "000004"]["right_normalized"]), -.15)
            self.assertEqual(rows["7", "000007"]["reason"], "missing_label")
            self.assertEqual(rows["15", "000007"]["status"], "MEASURED")
            self.assertEqual(rows["7", "000010"]["reason"], "missing_image")
            self.assertEqual(rows["7", "000011"]["reason"], "occluded=1")
            self.assertEqual(rows["7", "000012"]["reason"], "truncated=2")
            self.assertEqual(rows["7", "000013"]["segment_id"], "3")
            alerts = read_csv(output / "events.csv")
            self.assertEqual([(row["kind"], row["start_frame"], row["end_frame"]) for row in alerts],
                             [("isolated", "000002", "000002"), ("sustained", "000004", "000006")])
            self.assertIn("index.html#track=7&frame=2", (output / "index.html").read_text(encoding="utf-8"))
            self.assertEqual(len(list((output / "images").glob("*.png"))), 13)
            with self.assertRaises(FileExistsError):
                export_sequence(root, output, "0000", None, 0.2, 0.15, 3)


class TrackingEvaluationTests(unittest.TestCase):
    def test_budget_does_not_skip_uncertain_clips_and_one_event_crosses_two_clips(self):
        frame, temporal = "per_frame_iou", "temporal_edges"
        trials = [Trial("A1", ((1, 2),), {frame: Prediction(.8, ((1, 2),)), temporal: Prediction(4, ((1, 2),))}, "A"),
                  Trial("A2", ((3, 4),), {frame: Prediction(.7, ((3, 4),)), temporal: Prediction(3, ((3, 4),))}, "A"),
                  Trial("B", None, {frame: Prediction(.95, ((1, 3),)), temporal: Prediction(0, ())}, "B"),
                  Trial("C", (), {frame: Prediction(.5, ((1, 1),)), temporal: Prediction(0, ())}, "C")]
        report = compare(trials, .25)
        self.assertEqual(report["confirmed_events"], 1)
        self.assertEqual(report["methods"][frame]["uncertain_clips_opened"], 1)
        self.assertEqual(report["methods"][frame]["confirmed_events_in_opened_clips"], 0)
        self.assertEqual(report["methods"][temporal]["confirmed_events_in_opened_clips"], 1)
        self.assertEqual(report["methods"][frame]["localization"]["matched"], 1)
        self.assertEqual(report["methods"][frame]["localization"]["false_alarms"], [{"case_ids": ("C",), "frames": (1, 1)}])
        self.assertEqual(match_intervals(((1, 5),), ((1, 2), (3, 5))), ((0, 1),))

    def test_rejects_conflicts_invalid_intervals_and_sequence_leakage(self):
        clip = Clip("0000", 7, 1, 9)
        row = {**clip.identity(), "reason": "synthetic test", "reviewer": "QA", "verdict": MISMATCH}
        case_id = row["case_id"]
        with TemporaryDirectory() as folder:
            first, second = Path(folder) / "first.csv", Path(folder) / "second.csv"
            write_review(first, [{**row, "mismatch_ranges": "2-4"}])
            write_review(second, [{**row, "mismatch_ranges": "2-5"}])
            with self.assertRaisesRegex(ValueError, "conflicting"):
                load_verdicts([first, second], {case_id: clip})
            write_review(second, [{**row, "mismatch_ranges": "2-3;4-5"}])
            with self.assertRaisesRegex(ValueError, "must be merged"):
                load_verdicts([second], {case_id: clip})
            write_review(second, [{**row, "mismatch_ranges": "7-10"}])
            with self.assertRaisesRegex(ValueError, "outside the clip"):
                load_verdicts([second], {case_id: clip})
            split = Path(folder) / "split.json"
            split.write_text('{"calibration":["0000"],"evaluation":["0000"]}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "sequence leakage"):
                read_partitions(split, {"0000", "0001"})

    def test_manifest_partial_review_and_controlled_shifts_in_separate_partitions(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "dataset"
            make_sequence(root)
            # A second synthetic sequence lets the test verify partitioning without borrowing real labels.
            for zip_name in ("data_tracking_image_2.zip", "data_tracking_label_2.zip"):
                with ZipFile(root / zip_name, "a") as archive:
                    for member in archive.namelist():
                        new_member = member.replace("/0000/", "/0001/").replace("/0000.txt", "/0001.txt")
                        archive.writestr(new_member, archive.read(member))
            (root / "training/calib/0001.txt").write_bytes((root / "training/calib/0000.txt").read_bytes())
            blind = Path(folder) / "blind"
            prepare_tracking_review(root, blind, ["0000", "0001"], 6, 5, 44)
            manifest = blind / "manifest.json"
            pending = evaluate_tracking(root, manifest, [blind / "review.csv"], Path(folder) / "pending.json",
                                       Settings(), None, None)["partitions"]["pilot"]
            self.assertEqual(len(pending["pending_case_ids"]), 12)
            self.assertIsNone(pending["original"])

            reviews = Path(folder) / "synthetic-reviews.csv"
            identities = read_csv(blind / "review.csv")
            write_review(reviews, [{**row, "verdict": CLEAN if row["track_id"] == "15" else UNCERTAIN,
                                    "reviewer": "QA", "reason": "synthetic test"} for row in identities])
            pilot = evaluate_tracking(root, manifest, [reviews], Path(folder) / "pilot.json",
                                      Settings(), None, 1.4)
            self.assertEqual(set(pilot["partitions"]), {"pilot"})
            self.assertIsNone(pilot["split_sha256"])
            self.assertGreater(pilot["partitions"]["pilot"]["controlled_shifts"]["eligible_clean_clips"], 0)
            split = Path(folder) / "split.json"
            split.write_text('{"calibration":["0000"],"evaluation":["0001"]}', encoding="utf-8")
            report = evaluate_tracking(root, manifest, [reviews], Path(folder) / "result.json",
                                       Settings(budget=1), split, 1.4)
            for group, sequence in (("calibration", "0000"), ("evaluation", "0001")):
                part = report["partitions"][group]
                self.assertEqual(part["sequence_ids"], [sequence])
                self.assertEqual(part["original"]["confirmed_events"], 0)
                variants = part["controlled_shifts"]
                self.assertGreater(variants["eligible_clean_clips"], 0)
                self.assertEqual(variants["comparison"]["confirmed_events"], 2 * variants["eligible_clean_clips"])
                self.assertEqual(variants["comparison"]["methods"]["temporal_edges"]["localization"]["recall"], 1)

            # Calibration must not read held-out inputs, even when the manifest and review cover both.
            (root / "training/calib/0001.txt").unlink()
            calibration = evaluate_tracking(root, manifest, [reviews], Path(folder) / "calibration.json",
                                            Settings(), split, 1.4, "calibration")
            self.assertEqual(set(calibration["partitions"]), {"calibration"})
            with self.assertRaises(FileNotFoundError):
                evaluate_tracking(root, manifest, [reviews], Path(folder) / "holdout.json",
                                  Settings(), split, 1.4, "evaluation")


def write_review(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
