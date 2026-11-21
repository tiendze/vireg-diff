from pathlib import Path

import pytest

from vireg.io import read_jsonl, read_tree, write_jsonl, write_tree
from vireg.paths import Paths
from vireg.schemas import Change, DocTree, Label, Node, Span


def test_jsonl_roundtrip_vietnamese(tmp_path):
    items = [
        Change(pair_id="a|b", doc_pair="p1", old_ids=["p1@old/d1"], new_ids=["p1@new/d1"],
               labels=[Label.MODIFIED_NUMBER], explanation="Đổi ngưỡng tín chỉ", method="c0"),
        Change(pair_id="-|c", doc_pair="p1", old_ids=[], new_ids=["p1@new/d2"],
               labels=[Label.ADDED], explanation="Đổi ngưỡng tín chỉ", method="c0"),
    ]
    path = tmp_path / "sub" / "changes.jsonl"
    write_jsonl(path, items)
    assert read_jsonl(path, Change) == items
    raw = path.read_bytes().decode("utf-8")
    assert "tín chỉ" in raw
    assert "\r" not in raw
    assert not path.with_name(path.name + ".tmp").exists()


def test_tree_roundtrip(tmp_path):
    node = Node(id="p1@old/d1", doc_pair="p1", side="old", level="dieu", number="1",
                title="Phạm vi", text="Điều 1. Phạm vi", parent_id=None,
                span=Span(char_start=0, char_end=15))
    tree = DocTree(doc_pair="p1", side="old", source="x.docx", text="Điều 1. Phạm vi",
                   nodes=[node], terms={"tín chỉ": "p1@old/d1"})
    path = tmp_path / "parsed" / "p1" / "old.tree.json"
    write_tree(path, tree)
    assert read_tree(path) == tree


def test_paths_layout():
    p = Paths(Path("/r"))
    assert p.pairs("full", "p1") == Path("/r/runs/full/p1/pairs.jsonl")
    assert p.tree("p1", "old") == Path("/r/data/parsed/p1/old.tree.json")
    assert p.llm_cache_dir() == Path("/r/cache/llm")
    assert p.llm_log("full", "p1", "classify") == Path("/r/runs/full/p1/llm_calls.classify.jsonl")


def test_read_jsonl_error_has_location(tmp_path):
    path = tmp_path / "changes.jsonl"
    good = Change(pair_id="-|c", doc_pair="p1", old_ids=[], new_ids=["p1@new/d2"],
                  labels=[Label.ADDED], method="c0")
    lines = [good.model_dump_json(), '{"pair_id": 1}']
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r":2:"):
        read_jsonl(path, Change)
