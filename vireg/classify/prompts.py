"""Prompts for C1 (zero-shot) and C2 (few-shot + CoT).

Every message except the last one is identical across pairs, so vLLM can reuse the prefix cache.
PROMPT_VERSION is part of the system message, so bumping it changes every cache key.
"""

import json
import re
from typing import Literal

from vireg.schemas import DocTree, GoldPair, Node, Pair, short_id

PROMPT_VERSION = "v3"

LABELS_TABLE = """\
| Nhãn | Khi nào dùng |
|---|---|
| MODIFIED_OBLIGATION | HIẾM. Chỉ khi CÙNG một việc đổi mức bắt buộc: câu cũ "phải X" thành câu mới "được/có thể X" (hoặc ngược lại), hoặc thêm/bỏ "không" ngay trước "được/phải". Thêm hay bỏ cả một câu/vế có chữ "phải" là MODIFIED_CONDITION, KHÔNG phải OBLIGATION |
| MODIFIED_SCOPE | ÍT GẶP. Chỉ khi thêm, bớt hoặc đổi NHÓM đối tượng mà quy định áp dụng (một loại người học, một loại chương trình, một loại đơn vị). Thêm/bớt trường hợp, điều kiện, hồ sơ, thủ tục, yêu cầu là MODIFIED_CONDITION. Chỉ đổi tên gọi của cùng đối tượng (sinh viên → người học) là REWORDED |
| MODIFIED_CONDITION | Thêm, bớt hoặc đổi điều kiện áp dụng (khi nào áp dụng) hoặc yêu cầu phải đáp ứng; thêm/bỏ một vế có nội dung quy định; chi tiết bị thay bằng "do cơ sở đào tạo quy định" |
| MODIFIED_DEADLINE | Đổi mốc hoặc khoảng thời gian phải/được làm một việc (thời gian đào tạo, hạn nộp, số tuần), kể cả khi mốc bị bỏ đi |
| MODIFIED_NUMBER | Đổi con số, tỷ lệ, số tín chỉ, điểm, ngưỡng (số không chỉ thời gian) |
| REWORDED | Câu chữ khác nhưng nghĩa pháp lý không đổi; chỉ đổi tên gọi của cùng một thứ |
| MOVED | Giữ nghĩa nhưng đổi số hiệu hoặc vị trí (Điều/Khoản khác số) |
| UNCHANGED | Giống hệt, hoặc chỉ khác chính tả, dấu câu, vị trí dấu thanh (khóa/khoá) |"""

SYSTEM = f"""Bạn là chuyên gia pháp chế, so sánh hai phiên bản của cùng một quy định tiếng Việt.
Phiên bản prompt: {PROMPT_VERSION}.

Bạn nhận một cặp đã ghép sẵn: các đoạn của bản CŨ và các đoạn tương ứng của bản MỚI. Mỗi đoạn có mã
trong ngoặc vuông, ví dụ [d3/k1] là Khoản 1 Điều 3. Hãy cho biết bản mới thay đổi gì về nghĩa pháp lý.

Bộ nhãn:
{LABELS_TABLE}

Quy tắc ghi nhãn:
1. Có thể ghi nhiều nhãn. Nhãn ĐẦU TIÊN là thay đổi quan trọng nhất, theo thứ tự ưu tiên:
   MODIFIED_OBLIGATION > MODIFIED_SCOPE > MODIFIED_CONDITION > MODIFIED_DEADLINE > MODIFIED_NUMBER
   > REWORDED > MOVED.
2. UNCHANGED luôn đứng một mình. Đã có MODIFIED_* thì không ghi thêm REWORDED.
3. MOVED ghi ở CUỐI khi số hiệu Điều/Khoản của hai bên khác nhau (ví dụ [d10/k3] → [d7/k4]).
4. Liệt kê từng chỗ khác nhau trước khi chọn: có ai phải/được làm khác đi, áp dụng cho ai hoặc khi
   nào khác đi thì là MODIFIED_*; chỉ đổi cách diễn đạt thì là REWORDED.
5. Mặc định: thêm, bớt hoặc đổi một yêu cầu, điều kiện, thủ tục phải đáp ứng là MODIFIED_CONDITION.
   Chỉ ghi nhãn có bằng chứng rõ trong câu chữ; thường 1–2 nhãn là đủ.
6. Trước khi ghi MODIFIED_OBLIGATION hoặc MODIFIED_SCOPE, tự kiểm: chỉ ra được cụm từ cũ → mới
   chứng minh đúng định nghĩa ở bảng trên không? Không chỉ ra được thì bỏ nhãn đó. Phân vân giữa
   các nhãn này và MODIFIED_CONDITION thì chọn MODIFIED_CONDITION.

Trích dẫn: mỗi thay đổi chính kèm ít nhất một trích dẫn. "quote" phải là đoạn chép NGUYÊN VĂN, liên
tục, từ thân đoạn có mã "node_id" (không chép mã, không sửa chữ, không thêm "..."), "side" là "old"
hoặc "new". Giải thích ngắn gọn bằng tiếng Việt.
Chỉ trả về một đối tượng JSON đúng khuôn được yêu cầu, không viết gì thêm."""

