# Báo cáo cuối: Dữ liệu, gold và tập nhiễu tổng hợp

Thành viên: TV-Dữ liệu (Phan Thuan) · Branch: `exp/phase8` · Ngày: 09/12/2026

> **Bản nháp.** File này do trưởng nhóm soạn từ commit và các báo cáo phase, theo quyết định làm hết Task 8.6 không chờ thành viên. TV-Dữ liệu cần đọc lại và sửa trước khi push.

Số test lấy từ `docs/report/tables.md` (chấm một lần sau tag `config-freeze`, commit `d873d0b`). Con trỏ dạng `tables.md › <mục> › <config>/<subset>/<cột>`. Số dev lấy từ `docs/report/tables-dev.md`. Số không có trong hai file này thì ghi nguồn riêng.

## 1. Vai trò và phần việc

Theo phân công, TV-Dữ liệu phụ trách parse, gán nhãn (gold) và tập nhiễu tổng hợp. Bảng dưới ghi tác giả theo `git log`. Phần nào do người khác làm thì ghi rõ.

| Phần việc | Commit | Tác giả (git) |
|---|---|---|
| Stage parse: chuẩn hóa, trích văn bản, dựng cây, `refs`, `terms`, thống kê | `0e6fb45`, `a2c007c`, `c9b13a3` | Phan Thuan |
| Parse: giữ Khoản đánh số sai thành node, giải thêm dẫn chiếu, cảnh báo | `98b6183` | tiendze |
| Công cụ gán nhãn `vireg/annotate` (sheet, gợi ý ứng viên, `finalize`) | `80f6d12`, `e3541af` | Phan Thuan |
| Hướng dẫn gán nhãn v2, ghi quyết định G1, G3, V2-22 | `8480d84`, `d497abd` | Phan Thuan |
| Gold p1–p5 và nhãn gán thử từng người | `91ea27a`, `b8ed730` | Phan Thuan |
| Báo cáo Phase 1 (`docs/report/1-data.md`) | `b8ed730`, `f1ae1e9`, `ae0925c` | Phan Thuan |
| Chia dev/test | `d3192d3` | tiendze |
| Bộ sinh tập nhiễu `vireg/synth` và các lần sửa | `b2bf867` … `c0c7191` (9 commit, đếm bằng `git log --format=%h -- vireg/synth`) | tiendze |
| Bỏ 6 dòng gold synth bị loại khi kiểm tay | `69066d7` | tiendze |
| Kết quả `synth_b2`, `synth_full` trên test | `5756e81` (có `Co-authored-by: Phan Thuan`) | tiendze |

Ghi chú:
- `vireg/parsing` có tác giả hỗn hợp: 3 commit của Phan Thuan, 1 commit sửa của tiendze (cộng commit dựng khung CLI `2fa7a89`).
- Bộ sinh tập nhiễu do trưởng nhóm viết (báo cáo Phase 7 ghi "Người làm: trưởng nhóm"). Bảng kết quả synth trên test đứng tên chung TV-Dữ liệu qua `Co-authored-by`, nhưng lượt chạy (Kaggle và máy cá nhân) do trưởng nhóm thực hiện.

## 2. Phương pháp

### 2.1. Nguồn và parse

Năm cặp quy chế đào tạo đại học (bản cũ → bản mới), DOCX hoặc PDF có lớp text (`docs/report/1-data.md` mục 1). Bản cũ p1 trùng chữ với bản mới p2 (cùng VBHN 17). Thư mục `data/` không nằm trong git.

Parse chuẩn hóa Unicode NFC, dựng cây Chương → Điều → Khoản → Điểm, trích dẫn chiếu "khoản X Điều Y" thành `refs`. Thống kê (`1-data.md` mục 2): mỗi bản có 22–30 Điều, 74–159 Khoản; số node có dẫn chiếu từ 18 đến 61 mỗi bản; dẫn chiếu không giải được bằng 0 ở cả 5 cặp. Không văn bản nào có Điều "Giải thích từ ngữ" kiểu định nghĩa, nên số thuật ngữ là 0.

Cảnh báo parse còn lại (`1-data.md` mục 3) phần lớn là lỗi đánh số của văn bản gốc (p3 cũ d9/k6, p4 cũ d13, p5 mới d8/k1 và d9/k3). Hai chỗ ảnh hưởng tới cấu trúc: p4 mới d8 có Khoản 3 lặp (thành `d8/k3_2`), p5 cũ d10/k5 có 9 dòng đánh số "1. 2. 3." không thành node. Không có lỗi làm mất chữ.

