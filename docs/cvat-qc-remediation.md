# Native exact-vertex QC and durable runs

Use a new dedicated CVAT checkout at `51c9bb3f2936871424f0f24bafeafe4a983afdc5`.
Apply, in order, the existing Task QC patch, existing blind-review patch, then
`integration/cvat-v2.74.1-m44-qc-persistence.patch`. The last patch is incremental and was checked
against the first two applied to the pinned tree. Alternatively, the source installer
`integration/cvat_qc/apply.py` applies the last stage with pinned-source guards; **do not use both**.
Copy this branch's `kitti_checker` package into the CVAT build context. Build server with
`integration/cvat_qc/Dockerfile.server` and UI with the pinned project's Dockerfile.ui (the measured
local build disables minification, as did the previous acceptance build). Use unique image tags.

Measured isolated project: `m44-ai2-remediation-20261211`, `127.0.0.1:18081`, separate network and
project-prefixed volumes. Production 8080 and historical 18080 are untouched. Local Compose files,
DB dumps before migrations 0109/0110, build logs and QA credentials are under the ignored new output
directory. Never commit these credentials/dumps. Inspect resolved Compose config before starting;
do not reuse production mounts, container names, DB or ports.

Packet export (all records by default; `--frames` explicitly selects a QA subset):

```powershell
python -m integration.cvat_exact_export --input ../synthetic-kitti-data/outputs/synthetic_kitti_v1_reviewed --out outputs/new-native-packet --frames 005238 007121
```

Create a QA camera-image task using the exported task-images ZIP. Open **M44 · Exact LiDAR QC**,
load the exact-vertices JSON. Server verifies frame filename/job mapping and original image hash,
retains exact vertices, recomputes projection and saves a run in PostgreSQL. Reload or navigate away
and return: the panel loads its run from the API, without re-upload. Existing **QC KITTI Object** uses
the same persistent store for camera-label runs. `qc_mode` disambiguates the run types.

POST requires the current annotation digest from GET; stale requests return 409. Result IDs are
content-addressed and unique per task. A historical result becomes stale when annotation digest
changes. QC and separate review never update source annotations. Reviewer GET returns only their
own decisions; exact review strips score/alarm fields. Synthetic sample IDs still reveal family,
so this is not the natural blind-review package.

Test driver: `integration/cvat_qc/smoke.py` is intentionally restricted to this isolated project/port.
It creates dedicated QA tasks/account on first use; `--resume-from` reuses prior local credentials
and task IDs without resetting accounts. Use a new `--out` every run. It does not operate on Task 11
in the historical stack. Separate-review QA verdicts are marked fixture-only, not human evidence.

Rollback: save review exports first, stop only the remediation project and retain its volumes.
To compare old images, use a separate disposable restored DB clone; do not reverse migrations on
the active review DB. Pre-migration dumps and old image tags remain available. Never `down -v`,
delete source data, run a production migration or replace production images.
