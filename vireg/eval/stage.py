"""Stage evaluate: score one run against the gold rows of its split, write runs/<cfg>/metrics.json."""

from __future__ import annotations

import json
import math
from typing import TYPE_CHECKING

from vireg.eval.gold import load_gold
from vireg.eval.match_metrics import mrr, pair_prf, recall_at_k
from vireg.eval.metrics import (
    align_changes,
    citation_accuracy,
    classification_metrics,
    detection_metrics,
    indirect_metrics,
    ops_metrics,
)
from vireg.io import read_jsonl, read_tree
from vireg.schemas import Change, LLMCallLog, Pair

if TYPE_CHECKING:
    from vireg.config import RunConfig
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts


def _nan_to_none(x):
    if isinstance(x, float) and math.isnan(x):
        return None
    if isinstance(x, dict):
        return {k: _nan_to_none(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_nan_to_none(v) for v in x]
    return x


def _read_changes(cfg: RunConfig, paths: Paths, dp: str) -> list[Change]:
    verified, changes = paths.verified(cfg.name, dp), paths.changes(cfg.name, dp)
    for path in (verified, changes):
        if path.exists():
            return read_jsonl(path, Change)
    raise FileNotFoundError(f"neither {verified} nor {changes} exists")


def run(cfg: RunConfig, paths: Paths, opts: StageOpts) -> None:
    dps = opts.doc_pairs
    gold = load_gold(paths, dps, cfg.split)
    subsets = {
        "all": gold,
        "easy": [g for g in gold if g.difficulty == "easy"],
        "hard": [g for g in gold if g.difficulty == "hard"],
    }
    out: dict = {
        "config": cfg.name,
        "split": cfg.split,
        "n_gold": len(gold),
        "doc_pairs": sorted(dps),
        "matching": None,
        "classification": None,
        "detection": None,
        "indirect": None,
        "citation": None,
    }
    if cfg.match.method != "none" and not cfg.classify.oracle:
        pred = [p for dp in dps for p in read_jsonl(paths.pairs(cfg.name, dp), Pair)]
        out["matching"] = {
            name: {**recall_at_k(pred, sub), "mrr": mrr(pred, sub), **pair_prf(pred, sub)}
            for name, sub in subsets.items()
        }
    if cfg.classify.method != "none":
        changes = [c for dp in dps for c in _read_changes(cfg, paths, dp)]
        trees = {(dp, s): read_tree(paths.tree(dp, s)) for dp in dps for s in ("old", "new")}
        aligned = {name: align_changes(changes, sub) for name, sub in subsets.items()}
        out["classification"] = {n: classification_metrics(a) for n, a in aligned.items()}
        out["detection"] = {n: detection_metrics(a) for n, a in aligned.items()}
        out["indirect"] = {n: indirect_metrics(a) for n, a in aligned.items()}
        out["citation"] = {
            n: citation_accuracy([c for _, c, _ in a if c is not None], trees)
            for n, a in aligned.items()
        }
    logs = [
        entry
        for dp in dps
        for f in sorted(paths.run_dir(cfg.name, dp).glob("llm_calls.*.jsonl"))
        for entry in read_jsonl(f, LLMCallLog)
    ]
    out["ops"] = {"all": ops_metrics(logs)}
    text = json.dumps(_nan_to_none(out), indent=2, ensure_ascii=False, allow_nan=False)
    dst = paths.metrics(cfg.name)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
