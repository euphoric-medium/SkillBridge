"""Evaluate quality-1 (no-strong-match detection) on both synthetic datasets.

    cd backend
    python -m evaluation.quality_audit.match_quality

Neither dataset has a candidate with nothing suitable in the catalogue, so each
candidate is also tried against reduced catalogues: the catalogue is what lacks
suitable jobs. Per-job scores don't depend on the other jobs, so a reduced
catalogue is the same scored jobs, filtered.

    full     all 20 jobs
    no3      the candidate's jobs labelled 3 removed
    no2plus  the candidate's jobs labelled 2 or 3 removed

Expected state, from the human labels of the jobs left:
    strong if any is labelled 3, partial if the best is 2, none otherwise.

Uses the production scoring (score_job) and classification (ai/match_quality)
unchanged. Writes reports/quality-1/match-quality.{json,md} and exits with 1
when a guard fails:
    - a case with nothing relevant (none) classed strong
    - a case with a strong job classed none
"""

import json
import sys
from collections import Counter
from pathlib import Path

from app.modules.ai.match_quality.service import QUALITY_VERSION, job_tier, run_quality
from app.modules.ai.ranking.service import score_job
from app.modules.ai.skill_matching.service import SKILLS_ALGORITHM_VERSION
from evaluation import dataset as dev
from evaluation.quality_audit import run as audit
from evaluation.quality_audit.candidates import RESUMES

STATES = ("strong", "partial", "none")
SCENARIOS = ("full", "no3", "no2plus")
OUTPUT = audit.REPORTS / "quality-1"


def candidates():
    profiles = audit.profiles()
    for r in RESUMES:
        yield "qa-eval-1", r.id, r.probe, profiles[r.id], r.labels
    for c in dev.CANDIDATES:
        yield "dev-eval-1", c.id, c.description, c.profile, c.labels


def expected(labels: list[int]) -> str:
    best = max(labels, default=0)
    return "strong" if best == 3 else "partial" if best == 2 else "none"


def evaluate(embeddings) -> dict:
    jobs = dev.jobs()
    titles = {j.id: j.title for j in jobs}
    job_embeddings = embeddings.embed_jobs(jobs)
    cases = []
    for dataset, cid, probe, profile, labels in candidates():
        resume = embeddings.embed_resume(profile)
        scored = []
        for job, emb in zip(jobs, job_embeddings, strict=True):
            s = score_job(job.id, resume, emb, profile, job)
            scored.append({"job": job.id, "label": labels.get(job.id, 0), "hybrid": round(s.hybrid_score, 2),
                           "tier": job_tier(s.required_coverage, s.semantic_score)})
        keep = {"full": lambda j: True, "no3": lambda j: j["label"] < 3, "no2plus": lambda j: j["label"] < 2}
        for scenario in SCENARIOS:
            left = [j for j in scored if keep[scenario](j)]
            quality = run_quality(j["tier"] for j in left)
            top = max(left, key=lambda j: j["hybrid"])
            cases.append({
                "dataset": dataset, "candidate": cid, "probe": probe, "scenario": scenario,
                "expected": expected([j["label"] for j in left]), "state": quality.state,
                "strong": quality.strong_count, "partial": quality.partial_count,
                "top_job": titles[top["job"]], "top_hybrid": top["hybrid"],
            })
    confusion = Counter((c["expected"], c["state"]) for c in cases)
    guards = {"none_classed_strong": confusion[("none", "strong")],
              "strong_classed_none": confusion[("strong", "none")]}
    return {
        "quality_version": QUALITY_VERSION,
        "skills_algorithm_version": SKILLS_ALGORITHM_VERSION,
        "embedding_model_version": embeddings.model_version,
        "cases": len(cases),
        "expected_counts": dict(Counter(c["expected"] for c in cases)),
        "correct": sum(1 for c in cases if c["expected"] == c["state"]),
        "strong_vs_not_correct": sum(1 for c in cases if (c["expected"] == "strong") == (c["state"] == "strong")),
        "confusion": {f"{e}->{s}": confusion[(e, s)] for e in STATES for s in STATES},
        "guards": guards,
        "guards_pass": not any(guards.values()),
        "per_case": cases,
    }


def to_markdown(res: dict) -> str:
    lines = [
        "# Match quality evaluation (quality-1)", "",
        f"- Classification: {res['quality_version']}",
        f"- Skills: {res['skills_algorithm_version']}; embeddings: {res['embedding_model_version']}",
        f"- Cases: {res['cases']} (32 synthetic candidates x 3 catalogues), expected {res['expected_counts']}",
        f"- All three states correct: {res['correct']}/{res['cases']}; "
        f"strong vs not strong correct: {res['strong_vs_not_correct']}/{res['cases']}",
        f"- Guards (must be 0): {res['guards']} -> {'pass' if res['guards_pass'] else 'FAIL'}", "",
        "Thresholds were chosen on these same cases, so these numbers are optimistic.", "",
        "## Expected (rows) vs classified (columns)", "",
        "| expected | strong | partial | none |", "|---|---|---|---|",
    ]
    for e in STATES:
        lines.append(f"| {e} | " + " | ".join(str(res["confusion"][f"{e}->{s}"]) for s in STATES) + " |")
    lines += ["", "## Cases", "", "| candidate | catalogue | expected | classified | strong / partial jobs | top job (hybrid) |",
              "|---|---|---|---|---|---|"]
    for c in res["per_case"]:
        mark = "" if c["expected"] == c["state"] else " ✗"
        lines.append(f"| {c['candidate']} | {c['scenario']} | {c['expected']} | {c['state']}{mark} | "
                     f"{c['strong']} / {c['partial']} | {c['top_job']} ({c['top_hybrid']}) |")
    return "\n".join(lines) + "\n"


def main() -> int:
    res = evaluate(audit.embedding_service())
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "match-quality.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    (OUTPUT / "match-quality.md").write_text(to_markdown(res), encoding="utf-8")
    print(f"{res['correct']}/{res['cases']} correct, strong vs not {res['strong_vs_not_correct']}/{res['cases']}, "
          f"guards {res['guards']} -> {'pass' if res['guards_pass'] else 'FAIL'}")
    print(f"Written to {OUTPUT}")
    return 0 if res["guards_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
