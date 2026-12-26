"""Before/after comparison for related-skill matching (skills-1 -> skills-2).

Run from backend/:   python -m evaluation.quality_audit.compare_skills2

"Before" is the audit output already on disk, made with skills-1:
    reports/qa-eval-1.json and reports/dev-eval-1-rerun/dev-eval-1.json  (read only, never rewritten)
"After" is computed now with the current code and written to reports/skills-2/.
Also reports, offline only, what other related-credit values would have given
(the app uses RELATED_CREDIT = 0.5 regardless).
"""

import json
import statistics
import sys
from pathlib import Path

from app.modules.ai.skill_matching import service as skill_service
from evaluation import run as dev_run
from evaluation.quality_audit import run as audit
from evaluation.quality_audit.candidates import RESUMES

REPORTS = audit.REPORTS
OUT = REPORTS / "skills-2"
METRICS = ("P@5", "R@5", "NDCG@5")
APPROVED_TARGETS = {"SQL", "Spring", "CI/CD", "Machine Learning", "JavaScript"}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _explanation_counts(results: dict) -> dict:
    related = [x for p in results["per_candidate"] for x in p["explanations"]["missing_with_related_skill"]]
    in_map = [x for x in related if x.split(": ", 1)[1].split(" (")[0] in APPROVED_TARGETS]
    return {
        "missing_but_written_in_resume": sum(len(p["explanations"]["missing_but_written_in_resume"])
                                             for p in results["per_candidate"]),
        "missing_with_related_skill_total": len(related),
        "missing_with_related_skill_covered_by_map": len(in_map),
        "missing_with_related_skill_outside_map": len(related) - len(in_map),
        "outside_map_examples": sorted({x.split(": ", 1)[1] for x in related if x not in in_map}),
        "matched_unaccepted_inferred": sum(len(p["explanations"]["matched_unaccepted_inferred"])
                                           for p in results["per_candidate"]),
        "unconfirmed_suggestions": sum(len(p["explanations"]["unconfirmed_suggestions"])
                                       for p in results["per_candidate"]),
        "arithmetic_mismatch": sum(len(p["explanations"]["arithmetic_mismatch"]) for p in results["per_candidate"]),
    }


def _per_candidate(before: list[dict], after: list[dict], key: str, label_of) -> list[dict]:
    rows = []
    for b, a in zip(before, after, strict=True):
        assert b[key] == a[key]
        delta = {m: round(a["metrics"]["hybrid"][m] - b["metrics"]["hybrid"][m], 4) for m in METRICS}
        rows.append({"id": b[key], "case": label_of(b), "delta": delta,
                     "before": {m: b["metrics"]["hybrid"][m] for m in METRICS},
                     "after": {m: a["metrics"]["hybrid"][m] for m in METRICS},
                     "top5_before": b["top5"]["hybrid"], "top5_after": a["top5"]["hybrid"]})
    return rows


def _sensitivity(embeddings) -> dict:
    out = {}
    original = skill_service.RELATED_CREDIT
    try:
        for credit in (0.5, 0.75, 1.0):
            skill_service.RELATED_CREDIT = credit
            qa = audit.evaluate(embeddings)["averages"]["hybrid"]
            dev = dev_run.evaluate(embeddings)["averages"]["hybrid"]
            out[str(credit)] = {"qa-eval-1": {m: qa[m] for m in METRICS}, "dev-eval-1": {m: dev[m] for m in METRICS}}
    finally:
        skill_service.RELATED_CREDIT = original
    return out


def main() -> int:
    embeddings = audit.embedding_service()
    qa_before = _load(REPORTS / "qa-eval-1.json")
    dev_before = _load(REPORTS / "dev-eval-1-rerun" / "dev-eval-1.json")
    qa_after = audit.evaluate(embeddings)
    dev_after = dev_run.evaluate(embeddings)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "qa-eval-1.json").write_text(json.dumps(qa_after, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "qa-eval-1.md").write_text(audit.to_markdown(qa_after) + "\n", encoding="utf-8")
    dev_run.write_reports(dev_after, OUT)  # writes skills-2/dev-eval-1.{json,md}

    qa_rows = _per_candidate(qa_before["per_candidate"], qa_after["per_candidate"], "id", lambda p: p["probe"])
    dev_rows = _per_candidate(dev_before["per_query"], dev_after["per_query"], "candidate",
                              lambda p: p["description"])
    comparison = {
        "versions": {"before": "skills-1", "after": skill_service.SKILLS_ALGORITHM_VERSION},
        "averages": {
            name: {approach: {"before": {m: before["averages"][approach][m] for m in METRICS},
                              "after": {m: after["averages"][approach][m] for m in METRICS}}
                   for approach in ("keyword", "semantic", "hybrid")}
            for name, before, after in (("qa-eval-1", qa_before, qa_after), ("dev-eval-1", dev_before, dev_after))
        },
        "hybrid_per_candidate": {"qa-eval-1": qa_rows, "dev-eval-1": dev_rows},
        "changed": {name: {"improved": [r["id"] for r in rows if r["delta"]["NDCG@5"] > 1e-9],
                           "regressed": [r["id"] for r in rows if r["delta"]["NDCG@5"] < -1e-9],
                           "unchanged": sum(abs(r["delta"]["NDCG@5"]) <= 1e-9 for r in rows)}
                    for name, rows in (("qa-eval-1", qa_rows), ("dev-eval-1", dev_rows))},
        "explanations": {"before": _explanation_counts(qa_before), "after": _explanation_counts(qa_after)},
        "related_credit_sensitivity_offline": _sensitivity(embeddings),
        "mean_hybrid_ndcg5_change": {name: round(statistics.fmean(r["delta"]["NDCG@5"] for r in rows), 4)
                                     for name, rows in (("qa-eval-1", qa_rows), ("dev-eval-1", dev_rows))},
    }
    (OUT / "comparison.json").write_text(json.dumps(comparison, indent=1, ensure_ascii=False) + "\n",
                                         encoding="utf-8")
    print(json.dumps({k: comparison[k] for k in ("averages", "changed", "explanations", "mean_hybrid_ndcg5_change",
                                                  "related_credit_sensitivity_offline")}, indent=1))
    print(f"Written to {OUT}")
    return 0


if __name__ == "__main__":
    assert len(RESUMES) == 18
    sys.exit(main())
