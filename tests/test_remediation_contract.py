import copy
import json
import numpy as np
import pytest
from kitti_checker.corruption_contract import replay_operations
from kitti_checker.labels import Car
from kitti_checker.projection import camera_corners
from kitti_checker.synthetic_dataset import load_dataset
from kitti_checker.verified_dataset import read_reference


def fixture(tmp_path):
    points=camera_corners(Car(1,0,0,(1,1,10,10),(2,2,4),(0,1,20),.2)).tolist()
    source=dict(frame_id='000001',object_id=1,label_line_index=1,dataset='KITTI_Object')
    for key,mod,ext in [('image_path','image_2','png'),('lidar_path','velodyne','bin'),('calibration_path','calib','txt'),('label_path','label_2','txt')]:
        source[key]=f'training/{mod}/000001.{ext}'
    clean=dict(schema_version='m44.synthetic.kitti.v1',coordinate_frame='VELODYNE',unit='meter',source=source,
        reference_2d=dict(bbox_xyxy=[1,1,10,10],width=100,height=100),quality=dict(occluded=0,truncated=0),
        kitti_label={},split='validation',sample_id='000001-K1-clean',is_corrupted=False,corruption=None,
        **{field:dict(vertices_xyz=points) for field in ('clean_cuboid','corrupted_cuboid','camera_cuboid')})
    corrupt=copy.deepcopy(clean);ops=[dict(kind='translation',axis='x',axis_index=0,meters=.5)]
    corrupt.update(sample_id='000001-K1-translation-00',is_corrupted=True,corruption=dict(type='translation',seed=42,operations=ops))
    corrupt['corrupted_cuboid']['vertices_xyz']=replay_operations(points,ops).tolist()
    (tmp_path/'manifest.json').write_text(json.dumps(dict(schema_version=clean['schema_version'],frames=['000001'],splits={'000001':'validation'},seed=42)))
    return [clean,corrupt]


@pytest.mark.parametrize('change',['none','unchanged_vertices','wrong_translation','false_family','reversed_axis','wrong_unit','extra_unit','missing_parameter'])
def test_replay_metadata_agreement(tmp_path,change):
    rows=fixture(tmp_path);c=rows[1]
    if change=='unchanged_vertices':c['corrupted_cuboid']=copy.deepcopy(c['clean_cuboid'])
    if change=='wrong_translation':c['corrupted_cuboid']['vertices_xyz'][0][1]+=.1
    if change=='false_family':c['corruption']['type']='rotation'
    if change=='reversed_axis':c['corruption']['operations'][0]['axis']='z'
    if change=='wrong_unit':c['unit']='centimeter'
    if change=='extra_unit':c['corruption']['operations'][0]['unit']='centimeter'
    if change=='missing_parameter':del c['corruption']['operations'][0]['meters']
    (tmp_path/'samples.jsonl').write_text('\n'.join(map(json.dumps,rows)))
    if change=='none':assert len(load_dataset(tmp_path)[1])==2
    else:
        with pytest.raises(ValueError):load_dataset(tmp_path)


def test_reference_resolve_refuses_root_escape(tmp_path):
    root=tmp_path/'dataset';root.mkdir();outside=tmp_path/'not-data.txt';outside.write_text('outside')
    with pytest.raises(ValueError,match='escapes'):read_reference(root,'../not-data.txt')
    with pytest.raises(FileNotFoundError):read_reference(root,'missing.png')
