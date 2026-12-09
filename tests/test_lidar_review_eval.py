from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from integration.lidar_qc import REVIEW_FIELDS, write_csv
from integration.lidar_review_eval import evaluate, load_verdicts
from kitti_checker.evaluation import CLEAN, MISMATCH, UNCERTAIN


class LidarReviewEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {'case_id': 'A-000123-1', 'batch': 'A', 'frame_id': '000123', 'cuboid_id': 'D0',
             'object_id': 'K1', 'suggested_object_id': '', 'iou': '0.4', 'status': 'Cảnh báo lệch'},
            {'case_id': 'A-000123-2', 'batch': 'A', 'frame_id': '000123', 'cuboid_id': 'D1',
             'object_id': 'K2', 'suggested_object_id': '', 'iou': '0.9', 'status': 'Đạt'},
            {'case_id': 'A-000123-3', 'batch': 'A', 'frame_id': '000123', 'cuboid_id': 'D2',
             'object_id': '', 'suggested_object_id': '', 'iou': '', 'status': 'Ngoài ảnh'},
        ]
        self.scores = {row['case_id']: row for row in self.rows}

    def test_partial_review_does_not_publish_metrics(self):
        report = evaluate(self.rows, {self.rows[0]['case_id']: (MISMATCH, 'test', 'QA')})
        self.assertEqual(report['confirmed_outcomes']['tp'], 1)
        self.assertEqual(report['scored_pairs_pending'], 1)
        self.assertIsNone(report['precision'])
        self.assertIsNone(report['mismatch_recall'])

    def test_uncertain_and_unscored_cases_do_not_enter_metrics(self):
        reviews = {row['case_id']: (verdict, 'test', 'QA') for row, verdict in
                   zip(self.rows, (MISMATCH, UNCERTAIN, MISMATCH))}
        report = evaluate(self.rows, reviews)
        self.assertEqual(report['precision'], 1)
        self.assertEqual(report['mismatch_recall'], 1)
        self.assertEqual(report['scored_pairs_uncertain'], 1)
        self.assertEqual(report['reviews_on_unscored_cases'], 1)

    def test_rejects_mismatched_case_identity_and_conflicting_reviews(self):
        with TemporaryDirectory() as folder:
            first, second = Path(folder) / 'first.csv', Path(folder) / 'second.csv'
            row = {**self.rows[0], 'verdict': CLEAN, 'reason': 'test', 'reviewer': 'QA'}
            write_csv(first, REVIEW_FIELDS, [row])
            write_csv(second, REVIEW_FIELDS, [{**row, 'object_id': 'K9'}])
            with self.assertRaisesRegex(ValueError, 'does not match'):
                load_verdicts([first, second], self.scores)
            write_csv(second, REVIEW_FIELDS, [{**row, 'verdict': MISMATCH}])
            with self.assertRaisesRegex(ValueError, 'conflicting verdicts'):
                load_verdicts([first, second], self.scores)


if __name__ == '__main__':
    unittest.main()
