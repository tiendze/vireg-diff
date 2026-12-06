# Báo cáo Phase 6: Agent kiểm chứng (Verifier + Reference Resolver)

Người làm: trưởng nhóm · Branch: `feat/agent` · Cập nhật: 06/12/2026

## 1. Tóm tắt

| Task | Nội dung | Commit |
|---|---|---|
| 6.1 | Verifier tất định: `citation_ok`, `relocate` | `e1d5bce` |
| 6.2 | Verifier dùng LLM sửa trích dẫn (`verify_changes`, một `complete_batch`) | `2783e0a`, `94c891c` |
| 6.3 | Ứng viên Resolver và 3 công cụ tra cứu (`vireg/agent/tools.py`) | `b1e4034` |
| 6.4 | Vòng ReAct của Resolver, chạy theo lô từng bước (`resolve_all`) | `7950387`, `c5877ef` |
| 6.5 | Stage `verify`; `configs/b2.yaml`, `configs/full.yaml` | `978aae2` |
| Review toàn branch | Id bên mới in đúng cú pháp `new:`; kiểm phạm vi cặp; `max_steps ≥ 1`; thêm test stage | `17e5c98`, `303a73f` |
| 6.6 | Chạy `full` trên Kaggle, chạy lại `--cache-only`, chấm B2 và Full trên dev | `a64a337` |
| 6.7 | Sau lượt dev đầu: Resolver bắt buộc `finish` ở bước cuối; chạy lại verify trên Kaggle | `8307a55`, `ea5a476` |
| Thử nghiệm | `configs/full_14b.yaml`: stage verify dùng Qwen2.5-14B, trên đúng `changes.jsonl` của `full` (mục 3.6) | `2a8fd09`, `9690fc7` |
| 6.8 | Quyết định: Full = classify 7B + verify 14B. Config có khối `verify.llm` riêng; `full.yaml` dùng 14B cho verify | `7a20647` + commit này |

Kiểm tra: `python -m pytest -q` → 436 passed; `ruff check .` sạch. Mỗi task qua một vòng review spec + chất lượng, cuối cùng có review toàn branch. **Chưa chạy trên test.**

## 2. Thiết kế

### 2.1. Verifier (`vireg/agent/verifier.py`)

Với từng citation của mỗi Change:

1. Hợp lệ (`citation_ok`: `char_start ≥ 0`, quote khác rỗng, `tree.text[s:e] == quote`, cùng định nghĩa với `citation_accuracy`) → giữ.
2. Node không có trong cây → loại. Node nằm ngoài cặp (`pair_scope` của `old_ids`/`new_ids`) → loại (`outside pair`).
3. `relocate` được (tìm lại nguyên văn, hoặc so khớp bỏ qua khác biệt khoảng trắng rồi ánh xạ về vị trí gốc) và kết quả hợp lệ → thay (`relocated citation …`).
4. Còn lại → gom tất cả vào **một** `complete_batch`. LLM trả `QuoteRepair{quote}` là câu nguyên văn ngắn nhất chứng minh nhận định. Code định vị lại quote đó; hợp lệ thì thay (`repaired citation …`), không thì loại (`dropped citation …`). Output sai schema → loại, note kèm lỗi.

Change không phải UNCHANGED mà hết citation → note `unsupported`. Nhãn không bao giờ đổi.

### 2.2. Reference Resolver

**Ứng viên** (`resolver_candidates`): Change có nhãn chính UNCHANGED/MOVED/REWORDED (gồm cả cặp UNCHANGED do quy tắc ratio = 1), mà node bên cũ (không có thì bên mới) hoặc node con có `refs` hay dùng thuật ngữ trong "Giải thích từ ngữ" (`term_usage`). Change `labels = []` (classify lỗi) bị bỏ qua.

**Công cụ** (`ResolverTools`, trả chuỗi quan sát, không bao giờ raise; id lạ → `"không tìm thấy: <id>"`). Id ngắn `d3/k1` là bản cũ, `new:d3/k1` là bản mới; mọi id công cụ in ra đều theo cú pháp này.

| Công cụ | Trả về |
|---|---|
| `get_node(id)` | Tiêu đề + thân node, kèm node đối ứng ở bản kia lấy từ Change chứa nó |
| `get_change(id)` | Nhãn + giải thích của Change chứa node; không có thì tìm qua tổ tiên, rồi con cháu |
| `get_term(term)` | Định nghĩa cũ/mới và nhãn thay đổi của khoản định nghĩa |

