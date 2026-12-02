import numpy as np

from tests.matching.fakes import FakeEmbedder
from vireg.matching.dense import CachedEmbedder, dense_rank


def test_dense_rank_returns_highest_scoring_candidates_first(toy_trees):
    old, new = toy_trees
    ranked = dense_rank(old.nodes_at("dieu"), new.nodes_at("dieu"), FakeEmbedder(), top_k=2)

    best_id, best_score = ranked["toy@old/d6"][0]
    assert best_id == "toy@new/d6"
    assert 0 < best_score < 1
    for candidates in ranked.values():
        assert len(candidates) == 2
        assert candidates[0][1] >= candidates[1][1]


def test_cached_embedder_reuses_saved_vectors_in_input_order(tmp_path):
    inner = FakeEmbedder()
    CachedEmbedder(inner, tmp_path).encode(["nghỉ học", "học bổng"])
    texts = ["học bổng", "đăng ký", "nghỉ học"]

    vectors = CachedEmbedder(inner, tmp_path).encode(texts)

    assert inner.calls == [["nghỉ học", "học bổng"], ["đăng ký"]]
    np.testing.assert_allclose(vectors, FakeEmbedder().encode(texts))
