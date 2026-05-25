"""MFA challenge lifecycle.

A "challenge" is a single login-step-2 attempt: one row in mfa_email_codes
that bundles a 6-digit numeric code AND a longer opaque link token. Either
verifies the same challenge. Using one consumes the row, invalidating the
other.

The atomic transaction discipline matches AuthService.register():
  - stage the row inside the open transaction
  - await the email callback
  - commit only if the email send succeeds
  - on any exception, get_db()'s except clause rolls back

Caller responsibilities:
  - Pass an authenticated User to create_challenge() (LoginService verifies
    the password before calling here).
  - Provide a SendMfaEmail callback that handles email plumbing — this
    service does not import or know about EmailService.
"""

from datetime import datetime, timedelta, timezone
from typing import Awaitable, Callable, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    generate_numeric_code,
    generate_url_token,
    hash_token,
    verify_token_hash,
)
from app.models import MfaEmailCode, User


# Type alias for the email-send callback.
# Receives (user, numeric_code_plaintext, link_token_plaintext, challenge_id).
# Returns nothing; raises on send failure so the transaction can roll back.
SendMfaEmail = Callable[[User, str, str, str], Awaitable[None]]


class MfaService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # -----------------------------------------------------------------
    # Create
    # -----------------------------------------------------------------
    async def create_challenge(
        self,
        user: User,
        send_mfa_email: SendMfaEmail,
        *,
        purpose: str = "login",
        ip_address: Optional[str] = None,
    ) -> str:
        """Issue a new MFA challenge for `user` and email both codes.

        Returns the `challenge_id` (opaque, 43 url-safe chars) the client
        will pass back to verify_challenge(). The numeric code and link
        token never leave the email — they are not returned to the API
        caller.

        Atomic: the row is committed only if send_mfa_email() succeeds.
        """
        # Generate the three secrets
        challenge_id = generate_url_token()      # 43 chars, ~256 bits
        numeric_code = generate_numeric_code()    # 6 digits
        link_token = generate_url_token()         # 43 chars, ~256 bits

        # Stage the row inside the open transaction (not yet committed)
        row = MfaEmailCode(
            user_id=user.user_id,
            challenge_id=challenge_id,
            numeric_code_hash=hash_token(numeric_code),
            link_token_hash=hash_token(link_token),
            purpose=purpose,
            attempts=0,
            max_attempts=settings.MAX_LOGIN_ATTEMPTS,
            expires_at=datetime.now(timezone.utc)
            + timedelta(minutes=settings.MFA_CODE_EXPIRY_MINUTES),
            ip_address=ip_address,
        )
        self.db.add(row)
        await self.db.flush()  # row gets its code_id, still inside tx

        # Send the email. If this raises, get_db() rolls everything back
        # and no row is persisted.
        await send_mfa_email(user, numeric_code, link_token, challenge_id)

        # Email succeeded — commit
        await self.db.commit()

        return challenge_id

    # -----------------------------------------------------------------
    # Verify
    # -----------------------------------------------------------------
    async def verify_challenge(
        self,
        challenge_id: str,
        *,
        numeric_code: Optional[str] = None,
        link_token: Optional[str] = None,
    ) -> User:
        """Verify an MFA challenge with EITHER the numeric code OR the link token.

        Exactly one of numeric_code / link_token must be provided.
        Returns the User on success. Raises HTTPException on any failure.
        """
        # Caller contract: exactly one secret provided.
        if (numeric_code is None) == (link_token is None):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide exactly one of numeric_code or link_token.",
            )

        # Look up by challenge_id. Wrong/missing id → generic invalid response.
        row = await self.db.scalar(
            select(MfaEmailCode).where(MfaEmailCode.challenge_id == challenge_id)
        )
        if not row:
            # Match the wrong-code response below to avoid leaking whether a
            # challenge_id exists. No attempts to increment (no row to mutate).
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification details.",
            )

        # State checks: lockout, used, expired.
        # Lockout check comes BEFORE used_at because exhausting attempts
        # sets used_at as a side effect; checking used_at first would
        # mask the more-specific lockout state with a misleading
        # "already used" message.
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        if row.attempts >= row.max_attempts:
            # Already locked; mark used to keep state clean and respond.
            # (used_at may already be set from the increment that triggered
            # lockout; setting again is a no-op.)
            row.used_at = now
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Too many failed attempts. Please log in again to receive a new code.",
            )

        if row.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This verification challenge has already been used.",
            )

        if row.expires_at < now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This verification challenge has expired.",
            )
        
        
        # Constant-time hash compare on whichever secret was provided.
        if numeric_code is not None:
            matched = verify_token_hash(numeric_code, row.numeric_code_hash)
        else:
            assert link_token is not None  # narrowed by the XOR check above
            matched = verify_token_hash(link_token, row.link_token_hash)

        if not matched:
            # Increment, persist, and respond. If this puts us at the limit,
            # mark the challenge as used so the next attempt sees "locked".
            row.attempts += 1
            if row.attempts >= row.max_attempts:
                row.used_at = now
            await self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid verification details.",
            )

        # Success: mark used, load user, commit.
        row.used_at = now
        user = await self.db.get(User, row.user_id)
        if not user:
            # This should not happen — FK from mfa_email_codes.user_id has
            # ON DELETE CASCADE, so a row referencing a deleted user can't
            # exist. Defensive check anyway.
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        await self.db.commit()
        await self.db.refresh(row)
        await self.db.refresh(user)
        return user
