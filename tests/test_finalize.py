import pytest

from tests.test_annotate import TOY_FILL, _read, _write
from vireg.annotate.__main__ import main
from vireg.annotate.finalize import finalize
from vireg.annotate.sheet import SheetError, export_sheet
from vireg.io import read_jsonl, read_tree
from vireg.schemas import GoldPair

CLEAR = {"new_ids": "", "labels": "", "indirect": "", "via_refs": "", "evidence": ""}


def _split_sheets(tmp_path, old, new, trial_ids, fill=TOY_FILL):
    """Two copies of the toy sheet: trial rows only, and every other row."""
    sheet, _ = export_sheet(old, new, "dieu", tmp_path)
    rows = _read(sheet)
    for r in rows:
        r.update(fill.get(r["old_id"], {}))
    trial = [{**r, **CLEAR} if r["old_id"] not in trial_ids else r for r in rows]
    rest = [{**r, **CLEAR} if r["old_id"] in trial_ids else r for r in rows]
    _write(tmp_path / "trial.csv", trial)
    _write(tmp_path / "rest.csv", rest)
    return tmp_path / "rest.csv", tmp_path / "trial.csv"


def test_trial_pairs_are_dev_and_rest_unsplit(toy_trees, tmp_path):
    old, new = toy_trees
    rest, trial = _split_sheets(tmp_path, old, new, {"d3", "d6"})
    pairs, nodes = finalize(old, new, rest, "thuan", trial, level="dieu")
    by_id = {p.pair_id: p for p in pairs}
    assert by_id["toy@old/d3|toy@new/d3"].split == "dev"
    assert by_id["toy@old/d3|toy@new/d3"].annotator == "gold"
    assert by_id["toy@old/d1|toy@new/d1"].split is None
    assert by_id["toy@old/d1|toy@new/d1"].annotator == "thuan"
    # new d5 is only reached through ADDED, once every old unit is covered
    assert by_id["-|toy@new/d5"].labels == ["ADDED"]
    assert nodes == {"toy@old/d3", "toy@new/d3", "toy@old/d6", "toy@new/d6"}


def test_missing_old_unit_is_an_error(toy_trees, tmp_path):
    old, new = toy_trees
    rest, trial = _split_sheets(tmp_path, old, new, {"d3", "d6"},
                                fill={k: v for k, v in TOY_FILL.items() if k != "d5"})
    with pytest.raises(SheetError, match="'d5' chưa được gán"):
        finalize(old, new, rest, "x", trial, level="dieu")


def test_new_unit_in_two_sheets_is_an_error(toy_trees, tmp_path):
    old, new = toy_trees
    fill = {**TOY_FILL, "d5": {"new_ids": "d6", "labels": "MODIFIED_SCOPE", "evidence": "a"}}
    rest, trial = _split_sheets(tmp_path, old, new, {"d6"}, fill=fill)
    with pytest.raises(SheetError, match="nằm trong hai cặp"):
        finalize(old, new, rest, "x", trial, level="dieu")


def test_trial_and_reviewed_rows_to_same_new_unit_are_merged(toy_trees, tmp_path):
    old, new = toy_trees
    fill = {**TOY_FILL,
            "d5": {"new_ids": "d6", "labels": "REWORDED", "evidence": "a"},
            "d6": {"new_ids": "d6", "labels": "REWORDED", "evidence": "b"}}
    rest, trial = _split_sheets(tmp_path, old, new, {"d6"}, fill=fill)
    pairs, nodes = finalize(old, new, rest, "rev", trial, level="dieu", trial_annotator="t")
    merged = [p for p in pairs if p.new_ids == ["toy@new/d6"]]
    assert len(merged) == 1
    assert merged[0].old_ids == ["toy@old/d6", "toy@old/d5"]
    assert (merged[0].split, merged[0].annotator, merged[0].difficulty) == ("dev", "t", "hard")
    assert nodes == {"toy@old/d6", "toy@new/d6"}


def test_cli_finalize_writes_gold_and_trial_nodes(toy_paths, tmp_path):
    root = toy_paths.root
    old, new = read_tree(toy_paths.tree("toy", "old")), read_tree(toy_paths.tree("toy", "new"))
    rest, trial = _split_sheets(tmp_path, old, new, {"d3"})
    nodes = root / "gold" / "trial_node_ids.txt"
    nodes.parent.mkdir(parents=True, exist_ok=True)
    nodes.write_text("p9@old/d1\n", encoding="utf-8")
    assert main(["finalize", "--doc-pair", "toy", "--sheet", str(rest), "--trial", str(trial),
                 "--annotator", "thuan", "--level", "dieu", "--root", str(root)]) == 0
    pairs = read_jsonl(toy_paths.gold_pairs("toy"), GoldPair)
    assert len(pairs) == 7 and sum(p.split == "dev" for p in pairs) == 1
    assert nodes.read_text(encoding="utf-8").split() == [
        "p9@old/d1", "toy@new/d3", "toy@old/d3"]
