"""Select a matching threshold on dev gold using cached retrieval scores."""

import argparse
from decimal import Decimal, InvalidOperation
from math import isfinite
from pathlib import Path

from pydantic import TypeAdapter

from vireg.annotate.sheet import units
from vireg.config import RunConfig, load_config
from vireg.eval.gold import load_gold
from vireg.eval.match_metrics import pair_prf
from vireg.io import read_tree
from vireg.matching import Ranked
from vireg.matching.assemble import assemble_pairs
from vireg.paths import Paths

_RANKING = TypeAdapter(Ranked)


def tune_threshold(
    paths: Paths, cfg: RunConfig, grid: list[float]
) -> tuple[float, list[dict[str, float]]]:
    """Score each threshold on dev; prefer the smaller threshold if F1 ties."""
    if cfg.split != "dev":
        raise ValueError("Threshold tuning requires a dev config")
    if cfg.match.decision != "ranked":
        raise ValueError("Threshold tuning requires the ranked matching decision")
    if cfg.match.method in {"none", "a0"}:
        raise ValueError("Threshold tuning requires a scored matcher (a1–a4)")
    if not grid or not all(isfinite(threshold) for threshold in grid):
        raise ValueError("Threshold grid must contain finite values")

    gold = load_gold(paths, cfg.doc_pairs, split="dev")
    if not gold:
        raise ValueError("No dev gold for the configured document pairs")

    level = cfg.match.level
    inputs = []
    for doc_pair in cfg.doc_pairs:
        old = read_tree(paths.tree(doc_pair, "old"))
        new = read_tree(paths.tree(doc_pair, "new"))
        ranked = _RANKING.validate_json(paths.scores(cfg.name, doc_pair).read_bytes())
        inputs.append((
            doc_pair,
            [node.id for node in units(old, level)],
            [node.id for node in units(new, level)],
            ranked,
        ))

    rows = []
    for threshold in grid:
        pairs = [
            pair
            for doc_pair, old_ids, new_ids, ranked in inputs
            for pair in assemble_pairs(
                doc_pair, old_ids, new_ids, ranked, threshold, cfg.match.method, cfg.match.top_k
            )
        ]
        rows.append({"threshold": threshold, **pair_prf(pairs, gold)})

    best = min(rows, key=lambda row: (-row["f1"], row["threshold"]))
    return best["threshold"], rows


def _parse_grid(value: str) -> list[float]:
    message = "expected start:stop:step with finite values, start <= stop and step > 0"
    try:
        start, stop, step = (Decimal(part) for part in value.split(":"))
    except (InvalidOperation, ValueError) as exc:
        raise argparse.ArgumentTypeError(message) from exc
    if not all(part.is_finite() for part in (start, stop, step)) or start > stop or step <= 0:
        raise argparse.ArgumentTypeError(message)
    count = int((stop - start) // step) + 1
    return [float(start + i * step) for i in range(count)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tune the matching threshold on dev gold")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--grid", required=True, type=_parse_grid, metavar="START:STOP:STEP")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)

    try:
        best, rows = tune_threshold(Paths(args.root), load_config(args.config), args.grid)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("threshold\tprecision\trecall\tf1")
    for row in rows:
        print(f"{row['threshold']:g}\t{row['precision']:.4f}\t{row['recall']:.4f}\t{row['f1']:.4f}")
    print(f"Best threshold: {best:g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
