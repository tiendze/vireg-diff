"""Offline vLLM backend (Kaggle T4). `vllm` is imported only on the first generate(), never on CPU machines.

The structured-output parameter name differs across vLLM versions and is still to be confirmed in the
Kaggle spike (Task 2.5); both known names are handled in _sampling_params only.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from vireg.llm.backends import BackendRequest, BackendResult

if TYPE_CHECKING:
    from vireg.config import LLMCfg

# keys of llm.extra passed straight to vllm.LLM(...)
LLM_KWARGS = ("quantization", "tensor_parallel_size", "max_model_len", "dtype")


class VLLMBackend:
    name = "vllm"

    def __init__(self, cfg: LLMCfg):
        self.cfg = cfg
        self._llm = None

    def _load(self):
        if self._llm is None:
            from vllm import LLM

            kwargs = {k: self.cfg.extra[k] for k in LLM_KWARGS if k in self.cfg.extra}
            # model_version is the Hugging Face revision, so the exact weights are pinned (NFR-02)
            self._llm = LLM(model=self.cfg.model, revision=self.cfg.model_version, **kwargs)
        return self._llm

    def _sampling_params(self, req: BackendRequest):
        from vllm import SamplingParams

        common = {"temperature": req.temperature, "max_tokens": req.max_tokens}
        try:  # newer vLLM
            from vllm.sampling_params import StructuredOutputsParams

            return SamplingParams(**common, structured_outputs=StructuredOutputsParams(json=req.json_schema))
        except ImportError:  # older vLLM
            from vllm.sampling_params import GuidedDecodingParams

            return SamplingParams(**common, guided_decoding=GuidedDecodingParams(json=req.json_schema))

    def generate(self, reqs: list[BackendRequest]) -> list[BackendResult]:
        llm = self._load()
        start = time.perf_counter()
        outs = llm.chat([r.messages for r in reqs], [self._sampling_params(r) for r in reqs], use_tqdm=False)
        # vLLM runs the batch together, so the batch time is split evenly over its requests
        per_req_ms = int((time.perf_counter() - start) * 1000 / max(len(reqs), 1))
        return [
            BackendResult(
                text=o.outputs[0].text,
                prompt_tokens=len(o.prompt_token_ids),
                completion_tokens=len(o.outputs[0].token_ids),
                latency_ms=per_req_ms,
            )
            for o in outs
        ]
