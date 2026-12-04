"""A4 reranking of the highest-ranked retrieval candidates."""

from collections.abc import Mapping
from numbers import Real
from typing import Protocol

from vireg.matching import Ranked


class Reranker(Protocol):
    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Return a relevance score for each text pair in input order."""
        ...


class BGEReranker:
    def __init__(self, model: str = "BAAI/bge-reranker-v2-m3", use_fp16: bool = False) -> None:
        self._model_name = model
        self._use_fp16 = use_fp16
        self._model = None

    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        if not pairs:
            return []
        if self._model is None:
            from FlagEmbedding import FlagReranker

            self._model = FlagReranker(self._model_name, use_fp16=self._use_fp16)
        scores = self._model.compute_score([list(pair) for pair in pairs], normalize=True)
        if isinstance(scores, Real):
            return [float(scores)]
        return [float(score) for score in scores]


def rerank(
    ranked: Ranked,
    old_text: Mapping[str, str],
    new_text: Mapping[str, str],
    reranker: Reranker,
    top_k: int,
) -> Ranked:
    """Rescore the first top_k hits per old unit and preserve input order on ties."""
    limit = max(0, top_k)
    selected = [
        (old_id, new_id)
        for old_id, candidates in ranked.items()
        for new_id, _ in candidates[:limit]
    ]
    result: Ranked = {old_id: [] for old_id in ranked}
    if not selected:
        return result

    scores = reranker.score([(old_text[old_id], new_text[new_id]) for old_id, new_id in selected])
    for (old_id, new_id), score in zip(selected, scores, strict=True):
        result[old_id].append((new_id, score))
    for candidates in result.values():
        candidates.sort(key=lambda candidate: candidate[1], reverse=True)
    return result
