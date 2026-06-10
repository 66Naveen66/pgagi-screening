"""Question persistence."""
import uuid

from sqlalchemy import func, select

from app.db.models.question import Question
from app.repositories.base import BaseRepository


class QuestionRepository(BaseRepository[Question]):
    model = Question

    async def list_for_interview(self, interview_id: uuid.UUID) -> list[Question]:
        result = await self.session.execute(
            select(Question)
            .where(Question.interview_id == interview_id)
            .order_by(Question.sequence_index)
        )
        return list(result.scalars().all())

    async def next_sequence_index(self, interview_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Question).where(Question.interview_id == interview_id)
        )
        return int(result.scalar_one()) + 1
