# Báo cáo Phase 8: Thực nghiệm trên test và báo cáo cuối

Người làm: trưởng nhóm · Branch: `exp/phase8` (tách từ `main` ở `1b364bc`) · Cập nhật: 09/12/2026

## 1. Tóm tắt

| Task | Nội dung | Commit |
|---|---|---|
| 8.0a | Sửa tập nhiễu: "được từ" là bổ ngữ, "được quy đổi" là bị động; sinh lại gold synth | `9535954`, `c0c7191` |
| 8.1 | Bảng dev cho mọi config (thêm b2, full, full_14b); bỏ 6 dòng gold synth bị loại khi kiểm tay; số dev của C2 sau khi dựng lại cache | `e6b37bc`, `69066d7`, `a7dfb7a` |
| 8.2 | Khóa 17 config (`split: test`, `locked: true`), `docs/report/config-freeze.md`, tag `config-freeze` | `d873d0b` |
| 8.3 | Chấm test một lần cho mỗi config | `bee416f`, `adb5ab8`, `cd32d30`, `2be9ec2`, `5756e81` |
| 8.4 | `docs/report/tables.md`, `docs/report/rebuttal.md`; commit dữ liệu chạy của b2/full làm bằng chứng | `6386069`, `ae103fe`, `46e56e6` |
| 8.5 | Mẫu 30 ca sai (`error-sample.csv`, thêm cột `cause_auto`), mẫu 30 lời giải thích (`explanation-check.csv`, chờ người chấm) | `eb29060` |
| 8.6 | Báo cáo cuối trong `docs/report/final/` (4 file thành viên + tổng hợp); báo cáo này | `265ce8f`, `f44f079`, `34667d5`, `0b2391d`, commit này |

Kiểm tra: `python -m pytest -q` → 520 passed. `ruff check` trên mọi file `.py` có trong git: sạch. (`ruff check .` báo 1 lỗi sắp xếp import ở `add_cache.py`, file cục bộ chưa track, không thuộc repo.) Không có thay đổi code nào sau `d873d0b` (`git diff --stat d873d0b..HEAD -- vireg demo tests scripts configs notebooks` rỗng).

## 2. Cấu hình đã chạy trên test

Mọi config chấm trên test đúng một lần sau tag `config-freeze` (`d873d0b`). Thực nghiệm thật: 510 dòng gold p1–p5; tập nhiễu: 312 dòng. **Mọi lượt chạy do trưởng nhóm thực hiện** trên máy cá nhân và Kaggle (08–09/12). Commit kết quả của phần thành viên có `Co-authored-by` của thành viên phụ trách (quyết định của người dùng ngày 08/12).

| Config | Cách có dự đoán test | Chạy ở đâu | Commit kết quả | Co-authored-by |
|---|---|---|---|---|
| a0–a4 | `pairs.jsonl` đã commit (code ghép không đổi), chỉ chạy `evaluate` | máy cá nhân | `adb5ab8` | imneit06 |
| b0 | file chạy đã có (code không đổi), chỉ chạy `evaluate` | máy cá nhân | `bee416f` | — |
| c0, c0_e2e | như b0 (không LLM) | máy cá nhân | `cd32d30` | Phamtienxinchao |
| c1, c2, c2_e2e, b1 | `classify --cache-only` rồi `evaluate` | máy cá nhân | `cd32d30` | Phamtienxinchao |
| b2, full | `classify` (và `verify` cho full) `--cache-only` rồi `evaluate` | máy cá nhân | `bee416f` (dữ liệu chạy: `ae103fe`) | — |
| c1_e2e | classify trên Kaggle (74 lời gọi thiếu cache), thêm cache không ghi đè, chạy lại `--cache-only`, `evaluate` | Kaggle + máy | `2be9ec2` | Phamtienxinchao |
| synth_b2, synth_full | classify 7B (48 bản ghi cache) và verify 14B (114 bản ghi) trên Kaggle; chạy lại `--cache-only` trên máy trùng 12/12 cặp; `evaluate` | Kaggle + máy | `5756e81` | Phan Thuan |