### 2.2. Gán nhãn

- Mức ghép: Khoản (quyết định D1; 432 đơn vị cũ). Nhiều nhãn trên một cặp, nhãn đầu là thay đổi quan trọng nhất (D5).
- **Gán thử 30 hàng** (p1–p3): hai người (thuan, xtien) gán độc lập theo hướng dẫn v1. Sau buổi họp, nhóm chốt luật L1–L8 (hướng dẫn v2). 7 hàng hai người giống nhau giữ nguyên; 23 hàng còn lại do Claude chốt theo L1–L8 dựa trên evidence của hai người, TV-Dữ liệu duyệt (`1-data.md` mục 5.2).
- **Gán đầy đủ 402 hàng còn lại:** Claude gán trước theo hướng dẫn v1 và L1–L8, nhóm rà hai vòng, nhóm trưởng chốt (`1-data.md` mục 5.3). Trong 343 hàng Claude tự quyết (không tính 59 hàng công cụ điền sẵn vì chữ giống hệt), **22 hàng (6.4%)** bị đổi sau rà soát.
- Chia dev/test một lần ngày 05/12: dev 50, test 510, seed 2026, 58 node đã dùng để chỉnh hệ thống bị ép vào dev (`docs/report/5-evaluation.md` mục 4).

### 2.3. Tập nhiễu tổng hợp

Ba phép sửa có kiểm soát trên bản cũ của p1 và p5 (p2 bị loại vì là nguồn few-shot của C2): đổi một con số (`MODIFIED_NUMBER`), đổi "phải"/"được" (`MODIFIED_OBLIGATION`), thêm "không" trước "được" (`MODIFIED_OBLIGATION`). Ca tham chiếu chéo: đổi số trong Khoản T mà một Điều A khác dẫn chiếu tới; dòng chứa A là `UNCHANGED` + `indirect = true`. Ghép ở mức Điều bằng A0. Chi tiết luật loại ứng viên ở `docs/report/7-synthetic-demo.md` mục 2.2–2.3.

## 3. Bảng số liệu

### 3.1. Gold thật (`1-data.md` mục 5.4)

| Cặp | Số cặp | ADDED | DELETED | easy | hard | has_crossref | indirect |
|---|---:|---:|---:|---:|---:|---:|---:|
| p1 | 112 | 43 | 27 | 2 | 110 | 30 | 1 |
| p2 | 97 | 8 | 1 | 82 | 15 | 17 | 5 |
| p3 | 156 | 72 | 4 | 2 | 154 | 35 | 4 |
| p4 | 99 | 37 | 6 | 4 | 95 | 14 | 1 |
| p5 | 96 | 24 | 3 | 22 | 74 | 22 | 3 |
| **Tổng** | **560** | **184** | **41** | **112** | **448** | **118** | **14** |

Nhãn đầu: ADDED 184, MODIFIED_CONDITION 139, UNCHANGED 82, MODIFIED_SCOPE 53, DELETED 41, REWORDED 33, MOVED 16, MODIFIED_DEADLINE 8, MODIFIED_NUMBER 4, **MODIFIED_OBLIGATION 0**.

Chia split (`5-evaluation.md` mục 4.2): dev 50 (easy 13, hard 37), test 510 (easy 99, hard 411).

### 3.2. Độ đồng thuận (`5-evaluation.md` mục 3.1)

Đo trên 30 hàng gán thử, hướng dẫn v1, trước khi chốt L1–L8.

| Phạm vi | Kappa ghép cặp (số node) | Kappa nhãn (số cặp chung) |
|---|---|---|
| p1 | −0.024 (16) | không tính được (0 cặp chung) |
| p2 | 1.000 (18) | 0.591 (9) |
| p3 | 0.314 (23) | 0.000 (4) |
| **Gộp p1–p3** | **0.441 (57)** | **0.395 (13)** |

Báo cáo Phase 1 tính theo hàng: ghép giống nhau 16/30, kappa nhãn đầu 0.20; trên 16 hàng ghép giống nhau 0.37 (`1-data.md` mục 5.2). Ba cách tính khác đơn vị, không so trực tiếp.

### 3.3. Tập nhiễu: thành phần và kiểm tay

12 cặp văn bản (`synth-p1-basic`, `synth-p5-basic`, 5 ca xref mỗi nguồn). Đếm từ `gold/synth-*/pairs.jsonl` hiện tại (sau khi bỏ 6 dòng):

