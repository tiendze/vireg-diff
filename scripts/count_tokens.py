"""Spike (Phase 2, Task 2.5): count tokens of whole documents with the model's own tokenizer (gate D4).

  python scripts/count_tokens.py --model Qwen/Qwen2.5-14B-Instruct-AWQ --doc-pair p1 p2 p3 p4 p5

Needs `transformers` (installed together with vLLM on Kaggle) and data/parsed/<dp>/{old,new}.tree.json.
"""

import argparse
import json
import sys
from pathlib import Path

from vireg.io import read_tree
from vireg.paths import Paths


def count(tokenizer, paths: Paths, dp: str) -> dict:
    rec = {"doc_pair": dp}
    for side in ("old", "new"):
        text = read_tree(paths.tree(dp, side)).text
        rec[f"{side}_chars"] = len(text)
        rec[f"{side}_tokens"] = len(tokenizer.encode(text))
    rec["total_tokens"] = rec["old_tokens"] + rec["new_tokens"]
    rec["chars_per_token"] = round((rec["old_chars"] + rec["new_chars"]) / max(rec["total_tokens"], 1), 2)
    return rec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", required=True)
    ap.add_argument("--doc-pair", nargs="+", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="spike_results.jsonl")
    args = ap.parse_args(argv)

    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    paths = Paths(Path(args.root))
    with open(args.out, "a", encoding="utf-8") as f:
        for dp in args.doc_pair:
            rec = {"test": "count_tokens", "model": args.model, **count(tokenizer, paths, dp)}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(json.dumps(rec, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
