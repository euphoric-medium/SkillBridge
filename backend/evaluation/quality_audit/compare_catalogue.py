"""Compare matching on the 20-job and 32-job catalogues with the qa-eval-2 labels.

Run from backend/:   python -m evaluation.quality_audit.compare_catalogue

The algorithm, weights and thresholds are the app's current ones and are not
changed: the only difference between the two runs is the catalogue. The 20-job
run uses qa-eval-1's labels (identical to qa-eval-2 on those jobs) and must
reproduce the hybrid averages in reports/skills-2/qa-eval-1.json, or the script
stops before writing anything.

Offline and read-only: no database, no network. Writes
evaluation/quality_audit/reports/qa-eval-2/comparison.{json,md}. Leaves the
qa-eval-1, skills-2 and quality-1 reports alone. Deterministic.

Reading Recall@5: the 32-job catalogue has more relevant jobs per candidate, so
Recall@5 can fall even when the top five improves. "Relevant in top 5" counts
are reported next to it for that reason.
"""

import json
import statistics
import sys
from collections import Counter
from types import SimpleNamespace

from app.modules.ai.match_quality.service import QUALITY_VERSION, job_tier, run_quality
from app.modules.ai.ranking.service import HYBRID_ALGORITHM_VERSION, rank_jobs, score_job
from app.modules.ai.skill_matching.service import SKILLS_ALGORITHM_VERSION
from app.modules.jobs.sample_jobs import SAMPLE_JOBS
from evaluation import dataset as dev_dataset
from evaluation.dataset import EVALUATION_JOB_IDS
from evaluation.metrics import ndcg_at_k, precision_at_k, recall_at_k
from evaluation.quality_audit import match_quality as mq
from evaluation.quality_audit import run as audit
from evaluation.quality_audit.candidates import RESUMES as QA_EVAL_1
from evaluation.quality_audit.candidates_v2 import (DATASET_VERSION, NEW_JOB_IDS, NEW_JOB_LABELS,
                                                    RELEVANT_THRESHOLD, RESUMES)

K = 5
METRICS = ("P@5", "R@5", "NDCG@5")
OUT = audit.REPORTS / DATASET_VERSION
BASELINE = audit.REPORTS / "skills-2" / "qa-eval-1.json"
QUALITY_BASELINE = audit.REPORTS / "quality-1" / "match-quality.json"


def all_jobs() -> list[SimpleNamespace]:
    """All 32 sample jobs, in the same shape as evaluation.dataset.jobs()."""
    return [SimpleNamespace(id=j["external_id"], title=j["title"], description=j["description"],
                            skills=[SimpleNamespace(**s) for s in j["skills"]]) for j in SAMPLE_JOBS]


def _metrics(ranking: list[str], labels: dict[str, int]) -> dict[str, float]:
    return {"P@5": round(precision_at_k(ranking, labels, K, RELEVANT_THRESHOLD), 4),
            "R@5": round(recall_at_k(ranking, labels, K, RELEVANT_THRESHOLD), 4),
            "NDCG@5": round(ndcg_at_k(ranking, labels, K), 4)}


def run_catalogue(jobs, embeddings, profiles, labels_of) -> dict[str, dict]:
    job_embeddings = embeddings.embed_jobs(jobs)
    titles = {j.id: j.title for j in jobs}
    out = {}
    for r in RESUMES:
        profile = profiles[r.id]
        labels = {j.id: labels_of(r).get(j.id, 0) for j in jobs}
        resume = embeddings.embed_resume(profile)
        ranked = rank_jobs(score_job(j.id, resume, e, profile, j) for j, e in zip(jobs, job_embeddings, strict=True))
        ranking = [x.job_id for x in ranked]
        quality = run_quality(job_tier(x.required_coverage, x.semantic_score) for x in ranked)
        scored = [{"job": x.job_id, "title": titles[x.job_id], "label": labels[x.job_id],
                   "hybrid": round(x.hybrid_score, 2), "tier": job_tier(x.required_coverage, x.semantic_score)}
                  for x in ranked]
        top = [{"job": x.job_id, "title": titles[x.job_id], "label": labels[x.job_id],
                "hybrid": round(x.hybrid_score, 2), "new": x.job_id in NEW_JOB_IDS} for x in ranked[:K]]
        relevant = [j for j, v in labels.items() if v >= RELEVANT_THRESHOLD]
        out[r.id] = {
            "metrics": _metrics(ranking, labels),
            "relevant_jobs": len(relevant),
            "relevant_in_top5": sum(t["label"] >= RELEVANT_THRESHOLD for t in top),
            "ideal_P@5": round(audit.ideal_max(labels, K), 4),
            "best_label": max(labels.values()),
            "top5": top,
            "false_positives": [t for t in top if t["label"] <= 1],
            "relevant_missed": [{"job": j, "title": titles[j], "label": labels[j], "rank": ranking.index(j) + 1}
                                for j in ranking[K:] if labels[j] >= RELEVANT_THRESHOLD],
            "quality": quality.state if quality else None,
            "scored": scored,
        }
    return out


