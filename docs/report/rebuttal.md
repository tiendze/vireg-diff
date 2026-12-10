# Bằng chứng cho 7 câu phản biện (Phase 8, Task 8.4)

Split: **test** (510 dòng gold p1–p5; tập nhiễu synth 312 dòng, báo cáo riêng) · Ngày: 09/12/2026 · Branch: `exp/phase8` · Tag `config-freeze` (`d873d0b`). Mỗi config chạy và chấm trên test đúng một lần sau tag; không chỉnh gì sau khi xem kết quả.

Cách đọc con trỏ: `tables.md › <mục> › <config>/<subset>/<cột>`, với `tables.md` là `docs/report/tables.md` (sinh bằng `python -m vireg report --configs b0 b1 b2 full a0 a1 a2 a3 a4 c0 c1 c2 c0_e2e c1_e2e c2_e2e synth_b2 synth_full --out docs/report/tables.md`). Số giữ nguyên dạng như trong `tables.md` (dấu chấm thập phân). Số không có trong `tables.md` thì ghi rõ nguồn khác. Số dev chỉ lấy từ `docs/report/tables-dev.md`.

Tóm tắt: Q1 ủng hộ một phần (diff thua vì không ghép được, không phải vì luật không nhận ra viết lại); Q2 ủng hộ về chất lượng, ngược lại về token; Q3 ủng hộ, nhưng A4 không phải phương án ghép tốt nhất trên test; Q4 yếu (có tác dụng, cỡ mẫu nhỏ, recall thấp); Q5 yếu, là hạn chế; Q6 trả lời được bằng số; Q7 trả lời được về mặt định tính.

## 1. Sao không dùng diff?

**Nhận định.** Diff + luật (B0) chỉ ghép đúng khi số hiệu điều khoản không đổi. Trên tập khó (điều khoản dời chỗ, viết lại) B0 gần như không ghép được, nên phân loại và lớp REWORDED cũng sụp. Pipeline (B2/Full) tốt hơn rõ trên tập khó.

| Chỉ số (subset hard) | B0 | Full | Con trỏ |
|---|---|---|---|
| F1_REWORDED | 0.000 | 0.222 | `tables.md › Phân loại › b0/hard/F1_REWORDED`, `full/hard/F1_REWORDED` |
| macro-F1 | 0.158 | 0.433 | `tables.md › Phân loại › b0/hard/macro-F1`, `full/hard/macro-F1` |
| Ghép cặp R@1 | 0.020 | 0.782 | `tables.md › Ghép cặp › b0/hard/R@1`, `full/hard/R@1` |
| Ghép cặp F1 | 0.240 | 0.629 | `tables.md › Ghép cặp › b0/hard/F1`, `full/hard/F1` |

Trên toàn bộ test: F1_REWORDED B0 0.067, Full 0.233 (`tables.md › Phân loại › b0/all`, `full/all`). Recall phát hiện det_R B0 0.308, Full 0.674 (`tables.md › Phát hiện, trích dẫn, chi phí › b0/all/det_R`, `full/all/det_R`).

**Điểm bất lợi, phải nói rõ.**
- Trên tập dễ (số hiệu giữ nguyên), diff ghép hoàn hảo: B0 easy F1 ghép 1.000, Full easy 0.886 (`tables.md › Ghép cặp › b0/easy/F1`, `full/easy/F1`).
- Nếu cho sẵn cặp gold (oracle), trên tập khó luật C0 nhận REWORDED **tốt hơn** LLM C2: hard F1_REWORDED c0 0.462, c2 0.350; all c0 0.354, c2 0.340 (`tables.md › Phân loại › c0/hard`, `c2/hard`, `c0/all`, `c2/all`). Với cặp của A4 cũng vậy: c0_e2e hard 0.429, c2_e2e hard 0.222. Trên toàn bộ test chênh lệch không đáng kể (0.354 so với 0.340). Trên tập dễ thì ngược lại, LLM tốt hơn: c0 easy 0.129, c2 easy 0.286; c0_e2e easy 0.148, c2_e2e easy 0.286 (`tables.md › Phân loại › c0/easy`, `c2/easy`, `c0_e2e/easy`, `c2_e2e/easy`/F1_REWORDED).
- Tách theo từng bước (`tables.md › Phân loại › */all/macro-F1`): b0 0.258 → c0_e2e 0.429 (chỉ thay ghép A0 bằng A4, vẫn dùng luật) → c2_e2e 0.521 (thay luật bằng LLM). Phần lớn mức tăng đến từ ghép cặp.
- Vậy điểm yếu của diff nằm ở bước **ghép cặp**, không phải ở việc nhận ra câu viết lại. Lợi thế của LLM là ở các nhãn ngữ nghĩa khác: macro-F1 oracle c0 0.451, c1 0.546, c2 0.602 (`tables.md › Phân loại › c0/all`, `c1/all`, `c2/all`/macro-F1).
- Lớp REWORDED vẫn yếu ở mọi config (Full 0.233). Đây là lớp khó nhất của hệ thống.

