"""Schemas for POST /api/v1/complaints.

Mirrors the four logical sections of the form:
  1. Complainant (with address)
  2. Filed-against entity (with address)
  3. Complaint details (type, transaction, description, etc.)
  4. Attachments (list of staged_attachment_ids to promote)

The backend accepts the full ASETT field set even if the showcase form
exposes a subset. Optional fields are genuinely optional.
"""

from datetime import date
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Address ----------

class AddressIn(BaseModel):
    address_line_1: str = Field(..., min_length=1, max_length=255)
    address_line_2: Optional[str] = Field(None, max_length=255)
    city: str = Field(..., min_length=1, max_length=100)
    state_id: int
    zip_code: str = Field(..., min_length=5, max_length=10)
    zip_extension: Optional[str] = Field(None, max_length=4)


# ---------- Complainant ----------

class ComplainantIn(BaseModel):
    title_id: Optional[int] = None
    first_name: str = Field(..., min_length=1, max_length=50)
    middle_initial: Optional[str] = Field(None, max_length=5)
    last_name: str = Field(..., min_length=1, max_length=50)

    organization_name: str = Field(..., min_length=1, max_length=200)
    org_type_id: int
    org_type_other: Optional[str] = Field(None, max_length=100)
    organization_role: Optional[str] = Field(None, max_length=100)
    organization_phone: str = Field(..., min_length=1, max_length=20)

    address: AddressIn

    email: EmailStr
    contact_phone: str = Field(..., min_length=1, max_length=20)
    cell_phone: Optional[str] = Field(None, max_length=20)


# ---------- Filed Against Entity ----------

class FiledAgainstEntityIn(BaseModel):
    fae_organization_name: str = Field(..., min_length=1, max_length=200)
    org_type_id: Optional[int] = None
    organization_role: Optional[str] = Field(None, max_length=100)

    title_id: int
    first_name: str = Field(..., min_length=1, max_length=50)
    middle_initial: Optional[str] = Field(None, max_length=5)
    last_name: str = Field(..., min_length=1, max_length=50)

    address: AddressIn

    contact_email: EmailStr
    phone_number: str = Field(..., min_length=1, max_length=20)
    cell_phone: Optional[str] = Field(None, max_length=20)


# ---------- Complaint Details ----------

class ComplaintDetailsIn(BaseModel):
    complaint_type_id: int
    transaction_type_id: int
    complaint_description: str = Field(..., min_length=1)
    incident_occurred_date: Optional[date] = None
    previous_complaint_tracking_id: Optional[str] = Field(None, max_length=20)
    actions_taken_to_resolve: Optional[str] = None
    charging_fee_to_conduct_transaction: Optional[bool] = None
    consent_to_share_info: bool


# ---------- Top-level request ----------

class ComplaintSubmitRequest(BaseModel):
    complainant: ComplainantIn
    filed_against_entity: FiledAgainstEntityIn
    complaint: ComplaintDetailsIn
    staged_attachment_ids: List[int] = Field(default_factory=list)


# ---------- Response ----------

class ComplaintSubmitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    complaint_id: int
    tracking_id: str
    status: str = "RECEIVED"
    attachment_count: int
    message: str = "Complaint submitted successfully."