"""Question DTOs."""
import uuid

from app.domain.enums import Difficulty
from app.schemas.common import ORMModel


class QuestionOut(ORMModel):
    id: uuid.UUID
    interview_id: uuid.UUID
    sequence_index: int
    text: str
    difficulty: Difficulty
    topic: str | None = None
