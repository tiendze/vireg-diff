"""Stage classify: pairs.jsonl (or gold pairs in oracle mode) -> changes.jsonl with C0/C1/C2/B1."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vireg.classify.b1 import run_b1
from vireg.classify.fewshot import load_fewshot
from vireg.classify.llm_classify import classify_pairs
from vireg.eval.b0 import heuristic_change
from vireg.eval.gold import load_gold
from vireg.io import read_jsonl, read_tree, write_jsonl
from vireg.llm.backends import make_backend
from vireg.llm.client import CacheMissError, LLMClient, make_client
from vireg.schemas import Pair

if TYPE_CHECKING:
    from vireg.config import LLMCfg, RunConfig
    from vireg.llm.backends import BackendRequest, BackendResult
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts


class SharedBackend:
    """One model for every doc pair of the stage: built on the first request, never in cache-only."""

    def __init__(self, cfg: LLMCfg):
        self.cfg = cfg
        self._backend = None

    def generate(self, reqs: list[BackendRequest]) -> list[BackendResult]:
        if self._backend is None:
            self._backend = make_backend(self.cfg)
        return self._backend.generate(reqs)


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
    backend = SharedBackend(cfg.llm) if cfg.llm is not None else None
    results: list[tuple[str, list, LLMClient | None]] = []
    missing: list[str] = []
    for dp in opts.doc_pairs:
        old, new = read_tree(paths.tree(dp, "old")), read_tree(paths.tree(dp, "new"))
        if method == "c0":
            results.append((dp, [heuristic_change(p, old, new, "c0") for p in load_pairs(cfg, paths, dp)], None))
            continue
        client = make_client(cfg, paths, dp, opts, backend)
        try:
            if method == "b1":
                changes = run_b1(old, new, cfg.match.level, client)
            else:
                changes = classify_pairs(load_pairs(cfg, paths, dp), old, new, method, client, fewshot)
        except CacheMissError as err:
            missing += err.keys  # keep going so the error lists the misses of every doc pair
            continue
        results.append((dp, changes, client))
    if missing:
        raise CacheMissError(missing)
    # nothing is written until every doc pair succeeded, so a failed run never mixes old and new files
    for dp, changes, client in results:
        write_jsonl(paths.changes(cfg.name, dp), changes)
        if client is not None:
            client.write_log()
