# M44 final-checkpoint self-review

**Date:** 12/12/2026. **Reviewer:** implementing agent (self-review, **not** independent scientific adjudication). **Decision:** bounded **Demo/Pilot** may be released; **Research Evaluation Complete is not established**.

| Checkpoint | Evidence checked | Verdict |
|---|---|---|
| WP0 baseline | Integration `6819a40`; 118/118 tests and 9,112/9,112 independent audit. Git ancestry, remote and other worktrees inspected. | PASS |
| WP1 CVAT acceptance | Non-empty original KITTI bbox source, immutable annotation version through QC, 268-row persistence/UI reload on isolated restored clone, stale POST 409 with two distinct accounts. See [acceptance report](cvat_acceptance_report.md). | PASS for bounded QA |
| WP2 Demo/Pilot integration | No-ff merge `59be2de` into `main`, pushed to `xanhhangreal/main`; post-merge 118/118 tests and 9,112/9,112 audit pass. See [release notes](release_notes_demo_pilot.md). | PASS for bounded Demo/Pilot |
| WP3 natural mismatch | 110 paired cases/48 frames packaged, but both independent reviewer templates contain **0/110 verdicts**. No adjudicated truth or natural confusion matrix. | NOT COMPLETE; metrics N/A |
| WP4 physical-point reprojection | Eight original KITTI frames with image/calibration/LiDAR media packaged; both annotator CSVs contain headers only, **zero physical correspondences**. | NOT COMPLETE; error statistics N/A |
| WP5 operating threshold | Validation-only sweep available, but no owner-set FPR/REVIEW limits or fresh holdout; `deployment_threshold = null`. Historical 0.99 fails eligible-clean FPR. | NOT COMPLETE; no deployment threshold |
| WP6 scale/performance | Three offline full-audit repeats passed, two timed; no staged CVAT load or valid RAM/cold-warm measurements. See [scale report](cvat_scale_test_report.md). | PARTIAL |
| WP7 research handoff | Synthetic, QA and limitations have provenance; natural/reprojection/holdout and independent reproduction remain absent. | NOT COMPLETE |

Self-review cannot produce two independent human verdict sets or independent physical-point correspondences. Filling the templates twice with one agent, deriving labels from checker scores, or treating projected cuboid vertices as measured pixels would invalidate the required metrics. The bounded release must keep natural metrics and empirical reprojection error **N/A**, and must not enable a deployment threshold. A later research-complete checkpoint requires real independent reviews, adjudication, an owner-approved operating policy, a fresh holdout, and a genuine CVAT scale test.
