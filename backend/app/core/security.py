import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_ph = PasswordHasher()


def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        _ph.verify(hashed, plain)
        return True
    except VerifyMismatchError:
        return False


def generate_url_token(num_bytes: int = 32) -> str:
    """Random URL-safe token (for email verification links, password resets)."""
    return secrets.token_urlsafe(num_bytes)


def hash_token(token: str) -> str:
    """Store hashes of tokens in DB so a DB leak doesn't expose live tokens."""
    return hashlib.sha256(token.encode()).hexdigest()

def generate_numeric_code() -> str:
    """Random N-digit numeric code (for MFA).

    Length controlled by settings.MFA_CODE_LENGTH (default 6).
    Uses secrets.randbelow (cryptographically secure), NOT random.randint.
    Zero-padded so a small number like 42 becomes '000042' for a 6-digit code.
    """
    # Local import keeps app.core.security free of circular-import risk:
    # config imports nothing from security, but importing config at module
    # load time would couple this module to settings unnecessarily.
    from app.core.config import settings
    upper = 10 ** settings.MFA_CODE_LENGTH
    code = secrets.randbelow(upper)
    return str(code).zfill(settings.MFA_CODE_LENGTH)


def verify_token_hash(raw_token: str, stored_hash: str) -> bool:
    """Constant-time check: does hash(raw_token) equal stored_hash?

    Used for verifying email-verification tokens, MFA codes, and MFA link
    tokens. hmac.compare_digest prevents timing attacks where an attacker
    learns hash-prefix bytes from response-time differences.
    """
    import hmac
    return hmac.compare_digest(hash_token(raw_token), stored_hash)
