import json
import math

import pytest

from tests.helpers import FIX
from vireg.eval.metrics import (
    align_changes,
    citation_accuracy,
    classification_metrics,
    detection_metrics,
    indirect_metrics,
    node_detection_metrics,
    ops_metrics,
)
from vireg.io import read_jsonl
from vireg.schemas import Change, Citation, GoldPair, Label, LLMCallLog, make_pair_id

P3 = "toy@old/d3|toy@new/d3"


@pytest.fixture
def sample():
    return read_jsonl(FIX / "changes_sample.jsonl", Change)


@pytest.fixture
def gold():
    return read_jsonl(FIX / "gold_pairs.jsonl", GoldPair)


@pytest.fixture
def toy_trees_by_key(toy_trees):
    old, new = toy_trees
    return {("toy", "old"): old, ("toy", "new"): new}


def row(n, label, dp="toy", indirect=False, has_crossref=False):
    old, new = [f"{dp}@old/d{n}"], [f"{dp}@new/d{n}"]
    return GoldPair(
        pair_id=make_pair_id(old, new), doc_pair=dp, old_ids=old, new_ids=new,
        labels=[Label(label)], indirect=indirect, difficulty="easy", has_crossref=has_crossref,
        annotator="x",
    )  # fmt: skip


def chg(n, labels, dp="toy", indirect=False):
    old, new = [f"{dp}@old/d{n}"], [f"{dp}@new/d{n}"]
    return Change(
        pair_id=make_pair_id(old, new), doc_pair=dp, old_ids=old, new_ids=new,
        labels=[Label(lab) for lab in labels], indirect=indirect, method="t",
    )  # fmt: skip


def b1_error(dp="toy"):
    return Change(pair_id="-|-", doc_pair=dp, old_ids=[], new_ids=[], labels=[], method="b1",
                  error="boom")  # fmt: skip


def preds(aligned):
    return {g.pair_id: p for g, _, p in aligned}


def log(cached=False, error=None, prompt=10, completion=5, latency=100):
    return LLMCallLog(
        cache_key="k", backend="b", model="m", model_version="1", prompt_tokens=prompt,
        completion_tokens=completion, latency_ms=latency, cached=cached, error=error,
    )  # fmt: skip


def test_align_and_scores(sample, gold):
    al = align_changes(sample, gold)
    assert preds(al)["toy@old/d6|toy@new/d6"] == "MODIFIED_CONDITION"
    assert classification_metrics(al)["per_class"]["REWORDED"] == 0.0
    assert detection_metrics(al) == {"precision": 1.0, "recall": 1.0}
    assert indirect_metrics(al)["recall"] == 0.0


def test_align_returns_one_triple_per_gold_row_in_order(sample, gold):
    al = align_changes(sample, gold)
    assert [g for g, _, _ in al] == gold
    assert all(c is not None and c.pair_id == g.pair_id for g, c, _ in al)


def test_citation_rate(sample, toy_trees_by_key):
    assert citation_accuracy(sample, toy_trees_by_key)["n"] == 8
    assert citation_accuracy(sample, toy_trees_by_key)["valid_rate"] == pytest.approx(7 / 8)


def test_missing_prediction_is_no_match(sample, gold):
    other = Change(pair_id="toy@old/d3|toy@new/d9", doc_pair="toy", old_ids=["toy@old/d3"],
                   new_ids=["toy@new/d9"], labels=[Label.MOVED],
                   method="t")  # fmt: skip
    changes = [c for c in sample if c.pair_id != P3] + [other]
    al = align_changes(changes, gold)
    assert preds(al)[P3] == "NO_MATCH"
    m = classification_metrics(al)
    assert m["per_class"]["MODIFIED_NUMBER"] == 0.0
    assert m["coarse_accuracy"] == pytest.approx(5 / 7)  # d3 stays in the denominator


def test_implicit_unchanged_for_unmentioned(sample, gold):
    al = align_changes([c for c in sample if c.pair_id == P3], gold)
    p = preds(al)
    assert p["toy@old/d1|toy@new/d1"] == "UNCHANGED"
    assert p["toy@old/d5|-"] == "UNCHANGED"
    assert p[P3] == "MODIFIED_NUMBER"


def test_failed_b1_run_scores_error(gold):
    al = align_changes([b1_error()], gold)
    assert {p for _, _, p in al} == {"ERROR"}
    assert detection_metrics(al)["recall"] == 0.0


