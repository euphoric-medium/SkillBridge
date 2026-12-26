"""Matching API: runs, results, history, ownership, failures and history immutability (real PostgreSQL).

Most tests use a fast fake embedding model so they don't depend on downloaded
weights; one test runs the real model if it is cached.
"""

import copy
import uuid
from dataclasses import replace

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.core.config import get_settings
from app.modules.ai.embeddings.base import EmbeddingModelUnavailableError
from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.onnx_embedder import OnnxEmbedder
from app.modules.ai.embeddings.service import EmbeddingService
from app.modules.ai.match_quality.service import QUALITY_VERSION, job_tier
from app.modules.ai.ranking.service import HYBRID_ALGORITHM_VERSION
from app.modules.ai.skill_matching.service import SKILLS_ALGORITHM_VERSION
from app.modules.jobs import service as job_service
from app.modules.jobs.models import Job
from app.modules.jobs.schemas import JobIn
from app.modules.matching import service as matching_service
from app.modules.matching.models import MatchResult, MatchRun
from app.modules.resumes.models import Resume
from app.modules.users.models import User
from tests import resume_files as files
from tests.test_embeddings import FakeModel

MATCHES = "/api/v1/matches"
RESUMES = "/api/v1/resumes"
CONFIG = EmbeddingModelConfig.from_settings()
DESCRIPTION = "A listing used by the matching tests, long enough to pass the catalogue's validation."


# ---------- fixtures ----------

@pytest.fixture(autouse=True)
def storage_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "resume_storage_dir", str(tmp_path / "resumes"))


def fake_embeddings(model=None) -> EmbeddingService:
    return EmbeddingService(OnnxEmbedder(CONFIG, loader=lambda c, local: model or FakeModel()))


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    """Use the fast fake model unless a test swaps in something else."""
    service = fake_embeddings()
    monkeypatch.setattr(matching_service, "get_embedding_service", lambda: service)
    return service


@pytest.fixture
def catalogue(db):
    """Hide every existing job (rolled back after the test); return a function that adds one."""
    db.execute(update(Job).values(status="inactive"))
    db.flush()
    counter = iter(range(1, 10_000))

    def add(title="Backend Developer", required=("Python",), preferred=(), status="active", **extra) -> Job:
        skills = ([{"name": s, "importance": "required"} for s in required]
                  + [{"name": s, "importance": "preferred"} for s in preferred])
        no_skills = not skills
        if no_skills:  # the catalogue's input needs one skill; it is removed below
            skills = [{"name": "Placeholder", "importance": "required"}]
        data = {"external_id": f"m-{next(counter)}", "title": title, "company_name": "Test Company",
                "description": DESCRIPTION, "location": "Pune", "category": "backend_development",
                "employment_type": "full_time", "experience_level": "fresher", "skills": skills, **extra}
        job, _ = job_service.upsert_job(db, JobIn(**data), "matching tests", is_sample=False)
        db.flush()
        job.status = status
        if no_skills:
            job.skills.clear()
        db.flush()
        return job

    return add


@pytest.fixture
def owner(make_user):
    return make_user("asha.matching@example.com")


def upload(client, headers, data=None, name="asha.docx"):
    response = client.post(RESUMES, headers=headers,
                           files={"file": (name, data or files.sample_docx(), "application/octet-stream")})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def confirm(client, headers, resume_id, revision=1):
    response = client.post(f"{RESUMES}/{resume_id}/profile/confirm", headers=headers,
                           json={"revision_number": revision})
    assert response.status_code == 200, response.text


@pytest.fixture
def resume_id(client, owner):
    resume_id = upload(client, owner)
    confirm(client, owner, resume_id)
    return resume_id


def start(client, headers, resume_id):
    return client.post(MATCHES, headers=headers, json={"resume_id": str(resume_id)})


@pytest.fixture
def three_jobs(catalogue):
    return {
        "backend": catalogue("Java Backend Developer", required=("Java", "Spring Boot", "SQL"), preferred=("Docker",)),
        "frontend": catalogue("Frontend Developer", required=("JavaScript", "React"), preferred=("CSS",)),
        "no_skills": catalogue("Graduate Trainee", required=()),
    }


