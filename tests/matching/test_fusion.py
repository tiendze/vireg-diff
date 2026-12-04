import pytest

from vireg.matching.fusion import rrf_fuse


def test_rrf_equal_rank_contributions_have_equal_scores():
    bm25 = {"o": [("a", 10.0), ("b", 2.0)]}
    dense = {"o": [("b", 0.9), ("a", 0.8)]}

    candidates = rrf_fuse([bm25, dense])["o"]

    assert [candidate_id for candidate_id, _ in candidates] == ["a", "b"]
    expected = 1 / 61 + 1 / 62
    assert [score for _, score in candidates] == pytest.approx([expected, expected])


def test_rrf_boosts_shared_candidate_and_limits_top_k():
    bm25 = {"o": [("a", 10.0), ("b", 2.0)], "bm25-only": [("b", 0.5)]}
    dense = {"o": [("a", 0.9), ("c", 0.8)], "dense-only": [("c", 0.7)]}

    ranked = rrf_fuse([bm25, dense], k=10, top_k=1)

    assert {old_id: [candidate_id for candidate_id, _ in hits] for old_id, hits in ranked.items()} == {
        "o": ["a"],
        "bm25-only": ["b"],
        "dense-only": ["c"],
    }
    assert ranked["o"][0][1] == pytest.approx(2 / 11)
