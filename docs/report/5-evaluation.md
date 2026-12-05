# Báo cáo Phase 5: Đánh giá, chia dev/test, kappa và baseline B0

Người làm: trưởng nhóm · Branch: `feat/eval` · Cập nhật: 05/12/2026

## 1. Tóm tắt

| Task | Nội dung | Commit |
|---|---|---|
| 5.1 | Heuristic B0 (dùng lại làm C0), `configs/b0.yaml` | `0e9c50e` |
| 5.2 | `load_gold`, chia dev/test phân tầng (`vireg.eval.split`) | `5d20bac`, `3ccac89` |
| 5.3 | Cohen's kappa ghép cặp và nhãn, danh sách bất đồng (`vireg.eval.kappa`) | `fd3b400` |
| 5.4 | Metric ghép cặp: Recall@k, MRR, P/R/F1 mức cặp | `8f12775` |
| 5.5 | Metric phân loại, phát hiện, gián tiếp, trích dẫn, vận hành | `8c90fb0` |
| 5.6 | Stage `evaluate` (`runs/<cfg>/metrics.json`) và lệnh `report` | `2e02fe1` |
| 5.7 | Lấy mẫu ca sai để phân tích lỗi (`vireg.eval.errors`) | `2de39c9` |
| Review toàn branch | 5 lỗi Important + 4 lỗi nhỏ đã sửa | `750dd6d` |
| 5.8 (code) | Metric phát hiện theo node; `obligations` công khai; `b0.yaml` mức Khoản, p1–p5; `kappa` gộp nhiều cặp văn bản | `a5a4c96`, `fd4021c`, `b858ba3`, `089e4cb` |
| 5.8 (dữ liệu) | Chia dev/test một lần, chạy B0 trên dev | `d3192d3` + commit báo cáo này |

Kiểm tra: `python -m pytest -q -W error` → 374 passed; `ruff check .` sạch. **Chưa chạy đánh giá trên test** (theo quy tắc: chỉ chạy test khi đã chốt cấu hình).

## 2. Định nghĩa metric

Mọi hàm metric là hàm thuần, nhận đúng các dòng gold cần chấm. Stage `evaluate` chỉ đưa vào các dòng gold có `split == cfg.split`; dòng `split = None` không bao giờ được chấm. Mỗi nhóm metric có ba tập con: `all`, `easy`, `hard` (riêng `ops` chỉ có `all`). Giá trị không xác định (mẫu số 0) là `nan` trong Python, ghi `null` trong `metrics.json`, hiện `—` trong bảng.

### 2.1. Ghép cặp (`vireg/eval/match_metrics.py`)
- **Recall@k, MRR:** đơn vị là (dòng gold có cả hai bên, mỗi `old_id` của dòng). Hạng = `Candidate.rank` nhỏ nhất (bắt đầu từ 1) trong mọi cặp dự đoán có `candidate.old_id` đó và `new_id` thuộc `new_ids` của dòng gold. Không có thì là trượt (MRR đóng góp 0).
- **P/R/F1 mức cặp:** G = tập `pair_id` gold; P = tập `pair_id` dự đoán có ít nhất một node thuộc các dòng gold đang chấm; TP = |P ∩ G|. Cặp tách/gộp chỉ đúng khi trùng hoàn toàn.
- A0 chỉ có một ứng viên mỗi node, nên R@1 = R@3 = R@5.

### 2.2. Phân loại (`vireg/eval/metrics.py`)
- **Nối dự đoán với gold (quy tắc G5):** với mỗi dòng gold, nhãn dự đoán là:
  - `labels[0]` của Change cùng `pair_id` (Change trùng `pair_id` thì lấy cái đầu; số Change trùng ghi ở `n_duplicate_changes`); `labels` rỗng → `ERROR`.
  - Không có Change cùng `pair_id` và không Change nào nhắc tới node của dòng → `UNCHANGED` (UNCHANGED ngầm định, cho B1).
  - Còn lại → `NO_MATCH`, tính là sai và vẫn nằm trong mẫu số.
  - Ngoại lệ: cặp văn bản có Change lỗi không mang id (lượt B1 hỏng) → mọi dòng không có Change riêng là `ERROR`.
