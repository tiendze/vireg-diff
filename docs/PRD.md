# PRD: ViReg-Diff, phát hiện thay đổi ngữ nghĩa giữa các phiên bản văn bản quy định tiếng Việt

| Mục | Nội dung |
|---|---|
| Phiên bản | 1.0 (bản gọn), 2026-11-21 |
| Trạng thái | Đã duyệt phạm vi |
| Tài liệu thiết kế | [`docs/superpowers/specs/2026-11-21-vireg-diff-design.md`](superpowers/specs/2026-11-21-vireg-diff-design.md) |
| Tài liệu đề tài gốc | PDF "Đồ án Phát hiện thay đổi ngữ nghĩa…" ở thư mục gốc repo |
| Môn học | Các kỹ thuật lập trình trong Trí tuệ nhân tạo, UIT, GV Đặng Văn Thìn |
| Nhóm | 4 người, làm theo sprint |
| Hạn | Khoảng 4 tuần kể từ 2026-11-21 (ngày chính xác chưa chốt) |

PRD này mô tả **sản phẩm cần làm gì và thế nào là đạt**. Còn **làm như thế nào** (kiến trúc, schema, cách chạy Kaggle, chia dev/test) thì xem tài liệu thiết kế. Hai tài liệu mâu thuẫn nhau ở đâu thì theo tài liệu thiết kế.

---

## 1. Bài toán

Văn bản quy định, như quy chế đào tạo, được sửa đổi hoặc thay thế định kỳ. Muốn biết cái gì đã đổi, người đọc phải tự so hai bản dài, trong khi điều khoản bị đổi số, tách, gộp hoặc chuyển chương. Công cụ diff ký tự có hai hạn chế:

- Không ghép được điều khoản khi số hiệu đã thay đổi.
- Không phân biệt được "viết lại câu chữ" với "đổi nghĩa thật".
- Không thấy được thay đổi gián tiếp: một điều giữ nguyên chữ nhưng đổi nghĩa vì điều nó dẫn chiếu (ví dụ "theo quy định tại khoản 2 Điều 5") đã đổi.

## 2. Người dùng

Phần này do Claude suy ra từ tài liệu đề tài, nhóm có thể sửa.

| Người dùng | Nhu cầu |
|---|---|
| **Sinh viên / người học** | Biết quy chế mới khác quy chế cũ ở đâu, đặc biệt các ngưỡng, điều kiện và thời hạn ảnh hưởng trực tiếp đến mình |
| **Cán bộ phòng đào tạo, pháp chế** | Rà nhanh toàn bộ thay đổi giữa hai phiên bản, có trích dẫn để kiểm lại |
| **Giảng viên, hội đồng chấm** (người dùng của đồ án) | Thấy hệ thống chạy được, có số liệu so với baseline, và mỗi thành viên có đóng góp rõ ràng |

## 3. Mục tiêu sản phẩm

Nhận vào **hai phiên bản của cùng một văn bản quy định tiếng Việt**, gồm DOCX, HTML hoặc PDF có lớp text, có cấu trúc Chương / Điều / Khoản / Điểm. Sau đó:

1. **Ghép** các điều khoản tương ứng giữa hai bản, kể cả khi bị đổi số, tách, gộp hoặc di chuyển; nhận diện điều khoản thêm mới và bãi bỏ.
2. **Phân loại** từng thay đổi theo bộ nhãn định trước.
3. **Giải thích** từng thay đổi bằng ngôn ngữ tự nhiên, kèm trích dẫn nguyên văn từ cả hai bản.
4. **Phát hiện thay đổi gián tiếp** qua tham chiếu chéo và điều "Giải thích từ ngữ".

## 4. Mục tiêu của đồ án và tiêu chí thành công

Tài liệu đề tài không đặt ngưỡng số cho từng chỉ số. Đồ án được coi là **đạt** khi:

| # | Tiêu chí |
|---|---|
| S1 | Pipeline chạy end-to-end trên ít nhất 3 cặp văn bản |
| S2 | Có tập gold gán nhãn, kèm Cohen's kappa trên khoảng 100 cặp gán kép |
| S3 | Có số liệu cho toàn bộ "bộ tối thiểu": B0, B1, A0–A4, C1 so với C2, B2 so với Full |
| S4 | Trả lời được bằng con số cả 7 câu hỏi phản biện (mục 9) |
| S5 | Có demo hiển thị hai bản song song kèm danh sách thay đổi |
| S6 | Tổng chi phí LLM bằng 0 đồng |
| S7 | Mỗi thành viên có phần code, commit và ít nhất một bảng số liệu đứng tên mình |

