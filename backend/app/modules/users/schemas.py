"""What the API is allowed to show about a user. password_hash is never listed."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # build from a User row

    id: uuid.UUID
    email: str
    display_name: str
    is_active: bool
    created_at: datetime


class DeleteAccountRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
