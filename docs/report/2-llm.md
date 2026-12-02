# Báo cáo Phase 2: Lớp LLM chung và spike Kaggle

> TV4 Phạm Tiến · nhánh `feat/llm-layer` · cập nhật 02/12/2026 (thêm lượt chạy lại 14B).
> Ghi chú: thư mục `docs/report/` đang nằm trong `.gitignore` của repo, nên file này chỉ có trên máy. Bản sao để đọc: `CS311/TV4_bao_cao_Phase2_hoan_thanh.md`.

## 1. Đã làm gì

| Task | Nội dung | Commit |
|---|---|---|
| 2.1 | `cache_key` (sha256 của backend, model, phiên bản, prompt, tham số) + `DiskCache` (mỗi bản ghi một file, ghi nháp rồi đổi tên) | `86ddb50` |
| 2.2 | `LLMClient.complete` / `complete_batch` / `write_log`, kiểm schema bằng pydantic, `CacheMissError` → CLI trả mã 3, `FakeBackend` | `babc514` |
| 2.3 | Backend `openai_compat` (Ollama/Groq/Gemini), chờ và thử lại khi gặp 429 | `f145544` |
| 2.4 | Backend `vllm` (nạp lười) + `make_backend` | `a0d464f` |
| 2.5 | Notebook vỏ mỏng (`kaggle_run`, `spike_kaggle`), `scripts/spike_prompts.py`, `scripts/count_tokens.py`, `configs/spike_*.yaml`; sửa theo kết quả rà code và kết quả spike | `559e087`, `ab20f91`, `f8d9a10` |

Kiểm tra: **68 test xanh**, `ruff check` sạch. Gộp thử với `feat/data-parse` (trong bản sao tạm): sạch, **121 test xanh**.

## 2. Giao diện (cho classify, B1, agent)

```python
client = make_client(cfg, paths, dp, opts)       # cache: cache/llm/, log: runs/<cfg>/<dp>/llm_calls.<stage>.jsonl
out, log = client.complete(messages, Schema)      # out = Schema | None (None khi sai khuôn, log.error = "schema: ...")
results = client.complete_batch([(messages, Schema), ...])   # 1 lần gọi backend cho mọi câu thiếu cache, đúng thứ tự
client.write_log()                                 # stage gọi MỘT lần sau khi gọi LLM xong (ghi đè log của stage)
```

- **Khóa cache** = sha256 của backend, model, model_version, messages, temperature, max_tokens, JSON schema của output, extra.
- **Cache lưu chuỗi thô**: việc kiểm schema chạy lại mỗi lần đọc, nên sửa cách đọc JSON không cần gọi lại model.
- **`--cache-only`**: thiếu khóa thì báo **đủ** danh sách khóa thiếu, không gọi backend, không ghi file; CLI trả mã 3. Đủ cache thì **không cần cài vLLM**.
- Temperature khác 0 thì từ chối ngay (NFR-02).

## 3. Quy trình Kaggle

1. Push nhánh (người dùng làm, khi trưởng nhóm đồng ý).
2. Kaggle: thêm secret `GITHUB_TOKEN` (chỉ đọc), bật GPU T4 x2 và Internet, chạy notebook.
3. Tải `out.zip` (gồm `cache/llm` và `runs/`), giải nén vào repo.
4. Trên máy: `python -m vireg run --config <cfg> --stage <...> --cache-only`.

## 4. Kết quả spike 27/11 (Kaggle, 2×T4, khoảng 34 phút GPU)

**Môi trường:** Python 3.13.16 · vLLM 0.34.0 · torch 2.14.0 · transformers 5.20.2 · pydantic 2.14.4.

- T4 không có FlashAttention 2, nên vLLM tự chuyển sang TRITON_ATTN.
- Code dùng nhánh `structured_outputs` (API mới).

