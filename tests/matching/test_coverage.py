from collections import Counter
from typing import Literal

from vireg.matching import Ranked
from vireg.matching.assemble import assemble_pairs
from vireg.schemas import Node, Pair

FIRST = "sinh viên hoàn thành chương trình đào tạo"
SECOND = "nộp hồ sơ trước ngày quyết định tốt nghiệp"
OTHER = "công ty đăng ký quyền sở hữu tài sản"


def _nodes(items: dict[str, str], side: Literal["old", "new"]) -> list[Node]:
    return [
        Node(
            id=node_id,
            doc_pair="toy",
            side=side,
            level="khoan",
            number=str(number),
            text=text,
            parent_id=None,
            span={"char_start": 0, "char_end": len(text)},
        )
        for number, (node_id, text) in enumerate(items.items(), start=1)
    ]


def _refine(old: dict[str, str], new: dict[str, str], ranked: Ranked) -> list[Pair]:
    from vireg.matching.coverage import refine_pairs

    baseline = assemble_pairs("toy", list(old), list(new), ranked, 0.96, "a4", 5)
    return refine_pairs("toy", _nodes(old, "old"), _nodes(new, "new"), ranked, baseline, 5)


def test_adds_rank_five_split_member():
    old = {"o": f"{FIRST} {SECOND}"}
    new = {"n1": FIRST, "n2": OTHER, "n3": OTHER, "n4": OTHER, "n5": SECOND}
    ranked = {"o": [("n1", 0.99), ("n2", 0.95), ("n3", 0.94), ("n4", 0.93), ("n5", 0.92)]}

    assert [p.pair_id for p in _refine(old, new, ranked)] == ["o|n1+n5", "-|n2", "-|n3", "-|n4"]


def test_trims_unrelated_merge_member():
    old = {"o1": FIRST, "o2": SECOND, "o3": OTHER}
    new = {"n": f"{FIRST} {SECOND}"}
    ranked = {"o1": [("n", 0.99)], "o2": [("n", 0.98)], "o3": [("n", 0.97)]}

    assert [p.pair_id for p in _refine(old, new, ranked)] == ["o1+o2|n", "o3|-"]


def test_considers_unmatched_units():
    old = {"o1": FIRST, "o2": SECOND}
    new = {"n": f"{FIRST} {SECOND}"}
    ranked = {"o1": [("n", 0.95)], "o2": [("n", 0.91)]}

    assert [p.pair_id for p in _refine(old, new, ranked)] == ["o1+o2|n"]


def test_preserves_exact_pair_and_other_owners():
    old = {"o1": FIRST, "o2": SECOND, "o3": f"{OTHER} {SECOND}"}
    new = {"n1": FIRST, "n2": SECOND, "n3": OTHER, "n4": FIRST}
    ranked = {
        "o1": [("n1", 0.99), ("n4", 0.95)],
        "o2": [("n2", 0.99)],
        "o3": [("n3", 0.99), ("n2", 0.95)],
    }

    assert [p.pair_id for p in _refine(old, new, ranked)] == ["o1|n1", "o2|n2", "o3|n3", "-|n4"]


def test_competing_proposals_are_disjoint_and_deterministic():
    # Equal token counts make the proposal gains tie.
    other = "công ty đăng ký quyền khai thác đất"
    old = {"o1": f"{FIRST} {SECOND}", "o2": f"{other} {SECOND}"}
    new = {"n1": FIRST, "n2": other, "n3": SECOND}
    ranked = {"o1": [("n1", 0.99), ("n3", 0.95)], "o2": [("n2", 0.99), ("n3", 0.94)]}

    pairs = _refine(old, new, ranked)

    assert pairs == _refine(old, new, ranked)
    assert [p.pair_id for p in pairs] == ["o1|n1", "o2|n2+n3"]
    assert Counter(node for p in pairs for node in p.old_ids) == {"o1": 1, "o2": 1}
    assert Counter(node for p in pairs for node in p.new_ids) == {"n1": 1, "n2": 1, "n3": 1}
    assert [(c.old_id, c.new_id, c.score, c.rank) for p in pairs for c in p.candidates] == [
        ("o1", "n1", 0.99, 1),
        ("o1", "n3", 0.95, 2),
        ("o2", "n2", 0.99, 1),
        ("o2", "n3", 0.94, 2),
    ]

