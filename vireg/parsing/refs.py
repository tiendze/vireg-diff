"""Cross-references ("khoản 1 Điều 3") and glossary terms ("Tín chỉ là ...").

Both are derived from the already-built nodes, so ids are resolved against what really exists in
the tree: a reference to an Điều that is not in this document is dropped, not invented.
"""

import re

from vireg.schemas import Node

# "điểm a khoản 2 Điều 5", "khoản 1 Điều 3", "Điều 3a": the longest form that matches wins.
_REF = re.compile(
    r"(?:điểm\s+(?P<diem>[a-zđ])\s+)?(?:khoản\s+(?P<khoan>\d+)\s+)?Điều\s+(?P<dieu>\d+[a-zđ]?)\b",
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
    prefix = f"{node.doc_pair}@{node.side}/"
    found: list[str] = []
    for m in _REF.finditer(node.text):
        if _EXTERNAL.match(node.text[m.end() : m.end() + 80]):
            continue
        target = _resolve(prefix, m, ids)
        if target is None or target == node.id or target.startswith(node.id + "/"):
            continue
        if target not in found:
            found.append(target)
    return found


def _resolve(prefix: str, m: re.Match[str], ids: set[str]) -> str | None:
    dieu = f"{prefix}d{m.group('dieu').lower()}"
    khoan, diem = m.group("khoan"), m.group("diem")
    candidates = []
    if diem:
        candidates.append(f"{dieu}/k{khoan}/{diem.lower()}" if khoan else f"{dieu}/{diem.lower()}")
    if khoan:
        candidates.append(f"{dieu}/k{khoan}")
    candidates.append(dieu)
    return next((c for c in candidates if c in ids), None)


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
