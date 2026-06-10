"""Target role. ``collection_name`` bridges the relational world to ChromaDB."""
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import JSONB_VARIANT, Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.db.models.interview import Interview
    from app.db.models.knowledge_base_document import KnowledgeBaseDocument


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "roles"

    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The ChromaDB collection holding this role's corpus (the relational↔vector link).
    collection_name: Mapped[str] = mapped_column(String(128), nullable=False)
    # Role-specific knobs: topics to emphasise, difficulty curve, etc.
    config: Mapped[dict | None] = mapped_column(JSONB_VARIANT, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    interviews: Mapped[list["Interview"]] = relationship(back_populates="role")
    documents: Mapped[list["KnowledgeBaseDocument"]] = relationship(
        back_populates="role", cascade="all, delete-orphan"
    )
