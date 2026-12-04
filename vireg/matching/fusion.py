"""A3 candidate retrieval using Reciprocal Rank Fusion."""

from collections import defaultdict

from vireg.matching import Ranked


def rrf_fuse(rankings: list[Ranked], k: int = 60, top_k: int = 5) -> Ranked:
    """Fuse ordered rankings using one-based ranks, breaking ties by candidate ID."""
    if k < 0:
        raise ValueError("k must be non-negative")

    scores: dict[str, defaultdict[str, float]] = {}
    for ranking in rankings:
        for old_id, candidates in ranking.items():
            totals = scores.setdefault(old_id, defaultdict(float))
            for rank, (new_id, _) in enumerate(candidates, start=1):
                totals[new_id] += 1 / (k + rank)

    return {
        old_id: sorted(totals.items(), key=lambda item: (-item[1], item[0]))[:max(0, top_k)]
        for old_id, totals in scores.items()
    }
