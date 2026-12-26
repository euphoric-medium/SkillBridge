"""Matching orchestration: create a run, compute and save its ranked results, read history.

The work is split in two so a durable background worker can take over later:

    create_run(...)   checks the request and saves a run as "pending"
    execute_run(...)  pending -> processing -> completed | failed

For the MVP the API calls both, one after the other, inside the request: the
caller waits for the result. This is synchronous, and says so; PRD NFR-PERF-01
asks for matching outside the request cycle, which a worker will provide.

All scoring is done by the existing AI services (embeddings, similarity,
skill matching, hybrid ranking); nothing is re-implemented here.
"""

import logging
import math
import time
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.ai.embeddings.base import EmbeddingModelUnavailableError
from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.service import EmbeddingService, get_embedding_service
from app.modules.ai.embeddings.text import JOB_TEXT_VERSION, RESUME_TEXT_VERSION, resume_text
from app.modules.ai.explanations.service import MatchExplanation, explain
from app.modules.ai.match_quality.service import MatchQuality, job_tier, run_quality
from app.modules.ai.ranking.service import HYBRID_ALGORITHM_VERSION, RankedJob, rank_jobs, score_job
from app.modules.ai.skill_matching.service import SKILLS_ALGORITHM_VERSION
from app.modules.jobs import service as job_service
from app.modules.jobs.models import Job
from app.modules.jobs.schemas import Pagination
from app.modules.matching.models import MatchResult, MatchRun, MatchRunStatus
from app.modules.matching.schemas import (
    MatchJob,
    MatchResultOut,
    MatchResultPage,
    MatchRunDetail,
    MatchRunPage,
    MatchRunSummary,
)
from app.modules.profiles import service as profile_service
from app.modules.resumes.models import ProfileRevision, Resume
from app.modules.resumes.service import ResumeNotFoundError
from app.modules.users.models import User

logger = logging.getLogger(__name__)

EMBED_BATCH = 500  # jobs embedded per model call
MODEL_UNAVAILABLE_MESSAGE = "The matching model isn't available right now. Please try again later."
UNEXPECTED_FAILURE_MESSAGE = "Matching failed because of an unexpected error. Please try again."


class ProfileNotConfirmedError(Exception):
    """The latest Profile Revision is not confirmed; matching needs a confirmed profile."""

    def __init__(self, revision_number: int):
        self.revision_number = revision_number


class EmptyProfileError(Exception):
    """The profile has nothing to match on (no skills, experience, projects or education)."""


class MatchRunNotFoundError(Exception):
    """No such run FOR THIS USER (also used when it belongs to someone else)."""


class MatchRunFailedError(Exception):
    def __init__(self, run_id: uuid.UUID, message: str, model_unavailable: bool):
        self.run_id = run_id
        self.message = message  # safe to show the user
        self.model_unavailable = model_unavailable


def _now() -> datetime:
    return datetime.now(UTC)


# ---------- creating and executing a run ----------

def create_run(db: Session, owner: User, resume_id: uuid.UUID) -> MatchRun:
    """Check the request and save a pending run. Commits."""
    resume, revision = profile_service.latest_revision(db, owner, resume_id)  # ownership + readiness
    if revision.confirmed_at is None:
        raise ProfileNotConfirmedError(revision.revision_number)
    if not resume_text(profile_service.profile_of(revision)).strip():
        raise EmptyProfileError

    config = EmbeddingModelConfig.from_settings()
    run = MatchRun(
        user_id=owner.id,
        resume_id=resume.id,
        profile_revision_id=revision.id,
        resume_sha256=resume.sha256,
        profile_confirmed=True,
        status=MatchRunStatus.PENDING.value,
        embedding_model_name=config.model_name,
        embedding_model_version=config.model_version,
        resume_text_version=RESUME_TEXT_VERSION,
        job_text_version=JOB_TEXT_VERSION,
        skills_algorithm_version=SKILLS_ALGORITHM_VERSION,
        ranking_algorithm_version=HYBRID_ALGORITHM_VERSION,
        created_at=_now(),  # set here, not by now(): distinct and ordered even within one transaction
    )
    db.add(run)
    db.commit()
    return run


