"""Resume files kept in PostgreSQL (RESUME_STORAGE_BACKEND=database), against the real test database."""

import uuid

import pytest
from sqlalchemy import text

from app.core.config import Settings, get_settings, settings_problems
from app.modules.resumes import processing, storage
from app.modules.resumes.models import FileType, Resume, ResumeStatus
from tests import resume_files as files

RESUMES = "/api/v1/resumes"


@pytest.fixture(autouse=True)
def database_storage(monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "resume_storage_backend", "database")
    # Anything written to a folder by mistake would show up here.
    folder = tmp_path / "resumes"
    monkeypatch.setattr(get_settings(), "resume_storage_dir", str(folder))
    yield
    assert not folder.exists() or not any(folder.iterdir())


def upload(client, headers, name, data):
    return client.post(RESUMES, headers=headers, files={"file": (name, data, "application/octet-stream")})


def resume_rows(db):
    existing = db.info.get("existing_resume_ids", set())
    return [row for row in db.execute(text("SELECT * FROM resumes")).mappings().all()
            if row["id"] not in existing]


def stored_files(db) -> dict[str, bytes]:
    """File rows of resumes this test created."""
    existing = db.info.get("existing_resume_ids", set())
    rows = db.execute(text(
        "SELECT f.storage_key, f.data, r.id FROM resume_files f JOIN resumes r USING (storage_key)")).all()
    return {key: bytes(data) for key, data, resume_id in rows if resume_id not in existing}


def all_file_keys(db) -> set[str]:
    return set(db.execute(text("SELECT storage_key FROM resume_files")).scalars())


# ---------- Upload, processing, deletion ----------


def test_upload_keeps_the_file_in_the_database(client, db, make_user):
    headers = make_user("db.upload@example.com")
    data = files.text_pdf()

    response = upload(client, headers, "Ravi Kumar CV.pdf", data)

    assert response.status_code == 201, response.text
    assert "storage_key" not in response.json()
    row = next(r for r in resume_rows(db) if str(r["id"]) == response.json()["id"])
    assert stored_files(db) == {row["storage_key"]: data}
    assert row["storage_key"] != "Ravi Kumar CV.pdf"


def test_processing_reads_the_file_from_the_database(client, make_user):
    headers = make_user("db.parse@example.com")
    resume_id = upload(client, headers, "ravi.pdf", files.text_pdf()).json()["id"]

    result = client.get(f"{RESUMES}/{resume_id}/parsed", headers=headers).json()

    assert result["status"] == "extracted"
    assert result["parsed"]["personal"]["name"]["value"] == "Ravi Kumar"


def test_docx_is_stored_and_read_too(client, db, make_user):
    headers = make_user("db.docx@example.com")
    resume_id = upload(client, headers, "asha.docx", files.sample_docx()).json()["id"]
    assert list(stored_files(db))[0].endswith(".docx")
    assert client.get(f"{RESUMES}/{resume_id}/parsed", headers=headers).json()["status"] == "extracted"


def test_deleting_a_resume_deletes_its_file_in_the_same_commit(client, db, make_user):
    headers = make_user("db.delete@example.com")
    resume_id = upload(client, headers, "cv.pdf", files.text_pdf()).json()["id"]
    assert len(stored_files(db)) == 1

    assert client.delete(f"{RESUMES}/{resume_id}", headers=headers).status_code == 204

    assert resume_rows(db) == []
    assert stored_files(db) == {}


def test_another_user_cannot_delete_the_file(client, db, make_user):
    owner = make_user("db.owner@example.com")
    other = make_user("db.other@example.com")
    resume_id = upload(client, owner, "cv.pdf", files.text_pdf()).json()["id"]

    assert client.delete(f"{RESUMES}/{resume_id}", headers=other).status_code == 404
    assert client.get(f"{RESUMES}/{resume_id}/parsed", headers=other).status_code == 404

    assert len(stored_files(db)) == 1


