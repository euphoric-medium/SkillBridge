"""Candidate profile review: editing, provenance, confirmation, ownership (real PostgreSQL)."""

import hashlib

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import get_settings
from app.modules.resumes import processing
from tests import resume_files as files

RESUMES = "/api/v1/resumes"


@pytest.fixture(autouse=True)
def storage_dir(tmp_path, monkeypatch):
    folder = tmp_path / "resumes"
    monkeypatch.setattr(get_settings(), "resume_storage_dir", str(folder))
    return folder


@pytest.fixture
def owner(make_user):
    return make_user("asha.review@example.com")


def upload_sample(client, headers, data=None, name="asha.docx"):
    response = client.post(RESUMES, headers=headers,
                           files={"file": (name, data or files.sample_docx(), "application/octet-stream")})
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.fixture
def resume_id(client, owner):
    return upload_sample(client, owner)


def url(resume_id, path=""):
    return f"{RESUMES}/{resume_id}/profile{path}"


def get_profile(client, headers, resume_id):
    response = client.get(url(resume_id), headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def as_update(profile_out: dict) -> dict:
    """Turn a GET response into an edit payload (what a frontend would send back)."""
    p = profile_out["profile"]
    value = lambda item: item["value"] if item else None  # noqa: E731
    keep = lambda entry, *names: {"id": entry["id"], **{n: entry[n] for n in names}}  # noqa: E731
    return {
        "base_revision": profile_out["revision"]["revision_number"],
        "summary": value(p["summary"]),
        "personal": {
            "name": value(p["personal"]["name"]), "email": value(p["personal"]["email"]),
            "phone": value(p["personal"]["phone"]), "linkedin": value(p["personal"]["linkedin"]),
            "github": value(p["personal"]["github"]),
            "other_links": [link["value"] for link in p["personal"]["other_links"]],
        },
        "education": [keep(e, "institution", "degree", "field_of_study", "start_year", "end_year", "score")
                      for e in p["education"]],
        "experience": [keep(e, "title", "organization", "start_date", "end_date", "description", "skills")
                       for e in p["experience"]],
        "projects": [keep(e, "name", "description", "technologies", "links") for e in p["projects"]],
        "certifications": [keep(e, "name", "issuer", "year") for e in p["certifications"]],
        "skills": [{"name": s["name"], "accepted": s["provenance"] == "inferred_accepted"}
                   for s in p["skills"]],
    }


def save(client, headers, resume_id, payload):
    return client.put(url(resume_id), headers=headers, json=payload)


def skills_by_name(profile_out):
    return {s["name"]: s for s in profile_out["profile"]["skills"]}


# ---------- reading ----------

def test_extracted_profile_is_revision_1_unconfirmed(client, owner, resume_id):
    out = get_profile(client, owner, resume_id)

    assert out["revision"]["revision_number"] == 1
    assert out["revision"]["source"] == "extraction"
    assert out["revision"]["status"] == "unconfirmed" and out["revision"]["confirmed_at"] is None
    assert out["is_latest"] is True
    edu = out["profile"]["education"][0]
    assert edu["id"] == "education-0" and edu["origin"] == "extracted" and edu["evidence"]["text"]
    skills = skills_by_name(out)
    assert skills["Java"]["provenance"] == "explicit" and skills["Java"]["evidence"]
    assert skills["JavaScript"]["provenance"] == "inferred"
    assert skills["JavaScript"]["inferred_from"] == ["React"]


def test_profile_not_available_until_extracted(client, owner, monkeypatch):
    monkeypatch.setattr(processing, "process_resume", lambda resume_id: None)
    waiting = upload_sample(client, owner)
    response = client.get(url(waiting), headers=owner)
    assert response.status_code == 409
    assert "uploaded" in response.json()["detail"]


def test_failed_resume_has_no_profile(client, owner):
    failed = upload_sample(client, owner, files.image_only_pdf(), "scan.pdf")
    assert client.get(url(failed), headers=owner).status_code == 409


# ---------- editing creates new revisions; originals preserved ----------

def test_saving_without_changes_creates_no_revision(client, owner, resume_id):
    out = get_profile(client, owner, resume_id)
    response = save(client, owner, resume_id, as_update(out))
    assert response.status_code == 200
    assert response.json()["revision"]["revision_number"] == 1
    assert len(client.get(url(resume_id, "/revisions"), headers=owner).json()) == 1


def test_editing_creates_new_revision_and_keeps_the_original(client, db, owner, resume_id, storage_dir):
    before = db.execute(text("SELECT sha256, storage_key, extracted_text FROM resumes WHERE id=:id"),
                        {"id": resume_id}).mappings().one()
    first_revision_data = text("SELECT data FROM profile_revisions WHERE resume_id=:id AND revision_number=1")
    original_rev1 = db.execute(first_revision_data, {"id": resume_id}).scalar()
    out = get_profile(client, owner, resume_id)
    payload = as_update(out)
    payload["education"][0]["score"] = "CGPA: 8.7/10"  # the candidate corrects their CGPA

    response = save(client, owner, resume_id, payload)

    assert response.status_code == 201, response.text
    new = response.json()
    assert new["revision"]["revision_number"] == 2 and new["revision"]["source"] == "candidate"
    edu = new["profile"]["education"][0]
    assert edu["score"] == "CGPA: 8.7/10"
    assert (edu["id"], edu["origin"], edu["edited"]) == ("education-0", "extracted", True)
    assert edu["evidence"]["text"]  # still points at the resume lines it came from
    assert new["profile"]["education"][1]["edited"] is False  # untouched entry

    # Revision 1 (the original extraction) is unchanged and still readable.
    rev1 = client.get(url(resume_id, "/revisions/1"), headers=owner).json()
    assert rev1["profile"]["education"][0]["score"] == "CGPA: 8.6/10" and rev1["is_latest"] is False
    assert db.execute(first_revision_data, {"id": resume_id}).scalar() == original_rev1
    # The original file and extracted text are untouched.
    after = db.execute(text("SELECT sha256, storage_key, extracted_text FROM resumes WHERE id=:id"),
                       {"id": resume_id}).mappings().one()
    assert dict(after) == dict(before)
    stored = (storage_dir / before["storage_key"]).read_bytes()
    assert hashlib.sha256(stored).hexdigest() == before["sha256"]


def test_add_and_remove_entries_in_every_section(client, owner, resume_id):
    payload = as_update(get_profile(client, owner, resume_id))
    payload["education"].append({"institution": "Coursera Academy", "degree": "Diploma", "end_year": "2024"})
    payload["experience"] = []  # remove the internship
    payload["projects"].append({"name": "Portfolio Site", "description": ["Personal website"],
                                "technologies": ["reactjs"]})
    payload["certifications"].pop()  # remove one certification
    payload["certifications"].append({"name": "Docker Essentials", "issuer": "IBM", "year": "2024"})

    new = save(client, owner, resume_id, payload).json()["profile"]

    added_edu = new["education"][-1]
    assert added_edu["origin"] == "candidate" and added_edu["evidence"] is None and len(added_edu["id"]) == 32
    assert new["experience"] == []
    assert new["projects"][-1]["technologies"] == ["React"]  # alias normalised
    assert [c["name"] for c in new["certifications"]] == ["AWS Certified Cloud Practitioner", "Docker Essentials"]
    rev1 = client.get(url(resume_id, "/revisions/1"), headers=owner).json()["profile"]
    assert len(rev1["experience"]) == 1  # still in the original


def test_edits_build_on_the_latest_revision(client, owner, resume_id):
    first = as_update(get_profile(client, owner, resume_id))
    first["summary"] = "Backend-focused student."
    rev2 = save(client, owner, resume_id, first).json()
    second = as_update(rev2)
    second["personal"]["phone"] = "+91 90000 00000"

    rev3 = save(client, owner, resume_id, second).json()

    assert rev3["revision"]["revision_number"] == 3
    assert rev3["profile"]["summary"] == {"value": "Backend-focused student.", "origin": "candidate", "evidence": None}
    assert rev3["profile"]["personal"]["phone"]["origin"] == "candidate"
    assert rev3["profile"]["personal"]["email"]["origin"] == "extracted"  # unchanged, keeps evidence
    assert [r["revision_number"] for r in client.get(url(resume_id, "/revisions"), headers=owner).json()] == [1, 2, 3]


# ---------- skill provenance ----------

def test_candidate_added_skill_has_no_evidence(client, owner, resume_id):
    payload = as_update(get_profile(client, owner, resume_id))
    payload["skills"].append({"name": "k8s"})

    skills = skills_by_name(save(client, owner, resume_id, payload).json())

    assert skills["Kubernetes"]["provenance"] == "candidate_added"
    assert skills["Kubernetes"]["evidence"] == []


def test_accepting_and_rejecting_inferred_skills(client, owner, resume_id):
    out = get_profile(client, owner, resume_id)
    assert {"JavaScript", "HTML"} <= {s["name"] for s in out["profile"]["skills"] if s["provenance"] == "inferred"}
    payload = as_update(out)
    payload["skills"] = [s for s in payload["skills"] if s["name"] != "HTML"]  # reject HTML
    for skill in payload["skills"]:
        if skill["name"] == "JavaScript":
            skill["accepted"] = True  # accept JavaScript

    skills = skills_by_name(save(client, owner, resume_id, payload).json())

    js = skills["JavaScript"]
    assert js["provenance"] == "inferred_accepted"  # never "explicit"
    assert js["inferred_from"] == ["React"] and js["evidence"]
    assert "HTML" not in skills


def test_inferred_skills_stay_unaccepted_unless_explicitly_accepted(client, owner, resume_id):
    out = get_profile(client, owner, resume_id)
    confirmed = client.post(url(resume_id, "/confirm"), headers=owner, json={"revision_number": 1}).json()
    assert skills_by_name(confirmed)["JavaScript"]["provenance"] == "inferred"  # confirming doesn't accept
    payload = as_update(out)
    payload["summary"] = "Edited."  # unrelated edit
    rev2 = save(client, owner, resume_id, payload).json()
    assert skills_by_name(rev2)["JavaScript"]["provenance"] == "inferred"


def test_accepted_skill_can_be_unaccepted(client, owner, resume_id):
    payload = as_update(get_profile(client, owner, resume_id))
    for skill in payload["skills"]:
        skill["accepted"] = skill["name"] == "JavaScript"
    rev2 = save(client, owner, resume_id, payload).json()
    payload = as_update(rev2)
    for skill in payload["skills"]:
        skill["accepted"] = False
    rev3 = save(client, owner, resume_id, payload).json()
    assert skills_by_name(rev3)["JavaScript"]["provenance"] == "inferred"


def test_removed_explicit_skill_regains_its_evidence_when_re_added(client, owner, resume_id):
    payload = as_update(get_profile(client, owner, resume_id))
    payload["skills"] = [s for s in payload["skills"] if s["name"] != "Docker"]
    rev2 = save(client, owner, resume_id, payload).json()
    assert "Docker" not in skills_by_name(rev2)
    payload = as_update(rev2)
    payload["skills"].append({"name": "docker"})

    docker = skills_by_name(save(client, owner, resume_id, payload).json())["Docker"]
    assert docker["provenance"] == "explicit" and docker["evidence"]  # it IS in the resume


def test_only_inferred_skills_can_be_accepted(client, owner, resume_id):
    payload = as_update(get_profile(client, owner, resume_id))
    payload["skills"].append({"name": "Rust", "accepted": True})
    response = save(client, owner, resume_id, payload)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "accepted"


@pytest.mark.parametrize("tamper", [
    lambda p: p["skills"].append({"name": "Haskell", "provenance": "explicit"}),
    lambda p: p["education"][0].update({"evidence": {"section": "education", "text": "fake"}}),
    lambda p: p["education"][0].update({"origin": "extracted"}),
    lambda p: p.update({"revision_number": 9}),
])
def test_clients_cannot_set_provenance_or_evidence(client, owner, resume_id, tamper):
    payload = as_update(get_profile(client, owner, resume_id))
    tamper(payload)
    response = save(client, owner, resume_id, payload)
    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "extra_forbidden"


# ---------- validation ----------

@pytest.mark.parametrize(("edit", "loc_part", "message"), [
    (lambda p: p["experience"][0].update({"start_date": "Aug 2024", "end_date": "Jun 2024"}),
     "experience", "end_date must not be before start_date"),
    (lambda p: p["experience"][0].update({"start_date": "sometime"}), "experience", "not a recognised date"),
    (lambda p: p["experience"][0].update({"title": None, "organization": None}), "experience", "job title or the organization"),
    (lambda p: p["education"][0].update({"start_year": "2025", "end_year": "2021"}), "education", "end_year must not be before"),
    (lambda p: p["education"][0].update({"institution": "", "degree": ""}), "education", "institution or the degree"),
    (lambda p: p["projects"][0].update({"name": "  "}), "projects", "project name"),
    (lambda p: p["certifications"][0].update({"name": None}), "certifications", "certification name"),
    (lambda p: p["personal"].update({"email": "not-an-email"}), "email", "email"),
    (lambda p: p["skills"].append({"name": "Java"}), "skills", "listed twice"),
    (lambda p: p["skills"].append({"name": "   "}), "skills", ""),
    (lambda p: p["education"][0].update({"id": "education-99"}), "education", "Unknown entry id"),
])
def test_invalid_edits_are_rejected_with_field_level_errors(client, owner, resume_id, edit, loc_part, message):
    payload = as_update(get_profile(client, owner, resume_id))
    edit(payload)
    response = save(client, owner, resume_id, payload)
    assert response.status_code == 422, response.text
    error = response.json()["detail"][0]
    assert loc_part in [str(part) for part in error["loc"]]
    assert message.lower() in error["msg"].lower()
    assert len(client.get(url(resume_id, "/revisions"), headers=owner).json()) == 1  # nothing saved


def test_stale_edit_is_rejected_instead_of_overwriting(client, owner, resume_id):
    stale = as_update(get_profile(client, owner, resume_id))
    fresh = dict(stale, summary="Saved in another tab.")
    assert save(client, owner, resume_id, fresh).status_code == 201

    stale["summary"] = "Older edit."
    response = save(client, owner, resume_id, stale)

    assert response.status_code == 409
    assert "latest revision is 2" in response.json()["detail"]
    assert get_profile(client, owner, resume_id)["profile"]["summary"]["value"] == "Saved in another tab."


# ---------- confirmation ----------

def test_confirm_then_edit_needs_confirmation_again(client, owner, resume_id):
    confirmed = client.post(url(resume_id, "/confirm"), headers=owner, json={"revision_number": 1})
    assert confirmed.status_code == 200
    assert confirmed.json()["revision"]["status"] == "confirmed"
    assert confirmed.json()["revision"]["confirmed_at"]
    assert client.get(RESUMES, headers=owner).json()[0]["profile_status"] == "confirmed"

    payload = as_update(confirmed.json())
    payload["summary"] = "Edited after confirming."
    rev2 = save(client, owner, resume_id, payload).json()

    assert rev2["revision"]["status"] == "unconfirmed"
    assert client.get(RESUMES, headers=owner).json()[0]["profile_status"] == "unconfirmed"
    rev1 = client.get(url(resume_id, "/revisions/1"), headers=owner).json()
    assert rev1["revision"]["status"] == "confirmed"  # history keeps its confirmation


def test_confirming_twice_keeps_the_first_timestamp(client, owner, resume_id):
    first = client.post(url(resume_id, "/confirm"), headers=owner, json={"revision_number": 1}).json()
    second = client.post(url(resume_id, "/confirm"), headers=owner, json={"revision_number": 1}).json()
    assert first["revision"]["confirmed_at"] == second["revision"]["confirmed_at"]


def test_only_the_latest_revision_can_be_confirmed(client, owner, resume_id):
    payload = as_update(get_profile(client, owner, resume_id))
    payload["summary"] = "New."
    save(client, owner, resume_id, payload)
    response = client.post(url(resume_id, "/confirm"), headers=owner, json={"revision_number": 1})
    assert response.status_code == 409


def test_profile_status_in_resume_list_before_and_after_extraction(client, owner, monkeypatch):
    extracted = upload_sample(client, owner)
    monkeypatch.setattr(processing, "process_resume", lambda resume_id: None)
    waiting = upload_sample(client, owner)
    statuses = {r["id"]: r["profile_status"] for r in client.get(RESUMES, headers=owner).json()}
    assert statuses == {extracted: "unconfirmed", waiting: None}


# ---------- ownership and isolation ----------

@pytest.mark.parametrize(("method", "path", "body"), [
    ("get", "", None),
    ("put", "", {"base_revision": 1}),
    ("post", "/confirm", {"revision_number": 1}),
    ("get", "/revisions", None),
    ("get", "/revisions/1", None),
])
def test_other_users_cannot_touch_the_profile(client, make_user, resume_id, method, path, body):
    intruder = make_user("intruder@example.com")
    response = client.request(method, url(resume_id, path), headers=intruder, json=body)
    assert response.status_code == 404
    assert response.json() == {"detail": "Resume not found."}


@pytest.mark.parametrize(("method", "path"), [("get", ""), ("put", ""), ("post", "/confirm")])
def test_profile_endpoints_require_login(client, resume_id, method, path):
    assert client.request(method, url(resume_id, path), json={}).status_code == 401


def test_editing_one_resume_does_not_change_another(client, owner, resume_id):
    other_id = upload_sample(client, owner)
    payload = as_update(get_profile(client, owner, resume_id))
    payload["summary"] = "Only for resume A."
    save(client, owner, resume_id, payload)

    other = get_profile(client, owner, other_id)
    assert other["revision"]["revision_number"] == 1
    assert other["profile"]["summary"]["value"] != "Only for resume A."


def test_unknown_revision_number_is_not_found(client, owner, resume_id):
    assert client.get(url(resume_id, "/revisions/7"), headers=owner).status_code == 404


# ---------- database guarantees ----------

def test_database_refuses_to_overwrite_a_revision(client, db, owner, resume_id):
    with pytest.raises(DBAPIError, match="immutable"):
        with db.begin_nested():
            db.execute(text("UPDATE profile_revisions SET data = '{}'::jsonb"))
    client.post(url(resume_id, "/confirm"), headers=owner, json={"revision_number": 1})
    with pytest.raises(DBAPIError, match="cannot be changed"):
        with db.begin_nested():
            db.execute(text("UPDATE profile_revisions SET confirmed_at = now() + interval '1 day'"))


def test_deleting_the_resume_deletes_its_revisions(client, db, owner, resume_id):
    payload = as_update(get_profile(client, owner, resume_id))
    payload["summary"] = "x"
    save(client, owner, resume_id, payload)
    assert client.delete(f"{RESUMES}/{resume_id}", headers=owner).status_code == 204
    assert db.execute(text("SELECT count(*) FROM profile_revisions WHERE resume_id=:id"), {"id": resume_id}).scalar() == 0
