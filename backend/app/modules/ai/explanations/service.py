"""Explanations for ranked matches: deterministic templates, grounded in stored data (PRD FR-EXP-01..07).

Every statement is filled ONLY from:
  - the ranked results (scores, matched/missing skills with provenance and evidence),
  - the exact Profile Revision used in the run (its skills, experience and project entries),
  - the job rows used in the run (title, description, skills).
Nothing is generated: no LLM, no invented experience, skills or projects (D-34).

Rules:
  - Unaccepted inferred skills are never described as the candidate's skills;
    they only appear as "suggested but not accepted, so not counted".
  - If a matched skill has no stored resume line, the explanation says so.
  - Missing skills are described, never turned into advice (FR-GAP-04).
  - Scores are relevance, not a probability of being hired (FR-REC-05).

Changing any template changes stored explanations, so bump EXPLANATION_VERSION.
"""

from collections.abc import Iterable
from typing import Literal, Protocol

from pydantic import BaseModel

from app.modules.ai.embeddings.text import resume_text
from app.modules.ai.ranking.service import SCORE_MEANING, RankedJob
from app.modules.ai.skill_matching.service import MatchedSkill
from app.modules.jobs.sample_jobs import NOTICE as SAMPLE_NOTICE
from app.modules.profiles.schemas import SkillProvenance, StructuredProfile
from app.modules.resumes.parsing.skill_catalog import skill_key
from app.modules.resumes.parsing.skills import find_skill_names
from app.modules.resumes.parsing.text import strip_bullet

EXPLANATION_VERSION = "explanation-1"
_TIE_DECIMALS = 6  # same tie rule as the ranking service

PROVENANCE_LABELS = {
    SkillProvenance.EXPLICIT: "Explicit: written in your resume",
    SkillProvenance.INFERRED_ACCEPTED: "Inferred, accepted by you",
    SkillProvenance.CANDIDATE_ADDED: "Added by you during profile review",
}


class _JobLike(Protocol):
    id: object
    title: str
    description: str


# ---------- structured explanation (stored as JSON with each MatchResult) ----------

class EvidenceRef(BaseModel):
    section: str  # resume section the line came from
    text: str     # the exact resume line


class EntryRef(BaseModel):
    section: Literal["experience", "project"]
    entry_id: str
    label: str  # built from the entry's own fields, e.g. "Backend Intern at Acme"


class SkillExplanation(BaseModel):
    skill: str
    candidate_skill: str
    provenance: SkillProvenance
    provenance_label: str
    resume_evidence: list[EvidenceRef]
    supporting_entries: list[EntryRef]
    inferred_from: list[str]
    inference_reason: str | None
    evidence_available: bool  # False: no resume line or profile entry supports it
    statement: str


class ScoreComponent(BaseModel):
    score: float | None   # 0-100; None when unavailable (job lists no skills)
    weight: float         # weight actually applied
    contribution: float   # weight * score: the components add up to the hybrid score


class RankingExplanation(BaseModel):
    rank: int
    jobs_in_run: int
    hybrid_score: float
    tied_with_ranks: list[int]
    tie_break: str | None  # which rule ordered tied jobs
    statement: str


class SemanticExplanation(BaseModel):
    score: float
    rank_in_run: int        # position of this job when ordered by semantic score alone
    shared_terms: list[str]  # taxonomy skills mentioned in both the job text and the profile text
    statement: str


class MatchExplanation(BaseModel):
    version: str
    summary: str
    ranking: RankingExplanation
    semantic_component: ScoreComponent
    skill_component: ScoreComponent
    semantic: SemanticExplanation
    matched_required: list[SkillExplanation]
    missing_required: list[str]
    matched_preferred: list[SkillExplanation]
    missing_preferred: list[str]
    unconfirmed_inferred: list[str]
    statements: list[str]  # the full explanation, in reading order
    # How the score was combined (kept from the first stored format).
    semantic_weight_applied: float
    skill_weight_applied: float
    skill_component_available: bool
    score_meaning: str


# ---------- helpers ----------

def _fmt(value: float) -> str:
    return f"{value:.1f}"


