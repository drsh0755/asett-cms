"""Guest verification service.

Two public methods:
  - start_verification(email, send_email_callback, ip, user_agent)
        Stage a guest_verifications row with a hashed 6-digit code, send
        the code via email, commit on success. Atomic.
  - verify_code(verification_id, code)
        Validate the code against the staged row. On success, mark
        is_verified=True, set session_expires_at, return the row so the
        endpoint can mint a JWT.

Mirrors patterns from MfaService (Phase 3):
  - 6-digit codes generated with secrets.randbelow
  - Hashed at rest via hash_token (sha256 hex)
  - Constant-time compare via verify_token_hash (hmac.compare_digest)
  - Attempt counter increments on every miss; lockout at max_attempts
  - expires_at limits the guessing window
  - Generic errors on attacker-relevant states, specific on user-relevant

The "code already used" / "already verified" check is critical: we mint
exactly one session per verification row. Replay attempts get rejected.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    generate_numeric_code,
    hash_token,
    verify_token_hash,
)
from app.models.guest_verification import GuestVerification

logger = logging.getLogger(__name__)


SendGuestEmail = Callable[[str, str], Awaitable[None]]
"""Type alias for the email-send callback. Args: (to_email, code)."""


def _utc_now_naive() -> datetime:
    """UTC time as naive datetime, matching TIMESTAMP columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class GuestVerificationService:
    """Service layer for guest email verification."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # ------------------------------------------------------------------
    # start_verification
    # ------------------------------------------------------------------

    async def start_verification(
        self,
        email: str,
        send_email: SendGuestEmail,
        *,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> GuestVerification:
        """Create a new guest verification row and email the code.

        Per the agreed design (option A): every call creates a NEW row.
        Old rows for the same email stay in the table until they expire;
        only the latest one is meaningful but the model doesn't enforce
        uniqueness on email.

        Atomic email transaction: stage row -> flush -> send email ->
        commit on success, rollback on email failure. If email fails the
        row is rolled back, so we never have a code in the DB that the
        user can't receive.
        """
        code = generate_numeric_code()  # e.g. "654053"
        code_hash = hash_token(code)
        expires_at = _utc_now_naive() + timedelta(
            minutes=settings.GUEST_VERIFICATION_EXPIRY_MINUTES
        )

        verification = GuestVerification(
            email=email,
            verification_code_hash=code_hash,
            is_verified=False,
            attempts=0,
            max_attempts=5,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(verification)
        await self.db.flush()  # populate verification_id

        try:
            await send_email(email, code)
        except Exception as exc:
            await self.db.rollback()
            logger.exception(
                "guest verification: email send failed for %s: %s", email, exc
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Could not send verification email. Please try again.",
            ) from exc

        await self.db.commit()
        logger.info(
            "guest verification: created verification_id=%s for email=%s",
            verification.verification_id,
            email,
        )
        return verification

    # ------------------------------------------------------------------
    # verify_code
    # ------------------------------------------------------------------

    async def verify_code(
        self,
        verification_id: int,
        code: str,
    ) -> GuestVerification:
        """Verify the submitted code against the staged row.

        On success: marks is_verified=True, sets verified_at and
        session_expires_at, commits, returns the row.

        On failure: increments attempts, commits the increment, raises
        an HTTPException with an appropriate detail.

        Replay protection: if the row is already verified, refuse — exactly
        one session per verification row.
        """
        stmt = select(GuestVerification).where(
            GuestVerification.verification_id == verification_id
        )
        result = await self.db.execute(stmt)
        verification = result.scalar_one_or_none()

        # Generic error for "not found" — don't tell attackers which IDs exist.
        generic_invalid = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
        )

        if verification is None:
            logger.warning(
                "guest verify: verification_id=%s not found", verification_id
            )
            raise generic_invalid

        now = _utc_now_naive()

        # Order of checks matters: lockout before "already used" before
        # expiry. This way a locked-out attacker can't tell from the error
        # whether the code was right.
        if verification.attempts >= verification.max_attempts:
            logger.warning(
                "guest verify: verification_id=%s locked out (attempts=%s)",
                verification_id,
                verification.attempts,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed attempts. Please start over.",
            )

        if verification.is_verified:
            logger.warning(
                "guest verify: verification_id=%s already verified (replay attempt)",
                verification_id,
            )
            raise generic_invalid

        if verification.expires_at <= now:
            logger.warning(
                "guest verify: verification_id=%s expired at %s",
                verification_id,
                verification.expires_at.isoformat(),
            )
            raise generic_invalid

        # Constant-time hash compare.
        if not verify_token_hash(code, verification.verification_code_hash):
            verification.attempts += 1
            await self.db.commit()
            logger.warning(
                "guest verify: verification_id=%s wrong code (attempts now=%s)",
                verification_id,
                verification.attempts,
            )
            raise generic_invalid

        # Success: mark verified, set session window.
        verification.is_verified = True
        verification.verified_at = now
        verification.session_expires_at = now + timedelta(
            minutes=settings.JWT_GUEST_EXPIRES_MINUTES
        )
        await self.db.commit()
        logger.info(
            "guest verify: verification_id=%s verified, session expires %s",
            verification_id,
            verification.session_expires_at.isoformat(),
        )
        return verification