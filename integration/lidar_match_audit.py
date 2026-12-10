"""Audit visible KITTI boxes reviewed as clear that M44 did not pair to a cuboid."""

from collections import Counter, defaultdict
import json
from math import isclose
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

import cv2
import numpy as np

from kitti_checker.evaluation import CLEAN
from kitti_checker.render import ENVELOPE, GT, WIRE, draw_box, write_png

from .lidar_qc import PIN, REVIEW_ID_FIELDS, ROW_FIELDS, load_batches, replay_frames, replay_parser, write_csv
from .lidar_review_eval import load_scores, load_verdicts


NUMERIC_FIELDS = ('iou', 'mean_edge_error_px', 'normalized_center_deviation', 'truncated', 'occluded')
DETAIL_FIELDS = ('cuboid_id', 'iou_2d', 'center_distance_m', 'within_3d_gate', 'match_rank',
                 'replay_case_id', 'replay_status', 'paired_object_id', 'suggested_object_id')
CASE_FIELDS = ('case_id', 'batch', 'frame_id', 'object_id')
AUDIT_FIELDS = (*CASE_FIELDS, 'finding', 'submitted_cuboids', 'visible_cuboids',
                'cuboids_in_3d_gate', 'overlapping_cuboids', 'evidence_image')


def attach_targets(frames, scores, verdicts):
    selected = defaultdict(list)
    for case, row in scores.items():
        if (verdicts.get(case, (None,))[0] == CLEAN and row['object_id'] and not row['cuboid_id']
                and not row['iou'] and float(row['occluded']) == float(row['truncated']) == 0):
            selected[row['batch'], row['frame_id']].append(row['object_id'])
    for frame in frames:
        frame['auditObjectIds'] = selected.get((frame['batch'], frame['frameId']), [])
    if not any(frame['auditObjectIds'] for frame in frames):
        raise ValueError('No reviewed, fully visible unpaired KITTI boxes in the selected batches.')


def verify_replay(results, baseline):
    rows = [row for frame in results for row in frame['rows']]
    if len(rows) != len(baseline) or {row['case_id'] for row in rows} != baseline.keys():
        raise ValueError('Replay case IDs do not match the canonical QC run.')
    for row in rows:
        expected = baseline[row['case_id']]
        for field in ROW_FIELDS:
            value, original = row[field], expected.get(field)
            if field in NUMERIC_FIELDS and value is not None and original:
                same = isclose(value, float(original), rel_tol=1e-9, abs_tol=1e-9)
            else:
                same = ('' if value is None else str(value)) == original
            if not same:
                raise ValueError(f'Replay differs from canonical QC at {row["case_id"]}, field {field}.')


def finding(visible, candidates):
    if not visible:
        return 'no_visible_projection'
    if not candidates:
        return 'no_overlap_or_3d_candidate'
    eligible = [candidate for candidate in candidates if candidate['within_3d_gate']]
    if not eligible:
        return 'overlap_outside_3d_gate'
    if any(not candidate['paired_object_id'] for candidate in eligible):
        return 'eligible_cuboid_unresolved'
    return 'eligible_cuboids_paired_elsewhere'


