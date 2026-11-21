"""Stage registry. Each stage module exposes run(cfg, paths, opts) -> None."""

from __future__ import annotations

import importlib
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from vireg.config import RunConfig
    from vireg.paths import Paths


@dataclass
class StageOpts:
    doc_pairs: list[str]
    cache_only: bool = False
    stage: str = ""


STAGES = {
    "parse": "vireg.parsing.stage:run",
    "match": "vireg.matching.stage:run",
    "classify": "vireg.classify.stage:run",
    "verify": "vireg.agent.stage:run",
    "evaluate": "vireg.eval.stage:run",
}


def run_stage(name: str, cfg: RunConfig, paths: Paths, opts: StageOpts) -> None:
    if name == "all":
        if cfg.match.method != "none":
            run_stage("match", cfg, paths, opts)
        if cfg.classify.method != "none":
            run_stage("classify", cfg, paths, opts)
            # verify always writes verified.jsonl (B2 = copy), so it runs whenever classify ran
            run_stage("verify", cfg, paths, opts)
        run_stage("evaluate", cfg, paths, opts)
        return
    module_name, func_name = STAGES[name].split(":")
    getattr(importlib.import_module(module_name), func_name)(cfg, paths, replace(opts, stage=name))