Tổng hợp: `python -m vireg report --configs b0 b1 b2 full a0 a1 a2 a3 a4 c0 c1 c2 c0_e2e c1_e2e c2_e2e synth_b2 synth_full --out docs/report/tables.md`. Kết quả chính và 7 câu phản biện: `docs/report/final/tong-hop.md`, `docs/report/rebuttal.md`.

## 3. Lệch so với kế hoạch Phase 8

1. **Thành viên không tự chạy phần của mình.** Kế hoạch (Task 8.3) giao mỗi người chạy bảng của mình trên tài khoản Kaggle riêng và commit trên branch riêng. Thực tế trưởng nhóm chạy tất cả, commit trên `exp/phase8`. `Co-authored-by` ghi nhận người phụ trách phần code đó, không phải người chạy.
2. **Thành viên không tự viết file báo cáo cuối.** Kế hoạch (Task 8.6) giao mỗi người viết và commit file của mình. Theo quyết định của người dùng ngày 09/12 (làm hết, không chờ), ba file thành viên do trưởng nhóm soạn từ commit và báo cáo phase, commit với `Co-authored-by` của thành viên, ghi rõ là bản nháp chờ duyệt.
3. **Dự đoán test lấy từ cache của lượt dev (`--cache-only`).** `split` không nằm trong khóa cache, và classify chạy trên cả văn bản (oracle là mọi dòng gold), nên dự đoán cho dòng test đã có từ lượt dev với cùng prompt. Chỉ `c1_e2e` (thiếu 74 khóa) và hai config synth phải chạy GPU.
4. **Dựng lại cache ngày 08/12.** `cache/llm` cũ (có khoảng 40 bản ghi lỗi thời từ review cuối Phase 7) được chuyển sang `cache/llm.stale-2026-12-08`. Cache mới dựng từ 5 nguồn, tổng 888 bản ghi: nhánh `exp/classify-dev-runs-v2` (535), `out.zip` (2), `out_2.zip` (1), `out_full.zip` (293), `out_full_14b.zip` (57). Ngoài 888 bản ghi này còn chép thêm 2 bản ghi B1 (p1, p2, khóa của 14B) từ bản sao lưu; con số 888 không gồm 2 bản ghi đó. `scripts/migrate_cache_keys.py` cho c1, c2, b1: chép 393, đã có 145, không đổi 350, không khớp 0 (`config-freeze.md` mục 5).
5. **Số dev của C2 đổi từ 0.615 xuống 0.580** (`a7dfb7a`). 37 cặp của C2 oracle có cùng khóa cache với classify của B2/Full; cache giữ một câu trả lời cho mỗi prompt (câu của lượt Full). C2 vẫn tốt nhất trên dev (C1 0.534), nên lựa chọn A4 + C2 cho B2/Full không đổi.
6. **Hai lần chạy Kaggle cho synth bị hỏng trước khi thành công.**
   - Phase A (classify): notebook ghim phiên bản cũ của dataset `vireg-runs`, nên không có `pairs.jsonl`; file zip ra rỗng. Chạy lại với dataset mới `vireg-runs-synth`.
   - Phase B (verify): file zip `runs` tải lên thiếu `changes.jsonl` của `synth_full`. Dựng lại `runs_synth_B.zip` rồi chạy lại.
   - Theo hướng dẫn chuẩn bị 8.3, notebook dùng `BRANCH = main` vì `exp/phase8` chưa push (code classify giống nhau).