## 2. Sao không đưa hết cho LLM?

**Nhận định.** Đưa cả văn bản vào một prompt (B1: Qwen2.5-14B, 2×T4, YaRN) cho kết quả rất kém về độ phủ và trích dẫn. Pipeline thắng B1 về chất lượng. B1 tốn ít token hơn nhưng chậm hơn nhiều.

| Chỉ số (subset all) | B1 | Full | Con trỏ |
|---|---|---|---|
| det_R (recall phát hiện) | 0.009 | 0.674 | `tables.md › Phát hiện, trích dẫn, chi phí › b1/all/det_R`, `full/all/det_R` |
| node_R | 0.372 | 0.990 | cùng mục, cột `node_R` |
| cit_valid (tỷ lệ trích dẫn hợp lệ) | 0.292 (cit_n 277) | 1.000 (cit_n 863; do Verifier lọc, xem mục 4.1) | cùng mục, cột `cit_valid`, `cit_n` |
| macro-F1 | 0.071 | 0.521 | `tables.md › Phân loại › b1/all/macro-F1`, `full/all/macro-F1` |
| n_calls | 5 | 276 | `tables.md › Phát hiện, trích dẫn, chi phí › */all/n_calls` |
| prompt_tok / completion_tok | 132872 / 47095 | 635103 / 85203 | cùng mục |
| latency_ms | 6686734 (≈ 111 phút) | 764366 (≈ 12.7 phút) | cùng mục |

- So sánh công bằng hơn về trích dẫn (cả hai không có Verifier): B1 0.292, B2 0.925 (`tables.md › Phát hiện, trích dẫn, chi phí › b2/all/cit_valid`).
- **Token: B1 rẻ hơn.** Tổng token B1 khoảng 180k, Full khoảng 720k (gấp khoảng 4 lần). Lý do: Full gửi từng cặp riêng kèm few-shot và CoT. Gần như toàn bộ token của Full nằm ở bước classify: B2 (classify, không verify) 602831 + 80401 = 683232 token, phần verify chỉ thêm 32272 + 4802 = 37074 (khoảng 5%; `tables.md › Phát hiện, trích dẫn, chi phí › b2/all`, `full/all`). Riêng few-shot + CoT làm prompt tăng hơn gấp đôi: c1 (zero-shot) 327288 so với c2 (few-shot + CoT) 737243 prompt_tok trên cùng cặp oracle (`tables.md › Phát hiện, trích dẫn, chi phí › c1/all`, `c2/all`/prompt_tok).
- **Thời gian: B1 chậm hơn khoảng 9 lần**, dù chạy trên 2×T4 (Full chạy 1×T4). Phần cứng không như nhau nên so sánh này chỉ mang tính tham khảo; Nguyên nhân có thể là output dài (`max_tokens` 16384) trên ngữ cảnh rất dài; nhóm chưa đo tách riêng.
- B1 có 1 thay đổi trùng (`n_duplicate_changes` = 1, `runs/b1/metrics.json`).
- B1 dùng 14B, còn bước classify của Full dùng 7B (verify dùng 14B). So sánh không cùng model, và lệch về phía có lợi cho B1, nhưng B1 vẫn thua.

## 3. Sao cần retrieval?

