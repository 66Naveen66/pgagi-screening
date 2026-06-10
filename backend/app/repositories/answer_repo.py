"""Answer persistence."""
import uuid

from sqlalchemy import select

from app.db.models.answer import Answer
from app.repositories.base import BaseRepository


class AnswerRepository(BaseRepository[Answer]):
    model = Answer

    async def get_by_question(self, question_id: uuid.UUID) -> Answer | None:
        result = await self.session.execute(select(Answer).where(Answer.question_id == question_id))
        return result.scalar_one_or_none()

    async def list_for_interview(self, interview_id: uuid.UUID) -> list[Answer]:
        result = await self.session.execute(
            select(Answer).where(Answer.interview_id == interview_id)
        )
        return list(result.scalars().all())
