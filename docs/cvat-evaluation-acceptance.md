# CVAT evaluation acceptance and rollback

Current-session evidence: Docker lists project `m44-kitti-acceptance`, with Traefik bound only to
127.0.0.1:18080. Main Traefik remains on 8080. Browser serves CVAT and redirects to login.
No new native build/deployment was made; do not substitute historical acceptance for a new UI test.

Read [existing apply/build instructions](cvat-integration.md) for the exact pinned upstream
`51c9bb3f2936871424f0f24bafeafe4a983afdc5`. Apply Task QC first, then blind review.
The first patch changes task QC UI/utilities; the second adds review UI/API and persistent review DB.
Inspect each patch with `git apply --stat` and `git apply --check` in a clean dedicated checkout.
Never apply to the production checkout or overwrite existing work.

Verified again against the existing patched source checkout:

```powershell
node dev/verify_m44_kitti_task_qc.mjs
node dev/verify_m44_parity.mjs
```

Task QC passed K6 baseline/two shifts, priority, frame/source mapping. Parity passed all nine suites.
Here Node was run via existing `node:lts-slim` image with `--pull never --network none` and a
read-only bind mount. These are logic tests, not a fresh build or authenticated UI acceptance.

## Build/test gate for future deployment

1. Snapshot the isolated Compose config, image IDs and review DB before any deployment.
2. Build UI and review-server images under new unique tags using the existing guide. Apply only
   the isolated Compose files whose resolved published port is 127.0.0.1:18080. Check `docker compose config` first.
3. Run both scripts above, then log into a dedicated QA task (never change A/B/C source annotations).
4. Export original QA annotation JSON and hash it. Run QC, confirm frame/object mapping, score and
   warning details. Switch to blind review and verify no checker score leaks.
5. Save a test verdict in QA, reload, export CSV, run the natural-review validator, and compare
   annotation export hash before/after. Review writes must touch only review storage, not labels.
6. Keep artifacts and logs, then request deployment approval if production is proposed.

## Rollback

No rollback is needed for this session (no deployment). For a future isolated deployment, restore
the previously recorded image tags in the isolated override and recreate only its UI/server services.
Do not use `down -v`, delete volumes, or reverse DB migrations with real review records. Keep DB backup
and new review exports; restore a backup only in a separately verified isolated environment after
checking compatibility. In an unused source checkout, reverse blind-review patch before Task QC:

```powershell
git apply --reverse --check path/to/cvat-v2.74.1-m44-blind-review.patch
git apply --reverse path/to/cvat-v2.74.1-m44-blind-review.patch
git apply --reverse --check path/to/cvat-v2.74.1-kitti-task-qc.patch
git apply --reverse path/to/cvat-v2.74.1-kitti-task-qc.patch
```

Stop on conflicts; never reset or overwrite another person's work. These are source rollback
instructions, not authorization to change production or discard review data.
