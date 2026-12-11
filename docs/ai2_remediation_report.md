# AI 2 remediation handoff — 11 December 2026

## Decision

**Implementation verified for independent re-audit, not production release approval.**
Seven original failures are fixed without editing the independent contract tests. Final Python run:
**118 unique tests passed, 0 failed, 0 skipped** (98 repository tests + 20 independent contract cases).
Native CVAT build/API/UI persistence was exercised on an isolated two-frame, 938-sample task.
All 9,112 reviewed records passed the independent offline audit. Natural metrics and empirical
reprojection remain N/A. No main/integration merge or remote push was performed.

The earlier failed integration report and outputs in the other worktree are unchanged.
All new evidence lives in `outputs/ai2-remediation-20261211/`; selected small evidence is versioned
under [remediation evidence](remediation_evidence/). Media, credentials, DB backups and Docker
checkout/build outputs are not committed.

## A. Contract fixes

| Issue | Before | After | Evidence |
|---|---|---|---|
| Deformed corner | Scored invalid geometry | REVIEW, null score, geometry/projection invalid | Original contract + new geometry tests |
| Swapped corner order | Scored invalid topology | Rejected inconsistent opposite edges/order | Same |
| Duplicate corner | Scored duplicate vertex | Rejected duplicate_vertex | Same |
| Absolute Windows path | Accepted | Field-specific validation error | Original contract + drive/UNC controls |
| Absolute POSIX path | Accepted | Field-specific validation error | Original contract + traversal controls |
| Empty operation | Accepted | Missing parameters/type rejected | Original contract + replay tests |
| Unknown operation | Accepted | Unknown operation rejected | Same |

[Geometry validator](../kitti_checker/cuboid_geometry.py) checks eight finite distinct vertices,
positive independent edge axes, all twelve opposite-edge vectors, six ordered faces and normalized
orthogonality. Length tolerance is `1e-8 m + 1e-6 * max_edge + 64 coordinate ULPs`; normalized dot
tolerance is `1e-5`. These accommodate rounded KITTI transforms without fitting/repairing inputs.
Rotated, tilted, differently scaled and calibration-round-trip valid controls pass. Invalid depth
and valid-but-outside-image cases remain distinct. Additional diagnostics retain legacy depth tests
whose fixtures also deform a corner; no invalid geometry is projected or scored.

[Operation contract](../kitti_checker/corruption_contract.py) permits only existing generator operations:
translation, dimension, rotation, vertical and width/length swap; compound sequences follow the
existing five ordered family combinations. It enforces finite values, positive scales, axes, integer
seed, exact parameter names and unit conventions. Every corrupted sample is replayed and compared
to stored vertices at absolute `1e-8 m` tolerance. Ground truth was not changed.

[Structural parser](../kitti_checker/synthetic_dataset.py) is separate from the production
[source-verifying adapter](../kitti_checker/verified_dataset.py). The parser can inspect metadata
without mounted media; only the latter certifies source association/topology. Evaluation and native
packet export use the source-verifying boundary. Paths must exactly match extracted training members
or their modality ZIP references, use forward slashes, and not escape the root through links.
The original parser unit fixture is not canonical geometry; it remains a structural-only fixture,
not evidence that it would be accepted by the production adapter.

## B. Implementation / API / DB

New Python modules: geometry/operation validation, verified source adapter, validation-only threshold
tradeoff, exact CVAT packet export and two-reviewer natural review preparation/adjudication.
Modified checker modules: LiDAR measurement, dataset parser, synthetic evaluation, reprojection evaluator.
No AI 1 generator, inherited regression test, fixture, dataset or original scoring formula was edited.

CVAT v2.74.1 pinned base: `51c9bb3f2936871424f0f24bafeafe4a983afdc5`.
Apply the existing Task QC and blind-review patches, then
[new incremental patch](../integration/cvat-v2.74.1-m44-qc-persistence.patch). It adds:

