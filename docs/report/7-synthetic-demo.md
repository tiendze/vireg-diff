# Báo cáo Phase 7: Tập nhiễu tổng hợp và demo web

Người làm: trưởng nhóm · Branch: `feat/synth-demo` · Cập nhật: 08/12/2026

## 1. Tóm tắt

| Task | Nội dung | Commit |
|---|---|---|
| 7.1 | Ba phép sửa có kiểm soát: `change_number`, `swap_modal`, `add_negation` (`vireg/synth/transforms.py`) | `b2bf867` |
| 7.2 | Sinh cặp tổng hợp (`generate.py`, `__main__.py`), `configs/synth_b2.yaml`, `configs/synth_full.yaml`, gold `gold/synth-*` | `1939c7d` |
| 7.2 (sửa) | Ba vòng sửa nhãn "được" và số sau review (mục 2.7); thêm nguồn p5 | `b984bca`, `2557653`, `ad3b815`, `f79ff22` |
| 7.3 | `demo/bundle.py`: dựng bundle JSON cho giao diện | `4d2386c` |
| 7.4 | `demo/runner.py`: chạy parse, classify, verify ở chế độ cache-only trên hai file tải lên | `5106764` |
| 7.5 | `demo/api.py`: backend FastAPI; test API bỏ qua khi thiếu extra `demo` | `75692dc`, `099f35a` |
| 7.6 | Scaffold Vite + React + Tailwind, hệ thống thiết kế (`DESIGN.md`), hàm tô sáng `segments()` | `f0bb05f` |
| 7.7 | Màn hình xem hai bản song song, danh sách thay đổi, tải lên; sửa lỗi sau review; sửa nguồn zip trong README | `a62bddb`, `5e7f63e`, `cda8161` |
| Chỉnh giao diện 08/12 | Gọn phần tóm tắt các bước sau khi tải lên | `ff446d4` |
| | Mở ở màn hình tải lên, kết quả đã lưu nằm dưới `?runs` | `9897a07` |
| | Bỏ nhãn "Kết quả · <doc_pair>" ở tiêu đề | `f623a96` |
| | Ẩn các ký hiệu "Lx → NHÃN" do model tự viết trong phần giải thích | `0c862d7` |
| | Ghi chú verify dễ đọc; bấm `via_refs` để nhảy tới điều khoản được dẫn chiếu | `be9e220`, `ca92f45` |
| | Tên điều khoản dễ đọc thay cho `d2/k1`; kéo đổi kích thước các khung | `6be629a` |
| 7.8 | Báo cáo này; kiểm tên file trong cây thư mục của `architecture.md` (mục 8) | `ff3d5b7` |
| | Tên điều khoản dễ đọc cả trong phần giải thích | `50bcf89` |
| Review cuối | Số chỉ thời gian là `MODIFIED_DEADLINE` nên `change_number` bỏ qua; thêm chủ thể bị động cho "được"; test gắn nhãn với loại phép; sinh lại gold `synth-*`; API kiểm tên bằng `re.fullmatch` | `564ee36` |
| | Cập nhật báo cáo này và `demo/README.md` (giải nén `cache/llm` bằng `-o`) | commit này |

Kiểm tra: `python -m pytest -q` → **518 passed**; `npx vitest run` (ở `demo/web`) → **9 file, 119 test passed**; `ruff check .` sạch; `npm run build` và `npm run lint` (ở `demo/web`) sạch. Mỗi task qua review spec và chất lượng.

**Chưa chạy synth_b2/synth_full (chờ khóa prompt C2 ở Task 8.2).** Bảng kết quả ở mục 3 vì vậy còn trống. Bước chạy là lệnh nặng, người dùng tự chạy trên Kaggle.

## 2. Tập nhiễu tổng hợp (FR-24)

Mục đích: các ca có nhãn **biết trước theo cách dựng**, để chấm riêng ba loại thay đổi (số, nghĩa vụ, không đổi) và ca dẫn chiếu gián tiếp. Báo cáo riêng, không trộn vào số liệu p1–p5.

### 2.1. Các phép sửa và nhãn gold

| Phép (`evidence`) | Hàm | Biến đổi | Nhãn gold |
|---|---|---|---|
| `synth:number` | `change_number` | đổi phần nguyên của một số lượng; giữ phần thập phân `,dd`, dấu `%` và kiểu nhóm nghìn bằng dấu chấm | `MODIFIED_NUMBER` |
| `synth:modal` | `swap_modal` | "phải" → "có thể", hoặc "được" → "phải" | `MODIFIED_OBLIGATION` |
| `synth:negation` | `add_negation` | "được" → "không được" | `MODIFIED_OBLIGATION` |
| (không sửa) | | Điều không bị chạm | `UNCHANGED` |

Giá trị mới của `change_number`: bước `10^(số chữ số − 2)` (tối thiểu 1), lệch ±1 hoặc ±2 bước, kết quả ≥ 1, khác giá trị cũ và **khác mọi số khác trong cùng đoạn**, với `%` thì ≤ 100. Một đầu của khoảng ("từ X đến Y", "X - Y") luôn giữ X < Y.