def write_evidence(path, original, target, candidates, projections, title):
    image = original.copy()
    draw_box(image, target, GT, thickness=2)
    for candidate in candidates:
        box = projections[candidate['cuboid_id']]
        color = WIRE if candidate['within_3d_gate'] else ENVELOPE
        draw_box(image, box, color, thickness=2)
        x, y = (round(value) for value in box[:2])
        cv2.putText(image, candidate['cuboid_id'], (max(0, x), max(15, y - 3)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1, cv2.LINE_AA)
    cv2.rectangle(image, (0, 0), (min(image.shape[1], 710), 24), (15, 15, 15), cv2.FILLED)
    cv2.putText(image, title, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.48, GT, 1, cv2.LINE_AA)
    write_png(path, image)


def save_audit(output, results, images, sources):
    (output / 'images').mkdir(parents=True)
    audit, details = [], []
    for frame in results:
        evidence = frame.get('matchEvidence', [])
        if not evidence:
            continue
        frame_id = frame['frameId']
        original = cv2.imdecode(np.frombuffer(images[f'{frame_id}.png'], np.uint8), cv2.IMREAD_COLOR)
        if original is None:
            raise ValueError(f'Cannot decode image for {frame_id}.')
        bbox_rows = {row['object_id']: row for row in frame['rows'] if not row['cuboid_id']}
        bboxes = {ref['id']: ref['box'] for ref in frame['bboxes']}
        projections = {cuboid['id']: cuboid['box'] for cuboid in frame['projections']}
        for box in evidence:
            object_id = box['objectId']
            identity = {field: bbox_rows[object_id][field] for field in CASE_FIELDS}
            candidates, visible = box['candidates'], box['visibleCuboids']
            image_path = f'images/{identity["case_id"]}.png'
            audit.append({**identity, 'finding': finding(visible, candidates), 'evidence_image': image_path,
                          'submitted_cuboids': len(projections), 'visible_cuboids': visible,
                          'cuboids_in_3d_gate': sum(candidate['within_3d_gate'] for candidate in candidates),
                          'overlapping_cuboids': sum(candidate['iou_2d'] > 0 for candidate in candidates)})
            details.extend({**identity, **candidate} for candidate in candidates)
            write_evidence(output / image_path, original, bboxes[object_id], candidates, projections,
                           f'{identity["case_id"]} / {object_id} | green: KITTI; blue: in 3D gate; orange: outside gate')

    write_csv(output / 'unpaired-audit.csv', AUDIT_FIELDS, audit)
    write_csv(output / 'candidate-evidence.csv', (*CASE_FIELDS, *DETAIL_FIELDS), details)
    report = {'engine_commit': PIN, 'annotations': sources, 'audited_boxes': len(audit),
              'frames': len({row['frame_id'] for row in audit}), 'candidate_rows': len(details),
              'findings': dict(Counter(row['finding'] for row in audit)),
              'by_batch': {batch: dict(Counter(row['finding'] for row in audit if row['batch'] == batch))
                           for batch in sources},
              'scope': 'triage only; no verdict, no new pair, and no change to the operating rule'}
    (output / 'summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return len(audit)


def main():
    parser = replay_parser(__doc__)
    parser.add_argument('--run', type=Path, required=True, help='Original QC directory with scores and summary')
    parser.add_argument('--review', type=Path, action='append', required=True, help='Normalized verdict CSV (repeatable)')
    args = parser.parse_args()
    if args.out.exists() or len(set(args.batch)) != len(args.batch):
        parser.error('Choose a new output directory and list each batch exactly once.')
    try:
        baseline = load_scores(args.run / 'qc-results.csv')
        verdicts = load_verdicts(args.review, baseline)
        baseline = {case: row for case, row in baseline.items() if row['batch'] in args.batch}
        summary = json.loads((args.run / 'summary.json').read_text(encoding='utf-8'))
        frames, images, sources = load_batches(args.demo, args.batch, args.annotations_c)
        if summary['engine_commit'] != PIN or any(
                sources[batch]['sha256'] != summary['batches'][batch]['input']['sha256'] for batch in args.batch):
            raise ValueError('Engine commit or annotation ZIP hashes do not match the original QC run.')
        attach_targets(frames, baseline, verdicts)
        output = args.out.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as folder:
            work = Path(folder)
            results = replay_frames(args.cvat, frames, work, args.node)
            verify_replay(results, baseline)
            expected = {(frame['batch'], frame['frameId'], object_id)
                        for frame in frames for object_id in frame['auditObjectIds']}
            produced = [(frame['batch'], frame['frameId'], item['objectId'])
                        for frame in results for item in frame.get('matchEvidence', [])]
            if len(produced) != len(expected) or set(produced) != expected:
                raise ValueError('Replay did not produce evidence for exactly the selected boxes.')
            staged = work / 'deliverable'
            count = save_audit(staged, results, images, sources)
            staged.rename(output)
    except (OSError, KeyError, ValueError, BadZipFile, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(f'Audited {count} boxes: {output}')


if __name__ == '__main__':
    main()