- **macro-F1:** trên `labels[0]`, chỉ trên các lớp có trong gold của tập đang chấm, `zero_division = 0`. Kèm F1 từng lớp và ma trận nhầm lẫn 12×12 (10 nhãn + `NO_MATCH` + `ERROR`).
- **coarse_accuracy:** độ chính xác của nhãn chính sau khi gộp mọi `MODIFIED_*` thành `MODIFIED` (dùng cho tập nhiễu G4 và trường hợp phải gộp lớp con).

### 2.3. Phát hiện thay đổi
- **Theo cặp (G5, giữ nguyên):** gold dương khi `labels[0] != UNCHANGED`; dự đoán dương khi nhãn dự đoán ∉ {UNCHANGED, NO_MATCH, ERROR}. Hệ thống gom Khoản khác gold (như B1) gần như luôn bị `NO_MATCH`.
- **Theo node (thêm ở 5.8, áp dụng giống nhau cho mọi config có phân loại):**
  - Đơn vị: mọi node id trong `old_ids + new_ids` của các dòng gold đang chấm (`n_nodes`).
  - Node gold dương khi dòng gold chứa nó có `labels[0] != UNCHANGED`.
  - Node dự đoán dương khi có ít nhất một Change chứa node đó với `labels` không rỗng và `labels[0] != UNCHANGED`. Change lỗi (`labels = []`) không làm node dương; node không Change nào nhắc tới là âm.
  - Node xuất hiện trong Change nhưng không thuộc dòng gold đang chấm thì bỏ qua (giữ phạm vi dev/test, không phạt thay đổi bịa ngoài gold).
  - TP = node vừa gold dương vừa dự đoán dương; Precision = TP / số node dự đoán dương; Recall = TP / số node gold dương; F1 = 2PR / (P + R).
  - **Hạn chế:** metric này không xét Change có đúng cặp hay đúng nhãn không. Hệ thống báo "có thay đổi" ở mọi node sẽ có recall 1; phải đọc cùng precision (nhất là trên tập easy có nhiều node UNCHANGED).

### 2.4. Gián tiếp, trích dẫn, vận hành
- **Gián tiếp:** chỉ trên dòng gold có `has_crossref`. Gold dương khi `indirect = true`; dự đoán dương khi Change ứng với dòng có `indirect = true` (không có Change → âm). Ca gián tiếp qua "Giải thích từ ngữ" chỉ được chấm nếu người gán bật `has_crossref`.
- **Trích dẫn:** chấm mọi Change có node thuộc các dòng gold đang chấm. Hợp lệ khi `char_start >= 0`, `quote` không rỗng và `tree.text[char_start:char_end] == quote`. Không phạt Change thiếu trích dẫn, nên phải đọc cùng `n`.
- **Vận hành:** cộng mọi `llm_calls.*.jsonl` của config: số lần gọi, số lần trúng cache, số lỗi, token vào/ra, latency tổng/trung bình. Token tính cả lần trúng cache (chi phí gốc).

## 3. Gold: kappa và hạn chế của quy trình

### 3.1. Kappa trên 30 cặp gán thử
Hai người (thuan, xtien) gán độc lập 30 hàng thử (p1–p3) theo hướng dẫn v1, file `gold/<dp>/annotators/<tên>.jsonl`. Lệnh: `python -m vireg.eval.kappa --doc-pair p1 p2 p3 --a thuan --b xtien --out <csv>`.

