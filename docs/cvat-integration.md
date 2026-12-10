# M44 trong CVAT: kiểm tra KITTI và duyệt mù

## Mục tiêu và mã nguồn đích

Chạy kiểm tra cả lô ảnh ngay trong CVAT; xếp các cặp `Car` đáng nghi để người duyệt mở đúng ảnh và xem bbox 2D cùng cuboid chiếu. Không nhập gói annotation QC trung gian và không ghi đè annotation của task.

Đích tích hợp là [repo CVAT của thành viên T052](https://github.com/nkminh14/T052-M44-CVAT-3D-QC/tree/51c9bb3f2936871424f0f24bafeafe4a983afdc5), commit `51c9bb3f2936871424f0f24bafeafe4a983afdc5` (CVAT Community v2.74.1). [Bản vá](../integration/cvat-v2.74.1-kitti-task-qc.patch) sửa **mã nguồn CVAT**; không phải file annotation. Không trộn nó với nhánh chính của repo checker hoặc chép cả repo CVAT vào repo checker.

Để trình diễn hai luồng trên stack thử, dùng [hướng dẫn demo từng bước](./cvat-demo.md). Phép chiếu cuboid CVAT trong job 3D lấy trực tiếp từ [lõi TypeScript của T052](https://github.com/nkminh14/T052-M44-CVAT-3D-QC/blob/51c9bb3f2936871424f0f24bafeafe4a983afdc5/cvat-ui/src/utils/m44-cuboid-qc.ts); runner tái lập kiểm tra đúng commit/module trước khi nạp lõi đó. Cuboid KITTI Object đã ở hệ camera nên chế độ Task QC và checker Tracking dùng `P2` trực tiếp, không áp thêm extrinsic LiDAR.

| Chế độ | Đầu vào và mục đích |
|---|---|
| **Kiểm tra M44** của thành viên nhóm | Job 3D có cuboid đang gán trong CVAT. Ước lượng cặp tương ứng với nhãn KITTI mẫu và hiển thị phép chiếu trực tiếp từ LiDAR. Giữ nguyên mã, quy tắc và nút đang có. |
| **M44 · QC KITTI Object** mới | Trang Task, quét các frame ảnh KITTI Object từ các job trong task. Cả bbox và cuboid lấy **cùng một dòng `Car`**; không cần có sẵn cuboid CVAT và không ghép lại dựa trên IoU. Dùng thẳng `P2` vì cuboid trong `label_2` đã ở hệ camera. |
| **Duyệt mù M44** | Job 3D, mở ảnh camera trái cùng bbox/cuboid của gói đã chốt. Lưu verdict theo tài khoản CVAT và xuất CSV; không hiển thị điểm hay sửa annotation. |

## Áp bản vá và chạy kiểm thử

Chạy từ repo checker M44 để lấy đường dẫn patch, rồi tạo checkout CVAT riêng bên cạnh:

```powershell
$patch = (Resolve-Path .\integration\cvat-v2.74.1-kitti-task-qc.patch).Path
Set-Location ..
git clone https://github.com/nkminh14/T052-M44-CVAT-3D-QC.git
cd T052-M44-CVAT-3D-QC
git switch --detach 51c9bb3f2936871424f0f24bafeafe4a983afdc5
git switch -c m44/kitti-task-qc
git apply --check $patch
git apply $patch
node dev/verify_m44_kitti_task_qc.mjs
node dev/verify_m44_parity.mjs
docker build -f Dockerfile.ui -t cvat/ui:m44-kitti-task-qc-local .
```

Dùng Node có thể tải TypeScript trực tiếp (đã chạy với Node LTS từ Docker). Nếu máy không cài Node, từ gốc checkout có thể dùng `docker run --rm --mount "type=bind,source=$((Get-Location).Path),target=/src,readonly" -w /src node:lts-slim node dev/verify_m44_kitti_task_qc.mjs`.

Bản vá **Task QC** chỉ đổi UI, không cần migration. Bản vá **Duyệt mù** ở phần sau có migration riêng. Dùng image mới cho **môi trường thử** trước; không tự gắn lại tag của UI đang chạy. Repo CVAT nguồn của nhóm không bị thay đổi; các bản vá được quản lý trong repo checker.

**Tại mốc Task QC:** patch áp được lên commit đã ghim; kiểm thử TypeScript cho K6 và ZIP nguồn thử đạt; 9 nhóm kiểm thử cũ của repo CVAT và 11 test Python tại thời điểm đó đều đạt. Image `cvat/ui:m44-kitti-task-qc-local` (ID `d6af4f48cb3d`) dùng cho lần nghiệm thu 2D. Stack thử hiện dùng image `m44-native-review-local` có cả hai bản vá; stack chính vẫn dùng `v2.74.1`.

## Nghiệm thu trên trình duyệt

1. Mở trang **Task** trên bản CVAT đã build, với các ảnh KITTI Object camera trái gốc có tên sáu chữ số (`000008.png`, v.v.). Mở **M44 · QC KITTI Object**. Có thể dùng task 3D nếu mỗi frame có ảnh context camera trái xác định được; cần nghiệm thu kiểu task đó riêng.
2. Chọn cùng lúc ZIP **dữ liệu nguồn KITTI** `data_object_label_2.zip` và `data_object_calib.zip`, hoặc thư mục có các thư mục con `label_2` và `calib`. Đây là đầu vào đọc cục bộ để tính QC, **không phải Upload annotations**. Dùng mã frame KITTI để chọn lô hoặc để trống để quét các frame còn hiệu lực trong task.
3. Nhập ngưỡng vận hành, chọn **Quét lô ảnh**. Tab cảnh báo xếp IoU thấp nhất trước; tab `REVIEW` dành riêng cho ca che/cắt biên hoặc hình học không hợp lệ. Frame thiếu tệp, trùng ID hoặc thiếu ảnh camera trái không bị coi là đã đo; xem danh sách lỗi theo frame.
4. Bấm **Xem cặp** để xem bbox gốc xanh lá và 12 cạnh chiếu xanh dương. **Mở frame trong job** chuyển đến job và frame CVAT tương ứng. QC không chỉnh annotation hiện có; reviewer quyết định có cần sửa hay không.

Ca nghiệm thu ưu tiên: có bộ thử cục bộ ở `outputs/cvat-native-demo/` (không vào Git). Tạo task 2D thử từ `task-images.zip` làm dữ liệu ảnh, sau đó chọn `kitti-source.zip` **trong panel M44**. Gói chứa một đối chứng và hai bản sao `000008` có K6 dịch X `+1 m`/`+2 m` trong nhãn nguồn thử. Ngưỡng `0,85`: K6 đối chứng khoảng `0,971` không bị gắn cờ; hai lỗi đứng theo thứ tự `0,024` rồi `0,334`. Giữ fixture độc lập với KITTI gốc và seed 45. Nếu thiếu mismatch thật, kết quả seed 45 vẫn N/A; giá trị `0,85` chỉ là ví dụ vận hành.

### Kết quả nghiệm thu task 2D — 09/12/2026

Chạy trên stack CVAT thử tại `127.0.0.1:18080`, với cơ sở dữ liệu và volume riêng. Không nạp ZIP nguồn bằng **Upload annotations**.

| Ca | Kết quả ở ngưỡng vận hành `0,85` |
| --- | --- |
| Fixture: đối chứng và hai lỗi dịch X | **3/3 frame**, **2 FLAG**, **12 REVIEW**. Thứ tự đúng: `910008/K6` (`0,024`), rồi `900008/K6` (`0,334`). Lọc riêng `000008` cho **0 FLAG**, **4 REVIEW**. |
| Ảnh, job và tính toàn vẹn | Hiển thị ảnh `1242 × 375` với đường bbox xanh lá và khung dây xanh dương. URL từ panel dẫn đến job chứa `910008.png`; JSON annotation của job có sẵn một bbox người dùng và giống hệt trước/sau QC. |
| KITTI gốc, seed 45 | Hai ZIP gốc nạp đủ **7.481** mã, quét **24/24 frame**, **0 FLAG**, **60 REVIEW**. Python cùng ngưỡng cho **32 PASS**, **60 REVIEW** trên **92 cặp**, gồm ba frame không có `Car`. Đã mở xem `000177/K8` (`0,979`, che khuất), và URL từ panel mở đúng `000177.png` ở frame CVAT `1`, khác frame đầu của job. |

Kết quả này nghiệm thu thao tác QC của task 2D, không đo hiệu quả phát hiện lỗi thật. Không sửa hồ sơ seed 45; ngưỡng hiệu chỉnh, precision và mismatch recall vẫn N/A theo [biên bản duyệt](batch-45-review.md).

## Demo gán mới cuboid trên LiDAR

Hai gói `outputs/lidar-labeling-demo/M44-LiDAR-{A,B}-20frames.zip` chỉ chứa dữ liệu để gán: mỗi gói có 20 point cloud PCD và 20 ảnh camera trái làm **Context**, ghép theo mã KITTI sáu chữ số. 40 frame không trùng nhau, không lấy từ pilot hoặc lô seed 44–46. Lấy mẫu seed 47, chọn cảnh có xe nhìn rõ để thuận tiện gán và cân tải hai lô (77/76 dòng `Car` gốc); không dùng lô này để ước lượng độ chính xác trên toàn KITTI. Dữ liệu điểm và PNG gốc được đối chiếu từng byte; chỉ thêm header PCD, không đổi hệ tọa độ. Hai gói đã nhập thử vào CVAT và tạo được hai task 3D trống, mỗi task một job và một ảnh context trên mọi frame.

1. Gửi hai gói dữ liệu và `HUONG-DAN-LABEL.txt` cho người gán. **Giữ riêng** `qc-chu-du-an/`, vì chứa nhãn KITTI gốc (cả bbox 2D lẫn tham số 3D) và calib theo frame. Nhờ người gán dùng nhãn `Car`, kiểu **Cuboid → Shape**; KITTI Object không theo dõi xe qua các frame.
2. Nhận ZIP **Datumaro 3D 1.0** được xuất từ task, không kèm ảnh. Nếu người gán làm trực tiếp trên task QC, chỉ cần họ lưu annotation. Nếu họ dùng môi trường riêng, mở task tạo từ **chính ZIP dữ liệu cùng lô** rồi dùng **Import annotations → Datumaro 3D 1.0** trên task trống. Đừng nhập nhãn KITTI gốc làm annotation. Giữ tên tệp và các mã KITTI khi chuyển giữa môi trường.
3. Mở job 3D → **Kiểm tra M44** → **Tải mẫu label toàn Task (.zip / nhiều .txt)** → chọn `qc-chu-du-an/M44-LiDAR-{A,B}-KITTI-QC.zip` tương ứng. Chế độ này đọc cuboid hiện có trong job, chiếu từ LiDAR bằng `P2 · R0_rect · Tr_velo_to_cam` của đúng frame và so với bbox `Car` gốc. Đây **không phải** nút **M44 · QC KITTI Object** ở trang Task: nút ở trang Task chỉ kiểm tra cặp đã ghép trong nhãn KITTI. Giữ mỗi lô trong một job để panel quét đủ 20 frame.
4. Công cụ đề xuất ghép xe theo từng frame, không có khóa cặp được xác nhận sẵn giữa CVAT và KITTI. Người duyệt kiểm tra lại các ghép sai, thiếu hoặc mơ hồ trước khi kết luận cuboid lỗi. IoU trên ảnh không tự chứng minh kích thước hoặc vị trí 3D đúng.

**Thử vòng xuất–nhập–QC:** trên task thử riêng với frame `001125`, một cuboid mẫu xuất Datumaro 3D rồi nhập vào task trống được chấm là một cặp; năm bbox KITTI khác vẫn báo thiếu cuboid. Bản export thử làm tròn tọa độ/góc đến hai chữ số thập phân; nếu cần giữ độ chính xác nội bộ, chạy QC trực tiếp trên task nơi gán sau khi đã lưu. Cuboid mẫu chỉ tồn tại trong task thử, không nằm trong hai lô gửi cho người gán.

### Kết quả trên nhãn người gán — lô A/C

Lô A dùng ZIP người gán trả, nhập vào job trống 15 và kiểm tra đủ 103 cuboid. ZIP ban đầu có tên lô C chứa **20 mã lô A và không có cuboid**; không dùng làm đầu vào. Nhãn đúng vẫn lưu trong job 19; xuất lại thành `M44-LiDAR-C-annotations-job19.zip`, đủ 10 mã C và 50 cuboid. Không ghi đè ZIP trả về ban đầu và không sửa nhãn C. Bảng dưới là kết quả lần đầu, khi chưa nhận lô B.

| Kết quả tự động của **Kiểm tra M44** | A | C | Tổng |
| --- | ---: | ---: | ---: |
| Frame có cuboid / frame đã quét | 20/20 | 10/10 | 30/30 |
| Cuboid `Car` người dùng gán | 103 | 50 | 153 |
| Bbox `Car` KITTI | 77 | 21 | 98 |
| Cặp công cụ ghép và có điểm | 47 | 15 | 62 |
| Đạt theo quy tắc vận hành của panel | 45 | 15 | 60 |
| Cảnh báo lệch theo quy tắc vận hành của panel | 2 | 0 | 2 |
| Cuboid ngoài ảnh camera trái | 52 | 35 | 87 |
| Cuboid chưa xác định được xe | 4 | 0 | 4 |
| Bbox KITTI chưa có cặp xác nhận | 30 | 6 | 36 |
| IoU trung vị của các cặp đã ghép | 0,794 | 0,885 | — |

Panel đề xuất ghép cặp dựa trên vị trí 3D tham chiếu KITTI và độ khớp hình chiếu. Với cặp đã ghép, quy tắc vận hành là IoU ≥ `0,60` và sai lệch tâm 2D ≤ `20%` đường chéo bbox. Quy tắc này khác ngưỡng vận hành `0,85` ở chế độ QC cặp KITTI gốc. 87 cuboid ngoài ảnh không thể kết luận đúng/sai từ ảnh trái. 36 bbox chưa ghép không đồng nghĩa với 36 xe bị bỏ sót; cần kiểm tra che khuất, khả năng quan sát LiDAR và liên kết xe. Không so chất lượng hai người gán dựa trên IoU trung vị vì họ làm trên các frame khác nhau.

Hai cảnh báo là `007194/D0 ↔ K2` (IoU `0,316`, sai lệch biên trung bình `69,5 px`, `truncated=1,00`) và `002443/D2 ↔ K5` (IoU `0,564`, `18,6 px`, `truncated=0,99`). Cả hai thuộc diện `REVIEW` theo tiêu chí cắt biên của plan, dù được panel CVAT xếp vào cảnh báo vận hành. Không có cảnh báo nào trong số cặp đã ghép trên xe đủ điều kiện về che khuất/cắt biên; điều này không loại trừ lỗi ở cặp chưa ghép.

Đã đối chiếu trực tiếp trên CVAT: A quét `20/20` frame, `45/77` bbox đạt và hai cảnh báo trùng bảng; C quét `10/10`, `15/21` bbox đạt. Panel còn lưu ý đầu xe có thể đảo hướng gần `180°` ở `001789/K1` và `005116/K4`, dù hai cặp đạt kiểm tra hình chiếu 2D. Đây là so sánh góc với nhãn KITTI 3D, không phải kết luận từ IoU 2D.

Hồ sơ trong `outputs/lidar-qc-results-ac/`: `review.html` hiển thị ảnh gốc và lớp bbox/cuboid bật tắt được, **không hiển thị điểm**; `review.csv` để ghi kết luận độc lập; `qc-results.csv` có toàn bộ kết quả, sai lệch biên và lý do; `priority.csv` xếp hai cảnh báo theo IoU tăng dần; `summary.json` có số đếm, SHA-256 đầu vào và commit của engine. Các trạng thái tự động không phải verdict. Precision, mismatch recall và reprojection error so với điểm 2D đánh dấu độc lập vẫn N/A. Không gộp với hồ sơ KITTI gốc seed 45 hoặc thí nghiệm lỗi tạo.

Chạy lại từ repo checker bằng [runner](../integration/lidar_qc.py), với Docker `node:lts-slim` và CVAT đúng commit nêu ở đầu tài liệu. Runner từ chối ZIP sai tập frame trước khi ghi kết quả và dùng nguyên lõi TypeScript của **Kiểm tra M44**:

```powershell
python -m integration.lidar_qc --cvat "C:/path/to/T052-M44-CVAT-3D-QC" --batch A --batch C `
  --annotations-c outputs/lidar-labeling-demo/M44-LiDAR-C-annotations-job19.zip `
  --out outputs/lidar-qc-acceptance-AC-rerun
```

### Bổ sung lô B — kết quả tổng hợp A/B/C

`M44-LiDAR-B-annotations.zip` khớp đúng 20 mã frame trong manifest, có 113 cuboid `Car` trên đủ 20 frame. Nhãn đã được nhập vào task 4/job 16 đang trống. Khi chạy lại cùng engine và calib theo frame, các dòng kết quả của A và C giữ nguyên.

| Kết quả vận hành | A | B | C | Tổng |
| --- | ---: | ---: | ---: | ---: |
| Frame có cuboid / frame đã quét | 20/20 | 20/20 | 10/10 | 50/50 |
| Cuboid `Car` người dùng gán | 103 | 113 | 50 | 266 |
| Bbox `Car` KITTI | 77 | 76 | 21 | 174 |
| Cặp công cụ ghép và có điểm | 47 | 48 | 15 | 110 |
| Đạt / cảnh báo lệch | 45/2 | 47/1 | 15/0 | 107/3 |
| Cuboid ngoài ảnh camera trái | 52 | 61 | 35 | 148 |
| Cuboid chưa xác định được xe | 4 | 4 | 0 | 8 |
| Bbox KITTI chưa có cặp xác nhận | 30 | 28 | 6 | 64 |
| IoU trung vị của các cặp đã ghép | 0,794 | 0,769 | 0,885 | — |

Cảnh báo mới là `006964/D2 ↔ K1` (IoU `0,586` thấp hơn ngưỡng vận hành `0,60`, sai lệch biên trung bình `3,9 px`). Bbox KITTI có `occluded=0`, `truncated=0`: đây là ca ưu tiên duyệt, khác với hai cảnh báo cắt biên nặng ở A. Kiểm tra trực tiếp trên CVAT cũng quét `20/20`, cho `47/76` bbox đạt và đúng cảnh báo này. Panel lưu ý thêm hướng đầu xe gần `180°` ở `004249/K2` và `007403/K5`; các lưu ý này không tính vào ba cảnh báo IoU. Chưa có verdict độc lập để gọi ca nào là lỗi thật, hiệu chỉnh ngưỡng hoặc báo precision/recall. Các trường hợp ngoài ảnh hay chưa ghép cũng không phải bằng chứng nhãn sai.

Hồ sơ cập nhật nằm ở `outputs/lidar-qc-results-abc/`. `priority.csv` giữ thứ tự IoU thấp trước như trên panel; `M44-ABC-duyet-mu.zip` chứa 50 ảnh, trang xem và mẫu verdict, không kèm bảng điểm. Hồ sơ A/C được giữ riêng. Để tái chạy cả ba lô, thêm `--batch B` vào lệnh trên và đổi thư mục `--out`.

### Ghi và đánh giá kết luận độc lập

Bản đóng gói có trình duyệt được tạo riêng tại `outputs/lidar-qc-review-abc/`, không ghi đè kết quả A/B/C trước đó. Giải nén `M44-ABC-duyet-mu.zip` rồi mở `review.html`. Chọn frame và ca, bật/tắt bbox và cuboid nếu cần, nhập người duyệt, verdict và lý do rồi bấm **Lưu kết luận**. Nếu ghép nhầm xe hoặc không xác định được cặp, ghi `chưa đủ căn cứ`; `lệch rõ` chỉ dùng khi đã xác định cùng xe và có bằng chứng không khớp. Trang không hiển thị điểm hoặc cảnh báo của máy. Bản nháp giữ trong trình duyệt; **Tải CSV kết luận** để lưu riêng hoặc bàn giao. Có thể tải khi mới duyệt một phần.

Đối chiếu CSV đã tải với bảng điểm của **đúng lần chạy**:

```powershell
python -m integration.lidar_review_eval `
  --scores outputs/lidar-qc-review-abc/qc-results.csv `
  --review M44-review-verdicts.csv `
  --out outputs/lidar-qc-review-abc/evaluation.json
```

Có thể lặp `--review` để tổng hợp nhiều tệp. Nếu hai verdict cho cùng ca khác nhau, dùng bản đã phân xử trước khi chạy lại. Báo cáo cho biết độ phủ và số đếm trên các cặp đã xác nhận, không đưa ca chưa ghép hoặc `chưa đủ căn cứ` vào mẫu số precision/recall. Chỉ xuất các tỷ lệ cho nhóm khi mọi cặp có điểm trong nhóm đã được duyệt và mẫu số tương ứng khác 0. Đánh giá dùng quy tắc vận hành hiện có của CVAT, không hiệu chỉnh ngưỡng trên kết quả này.

### Duyệt mù ngay trong job CVAT

[Bản vá duyệt mù](../integration/cvat-v2.74.1-m44-blind-review.patch) thêm nút **Duyệt mù M44** trong thanh công cụ job 3D. Nút mở ảnh context trái và lớp phủ của ca; không hiển thị điểm hoặc sửa annotation. Kết luận lưu vào cơ sở dữ liệu CVAT theo tài khoản đang đăng nhập; đóng rồi mở lại vẫn thấy bản đã lưu. Mỗi người chỉ đọc, sửa và xuất CSV verdict của chính mình. CSV dùng cùng mã ca và cột với bộ duyệt ngoại tuyến; không tự hợp nhất những kết luận trái nhau.

Người chuẩn bị chạy checker để tạo `cvat-review-A.json`, `cvat-review-B.json`, `cvat-review-C.json`, rồi nạp đúng gói một lần cho từng job. Sau đó người duyệt đăng nhập CVAT và mở job; không cần nhận ZIP KITTI, HTML hoặc nhập JSON. API chỉ nhận frame thuộc job và loại bỏ các trường ngoài schema để không mang điểm QC vào gói duyệt. Gói đã nạp là ảnh chụp hình học của lần QC, không cập nhật theo annotation sống và không được ghi đè bằng gói khác. Bộ A/B/C hiện tại giữ cùng mã ca với hồ sơ đã giao.

Áp patch vào CVAT checkout đúng commit `51c9bb3f2936871424f0f24bafeafe4a983afdc5`, sau khi áp bản vá Task QC ở đầu tài liệu. Chạy các lệnh sau từ checkout CVAT, thay `$checker` bằng đường dẫn repo checker:

```powershell
git apply --check "$checker/integration/cvat-v2.74.1-m44-blind-review.patch"
git apply "$checker/integration/cvat-v2.74.1-m44-blind-review.patch"
docker build -f Dockerfile.ui -t cvat/ui:m44-native-review-local .
docker build -f "$checker/integration/Dockerfile.cvat-m44-review-server" -t cvat/server:m44-native-review-local .
docker compose -f docker-compose.yml -f "$checker/integration/cvat-m44-review.override.yml" up -d cvat_server cvat_ui
```

Dùng stack thử trước. Backend chạy migration `0108_m44_review` khi khởi động; migration chỉ thêm bảng gói duyệt và verdict. Không cần đổi worker xử lý annotation. Sau khi người duyệt tải CSV, dùng lệnh đánh giá ở mục trước với bảng điểm của cùng lần QC.

**Đã nghiệm thu trên stack `localhost:18080`.** Nạp A (job 15, 133 ca), B (job 16, 141 ca) và C (job 19, 56 ca); JSON annotation trước/sau giống nhau. Trên job QA riêng, đã xem đúng ảnh/lớp phủ, lưu, mở lại và xuất CSV từ CVAT. Bộ đánh giá hiện tại đọc được CSV này. API từ chối gói sai job, ca không thuộc gói, phiên bản gói không khớp và yêu cầu chưa đăng nhập. Không ghi verdict thử vào A/B/C. UI demo được đóng gói không minify do giới hạn máy; không thay image, dữ liệu hay cấu hình CVAT chính ở cổng `8080`.

### Nhận kết luận bbox chưa ghép

CSV nhận về có 64 dòng duy nhất theo `(frame_id, object_id)`, khớp đúng 64 bbox KITTI chưa có cuboid tương ứng trong dữ liệu QC A/B/C. CSV không có `case_id`/mã cuboid. Bản nguồn được giữ nguyên; bản chuẩn hóa nối mã ca từ bảng điểm, lưu lý do gốc và dùng thông tin người duyệt do chủ dự án xác nhận (cột nguồn để trống).

| Verdict trong CSV nguồn | A | B | C | Tổng |
| --- | ---: | ---: | ---: | ---: |
| `Khớp` | 18 | 22 | 4 | 44 |
| `Chưa đủ căn cứ` | 12 | 6 | 2 | 20 |

`Khớp` là từ dùng trong bảng duyệt **bbox-only**, không phải xác nhận cặp bbox/cuboid. Trong 44 dòng đó có 23 bbox KITTI `occluded=0`, `truncated=0` (A: 12, B: 10, C: 1), nên ưu tiên kiểm tra vì sao công cụ chưa ghép; chưa kết luận thiếu cuboid hay ghép sai. Bộ đánh giá xác nhận đã duyệt 64 ca không có điểm và còn 110/110 cặp có điểm chưa có verdict, nên precision/recall đều N/A.

Để duyệt tiếp, dùng `outputs/lidar-qc-review-paired-abc/M44-ABC-duyet-110-cap.zip`: 110 cặp trên 48 frame, không kèm điểm và giữ mã ca của `outputs/lidar-qc-review-abc/qc-results.csv`. Không cần duyệt lại 64 bbox. Phân biệt bộ này với gói đầy đủ 330 ca và giữ cả báo cáo bbox-only ngoài Git.

### Đối soát 23 bbox nhìn rõ nhưng chưa ghép

[Lệnh đối soát](../integration/lidar_match_audit.py) kiểm tra repo CVAT đúng commit ghim và mã băm ZIP annotation, rồi xác minh toàn bộ dòng QC tái lập trùng bảng chuẩn trước khi xuất bằng chứng. Công cụ dùng trực tiếp phép đo `metric` của M44, không tự đặt ngưỡng khác: chỉ xét cuboid có hình chiếu hữu hiệu trong ảnh, đo tâm 3D và IoU với bbox đích, rồi đối chiếu kết quả ghép của cuboid trong lần chạy gốc.

```powershell
python -m integration.lidar_match_audit --cvat "C:/path/to/T052-M44-CVAT-3D-QC" `
  --batch A --batch B --batch C --annotations-c outputs/lidar-labeling-demo/M44-LiDAR-C-annotations-job19.zip `
  --run outputs/lidar-qc-review-abc `
  --review outputs/lidar-qc-review-abc/hien-unpaired-review/review-hien-unpaired-normalized.csv `
  --out outputs/lidar-qc-review-abc/hien-match-audit
```

`--out` phải là thư mục mới; dùng `--node "C:/path/to/node.exe"` nếu chạy bằng Node hỗ trợ nạp TypeScript thay vì Docker. Đầu ra gồm `unpaired-audit.csv` (một dòng mỗi bbox), `candidate-evidence.csv` (một dòng mỗi cuboid có IoU dương hoặc đạt điều kiện khoảng cách tâm 3D), `images/` (xanh lá: bbox KITTI, xanh lam: hình bao cuboid đạt điều kiện 3D, cam: hình bao chỉ chồng trên ảnh) và `summary.json`. Không đưa các điểm đối soát vào gói duyệt mù.

Kết quả trên 23 bbox / 16 frame: **21 không có cuboid nào chồng trên ảnh hoặc đạt điều kiện ghép 3D** (A: 11, B: 9, C: 1); **2 chỉ chồng nhẹ với hình chiếu của cuboid đang ghép với bbox khác** (`001708/K4` với `D1 → K1`, IoU 0,029; `004249/K6` với `D6 → K4`, IoU 0,018). Không ca nào có cuboid đủ điều kiện khoảng cách tâm 3D. Kết quả giải thích vì sao M44 không ghép với dữ liệu đã nộp, không xác nhận rằng xe có đủ điểm LiDAR để gán hay rằng nhãn bị thiếu. Khi mở lại point cloud, chỉ bổ sung cuboid nếu xác định được xe trên LiDAR; giữ nguyên 110 cặp đang duyệt.

### Đối chiếu thêm với điểm Velodyne gốc

Sau bước đối soát trên, có thể dùng lại danh sách ca đã xuất, không cần chạy CVAT lần nữa:

```powershell
python -m integration.lidar_point_evidence --audit outputs/lidar-qc-review-abc/hien-match-audit/unpaired-audit.csv `
  --dataset "../6. Dataset/KITTI/object" --out outputs/lidar-point-evidence-abc
```

[Công cụ](../integration/lidar_point_evidence.py) đọc scan theo frame trong `data_object_velodyne.zip`, chuyển điểm sang hệ camera bằng `Tr_velo_to_cam` rồi `R0_rect`, và chiếu bằng `P2`. Dùng ảnh, nhãn và calibration KITTI Object của cùng bộ. Trong `point-evidence.csv`, ba số đếm lần lượt là điểm chiếu vào bbox 2D trên ảnh trái, điểm nằm trong cuboid **KITTI gốc** (kể cả ngoài bbox 2D), và điểm thỏa cả hai. Ảnh theo mã ca vẽ bbox xanh lá, điểm trong cuboid xanh lam và điểm chỉ trong bbox màu cam.

Đã xuất đủ 23 ca / 16 frame: mỗi cuboid KITTI chứa từ 1 đến 344 điểm. Ví dụ `006577/K4` chỉ có 1 điểm; `000486/K2` có 344 điểm trong cuboid nhưng chỉ 341 điểm cũng nằm trong bbox. Điểm nằm trong một thể tích không nhất thiết thuộc về xe. Không dùng số điểm làm ngưỡng gán nhãn, không thay đổi verdict và không gửi các ảnh này trong gói duyệt mù 110 cặp.

## Việc còn mở

- Đã thử job 3D có ảnh context với panel **Kiểm tra M44**. Chưa nghiệm thu đường xử lý ảnh context của nút **M44 · QC KITTI Object** ở trang Task. UI của stack **thử** cổng `18080` đã build lại cho demo sáu ca; CVAT chính cổng `8080` không đổi và patch chưa được push vào repo CVAT của nhóm.
- Chế độ mới đọc cặp KITTI gốc, **không** tự suy ra liên kết giữa bbox 2D và cuboid đang được chỉnh trong hai task CVAT độc lập. Nếu cần QC các annotation CVAT đã sửa, bổ sung nguồn snapshot và khóa liên kết đã xác nhận, thay vì ghép theo IoU.
- Kết quả chế độ mới hiện tính trong phiên trình duyệt, chưa lưu thành workflow phê duyệt trên server. Chức năng live 3D của thành viên nhóm và đánh giá seed 45 là hai luồng riêng.
