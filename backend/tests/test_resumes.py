"""Resume upload, listing, details and deletion against the real PostgreSQL database.

Files are written to a temporary folder per test, never to backend/storage.
"""

import hashlib
import io
import uuid
import zipfile

import pytest
from sqlalchemy import text

from app.core.config import get_settings

RESUMES = "/api/v1/resumes"

DOCX_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="{main}"/>'
    "</Types>"
)
DOCX_MAIN = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
DOCM_MAIN = "application/vnd.ms-word.document.macroEnabled.main+xml"


def make_pdf() -> bytes:
    return (
        b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [] /Count 0 >>\nendobj\n"
        b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
    )


def make_docx(main_type: str = DOCX_MAIN) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", DOCX_CONTENT_TYPES.format(main=main_type))
        archive.writestr("word/document.xml", "<w:document/>")
    return buffer.getvalue()


def make_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("notes.txt", "just a zip, not a Word document")
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def storage_dir(tmp_path, monkeypatch):
    folder = tmp_path / "resumes"
    monkeypatch.setattr(get_settings(), "resume_storage_dir", str(folder))
    return folder


def stored_files(folder):
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []


def upload(client, headers, name, data, content_type="application/octet-stream"):
    return client.post(RESUMES, headers=headers, files={"file": (name, data, content_type)})


def resume_rows(db):
    """The resumes this test created (rows already in the database are left out)."""
    existing = db.info.get("existing_resume_ids", set())
    return [row for row in db.execute(text("SELECT * FROM resumes ORDER BY created_at")).mappings().all()
            if row["id"] not in existing]


# ---------- Upload ----------

def test_upload_pdf(client, db, make_user, storage_dir):
    headers = make_user("pdf.owner@example.com")
    data = make_pdf()

    response = upload(client, headers, "Asha Rao CV.pdf", data, "application/pdf")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["original_filename"] == "Asha Rao CV.pdf"
    assert body["file_type"] == "pdf"
    assert body["file_size"] == len(data)
    assert body["status"] == "uploaded"
    assert "storage_key" not in body and "path" not in str(body).lower()

    [row] = resume_rows(db)
    owner_id = db.execute(text("SELECT id FROM users WHERE email='pdf.owner@example.com'")).scalar()
    assert row["user_id"] == owner_id
    assert row["sha256"] == hashlib.sha256(data).hexdigest()
    assert row["storage_key"] != "Asha Rao CV.pdf"
    assert stored_files(storage_dir) == [row["storage_key"]]
    assert (storage_dir / row["storage_key"]).read_bytes() == data


def test_upload_docx(client, db, make_user, storage_dir):
    headers = make_user("docx.owner@example.com")

    response = upload(client, headers, "resume.DOCX", make_docx())

    assert response.status_code == 201, response.text
    assert response.json()["file_type"] == "docx"
    [row] = resume_rows(db)
    assert row["storage_key"].endswith(".docx")
    assert stored_files(storage_dir) == [row["storage_key"]]


@pytest.mark.parametrize(
    ("name", "data", "message"),
    [
        ("resume.txt", b"plain text resume", "Only PDF (.pdf) and Word (.docx)"),
        ("resume.doc", b"\xd0\xcf\x11\xe0 old word format", "Only PDF (.pdf) and Word (.docx)"),
        ("resume", make_pdf(), "Only PDF (.pdf) and Word (.docx)"),
        ("fake.pdf", b"I am a text file renamed to .pdf", "not a valid PDF"),
        ("fake.docx", b"I am a text file renamed to .docx", "not a valid Word"),
        ("docx-renamed.pdf", make_docx(), "not a valid PDF"),
        ("pdf-renamed.docx", make_pdf(), "not a valid Word"),
        ("archive.docx", make_zip(), "not a valid Word"),
        ("macros.docx", make_docx(DOCM_MAIN), "not a valid Word"),
    ],
)
def test_upload_rejects_unsupported_or_disguised_files(client, db, make_user, storage_dir, name, data, message):
    headers = make_user("types@example.com")

    response = upload(client, headers, name, data, "application/pdf")  # client's MIME type is ignored

    assert response.status_code == 415
    assert message in response.json()["detail"]
    assert resume_rows(db) == []
    assert stored_files(storage_dir) == []


