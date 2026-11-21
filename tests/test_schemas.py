import pytest
from pydantic import ValidationError

from vireg.schemas import Change, Citation, GoldPair, Label, Span, make_pair_id, short_id


def test_make_pair_id_order_independent():
    assert make_pair_id(["t@old/d2", "t@old/d1"], ["t@new/d1"]) == "t@old/d1+t@old/d2|t@new/d1"
    assert make_pair_id([], ["t@new/d5"]) == "-|t@new/d5"


def test_span_rejects_reversed():
    with pytest.raises(ValidationError):
        Span(char_start=5, char_end=2)


def test_label_codes_are_the_ten():
    assert {lb.value for lb in Label} == {"ADDED","DELETED","MOVED","REWORDED","MODIFIED_NUMBER",
        "MODIFIED_CONDITION","MODIFIED_SCOPE","MODIFIED_OBLIGATION","MODIFIED_DEADLINE","UNCHANGED"}


def test_change_roundtrip_json():
    c = Change(pair_id="-|t@new/d5", doc_pair="t", old_ids=[], new_ids=["t@new/d5"],
               labels=[Label.ADDED], method="c0")
    assert Change.model_validate_json(c.model_dump_json()) == c


def test_short_id():
    assert short_id("qd43@old/d14/k2") == "d14/k2"


def test_gold_to_pair():
    g = GoldPair(pair_id="a|b", doc_pair="t", old_ids=["a"], new_ids=["b"], labels=[Label.UNCHANGED],
                 difficulty="easy", has_crossref=False, annotator="x")
    assert g.to_pair().method == "gold" and g.to_pair().old_ids == ["a"]


def test_label_str_is_value():
    assert str(Label.ADDED) == f"{Label.ADDED}" == "ADDED"
    c = Change(pair_id="-|t@new/d5", doc_pair="t", old_ids=[], new_ids=["t@new/d5"],
               labels=[Label.ADDED], method="c0")
    assert '"ADDED"' in c.model_dump_json()


def test_short_id_idempotent():
    assert short_id("d3/k1") == "d3/k1"
    assert short_id(short_id("qd43@old/d14/k2")) == "d14/k2"


def test_span_rejects_negative():
    with pytest.raises(ValidationError):
        Span(char_start=-1, char_end=5)
    with pytest.raises(ValidationError):
        Span(char_start=0, char_end=-1)


def _cite(a: int, b: int) -> Citation:
    return Citation(side="old", node_id="t@old/d1", quote="x", char_start=a, char_end=b)


def test_citation_offsets():
    _cite(-1, -1)
    _cite(0, 0)
    for bad in [(9, 2), (-1, 5), (-2, -2)]:
        with pytest.raises(ValidationError):
            _cite(*bad)


def _gold(**kw) -> GoldPair:
    base = {"pair_id": "a|b", "doc_pair": "t", "old_ids": ["a"], "new_ids": ["b"],
            "labels": [Label.UNCHANGED], "difficulty": "easy", "has_crossref": False, "annotator": "x"}
    return GoldPair(**{**base, **kw})


def test_gold_labels_nonempty():
    with pytest.raises(ValidationError):
        _gold(labels=[])


def test_gold_explanation_and_citations():
    g = _gold(explanation="đổi ngưỡng", citations=[_cite(0, 3)])
    assert g.explanation == "đổi ngưỡng" and g.citations[0].char_end == 3
    assert _gold().explanation == "" and _gold().citations == []