def test_b1_error_is_scoped_by_doc_pair():
    gold = [row(1, "UNCHANGED"), row(2, "UNCHANGED", dp="other")]
    p = preds(align_changes([b1_error("other")], gold))
    assert p["toy@old/d1|toy@new/d1"] == "UNCHANGED"
    assert p["other@old/d2|other@new/d2"] == "ERROR"


def test_b1_error_file_still_uses_normal_change_for_its_pair():
    gold = [row(1, "ADDED"), row(2, "UNCHANGED")]
    p = preds(align_changes([b1_error(), chg(1, ["ADDED"])], gold))
    assert p["toy@old/d1|toy@new/d1"] == "ADDED"
    assert p["toy@old/d2|toy@new/d2"] == "ERROR"


def test_duplicate_change_first_wins():
    al = align_changes([chg(1, ["ADDED"]), chg(1, ["DELETED"])], [row(1, "ADDED")])
    assert al[0][2] == "ADDED"
    assert al[0][1].labels == [Label.ADDED]


def test_empty_labels_is_error_even_without_error_field():
    al = align_changes([chg(1, [])], [row(1, "ADDED")])
    assert al[0][2] == "ERROR"


def test_error_field_does_not_change_label():
    c = chg(1, ["ADDED"]).model_copy(update={"error": "soft"})
    assert align_changes([c], [row(1, "ADDED")])[0][2] == "ADDED"


def test_macro_f1_hand_computed():
    gold = [row(1, "UNCHANGED"), row(2, "UNCHANGED"), row(3, "ADDED"),
            row(4, "MODIFIED_NUMBER")]  # fmt: skip
    changes = [chg(1, ["UNCHANGED"]), chg(2, ["ADDED"]), chg(3, ["ADDED"]),
               chg(4, ["MODIFIED_CONDITION"])]  # fmt: skip
    m = classification_metrics(align_changes(changes, gold))
    # UNCHANGED tp1 fn1 -> 2/3; ADDED tp1 fp1 -> 2/3; MODIFIED_NUMBER 0;
    # MODIFIED_CONDITION is absent from gold: no entry, not averaged
    assert list(m["per_class"]) == ["ADDED", "MODIFIED_NUMBER", "UNCHANGED"]
    assert m["per_class"] == {"ADDED": pytest.approx(2 / 3), "MODIFIED_NUMBER": 0.0,
                              "UNCHANGED": pytest.approx(2 / 3)}  # fmt: skip
    assert m["macro_f1"] == pytest.approx(4 / 9)


def test_confusion_cells_and_labels():
    gold = [row(1, "ADDED"), row(2, "ADDED"), row(3, "MOVED"), row(4, "UNCHANGED")]
    changes = [chg(1, ["DELETED"]), chg(2, []), chg(4, ["UNCHANGED"])]
    # d3: no Change, but its ids are not mentioned anywhere -> implicit UNCHANGED
    conf = classification_metrics(align_changes(changes, gold))["confusion"]
    labels = conf["labels"]
    assert labels == [str(lab) for lab in Label] + ["NO_MATCH", "ERROR"]
    m, ix = conf["matrix"], labels.index
    assert len(m) == 12 and all(len(r) == 12 for r in m)
    assert m[ix("ADDED")][ix("DELETED")] == 1
    assert m[ix("ADDED")][ix("ERROR")] == 1
    assert m[ix("MOVED")][ix("UNCHANGED")] == 1
    assert m[ix("UNCHANGED")][ix("UNCHANGED")] == 1
    assert sum(map(sum, m)) == 4


def test_no_match_column():
    other = chg(1, ["MOVED"]).model_copy(update={"pair_id": "x|y"})
    al = align_changes([other], [row(1, "ADDED")])
    conf = classification_metrics(al)["confusion"]
    assert conf["matrix"][conf["labels"].index("ADDED")][conf["labels"].index("NO_MATCH")] == 1


def test_coarse_accuracy_merges_modified_subclasses():
    gold = [row(1, "MODIFIED_NUMBER"), row(2, "ADDED")]
    changes = [chg(1, ["MODIFIED_CONDITION"]), chg(2, ["ADDED"])]
    m = classification_metrics(align_changes(changes, gold))
    assert m["coarse_accuracy"] == 1.0  # fine accuracy is 1/2
    assert m["per_class"]["MODIFIED_NUMBER"] == 0.0


def test_coarse_accuracy_does_not_merge_reworded():
    m = classification_metrics(align_changes([chg(1, ["MODIFIED_NUMBER"])], [row(1, "REWORDED")]))
    assert m["coarse_accuracy"] == 0.0


