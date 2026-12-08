# Kiến trúc hệ thống ViReg-Diff

Tài liệu này vẽ lại kiến trúc đã chốt trong [tài liệu thiết kế](superpowers/specs/2026-11-21-vireg-diff-design.md), nối với yêu cầu trong [PRD](PRD.md) và tài liệu nền trong [references.md](references.md). Nếu có chỗ khác nhau, tài liệu thiết kế là bản gốc.

**Đọc nhanh:**
- Mục 1: toàn cảnh, ai cũng nên xem.
- Mục 2–3: bản đồ module và hợp đồng dữ liệu, cả nhóm chốt ở ngày 1.
- Mục 4–7: từng thành phần, người phụ trách đọc phần của mình.
- Mục 8: cách chạy giữa máy cá nhân và Kaggle.

**Ký hiệu màu dùng chung trong các sơ đồ:**

| Màu | Ý nghĩa |
|---|---|
| 🟦 Xanh dương | Bước xử lý (stage) |
| ⬜ Xám | File dữ liệu trung gian |
| 🟩 Xanh lá | Thành phần dùng LLM |
| 🟨 Vàng | Thành phần agentic |
| 🟪 Tím | Dữ liệu do người gán (gold) |

---

## 1. Toàn cảnh pipeline

Hệ thống gồm 5 bước. **Các bước không gọi nhau trực tiếp:** mỗi bước đọc file JSONL của bước trước và ghi file JSONL cho bước sau, theo schema chung trong `vireg/schemas.py`.

```mermaid
flowchart LR
    IN(["Bản cũ + bản mới<br/>DOCX · HTML · PDF có text"])

    P["① parse<br/>chuẩn hóa · dựng cây<br/>trích tham chiếu"]
    T[("tree.json<br/>old · new")]
    M["② match<br/>ghép điều khoản<br/>A0–A4"]
    PR[("pairs.jsonl")]
    C["③ classify<br/>phân loại + giải thích<br/>C0–C2"]
    CH[("changes.jsonl")]
    V["④ verify<br/>Verifier +<br/>Reference Resolver"]
    VE[("verified.jsonl")]
    E["⑤ evaluate<br/>chỉ số · bảng"]
    ME[("metrics.json")]

    G[("gold/<br/>nhãn người gán")]
    D["Demo web<br/>React + FastAPI"]

    IN --> P --> T --> M --> PR --> C --> CH --> V --> VE --> E --> ME
    T --> V
    G -. "chế độ oracle:<br/>thay pairs.jsonl" .-> C
    G --> E
    T --> D
    VE --> D
    D -. "tải lên: chạy lại ① ③ ④<br/>cache-only, dùng lại pairs.jsonl" .-> P

    classDef stage fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef file fill:#f3f4f6,stroke:#6b7280,color:#111827
    classDef llm fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef agent fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef gold fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    class P,M,E,D stage
    class T,PR,CH,VE,ME file
    class C llm
    class V agent
    class G gold
```

| Bước | Làm gì | Dùng LLM? | Chạy ở đâu | Yêu cầu PRD |
|---|---|---|---|---|
| ① parse | Chuẩn hóa NFC, bỏ header/footer, dựng cây Chương → Điều → Khoản → Điểm, trích `refs` | Không | Máy cá nhân | FR-01–FR-05 |
| ② match | Sinh ứng viên, xếp lại, quyết định có cặp hay không | Không | Máy cá nhân (bge-m3 có thể cần Kaggle/Colab nếu chậm) | FR-10–FR-12 |
| ③ classify | Gán nhãn, giải thích, trích dẫn | Có (trừ C0) | Kaggle | FR-13–FR-17 |
| ④ verify | Kiểm bằng chứng, truy tham chiếu chéo | Có, agentic | Kaggle | FR-18–FR-20 |
| ⑤ evaluate | Tính chỉ số trên tập test, tách dễ/khó | Không | Máy cá nhân | FR-21–FR-25 |

**Hai nguyên tắc từ tài liệu đề tài:**
1. Ghép cặp và phân loại là **workflow cố định**. Chỉ bước ④ là **agentic** ("dùng mức ít động nhất đủ giải bài toán").
2. **Mọi thành phần bật/tắt được bằng file cấu hình**, để chạy baseline và ablation mà không sửa code.

---

## 2. Bản đồ module và người phụ trách