**Nhận định.** Ghép theo số hiệu (A0) hỏng trên tập khó; mọi phương án retrieval (A1–A4) đều tốt hơn nhiều.

| Ghép cặp, subset hard | A0 | A1 | A2 | A3 | A4 |
|---|---|---|---|---|---|
| R@1 | 0.020 | 0.867 | 0.847 | 0.883 | 0.782 |
| F1 | 0.240 | 0.695 | 0.702 | 0.698 | 0.629 |

Con trỏ: `tables.md › Ghép cặp › a0..a4/hard/R@1` và `/F1`.

**Điểm bất lợi, phải nói rõ.**
- **A4 (cấu hình đã chọn cho B2/Full) không phải tốt nhất trên test.** F1 ghép, subset all: A1 0.742, A2 0.751, A3 0.749, A4 0.678 (`tables.md › Ghép cặp › a1..a4/all/F1`). R@1 all: A3 0.908, A4 0.836.
- A4 được chọn vì tốt nhất trên dev (F1 0.697, `tables-dev.md › Ghép cặp › a4/all/F1`; A3 dev 0.540). Dev chỉ có 50 dòng gold, ngưỡng 0.96 của reranker được chỉnh trên dev. Kết quả test phù hợp với khả năng ngưỡng này quá khớp dev (chưa tách riêng được nguyên nhân). Không chỉnh lại trên test vì cấu hình đã khóa (`docs/report/config-freeze.md`).
- Hệ quả: B2/Full mang theo lỗi ghép của A4. Câu "cần retrieval" được ủng hộ; câu "cần reranker + ngưỡng" thì không được ủng hộ trên test.
- Trên tập dễ, A0 vẫn tốt nhất (easy F1 1.000; A3 0.935).

## 4. Agent tự quyết định gì?

**Nhận định.** Agent (Verifier + Reference Resolver, 14B) không đổi nhãn phân loại. Nó làm hai việc: sửa/loại trích dẫn sai, và quyết định một thay đổi có phải là thay đổi gián tiếp qua tham chiếu chéo hay không. Hai việc này có tác dụng đo được, nhưng recall gián tiếp thấp và cỡ mẫu nhỏ.

### 4.1. B2 so với Full

| Chỉ số | B2 | Full | Con trỏ |
|---|---|---|---|
| macro-F1 (thật, all) | 0.521 | 0.521 | `tables.md › Phân loại › b2/all`, `full/all` |
| Gián tiếp R / P (thật, all, n=111) | 0.000 / 0.000 | 0.385 / 0.714 | `tables.md › Gián tiếp › b2/all`, `full/all` |
| Gián tiếp R / P (thật, easy, n=15) | 0.000 / 0.000 | 1.000 / 1.000 | `tables.md › Gián tiếp › full/easy` |
| Gián tiếp R / P (thật, hard, n=96) | 0.000 / 0.000 | 0.111 / 0.333 | `tables.md › Gián tiếp › full/hard` |
| cit_valid (thật, all) | 0.925 (cit_n 864) | 1.000 (cit_n 863, do Verifier lọc) | `tables.md › Phát hiện, trích dẫn, chi phí › b2/all`, `full/all` |
| macro-F1 (synth, all) | 0.791 | 0.791 | `tables.md › Phân loại › synth_b2/all`, `synth_full/all` |
| Gián tiếp R / P (synth, all, n=141) | 0.000 / 0.000 | 0.273 / 0.750 | `tables.md › Gián tiếp › synth_b2/all`, `synth_full/all` |
| cit_valid (synth, all) | 0.973 (cit_n 632) | 1.000 (cit_n 626) | `tables.md › Phát hiện, trích dẫn, chi phí › synth_b2/all`, `synth_full/all` |

