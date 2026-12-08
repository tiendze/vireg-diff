from collections import Counter

import pytest

from tests.helpers import ROOT
from vireg.config import load_config
from vireg.eval.b0 import heuristic_change, obligations
from vireg.schemas import DocTree, Label, Node, Pair, Span, make_pair_id


def make_tree(side, specs):
    """specs: (short_id, level, parent_short_id | None, body) in document order."""
    text, nodes = "", []
    for short, level, parent, body in specs:
        start = len(text)
        text += body + "\n"
        nodes.append(
            Node(
                id=f"t@{side}/{short}",
                doc_pair="t",
                side=side,
                level=level,
                number=short,
                text=body,
                parent_id=f"t@{side}/{parent}" if parent else None,
                span=Span(char_start=start, char_end=start + len(body)),
            )
        )
    return DocTree(doc_pair="t", side=side, source="x", text=text, nodes=nodes)


def make_pair(old_ids, new_ids):
    return Pair(
        pair_id=make_pair_id(old_ids, new_ids),
        doc_pair="t",
        old_ids=old_ids,
        new_ids=new_ids,
        method="a0",
    )


def one_to_one(old_body, new_body, old_short="d1", new_short="d1"):
    old = make_tree("old", [("c1", "chuong", None, ""), (old_short, "dieu", "c1", old_body)])
    new = make_tree("new", [("c1", "chuong", None, ""), (new_short, "dieu", "c1", new_body)])
    pair = make_pair([f"t@old/{old_short}"], [f"t@new/{new_short}"])
    return heuristic_change(pair, old, new), old, new


def label_of(old_body, new_body):
    change, _, _ = one_to_one(old_body, new_body)
    assert len(change.labels) == 1
    return change.labels[0]


@pytest.mark.parametrize(
    "old_ids,new_ids,label",
    [
        (["toy@old/d1"], ["toy@new/d1"], Label.UNCHANGED),
        (["toy@old/d4"], ["toy@new/d4"], Label.UNCHANGED),
        (["toy@old/d3"], ["toy@new/d3"], Label.MODIFIED_NUMBER),
        (["toy@old/d6"], ["toy@new/d6"], Label.REWORDED),
        (["toy@old/d5"], [], Label.DELETED),
        ([], ["toy@new/d5"], Label.ADDED),
    ],
)
def test_toy_pairs(toy_trees, old_ids, new_ids, label):
    old, new = toy_trees
    change = heuristic_change(make_pair(old_ids, new_ids), old, new)
    assert change.labels == [label]


def test_change_carries_pair_fields(toy_trees):
    old, new = toy_trees
    pair = make_pair(["toy@old/d3"], ["toy@new/d3"])
    change = heuristic_change(pair, old, new)
    assert (change.pair_id, change.doc_pair) == (pair.pair_id, pair.doc_pair)
    assert (change.old_ids, change.new_ids) == (pair.old_ids, pair.new_ids)
    assert change.method == "c0"
    assert heuristic_change(pair, old, new, method="b0").method == "b0"


def test_must_to_may_is_obligation():
    assert label_of("Sinh viên phải nộp", "Sinh viên có thể nộp") == Label.MODIFIED_OBLIGATION


def test_khong_duoc_vs_duoc_is_obligation():
    assert label_of("Sinh viên không được thi", "Sinh viên được thi") == Label.MODIFIED_OBLIGATION


def test_khong_duoc_not_double_counted_as_duoc():
    assert obligations("Không được nghỉ, được thi") == Counter({"không được": 1, "được": 1})


def test_obligation_is_case_insensitive():
    assert label_of("Phải nộp hồ sơ", "phải nộp đầy đủ hồ sơ") == Label.REWORDED
    assert label_of("Phải nộp hồ sơ", "Có thể nộp hồ sơ") == Label.MODIFIED_OBLIGATION


def test_obligation_word_inside_another_word_not_counted():
    assert label_of("Sinh viên nộp hồ sơ", "Sinh viên nộp hồ sơ phảix") == Label.REWORDED


def test_number_rule_precedes_obligation_rule():
    assert (
        label_of("Sinh viên phải nộp 14 bộ", "Sinh viên có thể nộp 12 bộ") == Label.MODIFIED_NUMBER
    )


