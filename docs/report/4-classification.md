# Báo cáo Phase 4: Phân loại C0–C2 và baseline B1

> TV4 · nhánh `feat/classify` · cập nhật 03/12/2026.

## 1. Đã làm gì

| Task | Nội dung | Commit |
|---|---|---|
| (nền) | Tách `feat/classify` từ `main` (đã có data + gold), gộp `feat/llm-layer` (lớp LLM) và `feat/eval` (C0 `heuristic_change`, `load_gold`, evaluate). Xung đột duy nhất: 2 dòng import ở `vireg/cli.py`, giữ cả hai | `517673d`, `ebaf152` |
| 4.1 | Prompt C1/C2 và khuôn JSON output | `912502a` |
| 4.2 | `locate_quote`, `to_citations`: định vị trích dẫn nguyên văn, không thấy thì `-1/-1` | `aa41aa1` |
| 4.3 | `classify_pairs`: luật bỏ qua LLM, một lô cho mọi cặp còn lại, JSON hỏng thì `labels=[]` + `error` | `bf9df47` |
| 4.4 | `load_fewshot`: chỉ nhận dòng gold `split = dev`, khác thì `LeakError` | `650fbbd` |
| 4.5 | Stage `classify` (C0/C1/C2, oracle, `match_from`), config `c0 c1 c2 c*_e2e` | `e0aa2d0` |
| 4.6 | B1: cả hai văn bản trong một prompt, config `b1` | `65c364a` |
| 4.7 | Config `trial_7b`, `trial_14b`; script `scripts/kaggle_phase4.py` chạy nhiều config trong một phiên Kaggle; chạy thử trên Kaggle → chốt **D2 = 7B** | `e07d830`, `38d0b31`, `3b894f2` |
| (review) | Sửa sau review: một lần nạp model cho cả stage, ghi file kiểu all-or-nothing, B1 tách mỗi đơn vị ADDED/DELETED thành một `Change`, khóa YaRN, ngân sách token B1 | `9139b19` |
| 4.8 | Tinh chỉnh trên dev: prompt **v2** + chốt chặn OBLIGATION; sửa config B1; chạy lại C1, C2, B1 trên Kaggle | `be42936` |
| 4.9 | Báo cáo này | |

Kiểm tra: **326 test xanh** (44 test mới trong `tests/classify/`), `ruff check` sạch.

## 2. Thiết kế và quyết định

### 2.1. Luật chạy trước, không gọi LLM

| Trường hợp | Nhãn | `method` |
|---|---|---|
| `old_ids` rỗng / `new_ids` rỗng | `ADDED` / `DELETED` | `c1+rule` (hoặc `c2+rule`) |
| Thân hai bên giống hệt (difflib ratio = 1), cùng số hiệu và chương | `UNCHANGED` | như trên |
| Thân giống hệt nhưng khác số hiệu hoặc chương | `MOVED` (quyết định **G1 = B** trong CLAUDE.md) | như trên |

Luật dùng lại đúng hàm của B0 (`side_nodes`, `side_text`, `same_position` trong `vireg/eval/b0.py`) để C0 và C1/C2 nhất quán. Cặp luật có trích dẫn là toàn thân node của hai bên.

### 2.2. Prompt (`PROMPT_VERSION = "v2"`, v1 xem mục 4.3)

- System: vai trò, bảng 8 nhãn (định nghĩa theo PRD §6 và luật chốt ở hướng dẫn gán nhãn v2: L4–L7, G4), thứ tự ưu tiên nhãn đầu (mục 5 hướng dẫn), yêu cầu trích dẫn nguyên văn.
- Mọi message trừ message cuối giống hệt nhau giữa các cặp, nên vLLM dùng lại được prefix cache. Message cuối: `[d3/k1] <tiêu đề Điều>` + thân từng node, bản cũ rồi bản mới.
- Khuôn output: LLM chỉ trả `{labels, explanation, citations: [{side, node_id, quote}]}`; C2 thêm `reasoning` **đứng đầu** (CoT trước nhãn). Vị trí ký tự do code điền (S4).
- Nhãn LLM được chọn trong 8 nhãn (không có ADDED/DELETED, vì cặp tới LLM luôn có hai bên). Structured output của vLLM ép đúng tập nhãn.

### 2.3. Hậu xử lý nhãn (tất định)