- Gián tiếp 0.000 của B2 (và synth_b2) cũng là **hệ quả của thiết kế**: B2 không có Resolver nên không bao giờ gán `indirect = true`. Bằng chứng là R/P của Full tự nó (thấp ở tập khó), không phải khoảng cách so với B2.
- cit_valid 1.000 của Full là **hệ quả của thiết kế**: Verifier chỉ giữ trích dẫn qua `citation_ok`, cùng định nghĩa với metric (`docs/report/6-agent.md` mục 2.1). Bằng chứng thật là Verifier **sửa** được trích dẫn thay vì bỏ: thật 61 tìm lại + 13 sửa bằng LLM, chỉ 1 bị loại (cit_n 864 → 863); synth 6 + 9, 6 bị loại (mục 4.2).
- Cột `n` của mục Gián tiếp là số dòng gold có `has_crossref`, không phải số ca dương. Số ca gold dương (`indirect = true`) đếm từ gold: thật 13/111, synth 11/141 (script ở mục 4.3). Vậy thật: R 0.385 = 5/13, P 0.714 = 5/7; synth: R 0.273 = 3/11, P 0.750 = 3/4. **Cỡ mẫu rất nhỏ**, chênh một ca là đổi nhiều điểm.
- Trên tập khó thật, Resolver gần như không bắt được: R 0.111 (1/9), P 0.333.

### 4.2. Thống kê hành động của agent (tính từ file, không có trong `tables.md`)

Phạm vi: **cả văn bản** p1–p5 (dev + test gộp, vì verify chạy trên cả văn bản) và cả 12 cặp synth. Vì vậy số dự đoán dương ở đây (9) khác số dự đoán dương trên dòng test có tham chiếu chéo trong `tables.md` (7).

| Chỉ số | Full (p1–p5) | synth_full |
|---|---|---|
| Số Change | 618 | 318 |
| Nhãn khác B2 (cùng `pair_id`) | **0** | **0** |
| Change có ở Full mà không có ở B2 | 0 | 0 |
| Trích dẫn tìm lại bằng code (`relocated`) | 61 | 6 |
| Trích dẫn sửa bằng LLM (`repaired`) | 13 | 9 |
| Trích dẫn bị loại (`dropped`) | 1 (`outside pair`) | 6 |
| Change mất hết trích dẫn (`unsupported`) | 0 | 2 |
| Ứng viên Resolver | 17 | 128 |
| Hành động `get_change` / `get_term` / `get_node` / `finish` | 26 / 1 / 0 / 17 | 204 / 1 / 7 / 128 |
| Số bước 2 / 3 / 4 | 9 / 6 / 2 | 69 / 34 / 25 |
| Bị ép kết thúc ở bước cuối (`forced finish`) | 2 | 25 |
| Kết luận `indirect = true` | 9 (14 `via_refs`) | 4 (4 `via_refs`) |
| Lỗi phân loại có sẵn từ classify (`error`, `labels = []`) | 1 | 2 |
| Lần gọi LLM ở verify (đều trúng cache) / lỗi | 57 / 0 | 349 / 0 |
| Token verify (prompt / completion) | 32272 / 4802 | 293522 / 27188 |
| latency_ms verify (ghi lúc chạy Kaggle) | 142547 | 776710 |

Kiểm chéo với `tables.md` (khớp đúng):
- n_calls Full − B2 = 276 − 219 = 57; synth 399 − 50 = 349 (`tables.md › Phát hiện, trích dẫn, chi phí › */all/n_calls`).
- latency_ms Full − B2 = 764366 − 621819 = 142547.
- cit_n 864 → 863 (1 trích dẫn bị loại); synth 632 → 626 (6 bị loại).

Ghi chú về lỗi (không bỏ qua): 3 dòng `error` đều là lỗi schema ở bước classify (JSON bị cắt, `Invalid JSON: EOF while parsing a string`): `p3@old/d9/k4|p3@new/d12/k4` (có cả trong B2), `synth-p5-basic@old/d9|…`, `synth-p5-xref-3@old/d10|…`. Hai dòng `unsupported` ở synth (`synth-p5-basic@old/d2`, `synth-p5-xref-0@old/d2`): Verifier loại hết trích dẫn nhưng giữ nhãn, đúng thiết kế (`docs/report/6-agent.md` mục 2.1).

### 4.3. Vì sao recall gián tiếp thấp

