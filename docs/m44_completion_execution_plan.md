# Kế hoạch thực thi hoàn thiện M44

**Ngày lập:** 11/12/2026

**Căn cứ:** roadmap `M44_roadmap_hoan_thien_du_an.md`, [audit tích hợp v2](final_integration_report_v2.md), [evaluation protocol](evaluation_protocol.md).
**Phạm vi:** KITTI Object 2D–3D checker và CVAT QC pilot. Tracking là nhánh mở rộng, không phải điều kiện thay thế cho ground truth Object.

## 1. Đích đến và trạng thái xuất phát

Mục tiêu cuối là **Research Evaluation Complete**, không chỉ có demo chạy được. Chia làm hai mốc phát hành độc lập:

| Mốc | Điều kiện tối thiểu | Trạng thái hiện tại |
|---|---|---|
| M1 — Demo/Pilot | CVAT acceptance gate đạt, tích hợp vào `main`, smoke test và release notes; ghi rõ giới hạn triển khai | Conditional, chưa merge/push |
| M2 — Research Evaluation Complete | Natural ground truth, independent reprojection, threshold/holdout, benchmark và báo cáo tái lập | Chưa đạt |

Theo audit v2, 118/118 tests đạt; 9.112 mẫu gồm 136 clean và 8.976 corrupted được kiểm tra độc lập. Test đóng băng gồm 29 clean anchors và 1.914 corrupted samples. Ngưỡng 0,99 **không được triển khai**: 15/15 eligible-clean anchors bị false flag. Natural Mismatch Recall và Independent Reprojection Error đều **N/A**. Các con số này là mốc kiểm chứng, không tự động là trạng thái mới nhất; xác nhận lại trước khi thực thi.

## 2. Quy tắc triển khai

1. Không viết lại lõi projection/generator nếu chưa có lỗi tái hiện được. Giữ frozen test và lịch sử audit nguyên vẹn.
2. Mọi dữ liệu nguồn, review verdict, QC result và benchmark có manifest, phiên bản, hash, người tạo và thời điểm; không ghi đè evidence cũ. `outputs/` bị Git bỏ qua nên cần lưu bản evidence có kiểm soát ngoài repo và ghi checksum trong báo cáo.
3. Không dùng prediction của checker làm ground truth; reviewer phải mù với score, FLAG/PASS/REVIEW. `uncertain` không bị ép thành nhãn nhị phân.
4. Không nhập nhằng ba loại bằng chứng: lỗi synthetic trên KITTI thật, mismatch tự nhiên được người duyệt xác nhận, và sai số chiếu đo bằng correspondence vật lý độc lập.
5. Thao tác CVAT chỉ ở project QA được xác minh; backup/restore thử trên clone, không đụng DB đang dùng và không xóa volume. Trước merge/push phải fetch, kiểm tra remote và các worktree đang có thay đổi.

## 3. Work packages và cổng nghiệm thu

### WP0 — Chốt baseline tái lập (P0, trước mọi thay đổi)

**Phụ trách:** kỹ thuật tích hợp. **Dự kiến:** 0,5–1 ngày.

- Ghi commit/ref thực tế của integration, `main`, remote, trạng thái mọi worktree; không chạm các thay đổi chưa commit ở worktree khác.
- Đối chiếu input dataset, manifest/hash, audit JSON, cấu hình CVAT QA, phiên bản image/database và 118 tests. Ghi các khác biệt so với audit v2, không mặc định mốc cũ còn đúng.
- Lập evidence register: ID, nguồn, hash, vị trí lưu, người chịu trách nhiệm, trạng thái `verified/pending`; tách dữ liệu nhạy cảm/reviewer khỏi Git.

**Done:** baseline và danh sách delta được ghi; không còn đường dẫn hoặc phiên bản đầu vào mơ hồ.

### WP1 — Đóng CVAT acceptance gate (P0, mở khóa M1)

**Phụ trách:** kỹ thuật CVAT + người kiểm định độc lập. **Dự kiến:** 2–4 ngày.

1. Tạo task QA **có source annotation thật, không rỗng**. Lưu task/job/frame/object mapping và digest annotation trước QC. Chạy QC, lưu result, reload UI, đọc lại qua API/DB; đối chiếu digest sau QC và chứng minh QC lưu tách khỏi source.
2. Backup DB QA, restore vào **DB clone riêng**. Kiểm tra `M44QCRun`, `M44QCReview`, API đọc và UI reload trên clone; lưu log, digest, thời điểm. DB gốc không đổi.
3. Hai phiên QA cùng task: sửa annotation trong môi trường disposable, gửi QC result với source version cũ; kiểm tra 409/stale theo contract, không hiển thị stale result như mới. Gửi lặp để xác nhận idempotency.
4. Ghi rollback/recovery, giới hạn pilot (2 frame/938 mẫu đã kiểm; không suy ra toàn bộ 9.112 mẫu đã test trong CVAT).

