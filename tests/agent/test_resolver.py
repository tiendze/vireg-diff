import json

import pytest

from tests.classify.conftest import make_fake_client
from tests.helpers import FIX
from vireg.agent.resolver import resolve_all
from vireg.io import read_jsonl
from vireg.schemas import Change, Label

D4 = "toy@old/d4|toy@new/d4"


def _trees(toy_trees):
    return {"old": toy_trees[0], "new": toy_trees[1]}


@pytest.fixture
def sample():
    return read_jsonl(FIX / "changes_sample.jsonl", Change)


def _step(action, arg="", **kw):
    return json.dumps({"thought": "t", "action": action, "arg": arg, **kw}, ensure_ascii=False)


def _script(*replies):
    """Reply by step: 2 messages = step 1, 4 = step 2, ..."""
    return lambda req: replies[len(req.messages) // 2 - 1]


def test_resolver_finds_indirect(toy_trees, tmp_path, sample):
    trees = _trees(toy_trees)
    finish = _step("finish", indirect=True, via_refs=["toy@old/d3/k1"], explanation="khoản 1 Điều 3 đổi 14 thành 12")
    client, fb = make_fake_client(tmp_path, respond=_script(_step("get_change", "d3/k1"), finish))
    out = {c.pair_id: c for c in resolve_all(sample, trees, client, max_steps=4)}
    d4 = out[D4]
    assert d4.indirect and d4.via_refs == ["toy@old/d3/k1"] and d4.labels == [Label.UNCHANGED]
    assert d4.explanation == "Điều khoản không đổi. | gián tiếp: khoản 1 Điều 3 đổi 14 thành 12"
    assert len(d4.llm_calls) == 2
    assert d4.verify_notes == ["resolver: steps=2, actions=get_change,finish"]
    # initial prompt: body, refs as short ids; step 2 carries the step JSON and the observation
    first = fb.requests[0].messages
    assert len(first) == 2 and "khoản 1 Điều 3" in first[1]["content"] and "d3/k1" in first[1]["content"]
    second = fb.requests[1].messages
    assert json.loads(second[2]["content"])["action"] == "get_change"
    assert second[3]["content"].startswith("Quan sát: ") and "MODIFIED_NUMBER" in second[3]["content"]
    # input not mutated
    src = next(c for c in sample if c.pair_id == D4)
    assert not src.indirect and src.llm_calls == [] and src.verify_notes == []


NUDGE = "\n\nĐây là bước cuối: bắt buộc trả action \"finish\" và kết luận indirect dựa trên những gì đã xem."


def _actions(req):
    return req.json_schema["properties"]["action"]


def _only_finish(req):
    a = _actions(req)
    return a.get("const") == "finish" or a.get("enum") == ["finish"]


def test_last_step_forces_finish(toy_trees, tmp_path, sample):
    finish = _step("finish", indirect=True, via_refs=["d3/k1"], explanation="khoản 1 Điều 3 đổi")
    client, fb = make_fake_client(
        tmp_path,
        respond=lambda req: finish if len(req.messages) == 8 else _step("get_node", f"d3 {len(req.messages)}"),
    )
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client, max_steps=4) if c.pair_id == D4)
    assert fb.calls == 4 and len(d4.llm_calls) == 4
    assert d4.indirect and d4.via_refs == ["toy@old/d3/k1"]
    assert d4.verify_notes == ["resolver: forced finish", "resolver: steps=4, actions=get_node,get_node,get_node,finish"]
    *early, last = fb.requests
    for req in early:  # earlier steps: unchanged prompt and the full-action schema
        assert not req.messages[-1]["content"].endswith(NUDGE) and not _only_finish(req)
        assert len(_actions(req)["enum"]) == 4
    assert last.messages[-1]["role"] == "user" and last.messages[-1]["content"].endswith(NUDGE)
    assert last.messages[-1]["content"].startswith("Quan sát: ")
    assert _only_finish(last)


def test_last_step_still_not_finish_is_schema_error(toy_trees, tmp_path, sample):
    client, fb = make_fake_client(tmp_path, respond=lambda req: _step("get_node", f"d3 {len(req.messages)}"))
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client, max_steps=4) if c.pair_id == D4)
    assert fb.calls == 4 and not d4.indirect and len(d4.llm_calls) == 4
    assert d4.verify_notes[0].startswith("resolver: schema")
    assert d4.verify_notes[1] == "resolver: steps=4, actions=get_node,get_node,get_node"
    assert not any("max_steps" in n or "forced" in n for n in d4.verify_notes)


def test_max_steps_one_is_already_last_step(toy_trees, tmp_path, sample):
    client, fb = make_fake_client(tmp_path, respond=_script(_step("finish", indirect=False)))
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client, max_steps=1) if c.pair_id == D4)
    (req,) = fb.requests
    assert len(req.messages) == 2 and req.messages[1]["content"].startswith("Node cần xét:")
    assert req.messages[1]["content"].endswith(NUDGE) and _only_finish(req)
    assert d4.verify_notes == ["resolver: forced finish", "resolver: steps=1, actions=finish"]


