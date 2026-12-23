"""Hybrid ranking: formula, ranking order, tie-breaking, edge cases and input checks."""

import itertools
import math
import uuid
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest
from pydantic import ValidationError

from app.modules.ai.embeddings.base import EmbeddingModelUnavailableError
from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.sentence_transformer import DOWNLOAD_COMMAND, SentenceTransformerEmbedder
from app.modules.ai.embeddings.service import Embedding, EmbeddingService
from app.modules.ai.ranking.service import (
    HYBRID_ALGORITHM_VERSION,
    SEMANTIC_WEIGHT,
    SKILL_WEIGHT,
    HybridInputError,
    HybridScore,
    combine,
    rank_jobs,
    score_job,
)
from app.modules.ai.similarity.service import SemanticSimilarity
from app.modules.ai.skill_matching.service import SkillMatchResult, match_skills
from app.modules.jobs.sample_jobs import SAMPLE_JOBS
from app.modules.profiles.schemas import ProfileSkill, StructuredProfile

MODEL = "all-MiniLM-L6-v2@1110a243fdf4"


def sem(cosine, model=MODEL):
    return SemanticSimilarity(cosine=cosine, model_version=model)


def profile(*skills):
    items = [s if isinstance(s, tuple) else (s, "explicit") for s in skills]
    return StructuredProfile(skills=[ProfileSkill(name=n, provenance=p) for n, p in items])


def job(required=(), preferred=()):
    return SimpleNamespace(skills=[SimpleNamespace(name=n, importance="required") for n in required]
                           + [SimpleNamespace(name=n, importance="preferred") for n in preferred])


def skills_result(required_cov=None, preferred_cov=None, overall=None, missing_required=()):
    return SkillMatchResult(matched_required=[], missing_required=list(missing_required),
                            matched_preferred=[], missing_preferred=[], unconfirmed_inferred=[],
                            required_coverage=required_cov, preferred_coverage=preferred_cov,
                            overall=overall)


def scored(job_id, cosine, candidate, listing):
    return combine(job_id, sem(cosine), match_skills(profile(*candidate), listing))


# ---------- formula ----------

def test_agreed_weights_are_unchanged():
    assert (SEMANTIC_WEIGHT, SKILL_WEIGHT) == (0.60, 0.40)
    assert "0.60" in HYBRID_ALGORITHM_VERSION and "0.40" in HYBRID_ALGORITHM_VERSION
    assert "experimental" in HYBRID_ALGORITHM_VERSION


@pytest.mark.parametrize(("cosine", "skill_overall", "semantic", "skill", "hybrid"), [
    (0.80, 0.50, 80.0, 50.0, 68.0),    # 0.6*80 + 0.4*50
    (1.00, 1.00, 100.0, 100.0, 100.0),
    (0.00, 0.00, 0.0, 0.0, 0.0),
    (0.50, 0.25, 50.0, 25.0, 40.0),    # 0.6*50 + 0.4*25
    (0.30, 1.00, 30.0, 100.0, 58.0),   # 0.6*30 + 0.4*100
    (-0.30, 1.00, 0.0, 100.0, 40.0),   # negative cosine counts as 0 semantic relevance
])
def test_weighted_score(cosine, skill_overall, semantic, skill, hybrid):
    result = combine("job-1", sem(cosine), skills_result(skill_overall, None, skill_overall))
    assert result.semantic_score == pytest.approx(semantic)
    assert result.skill_score == pytest.approx(skill)
    assert result.hybrid_score == pytest.approx(hybrid)
    assert result.semantic_cosine == cosine  # original cosine kept
    assert (result.semantic_weight_applied, result.skill_weight_applied) == (0.60, 0.40)


