# Hướng dẫn gán nhãn ViReg-Diff (v2)

Người soạn: TV-Dữ liệu · v1: 2026-11-24 · v2: 2026-12-01 · Dùng cho: gán thử 30 cặp (Task 1.7) và gán
đầy đủ (Task 1.8)

> **v2:** thêm mục 13 (luật L1–L8 chốt sau buổi gán thử, mẫu evidence, các quy tắc chung đã chốt).
> Luật ở mục 13 khác với mục 0–12 thì theo mục 13. G1 (thuật ngữ p3) và G3 (số liệu) đã chốt ngày 02/12,
> xem mục 13.4.

## 0. Tóm tắt trong 1 phút

1. Mỗi hàng trong `sheet.csv` là **một Khoản của bản cũ**. Bạn tìm Khoản tương ứng trong bản mới
   (tra ở `new_nodes.csv`), ghi id của nó vào cột `new_ids`, rồi chọn **nhãn** cho kiểu thay đổi.
2. Không tìm thấy Khoản tương ứng thì để trống `new_ids`, nhãn `DELETED`.
3. Hàng có `has_refs = 1` thì **bắt buộc** điền cột `indirect` (1 hoặc 0).
4. Ghi một câu ngắn ở `evidence`: đổi gì, từ đâu sang đâu.
5. **Gán thử 30 hàng: gán độc lập**, không bàn với người gán kia và không nhờ AI gán hộ. Đây là phần
   dùng để đo đồng thuận giữa hai người. Các hàng còn lại (Task 1.8): theo quyết định của nhóm trưởng,
   Claude gán trước, người duyệt đọc lại và chịu trách nhiệm từng hàng (mục 13.5).
6. Lưu bằng **File → Save As → "CSV UTF-8 (Comma delimited) (\*.csv)"**, tên `sheet_<tên bạn>.csv`.

## 1. Bạn nhận được gì

Mỗi cặp văn bản (p1 … p5) có một thư mục gồm:

| File | Nội dung | Có sửa không |
|---|---|---|
| `sheet.csv` | Mỗi hàng là một Khoản bản cũ, kèm các cột để điền | **Có**, đây là file bạn điền |
| `new_nodes.csv` | Danh sách Khoản của bản mới, để tra id | Không |
| Văn bản gốc (`.docx` / `.pdf`) | Để đọc khi cần xem ngữ cảnh, bảng, công thức | Không |

Năm cặp văn bản:

| Cặp | Bản cũ → bản mới | Ghi chú |
|---|---|---|
| p1 | QĐ 43/2007 (hợp nhất) → TT 08/2021 | Viết lại nhiều, đánh số Điều thay đổi hết. Khó nhất |
| p2 | QĐ 43/2007 gốc → VBHN 17 (sau TT 57/2012) | Phần lớn giống hệt, chỉ sửa một số Khoản |
| p3 | Quy chế trường (bản trước → bản sau) | "sinh viên" đổi thành "người học" ở khắp nơi |
| p4, p5 | Quy chế trường (bản trước → bản sau) | Đổi số Điều nhiều |

## 2. Đơn vị gán: Khoản **(quyết định D1)**

- Đơn vị gán là **Khoản** ("1.", "2." …). Điều **không chia Khoản** thì cả Điều là một đơn vị
  (id dạng `d4`).
- Các Điểm "a)", "b)" nằm **trong** Khoản, không gán riêng. Điểm thay đổi thì tính vào Khoản chứa nó.
- Tiêu đề Điều và câu dẫn đứng trước Khoản 1 không có hàng riêng. Nếu chúng đổi làm **thay đổi nghĩa**
  của Khoản bên dưới thì ghi vào nhãn của Khoản bị ảnh hưởng, và nói rõ ở `evidence`.
- Id: `d5/k2` là Điều 5 khoản 2. Văn bản gốc đánh số lặp (hai Khoản cùng số "3.") thì Khoản thứ hai có
  id `d8/k3_2`. Cứ dùng đúng id có trong file.