### 2.2. Quy tắc loại ứng viên

**Số.** Bỏ qua số nếu:
- đứng sau từ tham chiếu: Điều, khoản, điểm, Chương, Mục, Phụ lục, số, ngày, tháng, năm, khóa/khoá; và phần còn lại của danh sách tham chiếu ("khoản 1, 2 và 3", "Điều 5 đến 7");
- dính vào mã văn bản ("08/2012/QH13", kề dấu `/`);
- là đánh số mục hoặc danh sách: "5.2.", "1.2.3", hoặc "2." / "3)" ở đầu dòng;
- bắt đầu bằng số 0 ("06");
- đứng ngay trước một đơn vị thời gian: giờ, phút, ngày, tuần, tháng, năm, học kỳ, kỳ, buổi ("2 tuần", "1,5 năm", "1.000 giờ"), kể cả đầu kia của một khoảng ("từ 2 đến 3 năm", "2-3 tuần": bỏ cả hai số). Theo `docs/annotation-guide.md` (mục 4 và 8), con số chỉ thời gian là `MODIFIED_DEADLINE`, không phải `MODIFIED_NUMBER`, mà phép `synth:number` chỉ sinh nhãn `MODIFIED_NUMBER`. Các số này vẫn tính vào tập "số khác trong đoạn" mà giá trị mới phải tránh.

**"được".** Chỉ coi là *quyền* (đủ điều kiện để đổi thành "phải" hoặc "không được") khi:
- không đứng sau: phải, đã, đang, sẽ, vừa, mới, cần, nên, có thể, không, chưa, cũng, đều, nếu, vẫn;
- không đứng trước chủ thể bị động (trường, nhà trường, cơ sở, hiệu trưởng, khoa, hội đồng, bộ, cấp, phòng, giảng viên, người, cán bộ; danh sách `_AGENTS`), ví dụ "sau khi được phòng Đào tạo chấp thuận";
- không đứng trước động từ bị động (ban hành, thực hiện, quy định, áp dụng, công nhận, xác định, xem xét, xây dựng, chấp nhận, miễn trừ, giữ… tổng cộng 27 từ trong `_PASSIVE_VERBS`);
- không đứng trước dấu câu hoặc cuối đoạn ("tích lũy được,"); riêng `swap_modal` còn bỏ "được phép" (sẽ thành "phải phép").

"phải" bị bỏ qua khi đứng sau "không"/"chưa" hoặc sau "bên" ("bên phải").

### 2.3. Cách sinh (`vireg/synth/generate.py`)

- Cả hai bên đều dựng lại bằng `build_tree(text, doc_pair, side, source)` (chạy luôn `extract_refs`, `extract_terms`, `validate_tree`), không đổi id bằng thay chuỗi. Bên cũ phải có đúng tập id ngắn của bản nguồn.
- Mỗi Điều sửa **tối đa một Khoản** (một nhãn mỗi dòng gold ở mức `dieu`). Một phép sửa chỉ được nhận nếu sau khi parse lại tập id không đổi và text Khoản đã khác.
- `make_basic`: mỗi loại phép sửa tối đa `--n-per-kind` Khoản. Mọi Điều còn lại là `UNCHANGED`.
- `make_xref_cases`: chọn Khoản T chứa số mà **một Điều khác** dẫn chiếu tới (trực tiếp hoặc qua tổ tiên), đổi số đó. Dòng chứa T là `MODIFIED_NUMBER`. Dòng chứa nút dẫn chiếu A là `UNCHANGED` với `indirect=true`, `via_refs` = các id cũ mà A dẫn chiếu. Ca bị bỏ nếu A cùng Điều với T, hoặc nếu bên mới không còn giữ dẫn chiếu đó. Mỗi ca là một cặp văn bản hoàn chỉnh (`synth-<nguồn>-xref-<i>`).
- `has_crossref` của mọi dòng gold lấy từ `annotate.sheet.has_crossref` (cùng định nghĩa với gold thật); dòng gián tiếp luôn `true`.
- Mọi lần bốc ngẫu nhiên đều trên danh sách theo thứ tự cây, cùng một `Random(seed)`; có test chạy CLI hai lần với `PYTHONHASHSEED` khác nhau và so từng byte.

### 2.4. Nguồn: p1 và p5, không dùng p2

Nguồn là **p1** và **p5**. **p2 bị loại** vì p2 cung cấp ví dụ few-shot cho C2 (`p2 d1/k2`, `p2 d2/k1`): dùng p2 làm nguồn tổng hợp sẽ lặp lại đúng đoạn văn đã nằm trong prompt. p1 chỉ có 30 Điều nên ít ca; trưởng nhóm chọn thêm p5 (23 Điều).

### 2.5. Seed và lệnh sinh

