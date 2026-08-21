"""
FastAPI dependencies for authentication and CSRF enforcement.

These are the server-side gatekeepers referenced throughout the app:
no route relies on the frontend hiding a button or checking a role in
JavaScript. Every mutating request re-verifies the session cookie and
the CSRF header independently on the server.
"""
import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import AdminUser
from app.security import decode_access_token


def get_current_admin(
    request: Request,
    db: Session = Depends(get_db),
) -> AdminUser:
    """
    Resolve and validate the current admin user from the HttpOnly session
    cookie. Raises 401 if missing/invalid/expired, or if the account has
    been deactivated since the token was issued.
    """
    token = request.cookies.get(settings.COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")

    admin_id = payload.get("sub")
    if not admin_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")

    admin = db.get(AdminUser, admin_id)
    if admin is None or not admin.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    return admin


def verify_csrf(
    request: Request,
    x_csrf_token: str | None = Header(default=None),
) -> None:
    """
    CSRF check for state-changing requests. The CSRF token is embedded as
    a signed claim inside the session JWT (see security.create_access_token)
    rather than a separate cookie, so it works even when the frontend and
    backend are on different domains (a separate cookie set by the backend
    would not be readable by the frontend's JavaScript in that case). The
    frontend receives the token in the login/`/me` JSON response bodies and
    must echo it back in the X-CSRF-Token header on every mutating request.
    A cross-site attacker cannot read that response body (blocked by CORS),
    so they cannot reproduce a matching header even though the browser
    would still auto-attach the session cookie to a forged request.
    """
    token = request.cookies.get(settings.COOKIE_NAME)
    if not token or not x_csrf_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")

    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")

    csrf_claim = payload.get("csrf")
    if not csrf_claim or csrf_claim != x_csrf_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")


def require_admin_with_csrf(
    admin: AdminUser = Depends(get_current_admin),
    _: None = Depends(verify_csrf),
) -> AdminUser:
    """Combined dependency for admin-only, state-changing endpoints."""
    return admin