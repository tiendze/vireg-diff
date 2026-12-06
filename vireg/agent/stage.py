"""Stage verify: changes.jsonl -> verified.jsonl (Verifier, then Reference Resolver). Both off = B2 = plain copy."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vireg.agent.resolver import resolve_all
from vireg.agent.verifier import verify_changes
from vireg.classify.stage import SharedBackend
from vireg.io import read_jsonl, read_tree, write_jsonl
from vireg.llm.client import CacheMissError, LLMClient, make_client
from vireg.schemas import Change

if TYPE_CHECKING:
    from vireg.config import RunConfig
    from vireg.paths import Paths
    from vireg.pipeline import StageOpts


def run(cfg: RunConfig, paths: Paths, opts: StageOpts) -> None:
    v = cfg.verify
    use_llm = v.verifier or v.resolver
    llm = cfg.verify_llm
    backend = SharedBackend(llm) if use_llm and llm is not None else None
    results: list[tuple[str, list[Change], LLMClient | None]] = []
    missing: list[str] = []
    for dp in opts.doc_pairs:
        changes = read_jsonl(paths.changes(cfg.name, dp), Change)
        if not use_llm:
            results.append((dp, changes, None))
            continue
        trees = {"old": read_tree(paths.tree(dp, "old")), "new": read_tree(paths.tree(dp, "new"))}
        client = make_client(cfg, paths, dp, opts, backend, llm=llm)
        try:
            if v.verifier:
                changes = verify_changes(changes, trees, client)
            if v.resolver:
                changes = resolve_all(changes, trees, client, max_steps=v.max_steps)
        except CacheMissError as err:
            missing += err.keys  # keep going so the error lists the misses of every doc pair
            continue
        results.append((dp, changes, client))
    if missing:
        raise CacheMissError(missing)
    # nothing is written until every doc pair succeeded, so a failed run never mixes old and new files
    for dp, changes, client in results:
        write_jsonl(paths.verified(cfg.name, dp), changes)
        if client is not None:
            client.write_log()
