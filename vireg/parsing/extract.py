"""Read a raw file (TXT, DOCX, HTML, text-layer PDF) into one plain string.

Only the text is extracted here; normalisation happens in normalize.py. The goal is one line per
paragraph whatever the format, so the same paragraph gives the same string from DOCX and PDF:
- DOCX: paragraphs and tables in body order; each table row becomes one line.
- PDF: lines wrapped by the page width are joined back into paragraphs (see reflow_pdf_lines).
Scanned PDFs (no text layer) are out of scope for the project.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vireg.parsing.normalize import is_page_furniture, is_running_line, repeated_line_keys

SUPPORTED = (".docx", ".html", ".htm", ".pdf", ".txt")

# Block-level HTML tags; text is taken from the innermost ones so a paragraph is one line.
_BLOCK_TAGS = ["p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "blockquote"]


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_bytes().decode("utf-8-sig")
    if suffix == ".docx":
        return _read_docx(path)
    if suffix in (".html", ".htm"):
        return _read_html(path)
    if suffix == ".pdf":
        return _read_pdf(path)
    raise ValueError(f"unsupported file type {suffix!r}: {path.name} (supported: {SUPPORTED})")


# --- DOCX ----------------------------------------------------------------------------------------


def _read_docx(path: Path) -> str:
    import docx  # python-docx

    document = docx.Document(str(path))
    lines: list[str] = []
    _docx_blocks(document.element.body, lines)
    # Note: text produced by Word's automatic numbering (numPr) is not part of the paragraph
    # text; documents must type "1." / "a)" literally.
    return "\n".join(lines)


def _docx_paragraph_text(p: Any) -> str:
    from docx.text.paragraph import Paragraph

    return Paragraph(p, None).text


def _docx_blocks(parent: Any, lines: list[str]) -> None:
    """Append the text of parent's paragraphs and tables (lxml elements), in document order."""
    from docx.oxml.ns import qn

    for child in parent.iterchildren():
        if child.tag == qn("w:p"):
            lines.append(_docx_paragraph_text(child))
        elif child.tag == qn("w:tbl"):
            # one line per row; cells (and paragraphs inside a cell) separated by a space
            for tr in child.iterchildren(qn("w:tr")):
                cells = []
                for tc in tr.iterchildren(qn("w:tc")):
                    texts = (_docx_paragraph_text(p).strip() for p in tc.iter(qn("w:p")))
                    cell = " ".join(t for t in texts if t)
                    if cell:
                        cells.append(cell)
                lines.append(" ".join(cells))
        elif child.tag == qn("w:sdt"):  # content control: its paragraphs are one level down
            content = child.find(qn("w:sdtContent"))
            if content is not None:
                _docx_blocks(content, lines)


# --- HTML ----------------------------------------------------------------------------------------


