# Tài liệu tham khảo

Danh sách tài liệu, công cụ và nguồn dữ liệu cho đồ án, sắp theo đúng các thành phần trong [tài liệu thiết kế](superpowers/specs/2026-11-21-vireg-diff-design.md) và [PRD](PRD.md).

**Ký hiệu:**
- ✅ **Đã kiểm:** tên, tác giả, nơi công bố hoặc đường dẫn đã được đối chiếu qua tìm kiếm khi soạn tài liệu này (ACL Anthology, arXiv, trang chính thức).
- 📚 **Bài/công cụ phổ biến:** thông tin ghi theo hiểu biết của Claude, chưa đối chiếu lại khi soạn. Khi lấy BibTeX chính thức thì kiểm lại tác giả, năm và nơi công bố.
- ⚠️ **Cần kiểm:** mới thấy tiêu đề qua tìm kiếm, chưa đọc nội dung. Người phụ trách đọc xong rồi mới đưa vào báo cáo.
- 📌 **Bắt buộc trích dẫn** trong báo cáo.

**Quy tắc khi trích dẫn trong báo cáo:**
- Lấy BibTeX từ nguồn chính thức: ACL Anthology có file `.bib`, arXiv có mục "Export BibTeX". Không tự gõ lại.
- Không trích dẫn bài mình chưa đọc.
- Với tài liệu kỹ thuật như trang docs hay model card, ghi thêm ngày truy cập.

---

## 1. Công trình cùng bài toán

Dùng cho phần "Công trình liên quan" và để trả lời câu phản biện "Khác gì RegTrack, LegDiff?".

