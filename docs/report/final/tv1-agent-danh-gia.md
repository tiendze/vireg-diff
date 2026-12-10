# Báo cáo cuối: Agent kiểm chứng và đánh giá

Thành viên: TV1, nhóm trưởng (tiendze) · Branch: `exp/phase8` · Ngày: 09/12/2026

Số test lấy từ `docs/report/tables.md` (chấm một lần sau tag `config-freeze`, commit `d873d0b`). Con trỏ dạng `tables.md › <mục> › <config>/<subset>/<cột>`. Số dev lấy từ `docs/report/tables-dev.md`. Thống kê hành động của agent lấy từ `docs/report/rebuttal.md` mục 4 (kèm script tính lại).

## 1. Vai trò và phần việc

Nhóm trưởng phụ trách Agent (Verifier + Reference Resolver, `vireg/agent`) và Đánh giá (`vireg/eval`), các config `b0`, `b2`, `full`. Ngoài ra nhóm trưởng làm nền móng Phase 0 (schema, CLI), tập nhiễu tổng hợp và demo web (Phase 7), khóa cấu hình và các bảng tổng hợp ở Phase 8.

| Phần việc | Commit | Báo cáo |
|---|---|---|
| Schema chung, config, CLI, stage registry | `2fa7a89` và Phase 0 (tag `schema-v1`) | `docs/report/0-foundation.md` (chưa commit) |
| Đánh giá: B0/C0, gold, chia split, kappa, metric, stage `evaluate`, `report`, lấy mẫu lỗi | `0e9c50e`, `5d20bac`, `3ccac89`, `fd3b400`, `8f12775`, `8c90fb0`, `2e02fe1`, `2de39c9`, `750dd6d`, `a5a4c96`, `fd4021c`, `089e4cb`; chia split `d3192d3` | `docs/report/5-evaluation.md` |
| Agent: Verifier, công cụ và vòng ReAct của Resolver, stage `verify`, config `b2`/`full`, chạy dev, ép `finish`, verify 14B | `e1d5bce`, `2783e0a`, `94c891c`, `b1e4034`, `7950387`, `c5877ef`, `978aae2`, `17e5c98`, `303a73f`, `a64a337`, `8307a55`, `ea5a476`, `2a8fd09`, `9690fc7`, `7a20647` | `docs/report/6-agent.md` |
| Tập nhiễu và demo web | `b2bf867` … `564ee36` | `docs/report/7-synthetic-demo.md` |
| Phase 8: sửa synth, bảng dev, khóa cấu hình, chạy và chấm test, bảng tổng hợp, phản biện | `9535954`, `c0c7191`, `e6b37bc`, `69066d7`, `a7dfb7a`, `d873d0b` (tag `config-freeze`), `bee416f`, `6386069`, `ae103fe`, `46e56e6` | `config-freeze.md`, `tables.md`, `rebuttal.md`, `8-experiments-report.md` |

## 2. Phương pháp

### 2.1. Verifier (`vireg/agent/verifier.py`, `6-agent.md` mục 2.1)

Với mỗi trích dẫn của mỗi Change: hợp lệ (`tree.text[s:e] == quote`) thì giữ; node ngoài cặp thì loại; tìm lại được bằng code (nguyên văn hoặc bỏ qua khác biệt khoảng trắng) thì thay (`relocated`); còn lại gom vào **một** `complete_batch`, LLM trả câu nguyên văn ngắn nhất, code định vị lại, hợp lệ thì thay (`repaired`), không thì loại (`dropped`). Change không phải UNCHANGED mà hết trích dẫn được ghi `unsupported`. Verifier không bao giờ đổi nhãn.

### 2.2. Reference Resolver (`vireg/agent/resolver.py`, `tools.py`)

