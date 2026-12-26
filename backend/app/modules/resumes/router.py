"""Resume endpoints. Every route requires login and only touches the caller's resumes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, Response, UploadFile, status

from app.core.config import get_settings
from app.core.database import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.resumes import processing, service
from app.modules.resumes.parsing.schemas import ParsedResume
from app.modules.resumes.schemas import ParsedResumeOut, ResumeOut, RevisionInfo
from app.modules.resumes.validation import InvalidResumeFileError

router = APIRouter(prefix="/resumes", tags=["resumes"])

_READ_CHUNK_BYTES = 1024 * 1024
_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")


def _read_limited(upload: UploadFile, max_bytes: int) -> bytes:
    """Read the upload, stopping as soon as it passes the size limit."""
    chunks, total = [], 0
    while chunk := upload.file.read(_READ_CHUNK_BYTES):
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"The file is larger than the {get_settings().resume_max_size_mb} MB limit.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def upload_resume(
    file: Annotated[UploadFile, File(description="A PDF or DOCX resume")],
    current_user: CurrentUser,
    db: DbSession,
    background_tasks: BackgroundTasks,
):
    """Store the file and return at once; text extraction runs right after, in the background."""
    data = _read_limited(file, get_settings().resume_max_size_bytes)
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The file is empty.")
    try:
        resume = service.create_resume(db, current_user, file.filename or "", data)
    except InvalidResumeFileError as error:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(error))
    except service.ResumeLimitReachedError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    background_tasks.add_task(processing.process_resume, resume.id)
    return resume


def _with_profile_status(db, resumes) -> list[ResumeOut]:
    statuses = service.profile_statuses(db, [r.id for r in resumes])
    return [
        ResumeOut.model_validate(r).model_copy(update={"profile_status": statuses.get(r.id)})
        for r in resumes
    ]


@router.get("", response_model=list[ResumeOut])
def list_resumes(current_user: CurrentUser, db: DbSession):
    return _with_profile_status(db, service.list_resumes(db, current_user))


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    try:
        return _with_profile_status(db, [service.get_resume(db, current_user, resume_id)])[0]
    except service.ResumeNotFoundError:
        raise _NOT_FOUND


@router.get("/{resume_id}/parsed", response_model=ParsedResumeOut)
def get_parsed_resume(
    resume_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
    include_text: Annotated[bool, Query(description="Also return the full extracted text")] = False,
):
    """Structured data extracted from the resume. Poll this while status is uploaded/processing."""
    try:
        resume = service.get_resume(db, current_user, resume_id)
    except service.ResumeNotFoundError:
        raise _NOT_FOUND
    revision = service.get_first_revision(db, resume)
    return ParsedResumeOut(
        resume_id=resume.id,
        status=resume.status,
        failure_code=resume.failure_code,
        failure_message=resume.failure_message,
        revision=RevisionInfo.model_validate(revision) if revision else None,
        parsed=ParsedResume.model_validate(revision.data) if revision else None,
        extracted_text=resume.extracted_text if include_text and revision else None,
    )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    try:
        service.delete_resume(db, current_user, resume_id)
    except service.ResumeNotFoundError:
        raise _NOT_FOUND
    return Response(status_code=status.HTTP_204_NO_CONTENT)
