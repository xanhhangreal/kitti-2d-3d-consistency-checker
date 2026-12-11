# Bàn giao dự án M44 — KITTI 2D–3D Consistency Checker

## Tự review checkpoint cuối — 12/12/2026

Mốc Demo/Pilot giới hạn đã merge vào `main` bằng no-ff; 118/118 tests và audit độc lập 9.112/9.112 đạt trên merge commit. [Biên bản tự review](docs/final_checkpoint_review.md) nêu rõ vì sao **chưa** thể công bố Research Evaluation Complete: hai mẫu reviewer hiện 0/110 verdict, hai sheet điểm vật lý chưa có correspondence, threshold triển khai vẫn null và CVAT scale chưa đo đủ. Đoạn bên dưới là trạng thái trước merge.

## Cập nhật checkpoint 12/12/2026

[Gate CVAT QA](docs/cvat_acceptance_report.md) đã đạt trong phạm vi Demo/Pilot: Compose clone restore qua API/UI full reload; bốn bbox `Car` KITTI thật giữ nguyên source version sau QC 268 mẫu; hai tài khoản QA xác nhận stale POST 409. [Release candidate notes](docs/release_notes_demo_pilot.md) ghi rõ giới hạn và bước merge còn chờ chủ dự án chấp nhận phạm vi. Trên integration commit `42d6290`, 118/118 tests và audit 9.112/9.112 đạt; [benchmark](docs/cvat_scale_test_report.md) mới có số đo offline một phần. Natural Mismatch và independent reprojection vẫn N/A, deployment threshold vẫn null; không tuyên bố Research Evaluation Complete. Các đoạn bên dưới là lịch sử theo thời điểm ghi.

## Tiến độ triển khai kế hoạch hoàn thiện — 11/12/2026

Xem [kế hoạch thực thi](docs/m44_completion_execution_plan.md) và [biên bản CVAT QA mới](docs/cvat_acceptance_report.md). Trên integration commit `2c09f21`, 118/118 tests và audit 9.112/9.112 mẫu đạt. Task QA #3 có annotation không rỗng: QC không đổi annotation, kết quả 268 mẫu khôi phục qua UI/API, stale POST trả 409. Backup đã restore vào Compose clone riêng và API clone đọc lại QC run/review; **UI trên clone chưa xác nhận được** vì stack tải chậm rồi Docker daemon không còn kết nối. Vì thế chưa merge/push `main`.

