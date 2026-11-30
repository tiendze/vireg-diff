import csv

import pytest

from tests.helpers import FIX
from vireg.annotate.__main__ import main
from vireg.annotate.sheet import SHEET_COLUMNS, SheetError, export_sheet, import_sheet, units
from vireg.io import read_jsonl
from vireg.schemas import GoldPair


def _read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, SHEET_COLUMNS)
        w.writeheader()
        w.writerows(rows)


def _fill(sheet, values):
    """Update rows of `sheet` by old_id; values: {old_id: {column: value}}."""
    rows = _read(sheet)
    for row in rows:
        row.update(values.get(row["old_id"], {}))
    _write(sheet, rows)


# filling the toy sheet by hand, following tests/fixtures/toy/gold_pairs.jsonl
TOY_FILL = {
    "d3": {"new_ids": "d3", "labels": "MODIFIED_NUMBER", "indirect": "0",
           "evidence": "Khoản 1 đổi 14 thành 12 tín chỉ."},
    "d4": {"indirect": "1", "via_refs": "d3/k1",
           "evidence": "Văn bản giống hệt nhưng khoản 1 Điều 3 đã đổi."},
    "d5": {"labels": "DELETED", "evidence": "Điều 5 cũ bị xóa."},
    "d6": {"new_ids": "d6", "labels": "REWORDED", "evidence": "Diễn đạt lại, nghĩa không đổi."},
}


def test_units_khoan_level_keeps_dieu_without_khoan(toy_trees):
    old, _ = toy_trees
    assert [u.id.split("/", 1)[1] for u in units(old, "khoan")] == [
        "d1", "d2/k1", "d3/k1", "d3/k2", "d4", "d5", "d6",
    ]
    assert len(units(old, "dieu")) == 6


def test_export_prefills_identical_text_only(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, new_sheet = export_sheet(old, new, "dieu", tmp_path)
    assert sheet.read_bytes().startswith(b"\xef\xbb\xbf")  # BOM: Excel reads UTF-8
    rows = {r["old_id"]: r for r in _read(sheet)}
    assert list(rows) == ["d1", "d2", "d3", "d4", "d5", "d6"]
    # indirect never prefilled: empty means 0 when the row has no has_refs (guide v1, mục 7)
    assert (rows["d1"]["new_ids"], rows["d1"]["labels"], rows["d1"]["indirect"]) == (
        "d1", "UNCHANGED", "")
    # identical text but it points to Điều 3: indirect left for a person
    assert (rows["d4"]["new_ids"], rows["d4"]["has_refs"], rows["d4"]["indirect"]) == (
        "d4", "1", "")
    assert rows["d3"]["has_refs"] == "1"  # Khoản 1 uses the term "tín chỉ"
    for k in ("d3", "d5", "d6"):
        assert rows[k]["new_ids"] == rows[k]["labels"] == ""
    assert rows["d3"]["old_number"] == "Điều 3" and rows["d3"]["old_title"] == "Đăng ký học"
    assert [r["new_id"] for r in _read(new_sheet)] == ["d1", "d2", "d3", "d4", "d5", "d6"]


def test_export_then_import_reproduces_toy_gold(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, TOY_FILL)
    got = {p.pair_id: p for p in import_sheet(sheet, old, new, "fixture")}
    gold = {p.pair_id: p for p in read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)}
    assert set(got) == set(gold)
    for pid, g in gold.items():
        assert got[pid].model_dump(exclude={"split", "evidence"}) == g.model_dump(
            exclude={"split", "evidence"}), pid


def test_merge_rows(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, {
        "d5": {"new_ids": "d6", "labels": "MODIFIED_SCOPE", "evidence": "a"},
        "d6": {"new_ids": "d6", "labels": "MODIFIED_SCOPE", "evidence": "b"},
        "d4": {"indirect": "0"},
    })
    pairs = import_sheet(sheet, old, new, "x")
    merged = [p for p in pairs if p.new_ids == ["toy@new/d6"]]
    assert len(merged) == 1
    assert merged[0].old_ids == ["toy@old/d5", "toy@old/d6"]
    assert merged[0].difficulty == "hard" and merged[0].evidence == "a | b"


def test_khoan_moved_is_hard(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "khoan", tmp_path)
    _fill(sheet, {
        "d3/k1": {"new_ids": "d3/k1", "labels": "MODIFIED_NUMBER", "indirect": "0"},
        "d3/k2": {"new_ids": "d2/k1", "labels": "MOVED"},
        "d2/k1": {"new_ids": "", "labels": ""},  # undo the prefill that also points to d2/k1
        "d4": {"indirect": "0"},
    })
    pairs = {p.pair_id: p for p in import_sheet(sheet, old, new, "x")}
    assert pairs["toy@old/d3/k1|toy@new/d3/k1"].difficulty == "easy"
    assert pairs["toy@old/d3/k2|toy@new/d2/k1"].difficulty == "hard"


def test_partial_sheet_makes_no_added_pairs(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, {"d4": {"indirect": "0"}})  # d3, d5, d6 still empty
    pairs = import_sheet(sheet, old, new, "x")
    assert {p.pair_id for p in pairs} == {
        "toy@old/d1|toy@new/d1", "toy@old/d2|toy@new/d2", "toy@old/d4|toy@new/d4",
    }


