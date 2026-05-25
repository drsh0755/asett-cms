"""JWT access, refresh, and guest token helpers.

Three token types, each with its own signing secret:
  - access:  short-lived (15 min),  signed with settings.JWT_SECRET
  - refresh: long-lived (7 days),   signed with settings.JWT_REFRESH_SECRET
  - guest:   short-lived (30 min),  signed with settings.JWT_GUEST_SECRET

Separate secrets limit blast radius: if one secret leaks, the other token
types are unaffected. Callers specify which type they expect; we pick the
right secret and check the `type` claim.

Guest tokens identify a guest_verifications row (not a user). Claims:
  - sub: verification_id as string (JWT convention for the principal id)
  - email: the verified email address (denormalized for endpoint logging)
  - type: "guest"
  - iat, exp: standard

Access/refresh tokens identify a user. Claims:
  - sub: user_id as string
  - email: the user's email
  - type: "access" or "refresh"
  - iat, exp: standard
"""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.core.config import settings


# ---------------------------------------------------------------------------
# Exception hierarchy
# ---------------------------------------------------------------------------

class TokenError(Exception):
    """Base for all token-related errors raised by this module."""


class TokenExpiredError(TokenError):
    """The token's `exp` claim is in the past."""


class InvalidTokenError(TokenError):
    """The token is malformed, has a bad signature, or is otherwise unusable."""


class InvalidTokenTypeError(TokenError):
    """The token decoded fine but was the wrong type (access vs refresh vs guest)."""


# ---------------------------------------------------------------------------
# Secret lookup
# ---------------------------------------------------------------------------

def _secret_for(token_type: str) -> str:
    """Return the signing secret for a given token type."""
    if token_type == "access":
        return settings.JWT_SECRET
    if token_type == "refresh":
        return settings.JWT_REFRESH_SECRET
    if token_type == "guest":
        return settings.JWT_GUEST_SECRET
    raise ValueError(f"Unknown token type: {token_type!r}")


# ---------------------------------------------------------------------------
# Mint
# ---------------------------------------------------------------------------

def _create_token(
    *,
    sub: str,
    email: str,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    """Internal helper. sub is the principal id (user_id or verification_id)
    as a string."""
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": sub,
        "email": email,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    return jwt.encode(
        payload,
        _secret_for(token_type),
        algorithm=settings.JWT_ALGORITHM,
    )


def create_access_token(*, user_id: int, email: str) -> str:
    """Mint a short-lived access token for authenticated requests."""
    return _create_token(
        sub=str(user_id),
        email=email,
        token_type="access",
        expires_delta=timedelta(minutes=settings.JWT_ACCESS_EXPIRES_MINUTES),
    )


def create_refresh_token(*, user_id: int, email: str) -> str:
    """Mint a long-lived refresh token used to renew access tokens."""
    return _create_token(
        sub=str(user_id),
        email=email,
        token_type="refresh",
        expires_delta=timedelta(days=settings.JWT_REFRESH_EXPIRES_DAYS),
    )


def create_guest_token(*, verification_id: int, email: str) -> str:
    """Mint a guest session token. Used after successful guest verification
    to authenticate subsequent guest-only endpoints (attachment upload,
    complaint submit)."""
    return _create_token(
        sub=str(verification_id),
        email=email,
        token_type="guest",
        expires_delta=timedelta(minutes=settings.JWT_GUEST_EXPIRES_MINUTES),
    )


# ---------------------------------------------------------------------------
# Decode
# ---------------------------------------------------------------------------

def decode_token(token: str, *, expected_type: str) -> dict[str, Any]:
    """Decode and validate a JWT.

    Args:
        token: The raw JWT string from the Authorization header.
        expected_type: One of "access", "refresh", "guest". Picks the right
                       secret and enforces the `type` claim matches.

    Returns:
        The decoded payload dict.

    Raises:
        TokenExpiredError:     if `exp` is in the past.
        InvalidTokenError:     if signature is bad, format is malformed, etc.
        InvalidTokenTypeError: if `type` claim doesn't match expected_type.
    """
    try:
        payload = jwt.decode(
            token,
            _secret_for(expected_type),
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenExpiredError("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise InvalidTokenError(f"Invalid token: {exc}") from exc

    actual_type = payload.get("type")
    if actual_type != expected_type:
        raise InvalidTokenTypeError(
            f"Expected token type '{expected_type}', got '{actual_type}'."
        )

    return payload