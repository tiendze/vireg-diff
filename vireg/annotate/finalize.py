"""Build the final gold of one document pair from two annotated sheets (Tasks 1.7, 1.8).

- `trial`: the sheet with the reconciled trial rows (every other row left empty). Its pairs get
  annotator "gold" and split "dev" (decision G3: trial pairs are forced into dev).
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


def finalize(
    old: DocTree, new: DocTree, reviewed: Path, reviewer: str,
    trial: Path | None = None, level: str = "khoan",
) -> tuple[list[GoldPair], set[str]]:
    """(pairs, trial node ids). Raises SheetError listing every problem."""
    trial_pairs = import_sheet(trial, old, new, TRIAL_ANNOTATOR, level) if trial else []
    trial_pairs = [p.model_copy(update={"split": "dev"}) for p in trial_pairs]
    main_pairs = import_sheet(reviewed, old, new, reviewer, level)
    pairs = trial_pairs + main_pairs

    problems = []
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
    trial_nodes = {i for p in trial_pairs for i in p.old_ids + p.new_ids}
    return pairs, trial_nodes
