import os
import subprocess
import sys
from random import Random

import pytest

from tests.helpers import ROOT
from vireg.io import write_tree
from vireg.parsing.structure import build_tree
from vireg.paths import Paths
from vireg.schemas import Label, short_id
from vireg.synth.generate import apply_edits, make_basic, make_xref_cases

RICH_LINES = [
    "Chương I",
    "QUY ĐỊNH CHUNG",
    "Điều 1. Đăng ký",
    "1. Sinh viên phải đăng ký tối thiểu 14 tín chỉ mỗi học kỳ.",
    "2. Sinh viên được rút bớt học phần trong 2 tuần đầu.",
    "Điều 2. Học phí",
    "1. Học phí là 500.000 đồng cho mỗi tín chỉ.",
    "2. Sinh viên không phải đóng học phí nếu được miễn giảm.",
    "Điều 3. Thi lại",
    "1. Sinh viên được thi lại một lần và phải đăng ký trước 5 ngày.",
    "Điều 4. Xử lý",
    "Sinh viên vi phạm bị xử lý theo quy định tại khoản 1 Điều 1.",
    "Điều 5. Nộp tiền",
    "1. Việc nộp học phí thực hiện theo Điều 2.",
    "Điều 6. Giải thích",
    "Sinh viên có thể nộp đơn.",
]
RICH = "\n".join(RICH_LINES)
KIND_LABEL = {
    "synth:number": Label.MODIFIED_NUMBER,
    "synth:modal": Label.MODIFIED_OBLIGATION,
    "synth:negation": Label.MODIFIED_OBLIGATION,
}


@pytest.fixture
def rich():
    return build_tree(RICH, "rich", "old", "rich.txt")


def _shorts(tree):
    return [short_id(n.id) for n in tree.nodes]


def _s2(tree):
    for n in tree.nodes:
        assert tree.text[n.span.char_start : n.span.char_end] == n.text


def test_apply_edits_keeps_structure_and_s2(toy_trees):
    old, _ = toy_trees
    new = apply_edits(old, {"toy@old/d3/k1": "Sinh viên phải đăng ký tối thiểu 16 tín chỉ."}, "x", "new")
    assert new.doc_pair == "x" and new.side == "new"
    assert _shorts(new) == _shorts(old)
    _s2(new)
    assert new.node("x@new/d3/k1").text == "Sinh viên phải đăng ký tối thiểu 16 tín chỉ."
    assert new.node("x@new/d3/k2").text == old.node("toy@old/d3/k2").text


def test_apply_edits_replaces_from_the_last_span_up(rich):
    ids = ["rich@old/d1/k1", "rich@old/d2/k1", "rich@old/d3/k1"]
    edits = {i: f"nội dung mới dài hơn nhiều số {n}" for n, i in enumerate(ids)}
    new = apply_edits(rich, edits, "y", "new")
    assert _shorts(new) == _shorts(rich)
    _s2(new)
    for i in ids:
        assert new.node("y@new/" + short_id(i)).text == edits[i]


def test_apply_edits_rejects_non_khoan(toy_trees):
    with pytest.raises(ValueError):
        apply_edits(toy_trees[0], {"toy@old/d3": "x"}, "x", "new")


def test_make_basic_old_side_has_the_source_ids(rich):
    old, new, gold = make_basic(rich, Random(1), 2, "khoan")
    assert old.doc_pair == new.doc_pair == "synth-basic"
    assert [short_id(i) for i in _shorts(old)] == _shorts(rich)
    assert old.text == rich.text
    assert set(_shorts(new)) == set(_shorts(old))
    _s2(new)
    assert {p.doc_pair for p in gold} == {"synth-basic"}


@pytest.mark.parametrize("level", ["dieu", "khoan"])
def test_make_basic_gold_is_one_row_per_unit_with_true_labels(rich, level):
    from vireg.annotate.sheet import units

    old, new, gold = make_basic(rich, Random(3), 3, level)
    rows = units(old, level)
    assert [p.old_ids for p in gold] == [[n.id] for n in rows]
    changed = 0
    for node, p in zip(rows, gold, strict=True):
        new_node = new.node(p.new_ids[0])
        assert short_id(new_node.id) == short_id(node.id)
        assert (p.annotator, p.split, p.difficulty) == ("synth", "test", "easy")
        assert p.pair_id == f"{node.id}|{new_node.id}"
        assert len(p.labels) == 1
        if p.labels == [Label.UNCHANGED]:
            assert new_node.text == node.text and not p.indirect and p.evidence == ""
        else:
            changed += 1
            assert new_node.text != node.text
            assert p.labels == [KIND_LABEL[p.evidence]], (p.evidence, p.labels)
    assert changed >= 3


def test_make_basic_edits_at_most_one_khoan_per_dieu(rich):
    old, new, _ = make_basic(rich, Random(5), 5, "khoan")
    per_dieu = {}
    for n in old.nodes:
        if n.level == "khoan" and new.node(n.id.replace("@old", "@new")).text != n.text:
            per_dieu[n.parent_id] = per_dieu.get(n.parent_id, 0) + 1
    assert per_dieu and set(per_dieu.values()) == {1}


