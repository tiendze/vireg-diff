"""python -m vireg.synth --source p1 --side old --seed 2026 --n-per-kind 10 --max-xref 15 --level dieu

Writes data/parsed/synth-<source>-*/{old,new}.tree.json and gold/synth-<source>-*/pairs.jsonl under --root.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path
from random import Random

from vireg.annotate.sheet import LEVELS
from vireg.io import read_tree, write_jsonl, write_tree
from vireg.paths import Paths
from vireg.synth.generate import make_basic, make_xref_cases


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m vireg.synth",
                                     description="sinh cặp văn bản tổng hợp có nhãn gold biết trước")
    parser.add_argument("--source", required=True, help="doc_pair nguồn, ví dụ p1")
    parser.add_argument("--side", required=True, choices=["old", "new"], help="phiên bản làm gốc")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--n-per-kind", type=int, default=10, help="số Khoản sửa mỗi loại phép")
    parser.add_argument("--max-xref", type=int, default=15, help="số ca tham chiếu chéo tối đa")
    parser.add_argument("--level", required=True, choices=LEVELS, help="mức của dòng gold")
    parser.add_argument("--root", help="thư mục gốc dữ liệu (mặc định: thư mục hiện tại)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = Paths(Path(args.root) if args.root else Path.cwd())
    src = read_tree(paths.tree(args.source, args.side))
    rng = Random(args.seed)
    prefix = f"synth-{args.source}"
    cases = [make_basic(src, rng, args.n_per_kind, args.level, prefix)]
    cases += make_xref_cases(src, rng, args.max_xref, args.level, prefix)
    for old, new, gold in cases:
        dp = old.doc_pair
        write_tree(paths.tree(dp, "old"), old)
        write_tree(paths.tree(dp, "new"), new)
        write_jsonl(paths.gold_pairs(dp), gold)
    kinds = Counter(p.evidence.removeprefix("synth:") for p in cases[0][2] if p.evidence)
    print(f"{prefix}-basic: " + ", ".join(f"{k}={kinds[k]}" for k in sorted(kinds)) + f" ({len(cases[0][2])} dòng gold)")
    print(f"ca xref: {len(cases) - 1}")
    print("doc_pair đã ghi: " + " ".join(old.doc_pair for old, _, _ in cases))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    raise SystemExit(main())
