"""Build the Chương → Điều → Khoản → Điểm tree (DocTree) from normalised text.

Contract (see vireg/schemas.py): every Node's text is exactly
tree.text[span.char_start:span.char_end]; ids look like "<doc_pair>@<side>/c1", ".../d3",
".../d3/k1", ".../d3/k1/pa"; nodes are listed in document order (parent before children).

Rules that keep the parser from being fooled by ordinary lines:
- "N." starts a Khoản when N is the next number inside the Điều (1, 2, 3, ...); "a)" starts an Điểm
  when it is the next letter (đ, f, j, w, z may be left out: "c, d, đ, e, g" and "c, d, e, f, g").
- Numbering mistakes of the source are kept as printed: a number skipped for good (1, 3, 4) is
  accepted, a repeated one (3, 3) gets the id suffix "_2". A list that restarts ("1." after "5.")
  stays text. numbering_warnings() lists all of these so nothing is swallowed silently.
- Lines starting with "Mục" end the previous Điều but get no node (the schema has no such level).
- A "Nơi nhận" / standalone "Phụ lục" line, or a signature title ("HIỆU TRƯỞNG",
  "KT. BỘ TRƯỞNG", ...), ends the Điều/Chương above it and is kept in tree.text but belongs to no
  node; an Điều after it starts a new root (parent_id None).
- If the text has a Chương, everything before the first Chương line is preamble (the issuing
  Quyết định/Thông tư, with its own Điều 1-3) and belongs to no node.
"""

import re

from vireg.parsing.refs import extract_refs, extract_terms, substituted_refs
from vireg.schemas import DocTree, Level, Node, Side, Span

CHUONG = re.compile(r"^(?:Chương|CHƯƠNG)\s+([IVXLCDM]+|\d+)\b\s*[.:]?\s*(.*)$")
MUC = re.compile(r"^(?:Mục|MỤC)\s+(?:\d+|[IVXLCDM]+)\b")
DIEU = re.compile(r"^(?:Điều|ĐIỀU)\s+(\d+[a-zđ]?)\s*[.:]\s*(.*)$")
KHOAN = re.compile(r"^(\d+)\.\s+")
DIEM = re.compile(r"^([a-zđ])\)\s+")
# "Nơi nhận:" (signature block) or a standalone "PHỤ LỤC 1" heading; a sentence that merely starts
# with "Phụ lục 1 ban hành kèm theo ..." is ordinary text and must not match.
END = re.compile(r"^(?:Nơi nhận\b|(?:PHỤ LỤC|Phụ lục)(?:\s+(?:[IVXLCDM]+|\d+))?\s*[:.]?$)")
# Signature block: an upper-case signer title at the start of a line ("HIỆU TRƯỞNG", or
# "KT. HIỆU TRƯỞNG PHÓ HIỆU TRƯỞNG TS. ..." when a Word table row is flattened). Body text writes
# "Hiệu trưởng" in normal case, so it never matches.
SIGNATURE = re.compile(
    r"^(?:(?:KT|TM|TL|Q)\.\s*)?(?:PHÓ\s+)?(?:HIỆU TRƯỞNG|BỘ TRƯỞNG|THỨ TRƯỞNG|GIÁM ĐỐC|CHỦ TỊCH)"
    r"(?:\s|$)"
)

# Order of lettered points. Vietnamese drafting has no f, j, w, z; some schools use the Latin
# alphabet, which has no đ: these letters may be left out.
DIEM_LETTERS = "abcdđefghijklmnopqrstuvwxyz"
_OPTIONAL_LETTERS = "đfjwz"
# How many numbers/letters the source may skip before a line is taken for ordinary text.
MAX_SKIP = 2
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


class ParseError(ValueError):
    """The text cannot be turned into a consistent tree."""


def roman_to_int(s: str) -> int:
    if s.isdigit():
        return int(s)
    total = 0
    for ch, nxt in zip(s, s[1:] + " ", strict=True):
        v = _ROMAN[ch]
        total += -v if _ROMAN.get(nxt, 0) > v else v
    return total


def _line_kind(line: str) -> str | None:
    if END.match(line) or SIGNATURE.match(line):
        return "end"
    if CHUONG.match(line):
        return "chuong"
    if MUC.match(line):
        return "muc"
    if DIEU.match(line):
        return "dieu"
    return None


def _first_kind(kinds: list[str | None], start: int, wanted: set[str]) -> int:
    for j in range(start, len(kinds)):
        if kinds[j] in wanted:
            return j
    return len(kinds)


