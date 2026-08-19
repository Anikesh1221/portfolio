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
    Double-submit-cookie CSRF check for state-changing requests.
    The CSRF cookie is readable by JS (not HttpOnly) so the frontend can
    copy it into the X-CSRF-Token header; a cross-site attacker cannot
    read it due to the browser's same-origin policy, so a forged request
    will be missing or mismatched here.
    """
    cookie_token = request.cookies.get(settings.CSRF_COOKIE_NAME)
    if not cookie_token or not x_csrf_token or cookie_token != x_csrf_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")


def require_admin_with_csrf(
    admin: AdminUser = Depends(get_current_admin),
    _: None = Depends(verify_csrf),
) -> AdminUser:
    """Combined dependency for admin-only, state-changing endpoints."""
    return admin
