import math

import pytest

from tests.helpers import FIX
from vireg.eval.match_metrics import mrr, pair_prf, recall_at_k
from vireg.io import read_jsonl
from vireg.schemas import Candidate, GoldPair, Label, Pair, make_pair_id


def gold(old, new):
    return GoldPair(
        pair_id=make_pair_id(old, new),
        doc_pair="p1",
        old_ids=old,
        new_ids=new,
        labels=[Label.UNCHANGED],
        difficulty="easy",
        has_crossref=False,
        annotator="x",
    )


def pred(old, new, cands=()):
    return Pair(
        pair_id=make_pair_id(old, new),
        doc_pair="p1",
        old_ids=old,
        new_ids=new,
        method="t",
        candidates=[Candidate(old_id=o, new_id=n, score=1.0, rank=r) for o, n, r in cands],
    )


def test_pair_prf_toy_a0():
    m = pair_prf(
        read_jsonl(FIX / "pairs_a0.jsonl", Pair), read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)
    )
    # P = 6 pred pairs, G = 7 gold rows, TP = 5 (only d5 differs)
    assert m["precision"] == pytest.approx(5 / 6)
    assert m["recall"] == pytest.approx(5 / 7)
    assert m["f1"] == pytest.approx(10 / 13)  # 2 * (5/6) * (5/7) / (5/6 + 5/7)


def test_gold_at_rank_two():
    g = [gold(["o1"], ["n1"])]
    p = [pred(["o1"], ["n9"], [("o1", "n9", 1), ("o1", "n1", 2)])]
    assert recall_at_k(p, g) == {"R@1": 0.0, "R@3": 1.0, "R@5": 1.0}
    assert mrr(p, g) == 0.5


def test_recall_keys_follow_ks():
    g = [gold(["o1"], ["n1"])]
    p = [pred(["o1"], ["n9"], [("o1", "n1", 2)])]
    assert recall_at_k(p, g, ks=(2,)) == {"R@2": 1.0}
    assert recall_at_k(p, g, ks=(1,)) == {"R@1": 0.0}


def test_units_merge_split_deleted_and_excluded_rows():
    g = [
        gold(["o1", "o2"], ["n1"]),  # merge: units o1, o2
        gold(["o3"], ["n3", "n4"]),  # split: unit o3, the better rank of n3/n4 wins
        gold(["o4"], []),  # one side empty: no unit
        gold([], ["n5"]),  # one side empty: no unit
        gold(["o5"], ["n6"]),  # no candidates at all: miss
        gold(["o6"], ["n9"]),  # candidate lives only in a DELETED pred pair
    ]
    p = [
        pred(["o1", "o2"], ["n1"], [("o1", "n1", 1), ("o2", "n7", 1), ("o2", "n1", 4)]),
        pred(["o3"], ["n3"], [("o3", "n8", 1), ("o3", "n4", 2), ("o3", "n3", 4)]),
        pred(["o4"], [], [("o4", "n10", 1)]),
        pred(["o6"], [], [("o6", "n9", 2)]),
    ]
    # ranks: o1=1, o2=4, o3=2, o5=miss, o6=2 -> 5 units
    assert recall_at_k(p, g) == {"R@1": pytest.approx(1 / 5), "R@3": pytest.approx(3 / 5),
                                 "R@5": pytest.approx(4 / 5)}  # fmt: skip
    assert mrr(p, g) == pytest.approx((1 + 1 / 4 + 1 / 2 + 0 + 1 / 2) / 5)


def test_candidate_in_two_pred_pairs_takes_smallest_rank():
    g = [gold(["o1"], ["n1"])]
    p = [pred(["o1"], ["n2"], [("o1", "n1", 3)]), pred(["o1"], [], [("o1", "n1", 2)])]
    assert mrr(p, g) == 0.5


def test_no_unit_gives_nan():
    for g in ([], [gold(["o1"], []), gold([], ["n1"])]):
        p = [pred(["o1"], [], [("o1", "n1", 1)])]
        assert all(math.isnan(v) for v in recall_at_k(p, g).values())
        assert math.isnan(mrr(p, g))


def test_pair_prf_empty_gold_gives_nan():
    m = pair_prf([pred(["o1"], ["n1"])], [])
    assert all(math.isnan(v) for v in m.values())


def test_pair_prf_no_overlap_is_zero_without_zero_division():
    g = [gold(["o1"], ["n1"])]
    wrong = pair_prf([pred(["o1"], ["n2"])], g)  # touches o1 so it counts, but is wrong
    assert wrong == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    none = pair_prf([], g)
    assert none == {"precision": 0.0, "recall": 0.0, "f1": 0.0}


def test_pred_pair_on_non_scored_row_does_not_change_precision():
    both = [gold(["o1"], ["n1"]), gold(["o2"], ["n2"])]
    p = [pred(["o1"], ["n1"]), pred(["o2"], ["n9"])]  # second pair is wrong
    assert pair_prf(p, both) == {"precision": 0.5, "recall": 0.5, "f1": 0.5}
    only_first = pair_prf(p, both[:1])  # the wrong pair touches no scored node
    assert only_first == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
