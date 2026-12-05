"""B1 baseline: both whole documents in one prompt, the LLM lists every change itself (FR-17)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vireg.annotate.sheet import units
from vireg.classify.citations import full_id, pair_scope, to_citations
from vireg.classify.llm_classify import normalize_labels, renumbered
from vireg.classify.outputs import B1Output
from vireg.classify.prompts import LABELS_TABLE, PROMPT_VERSION, node_header
from vireg.schemas import Change, DocTree, Label, Level, Pair, make_pair_id

if TYPE_CHECKING:
    from vireg.llm.client import LLMClient

B1_SYSTEM = f"""Bạn là chuyên gia pháp chế, so sánh hai phiên bản của cùng một quy định tiếng Việt.
Phiên bản prompt: b1-{PROMPT_VERSION}.

Bạn nhận TOÀN BỘ bản cũ và bản mới. Mỗi đoạn có mã, ví dụ [old:d3/k1] là Khoản 1 Điều 3 bản cũ.
Hãy liệt kê MỌI thay đổi: mỗi mục ghép các đoạn cũ với các đoạn mới tương ứng (mã không kèm tiền tố
old:/new:, ví dụ "d3/k1"), kèm nhãn. Đoạn chỉ có ở bản mới: old_ids rỗng, nhãn ADDED. Đoạn chỉ có ở bản
cũ: new_ids rỗng, nhãn DELETED. Mỗi đoạn ADDED hoặc DELETED là MỘT mục riêng. KHÔNG liệt kê đoạn giữ
nguyên.

Bộ nhãn (thêm ADDED, DELETED):
{LABELS_TABLE}

Nhãn đầu tiên là thay đổi quan trọng nhất. Giải thích tối đa 15 từ. Mỗi mục tối đa một trích dẫn
ngắn, chép NGUYÊN VĂN từ đoạn có mã node_id, side là "old" hoặc "new".
Chỉ trả về JSON: {{"changes": [{{"old_ids": [...], "new_ids": [...], "labels": [...],
"explanation": "...", "citations": [{{"side": "...", "node_id": "...", "quote": "..."}}]}}]}}"""


def render_doc(tree: DocTree, level: Level) -> str:
    return "\n\n".join(
        f"{node_header(tree, n).replace('[', f'[{tree.side}:', 1)}\n{n.text}" for n in units(tree, level)
    )


def build_b1_messages(old: DocTree, new: DocTree, level: Level) -> list[dict]:
    body = f"BẢN CŨ:\n{render_doc(old, level)}\n\nBẢN MỚI:\n{render_doc(new, level)}"
    return [{"role": "system", "content": B1_SYSTEM}, {"role": "user", "content": body}]


def _expand(tree: DocTree, ids: list[str], level: Level) -> list[str]:
    """An id above `level` (a whole Điều) becomes its units, so it can match one-unit gold rows."""
    unit_ids = {n.id for n in units(tree, level)}
    out = []
    for i in ids:
        below = [u for u in unit_ids if u.startswith(i + "/")]
        out += sorted(below) if i not in unit_ids and below else [i]
    return out


def run_b1(old: DocTree, new: DocTree, level: Level, client: LLMClient) -> list[Change]:
    parsed, log = client.complete(build_b1_messages(old, new, level), B1Output)
    if parsed is None:
        return [
            Change(
                pair_id="b1-error",
                doc_pair=old.doc_pair,
                old_ids=[],
                new_ids=[],
                labels=[],
                llm_calls=[log.cache_key],
                method="b1",
                error=log.error,
            )
        ]
    known = {n.id for t in (old, new) for n in t.nodes}
    trees = {"old": old, "new": new}
    items = []
    for item in parsed.changes:
        old_ids = _expand(old, sorted({full_id(old, i) for i in item.old_ids}), level)
        new_ids = _expand(new, sorted({full_id(new, i) for i in item.new_ids}), level)
        if old_ids and new_ids:
            items.append((item, old_ids, new_ids))
        else:  # gold has one row per added/deleted unit
            items += [(item, [i], []) for i in old_ids] + [(item, [], [i]) for i in new_ids]
    out = []
    for item, old_ids, new_ids in items:
        unknown = [i for i in old_ids + new_ids if i not in known]
        if not old_ids:
            labels = [Label.ADDED]
        elif not new_ids:
            labels = [Label.DELETED]
        else:
            pair = Pair(pair_id="", doc_pair=old.doc_pair, old_ids=old_ids, new_ids=new_ids, method="b1")
            raw = [x for x in item.labels if x not in ("ADDED", "DELETED")]
            labels = normalize_labels(raw, renumbered(pair))
        allowed = set()
        if not unknown:
            allowed = pair_scope(old, old_ids) | pair_scope(new, new_ids)
        out.append(
            Change(
                pair_id=make_pair_id(old_ids, new_ids),
                doc_pair=old.doc_pair,
                old_ids=old_ids,
                new_ids=new_ids,
                labels=labels,
                explanation=item.explanation,
                citations=to_citations(item.citations, trees, allowed),
                llm_calls=[log.cache_key],
                method="b1",
                error=f"b1: unknown id {', '.join(unknown)}" if unknown else log.error,
            )
        )
    return out
