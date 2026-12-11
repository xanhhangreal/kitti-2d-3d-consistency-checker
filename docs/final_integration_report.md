# M44 — Final integration validation, 11 December 2026

## Release decision: **FAIL — do not merge main**

Independent verification completed with a **blocked release**, not a successful full integration.
AI 1 passed its data-generation audit and was merged into the isolated integration branch.
AI 2's implementation is still an **uncommitted working copy**, and new contract tests expose
seven failures. Native CVAT integration of the new exact-vertex dataset and QC-result persistence
are missing. Neither main nor the remote was changed.

Machine-readable results: [final_integration.json](../outputs/evaluation/final_integration.json)
and [final_comparison.csv](../outputs/evaluation/final_comparison.csv).
These two small reports are intentionally versioned; KITTI media, datasets, generated viewer and
bulk local evidence remain ignored. Local run evidence is under [evaluation/](../outputs/evaluation/).

## 1. Branch audit and source preservation

| Input / operation | Verified result |
|---|---|
| Repository | `https://github.com/xanhhangreal/kitti-2d-3d-consistency-checker` |
| Base main, also remote main after both fetches | `e219a1df163d33e5bd4393900d81c15edc9a8196` |
| AI 1 branch | `feature/m44-synthetic-kitti-data`, `a593095fc8ff7f4b80a22fb14b6be7fd9fc85e3b`; clean |
| AI 2 branch pointer | `feature/m44-checker-evaluation`, **same** `a593095fc8ff7f4b80a22fb14b6be7fd9fc85e3b` |
| AI 2 implementation commit | **None**: 3 modified tracked files and 11 untracked files |
| Integration branch | `integration/m44-final-validation`, new dedicated `final-validation` worktree |
| AI 1 merge commit | `b1b14a32f337ddf850c6010056fb20c7a4ca5cb5`, `--no-ff`, both parents retained |
| AI 2 merge | **Not performed**: no committed handoff and significant audit failures |
| Conflicts / conflict decisions | None for AI 1. AI 2 not merged; no fabricated second merge of its identical branch tip |
| Main merge / main merge hash | NOT DONE / N/A |
| Current main hash | `e219a1df163d33e5bd4393900d81c15edc9a8196` |
| Remote push | NOT DONE |

Before mutation, inspected status, all branches, commit graph, remote and all five existing worktrees.
Remote contains main and the historical demo branch, not committed feature-branch handoffs.
Main has no newer commits than the feature base after fetch. Both source branch pointers were
unchanged at the final fetch. Existing uncommitted work was left in place:

- Main: untracked editor configuration directory.
- `implement`: README, CLI, evaluation edits and untracked sampling tests.
- Historical demo worktree: existing README/HANDOFF/CVAT documentation and demo changes,
  including the missing-cuboid work; not part of these two feature branch inputs.
- AI 2: README, HANDOFF, natural-review evaluator edits; five documents, five checker modules,
  and checker evaluation tests untracked. Exact file list and content hashes are in the JSON report.

No reset, clean, stash, force push, branch deletion, worktree deletion, source commit rewrite or
source-worktree edit was performed. The AI 2 working-copy hashes were identical before/after the
full audit and were checked again before report generation. This proves which bytes were tested;
it does **not** substitute for a committed and reviewed AI 2 handoff. No snapshot commit was made
on behalf of the engineer while handoff readiness remained unconfirmed.

### Independent branch audit

| Hạng mục | AI 1 | AI 2 | Kết luận |
|---|---|---|---|
| Chức năng chính | PASS | FAIL for full scope | Data generator works. Offline scoring works on valid input; malformed-cuboid handling and native dataset integration incomplete. |
| Test | PASS, 36/36 | Existing 43/43 PASS; added 13/20 PASS | 7 confirmed contract failures, not hidden with xfail/skip. |
| Schema | PASS on 9,112 delivered records | FAIL on hostile/malformed contract inputs | Absolute paths and unknown/empty operation metadata accepted. |
| Documentation | PASS | Partial | Honest N/A and false-positive warning; reported running CVAT stack was stale at audit start. |
| Regression | PASS | PASS on inherited tests | 31 baseline tests retained; historical fixture reports exactly reproduced. |
| Known limitations | KITTI anchors not independently verified 3D truth | FAIL release readiness | Uncommitted delivery, invalid cuboid scoring, CVAT persistence/native adapter, unusable FPR-selected threshold. |

