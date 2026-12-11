# KITTI 2D–3D Consistency Checker

## Final checkpoint self-review — 12 December 2026

The bounded M44 Demo/Pilot integration has been merged into `main`; 118/118 tests and the 9,112-sample independent audit passed on the local merge. The [self-review](docs/final_checkpoint_review.md) distinguishes this release from Research Evaluation Complete: natural verdicts, physical-point correspondences, operating threshold approval and CVAT-scale evidence remain outstanding. The historical release-candidate paragraph below describes the pre-merge state.

## Demo/Pilot release candidate — 12 December 2026

The isolated [CVAT QA acceptance gate](docs/cvat_acceptance_report.md) now passes, including restored-clone API/UI reload and a real KITTI non-empty source-annotation immutability check. The [Demo/Pilot release notes](docs/release_notes_demo_pilot.md) define the supported scope; `main` has not been merged or pushed. [Scale evidence](docs/cvat_scale_test_report.md) is offline-only and partial. Natural mismatch and independent reprojection metrics are still N/A, and the deployment threshold remains null. Do not interpret this as production or research completion.

## Completion work — 11 December 2026

The execution [plan](docs/m44_completion_execution_plan.md), [CVAT acceptance report](docs/cvat_acceptance_report.md), [natural-review handoff](docs/natural_mismatch_review_protocol.md), [independent-point guideline](docs/reprojection_annotation_guideline.md), and [threshold protocol](docs/threshold_selection_protocol.md) record this checkpoint. As of **11 December**, 118/118 tests and the 9,112-sample audit passed; a non-empty CVAT QA task and restored-clone API checks passed, but clone UI reload was still unverified. The 12 December update above supersedes that UI status. Natural/reprojection metrics remained N/A and no deployment threshold was approved.

## Integration audit history — 11/12/2026

[Independent release report](docs/final_integration_report.md): AI 1 is merged into
`integration/m44-final-validation`; AI 2 remains uncommitted and has seven new contract-test
failures. The reviewed dataset passes all 9,112 replay/integrity checks, but native full-vertex
CVAT integration and QC-result persistence are not accepted. **Do not merge main or deploy the
validation-selected .99 threshold** (15/15 eligible clean test anchors falsely flagged).
Natural recall and independent reprojection remain N/A. Historical results below are preserved.
See [machine-readable results](outputs/evaluation/final_integration.json) and
[comparison](outputs/evaluation/final_comparison.csv) for counts, formulas and gate status.
This paragraph records the first audit, before AI 2's committed remediation; see the
[remediation handoff](docs/ai2_remediation_report.md) for the later state.

## M44 checker evaluation pilot (11 December 2026)

See the [reproduced baseline-to-pilot report](docs/final_report.md) and
[evaluation protocol](docs/evaluation_protocol.md). The exact-vertex AI 1 adapter, all-sample
viewer, validation-only threshold selection and independent-point evaluator are implemented.
The F1-selected threshold has excessive clean false positives and is **not deployed**.
Natural recall and empirical reprojection remain N/A pending independent evidence;
The original pilot evaluation preceded the later native CVAT remediation; its open items
are historical, not a statement of the current implementation.

## Real-KITTI synthetic LiDAR cuboid error dataset

The separate [generation and handoff guide](docs/synthetic_kitti_dataset.md) documents the 40-frame KITTI Object pilot, deterministic generator, validator, per-sample preview/replay CLI, and exact-vertex `m44.synthetic.kitti.v1` schema. This work does not modify the checker or its thresholds. Generated data stays under ignored `outputs/synthetic_kitti_v1_reviewed/`.

Công cụ rà soát độ nhất quán giữa hộp 2D và cuboid 3D đã ghép cặp của xe **Car** trong KITTI Object. Mục tiêu là xếp ưu tiên các cặp có khả năng lệch để người duyệt kiểm tra nhanh trên ảnh.

## Bản demo CVAT và công việc đã thực hiện

