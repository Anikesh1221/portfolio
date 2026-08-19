"""
Security primitives: password hashing and JWT session tokens.

Password hashing:
    Argon2id via the `argon2-cffi` library (the current recommended
    algorithm for password storage - memory-hard, side-channel resistant).

Session tokens:
    Short-lived JWTs signed with SECRET_KEY (HS256), delivered to the
    browser exclusively as an HttpOnly, Secure, SameSite cookie - never
    accessible to JavaScript and never stored in localStorage.

CSRF:
    Because authentication is cookie-based, state-changing endpoints are
    protected with the double-submit-cookie pattern: a random CSRF token
    is set in a *readable* (non-HttpOnly) cookie, and the frontend must
    echo it back in an `X-CSRF-Token` header. An attacker forging a
    cross-site request can rely on the browser auto-sending the auth
    cookie, but cannot read the CSRF cookie to reproduce the header.
"""
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHash

from app.config import settings

_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    return _hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHash):
        return False


def create_access_token(subject: str) -> tuple[str, datetime]:
    """Create a signed JWT for the given admin user id (subject)."""
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": subject,
        "iat": datetime.now(timezone.utc),
        "exp": expires_at,
        "type": "access",
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expires_at


def decode_access_token(token: str) -> dict:
    """Raises jwt.PyJWTError on invalid/expired tokens."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)
