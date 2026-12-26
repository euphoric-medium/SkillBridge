"""Matching-quality audit: rankings, metrics, explanation checks and catalogue analysis.

Run from backend/:   python -m evaluation.quality_audit.run

Offline and read-only: no database, no network (the cached embedding model is
required), no change to any application code or setting. Reuses the existing
evaluation code (evaluation.approaches, evaluation.metrics) unchanged, and also
re-runs dev-eval-1 on the current model for comparison.

Writes evaluation/quality_audit/reports/qa-eval-1.{json,md} and
evaluation/quality_audit/reports/dev-eval-1-rerun/dev-eval-1.{json,md}.
Deterministic: fixed bootstrap seed, no timestamps.
"""

import itertools
import json
import re
import statistics
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.onnx_embedder import OnnxEmbedder
from app.modules.ai.embeddings.service import EmbeddingService
from app.modules.ai.embeddings.text import job_text, resume_text
from app.modules.ai.explanations.service import explain
from app.modules.ai.ranking.service import SCORE_MEANING, rank_jobs, score_job
from app.modules.profiles.schemas import COUNTED_PROVENANCES, SkillProvenance
from app.modules.profiles.service import profile_from_extraction
from app.modules.resumes.parsing.pipeline import parse_resume
from app.modules.resumes.parsing.skill_catalog import SKILLS, skill_key
from app.modules.resumes.parsing.text import clean_text
from evaluation import dataset as dev_dataset
from evaluation import run as dev_run
from evaluation.approaches import APPROACHES, rank_all
from evaluation.metrics import ndcg_at_k, precision_at_k, recall_at_k
from evaluation.quality_audit.candidates import DATASET_VERSION, RELEVANT_THRESHOLD, RESUMES

KS = (5, 10)
METRICS = [f"{m}@{k}" for k in KS for m in ("P", "R", "NDCG")]
REPORTS = Path(__file__).parent / "reports"
BOOTSTRAP_SAMPLES, SEED = 10_000, 20261226

# Missing job skill -> skills a human would treat as close evidence for it (judgement, for the audit only).
RELATED = {
    "CI/CD": {"Jenkins", "GitHub Actions"},
    "Spring": {"Spring Boot"},
    "PyTorch": {"TensorFlow", "Keras"},
    "Machine Learning": {"Deep Learning", "TensorFlow", "Keras", "scikit-learn", "PyTorch"},
    "SQL": {"MySQL", "PostgreSQL"},
    "JavaScript": {"TypeScript"},
    "Power BI": {"Tableau"},
    "Tableau": {"Power BI"},
    "Node.js": {"Express.js"},
    "Data Analysis": {"Pandas", "Tableau", "Power BI"},
    "Unit Testing": {"Selenium"},
}


def embedding_service() -> EmbeddingService:
    config = replace(EmbeddingModelConfig.from_settings(), allow_download=False)
    return EmbeddingService(OnnxEmbedder(config))


def profiles():
    out = {}
    for r in RESUMES:
        parsed = parse_resume(clean_text(r.text))
        out[r.id] = profile_from_extraction(parsed)
    return out


def _metrics(ranking, labels):
    out = {}
    for k in KS:
        out[f"P@{k}"] = precision_at_k(ranking, labels, k, RELEVANT_THRESHOLD)
        out[f"R@{k}"] = recall_at_k(ranking, labels, k, RELEVANT_THRESHOLD)
        out[f"NDCG@{k}"] = ndcg_at_k(ranking, labels, k)
    return {k: round(v, 4) for k, v in out.items()}


def _bootstrap(diffs: list[float]) -> tuple[float, float]:
    rng = np.random.default_rng(SEED)
    values = np.array(diffs)
    means = values[rng.integers(0, len(values), size=(BOOTSTRAP_SAMPLES, len(values)))].mean(axis=1)
    return round(float(np.percentile(means, 2.5)), 4), round(float(np.percentile(means, 97.5)), 4)


def _mentions(text: str, skill: str) -> bool:
    """Does the raw resume text mention this skill (name or taxonomy alias), case-insensitively?"""
    names = {skill, *SKILLS.get(skill, [])}
    return any(re.search(r"(?<![\w.+#])" + re.escape(n) + r"(?![\w+#])", text, re.IGNORECASE) for n in names)


