from dataclasses import replace
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from kitti_checker.dataset import Frame
from kitti_checker.evaluation import CLEAN, MISMATCH, UNCERTAIN, Reviewed, perturbations, prepare_sample, read_splits, select_threshold, summary
from kitti_checker.labels import Car, parse_cars, parse_p2
from kitti_checker.projection import ProjectionError, project_car, project_points
from kitti_checker.scoring import Measurement, box_metrics, classify, measure


CAMERA = np.array([[100, 0, 50, 0], [0, 100, 50, 0], [0, 0, 1, 0]])
CAR = Car(1, 0.0, 0, (25, 25, 75, 50), (2, 2, 4), (0, 0, 9), 0.0)


class PilotTests(unittest.TestCase):
    def test_label_line_number_and_projection_matrix(self):
        labels = "DontCare\n\nCar 0 0 -0.3 25 25 75 50 2 2 4 0 0 9 0\nVan\n"
        self.assertEqual(parse_cars(labels), [replace(CAR, object_id=3)])
        np.testing.assert_array_equal(parse_p2("P0: 1\nP2: 100 0 50 0 0 100 50 0 0 0 1 0"), CAMERA)

    def test_projection_and_rejection(self):
        np.testing.assert_allclose(project_points(np.array([[1, 0, 10]]), CAMERA), [[60, 50]])
        with self.assertRaisesRegex(ProjectionError, "corner_depth"):
            project_points(np.array([[1, 0, 0.01]]), CAMERA)
        with self.assertRaisesRegex(ProjectionError, "denominator"):
            project_points(np.array([[1, 0, 10]]), -CAMERA)

    def test_boxes_and_statuses(self):
        self.assertEqual(box_metrics((0, 0, 10, 10), (0, 0, 10, 10)), (1, (0, 0, 0, 0)))
        self.assertEqual(box_metrics((0, 0, 10, 10), (10, 0, 20, 10)), (0, (10, 0, 10, 0)))
        clipped = measure(replace(CAR, bbox_2d=(25, 25, 110, 80)), CAMERA, 70, 45)
        self.assertEqual(clipped.iou, 1)
        self.assertEqual(classify(CAR, clipped, 1)[0], "PASS")
        self.assertEqual(classify(CAR, clipped, None), ("REVIEW", "threshold_not_calibrated"))
        invalid = measure(replace(CAR, bbox_2d=(120, 1, 140, 5)), CAMERA, 100, 100)
        self.assertIsNone(invalid.iou)
        self.assertEqual(classify(CAR, invalid, 1)[0], "REVIEW")

    def test_calibration_and_holdout_bookkeeping(self):
        def reviewed(object_id, verdict, iou, occluded=0):
            car = replace(CAR, object_id=object_id, occluded=occluded)
            return Reviewed("000001", car, Measurement(iou=iou), verdict, "fixture", "fixture")

        rows = [reviewed(1, MISMATCH, 0.3), reviewed(2, CLEAN, 0.7),
                reviewed(3, MISMATCH, 0.2, occluded=1), reviewed(4, UNCERTAIN, 0.4)]
        threshold = select_threshold(rows)
        self.assertEqual(threshold, math.nextafter(0.3, 1.0))
        report = summary(rows, threshold)
        self.assertEqual((report["precision"], report["mismatch_recall"], report["review_rate"]), (1, 0.5, 0.25))
        self.assertEqual(report["low_iou_vs_random"]["low_iou_found"], 1)
        self.assertEqual(report["ineligible_confirmed_mismatches"], 1)
        self.assertIsNone(select_threshold([rows[1]]))
        self.assertIsNone(select_threshold([rows[1], rows[2]]))
        self.assertIsNone(select_threshold([
            rows[0], replace(rows[1], car=replace(rows[1].car, occluded=1))
        ]))
        self.assertIsNone(select_threshold([
            replace(rows[0], result=Measurement(iou=1.0)), rows[1]
        ]))
        self.assertIsNone(summary([rows[1]], threshold)["mismatch_recall"])

    def test_yaw_half_turn_preserves_envelope(self):
        changes = {(kind, amount): changed for kind, amount, _, changed in perturbations(CAR)}
        half_turn = changes["yaw", 180]
        self.assertEqual(len(changes), 11)
        self.assertEqual(half_turn.bbox_2d, CAR.bbox_2d)
        actual = project_car(half_turn, CAMERA)
        original = project_car(CAR, CAMERA)
        np.testing.assert_allclose(actual.min(axis=0), original.min(axis=0))
        np.testing.assert_allclose(actual.max(axis=0), original.max(axis=0))

    def test_new_sample_excludes_prior_batch_and_preserves_output(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            prior = base / "prior"
            prior.mkdir()
            (prior / "splits.csv").write_text(
                "frame_id,split,seed\n000001,calibration,44\n000002,evaluation,44\n", encoding="utf-8"
            )
            output = base / "new"
            population = [f"{index:06d}" for index in range(1, 9)]
            with (patch("kitti_checker.evaluation.training_ids", return_value=population),
                  patch("kitti_checker.evaluation.load_frame"),
                  patch("kitti_checker.evaluation.parse_cars", return_value=[]),
                  patch("kitti_checker.evaluation.parse_p2"),
                  patch("kitti_checker.evaluation.write_blind_review") as render):
                prepare_sample(base, output, 2, 2, 45, [prior])
                selected = read_splits(output / "splits.csv")
                self.assertEqual(len(selected), 4)
                self.assertFalse({"000001", "000002", "000008"} & selected.keys())
                self.assertEqual(render.call_count, 4)
                prepare_sample(base, output, 2, 2, 45, [prior])
                self.assertEqual(read_splits(output / "splits.csv"), selected)
                with self.assertRaisesRegex(ValueError, "different split manifest"):
                    prepare_sample(base, output, 1, 3, 45, [prior])
                self.assertEqual(read_splits(output / "splits.csv"), selected)

    def test_sample_rejects_occupied_output_without_manifest(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            output = base / "new"
            output.mkdir()
            marker = output / "keep.txt"
            marker.write_text("keep", encoding="utf-8")
            with patch("kitti_checker.evaluation.training_ids", return_value=[
                "000001", "000002", "000003", "000004"
            ]), patch("kitti_checker.evaluation.load_frame") as load:
                with self.assertRaisesRegex(ValueError, "not empty"):
                    prepare_sample(base, output, 2, 2, 45)
                load.assert_not_called()
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_interrupted_sample_reuses_manifest_and_preserves_review(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            output = base / "sample"
            frames = {
                frame_id: Frame(frame_id, np.zeros((100, 100, 3), dtype=np.uint8),
                                "Car 0 0 0 25 25 75 50 2 2 4 0 0 9 0\n",
                                "P2: 100 0 50 0 0 100 50 0 0 0 1 0\n", {})
                for frame_id in ("000001", "000002")
            }
            with (patch("kitti_checker.evaluation.training_ids", return_value=list(frames)),
                  patch("kitti_checker.evaluation.load_frame") as load):
                saved = []

                def interrupt(_, frame_id):
                    if saved:
                        raise OSError("simulated interruption")
                    saved.append(frame_id)
                    return frames[frame_id]

                load.side_effect = interrupt
                with self.assertRaisesRegex(OSError, "simulated interruption"):
                    prepare_sample(base, output, 1, 1, 45)
                manifest = output / "splits.csv"
                assignment = read_splits(manifest)
                self.assertEqual(set(assignment), set(frames))
                self.assertFalse((output / "index.html").exists())
                review = output / saved[0] / "review" / "review.csv"
                verdict = f"frame_id,object_id,verdict,reason,reviewer\n{saved[0]},1,{CLEAN},ok,test\n"
                review.write_text(verdict, encoding="utf-8")

                load.side_effect = lambda _, frame_id: frames[frame_id]
                prepare_sample(base, output, 1, 1, 45)
                self.assertEqual(read_splits(manifest), assignment)
                self.assertEqual(review.read_text(encoding="utf-8"), verdict)
                self.assertTrue((output / "index.html").is_file())
                for frame_id in frames:
                    self.assertTrue((output / frame_id / "review" / "review.csv").is_file())
