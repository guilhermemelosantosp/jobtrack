"""REST API for companies."""

from fastapi import APIRouter

from app.core.db import SessionDep
from app.modules.companies import service
from app.modules.companies.models import Company

router = APIRouter(prefix="/api/v1/companies", tags=["companies"])


@router.get("", response_model=list[Company])
def list_companies(session: SessionDep):
    return service.list_companies(session)
