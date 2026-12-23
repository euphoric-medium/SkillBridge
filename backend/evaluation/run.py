"""Run the development evaluation and write the comparison report.

Run from backend/:   python -m evaluation.run [--output DIR]

Writes <DIR>/dev-eval-1.json and <DIR>/dev-eval-1.md (default DIR: evaluation/reports).
Deterministic: no timestamps or randomness, so the same code, data and model give
byte-identical reports. Uses the cached embedding model (downloads it once if allowed).
Never touches the database or the production API.
"""

import argparse
import json
import platform
import statistics
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.service import EmbeddingService, get_embedding_service
from app.modules.ai.embeddings.text import JOB_TEXT_VERSION, RESUME_TEXT_VERSION
from app.modules.ai.ranking.service import HYBRID_ALGORITHM_VERSION
from app.modules.ai.skill_matching.service import SKILLS_ALGORITHM_VERSION
from evaluation import dataset
from evaluation.approaches import APPROACHES, rank_all
from evaluation.metrics import ndcg_at_k, precision_at_k, recall_at_k

KS = (5, 10)
HEADLINE = "NDCG@10"
DEFAULT_OUTPUT = Path(__file__).parent / "reports"


def _metric_names() -> list[str]:
    return [f"{name}@{k}" for k in KS for name in ("P", "R", "NDCG")]


def _metrics(ranking: list[str], labels: dict[str, int]) -> dict[str, float]:
    out = {}
    for k in KS:
        out[f"P@{k}"] = precision_at_k(ranking, labels, k, dataset.RELEVANT_THRESHOLD)
        out[f"R@{k}"] = recall_at_k(ranking, labels, k, dataset.RELEVANT_THRESHOLD)
        out[f"NDCG@{k}"] = ndcg_at_k(ranking, labels, k)
    return {name: round(value, 4) for name, value in out.items()}


