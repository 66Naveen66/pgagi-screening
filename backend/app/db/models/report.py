"""The final evaluation report (1:1 with an interview)."""
import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import JSONB_VARIANT, Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.domain.enums import HiringRecommendation

if TYPE_CHECKING:
    from app.db.models.interview import Interview


class Report(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reports"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )

    overall_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    hiring_recommendation: Mapped[HiringRecommendation | None] = mapped_column(
        str_enum(HiringRecommendation), nullable=True
    )

    # Semi-structured, LLM-generated sections (Phase 4.5: JSONB over normalisation).
    strengths: Mapped[list | None] = mapped_column(JSONB_VARIANT, nullable=True)
    weaknesses: Mapped[list | None] = mapped_column(JSONB_VARIANT, nullable=True)
    skill_assessment: Mapped[dict | None] = mapped_column(JSONB_VARIANT, nullable=True)
    knowledge_coverage: Mapped[dict | None] = mapped_column(JSONB_VARIANT, nullable=True)
    recommendations: Mapped[list | None] = mapped_column(JSONB_VARIANT, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)

    interview: Mapped["Interview"] = relationship(back_populates="report")
