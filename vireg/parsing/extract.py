"""Read a raw file (TXT, DOCX, HTML, text-layer PDF) into one plain string.

Only the text is extracted here. Normalisation happens in normalize.py. Scanned PDFs (no text
layer) and complex tables are out of scope for the project.
"""

from pathlib import Path

from vireg.parsing.normalize import drop_repeated_lines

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


def _read_docx(path: Path) -> str:
    import docx  # python-docx

    document = docx.Document(str(path))
    # Body paragraphs only: tables are out of scope. Note: text produced by Word's automatic
    # numbering (numPr) is not part of paragraph.text; documents must type "1." / "a)" literally.
    return "\n".join(p.text for p in document.paragraphs)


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


def _read_pdf(path: Path) -> str:
    try:
        import pymupdf
    except ImportError:  # older PyMuPDF releases only expose the legacy module name
        import fitz as pymupdf

    with pymupdf.open(str(path)) as document:
        pages = [page.get_text("text") for page in document]
    return "\n".join(drop_repeated_lines(pages))
