# Web demo ViReg-Diff

Xem kết quả đã chạy của pipeline: hai bản văn bản đặt song song, danh sách thay đổi kèm nhãn, giải thích và trích dẫn;
bấm một thay đổi thì cả hai bản tự cuộn tới đoạn tương ứng. Có thể tải lên một cặp văn bản để chạy lại ở chế độ
cache-only (FR-26, FR-27, FR-28). Không cần GPU và không gọi LLM khi trình bày.

Ứng dụng mở ở **màn hình tải lên**. Chọn bản cũ và bản mới rồi bấm "Phân tích" để xem kết quả theo cấu hình
**Full Coverage IDF**. Thêm `?runs` vào địa chỉ để duyệt kết quả đã lưu, ví dụ http://127.0.0.1:8000/?runs
(khi dev: http://localhost:5173/?runs). Trình duyệt kết quả ưu tiên `full_coverage_idf` và cho phép chọn các lượt chạy khác.

- `demo/api.py`: backend FastAPI (`GET /api/runs`, `GET /api/runs/{config}/{doc_pair}`, `POST /api/analyze`).
- `demo/web/`: giao diện React + Vite + Tailwind (hệ thống thiết kế trong `demo/web/DESIGN.md`).

## Dữ liệu cần có

| Đường dẫn | Dùng để | Lấy ở đâu |
|---|---|---|
| `runs/full_coverage_idf/<cặp>/{changes,verified}.jsonl` | kết quả hiển thị | có trong Git |
| `data/parsed/<cặp>/{old,new}.tree.json` | toàn văn và cây điều khoản của hai bản | `data.zip` |
| `data/raw/<cặp>/` | file gốc (.docx/.pdf) để thử chức năng tải lên | `data.zip` |
| `runs/full_coverage_idf/<cặp>/pairs.jsonl` | ghép cặp của chức năng tải lên | có trong Git |
| `cache/llm/` | chạy lại C2 và verify từ cache | `full_matching_dev_out.zip` của lượt Kaggle |

Lấy `data.zip` từ trưởng nhóm và `full_matching_dev_out.zip` từ Output của notebook Kaggle chạy hai biến thể Coverage.
Giải nén ở thư mục repo. Nếu đã có `cache/llm/`, sao lưu trước khi nạp các mục cache của lượt IDF.

```bash
unzip -n data.zip
unzip -o full_matching_dev_out.zip 'cache/llm/*'
```

Trên Windows, chạy đoạn Python tương đương ở thư mục repo:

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
extract("full_matching_dev_out.zip", lambda n: n.startswith("cache/llm/"), overwrite=True)
'@ | python -
```

Sao lưu trên Windows: `Copy-Item -Recurse cache\llm cache\llm.bak`.

Nếu tải lên trả lỗi 409 hoặc kết quả khác với `?runs`, kiểm tra cache lấy từ cùng lượt Kaggle của Full Coverage IDF.

Chế độ `?runs` chỉ liệt kê các cấu hình trong `runs/` có ít nhất một cặp văn bản có đủ kết quả chạy và cả hai cây văn bản.

## Cài đặt

```bash
pip install -e ".[demo]" "pydantic==2.14.4"  # cùng phiên bản Pydantic với lượt chạy Kaggle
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
python -X utf8 -m uvicorn demo.api:create_default_app --factory
```

Mở http://127.0.0.1:8000 (màn hình tải lên; http://127.0.0.1:8000/?runs để duyệt kết quả đã lưu). Backend tự phục vụ `demo/web/dist` khi thư mục này tồn tại, nên chỉ cần một tiến trình.

`-X utf8` giữ log tiếng Việt đọc được khi stdout bị chuyển hướng trên Windows. Sau khi cài các gói và build, demo
chạy qua localhost khi không có Internet. Font Be Vietnam Pro nằm trong `web/public/fonts/` cùng giấy phép OFL.
Kết quả đã lưu cần cây và artifact cục bộ. Phát lại chỉ khả thi với file gốc, cặp ghép và bộ nhớ đệm tương ứng.

## Kiểm tra frontend và trình duyệt

```bash
npm run lint --prefix demo/web
npm test --prefix demo/web
npm run build --prefix demo/web
python -m pytest -q tests/demo
node demo/web/scripts/regression.mjs
```

Script trình duyệt tự chạy server fixture tạm, yêu cầu Chrome có trong `PATH` hoặc `DEMO_CHROME` chỉ đến
binary Chrome. Có thể đặt `DEMO_PYTHON` để chọn interpreter đã cài `.[dev,demo]`, hoặc đặt
`DEMO_DEBUG_URL` để dùng Chrome headless đang chạy sẵn với cổng debug. Fixture kiểm tra bằng chứng, ID trùng,
export, Unicode và upload thiếu cache mà không dùng dữ liệu thực nghiệm hoặc gọi mô hình.

Để đo bộ dữ liệu thật, khởi động server demo và Chrome headless, rồi chạy từ gốc repo:

```bash
node demo/web/scripts/benchmark.mjs http://127.0.0.1:8000/ http://127.0.0.1:9222 demo-notes/benchmark.json
```

Tạo thư mục đầu ra trước khi đo. Script dùng bản build đang được phục vụ, ghi từng mẫu thô theo cặp và báo lý do
khi không có dữ liệu để đo lượt phát lại.

## Giới hạn của chế độ tải lên (cache-only)

- Chỉ hỗ trợ các cặp **p1–p5** đã chạy trên Kaggle. Backend nhận diện cặp văn bản bằng cách so toàn văn đã chuẩn hóa
  của file tải lên với `data/parsed/<cặp>/`.
- Bước ghép cặp **dùng lại** `runs/<config>/<cặp>/pairs.jsonl` đã có (reranker không có cache); classify và verify đọc
  kết quả LLM từ `cache/llm/` (màn hình chỉ hiện số lượt gọi LLM, không hiện số lần trúng cache; người trình bày nói rõ kết quả LLM lấy từ lần chạy trên Kaggle).
- Văn bản lạ, tải hai file đảo bên (bản mới vào ô bản cũ), hoặc thiếu kết quả trong cache: demo báo lỗi rõ ràng
  (HTTP 422/409/400 kèm thông báo tiếng Việt) và **không gọi LLM**.
- Định dạng hỗ trợ: `.docx`, `.html`, `.htm`, `.pdf`, `.txt`; mỗi file tối đa 20 MB.
- Cấu hình dùng cho tải lên là `configs/full_coverage_idf.yaml`.

## Xem các cấu hình `synth_*`

Mở ứng dụng ở chế độ duyệt kết quả (`?runs`). Khi đã có kết quả chạy của tập tổng hợp (`runs/synth_*/<cặp>/verified.jsonl` hoặc `changes.jsonl`) cùng cây văn bản
`data/parsed/<cặp>/`, cấu hình đó tự xuất hiện trong ô "Cấu hình" ở thanh trên; chọn nó rồi chọn cặp văn bản.
Không cần sửa gì ở demo.
