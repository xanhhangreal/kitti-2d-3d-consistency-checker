# Demo M44 trên CVAT thử

**Bản thử mới trên ảnh KITTI Object thật:** xem [hướng dẫn tiêm lỗi vào bản sao nhãn và chạy trên CVAT](./cvat-real-kitti-injection.md). Phần tự chứa dưới đây dùng ảnh minh họa tự vẽ để clone Git xem ngay, không thay thế phép thử trên ảnh thật.

## Demo tự chứa cho bản nộp (ca sai tổng hợp)

Bộ sáu frame và trang visualization **không cần dataset KITTI** đã lưu trong [`examples/cvat-demo/`](../examples/cvat-demo/). Có thể mở trực tiếp [`index.html`](../examples/cvat-demo/index.html), dùng hai ZIP ở cùng thư mục để nhập CVAT và xem [`report.json`](../examples/cvat-demo/report.json). Để tái sinh bộ này từ mã:

```powershell
python -m integration.cvat_demo_fixture --out outputs/cvat-synthetic-v2
```

Mở `outputs/cvat-synthetic-v2/index.html` để xem ảnh và consistency score từng ca. Để trình diễn **trên CVAT**, tạo task ảnh 2D mới từ `task-images.zip` trong thư mục đó, mở trang Task, bấm **M44 · QC KITTI Object**, nạp `kitti-source.zip`, giữ ngưỡng `0,85` và **Quét lô ảnh**. Kỳ vọng **6/6 frame, 4 FLAG, 0 REVIEW, 2 PASS**: X +1/+2 m, độ sâu +4 m và bbox 2D +60 px bị phát hiện; yaw +0,6 rad là ca lệch cố ý nhưng **bỏ sót** ở ngưỡng này. Bấm **Xem cặp** để nhìn bbox gốc và hình chiếu, rồi xem tab **Đạt ngưỡng** cho ca sạch `000008/K1` và ca yaw bỏ sót `930008/K1`. Panel hiển thị consistency score = IoU và lệch biên trung bình (px). Đây là task mới, không thay task nghiệm thu trước. Trên stack thử hiện tại, bộ sáu ca đã được nạp vào [task #10](http://127.0.0.1:18080/tasks/10), quét 6/6 và thấy yaw ở tab **Đạt ngưỡng** ngày 10/12/2026. [Task #9](http://127.0.0.1:18080/tasks/9) chỉ là bản ba frame ban đầu. ID task chỉ tồn tại trong DB cục bộ.

`report.json` định nghĩa baseline = không QC tự động (recall 0/5) và pilot = phát hiện bằng IoU `< 0,85` (recall **4/5 = 80%**) **trên đúng năm lỗi nhân tạo**. Sai số chiếu 8 đỉnh trung bình là khoảng **27,5 px** trước bước khôi phục hình học sạch và 0 px sau khôi phục **oracle**; công cụ không tự sửa nhãn. Lỗi chỉ dịch bbox có sai số chiếu đỉnh 3D = 0, còn lỗi yaw có IoU cao nên bị bỏ sót: cả hai là giới hạn minh họa có chủ ý. Đây là so sánh vòng demo có đáp án biết trước, **không phải** cải thiện lỗi chiếu của thuật toán hay mismatch recall trên lỗi thật. Không có 8 điểm ảnh gốc độc lập cho nhãn thật nên reprojection error trên dữ liệu thật vẫn N/A; `mean_edge_error_px` chỉ là residual của bốn biên bbox, không thay thế metric đó. Không cần kết luận của 110 cặp LiDAR/12 đoạn Tracking để chạy demo tổng hợp, nhưng không dùng các ca này để công bố recall trên dữ liệu thật.

Tài liệu này dùng **CVAT thử ở `http://127.0.0.1:18080`**, không phải CVAT chính ở cổng `8080`. Có hai chế độ khác nguồn dữ liệu:

| Chế độ | Mở ở đâu | Hình học được chiếu |
| --- | --- | --- |
| **M44 · QC KITTI Object** | Trang Task ảnh 2D | Cuboid và bbox từ **cùng dòng** `Car` của KITTI Object. Tám đỉnh trong hệ camera được chiếu trực tiếp bằng `P2`. |
| **Kiểm tra M44** | Job point cloud 3D | Cuboid do người gán trong CVAT, ở hệ LiDAR. Dùng nguyên lõi `m44-cuboid-qc.ts` của [repo T052 tại commit đã ghim](https://github.com/nkminh14/T052-M44-CVAT-3D-QC/blob/51c9bb3f2936871424f0f24bafeafe4a983afdc5/cvat-ui/src/utils/m44-cuboid-qc.ts): `P2 · R0_rect · Tr_velo_to_cam`, dựng các cạnh sau xoay cuboid, cắt cạnh gần camera ở mẫu số chiếu `0,1`, rồi lấy hình bao trong ảnh. |
| **Duyệt mù M44** | Cùng job 3D | Xem ảnh và hình học đã chốt, lưu kết luận riêng; không tính lại hay hiển thị điểm QC. |

Lõi CVAT tiếp tục dùng khoảng cách tâm 3D để lọc ứng viên ghép (`≤ max(1,5 m; 0,65 × chiều dài xe KITTI)`), rồi tính IoU và sai lệch tâm 2D. Cặp được ghép nhận cảnh báo vận hành nếu IoU `< 0,60` hoặc sai lệch tâm `> 20%` đường chéo bbox. Đây **không phải** phép đo độ đúng 3D ngoài đời hay ngưỡng đã hiệu chỉnh trên lỗi thật. [Runner LiDAR](../integration/lidar_qc.py) nạp **trực tiếp** module TypeScript đó từ checkout đúng commit, kiểm tra HEAD và từ chối module đã sửa; không duy trì một bản port thuật toán ghép thứ hai. Phép chiếu KITTI Object trong [checker Python](../kitti_checker/projection.py) và [bản vá Task QC](../integration/cvat-v2.74.1-kitti-task-qc.patch) cùng theo quy ước KITTI camera và `P2`; **không** áp phép biến đổi LiDAR lần nữa cho nhãn Object.

## 1. Chuẩn bị stack thử

Trên máy đang dùng, chạy các lệnh bên dưới từ **checkout chính** `C:/Users/ad/Desktop/VinAI/kitti-2d-3d-consistency-checker`, nơi có `outputs/`; worktree của phiên lập trình không chứa toàn bộ dữ liệu demo. Cần Docker Desktop đang chạy, image/volume của lần nghiệm thu và các file cục bộ trong `outputs/`. `outputs/` không theo Git; clone mới sẽ không tự có task, ảnh hoặc kết luận. Kiểm tra trước:

```powershell
Set-Location 'C:/Users/ad/Desktop/VinAI/kitti-2d-3d-consistency-checker'
docker info
docker image inspect cvat/server:m44-native-review-local cvat/ui:m44-native-review-local
Test-Path outputs/cvat-acceptance/compose.isolated.json
Test-Path outputs/cvat-native-demo/task-images.zip
Test-Path outputs/cvat-native-demo/kitti-source.zip
```

Nếu image/volume còn, khởi động lại đúng stack thử đã nghiệm thu:

```powershell
docker compose -f outputs/cvat-acceptance/compose.isolated.json `
  -f integration/cvat-m44-review.override.yml `
  up -d --no-build --pull never cvat_server cvat_ui traefik cvat_worker_chunks
docker compose -f outputs/cvat-acceptance/compose.isolated.json `
  -f integration/cvat-m44-review.override.yml ps
```

Mở `http://127.0.0.1:18080` và đăng nhập **tài khoản của stack thử**. Không dùng thông tin đăng nhập của CVAT chính. Nếu `docker info` lỗi, cần mở Docker Desktop trước. Nếu thiếu image/volume hoặc task, xem [quy trình áp hai bản vá và build](./cvat-integration.md#áp-bản-vá-và-chạy-kiểm-thử) để tạo môi trường thử mới; **chỉ thực hiện các bước áp patch/build**, sau đó khởi động bằng Compose cô lập bên trên, không chạy Compose mặc định vào cổng `8080`. Các ID task/job bên dưới chỉ đúng khi DB nghiệm thu còn nguyên. Không nạp ZIP nhãn KITTI bằng **Upload annotations**.

## 2. Demo nhanh: Task QC với đối chứng và hai lỗi tạo

1. Mở task thử **M44 synthetic acceptance** tại `http://127.0.0.1:18080/tasks/1`. Nếu task không tồn tại, tạo task ảnh 2D mới từ `outputs/cvat-native-demo/task-images.zip` (chỉ ảnh), sau đó mở trang Task mới.
2. Bấm **M44 · QC KITTI Object**. Trong panel, chọn `outputs/cvat-native-demo/kitti-source.zip` làm nguồn `label_2` + `calib`, nhập ngưỡng **`0,85`** và bấm **Quét lô ảnh**.
3. Kỳ vọng quét **3/3 frame**. Ở tab cảnh báo, `910008/K6` (IoU khoảng `0,024`) đứng trước `900008/K6` (khoảng `0,334`). `000008/K6` gốc có IoU khoảng `0,971` và không bị gắn cờ. Hai frame `900008`, `910008` là **lỗi dịch X nhân tạo**, không phải nhãn KITTI gốc bị sai.
4. Bấm **Xem cặp** để thấy bbox xanh lá và 12 cạnh cuboid chiếu; bấm **Mở frame trong job** để kiểm tra điều hướng. Có thể đối chiếu rằng annotation CVAT trước/sau QC không thay đổi. Không bấm lưu annotation chỉ để chạy QC.

Đây là ca trình diễn thứ tự ưu tiên, không phải số đo precision/recall trên lỗi thật. Bằng chứng nghiệm thu ban đầu ở [biên bản tích hợp](./cvat-integration.md#kết-quả-nghiệm-thu-task-2d--09122026).

## 3. Demo dữ liệu KITTI Object gốc

Mở task **M44 real KITTI seed 45** ở `http://127.0.0.1:18080/tasks/2`. Trong **M44 · QC KITTI Object**, chọn đồng thời hai ZIP gốc `../6. Dataset/KITTI/object/data_object_label_2.zip` và `../6. Dataset/KITTI/object/data_object_calib.zip`; có thể lọc theo các frame của `outputs/batch-45/splits.csv`. Ở ngưỡng vận hành `0,85`, lần nghiệm thu trước quét đủ **24/24 frame**, cho **0 FLAG, 60 REVIEW, 32 PASS** trên 92 `Car`. `REVIEW` chủ yếu là ca che/cắt biên, **không** đồng nghĩa nhãn sai. Đối chiếu một ca như `000177/K8` và mở đúng ảnh từ panel.

## 4. Demo cuboid LiDAR đang gán trong CVAT

Nếu DB thử còn nguyên, mở một trong ba job sau:

| Lô | Job | ZIP tham chiếu trong panel | Số cặp đã chấm ở lần chạy trước |
| --- | --- | --- | ---: |
| A | `http://127.0.0.1:18080/tasks/3/jobs/15` | `outputs/lidar-labeling-demo/qc-chu-du-an/M44-LiDAR-A-KITTI-QC.zip` | 47 |
| B | `http://127.0.0.1:18080/tasks/4/jobs/16` | `outputs/lidar-labeling-demo/qc-chu-du-an/M44-LiDAR-B-KITTI-QC.zip` | 48 |
| C | `http://127.0.0.1:18080/tasks/7/jobs/19` | `outputs/lidar-labeling-demo/qc-chu-du-an/M44-LiDAR-C-KITTI-QC.zip` | 15 |

Trong job 3D, bấm **Kiểm tra M44** → **Tải mẫu label toàn Task (.zip / nhiều .txt)**, chọn ZIP đúng lô, rồi quét. Panel lấy cuboid hiện có trong job và chiếu bằng thuật toán CVAT T052; đối chiếu bbox tham chiếu KITTI theo frame. Ví dụ lô B có cảnh báo `006964/D2 ↔ K1` (IoU khoảng `0,586`), cần người duyệt xác nhận — máy không tự kết luận nhãn sai. Với lô C, annotation nguồn phải là bản xuất **job 19**; file có tên `M44-LiDAR-C-annotations.zip` ban đầu là bản nhầm và không dùng để tái chạy.

**Lưu ý khi thuyết trình:** panel gốc của nhóm có thể hiện `Mismatch Recall 100% (Task)` và số “lỗi” tự tính. Đây là phép tổng hợp **trong chính quy tắc QC**, không phải recall đối chiếu verdict người duyệt độc lập; không đọc nó là hiệu quả đã được chứng minh trên lỗi thật. Báo cáo đánh giá độc lập vẫn cần CSV kết luận của 110 cặp có điểm.

Để trình diễn workflow kết luận, bấm **Duyệt mù M44** trong job 3D, chọn ca, nhập `khớp` / `lệch rõ` / `chưa đủ căn cứ`, lý do và lưu. Verdict thuộc tài khoản đang đăng nhập, có thể xuất CSV; không thay annotation. Chỉ dùng ca QA nếu muốn thử thao tác lưu/xuất mà không ghi kết luận thử vào A/B/C. Bộ cần người duyệt hiện là **110 cặp có điểm**; [trang ngoại tuyến](../outputs/lidar-qc-review-paired-abc/review.html) là phương án thay thế nếu không chạy được CVAT, không phải demo tích hợp.

## 5. Điều cần nói khi kết thúc demo

- **Đã đạt:** kiểm tra lô và điều hướng cặp/ảnh trên task 2D, chiếu cuboid CVAT trong job 3D, lưu kết luận mù trên stack thử.
- **Chưa đạt:** chưa triển khai hai bản vá lên CVAT chính; chưa nghiệm thu nhánh ảnh context của Task QC trên task 3D; 110 cặp LiDAR và [12 đoạn Tracking](../outputs/tracking-blind-split-v1/index.html) chưa có verdict trong hồ sơ hiện tại. Trang Tracking là workflow ngoại tuyến khác, không phải màn hình CVAT.
- **Không khẳng định:** độ đúng 3D thực tế, precision/recall trên lỗi thật hoặc lợi ích temporal Tracking khi chưa có kết luận độc lập. Xem [HANDOFF](../HANDOFF.md) để biết trạng thái mới nhất.

**Kiểm tra trực tiếp ngày 10/12/2026:** stack thử trả lời API, task fixture quét `3/3` và hiện đúng `2 FLAG` theo thứ tự trên; job B quét `20/20`, mở đúng frame `006964` và chọn cuboid cảnh báo. Các thao tác chỉ nạp nguồn tham chiếu và xem kết quả, không lưu annotation hay verdict.