**Chỉ số quan trọng nhất với người dùng:** recall khi phát hiện thay đổi, vì bỏ sót nặng hơn báo nhầm.

**Kết quả "pipeline không thắng B1" vẫn là kết quả hợp lệ.** Khi đó báo cáo trung thực và so sánh trên các trục khác: số token, độ đúng của trích dẫn, kết quả trên tập khó.

## 5. Phạm vi

### Trong phạm vi (bản gọn)
- So sánh đúng hai phiên bản của cùng một văn bản.
- Ghép điều khoản ở mức Điều hoặc Khoản (chốt cuối tuần 1), với các quan hệ 1-1, 1-nhiều, nhiều-1 và không có cặp.
- Phân loại, giải thích, trích dẫn; phát hiện thay đổi gián tiếp.
- 3 cặp văn bản chắc chắn làm, thêm cặp 4–5 nếu đạt điều kiện.
- Tập nhiễu tổng hợp bản nhẹ, gồm cả ca tham chiếu chéo.
- Demo web (React + Vite, backend FastAPI).

### Ngoài phạm vi
- PDF scan cần OCR.
- So sánh nhiều hơn hai phiên bản, hoặc hai văn bản khác nhau.
- Tư vấn pháp lý, đánh giá tác động lên từng người cụ thể.
- Bảng biểu phức tạp, phụ lục dạng hình ảnh.
- Fine-tune mô hình.
- Mọi LLM phải trả phí.

### Làm thêm nếu dư thời gian
Xem mục 11 (Backlog) của tài liệu thiết kế. Theo thứ tự ưu tiên: C3, LLM-judge, gán kép toàn bộ test, thêm cặp văn bản, tập nhiễu dạng diễn đạt lại, ablation chunk, Qwen 7B so với 14B, kiểm thử đầu vào ngoài phạm vi, PDF bảng mã cũ.

## 6. Bộ nhãn thay đổi

| Nhãn | Định nghĩa |
|---|---|
| ADDED | Điều khoản chỉ có ở bản mới |
| DELETED | Điều khoản chỉ có ở bản cũ |
| MOVED / RENUMBERED | Giữ nghĩa, chỉ đổi số hiệu hoặc vị trí |
| REWORDED | Câu chữ khác, nghĩa pháp lý không đổi |
| MODIFIED: số liệu / ngưỡng | Đổi con số, tỷ lệ, số tín chỉ, điểm |
| MODIFIED: điều kiện | Thêm, bớt hoặc đổi điều kiện áp dụng |
| MODIFIED: đối tượng / phạm vi | Đổi ai hoặc cái gì chịu điều chỉnh |
| MODIFIED: mức bắt buộc | Đổi nghĩa vụ hoặc quyền ("phải" thành "có thể") |
| MODIFIED: thời hạn | Đổi mốc hoặc khoảng thời gian |
| UNCHANGED | Giống hệt, hoặc chỉ khác chính tả, dấu câu |

Ngoài nhãn chính còn có cờ **`indirect`**. Điều giữ nguyên chữ nhưng điều nó dẫn chiếu đã đổi nghĩa thì mang nhãn `UNCHANGED` + `indirect = true`. Còn mở, chốt trong hướng dẫn gán nhãn ở tuần 1: có cho phép nhiều nhãn MODIFIED trên một cặp không, và có gộp các lớp con MODIFIED nếu kappa thấp không.

## 7. Yêu cầu chức năng

Mỗi yêu cầu có người phụ trách và tiêu chí chấp nhận. "Bạn" là trưởng nhóm, phụ trách Agent + Đánh giá.

