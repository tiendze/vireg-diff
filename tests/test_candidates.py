import csv

from vireg.annotate.__main__ import main
from vireg.annotate.candidates import _Index, anchors, export_candidates, rank
from vireg.annotate.sheet import export_sheet
from vireg.schemas import short_id


def _read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _top(old, new):
    return {short_id(o.id): [(short_id(n.id), s, a) for n, s, a in c]
            for o, c in rank(old, new, "khoan")}


def test_changed_khoan_ranks_its_new_version_first(toy_trees):
    top = _top(*toy_trees)
    best, score, _ = top["d3/k1"][0]  # 14 -> 12 tín chỉ
    assert best == "d3/k1" and 0 < score < 1


def test_identical_text_scores_one(toy_trees):
    top = _top(*toy_trees)
    assert top["d1"][0][:2] == ("d1", 1.0)


def test_reworded_unit_found_with_shared_phrase(toy_trees):
    top = _top(*toy_trees)
    best, _, neo = top["d6"][0]  # "được nghỉ học tạm thời" -> "được phép tạm nghỉ học"
    assert best == "d6"
    assert any("lý do chính đáng" in a for a in neo)


def test_anchors_join_overlapping_pieces_into_one_run():
    index = _Index(["a b c d e", "a b c d x", "y z"])
    assert anchors("a b c d e", "q a b c d x", index) == ["a b c d"]


def test_long_shared_run_is_one_cut_anchor():
    text = "một hai ba bốn năm sáu bảy tám chín mười"
    index = _Index([text, "x"])
    assert anchors(text, text, index) == ["một hai ba bốn năm sáu bảy tám …"]


def test_anchors_ranked_by_rare_words():
    index = _Index(["là các là các rút học phần", "là các", "là các", "là các rút học phần"])
    got = anchors("là các và rút học phần", "rút học phần là các", index)
    assert got == ["rút học phần", "là các"]


def test_rows_line_up_with_sheet(toy_trees, tmp_path):
    old, new = toy_trees
    sheet, _ = export_sheet(old, new, "khoan", tmp_path)
    cand = export_candidates(old, new, "khoan", tmp_path)
    rows = _read(cand)
    assert [r["old_id"] for r in rows] == [r["old_id"] for r in _read(sheet)]
    assert {"ung_vien_1", "so_hieu_1", "diem_1", "neo_1", "ung_vien_3"} <= set(rows[0])
    assert "labels" not in rows[0]  # never suggests labels


def test_cli_candidates(toy_paths):
    root = str(toy_paths.root)
    assert main(["candidates", "--doc-pair", "toy", "--top", "2", "--root", root]) == 0
    rows = _read(toy_paths.root / "gold" / "toy" / "work" / "candidates.csv")
    assert "ung_vien_2" in rows[0] and "ung_vien_3" not in rows[0]
