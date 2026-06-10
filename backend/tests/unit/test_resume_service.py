"""Unit tests for resume parsing + gazetteer profile extraction."""
import pytest

from app.core.exceptions import ValidationError
from app.services.resume_service import ResumeService

svc = ResumeService()


def test_extracts_profile_from_text():
    text = (
        b"Experienced with Python, PyTorch and scikit-learn. Strong in deep learning and NLP. "
        b"Deployed models on AWS with Docker. Worked in the Finance domain."
    )
    res = svc.parse(content=text, filename="cv.txt")
    assert {"Python", "PyTorch", "scikit-learn", "AWS", "Docker"} <= set(res.profile.technologies)
    assert {"Deep Learning", "NLP"} <= set(res.profile.skills)
    assert "Finance" in res.profile.domains


def test_word_boundaries_java_not_javascript():
    res = svc.parse(content=b"Strong JavaScript developer with five years experience.", filename="x.txt")
    assert "JavaScript" in res.profile.technologies
    assert "Java" not in res.profile.technologies


def test_empty_resume_rejected():
    with pytest.raises(ValidationError):
        svc.parse(content=b"", filename="x.txt")


def test_too_short_text_rejected():
    with pytest.raises(ValidationError):
        svc.parse(content=b"hi", filename="x.txt")
