import unicodedata

from vireg.classify.citations import full_id, locate_quote, pair_scope, to_citations
from vireg.classify.outputs import QuoteRef

ALLOWED = {"toy@old/d3", "toy@old/d3/k1", "toy@new/d3", "toy@new/d3/k1"}


def test_locate_exact(toy_trees):
    old, _ = toy_trees
    s, e = locate_quote(old, "toy@old/d3/k1", "14 tín chỉ")
    assert old.text[s:e] == "14 tín chỉ"


def test_locate_short_id(toy_trees):
    old, _ = toy_trees
    assert locate_quote(old, "d3/k1", "14 tín chỉ") == locate_quote(old, "toy@old/d3/k1", "14 tín chỉ")


def test_locate_nfd_quote(toy_trees):
    old, _ = toy_trees
    nfd = unicodedata.normalize("NFD", "14 tín chỉ")
    s, e = locate_quote(old, "d3/k1", nfd)
    assert old.text[s:e] == "14 tín chỉ"


def test_locate_none_cases(toy_trees):
    old, _ = toy_trees
    assert locate_quote(old, "d3/k1", "mười bốn tín chỉ") is None
    assert locate_quote(old, "d3/k1", "  ") is None
    assert locate_quote(old, "d9", "Sinh viên") is None


def test_full_id_forms(toy_trees):
    old, _ = toy_trees
    for raw in ["d3/k1", "[d3/k1]", "old:d3/k1", "toy@old/d3/k1"]:
        assert full_id(old, raw) == "toy@old/d3/k1"


def test_not_verbatim_gives_minus_one(toy_trees):
    cs = to_citations(
        [QuoteRef(side="old", node_id="d3/k1", quote="mười bốn tín chỉ")],
        {"old": toy_trees[0], "new": toy_trees[1]},
        ALLOWED,
    )
    assert (cs[0].char_start, cs[0].char_end) == (-1, -1)
    assert cs[0].quote == "mười bốn tín chỉ" and cs[0].node_id == "toy@old/d3/k1"


def test_wrong_node_id_kept_and_marked(toy_trees):
    cs = to_citations(
        [QuoteRef(side="old", node_id="d9", quote="Sinh viên")], {"old": toy_trees[0], "new": toy_trees[1]}, ALLOWED
    )
    assert len(cs) == 1 and (cs[0].char_start, cs[0].char_end) == (-1, -1)


def test_node_outside_pair_marked(toy_trees):
    # d5 exists and contains the quote, but is not part of this pair
    cs = to_citations(
        [QuoteRef(side="old", node_id="d5", quote="Sinh viên")], {"old": toy_trees[0], "new": toy_trees[1]}, ALLOWED
    )
    assert (cs[0].char_start, cs[0].char_end) == (-1, -1)


def test_valid_citation_positions(toy_trees):
    old, new = toy_trees
    cs = to_citations([QuoteRef(side="new", node_id="d3/k1", quote="12 tín chỉ")], {"old": old, "new": new}, ALLOWED)
    assert new.text[cs[0].char_start : cs[0].char_end] == "12 tín chỉ"


def test_pair_scope_includes_descendants(toy_trees):
    old, _ = toy_trees
    assert pair_scope(old, ["toy@old/d3"]) == {"toy@old/d3", "toy@old/d3/k1", "toy@old/d3/k2"}