def test_make_basic_khoan_level_includes_dieu_without_khoan(toy_trees):
    _, _, gold = make_basic(toy_trees[0], Random(0), 3, "khoan")
    ids = {short_id(p.old_ids[0]) for p in gold}
    assert {"d1", "d4", "d5", "d6", "d3/k1", "d3/k2", "d2/k1"} <= ids
    assert "d3" not in ids
    by = {short_id(p.old_ids[0]): p for p in gold}
    assert by["d3/k1"].labels == [Label.MODIFIED_NUMBER]
    assert by["d5"].labels == [Label.UNCHANGED]


def test_make_xref_cases_on_toy(toy_trees):
    cases = make_xref_cases(toy_trees[0], Random(0), 5, "dieu")
    assert len(cases) == 1
    old, new, gold = cases[0]
    assert old.doc_pair == new.doc_pair == "synth-xref-0"
    by = {short_id(p.old_ids[0]): p for p in gold}
    assert by["d3"].labels == [Label.MODIFIED_NUMBER] and not by["d3"].indirect
    d4 = by["d4"]
    assert d4.labels == [Label.UNCHANGED] and d4.indirect and d4.has_crossref
    assert d4.via_refs == ["synth-xref-0@old/d3/k1"]
    assert d4.new_ids == ["synth-xref-0@new/d4"]
    assert not by["d5"].indirect and by["d5"].labels == [Label.UNCHANGED]
    assert new.node("synth-xref-0@new/d4").refs == ["synth-xref-0@new/d3/k1"]


def test_make_xref_cases_via_ancestor_and_numbering(rich):
    cases = make_xref_cases(rich, Random(2), 10, "dieu")
    assert [c[0].doc_pair for c in cases] == [f"synth-xref-{i}" for i in range(len(cases))]
    assert len(cases) == 2  # d1/k1 (cited by Điều 4) and d2/k1 (Điều 2 cited by Điều 5)
    for i, (old, new, gold) in enumerate(cases):
        _s2(new)
        modified = [p for p in gold if p.labels != [Label.UNCHANGED]]
        indirect = [p for p in gold if p.indirect]
        assert len(modified) == 1 and modified[0].labels == [Label.MODIFIED_NUMBER]
        assert len(indirect) == 1
        assert all(v.startswith(f"synth-xref-{i}@old/") for v in indirect[0].via_refs)
        assert indirect[0].via_refs == sorted(indirect[0].via_refs)
    vias = sorted(short_id(p.via_refs[0]) for c in cases for p in c[2] if p.indirect)
    assert vias == ["d1/k1", "d2"]


def test_make_xref_cases_skips_self_references_and_respects_max():
    lines = [
        "Chương I", "CHUNG",
        "Điều 1. A", "1. Phải nộp 5 ngày.", "2. Việc nộp theo khoản 1 Điều 1.",
    ]
    text = "\n".join(lines)
    assert make_xref_cases(build_tree(text, "s", "old", "s"), Random(0), 5, "dieu") == []


def test_prefix_names_the_doc_pairs(rich):
    assert make_basic(rich, Random(1), 1, "dieu", prefix="synth-rich")[0].doc_pair == "synth-rich-basic"
    cases = make_xref_cases(rich, Random(2), 1, "dieu", prefix="synth-rich")
    assert cases[0][0].doc_pair == "synth-rich-xref-0"
    assert cases[0][2][0].doc_pair == "synth-rich-xref-0"


def test_make_xref_cases_max_cases(rich):
    assert len(make_xref_cases(rich, Random(2), 1, "dieu")) == 1


def _run_cli(root, hash_seed):
    env = {**os.environ, "PYTHONHASHSEED": hash_seed, "PYTHONIOENCODING": "utf-8"}
    args = [sys.executable, "-m", "vireg.synth", "--source", "rich", "--side", "old", "--seed", "7",
            "--n-per-kind", "2", "--max-xref", "5", "--level", "dieu", "--root", str(root)]
    done = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
    assert done.returncode == 0, done.stderr
    return done.stdout


def test_cli_same_seed_gives_identical_files_across_processes(tmp_path, rich):
    outs = []
    for name, hash_seed in (("a", "1"), ("b", "2")):
        root = tmp_path / name
        write_tree(Paths(root).tree("rich", "old"), rich)
        outs.append(_run_cli(root, hash_seed))
    files = {}
    for name in ("a", "b"):
        base = tmp_path / name
        files[name] = {
            p.relative_to(base).as_posix(): p.read_bytes()
            for sub in ("data/parsed", "gold")
            for p in (base / sub).rglob("*") if p.is_file() and "synth-" in p.as_posix()
        }
    assert files["a"] == files["b"]
    names = set(files["a"])
    assert "gold/synth-rich-basic/pairs.jsonl" in names
    assert "data/parsed/synth-rich-basic/old.tree.json" in names
    assert "data/parsed/synth-rich-basic/new.tree.json" in names
    assert "gold/synth-rich-xref-0/pairs.jsonl" in names
    assert outs[0] == outs[1] and "synth-rich-xref-0" in outs[0]
