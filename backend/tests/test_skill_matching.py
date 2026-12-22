"""Skill matching: normalisation, provenance rules, scoring formula and edge cases."""

import itertools
from types import SimpleNamespace

import pytest

from app.modules.ai.skill_matching.service import (
    PREFERRED_WEIGHT,
    REQUIRED_WEIGHT,
    SKILLS_ALGORITHM_VERSION,
    SkillMatchInputError,
    match_skills,
    overall_score,
)
from app.modules.jobs.models import Job, JobSkill
from app.modules.jobs.sample_jobs import SAMPLE_JOBS
from app.modules.jobs.schemas import JobSkillOut
from app.modules.profiles.schemas import ProfileSkill, StructuredProfile
from app.modules.resumes.parsing.schemas import Evidence


def profile(*skills) -> StructuredProfile:
    """skills: "Name" (explicit) or ("Name", provenance)."""
    items = [s if isinstance(s, tuple) else (s, "explicit") for s in skills]
    return StructuredProfile(skills=[ProfileSkill(name=n, provenance=p) for n, p in items])


def job(required=(), preferred=()):
    return SimpleNamespace(skills=[SimpleNamespace(name=n, importance="required") for n in required]
                           + [SimpleNamespace(name=n, importance="preferred") for n in preferred])


def names(matched):
    return [m.skill for m in matched]


# ---------- normalisation ----------

def test_case_whitespace_and_aliases_are_ignored():
    result = match_skills(profile("  PYTHON ", "reactjs", "postgres", "node   js"),
                          job(["Python", "React"], ["PostgreSQL", "Node.js"]))
    assert names(result.matched_required) == ["Python", "React"]
    assert names(result.matched_preferred) == ["PostgreSQL", "Node.js"]
    assert result.matched_required[0].candidate_skill == "  PYTHON "  # the candidate's own wording is kept
    assert result.missing_required == result.missing_preferred == []


def test_duplicate_candidate_skills_count_once_with_strongest_source():
    result = match_skills(profile(("python", "candidate_added"), "Python", ("PYTHON", "inferred_accepted")),
                          job(["Python"]))
    assert len(result.matched_required) == 1
    assert result.matched_required[0].provenance == "explicit"


def test_duplicate_job_skills_count_once_and_required_wins():
    result = match_skills(profile(), job(["Python", "python ", "SQL"], ["SQL", "Docker", "docker"]))
    assert result.missing_required == ["Python", "SQL"]
    assert result.missing_preferred == ["Docker"]


def test_blank_skill_names_are_ignored():
    result = match_skills(profile("   ", "Python"), job(["Python", "  "], [""]))
    assert names(result.matched_required) == ["Python"]
    assert result.missing_required == [] and result.preferred_coverage is None


# ---------- provenance ----------

@pytest.mark.parametrize("provenance", ["explicit", "inferred_accepted", "candidate_added"])
def test_counted_provenances_match_and_are_preserved(provenance):
    result = match_skills(profile(("Docker", provenance)), job(["Docker"]))
    assert result.matched_required[0].provenance == provenance
    assert result.required_coverage == 1.0


def test_unaccepted_inferred_skills_never_count():
    result = match_skills(profile("Python", ("Docker", "inferred"), ("Flask", "inferred")),
                          job(["Python", "Docker"], ["Flask", "Redis"]))
    assert names(result.matched_required) == ["Python"]
    assert result.missing_required == ["Docker"]
    assert result.matched_preferred == [] and result.missing_preferred == ["Flask", "Redis"]
    assert result.unconfirmed_inferred == ["Docker", "Flask"]  # shown for review, not counted
    assert result.required_coverage == 0.5 and result.preferred_coverage == 0.0


def test_inferred_duplicate_of_a_counted_skill_is_not_reported_as_unconfirmed():
    result = match_skills(profile(("Docker", "inferred"), ("docker", "candidate_added")), job(["Docker"]))
    assert result.matched_required[0].provenance == "candidate_added"
    assert result.unconfirmed_inferred == []