7. **Sửa tập nhiễu và bỏ 6 dòng gold.** `synth-p5-basic d11/k5` (nhãn OBLIGATION sai) được sửa bằng `9535954` và `c0c7191` (thêm "quy đổi" vào danh sách động từ bị động). Kiểm tay 50 dòng MODIFIED: 44 Đ, 6 S (`docs/report/synth-spotcheck.csv`); 6 dòng S bị bỏ (`69066d7`): `synth-p1-basic` d6, d10, d11, d22, d24 và `synth-p5-xref-3` d10. Sinh lại synth sẽ khôi phục 6 dòng này, phải bỏ lại. **`docs/report/7-synthetic-demo.md` mục 2.8 vẫn ghi `d11/k5` là nhãn sai: lỗi này đã sửa ở Phase 8.** Báo cáo Phase 7 không sửa.
8. **A4 không phải phương án ghép tốt nhất trên test.** F1 all: A1 0.742, A2 0.751, A3 0.749, A4 0.678 (`tables.md › Ghép cặp`). A4 được chọn vì tốt nhất trên dev (0.697). Cấu hình đã khóa, không chỉnh lại; kết quả được báo cáo như vậy.
9. **Độ tin cậy của gold test (câu phản biện 5) còn treo.** Quyết định của người dùng ngày 09/12: `rebuttal.md` mục 5 chưa tách kappa gán thử (dev, hướng dẫn v1) khỏi độ tin cậy của gold test; bằng chứng duy nhất cho gold test là tỷ lệ sửa 22/343 (6.4%, `1-data.md` mục 5.3), người rà không gán mù. Phần này đã ghi ở `final/tong-hop.md` mục 7. Gán mù lại khoảng 50 dòng test là tùy chọn, chưa làm.
10. **Kiểm lời giải thích chưa làm.** `docs/report/explanation-check.csv` đã lấy mẫu nhưng chưa chấm. Đây là đánh giá của người; Claude không chấm (cùng tinh thần với quy tắc "nhãn gold không do LLM gán").
11. **Nguyên nhân lỗi chỉ mới có bản tự động.** Cột `cause` (người điền) vẫn trống; cột `cause_auto` được điền bằng luật ở mục 4. Commit dùng thông điệp "docs: error analysis sample (rule-based causes) and explanation-check sheet" thay cho "docs: error analysis and explanation check" của kế hoạch, vì hai file chưa được người điền.
12. **Chưa làm slide và kịch bản demo** (quyết định của người dùng ngày 09/12: chỉ viết báo cáo). Video demo cũng chưa quay; trước khi quay phải giải nén lại cache bằng `unzip -o`.
13. **Báo cáo phase của thành viên:** `3-matching.md` chưa từng được viết. `2-llm.md` đã bị gỡ khỏi git ở `1d62daf` (vẫn xem được ở `a3ac7fc`). Bảng dev của A0–A4 và C1/C2 e2e vì vậy chỉ có trong `tables-dev.md` và `5-evaluation.md`; `tables-dev.md` không có `c1_e2e`, `c2_e2e`.
14. **Kiểm cùng model (Task 8.2, Bước 3)** ra hai cặp (7B và 14B) thay vì một. Chấp nhận vì quy tắc là một model cho mỗi vai trò (B1 dùng 14B theo D4; verify dùng 14B theo quyết định Phase 6), ghi ở `config-freeze.md` mục 3. Không tạo config `*_7b` (D4 = 14B).
15. **Khóa code:** không có thay đổi code nào sau `d873d0b` (08/12). Commit `bad5300` (prompt v3, TV-Phân loại, 07/12) chỉ nằm trên `origin/feat/classify`, không gộp; cấu hình khóa dùng `PROMPT_VERSION = v2`.

## 4. Phân tích lỗi (Task 8.5)

### 4.1. Mẫu ca sai

Lệnh: `python -m vireg.eval.errors --config full --n 30 --seed 2026 --out docs/report/error-sample.csv` (in "error rows found: 220"). Đã chạy lại ra file tạm: trùng từng byte với file đã commit trước khi thêm cột.

Cột `cause_auto` (sau cột `cause`) điền bằng luật sau, chỉ dựa trên chính dòng đó:

| Điều kiện | `cause_auto` |
|---|---|
| `pred` là `NO_MATCH`: không có Change cùng `pair_id` với gold nhưng có Change chạm node của dòng (quy tắc G5, `5-evaluation.md` mục 2.2), tức hệ thống ghép khác gold | `ghép` |
| Cặp gold có Change cùng `pair_id` nhưng nhãn đầu sai (kể cả `ERROR`) | `phân loại` |
| `kind` có `indirect` (cờ gián tiếp cũng sai) | thêm `; gián tiếp` |

