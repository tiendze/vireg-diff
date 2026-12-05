import json

import pytest

from vireg.classify.fewshot import LeakError, load_fewshot
from vireg.classify.prompts import build_messages
from vireg.schemas import Pair


def _yaml(tmp_path, ids):
    path = tmp_path / "fs.yaml"
    path.write_text("pairs:\n" + "".join(f"  - '{i}'\n" for i in ids), encoding="utf-8")
    return path


def test_test_row_raises_leak(toy_paths, tmp_path):
    with pytest.raises(LeakError):
        load_fewshot(_yaml(tmp_path, ["toy@old/d6|toy@new/d6"]), toy_paths)


def test_unknown_pair_raises(toy_paths, tmp_path):
    with pytest.raises(ValueError, match="not in gold"):
        load_fewshot(_yaml(tmp_path, ["toy@old/d9|toy@new/d9"]), toy_paths)


def test_two_examples_same_main_label_raises(toy_paths, tmp_path):
    with pytest.raises(ValueError, match="more than one"):
        load_fewshot(_yaml(tmp_path, ["toy@old/d1|toy@new/d1", "toy@old/d1|toy@new/d1"]), toy_paths)


def test_dev_rows_load_with_citations(toy_paths, tmp_path):
    shots = load_fewshot(_yaml(tmp_path, ["toy@old/d3|toy@new/d3", "toy@old/d5|-"]), toy_paths)
    assert [g.labels[0].value for g, _, _ in shots] == ["MODIFIED_NUMBER", "DELETED"]
    gold, old_text, _new_text = shots[0]
    assert "[d3/k1]" not in old_text and "[d3] Đăng ký học" in old_text
    assert gold.citations  # filled from the first sentence when the gold row has none


def test_fewshot_blocks_in_messages(toy_paths, toy_trees, tmp_path):
    shots = load_fewshot(_yaml(tmp_path, ["toy@old/d3|toy@new/d3"]), toy_paths)
    p = Pair(pair_id="x", doc_pair="toy", old_ids=["toy@old/d6"], new_ids=["toy@new/d6"], method="gold")
    msgs = build_messages(p, *toy_trees, "c2", shots)
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    shot = json.loads(msgs[2]["content"])
    assert next(iter(shot)) == "reasoning" and shot["labels"] == ["MODIFIED_NUMBER"]
