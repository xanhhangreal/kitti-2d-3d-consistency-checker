# KITTI 2D–3D Consistency Checker

## 1. Tổng quan bài toán và phạm vi đã chọn

Với một chiếc xe đã có hộp 2D trên ảnh và cuboid 3D của cùng đối tượng, hình chiếu của cuboid khớp với hộp 2D đến mức nào? Người rà soát cần nhìn thấy chỗ lệch và tìm được các cặp đáng kiểm tra trước. Mỗi kết quả ứng với **một đối tượng trên một ảnh**.

Bản đầu dùng KITTI Object, tập training có nhãn, camera màu trái và lớp Car. Dùng cặp nhãn có sẵn để nhóm có thể kiểm tra hình học trước khi đưa thêm sai số từ detector hoặc bước ghép đối tượng. Công cụ có thể chạy ngoại tuyến bằng Python, NumPy và OpenCV trên CPU.

### Hướng giải quyết đã chọn

**KITTI Object đã có sẵn cặp nhãn 2D–3D.** Trong tập `training`, mỗi dòng nhãn `Car` trong `label_2` chứa cả hộp 2D trên ảnh và thông số cuboid 3D của cùng chiếc xe. Dòng nhãn cho biết hai hộp thuộc cùng đối tượng. Để biết chúng có khớp trên ảnh hay không, nhóm cần đáp án kiểm thử riêng như mô tả ở mục 4.

**Hướng hiện tại không cần huấn luyện mô hình.** Tên thư mục `training` chỉ tập dữ liệu có nhãn dùng cho dự án. dự án dùng trực tiếp phép chiếu và IoU để tính điểm. Nhóm chọn ngưỡng cảnh báo trên tập hiệu chỉnh rồi cố định ngưỡng trước khi đánh giá.

Nhóm chọn phương pháp hình học cho từng cặp nhãn. Từ kích thước, vị trí và góc quay của cuboid, nhóm dựng tám đỉnh và chiếu chúng lên ảnh bằng ma trận P2. Hình chữ nhật nhỏ nhất song song với trục ảnh bao quanh các đỉnh chiếu được đối chiếu với hộp 2D trong nhãn KITTI. Tỷ lệ diện tích giao trên diện tích hợp (IoU) là điểm nhất quán. Ảnh vẽ chồng và độ lệch bốn biên theo pixel giúp người duyệt thấy vị trí và độ lớn của sai lệch.

Với xe nhìn rõ, công cụ dùng ngưỡng IoU đã hiệu chỉnh để gán FLAG hoặc PASS. Xe bị che khuất, cắt biên hoặc có dữ liệu hình học không hợp lệ chuyển sang REVIEW kèm lý do. Một cảnh báo cho biết hai nhãn cần được đối chiếu lại. Để xác định nguyên nhân, người duyệt cần xem cả nhãn 2D, cuboid và thông số camera.

### Đối chiếu với nghiên cứu liên quan