# ---------- authentication and input ----------

@pytest.mark.parametrize(("method", "path"), [("post", MATCHES), ("get", MATCHES), ("get", f"{MATCHES}/{uuid.uuid4()}")])
def test_login_required(client, db, method, path):
    assert client.request(method.upper(), path, json={"resume_id": str(uuid.uuid4())}).status_code == 401


@pytest.mark.parametrize("body", [{}, {"resume_id": "not-a-uuid"}, {"resume_id": str(uuid.uuid4()), "extra": 1}])
def test_invalid_request_body(client, owner, body):
    assert client.post(MATCHES, headers=owner, json=body).status_code == 422


def test_unknown_resume_is_404(client, owner):
    response = start(client, owner, uuid.uuid4())
    assert response.status_code == 404 and response.json() == {"detail": "Resume not found."}


# ---------- a successful run ----------

def test_successful_run(client, db, owner, resume_id, three_jobs):
    response = start(client, owner, resume_id)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "completed" and body["failure_message"] is None
    assert (body["job_count"], body["result_count"]) == (3, 3)
    assert body["resume_id"] == resume_id and body["profile_revision_number"] == 1 and body["profile_confirmed"]
    stored_sha = db.get(Resume, uuid.UUID(resume_id)).sha256  # the hash of the bytes actually uploaded
    assert body["resume_file_hash_prefix"] == stored_sha[:12]
    assert body["embedding_model_name"] == CONFIG.model_name
    assert body["embedding_model_version"] == CONFIG.model_version
    assert body["skills_algorithm_version"] == SKILLS_ALGORITHM_VERSION
    assert body["ranking_algorithm_version"] == HYBRID_ALGORITHM_VERSION
    assert "not a probability" in body["score_meaning"]
    assert body["started_at"] and body["completed_at"]

    results = body["results"]
    assert (results["total"], results["page"], results["pages"]) == (3, 1, 1)
    items = results["items"]
    assert [r["rank"] for r in items] == [1, 2, 3]
    assert [r["hybrid_score"] for r in items] == sorted((r["hybrid_score"] for r in items), reverse=True)
    for r in items:
        assert 0 <= r["hybrid_score"] <= 100 and 0 <= r["semantic_score"] <= 100
        for key in ("hybrid_score", "semantic_score", "required_coverage", "preferred_coverage", "skill_score"):
            assert r[key] is None or r[key] == round(r[key], 2)  # stored to 2 decimals
        assert r["job"]["status"] == "active"

    by_title = {r["job"]["title"]: r for r in items}
    backend = by_title["Java Backend Developer"]
    assert [m["skill"] for m in backend["matched_required"]] == ["Java", "Spring Boot", "SQL"]
    assert backend["required_coverage"] == 100.0 and backend["missing_required"] == []
    assert [m["skill"] for m in backend["matched_preferred"]] == ["Docker"]
    assert backend["matched_required"][0]["provenance"] == "explicit"
    assert backend["matched_required"][0]["evidence"]  # the resume line it came from
    assert backend["explanation"]["skill_weight_applied"] == 0.40

    no_skills = by_title["Graduate Trainee"]
    assert no_skills["skill_score"] is None and no_skills["required_coverage"] is None
    explanation = no_skills["explanation"]
    assert (explanation["semantic_weight_applied"], explanation["skill_weight_applied"]) == (1.0, 0.0)
    assert explanation["skill_component_available"] is False
    assert explanation["score_meaning"] == body["score_meaning"]


def test_unaccepted_inferred_skills_are_not_counted(client, owner, resume_id, three_jobs):
    """The sample resume's JavaScript is only inferred (from React), so it stays missing."""
    items = start(client, owner, resume_id).json()["results"]["items"]
    frontend = next(r for r in items if r["job"]["title"] == "Frontend Developer")
    assert [m["skill"] for m in frontend["matched_required"]] == ["React"]
    assert frontend["missing_required"] == ["JavaScript"]
    assert frontend["unconfirmed_inferred"] == ["JavaScript"]
    assert frontend["required_coverage"] == 50.0
    every_match = [m for r in items for m in r["matched_required"] + r["matched_preferred"]]
    assert {m["provenance"] for m in every_match} <= {"explicit", "inferred_accepted", "candidate_added"}


