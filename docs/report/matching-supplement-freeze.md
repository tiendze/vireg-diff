# Khóa cấu hình cho lượt test bổ sung Coverage và √IDF

Nhánh: `exp/matching-test`. Code matching được chốt sau khi merge PR #1 tại `4b82e34`. Hai cấu hình dưới đây dùng để đánh giá bổ sung sau freeze Phase 8.

| Cấu hình | Điểm nguồn | Đơn vị | Top k | Ngưỡng A4 | Luật quyết định | Trọng số |
|---|---|---|---:|---:|---|---|
| `configs/a4_coverage_test.yaml` | `a4` | Khoản | 5 | 0,96 | coverage | uniform |
| `configs/a4_coverage_idf_test.yaml` | `a4` | Khoản | 5 | 0,96 | coverage | sqrt_idf |

- Cả hai có `split: test`, `locked: true`, không phân loại và không kiểm chứng bằng LLM.
- Dùng cùng p1–p5, 510 cặp gold test và `runs/a4/<cặp>/scores.json` từ `4b82e34`. Dùng cây đã parse từ `17191be` trên nhánh dữ liệu.
- Dùng lại metrics của A4 đã công bố trong `runs/a4/metrics.json` (lượt test `adb5ab8`). Kết quả A0–A4 của Phase 8 chính thức vẫn nằm trong `docs/report/tables.md`.
- Chạy `match` rồi `evaluate` một lần cho từng cấu hình với cùng `--root` trỏ tới thư mục thực nghiệm riêng. `match` đọc bảng điểm đã lưu nên không chạy lại model.
- Giữ nguyên tham số từ dev. Báo cáo kết quả test bổ sung sau khi chạy, kể cả khi điểm thấp hơn; không dùng test để chỉnh ngưỡng hoặc công thức trọng số.
