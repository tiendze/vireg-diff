import json
from difflib import SequenceMatcher

import pytest

from tests.helpers import ROOT
from tests.matching.fakes import FakeEmbedder
from vireg.cli import main
from vireg.io import read_jsonl
from vireg.matching import stage
from vireg.schemas import Pair


class FakeReranker:
    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        return [SequenceMatcher(None, old, new).ratio() for old, new in pairs]


@pytest.mark.parametrize("method", ["a0", "a1", "a2", "a3", "a4"])
def test_match_cli_writes_rankings_and_disjoint_pairs(method, toy_paths, monkeypatch):
    if method in {"a1", "a3", "a4"}:
        pytest.importorskip("rank_bm25")

    embedder = FakeEmbedder()
    monkeypatch.setattr(stage, "make_embedder", lambda paths: embedder)
    monkeypatch.setattr(stage, "make_reranker", FakeReranker)
    monkeypatch.setattr(stage, "tokenize_vi", str.split)
    config = ROOT / "configs" / f"{method}.yaml"

    status = main([
        "run", "--config", str(config), "--stage", "match",
        "--root", str(toy_paths.root), "--doc-pair", "toy",
    ])

    assert status == 0
    pairs = read_jsonl(toy_paths.pairs(method, "toy"), Pair)
    assert all(pair.method == method for pair in pairs)
    assert sum("toy@new/d5" in pair.new_ids for pair in pairs) == 1
    assert {"toy@old/d3/k1", "toy@old/d4"} <= {node for pair in pairs for node in pair.old_ids}
    scores_path = toy_paths.run_dir(method, "toy") / "scores.json"
    if method == "a0":
        assert not scores_path.exists()
    else:
        scores = json.loads(scores_path.read_text(encoding="utf-8"))
        assert scores["toy@old/d3/k1"]
        assert "toy@old/d3" not in scores
        assert "toy@old/d4" in scores
    if method in {"a2", "a3", "a4"}:
        assert any(
            text.startswith("Điều 3. Đăng ký học\n") for call in embedder.calls for text in call
        )


def test_a4_reranks_clause_text_without_parent_prefix(toy_paths, monkeypatch):
    seen: list[tuple[str, str]] = []

    class RecordingReranker(FakeReranker):
        def score(self, pairs: list[tuple[str, str]]) -> list[float]:
            seen.extend(pairs)
            return super().score(pairs)

    monkeypatch.setattr(stage, "make_embedder", lambda paths: FakeEmbedder())
    monkeypatch.setattr(stage, "make_reranker", RecordingReranker)
    monkeypatch.setattr(stage, "bm25_rank", lambda old, *args: {node.id: [] for node in old})

    status = main([
        "run", "--config", str(ROOT / "configs" / "a4.yaml"), "--stage", "match",
        "--root", str(toy_paths.root), "--doc-pair", "toy",
    ])

    assert status == 0
    old_texts = {old for old, _ in seen}
    assert "Sinh viên phải đăng ký tối thiểu 14 tín chỉ mỗi học kỳ." in old_texts
    assert not any(text.startswith("Điều") for pair in seen for text in pair)
    assert any(text.startswith("Cảnh báo\n") for text in old_texts)
