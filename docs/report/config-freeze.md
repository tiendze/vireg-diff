# Khóa cấu hình trước lượt chạy test (Phase 8, Task 8.2)

Ngày: 08/12/2026 · Branch: `exp/phase8` · Tag `config-freeze` đánh dấu commit khóa.

Từ commit này, các config dưới đây có `split: test` và `locked: true`. Không đổi model, ngưỡng, prompt hay few-shot nữa. Mỗi config chạy trên test đúng một lần sau tag. Kết quả xấu thì báo cáo, không chỉnh.

## 1. Config đã khóa

Mức ghép đều là `khoan` (trừ hai config synth: `dieu`). Cột model: 7B = Qwen2.5-7B-Instruct-AWQ, 14B = Qwen2.5-14B-Instruct-AWQ.

| Config | Ghép (method / level / threshold) | Phân loại (method / oracle / match_from / few-shot) | Verify (verifier / resolver) | Model |
|---|---|---|---|---|
| a0 | a0 / khoan / không | none | tắt / tắt | không |
| a1 | a1 / khoan / không | none | tắt / tắt | không |
| a2 | a2 / khoan / không | none | tắt / tắt | không |
| a3 | a3 / khoan / không | none | tắt / tắt | không |
| a4 | a4 / khoan / 0,96 | none | tắt / tắt | không |
| b0 | a0 / khoan / không | c0 / không / không / không | tắt / tắt | không |
| b1 | none / khoan / không | b1 / không / không / không | tắt / tắt | classify: 14B |
| b2 | a4 / khoan / 0,96 | c2 / không / không / c2.yaml | tắt / tắt | classify: 7B |
| full | a4 / khoan / 0,96 | c2 / không / không / c2.yaml | bật / bật | classify: 7B; verify: 14B |
| c0 | none / khoan / không | c0 / oracle / không / không | tắt / tắt | không |
| c1 | none / khoan / không | c1 / oracle / không / không | tắt / tắt | classify: 7B |
| c2 | none / khoan / không | c2 / oracle / không / c2.yaml | tắt / tắt | classify: 7B |
| c0_e2e | none / khoan / không | c0 / không / a4 / không | tắt / tắt | không |
| c1_e2e | none / khoan / không | c1 / không / a4 / không | tắt / tắt | classify: 7B |
| c2_e2e | none / khoan / không | c2 / không / a4 / c2.yaml | tắt / tắt | classify: 7B |
| synth_b2 | a0 / dieu / không | c2 / không / không / c2.yaml | tắt / tắt | classify: 7B |
| synth_full | a0 / dieu / không | c2 / không / không / c2.yaml | bật / bật | classify: 7B; verify: 14B |

`synth_b2` và `synth_full` đã khóa từ trước (Phase 7); lần này chỉ kiểm lại. Không khóa: `full_14b`, `spike_*`, `trial_*`, `example`.

## 2. Giá trị cố định

| Mục | Giá trị |
|---|---|
| `PROMPT_VERSION` (`vireg/classify/prompts.py`) | `v2` |
| Few-shot C2 | `configs/fewshot/c2.yaml`, 3 cặp, đều `split = dev` (`load_fewshot` báo `LeakError` nếu không phải dev) |
| Cặp few-shot | `p2@old/d2/k1\|p2@new/d2/k1` (MODIFIED_CONDITION); `p3@old/d1/k1\|p3@new/d1/k1` (MODIFIED_SCOPE); `p2@old/d1/k2\|p2@new/d1/k2` (UNCHANGED) |
| Ngưỡng A4 | 0,96 |
| `rrf_k` | 60 (mặc định `MatchCfg`, không ghi đè) |
| `top_k` | 5 (mặc định `MatchCfg`, không ghi đè) |
| Mức ghép | `khoan` |
| Verify `max_steps` | 4 (mặc định `VerifyCfg`) |
| `temperature` | 0 (mặc định `LLMCfg`) |
| `max_tokens` | 1024 cho mọi config trừ b1: 16384 (b1 liệt kê mọi thay đổi của cả văn bản) |

Model và phiên bản (HF revision):