def test_returns_all_components_on_a_0_to_100_scale():
    listing = job(["Python", "SQL", "Git", "Docker"], ["AWS", "Redis"])
    result = scored("job-1", 0.75, ["Python", "SQL", "AWS"], listing)
    assert result.required_coverage == pytest.approx(50.0)      # 2 of 4
    assert result.preferred_coverage == pytest.approx(50.0)     # 1 of 2
    assert result.skill_score == pytest.approx(50.0)            # 0.7*50 + 0.3*50
    assert result.semantic_score == pytest.approx(75.0)
    assert result.hybrid_score == pytest.approx(0.6 * 75 + 0.4 * 50)
    assert [m.skill for m in result.matched_required] == ["Python", "SQL"]
    assert result.missing_required == ["Git", "Docker"]
    assert [m.skill for m in result.matched_preferred] == ["AWS"]
    assert result.missing_preferred == ["Redis"]
    assert result.model_version == MODEL
    assert result.algorithm_version == HYBRID_ALGORITHM_VERSION
    assert result.skills_algorithm_version.startswith("skills-1")


def test_missing_required_skills_stay_visible_and_add_no_extra_penalty():
    result = scored("job-1", 0.6, ["Python"], job(["Python", "Kubernetes"]))
    assert result.missing_required == ["Kubernetes"]
    assert result.required_coverage == pytest.approx(50.0)
    assert result.hybrid_score == pytest.approx(0.6 * 60 + 0.4 * 50)  # exactly the formula


def test_job_with_no_required_skills_uses_preferred_coverage():
    result = scored("job-1", 0.5, ["Docker"], job(preferred=["Docker", "AWS"]))
    assert result.required_coverage is None and result.missing_required == []
    assert result.skill_score == pytest.approx(50.0)
    assert result.hybrid_score == pytest.approx(0.6 * 50 + 0.4 * 50)
    assert result.skill_component_available


def test_job_with_no_skills_uses_semantic_only_and_says_so():
    result = scored("job-1", 0.7, ["Python"], job())
    assert result.skill_score is None and not result.skill_component_available
    assert (result.semantic_weight_applied, result.skill_weight_applied) == (1.0, 0.0)
    assert result.hybrid_score == pytest.approx(70.0)


# ---------- provenance ----------

def test_unaccepted_inferred_skills_do_not_raise_the_score():
    listing = job(["Python", "Docker"])
    inferred = scored("job-1", 0.5, ["Python", ("Docker", "inferred")], listing)
    accepted = scored("job-1", 0.5, ["Python", ("Docker", "inferred_accepted")], listing)
    without = scored("job-1", 0.5, ["Python"], listing)
    assert inferred.hybrid_score == pytest.approx(without.hybrid_score)
    assert inferred.missing_required == ["Docker"] and inferred.unconfirmed_inferred == ["Docker"]
    assert accepted.hybrid_score > inferred.hybrid_score
    assert accepted.matched_required[1].provenance == "inferred_accepted"


@pytest.mark.parametrize("provenance", ["explicit", "inferred_accepted", "candidate_added"])
def test_counted_provenances_are_preserved(provenance):
    result = scored("job-1", 0.5, [("Docker", provenance)], job(["Docker"]))
    assert result.matched_required[0].provenance == provenance
    assert result.required_coverage == 100.0


# ---------- ranking ----------

def test_ranks_jobs_by_hybrid_score():
    listing = job(["Python", "SQL"])
    scores = [scored("low", 0.2, [], listing),           # 12
              scored("high", 0.9, ["Python", "SQL"], listing),  # 94
              scored("mid", 0.6, ["Python"], listing)]    # 50
    ranked = rank_jobs(scores)
    assert [r.job_id for r in ranked] == ["high", "mid", "low"]
    assert [r.rank for r in ranked] == [1, 2, 3]
    assert ranked[0].hybrid_score == pytest.approx(94.0)


