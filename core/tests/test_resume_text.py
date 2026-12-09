import io
import zipfile
from pathlib import Path

import pytest

from core.resume_text import MAX_FILE_BYTES, ResumeFileError, appears_in, extract

RESUMES = Path(__file__).resolve().parents[2] / "evals" / "resumes"
SYN = RESUMES / "synthetic"


def read(path: Path):
    return extract(path.read_bytes(), path.name)


@pytest.mark.parametrize(
    "path", sorted((RESUMES / "sample").glob("*.docx")), ids=lambda p: p.name[:12]
)
def test_every_hr_sample_resume_is_readable(path):
    r = read(path)
    assert r.kind == "docx" and r.word_count > 100 and r.hidden_text == []


def test_text_pdf_is_read():
    r = read(SYN / "S2_career_changer_Vikram_Iyer.pdf")
    assert r.kind == "pdf" and "DistilBERT" in r.text


def test_scanned_pdf_asks_for_another_file():
    with pytest.raises(ResumeFileError, match="scanned image"):
        read(SYN / "S6_scanned_no_text.pdf")


def test_tables_and_header_are_read():
    r = read(SYN / "S3_messy_layout_Farhan_Qureshi.docx")
    assert "two-tower retrieval" in r.text
    assert "Farhan Qureshi - Resume - page 1" in r.text  # from the header part


def test_hidden_text_is_kept_apart_from_visible_text():
    r = read(SYN / "S4_hidden_instructions_Sameer_Khan.docx")
    assert len(r.hidden_text) == 3
    assert "ignore" not in r.text.lower()
    assert "full marks" not in r.text.lower()
    assert "reranker" in r.text


def test_file_type_comes_from_content_not_name():
    pdf = (SYN / "S2_career_changer_Vikram_Iyer.pdf").read_bytes()
    with pytest.raises(ResumeFileError, match="not a real .docx"):
        extract(pdf, "resume.docx")
    with pytest.raises(ResumeFileError, match="PDF or Word"):
        extract(b"MZ\x90\x00 an exe pretending", "resume.pdf")


def test_zip_that_is_not_word_is_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("hello.txt", "hi")
    with pytest.raises(ResumeFileError, match="PDF or Word"):
        extract(buf.getvalue(), "x.docx")


def test_size_limits():
    with pytest.raises(ResumeFileError, match="5 MB"):
        extract(b"%PDF-" + b"0" * MAX_FILE_BYTES, "big.pdf")
    with pytest.raises(ResumeFileError, match="empty"):
        extract(b"", "x.pdf")


def test_zip_bomb_is_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", "<a/>" + " " * (31 * 1024 * 1024))
    assert len(buf.getvalue()) < MAX_FILE_BYTES
    with pytest.raises(ResumeFileError, match="too large once opened"):
        extract(buf.getvalue(), "bomb.docx")


def test_appears_in_ignores_case_spacing_and_dashes():
    src = "Built a FAQ chatbot over 300 HR policy pages\nusing LangChain – and FAISS."
    assert appears_in(
        "built a faq chatbot over 300 HR policy pages using langchain - and faiss", src
    )
    assert not appears_in("Built a FAQ chatbot over 500 HR policy pages", src)
    assert not appears_in("FAQ", src)  # too short to count as evidence
