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
    raise NotImplementedError(f"backend {cfg.backend!r}: Phase 2, Task 2.3-2.4")
