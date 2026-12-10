# Báo cáo tổng hợp ViReg-Diff

Nhóm 4 người, môn "Các kỹ thuật lập trình trong AI" (UIT) · Người viết: trưởng nhóm · Branch: `exp/phase8` · Ngày: 09/12/2026

Số test lấy từ `docs/report/tables.md` (17 config, chấm một lần sau tag `config-freeze`, commit `d873d0b`). Con trỏ dạng `tables.md › <mục> › <config>/<subset>/<cột>`. Phần từng thành viên: `docs/report/final/tv-du-lieu.md`, `tv-ghep-cap.md`, `tv-phan-loai.md`, `tv1-agent-danh-gia.md`. Bằng chứng chi tiết cho 7 câu phản biện: `docs/report/rebuttal.md`.

## 1. Bài toán

Cho hai phiên bản của cùng một văn bản quy định tiếng Việt (DOCX/PDF có lớp text, cấu trúc Chương/Điều/Khoản/Điểm), hệ thống phải:
1. ghép các điều khoản tương ứng, kể cả khi đổi số, tách, gộp, di chuyển; nhận ra điều khoản thêm mới và bãi bỏ;
2. phân loại từng thay đổi theo 10 nhãn (ADDED, DELETED, MOVED, REWORDED, năm loại MODIFIED, UNCHANGED);
3. giải thích kèm trích dẫn nguyên văn có `char_start/char_end`;
4. phát hiện thay đổi gián tiếp: điều khoản giữ nguyên chữ nhưng điều nó dẫn chiếu đã đổi (`UNCHANGED` + `indirect = true` + `via_refs`).

Ràng buộc: chi phí LLM 0 đồng (model mở trên GPU miễn phí của Kaggle), mọi lần gọi LLM qua lớp cache chung, không rò rỉ test.

## 2. Pipeline

```
parse     docx/pdf  → data/parsed/<cặp>/{old,new}.tree.json   (cây, refs)
match     tree      → runs/<cfg>/<cặp>/pairs.jsonl             (A0–A4)
classify  pairs     → runs/<cfg>/<cặp>/changes.jsonl           (C0–C2; B1)
verify    changes   → runs/<cfg>/<cặp>/verified.jsonl          (Verifier + Reference Resolver)
evaluate  *.jsonl + gold → runs/<cfg>/metrics.json
```

Các bước nối nhau qua file JSONL theo schema chung (`vireg/schemas.py`). Ghép và phân loại là workflow cố định; chỉ bước verify là agentic. Mỗi thành phần bật/tắt bằng `configs/*.yaml`.

| Config | Ghép | Phân loại | Verify | Model |
|---|---|---|---|---|
| B0 | A0 (số hiệu) | C0 (luật) | tắt | không |
| B1 | không | cả văn bản trong một prompt | tắt | 14B, 2×T4 |
| B2 | A4 (RRF + reranker, ngưỡng 0.96) | C2 (few-shot + CoT) | tắt | 7B |
| Full | A4 | C2 | Verifier + Resolver | classify 7B, verify 14B |

Model: Qwen2.5-7B/14B-Instruct-AWQ, vLLM 0.34.0, Kaggle T4. Chi tiết: `docs/report/config-freeze.md`.

## 3. Dữ liệu

- 5 cặp quy chế đào tạo đại học; gold 560 cặp ở mức Khoản; dev 50, test 510 (easy 99, hard 411) (`docs/report/1-data.md` mục 5.4, `5-evaluation.md` mục 4.2).
- Gold: 402 hàng do Claude gán trước rồi người duyệt, 30 hàng gán thử hai người (mục 7 bên dưới).
- Tập nhiễu tổng hợp: 12 cặp từ p1 và p5, 312 dòng gold (268 UNCHANGED, 27 MODIFIED_NUMBER, 17 MODIFIED_OBLIGATION; 11 dòng gián tiếp), báo cáo riêng (`final/tv-du-lieu.md` mục 3.3).

## 4. Kết quả chính trên test

### 4.1. Bốn hệ thống chính (510 dòng gold)