```bash
# thư mục repo; cần data/parsed/p1 và data/parsed/p5 (từ data.zip). Mất khoảng vài giây mỗi lệnh.
python -m vireg.synth --source p1 --side old --seed 2026 --n-per-kind 10 --max-xref 15 --level dieu
python -m vireg.synth --source p5 --side old --seed 2026 --n-per-kind 10 --max-xref 15 --level dieu
```

Ghi ra `data/parsed/synth-<nguồn>-*/{old,new}.tree.json` và `gold/synth-<nguồn>-*/pairs.jsonl`. Seed 2026. Đã sinh lại hai lần trong thư mục tạm (`PYTHONHASHSEED` khác nhau): cả 12 file `pairs.jsonl` và 24 file `*.tree.json` trùng từng byte với bản trong repo. Kết quả in ra: `synth-p1-basic: modal=10, negation=1, number=10 (30 dòng gold)`, `synth-p5-basic: modal=10, number=10 (23 dòng gold)`, và 5 ca xref cho mỗi nguồn (`--max-xref 15` chỉ là trần; số ca bị giới hạn bởi Khoản được dẫn chiếu và có số hợp lệ).

### 2.6. Số ca theo cặp văn bản

12 cặp văn bản, 318 dòng gold. Mọi dòng có `annotator=synth`, `split=test`, `difficulty=easy`.

| doc_pair | Dòng gold | number | modal | negation | UNCHANGED | indirect |
|---|---|---|---|---|---|---|
| `synth-p1-basic` | 30 | 10 | 10 | 1 | 9 | 0 |
| `synth-p5-basic` | 23 | 10 | 10 | 0 | 3 | 0 |

| doc_pair (xref) | Dòng gold | Dòng `MODIFIED_NUMBER` | Dòng `UNCHANGED` + indirect |
|---|---|---|---|
| `synth-p1-xref-0` | 30 | 1 | 2 |
| `synth-p1-xref-1` … `-4` | 30 mỗi cặp | 1 mỗi cặp | 1 mỗi cặp |
| `synth-p5-xref-0` … `-4` | 23 mỗi cặp | 1 mỗi cặp | 1 mỗi cặp |

Tổng 318 dòng = 51 dòng sửa (`MODIFIED_NUMBER` 30 + `MODIFIED_OBLIGATION` 21; trong đó 41 dòng ở hai cặp basic) + 267 dòng `UNCHANGED`. Có **11 dòng gold `indirect=true`** (6 ở p1, 5 ở p5). Tức recall indirect ở tập này tính trên 11 dòng, nhiều hơn hẳn dev p1–p5 (1 dòng). Sau review cuối (`564ee36`) các con số trên không đổi: số phép sửa mỗi loại vẫn như cũ vì bộ sinh lấy đủ tối đa 10 Khoản cho mỗi loại, nhưng vị trí các phép sửa trong `synth-p5-basic` dịch chuyển (cả `modal` lẫn `number`). Chỉ `gold/synth-p5-basic` đổi (8 Điều đổi nhãn, xem mục 2.8) và bên mới của `synth-p1-xref-0` (sửa số khác trong cùng Khoản `d2/k4`).

### 2.7. Cấu hình và dữ liệu

- `configs/synth_b2.yaml` và `configs/synth_full.yaml`: như `b2` và `full` (classify C2 bằng Qwen 7B kèm few-shot `configs/fewshot/c2.yaml`; `synth_full` bật Verifier và Resolver với verify bằng Qwen 14B), `doc_pairs` là 12 cặp trên, `split: test`, `locked: true`.
- **Ghép cặp dùng `a0` ở mức `dieu`** (`match: {method: a0, level: dieu}`): stage evaluate ghép gold với kết quả theo `pair_id`, nên mức ghép phải bằng mức của gold. `a0` ghép theo số hiệu (và theo tiêu đề ở mức Điều), không dùng model.
- **`data/parsed/synth-*` không nằm trong git** (`/data/` bị ignore có chủ ý); chỉ `gold/synth-*` được commit. Trước khi chạy trên Kaggle phải sinh lại hai lệnh ở mục 2.5 để có cây văn bản.

### 2.8. Kiểm định chất lượng nhãn

Review Task 7.2 phát hiện nhãn gold sai: 5 trên 10 ca "modal" đầu tiên là "được" bị động (ví dụ "đã được đánh giá"), đổi thành "phải" thì không còn là đổi nghĩa vụ. Sau đó có **3 vòng sửa** (`b984bca`, `ad3b815`, `f79ff22`) siết dần điều kiện ở mục 2.2, sau khi người thực hiện lập danh sách kiểm từng phép sửa của p1 và p5 (41 dòng MODIFIED được duyệt ở vòng re-review). Vòng 3 dừng ở đây: phần nhiễu còn lại được chấp nhận và ghi lại, không chạy thêm heuristic.

