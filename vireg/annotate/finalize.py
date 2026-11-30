"""Build the final gold of one document pair from two annotated sheets (Tasks 1.7, 1.8).

- `trial`: the sheet with the reconciled trial rows (every other row left empty). Its pairs get
  `trial_annotator` (default "gold") and split "dev" (decision G3: trial pairs are forced into dev).
  A trial row and a reviewed row that point to the same new unit are merged into one pair (L3).
- `reviewed`: the sheet with every other row, after people reviewed it (trial rows left empty).
  Its pairs keep split None; Phase 5 assigns dev/test later.

Together the two sheets must cover every old unit exactly once, and no new unit may belong to two
pairs. New units no pair points to become ADDED. The node ids of the trial pairs are returned so
they can be written to gold/trial_node_ids.txt.
"""

from __future__ import annotations

from pathlib import Path

from vireg.annotate.sheet import SheetError, _covered, has_crossref, import_sheet, units
from vireg.schemas import DocTree, GoldPair, Label, make_pair_id, short_id

TRIAL_ANNOTATOR = "gold"


def _merge_across(trial_pairs: list[GoldPair], main_pairs: list[GoldPair],
                  problems: list[str]) -> list[GoldPair]:
    """A trial row and a reviewed row pointing to the same single new unit form one many-to-1
    pair (rule L3 across the two sheets). The merged pair is a trial pair: split dev."""
    by_new = {p.new_ids[0]: p for p in main_pairs if p.old_ids and len(p.new_ids) == 1}
    merged, used = [], set()
    for t in trial_pairs:
        m = by_new.get(t.new_ids[0]) if t.old_ids and len(t.new_ids) == 1 else None
        if m is None:
            merged.append(t)
            continue
        if set(t.labels) != set(m.labels):
            problems.append(f"{short_id(t.new_ids[0])!r} vừa thuộc hàng gán thử vừa thuộc hàng đã duyệt "
                            f"nhưng nhãn khác nhau ({t.pair_id} / {m.pair_id})")
            merged.append(t)
            continue
        old_ids = t.old_ids + m.old_ids
        merged.append(t.model_copy(update={
            "pair_id": make_pair_id(old_ids, t.new_ids), "old_ids": old_ids,
            "indirect": t.indirect or m.indirect,
            "via_refs": t.via_refs + [v for v in m.via_refs if v not in t.via_refs],
            "difficulty": "hard", "has_crossref": t.has_crossref or m.has_crossref,
            "evidence": " | ".join(e for e in (t.evidence, m.evidence) if e),
        }))
        used.add(m.pair_id)
    return merged + [p for p in main_pairs if p.pair_id not in used]


def finalize(
    old: DocTree, new: DocTree, reviewed: Path, reviewer: str,
    trial: Path | None = None, level: str = "khoan", trial_annotator: str = TRIAL_ANNOTATOR,
) -> tuple[list[GoldPair], set[str]]:
    """(pairs, trial node ids). Raises SheetError listing every problem."""
    trial_pairs = import_sheet(trial, old, new, trial_annotator, level) if trial else []
    trial_pairs = [p.model_copy(update={"split": "dev"}) for p in trial_pairs]
    trial_nodes = {i for p in trial_pairs for i in p.old_ids + p.new_ids}
    main_pairs = import_sheet(reviewed, old, new, reviewer, level)

    problems: list[str] = []
    pairs = _merge_across(trial_pairs, main_pairs, problems)
    owner: dict[str, str] = {}
    for p in pairs:
        for i in p.old_ids + p.new_ids:
            if i in owner and owner[i] != p.pair_id:
                problems.append(f"{short_id(i)!r} nằm trong hai cặp: {owner[i]} và {p.pair_id}")
            owner.setdefault(i, p.pair_id)
    used_old = {i for p in pairs for i in p.old_ids}
    problems += [f"Khoản cũ {short_id(n.id)!r} chưa được gán ở sheet nào"
                 for n in units(old, level) if n.id not in used_old]
    if problems:
        raise SheetError(reviewed, problems)

    used_new = {i for p in pairs for i in p.new_ids}
    for n in units(new, level):
        if not _covered(n.id, used_new):
            pairs.append(GoldPair(
                pair_id=make_pair_id([], [n.id]), doc_pair=old.doc_pair, old_ids=[],
                new_ids=[n.id], labels=[Label.ADDED], difficulty="hard",
                has_crossref=has_crossref(new, n), annotator=reviewer,
            ))
    return pairs, trial_nodes