## 3. Các cột trong `sheet.csv`

| Cột | Ý nghĩa | Ai điền |
|---|---|---|
| `old_id` | Id Khoản bản cũ | Có sẵn, **không sửa** |
| `old_number`, `old_title`, `old_text` | Số hiệu, tên Điều, nội dung Khoản cũ | Có sẵn, không sửa |
| `has_refs` | `1` nếu Khoản có dẫn chiếu tới Điều/Khoản khác | Có sẵn, không sửa |
| `new_ids` | Id Khoản bản mới tương ứng. Nhiều id thì ngăn bằng `;` | **Bạn** |
| `labels` | Nhãn, nhiều nhãn thì ngăn bằng `;` (mục 5) | **Bạn** |
| `indirect` | `1` hoặc `0` (mục 7). Bắt buộc khi `has_refs = 1` | **Bạn** |
| `via_refs` | Khoản bị dẫn chiếu đã đổi nghĩa, khi `indirect = 1` | **Bạn** |
| `evidence` | Một câu: đổi gì, từ đâu sang đâu | **Bạn** |

Một số hàng đã được **điền sẵn** vì Khoản cũ có một Khoản mới giống hệt từng chữ: nhãn `UNCHANGED`
(cùng số hiệu) hoặc `MOVED` (khác số hiệu). Bạn chỉ cần liếc kiểm tra. Riêng hàng điền sẵn mà có
`has_refs = 1` thì cột `indirect` vẫn để trống: bạn phải điền.

## 4. Mười nhãn

| Nhãn | Dùng khi | Ví dụ |
|---|---|---|
| `UNCHANGED` | Giống hệt, hoặc chỉ khác **chính tả, dấu câu, viết hoa**, kiểu bỏ dấu (khóa/khoá, ủy/uỷ) | p2 `d24/k3`: chỉ "khóa" → "khoá" |
| `MOVED` | Nội dung như `UNCHANGED` nhưng **đổi số hiệu hoặc vị trí** (sang Điều khác, Khoản khác, Chương khác) | p4 `d13/k4` → `d20/k3`: "Thủ tục xin chuyển trường" giữ nguyên chữ, chuyển từ Điều 13 sang Điều 20 |
| `REWORDED` | Câu chữ khác nhưng **nghĩa pháp lý không đổi** | p5 `d3/k1`: "Phương thức tổ chức đào tạo thực hiện theo tín chỉ, áp dụng…" → "Phương thức tổ chức đào tạo theo tín chỉ áp dụng…" |
| `MODIFIED_NUMBER` | Đổi **con số, tỷ lệ, số tín chỉ, mức điểm** (không phải số chỉ thời gian) | "tối thiểu 14 tín chỉ" → "tối thiểu 12 tín chỉ" (ví dụ minh hoạ) |
| `MODIFIED_CONDITION` | Thêm, bớt hoặc đổi **điều kiện** áp dụng ("nếu…", "khi…", "trừ trường hợp…") | p5 `d22/k3` → `d20/k4`: "Sinh viên không đăng ký học tập, nếu…" → "Sinh viên không đăng ký học tập **01 học kỳ**, nếu…" |
| `MODIFIED_SCOPE` | Đổi **ai** hoặc **cái gì** chịu điều chỉnh | p5 `d16/k1` → `d14/k1`: "xét tốt nghiệp… cho sinh viên, học viên các hệ đào tạo" → "… cho sinh viên" |
| `MODIFIED_OBLIGATION` | Đổi mức bắt buộc: "phải" ↔ "có thể"/"được", thêm/bỏ "không" trước "được"/"phải" | "Sinh viên phải đăng ký…" → "Sinh viên có thể đăng ký…" |
| `MODIFIED_DEADLINE` | Đổi **mốc hoặc khoảng thời gian** (hạn nộp, số tuần, số năm, "trước khi…") | "trong 2 tuần đầu học kỳ" → "trong 3 tuần đầu học kỳ" |
| `ADDED` | Khoản **chỉ có ở bản mới** | Dùng ở hàng thêm, xem mục 6 |
| `DELETED` | Khoản **chỉ có ở bản cũ** (bị bãi bỏ, không chuyển đi đâu) | `new_ids` để trống, nhãn `DELETED` |

