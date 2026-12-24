"""End to end: upload -> background extraction -> GET /resumes/{id}/parsed (real PostgreSQL)."""

import pytest
from sqlalchemy import text

from app.core.config import get_settings
from app.modules.resumes import processing
from tests import resume_files as files

RESUMES = "/api/v1/resumes"
DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture(autouse=True)
def storage_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "resume_storage_dir", str(tmp_path / "resumes"))


def upload(client, headers, name, data):
    response = client.post(RESUMES, headers=headers, files={"file": (name, data, "application/octet-stream")})
    assert response.status_code == 201, response.text
    return response.json()


def parsed(client, headers, resume_id, **params):
    response = client.get(f"{RESUMES}/{resume_id}/parsed", headers=headers, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_upload_returns_before_processing_then_pdf_is_extracted(client, db, make_user):
    headers = make_user("pdf.parse@example.com")

    uploaded = upload(client, headers, "ravi.pdf", files.text_pdf())
    assert uploaded["status"] == "uploaded"  # the response doesn't wait for extraction

    result = parsed(client, headers, uploaded["id"])
    assert result["status"] == "extracted"
    assert result["failure_code"] is None
    assert result["revision"]["revision_number"] == 1
    assert result["revision"]["method_version"] == "deterministic-1.0"
    data = result["parsed"]
    assert data["personal"]["name"]["value"] == "Ravi Kumar"
    assert data["education"][0]["institution"] == "National Institute of Technology"
    explicit = {s["name"] for s in data["skills"]["explicit"]}
    assert {"Python", "Django", "PostgreSQL", "Docker", "React"} <= explicit
    assert "JavaScript" in {s["name"] for s in data["skills"]["inferred"]}
    assert result["extracted_text"] is None  # only on request

    # Stored against the right resume in PostgreSQL
    row = db.execute(text(
        "SELECT r.status, r.extracted_text IS NOT NULL AS has_text, count(p.id) AS revisions "
        "FROM resumes r LEFT JOIN profile_revisions p ON p.resume_id = r.id "
        "WHERE r.id = :id GROUP BY r.id"), {"id": uploaded["id"]}).mappings().one()
    assert dict(row) == {"status": "extracted", "has_text": True, "revisions": 1}


def test_extracted_text_on_request(client, make_user):
    headers = make_user("text.parse@example.com")
    resume_id = upload(client, headers, "ravi.pdf", files.text_pdf())["id"]
    result = parsed(client, headers, resume_id, include_text="true")
    assert "Library Manager" in result["extracted_text"]


def test_docx_is_extracted(client, make_user):
    headers = make_user("docx.parse@example.com")
    resume_id = upload(client, headers, "asha.docx", files.sample_docx())["id"]

    result = parsed(client, headers, resume_id)

    assert result["status"] == "extracted"
    assert result["parsed"]["personal"]["email"]["value"] == "asha.rao@example.com"
    assert len(result["parsed"]["education"]) == 2


@pytest.mark.parametrize(("name", "data", "code", "phrase"), [
    ("scan.pdf", files.image_only_pdf(), "unsupported_no_text", "Scanned or image-only"),
    ("locked.pdf", files.encrypted_pdf(), "password_protected", "password-protected"),
    ("broken.pdf", files.corrupted_pdf(), "corrupted_file", "damaged"),
    ("empty.docx", files.empty_docx(), "unsupported_no_text", "text-based PDF or a DOCX"),
    ("broken.docx", files.broken_docx(), "corrupted_file", "damaged"),
])
def test_unreadable_files_end_as_failed_with_reason(client, make_user, name, data, code, phrase):
    headers = make_user("bad.files@example.com")
    resume_id = upload(client, headers, name, data)["id"]

    result = parsed(client, headers, resume_id)

    assert result["status"] == "failed"
    assert result["failure_code"] == code
    assert phrase in result["failure_message"]
    assert result["parsed"] is None and result["revision"] is None
    listed = client.get(RESUMES, headers=headers).json()[0]
    assert (listed["status"], listed["failure_code"]) == ("failed", code)


def test_one_bad_file_does_not_affect_the_next_upload(client, make_user):
    headers = make_user("mixed@example.com")
    bad = upload(client, headers, "broken.pdf", files.corrupted_pdf())["id"]
    good = upload(client, headers, "ravi.pdf", files.text_pdf())["id"]  # second upload: also automatic

    assert parsed(client, headers, bad)["status"] == "failed"
    assert parsed(client, headers, good)["status"] == "extracted"


def test_unexpected_parser_error_marks_only_that_resume_failed(client, make_user, monkeypatch):
    def broken_parser(*args, **kwargs):
        raise ValueError("simulated parser bug")

    monkeypatch.setattr(processing, "parse_resume", broken_parser)
    headers = make_user("bug@example.com")
    resume_id = upload(client, headers, "ravi.pdf", files.text_pdf())["id"]

    result = parsed(client, headers, resume_id)
    assert (result["status"], result["failure_code"]) == ("failed", "processing_error")
    assert "simulated" not in result["failure_message"]  # internal details stay in the logs


def test_status_before_processing_runs(client, make_user, monkeypatch):
    monkeypatch.setattr(processing, "process_resume", lambda resume_id: None)
    headers = make_user("waiting@example.com")
    resume_id = upload(client, headers, "ravi.pdf", files.text_pdf())["id"]

    result = parsed(client, headers, resume_id)
    assert result["status"] == "uploaded" and result["parsed"] is None


def test_password_protected_docx_is_rejected_at_upload_with_clear_message(client, make_user):
    headers = make_user("locked.docx@example.com")
    response = client.post(RESUMES, headers=headers,
                           files={"file": ("cv.docx", files.PASSWORD_PROTECTED_DOCX, DOCX_TYPE)})
    assert response.status_code == 415
    assert "password-protected" in response.json()["detail"]


def test_other_users_parsed_resume_is_not_found(client, make_user):
    owner = make_user("owner.parse@example.com")
    other = make_user("other.parse@example.com")
    resume_id = upload(client, owner, "ravi.pdf", files.text_pdf())["id"]

    response = client.get(f"{RESUMES}/{resume_id}/parsed", headers=other)

    assert response.status_code == 404
    assert response.json() == {"detail": "Resume not found."}


def test_parsed_requires_authentication(client, make_user):
    headers = make_user("noauth.parse@example.com")
    resume_id = upload(client, headers, "ravi.pdf", files.text_pdf())["id"]
    assert client.get(f"{RESUMES}/{resume_id}/parsed").status_code == 401


def test_deleting_resume_deletes_its_profile_revision(client, db, make_user):
    headers = make_user("delete.parse@example.com")
    resume_id = upload(client, headers, "ravi.pdf", files.text_pdf())["id"]
    count = text("SELECT count(*) FROM profile_revisions WHERE resume_id = :id")
    assert db.execute(count, {"id": resume_id}).scalar() == 1

    assert client.delete(f"{RESUMES}/{resume_id}", headers=headers).status_code == 204
    assert db.execute(count, {"id": resume_id}).scalar() == 0