**Review cuối** (`564ee36`) sửa hai điểm rồi sinh lại gold:
- Con số chỉ thời gian là `MODIFIED_DEADLINE` theo `docs/annotation-guide.md`, nên gold cũ có 4 dòng `MODIFIED_NUMBER` sai nhãn: `synth-p1-xref-0 d2/k4` ("khoá đại học 5 năm" → "7 năm"), `synth-p5-basic d4/k1` ("đến 20 giờ" → "22 giờ"), `d6/k2` ("tối thiểu 30 tuần" → "29 tuần"), `d17/k4` ("trước kỳ học mới 2 tuần" → "1 tuần"). `change_number` nay bỏ qua các số này (mục 2.2).
- "được" trước phòng, giảng viên, người, cán bộ là bị động: dòng `synth-p5-basic d7/k3` ("sau khi được phòng Đào tạo chấp thuận" → "sau khi phải phòng…") không còn.

Sau khi sinh lại, đã đối chiếu cả 51 dòng MODIFIED với `data/parsed/synth-*/{old,new}.tree.json` (đoạn trước → sau). Không dòng nào sửa số đứng trước đơn vị thời gian, kể cả đầu kia của khoảng. Nhiễu còn lại:
- **Sai nhãn:** `synth-p5-basic d11/k5`: "số tín chỉ tích lũy được từ đầu khóa học" → "tích lũy phải từ đầu khóa học". "được" là bổ ngữ ("tích lũy được"), không phải quyền, nên **nhãn `MODIFIED_OBLIGATION` sai**. Chưa sửa: theo quyết định ở review cuối, không thêm heuristic nữa.
- **Mơ hồ (nghĩa vụ):** `synth-p1-basic d11/k1` ("tối đa được rút bớt" → "tối đa phải rút bớt"); `synth-p1-basic d24/k3` ("ngành đào tạo đòi hỏi phải dành nhiều thời gian" → "đòi hỏi có thể dành": "đòi hỏi phải" là "cần", không phải nghĩa vụ của một chủ thể); `synth-p1-basic d6/k1` ("để sinh viên có điều kiện được học lại" → "có điều kiện phải học lại").
- **Nhãn `MODIFIED_NUMBER` đúng nhưng nội dung vô lý:** `synth-p5-xref-3 d10/k3` ("từ 8,5 đến 10,0" → "đến 11,0", vượt thang 10); `synth-p1-basic d22/k1` ("thang điểm 10 (từ 0 đến 10)" → "(từ 2 đến 10)"); `synth-p1-xref-4 d16/k1` ("dưới 1,60 đối với sinh viên năm thứ ba" → "dưới 3,60", phá thứ tự tăng dần của các ngưỡng). Dòng `synth-p5-basic d11/k4` ("đến cận 3,6" → "đến cận 5,6") đã không còn.
- `synth-p1-basic d10/k2`: "Có 3 hình thức đăng ký" → "Có 1 hình thức" (số khác) trong khi danh sách bên dưới vẫn liệt kê 3 hình thức.
- "kiểu N văn bằng" là tên loại hình, không phải ngưỡng (`synth-p1-basic d2/k2`, `synth-p1-xref-3 d2/k2`).

**Khuyến nghị:** trước khi báo số cuối cùng, một người kiểm tay 41 dòng MODIFIED của hai cặp basic (và 10 dòng T của xref), đánh dấu dòng sai (ít nhất `synth-p5-basic d11/k5`) rồi loại hoặc sửa nhãn. Chỉ có 51 dòng sửa, nên mỗi dòng sai chiếm khoảng 2% của các dòng sửa.

## 3. Kết quả trên tập nhiễu

**Chưa chạy synth_b2/synth_full (chờ khóa prompt C2 ở Task 8.2).**

| Chỉ số | synth_b2 | synth_full |
|---|---|---|
| macro-F1 (nhãn chính) | chưa chạy | chưa chạy |
| Độ đúng mức "thuộc nhóm MODIFIED" (`coarse_accuracy`: gộp mọi `MODIFIED_*` thành `MODIFIED`) | chưa chạy | chưa chạy |
| Recall indirect (11 dòng gold) | chưa chạy | chưa chạy |

Lệnh nặng, **người dùng tự chạy** sau Task 8.2 (thư mục repo; cần `data/parsed/p1`, `p5` và hai lệnh sinh ở mục 2.5 trước):

```bash
# Kaggle T4 (vLLM). synth_b2: classify 7B, không verify.
python -m vireg run --config configs/synth_b2.yaml --stage all
# synth_full: chạy từng stage riêng để 7B giải phóng GPU trước khi nạp 14B (như Phase 6).
python -m vireg run --config configs/synth_full.yaml --stage match
python -m vireg run --config configs/synth_full.yaml --stage classify
python -m vireg run --config configs/synth_full.yaml --stage verify
```

`--stage all` chạy match, classify, verify rồi evaluate (không có parse; cây văn bản đã có từ lệnh sinh). Thời gian chưa đo cho tập này (tham chiếu: classify p1–p5, 219 lời gọi, mất khoảng 10,5 phút trên T4 theo báo cáo Phase 6). Ghi ra `runs/synth_*/<cặp>/{pairs,changes,verified}.jsonl`, `llm_calls.*.jsonl`, và `cache/llm/`. Classify của hai config giống nhau nên chạy trong cùng thư mục cache thì lượt sau trúng cache của lượt trước.

