"""Match explanations: skill evidence, provenance, gaps, grounding (no fabrication) and determinism."""

import re
from types import SimpleNamespace

import pytest

from app.modules.ai.explanations.service import EXPLANATION_VERSION, explain
from app.modules.ai.ranking.service import combine, rank_jobs
from app.modules.ai.similarity.service import SemanticSimilarity
from app.modules.ai.skill_matching.service import match_skills
from app.modules.profiles.schemas import (
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    StructuredProfile,
)
from app.modules.resumes.parsing.schemas import Evidence

MODEL = "all-MiniLM-L6-v2@1110a243fdf4"
JAVA_LINE = "Languages: Java, SQL"


def candidate() -> StructuredProfile:
    return StructuredProfile(
        skills=[
            ProfileSkill(name="Java", provenance="explicit", evidence=[Evidence(section="skills", text=JAVA_LINE)]),
            ProfileSkill(name="SQL", provenance="explicit", evidence=[Evidence(section="skills", text=JAVA_LINE)]),
            ProfileSkill(name="Spring Boot", provenance="explicit"),  # no stored evidence, no entry
            ProfileSkill(name="Docker", provenance="candidate_added"),
            ProfileSkill(name="PostgreSQL", provenance="inferred_accepted", inferred_from=["SQL"],
                         reason="PostgreSQL is a SQL database."),
            ProfileSkill(name="JavaScript", provenance="inferred", inferred_from=["React"],
                         reason="React is a JavaScript library."),
            ProfileSkill(name="React", provenance="explicit"),
        ],
        experience=[ProfileExperience(id="exp-1", origin="extracted", title="Backend Intern", organization="Acme",
                                      description=["Built REST services in Java with PostgreSQL."],
                                      skills=["Java"])],
        projects=[ProfileProject(id="proj-1", origin="extracted", name="Shop App",
                                 description=["An online shop."], technologies=["React"])],
    )


def job(job_id, title="Java Backend Developer", description="Build Java services backed by SQL databases.",
        required=(), preferred=()):
    return SimpleNamespace(id=job_id, title=title, description=description,
                           skills=[SimpleNamespace(name=n, importance="required") for n in required]
                           + [SimpleNamespace(name=n, importance="preferred") for n in preferred])


def run(jobs_and_cosines, profile=None):
    profile = profile or candidate()
    jobs = {j.id: j for j, _ in jobs_and_cosines}
    ranked = rank_jobs(combine(j.id, SemanticSimilarity(cosine, MODEL), match_skills(profile, j))
                       for j, cosine in jobs_and_cosines)
    return ranked, explain(ranked, profile, jobs), profile


def one(listing, cosine=0.6):
    ranked, explanations, profile = run([(listing, cosine)])
    return explanations[listing.id], ranked[0], profile


def skill(explanation, name):
    return next(s for s in explanation.matched_required + explanation.matched_preferred if s.skill == name)


# ---------- matched, missing and preferred skills ----------

def test_matched_required_skill_quotes_resume_evidence():
    e, _, _ = one(job("j1", required=["Java", "SQL"]))
    java = skill(e, "Java")
    assert java.provenance == "explicit" and java.provenance_label.startswith("Explicit")
    assert [r.text for r in java.resume_evidence] == [JAVA_LINE]
    assert [r.label for r in java.supporting_entries] == ["Backend Intern at Acme"]
    assert java.evidence_available
    # The experience line names Java, so it is quoted instead of the skills list (explanation-3).
    assert java.evidence_strength == "work" and java.primary_evidence.entry_id == "exp-1"
    assert java.statement == ('Java: appears in your experience as Backend Intern at Acme '
                              '("Built REST services in Java with PostgreSQL.").')
    sql = skill(e, "SQL")
    assert sql.evidence_strength == "listed"
    assert sql.statement == f'SQL: listed in your Skills section only ("{JAVA_LINE}").'
    assert "You have 2 of 2 required skills (100.0% coverage): Java and SQL." in e.statements


