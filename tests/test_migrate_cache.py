import importlib.util
import json

from pydantic import BaseModel

from tests.helpers import ROOT
from vireg.config import LLMCfg
from vireg.llm.backends.fake import FakeBackend
from vireg.llm.cache import DiskCache, cache_key
from vireg.llm.client import LLMClient

MSG = [{"role": "user", "content": "Điều 1"}]


class Out(BaseModel):
    label: str


def _load():
    spec = importlib.util.spec_from_file_location("migrate_cache_keys", ROOT / "scripts" / "migrate_cache_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cfg(**extra):
    return LLMCfg(backend="vllm", model="m", model_version="v1", extra={"quantization": "awq", **extra})


def _old_record(cache, cfg):
    """Write a record under the key the client used before hardware extras left the key."""
    params = {"temperature": 0.0, "max_tokens": cfg.max_tokens, "json_schema": Out.model_json_schema(),
              "extra": cfg.extra}
    key = cache_key(cfg.backend, cfg.model, cfg.model_version, MSG, params)
    cache.put(key, {"request": {"messages": MSG, "params": params}, "text": '{"label": "A"}',
                    "prompt_tokens": 7, "completion_tokens": 3, "latency_ms": 10})
    return key


def test_migrated_record_hits_cache_only(tmp_path):
    cfg = _cfg(max_model_len=8192)
    cache = DiskCache(tmp_path / "cache")
    old = _old_record(cache, cfg)

    report = _load().migrate(cache.root, [cfg])

    assert report["copied"] == 1 and report["unmatched"] == []
    assert cache.has(old)  # old record kept for branches that still use the old key
    fb = FakeBackend(lambda r: "should not be called")
    out, log = LLMClient(cfg, cache, tmp_path / "log.jsonl", cache_only=True, backend=fb).complete(MSG, Out)
    assert out == Out(label="A") and log.cached and fb.calls == 0
    assert (log.prompt_tokens, log.completion_tokens, log.latency_ms) == (7, 3, 10)


def test_second_run_copies_nothing(tmp_path):
    cfg = _cfg(max_model_len=8192)
    cache = DiskCache(tmp_path / "cache")
    _old_record(cache, cfg)
    mig = _load()
    mig.migrate(cache.root, [cfg])
    report = mig.migrate(cache.root, [cfg])
    # the old record finds its copy; the copy is recognised as already on the new key
    assert report["copied"] == 0 and report["already"] == 1
    assert report["unchanged"] == 1 and report["unmatched"] == []


def test_record_without_hardware_extras_is_left_alone(tmp_path):
    cfg = _cfg()
    cache = DiskCache(tmp_path / "cache")
    _old_record(cache, cfg)
    report = _load().migrate(cache.root, [cfg])
    assert report["copied"] == 0 and report["unchanged"] == 1
    assert len(list(cache.root.rglob("*.json"))) == 1


def test_record_from_unknown_model_is_reported(tmp_path):
    cache = DiskCache(tmp_path / "cache")
    old = _old_record(cache, _cfg(max_model_len=8192))
    other = LLMCfg(backend="vllm", model="other", model_version="v1", extra={})
    report = _load().migrate(cache.root, [other])
    assert report["copied"] == 0 and report["unmatched"] == [old]


def test_cli_reads_llm_block_of_configs(tmp_path, capsys):
    cfg = _cfg(max_model_len=8192, tensor_parallel_size=2)
    cache = DiskCache(tmp_path / "cache/llm")
    _old_record(cache, cfg)
    yml = tmp_path / "c.yaml"
    yml.write_text(
        "name: c\ndoc_pairs: [p1]\nmatch: {method: none}\nclassify: {method: none}\nverify: {}\n"
        "llm: {backend: vllm, model: m, model_version: v1,"
        " extra: {quantization: awq, max_model_len: 8192, tensor_parallel_size: 2}}\n",
        encoding="utf-8",
    )
    assert _load().main(["--config", str(yml), "--root", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["copied"] == 1
