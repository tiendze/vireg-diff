# Báo cáo cuối: Ghép cặp điều khoản (A0–A4)

Thành viên: TV-Ghép cặp (imneit06) · Branch: `exp/phase8` · Ngày: 09/12/2026

> **Bản nháp.** File này do trưởng nhóm soạn từ commit và các báo cáo phase, theo quyết định làm hết Task 8.6 không chờ thành viên. TV-Ghép cặp cần đọc lại và sửa trước khi push. Báo cáo Phase 3 (`3-matching.md`) chưa được viết, nên phần phương pháp dưới đây lấy từ code và `docs/report/5-evaluation.md` mục 5.2.

Số test lấy từ `docs/report/tables.md` (chấm một lần sau tag `config-freeze`, commit `d873d0b`). Con trỏ dạng `tables.md › <mục> › <config>/<subset>/<cột>`. Số dev lấy từ `docs/report/tables-dev.md`.

## 1. Vai trò và phần việc

| Phần việc | Commit | Tác giả (git) |
|---|---|---|
| A0 (theo số hiệu), BM25, dense retrieval | `1ea65ce` | imneit06 |
| RRF và reranker | `bfec585` | imneit06 |
| Dựng cặp từ ứng viên, nối A0–A4 vào CLI | `36f9429` | imneit06 |
| Chỉnh ngưỡng A4 (`vireg/matching/tune.py`), sửa quyền ghi cache trên Windows | `f0d5721` | imneit06 |
| Kết quả A0–A4 trên dev (p1–p3) | `b273e7c` | imneit06 |
| Reranker dùng chữ của Khoản không kèm tiêu đề Điều; ngưỡng 0.95 | `deaf255` | tiendze |
| Mở rộng A0–A4 sang p1–p5, chỉnh lại ngưỡng A4 = 0.96 trên dev 50 dòng | `0354a6f` | tiendze |
| Kết quả A0–A4 trên test | `adb5ab8` (có `Co-authored-by: imneit06`) | tiendze |

Ghi chú: `5-evaluation.md` mục 5.2 ghi việc mở rộng sang p1–p5 và chỉnh ngưỡng 0.96 là của TV-Ghép cặp; commit `0354a6f` do tiendze tạo. Lượt chấm test do trưởng nhóm chạy: chỉ chạy `evaluate` trên `pairs.jsonl` đã commit, vì code ghép không đổi từ lúc đó (thông điệp commit `adb5ab8`).

## 2. Phương pháp

Đơn vị ghép là Khoản (và Điều không có Khoản), quyết định D1. Mỗi đơn vị cũ được xếp hạng các đơn vị mới, rồi `assemble_pairs` dựng cặp.

| Config | Cách xếp hạng | Code |
|---|---|---|
| A0 | Ghép theo số hiệu (ở mức Điều thì thêm tiêu đề); một ứng viên mỗi node | `vireg/matching/a0.py` |
| A1 | BM25 trên văn bản đã tách từ bằng pyvi | `bm25.py`, `tokenize.py` |
| A2 | Cosine của embedding `BAAI/bge-m3` (có cache embedding trên đĩa) | `dense.py` |
| A3 | Reciprocal Rank Fusion của A1 và A2, `rrf_k` = 60 | `fusion.py` |
| A4 | Chấm lại `top_k` = 5 ứng viên của A3 bằng `BAAI/bge-reranker-v2-m3`, bỏ cặp hạng 1 có điểm dưới ngưỡng 0.96 | `rerank.py` |

**Dựng cặp** (`vireg/matching/assemble.py`): mỗi node cũ nhận ứng viên hạng 1 (A4: chỉ khi điểm ≥ ngưỡng); nhiều node cũ cùng chọn một node mới thì thành một cặp gộp; node cũ chọn một mình thì được thêm tối đa một ứng viên hạng 2 để biểu diễn ca tách (khi ứng viên đó chưa ai nhận và node này có điểm cao nhất với nó). Node cũ không có cặp thành `DELETED`, node mới không ai nhận thành `ADDED`.

