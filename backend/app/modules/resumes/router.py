"""Resume endpoints. Every route requires login and only touches the caller's resumes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Response, UploadFile, status

from app.core.config import get_settings
from app.core.database import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.resumes import service
from app.modules.resumes.schemas import ResumeOut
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
):
    data = _read_limited(file, get_settings().resume_max_size_bytes)
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The file is empty.")
    try:
        return service.create_resume(db, current_user, file.filename or "", data)
    except InvalidResumeFileError as error:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(error))


@router.get("", response_model=list[ResumeOut])
def list_resumes(current_user: CurrentUser, db: DbSession):
    return service.list_resumes(db, current_user)


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    try:
        return service.get_resume(db, current_user, resume_id)
    except service.ResumeNotFoundError:
        raise _NOT_FOUND


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    try:
        service.delete_resume(db, current_user, resume_id)
    except service.ResumeNotFoundError:
        raise _NOT_FOUND
    return Response(status_code=status.HTTP_204_NO_CONTENT)