`parse` và `trích dẫn` không bao giờ được gán bằng luật vì không nhìn thấy từ dòng dữ liệu. Script (chạy ở gốc repo, một lần; từ chối chạy nếu cột đã có; kiểm bỏ cột mới thì ra đúng byte của file gốc):

```python
"""Add a rule-based cause_auto column to docs/report/error-sample.csv (Phase 8, Task 8.6).

Rule (from the row alone; the human column 'cause' stays empty):
  pred NO_MATCH  -> 'ghép'       (G5: no Change has the gold pair_id, but some Change
                                  touches the row's nodes under another pair_id)
  pred ERROR     -> 'phân loại'  (classify output broke the schema, labels = [])
  other wrong main label -> 'phân loại' (gold pair_id was matched, labels[0] differs)
  kind contains 'indirect' -> append '; gián tiếp' (indirect flag also wrong)
'parse' and 'trích dẫn' are never assigned by rule: they cannot be seen from the row.
Usage (repo root): python add_cause_auto.py docs/report/error-sample.csv
"""
import csv
import io
import sys

path = sys.argv[1]
raw = open(path, 'rb').read()
rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline='')))
fields = list(rows[0].keys())
if 'cause_auto' in fields:
    sys.exit('cause_auto already present: refusing to run twice')


def cause_auto(r):
    pred = r['pred'].replace(' (indirect)', '')
    kinds = r['kind'].split('+')
    if 'label' in kinds:
        cause = 'ghép' if pred == 'NO_MATCH' else 'phân loại'
    else:
        cause = 'ghép' if pred == 'NO_MATCH' else ''
    if 'indirect' in kinds:
        cause = (cause + '; ' if cause else '') + 'gián tiếp'
    return cause


new_fields = fields[: fields.index('cause') + 1] + ['cause_auto'] + fields[fields.index('cause') + 1:]
for r in rows:
    r['cause_auto'] = cause_auto(r)

buf = io.StringIO(newline='')
w = csv.DictWriter(buf, fieldnames=new_fields)
w.writeheader()
w.writerows(rows)
out = buf.getvalue().encode('utf-8-sig')

# check: dropping cause_auto again gives the original bytes
chk = io.StringIO(newline='')
w2 = csv.DictWriter(chk, fieldnames=fields, extrasaction='ignore')
w2.writeheader()
w2.writerows(rows)
assert chk.getvalue().encode('utf-8-sig') == raw, 'round trip differs from original'

open(path, 'wb').write(out)
counts = {}
for r in rows:
    counts[r['cause_auto']] = counts.get(r['cause_auto'], 0) + 1
sys.stdout.reconfigure(encoding='utf-8')
print(len(rows), 'rows', counts)
```

Kết quả (30 dòng): `ghép` 19, `phân loại` 9, `ghép; gián tiếp` 1, `phân loại; gián tiếp` 1. Tức ghép 20/30, phân loại 10/30, 2 ca sai cả cờ gián tiếp.

- **Tỷ lệ trong mẫu phù hợp với toàn bộ** (chỉ là kiểm tra nhất quán trên 30 dòng, không chứng minh mẫu đại diện). Trong ma trận nhầm lẫn của Full trên test, 145 trong 218 dòng sai nhãn là `NO_MATCH` (`runs/full/metrics.json`, `classification.all.confusion`), gần với 20/30 của mẫu. (220 dòng sai của `vireg.eval.errors` gồm cả 2 dòng chỉ sai cờ gián tiếp.)
- Trong 20 ca `ghép`: 3 ca gold là ADDED và 1 ca DELETED, nhưng node đã bị ghép với node khác.
- Trong 10 ca `phân loại`: 5 ca gold là REWORDED bị gọi thành `MODIFIED_*`; 3 ca gọi sai loại MODIFIED; 1 ca DEADLINE bị gọi REWORDED; 1 ca DEADLINE bị gọi MOVED và gắn nhầm `indirect` (`p5@old/d12/k2`).
- Gợi ý cho lượt điền tay: hai dòng nằm trong Điều có cảnh báo parse đã ghi ở `1-data.md` mục 3: `p3@old/d9/k6` (điểm nhảy c sang đ) và `p4@old/d13/k5` (Điều 13 cũ nhảy Khoản 1 sang 3; đây là ca sót gián tiếp). Cả hai cảnh báo được ghi là lỗi đánh số của văn bản gốc, không mất chữ, nên luật không gán `parse`.

