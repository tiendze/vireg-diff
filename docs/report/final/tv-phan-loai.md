# Báo cáo cuối: Lớp LLM, phân loại C0–C2 và baseline B1

Thành viên: TV-Phân loại (Phamtienxinchao) · Branch: `exp/phase8` · Ngày: 09/12/2026

> **Bản nháp.** File này do trưởng nhóm soạn từ commit và các báo cáo phase, theo quyết định làm hết Task 8.6 không chờ thành viên. TV-Phân loại cần đọc lại và sửa trước khi push.

Số test lấy từ `docs/report/tables.md` (chấm một lần sau tag `config-freeze`, commit `d873d0b`). Con trỏ dạng `tables.md › <mục> › <config>/<subset>/<cột>`. Số dev lấy từ `docs/report/tables-dev.md`. Báo cáo Phase 2 (`docs/report/2-llm.md`) đã bị gỡ khỏi git ở `1d62daf` khi `docs/report/` còn để cục bộ; nội dung vẫn xem được bằng `git show a3ac7fc:docs/report/2-llm.md`.

## 1. Vai trò và phần việc

| Phần việc | Commit | Tác giả (git) |
|---|---|---|
| Khóa cache sha256 và cache trên đĩa | `86ddb50` | Phamtienxinchao |
| `LLMClient`: cache, log lời gọi, kiểm schema, `--cache-only` | `babc514` | Phamtienxinchao |
| Backend HTTP kiểu OpenAI (Ollama/Groq/Gemini), backend vLLM | `f145544`, `a0d464f` | Phamtienxinchao |
| Notebook Kaggle vỏ mỏng, script spike, sửa theo kết quả spike | `559e087`, `ab20f91`, `f8d9a10` | Phamtienxinchao |
| Báo cáo Phase 2 | `a3ac7fc` | Phamtienxinchao |
| Prompt và schema output; định vị trích dẫn nguyên văn | `912502a`, `aa41aa1` | Phamtienxinchao |
| Phân loại theo lô, luật bỏ qua LLM, MOVED theo số hiệu | `bf9df47` | Phamtienxinchao |
| Few-shot chỉ lấy dev (`LeakError`) | `650fbbd` | Phamtienxinchao |
| Stage classify (oracle/e2e), config C0–C2 | `e0aa2d0` | Phamtienxinchao |
| B1 (cả văn bản trong một prompt) | `65c364a` | Phamtienxinchao |
| Config thử 7B/14B (D2), driver Kaggle Phase 4 | `e07d830`, `38d0b31`, `3b894f2` | Phamtienxinchao |
| Sửa sau review; prompt v2 + chốt chặn OBLIGATION | `9139b19`, `be42936` | Phamtienxinchao |
| Báo cáo Phase 4 (`docs/report/4-classification.md`) | `4eea809` và các commit sửa sau | Phamtienxinchao |
| Bỏ tham số phần cứng vLLM khỏi khóa cache | `177f274` | tiendze |
| Ghim vLLM 0.34.0 trong notebook | `b916bd8` | tiendze |
| Khối `verify.llm` riêng cho stage verify | `7a20647` | tiendze |
| Kết quả c0, c1, c2, c0_e2e, c2_e2e, b1 trên test | `cd32d30` (có `Co-authored-by: Phamtienxinchao`) | tiendze |
| Kết quả c1_e2e trên test | `2be9ec2` (có `Co-authored-by: Phamtienxinchao`) | tiendze |

Ghi chú:
- `vireg/llm` và `vireg/classify` có thêm vài commit của trưởng nhóm (bảng trên). Phần lõi do TV-Phân loại viết.
- Commit `bad5300` (prompt v3, ngày 07/12) chỉ nằm trên `origin/feat/classify`, chưa gộp vào nhánh này. Cấu hình đã khóa dùng `PROMPT_VERSION = v2` (`docs/report/config-freeze.md` mục 2), nên v3 không có số test.
- Lượt chạy test do trưởng nhóm thực hiện: c1, c2, c2_e2e, b1 lấy từ cache (`--cache-only`); c1_e2e chạy trên Kaggle (74 lời gọi thiếu cache) rồi chạy lại cache-only trên máy.

## 2. Phương pháp

### 2.1. Lớp LLM (`vireg/llm`)