- **Ứng viên:** Change có nhãn chính UNCHANGED/MOVED/REWORDED (kể cả cặp UNCHANGED do luật ratio = 1) mà node có `refs` hoặc dùng thuật ngữ trong "Giải thích từ ngữ".
- **Ba công cụ** tra cứu: `get_node`, `get_change`, `get_term`. Công cụ không bao giờ raise; id lạ trả "không tìm thấy".
- **Vòng ReAct:** mỗi bước LLM trả `{thought, action, arg, indirect, via_refs, explanation}`; mọi ứng viên chưa xong được gửi trong một lô. Tối đa 4 bước; ở bước cuối request dùng schema chỉ cho phép `finish` (`forced finish`).
- **Kết luận:** `via_refs` chỉ giữ id có thật; `indirect = true` mà không còn ref hợp lệ thì thành `false`. Nhãn chính giữ nguyên `UNCHANGED` theo quy tắc của dự án.
- **Model:** stage verify dùng Qwen2.5-14B-Instruct-AWQ, classify dùng 7B (quyết định 06/12, `6-agent.md` mục 3.6 và 5). Đây là ngoại lệ có chủ ý với quy tắc "mọi cấu hình cùng model": B2 và Full dùng cùng 7B cho phần chung.

### 2.3. Thư viện đánh giá (`vireg/eval`, `5-evaluation.md` mục 2)

- **Ghép cặp:** Recall@k, MRR theo `Candidate.rank`; P/R/F1 mức cặp (cặp tách/gộp chỉ đúng khi trùng hoàn toàn).
- **Phân loại:** nối dự đoán với gold theo `pair_id` (quy tắc G5): không có Change cùng `pair_id` mà có Change chạm node của dòng → `NO_MATCH` (tính là sai); `labels = []` → `ERROR`. macro-F1 trên nhãn đầu, chỉ trên lớp có trong gold; `coarse_acc` gộp mọi `MODIFIED_*`.
- **Phát hiện:** theo cặp (G5) và theo node (P/R/F1 trên node gold).
- **Gián tiếp:** chỉ trên dòng gold có `has_crossref`. **Trích dẫn:** hợp lệ khi `tree.text[char_start:char_end] == quote`. **Vận hành:** số lời gọi, token, latency từ `llm_calls.*.jsonl`.
- Mỗi nhóm metric có ba tập con `all`, `easy`, `hard`. `evaluate` từ chối khi thiếu file hoặc `changes.jsonl` mới hơn `verified.jsonl`.

### 2.4. Khóa cấu hình và chạy test

17 config đặt `split: test`, `locked: true` ở commit `d873d0b` (tag `config-freeze`). Giá trị cố định ghi ở `docs/report/config-freeze.md`. Mỗi config được chấm trên test đúng một lần sau tag; không chỉnh gì sau khi xem kết quả.

## 3. Bảng số liệu

### 3.1. B0 trên test (A0 + luật C0)

| subset | Ghép F1 | macro-F1 | coarse_acc | F1_REWORDED | det_R |
|---|---|---|---|---|---|
| all | 0.377 | 0.258 | 0.353 | 0.067 | 0.308 |
| easy | 1.000 | 0.192 | 0.727 | 0.129 | 1.000 |
| hard | 0.240 | 0.158 | 0.263 | 0.000 | 0.263 |

Nguồn: `tables.md › Ghép cặp › b0/*/F1`, `Phân loại › b0/*`, `Phát hiện, trích dẫn, chi phí › b0/*/det_R`.

### 3.2. B2 so với Full (test thật và tập nhiễu)

