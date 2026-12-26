"""Offline evaluation: metric maths, dataset integrity, approaches and reproducibility."""

import json
import math
import re

import pytest

from app.modules.ai.ranking.service import rank_jobs, score_job
from app.modules.jobs.sample_jobs import SAMPLE_JOBS
from app.modules.profiles.schemas import ProfileSkill, StructuredProfile
from evaluation import dataset
from evaluation.approaches import APPROACHES, keyword_scores, rank_all
from evaluation.metrics import dcg_at_k, ndcg_at_k, precision_at_k, recall_at_k
from evaluation.run import KS, evaluate, to_markdown, write_reports
from tests.test_embeddings import fake_service, real  # noqa: F401  (real is a fixture)


# ---- metrics, against hand-computed values ----

RANKING = ["a", "b", "c", "d", "e"]
T = 2  # relevance threshold used by the evaluation
LABELS = {"a": 3, "b": 0, "c": 2, "d": 1, "e": 0, "f": 2}  # relevant (>= 2): a, c, f


def test_precision_and_recall_hand_computed():
    assert precision_at_k(RANKING, LABELS, 1, T) == 1.0
    assert precision_at_k(RANKING, LABELS, 3, T) == pytest.approx(2 / 3)
    assert recall_at_k(RANKING, LABELS, 3, T) == pytest.approx(2 / 3)  # f is never retrieved
    assert precision_at_k(RANKING, LABELS, 5, T) == pytest.approx(2 / 5)


def test_precision_divides_by_k_even_when_the_list_is_shorter():
    assert precision_at_k(["a"], LABELS, 5, T) == pytest.approx(1 / 5)
    assert recall_at_k(["a"], LABELS, 5, T) == pytest.approx(1 / 3)


def test_recall_is_zero_when_nothing_is_relevant():
    assert recall_at_k(RANKING, {"a": 1, "b": 0}, 5, T) == 0.0


def test_dcg_and_ndcg_hand_computed():
    # gains 2^l - 1 = 7, 0, 3, 1, 0; discounts log2(i + 1) for i = 1..5
    dcg = 7 / 1 + 0 + 3 / 2 + 1 / math.log2(5) + 0
    assert dcg_at_k([LABELS[j] for j in RANKING], 5) == pytest.approx(dcg)
    ideal = 7 / 1 + 3 / math.log2(3) + 3 / 2 + 1 / math.log2(5)  # labels 3, 2, 2, 1
    assert ndcg_at_k(RANKING, LABELS, 5) == pytest.approx(dcg / ideal)


def test_ndcg_is_one_for_the_ideal_order_and_lower_when_reversed():
    ideal = sorted(LABELS, key=lambda j: -LABELS[j])
    assert ndcg_at_k(ideal, LABELS, 6) == pytest.approx(1.0)
    assert ndcg_at_k(ideal[::-1], LABELS, 6) < 1.0


def test_ndcg_is_zero_when_no_job_has_a_positive_label():
    assert ndcg_at_k(RANKING, {}, 5) == 0.0


@pytest.mark.parametrize("metric", [lambda k: precision_at_k(RANKING, LABELS, k, T),
                                    lambda k: recall_at_k(RANKING, LABELS, k, T),
                                    lambda k: ndcg_at_k(RANKING, LABELS, k)], ids=["P", "R", "NDCG"])
def test_k_must_be_positive(metric):
    with pytest.raises(ValueError):
        metric(0)


# ---- dataset integrity ----

JOB_IDS = {j["external_id"] for j in dataset.EVALUATION_JOBS}


def test_evaluation_catalogue_is_the_twenty_labelled_jobs():
    """Jobs added to the sample catalogue later have no labels, so they stay out of evaluation."""
    assert [j["external_id"] for j in dataset.EVALUATION_JOBS] == [f"sample-{n:03d}" for n in range(1, 21)]
    assert dataset.EVALUATION_JOBS == SAMPLE_JOBS[:20]  # unchanged and in catalogue order
    assert len(SAMPLE_JOBS) > len(dataset.EVALUATION_JOBS)
    assert [j.id for j in dataset.jobs()] == list(dataset.EVALUATION_JOB_IDS)


def test_dataset_size_and_unique_ids():
    assert 10 <= len(dataset.CANDIDATES) <= 20
    ids = [c.id for c in dataset.CANDIDATES]
    assert len(set(ids)) == len(ids)
    assert all(i.startswith("dev-") for i in ids)  # visibly a development dataset


@pytest.mark.parametrize("candidate", dataset.CANDIDATES, ids=lambda c: c.id)
def test_labels_are_valid_and_every_candidate_has_a_relevant_job(candidate):
    assert set(candidate.labels) <= JOB_IDS
    assert all(value in (0, 1, 2, 3) for value in candidate.labels.values())
    assert any(value >= dataset.RELEVANT_THRESHOLD for value in candidate.labels.values())
    assert isinstance(candidate.profile, StructuredProfile)


PERSONAL = [re.compile(r"[\w.+-]+@[\w-]+\.\w+"), re.compile(r"\+?\d[\d\s-]{8,}\d"),
            re.compile(r"https?://|www\.", re.IGNORECASE)]


@pytest.mark.parametrize("candidate", dataset.CANDIDATES, ids=lambda c: c.id)
def test_profiles_hold_no_contact_details(candidate):
    profile = candidate.profile
    assert profile.personal.model_dump() == {"name": None, "email": None, "phone": None, "linkedin": None,
                                             "github": None, "other_links": []}
    text = json.dumps(profile.model_dump(mode="json"))
    for pattern in PERSONAL:
        assert not pattern.search(text), pattern.pattern