### 7.1 Dữ liệu và parse (TV-Dữ liệu)

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-01 | Đọc DOCX, HTML và PDF có lớp text | Cả 3 cặp văn bản chính parse được, không có chữ vỡ dấu |
| FR-02 | Chuẩn hóa văn bản | Unicode NFC; bỏ header, footer, số trang, dòng công báo |
| FR-03 | Dựng cây Chương → Điều → Khoản → Điểm | Mỗi node có id ổn định, số hiệu, tiêu đề, nội dung, node cha, vị trí ký tự trong văn bản gốc |
| FR-04 | Trích tham chiếu chéo | Bắt được các dạng "khoản X Điều Y", ghi thành `refs` của node |
| FR-05 | Thống kê dữ liệu | Số Điều và số Khoản mỗi bản, số node có tham chiếu chéo; có trước cuối tuần 1 |

### 7.2 Gán nhãn (TV-Dữ liệu, TV-Ghép cặp, Bạn)

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-06 | Hướng dẫn gán nhãn | Có định nghĩa, ví dụ biên và quy tắc khi phân vân; đã thử trên 30 cặp và họp thống nhất |
| FR-07 | Tập gold | Mỗi cặp có id cũ, id mới, nhãn, `indirect`, bằng chứng, độ khó, cờ tham chiếu chéo, người gán |
| FR-08 | Đo độ tin cậy nhãn | Kappa cho cả ghép cặp và loại thay đổi, trên khoảng 100 cặp gán kép; bất đồng đã được phân xử |
| FR-09 | Chia dev/test | Khoảng 50 cặp dev, chia theo cặp điều khoản, phân tầng theo văn bản và độ khó; người làm Phân loại không xem nhãn test |

### 7.3 Ghép điều khoản (TV-Ghép cặp)

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-10 | Sinh ứng viên ghép cặp | Chạy được A0 (theo số), A1 (BM25 có tách từ), A2 (dense `bge-m3`), A3 (RRF + lọc metadata) |
| FR-11 | Xếp lại và quyết định cuối | A4: reranker `bge-reranker-v2-m3` cộng ngưỡng "không có cặp"; xử lý được tách, gộp, thêm, bãi bỏ |
| FR-12 | Kết quả có top-k | Output lưu top-k ứng viên kèm điểm để tính Recall@k và MRR |

### 7.4 Phân loại và giải thích (TV-Phân loại)

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-13 | Lớp gọi LLM chung | Đổi được giữa vLLM, Ollama, Gemini, Groq bằng cấu hình; cache theo hash; log token và latency |
| FR-14 | Phân loại bằng LLM | Chạy được C1 (zero-shot) và C2 (few-shot + CoT, ví dụ chỉ lấy từ dev) |
| FR-15 | Output có cấu trúc | Mọi output đúng JSON schema, gồm nhãn, giải thích, trích dẫn kèm vị trí; output sai schema được ghi log, không bị bỏ qua lặng lẽ |
| FR-16 | Bỏ qua cặp giống hệt | Cặp có `difflib` ratio = 1 được gán UNCHANGED, không gọi LLM, nhưng vẫn chuyển sang Reference Resolver nếu có `refs` |
| FR-17 | Baseline B1 | Đưa cả hai văn bản (kèm id node) vào một prompt, dùng cùng model với pipeline, output cùng schema |

### 7.5 Agent kiểm chứng (Bạn)

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-18 | Verifier | Mỗi nhận định phải có đoạn trích nguyên văn có thật trong văn bản gốc; nhận định không có bằng chứng thì bị sửa hoặc loại |
| FR-19 | Reference Resolver | Với node có `refs` hoặc dùng thuật ngữ trong "Giải thích từ ngữ": agent tự quyết truy hồi thêm điều nào, lặp nhiều bước, rồi kết luận về `indirect` |
| FR-20 | Bật/tắt được | Tắt Verifier và Resolver bằng cấu hình thì ra đúng B2 |

### 7.6 Đánh giá và thực nghiệm (Bạn, mỗi người tự chạy bảng của mình)

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-21 | Baseline B0 | Ghép theo số Điều + tiêu đề, `difflib`, regex con số và "phải/được/có thể/không được" |
| FR-22 | Chạy theo cấu hình | Mỗi cấu hình (B0, B1, B2, Full, A0–A4, C0–C2) là một file cấu hình, chạy bằng một lệnh |
| FR-23 | Thư viện chỉ số | Có đủ các chỉ số ở mục 8; chỉ chấm trên các dòng thuộc test; tách tập dễ và tập khó; phân loại có cả chế độ oracle lẫn end-to-end |
| FR-24 | Tập nhiễu tổng hợp | Sinh các biến thể đổi số, "phải"/"có thể", phủ định, giữ nguyên, và ca tham chiếu chéo (mỗi ca là một cặp văn bản hoàn chỉnh); báo cáo riêng. Người làm: TV-Dữ liệu |
| FR-25 | Phân tích lỗi | 20–30 ca sai, phân nhóm theo parse, ghép, phân loại, trích dẫn |

