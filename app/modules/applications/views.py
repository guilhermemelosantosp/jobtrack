"""HTML pages for applications (Jinja2 + Pico.css)."""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlmodel import Session

from app.core.db import SessionDep
from app.modules.applications import service
from app.modules.applications.models import SENIORITY_LABELS, STATUS_LABELS, WORK_MODE_LABELS
from app.modules.applications.schemas import ApplicationCreate
from app.modules.catalog import service as catalog_service
from app.modules.companies import service as company_service

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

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


def _render_form(
    request: Request,
    session: Session,
    *,
    values: dict[str, str],
    errors: dict[str, str],
    status_code: int = 200,
    duplicate_id: int | None = None,
) -> HTMLResponse:
    context = {
        "values": values,
        "errors": errors,
        "duplicate_id": duplicate_id,
        **_lookups(session),
    }
    return templates.TemplateResponse(
        request, "applications/form.html", context, status_code=status_code
    )


@router.get("/", response_class=HTMLResponse)
def list_page(request: Request, session: SessionDep):
    context = {"applications": service.list_applications(session), **_lookups(session)}
    return templates.TemplateResponse(request, "applications/list.html", context)


# Must be declared before "/applications/{application_id}" (see explanation).
@router.get("/applications/new", response_class=HTMLResponse)
def new_page(request: Request, session: SessionDep):
    return _render_form(request, session, values={}, errors={})


@router.post("/applications/new", response_class=HTMLResponse)
def create_submit(request: Request, session: SessionDep, form: FormDep):
    try:
        application = service.create_application(session, ApplicationCreate(**form))
    except ValidationError as exc:
        return _render_form(
            request, session, values=form, errors=_validation_errors(exc), status_code=422
        )
    except service.DuplicateJobUrlError as exc:
        return _render_form(
            request,
            session,
            values=form,
            errors={"job_url": "Você já se candidatou a esta vaga."},
            status_code=409,
            duplicate_id=exc.existing_id,
        )
    except service.InvalidReferenceError:
        return _render_form(
            request,
            session,
            values=form,
            errors={"form": "Área ou plataforma inválida."},
            status_code=422,
        )
    return RedirectResponse(f"/applications/{application.id}", status_code=303)


@router.get("/applications/{application_id}", response_class=HTMLResponse)
def detail_page(request: Request, application_id: int, session: SessionDep):
    application = service.get_application(session, application_id)
    context = {
        "application": application,
        "events": service.list_status_events(session, application_id),
        **_lookups(session),
    }
    return templates.TemplateResponse(request, "applications/detail.html", context)
