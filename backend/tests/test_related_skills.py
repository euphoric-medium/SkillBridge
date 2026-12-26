"""Related-skill matching (skills-2): the relation map, partial credit, provenance and explanations."""

from types import SimpleNamespace

import pytest

from app.modules.ai.explanations.service import explain
from app.modules.ai.ranking.service import combine, rank_jobs
from app.modules.ai.similarity.service import SemanticSimilarity
from app.modules.ai.skill_matching.service import (
    PREFERRED_WEIGHT,
    RELATED_CREDIT,
    REQUIRED_WEIGHT,
    MatchedSkill,
    match_skills,
)
from app.modules.matching.schemas import MatchResultOut
from app.modules.profiles.schemas import ProfileExperience, ProfileSkill, StructuredProfile
from app.modules.resumes.parsing.schemas import Evidence
from app.modules.resumes.parsing.skill_catalog import RELATED_SKILLS, SKILLS, canonical_skill, related_source_keys

MODEL = "all-MiniLM-L6-v2@1110a243fdf4"

# The nine approved relations: candidate skill -> job skill it counts towards.
APPROVED = [
    ("PostgreSQL", "SQL"), ("MySQL", "SQL"), ("Spring Boot", "Spring"), ("Jenkins", "CI/CD"),
    ("GitHub Actions", "CI/CD"), ("Deep Learning", "Machine Learning"), ("TensorFlow", "Machine Learning"),
    ("Keras", "Machine Learning"), ("TypeScript", "JavaScript"),
]


def profile(*skills, experience=()) -> StructuredProfile:
    """skills: "Name" (explicit) or ("Name", provenance) or a ProfileSkill."""
    items = []
    for s in skills:
        if isinstance(s, ProfileSkill):
            items.append(s)
        else:
            name, provenance = s if isinstance(s, tuple) else (s, "explicit")
            items.append(ProfileSkill(name=name, provenance=provenance))
    return StructuredProfile(skills=items, experience=list(experience))


def job(required=(), preferred=(), job_id="j1"):
    return SimpleNamespace(id=job_id, title="A job", description="Work on software.",
                           skills=[SimpleNamespace(name=n, importance="required") for n in required]
                           + [SimpleNamespace(name=n, importance="preferred") for n in preferred])


def explained(prof, listing, cosine=0.5):
    ranked = rank_jobs([combine(listing.id, SemanticSimilarity(cosine, MODEL), match_skills(prof, listing))])
    return explain(ranked, prof, {listing.id: listing})[listing.id], ranked[0]


# ---------- the map itself ----------

def test_the_map_holds_exactly_the_approved_relations():
    pairs = sorted((source, target) for target, sources in RELATED_SKILLS.items() for source in sources)
    assert pairs == sorted(APPROVED)


def test_every_name_in_the_map_is_a_canonical_taxonomy_skill():
    for target, sources in RELATED_SKILLS.items():
        for name in (target, *sources):
            assert name in SKILLS and canonical_skill(name) == name, name


def test_the_map_has_no_duplicates_self_relations_or_two_way_pairs():
    pairs = [(source, target) for target, sources in RELATED_SKILLS.items() for source in sources]
    assert len(pairs) == len(set(pairs))
    assert all(source != target for source, target in pairs)
    assert not any((target, source) in pairs for source, target in pairs)
    assert not set(RELATED_SKILLS) & {source for source, _ in pairs}  # no chains (A -> B -> C)


def test_aliases_reach_the_map():
    assert related_source_keys("sql") == ("postgresql", "mysql")
    assert related_source_keys("  continuous integration ") == ("jenkins", "github actions")
    assert related_source_keys("ML") == ("deep learning", "tensorflow", "keras")
    assert related_source_keys("Python") == ()


# ---------- every relation, required and preferred ----------

@pytest.mark.parametrize(("source", "target"), APPROVED)
def test_each_relation_gives_half_credit_and_keeps_the_source(source, target):
    result = match_skills(profile(source), job(required=[target]))

    assert result.missing_required == []
    [m] = result.matched_required
    assert (m.skill, m.candidate_skill, m.provenance) == (target, source, "explicit")
    assert (m.match_type, m.credit) == ("related", RELATED_CREDIT)
    assert result.required_coverage == pytest.approx(0.5)
    assert result.overall == pytest.approx(0.5)