**Chỉnh ngưỡng A4** (`python -m vireg.matching.tune --config configs/a4.yaml --grid 0.05:0.99:0.01`, chỉ đọc dòng dev, `5-evaluation.md` mục 5.2):

| Ngưỡng | 0.05–0.47 | 0.75–0.85 | 0.93 | 0.94 | 0.95 | **0.96** | 0.97 | 0.98 | 0.99 |
|---|---|---|---|---|---|---|---|---|---|
| F1 mức cặp (dev 50) | 0.540 | 0.594 | 0.629 | 0.654 | 0.648 | **0.697** | 0.685 | 0.649 | 0.559 |

## 3. Bảng số liệu (test, 510 dòng gold)

Nguồn: `tables.md › Ghép cặp › a0..a4/{all,easy,hard}`.

| config | subset | R@1 | R@3 | R@5 | MRR | P | R | F1 |
|---|---|---|---|---|---|---|---|---|
| a0 | all | 0.300 | 0.300 | 0.300 | 0.300 | 0.351 | 0.406 | 0.377 |
| a0 | easy | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| a0 | hard | 0.020 | 0.020 | 0.020 | 0.020 | 0.220 | 0.263 | 0.240 |
| a1 | all | 0.896 | 0.957 | 0.974 | 0.927 | 0.766 | 0.720 | 0.742 |
| a1 | easy | 0.970 | 1.000 | 1.000 | 0.983 | 0.909 | 0.909 | 0.909 |
| a1 | hard | 0.867 | 0.940 | 0.964 | 0.904 | 0.718 | 0.674 | 0.695 |
| a2 | all | 0.885 | 0.948 | 0.986 | 0.922 | 0.780 | 0.724 | 0.751 |
| a2 | easy | 0.980 | 1.000 | 1.000 | 0.987 | 0.929 | 0.929 | 0.929 |
| a2 | hard | 0.847 | 0.927 | 0.980 | 0.896 | 0.733 | 0.674 | 0.702 |
| a3 | all | 0.908 | 0.957 | 0.986 | 0.936 | 0.778 | 0.722 | 0.749 |
| a3 | easy | 0.970 | 1.000 | 1.000 | 0.983 | 0.930 | 0.939 | 0.935 |
| a3 | hard | 0.883 | 0.940 | 0.980 | 0.917 | 0.729 | 0.669 | 0.698 |
| a4 | all | 0.836 | 0.951 | 0.986 | 0.894 | 0.645 | 0.716 | 0.678 |
| a4 | easy | 0.970 | 1.000 | 1.000 | 0.981 | 0.873 | 0.899 | 0.886 |
| a4 | hard | 0.782 | 0.931 | 0.980 | 0.859 | 0.591 | 0.672 | 0.629 |

### 3.1. Dev so với test (F1 mức cặp, subset all)

| Config | Dev (50 dòng, `tables-dev.md`) | Test (510 dòng, `tables.md`) |
|---|---|---|
| a0 | 0.317 | 0.377 |
| a1 | 0.529 | 0.742 |
| a2 | 0.620 | 0.751 |
| a3 | 0.540 | 0.749 |
| a4 | **0.697** | 0.678 |

### 3.2. Ảnh hưởng của ghép cặp lên phân loại (test, macro-F1 subset all)

| Phân loại | Cặp gold (oracle) | Cặp của A4 (`*_e2e`) | Con trỏ |
|---|---|---|---|
| C0 (luật) | 0.451 | 0.429 | `tables.md › Phân loại › c0/all`, `c0_e2e/all` |
| C1 (zero-shot) | 0.546 | 0.495 | `c1/all`, `c1_e2e/all` |
| C2 (few-shot + CoT) | 0.602 | 0.521 | `c2/all`, `c2_e2e/all` |

## 4. Phân tích

