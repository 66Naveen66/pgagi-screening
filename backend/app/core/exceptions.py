"""Application-level exceptions and their HTTP translation.

The service and repository layers raise these domain errors with no knowledge of
HTTP. A single set of FastAPI handlers (registered in ``main.py`` via
``register_exception_handlers``) maps each error to a consistent JSON envelope,
so transport concerns never leak into business logic — the Phase 2 dependency
rule, enforced in code.
"""
from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base class for all *expected* application errors."""

    status_code: int = 500
    code: str = "internal_error"
    message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None, *, details: Any = None) -> None:
        if message is not None:
            self.message = message
        self.details = details
        super().__init__(self.message)


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"
    message = "The requested resource was not found."


class ValidationError(AppError):
    status_code = 422
    code = "validation_error"
    message = "The request failed validation."


class ConflictError(AppError):
    status_code = 409
    code = "conflict"
    message = "The request conflicts with the current state of the resource."


class UnauthorizedError(AppError):
    status_code = 401
    code = "unauthorized"
    message = "Authentication is required."


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"
    message = "You do not have access to this resource."


class ExternalServiceError(AppError):
    status_code = 502
    code = "external_service_error"
    message = "An upstream service (LLM provider) failed."


class RAGError(AppError):
    status_code = 500
    code = "rag_error"
    message = "The retrieval pipeline failed."


def register_exception_handlers(app) -> None:
    """Attach JSON error handlers to the FastAPI app.

    FastAPI types are imported inside this function (not at module top) so the
    pure exception classes above can be imported by unit tests without pulling
    in the web framework.
    """
    from fastapi import Request
    from fastapi.responses import JSONResponse

    from app.core.logging import get_logger

    logger = get_logger("app.errors")

    def _envelope(code: str, message: str, details: Any = None) -> dict:
        return {"error": {"code": code, "message": message, "details": details}}

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        # 5xx are our fault → log loudly; 4xx are client errors → stay quiet.
        if exc.status_code >= 500:
            logger.error(
                "%s at %s %s | details=%s",
                exc.code,
                request.method,
                request.url.path,
                exc.details,
            )
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error at %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content=_envelope("internal_error", "An unexpected error occurred."),
        )
