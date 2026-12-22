"""What the API shows about a resume. The storage key and disk path are never included."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.modules.resumes.parsing.schemas import ParsedResume


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    original_filename: str
    file_type: str
    file_size: int  # bytes
    status: str
    failure_code: str | None = None     # set when status is "failed"
    failure_message: str | None = None  # safe to show the candidate
    # Confirmation state of the latest profile revision; null until extracted.
    profile_status: str | None = None   # "unconfirmed" or "confirmed"
    created_at: datetime


class RevisionInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    revision_number: int
    source: str
    method_version: str
    created_at: datetime


class ParsedResumeOut(BaseModel):
    """Parsing result for one resume. `parsed` is null until status is "extracted"."""

    resume_id: uuid.UUID
    status: str
    failure_code: str | None = None
    failure_message: str | None = None
    revision: RevisionInfo | None = None
    parsed: ParsedResume | None = None
    extracted_text: str | None = None  # only with ?include_text=true
