"""Answer DTOs."""
import uuid
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class AnswerCreate(BaseModel):
    text: str = Field(min_length=1)
    time_taken_seconds: int | None = Field(default=None, ge=0)


class AnswerOut(ORMModel):
    id: uuid.UUID
    question_id: uuid.UUID
    interview_id: uuid.UUID
    text: str
    score: Decimal | None = None
    evaluation: dict | None = None