## 2. Dataset and complete pipeline audit

Only the reviewed signed-error dataset was used:
`samples.jsonl` SHA-256 `b399f9d78ea4d1267065a70c1accc9f41188b5b391a7c5a56dbf47c12a932539`.
The earlier positive-only translation pilot was not combined with it.

| Dataset item | Measured |
|---|---:|
| Selected frames / frames with Car records | 40 / 36 |
| Original objects (label lines) | 136 |
| Clean / corrupted / total samples | 136 / 8,976 / 9,112 |
| Translation / dimension / rotation | 3,264 / 2,584 / 1,632 |
| Vertical-anchor / compound | 816 / 680 |
| Train / validation / test selected frames | 24 / 8 / 8 |
| Train / validation / test objects | 85 / 22 / 29 |
| Train / validation / test samples | 5,695 / 1,474 / 1,943 |
| Duplicate sample IDs / frame split leakage | 0 / 0 |
| Actual projection-invalid samples | 2, retained |
| Unavailable IoU | 20: 2 invalid projections + 18 empty clipped envelopes |

The [independent audit runner](../integration/final_audit.py) checks every record, every JSON shard
and every original label association. It does not write into AI 1's dataset or invoke its validator
that would overwrite the existing validation report. It compares source-derived seeded replay
against **9,112/9,112 records**, in addition to independently applying the declared operations.

Verified on real images **and real Velodyne scans**, not drawn fixture substitutes:

- Same original `label_2` line supplies 2D bbox and camera cuboid; `object_id` is the 1-based line.
- Schema `m44.synthetic.kitti.v1`, meter, VELODYNE, frame/object/sample IDs, seed, splits and
  frame-specific relative source paths agree throughout the delivered dataset.
- Dimensions are height/width/length; camera location is bottom-face center; eight vertices and
  twelve edges keep the documented order. Camera labels use P2 only.
- LiDAR vertices use `T_rect = R0_rect @ Tr_velo_to_cam`, then `P2 @ X_rect`; no double calibration.
- Maximum camera round-trip difference **2.1316e-14 m**; checker versus saved projected vertices
  **7.2760e-12 px**; independently replayed corruption difference **2.1316e-14 m**.
- Maximum clean edge-length deviation from camera dimensions **2.0824e-7 m**, consistent with
  rounded KITTI rotation matrices; no meaningful geometric deformation.
- All 160 selected source members (40 images, labels, calibrations, point clouds) have matching
  SHA-256 before/after. These are hashes of the selected members, not a claimed full-archive hash.
- All 9,114 handoff files (manifest, JSONL, 9,112 shards) have unchanged hashes. Bbox and clean
  vertices match the originals. Every exported viewer image has exactly the original decoded pixels.

Two preserved invalid IDs: `000244-K2-translation-03` and `007121-K2-translation-03`, both
`corner_depth_le_0.01_m` after -1 m LiDAR X translation. No hard cases were dropped or relabeled.
The seed-42 compound operations and all signed single-axis severities were replayed, not inferred
from sample names. Signed-severity test breakdowns are included in the final JSON.

## 3. Checker and visualization

Valid-input camera/LiDAR projection, calibration separation, round-trip, nonpositive/near-zero
depth, missing calibration, clipping, nonfinite inputs, score and statuses were exercised.
**Valid-data projection PASS does not mean malformed cuboid validation PASS.**

