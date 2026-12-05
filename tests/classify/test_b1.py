import json

from tests.classify.conftest import make_fake_client
from vireg.classify.b1 import build_b1_messages, run_b1
from vireg.schemas import Label

ANSWER = {
    "changes": [
        {
            "old_ids": ["d3"],
            "new_ids": ["d3"],
            "labels": ["MODIFIED_NUMBER"],
            "explanation": "14 thành 12",
            "citations": [{"side": "new", "node_id": "d3/k1", "quote": "12 tín chỉ"}],
        },
        {"old_ids": ["d9"], "new_ids": [], "labels": ["DELETED"], "explanation": "", "citations": []},
        {"old_ids": [], "new_ids": ["new:d5"], "labels": ["ADDED"], "explanation": "", "citations": []},
    ]
}


def test_messages_list_both_documents(toy_trees):
    body = build_b1_messages(*toy_trees, "dieu")[-1]["content"]
    assert "[old:d6]" in body and "[new:d6]" in body


def test_khoan_level_keeps_dieu_without_khoan(toy_trees):
    body = build_b1_messages(*toy_trees, "khoan")[-1]["content"]
    assert "[old:d3/k1]" in body and "[old:d5]" in body and "[old:d3]" not in body


def test_run_b1_items(tmp_path, toy_trees):
    client, fb = make_fake_client(tmp_path, respond=lambda r: json.dumps(ANSWER, ensure_ascii=False))
    out = run_b1(*toy_trees, "dieu", client)
    assert fb.calls == 1 and len(out) == 3
    d3, d9, d5 = out
    assert d3.pair_id == "toy@old/d3|toy@new/d3" and d3.labels == [Label.MODIFIED_NUMBER] and d3.error is None
    assert toy_trees[1].text[d3.citations[0].char_start : d3.citations[0].char_end] == "12 tín chỉ"
    assert d9.error.startswith("b1: unknown id") and d9.labels == [Label.DELETED]
    assert d5.pair_id == "-|toy@new/d5" and d5.labels == [Label.ADDED]


def test_broken_output_gives_error_change(tmp_path, toy_trees):
    client, _ = make_fake_client(tmp_path, respond=lambda r: '{"changes": [')
    out = run_b1(*toy_trees, "dieu", client)
    assert len(out) == 1 and out[0].pair_id == "b1-error" and out[0].error.startswith("schema:")


def test_grouped_added_items_split_per_unit(tmp_path, toy_trees):
    ans = {"changes": [{"old_ids": ["d3", "d5"], "new_ids": [], "labels": ["DELETED"], "explanation": "", "citations": []}]}
    client, _ = make_fake_client(tmp_path, respond=lambda r: json.dumps(ans))
    out = run_b1(*toy_trees, "khoan", client)
    assert [c.pair_id for c in out] == ["toy@old/d3/k1|-", "toy@old/d3/k2|-", "toy@old/d5|-"]
    assert all(c.labels == [Label.DELETED] and c.error is None for c in out)