def ideal_max(labels, k):
    """Best possible P@k given how many relevant jobs exist (P@k divides by k)."""
    return min(k, sum(1 for v in labels.values() if v >= RELEVANT_THRESHOLD)) / k


# ---------------- explanation audit ----------------

def audit_explanations(resume, profile, ranked, jobs_by_id):
    explanations = explain(ranked, profile, jobs_by_id)
    counted = {skill_key(s.name): s for s in profile.skills if s.provenance in COUNTED_PROVENANCES}
    unaccepted = {skill_key(s.name) for s in profile.skills if s.provenance == SkillProvenance.INFERRED}
    profile_text = resume_text(profile).lower()
    findings = {
        "matched_not_in_profile": [], "matched_unaccepted_inferred": [], "explicit_without_evidence": [],
        "explicit_evidence_only_skills_list": 0, "explicit_matched_total": 0,
        "missing_but_written_in_resume": [], "missing_with_related_skill": [], "arithmetic_mismatch": [],
        "shared_term_not_in_both": [], "unconfirmed_suggestions": [], "top5_low_required_coverage": [],
        "probability_wording": [],
    }
    for r in ranked:
        e = explanations[r.job_id]
        job = jobs_by_id[r.job_id]
        title = job.title
        for m in list(r.matched_required) + list(r.matched_preferred):
            key = skill_key(m.candidate_skill)
            if key not in counted:
                findings["matched_not_in_profile"].append(f"{title}: {m.skill}")
            if m.provenance == SkillProvenance.INFERRED:
                findings["matched_unaccepted_inferred"].append(f"{title}: {m.skill}")
        for s in e.matched_required + e.matched_preferred:
            if s.provenance == SkillProvenance.EXPLICIT:
                findings["explicit_matched_total"] += 1
                if not s.evidence_available:
                    findings["explicit_without_evidence"].append(f"{title}: {s.skill}")
                if s.resume_evidence and all(ev.section == "skills" for ev in s.resume_evidence) \
                        and not s.supporting_entries:
                    findings["explicit_evidence_only_skills_list"] += 1
        for missing in list(r.missing_required) + list(r.missing_preferred):
            kind = "required" if missing in r.missing_required else "preferred"
            if _mentions(resume.text, missing):
                findings["missing_but_written_in_resume"].append(f"{title}: {missing} ({kind})")
            related = {name for name in RELATED.get(missing, set()) if skill_key(name) in counted}
            if related and not _mentions(resume.text, missing):
                findings["missing_with_related_skill"].append(
                    f"{title}: {missing} ({kind}) missing, profile has {', '.join(sorted(related))}")
            if skill_key(missing) in unaccepted:
                findings["unconfirmed_suggestions"].append(f"{title}: {missing}")
        total = e.semantic_component.contribution + e.skill_component.contribution
        if abs(total - r.hybrid_score) > 0.02:
            findings["arithmetic_mismatch"].append(f"{title}: {total:.2f} vs {r.hybrid_score:.2f}")
        job_lines = (title + " " + job.description).lower()
        for term in e.semantic.shared_terms:
            if not (_mentions(job_lines, term) and _mentions(profile_text, term)):
                findings["shared_term_not_in_both"].append(f"{title}: {term}")
        if r.rank <= 5 and r.required_coverage is not None and r.required_coverage < 50:
            findings["top5_low_required_coverage"].append(
                f"#{r.rank} {title}: required {r.required_coverage:.0f}%, semantic {r.semantic_score:.1f}, "
                f"hybrid {r.hybrid_score:.1f} [label {resume.labels.get(r.job_id, 0)}]")
        text = " ".join(st for st in e.statements if st != SCORE_MEANING).lower()  # the disclaimer itself is fine
        if re.search(r"\b(chance|likely to be hired|probability of (getting|being))\b", text):
            findings["probability_wording"].append(title)
    sample = explanations[ranked[0].job_id].statements
    return findings, sample


# ---------------- catalogue analysis ----------------