| Đo | Kết quả |
|---|---|
| **Vân tay cache Kaggle so với máy** | `734b6f8a…` **khớp**, nên cache mang về dùng được |
| Qwen2.5-7B-AWQ (1×T4), 20 prompt JSON | **20/20 đúng khuôn**, khớp nhãn dự kiến 15/20 (câu tự viết, không phải gold), **215 token/giây**, model 5,29 GiB, nạp 37 giây; prompt trung bình 140 token, câu trả lời 53 token |
| Qwen2.5-14B-AWQ (1×T4), `max_model_len` 8192 | **Lỗi khởi động** (27/11): model 9,38 GiB, KV cache chỉ còn 1,3 GiB, trong khi 8192 token cần 1,5 GiB |
| Qwen2.5-14B-AWQ (1×T4), `max_model_len` 4096 + `enforce_eager` (chạy lại 02/12) | **20/20 đúng khuôn**, khớp nhãn dự kiến 15/20 (bằng 7B), **99,4 token/giây** (chậm hơn 7B khoảng 2,2 lần), tổng thời gian kể cả nạp model 228 giây; vân tay `734b6f8a…` vẫn khớp |
| Số token thật (tokenizer Qwen) | p1 21.341 · p2 19.260 · **p3 32.466** · p4 19.722 · p5 30.239; khoảng 3,5–3,7 ký tự mỗi token |
| B1 cỡ p1 trên 2×T4 (14B, TP=2) | Chạy được, prompt 21.400 token, **188 giây**; đếm Điều cũ/mới ra 18/22, thực tế **30**/22 |
| B1 cỡ p3 trên 2×T4 | Chạy được, prompt **32.525 token (sát trần 32.768)**, **415 giây**; ra 27/27, thực tế **22**/27 |
| Dung lượng cache | 22 bản ghi = 424 KB. Bản ghi B1 nặng vì lưu nguyên prompt; bản ghi prompt ngắn khoảng 2 KB |
| Revision Hugging Face | 7B `b25037543e9394b818fdfca67ab2a00ecc7dd641` · 14B `539535859b135b0244c91f3e59816150c8056698` (đã ghim vào config) |

## 5. Quyết định cổng

| Cổng | Đề xuất | Lý do |
|---|---|---|
| **D3** vLLM hay Ollama | **vLLM** | Cài được trên Kaggle T4, structured output cho 100% JSON đúng khuôn, chạy theo lô 215 token/giây. Ollama giữ làm dự phòng (chưa cần đo) |
| **D4** B1 chạy ở đâu | **14B trên 2×T4, `max_model_len` 32768**, kèm cảnh báo | Cả 5 cặp đều dưới 32,5 nghìn token nên vừa. Nhưng p3 chỉ còn vài trăm token cho câu trả lời, trong khi B1 phải liệt kê mọi thay đổi (có thể vài nghìn token). Cần **trưởng nhóm chọn**: (a) bật YaRN mở rộng ngữ cảnh trên 2×T4, (b) dùng 7B cho B1 (KV nhẹ hơn khoảng 3,4 lần), hoặc (c) chấp nhận B1 cắt câu trả lời ở p3/p5 và ghi rõ trong báo cáo |
| **D6** Cache để đâu | **Không đưa vào git**; chia sẻ qua `out.zip` / Kaggle dataset | Dung lượng nhỏ (dưới 1 MB cho spike), nhưng bản ghi B1 chứa nguyên văn bản; để trưởng nhóm chốt cùng `.gitignore` |
| D2 (gợi ý) 7B hay 14B | Chưa chốt | Cả hai đều 20/20 JSON và 15/20 trên câu tự viết; 7B nhanh hơn khoảng 2,2 lần. D2 chốt ở Task 4.7 trên cặp dev thật |

**Quan sát cho báo cáo cuối:** B1 đếm sai số Điều ở cả hai lần, sai đúng ở văn bản cũ (phần nằm giữa prompt dài). Đây là bằng chứng sớm cho *Lost in the Middle* và cho lý do dùng pipeline ghép cặp rồi phân loại.

## 6. Lỗi phát hiện khi chạy thật và đã sửa

1. Token dán vào Kaggle Secrets có ký tự xuống dòng ở cuối, làm URL clone hỏng. Đã thêm `.strip()` vào cả hai notebook (`f8d9a10`).
2. 14B 1×T4 thiếu KV cache. Đã hạ `max_model_len` xuống 4096 và bật `enforce_eager`; chạy lại 02/12 thành công.

## 7. Việc còn dở và bước tiếp theo

- Ba đề xuất sửa lõi đang chờ trưởng nhóm: lưu cache theo lô nhỏ; xử lý 429 chắc hơn; tách tham số phần cứng khỏi khóa cache (lưu ý `enforce_eager` vừa thêm cũng đang nằm trong khóa).
- Chờ trưởng nhóm chốt D4 (B1) và D6.
- Phase 4 (`feat/classify`): Task 4.2 `locate_quote` nên làm sớm vì agent của TV1 cần dùng.
