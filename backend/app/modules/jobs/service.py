"""Job catalogue business logic: browsing, keyword search, details and upserts."""

import math
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.modules.jobs.models import Job, JobSkill, JobStatus, SkillImportance
from app.modules.jobs.schemas import JobDetail, JobFilters, JobIn, JobPage, JobSummary, Pagination
from app.modules.resumes.parsing.skill_catalog import canonical_skill, skill_key

MAX_KEYWORDS = 10


class JobNotFoundError(Exception):
    """No such job, or it isn't visible (inactive, or sample data in production)."""


def _visible() -> list:
    conditions = [Job.status == JobStatus.ACTIVE.value]  # inactive jobs are never shown
    if get_settings().app_env == "production":
        conditions.append(Job.is_sample.is_(False))  # PRD FR-ING-12
    return conditions


def _like(text: str) -> str:
    """Escape LIKE wildcards so "%" or "_" typed by a user match literally."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _apply_filters(query: Select, filters: JobFilters) -> Select:
    if filters.location:
        query = query.where(Job.location.ilike(_like(filters.location), escape="\\"))
    if filters.remote is not None:
        query = query.where(Job.is_remote.is_(filters.remote))
    if filters.experience_level:
        query = query.where(Job.experience_level == filters.experience_level.value)
    if filters.employment_type:
        query = query.where(Job.employment_type == filters.employment_type.value)
    if filters.category:
        query = query.where(Job.category == filters.category.value)
    if filters.company:
        query = query.where(Job.company_name.ilike(_like(filters.company), escape="\\"))
    return query


def _apply_keywords(query: Select, keywords: str) -> Select:
    """Every word must appear in the title, company or description (any letter case)."""
    for word in keywords.split()[:MAX_KEYWORDS]:
        pattern = _like(word)
        query = query.where(or_(
            Job.title.ilike(pattern, escape="\\"),
            Job.company_name.ilike(pattern, escape="\\"),
            Job.description.ilike(pattern, escape="\\"),
        ))
    return query


def to_summary(job: Job) -> JobSummary:
    return JobSummary(
        id=job.id,
        title=job.title,
        company_name=job.company_name,
        location=job.location,
        is_remote=job.is_remote,
        category=job.category,
        employment_type=job.employment_type,
        experience_level=job.experience_level,
        is_sample=job.is_sample,
        posted_at=job.posted_at,
        required_skills=[s.name for s in job.skills if s.importance == SkillImportance.REQUIRED],
        preferred_skills=[s.name for s in job.skills if s.importance == SkillImportance.PREFERRED],
    )


def to_detail(job: Job) -> JobDetail:
    summary = to_summary(job)
    return JobDetail(
        **summary.model_dump(),
        description=job.description,
        application_url=job.application_url,
        source_name=job.source_name,
        skills=job.skills,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def list_jobs(db: Session, filters: JobFilters, pagination: Pagination,
              keywords: str | None = None) -> JobPage:
    query = _apply_filters(select(Job).where(*_visible()), filters)
    if keywords:
        query = _apply_keywords(query, keywords)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.options(selectinload(Job.skills))
        .order_by(Job.posted_at.desc().nulls_last(), Job.created_at.desc(), Job.id)
        .offset((pagination.page - 1) * pagination.page_size)
        .limit(pagination.page_size)
    ).all()
    return JobPage(
        items=[to_summary(job) for job in rows],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        pages=math.ceil(total / pagination.page_size) if total else 0,
    )


def active_jobs(db: Session) -> list[Job]:
    """Every job candidates may see (active; sample data hidden in production), with skills.

    Ordered by id so callers get the same order every time.
    """
    return list(db.scalars(select(Job).where(*_visible()).options(selectinload(Job.skills)).order_by(Job.id)))


def get_job(db: Session, job_id: uuid.UUID) -> Job:
    job = db.scalar(
        select(Job).where(Job.id == job_id, *_visible()).options(selectinload(Job.skills))
    )
    if job is None:
        raise JobNotFoundError
    return job


def upsert_job(db: Session, data: JobIn, source_name: str, is_sample: bool) -> tuple[Job, bool]:
    """Insert a listing, or update the existing one with the same (source, external_id).

    The job keeps its id when updated (PRD FR-CAT-02). Skills are replaced.
    Does not commit: the caller decides when to commit.
    """
    job = db.scalar(select(Job).where(Job.source_name == source_name, Job.external_id == data.external_id)
                    .options(selectinload(Job.skills)))
    created = job is None
    if created:
        job = Job(source_name=source_name, external_id=data.external_id)
        db.add(job)

    job.title = data.title
    job.company_name = data.company_name
    job.description = data.description
    job.location = data.location
    job.is_remote = data.is_remote
    job.category = data.category.value
    job.employment_type = data.employment_type.value
    job.experience_level = data.experience_level.value
    job.application_url = data.application_url
    job.is_sample = is_sample
    job.status = JobStatus.ACTIVE.value
    job.posted_at = datetime.now(UTC) - timedelta(days=data.posted_days_ago)

    skills, seen = [], set()
    for position, skill in enumerate(data.skills):
        key = skill_key(skill.name)
        if key in seen:
            continue  # listed twice: keep the first (required wins if listed first)
        seen.add(key)
        skills.append(JobSkill(name=canonical_skill(skill.name), normalized_name=key,
                               importance=skill.importance.value, position=position))
    job.skills.clear()
    db.flush()  # remove old skill rows before inserting new ones (unique per job)
    job.skills.extend(skills)
    return job, created
