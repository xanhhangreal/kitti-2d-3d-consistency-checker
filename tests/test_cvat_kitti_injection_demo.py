import hashlib
from pathlib import Path
import tempfile
from unittest import TestCase
from zipfile import ZipFile

import cv2
import numpy as np

from integration.cvat_kitti_injection_demo import INJECTIONS, generate, patched_label
from kitti_checker.labels import Car, parse_cars, parse_p2
from kitti_checker.projection import envelope, project_car
from kitti_checker.scoring import classify, measure


class KittiInjectionDemoTests(TestCase):
    def test_only_selected_field_changes(self):
        original = ('DontCare -1\n' * 5 +
                    'Car 0.00 0 0 10 20 30 40 1.5 1.6 3.0 2.0 1.5 20.0 0.1\n')
        car = Car(6, 0, 0, (10, 20, 30, 40), (1.5, 1.6, 3), (3, 1.5, 20), .1)
        changed = patched_label(original, 6, Car(6, 0, 0, (10, 20, 30, 40), (1.5, 1.6, 3), (2, 1.5, 20), .1), car)
        self.assertEqual(original.splitlines()[:5], changed.splitlines()[:5])
        before = original.splitlines()[5].split()
        after = changed.splitlines()[5].split()
        self.assertEqual([index for index in range(15) if before[index] != after[index]], [11])

    def test_real_data_pipeline_copies_media_and_calibration_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'dataset'
            for folder in ('image_2', 'label_2', 'calib'):
                (root / 'training' / folder).mkdir(parents=True)
            p2 = np.array([[700., 0., 621., 0.], [0., 700., 180., 0.], [0., 0., 1., 0.]])
            seed = Car(6, 0, 0, (0., 0., 1., 1.), (1.6, 1.7, 4.), (0., 1.6, 20.), .1)
            bbox = envelope(project_car(seed, p2))
            label = 'DontCare -1\n' * 5 + 'Car 0 0 0 ' + ' '.join(f'{value:.9f}' for value in (
                *bbox, *seed.dimensions, *seed.location, seed.rotation_y)) + '\n'
            calib = 'P2: ' + ' '.join(f'{value:g}' for value in p2.flat) + '\n'
            _, png = cv2.imencode('.png', np.zeros((375, 1242, 3), dtype=np.uint8))
            image = png.tobytes()
            (root / 'training/image_2/000008.png').write_bytes(image)
            (root / 'training/label_2/000008.txt').write_text(label, encoding='utf-8')
            (root / 'training/calib/000008.txt').write_text(calib, encoding='utf-8')
            original_calib = (root / 'training/calib/000008.txt').read_bytes()
            out = Path(directory) / 'out'
            report = generate(root, out)
            self.assertEqual(len(report['cases']), len(INJECTIONS))
            self.assertEqual(report['injected_cases'], len(INJECTIONS) - 1)
            self.assertEqual(report['source_sha256']['image_2'], hashlib.sha256(image).hexdigest())
            self.assertIsNone(report['real_world_mismatch_recall'])
            with ZipFile(out / 'task-images.zip') as images, ZipFile(out / 'kitti-source.zip') as sources:
                for row in report['cases']:
                    frame = row['demo_frame']
                    self.assertEqual(images.read(f'{frame}.png'), image)
                    self.assertEqual(sources.read(f'training/calib/{frame}.txt'), original_calib)
                    source_label = sources.read(f'training/label_2/{frame}.txt').decode()
                    other_lines = source_label.splitlines()[:5]
                    self.assertEqual(other_lines, label.splitlines()[:5])
                    car, = parse_cars(source_label)
                    result = measure(car, parse_p2(original_calib.decode()), 1242, 375)
                    self.assertEqual(classify(car, result, .85)[0], row['status'])
                    self.assertAlmostEqual(result.iou, row['consistency_score'])
            self.assertEqual((out / 'camera.png').read_bytes(), image)
