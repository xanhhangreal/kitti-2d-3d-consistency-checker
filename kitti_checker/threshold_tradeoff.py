"""Validation-only sensitivity analysis; never selects a deployment threshold."""
import argparse
import csv
import json
from pathlib import Path
from .synthetic_eval import metrics,groups


def analyze(rows):
    if not rows or any(r['split']!='validation' for r in rows):
        raise ValueError('Sensitivity analysis accepts validation rows only; test is frozen')
    result=[]
    for threshold in [i/100 for i in range(1,101)]:
        overall=metrics(rows,threshold)
        objects=groups(rows,'object_key',threshold)
        eligible_clean=[r for r in rows if not r['is_corrupted'] and r['eligible']]
        clean=[r for r in rows if not r['is_corrupted']]
        object_recalls=[m['recall'] for m in objects.values() if m['recall'] is not None]
        result.append(dict(threshold=threshold,sample_level=overall,eligible=sum(r['eligible'] for r in rows),
            ineligible=sum(not r['eligible'] for r in rows),review_rate=overall['review']/len(rows),
            clean_anchor=metrics(clean,threshold),eligible_clean_anchor=metrics(eligible_clean,threshold),
            per_object=objects,macro_object_recall=sum(object_recalls)/len(object_recalls),
            per_error_family=groups(rows,'error_type',threshold),per_severity=groups(rows,'severity',threshold)))
    return dict(protocol='validation_only_sensitivity_v1',deployment_threshold=None,
                reason='Owner-approved false-positive cost and fresh held-out confirmation required',
                historical_thresholds=[.85,.99],objects=len({r['object_key'] for r in rows}),samples=len(rows),
                prevalence_warning='66 correlated corruptions per clean anchor; sample precision/F1 are not natural prevalence estimates',
                tradeoff=result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--scores',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();rows=list(csv.DictReader(a.scores.open(encoding='utf-8')))
    validation=[]
    for r in rows:
        if r['split']!='validation':continue
        for key in ('eligible','is_corrupted','projection_valid'):r[key]=r[key]=='True'
        r['iou']=float(r['iou']) if r['iou'] else None
        validation.append(r)
    report=analyze(validation)
    with a.out.open('x',encoding='utf-8',newline='\n') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in report.items() if k!='tradeoff'},indent=2))
