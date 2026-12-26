"""Job catalogue: listing, filters, keyword search, details, visibility, constraints, seed."""

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.modules.jobs import seed, service
from app.modules.jobs.models import Job, JobSkill
from app.modules.jobs.sample_jobs import SAMPLE_JOBS
from app.modules.jobs.schemas import JobIn
from app.modules.resumes.parsing.skill_catalog import SKILLS, skill_key
from tests.test_embeddings import real  # noqa: F401  (a fixture)

SOURCE = "test source"
DESCRIPTION = "A test listing with enough words in its description to pass validation easily."


@pytest.fixture
def db_jobs(db):
    """The test session, with every pre-existing job hidden (rolled back after the test)."""
    db.execute(update(Job).values(status="inactive"))
    db.flush()
    return db


@pytest.fixture
def auth(make_user):
    return make_user("jobs-reader@example.com")


@pytest.fixture
def add_job(db_jobs):
    counter = iter(range(1, 10_000))

    def _add(**overrides) -> Job:
        data = {
            "external_id": f"t-{next(counter)}",
            "title": "Backend Developer",
            "company_name": "Test Company",
            "description": DESCRIPTION,
            "location": "Pune, Maharashtra",
            "is_remote": False,
            "category": "backend_development",
            "employment_type": "full_time",
            "experience_level": "fresher",
            "application_url": "https://example.com/job",
            "skills": [{"name": "Python", "importance": "required"}],
            "posted_days_ago": 0,
        }
        status = overrides.pop("status", "active")
        is_sample = overrides.pop("is_sample", False)
        data.update(overrides)
        job, _ = service.upsert_job(db_jobs, JobIn(**data), SOURCE, is_sample=is_sample)
        db_jobs.flush()
        job.status = status
        db_jobs.flush()
        return job

    return _add


def titles(response):
    assert response.status_code == 200, response.text
    return [item["title"] for item in response.json()["items"]]


# ---------- auth ----------

@pytest.mark.parametrize("path", ["/api/v1/jobs", "/api/v1/jobs/search?q=python",
                                  f"/api/v1/jobs/{uuid.uuid4()}"])
def test_login_required(client, db_jobs, path):
    assert client.get(path).status_code == 401


# ---------- listing and pagination ----------

def test_list_is_newest_first_with_skills(client, auth, add_job):
    add_job(title="Older Role", posted_days_ago=5)
    add_job(title="Newer Role", posted_days_ago=1,
            skills=[{"name": "Python", "importance": "required"},
                    {"name": "Docker", "importance": "preferred"}])
    body = client.get("/api/v1/jobs", headers=auth).json()
    assert [i["title"] for i in body["items"]] == ["Newer Role", "Older Role"]
    first = body["items"][0]
    assert first["required_skills"] == ["Python"]
    assert first["preferred_skills"] == ["Docker"]
    assert "description" not in first  # details only on the detail endpoint
    assert (body["total"], body["page"], body["page_size"], body["pages"]) == (2, 1, 20, 1)


def test_pagination(client, auth, add_job):
    for n in range(5):
        add_job(title=f"Role {n}", posted_days_ago=n)  # Role 0 newest
    page1 = client.get("/api/v1/jobs?page=1&page_size=2", headers=auth).json()
    page3 = client.get("/api/v1/jobs?page=3&page_size=2", headers=auth).json()
    beyond = client.get("/api/v1/jobs?page=4&page_size=2", headers=auth).json()
    assert [i["title"] for i in page1["items"]] == ["Role 0", "Role 1"]
    assert [i["title"] for i in page3["items"]] == ["Role 4"]
    assert (page1["total"], page1["pages"]) == (5, 3)
    assert beyond["items"] == [] and beyond["total"] == 5


def test_empty_catalogue(client, auth, db_jobs):
    body = client.get("/api/v1/jobs", headers=auth).json()
    assert body == {"items": [], "total": 0, "page": 1, "page_size": 20, "pages": 0}


@pytest.mark.parametrize("query", ["page=0", "page_size=0", "page_size=101", "page=abc"])
def test_invalid_pagination_rejected(client, auth, db_jobs, query):
    assert client.get(f"/api/v1/jobs?{query}", headers=auth).status_code == 422


# ---------- filters ----------

