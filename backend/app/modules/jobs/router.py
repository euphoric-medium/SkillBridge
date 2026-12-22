"""Job catalogue endpoints. Login required; only active listings are ever returned."""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.core.database import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.jobs import service
from app.modules.jobs.schemas import JobDetail, JobFilters, JobPage, Pagination

router = APIRouter(prefix="/jobs", tags=["jobs"])

Keywords = Annotated[str, Query(min_length=2, max_length=200, description="Words to find in title, company or description")]


@router.get("", response_model=JobPage)
def list_jobs(
    current_user: CurrentUser,
    db: DbSession,
    filters: Annotated[JobFilters, Query()],
    pagination: Annotated[Pagination, Query()],
):
    """Active jobs, newest first, with optional filters (combined with AND)."""
    return service.list_jobs(db, filters, pagination)


# Declared before /{job_id} so "search" is never read as a job id.
@router.get("/search", response_model=JobPage)
def search_jobs(
    q: Keywords,
    current_user: CurrentUser,
    db: DbSession,
    filters: Annotated[JobFilters, Query()],
    pagination: Annotated[Pagination, Query()],
):
    """Keyword search: every word must appear in the title, company or description."""
    return service.list_jobs(db, filters, pagination, keywords=q)


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: uuid.UUID, current_user: CurrentUser, db: DbSession):
    try:
        return service.to_detail(service.get_job(db, job_id))
    except service.JobNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