### 7.7 Demo (TV-Dữ liệu)

| ID | Yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR-26 | Giao diện so sánh | Hiển thị hai bản song song, danh sách thay đổi kèm nhãn, giải thích và trích dẫn; bấm vào một thay đổi thì thấy đoạn tương ứng ở cả hai bản |
| FR-27 | Chạy trên dữ liệu có sẵn | Demo đọc output đã chạy và cache, không cần GPU khi trình bày |
| FR-28 | Tải lên cặp văn bản | Người xem chọn file bản cũ và bản mới; app chạy parse → classify → verify ở chế độ cache-only. Chỉ hỗ trợ các cặp p1–p5 đã chạy; văn bản lạ hoặc đảo bên thì báo lỗi rõ ràng, không gọi LLM. Bước ghép cặp dùng lại `pairs.jsonl` đã có (reranker không có cache) |

## 8. Chỉ số đánh giá

| Bước | Chỉ số |
|---|---|
| Sinh ứng viên ghép cặp | Recall@1/3/5, MRR |
| Ghép cặp cuối | Precision, Recall, F1 mức cặp (tính cả "không có cặp") |
| Phát hiện thay đổi | **Recall (ưu tiên)**, Precision |
| Phân loại | Macro-F1, F1 từng lớp, confusion matrix (chú ý REWORDED và MODIFIED) |
| Thay đổi gián tiếp | Recall và precision của `indirect` trên ca có tham chiếu chéo (thật + tập nhiễu) |
| Trích dẫn | Tỷ lệ đoạn trích có nguyên văn trong văn bản gốc (tự động) |
| Giải thích | Người kiểm khoảng 30 lời giải thích |
| Vận hành | Latency, token vào và ra, số lần gọi LLM, cấu hình phần cứng |

## 9. Câu hỏi phản biện và bằng chứng

| Câu hỏi | Bằng chứng | Người giữ số liệu |
|---|---|---|
| Sao không dùng diff thông thường? | B0 trên tập khó, F1 lớp REWORDED | Bạn |
| Sao không đưa cả hai văn bản cho LLM? | B1 so với Full: recall, độ đúng trích dẫn, token | TV-Phân loại + Bạn |
| Văn bản chỉ vài trăm điều, sao cần retrieval? | A0 so với A3/A4 trên tập khó | TV-Ghép cặp |
| Agent tự quyết định cái gì? | B2 so với Full trên ca tham chiếu chéo | Bạn |
| Nhãn có đáng tin không? | Cohen's kappa | Bạn |
| Chạy thật tốn bao nhiêu? | Bảng token và latency từng cấu hình | Bạn |
| Khác gì RegTrack, LegDiff? | Phần công trình liên quan; tiếng Việt, tham chiếu chéo, trích dẫn, 0 đồng | Cả nhóm |

## 10. Yêu cầu phi chức năng

| ID | Yêu cầu |
|---|---|
| NFR-01 | **Chi phí LLM 0 đồng.** Model chính là Qwen 7B/14B (bản AWQ) chạy bằng vLLM trên Kaggle; Ollama dự phòng; Gemini/Groq chỉ dùng free tier cho việc phụ |
| NFR-02 | **Chạy lại được.** Cố định phiên bản model, temperature 0, cache mọi phản hồi theo hash prompt + model; ai trong nhóm cũng chạy lại được metric từ cache mà không cần GPU |
| NFR-03 | **So sánh công bằng.** Cùng tập test, cùng bộ nhãn, cùng format output, cùng model cho mọi cấu hình LLM. Nếu B1 không vừa bộ nhớ: chạy 2×T4, không được nữa thì so B1 với Full bằng 7B |
| NFR-04 | **Truy vết được.** Mọi trích dẫn có vị trí ký tự trong văn bản gốc; mọi lần gọi LLM có log |
| NFR-05 | **Module hóa.** Các bước trao đổi với nhau qua file JSONL theo schema chung; mỗi bước chạy độc lập được |
| NFR-06 | **Không dùng GPU cá nhân.** Mọi phần cần GPU chạy trên Kaggle (Colab dự phòng); phần còn lại chạy được trên CPU |
| NFR-07 | **Không rò rỉ dữ liệu test.** Few-shot chỉ lấy từ dev; chạy test sau khi đã chốt cấu hình; nhãn gold do người gán, không do LLM gán |
| NFR-08 | **Ghi nhận đóng góp.** Mỗi người làm trên branch riêng, mở PR, có người khác review; không commit output của notebook; việc không phải code (nhãn, hướng dẫn, báo cáo) cũng nằm trên repo |

