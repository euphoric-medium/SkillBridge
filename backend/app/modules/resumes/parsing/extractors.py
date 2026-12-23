"""Turn PDF/DOCX bytes into plain text, or fail with a clear reason code.

Nothing embedded in the documents (scripts, macros, objects) is executed:
PyMuPDF only reads text, and python-docx only reads the document XML (with
XML entity resolution disabled).
"""

import io
import re
from dataclasses import dataclass, field

import pymupdf
from docx import Document
from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.modules.resumes.models import FileType

# Keep MuPDF's own error chatter out of the server logs.
pymupdf.TOOLS.mupdf_display_errors(False)

MAX_PDF_PAGES = 20           # resumes are short; extra pages are ignored, with a warning
MIN_USABLE_CHARACTERS = 50   # less non-space text than this = no usable text


class FailureCode:
    CORRUPTED_FILE = "corrupted_file"
    PASSWORD_PROTECTED = "password_protected"
    UNSUPPORTED_NO_TEXT = "unsupported_no_text"   # PRD FR-EXT-08
    PROCESSING_ERROR = "processing_error"         # unexpected bug; details only in logs
    INTERRUPTED = "processing_interrupted"        # the server restarted mid-way (app.recovery)


class ExtractionFailure(Exception):
    """Extraction can't continue. `message` is safe to show to the candidate."""

    def __init__(self, code: str, message: str):
        super().__init__(code)
        self.code = code
        self.message = message


NO_TEXT_MESSAGE = (
    "We couldn't find any text in this file. Scanned or image-only resumes are not "
    "supported yet. Please upload a text-based PDF or a DOCX file."
)
CORRUPTED_MESSAGE = (
    "This file appears to be damaged and couldn't be read. Please export it again "
    "and upload the new file."
)
PASSWORD_MESSAGE = (
    "This file is password-protected. Please remove the password and upload it again."
)


@dataclass
class ExtractedText:
    text: str
    page_count: int | None = None
    warnings: list[str] = field(default_factory=list)


def _usable_length(text: str) -> int:
    return len(re.sub(r"\s", "", text))


# ---------- PDF ----------

def extract_pdf(data: bytes) -> ExtractedText:
    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as error:  # PyMuPDF raises several types for unreadable files
        raise ExtractionFailure(FailureCode.CORRUPTED_FILE, CORRUPTED_MESSAGE) from error

    with document:
        if document.needs_pass:
            raise ExtractionFailure(FailureCode.PASSWORD_PROTECTED, PASSWORD_MESSAGE)
        if document.page_count == 0:
            raise ExtractionFailure(FailureCode.CORRUPTED_FILE, CORRUPTED_MESSAGE)

        warnings = []
        pages_to_read = min(document.page_count, MAX_PDF_PAGES)
        if document.page_count > MAX_PDF_PAGES:
            warnings.append(
                f"Only the first {MAX_PDF_PAGES} of {document.page_count} pages were read."
            )
        texts = []
        try:
            for page_number in range(pages_to_read):
                # sort=True reads top-to-bottom, left-to-right, which suits resumes
                texts.append(document[page_number].get_text("text", sort=True))
        except Exception as error:
            raise ExtractionFailure(FailureCode.CORRUPTED_FILE, CORRUPTED_MESSAGE) from error
        page_count = document.page_count

    text = "\n".join(texts)
    if _usable_length(text) < MIN_USABLE_CHARACTERS:
        raise ExtractionFailure(FailureCode.UNSUPPORTED_NO_TEXT, NO_TEXT_MESSAGE)
    return ExtractedText(text=text, page_count=page_count, warnings=warnings)


# ---------- DOCX ----------

def _block_lines(block) -> list[str]:
    """Text lines of a paragraph or table, in reading order."""
    if isinstance(block, Paragraph):
        return [block.text]
    lines = []
    for row in block.rows:
        seen_cells = set()
        for cell in row.cells:
            if id(cell._tc) in seen_cells:  # merged cells repeat; read them once
                continue
            seen_cells.add(id(cell._tc))
            for inner in _iter_blocks(cell):
                lines.extend(_block_lines(inner))
    return lines


def _iter_blocks(parent):
    """Paragraphs and tables of a document part (body, header or cell), in order."""
    element = parent.element.body if isinstance(parent, DocxDocument) else parent._element
    for child in element.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, parent)
        elif child.tag == qn("w:tbl"):
            yield Table(child, parent)


def extract_docx(data: bytes) -> ExtractedText:
    try:
        document = Document(io.BytesIO(data))
        lines: list[str] = []
        warnings: list[str] = []

        # Contact details are often placed in the page header.
        header_lines = []
        for section in document.sections:
            for block in _iter_blocks(section.header):
                for line in _block_lines(block):
                    if line not in header_lines:  # sections often share one header
                        header_lines.append(line)
        lines.extend(header_lines)

        for block in _iter_blocks(document):
            lines.extend(_block_lines(block))

        # Text boxes are not part of normal paragraphs in python-docx; read them
        # separately. Word stores each text box twice (modern + fallback), so
        # repeated lines are skipped.
        box_lines = []
        for box in document.element.body.iter(qn("w:txbxContent")):
            for paragraph in box.iter(qn("w:p")):
                text = "".join(node.text or "" for node in paragraph.iter(qn("w:t")))
                if text.strip() and text not in box_lines:
                    box_lines.append(text)
        if box_lines:
            lines.extend(box_lines)
            warnings.append("Text from text boxes was added at the end of the document.")
    except Exception as error:  # damaged ZIP/XML, missing parts, etc.
        raise ExtractionFailure(FailureCode.CORRUPTED_FILE, CORRUPTED_MESSAGE) from error

    text = "\n".join(lines)
    if _usable_length(text) < MIN_USABLE_CHARACTERS:
        raise ExtractionFailure(FailureCode.UNSUPPORTED_NO_TEXT, NO_TEXT_MESSAGE)
    return ExtractedText(text=text, warnings=warnings)


def extract_text(file_type: str, data: bytes) -> ExtractedText:
    if file_type == FileType.PDF:
        return extract_pdf(data)
    if file_type == FileType.DOCX:
        return extract_docx(data)
    raise ExtractionFailure(FailureCode.PROCESSING_ERROR, "Unsupported file type.")