| Phạm vi | Kappa ghép cặp (số node) | Kappa nhãn (số cặp chung) | Node chỉ thuan / chỉ xtien có | Số dòng bất đồng |
|---|---|---|---|---|
| p1 | −0,024 (16) | không tính được (0 cặp chung) | 2 / 3 | 15 |
| p2 | 1,000 (18) | 0,591 (9) | 0 / 0 | 2 |
| p3 | 0,314 (23) | 0,000 (4) | 2 / 5 | 15 |
| **Gộp p1–p3** | **0,441 (57)** | **0,395 (13)** | 4 / 8 | 32 |

- Kappa ghép cặp: mỗi node (cũ và mới) của một trong hai người là một đơn vị; nhãn của đơn vị là `pair_id` của cặp chứa nó, `-` nếu người đó không ghép. Node chỉ một người có bị tính là bất đồng.
- Kappa nhãn: trên các `pair_id` cả hai cùng có, dùng `labels[0]`. Hai bản giống hệt nhau thì quy ước bằng 1,0 (sklearn trả `nan` khi chỉ có một nhãn).
- Báo cáo Phase 1 ghi kappa nhãn 0,20 tính theo hàng (30 hàng, kể cả hàng ghép khác nhau) và 0,37 trên 16 hàng ghép giống nhau. Con số 0,395 ở trên tính theo cặp chung (13 cặp) nên gần với 0,37. Ba cách tính khác đơn vị, không so trực tiếp.
- Đồng thuận thấp, nhất là ở p1 (không cặp nào ghép giống nhau). Sau buổi họp nhóm đã chốt luật L1–L8 (hướng dẫn v2); chưa có kappa đo lại sau v2.

### 3.2. Hạn chế của quy trình xây dựng gold (phải nêu trong báo cáo cuối)
- **Gold không do hai người gán độc lập.** 402 hàng gán đầy đủ do Claude gán trước rồi người duyệt (TV-Dữ liệu); 23/30 hàng gán thử do Claude chốt dựa trên hai bản gán độc lập. Spec coi "nhãn gold do LLM gán" là phản mục tiêu; nhóm đã quyết định làm vậy vì thời gian và ghi lại ở báo cáo Phase 1.
- **Kappa chỉ có trên 30 hàng thử, trước khi chốt hướng dẫn v2**, không phải khoảng 100 cặp gán kép như kế hoạch. Không có số đo độ tin cậy cho 530 cặp còn lại.
- **Nguy cơ thiên lệch:** bộ phân loại là Qwen, không phải Claude, nên không tự chấm nhãn của chính mình; nhưng gold có thể mang thói quen gán của Claude.
- **Phân bố lệch:** gold không có cặp nào nhãn chính `MODIFIED_OBLIGATION`, rất ít `MODIFIED_NUMBER`. Dev chỉ có 1 dòng `REWORDED`.
- **Rò rỉ mềm:** báo cáo Phase 1 đã công bố phân bố nhãn của toàn bộ gold (gồm phần nay là test) trước khi chia. Không có prompt nào chọn theo nhãn test, nhưng phân bố tổng (ví dụ "không có OBLIGATION") đã được biết.

## 4. Chia dev/test (Task 5.2, chạy một lần ngày 05/12)

### 4.1. Kiểm tra rò rỉ trước khi chia
Mọi node/cặp đã dùng để chỉnh hệ thống phải nằm trong dev:
- 53 id trong `gold/trial_node_ids.txt` đều thuộc 24 dòng dev có sẵn.
- 3 cặp few-shot của C2 (`configs/fewshot/c2.yaml`) đều là dev.
- Chỉnh ngưỡng A4 (`vireg/matching/tune.py`) và chỉnh prompt Phase 4 chỉ đọc dòng dev (code chặn bằng `split == "dev"` và `LeakError`).
- Thêm 5 node đã dùng trong vòng gán thử nhưng chưa có trong danh sách ép: `p1@old/d10/k2` (nằm trong cặp gộp dev) và 4 node có trong file gán độc lập của thuan (`p1@new/d15/k1`, `p1@new/d7/k3`, `p3@new/d2/k1`, `p3@new/d2/k2`). Hướng dẫn v2 được viết dựa trên các hàng này, nên ép vào dev cho chắc.
- Danh sách ép cuối cùng: `gold/split_force_dev_nodes.txt` (58 node).

