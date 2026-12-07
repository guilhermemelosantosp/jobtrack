"""FastAPI application factory."""

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.modules.applications.router import register_exception_handlers
from app.modules.applications.router import router as applications_router
from app.modules.applications.views import router as applications_views
from app.modules.catalog.router import router as catalog_router
from app.modules.companies.router import router as companies_router
from app.modules.health.router import router as health_router


def create_app() -> FastAPI:
    configure_logging(get_settings().log_level)

    app = FastAPI(title="JobTrack", version="0.1.0")
    app.include_router(health_router)
    app.include_router(catalog_router)
    app.include_router(companies_router)
    app.include_router(applications_router)
    register_exception_handlers(app)
    app.include_router(applications_views)
    return app


app = create_app()