### 4.2. Mẫu lời giải thích

`docs/report/explanation-check.csv`: 30 trong 218 lời giải thích do LLM sinh (`method = c2`) trong `runs/full/*/verified.jsonl`, lấy bằng `random.Random(2026).sample`. Không gồm Change do luật quyết (`c2+rule`). Tập lấy mẫu gồm cả cặp dev và test (verify chạy trên cả văn bản). Cột `danh_gia (đúng/sai/thiếu)` và `ghi_chu` để người chấm. Script (chạy ở gốc repo; **không chạy lại**, vì sẽ ghi đè file):

```python
import csv, glob, json, random
rows = []
for p in sorted(glob.glob('runs/full/p*/verified.jsonl')):
    dp = p.replace('\\', '/').split('/')[2]
    trees = {s: {n['id']: n['text'] for n in json.load(open(f'data/parsed/{dp}/{s}.tree.json', encoding='utf-8'))['nodes']} for s in ('old', 'new')}
    for l in open(p, encoding='utf-8'):
        c = json.loads(l)
        if not (c.get('explanation') or '').strip() or c.get('method') not in ('c2',):
            continue
        rows.append({'pair_id': c['pair_id'], 'labels': '+'.join(c['labels']),
                     'indirect': c.get('indirect'), 'via_refs': ';'.join(c.get('via_refs') or []),
                     'old_text': ' '.join(trees['old'].get(i, '') for i in c['old_ids']),
                     'new_text': ' '.join(trees['new'].get(i, '') for i in c['new_ids']),
                     'explanation': c['explanation'],
                     'citations': ' | '.join(f"{q['side']}:{q['quote']}" for q in c.get('citations') or []),
                     'danh_gia (đúng/sai/thiếu)': '', 'ghi_chu': ''})
print('pool', len(rows), 'methods ok')
sample = random.Random(2026).sample(rows, 30)
with open('docs/report/explanation-check.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(sample[0])); w.writeheader(); w.writerows(sample)
print('written', len(sample))
```

## 5. Module đã đụng tới

| Module / file | Input | Output | Lệnh |
|---|---|---|---|
| `vireg/eval/errors.py` (không sửa) | `configs/full.yaml`, `runs/full/<cặp>/verified.jsonl`, gold test, cây | `docs/report/error-sample.csv` | mục 4.1 |
| script `add_cause_auto.py` (không nằm trong repo; nội dung ở mục 4.1) | `docs/report/error-sample.csv` | cùng file, thêm cột `cause_auto` | `python add_cause_auto.py docs/report/error-sample.csv` |
| script `explsample.py` (không nằm trong repo; nội dung ở mục 4.2) | `runs/full/p*/verified.jsonl`, `data/parsed/<cặp>/` | `docs/report/explanation-check.csv` | `python explsample.py` |
| `vireg/eval/report.py` (không sửa) | 17 file `runs/<cfg>/metrics.json` | `docs/report/tables.md` | mục 2 |
| `docs/report/final/*.md` | `tables.md`, `tables-dev.md`, `rebuttal.md`, `metrics.json`, báo cáo phase, `git log` | 5 file báo cáo cuối | không có lệnh |

## 6. Kiểm lại tiêu chí thành công S1–S7 (PRD mục 4)

| # | Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|---|
| S1 | Pipeline chạy end-to-end trên ít nhất 3 cặp văn bản | **Đạt.** B2 và Full chạy ghép → phân loại → verify → chấm trên 5 cặp (p1–p5) | `tables.md` (b2, full); `runs/full/<p1..p5>/` |
| S2 | Có gold, kèm Cohen's kappa trên khoảng 100 cặp gán kép | **Không đạt như PRD viết.** Có gold 560 cặp, nhưng kappa chỉ đo trên 30 hàng gán thử (dev, hướng dẫn v1): gộp ghép 0.441, nhãn 0.395. Không có khoảng 100 cặp gán kép | `5-evaluation.md` mục 3; `final/tong-hop.md` mục 7 |
| S3 | Có số cho B0, B1, A0–A4, C1 so với C2, B2 so với Full | **Đạt** | `tables.md` (17 config) |
| S4 | Trả lời bằng con số cả 7 câu phản biện | **Đạt một phần.** Câu 1–6 có số; câu 7 (RegTrack, LegDiff) chỉ trả lời định tính, vì nhóm không chạy trên dữ liệu của hai bài đó | `rebuttal.md` (tóm tắt đầu file và mục 7) |
| S5 | Demo hiển thị hai bản song song kèm danh sách thay đổi | **Đạt.** Demo React + FastAPI, chế độ cache-only. Slide, kịch bản demo và video chưa làm | `7-synthetic-demo.md` mục 4 |
| S6 | Tổng chi phí LLM bằng 0 đồng | **Đạt**, với phạm vi là các lần gọi LLM của hệ thống (qua `vireg/llm`): model mở Qwen2.5 7B/14B qua vLLM trên GPU miễn phí của Kaggle; không dùng API trả phí. Gold được Claude gán trước rồi người duyệt (mục 3 ý 9; `1-data.md` mục 5.3); việc đó nằm ngoài pipeline và không được tính trong tiêu chí này | `rebuttal.md` mục 6; `config-freeze.md` |
| S7 | Mỗi thành viên có phần code, commit và ít nhất một bảng số liệu đứng tên mình | **Đạt một phần.** Mỗi thành viên có commit trong git. Lệnh `git shortlog -sn --all --no-merges`, chạy ngay sau commit `cb22bc5` (trước commit sửa review): tiendze 112 (kể cả `cb22bc5`), Phamtienxinchao 25, Phan Thuan 11, imneit06 5; ngoài ra `kaggle-run` 2 (commit kết quả do notebook Kaggle tạo, `b6545fc`, `fe459ae`) và `Tấn Tiến` 1 (`145a5f6`, Initial commit). Số này tính mọi loại commit (code, dữ liệu, tài liệu). Bảng test của từng phần nằm trong commit do trưởng nhóm tạo, có `Co-authored-by` của thành viên (`adb5ab8`, `cd32d30`, `2be9ec2`, `5756e81`); thành viên không tự chạy. File báo cáo cuối của thành viên là bản nháp do trưởng nhóm soạn, chờ duyệt | `git shortlog -sn --all --no-merges`; mục 2, mục 3 ý 1–2 |

## 7. Việc còn dở

| Việc | Ai | Ghi chú |
|---|---|---|
| Điền cột `cause` trong `error-sample.csv` và tổng hợp theo nguyên nhân | người (cả nhóm) | `cause_auto` chỉ là gợi ý |
| Chấm 30 lời giải thích trong `explanation-check.csv` (đúng/sai/thiếu) | người | không để LLM chấm |
| Duyệt và sửa ba file thành viên trong `docs/report/final/` | từng thành viên | hiện là bản nháp |
| Gán mù lại khoảng 50 dòng test để đo độ tin cậy gold (tùy chọn) | người gán | quyết định treo ngày 09/12 |
| Slide, kịch bản demo | nhóm | người dùng hoãn |
| Video demo | trưởng nhóm | giải nén lại `cache/llm` bằng `unzip -o` trước khi quay |
| Push / merge `exp/phase8` | người dùng | chỉ khi người dùng ra lệnh |

## 8. Bước tiếp theo

1. Người dùng đọc báo cáo này và `docs/report/final/`; gửi ba file thành viên cho từng người duyệt.
2. Điền `cause` và chấm lời giải thích; sau đó cập nhật mục 4 của báo cáo này và `final/tong-hop.md` mục 6.
3. Nếu có thời gian: gán mù lại khoảng 50 dòng test và tính kappa với gold hiện tại.
4. Slide và video demo.
5. Push và merge vào `main` khi người dùng ra lệnh.
