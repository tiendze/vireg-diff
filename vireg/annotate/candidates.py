"""Candidate new units for each old unit: an aid for finding new_ids faster (rules L1, L2).

For every old unit, rank the new units by TF-IDF cosine over words and word pairs, and show the
most distinctive phrases the two share ("cụm từ neo"). It never suggests labels, and the ranking is
only a hint: annotators still read both texts and decide. Give the same file to every annotator, so
that agreement between them stays comparable.

candidates.csv has one row per old unit in the same order as sheet.csv, so row N of one file is
row N of the other.
"""

from __future__ import annotations

import csv
import math
import re
from collections import Counter
from pathlib import Path

from vireg.annotate.sheet import _number, units
from vireg.schemas import DocTree, Node, short_id

_WORD = re.compile(r"\w+")
MAX_ANCHOR_WORDS = 2  # phrases counted for document frequency: words and word pairs
MAX_SPAN = 40  # longest shared run of words found as one anchor
SHOWN_WORDS = 8  # a longer run is cut to its first words + "…"
ANCHORS_SHOWN = 4


def _tokens(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def _ngrams(tokens: list[str], n: int) -> list[str]:
    return [" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


class _Index:
    """Document frequencies of 1..4-word phrases over all units of both versions."""

    def __init__(self, texts: list[str]) -> None:
        self.size = len(texts)
        self.df: Counter[str] = Counter()
        for text in texts:
            toks = _tokens(text)
            for n in range(1, MAX_ANCHOR_WORDS + 1):
                self.df.update(set(_ngrams(toks, n)))

    def idf(self, gram: str) -> float:
        return math.log((1 + self.size) / (1 + self.df[gram])) + 1

    def vector(self, text: str) -> dict[str, float]:
        toks = _tokens(text)
        counts = Counter(toks + _ngrams(toks, 2))
        vec = {g: (1 + math.log(c)) * self.idf(g) for g, c in counts.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {g: v / norm for g, v in vec.items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(g, 0.0) for g, v in a.items())


def anchors(old_text: str, new_text: str, index: _Index, k: int = ANCHORS_SHOWN) -> list[str]:
    """The k most distinctive word runs (2 to MAX_SPAN words) found in both texts.

    Each run is as long as possible, so overlapping pieces show up as one phrase. Runs are ranked
    by the summed rarity of their words, so a long run of common words does not win."""
    old_toks, new_toks = _tokens(old_text), _tokens(new_text)
    new_runs = {tuple(new_toks[i:i + n]) for n in range(2, MAX_SPAN + 1)
                for i in range(len(new_toks) - n + 1)}
    spans: list[tuple[int, int]] = []
    reach = 0
    for i in range(len(old_toks) - 1):
        j = i + 1
        while j < len(old_toks) and j - i < MAX_SPAN and tuple(old_toks[i:j + 1]) in new_runs:
            j += 1
        if j - i >= 2 and j > reach:  # not inside the previous run
            spans.append((i, j))
            reach = j
    found: dict[str, float] = {}
    for i, j in spans:
        words = old_toks[i:j]
        phrase = " ".join(words[:SHOWN_WORDS]) + (" …" if len(words) > SHOWN_WORDS else "")
        found[phrase] = max(found.get(phrase, 0.0), sum(index.idf(t) for t in words))
    ranked = sorted(found, key=lambda p: (-found[p], p))
    chosen: list[str] = []
    for p in ranked:
        if not any(p in c for c in chosen):
            chosen.append(p)
        if len(chosen) == k:
            break
    return chosen


Candidate = tuple[Node, float, list[str]]  # new unit, score in [0, 1], shared phrases


def rank(old: DocTree, new: DocTree, level: str, top: int = 3) -> list[tuple[Node, list[Candidate]]]:
    """For each old unit, up to `top` new units with score > 0, best first."""
    old_units, new_units = units(old, level), units(new, level)
    index = _Index([n.text for n in old_units + new_units])
    new_vecs = [(n, index.vector(n.text)) for n in new_units]
    result = []
    for o in old_units:
        ov = index.vector(o.text)
        scored = [(n, 1.0 if n.text == o.text else _cosine(ov, nv)) for n, nv in new_vecs]
        scored = sorted((s for s in scored if s[1] > 0), key=lambda s: -s[1])[:top]
        result.append((o, [(n, s, anchors(o.text, n.text, index)) for n, s in scored]))
    return result


def export_candidates(old: DocTree, new: DocTree, level: str, out_dir: Path, top: int = 3) -> Path:
    """Write out_dir/candidates.csv (UTF-8 with BOM, for Excel)."""
    cols = ["old_id", "old_number"]
    for i in range(1, top + 1):
        cols += [f"ung_vien_{i}", f"so_hieu_{i}", f"diem_{i}", f"neo_{i}"]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "candidates.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for o, cands in rank(old, new, level, top):
            row = {"old_id": short_id(o.id), "old_number": _number(old, o)}
            for i, (n, score, neo) in enumerate(cands, start=1):
                row.update({
                    f"ung_vien_{i}": short_id(n.id), f"so_hieu_{i}": _number(new, n),
                    f"diem_{i}": round(score * 100), f"neo_{i}": " | ".join(neo),
                })
            w.writerow(row)
    return path
