"""Read the text out of an uploaded resume (PDF or DOCX), safely.

- The file type is decided by its first bytes, not by its name.
- Size, page and unpacked-size limits stop oversized or zip-bomb files.
- If there is no readable text (a scanned image), we ask for another file. We never guess.
- Text that is hidden in a DOCX (hidden, white or tiny font) is kept apart and reported, because
  it is a common way to smuggle instructions to an AI screener.
"""

import io
import re
import zipfile
from dataclasses import dataclass, field
from xml.etree import ElementTree as ET

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 10
MAX_UNZIPPED_BYTES = 30 * 1024 * 1024
MIN_WORDS = 40  # fewer readable words than this means "no readable text"

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ResumeFileError(ValueError):
    """The file cannot be used. The message is safe to show to the candidate."""


@dataclass
class ResumeText:
    kind: str  # "pdf" or "docx"
    text: str  # visible text, one paragraph or line per row
    hidden_text: list[str] = field(default_factory=list)  # text a human reader would not see

    @property
    def word_count(self) -> int:
        return len(re.findall(r"[A-Za-z]{2,}", self.text))


def detect_kind(data: bytes) -> str:
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if "word/document.xml" in z.namelist():
                    return "docx"
        except zipfile.BadZipFile:
            pass
    raise ResumeFileError("Please upload your resume as a PDF or Word (.docx) file.")


def extract(data: bytes, filename: str = "") -> ResumeText:
    if len(data) > MAX_FILE_BYTES:
        raise ResumeFileError("This file is larger than 5 MB. Please upload a smaller file.")
    if not data:
        raise ResumeFileError("The file is empty. Please upload your resume again.")
    kind = detect_kind(data)
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext and ext != kind:
        raise ResumeFileError(f"This file is not a real .{ext} file. Please upload a PDF or .docx.")

    result = _read_pdf(data) if kind == "pdf" else _read_docx(data)
    if result.word_count < MIN_WORDS:
        raise ResumeFileError(
            "We could not read any text in this file. It may be a scanned image. "
            "Please upload a version where the text can be selected, such as one exported from Word."
        )
    return result


# --------------------------------------------------------------------------- PDF


def _read_pdf(data: bytes) -> ResumeText:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ResumeFileError("This PDF is password-protected. Please upload an unlocked copy.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ResumeFileError(f"Please upload a resume of at most {MAX_PDF_PAGES} pages.")
        pages = [page.extract_text() or "" for page in reader.pages]
    except PdfReadError:
        raise ResumeFileError("This PDF could not be opened. Please upload another copy.") from None
    return ResumeText(kind="pdf", text=_clean("\n".join(pages)))


# --------------------------------------------------------------------------- DOCX


def _is_hidden(run: ET.Element) -> bool:
    rpr = run.find(f"{W_NS}rPr")
    if rpr is None:
        return False
    vanish = rpr.find(f"{W_NS}vanish")
    if vanish is not None and vanish.get(f"{W_NS}val", "true") not in ("0", "false"):
        return True
    color = rpr.find(f"{W_NS}color")
    if color is not None and color.get(f"{W_NS}val", "").upper() in ("FFFFFF", "FFFFFE"):
        return True
    size = rpr.find(f"{W_NS}sz")
    return (
        size is not None
        and size.get(f"{W_NS}val", "99").isdigit()
        and int(size.get(f"{W_NS}val")) <= 6
    )


def _paragraphs(xml: bytes) -> tuple[list[str], list[str]]:
    root = ET.fromstring(xml)  # ElementTree does not resolve external entities
    visible_paras, hidden_parts = [], []
    for para in root.iter(f"{W_NS}p"):
        shown, hidden = [], []
        for node in para.iter():
            if node.tag != f"{W_NS}r":
                continue
            text = "".join(
                (t.text or "")
                if t.tag == f"{W_NS}t"
                else "\t"
                if t.tag == f"{W_NS}tab"
                else "\n"
                if t.tag in (f"{W_NS}br", f"{W_NS}cr")
                else ""
                for t in node
            )
            (hidden if _is_hidden(node) else shown).append(text)
        if "".join(shown).strip():
            visible_paras.append("".join(shown))
        if "".join(hidden).strip():
            hidden_parts.append("".join(hidden).strip())
    return visible_paras, hidden_parts


def _read_docx(data: bytes) -> ResumeText:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED_BYTES:
                raise ResumeFileError(
                    "This file is too large once opened. Please upload another copy."
                )
            parts = ["word/document.xml"] + sorted(
                n for n in z.namelist() if re.fullmatch(r"word/(header|footer)\d*\.xml", n)
            )
            visible, hidden = [], []
            for name in parts:
                v, h = _paragraphs(z.read(name))
                visible += v
                hidden += h
    except (zipfile.BadZipFile, ET.ParseError):
        raise ResumeFileError(
            "This Word file could not be opened. Please upload another copy."
        ) from None
    return ResumeText(kind="docx", text=_clean("\n".join(visible)), hidden_text=hidden)


# --------------------------------------------------------------------------- helpers


def _clean(text: str) -> str:
    text = text.replace(" ", " ").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def normalize(text: str) -> str:
    """For comparing quotes with the resume: case, spacing and punctuation variants ignored."""
    text = text.casefold()
    text = text.translate(
        str.maketrans({"–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "•": " "})
    )
    return re.sub(r"\s+", " ", re.sub(r"[^\w%.,+#/'-]+", " ", text)).strip()


def appears_in(quote: str, source: str) -> bool:
    """True if `quote` occurs in `source`, ignoring case, line breaks and spacing differences."""
    q = normalize(quote)
    return len(q) >= 8 and q in normalize(source)
