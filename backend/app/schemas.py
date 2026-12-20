from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator


def validate_optional_url(value: str | None) -> str | None:
    """Validate web URLs while allowing local placeholder values."""
    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    parsed = urlparse(value)

    if parsed.scheme in {"http", "https"}:
        if not parsed.netloc:
            raise ValueError("URL must include a valid host.")
    elif parsed.scheme:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    return value


class ServiceCreate(BaseModel):
    """Request schema for creating a service."""

    name: str = Field(min_length=1, max_length=150)
    owner: str = Field(min_length=1, max_length=120)
    repository_url: str | None = Field(default=None, max_length=500)
    technology_stack: str = Field(min_length=1, max_length=200)
    status: str = Field(default="active", min_length=1, max_length=30)
    documentation_url: str | None = Field(default=None, max_length=500)

    @field_validator("name", "owner", "technology_stack", "status")
    @classmethod
    def strip_required_strings(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty.")

        return value

    @field_validator("repository_url", "documentation_url")
    @classmethod
    def validate_urls(cls, value: str | None) -> str | None:
        return validate_optional_url(value)


class ServiceUpdate(ServiceCreate):
    """Request schema for replacing an existing service's details."""


class ServiceRead(BaseModel):
    """Response schema for a service."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    owner: str
    repository_url: str | None
    technology_stack: str
    status: str
    documentation_url: str | None
    created_at: datetime