- Mọi lần gọi LLM đi qua `LLMClient.complete` / `complete_batch`.
- **Khóa cache** = sha256 của backend, model, `model_version`, messages và tham số (temperature, `max_tokens`, JSON schema của output, extra của backend) (`vireg/llm/cache.py`). Từ `177f274`, các tham số phần cứng của vLLM (`max_model_len`, `tensor_parallel_size`…) không còn nằm trong khóa; bản ghi cũ được chuyển bằng `scripts/migrate_cache_keys.py`.
- Cache lưu chuỗi thô; schema kiểm lại mỗi lần đọc. Output sai schema → `None` và `log.error`, không bỏ qua lặng lẽ.
- `--cache-only`: thiếu khóa thì báo đủ danh sách khóa thiếu, không gọi backend, CLI trả mã 3. Temperature khác 0 bị từ chối.
- Chạy thật: vLLM 0.34.0 trên Kaggle T4. Spike (báo cáo Phase 2): 7B AWQ 20/20 JSON đúng khuôn, 215 token/giây; vân tay cache Kaggle khớp máy cá nhân, nên cache mang về chạy lại được.

### 2.2. Phân loại (`vireg/classify`, `4-classification.md` mục 2)

- **Luật trước, không gọi LLM:** một bên rỗng → `ADDED`/`DELETED`; thân giống hệt (difflib ratio = 1) → `UNCHANGED`, hoặc `MOVED` nếu khác số hiệu/chương (G1 = B). C0 dùng lại hàm luật của B0.
- **C1:** zero-shot, prompt v2. **C2:** few-shot (3 cặp dev, `configs/fewshot/c2.yaml`) + CoT (`reasoning` đứng đầu). LLM chọn trong 8 nhãn; structured output của vLLM ép đúng tập nhãn.
- **Hậu xử lý tất định:** sắp nhãn theo thứ tự ưu tiên; `MOVED` do code quyết theo số hiệu; chốt chặn OBLIGATION (bỏ nhãn nếu số từ chỉ mức bắt buộc hai bên bằng nhau).
- **Trích dẫn:** LLM trả quote; code tìm vị trí nguyên văn (`locate_quote`), không thấy thì `-1/-1`.
- **Model:** Qwen2.5-7B-Instruct-AWQ (D2, chọn trên dev, mục 3.4).
- **B1:** cả hai văn bản trong một prompt, Qwen2.5-14B-Instruct-AWQ trên 2×T4, YaRN, `max_tokens` 16384 (D4).
- **Oracle** (c0, c1, c2): cặp lấy từ gold. **e2e** (`*_e2e`): cặp lấy từ A4 (`match_from: a4`).

## 3. Bảng số liệu (test, 510 dòng gold)

### 3.1. Phân loại

Nguồn: `tables.md › Phân loại › <config>/{all,easy,hard}`.

| config | subset | macro-F1 | coarse_acc | F1_REWORDED |
|---|---|---|---|---|
| c0 | all | 0.451 | 0.873 | 0.354 |
| c0 | easy | 0.192 | 0.727 | 0.129 |
| c0 | hard | 0.412 | 0.908 | 0.462 |
| c1 | all | 0.546 | 0.900 | 0.324 |
| c1 | easy | 0.395 | 0.778 | 0.087 |
| c1 | hard | 0.516 | 0.929 | 0.444 |
| c2 | all | 0.602 | 0.924 | 0.340 |
| c2 | easy | 0.599 | 0.929 | 0.286 |
| c2 | hard | 0.527 | 0.922 | 0.350 |
| c0_e2e | all | 0.429 | 0.624 | 0.337 |
| c0_e2e | easy | 0.196 | 0.667 | 0.148 |
| c0_e2e | hard | 0.387 | 0.613 | 0.429 |
| c1_e2e | all | 0.495 | 0.641 | 0.262 |
| c1_e2e | easy | 0.345 | 0.697 | 0.095 |
| c1_e2e | hard | 0.456 | 0.628 | 0.350 |
| c2_e2e | all | 0.521 | 0.661 | 0.233 |
| c2_e2e | easy | 0.544 | 0.838 | 0.286 |
| c2_e2e | hard | 0.433 | 0.618 | 0.222 |

F1 từng lớp, subset all (`runs/<config>/metrics.json`, `classification.all.per_class`, làm tròn 3 chữ số):