def catalogue(jobs, job_embeddings, rankings_by_candidate):
    vectors = np.array([e.vector for e in job_embeddings])
    sims = vectors @ vectors.T / np.outer(np.linalg.norm(vectors, axis=1), np.linalg.norm(vectors, axis=1))
    keys = [{skill_key(s.name) for s in j.skills} for j in jobs]
    pairs = []
    for a, b in itertools.combinations(range(len(jobs)), 2):
        jacc = len(keys[a] & keys[b]) / len(keys[a] | keys[b])
        pairs.append({"a": jobs[a].title, "b": jobs[b].title, "cosine": round(float(sims[a, b]), 3),
                      "skill_jaccard": round(jacc, 3)})
    off_diag = sims[~np.eye(len(jobs), dtype=bool)]
    skill_freq = {}
    for j in jobs:
        for s in j.skills:
            skill_freq.setdefault(s.name, {"required": 0, "preferred": 0})[s.importance] += 1
    used = {skill_key(s) for s in skill_freq}
    unused = sorted(s for s in SKILLS if skill_key(s) not in used)
    exposure = {j.id: {"title": j.title, "top5": 0, "top5_not_relevant": 0} for j in jobs}
    for labels, ranking in rankings_by_candidate:
        for job_id in ranking[:5]:
            exposure[job_id]["top5"] += 1
            if labels.get(job_id, 0) < RELEVANT_THRESHOLD:
                exposure[job_id]["top5_not_relevant"] += 1
    return {
        "most_similar_by_text": sorted(pairs, key=lambda p: -p["cosine"])[:10],
        "most_similar_by_skills": sorted(pairs, key=lambda p: -p["skill_jaccard"])[:8],
        "text_cosine_between_jobs": {"min": round(float(off_diag.min()), 3), "mean": round(float(off_diag.mean()), 3),
                                     "max": round(float(off_diag.max()), 3)},
        "skill_frequency": dict(sorted(skill_freq.items(), key=lambda kv: -sum(kv[1].values()))),
        "taxonomy_skills_in_no_job": unused,
        "jobs": [{"id": j.id, "title": j.title, "required": sum(s.importance == "required" for s in j.skills),
                  "preferred": sum(s.importance == "preferred" for s in j.skills),
                  "description_words": len(j.description.split()), "job_text_words": len(job_text(j).split())}
                 for j in jobs],
        "hybrid_top5_exposure": sorted(exposure.values(), key=lambda v: -v["top5"]),
    }


# ---------------- offline what-if variants (computed here only; the app is unchanged) ----------------

WEIGHTS = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0)


def _accept_inferred(profile):
    skills = [s.model_copy(update={"provenance": SkillProvenance.INFERRED_ACCEPTED})
              if s.provenance == SkillProvenance.INFERRED else s for s in profile.skills]
    return profile.model_copy(update={"skills": skills})


def what_if(embeddings, jobs, job_embeddings, cases):
    """cases: [(profile, labels)]. Mean NDCG@5/P@5 for other semantic weights, and with inferred skills accepted."""
    rows = {}
    scored = []
    for profile, labels in cases:
        emb = embeddings.embed_resume(profile)
        scored.append(([score_job(j.id, emb, e, profile, j) for j, e in zip(jobs, job_embeddings)], labels))
    for w in WEIGHTS:
        nd, pr = [], []
        for scores, labels in scored:
            value = {s.job_id: s.semantic_score if s.skill_score is None else w * s.semantic_score
                     + (1 - w) * s.skill_score for s in scores}
            ranking = [j for j, _ in sorted(value.items(), key=lambda kv: (-round(kv[1], 6), kv[0]))]
            nd.append(ndcg_at_k(ranking, labels, 5))
            pr.append(precision_at_k(ranking, labels, 5, RELEVANT_THRESHOLD))
        rows[f"semantic_weight_{w:.1f}"] = {"NDCG@5": round(statistics.fmean(nd), 4), "P@5": round(statistics.fmean(pr), 4)}
    nd, pr = [], []
    for profile, labels in cases:
        accepted = _accept_inferred(profile)
        emb = embeddings.embed_resume(accepted)
        ranking = [r.job_id for r in rank_jobs(score_job(j.id, emb, e, accepted, j) for j, e in zip(jobs, job_embeddings))]
        nd.append(ndcg_at_k(ranking, labels, 5))
        pr.append(precision_at_k(ranking, labels, 5, RELEVANT_THRESHOLD))
    rows["hybrid_0.6_with_inferred_accepted"] = {"NDCG@5": round(statistics.fmean(nd), 4), "P@5": round(statistics.fmean(pr), 4)}
    return rows


# ---------------- main evaluation ----------------