def _list(names: Iterable[str]) -> str:
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def _mentions(lines: Iterable[str]) -> set[str]:
    """Taxonomy skill keys found in free text (safe patterns only: no 'Go'/'C' false hits)."""
    return {skill_key(name) for name in find_skill_names([line for line in lines if line], "experience")}


def _entries_by_skill(profile: StructuredProfile) -> dict[str, list[EntryRef]]:
    """Which experience/project entries list or mention each skill (by taxonomy key)."""
    found: dict[str, list[EntryRef]] = {}

    def add(keys: set[str], ref: EntryRef):
        for key in keys:
            found.setdefault(key, []).append(ref)

    for e in profile.experience:
        label = " at ".join(part for part in (e.title, e.organization) if part) or "An experience entry"
        add({skill_key(s) for s in e.skills} | _mentions(e.description),
            EntryRef(section="experience", entry_id=e.id, label=label))
    for p in profile.projects:
        add({skill_key(s) for s in p.technologies} | _mentions(p.description),
            EntryRef(section="project", entry_id=p.id, label=p.name or "A project"))
    return found


def _skill(matched: MatchedSkill, entries: dict[str, list[EntryRef]]) -> SkillExplanation:
    evidence = [EvidenceRef(section=e.section, text=e.text) for e in matched.evidence]
    supporting = entries.get(skill_key(matched.candidate_skill), [])
    name = matched.skill
    if matched.provenance == SkillProvenance.EXPLICIT:
        if evidence:
            statement = f'{name}: written in your resume ("{strip_bullet(evidence[0].text)}").'
        else:
            statement = f"{name}: an explicit skill in your profile, but no supporting resume line was stored."
    elif matched.provenance == SkillProvenance.INFERRED_ACCEPTED:
        source = f" from {_list(matched.inferred_from)}" if matched.inferred_from else ""
        reason = f" ({matched.reason.rstrip('.')})" if matched.reason else ""
        statement = f"{name}: suggested{source}{reason} and accepted by you."
    else:
        statement = f"{name}: added by you during profile review; it was not taken from your resume."
    if supporting:
        statement += f" Also listed in: {_list(e.label for e in supporting)}."
    return SkillExplanation(
        skill=name, candidate_skill=matched.candidate_skill, provenance=matched.provenance,
        provenance_label=PROVENANCE_LABELS[matched.provenance], resume_evidence=evidence,
        supporting_entries=supporting, inferred_from=matched.inferred_from,
        inference_reason=matched.reason, evidence_available=bool(evidence or supporting),
        statement=statement,
    )


def _skill_statements(kind: str, matched: list, missing: list[str], coverage: float | None) -> list[str]:
    total = len(matched) + len(missing)
    if total == 0:
        return [f"This job lists no {kind} skills."]
    lines = [f"You have {len(matched)} of {total} {kind} skills ({_fmt(coverage or 0)}% coverage)"
             + (f": {_list(m.skill for m in matched)}." if matched else ".")]
    if missing:
        lines.append(f"Missing {kind} skills: {_list(missing)}.")
    return lines


def _tie_break(item: RankedJob, other: RankedJob) -> str:
    if len(item.missing_required) != len(other.missing_required):
        return "fewer missing required skills"
    if round(item.semantic_score, _TIE_DECIMALS) != round(other.semantic_score, _TIE_DECIMALS):
        return "higher semantic similarity"
    return "job id order (the scores are identical)"


# ---------- building explanations ----------

