import csv
import math
import warnings

import pytest

from vireg.eval.kappa import disagreements, label_kappa, main, match_kappa
from vireg.io import write_jsonl
from vireg.paths import Paths
from vireg.schemas import GoldPair, Label, make_pair_id

A, D = Label.ADDED, Label.DELETED
KEYS = ["kind", "pair_id", "label_a", "label_b", "indirect_a", "indirect_b", "evidence_a",
        "evidence_b"]  # fmt: skip


def row(old, new, labels=(A,), indirect=False, evidence="", dp="p1"):
    return GoldPair(
        pair_id=make_pair_id(old, new),
        doc_pair=dp,
        old_ids=old,
        new_ids=new,
        labels=list(labels),
        indirect=indirect,
        difficulty="easy",
        has_crossref=False,
        annotator="x",
        evidence=evidence,
    )


def labelled(labels):
    return [row([f"o{i}"], [f"n{i}"], [lab]) for i, lab in enumerate(labels)]


def test_identical_annotations_give_kappa_one():
    rows = labelled([A, D, A, D])
    assert match_kappa(rows, rows) == 1.0
    assert label_kappa(rows, rows) == 1.0


def test_label_kappa_hand_computed():
    assert label_kappa(labelled([A, A, D, D]), labelled([A, D, D, D])) == pytest.approx(0.5)


def test_match_kappa_hand_computed():
    # units o1 n1 o2 n2; a pairs (o1,n1) (o2,n2); b pairs (o1,n1) (o2,-) (-,n2)
    # agreement 2/4; marginals a {P1: .5, P2: .5}, b {P1: .5, P3: .25, P4: .25}
    # chance .25 -> kappa (.5 - .25) / (1 - .25) = 1/3
    a = [row(["o1"], ["n1"]), row(["o2"], ["n2"])]
    b = [row(["o1"], ["n1"]), row(["o2"], []), row([], ["n2"])]
    assert match_kappa(a, b) == pytest.approx(1 / 3)


def test_match_kappa_counts_node_held_by_one_annotator_as_disagreement():
    a = [row(["o1"], ["n1"]), row(["o2"], ["n2"])]
    b = [row(["o1"], ["n1"])]
    assert match_kappa(a, b) < 1.0


def test_constant_identical_labels_give_one_without_warning():
    rows = labelled([A, A, A])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert label_kappa(rows, rows) == 1.0
        assert match_kappa([row(["o"], [])], [row(["o"], [])]) == 1.0


def test_no_common_pair_gives_nan():
    assert math.isnan(label_kappa(labelled([A]), [row(["z"], ["y"])]))
    assert math.isnan(match_kappa([], []))


def test_node_in_two_rows_raises_naming_the_node():
    twice = [row(["o1"], ["n1"]), row(["o1"], ["n2"])]
    with pytest.raises(ValueError, match="o1"):
        match_kappa(twice, labelled([A]))


def test_duplicate_pair_id_raises():
    twice = [row(["o1"], ["n1"]), row(["o1"], ["n1"])]
    with pytest.raises(ValueError, match="o1"):
        label_kappa(twice, labelled([A]))
    with pytest.raises(ValueError, match="o1"):
        disagreements(labelled([A]), twice)


def test_disagreements_lists_each_kind_sorted_by_pair_id():
    a = [
        row(["o1"], ["n1"], [A], evidence="giống"),
        row(["o2"], ["n2"], [A], evidence="khác nhãn"),
        row(["o3"], ["n3"], [D], indirect=True, evidence="gián tiếp"),
        row(["o4"], ["n4"], [A], evidence="chỉ a"),
    ]
    b = [
        row(["o1"], ["n1"], [A], evidence="giống"),
        row(["o2"], ["n2"], [A, D], evidence="khác nhãn b"),
        row(["o3"], ["n3"], [D], indirect=False, evidence="trực tiếp"),
        row(["o5"], ["n5"], [D], evidence="chỉ b"),
    ]
    out = disagreements(a, b)
    assert [d["pair_id"] for d in out] == ["o2|n2", "o3|n3", "o4|n4", "o5|n5"]
    assert all(list(d) == KEYS for d in out)
    assert [d["kind"] for d in out] == ["label", "indirect", "match", "match"]
    assert out[0] == {
        "kind": "label", "pair_id": "o2|n2", "label_a": "ADDED", "label_b": "ADDED+DELETED",
        "indirect_a": "false", "indirect_b": "false",
        "evidence_a": "khác nhãn", "evidence_b": "khác nhãn b",
    }  # fmt: skip
    assert (out[1]["indirect_a"], out[1]["indirect_b"]) == ("true", "false")
    assert out[2] == {
        "kind": "match", "pair_id": "o4|n4", "label_a": "ADDED", "label_b": "",
        "indirect_a": "false", "indirect_b": "", "evidence_a": "chỉ a", "evidence_b": "",
    }  # fmt: skip
    assert out[3]["label_a"] == "" and out[3]["label_b"] == "DELETED"


