"""LoginService — phase 1 of the two-step login handshake.

Verifies credentials and account state, then orchestrates MfaService to
create a challenge. Does not mint JWTs (that happens in phase 2, in the
/login/verify-mfa endpoint).

The atomic-with-email pattern is honored: the MFA row is committed only
if the email send succeeds. The actual mechanics are inside MfaService;
LoginService just passes the callback through.
"""

from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest
from app.services.mfa_service import MfaService, SendMfaEmail


# Pre-computed dummy hash used during the "no such user" branch.
# Argon2 verify is ~100ms; calling it against this dummy in the no-user
# case prevents a timing oracle that would otherwise let an attacker tell
# valid emails from invalid by response speed alone.
#
# Computed once at import time. The value is irrelevant — what matters is
# that it's a valid Argon2 hash that no real password will match.
_DUMMY_HASH = hash_password("this-string-is-never-the-real-password")


class LoginService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def authenticate(
        self,
        data: LoginRequest,
        send_mfa_email: SendMfaEmail,
        *,
        ip_address: Optional[str] = None,
    ) -> str:
        """Verify credentials + account state and issue an MFA challenge.

        Returns the challenge_id that the client must submit to
        /login/verify-mfa along with the code or link token from the email.

        Raises HTTPException 401 for any credential or account-state failure.
        """
        # Look up user. Don't short-circuit on missing user — we still
        # want to spend ~100ms on a dummy Argon2 verify to prevent timing
        # enumeration.
        user = await self.db.scalar(
            select(User).where(User.email == data.email)
        )

        if user is None:
            # Spend the time verifying against a dummy hash so the
            # response timing matches the wrong-password path.
            verify_password(data.password, _DUMMY_HASH)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        # User exists. Verify password (Argon2, ~100ms).
        if not verify_password(data.password, user.password_hash):
            # Bump the failed counter, persist, respond with generic error.
            user.failed_login_count += 1
            await self.db.commit()
            # TODO(phase-3.5): when failed_login_count crosses a threshold,
            # set is_locked=True and locked_until=now+LOCKOUT_MINUTES.
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        # Credentials are valid. Now check account state — these errors
        # are user-facing because the user has already proven account
        # ownership.

        if not user.email_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email not verified. Check your inbox for the verification link.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is inactive. Contact support.",
            )

        if user.is_locked:
            # TODO(phase-3.5): if locked_until is set and in the past,
            # auto-unlock here. For now, locked stays locked until manual
            # admin action.
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account is locked. Contact support.",
            )

        # All checks passed. Reset the failed counter on successful auth.
        # (User still has to clear MFA to actually log in, but the
        # credential half is done.)
        if user.failed_login_count > 0:
            user.failed_login_count = 0
            # Note: this commits inside MfaService.create_challenge anyway,
            # but we don't want to rely on that ordering. Flush so the
            # value is staged but not yet committed — MfaService's commit
            # will pick it up.
            await self.db.flush()

        # Hand off to MfaService for challenge creation.
        # If create_challenge raises (e.g., email send fails), get_db()
        # rolls back, including the failed_login_count reset above.
        mfa = MfaService(self.db)
        challenge_id = await mfa.create_challenge(
            user,
            send_mfa_email,
            purpose="login",
            ip_address=ip_address,
        )

        return challenge_id