### 4.2. Lệnh và kết quả
```
python -m vireg.eval.split --doc-pairs p1 p2 p3 p4 p5 --dev-size 50 --seed 2026 --force-dev-nodes gold/split_force_dev_nodes.txt
```
Output lưu ở `gold/split_log.txt`. Lệnh chỉ đổi trường `split` của các dòng `split = None` (đã kiểm: mọi trường khác giữ nguyên, 24 dòng dev cũ giữ dev).

| Cặp | easy dev / test | hard dev / test | Tổng dev / test |
|---|---|---|---|
| p1 | 0 / 2 | 11 / 99 | 11 / 101 |
| p2 | 10 / 72 | 3 / 12 | 13 / 84 |
| p3 | 2 / 0 | 16 / 138 | 18 / 138 |
| p4 | 0 / 4 | 4 / 91 | 4 / 95 |
| p5 | 1 / 21 | 3 / 71 | 4 / 92 |
| **Tổng** | 13 / 99 | 37 / 411 | **50 / 510** |

Sau khi chia: không node nào trong danh sách ép nằm ở dòng test. Nhãn chính của dev: CONDITION 14, ADDED 11, UNCHANGED 10, SCOPE 8, DELETED 3, MOVED 2, DEADLINE 1, REWORDED 1.

**Không chạy lại lệnh này.** Chia lại sau khi đã xem dev là rò rỉ. Nếu phải import lại gold, giữ nguyên trường `split`.

## 5. B0 trên dev

Config `configs/b0.yaml`: A0 (ghép theo số hiệu Khoản) + C0 (heuristic), mức Khoản, p1–p5, `split: dev`. Không gọi LLM. Stage verify (Phase 6) chưa có nên chạy từng stage:
```
python -m vireg run --config configs/b0.yaml --stage match
python -m vireg run --config configs/b0.yaml --stage classify
python -m vireg run --config configs/b0.yaml --stage evaluate
python -m vireg report --configs b0 --out <file.md>
```
Kết quả: `runs/b0/metrics.json` (50 dòng gold dev). Cột `n_gold` là số dòng của cả split, lặp lại ở dòng easy/hard.

#### Ghép cặp

| config | subset | split | n_gold | R@1 | R@3 | R@5 | MRR | P | R | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b0 | all | dev | 50 | 0.386 | 0.386 | 0.386 | 0.386 | 0.263 | 0.400 | 0.317 |
| b0 | easy | dev | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| b0 | hard | dev | 50 | 0.129 | 0.129 | 0.129 | 0.129 | 0.111 | 0.189 | 0.140 |

#### Phân loại

| config | subset | split | n_gold | macro-F1 | coarse_acc | F1_REWORDED |
| --- | --- | --- | --- | --- | --- | --- |
| b0 | all | dev | 50 | 0.261 | 0.260 | 0.000 |
| b0 | easy | dev | 50 | 0.222 | 0.462 | — |
| b0 | hard | dev | 50 | 0.204 | 0.189 | 0.000 |

#### Phát hiện, trích dẫn, chi phí

| config | subset | split | n_gold | det_R | det_P | node_P | node_R | node_F1 | cit_valid | cit_n | n_calls | prompt_tok | completion_tok | latency_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b0 | all | dev | 50 | 0.250 | 0.667 | 0.885 | 1.000 | 0.939 | 1.000 | 135 | 0 | 0 | 0 | 0 |
| b0 | easy | dev | 50 | 1.000 | 0.375 | 0.375 | 1.000 | 0.545 | 1.000 | 26 | — | — | — | — |
| b0 | hard | dev | 50 | 0.189 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 109 | — | — | — | — |

#### Gián tiếp

