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
| 6.6 | Chạy `full` trên Kaggle, chạy lại `--cache-only`, chấm B2 và Full trên dev | commit báo cáo này |

Kiểm tra: `python -m pytest -q` → 426 passed; `ruff check .` sạch. Mỗi task qua một vòng review spec + chất lượng, cuối cùng có review toàn branch. **Chưa chạy trên test.**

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
- Output sai schema → dừng, `indirect=False`, note `resolver: <lỗi>`. Hết `max_steps` (mặc định 4, `verify.max_steps`) → `indirect=False`, note `resolver: max_steps`.
- Mọi `cache_key` vào `llm_calls`; mỗi ứng viên có note `resolver: steps=<n>, actions=<…>`.

### 2.3. Stage `verify` và config

`vireg/agent/stage.py`: đọc `changes.jsonl`; bật `verifier` thì chạy Verifier, bật `resolver` thì chạy Resolver trên kết quả đó (dùng chung một `LLMClient` mỗi cặp văn bản); luôn ghi `verified.jsonl`. Tắt cả hai thì chép nguyên (B2). Thiếu cache ở `--cache-only` → mã lỗi ≠ 0, không ghi file nào.

| Config | match | classify | verify |
|---|---|---|---|
| `b2` | a4, mức Khoản, threshold 0,96 | c2 + few-shot `configs/fewshot/c2.yaml` (không oracle) | tắt cả hai |
| `full` | như b2 | như b2 | verifier + resolver, `max_steps` 4 |

Cả hai để `split: dev`, model Qwen2.5-7B-Instruct-AWQ (cùng block `llm` với `c2.yaml`).

## 3. Chạy trên dev

### 3.1. Cách chạy

- **Kaggle (T4):** notebook `notebooks/kaggle_run.ipynb`, `BRANCH = feat/agent` (commit `303a73f`), `CONFIG = configs/full.yaml`. Chép `runs/a4/<dp>/pairs.jsonl` sang `runs/full/<dp>/` (block match giống hệt a4; notebook không cài extras `[match]`), rồi chạy `--stage classify` và `--stage verify`. Classify mất khoảng 10,5 phút, verify khoảng 1 phút (tính cả nạp model). Fingerprint cache khớp máy cá nhân.
- **Máy cá nhân:** giải nén `out_full.zip`; chạy lại `python -m vireg run --config configs/full.yaml --stage verify --cache-only` → `verified.jsonl` **trùng từng byte** với bản Kaggle ở cả 5 cặp văn bản. B2 dựng từ đúng `pairs.jsonl`/`changes.jsonl` của full rồi chạy `--stage verify` (chép nguyên), nên B2 và Full chỉ khác nhau ở stage verify. Cuối cùng `--stage evaluate` cho cả hai.

### 3.2. Bảng dev (50 dòng gold)

| Chỉ số | B2 | Full |
|---|---|---|
| macro-F1 (nhãn chính) | 0,492 | 0,492 |
| Citation valid rate (n = 104) | 0,904 | **1,000** |
| Indirect precision / recall (7 dòng `has_crossref`, 1 dòng gold `indirect=True`) | 0 / 0 | 0 / 0 |
| Số lần gọi LLM | 219 | 293 (+74) |
| Token prompt / completion | 602.831 / 80.401 | 653.521 / 86.110 (+50.690 / +5.709) |
| Tổng latency các lần gọi | 621,8 s | 692,5 s (+70,7 s) |

macro-F1 bằng nhau đúng như thiết kế: Resolver không đổi nhãn chính, Verifier chỉ sửa trích dẫn.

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

- 17 ứng viên trên p1–p5. Số bước: 2 bước (2 ứng viên), 3 bước (3), 4 bước (12).
- **Chỉ 6/17 ứng viên `finish`; 11/17 hết `max_steps`.** 2 ứng viên kết luận `indirect=True`.
- Tổng action: `get_change` 20, `get_node` 19, `get_term` 16, `finish` 6. Action đầu tiên: `get_node` 11, `get_change` 6.
- Chuỗi hay gặp nhất: `get_node > get_change > get_term > get_term` (3 lần, hết bước), `get_change > get_term > finish` (2), `get_change > finish` (2).

Ba ca đáng chú ý:

1. **Dòng gold `indirect=True` duy nhất của dev** (`p2 d28/k4`, dẫn chiếu `khoản 1 Điều 27`): agent xem `d27/k1`, rồi `get_change(d27/k1)` thấy `MODIFIED_CONDITION` ngay ở bước 2, nhưng bước 3 lại xem lại chính node, bước 4 gọi `get_term` với cả cụm "quy định tại khoản 1 Điều 27…". Hết bước → `indirect=False`. Đây là lý do recall gián tiếp trên dev = 0.
2. `p5 d4/k2` (UNCHANGED, dẫn chiếu Điều 5 mà `d5/k1` bị xóa): agent kết luận `indirect=True`, `via_refs = [p5@old/d5]`. Hợp lý, nhưng dòng này không nằm trong dev gold nên chưa chấm được.
3. `p2 d11/k2` (REWORDED, câu chữ đổi "khoản 2 Điều 10" → "khoản 3 Điều 10"): agent kết luận `indirect=True`. Theo định nghĩa ở spec 6.2, đây là thay đổi câu chữ của chính điều (đánh số lại dẫn chiếu), nên khả năng cao là dương tính giả.

### 3.5. Phát hiện phụ: vLLM không tất định giữa các phiên

Kaggle không có cache cũ nên phân loại lại cả các cặp đã có trong cache của `c2_e2e`. Trong 145 khóa trùng, 40 khóa ra câu trả lời khác dù temperature = 0 (khác batch giữa hai phiên GPU). Trên máy cá nhân giữ bản cache cũ, vì các số C2/C2-e2e đã báo cáo dựa trên nó. Hệ quả: `runs/full` và `runs/b2` dùng `changes.jsonl` của Kaggle làm bản chuẩn; chạy lại `--stage classify --cache-only` cho hai config này trên máy sẽ **không** ra đúng file đó. Stage verify thì tái lập đúng từng byte.

## 4. Module, input, output, lệnh chạy

| Module | Input | Output | Lệnh |
|---|---|---|---|
| `vireg/agent/verifier.py` | `list[Change]`, hai `DocTree`, `LLMClient` | `list[Change]` (citation đã sửa/loại, `verify_notes`) | hàm `verify_changes` |
| `vireg/agent/tools.py` | `list[Change]`, hai `DocTree` | ứng viên; chuỗi quan sát | `resolver_candidates`, `ResolverTools` |
| `vireg/agent/resolver.py` | như trên + `max_steps` | `list[Change]` (`indirect`, `via_refs`, `verify_notes`) | hàm `resolve_all` |
| `vireg/agent/stage.py` | `runs/<cfg>/<dp>/changes.jsonl`, `data/parsed/<dp>/{old,new}.tree.json` | `runs/<cfg>/<dp>/verified.jsonl`, `llm_calls.verify.jsonl` | `python -m vireg run --config configs/full.yaml --stage verify [--cache-only]` |

Đánh giá: `python -m vireg run --config configs/{b2,full}.yaml --stage evaluate` → `runs/{b2,full}/metrics.json` (stage evaluate đọc `verified.jsonl` nếu có).

## 5. Việc còn dở và bước tiếp theo

- **Resolver hết bước quá nhiều (11/17).** Đề xuất thử trên dev (được phép tinh chỉnh trên dev), mỗi phương án cần một lượt Kaggle chỉ chạy `--stage verify` (vài phút):
  - (a) Ở bước cuối, thêm câu nhắc "đây là bước cuối, bắt buộc `finish`" (ca `d28/k4` đã thấy thay đổi từ bước 2, chỉ thiếu lệnh kết luận).
  - (b) Tăng `max_steps` lên 6.
  - Cần trưởng nhóm chọn trước khi chốt cấu hình ở Phase 8.
- **Indirect trên dev chỉ có 1 dòng gold dương**, nên recall chỉ có thể là 0 hoặc 1. Khi so B2 và Full, dựa chủ yếu vào citation valid rate và thống kê action; indirect recall chỉ mang tính minh họa.
- Dương tính giả kiểu `p2 d11/k2` (REWORDED do đánh số lại dẫn chiếu): có thể bỏ REWORDED khỏi ứng viên, hoặc nói rõ trong system prompt. Để sau khi có thêm dữ liệu.
- Góp ý nhỏ còn để lại từ các vòng review nằm trong `.superpowers/sdd/phase-6-agent/progress.md` (không nằm trong git).
