"""API shapes for the job catalogue."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.jobs.models import (
    EmploymentType,
    ExperienceLevel,
    JobCategory,
    SkillImportance,
)


class JobSkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    normalized_name: str
    importance: SkillImportance


class JobSummary(BaseModel):
    """One row in a list or search result."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    company_name: str
    location: str | None
    is_remote: bool
    category: JobCategory
    employment_type: EmploymentType
    experience_level: ExperienceLevel
    is_sample: bool
    posted_at: datetime | None
    required_skills: list[str]
    preferred_skills: list[str]


class JobDetail(JobSummary):
    description: str
    application_url: str | None
    source_name: str | None  # attribution (PRD FR-BRW-10)
    skills: list[JobSkillOut]
    created_at: datetime
    updated_at: datetime


class JobPage(BaseModel):
    items: list[JobSummary]
    total: int
    page: int
    page_size: int
    pages: int


class JobFilters(BaseModel):
    """Optional filters, combined with AND (PRD FR-BRW-08)."""

    location: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None
    remote: bool | None = None
    experience_level: ExperienceLevel | None = None
    employment_type: EmploymentType | None = None
    category: JobCategory | None = None
    company: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None


class Pagination(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


# ---------- seed / ingestion input ----------

class JobSkillIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    importance: SkillImportance


class JobIn(BaseModel):
    """A validated listing, ready to be stored (used by the seed script, later by ingestion)."""

    model_config = ConfigDict(extra="forbid")

    external_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
    company_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=50)]
    location: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None = None
    is_remote: bool = False
    category: JobCategory
    employment_type: EmploymentType
    experience_level: ExperienceLevel
    application_url: Annotated[str, StringConstraints(pattern=r"^https://", max_length=500)] | None = None
    skills: list[JobSkillIn] = Field(min_length=1)
    posted_days_ago: int = Field(0, ge=0, le=365)
