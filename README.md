<div align="center">

# ViReg-Diff

**Semantic change detection between two versions of the same Vietnamese regulation**

*Hybrid clause alignment · LLM change classification · agentic verification with cited evidence*

[![CI](https://github.com/tiendze/vireg-diff/actions/workflows/ci.yml/badge.svg)](https://github.com/tiendze/vireg-diff/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-3776AB)
![LLM](https://img.shields.io/badge/LLM-Qwen2.5%207B%2F14B%20%C2%B7%20vLLM-6f42c1)
![LLM cost](https://img.shields.io/badge/LLM%20cost-%240-2ea44f)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**English** · [Tiếng Việt](README.vi.md)

<img src="docs/report/img/7-viewer.png" alt="ViReg-Diff demo: old and new versions side by side, with a list of labelled changes, explanations and citations" width="900">

</div>

> Course project for **Programming Techniques in AI** (CS311, University of Information Technology, VNU-HCM), team of 4.
> Reading time: **30 seconds** → [TL;DR](#tldr) · **5 minutes** → [Results](#results) and [Pipeline](#pipeline) · **30 minutes** → [Documentation](#documentation).

## Contents

[TL;DR](#tldr) · [Example](#what-the-system-sees-a-real-example) · [Highlights](#highlights) · [Pipeline](#pipeline) · [Results](#results) · [Quick start](#quick-start) · [Data](#data-and-gold-labels) · [Why trust the numbers](#why-you-can-trust-these-numbers) · [Limitations](#limitations) · [Repository layout](#repository-layout) · [Team](#team) · [Documentation](#documentation) · [Citation](#citation)

## TL;DR

- **Task.** Given two versions of a regulation (DOCX/PDF, structured as Chapter › Article › Clause › Point), find every change and assign **one of 10 labels**:
  - `ADDED`, `DELETED`, `MOVED`, `REWORDED`, `UNCHANGED`
  - 5 kinds of `MODIFIED_*`: number, condition, scope, obligation, deadline

  Every change comes with an explanation and **verbatim citations**.
- **Approach.**
  1. Align clauses with hybrid retrieval: BM25 + embeddings + reranker + √IDF coverage.
  2. Classify each change with an LLM (few-shot + chain-of-thought).
  3. Verify with an agent that follows cross-references to catch **indirect changes**.
- **Test results (510 gold pairs):** classification macro-F1 goes from **0.26** (rule baseline) → **0.52** (Full) → **0.57** (Full Coverage IDF) → **0.63** (14B classifier).
- **$0 LLM cost.** Open Qwen2.5 models served with vLLM on Kaggle's free GPUs. Every call is cached, so results can be re-run without a GPU.

## What the system sees: a real example

Clause 4 of Article 28 in a university training regulation (pair `p2`: Decision 43/2007 → Consolidated Text 17) is **word-for-word identical** in the new version:

> *"Nếu kết quả học tập của sinh viên thỏa mãn những quy định tại **khoản 1 Điều 27** của Quy chế này […], thì sinh viên được cấp các bằng tốt nghiệp khác nhau […]."*
>
> *(If a student's results satisfy the requirements of **Clause 1, Article 27** of this Regulation […], the student is awarded separate degrees […].)*

A text diff sees nothing. But **Clause 1 of Article 27**, which it points to, changed the graduation requirements:
- Fixed credit counts are replaced by a reference to Article 2.
- A national defence and security education certificate is now required.
- Early or late graduation now requires a written application.

So the right to a degree in Article 28 changed too. The system catches this (from `runs/full_coverage_idf/p2/verified.jsonl`, abridged):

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

The explanation reads: *"indirect: Clause 1 of Article 27 changed its legal meaning, so the provision at d28/k4 changed indirectly."* Clause 1 of Article 27 itself is labelled `MODIFIED_CONDITION`. This pair is in the dev set, and its gold label is also `UNCHANGED` + indirect.

## Highlights

| | |
|---|---|
| **Aligns clauses even when the document is reshuffled** | Detects renumbered, split, merged, moved, added and repealed clauses. Compares five aligners (A0–A4) plus an improved √IDF coverage variant |
| **10 labels with a priority order** | Defined in the team's own [annotation guide](docs/annotation-guide.md), with rules for changes that carry several labels |
| **Citations checked by code, not trusted from the LLM** | The LLM returns a quote; code locates its exact `char_start/char_end` in the source text. Quotes that cannot be found are marked `-1` |
| **Indirect changes** | The Reference Resolver (the only agentic step) follows references such as "Clause x, Article y" and terms from the "Definitions" article |
| **Every component switchable by config** | `configs/*.yaml` gives fair ablations: B0, B1, B2, Full; A0–A4; C0–C2; oracle vs end-to-end |
| **Web demo** | Both versions side by side; clicking a change scrolls both panes to it; upload a new pair and re-run it from the cache |

## Pipeline

Stages talk to each other **only through JSONL files** with a shared schema ([`vireg/schemas.py`](vireg/schemas.py)); no stage calls another directly. This lets each stage be scored on its own: oracle (gold pairs) vs end-to-end (pairs produced by the aligner).

```mermaid
flowchart LR
    A[DOCX / PDF<br/>old, new] -->|parse| B[tree.json<br/>clause tree + refs]
    B -->|match<br/>A0–A4, √IDF coverage| C[pairs.jsonl]
    C -->|classify<br/>C0–C2 · LLM| D[changes.jsonl]
    D -->|verify<br/>Verifier + Resolver| E[verified.jsonl]
    E -->|evaluate<br/>+ gold| F[metrics.json]
```

| System | Alignment | Classification | Verification | Model |
|---|---|---|---|---|
| **B0** | A0 (by article/clause number) | C0 (rules) | off | none |
| **B1** | none | whole document in one prompt | off | 14B, 2×T4 |
| **B2** | A4 (RRF + reranker, threshold 0.96) | C2 (few-shot + CoT) | off | 7B |
| **Full** | A4 | C2 | Verifier + Reference Resolver | classify 7B, verify 14B |
| **Full Coverage IDF** | A4 + √IDF coverage | C2 | Verifier + Reference Resolver | classify 7B, verify 14B |

Models: Qwen2.5-7B/14B-Instruct-AWQ (vLLM 0.34.0, Kaggle T4) for the LLM steps; BGE-M3 embeddings and bge-reranker-v2-m3 for alignment. Every LLM call goes through `vireg/llm`, with a sha256 cache, temperature 0 and pinned model revisions.

## Results

The test set has **510 gold pairs** from 5 document pairs. Every configuration was **frozen first** (git tag `config-freeze`) and scored on test exactly once. Bad results are reported as they are, never tuned and re-run.

| System | Alignment F1 | **Classification macro-F1** | Coarse acc. | Change recall | Indirect (R / P) | Valid citations |
|---|---:|---:|---:|---:|---:|---:|
| B0 – rules | 0.377 | 0.258 | 0.353 | 0.308 | 0 / 0 | 1.000 |
| B1 – whole document, one prompt | — | 0.071 | 0.129 | 0.009 | 0 / 0 | 0.292 |
| B2 – A4 + C2 | 0.678 | 0.521 | 0.661 | 0.674 | 0 / 0 | 0.925 |
| Full – B2 + verification | 0.678 | 0.521 | 0.661 | 0.674 | 0.385 / 0.714 | 1.000 |
| Full Coverage IDF (7B) | **0.747** | 0.566 | 0.741 | 0.767 | 0.385 / 0.833 | 1.000 |
| Full Coverage IDF, 14B classifier ¹ | **0.747** | **0.629** | **0.761** | **0.769** | 0.538 / 0.778 | 1.000 |

¹ Supplementary run: same configuration, only the classifier model changed to 14B, frozen before running. It currently lives on the [`feat/classify`](https://github.com/tiendze/vireg-diff/tree/feat/classify) branch, pending merge into `main`. See the [report](https://github.com/tiendze/vireg-diff/blob/feat/classify/docs/report/classify-14b-supplement-results.md).

Three takeaways:
- **Alignment is the main bottleneck.** With gold pairs (oracle), C2 reaches 0.602; with its own alignment it drops to 0.521. Improving only the aligner (√IDF coverage) lifts macro-F1 to 0.566 without touching the LLM.
- **A larger model helps the semantic labels.** Moving the classifier to 14B raises REWORDED F1 from 0.34 to 0.65 and MODIFIED_CONDITION from 0.24 to 0.48.
- **Putting the whole document in one prompt (B1) does not work**, even with a 14B model and 16k output tokens.

<details>
<summary><b>Ablations: aligners A0–A4 and classifiers C0–C2</b></summary>

**Alignment (test F1, all):**

| A0 by number | A1 BM25 | A2 embeddings | A3 hybrid (RRF) | A4 hybrid + reranker | A4 coverage | A4 √IDF coverage |
|---:|---:|---:|---:|---:|---:|---:|
| 0.377 | 0.742 | 0.751 | 0.749 | 0.678 | 0.748 | 0.747 |

A4 was chosen because it was best on dev (0.697), but it is the weakest of A1–A4 on test. We report this as is; see [`tv-ghep-cap.md`](docs/report/final/tv-ghep-cap.md).

**Classification (test macro-F1, all):**

| | C0 rules | C1 zero-shot | C2 few-shot + CoT |
|---|---:|---:|---:|
| Oracle (gold pairs) | 0.451 | 0.546 | 0.602 |
| End-to-end (A4 pairs) | 0.429 | 0.495 | 0.521 |

Full tables (easy/hard subsets, token cost, latency): [`docs/report/tables.md`](docs/report/tables.md).

</details>

## Quick start

```bash
git clone https://github.com/tiendze/vireg-diff.git
cd vireg-diff
pip install -e ".[dev]"
nbstripout --install          # never commit notebook outputs
pytest -q && ruff check .     # check the environment
```

There are three levels, from light to heavy:

**Level 1: open the demo (no GPU, no LLM calls).** Needs `data.zip` (ask the team lead) and the LLM cache from the Kaggle notebook output. Data setup and Windows commands are in [`demo/README.md`](demo/README.md).

```bash
pip install -e ".[demo]"
cd demo/web && npm install && npm run build && cd ../..
uvicorn demo.api:create_default_app --factory
# open http://127.0.0.1:8000  (add ?runs to browse saved results)
```

**Level 2: re-score saved predictions (CPU, a few seconds).** The `runs/<config>/<pair>/*.jsonl` files are in git.

```bash
python -m vireg run --config configs/full_coverage_idf.yaml --stage evaluate
python -m vireg report --configs b0 b1 b2 full full_coverage_idf --out /tmp/tables.md
```

**Level 3: re-run the LLM.** No team member has a local GPU, so every LLM run happens on Kaggle (2×T4). The notebooks are thin shells that call the package.

<details>
<summary>Stage-by-stage and Kaggle commands</summary>

```bash
# stage by stage, for one config
python -m vireg run --config configs/full.yaml --stage match
python -m vireg run --config configs/full.yaml --stage classify
python -m vireg run --config configs/full.yaml --stage verify
python -m vireg run --config configs/full.yaml --stage evaluate

# replay entirely from the cache, no GPU; missing cache keys are reported as an error
python -m vireg run --config configs/full.yaml --stage classify --cache-only

# inside a Kaggle notebook: run several configs in one GPU session and push runs/ to an exp/* branch
python scripts/kaggle_phase4.py --data-branch data/kaggle-parsed --push-branch exp/<name> \
    --stages match classify verify --configs full_coverage_idf
```

The notebook reads a GitHub token from the Kaggle secret `GITHUB_TOKEN`; the secret name can be changed with the `VIREG_GH_SECRET` environment variable (on the `feat/classify` branch). The LLM cache (`cache/llm/`) is not in git; it is shared through `out.zip` in the Kaggle output.

</details>

## Data and gold labels

| Pair | Old version | New version | Format |
|---|---|---|---|
| p1 | Consolidated Text 17/VBHN-BGDĐT | Circular 08/2021/TT-BGDĐT | DOCX / DOCX |
| p2 | Decision 43/2007/QĐ-BGDĐT | Consolidated Text 17/VBHN-BGDĐT | DOCX / DOCX |
| p3 | Hanoi Pedagogical University 2, Decision 1542/2023 | same university, Decision 1548/2026 | PDF / DOCX |
| p4 | University of Science (ĐH KHTN), Decision 1227/2018 | same university, Decision 1175/2021 | PDF / PDF |
| p5 | University of Transport Technology, Decision 2284/2021 | same university, Decision 1710/2024 | DOCX / PDF |

All five are undergraduate training regulations; p1–p2 are national regulations from the Ministry of Education and Training.

- **560 gold pairs at clause level:** dev 50, test 510 (easy 99, hard 411). Labels are in [`gold/`](gold/).
- **How gold was built:** Claude pre-labelled, and humans reviewed against the [annotation guide](docs/annotation-guide.md). 30 rows were labelled independently by two people to measure agreement. Details and caveats in [`docs/report/1-data.md`](docs/report/1-data.md).
- **Synthetic noise set:** 12 pairs generated from p1 and p5 (312 gold rows) to test MODIFIED_NUMBER, MODIFIED_OBLIGATION and indirect changes in isolation.
- Source documents and parsed trees are **not in git**; ask the team lead for `data.zip`.

## Why you can trust these numbers

- **Every LLM call is cached:** key = sha256(backend + model + revision + prompt + parameters), temperature 0, pinned model revision. Tokens and latency are logged for every call.
- **Configs frozen before test** (tag `config-freeze`): no changes to model, thresholds, prompt or few-shot examples after the tag. Each config is scored on test exactly once.
- **No test leakage:** few-shot examples and all prompt tuning use dev only; the code raises `LeakError` if a few-shot example is not from dev.
- **No silent failures:** LLM output that breaks the schema is recorded as `error` and scored as `ERROR`, never dropped.
- **Evidence included:** `runs/` holds the predictions and `metrics.json` of every config; [`docs/report/rebuttal.md`](docs/report/rebuttal.md) answers 7 critical questions with data.

## Limitations

- **Gold test reliability has not been measured with blind labelling.** Labels were pre-filled by an LLM and reviewers saw them. Differences under about 0.01 F1 should not be read as meaningful.
- **Small dev set (50 pairs)**, so choosing by dev can overfit (the A4 case above).
- **Alignment is still the largest source of error:** about 100 `NO_MATCH` cases on test even with √IDF coverage.
- **Some labels have very few examples** (MODIFIED_NUMBER, MODIFIED_OBLIGATION), and there are only 13 positive indirect cases in the real test set.
- **vLLM is not deterministic across GPU sessions** even at temperature 0 (about ±0.03 macro-F1 on dev). The committed files and the saved cache are the reference.

Details (in Vietnamese): [`docs/report/final/tong-hop.md`](docs/report/final/tong-hop.md), sections 6–9.

## Repository layout

```
vireg/
├── schemas.py      # shared data contract (pydantic): Node, Pair, Change, …
├── parsing/        # DOCX/PDF → clause tree, cross-references, defined terms
├── synth/          # synthetic noise set
├── matching/       # A0–A4, √IDF coverage
├── llm/            # the single LLM entry point: cache, logging, schema checks
├── classify/       # C0–C2, B1, prompts, few-shot
├── agent/          # Verifier, Reference Resolver
├── eval/           # metrics, report tables
└── cli.py          # python -m vireg run / report
configs/            # one file per system / ablation (b0, b2, full, a0..a4, c0..c2, …)
gold/               # gold labels per document pair
runs/               # predictions + metrics per config
demo/               # FastAPI + React (Vite, Tailwind)
notebooks/          # Kaggle notebooks (thin shells)
scripts/            # Kaggle driver, token counting, cache key migration
docs/               # PRD, architecture, annotation guide, reports
```

## Team

| | Member | Responsibility | Report (Vietnamese) |
|---|---|---|---|
| TV1 | **Phan Tấn Tiến** (team lead) | Verification agent (Verifier, Reference Resolver), evaluation, demo | [`tv1-agent-danh-gia.md`](docs/report/final/tv1-agent-danh-gia.md) |
| TV2 | **Phan Công Thuận** | Data: document parsing, gold labels, synthetic set | [`tv-du-lieu.md`](docs/report/final/tv-du-lieu.md) |
| TV3 | **Nguyễn Xuân Tiến** | Clause alignment A0–A4, √IDF coverage | [`tv-ghep-cap.md`](docs/report/final/tv-ghep-cap.md) |
| TV4 | **Phạm Tiến** | LLM layer, classification C0–C2, B1 baseline, 14B experiments | [`tv-phan-loai.md`](docs/report/final/tv-phan-loai.md) |

## Documentation

Most documents are in Vietnamese.

| Document | Content |
|---|---|
| [`docs/PRD.md`](docs/PRD.md) | Functional / non-functional requirements, the 10 labels |
| [`docs/architecture.md`](docs/architecture.md) | Architecture, diagrams, schemas |
| [`docs/annotation-guide.md`](docs/annotation-guide.md) | Gold labelling guide |
| [`docs/report/final/tong-hop.md`](docs/report/final/tong-hop.md) | Final summary report |
| [`docs/report/tables.md`](docs/report/tables.md) | All test result tables |
| [`docs/report/config-freeze.md`](docs/report/config-freeze.md) | Configs frozen before the test run |
| [`docs/report/rebuttal.md`](docs/report/rebuttal.md) | 7 critical questions and the evidence |
| [`docs/references.md`](docs/references.md) | References |

## Acknowledgements

Built on open models and free compute: [Qwen2.5](https://github.com/QwenLM/Qwen2.5) (7B/14B-Instruct-AWQ), [vLLM](https://github.com/vllm-project/vllm), [BGE-M3 and bge-reranker-v2-m3](https://github.com/FlagOpen/FlagEmbedding), [rank-bm25](https://github.com/dorianbrown/rank_bm25), [pyvi](https://github.com/trungtv/pyvi), and free GPUs from [Kaggle](https://www.kaggle.com/). Thanks to the CS311 teaching staff at UIT.

## Citation

If you use ViReg-Diff or its data in your work, please cite:

```bibtex
@misc{vireg-diff-2026,
  title        = {ViReg-Diff: Semantic Change Detection between Versions of Vietnamese Regulatory Documents},
  author       = {Phan, T{\'a}n Ti{\'e}n and Phan, C{\^o}ng Thu{\^a}n and Nguy{\~e}n, Xu{\^a}n Ti{\'e}n and Ph{\d a}m, Ti{\'e}n},
  year         = {2026},
  howpublished = {\url{https://github.com/tiendze/vireg-diff}},
  note         = {Course project, CS311, University of Information Technology, VNU-HCM}
}
```

## License

Released under the [MIT](LICENSE) license.
