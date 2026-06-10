"""Question generation: the resume-aware, RAG-grounded, adaptive-difficulty core.

Flow per question:
  resume-driven topic → retrieve grounded context → build prompt → LLM →
  parse → persist Question (+ provenance) → write RetrievalLogs → advance difficulty.
"""
import json
import re
import uuid

from app.core.exceptions import NotFoundError, RAGError, ValidationError
from app.core.logging import get_logger
from app.db.models.question import Question
from app.db.models.retrieval_log import RetrievalLog
from app.domain.enums import Difficulty, InterviewStatus
from app.llm.base import LLMProvider
from app.rag.prompts import (
    build_context_block,
    build_question_prompt,
    build_retrieval_query,
    select_topics,
)
from app.repositories.interview_repo import InterviewRepository
from app.repositories.kb_document_repo import KnowledgeBaseDocumentRepository
from app.repositories.question_repo import QuestionRepository
from app.repositories.retrieval_log_repo import RetrievalLogRepository
from app.repositories.role_repo import RoleRepository
from app.services.rag_service import RAGService

logger = get_logger(__name__)

_DIFFICULTY_ORDER = [
    Difficulty.BEGINNER,
    Difficulty.INTERMEDIATE,
    Difficulty.ADVANCED,
    Difficulty.EXPERT,
]


class QuestionService:
    def __init__(
        self,
        *,
        interviews: InterviewRepository,
        roles: RoleRepository,
        questions: QuestionRepository,
        retrieval_logs: RetrievalLogRepository,
        kb_documents: KnowledgeBaseDocumentRepository,
        rag: RAGService,
        llm: LLMProvider,
    ) -> None:
        self.interviews = interviews
        self.roles = roles
        self.questions = questions
        self.retrieval_logs = retrieval_logs
        self.kb_documents = kb_documents
        self.rag = rag
        self.llm = llm

    async def generate_next_question(self, interview_id: uuid.UUID) -> Question:
        interview = await self.interviews.get(interview_id)
        if interview is None:
            raise NotFoundError("Interview not found.")
        if interview.status != InterviewStatus.ACTIVE:
            raise ValidationError("Interview is not active.")
        if interview.question_count >= interview.max_questions:
            raise ValidationError("Interview already reached the maximum number of questions.")

        role = await self.roles.get(interview.role_id)
        if role is None:
            raise NotFoundError("Role for this interview no longer exists.")

        profile = interview.parsed_profile or {}
        prior = await self.questions.list_for_interview(interview_id)
        used_topics = {q.topic for q in prior if q.topic}

        seq = interview.question_count + 1
        difficulty = self._schedule_difficulty(seq, interview.max_questions, profile)

        # Resume-driven topic selection (skip already-covered topics).
        topics = select_topics(
            profile=profile, role_config=role.config, limit=max(interview.max_questions, 6)
        )
        topic = next((t for t in topics if t not in used_topics), topics[0])

        # Retrieve grounded context from the role's corpus.
        query = build_retrieval_query(topic=topic, role_name=role.name, profile=profile)
        chunks = self.rag.retrieve(collection=role.collection_name, query=query)
        if not chunks:
            raise RAGError(
                f"No knowledge base content found for role '{role.slug}'. "
                "Run corpus ingestion before starting interviews."
            )

        # Build the grounded prompt and generate.
        system, user = build_question_prompt(
            role_name=role.name,
            topic=topic,
            difficulty=difficulty.value,
            profile=profile,
            context_block=build_context_block(chunks),
            previous=[q.text for q in prior],
        )
        raw = self.llm.generate(system=system, user=user, json_mode=True)
        question_text, rationale = self._parse_question(raw)

        # Persist the question with full provenance.
        question = Question(
            interview_id=interview.id,
            sequence_index=seq,
            text=question_text,
            difficulty=difficulty,
            topic=topic,
            generation_query=query,
            prompt_snapshot={
                "rationale": rationale,
                "retrieved_chunk_ids": [c.chunk_id for c in chunks],
                "retrieved_scores": [c.score for c in chunks],
            },
            model=self.llm.name,
        )
        self.questions.add(question)
        await self.questions.flush()  # assign question.id before writing logs

        # Write the retrieval audit trail (§7.5).
        kb_docs = await self.kb_documents.list_for_role(role.id)
        kb_id = kb_docs[0].id if kb_docs else None
        await self.retrieval_logs.add_many(
            [
                RetrievalLog(
                    question_id=question.id,
                    kb_document_id=kb_id,
                    chunk_id=c.chunk_id,
                    rank=c.rank,
                    similarity_score=c.score,
                    content_preview=c.text[:300],
                    page=c.page,
                )
                for c in chunks
            ]
        )

        # Advance interview state.
        interview.question_count = seq
        interview.current_difficulty = difficulty
        await self.interviews.flush()

        logger.info(
            "Generated Q%d (%s, topic=%s) for interview %s grounded on %d chunks",
            seq, difficulty.value, topic, interview_id, len(chunks),
        )
        return question

    def _schedule_difficulty(self, seq: int, max_questions: int, profile: dict) -> Difficulty:
        """Progress beginner→expert across the interview, with a head-start for rich resumes.

        Answer-quality feedback (Phase 11) can later nudge this; for now it's a
        deterministic curve so progression is demonstrable and explainable.
        """
        band_size = max(1.0, max_questions / 4)
        band = min(3, int((seq - 1) // band_size))
        richness = len(profile.get("skills", [])) + len(profile.get("domains", []))
        offset = 1 if richness >= 6 else 0
        return _DIFFICULTY_ORDER[min(3, band + offset)]

    @staticmethod
    def _parse_question(raw: str) -> tuple[str, str]:
        """Parse the model's JSON; fall back to raw text if it isn't valid JSON."""
        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.IGNORECASE).strip()
        try:
            data = json.loads(text)
            question = (data.get("question") or "").strip()
            if question:
                return question, (data.get("rationale") or "").strip()
        except (json.JSONDecodeError, AttributeError, TypeError):
            pass
        # Defensive: extract a complete "question" value even from malformed or
        # truncated JSON, so raw braces never reach the UI.
        match = re.search(r'"question"\s*:\s*"((?:[^"\\]|\\.)*)"', text)
        if match:
            try:
                return json.loads(f'"{match.group(1)}"'), ""
            except json.JSONDecodeError:
                return match.group(1), ""
        return raw.strip(), ""
