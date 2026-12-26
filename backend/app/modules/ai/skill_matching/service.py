"""Skill matching: compare a candidate's skills with a job's required and preferred skills.

Which candidate skills count (PRD FR-MAT-05, D-33):
    explicit, inferred_accepted and candidate_added. Unaccepted inferred
    skills NEVER count. If one of them names a missing job skill, it is listed
    in `unconfirmed_inferred` so the candidate can review it, but the job
    skill stays missing.

Normalisation: both sides go through the same taxonomy key used everywhere
else (`skill_key`): letter case, extra spaces and known aliases are ignored
("  reactjs " == "React"). Duplicates are merged; a job skill listed as both
required and preferred counts as required.

Each job skill is matched once, with the best evidence available:
    exact    the candidate has the skill itself (any alias)       credit 1.0
    related  the candidate has a skill that shows it, from the   credit RELATED_CREDIT (0.5)
             short RELATED_SKILLS list (PostgreSQL -> SQL)
    missing  neither                                              credit 0
A related match keeps the SOURCE skill's name, provenance and evidence, so it is
never shown as the job skill being written in the resume. Only counted skills
can be a source; an unaccepted inferred skill never is. When several sources
qualify (Jenkins and GitHub Actions for CI/CD), the strongest provenance wins,
then RELATED_SKILLS order. Half credit because the evidence is indirect, and so
accepting a suggestion (or writing the skill) still counts for more.

Scoring (algorithm SKILLS_ALGORITHM_VERSION, deterministic):

    required_coverage  = credit of matched required  / number of required   (None if the job lists none)
    preferred_coverage = credit of matched preferred / number of preferred  (None if the job lists none)

    overall = 0.70 * required_coverage + 0.30 * preferred_coverage

    - If the job lists only one kind of skill, overall = that kind's coverage
      (its weight becomes 1.0).
    - If the job lists no skills at all, every score is None: there is
      nothing to compare, which is different from a score of 0.

Because required carries 0.70 and preferred 0.30, a job whose required skills
all match always scores >= 0.70, and one where only preferred skills match
scores <= 0.30, whatever the number of skills (PRD AC-MAT-12a). The weights
are an UNCALIBRATED starting point (to be tuned in evaluation, PRD EV-CAL);
change them only together with the algorithm version.

Scores are fractions from 0 to 1. Each one is a count ratio, not a probability.
"""

from collections.abc import Iterable
from typing import Literal, Protocol

from pydantic import BaseModel, Field

from app.modules.profiles.schemas import (
    COUNTED_PROVENANCES,
    ProfileSkill,
    SkillProvenance,
    StructuredProfile,
)
from app.modules.resumes.parsing.schemas import Evidence
from app.modules.resumes.parsing.skill_catalog import related_source_keys, skill_key

REQUIRED_WEIGHT = 0.70
PREFERRED_WEIGHT = 0.30
RELATED_CREDIT = 0.5
SKILLS_ALGORITHM_VERSION = "skills-2 (required 0.70, preferred 0.30, related 0.50, uncalibrated)"

# When the same skill appears more than once in a profile, keep the strongest source.
_PROVENANCE_ORDER = [SkillProvenance.EXPLICIT, SkillProvenance.INFERRED_ACCEPTED,
                     SkillProvenance.CANDIDATE_ADDED]


class SkillMatchInputError(ValueError):
    """The profile or job given for matching is malformed."""


class _JobSkill(Protocol):
    name: str
    importance: str  # "required" or "preferred"


class JobWithSkills(Protocol):
    skills: Iterable[_JobSkill]


class MatchedSkill(BaseModel):
    skill: str                       # the job's skill name
    candidate_skill: str             # the profile skill that matched (the source, for a related match)
    provenance: SkillProvenance      # the candidate skill's: explicit / inferred_accepted / candidate_added
    evidence: list[Evidence] = Field(default_factory=list)  # resume lines (explicit skills)
    inferred_from: list[str] = Field(default_factory=list)  # for inferred_accepted skills
    reason: str | None = None                                # why it was inferred (inferred_accepted)
    # Defaults describe results stored before related matching existed (skills-1): all exact.
    match_type: Literal["exact", "related"] = "exact"
    credit: float = 1.0              # 1.0 exact, RELATED_CREDIT related
    # Related match whose job skill is itself an unaccepted suggestion in the profile.
    pending_suggestion: bool = False


class SkillMatchResult(BaseModel):
    matched_required: list[MatchedSkill]
    missing_required: list[str]
    matched_preferred: list[MatchedSkill]
    missing_preferred: list[str]
    # Missing job skills that the profile has only as unaccepted suggestions (not counted).
    unconfirmed_inferred: list[str]
    required_coverage: float | None
    preferred_coverage: float | None
    overall: float | None
    algorithm_version: str = SKILLS_ALGORITHM_VERSION

    @property
    def has_skill_requirements(self) -> bool:
        return self.overall is not None