def test_evidence_and_inference_source_are_carried_over():
    evidence = Evidence(section="skills", text="Skills: Python, Docker")
    skills = [ProfileSkill(name="Python", provenance="explicit", evidence=[evidence]),
              ProfileSkill(name="SQL", provenance="inferred_accepted", inferred_from=["PostgreSQL"],
                           reason="PostgreSQL is a SQL database.")]
    result = match_skills(StructuredProfile(skills=skills), job(["Python", "SQL"]))
    python, sql = result.matched_required
    assert python.evidence == [evidence] and python.inferred_from == []
    assert sql.provenance == "inferred_accepted" and sql.inferred_from == ["PostgreSQL"]


# ---------- scoring ----------

def test_weights_are_documented_and_favour_required():
    assert REQUIRED_WEIGHT + PREFERRED_WEIGHT == pytest.approx(1.0)
    assert REQUIRED_WEIGHT > PREFERRED_WEIGHT
    assert "0.70" in SKILLS_ALGORITHM_VERSION and "uncalibrated" in SKILLS_ALGORITHM_VERSION
    assert match_skills(profile(), job(["A"])).algorithm_version == SKILLS_ALGORITHM_VERSION


@pytest.mark.parametrize(("candidate", "required_cov", "preferred_cov", "overall"), [
    (["Python", "SQL", "Git", "REST APIs", "Docker", "AWS"], 1.0, 1.0, 1.0),
    (["Python", "SQL", "Git", "Docker", "AWS"], 0.75, 1.0, 0.825),  # 0.70*0.75 + 0.30*1
    ([], 0.0, 0.0, 0.0),
    (["Python", "SQL"], 0.5, 0.0, 0.35),           # 0.70*0.5 + 0.30*0
    (["Python", "Docker"], 0.25, 0.5, 0.325),      # 0.70*0.25 + 0.30*0.5
    (["Python", "SQL", "Git", "REST APIs"], 1.0, 0.0, 0.70),
    (["Docker", "AWS"], 0.0, 1.0, 0.30),
])
def test_formula(candidate, required_cov, preferred_cov, overall):
    result = match_skills(profile(*candidate), job(["Python", "SQL", "Git", "REST APIs"], ["Docker", "AWS"]))
    assert result.required_coverage == pytest.approx(required_cov)
    assert result.preferred_coverage == pytest.approx(preferred_cov)
    assert result.overall == pytest.approx(overall)


@pytest.mark.parametrize(("n_required", "n_preferred"), [(1, 10), (5, 1), (3, 3), (1, 1)])
def test_all_required_beats_all_preferred_whatever_the_counts(n_required, n_preferred):
    """PRD AC-MAT-12(a): all else equal, matching every required skill scores higher."""
    required = [f"req-skill-{i}" for i in range(n_required)]
    preferred = [f"pref-skill-{i}" for i in range(n_preferred)]
    listing = job(required, preferred)
    all_required = match_skills(profile(*required), listing)
    all_preferred = match_skills(profile(*preferred), listing)
    assert all_required.overall == pytest.approx(0.70)
    assert all_preferred.overall == pytest.approx(0.30)
    assert all_required.overall > all_preferred.overall


def test_adding_a_matching_skill_never_lowers_the_score():
    listing = job(["A1", "A2", "A3"], ["B1", "B2"])
    pool = ["A1", "A2", "A3", "B1", "B2", "Unrelated"]
    for size in range(len(pool)):
        for combo in itertools.combinations(pool, size):
            before = match_skills(profile(*combo), listing).overall
            for extra in set(pool) - set(combo):
                assert match_skills(profile(*combo, extra), listing).overall >= before


def test_score_is_between_zero_and_one_and_deterministic():
    listing = job(["Python", "SQL", "Git"], ["Docker"])
    candidate = profile("Python", "Docker", "Excel")
    first, second = match_skills(candidate, listing), match_skills(candidate, listing)
    assert first == second
    assert 0.0 <= first.overall <= 1.0