def _rank(db: Session, run: MatchRun, embeddings: EmbeddingService) -> list[tuple[RankedJob, MatchExplanation]]:
    if embeddings.model_version != run.embedding_model_version:
        raise RuntimeError("The embedding model changed after the run was created")
    profile = profile_service.profile_of(db.get(ProfileRevision, run.profile_revision_id))
    jobs = job_service.active_jobs(db)
    run.job_count = len(jobs)
    if not jobs:
        return []
    resume_embedding = embeddings.embed_resume(profile)
    job_embeddings = []
    for start in range(0, len(jobs), EMBED_BATCH):
        job_embeddings.extend(embeddings.embed_jobs(jobs[start:start + EMBED_BATCH]))
    ranked = rank_jobs(score_job(job.id, resume_embedding, embedding, profile, job)
                       for job, embedding in zip(jobs, job_embeddings, strict=True))
    # Explanations come from the same profile revision and job rows used for scoring.
    explanations = explain(ranked, profile, {str(job.id): job for job in jobs})
    return [(item, explanations[item.job_id]) for item in ranked]


def _round(score: float | None) -> float | None:
    return None if score is None else round(score, 2)


def _result_row(run: MatchRun, ranked: RankedJob, explanation: MatchExplanation) -> MatchResult:
    data = ranked.model_dump(mode="json")
    return MatchResult(
        match_run_id=run.id,
        job_id=uuid.UUID(ranked.job_id),
        rank=ranked.rank,
        semantic_cosine=ranked.semantic_cosine,  # full precision
        # 0-100 scores are stored to 2 decimals (removes float noise such as 89.99999999999999).
        # Ranking was already decided on the unrounded values.
        semantic_score=_round(ranked.semantic_score),
        required_coverage=_round(ranked.required_coverage),
        preferred_coverage=_round(ranked.preferred_coverage),
        skill_score=_round(ranked.skill_score),
        hybrid_score=_round(ranked.hybrid_score),
        skills={key: data[key] for key in ("matched_required", "missing_required", "matched_preferred",
                                           "missing_preferred", "unconfirmed_inferred")},
        explanation=explanation.model_dump(mode="json"),
    )


def execute_run(db: Session, run_id: uuid.UUID, embeddings: EmbeddingService | None = None) -> MatchRun:
    """Compute and save a pending run's results. Commits.

    Results and the "completed" status are saved in one transaction, so a run
    is either completed with all its results or failed with none.
    Raises MatchRunFailedError after recording the failure, or ResumeNotFoundError
    when the resume (and with it the run) was deleted while the run was executing.
    """
    run = db.get(MatchRun, run_id)
    if run is None or run.status != MatchRunStatus.PENDING.value:
        raise ValueError(f"Run {run_id} is not pending")
    run.status = MatchRunStatus.PROCESSING.value
    run.started_at = _now()
    db.commit()

    started = time.perf_counter()
    try:
        ranked = _rank(db, run, embeddings or get_embedding_service())
        db.add_all(_result_row(run, item, explanation) for item, explanation in ranked)
        db.flush()  # results first: the database only accepts them while the run is "processing"
        run.result_count = len(ranked)
        run.status = MatchRunStatus.COMPLETED.value
        run.completed_at = _now()
        db.commit()
    except Exception as error:
        db.rollback()  # no partial results
        # Ask the database, not the session's cache: the run may be gone because its resume
        # was deleted (e.g. from another tab) while it ran, and the deletion took the run
        # with it. There is then no failure left to record.
        if db.scalar(select(MatchRun.id).where(MatchRun.id == run_id)) is None:
            logger.info("Matching run %s stopped: its resume was deleted meanwhile", run_id)
            raise ResumeNotFoundError from error
        run = db.get(MatchRun, run_id)
        model_unavailable = isinstance(error, EmbeddingModelUnavailableError)
        message = MODEL_UNAVAILABLE_MESSAGE if model_unavailable else UNEXPECTED_FAILURE_MESSAGE
        run.status = MatchRunStatus.FAILED.value
        run.failure_message = message
        run.completed_at = _now()
        try:
            db.commit()
        except Exception:  # e.g. the database went away: report the original failure anyway
            db.rollback()
            logger.exception("Could not record the failure of matching run %s; it stays 'processing'", run_id)
        # Ids and error type only: no resume content in logs.
        logger.error("Matching run %s failed after %.2fs (%s)", run_id, time.perf_counter() - started,
                     type(error).__name__, exc_info=not model_unavailable)
        raise MatchRunFailedError(run_id, message, model_unavailable) from error

    logger.info("Matching run %s completed: %d jobs ranked in %.2fs", run.id, run.result_count,
                time.perf_counter() - started)  # PRD NFR-PERF-04: run duration is measured
    return run


# ---------- reading ----------

