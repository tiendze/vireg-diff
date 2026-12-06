"""LLMClient: the only way the project calls an LLM. Adds cache, call log, schema check and cache-only mode."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel, ValidationError

from vireg.io import write_jsonl
from vireg.llm.backends import Backend, BackendRequest, make_backend
from vireg.llm.cache import DiskCache, cache_key
from vireg.schemas import LLMCallLog

if TYPE_CHECKING:
    from vireg.config import LLMCfg, RunConfig
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts

# vLLM settings that only decide speed and memory, not the answer. They are left out of the cache key so
# a cache made on 1xT4 still hits on 2xT4. An answer cut short by max_model_len fails the schema check and
# is logged, so it is not hidden. Any other extra key (quantization, dtype, hf_overrides...) stays in the key.
RUNTIME_EXTRA_KEYS = {"tensor_parallel_size", "gpu_memory_utilization", "enforce_eager", "max_model_len", "max_num_seqs"}

_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


class CacheMissError(Exception):
    """Raised in cache-only mode before any backend call; lists every missing key."""

    def __init__(self, keys: list[str]):
        self.keys = keys
        super().__init__(f"cache-only: {len(keys)} request(s) not in cache")


def _parse(text: str, schema: type[BaseModel]) -> tuple[BaseModel | None, str | None]:
    m = _FENCE.match(text)
    body = m.group(1) if m else text
    try:
        return schema.model_validate_json(body), None
    except ValidationError as err:
        first = err.errors()[0]
        where = ".".join(str(x) for x in first["loc"]) or "<root>"
        return None, f"schema: {where}: {first['msg']}"[:300]


class LLMClient:
    def __init__(
        self,
        cfg: LLMCfg,
        cache: DiskCache,
        log_path: Path,
        cache_only: bool = False,
        backend: Backend | None = None,
    ):
        if cfg.temperature != 0:
            raise ValueError(f"temperature must be 0 (NFR-02), got {cfg.temperature}")
        self.cfg = cfg
        self.cache = cache
        self.log_path = log_path
        self.cache_only = cache_only
        self._backend = backend
        self.calls: list[LLMCallLog] = []

    @property
    def backend(self) -> Backend:
        # built only on the first cache miss, so cache-only runs never need vLLM installed
        if self._backend is None:
            self._backend = make_backend(self.cfg)
        return self._backend

    def _params(self, schema: type[BaseModel]) -> dict:
        return {
            "temperature": self.cfg.temperature,
            "max_tokens": self.cfg.max_tokens,
            "json_schema": schema.model_json_schema(),
            "extra": {k: v for k, v in self.cfg.extra.items() if k not in RUNTIME_EXTRA_KEYS},
        }

    def complete(self, messages: list[dict], schema: type[BaseModel]) -> tuple[BaseModel | None, LLMCallLog]:
        return self.complete_batch([(messages, schema)])[0]

    def complete_batch(
        self, items: list[tuple[list[dict], type[BaseModel]]]
    ) -> list[tuple[BaseModel | None, LLMCallLog]]:
        c = self.cfg
        params = [self._params(schema) for _, schema in items]
        keys = [cache_key(c.backend, c.model, c.model_version, msgs, p) for (msgs, _), p in zip(items, params)]

        # unique missing keys, in input order
        missing: dict[str, int] = {}
        for i, k in enumerate(keys):
            if k not in missing and not self.cache.has(k):
                missing[k] = i
        if self.cache_only and missing:
            raise CacheMissError(list(missing))

        if missing:
            reqs = [
                BackendRequest(
                    messages=items[i][0],
                    json_schema=params[i]["json_schema"],
                    temperature=c.temperature,
                    max_tokens=c.max_tokens,
                )
                for i in missing.values()
            ]
            results = self.backend.generate(reqs)
            if len(results) != len(reqs):
                raise RuntimeError(f"backend returned {len(results)} results for {len(reqs)} requests")
            for (k, i), res in zip(missing.items(), results):
                self.cache.put(k, {
                    "request": {"messages": items[i][0], "params": params[i]},
                    "text": res.text,
                    "prompt_tokens": res.prompt_tokens,
                    "completion_tokens": res.completion_tokens,
                    "latency_ms": res.latency_ms,
                })

        out = []
        fresh = set(missing)
        for (_, schema), k in zip(items, keys):
            record = self.cache.get(k)
            parsed, error = _parse(record["text"], schema)
            log = LLMCallLog(
                cache_key=k,
                backend=c.backend,
                model=c.model,
                model_version=c.model_version,
                prompt_tokens=record["prompt_tokens"],
                completion_tokens=record["completion_tokens"],
                latency_ms=record["latency_ms"],
                cached=k not in fresh,
                error=error,
            )
            fresh.discard(k)
            self.calls.append(log)
            out.append((parsed, log))
        return out

    def write_log(self) -> None:
        """Rewrite this stage's call log in one go. Stages call it after all LLM calls succeeded."""
        if self.calls:
            write_jsonl(self.log_path, self.calls)


def make_client(
    cfg: RunConfig,
    paths: Paths,
    dp: str,
    opts: StageOpts,
    backend: Backend | None = None,
    llm: LLMCfg | None = None,
) -> LLMClient:
    llm = llm or cfg.llm
    if llm is None:
        raise ValueError(f"config {cfg.name!r} has no llm block")
    return LLMClient(
        llm,
        DiskCache(paths.llm_cache_dir()),
        paths.llm_log(cfg.name, dp, opts.stage),
        cache_only=opts.cache_only,
        backend=backend,
    )
