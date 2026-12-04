"""Copy LLM cache records made before vLLM hardware settings left the cache key to their new key.

Cache records made by Kaggle runs before this change hash `max_model_len`, `tensor_parallel_size`... into
their key, so `--cache-only` no longer finds them. Each record stores its messages and params, so the
new key can be computed without calling the model. Old records are kept (branches on the old code still
use them). Run from the repo root, passing every config whose cache should move:
  python scripts/migrate_cache_keys.py --config configs/c1.yaml configs/c2.yaml configs/b1.yaml
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

from vireg.config import LLMCfg
from vireg.llm.cache import DiskCache, cache_key
from vireg.llm.client import RUNTIME_EXTRA_KEYS
from vireg.paths import Paths


def migrate(cache_root: Path, cfgs: list[LLMCfg]) -> dict:
    cache = DiskCache(cache_root)
    models = sorted({(c.backend, c.model, c.model_version) for c in cfgs})
    report = {"records": 0, "copied": 0, "already": 0, "unchanged": 0, "unmatched": []}
    for path in sorted(cache.root.rglob("*.json")):
        old = path.stem
        record = cache.get(old)
        report["records"] += 1
        req = record["request"]
        params = {**req["params"], "extra": {k: v for k, v in req["params"]["extra"].items()
                                             if k not in RUNTIME_EXTRA_KEYS}}
        # the record does not store backend/model/version: find the one that reproduces its file name,
        # either the old key (raw params) or the new one (a copy made by an earlier migration)
        new = next((n for m in models
                    for n in [cache_key(*m, req["messages"], params)]
                    if old in (n, cache_key(*m, req["messages"], req["params"]))), None)
        if new is None:
            report["unmatched"].append(old)
            continue
        if new == old:
            report["unchanged"] += 1
        elif cache.has(new):
            report["already"] += 1
        else:
            cache.put(new, record)
            report["copied"] += 1
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", nargs="+", required=True)
    ap.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    # only the llm block is read, so configs from other branches load even if their other blocks differ
    cfgs = [LLMCfg.model_validate(yaml.safe_load(Path(p).read_text(encoding="utf-8"))["llm"]) for p in args.config]
    report = migrate(Paths(Path(args.root)).llm_cache_dir(), cfgs)
    # unmatched = made by a model that none of the given configs names; left as they are
    report["unmatched"] = len(report["unmatched"])
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