- **Retrieval giải quyết bài toán đổi số hiệu.** Trên tập khó, A0 có R@1 0.020 và F1 0.240; mọi phương án A1–A4 có R@1 từ 0.782 đến 0.883 và F1 từ 0.629 đến 0.702. Trên tập dễ (số hiệu giữ nguyên) A0 vẫn tốt nhất (F1 1.000).
- **Sinh ứng viên không phải nút thắt.** R@5 của A1–A4 từ 0.974 đến 0.986. Khoảng cách từ R@5 xuống F1 (khoảng 0.68–0.75) nằm ở bước dựng cặp: tách/gộp chỉ đúng khi trùng hoàn toàn gold, và quyết định "không có cặp".
- **A4 không giữ được vị trí tốt nhất trên test (kết quả âm).** A4 tốt nhất trên dev (0.697) nên được chọn cho B2/Full. Trên test A4 thấp nhất trong A1–A4 (0.678, so với A1 0.742, A2 0.751, A3 0.749). Ngưỡng 0.96 được chỉnh trên 50 dòng dev, đỉnh F1 rất nhọn (0.95 → 0.648; 0.96 → 0.697; 0.97 → 0.685), và `5-evaluation.md` đã cảnh báo đỉnh này có thể không giữ được. Kết quả test phù hợp với khả năng ngưỡng quá khớp dev, nhưng nhóm chưa tách riêng nguyên nhân. Cấu hình đã khóa nên không chỉnh lại trên test.
- **A1, A2, A3 chênh nhau dưới 0.01 F1 trên test.** Với độ tin cậy của gold (mục 5), không nên coi khác biệt này là có ý nghĩa.
- **Dev 50 dòng đánh giá sai thứ tự.** Trên dev A1 (0.529) và A3 (0.540) thua A2 (0.620) khá xa; trên test ba phương án gần như bằng nhau. Dev quá nhỏ để xếp hạng các phương án gần nhau.
- **Lỗi ghép là nguồn lỗi lớn nhất của Full.** Ghép bằng A4 thay cặp gold làm macro-F1 của C2 giảm từ 0.602 xuống 0.521 (mục 3.2). Trong ma trận nhầm lẫn của Full trên test, 145 trong 218 dòng sai nhãn là `NO_MATCH` (`runs/full/metrics.json`, `classification.all.confusion`). Mẫu 30 ca sai (`docs/report/error-sample.csv`) cho tỷ lệ tương tự: 20/30 ca có nguyên nhân tự động là "ghép".

## 5. Hạn chế

- Ngưỡng A4 chỉnh trên 50 dòng dev; dev không đủ để chọn giữa các phương án gần nhau.
- F1 mức cặp chỉ tính đúng khi cặp tách/gộp trùng hoàn toàn gold; ghép đúng một phần vẫn bị tính sai.
- `assemble_pairs` chỉ cho thêm một ứng viên cho ca tách và không biểu diễn được ca vừa tách vừa gộp.
- Gold do Claude gán trước rồi người duyệt; độ tin cậy của gold test chưa được đo (`docs/report/final/tv-du-lieu.md` mục 5). Các khác biệt nhỏ cần đọc với sai số lớn.

## 6. Cách chạy lại

| Bước | Lệnh | Input | Output |
|---|---|---|---|
| Ghép | `python -m vireg run --config configs/aN.yaml --stage match` (N = 0..4; A2–A4 cần tải `bge-m3`/`bge-reranker-v2-m3`, là lệnh nặng) | `data/parsed/<cặp>/{old,new}.tree.json` | `runs/aN/<cặp>/pairs.jsonl` (`Pair`) |
| Chỉnh ngưỡng (chỉ dev; config nay đã khóa) | `python -m vireg.matching.tune --config configs/a4.yaml --grid 0.05:0.99:0.01` | cây, gold dev, điểm retrieval đã cache | F1 theo ngưỡng |
| Chấm | `python -m vireg run --config configs/aN.yaml --stage evaluate` | `runs/aN/<cặp>/pairs.jsonl` (đã commit), gold test | `runs/aN/metrics.json` |
| Bảng | `python -m vireg report --configs a0 a1 a2 a3 a4 --out <file.md>` | `runs/aN/metrics.json` | bảng markdown |
