"""Dependency-injection providers.

These wire the request-scoped DB session into repositories and services. FastAPI
caches ``get_session`` within a request, so every repository built here shares the
*same* session → one transaction per request (unit of work). The RAG singletons
(embedder, vector store, retriever) are process-wide and injected by reference.
"""
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.llm.base import LLMProvider
from app.llm.factory import get_llm_provider
from app.rag.embeddings import get_embedder
from app.rag.retriever import get_retriever
from app.rag.vector_store import get_vector_store
from app.repositories.answer_repo import AnswerRepository
from app.repositories.interview_repo import InterviewRepository
from app.repositories.kb_document_repo import KnowledgeBaseDocumentRepository
from app.repositories.question_repo import QuestionRepository
from app.repositories.report_repo import ReportRepository
from app.repositories.retrieval_log_repo import RetrievalLogRepository
from app.repositories.role_repo import RoleRepository
from app.services.evaluation_service import EvaluationService
from app.services.interview_service import InterviewService
from app.services.question_service import QuestionService
from app.services.rag_service import RAGService
from app.services.resume_service import ResumeService
from app.services.role_service import RoleService


def get_resume_service() -> ResumeService:
    return ResumeService()  # stateless, no DB


def get_role_service(session: AsyncSession = Depends(get_session)) -> RoleService:
    return RoleService(RoleRepository(session))


def get_interview_service(session: AsyncSession = Depends(get_session)) -> InterviewService:
    return InterviewService(
        interviews=InterviewRepository(session),
        roles=RoleRepository(session),
        questions=QuestionRepository(session),
        answers=AnswerRepository(session),
    )


def get_rag_service(session: AsyncSession = Depends(get_session)) -> RAGService:
    return RAGService(
        retriever=get_retriever(),
        vector_store=get_vector_store(),
        embedder=get_embedder(),
        kb_repo=KnowledgeBaseDocumentRepository(session),
    )


def get_question_service(
    session: AsyncSession = Depends(get_session),
    rag: RAGService = Depends(get_rag_service),
    llm: LLMProvider = Depends(get_llm_provider),
) -> QuestionService:
    return QuestionService(
        interviews=InterviewRepository(session),
        roles=RoleRepository(session),
        questions=QuestionRepository(session),
        retrieval_logs=RetrievalLogRepository(session),
        kb_documents=KnowledgeBaseDocumentRepository(session),
        rag=rag,
        llm=llm,
    )


def get_evaluation_service(
    session: AsyncSession = Depends(get_session),
    llm: LLMProvider = Depends(get_llm_provider),
) -> EvaluationService:
    return EvaluationService(
        interviews=InterviewRepository(session),
        roles=RoleRepository(session),
        answers=AnswerRepository(session),
        reports=ReportRepository(session),
        retrieval_logs=RetrievalLogRepository(session),
        llm=llm,
    )
