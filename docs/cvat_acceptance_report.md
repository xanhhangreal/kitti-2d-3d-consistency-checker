# M44 CVAT QA acceptance — non-empty annotation and restore

**Date:** 11–12/12/2026. **Verdict:** PASS for the stated isolated Demo/Pilot QA scope; not a production-scale or research verdict.

## Completion on 12/12/2026

Docker Desktop was restarted after its daemon became unavailable. Only the isolated restored Compose clone `m44-acceptance-clone-20261211` was started on `127.0.0.1:18082`; the original QA stack was left stopped. Authenticated clone APIs again returned task #3's 268-row stale historical run, 1 source shape, and task #1's 938 review rows with 1 reviewer decision. The cloned CVAT UI then opened task #3, loaded the exact panel, and **after a full browser reload** restored all 268 rows and the STALE warning from the clone backend.

On the clone only, two **distinct** QA users (`m44_remediation_qa`, `m44_clone_ui_qa`) performed an interleaved source edit: user B changed task #3's source annotation after user A read its version. User A's stale QC POST returned HTTP 409, and the old result remained marked stale. This validates two-account version conflict handling, not simultaneous load/stress behavior.

Finally the cloned disposable task's source was replaced with the **four actual `Car` bbox coordinates** from original KITTI `label_2` for frame `005238`. A new 268-row exact QC run was saved. Its source version stayed `a1b68232d602d475653d7651c79a07530c71d894a7d6d5a99a9d6a2954aa4194` before/after QC; new result ID `4dab82b9ea6b207aaafe5bd32ab10ec07d2d6e5e3e374a109a903859ff7a3c8d` was **not stale**. Full UI reload restored this new run, displayed task/job/frame/object/sample mapping, and showed no STALE warning. Source annotations were never written by QC itself.

Machine-readable local observation record: ignored `outputs/cvat-acceptance-clone-20261212.json`, SHA-256 `4824A486BB7F39BD781530F59C9A491151F62DCE5BE29DFB37096A46926652FB`. The browser and API observations are limited to one real KITTI frame/268 samples on the restored clone; no claim of 9,112-sample CVAT load, production readiness, or native point-cloud editing follows. After verification, the clone was stopped without removing its volumes; the original isolated QA Compose project was restarted on port 18081 and its QC API read succeeded.

## Scope and isolation

- QA Compose project: `m44-ai2-remediation-20261211`; only Traefik published `127.0.0.1:18081`. Server and DB used project-prefixed volumes. No port 8080 or historical CVAT task was changed.
- Disposable CVAT task **#3**, job **#3**, one original KITTI camera frame `005238`, four source objects (K1–K4) in the exact-vertex packet, 268 samples. A single CVAT `Car` rectangle was created as a **non-empty QA source annotation** for immutability/version testing; it is not a new KITTI ground-truth verdict.
- Reproducible driver: [`acceptance_nonempty.py`](../integration/cvat_qc/acceptance_nonempty.py). Packet: ignored local `outputs/cvat-acceptance-packet-20261211/`. Credentials, packet media and DB dump remain under ignored `outputs/`, not in Git.

## Initial results on 11/12/2026 (historical; see completion above)

| Check | Observed result |
|---|---|
| Non-empty source annotation | 1 CVAT shape on task #3/job #3 before QC. Source annotation SHA-256 before/after QC: `e482534d6816248f6e9d73e24dbbb328de921ecf6189e8edc3b2a4f96be3de20` both times. |
| QC save/read | 268 rows saved; a second authenticated API session read the same result ID `5895658b2433b3db4f43838f07f02c2f2a32e2aaab5900c4a87be9939f0df5f9`. Duplicate POST returned the same ID. |
| UI full reload | Task #3 exact LiDAR panel restored 268 rows after browser reload and showed `STALE` after source edit. Mapped identity shown: task 3 / job 3 / frame 005238 / object 1 / sample 005238-K1-clean. |
| Concurrent/stale source | Two independent API sessions of the same QA account. Session B changed the disposable shape; SHA-256 became `2209fb9ca9c123402c0b7192d5d8bf9f7defc9ed982109b0a05a0c2690e4a549`. Session A's old-version POST returned 409; historical result read as stale. This checks interleaved sessions, not simultaneous high-load multi-user editing. |
| Backup/restore | PostgreSQL custom-format backup SHA-256 `82BF95F510B5A79A3CE59F2124A6A0CD10132286EB9F8F8F32593ECFD619ED1E` restored with `pg_restore --exit-on-error` into a separate, networkless PostgreSQL 15 clone. Clone had QC runs by task `1:2, 2:1, 3:2`, 2 QC review records and 1 task-3 source shape, matching the original DB. That temporary clone was stopped. |
| Application read on restored clone | A second **Compose clone** `m44-acceptance-clone-20261211` with project-prefixed network/volumes and port `127.0.0.1:18082` restored the same backup. Its authenticated API read task #3's 268-row stale QC run and 1 source shape; task #1's separate QC review API returned 938 rows and 1 reviewer decision. The source data volume was copied read-only into an isolated clone volume. No source QA volume or DB was replaced. |
| Clone UI reload | **Not proven on 11/12.** The cloned UI login succeeded but a temporary non-owner account initially received 403 on task #3. After granting clone-only superuser access, the page remained on `Connecting...`/503 during heavy local load; the Docker daemon later became unavailable. This check passed on 12/12 as recorded above. |
| Regression/dataset | 98 repository tests plus 20 contract tests passed (**118/118**) with `KITTI_OBJECT_ROOT` and `M44_CANDIDATE` set. Independent audit on `c960f71f517d762d003df3a12f1f12d72ecf9f4d` replayed 9,112/9,112 samples; 0 duplicate IDs, 0 split leakage, unchanged source/handoff and 2 retained projection-invalid samples. |

After documentation/tooling commits, the same 118/118 tests and 9,112/9,112 independent audit passed again on integration commit `2c09f214303728c0287b200177cde0b7bae776c6`. Local audit output: `outputs/evaluation/acceptance-independent-audit-head-20261211/audit.json`.

Machine-readable local evidence: `outputs/cvat-acceptance-nonempty-final-20261211/report.json` (SHA-256 `373A8A6CA032ACB2B75DBDE6519B0FABFE03C3656EB1F6468CB78C2437F37B17`) and `outputs/evaluation/acceptance-independent-audit-20261211/audit.json`. The earlier failed first run created task #3; the driver was corrected to query `/labels?task_id=3` and omit server-assigned shape IDs on annotation replacement. The successful run reused only that disposable task.

## Remaining release work

1. Re-run the 118 tests and independent audit on the exact **release commit** after any further change. The latest 118/118 and 9,112/9,112 runs are on integration commit `42d6290`, not merged `main`.
2. If the release promises simultaneous multi-user load or all-9,112-sample native CVAT operation, perform a separate stress test; these are outside the accepted bounded Demo/Pilot scope.

**Release decision:** The bounded CVAT acceptance checkpoint is now satisfied. A Demo/Pilot release may proceed after release diff/retest and the owner's explicit acceptance of this bounded scope. Research Evaluation Complete remains unavailable: natural verdicts and independent physical-point correspondences are still missing, and deployment threshold is null.

**Rollback/recovery:** QA DB backup is retained locally; no active QA data or volume was deleted. The Compose clone uses its own network, DB/media volumes and port 18082. Stop it without deleting volumes after evidence capture. Never use `down -v` or restore into the active DB.
