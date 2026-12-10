from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from integration.lidar_match_audit import attach_targets, finding, verify_replay
from integration.lidar_qc import ROW_FIELDS, save_results
from kitti_checker.evaluation import CLEAN, UNCERTAIN


class LidarMatchAuditTests(unittest.TestCase):
    def setUp(self):
        self.frame = {'batch': 'A', 'frameId': '000123'}
        self.clear = {'batch': 'A', 'frame_id': '000123', 'cuboid_id': '', 'iou': '',
                      'occluded': '0', 'truncated': '0', 'object_id': 'K1'}

    def test_only_unpaired_visible_boxes_with_a_clear_verdict_are_selected(self):
        scores = {
            'keep': self.clear,
            'uncertain': {**self.clear, 'object_id': 'K2'},
            'obscured': {**self.clear, 'object_id': 'K3', 'occluded': '1'},
            'scored': {**self.clear, 'object_id': 'K4', 'cuboid_id': 'D0', 'iou': '0'},
        }
        verdicts = {case: (CLEAN if case != 'uncertain' else UNCERTAIN, 'test', 'QA') for case in scores}
        attach_targets([self.frame], scores, verdicts)
        self.assertEqual(self.frame['auditObjectIds'], ['K1'])

    def test_separates_low_2d_overlap_from_3d_gate_and_replay_assignment(self):
        outside = {'within_3d_gate': False, 'paired_object_id': 'K2'}
        paired = {'within_3d_gate': True, 'paired_object_id': 'K2'}
        unresolved = {'within_3d_gate': True, 'paired_object_id': None}
        self.assertEqual(finding(0, []), 'no_visible_projection')
        self.assertEqual(finding(2, []), 'no_overlap_or_3d_candidate')
        self.assertEqual(finding(2, [outside]), 'overlap_outside_3d_gate')
        self.assertEqual(finding(2, [outside, paired]), 'eligible_cuboids_paired_elsewhere')
        self.assertEqual(finding(2, [paired, unresolved]), 'eligible_cuboid_unresolved')

    def test_rejects_replay_when_qc_rows_have_changed(self):
        row = dict.fromkeys(ROW_FIELDS)
        row.update(case_id='A-000123-1', batch='A', frame_id='000123', object_id='K1',
                   iou=0.0, truncated=0.0, occluded=0, status='Cảnh báo lệch')
        baseline = {field: '' if value is None else str(value) for field, value in row.items()}
        results = [{**self.frame, 'rows': [row]}]
        verify_replay(results, {row['case_id']: baseline})
        changed = {**baseline, 'iou': '0.1'}
        with self.assertRaisesRegex(ValueError, 'field iou'):
            verify_replay(results, {row['case_id']: changed})

    def test_never_embeds_match_evidence_in_blind_packet(self):
        frame = {**self.frame, 'width': 32, 'height': 16, 'projections': [], 'bboxes': [], 'rows': [],
                 'matchEvidence': [{'iou_2d': 0.82, 'replay_status': 'Cảnh báo lệch'}]}
        with TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            output = Path(folder) / 'run'
            save_results(output, [frame], {}, {'A': {}})
            packet = json.loads((output / 'cvat-review-A.json').read_text(encoding='utf-8'))
            self.assertNotIn('matchEvidence', packet['frames'][0])
            self.assertNotIn('replay_status', (output / 'review.html').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
