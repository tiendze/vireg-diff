"""Annotation sheets (Task 1.6): export a CSV for annotators, import the filled CSV as GoldPair.

sheet.csv has one row per old unit at the chosen level (master D1):
- level "dieu": every Điều;
- level "khoan": every Khoản, plus every Điều that has no Khoản (architecture 5.7).
new_nodes.csv lists the new units the same way, so annotators can look up new ids.

Filling a row (cells with several values are separated by ";"):
- new_ids: short ids of the new units ("d5/k2"); empty + labels DELETED = the old unit was removed.
- labels: one or more Label names. A row with no new_ids and no labels is "not annotated yet".
- indirect: 1/0. Required on rows with has_refs = 1; empty elsewhere means 0.
- via_refs: ids the indirect change goes through (old side first, as in S11).
- An extra row with an empty old_id, new_ids and labels ADDED marks a new unit as added.

Import merges rows that point to the same single new unit into one many-to-1 pair, and, when every
row is annotated, turns each new unit no row points to into an ADDED pair. All errors are collected
and raised together in one SheetError, with the spreadsheet row number of each.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from vireg.parsing.refs import term_usage
from vireg.schemas import DocTree, GoldPair, Label, Node, make_pair_id, short_id

LEVELS = ("dieu", "khoan")
SHEET_COLUMNS = [
    "old_id", "old_number", "old_title", "old_text", "has_refs",
    "new_ids", "labels", "indirect", "via_refs", "evidence",
]
NEW_COLUMNS = ["new_id", "new_number", "new_title", "new_text", "has_refs"]
_TRUE = {"1", "x", "true", "yes", "có", "co"}
_FALSE = {"0", "false", "no", "không", "khong"}


class SheetError(ValueError):
    """Every problem found in one sheet, one per line."""

    def __init__(self, path: Path, problems: list[str]) -> None:
        self.problems = problems
        super().__init__(f"{path}: {len(problems)} lỗi\n" + "\n".join(problems))


# --- units -----------------------------------------------------------------------------------


def units(tree: DocTree, level: str) -> list[Node]:
    """The nodes annotated as one unit at `level`, in document order."""
    if level == "dieu":
        return tree.nodes_at("dieu")
    if level == "khoan":
        with_khoan = {n.parent_id for n in tree.nodes if n.level == "khoan"}
        return [
            n for n in tree.nodes
            if n.level == "khoan" or (n.level == "dieu" and n.id not in with_khoan)
        ]
    raise ValueError(f"level must be one of {LEVELS}, got {level!r}")


def has_crossref(tree: DocTree, node: Node) -> bool:
    """The node or one of its descendants has refs or uses a glossary term (Task 1.4)."""
    family = [n for n in tree.nodes if n.id == node.id or n.id.startswith(node.id + "/")]
    return any(n.refs or term_usage(n, tree) for n in family)


def _dieu_of(tree: DocTree, node: Node) -> Node:
    while node.level != "dieu" and node.parent_id is not None:
        node = tree.node(node.parent_id)
    return node


def _number(tree: DocTree, node: Node) -> str:
    dieu = _dieu_of(tree, node)
    if node.level == "khoan":
        return f"Điều {dieu.number} khoản {node.number}"
    return f"Điều {node.number}"


# --- export ----------------------------------------------------------------------------------


def export_sheet(old: DocTree, new: DocTree, level: str, out_dir: Path) -> tuple[Path, Path]:
    """Write out_dir/sheet.csv and out_dir/new_nodes.csv (UTF-8 with BOM, for Excel).

    A row is prefilled only when exactly one old unit and exactly one new unit have that same text:
    new_ids + UNCHANGED, or MOVED when the short ids differ (G1, option B: same text, new number or
    place). indirect is never prefilled: empty means 0 on rows without has_refs, and rows with
    has_refs need a person to fill it.
    """
    old_units, new_units = units(old, level), units(new, level)
    old_count: dict[str, int] = {}
    for n in old_units:
        old_count[n.text] = old_count.get(n.text, 0) + 1
    new_by_text: dict[str, list[Node]] = {}
    for n in new_units:
        new_by_text.setdefault(n.text, []).append(n)

    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = out_dir / "sheet.csv"
    with sheet.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, SHEET_COLUMNS)
        w.writeheader()
        for n in old_units:
            refs = has_crossref(old, n)
            row = {
                "old_id": short_id(n.id), "old_number": _number(old, n),
                "old_title": _dieu_of(old, n).title, "old_text": n.text,
                "has_refs": "1" if refs else "",
            }
            same = new_by_text.get(n.text, [])
            if old_count[n.text] == 1 and len(same) == 1:
                moved = short_id(same[0].id) != short_id(n.id)  # quyết định G1, phương án B
                label = Label.MOVED if moved else Label.UNCHANGED
                # indirect stays empty: rows without has_refs read empty as 0 (guide v1, mục 7),
                # rows with has_refs need a person to check
                row.update(new_ids=short_id(same[0].id), labels=label.value)
            w.writerow(row)

    new_sheet = out_dir / "new_nodes.csv"
    with new_sheet.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, NEW_COLUMNS)
        w.writeheader()
        for n in new_units:
            w.writerow({
                "new_id": short_id(n.id), "new_number": _number(new, n),
                "new_title": _dieu_of(new, n).title, "new_text": n.text,
                "has_refs": "1" if has_crossref(new, n) else "",
            })
    return sheet, new_sheet


# --- import ----------------------------------------------------------------------------------


@dataclass
class _Row:
    line: int  # spreadsheet row number (header is row 1)
    old_ids: list[str]
    new_ids: list[str]
    labels: list[Label]
    indirect: bool
    via_refs: list[str]
    evidence: str
    lines: list[int] = field(default_factory=list)


def _split(cell: str | None) -> list[str]:
    return [x.strip() for x in (cell or "").split(";") if x.strip()]


def _full_id(tree: DocTree, raw: str) -> str:
    return raw if "@" in raw else f"{tree.doc_pair}@{tree.side}/{raw}"


_ALONE = {Label.UNCHANGED, Label.ADDED, Label.DELETED}


def _label_problems(labels: list[Label]) -> list[str]:
    """Combinations the annotation guide forbids (docs/annotation-guide.md, mục 3)."""
    err = []
    if len(set(labels)) != len(labels):
        err.append("một nhãn ghi hai lần")
    alone = _ALONE & set(labels)
    if alone and len(labels) > 1:
        err.append(f"{next(x for x in labels if x in alone).value} phải đứng một mình")
    modified = [x for x in labels if x.value.startswith("MODIFIED_")]
    if Label.REWORDED in labels and modified:
        err.append("không ghi REWORDED cùng MODIFIED_* (đã MODIFIED thì bỏ REWORDED)")
    return err


def _moved_problem(r: _Row) -> str | None:
    """MOVED on a 1-1 pair whose number did not change. Checked after merging: in a
    many-to-1 pair one old unit may keep its number while the others move."""
    one_to_one = len(r.old_ids) == 1 and len(r.new_ids) == 1
    if Label.MOVED in r.labels and one_to_one and short_id(r.old_ids[0]) == short_id(r.new_ids[0]):
        return f"hàng {r.line}: MOVED nhưng số hiệu không đổi"
    return None


def _read_rows(
    csv_path: Path, old: DocTree, new: DocTree, problems: list[str]
) -> tuple[list[_Row], int]:
    old_ids = {n.id for n in old.nodes}
    new_ids = {n.id for n in new.nodes}
    rows: list[_Row] = []
    skipped = 0
    seen_old: dict[str, int] = {}
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in ("old_id", "new_ids", "labels", "indirect", "via_refs", "evidence")
                   if c not in (reader.fieldnames or [])]
        if missing:
            problems.append(f"thiếu cột: {', '.join(missing)}")
            return rows, skipped
        for line, rec in enumerate(reader, start=2):
            err = []
            old_id = (rec.get("old_id") or "").strip()
            news = [_full_id(new, x) for x in _split(rec.get("new_ids"))]
            raw_labels = [x.upper() for x in _split(rec.get("labels"))]
            if not old_id and not news and not raw_labels:
                continue  # empty line at the end of the sheet
            if old_id and not news and not raw_labels:
                skipped += 1  # not annotated yet
                continue

            olds = [_full_id(old, old_id)] if old_id else []
            for i in olds:
                if i not in old_ids:
                    err.append(f"old_id {old_id!r} không có trong bản cũ")
                elif i in seen_old:
                    err.append(f"old_id {old_id!r} đã có ở hàng {seen_old[i]}")
                else:
                    seen_old[i] = line
            err += [f"new_ids: {short_id(i)!r} không có trong bản mới"
                    for i in news if i not in new_ids]

            labels = []
            for x in raw_labels:
                if x in Label.__members__:
                    labels.append(Label[x])
                else:
                    err.append(f"nhãn {x!r} không hợp lệ")
            if not raw_labels:
                err.append("labels trống")
            err += _label_problems(labels)
            if not olds and labels != [Label.ADDED]:
                err.append("hàng không có old_id phải có labels = ADDED")
            if olds and not news and raw_labels and labels != [Label.DELETED]:
                err.append("new_ids trống thì labels phải là DELETED")
            if olds and news and {Label.ADDED, Label.DELETED} & set(labels):
                err.append("có cả old_id và new_ids thì không dùng ADDED/DELETED")
            if not olds and len(news) != 1:
                err.append("hàng ADDED cần đúng một new_id")

            ind_cell = (rec.get("indirect") or "").strip().lower()
            node = old.node(olds[0]) if olds and olds[0] in old_ids else None
            if ind_cell in _TRUE:
                indirect = True
            elif ind_cell in _FALSE:
                indirect = False
            elif ind_cell == "":
                indirect = False
                if node is not None and has_crossref(old, node):
                    err.append("indirect trống ở hàng có has_refs (điền 1 hoặc 0)")
            else:
                indirect = False
                err.append(f"indirect {ind_cell!r} không hợp lệ (dùng 1 hoặc 0)")

            via = []
            for x in _split(rec.get("via_refs")):
                for tree, ids in ((old, old_ids), (new, new_ids)):
                    if _full_id(tree, x) in ids:
                        via.append(_full_id(tree, x))
                        break
                else:
                    err.append(f"via_refs: {x!r} không có trong bản cũ lẫn bản mới")
            if indirect and not _split(rec.get("via_refs")):
                err.append("indirect = 1 thì cần via_refs")
            if not indirect and via:
                err.append("có via_refs thì indirect phải là 1")

            if err:
                problems += [f"hàng {line}: {e}" for e in err]
                continue
            rows.append(_Row(line, olds, news, labels, indirect, via,
                             (rec.get("evidence") or "").strip(), [line]))
    return rows, skipped


def _merge(rows: list[_Row], problems: list[str]) -> list[_Row]:
    """Rows pointing to the same single new unit become one many-to-1 pair."""
    merged: list[_Row] = []
    by_new: dict[str, _Row] = {}
    for r in rows:
        key = r.new_ids[0] if len(r.new_ids) == 1 and r.old_ids else None
        if key is None or key not in by_new:
            merged.append(r)
            if key is not None:
                by_new[key] = r
            continue
        m = by_new[key]
        if set(m.labels) != set(r.labels):
            problems.append(
                f"hàng {', '.join(map(str, m.lines))} và hàng {r.line} cùng trỏ tới "
                f"{short_id(key)!r} nhưng nhãn khác nhau"
            )
            continue
        m.old_ids += r.old_ids
        m.indirect = m.indirect or r.indirect
        m.via_refs += [v for v in r.via_refs if v not in m.via_refs]
        if r.evidence and r.evidence not in m.evidence:
            m.evidence = f"{m.evidence} | {r.evidence}" if m.evidence else r.evidence
        m.lines.append(r.line)

    owner: dict[str, _Row] = {}
    for r in merged:
        for i in r.new_ids:
            if i in owner and owner[i] is not r:
                problems.append(
                    f"hàng {r.line}: {short_id(i)!r} đã dùng ở hàng {owner[i].line} "
                    "(một node mới chỉ thuộc một cặp; gộp nhiều-1 thì new_ids chỉ ghi node đó)"
                )
            owner[i] = r
    problems += [p for p in map(_moved_problem, merged) if p]
    return merged


def _covered(node_id: str, used: set[str]) -> bool:
    return any(u == node_id or node_id.startswith(u + "/") or u.startswith(node_id + "/")
               for u in used)


def import_sheet(
    csv_path: Path, old: DocTree, new: DocTree, annotator: str, level: str | None = None
) -> list[GoldPair]:
    """The filled sheet as GoldPair (split left empty). Raises SheetError listing every problem.

    `level` picks which new units become ADDED when no row points to them (default: "khoan" if
    any old id in the sheet is a Khoản, else "dieu"). ADDED pairs are only generated when every
    row of the sheet is annotated.
    """
    problems: list[str] = []
    rows, skipped = _read_rows(csv_path, old, new, problems)
    rows = _merge(rows, problems)
    if problems:
        raise SheetError(csv_path, problems)

    if level is None:
        is_khoan = any(old.node(i).level == "khoan" for r in rows for i in r.old_ids)
        level = "khoan" if is_khoan else "dieu"
    if skipped == 0:
        used = {i for r in rows for i in r.new_ids}
        rows += [_Row(0, [], [n.id], [Label.ADDED], False, [], "")
                 for n in units(new, level) if not _covered(n.id, used)]

    pairs = []
    for r in rows:
        one_to_one = len(r.old_ids) == 1 and len(r.new_ids) == 1
        easy = one_to_one and short_id(r.old_ids[0]) == short_id(r.new_ids[0])
        crossref = any(has_crossref(old, old.node(i)) for i in r.old_ids) or any(
            has_crossref(new, new.node(i)) for i in r.new_ids
        )
        pairs.append(GoldPair(
            pair_id=make_pair_id(r.old_ids, r.new_ids), doc_pair=old.doc_pair,
            old_ids=r.old_ids, new_ids=r.new_ids, labels=r.labels, indirect=r.indirect,
            via_refs=r.via_refs, difficulty="easy" if easy else "hard",
            has_crossref=crossref, annotator=annotator, evidence=r.evidence,
        ))
    return pairs


def count_unannotated(csv_path: Path) -> int:
    """Rows with an old_id but neither new_ids nor labels."""
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        return sum(
            1 for rec in csv.DictReader(f)
            if (rec.get("old_id") or "").strip()
            and not _split(rec.get("new_ids")) and not _split(rec.get("labels"))
        )


ANNOTATOR_NAME = re.compile(r"^[\w-]+$")
