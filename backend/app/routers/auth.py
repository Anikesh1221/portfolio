"""
Authentication endpoints.

POST /api/auth/login   - verify credentials, issue the session cookie,
                          and return a CSRF token in the JSON body
POST /api/auth/logout  - clear the session cookie (requires an active
                          session + matching CSRF token)
GET  /api/auth/me      - return the current admin's identity and a
                          fresh CSRF token (used to restore the token
                          in the frontend after a page reload)
"""
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_admin, require_admin_with_csrf
from app.models import AdminUser, AuditEvent, AuditLog
from app.rate_limit import clear_attempts, is_rate_limited, record_attempt
from app.schemas import LoginRequest
from app.security import create_access_token, decode_access_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    # Behind a reverse proxy, ensure X-Forwarded-For is set by a trusted
    # proxy only; direct client IP is used here as the safe default.
    return request.client.host if request.client else "unknown"


@router.post("/login", status_code=status.HTTP_200_OK)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = _client_ip(request)

    if is_rate_limited(ip, payload.username):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
        )

    admin = db.scalar(select(AdminUser).where(AdminUser.username == payload.username))

    # Always record the attempt and use a generic error message so the
    # response does not reveal whether the username exists.
    if admin is None or not admin.is_active or not verify_password(payload.password, admin.password_hash):
        record_attempt(ip, payload.username)
        if admin is not None:
            db.add(AuditLog(event=AuditEvent.LOGIN_FAILED, admin_user_id=admin.id, detail=f"ip={ip}"))
            db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    clear_attempts(ip, payload.username)

    token, expires_at, csrf_token = create_access_token(subject=str(admin.id))

    is_prod = settings.ENVIRONMENT == "production"
    max_age = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    # In production the frontend and backend live on different domains
    # (e.g. netlify.app vs onrender.com), which makes this a cross-site
    # request from the cookie's perspective. SameSite=Lax would silently
    # drop the cookie on fetch()/XHR calls in that case, so we use
    # SameSite=None in production (this requires Secure=True, which we
    # already set - browsers reject SameSite=None without it). Locally,
    # frontend and backend share the same site (127.0.0.1), so Lax is
    # kept for local development.
    cookie_samesite = "none" if is_prod else "lax"

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        max_age=max_age,
        expires=max_age,
        httponly=True,
        secure=is_prod,
        samesite=cookie_samesite,
        path="/",
    )

    db.add(AuditLog(event=AuditEvent.LOGIN, admin_user_id=admin.id, detail=f"ip={ip}"))
    db.commit()

    # The CSRF token is handed back only in the response body (never as a
    # separate cookie) - see security.py for why. The frontend must store
    # it in memory and echo it in the X-CSRF-Token header on every
    # mutating request.
    return {"message": "Login successful", "csrf_token": csrf_token}


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    response: Response,
    db: Session = Depends(get_db),
    admin: AdminUser = Depends(require_admin_with_csrf),
):
    response.delete_cookie(settings.COOKIE_NAME, path="/")

    db.add(AuditLog(event=AuditEvent.LOGOUT, admin_user_id=admin.id))
    db.commit()

    return {"message": "Logged out"}


@router.get("/me")
def me(request: Request, admin: AdminUser = Depends(get_current_admin)):
    # get_current_admin already validated the cookie, so decoding it again
    # here is safe and lets us hand the frontend a fresh CSRF token to
    # restore into memory after a page reload (the in-memory copy from
    # login is lost on refresh).
    token = request.cookies.get(settings.COOKIE_NAME)
    payload = decode_access_token(token)

    return {
        "id": str(admin.id),
        "username": admin.username,
        "email": admin.email,
        "csrf_token": payload.get("csrf"),
    }