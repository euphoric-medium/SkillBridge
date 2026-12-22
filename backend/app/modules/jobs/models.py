"""Job catalogue tables: one row per listing, plus its required/preferred skills.

Allowed values (PRD D-05 categories; OD-17 resolved 2026-12-22) are enforced by
the database with CHECK constraints, and mirrored by the enums below.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class JobStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"  # closed/expired: never shown in browsing


class JobCategory(StrEnum):  # PRD D-05
    SOFTWARE_DEVELOPMENT = "software_development"
    BACKEND_DEVELOPMENT = "backend_development"
    FRONTEND_DEVELOPMENT = "frontend_development"
    DATA_ANALYTICS_ENGINEERING = "data_analytics_engineering"
    AI_ML = "ai_ml"
    CLOUD_DEVOPS = "cloud_devops"
    CYBERSECURITY = "cybersecurity"


class EmploymentType(StrEnum):  # OD-17
    INTERNSHIP = "internship"
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"


class ExperienceLevel(StrEnum):  # OD-17
    INTERNSHIP = "internship"
    FRESHER = "fresher"          # 0 years, new graduates
    ENTRY_LEVEL = "entry_level"  # 0-2 years


class SkillImportance(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"


def _values(enum) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint(f"status IN ({_values(JobStatus)})", name="status"),
        CheckConstraint(f"category IN ({_values(JobCategory)})", name="category"),
        CheckConstraint(f"employment_type IN ({_values(EmploymentType)})", name="employment_type"),
        CheckConstraint(f"experience_level IN ({_values(ExperienceLevel)})", name="experience_level"),
        CheckConstraint("location IS NOT NULL OR is_remote", name="location_or_remote"),
        # PRD FR-CAT-03: one row per listing per source.
        UniqueConstraint("source_name", "external_id", name="source_listing"),
        # The browse query: active listings, newest first.
        Index("ix_jobs_status_posted", "status", "posted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(200))
    company_name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(200))  # e.g. "Bengaluru, Karnataka"
    is_remote: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    category: Mapped[str] = mapped_column(String(40), index=True)
    employment_type: Mapped[str] = mapped_column(String(20), index=True)
    experience_level: Mapped[str] = mapped_column(String(20), index=True)
    application_url: Mapped[str | None] = mapped_column(String(500))
    source_name: Mapped[str | None] = mapped_column(String(100))
    external_id: Mapped[str | None] = mapped_column(String(200))  # the source's own id
    # Sample listings (PRD FR-ING-12) are hidden when APP_ENV=production.
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    status: Mapped[str] = mapped_column(
        String(20), default=JobStatus.ACTIVE, server_default=JobStatus.ACTIVE.value
    )
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    skills: Mapped[list["JobSkill"]] = relationship(
        back_populates="job", cascade="all, delete-orphan", order_by="JobSkill.position"
    )

    def __repr__(self) -> str:
        return f"<Job id={self.id} status={self.status}>"


class JobSkill(Base):
    __tablename__ = "job_skills"
    __table_args__ = (
        CheckConstraint(f"importance IN ({_values(SkillImportance)})", name="importance"),
        # A skill appears once per job (either required or preferred).
        UniqueConstraint("job_id", "normalized_name", name="job_skill"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))  # canonical display name, e.g. "React"
    # Lower-cased canonical name used for matching, e.g. "react" (same taxonomy as resumes).
    normalized_name: Mapped[str] = mapped_column(String(100), index=True)
    importance: Mapped[str] = mapped_column(String(10))
    position: Mapped[int] = mapped_column(default=0)  # display order within the job

    job: Mapped[Job] = relationship(back_populates="skills")
