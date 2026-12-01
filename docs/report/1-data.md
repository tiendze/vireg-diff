# Báo cáo Phase 1: Dữ liệu

Người viết: TV-Dữ liệu · Cập nhật: 2026-12-01 · Tham chiếu: kế hoạch `phase-1-data.md`, Task 1.1–1.9

> **Trạng thái:** Task 1.1–1.9 xong. Gold của cả 5 cặp (`gold/<cặp>/pairs.jsonl`, 560 cặp), file nhãn riêng
> từng người và báo cáo này đã commit lên nhánh `feat/data-parse` (mục 6).

## 1. Nguồn văn bản

Năm cặp quy chế đào tạo đại học (bản cũ → bản mới). Đường dẫn tải của từng file ghi ở `docs/references.md`
mục 9. Thư mục `data/` (file gốc, `data/raw/README.md` ghi ngày tải và chỉnh sửa tay) nằm trong `.gitignore`
nên không có trên repo. Muốn chạy lại bước parse thì xin TV-Dữ liệu bản `data/raw/`: bản cũ của p4 (cắt trang
63–77) và p5 (sửa tay 2 chỗ đánh số) khác file tải về, nên tải lại chưa chắc ra đúng cây và đúng id node.

| Cặp | Bản cũ | Bản mới | Định dạng |
|---|---|---|---|
| p1 | VBHN 17/VBHN-BGDĐT | TT 08/2021/TT-BGDĐT | DOCX / DOCX |
| p2 | QĐ 43/2007/QĐ-BGDĐT | VBHN 17/VBHN-BGDĐT | DOCX / DOCX |
| p3 | ĐHSP Hà Nội 2, QĐ 1542/2023 | ĐHSP Hà Nội 2, QĐ 1548/2026 | PDF / DOCX |
| p4 | ĐH KHTN, QĐ 1227/2018 | ĐH KHTN, QĐ 1175/2021 | PDF / PDF |
| p5 | ĐH Công nghệ GTVT, QĐ 2284/2021 | ĐH Công nghệ GTVT, QĐ 1710/2024 | DOCX / PDF |

Bản cũ p1 trùng chữ với bản mới p2 (cùng là VBHN 17).

## 2. Thống kê sau khi parse (`data/parsed/<cặp>/stats.json`)

| Cặp | Bên | Ký tự | Chương | Điều | Khoản | Điểm | Node có dẫn chiếu | Dẫn chiếu không giải được |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| p1 | cũ | 34 833 | 5 | 30 | 93 | 69 | 31 | 0 |
| p1 | mới | 41 499 | 5 | 22 | 88 | 120 | 41 | 0 |
| p2 | cũ | 34 236 | 5 | 29 | 87 | 72 | 25 | 0 |
| p2 | mới | 34 833 | 5 | 30 | 93 | 69 | 31 | 0 |
| p3 | cũ | 45 266 | 5 | 22 | 85 | 113 | 44 | 0 |
| p3 | mới | 73 706 | 5 | 27 | 159 | 148 | 61 | 0 |
| p4 | cũ | 29 764 | 4 | 29 | 79 | 76 | 21 | 0 |
| p4 | mới | 39 545 | 4 | 24 | 97 | 104 | 18 | 0 |
| p5 | cũ | 42 673 | 4 | 23 | 74 | 64 | 30 | 0 |
| p5 | mới | 64 498 | 5 | 23 | 99 | 111 | 38 | 0 |

- "Dẫn chiếu không giải được" bằng 0 ở cả 5 cặp. Đã kiểm tra lại: các mẫu "Điều/khoản" còn lại không khớp
  đều là tiêu đề Điều hoặc phần văn bản ban hành, không phải dẫn chiếu nội bộ.
- Không văn bản nào có Điều "Giải thích từ ngữ" kiểu định nghĩa, nên số thuật ngữ (`terms`) là 0.
  `term_usage` vẫn chạy (Task 1.4) và được dùng khi tính `has_crossref`.

Lệnh chạy lại:

```
python -m vireg run --stage parse
```

## 3. Lỗi parse còn tồn tại (`warnings` trong `stats.json`)

