import json
from difflib import SequenceMatcher

import pytest

from tests.helpers import ROOT
from tests.matching.fakes import FakeEmbedder
from vireg.cli import main
from vireg.io import read_jsonl, write_json, write_tree
from vireg.matching import stage
from vireg.schemas import DocTree, Node, Pair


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


@pytest.fixture
def coverage_replay(toy_paths, monkeypatch):
    def unexpected_model(*args):
        pytest.fail("replaying saved A4 rankings must not construct models")

    monkeypatch.setattr(stage, "make_embedder", unexpected_model)
    monkeypatch.setattr(stage, "make_reranker", unexpected_model)
    texts = {
        "old": ["students finish all coursework before submitting copies of their transcripts"],
        "new": ["students finish all coursework", "before submitting copies of their transcripts"],
    }
    for side, parts in texts.items():
        offset = 0
        nodes = []
        for number, part in enumerate(parts, 1):
            nodes.append(Node(
                id=f"toy@{side}/d{number}", doc_pair="toy", side=side, level="dieu",
                number=str(number), text=part, parent_id=None,
                span={"char_start": offset, "char_end": offset + len(part)},
            ))
            offset += len(part) + 1
        write_tree(
            toy_paths.tree("toy", side),
            DocTree(
                doc_pair="toy", side=side, source=f"{side}.txt",
                text="\n".join(parts), nodes=nodes,
            ),
        )
    return [
        "run", "--config", str(ROOT / "configs" / "a4_coverage.yaml"),
        "--stage", "match", "--root", str(toy_paths.root), "--doc-pair", "toy",
    ]


def test_coverage_cli_replays_scores_and_applies_split_rule(toy_paths, coverage_replay):
    rankings = {"toy@old/d1": [["toy@new/d1", 0.99], ["toy@new/d2", 0.92]]}
    source = toy_paths.scores("a4", "toy")
    write_json(source, rankings)

    assert main(coverage_replay) == 0

    output = toy_paths.scores("a4_coverage", "toy")
    assert json.loads(output.read_text(encoding="utf-8")) == rankings
    assert json.loads(source.read_text(encoding="utf-8")) == rankings
    [pair] = read_jsonl(toy_paths.pairs("a4_coverage", "toy"), Pair)
    assert pair.old_ids == ["toy@old/d1"]
    assert pair.new_ids == ["toy@new/d1", "toy@new/d2"]
    assert [(c.new_id, c.rank) for c in pair.candidates] == [("toy@new/d1", 1), ("toy@new/d2", 2)]


@pytest.mark.parametrize(
    "rankings",
    [
        None,
        {"toy@old/unknown": [["toy@new/d1", 0.99]]},
        {"toy@old/d1": [["toy@new/unknown", 0.99]]},
        {},
        {"toy@old/d1": [["toy@new/d1", 0.99]]},
    ],
    ids=["missing-file", "unknown-old", "unknown-new", "incomplete", "truncated-row"],
)
def test_coverage_cli_rejects_invalid_score_source(toy_paths, coverage_replay, rankings):
    source = toy_paths.scores("a4", "toy")
    if rankings is not None:
        write_json(source, rankings)

    with pytest.raises((OSError, ValueError)) as err:
        main(coverage_replay)

    assert str(source) in str(err.value)
    assert not toy_paths.scores("a4_coverage", "toy").exists()
    assert not toy_paths.pairs("a4_coverage", "toy").exists()


def test_coverage_idf_cli_applies_weighting(toy_paths, coverage_replay, monkeypatch):
    rankings = {"toy@old/d1": [["toy@new/d1", 0.99], ["toy@new/d2", 0.92]]}
    write_json(toy_paths.scores("a4", "toy"), rankings)
    argv = coverage_replay.copy()
    argv[2] = str(ROOT / "configs" / "a4_coverage_idf.yaml")
    observed = []
    refine = stage.refine_pairs

    def record(*args, **kwargs):
        observed.append(kwargs["weighting"])
        return refine(*args, **kwargs)

    monkeypatch.setattr(stage, "refine_pairs", record)

    assert main(argv) == 0
    assert observed == ["sqrt_idf"]
    output = toy_paths.scores("a4_coverage_idf", "toy")
    assert json.loads(output.read_text(encoding="utf-8")) == rankings
    [pair] = read_jsonl(toy_paths.pairs("a4_coverage_idf", "toy"), Pair)
    assert pair.old_ids == ["toy@old/d1"]
    assert pair.new_ids == ["toy@new/d1", "toy@new/d2"]
