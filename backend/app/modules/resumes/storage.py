"""Saving and deleting resume files on disk.

Files get random server-generated names ("storage keys"). The user's own file
name is never used in a path, and every path is checked to stay inside the
storage folder, so "../" tricks cannot reach other files.
"""

import os
import re
import uuid
from pathlib import Path

from app.core.config import get_settings
from app.modules.resumes.models import FileType

_STORAGE_KEY_PATTERN = re.compile(r"^[0-9a-f]{32}\.(pdf|docx)$")


def storage_root() -> Path:
    root = get_settings().resume_storage_path
    # Private to the app user (on Linux) when the app creates it; never shared.
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


def _path_for(storage_key: str) -> Path:
    if not _STORAGE_KEY_PATTERN.fullmatch(storage_key):
        raise ValueError("Invalid storage key")
    root = storage_root().resolve()
    path = (root / storage_key).resolve()
    if path.parent != root:  # defence in depth; the pattern already prevents this
        raise ValueError("Storage key resolves outside the storage folder")
    return path


def save_file(data: bytes, file_type: FileType) -> str:
    """Write the bytes under a new random name and return that name (the key).

    The file is written to a temporary name first and then renamed, so a crash
    mid-write never leaves a half-written file under a real key.
    """
    storage_key = f"{uuid.uuid4().hex}.{file_type.value}"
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
    return storage_key


def read_file(storage_key: str) -> bytes:
    return _path_for(storage_key).read_bytes()


def delete_file(storage_key: str) -> None:
    _path_for(storage_key).unlink(missing_ok=True)


def file_exists(storage_key: str) -> bool:
    return _path_for(storage_key).is_file()
