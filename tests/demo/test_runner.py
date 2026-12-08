import pytest

from demo.runner import DemoPaths, UnknownPairError, _llm_step, analyze_upload, identify_pair
from tests.helpers import FIX
from vireg.io import read_jsonl, read_tree, write_jsonl
from vireg.llm.client import CacheMissError
from vireg.parsing.extract import extract_text
from vireg.parsing.normalize import normalize_text
from vireg.paths import Paths
from vireg.schemas import LLMCallLog, Pair


@pytest.fixture
def work(tmp_path):
    return tmp_path / "work"


def _files(root):
    return {p.relative_to(root) for p in root.rglob("*") if p.is_file()}


def test_fixture_text_matches_tree():
    for side in ("old", "new"):
        text = normalize_text(extract_text(FIX / f"{side}.txt"))
        assert text == read_tree(FIX / f"{side}.tree.json").text


def test_demopaths_redirects_only_upload_pair(tmp_path):
    root, work = tmp_path / "repo", tmp_path / "work"
    real, demo = Paths(root), DemoPaths(root=root, work=work, dp="toy")
    assert demo.tree("toy", "old").is_relative_to(work)
    assert demo.run_dir("t", "toy").is_relative_to(work)
    assert demo.raw_dir("toy").is_relative_to(work)
    assert demo.stats("toy").is_relative_to(work)
    assert demo.tree("other", "old") == real.tree("other", "old")
    assert demo.run_dir("t", "other") == real.run_dir("t", "other")
    assert demo.llm_cache_dir() == real.llm_cache_dir()
    assert demo.gold_pairs("toy") == real.gold_pairs("toy")


def test_llm_step_counts_calls(tmp_path):
    demo = DemoPaths(root=tmp_path / "repo", work=tmp_path / "work", dp="toy")
    assert _llm_step(demo, "t", "toy", "classify") == {"name": "classify", "detail": "0 lượt gọi LLM"}
    row = {
        "cache_key": "k", "backend": "vllm", "model": "m", "model_version": "v",
        "prompt_tokens": 1, "completion_tokens": 1, "latency_ms": 1,
    }
    write_jsonl(
        demo.llm_log("t", "toy", "verify"),
        [LLMCallLog(**row, cached=True), LLMCallLog(**row, cached=True), LLMCallLog(**row, cached=False)],
    )
    assert _llm_step(demo, "t", "toy", "verify")["detail"] == "3 lượt gọi LLM"


def test_identify_pair_known_and_swapped(repo):
    old = normalize_text(extract_text(FIX / "old.txt"))
    new = normalize_text(extract_text(FIX / "new.txt"))
    assert identify_pair(repo, ["missing", "toy"], old, new) == "toy"
    assert identify_pair(repo, ["toy"], new, old) is None


def test_analyze_upload_runs_in_work_dir(repo, cfg_path, work):
    before = _files(repo.root)
    bundle = analyze_upload(repo, cfg_path, FIX / "old.txt", FIX / "new.txt", work)
    assert _files(repo.root) == before
    assert bundle["doc_pair"] == "toy"
    assert bundle["config"] == "t"
    assert bundle["source"] == "upload"
    assert len(bundle["changes"]) > 0
    assert [s["name"] for s in bundle["steps"]] == ["parse", "match", "classify", "verify"]
    details = {s["name"]: s["detail"] for s in bundle["steps"]}
    assert details["match"] == f"{len(read_jsonl(FIX / 'pairs_a0.jsonl', Pair))} cặp điều khoản"
    assert details["classify"] == "0 lượt gọi LLM"
    assert (work / "data" / "raw" / "toy" / "old.txt").exists()
    assert (work / "runs" / "t" / "toy" / "verified.jsonl").exists()
    assert not repo.changes("t", "toy").exists()


def test_analyze_upload_unknown_pair(repo, cfg_path, work, tmp_path):
    edited = tmp_path / "new_edited.txt"
    text = (FIX / "new.txt").read_text(encoding="utf-8")
    assert "sinh viên" in text
    edited.write_text(text.replace("sinh viên", "học viên", 1), encoding="utf-8")
    with pytest.raises(UnknownPairError, match="p1"):
        analyze_upload(repo, cfg_path, FIX / "old.txt", edited, work)
    assert not (work / "runs").exists()


def test_analyze_upload_missing_pairs_file(repo, cfg_path, work):
    repo.pairs("t", "toy").unlink()
    with pytest.raises(FileNotFoundError, match="pairs.jsonl"):
        analyze_upload(repo, cfg_path, FIX / "old.txt", FIX / "new.txt", work)
    assert not (work / "runs").exists()


def test_analyze_upload_cache_miss_never_builds_backend(repo, cfg_c1_path, work, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("backend must not be built in cache-only mode")

    for target in (
        "vireg.llm.backends.make_backend",
        "vireg.llm.client.make_backend",
        "vireg.classify.stage.make_backend",
    ):
        monkeypatch.setattr(target, boom)
    with pytest.raises(CacheMissError):
        analyze_upload(repo, cfg_c1_path, FIX / "old.txt", FIX / "new.txt", work)


def test_rejects_unsupported_suffix(repo, cfg_path, work, tmp_path):
    bad = tmp_path / "old.exe"
    bad.write_bytes(b"MZ")
    with pytest.raises(ValueError, match=".exe"):
        analyze_upload(repo, cfg_path, bad, FIX / "new.txt", work)
    assert not work.exists()