@pytest.fixture
def varied_jobs(add_job):
    add_job(title="Pune Fresher FT", location="Pune, Maharashtra",
            experience_level="fresher", employment_type="full_time")
    add_job(title="Bengaluru Intern", location="Bengaluru, Karnataka", category="frontend_development",
            experience_level="internship", employment_type="internship", company_name="Other Org")
    add_job(title="Remote Entry Contract", location=None, is_remote=True,
            experience_level="entry_level", employment_type="contract", category="cloud_devops")
    add_job(title="Pune Entry FT", location="Pune, Maharashtra",
            experience_level="entry_level", employment_type="full_time")


@pytest.mark.parametrize(("query", "expected"), [
    ("location=pune", {"Pune Fresher FT", "Pune Entry FT"}),          # partial, any case
    ("remote=true", {"Remote Entry Contract"}),
    ("experience_level=internship", {"Bengaluru Intern"}),
    ("employment_type=contract", {"Remote Entry Contract"}),
    ("category=frontend_development", {"Bengaluru Intern"}),
    ("company=other", {"Bengaluru Intern"}),
    ("location=pune&experience_level=entry_level", {"Pune Entry FT"}),  # combined with AND
    ("location=pune&employment_type=internship", set()),
])
def test_filters(client, auth, varied_jobs, query, expected):
    assert set(titles(client.get(f"/api/v1/jobs?{query}", headers=auth))) == expected


@pytest.mark.parametrize("query", ["experience_level=senior", "employment_type=freelance",
                                   "category=sales", "remote=maybe"])
def test_unknown_filter_values_rejected(client, auth, db_jobs, query):
    assert client.get(f"/api/v1/jobs?{query}", headers=auth).status_code == 422


# ---------- search ----------

@pytest.fixture
def searchable_jobs(add_job):
    add_job(title="Python Developer", company_name="Alpha Labs")
    add_job(title="Data Analyst", company_name="Beta Retail",
            description="Analyse sales data with SQL and Excel. " + DESCRIPTION)
    add_job(title="Frontend Developer", company_name="Gamma Python Tools")
    add_job(title="100% Remote_Role", company_name="Delta", location=None, is_remote=True)


@pytest.mark.parametrize(("q", "expected"), [
    ("python", {"Python Developer", "Frontend Developer"}),  # title, or company "Gamma Python Tools"
    ("PYTHON", {"Python Developer", "Frontend Developer"}),  # any case
    ("excel", {"Data Analyst"}),                            # description
    ("python developer", {"Python Developer", "Frontend Developer"}),  # each word may match a different field
    ("python analyst", set()),                              # every word must match
    ("developer", {"Python Developer", "Frontend Developer"}),
    ("kotlin", set()),
    ("100%", {"100% Remote_Role"}),                         # "%" matched literally
    ("e_r", {"100% Remote_Role"}),                          # "_" matched literally
    ("%%", set()),                                          # wildcards alone match nothing
    ("__", set()),
])
def test_search(client, auth, searchable_jobs, q, expected):
    response = client.get("/api/v1/jobs/search", params={"q": q}, headers=auth)
    assert set(titles(response)) == expected


def test_search_with_filters_and_pagination(client, auth, searchable_jobs):
    response = client.get("/api/v1/jobs/search", params={"q": "developer", "company": "alpha",
                                                          "page_size": 1}, headers=auth)
    body = response.json()
    assert titles(response) == ["Python Developer"]
    assert (body["total"], body["pages"]) == (1, 1)


@pytest.mark.parametrize("params", [{}, {"q": "a"}, {"q": "x" * 201}])
def test_search_query_validated(client, auth, db_jobs, params):
    assert client.get("/api/v1/jobs/search", params=params, headers=auth).status_code == 422


# ---------- details ----------

def test_job_detail(client, auth, add_job):
    job = add_job(title="Detail Role", skills=[
        {"name": "reactjs", "importance": "required"},
        {"name": "Node", "importance": "preferred"},
    ])
    body = client.get(f"/api/v1/jobs/{job.id}", headers=auth).json()
    assert body["id"] == str(job.id)
    assert body["title"] == "Detail Role"
    assert body["description"] == DESCRIPTION
    assert body["application_url"] == "https://example.com/job"
    assert body["source_name"] == SOURCE
    assert body["skills"] == [
        {"name": "React", "normalized_name": "react", "importance": "required"},
        {"name": "Node.js", "normalized_name": "node.js", "importance": "preferred"},
    ]
    assert body["required_skills"] == ["React"] and body["preferred_skills"] == ["Node.js"]
    assert "external_id" not in body


