import importlib.util
import json
import sys
import types

from tests.helpers import ROOT
from vireg.llm.backends.fake import FakeBackend


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cfg_file(tmp_path):
    p = tmp_path / "spike.yaml"
    p.write_text(
        "name: spike_test\ndoc_pairs: [toy]\nmatch: {method: none}\nclassify: {method: none}\nverify: {}\n"
        "llm: {backend: vllm, model: m, model_version: main, extra: {dtype: half}}\n",
        encoding="utf-8",
    )
    return p


def _fake_backend(monkeypatch, respond):
    import vireg.llm.client as client_mod

    fb = FakeBackend(respond)
    monkeypatch.setattr(client_mod, "make_backend", lambda cfg: fb)
    return fb


def test_fingerprint_is_stable_hex():
    sp = _load("spike_prompts")
    fp = sp.fingerprint()
    assert fp == sp.fingerprint() and len(fp) == 64 and int(fp, 16) >= 0


def test_spike_prompts_end_to_end(tmp_path, monkeypatch):
    sp = _load("spike_prompts")
    monkeypatch.setattr(sp, "_resolve_revision", lambda m, r: "sha-test")
    fb = _fake_backend(monkeypatch, lambda r: '{"reasoning": "x", "label": "REWORDED"}')
    out = tmp_path / "res.jsonl"
    args = ["--config", str(_cfg_file(tmp_path)), "--n", "25", "--root", str(tmp_path), "--out", str(out)]
    assert sp.main(args) == 0
    rec = json.loads(out.read_text(encoding="utf-8").splitlines()[-1])
    assert rec["n"] == 25 and rec["schema_valid"] == 25
    assert rec["resolved_sha"] == "sha-test" and rec["fingerprint"] == sp.fingerprint()
    assert fb.calls == 1
    # 25 prompts reuse the 20 pairs: the 5 repeats are sent once and marked cached
    assert len(fb.requests) == len(sp.PAIRS) and rec["cached"] == 25 - len(sp.PAIRS)
    # throughput uses generation time only (FakeBackend: 5 tokens, 1 ms per request)
    assert rec["gen_tokens_per_s"] == round(5 * len(sp.PAIRS) / (len(sp.PAIRS) / 1000), 1)
    assert (tmp_path / "runs/spike_test/spike/llm_calls.prompts.jsonl").exists()
    # second run: all from cache, no backend call
    assert sp.main(args) == 0
    rec2 = json.loads(out.read_text(encoding="utf-8").splitlines()[-1])
    assert rec2["cached"] == 25 and fb.calls == 1 and rec2["gen_tokens_per_s"] is None


def test_spike_prompts_counts_schema_errors(tmp_path, monkeypatch):
    sp = _load("spike_prompts")
    monkeypatch.setattr(sp, "_resolve_revision", lambda m, r: None)
    _fake_backend(monkeypatch, lambda r: '{"reasoning": "x", "label": "THAY_DOI"}')
    out = tmp_path / "res.jsonl"
    sp.main(["--config", str(_cfg_file(tmp_path)), "--n", "3", "--root", str(tmp_path), "--out", str(out)])
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert rec["schema_valid"] == 0 and rec["loi_vi_du"][0].startswith("schema:")


def test_long_doc_pair_reports_backend_failure(tmp_path, monkeypatch, toy_paths):
    sp = _load("spike_prompts")
    monkeypatch.setattr(sp, "_resolve_revision", lambda m, r: None)

    def too_long(req):
        raise ValueError("prompt longer than max_model_len")

    _fake_backend(monkeypatch, too_long)
    out = tmp_path / "res.jsonl"
    sp.main(["--config", str(_cfg_file(tmp_path)), "--long-doc-pair", "toy", "--root", str(toy_paths.root),
             "--out", str(out)])
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert rec["ok"] is False and "max_model_len" in rec["error"] and rec["chars"] > 0


def test_long_doc_pair_ok(tmp_path, monkeypatch, toy_paths):
    sp = _load("spike_prompts")
    monkeypatch.setattr(sp, "_resolve_revision", lambda m, r: None)
    _fake_backend(monkeypatch, lambda r: '{"so_dieu_cu": 3, "so_dieu_moi": 4}')
    out = tmp_path / "res.jsonl"
    sp.main(["--config", str(_cfg_file(tmp_path)), "--long-doc-pair", "toy", "--root", str(toy_paths.root),
             "--out", str(out)])
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert rec["ok"] is True and rec["tra_loi"] == {"so_dieu_cu": 3, "so_dieu_moi": 4}
    # each document pair keeps its own call log (p1 and p3 must not overwrite each other)
    assert (toy_paths.root / "runs/spike_test/spike/llm_calls.long-toy.jsonl").exists()


def test_ollama_config_skips_hugging_face_lookup(tmp_path, monkeypatch):
    # an Ollama tag such as "qwen2.5:7b" is not a Hugging Face repo id; HfApi would raise HFValidationError
    sp = _load("spike_prompts")

    def must_not_be_called(model, revision):
        raise AssertionError("Hugging Face lookup must be skipped for non-vLLM backends")

    monkeypatch.setattr(sp, "_resolve_revision", must_not_be_called)
    _fake_backend(monkeypatch, lambda r: '{"reasoning": "x", "label": "REWORDED"}')
    cfg = tmp_path / "ollama.yaml"
    cfg.write_text(
        "name: spike_ollama_test\ndoc_pairs: [toy]\nmatch: {method: none}\nclassify: {method: none}\nverify: {}\n"
        "llm: {backend: openai_compat, model: 'qwen2.5:7b', model_version: tag, base_url: 'http://localhost:1/v1'}\n",
        encoding="utf-8",
    )
    out = tmp_path / "res.jsonl"
    assert sp.main(["--config", str(cfg), "--n", "2", "--root", str(tmp_path), "--out", str(out)]) == 0
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert rec["resolved_sha"] is None and rec["schema_valid"] == 2


def test_count_tokens_with_stand_in_tokenizer(tmp_path, monkeypatch, toy_paths):
    ct = _load("count_tokens")

    class Tok:
        def encode(self, text):
            return text.split()

    fake = types.ModuleType("transformers")
    fake.AutoTokenizer = types.SimpleNamespace(from_pretrained=lambda name: Tok())
    monkeypatch.setitem(sys.modules, "transformers", fake)
    out = tmp_path / "res.jsonl"
    assert ct.main(["--model", "m", "--doc-pair", "toy", "--root", str(toy_paths.root), "--out", str(out)]) == 0
    rec = json.loads(out.read_text(encoding="utf-8"))
    assert rec["total_tokens"] == rec["old_tokens"] + rec["new_tokens"] > 0
