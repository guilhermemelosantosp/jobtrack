"""FastAPI application factory."""

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.modules.health.router import router as health_router


def create_app() -> FastAPI:
    configure_logging(get_settings().log_level)

    app = FastAPI(title="JobTrack", version="0.1.0")
    app.include_router(health_router)
    return app


app = create_app()
