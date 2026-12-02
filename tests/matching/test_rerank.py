from difflib import SequenceMatcher

from vireg.matching.rerank import rerank


class FakeReranker:
    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        return [SequenceMatcher(None, old, new).ratio() for old, new in pairs]


def test_rerank_rescores_only_the_top_candidates():
    ranked = {"o": [("a", 0.8), ("b", 0.7), ("outside-top-k", 0.6)], "empty": []}
    query = "Sinh viên đăng ký học phần."
    old_text = {"o": query}
    new_text = {"a": "Học bổng", "b": query}

    result = rerank(ranked, old_text, new_text, FakeReranker(), top_k=2)

    assert result["empty"] == []
    assert [candidate_id for candidate_id, _ in result["o"]] == ["b", "a"]
    assert result["o"][0] == ("b", 1.0)
    assert result["o"][1][1] < result["o"][0][1]
