"""C2 few-shot examples: hand-picked dev gold rows only. Anything outside dev raises LeakError."""

from collections import Counter
from pathlib import Path

import yaml

from vireg.classify.prompts import render_side
from vireg.io import read_jsonl, read_tree
from vireg.paths import Paths
from vireg.schemas import Citation, DocTree, GoldPair


class LeakError(Exception):
    """A few-shot example is not a dev row: using it would leak test labels into the prompt."""


def _doc_pair(pair_id: str) -> str:
    return next(part for part in pair_id.split("|") if part != "-").split("@")[0]


def _first_sentence(tree: DocTree, node_id: str) -> Citation:
    node = tree.node(node_id)
    text = node.text.split("\n")[0].split(". ")[0][:160]
    start = node.span.char_start
    return Citation(side=tree.side, node_id=node_id, quote=text, char_start=start, char_end=start + len(text))


def load_fewshot(path: Path, paths: Paths) -> list[tuple[GoldPair, str, str]]:
    """YAML `pairs: [pair_id, ...]` -> [(gold, rendered old side, rendered new side)].

    Rows without citations get the first sentence of each side, so the example still shows the
    citation format. At most one example per main label (labels[0]).
    """
    wanted = yaml.safe_load(Path(path).read_text(encoding="utf-8"))["pairs"]
    out = []
    for pair_id in wanted:
        dp = _doc_pair(pair_id)
        row = next((g for g in read_jsonl(paths.gold_pairs(dp), GoldPair) if g.pair_id == pair_id), None)
        if row is None:
            raise ValueError(f"few-shot pair {pair_id} not in gold of {dp}")
        if row.split != "dev":
            raise LeakError(f"few-shot pair {pair_id} has split={row.split!r}; only dev rows are allowed")
        old, new = read_tree(paths.tree(dp, "old")), read_tree(paths.tree(dp, "new"))
        if not row.citations:
            cites = [_first_sentence(old, i) for i in row.old_ids[:1]] + [
                _first_sentence(new, i) for i in row.new_ids[:1]
            ]
            row = row.model_copy(update={"citations": cites})
        out.append((row, render_side(old, row.old_ids), render_side(new, row.new_ids)))
    dup = [label for label, n in Counter(g.labels[0] for g, _, _ in out).items() if n > 1]
    if dup:
        raise ValueError(f"more than one few-shot example for main label(s) {dup}")
    return out