Sau khi tải `out.zip` về máy, giải nén vào repo rồi chấm bằng cache (không gọi LLM):

```bash
python -m vireg run --config configs/synth_b2.yaml --stage evaluate --cache-only
python -m vireg run --config configs/synth_full.yaml --stage evaluate --cache-only
python -m vireg report --configs synth_b2 synth_full --out docs/report/tables-synth.md
```

Lưu ý từ Phase 6: vLLM không tất định giữa các phiên, nên kết quả chuẩn là `changes.jsonl`/`verified.jsonl` do Kaggle sinh, không phải lần chạy lại classify trên máy khác. Chỉ chạy một lần sau khi đã khóa cấu hình (quy tắc không rò rỉ test).

## 4. Demo web (FR-26, FR-27, FR-28)

### 4.1. Kiến trúc

```
upload (old, new) → demo/api.py → demo/runner.py → parse/classify/verify (cache-only) → demo/bundle.py → JSON → React
runs/<cfg>/<dp>/verified.jsonl ──────────────────────────────────────→ demo/bundle.py → JSON → React   (?runs)
```

- **`demo/bundle.py`** (Python thuần, không import web): `spans_for`, `build_bundle`, `load_bundle`, `list_runs`. Bundle gồm `config`, `doc_pair`, `source` (`verified` | `changes` | `upload`), `old`/`new` (`text` + `nodes` gồm id, level, number, title, span) và `changes` (đủ trường của `Change` kèm `spans.old/new`). Vùng tô sáng = span của node thuộc thay đổi + các citation định vị được; citation `-1/-1` vẫn được liệt kê nhưng không tô. Giữ mọi Change, kể cả dòng lỗi. `load_bundle` đọc `verified.jsonl` nếu có, không thì `changes.jsonl`.
- **`demo/runner.py`**: `DemoPaths` (kế thừa `Paths`) chuyển `raw_dir`, `tree`, `stats`, `run_dir` của đúng cặp được tải lên sang thư mục tạm; cache LLM, gold và các cặp khác (C2 few-shot đọc cây p2, p3) vẫn là của repo, nên demo chỉ đọc. `identify_pair` so toàn văn đã chuẩn hóa của hai file với `data/parsed/<cặp>/` của từng cặp trong `configs/full.yaml`. `analyze_upload`: kiểm đuôi file → trích văn bản → nhận diện cặp → chép `pairs.jsonl` có sẵn → chạy stage `parse`, `classify`, `verify` với `cache_only=True` → dựng bundle kèm 4 `steps`. Cache thiếu thì `CacheMissError` nổ **trước khi dựng backend** (có test).
- **`demo/api.py`**: `create_app(paths, cfg_path, dist)`, `create_default_app()` (dùng `configs/full.yaml`, phục vụ luôn `demo/web/dist` nếu có).

| Endpoint | Thành công | Lỗi |
|---|---|---|
| `GET /api/runs` | danh sách cấu hình và cặp có đủ kết quả và hai cây | |
| `GET /api/runs/{config}/{doc_pair}` | bundle | 400 tên không khớp toàn bộ `[A-Za-z0-9_-]+` (`re.fullmatch`, nên tên có `\n` ở cuối cũng bị từ chối trước khi đọc file); 404 thiếu file chạy hoặc cây |
| `POST /api/analyze` (field `old`, `new`) | bundle `source=upload` + `steps` | 422 văn bản lạ hoặc đảo bên; 409 thiếu khóa trong cache, hoặc máy demo thiếu `pairs.jsonl`; 400 sai đuôi file, thiếu field, quá 20 MB, lỗi parse, file không hợp lệ |

- **Frontend `demo/web`** (Vite + React + Tailwind v4): `App.tsx` chọn chế độ theo `?runs` (`utils/mode.ts`): `UploadFirstApp` (mặc định) hoặc `RunBrowserApp`. Thành phần: `Viewer` (hai `DocPane` trên, `ChangeDetail` dưới, `ChangeList` bên trái), `RefDetail`, `Splitter`, `UploadPanel`, `Badges`. Logic thuần ở `src/utils` (`highlight`, `changes`, `explanation`, `notes`, `refs`, `layout`, `errors`, `mode`) đều có test.

### 4.2. Quyết định thiết kế