def _summary_query():
    return (select(MatchRun, Resume.original_filename, ProfileRevision.revision_number)
            .join(Resume, Resume.id == MatchRun.resume_id)
            .join(ProfileRevision, ProfileRevision.id == MatchRun.profile_revision_id))


def _utc(moment: datetime | None) -> datetime | None:
    return moment.astimezone(UTC) if moment else None  # API times are always UTC


def _summary(run: MatchRun, filename: str, revision_number: int) -> MatchRunSummary:
    return MatchRunSummary(
        id=run.id, resume_id=run.resume_id, resume_filename=filename,
        profile_revision_number=revision_number, profile_confirmed=run.profile_confirmed,
        resume_file_hash_prefix=run.resume_sha256[:12], status=run.status,
        failure_message=run.failure_message, embedding_model_name=run.embedding_model_name,
        embedding_model_version=run.embedding_model_version,
        skills_algorithm_version=run.skills_algorithm_version,
        ranking_algorithm_version=run.ranking_algorithm_version, job_count=run.job_count,
        result_count=run.result_count, created_at=_utc(run.created_at), started_at=_utc(run.started_at),
        completed_at=_utc(run.completed_at),
    )


def _pages(total: int, page_size: int) -> int:
    return math.ceil(total / page_size) if total else 0


def list_runs(db: Session, owner: User, pagination: Pagination) -> MatchRunPage:
    """The caller's runs, newest first."""
    total = db.scalar(select(func.count()).select_from(MatchRun).where(MatchRun.user_id == owner.id))
    rows = db.execute(
        _summary_query().where(MatchRun.user_id == owner.id)
        .order_by(MatchRun.created_at.desc(), MatchRun.id)
        .offset((pagination.page - 1) * pagination.page_size).limit(pagination.page_size)
    ).all()
    return MatchRunPage(items=[_summary(*row) for row in rows], total=total, page=pagination.page,
                        page_size=pagination.page_size, pages=_pages(total, pagination.page_size))


def get_run(db: Session, owner: User, run_id: uuid.UUID, pagination: Pagination) -> MatchRunDetail:
    # Ownership is part of the query: another user's run looks exactly like a missing one.
    row = db.execute(_summary_query().where(MatchRun.id == run_id, MatchRun.user_id == owner.id)).first()
    if row is None:
        raise MatchRunNotFoundError
    run = row[0]
    total, items, quality = 0, [], None
    if run.status == MatchRunStatus.COMPLETED.value:  # results are only visible once completed
        total = run.result_count
        quality = _quality(db, run.id)
        results = db.execute(
            select(MatchResult, Job).join(Job, Job.id == MatchResult.job_id)
            .where(MatchResult.match_run_id == run.id).order_by(MatchResult.rank)
            .offset((pagination.page - 1) * pagination.page_size).limit(pagination.page_size)
        ).all()
        items = [_result_out(result, job) for result, job in results]
    return MatchRunDetail(
        **_summary(*row).model_dump(),
        results=MatchResultPage(items=items, total=total, page=pagination.page,
                                page_size=pagination.page_size, pages=_pages(total, pagination.page_size)),
        match_quality=quality,
    )


def _quality(db: Session, run_id: uuid.UUID) -> MatchQuality | None:
    """The run's match quality, from the scores stored for ALL its results (not one page)."""
    rows = db.execute(select(MatchResult.required_coverage, MatchResult.semantic_score, MatchResult.skills)
                      .where(MatchResult.match_run_id == run_id)).all()
    return run_quality((job_tier(coverage, semantic) for coverage, semantic, _ in rows),
                       has_unconfirmed_suggestions=any(skills.get("unconfirmed_inferred") for _, _, skills in rows))


def _result_out(result: MatchResult, job: Job) -> MatchResultOut:
    return MatchResultOut(
        rank=result.rank,
        job=MatchJob(id=job.id, title=job.title, company_name=job.company_name, location=job.location,
                     is_remote=job.is_remote, category=job.category, employment_type=job.employment_type,
                     experience_level=job.experience_level, is_sample=job.is_sample, status=job.status),
        hybrid_score=result.hybrid_score,
        semantic_score=result.semantic_score,
        semantic_cosine=result.semantic_cosine,
        required_coverage=result.required_coverage,
        preferred_coverage=result.preferred_coverage,
        skill_score=result.skill_score,
        explanation=result.explanation,
        match_tier=job_tier(result.required_coverage, result.semantic_score),
        **result.skills,
    )