**Hợp đồng ReAct** (`vireg/agent/resolver.py`):
- `messages` = system cố định (mô tả công cụ, định nghĩa thay đổi gián tiếp, chỉ `finish` sau khi đã xem thay đổi của điều được dẫn chiếu) + user ban đầu (thân node, `refs`, thuật ngữ dùng).
- Mỗi bước LLM trả `ResolverStep{thought, action, arg, indirect, via_refs, explanation}`. Nối `assistant` = JSON bước và `user` = `"Quan sát: <kết quả công cụ>"`.
- Ở bước t, mọi ứng viên chưa kết thúc được gửi bằng **một** `complete_batch` (vLLM chạy theo lô).
- `finish`: `via_refs` chuẩn hóa về id đầy đủ, chỉ giữ id có thật (id lạ → note). `indirect=True` mà không còn ref hợp lệ → `False` + note `resolver: no valid via_refs`. `indirect=False` thì `via_refs = []`. Giải thích nối vào `Change.explanation` sau `" | gián tiếp: "`.
- Output sai schema → dừng, `indirect=False`, note `resolver: <lỗi>`.
- **Bước cuối** (bước thứ `max_steps`, mặc định 4, `verify.max_steps`; thêm ở Task 6.7): quan sát cuối được nối câu "Đây là bước cuối: bắt buộc trả action \"finish\" và kết luận indirect dựa trên những gì đã xem." và request dùng schema `ResolverFinish` (`action` chỉ được là `finish`), nên agent luôn kết luận; note `resolver: forced finish`. Các bước trước giữ nguyên prompt. (Bản đầu, ở lượt dev 1: hết bước thì `indirect=False`, note `resolver: max_steps`.)
- Mọi `cache_key` vào `llm_calls`; mỗi ứng viên có note `resolver: steps=<n>, actions=<…>`.

### 2.3. Stage `verify` và config

`vireg/agent/stage.py`: đọc `changes.jsonl`; bật `verifier` thì chạy Verifier, bật `resolver` thì chạy Resolver trên kết quả đó (dùng chung một `LLMClient` mỗi cặp văn bản); luôn ghi `verified.jsonl`. Tắt cả hai thì chép nguyên (B2). Thiếu cache ở `--cache-only` → mã lỗi ≠ 0, không ghi file nào.

| Config | match | classify | verify |
|---|---|---|---|
| `b2` | a4, mức Khoản, threshold 0,96 | c2 + few-shot `configs/fewshot/c2.yaml` (không oracle) | tắt cả hai |
| `full` | như b2 | như b2 (7B) | verifier + resolver, `max_steps` 4, **model 14B** (`verify.llm`, từ 06/12) |
| `full_14b` | như b2 | như b2 | như `full`; config thử nghiệm của mục 3.6, kết quả trùng `full` |

Mọi config để `split: dev`. Block `llm` chung là Qwen2.5-7B-Instruct-AWQ (giống `c2.yaml`), dùng cho classify. `verify.llm` (tùy chọn, thêm ở Task 6.8) là model riêng cho stage verify; không có thì verify dùng `llm` chung. `full.yaml` đặt `verify.llm` = Qwen2.5-14B-Instruct-AWQ (revision `5395358…`, 1×T4, `enforce_eager`, `max_model_len` 8192).

## 3. Chạy trên dev

### 3.1. Cách chạy

- **Kaggle (T4):** notebook `notebooks/kaggle_run.ipynb`, `BRANCH = feat/agent` (commit `303a73f`), `CONFIG = configs/full.yaml`. Chép `runs/a4/<dp>/pairs.jsonl` sang `runs/full/<dp>/` (block match giống hệt a4; notebook không cài extras `[match]`), rồi chạy `--stage classify` và `--stage verify`. Classify mất khoảng 10,5 phút, verify khoảng 1 phút (tính cả nạp model). Fingerprint cache khớp máy cá nhân.
- **Máy cá nhân:** giải nén `out_full.zip`; chạy lại `python -m vireg run --config configs/full.yaml --stage verify --cache-only` → `verified.jsonl` **trùng từng byte** với bản Kaggle ở cả 5 cặp văn bản. B2 dựng từ đúng `pairs.jsonl`/`changes.jsonl` của full rồi chạy `--stage verify` (chép nguyên), nên B2 và Full chỉ khác nhau ở stage verify. Cuối cùng `--stage evaluate` cho cả hai.
- **Lượt 2 (sau Task 6.7):** Kaggle chỉ chạy `--stage verify` trên đúng `changes.jsonl` đã commit (`a64a337`). Chạy lại `--cache-only` trên máy cũng trùng từng byte. 43 khóa cache của verify (bước 1–3 và sửa trích dẫn, prompt không đổi) được sinh lại với nội dung khác lần 1, do vLLM không tất định giữa các phiên; trên máy đã thay bằng bản lượt 2. Vì vậy `verified.jsonl` lượt 1 không chạy lại được nữa, nhưng vẫn nằm trong git ở commit `a64a337`.