def test_upload_rejects_oversized_file(client, db, make_user, storage_dir, monkeypatch):
    monkeypatch.setattr(get_settings(), "resume_max_size_mb", 1)
    headers = make_user("big@example.com")
    too_big = make_pdf()[:-7] + b"0" * (1024 * 1024) + b"\n%%EOF\n"

    response = upload(client, headers, "big.pdf", too_big)

    assert response.status_code == 413
    assert response.json()["detail"] == "The file is larger than the 1 MB limit."
    assert resume_rows(db) == []
    assert stored_files(storage_dir) == []


def test_upload_rejects_empty_file(client, db, make_user, storage_dir):
    headers = make_user("empty@example.com")
    response = upload(client, headers, "empty.pdf", b"")
    assert response.status_code == 400
    assert resume_rows(db) == [] and stored_files(storage_dir) == []


def test_upload_requires_authentication(client, db, storage_dir):
    response = upload(client, {}, "cv.pdf", make_pdf())
    assert response.status_code == 401
    assert resume_rows(db) == [] and stored_files(storage_dir) == []


def test_upload_with_invalid_token_is_rejected(client, db, storage_dir):
    response = upload(client, {"Authorization": "Bearer not-a-token"}, "cv.pdf", make_pdf())
    assert response.status_code == 401
    assert resume_rows(db) == [] and stored_files(storage_dir) == []


def test_path_traversal_in_filename_is_neutralised(client, db, make_user, storage_dir, tmp_path):
    headers = make_user("traversal@example.com")

    response = upload(client, headers, "../../../evil.pdf", make_pdf())

    assert response.status_code == 201
    assert response.json()["original_filename"] == "evil.pdf"
    [row] = resume_rows(db)
    assert stored_files(storage_dir) == [row["storage_key"]]  # only inside the storage folder
    assert not (tmp_path / "evil.pdf").exists()
    assert not any(p.name == "evil.pdf" for p in tmp_path.rglob("*"))


def test_windows_style_path_in_filename_is_neutralised(client, make_user):
    headers = make_user("winpath@example.com")
    response = upload(client, headers, "C:\\Users\\asha\\Desktop\\My CV.pdf", make_pdf())
    assert response.status_code == 201
    assert response.json()["original_filename"] == "My CV.pdf"


def test_failed_database_write_leaves_no_orphan_file(client, db, make_user, storage_dir, monkeypatch):
    headers = make_user("dbfail@example.com")

    def broken_commit():
        raise RuntimeError("simulated database failure")

    monkeypatch.setattr(db, "commit", broken_commit)
    with pytest.raises(RuntimeError):
        upload(client, headers, "cv.pdf", make_pdf())

    monkeypatch.undo()
    assert stored_files(storage_dir) == []
    assert resume_rows(db) == []


# ---------- Listing ----------

def test_list_returns_only_own_resumes(client, make_user):
    asha = make_user("asha@example.com")
    ravi = make_user("ravi@example.com")
    upload(client, asha, "asha-1.pdf", make_pdf())
    upload(client, asha, "asha-2.docx", make_docx())
    upload(client, ravi, "ravi.pdf", make_pdf())

    asha_list = client.get(RESUMES, headers=asha)
    ravi_list = client.get(RESUMES, headers=ravi)

    assert asha_list.status_code == 200
    assert {r["original_filename"] for r in asha_list.json()} == {"asha-1.pdf", "asha-2.docx"}
    assert [r["original_filename"] for r in ravi_list.json()] == ["ravi.pdf"]
    assert all("storage_key" not in r for r in asha_list.json())


