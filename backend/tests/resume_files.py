"""Builds real PDF and DOCX test files in memory (no files checked into the repo)."""

import io
import pathlib
import zipfile

import pymupdf
from docx import Document

SAMPLE_TEXT = (pathlib.Path(__file__).parent / "fixtures" / "sample_resume.txt").read_text(encoding="utf-8")

PDF_LINES = [
    "Ravi Kumar",
    "ravi.kumar@example.com | +91 91234 56789",
    "EDUCATION",
    "B.Tech in Information Technology",
    "National Institute of Technology, Warangal | 2020 - 2024 | CGPA: 8.1/10",
    "SKILLS",
    "Python, Django, PostgreSQL, Docker, ReactJS",
    "PROJECTS",
    "Library Manager | Django",
    "- Built a book lending system with Django and PostgreSQL.",
]


def text_pdf(lines: list[str] = PDF_LINES) -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=10)
        y += 14
    return document.tobytes()


def image_only_pdf() -> bytes:
    """Like a scanned page: a picture, no text layer."""
    document = pymupdf.open()
    page = document.new_page()
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 100), False)
    pixmap.clear_with(180)
    page.insert_image(pymupdf.Rect(72, 72, 472, 272), pixmap=pixmap)
    return document.tobytes()


def encrypted_pdf() -> bytes:
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Secret resume text " * 10)
    return document.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="open-sesame", owner_pw="owner-pass"
    )


def corrupted_pdf() -> bytes:
    """Passes the upload check (PDF header and end marker) but is garbage inside."""
    return b"%PDF-1.7\n" + bytes(range(256)) * 20 + b"\n%%EOF\n"


def sample_docx(text: str = SAMPLE_TEXT, header: str | None = None, table_rows=None) -> bytes:
    document = Document()
    if header:
        document.sections[0].header.paragraphs[0].text = header
    for line in text.split("\n"):
        document.add_paragraph(line)
    if table_rows:
        table = document.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r, row in enumerate(table_rows):
            for c, value in enumerate(row):
                table.cell(r, c).text = value
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def empty_docx() -> bytes:
    buffer = io.BytesIO()
    Document().save(buffer)
    return buffer.getvalue()


def broken_docx() -> bytes:
    """A real DOCX whose main XML part has been damaged."""
    source = zipfile.ZipFile(io.BytesIO(sample_docx("Some text that is long enough " * 5)))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename == "word/document.xml":
                data = data[: len(data) // 2]  # cut the XML in half
            target.writestr(item, data)
    return buffer.getvalue()


# An Office "compound file" header: what password-protected DOCX files look like.
PASSWORD_PROTECTED_DOCX = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 512
