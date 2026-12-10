import unittest

import numpy as np

from integration.lidar_point_evidence import camera_points, inside_cuboid, visible_pixels
from kitti_checker.labels import Car


class PointEvidenceTests(unittest.TestCase):
    def test_rectifies_after_velo_transform_and_ignores_reflectance(self):
        scan = np.array([[1, 2, 3, 0.75]], dtype='<f4').tobytes()
        calibration = ('Tr_velo_to_cam: 0 -1 0 10 1 0 0 -3 0 0 1 5\n'
                       'R0_rect: 0 0 1 0 1 0 -1 0 0')
        np.testing.assert_allclose(camera_points(scan, calibration), [[8, -2, -8]])
        with self.assertRaisesRegex(ValueError, 'Velodyne records'):
            camera_points(scan[:-1], calibration)

    def test_rotated_cuboid_uses_bottom_center_and_correct_yaw_sign(self):
        car = Car(1, 0, 0, (0, 0, 10, 10), (2, 1, 6), (4, 2, 10), np.pi / 4)
        points = np.array([[5.5, 1, 8.5], [5.5, 1, 11.5], [4, 2.1, 10], [4, -0.1, 10]])
        np.testing.assert_array_equal(inside_cuboid(points, car), [True, False, False, False])

    def test_pixel_selection_preserves_point_indices_and_uses_p2_translation(self):
        points = np.array([[0, 0, -1], [1, 2, 2], [-8, 0, 2], [10, 0, 2]])
        p2 = np.array([[2, 0, 0, 2], [0, 2, 0, 0], [0, 0, 1, 0]])
        indices, pixels = visible_pixels(points, p2, 3, 3)
        np.testing.assert_array_equal(indices, [1])
        np.testing.assert_allclose(pixels, [[2, 2]])
