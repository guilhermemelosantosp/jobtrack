"""Liveness (/health) and readiness (/ready) endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import Engine

from app.core.db import check_database, get_engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness: the process is up and serving requests."""
    return {"status": "ok"}


@router.get("/ready")
def ready(engine: Annotated[Engine, Depends(get_engine)]) -> JSONResponse:
    """Readiness: the database is reachable."""
    if check_database(engine):
        return JSONResponse({"status": "ok", "database": "ok"})
    return JSONResponse({"status": "unavailable", "database": "error"}, status_code=503)