def test_detection_counts_no_match_and_error_as_not_detected():
    gold = [row(1, "ADDED"), row(2, "ADDED"), row(3, "ADDED"), row(4, "UNCHANGED")]
    no_match = chg(2, ["MOVED"]).model_copy(update={"pair_id": "x|y"})
    changes = [chg(1, ["ADDED"]), no_match, chg(3, []), chg(4, ["DELETED"])]
    al = align_changes(changes, gold)
    assert [p for _, _, p in al] == ["ADDED", "NO_MATCH", "ERROR", "DELETED"]
    # predicted positive: d1 and d4; true positive: d1 only; gold positive: d1, d2, d3
    assert detection_metrics(al) == {"precision": 0.5, "recall": pytest.approx(1 / 3)}


def test_detection_no_prediction_gives_zero_precision():
    al = align_changes([b1_error()], [row(1, "ADDED")])
    assert detection_metrics(al) == {"precision": 0.0, "recall": 0.0}


def test_indirect_precision_with_false_positive(sample, gold):
    for c in sample:
        if c.pair_id in (P3, "toy@old/d4|toy@new/d4", "toy@old/d1|toy@new/d1"):
            c.indirect = True  # d3: false positive; d4: true positive; d1: not has_crossref
    m = indirect_metrics(align_changes(sample, gold))
    assert m == {"precision": 0.5, "recall": 1.0, "n": 2}


def test_indirect_missing_change_counts_as_not_indirect():
    gold = [row(1, "UNCHANGED", indirect=True, has_crossref=True)]
    other = chg(1, ["MOVED"]).model_copy(update={"pair_id": "x|y"})
    assert indirect_metrics(align_changes([other], gold)) == {
        "precision": 0.0, "recall": 0.0, "n": 1}  # fmt: skip


def test_citation_empty_quote_and_wrong_offsets(toy_trees_by_key):
    text = toy_trees_by_key[("toy", "old")].text
    ok = Citation(side="old", node_id="n", quote=text[10:20], char_start=10, char_end=20)
    empty = Citation(side="old", node_id="n", quote="", char_start=5, char_end=5)
    shifted = Citation(side="old", node_id="n", quote=text[10:20], char_start=11, char_end=21)
    c = chg(1, ["ADDED"]).model_copy(update={"citations": [ok, empty, shifted]})
    m = citation_accuracy([c], toy_trees_by_key)
    assert m == {"n": 3, "valid_rate": pytest.approx(1 / 3)}


def test_citation_uses_tree_of_its_own_side(toy_trees_by_key):
    quote = toy_trees_by_key[("toy", "new")].text[231:241]
    assert toy_trees_by_key[("toy", "old")].text[231:241] != quote  # "12 tín chỉ" vs "14 tín chỉ"
    old_side = Citation(side="old", node_id="n", quote=quote, char_start=231, char_end=241)
    new_side = old_side.model_copy(update={"side": "new"})
    c = chg(1, ["ADDED"]).model_copy(update={"citations": [old_side, new_side]})
    assert citation_accuracy([c], toy_trees_by_key)["valid_rate"] == 0.5


def test_citation_without_citations_is_nan(toy_trees_by_key):
    m = citation_accuracy([chg(1, ["ADDED"])], toy_trees_by_key)
    assert m["n"] == 0 and math.isnan(m["valid_rate"])


def test_ops_counts_cached_and_errors():
    logs = [log(), log(cached=True, prompt=20, completion=7, latency=300),
            log(error="bad json", latency=200)]  # fmt: skip
    assert ops_metrics(logs) == {
        "n_calls": 3, "n_cached": 1, "n_errors": 1, "prompt_tokens": 40,
        "completion_tokens": 17, "latency_ms_total": 600, "latency_ms_mean": 200.0,
    }  # fmt: skip


def test_ops_empty_list():
    m = ops_metrics([])
    assert math.isnan(m.pop("latency_ms_mean"))
    assert m == {"n_calls": 0, "n_cached": 0, "n_errors": 0, "prompt_tokens": 0,
                 "completion_tokens": 0, "latency_ms_total": 0}  # fmt: skip


def test_empty_aligned():
    m = classification_metrics([])
    assert math.isnan(m["macro_f1"]) and math.isnan(m["coarse_accuracy"])
    assert m["per_class"] == {}
    assert m["confusion"]["matrix"] == [[0] * 12 for _ in range(12)]
    d = detection_metrics([])
    assert math.isnan(d["precision"]) and math.isnan(d["recall"])
    i = indirect_metrics([])
    assert math.isnan(i["precision"]) and math.isnan(i["recall"]) and i["n"] == 0


