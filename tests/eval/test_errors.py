import csv
import shutil

import pytest

from tests.helpers import FIX
from vireg.eval.errors import main, sample_errors
from vireg.eval.metrics import align_changes
from vireg.io import read_jsonl
from vireg.schemas import Change, GoldPair, Label

D1, D3, D4, D5, D6 = (f"toy@old/d{i}|toy@new/d{i}" for i in (1, 3, 4, 5, 6))
ADDED = "-|toy@new/d5"
KEYS = ["pair_id", "kind", "gold", "pred", "old_text", "new_text", "explanation", "cause"]


def make_aligned(edit=None):
    gold = read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)
    changes = read_jsonl(FIX / "changes_sample.jsonl", Change)
    if edit:
        edit(changes)
    return align_changes(changes, gold)


def trees_of(toy_trees):
    old, new = toy_trees
    return {("toy", "old"): old, ("toy", "new"): new}


def by_id(rows):
    return {r["pair_id"]: r for r in rows}


def by_pair(changes, pair_id):
    return next(c for c in changes if c.pair_id == pair_id)


def test_sample_picks_d6_and_d4(toy_trees):
    rows = sample_errors(make_aligned(), trees_of(toy_trees))
    assert [r["pair_id"] for r in rows] == [D4, D6]  # aligned order
    assert all(list(r) == KEYS for r in rows)
    assert all(r["cause"] == "" for r in rows)


def test_same_seed_same_result(toy_trees):
    def worse(changes):
        by_pair(changes, D1).labels = [Label.REWORDED]

    a = sample_errors(make_aligned(worse), trees_of(toy_trees), n=2, seed=7)
    b = sample_errors(make_aligned(worse), trees_of(toy_trees), n=2, seed=7)
    assert a == b


def test_n_smaller_than_errors_returns_n_in_aligned_order(toy_trees):
    def worse(changes):
        by_pair(changes, D1).labels = [Label.REWORDED]  # now d1, d4, d6 are errors

    aligned = make_aligned(worse)
    order = [g.pair_id for g, _, _ in aligned]
    everything = sample_errors(aligned, trees_of(toy_trees), n=30)
    assert [r["pair_id"] for r in everything] == [D1, D4, D6]
    rows = sample_errors(aligned, trees_of(toy_trees), n=2)
    ids = [r["pair_id"] for r in rows]
    assert len(ids) == 2 and set(ids) <= {D1, D4, D6}
    assert ids == sorted(ids, key=order.index)


def test_kind_and_indirect_markers(toy_trees):
    rows = by_id(sample_errors(make_aligned(), trees_of(toy_trees)))
    assert rows[D4]["kind"] == "indirect"
    assert (rows[D4]["gold"], rows[D4]["pred"]) == ("UNCHANGED (indirect)", "UNCHANGED")
    assert rows[D6]["kind"] == "label"
    assert (rows[D6]["gold"], rows[D6]["pred"]) == ("REWORDED", "MODIFIED_CONDITION")
    assert rows[D6]["explanation"] == "Điều kiện nghỉ học thay đổi."


def test_label_and_indirect_both_wrong(toy_trees):
    def worse(changes):
        by_pair(changes, D4).labels = [Label.MODIFIED_NUMBER]

    rows = by_id(sample_errors(make_aligned(worse), trees_of(toy_trees)))
    assert rows[D4]["kind"] == "label+indirect"
    assert (rows[D4]["gold"], rows[D4]["pred"]) == ("UNCHANGED (indirect)", "MODIFIED_NUMBER")


def test_false_positive_indirect_counts(toy_trees):
    def worse(changes):
        by_pair(changes, D1).indirect = True  # d1 has no crossref, gold is direct

    rows = by_id(sample_errors(make_aligned(worse), trees_of(toy_trees)))
    assert rows[D1]["kind"] == "indirect"
    assert (rows[D1]["gold"], rows[D1]["pred"]) == ("UNCHANGED", "UNCHANGED (indirect)")


def test_texts_are_node_bodies(toy_trees):
    rows = by_id(sample_errors(make_aligned(), trees_of(toy_trees)))
    assert rows[D6]["old_text"] == "Sinh viên được nghỉ học tạm thời khi có lý do chính đáng."
    assert rows[D6]["new_text"] == "Sinh viên được phép tạm nghỉ học khi có lý do chính đáng."


def test_added_row_predicted_wrong_has_empty_old_text(toy_trees):
    def worse(changes):
        by_pair(changes, ADDED).labels = [Label.MODIFIED_NUMBER]

    rows = by_id(sample_errors(make_aligned(worse), trees_of(toy_trees)))
    assert rows[ADDED]["old_text"] == ""
    assert rows[ADDED]["new_text"] == "Sinh viên được học trực tuyến tối đa 30% khối lượng."
    assert (rows[ADDED]["gold"], rows[ADDED]["pred"]) == ("ADDED", "MODIFIED_NUMBER")


def test_no_match_row_included_with_empty_explanation(toy_trees):
    def worse(changes):
        by_pair(changes, D3).pair_id = "toy@old/d3|other"  # d3 ids are mentioned, pair is not

    rows = by_id(sample_errors(make_aligned(worse), trees_of(toy_trees)))
    assert rows[D3]["kind"] == "label"
    assert (rows[D3]["gold"], rows[D3]["pred"]) == ("MODIFIED_NUMBER", "NO_MATCH")
    assert rows[D3]["explanation"] == ""


def write_cfg(root, classify="c0", split="test"):
    cfg = root / "configs" / "t.yaml"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(
        f"name: t\ndoc_pairs: [toy]\nsplit: {split}\nlocked: {split == 'test'}\n"
        f"match: {{method: none}}\nclassify: {{method: {classify}}}\nverify: {{}}\n",
        encoding="utf-8",
    )


def put_changes(paths):
    dst = paths.changes("t", "toy")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "changes_sample.jsonl", dst)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def test_cli_writes_csv(toy_paths, tmp_path, capsys):
    write_cfg(toy_paths.root)
    put_changes(toy_paths)
    out = tmp_path / "docs" / "report" / "error-sample.csv"
    argv = ["--config", "t", "--n", "30", "--seed", "2026", "--out", str(out),
            "--root", str(toy_paths.root)]  # fmt: skip
    assert main(argv) == 0
    fields, rows = read_csv(out)
    assert fields == KEYS
    assert [r["pair_id"] for r in rows] == [D4, D6]
    assert rows[1]["new_text"] == "Sinh viên được phép tạm nghỉ học khi có lý do chính đáng."
    assert rows[1]["cause"] == ""
    printed = capsys.readouterr().out
    assert printed.isascii() and "2" in printed


def test_cli_dev_split_without_errors_writes_header_only(toy_paths, tmp_path):
    write_cfg(toy_paths.root, split="dev")  # d1, d3, d5 are all right
    put_changes(toy_paths)
    out = tmp_path / "e.csv"
    assert main(["--config", "t", "--out", str(out), "--root", str(toy_paths.root)]) == 0
    fields, rows = read_csv(out)
    assert fields == KEYS and rows == []


def test_cli_classify_none_exits(toy_paths, tmp_path):
    write_cfg(toy_paths.root, classify="none")
    with pytest.raises(SystemExit):
        main(["--config", "t", "--out", str(tmp_path / "e.csv"), "--root", str(toy_paths.root)])