- Bỏ trùng, xếp theo thứ tự ưu tiên của hướng dẫn: OBLIGATION > SCOPE > CONDITION > DEADLINE > NUMBER > REWORDED > MOVED. Đã có `MODIFIED_*` thì bỏ `REWORDED`. `UNCHANGED` đứng một mình.
- **`MOVED` do code quyết định theo số hiệu, không để LLM đoán:** thêm `MOVED` ở cuối khi có node cũ mất số hiệu (luật L3: gộp mà một hàng đổi số → MOVED; G5: tách mà đích chính giữ số → không MOVED). LLM trả `UNCHANGED` mà cặp đổi số thì thành `MOVED`.
- **Chốt chặn OBLIGATION (`obligation_guard`, thêm ở 4.8):** theo luật G4 của hướng dẫn gán nhãn, OBLIGATION cần đổi từ chỉ mức bắt buộc. Nếu số lần xuất hiện "phải / được / có thể / không được" (hàm `obligations` của B0) ở hai bên bằng nhau thì bỏ nhãn này; không còn nhãn nào khác thì dùng `REWORDED` (vẫn giữ `MOVED` ở cuối nếu có). Chỉ áp cho C1/C2, B1 giữ nguyên output của LLM.

### 2.4. Trích dẫn (Task 4.2, Phase 6 dùng lại)

- `locate_quote(tree, node_id, quote)`: chuẩn hóa NFC, tìm **nguyên văn** trong `node.text`, trả vị trí tuyệt đối trong `tree.text`. `node_id` nhận dạng ngắn (`d3/k1`), `[d3/k1]`, `old:d3/k1` hoặc đầy đủ.
- `to_citations(refs, trees, allowed_ids)`: mọi trích dẫn đều được giữ; node ngoài cặp (hoặc con của chúng) hoặc không nguyên văn thì `char_start = char_end = -1`.

### 2.5. Few-shot C2 (`configs/fewshot/c2.yaml`)

- Chỉ dòng gold `split = dev`; dòng khác → `LeakError`. Mỗi nhãn chính tối đa một ví dụ.
- Đã chọn 3 cặp ngắn: `MODIFIED_CONDITION` (p2 d2/k1), `MODIFIED_SCOPE` (p3 d1/k1), `UNCHANGED` chỉ khác chính tả (p2 d1/k2).
- **Lệch kế hoạch:** kế hoạch yêu cầu có ví dụ REWORDED, nhưng 24 dòng dev hiện có **không có dòng REWORDED nào**, nên bỏ yêu cầu này. Ba cặp few-shot cũng nằm trong 24 dòng dev dùng để chấm, nên điểm dev của C2 hơi lạc quan.
- Phần suy luận của ví dụ lấy từ cột `evidence` của người duyệt (đã bỏ ghi chú quy trình kiểu `[Chốt 02/12 …]`). Dòng gold không có `citations` thì ví dụ dùng câu đầu của mỗi bên làm trích dẫn mẫu.

### 2.6. B1

- `build_b1_messages`: liệt kê mọi đơn vị ở mức `match.level` (khoan, gồm cả Điều không có Khoản, giống tập gán nhãn) dạng `[old:d3/k1]`, `[new:d3/k1]`; yêu cầu liệt kê mọi cặp có thay đổi, ADDED, DELETED.
- `run_b1`: id ngắn → id đầy đủ; id không tồn tại vẫn ra `Change` kèm `error="b1: unknown id …"`; output hỏng → một `Change` `pair_id="b1-error"`.
- **Theo cổng D4 (đã chốt 03/12 trong master):** B1 dùng **14B** (`Qwen2.5-14B-Instruct-AWQ`), chia 2×T4 (`tensor_parallel_size 2`), bật YaRN factor 2; khối `llm` lấy theo `configs/spike_b1_yarn.yaml`, riêng `max_model_len 49152` và `max_tokens 16384` để còn chỗ cho câu trả lời dài. Lý do: p3 dài 32.525 token, vừa khít trần 32.768 nên không còn chỗ cho câu trả lời nếu không mở rộng ngữ cảnh.
- Lượt chạy ở Task 4.8 dùng nhầm 7B (sai D4). `configs/b1.yaml` đã sửa sang 14B và chạy lại 05/12; số B1 ở mục 4 là của 14B.
- vLLM 0.34 lấy trần ngữ cảnh từ `max_position_embeddings`: lần chạy đầu chỉ khai báo `rope_scaling` nên bị từ chối ("max_model_len 65536 > 32768"). Bản sửa thêm `max_position_embeddings: 65536` vào `hf_overrides`; lần chạy thứ hai chạy được cả 5 cặp văn bản.

