"""Evaluate the AI 1 handoff: python -m kitti_checker.synthetic_eval --help."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from .dataset import load_frame
from .labels import parse_cars, parse_p2
from .projection import camera_corners
from .lidar_projection import measure_vertices, to_camera
from .scoring import classify, clip_box
from .synthetic_dataset import load_dataset


def ratio(n, d):
    return n / d if d else None


def metrics(rows, threshold):
    tp = fp = fn = tn = review = 0
    for row in rows:
        flag = row['eligible'] and row['iou'] < threshold
        positive = row['is_corrupted']
        tp += flag and positive
        fp += flag and not positive
        fn += not flag and positive
        tn += not flag and not positive
        review += not row['eligible']
    return dict(samples=len(rows), positives=tp+fn, negatives=fp+tn, tp=tp, fp=fp, fn=fn, tn=tn,
                precision=ratio(tp,tp+fp), recall=ratio(tp,tp+fn), f1=ratio(2*tp,2*tp+fp+fn),
                fpr=ratio(fp,fp+tn), review=review,
                unscorable=sum(row['iou'] is None for row in rows),
                invalid=sum(not row.get('projection_valid',row['iou'] is not None) for row in rows),
                projection_invalid_rate=ratio(sum(not row.get('projection_valid',row['iou'] is not None) for row in rows),len(rows)))


def select_threshold(rows):
    if not rows or any(r['split'] != 'validation' for r in rows):
        raise ValueError('Threshold selection requires validation only')
    pool = [r for r in rows if r['eligible']]
    if not any(r['is_corrupted'] for r in pool) or not any(not r['is_corrupted'] for r in pool):
        raise ValueError('Validation needs eligible clean and corrupted samples')
    candidates = [i / 100 for i in range(1,101)]
    table = [dict(threshold=t, **metrics(rows,t)) for t in candidates]
    best = max(table, key=lambda r: (r['f1'] or 0, -r['fp'], -r['threshold']))
    return best['threshold'], table


def distribution(values):
    values = [v for v in values if v is not None]
    return dict(count=len(values), mean=float(np.mean(values)) if values else None,
                median=float(np.median(values)) if values else None,
                p05=float(np.percentile(values,5)) if values else None,
                p95=float(np.percentile(values,95)) if values else None)


def baseline(rows):
    clean = [r for r in rows if not r['is_corrupted']]
    return dict(objects=len(clean), frames=len({r['frame_id'] for r in clean}),
                eligible=sum(r['eligible'] for r in clean),
                truncated=sum(r['truncated'] != 0 for r in clean),
                occluded=sum(r['occluded'] != 0 for r in clean),
                iou=distribution([r['iou'] for r in clean]),
                edge_error_px=distribution([r['mean_edge_error_px'] for r in clean]),
                invalid=sum(r['iou'] is None for r in clean))


def groups(rows, field, threshold):
    return {str(key):metrics([r for r in rows if r[field] == key],threshold)
            for key in sorted({r[field] for r in rows})}


def run(folder, output):
    if output.exists():
        raise ValueError('Choose a new output directory; existing evidence is never overwritten')
    from .verified_dataset import load_verified_dataset
    manifest, samples, digest, frames, verified_hashes = load_verified_dataset(folder)
    cars, hashes = {}, {}
    for fid in sorted({s['source']['frame_id'] for s in samples}):
        f = frames[fid]
        cars[fid] = {c.object_id:c for c in parse_cars(f.labels)}
        hashes[fid] = dict(calibration=hashlib.sha256(f.calibration.encode()).hexdigest(),
                           labels=hashlib.sha256(f.labels.encode()).hexdigest())
    rows, visuals = [], []
    for sample in samples:
        fid, oid = sample['source']['frame_id'], sample['source']['object_id']
        frame, car = frames[fid], cars[fid][oid]
        ref = sample['reference_2d']
        h,w = frame.image.shape[:2]
        if (ref['width'],ref['height']) != (w,h) or not np.allclose(ref['bbox_xyxy'],car.bbox_2d,rtol=0,atol=1e-9):
            raise ValueError('Reference image/bbox differs from original KITTI')
        if sample['quality']['occluded'] != car.occluded or sample['quality']['truncated'] != car.truncated:
            raise ValueError('Quality differs from original KITTI')
        if not np.allclose(to_camera(sample['clean_cuboid']['vertices_xyz'],frame.calibration),camera_corners(car),rtol=0,atol=1e-8):
            raise ValueError('Clean cuboid/calibration differs from KITTI anchor')
        result = measure_vertices(sample['corrupted_cuboid']['vertices_xyz'],car.bbox_2d,w,h,frame.calibration)
        status,_ = classify(car,result,0.85)
        corruption = sample['corruption']
        severity = json.dumps(corruption['operations'],sort_keys=True,separators=(',',':')) if corruption else 'clean'
        center = None
        if result.iou is not None:
            a,b = np.array(clip_box(car.bbox_2d,w,h)),np.array(clip_box(result.projected_box,w,h))
            center = float(np.linalg.norm((a[:2]+a[2:]-b[:2]-b[2:])/2))
        row = dict(frame_id=fid,object_id=oid,sample_id=sample['sample_id'],split=sample['split'],
                   is_corrupted=sample['is_corrupted'],error_type=corruption['type'] if corruption else 'clean',
                   severity=severity,seed=corruption['seed'] if corruption else manifest['seed'],
                   iou=result.iou,consistency_score=result.iou,mean_edge_error_px=result.mean_edge_error_px,
                   edge_errors=result.edge_errors,center_distance_px=center,eligible=status!='REVIEW',
                   projection_valid=result.corners is not None,
                   geometry_valid=result.geometry_valid,
                   geometry_reason=result.geometry_reason,occluded=car.occluded,truncated=car.truncated,
                   quality=sample['quality']['group'],object_key=f'{fid}/K{oid}',
                   size_bin='small' if (car.bbox_2d[2]-car.bbox_2d[0])*(car.bbox_2d[3]-car.bbox_2d[1])<2500 else 'large',
                   distance_bin='near' if np.linalg.norm(car.location)<30 else 'far')
        rows.append(row)
        visuals.append((sample,result))
    threshold, sweep = select_threshold([r for r in rows if r['split']=='validation'])
    output.mkdir(parents=True)
    def write(name, value):
        (output/name).write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    write('threshold.json',dict(threshold=threshold,source_split='validation',sample_sha256=digest,
                               objective='max F1, then fewer FP, then lower threshold; fixed grid .01..1',sweep=sweep))
    for row,(sample,result) in zip(rows,visuals):
        row['status'],row['reason'] = classify(cars[row['frame_id']][row['object_id']],result,threshold)
        row['threshold'] = threshold
    report = dict(schema='m44.checker.evaluation.v1',sample_sha256=digest,manifest=manifest,source_hashes=hashes,
                  consistency_score='IoU of image-clipped envelopes',threshold=threshold,
                  review_policy='REVIEW is non-detection: positive REVIEW=FN, negative REVIEW=TN; coverage reported separately',
                  natural_recall=None,independent_reprojection_error_px=None,
                  baseline=baseline(rows),splits={})
    for split in ('train','validation','test'):
        subset = [r for r in rows if r['split']==split]
        report['splits'][split] = dict(all=metrics(subset,threshold),
            eligible_only=metrics([r for r in subset if r['eligible']],threshold),
            operational_085=metrics(subset,.85),baseline=baseline(subset),
            breakdown={field:groups(subset,field,threshold) for field in
                       ('error_type','severity','frame_id','object_key','quality','occluded','truncated','size_bin','distance_bin','geometry_reason')})
    write('synthetic_pilot.json',report)
    write('baseline.json',report['baseline'])
    write('natural_review.json',dict(recall=None,reason='No independent paired verdicts supplied'))
    write('reprojection_error.json',dict(mean=None,median=None,p95=None,valid=0,reason='No independent correspondences supplied'))
    with (output/'scores.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    with (output/'comparison.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f);writer.writerow(['metric','baseline_operational_085_test','pilot_validation_selected_test'])
        for metric in metrics([],threshold):
            writer.writerow([metric,report['splits']['test']['operational_085'][metric],report['splits']['test']['all'][metric]])
    from .synthetic_view import write_view
    write_view(output,frames,visuals,rows)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    report=run(args.input,args.out)
    print(json.dumps(dict(threshold=report['threshold'],test=report['splits']['test']['all']),indent=2))


if __name__=='__main__':
    main()