def verify(jobs20, jobs32) -> dict:
    """Stop before ranking if the dataset isn't the one that was approved."""
    ids20, ids32 = [j.id for j in jobs20], [j.id for j in jobs32]
    new_labels = sum(len(v) for v in NEW_JOB_LABELS.values())
    checks = {
        "candidates": len(RESUMES) == 18 and len({r.id for r in RESUMES}) == 18,
        "same_candidates_as_qa_eval_1": [(r.id, r.text) for r in RESUMES] == [(r.id, r.text) for r in QA_EVAL_1],
        "jobs_20": len(ids20) == 20 and ids20 == list(EVALUATION_JOB_IDS),
        "jobs_32": len(ids32) == 32 and ids32[:20] == ids20 and ids32[20:] == list(NEW_JOB_IDS),
        "qa_eval_1_labels_unchanged": all({j: v for j, v in r.labels.items() if j not in NEW_JOB_IDS} == o.labels
                                          for r, o in zip(RESUMES, QA_EVAL_1, strict=True)),
        "new_labels_44": new_labels == 44,
        "labels_reference_catalogue_jobs": all(j in ids32 for r in RESUMES for j in r.labels),
        "labels_in_range": all(v in (1, 2, 3) for r in RESUMES for v in r.labels.values()),
    }
    if not all(checks.values()):
        raise SystemExit(f"Dataset verification failed: {checks}")
    return {**checks, "candidate_count": len(RESUMES), "labelled_pairs_20": sum(len(r.labels) for r in QA_EVAL_1),
            "labelled_pairs_32": sum(len(r.labels) for r in RESUMES), "new_labelled_pairs": new_labels,
            "pairs_32": len(RESUMES) * len(ids32)}


def quality_audit(rows) -> dict:
    """The quality-1 classifier check (match_quality.py), for one catalogue."""
    cases = []
    for cid, row in rows.items():
        keep = {"full": lambda j: True, "no3": lambda j: j["label"] < 3, "no2plus": lambda j: j["label"] < 2}
        for scenario in mq.SCENARIOS:
            left = [j for j in row["scored"] if keep[scenario](j)]
            quality = run_quality(j["tier"] for j in left)
            cases.append({"candidate": cid, "scenario": scenario, "expected": mq.expected([j["label"] for j in left]),
                          "state": quality.state})
    confusion = Counter((c["expected"], c["state"]) for c in cases)
    return {
        "cases": len(cases),
        "correct": sum(c["expected"] == c["state"] for c in cases),
        "strong_vs_not_correct": sum((c["expected"] == "strong") == (c["state"] == "strong") for c in cases),
        "guards": {"none_classed_strong": confusion[("none", "strong")],
                   "strong_classed_none": confusion[("strong", "none")]},
        "confusion": {f"{e}->{s}": confusion[(e, s)] for e in mq.STATES for s in mq.STATES},
        "per_case": cases,
    }


def _mean(rows, key):
    return round(statistics.mean(rows[c]["metrics"][key] for c in rows), 4)