## 3. Module: input, output, lệnh chạy

| Module | Input | Output |
|---|---|---|
| `vireg/classify/stage.py` | `data/parsed/<dp>/{old,new}.tree.json`; cặp: gold (oracle) hoặc `runs/<cfg hoặc match_from>/<dp>/pairs.jsonl` | `runs/<cfg>/<dp>/changes.jsonl` (`Change`), `runs/<cfg>/<dp>/llm_calls.classify.jsonl` (`LLMCallLog`) |
| `vireg/classify/citations.py` | `DocTree`, `QuoteRef` | `Citation` |
| `vireg/classify/fewshot.py` | `configs/fewshot/c2.yaml`, `gold/<dp>/pairs.jsonl` (chỉ dev) | danh sách ví dụ |
| `scripts/kaggle_phase4.py` | nhánh dữ liệu `data/kaggle-parsed`, các config | `/kaggle/working/out.zip`, đẩy `runs/` lên nhánh `exp/...` do `--push-branch` chỉ định |

```
python -m vireg run --config configs/c0.yaml --stage classify          # không cần GPU
python -m vireg run --config configs/c1.yaml --stage classify          # Kaggle; trên máy thêm --cache-only
python -m vireg run --config configs/c1.yaml --stage evaluate          # chấm trên dev
```

Trên Kaggle (notebook `notebooka86e58cbad`, ô tham số `BRANCH = "feat/classify"`):
```
!python scripts/kaggle_phase4.py --data-branch data/kaggle-parsed --push-branch exp/classify-dev-runs-v2 --configs c1 c2 b1
```
Script in một dòng tóm tắt cho mỗi config, đóng gói `/kaggle/working/out.zip` và đẩy `runs/` (không có cache) lên nhánh `exp/...`. Token GitHub lấy từ Kaggle Secrets (`GITHUB_TOKEN`), không có khóa nào trong code.

## 4. Kết quả trên dev

Mọi số dưới đây **chỉ dùng 24 dòng gold `split = dev`** (p1: 5, p2: 9, p3: 10). Chưa chạy đánh giá test (theo quy tắc: chỉ chạy test sau khi chốt cấu hình). Chạy oracle (cặp lấy từ gold), nên đây là điểm phân loại thuần, chưa tính lỗi ghép cặp. Kết quả thô của v2 nằm trên nhánh `exp/classify-dev-runs-v2`. Cache LLM (`cache/llm`, 535 bản ghi) chia sẻ qua `out.zip` theo cổng D6 (không đưa cache vào git): giải nén `cache/llm` vào thư mục gốc rồi chạy `--cache-only` là tái tạo được kết quả trên máy không có GPU. (Nhánh exp hiện vẫn còn bản cache do lượt chạy với `--push-cache`; tùy chọn này đã bỏ khỏi script.)

**Sau khi gộp `main`:** `main` đã bỏ các tham số phần cứng (`max_model_len`, `tensor_parallel_size`…) khỏi khóa cache (commit `177f274`), nên cache cũ không còn trúng. Chạy trước một lần:
```
python scripts/migrate_cache_keys.py --config configs/c1.yaml configs/c2.yaml
``` Nhánh kết quả v1 đã xóa cho gọn (số v1 giữ trong báo cáo này; bản sao trên máy TV4).

**Chạy lại lần 2 (03/12) để lấy cache:** lượt chạy đầu của v2 không lưu cache, nên đã chạy lại C1, C2, B1 với `--push-cache` (tùy chọn này nay đã bỏ theo D6). Điểm C1/C2 trên dev **y hệt** lượt đầu (vLLM không tất định tuyệt đối: chỉ 2 cặp ngoài dev của C2 đổi nhãn). B1 dao động hơn (lượt 2 thêm p2 bị cắt output). Số C1/C2 trong bảng dưới là của lượt 2, khớp với nhánh và cache; dòng B1 là lượt chạy lại bằng 14B ngày 05/12 (mục 4.4).