| Cặp | Bên | Cảnh báo | Ảnh hưởng |
|---|---|---|---|
| p3 | cũ | d9/k6: điểm nhảy từ c sang đ | Lỗi đánh số của văn bản gốc, nội dung vẫn đủ |
| p4 | cũ | d13: Khoản nhảy từ 1 sang 3; "khoản 2 Điều này" được hiểu là d13/k3 | Lỗi đánh số của văn bản gốc |
| p4 | mới | d8: khoản 3 lặp (thành `d8/k3_2`); d10/k3 có dòng không thành node | Giữ đủ chữ trong node cha |
| p5 | cũ | d10/k5: 9 dòng đánh số kiểu "1. 2. 3." bên trong Khoản không thành node | Toàn bộ chữ nằm trong d10/k5; Khoản này rất dài và gom nhiều mục (ảnh hưởng ghép cặp, mục 5.4) |
| p5 | mới | d8/k1: điểm nhảy c sang f; d9/k3: điểm d lặp | Lỗi đánh số của văn bản gốc |

Không có lỗi làm mất chữ. Các bảng và công thức trong PDF (p1, p4, p5) bị vỡ dòng khi trích. Người gán phải
xem văn bản gốc khi gặp (hướng dẫn mục 10).

## 4. Các quyết định

| Mã | Nội dung | Kết quả |
|---|---|---|
| D1 | Mức ghép | **Khoản**. Có 133 Điều cũ (< 150), nên ghép ở mức Điều quá thô. Đơn vị = mọi Khoản + mọi Điều không có Khoản: **432 đơn vị cũ** |
| D5 | Một hay nhiều nhãn | **Nhiều nhãn**, nhãn đầu là thay đổi quan trọng nhất, thứ tự ưu tiên ở hướng dẫn mục 5 |
| D7 | Gán thêm p4–p5 | **Có**: cả 5 cặp đều có nhãn, vì nhãn được Claude gán trước (mục 5.3) |
| G1 (gán nhãn) | Giống chữ, khác số hiệu | `MOVED` |
| G3 (master) | 30 cặp gán thử | Ép vào **dev** qua `gold/trial_node_ids.txt` |
| Schema | Ca vừa tách vừa gộp | **Giữ schema hiện tại** (mỗi Khoản mới chỉ thuộc một cặp), ghi phần còn lại vào evidence (chốt 01/12) |
| L1–L8 | Luật bổ sung sau buổi gán thử | Đưa vào hướng dẫn v2, mục 13 |

## 5. Gán nhãn

### 5.1. Công cụ (Task 1.6)

| Lệnh | Việc |
|---|---|
| `python -m vireg.annotate export --doc-pair pX --level khoan` | Xuất `sheet.csv` và `new_nodes.csv`; điền sẵn khi chữ giống hệt (`UNCHANGED` hoặc `MOVED`) |
| `python -m vireg.annotate candidates --doc-pair pX` | Gợi ý 3 Khoản mới ứng viên cho mỗi Khoản cũ (TF-IDF + cụm từ neo), **không gợi ý nhãn** |
| `python -m vireg.annotate import --doc-pair pX --sheet … --annotator …` | Kiểm tra và đọc sheet thành `GoldPair`, báo **mọi** hàng lỗi cùng lúc |
| `python -m vireg.annotate finalize --doc-pair pX --sheet … --annotator … [--trial …]` | Gộp sheet gán thử đã chốt và sheet đã duyệt thành `gold/pX/pairs.jsonl`, sinh `ADDED`, ghi `gold/trial_node_ids.txt` |

Kiểm tra định dạng gồm: id có tồn tại, nhãn hợp lệ, nhãn đứng một mình, không ghi `REWORDED` cùng
`MODIFIED_*`, `MOVED` khi số hiệu không đổi, `indirect` bắt buộc ở hàng có dẫn chiếu, nhóm gộp phải cùng nhãn.

### 5.2. Gán thử 30 hàng (Task 1.7)

Hai người (thuan, xtien) gán độc lập p1 hàng 30–39, p2 hàng 2–11, p3 hàng 2–11 theo hướng dẫn v1.
Ước lượng thời gian: khoảng 4 phút/hàng (không bấm giờ chính xác).