def test_tie_broken_by_fewer_missing_required_skills():
    a = scored("a", 0.5, ["X"], job(["X", "Y"]))             # skill 50, 1 missing required
    b = scored("b", 0.5, ["X"], job(preferred=["X", "Y"]))   # skill 50, 0 missing required
    assert a.hybrid_score == b.hybrid_score == pytest.approx(50.0)
    assert [r.job_id for r in rank_jobs([a, b])] == ["b", "a"]


def test_tie_broken_by_higher_semantic_score():
    a = scored("a", 0.6, ["X"], job(preferred=["X", "Y"]))                  # 36 + 20
    b = scored("b", 0.8, ["X"], job(preferred=["X", "Y", "Z", "W", "V"]))   # 48 + 8
    assert a.hybrid_score == pytest.approx(b.hybrid_score) == pytest.approx(56.0)
    assert [r.job_id for r in rank_jobs([a, b])] == ["b", "a"]


def test_full_tie_broken_by_job_id():
    listing = job(["X"])
    scores = [scored(job_id, 0.5, ["X"], listing) for job_id in ["job-c", "job-a", "job-b"]]
    assert [r.job_id for r in rank_jobs(scores)] == ["job-a", "job-b", "job-c"]


def test_floating_point_noise_does_not_break_ties():
    base = scored("b", 0.5, ["X"], job(["X"]))
    noisy = base.model_copy(update={"job_id": "a", "hybrid_score": base.hybrid_score + 1e-12})
    fewer_missing = base.model_copy(update={"job_id": "z", "hybrid_score": base.hybrid_score - 1e-12,
                                            "missing_required": []})
    base = base.model_copy(update={"missing_required": ["Y"]})
    noisy = noisy.model_copy(update={"missing_required": ["Y"]})
    assert [r.job_id for r in rank_jobs([base, noisy, fewer_missing])] == ["z", "a", "b"]


def test_ranking_is_deterministic_whatever_the_input_order():
    listing = job(["X", "Y"], ["Z"])
    scores = [scored("j1", 0.5, ["X"], listing), scored("j2", 0.5, ["X"], listing),
              scored("j3", 0.7, [], listing), scored("j4", 0.4, ["X", "Y", "Z"], listing)]
    expected = [r.job_id for r in rank_jobs(scores)]
    for order in itertools.permutations(scores):
        assert [r.job_id for r in rank_jobs(order)] == expected


def test_empty_list_ranks_to_empty_list():
    assert rank_jobs([]) == []


# ---------- relevance, not probability ----------

def test_result_is_labelled_as_relevance_not_probability():
    result = scored("job-1", 0.5, ["X"], job(["X"]))
    assert "not a probability of being hired" in result.score_meaning
    assert not [f for f in HybridScore.model_fields if "probab" in f or "chance" in f or "odds" in f]


def test_scores_cannot_be_edited_after_computing():
    result = scored("job-1", 0.5, ["X"], job(["X"]))
    with pytest.raises(ValidationError):
        result.hybrid_score = 99.0


# ---------- invalid inputs ----------

@pytest.mark.parametrize("semantic", [None, 0.8, {"cosine": 0.8}, sem(math.nan), sem(math.inf),
                                      sem(1.5), sem(-2.0), sem("0.8")])
def test_invalid_semantic_input_rejected(semantic):
    with pytest.raises(HybridInputError):
        combine("job-1", semantic, skills_result(0.5, None, 0.5))


@pytest.mark.parametrize("skills", [
    None, 0.5, {"overall": 0.5},
    skills_result(1.5, None, 1.5),
    skills_result(-0.1, None, 0.0),
    skills_result(0.5, math.nan, 0.5),
    skills_result(0.5, None, math.inf),
])
def test_invalid_skill_input_rejected(skills):
    with pytest.raises(HybridInputError):
        combine("job-1", sem(0.5), skills)


@pytest.mark.parametrize("job_id", [None, "", "   ", 123, 4.5, ["id"]])
def test_invalid_job_id_rejected(job_id):
    with pytest.raises(HybridInputError):
        combine(job_id, sem(0.5), skills_result(0.5, None, 0.5))


