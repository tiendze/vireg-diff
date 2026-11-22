"""Text normalisation: Unicode NFC, line endings, blank lines, page furniture.

The tree builder (structure.py) works line by line, so this module's job is to turn whatever the
extractor produced into one clean line per paragraph: no blank lines, no stray spaces, no page
numbers or running headers/footers.
"""

import re
import unicodedata
from collections import Counter

# Characters that carry no meaning and break string matching.
# Zero-width space/non-joiner/joiner, word joiner, BOM, soft hyphen (written with chr() on purpose:
# invisible characters are unreadable in source code and rejected by ruff).
_INVISIBLE = "".join(chr(c) for c in (0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0xAD))
# Spaces to collapse: tab, no-break space, the U+2000-U+200A range, narrow/medium/ideographic.
_SPACES = re.compile(
    "[ \t" + "".join(chr(c) for c in (0xA0, 0x2000)) + "-" + chr(0x200A)
    + "".join(chr(c) for c in (0x202F, 0x205F, 0x3000)) + "]+"
)

# Lines that are page furniture, never regulation text: "12", "- 12 -", "Trang 3/10".
_PAGE_NUMBER = re.compile(
    r"^(?:[-–—]\s*)?(?:trang\s+)?\d{1,4}(?:\s*/\s*\d{1,4})?(?:\s*[-–—])?$", re.IGNORECASE
)
# Gazette running header, e.g. "CÔNG BÁO/Số 123 + 124/Ngày 01-02-2021".
_GAZETTE = re.compile(r"^công\s+báo\b.*\d", re.IGNORECASE)

# Lines that must never be dropped as a "repeated header/footer", even if they repeat on many pages.
_STRUCTURAL = re.compile(r"^(?:điều|chương|mục|phụ\s+lục)\b|^\d+\.\s|^[a-zđ]\)\s", re.IGNORECASE)


def is_page_furniture(line: str) -> bool:
    return bool(_PAGE_NUMBER.match(line) or _GAZETTE.match(line))


def normalize_text(raw: str) -> str:
    """Return NFC text with one non-empty, stripped line per paragraph and no page furniture."""
    text = unicodedata.normalize("NFC", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    for ch in (chr(0x2028), chr(0x2029), "\x0b", "\x0c"):  # line/paragraph separators, VT, FF
        text = text.replace(ch, "\n")
    for ch in _INVISIBLE:
        text = text.replace(ch, "")
    lines = []
    for line in text.split("\n"):
        line = _SPACES.sub(" ", line).strip()
        if line and not is_page_furniture(line):
            lines.append(line)
    return "\n".join(lines)


def _repeat_key(line: str) -> str:
    # "Trang 3" and "Trang 4" are the same running footer: compare with digits masked.
    return re.sub(r"\d+", "#", line.strip().lower())


def repeated_line_keys(
    pages: list[list[str]], min_pages: int = 3, ratio: float = 0.5
) -> set[str]:
    """Keys (see _repeat_key) of lines that occur on at least half of the pages.

    Empty when there are too few pages to tell a running header from ordinary text.
    """
    if len(pages) < min_pages:
        return set()
    counts: Counter[str] = Counter()
    for lines in pages:
        counts.update({_repeat_key(ln) for ln in lines if ln.strip()})
    threshold = max(min_pages, ratio * len(pages))
    return {key for key, c in counts.items() if c >= threshold}


def is_running_line(line: str, repeated: set[str], max_len: int = 100) -> bool:
    """True for a short running header/footer line. Structural lines (Điều, Chương, "1.",
    "a)") are never running lines."""
    stripped = line.strip()
    if not stripped or _STRUCTURAL.match(stripped):
        return False
    return len(stripped) <= max_len and _repeat_key(stripped) in repeated


def drop_repeated_lines(
    pages: list[str], min_pages: int = 3, ratio: float = 0.5, max_len: int = 100
) -> list[str]:
    """Remove running headers/footers: short lines that appear on at least half of the pages.

    Used for PDF only (page boundaries are known there). Structural lines (Điều, Chương, "1.",
    "a)") are always kept.
    """
    repeated = repeated_line_keys([page.split("\n") for page in pages], min_pages, ratio)
    if not repeated:
        return pages
    return [
        "\n".join(ln for ln in page.split("\n") if not is_running_line(ln, repeated, max_len))
        for page in pages
    ]
