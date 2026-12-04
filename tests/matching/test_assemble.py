from vireg.matching.assemble import assemble_pairs
from vireg.schemas import Candidate


def test_one_to_one():
    pairs = assemble_pairs("toy", ["o"], ["n"], {"o": [("n", 0.8)]}, 0.8, "a4", 5)

    assert len(pairs) == 1
    pair = pairs[0]
    assert (pair.pair_id, pair.doc_pair, pair.method, pair.score) == ("o|n", "toy", "a4", 0.8)
    assert pair.candidates == [Candidate(old_id="o", new_id="n", score=0.8, rank=1)]


def test_merge_two_old_one_new():
    ranked = {"o1": [("n", 0.8)], "o2": [("n", 0.9)], "o3": [("m", 0.7)]}
    pairs = assemble_pairs("toy", ["o2", "o3", "o1"], ["n", "m"], ranked, 0.5, "a4", 1)

    assert [pair.pair_id for pair in pairs] == ["o1+o2|n", "o3|m"]
    assert pairs[0].old_ids == ["o2", "o1"]
    assert pairs[0].score == 0.9
    assert [(candidate.old_id, candidate.rank) for candidate in pairs[0].candidates] == [
        ("o2", 1), ("o1", 1)
    ]


def test_split_one_old_two_new():
    ranked = {"o": [("n1", 0.9), ("n2", 0.8), ("n3", 0.7)]}
    pairs = assemble_pairs("toy", ["o"], ["n1", "n2", "n3"], ranked, 0.5, "a4", 3)

    assert [pair.pair_id for pair in pairs] == ["o|n1+n2", "-|n3"]
    assert [candidate.rank for candidate in pairs[0].candidates] == [1, 2, 3]


def test_split_target_goes_to_highest_scoring_old_unit():
    ranked = {"o1": [("n1", 0.9), ("n3", 0.6)], "o2": [("n2", 0.95), ("n3", 0.8)]}
    pairs = assemble_pairs("toy", ["o1", "o2"], ["n1", "n2", "n3"], ranked, 0.5, "a4", 2)

    assert [pair.pair_id for pair in pairs] == ["o1|n1", "o2|n2+n3"]


def test_below_threshold_is_deleted_and_keeps_candidates():
    ranked = {"o": [("n1", 0.4), ("n2", 0.3)]}
    pairs = assemble_pairs("toy", ["o"], ["n1", "n2"], ranked, 0.5, "a4", 1)

    deleted = pairs[0]
    assert deleted.pair_id == "o|-"
    assert deleted.score is None
    assert deleted.candidates == [Candidate(old_id="o", new_id="n1", score=0.4, rank=1)]


def test_unused_new_is_added_in_document_order():
    ranked = {"o": [("n2", 0.9), ("n1", 0.4)]}
    pairs = assemble_pairs("toy", ["o"], ["n3", "n2", "n1"], ranked, 0.5, "a4", 5)

    assert [pair.pair_id for pair in pairs] == ["o|n2", "-|n3", "-|n1"]
    assert all(not pair.candidates and pair.score is None for pair in pairs[1:])


def test_none_threshold_pairs_everything_with_candidates():
    ranked = {"o1": [("n1", -0.6), ("n2", -0.8)]}
    pairs = assemble_pairs("toy", ["o1", "o2"], ["n1", "n2"], ranked, None, "a1", 2)

    assert [pair.pair_id for pair in pairs] == ["o1|n1+n2", "o2|-"]
    assert pairs[0].score == -0.6