def test_explicit_added_row(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    rows = _read(sheet) + [{"old_id": "", "new_ids": "d5", "labels": "ADDED"}]
    _write(sheet, rows)
    _fill(sheet, {"d4": {"indirect": "0"}})
    pairs = import_sheet(sheet, old, new, "x")
    assert any(p.pair_id == "-|toy@new/d5" and p.labels == ["ADDED"] for p in pairs)


def test_errors_listed_all_rows(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, {
        "d3": {"new_ids": "d99", "labels": "MODIFIED_NUMBER", "indirect": "0"},  # row 4
        "d6": {"new_ids": "d6", "labels": "CHANGED"},  # row 7
        "d4": {"indirect": ""},  # row 5: has_refs, indirect required
    })
    with pytest.raises(SheetError) as e:
        import_sheet(sheet, old, new, "x")
    msg = str(e.value)
    assert "hàng 4" in msg and "'d99'" in msg
    assert "hàng 5" in msg and "indirect" in msg
    assert "hàng 7" in msg and "'CHANGED'" in msg
    assert len(e.value.problems) == 3


def test_merge_with_different_labels_is_an_error(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, {
        "d5": {"new_ids": "d6", "labels": "MODIFIED_SCOPE"},
        "d6": {"new_ids": "d6", "labels": "REWORDED"},
    })
    with pytest.raises(SheetError, match="nhãn khác nhau"):
        import_sheet(sheet, old, new, "x")


def test_cli_export_import(toy_paths, capsys):
    root = str(toy_paths.root)
    assert main(["export", "--doc-pair", "toy", "--level", "dieu", "--root", root]) == 0
    work = toy_paths.root / "gold" / "toy" / "work"
    mine = work / "sheet_thuan.csv"
    mine.write_bytes((work / "sheet.csv").read_bytes())
    _fill(mine, TOY_FILL)
    assert main(["import", "--doc-pair", "toy", "--sheet", str(mine), "--annotator", "thuan",
                 "--root", root]) == 0
    pairs = read_jsonl(toy_paths.annotator_file("toy", "thuan"), GoldPair)
    assert len(pairs) == 7 and {p.annotator for p in pairs} == {"thuan"}

    _fill(mine, {"d6": {"labels": "WRONG"}})
    assert main(["import", "--doc-pair", "toy", "--sheet", str(mine), "--annotator", "thuan",
                 "--root", root]) == 1
    assert "WRONG" in capsys.readouterr().err


def test_export_prefills_moved_when_number_changes(tmp_path):
    from vireg.parsing.structure import build_tree

    old = build_tree("Điều 1. A\nNội dung một.\nĐiều 2. B\nNội dung hai.", "t", "old", "")
    new = build_tree("Điều 1. B\nNội dung hai.\nĐiều 2. C\nNội dung mới.", "t", "new", "")
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    rows = {r["old_id"]: r for r in _read(sheet)}
    assert (rows["d2"]["new_ids"], rows["d2"]["labels"]) == ("d1", "MOVED")
    assert rows["d1"]["labels"] == ""


@pytest.mark.parametrize("labels, problem", [
    ("UNCHANGED;REWORDED", "UNCHANGED phải đứng một mình"),
    ("REWORDED;MODIFIED_NUMBER", "không ghi REWORDED cùng MODIFIED_*"),
    ("MODIFIED_NUMBER;MODIFIED_NUMBER", "một nhãn ghi hai lần"),
    ("MOVED", "MOVED nhưng số hiệu không đổi"),
])
def test_forbidden_label_combinations(toy_trees, tmp_path, labels, problem):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, {"d6": {"new_ids": "d6", "labels": labels}, "d4": {"indirect": "0"}})
    with pytest.raises(SheetError) as e:
        import_sheet(sheet, old, new, "x")
    assert any(problem in p for p in e.value.problems)


def test_moved_allowed_in_merge_where_one_row_keeps_its_number(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, {
        "d5": {"new_ids": "d6", "labels": "REWORDED;MOVED"},
        "d6": {"new_ids": "d6", "labels": "REWORDED;MOVED"},
        "d4": {"indirect": "0"},
    })
    pairs = import_sheet(sheet, old, new, "x")
    merged = [p for p in pairs if p.new_ids == ["toy@new/d6"]]
    assert merged[0].old_ids == ["toy@old/d5", "toy@old/d6"]


def test_allowed_multi_label(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    _fill(sheet, {
        "d3": {"new_ids": "d3", "labels": "MODIFIED_NUMBER; MODIFIED_SCOPE", "indirect": "0"},
        "d5": {"new_ids": "d6", "labels": "MODIFIED_CONDITION;MOVED"},
        "d4": {"indirect": "0"},
    })
    pairs = {p.pair_id: p for p in import_sheet(sheet, old, new, "x")}
    assert [x.value for x in pairs["toy@old/d3|toy@new/d3"].labels] == [
        "MODIFIED_NUMBER", "MODIFIED_SCOPE"]
