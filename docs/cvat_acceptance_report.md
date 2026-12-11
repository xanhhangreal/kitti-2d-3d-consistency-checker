# M44 CVAT QA acceptance — non-empty annotation and restore

**Date:** 11/12/2026. **Verdict:** PARTIAL PASS; Demo/Pilot merge gate remains conditional.

## Scope and isolation

- QA Compose project: `m44-ai2-remediation-20261211`; only Traefik published `127.0.0.1:18081`. Server and DB used project-prefixed volumes. No port 8080 or historical CVAT task was changed.
- Disposable CVAT task **#3**, job **#3**, one original KITTI camera frame `005238`, four source objects (K1–K4) in the exact-vertex packet, 268 samples. A single CVAT `Car` rectangle was created as a **non-empty QA source annotation** for immutability/version testing; it is not a new KITTI ground-truth verdict.
- Reproducible driver: [`acceptance_nonempty.py`](../integration/cvat_qc/acceptance_nonempty.py). Packet: ignored local `outputs/cvat-acceptance-packet-20261211/`. Credentials, packet media and DB dump remain under ignored `outputs/`, not in Git.

## Results

| Check | Observed result |
|---|---|
| Non-empty source annotation | 1 CVAT shape on task #3/job #3 before QC. Source annotation SHA-256 before/after QC: `e482534d6816248f6e9d73e24dbbb328de921ecf6189e8edc3b2a4f96be3de20` both times. |
| QC save/read | 268 rows saved; a second authenticated API session read the same result ID `5895658b2433b3db4f43838f07f02c2f2a32e2aaab5900c4a87be9939f0df5f9`. Duplicate POST returned the same ID. |
| UI full reload | Task #3 exact LiDAR panel restored 268 rows after browser reload and showed `STALE` after source edit. Mapped identity shown: task 3 / job 3 / frame 005238 / object 1 / sample 005238-K1-clean. |
| Concurrent/stale source | Two independent API sessions of the same QA account. Session B changed the disposable shape; SHA-256 became `2209fb9ca9c123402c0b7192d5d8bf9f7defc9ed982109b0a05a0c2690e4a549`. Session A's old-version POST returned 409; historical result read as stale. This checks interleaved sessions, not simultaneous high-load multi-user editing. |
| Backup/restore | PostgreSQL custom-format backup SHA-256 `82BF95F510B5A79A3CE59F2124A6A0CD10132286EB9F8F8F32593ECFD619ED1E` restored with `pg_restore --exit-on-error` into a separate, networkless PostgreSQL 15 clone. Clone had QC runs by task `1:2, 2:1, 3:2`, 2 QC review records and 1 task-3 source shape, matching the original DB. That temporary clone was stopped. |
| Application read on restored clone | A second **Compose clone** `m44-acceptance-clone-20261211` with project-prefixed network/volumes and port `127.0.0.1:18082` restored the same backup. Its authenticated API read task #3's 268-row stale QC run and 1 source shape; task #1's separate QC review API returned 938 rows and 1 reviewer decision. The source data volume was copied read-only into an isolated clone volume. No source QA volume or DB was replaced. |
| Clone UI reload | **Not proven.** The cloned UI login succeeded but a temporary non-owner account initially received 403 on task #3. After granting clone-only superuser access, the page remained on `Connecting...`/503 during heavy local load; the Docker daemon later became unavailable. Do not count this as UI restore acceptance. |
| Regression/dataset | 98 repository tests plus 20 contract tests passed (**118/118**) with `KITTI_OBJECT_ROOT` and `M44_CANDIDATE` set. Independent audit on `c960f71f517d762d003df3a12f1f12d72ecf9f4d` replayed 9,112/9,112 samples; 0 duplicate IDs, 0 split leakage, unchanged source/handoff and 2 retained projection-invalid samples. |

After documentation/tooling commits, the same 118/118 tests and 9,112/9,112 independent audit passed again on integration commit `2c09f214303728c0287b200177cde0b7bae776c6`. Local audit output: `outputs/evaluation/acceptance-independent-audit-head-20261211/audit.json`.

Machine-readable local evidence: `outputs/cvat-acceptance-nonempty-final-20261211/report.json` (SHA-256 `373A8A6CA032ACB2B75DBDE6519B0FABFE03C3656EB1F6468CB78C2437F37B17`) and `outputs/evaluation/acceptance-independent-audit-20261211/audit.json`. The earlier failed first run created task #3; the driver was corrected to query `/labels?task_id=3` and omit server-assigned shape IDs on annotation replacement. The successful run reused only that disposable task.

## Remaining gate work

1. Complete **full browser reload on the restored Compose clone** after Docker is available and the clone is healthy. Its QC/review API reads passed; the UI remained unverified. The clone Compose config is ignored local `outputs/cvat-acceptance-clone-20261211.compose.json`; inspect it again before reuse.
2. Repeat the stale-version test with two distinct QA users and actual overlapping edit timing if the release scope claims multi-user concurrency. Current evidence is two sessions of one account with interleaved operations.
3. If source-annotation immutability must cover semantically correct KITTI labels rather than any non-empty CVAT annotation, import a real QA annotation and repeat the digest comparison.
4. Re-run the 118 tests and independent audit on the exact **release commit** after any further change. The latest 118/118 and 9,112/9,112 runs are on integration commit `2c09f21`, not merged `main`.

**Release decision:** Do not merge/push `main` yet under the roadmap's full CVAT acceptance gate. A bounded demo could be proposed separately with explicit exclusions, but Research Evaluation Complete remains unavailable: natural verdicts and independent physical-point correspondences are still missing, and deployment threshold is null.

**Rollback/recovery:** QA DB backup is retained locally; no active QA data or volume was deleted. The Compose clone and its own volumes were left for inspection, but Docker is currently unavailable, so their runtime status cannot be reconfirmed. Never use `down -v` or restore into the active DB.
