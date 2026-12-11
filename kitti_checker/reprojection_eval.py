"""Evaluate independent physical LiDAR/image landmarks, never bbox corners."""
import argparse
import json
from pathlib import Path
import numpy as np
from collections import Counter
from .dataset import _read_member
from .lidar_projection import project_velodyne


def evaluate(points, calibrations):
    seen=set(); errors=[]; rejected=[]; visible=0; visibility=Counter()
    for p in points:
        key=(p['frame_id'],p['point_id'])
        if key in seen:
            raise ValueError('Duplicate landmark identity')
        seen.add(key)
        visible += p['visibility']=='visible'
        visibility[p['visibility']]+=1
        if p['visibility'] not in ('visible','occluded','out_of_frame','uncertain'):
            raise ValueError('Invalid visibility')
        if p.get('reference_source') != 'independent_manual' or not p.get('annotator_id'):
            raise ValueError('Independent annotation provenance required')
        if p.get('landmark_kind') != 'lidar_physical_point':
            raise ValueError('Do not mix cuboid landmarks with LiDAR physical points')
        confidence=p['confidence']
        if type(confidence) not in (int,float) or not np.isfinite(confidence) or not 0<=confidence<=1:
            raise ValueError('Invalid confidence')
        review_status=p.get('review_status',p.get('adjudication_status'))
        if (review_status not in ('pending','accepted','rejected') or
                ('review_status' in p and 'adjudication_status' in p and p['review_status']!=p['adjudication_status'])):
            raise ValueError('Missing or conflicting review_status/adjudication_status')
        reason=None
        if p['visibility']!='visible' or confidence<0.8 or review_status!='accepted':
            reason='not_visible_confident_and_accepted'
        else:
            try:
                ref=np.array([p['u_reference'],p['v_reference']],dtype=float)
                if not np.isfinite(ref).all():
                    raise ValueError('invalid_reference_pixel')
                uv=project_velodyne([p['xyz_velodyne']],calibrations[p['frame_id']])[0]
                errors.append(dict(frame_id=key[0],point_id=key[1],error_px=float(np.linalg.norm(uv-ref))))
            except (ValueError,KeyError) as exc:
                reason=str(exc)
        if reason:rejected.append(dict(frame_id=key[0],point_id=key[1],reason=reason))
    values=[e['error_px'] for e in errors]
    return dict(metric='independent_lidar_camera_reprojection_px',mean=float(np.mean(values)) if values else None,
                median=float(np.median(values)) if values else None,p95=float(np.percentile(values,95)) if values else None,
                valid=len(values),rejected=len(rejected),visible_fraction=visible/len(points) if points else None,
                visibility_statistics=dict(visibility),
                points=errors,rejections=rejected)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--points',type=Path,required=True)
    parser.add_argument('--dataset',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    points=json.loads(args.points.read_text(encoding='utf-8'))
    calibrations={p['frame_id']:_read_member(args.dataset,'calib',p['frame_id']+'.txt')[0].decode() for p in points}
    report=evaluate(points,calibrations)
    with args.out.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,allow_nan=False)


if __name__=='__main__':main()