def test_last_step_is_batched(toy_trees, tmp_path, sample):
    d3 = next(c for c in sample if c.pair_id == "toy@old/d3|toy@new/d3")
    other = d3.model_copy(update={"labels": [Label.UNCHANGED]})
    d4 = next(c for c in sample if c.pair_id == D4)
    client, fb = make_fake_client(tmp_path, respond=_script(_step("get_change", "d3/k1"), _step("finish", indirect=False)))
    out = resolve_all([d4, other], _trees(toy_trees), client, max_steps=2)
    assert fb.calls == 2 and [_only_finish(r) for r in fb.requests] == [False, False, True, True]
    assert all(o.verify_notes == ["resolver: forced finish", "resolver: steps=2, actions=get_change,finish"] for o in out)


def test_invalid_via_refs_dropped(toy_trees, tmp_path, sample):
    client, _ = make_fake_client(tmp_path, respond=_script(_step("finish", indirect=True, via_refs=["d99"])))
    out = {c.pair_id: c for c in resolve_all(sample, _trees(toy_trees), client)}
    d4 = out[D4]
    assert not d4.indirect and d4.via_refs == []
    assert d4.verify_notes == ["resolver: dropped via_ref d99", "resolver: no valid via_refs", "resolver: steps=1, actions=finish"]
    assert d4.explanation == "Điều khoản không đổi."


def test_via_refs_normalised_to_full_ids(toy_trees, tmp_path, sample):
    refs = ["d3/k1", "new:d3/k1", "toy@new/d3", "d3/k1"]
    client, _ = make_fake_client(tmp_path, respond=_script(_step("finish", indirect=True, via_refs=refs)))
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client) if c.pair_id == D4)
    assert d4.indirect and d4.via_refs == ["toy@old/d3/k1", "toy@new/d3/k1", "toy@new/d3"]


def test_not_indirect_clears_via_refs(toy_trees, tmp_path, sample):
    client, _ = make_fake_client(tmp_path, respond=_script(_step("finish", indirect=False, via_refs=["d3/k1"])))
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client) if c.pair_id == D4)
    assert not d4.indirect and d4.via_refs == []
    assert d4.verify_notes == ["resolver: steps=1, actions=finish"]


def test_indirect_omitted_means_false(toy_trees, tmp_path, sample):
    client, _ = make_fake_client(tmp_path, respond=_script(_step("finish", via_refs=["d3/k1"])))
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client) if c.pair_id == D4)
    assert not d4.indirect and d4.via_refs == []


def test_batched_per_step(toy_trees, tmp_path, sample):
    d3 = next(c for c in sample if c.pair_id == "toy@old/d3|toy@new/d3")
    other = d3.model_copy(update={"labels": [Label.UNCHANGED]})  # candidate through the term "tín chỉ"
    d4 = next(c for c in sample if c.pair_id == D4)
    client, fb = make_fake_client(
        tmp_path, respond=_script(_step("get_change", "d3/k1"), _step("finish", indirect=False))
    )
    out = resolve_all([d4, other], _trees(toy_trees), client)
    assert fb.calls == 2 and len(fb.requests) == 4  # one complete_batch per step
    assert [len(r.messages) for r in fb.requests] == [2, 2, 4, 4]
    assert all(o.verify_notes == ["resolver: steps=2, actions=get_change,finish"] for o in out)


def test_non_candidates_untouched(toy_trees, tmp_path, sample):
    client, fb = make_fake_client(tmp_path, respond=_script(_step("finish", indirect=False)))
    others = [c for c in sample if c.pair_id != D4]
    assert resolve_all(others, _trees(toy_trees), client) == others
    assert fb.calls == 0
    out = resolve_all(sample, _trees(toy_trees), client)
    assert [c.pair_id for c in out] == [c.pair_id for c in sample]
    assert [o for o in out if o.pair_id != D4] == others


def test_schema_error_stops_with_reason(toy_trees, tmp_path, sample):
    client, fb = make_fake_client(tmp_path, respond=lambda req: "không phải json")
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client) if c.pair_id == D4)
    assert fb.calls == 1 and not d4.indirect and len(d4.llm_calls) == 1
    assert d4.verify_notes[0].startswith("resolver: schema")
    assert d4.verify_notes[1] == "resolver: steps=1, actions="


def test_empty_explanation_has_no_leading_separator(toy_trees, tmp_path, sample):
    sample = [c.model_copy(update={"explanation": ""}) if c.pair_id == D4 else c for c in sample]
    finish = _step("finish", indirect=True, via_refs=["d3/k1"], explanation="khoản 1 Điều 3 đổi")
    client, _ = make_fake_client(tmp_path, respond=_script(finish))
    d4 = next(c for c in resolve_all(sample, _trees(toy_trees), client) if c.pair_id == D4)
    assert d4.explanation == "gián tiếp: khoản 1 Điều 3 đổi"