def _skipped(last: str | None, number: str) -> list[str] | None:
    """Numbers/letters missing between two items; None if `number` does not come after `last`."""
    if number.isdigit():
        lo, hi = int(last or 0), int(number)
        return [str(x) for x in range(lo + 1, hi)] if hi > lo else None
    lo, hi = DIEM_LETTERS.index(last) if last else -1, DIEM_LETTERS.index(number)
    if hi <= lo:
        return None
    return [c for c in DIEM_LETTERS[lo + 1 : hi] if c not in _OPTIONAL_LETTERS]


def _items(lines: list[str], lo: int, hi: int, what: str) -> list[tuple[int, int, str]]:
    """Lines in [lo, hi) that start a Khoản ("1.") or Điểm ("a)"): (line, end of marker, number).

    See the module docstring for which numbers are accepted.
    """
    pattern = KHOAN if what == "khoan" else DIEM
    marked: list[tuple[int, int, str]] = []
    for j in range(lo, hi):
        m = pattern.match(lines[j])
        if m is not None:
            number = str(int(m.group(1))) if what == "khoan" else m.group(1)
            marked.append((j, m.end(), number))
    found: list[tuple[int, int, str]] = []
    last: str | None = None
    in_sequence = True  # False after a rejected line: we may be inside a nested list
    for a, item in enumerate(marked):
        number = item[2]
        skipped = _skipped(last, number)
        if skipped is None:
            ok = in_sequence and number == last and number not in ("1", "a")
        elif skipped:
            later = {it[2] for it in marked[a + 1 :]}
            ok = (
                last is not None
                and in_sequence
                and len(skipped) <= MAX_SKIP
                and later.isdisjoint(skipped)
            )
        else:
            ok = True
        in_sequence = ok
        if ok:
            found.append(item)
            last = number
    return found


def build_tree(text: str, doc_pair: str, side: Side, source: str) -> DocTree:
    lines = text.split("\n")
    n = len(lines)
    offsets: list[int] = []
    pos = 0
    for line in lines:
        offsets.append(pos)
        pos += len(line) + 1
    total = len(text)

    def start_of(i: int) -> int:
        return offsets[i] if i < n else total

    def end_of(i: int) -> int:
        # end (exclusive) of the text before line i, i.e. without the "\n" that precedes it
        return offsets[i] - 1 if i < n else total

    kinds = [_line_kind(line) for line in lines]
    # preamble: the issuing decision before the first Chương has its own Điều 1-3; skip it
    first_chuong = _first_kind(kinds, 0, {"chuong"})
    if first_chuong < n:
        kinds[:first_chuong] = [None] * first_chuong
    nodes: list[Node] = []
    line_of: dict[str, int] = {}

    def add(suffix: str, level: Level, number: str, title: str, s: int, e: int,
            parent: str | None, at_line: int) -> str:
        node_id = f"{doc_pair}@{side}/{suffix}"
        if node_id in line_of:
            raise ParseError(
                f"{side}: duplicate id {node_id} (lines {line_of[node_id] + 1} and {at_line + 1}); "
                "is the same Điều/Chương number used twice?"
            )
        line_of[node_id] = at_line
        e = max(s, e)
        nodes.append(
            Node(id=node_id, doc_pair=doc_pair, side=side, level=level, number=number, title=title,
                 text=text[s:e], parent_id=parent, span=Span(char_start=s, char_end=e))
        )
        return node_id

    def add_items(parent_suffix: str, parent_id: str, what: str, lo: int, hi: int,
                  parent_end: int) -> int:
        found = _items(lines, lo, hi, what)
        for a, (j, marker_end, number) in enumerate(found):
            last = a + 1 == len(found)
            s = start_of(j) + marker_end
            e = parent_end if last else start_of(found[a + 1][0]) - 1
            leaf = f"k{number}" if what == "khoan" else f"p{number}"
            nth = sum(1 for item in found[: a + 1] if item[2] == number)
            if nth > 1:
                leaf = f"{leaf}_{nth}"
            suffix = f"{parent_suffix}/{leaf}"
            level: Level = "khoan" if what == "khoan" else "diem"
            node_id = add(suffix, level, number, "", s, e, parent_id, j)
            if what == "khoan":
                item_hi = hi if last else found[a + 1][0]
                add_items(suffix, node_id, "diem", j + 1, item_hi, e)
        return len(found)

    chuong_id: str | None = None
    for i, line in enumerate(lines):
        kind = kinds[i]
        if kind == "end":
            chuong_id = None
        elif kind == "chuong":
            m = CHUONG.match(line)
            assert m is not None
            title = m.group(2).strip()
            body = i + 1
            # the title is usually the next line ("Chương I" / "QUY ĐỊNH CHUNG")
            if not title and body < n and kinds[body] is None and not KHOAN.match(lines[body]):
                title = lines[body]
                body += 1
            end = _first_kind(kinds, i + 1, {"chuong", "end"})
            number = m.group(1)
            e = end_of(end)
            chuong_id = add(f"c{roman_to_int(number)}", "chuong", number, title,
                            min(start_of(body), e), e, None, i)
        elif kind == "dieu":
            m = DIEU.match(line)
            assert m is not None
            end = _first_kind(kinds, i + 1, {"chuong", "muc", "dieu", "end"})
            # an empty body gets the empty span at the end of its own header line, so it still
            # lies inside its parent
            e = end_of(end)
            s = min(start_of(i + 1), e)
            suffix = f"d{m.group(1)}"
            dieu_id = add(suffix, "dieu", m.group(1), m.group(2).strip(), s, e, chuong_id, i)
            # an Điều without Khoản may list its Điểm directly ("a)", "b)")
            if not add_items(suffix, dieu_id, "khoan", i + 1, end, e):
                add_items(suffix, dieu_id, "diem", i + 1, end, e)

    ids = {node.id for node in nodes}
    for node in nodes:
        node.refs = extract_refs(node, ids)
    tree = DocTree(doc_pair=doc_pair, side=side, source=source, text=text, nodes=nodes,
                   terms=extract_terms(nodes))
    validate_tree(tree)
    return tree


