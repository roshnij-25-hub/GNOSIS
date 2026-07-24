"""
Question Generator.

Responsibility: given a topic name (and optionally its subtopics), generate
active-retrieval questions AND a grading rubric (list of key points) for
each question. The rubric is generated up front, at question-creation time,
so the answer_evaluator later has a concrete checklist to grade against
instead of improvising a rubric per submission.
"""
import json

from app.ai.llm_client import call_llm_json

_SYSTEM_PROMPT = """You are an exam question setter for a university-level course.
Given a topic name and its difficulty (1-5), generate exam-style questions that require
genuine understanding (derivation, explanation, or application), not simple recall.

For each question also produce a grading rubric: a list of 3-6 short key points
that a complete, correct answer must contain. These key points are used later to
grade a student's handwritten answer, so phrase each as a checkable fact or step,
not a vague criterion.

Return ONLY valid JSON (no markdown fences, no commentary) as a list:
[
  {
    "question_text": "string",
    "difficulty": 3.0,
    "rubric": ["key point 1", "key point 2", "key point 3"]
  }
]
"""


def generate_questions(topic_name: str, difficulty: float, count: int = 1) -> list[dict]:
    """Generate `count` questions with rubrics for the given topic."""
    user_prompt = (
        f"Topic: {topic_name}\n"
        f"Difficulty: {difficulty}\n"
        f"Generate {count} question(s)."
    )
    result = call_llm_json(_SYSTEM_PROMPT, user_prompt)
    if isinstance(result, dict):
        result = [result]
    return result


def rubric_to_json(rubric: list[str]) -> str:
    return json.dumps(rubric)


def rubric_from_json(rubric_json: str | None) -> list[str]:
    if not rubric_json:
        return []
    return json.loads(rubric_json)