def compare(embeddings) -> dict:
    jobs20, jobs32 = dev_dataset.jobs(), all_jobs()
    verification = verify(jobs20, jobs32)
    profiles = audit.profiles()
    old_labels = {r.id: r.labels for r in QA_EVAL_1}
    before = run_catalogue(jobs20, embeddings, profiles, lambda r: old_labels[r.id])
    after = run_catalogue(jobs32, embeddings, profiles, lambda r: r.labels)

    quality_before, quality_after = quality_audit(before), quality_audit(after)
    baseline_cases = {(c["candidate"], c["scenario"]): c["state"]
                      for c in json.loads(QUALITY_BASELINE.read_text(encoding="utf-8"))["per_case"]
                      if c["dataset"] == "qa-eval-1"}
    if any(baseline_cases[(c["candidate"], c["scenario"])] != c["state"] for c in quality_before["per_case"]):
        raise SystemExit("20-job quality states do not reproduce reports/quality-1/match-quality.json")
    changes = [{"candidate": b["candidate"], "scenario": b["scenario"],
                "before": {"expected": b["expected"], "state": b["state"]},
                "after": {"expected": a["expected"], "state": a["state"]}}
               for b, a in zip(quality_before["per_case"], quality_after["per_case"], strict=True)
               if (b["expected"], b["state"]) != (a["expected"], a["state"])]

    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))["averages"]["hybrid"]
    reproduced = {m: _mean(before, m) for m in METRICS}
    if any(abs(reproduced[m] - baseline[m]) > 1e-4 for m in METRICS):
        raise SystemExit(f"20-job run does not reproduce the skills-2 baseline: {reproduced} vs {baseline}")

    per = []
    for r in RESUMES:
        b, a = before[r.id], after[r.id]
        per.append({
            "id": r.id, "background": r.background,
            "new_strong_fit": any(r.labels.get(j) == 3 for j in NEW_JOB_IDS),
            "before": b, "after": a,
            "delta": {m: round(a["metrics"][m] - b["metrics"][m], 4) for m in METRICS},
            "new_false_positives": [t for t in a["false_positives"] if t["new"]],
            "new_relevant_in_top5": [t for t in a["top5"] if t["new"] and t["label"] >= RELEVANT_THRESHOLD],
        })

    def group(ids):
        ids = set(ids)
        rows = [p for p in per if p["id"] in ids]
        return {"candidates": sorted(ids), **{
            m: {"before": round(statistics.mean(p["before"]["metrics"][m] for p in rows), 4),
                "after": round(statistics.mean(p["after"]["metrics"][m] for p in rows), 4)} for m in METRICS}}

    unsupported = [p["id"] for p in per if p["before"]["best_label"] < 3 and p["after"]["best_label"] == 3]
    untouched = [p["id"] for p in per if not any(r.labels.get(j, 0) >= RELEVANT_THRESHOLD
                                                 for r in RESUMES if r.id == p["id"] for j in NEW_JOB_IDS)]
    diffs = {m: [p["delta"][m] for p in per] for m in METRICS}
    wtr = {m: {"wins": sum(d > 1e-9 for d in diffs[m]), "ties": sum(abs(d) <= 1e-9 for d in diffs[m]),
               "regressions": sum(d < -1e-9 for d in diffs[m])} for m in METRICS}
    for p in per:  # the scored lists are long; the report keeps the top 5 and the misses
        p["before"].pop("scored"), p["after"].pop("scored")
    return {
        "dataset": DATASET_VERSION,
        "verification": verification,
        "wins_ties_regressions": wtr,
        "match_quality": {"version": QUALITY_VERSION, "before": {k: v for k, v in quality_before.items() if k != "per_case"},
                          "after": {k: v for k, v in quality_after.items() if k != "per_case"},
                          "changes": changes},
        "versions": {"ranking": HYBRID_ALGORITHM_VERSION, "skills": SKILLS_ALGORITHM_VERSION,
                     "quality": QUALITY_VERSION, "embedding_model": embeddings.model_version},
        "catalogues": {"before": len(dev_dataset.jobs()), "after": len(SAMPLE_JOBS)},
        "baseline_reproduced": reproduced,
        "averages": {m: {"before": _mean(before, m), "after": _mean(after, m),
                         "mean_change_95ci": audit._bootstrap(diffs[m])} for m in METRICS},
        "ideal_P@5": {"before": round(statistics.mean(before[c]["ideal_P@5"] for c in before), 4),
                      "after": round(statistics.mean(after[c]["ideal_P@5"] for c in after), 4)},
        "relevant_in_top5": {"before": sum(before[c]["relevant_in_top5"] for c in before),
                             "after": sum(after[c]["relevant_in_top5"] for c in after)},
        "false_positives_in_top5": {"before": sum(len(before[c]["false_positives"]) for c in before),
                                    "after": sum(len(after[c]["false_positives"]) for c in after),
                                    "new_jobs": sum(len(p["new_false_positives"]) for p in per)},
        "quality_states": {"before": {c: before[c]["quality"] for c in before},
                           "after": {c: after[c]["quality"] for c in after}},
        "groups": {"previously_unsupported": group(unsupported), "no_new_relevant_job": group(untouched)},
        "per_candidate": per,
    }


def _fmt_top(top):
    return "; ".join(f"{t['job'][-3:]}{'*' if t['new'] else ''} ({t['label']})" for t in top)