| # | Tài liệu | Dùng cho | |
|---|---|---|---|
| R1 | Joe Yu, Kevin Chenhao Li, Julian Ostarek. **RegTrack: A Fine-Grained Benchmark for Multi-Class Legal Change Detection.** ACL 2026 Student Research Workshop, tr. 764–778. [Anthology](https://aclanthology.org/2026.acl-srw.68/) · [PDF](https://aclanthology.org/2026.acl-srw.68.pdf) · [BibTeX](https://aclanthology.org/2026.acl-srw.68.bib) | Benchmark thay đổi quy định EU: 4.772 cặp điều khoản, 6 văn bản, 18 phiên bản hợp nhất từ EUR-Lex. Taxonomy 6 lớp là nguồn tham khảo cho bộ nhãn. Đề tài chia 3 tác vụ (ghép cấu trúc, phân loại, kết hợp) giống cách chia bước ghép và bước phân loại của nhóm. | ✅ 📌 |
| R2 | Elisei Rykov và cộng sự. **Fine-Grained Semantic Comparison of Legal Documents using LLMs** (LegDiff). ACL 2026 Student Research Workshop, tr. 982–994. [Anthology](https://aclanthology.org/2026.acl-srw.86/) · [PDF](https://aclanthology.org/2026.acl-srw.86.pdf) · [BibTeX](https://aclanthology.org/2026.acl-srw.86.bib) · Code: GitHub `s-nlp/SLeDoC` | So sánh ngữ nghĩa ở mức span bằng LLM, với các nhãn tương đương / mâu thuẫn / bổ sung. Tham khảo cách đánh giá ở mức span và bằng chứng. Bài cũng có pipeline sinh dữ liệu tổng hợp, liên quan đến tập nhiễu của nhóm. | ✅ 📌 |

**Điểm khác của đồ án** (để viết phần công trình liên quan): văn bản tiếng Việt; có xử lý thay đổi gián tiếp qua tham chiếu chéo; mọi nhận định có trích dẫn kèm vị trí trong văn bản gốc; chạy 0 đồng bằng model mở.

## 2. Xử lý văn bản pháp luật tiếng Việt

Tài liệu đề tài ghi "cần bổ sung" mục này. Hiện chưa thấy công trình nào làm **phát hiện thay đổi** trên văn bản quy định tiếng Việt; các bài dưới đây chủ yếu làm truy hồi và hỏi đáp.

| # | Tài liệu | Dùng cho | |
|---|---|---|---|
| V1 | Nguyen Ha Thanh và cộng sự. **A Summary of the ALQAC 2021 Competition.** [arXiv:2204.10717](https://arxiv.org/abs/2204.10717) | Cuộc thi xử lý văn bản luật tiếng Việt: truy hồi, suy diễn, hỏi đáp; dữ liệu được chuyên gia pháp lý kiểm. Dùng để dẫn bối cảnh NLP pháp luật tiếng Việt. | ✅ |
| V2 | **Improving Vietnamese Legal Document Retrieval using Synthetic Data.** [arXiv:2412.00657](https://arxiv.org/abs/2412.00657) | Truy hồi văn bản luật tiếng Việt, dùng bộ dữ liệu Legal Text Retrieval Zalo 2021 và đề xuất benchmark TVPL. Tham khảo cho phần retrieval tiếng Việt (A1–A4). | ✅ (đã thấy nội dung tóm tắt) |
| V3 | **VLQA: The First Comprehensive, Large, and High-Quality Vietnamese Dataset for Legal Question Answering.** [arXiv:2507.19995](https://arxiv.org/abs/2507.19995) | Hơn 3.000 câu hỏi pháp lý có chuyên gia gán điều luật liên quan. Bối cảnh dữ liệu pháp luật tiếng Việt. | ✅ (đã thấy nội dung tóm tắt) |
| V4 | **Vietnamese Legal Information Retrieval in Question-Answering System.** [arXiv:2409.13699](https://arxiv.org/abs/2409.13699) | Truy hồi văn bản luật tiếng Việt. | ⚠️ |
| V5 | **Cross-Lingual Legal QA for Vietnamese Labour Law: Retrieval, Translation, and Verifier-Guided Correction.** [arXiv:2609.27376](https://arxiv.org/abs/2609.27376) | Có bước "verifier" sửa lỗi trên văn bản luật tiếng Việt, có thể gần với Verifier của nhóm. Người làm Agent nên đọc. | ⚠️ |

## 3. Truy hồi và ghép điều khoản (A0–A4)

Người đọc chính: **TV-Ghép cặp**.

| # | Tài liệu | Dùng cho | |
|---|---|---|---|
| M1 | Stephen Robertson, Hugo Zaragoza. **The Probabilistic Relevance Framework: BM25 and Beyond.** Foundations and Trends in Information Retrieval 3(4), 2009. | Cơ sở lý thuyết của BM25 (A1). | 📚 📌 |
| M2 | Jianlv Chen và cộng sự. **BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation.** [arXiv:2402.03216](https://arxiv.org/abs/2402.03216) | Model dense `bge-m3` (A2). Tài liệu đề tài ghi "cần bổ sung bài gốc về BGE-M3". | 📚 📌 |
| M3 | Gordon V. Cormack, Charles L. A. Clarke, Stefan Büttcher. **Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods.** SIGIR 2009. | Gộp RRF (A3). Tài liệu đề tài ghi "cần bổ sung bài gốc về RRF". | 📚 📌 |
| M4 | Model card **BAAI/bge-reranker-v2-m3** trên [Hugging Face](https://huggingface.co/BAAI/bge-reranker-v2-m3) | Reranker (A4). | 📚 |
| M5 | Model card **BAAI/bge-m3** trên [Hugging Face](https://huggingface.co/BAAI/bge-m3) | Cách dùng dense và sparse của bge-m3. | 📚 |
| M6 | **StrucChunk: Structure-Aware Retrieval for Legal Document RAG.** [arXiv:2610.26313](https://arxiv.org/abs/2610.26313) | Có thể dùng làm luận cứ cho chunk theo Điều/Khoản (structural chunking). | ⚠️ |
| M7 | **Citation-Closure Retrieval and Per-Rule Attribution for Real-World Regulatory Compliance Question Answering.** [arXiv:2605.29742](https://arxiv.org/abs/2605.29742) | Truy hồi theo chuỗi dẫn chiếu trong văn bản quy định, có thể gần với Reference Resolver. Người làm Agent nên đọc. | ⚠️ |

## 4. LLM và kỹ thuật prompt (C1, C2, B1)

Người đọc chính: **TV-Phân loại**.

| # | Tài liệu | Dùng cho | |
|---|---|---|---|
| L1 | Nelson F. Liu và cộng sự. **Lost in the Middle: How Language Models Use Long Contexts.** TACL 2024. [arXiv:2307.03172](https://arxiv.org/abs/2307.03172) | Luận cứ để không dồn mọi thứ vào một prompt dài; giải thích vì sao B1 có thể yếu với văn bản dài. | 📚 📌 |
| L2 | Jason Wei và cộng sự. **Chain-of-Thought Prompting Elicits Reasoning in Large Language Models.** NeurIPS 2022. [arXiv:2201.11903](https://arxiv.org/abs/2201.11903) | CoT trong C2. | 📚 📌 |
| L3 | Tom B. Brown và cộng sự. **Language Models are Few-Shot Learners.** NeurIPS 2020. [arXiv:2005.14165](https://arxiv.org/abs/2005.14165) | Few-shot trong C2. | 📚 |
| L4 | Báo cáo kỹ thuật của Qwen: **Qwen2.5 Technical Report** [arXiv:2412.15115](https://arxiv.org/abs/2412.15115), hoặc **Qwen3 Technical Report** [arXiv:2505.09388](https://arxiv.org/abs/2505.09388) | Trích dẫn đúng bản model nhóm chốt ở cuối tuần 1. Chỉ trích bản đã dùng thật. | 📚 📌 |

## 5. Agent: kiểm chứng và truy tham chiếu

Người đọc chính: **Bạn (Agent)**. Tài liệu đề tài nêu "Corrective / Adaptive RAG" làm nền cho Verifier và Reference Resolver.

| # | Tài liệu | Dùng cho | |
|---|---|---|---|
| G1 | Shunyu Yao và cộng sự. **ReAct: Synergizing Reasoning and Acting in Language Models.** ICLR 2023. [arXiv:2210.03629](https://arxiv.org/abs/2210.03629) | Vòng lặp suy luận và hành động của Reference Resolver. | 📚 📌 |
| G2 | Shi-Qi Yan và cộng sự. **Corrective Retrieval Augmented Generation.** [arXiv:2401.15884](https://arxiv.org/abs/2401.15884) | Agent tự chấm tài liệu truy hồi được rồi quyết định truy hồi thêm; nền cho Reference Resolver. | 📚 📌 |
| G3 | Soyeong Jeong và cộng sự. **Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity.** NAACL 2024. [arXiv:2403.14403](https://arxiv.org/abs/2403.14403) | Chọn mức truy hồi theo độ khó; liên hệ nguyên tắc "dùng mức ít động nhất đủ giải bài toán". | 📚 📌 |
| G4 | Akari Asai và cộng sự. **Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection.** ICLR 2024. [arXiv:2310.11511](https://arxiv.org/abs/2310.11511) | Tự phê bình, kiểm bằng chứng; nền cho Verifier. | 📚 |
| G5 | Noah Shinn và cộng sự. **Reflexion: Language Agents with Verbal Reinforcement Learning.** NeurIPS 2023. [arXiv:2303.11366](https://arxiv.org/abs/2303.11366) | Mẫu Reflection trong bài giảng Agentic; nền cho Verifier sửa nhận định. | 📚 |

## 6. Đánh giá và gán nhãn

Người đọc chính: **Bạn (Đánh giá)** và hai người gán nhãn.

| # | Tài liệu | Dùng cho | |
|---|---|---|---|
| E1 | Jacob Cohen. **A Coefficient of Agreement for Nominal Scales.** Educational and Psychological Measurement 20(1), 1960, tr. 37–46. | Cohen's kappa (FR-08). | 📚 📌 |
| E2 | J. Richard Landis, Gary G. Koch. **The Measurement of Observer Agreement for Categorical Data.** Biometrics 33(1), 1977, tr. 159–174. | Thang diễn giải kappa (ví dụ 0,61–0,80 là "substantial"), dùng khi viết báo cáo. | 📚 |
| E3 | Lianmin Zheng và cộng sự. **Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.** NeurIPS 2023. [arXiv:2306.05685](https://arxiv.org/abs/2306.05685) | **Backlog:** chỉ cần nếu làm LLM-judge cho phần giải thích. | 📚 |

## 7. Hạ tầng chạy model (0 đồng)

Người đọc chính: **TV-Phân loại** (spike Kaggle) và **Bạn** (agent chạy trên Kaggle).

| # | Tài liệu | Dùng cho | |
|---|---|---|---|
| I1 | Woosuk Kwon và cộng sự. **Efficient Memory Management for Large Language Model Serving with PagedAttention.** SOSP 2023. [arXiv:2309.06180](https://arxiv.org/abs/2309.06180) | Bài gốc của vLLM; dùng khi giải thích lý do chọn vLLM để chạy theo lô. | 📚 |
| I2 | Ji Lin và cộng sự. **AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration.** MLSys 2024. [arXiv:2306.00978](https://arxiv.org/abs/2306.00978) | Lượng tử hóa AWQ để Qwen 14B vừa T4. | 📚 |
| I3 | Tài liệu vLLM: [docs.vllm.ai](https://docs.vllm.ai/) (offline inference, structured output, tensor parallel) | Spike tuần 1; kiểm hỗ trợ GPU T4 của phiên bản đang dùng. | 📚 (ghi ngày truy cập) |
| I4 | Tài liệu Ollama: [ollama.com](https://ollama.com/), [GitHub ollama/ollama](https://github.com/ollama/ollama) | Phương án dự phòng; tham số `format` để ép JSON. | 📚 (ghi ngày truy cập) |
| I5 | Kaggle Notebooks docs: [kaggle.com/docs/notebooks](https://www.kaggle.com/docs/notebooks) | Quota GPU mỗi tuần, giới hạn phiên, loại GPU. Tài liệu đề tài ghi "khoảng 30 giờ/tuần (kiểm tra lại)". | ⚠️ kiểm quota thật ở tuần 1 |
| I6 | Gemini API: [bảng giá](https://ai.google.dev/gemini-api/docs/pricing), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), [gói Google AI và AI Studio](https://ai.google.dev/gemini-api/docs/google-ai-plans) | Chỉ dùng free tier. Gói AI Pro/Ultra không tăng quota API. | ✅ (giá và quota thay đổi thường xuyên, ghi ngày truy cập) |
| I7 | Groq: [rate limits](https://console.groq.com/docs/rate-limits) | Free tier khoảng 8.000 token/phút, không đủ cho một request B1. | ⚠️ kiểm lại con số |

## 8. Công cụ tiếng Việt và thư viện

| # | Công cụ | Dùng cho | |
|---|---|---|---|
| T1 | **underthesea**: [GitHub undertheseanlp/underthesea](https://github.com/undertheseanlp/underthesea) | Tách từ tiếng Việt cho BM25 (A1). | 📚 |
| T2 | **pyvi**: [GitHub trungtv/pyvi](https://github.com/trungtv/pyvi) | Tách từ, phương án thay thế T1. | 📚 |
| T3 | **rank_bm25**: [GitHub dorianbrown/rank_bm25](https://github.com/dorianbrown/rank_bm25) | Cài đặt BM25. | 📚 |
| T4 | **FlagEmbedding**: [GitHub FlagOpen/FlagEmbedding](https://github.com/FlagOpen/FlagEmbedding) | Chạy bge-m3 và bge-reranker-v2-m3. | 📚 |
| T5 | **python-docx**, **beautifulsoup4**, **pydantic**, **Streamlit** | Parse DOCX/HTML, kiểm schema, demo. | 📚 |
| T6 | Dat Quoc Nguyen, Anh Tuan Nguyen. **PhoBERT: Pre-trained language models for Vietnamese.** Findings of EMNLP 2020. [arXiv:2003.00744](https://arxiv.org/abs/2003.00744) | Chỉ trích nếu nhóm dùng (hiện không có trong pipeline); dùng làm bối cảnh NLP tiếng Việt. | 📚 |

## 9. Nguồn dữ liệu

Người phụ trách: **TV-Dữ liệu**. Ưu tiên DOCX/HTML. PDF chỉ dùng khi có lớp text.

Đã tải đủ 5 cặp vào `data/raw/p1..p5/` ngày 2026-11-22. Mọi file đều có lớp text. Chi tiết từng file (URL, ngày tải, định dạng, mã hóa, chỉnh sửa tay, lưu ý khi parse) ghi ở `data/raw/README.md`.

### Cặp 1 và 2 (Bộ GD&ĐT)

| Văn bản | Nguồn đã dùng | Ghi chú |
|---|---|---|
| QĐ 43/2007/QĐ-BGDĐT (gốc) | [thuvienphapluat.vn](https://thuvienphapluat.vn/van-ban/giao-duc/decision-no-43-2007-qd-bgddt-formal-undergraduate-education-using-academic-credit-system-286614.aspx) | Bản cũ của cặp 2. DOCX. Link là trang bản tiếng Anh, nhưng file tải về từ đó là bản tiếng Việt. |
| TT 57/2012/TT-BGDĐT | [vbpl.vn (.doc)](https://vbpl.vn/TW/Lists/vbpq/Attachments/128406/57.2012.TT.BGDDT%20ngay%2027%2012%202012%20sua%20doi%20quy%20che%20dao%20tao%20dai%20hoc%20cao%20dang%20chinh%20quy%20theo%20tin%20chi.doc) | Không parse. Tự liệt kê các điều bị sửa, dùng làm nhãn tham khảo cho cặp 2. |
| VBHN 17/VBHN-BGDĐT, 15/5/2014 (QĐ 43 + TT 57) | [congbao.chinhphu.vn](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-17-vbhn-bgddt-10296.html) | Bản mới của cặp 2, bản cũ của cặp 1. DOCX, có 12 footnote ghi khoản nào sửa theo TT 57 (nhãn tham khảo cho cặp 2). |
| TT 08/2021/TT-BGDĐT | [congbao.chinhphu.vn](https://congbao.chinhphu.vn/van-ban/thong-tu-so-08-2021-tt-bgddt-33673.html) | Bản mới của cặp 1. DOCX. Điều 2 có đính chính theo Công văn 2684/BGDĐT-GDĐH (2024). |

### Cặp 3–5 (quy chế các trường)

Cặp 3 bắt buộc làm. Cặp 4–5 đã đạt điều kiện (1) của spec mục 6.1 (có lớp text sạch); điều kiện (2) và (3) xét ở cuối tuần 1.

| Cặp | Trường | Bản cũ | Bản mới |
|---|---|---|---|
| 3 | ĐH Sư phạm Hà Nội 2 | [QĐ 1542/QĐ-ĐHSPHN2, 26/7/2023 (PDF)](https://philology.hpu2.edu.vn/public/fileupload/source/quy%20dinh%20dao%20t%E1%BA%A1o%20trinh%20do%20dai%20hoc.pdf) | [QĐ 1548/QĐ-ĐHSPHN2, 21/8/2026 (DOCX)](https://tuyensinh.hpu2.edu.vn/data/file/17/TS2026/Final_Quy%20dinh%20dao%20tao%20dai%20hoc.docx) |
| 4 | ĐH KHTN – ĐHQG-HCM | QĐ 1227/QĐ-KHTN, 12/7/2018: trang 63–77 của [Sổ tay sinh viên 2020 (PDF)](https://hcmus.edu.vn/wp-content/uploads/2020/09/STSV-2020-ONLINE.pdf) | [QĐ 1175/QĐ-KHTN, 24/9/2021 (PDF)](https://www.ctda.hcmus.edu.vn/wp-content/uploads/2023/03/Quy-che-dao-tao-2021.pdf) |
| 5 | ĐH Công nghệ GTVT | [QĐ 2284/QĐ-ĐHCNGTVT, 2021 (DOCX)](https://utt.edu.vn/vn/ct-sv/noi-quy-quy-che/quy-che-dao-tao-trinh-do-dai-hoc-theo-he-thong-tin-chi-cua-truong-dai-hoc-cong-nghe-giao-thong-van-tai-2021-a13820.html) | [QĐ 1710/QĐ-ĐHCNGTVT, 12/3/2024 (PDF)](https://fit.utt.edu.vn/storage/1747365264513k75_-_quy_ch%E1%BA%BE_%C4%90%C3%80o_t%E1%BA%A0o_(final).pdf) |

### Ứng viên đã xem nhưng không dùng

Đa số quy chế trường chỉ có PDF scan (ảnh, không có lớp text), nên không đạt điều kiện (1).

| Trường | Văn bản đã thử | Lý do không dùng |
|---|---|---|
| ĐH Cần Thơ | Quy định công tác học vụ 2021; QĐ 3266/QĐ-ĐHCT (15/8/2024) | Bản 2024 là scan; bản 2021 có lớp OCR hỏng, mất hết dấu tiếng Việt |
| HUIT | QĐ 3020/QĐ-DCT (19/10/2023); [QĐ 3344 (05/9/2025)](https://huit.edu.vn/Images/Documents/N00CT/qd-3344-ngay-05-09-quy-che-dao-tao-dai-hoc-theo-he-thong-tin-chi_last.pdf) | Bản 2025 có text sạch nhưng bản 2023 là scan |
| NEU | QĐ 368/QĐ-ĐHKTQD (12/4/2024); QĐ 712/QĐ-ĐHKTQD (03/6/2025) | Cả hai là scan. Cặp [dự thảo v6 2021](https://www.neu.edu.vn/Resources/Docs/SubDomain/HomePage/ThongBao/2021/2021_5/1/Quy%20ch%E1%BA%BF%20%C4%91%C3%A0o%20t%E1%BA%A1o%20tr%C3%ACnh%20%C4%91%E1%BB%99%20%C4%91%E1%BA%A1i%20h%E1%BB%8Dc%202021%20(v6-xin%20%C3%BD%20ki%E1%BA%BFn%20to%C3%A0n%20tr%C6%B0%E1%BB%9Dng).pdf) / [bản chính thức](https://daotao.neu.edu.vn/Resources/Docs/SubDomain/daotao/NewFolder/Quy%20ch%E1%BA%BF%20%C4%91%C3%A0o%20t%E1%BA%A1o%20tr%C3%ACnh%20%C4%91%E1%BB%99%20%C4%91%E1%BA%A1i%20h%E1%BB%8Dc.pdf) chưa kiểm lớp text |
| UIT | Có dấu vết QĐ 813/QĐ-ĐHCNTT (16/11/2017) [trong một văn bản của UIT](https://student.uit.edu.vn/sites/daa/files/202310/547-qd-dhcntt_30-8-2019_qui_dinh_dao_tao_ngoai_ngu_doi_voi_he_chinh_qui_khoa_2019_0_0.pdf) | Chưa tìm được bản gốc |

Thêm hoặc thay văn bản nào thì ghi vào `data/raw/README.md`: URL, ngày tải, định dạng, có lớp text không, mã hóa ký tự, chỉnh sửa tay.

## 10. Danh sách đọc theo vai trò

| Vai trò | Đọc trước (tuần 1) | Đọc sau |
|---|---|---|
| **Bạn** (Agent + Đánh giá) | R1, R2, G1, G2, E1 | G3, G4, G5, E2, V5, M7 |
| **TV-Dữ liệu** | R1 (phần dữ liệu và taxonomy), mục 9 | R2 (pipeline sinh dữ liệu tổng hợp), V1 |
| **TV-Ghép cặp** | M1, M2, M3, M4 | R1 (tác vụ ghép cấu trúc), V2, M6 |
| **TV-Phân loại** | L1, L2, L4, I3 | L3, I1, I2, R2 |

## 11. Còn thiếu

- Công trình về **tham chiếu chéo trong văn bản pháp luật**, để làm luận cứ cho Reference Resolver. M7 và V5 là ứng viên, cần đọc.
- Công trình về **phát hiện thay đổi / so sánh phiên bản văn bản pháp luật tiếng Việt**: chưa tìm thấy. Nếu sau khi tìm kỹ vẫn không có, báo cáo có thể ghi "chưa tìm thấy công trình tương tự", kèm mô tả cách đã tìm (từ khóa, nguồn, ngày).
- Bài giảng của môn học (RAG, Agentic, Context Engineering, Evaluation): ghi tên buổi và slide khi trích dẫn trong báo cáo.
