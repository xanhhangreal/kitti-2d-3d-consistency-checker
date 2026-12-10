import tempfile
from pathlib import Path
from unittest import TestCase
from zipfile import ZipFile

from integration.cvat_demo_fixture import generate
from kitti_checker.labels import parse_cars


class CvatDemoFixtureTests(TestCase):
    def test_generated_zip_matches_report_and_injected_truth(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            report = generate(output)
            rows = report['cases']
            self.assertEqual([row['status'] for row in rows], ['PASS', 'FLAG', 'FLAG', 'FLAG', 'PASS', 'FLAG'])
            self.assertEqual(report['synthetic_mismatch_recall'], 4 / 5)
            self.assertGreater(rows[4]['vertex_reprojection_error_px'], 0)
            self.assertEqual(rows[5]['vertex_reprojection_error_px'], 0)
            self.assertGreater(report['baseline_vertex_reprojection_error_px'], 0)
            self.assertIsNone(report['real_data_mismatch_recall'])
            self.assertTrue((output / 'index.html').is_file())
            with ZipFile(output / 'task-images.zip') as images, ZipFile(output / 'kitti-source.zip') as sources:
                self.assertEqual(len(images.namelist()), 6)
                for row in rows:
                    frame = row['frame']
                    self.assertTrue(images.read(f'{frame}.png').startswith(b'\x89PNG'))
                    car, = parse_cars(sources.read(f'training/label_2/{frame}.txt').decode())
                    self.assertEqual(car.object_id, 1)
                    self.assertEqual(car.occluded, 0)
                    self.assertEqual(car.location[0], 1 if frame == '900008' else 2 if frame == '910008' else 0)
