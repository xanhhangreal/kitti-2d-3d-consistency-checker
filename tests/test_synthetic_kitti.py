import json
import os
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest

from integration.synthetic_kitti.__main__ import apply_matrix, geometry, operation, recipes, transform
from kitti_checker.labels import Car
from kitti_checker.projection import EDGES


def test_camera_lidar_roundtrip_and_order():
    car = Car(6, 0, 0, (1, 2, 3, 4), (1.5, 1.7, 4.2), (2, 1, 15), .3)
    camera = geometry(car)
    calib = 'Tr_velo_to_cam: 0 -1 0 0 0 0 -1 0 1 0 0 0\nR0_rect: 1 0 0 0 1 0 0 0 1'
    matrix = transform(calib)
    lidar = apply_matrix(camera, np.linalg.inv(matrix))
    np.testing.assert_allclose(apply_matrix(lidar, matrix), camera, atol=1e-12)
    assert len(EDGES) == 12
    assert np.allclose(np.linalg.norm(camera[0] - camera[1]), car.dimensions[1])
    assert np.allclose(np.linalg.norm(camera[0] - camera[3]), car.dimensions[2])
    assert np.allclose(np.linalg.norm(camera[0] - camera[4]), car.dimensions[0])


def test_operations_and_seed():
    car = Car(2, 0, 0, (0, 0, 1, 1), (1.5, 1.7, 4.2), (2, 1, 15), .3)
    clean = geometry(car)
    before = clean.copy()
    moved = operation(clean, {'kind': 'translation', 'axis_index': 0, 'meters': .5})
    np.testing.assert_allclose(moved - clean, np.tile((.5, 0, 0), (8, 1)))
    scaled = operation(clean, {'kind': 'dimension', 'local_axis': 0, 'factor': 1.2})
    np.testing.assert_allclose(scaled.mean(axis=0), clean.mean(axis=0))
    rotated = operation(clean, {'kind': 'rotation', 'degrees': 45})
    np.testing.assert_allclose(rotated.mean(axis=0), clean.mean(axis=0))
    compound = list(recipes(42, '000008', 2))
    assert compound == list(recipes(42, '000008', 2))
    assert {kind for _, kind, _ in compound} == {'translation', 'dimension', 'rotation', 'vertical', 'compound'}
    np.testing.assert_array_equal(clean, before)


def test_all_signed_offsets_and_local_dimensions():
    specs = [ops[0] for _, family, ops in recipes(42, '000008', 6) if family == 'translation']
    for axis in 'xyz':
        values = [s['meters'] for s in specs if s['axis'] == axis]
        assert sorted(values) == [-1, -.5, -.25, -.1, .1, .25, .5, 1]
    car = Car(6, 0, 0, (0, 0, 8, 8), (2, 1.5, 4), (1, 1, 20), .7)
    clean = geometry(car)
    swap = operation(clean, {'kind': 'swap_width_length'})
    np.testing.assert_allclose(np.linalg.norm(swap[[3, 1, 4]] - swap[0], axis=1), [1.5, 4, 2])
    rotated = operation(clean, {'kind': 'rotation', 'degrees': 90})
    delta = clean - clean.mean(axis=0)
    np.testing.assert_allclose(rotated - clean.mean(axis=0), np.c_[-delta[:, 1], delta[:, 0], delta[:, 2]])


def test_depth_failure_retained():
    from integration.synthetic_kitti.__main__ import projection_status
    status = projection_status(np.zeros((8, 3)), np.eye(4), np.eye(3, 4))
    assert status == {'valid': False, 'reason': 'corner_depth_le_0.01_m', 'vertices_uv': None}


def test_real_source_replay_and_integrity(tmp_path):
    from integration.synthetic_kitti.__main__ import generate, reproduce, validate
    source = os.environ.get('KITTI_OBJECT_ROOT')
    if not source:
        pytest.skip('Set KITTI_OBJECT_ROOT to exercise genuine Object ZIPs')
    root, out = tmp_path / 'source', tmp_path / 'dataset'
    root.mkdir()
    # A partial extraction must not hide the second scan in the ZIP.
    for folder, ext in [('image_2', 'png'), ('label_2', 'txt'), ('calib', 'txt'), ('velodyne', 'bin')]:
        name = f'data_object_{folder}.zip'
        with ZipFile(Path(source) / name) as original, ZipFile(root / name, 'w') as subset:
            for fid in ('000008', '005238'):
                member = f'training/{folder}/{fid}.{ext}'
                data = original.read(member)
                subset.writestr(member, data)
                if folder == 'velodyne' and fid == '000008':
                    extracted = root / member
                    extracted.parent.mkdir(parents=True)
                    extracted.write_bytes(data)
    stats = generate(root, out, 2, 42, 0)
    assert stats['frames'] == 2
    sid = '000008-K6-translation-00'
    shard = out / 'corrupted' / f'{sid}.json'
    expected = json.loads(shard.read_text())
    assert expected['source']['object_id'] == 6
    with ZipFile(root / 'data_object_label_2.zip') as labels:
        fields = labels.read('training/label_2/000008.txt').decode().splitlines()[5].split()
    assert fields[0] == 'Car'
    assert expected['reference_2d']['bbox_xyxy'] == list(map(float, fields[4:8]))
    shard.write_text('{}')
    assert reproduce(out, sid) == expected
    with pytest.raises(ValueError, match='Shard differs'):
        validate(out)
    with pytest.raises(ValueError, match='nonempty'):
        generate(root, out, 2, 42, 0)
    assert shard.read_text() == '{}'
