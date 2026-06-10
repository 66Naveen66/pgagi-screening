"""Answer evaluation + final report synthesis.

All answers are graded against the chunks that grounded their questions
(anti-hallucination) and the overall report is produced in a **single** LLM call.
Batching matters: doing one call per answer plus a synthesis call (~9 for an
8-question interview) instantly trips free-tier per-minute rate limits.
"""
import json
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from app.core.exceptions import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.db.models.report import Report
from app.domain.enums import HiringRecommendation, InterviewStatus
from app.llm.base import LLMProvider
from app.repositories.answer_repo import AnswerRepository
from app.repositories.interview_repo import InterviewRepository
from app.repositories.report_repo import ReportRepository
from app.repositories.retrieval_log_repo import RetrievalLogRepository
from app.repositories.role_repo import RoleRepository

logger = get_logger(__name__)


def _evaluation_prompt(*, role_name: str, profile: dict, items: list[dict]) -> tuple[str, str]:
    system = (
        f"You are a senior interviewer for the {role_name} role. Grade EACH answer ONLY against its "
        "own reference material (do not reward claims the reference does not support), then give an "
        "overall assessment and hiring recommendation.\n"
        'Return ONLY JSON: {"answers":[{"index":N,"score":0-10,"correctness":"...","feedback":"..."}], '
        '"overall_score":0-100, "hiring_recommendation":"strong_no|no|lean_no|lean_yes|yes|strong_yes", '
        '"strengths":[...], "weaknesses":[...], "skill_assessment":{"skill":"rating"}, '
        '"knowledge_coverage":{"covered":[...],"depth":"..."}, "recommendations":[...], '
        '"summary":"2-3 sentences"}.'
    )
    blocks = [
        f"#{it['index']} [{it['difficulty']}] topic={it['topic']}\n"
        f"REFERENCE: {it['reference'] or '(none)'}\nQ: {it['question']}\nA: {it['answer']}"
        for it in items
    ]
    user = f"CANDIDATE BACKGROUND: {profile}\n\n" + "\n\n".join(blocks)
    return system, user


class EvaluationService:
    def __init__(
        self,
        *,
        interviews: InterviewRepository,
        roles: RoleRepository,
        answers: AnswerRepository,
        reports: ReportRepository,
        retrieval_logs: RetrievalLogRepository,
        llm: LLMProvider,
    ) -> None:
        self.interviews = interviews
        self.roles = roles
        self.answers = answers
        self.reports = reports
        self.retrieval_logs = retrieval_logs
        self.llm = llm

    async def evaluate_interview(self, interview_id: uuid.UUID) -> Report:
        interview = await self.interviews.get_full(interview_id)
        if interview is None:
            raise NotFoundError("Interview not found.")
        role = await self.roles.get(interview.role_id)

        answers_by_q = {a.question_id: a for a in interview.answers}
        answered = [(q, answers_by_q[q.id]) for q in interview.questions if q.id in answers_by_q]
        if not answered:
            raise ValidationError("No answers to evaluate yet.")

        # Assemble one prompt with every Q/A + its grounding context.
        items = []
        for i, (question, answer) in enumerate(answered, start=1):
            logs = await self.retrieval_logs.list_for_question(question.id)
            reference = " ".join(f"[p.{lg.page}] {lg.content_preview}" for lg in logs)[:1200]
            items.append({
                "index": i, "topic": question.topic, "difficulty": question.difficulty.value,
                "question": question.text, "answer": answer.text, "reference": reference,
            })

        system, user = _evaluation_prompt(
            role_name=role.name if role else "the role",
            profile=interview.parsed_profile or {}, items=items,
        )
        data = self._parse_json(self.llm.generate(system=system, user=user, json_mode=True))

        # Distribute per-answer scores/feedback back onto the Answer rows.
        per_answer = {
            int(a.get("index", 0)): a for a in (data.get("answers") or []) if isinstance(a, dict)
        }
        for i, (_question, answer) in enumerate(answered, start=1):
            graded = per_answer.get(i, {})
            answer.score = self._clamp_score(graded.get("score"))
            answer.evaluation = {k: graded.get(k) for k in ("correctness", "feedback")} if graded else None
        await self.answers.flush()

        # Overall score: prefer the model's, else average per-answer scores → 0-100.
        scores = [float(a.score) for _, a in answered if a.score is not None]
        overall = data.get("overall_score")
        if not isinstance(overall, (int, float)):
            overall = round(sum(scores) / len(scores) * 10, 2) if scores else None

        report = await self.reports.get_by_interview(interview_id)
        is_new = report is None
        if is_new:
            report = Report(interview_id=interview.id)
        report.overall_score = Decimal(str(round(float(overall), 2))) if overall is not None else None
        report.hiring_recommendation = self._coerce_recommendation(data.get("hiring_recommendation"))
        report.strengths = data.get("strengths")
        report.weaknesses = data.get("weaknesses")
        report.skill_assessment = data.get("skill_assessment")
        report.knowledge_coverage = data.get("knowledge_coverage")
        report.recommendations = data.get("recommendations")
        report.summary = data.get("summary")
        report.model = self.llm.name
        if is_new:
            self.reports.add(report)

        interview.status = InterviewStatus.EVALUATED
        interview.completed_at = datetime.now(timezone.utc)
        await self.reports.flush()
        logger.info("Evaluated interview %s in 1 LLM call (%d answers, overall=%s)",
                    interview_id, len(answered), overall)
        return report

    async def get_report(self, interview_id: uuid.UUID) -> Report:
        report = await self.reports.get_by_interview(interview_id)
        if report is None:
            raise NotFoundError("No report yet — evaluate the interview first.")
        return report

    @staticmethod
    def _parse_json(raw: str) -> dict:
        text = (raw or "").strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.IGNORECASE).strip()
        try:
            data = json.loads(text)
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, TypeError):
            return {}

    @staticmethod
    def _clamp_score(value) -> Decimal | None:
        try:
            score = float(value)
        except (TypeError, ValueError):
            return None
        return Decimal(str(round(max(0.0, min(10.0, score)), 2)))

    @staticmethod
    def _coerce_recommendation(value) -> HiringRecommendation | None:
        try:
            return HiringRecommendation(str(value).strip().lower())
        except (ValueError, AttributeError):
            return None