def test_results_are_persisted(client, db, owner, resume_id, three_jobs):
    body = start(client, owner, resume_id).json()
    run = db.get(MatchRun, uuid.UUID(body["id"]))
    assert run.status == "completed" and run.resume_sha256 == db.get(Resume, uuid.UUID(resume_id)).sha256
    rows = db.scalars(select(MatchResult).where(MatchResult.match_run_id == run.id).order_by(MatchResult.rank)).all()
    assert len(rows) == 3
    for row, item in zip(rows, body["results"]["items"], strict=True):
        assert str(row.job_id) == item["job"]["id"]
        assert row.hybrid_score == item["hybrid_score"] and row.semantic_cosine == item["semantic_cosine"]
        assert row.skills["missing_required"] == item["missing_required"]
    # Reading it back gives exactly what POST returned.
    again = client.get(f"{MATCHES}/{body['id']}", headers=owner).json()
    assert again == body


def test_inactive_jobs_are_not_matched(client, owner, resume_id, catalogue):
    catalogue("Open Role", required=("Java",))
    catalogue("Closed Role", required=("Java",), status="inactive")
    body = start(client, owner, resume_id).json()
    assert [r["job"]["title"] for r in body["results"]["items"]] == ["Open Role"]
    assert body["job_count"] == 1


def test_empty_catalogue_completes_with_no_results(client, owner, resume_id, catalogue):
    response = start(client, owner, resume_id)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "completed" and (body["job_count"], body["result_count"]) == (0, 0)
    assert body["results"] == {"items": [], "total": 0, "page": 1, "page_size": 20, "pages": 0}


def test_rerunning_creates_a_new_run(client, db, owner, resume_id, three_jobs):
    first, second = start(client, owner, resume_id).json(), start(client, owner, resume_id).json()
    assert first["id"] != second["id"]
    assert [r["job"]["id"] for r in first["results"]["items"]] == [r["job"]["id"] for r in second["results"]["items"]]
    assert db.scalar(select(func.count()).select_from(MatchResult)
                     .where(MatchResult.match_run_id == uuid.UUID(first["id"]))) == 3


# ---------- eligibility ----------

def test_unconfirmed_profile_is_rejected(client, db, owner, catalogue):
    resume_id = upload(client, owner)  # extracted, but not confirmed
    response = start(client, owner, resume_id)
    assert response.status_code == 409
    assert response.json() == {"detail": "Confirm your profile (revision 1) before generating matches."}
    assert db.scalar(select(func.count()).select_from(MatchRun).where(MatchRun.resume_id == uuid.UUID(resume_id))) == 0


def test_resume_without_profile_is_rejected(client, owner, catalogue):
    resume_id = upload(client, owner, files.image_only_pdf(), "scan.pdf")  # extraction fails: no text
    response = start(client, owner, resume_id)
    assert response.status_code == 409 and "resume status: failed" in response.json()["detail"]


# ---------- ownership ----------

def test_other_users_resume_is_404(client, make_user, resume_id, three_jobs):
    intruder = make_user("intruder.matching@example.com")
    assert start(client, intruder, resume_id).status_code == 404


def test_other_users_run_is_404_and_not_in_their_history(client, make_user, owner, resume_id, three_jobs):
    run_id = start(client, owner, resume_id).json()["id"]
    intruder = make_user("intruder.history@example.com")
    response = client.get(f"{MATCHES}/{run_id}", headers=intruder)
    assert response.status_code == 404 and response.json() == {"detail": "Matching run not found."}
    assert client.get(MATCHES, headers=intruder).json()["total"] == 0


def test_invalid_run_id_is_422_and_unknown_is_404(client, owner):
    assert client.get(f"{MATCHES}/not-a-uuid", headers=owner).status_code == 422
    assert client.get(f"{MATCHES}/{uuid.uuid4()}", headers=owner).status_code == 404


# ---------- history and pagination ----------