@pytest.mark.parametrize(("source", "target"), APPROVED)
def test_relations_work_one_way_only(source, target):
    result = match_skills(profile(target), job(required=[source]))
    assert result.matched_required == [] and result.missing_required == [source]


@pytest.mark.parametrize(("source", "target"), APPROVED)
def test_each_relation_also_covers_preferred_skills(source, target):
    result = match_skills(profile(source), job(required=["Python"], preferred=[target]))
    assert result.missing_required == ["Python"]
    assert [m.match_type for m in result.matched_preferred] == ["related"]
    assert result.preferred_coverage == pytest.approx(0.5)
    assert result.overall == pytest.approx(REQUIRED_WEIGHT * 0 + PREFERRED_WEIGHT * 0.5)


def test_aliases_on_the_candidate_side_also_relate():
    result = match_skills(profile("postgres", "springboot"), job(required=["SQL", "Spring"]))
    assert [(m.skill, m.candidate_skill, m.match_type) for m in result.matched_required] == [
        ("SQL", "postgres", "related"), ("Spring", "springboot", "related")]


# ---------- exact matches and stability ----------

def test_an_exact_match_wins_over_a_related_one():
    result = match_skills(profile("PostgreSQL", "SQL"), job(required=["SQL"]))
    [m] = result.matched_required
    assert (m.candidate_skill, m.match_type, m.credit) == ("SQL", "exact", 1.0)
    assert result.required_coverage == 1.0


def test_exact_matches_are_unchanged_where_no_relation_applies():
    result = match_skills(profile("Python", "React", "Docker"),
                          job(required=["Python", "React", "AWS"], preferred=["Docker", "Redis"]))
    assert [m.match_type for m in result.matched_required + result.matched_preferred] == ["exact"] * 3
    assert result.missing_required == ["AWS"] and result.missing_preferred == ["Redis"]
    assert result.required_coverage == pytest.approx(2 / 3)
    assert result.overall == pytest.approx(0.7 * 2 / 3 + 0.3 * 0.5)


def test_no_relation_means_no_credit():
    # Neighbours that are deliberately NOT in the map.
    result = match_skills(profile("PyTorch", "SQLite", "Spring", "JavaScript", "Kubernetes"),
                          job(required=["TensorFlow", "SQL", "Spring Boot", "TypeScript", "Docker"]))
    assert result.matched_required == []
    assert result.overall == 0


def test_required_and_preferred_coverage_mix_exact_and_related():
    # Required: Java exact, SQL related, Kafka missing -> (1 + 0.5) / 3. Preferred: Spring related -> 0.5 / 1.
    result = match_skills(profile("Java", "MySQL", "Spring Boot"),
                          job(required=["Java", "SQL", "Kafka"], preferred=["Spring"]))
    assert result.required_coverage == pytest.approx(1.5 / 3)
    assert result.preferred_coverage == pytest.approx(0.5)
    assert result.overall == pytest.approx(0.7 * 0.5 + 0.3 * 0.5)


# ---------- no double counting ----------

def test_several_sources_count_once_for_one_job_skill():
    result = match_skills(profile("Jenkins", "GitHub Actions"), job(required=["CI/CD"]))
    [m] = result.matched_required
    assert m.candidate_skill == "Jenkins"  # map order breaks the tie
    assert result.required_coverage == pytest.approx(0.5)


def test_aliases_of_the_same_skill_count_once():
    result = match_skills(profile("PostgreSQL", "postgres"), job(required=["SQL", "sql"]))
    assert len(result.matched_required) == 1
    assert result.required_coverage == pytest.approx(0.5)


def test_a_skill_listed_twice_by_the_job_counts_once():
    result = match_skills(profile("TypeScript"), job(required=["JavaScript"], preferred=["javascript"]))
    assert len(result.matched_required) == 1 and result.matched_preferred == []
    assert result.preferred_coverage is None