```mermaid
flowchart LR
    S{{"schemas.py<br/>cả nhóm chốt ngày 1"}}

    subgraph DL["TV-Dữ liệu"]
        direction TB
        mParse["parsing/"]
        mSynth["synth/<br/>tập nhiễu"]
        mDemo["demo/<br/>React + FastAPI"]
    end

    subgraph GC["TV-Ghép cặp"]
        mMatch["matching/<br/>A0–A4"]
    end

    subgraph PL["TV-Phân loại"]
        direction TB
        mLLM["llm/<br/>lớp LLM chung"]
        mCls["classify/<br/>C0–C2 · B1"]
    end

    subgraph LEAD["Trưởng nhóm"]
        direction TB
        mAgent["agent/<br/>Verifier · Resolver"]
        mEval["eval/<br/>chỉ số · runner · B0"]
    end

    mParse --> mMatch --> mCls --> mAgent --> mEval
    mLLM --> mCls
    mLLM --> mAgent
    mSynth --> mEval
    mParse --> mDemo
    mLLM -. "cache-only" .-> mDemo
    S -.-> mParse & mMatch & mCls & mAgent & mEval

    classDef shared fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class S shared
    style DL fill:#eff6ff,stroke:#3b82f6,color:#1e3a8a
    style GC fill:#f0fdf4,stroke:#22c55e,color:#14532d
    style PL fill:#fefce8,stroke:#eab308,color:#713f12
    style LEAD fill:#faf5ff,stroke:#a855f7,color:#581c87
```

**Cấu trúc thư mục** (đề xuất trong tài liệu thiết kế, mục 5.2):

```text
vireg/
  schemas.py        ← cả nhóm, chốt ngày 1
  parsing/          ← TV-Dữ liệu
  synth/            ← TV-Dữ liệu (tuần 3): transforms.py, generate.py, __main__.py
  matching/         ← TV-Ghép cặp
  llm/              ← TV-Phân loại
  classify/         ← TV-Phân loại
  agent/            ← Trưởng nhóm
  eval/             ← Trưởng nhóm
  cli.py            ← python -m vireg run --config configs/full.yaml --stage classify
demo/               ← TV-Dữ liệu (api.py, runner.py, bundle.py, web/ React + Vite; web/src: components/, utils/, api.ts)
configs/            ← b0, b1, b2, full, a0..a4, c0..c2 (.yaml)
data/raw/  data/parsed/
gold/               ← nhãn gold + nhãn riêng từng người gán
runs/               ← output theo cấu hình
cache/              ← cache LLM
notebooks/kaggle_run.ipynb   ← vỏ mỏng để chạy trên Kaggle
docs/
```

---

## 3. Hợp đồng dữ liệu

Đây là phần **duy nhất mọi người phải thống nhất trước khi code**. Đổi schema giữa chừng sẽ ảnh hưởng cả nhóm.

```mermaid
classDiagram
    direction LR

    class Node {
        +str id
        +str doc_pair
        +str side
        +str level
        +str number
        +str title
        +str text
        +str parent_id
        +Span span
        +list refs
    }

    class Span {
        +int char_start
        +int char_end
    }

    class Pair {
        +str pair_id
        +list old_ids
        +list new_ids
        +float score
        +str method
        +list candidates
    }

    class Change {
        +str pair_id
        +list labels
        +str explanation
        +list citations
        +bool indirect
        +list via_refs
        +list llm_calls
    }

    class Citation {
        +str side
        +str node_id
        +str quote
        +int char_start
        +int char_end
    }

    class GoldPair {
        +str difficulty
        +bool has_crossref
        +str annotator
        +str evidence
        +str split
    }

    class LLMCallLog {
        +str cache_key
        +str backend
        +str model
        +int prompt_tokens
        +int completion_tokens
        +int latency_ms
        +bool cached
    }

    Node *-- Span
    Node --> Node : parent_id / refs
    Pair --> Node : old_ids / new_ids
    Change --> Pair : pair_id
    Change *-- Citation
    Citation --> Node : node_id
    Change --> LLMCallLog : llm_calls
    Pair <|-- GoldPair
    Change <|-- GoldPair
```

**Giá trị cho phép:**

