"""Matching-quality audit dataset "qa-eval-2": qa-eval-1 plus labels for sample-021 to sample-032.

Same 18 synthetic resumes as qa-eval-1 (candidates.py, NOT REAL PEOPLE), judged
against the 32-job catalogue. qa-eval-1 is left exactly as it was: its labels
for sample-001 to sample-020 are copied unchanged, and only the new jobs get
new labels. Unlisted pairs are 0, as before.

Rubric: as in qa-eval-1, with the backend rule made explicit for the new jobs:

    3  demonstrated role fit AND most of the job's required skills
    2  relevant role family with a meaningful technology gap. A candidate with
       demonstrated backend work is a 2 for a backend job in another language
       (Node, Java, Python and Go backends all count as one family).
    1  only transferable fundamentals, without demonstrated role fit
    0  not relevant

The qa-eval-1 labels predate this rule and are not relabelled, so q04 and q05
still have 1 for the Python backend jobs (sample-001, sample-005) while q06 has 2,
and q08 has 0 for the Node and Java backend jobs.

Limitations, to be stated with any result from this dataset:
- One person (the audit author) wrote every label. Before writing the new ones
  the author had seen some match ratings and rankings (q06, q11, q15, q16 and
  invented profiles), and no second person has reviewed them blind. This is an
  internal check, not an independent benchmark.
- No candidate is in the embedded family: sample-032's highest label is 1, so it
  can only ever show up as a false positive. sample-025 (PHP) has no PHP
  candidate, but backend candidates are labelled 2 for it.

The new-job labels were fixed before any ranking was run on the 32-job catalogue.
"""

from dataclasses import replace

from evaluation.quality_audit.candidates import RELEVANT_THRESHOLD, RESUMES as QA_EVAL_1

DATASET_VERSION = "qa-eval-2"
NEW_JOB_IDS = tuple(f"sample-{n:03d}" for n in range(21, 33))

# Candidate -> {new job: label}. Reasons are in reports/qa-eval-2/labels.md.
NEW_JOB_LABELS: dict[str, dict[str, int]] = {
    "q01": {"sample-029": 3, "sample-022": 1, "sample-025": 1},
    "q02": {"sample-029": 2, "sample-025": 1},
    "q03": {"sample-029": 3, "sample-025": 1},
    "q04": {"sample-026": 2, "sample-025": 2},
    "q05": {"sample-024": 2, "sample-023": 2, "sample-021": 1, "sample-025": 2, "sample-026": 2, "sample-032": 1},
    "q06": {"sample-026": 3, "sample-024": 2, "sample-025": 2, "sample-031": 1},
    "q07": {"sample-025": 1, "sample-029": 1},
    "q08": {"sample-026": 2, "sample-025": 2, "sample-027": 1},
    "q09": {"sample-027": 2},
    "q10": {"sample-027": 3, "sample-028": 1},
    "q11": {"sample-028": 3, "sample-027": 1},
    "q12": {"sample-028": 2, "sample-027": 2},
    "q13": {"sample-031": 2, "sample-030": 1},
    "q14": {"sample-030": 3, "sample-031": 2},
    "q15": {"sample-021": 3, "sample-022": 2},
    "q16": {"sample-023": 3},
    "q17": {"sample-032": 1, "sample-029": 1},
    "q18": {"sample-029": 2, "sample-027": 1, "sample-028": 1, "sample-031": 1},
}

RESUMES = [replace(r, labels={**r.labels, **NEW_JOB_LABELS.get(r.id, {})}) for r in QA_EVAL_1]

__all__ = ["DATASET_VERSION", "NEW_JOB_IDS", "NEW_JOB_LABELS", "RELEVANT_THRESHOLD", "RESUMES"]