Đối chiếu 13 ca gold dương trên test thật với `runs/full/*/verified.jsonl` (theo `pair_id`):
- 5 ca đúng (`p2` d15/k1, d27/k2, d28/k6; `p5` d4/k2, d22/k4).
- 3 ca không có Change nào cùng `pair_id` với gold, tức cặp ghép ra khác gold (lỗi ghép: `p3` d15/k2, d18/k1; `p4` d13/k5).
- 4 ca bị phân loại thành `MODIFIED_*` nên không thành ứng viên Resolver (lỗi phân loại: `p1` d17/k3, `p2` d16/k2, `p3` d10/k3, d18/k4).
- 1 ca là ứng viên nhưng agent kết luận sai (`p5@old/d17/k2`).

Trên synth, cả 11 ca dương đều là ứng viên; agent chỉ kết luận đúng 3. Ở đây lỗi là của chính agent: trong 8 ca sót, 6 ca agent tự `finish` với `indirect = false` sau 2–3 bước, chỉ 2 ca bị ép kết thúc ở bước 4.

Kết luận: trên dữ liệu thật, recall bị chặn chủ yếu bởi các bước trước (ghép, phân loại); trên synth, bởi quyết định của agent.

Dữ liệu đầu vào đều có trong repo: `runs/b2/`, `runs/full/` (commit `ae103fe`, "exp: b2 and full run artifacts behind the test numbers"), `runs/synth_b2/`, `runs/synth_full/`, `gold/`. Script (chỉ đọc file; chép nội dung các khối dưới đây ra file rồi chạy ở gốc repo):

```
python agent_stats.py runs/full runs/b2
python agent_stats.py runs/synth_full runs/synth_b2
python gold_indirect.py "gold/p[1-5]"      # has_crossref 111 indirect_true 13
python gold_indirect.py "gold/synth-*"     # has_crossref 141 indirect_true 11
python gold_pos_candidates.py "gold/p[1-5]" runs/full
```

```python
# agent_stats.py — usage: python agent_stats.py <runs/full|runs/synth_full> <runs/b2|runs/synth_b2>
import json, glob, os, re, sys, collections
full, b2 = sys.argv[1], sys.argv[2]
def rows(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
S = collections.Counter({k: 0 for k in ('labels_changed_vs_b2', 'pair_not_in_b2', 'error', 'unsupported', 'cit_dropped', 'other_note', 'resolver_other_note')}); acts = collections.Counter(); steps = collections.Counter()
for d in sorted(glob.glob(full + '/*/')):
    dp = os.path.basename(d.rstrip('/\\'))
    V = rows(d + 'verified.jsonl')
    B = {r['pair_id']: r for r in rows(os.path.join(b2, dp, 'verified.jsonl'))}
    S['changes'] += len(V)
    for r in V:
        notes = r.get('verify_notes') or []
        if r.get('error'): S['error'] += 1
        if any(n.startswith('resolver: steps=') for n in notes): S['resolver_candidates'] += 1
        for n in notes:
            m = re.match(r'resolver: steps=(\d+), actions=(.*)', n)
            if m:
                steps[int(m.group(1))] += 1
                for a in m.group(2).split(','): acts[a] += 1
            elif n == 'resolver: forced finish': S['forced_finish'] += 1
            elif n.startswith('resolver:'): S['resolver_other_note'] += 1
            elif n.startswith('relocated citation'): S['cit_relocated'] += 1
            elif n.startswith('repaired citation'): S['cit_repaired_llm'] += 1
            elif n.startswith('dropped citation'): S['cit_dropped'] += 1
            elif n == 'unsupported': S['unsupported'] += 1
            else: S['other_note'] += 1
        if r.get('indirect'):
            S['indirect_true'] += 1; S['via_refs_total'] += len(r.get('via_refs') or [])
        b = B.get(r['pair_id'])
        if b is None: S['pair_not_in_b2'] += 1
        elif b['labels'] != r['labels']: S['labels_changed_vs_b2'] += 1
    for c in rows(d + 'llm_calls.verify.jsonl'):
        S['verify_llm_calls'] += 1; S['verify_cached'] += bool(c.get('cached')); S['verify_call_errors'] += bool(c.get('error'))
        S['verify_prompt_tok'] += c.get('prompt_tokens') or 0; S['verify_completion_tok'] += c.get('completion_tokens') or 0
        S['verify_latency_ms'] += c.get('latency_ms') or 0
print(dict(S)); print('actions', dict(acts)); print('steps', dict(sorted(steps.items())))
```

