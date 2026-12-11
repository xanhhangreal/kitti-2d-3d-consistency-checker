# Independent LiDAR-camera point reprojection

Select real KITTI frames before inspecting checker scores. Two reviewers independently identify
the same visible physical feature in original LiDAR and left-camera image; do not infer image
pixels from the projection, box envelope, oracle restoration or invisible cuboid corners.
Use uniquely localized static features; reject occluded, sparse, moving/time-offset or ambiguous
matches. Preserve source frame/calibration versions, raw point index and annotation records.
Reviewers must not see predicted pixels. Adjudicate disagreements and retain both source records.

Input to [the evaluator](../kitti_checker/reprojection_eval.py) is a JSON array. Each real record requires:

- `frame_id`, `point_id`, `xyz_velodyne` (three meters).
- `u_reference`, `v_reference` (original image pixels).
- `visibility`: `visible` for inclusion; otherwise rejected.
- `confidence`: finite number 0..1; inclusion requires >=0.8.
- `annotator_id`: actual reviewer identity, not the checker.
- `adjudication_status`: `accepted` for inclusion.
- `reference_source`: `independent_manual`.
- `landmark_kind`: `lidar_physical_point`.

Metadata attestation is necessary but not proof of independence: retain the original annotation
session and reviewer provenance for audit. No measured input records are fabricated in this project.
Cuboid landmark annotations require a separately reported protocol; do not mix them into this metric.

```powershell
python -m kitti_checker.reprojection_eval --points independent-points.json --dataset 'C:/path/to/KITTI/object' --out outputs/independent-reprojection-new.json
```

The evaluator reports Euclidean pixel residuals, mean, median, P95, valid and rejected counts,
rejection reasons and visible fraction of submitted points. Invalid calibration/depth is rejected.
Duplicate frame/point IDs or missing independent provenance fail validation.
No valid correspondence means null/N/A, never zero. Numerical transform round-trip is a separate
implementation check, not empirical reprojection accuracy. Current empirical result remains N/A.

## Remediation protocol clarification

`review_status` is required for new annotations: pending/accepted/rejected. Legacy `adjudication_status` remains supported; if both are supplied they must agree. Record raw LiDAR point index, calibration/source hashes and independent annotation session provenance alongside the required fields. Select actual uniquely recognizable physical points, not projected corners; preserve both reviewers and adjudication. Visibility values are visible/occluded/out_of_frame/uncertain. Output includes counts per visibility and rejection reasons. No accepted real correspondences exist yet; mean/median/P95 remain N/A.
