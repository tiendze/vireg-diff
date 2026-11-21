"""Build the shared `toy` fixture from old.txt / new.txt.

Run from anywhere: python tests/fixtures/toy/build_fixture.py
Uses its own minimal line-based parser on purpose (not vireg.parsing).
"""

import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from vireg.io import write_jsonl, write_tree
from vireg.schemas import (
    Change,
    Citation,
    DocTree,
    GoldPair,
    Label,
    Node,
    Pair,
    Span,
    make_pair_id,
)

DP = "toy"
CHUONG = re.compile(r"^Chương\s+([IVXLCDM]+|\d+)\b\.?\s*(.*)$")
DIEU = re.compile(r"^Điều\s+(\d+[a-zđ]?)\.\s*(.*)$")
KHOAN = re.compile(r"^(\d+)\.\s+")
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def roman_to_int(s: str) -> int:
    if s.isdigit():
        return int(s)
    total = 0
    for ch, nxt in zip(s, s[1:] + " ", strict=True):
        v = ROMAN[ch]
        total += -v if ROMAN.get(nxt, 0) > v else v
    return total


def read_source(name: str) -> str:
    raw = (HERE / name).read_bytes().decode("utf-8")
    assert "\r" not in raw, f"{name}: CR found"
    assert raw == unicodedata.normalize("NFC", raw), f"{name}: not NFC"
    text = raw.rstrip("\n")
    for line in text.split("\n"):
        assert line and line == line.strip() and "  " not in line, f"{name}: bad line {line!r}"
    return text


def build_tree(side: str, refs: dict[str, list[str]], terms: dict[str, str]) -> DocTree:
    name = f"{side}.txt"
    text = read_source(name)
    lines = text.split("\n")
    offs: list[int] = []
    pos = 0
    for ln in lines:
        offs.append(pos)
        pos += len(ln) + 1
    n_lines = len(lines)

    def start_of(i: int) -> int:
        # offset of line i; past the end it is len(text) + 1 so that "- 1" gives len(text)
        return offs[i] if i < n_lines else len(text) + 1

    is_chuong = [bool(CHUONG.match(ln)) for ln in lines]
    is_dieu = [bool(DIEU.match(ln)) for ln in lines]

    def next_header(i: int, kinds: list[list[bool]]) -> int:
        for j in range(i, n_lines):
            if any(k[j] for k in kinds):
                return j
        return n_lines

    nodes: list[Node] = []

    def add(nid, level, number, title, s, e, parent):
        nodes.append(
            Node(
                id=nid, doc_pair=DP, side=side, level=level, number=number, title=title,
                text=text[s:e], parent_id=parent, span=Span(char_start=s, char_end=e),
                refs=refs.get(nid, []),
            )
        )

    def pid(suffix: str) -> str:
        return f"{DP}@{side}/{suffix}"

    chuong_id = None
    for i, ln in enumerate(lines):
        m = CHUONG.match(ln)
        if m:
            chuong_id = pid(f"c{roman_to_int(m.group(1))}")
            end_i = next_header(i + 1, [is_chuong])
            add(chuong_id, "chuong", m.group(1), lines[i + 1],
                start_of(i + 2), start_of(end_i) - 1, None)
            continue
        m = DIEU.match(ln)
        if m:
            dieu_id = pid(f"d{m.group(1)}")
            end_i = next_header(i + 1, [is_chuong, is_dieu])
            body_end = start_of(end_i) - 1
            add(dieu_id, "dieu", m.group(1), m.group(2), start_of(i + 1), body_end, chuong_id)
            ks = [j for j in range(i + 1, end_i) if KHOAN.match(lines[j])]
            for a, j in enumerate(ks):
                km = KHOAN.match(lines[j])
                k_end = (start_of(ks[a + 1]) - 1) if a + 1 < len(ks) else body_end
                add(f"{dieu_id}/k{km.group(1)}", "khoan", km.group(1), "",
                    start_of(j) + km.end(), k_end, dieu_id)

    tree = DocTree(doc_pair=DP, side=side, source=f"tests/fixtures/toy/{name}",
                   text=text, nodes=nodes, terms=terms)
    for n in tree.nodes:
        assert tree.text[n.span.char_start:n.span.char_end] == n.text, n.id
    return tree


def locate(tree: DocTree, node_id: str, quote: str) -> Citation:
    n = tree.node(node_id)
    s = tree.text.find(quote, n.span.char_start, n.span.char_end)
    assert s >= 0, (node_id, quote)
    return Citation(side=tree.side, node_id=node_id, quote=quote,
                    char_start=s, char_end=s + len(quote))


