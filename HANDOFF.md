# Bàn giao dự án M44 — KITTI 2D–3D Consistency Checker

**Chốt trạng thái:** cập nhật 09/12/2026. Tài liệu này phản ánh repository và `outputs/` trong workspace hiện tại, cùng các quyết định đã ghi ở [README](README.md), [kế hoạch](docs/plan.md) và [biên bản lô seed 45](docs/batch-45-review.md). Phân biệt rõ **nhãn KITTI gốc**, **prototype CVAT**, **lỗi nhân tạo**, **kết luận người duyệt** và **trạng thái checker**. Không dùng tài liệu này để suy ra rằng độ đúng 3D ngoài đời đã được chứng minh.

## 1. Project Overview

- **Bài toán:** kiểm tra độ nhất quán giữa bbox 2D và cuboid 3D của cùng một xe `Car` trong KITTI Object, bằng cách chiếu cuboid lên ảnh camera màu trái và đo sự trùng khớp. Mục tiêu vận hành là ưu tiên cặp nhãn đáng nghi để người duyệt xem trên ảnh, không tự động tuyên bố nhãn KITTI đúng/sai chỉ từ IoU.
- **Giai đoạn 1 đang ưu tiên:** pilot Python trên từng frame KITTI Object, từ ba tệp cùng mã frame: `training/image_2/<frame>.png`, `training/label_2/<frame>.txt`, `training/calib/<frame>.txt`. Kết quả mong muốn: ảnh overlay, trang duyệt ngoại tuyến, CSV theo xe (`frame_id`, `object_id`, `iou`, `mean_edge_error_px`, `status`, `reason`), bằng chứng kiểm thử phép chiếu và báo cáo có phân biệt ảnh gốc với lỗi tạo.
- **Giai đoạn 2 theo [kế hoạch](docs/plan.md):** dùng KITTI Tracking với `(sequence_id, frame_id, track_id)` để tìm đoạn lệch đột ngột hoặc kéo dài của cùng xe. **Chưa triển khai.** Mã frame của KITTI Object không phải thứ tự thời gian.
- **Đích cuối dự án, chưa hoàn thành:** bộ mẫu có bằng chứng và kết luận duyệt, checker chạy lại được trên Object/Tracking, HTML ngoại tuyến hai chế độ (một ảnh và theo track), báo cáo thực nghiệm trên ảnh gốc và lỗi tạo. Prototype CVAT trong `examples/cvat/` chỉ là hiện vật cũ, không phải sản phẩm cuối.
- **Stack hiện tại:** Python, NumPy, OpenCV, thư viện chuẩn (`argparse`, `csv`, `json`, `zipfile`, `unittest`); HTML/CSS/JavaScript tĩnh cho trang duyệt. CPU, ngoại tuyến; **không có mô hình học máy, huấn luyện, checkpoint, PyTorch hay CUDA trong checker hiện tại**. LiDAR chưa được dùng để nghiệm thu chiều sâu/kích thước.

## 2. Repository Structure

| Đường dẫn | Vai trò |
| --- | --- |
| [README.md](README.md) | Hướng dẫn chạy, quy ước hình học, bằng chứng frame `000008` và trạng thái nghiệm thu. |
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

**Dữ liệu đầu vào:** thư mục sibling `../6. Dataset/KITTI/` hiện có `data_object_image_2.zip`, `data_object_label_2.zip`, `data_object_calib.zip`, `devkit_object.zip`, và `data_object_velodyne.zip`. Ba ZIP đầu được checker dùng; devkit dùng để đối chiếu công thức; Velodyne hiện **chưa được dùng**. Dữ liệu lớn nằm ngoài Git. Tệp `.crdownload` từng thấy là tải dở, không phải nguồn đầu vào.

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
| **DONE** | Đọc dữ liệu, parser, phép chiếu, IoU, overlay, CSV, HTML duyệt, tạo mẫu/lỗi và lệnh đánh giá | Code trong `kitti_checker/`; 7 kiểm thử chạy lại ngày 09/12/2026 đều đạt. |
| **DONE** | Kiểm chứng phép chiếu frame `000008` | Ca tính tay `(1,0,10)→(60,50)` px; 48/48 đỉnh so với bản chuyển công thức devkit, sai khác tối đa `1,17×10⁻¹³ px`. Không phải chạy MATLAB gốc hay đối chiếu đỉnh 2D độc lập. |
| **DONE** | Duyệt pilot và lô nhỏ, chạy pipeline đánh giá | Pilot 6 xe; lô 8 frame/36 xe có CSV duyệt đủ, `outputs/batch/report.json` sinh thành công. |
| **DONE** | Nhập lô seed 45, áp dụng đính chính và đánh giá kỹ thuật | 24 frame/92 xe đối chiếu đủ; bản cuối có 43 `khớp`, 49 `chưa đủ căn cứ`, 0 `lệch rõ`; 7 kiểm thử đạt, `outputs/batch-45/report.json` sinh; 473 biến thể. |
| **IN PROGRESS** | Thu thập lô seed 46 và nghiệm thu hiệu quả phát hiện lệch thật | Đã tạo 24 frame/69 xe không trùng lô trước, chưa duyệt. Seed 44/45 không có lệch 2D–3D được xác nhận; chưa chọn ngưỡng và chưa tính precision/recall có ý nghĩa. |
| **TODO** | Mở rộng mẫu và đánh giá trên ca lệch thật | Lấy mẫu mới độc lập điểm, duyệt, hiệu chỉnh F1 trên tập riêng rồi đánh giá holdout; nếu vẫn không có mismatch, giữ N/A. |
| **TODO** | Giai đoạn 2 KITTI Tracking, HTML cuối, kiểm tra 3D bằng LiDAR | Chưa có code hay kết quả kiểm chứng; xem `docs/plan.md`. |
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