Score remains clipped-envelope IoU; pixel boundary deviation is the mean absolute four-edge
difference; center distance is Euclidean distance between clipped box centers. Occlusion/truncation
retain REVIEW. FLAG iff eligible and IoU < threshold; equality is PASS. No score formula or
operational threshold was changed in this audit.

Offline viewer contains 136 objects × 67 variants, real image, reference bbox, clean/current
wireframes, envelope, score, sample/object/frame identity and warning reason. Browser checked the
invalid held-out `007121/K2` case, yaw-180 case, layer controls and original/overlay toggle.
The invalid case shows null score and the depth/truncation reason, not an invented projection.
See local [invalid-case screenshot](../outputs/evaluation/offline-invalid.png).
All 9,112 records are included in the viewer; representative interaction was inspected, not a claim
that a human individually reviewed every rendered sample.

At selected threshold .99: all splits = **3,885 FLAG / 1 PASS / 5,226 REVIEW**;
held-out test = **1,005 FLAG / 0 PASS / 938 REVIEW**.

## 4. Metrics: same-cohort baseline → pilot

Held-out test: 8 selected frames, 7 nonempty, 29 objects, 29 clean + 1,914 corrupted samples.
Baseline is the historical operational threshold .85 **applied to this same held-out cohort**, not
the old 6-error demo. Pilot uses .99 selected only from validation: grid .01–1, maximum F1, then
fewer FP, then lower threshold. Full sweep is in the local threshold artifact. No test-driven
threshold adjustment was made. New threshold is **not approved for deployment**.

| Metric | Baseline .85 | Pilot .99 | Status / denominator |
|---|---:|---:|---|
| TP / FP / FN / TN | 485 / 0 / 1,429 / 29 | 990 / 15 / 924 / 14 | Measured, 1,943 samples |
| Synthetic mismatch recall | 25.3396% | 51.7241% | TP/(TP+FN): 485/1,914 → 990/1,914 |
| Precision, synthetic cohort | 100% | 98.5075% | TP/(TP+FP): 485/485 → 990/1,005 |
| F1, synthetic cohort | 40.4335% | 67.8314% | 2TP/(2TP+FP+FN): 970/2,399 → 1,980/2,919 |
| FPR, clean anchors | 0% | 51.7241% | FP/(FP+TN): 0/29 → 15/29 |
| Natural mismatch recall | N/A | N/A | 110 paired cases pending, zero confirmed |
| Independent reprojection mean / median / P95 | N/A | N/A | Zero accepted independent correspondences |

All confusion counts and four formulas were independently recounted from the exported score CSV.
For the binary alarm metric, positive REVIEW is FN and negative REVIEW is TN; TN does **not** mean
the checker proved correctness. REVIEW counts and eligible-only results are reported separately.

**Critical interpretation:** .99 falsely flags **15/15 eligible clean test anchors (100% FPR)**.
Validation likewise flags 8/8 eligible clean anchors. Each anchor contributes 66 corruptions and
only one clean sample; precision/F1 reflect this artificial prevalence, not production quality.
Do not advertise the pilot's higher recall as improved useful discrimination. Preserve the frozen
test results; any FPR/cost-constrained threshold experiment requires a preregistered new holdout.

| Test error type | Corrupted | TP | FN, including REVIEW | Recall |
|---|---:|---:|---:|---:|
| Translation | 696 | 360 | 336 | 51.7241% |
| Dimension | 551 | 285 | 266 | 51.7241% |
| Rotation | 348 | 180 | 168 | 51.7241% |
| Vertical / anchor | 174 | 90 | 84 | 51.7241% |
| Compound | 145 | 75 | 70 | 51.7241% |

Yaw 180°: baseline misses all 29 test cases; .99 flags 15, but those same clean anchors already
flag. This is not proof of heading sensitivity. Bbox overlap cannot uniquely determine depth,
full 3D correctness, or symmetric-box orientation.

Natural evaluation was rerun on the original paired A/B/C files: 47+48+15 = 110 scored pairs,
all pending; TP/FP/FN/TN on confirmed pairs are 0/0/0/0, so precision/recall/F1/FPR remain null.
The 64 unpaired-bbox verdicts were not substituted. Blind independent human verdicts remain needed.

