"""Interview lifecycle orchestration.

Creation + retrieval (Phase 6), plus listing questions and recording answers
(Phase 8). Question *generation* lives in QuestionService; answer *evaluation*
arrives in Phase 11.
"""
import uuid
from datetime import datetime, timezone

from app.core.config import settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.logging import get_logger
from app.db.models.answer import Answer
from app.db.models.interview import Interview
from app.db.models.question import Question
from app.domain.enums import Difficulty, InterviewStatus
from app.repositories.answer_repo import AnswerRepository
from app.repositories.interview_repo import InterviewRepository
from app.repositories.question_repo import QuestionRepository
from app.repositories.role_repo import RoleRepository
from app.schemas.answer import AnswerCreate
from app.schemas.resume import ResumeParseResult

logger = get_logger(__name__)


class InterviewService:
    def __init__(
        self,
        *,
        interviews: InterviewRepository,
        roles: RoleRepository,
        questions: QuestionRepository,
        answers: AnswerRepository,
    ) -> None:
        self.interviews = interviews
        self.roles = roles
        self.questions = questions
        self.answers = answers

    async def create_interview(self, *, role_slug: str, parse_result: ResumeParseResult) -> Interview:
        role = await self.roles.get_by_slug(role_slug)
        if role is None:
            raise NotFoundError(f"Role '{role_slug}' not found.")
        if not role.is_active:
            raise ValidationError(f"Role '{role.name}' is not available yet.")

        interview = Interview(
            role_id=role.id,
            status=InterviewStatus.ACTIVE,
            resume_filename=parse_result.filename,
            resume_text=parse_result.text,
            parsed_profile=parse_result.profile.model_dump(),
            current_difficulty=Difficulty.BEGINNER,
            max_questions=settings.DEFAULT_MAX_QUESTIONS,
            started_at=datetime.now(timezone.utc),
        )
        self.interviews.add(interview)
        await self.interviews.flush()
        logger.info("Created interview %s (role=%s)", interview.id, role.slug)
        return interview

    async def get(self, interview_id: uuid.UUID) -> Interview:
        interview = await self.interviews.get(interview_id)
        if interview is None:
            raise NotFoundError("Interview not found.")
        return interview

    async def list_questions(self, interview_id: uuid.UUID) -> list[Question]:
        return await self.questions.list_for_interview(interview_id)

    async def submit_answer(
        self, *, interview_id: uuid.UUID, question_id: uuid.UUID, payload: AnswerCreate
    ) -> Answer:
        await self.get(interview_id)  # 404 if interview missing
        question = await self.questions.get(question_id)
        if question is None or question.interview_id != interview_id:
            raise NotFoundError("Question not found in this interview.")
        if await self.answers.get_by_question(question_id) is not None:
            raise ConflictError("This question has already been answered.")

        answer = Answer(
            question_id=question_id,
            interview_id=interview_id,
            text=payload.text,
            time_taken_seconds=payload.time_taken_seconds,
        )
        self.answers.add(answer)
        await self.answers.flush()
        logger.info("Recorded answer for question %s (interview %s)", question_id, interview_id)
        return answer