### 4.1. D2: chọn 7B hay 14B (prompt v1, C1, p1–p3)

| Model | macro-F1 | coarse acc | Trích dẫn hợp lệ | Output sai schema | Thời gian sinh (157 lần gọi) |
|---|---|---|---|---|---|
| Qwen2.5-7B-Instruct-AWQ | **0.542** | 0.875 | **0.862** | 1 | **270 s** |
| Qwen2.5-14B-Instruct-AWQ (`enforce_eager`) | 0.488 | **0.917** | 0.446 | 3 | 869 s |

**Chốt D2 = 7B.** 14B chỉ hơn coarse acc (1 dòng), nhưng thua macro-F1, trích dẫn hợp lệ chỉ còn một nửa (hay chép sai nguyên văn), sai schema nhiều hơn và chậm hơn 3,2 lần. Trên 1×T4, 14B phải bật `enforce_eager` mới đủ bộ nhớ cho KV cache (4,04 GiB).

### 4.2. Bảng so sánh chính (cả 5 cặp văn bản, chấm trên dev)

> **Cập nhật 05/12 (Phase 5, sau khi chia dev/test):** bảng dưới tính trên 24 dòng dev cũ, cũng là tập đã dùng để chỉnh prompt v2. Trên dev 50 dòng (thêm 26 dòng chưa dùng để chỉnh, không gọi lại LLM), macro-F1 là C0 0,483 · C1 0,534 · C2 0,615 · B1 0,094. Thứ tự C2 > C1 > C0 giữ nguyên. Bảng đầy đủ ở `docs/report/5-evaluation.md` mục 5.1 và `docs/report/tables-dev.md`.

| Phương pháp | Prompt | macro-F1 | coarse acc | Phát hiện P / R | Trích dẫn hợp lệ | Sai schema | Lần gọi LLM | Token vào / ra | Thời gian sinh |
|---|---|---|---|---|---|---|---|---|---|
| C0 (heuristic, không LLM) | – | 0.375 | 0.708 | 0.82 / 1.00 | 1.000 | – | 0 | – | – |
| C1 zero-shot | v1 | 0.542 | 0.875 | 0.86 / 1.00 | 0.862 | 1 | 265 | 297k / 79k | 460 s |
| C1 zero-shot | **v2** | 0.562 | 0.792 | 0.82 / 1.00 | 0.913 | 0 | 265 | 327k / 69k | 397 s |
| C2 few-shot + CoT | v1 | 0.723 | 0.958 | 1.00 / 1.00 | 0.815 | 3 | 265 | 707k / 106k | 838 s |
| **C2 few-shot + CoT** | **v2** | **0.849** | **0.958** | 1.00 / 1.00 | 0.765 | 2 | 265 | 737k / 98k | 786 s |
| B1 (cả văn bản một prompt), 14B theo D4 | v2 | 0.208 | 0.208 | 0 / 0 | 0.585 | 0 | 5 | 133k / 47k | 6687 s |

- macro-F1 tính trên nhãn chính (nhãn đầu); coarse acc = độ chính xác của nhãn chính sau khi gộp mọi `MODIFIED_*` thành một nhãn `MODIFIED` (các nhãn khác giữ nguyên, nên không phải độ chính xác "có thay đổi / không"); "Phát hiện" = precision/recall của việc báo có thay đổi.
- C0 trích dẫn hợp lệ 100% vì luật trích toàn thân node, không phải trích dẫn chọn lọc.
- "Thời gian sinh" là tổng latency trong `LLMCallLog`, chưa tính thời gian nạp model.
- C1/C2 chạy oracle trên cả 265 cặp (mọi dòng gold, chỉ dùng phần ghép cặp, không dùng nhãn); điểm chỉ tính trên dev.

**Few-shot nằm trong tập chấm.** Ba cặp few-shot thuộc 24 dòng dev. Bỏ 3 dòng đó (còn 21 dòng):

| | C1 v1 | C2 v1 | C1 v2 | C2 v2 |
|---|---|---|---|---|
| macro-F1 (21 dòng) | 0.537 | 0.667 | 0.606 | **0.825** |
| coarse acc (21 dòng) | 0.905 | 0.952 | 0.857 | 0.952 |

C2 v2 vẫn tốt nhất khi bỏ các dòng few-shot, nên kết luận "C2 > C1 > C0" không phụ thuộc vào chỗ trùng này.

