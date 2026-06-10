"""Relational record of an ingested corpus document.

This is the source-of-truth *about* what lives in ChromaDB: ingestion provenance
(chunk size/overlap, embedding model, counts) plus a file checksum to detect and
skip re-ingestion of an unchanged book.
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import JSONB_VARIANT, Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.domain.enums import IngestionStatus

if TYPE_CHECKING:
    from app.db.models.retrieval_log import RetrievalLog
    from app.db.models.role import Role


class KnowledgeBaseDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "knowledge_base_documents"

    role_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    collection_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    # --- Ingestion provenance ---
    num_pages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    num_chunks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chunk_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chunk_overlap: Mapped[int | None] = mapped_column(Integer, nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # sha256 of the source file; UNIQUE so re-ingesting an unchanged book is a no-op.
    checksum: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    status: Mapped[IngestionStatus] = mapped_column(
        str_enum(IngestionStatus), default=IngestionStatus.PENDING, nullable=False
    )
    ingested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    meta: Mapped[dict | None] = mapped_column(JSONB_VARIANT, nullable=True)

    role: Mapped["Role"] = relationship(back_populates="documents")
    retrieval_logs: Mapped[list["RetrievalLog"]] = relationship(back_populates="kb_document")
