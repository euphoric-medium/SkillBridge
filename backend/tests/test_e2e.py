"""End to end over HTTP: register -> upload -> parse -> review and confirm -> jobs -> match -> history.

Checks that the modules work together, and above all that matching uses the
confirmed Profile Revision it should: edits (accepted suggestions, added and
removed skills) count only once confirmed, later edits never change a past run,
and unaccepted suggestions are never counted. Fake embedding model (fast,
deterministic); real PostgreSQL, rolled back after each test.
"""

import pytest

from tests.test_matching import (  # noqa: F401  (fixtures: catalogue, fake model, temporary storage)
    MATCHES,
    RESUMES,
    catalogue,
    confirm,
    fake_model,
    start,
    storage_dir,
    upload,
)

API = "/api/v1"


def as_update(profile: dict, base_revision: int, skills: list[dict]) -> dict:
    """A stored profile turned back into a PUT body (inputs only, no origin/evidence/provenance)."""
    value = lambda item: item["value"] if item else None  # noqa: E731
    pick = lambda entry, keys: {key: entry.get(key) for key in keys}  # noqa: E731
    personal = profile["personal"]
    return {
        "base_revision": base_revision,
        "summary": value(profile["summary"]),
        "personal": {"name": value(personal["name"]), "email": value(personal["email"]),
                     "phone": value(personal["phone"]), "linkedin": value(personal["linkedin"]),
                     "github": value(personal["github"]),
                     "other_links": [value(link) for link in personal["other_links"]]},
        "education": [pick(e, ["id", "institution", "degree", "field_of_study", "start_year", "end_year", "score"])
                      for e in profile["education"]],
        "experience": [pick(e, ["id", "title", "organization", "start_date", "end_date", "description", "skills"])
                       for e in profile["experience"]],
        "projects": [pick(e, ["id", "name", "description", "technologies", "links"]) for e in profile["projects"]],
        "certifications": [pick(e, ["id", "name", "issuer", "year"]) for e in profile["certifications"]],
        "skills": skills,
    }


def skill_inputs(profile: dict, *, accept=(), drop=(), add=()) -> list[dict]:
    """Skill list for a PUT: keep everything except `drop`, accept the named suggestions, add new ones."""
    skills = []
    for skill in profile["skills"]:
        if skill["name"] in drop:
            continue
        if skill["provenance"] in ("inferred", "inferred_accepted"):
            skills.append({"name": skill["name"],
                           "accepted": skill["name"] in accept or skill["provenance"] == "inferred_accepted"})
        else:
            skills.append({"name": skill["name"]})
    return skills + [{"name": name} for name in add]


def provenances(profile: dict) -> dict[str, str]:
    return {skill["name"]: skill["provenance"] for skill in profile["skills"]}


def by_title(run: dict) -> dict[str, dict]:
    return {result["job"]["title"]: result for result in run["results"]["items"]}


def matched(result: dict) -> dict[str, str]:
    return {m["skill"]: m["provenance"] for m in result["matched_required"] + result["matched_preferred"]}


@pytest.fixture
def jobs(catalogue):
    """A small catalogue (every other job hidden): each job tests one kind of skill."""
    return {
        "platform": catalogue("Platform Engineer", required=("Kubernetes", "Docker")),
        "frontend": catalogue("Frontend Developer", required=("JavaScript", "HTML")),
        "embedded": catalogue("Embedded C Developer", required=("C",)),
        "backend": catalogue("Python Backend Developer", required=("Python", "Django"), preferred=("PostgreSQL",)),
        "inactive": catalogue("Closed Listing", required=("Python",), status="inactive"),
    }


