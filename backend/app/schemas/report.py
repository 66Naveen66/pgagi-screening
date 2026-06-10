"""Report DTOs."""
import uuid
from decimal import Decimal

from app.domain.enums import HiringRecommendation
from app.schemas.common import ORMModel


class ReportOut(ORMModel):
    id: uuid.UUID
    interview_id: uuid.UUID
    overall_score: Decimal | None = None
    hiring_recommendation: HiringRecommendation | None = None
    strengths: list | None = None
    weaknesses: list | None = None
    skill_assessment: dict | None = None
    knowledge_coverage: dict | None = None
    recommendations: list | None = None
    summary: str | None = None