def test_results_are_json_serialisable(sample, gold, toy_trees_by_key):
    al = align_changes(sample, gold)
    for result in (
        classification_metrics(al),
        detection_metrics(al),
        indirect_metrics(al),
        citation_accuracy(sample, toy_trees_by_key),
        ops_metrics([log(), log(cached=True)]),
    ):
        json.dumps(result)


def merged(ns, labels, dp="toy"):
    old, new = [f"{dp}@old/d{n}" for n in ns], [f"{dp}@new/d{n}" for n in ns]
    return Change(
        pair_id=make_pair_id(old, new), doc_pair=dp, old_ids=old, new_ids=new,
        labels=[Label(lab) for lab in labels], method="t",
    )  # fmt: skip


def test_node_detection_toy_sample(sample, gold):
    # 12 nodes (d1-d4 and d6: 2 each; d5 old and new are separate rows); gold-positive: d3 x2, d5 old, d5 new, d6 x2 = 6
    m = node_detection_metrics(sample, gold)
    assert m == {"precision": 1.0, "recall": 1.0, "f1": 1.0, "n_nodes": 12}
    # drop the d6 change: its 2 nodes become predicted negative -> TP 4, predicted 4
    m = node_detection_metrics([c for c in sample if not c.pair_id.endswith("d6")], gold)
    assert m["precision"] == 1.0
    assert m["recall"] == pytest.approx(4 / 6)
    assert m["f1"] == pytest.approx(0.8)  # 2 * 1 * (2/3) / (5/3)
    assert m["n_nodes"] == 12


def test_node_detection_credits_a_merged_change_that_pair_detection_misses():
    gold = [row(1, "MODIFIED_NUMBER"), row(2, "MODIFIED_NUMBER")]
    changes = [merged([1, 2], ["MODIFIED_CONDITION"])]
    assert detection_metrics(align_changes(changes, gold))["recall"] == 0.0  # G5: NO_MATCH
    assert node_detection_metrics(changes, gold) == {
        "precision": 1.0, "recall": 1.0, "f1": 1.0, "n_nodes": 4,
    }  # fmt: skip


def test_node_detection_empty_labels_change_never_flags_a_node():
    gold = [row(1, "MODIFIED_NUMBER"), row(2, "MODIFIED_NUMBER")]
    m = node_detection_metrics([chg(1, []), chg(2, ["MODIFIED_NUMBER"])], gold)
    assert m["precision"] == 1.0 and m["recall"] == 0.5  # 2 of 4 gold-positive nodes
    assert m["f1"] == pytest.approx(2 / 3)


def test_node_detection_one_non_unchanged_change_is_enough():
    gold = [row(1, "MODIFIED_NUMBER")]
    changes = [chg(1, ["UNCHANGED"]), merged([1], ["MODIFIED_NUMBER"])]
    assert node_detection_metrics(changes, gold)["recall"] == 1.0


def test_node_detection_ignores_changes_outside_gold():
    gold = [row(1, "MODIFIED_NUMBER")]
    m = node_detection_metrics([chg(1, ["MODIFIED_NUMBER"]), chg(9, ["ADDED"])], gold)
    assert m == {"precision": 1.0, "recall": 1.0, "f1": 1.0, "n_nodes": 2}


def test_node_detection_false_positive_lowers_precision():
    gold = [row(1, "MODIFIED_NUMBER"), row(2, "UNCHANGED")]
    m = node_detection_metrics([chg(1, ["MODIFIED_NUMBER"]), chg(2, ["REWORDED"])], gold)
    assert m["precision"] == 0.5 and m["recall"] == 1.0  # 4 predicted, 2 gold-positive, TP 2
    assert m["f1"] == pytest.approx(2 / 3)


def test_node_detection_undefined_values():
    positive, negative = [row(1, "ADDED")], [row(1, "UNCHANGED")]
    m = node_detection_metrics([], positive)
    assert (m["precision"], m["recall"], m["f1"]) == (0.0, 0.0, 0.0)
    m = node_detection_metrics([], negative)
    assert all(math.isnan(m[k]) for k in ("precision", "recall", "f1"))
    m = node_detection_metrics([chg(1, ["ADDED"])], negative)  # nothing to find, one false alarm
    assert m["precision"] == 0.0 and math.isnan(m["recall"]) and math.isnan(m["f1"])
    assert node_detection_metrics([], [])["n_nodes"] == 0


def test_node_detection_returns_plain_python_values(sample, gold):
    m = node_detection_metrics(sample, gold)
    assert type(m["n_nodes"]) is int and all(type(m[k]) is float for k in ("precision", "recall", "f1"))
    json.dumps(m)
