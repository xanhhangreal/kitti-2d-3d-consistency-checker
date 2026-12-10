# KITTI Tracking — kết quả pilot và bàn giao

## Kết luận trên nhãn gốc

Đã đối chiếu đủ 6/6 đoạn từ sequence `0000` và `0001` với manifest của gói seed 44: **6 khớp, 0 lệch rõ, 0 chưa đủ căn cứ**. Với các ngưỡng vận hành hiện tại, cả baseline IoU từng frame và checker theo thời gian đều không báo nhầm trên sáu đoạn đã duyệt. Không có sự kiện lệch thật hoặc cảnh báo làm mẫu số, nên precision, recall và lợi ích phát hiện lỗi thật vẫn **N/A**. Hai sequence này chỉ dùng làm pilot, không dùng lại để đánh giá giữ riêng.

## Thử lỗi dịch có kiểm soát

Bốn trong sáu đoạn có một chuỗi đủ điều kiện đo dài ít nhất năm frame. Hai đoạn còn lại không tạo biến thể. Với mỗi mức dịch X camera, giữ nguyên bbox và ảnh: mỗi đoạn đủ điều kiện có một đối chứng gốc, một biến thể dịch một frame và một biến thể dịch ba frame liên tiếp. Mỗi mức có 12 lượt thử, trong đó có **8 sự kiện tạo** (4 đơn lẻ + 4 kéo dài); không gộp các mức dịch hay coi biến thể là lỗi thật.

| Dịch X | Baseline IoU: định vị đúng / 8 | Theo thời gian: định vị đúng / 8 | Sự kiện tạo nằm trong 2 đoạn ưu tiên (IoU / thời gian) |
| --- | ---: | ---: | ---: |
| +0,25 m | 6 | 0 | 2 / 1 |
| +0,50 m | 8 | 6 | 2 / 2 |
| +1,00 m | 8 | 8 | 2 / 2 |

Hai phương pháp đều không báo nhầm trong các lượt thử này. Ở mức +0,25 m, cách theo thời gian không phát cảnh báo; một biến thể vẫn nằm trong hai đoạn ưu tiên do quy tắc xếp hạng khi đồng điểm. Số đoạn được mở **không phải** số lỗi checker định vị. Các kết quả chỉ mô tả độ nhạy với phép dịch X trên mẫu nhỏ và ngưỡng cố định (`IoU 0,85`, bước nhảy `0,20`, lệch kéo dài `0,15`, tối thiểu 3 frame). Không chọn lại ngưỡng từ bảng pilot này.

Chạy lại từ thư mục repo; chọn đường dẫn `--out` mới để không ghi đè kết quả:

```powershell
python -m kitti_checker track-evaluate `
  --manifest outputs/tracking-blind-pilot-0000-0001/manifest.json `
  --review outputs/tracking-review-8d1cc3f5ebbb.csv `
  --out outputs/tracking-eval-pilot/rechecked-original.json

# Có thể thay 0.25 bằng 0.50 hoặc 1.00 và đổi tên tệp kết quả.
python -m kitti_checker track-evaluate `
  --manifest outputs/tracking-blind-pilot-0000-0001/manifest.json `
  --review outputs/tracking-review-8d1cc3f5ebbb.csv --shift-x 0.25 `
  --out outputs/tracking-eval-pilot/rechecked-x-0p25.json
```

## Lô v1 kế tiếp: 12 đoạn chưa duyệt

[Split v1](../examples/tracking/sequence-split-v1.json) được chốt trước khi chạy chấm điểm: **hiệu chỉnh `0002/0003`**, **đánh giá giữ riêng `0004/0005`**. Gói seed 45 lấy ba đoạn mỗi sequence từ nhãn, không dùng IoU hay cảnh báo. File ZIP đã chuẩn bị cục bộ: `outputs/M44-Tracking-split-v1-12-doan.zip`; đã kiểm tra manifest với nguồn KITTI và có 6 + 6 đoạn chưa có verdict. Chưa gửi gói này cho ai.

Khi chưa có gói trên máy mới, tái tạo từ ZIP KITTI Tracking và cùng mã nguồn:

```powershell
python -m kitti_checker track-review `
  --sequence 0002 --sequence 0003 --sequence 0004 --sequence 0005 `
  --per-sequence 3 --clip-frames 12 --seed 45 --out outputs/tracking-blind-split-v1
```

Khi nhận verdict mới, chỉ chạy nhóm hiệu chỉnh trước. Chốt ngưỡng và ngân sách từ nhóm này (nếu đủ bằng chứng), rồi mới chạy lại với `--partition evaluation` và các ngưỡng đã chốt. Nếu nhóm hiệu chỉnh không có lỗi thật, không suy ra ngưỡng tối ưu từ lỗi tạo.

```powershell
python -m kitti_checker track-evaluate `
  --manifest outputs/tracking-blind-split-v1/manifest.json `
  --review 'C:/path/to/tracking-review-v1.csv' `
  --split examples/tracking/sequence-split-v1.json --partition calibration `
  --out outputs/tracking-eval-split-v1/calibration.json
```

Đọc [HANDOFF](../HANDOFF.md#tracking--bắt-đầu-ở-session-hoặc-tài-khoản-mới) để biết tệp nào có sẵn khi clone và tệp nào cần giữ riêng.