def test_number_multiset_forms():
    assert label_of("Tối đa 30 tín chỉ", "Tối đa 30% tín chỉ") == Label.MODIFIED_NUMBER
    assert label_of("Mức 1,5 lần", "Mức 1,6 lần") == Label.MODIFIED_NUMBER
    assert label_of("Từ 5 đến 7 ngày", "Từ 7 đến 5 ngày") == Label.REWORDED  # same multiset


def test_identical_same_number_same_chapter_is_unchanged():
    change, _, _ = one_to_one("Nội dung giống hệt", "Nội dung giống hệt")
    assert change.labels == [Label.UNCHANGED]


def test_identical_renumbered_is_moved():
    change, _, _ = one_to_one("Nội dung giống hệt", "Nội dung giống hệt", "d3", "d4")
    assert change.labels == [Label.MOVED]


def test_identical_other_chapter_is_moved():
    old = make_tree("old", [("c1", "chuong", None, ""), ("d3", "dieu", "c1", "Giống hệt")])
    new = make_tree(
        "new",
        [("c1", "chuong", None, ""), ("c2", "chuong", None, ""), ("d3", "dieu", "c2", "Giống hệt")],
    )
    change = heuristic_change(make_pair(["t@old/d3"], ["t@new/d3"]), old, new)
    assert change.labels == [Label.MOVED]


def test_merge_pair_joined_in_document_order_not_id_order():
    # d10 sorts before d2 as a string, but d2 comes first in the document
    old = make_tree(
        "old",
        [("c1", "chuong", None, ""), ("d2", "dieu", "c1", "Một"), ("d10", "dieu", "c1", "Hai")],
    )
    new = make_tree("new", [("c1", "chuong", None, ""), ("d2", "dieu", "c1", "Một\nHai")])
    pair = make_pair(["t@old/d10", "t@old/d2"], ["t@new/d2"])
    # joined text is equal only in document order; ids differ so it is MOVED, not REWORDED
    assert heuristic_change(pair, old, new).labels == [Label.MOVED]


def test_citations_cover_every_node_with_valid_offsets():
    old = make_tree(
        "old",
        [("c1", "chuong", None, ""), ("d2", "dieu", "c1", "Một 5"), ("d10", "dieu", "c1", "Hai")],
    )
    new = make_tree("new", [("c1", "chuong", None, ""), ("d2", "dieu", "c1", "Một 6\nHai")])
    pair = make_pair(["t@old/d10", "t@old/d2"], ["t@new/d2"])
    change = heuristic_change(pair, old, new)
    trees = {"old": old, "new": new}
    assert [(c.side, c.node_id) for c in change.citations] == [
        ("old", "t@old/d2"),
        ("old", "t@old/d10"),
        ("new", "t@new/d2"),
    ]
    for c in change.citations:
        assert trees[c.side].text[c.char_start : c.char_end] == c.quote
        assert c.quote == trees[c.side].node(c.node_id).text


def test_toy_citations_satisfy_offset_invariant(toy_trees):
    old, new = toy_trees
    change = heuristic_change(make_pair(["toy@old/d3"], ["toy@new/d3"]), old, new)
    assert len(change.citations) == 2
    for c in change.citations:
        tree = old if c.side == "old" else new
        assert tree.text[c.char_start : c.char_end] == c.quote


def test_empty_body_node_has_no_citation():
    old = make_tree("old", [("c1", "chuong", None, ""), ("d1", "dieu", "c1", "Nội dung")])
    new = make_tree("new", [("c1", "chuong", None, ""), ("d1", "dieu", "c1", "Nội dung")])
    change = heuristic_change(make_pair(["t@old/c1", "t@old/d1"], ["t@new/d1"]), old, new)
    assert [c.node_id for c in change.citations] == ["t@old/d1", "t@new/d1"]


def test_added_has_only_new_side_citation(toy_trees):
    old, new = toy_trees
    change = heuristic_change(make_pair([], ["toy@new/d5"]), old, new)
    assert [(c.side, c.node_id) for c in change.citations] == [("new", "toy@new/d5")]


def test_b0_config_loads():
    cfg = load_config(ROOT / "configs/b0.yaml")
    assert cfg.name == "b0"
    assert cfg.doc_pairs == ["p1", "p2", "p3", "p4", "p5"]
    assert cfg.split == "test"
    assert cfg.locked is True
    assert cfg.match.method == "a0" and cfg.match.level == "khoan"
    assert cfg.classify.method == "c0"
    assert cfg.verify.verifier is False and cfg.verify.resolver is False
