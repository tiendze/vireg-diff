import pytest

from vireg.matching.bm25 import bm25_rank
from vireg.matching.tokenize import tokenize_vi


def test_tokenize_vi_keeps_vietnamese_compounds_and_drops_punctuation():
    pytest.importorskip("pyvi")

    tokens = tokenize_vi("Sinh viên phải đăng ký!")

    assert "sinh_viên" in tokens
    assert "!" not in tokens


def test_bm25_ranks_matching_article_first(toy_trees):
    pytest.importorskip("rank_bm25")

    old, new = toy_trees
    old_nodes = old.nodes_at("dieu")
    new_nodes = new.nodes_at("dieu")

    ranked = bm25_rank(old_nodes, new_nodes, str.split, top_k=5)

    hits = ranked["toy@old/d6"]
    assert hits[0][0] == "toy@new/d6"
    scores = dict(bm25_rank(old_nodes, new_nodes, str.split, top_k=6)["toy@old/d6"])
    assert scores["toy@new/d6"] > scores["toy@new/d5"]
    for candidates in ranked.values():
        assert len(candidates) == 5
        assert [score for _, score in candidates] == sorted(
            (score for _, score in candidates), reverse=True
        )
