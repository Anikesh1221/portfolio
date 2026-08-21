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
    The CSRF token is generated once per session and embedded as a signed
    claim inside the session JWT itself (not a separate cookie). It is
    handed to the frontend only in JSON response bodies (login, /me) -
    never as a browser-readable cookie. This matters because the frontend
    and backend can live on different domains in production (e.g. a
    Netlify frontend calling a Render backend); JavaScript can only read
    cookies belonging to its own origin, so a separate CSRF cookie set by
    the backend would be invisible to the frontend's JS in that setup.
    Delivering the token via the response body sidesteps that entirely,
    while still requiring the frontend to prove it received a genuine
    response (which a cross-site attacker cannot do, since CORS blocks
    them from reading it).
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


def create_access_token(subject: str) -> tuple[str, datetime, str]:
    """
    Create a signed JWT for the given admin user id (subject).
    Returns (token, expires_at, csrf_token) - the csrf_token is embedded
    inside the JWT's "csrf" claim and also returned separately so the
    caller can hand it to the frontend in a JSON response body.
    """
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    csrf_token = secrets.token_urlsafe(32)
    payload = {
        "sub": subject,
        "iat": datetime.now(timezone.utc),
        "exp": expires_at,
        "type": "access",
        "csrf": csrf_token,
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expires_at, csrf_token


def decode_access_token(token: str) -> dict:
    """Raises jwt.PyJWTError on invalid/expired tokens."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])