def _read_html(path: Path) -> str:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(path.read_bytes(), "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    blocks = [tag for tag in soup.find_all(_BLOCK_TAGS) if tag.find(_BLOCK_TAGS) is None]
    lines = [tag.get_text("") for tag in blocks]
    if not any(ln.strip() for ln in lines):
        return soup.get_text("\n")
    return "\n".join(lines)


# --- PDF -----------------------------------------------------------------------------------------


@dataclass
class PdfLine:
    """One text line of a PDF page with its bounding box (PDF points, origin top-left)."""

    text: str
    x0: float
    y0: float
    x1: float
    y1: float


# A line starting like this always begins a new paragraph, whatever the geometry says. Only real
# headings count: a wrapped line "Điều 2 của Quy chế này;" (no "." after the number) is text.
_NEW_PARAGRAPH = re.compile(
    r"^(?:Điều|ĐIỀU)\s+\d+[a-zđ]?\s*[.:]|^(?:Chương|CHƯƠNG|Mục|MỤC)\s+(?:[IVXLCDM]+|\d+)\s*[.:]?$"
    r"|^Nơi nhận\b|^\d+\.\s|^[a-zđ]\)\s|^[-+*•]\s"
)


def _merge_same_row(lines: list[PdfLine]) -> list[PdfLine]:
    """Glue pieces of one visual line (e.g. a bullet "-" and its text) into one PdfLine."""
    out: list[PdfLine] = []
    for line in lines:
        prev = out[-1] if out else None
        if (
            prev is not None
            # vertical centres closer than half a line height: same row (table cells may sit a
            # few points apart)
            and abs((prev.y0 + prev.y1) - (line.y0 + line.y1)) / 2
            < 0.5 * min(prev.y1 - prev.y0, line.y1 - line.y0)
            and line.x0 >= prev.x1 - 1
        ):
            out[-1] = PdfLine(f"{prev.text} {line.text}", prev.x0, prev.y0, line.x1, prev.y1)
        else:
            out.append(line)
    return out


def _margin(values: list[float], pick_max: bool, tol: float = 3.0, min_lines: int = 3) -> float:
    """The outermost x shared by at least min_lines lines (justified text lines up on both
    margins); a lone heading sticking out, e.g. a page header, does not move the margin."""
    ordered = sorted(values, reverse=pick_max)
    for v in ordered:
        if sum(abs(w - v) <= tol for w in values) >= min_lines:
            return v
    return ordered[0]


def reflow_pdf_lines(pages: list[list[PdfLine]], page_widths: list[float]) -> list[str]:
    """Drop page furniture and join lines the page width wrapped: one string per paragraph.

    Text in these PDFs is justified, so line b may continue line a only when a reaches the right
    margin. b then continues the paragraph if it starts
    - at the left margin (paragraphs with a first-line indent), or
    - not left of the paragraph's first line, at the same x as earlier continuation lines
      (hanging indent for "a) ..." points, or a whole paragraph indented as a block),
    and does not start like a new Điều/Chương/Khoản/Điểm. Works across page breaks too.
    """
    cleaned = [_merge_same_row([ln for ln in page if ln.text.strip()]) for page in pages]
    repeated = repeated_line_keys([[ln.text.strip() for ln in page] for page in cleaned])
    paragraphs: list[str] = []
    prev_full = False  # the last line kept reached the right margin
    first_x0 = 0.0  # x0 of the current paragraph's first line
    cont_x0: float | None = None  # x0 of its continuation lines, once one is seen
    for page, width in zip(cleaned, page_widths, strict=True):
        body = [
            ln for ln in page
            if not is_page_furniture(ln.text.strip()) and not is_running_line(ln.text, repeated)
        ]
        if not body:
            continue
        tol = 0.02 * width
        left = _margin([ln.x0 for ln in body], pick_max=False)
        right = _margin([ln.x1 for ln in body], pick_max=True)
        for ln in body:
            text = " ".join(ln.text.split())
            at_left = ln.x0 <= left + tol
            hanging = ln.x0 >= first_x0 - tol and (cont_x0 is None or abs(ln.x0 - cont_x0) <= tol)
            if (
                paragraphs
                and prev_full
                and (at_left or hanging)
                and not _NEW_PARAGRAPH.match(text)
            ):
                paragraphs[-1] = f"{paragraphs[-1]} {text}"
                cont_x0 = ln.x0
            else:
                paragraphs.append(text)
                first_x0, cont_x0 = ln.x0, None
            prev_full = ln.x1 >= right - 0.03 * width
    return paragraphs


def _read_pdf(path: Path) -> str:
    try:
        import pymupdf
    except ImportError:  # older PyMuPDF releases only expose the legacy module name
        import fitz as pymupdf

    pages: list[list[PdfLine]] = []
    widths: list[float] = []
    with pymupdf.open(str(path)) as document:
        for page in document:
            lines = []
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    text = "".join(span["text"] for span in line["spans"])
                    lines.append(PdfLine(text, *line["bbox"]))
            pages.append(lines)
            widths.append(page.rect.width)
    return "\n".join(reflow_pdf_lines(pages, widths))