def test_uuid_job_ids_are_accepted():
    job_id = uuid.uuid4()
    assert combine(job_id, sem(0.5), skills_result(0.5, None, 0.5)).job_id == str(job_id)


@pytest.mark.parametrize("bad", [None, "abc", [None], [{"job_id": "x"}]])
def test_invalid_ranking_input_rejected(bad):
    with pytest.raises(HybridInputError):
        rank_jobs(bad)


def test_duplicate_jobs_rejected():
    listing = job(["X"])
    with pytest.raises(HybridInputError, match="more than once"):
        rank_jobs([scored("same", 0.5, ["X"], listing), scored("same", 0.6, [], listing)])


def test_scores_from_different_models_are_not_ranked_together():
    a = combine("a", sem(0.5), skills_result(0.5, None, 0.5))
    b = combine("b", sem(0.5, model="other-model@123"), skills_result(0.5, None, 0.5))
    with pytest.raises(HybridInputError, match="different models"):
        rank_jobs([a, b])


# ---------- end to end through the existing services ----------

def emb(vector, model=MODEL):
    return Embedding(vector=np.asarray(vector, dtype=np.float32), model_version=model,
                     text_version="custom", truncated=False)


def test_score_job_uses_similarity_and_skill_services():
    candidate, listing = profile("Python"), job(["Python", "SQL"])
    result = score_job("job-1", emb([1.0, 0.0]), emb([1.0, 1.0]), candidate, listing)
    assert result.semantic_cosine == pytest.approx(math.sqrt(0.5))
    assert result.hybrid_score == pytest.approx(0.6 * math.sqrt(0.5) * 100 + 0.4 * 50)


def test_score_job_rejects_embeddings_from_different_models():
    with pytest.raises(ValueError, match="different models"):
        score_job("job-1", emb([1.0, 0.0]), emb([1.0, 0.0], model="other@1"), profile("Python"), job(["Python"]))


@pytest.fixture(scope="module")
def real():
    embedder = SentenceTransformerEmbedder(replace(EmbeddingModelConfig.from_settings(), allow_download=False))
    try:
        embedder.encode(["warm up"])
    except EmbeddingModelUnavailableError:
        pytest.skip(f"Embedding model not cached. Run: {DOWNLOAD_COMMAND}")
    return EmbeddingService(embedder)


def test_ranks_sample_catalogue_with_real_model(real):
    candidate = StructuredProfile(skills=[
        ProfileSkill(name=n, provenance="explicit") for n in ["Python", "FastAPI", "SQL", "Git", "REST APIs"]
    ] + [ProfileSkill(name="Docker", provenance="inferred")])
    jobs = [SimpleNamespace(id=j["external_id"], title=j["title"], description=j["description"],
                            skills=[SimpleNamespace(**s) for s in j["skills"]]) for j in SAMPLE_JOBS]
    resume = real.embed_resume(candidate)
    ranked = rank_jobs(score_job(j.id, resume, e, candidate, j) for j, e in zip(jobs, real.embed_jobs(jobs)))
    titles = {j.id: j.title for j in jobs}
    assert [r.rank for r in ranked] == list(range(1, len(SAMPLE_JOBS) + 1))
    assert titles[ranked[0].job_id] == "Python Developer"
    assert all(0 <= r.hybrid_score <= 100 for r in ranked)
    assert all(a.hybrid_score >= b.hybrid_score for a, b in zip(ranked, ranked[1:]))
    assert all("Docker" not in [m.skill for m in r.matched_required + r.matched_preferred] for r in ranked)


def test_already_ranked_results_can_be_ranked_again():
    listing = job(["X"])
    first = rank_jobs([scored("b", 0.4, ["X"], listing), scored("a", 0.9, ["X"], listing)])
    again = rank_jobs(list(reversed(first)))
    assert [(r.job_id, r.rank) for r in again] == [("a", 1), ("b", 2)]
