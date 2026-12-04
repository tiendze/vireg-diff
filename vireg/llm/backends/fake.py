"""Test-only backend: answers come from a function, so tests check LLMClient, not a real model."""

from __future__ import annotations

from collections.abc import Callable

from vireg.llm.backends import BackendRequest, BackendResult


class FakeBackend:
    name = "fake"

    def __init__(self, respond: Callable[[BackendRequest], str]):
        self.respond = respond
        self.calls = 0  # number of generate() calls
        self.requests: list[BackendRequest] = []  # every request ever sent

    def generate(self, reqs: list[BackendRequest]) -> list[BackendResult]:
        self.calls += 1
        self.requests.extend(reqs)
        return [
            BackendResult(text=self.respond(r), prompt_tokens=10, completion_tokens=5, latency_ms=1)
            for r in reqs
        ]
