"""HTML pages for applications (Jinja2 + Pico.css + HTMX)."""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlmodel import Session

from app.core.clock import to_local
from app.core.db import SessionDep
from app.modules.applications import service
from app.modules.applications.models import (
    SENIORITY_LABELS,
    STATUS_LABELS,
    WORK_MODE_LABELS,
    Application,
)
from app.modules.applications.schemas import (
    ApplicationCreate,
    ApplicationFilters,
    ApplicationUpdate,
    StatusChange,
)
from app.modules.catalog import service as catalog_service
from app.modules.companies import service as company_service

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)


def localtime(value: datetime) -> str:
    """Jinja filter: timestamp in the app's timezone, Brazilian format."""
    return to_local(value).strftime("%d/%m/%Y %H:%M")


templates.env.filters["localtime"] = localtime


def filter_url(query: dict[str, str], **changes: object) -> str:
    """List URL keeping the current filters and adding/replacing some of them."""
    params = {**query, **{key: str(value) for key, value in changes.items()}}
    return "/?" + urlencode(params) if params else "/"


templates.env.globals["filter_url"] = filter_url

router = APIRouter(include_in_schema=False)

# Pydantic error type -> message shown to the user (UI in pt-BR).
ERROR_MESSAGES = {
    "missing": "Campo obrigatório.",
    "string_too_short": "Campo obrigatório.",
    "string_too_long": "Texto muito longo.",
    "int_parsing": "Selecione uma opção.",
    "url_parsing": "URL inválida. Use um endereço começando com http:// ou https://.",
    "url_scheme": "URL inválida. Use um endereço começando com http:// ou https://.",
    "date_parsing": "Data inválida.",
    "date_from_datetime_parsing": "Data inválida.",
    "enum": "Opção inválida.",
}

OPTIONAL_TEXT_FIELDS = (
    "job_url",
    "location",
    "salary_info",
    "contact_name",
    "contact_email",
    "notes",
    "resume_version",
)


async def form_data(request: Request) -> dict[str, str]:
    """Submitted HTML form fields as plain strings."""
    form = await request.form()
    return {key: value for key, value in form.items() if isinstance(value, str)}


FormDep = Annotated[dict[str, str], Depends(form_data)]


def _lookups(session: Session) -> dict:
    """id -> name maps and labels so templates can show names instead of ids."""
    return {
        "companies": {c.id: c.name for c in company_service.list_companies(session)},
        "platforms": {p.id: p.name for p in catalog_service.list_platforms(session)},
        "areas": {a.id: a.name for a in catalog_service.list_areas(session)},
        "status_labels": STATUS_LABELS,
        "work_mode_labels": WORK_MODE_LABELS,
        "seniority_labels": SENIORITY_LABELS,
    }


def _validation_errors(exc: ValidationError) -> dict[str, str]:
    """Pydantic errors -> {field_name: message in pt-BR} (first error per field)."""
    errors: dict[str, str] = {}
    for error in exc.errors():
        field = str(error["loc"][0]) if error["loc"] else "form"
        errors.setdefault(field, ERROR_MESSAGES.get(error["type"], "Valor inválido."))
    return errors


def _form_values(application: Application, companies: dict[int, str]) -> dict[str, str]:
    """An existing application as the strings an HTML form expects."""
    values = {
        "job_title": application.job_title,
        "company_name": companies[application.company_id],
        "area_id": str(application.area_id),
        "platform_id": str(application.platform_id),
        "applied_at": application.applied_at.isoformat(),
        "work_mode": str(application.work_mode) if application.work_mode else "",
        "seniority": str(application.seniority) if application.seniority else "",
    }
    for field in OPTIONAL_TEXT_FIELDS:
        values[field] = getattr(application, field) or ""
    return values


def _detail_context(session: Session, application_id: int, status_error: str | None = None) -> dict:
    """Everything the detail page (and its status panel) needs."""
    return {
        "application": service.get_application(session, application_id),
        "events": service.list_status_events(session, application_id),
        "status_error": status_error,
        **_lookups(session),
    }


def _render_form(
    request: Request,
    session: Session,
    *,
    title: str,
    action: str,
    values: dict[str, str],
    errors: dict[str, str],
    status_code: int = 200,
    duplicate_id: int | None = None,
) -> HTMLResponse:
    context = {
        "form_title": title,
        "form_action": action,
        "values": values,
        "errors": errors,
        "duplicate_id": duplicate_id,
        **_lookups(session),
    }
    return templates.TemplateResponse(
        request, "applications/form.html", context, status_code=status_code
    )


