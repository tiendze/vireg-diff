from tests.helpers import FIX
from vireg.io import read_jsonl
from vireg.schemas import Change, GoldPair, Pair, make_pair_id


def test_span_invariant(toy_trees):
    for t in toy_trees:
        for n in t.nodes:
            assert t.text[n.span.char_start:n.span.char_end] == n.text


def test_parent_and_ids(toy_trees):
    old, _ = toy_trees
    assert old.node("toy@old/d3/k1").parent_id == "toy@old/d3"
    assert old.node("toy@old/d3").parent_id == "toy@old/c2"
    assert old.node("toy@old/d4").refs == ["toy@old/d3/k1"]


def test_gold_pair_ids_consistent():
    for g in read_jsonl(FIX / "gold_pairs.jsonl", GoldPair):
        assert g.pair_id == make_pair_id(g.old_ids, g.new_ids)


def test_fixture_numbers(toy_trees):
    old, new = toy_trees
    trees = {"old": old, "new": new}

    pairs = read_jsonl(FIX / "pairs_a0.jsonl", Pair)
    assert len(pairs) == 6
    assert all(p.method == "a0" for p in pairs)
    assert {p.pair_id for p in pairs} == {
        make_pair_id([f"toy@old/d{i}"], [f"toy@new/d{i}"]) for i in range(1, 7)
    }

    gold = read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)
    changes = read_jsonl(FIX / "changes_sample.jsonl", Change)
    assert [c.pair_id for c in changes] == [g.pair_id for g in gold]

    citations = [c for ch in changes for c in ch.citations]
    assert len(citations) == 8
    unlocated = [c for c in citations if (c.char_start, c.char_end) == (-1, -1)]
    assert len(unlocated) == 1
    for c in citations:
        if c in unlocated:
            continue
        assert trees[c.side].text[c.char_start:c.char_end] == c.quote

    assert sum(g.split == "dev" for g in gold) == 3
    assert sum(g.split == "test" for g in gold) == 4
