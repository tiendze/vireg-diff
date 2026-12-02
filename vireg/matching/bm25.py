"""A1 candidate retrieval using BM25 over the new document."""

from collections.abc import Callable

from vireg.matching import Ranked
from vireg.schemas import Node


def bm25_rank(
    old: list[Node],
    new: list[Node],
    tokenize: Callable[[str], list[str]],
    top_k: int,
    same_chapter: Callable[[Node, Node], bool] | None = None,
) -> Ranked:
    """Return the highest-scoring candidates per old unit, in score order."""
    if not old or not new or top_k <= 0:
        return {node.id: [] for node in old}

    corpus = [tokenize(f"{node.title}\n{node.text}") for node in new]
    if not any(corpus):
        return {node.id: [] for node in old}

    from rank_bm25 import BM25Okapi

    index = BM25Okapi(corpus)
    ranked: Ranked = {}
    for old_node in old:
        query = tokenize(f"{old_node.title}\n{old_node.text}")
        scores = index.get_scores(query)
        candidates = [
            (new_node.id, float(score))
            for new_node, score in zip(new, scores, strict=True)
            if same_chapter is None or same_chapter(old_node, new_node)
        ]
        candidates.sort(key=lambda candidate: candidate[1], reverse=True)
        ranked[old_node.id] = candidates[:top_k]
    return ranked
