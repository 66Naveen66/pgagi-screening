"""Unit tests for difficulty scheduling, JSON parsing, and topic selection."""
from app.rag.prompts import select_topics
from app.services.question_service import QuestionService

DIFF_ORDER = ["beginner", "intermediate", "advanced", "expert"]


def _svc() -> QuestionService:
    # Only pure/instance methods are exercised; no deps needed.
    return QuestionService.__new__(QuestionService)


def test_difficulty_progresses_beginner_to_expert():
    svc = _svc()
    profile = {"skills": [], "domains": []}
    diffs = [svc._schedule_difficulty(seq, 8, profile).value for seq in range(1, 9)]
    assert diffs[0] == "beginner"
    assert diffs[-1] == "expert"
    assert diffs == sorted(diffs, key=DIFF_ORDER.index)  # monotonic non-decreasing


def test_rich_resume_gets_difficulty_headstart():
    svc = _svc()
    rich = {"skills": ["a", "b", "c", "d"], "domains": ["e", "f"]}  # richness 6 → +1 band
    assert svc._schedule_difficulty(1, 8, rich).value == "intermediate"


def test_parse_clean_json():
    q, r = QuestionService._parse_question('{"question": "What is X?", "rationale": "because"}')
    assert q == "What is X?"
    assert r == "because"


def test_parse_truncated_json_recovers_question():
    raw = '{\n  "question": "Explain gradient descent and its role.", "topic": "Optim'
    q, _ = QuestionService._parse_question(raw)
    assert q == "Explain gradient descent and its role."
    assert not q.startswith("{")  # never leak raw JSON


def test_select_topics_resume_first_and_deduped():
    topics = select_topics(
        profile={"skills": ["NLP", "nlp", "Computer Vision"], "domains": ["Finance"]},
        role_config={"emphasis": ["Algorithms"]},
        limit=6,
    )
    assert topics[0] == "NLP"          # resume-derived topics lead (FR9)
    assert topics.count("NLP") == 1    # case-insensitive dedup
    assert "Finance" in topics