| config | subset | split | n_gold | n | R | P |
| --- | --- | --- | --- | --- | --- | --- |
| b0 | all | dev | 50 | 7 | 0.000 | 0.000 |
| b0 | easy | dev | 50 | 1 | 0.000 | 0.000 |
| b0 | hard | dev | 50 | 6 | — | — |

**Nhận xét:**
- **Ghép theo số hiệu hỏng ở tập khó.** 30/50 dòng dev là `NO_MATCH`: A0 ghép Khoản cùng số ở hai bản, trong khi tập khó là các Khoản đổi số, tách, gộp. Tập easy ghép đúng 100%.
- **Phân loại yếu:** macro-F1 0,261. Không lớp `MODIFIED_*` nào đúng: luật số và luật từ chỉ mức bắt buộc không bắt được đổi điều kiện/phạm vi, và 5/10 dòng UNCHANGED bị đẩy sang REWORDED (câu chữ khác nhưng gold coi là giữ nghĩa; báo cáo Phase 4 ghi nhận các ca chỉ sửa chính tả, dấu ở p2). F1 lớp REWORDED = 0 (dev chỉ có 1 dòng REWORDED). Đây là bằng chứng cho câu "sao không dùng diff?", cần xác nhận lại trên test.
- **Luật số gán tràn lan:** trên toàn bộ 627 cặp A0, B0 gán `MODIFIED_NUMBER` cho 188 cặp, trong khi gold dev không có dòng NUMBER nào. Luật đếm mọi con số, kể cả số trong dẫn chiếu ("khoản 1 Điều 3"); chưa đo riêng phần này gây ra bao nhiêu ca (giữ đúng kế hoạch theo quyết định ở 5.1).
- **Phát hiện theo node** cao (P 0,885, R 1,0) vì B0 báo "có thay đổi" ở gần như mọi node đã đổi số hoặc thêm/xóa. Trên tập easy, precision theo node chỉ 0,375, cho thấy B0 báo nhầm nhiều node không đổi. Xem hạn chế ở mục 2.3.
- Trích dẫn hợp lệ 100% vì C0 trích toàn thân node.

### 5.1. Các config Phase 4 chấm lại trên dev 50 dòng

Báo cáo Phase 4 chấm trên 24 dòng dev cũ. Sau khi chia split, C1/C2/B1 chỉ cần chạy lại `evaluate` (Change của C1/C2 đã phủ cả 560 cặp gold; B1 xử lý cả văn bản), không gọi lại LLM. C0 chạy lại `classify` (không có LLM) rồi `evaluate`. Bảng đầy đủ (gồm easy/hard, trích dẫn, token): `docs/report/tables-dev.md`, sinh bằng `python -m vireg report --configs a0 a1 a2 a3 a4 b0 c0 c0_e2e c1 c2 b1 --out docs/report/tables-dev.md`.

| Config | macro-F1 (24 dòng, báo cáo Phase 4) | macro-F1 (50 dòng) | coarse acc | Phát hiện G5 P / R | Phát hiện theo node P / R / F1 | Trích dẫn hợp lệ (n) |
|---|---|---|---|---|---|---|
| B0 (A0 + C0) | — | 0,261 | 0,260 | 0,667 / 0,250 | 0,885 / 1,000 / 0,939 | 1,000 (135) |
| C0 (oracle) | 0,375 | 0,483 | 0,840 | 0,889 / 1,000 | 0,885 / 1,000 / 0,939 | 1,000 (97) |
| C1 (oracle) | 0,562 | 0,534 | 0,860 | 0,889 / 1,000 | 0,885 / 1,000 / 0,939 | 0,944 (90) |
| C2 (oracle) | 0,849 | 0,615 | 0,960 | 1,000 / 1,000 | 1,000 / 1,000 / 1,000 | 0,871 (93) |
| B1 (14B, cả văn bản) | 0,208 | 0,094 | 0,180 | 0,000 / 0,000 | 0,923 / 0,312 / 0,466 | 0,329 (85) |