def test_one_candidate_skill_can_cover_a_skill_and_its_general_form():
    # PostgreSQL is listed by the job (exact) and also shows SQL (related): two job skills, two credits.
    result = match_skills(profile("PostgreSQL"), job(required=["PostgreSQL", "SQL"]))
    assert [(m.skill, m.match_type) for m in result.matched_required] == [("PostgreSQL", "exact"), ("SQL", "related")]
    assert result.required_coverage == pytest.approx(1.5 / 2)


# ---------- provenance ----------

def test_an_unaccepted_inferred_source_never_counts():
    result = match_skills(profile(("PostgreSQL", "inferred")), job(required=["SQL"]))
    assert result.matched_required == [] and result.missing_required == ["SQL"]
    assert result.overall == 0


def test_an_unaccepted_inferred_target_stays_unaccepted_but_a_confirmed_source_relates():
    # SQL is only a suggestion; PostgreSQL is written in the resume.
    result = match_skills(profile("PostgreSQL", ("SQL", "inferred")), job(required=["SQL"]))
    [m] = result.matched_required
    assert (m.candidate_skill, m.provenance, m.match_type, m.pending_suggestion) == (
        "PostgreSQL", "explicit", "related", True)
    assert result.unconfirmed_inferred == []  # explained by the related match instead
    assert result.required_coverage == pytest.approx(0.5)


def test_an_unaccepted_suggestion_without_a_source_is_still_listed():
    result = match_skills(profile(("Machine Learning", "inferred")), job(required=["Machine Learning"]))
    assert result.missing_required == ["Machine Learning"]
    assert result.unconfirmed_inferred == ["Machine Learning"]


def test_accepting_the_suggestion_gives_full_credit():
    result = match_skills(profile("PostgreSQL", ("SQL", "inferred_accepted")), job(required=["SQL"]))
    [m] = result.matched_required
    assert (m.candidate_skill, m.provenance, m.match_type, m.credit) == ("SQL", "inferred_accepted", "exact", 1.0)


@pytest.mark.parametrize("provenance", ["inferred_accepted", "candidate_added"])
def test_accepted_and_added_sources_count_with_their_own_provenance(provenance):
    result = match_skills(profile(("TensorFlow", provenance)), job(required=["Machine Learning"]))
    [m] = result.matched_required
    assert (m.candidate_skill, m.provenance, m.match_type) == ("TensorFlow", provenance, "related")


def test_the_strongest_source_provenance_is_used():
    result = match_skills(profile(("Jenkins", "candidate_added"), "GitHub Actions"), job(required=["CI/CD"]))
    [m] = result.matched_required
    assert (m.candidate_skill, m.provenance) == ("GitHub Actions", "explicit")


# ---------- explanations ----------

PG_LINE = "Skills: PostgreSQL, Python"
PG_WORK = "Built reporting queries on PostgreSQL."


def test_a_related_match_is_never_described_as_written_in_the_resume():
    prof = profile(ProfileSkill(name="PostgreSQL", provenance="explicit",
                                evidence=[Evidence(section="skills", text=PG_LINE)]))
    e, _ = explained(prof, job(required=["SQL", "AWS"]))
    [sql] = e.matched_required
    assert (sql.skill, sql.candidate_skill, sql.match_type, sql.credit) == ("SQL", "PostgreSQL", "related", 0.5)
    assert sql.provenance_label == "Related skill, written in your resume"
    assert sql.statement == f'SQL: related skill found: PostgreSQL, listed in your Skills section only ("{PG_LINE}"). ' \
                            "Counts as half a match."
    assert "You match 1 of 2 required skills (25.0% coverage; a related skill counts as half): SQL (via PostgreSQL)." \
        in e.statements
    assert "Missing required skills (not found in your confirmed profile): AWS." in e.statements
    assert not any(s.startswith(("SQL: written", "SQL: appears", "SQL: listed")) for s in e.statements)


def test_a_related_match_mentions_its_pending_suggestion():
    prof = profile("PostgreSQL", ProfileSkill(name="SQL", provenance="inferred", inferred_from=["PostgreSQL"]))
    e, ranked = explained(prof, job(required=["SQL"]))
    assert e.matched_required[0].statement.endswith(
        "SQL itself was suggested from your resume but not accepted; accepting it would count it in full.")
    assert e.unconfirmed_inferred == [] and ranked.unconfirmed_inferred == []


