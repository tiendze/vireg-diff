import json
import shutil

import pytest

from demo.bundle import build_bundle, list_runs, load_bundle, spans_for
from tests.helpers import FIX
from vireg.io import read_jsonl
from vireg.schemas import Change, Citation


@pytest.fixture
def sample_changes():
    return read_jsonl(FIX / "changes_sample.jsonl", Change)


def _change(sample_changes, pair_id):
    return next(c for c in sample_changes if c.pair_id == pair_id)


def _put_run(paths, name, dp, fname, src=FIX / "changes_sample.jsonl"):
    dst = paths.run_dir(name, dp) / fname
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)


def test_spans_for_nodes_and_citations(sample_changes, toy_trees):
    old, _ = toy_trees
    change = _change(sample_changes, "toy@old/d3|toy@new/d3")
    spans = spans_for(change, "old", old)
    first = old.node(change.old_ids[0]).span
    assert (first.char_start, first.char_end) in spans
    assert (231, 241) in spans  # citation on old side
    assert all(0 <= s < e <= len(old.text) for s, e in spans)
    assert spans == sorted(set(spans))


def test_spans_for_skips_unlocated_citation(sample_changes, toy_trees):
    old, _ = toy_trees
    change = _change(sample_changes, "toy@old/d3|toy@new/d3")
    before = spans_for(change, "old", old)
    bad = Citation(side="old", node_id="toy@old/d3", quote="x", char_start=-1, char_end=-1)
    assert (
        spans_for(change.model_copy(update={"citations": [*change.citations, bad]}), "old", old)
        == before
    )


def test_spans_for_ignores_out_of_range_citation(sample_changes, toy_trees):
    old, _ = toy_trees
    change = _change(sample_changes, "toy@old/d3|toy@new/d3")
    before = spans_for(change, "old", old)
    bad = Citation(
        side="old", node_id="toy@old/d3", quote="x", char_start=10, char_end=len(old.text) + 1
    )
    assert (
        spans_for(change.model_copy(update={"citations": [*change.citations, bad]}), "old", old)
        == before
    )


def test_spans_for_skips_unknown_node_and_other_side(sample_changes, toy_trees):
    old, new = toy_trees
    change = _change(sample_changes, "toy@old/d3|toy@new/d3")
    ghost = change.model_copy(update={"old_ids": ["toy@old/zzz"], "citations": []})
    assert spans_for(ghost, "old", old) == []
    # new-side citation does not leak into old-side spans and vice versa
    assert (231, 241) in spans_for(change, "new", new)
    assert spans_for(change.model_copy(update={"new_ids": []}), "new", new) == [(231, 241)]


def test_bundle_keeps_error_changes(sample_changes, toy_trees):
    old, new = toy_trees
    bad = sample_changes[0].model_copy(update={"error": "schema", "labels": []})
    bundle = build_bundle("c1", "toy", old, new, [bad, *sample_changes[1:]], "changes")
    assert len(bundle["changes"]) == len(sample_changes)
    assert bundle["changes"][0]["error"] == "schema"
    assert bundle["changes"][0]["labels"] == []
    assert [c["pair_id"] for c in bundle["changes"]] == [c.pair_id for c in sample_changes]


def test_bundle_shape(sample_changes, toy_trees):
    old, new = toy_trees
    bundle = build_bundle("c1", "toy", old, new, sample_changes, "changes")
    assert (bundle["config"], bundle["doc_pair"], bundle["source"]) == ("c1", "toy", "changes")
    assert bundle["old"]["text"] == old.text
    assert [n["id"] for n in bundle["old"]["nodes"]] == [n.id for n in old.nodes]
    assert bundle["old"]["nodes"][0] == {
        "id": "toy@old/c1",
        "level": "chuong",
        "number": "I",
        "title": "QUY ĐỊNH CHUNG",
        "span": [24, 156],
    }
    ch = bundle["changes"][2]
    assert ch["labels"] == ["MODIFIED_NUMBER"] and all(type(x) is str for x in ch["labels"])
    assert ch["spans"]["old"] and ch["spans"]["new"]
    assert ch["citations"][0]["char_start"] == 231


def test_bundle_is_json_serializable(sample_changes, toy_trees):
    old, new = toy_trees
    bundle = build_bundle("c1", "toy", old, new, sample_changes, "upload")
    assert json.loads(json.dumps(bundle, ensure_ascii=False)) == bundle


def test_load_bundle_falls_back_to_changes(toy_paths):
    _put_run(toy_paths, "c1", "toy", "changes.jsonl")
    assert load_bundle(toy_paths, "c1", "toy")["source"] == "changes"
    _put_run(toy_paths, "c1", "toy", "verified.jsonl")
    assert load_bundle(toy_paths, "c1", "toy")["source"] == "verified"


def test_load_bundle_missing_files_named(toy_paths):
    with pytest.raises(FileNotFoundError) as e:
        load_bundle(toy_paths, "c1", "toy")
    assert "verified.jsonl" in str(e.value) and "changes.jsonl" in str(e.value)
    _put_run(toy_paths, "c1", "ghost", "changes.jsonl")
    with pytest.raises(FileNotFoundError, match="old.tree.json"):
        load_bundle(toy_paths, "c1", "ghost")


def test_list_runs_skips_missing_tree(toy_paths):
    _put_run(toy_paths, "c1", "toy", "changes.jsonl")
    _put_run(toy_paths, "c1", "ghost", "changes.jsonl")
    _put_run(toy_paths, "b0", "toy", "verified.jsonl")
    _put_run(toy_paths, "only_ghost", "ghost", "changes.jsonl")
    (toy_paths.run_dir("empty", "toy")).mkdir(parents=True)
    (toy_paths.root / "runs" / "stray.txt").write_text("x")
    assert list_runs(toy_paths) == [
        {"config": "b0", "doc_pairs": ["toy"]},
        {"config": "c1", "doc_pairs": ["toy"]},
    ]


def test_list_runs_without_runs_dir(toy_paths):
    assert list_runs(toy_paths) == []
