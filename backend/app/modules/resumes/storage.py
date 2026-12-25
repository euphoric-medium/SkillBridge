"""Saving, reading and deleting resume files.

Files get random server-generated names ("storage keys"). The user's own file
name is never used in a path, and every key is checked against one strict
pattern, so "../" tricks cannot reach other files.

RESUME_STORAGE_BACKEND chooses where the files are kept:
  - "local" (default): a folder on this machine (RESUME_STORAGE_DIR).
  - "database": the resume_files table, next to the resume's own row. For hosts
    whose disk doesn't survive a restart, such as Render's free plan.

Every function takes the request's database session. The database backend
saves and deletes in that session, so a file is committed, or rolled back,
together with its resume row. The local backend doesn't use it.
"""

import os
import re
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.resumes.models import FileType, ResumeFile

_STORAGE_KEY_PATTERN = re.compile(r"^[0-9a-f]{32}\.(pdf|docx)$")


def _check_key(storage_key: str) -> str:
    if not _STORAGE_KEY_PATTERN.fullmatch(storage_key):
        raise ValueError("Invalid storage key")
    return storage_key


def _in_database() -> bool:
    return get_settings().resume_storage_backend == "database"


# ---------- Local folder ----------


def storage_root() -> Path:
    root = get_settings().resume_storage_path
    # Private to the app user (on Linux) when the app creates it; never shared.
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


def _path_for(storage_key: str) -> Path:
    _check_key(storage_key)
    root = storage_root().resolve()
    path = (root / storage_key).resolve()
    if path.parent != root:  # defence in depth; the pattern already prevents this
        raise ValueError("Storage key resolves outside the storage folder")
    return path


def _write_local(storage_key: str, data: bytes) -> None:
    # Written to a temporary name first and then renamed, so a crash mid-write
    # never leaves a half-written file under a real key.
    final_path = _path_for(storage_key)
    temp_path = final_path.with_name(f".{storage_key}.part")
    try:
        with open(temp_path, "xb") as handle:  # "x": never overwrite anything
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, final_path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise


# ---------- What the rest of the app uses ----------


def save_file(db: Session, data: bytes, file_type: FileType) -> str:
    """Store the bytes under a new random name and return that name (the key).

    With the database backend nothing is written until the caller commits, and
    the resume row with this key has to be part of the same commit.
    """
    storage_key = f"{uuid.uuid4().hex}.{file_type.value}"
    if _in_database():
        db.add(ResumeFile(storage_key=storage_key, data=data))
    else:
        _write_local(storage_key, data)
    return storage_key


def read_file(db: Session, storage_key: str) -> bytes:
    """The file's bytes. FileNotFoundError if it isn't there."""
    _check_key(storage_key)
    if not _in_database():
        return _path_for(storage_key).read_bytes()
    data = db.scalar(select(ResumeFile.data).where(ResumeFile.storage_key == storage_key))
    if data is None:
        raise FileNotFoundError("No stored file for this resume")
    return data


def delete_file(db: Session, storage_key: str) -> None:
    """Remove the file. A file that is already gone is not an error.

    With the database backend there is nothing left to do: the file row was
    deleted with its resume row (ON DELETE CASCADE), or never committed.
    """
    _check_key(storage_key)
    if not _in_database():
        _path_for(storage_key).unlink(missing_ok=True)


def file_exists(db: Session, storage_key: str) -> bool:
    _check_key(storage_key)
    if not _in_database():
        return _path_for(storage_key).is_file()
    return db.scalar(select(ResumeFile.storage_key).where(ResumeFile.storage_key == storage_key)) is not None
