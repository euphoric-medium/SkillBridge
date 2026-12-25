"""Runs text extraction and parsing for one resume, outside the upload request.

Called as a FastAPI background task right after a successful upload, so the
upload returns immediately (PRD FR-EXT-02) and no extra queue (Redis/Celery)
is needed. Status: uploaded -> processing -> extracted | failed.
"""

import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import _session_factory
from app.modules.resumes import storage
from app.modules.resumes.models import ProfileRevision, Resume, ResumeStatus
from app.modules.resumes.parsing.extractors import ExtractionFailure, FailureCode, extract_text
from app.modules.resumes.parsing.pipeline import parse_resume
from app.modules.resumes.parsing.schemas import PARSER_VERSION
from app.modules.resumes.parsing.text import clean_text
from app.modules.resumes.validation import InvalidResumeFileError, validate_resume_file

logger = logging.getLogger(__name__)

UNEXPECTED_FAILURE_MESSAGE = (
    "Something went wrong while reading this resume. Please try uploading it again."
)


@contextmanager
def session_scope() -> Iterator[Session]:
    """A database session of its own: the request's session is closed by now."""
    session = _session_factory()()
    try:
        yield session
    finally:
        session.close()


def _fail(db: Session, resume: Resume, code: str, message: str) -> None:
    try:
        resume.status = ResumeStatus.FAILED.value
        resume.failure_code = code
        resume.failure_message = message
        db.commit()
    except SQLAlchemyError:
        db.rollback()  # the resume was deleted meanwhile; nothing left to update
        logger.warning("Could not mark resume %s as failed", resume.id)


def process_resume(resume_id: uuid.UUID) -> None:
    """Extract and parse one resume. Never raises: problems end as status "failed"."""
    with session_scope() as db:
        resume = db.get(Resume, resume_id)
        if resume is None or resume.status != ResumeStatus.UPLOADED.value:
            return  # deleted meanwhile, or already handled
        resume.status = ResumeStatus.PROCESSING.value
        resume.failure_code = resume.failure_message = None
        db.commit()

        try:
            data = storage.read_file(db, resume.storage_key)
            # Check the file again before parsing (defence in depth).
            validate_resume_file(resume.original_filename, data)
            extracted = extract_text(resume.file_type, data)
            text = clean_text(extracted.text)
            parsed = parse_resume(text, warnings=extracted.warnings)
        except ExtractionFailure as failure:
            _fail(db, resume, failure.code, failure.message)
            return
        except InvalidResumeFileError:
            _fail(db, resume, FailureCode.CORRUPTED_FILE, "This file couldn't be read as a resume.")
            return
        except FileNotFoundError:
            db.rollback()
            if db.get(Resume, resume_id) is not None:  # file lost, row still there
                _fail(db, resume, FailureCode.PROCESSING_ERROR, UNEXPECTED_FAILURE_MESSAGE)
            return
        except Exception:
            # A bug or a malicious file the parsers didn't expect: only this
            # resume fails, the server keeps running. No resume text is logged.
            logger.exception("Unexpected error while parsing resume %s", resume_id)
            _fail(db, resume, FailureCode.PROCESSING_ERROR, UNEXPECTED_FAILURE_MESSAGE)
            return

        try:
            resume.extracted_text = text
            db.add(
                ProfileRevision(
                    resume_id=resume.id,
                    revision_number=1,
                    source="extraction",
                    method_version=PARSER_VERSION,
                    data=parsed.model_dump(mode="json"),
                )
            )
            resume.status = ResumeStatus.EXTRACTED.value
            db.commit()
        except SQLAlchemyError:
            # Most likely the resume was deleted while it was being parsed.
            db.rollback()
            logger.warning("Could not save parsing result for resume %s", resume_id)
