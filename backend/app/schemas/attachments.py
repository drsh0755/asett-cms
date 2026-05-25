"""Schemas for guest attachment staging."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class StagedAttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    staged_attachment_id: int
    original_filename: str
    file_extension: str
    mime_type: str
    file_size_bytes: int
    expires_at: datetime