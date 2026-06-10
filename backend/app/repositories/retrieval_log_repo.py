"""Retrieval-log persistence (the §7.5 audit trail)."""
import uuid

from sqlalchemy import select

from app.db.models.retrieval_log import RetrievalLog
from app.repositories.base import BaseRepository


class RetrievalLogRepository(BaseRepository[RetrievalLog]):
    model = RetrievalLog

    async def add_many(self, logs: list[RetrievalLog]) -> None:
        self.session.add_all(logs)

    async def list_for_question(self, question_id: uuid.UUID) -> list[RetrievalLog]:
        result = await self.session.execute(
            select(RetrievalLog)
            .where(RetrievalLog.question_id == question_id)
            .order_by(RetrievalLog.rank)
        )
        return list(result.scalars().all())