### 4.3. Tinh chỉnh 4.8: từ v1 sang v2 (chỉ dùng dev)

**Lỗi chính của v1:** `MODIFIED_OBLIGATION` bị gán tràn lan. C1 gán nhãn này cho 166/265 cặp, C2 cho 87/265, trong khi dev không có dòng OBLIGATION nào. Phần lớn dòng gold `MODIFIED_CONDITION` bị đoán thành OBLIGATION (10/11 dòng CONDITION ở C1 v1). Nguyên nhân: điều kiện mới thường được viết thành câu "… phải …", nên model coi mọi câu có chữ "phải" là đổi nghĩa vụ.

**Thay đổi (commit `be42936`):**
1. Prompt v2: định nghĩa OBLIGATION hẹp lại (chỉ khi *cùng một việc* đổi "phải" ↔ "được/có thể" hoặc thêm/bỏ "không"; thêm/bỏ cả câu có "phải" là CONDITION); SCOPE hẹp lại (đổi tên gọi cùng đối tượng là REWORDED); thêm luật 5: mặc định thêm/bớt/đổi yêu cầu là CONDITION, thường 1–2 nhãn.
2. `obligation_guard` (mục 2.3).

**Tách tác dụng từng phần:** áp riêng chốt chặn lên output v1 (không gọi lại LLM): C1 0.542 → 0.553, C2 0.723 → 0.723. Chốt chặn chỉ đổi 46/166 (C1) và 20/87 (C2) cặp, vì phần lớn cặp bị gán nhầm thật sự có thêm/bớt chữ "phải". **Phần cải thiện chủ yếu đến từ prompt v2**: số cặp bị gán OBLIGATION giảm còn 51 (C1) và 27 (C2); CONDITION F1 của C2 tăng 0.167 → 0.625.

**Đánh đổi:** C1 v2 hay đẩy cặp chỉ sửa chính tả/diễn đạt sang `REWORDED` thay vì `UNCHANGED` (4 dòng UNCHANGED ở p2), nên coarse acc của C1 giảm 0.875 → 0.792. C2 không bị vì có ví dụ few-shot "chỉ khác chính tả → UNCHANGED". Trích dẫn hợp lệ của C2 giảm nhẹ 0.815 → 0.765.

**Cảnh báo:** tinh chỉnh trên 24 dòng là rất ít, số liệu dao động mạnh khi đổi 1–2 dòng. Cần chấm lại khi TV2 bổ sung dev (nhất là dòng REWORDED, OBLIGATION, DEADLINE, NUMBER).

### 4.4. B1 (14B theo D4)

Chạy lại 05/12 bằng `Qwen2.5-14B-Instruct-AWQ` trên 2×T4 theo cổng D4, qua ba phiên Kaggle (p1–p2; p4–p5; p3). Cả 5 lần gọi đều trả JSON hợp lệ, không bị cắt (output dài nhất 12.543 token, dưới ngân sách 16.384), nhưng điểm theo cách chấm chính thức vẫn gần bằng 0:

| Văn bản | `Change` | Có id bịa (`b1: unknown id`) | Trích dẫn định vị được | Token vào / ra | Thời gian sinh |
|---|---|---|---|---|---|
| p1 | 20 | 10 | 17/75 | 22,8k / 11,2k | 1.315 s |
| p2 | 31 | 2 | 40/62 | 21,2k / 8,6k | 963 s |
| p3 | 64 | 58 | 7/90 | 35,9k / 12,5k | 2.259 s |
| p4 | 23 | 14 | 11/48 | 21,8k / 6,9k | 842 s |
| p5 | 23 | 9 | 16/51 | 31,2k / 7,8k | 1.308 s |