## 11. Phân công

| Vai trò | Phụ trách | Yêu cầu |
|---|---|---|
| **Bạn** (trưởng nhóm) | Agent + Đánh giá, phân xử nhãn | FR-08, FR-18–FR-23, FR-25 |
| **TV-Dữ liệu** | Parser, gán nhãn, tập nhiễu, demo | FR-01–FR-07, FR-24, FR-26, FR-27 |
| **TV-Ghép cặp** | Ghép điều khoản, gán nhãn | FR-07, FR-10–FR-12 |
| **TV-Phân loại** | Lớp LLM chung, phân loại, B1, spike Kaggle | FR-13–FR-17 |

Tên người cho 3 vai trò còn lại chưa gắn. Báo cáo và slide làm chung ở tuần 4, ai làm phần nào thì viết phần đó.

## 12. Mốc thời gian

| Tuần | Mốc giao | Quyết định cần chốt |
|---|---|---|
| **1** (23–29/11) | Chốt schema chung (ngày 1); dữ liệu đã parse kèm thống kê; hướng dẫn gán nhãn; lớp LLM chung; spike Kaggle; B0; khung đánh giá | Model chính (7B hay 14B); vLLM hay Ollama; ghép mức Điều hay Khoản; có thêm cặp 4–5 không |
| **2** (30/11–6/12) | **Tập gold + kappa** (mốc nghẽn); A0–A4 trên dev; C1, C2 trên dev; B1; bản đầu Verifier | Chốt cấu hình trước khi chạy test |
| **3** (7–13/12) | Bảng A0–A4, C0–C2 (oracle + end-to-end), B2 so với Full trên test; tập nhiễu; Reference Resolver; demo | |
| **4** (14–20/12) | Khóa code giữa tuần; phân tích lỗi; báo cáo; slide | |

Ngày cụ thể là giả định, nhóm chỉnh lại theo lịch học và các buổi báo cáo tiến độ.

## 13. Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| Qwen phân loại kém, nhầm REWORDED với MODIFIED | Dùng 14B; cải thiện prompt; gộp lớp con MODIFIED; dùng free API trên tập test nhỏ hơn |
| vLLM không chạy trên T4 | Chuyển sang Ollama qua lớp LLM chung |
| B1 không vừa bộ nhớ | Chạy 2×T4; không được nữa thì so B1 với Full bằng 7B |
| Tập gold quá nhỏ (dưới khoảng 150 cặp ở mức Điều) | Ghép ở mức Khoản; thêm cặp 4–5; bổ sung tập nhiễu |
| Gán nhãn trễ quá tuần 2 | Gán kép chỉ 100 cặp, phần còn lại một người gán, một người rà |
| Quá ít ca tham chiếu chéo trong dữ liệu thật | Bổ sung ca tham chiếu chéo trong tập nhiễu |
| Hết quota Kaggle | Cache, dev set nhỏ, chia việc chạy giữa 4 tài khoản |
| Pipeline không thắng B1 | Báo cáo trung thực; so trên token, trích dẫn, tập khó |
| Agent không cải thiện (B2 ≈ Full) | Thu hẹp đánh giá agent vào ca tham chiếu chéo |

## 14. Câu hỏi còn mở

- Gắn tên 3 thành viên vào 3 vai trò.
- Tên đề tài chính thức nộp giảng viên.
- Ngày nộp chính xác và số buổi báo cáo tiến độ.
- Multi-label MODIFIED và mức ghép (chốt trong tuần 1).