def test_history_pagination(client, owner, resume_id, three_jobs):
    ids = [start(client, owner, resume_id).json()["id"] for _ in range(3)]
    page1 = client.get(f"{MATCHES}?page=1&page_size=2", headers=owner).json()
    page2 = client.get(f"{MATCHES}?page=2&page_size=2", headers=owner).json()
    assert (page1["total"], page1["pages"]) == (3, 2)
    assert [r["id"] for r in page1["items"]] + [r["id"] for r in page2["items"]] == list(reversed(ids))  # newest first
    assert page1["items"][0]["resume_filename"] == "asha.docx"
    assert "results" not in page1["items"][0]  # history lists runs only


@pytest.mark.parametrize("query", ["page=0", "page_size=0", "page_size=101"])
def test_invalid_pagination_rejected(client, owner, query):
    assert client.get(f"{MATCHES}?{query}", headers=owner).status_code == 422


def test_results_pagination(client, owner, resume_id, three_jobs):
    body = start(client, owner, resume_id).json()
    page2 = client.get(f"{MATCHES}/{body['id']}?page=2&page_size=1", headers=owner).json()["results"]
    assert (page2["total"], page2["pages"], [r["rank"] for r in page2["items"]]) == (3, 3, [2])
    assert page2["items"][0] == body["results"]["items"][1]


# ---------- match quality (worked out on read, from the stored scores) ----------

def test_each_result_has_the_tier_of_its_stored_scores(client, owner, resume_id, three_jobs):
    body = start(client, owner, resume_id).json()
    items = body["results"]["items"]
    for r in items:
        assert r["match_tier"] == job_tier(r["required_coverage"], r["semantic_score"])
    no_skills = next(r for r in items if r["job"]["title"] == "Graduate Trainee")
    assert no_skills["match_tier"] in {"partial", "weak"}  # no required skills: never strong
    quality = body["match_quality"]
    assert quality["version"] == QUALITY_VERSION
    tiers = [r["match_tier"] for r in items]
    assert (quality["strong_count"], quality["partial_count"]) == (tiers.count("strong"), tiers.count("partial"))
    # The sample resume's JavaScript is only a suggestion: the run says so, for a profile-review prompt.
    assert quality["has_unconfirmed_suggestions"] is True


def test_quality_covers_every_result_not_only_the_page(client, owner, resume_id, three_jobs, monkeypatch):
    monkeypatch.setattr(matching_service, "job_tier",
                        lambda coverage, semantic: "strong" if coverage == 100 else "partial" if coverage else "weak")
    body = start(client, owner, resume_id).json()
    last = client.get(f"{MATCHES}/{body['id']}?page=3&page_size=1", headers=owner).json()
    assert len(last["results"]["items"]) == 1
    assert last["match_quality"] == body["match_quality"]  # the same on every page
    assert (body["match_quality"]["state"], body["match_quality"]["strong_count"],
            body["match_quality"]["partial_count"]) == ("strong", 1, 1)  # Java backend 100%, frontend 50%


@pytest.mark.parametrize(("tier", "state"), [("partial", "partial"), ("weak", "none")])
def test_run_state_without_a_strong_job(client, owner, resume_id, three_jobs, monkeypatch, tier, state):
    monkeypatch.setattr(matching_service, "job_tier", lambda coverage, semantic: tier)
    body = start(client, owner, resume_id).json()
    assert body["match_quality"]["state"] == state
    assert body["results"]["total"] == 3  # nothing is hidden, whatever the state
    assert {r["match_tier"] for r in body["results"]["items"]} == {tier}


def test_no_quality_without_results(client, owner, resume_id, catalogue):
    body = start(client, owner, resume_id).json()
    assert body["status"] == "completed" and body["results"]["total"] == 0
    assert body["match_quality"] is None


def test_no_quality_for_a_failed_run(client, owner, resume_id, three_jobs, monkeypatch):
    broken = fake_embeddings(BrokenModel())
    monkeypatch.setattr(matching_service, "get_embedding_service", lambda: broken)
    run_id = start(client, owner, resume_id).json()["detail"]["match_run_id"]
    assert client.get(f"{MATCHES}/{run_id}", headers=owner).json()["match_quality"] is None


# ---------- failures ----------

class BrokenModel(FakeModel):
    def embed(self, texts):
        raise RuntimeError("internal detail: tensor exploded")