FORMAT_C1 = (
    'Khuôn JSON: {"labels": [...], "explanation": "...", '
    '"citations": [{"side": "old|new", "node_id": "...", "quote": "..."}]}'
)
FORMAT_C2 = (
    'Khuôn JSON: {"reasoning": "liệt kê từng chỗ khác nhau và suy luận", "labels": [...], '
    '"explanation": "...", "citations": [{"side": "old|new", "node_id": "...", "quote": "..."}]}'
)


def node_header(tree: DocTree, node: Node) -> str:
    """[d3/k1] plus the title of the node or of its nearest titled ancestor, for context."""
    title, parent = node.title, node.parent_id
    while not title and parent is not None:
        p = tree.node(parent)
        title, parent = p.title, p.parent_id
    return f"[{short_id(node.id)}] {title}".rstrip()


def render_side(tree: DocTree, ids: list[str]) -> str:
    nodes = sorted((tree.node(i) for i in ids), key=lambda n: n.span.char_start)
    return "\n\n".join(f"{node_header(tree, n)}\n{n.text}" for n in nodes) or "(không có)"


def user_turn(old_text: str, new_text: str) -> str:
    return f"BẢN CŨ:\n{old_text}\n\nBẢN MỚI:\n{new_text}"


# review notes such as "[Chốt 02/12: ...]" are about the annotation process, not the change itself
_REVIEW_NOTE = re.compile(r"\s*\[(?:Chốt|sửa)[^\]]*\]")
NO_CHANGE = "Hai bản chỉ khác chính tả, dấu câu hoặc vị trí dấu thanh; nghĩa pháp lý không đổi."


def fewshot_answer(gold: GoldPair, method: Literal["c1", "c2"]) -> str:
    """Assistant turn of a few-shot block, built from a dev gold row (human labels and evidence)."""
    evidence = _REVIEW_NOTE.sub("", gold.evidence).strip()
    answer: dict = {}
    if method == "c2":
        answer["reasoning"] = evidence or gold.explanation or NO_CHANGE
    answer["labels"] = [label.value for label in gold.labels]
    answer["explanation"] = gold.explanation or evidence or NO_CHANGE
    answer["citations"] = [
        {"side": c.side, "node_id": short_id(c.node_id), "quote": c.quote} for c in gold.citations
    ]
    return json.dumps(answer, ensure_ascii=False)


def build_messages(
    pair: Pair,
    old: DocTree,
    new: DocTree,
    method: Literal["c1", "c2"],
    fewshot: list[tuple[GoldPair, str, str]] = [],  # noqa: B006 (never mutated)
) -> list[dict]:
    fmt = FORMAT_C2 if method == "c2" else FORMAT_C1
    messages = [{"role": "system", "content": f"{SYSTEM}\n{fmt}"}]
    for gold, old_text, new_text in fewshot:
        messages.append({"role": "user", "content": user_turn(old_text, new_text)})
        messages.append({"role": "assistant", "content": fewshot_answer(gold, method)})
    last = user_turn(render_side(old, pair.old_ids), render_side(new, pair.new_ids))
    messages.append({"role": "user", "content": last})
    return messages
