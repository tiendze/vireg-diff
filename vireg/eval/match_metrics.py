"""Matching metrics. Callers pass only the gold rows to score; nothing here filters by split."""

from vireg.schemas import GoldPair, Pair

NAN = float("nan")


def _ranks(pred: list[Pair], gold: list[GoldPair]) -> list[int | None]:
    """One entry per (two-sided gold row, old_id): best rank of a gold new_id, or None."""
    best: dict[tuple[str, str], int] = {}
    for p in pred:
        for c in p.candidates:
            key = (c.old_id, c.new_id)
            best[key] = min(c.rank, best.get(key, c.rank))
    return [
        min((best[(o, n)] for n in g.new_ids if (o, n) in best), default=None)
        for g in gold
        if g.old_ids and g.new_ids
        for o in g.old_ids
    ]


def recall_at_k(pred: list[Pair], gold: list[GoldPair], ks=(1, 3, 5)) -> dict[str, float]:
    ranks = _ranks(pred, gold)
    return {
        f"R@{k}": sum(r is not None and r <= k for r in ranks) / len(ranks) if ranks else NAN
        for k in ks
    }


def mrr(pred: list[Pair], gold: list[GoldPair]) -> float:
    ranks = _ranks(pred, gold)
    return sum(1 / r for r in ranks if r is not None) / len(ranks) if ranks else NAN


def pair_prf(pred: list[Pair], gold: list[GoldPair]) -> dict[str, float]:
    if not gold:
        return {"precision": NAN, "recall": NAN, "f1": NAN}
    nodes = {n for g in gold for n in g.old_ids + g.new_ids}
    g_ids = {g.pair_id for g in gold}
    p_ids = {p.pair_id for p in pred if nodes.intersection(p.old_ids + p.new_ids)}
    tp = len(p_ids & g_ids)
    precision = tp / len(p_ids) if p_ids else 0.0
    recall = tp / len(g_ids)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}