| Nhãn đầu | Số dòng |
|---|---:|
| UNCHANGED | 268 (11 dòng `indirect = true`) |
| MODIFIED_NUMBER | 27 |
| MODIFIED_OBLIGATION | 17 |
| **Tổng** | **312** |

Kiểm định nhãn:
- Báo cáo Phase 7 (mục 2.8) còn ghi `synth-p5-basic d11/k5` là nhãn sai ("tích lũy được từ…" → "tích lũy phải từ…"). Phase 8 đã sửa: `9535954` ("được từ" là bổ ngữ, không phải quyền), rồi `c0c7191` (phép sửa chuyển sang "được quy đổi", cũng là bị động, nên thêm "quy đổi" vào danh sách động từ bị động). Sau đó gold synth được sinh lại.
- Kiểm tay 50 dòng MODIFIED (30 NUMBER, 20 OBLIGATION) trong `docs/report/synth-spotcheck.csv`: **44 Đ, 6 S**. Sáu dòng S: `synth-p1-basic` d6, d10, d11, d22, d24 và `synth-p5-xref-3` d10. Sáu dòng này bị bỏ khỏi gold (`69066d7`); phần chữ đã sửa vẫn nằm trong văn bản synth nhưng không được chấm. Số dòng gold giảm từ 318 xuống 312.
- Sinh lại synth sẽ khôi phục 6 dòng này, nên sau mỗi lần sinh lại phải bỏ chúng lần nữa (`docs/report/config-freeze.md` mục 6).

### 3.4. Kết quả trên tập nhiễu (test, 312 dòng)

| Chỉ số | synth_b2 | synth_full | Con trỏ |
|---|---|---|---|
| Ghép cặp F1 (A0, mức Điều) | 1.000 | 1.000 | `tables.md › Ghép cặp › synth_*/all/F1` |
| macro-F1 | 0.791 | 0.791 | `tables.md › Phân loại › synth_*/all/macro-F1` |
| coarse_acc | 0.974 | 0.974 | cùng mục, cột `coarse_acc` |
| det_R / det_P | 0.841 / 1.000 | 0.841 / 1.000 | `tables.md › Phát hiện, trích dẫn, chi phí › synth_*/all` |
| cit_valid (cit_n) | 0.973 (632) | 1.000 (626) | cùng mục |
| Gián tiếp R / P (n = 141 dòng `has_crossref`) | 0.000 / 0.000 | 0.273 / 0.750 | `tables.md › Gián tiếp › synth_*/all` |
| n_calls | 50 | 399 | `tables.md › Phát hiện, trích dẫn, chi phí › synth_*/all/n_calls` |

F1 từng lớp và ma trận nhầm lẫn (`runs/synth_full/metrics.json`, `classification.all`; giống hệt `synth_b2`):

| Gold \ dự đoán | NUMBER | CONDITION | OBLIGATION | DEADLINE | REWORDED | UNCHANGED | ERROR | F1 lớp |
|---|---|---|---|---|---|---|---|---|
| MODIFIED_NUMBER (27) | 16 | 7 | 0 | 1 | 0 | 3 | 0 | 0.744 |
| MODIFIED_OBLIGATION (17) | 0 | 4 | 8 | 0 | 1 | 3 | 1 | 0.64 |
| UNCHANGED (268) | 0 | 0 | 0 | 0 | 0 | 268 | 0 | 0.989 |

## 4. Phân tích

- **Gold lệch mạnh về tập khó và về vài lớp.** 448/560 cặp là hard. Không có cặp nào nhãn đầu OBLIGATION, chỉ 4 cặp nhãn đầu NUMBER. Tập nhiễu bù cho hai lớp này: 27 dòng NUMBER, 17 dòng OBLIGATION có nhãn biết trước theo cách dựng.
- **Trên tập nhiễu, hệ thống không báo nhầm.** 268/268 dòng UNCHANGED đúng, det_P 1.000. Lỗi nằm ở việc gọi tên loại thay đổi: 7/27 dòng NUMBER bị gọi là CONDITION, chỉ 8/17 dòng OBLIGATION đúng. 6 dòng MODIFIED (3 NUMBER, 3 OBLIGATION) bị coi là UNCHANGED và 1 dòng OBLIGATION lỗi schema (ERROR); 7 dòng này là phần thiếu của det_R 0.841.
- **macro-F1 synth (0.791) cao hơn thật (0.521, `tables.md › Phân loại › full/all`)** vì ghép cặp ở synth là hiển nhiên (A0 mức Điều, F1 1.000) và chỉ có 3 lớp. Hai số này không so trực tiếp được.
- **Gián tiếp:** synth có 11 dòng dương, nhiều hơn dev thật (1 dòng). Full chỉ đạt R 0.273. Phân tích nguyên nhân ở `docs/report/rebuttal.md` mục 4.3 (trên synth, lỗi là của chính agent).
- **Kiểm tay có ích:** 6/50 dòng MODIFIED (12%) bị loại. Nếu không kiểm tay, các dòng này sẽ được tính là lỗi của hệ thống dù nhãn gold sai.