def to_markdown(res: dict) -> str:
    av, g = res["averages"], res["groups"]
    lines = [
        f"# 20-job vs 32-job catalogue ({res['dataset']})", "",
        f"Ranking {res['versions']['ranking']}; skills {res['versions']['skills']}; "
        f"embedding model {res['versions']['embedding_model']}. Same algorithm and thresholds in both runs.", "",
        "Labels: one author, written before ranking the 32-job catalogue, not reviewed blind by a second person. "
        "Treat this as an internal check, not an independent benchmark.", "",
        "## Averages over 18 candidates", "",
        "| Metric | 20 jobs | 32 jobs | Mean change, 95% CI |", "|---|---|---|---|",
        *[f"| {m} | {av[m]['before']} | {av[m]['after']} | {av[m]['mean_change_95ci']} |" for m in METRICS],
        f"| Best possible P@5 | {res['ideal_P@5']['before']} | {res['ideal_P@5']['after']} | |", "",
        f"Relevant jobs in top 5, all candidates: {res['relevant_in_top5']['before']} -> "
        f"{res['relevant_in_top5']['after']}.  ",
        f"Top-5 jobs labelled 0 or 1: {res['false_positives_in_top5']['before']} -> "
        f"{res['false_positives_in_top5']['after']} ({res['false_positives_in_top5']['new_jobs']} of them new jobs).",
        "", "Recall@5 has a larger denominator on 32 jobs (more relevant jobs per candidate), so compare it "
        "with the relevant-in-top-5 counts.", "",
        "## Dataset verification", "",
        *[f"- {k.replace('_', ' ')}: {v}" for k, v in res["verification"].items()], "",
        "## Candidate wins, ties and regressions (32 jobs vs 20)", "",
        "| Metric | Wins | Ties | Regressions |", "|---|---|---|---|",
        *[f"| {m} | {x['wins']} | {x['ties']} | {x['regressions']} |" for m, x in res["wins_ties_regressions"].items()],
        "",
        "## Groups", "",
        "| Group | Candidates | P@5 | R@5 | NDCG@5 |", "|---|---|---|---|---|",
        *[f"| {name.replace('_', ' ')} | {', '.join(x['candidates'])} | "
          + " | ".join(f"{x[m]['before']} -> {x[m]['after']}" for m in METRICS) + " |" for name, x in g.items()],
        "", "## Per candidate", "",
        "Top 5 as job number (label); * marks a new job.", "",
        "| Candidate | Match state | P@5 | NDCG@5 | Top 5, 20 jobs | Top 5, 32 jobs |", "|---|---|---|---|---|---|",
    ]
    for p in res["per_candidate"]:
        b, a = p["before"], p["after"]
        lines.append(f"| {p['id']} {p['background']} | {b['quality']} -> {a['quality']} | "
                     f"{b['metrics']['P@5']} -> {a['metrics']['P@5']} | "
                     f"{b['metrics']['NDCG@5']} -> {a['metrics']['NDCG@5']} | {_fmt_top(b['top5'])} | "
                     f"{_fmt_top(a['top5'])} |")
    fps = [(p["id"], t) for p in res["per_candidate"] for t in p["new_false_positives"]]
    lines += ["", "## New jobs in a top 5 with label 0 or 1", ""]
    lines += [f"- {cid}: {t['title']} ({t['job']}), label {t['label']}, hybrid {t['hybrid']}" for cid, t in fps] or ["None."]
    missed = [(p["id"], m) for p in res["per_candidate"] for m in p["after"]["relevant_missed"]
              if m["job"] in NEW_JOB_IDS]
    lines += ["", "## New relevant jobs outside the top 5", ""]
    lines += [f"- {cid}: {m['title']} ({m['job']}), label {m['label']}, rank {m['rank']}" for cid, m in missed] or ["None."]
    q = res["match_quality"]
    lines += ["", "## Match-quality classifier (quality-1, thresholds unchanged)", "",
              "18 candidates x 3 scenarios (full catalogue; label-3 jobs removed; label-2+ jobs removed). "
              "The 20-job states reproduce reports/quality-1 for these candidates.", "",
              "| | 20 jobs | 32 jobs |", "|---|---|---|",
              f"| Correct (of {q['before']['cases']}) | {q['before']['correct']} | {q['after']['correct']} |",
              f"| Strong vs not strong correct | {q['before']['strong_vs_not_correct']} | "
              f"{q['after']['strong_vs_not_correct']} |",
              *[f"| Guard: {g.replace('_', ' ')} | {q['before']['guards'][g]} | {q['after']['guards'][g]} |"
                for g in q["before"]["guards"]], "",
              "Expected -> classified counts:", "",
              "| Pair | 20 jobs | 32 jobs |", "|---|---|---|",
              *[f"| {k} | {q['before']['confusion'][k]} | {q['after']['confusion'][k]} |" for k in q["before"]["confusion"]
                if q["before"]["confusion"][k] or q["after"]["confusion"][k]],
              "", "Cases whose expected or classified state changed (expected/classified):", ""]
    lines += [f"- {c['candidate']} {c['scenario']}: {c['before']['expected']}/{c['before']['state']} -> "
              f"{c['after']['expected']}/{c['after']['state']}" for c in q["changes"]] or ["None."]
    return "\n".join(lines) + "\n"


def main() -> int:
    res = compare(audit.embedding_service())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "comparison.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    (OUT / "comparison.md").write_text(to_markdown(res), encoding="utf-8")
    print(to_markdown(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
