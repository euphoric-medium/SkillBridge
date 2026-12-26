"""explanation-3 evidence selection: the golden set, the selection rules, and old stored results."""

from types import SimpleNamespace

import pytest

from app.modules.ai.explanations.service import MatchExplanation, explain
from app.modules.ai.ranking.service import combine, rank_jobs
from app.modules.ai.similarity.service import SemanticSimilarity
from app.modules.ai.skill_matching.service import match_skills
from app.modules.profiles.schemas import (
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    ProfileValue,
    StructuredProfile,
)
from app.modules.resumes.parsing.schemas import Evidence
from evaluation.quality_audit.evidence_eval import check, check_boundary, explain_case
from evaluation.quality_audit.evidence_gold_boundary import CASES as BOUNDARY_CASES
from evaluation.quality_audit.evidence_gold import CASES


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_golden_set(case):
    assert check(case, explain_case(case)) == []


def _explain(profile, skill):
    job = SimpleNamespace(id="j", title="Job", description="",
                          skills=[SimpleNamespace(name=skill, importance="required")])
    ranked = rank_jobs([combine(job.id, SemanticSimilarity(0.5, "m@1"), match_skills(profile, job))])
    return explain(ranked, profile, {job.id: job})["j"].matched_required[0]


def _explicit(name, line, section="skills"):
    return ProfileSkill(name=name, provenance="explicit", evidence=[Evidence(section=section, text=line)])


def _exp(description, **kw):
    return ProfileExperience(id=kw.pop("id", "e1"), origin=kw.pop("origin", "extracted"), title="Analyst",
                             organization="Acme", description=description, **kw)


@pytest.mark.parametrize("skill", ["Go", "C", "R"])
def test_short_names_are_never_found_in_prose(skill):
    profile = StructuredProfile(skills=[_explicit(skill, f"Skills: {skill}, SQL")],
                                experience=[_exp([f"Go to market with C and R reports for {skill} users."])])
    s = _explain(profile, skill)
    assert s.evidence_strength == "listed" and s.primary_evidence.section == "skills"


def test_ambiguous_skills_need_their_exact_spelling_in_prose():
    profile = StructuredProfile(skills=[_explicit("Excel", "Skills: Excel")],
                                experience=[_exp(["I excel at teamwork."]),
                                            _exp(["Built reports in Excel."], id="e2")])
    s = _explain(profile, "Excel")
    assert s.evidence_strength == "work" and s.primary_evidence.text == "Built reports in Excel."


def test_experience_is_preferred_to_projects_and_skills():
    profile = StructuredProfile(
        skills=[_explicit("Docker", "Skills: Docker")],
        projects=[ProfileProject(id="p1", origin="extracted", name="Lab", description=["Docker lab."])],
        experience=[_exp(["Shipped services with Docker."])])
    s = _explain(profile, "Docker")
    assert (s.primary_evidence.section, s.primary_evidence.entry_id) == ("experience", "e1")
    assert s.statement.endswith("Also in: Lab.")


def test_a_summary_the_candidate_wrote_is_not_quoted():
    profile = StructuredProfile(skills=[_explicit("Docker", "Skills: Docker")],
                                summary=ProfileValue(value="I love Docker.", origin="candidate"))
    s = _explain(profile, "Docker")
    assert s.evidence_strength == "listed"


def test_entries_the_candidate_added_are_named_as_theirs():
    profile = StructuredProfile(skills=[_explicit("Docker", "Skills: Docker")],
                                experience=[_exp(["Ran Docker at home."], origin="candidate")])
    s = _explain(profile, "Docker")
    assert s.evidence_strength == "listed"
    assert s.supporting_entries[0].origin == "candidate"
    assert s.statement.endswith("Also in entries you added or edited: Analyst at Acme.")


def test_a_line_from_a_deleted_entry_is_only_mentioned():
    # The stored line is real resume text, but no entry holds it any more.
    profile = StructuredProfile(skills=[ProfileSkill(name="Docker", provenance="explicit", evidence=[
        Evidence(section="experience", text="• Shipped services with Docker."),
        Evidence(section="skills", text="Skills: Docker")])])
    s = _explain(profile, "Docker")
    assert s.evidence_strength == "mentioned" and s.primary_evidence.text == "Shipped services with Docker."


def test_an_explicit_skill_without_lines_says_so():
    s = _explain(StructuredProfile(skills=[ProfileSkill(name="Docker", provenance="explicit")]), "Docker")
    assert s.evidence_strength == "none" and s.primary_evidence is None and not s.evidence_available
    assert "no supporting resume line was stored" in s.statement


def test_an_accepted_suggestion_without_a_source_line_quotes_nothing():
    profile = StructuredProfile(skills=[ProfileSkill(name="SQL", provenance="inferred_accepted",
                                                     inferred_from=["PostgreSQL"], reason="Queried with SQL.")])
    s = _explain(profile, "SQL")
    assert s.evidence_strength == "none" and s.statement == (
        "SQL: suggested from PostgreSQL (Queried with SQL) and accepted by you.")


def test_explanation_2_results_still_load():
    stored = {
        "skill": "Java", "candidate_skill": "Java", "provenance": "explicit",
        "provenance_label": "Explicit: written in your resume", "resume_evidence": [{"section": "skills", "text": "Java"}],
        "supporting_entries": [{"section": "experience", "entry_id": "e1", "label": "Intern at Acme"}],
        "inferred_from": [], "inference_reason": None, "evidence_available": True,
        "statement": 'Java: written in your resume ("Java").'}
    from app.modules.ai.explanations.service import SkillExplanation
    s = SkillExplanation.model_validate(stored)
    assert s.evidence_strength is None and s.primary_evidence is None
    assert s.supporting_entries[0].origin == "extracted" and not s.supporting_entries[0].edited
    assert "primary_evidence" in MatchExplanation.model_json_schema()["$defs"]["SkillExplanation"]["properties"]


@pytest.mark.parametrize("case", BOUNDARY_CASES, ids=[c.id for c in BOUNDARY_CASES])
def test_boundary_golden_set(case):
    assert check_boundary(case) == []


def test_git_is_not_found_in_github():
    profile = StructuredProfile(skills=[_explicit("Git", "Skills: Git")],
                                experience=[_exp(["Wrote GitHub Actions workflows and GitHub Pages sites."])])
    s = _explain(profile, "Git")
    assert s.evidence_strength == "listed" and not s.supporting_entries
