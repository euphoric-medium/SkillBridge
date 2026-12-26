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
  - A related match (PostgreSQL counted towards SQL) names its source skill and
    that skill's provenance; it is never described as the job skill being in
    the resume.
  - Missing skills are described, never turned into advice (FR-GAP-04).
  - Scores are relevance, not a probability of being hired (FR-REC-05).

Evidence selection (explanation-3). Each matched skill quotes ONE line, the
strongest available, and says how strong it is:
    work       a description line of an experience or project entry taken from
               the resume and not edited by the candidate (experience first,
               then projects, then document order)
    mentioned  another resume line outside the Skills section, e.g. the summary
    listed     only the Skills section names it
    none       no resume line (added by the candidate, or nothing was stored)
A line "names" a skill when it contains a catalogue alias of it. Outside the
Skills section an ambiguous skill counts only by a safe alias or its exact
spelling ("Excel"), and one- or two-letter names (C, R, Go) never count. This
lookup only finds lines for skills the profile already has: it never adds a
skill, so scores and rankings don't change. Entries the candidate added or
edited are named as theirs and never quoted as resume text. An accepted
suggestion quotes its source skill's line; a related match quotes the source
skill's line. The golden set evaluation/quality_audit/evidence_gold.py pins
these choices.

Changing any template changes stored explanations, so bump EXPLANATION_VERSION.
Stored explanation-2 results still load: the new fields have defaults.
"""

import re
from functools import lru_cache

from collections.abc import Iterable
from typing import Literal, Protocol

from pydantic import BaseModel

from app.modules.ai.embeddings.text import resume_text
from app.modules.ai.ranking.service import SCORE_MEANING, RankedJob
from app.modules.ai.skill_matching.service import MatchedSkill
from app.modules.jobs.sample_jobs import NOTICE as SAMPLE_NOTICE
from app.modules.profiles.schemas import Origin, SkillProvenance, StructuredProfile
from app.modules.resumes.parsing.schemas import Evidence
from app.modules.resumes.parsing.skill_catalog import AMBIGUOUS, SAFE_ALIASES, SKILLS, skill_key
from app.modules.resumes.parsing.skills import find_skill_names
from app.modules.resumes.parsing.text import strip_bullet

EXPLANATION_VERSION = "explanation-3"
EvidenceStrength = Literal["work", "mentioned", "listed", "none"]
_STRENGTH_ORDER = ("work", "mentioned", "listed", "none")
_TIE_DECIMALS = 6  # same tie rule as the ranking service

PROVENANCE_LABELS = {
    SkillProvenance.EXPLICIT: "Explicit: written in your resume",
    SkillProvenance.INFERRED_ACCEPTED: "Inferred, accepted by you",
    SkillProvenance.CANDIDATE_ADDED: "Added by you during profile review",
}
# For related matches: the provenance belongs to the source skill, shown next to it ("as PostgreSQL").
RELATED_PROVENANCE_LABELS = {
    SkillProvenance.EXPLICIT: "Related skill, written in your resume",
    SkillProvenance.INFERRED_ACCEPTED: "Related skill, inferred and accepted by you",
    SkillProvenance.CANDIDATE_ADDED: "Related skill, added by you during profile review",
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
    # Defaults describe explanation-2 results, which didn't record these.
    origin: Origin = Origin.EXTRACTED  # "candidate": the candidate added this entry
    edited: bool = False               # an extracted entry the candidate changed


class PrimaryEvidence(BaseModel):
    """The one resume line an explanation quotes for a skill."""

    section: str                    # resume section, e.g. "experience", "projects", "summary", "skills"
    text: str                       # the exact resume line, without its bullet mark
    entry_id: str | None = None     # for work evidence: the entry it belongs to
    entry_label: str | None = None
    skill: str                      # the skill the line names (the source skill, when inferred or related)


class SkillExplanation(BaseModel):
    skill: str
    candidate_skill: str  # the source skill, for a related match
    provenance: SkillProvenance
    provenance_label: str
    # Defaults describe explanations stored before related matching existed: all exact.
    match_type: Literal["exact", "related"] = "exact"
    credit: float = 1.0
    resume_evidence: list[EvidenceRef]
    supporting_entries: list[EntryRef]
    inferred_from: list[str]
    inference_reason: str | None
    evidence_available: bool  # False: no resume line or profile entry supports it
    statement: str
    # explanation-3. None in explanation-2 results, which quoted resume_evidence[0].
    evidence_strength: EvidenceStrength | None = None
    primary_evidence: PrimaryEvidence | None = None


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


@lru_cache(maxsize=4096)
def _name_patterns(skill: str, prose: bool) -> tuple[re.Pattern, ...]:
    """Patterns for the lines that name `skill` (see the module docstring)."""
    canonical = next((name for name in SKILLS if skill_key(name) == skill_key(skill)), skill)
    patterns = []
    for alias in {canonical.lower(), *SKILLS.get(canonical, [])}:
        if prose and canonical in AMBIGUOUS and alias not in SAFE_ALIASES:
            if len(canonical) <= 2:
                continue  # "C", "R", "Go": too easily a letter or a word
            body, flags = re.escape(canonical), 0  # exact spelling only: "Excel", not "excel at"
        else:
            body, flags = re.escape(alias).replace(r"\ ", r"\s+"), re.IGNORECASE
        patterns.append(re.compile(rf"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9+#])", flags))
    return tuple(patterns)


def _names(line: str, skill: str, section: str) -> bool:
    return any(p.search(line) for p in _name_patterns(skill, section != "skills"))


def _entry_label(entry) -> str:
    if hasattr(entry, "technologies"):
        return entry.name or "A project"
    return " at ".join(part for part in (entry.title, entry.organization) if part) or "An experience entry"


def _entries(profile: StructuredProfile):
    """(resume section, EntryRef, entry) for every experience then project entry."""
    for section, kind, items in (("experience", "experience", profile.experience),
                                 ("projects", "project", profile.projects)):
        for entry in items:
            yield section, EntryRef(section=kind, entry_id=entry.id, label=_entry_label(entry),
                                    origin=entry.origin, edited=entry.edited), entry


def _supporting_entries(profile: StructuredProfile, skill: str) -> list[EntryRef]:
    """Entries (of any origin) that list the skill or name it in their description."""
    key = skill_key(skill)
    found = []
    for _, ref, entry in _entries(profile):
        listed = getattr(entry, "technologies", None) or getattr(entry, "skills", None) or []
        if key in {skill_key(s) for s in listed} or any(_names(line, skill, "experience")
                                                        for line in entry.description if line):
            found.append(ref)
    return found


def _resume_lines(evidence: list[Evidence], profile: StructuredProfile) -> list[EvidenceRef]:
    """Stored resume lines, non-Skills lines first, minus lines of entries the candidate edited."""
    edited = {line for e in [*profile.experience, *profile.projects]
              if e.edited and e.evidence for line in e.evidence.text.split("\n")}
    lines = [EvidenceRef(section=e.section, text=e.text) for e in evidence if e.text not in edited]
    return sorted(lines, key=lambda line: line.section == "skills")  # stable sort


def _summary_lines(profile: StructuredProfile) -> list[EvidenceRef]:
    s = profile.summary
    if s is None or s.origin != Origin.EXTRACTED or s.evidence is None:
        return []
    return [EvidenceRef(section=s.evidence.section, text=line) for line in s.evidence.text.split("\n") if line]


def _select(skill: str, lines: list[EvidenceRef], profile: StructuredProfile) -> tuple[str, PrimaryEvidence | None]:
    """The strongest resume line for a skill the candidate has: (strength, line)."""
    for section, ref, entry in _entries(profile):
        if entry.origin != Origin.EXTRACTED or entry.edited:
            continue  # the candidate's own words are not resume evidence
        for line in entry.description:
            if line and _names(line, skill, section):
                return "work", PrimaryEvidence(section=section, text=line, entry_id=ref.entry_id,
                                               entry_label=ref.label, skill=skill)
    others = [line for line in [*_summary_lines(profile), *lines]
              if line.section != "skills" and _names(strip_bullet(line.text), skill, line.section)]
    if others:
        return "mentioned", PrimaryEvidence(section=others[0].section, text=strip_bullet(others[0].text), skill=skill)
    listed = [line for line in lines if line.section == "skills"]
    if listed:
        return "listed", PrimaryEvidence(section="skills", text=strip_bullet(listed[0].text), skill=skill)
    return "none", None


def _choose(matched: MatchedSkill, lines: list[EvidenceRef], profile: StructuredProfile):
    """Strength and line for a matched skill, by its provenance (an accepted suggestion quotes its source)."""
    if matched.provenance == SkillProvenance.CANDIDATE_ADDED:
        return "none", None
    if matched.provenance == SkillProvenance.INFERRED_ACCEPTED:
        best = ("none", None)
        for source in matched.inferred_from:
            source_lines = [line for line in lines if _names(strip_bullet(line.text), source, line.section)]
            choice = _select(source, source_lines, profile)
            if _STRENGTH_ORDER.index(choice[0]) < _STRENGTH_ORDER.index(best[0]):
                best = choice
        return best
    return _select(matched.candidate_skill, lines, profile)


_WHERE = {"summary": "your summary", "certifications": "your certifications", "header": "the top of your resume"}


def _evidence_phrase(strength: str, primary: PrimaryEvidence | None) -> str | None:
    """Where the line is, and the line: "appears in your project X ("…")"."""
    if primary is None:
        return None
    quote = f'("{primary.text}")'
    if strength == "work":
        if primary.section == "experience":
            place = ("your experience" if primary.entry_label == "An experience entry"
                     else f"your experience as {primary.entry_label}")
        else:
            place = "a project" if primary.entry_label == "A project" else f"your project {primary.entry_label}"
        return f"appears in {place} {quote}"
    if strength == "mentioned":
        where = _WHERE.get(primary.section, "your resume")
        return f"named in {where} {quote}, not in any experience or project entry"
    return f"listed in your Skills section only {quote}"


def _provenance_phrase(matched: MatchedSkill, strength: str, primary: PrimaryEvidence | None) -> str:
    """How the candidate's own skill is known, with the line that shows it."""
    if matched.provenance == SkillProvenance.EXPLICIT:
        return (_evidence_phrase(strength, primary)
                or "an explicit skill in your profile, but no supporting resume line was stored")
    if matched.provenance == SkillProvenance.INFERRED_ACCEPTED:
        source = f" from {_list(matched.inferred_from)}" if matched.inferred_from else ""
        reason = f" ({matched.reason.rstrip('.')})" if matched.reason else ""
        text = f"suggested{source}{reason} and accepted by you"
        phrase = _evidence_phrase(strength, primary)
        return text + (f"; {primary.skill} {phrase}" if phrase else "")
    return "added by you during profile review; it was not taken from your resume"