### 3.2. Bảng dev (50 dòng gold)

| Chỉ số | B2 | Full lượt 1 (hết bước → False) | Full lượt 2 (ép `finish` bước cuối) |
|---|---|---|---|
| macro-F1 (nhãn chính) | 0,492 | 0,492 | 0,492 |
| Citation valid rate (n = 104) | 0,904 | **1,000** | **1,000** |
| Indirect precision / recall (7 dòng `has_crossref`, 1 dòng gold `indirect=True`) | 0 / 0 | 0 / 0 | 0 / 0 |
| Số lần gọi LLM | 219 | 293 (+74) | 293 (+74) |
| Token prompt / completion | 602.831 / 80.401 | 653.521 / 86.110 | 653.529 / 87.901 |
| Tổng latency các lần gọi | 621,8 s | 692,5 s | 721,3 s |
| Lần gọi lỗi schema | 1 (classify) | 1 | 2 (+1 ở Resolver) |

macro-F1 bằng nhau đúng như thiết kế: Resolver không đổi nhãn chính, Verifier chỉ sửa trích dẫn. Verify trên Kaggle mất khoảng 1–2 phút cho cả 5 cặp văn bản.

### 3.3. Verifier trên toàn bộ 618 Change (p1–p5)

| Hành động | Số citation |
|---|---|
| Giữ nguyên (đã hợp lệ) | 875 |
| Định vị lại không cần LLM (`relocated`) | 61 |
| LLM sửa thành công (`repaired`) | 9 |
| Loại (`dropped`, gồm 1 ca ngoài cặp) | 5 |
| Tổng trước → sau | 950 → 945 |

1 Change còn lại không có citation nào (note `unsupported`). Verifier gọi LLM ít, vì phần lớn lỗi trích dẫn chỉ là lệch vị trí hoặc khác khoảng trắng.

### 3.4. Resolver: agent đã tự quyết gì (từ `verify_notes`)

17 ứng viên trên p1–p5. Số bước: 2 bước (2 ứng viên), 3 bước (3), 4 bước (12), giống nhau ở hai lượt.

| | Lượt 1 | Lượt 2 |
|---|---|---|
| Kết luận bằng `finish` | 6 | 16 (trong đó 12 bị ép ở bước cuối) |
| Hết `max_steps` | 11 | 0 |
| Lỗi schema | 0 | 1 (`p2 d28/k6`: model sinh lặp tới hết `max_tokens` 1024, đã đánh dấu) |
| `indirect=True` | 2 | 3 |
| Action `get_node` / `get_change` / `get_term` / `finish` | 19 / 20 / 16 / 6 | 16 / 16 / 12 / 16 |

Chuỗi hay gặp nhất ở lượt 2: `get_node > get_change > get_term > finish` (7 lần), `get_node > get_node > get_node > finish` (2), `get_change > finish` (2). Agent hay gọi `get_term` với cả một cụm từ không phải thuật ngữ (công cụ trả "không tìm thấy"), tốn một bước.

Các ca đáng chú ý:

1. **Dòng gold `indirect=True` duy nhất của dev** (`p2 d28/k4`, dẫn chiếu `khoản 1 Điều 27`). Lượt 1: thấy `d27/k1` là `MODIFIED_CONDITION` ở bước 2 nhưng không kết luận, hết bước → False. Lượt 2: đã kết luận, nhưng là `indirect=False`, với lý do "thuật ngữ … không được nhắc trong thay đổi của d27/k1" (dù thay đổi đó là thêm điều kiện tốt nghiệp, đúng thứ `d28/k4` dẫn chiếu). Cơ chế đã chạy đúng; sai là ở phán đoán của model 7B. Recall gián tiếp trên dev vẫn = 0.
2. `p5 d4/k2` (UNCHANGED, dẫn chiếu Điều 5 mà `d5/k1` bị xóa): cả hai lượt đều `indirect=True`, `via_refs = [p5@old/d5]`. Hợp lý, nhưng không nằm trong dev gold.
3. Dương tính giả nhiều khả năng: `p5 d17/k2` (MOVED) có `via_refs` là chính nó; `p4 d16/k1+k2` (REWORDED) dựa vào cách diễn đạt của chính điều. Ca `p2 d11/k2` (REWORDED do đánh số lại dẫn chiếu) của lượt 1 không còn bị gắn `indirect` ở lượt 2.

