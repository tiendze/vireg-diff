"""Run-config schema: every experiment YAML in configs/ is validated here."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

_RUN_NAME = re.compile(r"[A-Za-z0-9_-]+")


CoverageWeighting = Literal["uniform", "sqrt_idf"]


class MatchCfg(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: Literal["none", "a0", "a1", "a2", "a3", "a4"] = "a0"
    level: Literal["dieu", "khoan"] = "dieu"
    top_k: int = 5
    threshold: float | None = None
    rrf_k: int = 60
    filter_chapter: bool = False
    decision: Literal["ranked", "coverage"] = "ranked"
    scores_from: str | None = None
    coverage_weighting: CoverageWeighting = "uniform"

    @model_validator(mode="after")
    def _check_decision(self) -> MatchCfg:
        if self.decision == "ranked":
            if self.coverage_weighting != "uniform":
                raise ValueError("coverage_weighting requires the coverage matching decision")
            if self.scores_from is not None:
                raise ValueError("scores_from requires coverage matching decision")
            return self
        if self.method != "a4":
            raise ValueError("coverage matching requires method a4")
        if not self.scores_from:
            raise ValueError("coverage matching requires scores_from")
        if not _RUN_NAME.fullmatch(self.scores_from):
            raise ValueError("scores_from must be a run directory name")
        if self.top_k != 5:
            raise ValueError("coverage matching requires top_k=5")
        if self.filter_chapter:
            raise ValueError("coverage replay requires filter_chapter=false")
        return self


class ClassifyCfg(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: Literal["none", "c0", "c1", "c2", "b1"] = "none"
    oracle: bool = False
    fewshot: str | None = None
    # Tên config có pairs.jsonl cần đọc; None = đọc pairs của chính config này.
    match_from: str | None = None


class LLMCfg(BaseModel):
    model_config = ConfigDict(extra="forbid")

    backend: Literal["fake", "vllm", "openai_compat"]
    model: str
    model_version: str
    temperature: float = 0.0
    max_tokens: int = 1024
    base_url: str | None = None
    api_key_env: str | None = None
    extra: dict = Field(default_factory=dict)


class VerifyCfg(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verifier: bool = False
    resolver: bool = False
    max_steps: int = Field(4, ge=1)
    # Model riêng cho stage verify; None = dùng llm chung của config.
    llm: LLMCfg | None = None


class RunConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    doc_pairs: list[str]
    split: Literal["dev", "test"] = "dev"
    locked: bool = False
    match: MatchCfg
    classify: ClassifyCfg
    verify: VerifyCfg
    llm: LLMCfg | None = None

    @property
    def verify_llm(self) -> LLMCfg | None:
        return self.verify.llm or self.llm

    @model_validator(mode="after")
    def _check(self) -> RunConfig:
        if (source := self.match.scores_from) is not None and (
            not _RUN_NAME.fullmatch(self.name) or source.casefold() == self.name.casefold()
        ):
            raise ValueError("coverage output name must be a run directory distinct from scores_from")
        if self.split == "test" and not self.locked:
            raise ValueError("split=test requires locked: true (config must be frozen before test)")
        if self.classify.method in {"c1", "c2", "b1"} and self.llm is None:
            raise ValueError("this config needs an llm block (classify c1/c2/b1)")
        if (self.verify.verifier or self.verify.resolver) and self.verify_llm is None:
            raise ValueError("this config needs an llm block or verify.llm (verify enabled)")
        return self


def load_config(path: str | Path) -> RunConfig:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return RunConfig.model_validate(data)
