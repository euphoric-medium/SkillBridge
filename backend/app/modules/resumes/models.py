"""The Resume table: one row per uploaded Original Resume File.

The file itself lives in a folder or in the resume_files table (see storage.py);
this row holds its metadata.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ResumeStatus(StrEnum):
    """Processing states from the PRD (FR-EXT-03): uploaded -> processing -> extracted | failed."""

    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    FAILED = "failed"


class FileType(StrEnum):
    PDF = "pdf"
    DOCX = "docx"


class Resume(Base):
    __tablename__ = "resumes"
    __table_args__ = (
        # The database itself refuses values outside these lists.
        CheckConstraint(
            "status IN ('uploaded', 'processing', 'extracted', 'failed')", name="status"
        ),
        CheckConstraint("file_type IN ('pdf', 'docx')", name="file_type"),
        CheckConstraint("file_size > 0", name="file_size_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # Owner. Deleting a user deletes their resume rows too.
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    # The name the candidate's file had, cleaned up. Display only: never a path.
    original_filename: Mapped[str] = mapped_column(String(255))

    # Server-generated file name, e.g. "3f2a...9c.pdf": the file's name in the storage
    # folder, or its row in resume_files. Never sent to clients.
    storage_key: Mapped[str] = mapped_column(String(64), unique=True)

    file_type: Mapped[str] = mapped_column(String(10))
    file_size: Mapped[int] = mapped_column(Integer)  # bytes

    # SHA-256 of the uploaded bytes (PRD FR-RES-08): proves the original file
    # is never changed later.
    sha256: Mapped[str] = mapped_column(String(64))

    status: Mapped[str] = mapped_column(
        String(20), default=ResumeStatus.UPLOADED, server_default=ResumeStatus.UPLOADED.value
    )

    # Set only when status is "failed" (PRD FR-EXT-03): a machine-readable code
    # such as "unsupported_no_text" and a message that is safe to show the user.
    failure_code: Mapped[str | None] = mapped_column(String(50))
    failure_message: Mapped[str | None] = mapped_column(String(500))

    # Plain text read from the file. deferred=True: only loaded when asked for,
    # so listing resumes stays fast.
    extracted_text: Mapped[str | None] = mapped_column(Text, deferred=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:  # no file name in logs (personal data)
        return f"<Resume id={self.id} status={self.status}>"


class ResumeFile(Base):
    """The bytes of one resume file, when RESUME_STORAGE_BACKEND is "database".

    Kept out of the resumes table so listing resumes never reads file contents.
    Deleting the resume deletes this row too, in the same transaction.
    """

    __tablename__ = "resume_files"

    storage_key: Mapped[str] = mapped_column(
        String(64), ForeignKey("resumes.storage_key", ondelete="CASCADE"), primary_key=True
    )
    data: Mapped[bytes] = mapped_column(LargeBinary)

    # Never set by the app. It tells SQLAlchemy that the resume row has to be
    # written before its file row, when both are saved in one commit.
    resume: Mapped["Resume"] = relationship()

    def __repr__(self) -> str:  # never the contents
        return f"<ResumeFile {self.storage_key}>"


class ProfileRevision(Base):
    """A version of the structured profile extracted from one resume (PRD D-28, FR-EXT-07).

    Revision 1 is the parser's output. Each saved candidate edit adds revision
    2, 3, ... instead of overwriting, so the original extraction is always kept.
    """

    __tablename__ = "profile_revisions"
    __table_args__ = (UniqueConstraint("resume_id", "revision_number", name="resume_revision"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    resume_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"), index=True
    )
    revision_number: Mapped[int] = mapped_column(Integer)
    source: Mapped[str] = mapped_column(String(20))  # "extraction" now; "candidate" later
    method_version: Mapped[str] = mapped_column(String(50))  # e.g. "deterministic-1.0"
    # source "extraction": a ParsedResume (the parser's raw output).
    # source "candidate":  a StructuredProfile saved from profile review.
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Set once when the candidate confirms this revision (PRD FR-REV-07).
    # A database trigger makes every other column read-only after insert.
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