| Trường | Giá trị |
|---|---|
| `Node.side`, `Citation.side` | `old`, `new` |
| `Node.level` | `chuong`, `dieu`, `khoan`, `diem` |
| `Node.id` | ổn định, ví dụ `qd43@old/d14/k2` |
| `Pair.old_ids` / `new_ids` | rỗng một bên = ADDED/DELETED; nhiều phần tử = tách/gộp |
| `Change.labels` | 10 nhãn ở PRD mục 6 (dạng list để hỗ trợ multi-label nếu hướng dẫn gán nhãn chọn) |
| `Change.indirect` | `true` khi điều giữ nguyên chữ nhưng điều nó dẫn chiếu đã đổi nghĩa; khi đó nhãn chính là `UNCHANGED` |
| `GoldPair.difficulty` | `easy` (cùng số Điều), `hard` (đổi số, tách, gộp, di chuyển) |
| `GoldPair.split` | `dev`, `test` (chia theo cặp điều khoản, phân tầng theo văn bản và độ khó) |

`GoldPair.split` là trường mình thêm để cụ thể hóa cách chia dev/test ở mục 6.3 của tài liệu thiết kế. Nhóm có thể lưu thành file riêng thay vì một trường nếu muốn.

**File trung gian: ai ghi, ai đọc:**

| File | Ghi bởi | Đọc bởi | Kiểu bản ghi |
|---|---|---|---|
| `data/parsed/<doc_pair>/{old,new}.tree.json` | parse | match, classify, verify, B1, demo | `Node` |
| `runs/<config>/<doc_pair>/pairs.jsonl` | match | classify, evaluate, demo (bản tải lên dùng lại) | `Pair` |
| `gold/<doc_pair>/pairs.jsonl` | người gán | classify (oracle), evaluate | `GoldPair` |
| `runs/<config>/<doc_pair>/changes.jsonl` | classify, B1 | verify, evaluate, demo (khi không có verified) | `Change` |
| `runs/<config>/<doc_pair>/verified.jsonl` | verify | evaluate, demo | `Change` |
| `runs/<config>/metrics.json` | evaluate | báo cáo | bảng chỉ số |
| `cache/` | lớp LLM | lớp LLM (kể cả khi demo chạy cache-only) | phản hồi + `LLMCallLog` |

---

## 4. Ghép điều khoản (A0–A4)

Người phụ trách: **TV-Ghép cặp**. Tài liệu nền: M1 (BM25), M2 (BGE-M3), M3 (RRF), M4 (reranker) trong [references.md](references.md).

```mermaid
flowchart LR
    Q["Đơn vị bản cũ"] --> F["Lọc metadata<br/>chỉ đơn vị so sánh · toàn văn bản<br/>(không lọc chương)"]

    F --> BM["A1 · BM25<br/>tách từ underthesea / pyvi"]
    F --> DE["A2 · dense<br/>bge-m3"]
    BM --> RRF["A3 · gộp RRF"]
    DE --> RRF
    RRF --> RR["A4 · reranker<br/>bge-reranker-v2-m3"]
    RR --> TH{"điểm ≥ ngưỡng?"}
    TH -- "có" --> PAIR["Pair<br/>1-1 · tách · gộp"]
    TH -- "không" --> DEL["Không có cặp<br/>→ DELETED"]

    A0["A0 · ghép theo số Điều<br/>(baseline)"] -.-> PAIR
    NEW["Node bản mới<br/>không ai ghép tới"] --> ADD["→ ADDED"]

    classDef base fill:#f3f4f6,stroke:#6b7280,color:#111827
    classDef step fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef out fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A0 base
    class F,BM,DE,RRF,RR step
    class PAIR,DEL,ADD out
```

| Mã | Gồm | Câu phản biện nó trả lời |
|---|---|---|
| A0 | Ghép theo số Điều | Mốc so sánh cho "sao cần retrieval?" |
| A1 | Chỉ BM25 | |
| A2 | Chỉ dense | |
| A3 | A1 + A2 + RRF (+ lọc metadata) | A0 so với A3/A4 trên tập khó |
| A4 | A3 + reranker + ngưỡng "không có cặp" | |

- Đơn vị so sánh và phạm vi tìm ứng viên: theo mục 5.7 của bản thiết kế. Nếu ghép mức Khoản, đơn vị là Khoản, Điều không chia Khoản thì lấy cả Điều. Hai loại đơn vị ghép được với nhau. Khoản được kèm tiêu đề Điều cha làm ngữ cảnh.
- Output luôn lưu **top-k ứng viên kèm điểm** để tính Recall@1/3/5 và MRR.
- Ngưỡng, k của RRF, top-k: chỉnh trên dev (Để builder).