Independent physical-point evaluator passes its known 3–4–5 residual and provenance tests, but
has no real accepted correspondence set. Numerical round-trip and synthetic vertex displacement
are **not empirical reprojection error**. KITTI cuboid corners/bbox corners are not substitute
independent landmarks. Visibility, annotation protocol and adjudicated ground truth are still required.

## 5. Test results and confirmed blockers

| Run | Total | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| Original main baseline | 31 | 31 | 0 | 0 |
| AI 1 standalone | 36 | 36 | 0 | 0 |
| Integration after AI 1 merge | 36 | 36 | 0 | 0 |
| Final integration-branch recheck with real KITTI enabled | 36 | 36 | 0 | 0 |
| AI 2 working copy, inherited tests included | 43 | 43 | 0 | 0 |
| New candidate contract suite | 20 | 13 | **7** | 0 |
| **Unique candidate tests, not sum of repeated runs** | **63** | **56** | **7** | **0** |

Python environment configured for this audit: isolated Python 3.15.2 with NumPy/OpenCV/pytest;
exact versions are recorded in the JSON. Real KITTI test enabled via `KITTI_OBJECT_ROOT`.
VS Code had no discovered matching test items, so repository pytest execution was used.
All 31 baseline tests still exist and pass. Final known failures are not marked xfail.

Failure evidence: [contract-v2.txt](../outputs/evaluation/logs/contract-v2.txt),
[JUnit](../outputs/evaluation/logs/contract-v2.xml), and
[new test suite](../validation/test_candidate_contract.py).
AI 2 module references below name the preserved source working copy, not files merged here.

| Blocker | Evidence / source | Required correction |
|---|---|---|
| Invalid cuboid topology scored | AI 2 `kitti_checker/lidar_projection.py:33`, rank-only guard at line 38. Deformed corner, swapped order and duplicate corner each yield IoU `0.11337868480725631` instead of REVIEW. | Validate distinct corners, ordered face/edge topology, opposite-edge consistency, orthogonality with calibrated numeric tolerance; return explicit invalid-geometry reason. Add valid rotated/tilted controls. |
| Nonrelative paths accepted | AI 2 `kitti_checker/synthetic_dataset.py:48`; both `C:/dataset/...` and `/dataset/...` pass suffix-only validation. | Enforce relative ZIP/member or extracted path grammar across Windows and POSIX; validate modality/frame identity. |
| Uninterpretable errors accepted | AI 2 `kitti_checker/synthetic_dataset.py:53`; `[{}]` and `[{"kind":"unknown"}]` accepted. | Validate allowed operation types, required finite parameters/axes, positive scale, family/seed consistency and geometry replay. Do not change truth to fit scores. |
| Uncommitted AI 2 | Branch tip contains AI 1, not the new checker. | Engineer must finish/review/commit handoff; merge only after blockers fixed and re-audit. |
| CVAT incomplete | Detailed next section; existing Task QC stores results in React state only. | Durable versioned QC result storage and exact-vertex dataset adapter; repeat native UI/API/reload tests. |

Audit harness corrections, not product failures: the initial audit assumed simultaneous width/length
scaling; it was corrected to the documented ordered scaling (rounded calibration axes are not exactly
orthogonal). An initial equality fixture used decimal .5 against a floating result just below .5;
it now tests equality against the actual score. Both initial logs remain locally. The seven final
failures are unaffected. The first unscoped AI 2 pytest command also hit three permission errors in
old output directories; the explicit `pytest tests` run passed, without deleting/changing those folders.
A final branch recheck initially omitted `KITTI_OBJECT_ROOT` and reported 35 passed / 1 skipped;
the corrected real-data-enabled recheck reported 36 passed / 0 skipped. Both logs are retained.

