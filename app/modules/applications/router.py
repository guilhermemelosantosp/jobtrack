"""REST API for applications: /api/v1/applications."""

from typing import Annotated

from fastapi import APIRouter, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse

from app.core.db import SessionDep
from app.modules.applications import service
from app.modules.applications.schemas import (
    ApplicationCreate,
    ApplicationFilters,
    ApplicationRead,
    ApplicationUpdate,
    StatusChange,
    StatusEventRead,
)

router = APIRouter(prefix="/api/v1/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationRead])
def list_applications(session: SessionDep, filters: Annotated[ApplicationFilters, Query()]):
    return service.list_applications(session, filters)


@router.post("", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
def create_application(data: ApplicationCreate, session: SessionDep):
    return service.create_application(session, data)


@router.get("/{application_id}", response_model=ApplicationRead)
def get_application(application_id: int, session: SessionDep):
    return service.get_application(session, application_id)


@router.put("/{application_id}", response_model=ApplicationRead)
def update_application(application_id: int, data: ApplicationUpdate, session: SessionDep):
    return service.update_application(session, application_id, data)


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(application_id: int, session: SessionDep) -> None:
    service.delete_application(session, application_id)


@router.get("/{application_id}/events", response_model=list[StatusEventRead])
def list_status_events(application_id: int, session: SessionDep):
    service.get_application(session, application_id)  # 404 if it does not exist
    return service.list_status_events(session, application_id)


@router.post("/{application_id}/status", response_model=ApplicationRead)
def change_application_status(application_id: int, data: StatusChange, session: SessionDep):
    return service.change_status(session, application_id, data.status, data.note)


def register_exception_handlers(app: FastAPI) -> None:
    """Translate business-rule errors into HTTP responses."""

    @app.exception_handler(service.ApplicationNotFoundError)
    async def not_found(_request: Request, exc: service.ApplicationNotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(service.DuplicateJobUrlError)
    async def duplicate_url(_request: Request, exc: service.DuplicateJobUrlError):
        return JSONResponse(
            status_code=409, content={"detail": str(exc), "existing_id": exc.existing_id}
        )

    @app.exception_handler(service.InvalidReferenceError)
    async def invalid_reference(_request: Request, exc: service.InvalidReferenceError):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(service.InvalidStatusChangeError)
    async def invalid_status_change(_request: Request, exc: service.InvalidStatusChangeError):
        return JSONResponse(status_code=409, content={"detail": str(exc)})
