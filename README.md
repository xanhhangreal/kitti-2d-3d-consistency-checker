# KITTI 2D–3D Consistency Checker

Công cụ rà soát độ nhất quán giữa hộp 2D và cuboid 3D đã ghép cặp của xe **Car** trong KITTI Object. Mục tiêu là xếp ưu tiên các cặp có khả năng lệch để người duyệt kiểm tra nhanh trên ảnh.

## Phạm vi bản đầu

- Chạy ngoại tuyến trên CPU bằng Python, NumPy và OpenCV; không cần huấn luyện mô hình.
- Dùng `label_2` làm nguồn cặp tham chiếu và ma trận `P2` để chiếu cuboid trong hệ camera lên ảnh trái.
- Tính IoU và sai lệch trung bình bốn biên theo pixel; gán `FLAG`, `PASS` hoặc `REVIEW` kèm lý do.
- Hiệu chỉnh ngưỡng trên tập riêng, sau đó đánh giá trên ảnh gốc và lỗi tạo có kiểm soát.

## Bắt đầu với hiện vật hiện có

Mở `kitti-2d-3d-consistency-checker.html` trong trình duyệt để xem prototype đối chiếu frame KITTI `000008`. Đây là công cụ HTML ban đầu; lộ trình bản đầu chạy Python và các điều kiện hình học được mô tả trong [`PROJECT_BRIEF.md`](PROJECT_BRIEF.md).

## Tệp dữ liệu mẫu

- `QC_000008_theo_do_sau.csv` — kết quả đối chiếu cuboid cho frame `000008`.
- `K6-000008-doi-chieu.png` — ảnh đối chiếu mẫu.

## Cấu trúc dự kiến

Tách phần đọc nhãn KITTI, phép chiếu cuboid, tính metric, phân loại trạng thái, xuất CSV và trực quan hóa để có thể kiểm thử từng phần. Xem [PROJECT_BRIEF.md](PROJECT_BRIEF.md) để biết quy tắc hình học, thiết kế pilot và tiêu chí nghiệm thu.
