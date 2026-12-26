"""Hybrid ranking: combine semantic similarity and skill matching into one score.

WHAT THE SCORE MEANS
    A relevance score: how closely a job fits the candidate's profile text
    and confirmed skills. It is NOT a probability of being hired or
    shortlisted, and must never be presented as one.

INPUTS (both converted to the same 0-100 scale)
    semantic_score = max(0, cosine) * 100        from ai/similarity
    skill_score    = skill overall * 100         from ai/skill_matching
                     (0.70 * required coverage + 0.30 * preferred coverage)

FORMULA (algorithm HYBRID_ALGORITHM_VERSION, experimental and uncalibrated)
    hybrid_score = 0.60 * semantic_score + 0.40 * skill_score

    No other penalties or bonuses are applied. Missing required skills
    already lower the required coverage, and they stay listed in the result.

    Job that lists no skills at all: there is no skill score to combine.
    Treating it as 0 would quietly penalise the job, so the hybrid score is
    the semantic score alone. This is never silent: the result has
    skill_component_available = False and records the weights actually used
    (semantic 1.00, skills 0.00). A job with only preferred (or only
    required) skills still has a skill score and uses the normal 0.60/0.40.

RANKING (deterministic)
    1. hybrid score, highest first
    2. fewer missing required skills
    3. higher semantic score
    4. job id, alphabetically (always unique, so the order is total)
    Scores are compared after rounding to 6 decimals, so floating-point noise
    cannot reorder jobs whose scores are effectively equal.

KNOWN LIMITATIONS OF THIS FIRST VERSION
    - Weights (0.60/0.40, and 0.70/0.30 inside the skill score) are
      uncalibrated guesses, to be tuned in evaluation (PRD EV-CAL).
    - The semantic score is a raw cosine. With all-MiniLM-L6-v2 even
      unrelated texts often score 0.1-0.3, so the semantic part rarely
      reaches 0 and compresses the useful range.
    - Skills match by name after normalisation, plus a short list of related
      skills at half credit (PostgreSQL for SQL; see ai/skill_matching).
      Anything outside that list gets no partial credit.
    - Every required skill counts the same; a job's single "must have"
      skill is not treated as a hard filter.
    - Seniority, location, employment type and experience level are not
      part of the score (they are browse filters instead).
    - The semantic model only reads the first ~256 tokens of each text.
"""

import math
import uuid
from collections.abc import Iterable
from numbers import Real

from pydantic import BaseModel, ConfigDict

from app.modules.ai.embeddings.service import Embedding
from app.modules.ai.similarity.service import (
    SemanticSimilarity,
    SimilarityInputError,
    compare_embeddings,
    to_percent_scale,
)
from app.modules.ai.skill_matching.service import (
    JobWithSkills,
    MatchedSkill,
    SkillMatchResult,
    match_skills,
)
from app.modules.profiles.schemas import StructuredProfile

SEMANTIC_WEIGHT = 0.60
SKILL_WEIGHT = 0.40
HYBRID_ALGORITHM_VERSION = "hybrid-1 (semantic 0.60, skills 0.40, experimental, uncalibrated)"
SCORE_MEANING = "Relevance to the candidate's profile, not a probability of being hired."
_TIE_DECIMALS = 6


class HybridInputError(ValueError):
    """A score, result or job id given for ranking is missing or invalid."""


class HybridScore(BaseModel):
    model_config = ConfigDict(frozen=True)  # a computed score can't be edited afterwards

    job_id: str
    # Components, all on a 0-100 scale (coverages are None when the job lists no such skills).
    semantic_cosine: float          # the original cosine similarity, -1 to 1
    semantic_score: float
    required_coverage: float | None
    preferred_coverage: float | None
    skill_score: float | None
    hybrid_score: float
    # How the components were combined.
    skill_component_available: bool
    semantic_weight_applied: float
    skill_weight_applied: float
    # Skill evidence (from the skill matcher, unchanged).
    matched_required: list[MatchedSkill]
    missing_required: list[str]
    matched_preferred: list[MatchedSkill]
    missing_preferred: list[str]
    unconfirmed_inferred: list[str]  # not counted; shown for profile review
    # Versions, so a stored score can be traced to how it was made (PRD FR-MAT-10).
    model_version: str
    skills_algorithm_version: str
    algorithm_version: str = HYBRID_ALGORITHM_VERSION
    score_meaning: str = SCORE_MEANING