def evaluate(embeddings: EmbeddingService):
    jobs = dev_dataset.jobs()
    jobs_by_id = {j.id: j for j in jobs}
    titles = {j.id: j.title for j in jobs}
    job_embeddings = embeddings.embed_jobs(jobs)
    profs = profiles()

    per = []
    hybrid_rankings = []
    score_by_label = {a: {str(v): [] for v in range(4)} for a in APPROACHES}
    for r in RESUMES:
        profile = profs[r.id]
        labels = {j.id: r.labels.get(j.id, 0) for j in jobs}
        rankings = rank_all(profile, jobs, embeddings, job_embeddings)
        resume_emb = embeddings.embed_resume(profile)
        ranked = rank_jobs(score_job(j.id, resume_emb, e, profile, j) for j, e in zip(jobs, job_embeddings))
        findings, sample = audit_explanations(r, profile, ranked, jobs_by_id)
        hybrid_rankings.append((labels, rankings["hybrid"]["ranking"]))
        for a in APPROACHES:
            for job_id, score in rankings[a]["scores"].items():
                score_by_label[a][str(labels[job_id])].append(score)
        cosines = sorted(rankings["semantic"]["scores"].values())
        by_rank = {x.job_id: x for x in ranked}
        per.append({
            "id": r.id, "background": r.background, "probe": r.probe,
            "parsed": {
                "explicit": [s.name for s in profile.skills if s.provenance == SkillProvenance.EXPLICIT],
                "inferred_unaccepted": [s.name for s in profile.skills if s.provenance == SkillProvenance.INFERRED],
                "experience": len(profile.experience), "projects": len(profile.projects),
                "education": len(profile.education), "resume_text_words": len(resume_text(profile).split()),
            },
            "relevant": sum(v >= RELEVANT_THRESHOLD for v in labels.values()),
            "ideal_P@5": round(ideal_max(labels, 5), 2),
            "metrics": {a: _metrics(rankings[a]["ranking"], labels) for a in APPROACHES},
            "top5": {a: [{"job": titles[j], "label": labels[j], "score": round(rankings[a]["scores"][j], 3)}
                         for j in rankings[a]["ranking"][:5]] for a in APPROACHES},
            "hybrid_top1": {"job": titles[ranked[0].job_id], "hybrid": round(ranked[0].hybrid_score, 1),
                            "semantic": round(ranked[0].semantic_score, 1),
                            "skill": None if ranked[0].skill_score is None else round(ranked[0].skill_score, 1),
                            "label": labels[ranked[0].job_id]},
            "semantic_cosine_range": [round(cosines[0], 3), round(cosines[-1], 3)],
            "best_relevant_rank_hybrid": min((by_rank[j].rank for j, v in labels.items() if v >= 2), default=None),
            "explanations": findings,
            "sample_explanation_top1": sample,
        })

    averages = {a: {m: round(statistics.fmean(p["metrics"][a][m] for p in per), 4) for m in METRICS}
                for a in APPROACHES}
    ideal = {"P@5": round(statistics.fmean(p["ideal_P@5"] for p in per), 4)}
    groups = sorted({p["background"] for p in per})
    by_background = {g: {a: {m: round(statistics.fmean(p["metrics"][a][m] for p in per if p["background"] == g), 3)
                             for m in ("P@5", "NDCG@5", "NDCG@10")} for a in APPROACHES} for g in groups}
    comparisons = {}
    for a, b in (("hybrid", "semantic"), ("hybrid", "keyword"), ("semantic", "keyword")):
        comparisons[f"{a}_vs_{b}"] = {}
        for m in ("NDCG@5", "P@5", "NDCG@10"):
            diffs = [p["metrics"][a][m] - p["metrics"][b][m] for p in per]
            low, high = _bootstrap(diffs)
            comparisons[f"{a}_vs_{b}"][m] = {
                "better": sum(d > 1e-9 for d in diffs), "equal": sum(abs(d) <= 1e-9 for d in diffs),
                "worse": sum(d < -1e-9 for d in diffs), "mean_diff": round(statistics.fmean(diffs), 4),
                "ci95": [low, high]}
    scores = {a: {lab: ({"n": len(v), "mean": round(statistics.fmean(v), 3), "min": round(min(v), 3),
                         "max": round(max(v), 3)} if v else {"n": 0}) for lab, v in d.items()}
              for a, d in score_by_label.items()}
    cases = [(profs[r.id], {j.id: r.labels.get(j.id, 0) for j in jobs}) for r in RESUMES]
    dev_cases = [(c.profile, {j.id: dev_dataset.label(c, j.id) for j in jobs}) for c in dev_dataset.CANDIDATES]
    what_ifs = {"qa-eval-1": what_if(embeddings, jobs, job_embeddings, cases),
                "dev-eval-1": what_if(embeddings, jobs, job_embeddings, dev_cases)}
    return {
        "what_if": what_ifs,
        "dataset": {"version": DATASET_VERSION, "candidates": len(RESUMES), "jobs": len(jobs),
                    "judgements": len(RESUMES) * len(jobs),
                    "label_distribution": {str(v): sum(r.labels.get(j.id, 0) == v for r in RESUMES for j in jobs)
                                           for v in range(4)},
                    "relevant_threshold": RELEVANT_THRESHOLD},
        "model_version": embeddings.model_version,
        "averages": averages, "ideal_average": ideal, "by_background": by_background,
        "comparisons": comparisons, "scores_by_label": scores, "per_candidate": per,
        "catalogue": catalogue(jobs, job_embeddings, hybrid_rankings),
    }


