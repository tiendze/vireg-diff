"""Turn ranked matching candidates into disjoint pairs."""

from collections import defaultdict

from vireg.matching import Ranked
from vireg.schemas import Candidate, Pair, make_pair_id


def assemble_pairs(
    doc_pair: str,
    old_ids: list[str],
    new_ids: list[str],
    ranked: Ranked,
    threshold: float | None,
    method: str,
    top_k: int,
) -> list[Pair]:
    """Assemble rank-1 claims and allow a single extra candidate for a split."""
    claims: dict[str, list[str]] = defaultdict(list)
    first_choices: dict[str, str] = {}
    highest_scores: dict[str, tuple[str, float]] = {}

    for old_id in old_ids:
        candidates = ranked.get(old_id, [])
        for new_id, score in candidates:
            previous = highest_scores.get(new_id)
            # On ties, keep the first old unit in document order.
            if previous is None or score > previous[1]:
                highest_scores[new_id] = (old_id, score)
        if candidates:
            best_id, score = candidates[0]
            if threshold is None or score >= threshold:
                first_choices[old_id] = best_id
                claims[best_id].append(old_id)

    pairs = []
    used_new: set[str] = set()
    for old_id in old_ids:
        best_id = first_choices.get(old_id)
        if best_id is None:
            pairs.append(_make_pair(doc_pair, [old_id], [], ranked, method, top_k))
            continue

        group = claims[best_id]
        if old_id != group[0]:
            continue

        targets = [best_id]
        candidates = ranked[old_id]
        if len(group) == 1 and len(candidates) > 1:
            second_id, score = candidates[1]
            if (
                second_id not in claims
                and highest_scores[second_id][0] == old_id
                and (threshold is None or score >= threshold)
            ):
                targets.append(second_id)
        used_new.update(targets)
        pairs.append(_make_pair(doc_pair, group, targets, ranked, method, top_k))

    pairs.extend(
        _make_pair(doc_pair, [], [new_id], ranked, method, top_k)
        for new_id in new_ids
        if new_id not in used_new
    )
    return pairs


def _make_pair(
    doc_pair: str,
    old_ids: list[str],
    new_ids: list[str],
    ranked: Ranked,
    method: str,
    top_k: int,
) -> Pair:
    candidates = [
        Candidate(old_id=old_id, new_id=new_id, score=score, rank=rank)
        for old_id in old_ids
        for rank, (new_id, score) in enumerate(ranked.get(old_id, [])[:max(0, top_k)], start=1)
    ]
    # Every matched old unit contributes its first choice, its highest-scoring component.
    score = max(ranked[old_id][0][1] for old_id in old_ids) if old_ids and new_ids else None
    return Pair(
        pair_id=make_pair_id(old_ids, new_ids),
        doc_pair=doc_pair,
        old_ids=old_ids,
        new_ids=new_ids,
        score=score,
        method=method,
        candidates=candidates,
    )