## 5. Ghi nhiều nhãn **(quyết định D5, đề xuất)**

- Một hàng **được ghi nhiều nhãn**, ngăn bằng `;`. **Nhãn đầu tiên là thay đổi quan trọng nhất**
  (máy chấm điểm chủ yếu theo nhãn đầu).
- `UNCHANGED`, `ADDED`, `DELETED` luôn **đứng một mình**.
- `MODIFIED_*` có thể ghi nhiều loại cùng lúc, ví dụ `MODIFIED_NUMBER;MODIFIED_DEADLINE`.
- Đã có `MODIFIED_*` thì **không** ghi thêm `REWORDED` (câu chữ đổi kèm theo thì bỏ qua).
- `MOVED` ghi ở **cuối** khi Khoản vừa đổi vị trí vừa đổi nội dung, ví dụ
  `MODIFIED_CONDITION;MOVED` hay `REWORDED;MOVED`.
- Công cụ nhập file sẽ báo lỗi nếu ghi sai các quy tắc trên.

Thứ tự ưu tiên khi chọn nhãn đầu: `MODIFIED_OBLIGATION` > `MODIFIED_SCOPE` > `MODIFIED_CONDITION` >
`MODIFIED_DEADLINE` > `MODIFIED_NUMBER` > `REWORDED` > `MOVED`. Nói gọn: thay đổi nào làm người đọc
**hiểu khác về quyền/nghĩa vụ của mình** thì xếp trước.

## 6. Cách ghép (cột `new_ids`)

| Trường hợp | Cách ghi |
|---|---|
| 1 Khoản cũ ↔ 1 Khoản mới | `new_ids` = id Khoản mới, ví dụ `d14/k1` |
| 1 Khoản cũ **tách** thành nhiều Khoản mới | `new_ids` = các id ngăn bằng `;`, ví dụ `d7/k2;d7/k3` |
| Nhiều Khoản cũ **gộp** thành 1 Khoản mới | Mỗi hàng cũ đều ghi **cùng một** id mới, và **cùng nhãn**. Công cụ tự gộp thành một cặp |
| Khoản cũ bị bỏ | `new_ids` trống, `labels` = `DELETED` |
| Khoản mới thêm vào | Thêm một hàng ở **cuối file**: `old_id` trống, `new_ids` = id mới, `labels` = `ADDED` |

Lưu ý:
- Mỗi id mới chỉ được dùng ở **một** cặp. Trường hợp vừa tách vừa gộp thì ghi nhận cách ghép hợp lý
  nhất và nói rõ ở `evidence`.
- Khi đã gán **hết** các hàng, bạn có thể không cần tự thêm hàng `ADDED`: Khoản mới nào không hàng nào
  trỏ tới sẽ tự thành `ADDED`. Khi mới gán một phần (như buổi gán thử) thì công cụ **không** tự sinh `ADDED`.
- Tìm Khoản mới: dùng **Ctrl + F** trong `new_nodes.csv`, gõ vài từ đặc trưng của Khoản cũ. Đừng chỉ
  dựa vào số Điều, vì nhiều văn bản (p1, p4, p5) đã đánh số lại.

## 7. Thay đổi gián tiếp: cột `indirect` và `via_refs`

Khoản A viết "theo quy định tại khoản 1 Điều 3". Chữ của A không đổi, nhưng **khoản 1 Điều 3 đã đổi
nghĩa** (ví dụ 14 tín chỉ → 12 tín chỉ). Khi đó nghĩa thực tế của A cũng đổi theo.

- Nhãn chính của A chỉ xét **chữ của chính A**. Ví dụ trên: `UNCHANGED`.
- `indirect` = `1`; `via_refs` = id **bên cũ** của Khoản bị dẫn chiếu, ví dụ `d3/k1`. Nếu Khoản đó
  chỉ có ở bản mới thì dùng id bên mới.