F1 từng lớp trên dev 50 dòng (lớp có trong gold dev):

| Config | ADDED | DELETED | MOVED | REWORDED | CONDITION | SCOPE | DEADLINE | UNCHANGED |
|---|---|---|---|---|---|---|---|---|
| C0 | 1,00 | 1,00 | 1,00 | 0,20 | 0,00 | 0,00 | 0,00 | 0,67 |
| C1 | 1,00 | 1,00 | 1,00 | 0,00 | 0,22 | 0,38 | 0,00 | 0,67 |
| C2 | 1,00 | 1,00 | 0,80 | 0,00 | 0,45 | 0,67 | 0,00 | 1,00 |
| B1 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 | 0,75 |

**Nhận xét:**
- **Thứ tự C2 > C1 > C0 giữ nguyên, nhưng khoảng cách hẹp lại.** macro-F1 của C2 giảm từ 0,849 (24 dòng) xuống 0,615 (50 dòng). 24 dòng cũ là tập đã dùng để chỉnh prompt v2, nên số cũ lạc quan; 26 dòng mới chưa từng dùng để chỉnh. Ba cặp few-shot của C2 vẫn nằm trong dev 50 dòng.
- **ADDED, DELETED, MOVED gần như luôn đúng** vì do luật quyết định ở chế độ oracle (cặp lấy từ gold). Điểm khác nhau giữa các phương pháp nằm ở các lớp `MODIFIED_*`, REWORDED và UNCHANGED.
- **Lớp khó:** `MODIFIED_DEADLINE` và `REWORDED` (mỗi lớp 1 dòng dev) đều 0 ở C1/C2; F1 từng lớp trên 1 dòng không có ý nghĩa thống kê.
- **B1:** theo G5 vẫn là 0/0 (không `pair_id` nào trùng gold). Theo node: precision 0,923, recall 0,312. B1 báo đúng phần lớn những node nó nhắc tới, nhưng bỏ sót khoảng 2/3 số node có thay đổi. Đây là bằng chứng cho câu "sao không đưa hết cho LLM?", cần xác nhận trên test với Full.
- **Phát hiện theo node của C0/C1 bằng B0** (0,885 / 1,0): chỉ số này chỉ xét "có thay đổi hay không" trên từng node, và cả ba đều báo thay đổi ở gần như mọi node. Precision theo node trên tập easy chỉ 0,375 vì ba phương pháp đều đẩy các cặp chỉ khác chính tả sang REWORDED; riêng C2 đúng hết nhờ ví dụ few-shot "chỉ khác chính tả → UNCHANGED".
- **Gián tiếp:** recall 0 ở mọi config vì Reference Resolver (Phase 6) chưa có. Dev chỉ có 7 dòng có tham chiếu chéo.
- B1 có 1 Change trùng `pair_id` (`n_duplicate_changes = 1`), đã lấy cái đầu theo quy tắc G5.

### 5.2. Ghép cặp A0–A4 trên dev 50 dòng (cả 5 cặp văn bản)

Ngày 05/12 TV-Ghép cặp mở rộng `a0`–`a4.yaml` sang p1–p5 (trước đó chỉ p1–p3), ghép thêm p4, p5 và chỉnh lại ngưỡng A4 trên dev 50 dòng:
```
python -m vireg.matching.tune --config configs/a4.yaml --grid 0.05:0.99:0.01
```
| Ngưỡng | 0,05–0,47 | 0,75–0,85 | 0,93 | 0,94 | 0,95 (cũ) | **0,96** | 0,97 | 0,98 | 0,99 |
|---|---|---|---|---|---|---|---|---|---|
| F1 mức cặp | 0,540 | 0,594 | 0,629 | 0,654 | 0,648 | **0,697** | 0,685 | 0,649 | 0,559 |