| Lớp | c0 | c1 | c2 | c2_e2e |
|---|---|---|---|---|
| ADDED | 1.0 | 1.0 | 1.0 | 0.919 |
| DELETED | 1.0 | 1.0 | 1.0 | 0.93 |
| MOVED | 0.783 | 0.8 | 0.815 | 0.769 |
| REWORDED | 0.354 | 0.324 | 0.34 | 0.233 |
| MODIFIED_NUMBER | 0.062 | 0.0 | 0.222 | 0.222 |
| MODIFIED_CONDITION | 0.0 | 0.339 | 0.393 | 0.237 |
| MODIFIED_SCOPE | 0.0 | 0.371 | 0.377 | 0.244 |
| MODIFIED_DEADLINE | 0.0 | 0.222 | 0.308 | 0.2 |
| UNCHANGED | 0.857 | 0.857 | 0.966 | 0.935 |

### 3.2. Trích dẫn và chi phí (subset all)

Nguồn: `tables.md › Phát hiện, trích dẫn, chi phí › <config>/all`. Token tính cả lần trúng cache (chi phí gốc); latency là thời gian ghi lúc chạy trên Kaggle.

| config | cit_valid (cit_n) | n_calls | prompt_tok | completion_tok | latency_ms |
|---|---|---|---|---|---|
| c0 | 1.000 (876) | 0 | 0 | 0 | 0 |
| c1 | 0.904 (949) | 265 | 327288 | 68918 | 397140 |
| c2 | 0.892 (869) | 265 | 737243 | 98115 | 765668 |
| c0_e2e | 1.000 (887) | 0 | 0 | 0 | 0 |
| c1_e2e | 0.924 (895) | 219 | 264038 | 55235 | 324390 |
| c2_e2e | 0.925 (864) | 219 | 602831 | 80401 | 621819 |

Số lần gọi lỗi schema (`runs/<config>/metrics.json`, `ops.n_errors`): c1 0, c2 2, c1_e2e 0, c2_e2e 1.

### 3.3. B1 so với pipeline (subset all)

| Chỉ số | B1 (14B, cả văn bản) | C2_e2e (= B2) | Con trỏ |
|---|---|---|---|
| macro-F1 | 0.071 | 0.521 | `tables.md › Phân loại › b1/all`, `c2_e2e/all` |
| coarse_acc | 0.129 | 0.661 | cùng mục |
| det_R | 0.009 | 0.674 | `tables.md › Phát hiện, trích dẫn, chi phí › b1/all`, `c2_e2e/all` |
| node_P / node_R | 0.941 / 0.372 | 0.988 / 0.990 | cùng mục |
| cit_valid (cit_n) | 0.292 (277) | 0.925 (864) | cùng mục |
| n_calls | 5 | 219 | cùng mục |
| prompt_tok / completion_tok | 132872 / 47095 | 602831 / 80401 | cùng mục |
| latency_ms | 6686734 | 621819 | cùng mục |

B1 có 1 Change trùng `pair_id` (`n_duplicate_changes` = 1, `runs/b1/metrics.json`).

### 3.4. Dev so với test (macro-F1, subset all)

| Config | Dev (50 dòng, `tables-dev.md`) | Test (510 dòng, `tables.md`) |
|---|---|---|
| c0 | 0.483 | 0.451 |
| c1 | 0.534 | 0.546 |
| c2 | 0.580 (0.615 trước khi dựng lại cache, mục 4) | 0.602 |
| c0_e2e | 0.432 | 0.429 |
| c1_e2e | không có số dev | 0.495 |
| c2_e2e | không có số dev (b2 cùng cặp, cùng prompt: 0.492) | 0.521 |
| b1 | 0.094 | 0.071 |

Chọn model (D2, dev 24 dòng, prompt v1, C1, `4-classification.md` mục 4.1): 7B macro-F1 0.542, trích dẫn hợp lệ 0.862, 270 s; 14B 0.488, 0.446, 869 s. Chốt 7B.

## 4. Phân tích