@pytest.mark.parametrize(("provenance", "label", "phrase"), [
    ("inferred_accepted", "Related skill, inferred and accepted by you", "suggested from Keras"),
    ("candidate_added", "Related skill, added by you during profile review", "added by you during profile review"),
])
def test_related_labels_follow_the_source_provenance(provenance, label, phrase):
    source = ProfileSkill(name="TensorFlow", provenance=provenance,
                          inferred_from=["Keras"] if provenance == "inferred_accepted" else [])
    e, _ = explained(profile(source), job(required=["Machine Learning"]))
    [ml] = e.matched_required
    assert ml.provenance_label == label
    assert ml.statement.startswith(f"Machine Learning: related skill found: TensorFlow, {phrase}")


def test_exact_matches_keep_their_label():
    e, _ = explained(profile(ProfileSkill(name="React", provenance="explicit",
                                          evidence=[Evidence(section="skills", text="React, CSS")])),
                     job(required=["React"]))
    [react] = e.matched_required
    assert react.match_type == "exact" and react.provenance_label == "Explicit: written in your resume"
    assert react.statement == 'React: listed in your Skills section only ("React, CSS").'
    assert "You have 1 of 1 required skills (100.0% coverage): React." in e.statements


def test_a_work_line_is_quoted_before_the_skills_list_line():
    pg = ProfileSkill(name="PostgreSQL", provenance="explicit", evidence=[
        Evidence(section="skills", text=PG_LINE), Evidence(section="experience", text=f"• {PG_WORK}")])
    entry = ProfileExperience(id="e1", origin="extracted", title="Intern", organization="Acme",
                              description=[PG_WORK], skills=["PostgreSQL"])
    e, _ = explained(profile(pg, experience=[entry]), job(required=["PostgreSQL", "SQL"]))
    exact, related = e.matched_required
    assert [r.section for r in exact.resume_evidence] == ["experience", "skills"]  # reordered, nothing dropped
    assert exact.statement == f'PostgreSQL: appears in your experience as Intern at Acme ("{PG_WORK}").'
    assert related.statement.startswith(
        f'SQL: related skill found: PostgreSQL, appears in your experience as Intern at Acme ("{PG_WORK}")')


def test_only_the_skills_line_is_quoted_when_there_is_nothing_better():
    pg = ProfileSkill(name="PostgreSQL", provenance="explicit", evidence=[Evidence(section="skills", text=PG_LINE)])
    e, _ = explained(profile(pg), job(required=["PostgreSQL"]))
    assert e.matched_required[0].statement == f'PostgreSQL: listed in your Skills section only ("{PG_LINE}").'


def test_supporting_entries_come_from_the_source_skill():
    entry = ProfileExperience(id="e1", origin="extracted", title="Intern", organization="Acme",
                              description=["Wrote Jenkins pipelines."], skills=["Jenkins"])
    e, _ = explained(profile("Jenkins", experience=[entry]), job(required=["CI/CD"]))
    [ci] = e.matched_required
    assert [s.label for s in ci.supporting_entries] == ["Intern at Acme"]
    # The entry's own line is quoted, so it isn't named a second time.
    assert ci.statement == ('CI/CD: related skill found: Jenkins, appears in your experience as Intern at Acme '
                            '("Wrote Jenkins pipelines."). Counts as half a match.')


def test_the_score_breakdown_still_adds_up_with_related_credit():
    e, ranked = explained(profile("Java", "MySQL"), job(required=["Java", "SQL"]), cosine=0.6)
    # skill = 0.75 * 100 (no preferred); hybrid = 0.6 * 60 + 0.4 * 75 = 66
    assert ranked.skill_score == pytest.approx(75.0) and ranked.hybrid_score == pytest.approx(66.0)
    assert e.semantic_component.contribution + e.skill_component.contribution == pytest.approx(66.0)


# ---------- results stored before skills-2 still load ----------

def test_older_stored_skills_default_to_exact_matches():
    old = MatchedSkill.model_validate({"skill": "SQL", "candidate_skill": "SQL", "provenance": "explicit"})
    assert (old.match_type, old.credit, old.pending_suggestion) == ("exact", 1.0, False)
    assert "match_type" in MatchResultOut.model_fields["matched_required"].annotation.__args__[0].model_fields
