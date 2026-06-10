"""Unit tests for evaluation helpers (clamping, recommendation coercion, JSON)."""
from decimal import Decimal

from app.domain.enums import HiringRecommendation
from app.services.evaluation_service import EvaluationService


def test_clamp_score_bounds_and_invalid():
    assert EvaluationService._clamp_score(7.5) == Decimal("7.5")
    assert EvaluationService._clamp_score(99) == Decimal("10")
    assert EvaluationService._clamp_score(-3) == Decimal("0")
    assert EvaluationService._clamp_score("x") is None
    assert EvaluationService._clamp_score(None) is None


def test_coerce_recommendation():
    assert EvaluationService._coerce_recommendation("lean_yes") == HiringRecommendation.LEAN_YES
    assert EvaluationService._coerce_recommendation("LEAN_YES") == HiringRecommendation.LEAN_YES
    assert EvaluationService._coerce_recommendation("bogus") is None
    assert EvaluationService._coerce_recommendation(None) is None


def test_parse_json_strips_fences_and_handles_garbage():
    assert EvaluationService._parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert EvaluationService._parse_json("not json at all") == {}
