"""
FastAPI dependencies for authentication and authorization.

- get_db: async SQLAlchemy session.
- get_current_user: parses Authorization: Bearer, decodes access JWT, loads
  the User, enforces account state.
- require_reviewer: depends on get_current_user, asserts 'reviewer' role.
- get_current_guest: parses Authorization: Bearer, decodes guest JWT, loads
  the GuestVerification row, enforces is_verified=True and session not expired.

Auth failure modes all surface as 401 with a generic detail. Role failures
surface as 403. We deliberately do NOT distinguish "token expired" from
"token invalid" in the response — same opaque 401 — to avoid leaking state
to attackers. Server logs carry the specific reason.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import AsyncGenerator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.jwt_tokens import (
    InvalidTokenError,
    InvalidTokenTypeError,
    TokenExpiredError,
    decode_token,
)
from app.db.session import AsyncSessionLocal
from app.models.guest_verification import GuestVerification
from app.models.role import Role  # noqa: F401  (ensures mapper is registered)
from app.models.user import User

logger = logging.getLogger(__name__)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async DB session, ensuring close on request completion."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def _parse_bearer(authorization: str | None) -> str:
    """Extract the token from an Authorization: Bearer header, or raise 401."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not authorization:
        logger.warning("auth: missing Authorization header")
        raise credentials_exception
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        logger.warning("auth: malformed Authorization header (scheme=%r)", scheme)
        raise credentials_exception
    return token


def _utc_now_naive() -> datetime:
    """Current UTC time as naive datetime, matching TIMESTAMP column semantics."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Registered-user auth
# ---------------------------------------------------------------------------

async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolve the current user from the Authorization: Bearer <token> header."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = _parse_bearer(authorization)

    try:
        payload = decode_token(token, expected_type="access")
    except TokenExpiredError:
        logger.warning("auth: access token expired")
        raise credentials_exception
    except InvalidTokenTypeError as exc:
        logger.warning("auth: wrong token type: %s", exc)
        raise credentials_exception
    except InvalidTokenError as exc:
        logger.warning("auth: access token invalid: %s", exc)
        raise credentials_exception

    sub = payload.get("sub")
    if not sub:
        logger.warning("auth: access token missing sub claim")
        raise credentials_exception

    try:
        user_id_int = int(sub)
    except (TypeError, ValueError):
        logger.warning("auth: access token sub not coercible to int: %r", sub)
        raise credentials_exception

    stmt = (
        select(User)
        .where(User.user_id == user_id_int)
        .where(User.deleted_at.is_(None))
        .options(selectinload(User.roles))
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        logger.warning("auth: user_id=%s from token not found or deleted", user_id_int)
        raise credentials_exception
    if not user.is_active:
        logger.warning("auth: user_id=%s is inactive", user_id_int)
        raise credentials_exception
    if user.is_locked:
        logger.warning("auth: user_id=%s has is_locked=True", user_id_int)
        raise credentials_exception
    if user.locked_until is not None:
        if user.locked_until > _utc_now_naive():
            logger.warning(
                "auth: user_id=%s is locked until %s (UTC)",
                user_id_int,
                user.locked_until.isoformat(),
            )
            raise credentials_exception

    return user


async def require_reviewer(
    current_user: User = Depends(get_current_user),
) -> User:
    """The current user must have the 'reviewer' role."""
    role_codes = {role.code for role in current_user.roles}
    if "reviewer" not in role_codes:
        logger.warning(
            "authz: user_id=%s lacks reviewer role (has=%s)",
            current_user.user_id,
            sorted(role_codes),
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewer role required",
        )
    return current_user


# ---------------------------------------------------------------------------
# Guest auth
# ---------------------------------------------------------------------------

async def get_current_guest(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> GuestVerification:
    """Resolve the current guest verification from a guest JWT.

    Validates:
      - Token signature with JWT_GUEST_SECRET
      - Token type is "guest"
      - Token not expired (JWT exp claim)
      - GuestVerification row exists
      - Row.is_verified is True (means the code was entered correctly)
      - Row.session_expires_at is in the future (server-side enforcement
        on top of JWT exp, so we can revoke by clearing the column later
        if needed)

    Returns the GuestVerification row on success.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate guest session",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = _parse_bearer(authorization)

    try:
        payload = decode_token(token, expected_type="guest")
    except TokenExpiredError:
        logger.warning("guest auth: token expired")
        raise credentials_exception
    except InvalidTokenTypeError as exc:
        logger.warning("guest auth: wrong token type: %s", exc)
        raise credentials_exception
    except InvalidTokenError as exc:
        logger.warning("guest auth: token invalid: %s", exc)
        raise credentials_exception

    sub = payload.get("sub")
    if not sub:
        logger.warning("guest auth: token missing sub claim")
        raise credentials_exception

    try:
        verification_id = int(sub)
    except (TypeError, ValueError):
        logger.warning("guest auth: sub not coercible to int: %r", sub)
        raise credentials_exception

    stmt = select(GuestVerification).where(
        GuestVerification.verification_id == verification_id
    )
    result = await db.execute(stmt)
    verification = result.scalar_one_or_none()

    if verification is None:
        logger.warning("guest auth: verification_id=%s not found", verification_id)
        raise credentials_exception
    if not verification.is_verified:
        logger.warning(
            "guest auth: verification_id=%s is not verified",
            verification_id,
        )
        raise credentials_exception
    if (
        verification.session_expires_at is None
        or verification.session_expires_at <= _utc_now_naive()
    ):
        logger.warning(
            "guest auth: verification_id=%s session expired",
            verification_id,
        )
        raise credentials_exception

    return verification