def test_unknown_job_is_404(client, auth, db_jobs):
    response = client.get(f"/api/v1/jobs/{uuid.uuid4()}", headers=auth)
    assert response.status_code == 404
    assert response.json() == {"detail": "Job not found."}


def test_invalid_job_id_is_422(client, auth, db_jobs):
    assert client.get("/api/v1/jobs/not-a-uuid", headers=auth).status_code == 422


# ---------- visibility ----------

def test_inactive_jobs_are_never_shown(client, auth, add_job):
    add_job(title="Open Python Role")
    hidden = add_job(title="Closed Python Role", status="inactive")
    assert titles(client.get("/api/v1/jobs", headers=auth)) == ["Open Python Role"]
    assert titles(client.get("/api/v1/jobs/search?q=python", headers=auth)) == ["Open Python Role"]
    assert client.get(f"/api/v1/jobs/{hidden.id}", headers=auth).status_code == 404


def test_sample_jobs_hidden_in_production(client, auth, add_job, monkeypatch):
    add_job(title="Real Role")
    sample = add_job(title="Sample Role", is_sample=True)
    assert set(titles(client.get("/api/v1/jobs", headers=auth))) == {"Real Role", "Sample Role"}

    monkeypatch.setattr(service, "get_settings", lambda: SimpleNamespace(app_env="production"))
    assert titles(client.get("/api/v1/jobs", headers=auth)) == ["Real Role"]
    assert titles(client.get("/api/v1/jobs/search?q=role", headers=auth)) == ["Real Role"]
    assert client.get(f"/api/v1/jobs/{sample.id}", headers=auth).status_code == 404


def test_sample_jobs_shown_in_a_staging_demo(client, auth, add_job, monkeypatch):
    """A demo deployment runs as APP_ENV=staging: the labelled sample listings stay visible."""
    sample = add_job(title="Sample Role", is_sample=True)
    monkeypatch.setattr(service, "get_settings", lambda: SimpleNamespace(app_env="staging"))
    assert titles(client.get("/api/v1/jobs", headers=auth)) == ["Sample Role"]
    assert client.get(f"/api/v1/jobs/{sample.id}", headers=auth).json()["is_sample"] is True


def test_sample_flag_is_shown(client, auth, add_job):
    job = add_job(is_sample=True)
    assert client.get(f"/api/v1/jobs/{job.id}", headers=auth).json()["is_sample"] is True


# ---------- upsert and skills ----------

def test_upsert_updates_in_place_and_replaces_skills(db_jobs, add_job):
    job = add_job(external_id="same", title="First Title")
    data = JobIn(external_id="same", title="Second Title", company_name="Test Company",
                 description=DESCRIPTION, location="Pune", category="backend_development",
                 employment_type="full_time", experience_level="fresher",
                 skills=[{"name": "Java", "importance": "required"}])
    updated, created = service.upsert_job(db_jobs, data, SOURCE, is_sample=False)
    db_jobs.flush()
    assert not created and updated.id == job.id
    assert updated.title == "Second Title"
    assert [s.name for s in updated.skills] == ["Java"]


def test_duplicate_skills_are_merged(add_job):
    job = add_job(skills=[{"name": "React", "importance": "required"},
                          {"name": "React.js", "importance": "preferred"},
                          {"name": "  python  ", "importance": "required"}])
    assert [(s.name, s.importance) for s in job.skills] == [("React", "required"), ("Python", "required")]


@pytest.mark.parametrize("bad", [
    {"description": "too short"},
    {"application_url": "http://insecure.example.com"},
    {"skills": []},
    {"employment_type": "freelance"},
    {"unexpected": "field"},
])
def test_job_input_validated(bad):
    data = {"external_id": "x", "title": "Valid Title", "company_name": "Co", "description": DESCRIPTION,
            "location": "Pune", "category": "ai_ml", "employment_type": "full_time",
            "experience_level": "fresher", "skills": [{"name": "Python", "importance": "required"}]}
    with pytest.raises(ValueError):
        JobIn(**{**data, **bad})


# ---------- database constraints ----------

def _raw_job(**overrides) -> Job:
    values = {"title": "Raw", "company_name": "Raw Co", "description": DESCRIPTION, "location": "Pune",
              "is_remote": False, "category": "ai_ml", "employment_type": "full_time",
              "experience_level": "fresher", "status": "active", "is_sample": False}
    return Job(**{**values, **overrides})


