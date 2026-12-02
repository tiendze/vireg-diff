"""Pick wrongly predicted rows into a CSV; the team fills the cause column by hand."""

import argparse
import csv
import random
from pathlib import Path

from vireg.config import load_config
from vireg.eval.b0 import side_nodes, side_text
from vireg.eval.gold import load_gold
from vireg.eval.metrics import Aligned, align_changes
from vireg.eval.stage import read_changes
from vireg.io import read_tree
from vireg.paths import Paths
from vireg.schemas import DocTree

FIELDS = ["pair_id", "kind", "gold", "pred", "old_text", "new_text", "explanation", "cause"]


def sample_errors(
    aligned: Aligned, trees: dict[tuple[str, str], DocTree], n: int = 30, seed: int = 2026
) -> list[dict[str, str]]:
    rows = []
    for g, c, pred in aligned:
        pred_indirect = c is not None and c.indirect
        label_wrong = pred != str(g.labels[0])
        indirect_wrong = g.indirect != pred_indirect
        if not (label_wrong or indirect_wrong):
            continue
        kind = "+".join(
            k for k, bad in (("label", label_wrong), ("indirect", indirect_wrong)) if bad
        )
        rows.append({
            "pair_id": g.pair_id,
            "kind": kind,
            "gold": "+".join(str(lab) for lab in g.labels) + (" (indirect)" if g.indirect else ""),
            "pred": pred + (" (indirect)" if pred_indirect else ""),
            "old_text": side_text(side_nodes(trees[(g.doc_pair, "old")], g.old_ids)),
            "new_text": side_text(side_nodes(trees[(g.doc_pair, "new")], g.new_ids)),
            "explanation": c.explanation if c is not None else "",
            "cause": "",
        })  # fmt: skip
    if len(rows) > n:
        keep = sorted(random.Random(seed).sample(range(len(rows)), n))
        rows = [rows[i] for i in keep]
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vireg.eval.errors", description="sample wrong predictions for error analysis"
    )
    parser.add_argument("--config", required=True, help="name of configs/<name>.yaml")
    parser.add_argument("--n", type=int, default=30)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out", required=True, help="output CSV")
    parser.add_argument("--root", help="project root (default: current directory)")
    args = parser.parse_args(argv)

    root = Path(args.root) if args.root else Path.cwd()
    paths = Paths(root)
    cfg = load_config(root / "configs" / f"{args.config}.yaml")
    if cfg.classify.method == "none":
        parser.error(f"config {cfg.name} has classify.method none: nothing to sample")
    gold = load_gold(paths, cfg.doc_pairs, cfg.split)
    changes = [c for dp in cfg.doc_pairs for c in read_changes(cfg, paths, dp)]
    trees = {(dp, s): read_tree(paths.tree(dp, s)) for dp in cfg.doc_pairs for s in ("old", "new")}
    aligned = align_changes(changes, gold)
    found = len(sample_errors(aligned, trees, n=len(aligned), seed=args.seed))
    rows = sample_errors(aligned, trees, args.n, args.seed)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"error rows found: {found}")
    print(f"rows written: {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
