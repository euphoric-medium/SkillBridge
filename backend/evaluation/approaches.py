"""The three ranking approaches compared. Each returns job ids, best first.

A. keyword   Share of the job's skills (required and preferred, unweighted,
             normalised with the shared taxonomy) found among the candidate's
             EXPLICIT skills: matched / total. Jobs with no skills score 0.
             Ties: job id. Deliberately simpler than the production skill
             score (no required/preferred weights, explicit skills only).
B. semantic  Cosine similarity between the resume and job embeddings, using the
             production embedding and similarity services. Ties: job id.
C. hybrid    The production hybrid ranking (score_job + rank_jobs), unchanged,
             with its own documented tie-breaks.
"""

from app.modules.ai.embeddings.service import EmbeddingService
from app.modules.ai.ranking.service import rank_jobs, score_job
from app.modules.ai.similarity.service import compare_embeddings
from app.modules.profiles.schemas import SkillProvenance, StructuredProfile
from app.modules.resumes.parsing.skill_catalog import skill_key

APPROACHES = ("keyword", "semantic", "hybrid")


def keyword_scores(profile: StructuredProfile, jobs) -> dict[str, float]:
    explicit = {skill_key(s.name) for s in profile.skills if s.provenance == SkillProvenance.EXPLICIT}
    scores = {}
    for job in jobs:
        wanted = {skill_key(s.name) for s in job.skills}
        scores[job.id] = len(wanted & explicit) / len(wanted) if wanted else 0.0
    return scores


def _order(scores: dict[str, float]) -> list[str]:
    return [job_id for job_id, _ in sorted(scores.items(), key=lambda item: (-item[1], item[0]))]


def rank_all(profile: StructuredProfile, jobs, embeddings: EmbeddingService, job_embeddings) -> dict:
    """{approach: {"ranking": [job ids], "scores": {job id: score}}} for one candidate."""
    resume = embeddings.embed_resume(profile)
    keyword = keyword_scores(profile, jobs)
    semantic = {job.id: compare_embeddings(resume, emb).cosine for job, emb in zip(jobs, job_embeddings, strict=True)}
    hybrid = rank_jobs(score_job(job.id, resume, emb, profile, job) for job, emb in zip(jobs, job_embeddings, strict=True))
    return {
        "keyword": {"ranking": _order(keyword), "scores": keyword},
        "semantic": {"ranking": _order(semantic), "scores": semantic},
        "hybrid": {"ranking": [r.job_id for r in hybrid], "scores": {r.job_id: r.hybrid_score for r in hybrid}},
    }