**Done:** cả ba kiểm thử có evidence PASS hoặc lỗi có issue, fix và re-test; digest source không đổi; restore clone thành công; stale/duplicate xử lý đúng. **Đầu ra:** `docs/cvat_acceptance_report.md` và evidence register. Nếu fail, M1 dừng tại đây; research work vẫn có thể tiếp tục.

### WP2 — Release Demo/Pilot có điều kiện (P0, sau WP1)

**Phụ trách:** release owner. **Dự kiến:** 0,5–1 ngày sau khi gate đạt.

- Fetch remote, xác minh ancestry AI 1/AI 2, diff với `main`, worktree status và branch protection. Chạy lại regression/contract tests và independent dataset audit trên commit sẽ merge.
- Chủ dự án chấp thuận rõ phạm vi **Demo/Pilot**, không phải production/research. Merge `--no-ff` hoặc PR nếu branch protection yêu cầu; không squash/rewrite lịch sử.
- Smoke test trên `main`, kiểm tra trạng thái sạch và commit hash; chỉ push nếu remote chưa tiến thêm. Ghi release note, rollback Git/CVAT và các giới hạn khoa học.

**Done:** `main` chứa integration commit, smoke test PASS, lịch sử nguyên vẹn, release notes rõ phạm vi; push/PR theo quy trình repository. **Đầu ra:** `docs/release_notes_demo_pilot.md` và release commit/PR. Không gọi đây là ngưỡng production.

### WP3 — Natural Mismatch Ground Truth (P1, có thể khởi động song song WP1)

**Phụ trách:** điều phối dữ liệu + 2 reviewer độc lập + adjudicator. **Dự kiến:** 1–2 tuần, phụ thuộc lịch reviewer.

- Kiểm tra 110 paired A/B/C cases: task/job version, frame/object, ảnh, calib, cuboid/bbox, duplicate. **64 verdict unpaired-bbox không được nhập vào 110 paired cases.**
- Khóa manifest và gói duyệt mù; không hiển thị score/prediction. Mỗi reviewer ghi `confirmed_mismatch`, `confirmed_clean` hoặc `uncertain`, lý do, confidence, ID, timestamp.
- Tổng hợp agreement, phân xử disagreement bằng bằng chứng độc lập; giữ record gốc và khóa adjudicated verdicts. Các ca `uncertain` giữ riêng và loại khỏi denominator nhị phân.
- Ghép ground truth với prediction theo ID, xuất TP/FP/FN/TN, natural Precision/Recall/F1/FPR, denominator, số loại trừ và threshold. Kiểm tra bằng recount độc lập.

**Done:** 110 cases được quyết định hoặc ghi rõ lý do loại/uncertain; có provenance, hai lượt review, adjudication và metric tái lập được. Nếu không có positive/negative hợp lệ, metric tương ứng giữ N/A. **Đầu ra:** `docs/natural_mismatch_review_protocol.md`, `outputs/natural_review/review_manifest.csv`, `outputs/natural_review/adjudicated_verdicts.csv`, `outputs/evaluation/natural_metrics.json`.

### WP4 — Independent Reprojection Error (P1, song song WP3)

**Phụ trách:** điều phối annotation + 2 annotator/kiểm định viên. **Dự kiến:** 1–2 tuần.

- Khóa protocol và chọn frame/physical points **trước khi xem prediction**; dùng điểm LiDAR vật lý nhận diện được trên ảnh camera, không dùng góc cuboid vô hình hay pixel do checker sinh.
- Lưu raw point index/XYZ, pixel 2D tham chiếu, visibility, confidence, source/calib hash, annotator/session và adjudication; giữ hai bản ghi gốc. Loại điểm mơ hồ, bị che, lệch thời gian hoặc không đủ tin cậy.
- Chạy `kitti_checker.reprojection_eval` trên accepted correspondences; báo cáo Mean/Median/P95 px, số valid/rejected và lý do, visibility, breakdown theo frame nếu đủ mẫu. Kiểm tra phép tính độc lập trên mẫu nhỏ.

**Done:** có ít nhất một tập correspondence thật được kiểm định độc lập với số lượng/bao phủ công bố minh bạch; metric không còn N/A chỉ khi có accepted points. Nếu không thu được điểm đáng tin, giữ N/A và không tuyên bố M2. **Đầu ra:** cập nhật `docs/reprojection_annotation_guideline.md`, `outputs/reprojection/independent_correspondences.csv` hoặc JSON theo schema evaluator, `outputs/evaluation/reprojection_metrics.json`.