class RankedJob(HybridScore):
    rank: int  # 1 = most relevant


def _fraction_to_percent(value: float | None, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not 0 <= value <= 1:
        raise HybridInputError(f"{name} must be a fraction between 0 and 1, got {value!r}")
    return float(value) * 100


def _job_id(job_id) -> str:
    if isinstance(job_id, uuid.UUID):
        return str(job_id)
    if isinstance(job_id, str) and job_id.strip():
        return job_id.strip()
    raise HybridInputError("Every job needs a non-empty id")


def combine(job_id, semantic: SemanticSimilarity, skills: SkillMatchResult) -> HybridScore:
    """Combine one job's semantic similarity and skill match into a hybrid score."""
    if not isinstance(semantic, SemanticSimilarity):
        raise HybridInputError("semantic must be a SemanticSimilarity from the similarity service")
    if not isinstance(skills, SkillMatchResult):
        raise HybridInputError("skills must be a SkillMatchResult from the skill matching service")
    try:
        semantic_score = to_percent_scale(semantic.cosine)
    except SimilarityInputError as error:
        raise HybridInputError(f"Invalid semantic score: {error}") from error

    required = _fraction_to_percent(skills.required_coverage, "required_coverage")
    preferred = _fraction_to_percent(skills.preferred_coverage, "preferred_coverage")
    skill_score = _fraction_to_percent(skills.overall, "overall skill score")

    if skill_score is None:
        semantic_weight, skill_weight = 1.0, 0.0  # no skills listed: see module docstring
        hybrid = semantic_score
    else:
        semantic_weight, skill_weight = SEMANTIC_WEIGHT, SKILL_WEIGHT
        hybrid = SEMANTIC_WEIGHT * semantic_score + SKILL_WEIGHT * skill_score

    return HybridScore(
        job_id=_job_id(job_id),
        semantic_cosine=semantic.cosine,
        semantic_score=semantic_score,
        required_coverage=required,
        preferred_coverage=preferred,
        skill_score=skill_score,
        hybrid_score=min(100.0, max(0.0, hybrid)),  # guards rounding only; inputs are already 0-100
        skill_component_available=skill_score is not None,
        semantic_weight_applied=semantic_weight,
        skill_weight_applied=skill_weight,
        matched_required=skills.matched_required,
        missing_required=skills.missing_required,
        matched_preferred=skills.matched_preferred,
        missing_preferred=skills.missing_preferred,
        unconfirmed_inferred=skills.unconfirmed_inferred,
        model_version=semantic.model_version,
        skills_algorithm_version=skills.algorithm_version,
    )


def score_job(job_id, resume_embedding: Embedding, job_embedding: Embedding,
              profile: StructuredProfile, job: JobWithSkills) -> HybridScore:
    """Score one job from scratch, using the similarity and skill matching services."""
    return combine(job_id, compare_embeddings(resume_embedding, job_embedding), match_skills(profile, job))


def _sort_key(score: HybridScore):
    return (-round(score.hybrid_score, _TIE_DECIMALS),
            len(score.missing_required),
            -round(score.semantic_score, _TIE_DECIMALS),
            score.job_id)


def rank_jobs(scores: Iterable[HybridScore]) -> list[RankedJob]:
    """Order scored jobs by relevance (see RANKING in the module docstring)."""
    if scores is None or isinstance(scores, (str, bytes)):
        raise HybridInputError("Expected a list of HybridScore results")
    scores = list(scores)
    for score in scores:
        if not isinstance(score, HybridScore):
            raise HybridInputError("Every item to rank must be a HybridScore")
    ids = [s.job_id for s in scores]
    if len(ids) != len(set(ids)):
        raise HybridInputError("The same job appears more than once")
    versions = {(s.model_version, s.skills_algorithm_version, s.algorithm_version) for s in scores}
    if len(versions) > 1:
        raise HybridInputError("Scores made with different models or algorithm versions can't be ranked together")
    ordered = sorted(scores, key=_sort_key)
    return [RankedJob(**score.model_dump(exclude={"rank"}), rank=position) for position, score in enumerate(ordered, start=1)]
