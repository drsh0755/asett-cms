"""
Guest verification: ephemeral email-verification records for guest complaint
filing.

Mirrors the mfa_email_codes pattern from Phase 3, but for users who are NOT
registered. The flow:
  1. Guest enters email -> /api/v1/guest/start-verification
  2. Backend creates a row here with a hashed 6-digit code, emails the code.
  3. Guest enters code -> /api/v1/guest/verify-code
  4. Backend marks is_verified=TRUE, mints a short-lived guest session token
     stored in session_token (also returned as a JWT to the client).
  5. Guest uses the JWT to submit complaints + attachments. session_expires_at
     gates how long it stays valid.

Defense-in-depth: attempts is incremented on every failed code submission;
after max_attempts the row is locked out. expires_at limits the window for
guessing.

Stored fields are hashes (never the raw code or raw session token). See
app/core/security.py:hash_token.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, SmallInteger, String, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class GuestVerification(Base):
    __tablename__ = "guest_verifications"

    verification_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    verification_code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    attempts: Mapped[int] = mapped_column(SmallInteger, default=0)
    max_attempts: Mapped[int] = mapped_column(SmallInteger, default=5)
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)

    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Session token (hashed) issued AFTER verification succeeds. Lets the
    # guest authenticate subsequent uploads + the final submit. Stored
    # alongside the verification row so we can revoke by clearing the column.
    session_token: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    session_expires_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp()
    )

    def __repr__(self) -> str:
        return f"<GuestVerification id={self.verification_id} email={self.email!r} verified={self.is_verified}>"