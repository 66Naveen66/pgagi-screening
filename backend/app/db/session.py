"""Async database engine, session factory, and the FastAPI session dependency.

The engine is created at import time but is **lazy** — no connection opens until
the first query — so importing this module never requires a live database
(handy for tests and for importing models in tooling like Alembic).
"""
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

# `pool_pre_ping` transparently recycles connections dropped by the DB/proxy.
engine = create_async_engine(settings.DATABASE_URL, echo=False, pool_pre_ping=True)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # objects stay usable after commit (no surprise lazy-loads)
    autoflush=False,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a request-scoped session (request = unit of work).

    Commits if the request handler succeeds, rolls back on any exception. This
    keeps transaction management in one place instead of scattering ``commit()``
    calls through the service layer.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
