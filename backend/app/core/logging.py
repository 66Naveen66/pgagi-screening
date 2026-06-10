"""Centralised logging configuration.

Call ``setup_logging()`` once at application startup (in ``main.py``). Everywhere
else, obtain a module-scoped logger with ``get_logger(__name__)``. Centralising
this means format and level are configured consistently and driven by settings
(env vars) — not scattered ``logging.basicConfig`` calls.
"""
import logging
import sys
from logging.config import dictConfig

from app.core.config import settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def setup_logging() -> None:
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {"format": _LOG_FORMAT, "datefmt": "%Y-%m-%d %H:%M:%S"},
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "stream": sys.stdout,
                    "formatter": "default",
                },
            },
            "root": {"level": settings.LOG_LEVEL, "handlers": ["console"]},
            "loggers": {
                # Quieten noisy third-party loggers (we still see WARNING and above).
                "uvicorn.access": {"level": "WARNING"},
                "sqlalchemy.engine": {"level": "WARNING"},
                "httpx": {"level": "WARNING"},
            },
        }
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
