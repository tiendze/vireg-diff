import json

from tests.classify.conftest import make_fake_client
from tests.helpers import FIX
from vireg.agent.verifier import citation_ok, verify_changes
from vireg.io import read_jsonl
from vireg.schemas import Change, Citation, Label


def _trees(toy_trees):
    old, new = toy_trees
    return {"old": old, "new": new}


def _change(citations, label=Label.MODIFIED_NUMBER):
    return Change(
        pair_id="toy@old/d3|toy@new/d3",
        doc_pair="toy",
        old_ids=["toy@old/d3"],
        new_ids=["toy@new/d3"],
        labels=[label],
        explanation="Số tín chỉ tối thiểu đổi từ 14 xuống 12.",
        citations=citations,
        method="c1",
    )


def _bad(quote="mười bốn tín chỉ", node_id="toy@old/d3/k1"):
    return Citation(side="old", node_id=node_id, quote=quote, char_start=-1, char_end=-1)


def _answer(quote):
    return lambda req: json.dumps({"quote": quote}, ensure_ascii=False)


def test_valid_citations_never_call_llm(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("x"))
    changes = [c for c in read_jsonl(FIX / "changes_sample.jsonl", Change) if all(citation_ok(x, trees) for x in c.citations)]
    assert len(changes) >= 5
    out = verify_changes(changes, trees, client)
    assert fb.calls == 0
    assert out == changes


def test_relocated_without_llm(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("x"))
    c = _change([_bad("14 tín chỉ")])
    (out,) = verify_changes([c], trees, client)
    assert fb.calls == 0
    assert citation_ok(out.citations[0], trees)
    assert out.verify_notes == ["relocated citation old:d3/k1"]


def test_fabricated_citation_repaired_by_llm(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("14 tín chỉ"))
    c = _change([_bad()])
    (out,) = verify_changes([c], trees, client)
    assert fb.calls == 1
    assert len(out.citations) == 1 and citation_ok(out.citations[0], trees)
    assert out.citations[0].quote == "14 tín chỉ"
    assert len(out.llm_calls) == 1
    assert out.verify_notes == ["repaired citation old:d3/k1"]
    # prompt carries the explanation, the old quote and the node body
    prompt = json.dumps(fb.requests[0].messages, ensure_ascii=False)
    assert c.explanation in prompt and "mười bốn tín chỉ" in prompt and "14 tín chỉ" in prompt
    # input not mutated
    assert c.citations[0].char_start == -1 and c.llm_calls == [] and c.verify_notes == []


def test_fabricated_repair_is_dropped_then_unsupported(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, _ = make_fake_client(tmp_path, respond=_answer("hoàn toàn bịa đặt"))
    (out,) = verify_changes([_change([_bad()])], trees, client)
    assert out.citations == []
    assert "dropped citation old:d3/k1" in out.verify_notes
    assert "unsupported" in out.verify_notes
    assert out.labels == [Label.MODIFIED_NUMBER]
    assert len(out.llm_calls) == 1


def test_schema_error_dropped_with_reason(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, _ = make_fake_client(tmp_path, respond=lambda req: "không phải json")
    (out,) = verify_changes([_change([_bad()])], trees, client)
    assert out.citations == []
    assert len(out.llm_calls) == 1
    note = next(n for n in out.verify_notes if n.startswith("dropped citation old:d3/k1: "))
    assert len(note) > len("dropped citation old:d3/k1: ")
    assert "unsupported" in out.verify_notes


def test_unknown_node_dropped_without_llm(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("14 tín chỉ"))
    (out,) = verify_changes([_change([_bad(node_id="toy@old/d99")])], trees, client)
    assert fb.calls == 0
    assert out.citations == []
    assert "dropped citation old:d99" in out.verify_notes


def test_unchanged_without_citations_not_unsupported(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, _ = make_fake_client(tmp_path)
    c = _change([], label=Label.UNCHANGED)
    (out,) = verify_changes([c], trees, client)
    assert out.verify_notes == []


def test_one_batch_for_all_changes(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("14 tín chỉ"))
    out = verify_changes([_change([_bad("bịa một")]), _change([_bad("bịa hai")])], trees, client)
    assert fb.calls == 1 and len(fb.requests) == 2  # two prompts, one complete_batch
    assert all(len(o.citations) == 1 for o in out)


def test_empty_labels_do_not_crash_nor_unsupported(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, _ = make_fake_client(tmp_path)
    c = _change([]).model_copy(update={"labels": [], "error": "schema"})
    (out,) = verify_changes([c], trees, client)
    assert out.labels == [] and out.verify_notes == []


def test_broken_citation_outside_pair_dropped_without_llm(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("14 tín chỉ"))
    # old d4 exists but is not part of the d3 pair; the quote is unlocatable
    (out,) = verify_changes([_change([_bad(node_id="toy@old/d4")])], trees, client)
    assert fb.calls == 0 and out.llm_calls == []
    assert out.citations == []
    assert "dropped citation old:d4: outside pair" in out.verify_notes
    assert "unsupported" in out.verify_notes


def test_outside_pair_check_covers_descendants_and_new_side(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("x"))
    inside = _bad("14 tín chỉ", node_id="d3/k1")  # descendant of the pair's d3: relocated
    outside_new = Citation(side="new", node_id="toy@new/d4", quote="bịa", char_start=-1, char_end=-1)
    (out,) = verify_changes([_change([inside, outside_new])], trees, client)
    assert fb.calls == 0
    assert [c.node_id for c in out.citations] == ["toy@old/d3/k1"]
    assert out.verify_notes[:2] == ["relocated citation old:d3/k1", "dropped citation new:d4: outside pair"]


def test_valid_citation_outside_pair_is_kept(toy_trees, tmp_path):
    trees = _trees(toy_trees)
    client, fb = make_fake_client(tmp_path, respond=_answer("x"))
    node = trees["old"].node("toy@old/d4")
    quote = node.text.split("\n")[0]
    good = Citation(
        side="old", node_id=node.id, quote=quote, char_start=node.span.char_start, char_end=node.span.char_start + len(quote)
    )
    assert citation_ok(good, trees)
    (out,) = verify_changes([_change([good])], trees, client)
    assert out.citations == [good] and out.verify_notes == [] and fb.calls == 0


def test_relocation_that_fails_citation_ok_goes_to_llm(toy_trees, tmp_path, monkeypatch):
    trees = _trees(toy_trees)
    broken = _bad("14 tín chỉ").model_copy(update={"char_start": 0, "char_end": 3})
    monkeypatch.setattr("vireg.agent.verifier.relocate", lambda c, t: broken)
    client, fb = make_fake_client(tmp_path, respond=_answer("14 tín chỉ"))
    (out,) = verify_changes([_change([_bad()])], trees, client)
    assert fb.calls == 1 and len(out.llm_calls) == 1
    assert "relocated citation old:d3/k1" not in out.verify_notes
