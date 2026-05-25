from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.config import settings


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., max_length=128)
    first_name: str = Field(..., min_length=1, max_length=50)
    middle_initial: Optional[str] = Field(None, max_length=5)
    last_name: str = Field(..., min_length=1, max_length=50)
    phone_number: Optional[str] = Field(None, max_length=20)
    terms_accepted: bool


    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < settings.PASSWORD_MIN_LENGTH:
            raise ValueError(
                f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters."
            )
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        has_symbol = any(not c.isalnum() for c in v)
        if not (has_upper and has_lower and has_digit and has_symbol):
            raise ValueError(
                "Password must contain uppercase, lowercase, digit, and symbol."
            )
        return v

    @field_validator("terms_accepted")
    @classmethod
    def terms_must_be_accepted(cls, v: bool) -> bool:
        if not v:
            raise ValueError("You must accept the Terms & Conditions.")
        return v


class RegisterResponse(BaseModel):
    user_id: int
    email: EmailStr
    email_verified: bool
    message: str


class VerifyEmailRequest(BaseModel):
    token: str = Field(..., min_length=20)


class VerifyEmailResponse(BaseModel):
    user_id: int
    email: EmailStr
    email_verified: bool
    verified_at: datetime

# ---------------------------------------------------------------------------
# Login (phase 1: credentials → MFA challenge)
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class LoginResponse(BaseModel):
    challenge_id: str
    expiry_minutes: int
    message: str


# ---------------------------------------------------------------------------
# Login (phase 2: verify MFA → JWTs)
# ---------------------------------------------------------------------------

class LoginVerifyMfaRequest(BaseModel):
    """Verify an MFA challenge with EITHER a 6-digit code OR a link token.

    Exactly one of numeric_code / link_token must be provided. The service
    layer enforces this; the schema can't easily express XOR at the type
    level, so we accept both as Optional and let the service raise on
    misuse.
    """
    challenge_id: str = Field(..., min_length=20, max_length=64)
    numeric_code: Optional[str] = Field(None, min_length=6, max_length=6)
    link_token: Optional[str] = Field(None, min_length=20, max_length=64)

    @field_validator("numeric_code")
    @classmethod
    def numeric_code_is_digits(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.isdigit():
            raise ValueError("numeric_code must be all digits.")
        return v


class LoginVerifyMfaResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: int
    email: EmailStr
