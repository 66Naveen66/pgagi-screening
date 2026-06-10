"""Resume parsing DTOs."""
from pydantic import BaseModel, Field


class ParsedProfile(BaseModel):
    """Structured information extracted from a resume (drives RAG query construction)."""

    technologies: list[str] = Field(default_factory=list)  # concrete tools/libs/langs
    skills: list[str] = Field(default_factory=list)        # concepts/methods
    domains: list[str] = Field(default_factory=list)       # application areas
    raw_text_chars: int = 0


class ResumeParseResult(BaseModel):
    """Result of parsing an uploaded resume (preview before starting an interview)."""

    filename: str | None = None
    text: str
    profile: ParsedProfile