---

## 5. Lớp LLM chung

Người phụ trách: **TV-Phân loại**. Mọi chỗ gọi LLM (classify, B1, agent) **bắt buộc** đi qua lớp này. Không ai gọi thẳng vLLM hay Gemini.

```mermaid
flowchart LR
    CALL["classify · B1 · agent"] --> API["LLMClient<br/>complete() · complete_batch()"]
    API --> K{"cache có<br/>khóa sha256?"}
    K -- "có" --> HIT["trả kết quả<br/>cached = true"]
    K -- "không" --> BK{"backend<br/>theo config"}

    BK --> VL["vLLM offline<br/>Kaggle T4 · chính"]
    BK --> OL["Ollama<br/>dự phòng"]
    BK --> GM["Gemini / Groq<br/>free tier · phụ"]

    VL --> VAL{"JSON đúng<br/>schema?"}
    OL --> VAL
    GM --> VAL
    VAL -- "đúng" --> SAVE["ghi cache<br/>+ LLMCallLog"]
    VAL -- "sai" --> ERR["ghi log lỗi<br/>đánh dấu bản ghi"]
    SAVE --> OUT["trả kết quả"]

    classDef llm fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef cache fill:#f3f4f6,stroke:#6b7280,color:#111827
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class VL,OL,GM llm
    class K,HIT,SAVE cache
    class ERR bad
```

**Giao diện** (theo tài liệu thiết kế mục 5.4):

```python
complete(messages, json_schema, model, temperature=0) -> (parsed_json, LLMCallLog)
complete_batch(requests: list) -> list[(parsed_json, LLMCallLog)]
```

**Quy tắc:**
- Khóa cache = sha256(backend + model + phiên bản model + prompt + tham số).
- Temperature 0, cố định phiên bản model (NFR-02).
- Output sai schema **không được bỏ qua lặng lẽ** (FR-15).
- Bước classify không gọi LLM cho cặp có `difflib` ratio = 1 (gán thẳng UNCHANGED), nhưng các node đó **vẫn được chuyển sang Reference Resolver** nếu có `refs` (FR-16).
- Giữ phần đầu prompt cố định để tận dụng prefix cache (context engineering).

---

## 6. Phân loại (C0–C2) và baseline B1

Người phụ trách: **TV-Phân loại**. Tài liệu nền: L1 (Lost in the Middle), L2 (CoT), L3 (few-shot).

```mermaid
flowchart TB
    subgraph PIPE["Pipeline: từng cặp một"]
        direction LR
        p1[("pairs.jsonl<br/>hoặc gold (oracle)")] --> same{"difflib<br/>ratio = 1?"}
        same -- "có" --> unch["UNCHANGED<br/>không gọi LLM"]
        same -- "không" --> prompt["Prompt C1 / C2<br/>chỉ cặp điều khoản<br/>+ điều được dẫn chiếu"]
        prompt --> llm1["LLMClient"]
        llm1 --> ch1[("changes.jsonl")]
        unch --> ch1
    end

    subgraph B1G["B1: đưa hết cho LLM"]
        direction LR
        t2[("tree.json old + new<br/>kèm id node")] --> big["Một prompt<br/>cả hai văn bản"]
        big --> llm2["LLMClient<br/>cùng model"]
        llm2 --> ch2[("changes.jsonl<br/>cùng schema")]
    end

    classDef llm fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef file fill:#f3f4f6,stroke:#6b7280,color:#111827
    class llm1,llm2 llm
    class p1,ch1,t2,ch2 file
```

| Mã | Cách làm |
|---|---|
| C0 | Heuristic của B0 (difflib + regex con số, "phải / được / có thể / không được") |
| C1 | LLM zero-shot |
| C2 | LLM few-shot + CoT, mỗi lớp một ví dụ **lấy từ dev**, có ca REWORDED |
| B1 | Cả hai văn bản trong một prompt, kèm id node để đối chiếu gold |

**Nếu B1 không vừa bộ nhớ:** chạy 2×T4 (tensor parallel). Nếu vẫn không đủ, so B1 với Full bằng Qwen 7B, các bảng còn lại vẫn dùng 14B.

---

## 7. Agent kiểm chứng (bước ④)

