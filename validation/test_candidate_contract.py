"""Extra release-gate tests; M44_CANDIDATE points to a read-only candidate tree."""
import copy
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(os.environ['M44_CANDIDATE']).resolve()))

import numpy as np
import pytest
from kitti_checker.labels import Car, parse_p2
from kitti_checker.projection import camera_corners, envelope
from kitti_checker.lidar_projection import measure_vertices, project_velodyne
from kitti_checker.synthetic_dataset import load_dataset
from kitti_checker.synthetic_eval import metrics, select_threshold
from kitti_checker.scoring import classify
from kitti_checker.reprojection_eval import evaluate

CAL = ('P2: 100 0 50 0 0 100 50 0 0 0 1 0\n'
       'Tr_velo_to_cam: 0 -1 0 0 0 0 -1 0 1 0 0 0\n'
       'R0_rect: 1 0 0 0 1 0 0 0 1')
CAR = Car(1, 0, 0, (20, 20, 80, 80), (2, 2, 4), (0, 1, 15), 0)


def vertices():
    p = camera_corners(CAR)
    return np.column_stack((p[:, 2], -p[:, 0], -p[:, 1]))


@pytest.mark.parametrize('change', ['one_corner', 'wrong_order', 'duplicate_corner'])
def test_malformed_cuboid_is_review_not_scored(change):
    points = vertices()
    if change == 'one_corner':
        points[0] += [0.4, 0.2, 0.1]
    elif change == 'wrong_order':
        points[[1, 2]] = points[[2, 1]]
    else:
        points[1] = points[0]
    result = measure_vertices(points, CAR.bbox_2d, 100, 100, CAL)
    assert result.iou is None, f'{change}: malformed vertices received IoU={result.iou}'
    assert classify(CAR, result, .85)[0] == 'REVIEW'


@pytest.mark.parametrize('depth', [-1.0, 0.0, .005, .01])
def test_depth_guard_keeps_invalid(depth):
    points = vertices()
    points[0, 0] = depth
    result = measure_vertices(points, CAR.bbox_2d, 100, 100, CAL)
    assert result.iou is None
    assert 'depth' in result.geometry_reason


@pytest.mark.parametrize('calibration', ['', CAL.replace('R0_rect:', 'missing:'),
                                       CAL.replace('Tr_velo_to_cam:', 'missing:')])
def test_missing_calibration_has_review_reason(calibration):
    result = measure_vertices(vertices(), CAR.bbox_2d, 100, 100, calibration)
    assert result.iou is None
    assert result.geometry_reason
    assert classify(CAR, result, .85)[0] == 'REVIEW'


def test_all_alarm_outcomes_and_rates():
    rows = [dict(eligible=True, is_corrupted=p, iou=i, projection_valid=True)
            for p, i in [(True,.2), (True,.8), (False,.3), (False,.9)]]
    result = metrics(rows, .5)
    assert {k:result[k] for k in ('tp','fp','fn','tn')} == dict(tp=1,fp=1,fn=1,tn=1)
    assert [result[k] for k in ('precision','recall','f1','fpr')] == [.5]*4
    rows[0]['eligible'] = False
    assert metrics(rows,.5)['fn'] == 2
    assert metrics(rows,.5)['review'] == 1


def test_threshold_is_validation_only_and_test_labels_cannot_influence_it():
    validation = [dict(eligible=True,is_corrupted=p,iou=i,split='validation')
                  for p,i in [(True,.4),(False,.8)]]
    threshold, _ = select_threshold(validation)
    assert threshold == .41
    with pytest.raises(ValueError):
        select_threshold(validation + [dict(validation[0],split='test')])
    assert select_threshold(validation)[0] == threshold


@pytest.mark.parametrize('threshold,status', [('equal','PASS'),(1.0,'FLAG'),(None,'REVIEW')])
def test_score_and_status_share_documented_iou(threshold,status):
    result = measure_vertices(vertices(), CAR.bbox_2d, 100, 100, CAL)
    # Set a reference box whose area is twice the projected box, same center.
    box = envelope(project_velodyne(vertices(),CAL))
    gt = (box[0]-(box[2]-box[0])/2,box[1],box[2]+(box[2]-box[0])/2,box[3])
    result = measure_vertices(vertices(), gt, 100, 100, CAL)
    assert result.iou == pytest.approx(.5)
    if threshold == 'equal':
        threshold = result.iou  # exact equality, not rounded decimal .5
    assert classify(CAR,result,threshold)[0] == status


def test_independent_reprojection_is_na_without_accepted_visible_points():
    point = dict(frame_id='000001',point_id='a',xyz_velodyne=[15,0,0],u_reference=50,v_reference=50,
                 visibility='occluded',confidence=.99,annotator_id='qa',adjudication_status='accepted',
                 reference_source='independent_manual',landmark_kind='lidar_physical_point')
    result = evaluate([point],{'000001':CAL})
    assert result['valid'] == 0 and result['rejected'] == 1
    assert result['mean'] is result['median'] is result['p95'] is None


def write_minimal(folder, path_prefix='', operations=None):
    source = dict(dataset='KITTI_Object',frame_id='000001',object_id=1,label_line_index=1)
    for key,mod,ext in [('image_path','image_2','png'),('label_path','label_2','txt'),
                        ('calibration_path','calib','txt'),('lidar_path','velodyne','bin')]:
        source[key] = f'{path_prefix}training/{mod}/000001.{ext}'
    row = dict(schema_version='m44.synthetic.kitti.v1',sample_id='000001-K1-clean',source=source,
               coordinate_frame='VELODYNE',unit='meter',reference_2d=dict(bbox_xyxy=[20,20,80,80],width=100,height=100),
               quality=dict(occluded=0,truncated=0,group='clean_easy'),kitti_label={},split='validation',
               is_corrupted=False,corruption=None,projection=dict(valid=True),
               **{key:dict(vertices_xyz=vertices().tolist()) for key in ('camera_cuboid','clean_cuboid','corrupted_cuboid')})
    rows = [row]
    if operations is not None:
        changed = copy.deepcopy(row)
        changed.update(sample_id='000001-K1-translation-00',is_corrupted=True,
                       corruption=dict(type='translation',seed=42,operations=operations))
        rows.append(changed)
    (folder/'manifest.json').write_text(json.dumps(dict(schema_version=row['schema_version'],frames=['000001'],
                                                       splits={'000001':'validation'},seed=42)))
    (folder/'samples.jsonl').write_text('\n'.join(json.dumps(r) for r in rows))


@pytest.mark.parametrize('prefix', ['C:/dataset/', '/dataset/'])
def test_schema_rejects_nonrelative_source_paths(tmp_path,prefix):
    write_minimal(tmp_path,path_prefix=prefix)
    with pytest.raises(ValueError):
        load_dataset(tmp_path)


@pytest.mark.parametrize('operations', [[{}], [dict(kind='unknown')]])
def test_schema_rejects_uninterpretable_error_metadata(tmp_path,operations):
    write_minimal(tmp_path,operations=operations)
    with pytest.raises(ValueError):
        load_dataset(tmp_path)