- **Thứ tự C2 > C1 > C0 giữ trên test** (oracle 0.602 > 0.546 > 0.451). Khoảng cách C2–C1 trên test (0.056) gần với dev (0.046).
- **Ghép cặp kéo điểm xuống nhiều hơn phân loại.** C2 từ 0.602 (oracle) xuống 0.521 khi dùng cặp của A4. Nguồn lỗi chính là ghép (`docs/report/final/tv-ghep-cap.md` mục 4).
- **Các lớp `MODIFIED_*` vẫn yếu.** F1 của C2 cho CONDITION 0.393, SCOPE 0.377, DEADLINE 0.308, NUMBER 0.222. ADDED/DELETED gần như luôn đúng vì do luật quyết ở chế độ oracle.
- **REWORDED: luật không thua LLM trên tập khó (kết quả âm).** hard F1_REWORDED c0 0.462, c1 0.444, c2 0.350. Trên tập dễ thì ngược lại (c0 0.129, c2 0.286). Phân tích thêm ở `docs/report/rebuttal.md` mục 1.
- **Few-shot + CoT đắt và không giúp trích dẫn.** Prompt tăng từ 327288 (c1) lên 737243 (c2) token. cit_valid của c2 (0.892) thấp hơn c1 (0.904). Ở Full, Verifier sửa phần trích dẫn này.
- **B1 hỏng cả khi dùng 14B.** det_R 0.009, cit_valid 0.292, chậm hơn c2_e2e hơn 10 lần (latency 6686734 so với 621819 ms). Lý do đã thấy ở dev: B1 tự gom Khoản theo cách riêng nên không trùng `pair_id` của gold, và bịa id (`4-classification.md` mục 4.4).
- **Lỗi schema được giữ lại, không bỏ qua:** dòng lỗi có `labels = []` và được chấm là `ERROR`.

**Ghi chú về số dev của C2 (0.615 → 0.580).** Cache chỉ giữ một câu trả lời cho mỗi prompt. 37 cặp của C2 oracle có cùng prompt (cùng khóa cache) với classify của B2/Full, và cache giữ câu trả lời của lượt Full. vLLM không tất định giữa các phiên GPU (`docs/report/6-agent.md` mục 3.5), nên câu trả lời của hai phiên khác nhau ở một số cặp. Sau khi dựng lại cache ngày 08/12, macro-F1 dev của C2 là 0.580 thay vì 0.615 (commit `a7dfb7a`, `config-freeze.md` mục 5). C2 vẫn tốt nhất trên dev (C1 0.534), nên lựa chọn C2 cho B2/Full không đổi.

## 5. Hạn chế

- Dev chỉ có 50 dòng; prompt v2 được chỉnh trên 24 dòng đầu, và 3 cặp few-shot nằm trong dev.
- Gold test không có `MODIFIED_OBLIGATION` làm nhãn đầu; chốt chặn OBLIGATION chỉ được kiểm trên tập nhiễu.
- Kết quả phụ thuộc cache: chạy lại classify trên GPU có thể ra khác do vLLM không tất định; bản chuẩn là file đã commit và cache đã lưu.
- So sánh B1 (14B) với pipeline (classify 7B) không cùng model, lệch về phía có lợi cho B1.
- Gold do Claude gán trước rồi người duyệt; độ tin cậy của gold test chưa được đo.

## 6. Cách chạy lại

| Bước | Lệnh | Input | Output |
|---|---|---|---|
| Chuyển khóa cache cũ | `python scripts/migrate_cache_keys.py --config configs/c1.yaml configs/c2.yaml` | `cache/llm` (không trong git, D6) | bản ghi theo khóa mới |
| Phân loại (không GPU) | `python -m vireg run --config configs/c2.yaml --stage classify --cache-only` (tương tự c1, c*_e2e, b1; c0 không cần cache) | `data/parsed/<cặp>/`, gold (oracle) hoặc `runs/a4/<cặp>/pairs.jsonl` (e2e), `cache/llm` | `runs/<cfg>/<cặp>/changes.jsonl`, `llm_calls.classify.jsonl` |
| Phân loại trên Kaggle (lệnh nặng) | notebook `notebooks/kaggle_run.ipynb`, rồi tải `out.zip` về và chạy lại `--cache-only` | như trên | như trên, kèm `cache/llm` |
| Chấm | `python -m vireg run --config configs/<cfg>.yaml --stage evaluate` | `runs/<cfg>/<cặp>/`, gold test | `runs/<cfg>/metrics.json` |
| Bảng | `python -m vireg report --configs c0 c1 c2 c0_e2e c1_e2e c2_e2e b1 --out <file.md>` | `runs/*/metrics.json` | bảng markdown |
