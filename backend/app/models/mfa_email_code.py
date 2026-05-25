from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Enum, ForeignKey, String, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class MfaEmailCode(Base):
    """A single MFA challenge issued during login.

    One row generates two verification methods:
      - numeric_code_hash: hash of a 6-digit code the user can type in
      - link_token_hash:   hash of a longer opaque token embedded in an email link

    Either method verifies the same challenge. Using one consumes the row
    (used_at is set), which invalidates the other.
    """

    __tablename__ = "mfa_email_codes"

    code_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
    )

    # Opaque per-challenge ID returned to the client after /login.
    # The client passes this back in /login/verify-mfa to identify which
    # challenge they're answering. Unique across all rows.
    challenge_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )

    # Hashes of the two verification methods. Both populated on creation.
    numeric_code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    link_token_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    purpose: Mapped[str] = mapped_column(
        Enum(
            "login",
            "sensitive_action",
            "password_reset",
            name="mfa_purpose",
        ),
        nullable=False,
        default="login",
    )

    attempts: Mapped[int] = mapped_column(default=0)
    max_attempts: Mapped[int] = mapped_column(default=5)

    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP, nullable=True)

    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=func.current_timestamp()
    )
