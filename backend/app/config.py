"""
Centralized configuration.

All secrets and environment-dependent values are read from environment
variables (see .env.example). Nothing here is hardcoded.
"""
import os
from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _get_list(name: str, default: str = "") -> list[str]:
    val = os.getenv(name, default)
    return [item.strip() for item in val.split(",") if item.strip()]


class Settings:
    # --- Environment ---
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = _get_bool("DEBUG", ENVIRONMENT != "production")

    # --- Database ---
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://portfolio_app:changeme@localhost:5432/portfolio",
    )

    # --- Auth / JWT ---
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    COOKIE_NAME: str = os.getenv("COOKIE_NAME", "portfolio_session")
    CSRF_COOKIE_NAME: str = os.getenv("CSRF_COOKIE_NAME", "portfolio_csrf")

    # --- CORS ---
    ALLOWED_ORIGINS: list[str] = _get_list(
        "ALLOWED_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500"
    )

    # --- Rate limiting (login endpoint) ---
    LOGIN_RATE_LIMIT_ATTEMPTS: int = int(os.getenv("LOGIN_RATE_LIMIT_ATTEMPTS", "5"))
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "300"))

    # --- Docs exposure ---
    ENABLE_DOCS: bool = _get_bool("ENABLE_DOCS", ENVIRONMENT != "production")

    def validate(self) -> None:
        """Fail fast on missing/insecure critical settings."""
        if not self.SECRET_KEY or len(self.SECRET_KEY) < 32:
            raise RuntimeError(
                "SECRET_KEY is missing or too short. Set a strong random SECRET_KEY "
                "(at least 32 characters) in your .env file. "
                "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
            )
        if self.ENVIRONMENT == "production" and self.DEBUG:
            raise RuntimeError("DEBUG must be disabled in production.")
        if self.ENVIRONMENT == "production" and not self.ALLOWED_ORIGINS:
            raise RuntimeError("ALLOWED_ORIGINS must be set in production.")


settings = Settings()