| Chỉ số | B2 | Full | Con trỏ |
|---|---|---|---|
| macro-F1 (thật, all) | 0.521 | 0.521 | `tables.md › Phân loại › b2/all`, `full/all` |
| Gián tiếp R / P (thật, all, n = 111) | 0.000 / 0.000 | 0.385 / 0.714 | `tables.md › Gián tiếp › b2/all`, `full/all` |
| Gián tiếp R / P (thật, easy, n = 15) | 0.000 / 0.000 | 1.000 / 1.000 | `tables.md › Gián tiếp › full/easy` |
| Gián tiếp R / P (thật, hard, n = 96) | 0.000 / 0.000 | 0.111 / 0.333 | `tables.md › Gián tiếp › full/hard` |
| cit_valid (thật, all) | 0.925 (cit_n 864) | 1.000 (cit_n 863) | `tables.md › Phát hiện, trích dẫn, chi phí › b2/all`, `full/all` |
| n_calls / latency_ms (thật) | 219 / 621819 | 276 / 764366 | cùng mục |
| macro-F1 (synth, all) | 0.791 | 0.791 | `tables.md › Phân loại › synth_b2/all`, `synth_full/all` |
| Gián tiếp R / P (synth, all, n = 141) | 0.000 / 0.000 | 0.273 / 0.750 | `tables.md › Gián tiếp › synth_*/all` |
| cit_valid (synth, all) | 0.973 (cit_n 632) | 1.000 (cit_n 626) | `tables.md › Phát hiện, trích dẫn, chi phí › synth_*/all` |

Cột `n` của mục Gián tiếp là số dòng gold có `has_crossref`. Số ca gold dương: thật 13, synth 11 (`rebuttal.md` mục 4.1). Vậy thật R 0.385 = 5/13, synth R 0.273 = 3/11.

### 3.3. Hành động của agent (cả văn bản; `rebuttal.md` mục 4.2)

| Chỉ số | Full (p1–p5) | synth_full |
|---|---|---|
| Số Change | 618 | 318 |
| Nhãn khác B2 | 0 | 0 |
| Trích dẫn tìm lại bằng code / sửa bằng LLM / bị loại | 61 / 13 / 1 | 6 / 9 / 6 |
| Ứng viên Resolver | 17 | 128 |
| `get_change` / `get_term` / `get_node` / `finish` | 26 / 1 / 0 / 17 | 204 / 1 / 7 / 128 |
| Số bước 2 / 3 / 4 | 9 / 6 / 2 | 69 / 34 / 25 |
| Bị ép kết thúc ở bước cuối | 2 | 25 |
| Kết luận `indirect = true` | 9 | 4 |
| Lời gọi LLM ở verify / lỗi | 57 / 0 | 349 / 0 |
| Token verify (prompt / completion) | 32272 / 4802 | 293522 / 27188 |

### 3.4. Dev so với test

| Chỉ số (subset all) | Dev (50 dòng, `tables-dev.md`) | Test (510 dòng, `tables.md`) |
|---|---|---|
| macro-F1 B2 = Full | 0.492 | 0.521 |
| cit_valid B2 / Full | 0.904 / 1.000 | 0.925 / 1.000 |
| Gián tiếp Full R / P | 1.000 / 1.000 (1 ca dương) | 0.385 / 0.714 (13 ca dương) |
| det_R B2 = Full | 0.700 | 0.674 |

## 4. Phân tích

