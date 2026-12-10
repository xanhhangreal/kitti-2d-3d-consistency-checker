# Demo lỗi nhãn trên ảnh KITTI Object thật

Bộ này lấy **ảnh, nhãn và calibration gốc** của KITTI Object frame `000008`, xe `K6` (không che khuất/cắt biên). Ảnh và calibration được chép nguyên byte sang bảy frame demo; một frame giữ nhãn sạch, sáu frame còn lại chỉ sửa **dòng nhãn `K6`** theo từng loại lỗi đã định. Không sửa ZIP KITTI nguồn. Kết quả đo là **độ nhạy với lỗi nhân tạo trên dữ liệu hình ảnh thật**, không phải recall trên mismatch tự nhiên.

## Tạo gói và xem kết quả

Cài [requirements](../requirements.txt), rồi chạy từ gốc repo:

```powershell
python -m integration.cvat_kitti_injection_demo `
  --dataset "C:/Users/ad/Desktop/VinAI/6. Dataset/KITTI/object" `
  --out outputs/cvat-kitti-real-injection-v1
```

Thay `--dataset` bằng thư mục KITTI Object của máy khác; chấp nhận `training/image_2`, `training/label_2`, `training/calib` đã giải nén hoặc ba ZIP gốc. Bộ tạo mặc định dùng `000008/K6`; có thể chọn `--frame` và `--object-id` khác nếu xe đó không che/cắt biên và IoU sạch đạt ngưỡng. Kết quả gồm `index.html` (visualization), `report.json` (chỉ số và SHA-256 nguồn), `camera.png` (ảnh thật), `task-images.zip` và `kitti-source.zip`. [Bản report đã đo](../examples/cvat-real-kitti-injection/report.json) được lưu trong Git; ảnh KITTI và các ZIP có ảnh chỉ ở `outputs/` cục bộ, không đẩy lên repository công khai. [Mã tạo và quy tắc tiêm lỗi](../integration/cvat_kitti_injection_demo.py) cùng [kiểm thử bất biến nguồn](../tests/test_cvat_kitti_injection_demo.py) được version hóa.

| Frame demo | Thay đổi riêng trên K6 | IoU dự kiến | Kết quả ở ngưỡng 0,85 |
| --- | --- | ---: | --- |
| `000008` | Không đổi | 0,971 | PASS |
| `900008` | X +1 m | 0,334 | FLAG |
| `910008` | X +2 m | 0,024 | FLAG |
| `920008` | Độ sâu Z +4 m | 0,076 | FLAG |
| `930008` | Yaw +0,6 rad | 0,695 | FLAG |
| `940008` | Yaw +π rad | 0,971 | PASS — **bỏ sót có chủ ý** |
| `950008` | Dịch bbox 2D sang phải 60 px | 0,088 | FLAG |

`report.json` ghi **baseline không QC 0/6 → pilot IoU 5/6 (83,3%)** trên sáu lỗi tiêm. Sai số chiếu tám đỉnh so với hình chiếu nhãn sạch trung bình **42,0 px → 0 px sau khi khôi phục oracle**. Khôi phục oracle chỉ là đối chứng số học, checker không tự sửa nhãn. Ca chỉ dịch bbox 2D có sai số tám đỉnh bằng 0 dù IoU giảm; yaw +π gần như giữ nguyên hộp bao nên checker bỏ sót. Không có tám điểm ảnh do người đánh dấu độc lập, vì vậy **reprojection error độc lập và mismatch recall trên lỗi thật vẫn N/A**.

## Chạy trong CVAT thử

Trên stack thử cổng `18080`, tạo Task ảnh 2D từ `outputs/cvat-kitti-real-injection-v1/task-images.zip`, mở trang Task và bấm **M44 · QC KITTI Object**. Nạp `outputs/cvat-kitti-real-injection-v1/kitti-source.zip`, đặt ngưỡng `0,85`, bấm **Quét lô ảnh**. Xem `K6` trong tab **Cảnh báo theo ưu tiên** và ca yaw nửa vòng trong tab **Đạt ngưỡng**. Các xe khác trong nhãn gốc được giữ nguyên; `REVIEW` do che/cắt biên của chúng không phải lỗi tiêm. Panel QC không sửa annotation CVAT hay nhãn KITTI gốc. Khi tải lại panel, cần nạp lại ZIP tham chiếu.

**Đã chạy trực tiếp ngày 10/12/2026:** [Task thử #11](http://127.0.0.1:18080/tasks/11) quét **7/7 frame**, cho **5 FLAG, 28 REVIEW, 9 PASS** tính trên cả sáu xe của mỗi frame. Năm FLAG đều là K6 bị tiêm lỗi; `940008/K6` (yaw +π) nằm ở tab **Đạt ngưỡng** với IoU `0,971`. Đã mở ảnh lớp phủ cho cả ca cảnh báo `910008/K6` và ca bỏ sót `940008/K6`. Task ID chỉ có trong DB thử cục bộ, không đi theo Git.

Đây là bổ sung cho [hướng dẫn CVAT tổng quát](./cvat-demo.md); bộ [ví dụ tự chứa](../examples/cvat-demo/) dùng ảnh vẽ vẫn được giữ để clone Git có thể xem nhanh mà không cần tải KITTI, nhưng **không** dùng nó làm kết quả thử nghiệm trên dữ liệu ảnh thật.
