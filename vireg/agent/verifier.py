"""Deterministic verifier (S6): check each citation against the source text and relocate the ones that drifted."""

import re
import unicodedata
from typing import TYPE_CHECKING

from pydantic import BaseModel

from vireg.classify.citations import full_id, locate_quote, pair_scope
from vireg.schemas import Change, Citation, DocTree, Label, Side, short_id

if TYPE_CHECKING:
    from vireg.llm.client import LLMClient


class QuoteRepair(BaseModel):
    quote: str


def citation_ok(c: Citation, trees: dict[Side, DocTree]) -> bool:
    """Same definition of valid as eval.metrics.citation_accuracy."""
    return c.char_start >= 0 and bool(c.quote) and trees[c.side].text[c.char_start : c.char_end] == c.quote


def relocate(c: Citation, trees: dict[Side, DocTree]) -> Citation | None:
    """Find the quote in c.node_id, ignoring whitespace differences; None if it is not in that node."""
    tree = trees[c.side]
    nid = full_id(tree, c.node_id)
    pos = locate_quote(tree, nid, c.quote)
    if pos is None:
        pos = _locate_loose(tree, nid, c.quote)
    if pos is None:
        return None
    start, end = pos
    return c.model_copy(update={"node_id": nid, "quote": tree.text[start:end], "char_start": start, "char_end": end})


def _locate_loose(tree: DocTree, node_id: str, quote: str) -> tuple[int, int] | None:
    needle = " ".join(unicodedata.normalize("NFC", quote).split())
    if not needle:
        return None
    try:
        node = tree.node(node_id)
    except KeyError:
        return None
    # collapse each whitespace run of node.text to one space, remembering where each kept char came from
    chars: list[str] = []
    origin: list[int] = []
    for m in re.finditer(r"\s+|\S", node.text):
        chars.append(" " if m.group().isspace() else m.group())
        origin.append(m.start())
    i = "".join(chars).find(needle)
    if i < 0:
        return None
    start = node.span.char_start + origin[i]
    end = node.span.char_start + origin[i + len(needle) - 1] + 1
    return start, end


def _repair_messages(change: Change, c: Citation, body: str) -> list[dict]:
    prompt = (
        f"Nhận định về thay đổi: {change.explanation}\n"
        f"Trích dẫn cũ (không khớp nguyên văn): {c.quote}\n"
        f"Thân node:\n{body}\n\n"
        "Hãy trích NGUYÊN VĂN từ thân node câu ngắn nhất chứng minh nhận định trên. "
        'Chỉ trả về JSON {"quote": "..."}.'
    )
    return [
        {"role": "system", "content": "Bạn trích dẫn nguyên văn từ văn bản quy định tiếng Việt, không diễn đạt lại."},
        {"role": "user", "content": prompt},
    ]


def verify_changes(changes: list[Change], trees: dict[Side, DocTree], client: "LLMClient") -> list[Change]:
    """Keep valid citations, relocate drifted ones, and ask the LLM (one batch) to re-quote the rest.
    Citations that cannot be fixed are dropped and noted. Labels never change; inputs are not mutated."""
    out = [c.model_copy(deep=True) for c in changes]
    # slots[i][j] is the final citation, or None when dropped; todo holds (i, j, node body) still to repair
    slots: list[list[Citation | None]] = []
    todo: list[tuple[int, int, str]] = []
    for i, ch in enumerate(out):
        scope = pair_scope(trees["old"], ch.old_ids) | pair_scope(trees["new"], ch.new_ids)
        row: list[Citation | None] = []
        for j, c in enumerate(ch.citations):
            tag = f"{c.side}:{short_id(c.node_id)}"
            if citation_ok(c, trees):
                row.append(c)
                continue
            nid = full_id(trees[c.side], c.node_id)
            try:
                body = trees[c.side].node(nid).text
            except KeyError:  # no such node: nothing to quote from
                row.append(None)
                ch.verify_notes.append(f"dropped citation {tag}")
                continue
            if nid not in scope:  # a broken citation may only be fixed inside the pair
                row.append(None)
                ch.verify_notes.append(f"dropped citation {tag}: outside pair")
                continue
            fixed = relocate(c, trees)
            if fixed is not None and citation_ok(fixed, trees):
                row.append(fixed)
                ch.verify_notes.append(f"relocated citation {tag}")
            else:
                row.append(c)
                todo.append((i, j, body))
        slots.append(row)
    if todo:
        items = [
            (_repair_messages(out[i], out[i].citations[j], body), QuoteRepair) for i, j, body in todo
        ]
        for (i, j, _), (parsed, log) in zip(todo, client.complete_batch(items)):
            ch, c = out[i], out[i].citations[j]
            tag = f"{c.side}:{short_id(c.node_id)}"
            ch.llm_calls.append(log.cache_key)
            fixed = None
            if parsed is None:
                ch.verify_notes.append(f"dropped citation {tag}: {log.error}")
            else:
                fixed = relocate(c.model_copy(update={"quote": parsed.quote, "char_start": -1, "char_end": -1}), trees)
                if fixed is not None and citation_ok(fixed, trees):
                    ch.verify_notes.append(f"repaired citation {tag}")
                else:
                    fixed = None
                    ch.verify_notes.append(f"dropped citation {tag}")
            slots[i][j] = fixed
    for ch, row in zip(out, slots):
        ch.citations = [c for c in row if c is not None]
        if not ch.citations and ch.labels and ch.labels[0] is not Label.UNCHANGED:
            ch.verify_notes.append("unsupported")
    return out
