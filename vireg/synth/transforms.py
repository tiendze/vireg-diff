"""Controlled text perturbations. Each returns the new text, or None if not applicable."""

import re
from collections.abc import Callable
from random import Random

from vireg.schemas import Label

# Integer part (optionally with dot thousands separators), optional decimal part ",dd", optional "%".
# Not glued to word characters, "/" (document codes like 08/2012/QH13) or a preceding "." / ",".
_NUMBER = re.compile(r"(?<![\w/.,])(\d{1,3}(?:\.\d{3})+|\d+)(,\d+)?(%?)(?![\w/])")
# A number right after one of these words is a reference, date or identifier, not a quantity.
_REF_WORD = re.compile(
    r"(?<!\w)(?:điều|khoản|điểm|chương|mục|phụ lục|số|ngày|tháng|năm)\s+$", re.IGNORECASE
)
_NEGATED_BEFORE = re.compile(r"(?<!\w)(?:không|chưa)\s+$", re.IGNORECASE)
_BEN_BEFORE = re.compile(r"(?<!\w)bên\s+$", re.IGNORECASE)
_MUST = re.compile(r"(?<!\w)phải(?!\w)", re.IGNORECASE)
_MAY = re.compile(r"(?<!\w)được(?!\w)(?!\s+phép(?!\w))", re.IGNORECASE)
_PERMITTED = re.compile(r"(?<!\w)được(?!\w)", re.IGNORECASE)


def _match_case(old: str, new: str) -> str:
    return new[0].upper() + new[1:] if old[:1].isupper() else new


def _new_value(n: int, percent: bool, rng: Random) -> int | None:
    step = max(1, 10 ** (len(str(n)) - 2))
    options = [n + k * step for k in (-2, -1, 1, 2)]
    options = [v for v in options if v >= 0 and v != n and not (percent and v > 100)]
    return rng.choice(options) if options else None


def change_number(text: str, rng: Random) -> str | None:
    """Change the integer part of one quantity; keep ",dd" decimals, "%" and dot grouping.

    Numbers in references, dates and codes are skipped. Tokens with a leading zero are skipped.
    """
    eligible = []
    for m in _NUMBER.finditer(text):
        digits = m.group(1).replace(".", "")
        if len(digits) > 1 and digits.startswith("0"):
            continue
        if _REF_WORD.search(text[: m.start()]):
            continue
        eligible.append(m)
    if not eligible:
        return None
    m = rng.choice(eligible)
    new = _new_value(int(m.group(1).replace(".", "")), bool(m.group(3)), rng)
    if new is None:
        return None
    # keep the original grouping style: "1.000.000" -> "1.020.000"
    new_str = f"{new:,}".replace(",", ".") if "." in m.group(1) else str(new)
    return text[: m.start(1)] + new_str + text[m.end(1) :]


def _replace_one(text: str, candidates: list[tuple[re.Match[str], str]], rng: Random) -> str | None:
    if not candidates:
        return None
    m, new = rng.choice(sorted(candidates, key=lambda c: c[0].start()))
    return text[: m.start()] + _match_case(m.group(), new) + text[m.end() :]


def swap_modal(text: str, rng: Random) -> str | None:
    """"phải" -> "có thể", or "được" -> "phải". Leaves "bên phải", "không phải", "không được"."""
    candidates = []
    for m in _MUST.finditer(text):
        before = text[: m.start()]
        if not (_NEGATED_BEFORE.search(before) or _BEN_BEFORE.search(before)):
            candidates.append((m, "có thể"))
    for m in _MAY.finditer(text):
        if not _NEGATED_BEFORE.search(text[: m.start()]):
            candidates.append((m, "phải"))
    return _replace_one(text, candidates, rng)


def add_negation(text: str, rng: Random) -> str | None:
    """"được" -> "không được", only where not already preceded by "không" / "chưa"."""
    candidates = [
        (m, "không được")
        for m in _PERMITTED.finditer(text)
        if not _NEGATED_BEFORE.search(text[: m.start()])
    ]
    return _replace_one(text, candidates, rng)


TRANSFORMS: dict[str, tuple[Callable[[str, Random], str | None], Label]] = {
    "number": (change_number, Label.MODIFIED_NUMBER),
    "modal": (swap_modal, Label.MODIFIED_OBLIGATION),
    "negation": (add_negation, Label.MODIFIED_OBLIGATION),
}
