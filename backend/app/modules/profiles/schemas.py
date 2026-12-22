"""Shapes for candidate profile review.

Two kinds of model live here:

- StructuredProfile (and its parts): what a profile revision contains. The
  server fills in provenance (origin, evidence, skill type); clients only read it.
- ProfileUpdate (and the *Input models): what a client may send when saving.
  It has no provenance or evidence fields at all, so a client cannot mark its
  own additions as "extracted" or attach fake resume quotes.
"""

import re
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.modules.resumes.parsing.schemas import Evidence

# ---------- provenance ----------


class SkillProvenance(StrEnum):
    """The four skill evidence types from the PRD glossary (FR-REV-02)."""

    EXPLICIT = "explicit"                    # written in the resume
    INFERRED = "inferred"                    # suggested; NOT counted as a real skill
    INFERRED_ACCEPTED = "inferred_accepted"  # suggested and accepted by the candidate
    CANDIDATE_ADDED = "candidate_added"      # typed in by the candidate; no resume source


# Skills that count as the candidate's real skills (e.g. for matching later, D-33).
COUNTED_PROVENANCES = {
    SkillProvenance.EXPLICIT, SkillProvenance.INFERRED_ACCEPTED, SkillProvenance.CANDIDATE_ADDED,
}


class Origin(StrEnum):
    EXTRACTED = "extracted"  # came from the resume text
    CANDIDATE = "candidate"  # added (or retyped) by the candidate


# ---------- profile content (server-built) ----------


class ProfileValue(BaseModel):
    value: str
    origin: Origin
    evidence: Evidence | None = None  # only for unchanged extracted values


class ProfilePersonal(BaseModel):
    name: ProfileValue | None = None
    email: ProfileValue | None = None
    phone: ProfileValue | None = None
    linkedin: ProfileValue | None = None
    github: ProfileValue | None = None
    other_links: list[ProfileValue] = Field(default_factory=list)


class _Entry(BaseModel):
    id: str              # stable across revisions, so edits can be traced
    origin: Origin
    edited: bool = False  # an extracted entry the candidate has changed
    evidence: Evidence | None = None  # the resume lines it was extracted from


class ProfileEducation(_Entry):
    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    start_year: str | None = None
    end_year: str | None = None
    score: str | None = None


class ProfileExperience(_Entry):
    title: str | None = None
    organization: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    description: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)


class ProfileProject(_Entry):
    name: str | None = None
    description: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)


class ProfileCertification(_Entry):
    name: str
    issuer: str | None = None
    year: str | None = None


class ProfileSkill(BaseModel):
    name: str
    provenance: SkillProvenance
    inferred_from: list[str] = Field(default_factory=list)  # for inferred skills
    reason: str | None = None                                # for inferred skills
    evidence: list[Evidence] = Field(default_factory=list)   # none for candidate-added


class StructuredProfile(BaseModel):
    summary: ProfileValue | None = None
    personal: ProfilePersonal = Field(default_factory=ProfilePersonal)
    education: list[ProfileEducation] = Field(default_factory=list)
    experience: list[ProfileExperience] = Field(default_factory=list)
    projects: list[ProfileProject] = Field(default_factory=list)
    certifications: list[ProfileCertification] = Field(default_factory=list)
    skills: list[ProfileSkill] = Field(default_factory=list)


# ---------- responses ----------


class ConfirmationStatus(StrEnum):
    UNCONFIRMED = "unconfirmed"
    CONFIRMED = "confirmed"


class RevisionSummary(BaseModel):
    revision_number: int
    source: str  # "extraction" or "candidate"
    method_version: str
    status: ConfirmationStatus
    confirmed_at: datetime | None
    created_at: datetime


class ProfileOut(BaseModel):
    resume_id: str
    revision: RevisionSummary
    is_latest: bool
    profile: StructuredProfile


# ---------- edit request (client-controlled fields only) ----------

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
SkillName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Url = Annotated[str, StringConstraints(strip_whitespace=True, min_length=4, max_length=300)]

MAX_ENTRIES = 50
MAX_SKILLS = 200
MAX_LINES = 30


class _StrictInput(BaseModel):
    # Unknown fields (e.g. "provenance", "evidence") are rejected, not ignored.
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def blank_to_none(cls, value):
        return None if isinstance(value, str) and not value.strip() else value


_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
ONGOING_WORDS = {"present", "current", "now", "ongoing"}
DATE_FORMATS_HELP = 'Use "Jun 2024", "06/2024", "2024" or "Present".'