# ---------- jobs without one or both kinds of skill ----------

def test_job_with_only_required_skills():
    result = match_skills(profile("Python"), job(["Python", "SQL"]))
    assert result.preferred_coverage is None
    assert result.overall == result.required_coverage == 0.5


def test_job_with_only_preferred_skills():
    result = match_skills(profile("Docker"), job(preferred=["Docker", "AWS"]))
    assert result.required_coverage is None
    assert result.overall == result.preferred_coverage == 0.5


def test_job_with_no_skills_has_no_skill_score():
    result = match_skills(profile("Python"), job())
    assert result.required_coverage is None and result.preferred_coverage is None
    assert result.overall is None and not result.has_skill_requirements
    assert result.matched_required == result.missing_required == []
    assert result.matched_preferred == result.missing_preferred == result.unconfirmed_inferred == []


def test_overall_score_helper_edge_cases():
    assert overall_score(None, None) is None
    assert overall_score(1.0, None) == 1.0
    assert overall_score(None, 0.25) == 0.25
    assert overall_score(0.0, 0.0) == 0.0


# ---------- inputs ----------

def test_works_with_job_rows_and_api_schemas():
    row = Job(skills=[JobSkill(name="Python", importance="required"),
                      JobSkill(name="Docker", importance="preferred")])
    schema = SimpleNamespace(skills=[JobSkillOut(name="Python", normalized_name="python", importance="required"),
                                     JobSkillOut(name="Docker", normalized_name="docker", importance="preferred")])
    for listing in (row, schema):
        result = match_skills(profile("python"), listing)
        assert names(result.matched_required) == ["Python"] and result.missing_preferred == ["Docker"]


def test_sample_job_end_to_end():
    sample = SAMPLE_JOBS[0]  # Python Developer: Python, REST APIs, SQL, Git | FastAPI, PostgreSQL, Docker
    listing = SimpleNamespace(skills=[SimpleNamespace(**s) for s in sample["skills"]])
    result = match_skills(profile("Python", "SQL", "git", ("Docker", "candidate_added"), ("FastAPI", "inferred")),
                          listing)
    assert names(result.matched_required) == ["Python", "SQL", "Git"]
    assert result.missing_required == ["REST APIs"]
    assert names(result.matched_preferred) == ["Docker"]
    assert result.missing_preferred == ["FastAPI", "PostgreSQL"]
    assert result.unconfirmed_inferred == ["FastAPI"]
    assert result.overall == pytest.approx(0.70 * 3 / 4 + 0.30 * 1 / 3)


@pytest.mark.parametrize("bad_profile", [None, "Python", {"skills": []}, [ProfileSkill(name="Python", provenance="explicit")]])
def test_invalid_profile_rejected(bad_profile):
    with pytest.raises(SkillMatchInputError):
        match_skills(bad_profile, job(["Python"]))


@pytest.mark.parametrize("bad_job", [
    None,
    SimpleNamespace(),
    SimpleNamespace(skills="Python"),
    SimpleNamespace(skills=None),
    SimpleNamespace(skills=[SimpleNamespace(name="Python", importance="essential")]),
    SimpleNamespace(skills=[SimpleNamespace(name="Python")]),
])
def test_invalid_job_rejected(bad_job):
    with pytest.raises(SkillMatchInputError):
        match_skills(profile("Python"), bad_job)


def test_required_wins_even_when_preferred_is_listed_first():
    listing = SimpleNamespace(skills=[SimpleNamespace(name="SQL", importance="preferred"),
                                      SimpleNamespace(name="sql", importance="required")])
    result = match_skills(profile("SQL"), listing)
    assert names(result.matched_required) == ["sql"] and result.matched_preferred == []
    assert result.preferred_coverage is None and result.overall == 1.0
