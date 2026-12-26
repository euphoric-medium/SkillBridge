"""Golden set "evidence-gold-1b": boundary cases added to evidence-gold-1.

evidence-gold-1 (evidence_gold.py) is approved and kept as it is. These cases
cover what it does not: a skill name inside a longer one (Git in "GitHub"),
suggestions the candidate has not accepted, and a short ambiguous name that is
only listed. Same rules and fields as evidence-gold-1, written from the qa-eval
resume text (candidates.py, NOT REAL PEOPLE) before being run, plus one strength:

    not_counted   an inferred suggestion the candidate has not accepted: it is
                  not matched, stays in the missing list, and is reported as
                  "suggested but not accepted".

Short ambiguous names in prose (C, R, Go) are also tested on made-up lines in
tests/test_evidence_selection.py, since no qa-eval resume writes C or R in prose.
"""

from evaluation.quality_audit.evidence_gold import GoldCase

GOLD_VERSION = "evidence-gold-1b"


def _c(*args, **kwargs) -> GoldCase:
    return GoldCase(*args, **kwargs)


CASES: list[GoldCase] = [
    # Git is not GitHub.
    _c("B01", "q13", "Git", "listed", "skills",
       "AWS, Terraform, Kubernetes, Docker, Jenkins, GitHub Actions, Linux, Bash, Python, Git",
       note='"GitHub Actions" in the experience line does not name Git'),
    _c("B02", "q03", "GitHub", "work", "projects",
       "Responsive personal portfolio built with HTML, CSS and JavaScript, hosted on GitHub Pages.",
       "Portfolio Website"),
    # Unaccepted suggestions are never counted.
    _c("B03", "q03", "Git", "not_counted", None, None,
       note="suggested from GitHub; the GitHub line is not quoted as Git"),
    _c("B04", "q08", "HTML", "not_counted", None, None, note="suggested from React"),
    # Once accepted, the suggestion quotes its source skill's line.
    _c("B05", "q03", "Git", "work", "projects",
       "Responsive personal portfolio built with HTML, CSS and JavaScript, hosted on GitHub Pages.",
       "Portfolio Website", setup="accept_inferred", source="GitHub",
       note="the line names GitHub, and the statement says so"),
    # A short ambiguous name that only the Skills section names.
    _c("B06", "q10", "R", "listed", "skills", "Python, Pandas, NumPy, Matplotlib, Tableau, SQL, R, Data Analysis"),
]