### 3.5. Phát hiện phụ: vLLM không tất định giữa các phiên

Kaggle không có cache cũ nên phân loại lại cả các cặp đã có trong cache của `c2_e2e`. Trong 145 khóa trùng, 40 khóa ra câu trả lời khác dù temperature = 0 (khác batch giữa hai phiên GPU). Trên máy cá nhân giữ bản cache cũ, vì các số C2/C2-e2e đã báo cáo dựa trên nó. Hệ quả: `runs/full` và `runs/b2` dùng `changes.jsonl` của Kaggle làm bản chuẩn; chạy lại `--stage classify --cache-only` cho hai config này trên máy sẽ **không** ra đúng file đó. Stage verify thì tái lập đúng từng byte.

### 3.6. Thử nghiệm: 14B cho riêng stage verify

**Cách làm:** `configs/full_14b.yaml` giống `full`, chỉ khác block `llm`: `Qwen/Qwen2.5-14B-Instruct-AWQ` (revision `5395358…`), lấy từ `trial_14b` (1×T4, `enforce_eager`, `max_model_len` 8192). Trên Kaggle chỉ chạy `--stage verify` trên `changes.jsonl` của `full` (C2 bằng 7B) chép sang `runs/full_14b`; trên máy chạy lại `--cache-only` trùng từng byte, rồi `evaluate` (chép thêm `pairs.jsonl` của `full`, tức a4). Như vậy Full (7B) và Full-14B chỉ khác model của stage verify. Đây là ablation có chủ ý vi phạm quy tắc "mọi cấu hình cùng model".

| Chỉ số (dev 50 dòng) | B2 | Full 7B (lượt 2) | Full, verify 14B |
|---|---|---|---|
| macro-F1 | 0,492 | 0,492 | 0,492 |
| Citation valid rate (n = 104) | 0,904 | 1,000 | 1,000 |
| Indirect precision / recall (7 dòng `has_crossref`) | 0 / 0 | 0 / 0 | **1,0 / 1,0** |
| Lần gọi LLM của stage verify | 0 | 74 | 57 |
| Token prompt / completion của verify | 0 | 50.698 / 7.500 | 32.272 / 4.802 |
| Tổng latency các lần gọi verify | 0 | 99,4 s | 142,5 s |
| Lỗi schema ở verify | 0 | 1 | 0 |

(`metrics.json` của `full_14b` chỉ có log verify trong mục `ops`; phần classify giống hệt `full`: 219 lần gọi.)

**Verifier (toàn bộ 618 Change):** relocated 61 (như 7B, phần này không dùng LLM), repaired 13 (7B: 9), dropped 1 ngoài cặp (7B: 5); citation 950 → 949. Khác với nhận xét ở Phase 4 (D2: 14B hay chép sai nguyên văn khi phân loại), ở bước sửa trích dẫn 14B làm tốt hơn 7B.

**Resolver (17 ứng viên):**

| | 7B (lượt 2) | 14B |
|---|---|---|
| Số bước 2 / 3 / 4 | 2 / 3 / 12 | 9 / 6 / 2 |
| Kết luận tự nhiên / bị ép ở bước cuối | 4 / 12 | 15 / 2 |
| Action `get_node` / `get_change` / `get_term` / `finish` | 16 / 16 / 12 / 16 | 0 / 26 / 1 / 17 |
| `indirect=True` | 3 | 9 |

14B đi thẳng vào việc: chuỗi phổ biến nhất là `get_change > finish` (9 lần), `get_change > get_change > finish` (5). Nó không phí bước cho `get_node` hay gọi `get_term` với cụm từ không phải thuật ngữ như 7B.

