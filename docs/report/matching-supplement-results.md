# Kết quả test bổ sung: Coverage và √IDF

Hai cấu hình được khóa trước khi chấm tại commit `5ff3643`. Lượt này dùng 510 cặp gold test trên p1–p5. Cây văn bản lấy từ `17191be` và bảng điểm A4 từ `4b82e34`. Mỗi biến thể chạy qua `match` và `evaluate` một lần trong thư mục thực nghiệm riêng. Mốc A4 lấy từ kết quả Phase 8 đã công bố. [Cấu hình đã khóa](matching-supplement-freeze.md) · [Bảng Phase 8](tables.md)

## Kết quả ghép cặp

| Cấu hình | Precision | Recall | F1 | F1 ca khó | Cặp gold khớp |
|---|---:|---:|---:|---:|---:|
| A4 (Phase 8) | 64,49% | 71,57% | 67,84% | 62,87% | 365/510 |
| A4 Coverage | 70,03% | 80,20% | 74,77% | 70,55% | 409/510 |
| A4 Coverage + √IDF | 69,85% | 80,39% | 74,75% | 70,68% | 410/510 |

Ba cấu hình dùng cùng ứng viên. Audit xác nhận cả ID, hạng và điểm của ứng viên đều giống nhau. Recall@5 là **98,56%**, MRR là **0,894** trên toàn tập. So với A4, Coverage thường tăng F1 **6,93 điểm phần trăm**. Thêm √IDF đạt F1 gần như ngang Coverage thường, thấp hơn **0,02 điểm phần trăm**, dù khớp thêm một cặp gold và có thêm ba dự đoán trong phạm vi chấm. A2 vẫn có F1 **75,08%** trong bảng Phase 8, cao hơn cả hai biến thể Coverage trong lượt bổ sung.

## Các cặp khớp theo loại

| Loại cặp trong gold | A4 | A4 Coverage | A4 Coverage + √IDF |
|---|---:|---:|---:|
| 1–1 | 176/257 | 204/257 | 203/257 |
| Tách | 1/15 | 2/15 | 2/15 |
| Gộp | 8/27 | 8/27 | 8/27 |
| Thêm mới | 147/173 | 165/173 | 164/173 |
| Bãi bỏ | 33/38 | 30/38 | 33/38 |

| Cặp văn bản | A4 | A4 Coverage | A4 Coverage + √IDF |
|---|---:|---:|---:|
| p1 | 62/101 | 68/101 | 69/101 |
| p2 | 76/84 | 83/84 | 83/84 |
| p3 | 96/138 | 110/138 | 110/138 |
| p4 | 63/95 | 71/95 | 71/95 |
| p5 | 68/92 | 77/92 | 77/92 |

- **Coverage so với A4:** sửa 52 cặp và mất 8 cặp A4 vốn ghép đúng, tổng cộng thêm 44. Mức tăng chủ yếu ở ghép 1–1 và nhận đúng Khoản thêm mới. Gộp đúng vẫn là 8/27, với hai ca sửa được và hai ca mất. Tách đúng tăng từ 1/15 lên 2/15.
- **√IDF so với Coverage thường:** sửa 3 ca bãi bỏ và mất 2 ca vốn đúng, gồm một ca thêm mới và một ca 1–1. Cả năm thay đổi đều ở p1. Ví dụ √IDF nhận lại đúng ca bãi bỏ `p1@old/d28/k3|-`, nhưng mất cặp `p1@old/d1/k1|p1@new/d1/k1`. Cả hai biến thể vẫn sai 19/27 ca gộp và 13/15 ca tách.
- Mức tăng của √IDF trên dev không lặp lại ở F1 test. Đây là đánh giá riêng bước matching; tác động tới phân loại và kiểm chứng chưa được đo.

Metrics gốc: [A4](../../runs/a4/metrics.json) · [Coverage](../../runs/a4_coverage/metrics.json) · [Coverage + √IDF](../../runs/a4_coverage_idf/metrics.json).
