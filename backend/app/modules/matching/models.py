"""Matching runs and their ranked results (PRD FR-MAT-10, FR-HIS-01..03).

A run records exactly what was matched (the resume, the Profile Revision, the
file's hash, the revision's confirmation state) and how (model, text and
algorithm versions), so a result can always be traced and explained later.

History is immutable (FR-HIS-03), enforced by database triggers created in the
migration: results can never be updated, and a run can no longer change once
it is completed or failed. Re-matching always creates a new run.
"""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class MatchRunStatus(StrEnum):
    PENDING = "pending"        # created, not started
    PROCESSING = "processing"  # computing scores
    COMPLETED = "completed"    # results saved; only now are they visible
    FAILED = "failed"          # nothing saved; failure_message says why



class MatchRun(Base):
    __tablename__ = "match_runs"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'processing', 'completed', 'failed')", name="status"),
        CheckConstraint("job_count >= 0 AND result_count >= 0", name="counts"),
        CheckConstraint("status <> 'completed' OR completed_at IS NOT NULL", name="completed_has_time"),
        Index("ix_match_runs_user_created", "user_id", "created_at"),  # history, newest first
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Deleting the account or the resume deletes its runs (personal data, NFR-RET-02; OD-08 open).
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    resume_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    profile_revision_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profile_revisions.id", ondelete="CASCADE"), index=True
    )
    # Snapshots taken when the run was created (FR-MAT-10).
    resume_sha256: Mapped[str] = mapped_column(String(64))
    profile_confirmed: Mapped[bool] = mapped_column(Boolean)

    status: Mapped[str] = mapped_column(String(20), default=MatchRunStatus.PENDING,
                                        server_default=MatchRunStatus.PENDING.value)
    failure_message: Mapped[str | None] = mapped_column(String(500))  # safe to show the user

    # How the scores were made.
    embedding_model_name: Mapped[str] = mapped_column(String(200))
    embedding_model_version: Mapped[str] = mapped_column(String(100))
    resume_text_version: Mapped[str] = mapped_column(String(50))
    job_text_version: Mapped[str] = mapped_column(String(50))
    skills_algorithm_version: Mapped[str] = mapped_column(String(100))
    ranking_algorithm_version: Mapped[str] = mapped_column(String(100))

    job_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")     # active jobs considered
    result_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")  # results saved

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # completed or failed

    results: Mapped[list["MatchResult"]] = relationship(
        back_populates="run", order_by="MatchResult.rank", passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"<MatchRun id={self.id} status={self.status}>"


class MatchResult(Base):
    __tablename__ = "match_results"
    __table_args__ = (
        UniqueConstraint("match_run_id", "job_id", name="run_job"),  # a job appears once per run
        UniqueConstraint("match_run_id", "rank", name="run_rank"),
        CheckConstraint("rank >= 1", name="rank_positive"),
        CheckConstraint("semantic_score BETWEEN 0 AND 100 AND hybrid_score BETWEEN 0 AND 100",
                        name="scores_in_range"),
        CheckConstraint("semantic_cosine BETWEEN -1 AND 1", name="cosine_in_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    match_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("match_runs.id", ondelete="CASCADE"))
    # RESTRICT: a job referenced by history is never hard-deleted, only made inactive (FR-CAT-06).
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="RESTRICT"), index=True)
    rank: Mapped[int] = mapped_column(Integer)

    # Scores on a 0-100 scale; coverages/skill score are NULL when the job lists no such skills.
    semantic_cosine: Mapped[float] = mapped_column(Float)
    semantic_score: Mapped[float] = mapped_column(Float)
    required_coverage: Mapped[float | None] = mapped_column(Float)
    preferred_coverage: Mapped[float | None] = mapped_column(Float)
    skill_score: Mapped[float | None] = mapped_column(Float)
    hybrid_score: Mapped[float] = mapped_column(Float)

    # {"matched_required": [...], "missing_required": [...], "matched_preferred": [...],
    #  "missing_preferred": [...], "unconfirmed_inferred": [...]} as produced by skill matching.
    skills: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # How the score was combined (weights applied, skill component available, meaning).
    explanation: Mapped[dict[str, Any]] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    run: Mapped[MatchRun] = relationship(back_populates="results")

    def __repr__(self) -> str:
        return f"<MatchResult run={self.match_run_id} rank={self.rank}>"
