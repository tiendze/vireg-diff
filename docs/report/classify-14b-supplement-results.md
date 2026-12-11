# Kết quả bổ sung: Full Coverage IDF với classify 14B

Ngày: 11/12/2026 · Người làm: TV4 (Phân loại) · Việc do TV1 giao: chạy 14B trên toàn pipeline.

## 1. Đã làm gì

- Lấy cấu hình cải tiến đã chọn của TV3, **Full Coverage IDF**: ghép A4 Coverage √IDF, classify C2, verify 14B. Chỉ đổi **model classify từ Qwen2.5-7B sang Qwen2.5-14B-Instruct-AWQ**. Ghép cặp, few-shot, ngưỡng và verify giữ nguyên.
- Chạy hai biến thể prompt:
  - `full_coverage_idf_14b_v2`: prompt **v2**, đúng prompt đã khóa ở `config-freeze`. So với TV3 chỉ khác đúng một yếu tố là model.
  - `full_coverage_idf_14b_v3`: prompt **v3** (commit `bad5300`), chạy thêm để tham khảo.
- Cả hai config có `split: test, locked: true` **trước khi chạy**. Sau khi xem số không chỉnh gì.
- Chạy trên Kaggle (2×T4), Version #6 ngày 10–11/12. Kết quả đã đẩy lên nhánh `exp/classify-phase8`: `709a474` (v2), `c5b4bae` (v3).
- Chấm lại trên máy cho cả ba config bằng cùng một evaluator. Số của TV3 tái lập đúng: test macro-F1 0,5655, F1 ghép 0,7475.

### Quyết định và lý do

| Quyết định | Lý do |
|---|---|
| Giữ nguyên ghép cặp và verify của TV3 | Để mức tăng chỉ đến từ model classify, so được thẳng với Full Coverage IDF 7B |
| Coi v2 là kết quả chính | v2 là prompt đã khóa. v3 được chỉnh trên dev nên chỉ dùng tham khảo |
| `max_tokens` 2048, `max_model_len` 9216 | Đo ngày 09/12: 14B với 1024 token bị cắt 12/265 lần; prompt dài nhất 6.270 token |
| Classify chạy `tensor_parallel_size: 2` | 14B AWQ cần 2×T4. Tham số này không nằm trong khóa cache |

## 2. Kết quả

Metrics gốc (test): [14B v2](../../runs/full_coverage_idf_14b_v2/metrics.json) · [14B v3](../../runs/full_coverage_idf_14b_v3/metrics.json) · [7B, TV3](../../runs/full_matching_test_kaggle/runs/full_coverage_idf/metrics.json). Đầu ra đầy đủ (`pairs`, `changes`, `verified`, `llm_calls`) ở nhánh `exp/classify-phase8`. Liên quan: [kết quả ghép cặp bổ sung của TV3](matching-supplement-results.md), [cấu hình khóa Phase 8](config-freeze.md).

### Test (510 cặp gold, p1–p5)

| Chỉ số | Full Coverage IDF 7B (TV3) | **14B, prompt v2** | 14B, prompt v3 |
|---|---:|---:|---:|
| F1 ghép cặp | 74,75% | 74,75% | 74,75% |
| **Macro-F1 phân loại** | 56,55% | **62,87%** (+6,32) | 62,81% (+6,26) |
| Độ chính xác nhãn thô (coarse) | 74,12% | 76,08% | 75,69% |
| Số cặp đúng nhãn chính | 321 | **359** | 357 |
| Recall phát hiện thay đổi | 76,71% | 76,94% | 76,26% |
| Số ca `NO_MATCH` | 100 | 100 | 100 |
| Số ca `ERROR` (output sai schema) | 1 | 2 | 5 |
| Trích dẫn khớp nguyên văn | 872/872 | 855/855 | 858/858 |
| Gián tiếp: precision / recall | 83,3% / 38,5% | 77,8% / 53,8% | 80,0% / 61,5% |

F1 theo nhãn trên test (7B → 14B v2):

| Nhãn | 7B | 14B v2 | 14B v3 |
|---|---:|---:|---:|
| REWORDED | 0,340 | 0,645 | 0,688 |
| MODIFIED_CONDITION | 0,244 | 0,476 | 0,487 |
| MODIFIED_DEADLINE | 0,333 | 0,533 | 0,615 |
| MODIFIED_SCOPE | 0,275 | 0,382 | 0,241 |
| MODIFIED_NUMBER | 0,222 | 0,000 | 0,000 |
| MOVED | 0,815 | 0,733 | 0,733 |
| UNCHANGED | 0,958 | 0,986 | 0,986 |
| ADDED / DELETED | 0,973 / 0,930 | không đổi | không đổi |

### Dev (50 cặp)

| Chỉ số | 7B (TV3) | 14B v2 | 14B v3 |
|---|---:|---:|---:|
| F1 ghép cặp | 83,81% | 83,81% | 83,81% |
| Macro-F1 phân loại | 57,12% | **63,87%** | 59,16% |
| Coarse accuracy | 84,0% | 76,0% | 82,0% |

