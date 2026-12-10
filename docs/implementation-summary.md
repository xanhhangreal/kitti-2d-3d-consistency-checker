# Công việc đã thực hiện cho bản demo M44

**Cập nhật:** 10/12/2026. Đây là phần việc tôi thực hiện trong repo checker và stack CVAT thử, không phải danh sách toàn bộ công việc của các thành viên nhóm. Bản demo đã được push lên nhánh [`demo/m44-cvat-synthetic-v2`](https://github.com/xanhhangreal/kitti-2d-3d-consistency-checker/tree/demo/m44-cvat-synthetic-v2); nhánh `main` và CVAT chính cổng `8080` chưa thay đổi.

## Những phần đã làm

| Phần việc | Kết quả có thể mở lại |
| --- | --- |
| Tiếp quản và đối chiếu bàn giao | Rà soát [HANDOFF](../HANDOFF.md), mã checker, kết quả pilot và ba luồng CVAT khác nhau. Chốt hướng phát hành **demo ca sai tổng hợp** mà không chờ vòng duyệt 110 cặp LiDAR/12 đoạn Tracking. |
| Kiểm tra phép chiếu | Đối chiếu đường chiếu CVAT LiDAR của repo T052 với [runner dùng trực tiếp lõi TypeScript](../integration/lidar_qc.py). Xác nhận KITTI Object đã ở hệ camera nên dùng `P2` trực tiếp, không nhân lại extrinsic LiDAR. Chi tiết ở [hướng dẫn CVAT](./cvat-demo.md). |
| Bổ sung bằng chứng LiDAR | Thêm [công cụ đếm và chiếu điểm Velodyne](../integration/lidar_point_evidence.py), mở rộng [bộ đọc calibration](../kitti_checker/labels.py) và [kiểm thử](../tests/test_lidar_point_evidence.py). Đã xuất bằng chứng cục bộ cho 23 bbox chưa ghép; không đổi verdict hay annotation. |
| Cải thiện panel CVAT Task QC | Cập nhật [bản vá frontend](../integration/cvat-v2.74.1-kitti-task-qc.patch): hiển thị **consistency score = IoU**, sai lệch trung bình bốn biên theo pixel, số PASS, tab **Đạt ngưỡng** và lời giải thích REVIEW. Chuyển tab sẽ bỏ chọn ảnh cũ để tránh xem nhầm ca. Đã build lại **UI thử** ở cổng `18080`; chưa push bản vá vào repo CVAT T052. |
| Tạo ca sai có đáp án | [Bộ tạo fixture](../integration/cvat_demo_fixture.py) sinh sáu ảnh/nhãn: một ca sạch và năm lỗi tạo gồm dịch X +1/+2 m, tăng độ sâu +4 m, xoay yaw +0,6 rad, dịch bbox 2D +60 px. [Hai ZIP nhập CVAT và trang visualization](../examples/cvat-demo/) đã lưu trong Git, không cần dataset KITTI để chạy demo. |
| Tài liệu và xuất bản | Viết [hướng dẫn demo](./cvat-demo.md), cập nhật [README](../README.md) và [HANDOFF](../HANDOFF.md), rồi commit/push nhánh demo. |

## Kết quả đã kiểm tra

- [Task CVAT thử #10](http://127.0.0.1:18080/tasks/10) quét **6/6 frame**, trả về **4 FLAG, 0 REVIEW, 2 PASS**. Ca yaw cố ý bị bỏ sót nằm trong tab **Đạt ngưỡng**; `PASS` chỉ có nghĩa là qua ngưỡng IoU, không chứng minh nhãn đúng.
- [Visualization](../examples/cvat-demo/index.html) hiển thị ảnh, bbox 2D, hộp bao hình chiếu 3D và score của từng ca. [Báo cáo JSON](../examples/cvat-demo/report.json) ghi baseline **không QC: 0/5** và pilot **IoU < 0,85: 4/5 (80%)** trên năm lỗi tổng hợp.
- Sai số chiếu trung bình của tám đỉnh trên các lỗi tổng hợp là **27,5 px trước** và **0 px sau khi khôi phục bằng oracle**. Khôi phục oracle chỉ minh họa trạng thái đã sửa; checker **không tự sửa nhãn**. Lỗi chỉ dịch bbox 2D có sai số chiếu đỉnh 3D bằng 0, cho thấy metric này không bao quát mọi loại lỗi.
- Build UI thử thành công; **31 kiểm thử Python đạt** sau khi bổ sung ca KITTI thật; bản vá CVAT được kiểm tra cú pháp diff và thao tác quét/hiển thị trực tiếp trên CVAT. [Kiểm thử fixture](../tests/test_cvat_demo_fixture.py) xác minh các ZIP, trạng thái và giới hạn của hai chỉ số.

## Phạm vi bản nộp và việc còn mở

**Bổ sung thử nghiệm trên ảnh KITTI thật:** [bộ tạo mới](../integration/cvat_kitti_injection_demo.py) đọc nguyên ảnh, nhãn và calibration frame `000008/K6` từ dataset KITTI Object trên máy, rồi tiêm sáu lỗi vào **bản sao nhãn**. [Hướng dẫn và bảng từng ca](./cvat-real-kitti-injection.md) ghi cách tái lập; các gói có ảnh thật nằm trong `outputs/cvat-kitti-real-injection-v1/` cục bộ, không đưa ảnh KITTI lên Git. Checker gắn cờ 5/6 lỗi (83,3% trên lỗi tiêm), bỏ sót yaw +180°. Ảnh và calibration trong mọi frame demo trùng byte với nguồn; nhãn sạch trùng nguồn, từng bản lỗi chỉ đổi dòng K6. [Kiểm thử bất biến nguồn](../tests/test_cvat_kitti_injection_demo.py) không phụ thuộc dataset tải ngoài.

Demo có visualization, consistency score và so sánh baseline → pilot **trên lỗi tổng hợp có ground truth**. Mismatch recall và reprojection error trên **lỗi thật** vẫn là `N/A`: chưa có verdict độc lập cho 110 cặp LiDAR có điểm và chưa có tám điểm ảnh tương ứng được đánh dấu độc lập. Bỏ bước duyệt khỏi **điều kiện phát hành demo** không biến các chỉ số tổng hợp thành kết quả trên dữ liệu thật.

Task và image CVAT ở `localhost:18080` là tài nguyên cục bộ; clone Git cần dựng CVAT theo [hướng dẫn](./cvat-demo.md) và nạp hai ZIP trong [thư mục demo](../examples/cvat-demo/). Khi tải lại panel, cần nạp lại ZIP nhãn tham chiếu. Bản vá frontend đang nằm trong repo checker và stack thử, chưa hợp nhất vào `main` hay CVAT chính.