- **React + FastAPI thay vì Streamlit.** Đã cập nhật PRD (mục 5, FR-28) và `architecture.md` (07/12).
- **Chỉ cache-only.** Demo không gọi LLM; máy trình bày không có GPU.
- **Mở ở màn hình tải lên** (08/12 theo yêu cầu của người dùng; commit `9897a07`): không hiện danh sách cặp hay cấu hình. Kết quả đã lưu trong `runs/` (kể cả `synth_*`) xem tại `?runs`.
- **Tên điều khoản dễ đọc** ("Khoản 1 Điều 2") thay cho `d2/k1`; id ngắn nằm ở tooltip.
- **Ba đường chia kéo được** (danh sách | hai bản, bản cũ | bản mới, hai bản | chi tiết), dùng được bằng chuột và bàn phím, nhớ trong `localStorage`.
- **Ẩn "(Lx → NHÃN)"** model tự viết trong giải thích, chỉ khi hiển thị (`runs/` không đổi).
- **Ghi chú verify dễ đọc:** vết ReAct của Resolver gập dưới "Chi tiết kỹ thuật".
- **Nhảy tới điều khoản được dẫn chiếu gián tiếp:** bấm một `via_ref` thì chọn thay đổi bao phủ nó, hoặc focus node đó, có nút quay lại.
- **Icon SVG** thay cho ký tự ↪ / ⚠ (không dùng emoji làm icon).
- **Hệ thống thiết kế** sinh bằng skill `ui-ux-pro-max` (Swiss Modernism 2.0, chỉ giao diện sáng; token ở `src/index.css`, mô tả ở `demo/web/DESIGN.md`). Màu **không phải tín hiệu chính**: mọi chip luôn in mã 3 chữ bằng `font-mono`; `DESIGN.md` ghi nhận 10 sắc độ không thể phân biệt hết với người mù màu.
- **Font Be Vietnam Pro** (có bộ ký tự tiếng Việt); không dùng Lato mà skill gợi ý vì Lato không có subset tiếng Việt. Offline rơi về Segoe UI/Roboto.

| Nhãn | Mã | Tên hiển thị | Nền chip | Chữ chip | Viền/vạch |
|---|---|---|---|---|---|
| `ADDED` | ADD | Thêm mới | `#DCFCE7` | `#14532D` | `#16A34A` |
| `DELETED` | DEL | Bãi bỏ | `#FEE2E2` | `#7F1D1D` | `#DC2626` |
| `MOVED` | MOV | Di chuyển | `#EDE9FE` | `#4C1D95` | `#7C3AED` |
| `REWORDED` | RWD | Diễn đạt lại | `#E0F2FE` | `#0C4A6E` | `#0284C7` |
| `MODIFIED_NUMBER` | NUM | Sửa số liệu | `#FEF3C7` | `#78350F` | `#D97706` |
| `MODIFIED_CONDITION` | CND | Sửa điều kiện | `#FFEDD5` | `#7C2D12` | `#EA580C` |
| `MODIFIED_SCOPE` | SCP | Sửa phạm vi | `#CCFBF1` | `#134E4A` | `#0D9488` |
| `MODIFIED_OBLIGATION` | OBL | Sửa nghĩa vụ | `#FCE7F3` | `#831843` | `#DB2777` |
| `MODIFIED_DEADLINE` | DDL | Sửa thời hạn | `#E0E7FF` | `#312E81` | `#4F46E5` |
| `UNCHANGED` | UNC | Không đổi | `#F1F5F9` | `#334155` | `#64748B` |

Chữ chip đạt tương phản 8:1 trở lên so với nền chip; màu viền đạt ít nhất 3:1 so với nền trắng (số đo trong `DESIGN.md`).

### 4.3. Cách chạy

```bash
pip install -e ".[demo]"          # thư mục repo: FastAPI, uvicorn, python-multipart
cd demo/web && npm install        # lần đầu

# Chế độ dev (sửa giao diện): hai terminal
uvicorn demo.api:create_default_app --factory --reload      # thư mục repo
cd demo/web && npm run dev                                   # mở http://localhost:5173

# Chế độ trình bày: một tiến trình
cd demo/web && npm run build && cd ../..
uvicorn demo.api:create_default_app --factory                # mở http://127.0.0.1:8000  (kết quả đã lưu: /?runs)
```

**Dữ liệu cần có** (các zip không nằm trong git; hỏi trưởng nhóm):

| Đường dẫn | Nguồn |
|---|---|
| `data/parsed/<cặp>/{old,new}.tree.json`, `data/raw/<cặp>/` | `data.zip` |
| `runs/full/<cặp>/pairs.jsonl` và phần classify (Qwen 7B) của `cache/llm/` | `out_full.zip` |
| phần verify (Qwen 14B) của `cache/llm/` | `out_full_14b.zip` |
| `runs/full/<cặp>/{verified,changes}.jsonl` | đã có trong git |

Cần **cả** `out_full.zip` và `out_full_14b.zip` thì `configs/full.yaml` trúng cache 100%; `out_full_v2.zip` không cần. Đã kiểm bằng đếm khóa cache: `full` cần 276 khóa = 219 (classify, `out_full.zip`) + 57 (verify, `out_full_14b.zip`).