def validate_tree(tree: DocTree) -> None:
    """Check the invariants every downstream stage relies on; raise ParseError if one fails."""
    seen: dict[str, Node] = {}
    for node in tree.nodes:
        if node.id in seen:
            raise ParseError(f"duplicate id {node.id}")
        s, e = node.span.char_start, node.span.char_end
        if tree.text[s:e] != node.text:
            raise ParseError(f"{node.id}: text does not match span [{s}, {e})")
        if node.parent_id is not None:
            parent = seen.get(node.parent_id)
            if parent is None:
                raise ParseError(f"{node.id}: parent {node.parent_id} missing or listed later")
            if not parent.span.char_start <= s <= e <= parent.span.char_end:
                raise ParseError(f"{node.id}: span is not inside its parent {node.parent_id}")
        seen[node.id] = node


def numbering_warnings(tree: DocTree) -> list[str]:
    """Places to check by hand, in document order: Khoản/Điểm whose number jumps or repeats,
    lines inside an Điều that look like "N." / "a)" but did not become a node, and references to a
    skipped Khoản."""
    prefix = f"{tree.doc_pair}@{tree.side}/"
    found: list[tuple[int, str]] = []
    items = [n for n in tree.nodes if n.level in ("khoan", "diem")]
    last: dict[str | None, str] = {}  # parent id -> number of its latest child
    for n in items:
        short = n.id.removeprefix(prefix)
        prev = last.get(n.parent_id)
        if prev == n.number:
            found.append((n.span.char_start, f"{short}: repeats number {n.number}"))
        elif prev is not None and _skipped(prev, n.number):
            found.append((n.span.char_start, f"{short}: jumps from {prev} to {n.number}"))
        last[n.parent_id] = n.number
    starts = {n.span.char_start for n in items}
    inside = [n for n in tree.nodes if n.level != "chuong"]
    pos = 0
    for line in tree.text.split("\n"):
        m = KHOAN.match(line) or DIEM.match(line)
        if m is not None and pos + m.end() not in starts:
            owners = [n for n in inside if n.span.char_start <= pos < n.span.char_end]
            if owners:
                short = owners[-1].id.removeprefix(prefix)
                found.append((pos, f"{short}: line not a node: {line[:60]!r}"))
        pos += len(line) + 1
    ids = {n.id for n in tree.nodes}
    moved: dict[tuple[int, str], str] = {}  # a child's text is in its parent's too: deepest wins
    for n in inside:
        for offset, quote, target in substituted_refs(n, ids):
            moved[n.span.char_start + offset, target] = (
                f"{n.id.removeprefix(prefix)}: {quote!r} does not exist, "
                f"using {target.removeprefix(prefix)}"
            )
    found += [(start, message) for (start, _), message in moved.items()]
    return [message for _, message in sorted(found, key=lambda f: f[0])]