def test_model_unavailable_marks_run_failed(client, db, owner, resume_id, three_jobs, monkeypatch):
    def unavailable(config, local_only):
        raise EmbeddingModelUnavailableError("not cached")

    broken = EmbeddingService(OnnxEmbedder(replace(CONFIG, allow_download=False), loader=unavailable))
    monkeypatch.setattr(matching_service, "get_embedding_service", lambda: broken)
    response = start(client, owner, resume_id)
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["status"] == "failed" and detail["message"] == matching_service.MODEL_UNAVAILABLE_MESSAGE

    run = db.get(MatchRun, uuid.UUID(detail["match_run_id"]))
    assert run.status == "failed" and run.completed_at is not None and run.result_count == 0
    assert db.scalar(select(func.count()).select_from(MatchResult).where(MatchResult.match_run_id == run.id)) == 0
    shown = client.get(f"{MATCHES}/{run.id}", headers=owner).json()
    assert shown["status"] == "failed" and shown["results"]["items"] == []
    assert client.get(MATCHES, headers=owner).json()["items"][0]["status"] == "failed"


def test_unexpected_error_marks_run_failed_without_leaking_details(client, db, owner, resume_id, three_jobs, monkeypatch):
    broken = fake_embeddings(BrokenModel())
    monkeypatch.setattr(matching_service, "get_embedding_service", lambda: broken)
    response = start(client, owner, resume_id)
    assert response.status_code == 500
    detail = response.json()["detail"]
    assert detail["message"] == matching_service.UNEXPECTED_FAILURE_MESSAGE
    assert "tensor" not in response.text
    assert db.get(MatchRun, uuid.UUID(detail["match_run_id"])).status == "failed"


def test_failure_mid_save_leaves_no_partial_results(client, db, owner, resume_id, three_jobs, monkeypatch):
    original = matching_service._result_row
    calls = []

    def fail_on_second(run, ranked, explanation):
        calls.append(ranked.rank)
        if len(calls) == 2:
            raise RuntimeError("disk full")
        return original(run, ranked, explanation)

    monkeypatch.setattr(matching_service, "_result_row", fail_on_second)
    detail = start(client, owner, resume_id).json()["detail"]
    run_id = uuid.UUID(detail["match_run_id"])
    assert db.scalar(select(func.count()).select_from(MatchResult).where(MatchResult.match_run_id == run_id)) == 0
    assert db.get(MatchRun, run_id).status == "failed"


def test_resume_deleted_during_the_run_is_a_clean_404(client, db, owner, resume_id, three_jobs, monkeypatch):
    """Another request deletes the resume (and, by cascade, the run) while the run is executing."""
    def delete_resume_meanwhile(session, run, embeddings):
        session.execute(text("DELETE FROM resumes WHERE id = :id"), {"id": run.resume_id})
        session.commit()  # the other request's deletion is committed
        raise RuntimeError("insert or update on table match_results violates foreign key constraint")

    monkeypatch.setattr(matching_service, "_rank", delete_resume_meanwhile)
    response = start(client, owner, resume_id)
    assert response.status_code == 404
    assert response.json() == {"detail": "Resume not found."}
    assert db.scalar(select(func.count()).select_from(MatchRun)
                     .where(MatchRun.resume_id == uuid.UUID(resume_id))) == 0
    assert client.get(MATCHES, headers=owner).json()["total"] == 0


# ---------- database guarantees ----------

def _user(db) -> User:
    return db.scalar(select(User).where(User.email == "asha.matching@example.com"))


def _completed_run(client, db, owner, resume_id) -> MatchRun:
    return db.get(MatchRun, uuid.UUID(start(client, owner, resume_id).json()["id"]))


def test_finished_runs_and_results_are_immutable(client, db, owner, resume_id, three_jobs):
    run = _completed_run(client, db, owner, resume_id)
    for sql in ["UPDATE match_runs SET status = 'failed' WHERE id = :id",
                "UPDATE match_runs SET result_count = 99 WHERE id = :id",
                "UPDATE match_results SET hybrid_score = 100 WHERE match_run_id = :id"]:
        with pytest.raises(DBAPIError), db.begin_nested():  # the savepoint rolls back the failed statement
            db.execute(text(sql), {"id": run.id})


