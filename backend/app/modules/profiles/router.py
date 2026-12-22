"""Profile review endpoints. Every route requires login and checks resume ownership."""

import uuid

from fastapi import APIRouter, HTTPException, Response, status

from app.core.database import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.profiles import service
from app.modules.profiles.schemas import ConfirmRequest, ProfileOut, ProfileUpdate, RevisionSummary
from app.modules.resumes.service import ResumeNotFoundError

router = APIRouter(prefix="/resumes/{resume_id}/profile", tags=["profile review"])


def _http_error(error: Exception) -> HTTPException:
    if isinstance(error, ResumeNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found.")
    if isinstance(error, service.RevisionNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, "Profile revision not found.")
    if isinstance(error, service.ProfileNotReadyError):
        return HTTPException(
            status.HTTP_409_CONFLICT,
            f"This resume's profile isn't available (resume status: {error.status}).",
        )
    if isinstance(error, service.RevisionConflictError):
        return HTTPException(
            status.HTTP_409_CONFLICT,
            f"The profile has changed since you opened it (latest revision is {error.latest}). "
            "Reload it and apply your edits again.",
        )
    if isinstance(error, service.InvalidProfileEditError):
        return HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            [{"loc": error.loc, "msg": error.message, "type": "value_error"}],
        )
    raise error


_HANDLED = (ResumeNotFoundError, service.RevisionNotFoundError, service.ProfileNotReadyError,
            service.RevisionConflictError, service.InvalidProfileEditError)


@router.get("", response_model=ProfileOut)
def get_profile(resume_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    """The latest revision of this resume's structured profile."""
    try:
        return service.get_profile(db, current_user, resume_id)
    except _HANDLED as error:
        raise _http_error(error)


@router.put("", response_model=ProfileOut, responses={200: {"description": "No changes"}, 201: {"description": "New revision saved"}})
def save_profile(resume_id: uuid.UUID, update: ProfileUpdate, current_user: CurrentUser,
                 db: DbSession, response: Response):
    """Save the whole edited profile as a new revision (send every section, as edited)."""
    try:
        profile, created = service.save_profile(db, current_user, resume_id, update)
    except _HANDLED as error:
        raise _http_error(error)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return profile


@router.post("/confirm", response_model=ProfileOut)
def confirm_profile(resume_id: uuid.UUID, body: ConfirmRequest, current_user: CurrentUser, db: DbSession):
    """Confirm that the latest revision is accurate. Records the time; changes no content."""
    try:
        return service.confirm_profile(db, current_user, resume_id, body.revision_number)
    except _HANDLED as error:
        raise _http_error(error)


@router.get("/revisions", response_model=list[RevisionSummary])
def list_revisions(resume_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    try:
        return service.list_revisions(db, current_user, resume_id)
    except _HANDLED as error:
        raise _http_error(error)


@router.get("/revisions/{revision_number}", response_model=ProfileOut)
def get_revision(resume_id: uuid.UUID, revision_number: int, current_user: CurrentUser, db: DbSession):
    try:
        return service.get_profile(db, current_user, resume_id, revision_number)
    except _HANDLED as error:
        raise _http_error(error)