def _candidate_skills(profile: StructuredProfile) -> tuple[dict[str, ProfileSkill], set[str]]:
    """(counted skills by key, keys of unaccepted inferred skills)."""
    counted: dict[str, ProfileSkill] = {}
    unconfirmed: set[str] = set()
    for skill in profile.skills:
        if not skill.name or not skill.name.strip():
            continue
        key = skill_key(skill.name)
        if skill.provenance not in COUNTED_PROVENANCES:
            unconfirmed.add(key)
            continue
        current = counted.get(key)
        if current is None or _PROVENANCE_ORDER.index(skill.provenance) < _PROVENANCE_ORDER.index(current.provenance):
            counted[key] = skill
    return counted, unconfirmed - counted.keys()


def _job_skills(job: JobWithSkills) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """([(key, name)] required, [(key, name)] preferred), in the job's order, without duplicates."""
    skills = getattr(job, "skills", None)
    if skills is None or isinstance(skills, (str, bytes)):
        raise SkillMatchInputError("The job must have a list of skills (it may be empty)")
    entries = []
    for skill in skills:
        importance = str(getattr(skill, "importance", ""))
        if importance not in ("required", "preferred"):
            raise SkillMatchInputError(f"Unknown skill importance: {importance!r}")
        name = (getattr(skill, "name", "") or "").strip()
        if name:
            entries.append((skill_key(name), " ".join(name.split()), importance))
    required_keys = {key for key, _, importance in entries if importance == "required"}
    required, preferred, seen = [], [], set()
    for key, name, importance in entries:
        if key in seen:
            continue
        if importance == "preferred" and key in required_keys:
            continue  # listed as both: required wins
        seen.add(key)
        (required if importance == "required" else preferred).append((key, name))
    return required, preferred


def _related_source(key: str, counted: dict[str, ProfileSkill]) -> ProfileSkill | None:
    """The counted skill that shows this job skill, if any (see the module docstring)."""
    sources = [counted[k] for k in related_source_keys(key) if k in counted]
    if not sources:
        return None
    return min(sources, key=lambda s: _PROVENANCE_ORDER.index(s.provenance))  # stable: map order breaks ties


def _matched(name: str, skill: ProfileSkill, **extra) -> MatchedSkill:
    return MatchedSkill(skill=name, candidate_skill=skill.name, provenance=skill.provenance,
                        evidence=skill.evidence, inferred_from=skill.inferred_from, reason=skill.reason, **extra)


def _split(job_skills, counted, unconfirmed):
    matched, missing = [], []
    for key, name in job_skills:
        skill = counted.get(key)
        if skill is not None:
            matched.append(_matched(name, skill))
        elif (source := _related_source(key, counted)) is not None:
            matched.append(_matched(name, source, match_type="related", credit=RELATED_CREDIT,
                                    pending_suggestion=key in unconfirmed))
        else:
            missing.append(name)
    return matched, missing


def _coverage(matched: list[MatchedSkill], total: int) -> float | None:
    return sum(m.credit for m in matched) / total if total else None


def overall_score(required_coverage: float | None, preferred_coverage: float | None) -> float | None:
    """The weighted combination described in the module docstring."""
    if required_coverage is None and preferred_coverage is None:
        return None
    if preferred_coverage is None:
        return required_coverage
    if required_coverage is None:
        return preferred_coverage
    return REQUIRED_WEIGHT * required_coverage + PREFERRED_WEIGHT * preferred_coverage


def match_skills(profile: StructuredProfile, job: JobWithSkills) -> SkillMatchResult:
    """Compare a profile's counted skills with a job's skills (a Job row or any object with .skills)."""
    if not isinstance(profile, StructuredProfile):
        raise SkillMatchInputError("Expected a StructuredProfile")
    counted, unconfirmed = _candidate_skills(profile)
    required, preferred = _job_skills(job)

    matched_required, missing_required = _split(required, counted, unconfirmed)
    matched_preferred, missing_preferred = _split(preferred, counted, unconfirmed)
    missing = set(missing_required) | set(missing_preferred)
    required_coverage = _coverage(matched_required, len(required))
    preferred_coverage = _coverage(matched_preferred, len(preferred))

    return SkillMatchResult(
        matched_required=matched_required,
        missing_required=missing_required,
        matched_preferred=matched_preferred,
        missing_preferred=missing_preferred,
        # Only skills still missing: a related match explains its own pending suggestion.
        unconfirmed_inferred=[name for key, name in required + preferred
                              if key in unconfirmed and name in missing],
        required_coverage=required_coverage,
        preferred_coverage=preferred_coverage,
        overall=overall_score(required_coverage, preferred_coverage),
    )
