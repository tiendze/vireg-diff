"""Deterministic verifier (S6): check each citation against the source text and relocate the ones that drifted."""

import re
import unicodedata

from vireg.classify.citations import full_id, locate_quote
from vireg.schemas import Citation, DocTree, Side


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
