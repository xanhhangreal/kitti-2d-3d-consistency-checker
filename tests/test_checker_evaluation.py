import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from kitti_checker.lidar_projection import project_velodyne, measure_vertices, to_camera
from kitti_checker.projection import camera_corners, project_car, ProjectionError
from kitti_checker.labels import Car, parse_p2
from kitti_checker.synthetic_dataset import load_dataset
from kitti_checker.synthetic_eval import metrics, select_threshold
from kitti_checker.reprojection_eval import evaluate

CAL = 'P2: 100 0 50 0 0 100 50 0 0 0 1 0\nTr_velo_to_cam: 0 -1 0 1 0 0 -1 2 1 0 0 3\nR0_rect: 1 0 0 0 1 0 0 0 1'


class EvaluationTests(unittest.TestCase):
    def test_exact_transform_and_camera_separation(self):
        np.testing.assert_allclose(to_camera([[7,0,2]],CAL),[[1,0,10]])
        np.testing.assert_allclose(project_velodyne([[7,0,2]],CAL),[[60,50]])
        car=Car(1,0,0,(30,30,80,80),(2,2,4),(1,2,10),.3)
        cam=camera_corners(car)
        velo=np.column_stack((cam[:,2]-3,1-cam[:,0],2-cam[:,1]))
        np.testing.assert_allclose(project_velodyne(velo,CAL),project_car(car,parse_p2(CAL)))

    def test_invalid_depth_calibration_and_degeneracy(self):
        for xyz in ([[0,0,0]]*8,[[float('nan'),0,0]]*8):
            self.assertIsNone(measure_vertices(xyz,(0,0,100,100),100,100,CAL).iou)
        with self.assertRaises(ProjectionError):project_velodyne([[-4,0,0]],CAL)
        with self.assertRaises(ValueError):project_velodyne([[7,0,0]],CAL.replace('R0_rect:','bad:'))
        with self.assertRaises(ValueError):project_velodyne([[7,0,0]],CAL.replace('1 0 0 0 1 0 0 0 1','0 0 0 0 0 0 0 0 0'))

    def test_clipping_and_boundary_metrics(self):
        car=Car(1,0,0,(0,30,70,70),(2,2,20),(-4,2,10),0)
        cam=camera_corners(car);velo=np.column_stack((cam[:,2]-3,1-cam[:,0],2-cam[:,1]))
        m=measure_vertices(velo,car.bbox_2d,100,100,CAL)
        self.assertIsNotNone(m.iou)
        self.assertLess(m.projected_box[0],0)
        self.assertEqual(m.edge_errors[0],0)

    def test_confusion_includes_review_and_zero_denominators(self):
        rows=[dict(eligible=e,is_corrupted=p,iou=i) for e,p,i in
              [(True,True,.1),(False,True,None),(True,False,.2),(True,False,.9)]]
        m=metrics(rows,.5)
        self.assertEqual([m[k] for k in ('tp','fp','fn','tn')],[1,1,1,1])
        self.assertEqual(m['recall'],.5)
        self.assertIsNone(metrics([],.5)['recall'])

    def test_threshold_rejects_test_and_is_deterministic(self):
        rows=[dict(eligible=True,is_corrupted=p,iou=i,split='validation') for p,i in [(True,.5),(False,.9)]]
        self.assertEqual(select_threshold(rows)[0],.51)
        rows[0]['split']='test'
        with self.assertRaises(ValueError):select_threshold(rows)

    def test_independent_reprojection_and_provenance(self):
        p=dict(frame_id='000001',point_id='p1',xyz_velodyne=[7,0,2],u_reference=63,v_reference=54,
               visibility='visible',confidence=.9,annotator_id='reviewer',adjudication_status='accepted',
               reference_source='independent_manual',landmark_kind='lidar_physical_point')
        result=evaluate([p],{'000001':CAL})
        self.assertEqual((result['mean'],result['median'],result['p95']),(5,5,5))
        self.assertIsNone(evaluate([],{})['mean'])
        with self.assertRaises(ValueError):evaluate([p,p],{'000001':CAL})
        p['reference_source']='checker_projection'
        with self.assertRaises(ValueError):evaluate([p],{'000001':CAL})

    def test_adapter_pairing_split_and_ground_truth(self):
        vertices=[[x,y,z] for x in (0,1) for y in (0,1) for z in (0,1)]
        source=dict(frame_id='000001',object_id=1,label_line_index=1)
        for key,folder,ext in [('image_path','image_2','png'),('lidar_path','velodyne','bin'),('calibration_path','calib','txt'),('label_path','label_2','txt')]:
            source[key]=f'training/{folder}/000001.{ext}'
        row=dict(schema_version='m44.synthetic.kitti.v1',coordinate_frame='VELODYNE',unit='meter',
                 source=source,reference_2d=dict(bbox_xyxy=[0,0,10,10],width=100,height=100),
                 quality=dict(occluded=0,truncated=0),kitti_label={},split='validation',sample_id='a',
                 is_corrupted=False,corruption=None,
                 **{key:dict(vertices_xyz=vertices) for key in ('clean_cuboid','corrupted_cuboid','camera_cuboid')})
        manifest=dict(schema_version=row['schema_version'],frames=['000001'],splits={'000001':'validation'},seed=42)
        with TemporaryDirectory() as tmp:
            folder=Path(tmp);(folder/'manifest.json').write_text(json.dumps(manifest))
            path=folder/'samples.jsonl';path.write_text(json.dumps(row)+'\n')
            self.assertEqual(len(load_dataset(folder)[1]),1)
            for key,value in [('split','test'),('is_corrupted','false'),('coordinate_frame','CAMERA')]:
                changed=copy.deepcopy(row);changed[key]=value;path.write_text(json.dumps(changed))
                with self.assertRaises(ValueError):load_dataset(folder)
            changed=copy.deepcopy(row);changed.update(sample_id='b',is_corrupted=True,corruption=dict(seed=42,type='translation',operations=[{}]))
            changed['reference_2d']['bbox_xyxy'][0]=1
            path.write_text(json.dumps(row)+'\n'+json.dumps(changed))
            with self.assertRaises(ValueError):load_dataset(folder)