| Chỉ số | B0 | B1 | B2 | Full | Con trỏ |
|---|---|---|---|---|---|
| Ghép F1 (all / hard) | 0.377 / 0.240 | — | 0.678 / 0.629 | 0.678 / 0.629 | `Ghép cặp › */{all,hard}/F1` |
| macro-F1 (all) | 0.258 | 0.071 | 0.521 | 0.521 | `Phân loại › */all/macro-F1` |
| macro-F1 (hard) | 0.158 | 0.008 | 0.433 | 0.433 | `Phân loại › */hard/macro-F1` |
| coarse_acc (all) | 0.353 | 0.129 | 0.661 | 0.661 | `Phân loại › */all/coarse_acc` |
| F1_REWORDED (all) | 0.067 | 0.000 | 0.233 | 0.233 | `Phân loại › */all/F1_REWORDED` |
| det_R (all) | 0.308 | 0.009 | 0.674 | 0.674 | `Phát hiện, trích dẫn, chi phí › */all/det_R` |
| cit_valid (cit_n) | 1.000 (914) | 0.292 (277) | 0.925 (864) | 1.000 (863) | cùng mục |
| Gián tiếp R / P (n = 111) | 0.000 / 0.000 | 0.000 / 0.000 | 0.000 / 0.000 | 0.385 / 0.714 | `Gián tiếp › */all` |
| n_calls | 0 | 5 | 219 | 276 | `Phát hiện, trích dẫn, chi phí › */all/n_calls` |
| prompt_tok / completion_tok | 0 / 0 | 132872 / 47095 | 602831 / 80401 | 635103 / 85203 | cùng mục |
| latency_ms | 0 | 6686734 | 621819 | 764366 | cùng mục |

cit_valid 1.000 của B0 là do luật trích toàn thân node; của Full là do Verifier lọc theo đúng định nghĩa của metric (`rebuttal.md` mục 4.1).

### 4.2. Ablation ghép cặp (F1 mức cặp)

| subset | A0 | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|
| all | 0.377 | 0.742 | 0.751 | 0.749 | 0.678 |
| hard | 0.240 | 0.695 | 0.702 | 0.698 | 0.629 |

Nguồn: `tables.md › Ghép cặp › a0..a4/{all,hard}/F1`. Dev chọn A4 (0.697 trên dev, `tables-dev.md`), nhưng trên test A4 thấp nhất trong A1–A4.

### 4.3. Ablation phân loại (macro-F1, subset all)

| | C0 (luật) | C1 (zero-shot) | C2 (few-shot + CoT) |
|---|---|---|---|
| Cặp gold (oracle) | 0.451 | 0.546 | 0.602 |
| Cặp của A4 (e2e) | 0.429 | 0.495 | 0.521 |

Nguồn: `tables.md › Phân loại › {c0,c1,c2,c0_e2e,c1_e2e,c2_e2e}/all/macro-F1`.

### 4.4. Tập nhiễu tổng hợp (312 dòng)

synth_b2 và synth_full: macro-F1 0.791, coarse_acc 0.974, det_R 0.841; gián tiếp R / P: synth_b2 0.000 / 0.000, synth_full 0.273 / 0.750; cit_valid 0.973 / 1.000 (`tables.md › * › synth_b2/all`, `synth_full/all`).

### 4.5. Lượt bổ sung sau Phase 8