@pytest.mark.parametrize("overrides", [
    {"status": "deleted"},
    {"category": "sales"},
    {"employment_type": "freelance"},
    {"experience_level": "senior"},
    {"location": None, "is_remote": False},  # must have a location or be remote
])
def test_db_rejects_invalid_jobs(db_jobs, overrides):
    with db_jobs.begin_nested():
        db_jobs.add(_raw_job(**overrides))
        with pytest.raises(IntegrityError):
            db_jobs.flush()


def test_db_rejects_duplicate_listing(db_jobs):
    with db_jobs.begin_nested():
        db_jobs.add_all([_raw_job(source_name="s", external_id="1"),
                         _raw_job(source_name="s", external_id="1")])
        with pytest.raises(IntegrityError):
            db_jobs.flush()


def test_db_rejects_duplicate_skill_and_bad_importance(db_jobs):
    job = _raw_job()
    db_jobs.add(job)
    db_jobs.flush()
    for rows in ([("Python", "python", "required"), ("python", "python", "preferred")],
                 [("Python", "python", "optional")]):
        with db_jobs.begin_nested():
            db_jobs.add_all([JobSkill(job_id=job.id, name=n, normalized_name=k, importance=i, position=p)
                             for p, (n, k, i) in enumerate(rows)])
            with pytest.raises(IntegrityError):
                db_jobs.flush()


def test_deleting_job_deletes_its_skills(db_jobs, add_job):
    job = add_job(skills=[{"name": "Python", "importance": "required"}])
    job_id = job.id
    db_jobs.delete(job)
    db_jobs.flush()
    assert db_jobs.scalars(select(JobSkill).where(JobSkill.job_id == job_id)).all() == []


# ---------- seed ----------

def test_seed_is_idempotent_and_marked_as_sample(db_jobs):
    created, updated = seed.seed_sample_jobs(db_jobs)
    assert created + updated == len(SAMPLE_JOBS) == 32
    ids = set(db_jobs.scalars(select(Job.id).where(Job.source_name == seed.SAMPLE_SOURCE)))

    assert seed.seed_sample_jobs(db_jobs) == (0, 32)
    jobs = db_jobs.scalars(select(Job).where(Job.source_name == seed.SAMPLE_SOURCE)).all()
    assert {j.id for j in jobs} == ids and len(jobs) == 32
    for job in jobs:
        assert job.is_sample and job.status == "active"
        assert job.company_name.endswith("(Sample)")
        assert job.description.startswith("[Sample listing - not a real vacancy]")
        assert job.application_url.startswith("https://example.com/skillbridge-sample-jobs/")
        assert any(s.importance == "required" for s in job.skills)


def test_seed_refuses_in_production(monkeypatch):
    monkeypatch.setattr(seed, "get_settings", lambda: SimpleNamespace(app_env="production"))
    monkeypatch.setattr(seed, "_session_factory", lambda: pytest.fail("must not open a session"))
    assert seed.main() == 1


# ---------- the sample catalogue itself ----------

def test_sample_ids_are_unique_and_in_order():
    assert [j["external_id"] for j in SAMPLE_JOBS] == [f"sample-{n:03d}" for n in range(1, len(SAMPLE_JOBS) + 1)]


ADDED = [j for j in SAMPLE_JOBS if j["external_id"] >= "sample-021"]


@pytest.mark.parametrize("job", ADDED, ids=lambda j: j["external_id"])
def test_added_jobs_only_ask_for_skills_a_resume_can_show(job):
    """Every skill of the added jobs is in the parser's catalogue, so an extracted resume skill can match it."""
    names = [s["name"] for s in job["skills"]]
    assert set(names) <= set(SKILLS), set(names) - set(SKILLS)
    assert len({skill_key(n) for n in names}) == len(names)  # no skill twice
    assert sum(s["importance"] == "required" for s in job["skills"]) >= 3


def test_titles_are_distinct():
    titles = [j["title"] for j in SAMPLE_JOBS]
    assert len(set(titles)) == len(titles)


def test_every_sample_job_fits_the_model_window(real):  # noqa: F811
    """The model reads 256 tokens; a job text past that would lose the end of its description."""
    jobs = [SimpleNamespace(title=j["title"], description=j["description"],
                            skills=[SimpleNamespace(**s) for s in j["skills"]]) for j in SAMPLE_JOBS]
    truncated = [j["external_id"] for j, e in zip(SAMPLE_JOBS, real.embed_jobs(jobs)) if e.truncated]
    assert truncated == []