- **Agent không đổi nhãn, chỉ sửa trích dẫn và quyết định gián tiếp.** macro-F1 của B2 và Full bằng nhau ở mọi tập, đúng như thiết kế.
- **cit_valid 1.000 của Full là hệ quả của thiết kế** (Verifier chỉ giữ trích dẫn qua cùng định nghĩa với metric). Bằng chứng thật là Verifier sửa thay vì bỏ: 61 + 13 trích dẫn được cứu, chỉ 1 bị loại trên p1–p5.
- **Recall gián tiếp thấp, cỡ mẫu nhỏ.** Trên dev, 14B bắt được ca dương duy nhất (1/1) và đó là lý do chọn 14B cho verify. Trên test chỉ còn 5/13; trên tập khó R 0.111. Kết quả dev 1/1 không đủ để dự báo.
- **Phần lớn ca sót gián tiếp trên dữ liệu thật do bước trước** (`rebuttal.md` mục 4.3): trong 13 ca dương, 5 đúng, 3 sai ở ghép (không có Change cùng `pair_id`), 4 sai ở phân loại (bị gọi `MODIFIED_*` nên không thành ứng viên), 1 do agent kết luận sai. Trên synth thì ngược lại: cả 11 ca đều là ứng viên, agent chỉ đúng 3; 6 ca agent tự `finish` với `indirect = false`.
- **Chi phí agent nhỏ:** thêm 57 lời gọi, 32272 + 4802 token và 142547 ms so với B2 trên dữ liệu thật (`tables.md`: 276 − 219 lời gọi, 764366 − 621819 ms).
- **Đánh giá:** nguồn lỗi lớn nhất của Full là ghép cặp. Trong ma trận nhầm lẫn của Full trên test, 145/218 dòng sai nhãn là `NO_MATCH` (`runs/full/metrics.json`). Mẫu 30 ca sai có nguyên nhân tự động: ghép 20, phân loại 10, trong đó 2 ca còn sai cờ gián tiếp (`docs/report/error-sample.csv`, cột `cause_auto`; cột `cause` của người vẫn trống).

## 5. Hạn chế

- Indirect chỉ có 13 ca dương trên test thật và 11 trên synth; chênh một ca là đổi nhiều điểm.
- Resolver chưa kiểm tất định `via_refs` phải thuộc `refs` của node và không phải chính node (`6-agent.md` mục 5). Vài dương tính giả đã thấy ở dev có dạng này.
- Verify dùng 14B còn classify dùng 7B: lệch khỏi quy tắc cùng model, đã ghi rõ.
- Chất lượng lời giải thích chưa được chấm: `docs/report/explanation-check.csv` (30 lời giải thích) chờ người chấm. Không để LLM chấm.
- Metric phát hiện theo node không xét đúng cặp hay đúng nhãn; phải đọc cùng precision.
- Gold: kappa chỉ có trên 30 hàng thử (dev, hướng dẫn v1); không có số đo độ tin cậy cho gold test (`docs/report/final/tv-du-lieu.md` mục 5).
- vLLM không tất định giữa các phiên; bản chuẩn là file đã commit và cache đã lưu.

## 6. Cách chạy lại

| Bước | Lệnh | Input | Output |
|---|---|---|---|
| Verify (không GPU) | `python -m vireg run --config configs/full.yaml --stage verify --cache-only` | `runs/full/<cặp>/changes.jsonl`, cây, `cache/llm` | `runs/full/<cặp>/verified.jsonl`, `llm_calls.verify.jsonl` |
| B2 | `python -m vireg run --config configs/b2.yaml --stage verify` (tắt Verifier/Resolver: chép nguyên) | `runs/b2/<cặp>/changes.jsonl` | `runs/b2/<cặp>/verified.jsonl` |
| B0 | `python -m vireg run --config configs/b0.yaml --stage match`, rồi `--stage classify` | cây | `runs/b0/<cặp>/{pairs,changes}.jsonl` |
| Chấm | `python -m vireg run --config configs/<cfg>.yaml --stage evaluate` | `runs/<cfg>/<cặp>/`, gold test | `runs/<cfg>/metrics.json` |
| Bảng tổng hợp | `python -m vireg report --configs b0 b1 b2 full a0 a1 a2 a3 a4 c0 c1 c2 c0_e2e c1_e2e c2_e2e synth_b2 synth_full --out docs/report/tables.md` | 17 file `metrics.json` | `docs/report/tables.md` |
| Thống kê agent | script `agent_stats.py`, `gold_indirect.py`, `gold_pos_candidates.py` trong `rebuttal.md` mục 4.3 | `runs/full`, `runs/b2`, `runs/synth_*`, `gold/` | in ra màn hình |
| Mẫu ca sai | `python -m vireg.eval.errors --config full --n 30 --seed 2026 --out <file>` (ghi ra file khác để không ghi đè cột `cause` đã điền) | như `evaluate` | CSV ca sai |
