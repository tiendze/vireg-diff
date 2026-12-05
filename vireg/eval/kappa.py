"""Agreement between two annotators of the same doc pair, and the list a third person adjudicates."""

import argparse
import csv
from pathlib import Path

from sklearn.metrics import cohen_kappa_score

from vireg.io import read_jsonl
from vireg.paths import Paths
from vireg.schemas import GoldPair

FIELDS = ["kind", "pair_id", "label_a", "label_b", "indirect_a", "indirect_b", "evidence_a",
          "evidence_b"]  # fmt: skip


def _kappa(x: list[str], y: list[str]) -> float:
    if not x:
        return float("nan")
    if x == y:  # sklearn returns nan for one identical constant label
        return 1.0
    return float(cohen_kappa_score(x, y))


def _node_owner(rows: list[GoldPair]) -> dict[str, str]:
    owner: dict[str, str] = {}
    for r in rows:
        for node in r.old_ids + r.new_ids:
            if node in owner:
                raise ValueError(f"node {node} is in more than one row")
            owner[node] = r.pair_id
    return owner


def _by_pair_id(rows: list[GoldPair]) -> dict[str, GoldPair]:
    out: dict[str, GoldPair] = {}
    for r in rows:
        if r.pair_id in out:
            raise ValueError(f"pair {r.pair_id} is in more than one row")
        out[r.pair_id] = r
    return out


def match_kappa(a: list[GoldPair], b: list[GoldPair]) -> float:
    owner_a, owner_b = _node_owner(a), _node_owner(b)
    nodes = sorted(owner_a.keys() | owner_b.keys())
    return _kappa([owner_a.get(n, "-") for n in nodes], [owner_b.get(n, "-") for n in nodes])


def label_kappa(a: list[GoldPair], b: list[GoldPair]) -> float:
    by_a, by_b = _by_pair_id(a), _by_pair_id(b)
    common = sorted(by_a.keys() & by_b.keys())
    return _kappa(
        [str(by_a[p].labels[0]) for p in common], [str(by_b[p].labels[0]) for p in common]
    )


def _side(r: GoldPair | None) -> tuple[str, str, str]:
    if r is None:
        return "", "", ""
    return "+".join(str(lab) for lab in r.labels), str(r.indirect).lower(), r.evidence


def disagreements(a: list[GoldPair], b: list[GoldPair]) -> list[dict[str, str]]:
    by_a, by_b = _by_pair_id(a), _by_pair_id(b)
    out = []
    for pair_id in sorted(by_a.keys() | by_b.keys()):
        ra, rb = by_a.get(pair_id), by_b.get(pair_id)
        if ra is None or rb is None:
            kind = "match"
        elif ra.labels != rb.labels:
            kind = "label"
        elif ra.indirect != rb.indirect:
            kind = "indirect"
        else:
            continue
        (label_a, indirect_a, evidence_a), (label_b, indirect_b, evidence_b) = _side(ra), _side(rb)
        out.append(dict(zip(FIELDS, [kind, pair_id, label_a, label_b, indirect_a, indirect_b,
                                     evidence_a, evidence_b])))  # fmt: skip
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vireg.eval.kappa", description="Cohen's kappa and disagreement list"
    )
    parser.add_argument("--root", help="project root (default: current directory)")
    parser.add_argument("--doc-pair", required=True, nargs="+", help="one or more, rows are pooled")
    parser.add_argument("--a", required=True, help="annotator name (file under annotators/)")
    parser.add_argument("--b", required=True)
    parser.add_argument("--out", required=True, help="disagreements CSV")
    args = parser.parse_args(argv)
    repeated = sorted({d for d in args.doc_pair if args.doc_pair.count(d) > 1})
    if repeated:
        parser.error(f"doc pair given more than once: {', '.join(repeated)}")

    paths = Paths(Path(args.root) if args.root else Path.cwd())
    a = [r for dp in args.doc_pair for r in read_jsonl(paths.annotator_file(dp, args.a), GoldPair)]
    b = [r for dp in args.doc_pair for r in read_jsonl(paths.annotator_file(dp, args.b), GoldPair)]
    rows = disagreements(a, b)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    owner_a, owner_b = _node_owner(a), _node_owner(b)
    common = {r.pair_id for r in a} & {r.pair_id for r in b}
    print(f"match_kappa={match_kappa(a, b):.3f} units={len(owner_a.keys() | owner_b.keys())}")
    print(f"label_kappa={label_kappa(a, b):.3f} pairs={len(common)}")
    print(f"only_a_nodes={len(owner_a.keys() - owner_b.keys())}")
    print(f"only_b_nodes={len(owner_b.keys() - owner_a.keys())}")
    print(f"disagreements={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
