"""SQLAlchemy declarative base, constraint naming, portable types, and mixins.

Two senior touches live here:

1. A **constraint naming convention** so Alembic autogenerate produces stable,
   predictable names (``fk_questions_interview_id_interviews`` instead of a
   random hash) — which keeps migration diffs readable across the team.
2. **Portable column types**: ``Uuid`` and a JSON/JSONB variant so the very same
   models run on PostgreSQL in production *and* on in-memory SQLite in tests.
"""
import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum as SAEnum, MetaData, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Deterministic constraint names → clean Alembic autogenerate output.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# JSONB on PostgreSQL (indexable, binary), plain JSON elsewhere (e.g. SQLite tests).
JSONB_VARIANT = JSON().with_variant(JSONB(), "postgresql")


def str_enum(py_enum: type, length: int = 20) -> SAEnum:
    """A VARCHAR + CHECK column type that persists the enum's *value*.

    ``native_enum=False`` emits ``VARCHAR + CHECK(...)`` rather than a native
    PostgreSQL ENUM (which is painful to alter). ``values_callable`` makes the
    DB store the lowercase value ("created") instead of the member name
    ("CREATED"), so storage matches the API contract.
    """
    return SAEnum(
        py_enum,
        native_enum=False,
        length=length,
        values_callable=lambda enum_cls: [member.value for member in enum_cls],
    )


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class UUIDPrimaryKeyMixin:
    """Adds a non-enumerable UUID primary key (see Phase 4.2 reasoning)."""

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    """Adds audit timestamps maintained by the database."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
