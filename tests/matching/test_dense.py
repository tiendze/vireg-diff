import subprocess
import sys

import numpy as np
import pytest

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


@pytest.mark.skipif(sys.platform != "win32", reason="Windows ACL inheritance")
def test_cached_embedding_inherits_cache_directory_acl(tmp_path):
    cache_path = tmp_path / FakeEmbedder.name
    cache_path.mkdir()
    subprocess.run(
        ["icacls", str(cache_path), "/grant", "*S-1-5-32-545:(OI)(CI)(RX)"],
        check=True,
        capture_output=True,
    )
    embedder = CachedEmbedder(FakeEmbedder(), tmp_path)
    embedder.encode(["cache me"])
    [vector] = list(cache_path.glob("*.npy"))

    acl = subprocess.check_output(["icacls", str(vector)])

    assert b"(I)(RX)" in acl
