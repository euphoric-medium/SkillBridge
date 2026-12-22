"""The Resume table: one row per uploaded Original Resume File.

The file itself lives on disk (see storage.py); this row holds its metadata.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ResumeStatus(StrEnum):
    """Processing states from the PRD (FR-EXT-03). Only UPLOADED is used so far."""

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

    # Server-generated file name inside the storage folder, e.g. "3f2a...9c.pdf".
    # Never sent to clients.
    storage_key: Mapped[str] = mapped_column(String(64), unique=True)

    file_type: Mapped[str] = mapped_column(String(10))
    file_size: Mapped[int] = mapped_column(Integer)  # bytes

    # SHA-256 of the uploaded bytes (PRD FR-RES-08): proves the original file
    # is never changed later.
    sha256: Mapped[str] = mapped_column(String(64))

    status: Mapped[str] = mapped_column(
        String(20), default=ResumeStatus.UPLOADED, server_default=ResumeStatus.UPLOADED.value
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:  # no file name in logs (personal data)
        return f"<Resume id={self.id} status={self.status}>"
