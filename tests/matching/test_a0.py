from tests.helpers import FIX
from vireg.io import read_jsonl
from vireg.matching.a0 import match_a0
from vireg.parsing.structure import build_tree
from vireg.schemas import Pair


def test_a0_toy_equals_fixture(toy_trees):
    old, new = toy_trees
    expected = read_jsonl(FIX / "pairs_a0.jsonl", Pair)

    pairs = match_a0(old, new, level="dieu")

    assert {pair.pair_id for pair in pairs} == {pair.pair_id for pair in expected}


def test_title_fallback():
    old = build_tree("Điều 7. Khen thưởng\nSinh viên được khen thưởng.", "toy", "old", "old.txt")
    new = build_tree("Điều 8. KHEN THƯỞNG\nSinh viên được khen thưởng.", "toy", "new", "new.txt")

    pairs = match_a0(old, new, level="dieu")

    assert [(pair.old_ids, pair.new_ids) for pair in pairs] == [(["toy@old/d7"], ["toy@new/d8"])]