| Vai trò | Model | model_version |
|---|---|---|
| Classify (c1, c2, b2, full, `*_e2e`, synth) | Qwen/Qwen2.5-7B-Instruct-AWQ | `b25037543e9394b818fdfca67ab2a00ecc7dd641` |
| B1 | Qwen/Qwen2.5-14B-Instruct-AWQ | `539535859b135b0244c91f3e59816150c8056698` |
| Verify (full, synth_full) | Qwen/Qwen2.5-14B-Instruct-AWQ | `539535859b135b0244c91f3e59816150c8056698` |

## 3. Kiểm tra cùng model (Bước 3)

Lệnh (nguyên văn):

```
python -c "import glob,yaml;print({(c['llm']['model'],c['llm']['model_version']) for f in glob.glob('configs/*.yaml') if (c:=yaml.safe_load(open(f,encoding='utf-8'))).get('llm') and c.get('locked') and not f.endswith('_7b.yaml')})"
```

Kết quả:

```
{('Qwen/Qwen2.5-14B-Instruct-AWQ', '539535859b135b0244c91f3e59816150c8056698'), ('Qwen/Qwen2.5-7B-Instruct-AWQ', 'b25037543e9394b818fdfca67ab2a00ecc7dd641')}
```

Ra hai cặp thay vì một. Điều này được chấp nhận, vì quy tắc là **một model cho mỗi vai trò**:

- Mọi lần gọi classify của C1, C2, B2, Full (và `*_e2e`, synth) dùng chung một model + phiên bản: 7B.
- B1 dùng 14B theo quyết định D4 (03/12/2026): 14B trên 2×T4 kèm YaRN, vì p3 dài 32.525 token, sát trần 32.768 của Qwen2.5.
- Stage verify của Full dùng 14B theo quyết định Phase 6 (06/12/2026), xem `docs/report/6-agent.md` §3.6. Lệnh kiểm trên chỉ đọc khối `llm` ở gốc, không đọc `verify.llm`, nên không thấy cặp này.

Không đổi lệnh hay config cho ra một cặp.

## 4. Quyết định trước khi khóa (08/12/2026)

- b2 và full giữ ghép a4 + phân loại c2. Trên dev: ghép a4 có F1 0,697 (tốt nhất); c2 có macro-F1 0,580 (tốt nhất), c1 có 0,534. Xem `docs/report/tables-dev.md`.
- Prompt giữ ở `v2`. Không sửa prompt cho dấu L-marker; chỉ dọn phần hiển thị trong demo.
- Không tạo config `*_7b` (D4 chọn 14B cho B1).

## 5. Trạng thái cache LLM dùng cho test

`cache/llm` không nằm trong git (quyết định D6). Đã dựng lại ngày 08/12/2026 từ:

| Nguồn | Nội dung |
|---|---|
| `origin/exp/classify-dev-runs-v2` | c1, c2 (535 bản ghi) |
| `out.zip`, `out_2.zip` | b1 |
| `out_full.zip` | classify của b2, full (293 bản ghi) |
| `out_full_14b.zip` | verify (57 bản ghi) |
| bản sao lưu cục bộ | 2 bản ghi B1 (p1, p2) |

`scripts/migrate_cache_keys.py` chuyển bản ghi từ trước commit `177f274` sang khóa hiện tại: chép 393, đã có 145, không đổi 350, không khớp 0.

Kiểm:

- `runs/full` tái lập đúng.
- c1 và b1 (p3–p5) giống bản gốc trên Kaggle.
- Số dev của b1 và c1 tái lập đúng.
- Oracle của c2 dùng chung 37 prompt với b2/full, mà cache chỉ giữ một câu trả lời cho mỗi prompt (giữ câu của lượt Full). Vì vậy macro-F1 dev của c2 là 0,580, không phải 0,615 như trong phiên Kaggle riêng của nó.

`split` không nằm trong khóa cache, và classify chạy trên cả văn bản (oracle = mọi dòng gold). Do đó dự đoán test của p1–p5 lấy từ cache này (`--cache-only`). Chỉ `c1_e2e` (thiếu 74 khóa) và `synth_b2`/`synth_full` cần chạy trên Kaggle.

## 6. Bộ synth

Đã bỏ 6 dòng gold bị loại bằng tay (commit `69066d7`, `docs/report/synth-spotcheck.csv`). Sinh lại synth sẽ khôi phục 6 dòng này.

## 7. Quy tắc

Mỗi config đã khóa được chấm trên test đúng một lần sau tag `config-freeze`. Kết quả xấu thì báo cáo như vậy, không chỉnh config, prompt hay few-shot rồi chạy lại.
