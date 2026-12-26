"""Match quality (quality-1): per-job tiers and the run state, from stored scores only."""

import pytest

from app.modules.ai.match_quality.service import (
    PARTIAL_SEMANTIC,
    QUALITY_VERSION,
    STRONG_SEMANTIC,
    job_tier,
    run_quality,
)
from tests.test_embeddings import real  # noqa: F401  (a fixture)


def test_thresholds_are_the_evaluated_ones():
    assert (STRONG_SEMANTIC, PARTIAL_SEMANTIC) == (60.0, 52.5)
    assert QUALITY_VERSION.startswith("quality-1")


# ---------- one job ----------

@pytest.mark.parametrize(("coverage", "semantic", "tier"), [
    (100.0, 60.0, "strong"),     # both bars, exactly
    (100.0, 88.3, "strong"),
    (100.0, 59.99, "strong"),    # within the rounding slack of a stored 2-decimal score
    (100.0, 59.9, "partial"),    # every skill, but the description is not close enough
    (99.98, 75.0, "partial"),    # one related match keeps coverage under 100%
    (87.5, 80.0, "partial"),     # e.g. CI/CD via Jenkins: related counts half, never strong
    (33.33, 52.5, "partial"),    # a third of the required skills, as stored (1/3 rounded)
    (33.3333, 52.5, "partial"),  # ...and unrounded
    (33.3, 70.0, "weak"),        # just under a third
    (50.0, 52.4, "weak"),        # half the skills, description too far
    (0.0, 85.0, "weak"),         # a close description can't make up for no required skills
    (100.0, 40.0, "weak"),       # every required skill, but an unrelated description: not even partial
])
def test_job_tier(coverage, semantic, tier):
    assert job_tier(coverage, semantic) == tier


@pytest.mark.parametrize(("semantic", "tier"), [(60.0, "partial"), (95.0, "partial"), (59.9, "weak")])
def test_job_without_required_skills_is_never_strong(semantic, tier):
    assert job_tier(None, semantic) == tier


# ---------- the run ----------

def test_run_is_strong_when_any_job_is_strong():
    quality = run_quality(["weak", "partial", "strong", "strong"])
    assert (quality.state, quality.strong_count, quality.partial_count) == ("strong", 2, 1)
    assert quality.version == QUALITY_VERSION


def test_run_is_partial_without_a_strong_job():
    quality = run_quality(["partial", "weak", "partial"])
    assert (quality.state, quality.strong_count, quality.partial_count) == ("partial", 0, 2)


def test_run_is_none_when_every_job_is_weak():
    quality = run_quality(["weak"] * 20)
    assert (quality.state, quality.strong_count, quality.partial_count) == ("none", 0, 0)


def test_rank_order_does_not_matter():
    """The state looks at every result, so a strong job ranked low still counts."""
    assert run_quality(["weak"] * 9 + ["strong"]).state == "strong"


def test_no_results_has_no_quality():
    assert run_quality([]) is None


def test_unconfirmed_suggestions_flag_is_passed_through():
    assert run_quality(["partial"], has_unconfirmed_suggestions=True).has_unconfirmed_suggestions
    assert not run_quality(["partial"]).has_unconfirmed_suggestions


# ---------- evaluation guard (real model; skipped when it isn't cached) ----------


def test_evaluation_guards_hold_with_the_real_model(real):  # noqa: F811
    """No case with nothing relevant is called strong, and no case with a strong job is called none."""
    from evaluation.quality_audit.match_quality import evaluate

    res = evaluate(real)
    assert res["cases"] == 96
    assert res["guards"] == {"none_classed_strong": 0, "strong_classed_none": 0}
    # Regression floors, at the values quality-1 was approved with (70/96 and 89/96).
    assert res["correct"] >= 70 and res["strong_vs_not_correct"] >= 89
