"""Read-only, independent audit of a handed-off M44 candidate and real dataset.

The candidate may be an uncommitted worktree. Its content hashes are recorded;
executing this audit does not make that worktree a released or integrated branch.
All outputs go to a new directory, never into the handed-off dataset.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')


def code_state(root):
    names = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root
    ).decode().split('\0')
    return {name: digest((root / name).read_bytes()) for name in names if name and (root / name).is_file()}


def source_state(root, frames):
    hashes = {}
    for folder, ext in [('image_2', 'png'), ('label_2', 'txt'), ('calib', 'txt'), ('velodyne', 'bin')]:
        archive_path = root / f'data_object_{folder}.zip'
        archive = ZipFile(archive_path) if archive_path.is_file() else None
        try:
            for fid in frames:
                member = f'training/{folder}/{fid}.{ext}'
                path = root / member
                raw = path.read_bytes() if path.is_file() else archive.read(member)
                hashes[member] = digest(raw)
        finally:
            if archive:
                archive.close()
    return hashes


def independent_operation(points, spec, np):
    center = points.mean(axis=0)
    delta = points - center
    kind = spec['kind']
    if kind in ('translation', 'vertical'):
        offset = np.zeros(3)
        offset[spec['axis_index']] = spec['meters']
        return points + offset
    if kind == 'rotation':
        angle = math.radians(spec['degrees'])
        c, s = math.cos(angle), math.sin(angle)
        return np.column_stack((c*delta[:, 0]-s*delta[:, 1],
                                s*delta[:, 0]+c*delta[:, 1], delta[:, 2])) + center
    basis = np.column_stack((points[3]-points[0], points[0]-points[1], points[0]-points[4]))
    lengths = np.linalg.norm(basis, axis=0)
    basis /= lengths
    factors = np.ones(3)
    if kind == 'dimension':
        factors[spec['local_axis']] = spec['factor']
    elif kind == 'swap_width_length':
        # Swap is two ordered local scalings. KITTI's rounded rotations are not
        # exactly orthonormal, so simultaneous scaling is not bit-equivalent.
        first = independent_operation(points, dict(kind='dimension', local_axis=0,
                                                   factor=lengths[1]/lengths[0]), np)
        return independent_operation(first, dict(kind='dimension', local_axis=1,
                                                 factor=lengths[0]/lengths[1]), np)
    else:
        raise AssertionError(f'Unknown operation {kind}')
    # Projection along original edge axes, not a call into either engineer's generator.
    return points + ((delta @ basis) * (factors-1)) @ basis.T


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.candidate = args.candidate.resolve()
    args.input = args.input.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.candidate))
    import numpy as np
    import cv2
    from kitti_checker.dataset import load_frame
    from kitti_checker.labels import parse_cars, parse_p2, calibration_matrix
    from kitti_checker.projection import project_car
    from kitti_checker.lidar_projection import measure_vertices, project_velodyne
    from kitti_checker.synthetic_dataset import load_dataset
    from kitti_checker.synthetic_eval import run
    from integration.synthetic_kitti.__main__ import frame_records

    code_before = code_state(args.candidate)
    handed_files = [args.input / 'manifest.json', args.input / 'samples.jsonl',
                    *sorted((args.input / 'clean').glob('*.json')),
                    *sorted((args.input / 'corrupted').glob('*.json'))]
    handoff_before = {str(p.relative_to(args.input)): digest(p.read_bytes()) for p in handed_files}
    manifest, samples, sample_hash = load_dataset(args.input)
    root = Path(manifest['dataset_root'])
    source_before = source_state(root, manifest['frames'])
    dump(args.out / 'source_hashes_before.json', source_before)
    dump(args.out / 'candidate_hashes_before.json', code_before)
    dump(args.out / 'handoff_hashes_before.json', handoff_before)
    observed_ids = {s['sample_id'] for s in samples}
    assert len(observed_ids) == len(samples)
    assert set(manifest['splits'].values()) == {'train', 'validation', 'test'}
    by_frame = {fid: [s for s in samples if s['source']['frame_id'] == fid] for fid in manifest['frames']}
    max_camera = max_pixels = max_operation = max_edge = 0.0
    projection_invalid = 0
    replayed = 0
    object_ms, frame_ms = [], []
    for fid, records in by_frame.items():
        assert {s['split'] for s in records} <= {manifest['splits'][fid]}
        frame = load_frame(root, fid)
        cars = {c.object_id: c for c in parse_cars(frame.labels)}
        p2 = parse_p2(frame.calibration)
        tr = calibration_matrix(frame.calibration, 'Tr_velo_to_cam', (3, 4))
        rect = calibration_matrix(frame.calibration, 'R0_rect', (3, 3))
        transform = np.eye(4)
        transform[:3, :3] = rect @ tr[:, :3]
        transform[:3, 3] = rect @ tr[:, 3]
        start_frame = time.perf_counter()
        for sample in records:
            oid = sample['source']['object_id']
            car = cars[oid]
            assert sample['source']['label_line_index'] == oid
            assert sample['reference_2d']['bbox_xyxy'] == list(car.bbox_2d)
            h, w, length = car.dimensions
            local = np.array([(x, y, z) for y in (0, -h) for x, z in
                              [(length/2,w/2),(length/2,-w/2),(-length/2,-w/2),(-length/2,w/2)]])
            c, s = math.cos(car.rotation_y), math.sin(car.rotation_y)
            expected_cam = np.column_stack((c*local[:,0]+s*local[:,2], local[:,1],
                                            -s*local[:,0]+c*local[:,2])) + car.location
            clean = np.asarray(sample['clean_cuboid']['vertices_xyz'])
            actual_cam = np.c_[clean, np.ones(8)] @ transform.T
            max_camera = max(max_camera, float(np.max(abs(actual_cam[:, :3]-expected_cam))))
            np.testing.assert_allclose(sample['camera_cuboid']['vertices_xyz'], expected_cam, atol=1e-12, rtol=0)
            np.testing.assert_allclose(actual_cam[:, :3], expected_cam, atol=1e-10, rtol=0)
            max_edge = max(max_edge, float(np.max(abs(np.linalg.norm(clean[[4,1,3]]-clean[0], axis=1)-[h,w,length]))))
            expected = clean.copy()
            if sample['is_corrupted']:
                for spec in sample['corruption']['operations']:
                    expected = independent_operation(expected, spec, np)
            corrupted = np.asarray(sample['corrupted_cuboid']['vertices_xyz'])
            max_operation = max(max_operation, float(np.max(abs(expected-corrupted))))
            np.testing.assert_allclose(expected, corrupted, atol=1e-10, rtol=0)
            start_object = time.perf_counter()
            measurement = measure_vertices(corrupted, car.bbox_2d, frame.image.shape[1], frame.image.shape[0], frame.calibration)
            object_ms.append((time.perf_counter()-start_object)*1000)
            assert (measurement.corners is not None) == sample['projection']['valid']
            if measurement.corners is not None:
                error = float(np.max(abs(measurement.corners-np.asarray(sample['projection']['vertices_uv']))))
                max_pixels = max(max_pixels, error)
                assert error < 1e-6
            else:
                projection_invalid += 1
            if not sample['is_corrupted']:
                np.testing.assert_allclose(project_velodyne(clean,frame.calibration),project_car(car,p2),atol=1e-8,rtol=0)
        frame_ms.append(dict(frame=fid, samples=len(records), audit_ms=(time.perf_counter()-start_frame)*1000))
        expected_records = list(frame_records(root, fid, manifest['splits'][fid], manifest['seed']))
        assert expected_records == records
        for record in records:
            family = 'corrupted' if record['is_corrupted'] else 'clean'
            assert json.loads((args.input / family / (record['sample_id']+'.json')).read_text()) == record
            replayed += 1
    start = time.perf_counter()
    report = run(args.input, args.out/'pilot')
    elapsed = time.perf_counter()-start
    for fid in by_frame:
        if by_frame[fid]:
            original = load_frame(root, fid).image
            exported = cv2.imread(str(args.out/'pilot'/'images'/f'{fid}.png'))
            np.testing.assert_array_equal(original, exported)
    with (args.out/'pilot'/'scores.csv').open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(samples)
    for split in ('train', 'validation', 'test'):
        subset = [r for r in rows if r['split']==split]
        tp = sum(r['is_corrupted']=='True' and r['status']=='FLAG' for r in subset)
        fp = sum(r['is_corrupted']=='False' and r['status']=='FLAG' for r in subset)
        fn = sum(r['is_corrupted']=='True' and r['status']!='FLAG' for r in subset)
        tn = sum(r['is_corrupted']=='False' and r['status']!='FLAG' for r in subset)
        expected = dict(tp=tp, fp=fp, fn=fn, tn=tn, precision=tp/(tp+fp), recall=tp/(tp+fn),
                        f1=2*tp/(2*tp+fp+fn), fpr=fp/(fp+tn))
        for key, value in expected.items():
            assert abs(report['splits'][split]['all'][key]-value) < 1e-12
    source_after = source_state(root, manifest['frames'])
    handoff_after = {str(p.relative_to(args.input)): digest(p.read_bytes()) for p in handed_files}
    code_after = code_state(args.candidate)
    assert source_before == source_after, 'Original KITTI source changed'
    assert handoff_before == handoff_after, 'Handoff changed'
    assert code_before == code_after, 'Candidate code changed during run'
    dump(args.out/'source_hashes_after.json', source_after)
    dump(args.out/'candidate_hashes_after.json', code_after)
    summary = dict(candidate=str(args.candidate), candidate_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=args.candidate).decode().strip(),
                   sample_sha256=sample_hash, selected_frames=len(manifest['frames']), frames_with_objects=sum(bool(v) for v in by_frame.values()),
                   samples=len(samples), clean=sum(not s['is_corrupted'] for s in samples),
                   corrupted=sum(s['is_corrupted'] for s in samples),
                   errors=dict(Counter(s['corruption']['type'] for s in samples if s['is_corrupted'])),
                   source_files_hashed=len(source_before), handoff_files_hashed=len(handoff_before), source_unchanged=True,
                   handoff_unchanged=True, candidate_unchanged=True, replayed=replayed, duplicate_ids=0, frame_leakage=0,
                   invalid_projection=projection_invalid, max_roundtrip_m=max_camera, max_edge_length_delta_m=max_edge,
                   max_projection_difference_px=max_pixels, max_operation_difference_m=max_operation,
                   exported_image_pixels_unchanged=True, independent_confusion_recount_passed=True,
                   benchmark=dict(batch_seconds=elapsed, batch_samples_per_second=len(samples)/elapsed,
                                  per_sample_measurement_mean_ms=float(np.mean(object_ms)),
                                  per_sample_measurement_median_ms=float(np.median(object_ms)),
                                  per_sample_measurement_p95_ms=float(np.percentile(object_ms,95)),
                                  frame_audit_timings=frame_ms, memory_bytes=None, exceptions=0,
                                  scope='Single warm run; batch includes loading, scoring, reports and viewer, excludes independent audit and hashing. Frame times include geometry assertions, not pure checker latency.'),
                   runtime=dict(python=sys.version, numpy=np.__version__, opencv=cv2.__version__))
    dump(args.out/'audit.json', summary)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('benchmark','runtime')}, indent=2))


if __name__ == '__main__':
    main()