**`cache/llm/` phải giải nén bằng `unzip -o` (ghi đè)** từ `out_full.zip` và `out_full_14b.zip`; `data.zip` và `runs/full/*/pairs.jsonl` vẫn dùng `-n` để không ghi đè file trong git (lệnh đầy đủ ở `demo/README.md`). Lý do, phát hiện ở review cuối: `cache/llm/` trên máy đã có sẵn các mục cũ **cùng khóa** (từ các lần giải nén zip khác), nên `-n` giữ lại bản cũ. Hậu quả là tải lên p4/p5 lỗi 409, còn p1–p3 cho kết quả khác `?runs`. Từ một lần giải nén sạch chỉ hai zip này, cả 5 cặp tái tạo đúng `verified.jsonl` (139/139, 95/95, 161/161, 115/115, 108/108 thay đổi). Phép đếm khóa ở trên chỉ chứng minh **có mặt** của khóa, không chứng minh **nội dung** đúng. Hai zip không có file nào trùng tên trong `cache/llm/` (293 và 57 file), nên thứ tự giải nén giữa chúng không quan trọng. `cache/llm/` không nằm trong git nên ghi đè là an toàn; nên sao lưu trước.

### 4.4. Kết quả chạy thử

- Tải lên p1 thật: classify trúng cache **28/28**, verify **1/1**, ra **139 thay đổi**, mất **0,4 s**; `git status` của `runs/`, `data/`, `cache/` không đổi sau khi chạy.
- Nhận diện cặp: file gốc của cả p1–p5 (cả `.docx` và `.pdf`) đều khớp đúng cặp (`normalize_text(extract_text(raw))` bằng `tree.text` ở cả hai bên).
- Lúc kiểm ở Task 7.5, `/api/runs` liệt kê 9 cấu hình × 5 cặp; `/api/runs/full/p1` → `verified`, 139 thay đổi; `/api/runs/full/zz` → 404 với thông báo tiếng Việt.
- Giao diện: 119 test vitest pass. Việc kiểm bằng mắt trên trình duyệt (cuộn đồng bộ, kéo khung) do người trình bày làm; các test render chỉ là markup tĩnh.

## 5. Giới hạn của chế độ cache-only (bắt buộc ghi rõ)

- **Chỉ các cặp p1–p5**, với parser, prompt và few-shot **không đổi** so với lượt chạy Kaggle. Đổi một trong ba thì văn bản được nhận diện khác hoặc khóa cache đổi, và tải lên báo lỗi 422 hoặc 409.
- **Ghép cặp dùng lại** `runs/<config>/<cặp>/pairs.jsonl` có sẵn, vì `bge-reranker` không có cache. Parse, classify, verify là code thật chạy lại; riêng bước ghép cặp thì không.
- **Văn bản lạ, tải đảo bên, hoặc thiếu khóa cache** → lỗi rõ ràng bằng tiếng Việt (422, 409 hoặc 400) và **không gọi LLM**.
- **Kết quả LLM trong demo là kết quả phát lại từ lượt chạy trên Kaggle T4** (máy trình bày không có GPU), không phải suy luận trực tiếp.
- Định dạng: `.docx`, `.html`, `.htm`, `.pdf`, `.txt`, mỗi file tối đa 20 MB.
- **Quyết định 08/12 của người dùng:** dải các bước trong giao diện **cố ý không còn hiện số lần trúng cache** hay đường dẫn `pairs.jsonl` (ghép cặp hiện "N cặp điều khoản", classify/verify hiện "N lượt gọi LLM"); ghi chú cache-only cố định ở khung tải lên cũng đã bỏ. Demo là video quay sẵn, **người trình bày nói bằng lời** rằng kết quả LLM lấy từ lượt chạy Kaggle. Giới hạn vẫn ghi ở `demo/README.md` và ở báo cáo này.

## 6. Quan sát lỗi từ demo

1. **Lỗi schema ở `p3`** (`p3@old/d9/k4|p3@new/d12/k4`, duy nhất trong 5 cặp). Qwen 7B sinh trường `reasoning` lặp vô tận ("L10.1 → MODIFIED_NUMBER, L10.2 → …" đến tận L10.90) cho tới khi chạm `max_tokens` 1024 (`completion_tokens = 1024`, `prompt_tokens = 3146`). JSON bị cắt giữa chuỗi nên lỗi `schema: <root>: Invalid JSON: EOF while parsing a string at line 2 column 2715`, và Change có `labels = []` kèm `error`. Đúng quy tắc dự án, lỗi **được đánh dấu chứ không bị ẩn**: giao diện hiện vạch đỏ, "Không có nhãn", cờ "Lỗi" và nguyên văn thông báo. Trên 219 lời gọi classify chỉ có lời gọi này chạm trần.
2. **Ký hiệu "(Lx → NHÃN)" do model tự bịa** trong `explanation` (ví dụ "L4.6 → MODIFIED_CONDITION", "L1.a → MODIFIED_CONDITION"; đã thu 152 mẫu). Chúng không có nghĩa với người đọc. Hiện **chỉ ẩn khi hiển thị**, `runs/` giữ nguyên.