def parse_month_year(text: str) -> tuple[int, int] | None:
    """'Jun 2024' / 'June 2024' / '06/2024' / '2024' -> (2024, 6); None if not recognised."""
    value = text.strip().lower().replace(",", " ")
    if m := re.fullmatch(r"([a-z]{3,9})\.?\s+((?:19|20)\d{2})", value):
        month = _MONTHS.get(m.group(1)[:3])
        return (int(m.group(2)), month) if month else None
    if m := re.fullmatch(r"(\d{1,2})/((?:19|20)\d{2})", value):
        month = int(m.group(1))
        return (int(m.group(2)), month) if 1 <= month <= 12 else None
    if re.fullmatch(r"(?:19|20)\d{2}", value):
        return (int(value), 0)  # month unknown: compares as "start of year"
    return None


class PersonalInput(_StrictInput):
    name: Short | None = None
    email: EmailStr | None = None
    phone: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[\d\s()-]{7,20}$")] | None = None
    linkedin: Url | None = None
    github: Url | None = None
    other_links: list[Url] = Field(default_factory=list, max_length=10)


class EducationInput(_StrictInput):
    id: str | None = None  # an existing entry's id, or null for a new entry
    institution: Short | None = None
    degree: Short | None = None
    field_of_study: Short | None = None
    start_year: Annotated[str, StringConstraints(pattern=r"^(19|20)\d{2}$")] | None = None
    end_year: Annotated[str, StringConstraints(pattern=r"^((19|20)\d{2}|Present|Expected (19|20)\d{2})$")] | None = None
    score: Short | None = None

    @model_validator(mode="after")
    def check(self):
        if not (self.institution or self.degree):
            raise ValueError("Enter the institution or the degree.")
        if self.start_year and self.end_year and self.end_year[-4:].isdigit():
            if int(self.end_year[-4:]) < int(self.start_year):
                raise ValueError("end_year must not be before start_year.")
        return self


class ExperienceInput(_StrictInput):
    id: str | None = None
    title: Short | None = None
    organization: Short | None = None
    start_date: Short | None = None  # e.g. "Jun 2024", "06/2024" or "2024"
    end_date: Short | None = None    # same formats, or "Present"
    description: list[Line] = Field(default_factory=list, max_length=MAX_LINES)
    skills: list[SkillName] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def check(self):
        if not (self.title or self.organization):
            raise ValueError("Enter the job title or the organization.")
        start = parse_month_year(self.start_date) if self.start_date else None
        if self.start_date and start is None:
            raise ValueError(f"start_date is not a recognised date. {DATE_FORMATS_HELP}")
        if self.end_date and self.end_date.strip().lower() not in ONGOING_WORDS:
            end = parse_month_year(self.end_date)
            if end is None:
                raise ValueError(f"end_date is not a recognised date. {DATE_FORMATS_HELP}")
            if start and (end[0], end[1] or 12) < start:
                raise ValueError("end_date must not be before start_date.")
        return self


class ProjectInput(_StrictInput):
    id: str | None = None
    name: Short | None = None
    description: list[Line] = Field(default_factory=list, max_length=MAX_LINES)
    technologies: list[SkillName] = Field(default_factory=list, max_length=50)
    links: list[Url] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def check(self):
        if not self.name:
            raise ValueError("Enter the project name.")
        return self


class CertificationInput(_StrictInput):
    id: str | None = None
    name: Short | None = None
    issuer: Short | None = None
    year: Annotated[str, StringConstraints(pattern=r"^(19|20)\d{2}$")] | None = None

    @model_validator(mode="after")
    def check(self):
        if not self.name:
            raise ValueError("Enter the certification name.")
        return self


class SkillInput(_StrictInput):
    name: SkillName
    # Accept a suggested (inferred) skill. Only valid for inferred skills; an
    # inferred skill left out of the list is rejected (removed).
    accepted: bool = False


class ProfileUpdate(_StrictInput):
    base_revision: int = Field(ge=1, description="The revision these edits were made on")
    summary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=3000)] | None = None
    personal: PersonalInput = Field(default_factory=PersonalInput)
    education: list[EducationInput] = Field(default_factory=list, max_length=MAX_ENTRIES)
    experience: list[ExperienceInput] = Field(default_factory=list, max_length=MAX_ENTRIES)
    projects: list[ProjectInput] = Field(default_factory=list, max_length=MAX_ENTRIES)
    certifications: list[CertificationInput] = Field(default_factory=list, max_length=MAX_ENTRIES)
    skills: list[SkillInput] = Field(default_factory=list, max_length=MAX_SKILLS)


class ConfirmRequest(_StrictInput):
    revision_number: int = Field(ge=1, description="Must be the latest revision")