- **Bản thử trên KITTI thật:** [quy trình tạo lỗi và demo CVAT](docs/cvat-real-kitti-injection.md) dùng ảnh, nhãn và calibration gốc `000008/K6`; chỉ tiêm lỗi vào **bản sao nhãn**, không đổi dữ liệu nguồn. Đã chạy trên [Task CVAT thử #11](http://127.0.0.1:18080/tasks/11). [Báo cáo kết quả và hash nguồn](examples/cvat-real-kitti-injection/report.json) nằm trong Git; trang visualization và ZIP có ảnh thật chỉ nằm cục bộ trong `outputs/cvat-kitti-real-injection-v1/`.
- **Kết quả trên ảnh thật với lỗi tạo có đáp án:** baseline không QC phát hiện 0/6; pilot IoU `< 0,85` phát hiện 5/6 (**mismatch recall 83,3% trên lỗi tiêm**). Quay yaw 180° là ca bỏ sót. Sai số chiếu tám đỉnh so với nhãn sạch là 42,0 px trước và 0 px sau khi **khôi phục oracle**, không phải công cụ tự sửa nhãn.
- **Demo và bàn giao:** [hướng dẫn CVAT](docs/cvat-demo.md), [tổng kết phần việc](docs/implementation-summary.md). Bộ [visualization tự chứa](examples/cvat-demo/index.html) vẫn có sẵn để xem không cần dataset, nhưng dùng ảnh vẽ và được phân biệt với phép thử KITTI thật.
- **Giới hạn:** lỗi tiêm trên ảnh thật không phải mismatch tự nhiên đã được xác nhận. Mismatch recall và reprojection error độc lập trên lỗi thật vẫn `N/A` khi chưa có kết luận độc lập/điểm ảnh tham chiếu tương ứng. Bộ demo không yêu cầu hoàn tất vòng duyệt LiDAR/Tracking.

**Đích sản phẩm:** tích hợp vào mã nguồn CVAT để người dùng chạy QC cho một lô frame và duyệt các cặp cần xem lại ngay trên task. Chọn một cảnh báo để mở đúng frame, xem bbox 2D gốc cùng khung dây cuboid chiếu; QC không tự ghi đè annotation. Xem [hướng dẫn demo CVAT](docs/cvat-demo.md) hoặc [bản vá và hướng dẫn build](docs/cvat-integration.md) cho repo CVAT Community v2.74.1 của T052. Gói ZIP/XML xuất từ checker chỉ là demo cũ.

**Tái sinh fixture:** sau khi cài [requirements](requirements.txt), chạy `python -m integration.cvat_kitti_injection_demo --dataset "C:/path/to/KITTI/object" --out outputs/cvat-kitti-real-injection-v1` cho ảnh KITTI thật. Bộ ảnh vẽ tự chứa trong [examples/cvat-demo/](examples/cvat-demo/) có thể tái sinh bằng `python -m integration.cvat_demo_fixture --out outputs/cvat-synthetic-v2`.

**Bàn giao hiện tại:** Task QC 2D và duyệt mù trong job 3D đã nghiệm thu trên stack thử. Lô LiDAR A/B/C có 50 frame, 330 ca duyệt, 110 cặp có điểm và 3 cảnh báo vận hành. Đã duyệt 64 bbox chưa ghép; verdict cho 110 cặp có điểm còn thiếu nên precision/recall vẫn N/A. Xem [HANDOFF](HANDOFF.md#tiếp-tục-ở-session-mới) để mở demo, tìm đúng hồ sơ hoặc nạp CSV kết luận.

**Giai đoạn 2:** [pilot Tracking](docs/tracking-pilot.md) đã nhận đủ 6/6 verdict `khớp`; chưa có lỗi thật đã xác nhận, precision/recall N/A. Đã chạy riêng phép thử lỗi dịch trên bốn đoạn đủ điều kiện và chuẩn bị lô 12 đoạn để hiệu chỉnh và đánh giá trên các sequence mới.

## Phạm vi checker hiện tại

- Chạy ngoại tuyến trên CPU bằng Python, NumPy và OpenCV; không cần huấn luyện mô hình.
- Dùng `label_2` làm nguồn cặp tham chiếu và ma trận `P2` để chiếu cuboid trong hệ camera lên ảnh trái.
- Tính IoU và sai lệch trung bình bốn biên theo pixel; gán `FLAG`, `PASS` hoặc `REVIEW` kèm lý do.
- Hiệu chỉnh ngưỡng trên tập riêng, sau đó đánh giá trên ảnh gốc và lỗi tạo có kiểm soát.

## Cấu trúc repository

| Thư mục | Nội dung |
| --- | --- |
| [`kitti_checker/`](kitti_checker/) | CLI Python và các mô-đun đọc KITTI, chiếu cuboid, chấm điểm và đánh giá. |
| [`tests/`](tests/) | Kiểm thử tự động, không cần tải dữ liệu KITTI. |
| [`docs/`](docs/) | Kế hoạch và tiêu chí nghiệm thu dự án. |
| [`integration/`](integration/) | Hai bản vá CVAT, chạy lại QC LiDAR, trang duyệt và bộ đọc CSV verdict. |
| [`examples/cvat/`](examples/cvat/) | Prototype HTML và hiện vật đối chiếu CVAT cũ, tách riêng khỏi checker Python. |

Dữ liệu KITTI đặt ngoài repository. `outputs/` do CLI tạo khi chạy, chứa ảnh, kết quả và hồ sơ duyệt cục bộ; Git không theo dõi thư mục này.

## Giai đoạn 1 — KITTI Object

Thực hiện theo [kế hoạch](docs/plan.md), chỉ dùng dữ liệu `training` có nhãn của camera màu trái. Chạy các lệnh dưới đây tại thư mục repo với Python 3.12 (phiên bản đã kiểm tra).

Xem [bằng chứng trên frame `000008`](#bằng-chứng-trên-frame-000008) để biết checker đã xác minh được gì trên **nhãn KITTI gốc**, và phần nào vẫn cần người duyệt.

### Bước 1 — Chuẩn bị dữ liệu

```powershell
python -m pip install -r requirements.txt
python -m kitti_checker --dataset "../6. Dataset/KITTI" inspect --frame 000008
```

`--dataset` mặc định trỏ tới `../6. Dataset/KITTI`; khi dữ liệu được tách theo bộ, lệnh Object dùng thư mục con `object/`. Đặt tùy chọn này trước tên lệnh. Mã frame có đúng sáu chữ số, kể cả số 0 ở đầu. Cung cấp thư mục chứa `training/` đã giải nén hoặc các ZIP gốc sau (có thể trộn hai cách; tệp đã giải nén được ưu tiên):

| Thành phần | Đường dẫn cho frame `000008` | ZIP gốc |
| --- | --- | --- |
| Ảnh trái | `training/image_2/000008.png` | `data_object_image_2.zip` |
| Cặp nhãn 2D–3D | `training/label_2/000008.txt` | `data_object_label_2.zip` |
| Hiệu chuẩn camera | `training/calib/000008.txt` | `data_object_calib.zip` |

Checker đọc đúng entry cần dùng, không giải nén cả ZIP ảnh (~12,6 GB), không sửa ZIP và không dùng tệp `.crdownload`. `inspect` xác nhận có đủ ba tệp, giải mã ảnh và in đường dẫn nguồn. Kết quả chạy thực tế từ ba ZIP: frame `000008`, ảnh **1242 × 375 px**.

**Mã thoát** là số chương trình trả cho PowerShell sau khi chạy, không phải mã frame hay điểm của xe. `0` nghĩa là lệnh chạy thành công. Nếu mã frame không đủ sáu chữ số, thiếu tệp đầu vào hoặc ảnh PNG không đọc được, checker in nguyên nhân sau `error:` và trả mã `2`. Xem mã bằng `$LASTEXITCODE` ngay sau lệnh:

```powershell
python -m kitti_checker inspect --frame 000008
$LASTEXITCODE  # 0 nếu đọc thành công

python -m kitti_checker inspect --frame 8
# error: Frame ID must have exactly six digits (e.g. 000008)
$LASTEXITCODE  # 2 vì phải nhập 000008, không phải 8
```

Ví dụ, `check` có thể chạy thành công (mã thoát `0`) nhưng vẫn ghi `REVIEW` cho một hay nhiều xe. `REVIEW` là kết quả kiểm tra nhãn, không phải lỗi chạy lệnh.

### Bước 2 — Đọc cặp nhãn 2D–3D

Lệnh `inspect` ở trên cũng đọc `P2` và liệt kê từng xe. Checker chỉ lấy dòng có lớp `Car`, bỏ qua `DontCare` và các lớp còn lại. `object_id` là **số dòng gốc bắt đầu từ 1**, không phải thứ tự sau lọc. Mã vẽ trên ảnh `K5` tương ứng `object_id=5`; khóa nhận dạng đầy đủ là `(frame_id, object_id)`.

| Trường | Ý nghĩa |
| --- | --- |
| `bbox_2d` | `[left, top, right, bottom]` trên ảnh gốc, pixel |
| `dimensions` | `[height, width, length]`, mét |
| `location` | `[x, y, z]` của tâm mặt đáy cuboid trong hệ camera, mét |
| `rotation_y` | Góc quay quanh trục Y của camera, radian; không dùng `alpha` để quay |
| `occluded`, `truncated` | Dùng để xét điều kiện chấm; `0` nghĩa là không che khuất/không cắt biên |

Ảnh `000008` có sáu xe ở dòng 1–6 và bốn dòng `DontCare`. K5, K6 là hai xe duy nhất có cả hai trường chất lượng bằng 0. Calibration phải có đúng một dòng `P2:` với 12 số hữu hạn, đọc thành ma trận `3 × 4` theo hàng; không áp dụng thêm biến đổi LiDAR/rectification lên nhãn trong hệ camera.

### Bước 3 — Dựng cuboid và kiểm chứng phép chiếu

```powershell
python -m kitti_checker verify --frame 000008
python -m kitti_checker review --frame 000008
```

1. Dựng tám đỉnh cục bộ với `x = ±length/2`, `y ∈ {0, −height}`, `z = ±width/2`. Quay quanh Y theo `rotation_y`, rồi cộng `location`. Mặt `y=0` là mặt đáy.
2. Với mỗi đỉnh `(X,Y,Z)`, tính `q = P2 · [X,Y,Z,1]ᵀ`, lấy pixel `(q₁/q₃, q₂/q₃)`. Nối đúng 12 cạnh; lấy min/max theo trục ảnh làm hộp bao. Không làm tròn khi tính metric.
3. Không chiếu cuboid có kích thước không dương, hình học không hữu hạn, đỉnh `Z ≤ 0,01 m` hoặc mẫu số chiếu không dương. Những trường hợp đó được ghi lý do và không có điểm.

`verify` kiểm tra điểm `(1,0,10) → (60,50)` với camera giả lập, rồi ghi `outputs/000008/projection_verification.csv`: pixel của checker, pixel tham chiếu và khoảng cách Euclid cho từng đỉnh. Tham chiếu là bản chuyển công thức độc lập từ `matlab/computeBox3D.m` và `matlab/projectToImage.m` trong `devkit_object.zip`; chưa chạy MATLAB/Octave trực tiếp. Đã đối chiếu **48/48 đỉnh**, sai khác lớn nhất **1,17 × 10⁻¹³ px** (ngưỡng kiểm tra `10⁻⁹ px`). Devkit có điều kiện vẽ riêng nếu đỉnh dưới `0,1 m`.

`review` xuất `outputs/000008/review/index.html`. Mở tệp này ngoại tuyến, bật/tắt độc lập bbox, khung dây hoặc mã xe; trang không chứa điểm và mặc định chỉ hiện ảnh gốc. Các PNG lớp nằm cạnh trang, nên giữ nguyên cả thư mục khi chia sẻ. `--out` đổi thư mục gốc xuất kết quả; chạy lại không ghi đè `review.csv` đã điền.

### Bước 4 — So sánh hình chiếu với nhãn gốc

Chỉ mở kết quả dưới đây **sau** khi đã ghi kết luận duyệt ảnh gốc:

```powershell
python -m kitti_checker check --frame 000008
```

- `outputs/000008/overlay.png`: bbox nhãn **xanh lá**, khung dây **xanh lam**, hộp bao chiếu **cam**. Nếu hai đường trùng nhau, nét cam mảnh có thể nằm giữa viền xanh lá. Tra mã `K<n>` trong bảng kèm ảnh.
- `outputs/000008/scores.csv`: một dòng mỗi xe, gồm mã frame và dòng nhãn, IoU, điểm nhất quán, bốn sai lệch biên và trung bình, trạng thái và lý do.

Trước khi đo, cắt cả hai hộp vào `[0, width−1] × [0, height−1]` theo cùng quy ước tọa độ pixel liên tục. IoU là diện tích giao/hợp, không cộng 1 vào độ dài; đã kiểm tra hộp trùng cho `1`, hộp rời/tiếp xúc cho `0`. `consistency_score = iou`. `mean_edge_error_px` là trung bình bốn độ lệch tuyệt đối theo thứ tự trái, trên, phải, dưới. `reprojection_error_px` là `N/A` vì không có điểm 2D được đánh dấu độc lập cho từng đỉnh; không lấy bốn góc bbox thay cho tám đỉnh.

Xe không che khuất, không cắt biên và có hộp hợp lệ được `PASS` (Consistent) nếu `IoU ≥ ngưỡng`, ngược lại `FLAG` (Inconsistent). Chạy với `--threshold <ngưỡng đã hiệu chỉnh>` để áp dụng ngưỡng từ bước 5. Nếu chưa có ngưỡng thì cả xe đủ điều kiện cũng mang `REVIEW` với lý do `threshold_not_calibrated`; không tự đặt ngưỡng. Xe che khuất/cắt biên có thể vẫn có metric, nhưng trạng thái là `REVIEW`. Hình học hoặc hộp không hợp lệ có `REVIEW` kèm lý do và ô điểm trống. IoU cao không chứng minh hai hộp cùng bám đúng xe hay cuboid đúng trong không gian 3D.

### Bằng chứng trên frame `000008`

| Điều cần xác minh | Bằng chứng thực tế | Kết luận |
| --- | --- | --- |
| **Hai nhãn có thuộc cùng một xe theo KITTI?** | Trong `training/label_2/000008.txt`, mỗi dòng `Car` chứa cả bbox 2D lẫn kích thước, vị trí và góc quay 3D. Ví dụ K6 lấy cả hai nhãn từ dòng 6, không ghép theo IoU và không dùng CVAT. | Đã xác nhận cách ghép cặp theo nhãn gốc cho cả sáu xe. |
| **Checker có chiếu đúng cuboid?** | Ca tính tay cho `(60, 50)` px. Trên ảnh thật, đối chiếu đủ 48 đỉnh với bản chuyển công thức độc lập từ KITTI devkit; sai khác lớn nhất `1,17 × 10⁻¹³ px`. Chi tiết từng đỉnh nằm trong `outputs/000008/projection_verification.csv`. | Đã kiểm chứng phép triển khai trên frame này. Đây là so sánh hai cách tính, không phải sai số so với các đỉnh được gán nhãn độc lập trên ảnh. |
| **Hai nhãn có bám xe thật trên ảnh?** | Người duyệt xem ảnh gốc, bật riêng các lớp ở `outputs/000008/review/index.html`, rồi ghi kết luận và lý do tại `outputs/000008/review/review.csv`. | K2/K4/K5/K6 được đánh dấu `khớp`; K1/K3 `chưa đủ căn cứ`. Đây là kết luận duyệt trên ảnh trái, không phải chứng minh chiều sâu 3D. |

Nếu đang duyệt ảnh, ghi kết luận ở [Bước 5.1](#51-duyệt-mốc-một-ảnh) trước khi mở bảng điểm dưới đây.

<details>
<summary>Kết quả đo sáu cặp và ví dụ tính lại cho K6</summary>

Kết quả từ `python -m kitti_checker check --frame 000008` với ảnh trái, `P2` và nhãn KITTI gốc cùng frame; không đặt ngưỡng và không sửa nhãn. Mở `outputs/000008/overlay.png` để đối chiếu vị trí từng xe và `outputs/000008/scores.csv` để xem số chưa làm tròn.

| Xe (dòng nhãn) | `occluded` | `truncated` | IoU | Lệch biên TB (px) | Lý do `REVIEW` |
| --- | ---: | ---: | ---: | ---: | --- |
| K1 (1) | 3 | 0,88 | 0,9934 | 0,356 | Cắt biên, mức che khuất không rõ |
| K2 (2) | 1 | 0 | 0,9854 | 0,797 | Che khuất một phần |
| K3 (3) | 3 | 0,34 | 0,9865 | 0,760 | Cắt biên, mức che khuất không rõ |
| K4 (4) | 1 | 0 | 0,9740 | 0,631 | Che khuất một phần |
| K5 (5) | 0 | 0 | 0,9648 | 0,385 | Chưa có ngưỡng hiệu chỉnh |
| K6 (6) | 0 | 0 | 0,9711 | 0,496 | Chưa có ngưỡng hiệu chỉnh |

**Tính lại cho K6.** Bbox 2D ở dòng 6 là `[884.52, 178.31, 956.41, 240.18]` px. Dựng cuboid từ `(h, w, l) = (1.59, 1.59, 2.47)` m, tâm đáy `(8.48, 1.75, 19.96)` m và yaw `−1.25` rad ở **chính dòng đó**. Chiếu tám đỉnh bằng `P2` rồi lấy min/max cho hộp bao `[885.38, 178.24, 956.12, 240.95]` px (đã làm tròn). Cả hai hộp nằm trong ảnh nên không đổi khi cắt biên. Từ tọa độ chưa làm tròn, diện tích giao là `4376,76 px²`, diện tích hợp là `4506,96 px²`, cho `IoU ≈ 0,9711`.

Trên overlay, cả bbox 2D và khung dây của K5 nằm quanh xe tối màu ở xa; hai lớp của K6 nằm quanh xe màu xám bên phải, ngay phía sau xe K3 trong ảnh. Đây là quan sát sơ bộ khi xem overlay, không thay cho lượt duyệt độc lập. K1 có IoU cao nhất dù bị cắt biên nhiều: sau khi cắt hai hộp theo biên ảnh, IoU chỉ đo độ trùng của phần còn lại.

**Kết luận:** cả sáu hình bao chiếu gần trùng bbox KITTI trên ảnh trái. Sau lượt duyệt, K5/K6 là hai cặp được đánh dấu `khớp` đồng thời đủ điều kiện không che khuất/cắt biên; trạng thái tự động vẫn là `REVIEW` vì chưa hiệu chỉnh ngưỡng. Độ khớp 2D không xác nhận chiều sâu, kích thước hay góc quay thật; muốn kiểm tra các đại lượng đó cần thêm bằng chứng 3D độc lập, chẳng hạn điểm LiDAR trên xe.

</details>

### Bước 5 — Duyệt độc lập, tạo lỗi và đánh giá

#### 5.1. Duyệt mốc một ảnh

1. Mở `outputs/000008/review/index.html`. Xem ảnh gốc; bật riêng bbox rồi khung dây để kiểm tra cả hai có bám cùng xe nhìn thấy hay không. Duyệt K5 và K6 trước, nhưng ghi đủ sáu xe. Che khuất hoặc cắt biên chỉ là lý do để cân nhắc, không tự suy ra kết luận.
2. Điền `verdict` đúng một trong ba giá trị: `khớp`, `lệch rõ`, `chưa đủ căn cứ`; thêm `reason` cụ thể theo ảnh và `reviewer` (tên hoặc mã người duyệt). Giữ nguyên `frame_id` đủ sáu chữ số, `object_id` dạng số dòng và lưu UTF-8 CSV phân cách dấu phẩy. Nếu mở bằng Excel, nhập cột `frame_id` dưới dạng văn bản để không mất số 0 ở đầu. Giữ ảnh và hai lớp cạnh CSV làm bằng chứng. Khi bất đồng, lưu riêng ghi chú của từng người rồi dùng kết luận đã phân xử trong CSV chính.
3. Sau khi lưu kết luận, mở overlay/bảng điểm bước 4. Chỉ biến đổi cặp được xác nhận `khớp`:

```powershell
python -m kitti_checker stress --frame 000008
```

Lệnh ghi `outputs/000008/variants.csv`. Mỗi biến thể giữ nguyên ảnh, bbox 2D và bản gốc; chỉ thay một thuộc tính: cộng X `0,25/0,5/1 m`; nhân cả ba kích thước `0,8/1,2` (giữ tâm đáy); cộng yaw `15°/45°/180°`; cộng Z `−1/+1/+2 m`. CSV ghi loại, độ lớn, đơn vị, IoU và trạng thái trước/sau, kể cả trường hợp `REVIEW`. Có thể thêm `--threshold` nếu đã hiệu chỉnh. Quay `180°` có thể giữ nguyên hình bao và IoU; đây là giới hạn cần giữ trong kết quả.

#### 5.2. Lấy mẫu và nghiệm thu theo lô

```powershell
python -m kitti_checker sample --calibration 4 --evaluation 4 --seed 44
# Duyệt tất cả ảnh ở outputs/batch/index.html và điền review.csv của mỗi frame trước khi đánh giá.
python -m kitti_checker evaluate --batch outputs/batch
```

`sample` lấy mẫu từ giao của ba nguồn `training`, không đọc điểm để chọn mẫu, loại riêng frame pilot `000008`, và ghi phân nhóm cấp **frame** vào `splits.csv` trước khi tạo lỗi. Cỡ trên là lô nhỏ để kiểm tra quy trình, không dùng để tuyên bố hiệu quả tổng quát. Với seed 44 đã chuẩn bị **8 frame / 36 xe**: 4 frame hiệu chỉnh (19 xe) và 4 frame đánh giá (17 xe). Frame không có `Car` giữ nguyên trong danh sách, CSV chỉ có tiêu đề. Tăng cỡ mẫu tùy ngân sách; dùng `--out` khác để không ghi đè lô cũ. Bản gốc và mọi biến thể luôn ở cùng tập.

Để chuẩn bị **lô bổ sung không trùng lô seed 44**, dùng `--exclude-batch` với manifest đã duyệt; có thể lặp tùy chọn này cho nhiều lô cũ. Lệnh vẫn lấy mẫu ngẫu nhiên theo frame, độc lập với IoU và không tự loại frame không có `Car`. `splits.csv` của lô mới ghi đúng frame, tập và seed để kiểm tra lại. Ví dụ lô 12 + 12 frame:

```powershell
python -m kitti_checker sample --calibration 12 --evaluation 12 --seed 45 --exclude-batch outputs/batch --out outputs/batch-45
```

`sample` báo lỗi **trước khi ghi** nếu số frame còn lại không đủ, manifest ở thư mục đầu ra không khớp, hoặc thư mục đầu ra đã có dữ liệu nhưng chưa có `splits.csv`. Với lô mới, lệnh ghi manifest trước khi tạo ảnh. Nếu việc tạo ảnh bị ngắt, chạy lại cùng lệnh (cùng dữ liệu, seed, số frame, manifest loại trừ và `--out`): chương trình dùng đúng split cũ và giữ nguyên các `review.csv` đã có. Bắt đầu duyệt khi trang `index.html` của cả lô đã được tạo.

**Lô bổ sung (seed 46, không phải điều kiện để chốt seed 45 hay thử luồng CVAT):** đã chuẩn bị **24 frame mới, không trùng pilot/seed 44/seed 45**. Có 69 dòng `Car`; năm frame `007308`, `003295`, `007075`, `004247`, `000251` không có `Car`. Nếu tiếp tục mở rộng mẫu, mở `outputs/batch-46/index.html`, xem ảnh/lớp riêng trước khi xem IoU, rồi điền `review.csv` **trong thư mục `review/` của từng frame có Car**.

```powershell
python -m kitti_checker sample --calibration 12 --evaluation 12 --seed 46 --exclude-batch outputs/batch --exclude-batch outputs/batch-45 --out outputs/batch-46
# Sau khi điền đủ 69 kết luận theo frame:
python -m kitti_checker evaluate --batch outputs/batch-46
```

`outputs/` bị Git bỏ qua; lô đã tạo và kết luận duyệt chỉ nằm ở workspace cục bộ, không đi theo bản push Git.

`evaluate` kiểm tra đủ quyết định và lý do, chọn ngưỡng IoU tối đa F1 từ **nhãn đã xác nhận trên ảnh gốc của tập hiệu chỉnh**, ưu tiên ít `FLAG` hơn nếu hòa, rồi giữ nguyên ngưỡng cho tập đánh giá. Không dùng nhãn đánh giá hoặc ca lỗi tạo để chọn ngưỡng. Cần cả ca `khớp` và `lệch rõ` **đủ điều kiện tự động** (`occluded=0`, `truncated=0`, IoU hợp lệ) trên tập hiệu chỉnh; nếu thiếu một loại, ngưỡng là `null`, precision/recall chưa tính được, nhưng vẫn có thay đổi IoU cho lỗi tạo trên cặp sạch. Ca `lệch rõ` bị che/cắt biên vẫn được ghi nhận là lỗi người duyệt phát hiện, nhưng luôn nhận `REVIEW` theo quy tắc hiện tại và không thể tự nó hiệu chỉnh ngưỡng.

| Kết quả trong `outputs/batch/` | Cách đọc |
| --- | --- |
| `originals.csv` | Kết luận, lý do, người duyệt, đường dẫn bằng chứng, IoU và trạng thái tự động trên nhãn thật; không ghi đè kết luận người duyệt bằng trạng thái checker. |
| `variants.csv` | Đối chứng và biến thể theo loại/mức thay đổi, tách riêng nguồn nhãn gốc và lỗi tạo. |
| `report.json` | Ngưỡng, số đếm, precision, mismatch recall, tỷ lệ REVIEW, ví dụ báo nhầm/bỏ sót, và kết quả lỗi tạo theo tập, loại và mức lỗi. `null` nghĩa là N/A. |

Recall lấy mọi ca `lệch rõ` làm mẫu số, kể cả ca được checker đưa vào `REVIEW`; không có ca lệch xác nhận thì recall là N/A. `chưa đủ căn cứ` không tính vào F1, precision hay recall. Với cùng ngân sách mở ảnh, báo số cặp lệch đã xác nhận trong `ceil(10% × số cặp đủ điều kiện)` IoU thấp nhất, so với kỳ vọng chọn ngẫu nhiên cùng số cặp. Mỗi cặp được tính là một lượt mở để duyệt, kể cả khi nhiều cặp chung ảnh. Với lỗi tạo, báo số `FLAG`, số **mới** chuyển sang `FLAG`, số `REVIEW` và thay đổi IoU trung bình; không trộn với recall trên ảnh gốc.

### Trạng thái nghiệm thu

- **CVAT task 2D:** đã [nghiệm thu trên trình duyệt](docs/cvat-integration.md#kết-quả-nghiệm-thu-task-2d--09122026) trong stack riêng. Fixture xếp đúng hai cảnh báo và không đổi annotation; lô KITTI gốc seed 45 quét đủ 24 frame. Chưa thay CVAT đang chạy.
- Đã đọc dữ liệu KITTI gốc, kiểm tra hình học, xuất ảnh và CSV cho sáu xe của `000008`, và chuẩn bị trang duyệt mù cho lô 8 frame. Chạy `python -m unittest discover -s tests` để kiểm tra các ca hình học, phân loại và hiệu chỉnh.
- Người duyệt đã ghi kết luận cho **sáu xe** của frame pilot: K2/K4/K5/K6 `khớp`, K1/K3 `chưa đủ căn cứ`, không có ca `lệch rõ`. Các lý do và bản CSV gốc trước khi chuẩn hóa cú pháp được giữ tại `outputs/000008/review/` (dữ liệu cục bộ, không đưa lên Git). `reviewer-1` là mã tạm cho người duyệt; thay bằng tên hoặc mã cá nhân nếu cần hồ sơ truy vết chính thức. K5/K6 là hai cặp `khớp` đồng thời không che khuất và không cắt biên; K2/K4 được người duyệt đánh dấu `khớp` nhưng checker vẫn giữ `REVIEW` vì `occluded=1`.
- Đã chạy `python -m kitti_checker stress --frame 000008` trên bốn cặp `khớp`, tạo **44 biến thể** (11 phép đổi mỗi xe) trong `outputs/000008/variants.csv`. Mọi biến thể đều chiếu hợp lệ. IoU trung bình giảm `0,1822` khi dịch X `+0,25 m`, `0,3359` khi dịch X `+0,5 m`, và `0,5787` khi dịch X `+1 m`; quay yaw `180°` gần như không đổi IoU do hình bao đối xứng. Đây là độ nhạy của phép đo trên lỗi tạo, **không phải** tỷ lệ phát hiện lỗi thật.
- Đã duyệt đủ lô **8 frame / 36 xe**. Tập hiệu chỉnh có 9 `khớp`, 10 `chưa đủ căn cứ`; tập đánh giá có 13 `khớp`, 4 `chưa đủ căn cứ`; cả hai tập có **0 `lệch rõ`**. Đã chạy `python -m kitti_checker evaluate --batch outputs/batch` và tạo `originals.csv`, `variants.csv`, `report.json` tại `outputs/batch/`. Không có ca lệch thật được xác nhận, nên `threshold`, precision và mismatch recall là N/A (`null`); 100% trạng thái tự động `REVIEW` là do chưa có ngưỡng, không phải 100% người duyệt không chắc chắn. Đã tạo 242 biến thể lỗi từ 22 cặp `khớp`, nhưng chưa thể báo tỷ lệ cảnh báo theo ngưỡng. Xem [trạng thái bàn giao và việc tiếp theo](docs/plan.md#trạng-thái-bàn-giao--08122026); chưa nghiệm thu hiệu quả phát hiện lỗi thật hay Giai đoạn 2.
- Đã nhập kết luận của **lô seed 45: 24 frame / 92 xe** từ hai CSV người duyệt vào CSV theo frame và chạy `python -m kitti_checker evaluate --batch outputs/batch-45`. Tập hiệu chỉnh: **16 `khớp`, 14 `chưa đủ căn cứ`, 0 `lệch rõ`**; tập đánh giá: **27 `khớp`, 35 `chưa đủ căn cứ`, 0 `lệch rõ`**. Hai dòng `Nhãn sai` trong CSV nguồn (`002230/K4,K9`) đã được người dùng đính chính: nhãn đúng nhưng bị che khuất nhiều nên không thể xác định chắc trên ảnh. Bản chuẩn cuối cùng ghi `chưa đủ căn cứ`; cả hai vẫn tự động `REVIEW`. `threshold`, precision và mismatch recall vẫn N/A. Tạo 473 biến thể từ 43 cặp `khớp`. Bản `review.csv` thứ nhất đã mất một phần dấu tiếng Việt ngay ở byte nguồn; không tự khôi phục lý do. Xem [biên bản lô seed 45](docs/batch-45-review.md) để biết nguồn và kết quả đánh giá.
- Đã chuẩn bị lô duyệt mù seed 46 gồm **24 frame/69 xe**; chưa có verdict, chưa đánh giá. Bước cần người duyệt thực hiện được nêu ở trên. Không dùng điểm của lô này trước khi chốt kết luận ảnh gốc.

### Demo quét và nhập thủ công (không phải sản phẩm CVAT cuối)

Lệnh `scan` nhận một lô qua `--frames` hoặc `--manifest <splits.csv>`. `--threshold` là ngưỡng IoU **vận hành do người chạy cung cấp**, không phải ngưỡng F1 đã hiệu chỉnh. Cặp đủ điều kiện có IoU thấp hơn ngưỡng nhận `FLAG`: đây là yêu cầu người duyệt kiểm tra lại, không phải kết luận nhãn sai.

- `alerts.csv` là hàng đợi theo **từng cặp**: hạng 1 cần xem trước, IoU thấp nhất đứng đầu; nếu bằng nhau thì theo mã frame và dòng nhãn. Mỗi dòng có hạng, mã frame/xe, IoU, ngưỡng, lý do và tên ảnh trong CVAT.
- `frames.csv`, `objects.csv` và `scan.json` ghi kết quả cho cả lô. Xe bị che khuất, cắt biên hoặc không đo được nhận `REVIEW` với lý do trong CSV; không xếp chung với `FLAG`.
- Chỉ khi có `FLAG` mới xuất ZIP ảnh, XML và JSON label cho CVAT. Tên ảnh QC có tiền tố hạng của cặp đáng xem nhất trên ảnh (ví dụ `000001_900008.png`); mã frame gốc vẫn giữ trong CSV. Thư mục xuất kế thừa quyền của thư mục cha trên Windows.

**Nhập vào CVAT:**

1. Tạo **task QC ảnh 2D mới**, dùng `cvat-images.zip` làm dữ liệu và định nghĩa bốn label theo `cvat-labels.json` (chế độ **Raw**). Giữ nguyên tên ảnh và chọn thứ tự **Lexicographical** để ảnh ưu tiên nhất hiện trước.
2. Trong task mới, chọn **Actions → Upload annotations → CVAT 1.1** và tải `cvat-annotations.xml`. Không nhập vào task đang gán nhãn: [CVAT thay thế annotations hiện có khi upload](https://docs.cvat.ai/docs/dataset_management/import-datasets/).
3. Kiểm tra tag `QC_2D3D_FLAG` và hạng ưu tiên trên tag. Mỗi cặp có bbox gốc (`QC_BBOX_2D`, xanh lá), hộp bao dùng để tính IoU (`QC_PROJECTED_3D`, cam) và **12 cạnh chiếu** (`QC_CUBOID_WIREFRAME`, xanh dương), cùng một `cvat_group_id`. Bbox gốc trong gói QC có các thuộc tính `priority_rank`, `object_id` và `iou` để đối chiếu với `alerts.csv`. Khung dây là hình chiếu 2D, không phải cuboid LiDAR có thể sửa trong task này. Sửa nhãn ở nguồn sau khi duyệt. Xem [định dạng XML CVAT](https://docs.cvat.ai/docs/dataset_management/formats/format-cvat/).

**Kiểm tra nhập demo:** Người dùng đã nhập gói demo vào CVAT và xác nhận hộp bao hình chiếu nằm lệch hẳn sang phải. Đây là kết quả mong đợi ở bản sao `900008`, nơi chỉ tọa độ X trong hệ camera của cuboid K6 được tăng 2 m, còn bbox 2D giữ nguyên. IoU đổi từ khoảng `0,971` ở ảnh gốc xuống `0,024` ở bản sao. Kết quả xác nhận luồng xuất, nhập và hiển thị cho ca giả lập này; không phải một ca lệch KITTI thật hay kết quả đánh giá seed 45.

```powershell
python -m kitti_checker scan --frames 000008 004261 --threshold 0.99 --out outputs/scan-smoke-99
```

Đây **chỉ là smoke test**: `000008` có hai `FLAG` (K5/K6) dù cả hai đã được người duyệt xác nhận `khớp`; `004261` không có `Car`. Do đó không gọi `0.99` là ngưỡng chuẩn và không suy precision/recall từ lần quét này. **Không quét seed 46 trước khi người duyệt ghi verdict mù.** Nếu dùng `scan` để tìm ứng viên mới, giữ tập đó tách biệt với calibration/evaluation và duyệt từng ảnh trước khi coi một ca là lệch thật.

## Giai đoạn 2 — KITTI Tracking

Dùng **bộ Tracking training**, không dùng mã frame của KITTI Object để suy ra chuỗi. Tải ảnh trái, nhãn training và calibration từ [KITTI Tracking](https://www.cvlibs.net/datasets/kitti/eval_tracking.php). Đặt ba ZIP `data_tracking_image_2.zip`, `data_tracking_label_2.zip`, `data_tracking_calib.zip` trong cùng thư mục, hoặc giải nén giữ cấu trúc `training/image_02/<sequence>/<frame>.png`, `training/label_02/<sequence>.txt`, `training/calib/<sequence>.txt`.

```powershell
python -m kitti_checker --dataset "../6. Dataset/KITTI/Tracking" track `
  --sequence 0000 --out outputs/tracking-0000
```

Thêm `--track-id <id>` để chỉ xuất một xe. `--out` là thư mục mới. Mở `index.html` để chọn track và xem frame trước/hiện tại/sau; mỗi cảnh báo mở đúng frame có bằng chứng. `observations.csv` ghi IoU, biên có dấu theo px và theo tỷ lệ bbox; `events.csv` ghi loại cảnh báo, khoảng frame, các biên liên quan và liên kết ảnh. `report.json` ghi nguồn nhãn/calibration, ngưỡng và số ca.

Các ngưỡng mặc định là **ngưỡng vận hành chưa hiệu chỉnh**: `--jump 0.20` cho thay đổi ở một frame so với hai frame kề; `--drift 0.15 --sustained-frames 3` cho cùng biên lệch cùng hướng trong ít nhất ba frame. Frame thiếu ảnh/nhãn, bị che, cắt biên hoặc không đo được là `REVIEW` và ngắt so sánh. Đây là sai lệch đo trên ảnh, không phải phát hiện chuyển động 3D của xe. Xem [kế hoạch](docs/plan.md#3-giai-đoạn-2--kitti-tracking-kiểm-tra-cùng-xe-qua-nhiều-frame) cho phần duyệt độc lập và đánh giá còn lại.

### Duyệt mù theo đoạn

```powershell
python -m kitti_checker track-review --sequence 0000 --sequence 0001 `
  --per-sequence 3 --clip-frames 12 --seed 44 --out outputs/tracking-blind-pilot-0000-0001
```

Lệnh đọc `Tracking/` dưới thư mục dataset mặc định, lấy mẫu dựa trên track và mức che/cắt trong nhãn, không dùng IoU/cảnh báo. Mỗi đoạn có ít nhất ba frame có nhãn; mẫu gồm đoạn có ít nhất ba frame nhìn rõ liên tiếp và đoạn khó, khi cả hai nhóm có đủ mẫu. Đây là mẫu thử quy trình, không dùng để ước lượng tỷ lệ lỗi của toàn KITTI.

Người duyệt mở `index.html`, xem cả đoạn, ghi **Khớp**, **Lệch rõ** hoặc **Chưa đủ căn cứ**, kèm lý do. Nếu chọn **Lệch rõ**, ghi khoảng frame bắt đầu–kết thúc; có thể ghi nhiều khoảng cách nhau bằng `;`, ví dụ `000145-000147;000151-000151`. Tải CSV kết luận sau khi duyệt; không dùng CSV trống hoặc `events.csv` làm verdict. `manifest.json` lưu danh sách ca, seed và hash nhãn/calib; gói duyệt không chứa số đo QC. Trên cùng máy, gói tạo sẵn nằm ở `outputs/M44-Tracking-6-doan-duyet-mu.zip`.

### Đánh giá kết luận theo đoạn

```powershell
python -m kitti_checker track-evaluate `
  --manifest outputs/tracking-blind-pilot-0000-0001/manifest.json `
  --review outputs/tracking-review-8d1cc3f5ebbb.csv --budget 0.10 `
  --out outputs/tracking-eval-pilot/rechecked.json
```

Lệnh kiểm tra mã ca, khoảng frame và hash nhãn/calibration. Có thể lặp `--review` để ghép nhiều CSV; nếu verdict hoặc khoảng lệch trái nhau, dùng bản đã phân xử. Có thể chạy với mẫu trống để kiểm tra dữ liệu và biết ca nào còn chờ; kết quả so sánh của nhóm đó sẽ là `null`.

- **Cùng ngân sách:** mỗi cách mở `ceil(budget × số đoạn)` trên cùng mẫu. Baseline ưu tiên IoU thấp nhất trong đoạn; cách theo thời gian ưu tiên tín hiệu vượt ngưỡng mạnh nhất. Tie-break theo mã ca. Đoạn `chưa đủ căn cứ` vẫn tốn lượt nếu được chọn, nhưng không được tính là báo nhầm hoặc bỏ sót. Báo riêng các sự kiện đã xác nhận nằm trong những đoạn được mở và các đoạn chỉ một cách chọn.
- **Định vị sự kiện:** baseline gộp các frame liên tiếp dưới `--iou-threshold` (mặc định `0,85`); cách theo thời gian dùng cảnh báo đo trong cửa sổ duyệt. Nối các khoảng liền nhau của cùng track, rồi so khớp một-một với khoảng người duyệt tại IoU theo thời gian ≥ `0,50`. Báo riêng khoảng khớp, báo nhầm và bỏ sót. Đây không phải accuracy của mô hình hoặc thước đo chuyển động 3D.
- **Lỗi tạo:** thêm `--shift-x 1` để dịch tâm cuboid theo trục X camera tại một frame hoặc qua một đoạn. Chỉ tạo lỗi từ các đoạn đã được xác nhận `khớp` và có đủ frame nhìn rõ; giữ đối chứng và biến thể trong cùng sequence. Không có `--split` thì kết quả vẫn mang nhãn `pilot`, báo riêng với nhãn thật.
- **Đánh giá giữ riêng:** dùng [split v1](examples/tracking/sequence-split-v1.json) cho manifest mới. `--partition calibration` chỉ chấm các sequence hiệu chỉnh; chốt ngưỡng và ngân sách trước khi chạy `--partition evaluation`. Lệnh **không tự hiệu chỉnh** ngưỡng và không dùng sáu đoạn pilot làm tập giữ riêng. Xem [biên bản pilot và lệnh cho lô v1](docs/tracking-pilot.md).

## Hiện vật prototype CVAT

- [Prototype HTML](examples/cvat/kitti-2d-3d-consistency-checker.html), [CSV đối chiếu](examples/cvat/QC_000008_theo_do_sau.csv) và [ảnh K6](examples/cvat/K6-000008-doi-chieu.png) là hiện vật đối chiếu **CVAT với KITTI** của frame `000008`, không phải kết quả hay nhãn duyệt của checker KITTI gốc.

## AI 2 remediation (11 December 2026)

[Verified remediation handoff](docs/ai2_remediation_report.md): seven contract failures fixed; 118 tests pass, independent 9,112-record audit passes. Native exact-vertex QC and PostgreSQL persistence tested on isolated port 18081. No main merge/push or production deployment. Natural recall and empirical reprojection stay N/A; .99 is not approved for operation.