- **Ca gold `p2 d28/k4`:** `get_change(d27/k1)` → `finish` với `indirect=True`, `via_refs = [p2@old/d27/k1]`, đúng như gold. Trong 7 dòng `has_crossref` của dev, 14B không báo nhầm dòng nào.
- 9 ca `indirect=True` trên toàn bộ dữ liệu phần lớn dẫn chiếu tới điều/khoản đã đổi thật (`p2 d28/k6` → `d16/k2` đổi phạm vi; `p5 d4/k2` → Điều 5 bị xóa; `p2 d27/k2` → `d27/k1`). Vài ca đáng ngờ, nằm ngoài dev nên chưa chấm được: `p5 d12/k2` (`via_refs` gồm `d2/k5`), `p4 d16` (REWORDED).
- **Giới hạn:** dev chỉ có 1 dòng gold `indirect=True`, nên "recall 1,0" là 1/1. Kết quả cho thấy hướng đi, chưa đủ để kết luận chắc.

## 4. Module, input, output, lệnh chạy

| Module | Input | Output | Lệnh |
|---|---|---|---|
| `vireg/agent/verifier.py` | `list[Change]`, hai `DocTree`, `LLMClient` | `list[Change]` (citation đã sửa/loại, `verify_notes`) | hàm `verify_changes` |
| `vireg/agent/tools.py` | `list[Change]`, hai `DocTree` | ứng viên; chuỗi quan sát | `resolver_candidates`, `ResolverTools` |
| `vireg/agent/resolver.py` | như trên + `max_steps` | `list[Change]` (`indirect`, `via_refs`, `verify_notes`) | hàm `resolve_all` |
| `vireg/agent/stage.py` | `runs/<cfg>/<dp>/changes.jsonl`, `data/parsed/<dp>/{old,new}.tree.json` | `runs/<cfg>/<dp>/verified.jsonl`, `llm_calls.verify.jsonl` | `python -m vireg run --config configs/full.yaml --stage verify [--cache-only]` |

Đánh giá: `python -m vireg run --config configs/{b2,full,full_14b}.yaml --stage evaluate` → `runs/{b2,full}/metrics.json` (stage evaluate đọc `verified.jsonl` nếu có).

## 5. Quyết định, việc còn dở và bước tiếp theo

- **Đã chốt (trưởng nhóm, 06/12/2026): cấu hình Full = classify C2 bằng 7B + stage verify bằng 14B**, trong một file `configs/full.yaml`. Lý do: ở dev, 14B cho Resolver phán đoán đúng dòng gián tiếp duy nhất mà 7B bỏ sót ở cả hai lượt, ít bước hơn, không lỗi schema, sửa trích dẫn tốt hơn; chi phí thêm nhỏ (khoảng 57 lời gọi). Đây là **ngoại lệ có chủ ý** với quy tắc "mọi cấu hình LLM cùng model": B2 và Full vẫn dùng cùng model 7B cho phần chung (classify), chỉ stage verify (không có trong B2) dùng 14B. Báo cáo cuối phải ghi rõ điểm này.
- Sau thay đổi, `python -m vireg run --config configs/full.yaml --stage verify --cache-only` tái lập đúng `verified.jsonl` của `full_14b` (trùng từng byte), nên `runs/full` giờ chứa kết quả verify 14B. Kết quả verify 7B (lượt 1, lượt 2) nằm trong git ở commit `a64a337` và `ea5a476`.
- **Phase 8 trên Kaggle:** chạy classify và verify bằng hai lệnh `python -m vireg run` riêng (mỗi lệnh một tiến trình), để model 7B giải phóng GPU trước khi nạp 14B.
- Ép `finish` ở bước cuối (Task 6.7) giữ lại: với 14B chỉ 2/17 ứng viên cần tới nó.
- Hướng cải thiện khác (chưa làm): kiểm tất định `via_refs` phải thuộc `refs` của node và không phải chính node; nói rõ trong system prompt rằng đổi câu chữ của chính node không phải thay đổi gián tiếp.
- **Indirect trên dev chỉ có 1 dòng gold dương**, nên recall chỉ có thể là 0 hoặc 1. Khi so cấu hình, dựa thêm vào citation valid rate và thống kê action; indirect recall chỉ mang tính minh họa.
- vLLM không tất định giữa các phiên (mục 3.5 và lượt 2): kết quả chuẩn là file đã commit, không phải lần chạy lại trên GPU.
- Góp ý nhỏ còn để lại từ các vòng review nằm trong `.superpowers/sdd/phase-6-agent/progress.md` (không nằm trong git).