- Khoản được dẫn chiếu không đổi nghĩa (hoặc chỉ `REWORDED`/`MOVED`) thì `indirect` = `0`.
- Hàng `has_refs = 1` **bắt buộc** điền `indirect`. Hàng không có `has_refs` thì để trống (hiểu là 0).
- Dẫn chiếu tới văn bản **khác** (Luật, Nghị định, Thông tư khác) không tính.

## 8. Các ca dễ nhầm (ví dụ biên)

| Tình huống | Nhãn | Lý do |
|---|---|---|
| "khóa" → "khoá", "./." → "." ở cuối | `UNCHANGED` | Chỉ là chính tả, dấu câu |
| "Trường" → "Nhà trường" (cùng một chủ thể) | `REWORDED` | Đổi chữ, không đổi người chịu điều chỉnh |
| "sinh viên" → "người học" (p3) | `REWORDED` nếu cùng một nhóm người. `MODIFIED_SCOPE` nếu văn bản mới định nghĩa "người học" rộng hơn (ví dụ gồm cả học viên) | Xem Điều 1 hoặc phần giải thích của bản mới để quyết, rồi áp dụng **nhất quán** cho cả văn bản |
| p2 `d11/k2`: "Không vi phạm **khoản 2** Điều 10" → "Không vi phạm **khoản 3** Điều 10" vì Điều 10 được chèn thêm một khoản | `REWORDED` | Con số trong dẫn chiếu đổi do đánh số lại, nội dung được trỏ tới vẫn vậy. **Không phải** `MODIFIED_NUMBER` |
| Thêm một ngưỡng mới vào điều kiện ("không đăng ký học tập" → "không đăng ký học tập **01 học kỳ**") | `MODIFIED_CONDITION` | Thêm điều kiện. `MODIFIED_NUMBER` chỉ dùng khi **một con số đã có** bị đổi |
| "4 năm" → "5 năm", "2 tuần" → "3 tuần" | `MODIFIED_DEADLINE` | Con số chỉ thời gian thì là thời hạn, không phải số liệu |
| "điểm 5,0" → "điểm 4,0", "50%" → "30%" | `MODIFIED_NUMBER` | |
| Giống hệt, nhưng Điều 14 thành Điều 13 (p5 `d14/k1` → `d13/k1`) | `MOVED` **(quyết định G1, đề xuất)** | Nội dung giữ nguyên, chỉ đổi số hiệu |
| Giống hệt, cùng số hiệu | `UNCHANGED` | |
| "phải" → "được" | `MODIFIED_OBLIGATION` | |
| Bỏ chữ "không" trước "được" | `MODIFIED_OBLIGATION` | Phủ định đổi quyền thành cấm, hoặc ngược lại |
| Bảng hoặc công thức trong file bị vỡ chữ (p1, p4, p5) | Xem văn bản gốc để quyết | Lỗi trích xuất từ PDF/Word, không phải thay đổi thật |

## 9. Khi phân vân

1. Đọc lại mục 4 và mục 8. Chọn nhãn mà bạn thấy **đúng nhất**, đừng để trống.
2. Bắt đầu `evidence` bằng `PHÂN VÂN:` và ghi hai nhãn bạn đang cân nhắc, ví dụ
   `PHÂN VÂN: MODIFIED_SCOPE hay REWORDED? "sinh viên" -> "người học"`.
3. Các hàng `PHÂN VÂN` sẽ được đem ra họp sau buổi gán thử. Quy tắc chốt được sẽ ghi bổ sung vào
   mục 8 của bản v2.
4. **Không** hỏi người gán kia trước khi cả hai gán xong. Nhóm cần đo độ đồng thuận (kappa) giữa hai
   người, nên bàn trước sẽ làm sai con số này.

## 10. Lỗi của văn bản gốc (đã biết)

