# Kết quả duyệt lô seed 45 (09/12/2026)

## Nguồn và phép chuẩn hóa

- Manifest cục bộ: `outputs/batch-45/splits.csv`, gồm 12 frame `calibration` và 12 frame `evaluation`; lô được lấy không trùng lô seed 44.
- Hai bản người duyệt cung cấp được **giữ nguyên** tại `outputs/batch-45/review.csv` (người duyệt `1`) và `outputs/batch-45/review-2.csv` (người duyệt `2`). Đây là hai nhóm frame khác nhau, **không phải hai lượt duyệt độc lập cùng một xe**.
- Bản `review.csv` có 62 dòng xe và một dòng ghi chú không có `Car`; dữ liệu được lưu theo Windows-1252/ANSI với nhiều dấu tiếng Việt đã biến thành dấu `?` **ngay trong byte gốc**. Không thể khôi phục chính xác những chữ đã mất. Hai verdict `Kh?p` (27) và `Ch?a ?? c?n c?` (35) được chuẩn hóa theo mẫu cố định thành `khớp` và `chưa đủ căn cứ`, còn `reason` giữ nguyên nội dung còn đọc được. Không dùng bản này làm trích dẫn tiếng Việt nguyên văn đầy đủ nếu chưa được người duyệt xuất lại UTF-8.
- Bản `review-2.csv` đọc được UTF-8, có 30 dòng xe và hai dòng ghi chú frame không có `Car`. `Khớp` (16) → `khớp`; `Chưa đủ căn cứ` (7) và `Chưa đủ căn cứ (Nội suy của tôi là đúng)` (5) → `chưa đủ căn cứ`, giữ cụm nội suy ở đầu `reason`. Hai dòng gốc `Nhãn sai` ở `002230/K4,K9` đã được **người dùng đính chính**: nhãn đúng, nhưng xe bị che khuất quá nhiều nên người duyệt không thể xác định chắc trên ảnh. Vì vậy bản chuẩn cuối cùng ghi **`chưa đủ căn cứ`**, không phải `lệch rõ` hay cặp sạch đã xác nhận. CSV nguồn vẫn giữ nguyên để truy vết; bản chuẩn tạm trước đính chính nằm ở `outputs/batch-45/002230/review/review.before-user-clarification.csv`.
- Đối chiếu với 24 CSV mẫu theo frame: đủ **92/92** dòng `Car`, không có mã xe thiếu/trùng. Ba frame `000671`, `004002` (hiệu chỉnh) và `000966` (đánh giá) không có `Car`, nên CSV theo frame chỉ có header. Các dòng “Không có bbox” trong hai bản gộp không được coi là object.
- Đã ghi các verdict chuẩn vào `outputs/batch-45/<frame>/review/review.csv` (mã frame sáu chữ số, `object_id` số dòng không có `K`, UTF-8 CSV). `evaluate` đọc các file theo frame, **không đọc trực tiếp hai bản gộp**. Lệnh chạy: `python -m kitti_checker evaluate --batch outputs/batch-45`.

## Kết quả đã kiểm chứng

| Tập | Frame | Xe | `khớp` | `chưa đủ căn cứ` | `lệch rõ` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hiệu chỉnh | 12 | 30 | 16 | 14 | 0 |
| Đánh giá | 12 | 62 | 27 | 35 | 0 |
| Tổng | 24 | 92 | 43 | 49 | 0 |

K4 và K9 của frame `002230` có IoU lần lượt `0,9643957643` và `0,9500018195`; trạng thái tự động của cả hai vẫn là `REVIEW` do `occluded=2` và `occluded=3;truncated=0.46`. Ghi chú “hộp gán sai vị trí” trong `review-2.csv` **đã bị thay thế bởi đính chính sau của người dùng**; không trích nó làm bằng chứng lỗi 2D–3D. Kết luận `chưa đủ căn cứ` phản ánh giới hạn của lượt duyệt ảnh do che khuất, dù người dùng nói nhãn đúng; không tự nâng thành `khớp` để tạo thêm mẫu sạch.

Sau đính chính và chạy lại, `outputs/batch-45/report.json` ghi `threshold=null`. Tập hiệu chỉnh: 30 xe, **16 khớp, 14 chưa đủ căn cứ, 0 lệch rõ**. Tập đánh giá: 62 xe, **27 khớp, 35 chưa đủ căn cứ, 0 lệch rõ**. Cả hai tập có `precision=null`, `mismatch_recall=null`, `review_rate=1.0` vì **chưa có ngưỡng**; đây không phải tỷ lệ người duyệt không chắc. Trong pool đủ điều kiện, có 13 xe ở tập hiệu chỉnh và 19 xe ở tập đánh giá, **0 ca lệch được xác nhận**; so xếp hạng IoU thấp với chọn ngẫu nhiên ở ngân sách 10% hiện không có giá trị chứng minh phát hiện lỗi.

Từ 43 cặp `khớp`, pipeline tạo **473 biến thể** (176 hiệu chỉnh, 297 đánh giá; 11 phép đổi/cặp). Dịch X `+0,25/+0,5/+1 m` làm IoU trung bình giảm lần lượt `0,195/0,359/0,609` ở tập hiệu chỉnh và `0,173/0,316/0,538` ở tập đánh giá; yaw `180°` gần như không đổi hộp bao. Vì không có ngưỡng, `flag_rate=null`, không suy ra tỷ lệ phát hiện lỗi thật từ các biến thể.

Kiểm chứng ngày 09/12/2026: `python -m unittest discover -s tests` đạt **7/7**; `evaluate` thoát mã 0; `report.json`, `originals.csv`, `variants.csv` được sinh. Những kết quả trong `outputs/` chỉ có ở máy này vì thư mục bị Git bỏ qua.

## Quyết định và việc tiếp theo

1. Đính chính `002230/K4,K9` đã được áp dụng và kiểm chứng trong báo cáo mới; **không làm lại việc phân xử này** hoặc dùng hai dòng `Nhãn sai` của CSV nguồn để suy ra có mismatch thật.
2. Nếu cần trích dẫn lý do người duyệt `1` nguyên văn, xin xuất lại `review.csv` đúng UTF-8; không đoán chữ đã bị dấu `?` thay thế. Bản chuẩn hiện tại vẫn giữ được lớp verdict và đối tượng cho phân tích sơ bộ.
3. Tìm thêm ca lệch 2D–3D **đủ điều kiện** trên tập hiệu chỉnh độc lập điểm để chọn ngưỡng. Sau đó giữ nguyên ngưỡng, đánh giá trên holdout có ít nhất một ca lệch đã xác nhận; nếu không, giữ precision/recall ở N/A. Không dùng ngưỡng `0.0` hoặc ngưỡng tùy ý để tạo kết luận hiệu quả.