def test_missing_required_skills_are_listed():
    e, ranked, _ = one(job("j1", required=["Java", "Kubernetes", "AWS"]))
    assert e.missing_required == ["Kubernetes", "AWS"] == ranked.missing_required
    assert "You have 1 of 3 required skills (33.3% coverage): Java." in e.statements
    assert "Missing required skills (not found in your confirmed profile): Kubernetes and AWS." in e.statements


def test_preferred_skill_matches():
    e, _, _ = one(job("j1", required=["Java"], preferred=["Docker", "Redis"]))
    assert [s.skill for s in e.matched_preferred] == ["Docker"]
    assert e.missing_preferred == ["Redis"]
    assert "You have 1 of 2 preferred skills (50.0% coverage): Docker." in e.statements
    assert "Missing preferred skills (not found in your confirmed profile): Redis." in e.statements


def test_job_without_preferred_or_any_skills():
    e, _, _ = one(job("j1", required=["Java"]))
    assert "This job lists no preferred skills." in e.statements
    e, _, _ = one(job("j2"))
    assert not e.skill_component_available and e.skill_component.score is None
    assert "This job lists no skills, so its score is the semantic similarity alone (60.0/100)." in e.statements


# ---------- evidence and provenance ----------

def test_missing_resume_evidence_is_stated_not_invented():
    e, _, _ = one(job("j1", required=["Spring Boot"]))
    spring = skill(e, "Spring Boot")
    assert spring.resume_evidence == [] and spring.supporting_entries == []
    assert not spring.evidence_available
    assert spring.statement == "Spring Boot: an explicit skill in your profile, but no supporting resume line was stored."


def test_candidate_added_skill_is_labelled():
    docker = skill(one(job("j1", required=["Docker"]))[0], "Docker")
    assert docker.provenance == "candidate_added" and docker.resume_evidence == []
    assert docker.statement == "Docker: added by you during profile review; it was not taken from your resume."


def test_accepted_inferred_skill_shows_its_source_and_reason():
    pg = skill(one(job("j1", required=["PostgreSQL"]))[0], "PostgreSQL")
    assert pg.provenance == "inferred_accepted" and pg.provenance_label == "Inferred, accepted by you"
    assert pg.inferred_from == ["SQL"] and pg.inference_reason == "PostgreSQL is a SQL database."
    assert pg.statement.startswith("PostgreSQL: suggested from SQL (PostgreSQL is a SQL database) and accepted by you.")
    assert [r.label for r in pg.supporting_entries] == ["Backend Intern at Acme"]  # mentioned in its description


def test_unaccepted_inferred_skill_is_never_presented_as_a_skill():
    e, _, _ = one(job("j1", required=["JavaScript", "React"]))
    assert [s.skill for s in e.matched_required] == ["React"]
    assert e.missing_required == ["JavaScript"] and e.unconfirmed_inferred == ["JavaScript"]
    claims = [line for line in e.statements if "JavaScript" in line]
    assert claims == ["Missing required skills (not found in your confirmed profile): JavaScript.",
                      "JavaScript was suggested from your resume but not accepted, so not counted. "
                      "You can review suggestions in your profile."]
    project = skill(e, "React").supporting_entries
    assert [r.label for r in project] == ["Shop App"]


# ---------- grounding: nothing fabricated ----------

FORBIDDEN = re.compile(r"\b(probabilit(y|ies) of being (hired|selected)|chance|odds|likely to be hired|"
                       r"course|tutorial|you should learn|recommend(ed)? (that )?you)\b", re.I)


