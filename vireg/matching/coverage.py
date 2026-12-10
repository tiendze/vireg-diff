"""Refine disjoint A4 pairs using overlap of clause text."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from functools import cache
from itertools import combinations, pairwise
from math import log, sqrt
from typing import TYPE_CHECKING, NamedTuple

from vireg.matching import Ranked
from vireg.matching.assemble import make_pair
from vireg.schemas import Node, Pair

if TYPE_CHECKING:
    from vireg.config import CoverageWeighting

_Members = tuple[str, ...]
_PairKey = tuple[_Members, _Members]
_Proposal = tuple[float, float, _PairKey, _PairKey]
_MAX_GROUP = 5
_SHORTLIST = 8


class _Overlap(NamedTuple):
    f1: float
    center: float
    members: float


def refine_pairs(
    doc_pair: str,
    old: list[Node],
    new: list[Node],
    ranked: Ranked,
    baseline: list[Pair],
    top_k: int,
    *,
    weighting: CoverageWeighting = "uniform",
) -> list[Pair]:
    """Reconsider A4 splits and merges without changing the candidate rankings."""
    old_edges = {old_id: dict(candidates[:top_k]) for old_id, candidates in ranked.items()}
    new_edges: dict[str, dict[str, float]] = defaultdict(dict)
    for old_id, candidates in old_edges.items():
        for new_id, score in candidates.items():
            new_edges[new_id][old_id] = score

    baseline_keys = [(tuple(sorted(p.old_ids)), tuple(sorted(p.new_ids))) for p in baseline]
    owners = {node_id: pair for pair in baseline_keys for side in pair for node_id in side}
    measure = _content_overlap([*old, *new], weighting=weighting)
    proposals: list[_Proposal] = []
    for current in baseline_keys:
        for side, (members, edges) in enumerate(zip(current, (old_edges, new_edges))):
            if len(members) != 1 or len(current[1 - side]) > _MAX_GROUP:
                continue
            center = members[0]
            incumbent = current[1 - side]
            scores = {
                member: score
                for member, score in edges.get(center, {}).items()
                if member in incumbent or not owners[member][side]
            }
            for gain, f1, group in _alternatives(center, incumbent, scores, measure):
                target = (members, group) if side == 0 else (group, members)
                proposals.append((gain, f1, current, target))

    selected = _apply_proposals(baseline_keys, proposals, owners)
    old_order, new_order = ({node.id: i for i, node in enumerate(side)} for side in (old, new))
    groups = [
        (sorted(old_ids, key=old_order.__getitem__), sorted(new_ids, key=new_order.__getitem__))
        for old_ids, new_ids in selected
    ]
    groups.sort(
        key=lambda group: (False, old_order[group[0][0]])
        if group[0]
        else (True, new_order[group[1][0]])
    )
    return [
        make_pair(doc_pair, old_ids, new_ids, ranked, "a4", top_k) for old_ids, new_ids in groups
    ]


def _content_overlap(
    nodes: list[Node], *, weighting: CoverageWeighting = "uniform"
) -> Callable[[str, _Members], _Overlap]:
    counts: dict[str, Counter[tuple[str, ...]]] = {}
    for node in nodes:
        tokens = re.findall(r"[^\W_]+", node.text.casefold())
        grams = Counter((token,) for token in tokens)
        bigrams = Counter(pairwise(tokens))
        grams.update({bigram: 2 * count for bigram, count in bigrams.items()})
        counts[node.id] = grams

    weights = None
    if weighting == "sqrt_idf":
        document_frequency = Counter(term for grams in counts.values() for term in grams)
        weights = {
            term: sqrt(1 + log((1 + len(nodes)) / (1 + frequency)))
            for term, frequency in document_frequency.items()
        }

    def mass(terms: Counter[tuple[str, ...]]) -> float:
        if weights is None:
            return terms.total()
        return sum(count * weights[term] for term, count in terms.items())

    @cache
    def group_counts(group: _Members) -> tuple[Counter[tuple[str, ...]], float]:
        terms: Counter[tuple[str, ...]] = Counter()
        for member in group:
            terms.update(counts[member])
        return terms, mass(terms)

    @cache
    def measure(center: str, group: _Members) -> _Overlap:
        left, left_size = group_counts((center,))
        right, right_size = group_counts(group)
        shared = mass(left & right)
        if not shared:
            return _Overlap(0.0, 0.0, 0.0)
        return _Overlap(2 * shared / (left_size + right_size), shared / left_size, shared / right_size)

    return measure


def _alternatives(
    center: str,
    incumbent: _Members,
    scores: dict[str, float],
    measure: Callable[[str, _Members], _Overlap],
) -> Iterator[tuple[float, float, _Members]]:
    def quality(members: _Members) -> _Overlap:
        return measure(center, members)

    available = sorted(scores, key=lambda n: (quality((n,)).f1, scores[n]), reverse=True)
    shortlist = sorted(set(available[:_SHORTLIST]).union(incumbent))
    current_f1 = quality(incumbent).f1
    best_single = max((quality((n,)).f1 for n in shortlist), default=0.0)
    minimum_size = 1 if len(incumbent) > 1 else 2

    for size in range(minimum_size, min(_MAX_GROUP, len(shortlist)) + 1):
        for group in combinations(shortlist, size):
            if group == incumbent or (len(incumbent) == 1 and incumbent[0] not in group):
                continue
            overlap = quality(group)
            if overlap.f1 < 0.28 or overlap.f1 - current_f1 < 0.05:
                continue
            if not incumbent and max(scores[n] for n in group) < 0.90:
                continue
            if size > 1 and (
                overlap.f1 - best_single < 0.04
                or any(
                    quality((n,)).members < 0.20
                    or overlap.center - quality(tuple(m for m in group if m != n)).center < 0.06
                    for n in group
                )
            ):
                continue
            yield overlap.f1 - (current_f1 if incumbent else best_single), overlap.f1, group


def _apply_proposals(
    baseline: list[_PairKey], proposals: list[_Proposal], owners: dict[str, _PairKey]
) -> set[_PairKey]:
    selected = set(baseline)
    changed: set[str] = set()
    for _, _, previous, proposed in sorted(proposals, reverse=True):
        involved = set(previous[0] + previous[1] + proposed[0] + proposed[1])
        if changed & involved:
            continue
        selected.difference_update(owners[node] for node in involved)
        selected.add(proposed)
        selected.update(((node,), ()) for node in set(previous[0]) - set(proposed[0]))
        selected.update(((), (node,)) for node in set(previous[1]) - set(proposed[1]))
        changed.update(involved)
    return selected

