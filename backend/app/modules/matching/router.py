"""Matching endpoints. Login required; every run is visible only to its owner.

POST runs the matching synchronously: the response arrives when the run has
completed or failed (see matching/service.py).
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.core.database import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.jobs.schemas import Pagination
from app.modules.matching import service
from app.modules.matching.schemas import MatchRequest, MatchRunDetail, MatchRunPage
from app.modules.profiles.service import ProfileNotReadyError
from app.modules.resumes.service import ResumeNotFoundError

router = APIRouter(prefix="/matches", tags=["matching"])


@router.post("", response_model=MatchRunDetail, status_code=status.HTTP_201_CREATED)
def create_match(body: MatchRequest, current_user: CurrentUser, db: DbSession):
    """Rank every active job against the resume's confirmed profile and save the run."""
    try:
        run = service.create_run(db, current_user, body.resume_id)
        service.execute_run(db, run.id)
    except ResumeNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found.")
    except ProfileNotReadyError as error:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"This resume's profile isn't available (resume status: {error.status}).")
    except service.ProfileNotConfirmedError as error:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Confirm your profile (revision {error.revision_number}) before generating matches.")
    except service.EmptyProfileError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            "Your profile has no skills, experience, projects or education to match on.")
    except service.MatchRunFailedError as error:
        code = status.HTTP_503_SERVICE_UNAVAILABLE if error.model_unavailable else status.HTTP_500_INTERNAL_SERVER_ERROR
        raise HTTPException(code, {"message": error.message, "match_run_id": str(error.run_id),
                                   "status": "failed"})
    return service.get_run(db, current_user, run.id, Pagination())


@router.get("", response_model=MatchRunPage)
def list_matches(current_user: CurrentUser, db: DbSession, pagination: Annotated[Pagination, Query()]):
    """The caller's matching runs, newest first."""
    return service.list_runs(db, current_user, pagination)


@router.get("/{match_run_id}", response_model=MatchRunDetail)
def get_match(match_run_id: uuid.UUID, current_user: CurrentUser, db: DbSession,
              pagination: Annotated[Pagination, Query()]):
    """One run with its ranked results (paginated; results appear only once completed)."""
    try:
        return service.get_run(db, current_user, match_run_id, pagination)
    except service.MatchRunNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Matching run not found.")
