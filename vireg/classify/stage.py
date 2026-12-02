"""Stage classify: pairs.jsonl (or gold pairs in oracle mode) -> changes.jsonl with C0/C1/C2/B1."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vireg.classify.b1 import run_b1
from vireg.classify.fewshot import load_fewshot
from vireg.classify.llm_classify import classify_pairs
from vireg.eval.b0 import heuristic_change
from vireg.eval.gold import load_gold
from vireg.io import read_jsonl, read_tree, write_jsonl
from vireg.llm.client import make_client
from vireg.schemas import Pair

if TYPE_CHECKING:
    from vireg.config import RunConfig
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts


def load_pairs(cfg: RunConfig, paths: Paths, dp: str) -> list[Pair]:
    if cfg.classify.oracle:
        # every gold row of the doc pair (dev and test): only the pairing is used, never the labels
        return [g.to_pair() for g in load_gold(paths, [dp], None)]
    return read_jsonl(paths.pairs(cfg.classify.match_from or cfg.name, dp), Pair)


def run(cfg: RunConfig, paths: Paths, opts: StageOpts) -> None:
    method = cfg.classify.method
    if method == "none":
        return
    fewshot = []
    if method == "c2" and cfg.classify.fewshot:
        fewshot = load_fewshot(paths.root / cfg.classify.fewshot, paths)
    for dp in opts.doc_pairs:
        old, new = read_tree(paths.tree(dp, "old")), read_tree(paths.tree(dp, "new"))
        if method == "c0":
            changes = [heuristic_change(p, old, new, "c0") for p in load_pairs(cfg, paths, dp)]
        else:
            client = make_client(cfg, paths, dp, opts)
            if method == "b1":
                changes = run_b1(old, new, cfg.match.level, client)
            else:
                changes = classify_pairs(load_pairs(cfg, paths, dp), old, new, method, client, fewshot)
            # reached only when every call succeeded (cache-only misses raise before this)
            client.write_log()
        write_jsonl(paths.changes(cfg.name, dp), changes)
