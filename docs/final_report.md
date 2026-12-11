# M44 checker evaluation — 11 December 2026

## Status and repository preservation

**Runnable offline pilot implemented; full native CVAT acceptance remains open.**
Worktree `checker-evaluation`, branch `feature/m44-checker-evaluation`, based on AI 1 commit
`a593095fc8ff7f4b80a22fb14b6be7fd9fc85e3b`. The original `implement` worktree was at
`941288b` with four changed/untracked files; the CVAT handoff worktree was at `e219a1d`
with existing uncommitted demo changes. Neither worktree nor its historical outputs was modified.
AI 1's generator and tests were inherited unchanged; no replacement generator was implemented.

Inherited: camera-space projection, original scoring and eligibility, rendering, historical fixtures,
blind review evaluator, LiDAR CVAT runner and two CVAT source patches. New modules:

- [synthetic_dataset.py](../kitti_checker/synthetic_dataset.py): strict handoff and pairing validation.
- [lidar_projection.py](../kitti_checker/lidar_projection.py): exact-vertex projection and validity.
- [synthetic_eval.py](../kitti_checker/synthetic_eval.py): validation-only threshold sweep, metrics and breakdowns.
- [synthetic_view.py](../kitti_checker/synthetic_view.py): all-sample real-image layered viewer and CSV export.
- [reprojection_eval.py](../kitti_checker/reprojection_eval.py): independent physical-point residual evaluator.
- [lidar_review_eval.py](../integration/lidar_review_eval.py): adds F1 and FPR without changing verdict policy.
- [test_checker_evaluation.py](../tests/test_checker_evaluation.py): seven regression tests.

Protocols: [evaluation](evaluation_protocol.md), [independent landmarks](reprojection_annotation_guideline.md),
[natural review](natural_mismatch_review.md), [CVAT acceptance/rollback](cvat-evaluation-acceptance.md).

## AI 1 integration and reproducible evidence

Manifest: 40 frames (24 train / 8 validation / 8 test), 36 with Car labels, 136 clean anchors,
8,976 corrupted samples, **9,112 total**. Train/validation/test objects: 85/22/29;
samples: 5,695/1,474/1,943. Source SHA-256 matches the reviewed handoff exactly:
`b399f9d78ea4d1267065a70c1accc9f41188b5b391a7c5a56dbf47c12a932539`.
Every clean LiDAR cuboid was checked against its original camera label, frame calibration,
reference bbox and original image dimensions. Source geometry/labels/images were not rewritten.

Final local outputs: [viewer](../outputs/evaluation-v2/report.html),
[pilot JSON](../outputs/evaluation-v2/synthetic_pilot.json), [scores](../outputs/evaluation-v2/scores.csv),
[threshold sweep](../outputs/evaluation-v2/threshold.json), [comparison](../outputs/evaluation-v2/comparison.csv),
[baseline](../outputs/evaluation-v2/baseline.json). KITTI media and outputs remain ignored by Git.
Earlier `evaluation-v1` is retained as history: it called all unavailable IoUs projection-invalid.
The corrected v2 separates actual projection failure from an empty clipped envelope.

## Clean-anchor baseline

136 objects / 36 nonempty frames, 58 eligible, 15 truncated, 70 with nonzero occlusion
(overlapping categories; not a sum). Clean projection failures: 0/136.
Mean/median IoU **0.971857 / 0.976716**; P05/P95 **0.959141 / 0.989153**.
Mean/median edge deviation **0.521432 / 0.288269 px**; P05/P95 **0.127417 / 1.325721 px**.
This is original KITTI anchor consistency, not independent 3D ground truth.

## Baseline → pilot on the SAME held-out test

Test: 8 selected frames, 7 with objects, 29 clean + 1,914 corrupted = 1,943 samples.
Score formula unchanged (IoU). Comparator uses historical operational 0.85;
pilot uses 0.99 selected on validation by maximum F1 with fixed tie breaks.

| Metric | Baseline operational 0.85 | Pilot validation-selected 0.99 |
|---|---:|---:|
| TP / FP / FN / TN | 485 / 0 / 1429 / 29 | 990 / 15 / 924 / 14 |
| Synthetic recall | 485/1914 = 25.34% | 990/1914 = 51.72% |
| Precision | 485/485 = 100% | 990/1005 = 98.51% |
| F1 | 40.43% | 67.83% |
| Clean false-positive rate | 0/29 = 0% | 15/29 = 51.72% |
| REVIEW | 938/1943 | 938/1943 |
| Projection invalid | 1/1943 = 0.05147% | 1/1943 = 0.05147% |
| Unavailable IoU | 2/1943 | 2/1943 |
| Natural recall | N/A | N/A |
| Independent reprojection px | N/A | N/A |