1. **Ngay:** đọc tài liệu này, [README](README.md), [plan](docs/plan.md), [biên bản seed 45](docs/batch-45-review.md), các manifest/báo cáo ở `outputs/batch/` và `outputs/batch-45/`. **Giữ đính chính `002230/K4,K9`**, không dùng hai verdict `Nhãn sai` trong CSV nguồn làm mismatch. Kiểm tra workspace còn `../6. Dataset/KITTI/` và `outputs/`; nếu chuyển máy, phục hồi `outputs/` từ bản sao trước khi chạy lại vì Git không chứa hồ sơ duyệt. Không lấy mẫu lại đè lên lô cũ.
2. **Sau đó:** duyệt 69 xe của seed 46 trên ảnh gốc **trước khi xem IoU**. Giữ cả `khớp`, `lệch rõ`, `chưa đủ căn cứ`; nếu không thấy ca lệch thật thì báo N/A và không ép nhãn. Cân nhắc người thứ hai phân xử ca mơ hồ, ghi danh tính/mã reviewer có thể truy vết. Chỉ chạy `evaluate --batch outputs/batch-46` khi đủ CSV theo frame.
3. **Xác minh:** khi tập hiệu chỉnh có ít nhất một `lệch rõ` 2D–3D **đủ điều kiện tự động** và ca `khớp` đủ điều kiện, kiểm tra cách chọn ngưỡng F1, khóa ngưỡng, đánh giá trên frame holdout có ca lệch xác nhận, kiểm lại ví dụ báo nhầm/bỏ sót và ảnh gốc. Báo riêng lỗi tạo theo loại/mức với số `FLAG`, `REVIEW`, thay đổi IoU; không trộn vào recall thật. Kiểm tra lại quy tắc `review_rate`/N/A khi thiếu ngưỡng trước khi trình bày báo cáo.
4. **Tiêu chí kết thúc Giai đoạn 1:** có nguồn và hồ sơ duyệt cho mẫu, phép chiếu đã kiểm chứng, overlay/CSV chạy lại được, ngưỡng và precision/recall trên lỗi thật **nếu có đủ mẫu dương**; nếu không, ghi N/A trung thực, quy mô mẫu và giới hạn. Chỉ sau khi chốt phạm vi nghiệm thu này mới triển khai Tracking 2.1–2.4. Đích cuối HTML hai chế độ và kết luận 3D thật vẫn là hạng mục riêng.

## 10. Instructions for the New Session

- **Biết trước khi đọc code:** KITTI Object và KITTI Tracking là hai bộ khác nhau; `object_id` của Object là số dòng nhãn, không phải track ID. Hệ camera KITTI dùng tọa độ và quy ước cuboid nêu trên; phép chiếu `P2` là core chung dự kiến. Bản devkit tham chiếu hiện là port scalar, không phải MATLAB chạy trực tiếp.
- **Không tự ý đổi:** verdict/lý do người duyệt; frame split/seed đã dùng; bbox gốc khi tạo lỗi; định nghĩa `REVIEW` cho che/cắt biên; ngưỡng bằng N/A khi thiếu lệch thật; phân biệt CVAT với KITTI. Muốn thay đổi phương pháp/tiêu chí, ghi rõ giả thuyết, kiểm thử và sửa tài liệu trước khi coi kết quả cũ còn so sánh được.
- **Không làm lại vô ích:** không giải nén toàn bộ ZIP ảnh; không gán `K31` cho một xe khác; không tự động điền nhãn `lệch rõ` từ IoU thấp; không dùng góc bbox làm điểm tham chiếu tám đỉnh; không tính lại lô `seed=44` như dữ liệu mới; không coi 242 lỗi tạo là 242 nhãn sai thật.
- **Xác minh trực tiếp:** chạy `git status --short --branch`, kiểm tra commit/tag và tệp `outputs/`; chạy 7 test và `verify` nếu môi trường thay đổi; đọc `report.json`/`originals.csv`/`variants.csv` trước khi trích số; kiểm tra các CSV duyệt đủ dòng và `reviewer` nếu dùng cho báo cáo chính thức. `evaluate` không đọc CSV gộp; nếu quyết định duyệt đổi, sửa file theo frame rồi chạy lại.
- **Yêu cầu báo cáo ngoài repo:** từng có yêu cầu cập nhật `nhat-ky-tuan/tuan-04.md` ở repository riêng `AI20K-Build-Phase-Cohort-5/A-052`, nhưng lượt thực hiện bị người dùng ngắt và **chưa ghi/push cập nhật**. Không khẳng định nhật ký nhóm đã được sửa; xử lý như nhiệm vụ riêng nếu người dùng yêu cầu tiếp.

**Điểm dừng thực tế:** pipeline và hồ sơ duyệt pilot, seed 44, seed 45 đã chạy được; đang thiếu ca lệch 2D–3D được xác nhận, đặc biệt ca đủ điều kiện để hiệu chỉnh và ca ở holdout để định lượng khả năng phát hiện. Hai verdict `Nhãn sai` của seed 45 **đã được người dùng đính chính và xử lý**, không còn là blocker. Giữ các kết quả hiện tại làm baseline có giới hạn, không mô tả là Giai đoạn 1 đã nghiệm thu đầy đủ.
