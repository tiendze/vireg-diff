import json

import pytest
from pydantic import BaseModel

from tests.helpers import ROOT
from vireg import pipeline
from vireg.cli import main
from vireg.config import LLMCfg
from vireg.io import read_jsonl
from vireg.llm.backends.fake import FakeBackend
from vireg.llm.cache import DiskCache
from vireg.llm.client import CacheMissError, LLMClient
from vireg.schemas import LLMCallLog

MSG = [{"role": "user", "content": "x"}]
MSG2 = [{"role": "user", "content": "y"}]
MSG3 = [{"role": "user", "content": "z"}]


class Out(BaseModel):
    label: str


@pytest.fixture
def llm_cfg():
    return LLMCfg(backend="fake", model="m", model_version="v1")


def _client(tmp_path, cfg, respond='{"label": "A"}', **kw):
    fb = FakeBackend(lambda r: respond)
    c = LLMClient(cfg, DiskCache(tmp_path / "cache"), tmp_path / "log.jsonl", backend=fb, **kw)
    return c, fb


def test_second_call_hits_cache(tmp_path, llm_cfg):
    c, fb = _client(tmp_path, llm_cfg)
    out1, log1 = c.complete(MSG, Out)
    out2, log2 = c.complete(MSG, Out)
    assert out1 == out2 == Out(label="A")
    assert fb.calls == 1
    assert not log1.cached and log2.cached
    # cached call keeps the original token counts
    assert log2.prompt_tokens == log1.prompt_tokens and log2.completion_tokens == log1.completion_tokens
    c.write_log()
    logs = read_jsonl(tmp_path / "log.jsonl", LLMCallLog)
    assert [x.cached for x in logs] == [False, True]


def test_cache_survives_new_client(tmp_path, llm_cfg):
    c1, _ = _client(tmp_path, llm_cfg)
    c1.complete(MSG, Out)
    c2, fb2 = _client(tmp_path, llm_cfg, respond="should not be called")
    out, log = c2.complete(MSG, Out)
    assert out == Out(label="A") and log.cached and fb2.calls == 0


def test_hardware_extras_do_not_change_cache_key(tmp_path):
    # same model run on 1xT4 (Kaggle) then 2xT4: the cache made on one must hit on the other
    cfg1 = LLMCfg(backend="fake", model="m", model_version="v1",
                  extra={"quantization": "awq", "max_model_len": 4096, "enforce_eager": True})
    cfg2 = LLMCfg(backend="fake", model="m", model_version="v1",
                  extra={"quantization": "awq", "max_model_len": 32768, "tensor_parallel_size": 2,
                         "gpu_memory_utilization": 0.95})
    _client(tmp_path, cfg1)[0].complete(MSG, Out)
    c2, fb2 = _client(tmp_path, cfg2)
    _, log = c2.complete(MSG, Out)
    assert log.cached and fb2.calls == 0


def test_model_extras_still_change_cache_key(tmp_path):
    # keys that can change the answer (quantization, dtype, rope scaling...) stay in the key
    cfg1 = LLMCfg(backend="fake", model="m", model_version="v1", extra={"quantization": "awq"})
    cfg2 = LLMCfg(backend="fake", model="m", model_version="v1", extra={"quantization": "gptq"})
    _client(tmp_path, cfg1)[0].complete(MSG, Out)
    c2, fb2 = _client(tmp_path, cfg2)
    _, log = c2.complete(MSG, Out)
    assert not log.cached and fb2.calls == 1


def test_invalid_json_is_marked_not_dropped(tmp_path, llm_cfg):
    c, _ = _client(tmp_path, llm_cfg, respond='{"label": ')  # cut off at max_tokens
    out, log = c.complete(MSG, Out)
    assert out is None
    assert log.error.startswith("schema:")
    # the raw text is still cached, so a later parser fix needs no new model call
    assert DiskCache(tmp_path / "cache").get(log.cache_key)["text"] == '{"label": '


def test_wrong_field_is_schema_error(tmp_path, llm_cfg):
    c, _ = _client(tmp_path, llm_cfg, respond='{"reasoning": "no label"}')
    out, log = c.complete(MSG, Out)
    assert out is None and log.error.startswith("schema:")


def test_json_fence_is_stripped(tmp_path, llm_cfg):
    c, _ = _client(tmp_path, llm_cfg, respond='```json\n{"label": "B"}\n```')
    out, log = c.complete(MSG, Out)
    assert out == Out(label="B") and log.error is None


def test_cache_only_miss_raises_with_all_keys(tmp_path, llm_cfg):
    c, fb = _client(tmp_path, llm_cfg, cache_only=True)
    with pytest.raises(CacheMissError) as e:
        c.complete_batch([(MSG, Out), (MSG2, Out)])
    assert len(e.value.keys) == 2
    assert fb.calls == 0
    assert c.calls == []
    c.write_log()  # nothing recorded -> nothing written
    assert not (tmp_path / "log.jsonl").exists()


def test_cache_only_hit_needs_no_backend(tmp_path, llm_cfg):
    c1, _ = _client(tmp_path, llm_cfg)
    c1.complete(MSG, Out)
    # backend=None and cache_only: the backend must never be built
    c2 = LLMClient(llm_cfg, DiskCache(tmp_path / "cache"), tmp_path / "l2.jsonl", cache_only=True)
    out, log = c2.complete(MSG, Out)
    assert out == Out(label="A") and log.cached


def test_batch_single_backend_call_and_order(tmp_path, llm_cfg):
    fb = FakeBackend(lambda r: json.dumps({"label": r.messages[0]["content"]}))
    c = LLMClient(llm_cfg, DiskCache(tmp_path / "cache"), tmp_path / "log.jsonl", backend=fb)
    c.complete(MSG2, Out)  # pre-cache the middle one
    fb.calls, fb.requests = 0, []
    results = c.complete_batch([(MSG, Out), (MSG2, Out), (MSG3, Out)])
    assert [r[0].label for r in results] == ["x", "y", "z"]
    assert [r[1].cached for r in results] == [False, True, False]
    assert fb.calls == 1 and len(fb.requests) == 2


def test_duplicate_requests_in_batch_call_backend_once(tmp_path, llm_cfg):
    c, fb = _client(tmp_path, llm_cfg)
    results = c.complete_batch([(MSG, Out), (MSG, Out)])
    assert len(fb.requests) == 1
    assert [r[1].cached for r in results] == [False, True]


def test_request_carries_cfg_params(tmp_path):
    cfg = LLMCfg(backend="fake", model="m", model_version="v1", max_tokens=77)
    c, fb = _client(tmp_path, cfg)
    c.complete(MSG, Out)
    req = fb.requests[0]
    assert req.temperature == 0 and req.max_tokens == 77
    assert req.json_schema == Out.model_json_schema()


def test_nonzero_temperature_rejected(tmp_path):
    cfg = LLMCfg(backend="fake", model="m", model_version="v1", temperature=0.7)
    with pytest.raises(ValueError, match="temperature"):
        _client(tmp_path, cfg)


def _miss_stage(cfg, paths, opts):
    raise CacheMissError(keys=[f"{i:064x}" for i in range(12)])


def test_cli_cache_miss_exit_code(tmp_path, capsys, monkeypatch):
    monkeypatch.setitem(pipeline.STAGES, "match", "tests.llm.test_client:_miss_stage")
    rc = main(["run", "--config", str(ROOT / "configs/example.yaml"), "--stage", "match",
               "--root", str(tmp_path), "--cache-only"])
    assert rc == 3
    err = capsys.readouterr().err
    assert "12" in err
    assert err.count(f"{0:064x}"[:16]) >= 1