| Chỉ số | Kết quả |
|---|---|
| Ghép cặp (`new_ids` giống hệt) | 16/30 (53%) |
| Nhãn đầu, Cohen's kappa | 0,20 |
| Nhãn đầu, chỉ trên 16 hàng ghép giống nhau | 0,37 |

Đồng thuận thấp chủ yếu do bốn chỗ hướng dẫn v1 còn mơ hồ: ghép hay `DELETED` khi Khoản mới viết chung chung
(9/14 hàng lệch về ghép cặp), ngưỡng `REWORDED`/`MODIFIED_*`, `SCOPE`/`CONDITION`, và số chỉ thời gian. Sau
buổi họp, nhóm trưởng chốt luật L1–L8 (hướng dẫn v2, mục 13).

**Chốt 30 hàng (02/12):** 7 hàng hai người trả lời giống nhau (đều ở p2) được giữ nguyên. 23 hàng còn lại do
**Claude chốt theo L1–L8, dựa trên evidence của hai người**, TV-Dữ liệu duyệt (theo quyết định của TV-Dữ liệu,
`gold/p1–p3/work/sheet_chot.csv`; bảng đối chiếu ở `gold/doi-chieu-30-hang.md`). 30 hàng tạo thành 24 cặp `split = dev`
(có ca gộp). Kappa 0,20 ở trên đo trên bản gán độc lập, trước khi chốt, nên không bị ảnh hưởng.

### 5.3. Gán đầy đủ (Task 1.8)

**Phương pháp:** theo quyết định của nhóm trưởng (29/11), **Claude gán trước** 402 hàng còn lại của cả 5 cặp
(trừ 30 hàng gán thử), theo hướng dẫn v1 và L1–L8, mỗi hàng có evidence trích chữ cũ → mới. Sau đó nhóm rà
soát hai vòng:

| Vòng | Người rà | Kết quả |
|---|---|---|
| Bản đầu (29/11) | — | 402 hàng, 11 hàng tự ghi `PHÂN VÂN` |
| Checklist nhóm trưởng (30/11) | nhóm trưởng | 44 ô sửa hoặc giải thích; 11 `PHÂN VÂN` có kết luận |
| Nhận xét nhóm (01/12) | nhóm | 23 ô sửa, 59 ô `indirect` thừa được dọn; 5 hàng `PHÂN VÂN` chờ chốt G1, G3, V2-22 |
| Chốt (02/12) | nhóm trưởng | Áp dụng G1, G3, V2-22, giữ schema; 0 hàng `PHÂN VÂN`; TV-Dữ liệu duyệt và chấp nhận |

**Tỷ lệ phải sửa:** trong 343 hàng Claude tự quyết (không tính 59 hàng được công cụ điền sẵn vì chữ giống hệt),
**22 hàng (6,4%)** bị đổi sau rà soát: 20 hàng đổi nhãn, 2 hàng đổi `new_ids`. Ngoài ra nhiều hàng chỉ sửa evidence.
Các thay đổi do Claude thực hiện theo ý kiến rà soát của nhóm. Nhãn gốc và từng bản sửa lưu ở
`gold/_claude_decisions`, `_v2`, `_v3`, `_v4`.

### 5.4. Gold cuối (`gold/<cặp>/pairs.jsonl`, tạo bằng `finalize`)

| Cặp | Số cặp | dev (gán thử) | ADDED | DELETED | easy | hard | has_crossref | indirect |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| p1 | 112 | 5 | 43 | 27 | 2 | 110 | 30 | 1 |
| p2 | 97 | 9 | 8 | 1 | 82 | 15 | 17 | 5 |
| p3 | 156 | 10 | 72 | 4 | 2 | 154 | 35 | 4 |
| p4 | 99 | 0 | 37 | 6 | 4 | 95 | 14 | 1 |
| p5 | 96 | 0 | 24 | 3 | 22 | 74 | 22 | 3 |
| **Tổng** | **560** | **24** | **184** | **41** | **112** | **448** | **118** | **14** |

