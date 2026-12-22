"""The structured resume data produced by the parser (stored as JSON).

Rules built into the shapes:
- Every extracted value carries `evidence`: the exact line(s) of resume text it
  came from, so nothing is invented and everything can be checked.
- Fields the parser couldn't find are None or empty lists, never guessed.
- Explicit and inferred skills are kept in SEPARATE lists. Inferred skills are
  suggestions only (`accepted` is always False until the candidate accepts one
  in a later profile-review feature) and must not be treated as real skills.
"""

from pydantic import BaseModel, Field

PARSER_VERSION = "deterministic-1.0"


class Evidence(BaseModel):
    section: str  # e.g. "education", or "header" for text before any heading
    text: str     # the exact source line(s), as they appear in the extracted text


class TextValue(BaseModel):
    value: str
    evidence: Evidence


class PersonalInfo(BaseModel):
    name: TextValue | None = None
    email: TextValue | None = None
    phone: TextValue | None = None
    linkedin: TextValue | None = None
    github: TextValue | None = None
    other_links: list[TextValue] = Field(default_factory=list)


class EducationEntry(BaseModel):
    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    start_year: str | None = None
    end_year: str | None = None
    score: str | None = None  # as written, e.g. "CGPA: 8.6/10" or "92%"
    evidence: Evidence


class ExperienceEntry(BaseModel):
    title: str | None = None
    organization: str | None = None
    start_date: str | None = None  # as written, e.g. "Jun 2024"
    end_date: str | None = None    # as written, e.g. "Present"
    description: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)  # explicit skills named in this entry
    evidence: Evidence


class ProjectEntry(BaseModel):
    name: str | None = None
    description: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)  # explicit skills named in this entry
    links: list[str] = Field(default_factory=list)
    evidence: Evidence


class CertificationEntry(BaseModel):
    name: str
    issuer: str | None = None
    year: str | None = None
    evidence: Evidence


class ExplicitSkill(BaseModel):
    """A skill written in the resume (possibly as an alias, e.g. "ReactJS")."""

    name: str                 # canonical name, e.g. "React"
    matched_text: list[str]   # how it was written, e.g. ["ReactJS", "React.js"]
    evidence: list[Evidence]  # where it was found (first few occurrences)


class InferredSkill(BaseModel):
    """A skill NOT written in the resume, suggested from related explicit skills."""

    name: str
    inferred_from: list[str]  # explicit skills that suggest it, e.g. ["Django"]
    reason: str
    evidence: list[Evidence]  # the lines where those explicit skills appear
    accepted: bool = False    # only the candidate can accept it (not built yet)


class SkillsResult(BaseModel):
    explicit: list[ExplicitSkill] = Field(default_factory=list)
    inferred: list[InferredSkill] = Field(default_factory=list)


class ParsedResume(BaseModel):
    parser_version: str = PARSER_VERSION
    sections_found: list[str] = Field(default_factory=list)
    personal: PersonalInfo = Field(default_factory=PersonalInfo)
    summary: TextValue | None = None
    education: list[EducationEntry] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[CertificationEntry] = Field(default_factory=list)
    skills: SkillsResult = Field(default_factory=SkillsResult)
    warnings: list[str] = Field(default_factory=list)
