"""Report persistence."""
import uuid

from sqlalchemy import select

from app.db.models.report import Report
from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository[Report]):
    model = Report

    async def get_by_interview(self, interview_id: uuid.UUID) -> Report | None:
        result = await self.session.execute(
            select(Report).where(Report.interview_id == interview_id)
        )
        return result.scalar_one_or_none()
