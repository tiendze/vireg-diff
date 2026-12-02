"""Backends do one thing: turn a batch of requests into raw text. Cache, log and validation live in LLMClient."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vireg.config import LLMCfg


@dataclass
class BackendRequest:
    messages: list[dict]
    json_schema: dict
    temperature: float
    max_tokens: int


@dataclass
class BackendResult:
    text: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int


class Backend(Protocol):
    name: str

    def generate(self, reqs: list[BackendRequest]) -> list[BackendResult]: ...


def make_backend(cfg: LLMCfg) -> Backend:
    if cfg.backend == "vllm":
        from vireg.llm.backends.vllm_backend import VLLMBackend

        return VLLMBackend(cfg)
    if cfg.backend == "openai_compat":
        from vireg.llm.backends.openai_compat import OpenAICompatBackend

        return OpenAICompatBackend(cfg)
    if cfg.backend == "fake":
        raise ValueError("fake backend chỉ dùng trong test (truyền backend= trực tiếp cho LLMClient)")
    raise ValueError(f"unknown backend {cfg.backend!r}")
