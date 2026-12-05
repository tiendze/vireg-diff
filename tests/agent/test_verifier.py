from vireg.agent.verifier import citation_ok, relocate
from vireg.schemas import Citation


def _trees(toy_trees):
    old, new = toy_trees
    return {"old": old, "new": new}


def _cit(quote, start=-1, end=-1, node_id="toy@old/d3/k1"):
    return Citation(side="old", node_id=node_id, quote=quote, char_start=start, char_end=end)


def test_citation_ok_valid_and_invalid(toy_trees):
    trees = _trees(toy_trees)
    assert citation_ok(_cit("14 tín chỉ", 231, 241), trees)
    assert not citation_ok(_cit("14 tín chỉ", 232, 242), trees)  # shifted
    assert not citation_ok(_cit("14 tín chỉ"), trees)  # unlocated
    assert not citation_ok(_cit("", 231, 231), trees)  # empty quote


def test_relocate_fixes_shifted_offsets(toy_trees):
    trees = _trees(toy_trees)
    fixed = relocate(_cit("14 tín chỉ", 10, 20), trees)
    assert (fixed.char_start, fixed.char_end) == (231, 241)
    assert fixed.quote == "14 tín chỉ"
    assert citation_ok(fixed, trees)


def test_relocate_short_node_id(toy_trees):
    trees = _trees(toy_trees)
    fixed = relocate(_cit("14 tín chỉ", node_id="d3/k1"), trees)
    assert fixed is not None and citation_ok(fixed, trees)


def test_relocate_whitespace_insensitive(toy_trees):
    trees = _trees(toy_trees)
    fixed = relocate(_cit("14  tín chỉ"), trees)
    assert fixed.quote == "14 tín chỉ"
    assert (fixed.char_start, fixed.char_end) == (231, 241)
    assert citation_ok(fixed, trees)


def test_relocate_whitespace_in_source(toy_trees):
    old, new = toy_trees
    node = old.node("toy@old/d3/k1")
    pos = node.text.index("14 tín chỉ")
    # source with a double space / newline inside the quote: the returned quote is verbatim from the source
    text = old.text[: node.span.char_start + pos] + "14\n\n tín chỉ" + old.text[node.span.char_start + pos + 10 :]
    n2 = node.model_copy(
        update={"text": node.text[:pos] + "14\n\n tín chỉ" + node.text[pos + 10 :],
                "span": node.span.model_copy(update={"char_end": node.span.char_end + 2})}
    )
    tree = old.model_copy(update={"text": text, "nodes": [n2 if n.id == node.id else n for n in old.nodes]})
    fixed = relocate(_cit("14 tín chỉ"), {"old": tree, "new": new})
    assert fixed.quote == "14\n\n tín chỉ"
    assert citation_ok(fixed, {"old": tree, "new": new})


def test_relocate_fabricated_quote_is_none(toy_trees):
    assert relocate(_cit("điều này hoàn toàn bịa đặt"), _trees(toy_trees)) is None


def test_relocate_unknown_node_is_none(toy_trees):
    assert relocate(_cit("14 tín chỉ", node_id="toy@old/d99"), _trees(toy_trees)) is None


def test_relocate_blank_quote_is_none(toy_trees):
    assert relocate(_cit("   "), _trees(toy_trees)) is None
