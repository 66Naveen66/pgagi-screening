"""Interview DTOs."""
import uuid
from datetime import datetime

from app.domain.enums import Difficulty, InterviewStatus
from app.schemas.common import ORMModel


class InterviewOut(ORMModel):
    id: uuid.UUID
    role_id: uuid.UUID
    status: InterviewStatus
    resume_filename: str | None = None
    parsed_profile: dict | None = None
    current_difficulty: Difficulty
    question_count: int
    max_questions: int
    created_at: datetime
