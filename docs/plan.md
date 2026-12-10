# Kế hoạch M44 từ một ảnh KITTI đến một chuỗi tracking

**Giai đoạn 1:** sửa mã nguồn CVAT để kiểm tra theo lô các cặp bbox 2D – cuboid 3D đã ghép của lớp `Car` trong KITTI Object, rồi xếp các cặp đáng nghi để người duyệt xem trên ảnh ngay trong CVAT. **Giai đoạn 2:** mở rộng sang KITTI Tracking để theo cùng xe qua nhiều frame; không phải điều kiện của bản tích hợp KITTI Object.

## Trạng thái bàn giao

**Cập nhật Tracking:** Phần demo CVAT đã hoàn tất. Mốc 2.1–2.2 đã chạy trên sequence thật `0000`. Mốc 2.3 đã giao sáu đoạn duyệt mù từ `0000` và `0001`; đang chờ verdict. Mốc 2.4 đã có [CLI đánh giá](../README.md#đánh-giá-kết-luận-theo-đoạn), kiểm thử trên dữ liệu tổng hợp và chạy kiểm tra độ phủ với manifest thật. Kết quả định lượng của Giai đoạn 1 vẫn là luồng riêng.

**Cập nhật 09/12/2026:** Đã duyệt và nhập thêm lô seed 45 (24 frame, 92 xe) từ hai CSV vào hồ sơ theo frame; chạy đánh giá và 7 kiểm thử đều thành công. Người dùng đã đính chính hai dòng nguồn `Nhãn sai` ở `002230/K4,K9`: nhãn đúng nhưng che khuất quá nhiều nên lượt duyệt không thể xác định chắc; bản chuẩn ghi `chưa đủ căn cứ`, **không** coi là mismatch 2D–3D. Lô mới có 43 `khớp`, 49 `chưa đủ căn cứ`, **0 `lệch rõ`**; `threshold=null`, precision/recall vẫn N/A. Xem [biên bản lô seed 45](batch-45-review.md). Các số của lô seed 44 bên dưới vẫn giữ làm lịch sử, không gộp để chọn ngưỡng.

**Tích hợp CVAT:** đã [nghiệm thu task 2D](cvat-integration.md#kết-quả-nghiệm-thu-task-2d--09122026) trên stack thử, với lô lỗi tạo và lô KITTI Object gốc. Seed 45 giữ nguyên làm lô đánh giá độc lập, với ngưỡng hiệu chỉnh và precision/recall N/A. Ngưỡng chạy QC là ngưỡng vận hành, không phải ngưỡng đã hiệu chỉnh. Kiểm chứng cuboid với đám mây điểm LiDAR là nhánh mở rộng.

**Nhãn LiDAR do người dùng gán:** đã chạy [nghiệm thu QC đủ lô A/B/C](cvat-integration.md#bổ-sung-lô-b--kết-quả-tổng-hợp-abc). Trong 50 frame, QC ghép và chấm 110 cặp; 3 cảnh báo vận hành, trong đó một ca mới ở B không bị che khuất/cắt biên. Đã [đối chiếu 64 kết luận bbox chưa ghép](cvat-integration.md#nhận-kết-luận-bbox-chưa-ghép) và chuẩn bị gói chỉ chứa 110 cặp còn cần duyệt. Có thể ghi verdict trên [trang duyệt ngoại tuyến](cvat-integration.md#ghi-và-đánh-giá-kết-luận-độc-lập) hoặc [ngay trong job CVAT 3D](cvat-integration.md#duyệt-mù-ngay-trong-job-cvat); cả hai dùng cùng định dạng CSV và mã ca. Chưa báo precision/recall hay thay đổi ngưỡng.

**Mốc demo đã xác nhận:** Người dùng đã thử nhập gói cảnh báo cho ca giả lập và thấy hộp bao hình chiếu dịch sang phải. ZIP/XML/JSON chỉ kiểm chứng cách hiển thị và truy vết cảnh báo; không phải luồng người dùng của sản phẩm cuối.

### Tích hợp trực tiếp vào CVAT

1. **Chạy QC từ task đang mở.** Chọn lô frame và ngưỡng IoU vận hành. Chế độ [M44 · QC KITTI Object](cvat-integration.md) chạy trong UI CVAT và áp dụng quy tắc checker KITTI; dùng mã frame gốc và lấy bbox/cuboid từ cùng dòng `Car`. Không suy ID KITTI từ thứ tự frame trong CVAT; ảnh không xác định được nguồn phải có lý do rõ ràng.
2. **Duyệt cảnh báo trong chính task.** Danh sách hiển thị từng cặp `FLAG`, hạng, mã frame/xe, IoU và lý do; xếp IoU thấp trước. Chọn một dòng để xem đúng ảnh với bbox gốc và 12 cạnh cuboid chiếu, rồi mở đúng frame trong job nếu cần. Hiển thị `REVIEW` riêng cho ca che/cắt biên hoặc không đo được.
3. **Tiêu chí nghiệm thu.** Trên một lô có đối chứng khớp và hai lỗi giả lập ở hai mức, chạy trực tiếp từ CVAT mà không cần nhập gói QC; xác nhận thứ tự ưu tiên, điều hướng đến đúng ảnh/cặp và nhãn gốc không bị ghi đè. Sau đó thử trên lô KITTI thực. Không dùng lỗi giả lập để tuyên bố hiệu quả phát hiện trên nhãn thật.

**Dữ liệu bổ sung:** Seed 46 có 12 frame hiệu chỉnh + 12 frame đánh giá, không trùng pilot hay hai lô trước; 69 xe cần duyệt, năm frame không có `Car`. Chưa có verdict hoặc `evaluate`. Có thể tiếp tục duyệt mù khi cần thêm mẫu; không dùng lô này làm điều kiện để chốt seed 45 hoặc thử nhập CVAT.

### Đã thực hiện

1. Xây dựng checker Python ngoại tuyến: đọc ba ZIP `image_2`, `label_2`, `calib`; lấy bbox 2D và cuboid 3D từ cùng dòng `Car`; chiếu tám đỉnh bằng `P2`; tính IoU, sai lệch biên và trạng thái `PASS`/`FLAG`/`REVIEW`. Mã nguồn ở `kitti_checker/`, hướng dẫn ở [README](../README.md). Bộ 25 kiểm thử Python bao gồm cả xuất cảnh báo, đánh giá CSV verdict, đối soát trường hợp LiDAR chưa ghép và Tracking.
2. Hoàn thành mốc frame `000008`: sáu xe có overlay và CSV; 48 đỉnh khớp bản chuyển công thức KITTI devkit với sai khác tối đa `1,17 × 10⁻¹³ px`. Người duyệt kết luận K2/K4/K5/K6 `khớp`, K1/K3 `chưa đủ căn cứ`; không có `lệch rõ`. Tạo 44 biến thể lỗi từ bốn cặp `khớp`, ghi tại `outputs/000008/variants.csv`.
3. Chuẩn bị và duyệt lô độc lập với IoU gồm tám frame / 36 xe, chia trước thành 19 xe hiệu chỉnh và 17 xe đánh giá (`outputs/batch/splits.csv`). Frame `004261` không có `Car`. CSV gộp do người duyệt cung cấp được lưu tại `outputs/batch/review.csv`; các quyết định đã được chuẩn hóa và đưa vào CSV của từng frame. Bản trước khi sửa mã nhầm `K31` nằm tại `outputs/batch/review.before-final-correction.csv`. Theo xác nhận cuối: `005748/K12` là `khớp`; `000956/K3` và `005748/K4`, `K5` là `chưa đủ căn cứ` vì người duyệt không thấy xe; dòng `005748/K31` bị bỏ vì gõ nhầm. Không suy đoán xe `K31` tương ứng dòng nào.
4. Đã chạy `python -m kitti_checker evaluate --batch outputs/batch`. Tập hiệu chỉnh: **9 khớp, 10 chưa đủ căn cứ, 0 lệch rõ**. Tập đánh giá: **13 khớp, 4 chưa đủ căn cứ, 0 lệch rõ**. Tạo `outputs/batch/originals.csv`, `variants.csv` (242 biến thể từ 22 cặp khớp) và `report.json`. Trong tập hiệu chỉnh, IoU trung bình giảm khoảng `0,185 / 0,336 / 0,570` khi dịch X thêm `0,25 / 0,5 / 1 m`; quay yaw 180° gần như không đổi hình bao.

### Chưa hoàn thành / giới hạn kết luận

- **Chưa có ca lệch thật được xác nhận** trong hai tập, nên không thể tối ưu ngưỡng F1 và không thể báo precision, mismatch recall hay lợi ích xếp hạng IoU trên lỗi thật. `report.json` ghi `threshold`, `precision`, `mismatch_recall` là `null`. Vì chưa có ngưỡng, checker gán `REVIEW` cho mọi cặp trong báo cáo; `review_rate=1.0` ở đây **không** phải tỷ lệ mơ hồ của người duyệt (người duyệt có 14/36 cặp `chưa đủ căn cứ`). Không gọi kết quả này là mô hình đã phát hiện lỗi thật.
- 242 biến thể chỉ đo độ nhạy IoU của lỗi tạo; chưa có tỷ lệ `FLAG` có nghĩa vì chưa hiệu chỉnh ngưỡng. Ca yaw 180° minh họa giới hạn của hộp bao 2D. Chưa xác minh chiều sâu/kích thước thật bằng LiDAR.
- Lô tám frame là thử nghiệm quy trình nhỏ, chưa phải đánh giá trên toàn bộ 200 ảnh hay bộ KITTI Object. Giai đoạn 2 có trình xem và cảnh báo thí điểm; chưa có đánh giá trên sequence Tracking thật.

### Việc tiếp theo cho session mới

1. Duyệt 110 cặp đã ghép A/B/C và [đánh giá cùng lần chạy](cvat-integration.md#ghi-và-đánh-giá-kết-luận-độc-lập). Không làm lại 64 bbox chưa ghép. [Đã đối soát 23 bbox nhìn rõ](cvat-integration.md#đối-soát-23-bbox-nhìn-rõ-nhưng-chưa-ghép) và không tìm được ứng viên qua điều kiện ghép 3D; nếu cần bổ sung nhãn, mở point cloud để xác nhận xe có đủ điểm. Phân xử verdict mâu thuẫn và giữ ca không đủ căn cứ ngoài mẫu số. Khi chuyển môi trường, kiểm tra lại Task QC 2D và luồng duyệt mù job 3D theo [HANDOFF](../HANDOFF.md#tiếp-tục-ở-session-mới).
2. Lấy thêm frame **trước khi xem IoU**, chia hiệu chỉnh/đánh giá cấp frame và duyệt độc lập. Chỉ khi có ca `lệch rõ` thực sự trên ảnh gốc cùng ca `khớp` ở tập hiệu chỉnh mới chọn ngưỡng F1; không biến `chưa đủ căn cứ` thành `lệch rõ`, không dùng lỗi tạo hay tập đánh giá để chọn ngưỡng. Nếu vẫn không có ca lệch thật, giữ recall là N/A và báo riêng thay đổi IoU của lỗi tạo.
3. Sau khi có ngưỡng, chạy lại checker/báo cáo, ghi số đếm báo nhầm, bỏ sót, tỷ lệ REVIEW và so ưu tiên IoU thấp với chọn ngẫu nhiên ở cùng ngân sách duyệt. Việc này không chặn triển khai thí điểm Tracking sau khi demo Giai đoạn 1 đã hoàn tất.

## 1. Bằng chứng để dùng một cặp nhãn làm mẫu chuẩn

| Điều cần xác minh | Bằng chứng | Kết luận có thể ghi |
|---|---|---|
| Hai nhãn thuộc cùng xe theo KITTI | Bbox và cuboid cùng dòng `Car`. Lưu mã frame, số dòng và, với Tracking, mã sequence và track ID. | KITTI gán hai nhãn cho cùng một đối tượng. |
| Phần mềm dựng và chiếu đúng cuboid | Ca kiểm thử có đáp án tính tay và đối chiếu tám đỉnh với KITTI devkit trên cùng dữ liệu. | Phép triển khai phù hợp với tham chiếu trên các ca đã kiểm tra. |
| Cặp nhãn phù hợp với xe nhìn thấy | Người duyệt xem ảnh gốc, bật/tắt riêng bbox và khung dây trước khi thấy điểm. Lưu ảnh, lý do và kết luận; nhờ người thứ hai phân xử khi bất đồng. | Dùng cặp được xác nhận `khớp` làm mẫu sạch. Giữ cả `lệch rõ` và `chưa đủ căn cứ` trong hồ sơ. |

Nếu hai hộp cùng lệch sang phải chiếc xe, IoU giữa chúng vẫn có thể cao. Khi đầu xe nằm ngoài ảnh, người duyệt có thể thiếu căn cứ dù đo được IoU. Mẫu chuẩn của M44 xác nhận độ khớp trên ảnh camera trái. Muốn kết luận về chiều sâu hay kích thước thật cần thêm bằng chứng 3D như điểm LiDAR trên xe.

## 2. Giai đoạn 1 — Xác minh độ khớp trên từng frame KITTI Object

### 1. Chuẩn bị dữ liệu

Dùng tập training có nhãn của [KITTI Object Detection](https://www.cvlibs.net/datasets/kitti/eval_object.php?obj_benchmark=3d). Mỗi lần chạy nhận ba tệp có cùng mã frame.

| Tệp ví dụ | Nội dung |
|---|---|
| `training/image_2/000008.png` | Ảnh gốc từ camera màu trái |
| `training/label_2/000008.txt` | Mỗi dòng mô tả một đối tượng hoặc vùng `DontCare` |
| `training/calib/000008.txt` | Calibration của frame, gồm ma trận chiếu `P2` kích thước 3 × 4 |

### 2. Đọc cặp nhãn 2D–3D

Lọc dòng `Car`, giữ số dòng gốc làm mã xe và đọc các trường sau từ cùng dòng.

| Trường | Thứ tự và quy ước |
|---|---|
| `bbox_2d` | `[left, top, right, bottom]`, đơn vị pixel trên ảnh gốc |
| `dimensions` | `[height, width, length]`, đơn vị mét |
| `location` | `[x, y, z]` của **tâm mặt đáy** cuboid trong hệ camera, đơn vị mét |
| `rotation_y` | Góc quay quanh trục Y của camera, đơn vị radian |
| `occluded`, `truncated` | Mức che khuất và cắt biên dùng khi xét điều kiện chấm điểm |

### 3. Dựng cuboid và kiểm chứng phép chiếu

Với kích thước `(h, w, l)`, dựng tám đỉnh cục bộ từ `x = ±l/2`, `y ∈ {0, −h}`, `z = ±w/2`. Quay quanh Y theo `rotation_y`, rồi cộng `location`. Với mỗi đỉnh trong hệ camera, tính `q = P2 · [X, Y, Z, 1]ᵀ` và pixel `(q₁/q₃, q₂/q₃)`. Nối 12 cạnh để vẽ khung dây. Lấy min/max tọa độ ảnh để dựng hộp bao hình chiếu. Giữ bbox 2D đọc từ nhãn làm tham chiếu.

**Kiểm thử trước khi chấm nhãn.** Với camera giả lập có tiêu cự 100 px, tâm ảnh (50, 50) và không tịnh tiến, điểm (1, 0, 10) phải chiếu tới (60, 50). Trên một frame KITTI thật, đối chiếu tám đỉnh với devkit và lưu sai khác cùng ảnh overlay. Nếu có đỉnh ở `Z ≤ 0,01 m` hoặc mẫu số chiếu không dương, chuyển xe sang `REVIEW` và ghi lý do.

### 4. So sánh hình chiếu với nhãn gốc

Cắt cả hai hộp theo cùng biên ảnh trước khi đo. Hai hộp trùng nhau phải cho IoU bằng 1, hai hộp rời nhau phải cho IoU bằng 0.

| Chỉ số | Cách đọc trong pilot |
|---|---|
| IoU | Diện tích giao chia diện tích hợp giữa bbox gốc và hộp bao hình chiếu. |
| Boundary deviation | Lấy trị tuyệt đối của hiệu tọa độ ở từng biên trái, trên, phải, dưới. Trung bình bốn giá trị là `mean_edge_error_px`. |
| Reprojection error | Khoảng cách Euclid theo pixel giữa đỉnh chiếu và điểm 2D tham chiếu được đánh dấu độc lập cho **cùng đỉnh**. Khi chỉ có bbox, ghi `N/A`. Bốn góc bbox không cung cấp tương ứng cho tám đỉnh cuboid. |
| Consistency score | Baseline theo brief dùng chính IoU trên thang 0–1 làm điểm nhất quán. Sai lệch biên được hiển thị riêng để giải thích điểm. |

Với xe nhìn rõ (`occluded = 0`, `truncated = 0`) và hai hộp hợp lệ, hiển thị `Consistent` (`PASS`) nếu IoU đạt hoặc vượt ngưỡng đã hiệu chỉnh, và `Inconsistent` (`FLAG`) nếu thấp hơn. Ca che khuất, cắt biên hoặc hình học không hợp lệ nhận `REVIEW` kèm lý do. Để trống điểm khi hình học không hợp lệ.

### 5. Thử khả năng phát hiện lỗi

Người duyệt xem ảnh cùng hai nhãn trước khi thấy điểm, ghi `khớp`, `lệch rõ` hoặc `chưa đủ căn cứ` và lý do. Với cặp đã xác nhận khớp, giữ ảnh và bbox 2D cố định, lưu bản gốc làm đối chứng rồi thay đổi từng yếu tố riêng biệt.

| Lỗi tạo | Thay đổi trên cuboid |
|---|---|
| Dịch ngang | Cộng lần lượt 0,25 / 0,5 / 1 m vào X. |
| Sai kích thước | Nhân kích thước với 0,8 hoặc 1,2, giữ tâm đáy cố định. |
| Sai góc quay | Thay đổi `rotation_y`, ghi góc đã thêm. Ca quay 180° có thể giữ nguyên hộp bao hình chiếu. |
| Sai chiều sâu | Thay đổi riêng Z, ghi độ dịch theo mét và kiểm tra các đỉnh còn chiếu hợp lệ. |

Lưu mã frame, dòng nhãn, phép biến đổi, độ lớn, điểm trước/sau và trạng thái. Khi đánh giá trên nhiều ảnh, chia tập trước khi tạo lỗi, giữ ảnh gốc và mọi biến thể trong cùng tập. Chọn ngưỡng trên tập hiệu chỉnh theo F1 rồi cố định khi đánh giá. Báo riêng precision, mismatch recall và tỷ lệ REVIEW trên ảnh gốc đã duyệt với kết quả theo loại và mức lỗi nhân tạo.

### Đầu ra cần bàn giao của pilot

Chương trình Python chạy ngoại tuyến nhận một frame và xuất ảnh gốc có chú giải cho bbox 2D Ground Truth, khung dây cuboid 3D và hộp bao hình chiếu. Mỗi xe có mã dòng nhãn để tra IoU, boundary deviation (px), consistency score và trạng thái ngay trên ảnh hoặc trong bảng chú giải đi kèm ảnh. Bảng CSV theo xe giữ các cột `frame_id`, `object_id`, `iou`, `mean_edge_error_px`, `status`, `reason`.

### Mốc đầu tiên trên frame 000008

[CSV mẫu](../examples/cvat/QC_000008_theo_do_sau.csv) ghi kết quả **cuboid CVAT đối chiếu với KITTI**: năm xe có cặp đạt theo prototype, K5 chưa có cặp CVAT xác nhận. Để xác minh **cặp gốc KITTI**, cần dựng cuboid từ chính dòng nhãn của từng xe và đối chiếu với bbox cùng dòng. Trong sáu xe của frame này, K5 và K6 có cả mức che khuất và cắt biên bằng 0, nên được ưu tiên duyệt. Việc K5 thiếu cặp CVAT không cản trở bước này.

Mốc một ảnh hoàn thành khi có kết quả kiểm thử phép chiếu, overlay cho sáu xe và hồ sơ duyệt xác định được cặp nào đủ căn cứ làm mẫu sạch. Lõi chiếu và quy trình duyệt này sẽ được dùng lại ở Giai đoạn 2 trên KITTI Tracking, khi mỗi quan sát có thêm mã sequence và track để so sánh qua nhiều frame.

### Nghiệm thu theo lô sau mốc một ảnh

Lấy mẫu ảnh gốc độc lập với IoU. Khi nhiều ngưỡng cho cùng F1 trên tập hiệu chỉnh, chọn ngưỡng tạo ít cảnh báo hơn. Với cùng ngân sách mở ảnh (brief đề xuất 10% số cặp đủ điều kiện), so số ca lệch đã xác nhận tìm được trong nhóm IoU thấp nhất với số kỳ vọng khi chọn ngẫu nhiên. Báo số đếm, ví dụ báo nhầm và bỏ sót bên cạnh các tỷ lệ. Cặp đã xác nhận lệch nhưng nhận REVIEW vẫn thuộc mẫu số mismatch recall. Nếu chưa có ca lệch thật được xác nhận, ghi recall trên ảnh gốc là N/A và báo riêng khả năng phát hiện lỗi tạo.

## 3. Giai đoạn 2 — KITTI Tracking, kiểm tra cùng xe qua nhiều frame

Đơn vị duyệt là một đoạn liên tiếp của một xe trong một sequence có nhãn. Dùng track ID do KITTI cung cấp. Thứ tự mã ảnh của bộ Object không xác lập quan hệ thời gian. KITTI Tracking cung cấp 21 sequence training cùng ảnh trái, calibration, nhãn và gói GPS/IMU. [KITTI Tracking](https://www.cvlibs.net/datasets/kitti/eval_tracking.php)

**Mốc 2.1–2.2:** chọn track, mở ba frame liên tiếp, xuất số đo từng biên và cảnh báo có liên kết bằng chứng. Biên lấy hình bao chiếu trừ bbox gốc sau khi cắt theo biên ảnh; số dương dịch phải/xuống, số âm dịch trái/lên. Cảnh báo một frame cần vượt 20% kích thước bbox so với *cả hai* frame kề đang tương đồng. Cảnh báo kéo dài cần cùng biên lệch tối thiểu 15% cùng hướng trong ba frame; các khoảng chồng nhau của nhiều biên được gộp, giữ khoảng riêng từng biên. Chuỗi tổng hợp phát hiện đúng một frame đột ngột và một đoạn kéo dài. Sequence thật `0000` có 9 track `Car`, 61 quan sát `MEASURED`, 182 `REVIEW`, 0 cảnh báo ở ngưỡng vận hành. Không diễn giải 0 cảnh báo thành 0 lỗi thật.

**Mốc 2.3–2.4:** đã xuất sáu đoạn duyệt mù, chọn bằng seed 44 từ `0000` và `0001` mà không dùng IoU/cảnh báo. Mẫu này thử quy trình, **không dùng làm tập giữ riêng**. Lệnh `track-evaluate` so thứ tự ưu tiên và định vị sự kiện của hai cách trên cùng mẫu. Nó xác nhận nguồn theo manifest, tách nhóm sequence khi có split, thử dịch X trên các đoạn sạch đã duyệt và giữ báo cáo lỗi tạo riêng. Hiện báo cáo pilot ghi 6/6 đoạn chờ; chưa công bố độ chính xác hay lợi ích của cảnh báo theo thời gian. Khi có kết luận, chạy lại pilot và giữ một nhóm sequence mới để đánh giá chính thức trước khi chọn ngưỡng.

| Mốc | Việc thực hiện | Điều kiện hoàn thành |
|---|---|---|
| 2.1. Tái hiện một track | Đọc theo `(sequence_id, frame_id, track_id)`. Dùng calibration của sequence và lõi chiếu giai đoạn 1. Tách đoạn khi mất frame hoặc thiếu nhãn. | Chọn xe để xem đúng đối tượng ở frame trước, hiện tại và sau. Hiển thị rõ khoảng trống. |
| 2.2. Đo độ ổn định | Theo dõi IoU và bốn hiệu tọa độ có dấu (biên chiếu trừ biên nhãn). Chuẩn hóa hiệu trái/phải theo chiều rộng bbox, trên/dưới theo chiều cao. Tìm frame lệch đột ngột và đoạn lệch kéo dài về cùng phía. | Mỗi cảnh báo ghi track, khoảng frame, biên thay đổi và ảnh minh chứng. Dùng REVIEW khi che khuất hoặc cắt biên làm gián đoạn so sánh. |
| 2.3. Xác minh theo đoạn | Người duyệt xem đoạn trước khi thấy điểm, xác định frame đầu–cuối và lý do. Ví dụ, ở frame giữa khung dây trượt khỏi xe trong khi bbox vẫn bám xe, sau đó khớp lại. | Mỗi kết luận truy được về ảnh thực tế. Ghi “chưa đủ căn cứ” nếu che khuất hoặc thay đổi góc nhìn làm bằng chứng mơ hồ. |
| 2.4. Đánh giá giá trị tăng thêm | Chia tập theo sequence trước khi hiệu chỉnh. Trên đoạn sạch tạo riêng lỗi dịch ở một frame và lỗi dịch cùng hướng kéo dài. So checker từng frame với checker theo thời gian trên cùng dữ liệu và ngân sách duyệt. | Báo số đoạn lệch tìm được, báo nhầm, bỏ sót và ca mà ngữ cảnh trước–sau thay đổi quyết định. Đếm một lỗi kéo dài là một sự kiện. |

**Diễn giải chuyển động.** Bản đầu theo dõi sai lệch 2D–3D đo trong từng ảnh. Để kết luận xe nhảy vị trí trong không gian, cần đồng bộ pose, bù chuyển động camera, đưa vị trí về cùng hệ tọa độ và xét chuyển động thật của xe. Nghiệm thu phép biến đổi này riêng trước khi dùng cảnh báo chuyển động 3D. Quy mô mẫu và ngưỡng cảnh báo theo thời gian sẽ được xác định từ dữ liệu pilot.

## 4. Bàn giao cuối dự án

- **Bộ mẫu có bằng chứng.** Mỗi cặp hoặc đoạn có nguồn, mã xe hoặc track, kết luận của người duyệt, lý do và ảnh đối chiếu. Ghi rõ nhãn KITTI gốc, cuboid CVAT và lỗi tạo.
- **Checker chạy lại được.** Hai bộ đọc Object và Tracking dùng chung lõi hình học. Lưu danh sách tập, cấu hình ngưỡng và CSV kết quả. Lưu kết luận người duyệt riêng với trạng thái tự động.
- **QC KITTI Object trong CVAT.** Reviewer chạy kiểm tra theo lô và duyệt các cặp trên ảnh hiện có, không nhập gói QC trung gian. Chế độ theo track thuộc Giai đoạn 2; [prototype HTML](../examples/cvat/kitti-2d-3d-consistency-checker.html) chỉ dùng minh họa.
- **Báo cáo thực nghiệm.** Với cùng công duyệt, xếp theo IoU tìm thêm bao nhiêu cặp lệch trên ảnh? Trên sequence giữ riêng, ngữ cảnh thời gian giúp phát hiện thêm đoạn lệch hoặc giảm báo nhầm nào?
