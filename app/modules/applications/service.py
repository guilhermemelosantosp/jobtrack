"""Application business logic (spec 4.3). Routers call these functions; never the DB."""

from datetime import date

from sqlmodel import Session, select

from app.core.clock import today
from app.modules.applications.models import Application, ApplicationStatus, StatusEvent
from app.modules.applications.schemas import (
    ApplicationCreate,
    ApplicationFilters,
    ApplicationUpdate,
)
from app.modules.catalog.models import Area, Platform
from app.modules.companies.service import get_or_create_company


class ApplicationError(Exception):
    """Base class for business-rule errors in this module."""


class ApplicationNotFoundError(ApplicationError):
    def __init__(self, application_id: int) -> None:
        super().__init__(f"Application {application_id} not found")
        self.application_id = application_id


class InvalidReferenceError(ApplicationError):
    """The chosen area or platform does not exist."""


class DuplicateJobUrlError(ApplicationError):
    def __init__(self, existing_id: int) -> None:
        super().__init__(f"An application with this job URL already exists (id={existing_id})")
        self.existing_id = existing_id


class InvalidStatusChangeError(ApplicationError):
    """The application already has the requested status."""


def _check_references(session: Session, data: ApplicationCreate) -> None:
    if session.get(Area, data.area_id) is None:
        raise InvalidReferenceError(f"Area {data.area_id} not found")
    if session.get(Platform, data.platform_id) is None:
        raise InvalidReferenceError(f"Platform {data.platform_id} not found")


def _check_duplicate_url(session: Session, job_url: str | None, exclude_id: int | None = None):
    if job_url is None:
        return
    existing = session.exec(select(Application).where(Application.job_url == job_url)).first()
    if existing is not None and existing.id != exclude_id:
        raise DuplicateJobUrlError(existing.id)


def _table_values(data: ApplicationCreate) -> dict:
    """Schema fields that map 1:1 to table columns."""
    values = data.model_dump(exclude={"company_name", "applied_at"})
    if values["job_url"] is not None:
        values["job_url"] = str(values["job_url"])
    return values


def create_application(session: Session, data: ApplicationCreate) -> Application:
    """Create an application and its first status event (null -> applied)."""
    _check_references(session, data)
    values = _table_values(data)
    _check_duplicate_url(session, values["job_url"])

    company = get_or_create_company(session, data.company_name)
    application = Application(
        **values,
        company_id=company.id,
        applied_at=data.applied_at or today(),
        status=ApplicationStatus.applied,
    )
    session.add(application)
    session.flush()

    session.add(
        StatusEvent(
            application_id=application.id,
            from_status=None,
            to_status=ApplicationStatus.applied,
        )
    )
    session.commit()
    session.refresh(application)
    return application


def get_application(session: Session, application_id: int) -> Application:
    application = session.get(Application, application_id)
    if application is None:
        raise ApplicationNotFoundError(application_id)
    return application


def _month_range(month: str) -> tuple[date, date]:
    """'2026-11' -> (2026-11-01, 2026-12-01): first day of the month and of the next one."""
    year, number = (int(part) for part in month.split("-"))
    start = date(year, number, 1)
    end = date(year + 1, 1, 1) if number == 12 else date(year, number + 1, 1)
    return start, end


def list_applications(
    session: Session, filters: ApplicationFilters | None = None
) -> list[Application]:
    """Most recent first, optionally filtered (all filters combined with AND)."""
    statement = select(Application)
    if filters is not None:
        if filters.status is not None:
            statement = statement.where(Application.status == filters.status)
        if filters.area_id is not None:
            statement = statement.where(Application.area_id == filters.area_id)
        if filters.platform_id is not None:
            statement = statement.where(Application.platform_id == filters.platform_id)
        if filters.company_id is not None:
            statement = statement.where(Application.company_id == filters.company_id)
        if filters.month is not None:
            start, end = _month_range(filters.month)
            statement = statement.where(
                Application.applied_at >= start, Application.applied_at < end
            )
        if filters.date_from is not None:
            statement = statement.where(Application.applied_at >= filters.date_from)
        if filters.date_to is not None:
            statement = statement.where(Application.applied_at <= filters.date_to)
    statement = statement.order_by(Application.applied_at.desc(), Application.id.desc())
    return list(session.exec(statement).all())


def update_application(
    session: Session, application_id: int, data: ApplicationUpdate
) -> Application:
    """Edit an application's details. Status changes have their own flow (Phase 2)."""
    application = get_application(session, application_id)
    _check_references(session, data)
    values = _table_values(data)
    _check_duplicate_url(session, values["job_url"], exclude_id=application_id)

    company = get_or_create_company(session, data.company_name)
    for field, value in values.items():
        setattr(application, field, value)
    application.company_id = company.id
    if data.applied_at is not None:
        application.applied_at = data.applied_at

    session.add(application)
    session.commit()
    session.refresh(application)
    return application


def delete_application(session: Session, application_id: int) -> None:
    """Delete an application; its status events go with it (ON DELETE CASCADE)."""
    application = get_application(session, application_id)
    session.delete(application)
    session.commit()


def list_status_events(session: Session, application_id: int) -> list[StatusEvent]:
    statement = (
        select(StatusEvent)
        .where(StatusEvent.application_id == application_id)
        .order_by(StatusEvent.changed_at, StatusEvent.id)
    )
    return list(session.exec(statement).all())


def change_status(
    session: Session,
    application_id: int,
    new_status: ApplicationStatus,
    note: str | None = None,
) -> Application:
    """Move an application to a new status and record the change in its history."""
    application = get_application(session, application_id)
    if application.status == new_status:
        raise InvalidStatusChangeError(
            f"Application {application_id} already has status '{new_status}'"
        )

    session.add(
        StatusEvent(
            application_id=application.id,
            from_status=application.status,
            to_status=new_status,
            note=note,
        )
    )
    application.status = new_status
    session.add(application)
    session.commit()
    session.refresh(application)
    return application
