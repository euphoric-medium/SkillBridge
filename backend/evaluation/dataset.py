"""SkillBridge DEVELOPMENT evaluation dataset "dev-eval-1".

NOT REAL USER DATA. Every candidate below is fictional, written for testing:
no names, contact details, employers or institutions of real people. The job
catalogue is the app's own SAMPLE listings (app/modules/jobs/sample_jobs.py),
which are also fictional.

Relevance labels (0-3) were assigned by hand by the developer, per candidate
and job, using the rubric below, BEFORE looking at any algorithm's ranking.
Unlisted jobs are 0. Because the same person wrote the labels, the jobs and the
algorithms, the labels may share the algorithms' assumptions (see LIMITATIONS).

Rubric
    3  strong fit: the candidate's target role family, and they have most core skills
    2  good fit: same or adjacent role family, or most skills with a seniority/stack gap
    1  weak fit: some transferable skills, but a different role or stack
    0  not relevant
"""

import hashlib
import json
from dataclasses import dataclass, field
from types import SimpleNamespace

from app.modules.jobs.sample_jobs import SAMPLE_JOBS
from app.modules.profiles.schemas import (
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
    ProfileValue,
    StructuredProfile,
)

DATASET_VERSION = "dev-eval-1"

# The jobs the labels were written for. The sample catalogue has grown since (sample-021 on):
# those jobs have no labels here, and counting them as label 0 ("not relevant") would be wrong,
# so both datasets keep ranking against these 20. Label the new jobs in a new dataset version.
EVALUATION_JOB_IDS = tuple(f"sample-{n:03d}" for n in range(1, 21))
EVALUATION_JOBS = [j for j in SAMPLE_JOBS if j["external_id"] in EVALUATION_JOB_IDS]
RELEVANT_THRESHOLD = 2  # a job is "relevant" for Precision/Recall when its label is >= 2

LIMITATIONS = [
    "Small: 14 synthetic candidates and 20 synthetic jobs, so one label can move an average noticeably.",
    "Labels were assigned by one person (the developer), who also wrote the jobs and the algorithms; "
    "there is no second annotator and no agreement measure.",
    "Candidates and jobs are written in tidy, consistent English; real resumes and listings are messier.",
    "Every candidate is ranked against the same 20 jobs, so K=10 already covers half the catalogue.",
    "Labels judge role fit only; location, seniority preferences and employment type are ignored.",
]


@dataclass(frozen=True)
class Candidate:
    id: str
    description: str  # what this test case is meant to probe
    profile: StructuredProfile
    labels: dict[str, int] = field(default_factory=dict)  # job external_id -> 0..3; missing = 0


def _profile(explicit=(), inferred=(), accepted=(), added=(), summary=None, experience=(), projects=(),
             education=()) -> StructuredProfile:
    skills = ([ProfileSkill(name=n, provenance="explicit") for n in explicit]
              + [ProfileSkill(name=n, provenance="inferred", reason="Suggested by the parser.") for n in inferred]
              + [ProfileSkill(name=n, provenance="inferred_accepted", reason="Suggested by the parser.")
                 for n in accepted]
              + [ProfileSkill(name=n, provenance="candidate_added") for n in added])
    return StructuredProfile(
        summary=ProfileValue(value=summary, origin="extracted") if summary else None,
        skills=skills,
        experience=[ProfileExperience(id=f"e{i}", origin="extracted", title=t, organization=o,
                                      description=list(d), skills=list(s))
                    for i, (t, o, d, s) in enumerate(experience, 1)],
        projects=[ProfileProject(id=f"p{i}", origin="extracted", name=n, description=list(d),
                                 technologies=list(t)) for i, (n, d, t) in enumerate(projects, 1)],
        education=[ProfileEducation(id=f"d{i}", origin="extracted", degree=g, field_of_study=f)
                   for i, (g, f) in enumerate(education, 1)],
    )


BTECH_CS = ("B.Tech", "Computer Science")

