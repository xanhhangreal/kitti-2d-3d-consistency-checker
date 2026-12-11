import numpy as np
import pytest
from kitti_checker.cuboid_geometry import validate_cuboid, FACES, AXIS_EDGES
from kitti_checker.labels import Car
from kitti_checker.projection import camera_corners
from kitti_checker.lidar_projection import measure_vertices
from kitti_checker.corruption_contract import validate_operations,replay_operations
from kitti_checker.synthetic_dataset import validate_source_path

CAL='P2: 100 0 50 0 0 100 50 0 0 0 1 0\nTr_velo_to_cam: 1 0 0 0 0 1 0 0 0 0 1 0\nR0_rect: 1 0 0 0 1 0 0 0 1'


@pytest.mark.parametrize('dims',[(1.5,1.7,4.2),(.05,.1,.2),(20,30,40)])
@pytest.mark.parametrize('angle',[0,.3,1.5])
def test_valid_rotated_tilted_and_calibration_roundtrip(dims,angle):
    p=camera_corners(Car(1,0,0,(0,0,10,10),dims,(2,1,100),angle))
    c,s=np.cos(.23),np.sin(.23)
    tilt=np.array([[1,0,0],[0,c,-s],[0,s,c]])
    rounded=np.round(tilt,7)
    for q in (p,p@tilt.T,p@np.linalg.inv(rounded).T,(p@np.linalg.inv(rounded).T)@rounded.T):
        np.testing.assert_array_equal(validate_cuboid(q),q)
    assert len(FACES)==6 and sum(map(len,AXIS_EDGES))==12


@pytest.mark.parametrize('kind',['duplicate','deformed','order','nan','inf','degenerate','shear'])
def test_invalid_geometry_never_scores(kind):
    p=camera_corners(Car(1,0,0,(0,0,10,10),(2,2,4),(0,1,20),.2))
    if kind=='duplicate':p[1]=p[0]
    if kind=='deformed':p[0]+=[.1,.2,.3]
    if kind=='order':p[[1,2]]=p[[2,1]]
    if kind=='nan':p[0,0]=np.nan
    if kind=='inf':p[0,0]=np.inf
    if kind=='degenerate':p[:,1]=0
    if kind=='shear':p[:,0]+=.1*p[:,1]
    with pytest.raises(ValueError):validate_cuboid(p)
    result=measure_vertices(p,(0,0,100,100),100,100,CAL)
    assert not result.geometry_valid and not result.projection_valid
    assert result.consistency_score is None and result.geometry_reason


def test_outside_image_is_not_invalid_geometry():
    p=camera_corners(Car(1,0,0,(0,0,10,10),(2,2,4),(100,1,20),.2))
    m=measure_vertices(p,(0,0,10,10),100,100,CAL)
    assert m.geometry_valid and m.projection_valid and m.iou is None
    assert m.geometry_reason=='empty_projected_bbox'


@pytest.mark.parametrize('path',['C:/dataset/training/image_2/000001.png','/training/image_2/000001.png',
    '//host/share/training/image_2/000001.png','C:training/image_2/000001.png',
    '../training/image_2/000001.png','..\\training\\image_2\\000001.png',
    'training/image_2/000002.png','training/image_3/000001.png','data_object_calib.zip!/training/image_2/000001.png'])
def test_path_contract(path):
    with pytest.raises(ValueError,match='image_path'):
        validate_source_path(path,'image_path','image_2','000001','png')


@pytest.mark.parametrize('op',[{},dict(kind='unknown'),dict(kind='translation',axis='x',axis_index=0,meters=float('nan')),
    dict(kind='vertical',axis='x',axis_index=0,meters=.1),dict(kind='dimension',axis='length',local_axis=0,factor=0),
    dict(kind='rotation',degrees=float('inf'))])
def test_bad_operations(op):
    with pytest.raises(ValueError):validate_operations(dict(type='translation',seed=42,operations=[op]),42)


def test_operations_replay_noncommutative_and_input_unchanged():
    p=camera_corners(Car(1,0,0,(0,0,10,10),(2,2,4),(0,1,20),.2));before=p.copy()
    ops=[dict(kind='rotation',degrees=30),dict(kind='dimension',local_axis=0,axis='length',factor=1.2)]
    validate_operations(dict(type='compound',seed=42,operations=ops),42)
    q=replay_operations(p,ops)
    validate_cuboid(q)
    np.testing.assert_array_equal(p,before)
    assert np.linalg.norm(q[3]-q[0])==pytest.approx(4.8)
