"""Schemas for reviewer (admin) complaint endpoints."""

from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- List ----------

class ComplaintListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    complaint_id: int
    tracking_id: Optional[str]
    status_code: str
    status_name: str
    complaint_type_code: Optional[str] = None
    complaint_type_name: Optional[str] = None
    complainant_name: Optional[str] = None
    fae_organization_name: Optional[str] = None
    submission_date: Optional[datetime]
    created_at: datetime


class ComplaintListResponse(BaseModel):
    total: int
    items: List[ComplaintListItem]


# ---------- Detail ----------

class AddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    address_id: int
    address_line_1: str
    address_line_2: Optional[str] = None
    city: str
    state_code: Optional[str] = None
    state_name: Optional[str] = None
    zip_code: str
    zip_extension: Optional[str] = None


class ComplainantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    complainant_id: int
    title_name: Optional[str] = None
    first_name: str
    middle_initial: Optional[str] = None
    last_name: str
    organization_name: str
    org_type_code: Optional[str] = None
    org_type_name: Optional[str] = None
    org_type_other: Optional[str] = None
    organization_role: Optional[str] = None
    organization_phone: str
    address: AddressOut
    email: EmailStr
    contact_phone: str
    cell_phone: Optional[str] = None


class FaeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fae_id: int
    fae_organization_name: str
    org_type_code: Optional[str] = None
    org_type_name: Optional[str] = None
    organization_role: Optional[str] = None
    title_name: Optional[str] = None
    first_name: str
    middle_initial: Optional[str] = None
    last_name: str
    address: AddressOut
    contact_email: EmailStr
    phone_number: str
    cell_phone: Optional[str] = None


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    attachment_id: int
    original_filename: str
    file_extension: str
    mime_type: str
    file_size_bytes: int
    attachment_type_name: Optional[str] = None
    virus_scan_status: str
    created_at: datetime


class StatusHistoryEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    history_id: int
    from_status_code: Optional[str] = None
    to_status_code: str
    changed_by_email: Optional[str] = None
    notes: Optional[str] = None
    changed_at: datetime


class ComplaintDetailResponse(BaseModel):
    complaint_id: int
    tracking_id: Optional[str]

    status_code: str
    status_name: str

    complaint_type_code: Optional[str] = None
    complaint_type_name: Optional[str] = None
    transaction_type_code: Optional[str] = None
    transaction_type_name: Optional[str] = None

    complaint_description: Optional[str]
    incident_occurred_date: Optional[date]
    previous_complaint_tracking_id: Optional[str]
    actions_taken_to_resolve: Optional[str]
    charging_fee_to_conduct_transaction: Optional[bool]
    consent_to_share_info: Optional[bool]

    guest_email: Optional[str]
    is_guest_submission: bool

    submission_date: Optional[datetime]
    created_at: datetime

    complainant: ComplainantOut
    filed_against_entity: FaeOut
    attachments: List[AttachmentOut]
    status_history: List[StatusHistoryEntry]


# ---------- Action ----------

class ComplaintActionRequest(BaseModel):
    action: Literal["approve", "deny", "needs_more_info"]
    notes: Optional[str] = Field(None, max_length=2000)


class ComplaintActionResponse(BaseModel):
    complaint_id: int
    tracking_id: Optional[str]
    new_status_code: str
    new_status_name: str
    message: str