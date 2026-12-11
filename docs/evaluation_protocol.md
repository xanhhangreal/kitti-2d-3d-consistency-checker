# M44 evaluation protocol v1

## Inputs and identity

Use only AI 1's **reviewed** `m44.synthetic.kitti.v1` handoff. Its samples SHA-256 is
`b399f9d78ea4d1267065a70c1accc9f41188b5b391a7c5a56dbf47c12a932539`.
The older signed-translation-bug dataset is not pooled with this run.
The [adapter](../kitti_checker/synthetic_dataset.py) rejects unknown coordinate frames,
nonboolean truth, duplicate samples, missing clean anchors, changed pair references and
frame split disagreement. Key: `(frame_id, object_id, sample_id)`; object ID is the original label line.
Severity is the complete ordered operations JSON, including signs, axes, units and compound operations;
the schema has no separate scalar severity field. Seed is preserved.

KITTI camera labels still use `project_car` and P2 only. Authoritative LiDAR vertices use
`R0_rect * Tr_velo_to_cam`, then P2, exactly once. No yaw-only reconstruction, no generated errors.
Each clean cuboid is transformed back and checked against the original camera label within 1e-8 m.
Frame image dimensions, reference bbox and quality are checked against original KITTI files.

## Score and operational policy

Score = IoU of image-clipped reference and projected envelope (bounds width-1, height-1), unchanged.
Four edge errors = absolute clipped boundary differences, mean in pixels. Center distance is
Euclidean pixel distance between the clipped box centers. All vertices must be finite and in front
of the 0.01 m depth guard; invalid geometry/calibration gets REVIEW. Partially behind-camera boxes
are not silently projected or corner-dropped. Degenerate cuboids are rejected.
Occlusion != 0 or truncation != 0 remains REVIEW, even with measurable IoU.
Otherwise FLAG iff IoU < threshold, PASS otherwise. Neither is a natural ground-truth verdict.

Projection validity and scoring availability are distinct: a finite projection entirely outside
the image can have an empty clipped envelope and no IoU without being a failed projection.

## Frozen split and threshold

AI 1 assigns 24/8/8 frames to train/validation/test, 22/7/7 with Car records.
No frame crosses splits. Train is descriptive only. Select on validation, using the predeclared
grid 0.01..1.00 at 0.01 steps: maximum F1, then fewer false positives, then lower threshold.
Write the full sweep and selected threshold to `threshold.json`; apply that unchanged to test.
The fixed existing operational threshold 0.85 is a separate comparator, not test-tuned.
The F1-selected threshold is **not** automatically deployed or recommended for operation.

## Denominators

All-sample recall = TP / corrupted samples, precision = TP/(TP+FP),
F1 = 2TP/(2TP+FP+FN), FPR = FP/clean samples. A zero denominator yields null (N/A).
FLAG alone is a detection. REVIEW positives are FN and REVIEW negatives are TN for this binary
alarm metric; report REVIEW counts and eligibility separately so TN is not mistaken for PASS.
Eligible-only results are supplemental and never replace the all-sample denominator.
Report by error type, exact severity, frame, object, split, occlusion, truncation, size and distance.
Size bins: reference area <2500 px² versus >=2500; distance bins: camera bottom-center norm
<30 m versus >=30 m (not physical range ground truth). These bins are descriptive, not thresholds.

The benchmark has 66 corruptions per clean anchor. Precision and F1 depend strongly on this
artificial prevalence; do not transfer them to production. Samples within a frame/object are correlated.
Do not claim confidence intervals based on 9,112 independent observations.
Yaw 180° can preserve the envelope: compare its alarms with the clean anchor's alarms.

## Reproduce

From the checker worktree with requirements and pytest installed:

```powershell
$env:KITTI_OBJECT_ROOT='C:/Users/ad/Desktop/VinAI/6. Dataset/KITTI/object'
python -m pytest -q -p no:cacheprovider --basetemp=outputs/test-new-run
python -m kitti_checker.synthetic_eval --input ../synthetic-kitti-data/outputs/synthetic_kitti_v1_reviewed --out outputs/evaluation-new-run
```

Use the configured interpreter, not an unrelated PATH Python. Output must be new; previous reports
and reviewer verdicts are never overwritten. The manifest supplies the local dataset root.
Open `report.html` locally: all 136 objects and all 67 variants per object, original camera pixels,
GT/clean/current/envelope layer switches, metrics, warnings and CSV export. This viewer is separate
from native CVAT; the new dataset is not imported as lossy yaw-only annotations.

## Remediation sensitivity analysis

Run `python -m kitti_checker.threshold_tradeoff --scores <new-scores.csv> --out <new-report.json>`. It uses validation only (22 objects, 1,474 samples), reports clean-anchor FPR, review/eligibility, sample metrics and macro/per-object, family and signed-severity breakdowns at all 100 thresholds. It returns no deployment threshold. Preserve .85/.99 historical test results; a new operating point requires owner-approved costs and fresh holdout. See [remediation report](ai2_remediation_report.md).