def test_results_cannot_be_added_to_a_finished_run(client, db, owner, resume_id, three_jobs):
    run = _completed_run(client, db, owner, resume_id)
    with db.begin_nested():
        db.add(MatchResult(match_run_id=run.id, job_id=three_jobs["backend"].id, rank=9, semantic_cosine=0.5,
                           semantic_score=50, hybrid_score=50, skills={}, explanation={}))
        with pytest.raises(DBAPIError, match="processing"):
            db.flush()


def test_recorded_inputs_cannot_change_even_while_processing(client, db, owner, resume_id, three_jobs):
    run = matching_service.create_run(db, _user(db), uuid.UUID(resume_id))
    with pytest.raises(DBAPIError, match="cannot be changed"), db.begin_nested():
        db.execute(text("UPDATE match_runs SET embedding_model_version = 'x' WHERE id = :id"), {"id": run.id})


def test_one_result_per_job_per_run(client, db, owner, resume_id, three_jobs):
    run = matching_service.create_run(db, _user(db), uuid.UUID(resume_id))
    db.execute(text("UPDATE match_runs SET status = 'processing' WHERE id = :id"), {"id": run.id})
    job_id = three_jobs["backend"].id
    with db.begin_nested():
        db.add_all([MatchResult(match_run_id=run.id, job_id=job_id, rank=rank, semantic_cosine=0.5,
                                semantic_score=50, hybrid_score=50, skills={}, explanation={}) for rank in (1, 2)])
        with pytest.raises(IntegrityError, match="run_job"):
            db.flush()


def test_job_in_history_cannot_be_hard_deleted(client, db, owner, resume_id, three_jobs):
    _completed_run(client, db, owner, resume_id)
    with db.begin_nested():
        db.delete(three_jobs["backend"])
        with pytest.raises(IntegrityError):
            db.flush()


def test_deleting_the_resume_deletes_its_runs(client, db, owner, resume_id, three_jobs):
    run_id = _completed_run(client, db, owner, resume_id).id
    assert client.delete(f"{RESUMES}/{resume_id}", headers=owner).status_code == 204
    db.expire_all()
    assert db.get(MatchRun, run_id) is None
    assert db.scalar(select(func.count()).select_from(MatchResult).where(MatchResult.match_run_id == run_id)) == 0


# ---------- with the real model ----------

def test_real_model_ranks_related_job_first(client, owner, resume_id, catalogue, monkeypatch):
    embedder = OnnxEmbedder(replace(CONFIG, allow_download=False))
    try:
        embedder.encode(["warm up"])
    except EmbeddingModelUnavailableError:
        pytest.skip("Embedding model not cached")
    real = EmbeddingService(embedder)
    monkeypatch.setattr(matching_service, "get_embedding_service", lambda: real)
    catalogue("Pastry Chef", required=("Baking",), category="software_development",
              description="Bake breads, cakes and desserts for a busy hotel kitchen every morning, six days a week.")
    catalogue("Java Backend Developer", required=("Java", "Spring Boot"),
              description="Build REST APIs with Java, Spring Boot and PostgreSQL for an internal dashboard team.")
    items = start(client, owner, resume_id).json()["results"]["items"]
    assert [r["job"]["title"] for r in items] == ["Java Backend Developer", "Pastry Chef"]
    assert items[0]["semantic_score"] > items[1]["semantic_score"]


def test_failure_is_still_reported_if_recording_it_fails(client, db, owner, resume_id, three_jobs, monkeypatch):
    monkeypatch.setattr(matching_service, "get_embedding_service", lambda: fake_embeddings(BrokenModel()))
    real_commit, commits = db.commit, []

    def commit():
        commits.append(1)
        if len(commits) == 3:  # 1 = run created, 2 = processing, 3 = recording the failure
            raise RuntimeError("database went away")
        real_commit()

    monkeypatch.setattr(db, "commit", commit)
    response = start(client, owner, resume_id)
    assert response.status_code == 500
    assert response.json()["detail"]["message"] == matching_service.UNEXPECTED_FAILURE_MESSAGE