| Công trình | Phần dự án kế thừa hoặc tham khảo | Phạm vi riêng của dự án |
|---|---|---|
| [Fast-CLOCs: Fast Camera-LiDAR Object Candidates Fusion for 3D Object Detection (WACV 2022)](https://openaccess.thecvf.com/content/WACV2022/papers/Pang_Fast-CLOCs_Fast_Camera-LiDAR_Object_Candidates_Fusion_for_3D_Object_Detection_WACV_2022_paper.pdf) | Kế thừa trực tiếp cách đo hình học: chiếu hộp 3D lên ảnh, lấy hộp bao và tính IoU với hộp 2D. Fast-CLOCs dùng tín hiệu này để hợp nhất các dự đoán của detector. | Áp dụng phép đo cho hai nhãn đã ghép cặp. Đầu ra là thứ tự ưu tiên rà soát và bằng chứng trực quan cho từng cảnh báo. |
| [From Label Error Detection to Correction: A Modular Framework and Benchmark for Object Detection Datasets (2025)](https://arxiv.org/abs/2508.06556) | Tham khảo quy trình chuyển nhãn nghi lỗi cho người duyệt xác minh. Bài báo đánh giá quy trình trên lớp người đi bộ của KITTI. | Nhóm xét lớp Car, tạo cảnh báo từ quan hệ hình học 2D–3D và đo số cặp lệch được xác nhận trong một lượt duyệt. |
| [Correcting and Quantifying Systematic Errors in 3D Box Annotations for Autonomous Driving (WACV 2026)](https://arxiv.org/abs/2601.14038) | Cùng mục tiêu đánh giá chất lượng cuboid. Công trình dùng dữ liệu cảm biến theo thời gian và quỹ đạo khả thi để hiệu chỉnh lỗi hệ thống. | Bản đầu đánh giá độ khớp trên một ảnh. Bài báo là đối chiếu cho hướng mở rộng nhiều frame nếu nhóm có dữ liệu chuỗi. |

### Đóng góp dự kiến của nhóm

**Sản phẩm.** Nhóm sẽ xây công cụ rà soát theo từng xe. Người duyệt có thể đi từ một dòng cảnh báo tới đúng ảnh, xem khung dây cuboid và hộp 2D, rồi ghi nhận cặp khớp, lệch rõ hoặc chưa đủ căn cứ.

**Câu hỏi thực nghiệm.** Với cùng số xe được mở để kiểm tra, ưu tiên các cặp có IoU thấp giúp tìm thêm bao nhiêu cặp lệch so với chọn ngẫu nhiên? Ngân sách đề xuất là 10% số cặp đủ điều kiện chấm điểm. Trên tập ảnh gốc có kết luận độc lập của người duyệt, lấy cùng số lượng cặp cho hai cách chọn. Báo cáo số cặp lệch tìm thấy ở nhóm IoU thấp nhất và số kỳ vọng khi chọn ngẫu nhiên (số cặp được chọn nhân với tỷ lệ lệch trong tập so sánh). Ghi riêng số xe chuyển REVIEW để mentor thấy phạm vi áp dụng của kết quả.

**Bằng chứng cần bàn giao.** Pilot sẽ báo cáo precision, mismatch recall và ví dụ báo nhầm hoặc bỏ sót trên ảnh gốc. Thí nghiệm dịch, đổi kích thước và xoay cuboid sẽ cho biết độ nhạy với từng loại lỗi có kiểm soát. Phần kế thừa kỹ thuật rõ nhất là phép chiếu và IoU trong Fast-CLOCs. Đóng góp nhóm dự kiến chứng minh là giá trị của phép đo này đối với việc ưu tiên rà soát nhãn KITTI. Hiệu quả thực tế sẽ được xác định sau pilot.

## 2. Đọc dữ liệu

Ghép ba tệp theo cùng mã ảnh, ví dụ `training/image_2/000123.png`, `training/label_2/000123.txt` và `training/calib/000123.txt`. Giữ số dòng nhãn gốc làm mã đối tượng trong ảnh. Một dòng cung cấp cả hộp 2D và cuboid tương ứng. Lấy hộp 2D trực tiếp từ nhãn để làm tham chiếu. Nếu tự sinh hộp tham chiếu bằng chính phép chiếu đang kiểm thử, điểm khớp sẽ cao ngay cả khi phép chiếu sai.

| Trường | Cách sử dụng |
|---|---|
| type, truncated, occluded | Lọc Car, lưu mức cắt biên và che khuất. Bỏ qua vùng DontCare. |
| bbox | Bốn biên trái, trên, phải, dưới theo pixel trên ảnh gốc. |
| dimensions, location, rotation_y | Chiều cao h, rộng w, dài l theo mét. Vị trí là tâm mặt đáy trong hệ camera. Góc quay quanh trục Y tính bằng radian. |
| P2 | Ma trận chiếu 3 × 4 của camera màu trái. Cuboid trong label_2 đã ở hệ camera nên dùng trực tiếp với P2. Phép đổi từ hệ LiDAR chỉ cần khi đầu vào thực sự ở hệ LiDAR. |

Đối chiếu thứ tự trường và phép chiếu với devkit đi kèm dữ liệu. [KITTI Object Benchmark và devkit](https://www.cvlibs.net/datasets/kitti/eval_object.php?obj_benchmark=3d)

## 3. Từ cuboid đến cảnh báo

1. **Kiểm tra đầu vào.** Xác nhận ảnh và calibration đúng mã, số liệu hữu hạn, kích thước dương và hộp 2D có diện tích dương. Ghi mã ảnh cùng lý do cho dữ liệu thiếu hoặc hỏng.
2. **Dựng cuboid.** Trong hệ cục bộ, tám đỉnh là các tổ hợp của x = ±l/2, y thuộc {0, −h}, z = ±w/2. Quay các đỉnh quanh trục Y theo rotation_y, sau đó cộng location. Trong hệ camera KITTI, X hướng phải, Y hướng xuống, Z hướng trước.
3. **Chiếu lên ảnh gốc.** Với mỗi đỉnh, tính q = P2 · [X,Y,Z,1]ᵀ rồi lấy (u,v) = (q₁/q₃, q₂/q₃). Với bản đầu, chuyển đối tượng sang REVIEW nếu bất kỳ đỉnh nào ở sau hoặc sát mặt camera (Z ≤ 0,01 m), hoặc mẫu số không dương. Dựng hộp song song trục ảnh từ min/max của tám đỉnh chiếu. Cắt cả hai hộp theo cùng biên ảnh trước khi tính diện tích.
4. **Tính điểm.** Dùng IoU = diện tích giao / diện tích hợp của hai hộp. Điểm thuộc [0,1]. Ghi thêm sai lệch bốn biên theo pixel, lấy trung bình trị tuyệt đối của bốn hiệu tọa độ tương ứng. IoU giúp xếp hạng đối tượng, còn sai lệch biên giúp người xem đọc được độ lớn trên ảnh.
5. **Gán trạng thái.** Với xe nhìn rõ (occluded = 0, truncated = 0) và hai hộp hợp lệ sau cắt, gán FLAG nếu IoU < τ, còn lại gán PASS. Các ca che khuất, cắt biên, thiếu căn cứ hoặc hộp rỗng vào REVIEW, kèm lý do. Bỏ trống điểm khi hình học không hợp lệ. FLAG là yêu cầu xác minh.

**Giới hạn quan sát.** Đổi hướng xe 180° có thể giữ nguyên tập đỉnh và IoU. Một dòng KITTI chỉ có một nhãn lớp chung nên kiểm tra sai lớp cần nguồn 2D độc lập. Nếu nhiều xe trong ảnh cùng lệch một hướng, hãy kiểm tra mã ảnh, calibration và phép đổi tọa độ trước khi sửa từng nhãn.

## 4. Kiểm thử và đánh giá pilot

| Bước | Thực hiện | Kết quả cần lưu |
|---|---|---|
| Kiểm thử hình học | Dùng camera giả lập có tiêu cự 100 px, tâm ảnh (50,50), không tịnh tiến. Điểm (1,0,10) phải chiếu tới (60,50). Hai hộp trùng nhau có IoU = 1, hai hộp rời nhau có IoU = 0. So sánh thêm tám đỉnh trên một ảnh KITTI với hàm chiếu của devkit. | Tọa độ kỳ vọng, thực tế và ảnh vẽ 12 cạnh để phát hiện nhầm trục, tâm đáy hoặc camera. |
| Lập tập hiệu chỉnh và tập đánh giá | Chia theo cảnh/chuyến nếu có ánh xạ, tối thiểu theo mã ảnh trước khi tạo lỗi. Giữ ảnh gốc cùng mọi biến thể ở một tập. | Danh sách frame cố định và nguồn của từng biến thể. |
| Tạo lỗi kiểm soát | Trên cặp đã duyệt khớp, giữ nguyên hộp 2D rồi dịch cuboid ngang 0,25 / 0,5 / 1 m hoặc nhân kích thước với 0,8 / 1,2. Thử riêng lỗi xoay để thấy ca khó quan sát. Giữ mẫu sạch làm đối chứng. | Loại nhiễu, độ lớn, seed nếu lấy mẫu ngẫu nhiên và mức thay đổi trên ảnh. |
| Chọn ngưỡng | Trên tập hiệu chỉnh đã duyệt, quét các giá trị τ và chọn F1 cao nhất. Nếu hòa, chọn ngưỡng tạo ít cảnh báo hơn. Cố định τ trước khi chạy tập đánh giá. | Ngưỡng, TP, FP, FN và số cặp đã duyệt. |
| Đánh giá thực tế | Lấy mẫu ảnh gốc độc lập với điểm số. Người duyệt xem ảnh, cuboid chiếu và hộp 2D khi chưa thấy điểm, ghi khớp / lệch rõ / chưa đủ căn cứ. Ghi lý do, nhờ người thứ hai phân xử ca bất đồng. | Bảng kết quả trên ảnh gốc và bảng riêng cho lỗi nhân tạo theo loại, độ lớn. |

### Bàn giao và xác minh đáp án

| Công việc | Đầu vào | Đầu ra và điều kiện nghiệm thu |
|---|---|---|
| Tạo lỗi có kiểm soát | Cặp gốc đã được duyệt khớp và danh sách ảnh đã chia tập | Mỗi biến thể truy được về ảnh, dòng nhãn gốc, phép biến đổi và mức thay đổi. Giữ hộp 2D làm tham chiếu. Báo cáo tỷ lệ phát hiện theo từng loại và mức nhiễu. Một biến đổi 3D vẫn có thể cho hình chiếu giống ban đầu, chẳng hạn quay 180°. Ghi rõ các ca này khi diễn giải kết quả. |
| Xác minh cặp trên ảnh gốc | Mẫu ảnh chọn độc lập với IoU và trạng thái của công cụ | Người duyệt xem ảnh cùng hai nhãn, ghi kết luận và lý do trước khi mở điểm. Ví dụ, với xe nhìn rõ, hộp 2D bao xe nhưng cuboid chiếu sang xe bên cạnh là **lệch rõ**. Nếu che khuất khiến người duyệt chưa thể kết luận, ghi **chưa đủ căn cứ**. |
| Đối chiếu và tính recall | Bảng kết luận đã duyệt và bảng dự đoán ở ngưỡng đã cố định | Ghép theo mã ảnh và mã đối tượng, kiểm tra mỗi cặp có đúng một kết quả. Báo cáo số cặp lệch được FLAG trên tổng số cặp lệch đã xác nhận. Ghi riêng các kết quả trên lỗi tạo và ảnh gốc. |

**Ví dụ minh họa.** Giả sử người duyệt xác nhận 20 cặp lệch trên ảnh gốc. Công cụ trả FLAG cho 15 cặp, PASS cho 3 và REVIEW cho 2. Mismatch recall của cảnh báo tự động bằng 15/20 = 75%. Hai cặp REVIEW vẫn nằm trong mẫu số vì người duyệt đã xác nhận lệch. Ngược lại, cặp mang kết luận **chưa đủ căn cứ** của người duyệt được thống kê riêng và loại khỏi phép tính.

**Cách đọc kết quả.** Trên các cặp có kết luận của người duyệt, TP là cặp lệch được FLAG, FP là cặp khớp bị FLAG, FN là cặp lệch không được FLAG (kể cả REVIEW). Recall = TP/(TP+FN), precision = TP/(TP+FP), F1 = 2TP/(2TP+FP+FN). Ghi N/A nếu mẫu số bằng 0. Báo cáo số ca chưa đủ căn cứ, tỷ lệ REVIEW và kích thước mẫu bên cạnh các tỷ lệ. Nếu tập ảnh gốc chưa có ca lệch được xác nhận, chỉ báo cáo recall trên lỗi nhân tạo với nhãn nguồn rõ ràng.

**Reprojection error theo điểm.** Nếu mentor yêu cầu đúng chỉ số này, cần một tập có điểm ảnh tham chiếu được đánh dấu độc lập, biết rõ mỗi điểm ứng với đỉnh 3D nào. Đo khoảng cách Euclid theo pixel giữa từng đỉnh chiếu và điểm tham chiếu, rồi báo cáo trung vị và P90. Với dữ liệu chỉ có hộp, báo cáo IoU và sai lệch biên dưới đúng tên của chúng. Công cụ phát hiện lỗi không tự sửa cuboid, vì vậy tiêu chí cải tiến phù hợp là tăng recall ở cùng mức báo nhầm trên cùng tập đánh giá.

## 5. Sản phẩm và mốc nghiệm thu

| Mốc | Sản phẩm có thể kiểm tra |
|---|---|
| 1. Một ảnh | Ảnh gốc có chú giải cho hộp 2D, khung dây cuboid và hộp bao hình chiếu. Mỗi xe hiển thị mã dòng nhãn để truy ngược dữ liệu. |
| 2. Một lô ảnh | CSV có frame_id, object_id, iou, mean_edge_error_px, status, reason. Người dùng lọc FLAG, sắp IoU tăng dần và mở đúng ảnh. REVIEW có lý do cụ thể. |
| 3. Pilot | Chạy lại với cùng danh sách ảnh, cấu hình và ngưỡng cho cùng kết quả. Báo cáo có số đếm, chỉ số, ví dụ bắt đúng, báo nhầm và bỏ sót nếu quan sát được. |

## 6. Mở rộng và trao đổi với mentor

**Nhiều frame.** Dùng dữ liệu chuỗi có track ID, đối chiếu cùng xe qua các thời điểm sau khi tính đến chuyển động camera. Có thể thử phát hiện nhảy vị trí hoặc thay đổi kích thước đột ngột.

**Nhiều camera.** Với nuScenes hoặc nguồn tương đương, xác định camera nhìn thấy xe, timestamp, phép đổi hệ và nguồn tham chiếu 2D cho từng góc nhìn. Nếu dùng detector, lưu phiên bản và phân biệt lỗi phát hiện/ghép cặp với lỗi hình học.

**Ba quyết định cần thống nhất với mentor**

1. Với dự án, IoU và sai lệch biên có đáp ứng yêu cầu hình học, hay nhóm cần gán thêm điểm 2D để đo reprojection error?
2. Mục tiêu pilot ưu tiên bắt được nhiều lỗi hay giới hạn số cảnh báo mà người rà soát phải mở? Có tập sai lệch thực tế nào nhóm được phép dùng để đánh giá?
3. Sau khi nghiệm thu bản một ảnh, nhóm nên ưu tiên theo dõi nhiều frame hay đối chiếu nhiều camera?