Historical regression: real KITTI demo report equals the checked-in report exactly (**5/6** injected
errors); drawn-image demo also equals its checked-in report (**4/5**). These are different cohorts.
The six real-image corruption fixtures, original reports and source hashes remain intact.
Historical 42.0152 → 0 px is **oracle restoration**, not automatic correction or empirical residual.

## 6. CVAT acceptance, isolation and rollback

At audit start all `m44-kitti-acceptance` containers were stopped; old documentation's running-state
claim was not reused. Inspected Compose project labels, network, mounts and published port, then
started only existing isolated containers. Verified separate project-prefixed volumes and
`127.0.0.1:18080`; no changes to main 8080, no production migrations, no image deployment.
Existing UI/server image digests and pinned upstream base are recorded in the JSON.

| CVAT check | Result |
|---|---|
| Fresh build | N/A; existing images reused, not represented as a new successful build |
| Task-QC logic and LiDAR parity | PASS; Task QC script and all 9 parity suites, read-only source mount, no-network disposable Node container |
| Authenticated Task 11 UI | PASS for **historical camera-label demo**: 7 frames, 42 pairs, 5 FLAG / 28 REVIEW / 9 PASS at .85 |
| Pair/frame mapping | PASS: `910008/K6`, job 23 frame 2, filename `910008.png`, 1242×375; opens correct job frame |
| Visualization / score / warning | PASS: real image, bbox/cuboid, displayed IoU .024, mean edge 36.7 px, FLAG |
| Read-only API / media | HTTP 200 annotations/meta/original frame; original media hash equals KITTI `000008` |
| Annotation immutability | PASS in tested scope: same task-11 annotation hash before, after scan, after reload; task has empty source annotations |
| Compressed frame chunk | HTTP 200, 569,486 bytes after starting isolated chunk workers; initial 503 retained as environment history |
| QC result persistence | **FAIL**: full reload/navigation → zero loaded source frames, no result rows, disabled scan until reimport |
| New exact LiDAR-vertex dataset in native CVAT | **NOT IMPLEMENTED**; offline viewer is not a CVAT panel |
| New review-database write/export test | NOT RUN; no reviewer verdicts or source annotations mutated |
| Overall requested CVAT integration | **FAIL** |

Task annotation SHA-256 before/after/reload:
`dba64b0dc328c04fbc499ce179b308a6a9f1c413e35bfe4ffd77bee04a73199f`.
Original frame SHA-256:
`5b988d2a04d51850610b38ce50a66fd4027f3f5e645e5f2198d0522f4cf9a640`.
Local screenshots: [overlay](../outputs/evaluation/cvat-overlay.png),
[after reload](../outputs/evaluation/cvat-after-reload.png).

Persistence implementation location: [Task-QC patch](../integration/cvat-v2.74.1-kitti-task-qc.patch)
stores `sources` and `result` in `useState` near lines 105–109; no durable store for these results.
Blind-review DB persistence is a separate feature and does not satisfy QC-result persistence.

Rollback: no source patch, image, annotation, media or DB replacement occurred. Return only the
13 isolated containers started for this audit to stopped state; leave the already-failed vector
container unchanged. Never use `down -v`, remove volumes, or touch production containers.
This restoration was performed and verified: no isolated acceptance containers remained running.
Keep the integration branch and all source worktrees. A future isolated build must use unique
image tags, inspect resolved Compose ports/mounts, back up its own review DB, and retain previous
image digests for rollback. Do not deploy the new threshold or run production migrations.

## 7. Measured performance and stability

Single warm local run, 9,112 records; not a statistically replicated benchmark:

- Complete batch (load, score, reports and viewer): **11.9878 s**, **760.105 samples/s**.
- Per-sample exact-vertex measurement: mean **0.22054 ms**, median **0.20330 ms**, P95 **0.28399 ms**.
- Per-frame checker-only latency: **N/A**. Per-frame audit timings are in JSON but include independent
  geometry assertions and must not be presented as pure checker frame latency.