Văn bản gốc đôi chỗ đánh số sai. Parser giữ nguyên, bạn cứ gán theo id có trong file:

- p4 cũ Điều 13: nhảy từ khoản 1 sang khoản 3 (không có khoản 2).
- p5 cũ Điều 16: điểm "g)" đứng trước "f)", số "2." lặp lại (id `k2_2`).
- p4 mới Điều 8: số "3." lặp lại (`k3_2`). p5 mới Điều 14: số "2." lặp lại (`k2_2`).
- p5 mới Điều 9 khoản 3: các mục 3.1–3.6 có điểm a)–d) lặp lại nên bị dồn vào một Khoản. Nội dung đủ,
  chỉ cấu trúc bị dồn.
- Công thức toán và một số bảng trong PDF bị vỡ thành các dòng rời. Xem văn bản gốc.

## 11. Gán thử 30 cặp (Task 1.7)

Hai người gán **độc lập** đúng 30 hàng sau (số hàng là số dòng trong Excel, hàng 1 là tiêu đề):

| Cặp | Hàng | Nội dung |
|---|---|---|
| p1 | 30–39 | Điều 10 khoản 3 → Điều 13 (có 2 hàng `has_refs`) |
| p2 | 2–11 | Điều 1 → Điều 3 khoản 5 |
| p3 | 2–11 | Điều 1 → Điều 3 khoản 1 |

Các hàng khác để nguyên, đừng xóa. Gán xong:

1. Lưu thành `sheet_<tên>.csv` (ví dụ `sheet_thuan.csv`) theo cách ở mục 0, rồi gửi lại cho TV-Dữ liệu.
2. TV-Dữ liệu chạy lệnh nhập:
   `python -m vireg.annotate import --doc-pair p1 --sheet gold/p1/work/sheet_<tên>.csv --annotator <tên>`.
   Lệnh này liệt kê **mọi** hàng ghi sai để sửa một lượt.
3. Họp thống nhất các hàng hai người gán khác nhau và các hàng `PHÂN VÂN`, cập nhật hướng dẫn lên v2.
4. Đo thời gian gán 30 hàng. Con số này quyết định có gán thêm p4–p5 không (quyết định D7).

## 12. Mẹo dùng Excel

- Mở `sheet.csv` bằng cách nhấp đúp là được (file có BOM nên tiếng Việt hiển thị đúng).
- Chọn cột `old_text` → **Home → Wrap Text** và kéo rộng cột để đọc hết nội dung.
- **View → Freeze Panes → Freeze Top Row** để luôn thấy tên cột.
- Mở `new_nodes.csv` ở cửa sổ thứ hai (**View → New Window**, rồi **View Side by Side**).
- Lưu: **File → Save As → CSV UTF-8 (Comma delimited) (\*.csv)**. Nếu chọn "CSV (Comma delimited)"
  thường, tiếng Việt sẽ bị lỗi.
- Dùng Google Sheets cũng được: **File → Import** file csv, gán xong thì **File → Download →
  Comma-separated values (.csv)**.

## 13. Luật bổ sung v2 (chốt sau buổi gán thử)

### 13.1. Ghép cặp

- **L1. Khoản cũ chi tiết bị thay bằng Khoản mới viết chung chung.** Ghép khi Khoản mới **gọi tên đúng
  hoạt động hoặc đối tượng** của Khoản cũ (có cụm từ neo, ví dụ "rút bớt học phần"), kể cả khi Khoản mới
  chỉ còn một câu giao cho trường tự quy định. Chỉ cùng chủ đề rộng mà khác hoạt động thì ghi `DELETED`
  (ví dụ xin nghỉ ốm khi đang học khác với nghỉ học tạm thời). Không ghép vào Khoản mới đã khớp tốt hơn với
  một Khoản cũ khác. Ghi cụm từ neo vào evidence.
