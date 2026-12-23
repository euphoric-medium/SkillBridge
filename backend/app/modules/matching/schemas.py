"""API shapes for matching runs and their results."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.modules.ai.ranking.service import SCORE_MEANING
from app.modules.ai.skill_matching.service import MatchedSkill
from app.modules.jobs.models import EmploymentType, ExperienceLevel, JobCategory, JobStatus
from app.modules.matching.models import MatchRunStatus


class MatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resume_id: uuid.UUID


class MatchJob(BaseModel):
    """The listing a result refers to, as it is now (it may have become inactive since)."""

    id: uuid.UUID
    title: str
    company_name: str
    location: str | None
    is_remote: bool
    category: JobCategory
    employment_type: EmploymentType
    experience_level: ExperienceLevel
    is_sample: bool
    status: JobStatus


class MatchExplanation(BaseModel):
    semantic_weight_applied: float
    skill_weight_applied: float
    skill_component_available: bool  # False when the job lists no skills: semantic score only
    score_meaning: str


class MatchResultOut(BaseModel):
    rank: int
    job: MatchJob
    # 0-100 scale; coverages and skill score are null when the job lists no such skills.
    hybrid_score: float
    semantic_score: float
    semantic_cosine: float  # the original cosine similarity, -1 to 1
    required_coverage: float | None
    preferred_coverage: float | None
    skill_score: float | None
    matched_required: list[MatchedSkill]
    missing_required: list[str]
    matched_preferred: list[MatchedSkill]
    missing_preferred: list[str]
    unconfirmed_inferred: list[str]  # suggested skills not confirmed by the candidate: not counted
    explanation: MatchExplanation


class MatchResultPage(BaseModel):
    items: list[MatchResultOut]
    total: int
    page: int
    page_size: int
    pages: int


class MatchRunSummary(BaseModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    resume_filename: str
    profile_revision_number: int
    profile_confirmed: bool
    resume_file_hash_prefix: str  # identifies the exact file version (PRD FR-HIS-01)
    status: MatchRunStatus
    failure_message: str | None
    embedding_model_name: str
    embedding_model_version: str
    skills_algorithm_version: str
    ranking_algorithm_version: str
    job_count: int
    result_count: int
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    score_meaning: str = SCORE_MEANING


class MatchRunDetail(MatchRunSummary):
    results: MatchResultPage  # empty unless the run is completed


class MatchRunPage(BaseModel):
    items: list[MatchRunSummary]
    total: int
    page: int
    page_size: int
    pages: int

