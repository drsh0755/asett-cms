"""Response schemas for GET /api/v1/lookups.

Flat shape (decision C1): one key per lookup table.
"""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class _LookupBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ComplaintTypeOut(_LookupBase):
    complaint_type_id: int
    code: str
    name: str
    description: Optional[str] = None
    sort_order: int


class TransactionTypeOut(_LookupBase):
    transaction_type_id: int
    complaint_type_id: int
    code: str
    name: str
    sort_order: int


class AttachmentTypeOut(_LookupBase):
    attachment_type_id: int
    name: str
    sort_order: int


class AllowedFileTypeOut(_LookupBase):
    file_type_id: int
    extension: str
    mime_type: str
    description: Optional[str] = None
    max_size_mb: int


class OrganizationTypeOut(_LookupBase):
    org_type_id: int
    code: str
    name: str
    sort_order: int


class TitleOut(_LookupBase):
    title_id: int
    name: str
    sort_order: int


class StateOut(_LookupBase):
    state_id: int
    code: str
    name: str
    is_territory: bool


class ComplaintStatusOut(_LookupBase):
    status_id: int
    code: str
    name: str
    description: Optional[str] = None
    sort_order: int
    is_terminal: bool


class LookupsResponse(BaseModel):
    complaint_types: List[ComplaintTypeOut]
    transaction_types: List[TransactionTypeOut]
    attachment_types: List[AttachmentTypeOut]
    allowed_file_types: List[AllowedFileTypeOut]
    organization_types: List[OrganizationTypeOut]
    titles: List[TitleOut]
    states: List[StateOut]
    complaint_statuses: List[ComplaintStatusOut]