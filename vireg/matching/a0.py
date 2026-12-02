"""A0 baseline for matching units by number and, at article level, title."""

from vireg.annotate.sheet import units
from vireg.schemas import Candidate, DocTree, Node, Pair, make_pair_id, short_id


def match_a0(old: DocTree, new: DocTree, level: str) -> list[Pair]:
    old_units = units(old, level)
    remaining_new = {short_id(node.id): node for node in units(new, level)}
    matches: dict[str, Node] = {}

    for old_node in old_units:
        new_node = remaining_new.pop(short_id(old_node.id), None)
        if new_node is not None:
            matches[old_node.id] = new_node

    if level == "dieu":
        for old_node in old_units:
            title = old_node.title.strip().lower()
            if old_node.id in matches or not title:
                continue
            new_node = next(
                (node for node in remaining_new.values() if node.title.strip().lower() == title),
                None,
            )
            if new_node is not None:
                matches[old_node.id] = remaining_new.pop(short_id(new_node.id))

    pairs = [
        _make_pair(old.doc_pair, old_node, matches.get(old_node.id))
        for old_node in old_units
    ]
    pairs.extend(_make_pair(old.doc_pair, None, node) for node in remaining_new.values())
    return pairs


def _make_pair(doc_pair: str, old_node: Node | None, new_node: Node | None) -> Pair:
    old_ids = [old_node.id] if old_node is not None else []
    new_ids = [new_node.id] if new_node is not None else []
    candidates = []
    if old_node is not None and new_node is not None:
        candidates.append(Candidate(old_id=old_node.id, new_id=new_node.id, score=1.0, rank=1))
    return Pair(
        pair_id=make_pair_id(old_ids, new_ids),
        doc_pair=doc_pair,
        old_ids=old_ids,
        new_ids=new_ids,
        score=1.0 if candidates else None,
        method="a0",
        candidates=candidates,
    )