Đề xuất cho Phase 8 (chưa làm; đổi prompt hay tham số sinh làm đổi khóa cache nên phải chạy lại trên Kaggle):
- Với lỗi lặp: đặt `repetition_penalty`, hoặc **thử lại một lần** khi JSON bị cắt (ghi cả hai lần vào `llm_calls`).
- Sửa prompt: yêu cầu `reasoning` ngắn gọn, cấm viết "Lx → NHÃN" trong `reasoning`/`explanation`, để bỏ bước ẩn ở giao diện.

## 7. Ảnh chụp demo


1. Màn hình tải lên: ![Màn hình tải lên](img/7-upload.png)
2. Màn hình xem, một thay đổi đang chọn, cả hai bản đều được tô sáng: ![Màn hình xem](img/7-viewer.png)
3. Thay đổi gián tiếp của p2 với liên kết `via_ref` nhảy tới điều khoản được dẫn chiếu: ![Thay đổi gián tiếp](img/7-indirect.png)

## 8. Module, input, output, lệnh chạy

| Module | Input | Output | Lệnh |
|---|---|---|---|
| `vireg/synth` (`transforms.py`, `generate.py`, `__main__.py`) | `data/parsed/<nguồn>/old.tree.json` (`DocTree`), `--seed`, `--n-per-kind`, `--max-xref`, `--level` | `data/parsed/synth-<nguồn>-*/{old,new}.tree.json`; `gold/synth-<nguồn>-*/pairs.jsonl` (`GoldPair`, `annotator=synth`) | `python -m vireg.synth --source p1 --side old --seed 2026 --n-per-kind 10 --max-xref 15 --level dieu` |
| `configs/synth_{b2,full}.yaml` | 12 cặp `synth-*`, gold `split: test` | `runs/synth_*/<cặp>/{pairs,changes,verified}.jsonl`, `metrics.json` | `python -m vireg run --config configs/synth_full.yaml --stage <stage>` (mục 3, **chưa chạy**) |
| `demo/bundle.py` | `runs/<cfg>/<cặp>/{verified,changes}.jsonl` (`Change`), hai `*.tree.json` | dict bundle (mục 4.1) | hàm `load_bundle`, `list_runs`, `build_bundle` |
| `demo/runner.py` | hai file tải lên, `configs/full.yaml`, `runs/full/<cặp>/pairs.jsonl`, `cache/llm/` | bundle `source=upload` kèm `steps`; mọi file trung gian nằm ở thư mục tạm | hàm `analyze_upload` |
| `demo/api.py` | `GET /api/runs`, `GET /api/runs/{config}/{doc_pair}`, `POST /api/analyze` (multipart `old`, `new`) | JSON bundle; mã lỗi ở mục 4.1 | `uvicorn demo.api:create_default_app --factory` |
| `demo/web` | bundle JSON qua `/api` | giao diện; `demo/web/dist` khi build | `npm run dev`, `npm run build`, `npx vitest run`, `npm run lint` |

Kiểm tra `architecture.md`: cây thư mục (mục "Cấu trúc thư mục") đã khớp tên thư mục và file `api.py`, `runner.py`, `bundle.py`, `web/`. Mục này chỉ bổ sung tên file của `vireg/synth` và thư mục con của `demo/web/src` (không đổi chỗ nào khác).

## 9. Việc còn dở và bước tiếp theo

1. **Chạy synth_b2 và synth_full trên Kaggle sau Task 8.2** (khóa prompt C2), rồi chấm bằng `--cache-only` và điền bảng mục 3 (người dùng tự chạy).
2. **Kiểm tay 41 dòng MODIFIED** của hai cặp basic (mục 2.8) trước khi báo số cuối cùng.
3. Sửa lỗi lặp của Qwen 7B và prompt (mục 6) khi làm Phase 8.
4. Góp ý nhỏ còn để lại từ các vòng review (trong `.superpowers/sdd/phase-7-synthetic-demo/progress.md`, không nằm trong git), tóm tắt:
   - Tập tổng hợp: `doc_pairs` trong config gắn với seed 2026 (chạy lại với seed khác sẽ để lại thư mục cũ); chỉ có 1 ca negation ở p1 và 0 ở p5.
   - API: file JSONL hỏng trong `runs/` trả 500; thông báo 409 lấy đường dẫn bằng cách tách chuỗi sau dấu ": " cuối; phần ghép cặp dùng lại `pairs.jsonl` nên luôn cần `out_full.zip`.
   - Giao diện: font tải từ Google Fonts khi chạy (offline rơi về font hệ thống); `?runs=0` vẫn vào chế độ `runs`; mỗi lần kéo khung đều render lại và ghi `localStorage`; chưa có test jsdom cho luồng sau khi tải lên; phím modifier (Alt+Left) bị chặn ở thanh chia; Resolver "dropped via_ref" / "no valid via_refs" vẫn hiện ở chi tiết kỹ thuật (không xuất hiện trong `runs/full`).
   - Offset trích dẫn là code point (Python) còn JS dùng UTF-16; harmless với tiếng Việt thuộc BMP.
5. Quyết định cuối: kết quả trên tập nhiễu là bản "synthetic", báo cáo riêng, không thay cho số liệu trên gold thật p1–p5.
