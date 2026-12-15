<div align="center">

# ViReg-Diff

**Phát hiện thay đổi ngữ nghĩa giữa hai phiên bản của cùng một văn bản quy định tiếng Việt**

*Semantic change detection between versions of Vietnamese regulatory documents: hybrid clause alignment, LLM change classification and agentic verification with cited evidence.*

[![CI](https://github.com/tiendze/vireg-diff/actions/workflows/ci.yml/badge.svg)](https://github.com/tiendze/vireg-diff/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-3776AB)
![LLM](https://img.shields.io/badge/LLM-Qwen2.5%207B%2F14B%20%C2%B7%20vLLM-6f42c1)
![Chi phí LLM](https://img.shields.io/badge/chi%20ph%C3%AD%20LLM-0%C4%91-2ea44f)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

[English](README.md) · **Tiếng Việt**

<img src="docs/report/img/7-viewer.png" alt="Demo ViReg-Diff: hai phiên bản đặt song song, danh sách thay đổi kèm nhãn, giải thích và trích dẫn" width="900">

</div>

> Đồ án môn **Các kỹ thuật lập trình trong AI** (CS311, UIT), nhóm 4 người.
> Đọc nhanh: **30 giây** → [Tóm tắt](#tóm-tắt) · **5 phút** → [Kết quả](#kết-quả) và [Pipeline](#pipeline) · **30 phút** → [Tài liệu](#tài-liệu).

## Mục lục

[Tóm tắt](#tóm-tắt) · [Ví dụ](#hệ-thống-thấy-gì-một-ví-dụ-thật) · [Điểm nổi bật](#điểm-nổi-bật) · [Pipeline](#pipeline) · [Kết quả](#kết-quả) · [Bắt đầu nhanh](#bắt-đầu-nhanh) · [Dữ liệu](#dữ-liệu-và-nhãn-gold) · [Độ tin cậy](#vì-sao-tin-được-các-con-số-này) · [Hạn chế](#hạn-chế) · [Cấu trúc repo](#cấu-trúc-repo) · [Nhóm](#nhóm-thực-hiện) · [Tài liệu](#tài-liệu) · [Trích dẫn](#trích-dẫn)

## Tóm tắt

- **Bài toán.** Cho hai phiên bản của một quy chế (DOCX/PDF, cấu trúc Chương › Điều › Khoản › Điểm), hệ thống tự tìm mọi thay đổi và gán **1 trong 10 nhãn**:
  - `ADDED`, `DELETED`, `MOVED`, `REWORDED`, `UNCHANGED`
  - 5 loại `MODIFIED_*`: số liệu, điều kiện, phạm vi, nghĩa vụ, thời hạn

  Mỗi thay đổi đi kèm lời giải thích và **trích dẫn nguyên văn**.
- **Cách làm.**
  1. Ghép điều khoản bằng tìm kiếm lai: BM25 + embedding + reranker + Coverage √IDF.
  2. LLM phân loại thay đổi (few-shot + CoT).
  3. Agent kiểm chứng và lần theo dẫn chiếu để bắt **thay đổi gián tiếp**.
- **Kết quả trên test (510 cặp gold):** macro-F1 phân loại tăng từ **0,26** (baseline luật) → **0,52** (Full) → **0,57** (Full Coverage IDF) → **0,63** (classify bằng 14B).
- **Chi phí LLM: 0 đồng.** Model mở Qwen2.5 chạy bằng vLLM trên GPU miễn phí của Kaggle. Mọi lời gọi được cache nên chạy lại không cần GPU.

## Hệ thống thấy gì: một ví dụ thật

Khoản 4 Điều 28 trong quy chế đào tạo (cặp `p2`: QĐ 43/2007 → VBHN 17) **giữ nguyên từng chữ** ở bản mới:

> *"Nếu kết quả học tập của sinh viên thỏa mãn những quy định tại **khoản 1 Điều 27** của Quy chế này đối với một số chương trình đào tạo […], thì sinh viên được cấp các bằng tốt nghiệp khác nhau […]."*

So chữ thì không có gì đổi. Nhưng **khoản 1 Điều 27** mà nó dẫn chiếu tới đã đổi điều kiện xét tốt nghiệp:
- Thay số tín chỉ cụ thể bằng dẫn chiếu sang Điều 2.
- Thêm yêu cầu giáo dục quốc phòng – an ninh.
- Thêm điều kiện nộp đơn khi tốt nghiệp sớm hoặc muộn.

Nghĩa là quyền được cấp bằng ở Điều 28 cũng đã đổi theo. Hệ thống bắt được ca này (trích từ `runs/full_coverage_idf/p2/verified.jsonl`, rút gọn):

```json
{
  "pair_id": "p2@old/d28/k4|p2@new/d28/k4",
  "labels": ["UNCHANGED"],
  "indirect": true,
  "via_refs": ["p2@old/d27/k1"],
  "explanation": "gián tiếp: Khoản 1 Điều 27 đã thay đổi nghĩa pháp lý, do đó quy định tại node d28/k4 cũng thay đổi gián tiếp.",
  "citations": [
    {"side": "old", "node_id": "p2@old/d28/k4", "quote": "Nếu kết quả học tập của sinh viên thỏa mãn …", "char_start": 32749, "char_end": 33010},
    {"side": "new", "node_id": "p2@new/d28/k4", "quote": "Nếu kết quả học tập của sinh viên thỏa mãn …", "char_start": 32123, "char_end": 32384}
  ],
  "verify_notes": ["resolver: steps=2, actions=get_change,finish"]
}
```

Còn chính khoản 1 Điều 27 được gán `MODIFIED_CONDITION`, kèm lời giải thích nêu các điều kiện mới. Ca này nằm trong tập dev, nhãn gold cũng là `UNCHANGED` + gián tiếp.

## Điểm nổi bật

| | |
|---|---|
| **Ghép điều khoản khi văn bản bị xáo trộn** | Nhận ra điều khoản bị đổi số, tách, gộp, di chuyển, thêm mới hoặc bãi bỏ. So sánh 5 phương án A0–A4 và bản cải tiến Coverage √IDF |
| **10 nhãn có thứ tự ưu tiên** | Theo hướng dẫn gán nhãn riêng của nhóm ([`docs/annotation-guide.md`](docs/annotation-guide.md)), có luật xử lý khi một thay đổi mang nhiều nhãn |
| **Trích dẫn được kiểm bằng code** | LLM trả câu trích; code tự tìm vị trí `char_start/char_end` trong văn bản gốc. Không tìm thấy thì ghi `-1`, không tin LLM |
| **Thay đổi gián tiếp** | Reference Resolver (phần agentic duy nhất) lần theo dẫn chiếu "khoản x Điều y" và thuật ngữ trong "Giải thích từ ngữ" |
| **Bật/tắt từng thành phần bằng config** | `configs/*.yaml` → so sánh ablation công bằng: B0, B1, B2, Full; A0–A4; C0–C2; oracle và e2e |
| **Demo web** | Hai bản đặt song song, bấm một thay đổi là cả hai tự cuộn tới; tải lên cặp văn bản mới để chạy lại từ cache |

## Pipeline

Các bước nối với nhau **chỉ qua file JSONL** theo schema chung ([`vireg/schemas.py`](vireg/schemas.py)), không gọi hàm trực tiếp giữa các bước. Nhờ vậy có thể chấm riêng từng bước: oracle (dùng cặp gold) so với e2e (dùng cặp tự ghép).

```mermaid
flowchart LR
    A[DOCX / PDF<br/>bản cũ, bản mới] -->|parse| B[tree.json<br/>cây điều khoản + refs]
    B -->|match<br/>A0–A4, Coverage √IDF| C[pairs.jsonl]
    C -->|classify<br/>C0–C2 · LLM| D[changes.jsonl]
    D -->|verify<br/>Verifier + Resolver| E[verified.jsonl]
    E -->|evaluate<br/>+ gold| F[metrics.json]
```

| Hệ thống | Ghép cặp | Phân loại | Kiểm chứng | Model |
|---|---|---|---|---|
| **B0** | A0 (theo số hiệu) | C0 (luật) | tắt | không dùng |
| **B1** | không | cả văn bản trong một prompt | tắt | 14B, 2×T4 |
| **B2** | A4 (RRF + reranker, ngưỡng 0,96) | C2 (few-shot + CoT) | tắt | 7B |
| **Full** | A4 | C2 | Verifier + Reference Resolver | classify 7B, verify 14B |
| **Full Coverage IDF** | A4 + Coverage √IDF | C2 | Verifier + Reference Resolver | classify 7B, verify 14B |

Model: Qwen2.5-7B/14B-Instruct-AWQ (vLLM 0.34.0, Kaggle T4) cho các bước LLM; BGE-M3 và bge-reranker-v2-m3 cho bước ghép cặp. Mọi lần gọi LLM đi qua `vireg/llm` với cache sha256, temperature 0 và phiên bản model ghim cố định.

## Kết quả

Tập test gồm **510 cặp gold** từ 5 cặp văn bản. Mỗi cấu hình được **khóa trước** (tag `config-freeze`) rồi chấm đúng một lần; kết quả xấu thì báo cáo nguyên như vậy, không chỉnh rồi chạy lại.

| Hệ thống | F1 ghép cặp | **Macro-F1 phân loại** | Coarse acc. | Recall phát hiện | Gián tiếp (R / P) | Trích dẫn hợp lệ |
|---|---:|---:|---:|---:|---:|---:|
| B0 – luật | 0,377 | 0,258 | 0,353 | 0,308 | 0 / 0 | 1,000 |
| B1 – cả văn bản một prompt | — | 0,071 | 0,129 | 0,009 | 0 / 0 | 0,292 |
| B2 – A4 + C2 | 0,678 | 0,521 | 0,661 | 0,674 | 0 / 0 | 0,925 |
| Full – B2 + kiểm chứng | 0,678 | 0,521 | 0,661 | 0,674 | 0,385 / 0,714 | 1,000 |
| Full Coverage IDF (7B) | **0,747** | 0,566 | 0,741 | 0,767 | 0,385 / 0,833 | 1,000 |
| Full Coverage IDF, classify 14B ¹ | **0,747** | **0,629** | **0,761** | **0,769** | 0,538 / 0,778 | 1,000 |

¹ Kết quả bổ sung: cùng cấu hình, chỉ đổi model classify sang 14B, config khóa trước khi chạy. Hiện nằm trên nhánh [`feat/classify`](https://github.com/tiendze/vireg-diff/tree/feat/classify), chờ gộp vào `main`. Xem [báo cáo](https://github.com/tiendze/vireg-diff/blob/feat/classify/docs/report/classify-14b-supplement-results.md).

Ba điều rút ra:
- **Ghép cặp là nút thắt lớn nhất.** Với cặp gold (oracle), C2 đạt 0,602; khi phải tự ghép thì còn 0,521. Cải tiến Coverage √IDF ở bước ghép kéo macro-F1 lên 0,566 mà không đổi gì ở LLM.
- **Model lớn hơn giúp các nhãn ngữ nghĩa.** Chuyển classify sang 14B tăng F1 của REWORDED từ 0,34 lên 0,65 và MODIFIED_CONDITION từ 0,24 lên 0,48.
- **Đưa cả văn bản vào một prompt (B1) không hiệu quả**, dù dùng model 14B và 16k token output.

<details>
<summary><b>Bảng ablation: ghép cặp A0–A4 và phân loại C0–C2</b></summary>

**Ghép cặp (F1 trên test, all):**

| A0 số hiệu | A1 BM25 | A2 embedding | A3 lai (RRF) | A4 lai + reranker | A4 Coverage | A4 Coverage √IDF |
|---:|---:|---:|---:|---:|---:|---:|
| 0,377 | 0,742 | 0,751 | 0,749 | 0,678 | 0,748 | 0,747 |

A4 được chọn vì tốt nhất trên dev (0,697) nhưng thấp nhất trong A1–A4 trên test. Nhóm báo cáo đúng như vậy, xem [`tv-ghep-cap.md`](docs/report/final/tv-ghep-cap.md).

**Phân loại (macro-F1 trên test, all):**

| | C0 luật | C1 zero-shot | C2 few-shot + CoT |
|---|---:|---:|---:|
| Oracle (cặp gold) | 0,451 | 0,546 | 0,602 |
| E2E (cặp do A4 ghép) | 0,429 | 0,495 | 0,521 |

Bảng đầy đủ (kể cả tập easy/hard, chi phí token, độ trễ): [`docs/report/tables.md`](docs/report/tables.md).

</details>

## Bắt đầu nhanh

```bash
git clone https://github.com/tiendze/vireg-diff.git
cd vireg-diff
pip install -e ".[dev]"
nbstripout --install          # không commit output notebook
pytest -q && ruff check .     # kiểm tra môi trường
```

Có 3 mức chạy, từ nhẹ đến nặng:

**Mức 1: xem demo (không cần GPU, không gọi LLM).** Cần `data.zip` (xin trưởng nhóm) và cache LLM từ Output của notebook Kaggle. Chi tiết lấy dữ liệu và lệnh cho Windows ở [`demo/README.md`](demo/README.md).

```bash
pip install -e ".[demo]"
cd demo/web && npm install && npm run build && cd ../..
uvicorn demo.api:create_default_app --factory
# mở http://127.0.0.1:8000  (thêm ?runs để duyệt kết quả đã lưu)
```

**Mức 2: chấm lại từ kết quả đã có (CPU, vài giây).** Các file `runs/<config>/<cặp>/*.jsonl` đã nằm trong git.

```bash
python -m vireg run --config configs/full_coverage_idf.yaml --stage evaluate
python -m vireg report --configs b0 b1 b2 full full_coverage_idf --out /tmp/tables.md
```

**Mức 3: chạy lại LLM.** Không ai trong nhóm có GPU, nên mọi lượt chạy LLM đều trên Kaggle (2×T4). Notebook chỉ là vỏ mỏng gọi package.

<details>
<summary>Lệnh chạy từng bước và trên Kaggle</summary>

```bash
# từng bước, theo một config
python -m vireg run --config configs/full.yaml --stage match
python -m vireg run --config configs/full.yaml --stage classify
python -m vireg run --config configs/full.yaml --stage verify
python -m vireg run --config configs/full.yaml --stage evaluate

# chạy lại hoàn toàn từ cache, không gọi GPU; thiếu khóa cache thì báo lỗi
python -m vireg run --config configs/full.yaml --stage classify --cache-only

# trong notebook Kaggle: chạy nhiều config trong một phiên GPU, đẩy runs/ lên một nhánh exp/*
python scripts/kaggle_phase4.py --data-branch data/kaggle-parsed --push-branch exp/<tên> \
    --stages match classify verify --configs full_coverage_idf
```

Notebook đọc GitHub token từ Kaggle secret `GITHUB_TOKEN`; có thể đổi tên secret qua biến môi trường `VIREG_GH_SECRET` (nhánh `feat/classify`). Cache LLM (`cache/llm/`) không nằm trong git, được chia sẻ qua `out.zip` trong Output của Kaggle.

</details>

## Dữ liệu và nhãn gold

| Cặp | Bản cũ | Bản mới | Định dạng |
|---|---|---|---|
| p1 | VBHN 17/VBHN-BGDĐT | TT 08/2021/TT-BGDĐT | DOCX / DOCX |
| p2 | QĐ 43/2007/QĐ-BGDĐT | VBHN 17/VBHN-BGDĐT | DOCX / DOCX |
| p3 | ĐHSP Hà Nội 2, QĐ 1542/2023 | ĐHSP Hà Nội 2, QĐ 1548/2026 | PDF / DOCX |
| p4 | ĐH KHTN, QĐ 1227/2018 | ĐH KHTN, QĐ 1175/2021 | PDF / PDF |
| p5 | ĐH Công nghệ GTVT, QĐ 2284/2021 | ĐH Công nghệ GTVT, QĐ 1710/2024 | DOCX / PDF |

- **560 cặp gold ở mức Khoản:** dev 50, test 510 (easy 99, hard 411). Nhãn nằm trong [`gold/`](gold/).
- **Cách tạo gold:** Claude gán nhãn trước, người duyệt lại theo [hướng dẫn gán nhãn](docs/annotation-guide.md); 30 dòng được gán thử độc lập để đo đồng thuận. Chi tiết và giới hạn ở [`docs/report/1-data.md`](docs/report/1-data.md).
- **Tập nhiễu tổng hợp:** 12 cặp sinh từ p1 và p5 (312 dòng gold) để kiểm riêng MODIFIED_NUMBER, MODIFIED_OBLIGATION và thay đổi gián tiếp.
- Văn bản gốc và cây đã parse **không nằm trong git**; xin `data.zip` từ trưởng nhóm.

## Vì sao tin được các con số này

- **Cache mọi lời gọi LLM:** khóa = sha256(backend + model + phiên bản + prompt + tham số), temperature 0, ghim phiên bản model. Có log token và độ trễ cho từng lần gọi.
- **Khóa cấu hình trước khi chạy test** (tag `config-freeze`): sau tag không đổi model, ngưỡng, prompt hay few-shot. Mỗi config chấm test đúng một lần.
- **Không rò rỉ test:** few-shot và mọi việc chỉnh prompt chỉ dùng dev; code báo `LeakError` nếu few-shot không thuộc dev.
- **Không giấu lỗi:** output LLM sai schema được ghi `error` và tính là `ERROR` khi chấm, không bị bỏ qua lặng lẽ.
- **Bằng chứng đi kèm:** `runs/` chứa dự đoán và `metrics.json` của từng config; [`docs/report/rebuttal.md`](docs/report/rebuttal.md) trả lời 7 câu phản biện bằng số liệu.

## Hạn chế

- **Độ tin cậy của gold test chưa được đo bằng gán mù.** Nhãn do LLM gán trước, người duyệt có thấy nhãn đó. Vì vậy chênh lệch nhỏ (dưới khoảng 0,01 F1) không nên coi là có ý nghĩa.
- **Dev nhỏ (50 cặp)**, nên chọn phương án theo dev có thể quá khớp (trường hợp A4 ở trên).
- **Ghép cặp vẫn là nguồn lỗi lớn nhất:** khoảng 100 ca `NO_MATCH` trên test ngay cả với Coverage √IDF.
- **Một số nhãn rất ít mẫu** (MODIFIED_NUMBER, MODIFIED_OBLIGATION) và chỉ có 13 ca gián tiếp dương trên test thật.
- **vLLM không tất định giữa các phiên GPU** dù temperature 0 (dao động khoảng ±0,03 macro-F1 trên dev). Bản chuẩn là file đã commit và cache đã lưu.

Chi tiết: [`docs/report/final/tong-hop.md`](docs/report/final/tong-hop.md) mục 6–9.

## Cấu trúc repo

```
vireg/
├── schemas.py      # hợp đồng dữ liệu chung (pydantic): Node, Pair, Change, …
├── parsing/        # DOCX/PDF → cây điều khoản, dẫn chiếu, thuật ngữ
├── synth/          # sinh tập nhiễu tổng hợp
├── matching/       # A0–A4, Coverage √IDF
├── llm/            # lớp gọi LLM duy nhất: cache, log, kiểm schema
├── classify/       # C0–C2, B1, prompt, few-shot
├── agent/          # Verifier, Reference Resolver
├── eval/           # metrics, bảng báo cáo
└── cli.py          # python -m vireg run / report
configs/            # mỗi file = một hệ thống/ablation (b0, b2, full, a0..a4, c0..c2, …)
gold/               # nhãn gold theo cặp văn bản
runs/               # dự đoán + metrics của từng config
demo/               # FastAPI + React (Vite, Tailwind)
notebooks/          # notebook Kaggle (vỏ mỏng)
scripts/            # driver Kaggle, đếm token, chuyển khóa cache
docs/               # PRD, kiến trúc, hướng dẫn gán nhãn, báo cáo
```

## Nhóm thực hiện

| | Thành viên | Phụ trách | Báo cáo |
|---|---|---|---|
| TV1 | **Phan Tấn Tiến** (trưởng nhóm) | Agent kiểm chứng (Verifier, Reference Resolver), đánh giá, demo | [`tv1-agent-danh-gia.md`](docs/report/final/tv1-agent-danh-gia.md) |
| TV2 | **Phan Công Thuận** | Dữ liệu: parse văn bản, nhãn gold, tập tổng hợp | [`tv-du-lieu.md`](docs/report/final/tv-du-lieu.md) |
| TV3 | **Nguyễn Xuân Tiến** | Ghép cặp A0–A4, Coverage √IDF | [`tv-ghep-cap.md`](docs/report/final/tv-ghep-cap.md) |
| TV4 | **Phạm Tiến** | Lớp LLM, phân loại C0–C2, baseline B1, thử nghiệm 14B | [`tv-phan-loai.md`](docs/report/final/tv-phan-loai.md) |

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [`docs/PRD.md`](docs/PRD.md) | Yêu cầu chức năng / phi chức năng, định nghĩa 10 nhãn |
| [`docs/architecture.md`](docs/architecture.md) | Kiến trúc, sơ đồ, schema |
| [`docs/annotation-guide.md`](docs/annotation-guide.md) | Hướng dẫn gán nhãn gold |
| [`docs/report/final/tong-hop.md`](docs/report/final/tong-hop.md) | Báo cáo tổng hợp |
| [`docs/report/tables.md`](docs/report/tables.md) | Toàn bộ bảng số liệu test |
| [`docs/report/config-freeze.md`](docs/report/config-freeze.md) | Cấu hình đã khóa trước khi chạy test |
| [`docs/report/rebuttal.md`](docs/report/rebuttal.md) | 7 câu phản biện và bằng chứng |
| [`docs/references.md`](docs/references.md) | Tài liệu tham khảo |

## Lời cảm ơn

Dự án dựng trên model mở và GPU miễn phí: [Qwen2.5](https://github.com/QwenLM/Qwen2.5) (7B/14B-Instruct-AWQ), [vLLM](https://github.com/vllm-project/vllm), [BGE-M3 và bge-reranker-v2-m3](https://github.com/FlagOpen/FlagEmbedding), [rank-bm25](https://github.com/dorianbrown/rank_bm25), [pyvi](https://github.com/trungtv/pyvi) và GPU miễn phí của [Kaggle](https://www.kaggle.com/). Cảm ơn thầy cô giảng dạy môn CS311 tại UIT.

## Trích dẫn

Nếu dùng ViReg-Diff hoặc dữ liệu của dự án, vui lòng trích dẫn:

```bibtex
@misc{vireg-diff-2026,
  title        = {ViReg-Diff: Semantic Change Detection between Versions of Vietnamese Regulatory Documents},
  author       = {Phan, T{\'a}n Ti{\'e}n and Phan, C{\^o}ng Thu{\^a}n and Nguy{\~e}n, Xu{\^a}n Ti{\'e}n and Ph{\d a}m, Ti{\'e}n},
  year         = {2026},
  howpublished = {\url{https://github.com/tiendze/vireg-diff}},
  note         = {Course project, CS311, University of Information Technology, VNU-HCM}
}
```

## Giấy phép

Phát hành theo giấy phép [MIT](LICENSE).
