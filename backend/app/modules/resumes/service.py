"""Resume business logic: upload, list, fetch and delete, always scoped to one owner."""

import hashlib
import logging
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.resumes import storage
from app.modules.resumes.models import ProfileRevision, Resume, ResumeStatus
from app.modules.resumes.validation import (
    InvalidResumeFileError,
    clean_filename,
    validate_resume_file,
)
from app.modules.users.models import User

logger = logging.getLogger(__name__)


# Each resume (up to 5 MB) is stored in the database on the free deployment, so one
# account must not be able to fill it. Ten covers a candidate keeping a few versions.
MAX_RESUMES_PER_USER = 10


class ResumeNotFoundError(Exception):
    """No such resume FOR THIS USER (also used when it belongs to someone else)."""


class ResumeLimitReachedError(Exception):
    """The user already has MAX_RESUMES_PER_USER resumes. The message is safe to show."""


def create_resume(db: Session, owner: User, filename: str, data: bytes) -> Resume:
    display_name = clean_filename(filename)
    if not display_name:
        raise InvalidResumeFileError("The file needs a name ending in .pdf or .docx.")
    file_type = validate_resume_file(display_name, data)
    count = db.scalar(select(func.count()).select_from(Resume).where(Resume.user_id == owner.id))
    if count >= MAX_RESUMES_PER_USER:
        raise ResumeLimitReachedError(
            f"You can keep up to {MAX_RESUMES_PER_USER} resumes. Delete one you no longer need, then upload again."
        )

    storage_key = storage.save_file(db, data, file_type)
    try:
        resume = Resume(
            user_id=owner.id,
            original_filename=display_name,
            storage_key=storage_key,
            file_type=file_type.value,
            file_size=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            status=ResumeStatus.UPLOADED.value,
        )
        db.add(resume)
        db.commit()
    except BaseException:
        # The database write failed: remove the file so no orphan is left behind.
        # (In the database backend the rollback has already undone it.)
        db.rollback()
        try:
            storage.delete_file(db, storage_key)
        except OSError:  # keep the original error; just record the leftover file
            logger.exception("Could not remove stored file %s after a failed upload", storage_key)
        raise
    db.refresh(resume)
    return resume


def list_resumes(db: Session, owner: User) -> list[Resume]:
    query = (
        select(Resume)
        .where(Resume.user_id == owner.id)
        .order_by(Resume.created_at.desc(), Resume.id)
    )
    return list(db.scalars(query))


def get_resume(db: Session, owner: User, resume_id: uuid.UUID) -> Resume:
    # Ownership is part of the query itself, so another user's resume is
    # indistinguishable from one that doesn't exist (PRD NFR-PRIV-02).
    resume = db.scalar(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == owner.id)
    )
    if resume is None:
        raise ResumeNotFoundError
    return resume


def delete_resume(db: Session, owner: User, resume_id: uuid.UUID) -> None:
    resume = get_resume(db, owner, resume_id)
    storage_key = resume.storage_key

    # Database first: once the row is gone, the file is unreachable through the
    # API even if removing it from disk fails below. A file kept in the database
    # goes in this same commit (ON DELETE CASCADE).
    db.delete(resume)
    db.commit()
    try:
        storage.delete_file(db, storage_key)
    except OSError:
        # The storage key is a random name, safe to log, so the leftover file can be found.
        logger.exception("Resume %s deleted, but its stored file %s could not be removed",
                         resume_id, storage_key)


def get_first_revision(db: Session, resume: Resume) -> ProfileRevision | None:
    """The parser's own output (revision 1), if parsing has finished."""
    return db.scalar(
        select(ProfileRevision).where(
            ProfileRevision.resume_id == resume.id, ProfileRevision.revision_number == 1
        )
    )


def profile_statuses(db: Session, resume_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
    """For each resume: is its LATEST profile revision confirmed? (PRD FR-RES-06)"""
    if not resume_ids:
        return {}
    latest = (
        select(ProfileRevision.resume_id, func.max(ProfileRevision.revision_number).label("number"))
        .where(ProfileRevision.resume_id.in_(resume_ids))
        .group_by(ProfileRevision.resume_id)
        .subquery()
    )
    rows = db.execute(
        select(ProfileRevision.resume_id, ProfileRevision.confirmed_at).join(
            latest,
            (ProfileRevision.resume_id == latest.c.resume_id)
            & (ProfileRevision.revision_number == latest.c.number),
        )
    )
    return {rid: ("confirmed" if confirmed else "unconfirmed") for rid, confirmed in rows}