def _submit(
    request: Request,
    session: Session,
    form: dict[str, str],
    *,
    title: str,
    action: str,
    save: Callable[[dict[str, str]], Application],
):
    """Validate + save; on error, re-render the form with messages (shared by create/edit)."""

    def again(errors: dict[str, str], status_code: int, duplicate_id: int | None = None):
        return _render_form(
            request,
            session,
            title=title,
            action=action,
            values=form,
            errors=errors,
            status_code=status_code,
            duplicate_id=duplicate_id,
        )

    try:
        application = save(form)
    except ValidationError as exc:
        return again(_validation_errors(exc), 422)
    except service.DuplicateJobUrlError as exc:
        return again({"job_url": "Você já se candidatou a esta vaga."}, 409, exc.existing_id)
    except service.InvalidReferenceError:
        return again({"form": "Área ou plataforma inválida."}, 422)
    return RedirectResponse(f"/applications/{application.id}", status_code=303)


@router.get("/", response_class=HTMLResponse)
def list_page(request: Request, session: SessionDep):
    query = {key: value for key, value in request.query_params.items() if value}
    try:
        filters = ApplicationFilters(**query)
        filter_error = None
    except ValidationError:
        filters = ApplicationFilters()
        filter_error = "Filtro inválido. Mostrando todas as candidaturas."
        query = {}
    context = {
        "applications": service.list_applications(session, filters),
        "query": query,
        "filter_error": filter_error,
        **_lookups(session),
    }
    return templates.TemplateResponse(request, "applications/list.html", context)


# Must be declared before "/applications/{application_id}".
@router.get("/applications/new", response_class=HTMLResponse)
def new_page(request: Request, session: SessionDep):
    return _render_form(
        request,
        session,
        title="Nova candidatura",
        action="/applications/new",
        values={},
        errors={},
    )


@router.post("/applications/new", response_class=HTMLResponse)
def create_submit(request: Request, session: SessionDep, form: FormDep):
    return _submit(
        request,
        session,
        form,
        title="Nova candidatura",
        action="/applications/new",
        save=lambda data: service.create_application(session, ApplicationCreate(**data)),
    )


@router.get("/applications/{application_id}", response_class=HTMLResponse)
def detail_page(request: Request, application_id: int, session: SessionDep):
    context = _detail_context(session, application_id)
    return templates.TemplateResponse(request, "applications/detail.html", context)


@router.post("/applications/{application_id}/status", response_class=HTMLResponse)
def status_submit(request: Request, application_id: int, session: SessionDep, form: FormDep):
    """Change status. HTMX gets only the status panel; plain forms get a redirect (PRG)."""
    error, status_code = None, 200
    try:
        data = StatusChange(**form)
        service.change_status(session, application_id, data.status, data.note)
    except ValidationError:
        error, status_code = "Selecione um status válido.", 422
    except service.InvalidStatusChangeError:
        error, status_code = "A candidatura já está com este status.", 409

    if request.headers.get("HX-Request") == "true":
        # HTMX only swaps 2xx responses by default, so errors are shown with 200.
        context = _detail_context(session, application_id, error)
        return templates.TemplateResponse(request, "applications/_status.html", context)

    if error:
        context = _detail_context(session, application_id, error)
        return templates.TemplateResponse(
            request, "applications/detail.html", context, status_code=status_code
        )
    return RedirectResponse(f"/applications/{application_id}", status_code=303)


@router.get("/applications/{application_id}/edit", response_class=HTMLResponse)
def edit_page(request: Request, application_id: int, session: SessionDep):
    application = service.get_application(session, application_id)
    lookups = _lookups(session)
    return _render_form(
        request,
        session,
        title="Editar candidatura",
        action=f"/applications/{application_id}/edit",
        values=_form_values(application, lookups["companies"]),
        errors={},
    )


@router.post("/applications/{application_id}/edit", response_class=HTMLResponse)
def edit_submit(request: Request, application_id: int, session: SessionDep, form: FormDep):
    service.get_application(session, application_id)  # 404 if it does not exist
    return _submit(
        request,
        session,
        form,
        title="Editar candidatura",
        action=f"/applications/{application_id}/edit",
        save=lambda data: service.update_application(
            session, application_id, ApplicationUpdate(**data)
        ),
    )


@router.post("/applications/{application_id}/delete")
def delete_submit(application_id: int, session: SessionDep):
    service.delete_application(session, application_id)
    return RedirectResponse("/", status_code=303)
