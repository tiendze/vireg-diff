import re

from tests.helpers import FIX
from vireg.agent.tools import ResolverTools, resolver_candidates
from vireg.io import read_jsonl
from vireg.parsing.refs import term_usage
from vireg.schemas import Change


def _changes():
    return read_jsonl(FIX / "changes_sample.jsonl", Change)


def _trees(toy_trees):
    return {"old": toy_trees[0], "new": toy_trees[1]}


def test_candidates_include_d4_not_d1(toy_trees):
    ids = {c.pair_id for c in resolver_candidates(_changes(), _trees(toy_trees))}
    assert "toy@old/d4|toy@new/d4" in ids
    assert "toy@old/d1|toy@new/d1" not in ids
    assert "toy@old/d3|toy@new/d3" not in ids  # MODIFIED_NUMBER is not an indirect-change candidate


def test_candidates_skip_empty_labels(toy_trees):
    d4 = next(c for c in _changes() if c.old_ids == ["toy@old/d4"])
    empty = d4.model_copy(update={"labels": []})
    assert resolver_candidates([empty], _trees(toy_trees)) == []


def test_candidate_via_descendant_refs_and_term_usage(toy_trees):
    old, _ = toy_trees
    assert term_usage(old.node("toy@old/d3/k1"), old) == ["tín chỉ"]
    d3 = next(c for c in _changes() if c.old_ids == ["toy@old/d3"])
    unchanged = d3.model_copy(update={"labels": ["UNCHANGED"]})
    # d3 itself has no refs, but its Khoản 1 uses the term "tín chỉ"
    assert resolver_candidates([unchanged], _trees(toy_trees)) == [unchanged]


def test_candidate_uses_new_side_when_no_old(toy_trees):
    d4 = next(c for c in _changes() if c.old_ids == ["toy@old/d4"])
    added = d4.model_copy(update={"old_ids": [], "labels": ["REWORDED"]})
    assert resolver_candidates([added], _trees(toy_trees)) == [added]


def test_get_change_direct_ancestor_descendant(toy_trees):
    tools = ResolverTools(_trees(toy_trees), _changes())
    assert "MODIFIED_NUMBER" in tools.get_change("d3/k1")  # via ancestor d3
    assert "MODIFIED_NUMBER" in tools.get_change("d3")
    assert "MODIFIED_NUMBER" in tools.get_change("new:d3/k1")
    assert "Số tín chỉ tối thiểu" in tools.get_change("toy@new/d3")
    d3 = next(c for c in _changes() if c.old_ids == ["toy@old/d3"])
    k_level = d3.model_copy(update={"old_ids": ["toy@old/d3/k1"], "new_ids": ["toy@new/d3/k1"]})
    assert "MODIFIED_NUMBER" in ResolverTools(_trees(toy_trees), [k_level]).get_change("d3")  # via descendant


def test_not_found_returns_message(toy_trees):
    tools = ResolverTools(_trees(toy_trees), _changes())
    assert tools.get_node("d9") == "không tìm thấy: d9"
    assert tools.get_change("new:d9") == "không tìm thấy: new:d9"
    assert tools.get_node("toy@old/d9") == "không tìm thấy: toy@old/d9"
    assert tools.get_term("không có") == "không tìm thấy: không có"


def test_get_node_shows_body_and_counterpart(toy_trees):
    old, new = toy_trees
    tools = ResolverTools(_trees(toy_trees), _changes())
    out = tools.get_node("d3")
    assert old.node("toy@old/d3").text.split("\n")[0] in out
    assert new.node("toy@new/d3").text.split("\n")[0] in out
    assert "toy@" not in out


def test_get_node_counterpart_not_by_same_short_id(toy_trees):
    _, new = toy_trees
    d4 = next(c for c in _changes() if c.old_ids == ["toy@old/d4"])
    moved = d4.model_copy(update={"new_ids": ["toy@new/d1"]})
    out = ResolverTools(_trees(toy_trees), [moved]).get_node("d4")
    assert new.node("toy@new/d1").text.split("\n")[0] in out


def test_get_term(toy_trees):
    old, _ = toy_trees
    out = ResolverTools(_trees(toy_trees), _changes()).get_term("Tín chỉ")
    assert old.node(old.terms["tín chỉ"]).text.split("\n")[0] in out
    assert "UNCHANGED" in out


def test_printed_ids_parse_back_on_renumbered_pair(toy_trees):
    trees = _trees(toy_trees)
    d3 = next(c for c in _changes() if c.old_ids == ["toy@old/d3"])
    renumbered = d3.model_copy(update={"new_ids": ["toy@new/d4"]})  # old d3 became new d4
    tools = ResolverTools(trees, [renumbered, *(c for c in _changes() if c.pair_id != d3.pair_id)])
    outputs = [
        tools.get_node("d3"),
        tools.get_node("new:d4"),
        tools.get_node("toy@new/d4"),
        tools.get_node("new:toy@new/d4"),
        tools.get_change("d3"),
        tools.get_change("new:d4"),
        tools.get_term("tín chỉ"),
    ]
    for out in outputs:
        assert "[new " not in out
        headers = re.findall(r"^\[([^\]]+)\]", out, flags=re.MULTILINE)
        described = [
            i
            for m in re.finditer(r"\(cũ: (.*?); mới: (.*?)\)", out)
            for i in (m.group(1) + ", " + m.group(2)).split(", ")
            if i != "-"
        ]
        assert headers or described
        for tid in headers:
            side, nid = tools.parse_id(tid)
            assert trees[side].node(nid).text in out  # the header labels the body printed under it
        for tid in described:
            assert tools.parse_id(tid) is not None
    # describe lists name the real nodes of the change, on the right side
    assert tools.parse_id("d3") == ("old", "toy@old/d3")
    assert tools.parse_id("new:d4") == ("new", "toy@new/d4")
    assert "(cũ: d3; mới: new:d4)" in tools.get_change("d3")
    assert re.findall(r"^\[([^\]]+)\]", tools.get_node("d3"), flags=re.MULTILINE) == ["d3", "new:d4"]


def test_parse_id_prefix_before_full_id(toy_trees):
    tools = ResolverTools(_trees(toy_trees), _changes())
    assert tools.parse_id("new:toy@new/d3") == ("new", "toy@new/d3")
    assert tools.parse_id("old:toy@old/d3") == ("old", "toy@old/d3")
    assert tools.parse_id("old:d3/k1") == ("old", "toy@old/d3/k1")
    assert tools.parse_id("new:toy@new/d9") is None


def test_get_term_normalises_nfc(toy_trees):
    import unicodedata

    tools = ResolverTools(_trees(toy_trees), _changes())
    nfd = unicodedata.normalize("NFD", "Tín chỉ")
    assert nfd != "Tín chỉ"
    assert tools.get_term(nfd) == tools.get_term("Tín chỉ")
    assert not tools.get_term(nfd).startswith("không tìm thấy")
