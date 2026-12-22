"""Checks that an upload really is a PDF or DOCX, by looking at its bytes.

The file name's extension is only a first filter. A text file renamed to
"cv.pdf" is rejected because its content doesn't look like a PDF. No document
is opened or parsed for content here; that belongs to text extraction later.
"""

import io
import re
import unicodedata
import zipfile

from app.modules.resumes.models import FileType

ALLOWED_EXTENSIONS = {".pdf": FileType.PDF, ".docx": FileType.DOCX}

# DOCX safety limits (a DOCX is a ZIP archive).
DOCX_MAX_ENTRIES = 1000
DOCX_MAX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024  # guards against "zip bombs"
DOCX_CONTENT_TYPES_MAX_BYTES = 1024 * 1024

# Only a normal Word document qualifies. Macro-enabled (.docm) and template
# files declare a different main content type, so they are rejected.
DOCX_MAIN_CONTENT_TYPE = (
    b"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
)

FILENAME_MAX_LENGTH = 255


class InvalidResumeFileError(Exception):
    """The upload is not an acceptable resume. The message is safe to show users."""


def clean_filename(raw_name: str) -> str:
    """Turn a client-supplied name into a safe display name.

    Drops any folder part ("../../x.pdf" -> "x.pdf", "C:\\a\\x.pdf" -> "x.pdf"),
    removes invisible/control characters and limits the length. The result is
    only ever stored as text; it is never used to build a file path.
    """
    name = raw_name.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C")
    name = re.sub(r"\s+", " ", name).strip()
    if len(name) > FILENAME_MAX_LENGTH:
        stem, dot, ext = name.rpartition(".")
        keep = FILENAME_MAX_LENGTH - len(dot + ext)
        name = (stem[:keep] + dot + ext) if dot and keep > 0 else name[:FILENAME_MAX_LENGTH]
    return name


def file_type_from_name(filename: str) -> FileType:
    lowered = filename.lower()
    for extension, file_type in ALLOWED_EXTENSIONS.items():
        if lowered.endswith(extension):
            return file_type
    raise InvalidResumeFileError("Only PDF (.pdf) and Word (.docx) files are accepted.")


def _looks_like_pdf(data: bytes) -> bool:
    # PDF files start with "%PDF-" (the standard allows it within the first
    # 1024 bytes) and end with an "%%EOF" marker, possibly followed by a little
    # trailing whitespace or padding.
    return b"%PDF-" in data[:1024] and b"%%EOF" in data[-2048:]


def _looks_like_docx(data: bytes) -> bool:
    if not data.startswith(b"PK\x03\x04"):  # ZIP signature
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > DOCX_MAX_ENTRIES:
                return False
            if sum(entry.file_size for entry in entries) > DOCX_MAX_UNCOMPRESSED_BYTES:
                return False
            names = {entry.filename for entry in entries}
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                return False
            info = archive.getinfo("[Content_Types].xml")
            if info.file_size > DOCX_CONTENT_TYPES_MAX_BYTES:
                return False
            with archive.open(info) as handle:
                content_types = handle.read(DOCX_CONTENT_TYPES_MAX_BYTES + 1)
            return DOCX_MAIN_CONTENT_TYPE in content_types
    except (zipfile.BadZipFile, zipfile.LargeZipFile, KeyError, OSError, RuntimeError, ValueError):
        # Corrupt, encrypted or otherwise unreadable archives are simply rejected.
        return False


def validate_resume_file(filename: str, data: bytes) -> FileType:
    """Return the file type if the name AND the content agree; otherwise raise."""
    claimed = file_type_from_name(filename)
    if claimed is FileType.PDF and not _looks_like_pdf(data):
        raise InvalidResumeFileError("This file is not a valid PDF document.")
    if claimed is FileType.DOCX and data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        # Office "compound file": a password-protected DOCX or an old .doc renamed.
        raise InvalidResumeFileError(
            "This Word file is password-protected or in the old .doc format. Remove the "
            "password, or save it as .docx, and upload it again."
        )
    if claimed is FileType.DOCX and not _looks_like_docx(data):
        raise InvalidResumeFileError("This file is not a valid Word (.docx) document.")
    return claimed