def test_label_difference_wins_over_indirect_difference():
    a = [row(["o"], ["n"], [A], indirect=True)]
    b = [row(["o"], ["n"], [D], indirect=False)]
    assert disagreements(a, b)[0]["kind"] == "label"


def test_no_disagreement_when_all_three_agree():
    rows = [row(["o"], ["n"], [A, D], indirect=True, evidence="x")]
    other = [row(["o"], ["n"], [A, D], indirect=True, evidence="khác chữ nhưng cùng nhãn")]
    assert disagreements(rows, other) == []


def write_annotators(tmp_path, a, b):
    paths = Paths(tmp_path)
    write_jsonl(paths.annotator_file("p1", "xx_an"), a)
    write_jsonl(paths.annotator_file("p1", "yy_binh"), b)
    out = tmp_path / "gold" / "p1" / "work" / "disagreements.csv"
    argv = ["--root", str(tmp_path), "--doc-pair", "p1", "--a", "xx_an", "--b", "yy_binh",
            "--out", str(out)]  # fmt: skip
    return argv, out


def test_cli_writes_csv_for_excel_and_prints_ascii_summary(tmp_path, capsys):
    evidence = 'Điều 5, "khoản 2":\nthời hạn đổi từ 30 ngày sang 45 ngày'
    a = [row(["o1"], ["n1"], [A], evidence=evidence), row(["o2"], ["n2"], [D])]
    b = [row(["o1"], ["n1"], [D], evidence="đổi"), row(["o3"], ["n3"], [D])]
    argv, out = write_annotators(tmp_path, a, b)
    assert main(argv) == 0
    text = capsys.readouterr().out
    text.encode("ascii")
    assert "xx_an" not in text and "yy_binh" not in text and "Điều" not in text
    assert "only_a_nodes=2" in text and "only_b_nodes=2" in text
    assert "disagreements=3" in text and "units=6" in text and "pairs=1" in text
    assert out.read_bytes().startswith(b"\xef\xbb\xbf")
    with open(out, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert [r["pair_id"] for r in rows] == ["o1|n1", "o2|n2", "o3|n3"]
    assert rows[0]["evidence_a"] == evidence and rows[0]["evidence_b"] == "đổi"


def test_cli_with_no_disagreement_still_writes_header(tmp_path, capsys):
    rows = labelled([A, D])
    argv, out = write_annotators(tmp_path, rows, rows)
    assert main(argv) == 0
    assert "disagreements=0" in capsys.readouterr().out
    with open(out, encoding="utf-8-sig", newline="") as f:
        assert list(csv.reader(f)) == [KEYS]


def write_two_doc_pairs(tmp_path):
    paths = Paths(tmp_path)
    a1 = [row(["p1@o1"], ["p1@n1"], [A], dp="p1"), row(["p1@o2"], ["p1@n2"], [D], dp="p1")]
    a2 = [row(["p2@o1"], ["p2@n1"], [A], dp="p2"), row(["p2@o2"], ["p2@n2"], [D], dp="p2")]
    b2 = [row(["p2@o1"], ["p2@n1"], [A], dp="p2"), row(["p2@o2"], ["p2@n2"], [A], dp="p2")]
    write_jsonl(paths.annotator_file("p1", "xx_an"), a1)
    write_jsonl(paths.annotator_file("p1", "yy_binh"), a1)
    write_jsonl(paths.annotator_file("p2", "xx_an"), a2)
    write_jsonl(paths.annotator_file("p2", "yy_binh"), b2)
    out = tmp_path / "disagreements.csv"
    return ["--root", str(tmp_path), "--a", "xx_an", "--b", "yy_binh", "--out", str(out)], out


def test_cli_pools_rows_of_several_doc_pairs(tmp_path, capsys):
    argv, out = write_two_doc_pairs(tmp_path)
    assert main([*argv, "--doc-pair", "p1", "p2"]) == 0
    text = capsys.readouterr().out
    # pooled labels a [A D A D], b [A D A A]: po .75, chance .5 -> 0.5 (p1 alone would give 1.0)
    assert "label_kappa=0.500 pairs=4" in text
    assert "units=8" in text and "disagreements=1" in text
    with open(out, encoding="utf-8-sig", newline="") as f:
        assert [r["pair_id"] for r in csv.DictReader(f)] == ["p2@o2|p2@n2"]


def test_cli_single_doc_pair_still_accepted(tmp_path, capsys):
    argv, _ = write_two_doc_pairs(tmp_path)
    assert main([*argv, "--doc-pair", "p1"]) == 0
    assert "label_kappa=1.000 pairs=2" in capsys.readouterr().out


def test_cli_repeated_doc_pair_is_a_parser_error(tmp_path, capsys):
    argv, out = write_two_doc_pairs(tmp_path)
    with pytest.raises(SystemExit) as exc:
        main([*argv, "--doc-pair", "p1", "p2", "p1"])
    assert exc.value.code == 2
    assert "given more than once: p1" in capsys.readouterr().err
    assert not out.exists()