## 5. Hạn chế

- **Gold không do hai người gán độc lập.** 402 hàng do Claude gán trước rồi người duyệt; 23/30 hàng thử do Claude chốt. Điều này trái với quy tắc "nhãn gold do người gán" của dự án. Nhóm quyết định vì thời gian và đã ghi ở báo cáo Phase 1.
- **Độ tin cậy của gold test chưa được đo.** Kappa chỉ có trên 30 hàng thử (đều thuộc dev), dưới hướng dẫn v1, không phải khoảng 100 cặp gán kép như PRD S2. Bằng chứng duy nhất cho phần còn lại là tỷ lệ sửa 22/343 (6.4%) khi rà nhãn của Claude. 343 hàng này phần lớn (không phải toàn bộ) thuộc test, vì một số hàng sau đó được chia vào dev. Người rà không gán mù (đã thấy nhãn của Claude), nên tỷ lệ này có thể thấp hơn tỷ lệ bất đồng thật.
- **Rò rỉ mềm:** phân bố nhãn của toàn bộ gold (gồm phần nay là test) đã công bố trước khi chia (`5-evaluation.md` mục 3.2).
- **Ca vừa tách vừa gộp** chỉ phản ánh phần nội dung chính trong cặp; Khoản dài gom nhiều mục (p5 cũ d10/k5) có nhãn là hợp của nhiều thay đổi.
- **Tập nhiễu hẹp:** chỉ ba loại phép sửa (số, "phải"/"được", phủ định); không có diễn đạt lại; còn nhiễu đã biết mà không loại (ví dụ số vô lý về nội dung nhưng nhãn đúng, `7-synthetic-demo.md` mục 2.8).

## 6. Cách chạy lại

Mọi lệnh chạy ở thư mục gốc repo.

| Bước | Lệnh | Input | Output |
|---|---|---|---|
| Parse | `python -m vireg run --stage parse` | `data/raw/` (không trong git; xin TV-Dữ liệu) | `data/parsed/<cặp>/{old,new}.tree.json`, `stats.json` |
| Xuất sheet gán nhãn | `python -m vireg.annotate export --doc-pair pX --level khoan` | cây đã parse | `sheet.csv`, `new_nodes.csv` |
| Tạo gold | `python -m vireg.annotate finalize --doc-pair pX --sheet … --annotator … [--trial …]` | sheet đã duyệt | `gold/pX/pairs.jsonl` (`GoldPair`) |
| Kappa | `python -m vireg.eval.kappa --doc-pair p1 p2 p3 --a thuan --b xtien --out <csv>` | `gold/<cặp>/annotators/*.jsonl` | kappa, CSV bất đồng |
| Chia dev/test (**không chạy lại**) | xem `5-evaluation.md` mục 4.2 | gold | trường `split` trong gold |
| Sinh tập nhiễu | `python -m vireg.synth --source p1 --side old --seed 2026 --n-per-kind 10 --max-xref 15 --level dieu` (và `--source p5`) | `data/parsed/p1`, `p5` | `data/parsed/synth-*/`, `gold/synth-*/pairs.jsonl`; sau đó bỏ lại 6 dòng ở mục 3.3 |
| Chấm synth | `python -m vireg run --config configs/synth_full.yaml --stage evaluate` (tương tự `synth_b2`) | `runs/synth_*/<cặp>/` (đã commit), `gold/synth-*` | `runs/synth_*/metrics.json` |

Muốn tái lập `changes.jsonl`/`verified.jsonl` của synth mà không có GPU: giải nén cache LLM (`cache/llm`, không nằm trong git, quyết định D6) rồi chạy `--stage classify --cache-only` và `--stage verify --cache-only`. Lượt chạy Kaggle và chạy lại cache-only cho kết quả trùng nhau ở cả 12 cặp (ghi trong commit `5756e81`).
