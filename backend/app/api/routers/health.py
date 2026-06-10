"""Liveness endpoint (used by the demo, Docker healthcheck, and load balancers)."""
from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health", tags=["health"])
async def health() -> dict:
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.ENV}
