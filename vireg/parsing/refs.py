"""Cross-references ("khoản 1 Điều 3") and glossary terms ("Tín chỉ là ...").

Both are derived from the already-built nodes, so ids are resolved against what really exists in
the tree: a reference to an Điều that is not in this document is dropped, not invented.
"""

import re
from collections.abc import Iterator

from vireg.schemas import DocTree, Node

# "điểm a khoản 2 Điều 5", "các khoản 1, 2 và 3 của Điều này", "Điều 3a": the longest form that
# matches wins. A comma or "của" may stand between the levels.
_SEP = r"(?:\s*,\s*(?:(?:và|hoặc)\s+)?|\s+(?:và|hoặc)\s+)"
_JOIN = r"\s*,?\s+(?:của\s+)?"
_REF = re.compile(
    rf"(?:(?P<diem>điểm\s+[a-zđ]\b(?:{_SEP}(?:điểm\s+)?[a-zđ]\b)*){_JOIN})?"
    rf"(?:(?P<khoan>khoản\s+\d+(?:{_SEP}(?:khoản\s+)?\d+)*){_JOIN})?"
    r"Điều\s+(?P<dieu>\d+[a-zđ]?|này)\b",
    re.IGNORECASE,
)
# "Điều 5 Luật Giáo dục đại học" / "Điều 5 của Thông tư 08/2021" point to another document.
_EXTERNAL = re.compile(
    r"^[\s,]*(?:của\s+)?(?:Bộ\s+luật|Luật|Nghị\s+định|Thông\s+tư|Quyết\s+định|Nghị\s+quyết"
    r"|Pháp\s+lệnh|Hiến\s+pháp)\b(?!\s+này)",
    re.IGNORECASE,
)
# '"Tín chỉ" là ...' / 'Tín chỉ là ...': the term is what stands before the first " là ".
_TERM = re.compile(r'^["“‘]?(?P<term>[^:;,."“”‘’]{2,60}?)["”’]?\s+là\s')


def extract_refs(node: Node, ids: set[str]) -> list[str]:
    """Ids (in this tree) that `node` points to, in order of appearance, without duplicates."""
    if node.level == "chuong":
        return []
    found: list[str] = []
    for m, dieu in _internal_refs(node):
        for target in _resolve(dieu, m, ids):
            if target is None or target == node.id or target.startswith(node.id + "/"):
                continue
            if target not in found:
                found.append(target)
    return found


def _internal_refs(node: Node) -> Iterator[tuple[re.Match[str], str]]:
    """References to this document in `node`'s text, with the id of the Điều they name."""
    prefix = f"{node.doc_pair}@{node.side}/"
    for m in _REF.finditer(node.text):
        if _EXTERNAL.match(node.text[m.end() : m.end() + 80]):
            continue
        if m.group("dieu").lower() == "này":
            yield m, prefix + node.id.removeprefix(prefix).split("/", 1)[0]
        else:
            yield m, f"{prefix}d{m.group('dieu').lower()}"


def _khoans(m: re.Match[str]) -> list[str]:
    return re.findall(r"\d+", m.group("khoan") or "")


def _next_khoan(dieu: str, khoan: str, ids: set[str]) -> str | None:
    """The Khoản standing in for a number the source skipped (1, 3, 4: "khoản 2" means the one
    printed "3."). None unless `khoan` falls in a hole between two existing Khoản."""
    numbers = [int(i.removeprefix(f"{dieu}/k")) for i in ids
               if re.fullmatch(re.escape(dieu) + r"/k\d+", i)]
    n = int(khoan)
    above = [x for x in numbers if x > n]
    if n in numbers or not above or min(numbers) > n:
        return None
    return str(min(above))


def substituted_refs(node: Node, ids: set[str]) -> list[tuple[int, str, str]]:
    """References moved by _next_khoan: (offset in node.text, text, id used instead)."""
    found = []
    for m, dieu in _internal_refs(node):
        for khoan in _khoans(m):
            other = _next_khoan(dieu, khoan, ids)
            if other is not None:
                found.append((m.start(), m.group(0), f"{dieu}/k{other}"))
    return found


def _resolve(dieu: str, m: re.Match[str], ids: set[str]) -> list[str | None]:
    """One target per Khoản/Điểm named; if it does not exist, the Khoản from _next_khoan, else the
    closest existing ancestor."""
    khoans = [_next_khoan(dieu, k, ids) or k for k in _khoans(m)] or [None]
    diems = re.findall(r"\b[a-zđ]\b", (m.group("diem") or "").lower()) or [None]
    targets: list[str | None] = []
    for khoan in khoans:
        for diem in diems:
            parent = f"{dieu}/k{khoan}" if khoan else dieu
            candidates = [f"{parent}/p{diem}"] if diem else []
            candidates += [parent, dieu]
            targets.append(next((c for c in candidates if c in ids), None))
    return targets


def extract_terms(nodes: list[Node]) -> dict[str, str]:
    """lowercase term -> id of the node defining it, from the "Giải thích từ ngữ" Điều."""
    terms: dict[str, str] = {}
    glossaries = [n for n in nodes if n.level == "dieu" and "giải thích từ ngữ" in n.title.lower()]
    for glossary in glossaries:
        for node in nodes:
            if node.level not in ("khoan", "diem") or not node.id.startswith(glossary.id + "/"):
                continue
            first_line = node.text.split("\n", 1)[0].strip()
            if first_line.endswith(":"):  # lead-in such as "các từ ngữ được hiểu như sau:"
                continue
            m = _TERM.match(first_line)
            if m:
                term = m.group("term").strip().lower()
                if len(term.split()) <= 8:
                    terms.setdefault(term, node.id)
    return terms


def unresolved_refs(node: Node, ids: set[str]) -> list[tuple[int, str]]:
    """References to this document whose exact Điều/Khoản/Điểm is not in the tree.

    Returns (offset in node.text, matched text). A Khoản the source skipped and _next_khoan stands
    in for counts as resolved. extract_refs falls back to the closest existing ancestor for these;
    this function reports them so stats can show how many references were only partly resolved.
    """
    if node.level == "chuong":
        return []
    found = []
    for m, dieu in _internal_refs(node):
        khoans = [_next_khoan(dieu, k, ids) or k for k in _khoans(m)] or [None]
        diems = re.findall(r"\b[a-zđ]\b", (m.group("diem") or "").lower()) or [None]
        parents = [f"{dieu}/k{k}" if k else dieu for k in khoans]
        wanted = [f"{p}/p{d}" if d else p for p in parents for d in diems]
        if any(w not in ids for w in wanted):
            found.append((m.start(), m.group(0)))
    return found


def term_usage(node: Node, tree: DocTree) -> list[str]:
    """Glossary terms (keys of tree.terms) used in node.text, in order of first appearance.

    Case-insensitive, whole words only. A term is skipped in the node that defines it and in that
    node's ancestors (the "Giải thích từ ngữ" Điều does not "use" its own definitions).
    This is the one definition shared by annotate (has_crossref) and the agent (Phase 6).
    """
    text = node.text.lower()
    hits = []
    for term, defining_id in tree.terms.items():
        if defining_id == node.id or defining_id.startswith(node.id + "/"):
            continue
        m = re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text)
        if m:
            hits.append((m.start(), term))
    return [term for _, term in sorted(hits)]
