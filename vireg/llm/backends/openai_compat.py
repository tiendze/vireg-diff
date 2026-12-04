"""HTTP backend for any OpenAI-compatible /chat/completions endpoint (Ollama, Groq, Gemini).

Sends one request at a time (free tiers are rate-limited). Whether each provider honours
`response_format` was not measured (gate D3 chose vLLM, the Ollama spike was skipped); it is set in one place below.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

import httpx

from vireg.llm.backends import BackendRequest, BackendResult

if TYPE_CHECKING:
    from vireg.config import LLMCfg

MAX_RETRIES = 3
TIMEOUT_S = 120


class OpenAICompatBackend:
    name = "openai_compat"

    def __init__(
        self,
        cfg: LLMCfg,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if not cfg.base_url:
            raise ValueError("openai_compat backend needs llm.base_url in the config")
        headers = {}
        if cfg.api_key_env:
            key = os.environ.get(cfg.api_key_env)
            if not key:
                raise ValueError(f"environment variable {cfg.api_key_env} is not set")
            headers["Authorization"] = f"Bearer {key}"
        self.cfg = cfg
        self._sleep = sleep
        self._http = httpx.Client(
            base_url=cfg.base_url.rstrip("/") + "/", headers=headers, timeout=TIMEOUT_S, transport=transport
        )

    def _body(self, req: BackendRequest) -> dict:
        return {
            "model": self.cfg.model,
            "messages": req.messages,
            "temperature": req.temperature,
            "max_tokens": req.max_tokens,
            "response_format": {"type": "json_object"},
        }

    def _post(self, req: BackendRequest) -> httpx.Response:
        for attempt in range(MAX_RETRIES + 1):
            resp = self._http.post("chat/completions", json=self._body(req))
            if resp.status_code != 429 or attempt == MAX_RETRIES:
                resp.raise_for_status()
                return resp
            retry_after = resp.headers.get("Retry-After")
            self._sleep(float(retry_after) if retry_after else 2.0 ** (attempt + 1))
        raise AssertionError("unreachable")

    def generate(self, reqs: list[BackendRequest]) -> list[BackendResult]:
        results = []
        for req in reqs:
            start = time.perf_counter()
            data = self._post(req).json()
            latency_ms = int((time.perf_counter() - start) * 1000)
            usage = data.get("usage") or {}
            results.append(BackendResult(
                text=data["choices"][0]["message"]["content"] or "",
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                latency_ms=latency_ms,
            ))
        return results