- `GET/POST /api/tasks/{id}/m44-qc`: immutable, task-scoped result runs; `qc_mode`, `result_id`,
  `frame_id`, `object_id`, `sample_id` query filters. The `qc_mode` name avoids CVAT's existing task
  `mode` filter. Permission checks use the existing task authorization scopes.
- PostgreSQL `M44QCRun` (migration 0109), separate from annotations. Content-addressed result ID,
  annotation digest/version, checker version, timestamp, original packet and computed rows. Duplicate
  submissions return the same record. Stale POST returns 409; reads label historical results stale.
- Native exact-vertex panel preserving all XYZ triples, twelve edges, calibration, identities and
  metadata. No center/dimensions/yaw approximation. Server recomputes scores, checks label/calibration
  hashes and exact original task-image SHA-256. Camera-image tasks are supported; no claim of native
  3D point-cloud annotation import. Exact geometry is stored as QC evidence, not CVAT source cuboids.
- Existing camera Task QC now saves to the same backend and restores sources/results after reload.
- `GET/PUT /api/tasks/{id}/m44-qc-review`, reviewer-owned `M44QCReview` (migration 0110), separate native
  review panel, confidence/reason/attestation and export. Score/alarm fields are absent from this API.
  It is a **synthetic QC review**, not independent natural ground truth. Sample identifiers can reveal
  synthetic family; use the separate natural package for genuinely blind natural evaluation.

The existing job-level blind-review tables remain intact: they hold a different frozen natural
case packet contract. The new review table references exact QC runs, not a duplicate of that job packet.

## C. Executed tests

| Run | Outcome |
|---|---|
| Before remediation, unchanged external contract | 13 passed / 7 failed |
| P0 inherited + contract | 63/63 passed |
| P0 expanded geometry/path/operation controls | 96/96 passed |
| P2 review/threshold/provenance controls | 109/109 passed |
| Final metadata replay/root escape controls included | **118/118 passed** |
| Independent dataset audit | 9,112 replayed, 136 clean, 8,976 corrupt; 40 selected/36 nonempty frames |
| Original 31 baseline and AI 1's 5 additions | Retained byte-identically and passed inside final suite |
| Original AI 2 seven tests | Retained and passed inside final suite |
| CVAT builds | Server and UI built; UI webpack succeeds with upstream warnings |
| CVAT API | Save/read, exact parity, duplicate idempotence, frame/object query, stale-version rejection, invalid schema/geometry/metadata/mapping/calibration/image rejection, anonymous denial, export/reload PASS |
| CVAT browser | Native packet upload, real image/score/warning, invalid sample, reload, task 1 → task 2 → task 1 restoration PASS |
| PostgreSQL checks | Durable rows, unique run, stale-read handling with mocked source digest PASS |
| Separate review | 938 score-free rows, QA save/read, invalid case/attestation rejection, persisted decision visible after browser reload PASS |

Counts are distinct test cases, not the sum of repeated runs. API/browser assertions are reported
separately and are not added to the 118 pytest count. Source annotations were never deliberately
edited to test stale detection; a mocked digest tests that branch, and API tests submit a stale version.
Both QA tasks start with empty annotations: immutability evidence is scoped accordingly.

Full-dataset hashes: 160 source members and 9,114 handoff files unchanged. No duplicate IDs/leakage.
Two invalid projections retained. Numerical round-trip max `2.1316e-14 m`, projection parity
`7.276e-12 px`; these are numerical checks, not empirical reprojection error.
Historical real-image six-corruption and drawn-image five-corruption fixtures remain unchanged.

CVAT native validation: 938 records from `005238` and `007121`, including one invalid-depth sample;
exact vertex maximum representation error **0 m**. Task annotation digest before/after API run:
`f0e5014be513143b6734b2ab56352b92e85cef8a7b47489bc14498a8cd851d1a`.

## D. Metrics and limitations

Frozen held-out cohort: 29 clean + 1,914 corrupted. Historical thresholds retained; no test retuning.

