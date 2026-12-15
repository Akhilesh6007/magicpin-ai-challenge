"""Vera HTTP application for the context-grounded merchant assistant."""
from fastapi import FastAPI

from app.api.router import router
from app.dependencies import get_settings

settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Context-grounded trigger ranking, composition and conversation management.",
)
app.include_router(router)
