"""FastAPI application factory."""

from fastapi import FastAPI

from app.modules.health.router import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(title="JobTrack", version="0.0.1")
    app.include_router(health_router)
    return app


app = create_app()
