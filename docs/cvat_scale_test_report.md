# M44 scale and offline performance checkpoint

**Date:** 12/12/2026. **Status:** partial WP6 evidence, **not a CVAT scale-test pass**.

## Scope and environment

- Windows 10 Pro 10.0.19045, Intel Core i5-1235U (12 logical processors), 15.7 GiB installed RAM; Python 3.15.2 in the project `.venv`.
- Candidate: integration commit `42d6290bd2bc32668fbf31c4e5b3cef2c9753f76` (code under test), reviewed KITTI handoff digest `b399f9d78ea4d1267065a70c1accc9f41188b5b391a7c5a56dbf47c12a932539`.
- Command for each run: `.venv/Scripts/python.exe integration/final_audit.py --candidate . --input ../synthetic-kitti-data/outputs/synthetic_kitti_v1_reviewed --out outputs/evaluation/benchmark-20261212-runN` (N=1,2,3). Each output directory was fresh. The full independent audit includes file hashing, reading, replay, scoring and report generation; it is **not** isolated checker latency or CVAT API latency.
- All three runs produced `audit.json` with 9,112/9,112 replays, no duplicate IDs, and unchanged candidate/source/handoff. Raw audit outputs and stdout/stderr are under ignored local `outputs/evaluation/benchmark-20261212-run*`.

## Offline observations

| Run | Wall time | Derived throughput | Notes |
|---|---:|---:|---|
| 1 | N/A | N/A | Audit succeeded; first timing wrapper ended before writing its summary. Do not treat it as a measured cold run. |
| 2 | 62.287 s | 146.3 samples/s | Sequential repeat, full-audit wall time. |
| 3 | 53.356 s | 170.8 samples/s | Sequential repeat, full-audit wall time. |

The two measured repeats average 57.822 s and 158.5 samples/s by averaging their individual throughputs. This is **offline full-audit throughput** on one workstation, not a claim about CVAT capacity. The Windows process-property sampling reported 3.3 MiB in both repeats, which is implausibly low for the audit; memory is therefore **N/A**, not a validated peak-RSS figure. Cold/warm cache state was not controlled; no percentile or per-frame checker latency was measured.

## CVAT QA coverage versus scale target

The isolated QA acceptance covers earlier two-frame/938-sample QC evidence plus a one-frame/268-sample real-KITTI acceptance run. The latter survived source-version checks, persistence and full UI reload on a restored Compose clone; see [CVAT acceptance report](cvat_acceptance_report.md). The clone was stopped without deleting volumes, and the source QA stack was restored on port 18081. No staged-load series, import timing, concurrent high-load sessions, UI latency distribution, server memory profile, or 9,112-sample CVAT run was collected.

**WP6 remaining gate:** run staged CVAT QA loads with measured frame/sample counts, import/QC/save/read and UI timings, resource telemetry, simultaneous-user load and recovery. Separately benchmark checker-only latency with controlled cold/warm runs and trustworthy memory instrumentation. Until then, capacity limits and CVAT-scale performance remain N/A.