def test_dataset_covers_every_skill_provenance():
    provenances = {s.provenance.value for c in dataset.CANDIDATES for s in c.profile.skills}
    assert provenances == {"explicit", "inferred", "inferred_accepted", "candidate_added"}


def test_fingerprint_is_stable_and_detects_label_changes(monkeypatch):
    before = dataset.fingerprint()
    assert dataset.fingerprint() == before
    first = dataset.CANDIDATES[0]
    changed = dataset.Candidate(first.id, first.description, first.profile, {**first.labels, "sample-001": 0})
    monkeypatch.setattr(dataset, "CANDIDATES", [changed, *dataset.CANDIDATES[1:]])
    assert dataset.fingerprint() != before


# ---- approaches ----

def _profile(*skills):
    return StructuredProfile(skills=[ProfileSkill(name=n, provenance=p, reason="r" if p.startswith("inf") else None)
                                     for n, p in skills])


def test_keyword_baseline_counts_explicit_skills_only():
    jobs = dataset.jobs()
    explicit_only = keyword_scores(_profile(("Python", "explicit")), jobs)
    with_others = keyword_scores(_profile(("Python", "explicit"), ("Django", "inferred"),
                                          ("SQL", "inferred_accepted"), ("Git", "candidate_added")), jobs)
    assert with_others == explicit_only


def test_keyword_baseline_is_the_unweighted_share_of_job_skills():
    job = dataset.jobs()[0]
    first = job.skills[0].name
    scores = keyword_scores(_profile((first, "explicit")), [job])
    assert scores[job.id] == pytest.approx(1 / len(job.skills))


def test_hybrid_approach_is_the_production_ranking_unchanged():
    service = fake_service()
    jobs = dataset.jobs()
    job_embeddings = service.embed_jobs(jobs)
    for candidate in dataset.CANDIDATES[:3]:
        resume = service.embed_resume(candidate.profile)
        expected = rank_jobs(score_job(j.id, resume, e, candidate.profile, j) for j, e in zip(jobs, job_embeddings))
        result = rank_all(candidate.profile, jobs, service, job_embeddings)
        assert result["hybrid"]["ranking"] == [r.job_id for r in expected]
        assert set(result) == set(APPROACHES)
        for approach in APPROACHES:
            assert sorted(result[approach]["ranking"]) == sorted(JOB_IDS)  # every job ranked exactly once


# ---- the evaluation run ----

@pytest.fixture(scope="module")
def fake_results():
    return evaluate(fake_service())


def test_evaluation_is_deterministic(fake_results):
    assert evaluate(fake_service()) == fake_results


def test_evaluation_reports_every_metric_and_query(fake_results):
    names = {f"{m}@{k}" for k in KS for m in ("P", "R", "NDCG")}
    assert set(fake_results["averages"]) == set(APPROACHES)
    assert all(set(v) == names for v in fake_results["averages"].values())
    assert len(fake_results["per_query"]) == len(dataset.CANDIDATES)
    assert all(0.0 <= value <= 1.0 for q in fake_results["per_query"]
               for a in APPROACHES for value in q["metrics"][a].values())
    assert fake_results["dataset"]["judgements"] == len(dataset.CANDIDATES) * len(dataset.EVALUATION_JOBS)
    assert fake_results["dataset"]["fingerprint"] == dataset.fingerprint()
    assert fake_results["limitations"] and fake_results["observations"]


def test_reports_are_written_without_timestamps(fake_results, tmp_path):
    json_path, md_path = write_reports(fake_results, tmp_path)
    assert json.loads(json_path.read_text(encoding="utf-8")) == json.loads(json.dumps(fake_results))
    markdown = md_path.read_text(encoding="utf-8")
    assert markdown.strip() == to_markdown(fake_results).strip()
    assert "not real user data" in markdown.lower() or "development" in markdown.lower()
    assert not re.search(r"\d{4}-\d{2}-\d{2}", markdown)  # repeat runs give identical files


# Baseline from `python -m evaluation.run` (dataset dev-eval-1, model all-MiniLM-L6-v2@1110a243fdf4).
# The ONNX runtime reproduces it: its vectors match the earlier PyTorch ones to about 1e-7.
# The generated reports are not committed; a change here must be deliberate and explained.
BASELINE_FINGERPRINT = "5c080371403f005c7dd891377fdf059c9e7adbdd145456d945a4d26c26a377a8"
BASELINE = {
    "keyword": {"P@5": 0.5857, "R@5": 0.9191, "NDCG@5": 0.9176, "P@10": 0.3286, "R@10": 1.0, "NDCG@10": 0.9421},
    "semantic": {"P@5": 0.5571, "R@5": 0.8524, "NDCG@5": 0.9045, "P@10": 0.3286, "R@10": 1.0, "NDCG@10": 0.9421},
    "hybrid": {"P@5": 0.6571, "R@5": 1.0, "NDCG@5": 0.9828, "P@10": 0.3286, "R@10": 1.0, "NDCG@10": 0.9838},
}


def test_dataset_matches_the_baseline():
    assert dataset.fingerprint() == BASELINE_FINGERPRINT


def test_real_model_reproduces_the_baseline(real):  # noqa: F811
    results = evaluate(real)
    assert results["versions"]["embedding_model_version"] == "all-MiniLM-L6-v2@1110a243fdf4+onnx"
    for approach in APPROACHES:
        for metric, value in BASELINE[approach].items():
            assert results["averages"][approach][metric] == pytest.approx(value, abs=1e-3), (approach, metric)