CANDIDATES: list[Candidate] = [
    Candidate("dev-c01", "Python backend fresher with a clear skill list",
              _profile(explicit=["Python", "FastAPI", "SQL", "PostgreSQL", "Git", "REST APIs"],
                       summary="Final-year student who builds backend web services.",
                       experience=[("Backend Intern", "a fictional payments startup",
                                    ["Built REST APIs in Python for an invoicing service.",
                                     "Wrote SQL queries and database migrations."], ["FastAPI"])],
                       projects=[("Library API", ["A REST API for lending books."], ["FastAPI", "PostgreSQL"])],
                       education=[BTECH_CS]),
              {"sample-001": 3, "sample-005": 3, "sample-002": 2, "sample-010": 2, "sample-015": 2,
               "sample-003": 1, "sample-004": 1, "sample-013": 1, "sample-016": 1, "sample-017": 1,
               "sample-019": 1}),
    Candidate("dev-c02", "Java and Spring Boot backend graduate",
              _profile(explicit=["Java", "Spring Boot", "SQL", "Object-Oriented Programming", "Hibernate",
                                 "Unit Testing", "Git"],
                       experience=[("Software Engineering Intern", "a fictional logistics company",
                                    ["Developed Spring Boot services and JUnit tests."], ["Java"])],
                       education=[BTECH_CS]),
              {"sample-004": 3, "sample-011": 3, "sample-012": 3, "sample-001": 1, "sample-003": 1,
               "sample-005": 1, "sample-015": 1}),
    Candidate("dev-c03", "React frontend developer",
              _profile(explicit=["React", "JavaScript", "HTML", "CSS", "TypeScript", "Redux", "Git"],
                       summary="Frontend developer who enjoys accessible, responsive interfaces.",
                       projects=[("Recipe Finder", ["A responsive single-page app for searching recipes."],
                                  ["React", "Redux"])],
                       education=[BTECH_CS]),
              {"sample-006": 3, "sample-007": 3, "sample-008": 2, "sample-009": 2, "sample-003": 1,
               "sample-010": 1}),
    Candidate("dev-c04", "MERN full-stack developer",
              _profile(explicit=["MongoDB", "Express.js", "React", "Node.js", "JavaScript", "Docker"],
                       projects=[("Event Board", ["Full-stack app with a Node.js API and a React client."],
                                  ["MongoDB", "Express.js", "React", "Node.js"])],
                       education=[("BCA", "Computer Applications")]),
              {"sample-009": 3, "sample-003": 3, "sample-006": 2, "sample-007": 2, "sample-008": 1,
               "sample-010": 1}),
    Candidate("dev-c05", "Data analyst with BI tools",
              _profile(explicit=["SQL", "Excel", "Power BI", "Tableau", "Python", "Pandas", "Data Analysis"],
                       summary="Analyst who turns sales data into dashboards.",
                       experience=[("Data Analyst Intern", "a fictional retail chain",
                                    ["Built weekly sales dashboards in Power BI."], ["Excel"])],
                       education=[("B.Sc", "Statistics")]),
              {"sample-013": 3, "sample-014": 3, "sample-015": 2, "sample-002": 1, "sample-016": 1}),
    Candidate("dev-c06", "Machine learning graduate (NLP projects)",
              _profile(explicit=["Python", "Machine Learning", "scikit-learn", "Pandas", "NumPy", "PyTorch",
                                 "Natural Language Processing"],
                       projects=[("Review Classifier", ["Trained a sentiment model on product reviews."],
                                  ["PyTorch", "scikit-learn"])],
                       education=[("M.Tech", "Artificial Intelligence")]),
              {"sample-016": 3, "sample-017": 3, "sample-002": 2, "sample-001": 1, "sample-013": 1,
               "sample-014": 1, "sample-015": 1}),
    Candidate("dev-c07", "DevOps-focused graduate",
              _profile(explicit=["Linux", "Docker", "Kubernetes", "AWS", "CI/CD", "Terraform", "Bash", "Git"],
                       experience=[("DevOps Intern", "a fictional SaaS company",
                                    ["Maintained CI/CD pipelines and Docker images."], ["Docker"])],
                       education=[BTECH_CS]),
              {"sample-018": 3, "sample-019": 3, "sample-020": 1, "sample-015": 1}),
    Candidate("dev-c08", "Cloud support fresher (AWS added by the candidate)",
              _profile(explicit=["Linux", "Bash", "Python", "Computer Networks"], added=["AWS"],
                       summary="Fresher interested in cloud operations and support.",
                       education=[("B.Sc", "Information Technology")]),
              {"sample-019": 3, "sample-018": 2, "sample-020": 2, "sample-002": 1}),
    Candidate("dev-c09", "Security-minded networking graduate",
              _profile(explicit=["Linux", "Computer Networks", "Python", "Bash"],
                       summary="Graduate interested in network security and incident response.",
                       projects=[("Home Lab", ["Monitored network traffic and hardened a Linux server."],
                                  ["Linux"])],
                       education=[("B.Tech", "Electronics and Communication")]),
              {"sample-020": 3, "sample-019": 2, "sample-018": 1}),
    Candidate("dev-c10", "Python backend developer who lists only one skill (rest is in prose)",
              _profile(explicit=["Python"],
                       experience=[("Junior Developer", "a fictional travel startup",
                                    ["Built REST APIs with FastAPI and stored bookings in PostgreSQL.",
                                     "Packaged services with Docker and used Git for version control."], [])],
                       education=[BTECH_CS]),
              {"sample-001": 3, "sample-005": 3, "sample-002": 2, "sample-010": 2, "sample-015": 2,
               "sample-016": 1, "sample-019": 1}),
    Candidate("dev-c11", "Frontend learner whose JavaScript/HTML are only inferred (not accepted)",
              _profile(explicit=["React"], inferred=["JavaScript", "HTML"], accepted=["CSS"],
                       projects=[("Portfolio Site", ["Personal portfolio built with React components."],
                                  ["React"])],
                       education=[("BCA", "Computer Applications")]),
              {"sample-006": 3, "sample-007": 3, "sample-008": 2, "sample-009": 1}),
    Candidate("dev-c12", "Mechanical engineer moving into data analysis",
              _profile(explicit=["Excel", "MATLAB", "Python"],
                       summary="Mechanical engineer who analysed test data and now wants a data analyst role.",
                       experience=[("Graduate Engineer Trainee", "a fictional manufacturing firm",
                                    ["Analysed machine test data in Excel and wrote summary reports."], [])],
                       education=[("B.E.", "Mechanical Engineering")]),
              {"sample-014": 3, "sample-013": 2, "sample-002": 1, "sample-016": 1, "sample-017": 1}),
    Candidate("dev-c13", "Java graduate trainee profile (fundamentals)",
              _profile(explicit=["Java", "Object-Oriented Programming", "Data Structures and Algorithms", "C++",
                                 "DBMS"],
                       education=[BTECH_CS]),
              {"sample-011": 3, "sample-012": 3, "sample-004": 2}),
    Candidate("dev-c14", "Django and React full-stack fresher",
              _profile(explicit=["Python", "Django", "React", "PostgreSQL", "REST APIs", "Git"],
                       projects=[("Course Portal", ["Django REST backend with a React front end."],
                                  ["Django", "React"])],
                       education=[BTECH_CS]),
              {"sample-010": 3, "sample-005": 3, "sample-001": 2, "sample-002": 2, "sample-006": 1,
               "sample-007": 1, "sample-015": 1}),
]


def jobs() -> list[SimpleNamespace]:
    """The evaluation catalogue as plain objects (id = external_id), in catalogue order."""
    return [SimpleNamespace(id=j["external_id"], title=j["title"], description=j["description"],
                            skills=[SimpleNamespace(**s) for s in j["skills"]]) for j in EVALUATION_JOBS]


def label(candidate: Candidate, job_id: str) -> int:
    return candidate.labels.get(job_id, 0)


def fingerprint() -> str:
    """SHA-256 of the whole dataset (profiles, labels and jobs): changes if anything changes."""
    payload = {
        "version": DATASET_VERSION,
        "candidates": [{"id": c.id, "profile": c.profile.model_dump(mode="json"), "labels": c.labels}
                       for c in CANDIDATES],
        "jobs": EVALUATION_JOBS,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