- **Không phát hiện được thay đổi nào của gold:** phát hiện P/R = 0/0 trên 18 dòng dev có thay đổi. `align_changes` so khớp theo đúng `pair_id`; B1 tự ghép các Khoản theo cách riêng (gộp nhiều Khoản, lệch số hiệu), nên không trùng `pair_id` nào của gold. macro-F1 0.208 và coarse acc 0.208 chỉ đến từ 5 dòng gold UNCHANGED mà B1 không liệt kê (được tính là UNCHANGED).
- **Bịa mã:** 93/161 `Change` (58%) chứa id không có trong văn bản, nặng nhất ở p3 (58/64), văn bản dài nhất. Lỗi được đánh dấu trong `error`, không bị bỏ qua.
- **Không theo yêu cầu prompt:** p1 có 17/20 mục ghi UNCHANGED dù prompt yêu cầu không liệt kê đoạn giữ nguyên; p2 có 28/31 mục thành MOVED vì ghép lệch số hiệu.
- **Chi phí:** 133k token vào, 47k token ra, 6.687 s sinh (gấp 8,5 lần C2), chưa tính nạp model trên 2×T4.
- **Sự cố khi chạy p3:** lần đầu vLLM dừng với `TimeoutError: RPC call to sample_tokens timed out` (một bước sinh token trên T4 với ngữ cảnh khoảng 36k token chạy quá thời gian chờ mặc định của vLLM). Chạy lại với biến môi trường `VLLM_EXECUTE_MODEL_TIMEOUT_SECONDS=1800` thì qua. Biến này không nằm trong config nên không đổi khóa cache.
- So với lượt 7B (sai D4, 03/12): 7B có p2, p3 bị cắt output (`b1-error`) và macro-F1 0.000; 14B không bị cắt nhưng vẫn không bắt được thay đổi nào. Tăng model không cứu được B1.

Kết luận cho báo cáo cuối: đưa cả văn bản vào một prompt (B1) kém hẳn ghép cặp rồi phân loại từng cặp (C1/C2), cả về chất lượng lẫn chi phí. Đây là kết quả mong đợi của baseline, và vẫn đúng khi B1 dùng 14B.

## 5. Lệch kế hoạch, việc còn dở, rủi ro

- **Bỏ `trial_gemini` (Task 4.7):** kế hoạch có config thử Gemini free tier cho cổng D2; TV1 quyết định bỏ (05/12), D2 chỉ so 7B và 14B.
- **Dev không có REWORDED:** bỏ yêu cầu few-shot REWORDED (mục 2.5), TV1 chấp nhận tạm (05/12): khi dev có dòng REWORDED thì thêm ví dụ, khôi phục kiểm tra trong `load_fewshot` và chạy lại C2; per-class chỉ có 4 lớp (DELETED, CONDITION, SCOPE, UNCHANGED).
- **Few-shot trùng tập chấm** (mục 4.2): đã báo cả số có và không có 3 dòng đó.
- **Chưa chạy end-to-end** `c*_e2e` (`match_from: a4`): cần `pairs.jsonl` của A4 từ TV3. Config đã có sẵn.
- **Hai góp ý review chưa sửa** (để Phase 6/8 nếu cần):
  - `renumbered` chỉ xét số hiệu, không xét đổi Chương (cặp giữ số hiệu nhưng đổi Chương sẽ không có MOVED từ code, khác nhánh "giống hệt" của luật G1 = B).
  - Chưa giới hạn độ dài trích dẫn; model có thể trích cả đoạn dài.
- **B1 14B chạy qua ba phiên Kaggle:** `runs/b1/p4`, `p5` nằm trên nhánh `exp/classify-b1-14b`; p1–p3 và cache cả 5 văn bản nằm trong các file `out.zip` (D6). Chấm lại trên máy: gộp cache vào `cache/llm` rồi chạy `classify --cache-only` và `evaluate` với `configs/b1.yaml`. p3 cần `VLLM_EXECUTE_MODEL_TIMEOUT_SECONDS=1800` khi chạy trên Kaggle.

## 6. Bước tiếp theo

1. TV1 review nhánh `feat/classify`, duyệt D2 (7B).
2. ~~Chạy lại B1 với 14B theo D4~~: đã chạy 05/12 (mục 4.4).
3. Khi gộp vào `main`: nhánh này đã gộp `feat/llm-layer` và `feat/eval`; xung đột duy nhất đã gặp là import ở `vireg/cli.py` (giữ cả hai). Gộp theo thứ tự `feat/llm-layer` → `feat/eval` → `feat/classify` để tránh xung đột lặp lại.
4. Có `pairs.jsonl` của A4 thì chạy `c1_e2e`, `c2_e2e` trên Kaggle (cùng script, `--configs c1_e2e c2_e2e`).
5. Chốt cấu hình (đề xuất: **C2 + prompt v2 + 7B**) rồi mới chạy test.
