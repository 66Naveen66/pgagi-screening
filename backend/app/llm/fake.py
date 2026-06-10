"""Deterministic LLM provider for tests and offline runs (no API key needed).

Recognises the two prompt types (question generation, combined evaluation+report)
by their system instruction and returns appropriately shaped JSON, so the whole
pipeline is verifiable without a real model.
"""
import json
import re

from app.llm.base import LLMProvider


class FakeLLMProvider(LLMProvider):
    name = "fake"

    def generate(self, *, system: str, user: str, json_mode: bool = False, **_kwargs) -> str:
        s = system.lower()

        if "hiring" in s:  # combined evaluation + report (one call)
            indices = [int(n) for n in re.findall(r"#(\d+)", user)] or [1]
            return json.dumps({
                "answers": [
                    {"index": i, "score": 7.5, "correctness": "mostly correct",
                     "feedback": "Grounded, sensible answer; could go deeper."}
                    for i in indices
                ],
                "overall_score": 75,
                "hiring_recommendation": "lean_yes",
                "strengths": ["Solid grasp of core ML concepts", "Clear communication"],
                "weaknesses": ["Limited depth on advanced theory"],
                "skill_assessment": {"Machine Learning": "good", "Deep Learning": "fair"},
                "knowledge_coverage": {"covered": ["Computer Vision", "Deep Learning", "NLP"], "depth": "moderate"},
                "recommendations": ["Review optimization and regularization in more depth"],
                "summary": "A promising candidate with strong fundamentals and room to deepen advanced topics.",
            })

        # question generation (default)
        topic = "the provided concept"
        for line in user.splitlines():
            if line.upper().startswith("TARGET TOPIC:"):
                topic = line.split(":", 1)[1].strip()
                break
        question = f"Based on the reference material, explain {topic} and how it applies in practice."
        if json_mode:
            return json.dumps({"question": question, "topic": topic, "rationale": "Grounded in the supplied reference chunks."})
        return question