# ---------- explanations ----------

def test_explanations_are_stored_and_consistent_with_results(client, db, owner, resume_id, three_jobs):
    body = start(client, owner, resume_id).json()
    rows = {str(r.job_id): r for r in db.scalars(
        select(MatchResult).where(MatchResult.match_run_id == uuid.UUID(body["id"])))}
    for item in body["results"]["items"]:
        e, row = item["explanation"], rows[item["job"]["id"]]
        assert e == row.explanation  # what the API shows is what was stored
        assert e["version"] == "explanation-3" and e["statements"]
        assert e["ranking"]["rank"] == item["rank"] == row.rank
        assert e["ranking"]["hybrid_score"] == item["hybrid_score"]
        assert e["missing_required"] == item["missing_required"] == row.skills["missing_required"]
        assert [s["skill"] for s in e["matched_required"]] == [m["skill"] for m in item["matched_required"]]
        assert e["unconfirmed_inferred"] == item["unconfirmed_inferred"]
        for s in e["matched_required"] + e["matched_preferred"]:
            assert s["provenance"] in {"explicit", "inferred_accepted", "candidate_added"}
            # explanation-3: one chosen line, with its strength; it is one of the stored resume lines.
            assert s["evidence_strength"] in {"work", "mentioned", "listed", "none"}
            p = s["primary_evidence"]
            assert (p is None) == (s["evidence_strength"] == "none")
            if p is not None:
                assert any(p["text"] in line["text"] for line in s["resume_evidence"]) or p["entry_id"]
            assert all({"origin", "edited"} <= set(entry) for entry in s["supporting_entries"])


def test_stored_explanation_2_results_still_load_through_the_api(client, db, owner, resume_id, three_jobs,
                                                                 monkeypatch):
    # Stored results can't be changed, so store them the way explanation-2 wrote them.
    def as_explanation_2(explanation):
        old = copy.deepcopy(explanation)
        old["version"] = "explanation-2"
        for s in old["matched_required"] + old["matched_preferred"]:
            del s["evidence_strength"], s["primary_evidence"]
            for entry in s["supporting_entries"]:
                del entry["origin"], entry["edited"]
        return old

    real_row = matching_service._result_row

    def old_row(run, ranked, explanation):
        row = real_row(run, ranked, explanation)
        row.explanation = as_explanation_2(row.explanation)
        return row

    monkeypatch.setattr(matching_service, "_result_row", old_row)
    body = start(client, owner, resume_id).json()
    again = client.get(f"{MATCHES}/{body['id']}", headers=owner)
    assert again.status_code == 200
    items = again.json()["results"]["items"]
    assert items and any(item["explanation"]["matched_required"] for item in items)
    for item in items:
        e = item["explanation"]
        assert e["version"] == "explanation-2"
        for s in e["matched_required"] + e["matched_preferred"]:
            assert s["evidence_strength"] is None and s["primary_evidence"] is None
            assert all(entry["origin"] == "extracted" and not entry["edited"] for entry in s["supporting_entries"])


def test_explanations_do_not_change_when_the_job_changes_later(client, db, owner, resume_id, three_jobs):
    body = start(client, owner, resume_id).json()
    backend = three_jobs["backend"]
    job_service.upsert_job(db, JobIn(external_id=backend.external_id, title="Renamed Role", company_name="Test Company",
                                     description=DESCRIPTION, location="Pune", category="backend_development",
                                     employment_type="full_time", experience_level="fresher",
                                     skills=[{"name": "Kotlin", "importance": "required"}]),
                           "matching tests", is_sample=False)
    db.flush()
    again = client.get(f"{MATCHES}/{body['id']}", headers=owner).json()
    before = {r["job"]["id"]: r for r in body["results"]["items"]}
    after = {r["job"]["id"]: r for r in again["results"]["items"]}
    changed = str(backend.id)
    assert after[changed]["job"]["title"] == "Renamed Role"  # the listing as it is now...
    assert after[changed]["explanation"] == before[changed]["explanation"]  # ...but the run's explanation is unchanged
    assert [s["skill"] for s in after[changed]["explanation"]["matched_required"]] == ["Java", "Spring Boot", "SQL"]