def test_complete_journey_uses_the_confirmed_revision(client, make_user, jobs):
    owner = make_user("e2e.owner@example.com")  # registers and signs in over HTTP
    assert client.get(f"{API}/users/me", headers=owner).json()["email"] == "e2e.owner@example.com"

    # Upload; parsing runs as a background task (synchronously under TestClient).
    resume_id = upload(client, owner)
    parsed = client.get(f"{RESUMES}/{resume_id}/parsed", headers=owner).json()
    assert parsed["status"] == "extracted" and parsed["revision"]["revision_number"] == 1

    # Revision 1: the parser's profile, unconfirmed. The sample resume gives these skills.
    first = client.get(f"{RESUMES}/{resume_id}/profile", headers=owner).json()
    assert first["revision"] == {**first["revision"], "revision_number": 1, "status": "unconfirmed"}
    skills = provenances(first["profile"])
    assert skills["C"] == skills["Python"] == skills["Docker"] == "explicit"
    assert skills["JavaScript"] == skills["HTML"] == "inferred"
    assert "Kubernetes" not in skills

    # No matching on an unconfirmed profile.
    response = start(client, owner, resume_id)
    assert response.status_code == 409
    assert response.json() == {"detail": "Confirm your profile (revision 1) before generating matches."}

    # Review: accept JavaScript, leave HTML unaccepted, add Kubernetes, remove C.
    response = client.put(f"{RESUMES}/{resume_id}/profile", headers=owner, json=as_update(
        first["profile"], 1, skill_inputs(first["profile"], accept=("JavaScript",), drop=("C",), add=("Kubernetes",))))
    assert response.status_code == 201, response.text
    second = response.json()
    assert second["revision"]["revision_number"] == 2 and second["revision"]["status"] == "unconfirmed"
    skills = provenances(second["profile"])
    assert skills["JavaScript"] == "inferred_accepted" and skills["HTML"] == "inferred"
    assert skills["Kubernetes"] == "candidate_added" and "C" not in skills

    # Only the latest revision can be confirmed.
    assert client.post(f"{RESUMES}/{resume_id}/profile/confirm", headers=owner,
                       json={"revision_number": 1}).status_code == 409
    confirm(client, owner, resume_id, revision=2)

    # The catalogue shows active jobs only.
    catalogue_page = client.get(f"{API}/jobs", headers=owner).json()
    assert sorted(job["title"] for job in catalogue_page["items"]) == [
        "Embedded C Developer", "Frontend Developer", "Platform Engineer", "Python Backend Developer"]

    # Match: the run is tied to revision 2 and ranks the four active jobs.
    response = start(client, owner, resume_id)
    assert response.status_code == 201, response.text
    run = response.json()
    assert run["status"] == "completed" and run["profile_revision_number"] == 2 and run["profile_confirmed"]
    assert run["job_count"] == run["result_count"] == run["results"]["total"] == 4
    results = run["results"]["items"]
    assert [r["rank"] for r in results] == [1, 2, 3, 4]
    assert [r["hybrid_score"] for r in results] == sorted((r["hybrid_score"] for r in results), reverse=True)

    # Revision 2's skills, with the right provenance; removed and unaccepted ones never count.
    jobs_out = by_title(run)
    assert matched(jobs_out["Platform Engineer"]) == {"Kubernetes": "candidate_added", "Docker": "explicit"}
    frontend = jobs_out["Frontend Developer"]
    assert matched(frontend) == {"JavaScript": "inferred_accepted"}
    assert frontend["missing_required"] == ["HTML"]
    assert frontend["unconfirmed_inferred"] == ["HTML"]
    assert matched(jobs_out["Embedded C Developer"]) == {}
    assert jobs_out["Embedded C Developer"]["missing_required"] == ["C"]
    backend = jobs_out["Python Backend Developer"]
    assert matched(backend) == {"Python": "explicit", "Django": "explicit", "PostgreSQL": "explicit"}
    assert all(m["evidence"] for m in backend["matched_required"])  # explicit skills cite resume lines

    # Explanations agree with the stored scores and with the provenance above.
    for result in results:
        explanation = result["explanation"]
        assert explanation["ranking"]["rank"] == result["rank"]
        assert explanation["ranking"]["hybrid_score"] == pytest.approx(result["hybrid_score"], abs=0.01)
        parts = explanation["semantic_component"]["contribution"] + explanation["skill_component"]["contribution"]
        assert parts == pytest.approx(result["hybrid_score"], abs=0.02)
        claimed = {s["skill"] for s in explanation["matched_required"] + explanation["matched_preferred"]}
        assert claimed == set(matched(result))
    frontend_text = " ".join(frontend["explanation"]["statements"])
    assert "HTML was suggested from your resume but not accepted, so not counted." in frontend_text
    platform = jobs_out["Platform Engineer"]["explanation"]
    assert any("added by you during profile review" in s["statement"] for s in platform["matched_required"])

    history = client.get(MATCHES, headers=owner).json()
    assert history["total"] == 1
    assert (history["items"][0]["id"], history["items"][0]["profile_revision_number"]) == (run["id"], 2)

    # Editing after confirmation: a new unconfirmed revision, which blocks matching ...
    response = client.put(f"{RESUMES}/{resume_id}/profile", headers=owner, json=as_update(
        second["profile"], 2, skill_inputs(second["profile"], drop=("Kubernetes",))))
    assert response.status_code == 201
    third = response.json()
    assert third["revision"]["revision_number"] == 3 and third["revision"]["status"] == "unconfirmed"
    assert client.get(f"{RESUMES}/{resume_id}", headers=owner).json()["profile_status"] == "unconfirmed"
    response = start(client, owner, resume_id)
    assert response.status_code == 409
    assert response.json() == {"detail": "Confirm your profile (revision 3) before generating matches."}

    # ... and never changes the run already made from revision 2.
    assert client.get(f"{MATCHES}/{run['id']}", headers=owner).json() == run

    # Once revision 3 is confirmed, a new run uses it; the old run keeps revision 2.
    confirm(client, owner, resume_id, revision=3)
    newer = start(client, owner, resume_id).json()
    assert newer["profile_revision_number"] == 3
    assert "Kubernetes" not in matched(by_title(newer)["Platform Engineer"])
    history = client.get(MATCHES, headers=owner).json()
    assert [item["profile_revision_number"] for item in history["items"]] == [3, 2]  # newest first
    assert client.get(f"{MATCHES}/{run['id']}", headers=owner).json() == run

    # Another user can't see or use any of it.
    other = make_user("e2e.other@example.com")
    assert client.get(f"{RESUMES}/{resume_id}", headers=other).status_code == 404
    assert client.get(f"{RESUMES}/{resume_id}/profile", headers=other).status_code == 404
    assert client.get(f"{MATCHES}/{run['id']}", headers=other).status_code == 404
    assert start(client, other, resume_id).status_code == 404
    assert client.get(MATCHES, headers=other).json()["total"] == 0

    # Deleting the resume removes its runs too (PRD OD-08, current behaviour).
    assert client.delete(f"{RESUMES}/{resume_id}", headers=owner).status_code == 204
    assert client.get(f"{MATCHES}/{run['id']}", headers=owner).status_code == 404
    assert client.get(MATCHES, headers=owner).json()["total"] == 0