**Do not deploy the F1-selected threshold.** It flags every eligible test sample, including all
15 eligible clean anchors (eligible-only FPR 100%). Eligible-only recall 990/990 = 100% is therefore
not useful discrimination. Validation has the same issue: 8/8 eligible clean anchors falsely flagged.
The 66:1 corruption-to-clean sampling ratio makes F1/precision look favorable despite poor specificity.
This is a negative experimental finding, not an operational improvement claim. The existing CVAT
threshold was not changed. Any cost/FPR-constrained follow-up must be preregistered on fresh held-out
frames; do not retune against this already reported test.

| Corrupted test type | Samples | TP at 0.99 | FN (including REVIEW) |
|---|---:|---:|---:|
| Translation | 696 | 360 | 336 |
| Dimension | 551 | 285 | 266 |
| Rotation | 348 | 180 | 168 |
| Vertical anchor | 174 | 90 | 84 |
| Compound | 145 | 75 | 70 |

Each type's recall is 51.72% because all eligible cases flag and all others abstain.
Exact signed-severity, frame, object, quality, size and distance breakdowns are in the pilot JSON;
all four edge deviations and center distances are in the scores CSV.
Across all splits there are **2 actual projection failures**, matching AI 1; **20 unavailable IoUs**
also include 18 finite projections whose clipped image envelope is empty. None was dropped.

Yaw 180°: test has 29 samples. Operational 0.85 detects 0/29; pilot 0.99 flags 15/29, but these
same eligible clean anchors already flag. This does not establish sensitivity to reversed heading.
Envelope overlap cannot generally resolve symmetric-box orientation or uniquely establish 3D correctness.

## Historical discrepancy resolved, not erased

Both demos rerun successfully in new audit directories:

- Real KITTI `000008/K6`: **5/6**, threshold 0.85; source hashes match the checked-in report.
- Drawn-image fixture: **4/5**, threshold 0.85.

They are different cohorts, not conflicting denominators. Their oracle-restoration error is not
empirical reprojection error, nor an automatic cuboid correction. Historical reports remain intact.

## Independent evaluation and CVAT

The original A/B/C QC table has 330 cases and 110 scored pairs (47/48/15). Paired blind-review CSV
has 110 rows and zero verdicts. Rerun [natural report](../outputs/evaluation-audit/natural-abc.json)
confirms 110 pending, 0 confirmed, natural precision/recall/F1/FPR N/A. The 64 unpaired bbox verdicts
were not substituted. No independent physical 2D–3D point annotations were supplied, so empirical
mean/median/P95 remain N/A; evaluator and annotation protocol are ready.

The test stack is running at `127.0.0.1:18080`, separate from main `8080`.
Task QC script passes; all **9 LiDAR parity suites** pass in a disposable Node container with
read-only source mount and no network. No container deployment, source patch or annotation mutation
was performed. Browser reaches the login page (unauthenticated API 401); native job UI, DB persistence,
export/reload and annotation immutability were **not newly re-accepted** in this session.
The AI 1 exact-vertex viewer is offline, not a new native CVAT panel. A native dataset panel/import
that preserves full vertices remains integration work; do not claim the new benchmark is deployed in CVAT.

## Tests and acceptance

Initial Python 3.12 attempt: 31 tests passed plus one module import error (pytest missing).
Configured isolated environment reports Python 3.15.2 with NumPy/OpenCV/pytest installed.
First pytest attempt: 35 passed, one temp-directory permission error. Workspace-local basetemp:
35 passed, one real-data test skipped without KITTI_OBJECT_ROOT. Final with genuine KITTI enabled:
**43 passed, 0 failed, 0 skipped** in 1.23 s; [log](../outputs/evaluation-audit/final-tests-v2.log).
No diagnostics reported for checker modules. Viewer browser check: 136 object options, 67 variants
for selected objects, valid real-image canvas, correct invalid-depth REVIEW identity/reason, layer
toggle and original/overlay controls. Viewer is for scored synthetic inspection, not blind review.

## Remaining owner/reviewer actions

1. Supply independent paired verdicts for the existing 110-case package; do not regenerate truth from scores.
2. Collect accepted independent physical landmarks under the annotation protocol.
3. Authenticate the test CVAT browser and complete native UI/API/export/reload/immutability acceptance.
4. Complete native full-vertex dataset integration before claiming all CVAT product requirements met.
5. Agree operational false-positive cost and evaluate a new preregistered protocol on fresh held-out data.

Reproduction commands and exact denominator policy are in [evaluation protocol](evaluation_protocol.md).
No push or production deployment was performed.
