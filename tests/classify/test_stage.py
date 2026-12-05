import pytest
import yaml

from tests.classify.conftest import answer_by_pair
from tests.helpers import FIX, ROOT
from vireg.cli import main
from vireg.io import read_jsonl
from vireg.llm.backends.fake import FakeBackend
from vireg.schemas import Change, GoldPair, LLMCallLog, Pair

LLM = {"backend": "vllm", "model": "m", "model_version": "v1"}


def _cfg(tmp_path, name, classify, **extra):
    cfg = {"name": name, "doc_pairs": ["toy"], "match": {"method": "none"}, "classify": classify, "verify": {}}
    cfg.update(extra)
    path = tmp_path / f"{name}.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return str(path)


@pytest.fixture
def fake_backend(monkeypatch):
    fb = FakeBackend(answer_by_pair)
    monkeypatch.setattr("vireg.classify.stage.make_backend", lambda cfg: fb)
    return fb


def _run(toy_paths, cfg, *more):
    return main(["run", "--config", cfg, "--stage", "classify", "--root", str(toy_paths.root), *more])


def test_c1_oracle_writes_every_gold_pair(toy_paths, tmp_path, fake_backend):
    cfg = _cfg(tmp_path, "c1t", {"method": "c1", "oracle": True}, llm=LLM)
    assert _run(toy_paths, cfg) == 0
    changes = read_jsonl(toy_paths.changes("c1t", "toy"), Change)
    gold = read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)
    assert [c.pair_id for c in changes] == [g.pair_id for g in gold] and len(changes) == 7
    logs = read_jsonl(toy_paths.llm_log("c1t", "toy", "classify"), LLMCallLog)
    assert len(logs) == 2 and fake_backend.calls == 1


def test_cache_only_empty_cache_fails_and_writes_nothing(toy_paths, tmp_path, fake_backend):
    cfg = _cfg(tmp_path, "c1t", {"method": "c1", "oracle": True}, llm=LLM)
    assert _run(toy_paths, cfg, "--cache-only") != 0
    assert not toy_paths.changes("c1t", "toy").exists()
    assert fake_backend.calls == 0


def test_rerun_cache_only_hits_cache(toy_paths, tmp_path, fake_backend):
    cfg = _cfg(tmp_path, "c1t", {"method": "c1", "oracle": True}, llm=LLM)
    assert _run(toy_paths, cfg) == 0
    first = toy_paths.changes("c1t", "toy").read_text(encoding="utf-8")
    assert _run(toy_paths, cfg, "--cache-only") == 0
    assert toy_paths.changes("c1t", "toy").read_text(encoding="utf-8") == first
    assert fake_backend.calls == 1


def test_c0_needs_no_llm(toy_paths, tmp_path):
    cfg = _cfg(tmp_path, "c0t", {"method": "c0", "oracle": True})
    assert _run(toy_paths, cfg) == 0
    changes = read_jsonl(toy_paths.changes("c0t", "toy"), Change)
    assert len(changes) == 7 and {c.method for c in changes} == {"c0"}


def test_match_from_reads_other_config_pairs(toy_paths, tmp_path):
    src = toy_paths.pairs("a0", "toy")
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text((FIX / "pairs_a0.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
    cfg = _cfg(tmp_path, "c0e2e", {"method": "c0", "match_from": "a0"})
    assert _run(toy_paths, cfg) == 0
    n_pairs = len(read_jsonl(FIX / "pairs_a0.jsonl", Pair))
    assert len(read_jsonl(toy_paths.changes("c0e2e", "toy"), Change)) == n_pairs


def test_b1_stage(toy_paths, tmp_path, monkeypatch):
    fb = FakeBackend(lambda r: '{"changes": []}')
    monkeypatch.setattr("vireg.classify.stage.make_backend", lambda cfg: fb)
    cfg = _cfg(tmp_path, "b1t", {"method": "b1"}, llm=LLM)
    assert _run(toy_paths, cfg) == 0
    assert read_jsonl(toy_paths.changes("b1t", "toy"), Change) == []
    assert fb.calls == 1


def test_c2_with_fewshot(toy_paths, tmp_path, fake_backend):
    fs = toy_paths.root / "fs.yaml"
    fs.write_text("pairs:\n  - 'toy@old/d3|toy@new/d3'\n", encoding="utf-8")
    cfg = _cfg(tmp_path, "c2t", {"method": "c2", "oracle": True, "fewshot": "fs.yaml"}, llm=LLM)
    # answers lack "reasoning": the C2 schema check marks them, nothing is dropped
    assert _run(toy_paths, cfg) == 0
    changes = read_jsonl(toy_paths.changes("c2t", "toy"), Change)
    llm = [c for c in changes if c.method == "c2"]
    assert len(changes) == 7 and llm and all(c.error and c.error.startswith("schema:") for c in llm)
    assert all(len(r.messages) == 4 for r in fake_backend.requests)


def test_repo_configs_load():
    from vireg.config import load_config

    for name in ["c0", "c1", "c2", "c0_e2e", "c1_e2e", "c2_e2e", "b1"]:
        load_config(ROOT / "configs" / f"{name}.yaml")


def test_one_model_load_for_all_doc_pairs(toy_paths, tmp_path, monkeypatch):
    built = []

    def make(cfg):
        built.append(cfg)
        return FakeBackend(answer_by_pair)

    monkeypatch.setattr("vireg.classify.stage.make_backend", make)
    cfg = _cfg(tmp_path, "c1t", {"method": "c1", "oracle": True}, llm=LLM)
    assert _run(toy_paths, cfg, "--doc-pair", "toy", "toy") == 0
    assert len(built) == 1


def test_cache_only_miss_on_later_doc_pair_writes_nothing(toy_paths, tmp_path, fake_backend):
    cfg = _cfg(tmp_path, "c1t", {"method": "c1", "oracle": True}, llm=LLM)
    assert _run(toy_paths, cfg) == 0  # fills the cache for toy
    out = toy_paths.changes("c1t", "toy")
    out.unlink()
    # second doc pair: toy with another number in Điều 3, so its LLM prompts miss the cache
    for side in ("old", "new"):
        dst = toy_paths.tree("toy2", side)
        dst.parent.mkdir(parents=True, exist_ok=True)
        text = toy_paths.tree("toy", side).read_text(encoding="utf-8")
        dst.write_text(text.replace('"toy', '"toy2').replace("14 tín chỉ", "16 tín chỉ"), encoding="utf-8")
    gold2 = toy_paths.gold_pairs("toy2")
    gold2.parent.mkdir(parents=True, exist_ok=True)
    gold2.write_text((FIX / "gold_pairs.jsonl").read_text(encoding="utf-8").replace("toy", "toy2"), encoding="utf-8")
    assert _run(toy_paths, cfg, "--cache-only", "--doc-pair", "toy", "toy2") != 0
    assert not out.exists() and not toy_paths.changes("c1t", "toy2").exists()