def explain(ranked: list[RankedJob], profile: StructuredProfile,
            jobs_by_id: dict[str, _JobLike]) -> dict[str, MatchExplanation]:
    """One explanation per ranked job, keyed by job id."""
    total = len(ranked)
    entries = _entries_by_skill(profile)
    profile_terms = _mentions(resume_text(profile).splitlines())
    semantic_order = sorted(ranked, key=lambda r: (-round(r.semantic_score, _TIE_DECIMALS), r.rank))
    semantic_rank = {r.job_id: position for position, r in enumerate(semantic_order, start=1)}
    by_score: dict[float, list[RankedJob]] = {}
    for r in ranked:
        by_score.setdefault(round(r.hybrid_score, _TIE_DECIMALS), []).append(r)

    explanations = {}
    for r in ranked:
        job = jobs_by_id[r.job_id]
        statements = []

        # Ranking and score breakdown.
        tied = [o for o in by_score[round(r.hybrid_score, _TIE_DECIMALS)] if o.job_id != r.job_id]
        tie_break = None
        ranking_text = f"Ranked {r.rank} of {total} jobs in this run, with a relevance score of {_fmt(r.hybrid_score)}/100."
        if tied:
            neighbour = min(tied, key=lambda o: abs(o.rank - r.rank))
            ahead = r.rank < neighbour.rank
            tie_break = _tie_break(r, neighbour) if ahead else _tie_break(neighbour, r)
            ranking_text += (f" It has the same score as rank {neighbour.rank} and is placed "
                             f"{'above' if ahead else 'below'} it by {tie_break}.")
        statements.append(ranking_text)

        semantic = ScoreComponent(score=round(r.semantic_score, 2), weight=r.semantic_weight_applied,
                                  contribution=round(r.semantic_weight_applied * r.semantic_score, 2))
        skills = ScoreComponent(score=None if r.skill_score is None else round(r.skill_score, 2),
                                weight=r.skill_weight_applied,
                                contribution=round(r.skill_weight_applied * (r.skill_score or 0.0), 2))
        if r.skill_component_available:
            statements.append(
                f"The score combines semantic similarity ({_fmt(r.semantic_score)}/100, weight "
                f"{r.semantic_weight_applied:.0%}) and skill match ({_fmt(r.skill_score)}/100, weight "
                f"{r.skill_weight_applied:.0%}): {semantic.contribution:.2f} + {skills.contribution:.2f}."
            )
        else:
            statements.append("This job lists no skills, so its score is the semantic similarity alone "
                              f"({_fmt(r.semantic_score)}/100).")

        # Skills.
        matched_required = [_skill(m, entries) for m in r.matched_required]
        matched_preferred = [_skill(m, entries) for m in r.matched_preferred]
        if r.skill_component_available:
            statements += _skill_statements("required", r.matched_required, r.missing_required, r.required_coverage)
            statements += _skill_statements("preferred", r.matched_preferred, r.missing_preferred,
                                            r.preferred_coverage)
        statements += [s.statement for s in matched_required + matched_preferred]
        if r.unconfirmed_inferred:
            statements.append(f"{_list(r.unconfirmed_inferred)} "
                              f"{'was' if len(r.unconfirmed_inferred) == 1 else 'were'} suggested from your "
                              "resume but not accepted, so not counted. You can review suggestions in your profile.")

        # Semantic relevance, grounded in text both sides actually contain.
        job_lines = [job.title, *(job.description or "").removeprefix(SAMPLE_NOTICE).splitlines()]
        shared_keys = _mentions(job_lines) & profile_terms
        shared = sorted({name for name in find_skill_names([line for line in job_lines if line], "experience")
                         if skill_key(name) in shared_keys})
        semantic_text = (f"Semantic similarity compares the overall meaning of your profile and the job text; "
                         f"this job ranks {semantic_rank[r.job_id]} of {total} on that measure alone.")
        if shared:
            semantic_text += f" Both mention {_list(shared)}."
        semantic_text += " It cannot be broken down exactly into individual words."
        statements.append(semantic_text)
        statements.append(SCORE_MEANING)

        explanations[r.job_id] = MatchExplanation(
            version=EXPLANATION_VERSION,
            summary=statements[0],
            ranking=RankingExplanation(rank=r.rank, jobs_in_run=total, hybrid_score=round(r.hybrid_score, 2),
                                       tied_with_ranks=sorted(o.rank for o in tied), tie_break=tie_break,
                                       statement=ranking_text),
            semantic_component=semantic,
            skill_component=skills,
            semantic=SemanticExplanation(score=round(r.semantic_score, 2), rank_in_run=semantic_rank[r.job_id],
                                         shared_terms=shared, statement=semantic_text),
            matched_required=matched_required,
            missing_required=r.missing_required,
            matched_preferred=matched_preferred,
            missing_preferred=r.missing_preferred,
            unconfirmed_inferred=r.unconfirmed_inferred,
            statements=statements,
            semantic_weight_applied=r.semantic_weight_applied,
            skill_weight_applied=r.skill_weight_applied,
            skill_component_available=r.skill_component_available,
            score_meaning=SCORE_MEANING,
        )
    return explanations
