"""Request/response schemas for guest verification endpoints."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


# ---------------------------------------------------------------------------
# POST /api/v1/guest/start-verification
# ---------------------------------------------------------------------------

class StartGuestVerificationRequest(BaseModel):
    email: EmailStr


class StartGuestVerificationResponse(BaseModel):
    verification_id: int
    expiry_minutes: int
    message: str


# ---------------------------------------------------------------------------
# POST /api/v1/guest/verify-code
# ---------------------------------------------------------------------------

class VerifyGuestCodeRequest(BaseModel):
    verification_id: int
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class VerifyGuestCodeResponse(BaseModel):
    session_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    email: str