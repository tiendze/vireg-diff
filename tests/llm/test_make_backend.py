import sys
import types

import pytest

from vireg.config import LLMCfg
from vireg.llm.backends import BackendRequest, make_backend
from vireg.llm.backends.openai_compat import OpenAICompatBackend
from vireg.llm.backends.vllm_backend import VLLMBackend


def _cfg(backend, **over):
    return LLMCfg(backend=backend, model="Qwen/Qwen2.5-7B-Instruct-AWQ", model_version="rev1", **over)


def test_make_vllm_does_not_import_vllm(monkeypatch):
    monkeypatch.delitem(sys.modules, "vllm", raising=False)
    b = make_backend(_cfg("vllm"))
    assert isinstance(b, VLLMBackend)
    assert "vllm" not in sys.modules


def test_make_openai_compat():
    b = make_backend(_cfg("openai_compat", base_url="http://localhost:11434/v1"))
    assert isinstance(b, OpenAICompatBackend)


def test_openai_compat_without_base_url_rejected():
    with pytest.raises(ValueError, match="base_url"):
        make_backend(_cfg("openai_compat"))


def test_fake_backend_not_allowed_from_config():
    with pytest.raises(ValueError, match="test"):
        make_backend(_cfg("fake"))


# ---- a stand-in `vllm` module, so the batching code runs without a GPU ----

class _Out:
    def __init__(self, text, n_tokens):
        self.text = text
        self.token_ids = list(range(n_tokens))


class _ReqOut:
    def __init__(self, prompt_len, text):
        self.prompt_token_ids = list(range(prompt_len))
        self.outputs = [_Out(text, 4)]


def _install_fake_vllm(monkeypatch, new_api=True):
    created = {}

    class SamplingParams:
        def __init__(self, **kw):
            self.kw = kw

    class LLM:
        def __init__(self, **kw):
            created["init"] = kw
            created["chat_calls"] = []

        def chat(self, messages, sampling_params, use_tqdm=False):
            created["chat_calls"].append((messages, sampling_params))
            return [_ReqOut(10 + i, f'{{"label": "{i}"}}') for i in range(len(messages))]

    vllm = types.ModuleType("vllm")
    vllm.LLM, vllm.SamplingParams = LLM, SamplingParams
    sp = types.ModuleType("vllm.sampling_params")
    if new_api:
        sp.StructuredOutputsParams = lambda json: ("structured", json)
    else:
        sp.GuidedDecodingParams = lambda json: ("guided", json)
    monkeypatch.setitem(sys.modules, "vllm", vllm)
    monkeypatch.setitem(sys.modules, "vllm.sampling_params", sp)
    return created


def _reqs(n):
    return [BackendRequest(messages=[{"role": "user", "content": str(i)}], json_schema={"type": "object"},
                           temperature=0.0, max_tokens=32) for i in range(n)]


def test_vllm_generate_batches_and_counts_tokens(monkeypatch):
    created = _install_fake_vllm(monkeypatch)
    cfg = _cfg("vllm", extra={"quantization": "awq", "tensor_parallel_size": 2, "max_model_len": 8192,
                              "dtype": "half"})
    b = VLLMBackend(cfg)
    results = b.generate(_reqs(3))
    assert [r.text for r in results] == ['{"label": "0"}', '{"label": "1"}', '{"label": "2"}']
    assert [r.prompt_tokens for r in results] == [10, 11, 12]
    assert all(r.completion_tokens == 4 for r in results)
    assert len(created["chat_calls"]) == 1  # one batched call
    init = created["init"]
    assert init["model"] == cfg.model and init["revision"] == "rev1"
    assert init["quantization"] == "awq" and init["tensor_parallel_size"] == 2
    assert init["max_model_len"] == 8192 and init["dtype"] == "half"
    params = created["chat_calls"][0][1][0].kw
    assert params["temperature"] == 0 and params["max_tokens"] == 32
    assert params["structured_outputs"] == ("structured", {"type": "object"})


def test_vllm_model_loaded_once(monkeypatch):
    created = _install_fake_vllm(monkeypatch)
    b = VLLMBackend(_cfg("vllm"))
    b.generate(_reqs(1))
    first = created["init"]
    b.generate(_reqs(2))
    assert created["init"] is first and len(created["chat_calls"]) == 2


def test_vllm_older_guided_decoding_api(monkeypatch):
    created = _install_fake_vllm(monkeypatch, new_api=False)
    VLLMBackend(_cfg("vllm")).generate(_reqs(1))
    params = created["chat_calls"][0][1][0].kw
    assert params["guided_decoding"] == ("guided", {"type": "object"})
