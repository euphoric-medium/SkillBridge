"""Deleting your own account, and the per-user resume limit."""

import pytest
from sqlalchemy import text

from app.core.config import get_settings
from app.core.rate_limit import RULES
from app.modules.resumes import service as resume_service
from tests import resume_files as files

ME = "/api/v1/users/me"
RESUMES = "/api/v1/resumes"
PASSWORD = "a long test passphrase 123"


@pytest.fixture(autouse=True)
def storage_dir(tmp_path, monkeypatch):
    folder = tmp_path / "resumes"
    monkeypatch.setattr(get_settings(), "resume_storage_dir", str(folder))
    return folder


def upload(client, headers, name="cv.pdf"):
    return client.post(RESUMES, headers=headers, files={"file": (name, files.text_pdf(), "application/pdf")})


def count(db, sql, **params):
    return db.execute(text(sql), params).scalar_one()


def delete_account(client, headers, password=PASSWORD):
    return client.request("DELETE", ME, headers=headers, json={"password": password})


# ---------- Account deletion ----------

def test_deleting_the_account_removes_everything(client, db, make_user, storage_dir):
    headers = make_user("leaving@example.com")
    for name in ("one.pdf", "two.pdf"):
        assert upload(client, headers, name).status_code == 201
    assert len(list(storage_dir.iterdir())) == 2

    assert delete_account(client, headers).status_code == 204

    assert count(db, "SELECT count(*) FROM users WHERE email = 'leaving@example.com'") == 0
    assert count(db, "SELECT count(*) FROM resumes r LEFT JOIN users u ON u.id = r.user_id WHERE u.id IS NULL") == 0
    assert list(storage_dir.iterdir()) == []  # the files on disk too
    assert client.get(ME, headers=headers).status_code == 401  # the old token no longer works
    login = client.post("/api/v1/auth/login", data={"username": "leaving@example.com", "password": PASSWORD})
    assert login.status_code == 401


def test_a_wrong_password_deletes_nothing(client, db, make_user):
    headers = make_user("staying@example.com")
    upload(client, headers)

    response = delete_account(client, headers, password="not the right passphrase")

    assert response.status_code == 403 and response.json()["detail"] == "That password isn't right."
    assert client.get(ME, headers=headers).status_code == 200
    assert count(db, "SELECT count(*) FROM resumes r JOIN users u ON u.id = r.user_id "
                     "WHERE u.email = 'staying@example.com'") == 1


def test_deleting_one_account_leaves_others_alone(client, db, make_user):
    mine, theirs = make_user("gone@example.com"), make_user("other@example.com")
    upload(client, theirs)

    assert delete_account(client, mine).status_code == 204

    assert client.get(ME, headers=theirs).status_code == 200
    assert len(client.get(RESUMES, headers=theirs).json()) == 1


def test_deletion_needs_a_signed_in_user_and_a_password(client, make_user):
    headers = make_user("needs.password@example.com")
    assert client.request("DELETE", ME, json={"password": PASSWORD}).status_code == 401
    assert client.request("DELETE", ME, headers=headers, json={}).status_code == 422
    assert client.request("DELETE", ME, headers=headers, json={"password": ""}).status_code == 422


def test_deletion_is_rate_limited_like_sign_in():
    rule = RULES[("DELETE", "/api/v1/users/me")]
    assert rule.kind == "auth" and not rule.per_user


# ---------- Resume limit ----------

def test_uploads_stop_at_the_limit_until_one_is_deleted(client, make_user, monkeypatch):
    monkeypatch.setattr(resume_service, "MAX_RESUMES_PER_USER", 2)
    headers = make_user("collector@example.com")
    first = upload(client, headers).json()["id"]
    upload(client, headers)

    refused = upload(client, headers)
    assert refused.status_code == 409
    assert refused.json()["detail"] == (
        "You can keep up to 2 resumes. Delete one you no longer need, then upload again.")
    assert len(client.get(RESUMES, headers=headers).json()) == 2

    assert client.delete(f"{RESUMES}/{first}", headers=headers).status_code == 204
    assert upload(client, headers).status_code == 201


def test_the_limit_is_per_user(client, make_user, monkeypatch):
    monkeypatch.setattr(resume_service, "MAX_RESUMES_PER_USER", 1)
    a, b = make_user("limit.a@example.com"), make_user("limit.b@example.com")
    assert upload(client, a).status_code == 201
    assert upload(client, b).status_code == 201
