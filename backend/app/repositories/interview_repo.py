"""Interview persistence."""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.models.interview import Interview
from app.db.models.question import Question
from app.repositories.base import BaseRepository


class InterviewRepository(BaseRepository[Interview]):
    model = Interview

    async def get_full(self, id_: uuid.UUID) -> Interview | None:
        """Load an interview with questions (+ their answers), answers, and report
        eagerly — used by the evaluation/report path to avoid async lazy-loads."""
        result = await self.session.execute(
            select(Interview)
            .where(Interview.id == id_)
            .options(
                selectinload(Interview.questions).selectinload(Question.answer),
                selectinload(Interview.answers),
                selectinload(Interview.report),
            )
        )
        return result.scalar_one_or_none()
