"""Evaluate explanation evidence: the golden set, and an audit of every match in the qa-eval runs.

Run from backend/:   python -m evaluation.quality_audit.evidence_eval

1. Golden set (evidence_gold.py): each case is run through the real parser,
   skill matching and explain(); the quoted line and strength must match.
   No embedding model is needed for this part (tests/test_evidence_selection.py runs it,
   with the boundary cases of evidence_gold_boundary.py through check_boundary()).
2. Audit: the 18 qa-eval resumes against the 32 sample jobs with the real model,
   counting where each matched skill's quote comes from and checking that no
   quote fails to name its skill, no candidate-written entry is quoted, and no
   unaccepted suggestion is counted.

Offline and read-only. Writes evaluation/quality_audit/reports/explanation-3/evidence.{json,md}.
"""

import json
import sys
from collections import Counter
from types import SimpleNamespace

from app.modules.ai.explanations.service import EXPLANATION_VERSION, explain, _names
from app.modules.ai.ranking.service import combine, rank_jobs, score_job
from app.modules.ai.similarity.service import SemanticSimilarity
from app.modules.ai.skill_matching.service import match_skills
from app.modules.profiles.schemas import Origin, ProfileProject, ProfileSkill, SkillProvenance
from app.modules.profiles.service import profile_from_extraction
from app.modules.resumes.parsing.pipeline import parse_resume
from app.modules.resumes.parsing.text import clean_text
from evaluation.quality_audit.candidates import RESUMES
from evaluation.quality_audit.evidence_gold import CASES, GOLD_VERSION, GoldCase

_RESUMES = {r.id: r for r in RESUMES}
_MODEL = "gold-set@none"
ADDED_PROJECT = "Cluster lab"
EDITED_LINE = "Built payment APIs with Node.js."


def parsed_profile(candidate: str):
    return profile_from_extraction(parse_resume(clean_text(_RESUMES[candidate].text)))


def case_profile(case: GoldCase):
    profile = parsed_profile(case.candidate)
    if case.setup == "accept_inferred":
        for s in profile.skills:
            if s.provenance == SkillProvenance.INFERRED:
                s.provenance = SkillProvenance.INFERRED_ACCEPTED
    elif case.setup == "candidate_added":
        profile.skills.append(ProfileSkill(name=case.skill, provenance=SkillProvenance.CANDIDATE_ADDED))
        profile.projects.append(ProfileProject(id="added-1", origin=Origin.CANDIDATE, name=ADDED_PROJECT,
                                               description=[f"Ran a {case.skill} cluster for my services."],
                                               technologies=[case.skill]))
    elif case.setup == "edited_entry":
        for entry in profile.experience:
            if any(_names(line, case.skill, "experience") for line in entry.description):
                entry.description = [EDITED_LINE]
                entry.edited = True
    return profile


def explain_job(case: GoldCase):
    """The whole explanation for a one-skill job requiring the case's skill."""
    profile = case_profile(case)
    job = SimpleNamespace(id=f"gold-{case.id}", title="Gold job", description="",
                          skills=[SimpleNamespace(name=case.skill, importance="required")])
    ranked = rank_jobs([combine(job.id, SemanticSimilarity(0.5, _MODEL), match_skills(profile, job))])
    return explain(ranked, profile, {job.id: job})[job.id]


def explain_case(case: GoldCase):
    explanation = explain_job(case)
    return next((s for s in explanation.matched_required if s.skill == case.skill), None)


def check_boundary(case: GoldCase) -> list[str]:
    """Like check(), with the extra "not_counted" strength of evidence-gold-1b."""
    explanation = explain_job(case)
    s = next((s for s in explanation.matched_required if s.skill == case.skill), None)
    if case.strength != "not_counted":
        return check(case, s)
    problems = []
    if s is not None:
        problems.append("unaccepted suggestion counted as matched")
    if case.skill not in explanation.missing_required:
        problems.append("not in the missing list")
    if case.skill not in explanation.unconfirmed_inferred:
        problems.append('not reported as "suggested but not accepted"')
    return problems


