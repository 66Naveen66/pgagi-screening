"""A candidate's answer (1:1 with a question), with optional per-answer scoring."""
import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Numeric, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import JSONB_VARIANT, Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.db.models.interview import Interview
    from app.db.models.question import Question


class Answer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "answers"

    # UNIQUE → enforces exactly one answer per question (Phase 4 cardinality).
    question_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    # Denormalised link (Phase 4.5) — lets us fetch all answers for an interview
    # without a join, the hot path for evaluation/report.
    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True
    )

    text: Mapped[str] = mapped_column(Text, nullable=False)
    time_taken_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # --- Per-answer evaluation (filled by EvaluationService, Phase 11) ---
    score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    evaluation: Mapped[dict | None] = mapped_column(JSONB_VARIANT, nullable=True)

    question: Mapped["Question"] = relationship(back_populates="answer")
    interview: Mapped["Interview"] = relationship(back_populates="answers")
