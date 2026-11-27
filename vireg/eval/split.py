"""One-off stratified dev/test split of the gold set. Rows that already have a split are kept."""

import argparse
import random
from collections import Counter
from pathlib import Path

from vireg.eval.gold import load_gold
from vireg.io import write_jsonl
from vireg.paths import Paths
from vireg.schemas import GoldPair


def assign_split(
    gold: list[GoldPair],
    dev_size: int = 50,
    seed: int = 2026,
    force_dev_nodes: set[str] | frozenset[str] = frozenset(),
) -> list[GoldPair]:
    out = list(gold)
    # 1. rows touching a forced node are dev
    for i, row in enumerate(out):
        if row.split is None and force_dev_nodes.intersection(row.old_ids + row.new_ids):
            out[i] = row.model_copy(update={"split": "dev"})
    # 2. remaining dev quota
    quota = max(0, dev_size - sum(row.split == "dev" for row in out))
    # 3. split the quota over (doc_pair, difficulty) strata by largest remainder
    strata: dict[tuple[str, str], list[int]] = {}
    for i, row in enumerate(out):
        if row.split is None:
            strata.setdefault((row.doc_pair, row.difficulty), []).append(i)
    total = sum(len(idx) for idx in strata.values())
    quota = min(quota, total)
    share = {key: divmod(quota * len(idx), total) for key, idx in strata.items()} if total else {}
    take = {key: q for key, (q, _) in share.items()}
    by_remainder = sorted(share, key=lambda key: (-share[key][1], key))
    for key in by_remainder[: quota - sum(take.values())]:
        take[key] += 1
    # 4. sample inside each stratum
    for key, idx in strata.items():
        idx = sorted(idx, key=lambda i: (out[i].pair_id, i))
        dev = set(random.Random(f"{seed}:{key[0]}:{key[1]}").sample(idx, take[key]))
        # 5. the rest is test
        for i in idx:
            out[i] = out[i].model_copy(update={"split": "dev" if i in dev else "test"})
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vireg.eval.split", description="stratified dev/test split"
    )
    parser.add_argument("--root", help="project root (default: current directory)")
    parser.add_argument("--doc-pairs", nargs="+", required=True)
    parser.add_argument("--dev-size", type=int, default=50)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--force-dev-nodes", help="text file, one node id per line")
    args = parser.parse_args(argv)

    paths = Paths(Path(args.root) if args.root else Path.cwd())
    forced: set[str] = set()
    if args.force_dev_nodes:
        text = Path(args.force_dev_nodes).read_text(encoding="utf-8-sig")
        forced = {line.strip() for line in text.splitlines() if line.strip()}
    if len(set(args.doc_pairs)) != len(args.doc_pairs):
        parser.error("--doc-pairs has a repeated name")
    per_file = {dp: load_gold(paths, [dp], None) for dp in args.doc_pairs}
    for dp, rows in per_file.items():
        stray = [row.pair_id for row in rows if row.doc_pair != dp]
        if stray:
            parser.error(f"{paths.gold_pairs(dp)}: rows with another doc_pair: {stray}")
    gold = [row for rows in per_file.values() for row in rows]
    dup_pairs = sorted(p for p, n in Counter(row.pair_id for row in gold).items() if n > 1)
    node_rows = Counter(n for row in gold for n in set(row.old_ids + row.new_ids))
    dup_nodes = sorted(n for n, k in node_rows.items() if k > 1)
    if dup_pairs or dup_nodes:
        parser.error(
            f"duplicate pair_id: {dup_pairs}; node ids in more than one row: {dup_nodes}"
        )
    result = assign_split(gold, args.dev_size, args.seed, forced)

    start = 0
    for dp, rows in per_file.items():
        write_jsonl(paths.gold_pairs(dp), result[start : start + len(rows)])
        start += len(rows)

    tally = Counter((row.doc_pair, row.difficulty, row.split) for row in result)
    for dp, difficulty in sorted({key[:2] for key in tally}):
        dev, test = tally[(dp, difficulty, "dev")], tally[(dp, difficulty, "test")]
        print(f"{dp} {difficulty}: dev={dev} test={test}")
    used = {node for row in gold for node in row.old_ids + row.new_ids}
    unmatched = sorted(forced - used)
    if unmatched:
        print(f"forced ids matching no gold row: {len(unmatched)}")
        for node in unmatched:
            print(f"  {node}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