def _skill(matched: MatchedSkill, profile: StructuredProfile) -> SkillExplanation:
    evidence = _resume_lines(matched.evidence, profile)
    strength, primary = _choose(matched, evidence, profile)
    supporting = _supporting_entries(profile, matched.candidate_skill)
    name = matched.skill
    related = matched.match_type == "related"
    if related:
        statement = (f"{name}: related skill found: {matched.candidate_skill}, "
                     f"{_provenance_phrase(matched, strength, primary)}. Counts as half a match.")
        if matched.pending_suggestion:
            statement += (f" {name} itself was suggested from your resume but not accepted; "
                          "accepting it would count it in full.")
    else:
        statement = f"{name}: {_provenance_phrase(matched, strength, primary)}."
    quoted = primary.entry_id if primary else None
    resume_entries = [e for e in supporting if e.origin == Origin.EXTRACTED and not e.edited and e.entry_id != quoted]
    own_entries = [e for e in supporting if e.origin == Origin.CANDIDATE or e.edited]
    if resume_entries:
        statement += f" Also in: {_list(e.label for e in resume_entries)}."
    if own_entries:
        statement += f" Also in entries you added or edited: {_list(e.label for e in own_entries)}."
    labels = RELATED_PROVENANCE_LABELS if related else PROVENANCE_LABELS
    return SkillExplanation(
        skill=name, candidate_skill=matched.candidate_skill, provenance=matched.provenance,
        provenance_label=labels[matched.provenance], match_type=matched.match_type, credit=matched.credit,
        resume_evidence=evidence,
        supporting_entries=supporting, inferred_from=matched.inferred_from,
        inference_reason=matched.reason, evidence_available=bool(primary or supporting),
        statement=statement, evidence_strength=strength, primary_evidence=primary,
    )


def _skill_statements(kind: str, matched: list[MatchedSkill], missing: list[str],
                      coverage: float | None) -> list[str]:
    total = len(matched) + len(missing)
    if total == 0:
        return [f"This job lists no {kind} skills."]
    names = _list(m.skill if m.match_type == "exact" else f"{m.skill} (via {m.candidate_skill})" for m in matched)
    if any(m.match_type == "related" for m in matched):
        head = (f"You match {len(matched)} of {total} {kind} skills ({_fmt(coverage or 0)}% coverage; "
                "a related skill counts as half)")
    else:
        head = f"You have {len(matched)} of {total} {kind} skills ({_fmt(coverage or 0)}% coverage)"
    lines = [head + (f": {names}." if matched else ".")]
    if missing:
        lines.append(f"Missing {kind} skills (not found in your confirmed profile): {_list(missing)}.")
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
        matched_required = [_skill(m, profile) for m in r.matched_required]
        matched_preferred = [_skill(m, profile) for m in r.matched_preferred]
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
