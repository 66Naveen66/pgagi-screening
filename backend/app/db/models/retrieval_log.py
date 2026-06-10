"""One row per retrieved chunk — the §7.5 audit trail of how a question was grounded.

Write-once, so it carries only ``created_at`` (no ``updated_at``).
"""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.db.models.knowledge_base_document import KnowledgeBaseDocument
    from app.db.models.question import Question


class RetrievalLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "retrieval_logs"

    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # SET NULL: if a source doc is re-ingested/removed, keep the audit row intact.
    kb_document_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("knowledge_base_documents.id", ondelete="SET NULL"), nullable=True, index=True
    )

    chunk_id: Mapped[str] = mapped_column(String(128), nullable=False)  # the ChromaDB chunk id
    rank: Mapped[int] = mapped_column(Integer, nullable=False)          # 1 = closest match
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    content_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    question: Mapped["Question"] = relationship(back_populates="retrieval_logs")
    kb_document: Mapped["KnowledgeBaseDocument | None"] = relationship(back_populates="retrieval_logs")