Người phụ trách: **Trưởng nhóm**. Tài liệu nền: G1 (ReAct), G2 (CRAG), G3 (Adaptive-RAG), G4 (Self-RAG), G5 (Reflexion); nên đọc thêm V5, M7.

```mermaid
flowchart TB
    IN[("changes.jsonl")] --> VER

    subgraph VER["Verifier"]
        direction LR
        c1["Từng nhận định<br/>trong Change"] --> q{"quote có nguyên văn<br/>trong span gốc?"}
        q -- "có" --> keep["giữ"]
        q -- "không" --> fix["LLM sửa<br/>hoặc loại nhận định"]
    end

    VER --> RES

    subgraph RES["Reference Resolver · vòng lặp ReAct"]
        direction LR
        n["Node có refs<br/>hoặc dùng thuật ngữ<br/>trong Giải thích từ ngữ"] --> th["Suy nghĩ:<br/>cần xem điều nào?"]
        th --> act["Hành động:<br/>tra node · tra thay đổi"]
        act --> obs["Quan sát"]
        obs --> dec{"đủ bằng chứng<br/>hoặc hết số bước?"}
        dec -- "chưa" --> th
        dec -- "rồi" --> res["indirect · via_refs<br/>+ trích dẫn"]
    end

    RES --> OUT[("verified.jsonl")]

    classDef file fill:#f3f4f6,stroke:#6b7280,color:#111827
    classDef agent fill:#fef3c7,stroke:#d97706,color:#78350f
    class IN,OUT file
    class th,act,obs,dec,fix agent
```

**Ví dụ Reference Resolver cần bắt:**

> Điều 20 (không đổi chữ): "Sinh viên bị cảnh báo theo quy định tại **khoản 2 Điều 5**…"
> Điều 5 khoản 2 (bản mới): ngưỡng cảnh báo đổi từ X sang Y.
> → Điều 20: nhãn `UNCHANGED`, `indirect = true`, `via_refs = [Điều 5 khoản 2]`.

Đây là ví dụ minh họa, không trích từ văn bản thật.

- Hai thành phần **bật/tắt riêng** trong cấu hình. Tắt cả hai thì ra đúng **B2**.
- Số bước tối đa và danh sách công cụ ("tra node", "tra thay đổi"…) là việc của builder; tên công cụ trong sơ đồ chỉ để minh họa.
- Toàn bộ vòng lặp agent chạy trên Kaggle, vì mỗi bước phụ thuộc vào output LLM của bước trước.

---

## 8. Chạy giữa máy cá nhân và Kaggle

Không ai có GPU chạy được 7B/14B ở máy cá nhân (NFR-06). Vì vậy **chỉ các bước cần LLM chạy trên Kaggle**, còn lại chạy trên CPU.

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Thành viên<br/>(máy cá nhân, CPU)
    participant GH as GitHub repo
    participant KG as Kaggle notebook<br/>(GPU T4)

    Dev->>Dev: parse · match · viết prompt (CPU)
    Dev->>GH: push code + input JSONL
    KG->>GH: clone repo
    KG->>KG: vLLM chạy classify / verify theo lô
    KG-->>Dev: tải cache/ về
    Dev->>Dev: chạy lại pipeline, mọi lần gọi LLM trúng cache
    Dev->>Dev: evaluate → metrics.json
    Dev->>GH: mở PR: code + bảng số liệu của mình
