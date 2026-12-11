"""Evaluate saved LiDAR verdicts against the fixed M44 operating rule."""

import argparse
from collections import Counter
import csv
import json
from math import ceil, isfinite
from pathlib import Path

from kitti_checker.evaluation import CLEAN, MISMATCH, UNCERTAIN

from .lidar_qc import REVIEW_FIELDS, REVIEW_ID_FIELDS


def read_rows(path, required):
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)) or not set(required).issubset(headers):
            raise ValueError(f'{path.name}: unexpected CSV header')
        for row in reader:
            if None in row or any(row[field] is None for field in required):
                raise ValueError(f'{path.name}: wrong column count at line {reader.line_num}')
            yield row


def load_scores(path):
    scores = {}
    for row in read_rows(path, (*REVIEW_ID_FIELDS, 'iou', 'status')):
        case = row['case_id']
        if not case or case in scores:
            raise ValueError(f'{path.name}: missing or repeated case ID {case!r}')
        if row['iou']:
            iou = float(row['iou'])
            if not isfinite(iou) or not 0 <= iou <= 1 or row['status'] not in ('Đạt', 'Cảnh báo lệch'):
                raise ValueError(f'{path.name}: invalid scored case {case}')
        scores[case] = row
    if not scores:
        raise ValueError(f'{path.name}: no QC cases')
    return scores


def load_verdicts(paths, scores):
    verdicts = {}
    for path in paths:
        seen = set()
        for row in read_rows(path, REVIEW_FIELDS):
            case = row['case_id']
            expected = scores.get(case)
            if not expected or any(row[field] != expected[field] for field in REVIEW_ID_FIELDS):
                raise ValueError(f'{path.name}: case {case!r} does not match the QC run')
            if case in seen:
                raise ValueError(f'{path.name}: repeated case {case}')
            seen.add(case)
            decision = tuple(row[field].strip() for field in ('verdict', 'reason', 'reviewer'))
            verdict, reason, reviewer = decision
            if not any(decision):
                continue
            if verdict not in (CLEAN, MISMATCH, UNCERTAIN) or not reason or not reviewer:
                raise ValueError(f'{path.name}: {case} needs a valid verdict, reason and reviewer')
            previous = verdicts.get(case)
            if previous and previous[0] != verdict:
                raise ValueError(f'{case}: conflicting verdicts, use an adjudicated review before evaluating')
            verdicts[case] = decision
    return verdicts


def evaluate(rows, verdicts):
    paired = [row for row in rows if row['iou']]
    by_verdict = Counter(verdicts.get(row['case_id'], ('pending',))[0] for row in paired)
    confirmed = [row for row in paired if verdicts.get(row['case_id'], (None,))[0] in (CLEAN, MISMATCH)]
    outcomes = Counter()
    errors = {'false_alarms': [], 'missed_mismatches': []}
    for row in confirmed:
        case = row['case_id']
        mismatch = verdicts[case][0] == MISMATCH
        flagged = row['status'] == 'Cảnh báo lệch'
        outcome = {(True, True): 'tp', (True, False): 'fp', (False, True): 'fn', (False, False): 'tn'}[flagged, mismatch]
        outcomes[outcome] += 1
        if outcome == 'fp':
            errors['false_alarms'].append(case)
        elif outcome == 'fn':
            errors['missed_mismatches'].append(case)

    tp, fp, fn = (outcomes[key] for key in ('tp', 'fp', 'fn'))
    complete = bool(paired) and not by_verdict['pending']
    precision = tp / (tp + fp) if complete and tp + fp else None
    recall = tp / (tp + fn) if complete and tp + fn else None
    ranked = None
    if complete and tp + fn:
        budget = ceil(len(confirmed) * 0.1)
        ordered = sorted(confirmed, key=lambda row: (float(row['iou']), row['case_id']))
        ranked = {'confirmed_pairs': len(confirmed), 'opened': budget,
                  'mismatches_found': sum(verdicts[row['case_id']][0] == MISMATCH for row in ordered[:budget]),
                  'random_expected': budget * (tp + fn) / len(confirmed)}
    return {
        'scored_pairs': len(paired),
        'scored_pairs_pending': by_verdict['pending'],
        'scored_pairs_uncertain': by_verdict[UNCERTAIN],
        'scored_pairs_confirmed': len(confirmed),
        'reviews_on_unscored_cases': sum(not row['iou'] and row['case_id'] in verdicts for row in rows),
        'confirmed_outcomes': {key: outcomes[key] for key in ('tp', 'fp', 'fn', 'tn')},
        'errors_on_confirmed_pairs': errors,
        'precision': precision,
        'mismatch_recall': recall,
        'f1': 2 * tp / (2 * tp + fp + fn) if complete and 2 * tp + fp + fn else None,
        'false_positive_rate': fp / (fp + outcomes['tn']) if complete and fp + outcomes['tn'] else None,
        'low_iou_vs_random': ranked,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scores', type=Path, required=True, help='qc-results.csv for the run')
    parser.add_argument('--review', type=Path, action='append', required=True, help='Exported CSV; repeat to combine files')
    parser.add_argument('--out', type=Path, required=True, help='New evaluation JSON file')
    args = parser.parse_args()
    try:
        scores = load_scores(args.scores)
        verdicts = load_verdicts(args.review, scores)
        rows = list(scores.values())
        report = {
            'rule': 'fixed CVAT M44 status, no threshold tuning',
            'evaluation_scope': 'scored pairs with independently confirmed verdicts; unpaired cases excluded',
            'all': evaluate(rows, verdicts),
            'batches': {batch: evaluate([row for row in rows if row['batch'] == batch], verdicts)
                        for batch in sorted({row['batch'] for row in rows})},
        }
        with args.out.open('x', encoding='utf-8') as output:
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write('\n')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f'Evaluation written to {args.out}')


if __name__ == '__main__':
    main()