[Gói duyệt mù 110 cặp](docs/natural_mismatch_review_protocol.md), [gói media reprojection 8 frame](docs/reprojection_annotation_guideline.md#score-free-media-handoff--11122026) và [phân tích threshold validation](docs/threshold_selection_protocol.md) đã chuẩn bị. Chưa có hai reviewer/annotator độc lập và fresh holdout; Natural Mismatch và Independent Reprojection Error vẫn N/A, `deployment_threshold = null`. Dữ liệu/gói/backup ở `outputs/` cục bộ, không theo Git. Các mục bên dưới là hồ sơ lịch sử, không thay thế cập nhật này.

## Nghiệm thu tích hợp lần 1, 11/12/2026 — KHÔNG MERGE MAIN

Xem [báo cáo kiểm định độc lập](docs/final_integration_report.md). Worktree `final-validation`,
branch `integration/m44-final-validation` đã nhận AI 1 bằng merge commit `b1b14a3`; phần AI 2
chưa commit và chưa merge. 43 test có sẵn đạt; 20 test hợp đồng mới có 13 đạt, **7 lỗi**
(hình học cuboid, relative paths, error metadata). 9.112 mẫu và hash nguồn được kiểm tra đầy đủ.
CVAT Task 11 hiện score/overlay đúng nhưng mất kết quả QC sau reload; chưa có native adapter
cho dataset tám đỉnh LiDAR. Main/remote vẫn `e219a1d`, chưa push. Không triển khai ngưỡng .99:
FPR test 15/29, eligible-only 15/15. Natural/independent reprojection giữ N/A.
Giữ nguyên worktree/branch nguồn và các sửa đổi chưa bàn giao; sửa blocker, chốt commit AI 2,
rồi chạy lại các gate theo báo cáo. Đây là trạng thái lịch sử trước remediation;
xem [báo cáo AI 2](docs/ai2_remediation_report.md) cho handoff mới.

**Evaluation 11/12/2026:** xem [báo cáo kiểm chứng mới](docs/final_report.md),
[protocol](docs/evaluation_protocol.md) và [CVAT acceptance](docs/cvat-evaluation-acceptance.md).
Nhánh `feature/m44-checker-evaluation` đã đọc 9.112 mẫu AI 1, tạo viewer ảnh thật và báo cáo test;
43 test Python đạt. Ngưỡng F1 0,99 có FPR cao, không triển khai. Natural recall/reprojection độc lập
vẫn N/A; native CVAT full-vertex integration và kiểm thử đăng nhập còn mở tại thời điểm
báo cáo pilot ban đầu. Các mốc bên dưới là lịch sử.

**Bổ sung demo ảnh KITTI thật (10/12/2026):** [bộ tạo lỗi trên bản sao nhãn Object](integration/cvat_kitti_injection_demo.py) dùng ảnh/calib nguyên byte của `000008/K6`, sáu lỗi có đáp án và [hướng dẫn riêng](docs/cvat-real-kitti-injection.md). Python checker phát hiện 5/6 lỗi ở IoU 0,85; yaw +180° là ca bỏ sót. Báo cáo/ảnh/ZIP ở `outputs/cvat-kitti-real-injection-v1/` cục bộ, không theo Git. Đây là lỗi nhân tạo trên ảnh thật, không phải recall lỗi tự nhiên; dữ liệu KITTI gốc không bị sửa.

**Hướng demo/bản nộp 10/12/2026:** theo yêu cầu chủ dự án, ưu tiên frontend CVAT, các ca sai tổng hợp có đáp án, visualization + consistency score và báo cáo baseline → pilot; không chờ 110 verdict LiDAR/12 đoạn Tracking để phát hành bản **demo**. [Bộ tạo fixture](integration/cvat_demo_fixture.py) sinh năm lỗi gồm X, độ sâu, yaw và bbox 2D, ZIP nạp vào CVAT và dashboard; [hướng dẫn](docs/cvat-demo.md#demo-tự-chứa-cho-bản-nộp-ca-sai-tổng-hợp) giải thích phạm vi chỉ số. Một lỗi yaw không bị IoU gắn cờ, recall tổng hợp 4/5; không đổi tên thành recall lỗi thật. Reprojection error trên nhãn thật vẫn N/A. Các mục bên dưới giữ hồ sơ trạng thái/giới hạn đánh giá độc lập trước khi đổi hướng, không còn là gate phát hành demo.

**Chốt trạng thái:** cập nhật 10/12/2026. Tài liệu này phản ánh repository và `outputs/` trong workspace hiện tại, cùng các quyết định đã ghi ở [README](README.md), [kế hoạch](docs/plan.md) và [biên bản lô seed 45](docs/batch-45-review.md). Phân biệt rõ **nhãn KITTI gốc**, **prototype CVAT**, **lỗi nhân tạo**, **kết luận người duyệt** và **trạng thái checker**. Không dùng tài liệu này để suy ra rằng độ đúng 3D ngoài đời đã được chứng minh.

## Tracking — bắt đầu ở session hoặc tài khoản mới

1. **Mở lại cùng workspace** nếu chỉ đổi tài khoản/session trên máy này. Trên máy khác, dùng repo [xanhhangreal/kitti-2d-3d-consistency-checker](https://github.com/xanhhangreal/kitti-2d-3d-consistency-checker), nhánh `main`; cài [requirements](requirements.txt) bằng Python 3.12, rồi đặt ba ZIP ảnh trái, nhãn và calibration của KITTI Tracking vào `../6. Dataset/KITTI/Tracking/` hoặc truyền `--dataset`.
2. **Pilot đã xong, không cần nhờ duyệt lại.** Đã nhập `outputs/tracking-review-8d1cc3f5ebbb.csv` cùng manifest `outputs/tracking-blind-pilot-0000-0001/manifest.json`: 6/6 khớp, 0 lỗi thật xác nhận. Báo cáo gốc và ba mức dịch nằm ở `outputs/tracking-eval-pilot/`. Xem [biên bản và lệnh chạy lại](docs/tracking-pilot.md). File `pending.json` trong thư mục pilot chỉ là trạng thái lịch sử trước khi nhận CSV; dùng `reviewed.json` cho verdict hiện tại.
3. **Việc kế tiếp:** duyệt 12 đoạn của `outputs/M44-Tracking-split-v1-12-doan.zip`, dùng [split v1](examples/tracking/sequence-split-v1.json). Chưa gửi gói này; chưa có verdict. Khi nhận CSV, chạy nhóm `calibration` (`0002/0003`) trước, chốt ngưỡng và ngân sách nếu đủ bằng chứng, sau đó mới chạy nhóm `evaluation` (`0004/0005`) theo [lệnh bàn giao](docs/tracking-pilot.md#lô-v1-kế-tiếp-12-đoạn-chưa-duyệt). Không gộp lại với `0000/0001`.
4. **Clone không có hồ sơ duyệt.** Nếu chuyển máy, giữ riêng CSV pilot gốc, manifest đã dùng, báo cáo và ZIP lô v1 (hoặc tái tạo ZIP từ KITTI theo [lệnh trong biên bản](docs/tracking-pilot.md)). CVAT thử ở máy cũ và dữ liệu LiDAR A/B/C là luồng khác; nếu cần giữ chúng xem phần bên dưới. Không có mật khẩu/token trong repo và không cần đăng nhập CVAT để chạy CLI Tracking.

## Bắt đầu ở đây — bàn giao tích hợp CVAT

- **Mục tiêu đã chốt với người dùng:** tính năng nằm trong mã nguồn CVAT, chạy kiểm tra một lô frame KITTI Object, xếp ưu tiên theo từng cặp bbox 2D/cuboid 3D đã ghép của `Car`, bấm cảnh báo để xem đúng ảnh. Không triển khai lại theo hướng nhập tay ZIP/XML annotation, không tự sửa nhãn. GitHub CVAT của nhóm: [T052-M44-CVAT-3D-QC](https://github.com/nkminh14/T052-M44-CVAT-3D-QC/tree/51c9bb3f2936871424f0f24bafeafe4a983afdc5), CVAT v2.74.1 ở commit `51c9bb3f2936871424f0f24bafeafe4a983afdc5`.
- **Demo và phép chiếu:** dùng [hướng dẫn demo trên stack CVAT thử](docs/cvat-demo.md). QC cuboid CVAT LiDAR nạp trực tiếp lõi TypeScript `m44-cuboid-qc.ts` của repo nhóm qua [runner](integration/lidar_qc.py), không port lại phép ghép. Cặp KITTI Object/Tracking đã ở hệ camera nên chiếu thẳng `P2`; không áp `R0_rect · Tr_velo_to_cam` lần nữa.
- **Hai bản vá mã nguồn CVAT:** áp lần lượt [Task QC KITTI Object](integration/cvat-v2.74.1-kitti-task-qc.patch), rồi [Duyệt mù native](integration/cvat-v2.74.1-m44-blind-review.patch) trên đúng commit ghim. Không phụ thuộc checkout hoặc nhánh tạm từ session cũ. Bản vá được lưu trong repo checker, không push vào repo CVAT của nhóm hay triển khai lên bản chính ở cổng `8080`.
- **Ba luồng khác nhau:** **M44 · QC KITTI Object** trên trang Task dùng cặp bbox/cuboid từ cùng dòng `Car` trong `label_2` và chiếu bằng `P2` (không ghép lại, không áp extrinsic LiDAR); **Kiểm tra M44** trong job 3D của nhóm ghép ứng viên và chiếu cuboid CVAT người dùng gán bằng calib đúng frame; **Duyệt mù M44** trong job 3D chỉ hiện bbox/cuboid của gói hình học đã chốt, không hiện điểm. ZIP `label_2`/`calib` là tham chiếu QC, không phải annotation để nhập.
- **Kiểm chứng:** 31 test Python hiện tại và 9 nhóm test cũ của CVAT đều đạt. [Nghiệm thu Task QC trên UI 2D](docs/cvat-integration.md#kết-quả-nghiệm-thu-task-2d--09122026) đã mở đúng ảnh/job và không đổi annotation; fixture K6 cho IoU `0,9711` gốc, `0,3344` khi X +1 m và `0,0236` khi X +2 m. Seed 45 quét đủ 24 frame, `0 FLAG` và `60 REVIEW` ở ngưỡng vận hành `0,85`.
- **Nhãn LiDAR thật:** đã [chạy QC đủ A/B/C](docs/cvat-integration.md#bổ-sung-lô-b--kết-quả-tổng-hợp-abc) với lõi **Kiểm tra M44** của job 3D; 50 frame, 110 cặp có điểm, 3 cảnh báo vận hành. Lô B nằm ở job 16; ca `006964/K1` không bị che/cắt biên, cần người duyệt xác nhận. ZIP có tên C ban đầu bị nhầm; dùng bản xuất từ job 19. Đã nhận và [đối chiếu 64 verdict bbox chưa ghép](docs/cvat-integration.md#nhận-kết-luận-bbox-chưa-ghép); chưa có verdict cho 110 cặp có điểm. Seed 45 vẫn giữ nguyên, precision/recall N/A.
- **Duyệt mù ngay trong CVAT:** [tích hợp native](docs/cvat-integration.md#duyệt-mù-ngay-trong-job-cvat) đã chạy trong stack thử `localhost:18080`. A/B/C đã có gói duyệt 330 ca với cùng mã như bản ngoại tuyến. Verdict lưu trong DB theo tài khoản và xuất CSV riêng; thử vòng lưu–mở lại–xuất trên job QA, không thay annotation A/B/C. Không thay môi trường CVAT chính.

### Tiếp tục ở session mới

| Lô | Task / job CVAT thử | Frame | Ca duyệt | Cặp có điểm |
| --- | --- | ---: | ---: | ---: |
| A | [3 / 15](http://127.0.0.1:18080/tasks/3/jobs/15) | 20 | 133 | 47 |
| B | [4 / 16](http://127.0.0.1:18080/tasks/4/jobs/16) | 20 | 141 | 48 |
| C | [7 / 19](http://127.0.0.1:18080/tasks/7/jobs/19) | 10 | 56 | 15 |

- **Đã nhận đủ 64/64 bbox chưa ghép.** CSV nguồn chỉ có `frame_id`/`object_id` và kết luận, không có mã cuboid. Mọi dòng ghép duy nhất với bbox chưa có cặp; 44 `khớp`, 20 `chưa đủ căn cứ` theo nguyên văn nguồn. Đây không phải verdict về độ khớp bbox/cuboid. Kết quả chuẩn hóa và đánh giá nằm trong `outputs/lidar-qc-review-abc/hien-unpaired-review/`. Job 18/task 6 là QA, không dùng CSV của job này.
- **Đã đối soát 23 bbox không che/cắt biên trong nhóm `khớp`.** [Lệnh và kết quả](docs/cvat-integration.md#đối-soát-23-bbox-nhìn-rõ-nhưng-chưa-ghép): 21 không có ứng viên chồng trên ảnh hoặc đạt điều kiện 3D; hai ca chồng nhẹ với cuboid đang ghép cho xe khác, và cả 23 đều không có ứng viên qua điều kiện 3D. Xem kết quả và ảnh tại `outputs/lidar-qc-review-abc/hien-match-audit/`. Chỉ bổ sung nhãn sau khi đối chiếu point cloud; chưa tính đây là lỗi hoặc kết luận duyệt cặp.
- **Đã bổ sung [bằng chứng điểm Velodyne](docs/cvat-integration.md#đối-chiếu-thêm-với-điểm-velodyne-gốc)** cho 23 bbox chưa ghép: ảnh và số điểm theo mã ca, đối chiếu với cuboid KITTI gốc. Không thay đổi kết luận hay bổ sung cuboid CVAT.
- **Việc còn lại:** duyệt 110 cặp có điểm, không cần làm lại 64 bbox đã duyệt. Dùng `outputs/lidar-qc-review-paired-abc/M44-ABC-duyet-110-cap.zip` (48 frame có ít nhất một cặp), không có điểm/cảnh báo và giữ nguyên mã ca. Bộ ngoại tuyến đã gửi cũng vẫn dùng được.
- **Nguồn chấm LiDAR cùng lần chạy:** `outputs/lidar-qc-review-abc/qc-results.csv` (cùng mã ca với `review.html`, `M44-ABC-duyet-mu.zip` và gói native trong `outputs/lidar-qc-native-abc/`). Giữ ZIP nhãn người gán, manifest, media và calib tại `outputs/lidar-labeling-demo/`. Với C dùng **`M44-LiDAR-C-annotations-job19.zip`**; file `M44-LiDAR-C-annotations.zip` là bản nhầm cũ. Không dùng `priority.csv` hoặc CSV QA làm dữ liệu đánh giá.
- **Khi có CSV kết luận:** chạy [lệnh đánh giá](docs/cvat-integration.md#ghi-và-đánh-giá-kết-luận-độc-lập) với `qc-results.csv` ở trên. CSV từ CVAT và bản ngoại tuyến dùng chung schema. Có thể lặp `--review`; phân xử các verdict mâu thuẫn trước khi tính. Precision/recall hiện N/A; không tối ưu ngưỡng hoặc tự điền kết luận từ điểm.
- **Mở lại demo trên cùng máy:** nếu `localhost:18080` không chạy và image/volume vẫn còn, dùng lệnh Compose bên dưới từ repo checker. Nếu chuyển máy, clone Git chỉ có mã, patch và docs; sao lưu dữ liệu trong `outputs/` và DB/volume CVAT thử nếu cần giữ task/job và các verdict đã lưu. Không đưa dữ liệu reviewer, cấu hình Compose cục bộ hoặc thông tin đăng nhập lên Git.

```powershell
docker compose -f outputs/cvat-acceptance/compose.isolated.json -f integration/cvat-m44-review.override.yml up -d --no-build --pull never cvat_server cvat_ui traefik cvat_worker_chunks
```

## 1. Project Overview

- **Bài toán:** kiểm tra độ nhất quán giữa bbox 2D và cuboid 3D của cùng một xe `Car` trong KITTI Object, bằng cách chiếu cuboid lên ảnh camera màu trái và đo sự trùng khớp. Mục tiêu vận hành là ưu tiên cặp nhãn đáng nghi để người duyệt xem trên ảnh, không tự động tuyên bố nhãn KITTI đúng/sai chỉ từ IoU.
- **Giai đoạn 1 đang ưu tiên:** pilot Python trên từng frame KITTI Object, từ ba tệp cùng mã frame: `training/image_2/<frame>.png`, `training/label_2/<frame>.txt`, `training/calib/<frame>.txt`. Kết quả mong muốn: ảnh overlay, trang duyệt ngoại tuyến, CSV theo xe (`frame_id`, `object_id`, `iou`, `mean_edge_error_px`, `status`, `reason`), bằng chứng kiểm thử phép chiếu và báo cáo có phân biệt ảnh gốc với lỗi tạo.
- **Giai đoạn 2 theo [kế hoạch](docs/plan.md):** [CLI `track`](README.md#giai-đoạn-2--kitti-tracking) đã chạy trên sequence thật `0000`: 9 track, 61 `MEASURED`, 182 `REVIEW`, 0 cảnh báo. [Pilot](docs/tracking-pilot.md) đã đủ 6 verdict; lô v1 gồm 12 đoạn mới đang chờ. Mã frame của KITTI Object không phải thứ tự thời gian.
- **Tích hợp KITTI Object:** bản vá mã nguồn CVAT chạy checker theo lô ngay trong task và đã qua nghiệm thu với task ảnh 2D. ZIP nguồn là dữ liệu đọc, không phải gói annotation ZIP/XML/JSON để nhập. Prototype HTML chỉ để kiểm chứng. KITTI Tracking là giai đoạn mở rộng. Xem [tiêu chí tích hợp](docs/plan.md#tích-hợp-trực-tiếp-vào-cvat).
- **Stack hiện tại:** Python, NumPy, OpenCV, thư viện chuẩn (`argparse`, `csv`, `json`, `zipfile`, `unittest`); HTML/CSS/JavaScript tĩnh cho trang duyệt. CPU, ngoại tuyến; **không có mô hình học máy, huấn luyện, checkpoint, PyTorch hay CUDA trong checker hiện tại**. LiDAR chưa được dùng để nghiệm thu chiều sâu/kích thước.

## 2. Repository Structure

| Đường dẫn | Vai trò |
| --- | --- |
| [README.md](README.md) | Hướng dẫn chạy, quy ước hình học, bằng chứng frame `000008` và trạng thái nghiệm thu. |
| [docs/cvat-integration.md](docs/cvat-integration.md) | Build và triển khai hai bản vá, bằng chứng UI/API, báo cáo QC LiDAR A/B/C và nhận CSV duyệt. |
| [integration/lidar_qc.py](integration/lidar_qc.py) | Chạy lại lõi QC TypeScript đã ghim trên nhãn LiDAR; sinh bảng điểm, trang duyệt và `cvat-review-*.json` không kèm điểm. |
| [integration/lidar_match_audit.py](integration/lidar_match_audit.py) | Tái lập QC và xuất bằng chứng vì sao bbox nhìn rõ chưa được ghép; tách khỏi gói duyệt mù. |
| [integration/lidar_review_eval.py](integration/lidar_review_eval.py) | Kiểm tra mã ca, ghép CSV verdict với bảng điểm và tính thống kê khi đủ duyệt. |
| [kitti_checker/tracking.py](kitti_checker/tracking.py) | Đo sai lệch theo sequence, xuất cảnh báo và trang so sánh ba frame; dùng [bộ đọc Tracking](kitti_checker/tracking_dataset.py). |
| [kitti_checker/tracking_review.py](kitti_checker/tracking_review.py) | Lấy mẫu đoạn không dùng điểm; xuất trang duyệt mù, manifest và mẫu CSV. |
| [kitti_checker/tracking_eval.py](kitti_checker/tracking_eval.py) | Kiểm tra verdict theo manifest, so hai cách ở cùng ngân sách và tách báo cáo lỗi tạo. |
| [docs/plan.md](docs/plan.md) | Kế hoạch M44, tiêu chí nghiệm thu hai giai đoạn, trạng thái bàn giao 08/12/2026. `PROJECT_BRIEF.md` đã bị loại khi tổ chức lại repo; không tìm file đó để tiếp tục. |
| [requirements.txt](requirements.txt) | `numpy>=1.26`, `opencv-python-headless>=4.9`; không pin bản tối đa. |
| [kitti_checker/__main__.py](kitti_checker/__main__.py) | CLI `inspect`, `verify`, `review`, `check`, `stress`, `sample`, `evaluate`, `scan`; `sample` có `--exclude-batch`. `--dataset` là tùy chọn trước tên lệnh. |
| [kitti_checker/dataset.py](kitti_checker/dataset.py) | Đọc đúng member trong ZIP gốc hoặc tệp đã giải nén, ảnh PNG, nhãn, calibration; liệt kê frame có đủ ba nguồn. |
| [kitti_checker/labels.py](kitti_checker/labels.py) | `Car`, lọc dòng `Car` và giữ **số dòng gốc 1-based** làm `object_id`; đọc `P2` 3×4. |
| [kitti_checker/projection.py](kitti_checker/projection.py) | Dựng tám đỉnh cuboid, quay quanh Y, chiếu `P2`, 12 cạnh, hộp bao; từ chối hình học không hợp lệ. |
| [kitti_checker/reference.py](kitti_checker/reference.py) | Bản chuyển công thức độc lập từ KITTI devkit MATLAB; so 48 đỉnh frame pilot và ca camera tính tay. **Chưa chạy MATLAB/Octave gốc trực tiếp.** |
| [kitti_checker/scoring.py](kitti_checker/scoring.py) | Cắt hộp theo biên ảnh, IoU, bốn lỗi biên và trung bình, quy tắc `PASS`/`FLAG`/`REVIEW`. |
| [kitti_checker/render.py](kitti_checker/render.py) | Xuất ảnh gốc và các lớp PNG trong suốt, trang HTML bật/tắt bbox/khung dây/mã xe, mẫu CSV duyệt. Không ghi đè `review.csv` đã tồn tại khi chạy lại `review`/`sample`. |
| [kitti_checker/pilot.py](kitti_checker/pilot.py) | Xuất `overlay.png`, `scores.csv` cho một frame. |
| [kitti_checker/evaluation.py](kitti_checker/evaluation.py) | Lấy mẫu và chia tập cấp frame, kiểm tra CSV duyệt, chọn ngưỡng F1, tạo lỗi từng yếu tố, xuất CSV và JSON đánh giá. |
| [kitti_checker/batch_scan.py](kitti_checker/batch_scan.py) | Quét frame bằng ngưỡng **operational** và xuất ảnh/cặp nghi vấn cho CVAT. Chưa có ngưỡng hiệu chỉnh từ các lô đã duyệt; không dùng `scan` như bằng chứng hiệu quả phát hiện. |
| [tests/test_pilot.py](tests/test_pilot.py) | 7 kiểm thử về parser, phép chiếu, hộp/IoU, phân loại/hiệu chỉnh, bất biến hình bao khi quay 180° và lấy mẫu không đè lô cũ. Không có notebook. |
| [docs/batch-45-review.md](docs/batch-45-review.md) | Biên bản ánh xạ hai CSV người duyệt seed 45, đính chính `002230/K4,K9` và kết quả báo cáo mới nhất. |
| [examples/cvat/](examples/cvat/) | Prototype HTML, CSV và ảnh K6 đối chiếu **cuboid CVAT với KITTI** trên `000008`; không trộn các con số này với checker nhãn KITTI gốc. |
| [.gitignore](.gitignore) | Bỏ qua `/outputs/`, `/.venv/`, cache Python và skills cục bộ. |

**Dữ liệu đầu vào:** thư mục sibling `../6. Dataset/KITTI/` hiện tách `object/` (các ZIP KITTI Object) và `Tracking/` (ảnh trái, calibration, nhãn training và OXTS). Checker Tracking dùng ba ZIP đầu, không dùng OXTS. Các lệnh Object và Tracking tự chọn đúng thư mục con khi nhận thư mục gốc. Dữ liệu lớn nằm ngoài Git.

**Đầu ra cục bộ quan trọng:**

- `outputs/000008/`: `overlay.png`, `scores.csv`, `projection_verification.csv`, `variants.csv`; `review/` chứa `index.html`, ảnh/lớp PNG, `review.csv` và `review.before-normalization.csv`.
- `outputs/batch/`: `splits.csv`, `index.html`, `review.csv` gộp do người duyệt cung cấp (đã sửa theo xác nhận cuối), `review.before-final-correction.csv`, `originals.csv`, `variants.csv`, `report.json`; mỗi `<frame>/review/` có trang, lớp ảnh và CSV chuẩn theo frame.
- `outputs/batch-45/`: manifest seed 45, hai CSV gộp nguồn `review.csv`/`review-2.csv` (không sửa), 24 CSV theo frame đã chuẩn hóa, `originals.csv`, `variants.csv`, `report.json`. File `002230/review/review.before-user-clarification.csv` giữ bản chuẩn tạm trước đính chính; **file `002230/review/review.csv` mới là bản cuối**. Đọc [biên bản](docs/batch-45-review.md) trước khi dùng các verdict `Nhãn sai` cũ.
- `outputs/batch-46/`: lô duyệt mù seed 46, 24 frame/69 `Car`, chưa có verdict; mở `index.html`. `outputs/scan-smoke-99/` chỉ là kiểm thử lệnh quét trên pilot/zero-Car, không phải bằng chứng hiệu quả.
- **Lưu ý:** `/outputs/` bị Git bỏ qua; các bằng chứng này chỉ tồn tại trong workspace hiện tại. GitHub chỉ có mã và tài liệu tóm tắt; session mới trên máy/checkout khác cần được cấp lại `outputs/` nếu muốn tái hiện hồ sơ duyệt, không được giả định có sẵn từ `git clone`.

## 3. Current Implementation

**Luồng dữ liệu:** `load_frame` → `parse_cars`/`parse_p2` → `project_car`/`measure` → `classify` → `write_pilot` hoặc `run_evaluation`. Bbox và cuboid cùng xuất phát từ **một dòng** `Car` của `label_2`; không ghép bằng IoU hay thứ tự track. Bằng chứng ảnh được người duyệt xem trước khi thấy điểm; kết luận người duyệt lưu riêng với trạng thái tự động.

**Các lệnh chạy từ gốc repository bằng Python 3.12:**

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python -m kitti_checker --dataset "../6. Dataset/KITTI" inspect --frame 000008
python -m kitti_checker verify --frame 000008
python -m kitti_checker review --frame 000008
python -m kitti_checker check --frame 000008
python -m kitti_checker stress --frame 000008
python -m kitti_checker evaluate --batch outputs/batch
python -m kitti_checker evaluate --batch outputs/batch-45
```

`--dataset` có mặc định `../6. Dataset/KITTI`; đặt **trước** subcommand nếu dùng. `sample --calibration 4 --evaluation 4 --seed 44` đã từng tạo `outputs/batch/`; **không cần lấy mẫu lại**. `review` sinh HTML, nhưng thao tác trên HTML chỉ bật/tắt lớp; kết luận phải ghi vào CSV. `evaluate` đọc các CSV **trong từng `<frame>/review/`**, không đọc trực tiếp `outputs/batch/review.csv` gộp; dữ liệu gộp đã được chuyển/chuẩn hóa vào các file cần thiết. `evaluate` ghi đè `originals.csv`, `variants.csv`, `report.json`, không nên sửa ba file kết quả bằng tay.

**Toán/thuật toán:** với `(h,w,l)`, đỉnh cục bộ dùng `x=±l/2`, `y∈{0,−h}`, `z=±w/2`; `location` là tâm mặt đáy trong camera, `rotation_y` quanh trục Y theo công thức KITTI devkit, **không dùng `alpha` làm yaw**. Pixel là `P2·[X,Y,Z,1]ᵀ` chia cho thành phần thứ ba. Nếu đỉnh có `Z≤0,01 m`, mẫu số không dương, pose/kích thước không hợp lệ hoặc giá trị không hữu hạn thì không chấm điểm. Hai hộp được cắt vào `[0,width−1]×[0,height−1]`; tính IoU bằng diện tích giao/hợp trong tọa độ pixel liên tục (**không cộng 1**), `consistency_score=iou`, `mean_edge_error_px` là trung bình trị tuyệt đối bốn sai lệch biên. `reprojection_error_px=N/A` nếu không có điểm 2D được đánh dấu riêng cho từng đỉnh.

`classify` chỉ cho `PASS`/`FLAG` khi `occluded=0`, `truncated=0`, hộp hợp lệ và có ngưỡng đã hiệu chỉnh: `PASS` nếu IoU ≥ ngưỡng, ngược lại `FLAG`; các trường hợp khác là `REVIEW` kèm lý do. `select_threshold` dùng tập hiệu chỉnh và F1 trên nhãn duyệt `khớp`/`lệch rõ`, ưu tiên ít `FLAG` hơn khi hòa; nếu thiếu ca lệch có thể bị `FLAG` hoặc thiếu ca sạch **đủ điều kiện tự động** thì trả `None`. Lỗi tạo thay **một** thuộc tính: X `+0,25/+0,5/+1 m`; nhân `(h,w,l)` `0,8/1,2`; yaw `+15°/+45°/+180°`; Z `−1/+1/+2 m`. Giữ ảnh và bbox gốc; tạo 11 biến thể mỗi cặp người duyệt đánh dấu `khớp`.

## 4. Previous Decisions

- **Tập mục tiêu:** KITTI Object training, ảnh màu trái `image_2`, calibration `P2`, lớp `Car`; camera phải/LiDAR không nằm trong baseline một ảnh. Dữ liệu KITTI Object không cung cấp chuỗi thời gian để suy track. KITTI Tracking dành cho Giai đoạn 2.
- **Đơn vị cặp:** `(frame_id, object_id)` với `object_id` là số dòng gốc 1-based. `K5` nghĩa là dòng 5, không phải track ID hay ID do CVAT tạo. `DontCare` bỏ qua. Một dòng `Car` chứa cả bbox 2D và tham số cuboid 3D: chứng minh **KITTI gán cho cùng đối tượng**, không chứng minh chúng bám đúng xe thật.
- **Ba tầng bằng chứng:** (1) cùng dòng nhãn; (2) tính hình chiếu phù hợp tham chiếu/camera giả lập; (3) người duyệt xem ảnh gốc với lớp bbox/khung dây riêng trước khi xem điểm, ghi `khớp`/`lệch rõ`/`chưa đủ căn cứ` và lý do. IoU cao có thể xảy ra khi cả hai hộp cùng lệch khỏi xe.
- **Metric baseline:** IoU thang 0–1 là consistency score để dễ giải thích/xếp hạng; sai lệch bốn biên hiển thị riêng. Không lấy góc bbox làm đối ứng cho tám đỉnh 3D. Không tự chọn ngưỡng từ frame pilot, lỗi tạo hay tập đánh giá. Lỗi nhân tạo chỉ kiểm tra độ nhạy, không được gọi là lỗi KITTI thật.
- **Tập chia:** chia theo frame trước khi tạo lỗi, giữ bản gốc và biến thể trong cùng tập. Seed 44, 4 frame hiệu chỉnh + 4 frame đánh giá chỉ là thử nghiệm quy trình. Chưa có bằng chứng chạy/duyệt đủ 200 ảnh; con số 200 trong định hướng nhóm không phải quy mô nghiệm thu của checker.
- **Duyệt:** xe bị che/cắt biên có thể được người duyệt ghi `khớp` nếu ảnh đủ căn cứ (ví dụ K2/K4 của `000008`), trong khi trạng thái tự động vẫn `REVIEW` theo quy tắc eligibility. Không biến `chưa đủ căn cứ` thành `lệch rõ` chỉ để có mẫu dương. Mã reviewer trong lô seed 44 là `1`, trong pilot là `reviewer-1` (mã tạm, chưa xác minh danh tính); lô seed 45 có mã `1` và `2` trên **các frame khác nhau**, không chứng minh đồng thuận hai người cho cùng xe.
- **Phương án/giới hạn được nhận diện:** quay 180° có thể giữ nguyên hộp bao 2D; chỉ IoU không phát hiện được lỗi đó. Chưa chuyển sang mô hình ML, ngưỡng đặt tùy ý, suy chuyển động 3D không bù camera, hoặc coi prototype CVAT là ground truth của KITTI. Trước khi nói đến chiều sâu/kích thước thật cần thêm bằng chứng 3D (ví dụ LiDAR trên xe).

## 5. Current Progress

| Trạng thái | Hạng mục | Bằng chứng / ranh giới |
| --- | --- | --- |
| **DONE** | Đọc dữ liệu, parser, phép chiếu, IoU, overlay, CSV, HTML duyệt, tạo mẫu/lỗi và lệnh đánh giá | Code trong `kitti_checker/`; 11 kiểm thử checker chạy lại ngày 09/12/2026 đều đạt. |
| **DONE** | Kiểm chứng phép chiếu frame `000008` | Ca tính tay `(1,0,10)→(60,50)` px; 48/48 đỉnh so với bản chuyển công thức devkit, sai khác tối đa `1,17×10⁻¹³ px`. Không phải chạy MATLAB gốc hay đối chiếu đỉnh 2D độc lập. |
| **DONE** | Duyệt pilot và lô nhỏ, chạy pipeline đánh giá | Pilot 6 xe; lô 8 frame/36 xe có CSV duyệt đủ, `outputs/batch/report.json` sinh thành công. |
| **DONE** | Nhập lô seed 45, áp dụng đính chính và đánh giá kỹ thuật | 24 frame/92 xe đối chiếu đủ; bản cuối có 43 `khớp`, 49 `chưa đủ căn cứ`, 0 `lệch rõ`; 7 kiểm thử đạt, `outputs/batch-45/report.json` sinh; 473 biến thể. |
| **ĐẠT 2D** | Tích hợp native CVAT | Bản vá CVAT T052 đã qua nghiệm thu trình duyệt với fixture và dữ liệu KITTI gốc; chưa nghiệm thu ảnh context của task 3D. |
| **TÙY CHỌN** | Lô seed 46 | Đã tạo 24 frame/69 xe không trùng lô trước, chưa duyệt. Không chặn nghiệm thu UI. |
| **TODO** | Mở rộng mẫu và đánh giá trên ca lệch thật | Lấy mẫu mới độc lập điểm, duyệt, hiệu chỉnh F1 trên tập riêng rồi đánh giá holdout; nếu vẫn không có mismatch, giữ N/A. |
| **MỞ RỘNG** | Giai đoạn 2 KITTI Tracking, kiểm tra 3D bằng LiDAR | Ngoài phạm vi nghiệm thu batch QC KITTI Object hiện tại. |
| **BLOCKED** | Ngưỡng IoU, precision/mismatch recall và lợi ích xếp hạng trên lỗi thật | Thiếu **mẫu lệch 2D–3D đủ điều kiện tự động trong tập hiệu chỉnh** và lệch được xác nhận trên holdout, không phải lỗi chạy lệnh hay thiếu dependency. |

## 6. Issues and Debugging History

| Vấn đề | Nguyên nhân đã xác nhận / xử lý | Trạng thái |
| --- | --- | --- |
| `review.csv` pilot ban đầu lỗi cú pháp | Dấu phẩy trong `reason` không được quote làm lệch cột; một `verdict` viết hoa và thiếu reviewer thực. Đã giữ bản gốc tại `outputs/000008/review/review.before-normalization.csv`, dùng `csv.writer` để quote, chuẩn hóa verdict và gán mã tạm `reviewer-1`. | Đã đọc được bởi checker; danh tính thật chưa ghi. |
| `outputs/batch/review.csv` gộp không chạy trực tiếp với `evaluate` | Checker đòi CSV theo từng frame, ID số (không có chữ `K`), verdict đúng ba giá trị chữ thường; gộp có ghi chú phụ trong verdict. Đã chuyển 36 kết luận vào CSV frame, giữ ghi chú phụ trong `reason`. | Hoàn thành; CSV gộp vẫn là nguồn tham chiếu. |
| Thiếu mã xe và K31 trong bản gộp | Ban đầu thiếu `000956/K3`, `005748/K4,K5,K12`; dòng `005748/K31` không tồn tại vì file nhãn có 15 dòng. Người dùng xác nhận K12 `khớp`, ba xe còn lại không thấy trên ảnh (`chưa đủ căn cứ`) và K31 gõ nhầm. Bản trước sửa tại `outputs/batch/review.before-final-correction.csv`. | Đã sửa theo xác nhận, **không suy diễn K31 thành xe khác**. |
| Lệnh/chuỗi tiếng Việt qua PowerShell → Python stdin | Hai lần thử script normalization thất bại ở `assert` do cách truyền literal Unicode theo console code page; dùng Unicode escape trong script và UTF-8 khi đọc/ghi tệp đã thành công. Các lần thất bại xảy ra trước bước ghi, không đổi dữ liệu. | Đã khắc phục cho tác vụ chuẩn hóa. |
| `evaluate` trước khi duyệt đủ | Checker báo thiếu verdict/reason/reviewer. Không điền giả từ IoU; chờ người duyệt hoàn tất và sửa mã. | Đã chạy thành công sau sửa. |
| `threshold=null`, tất cả status `REVIEW` | Không có ca `lệch rõ` thật trong tập hiệu chỉnh. Theo code, thiếu threshold làm cả cặp đủ điều kiện nhận `REVIEW`. `review_rate=1.0` trong JSON là **tỷ lệ trạng thái tự động**, không phải tỷ lệ người duyệt không chắc. | Chưa thể khắc phục bằng dữ liệu hiện tại; cần thêm ca lệch thật được duyệt hoặc báo N/A. |
| Seed 45 trả ngưỡng giả `0.0` ở lần chạy đầu | Trước đính chính, hai verdict nguồn `Nhãn sai` từng được ánh xạ tạm là dương dù đều không đủ điều kiện chấm tự động; thuật toán cũ chỉ đếm ca dương toàn tập, rồi chọn `0.0` khi pool đủ điều kiện không có ca dương. Đã sửa để yêu cầu ít nhất một ca dương có thể bị `FLAG` và một ca sạch đủ điều kiện, thêm kiểm thử hồi quy. | Người dùng sau đó đính chính cả hai là `chưa đủ căn cứ`; `threshold=null` trong báo cáo cuối. Lỗi ngưỡng giả cũng đã khắc phục cho dữ liệu tương lai. |
| `002230/K4,K9` bị ghi `Nhãn sai` trong CSV nguồn | Người dùng xác nhận nhãn đúng nhưng xe che khuất nhiều, lượt duyệt không đủ căn cứ. Giữ CSV nguồn, lưu bản chuẩn tạm trước sửa, đặt hai verdict cuối là `chưa đủ căn cứ` rồi chạy lại `evaluate`. | Đã xử lý; **không** coi hai ca này là mismatch thật hoặc cặp sạch được xác nhận. |
| CSV nguồn seed 45 mất dấu | `outputs/batch-45/review.csv` có byte ANSI và các dấu `?` đã thay ký tự tiếng Việt; không phải lỗi hiển thị đơn thuần. Giữ nguyên nguồn; ánh xạ verdict theo mẫu cố định và giữ reason còn đọc được trong bản chuẩn. | Phân tích lớp verdict thực hiện được; muốn trích lý do đầy đủ cần người duyệt xuất lại UTF-8. |
| Git/ZIP | Từng gặp Git credential/sandbox khi push; sau đó commit/push đã thành công. ZIP ảnh ~12,6 GB nên checker chỉ đọc đúng member, không giải nén toàn bộ. | Không còn blocker Git đã biết; không cần giải nén ZIP. |

Không có lỗi kiểm thử hoặc diagnostic hiện biết sau lần chạy gần nhất. Điều này **không** chứng minh mọi đường đi dữ liệu hay hành vi với ca lệch thật đã được kiểm thử.

## 7. Important Technical Details

- **Môi trường đã kiểm tra:** Python **3.12.10** tại `C:/Users/ad/AppData/Local/Programs/Python/Python312/python.exe`; ngày 08/12/2026 thấy NumPy **2.5.4**, OpenCV (`cv2`) **5.0.0** trong interpreter này. `requirements.txt` chỉ đặt mức tối thiểu; môi trường `/.venv/` cục bộ từng cho thấy Python 3.15.2 nhưng **không phải** interpreter dùng để kiểm chứng pilot. Nếu chạy môi trường mới, xác nhận interpreter và cài dependency trước khi so kết quả. CUDA, driver, framework ML, model/checkpoint: **không áp dụng/không có thông tin đã xác nhận**.
- **KITTI label Object:** `Car truncated occluded alpha left top right bottom h w l x y z rotation_y`; parser yêu cầu 15 trường cho `Car`. `occluded=0` và `truncated=0` là điều kiện eligibility tự động. `location=(x,y,z)` là tâm mặt đáy trong hệ camera; đơn vị kích thước/vị trí là mét, bbox là pixel, góc là radian. `P2` là hàng 12 số thành ma trận 3×4; không áp thêm biến đổi LiDAR/rectification lên nhãn camera.
- **Biên hình học:** độ sâu đỉnh `Z≤0,01 m` hoặc mẫu số `q3≤0` là geometry invalid; devkit tham chiếu có điều kiện vẽ riêng khi đỉnh `<0,1 m`. Khi geometry invalid, không có điểm. `review.csv` dùng UTF-8/UTF-8-BOM và CSV chuẩn: quote `reason` nếu chứa dấu phẩy; `frame_id` giữ sáu chữ số khi mở bằng Excel.
- **Seed/split đã dùng:** `seed=44`; hiệu chỉnh `003347`, `004261`, `004440`, `005748`; đánh giá `007062`, `000956`, `001448`, `003110`. `004261` có **0 `Car`**; CSV của frame này chỉ có header, còn dòng ghi chú ở CSV gộp không được coi là một object. Lô `seed=45` có 12+12 frame độc lập với seed 44, chi tiết tại `outputs/batch-45/splits.csv`; `000671`, `004002`, `000966` không có `Car`. Không thay đổi split sau khi đã duyệt.
- **Lưu ý về kết quả:** `reprojection_error_px` trong `scores.csv` là `N/A` vì không có điểm 2D tương ứng từng đỉnh được đánh dấu độc lập. Mã thoát CLI `0` là lệnh thành công; `2` cho mã frame sai sáu chữ số, thiếu tệp hoặc PNG không đọc được. Mã thoát khác với `status=REVIEW` của đối tượng.

## 8. Current State

- Nhánh Git `main`, remote `xanhhangreal`; lịch sử có commit **`941288b`** (`Record phase-one review and evaluation handoff`) và tag `v1.0.0` ở **`a62310b`**. Kiểm tra `git status`/`git log` để xác định bản push hiện hành; **`outputs/` bị bỏ qua**, nên không nằm trong commit dù mã và tài liệu đã được push.
- [README.md](README.md), [docs/plan.md](docs/plan.md), [biên bản seed 45](docs/batch-45-review.md) và **tài liệu này** mô tả trạng thái hiện tại; nguồn quyết định duyệt thực tế là CSV theo frame trong `outputs/000008/`, `outputs/batch/` và `outputs/batch-45/`. CSV gộp chỉ dùng để đối chiếu lịch sử, không phải đầu vào trực tiếp của `evaluate`.
- **Pilot `000008`:** 6 xe; 4 `khớp` (K2/K4/K5/K6), 2 `chưa đủ căn cứ` (K1/K3), 0 `lệch rõ`. K5/K6 vừa được duyệt `khớp` vừa có `occluded=0`, `truncated=0`. K2/K4 dù duyệt `khớp` vẫn tự động `REVIEW` vì `occluded=1`. 44 biến thể lỗi đã tạo.
- **Lô trước (seed 44):** 36 xe/8 frame: tập hiệu chỉnh 19 xe = 9 `khớp`, 10 `chưa đủ căn cứ`; tập đánh giá 17 xe = 13 `khớp`, 4 `chưa đủ căn cứ`; 0 `lệch rõ` ở cả hai. `report.json` ghi `threshold=null`, `precision=null`, `mismatch_recall=null`, `review_rate=1.0` tự động ở cả hai tập. 22 cặp `khớp` sinh **242 biến thể** (99 hiệu chỉnh, 143 đánh giá). Mọi `flags=0` khi threshold chưa tồn tại **không được diễn giải là mô hình không phát hiện lỗi**; chưa có phép phân loại có ngưỡng. Ví dụ, IoU trung bình tập hiệu chỉnh giảm ~`0,185/0,336/0,570` khi X tăng `0,25/0,5/1 m`; yaw `180°` gần bằng không đổi.
- **Lô đã duyệt gần nhất (seed 45):** 24 frame/92 xe; hiệu chỉnh 30 xe (16 `khớp`, 14 `chưa đủ căn cứ`, 0 `lệch rõ`), đánh giá 62 xe (27 `khớp`, 35 `chưa đủ căn cứ`, 0 `lệch rõ`). Hai ca nguồn `Nhãn sai` ở `002230/K4,K9` đã được đính chính thành `chưa đủ căn cứ`; cả hai tự động `REVIEW` do che/cắt biên. Pool hiệu chỉnh đủ điều kiện có **0 lệch**, nên `threshold=null`, precision/recall N/A. 43 cặp sạch sinh 473 biến thể. CSV nguồn thứ nhất bị mất một phần dấu tiếng Việt; xem [biên bản chi tiết](docs/batch-45-review.md).
- **Lô chuẩn bị sau seed 45:** `outputs/batch-46/` gồm 12+12 frame, 69 xe, năm frame không có `Car`; không trùng pilot hoặc hai lô đã duyệt. Chưa có verdict hay báo cáo đánh giá. `scan` với ngưỡng operational `0.99` trên `000008`/`004261` chạy thành công nhưng đánh dấu sai hai cặp sạch K5/K6; tuyệt đối không coi là ngưỡng hiệu chỉnh.
- Kết quả đo trên ảnh trái chứng minh độ nhất quán **hình chiếu 2D trên các ca đã xem**, không chứng minh độ chính xác 3D ngoài đời. Không có dữ liệu nào cho precision/recall trên mismatch thật.

## 9. Next Steps

1. **Khi chuyển môi trường:** dùng đúng bản vá và chạy lại [nghiệm thu trên trình duyệt](docs/cvat-integration.md#nghiệm-thu-trên-trình-duyệt) trên stack thử. Nếu dùng task 3D, kiểm chứng nhận diện ảnh context camera trái riêng trước khi triển khai.
2. **Bảo toàn baseline:** giữ nguyên [seed 45 và đính chính](docs/batch-45-review.md#nguồn-và-phép-chuẩn-hóa), đặc biệt không dùng hai verdict nguồn `Nhãn sai` ở `002230/K4,K9` làm mismatch. Sao lưu `outputs/` nếu chuyển máy vì các hồ sơ duyệt và fixture không theo Git.
3. **Đánh giá thống kê là luồng riêng:** có thể duyệt thêm seed 46 trước khi xem IoU. Chỉ hiệu chỉnh trên tập có cả ca khớp và ca lệch thật đủ điều kiện; chỉ báo precision/recall thật khi có dữ liệu phù hợp. Nếu thiếu, giữ N/A, tách lỗi tạo khỏi recall thật. Không chờ seed 46, Tracking hay LiDAR để kiểm thử UI.

## 10. Instructions for the New Session

- **Biết trước khi đọc code:** KITTI Object và KITTI Tracking là hai bộ khác nhau; `object_id` của Object là số dòng nhãn, không phải track ID. Hệ camera KITTI dùng tọa độ và quy ước cuboid nêu trên; phép chiếu `P2` là core chung dự kiến. Bản devkit tham chiếu hiện là port scalar, không phải MATLAB chạy trực tiếp.
- **Không tự ý đổi:** verdict/lý do người duyệt; frame split/seed đã dùng; bbox gốc khi tạo lỗi; định nghĩa `REVIEW` cho che/cắt biên; ngưỡng bằng N/A khi thiếu lệch thật; phân biệt CVAT với KITTI. Muốn thay đổi phương pháp/tiêu chí, ghi rõ giả thuyết, kiểm thử và sửa tài liệu trước khi coi kết quả cũ còn so sánh được.
- **Không làm lại vô ích:** không giải nén toàn bộ ZIP ảnh; không gán `K31` cho một xe khác; không tự động điền nhãn `lệch rõ` từ IoU thấp; không dùng góc bbox làm điểm tham chiếu tám đỉnh; không tính lại lô `seed=44` như dữ liệu mới; không coi 242 lỗi tạo là 242 nhãn sai thật.
- **Xác minh trực tiếp:** chạy `git status --short --branch`, kiểm tra commit/tag và tệp `outputs/`; chạy `python -m unittest discover -s tests` và `verify` nếu môi trường thay đổi; đọc `report.json`/`originals.csv`/`variants.csv` trước khi trích số. `evaluate` không đọc CSV gộp; nếu quyết định duyệt đổi, sửa file theo frame rồi chạy lại.
- **Yêu cầu báo cáo ngoài repo:** từng có yêu cầu cập nhật `nhat-ky-tuan/tuan-04.md` ở repository riêng `AI20K-Build-Phase-Cohort-5/A-052`, nhưng lượt thực hiện bị người dùng ngắt và **chưa ghi/push cập nhật**. Không khẳng định nhật ký nhóm đã được sửa; xử lý như nhiệm vụ riêng nếu người dùng yêu cầu tiếp.

**Điểm dừng thực tế:** demo Task QC 2D và duyệt mù job 3D đã xong trên stack thử; A/B/C đã xử lý kết luận của 64 bbox chưa ghép và vẫn chờ verdict 110 cặp. Luồng Tracking đã chốt pilot và thử ba mức dịch; bước tiếp là nhận 12 verdict ở lô v1, chạy nhóm hiệu chỉnh rồi chạy nhóm giữ riêng. Không suy ra độ chính xác trên lỗi thật từ thử nghiệm lỗi tạo.

## AI 2 remediation handoff ? 11 December 2026

Continue from [the remediation report](docs/ai2_remediation_report.md), not the historical incomplete AI 2 report. Branch feature/m44-checker-evaluation now has its own preserved implementation and remediation commits. Re-audit all gates independently; do not merge main automatically. The isolated 18081 QA stack, new evidence, rollback and exact test scopes are documented there. No reviewer truth or independent landmarks were fabricated.
