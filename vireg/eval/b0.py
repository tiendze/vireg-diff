"""Heuristic classifier B0, reused as C0: pure rules, no LLM."""

import re
from collections import Counter

from vireg.schemas import Change, Citation, DocTree, Label, Node, Pair, short_id

NUMBER = re.compile(r"\d+(?:[.,]\d+)?%?")
# longest phrase first; finditer is non-overlapping, so "không được" never also counts "được"
OBLIGATION = re.compile(r"(?<!\w)(?:không được|có thể|phải|được)(?!\w)", re.IGNORECASE)


def side_nodes(tree: DocTree, ids: list[str]) -> list[Node]:
    """Nodes of one side in document order."""
    return sorted((tree.node(i) for i in ids), key=lambda n: n.span.char_start)


def side_text(nodes: list[Node]) -> str:
    return "\n".join(n.text for n in nodes)


def _chapter(tree: DocTree, node: Node) -> str | None:
    parent_id = node.parent_id
    while parent_id is not None:
        parent = tree.node(parent_id)
        if parent.level == "chuong":
            return short_id(parent.id)
        parent_id = parent.parent_id
    return None


def same_position(old: DocTree, old_nodes: list[Node], new: DocTree, new_nodes: list[Node]) -> bool:
    """Same article numbers and same enclosing chapters."""
    same_numbers = sorted(short_id(n.id) for n in old_nodes) == sorted(
        short_id(n.id) for n in new_nodes
    )
    return same_numbers and [_chapter(old, n) for n in old_nodes] == [
        _chapter(new, n) for n in new_nodes
    ]


def _obligations(text: str) -> Counter:
    return Counter(m.group().lower() for m in OBLIGATION.finditer(text))


def _label(pair: Pair, old: DocTree, new: DocTree, old_nodes, new_nodes) -> Label:
    if not pair.old_ids:
        return Label.ADDED
    if not pair.new_ids:
        return Label.DELETED
    old_text, new_text = side_text(old_nodes), side_text(new_nodes)
    if old_text == new_text:  # ratio = 1
        return Label.UNCHANGED if same_position(old, old_nodes, new, new_nodes) else Label.MOVED
    if Counter(NUMBER.findall(old_text)) != Counter(NUMBER.findall(new_text)):
        return Label.MODIFIED_NUMBER
    if _obligations(old_text) != _obligations(new_text):
        return Label.MODIFIED_OBLIGATION
    return Label.REWORDED


def heuristic_change(pair: Pair, old: DocTree, new: DocTree, method: str = "c0") -> Change:
    old_nodes = side_nodes(old, pair.old_ids)
    new_nodes = side_nodes(new, pair.new_ids)
    citations = [
        Citation(
            side=tree.side,
            node_id=n.id,
            quote=n.text,
            char_start=n.span.char_start,
            char_end=n.span.char_end,
        )
        for tree, nodes in ((old, old_nodes), (new, new_nodes))
        for n in nodes
        if n.text
    ]
    return Change(
        pair_id=pair.pair_id,
        doc_pair=pair.doc_pair,
        old_ids=pair.old_ids,
        new_ids=pair.new_ids,
        labels=[_label(pair, old, new, old_nodes, new_nodes)],
        citations=citations,
        method=method,
    )