- **L2. Chọn Khoản đích, tách 1 → nhiều.** Tìm khắp văn bản mới, liệt kê ít nhất 2 ứng viên rồi chọn Khoản
  chứa nội dung chính. Chỉ ghi thêm id khi câu được chuyển đi **có nội dung quy định riêng** (có chủ thể và
  "phải"/"được", hoặc có con số). Kiểm tra Khoản đích chưa thuộc cặp khác. Ghi các ứng viên đã loại và lý do.
  Có thể dùng `candidates.csv` (lệnh `python -m vireg.annotate candidates`) để tìm ứng viên nhanh.
- **L3. Gộp nhiều → 1.** Mọi hàng trỏ tới cùng Khoản mới ghi cùng `new_ids` và cùng nhãn. Nhãn chung là
  **hợp** các thay đổi của từng hàng, xếp theo thứ tự ưu tiên mục 5. Có ít nhất một hàng đổi số hiệu thì cả
  nhóm ghi `MOVED`. Mỗi hàng ghi nhãn riêng ở đầu evidence: `[riêng: MODIFIED_DEADLINE] …`.
- **Ca vừa tách vừa gộp (chốt 01/12: giữ schema hiện tại).** Mỗi Khoản mới chỉ thuộc một cặp. Ghép phần
  chính, ghi phần còn lại vào evidence, **không** thêm id trùng. Báo cáo ghi đây là giới hạn của bộ dữ liệu.

### 13.2. Chọn nhãn

- **L4. `REWORDED` hay `MODIFIED_*`.** Liệt kê từng thay đổi. Có ai phải/được làm khác đi, áp dụng cho
  ai hoặc khi nào khác đi thì là `MODIFIED_*`. Thêm hoặc bỏ **một vế có nội dung quy định** (kể cả thêm một
  mục trong danh sách) thì không phải `REWORDED`. Chỉ đổi tên gọi của cùng một thứ thì `REWORDED`. Gộp hay
  tách Khoản không phải lý do chọn `MODIFIED_*`. Mặc định: thêm/bỏ yêu cầu phải đáp ứng → `MODIFIED_CONDITION`.
- **Định nghĩa mới của `MODIFIED_CONDITION`:** thêm, bớt hoặc đổi điều kiện áp dụng **hoặc yêu cầu phải
  đáp ứng**.
- **L5. `SCOPE` hay `CONDITION`.** "Áp dụng cho ai/cái gì" đổi → `MODIFIED_SCOPE`; "khi nào thì áp dụng" đổi
  → `MODIFIED_CONDITION`. Đổi cả hai thì ghi cả hai, `SCOPE` trước. Thuật ngữ đổi tên thì chốt **một lần
  cho cả văn bản** (bảng ở 13.4).
- **L6. `DEADLINE` hay `NUMBER`.** `DEADLINE`: mốc hoặc khoảng thời gian phải/được làm một việc (thời gian
  đào tạo, hạn nộp, số tuần, số giờ học tối đa), **kể cả khi mốc bị bỏ đi**. `NUMBER`: số giờ/phút dùng để
  quy đổi khối lượng và các con số khác không chỉ thời gian.
- **L7. Chi tiết bị thay bằng "do cơ sở đào tạo quy định".** Nhãn chính `MODIFIED_CONDITION`; con số hoặc
  thời hạn cụ thể bị mất thì **thêm** `MODIFIED_NUMBER`/`MODIFIED_DEADLINE`. Không dùng `MODIFIED_OBLIGATION`.
- **G4. `MODIFIED_OBLIGATION`** chỉ khi đổi cặp "phải" ↔ "được/có thể" hoặc thêm/bỏ "không" trước
  "được/phải". Chỉ thêm hay bỏ chữ "phải", hay thêm/bớt phương án, thì không tính.
- **G5. `MOVED` khi tách:** đích chính giữ số hiệu thì không ghi `MOVED`; mọi đích đều đổi số hiệu thì ghi.

### 13.3. Dẫn chiếu (`indirect`, `via_refs`)