### Chi phí (Kaggle 2×T4, 0 đồng)

| | 14B v2 | 14B v3 |
|---|---:|---:|
| Classify: số lần gọi / lỗi schema | 220 / 7 | 220 / 9 |
| Classify: latency cộng dồn | 984 s | 1.114 s |
| Verify: số lần gọi | 83 | 81 |
| Token (prompt / completion), classify | 602k / 82k | 625k / 88k |

## 3. Nhận xét

- **14B tăng macro-F1 test thêm 6,3 điểm** (56,55% → 62,87%) mà không đổi gì khác. Phần tăng chủ yếu ở các nhãn ngữ nghĩa: REWORDED, MODIFIED_CONDITION, MODIFIED_DEADLINE. Đó đúng là phần 7B yếu nhất.
- **Tối đa có thể của bước phân loại bị chặn bởi ghép cặp:** 100 ca `NO_MATCH` giữ nguyên ở cả ba cấu hình, vì phần ghép không đổi.
- **Prompt v3 không hơn v2 trên test** (62,81% so với 62,87%), dù được chỉnh trên dev. Không nên đổi prompt.
- **Điểm yếu còn lại:**
  - MODIFIED_NUMBER về 0 trên test. Nhãn này rất ít mẫu, nên một vài ca sai là đủ làm F1 về 0.
  - MOVED giảm từ 0,815 xuống 0,733.
  - Coarse accuracy trên dev giảm (84% → 76%) dù test tăng. Dev chỉ có 50 cặp nên dao động mạnh.
- **Lỗi schema:** 7 output (v2) và 9 output (v3) bị cắt ở 2048 token. Các output này được ghi `error` và tính là `ERROR` khi chấm, không bị bỏ qua lặng lẽ. Nguyên nhân là model lặp chữ, không phải do giới hạn token quá nhỏ.
- **Nhiễu vLLM:** giữa hai phiên Kaggle khác nhau đã đo được dao động khoảng ±0,03 macro-F1 trên dev. Mức tăng 6,3 điểm trên 510 cặp test lớn hơn mức nhiễu này.

## 4. Module, input/output, lệnh chạy

| Mục | Nội dung |
|---|---|
| Config mới | `configs/full_coverage_idf_14b_v2.yaml`, `configs/full_coverage_idf_14b_v3.yaml` (nhánh `feat/classify`, `72eefdc`) |
| Script | `scripts/kaggle_phase4.py`: thêm `--stages` để chạy match → classify → verify trước evaluate; tên secret GitHub đổi được qua biến `VIREG_GH_SECRET` (`15e04f9`) |
| Input | `data/parsed/p1–p5` (nhánh `data/kaggle-parsed`); `runs/a4/*/scores.json` (điểm A4 trong git, dùng `scores_from: a4`) |
| Output | `runs/full_coverage_idf_14b_{v2,v3}/<doc_pair>/{pairs,changes,verified}.jsonl`, `llm_calls.*.jsonl`, `metrics.json` — nhánh `exp/classify-phase8` |
| Lệnh Kaggle (cell 3) | `python scripts/kaggle_phase4.py --data-branch data/kaggle-parsed --push-branch exp/classify-phase8 --stages match classify verify --configs full_coverage_idf_14b_v2`, rồi `git checkout bad5300 -- vireg/classify/prompts.py` và chạy lại với `--configs full_coverage_idf_14b_v3` |
| Lệnh chấm | `python -m vireg run --config configs/full_coverage_idf_14b_v2.yaml --stage evaluate` (test); dev dùng bản sao config với `split: dev` |

Ghi chú về các config đã khóa: khi gộp `main` vào `feat/classify`, git đã tự ghép cờ `locked: true` của TV1 với model 14B của nhánh này. Mình đã trả `c1`, `c2`, `c1_e2e`, `c2_e2e` và `prompts.py` về đúng bản trên `main` (7B, v2). Các config đã khóa không bị đổi.

## 5. Việc còn dở và bước tiếp theo

- TV1 quyết định có đưa **Full Coverage IDF 14B (v2)** vào bảng kết quả cuối hay không, và đặt nó vào báo cáo nào (`tong-hop.md`, `tv-phan-loai.md`).
- Nếu cần đưa vào `main`: gộp nhánh `feat/classify`. Nhánh này đã có 2 config, `scripts/kaggle_phase4.py`, `metrics.json` của hai run và báo cáo này. Việc gộp do TV1 làm.
- Cache 14B nằm trong `out.zip` của Kaggle Version #6. Nếu cần dựng lại demo bằng `--cache-only` thì tải file này về.
- Báo cáo cuối của TV4 (`docs/report/final/tv-phan-loai.md`) vẫn là bản nháp TV1 soạn. Cần bổ sung mục này sau khi TV1 duyệt.