**Full Coverage IDF** là cấu hình cải tiến được chọn. Trên cùng 510 cặp gold test, cấu hình này đạt **74,75% F1 ghép cặp** và **56,55% macro-F1 phân loại**, so với **67,84%** và **52,11%** của Full Phase 8 ở mục 4.1. Full Coverage thường đạt **56,25%** macro-F1 phân loại. Cả ba phát hiện đúng **5/13** ca thay đổi gián tiếp. [Phương pháp và bảng so sánh bổ sung](../matching-supplement-results.md#đánh-giá-toàn-pipeline-và-cấu-hình-được-chọn)

## 5. Bảy câu phản biện (tóm tắt)

Chi tiết và con trỏ từng số: `docs/report/rebuttal.md`.

| # | Câu hỏi | Trả lời ngắn | Mức ủng hộ |
|---|---|---|---|
| 1 | Sao không dùng diff? | Trên tập khó, B0 ghép R@1 0.020, macro-F1 0.158; Full 0.782 và 0.433. Diff thua vì không ghép được khi đổi số hiệu. Nhưng với cặp gold, luật C0 nhận REWORDED trên tập khó tốt hơn C2 (0.462 so với 0.350). | Một phần (`rebuttal.md` mục 1) |
| 2 | Sao không đưa hết cho LLM? | B1 (14B) có det_R 0.009, cit_valid 0.292, macro-F1 0.071; Full 0.674, 1.000, 0.521. B1 tốn ít token hơn (khoảng 180k so với 720k) nhưng chậm hơn khoảng 9 lần. | Có về chất lượng, ngược lại về token (mục 2) |
| 3 | Sao cần retrieval? | A0 hard F1 0.240; A1–A4 từ 0.629 đến 0.702. Nhưng A4 (đã chọn) không phải tốt nhất trên test. | Có, trừ phần reranker + ngưỡng (mục 3) |
| 4 | Agent tự quyết định gì? | Không đổi nhãn. Sửa trích dẫn (61 tìm lại, 13 sửa bằng LLM, 1 loại) và quyết định gián tiếp (R 0.385, P 0.714 trên 13 ca dương thật; synth R 0.273). | Yếu: có tác dụng, mẫu nhỏ, recall thấp (mục 4) |
| 5 | Nhãn có đáng tin? | Kappa gộp ghép 0.441, nhãn 0.395, chỉ trên 30 hàng thử (dev, hướng dẫn v1). Gold chủ yếu do Claude gán trước, người duyệt. | Yếu, là hạn chế (mục 5; mục 7 bên dưới) |
| 6 | Chạy thật tốn bao nhiêu? | 0 đồng. Full: 276 lời gọi, 635103 + 85203 token, khoảng 12.7 phút sinh trên 1×T4; B1: 5 lời gọi, khoảng 111 phút trên 2×T4. | Trả lời bằng số (mục 6) |
| 7 | Khác gì RegTrack, LegDiff? | Văn bản tiếng Việt, 10 nhãn có thay đổi gián tiếp do agent quyết, trích dẫn có vị trí ký tự được kiểm, model mở 0 đồng. Không so trên cùng dữ liệu. | Chỉ định tính (mục 7) |

## 6. Phân tích lỗi

- **Ghép cặp là nguồn lỗi lớn nhất.** Trong ma trận nhầm lẫn của Full trên test, 145 trong 218 dòng sai nhãn là `NO_MATCH` (`runs/full/metrics.json`). Ghép bằng A4 thay cặp gold làm macro-F1 của C2 giảm từ 0.602 xuống 0.521.
- **Mẫu 30 ca sai** (`docs/report/error-sample.csv`, 30 trong 220 dòng sai của Full, seed 2026): nguyên nhân tự động (`cause_auto`, luật ghi ở `docs/report/8-experiments-report.md`) là ghép 20, phân loại 10; 2 ca còn sai cờ gián tiếp. Trong 10 ca phân loại, 5 ca gold là REWORDED bị gọi thành `MODIFIED_*`. Đây là phân loại sơ bộ bằng luật; cột `cause` để người điền vẫn trống.
- **Lớp khó nhất là REWORDED và các `MODIFIED_*`.** F1 của Full: REWORDED 0.233, CONDITION 0.237, SCOPE 0.244, DEADLINE 0.2 (`runs/full/metrics.json`, `classification.all.per_class`, làm tròn).
- **Lời giải thích chưa được chấm.** `docs/report/explanation-check.csv` có 30 lời giải thích của Full, chờ người chấm đúng/sai/thiếu.

## 7. Hạn chế

- **Độ tin cậy của gold test chưa được đo.**
  - Kappa chỉ có trên 30 hàng gán thử, đều thuộc dev, theo hướng dẫn v1 (trước luật L1–L8). Không phải khoảng 100 cặp gán kép như PRD S2.
  - 402 hàng còn lại do Claude gán trước, người duyệt. Bằng chứng duy nhất về chất lượng phần này là tỷ lệ sửa 22/343 (6.4%) khi rà nhãn của Claude (`1-data.md` mục 5.3). 343 hàng đó phần lớn thuộc test. Người rà đã thấy nhãn của Claude (không gán mù), nên tỷ lệ này có thể thấp hơn tỷ lệ bất đồng thật.
  - Điều này trái với quy tắc "nhãn gold do người gán" của dự án; nhóm quyết định vì thời gian và đã ghi lại. Gán mù lại khoảng 50 dòng test để đo lại là việc còn treo, chưa làm.
  - Hệ quả: các khác biệt nhỏ (ví dụ A1/A2/A3 chênh dưới 0.01 F1) không nên coi là có ý nghĩa.
- **Mẫu gián tiếp nhỏ:** 13 ca dương trên test thật, 11 trên synth.
- **Dev nhỏ (50 dòng).** A4 được chọn vì tốt nhất trên dev (0.697) nhưng thấp nhất trong A1–A4 trên test (0.678). Kết quả này phù hợp với khả năng ngưỡng 0.96 quá khớp dev, nhưng nhóm chưa tách riêng nguyên nhân (`final/tv-ghep-cap.md` mục 4, `rebuttal.md` mục 3). Với C2, điểm trên 24 dòng dev đã dùng để chỉnh prompt là 0.849 (lạc quan); trên 50 dòng dev là 0.580 (0.615 trước khi dựng lại cache, xem ý dưới); trên test 0.602 (`4-classification.md` mục 4.2, `tables-dev.md`, `tables.md`).
- **Phân bố lệch:** không có cặp thật nào nhãn đầu OBLIGATION, rất ít NUMBER.
- **Model không đồng nhất giữa các vai trò:** B1 và verify dùng 14B, classify dùng 7B.
- **vLLM không tất định giữa các phiên GPU**, kể cả với temperature 0. Bản chuẩn là file đã commit và cache đã lưu; cache giữ một câu trả lời cho mỗi prompt (C2 dev 0.615 → 0.580 sau khi dựng lại cache).
- **Dự đoán test lấy từ cache của lượt dev**, vì `split` không nằm trong khóa cache và classify chạy trên cả văn bản. Prompt không đổi nên đây vẫn là cùng một hệ thống, nhưng không có lượt chạy GPU riêng cho test.

## 8. Bài học

- Chia pipeline thành các bước có file trung gian theo schema chung giúp chấm từng bước riêng (oracle so với e2e) và tìm ra nút thắt (ghép cặp).
- Cache theo khóa của prompt cho phép chạy lại không cần GPU và đảm bảo chi phí 0 đồng, nhưng phải quản lý cẩn thận: đổi khóa (`177f274`) cần script chuyển; nhiều config chung một prompt thì chỉ giữ một câu trả lời.
- Dev 50 dòng không đủ để xếp hạng các phương án gần nhau: A4 tốt nhất trên dev nhưng thấp nhất trong A1–A4 trên test. Đỉnh F1 nhọn khi chỉnh ngưỡng là dấu hiệu nên nghi quá khớp (chưa tách riêng nguyên nhân).
- Đo cho thấy ghép cặp, không phải LLM, quyết định phần lớn chất lượng cuối.
- Gold do LLM gán trước rồi người duyệt nhanh hơn, nhưng làm mất khả năng đo độ tin cậy.

## 9. Hướng phát triển

- Gán mù lại một phần test (khoảng 50 dòng) để đo đồng thuận sau hướng dẫn v2.
- Ghép cặp: chọn ngưỡng ổn định hơn (dev lớn hơn, hoặc ngưỡng theo hạng thay vì điểm tuyệt đối); xử lý ca vừa tách vừa gộp.
- Resolver: kiểm tất định `via_refs` thuộc `refs` của node; đưa ca MODIFIED có dẫn chiếu vào làm ứng viên.
- Few-shot REWORDED khi dev có đủ dòng; tập nhiễu dạng diễn đạt lại.
- Đánh giá trên dữ liệu của RegTrack/LegDiff để có so sánh bằng số.

## 10. Đóng góp

| Thành viên | Phần chính (theo git) | File báo cáo |
|---|---|---|
| TV1, nhóm trưởng (tiendze) | Schema/CLI, Đánh giá, Agent, tập nhiễu, demo, khóa cấu hình, bảng tổng hợp | `final/tv1-agent-danh-gia.md`, file này |
| TV-Dữ liệu (Phan Thuan) | Parse, công cụ gán nhãn, hướng dẫn gán nhãn, gold | `final/tv-du-lieu.md` |
| TV-Ghép cặp (imneit06) | A0–A4, dựng cặp, chỉnh ngưỡng | `final/tv-ghep-cap.md` |
| TV-Phân loại (Phamtienxinchao) | Lớp LLM, C0–C2, B1, driver Kaggle | `final/tv-phan-loai.md` |

Mọi lượt chạy test do trưởng nhóm thực hiện; commit kết quả của từng phần có `Co-authored-by` của thành viên phụ trách. Ba file của thành viên là bản nháp do trưởng nhóm soạn, chờ thành viên duyệt.
