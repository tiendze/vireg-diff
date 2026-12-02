from vireg.classify.outputs import C1Output, C2Output
from vireg.classify.prompts import PROMPT_VERSION, build_messages
from vireg.schemas import Pair


def _pair(n: int) -> Pair:
    return Pair(pair_id="x", doc_pair="toy", old_ids=[f"toy@old/d{n}"], new_ids=[f"toy@new/d{n}"], method="gold")


def test_same_prefix_across_pairs(toy_trees):
    m3 = build_messages(_pair(3), *toy_trees, "c1")
    m6 = build_messages(_pair(6), *toy_trees, "c1")
    assert m3[:-1] == m6[:-1]
    assert m3[-1] != m6[-1]


def test_last_message_has_ids_and_both_bodies(toy_trees):
    old, new = toy_trees
    last = build_messages(_pair(3), old, new, "c1")[-1]["content"]
    assert "[d3]" in last
    assert old.node("toy@old/d3").text in last
    assert new.node("toy@new/d3").text in last


def test_khoan_header_falls_back_to_parent_title(toy_trees):
    p = Pair(pair_id="x", doc_pair="toy", old_ids=["toy@old/d3/k1"], new_ids=["toy@new/d3/k1"], method="gold")
    last = build_messages(p, *toy_trees, "c1")[-1]["content"]
    assert "[d3/k1] Đăng ký học" in last


def test_prompt_version_in_system():
    from vireg.classify.prompts import SYSTEM

    assert PROMPT_VERSION in SYSTEM


def test_c2_reasoning_comes_first():
    assert next(iter(C2Output.model_json_schema()["properties"])) == "reasoning"
    assert "reasoning" not in C1Output.model_json_schema()["properties"]


def test_c2_format_differs_from_c1(toy_trees):
    assert build_messages(_pair(3), *toy_trees, "c2")[0] != build_messages(_pair(3), *toy_trees, "c1")[0]
