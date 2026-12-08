# Web demo ViReg-Diff

Xem kết quả đã chạy của pipeline: hai bản văn bản đặt song song, danh sách thay đổi kèm nhãn, giải thích và trích dẫn;
bấm một thay đổi thì cả hai bản tự cuộn tới đoạn tương ứng. Có thể tải lên một cặp văn bản để chạy lại ở chế độ
cache-only (FR-26, FR-27, FR-28). Không cần GPU và không gọi LLM khi trình bày.

Ứng dụng mở ở **màn hình tải lên**: chọn bản cũ và bản mới rồi bấm "Phân tích"; kết quả hiện ra kèm các bước pipeline.
Không có danh sách cặp hay cấu hình nào hiện sẵn. Để xem các kết quả đã lưu trong `runs/` (kể cả cấu hình `synth_*`),
thêm `?runs` vào địa chỉ, ví dụ http://127.0.0.1:8000/?runs (khi dev: http://localhost:5173/?runs).

- `demo/api.py`: backend FastAPI (`GET /api/runs`, `GET /api/runs/{config}/{doc_pair}`, `POST /api/analyze`).
- `demo/web/`: giao diện React + Vite + Tailwind (hệ thống thiết kế trong `demo/web/DESIGN.md`).

## Dữ liệu cần có

| Đường dẫn | Dùng để | Lấy ở đâu |
|---|---|---|
| `runs/full/<cặp>/verified.jsonl`, `changes.jsonl` | kết quả hiển thị | đã có trong git |
| `data/parsed/<cặp>/{old,new}.tree.json` | toàn văn và cây điều khoản của hai bản | `data.zip` |
| `data/raw/<cặp>/` | file gốc (.docx/.pdf) để thử chức năng tải lên | `data.zip` |
| `runs/full/<cặp>/pairs.jsonl` | bước ghép cặp của chức năng tải lên | `out_full.zip` |
| `cache/llm/` (phần classify, Qwen 7B) | chạy lại bước classify mà không gọi model | `out_full.zip` |
| `cache/llm/` (phần verify, Qwen 14B) | chạy lại bước verify mà không gọi model | `out_full_14b.zip` |

Các file zip này (kết quả chạy trên Kaggle và dữ liệu đã parse) **không có trong git**; trưởng nhóm chia sẻ chúng
ngoài git, hãy hỏi trưởng nhóm. Cần **cả** `out_full.zip` và `out_full_14b.zip` thì classify/verify với
`configs/full.yaml` mới trúng cache 100%; không cần `out_full_v2.zip`. Giải nén vào thư mục repo, chỉ lấy các đường dẫn
cần thiết. Dùng `-n` cho `data.zip` và `runs/full/*/pairs.jsonl` để không ghi đè file đã có trong git. `cache/llm/`
không nằm trong git nên giải nén bằng `-o` (ghi đè), để mọi bản cũ cùng tên trong cache được thay bằng bản của lượt chạy `full`:

```bash
unzip -n data.zip
unzip -n out_full.zip 'runs/full/*/pairs.jsonl'
unzip -o out_full.zip 'cache/llm/*'
unzip -o out_full_14b.zip 'cache/llm/*'
```

Trên Windows (PowerShell không có `unzip`), chạy đoạn Python tương đương ở thư mục repo. Nó giữ nguyên quy tắc trên:
không ghi đè `data/` và `pairs.jsonl` đã có, ghi đè `cache/llm/`:

```powershell
@'
import os, zipfile
def extract(zip_path, want, overwrite):
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if name.endswith("/") or not want(name):
                continue
            if overwrite or not os.path.exists(name):
                z.extract(name, ".")
extract("data.zip", lambda n: True, overwrite=False)
extract("out_full.zip", lambda n: n.startswith("runs/full/") and n.endswith("/pairs.jsonl"), overwrite=False)
extract("out_full.zip", lambda n: n.startswith("cache/llm/"), overwrite=True)
extract("out_full_14b.zip", lambda n: n.startswith("cache/llm/"), overwrite=True)
'@ | python -
```

Sao lưu trên Windows: `Copy-Item -Recurse cache\llm cache\llm.bak`.

**Lưu ý:** sao lưu `cache/llm/` trước khi giải nén. Nếu tải lên trả lỗi 409 hoặc kết quả khác với `?runs`, giải nén lại `cache/llm/` bằng `-o` như trên.

Chế độ `?runs` chỉ liệt kê các cấu hình trong `runs/` có ít nhất một cặp văn bản có đủ kết quả chạy và cả hai cây văn bản.

## Cài đặt

```bash
pip install -e ".[demo]"        # ở thư mục repo: FastAPI, uvicorn, python-multipart
cd demo/web && npm install      # thư viện giao diện
```

## Chế độ dev (khi sửa giao diện)

```bash
# terminal 1, ở thư mục repo
uvicorn demo.api:create_default_app --factory --reload

# terminal 2
cd demo/web
npm run dev
```

Mở http://localhost:5173. Vite chuyển các yêu cầu `/api` sang backend ở `127.0.0.1:8000`.

## Chế độ trình bày

```bash
cd demo/web && npm run build    # tạo demo/web/dist
cd ../..
uvicorn demo.api:create_default_app --factory
```

Mở http://127.0.0.1:8000 (màn hình tải lên; http://127.0.0.1:8000/?runs để duyệt kết quả đã lưu). Backend tự phục vụ `demo/web/dist` khi thư mục này tồn tại, nên chỉ cần một tiến trình.

## Giới hạn của chế độ tải lên (cache-only)

- Chỉ hỗ trợ các cặp **p1–p5** đã chạy trên Kaggle. Backend nhận diện cặp văn bản bằng cách so toàn văn đã chuẩn hóa
  của file tải lên với `data/parsed/<cặp>/`.
- Bước ghép cặp **dùng lại** `runs/<config>/<cặp>/pairs.jsonl` đã có (reranker không có cache); classify và verify đọc
  kết quả LLM từ `cache/llm/` (màn hình chỉ hiện số lượt gọi LLM, không hiện số lần trúng cache; người trình bày nói rõ kết quả LLM lấy từ lần chạy trên Kaggle).
- Văn bản lạ, tải hai file đảo bên (bản mới vào ô bản cũ), hoặc thiếu kết quả trong cache: demo báo lỗi rõ ràng
  (HTTP 422/409/400 kèm thông báo tiếng Việt) và **không gọi LLM**.
- Định dạng hỗ trợ: `.docx`, `.html`, `.htm`, `.pdf`, `.txt`; mỗi file tối đa 20 MB.
- Cấu hình dùng cho tải lên là `configs/full.yaml`.

## Xem các cấu hình `synth_*`

Mở ứng dụng ở chế độ duyệt kết quả (`?runs`). Khi đã có kết quả chạy của tập tổng hợp (`runs/synth_*/<cặp>/verified.jsonl` hoặc `changes.jsonl`) cùng cây văn bản
`data/parsed/<cặp>/`, cấu hình đó tự xuất hiện trong ô "Cấu hình" ở thanh trên; chọn nó rồi chọn cặp văn bản.
Không cần sửa gì ở demo.
