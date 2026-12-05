from tests.classify.conftest import make_fake_client
from tests.helpers import FIX
from vireg.classify.llm_classify import classify_pairs, normalize_labels, renumbered
from vireg.io import read_jsonl
from vireg.schemas import GoldPair, Label, Pair


def _pairs():
    return [g.to_pair() for g in read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)]


def test_rules_skip_llm(toy_trees, fake_client):
    client, fb = fake_client
    changes = classify_pairs(_pairs(), *toy_trees, "c1", client)
    by = {c.pair_id: c for c in changes}
    assert by["toy@old/d1|toy@new/d1"].labels == [Label.UNCHANGED]
    assert by["toy@old/d1|toy@new/d1"].method == "c1+rule"
    assert by["-|toy@new/d5"].labels == [Label.ADDED]
    assert by["toy@old/d5|-"].labels == [Label.DELETED]
    assert fb.calls == 1 and len(fb.requests) == 2  # one batch for d3 and d6


def test_order_and_llm_fields(toy_trees, fake_client):
    client, _ = fake_client
    pairs = _pairs()
    changes = classify_pairs(pairs, *toy_trees, "c1", client)
    assert [c.pair_id for c in changes] == [p.pair_id for p in pairs]
    d3 = next(c for c in changes if c.pair_id == "toy@old/d3|toy@new/d3")
    assert d3.labels == [Label.MODIFIED_NUMBER] and d3.error is None and len(d3.llm_calls) == 1
    old = toy_trees[0]
    cite = d3.citations[0]
    assert old.text[cite.char_start : cite.char_end] == "14 tín chỉ"
    assert all(c.llm_calls == [] for c in changes if c.method.endswith("+rule"))


def test_broken_json_marked(tmp_path, toy_trees):
    client, _ = make_fake_client(tmp_path, respond=lambda r: '{"labels": [')
    ch = next(c for c in classify_pairs(_pairs(), *toy_trees, "c1", client) if c.pair_id.startswith("toy@old/d6"))
    assert ch.labels == [] and ch.error.startswith("schema:") and ch.llm_calls


def test_identical_renumbered_is_moved(toy_trees, fake_client):
    # G1 = B: identical text but a different number -> MOVED without the LLM
    client, fb = fake_client
    p = Pair(pair_id="x", doc_pair="toy", old_ids=["toy@old/d4"], new_ids=["toy@new/d4"], method="gold")
    moved = p.model_copy(update={"old_ids": ["toy@old/d1"], "new_ids": ["toy@new/d1"]})
    assert classify_pairs([p], *toy_trees, "c1", client)[0].labels == [Label.UNCHANGED]
    # d1 and d1 keep their number, so build a renumbered pair from two identical bodies instead
    old, new = toy_trees
    new2 = new.model_copy(deep=True)
    n1 = new2.node("toy@new/d1")
    n1.id = "toy@new/d9"
    out = classify_pairs([moved.model_copy(update={"new_ids": ["toy@new/d9"]})], old, new2, "c1", client)
    assert out[0].labels == [Label.MOVED] and fb.calls == 0


def test_c2_uses_reasoning_schema(tmp_path, toy_trees):
    import json

    ans = {"reasoning": "14 → 12", "labels": ["MODIFIED_NUMBER"], "explanation": "", "citations": []}
    client, fb = make_fake_client(tmp_path, respond=lambda r: json.dumps(ans))
    p = Pair(pair_id="x", doc_pair="toy", old_ids=["toy@old/d3"], new_ids=["toy@new/d3"], method="gold")
    out = classify_pairs([p], *toy_trees, "c2", client)
    assert out[0].labels == [Label.MODIFIED_NUMBER]
    assert "reasoning" in fb.requests[0].json_schema["properties"]


def test_normalize_labels():
    assert normalize_labels(["MOVED", "MODIFIED_NUMBER", "MODIFIED_SCOPE", "REWORDED"], moved=True) == [
        Label.MODIFIED_SCOPE,
        Label.MODIFIED_NUMBER,
        Label.MOVED,
    ]
    assert normalize_labels(["UNCHANGED"], moved=True) == [Label.MOVED]
    assert normalize_labels(["MOVED"], moved=False) == [Label.UNCHANGED]
    assert normalize_labels(["REWORDED", "REWORDED"], moved=False) == [Label.REWORDED]


def test_renumbered_split_and_merge():
    def p(o, n):
        return Pair(pair_id="x", doc_pair="p", old_ids=o, new_ids=n, method="m")

    assert not renumbered(p(["p@old/d1/k2"], ["p@new/d1/k2", "p@new/d2/k7"]))  # split, main keeps number
    assert renumbered(p(["p@old/d2/k2", "p@old/d2/k3"], ["p@new/d2/k2"]))  # merge, one row renumbered
    assert renumbered(p(["p@old/d10/k3"], ["p@new/d7/k4"]))


def test_obligation_guard(toy_trees):
    from vireg.classify.llm_classify import obligation_guard

    old, new = toy_trees
    d6 = Pair(pair_id="x", doc_pair="toy", old_ids=["toy@old/d6"], new_ids=["toy@new/d6"], method="m")
    # "được nghỉ" -> "được phép tạm nghỉ": same modal words, so OBLIGATION is dropped
    assert obligation_guard([Label.MODIFIED_OBLIGATION], d6, old, new) == [Label.REWORDED]
    assert obligation_guard([Label.MODIFIED_OBLIGATION, Label.MODIFIED_SCOPE], d6, old, new) == [Label.MODIFIED_SCOPE]
    d5 = Pair(pair_id="x", doc_pair="toy", old_ids=["toy@old/d5"], new_ids=["toy@new/d3/k1"], method="m")
    # "được thi lại" -> "phải đăng ký": modal words differ, label kept
    assert obligation_guard([Label.MODIFIED_OBLIGATION], d5, old, new) == [Label.MODIFIED_OBLIGATION]
