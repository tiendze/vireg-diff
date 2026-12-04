import json

import httpx
import pytest

from vireg.config import LLMCfg
from vireg.llm.backends import BackendRequest
from vireg.llm.backends.openai_compat import OpenAICompatBackend

REQ = BackendRequest(messages=[{"role": "user", "content": "x"}], json_schema={}, temperature=0.0, max_tokens=64)
OK_BODY = {
    "choices": [{"message": {"content": '{"label": "A"}'}}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 3},
}


def _cfg(**over):
    args = {"backend": "openai_compat", "model": "qwen2.5:7b", "model_version": "v1",
            "base_url": "http://localhost:11434/v1"}
    args.update(over)
    return LLMCfg(**args)


def _backend(handler, cfg=None):
    sleeps = []
    b = OpenAICompatBackend(cfg or _cfg(), transport=httpx.MockTransport(handler), sleep=sleeps.append)
    return b, sleeps


def test_request_body_and_response_parsing():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=OK_BODY)

    b, _ = _backend(handler)
    [res] = b.generate([REQ])
    req = seen[0]
    assert str(req.url) == "http://localhost:11434/v1/chat/completions"
    body = json.loads(req.content)
    assert body["model"] == "qwen2.5:7b"
    assert body["temperature"] == 0
    assert body["max_tokens"] == 64
    assert body["messages"] == REQ.messages
    assert body["response_format"] == {"type": "json_object"}
    assert "authorization" not in req.headers
    assert res.text == '{"label": "A"}'
    assert (res.prompt_tokens, res.completion_tokens) == (12, 3)
    assert res.latency_ms >= 0


def test_one_http_call_per_request_in_order():
    def handler(request):
        content = json.loads(request.content)["messages"][0]["content"]
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    b, _ = _backend(handler)
    reqs = [BackendRequest(messages=[{"role": "user", "content": c}], json_schema={}, temperature=0.0,
                           max_tokens=8) for c in "abc"]
    results = b.generate(reqs)
    assert [r.text for r in results] == ["a", "b", "c"]
    # no usage block -> tokens recorded as 0
    assert all(r.prompt_tokens == 0 and r.completion_tokens == 0 for r in results)


def test_retry_on_429_then_success():
    responses = [httpx.Response(429), httpx.Response(429), httpx.Response(200, json=OK_BODY)]
    b, sleeps = _backend(lambda r: responses.pop(0))
    [res] = b.generate([REQ])
    assert res.text == '{"label": "A"}'
    assert len(sleeps) == 2


def test_retry_after_header_is_respected():
    responses = [httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200, json=OK_BODY)]
    b, sleeps = _backend(lambda r: responses.pop(0))
    b.generate([REQ])
    assert sleeps == [7.0]


def test_gives_up_after_three_retries():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(429)

    b, sleeps = _backend(handler)
    with pytest.raises(httpx.HTTPStatusError):
        b.generate([REQ])
    assert len(calls) == 4 and len(sleeps) == 3


def test_other_http_error_raises_without_retry():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(500)

    b, sleeps = _backend(handler)
    with pytest.raises(httpx.HTTPStatusError):
        b.generate([REQ])
    assert len(calls) == 1 and sleeps == []


def test_api_key_read_from_env(monkeypatch):
    monkeypatch.setenv("FAKE_TEST_KEY", "secret-123")
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=OK_BODY)

    b, _ = _backend(handler, _cfg(api_key_env="FAKE_TEST_KEY"))
    b.generate([REQ])
    assert seen[0].headers["authorization"] == "Bearer secret-123"


def test_missing_env_key_is_clear_error(monkeypatch):
    monkeypatch.delenv("FAKE_TEST_KEY", raising=False)
    with pytest.raises(ValueError, match="FAKE_TEST_KEY"):
        OpenAICompatBackend(_cfg(api_key_env="FAKE_TEST_KEY"))


def test_missing_base_url_rejected():
    with pytest.raises(ValueError, match="base_url"):
        OpenAICompatBackend(_cfg(base_url=None))