def test_list_is_empty_for_new_user(client, make_user):
    assert client.get(RESUMES, headers=make_user("new@example.com")).json() == []


def test_list_requires_authentication(client):
    assert client.get(RESUMES).status_code == 401


# ---------- Details ----------

def test_get_own_resume(client, make_user):
    headers = make_user("owner@example.com")
    resume_id = upload(client, headers, "cv.pdf", make_pdf()).json()["id"]

    response = client.get(f"{RESUMES}/{resume_id}", headers=headers)

    assert response.status_code == 200
    assert response.json()["id"] == resume_id


def test_other_users_resume_is_not_found(client, make_user):
    asha = make_user("asha@example.com")
    ravi = make_user("ravi@example.com")
    resume_id = upload(client, asha, "asha.pdf", make_pdf()).json()["id"]

    other = client.get(f"{RESUMES}/{resume_id}", headers=ravi)
    missing = client.get(f"{RESUMES}/{uuid.uuid4()}", headers=ravi)

    # Same 404 as a resume that doesn't exist: nothing reveals it's there.
    assert other.status_code == missing.status_code == 404
    assert other.json() == missing.json() == {"detail": "Resume not found."}


def test_invalid_resume_id_is_rejected(client, make_user):
    headers = make_user("badid@example.com")
    assert client.get(f"{RESUMES}/not-a-uuid", headers=headers).status_code == 422


# ---------- Deletion ----------

def test_delete_own_resume_removes_file_and_record(client, db, make_user, storage_dir):
    headers = make_user("deleter@example.com")
    resume_id = upload(client, headers, "cv.pdf", make_pdf()).json()["id"]
    assert len(stored_files(storage_dir)) == 1

    response = client.delete(f"{RESUMES}/{resume_id}", headers=headers)

    assert response.status_code == 204
    assert response.content == b""
    assert resume_rows(db) == []
    assert stored_files(storage_dir) == []
    assert client.get(f"{RESUMES}/{resume_id}", headers=headers).status_code == 404


def test_cannot_delete_other_users_resume(client, db, make_user, storage_dir):
    asha = make_user("asha@example.com")
    ravi = make_user("ravi@example.com")
    resume_id = upload(client, asha, "asha.pdf", make_pdf()).json()["id"]

    response = client.delete(f"{RESUMES}/{resume_id}", headers=ravi)

    assert response.status_code == 404
    assert len(resume_rows(db)) == 1
    assert len(stored_files(storage_dir)) == 1
    assert client.get(f"{RESUMES}/{resume_id}", headers=asha).status_code == 200


def test_delete_requires_authentication(client, make_user):
    headers = make_user("auth.delete@example.com")
    resume_id = upload(client, headers, "cv.pdf", make_pdf()).json()["id"]
    assert client.delete(f"{RESUMES}/{resume_id}").status_code == 401


def test_delete_still_succeeds_if_file_already_missing(client, db, make_user, storage_dir):
    headers = make_user("missing.file@example.com")
    resume_id = upload(client, headers, "cv.pdf", make_pdf()).json()["id"]
    for path in storage_dir.iterdir():
        path.unlink()

    assert client.delete(f"{RESUMES}/{resume_id}", headers=headers).status_code == 204
    assert resume_rows(db) == []


def test_docx_with_oversized_uncompressed_content_is_rejected(client, db, make_user, storage_dir, monkeypatch):
    from app.modules.resumes import validation

    # Lower the limit so a small test file counts as a "zip bomb".
    monkeypatch.setattr(validation, "DOCX_MAX_UNCOMPRESSED_BYTES", 10_000)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", DOCX_CONTENT_TYPES.format(main=DOCX_MAIN))
        archive.writestr("word/document.xml", "<w:document>" + "A" * 50_000 + "</w:document>")
    headers = make_user("bomb@example.com")

    response = upload(client, headers, "bomb.docx", buffer.getvalue())

    assert response.status_code == 415
    assert resume_rows(db) == [] and stored_files(storage_dir) == []