def _package(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "not installed"


def evaluate(embeddings: EmbeddingService | None = None) -> dict:
    embeddings = embeddings or get_embedding_service()
    jobs = dataset.jobs()
    titles = {job.id: job.title for job in jobs}
    job_embeddings = embeddings.embed_jobs(jobs)  # once, reused for every candidate

    per_query = []
    for candidate in dataset.CANDIDATES:
        labels = {job.id: dataset.label(candidate, job.id) for job in jobs}
        rankings = rank_all(candidate.profile, jobs, embeddings, job_embeddings)
        per_query.append({
            "candidate": candidate.id,
            "description": candidate.description,
            "relevant_jobs": sum(1 for v in labels.values() if v >= dataset.RELEVANT_THRESHOLD),
            "metrics": {a: _metrics(rankings[a]["ranking"], labels) for a in APPROACHES},
            "top5": {a: [f"{titles[j]} [{labels[j]}]" for j in rankings[a]["ranking"][:5]] for a in APPROACHES},
        })

    averages = {a: {m: round(statistics.fmean(q["metrics"][a][m] for q in per_query), 4) for m in _metric_names()}
                for a in APPROACHES}
    all_labels = [dataset.label(c, job.id) for c in dataset.CANDIDATES for job in jobs]
    config = EmbeddingModelConfig.from_settings()
    results = {
        "dataset": {
            "version": dataset.DATASET_VERSION,
            "note": "Development evaluation dataset: synthetic candidates and sample jobs, not real user data.",
            "fingerprint": dataset.fingerprint(),
            "candidates": len(dataset.CANDIDATES),
            "jobs": len(jobs),
            "judgements": len(all_labels),
            "label_distribution": {str(v): all_labels.count(v) for v in range(4)},
            "relevant_threshold": dataset.RELEVANT_THRESHOLD,
            "relevant_per_query": [q["relevant_jobs"] for q in per_query],
        },
        "versions": {
            "embedding_model_name": config.model_name,
            "embedding_model_version": embeddings.model_version,
            "resume_text_version": RESUME_TEXT_VERSION,
            "job_text_version": JOB_TEXT_VERSION,
            "skills_algorithm_version": SKILLS_ALGORITHM_VERSION,
            "ranking_algorithm_version": HYBRID_ALGORITHM_VERSION,
            "python": platform.python_version(),
            "sentence-transformers": _package("sentence-transformers"),
            "torch": _package("torch"),
            "numpy": _package("numpy"),
        },
        "ks": list(KS),
        "averages": averages,
        "per_query": per_query,
        "comparisons": _comparisons(per_query),
        "limitations": dataset.LIMITATIONS,
    }
    results["observations"] = _observations(results)
    return results


def _comparisons(per_query: list[dict]) -> dict:
    """Per-query head-to-head counts on the headline metric (better / equal / worse)."""
    out = {}
    for a, b in (("hybrid", "semantic"), ("hybrid", "keyword"), ("semantic", "keyword")):
        diffs = [q["metrics"][a][HEADLINE] - q["metrics"][b][HEADLINE] for q in per_query]
        out[f"{a}_vs_{b}"] = {"better": sum(d > 1e-9 for d in diffs), "equal": sum(abs(d) <= 1e-9 for d in diffs),
                              "worse": sum(d < -1e-9 for d in diffs),
                              "mean_difference": round(statistics.fmean(diffs), 4)}
    return out


def _observations(results: dict) -> list[str]:
    """Plain statements derived only from the numbers above (no claims beyond them)."""
    avg, per_query, n = results["averages"], results["per_query"], len(results["per_query"])
    order = sorted(APPROACHES, key=lambda a: -avg[a][HEADLINE])
    lines = [f"Mean {HEADLINE}: " + ", ".join(f"{a} {avg[a][HEADLINE]:.3f}" for a in order) + "."]
    for name, c in results["comparisons"].items():
        a, b = name.split("_vs_")
        lines.append(f"{a} vs {b} on {HEADLINE}: better on {c['better']}, equal on {c['equal']}, "
                     f"worse on {c['worse']} of {n} candidates (mean difference {c['mean_difference']:+.3f}).")
    for a in APPROACHES:
        scores = sorted(per_query, key=lambda q: q["metrics"][a][HEADLINE])
        worst, best = scores[0], scores[-1]
        lines.append(f"{a}: weakest on {worst['candidate']} ({worst['description']}, {HEADLINE} "
                     f"{worst['metrics'][a][HEADLINE]:.3f}); strongest on {best['candidate']} "
                     f"({best['metrics'][a][HEADLINE]:.3f}).")
    gap = avg[order[0]][HEADLINE] - avg[order[1]][HEADLINE]
    lines.append(f"The gap between the top two approaches is {gap:.3f} {HEADLINE} over only {n} synthetic "
                 "candidates labelled by one person; treat it as an indication, not proof of superiority.")
    return lines


def to_markdown(results: dict) -> str:
    d, v, metrics = results["dataset"], results["versions"], _metric_names()
    out = [f"# SkillBridge matching evaluation: {d['version']}", "",
           f"> {d['note']}", "",
           "## Dataset", "",
           f"- Candidates: {d['candidates']} (fictional profiles); jobs: {d['jobs']} (sample catalogue); "
           f"judgements: {d['judgements']}",
           f"- Label distribution (0-3): {d['label_distribution']}",
           f"- Relevant for Precision/Recall: label >= {d['relevant_threshold']}; relevant jobs per candidate: "
           f"{min(d['relevant_per_query'])}-{max(d['relevant_per_query'])}",
           f"- Dataset fingerprint: `{d['fingerprint'][:16]}`", "",
           "## Versions", ""]
    out += [f"- {key}: `{value}`" for key, value in v.items()]
    out += ["", "## Overall averages", "", "| Approach | " + " | ".join(metrics) + " |",
            "|---|" + "---|" * len(metrics)]
    out += [f"| {a} | " + " | ".join(f"{results['averages'][a][m]:.3f}" for m in metrics) + " |" for a in APPROACHES]
    out += ["", f"## Per-candidate {HEADLINE} and P@5", "",
            "| Candidate | Case | Relevant | " + " | ".join(f"{a} {HEADLINE}" for a in APPROACHES) + " | "
            + " | ".join(f"{a} P@5" for a in APPROACHES) + " |",
            "|---|---|---|" + "---|" * (2 * len(APPROACHES))]
    for q in results["per_query"]:
        out.append(f"| {q['candidate']} | {q['description']} | {q['relevant_jobs']} | "
                   + " | ".join(f"{q['metrics'][a][HEADLINE]:.3f}" for a in APPROACHES) + " | "
                   + " | ".join(f"{q['metrics'][a]['P@5']:.2f}" for a in APPROACHES) + " |")
    out += ["", "## Observations", ""] + [f"- {line}" for line in results["observations"]]
    out += ["", "## Limitations", ""] + [f"- {line}" for line in results["limitations"]]
    out += ["", "## Top 5 per candidate ([label])", ""]
    for q in results["per_query"]:
        out.append(f"**{q['candidate']}**: {q['description']}")
        out += [f"- {a}: " + "; ".join(q["top5"][a]) for a in APPROACHES]
        out.append("")
    return "\n".join(out)


def write_reports(results: dict, output: Path) -> tuple[Path, Path]:
    output.mkdir(parents=True, exist_ok=True)
    stem = output / results["dataset"]["version"]
    json_path, md_path = stem.with_suffix(".json"), stem.with_suffix(".md")
    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(to_markdown(results) + "\n", encoding="utf-8")
    return json_path, md_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    results = evaluate()
    json_path, md_path = write_reports(results, args.output)
    print("\n".join(results["observations"]))
    print(f"\nReports: {md_path}\n         {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