@pytest.mark.parametrize("listing", [
    job("a", required=["Java", "SQL", "Kubernetes"], preferred=["Docker", "PostgreSQL", "Redis"]),
    job("b", title="Frontend Developer", description="Build React interfaces in JavaScript and CSS.",
        required=["JavaScript", "React"], preferred=["CSS"]),
    job("c", title="Graduate Trainee", description="Join our training programme for new graduates."),
])
def test_explanations_contain_only_grounded_information(listing):
    e, ranked, profile = one(listing)
    profile_evidence = {ev.text for s in profile.skills for ev in s.evidence}
    # Quotes may also be description lines of entries taken from the resume.
    resume_lines = profile_evidence | {line for e in [*profile.experience, *profile.projects]
                                       if e.origin == "extracted" and not e.edited for line in e.description}
    profile_skill_keys = {s.name.lower() for s in profile.skills if s.provenance != "inferred"}
    job_skill_names = {s.name for s in listing.skills}
    labels = {"Backend Intern at Acme", "Shop App"}
    entry_ids = {"exp-1", "proj-1"}

    for s in e.matched_required + e.matched_preferred:
        assert s.skill in job_skill_names and s.candidate_skill.lower() in profile_skill_keys
        assert {r.text for r in s.resume_evidence} <= profile_evidence
        assert {r.label for r in s.supporting_entries} <= labels
        assert {r.entry_id for r in s.supporting_entries} <= entry_ids
    assert set(e.missing_required + e.missing_preferred) <= job_skill_names
    job_text = f"{listing.title} {listing.description}".lower()
    for term in e.semantic.shared_terms:
        assert term.lower() in job_text  # really written in the job
    for line in e.statements:
        for quote in re.findall(r'"([^"]+)"', line):
            assert quote in resume_lines  # every quotation is a real resume line
        if line != e.score_meaning:
            assert not FORBIDDEN.search(line), line
    assert e.score_meaning == "Relevance to the candidate's profile, not a probability of being hired."


def test_shared_terms_come_from_both_texts():
    e, _, _ = one(job("j1", description="Work with Java, SQL, Kubernetes and Terraform daily.", required=["Java"]))
    assert e.semantic.shared_terms == ["Java", "SQL"]  # Kubernetes/Terraform are not in the profile
    assert "Both mention Java and SQL." in e.semantic.statement
    assert "cannot be broken down exactly" in e.semantic.statement


# ---------- scores, ranking and ties ----------

def test_score_breakdown_adds_up_to_the_hybrid_score():
    e, ranked, _ = one(job("j1", required=["Java", "Kubernetes"], preferred=["Docker"]), cosine=0.73)
    assert e.semantic_component.weight == 0.60 and e.skill_component.weight == 0.40
    assert e.semantic_component.contribution + e.skill_component.contribution == pytest.approx(ranked.hybrid_score, abs=0.01)
    assert e.ranking.hybrid_score == round(ranked.hybrid_score, 2)
    assert e.summary == f"Ranked 1 of 1 jobs in this run, with a relevance score of {ranked.hybrid_score:.1f}/100."


def test_ranking_and_semantic_rank_are_explained():
    ranked, explanations, _ = run([(job("low", required=["Java"]), 0.9),        # high semantic, full skills
                                    (job("high", required=["Java"]), 0.95),
                                    (job("none", required=["Rust"]), 0.99)])     # best semantic, no skills
    order = [r.job_id for r in ranked]
    assert order == ["high", "low", "none"]
    assert explanations["none"].semantic.rank_in_run == 1
    assert explanations["none"].ranking.rank == 3
    assert explanations["high"].ranking.statement.startswith("Ranked 1 of 3 jobs")


def test_tie_break_is_explained():
    ranked, explanations, _ = run([(job("a", required=["Java", "Kubernetes"]), 0.5),  # skill 50, 1 missing
                                    (job("b", preferred=["Java", "Kubernetes"]), 0.5)])  # skill 50, 0 missing
    assert [r.job_id for r in ranked] == ["b", "a"]
    b, a = explanations["b"].ranking, explanations["a"].ranking
    assert b.tied_with_ranks == [2] and b.tie_break == "fewer missing required skills"
    assert "placed above it by fewer missing required skills" in b.statement
    assert "placed below it by fewer missing required skills" in a.statement


def test_explanations_are_deterministic_and_versioned():
    listing = job("j1", required=["Java", "AWS"], preferred=["Docker"])
    first, second = one(listing)[0], one(listing)[0]
    assert first == second
    assert first.version == EXPLANATION_VERSION