def main() -> None:
    old = build_tree("old", {"toy@old/d4": ["toy@old/d3/k1"]}, {"tín chỉ": "toy@old/d2/k1"})
    new = build_tree("new", {"toy@new/d4": ["toy@new/d3/k1"]}, {"tín chỉ": "toy@new/d2/k1"})
    write_tree(HERE / "old.tree.json", old)
    write_tree(HERE / "new.tree.json", new)

    def o(n: int) -> str:
        return f"toy@old/d{n}"

    def w(n: int) -> str:
        return f"toy@new/d{n}"

    lb = Label
    # (old_ids, new_ids, label, indirect, via_refs, difficulty, has_crossref, split, evidence)
    gold_rows = [
        ([o(1)], [w(1)], lb.UNCHANGED, False, [], "easy", False, "dev", "Giống hệt."),
        ([o(2)], [w(2)], lb.UNCHANGED, False, [], "easy", False, "test",
         "Giống hệt, định nghĩa tín chỉ."),
        ([o(3)], [w(3)], lb.MODIFIED_NUMBER, False, [], "easy", True, "dev",
         "Khoản 1 đổi 14 thành 12 tín chỉ."),
        ([o(4)], [w(4)], lb.UNCHANGED, True, [f"{o(3)}/k1"], "easy", True, "test",
         "Văn bản giống hệt nhưng khoản 1 Điều 3 đã đổi."),
        ([o(5)], [], lb.DELETED, False, [], "hard", False, "dev", "Điều 5 cũ bị xóa."),
        ([], [w(5)], lb.ADDED, False, [], "hard", False, "test", "Điều 5 mới được thêm."),
        ([o(6)], [w(6)], lb.REWORDED, False, [], "easy", False, "test",
         "Diễn đạt lại, nghĩa không đổi."),
    ]
    gold = [
        GoldPair(pair_id=make_pair_id(oi, ni), doc_pair=DP, old_ids=oi, new_ids=ni, labels=[lab],
                 indirect=ind, via_refs=via, difficulty=diff, has_crossref=xr,
                 annotator="fixture", evidence=ev, split=split)
        for oi, ni, lab, ind, via, diff, xr, split, ev in gold_rows
    ]
    write_jsonl(HERE / "gold_pairs.jsonl", gold)

    # Deliberate A0 error: d5<->d5 is a wrong pair (old d5 deleted, new d5 added).
    pairs = [
        Pair(pair_id=make_pair_id([o(i)], [w(i)]), doc_pair=DP, old_ids=[o(i)], new_ids=[w(i)],
             score=None, method="a0", candidates=[])
        for i in range(1, 7)
    ]
    write_jsonl(HERE / "pairs_a0.jsonl", pairs)

    # The one deliberately non-verbatim quote (not present in new d6): offsets -1/-1.
    unlocated = Citation(side="new", node_id=w(6), quote="được phép nghỉ tạm thời",
                         char_start=-1, char_end=-1)
    # (label, indirect, citations, explanation)
    # Deliberate errors: d6 predicted MODIFIED_CONDITION; d4 has indirect=False.
    change_rows = [
        (lb.UNCHANGED, False, [locate(old, o(1), "áp dụng đối với sinh viên đại học")],
         "Không thay đổi."),
        (lb.UNCHANGED, False, [], "Không thay đổi."),
        (lb.MODIFIED_NUMBER, False,
         [locate(old, f"{o(3)}/k1", "14 tín chỉ"), locate(new, f"{w(3)}/k1", "12 tín chỉ")],
         "Số tín chỉ tối thiểu đổi từ 14 xuống 12."),
        (lb.UNCHANGED, False, [locate(old, o(4), "khoản 1 Điều 3")], "Điều khoản không đổi."),
        (lb.DELETED, False, [locate(old, o(5), "Sinh viên được thi lại một lần.")],
         "Điều bị xóa."),
        (lb.ADDED, False, [locate(new, w(5), "tối đa 30% khối lượng")],
         "Điều mới được thêm."),
        (lb.MODIFIED_CONDITION, False,
         [locate(old, o(6), "nghỉ học tạm thời khi có lý do chính đáng"), unlocated],
         "Điều kiện nghỉ học thay đổi."),
    ]
    changes = [
        Change(pair_id=g.pair_id, doc_pair=DP, old_ids=g.old_ids, new_ids=g.new_ids,
               labels=[lab], explanation=expl, citations=cits, indirect=ind, method="c1")
        for g, (lab, ind, cits, expl) in zip(gold, change_rows, strict=True)
    ]
    assert sum(len(c.citations) for c in changes) == 8
    write_jsonl(HERE / "changes_sample.jsonl", changes)


if __name__ == "__main__":
    main()
