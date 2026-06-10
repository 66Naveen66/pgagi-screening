"""FastAPI application factory.

Wires middleware (CORS, request logging), error handlers, and routers, and runs a
lifespan that — in non-prod — ensures the schema exists and seeds default roles
so the app is runnable without a separate migration step during development.
(In prod, schema is owned by Alembic migrations.)
"""
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

import app.db.models  # noqa: F401 — import registers all models on Base.metadata
from app.api.routers import health, interviews, resumes, roles
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.db.base import Base
from app.db.session import AsyncSessionLocal, engine
from app.repositories.role_repo import RoleRepository
from app.services.role_service import RoleService

logger = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    if settings.ENV != "prod":
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with AsyncSessionLocal() as session:
            await RoleService(RoleRepository(session)).ensure_defaults()
            await session.commit()
        logger.info("Dev startup: schema ensured + default roles seeded")
    logger.info("%s starting (env=%s)", settings.APP_NAME, settings.ENV)
    yield
    await engine.dispose()
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s -> %s (%.1f ms)",
            request.method, request.url.path, response.status_code, elapsed_ms,
        )
        return response

    prefix = settings.API_V1_PREFIX
    app.include_router(health.router)
    app.include_router(roles.router, prefix=f"{prefix}/roles", tags=["roles"])
    app.include_router(resumes.router, prefix=f"{prefix}/resumes", tags=["resumes"])
    app.include_router(interviews.router, prefix=f"{prefix}/interviews", tags=["interviews"])
    return app


app = create_app()