| Metric | .85 baseline | .99 pilot | Definition |
|---|---:|---:|---|
| Synthetic recall | 485/1914 = 25.3396% | 990/1914 = 51.7241% | TP/(TP+FN) |
| Precision | 485/485 = 100% | 990/1005 = 98.5075% | TP/(TP+FP) |
| F1 | 970/2399 = 40.4335% | 1980/2919 = 67.8314% | 2TP/(2TP+FP+FN) |
| Clean FPR | 0/29 | 15/29 = 51.7241% | FP/(FP+TN) |
| Review rate | 938/1943 = 48.2759% | Same | REVIEW/all |
| Eligible clean FPR | 0/15 | 15/15 = 100% | eligible clean false alarms |
| Natural precision/recall/F1 | N/A | N/A | 110 pending, zero real confirmed paired verdicts |
| Independent reprojection mean/median/P95 | N/A | N/A | zero accepted independent correspondences |

[Threshold tradeoff](../kitti_checker/threshold_tradeoff.py) reports all 100 thresholds on the
**1,474 validation samples / 22 anchors only**, including sample metrics, macro/per-object recall,
family/severity, clean FPR, eligibility and review rate. Deployment threshold remains null.
66 correlated corruptions per clean anchor distort precision/F1; no production-readiness claim.
Yaw 180° and other 3D ambiguities remain intrinsic limitations of envelope IoU.
Keep 5/6 real-image and 4/5 drawn-image history distinct; 42.0152 → 0 px is oracle restoration,
not automatic correction. No reviewer verdict or pixel landmark was fabricated for metrics.

## E. Git handoff and reproduction

Branch: `feature/m44-checker-evaluation`. Parent of the preserved implementation is AI 1
`a593095fc8ff7f4b80a22fb14b6be7fd9fc85e3b`. Commit `1261e66c9222d51a6b64799c8034051ee8876d14`
preserves all 14 pre-remediation AI 2 files after exact hash/ownership verification. Remediation
and documentation follow as normal commits; resolve final hash with `git rev-parse HEAD` and review
changes using `git diff a593095..HEAD --stat`. No squash/rewrite, merge or push.

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:M44_CANDIDATE=(Get-Location).Path
$env:KITTI_OBJECT_ROOT='C:/Users/ad/Desktop/VinAI/6. Dataset/KITTI/object'
& .venv/Scripts/python.exe -m pytest tests ../final-validation/validation/test_candidate_contract.py -q -p no:cacheprovider --basetemp=outputs/new-retest
& .venv/Scripts/python.exe ../final-validation/integration/final_audit.py --candidate . --input ../synthetic-kitti-data/outputs/synthetic_kitti_v1_reviewed --out outputs/new-independent-audit
```

Use new output directories. For native build/replay follow [CVAT remediation](cvat-qc-remediation.md).
An independent integrator must re-run the unchanged external contract and all gates before merging.

## F. Remaining owner/reviewer work

- Independent audit and release decision; no self-approved release readiness.
- Approve false-positive cost and preregister a fresh holdout before operational threshold selection.
- Two real reviewers for the 110 natural pairs and independent accepted physical landmarks.
- Broader native CVAT task coverage beyond the measured two-frame QA subset; load/performance and
  concurrent annotation edits were not stress-tested. Full-dataset source validation is offline.
- Upstream optional analytics/preview requests emitted 503/404 in the isolated stack; QC routes,
  original media and persistence passed. This is not a certification of all CVAT features.
- Keep DB backups/private QA credentials local; preserve test environment for re-audit or stop only
  its explicitly named Compose project. Never touch production 8080 or old acceptance volumes.

Final recheck: [dataset-audit-final.json](remediation_evidence/dataset-audit-final.json) confirms all 9,112 records, unchanged source/handoff hashes and unchanged exported pixels. Django reports no model/migration drift; Task QC parity and all nine inherited LiDAR parity suites pass.

Implementation commit: `fe221b1e2ba209aab7e4c4375413c4f7f722b06d`; parent: `1261e66c9222d51a6b64799c8034051ee8876d14`. The following documentation commit completes the handoff; its hash is obtained with `git log -1 --format=%H -- docs/ai2_remediation_report.md`. Working tree is checked clean after that commit.