Chọn **0,96** (trước là 0,95; dải cũ `0,05:0,95` dừng đúng ở mép nên không thấy đỉnh). Ngưỡng chỉ có tác dụng trong khoảng 0,93–0,98 vì ứng viên hạng 1 thường có điểm reranker rất cao, và đỉnh khá nhọn trên 50 dòng, nên có thể không giữ được khi sang test. Sau khi đổi ngưỡng, A4 được ghép lại trên cả 5 cặp văn bản.

| Config | R@1 | R@3 | R@5 | MRR | P | R | **F1 mức cặp** | F1 easy / hard |
|---|---|---|---|---|---|---|---|---|
| A0 (số hiệu) | 0,386 | 0,386 | 0,386 | 0,386 | 0,263 | 0,400 | 0,317 | 1,000 / 0,140 |
| A1 (BM25) | 0,932 | 0,977 | 0,977 | 0,955 | 0,519 | 0,540 | 0,529 | 0,692 / 0,468 |
| A2 (bge-m3) | 0,886 | 0,932 | 0,955 | 0,911 | 0,620 | 0,620 | 0,620 | 0,923 / 0,507 |
| A3 (RRF) | 0,909 | 0,955 | 1,000 | 0,943 | 0,540 | 0,540 | 0,540 | 0,769 / 0,453 |
| **A4** (A3 + reranker + ngưỡng 0,96) | 0,886 | 0,977 | 1,000 | 0,934 | 0,644 | 0,760 | **0,697** | 0,889 / 0,627 |

**Nhận xét:**
- **Retrieval giải quyết được bài toán ghép số hiệu:** trên tập khó A0 chỉ đạt F1 0,140, A4 đạt 0,627. Đây là bằng chứng cho câu "sao cần retrieval?" (spec 7.3), cần xác nhận trên test.
- **Sinh ứng viên gần như không phải nút thắt:** mọi phương pháp retrieval có R@5 ≥ 0,955, A3/A4 đạt 1,0. Khoảng cách từ R@k ~0,93 xuống F1 ~0,5–0,7 nằm ở bước dựng cặp (tách/gộp, ngưỡng "không có cặp"). Cặp tách/gộp chỉ được tính đúng khi trùng hoàn toàn với gold.
- A1 (BM25) có R@1 cao nhất (0,932) nhưng F1 mức cặp thấp; reranker của A4 không tăng R@1 mà tăng F1 nhờ ngưỡng loại bớt cặp sai.

**Phân loại end-to-end (C0 trên cặp của A4):**

| Config | macro-F1 | coarse acc | Phát hiện G5 P / R | Phát hiện theo node P / R / F1 | Trích dẫn hợp lệ (n) |
|---|---|---|---|---|---|
| C0 oracle | 0,483 | 0,840 | 0,889 / 1,000 | 0,885 / 1,000 / 0,939 | 1,000 (97) |
| C0 e2e (`match_from: a4`) | 0,432 | 0,620 | 0,848 / 0,700 | 0,885 / 1,000 / 0,939 | 1,000 (107) |

Lỗi ghép cặp làm macro-F1 giảm 0,05 và recall phát hiện theo cặp giảm từ 1,0 xuống 0,70 (các dòng gold bị ghép sai thành `NO_MATCH`). Phát hiện theo node không đổi vì C0 vẫn báo thay đổi ở đúng các node đó, chỉ là với cặp khác gold. C1/C2 e2e cần LLM nên để Phase 8 chạy trên Kaggle.

## 6. Module, input, output, lệnh chạy

