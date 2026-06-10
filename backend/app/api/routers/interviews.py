"""Interview endpoints — the lifecycle: create → questions → answer → report."""
import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.deps import (
    get_evaluation_service,
    get_interview_service,
    get_question_service,
    get_resume_service,
)
from app.schemas.answer import AnswerCreate, AnswerOut
from app.schemas.interview import InterviewOut
from app.schemas.question import QuestionOut
from app.schemas.report import ReportOut
from app.services.evaluation_service import EvaluationService
from app.services.interview_service import InterviewService
from app.services.question_service import QuestionService
from app.services.resume_service import ResumeService

router = APIRouter()


@router.post("", response_model=InterviewOut, status_code=201)
async def create_interview(
    role_slug: str = Form(...),
    file: UploadFile = File(...),
    resume_service: ResumeService = Depends(get_resume_service),
    interview_service: InterviewService = Depends(get_interview_service),
) -> InterviewOut:
    """Start an interview: parse the uploaded resume and create the session."""
    content = await file.read()
    parse_result = resume_service.parse(content=content, filename=file.filename)
    return await interview_service.create_interview(role_slug=role_slug, parse_result=parse_result)


@router.get("/{interview_id}", response_model=InterviewOut)
async def get_interview(
    interview_id: uuid.UUID,
    interview_service: InterviewService = Depends(get_interview_service),
) -> InterviewOut:
    return await interview_service.get(interview_id)


@router.post("/{interview_id}/questions/next", response_model=QuestionOut, status_code=201)
async def next_question(
    interview_id: uuid.UUID,
    question_service: QuestionService = Depends(get_question_service),
) -> QuestionOut:
    """Generate the next RAG-grounded, difficulty-adapted question for the interview."""
    return await question_service.generate_next_question(interview_id)


@router.get("/{interview_id}/questions", response_model=list[QuestionOut])
async def list_questions(
    interview_id: uuid.UUID,
    interview_service: InterviewService = Depends(get_interview_service),
) -> list[QuestionOut]:
    return await interview_service.list_questions(interview_id)


@router.post(
    "/{interview_id}/questions/{question_id}/answer",
    response_model=AnswerOut,
    status_code=201,
)
async def submit_answer(
    interview_id: uuid.UUID,
    question_id: uuid.UUID,
    payload: AnswerCreate,
    interview_service: InterviewService = Depends(get_interview_service),
) -> AnswerOut:
    return await interview_service.submit_answer(
        interview_id=interview_id, question_id=question_id, payload=payload
    )


@router.post("/{interview_id}/report", response_model=ReportOut, status_code=201)
async def generate_report(
    interview_id: uuid.UUID,
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> ReportOut:
    """Grade every answered question and synthesize the final report."""
    return await evaluation_service.evaluate_interview(interview_id)


@router.get("/{interview_id}/report", response_model=ReportOut)
async def get_report(
    interview_id: uuid.UUID,
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> ReportOut:
    return await evaluation_service.get_report(interview_id)