Nhãn đầu: ADDED 184, MODIFIED_CONDITION 139, UNCHANGED 82, MODIFIED_SCOPE 53, DELETED 41, REWORDED 33, MOVED 16,
MODIFIED_DEADLINE 8, MODIFIED_NUMBER 4, **MODIFIED_OBLIGATION 0**. Tính cả nhãn phụ: MOVED 221, MODIFIED_CONDITION 161,
MODIFIED_DEADLINE 47, MODIFIED_NUMBER 26.

- Tên người gán (`annotator`): mọi cặp ghi `thuan`, là người duyệt và chịu trách nhiệm cuối cùng về nhãn. Nguồn
  gốc nhãn (Claude gán trước, người duyệt) được ghi ở mục 5.3 và phần lưu ý phương pháp bên dưới.
- Chỉ 30 hàng gán thử có `split = dev` (ép theo `gold/trial_node_ids.txt`). Các cặp còn lại chưa chia split, Phase 5
  (Task 5.2) sẽ chia dev/test.
- **Lưu ý cho Phase 4–5:** không có cặp nào mang nhãn `MODIFIED_OBLIGATION`, và `MODIFIED_NUMBER` rất ít (4 cặp nhãn
  đầu). Phân bố lệch mạnh, nên báo cáo theo từng lớp cần nêu rõ hai lớp này gần như không có dữ liệu.

**Lưu ý phương pháp (phải ghi trong báo cáo cuối):**
- 402 hàng gán đầy đủ **không phải** do hai người gán độc lập. Đó là nhãn Claude đã được người duyệt. 23/30 hàng
  gán thử cũng do Claude chốt (dựa trên hai bản gán độc lập). Kappa giữa người với người chỉ có ở bản gán thử
  độc lập (0,20).
- Nếu bộ phân loại ở Phase 4 dùng Claude thì gold có nguy cơ thiên lệch theo Claude. Phải nêu đây là hạn chế
  khi diễn giải kết quả.

### 5.5. Giới hạn của bộ dữ liệu

- **Ca vừa tách vừa gộp:** một Khoản mới nhận nội dung từ hai Khoản cũ (hoặc ngược lại). Schema chỉ cho mỗi
  Khoản mới thuộc một cặp, nên cặp chỉ phản ánh phần nội dung chính. Phần còn lại ghi trong evidence.
- **Khoản rất dài gom nhiều mục** (p5 cũ d10/k5, các Khoản "nhiệm vụ" ở p5): một cặp chứa nhiều thay đổi khác
  nhau, nên nhãn là hợp của nhiều thay đổi.
- p2 gần như chỉ sửa chính tả (82 cặp `easy`, phần lớn `UNCHANGED`), còn p1, p3 viết lại nhiều. Phân bố nhãn
  lệch giữa các cặp.
- Ở p1, hàng gán thử `d10/k5` và hàng `d10/k2` cùng ghép vào `d7/k2`, nên thành một cặp gộp nằm trong dev.
  Hàng gán thử `d13` (nghỉ ốm) chốt `DELETED` theo L1.

## 6. Việc còn lại để đóng phase

| Việc | Ai | Trạng thái |
|---|---|---|
| Chốt 30 hàng gán thử | Claude chốt, TV-Dữ liệu duyệt | Xong (02/12) |
| Duyệt nhãn Claude, chốt G1, G3, V2-22 | nhóm, nhóm trưởng | Xong (02/12) |
| Tạo gold p1–p5 và `gold/trial_node_ids.txt` | TV-Dữ liệu | Xong (02/12) |
| Commit gold (`data(gold): …`) và code `finalize` mới | TV-Dữ liệu | Xong |
| File nhãn riêng từng người `gold/p1..p3/annotators/{thuan,xtien}.jsonl` (chỉ hàng gán thử) | TV-Dữ liệu | Xong |
| Chốt nơi để báo cáo phase | nhóm trưởng | Xong (`docs/report/1-data.md`, `git add -f`) |

Ghi chú: `docs/report/` nằm trong `.gitignore`, nên báo cáo này được thêm bằng `git add -f`. Từ giờ git vẫn theo
dõi file này bình thường.