def test_a_failed_database_write_saves_neither_row(client, db, make_user, monkeypatch):
    headers = make_user("db.fail@example.com")
    files_before = all_file_keys(db)

    def broken_commit():
        raise RuntimeError("simulated database failure")

    monkeypatch.setattr(db, "commit", broken_commit)
    with pytest.raises(RuntimeError, match="simulated database failure"):
        upload(client, headers, "cv.pdf", files.text_pdf())
    monkeypatch.undo()

    assert resume_rows(db) == []
    assert all_file_keys(db) == files_before


def test_deleting_a_user_removes_their_files_too(client, db, make_user):
    headers = make_user("db.user.gone@example.com")
    upload(client, headers, "cv.pdf", files.text_pdf())
    assert len(stored_files(db)) == 1

    db.execute(text("DELETE FROM users WHERE email = 'db.user.gone@example.com'"))

    assert resume_rows(db) == [] and stored_files(db) == {}


def test_a_resume_whose_file_row_is_missing_fails_processing(client, db, make_user):
    headers = make_user("db.lost@example.com")
    resume_id = upload(client, headers, "cv.pdf", files.text_pdf()).json()["id"]
    resume = db.get(Resume, uuid.UUID(resume_id))
    db.execute(text("DELETE FROM resume_files WHERE storage_key = :key"), {"key": resume.storage_key})
    resume.status = ResumeStatus.UPLOADED.value
    db.commit()

    processing.process_resume(resume.id)

    result = client.get(f"{RESUMES}/{resume_id}/parsed", headers=headers).json()
    assert result["status"] == "failed" and result["failure_code"] == "processing_error"


# ---------- The storage functions ----------


def test_read_exists_and_delete_by_key(client, db, make_user):
    headers = make_user("db.functions@example.com")
    data = files.text_pdf()
    upload(client, headers, "cv.pdf", data)
    key = next(iter(stored_files(db)))

    assert storage.read_file(db, key) == data
    assert storage.file_exists(db, key)

    missing = "0" * 32 + ".pdf"
    assert not storage.file_exists(db, missing)
    with pytest.raises(FileNotFoundError):
        storage.read_file(db, missing)
    storage.delete_file(db, missing)  # nothing to do, no error


@pytest.mark.parametrize("bad_key", ["../other.pdf", "x' OR '1'='1", "ABC.pdf", "0" * 32 + ".exe", ""])
def test_keys_are_checked_before_any_query(db, bad_key):
    for call in (storage.read_file, storage.delete_file, storage.file_exists):
        with pytest.raises(ValueError):
            call(db, bad_key)


def test_a_file_row_needs_its_resume_row(db):
    """The foreign key: a file can't be stored for a resume that doesn't exist."""
    from sqlalchemy.exc import IntegrityError

    storage.save_file(db, b"%PDF-1.4 orphan", FileType.PDF)
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_local_storage_is_still_the_default(tmp_path, monkeypatch, db):
    monkeypatch.setattr(get_settings(), "resume_storage_backend", "local")
    folder = tmp_path / "local-default"
    monkeypatch.setattr(get_settings(), "resume_storage_dir", str(folder))
    key = storage.save_file(db, b"local data", FileType.PDF)
    assert (folder / key).read_bytes() == b"local data"
    assert key not in all_file_keys(db)
    storage.delete_file(db, key)
    assert not (folder / key).exists()


# ---------- Settings ----------


def test_the_default_backend_is_local():
    assert Settings(_env_file=None, app_env="development").resume_storage_backend == "local"


def test_an_unknown_backend_is_refused():
    problems = settings_problems(Settings(_env_file=None, app_env="development", resume_storage_backend="r2"))
    assert any("RESUME_STORAGE_BACKEND must be one of local, database" in p for p in problems)


def test_a_deployment_on_the_database_needs_no_storage_folder():
    settings = Settings(_env_file=None, app_env="staging", resume_storage_backend="database",
                        resume_storage_dir="")
    assert not any("RESUME_STORAGE_DIR" in p for p in settings_problems(settings))


def test_a_deployment_on_a_local_folder_still_needs_one():
    settings = Settings(_env_file=None, app_env="staging", resume_storage_backend="local", resume_storage_dir="")
    assert any("RESUME_STORAGE_DIR is not set" in p for p in settings_problems(settings))