| Module | Input | Output | Lệnh |
|---|---|---|---|
| `vireg/eval/b0.py` | `Pair`, hai `DocTree` | `Change` | gọi qua stage classify (`classify.method: c0`) |
| `vireg/eval/gold.py` | `gold/<dp>/pairs.jsonl` | `list[GoldPair]` | hàm `load_gold` |
| `vireg/eval/split.py` | gold mọi cặp, file node ép dev | ghi lại `gold/<dp>/pairs.jsonl` | `python -m vireg.eval.split …` (mục 4.2) |
| `vireg/eval/kappa.py` | `gold/<dp>/annotators/<tên>.jsonl` | in kappa; CSV bất đồng (UTF-8 có BOM) | `python -m vireg.eval.kappa --doc-pair p1 p2 p3 --a A --b B --out X.csv` |
| `vireg/eval/match_metrics.py`, `metrics.py` | `Pair`/`Change`/`GoldPair`/`LLMCallLog` | `dict` | hàm thuần |
| `vireg/eval/stage.py` | gold theo `cfg.split`, `runs/<cfg>/<dp>/{pairs,changes,verified,llm_calls.*}.jsonl`, cây | `runs/<cfg>/metrics.json` | `python -m vireg run --config configs/<cfg>.yaml --stage evaluate` |
| `vireg/eval/report.py` | nhiều `runs/<cfg>/metrics.json` | bảng markdown | `python -m vireg report --configs b0 c1 … --out docs/report/tables.md` |
| `vireg/eval/errors.py` | như stage evaluate | CSV ca sai, cột `cause` để người điền | `python -m vireg.eval.errors --config full --n 30 --seed 2026 --out docs/report/error-sample.csv` |

Hành vi chặn lỗi của `evaluate`: thiếu cả `changes.jsonl` lẫn `verified.jsonl`, thiếu `pairs.jsonl` khi config có ghép, `changes.jsonl` mới hơn `verified.jsonl`, hoặc không có dòng gold nào thuộc split → báo lỗi, không ghi `metrics.json`. Config có `match_from` hoặc oracle thì phần ghép là `null`.

## 7. Quyết định đã đưa ra

- **G1-B trong B0:** "ratio = 1" cài bằng so chuỗi bằng nhau; văn bản nhiều node nối theo thứ tự trong văn bản; "cùng số, cùng chương" so `short_id` của node và chương chứa nó. Phase 4 dùng lại đúng các hàm này (`side_nodes`, `side_text`, `same_position`, `obligations`).
- **Chia split:** phần dư lớn nhất bằng số nguyên; mỗi tầng một bộ sinh ngẫu nhiên riêng `Random("2026:<dp>:<độ khó>")`; dòng đã có split không bao giờ bị đổi; gold trùng `pair_id` hoặc trùng node thì lệnh từ chối.
- **Phát hiện theo node** bổ sung, không thay metric G5 (mục 2.3).
- **Trích dẫn** chấm theo node chạm dòng gold, không chỉ Change trùng `pair_id`, để không bỏ qua Change ghép sai (nhất là của B1).

## 8. Việc còn dở và bước tiếp theo

- **Đã chấm lại C0/C1/C2/B1 trên dev 50 dòng** (mục 5.1). Báo cáo Phase 4 vẫn giữ số 24 dòng; khi đọc thì lấy số ở mục 5.1. `runs/c1`, `c2`, `b1` là kết quả của TV-Phân loại, chưa commit; chỉ `metrics.json` trong đó được tính lại.
- **Config e2e đã chạy được:** A0–A4 đã mở rộng sang p1–p5 (mục 5.2), C0 e2e đã chấm trên dev. Còn C1/C2 e2e (Phase 8, Kaggle).
- TV-Phân loại có thể chỉnh tiếp prompt trên dev 50 dòng (ví dụ few-shot REWORDED); khi đó tăng `PROMPT_VERSION` và chạy lại C1/C2 trên Kaggle.
- Dev giờ có 1 dòng REWORDED: TV-Phân loại có thể khôi phục yêu cầu few-shot REWORDED như đã hẹn.
- Phase 8: chốt cấu hình trên dev, rồi mới tạo các config `split: test, locked: true` và chạy test một lần.
- Góp ý nhỏ còn để lại từ các vòng review: `.superpowers/sdd/phase-5-evaluation/progress.md` (không nằm trong git).