```python
# gold_indirect.py — usage: python gold_indirect.py <glob of gold dirs>
import json, glob, sys
n = pos = 0
for f in glob.glob(sys.argv[1] + '/pairs.jsonl'):
    for l in open(f, encoding='utf-8'):
        g = json.loads(l)
        if g.get('split') == 'test' and g.get('has_crossref'):
            n += 1; pos += bool(g.get('indirect'))
print('has_crossref', n, 'indirect_true', pos)
```

```python
# gold_pos_candidates.py — usage: python gold_pos_candidates.py <glob of gold dirs> <run dir>
import json, glob, os, sys
gold_root, run = sys.argv[1], sys.argv[2]
for f in sorted(glob.glob(gold_root + '/pairs.jsonl')):
    dp = os.path.basename(os.path.dirname(f))
    V = {}
    p = os.path.join(run, dp, 'verified.jsonl')
    for l in open(p, encoding='utf-8'):
        r = json.loads(l); V[r['pair_id']] = r
    for l in open(f, encoding='utf-8'):
        g = json.loads(l)
        if g.get('split') == 'test' and g.get('has_crossref') and g.get('indirect'):
            c = V.get(g['pair_id'])
            cand = c is not None and any(n.startswith('resolver: steps=') for n in c.get('verify_notes') or [])
            print(dp, g['pair_id'], 'gold', g['labels'], '| pred', None if c is None else (c['labels'], c['indirect']), '| candidate', cand)
```

## 5. Nhãn có đáng tin?

**Nhận định.** Bằng chứng yếu. Đây là hạn chế lớn của đồ án, không phải điểm mạnh. Nguồn: `docs/report/5-evaluation.md` mục 3.1 và 3.2 (không có trong `tables.md`).

| Phạm vi | Kappa ghép cặp (số node) | Kappa nhãn (số cặp chung) |
|---|---|---|
| p1 | −0.024 (16) | không tính được (0 cặp chung) |
| p2 | 1.000 (18) | 0.591 (9) |
| p3 | 0.314 (23) | 0.000 (4) |
| Gộp p1–p3 | 0.441 (57) | 0.395 (13) |

- Kappa chỉ đo trên **30 hàng gán thử**, trước khi chốt hướng dẫn v2 (luật L1–L8). Chưa đo lại sau v2. Không có số đo độ tin cậy cho phần gold còn lại.
- Đồng thuận thấp, nhất là ở p1 (không cặp nào ghép giống nhau).
- **Gold không do hai người gán độc lập.** Phần lớn gold (402 hàng) do Claude gán trước rồi người duyệt; 23/30 hàng thử do Claude chốt dựa trên hai bản gán. Điều này trái với quy tắc "nhãn gold do người gán" của dự án; nhóm đã quyết định vì thời gian và ghi lại ở báo cáo Phase 1.
- Nguy cơ thiên lệch: bộ phân loại là Qwen, không phải Claude, nhưng gold có thể mang thói quen gán của Claude.
- Phân bố lệch: không có cặp nào nhãn chính `MODIFIED_OBLIGATION`, rất ít `MODIFIED_NUMBER`; dev chỉ có 1 dòng `REWORDED`.

Vì vậy mọi con số ở các mục khác cần đọc với sai số lớn, nhất là các khác biệt nhỏ (ví dụ A1/A2/A3 chênh nhau dưới 0.01 F1).

## 6. Chạy thật tốn bao nhiêu?

**Chi phí tiền: 0 đồng.** Mọi lần gọi LLM dùng model mở (Qwen2.5-7B/14B-Instruct-AWQ) qua vLLM 0.34.0 trên GPU miễn phí của Kaggle.

**Phần cứng:** Kaggle T4 (16 GB).
- Classify (c1, c2, b2, full, `*_e2e`, synth): 7B AWQ trên 1×T4.
- Verify (full, synth_full): 14B AWQ trên 1×T4, `enforce_eager`, `max_model_len` 8192.
- B1: 14B AWQ trên 2×T4 (tensor parallel), YaRN để kéo dài ngữ cảnh.
- B0, A0–A4, C0: không gọi LLM (0 call). A2–A4 có chạy bge-m3 / reranker, nhưng đó không phải lần gọi LLM nên không có trong bảng token.

