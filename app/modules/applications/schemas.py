"""Input validation for applications (pydantic models, not database tables)."""

from datetime import date, datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, HttpUrl, StringConstraints

from app.modules.applications.models import ApplicationStatus, Seniority, WorkMode


def empty_to_none(value: Any) -> Any:
    """HTML forms send "" for blank fields; treat that as "not provided"."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


def optional_text(max_length: int) -> Any:
    """Optional text: blank becomes None; the length limit applies only to real text."""
    return Annotated[
        Annotated[str, StringConstraints(max_length=max_length)] | None,
        BeforeValidator(empty_to_none),
    ]


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    job_title: str = Field(min_length=1, max_length=200)
    company_name: str = Field(min_length=1, max_length=120)
    area_id: int
    platform_id: int
    job_url: Annotated[HttpUrl | None, BeforeValidator(empty_to_none)] = None
    applied_at: Annotated[date | None, BeforeValidator(empty_to_none)] = None
    location: optional_text(120) = None
    work_mode: Annotated[WorkMode | None, BeforeValidator(empty_to_none)] = None
    seniority: Annotated[Seniority | None, BeforeValidator(empty_to_none)] = None
    salary_info: optional_text(120) = None
    contact_name: optional_text(120) = None
    contact_email: optional_text(254) = None
    notes: optional_text(10_000) = None
    resume_version: optional_text(50) = None


class ApplicationUpdate(ApplicationCreate):
    """Same fields as creation; status changes have their own flow (Phase 2)."""


class ApplicationRead(BaseModel):
    """What the API returns for an application."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_title: str
    company_id: int
    area_id: int
    platform_id: int
    job_url: str | None
    applied_at: date
    status: ApplicationStatus
    location: str | None
    work_mode: WorkMode | None
    seniority: Seniority | None
    salary_info: str | None
    contact_name: str | None
    contact_email: str | None
    notes: str | None
    resume_version: str | None
    created_at: datetime
    updated_at: datetime


class StatusEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    from_status: ApplicationStatus | None
    to_status: ApplicationStatus
    changed_at: datetime
    note: str | None


class StatusChange(BaseModel):
    """Input for a status change (API and HTML form)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    status: ApplicationStatus
    note: optional_text(1000) = None


class ApplicationFilters(BaseModel):
    """Optional filters for the application list, combined with AND."""

    model_config = ConfigDict(str_strip_whitespace=True)

    status: Annotated[ApplicationStatus | None, BeforeValidator(empty_to_none)] = None
    area_id: Annotated[int | None, BeforeValidator(empty_to_none)] = None
    platform_id: Annotated[int | None, BeforeValidator(empty_to_none)] = None
    company_id: Annotated[int | None, BeforeValidator(empty_to_none)] = None
    month: Annotated[
        Annotated[str, StringConstraints(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] | None,
        BeforeValidator(empty_to_none),
    ] = None
    date_from: Annotated[date | None, BeforeValidator(empty_to_none)] = None
    date_to: Annotated[date | None, BeforeValidator(empty_to_none)] = None