### WP5 — Operating threshold và fresh holdout (P1, sau khi chốt protocol; kết quả natural giúp quyết định)

**Phụ trách:** chủ dự án + người đánh giá. **Dự kiến:** 3–5 ngày sau khi có dữ liệu.

- Chủ dự án định lượng giới hạn clean FPR/eligible-clean FPR, review workload và chi phí FP/FN **trước** khi chọn threshold. Ghi policy cho REVIEW và ngưỡng chấp nhận.
- Giữ frozen test cũ bất biến; chọn ngưỡng trên validation bằng tiêu chí pre-registered. Dùng `kitti_checker.threshold_tradeoff` để xem trade-off, không lấy F1 synthetic làm mục tiêu duy nhất.
- Tạo fresh holdout độc lập chưa dùng để chọn threshold, tách ở mức frame/anchor; nếu không có đủ dữ liệu mới, nêu rõ thiếu holdout và chưa phê duyệt deployment threshold.
- Báo cáo confusion matrix, sample/object-level, clean và eligible-clean FPR, review rate, family/severity recall, synthetic và natural metrics **tách riêng**, kèm denominator và uncertainty ở mức anchor/frame.

**Done:** threshold được chủ dự án phê duyệt theo ràng buộc vận hành và kiểm tra trên fresh holdout; nếu không đạt, giữ `deployment_threshold = null`, ghi trade-off và tiếp tục pilot thủ công. **Đầu ra:** `docs/threshold_selection_protocol.md`, `outputs/evaluation/threshold_tradeoff.csv`, `outputs/evaluation/fresh_holdout_metrics.json`.

### WP6 — CVAT scale và benchmark (P2, sau WP1; không chặn WP3–WP5)

**Phụ trách:** kỹ thuật CVAT/performance. **Dự kiến:** 2–4 ngày.

- Trong QA, tăng tải theo bậc và ghi số frame/sample thật ở mỗi bậc, thời gian import, QC, save/read, UI responsiveness, memory/server resources, concurrent sessions và recovery. Không gán nhãn “test 9.112 trong CVAT” khi chỉ chạy offline.
- Benchmark checker nhiều lần, tách cold/warm, ghi hardware/software, throughput, per-sample/per-frame latency và memory. Tách số liệu offline khỏi UI/API latency.

**Done:** có protocol, raw logs, cấu hình và thống kê lặp; giới hạn tải công bố. **Đầu ra:** `docs/cvat_scale_test_report.md` cùng artifacts benchmark.

### WP7 — Tổng hợp và bàn giao nghiên cứu (P2, sau WP3–WP6)

**Phụ trách:** research lead + người kiểm định độc lập. **Dự kiến:** 2–3 ngày.

- Tổng hợp baseline/pilot synthetic, natural, independent reprojection, threshold, CVAT và hiệu năng, không trộn denominator. Phân tích yaw 180°, depth ambiguity, occlusion/truncation, projection-invalid và false positives.
- Cập nhật `docs/final_research_report.md`, `docs/evaluation_protocol.md`, `docs/limitations.md`, `README.md`, `HANDOFF.md`; kiểm tra một người khác chạy lại pipeline từ manifest, môi trường, lệnh và evidence đã lưu.

**Done:** reviewer độc lập tái lập được số chính; mọi claim có evidence, sample count, formula, threshold, provenance và limitation. Nếu WP3 hoặc WP4 chưa hoàn tất, báo cáo giữ N/A và chỉ công bố M1, không tuyên bố M2.

## 4. Lịch thực hiện gợi ý và critical path

| Cửa thời gian tương đối | Nhánh triển khai | Quyết định cuối kỳ |
|---|---|---|
| Tuần 1 | WP0 → WP1; đồng thời chuẩn bị manifest/protocol WP3–WP4 | CVAT gate PASS/FAIL; khóa gói review và protocol điểm |
| Tuần 2 | WP2 nếu gate PASS; hai reviewer WP3, annotator WP4 | Demo/Pilot release; tiến độ ground truth |
| Tuần 3 | Adjudication WP3–WP4; chốt policy và validation WP5; WP6 | Có/không có natural và reprojection metrics hợp lệ |
| Tuần 4 | Fresh holdout WP5, benchmark WP6, WP7 | Quyết định threshold và M2 theo evidence |

Lịch trên là **ước lượng**, không phải cam kết: nút thắt chính là thời gian reviewer và chất lượng correspondence. WP3/WP4 chạy song song WP1 để không chờ merge. WP7 chỉ chốt sau khi dữ liệu độc lập đã khóa. Không được rút ngắn gate bằng cách tự điền verdict hoặc dùng projection của checker làm tham chiếu.

## 5. Bảng quyết định cuối

