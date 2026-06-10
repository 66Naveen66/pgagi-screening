"""Query construction (§7.2) and grounded-prompt assembly (§7.3–7.5).

These functions make the resume *meaningfully* drive retrieval and grounding:
the candidate's skills/domains plus the role's emphasis become the topics we
search for, and retrieved chunks become the only knowledge the LLM may build
questions from.
"""
from app.rag.retriever import RetrievedChunk


def select_topics(*, profile: dict | None, role_config: dict | None, limit: int = 6) -> list[str]:
    """Pick interview topics from the resume (skills + domains) and role emphasis.

    Resume-derived topics come first so the interview is candidate-driven (FR9).
    """
    candidates: list[str] = []
    if profile:
        candidates += profile.get("skills", [])
        candidates += profile.get("domains", [])
    if role_config:
        candidates += role_config.get("emphasis", [])

    seen: set[str] = set()
    ordered: list[str] = []
    for topic in candidates:
        key = topic.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(topic)
    return ordered[:limit] or ["core machine learning concepts"]


def build_retrieval_query(*, topic: str, role_name: str, profile: dict | None) -> str:
    """Turn a topic + the candidate's stack into a natural-language retrieval query."""
    techs = ", ".join((profile or {}).get("technologies", [])[:6])
    tail = f" Candidate works with: {techs}." if techs else ""
    return f"{role_name} interview — explain the concept of {topic}.{tail}"


def build_context_block(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved chunks (with page citations) as the grounding context."""
    return "\n\n".join(
        f"[Source {c.rank}{f', p.{c.page}' if c.page else ''}]\n{c.text}" for c in chunks
    )


def build_question_prompt(
    *,
    role_name: str,
    topic: str,
    difficulty: str,
    profile: dict | None,
    context_block: str,
    previous: list[str],
) -> tuple[str, str]:
    """Assemble the (system, user) prompt that fuses the four context sources."""
    system = (
        f"You are an expert technical interviewer for the role of {role_name}.\n"
        "Generate exactly ONE interview question, grounded STRICTLY in the provided "
        "reference material.\n"
        "Rules:\n"
        f"- Test the candidate on the topic '{topic}' at {difficulty} level.\n"
        "- The question must be grounded in the reference material; do not invent facts "
        "not supported by it.\n"
        "- Be specific and probing; avoid generic or template questions.\n"
        "- Do not repeat any previously asked question.\n"
        'Respond ONLY with JSON: {"question": "...", "topic": "...", '
        '"rationale": "one sentence on how the reference grounds it"}.'
    )
    prof = profile or {}
    previous_block = "\n".join(f"- {q}" for q in previous) or "(none yet)"
    user = (
        f"ROLE: {role_name}\n"
        f"TARGET TOPIC: {topic}\n"
        f"DIFFICULTY: {difficulty}\n"
        f"CANDIDATE BACKGROUND: technologies={prof.get('technologies', [])}, "
        f"skills={prof.get('skills', [])}, domains={prof.get('domains', [])}\n\n"
        f"PREVIOUSLY ASKED (do not repeat):\n{previous_block}\n\n"
        f"REFERENCE MATERIAL (ground the question strictly in this):\n{context_block}"
    )
    return system, user
