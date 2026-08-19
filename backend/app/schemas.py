"""
Pydantic schemas.

These control exactly what the API accepts and returns. Internal
database objects (e.g. AdminUser with its password hash) are never
returned directly - only these explicit response models are used.
"""
import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

ALLOWED_URL_SCHEMES = {"https"}
# Allow http only for local/dev image hosting convenience; enforced narrowly.
ALLOWED_URL_SCHEMES_DEV = {"https", "http"}

TECH_NAME_RE = re.compile(r"^[A-Za-z0-9 .+#/_-]{1,64}$")


def _validate_safe_url(value: str | None, *, allow_http: bool = False) -> str | None:
    if value is None or value == "":
        return None
    value = value.strip()
    allowed = ALLOWED_URL_SCHEMES_DEV if allow_http else ALLOWED_URL_SCHEMES
    match = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):", value)
    if not match:
        raise ValueError("URL must include an explicit scheme (e.g. https://).")
    scheme = match.group(1).lower()
    if scheme not in allowed:
        raise ValueError(
            f"URL scheme '{scheme}' is not allowed. Only {', '.join(sorted(allowed))} are permitted."
        )
    if len(value) > 2048:
        raise ValueError("URL is too long.")
    return value


class ProjectBase(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=200)]
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    image_url: Annotated[str | None, Field(default=None)]
    technologies: Annotated[list[str], Field(default_factory=list, max_length=20)]
    github_url: Annotated[str | None, Field(default=None)]
    live_demo_url: Annotated[str | None, Field(default=None)]
    featured: bool = False

    @field_validator("technologies")
    @classmethod
    def validate_technologies(cls, value: list[str]) -> list[str]:
        cleaned = []
        for item in value:
            item = item.strip()
            if not item:
                continue
            if not TECH_NAME_RE.match(item):
                raise ValueError(f"Invalid technology name: {item!r}")
            cleaned.append(item)
        return cleaned

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        # Images are commonly served from the local /assets path in dev,
        # so http is tolerated here; production deployments should serve
        # over https only.
        return _validate_safe_url(value, allow_http=True)

    @field_validator("github_url")
    @classmethod
    def validate_github_url(cls, value: str | None) -> str | None:
        url = _validate_safe_url(value, allow_http=False)
        if url and "github.com" not in url.lower():
            raise ValueError("github_url must point to a github.com URL.")
        return url

    @field_validator("live_demo_url")
    @classmethod
    def validate_live_demo_url(cls, value: str | None) -> str | None:
        return _validate_safe_url(value, allow_http=False)


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(ProjectBase):
    pass


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


# --- Auth schemas ---

class LoginRequest(BaseModel):
    username: Annotated[str, Field(min_length=1, max_length=64)]
    password: Annotated[str, Field(min_length=1, max_length=256)]


import uuid

class AdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: EmailStr