# M44 Demo/Pilot — release candidate notes

**Prepared:** 12/12/2026. **Status:** bounded Demo/Pilot merged into `main` with no-ff merge `59be2de0d8cc2c728144f2446cdfb23afc2c2f21` and pushed to `xanhhangreal/main`, following the owner's request to self-review and complete the final checkpoint. This is not a Research Evaluation Complete release.

## What this release provides

- KITTI Object `Car` 2D–3D consistency checker, geometry/projection validation, visualization, score and synthetic corruption evaluation on real KITTI media.
- Native CVAT v2.74.1 **camera-image task** QC panel with exact LiDAR vertices represented as read-only QC evidence, persisted QC runs and separate reviewer-owned QC records. It does **not** import native point-cloud annotations or edit source 3D cuboids.
- Reproducible reviewed synthetic benchmark: 40 selected frames, 36 with Car records, 136 clean anchors, 8,976 corrupted variants, 9,112 samples; two projection-invalid samples retained and reported.
- Blind review package for 110 paired natural A/B/C cases and score-free KITTI media package for independent physical-point reprojection annotation. These are preparation for human evaluation, **not completed ground truth**.

## Release gates and evidence

| Gate | Result |
|---|---|
| Python regression + external contracts | 118/118 PASS on integration commit `42d6290` with real KITTI Object root. |
| Independent dataset audit | 9,112/9,112 replay PASS on `42d6290`, 0 duplicate IDs, 0 frame leakage, unchanged source/handoff, 2 retained invalid projections. Local evidence: `outputs/evaluation/release-candidate-audit-20261212/audit.json`. |
| CVAT QA | Non-empty source annotations remain unchanged after QC; 268-sample run persists across reload; stale POST 409; duplicate idempotence. Backup restored into isolated Compose clone on port 18082; QC/review API and full UI reload succeeded there. Two distinct QA users confirmed stale-version behavior. Full details: [acceptance report](cvat_acceptance_report.md). |
| Git | Remote `main` remained at `e219a1df163d33e5bd4393900d81c15edc9a8196` at preflight. `git merge-tree --write-tree main HEAD` found no conflicts. Integration branch has AI 1 and AI 2 ancestry. The separate `implement` and demo worktrees contain unrelated uncommitted changes and were not touched. |
| Post-merge smoke | Local merge `59be2de` passed 118/118 tests and 9,112/9,112 independent replays; `outputs/evaluation/main-merge-audit-20261212/audit.json` records unchanged candidate/source/handoff and zero duplicate IDs or frame leakage. |

## Boundaries and non-claims

- **Release label:** `M44 Demo/Pilot`, not Production Ready or Research Evaluation Complete.
- Native CVAT acceptance covers two prior QA frames/938 samples plus one real-KITTI QA frame/268 samples. Offline audit of 9,112 samples is **not** a CVAT scale test of 9,112 samples.
- The [scale checkpoint](cvat_scale_test_report.md) contains only two timed offline full-audit repeats; staged CVAT load and checker-only latency/memory remain N/A.
- Threshold 0.85 is a historical operating comparator, not a newly approved deployment policy. Validation-selected 0.99 is **not deployable**: frozen-test eligible-clean FPR was 15/15 (100%). `deployment_threshold` stays null pending owner costs/workload limits and a fresh holdout.
- Natural Mismatch Recall/Precision/F1/FPR and independent physical-point reprojection Mean/Median/P95 remain **N/A** until two independent reviewers/annotators provide accepted evidence.
- Synthetic prevalence is artificial (66 correlated corruptions per anchor); synthetic precision/F1 cannot be read as production precision. PASS does not prove absolute 3D correctness; yaw 180°, depth ambiguity, occlusion/truncation and bbox-envelope limits remain.
- The QA CVAT stack is isolated at port 18081. The restore clone uses port 18082 and separate volumes; it was stopped after verification without deleting volumes. No production 8080 stack or historical review DB was modified.

## Release procedure and completed steps

1. Fetched remote and verified unchanged `main`, ancestry, worktree status and conflict-free merge; preserved unrelated untracked/dirty worktree content.
2. Re-ran 118 tests and the independent audit on final integration commit `6819a40`.
3. Merged into local `main` with `--no-ff`, preserving AI 1/AI 2 history.
4. Re-ran 118 tests and the independent audit on merge commit `59be2de`, then again on the post-merge documentation commit `cfb5e51`; both runs passed. Pushed `main` to `xanhhangreal/main`. Do not auto-enable threshold 0.99.

**Rollback:** Keep QA DB backup/review exports and Compose volumes. For Git, revert the merge commit if necessary rather than rewriting shared history. Do not use `docker compose down -v`, restore into an active DB, or reverse migrations on data with review records.