def _timestamps(value, path=""):
    """Every "..._at" string in a JSON value, with where it was found."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key.endswith("_at") and isinstance(item, str):
                yield f"{path}.{key}", item
            else:
                yield from _timestamps(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _timestamps(item, f"{path}[{index}]")


def test_every_timestamp_the_api_returns_is_utc(client, make_user, jobs):
    owner = make_user("e2e.utc@example.com")
    resume_id = upload(client, owner)
    confirm(client, owner, resume_id)
    run_id = start(client, owner, resume_id).json()["id"]
    job_id = str(jobs["backend"].id)

    responses = {path: client.get(f"{API}{path}", headers=owner).json() for path in [
        "/users/me", "/resumes", f"/resumes/{resume_id}", f"/resumes/{resume_id}/parsed",
        f"/resumes/{resume_id}/profile", f"/resumes/{resume_id}/profile/revisions",
        "/jobs", f"/jobs/{job_id}", "/matches", f"/matches/{run_id}",
    ]}
    found = [(f"{path}{where}", stamp) for path, body in responses.items() for where, stamp in _timestamps(body)]
    assert len(found) >= 12  # the walk really found the timestamps
    not_utc = [(where, stamp) for where, stamp in found if not stamp.endswith(("Z", "+00:00"))]
    assert not_utc == []
