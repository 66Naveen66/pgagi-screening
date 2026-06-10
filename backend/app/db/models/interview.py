"""Interview = the candidate session. Holds the resume (no separate Resumes table)
and the lifecycle state machine (Phase 2.5 / Phase 4)."""
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import JSONB_VARIANT, Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.domain.enums import Difficulty, InterviewStatus

if TYPE_CHECKING:
    from app.db.models.answer import Answer
    from app.db.models.question import Question
    from app.db.models.report import Report
    from app.db.models.role import Role
    from app.db.models.user import User


class Interview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "interviews"

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    status: Mapped[InterviewStatus] = mapped_column(
        str_enum(InterviewStatus), default=InterviewStatus.CREATED, nullable=False, index=True
    )

    # --- Resume (stored on the interview; see Phase 4 scope note) ---
    resume_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    resume_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_profile: Mapped[dict | None] = mapped_column(JSONB_VARIANT, nullable=True)

    # --- Progress / adaptation ---
    current_difficulty: Mapped[Difficulty] = mapped_column(
        str_enum(Difficulty), default=Difficulty.BEGINNER, nullable=False
    )
    question_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_questions: Mapped[int] = mapped_column(Integer, default=8, nullable=False)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User | None"] = relationship(back_populates="interviews")
    role: Mapped["Role"] = relationship(back_populates="interviews")
    questions: Mapped[list["Question"]] = relationship(
        back_populates="interview",
        cascade="all, delete-orphan",
        order_by="Question.sequence_index",
    )
    answers: Mapped[list["Answer"]] = relationship(
        back_populates="interview", cascade="all, delete-orphan"
    )
    report: Mapped["Report | None"] = relationship(
        back_populates="interview", cascade="all, delete-orphan", uselist=False
    )