def check(case: GoldCase, s) -> list[str]:
    """Differences between the explanation and the gold case (empty = pass)."""
    if s is None:
        return ["skill not matched"]
    got = s.primary_evidence
    problems = []
    if s.evidence_strength != case.strength:
        problems.append(f"strength {s.evidence_strength} != {case.strength}")
    if (got.section if got else None) != case.section:
        problems.append(f"section {got.section if got else None} != {case.section}")
    if (got.text if got else None) != case.line:
        problems.append(f"line {got.text if got else None!r} != {case.line!r}")
    if case.entry is not None and (got.entry_label if got else None) != case.entry:
        problems.append(f"entry {got.entry_label if got else None!r} != {case.entry!r}")
    if case.source is not None and (got.skill if got else None) != case.source:
        problems.append(f"source {got.skill if got else None!r} != {case.source!r}")
    if case.setup == "related" and s.match_type != "related":
        problems.append("not a related match")
    if case.setup == "accept_inferred" and s.provenance != SkillProvenance.INFERRED_ACCEPTED:
        problems.append("not an accepted suggestion")
    if case.setup in ("accept_inferred", "related") and f"{case.skill}: appears" in s.statement:
        problems.append("statement presents the job skill as in the resume")
    if case.setup == "candidate_added":
        own = [e for e in s.supporting_entries if e.label == ADDED_PROJECT]
        if not own or own[0].origin != Origin.CANDIDATE or "entries you added or edited" not in s.statement:
            problems.append("candidate's project not named as theirs")
    if case.setup == "edited_entry":
        if EDITED_LINE in s.statement or any(EDITED_LINE in e.text for e in s.resume_evidence):
            problems.append("edited text quoted as resume text")
        if not any(e.edited for e in s.supporting_entries) or "entries you added or edited" not in s.statement:
            problems.append("edited entry not named as edited")
    return problems


def gold_results() -> list[dict]:
    out = []
    for case in CASES:
        s = explain_case(case)
        out.append({"id": case.id, "candidate": case.candidate, "skill": case.skill, "expected": case.strength,
                    "got": s.evidence_strength if s else None, "problems": check(case, s),
                    "statement": s.statement if s else None})
    return out


def audit(embeddings) -> dict:
    """Every matched skill in the 18 x 32 runs."""
    from evaluation.quality_audit.compare_catalogue import all_jobs
    jobs = all_jobs()
    by_id = {j.id: j for j in jobs}
    job_embeddings = embeddings.embed_jobs(jobs)
    counts, strengths, strengths_top5 = Counter(), Counter(), Counter()
    for r in RESUMES:
        profile = parsed_profile(r.id)
        resume = embeddings.embed_resume(profile)
        ranked = rank_jobs(score_job(j.id, resume, e, profile, j) for j, e in zip(jobs, job_embeddings, strict=True))
        explanations = explain(ranked, profile, by_id)
        own_lines = {line for e in [*profile.experience, *profile.projects]
                     if e.origin == Origin.CANDIDATE or e.edited for line in e.description}
        for item in ranked:
            e = explanations[item.job_id]
            for s in e.matched_required + e.matched_preferred:
                counts["matched"] += 1
                strengths[s.evidence_strength] += 1
                if item.rank <= 5:
                    strengths_top5[s.evidence_strength] += 1
                p = s.primary_evidence
                if p is not None and not _names(p.text, p.skill, p.section):
                    counts["quote_does_not_name_skill"] += 1
                if p is not None and p.text in own_lines:
                    counts["candidate_text_quoted"] += 1
                if s.provenance == SkillProvenance.INFERRED:
                    counts["unaccepted_counted"] += 1
    return {"matched": counts["matched"], "strength": dict(strengths), "strength_top5": dict(strengths_top5),
            "quote_does_not_name_skill": counts["quote_does_not_name_skill"],
            "candidate_text_quoted": counts["candidate_text_quoted"],
            "unaccepted_counted": counts["unaccepted_counted"]}


def to_markdown(res: dict) -> str:
    g = res["gold"]
    passed = sum(not c["problems"] for c in g)
    a = res["audit"]
    lines = [f"# Explanation evidence ({res['explanation_version']}, {res['gold_version']})", "",
             f"Golden set: {passed} of {len(g)} cases pass.", ""]
    lines += [f"- {c['id']} {c['candidate']} {c['skill']}: {'; '.join(c['problems'])}" for c in g if c["problems"]]
    lines += ["", "## Audit: 18 qa-eval resumes x 32 jobs", "",
              f"Matched skills explained: {a['matched']}.", "",
              "| Strength | All | In a top 5 |", "|---|---|---|",
              *[f"| {k} | {a['strength'].get(k, 0)} | {a['strength_top5'].get(k, 0)} |"
                for k in ("work", "mentioned", "listed", "none")], "",
              f"Quotes that don't name their skill: {a['quote_does_not_name_skill']}.  ",
              f"Candidate-written text quoted as resume text: {a['candidate_text_quoted']}.  ",
              f"Unaccepted suggestions counted: {a['unaccepted_counted']}.", ""]
    return "\n".join(lines)


def main() -> int:
    from evaluation.quality_audit import run as audit_run
    res = {"explanation_version": EXPLANATION_VERSION, "gold_version": GOLD_VERSION,
           "gold": gold_results(), "audit": audit(audit_run.embedding_service())}
    out = audit_run.REPORTS / "explanation-3"
    out.mkdir(parents=True, exist_ok=True)
    (out / "evidence.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    (out / "evidence.md").write_text(to_markdown(res), encoding="utf-8")
    print(to_markdown(res))
    failed = any(c["problems"] for c in res["gold"]) or any(
        res["audit"][k] for k in ("quote_does_not_name_skill", "candidate_text_quoted", "unaccepted_counted"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