| Tình huống | Trạng thái được công bố | Việc tiếp theo |
|---|---|---|
| WP1 fail | Software Integration Ready; CVAT pilot còn conditional | Fix, re-test WP1; không merge M1 |
| WP1–WP2 pass, WP3/WP4 thiếu | **M44 Demo/Pilot** | Tiếp tục ground truth, giữ Natural/Reprojection N/A |
| WP3/WP4 pass, WP5 chưa được phê duyệt hoặc thiếu fresh holdout | Research evidence có thêm, **chưa Research Evaluation Complete** | Bổ sung holdout/policy, giữ deployment threshold null |
| WP1–WP7 pass, tái lập độc lập thành công | **Research Evaluation Complete** trong phạm vi đã công bố | Phát hành final report; production rollout là quyết định riêng |

**Việc bắt đầu ngay:** WP0, sau đó dựng task CVAT QA có annotation không rỗng và chuẩn bị hai gói review độc lập. Không thay đổi ngưỡng 0,99 hay merge `main` chỉ dựa trên audit cũ.

## 6. Cập nhật thực thi ngày 11/12/2026

| Work package | Trạng thái được chứng minh | Phần còn lại |
|---|---|---|
| WP0 | Baseline Git/remote/worktree đã ghi; 118/118 tests và 9.112/9.112 audit PASS trên integration commit `2c09f21` | Chạy lại trên release commit sau mọi thay đổi |
| WP1 | Task QA #3 có source annotation không rỗng; digest bất biến qua QC; stale/duplicate/API/UI gốc PASS; backup restore và API clone đọc lại QC/review PASS | Full UI reload trên clone chưa xác nhận; kiểm thử hai **tài khoản** đồng thời nếu tuyên bố multi-user concurrency |
| WP2 | Chưa bắt đầu | Chờ WP1 hoàn tất và quyết định scope release; chưa merge/push `main` |
| WP3 | Gói mù 110 cặp/48 frame và hai mẫu biểu reviewer đã tạo | Hai reviewer thật, adjudication, natural metrics |
| WP4 | Gói 8 frame KITTI gốc, ảnh/calib/LiDAR và hai sheet trống đã tạo | Đánh dấu/adjudicate điểm vật lý độc lập, sau đó mới tính pixel error |
| WP5 | Validation-only sweep 100 ngưỡng đã xuất; threshold triển khai vẫn null | Chi phí FP/FN, giới hạn FPR/REVIEW do chủ dự án chốt; fresh holdout |
| WP6–WP7 | Chưa bắt đầu | Scale benchmark và final report sau khi evidence độc lập hoàn thành |

Chi tiết và evidence ở [CVAT report](cvat_acceptance_report.md), [natural review](natural_mismatch_review_protocol.md), [reprojection guideline](reprojection_annotation_guideline.md) và [threshold protocol](threshold_selection_protocol.md). Docker daemon không còn kết nối lúc cập nhật nên runtime của Compose clone cần được xác minh lại trước khi thao tác tiếp.

### Cập nhật checkpoint 12/12/2026

- **WP1 PASS trong phạm vi Demo/Pilot QA:** Docker đã hoạt động trở lại; Compose clone restore trên cổng 18082 đọc lại QC/review qua API và full UI reload. Bốn bbox `Car` thật từ KITTI `label_2` được đưa vào task QA clone; source version bất biến qua QC 268 mẫu, kết quả hiện hành không stale. Hai tài khoản khác nhau xác nhận stale POST 409. Xem [biên bản acceptance](cvat_acceptance_report.md).
- **WP0 kiểm tra lại trên integration commit `42d6290`:** 118/118 tests, 9.112/9.112 audit đạt; remote `main` chưa thay đổi tại thời điểm preflight, merge-tree không có conflict.
- **WP2 đang chờ scope acceptance:** [release candidate notes](release_notes_demo_pilot.md) đã chuẩn bị; chưa merge/push `main`. Khi chủ dự án chấp thuận nhãn và giới hạn Demo/Pilot, xác minh Git lần cuối rồi thực hiện merge/smoke/push theo quy trình.
- **WP3–WP5 vẫn chờ evidence/tiêu chí từ người:** Hai reviewer thật, correspondence vật lý độc lập, giới hạn FPR/REVIEW và fresh holdout. Không tự điền natural/reprojection metrics hay threshold.
- **WP6 mới có số đo offline một phần:** Ba lượt audit 9.112 mẫu đều PASS; hai lượt có thời gian 62,287 s và 53,356 s. Đây là full-audit throughput, không phải checker-only hoặc CVAT scale. Chưa có staged-load, số đo RAM đáng tin cậy hay cold/warm được kiểm soát; xem [báo cáo scale](cvat_scale_test_report.md).
