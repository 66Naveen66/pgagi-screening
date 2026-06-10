"""Domain value types shared across models, schemas, and services.

Each is a ``str``-valued enum so it serialises cleanly to JSON and persists as a
readable lowercase string (via ``str_enum`` in ``db.base``).
"""
from enum import Enum


class InterviewStatus(str, Enum):
    CREATED = "created"
    ACTIVE = "active"
    COMPLETED = "completed"
    EVALUATED = "evaluated"
    ABANDONED = "abandoned"


class Difficulty(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class HiringRecommendation(str, Enum):
    STRONG_NO = "strong_no"
    NO = "no"
    LEAN_NO = "lean_no"
    LEAN_YES = "lean_yes"
    YES = "yes"
    STRONG_YES = "strong_yes"


class IngestionStatus(str, Enum):
    PENDING = "pending"
    INGESTING = "ingesting"
    INGESTED = "ingested"
    FAILED = "failed"