- **L8.** `indirect = 1` **chỉ** khi chữ của chính Khoản là `UNCHANGED`, `REWORDED` hoặc `MOVED`, còn Khoản
  được dẫn chiếu đã đổi nghĩa. Khoản đã `MODIFIED_*` hoặc `DELETED` thì `indirect = 0`, và ghi vào evidence
  dẫn chiếu cũ còn hay mất.
- **G6.** `via_refs` dùng id bên cũ của **khoản thật sự đổi nghĩa** (ví dụ `d16/k1`, không ghi cả Điều
  `d16`). Khoản đó chỉ có ở bản mới thì dùng id bên mới.
- Hàng không có `has_refs` thì để trống `indirect` (hiểu là 0), không ghi `0`.

### 13.4. Quy tắc chốt ngày 02/12 (nhóm trưởng: theo đề xuất, giữ schema)

| Mục | Quy tắc đã chốt | Hàng áp dụng |
|---|---|---|
| **G1** thuật ngữ p3 | "sinh viên" → "người học", "vừa làm vừa học" → "đào tạo thường xuyên", "trực tuyến" → "phương thức từ xa": văn bản không định nghĩa thuật ngữ mới rộng hơn, nên coi là **chỉ đổi tên** (`REWORDED`, L5). Chỉ ghi `MODIFIED_SCOPE` khi chính Khoản đó cho thấy phạm vi đổi | p3: d4/k2, d9/k2, d16/k3 |
| **G3** số liệu | `MODIFIED_NUMBER` khi giá trị hoặc độ chính xác của một số **đã có** bị đổi, hoặc số bị mất khi để trường tự quy định (L7). `MODIFIED_CONDITION` khi thêm ngưỡng/quy tắc mới, đổi toán tử ("2" → "ít nhất 2"), hoặc bỏ hẳn một ngưỡng mà không giao trường quy định | p1: d23/k1 |
| V2-22 | p5 d20/k5 "khoản trên" = mọi khoản phía trên (bản cũ liệt kê đủ "khoản 1, 2, 3, 4") → `REWORDED`, indirect = 1 | p5: d22/k4 |

### 13.5. Cách viết evidence (mục C) và quy trình Task 1.8

- Mẫu: `[riêng: <nhãn>] "chữ cũ" → "chữ mới"; <loại thay đổi>; neo: "<cụm từ>"; loại: <id> vì <lý do>`.
  Bắt buộc ở mọi hàng không phải `UNCHANGED`, phải trích cả chữ mới. `DELETED` ghi các cụm đã tìm mà không
  thấy. Phân vân thì ghi `PHÂN VÂN: <nhãn A> hay <nhãn B>?`. Câu cảm nhận ("tôi nghĩ…") không tính.
- **Quy trình gán đầy đủ (chốt 29–30/11):** Claude gán trước vào `sheet_claude.csv` (30 hàng gán thử để
  trống). Người duyệt đọc từng hàng, sửa thẳng vào ô và ghi `[sửa: tên]`. Duyệt xong đổi tên thành
  `sheet_duyet_<người duyệt>.csv`; tên người gán ghi trong gold là người duyệt. Nhãn gốc của Claude được lưu
  riêng để đo tỷ lệ phải sửa, và báo cáo phase ghi rõ quy trình này.
- **Tạo gold:** hai người gán thử chốt 30 hàng vào `sheet_chot.csv` (các hàng khác để trống), rồi chạy:

  ```
  python -m vireg.annotate finalize --doc-pair p1 --sheet gold/p1/work/sheet_duyet_thuan.csv --annotator thuan --trial gold/p1/work/sheet_chot.csv --trial-annotator thuan
  ```

  Lệnh ghi `gold/p1/pairs.jsonl` (cặp gán thử có `split = dev`; các cặp khác chưa chia
  split) và cập nhật `gold/trial_node_ids.txt`. Lệnh báo lỗi nếu còn Khoản cũ chưa gán, hoặc một Khoản mới
  nằm trong hai cặp (ví dụ hai chỗ có thể trùng ở p1: d7/k2, d15/k1). Với p4, p5 không có hàng gán thử thì
  bỏ `--trial`.