- Memory: **N/A**, not measured. Batch exceptions: **0/9,112** on the delivered reviewed dataset.
- Projection-invalid rate: **2/9,112 = 0.02195%**; held-out **1/1,943 = 0.05147%**.

Timing excludes independent source hashing/replay from the complete-batch number. No geometric
checks or difficult cases were removed for performance. Malformed-input acceptance remains a
separate correctness failure, not concealed by the zero-exception valid-dataset measurement.

## 8. Release gates and remaining work

| Gate | Status | Reason |
|---|---|---|
| A — source integrity | FAIL release readiness | Source preserved, but AI 2 implementation has no commit/handoff. |
| B — data integrity | FAIL contract readiness | Delivered dataset PASS; parser does not enforce relative-path/error metadata contract. |
| C — functionality | FAIL | Malformed cuboids scored; native new-dataset integration and persistence incomplete. |
| D — tests | FAIL | 7 reproducible new failures; 31 legacy regressions pass. |
| E — scientific validity | PASS | Correct formulas, explicit poor FPR, synthetic/natural separation and honest N/A. |
| F — documentation | PASS | This report, README/HANDOFF notice, machine-readable results, evidence and rerun instructions. |

Next owner/engineer steps, in order: fix the seven red tests on a completed AI 2 handoff; commit it;
repeat independent audit; merge it with `--no-ff` only after its severe errors are resolved; build and
accept the native exact-vertex adapter and durable QC result workflow in isolation; rerun all gates.
Independent natural verdicts and physical landmarks must come from a real blind-review protocol,
not this checker. N/A is scientifically valid and is not itself a reason to manufacture ground truth.

Before any future main merge, fetch again, integrate any new main commits into integration, rerun
affected tests, verify both feature ancestries, create the main merge commit, smoke-test and confirm
clean trees before pushing. Use a PR if protection requires it. **This report authorizes no bypass.**

## 9. Reproduction

Run from the dedicated integration worktree. Use the configured isolated interpreter; install
requirements and pytest into that environment, never a global/base environment. New output and
temporary directory names are required; do not overwrite this evidence or reviewed data.

```powershell
$py = (Resolve-Path '.venv/Scripts/python.exe').Path
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:KITTI_OBJECT_ROOT = 'C:/Users/ad/Desktop/VinAI/6. Dataset/KITTI/object'
$env:M44_CANDIDATE = (Resolve-Path '../checker-evaluation').Path
& $py -m pytest tests -q -p no:cacheprovider --basetemp=outputs/retest-integration
# Candidate's existing suite (contains AI 1 and baseline): run with its own cwd.
Push-Location ../checker-evaluation
& $py -m pytest tests -q -p no:cacheprovider --basetemp=../final-validation/outputs/retest-candidate
Pop-Location
# Expected currently: 13 passed, 7 failed. Do not omit this release-gate suite.
& $py -m pytest validation -q -p no:cacheprovider --basetemp=outputs/retest-contract
& $py integration/final_audit.py --candidate ../checker-evaluation `
  --input ../synthetic-kitti-data/outputs/synthetic_kitti_v1_reviewed `
  --out outputs/evaluation/reaudit-new
```

The quantitative audit requires the recorded candidate content hashes; source changes invalidate
the old result. [Report assembler](../integration/final_release_report.py) reads the saved audit,
JUnit and CVAT observations; it is not a new test execution or a release approval.
Its exclusive output writes intentionally refuse overwriting the final JSON/CSV.

## 10. Owner checklist

AI 1 **PASS**; AI 2 **FAIL**; overall integration **FAIL**; legacy regression **PASS**;
valid-data projection **PASS** with malformed-cuboid validation **FAIL**; reviewed dataset integrity
**PASS**; synthetic test recall **51.7241%**, clean FPR **51.7241%**; natural evaluation **N/A**;
independent reprojection **N/A**; requested CVAT integration **FAIL**; release gates **FAIL**;
main merge **NOT DONE**, main `e219a1df163d33e5bd4393900d81c15edc9a8196`; push **NOT DONE**.
