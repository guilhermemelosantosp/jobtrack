"""Job applications and their status history."""

from datetime import UTC, date, datetime
from enum import StrEnum

import sqlalchemy as sa
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


class ApplicationStatus(StrEnum):
    applied = "applied"
    in_review = "in_review"
    test = "test"
    interview = "interview"
    offer = "offer"
    hired = "hired"
    rejected = "rejected"
    withdrawn = "withdrawn"
    no_response = "no_response"


STATUS_LABELS: dict[ApplicationStatus, str] = {
    ApplicationStatus.applied: "Inscrito",
    ApplicationStatus.in_review: "Em análise",
    ApplicationStatus.test: "Teste/Prova",
    ApplicationStatus.interview: "Entrevista",
    ApplicationStatus.offer: "Proposta",
    ApplicationStatus.hired: "Contratado",
    ApplicationStatus.rejected: "Reprovado",
    ApplicationStatus.withdrawn: "Desisti",
    ApplicationStatus.no_response: "Sem retorno",
}


class WorkMode(StrEnum):
    onsite = "onsite"
    hybrid = "hybrid"
    remote = "remote"


class Seniority(StrEnum):
    intern = "intern"
    junior = "junior"
    mid = "mid"
    senior = "senior"


WORK_MODE_LABELS: dict[WorkMode, str] = {
    WorkMode.onsite: "Presencial",
    WorkMode.hybrid: "Híbrido",
    WorkMode.remote: "Remoto",
}

SENIORITY_LABELS: dict[Seniority, str] = {
    Seniority.intern: "Estágio",
    Seniority.junior: "Júnior",
    Seniority.mid: "Pleno",
    Seniority.senior: "Sênior",
}


def enum_column(enum_cls: type[StrEnum]) -> sa.Enum:
    """Store enums as plain VARCHAR (no native PostgreSQL ENUM type)."""
    return sa.Enum(enum_cls, native_enum=False, length=20)


class Application(SQLModel, table=True):
    __tablename__ = "applications"

    id: int | None = Field(default=None, primary_key=True)
    job_title: str = Field(max_length=200)
    company_id: int = Field(foreign_key="companies.id", index=True)
    area_id: int = Field(foreign_key="areas.id", index=True)
    platform_id: int = Field(foreign_key="platforms.id", index=True)
    job_url: str | None = Field(default=None, max_length=2048, unique=True)
    applied_at: date = Field(index=True)
    status: ApplicationStatus = Field(
        default=ApplicationStatus.applied,
        sa_type=enum_column(ApplicationStatus),
        index=True,
    )
    location: str | None = Field(default=None, max_length=120)
    work_mode: WorkMode | None = Field(default=None, sa_type=enum_column(WorkMode))
    seniority: Seniority | None = Field(default=None, sa_type=enum_column(Seniority))
    salary_info: str | None = Field(default=None, max_length=120)
    contact_name: str | None = Field(default=None, max_length=120)
    contact_email: str | None = Field(default=None, max_length=254)
    notes: str | None = Field(default=None, sa_type=sa.Text)
    resume_version: str | None = Field(default=None, max_length=50)
    created_at: datetime = Field(default_factory=utcnow, sa_type=sa.DateTime(timezone=True))
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=sa.DateTime(timezone=True),
        sa_column_kwargs={"onupdate": utcnow},
    )


class StatusEvent(SQLModel, table=True):
    __tablename__ = "status_events"

    id: int | None = Field(default=None, primary_key=True)
    application_id: int = Field(foreign_key="applications.id", ondelete="CASCADE", index=True)
    from_status: ApplicationStatus | None = Field(
        default=None, sa_type=enum_column(ApplicationStatus)
    )
    to_status: ApplicationStatus = Field(sa_type=enum_column(ApplicationStatus))
    changed_at: datetime = Field(default_factory=utcnow, sa_type=sa.DateTime(timezone=True))
    note: str | None = Field(default=None, sa_type=sa.Text)
