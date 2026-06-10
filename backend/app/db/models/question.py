"""A generated interview question, with provenance for §7.5 traceability."""
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import JSONB_VARIANT, Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.domain.enums import Difficulty

if TYPE_CHECKING:
    from app.db.models.answer import Answer
    from app.db.models.interview import Interview
    from app.db.models.retrieval_log import RetrievalLog


class Question(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "questions"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[Difficulty] = mapped_column(str_enum(Difficulty), nullable=False)
    topic: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # --- Provenance (the traceability chain) ---
    generation_query: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_snapshot: Mapped[dict | None] = mapped_column(JSONB_VARIANT, nullable=True)
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)

    interview: Mapped["Interview"] = relationship(back_populates="questions")
    answer: Mapped["Answer | None"] = relationship(
        back_populates="question", cascade="all, delete-orphan", uselist=False
    )
    retrieval_logs: Mapped[list["RetrievalLog"]] = relationship(
        back_populates="question", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("interview_id", "sequence_index", name="uq_questions_interview_sequence"),
    )
