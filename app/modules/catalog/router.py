"""REST API for lookup tables."""

from fastapi import APIRouter

from app.core.db import SessionDep
from app.modules.catalog import service
from app.modules.catalog.models import Area, Platform

router = APIRouter(prefix="/api/v1", tags=["catalog"])


@router.get("/platforms", response_model=list[Platform])
def list_platforms(session: SessionDep):
    return service.list_platforms(session)


@router.get("/areas", response_model=list[Area])
def list_areas(session: SessionDep):
    return service.list_areas(session)