**Token và thời gian** (`tables.md › Phát hiện, trích dẫn, chi phí › <config>/all/{n_calls, prompt_tok, completion_tok, latency_ms}`):

| Config | n_calls | prompt_tok | completion_tok | latency_ms | ≈ phút |
|---|---|---|---|---|---|
| b0, a0–a4, c0, c0_e2e | 0 | 0 | 0 | 0 | 0 |
| b1 | 5 | 132872 | 47095 | 6686734 | 111.4 |
| b2 (= c2_e2e) | 219 | 602831 | 80401 | 621819 | 10.4 |
| full | 276 | 635103 | 85203 | 764366 | 12.7 |
| c1 | 265 | 327288 | 68918 | 397140 | 6.6 |
| c2 | 265 | 737243 | 98115 | 765668 | 12.8 |
| c1_e2e | 219 | 264038 | 55235 | 324390 | 5.4 |
| synth_b2 | 50 | 173489 | 18520 | 350503 | 5.8 |
| synth_full | 399 | 467011 | 45708 | 1127213 | 18.8 |

Cách hiểu các cột:
- Các lượt chạy test dùng lại cache của lượt dev: `split` không nằm trong khóa cache và classify chạy trên cả văn bản. Vì vậy n_calls, token, latency mô tả **một lượt chạy đủ p1–p5 (cả văn bản)**, không riêng phần test. Token tính cả lần trúng cache (chi phí gốc).
- `latency_ms` là thời gian ghi lại lúc chạy thật trên Kaggle. vLLM chạy theo lô; thời gian một lô được chia đều cho các request trong lô (`vireg/llm/backends/vllm_backend.py`), nên tổng latency gần bằng thời gian sinh thực tế. Không tính thời gian nạp model.
- Phần agent của Full thêm 57 lần gọi, 32272 + 4802 token và khoảng 2.4 phút so với B2 (mục 4.2).

## 7. Khác gì RegTrack, LegDiff?

Nguồn: `docs/references.md` mục 1 (R1, R2). Không nêu số kết quả của hai bài vì nhóm không chạy lại và chưa so sánh trên cùng dữ liệu.

- **RegTrack** (Yu, Li, Ostarek, ACL 2026 SRW): benchmark thay đổi quy định EU, 4.772 cặp điều khoản, 6 văn bản, 18 phiên bản hợp nhất từ EUR-Lex, taxonomy 6 lớp; chia 3 tác vụ (ghép cấu trúc, phân loại, kết hợp). Cách chia bước ghép / phân loại của nhóm giống RegTrack.
- **LegDiff** (Rykov và cộng sự, ACL 2026 SRW): so sánh ngữ nghĩa ở mức span bằng LLM, với nhãn tương đương / mâu thuẫn / bổ sung; có pipeline sinh dữ liệu tổng hợp.

Điểm khác của ViReg-Diff:
- Văn bản quy định **tiếng Việt** (docx/html), cây Chương/Điều/Khoản. RegTrack làm trên văn bản EU.
- Bộ **10 nhãn**, gồm thay đổi **gián tiếp** qua tham chiếu chéo và "Giải thích từ ngữ" (`indirect`, `via_refs`), do agent (Reference Resolver) quyết định. `docs/references.md` mục 1 ghi đây là một điểm khác của đồ án.
- Mọi nhận định có **trích dẫn nguyên văn kèm `char_start/char_end`**, được Verifier kiểm và sửa (cit_valid Full 1.000 do Verifier lọc; 61 trích dẫn tìm lại, 13 sửa bằng LLM, mục 4.1–4.2).
- Chạy bằng model mở 7B/14B trên Kaggle T4, **0 đồng** (mục 6).

Giới hạn của so sánh: nhóm không đánh giá trên RegTrack hay dữ liệu của LegDiff, nên không có kết luận "tốt hơn". Khác biệt ở đây là khác biệt về bài toán và thiết kế, không phải về số đo.