def to_markdown(res) -> str:
    out = [f"# Matching quality audit: {res['dataset']['version']}", "",
           f"Model: `{res['model_version']}`. Dataset: {res['dataset']}", "",
           "## Averages", "", "| Approach | " + " | ".join(METRICS) + " |", "|---|" + "---|" * len(METRICS)]
    out += [f"| {a} | " + " | ".join(f"{res['averages'][a][m]:.3f}" for m in METRICS) + " |" for a in APPROACHES]
    out += [f"\nBest possible mean P@5 given the labels: {res['ideal_average']['P@5']:.3f}", "",
            "## Paired comparisons", ""]
    for name, d in res["comparisons"].items():
        for m, c in d.items():
            out.append(f"- {name} {m}: better {c['better']}, equal {c['equal']}, worse {c['worse']}, "
                       f"mean {c['mean_diff']:+.3f}, 95% CI {c['ci95']}")
    out += ["", "## By background", ""]
    for g, d in res["by_background"].items():
        out.append(f"- {g}: " + "; ".join(f"{a} " + ", ".join(f"{m} {v:.2f}" for m, v in d[a].items())
                                          for a in APPROACHES))
    out += ["", "## Scores by label", ""]
    for a, d in res["scores_by_label"].items():
        out.append(f"- {a}: " + "; ".join(f"label {lab}: {v}" for lab, v in d.items()))
    out += ["", "## What-if (offline only)", ""]
    for name, rows in res["what_if"].items():
        out.append(f"- {name}: " + "; ".join(f"{k} {v}" for k, v in rows.items()))
    out += ["", "## Per candidate", ""]
    for p in res["per_candidate"]:
        out.append(f"### {p['id']} ({p['background']}): {p['probe']}")
        out.append(f"- parsed: {p['parsed']}")
        out.append(f"- relevant {p['relevant']}, ideal P@5 {p['ideal_P@5']}, semantic cosine range "
                   f"{p['semantic_cosine_range']}, hybrid top-1 {p['hybrid_top1']}, best relevant rank "
                   f"{p['best_relevant_rank_hybrid']}")
        for a in APPROACHES:
            m = p["metrics"][a]
            out.append(f"- {a} P@5 {m['P@5']:.2f} NDCG@5 {m['NDCG@5']:.3f} NDCG@10 {m['NDCG@10']:.3f}: "
                       + "; ".join(f"{t['job']} [{t['label']}] {t['score']}" for t in p["top5"][a]))
        f = p["explanations"]
        out.append("- explanations: " + json.dumps({k: v for k, v in f.items() if v}, ensure_ascii=False))
        out.append("")
    out += ["## Catalogue", "", "```", json.dumps(res["catalogue"], indent=1, ensure_ascii=False), "```"]
    return "\n".join(out)


def main() -> int:
    embeddings = embedding_service()
    res = evaluate(embeddings)
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / f"{DATASET_VERSION}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n",
                                                    encoding="utf-8")
    (REPORTS / f"{DATASET_VERSION}.md").write_text(to_markdown(res) + "\n", encoding="utf-8")
    dev = dev_run.evaluate(embeddings)  # the older dataset, on today's model, written elsewhere
    dev_run.write_reports(dev, REPORTS / "dev-eval-1-rerun")
    print(json.dumps(res["averages"], indent=1))
    print("dev-eval-1 rerun:", json.dumps(dev["averages"]))
    print(f"Reports in {REPORTS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
