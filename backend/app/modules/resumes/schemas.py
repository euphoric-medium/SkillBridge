"""What the API shows about a resume. The storage key and disk path are never included."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    original_filename: str
    file_type: str
    file_size: int  # bytes
    status: str
    created_at: datetime