```

- Bước classify chạy theo lô được. **Agent thì không**: phải chạy cả vòng lặp trên Kaggle, sau đó cache vẫn cho phép chạy lại trên máy cá nhân.
- Cache lưu trong repo hay thành Kaggle dataset: chốt sau khi đo dung lượng ở tuần 1.
- Mỗi người dùng tài khoản Kaggle riêng để chia quota GPU.

---

## 9. Cấu hình: baseline và ablation

Mỗi cấu hình là một file trong `configs/`. Bảng dưới cho biết mỗi cấu hình bật bước nào.

| Cấu hình | match | classify | Verifier | Resolver | Đầu vào classify |
|---|---|---|---|---|---|
| **B0** | A0 | C0 | tắt | tắt | pairs |
| **B1** | không dùng | một prompt cả hai văn bản | tắt | tắt | tree.json |
| **B2** | A4 | C2 | tắt | tắt | pairs |
| **Full** | A4 | C2 | bật | bật | pairs |
| **A0–A4** | A0…A4 | không chạy | | | chỉ đo bước ghép |
| **C0–C2 (oracle)** | không dùng | C0…C2 | tắt | tắt | gold |
| **C0–C2 (end-to-end)** | A4 | C0…C2 | tắt | tắt | pairs |

Bảng này lấy A4 và C2 làm cấu hình tốt nhất cho Full và B2. Nếu kết quả trên dev cho thấy cấu hình khác tốt hơn thì Full dùng cấu hình đó.

**Ví dụ file cấu hình** (minh họa, định dạng chi tiết là việc của builder):

```yaml
name: full
doc_pairs: [p1, p2, p3]
split: test
match:    { method: a4, top_k: 5 }
classify: { method: c2, oracle: false }
verify:   { verifier: true, resolver: true }
llm:      { backend: vllm, model: "<Qwen AWQ, chốt tuần 1>", temperature: 0 }
```

Lệnh chạy: `python -m vireg run --config configs/full.yaml --stage classify`

---

## 10. Đánh giá

Người phụ trách: **Trưởng nhóm** viết thư viện chỉ số. **Mỗi người tự chạy bảng của mình.**

```mermaid
flowchart LR
    R[("runs/config/*.jsonl")] --> F{"lọc dòng<br/>split = test"}
    G[("gold/")] --> F
    F --> S1["Ghép cặp<br/>Recall@k · MRR · P/R/F1"]
    F --> S2["Phát hiện thay đổi<br/>Recall ưu tiên · Precision"]
    F --> S3["Phân loại<br/>Macro-F1 · F1 từng lớp<br/>confusion matrix"]
    F --> S4["Gián tiếp<br/>Recall · Precision của indirect"]
    F --> S5["Trích dẫn<br/>tỷ lệ quote nguyên văn"]
    LOG[("LLMCallLog")] --> S6["Vận hành<br/>token · latency · số lần gọi"]
    S1 & S2 & S3 & S4 & S5 & S6 --> OUT[("metrics.json<br/>tách dễ / khó")]

    classDef file fill:#f3f4f6,stroke:#6b7280,color:#111827
    classDef gold fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef metric fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    class R,LOG,OUT file
    class G gold
    class S1,S2,S3,S4,S5,S6 metric
```

- Các bước chạy trên toàn văn bản (ghép cặp, end-to-end, B1, Resolver) vẫn chạy hết, nhưng **chỉ chấm điểm trên các dòng gold thuộc test**.
- Tập nhiễu tổng hợp chấm riêng, không trộn với tập thật.
- Lời giải thích: người kiểm khoảng 30 mẫu (không tự động).

---

## 11. Thành phần và tài liệu tham khảo

| Thành phần | Kỹ thuật (buổi học) | Tài liệu nền |
|---|---|---|
| parse | Structural chunking (RAG: chunking nâng cao) | M6 ⚠️ |
| match | Hybrid retrieval, metadata filtering, reranking | M1, M2, M3, M4, V2 |
| classify | Zero-shot, few-shot, CoT, structured output | L1, L2, L3, L4 |
| verify | ReAct, Reflection, Agentic RAG | G1–G5, V5 ⚠️, M7 ⚠️ |
| lớp LLM | Context engineering (prefix stability), vLLM, AWQ | L1, I1, I2, I3 |
| evaluate | Evaluation, Cohen's kappa | E1, E2 |
| so sánh với công trình khác | | R1 (RegTrack), R2 (LegDiff) |

---

## 12. Quyết định kiến trúc còn chờ (chốt cuối tuần 1)

| Quyết định | Phụ thuộc vào | Ảnh hưởng tới |
|---|---|---|
| Qwen 7B hay 14B làm model chính | Kết quả thử 30 cặp | Lớp LLM, mọi bảng C và Full |
| vLLM hay Ollama | Spike trên Kaggle T4 | Backend của lớp LLM |
| B1 chạy 1×T4, 2×T4 hay chuyển sang 7B | Số token của cặp 1, spike 2×T4 | Phép so sánh B1–Full |
| Ghép mức Điều hay Khoản | Đếm số cặp điều khoản thực có | Đơn vị so sánh (chỉ Điều, hay Khoản + Điều không chia Khoản), kích thước tập gold |
| Multi-label MODIFIED | Hướng dẫn gán nhãn | `Change.labels`, cách tính Macro-F1 |
| Cache lưu ở đâu | Dung lượng cache | Cách chia sẻ kết quả trong nhóm |
