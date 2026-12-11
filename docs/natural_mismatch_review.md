# Natural mismatch review — pending evidence

Re-audit on 11 December 2026: original QC CSV has 330 cases, including 110 scored pairs.
The existing paired blind package has 110 review rows and **zero nonblank verdicts**.
The [evaluator](../integration/lidar_review_eval.py) was rerun against these original files;
all 110 paired verdicts remain pending. Natural precision/recall/F1/FPR are N/A.
Zero confirmed mismatches in an unreviewed set is not evidence of zero real mismatches.

Reuse `outputs/lidar-qc-review-paired-abc/M44-ABC-duyet-110-cap.zip` in the original checkout.
Keep its case IDs, frame/object/cuboid mappings and source annotation snapshot. Include all paired
PASS/FLAG/REVIEW candidates, hide scores and alarms from reviewers, inspect camera plus point cloud
and cuboid geometry. Two reviewers should independently submit verdict/reason/identity; adjudicate
conflicts without changing original records. Do not expose this synthetic score viewer for blind review.

The 64 earlier unpaired bbox verdicts are not verdicts on these 110 pairs. Job QA exports also do
not belong to this cohort. Preserve the corrected C job19 annotation export and original manifest.

```powershell
python -m integration.lidar_review_eval --scores original-qc-results.csv --review adjudicated-paired-review.csv --out outputs/natural-new.json
```

Identity mismatch, duplicate cases and conflicting verdicts fail validation. Incomplete reviews
do not publish final metrics. Uncertain cases stay out of the confusion matrix. F1 and FPR are
now exported alongside existing precision/recall. Reviewer agreement is N/A until multiple
independent complete reviews exist; retain their individual exports for a future agreement analysis.

## Executable two-reviewer workflow

The previously documented ZIP was not present. A new package is generated from the existing 110 paired CSV identities, frozen A/B/C native packets, corrected C job19 source annotation archive, original camera images and genuine Velodyne scans. Run `python -m integration.natural_review prepare --original-outputs <original outputs> --dataset <KITTI object> --out <new folder>`. The generated HTML has camera projection/reference bbox, LiDAR XY/XZ views, source annotation/provenance, reviewer ID, confidence and export. It contains no checker scores/alarms. Each reviewer exports separately; decisions are only in tab memory until exported.

`python -m integration.natural_review adjudicate --packet <packet.json> --review <reviewer1.json> --review <reviewer2.json> --adjudications <adjudications.json> --out <new-result.json>` validates identities/attestations, records conflicts, requires a distinct adjudicator, and exports the original evaluator-compatible CSV. With no submissions, all 110 stay pending and metrics stay N/A. Do not distribute scores or the synthetic QC viewer as a natural review package.
