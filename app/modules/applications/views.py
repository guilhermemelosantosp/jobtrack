"""HTML pages for applications (Jinja2 + Pico.css)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from app.core.db import SessionDep
from app.modules.applications import service
from app.modules.applications.models import STATUS_LABELS
from app.modules.catalog import service as catalog_service
from app.modules.companies import service as company_service

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

router = APIRouter(include_in_schema=False)


def _lookups(session: Session) -> dict:
    """id -> name maps so templates can show names instead of ids."""
    return {
        "companies": {c.id: c.name for c in company_service.list_companies(session)},
        "platforms": {p.id: p.name for p in catalog_service.list_platforms(session)},
        "areas": {a.id: a.name for a in catalog_service.list_areas(session)},
        "status_labels": STATUS_LABELS,
    }


@router.get("/", response_class=HTMLResponse)
def list_page(request: Request, session: SessionDep):
    context = {"applications": service.list_applications(session), **_lookups(session)}
    return templates.TemplateResponse(request, "applications/list.html", context)
