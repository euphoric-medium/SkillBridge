"""Match quality: does a run hold any job that is a strong match, only partial ones, or none?

The ranking always orders every open job, so a candidate with nothing suitable in
the catalogue still sees jobs scored 40-55. Those scores are relative, not a
verdict. This module reads the scores a run already stored and says, per job and
for the run as a whole, how close the best matches really are.

It does not score or rank anything itself, and it never hides or reorders results.

TIERS (algorithm QUALITY_VERSION, per job)
    strong   every required skill matched exactly (required coverage 100%)
             AND semantic score >= 60
    partial  at least a third of the required skills covered (a related match
             counts half, as in the skill score) AND semantic score >= 52.5
    weak     anything else

    A related match alone never makes a job strong: it counts half, so coverage
    stays below 100%.

    A job that lists no required skills has no coverage to check. It is never
    strong; it is partial when its semantic score reaches the strong bar (60).
    (Untested: the evaluation catalogue has no such job.)

RUN STATE
    The best tier among ALL the run's results, not only the page shown:
    "strong" if any job is strong, else "partial" if any is partial, else "none".

WHERE THE THRESHOLDS COME FROM
    Chosen on the two synthetic evaluation sets (dev-eval-1 and qa-eval-1,
    32 candidates), with catalogues reduced to remove each candidate's strong
    and then all relevant jobs (96 cases). On those cases no "none" case is
    classed strong and no strong case is classed none. The semantic 60 bar is
    the sensitive one. The thresholds are uncalibrated: re-check them with
    evaluation/quality_audit/match_quality.py whenever scoring changes.

Works on stored runs of any skills version: it only needs the stored required
coverage and semantic score (strong needs 100% exact coverage, which reads the
same with or without related credit).
"""

from collections.abc import Iterable
from typing import Literal

from pydantic import BaseModel, ConfigDict

QUALITY_VERSION = "quality-1 (strong: all required skills and semantic 60+; partial: a third of required skills and semantic 52.5+; uncalibrated)"

STRONG_SEMANTIC = 60.0
PARTIAL_SEMANTIC = 52.5
PARTIAL_COVERAGE = 100 / 3
# Stored scores are rounded to 2 decimals (1/3 is stored as 33.33): compare with this slack.
_TOLERANCE = 0.01

MatchTier = Literal["strong", "partial", "weak"]
RunState = Literal["strong", "partial", "none"]


class MatchQuality(BaseModel):
    """How close a run's best matches are. Relevance, never a chance of being hired."""

    model_config = ConfigDict(frozen=True)

    state: RunState
    strong_count: int
    partial_count: int
    # Some job skills are suggestions from the resume the candidate hasn't accepted:
    # accepting them may turn partial matches into strong ones.
    has_unconfirmed_suggestions: bool
    version: str = QUALITY_VERSION


def _at_least(value: float, bar: float) -> bool:
    return value + _TOLERANCE >= bar


def job_tier(required_coverage: float | None, semantic_score: float) -> MatchTier:
    """The tier of one result, from its 0-100 required coverage (None: no required skills) and semantic score."""
    if required_coverage is None:
        return "partial" if _at_least(semantic_score, STRONG_SEMANTIC) else "weak"
    if _at_least(required_coverage, 100) and _at_least(semantic_score, STRONG_SEMANTIC):
        return "strong"
    if _at_least(required_coverage, PARTIAL_COVERAGE) and _at_least(semantic_score, PARTIAL_SEMANTIC):
        return "partial"
    return "weak"


def run_quality(tiers: Iterable[MatchTier], has_unconfirmed_suggestions: bool = False) -> MatchQuality | None:
    """The run state from the tiers of all its results; None when there are no results."""
    tiers = list(tiers)
    if not tiers:
        return None
    strong, partial = tiers.count("strong"), tiers.count("partial")
    state: RunState = "strong" if strong else "partial" if partial else "none"
    return MatchQuality(state=state, strong_count=strong, partial_count=partial,
                        has_unconfirmed_suggestions=has_unconfirmed_suggestions)
