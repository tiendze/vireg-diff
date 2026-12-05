"""Locate LLM quotes in the source text (S4). The LLM gives {side, node_id, quote}; code finds positions."""

import unicodedata

from vireg.classify.outputs import QuoteRef
from vireg.schemas import Citation, DocTree, Side


def full_id(tree: DocTree, node_id: str) -> str:
    """'d3/k1', '[d3/k1]', 'old:d3/k1' or 'p1@old/d3/k1' -> '<doc_pair>@<side>/d3/k1' of this tree."""
    node_id = node_id.strip().strip("[]").removeprefix(f"{tree.side}:")
    if "@" in node_id:
        return node_id
    return f"{tree.doc_pair}@{tree.side}/{node_id}"


def locate_quote(tree: DocTree, node_id: str, quote: str) -> tuple[int, int] | None:
    """Absolute (start, end) of the verbatim quote inside node.text, or None."""
    quote = unicodedata.normalize("NFC", quote)
    if not quote.strip():
        return None
    try:
        node = tree.node(full_id(tree, node_id))
    except KeyError:
        return None
    i = node.text.find(quote)
    if i < 0:
        return None
    start = node.span.char_start + i
    return start, start + len(quote)


def to_citations(
    refs: list[QuoteRef], trees: dict[Side, DocTree], allowed_ids: set[str]
) -> list[Citation]:
    """Keep every reference; one that is outside the pair or not verbatim gets -1/-1."""
    out = []
    for ref in refs:
        tree = trees[ref.side]
        nid = full_id(tree, ref.node_id)
        pos = locate_quote(tree, nid, ref.quote) if nid in allowed_ids else None
        start, end = pos or (-1, -1)
        out.append(Citation(side=ref.side, node_id=nid, quote=ref.quote, char_start=start, char_end=end))
    return out


def pair_scope(tree: DocTree, ids: list[str]) -> set[str]:
    """The pair's own nodes and all their descendants: the ids a citation may point to."""
    roots = set(ids)
    return {n.id for n in tree.nodes if n.id in roots or any(n.id.startswith(r + "/") for r in roots)}
